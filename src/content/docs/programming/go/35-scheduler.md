---
title: The scheduler
description: How 100,000 goroutines run on 4 processor cores. Goroutines, threads and processors, stealing work, system calls, being interrupted, and GOMAXPROCS in containers.
sidebar:
  label: The scheduler
  order: 35
---

*Tested with Go 1.27.5 on Linux (x86-64), 4 cores. Time: about 90 minutes with the exercises.*

```story
On your laptop, the new service answers in 3 ms. On the big server with 64 cores, in the container, it takes 40 ms. Same program. A better machine. And it's slower.
"That can't be," says Tom. You say the same. Then you look at the graph for the container: every tenth of a second, it stands still, for 60 ms. As if somebody pulled the plug and put it back in.
Who decides, inside your program, which goroutine may work, and when, and on which core? Up to now, you have only written `go` and trusted. Time to meet the head waiter.
```

```guess
? 100,000 goroutines are waiting for something. How many threads of the operating system does Go need for them?
- 100,000
- 1000
+ About 5
! Whoever waits doesn't need a thread. The goroutine is put aside, a few KB in memory, and the thread goes on with the next one. Below, you count them.
```

## The basics first

A **core** can only do one thing at a time. The operating system distributes its **threads** over the cores. But threads are heavy: each has a stack of megabytes, and changing from one to another costs a trip into the kernel, 1 to 2 microseconds.

So Go distributes a second time, inside your program: **many goroutines on few threads**. Changing between goroutines costs about 0.1 microseconds, without the kernel. The one who distributes is called the **scheduler**. It is part of each Go program.

```go title="threads/main.go"
package main

import (
	"fmt"
	"os"
	"runtime"
	"strings"
	"time"
)

// threads reads from the system how many threads this process has.
func threads() string {
	b, err := os.ReadFile("/proc/self/status")
	if err != nil {
		return "unknown"
	}
	for line := range strings.Lines(string(b)) {
		if v, ok := strings.CutPrefix(line, "Threads:"); ok {
			return strings.TrimSpace(v)
		}
	}
	return "unknown"
}

func main() {
	for range 100_000 {
		go func() { time.Sleep(time.Hour) }()
	}
	time.Sleep(200 * time.Millisecond)
	fmt.Println("cores:     ", runtime.NumCPU())
	fmt.Println("goroutines:", runtime.NumGoroutine())
	fmt.Println("threads:   ", threads())
}
```

```text title="Example run"
cores:      4
goroutines: 100001
threads:    7
```

Three letters, and you can read every text about the scheduler:

```cards
run | G, goroutine | The work. A stack that starts with 2 KB, and the place where it stopped.
person | M, machine | A thread of the operating system. The worker with hands.
list | P, processor | The permission to run Go code, and a tray with waiting work. There are exactly `GOMAXPROCS` of them.
```

**An M needs a P to run a G.** So at most `GOMAXPROCS` goroutines really run at the same time. All the others wait: for their turn, or for an event.

```scene
title Who works, who waits?
g1 run 0,0 "G1" "ready"
g2 run 0,0.8 "G2" "ready"
g3 run 0,1.6 "G3" "ready"
p gear 35,0.4 "P" "with a queue"
q gear 35,1.4 "P" "queue empty"
m person 65,0.4 "M" "thread"
n person 65,1.4 "M" "thread"
c chip 100,0.4 "core 1" ""
d chip 100,1.4 "core 2" ""
step Three goroutines lie in the queue of the first P. | g1>p "" blue; g2>p "" blue; g3>p "" blue | hi p
step Its thread takes one and runs it on a core. | p>m "G1" blue; m>c "runs" blue | hi m
step The second P has nothing to do. It does not sleep, it steals half of the queue of the first. | p>q "G2" orange; q>n "G2" orange; n>d "runs" orange | hi q
step G1 waits for a channel. It is put aside, and the thread takes the next one at once. | p>m "G3" green; m>c "runs" green | hi m
```

