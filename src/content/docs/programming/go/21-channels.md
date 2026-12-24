---
title: Channels
description: How goroutines talk. Sending and receiving, buffers, closing, select, timeouts, and the four rules that prevent a deadlock.
sidebar:
  label: Channels
  order: 21
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
Between the counter and the kitchen, there is a hatch, a small window in the wall. Lena puts a slip through it: "Table 4, two lattes". The cook takes it.
Nobody shouts across the room any more. Nobody runs into the kitchen and looks into the pots of others. No slip is taken twice, none is lost.
"It is the best thing in the whole café," says Lena. "And it is only a hole in the wall."
```

```guess
? Lena puts a slip into the hatch, but the cook is busy. The hatch has room for exactly **no** slip. What does Lena do?
- She throws the slip on the floor and goes on
+ She holds the slip and waits until the cook takes it
- She writes a second slip
! A plain channel in Go works like this: giving and taking happen at the same moment, hand to hand. It looks like a disadvantage. In truth, it is the point: when Lena goes on, she **knows** that the cook has the order.
```

## The basics first

A **channel** is a hatch between goroutines. Through it go values of one type:

```go title="hatch/main.go"
package main

import "fmt"

func cook(orders chan string, ready chan string) {
	for order := range orders {
		ready <- order + " is ready"
	}
	close(ready)
}

func main() {
	orders := make(chan string)
	ready := make(chan string)
	go cook(orders, ready)

	orders <- "latte"
	fmt.Println(<-ready)

	orders <- "tea"
	fmt.Println(<-ready)

	close(orders)
	_, open := <-ready
	fmt.Println("kitchen open?", open)
}
```

```text
latte is ready
tea is ready
kitchen open? false
```

| Code | Meaning |
| --- | --- |
| `make(chan string)` | a new hatch for texts |
| `ch <- v` | **send**: put `v` in, and wait until somebody takes it |
| `v := <-ch` | **receive**: take something out, and wait until something comes |
| `close(ch)` | "nothing more will come" |
| `for v := range ch` | take until the hatch is closed |

The arrow always shows the way of the value: into the channel or out of it.

```scene
title Hand to hand
l person 5,0.6 "main" "orders <- ..."
h pipe 50,0.6 "orders" "room for 0"
k person 95,0.6 "cook" "<-orders"
step `main` wants to send. The cook is not there yet: `main` waits. | l>h "latte" orange | hi l
step The cook comes and receives. In this moment, the value changes hands. | h>k "latte" green | hi k
step Both go on. Nobody has to ask whether the order arrived. | l>k "" gray | hi l,k
```

:::tip[First visit?]
Learn the table above, and [who closes](#who-closes). Then `select`, which you will need everywhere. The rules for buffers and `nil` channels can wait until you build a pipeline.
:::

## Why this matters

If two goroutines need the same data, there are two ways. They can both reach into the same pot, and must take care that they don't burn their fingers. That is [the next lesson](/programming/go/22-shared-memory/). Or they **hand over**: at each moment, exactly one of them has the thing.

Sending **copies**, like `=`. A number or a small struct is then really a second one. But a slice, a map or a pointer inside still leads to the same data. So the rule belongs to it: after sending, keep your hands off. Or send a clone.

The famous sentence of the Go people, which you have already printed with `rsc.io/quote`, means this: *"Don't communicate by sharing memory, share memory by communicating."*

## Objectives

After this page you can:

- send, receive and close, and say who waits when
- choose the size of a buffer, with a reason
- wait for several things with `select`, with a timeout and with a stop signal
- give functions channels that can only do one thing
- recognize a deadlock, and explain it
- say when a channel is the wrong tool

## Prerequisites

- [Goroutines](/programming/go/20-goroutines/)

## Mental model

```boxes
title Three kinds of hatches
row make(chan T)
seg no room | both sides must be there at the same moment | orange
row make(chan T, 3)
seg slip | | blue
seg slip | | blue
seg free | the sender waits only if it is full | gray
row closed
seg what is still inside can be taken, then come zero values, forever | | red
```

## In depth

### With room: buffered channels

```go title="buffer/main.go"
package main

import "fmt"

