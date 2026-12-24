---
title: Concurrency patterns
description: The recipes that experienced people use again and again. Worker pool, pipeline, semaphore, rate limit, retry with backoff, circuit breaker, batching and broadcast.
sidebar:
  label: Concurrency patterns
  order: 24
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
Before the big festival, Mira draws her plan on a paper tablecloth. Two people at the counter, one line. Three cooks for all orders. The dishwasher starts only when it is full. If the baker doesn't answer the phone three times, nobody calls him for ten minutes.
"Where did you learn that?" you ask. "Nowhere," she says. "Everybody who has survived a festival does it like this."
You look at the tablecloth. It is a drawing of your program.
```

```guess
? The supplier's server is down. All 200 of your services try again at once, every second. What happens when it comes back?
- Everything is fine again
+ It falls over again at once
! At the moment when it comes back, it is hit by all requests that have piled up. This is called a **retry storm**. The cure is one of the recipes of this page: wait longer each time, and by chance not all at the same moment.
```

## The basics first

A pattern is a recipe: a problem that appears again and again, and a form that has proven itself. The most important one is the **worker pool**: many tasks, few workers.

```go title="pool/main.go"
package main

import (
	"fmt"
	"sync"
	"time"
)

func pool[In, Out any](workers int, tasks []In, work func(In) Out) []Out {
	out := make([]Out, len(tasks))
	next := make(chan int)
	var wg sync.WaitGroup
	for range workers {
		wg.Go(func() {
			for i := range next {
				out[i] = work(tasks[i])
			}
		})
	}
	for i := range tasks {
		next <- i
	}
	close(next)
	wg.Wait()
	return out
}

func main() {
	tables := []int{1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}
	start := time.Now()
	bills := pool(3, tables, func(t int) string {
		time.Sleep(50 * time.Millisecond)
		return fmt.Sprintf("bill %d", t)
	})
	fmt.Println(bills[0], "...", bills[11], "in", time.Since(start).Round(50*time.Millisecond))
}
```

```text
bill 1 ... bill 12 in 200ms
```

12 tasks, 3 workers, 50 ms for each task: 4 rounds, 200 ms. Everything you have learned is in these lines: a channel distributes, `close` says "that's all", the `WaitGroup` waits, and each result has its own place.

```scene
title Three workers, one queue
q list 0,0.8 "tasks" "12 tables"
c pipe 35,0.8 "next" "channel"
a person 75,0 "worker 1" "busy"
b person 75,0.8 "worker 2" "free"
d person 75,1.6 "worker 3" "busy"
step The tasks go into one channel. | q>c "table 5" blue | hi c
step Whoever is free takes the next one. Nobody has to distribute them. | c>b "table 5" green | hi b
step If one task takes long, the others simply take more. No worker stands around. | c>a "table 6" green; c>d "table 7" green | hi a,d
```

:::tip[First visit?]
Take the pool, the [semaphore](#semaphore-at-most-n-at-once) and [retry with backoff](#try-again-but-politely) with you. You will need them in the very first service. Look up the others when the problem appears.
:::

## Why this matters

You can invent your own form for each program. It will probably have a mistake that others made and repaired ten years ago: the last value is lost, a goroutine stays behind, an error disappears. If you use a known pattern, you get the repairs for free. And the next reader says after two lines: "ah, a pool".

## Objectives

After this page you can:

- choose between a pool, a semaphore and `errgroup`
- build a pipeline that can be stopped
- limit how often something happens per second
- try again without making things worse
- protect a sick neighbour with a circuit breaker
- collect small things into big packets
- tell many goroutines about a change

## Prerequisites

- Lessons [20](/programming/go/20-goroutines/) to [23](/programming/go/23-context/)

## Mental model

```boxes
title Which recipe for which problem?
row too many at once
seg pool, semaphore | limit the number | blue
row too often per second
seg rate limit | limit the speed | green
row it fails sometimes
seg retry with backoff | patience | orange
row it fails all the time
seg circuit breaker | leave it alone | red
row many tiny things
seg batching | collect | purple
```

## In depth

### Semaphore: at most n at once

A **semaphore** is a bowl with n tokens. Whoever wants to work takes one, and puts it back afterwards. In Go, it is a channel with a buffer:

```go title="semaphore/main.go"
package main