:::tip[First visit?]
Remember G, M, P, and then read [GOMAXPROCS and containers](#gomaxprocs-and-containers). This section is the one with which you can speed up a real service tomorrow.
:::

## Why this matters

You can write good Go without all this, for years. Until a service is slow for a reason that is in no line of your code: throttled in a container, blocked by 10,000 file accesses, delayed because all cores calculate and nobody asks the network. Then this is the page that explains it.

## Objectives

After this page you can:

- explain G, M and P, and what a queue, stealing and the network poller do
- say what happens with waiting, with system calls and with long calculations
- set `GOMAXPROCS` correctly in a container, and recognise throttling
- read the output of `schedtrace` and measure how long goroutines wait for a core

## Prerequisites

- [Goroutines](/programming/go/20-goroutines/), [Channels](/programming/go/21-channels/)
- [Shared memory](/programming/go/22-shared-memory/)

## Mental model

A restaurant. Orders are goroutines. Cooks are threads. Hotplates are Ps. A cook without a hotplate can do nothing. If a cook goes to the cellar (a system call), another one takes the hotplate in the meantime. And whoever has an empty rail looks over at the neighbour's and takes half of the slips.

```mermaid
flowchart TD
  GQ["global queue"] --> P1
  GQ --> P2
  P1["P: own queue, up to 256"] --> M1["M: thread"] --> C1["core"]
  P2["P: own queue"] --> M2["M: thread"] --> C2["core"]
  NP["network poller: who has mail?"] --> GQ
  T["timers"] --> P1
```

## In depth

### Where does the next goroutine come from?

When a thread needs work, it looks in this order:

1. into the **slot "next"** of its P: whoever was just woken by the running goroutine. That makes ping-pong over channels fast
2. into the **own queue** (up to 256 places). No lock needed, that is the trick of the whole design
3. into the **global queue**. And each 61st time, this one even comes first, so that nobody starves there
4. to the **network poller**: has something arrived for someone?
5. **stealing**: half of the queue of another, randomly chosen P

(The global queue gets what no longer fits into an own one, and goroutines that were interrupted or come back from the kernel without a P. Why not one common queue for everything? All threads would fight for its lock. And who stays on the same P finds their data still in the cache of the core.)

If all this gives nothing, the thread goes to sleep.

You can see the "next" slot. With a single P:

```go title="order/main.go"
package main

import (
	"fmt"
	"runtime"
	"sync"
)

func main() {
	runtime.GOMAXPROCS(1)
	var wg sync.WaitGroup
	for i := range 5 {
		wg.Go(func() { fmt.Print(i, " ") })
	}
	wg.Wait()
	fmt.Println()
}
```

```text
4 0 1 2 3
```

The last one was in the slot "next" and pushed the one before it into the queue each time. An interview question that is loved, and useless for real programs: **never rely on an order.**

### Waiting costs no thread

| Goroutine waits for | Thread is blocked? |
| --- | --- |
| channel, mutex, `WaitGroup`, `time.Sleep` | no |
| network (HTTP, database, gRPC) | no |
| file on the disk, DNS via the C library | **yes** |
| C code (cgo) | **yes** |

For the network, there is the **network poller**. Your goroutine writes `conn.Read(...)`, as if it were simply waiting. In truth, Go registers the connection with the kernel (`epoll` on Linux), puts the goroutine aside, and takes it up again when something has arrived. So you write simple code, one line after the other, and still have the speed of the complicated event programs.

### System calls: a cook goes to the cellar

A file on the disk can't be waited for with `epoll`. The thread itself disappears into the kernel and is stuck there. If this takes long, its P is taken away from it and given to another thread, if necessary to a new one:

```go title="syscalls/main.go"
package main

import (
	"fmt"
	"os"
	"strings"
	"syscall"
	"time"
)

func threads() (n int) {
	b, _ := os.ReadFile("/proc/self/status")
	_, rest, _ := strings.Cut(string(b), "Threads:")
	fmt.Sscan(rest, &n)
	return n
}

func main() {
	before := threads()
	for range 100 {
		var p [2]int
		if err := syscall.Pipe(p[:]); err != nil {
			fmt.Println(err)
			return
		}
		// A pipe has two ends. Nobody writes into p[1], so reading from p[0] waits.
		// syscall.Read goes directly to the kernel, past the network poller.
		go syscall.Read(p[0], make([]byte, 1))
	}
	time.Sleep(300 * time.Millisecond)
	fmt.Println("before under 10:", before < 10)
	fmt.Println("100 blocking calls, over 100 threads:", threads() > 100)
}
```

```text
before under 10: true
100 blocking calls, over 100 threads: true
```

So with 10,000 goroutines that read files at the same time, you get thousands of threads. At 10,000 threads, Go stops the program: `thread exhaustion`. The remedy is an old friend: a [semaphore](/programming/go/24-patterns/#semaphore-at-most-n-at-once) in front of the disk.

### Whoever calculates too long is interrupted

What if a goroutine doesn't wait at all, but calculates for minutes? With one single P:

```go title="preempt/main.go"
package main

import (
	"fmt"
	"runtime"
	"time"
)

func main() {
	runtime.GOMAXPROCS(1)
	go func() {
		for i := 0; ; i++ { // calculates forever, never waits
		}
	}()
	start := time.Now()
	time.Sleep(time.Millisecond)
	d := time.Since(start)
	fmt.Println("main got its turn again:", d < 200*time.Millisecond)
	fmt.Println("but only after more than 5 ms:", d > 5*time.Millisecond)
}
```

```text
main got its turn again: true
but only after more than 5 ms: true
```

A thread called **`sysmon`**, the supervisor, runs without a P and looks around. If somebody has been running for more than **10 ms**, it sends their thread a signal (`SIGURG`), and the goroutine is put at the back of the queue. This is called **preemption**. Before Go 1.14, this program would have hung forever. (You see it with `GODEBUG=asyncpreemptoff=1`.)

But look at the second line. `main` wanted to sleep for 1 ms and got 10 or more. **If all Ps calculate, everybody else waits**, also the one who only wants to send a short HTTP answer. So a service with heavy calculations has a bad p99 even if the CPU is only just full.

### `GOMAXPROCS` and containers

Now to the story. The server has 64 cores. The container may use `cpu: "2"`. What does that mean? Linux gives it a **budget**: 200 ms of computing time in each period of 100 ms. Whoever uses it up is stopped until the next period begins. That is **throttling**.

With `GOMAXPROCS=64`, 64 threads calculate at the same time, for example for garbage collection. 200 ms divided by 64: the budget is used up after **3 ms**. Then everything stands still for 97 ms.

```boxes
title One period of 100 ms, limit: 2 CPUs
row GOMAXPROCS = 64
seg 3 ms | | green | 5
seg throttled: nobody may work | | red | 48
row GOMAXPROCS = 2
seg two threads work the whole time | budget lasts exactly | green | 52
```

If you have Docker, you can watch it. Each P gets one goroutine that looks at the clock again and again. If the clock jumps, the whole program stood still:

```bash
mkdir -p ~/code/throttle && cd ~/code/throttle
cat > main.go <<'END'
package main

import (
	"fmt"
	"runtime"
	"sync"
	"time"
)

func main() {
	n := runtime.GOMAXPROCS(0)
	rounds, gaps := make([]int, n), make([]time.Duration, n)
	end := time.Now().Add(2 * time.Second)
	var wg sync.WaitGroup
	for i := range n { // one calculating goroutine for each P
		wg.Go(func() {
			n, gap := 0, time.Duration(0)
			for last := time.Now(); last.Before(end); n++ {
				now := time.Now()
				gap = max(gap, now.Sub(last)) // did the clock jump?
				last = now
			}
			rounds[i], gaps[i] = n, gap
		})
	}
	wg.Wait()
	sum, longest := 0, time.Duration(0)
	for i := range n {
		sum += rounds[i]
		longest = max(longest, gaps[i])
	}
	fmt.Printf("GOMAXPROCS=%d: %d million rounds, longest standstill %v\n", n, sum/1e6, longest.Round(time.Millisecond))
}
END
CGO_ENABLED=0 go build -o throttle main.go
run() { docker run --rm --cpus=1 "$@" -v $PWD/throttle:/throttle gcr.io/distroless/static-debian13 /throttle; }
run -e GOMAXPROCS=4
run -e GOMAXPROCS=1
```

```text title="Example run"
Unable to find image 'gcr.io/distroless/static-debian13:latest' locally
latest: Pulling from distroless/static-debian13
ec1b04bf2eb2: Pulling fs layer
47022ed985f7: Pulling fs layer
c172f21841df: Pulling fs layer
fc4330146a1c: Pulling fs layer
777e9d0975e4: Pulling fs layer
d6b1b89eccac: Pulling fs layer
2780920e5dbf: Pulling fs layer
7c12895b777b: Pulling fs layer
3214acf345c0: Pulling fs layer
52630fc75a18: Pulling fs layer
dd64bf2dd177: Pulling fs layer
b839dfae01f6: Pulling fs layer
c3c9c2f21e6c: Pulling fs layer
52630fc75a18: Already exists
dd64bf2dd177: Already exists
47022ed985f7: Already exists
777e9d0975e4: Already exists
d6b1b89eccac: Already exists
b839dfae01f6: Already exists
c3c9c2f21e6c: Already exists
ec1b04bf2eb2: Already exists
c172f21841df: Already exists
fc4330146a1c: Already exists
2780920e5dbf: Already exists
7c12895b777b: Already exists
3214acf345c0: Already exists
52630fc75a18: Pull complete
dd64bf2dd177: Pull complete
47022ed985f7: Pull complete
777e9d0975e4: Pull complete
d6b1b89eccac: Pull complete
b839dfae01f6: Pull complete
c3c9c2f21e6c: Pull complete
ec1b04bf2eb2: Pull complete
c172f21841df: Pull complete
fc4330146a1c: Pull complete
2780920e5dbf: Pull complete
7c12895b777b: Pull complete
3214acf345c0: Pull complete
Digest: sha256:4c2cd1dee442c9a99924a378c7c126fac8fef14771579ef567c3f2bdd7a5122a
Status: Downloaded newer image for gcr.io/distroless/static-debian13:latest
docker: Error response from daemon: failed to create task for container: failed to create shim task: OCI runtime create failed: runc create failed: unable to start container process: error during container init: exec: "/throttle": is a directory: permission denied

Run 'docker run --help' for more information
docker: Error response from daemon: failed to create task for container: failed to create shim task: OCI runtime create failed: runc create failed: unable to start container process: error during container init: exec: "/throttle": is a directory: permission denied

Run 'docker run --help' for more information
```

The same budget of one CPU. With four Ps, it's used up after 25 ms, and then nobody answers for 75 ms. With one P, there is no standstill, and even more work gets done, because the four get in each other's way.

**Since Go 1.25, this is solved:** Go reads the limit of the container (cgroup) and sets `GOMAXPROCS` accordingly, and it even notices changes while running. For this, the `go` line in your `go.mod` must say 1.25 or newer. In older programs, one used `go.uber.org/automaxprocs`, or set the variable by hand.

What to look at:

- **The limit is rounded up**, and never below 2. It's also never more than the machine has: a limit of 40 on 16 cores gives 16. With `cpu: 500m`, you still get 2, and may still be throttled.
- **Only the limit counts, not the request.** Without a `limit`, Go sees all 64 cores. That is right if the machine is free, and bad if 40 containers think the same. Then set `GOMAXPROCS` yourself.
- **`runtime.GOMAXPROCS(n)` or the variable switch the automatic off.** Search old code for it.

You see throttling in the container under `/sys/fs/cgroup/cpu.stat`: `nr_throttled` rises. In Prometheus: `container_cpu_cfs_throttled_periods_total`.

### More is not always faster

How does calculating behave with the number of Ps?

```go title="procs/main.go"
package main

import (
	"fmt"
	"runtime"
	"sync"
	"time"
)

func work() (x uint32) {
	x = 1
	for range 50_000_000 {
		x ^= x << 13
		x ^= x >> 17
		x ^= x << 5
	}
	return x
}

func main() {
	var base time.Duration
	for _, procs := range []int{1, 2, 4, 64} {
		runtime.GOMAXPROCS(procs)
		d := time.Hour
		for range 3 { // the best of three
			start := time.Now()
			var wg sync.WaitGroup
			for range 8 {
				wg.Go(func() { work() })
			}
			wg.Wait()
			d = min(d, time.Since(start))
		}
		if procs == 1 {
			base = d
		}
		fmt.Printf("GOMAXPROCS %2d: %.1f times as fast\n", procs, float64(base)/float64(d))
	}
}
```

```text title="Example run"
GOMAXPROCS  1: 1.0 times as fast
GOMAXPROCS  2: 2.0 times as fast
GOMAXPROCS  4: 3.5 times as fast
GOMAXPROCS 64: 3.7 times as fast
```

Up to the number of cores, it helps. After that, nothing more. For **waiting** (network), on the other hand, the number is almost meaningless: a single P can serve thousands of connections.

### Look over its shoulder

`GODEBUG=schedtrace=1000` prints one line per second:

```bash
mkdir -p ~/code/schedtrace && cd ~/code/schedtrace
cat > main.go <<'END'
package main

import "time"

func main() {
	for range 50 {
		go func() {
			for {
			}
		}()
	}
	time.Sleep(250 * time.Millisecond)
}
END
go build -o st main.go
GOMAXPROCS=2 GODEBUG=schedtrace=100 ./st 2>&1 | tail -1
```

```text title="Example run"
SCHED 208ms: gomaxprocs=2 idleprocs=0 threads=4 spinningthreads=0 needspinning=1 idlethreads=1 runqueue=5 [ 38 5 ] schedticks=[ 11 15 ]
```

| Field | Meaning |
| --- | --- |
| `gomaxprocs=2` | number of Ps |
| `idleprocs=0` | Ps without work: none |
| `threads`, `idlethreads` | Ms, and how many of them are sleeping |
| `spinningthreads` | Ms that are just looking for work |
| `runqueue=...` | length of the global queue |
| `[a b]` | length of the queue of each P |
| `SCHED 208ms` | time since the start |
| `needspinning` | 1: a thread should start looking for work |
| `schedticks=[...]` | how often each P has changed to another goroutine |

`idleprocs=0` and long queues: too little CPU for the work. `idleprocs` high and nobody is ready: everybody is **waiting** for something, more CPU doesn't help.

In a running service, the package `runtime/metrics` gives you the same, better. You write down the names that you want, and `Read` fills in the values:

```go title="numbers/main.go"
package main

import (
	"fmt"
	"runtime/metrics"
)

func main() {
	s := []metrics.Sample{
		{Name: "/sched/goroutines:goroutines"},
		{Name: "/sched/gomaxprocs:threads"},
	}
	metrics.Read(s)
	for _, m := range s {
		fmt.Println(m.Name, m.Value.Uint64())
	}
}
```

```text title="Example run"
/sched/goroutines:goroutines 6
/sched/gomaxprocs:threads 4
```

Some values are not a number but a histogram. For those, `m.Value.Float64Histogram()` gives you `Buckets` (the limits) and `Counts` (how many lie between limit `i` and limit `i+1`). The most important one: `/sched/latencies:seconds` is a histogram of how long goroutines were **ready but had no core**. This is the number for "is my CPU too tight?". client_golang delivers it as `go_sched_latencies_seconds`, if you switch on this collector (`collectors.WithGoCollectorRuntimeMetrics`). Since Go 1.26, there is also the number of goroutines by state and the number of threads.

Even more exact is the **execution trace**: each switch, each goroutine, to the microsecond. You use it in [Profiling](/programming/go/38-profiling/).

### Rarely needed tools

- **`runtime.Gosched()`**: "I'll let somebody else go first." Since preemption came, practically never necessary. If it repairs a program, that program has a [race](/programming/go/22-shared-memory/).
- **`runtime.LockOSThread()`**: nails the goroutine to its thread. For libraries in C that remember things per thread, for graphics, and for network namespaces: whoever switches the namespace of a thread must not wake up on another one. `runtime.UnlockOSThread()` gives it back. If the goroutine ends **without** doing that, Go throws the thread away. This is what you want if you have changed the thread: so lock it, change it, and never unlock it.

## Worked example: a scheduler in 80 lines

You have understood something once you have built it. **What does a minimal scheduler need?** Tasks that can pause, queues, workers, stealing. A task that can pause is, in Go, an [iterator](/programming/go/14-iterators/): with `iter.Pull`, you fetch one step at a time.

**Step 1: G** is a name and a `next` function. **Step 2: P** is a queue. **Step 3: the loop:** take from your own queue, run one step, put it at the back. **Step 4: if the queue is empty, steal half.**

```go title="toy/main.go"
package main

import (
	"fmt"
	"iter"
)

type task struct {
	name string
	next func() (string, bool) // runs until the next pause
}

func newTask(name string, steps int) *task {
	next, _ := iter.Pull(func(yield func(string) bool) {
		for i := 1; i <= steps; i++ {
			if !yield(fmt.Sprint(name, i)) { // here it pauses
				return
			}
		}
	})
	return &task{name, next}
}

type proc struct {
	id    int
	queue []*task
}

// find takes from the own queue, or steals half of the longest one.
func (p *proc) find(all []*proc) (*task, string) {
	how := ""
	if len(p.queue) == 0 {
		victim := all[0]
		for _, o := range all {
			if len(o.queue) > len(victim.queue) {
				victim = o
			}
		}
		n := (len(victim.queue) + 1) / 2
		if n == 0 {
			return nil, ""
		}
		p.queue = append(p.queue, victim.queue[:n]...)
		victim.queue = victim.queue[n:]
		how = fmt.Sprintf(" (stole %d from P%d)", n, victim.id)
	}
	t := p.queue[0]
	p.queue = p.queue[1:]
	return t, how
}

func main() {
	procs := []*proc{{id: 0}, {id: 1}}
	for i, name := range []string{"a", "b", "c", "d"} {
		procs[0].queue = append(procs[0].queue, newTask(name, i%2+1))
	}
	for tick := 1; ; tick++ {
		busy := false
		for _, p := range procs { // in reality, all at the same time
			t, how := p.find(procs)
			if t == nil {
				continue
			}
			busy = true
			if step, more := t.next(); more {
				fmt.Printf("tick %d P%d runs %s%s\n", tick, p.id, step, how)
				p.queue = append(p.queue, t) // at the back again
			} else {
				fmt.Printf("tick %d P%d: %s has ended%s\n", tick, p.id, t.name, how)
			}
		}
		if !busy {
			return
		}
	}
}
```

```text
tick 1 P0 runs a1
tick 1 P1 runs b1 (stole 2 from P0)
tick 2 P0 runs d1
tick 2 P1 runs c1
tick 3 P0: a has ended
tick 3 P1 runs b2
tick 4 P0 runs d2
tick 4 P1: c has ended
tick 5 P0: d has ended
tick 5 P1: b has ended
```

Compare with the real one (`runtime/proc.go`, function `findRunnable`): the same thoughts, and then about 8,000 lines for everything that happens **at the same time**: threads that go to sleep while somebody puts work there, signals, the garbage collector. Have a look at it. You will find your way around: `runqget`, `globrunqget`, `netpoll`, `stealWork`.

## Demo lab: the short one waits for the long ones

Time: 25 minutes. You see why calculations ruin the p99 of a service, and what helps.

1. A tiny "request" every 2 ms, and beside it some calculators. Measured: how late does the request come?

   ```bash
   mkdir -p ~/code/late && cd ~/code/late
   cat > main.go <<'END'
   package main

   import (
   	"flag"
   	"fmt"
   	"runtime"
   	"slices"
   	"time"
   )

   func main() {
   	calc := flag.Int("calc", 0, "number of goroutines that calculate")
   	flag.Parse()
   	for range *calc {
   		go func() {
   			for x := 1; ; x++ {
   			}
   		}()
   	}
   	var late []time.Duration
   	for range 300 {
   		start := time.Now()
   		time.Sleep(2 * time.Millisecond)
   		late = append(late, time.Since(start)-2*time.Millisecond)
   	}
   	slices.Sort(late)
   	fmt.Printf("Ps %d, calculators %3d: late by p50 %6v, p99 %6v\n", runtime.GOMAXPROCS(0), *calc,
   		late[150].Round(100*time.Microsecond), late[297].Round(100*time.Microsecond))
   }
   END
   go build -o late main.go
   for c in 0 2 4 40; do ./late -calc $c; done
   ```

   ```text title="Example run"
   Ps 4, calculators   0: late by p50  200µs, p99  700µs
   Ps 4, calculators   2: late by p50  200µs, p99  400µs
   Ps 4, calculators   4: late by p50 18.2ms, p99 38.3ms
   Ps 4, calculators  40: late by p50 18.2ms, p99 38.3ms
   ```

2. As long as a P is free, all is well. As soon as all are busy, the request must wait until somebody is interrupted: 10, 20 or even 40 ms instead of 0.2. Whether 4 or 40 calculate hardly matters, because whoever has just been woken up goes into the slot "next" and need not queue behind all the others.

3. The cure: **never as many calculators as Ps.** Try `./late -calc 3`. In a service: a [worker pool](/programming/go/24-patterns/) for calculations with `GOMAXPROCS-1` places, or the calculations in a service of their own.

## Exercises

**Recall**

1. What are G, M and P?
2. After how much time is a calculating goroutine interrupted, and by whom?
3. Which waiting costs a thread, which does not?

**Apply**

4. Print the number of threads of your [web shop](/programming/go/30-http-servers/) while 1000 clients are connected. What do you expect?
5. Write a program that reads 5000 files at the same time, count its threads, and limit it to 32.
6. Read `/sched/latencies:seconds` with `runtime/metrics` and print p99.

**Troubleshoot**

7. A container with `cpu: "1"` on a host with 96 cores, Go 1.22. Slow in jumps. What do you check, what do you change?
8. `runtime: program exceeds 10000-thread limit`. What are the typical reasons?
9. `idleprocs=8` of 8, a thousand goroutines, and the service is slow. Will more CPU help?

**Design**

10. A colleague sets `runtime.GOMAXPROCS(1)` "so that there are no races". What do you say?
11. Your service resizes pictures (100 ms of computing each) and also answers short questions. How do you build it?
12. Do you give containers a CPU limit, or only a request?

<details>
<summary>Solutions</summary>

1. Goroutine, thread of the operating system, permission to run with its own queue.
2. After about 10 ms, by `sysmon`, with a signal.
3. Blocking system calls (files) and C code cost one. Channels, locks, timers and the network don't.
4. As few as without clients, a handful. The connections wait in the network poller.
5. `sem := make(chan struct{}, 32)` around `os.ReadFile`. From an SSD, small files are often so fast that you need slow ones to see it: a network drive, or the pipe example.
6. `s := []metrics.Sample{{Name: "/sched/latencies:seconds"}}`, `metrics.Read(s)`, `h := s[0].Value.Float64Histogram()`. Add up `h.Counts` until 99 percent are reached, then `h.Buckets[i+1]` is the limit.
7. `GOMAXPROCS` is 96. `cpu.stat` shows `nr_throttled`. Set `GOMAXPROCS=1` or 2 in the environment, or update to Go 1.25 or newer, with the `go` line in `go.mod`.
8. Very many blocking file accesses or C calls (also DNS via C) at the same time. The goroutine profile shows where. Limit it.
9. No. Everybody is waiting: for a lock, the database, the network. The goroutine profile says for what.
10. It does not help. Goroutines are interrupted with one P too, in the middle of `n++`. The races become rarer, not impossible. And it takes away all speed.
11. A pool with at most `GOMAXPROCS-1` places for the pictures, the rest waits or gets 503. Or a service of its own behind a queue, which can be scaled independently.
12. For services with short answer times, often only a request, and `GOMAXPROCS` set to about this value: then they may use free cores and are not throttled. With a limit, if there must be fairness between strangers. A memory limit is necessary in any case.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/35-scheduler/break.sh`. It makes `~/code/broken35`. Start it with `go run .`

**What Lena reports:** "The bill calculator for the evening keeps one CPU at 100 percent, even when there's nothing to calculate. And with real work, it isn't faster than on my old laptop with one core."

It should print `right: true` and `idle: true`, and on a computer with at least 2 cores, `parallel: true`.

<details>
<summary>Solution</summary>

1. In `init`, somebody has written `runtime.GOMAXPROCS(1)`. Remove it.
2. The workers wait in a loop with `select` and an empty `default`. So they ask millions of times per second. Without `default`, they sleep until something comes: `for b := range bills { ... }`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does P stand for?
- A process
+ The permission to run Go code, with its own queue
- A thread
! There are `GOMAXPROCS` of them.

? A goroutine waits for a channel. What does its thread do?
- It waits too
+ It takes the next goroutine
- It ends
! So a few threads are enough.

? What does a P do with an empty queue? Type the verb.
= steal
= steals
! It takes half of the queue of another one.

? What happens to a goroutine that has been calculating for 10 ms?
+ It is interrupted and put at the back
- It is ended
- Nothing, ever
! This is called preemption.

? Which operation blocks a real thread?
- Waiting for an HTTP answer
+ Reading a file from the disk
- `time.Sleep`
! For the network, there is the poller.

? A container has a limit of 2 CPUs on a host with 64 cores. What does Go 1.27 set `GOMAXPROCS` to?
- 64
+ 2
- 1
! Since 1.25, it reads the limit of the cgroup.

? What is it called when Linux stops a container because its CPU budget is used up? Type the word.
= throttling
! You see it in `cpu.stat`.

? All Ps are calculating, and a goroutine wakes up from its sleep. How long does it wait for its turn?
- Not at all
+ Until somebody is interrupted, often 10 to 20 ms
- Forever
! Therefore, never as many calculators as Ps.

? `idleprocs` is high, but the service is slow. What do you conclude?
- More CPU is needed
+ Everybody is waiting for something else
- The scheduler is broken
! Ask the goroutine profile.

? Does `GOMAXPROCS=1` protect against races?
- Yes
+ No
! A goroutine can be interrupted in the middle of `n++`.
```

## Common mistakes

- **Busy waiting:** `for !done.Load() {}` or `select` with an empty `default`. It burns a core.
- **One goroutine per file, without a limit.**
- **`GOMAXPROCS` set by hand and forgotten.** The next machine has more cores.
- **Goroutine pools "to save the scheduler work".** Making a goroutine costs less than a microsecond. Pools limit **work**, they don't save goroutines.
- **Trusting an order.**

## In production

- **Two graphs for each container:** CPU used against the limit, and throttled periods. If the second one rises while the first one is at 40 percent, look at `GOMAXPROCS`.
- **`go_sched_latencies_seconds`** shows a tight CPU before the guests notice.
- **The kernel has a scheduler too.** On an overloaded host, your thread waits outside, and Go sees nothing of it. Look at `/proc/pressure/cpu`.

## The same idea in other languages

- **Python:** `asyncio` has one thread and switches only at `await`. Whoever calculates in between blocks all. Go interrupts, Python doesn't.
- **Rust:** Tokio also has workers that steal, but a task gives way only at an `.await`. For calculations, there is `spawn_blocking`.
- **Java:** since version 21, virtual threads, nearly the same model as goroutines.

## Oral questions

1. *Explain G, M and P.* Strong answer: work, thread, permission with a queue, `GOMAXPROCS`, why a local queue. ([Basics](#the-basics-first))
2. *What happens at a blocking system call?* Strong answer: thread stuck, P handed over, new thread, network is different: poller. ([System calls](#system-calls-a-cook-goes-to-the-cellar))
3. *How does preemption work?* Strong answer: `sysmon`, 10 ms, signal, since 1.14, before only at function calls. ([Interrupted](#whoever-calculates-too-long-is-interrupted))
4. *A Go service in Kubernetes is slow in jumps. What do you think of?* Strong answer: CPU limit, throttling, `GOMAXPROCS`, version, `cpu.stat`. ([Containers](#gomaxprocs-and-containers))
5. *What is work stealing good for?* Strong answer: local queues without a lock, balance without a central place, half, random victim. ([Next goroutine](#where-does-the-next-goroutine-come-from))

## Cheat sheet

| Task | How |
| --- | --- |
| How many Ps? | `runtime.GOMAXPROCS(0)`. (With a number, it sets a new value and returns the **old** one) |
| Set it | variable `GOMAXPROCS=4` |
| How many goroutines? | `runtime.NumGoroutine()` |
| Watch | `GODEBUG=schedtrace=1000 ./prog` |
| In detail | `GODEBUG=schedtrace=1000,scheddetail=1` |
| Waiting for a core | metric `/sched/latencies:seconds` |
| Throttled? | `cat /sys/fs/cgroup/cpu.stat` |
| Stay on a thread | `runtime.LockOSThread()` |

## Primary sources

- [The design of the scheduler (Dmitry Vyukov)](https://go.dev/s/go11sched)
- [`runtime/proc.go`](https://go.dev/src/runtime/proc.go), above all the long comment at the beginning
- [The Go blog: Container-aware GOMAXPROCS](https://go.dev/blog/container-aware-gomaxprocs)
- [Package `runtime/metrics`](https://pkg.go.dev/runtime/metrics)

```next
The service gets one new line in `go.mod`, a newer Go, and answers in 3 ms on the big server too. Tom is still looking at the graph. "And the budget was used up after three milliseconds?" "Sixty-four cooks. Two hotplates' worth of gas."
Each goroutine has a stack of 2 KB, you have read. But a function can need megabytes. And other values survive the function that made them. Who decides where a value lives, and what does the wrong place cost?
/programming/go/36-memory/ | Memory
```