func main() {
	ch := make(chan int, 3)
	ch <- 1
	ch <- 2
	fmt.Println(len(ch), "of", cap(ch))
	ch <- 3

	select {
	case ch <- 4:
		fmt.Println("there was room")
	default:
		fmt.Println("full")
	}

	fmt.Println(<-ch, <-ch, <-ch)
}
```

```text
2 of 3
full
1 2 3
```

(`select` with `default` means: try it, and if it can't go **at once**, do the other thing. More [below](#select-wait-for-several-things).)

With `make(chan int, 3)`, three values can lie in the hatch. The sender waits only if it is **full**, the receiver only if it is **empty**. First in, first out.

Which size is right?

- **0** is the default. Take it as long as you have no reason for something else.
- **1** for "somebody will send exactly one value, and shall not wait for it".
- **The number of values**, if you know it exactly.
- **Everything else needs a reason.** A buffer smooths short peaks. It does not make a slow cook faster: if orders come in faster than they are cooked, every buffer is full at some time. A buffer of 10,000 only hides the problem until Saturday evening.

### Closing

`close(ch)` tells the receivers: nothing more will come. What still lies inside can be taken. After that, each receive returns at once: with the zero value, and `false` as the second result:

```go title="closing/main.go"
package main

import "fmt"

func main() {
	ch := make(chan int, 2)
	ch <- 7
	close(ch)

	v, ok := <-ch
	fmt.Println(v, ok)
	v, ok = <-ch
	fmt.Println(v, ok)
	v, ok = <-ch
	fmt.Println(v, ok)
}
```

```text
7 true
0 false
0 false
```

Closing also works as a **bell for everybody**: if 100 goroutines wait at `<-stop`, one `close(stop)` wakes all of them. A sent value would wake only one.

### Who closes?

| Action | Open | Closed | `nil` |
| --- | --- | --- | --- |
| Send | waits or goes through | **panic** | waits forever |
| Receive | waits or goes through | zero value, `false` | waits forever |
| Close | good | **panic** | **panic** |

This gives a simple rule: **only the sender closes, and only if there is exactly one.** The receiver cannot know if something is still coming. With several senders, somebody waits for all of them and closes then:

```go title="fanin/main.go"
package main

import (
	"fmt"
	"slices"
	"sync"
)

func main() {
	branches := []string{"station", "harbour", "market"}
	reports := make(chan string)

	var wg sync.WaitGroup
	for _, b := range branches {
		wg.Go(func() {
			for n := range 2 {
				reports <- fmt.Sprintf("%s %d", b, n)
			}
		})
	}
	go func() {
		wg.Wait()
		close(reports)
	}()

	var all []string
	for r := range reports {
		all = append(all, r)
	}
	slices.Sort(all)
	fmt.Println(len(all), all)
}
```

```text
6 [harbour 0 harbour 1 market 0 market 1 station 0 station 1]
```

Learn this pattern by heart. The closing goroutine is needed, because `main` must already receive while the others are still sending. If `main` called `wg.Wait()` itself, everybody would wait for everybody.

You **need not** close a channel. The garbage collector removes it when nobody uses it any more. Close only if the receiver must know the end, above all for `range`.

### Channels that can do only one thing

```go title="direction/main.go"
package main

import "fmt"

func produce(out chan<- int) {
	for i := range 3 {
		out <- i * i
	}
	close(out)
}

func consume(in <-chan int) (sum int) {
	for v := range in {
		sum += v
	}
	return sum
}

func main() {
	ch := make(chan int)
	go produce(ch)
	fmt.Println(consume(ch))
}
```

```text
5
```

- **`chan<- int`**: only sending (the arrow goes into the word `chan`).
- **`<-chan int`**: only receiving. It cannot be closed.

The compiler then watches that nobody takes the wrong side. Often, a function starts the goroutine itself and returns only the receiving side: `func lines(name string) <-chan string`.

### `select`: wait for several things

```go title="selecting/main.go"
package main

import (
	"fmt"
	"time"
)

func answer(after time.Duration, text string) <-chan string {
	ch := make(chan string, 1)
	go func() {
		time.Sleep(after)
		ch <- text
	}()
	return ch
}

