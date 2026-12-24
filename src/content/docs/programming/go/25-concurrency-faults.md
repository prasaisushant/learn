---
title: Concurrency faults
description: Goroutine leaks, silent deadlocks and mistakes of timing. Find them with profiles, and prevent them with tests in which an hour takes a millisecond.
sidebar:
  label: Concurrency faults
  order: 25
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
Monday 300 MB, Tuesday 600, Wednesday 900. On Thursday night at 03:14, the price service is killed because the memory is full. It starts again, everything is fine, and on Friday it says 300 MB.
"Then we simply restart it every night," says Lena's cousin, who knows computers. That is how a certain [Tom](/linux/18-troubleshooting/) once solved a problem too.
You ask the service a question that nobody has asked it before: "Who are you all waiting for?"
```

```guess
? A goroutine waits at a channel that nobody knows any more. Does the garbage collector clean it up?
- Yes, after some minutes
+ No, never
- Only if the memory gets full
! A waiting goroutine counts as alive, and so does everything that it holds: variables, buffers, connections. But since Go 1.27, there is a profile that can **prove** that such a goroutine will never wake up, and name the line.
```

## The basics first

Three faults, three pictures:

```cards
bell | Leak | Somebody waits for a guest who will never come. The table stays taken. More and more tables
key | Deadlock | Two people wait for each other. Nobody moves
clock | Wrong timing | It works if A is faster than B. Nearly always, A is faster than B
```

A deadlock has a rare relative, the **livelock**: two people meet in a corridor. Both step aside, to the same side. Both step back. And so on. Everybody is busy, nobody gets on. In a program, it happens when two goroutines both give their lock back and try again in step. A deadlock needs 0% computing time, a livelock a lot. The cure is a fixed order, or a pause of random length.

Let's build the leak of the story, and look at it:

```go title="leak/main.go"
package main

import (
	"fmt"
	"os"
	"runtime"
	"runtime/pprof"
	"time"
)

func ask() string {
	answer := make(chan string)
	go func() {
		time.Sleep(20 * time.Millisecond) // the supplier is slow
		answer <- "1290"
	}()
	select {
	case a := <-answer:
		return a
	case <-time.After(10 * time.Millisecond):
		return "no answer"
	}
}

func main() {
	for range 5 {
		fmt.Print(ask(), ", ")
	}
	time.Sleep(50 * time.Millisecond)
	fmt.Println("\ngoroutines:", runtime.NumGoroutine())
	pprof.Lookup("goroutineleak").WriteTo(os.Stdout, 1)
}
```

```text title="Example run"
no answer, no answer, no answer, no answer, no answer, 
goroutines: 6
goroutineleak profile: total 5
5 @ 0x47f0ca 0x41421c 0x413e17 0x4e0836 0x484f21
#	0x4e0835	main.ask.func1+0x35	/home/mira/code/leak/main.go:15
```

Five questions, five goroutines left. Each one wants to put its answer into a channel whose reader left long ago. The profile **`goroutineleak`** says it directly:

(`pprof.Lookup` finds a profile by its name, and `WriteTo(os.Stdout, 1)` prints it. The `1` means: readable, in groups. In a web address, you will see it as `debug=1`.)

- **`total 5`**: five goroutines that can never wake up again.
- **`5 @ ...`**: five of them stand at the same place. The numbers behind the `@` are addresses in the program. The lines with `#` translate them, so you can ignore the numbers.
- **The last line**: function, file and line. `ask.func1` is the first function without a name inside `ask`. `leak/main.go:15` is `answer <- "1290"`.

The cure is one sign: `make(chan string, 1)`. Then the late answer can be put down, and the goroutine ends.