import (
	"fmt"
	"sync"
	"sync/atomic"
	"time"
)

func main() {
	tokens := make(chan struct{}, 3)
	var inside, most atomic.Int64

	var wg sync.WaitGroup
	for range 20 {
		wg.Go(func() {
			tokens <- struct{}{}
			defer func() { <-tokens }()

			n := inside.Add(1)
			defer inside.Add(-1)
			if n > most.Load() {
				most.Store(n) // good enough for this look
			}
			time.Sleep(10 * time.Millisecond)
		})
	}
	wg.Wait()
	fmt.Println("never more than", most.Load())
}
```

```text
never more than 3
```

Pool or semaphore? The pool has few goroutines and many tasks. It is right for a stream of work. The semaphore protects **one place** that is reached from everywhere, for example "at most 10 questions to the supplier at the same time", no matter from which request they come. For a known list, `errgroup` with `SetLimit` is the shortest way.

With weights ("this one needs 3 tokens"), there is `golang.org/x/sync/semaphore`.

In code: `sem := semaphore.NewWeighted(100)`, then `sem.Acquire(ctx, 3)` and later `sem.Release(3)`. If somebody asks for more than there is at all, `Acquire` waits until the context ends, so check that before.

**The pool that waits for itself.** Four workers, each has a large order. Each splits its order into small ones, gives them to **the same** pool and waits for them. All four wait now, and nobody is left to do the small ones. Everything stands still, with 0% computing time and without a message. More workers only move the day. Cures: a second pool for the small ones, or do them yourself if nobody is free.

**One large customer, many small ones.** In a single queue, the 10,000 orders of the airport stand before the two of the harbour. More workers don't change that. Give each customer a queue of their own, and let the workers take one from each in turn. This isn't free: you need a lock around a list of queues, must remove empty ones, and each queue needs a limit with a clear "no". The simpler way: at most 10 of the 50 workers for one customer, with a semaphore each. Take the place **before** the order goes into the common queue. If a worker takes the order first and then waits for a place, soon all 50 are waiting for the airport. Its price: if only one customer is there, 40 workers sit idle.

### Pipeline: one hands to the next

Each stage reads from a channel and writes to the next. All stages work at the same time, as in a kitchen: one washes, one cuts, one cooks.

```go title="pipeline/main.go"
package main

import (
	"context"
	"fmt"
	"runtime"
	"strings"
	"time"
)

// stage starts a goroutine that sends f(v) for each v. It ends when in is closed or ctx is done.
func stage[In, Out any](ctx context.Context, in <-chan In, f func(In) Out) <-chan Out {
	out := make(chan Out)
	go func() {
		defer close(out)
		for v := range in {
			select {
			case out <- f(v):
			case <-ctx.Done():
				return
			}
		}
	}()
	return out
}

func source(ctx context.Context, lines ...string) <-chan string {
	out := make(chan string)
	go func() {
		defer close(out)
		for _, l := range lines {
			select {
			case out <- l:
			case <-ctx.Done():
				return
			}
		}
	}()
	return out
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	lines := source(ctx, " latte ", "tea", " cake", "pie")
	clean := stage(ctx, lines, strings.TrimSpace)
	length := stage(ctx, clean, func(s string) int { return len(s) })

	fmt.Println(<-length, <-length)
	cancel() // we have seen enough
	time.Sleep(20 * time.Millisecond)
	fmt.Println("goroutines left:", runtime.NumGoroutine())
}
```

```text
5 3
goroutines left: 1
```

The important line is `case <-ctx.Done()`. Without it, all stages would hang forever as soon as the end stops reading. **Every send in a pipeline needs this second way out.**

A pipeline is worth it if the stages do different things (read, calculate, write) and each one takes time. For `strings.TrimSpace`, it is nonsense: the handing over costs a hundred times more than the work. Then an [iterator](/programming/go/14-iterators/) is right.

### Speed limit: so many per second

"At most 5 requests per second", says the supplier. A **token bucket** gets a new token every 200 ms. Each request takes one. If you save some, you can make a short sprint:

```bash
mkdir -p ~/code/rate && cd ~/code/rate
go mod init example.com/rate
cat > main.go <<'END'
package main