func main() {
	station := answer(100*time.Millisecond, "station")
	harbour := answer(50*time.Millisecond, "harbour")

	for range 2 {
		select {
		case s := <-station:
			fmt.Println("first door:", s)
		case s := <-harbour:
			fmt.Println("second door:", s)
		}
	}

	select {
	case s := <-answer(2*time.Second, "airport"):
		fmt.Println(s)
	case <-time.After(100 * time.Millisecond):
		fmt.Println("airport: no answer in time")
	}
}
```

```text
second door: harbour
first door: station
airport: no answer in time
```

`select` looks like a `switch`, but each case is a send or a receive. It waits until **one** of them can go. If several can, it takes one **by chance**. With `default`, it does not wait at all (you have seen this at the full buffer).

(You may meet an empty `select {}` at the end of a `main`. It waits for ever, without any work. For a clean end, `<-ctx.Done()` is better.)

Two details that cost people hours:

- **`break` inside a `case` only leaves the `select`**, not the loop around it. Take `return`, or a loop with a name.
- **What is to be sent is calculated first.** With `case out <- bake():`, `bake` always runs, even if another case then wins. So calculate before the `select`.

- **`time.After(d)`** gives a channel in which the time appears after `d`. This is the simplest timeout.
- **`make(chan string, 1)`** in `answer` is important: if nobody waits any more after the timeout, the goroutine can still put its answer down and end. With size 0, it would hang there **forever**. This is the most common goroutine leak of all.

### Stop, please

Everything that runs in a loop needs a way out:

```go title="stopping/main.go"
package main

import (
	"fmt"
	"time"
)

func watch(stop <-chan struct{}, done chan<- struct{}) {
	defer close(done)
	tick := time.NewTicker(20 * time.Millisecond)
	defer tick.Stop()
	n := 0
	for {
		select {
		case <-tick.C:
			n++
		case <-stop:
			fmt.Println("looked more than twice:", n > 2)
			fmt.Println("cleaning up")
			return
		}
	}
}

func main() {
	stop, done := make(chan struct{}), make(chan struct{})
	go watch(stop, done)

	time.Sleep(100 * time.Millisecond)
	close(stop)
	<-done
	fmt.Println("really stopped")
}
```

```text
looked more than twice: true
cleaning up
really stopped
```

- **`struct{}`** is a value without content. It says: only the signal counts.
- **`close(stop)`** says "please stop". **`<-done`** waits until it has really happened. You need both.
- A **ticker** sends the time again and again. It must be stopped with `Stop` when you don't need it any more. That is good manners, though Go now also cleans up forgotten ones. But `Stop` does **not** close the channel. So `for range t.C` waits for ever afterwards. You need a second way out, in a `select`, as here.

- **A ticker doesn't wait for you, and doesn't catch up either.** Its channel holds one tick at most. If your work takes 25 seconds and the ticker comes every 10, the work starts at 10, 35 and 60, and the ticks between them are simply gone. There are never two at once, but there are fewer than planned, and nobody tells you.

In real programs, `stop` is nearly always a [context](/programming/go/23-context/). It works in the same way.

### `nil` channels: switch off a case

Sending to and receiving from a `nil` channel waits forever. This sounds useless, but in a `select` it means: **this case is off**.

```go title="merging/main.go"
package main

import "fmt"

func from(v ...int) <-chan int {
	ch := make(chan int)
	go func() {
		defer close(ch)
		for _, x := range v {
			ch <- x
		}
	}()
	return ch
}

func main() {
	a, b := from(1, 2, 3), from(10, 20)
	sum := 0
	for a != nil || b != nil {
		select {
		case v, ok := <-a:
			if !ok {
				a = nil
				continue
			}
			sum += v
		case v, ok := <-b:
			if !ok {
				b = nil
				continue
			}
			sum += v
		}
	}
	fmt.Println(sum)
}
```

```text
36
```

Without `a = nil`, the closed channel would be ready all the time, and the loop would run hot.

### Deadlock: everybody waits

```go title="deadlock/main.go" fails
package main

import "fmt"

func main() {
	ch := make(chan int)
	ch <- 1
	fmt.Println(<-ch)
}
```

```text
fatal error: all goroutines are asleep - deadlock!

goroutine 1 [chan send]:
main.main()
	/home/mira/code/deadlock/main.go:7 +0x36
exit status 2
```

`main` sends and waits for a receiver. The receiver would be `main` itself, one line later. **`all goroutines are asleep`** means: there is nobody left who could wake somebody. `[chan send]` tells you what goroutine 1 is waiting for, and in which line.

Attention: Go notices this only if **all** are asleep. In a web server, there is always somebody awake. Then the few that hang are simply silent.

### A channel or a lock?

| Take a channel | Take a [lock](/programming/go/22-shared-memory/) |
| --- | --- |
| handing over data | protecting a value in memory |
| distributing work | a counter, a cache, a map |
| "ready" and "stop" signals | short access from many sides |

Channels are not better as a principle. A counter behind a channel is slow and hard to read. The question is: is something **moving** from one to another, or do several **look at** the same thing?

## Worked example: the counter with one owner

Three waiters report sales. The report at the end must be exact.

**Step 1: who owns the number?** One goroutine, the till. Nobody else touches it.

**Step 2: what do the others want?** To report a sale, and to ask for the sum. So two kinds of messages:

```go title="till/main.go"
package main