:::tip[First visit?]
Learn the picture of the leak and its cure. Then go to [the most common leaks](#the-most-common-leaks), it is a list for reading code. The tests with [artificial time](#tests-in-which-time-flies) are worth it as soon as your code has a timeout.
:::

## Why this matters

Normal mistakes happen each time. These happen on Thursday at 03:14, on one of eight servers, and never when you look. They are the reason why some people say "concurrent programs are not for us".

But they have a weakness: **a waiting goroutine stands still.** You can count it, ask where it stands, and for how long. In no other language is this as easy as in Go.

## Objectives

After this page you can:

- recognize a leak in a graph and prove it with a profile
- read a list of goroutines from a running service
- name the usual causes of leaks, and prevent them
- find deadlocks that Go does not notice
- write tests for timeouts that take no time and never flicker

## Prerequisites

- Lessons [20](/programming/go/20-goroutines/) to [24](/programming/go/24-patterns/)
- [Testing](/programming/go/16-testing/)

## Mental model

```mermaid
flowchart LR
  N["go_goroutines rises"] --> P["take the profile"] --> S["group by place: 40,000 at one line"] --> W["who should have woken them?"] --> F["buffer 1, close, or ctx.Done"] --> T["test with synctest"]
```

You don't search in the code. You ask the program where the crowd is standing, and then read **one** function.

## In depth

### Ask a running service

One import, and a service can answer such questions while it is working:

```bash
mkdir -p ~/code/leaky && cd ~/code/leaky
cat > main.go <<'END'
package main

import (
	"fmt"
	"log"
	"net/http"
	_ "net/http/pprof"
	"time"
)

func slowSupplier(answer chan<- int) {
	time.Sleep(200 * time.Millisecond)
	answer <- 1290
}

func price(w http.ResponseWriter, r *http.Request) {
	answer := make(chan int)
	go slowSupplier(answer)
	select {
	case p := <-answer:
		fmt.Fprintln(w, p)
	case <-time.After(20 * time.Millisecond):
		http.Error(w, "no answer", http.StatusGatewayTimeout)
	}
}

func main() {
	go func() { log.Println(http.ListenAndServe("127.0.0.1:6060", nil)) }()

	shop := http.NewServeMux()
	shop.HandleFunc("GET /price", price)
	log.Fatal(http.ListenAndServe("127.0.0.1:8080", shop))
}
END
go build -o leaky main.go && (./leaky > log.txt 2>&1 & echo $! > pid)
sleep 0.5
for i in $(seq 200); do curl -s -o /dev/null http://127.0.0.1:8080/price; done
sleep 0.5
curl -s 'http://127.0.0.1:6060/debug/pprof/goroutine?debug=1' | head -4
```

```text title="Example run"
goroutine profile: total 204
200 @ 0x48c24a 0x418d1c 0x418917 0x6816d6 0x493121
#	0x6816d5	main.slowSupplier+0x35	/home/mira/code/leaky/main.go:13
```

What you need of web servers here (more in [lesson 30](/programming/go/30-http-servers/)): `http.ListenAndServe(address, list)` opens the door and doesn't return. `http.NewServeMux()` is a list of addresses, and `"GET /price"` in it means method and path. If the second argument is `nil`, the server takes the **default list**, which belongs to the whole program.

`import _ "net/http/pprof"` registers its pages in exactly this default list. We give it a door of its own on `127.0.0.1:6060`, not on the shop's. **These pages must never be reachable from outside.** They show the inside of your program, and some of them slow it down.

| Page | Shows |
| --- | --- |
| `/debug/pprof/goroutine?debug=1` | all goroutines, grouped by place, biggest group first |
| `/debug/pprof/goroutine?debug=2` | each one alone, with the reason and the time it has waited |
| `/debug/pprof/goroutineleak?debug=1` | only those that provably never wake up |
| `/debug/pprof/block`, `/mutex` | where time is lost by waiting (must be switched on, see [Profiling](/programming/go/38-profiling/)) |

```bash
curl -s 'http://127.0.0.1:6060/debug/pprof/goroutineleak?debug=1' | grep -v runtime | head -4
curl -s 'http://127.0.0.1:6060/debug/pprof/goroutine?debug=2' | grep -A4 -m1 'chan send'
kill $(cat pid)
```

```text title="Example run"
goroutineleak profile: total 200
200 @ 0x48c24a 0x418d1c 0x418917 0x6816d6 0x493121
#	0x6816d5	main.slowSupplier+0x35	/home/mira/code/leaky/main.go:13

goroutine 68 [chan send (leaked)]:
main.slowSupplier(...)
	/home/mira/code/leaky/main.go:13
created by main.price in goroutine 66
	/home/mira/code/leaky/main.go:18 +0x85
```

200 requests, 200 dead goroutines. If they have waited for more than a minute, it says so: `[chan send, 41 minutes]`. A goroutine that has waited for 41 minutes in a web shop is no longer waiting. It is forgotten.

**How can the profile know that?** It uses the garbage collector: if a goroutine waits at a channel or a lock that no living one can reach, nobody can ever wake it. That's a proof and no guess. But the other direction is not true. If the channel is in a global variable, somebody **could** still come. Then it is not in this list, although it may be a leak in practice. So look at both lists.

### The most common leaks

| Code | Why it hangs | Cure |
| --- | --- | --- |
| `ch <- v` after a timeout of the reader | nobody receives | buffer of 1 |
| `for v := range ch` | nobody closes | the sender closes |
| pipeline, the end stops early | the stages can't send | `case <-ctx.Done()` |
| `<-ch` for an answer that never comes | the other side has died | timeout or context |
| HTTP answer without `Body.Close()` | the connection and its goroutines stay open | `defer resp.Body.Close()` |
| `for { ... }` in a goroutine without a way out | nobody told it to stop | context as a parameter |
| `cancel` never called | the entry in the parent stays | `defer cancel()` |

When you read code, ask at each `go`: **"How does this one end, if everything goes wrong?"**

### Deadlocks that Go does not notice

`all goroutines are asleep` appears only if really all are asleep. In a service, somebody always sits at the network. Then a deadlock looks like this: some requests hang, more and more, no message.

You find it in the list: many goroutines at `sync.Mutex.Lock`, and one of them **holds** this lock and waits for something else. Look for this one: it stands somewhere else than all the others.

```go title="selflock/main.go"
package main

import (
	"fmt"
	"os"
	"runtime/pprof"
	"strings"
	"sync"
	"time"
)

type Board struct {
	mu     sync.Mutex
	guests int
}

func (b *Board) Enter() {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.guests++
	b.show()
}

func (b *Board) show() {
	b.mu.Lock() // the same goroutine has it already
	defer b.mu.Unlock()
	fmt.Println(b.guests)
}

func main() {
	b := &Board{}
	for range 3 {
		go b.Enter()
	}
	time.Sleep(20 * time.Millisecond)

	var out strings.Builder
	pprof.Lookup("goroutine").WriteTo(&out, 1)
	for line := range strings.Lines(out.String()) {
		if strings.Contains(line, "main.") || strings.Contains(line, " @ ") {
			fmt.Fprint(os.Stdout, line)
		}
	}
}
```

```text title="Example run"
2 @ 0x47d88a 0x45bfb2 0x45bf89 0x47e825 0x488c3a 0x4deaa5 0x4dea7f 0x4dea83 0x4835c1
#	0x4dea82	main.(*Board).Enter+0x22			/home/mira/code/selflock/main.go:18
1 @ 0x440e11 0x47cbfd 0x4ccb11 0x4cc7e5 0x4c9749 0x4decdd 0x44aa27 0x4835c1
#	0x4decdc	main.main+0xdc				/home/mira/code/selflock/main.go:38
1 @ 0x47d88a 0x45bfb2 0x45bf89 0x47e825 0x488c3a 0x4deb65 0x4deb3f 0x4deb43 0x4dead6 0x4835c1
#	0x4deb42	main.(*Board).show+0x22				/home/mira/code/selflock/main.go:25
#	0x4dead5	main.(*Board).Enter+0x75			/home/mira/code/selflock/main.go:21
```

Two goroutines stand in `Enter`, at the first lock. **One** stands in `show`, called by `Enter`: this is the one that has the key in its pocket and searches for it. The cure: `show` becomes `showLocked`, without its own lock, with the comment "the caller holds mu".

### Tests in which time flies

How do you test "after 30 minutes without activity, the table is free again"? Wait for 30 minutes? The package `testing/synctest` makes a **bubble** with its own clock. As soon as all goroutines in it are waiting, the clock jumps to the next event:

```bash
mkdir -p ~/code/table && cd ~/code/table
go mod init example.com/table
cat > table.go <<'END'
// Package table frees tables that nobody uses.
package table

import (
	"sync"
	"time"
)

// Table is taken until idle has passed without a call of Touch.
type Table struct {
	mu    sync.Mutex
	taken bool
	timer *time.Timer
	idle  time.Duration
}

func Take(idle time.Duration) *Table {
	t := &Table{taken: true, idle: idle}
	t.timer = time.AfterFunc(idle, func() {
		t.mu.Lock()
		defer t.mu.Unlock()
		t.taken = false
	})
	return t
}

func (t *Table) Touch() { t.timer.Reset(t.idle) }

func (t *Table) Taken() bool {
	t.mu.Lock()
	defer t.mu.Unlock()
	return t.taken
}
END
cat > table_test.go <<'END'
package table

import (
	"testing"
	"testing/synctest"
	"time"
)

func TestIdle(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		tab := Take(30 * time.Minute)

		time.Sleep(29 * time.Minute)
		tab.Touch()
		time.Sleep(30*time.Minute - time.Nanosecond)
		synctest.Wait()
		if !tab.Taken() {
			t.Error("free one nanosecond too early")
		}

		time.Sleep(time.Nanosecond)
		synctest.Wait()
		if tab.Taken() {
			t.Error("still taken after 30 minutes")
		}
	})
}
END
go test -v
```

```text title="Example run"
go: creating new go.mod: module example.com/table
=== RUN   TestIdle
--- PASS: TestIdle (0.00s)
PASS
ok  	example.com/table	0.002s
```

`time.AfterFunc(d, f)` in `Take` calls `f` after the time `d`, in a goroutine of its own. That is why the lock is needed. `Reset` in `Touch` starts the waiting again. (`Reset` and `Stop` return `true` if the timer was still waiting, and `false` if it had already gone off. The pattern "each new event starts the waiting anew, and only silence triggers" has a name: **debouncing**. Your editor does it when it saves after you stop typing.)

59 minutes in no time, exact to the nanosecond, the same result on every run.

- **`synctest.Test`** starts the bubble. Its clock begins on 1 January 2000.
- **`time.Sleep`** inside costs nothing.
- **`synctest.Wait()`** waits until all others have done what they can do at this moment. Without it, the timer might just be running when you look. `synctest.Sleep(d)` (since Go 1.27) does both together.
- **Leaks are found for free:** if a goroutine in the bubble hangs at the end, the test fails.

The last point is so useful that we try it with the function from the beginning:

```bash
mkdir -p ~/code/leaktest && cd ~/code/leaktest
go mod init example.com/leaktest
cat > ask_test.go <<'END'
package leaktest

import (
	"testing"
	"testing/synctest"
	"time"
)

func ask() string {
	answer := make(chan string)
	go func() {
		time.Sleep(3 * time.Second)
		answer <- "1290"
	}()
	select {
	case a := <-answer:
		return a
	case <-time.After(2 * time.Second):
		return "no answer"
	}
}

func TestAsk(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		if got := ask(); got != "no answer" {
			t.Errorf("got %q", got)
		}
		time.Sleep(time.Minute) // time enough for everybody to go home
	})
}
END
go test 2>&1 | grep 'FAIL:\|^panic:\|chan send'
sed -i 's/make(chan string)/make(chan string, 1)/' ask_test.go
go test
```

```text title="Example run"
go: creating new go.mod: module example.com/leaktest
--- FAIL: TestAsk (0.00s)
panic: deadlock: main bubble goroutine has exited but blocked goroutines remain [recovered, repanicked]
goroutine 22 [chan send (durable), synctest bubble 1]:
PASS
ok  	example.com/leaktest	0.002s
```

The function returned the right thing. But the test noticed that somebody stayed behind, and at which place: `chan send`. (`durable` means: nobody outside the bubble can wake it.) With one free place in the channel, the goroutine can put its answer down and go home, and the test passes. (Outside of a bubble, the module `go.uber.org/goleak` does the same: it checks at the end of a test which goroutines are left.)

**Why the minute at the end?** The clock of the bubble stands still as soon as the test function returns. Whoever still sleeps then also counts as left behind, even if they would soon be ready. The minute costs nothing here. It is played in no time.

**Limits of the bubble:** waiting for a **`sync.Mutex`** doesn't count, even if the lock was made inside. If one goroutine sleeps with the lock in its hand and another waits for it, the clock stands still, and the test hangs. What counts: channels made in the bubble, `WaitGroup`, `Cond` and `Sleep`. And the real network, files and other processes live outside. Whoever waits for them does not count as "waiting", and the clock does not jump. For the network, take `net.Pipe`, or since Go 1.27 `httptest.NewTestServer(t, handler)`, whose network lives in memory and works in a bubble.

### Make rare things frequent

Some mistakes need an unlucky moment. Help the bad luck:

- `go test -race -count=100 -cpu=1,2,8`: many rounds, with several numbers of cores.
- `stress`: `go install golang.org/x/tools/cmd/stress@latest`, then `go test -c && stress ./pkg.test` runs it again and again, many at once, until one fails.
- A `time.Sleep` **on purpose** at the suspicious place, only for the search. If the mistake then happens each time, you have found the place.

And then no `Sleep` as a repair! It only makes the mistake rare again.

## Worked example: the price service

**Step 1: the graph.** `go_goroutines` rises by about 40 per minute, day and night, faster at noon. So it depends on the requests. **Step 2: ask it.** `goroutine?debug=1` shows a group of 38,112 at one line: `price.go:41`. **Step 3: read this one function.**

```go norun
func (s *Service) Price(ctx context.Context, item string) (int, error) {
	results := make(chan int)
	for _, sup := range s.suppliers {
		go func() { results <- sup.Ask(item) }() // line 41
	}
	select {
	case p := <-results: // the fastest one wins
		return p, nil
	case <-ctx.Done():
		return 0, ctx.Err()
	}
}
```

**Step 4: who should wake them?** Three suppliers are asked, one answer is taken. The two others want to deliver, and nobody is there. So **each** request leaves two behind, not only the slow ones. **Step 5: the repair:** a buffer for all, `make(chan int, len(s.suppliers))`. And because `Ask` gets no context, the losers go on asking for nothing. So `Ask(ctx, item)`, with a context that is cancelled when the function returns. **Step 6: a test** in a bubble with three false suppliers of 1, 2 and 3 seconds. It fails before the repair and passes afterwards.

Nobody restarts this service at night any more.

## Demo lab: ask, find, repair

Time: 30 minutes.

1. Go to `~/code/leaky` from above. Start it again, send 100 requests, and look at the list of goroutines. Then stop it with `kill $(cat pid)`, otherwise the ports are still taken in step 2.

2. Repair the leak with a buffer. Build, start, send 100 requests, wait a second. How many goroutines are there now?

   ```bash
   cd ~/code/leaky
   sed -i 's/answer := make(chan int)/answer := make(chan int, 1)/' main.go
   go build -o leaky main.go && (./leaky > log.txt 2>&1 & echo $! > pid)
   sleep 0.5
   for i in $(seq 100); do curl -s -o /dev/null http://127.0.0.1:8080/price; done
   sleep 1
   curl -s 'http://127.0.0.1:6060/debug/pprof/goroutineleak?debug=1' | head -1
   curl -s 'http://127.0.0.1:6060/debug/pprof/goroutine?debug=1' | head -1
   kill $(cat pid)
   ```

   ```text title="Example run"
   goroutineleak profile: total 0
   goroutine profile: total 4
   ```

3. Make the directory a module: `go mod init example.com/leaky`. Then write a test for `price` in `main_test.go`, with `synctest` and `httptest.NewRecorder()`. The recorder is a false guest: it remembers the status and the text of the answer. `httptest.NewRequest(method, address, nil)` makes a question without a network. It should fail with the old version and pass with the new one.

   <details>
   <summary>A possible test</summary>

   ```go norun
   func TestPriceLeavesNobody(t *testing.T) {
   	synctest.Test(t, func(t *testing.T) {
   		rec := httptest.NewRecorder()
   		price(rec, httptest.NewRequest(http.MethodGet, "/price", nil))
   		if rec.Code != http.StatusGatewayTimeout {
   			t.Errorf("status %d, want 504", rec.Code)
   		}
   		time.Sleep(time.Minute) // time enough for everybody to go home
   	})
   }
   ```

   The last line lets the slow supplier finish. If the goroutine is still waiting to deliver after that minute, the bubble ends with an error: that is the leak.

   </details>

4. `kill -QUIT` from the lesson on [debugging](/programming/go/19-debugging/#look-into-a-running-program) shows the same list without pprof. When would you use which one?

## Exercises

**Recall**

1. What is a goroutine leak?
2. What does the profile `goroutineleak` prove, and what can it not see?
3. When does the clock in a `synctest` bubble jump?

**Apply**

4. Build a leak with `for range ch` that nobody closes. Find it with the profile.
5. Test the function `retry` from the [last lesson](/programming/go/24-patterns/#try-again-but-politely) with real pauses of several seconds, in a bubble. Check the time that has passed.
6. Write a test that fails if a function leaves goroutines behind, without `synctest`, only with `runtime.NumGoroutine()`. What makes it unreliable?

**Troubleshoot**

7. 2,000 goroutines at `[IO wait]`, in `net/http.(*persistConn).readLoop`. What was forgotten?
8. A test in a bubble hangs forever. Name two reasons.
9. Requests hang, 500 goroutines at `sync.(*Mutex).Lock`, one at `net.(*netFD).Read`, called by the same package. Explain it.

**Design**

10. Which alarm would you set for goroutines? "More than 10,000"?
11. A library that you use leaks one goroutine for each call. You can't change it. What do you do?
12. Where do you put the pprof pages of a service, and how do you get to them from your laptop?

<details>
<summary>Solutions</summary>

1. A goroutine that waits forever and is never cleaned up, together with everything it holds.
2. It proves that nobody can reach the channel or lock any more. It does not see those that wait at something still reachable, or for the network.
3. When all goroutines in the bubble wait for something inside the bubble: a channel, a `WaitGroup`, `Sleep`. (A `Mutex` doesn't count.)
4. `ch := make(chan int)`, `go func() { for range ch { } }()`, then forget `ch`. The profile shows the line with `range`.
5. In the bubble: `start := time.Now()`, call `retry`, and compare `time.Since(start)` with the expected range. (Chance is still in the pauses, so check from ... to.)
6. The number before and after, with a short pause. Goroutines of the library or of other tests come and go, and "short" is never the right length.
7. Closing the body of the answers: `defer resp.Body.Close()`. Also reading them to the end, so that the connection can be used again.
8. Something in it waits for the outside world (network, file, a channel from outside), or a goroutine works in an endless loop without waiting.
9. Somebody holds the lock and waits for the network. All others wait for the lock. No network under a lock.
10. Better a trend: "twice as many as at the same time last week", or "rising for six hours". Fixed numbers fit no service for long.
11. Report it, look for a newer version, limit the calls, or run it in a process of its own that can be restarted.
12. On a port of their own, bound to `127.0.0.1`, so that nobody outside sees them. From the laptop, an SSH tunnel leads there: `ssh -L 6060:127.0.0.1:6060 server`. (In Kubernetes: `kubectl port-forward`.)

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/25-concurrency-faults/break.sh`. It makes `~/code/broken25`. Start it with `go test`.

**What Lena reports:** "The board that shows the news to all screens works. But the tests say something about goroutines that are left. I have no idea which ones."

Two goroutines are left behind, for two different reasons. The tests must be green, and stay so with `go test -race -count=50`.

<details>
<summary>Solution</summary>

1. `TestClose`: the goroutine in `NewBoard` runs over `range b.news`, and `Close` does not close this channel. Write `close(b.news)` in `Close`.
2. `TestSlowScreen`: `Ask` leaves a goroutine behind that wants to send its answer after the timeout. Give the channel a buffer: `make(chan string, 1)`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Who cleans up a goroutine that waits forever?
- The garbage collector
- The scheduler
+ Nobody
! It counts as alive, with everything that it holds.

? Which profile shows only goroutines that can never wake up again? Type its name.
= goroutineleak
! It exists for everybody since Go 1.27.

? After a timeout, a goroutine wants to send its answer. What prevents the leak?
+ A channel with a buffer of 1
- A longer timeout
- `runtime.GC()`
! The answer is put down, and the goroutine ends.

? Some requests hang, there is no message about a deadlock. Why?
- It cannot be a deadlock then
+ Go only notices it if all goroutines are asleep
- The message is only in the log
! In a service, somebody is always awake.

? 499 goroutines stand at `Lock`, one stands somewhere else. Which one is interesting?
- The oldest one at `Lock`
+ The one that stands somewhere else
- All of them
! It probably holds the lock.

? How long does a test with `time.Sleep(time.Hour)` take in a `synctest` bubble?
- An hour
+ Nearly no time
- One second
! The clock jumps when all are waiting.

? What does `synctest.Wait()` do?
- It waits for one second
+ It waits until all others in the bubble have done what they can at this moment
- It ends the bubble
! Then you can look without a race.

? What must not be used inside a bubble?
- Channels
- Timers
+ A real network
! The clock can't jump while somebody waits for the world outside.

? Where may the pages of pprof be reachable?
- On the public address, for quick help
+ Only from inside, for example on `127.0.0.1`
- Nowhere
! They show the inside of the program.

? You found the place by adding a `Sleep`. What next?
- Leave the `Sleep` in, it helps
+ Remove it, repair the reason, write a test
- Make the `Sleep` longer
! A pause only makes the mistake rare.
```

## Common mistakes

- **Restarting instead of asking.** Save the list of goroutines **before** the restart.
- **Raising the memory limit.** The leak also fits into 4 GB, it only takes longer.
- **`Sleep` as a repair.**
- **No test for the case "nobody listens any more".**
- **pprof on the public port**, by the import in the default server.

## In production

- **Three lines in each dashboard:** goroutines, memory, open files. If all three rise together, it is a leak of connections.
- **Compare two profiles:** `go tool pprof -base old.pb.gz new.pb.gz` shows only what has been added.
- **Take a profile automatically** when the number passes a limit. At 03:14, you are asleep.

## The same idea in other languages

- **Python:** `asyncio.all_tasks()` lists the tasks, `py-spy dump` shows the stacks of a running process.
- **Rust:** `tokio-console` shows waiting tasks. For time in tests, `tokio::time::pause()` lets the clock jump in the same way.
- **Java:** `jstack` shows all threads and even finds simple deadlocks.

## Oral questions

1. *The memory of a Go service rises for days. How do you go about it?* Strong answer: goroutines or heap, profile, groups, one function, cause, test. ([Worked example](#worked-example-the-price-service))
2. *Name three typical goroutine leaks and their cures.* Strong answer: send after timeout, range without close, pipeline without context, body not closed. ([The most common leaks](#the-most-common-leaks))
3. *How does the leak profile work?* Strong answer: garbage collector, unreachable channel or lock, proof, but not complete. ([Ask a running service](#ask-a-running-service))
4. *How do you test timeouts without waiting?* Strong answer: `synctest`, bubble, clock jumps, `Wait`, no real network. ([Tests](#tests-in-which-time-flies))
5. *How do you find a deadlock in a service?* Strong answer: goroutine list, who holds the lock, stands elsewhere, order of locks. ([Deadlocks](#deadlocks-that-go-does-not-notice))

## Cheat sheet

| Task | Command or code |
| --- | --- |
| How many? | `runtime.NumGoroutine()`, metric `go_goroutines` |
| Pages for questions | `import _ "net/http/pprof"`, own port on `127.0.0.1:6060` |
| Groups | `curl 'localhost:6060/debug/pprof/goroutine?debug=1'` |
| Each one, with time | `...goroutine?debug=2` |
| Proven leaks | `...goroutineleak?debug=1` |
| In the terminal | `go tool pprof http://localhost:6060/debug/pprof/goroutine`, then `top` |
| Artificial time | `synctest.Test(t, func(t *testing.T) { ...; synctest.Wait() })` |
| Hunt | `go test -race -count=100 -cpu=1,2,8` |

## Primary sources

- [Package `testing/synctest`](https://pkg.go.dev/testing/synctest)
- [Package `net/http/pprof`](https://pkg.go.dev/net/http/pprof)
- [The Go blog: Testing concurrent code with testing/synctest](https://go.dev/blog/synctest)
- [Go 1.27 release notes](https://go.dev/doc/go1.27)

```next
The price service has needed 41 MB for three weeks. A flat line, the most beautiful picture in the world.
You now have the whole toolbox: goroutines, channels, contexts, limits, tests. And here comes the question for it: "We have a new firewall," says Tom. "Can you tell me which doors of our servers are open?" 65,535 doors for each server. Please before lunch.
/programming/go/26-project-port-checker/ | Project: port checker
```