import (
	"context"
	"fmt"
	"time"

	"golang.org/x/time/rate"
)

func main() {
	limit := rate.NewLimiter(rate.Limit(50), 3) // 50 per second, 3 in a sprint
	start := time.Now()
	for i := 1; i <= 8; i++ {
		if err := limit.Wait(context.Background()); err != nil {
			fmt.Println(err)
			return
		}
		fmt.Printf("%d after %v\n", i, time.Since(start).Round(10*time.Millisecond))
	}

	fmt.Println("one more, now?", limit.Allow())
}
END
go mod tidy 2>/dev/null && go run .
```

```text
go: creating new go.mod: module example.com/rate
1 after 0s
2 after 0s
3 after 0s
4 after 20ms
5 after 40ms
6 after 60ms
7 after 80ms
8 after 100ms
one more, now? false
```

The first three go at once (the sprint, called **burst**), then one every 20 ms. `Wait` waits politely, `Allow` only says yes or no. (`Wait(ctx)` calculates **beforehand**. If your turn would come after the deadline of `ctx`, it returns an error at once, `rate: Wait(n=1) would exceed context deadline`, although `ctx.Err()` is still `nil`. Then you have no token, so don't make the call.) The first one is for **your** requests to others, the second one is for requests of others to **you**: "no" then becomes the status 429.

There is a third method, `Reserve`: it takes a token in advance and tells you how long you must wait (`r.Delay()`), and with `r.Cancel()` you give it back.

**Several at once:** `lim.WaitN(ctx, n)` takes `n` tokens in one go. This is how you limit bytes per second. But `n` may not be larger than the sprint: `rate: Wait(n=50) exceeds limiter's burst 10`. So cut your data into pieces of at most `lim.Burst()`. (One token per byte works too, and makes millions of tiny writes.)

**It only counts for this one process.** If your service runs three times, three times as many get through. Either each copy gets a third, which is simple and a bit unfair. Or all ask a common counter, for example in Redis or in the gateway: exact, but one more way, and one more thing that can fail.

### Try again, but politely

```go title="retry2/main.go"
package main

import (
	"context"
	"errors"
	"fmt"
	"math/rand/v2"
	"time"
)

var errPermanent = errors.New("permanent")

// retry calls f until it works, at most attempts times, and doubles the pause each time.
func retry(ctx context.Context, attempts int, pause time.Duration, f func() error) error {
	var err error
	for i := range attempts {
		if err = f(); err == nil || errors.Is(err, errPermanent) {
			return err
		}
		if i == attempts-1 {
			break
		}
		wait := pause/2 + rand.N(pause/2) // half fixed, half chance
		select {
		case <-time.After(wait):
		case <-ctx.Done():
			return errors.Join(ctx.Err(), err)
		}
		pause = min(pause*2, 5*time.Second)
	}
	return fmt.Errorf("gave up after %d attempts: %w", attempts, err)
}

func main() {
	ctx := context.Background()
	calls := 0
	err := retry(ctx, 5, 10*time.Millisecond, func() error {
		if calls++; calls < 4 {
			return errors.New("connection reset")
		}
		return nil
	})
	fmt.Println(calls, err)

	calls = 0
	err = retry(ctx, 3, 10*time.Millisecond, func() error { calls++; return errors.New("still down") })
	fmt.Println(calls, err)

	calls = 0
	err = retry(ctx, 5, 10*time.Millisecond, func() error { calls++; return fmt.Errorf("unknown item: %w", errPermanent) })
	fmt.Println(calls, err)
}
```

```text
4 <nil>
3 gave up after 3 attempts: still down
1 unknown item: permanent
```

Four things make a good retry:

1. **Longer pauses each time** (exponential backoff): 10, 20, 40 ms ... with an upper limit.
2. **Chance** (jitter): so that not all 200 services come at the same moment.
3. **An end**, by number and by context.
4. **Only if it makes sense.** "Unknown item" will still be unknown in ten seconds.

And a fifth one, the most dangerous: **is it allowed to happen twice?** "Read the price": yes. "Take 20 euros from the card": the answer may have been lost **after** the money was taken. Then you need a number for each payment, by which the other side recognizes the second try. This is called **idempotency** and comes back in [A message queue](/programming/go/42-message-queue/).