import (
	"fmt"
	"sync"
)

type Till struct {
	sales chan int
	ask   chan chan int
	stop  chan struct{}
}

func NewTill() *Till {
	t := &Till{make(chan int), make(chan chan int), make(chan struct{})}
	go t.run()
	return t
}

func (t *Till) run() {
	sum := 0
	for {
		select {
		case cents := <-t.sales:
			sum += cents
		case reply := <-t.ask:
			reply <- sum
		case <-t.stop:
			return
		}
	}
}

func (t *Till) Sell(cents int) { t.sales <- cents }

func (t *Till) Sum() int {
	reply := make(chan int)
	t.ask <- reply
	return <-reply
}

func (t *Till) Close() { close(t.stop) }

func main() {
	till := NewTill()
	defer till.Close()

	var wg sync.WaitGroup
	for range 3 {
		wg.Go(func() {
			for range 1000 {
				till.Sell(420)
			}
		})
	}
	wg.Wait()
	fmt.Println(till.Sum(), till.Sum() == 3*1000*420)
}
```

```text
1260000 true
```

**Step 3: the trick with `chan chan int`.** The one who asks sends a channel along: "put the answer in here". It is like an envelope with a stamp for the reply.

**Step 4: was it worth it?** For a single number: no. With a lock, this is five lines. But if the owner has much state, and things happen in a certain order, this pattern is wonderful: inside `run`, everything happens one after the other, and there is nothing to protect. Raft, in [lesson 44](/programming/go/44-consensus/), is built like this.

Attention: after `Close`, `Sell` and `Sum` would wait forever, because the owner is gone. In a service, give each of them a way out: `select { case t.sales <- cents: case <-t.stop: }`. And `Close` may be called only once, a second time is a panic.

## Demo lab: the hatch under pressure

Time: 25 minutes. Guests order faster than the kitchen cooks. What happens?

1. The program knows three ways to deal with a full hatch:

   ```bash
   mkdir -p ~/code/pressure && cd ~/code/pressure
   cat > main.go <<'END'
   package main

   import (
   	"flag"
   	"fmt"
   	"time"
   )

   func main() {
   	room := flag.Int("room", 0, "slips that fit into the hatch")
   	drop := flag.Bool("drop", false, "refuse orders if the hatch is full")
   	flag.Parse()

   	orders := make(chan int, *room)
   	done := make(chan int)
   	go func() {
   		n := 0
   		for range orders {
   			time.Sleep(10 * time.Millisecond) // cooking
   			n++
   		}
   		done <- n
   	}()

   	start := time.Now()
   	var longest time.Duration
   	refused := 0
   	for i := range 50 {
   		time.Sleep(5 * time.Millisecond) // the next guest
   		t := time.Now()
   		if *drop {
   			select {
   			case orders <- i:
   			default:
   				refused++
   			}
   		} else {
   			orders <- i
   		}
   		longest = max(longest, time.Since(t))
   	}
   	taken := time.Since(start)
   	close(orders)
   	cooked := <-done
   	fmt.Printf("room %-3d taken after %v, longest wait %v, cooked %d, refused %d, ready after %v\n",
   		*room, taken.Round(50*time.Millisecond), longest.Round(5*time.Millisecond),
   		cooked, refused, time.Since(start).Round(50*time.Millisecond))
   }
   END
   go build -o pressure main.go
   ./pressure
   ./pressure -room 10
   ./pressure -room 100
   ./pressure -room 10 -drop
   ```

   ```text title="Example run"
   room 0   taken after 500ms, longest wait 10ms, cooked 50, refused 0, ready after 550ms
   room 10  taken after 400ms, longest wait 5ms, cooked 50, refused 0, ready after 500ms
   room 100 taken after 250ms, longest wait 0s, cooked 50, refused 0, ready after 500ms
   room 10  taken after 250ms, longest wait 0s, cooked 35, refused 15, ready after 350ms
   ```

2. Read the lines as a story:

   - **Room 0:** each guest waits for the cook. The door gets as slow as the kitchen. This is called **backpressure**, and it is healthy: the pressure reaches the place where it comes from.
   - **Room 100:** no guest waits at the door. But everything is ready at the same time as before. The guests now wait **inside**.
   - **Refuse:** those who get in are served quickly, and the others know at once that it is full.

3. What would you choose for the web shop? For a log? For a payment? There is no answer that is right for all three.

## Exercises

**Recall**

1. When does a send wait on a channel without a buffer, and when on one with a buffer?
2. What do you get from a closed, empty channel?
3. Who closes a channel?

**Apply**

4. Write `func count(n int) <-chan int` that sends 1 to n and then closes.
5. Two goroutines play ping-pong: one ball goes back and forth ten times over one or two channels.
6. Write a function that asks three servers at the same time and takes the fastest answer. No goroutine may stay behind.

**Troubleshoot**

7. `fatal error: all goroutines are asleep - deadlock!` with `[chan receive]` in a `for v := range ch`. What was forgotten?
8. `panic: send on closed channel`. Which rule was broken?
9. A service with a timeout has 40,000 goroutines after a day, all of them at `[chan send]`. Explain it.

**Design**

10. A log line should be written by a goroutine in the background. What happens if it is too slow? Name two ways.
11. Would you use a channel or a lock for a number "requests so far"?
12. A function returns a `<-chan Result`. What must its comment say?

<details>
<summary>Solutions</summary>

1. Without a buffer: until somebody receives. With a buffer: only if it is full.
2. The zero value and `false`, at once, as often as you like.
3. The sender, if there is only one. Otherwise somebody who waits for all senders.
4. `ch := make(chan int)`, `go func() { defer close(ch); for i := 1; i <= n; i++ { ch <- i } }()`, `return ch`.
5. With two channels, one for each direction. `main` is the first player:

    ```go norun
    ping, pong := make(chan int), make(chan int)
    go func() { // the second player
    	for v := range ping {
    		pong <- v + 1
    	}
    }()
    v := 0
    for range 5 {
    	ping <- v + 1
    	v = <-pong
    }
    close(ping)
    fmt.Println(v) // 10
    ```

    With a single channel, a player can't know for whom the ball is. It might catch its own.
6. For example:

    ```go
    package main

    import (
    	"fmt"
    	"time"
    )

    func fastest(asks ...func() string) string {
    	ch := make(chan string, len(asks))
    	for _, ask := range asks {
    		go func() { ch <- ask() }()
    	}
    	return <-ch
    }

    func server(name string, d time.Duration) func() string {
    	return func() string { time.Sleep(d); return name }
    }

    func main() {
    	fmt.Println(fastest(
    		server("slow", 90*time.Millisecond),
    		server("quick", 10*time.Millisecond),
    		server("middle", 50*time.Millisecond),
    	))
    }
    ```

    ```text
    quick
    ```

    The buffer has room for all, so the two losers can also put their answer down and end.

7. The channel is never closed. `range` waits for more.
8. "Only the sender closes, and only if there is exactly one." Somebody closed while another one was still sending.
9. After the timeout, nobody receives any more. The goroutine wants to send into a channel without a buffer and waits forever. Cure: `make(chan T, 1)`.
10. The buffer gets full. Then either the whole service waits (nothing is lost, but it gets slow), or lines are thrown away and counted ("312 lines lost").
11. A lock, or better an atomic number. Nothing moves from one to another.
12. When it is closed, if the caller must read it to the end, and how one can stop early.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/21-channels/break.sh`. It makes `~/code/broken21`.

