---
title: Goroutines
description: Do many things at the same time. The go statement, waiting with a WaitGroup, collecting results and errors, and the difference between waiting work and thinking work.
sidebar:
  label: Goroutines
  order: 20
---

*Tested with Go 1.27.5 on Linux (x86-64) with 4 processor cores. Time: about 90 minutes with the exercises.*

```story
Every morning, Lena's program asks the four branches: "Is everything fine?" Each answer takes two seconds. The coffee machine heats up in the same time, so nobody minded. Then came the suppliers, the ovens, the cash machines: 40 questions, 80 seconds.
You look into the kitchen. The cook puts the pasta on, and while the water boils, she cuts the tomatoes. Nobody has to tell her that water boils without her looking at it.
Your program stands in front of the pot and stares.
```

```guess
? 40 questions, each one takes two seconds. How long does it take if the program does not stare?
- 80 seconds
- 40 seconds
+ A bit more than two seconds
! All 40 questions are asked at the same moment, and then the program waits **once**. Waiting is no work: one processor core can wait for a hundred thousand things at the same time. This is the reason why Go was invented.
```

## The basics first

The word `go` in front of a call means: "do this, but I will not wait for it". What then runs beside your program is called a **goroutine**:

```go title="ask/main.go"
package main

import (
	"fmt"
	"sync"
	"time"
)

func ask(branch string) {
	time.Sleep(200 * time.Millisecond) // the question takes some time
	fmt.Println(branch, "is fine")
}

func main() {
	branches := []string{"station", "harbour", "market", "airport"}

	start := time.Now()
	for _, b := range branches {
		ask(b)
	}
	fmt.Println("one after the other:", time.Since(start).Round(100*time.Millisecond))

	start = time.Now()
	var wg sync.WaitGroup
	for _, b := range branches {
		wg.Go(func() { ask(b) })
	}
	wg.Wait()
	fmt.Println("all at once:", time.Since(start).Round(100*time.Millisecond))
}
```

```text title="Example run"
station is fine
harbour is fine
market is fine
airport is fine
one after the other: 800ms
market is fine
airport is fine
station is fine
harbour is fine
all at once: 200ms
```

Four times 200 milliseconds became 200 milliseconds. Line by line:

- **`var wg sync.WaitGroup`** is a counter for running tasks. In older code you will see `wg.Add(1)`, which counts one up, and `wg.Done()`, which counts one down. `wg.Go` does both for you.
- **`wg.Go(func() { ... })`** starts the function as a goroutine and counts it.
- **`wg.Wait()`** stops here until all of them have ended.

Look at the **order** of the second part. It is not the one of the list, and it is different on each run. Goroutines come back when they are ready, and nobody promises an order.

```scene
title Start all, wait once
m person 0,0.8 "main" "starts and waits"
a house 60,0 "station" "2 s"
b house 60,0.8 "harbour" "2 s"
c house 60,1.6 "market" "2 s"
step `wg.Go` three times. All questions go out at the same moment. | m>a "go" blue; m>b "go" blue; m>c "go" blue | hi m
step `wg.Wait()`: main sleeps. The answers come in any order. | b>m "fine" green | hi b
step The last answer arrives, and main goes on. In total: 2 seconds. | a>m "fine" green; c>m "fine" green | hi m
```