### Circuit breaker: leave the sick one alone

If the supplier has been down for ten minutes, each request waits for its timeout, and all your workers stand there waiting. A **circuit breaker** is the fuse in the cellar:

```mermaid
stateDiagram-v2
  closed --> open: 3 errors in a row
  open --> half: pause is over
  half --> closed: one try works
  half --> open: it fails again
```

```go title="breaker/main.go"
package main

import (
	"errors"
	"fmt"
	"sync"
	"time"
)

var ErrOpen = errors.New("breaker is open")

// Breaker stops calling f after limit errors in a row, and tries again after pause.
type Breaker struct {
	limit int
	pause time.Duration

	mu     sync.Mutex
	errs   int
	openAt time.Time
}

func (b *Breaker) Do(f func() error) error {
	b.mu.Lock()
	if b.errs >= b.limit {
		if time.Since(b.openAt) < b.pause {
			b.mu.Unlock()
			return ErrOpen
		}
		b.openAt = time.Now() // half open: this one may try, the others wait for another pause
	}
	b.mu.Unlock()

	err := f()

	b.mu.Lock()
	defer b.mu.Unlock()
	if err == nil {
		b.errs = 0
		return nil
	}
	if b.errs++; b.errs >= b.limit {
		b.openAt = time.Now()
	}
	return err
}

func main() {
	b := &Breaker{limit: 3, pause: 50 * time.Millisecond}
	calls, down := 0, true
	ask := func() error {
		calls++
		if down {
			return errors.New("timeout")
		}
		return nil
	}
	for i := 1; i <= 6; i++ {
		fmt.Println(i, b.Do(ask))
	}
	fmt.Println("real calls:", calls)

	down = false
	time.Sleep(60 * time.Millisecond)
	fmt.Println(b.Do(ask), b.Do(ask), "real calls:", calls)
}
```

```text
1 timeout
2 timeout
3 timeout
4 breaker is open
5 breaker is open
6 breaker is open
real calls: 3
<nil> <nil> real calls: 5
```

The gain is double: **you** get your answer at once ("not available at the moment") and can show an older price. And the **other side** gets quiet, and can get up again.

**What counts as an error?** Only what says "the other side is sick": time over, connection refused, 5xx, perhaps 429. **Not** a 404 or 400, that's a healthy answer to a bad question. And not `context.Canceled`, if your own guest has left. Our small breaker counts everything that isn't `nil`. So hand it only the real failures, or one user with wrong inputs switches off the supplier for all.

(In ours, there is one more simplification: if the one try takes longer than `pause`, a second one is let through beside it.)

### Batching: the dishwasher

To save 1000 lines one by one means 1000 trips to the database. Together, it is one. So collect, until the machine is full **or** some time has passed:

```go title="batch/main.go"
package main

import (
	"fmt"
	"time"
)

func batch[T any](in <-chan T, size int, wait time.Duration, flush func([]T)) {
	var buf []T
	timer := time.NewTimer(wait)
	defer timer.Stop()
	out := func() {
		if len(buf) > 0 {
			flush(buf)
			buf = nil
		}
		timer.Reset(wait)
	}
	for {
		select {
		case v, ok := <-in:
			if !ok {
				out()
				return
			}
			if buf = append(buf, v); len(buf) == size {
				out()
			}
		case <-timer.C:
			out()
		}
	}
}

func main() {
	in := make(chan int)
	go func() {
		defer close(in)
		for i := range 7 {
			in <- i
		}
		time.Sleep(50 * time.Millisecond)
		in <- 100
		time.Sleep(50 * time.Millisecond)
		in <- 200
	}()
	batch(in, 5, 20*time.Millisecond, func(v []int) { fmt.Println("save", v) })
}
```

```text
save [0 1 2 3 4]
save [5 6]
save [100]
save [200]
```

A `time.NewTimer` rings **once**, in its channel `C`. `Reset` winds it up again. (Since Go 1.23, no old ring can be left in the channel after `Reset` or `Stop`. The code for emptying it, which you see in older programs, is no longer needed.) So after each packet, the waiting starts from the beginning.

The first packet was full, the second one came because of the time, and the last one because the channel was closed. `buf = nil` after `flush` is important: the receiver may keep the old slice. If you reused it with `buf[:0]`, it would be overwritten under his nose.