**What Lena reports:** "The kitchen program should print `cooked 6` and `kitchen closed`. It stops with a deadlock. My colleague moved one line, and since then it says `send on closed channel`."

<details>
<summary>Solution</summary>

1. `wg.Wait()` stands in `main` **before** the results are received. The cooks want to send, nobody receives, so they never end, and `main` waits for them. Move `wg.Wait()` and `close(ready)` into their own goroutine: `go func() { wg.Wait(); close(ready) }()`.
2. Nobody closes `orders`. So the cooks wait in their `range` for more. Put `close(orders)` after the loop that sends all orders.
3. If only `close(ready)` is moved before `wg.Wait()`, the cooks send into a closed channel. First wait for all senders, then close.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `ch <- v` do if the channel has no buffer?
- It puts `v` down and goes on
+ It waits until somebody receives
- It throws `v` away if nobody is there
! Hand to hand.

? How do you say "nothing more will come"? Type the call for the channel `ch`.
= close(ch)
! Then a `range` over the channel ends.

? What do you get from a closed, empty channel of type `chan int`?
- A panic
- It waits forever
+ 0 and false
! And at once, each time.

? Who should close?
+ The only sender
- The receiver
- Whoever is ready first
! A send to a closed channel is a panic.

? What does `<-chan int` mean as a parameter?
- Only sending is allowed
+ Only receiving is allowed
- The channel is closed
! The arrow comes out of the word `chan`.