:::tip[First visit?]
`wg.Go` and `wg.Wait` are enough for many tasks. But read [the three rules](#three-rules) before you use them in a real program. Most problems with goroutines come from breaking one of them.
:::

## Why this matters

A web server with 10,000 guests, a monitoring system with 5,000 targets, a crawler, a chat: they all do mostly the same: **they wait**. For the network, for disks, for people.

In many languages, each waiting costs a whole thread of the operating system, with about a megabyte of reserved memory and a slow switch. A goroutine begins with 2 **kilobytes**. So in Go, you write simple code from top to bottom, "ask, wait, go on", and start it 10,000 times. Docker, Kubernetes and Prometheus are written in Go mainly for this reason.

## Objectives

After this page you can:

- start goroutines and wait for them correctly
- collect results and errors without mixing them up
- say when more goroutines help, and when not
- explain concurrency and parallelism
- keep the number of goroutines under control
- avoid the classic mistakes: ending too early, leaks, lost panics

## Prerequisites

- [Functions](/programming/go/04-functions/): closures
- [Slices](/programming/go/05-slices/)

## Mental model

```mermaid
flowchart LR
  G["goroutines: thousands of small tasks"] --> S["scheduler of Go"] --> T["a few threads of the system"] --> C["processor cores: 4"]
  G -.->|"waits for the network"| W["parked: costs only memory"]
  W -.->|"answer is here"| G
```

Goroutines are orders on slips of paper. The threads are the cooks. If an order has to wait for the oven, the slip is put aside, and the cook takes the next one. Who gets what and when is decided by the **scheduler**, a part of every Go program. Later, you will [look inside it](/programming/go/35-scheduler/).

## In depth

### `main` does not wait

```go title="early/main.go"
package main

import (
	"fmt"
	"time"
)

func main() {
	go func() {
		time.Sleep(10 * time.Millisecond)
		fmt.Println("I am never seen")
	}()
	fmt.Println("main is done")
}
```

```text
main is done
```

When `main` ends, the program ends, and all goroutines die in the middle of a word. Nobody asks them. The goroutine needed only ten milliseconds more.

Some people then write `time.Sleep(time.Second)`. This is hope, not waiting: too long on good days, and too short on bad ones. **Wait for the goroutine, not for the clock.**

### Three rules

1. **Whoever starts a goroutine must know how it ends.** If you can't say when it ends, do not start it.
2. **Somebody waits for it.** `wg.Wait()`, or a channel, or a context.
3. **Two goroutines never write to the same thing without protection.** This is the subject of [lesson 22](/programming/go/22-shared-memory/).

4. **In a package for others, let the caller decide.** Offer a normal function, `Lookup(ctx, name) (Result, error)`, and start nothing behind their back. Whoever wants to have it at the same time writes `go` or `errgroup` around it. The other way round doesn't work: nobody can take a hidden goroutine out again.

(And may several goroutines print? One `fmt.Println` hands over its line in one piece, so on the screen lines normally stay whole. But into a `bytes.Buffer` or a `bufio.Writer`, it's a data race.)

### Collect results

A goroutine cannot `return` anything to you. The simplest way: a slice with a place for each one.

```go title="results/main.go"
package main

import (
	"errors"
	"fmt"
	"sync"
	"time"
)

type answer struct {
	branch string
	guests int
	err    error
}

func guests(branch string) (int, error) {
	time.Sleep(50 * time.Millisecond)
	if branch == "market" {
		return 0, errors.New("no answer")
	}
	return len(branch) * 3, nil
}

func main() {
	branches := []string{"station", "harbour", "market", "airport"}
	answers := make([]answer, len(branches))

	var wg sync.WaitGroup
	for i, b := range branches {
		wg.Go(func() {
			n, err := guests(b)
			answers[i] = answer{b, n, err}
		})
	}
	wg.Wait()

	total := 0
	for _, a := range answers {
		if a.err != nil {
			fmt.Println(a.branch, "error:", a.err)
			continue
		}
		fmt.Println(a.branch, a.guests)
		total += a.guests
	}
	fmt.Println("total", total)
}
```

```text
station 21
harbour 21
market error: no answer
airport 21
total 63
```

Each goroutine writes only to **its own** place, `answers[i]`. So they do not disturb each other, and the order of the list stays. And: `main` reads only **after** `wg.Wait()`.

Do **not** do this in a goroutine: `answers = append(answers, ...)` or `total += n`. Several goroutines would change the same variable. Sometimes it works, and sometimes an answer is lost.

### Each round has its own variable

In old code, you often see `b := b` in the loop, or `go func(b string) { ... }(b)`. Before Go 1.22, all rounds shared **one** variable `b`, and all goroutines saw the last value. Since then, each round gets a new one, and this is no longer needed. It depends on the `go` line in `go.mod`: if there is an older version, the old rule applies.

What stands in the brackets is calculated **at once**, by the one who writes `go`. Only the inside of the function runs later. So with `go func(v int) { ... }(n)`, `v` is the `n` of this moment, whatever happens to `n` afterwards. A function without a parameter, which simply uses `n`, sees whatever `n` is when it gets there. It is the same rule as with `defer`.

### Waiting work and thinking work

```guess
? Your computer has 4 cores. You calculate a hard thing 8 times, with 8 goroutines. How much faster is it than one after the other?
- 8 times
+ At most 4 times
- Not at all
! Calculating needs a core. Four cores can calculate four things at the same time, and the rest stands in the queue. For **waiting**, there is no such limit.
```

```go title="work/main.go"
package main

import (
	"fmt"
	"runtime"
	"sync"
	"time"
)

func think() {
	x := 1
	for i := range 200_000_000 {
		x = x*31 + i
	}
	if x == 42 {
		fmt.Println("never")
	}
}

func rest() { time.Sleep(100 * time.Millisecond) }

func measure(name string, n int, f func()) {
	start := time.Now()
	var wg sync.WaitGroup
	for range n {
		wg.Go(f)
	}
	wg.Wait()
	fmt.Printf("%-6s %5d at once: %v\n", name, n, time.Since(start).Round(10*time.Millisecond))
}

func main() {
	fmt.Println("cores:", runtime.GOMAXPROCS(0)) // 0 only asks, a larger number would set it
	for _, n := range []int{1, 4, 8, 16} {
		measure("think", n, think)
	}
	for _, n := range []int{1, 4, 1000, 10000} {
		measure("rest", n, rest)
	}
}
```

```text title="Example run"
cores: 4
think      1 at once: 220ms
think      4 at once: 340ms
think      8 at once: 540ms
think     16 at once: 1.05s
rest       1 at once: 100ms
rest       4 at once: 100ms
rest    1000 at once: 100ms
rest   10000 at once: 120ms
```

Up to 4, thinking takes only a little longer, because neighbouring cores share some parts of the processor. After that, twice the work needs twice the time. But 10,000 waiting ones need hardly more than one.

- **Waiting work** (network, disk, database): many goroutines help a lot. The limit is what the **other side** can bear.
- **Thinking work** (compressing, encrypting, calculating): as many goroutines as cores. More of them only stand in the queue.

**`GOMAXPROCS`** is the number of cores that Go uses. In a container, Go looks at the CPU limit by itself. With a limit of 2 CPUs on a machine with 64 cores, the value is 2.

**Concurrency** means: many things are under way. **Parallelism** means: many things happen at the same moment. One cook with five pots is concurrent. Five cooks are parallel. Your code is written concurrently, and how much of it really runs in parallel is decided by the machine.

### What does a goroutine cost?

```go title="many/main.go"
package main

import (
	"fmt"
	"runtime"
	"sync"
	"time"
)

func main() {
	var before, after runtime.MemStats
	runtime.ReadMemStats(&before)

	stop := make(chan struct{})
	var wg sync.WaitGroup
	start := time.Now()
	const n = 100_000
	for range n {
		wg.Go(func() { <-stop })
	}
	fmt.Println("started in", time.Since(start).Round(10*time.Millisecond))

	runtime.ReadMemStats(&after)
	fmt.Println("goroutines:", runtime.NumGoroutine())
	fmt.Println("bytes for each:", (after.Sys-before.Sys)/n)

	close(stop)
	wg.Wait()
	fmt.Println("goroutines:", runtime.NumGoroutine())
}
```

```text title="Example run"
started in 320ms
goroutines: 100001
bytes for each: 2718
goroutines: 2
```

A hundred thousand goroutines, in a fraction of a second, with a few kilobytes for each one. (`Sys` is all the memory that Go got from the system. The difference before and after, divided by `n`, is the price of one.) (`<-stop` waits until `stop` is closed. This is a channel, the subject of the next lesson.) At the end, one or two may still be on their way out. `runtime.NumGoroutine()` is a number that you should show in every service: if it grows forever, something never ends.

### Not all at once: a limit

40,000 questions at the same moment? You can do it. But the server on the other side can't. And your system has a limit for open files. A limit is nearly always needed. The short way is the package `errgroup` from the module `golang.org/x/sync`, which everybody uses:

```bash
mkdir -p ~/code/group && cd ~/code/group
go mod init example.com/group
cat > main.go <<'END'
package main

import (
	"fmt"
	"sync/atomic"
	"time"

	"golang.org/x/sync/errgroup"
)

func main() {
	var running, highest atomic.Int64
	var g errgroup.Group
	g.SetLimit(5)
	for i := range 40 {
		g.Go(func() error {
			now := running.Add(1)
			defer running.Add(-1)
			// Only for the example: remember the highest number (lesson 22).
			for h := highest.Load(); now > h && !highest.CompareAndSwap(h, now); h = highest.Load() {
			}
			time.Sleep(10 * time.Millisecond)
			if i == 7 {
				return fmt.Errorf("supplier %d: no answer", i)
			}
			return nil
		})
	}
	fmt.Println("error:", g.Wait())
	fmt.Println("at most", highest.Load(), "at once")
}
END
go mod tidy 2>/dev/null && go run .
```

```text
go: creating new go.mod: module example.com/group
error: supplier 7: no answer
at most 5 at once
```

- **`g.SetLimit(5)`**: at most five at the same time. `g.Go` waits if five are running.
- **`g.TryGo(f)`** never waits: if a place is free, it starts `f` and returns `true`. If not, it starts nothing and returns `false`. Good for "we're full, come back later".
- **The function returns an error**, and `g.Wait()` gives you the **first** one.
- (The lines with `atomic` only count for this example. They come in lesson 22.)

With `errgroup.WithContext`, the first error also stops the others. For this, you need [Context](/programming/go/23-context/).

### A panic in a goroutine ends everything

A panic in **any** goroutine ends the **whole program**. A `recover` in `main` doesn't help, because it only sees its own goroutine. In a server, each task that runs foreign code gets its own `defer` with `recover` at the beginning. The web server of Go does this for each request. But if you start a goroutine **in** a request, it is your job.

### Goroutines that never end

A goroutine that waits forever is never cleaned up. The garbage collector does not touch it. This is called a **goroutine leak**. A few per minute, and after a week, the memory is full. How this happens and how to find it is in [Concurrency faults](/programming/go/25-concurrency-faults/). For now, remember rule 1. (It can only end itself. The normal way is `return`. `runtime.Goexit()` ends it from a function deep inside, and still runs all its `defer`s. That's how `t.Fatal` works.)

## Worked example: the morning check

**Step 1: what do we want?** For each branch: name, status, time. In the order of the list. The whole check in about the time of the slowest one. A dead branch must not stop the others.

**Step 2: what is the work?** Waiting for the network. So one goroutine for each question is right, with a limit for later.

**Step 3: who owns what?** Each goroutine owns its place in the slice. `main` reads after `Wait`.

The program needs a little HTTP. You will learn it in lessons 29 and 30. Today, this is enough:

| Part | What it does |
| --- | --- |
| `httptest.NewServer(...)` | starts a small web server for this example. `srv.URL` is its address |
| `func(w http.ResponseWriter, r *http.Request)` | is called for each request. `r` is the question, `w` is where the answer goes |
| `http.Error(w, text, number)` | answers with an error |
| `client.Get(url)` | asks, and gives back the answer or an error |
| `resp.Body.Close()` | "I'm done with the answer" |

```go title="morning/main.go"
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"sync"
	"time"
)

type result struct {
	name string
	text string
	took time.Duration
}

func check(client *http.Client, name, url string) result {
	start := time.Now()
	r := result{name: name}
	resp, err := client.Get(url)
	r.took = time.Since(start)
	if err != nil {
		r.text = "DOWN"
		return r
	}
	defer resp.Body.Close()
	r.text = resp.Status
	return r
}

func main() {
	// A small server plays the branches. /slow needs 300 ms.
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/slow":
			time.Sleep(300 * time.Millisecond)
		case "/ill":
			http.Error(w, "oven too hot", http.StatusInternalServerError)
		}
	}))
	defer srv.Close()

	branches := []struct{ name, url string }{
		{"station", srv.URL + "/ok"},
		{"harbour", srv.URL + "/slow"},
		{"market", srv.URL + "/ill"},
		{"airport", "http://127.0.0.1:1/"},
	}

	client := &http.Client{Timeout: 2 * time.Second}
	results := make([]result, len(branches))
	start := time.Now()

	var wg sync.WaitGroup
	for i, b := range branches {
		wg.Go(func() { results[i] = check(client, b.name, b.url) })
	}
	wg.Wait()

	for _, r := range results {
		fmt.Printf("%-8s %-26s %v\n", r.name, r.text, r.took.Round(100*time.Millisecond))
	}
	fmt.Println("all together:", time.Since(start).Round(100*time.Millisecond))
}
```

```text
station  200 OK                     0s
harbour  200 OK                     300ms
market   500 Internal Server Error  0s
airport  DOWN                       0s
all together: 300ms
```

**Step 4: look at the timeout.** Without `Timeout`, a branch that accepts the connection and then says nothing would stop the whole report forever. **Everything that waits needs an end.** `httptest.NewServer` is a real little web server for tests and examples.

## Demo lab: feel the difference

Time: 20 minutes.

1. Compress four files, first one after the other, then at once. Compressing is thinking work:

   ```bash
   mkdir -p ~/code/zip && cd ~/code/zip
   cat > main.go <<'END'
   package main

   import (
   	"compress/gzip"
   	"fmt"
   	"io"
   	"math/rand/v2"
   	"sync"
   	"time"
   )

   func squeeze(seed uint64) {
   	r := rand.New(rand.NewPCG(seed, 0)) // chance with a start value: the same each time
   	z, _ := gzip.NewWriterLevel(io.Discard, gzip.BestCompression) // much work, result thrown away
   	buf := make([]byte, 64*1024)
   	for range 100 {
   		for i := range buf {
   			buf[i] = byte('a' + r.IntN(8)) // one of the letters a to h
   		}
   		z.Write(buf)
   	}
   	z.Close()
   }

   func main() {
   	start := time.Now()
   	for i := range 4 {
   		squeeze(uint64(i))
   	}
   	fmt.Println("one after the other:", time.Since(start).Round(10*time.Millisecond))

   	start = time.Now()
   	var wg sync.WaitGroup
   	for i := range 4 {
   		wg.Go(func() { squeeze(uint64(i)) })
   	}
   	wg.Wait()
   	fmt.Println("all at once:        ", time.Since(start).Round(10*time.Millisecond))
   }
   END
   go build -o zip main.go && ./zip
   ```

   ```text title="Example run"
   one after the other: 3.47s
   all at once:         1.25s
   ```

2. Now give Go only one core: `GOMAXPROCS=1 ./zip`. Before you press Enter: what do you expect? Then `GOMAXPROCS=2 ./zip`.

3. Replace both `squeeze(uint64(i))` with `time.Sleep(200 * time.Millisecond)`, and both `for i := range 4` with `for range 4`, because nobody uses `i` any more. Build again with `go build -o zip main.go`, and repeat step 2. Explain the difference in one sentence.

## Exercises

**Recall**

1. What happens to running goroutines when `main` ends?
2. What are the three rules?
3. What is the difference between concurrency and parallelism?

**Apply**

4. Write a program that adds up the numbers from 1 to 100 million with 4 goroutines. Each one gets a quarter and writes its sum to its own place.
5. Change the morning check so that it reads the addresses from the command line.
6. Print the number of goroutines before, during and after `wg.Wait()`.

**Troubleshoot**

7. A program with `go save(order)` as its last line loses the last order from time to time. Why?
8. `total += n` in ten goroutines. The sum is sometimes too low. What is the reason?
9. After the change to 500 goroutines, you see `too many open files`. What do you do?

**Design**

10. You must resize 10,000 pictures. How many goroutines do you use?
11. You must ask 10,000 servers. How many now?
12. A colleague starts a goroutine in a function of a library and says nothing about it in the comment. What do you ask?

<details>
<summary>Solutions</summary>

1. They are ended at once, without being asked.
2. Know how it ends. Somebody waits for it. No shared writing without protection.
3. Many things under way, and many things at the same moment.
4. For example:

    ```go
    package main

    import (
    	"fmt"
    	"sync"
    )

    func main() {
    	const n, parts = 100_000_000, 4
    	sums := make([]int, parts)
    	var wg sync.WaitGroup
    	for p := range parts {
    		wg.Go(func() {
    			sum := 0
    			for i := p*n/parts + 1; i <= (p+1)*n/parts; i++ {
    				sum += i
    			}
    			sums[p] = sum
    		})
    	}
    	wg.Wait()
    	total := 0
    	for _, s := range sums {
    		total += s
    	}
    	fmt.Println(total)
    }
    ```

    ```text
    5000000050000000
    ```

    The own variable `sum` in the goroutine is faster than adding to `sums[p]` each time. The cores would fight over the same piece of memory.

5. `os.Args[1:]` in place of the list.
6. `runtime.NumGoroutine()`: 1, then 1 plus the number of tasks, then 1 again.
7. `main` ends before `save` is ready. Use a `WaitGroup`, or call it without `go`.
8. `total += n` is three steps: read, add, write. Two goroutines read the same old value, and one result is lost. Collect in a slice, or protect the variable.
9. Set a limit, for example with `errgroup` and `SetLimit(50)`. And check that each answer is closed.
10. As many as cores: `runtime.GOMAXPROCS(0)`. It is thinking work, and each picture needs memory.
11. Much more, for example 100 to 500, because it is waiting work. The limit is set by open files, memory and good manners towards the network.
12. When does it end? How do I stop it? What happens if it panics?

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/20-goroutines/break.sh`. It makes `~/code/broken20`.

**What Lena reports:** "The report should show 100 orders and a sum of 5050. It shows `orders 0, sum 0`. When I put a pause in, it shows 97, or 99, or sometimes 100. And it changes each time."

Repair it without any pause. It should print `orders 100, sum 5050` a hundred times in a row: `for i in $(seq 100); do go run . ; done | sort | uniq -c` (or build it first, that's faster).

<details>
<summary>Solution</summary>

1. Nobody waits. Use a `sync.WaitGroup` with `wg.Go` and `wg.Wait()` before the output.
2. All goroutines call `append` on the same slice. Two of them take the same free place, and one order is lost. Make the slice with its full length before, `done := make([]int, 100)`, and let each one write to `done[i-1]`: the orders count from 1, the places in the slice from 0.

`go run -race .` shows the second mistake at once: `WARNING: DATA RACE`. It is the subject of lesson 22.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which word starts a goroutine? Type it.
= go
! `wg.Go` does it for you, and counts too.

? What happens when `main` ends?
- The program waits for all goroutines
+ The program ends, and all goroutines with it
- The goroutines go on in the background
! That's why somebody must wait.

? Which method of a `WaitGroup` waits for all? Type it.
= Wait
= Wait()
= wg.Wait()
! It returns when the counter is zero.

? In which order do four goroutines finish?
- In the order of their start
- In the opposite order
+ In any order
! Never rely on it.

? You ask 1000 servers, each one needs one second. Two cores. How long does it take with 1000 goroutines?
- 1000 seconds
- 500 seconds
+ A little more than one second
! Waiting needs no core.

? You calculate 1000 heavy things on 4 cores. How many goroutines are sensible?
+ 4
- 1000
- 1
! More of them only stand in the queue.

? How do several goroutines deliver results safely?
- All of them call `append` on one slice
+ Each one writes to its own place of a slice
- With `return`
! And you read only after `Wait`.

? A goroutine panics and nobody recovers there. What happens?
- Only this goroutine ends
+ The whole program ends
- `main` gets an error
! `recover` works only in the same goroutine.

? How much memory does a new goroutine need, about?
+ A few kilobytes
- One megabyte
- 64 bytes
! It begins with 2 KB and grows if needed.

? What is `time.Sleep(time.Second)` before the end of `main`?
- A safe way of waiting
+ Hope
- The recommended way for tests
! Wait for the goroutine, not for the clock.
```

## Common mistakes

- **Starting without waiting.**
- **`append`, `+=` or a map** used by several goroutines.
- **One `Done` too many** (in older code): `panic: sync: negative WaitGroup counter`. Usually there is a `defer wg.Done()`, and another `wg.Done()` further down.
- **`wg.Add(1)` inside the goroutine** (in older code). Then `Wait` may be faster than `Add`. With `wg.Go`, this can't happen.
- **New tasks while somebody is already waiting.** If the counter is at 0, `Wait` returns at once and doesn't see what comes later. With `wg.Go` too. Think of closing time: `Wait` returns, the program ends, and in this moment another request starts a task. So first close the door, then wait. A `closed` flag and the `wg.Go` belong under the same [lock](/programming/go/22-shared-memory/): `Submit` takes it, looks at `closed`, and starts. `Shutdown` takes it, sets `closed`, lets go, and only then calls `Wait`.
- **No limit** for work that comes from outside.
- **Goroutines for tiny tasks.** Starting costs more than adding two numbers.
- **No timeout** on something that waits.

## In production

- **Show the number of goroutines** as a metric: `go_goroutines` in Prometheus. A line that only goes up is a leak.
- **CPU limits in containers:** with a limit of 0.5, a program is stopped for a part of the time, even if it has many goroutines. Thinking work then takes long, and this looks like a slow network.
- **The other side counts too.** A thousand questions at once are an attack for a small server.

## The same idea in other languages

- **[Python](/programming/python/30-asyncio/):** `asyncio` with `async` and `await` for waiting work, processes for thinking work. In Go, one tool does both, and functions need no special colour.
- **[Rust](/programming/rust/28-threads-and-channels/):** `std::thread` for threads of the system, `tokio::spawn` for light tasks. The compiler refuses unprotected sharing completely.
- **Java:** since version 21, there are virtual threads, which are very close to goroutines.
- **Shell:** `cmd & cmd & wait` is the same idea with whole processes.

## Oral questions

1. *What is a goroutine, and how does it differ from a thread?* Strong answer: light, starts with 2 KB, scheduled by Go on a few threads, waiting ones are parked. ([Mental model](#mental-model))
2. *Concurrency or parallelism?* Strong answer: under way or at the same moment, cook with pots, `GOMAXPROCS`. ([Waiting and thinking](#waiting-work-and-thinking-work))
3. *How many goroutines are right?* Strong answer: kind of work, cores or what the other side bears, limit. ([A limit](#not-all-at-once-a-limit))
4. *How do you get results and errors out of goroutines?* Strong answer: own place in a slice, channel, errgroup, read after waiting. ([Collect results](#collect-results))
5. *What is a goroutine leak?* Strong answer: waits forever, never cleaned up, know the end before the start, `NumGoroutine`. ([Never end](#goroutines-that-never-end))

## Cheat sheet

| Task | Code |
| --- | --- |
| Start | `go f(x)` |
| Start and count | `var wg sync.WaitGroup`, `wg.Go(func() { f(x) })` |
| Wait | `wg.Wait()` |
| Older form | `wg.Add(1); go func() { defer wg.Done(); f(x) }()` |
| Results | `out := make([]T, n)`, each goroutine writes `out[i]` |
| With limit and error | `var g errgroup.Group; g.SetLimit(5); g.Go(func() error { ... }); err := g.Wait()` |
| Number of goroutines | `runtime.NumGoroutine()` |
| Cores that Go uses | `runtime.GOMAXPROCS(0)` |

## Primary sources

- [Effective Go: concurrency](https://go.dev/doc/effective_go#concurrency)
- [Package `sync`: WaitGroup](https://pkg.go.dev/sync#WaitGroup)
- [Rob Pike: Concurrency is not parallelism](https://go.dev/blog/waza-talk)
- [errgroup](https://pkg.go.dev/golang.org/x/sync/errgroup)

```next
40 questions in the time of one. The morning check is ready before the kettle boils.
But so far, your goroutines are lonely. They start, work and end, without a word to each other. In a real kitchen, somebody calls "table 4, two lattes!", and somebody else hears it. How do goroutines talk?
/programming/go/21-channels/ | Channels
```