### Broadcast: tell everybody

A sent value reaches **one** receiver. "The menu has changed!" should reach all. The simplest form uses the closing as a bell, and hangs up a new bell each time:

```go title="broadcast/main.go"
package main

import (
	"fmt"
	"sync"
)

// Value can be changed, and everybody can wait for the next change.
type Value[T any] struct {
	mu      sync.Mutex
	v       T
	changed chan struct{}
}

func NewValue[T any](v T) *Value[T] {
	return &Value[T]{v: v, changed: make(chan struct{})}
}

func (x *Value[T]) Set(v T) {
	x.mu.Lock()
	defer x.mu.Unlock()
	x.v = v
	close(x.changed)
	x.changed = make(chan struct{})
}

// Get returns the value and a channel that is closed at the next change.
func (x *Value[T]) Get() (T, <-chan struct{}) {
	x.mu.Lock()
	defer x.mu.Unlock()
	return x.v, x.changed
}

func main() {
	menu := NewValue("winter menu")
	var ready, wg sync.WaitGroup
	seen := make([]string, 3)
	for i := range seen {
		ready.Add(1)
		wg.Go(func() {
			_, changed := menu.Get()
			ready.Done()
			<-changed
			seen[i], _ = menu.Get()
		})
	}
	ready.Wait()
	menu.Set("summer menu")
	wg.Wait()
	fmt.Printf("%q\n", seen)
}
```

```text
["summer menu" "summer menu" "summer menu"]
```

What is the second group, `ready`, for? The menu may only change when all three have taken their bell. `ready.Add(1)` counts one up, `ready.Done()` one down, and `ready.Wait()` waits for zero.

Whoever is slow misses changes in between, but always sees the newest state. For a menu, this is right. For orders it is not: each one must arrive. Then you need a queue for each receiver.

### Ask once for all