? Two cases of a `select` are ready. Which one runs?
- The upper one
+ One of them, by chance
- Both
! So none can be starved.

? What makes `default` in a `select`?
+ It runs if no other case can go at once
- It runs at the end each time
- It catches errors
! With it, `select` never waits.

? A goroutine sends its answer after nobody waits any more. How do you prevent the leak? Type the size of the buffer.
= 1
! It can put the answer down and end.

? The kitchen is slower than the door. What does a big buffer change in the long run?
- The kitchen gets faster
+ Nothing, it only hides the problem for a while
- Orders are lost
! A buffer smooths peaks, not a steady overload.

? You count requests from many goroutines. What is the best tool?
- A channel
+ An atomic number or a lock
- A slice
! Nothing moves from one to another.
```

## Common mistakes

- **`wg.Wait()` before receiving.**
- **Closing at the receiver**, or twice.
- **A `range` over a channel that nobody closes.**
- **Buffers with invented numbers:** "I took 100, then the deadlock was gone." It is still there, on busy days.
- **`time.After` in a hot loop**, where one ticker is enough.
- **Channels for everything.** For a counter, a lock is simpler.

## In production

- **Full buffers are a number that you must see.** `len(ch)` and `cap(ch)` can be shown as metrics. If a queue is always full, you need more cooks and not more room.
- **On a stop**, first stop taking new orders, then finish those inside, then close. In this order.
- **Refuse early:** a web service with a full queue answers `503` at once. Guests who wait 30 seconds and then get nothing are angrier.

## The same idea in other languages

- **[Python](/programming/python/30-asyncio/):** `queue.Queue` between threads, `asyncio.Queue` between tasks. There is no `close` in the classic form, so people send a special value, for example `None`.
- **[Rust](/programming/rust/28-threads-and-channels/):** `mpsc::channel` has several senders and one receiver. It closes by itself when the last sender is gone.
- **Shell:** a pipe, `a | b`, is a channel with a buffer of 64 KB. If `b` is slow, `a` waits. That's backpressure too.

## Oral questions

1. *What is the difference between a channel with and without a buffer?* Strong answer: hand to hand and certainty, or decoupled up to the size, buffer needs a reason. ([With room](#with-room-buffered-channels))
2. *Who closes a channel, and what happens otherwise?* Strong answer: only sender, table of panics, wait for all senders. ([Who closes](#who-closes))
3. *How do you build a timeout?* Strong answer: `select` with `time.After` or context, buffer 1 against the leak. ([Select](#select-wait-for-several-things))
4. *What is backpressure?* Strong answer: the slow part slows the source, wait or refuse, buffer only smooths. ([Demo lab](#demo-lab-the-hatch-under-pressure))
5. *Channel or mutex?* Strong answer: handing over or protecting, counter with atomic, readability. ([Channel or lock](#a-channel-or-a-lock))

## Cheat sheet

| Task | Code |
| --- | --- |
| Make | `make(chan T)`, `make(chan T, 3)` |
| Send, receive | `ch <- v`, `v := <-ch`, `v, ok := <-ch` |
| Until the end | `for v := range ch { }` |
| Close | `close(ch)`, only the sender |
| Several senders | `go func() { wg.Wait(); close(ch) }()` |
| Timeout | `select { case v := <-ch: case <-time.After(d): }` |
| Do not wait | `select { case ch <- v: default: }` |
| Stop all | `close(stop)`, and `case <-stop: return` |
| Repeat | `t := time.NewTicker(d); defer t.Stop(); case <-t.C:` |
| One side only | `chan<- T` sending, `<-chan T` receiving |

## Primary sources

- [Language specification: channel types](https://go.dev/ref/spec#Channel_types)
- [Effective Go: channels](https://go.dev/doc/effective_go#channels)
- [The Go blog: Share memory by communicating](https://go.dev/blog/codelab-share)

```next
Slips go through the hatch, nobody shouts, and when it is full, everybody notices.
But on the wall of the kitchen hangs a list: "Milk: 12". Everybody looks at it, everybody changes it. Lena reads 12, takes one and writes 11. Tom does the same in the same second. Two are gone, and the list says 11.
/programming/go/22-shared-memory/ | Shared memory
```