If 100 requests want the same thing at the same moment, one should fetch it and the others should wait. You have built this in the [safe cache](/programming/go/22-shared-memory/#worked-example-make-the-cache-safe). As a ready part for the waiting, there is `golang.org/x/sync/singleflight`:

```go norun
var group singleflight.Group

v, err, shared := group.Do("menu", func() (any, error) { return loadMenu() })
```

All who call `Do` with the same key **while it is running** get the same result. `shared` says whether somebody else got it too. Two things to know. It is **no cache**: whoever comes a moment later makes it run again. For remembering, you need a cache beside it. And they also share an **error**: if this one attempt fails, all 100 get the error.

## Worked example: an importer for prices

Every night, 10,000 prices come from the supplier's API. Conditions: at most 100 requests per second, the API sometimes hiccups, the database likes packets of 50, and on `SIGTERM` nothing may be half done. **Step 1: which recipes?** Pool (waiting work, several at once), speed limit, retry, batching, context. **Step 2: plug them together:**

```bash
mkdir -p ~/code/importer && cd ~/code/importer
go mod init example.com/importer 2> /dev/null
cat > main.go <<'END'
package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"sync/atomic"
	"time"

	"golang.org/x/time/rate"
)

type price struct{ item, cents int }

var hiccups atomic.Int64

// limit is shared by all workers. The real supplier allows 100 per second:
// rate.NewLimiter(100, 1). Here it is 5000, so that you don't have to wait 20 seconds.
var limit = rate.NewLimiter(5000, 1)

func fetch(_ context.Context, item int) (price, error) {
	time.Sleep(time.Millisecond)
	// Some items fail at every second try.
	if item%100 == 7 && hiccups.Add(1)%2 == 1 {
		return price{}, errors.New("hiccup")
	}
	return price{item, item % 900}, nil
}

func fetchRetry(ctx context.Context, item int) (p price, err error) {
	for i := range 5 {
		if err := limit.Wait(ctx); err != nil { // before every request, also a repeated one
			return p, err
		}
		if p, err = fetch(ctx, item); err == nil {
			return p, nil
		}
		select {
		case <-time.After(time.Millisecond << i): // 1, 2, 4, 8, 16 ms
		case <-ctx.Done():
			return p, ctx.Err()
		}
	}
	return p, fmt.Errorf("item %d: %w", item, err)
}

func run(ctx context.Context, items, workers, size int) (saved, packets, failed int) {
	todo := make(chan int)
	found := make(chan price)
	var failures atomic.Int64

	go func() {
		defer close(todo)
		for i := range items {
			select {
			case todo <- i:
			case <-ctx.Done():
				return
			}
		}
	}()

	var wg sync.WaitGroup
	for range workers {
		wg.Go(func() {
			for i := range todo {
				p, err := fetchRetry(ctx, i)
				if err != nil {
					failures.Add(1)
					continue
				}
				found <- p
			}
		})
	}
	go func() { wg.Wait(); close(found) }()

	var buf []price
	for p := range found {
		if buf = append(buf, p); len(buf) == size {
			saved, packets, buf = saved+len(buf), packets+1, nil // here the packet goes to the database
		}
	}
	if len(buf) > 0 {
		saved, packets = saved+len(buf), packets+1
	}
	return saved, packets, int(failures.Load())
}

func main() {
	fmt.Println(run(context.Background(), 2010, 20, 50))

	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
	defer cancel()
	saved, _, _ := run(ctx, 1_000_000, 20, 50)
	fmt.Println("stopped early, but saved what it had:", saved > 0 && saved < 1_000_000)
}
END
go mod tidy 2> /dev/null
go run .
```

```text
2010 41 0
stopped early, but saved what it had: true
```

All 2010 prices are saved, in 41 packets (40 full ones and one with 10), and none has failed in spite of the hiccups.

**Step 3: why does nobody hang at `found <- p`** when it is stopped early? Because the last stage reads until `found` is closed. It is stopped at the **front**, nothing new comes in, and everything that is under way flows out at the back. This is the cleanest way to stop a pipeline: turn off the tap, let the pipe run empty.

## Demo lab: a storm in the glass

Time: 25 minutes. You see with your own eyes what a retry storm is.

1. A server that can handle 100 requests per 10 ms and is down for the first 100 ms. 300 clients want something:

   ```bash
   mkdir -p ~/code/storm && cd ~/code/storm
   cat > main.go <<'END'
   package main

   import (
   	"fmt"
   	"math/rand/v2"
   	"os"
   	"strings"
   	"sync"
   	"time"
   )

   const slot = 10 * time.Millisecond

   func main() {
   	jitter := len(os.Args) > 1 && os.Args[1] == "jitter"
   	var mu sync.Mutex
   	load := map[int]int{}
   	start := time.Now()

   	ask := func() bool {
   		mu.Lock()
   		defer mu.Unlock()
   		t := int(time.Since(start) / slot)
   		load[t]++
   		return t >= 10 && load[t] <= 100
   	}

   	var wg sync.WaitGroup
   	for range 300 {
   		wg.Go(func() {
   			pause := 20 * time.Millisecond
   			for !ask() {
   				if jitter {
   					time.Sleep(pause/2 + rand.N(pause))
   					pause = min(pause*2, 200*time.Millisecond)
   				} else {
   					time.Sleep(pause)
   				}
   			}
   		})
   	}
   	wg.Wait()
   	total := 0
   	for t := range int(time.Since(start)/slot) + 1 {
   		if n := load[t]; n > 0 {
   			fmt.Printf("%4d ms %4d %s\n", t*10, n, strings.Repeat("#", (n+9)/10))
   			total += n
   		}
   	}
   	fmt.Println("requests in total:", total)
   }
   END
   go build -o storm main.go
   ./storm
   echo
   ./storm jitter
   ```

   ```text title="Example run"
      0 ms  300 ##############################
     20 ms  300 ##############################
     40 ms  300 ##############################
     60 ms  300 ##############################
     80 ms  300 ##############################
    100 ms  300 ##############################
    120 ms  200 ####################
    140 ms  100 ##########
   requests in total: 2100

      0 ms  300 ##############################
     10 ms  125 #############
     20 ms  169 #################
     30 ms   17 ##
     40 ms   51 ######
     50 ms   72 ########
     60 ms   77 ########
     70 ms   62 #######
     80 ms   30 ###
     90 ms   18 ##
    100 ms   15 ##
    110 ms   30 ###
    120 ms   42 #####
    130 ms   41 #####
    140 ms   32 ####
    150 ms   37 ####
    160 ms   30 ###
    170 ms   32 ####
    180 ms   17 ##
    190 ms    8 #
    200 ms    2 #
    210 ms    1 #
    220 ms    2 #
    230 ms    1 #
    240 ms    1 #
    250 ms    2 #
    260 ms    1 #
    270 ms    1 #
    280 ms    1 #
    300 ms    2 #
    320 ms    1 #
    330 ms    1 #
   requests in total: 1221
   ```

2. How to read a line: the time, the number of requests in these 10 ms, and one `#` for every ten. The server works again from 100 ms on, and serves 100 in each slot. So in the first picture 300 come, then the 200 that are left, then 100.

   In the first picture, all 300 come in step, like soldiers on a bridge. In the second one, chance spreads them. And because the pauses also get longer each time, the server gets fewer requests in total.

3. Change the pause to 5 ms without jitter. What happens to the total?

   <details>
   <summary>Answer</summary>

   It gets about three to four times as large. The server is not up any earlier, but everybody asks four times as often in the meantime. Impatience only makes more work.

   </details>

## Exercises

**Recall**

1. What is the difference between a pool and a semaphore?
2. What are the four parts of a good retry?
3. What are the three states of a circuit breaker?

**Apply**

4. Give the pool from the beginning a context: after cancelling, no new task is started.
5. Write a semaphore that can be cancelled: `func (s sem) Acquire(ctx context.Context) error`.
6. Write a function that groups tasks by table, so that the orders of the **same** table never run at the same time, but those of different tables do.

**Troubleshoot**

7. A pipeline leaves 300 goroutines behind after each run. Which line do you look for?
8. After adding retries, the load on the sick server has tripled. Explain it, and name the cure.
9. A batcher with `buf = buf[:0]` saves some lines twice and others not at all. Why?

**Design**

10. Incoming requests of guests: `Wait` or `Allow`?
11. A chat has 5000 receivers, and three of them have a slow connection. What do you do when their queue is full?
12. Three levels of services, each one tries three times. How many requests reach the bottom when it is down? What do you do?

<details>
<summary>Solutions</summary>

1. A pool has a fixed number of goroutines that take tasks. A semaphore lets any number of goroutines through one place, n at a time.
2. Growing pauses, chance, an end, only for errors that can go away.
3. Closed (all is well), open (nobody gets through), half open (one may try).
4. In the loop that distributes: `select { case next <- i: case <-ctx.Done(): break loop }`, with a label. Then `close(next)` and `wg.Wait()` as before.
5. `select { case s <- struct{}{}: return nil; case <-ctx.Done(): return ctx.Err() }`.
6. One channel and one goroutine for each table, or a fixed number of workers with `worker = table % n`. So the same table always comes to the same worker.
7. A send without `case <-ctx.Done()`.
8. Each request became three. Longer pauses, chance, a circuit breaker, and an upper limit such as "at most 10 percent more requests by retries".
9. The receiver of the packet still works with the slice while new values are written into the same memory. Make a new one.
10. `Allow`, and answer 429 at once. Waiting guests take memory and connections.
11. Do not wait for them, or all others wait too. Throw away the oldest messages, or cut the connection, and let them load the missed part later.
12. 3 × 3 × 3 = 27. Try again only at **one** level, normally at the outermost one, or use a budget for retries.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/24-patterns/break.sh`. It makes `~/code/broken24`.

**What Lena reports:** "The pool should start 3 workers for 9 bills. It takes as long as with one worker, and at the end three bills are missing."

It should print `9 bills, fast enough: true`.

<details>
<summary>Solution</summary>

1. The lock `stove` is held **during** the work. So only one worker works at a time, and the two others wait. Nothing shared is touched there: remove it. The `append` has its own lock, and that one is needed.
2. After the last task, `main` closes the channel and prints at once. The workers still have bills in their hands. Call `wg.Wait()` after `close(tasks)`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Many tasks, few goroutines that take the next one. What is it called?
+ Worker pool
- Circuit breaker
- Broadcast
! Whoever is free takes the next task.

? How do you build a simple semaphore for 3 in Go?
+ `make(chan struct{}, 3)`
- `make(chan struct{})`
- `sync.Mutex`
! Take a place, work, free it again.

? Why does each stage of a pipeline need `ctx.Done()` when it sends?
- It is faster
+ Otherwise it hangs forever if nobody reads any more
- To count the errors
! A leak for each run.

? What is jitter?
- A long pause
+ A bit of chance in the pause
- A broken connection
! So that not everybody comes at the same moment.

? The error says "unknown item". Do you try again?
- Yes, with longer pauses
+ No
- Yes, but only once
! It will still be unknown.

? What does an open circuit breaker do?
- It lets everything through
+ It refuses at once, without asking the sick service
- It restarts the service
! Both sides win.

? Requests from guests come too fast. What do you use?
- `limit.Wait(ctx)`
+ `limit.Allow()`, and answer 429
- A bigger buffer
! Waiting guests cost memory.

? When does a batcher send its packet?
- Only when it is full
- Only after some time
+ When it is full, or after some time
! And at the end, what is left.

? How do you wake all waiting goroutines at once?
- Send a value
+ Close a channel
- `runtime.Gosched()`
! A sent value reaches only one.

? Three levels, three attempts each, the bottom is down. How many requests arrive there? Type the number.
= 27
! Try again at one level only.
```

## Common mistakes

- **Pattern for the sake of the pattern.** A loop with `errgroup` is often enough.
- **Locking the work, not the data.**
- **Retry without an end**, or for things that must not happen twice.
- **Errors lost in workers.** Each one must come out somewhere.
- **Buffers in place of a limit.**

## In production

- **Libraries of the clouds already try again.** If you add your own retry around it, they multiply.
- **Show the state:** open breakers, tokens in use, length of the queues, number of retries. A breaker that opens without anybody seeing it is a mystery.
- **Load tests** before the festival: what happens at twice the load, and what if the supplier gets **slow** and not down? Slow is worse.

## The same idea in other languages

- **Python:** `ThreadPoolExecutor(max_workers=3)` is a ready pool, `asyncio.Semaphore(3)` a ready semaphore, and `tenacity` does retries.
- **Rust:** `rayon` for thinking work, `tokio::sync::Semaphore`, and `futures::stream::buffer_unordered(3)` for waiting work.
- **Shell:** `xargs -P 3 -n 1` is a worker pool with three workers.

## Oral questions

1. *How do you process 10,000 tasks with a limit?* Strong answer: pool or errgroup with limit, own place for results, errors, context. ([The basics](#the-basics-first))
2. *How do you design retries?* Strong answer: backoff, jitter, end, only temporary errors, idempotent, one level. ([Try again](#try-again-but-politely))
3. *What does a circuit breaker protect?* Strong answer: own workers and the sick side, three states, fallback answer. ([Circuit breaker](#circuit-breaker-leave-the-sick-one-alone))
4. *How do you stop a pipeline without losing data?* Strong answer: close the tap at the front, let it run empty, context only for a hard stop. ([Worked example](#worked-example-an-importer-for-prices))
5. *Rate limit or concurrency limit?* Strong answer: per second or at once, the slow neighbour, both together. ([Mental model](#mental-model))

## Cheat sheet

| Problem | Recipe |
| --- | --- |
| Known list, limit, errors | `errgroup` with `SetLimit(n)` |
| Stream of tasks | n goroutines with `for t := range tasks` |
| One narrow place | `sem := make(chan struct{}, n)` |
| So many per second | `rate.NewLimiter(limit, burst)` |
| Sometimes fails | retry: double the pause, chance, end |
| Fails all the time | circuit breaker |
| Many small writes | batch: size or time |
| The same question 100 times | `singleflight` |
| Tell everybody | `close(changed)` and a new channel |

## Primary sources

- [The Go blog: Pipelines and cancellation](https://go.dev/blog/pipelines)
- [golang.org/x/time/rate](https://pkg.go.dev/golang.org/x/time/rate)
- [golang.org/x/sync](https://pkg.go.dev/golang.org/x/sync)
- [Amazon Builders' Library: Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)

```next
The festival went well, and the tablecloth now hangs in your office.
On Monday, the price service needs 300 MB of memory. On Tuesday 600, on Wednesday 900. Nobody has changed anything. Somewhere in there, somebody is waiting for a slip that will never come. Thousands of somebodies.
/programming/go/25-concurrency-faults/ | Concurrency faults
```
