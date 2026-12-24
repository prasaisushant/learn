---
title: Profiling
description: Find the slow line among 20,000. CPU and heap profiles, flame graphs, waiting and locks, execution traces, and builds that learn from a profile.
sidebar:
  label: Profiling
  order: 38
---

*Tested with Go 1.27.5 on Linux (x86-64), 4 cores. Time: about 110 minutes with the exercises.*

```story
The monthly report takes 40 seconds. You have a suspicion: sorting. You spend Saturday with it, and your new sorting is really three times as fast. The report takes 39 seconds.
On Monday, the student with the bakery course looks in again. They type one command, look at a picture with coloured bars and point at the widest one. It's not sorting. It's a line that has been there for two years, with a comment above it: "simple and clear".
"How did you know?" "I didn't. I looked."
```

```guess
? You ask 10 experienced programmers which line of their program is the slowest. How many are right?
- 8 or 9
- About 5
+ Hardly anybody
! It's the most reliable rule of our trade: the bottleneck is somewhere else. Processors, caches, compilers and libraries are too complicated for a feeling. Therefore: measure first, then change, then measure again.
```

## The basics first

A **profile** is a statistic: 100 times per second, the running program is interrupted briefly, and one writes down where it is just now, with the whole [call stack](/programming/go/04-functions/#the-call-stack). After 10 seconds, you have about 1000 notes per core. Where many notes come from, much time was spent.

Here is a report as in the story:

```bash
mkdir -p ~/code/report && cd ~/code/report
go mod init example.com/report
cat > report.go <<'END'
// Package report adds up orders per branch.
package report

import (
	"fmt"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

type Line struct {
	Branch string
	Cents  int
}

// parse reads "2026-07-01 harbour: 450 cents".
func parse(s string) (Line, bool) {
	// simple and clear
	m := regexp.MustCompile(`^\S+ (\w+): (\d+) cents$`).FindStringSubmatch(s)
	if m == nil {
		return Line{}, false
	}
	n, err := strconv.Atoi(m[2])
	return Line{m[1], n}, err == nil
}

func Report(text string) string {
	var lines []Line
	for s := range strings.SplitSeq(text, "\n") {
		if l, ok := parse(s); ok {
			lines = append(lines, l)
		}
	}
	sort.Slice(lines, func(i, j int) bool { return lines[i].Cents > lines[j].Cents })

	sums := map[string]int{}
	for _, l := range lines {
		sums[l.Branch] += l.Cents
	}
	branches := make([]string, 0, len(sums))
	for b := range sums {
		branches = append(branches, b)
	}
	sort.Strings(branches)
	out := ""
	for _, b := range branches {
		out += fmt.Sprintf("%s %d\n", b, sums[b])
	}
	return out
}
END
cat > report_test.go <<'END'
package report

import (
	"fmt"
	"strings"
	"testing"
)

var text = func() string {
	var b strings.Builder
	for i := range 20_000 {
		fmt.Fprintf(&b, "2026-07-01 %s: %d cents\n", []string{"harbour", "station", "market"}[i%3], i*7919%5000)
	}
	return b.String()
}()

func TestReport(t *testing.T) {
	if got := Report("2026-07-01 a: 5 cents\nrubbish\n2026-07-01 a: 7 cents\n2026-07-01 b: 1 cents"); got != "a 12\nb 1\n" {
		t.Errorf("%q", got)
	}
}

func BenchmarkReport(b *testing.B) {
	for b.Loop() {
		Report(text)
	}
}
END
go test -bench . -cpuprofile cpu.out -memprofile mem.out | grep Benchmark
go tool pprof -top -nodecount=8 -focus=report.Report report.test cpu.out 2>/dev/null
```

```text title="Example run"
go: creating new go.mod: module example.com/report
BenchmarkReport-4   	       5	 221285896 ns/op
File: report.test
Build ID: c290342a8d62f7c12241107d69ce6d36f42a924c
Type: cpu
Time: 2026-12-24 10:20:39 UTC
Duration: 1.11s, Total samples = 1520ms (137.02%)
Active filters:
   focus=report.Report
Showing nodes accounting for 310ms, 20.39% of 1520ms total
Showing top 8 nodes out of 150
      flat  flat%   sum%        cum   cum%
      70ms  4.61%  4.61%      200ms 13.16%  regexp.makeOnePass.func1
      40ms  2.63%  7.24%       90ms  5.92%  regexp.(*Regexp).doOnePass
      40ms  2.63%  9.87%       60ms  3.95%  runtime.gcmarknewobject
      40ms  2.63% 12.50%       40ms  2.63%  runtime.nextFreeFast (inline)
      30ms  1.97% 14.47%       30ms  1.97%  regexp/syntax.patchList.patch
      30ms  1.97% 16.45%       30ms  1.97%  runtime.(*mspan).base (inline)
      30ms  1.97% 18.42%      240ms 15.79%  runtime.growslice
      30ms  1.97% 20.39%      410ms 26.97%  runtime.mallocgc
```

**The commands.** `-cpuprofile` and `-memprofile` write a profile each. `go test` also leaves the test program behind, `report.test`, and `pprof` takes the names of the functions from it. `-top` prints a table, `-nodecount=8` only 8 lines of it, and `-focus` counts only what happened inside this function.

**The table.** The head says 137 percent: several cores worked at the same time, because the GC runs beside your program. Then:

| Column | Meaning |
| --- | --- |
| `flat`, `flat%` | time in this function **itself** |
| `sum%` | all `flat%` from the top down to this line, added up |
| `cum`, `cum%` | time in this function **and in everything it calls** |
| `(inline)` | the compiler has copied this function into its caller |

A name such as `Report-range1` is the body of a `range` loop over an iterator.

Two columns are important, and are often mixed up:

- **`flat`**: time in this function **itself**, without the functions it calls.
- **`cum`** (cumulative): time in it **and in everything it calls**.

`parse` has a tiny `flat` and a huge `cum`. So it does little itself and has it done. With `-cum`, the list is sorted that way, and you see the way from top to bottom:

```bash
cd ~/code/report
go tool pprof -top -cum -focus=report.Report report.test cpu.out 2>/dev/null | grep -E 'flat|report\.|regexp.MustCompile|FindString|sort.Slice'
```

```text title="Example run"
File: report.test
   focus=report.Report
      flat  flat%   sum%        cum   cum%
         0     0%     0%      1.06s 69.74%  example.com/report.BenchmarkReport
         0     0%     0%      1.06s 69.74%  example.com/report.Report
     0.01s  0.66%  0.66%      1.04s 68.42%  example.com/report.Report-range1 (inline)
         0     0%  0.66%      1.03s 67.76%  example.com/report.parse
         0     0%  0.66%      0.93s 61.18%  regexp.MustCompile
         0     0% 13.16%      0.10s  6.58%  regexp.(*Regexp).FindStringSubmatch
         0     0% 50.66%      0.02s  1.32%  sort.Slice
```

There it stands: nearly the whole time in `regexp.MustCompile`. The search pattern is built anew for each line. Sorting plays practically no role.

And now the question "which line?":

```bash
cd ~/code/report
go tool pprof -list 'report.parse' report.test cpu.out 2>/dev/null | grep -A12 'ROUTINE' | cut -c1-110
```

```text title="Example run"
ROUTINE ======================== example.com/report.parse in /home/mira/code/report/report.go
         0      1.03s (flat, cum) 67.76% of Total
         .          .     18:func parse(s string) (Line, bool) {
         .          .     19:	// simple and clear
         .      1.03s     20:	m := regexp.MustCompile(`^\S+ (\w+): (\d+) cents$`).FindStringSubmatch(s)
         .          .     21:	if m == nil {
         .          .     22:		return Line{}, false
         .          .     23:	}
         .          .     24:	n, err := strconv.Atoi(m[2])
         .          .     25:	return Line{m[1], n}, err == nil
```

The cure: a global variable, `var linePattern = regexp.MustCompile(...)`, made once at the start.

```bash
cd ~/code/report
sed -i 's|^// parse reads|var linePattern = regexp.MustCompile(`^\\S+ (\\w+): (\\d+) cents$`)\n\n&|; s|regexp.MustCompile(.*).FindString|linePattern.FindString|; /simple and clear/d' report.go
go vet . && go test -bench . | grep -E 'Benchmark|ok'
```

```text title="Example run"
BenchmarkReport-4   	      86	  18258807 ns/op
ok  	example.com/report	1.581s
```

One line. That's how it usually goes.

:::tip[First visit?]
The flow is always the same: benchmark or running service, profile, widest bar, one change, measure again. Do it once by hand with this example. Heap, locks and traces come when you need them.
:::

## Why this matters

Without a profile, optimising is like searching for keys under the lamp because it's bright there. With a profile, half an hour is often enough for a factor of 2 to 10. It is also one of the few things that costs almost nothing in production: Go's profiler needs about 1 percent of CPU while it's running. Large companies have it on **all the time**.

## Objectives

After this page you can:

- take a CPU and a heap profile, from a test and from a running service
- read `flat`, `cum`, lists and flame graphs
- find out what a program is waiting for: locks, channels, goroutines
- read an execution trace and know when you need it
- let the compiler learn from a profile (PGO)

## Prerequisites

- [Benchmarks](/programming/go/17-benchmarks-and-fuzzing/), [Memory](/programming/go/36-memory/)
- [The scheduler](/programming/go/35-scheduler/), [The garbage collector](/programming/go/37-garbage-collector/)

## Mental model

```mermaid
flowchart TD
  Q["It is slow"] --> C{"Is the CPU busy?"}
  C -->|yes| P["CPU profile"]
  P --> G{"Much of it runtime.gcBgMarkWorker (the GC), mallocgc (taking memory)?"}
  G -->|yes| H["heap profile, alloc_space"]
  G -->|no| W["widest bar of your own code"]
  C -->|no| G2["Everybody is waiting. For what?"]
  G2 --> GP["goroutine profile"]
  G2 --> M["mutex and block profile"]
  G2 --> T["execution trace, or a trace across services"]
```

**The CPU profile only sees who is working, not who is waiting.** That is the most frequent mistake with it: a service that waits 2 seconds for the database has an empty CPU profile.

## In depth

### The flame graph

`go tool pprof -http=:8080 cpu.out` opens a web page. Since Go 1.26, the **flame graph** comes first. It looks like this, simplified:

```boxes
title The report, before the change. Width = time
row testing.(*B).Loop calls ...
seg report.Report | 100 % | gray | 100
row
seg report.parse | 97 % | blue | 97
seg | | green | 3
row
seg regexp.MustCompile | 88 % | red | 88
seg Find | | orange | 9
seg | | gray | 3
row
seg syntax.Parse | | red | 30
seg compile, onepass, ... | | red | 58
seg | | gray | 12
```

The small green bar beside `parse` is the sorting.

- **The width is the time.** The order from left to right means nothing.
- **From top to bottom: who calls whom.** (In other tools, it stands on its head.)
- **Look for a wide plateau**: a bar under which nothing more follows, or a wide bar in your own code.
- A click enlarges, the search field colours all hits.

### From a running service

```go norun
import _ "net/http/pprof"

go func() { log.Println(http.ListenAndServe("127.0.0.1:6060", nil)) }()
```

The import with `_` puts the pages into the default mux of the package. If your service has a mux of its own, enter them yourself, on an **inner** one:

```go norun
import "net/http/pprof" // without _

mux.HandleFunc("/debug/pprof/", pprof.Index) // also heap, goroutine, mutex, block ...
mux.HandleFunc("/debug/pprof/profile", pprof.Profile)
mux.HandleFunc("/debug/pprof/trace", pprof.Trace)
mux.HandleFunc("/debug/pprof/cmdline", pprof.Cmdline)
mux.HandleFunc("/debug/pprof/symbol", pprof.Symbol)
```

You know this door from [Concurrency faults](/programming/go/25-concurrency-faults/). **Only inside, never open to the world.** In Kubernetes: `kubectl port-forward pod/shop 6060`. Then from your laptop:

| Command | Shows |
| --- | --- |
| `go tool pprof -http=: "http://localhost:6060/debug/pprof/profile?seconds=30"` | CPU, 30 seconds |
| `.../debug/pprof/heap` | memory |
| `.../debug/pprof/goroutine` | who is just waiting where |
| `.../debug/pprof/goroutineleak` | who will never wake up again |
| `.../debug/pprof/mutex`, `/block` | waiting for locks and channels |
| `.../debug/pprof/trace?seconds=5` | execution trace |

Measure **under load**. The profile of a bored service shows how it is bored.

**In a tool without a door**, write the profile into a file yourself, with `runtime/pprof`: `pprof.StartCPUProfile(f)` and `StopCPUProfile()` for the CPU, `pprof.WriteHeapProfile(f)` for the memory. For the other kinds, `pprof.Lookup("goroutine").WriteTo(f, 0)`. The 0 means "for `go tool pprof`", the 1 means "readable for people".

**Only one CPU profile at a time** runs in a process. The second `StartCPUProfile` returns the error `cpu profiling already in use`. If you ignore it, your file stays empty, and your `StopCPUProfile` ends the profile of somebody else.

### Memory: four views of one profile

A heap profile contains four numbers for each place. You choose with `-sample_index`:

| Name | Answers |
| --- | --- |
| `inuse_space` (default) | what is still in use at the end of the **last GC round**, and who **allocated** it? For leaks. With `heap?gc=1`, a round runs first, and the number is up to date |
| `inuse_objects` | how many things are that? |
| `alloc_space` | who has allocated how much since the start? For GC load |
| `alloc_objects` | who makes the most little boxes? |

```bash
cd ~/code/report
go test -bench . -memprofile mem.out > /dev/null
go tool pprof -sample_index=alloc_space -top -nodecount=4 report.test mem.out 2>/dev/null
```

```text title="Example run"
File: report.test
Build ID: 74c53bb3c85975105c8f459cca0a31f539b8a376
Type: alloc_space
Time: 2026-12-24 10:20:44 UTC
Showing nodes accounting for 245.55MB, 99.19% of 247.55MB total
Dropped 17 nodes (cum <= 1.24MB)
Showing top 4 nodes out of 17
      flat  flat%   sum%        cum   cum%
  121.98MB 49.28% 49.28%   242.49MB 97.96%  example.com/report.Report-range1
   64.50MB 26.06% 75.33%    65.50MB 26.46%  regexp.(*Regexp).doOnePass
      55MB 22.22% 97.55%   120.51MB 48.68%  regexp.(*Regexp).FindStringSubmatch
    4.06MB  1.64% 99.19%     4.06MB  1.64%  strings.(*Builder).Write
```

A **leak** is found with two profiles, some time apart: `go tool pprof -base first.out second.out` shows only the difference. What has grown there is your candidate. By the way, the heap profile counts only on average one allocation per 512 KB. Small numbers in it are estimates.

**Read it correctly:** the heap profile names the place where the memory was **made**, not the one that holds on to it. `strings.ToLower` may be on top, but the culprit is the map in which somebody collects the results. So with the name, you go looking: where does the value go from there? (`flat` is what the function itself allocated, `cum` includes what it calls.)

You can also have a profile for your own things, with the package `runtime/pprof` (not `net/http/pprof`): `var open = pprof.NewProfile("bluecup.sessions")`, `open.Add(s, 1)` when opening, `open.Remove(s)` when closing. It then appears beside the others, with the stack of everyone who has opened something and not closed it.

### Everybody is waiting: mutex and block

A service with one lock for everything. The CPU is bored, and it's slow all the same:

```bash
mkdir -p ~/code/lock38 && cd ~/code/lock38
go mod init example.com/lock38
cat > till_test.go <<'END'
package lock38

import (
	"sync"
	"testing"
	"time"
)

type till struct {
	mu    sync.Mutex
	total int
}

func (t *till) sell(cents int) {
	t.mu.Lock()
	defer t.mu.Unlock()
	t.total += cents
	t.printBill()
}

func (t *till) printBill() { time.Sleep(50 * time.Microsecond) }

func BenchmarkSell(b *testing.B) {
	t := new(till)
	b.SetParallelism(8) // 8 goroutines for each core
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			t.sell(450)
		}
	})
}
END
go test -bench . -cpuprofile cpu.out -mutexprofile mutex.out | grep Benchmark
echo "--- CPU"
go tool pprof -top -nodecount=2 lock38.test cpu.out 2>/dev/null | grep -E 'Duration|Total'
echo "--- mutex"
go tool pprof -top -cum lock38.test mutex.out 2>/dev/null | grep -E 'Showing|sell|Unlock'
```

```text title="Example run"
go: creating new go.mod: module example.com/lock38
BenchmarkSell-4   	    1876	    713539 ns/op
--- CPU
Duration: 1.41s, Total samples = 80ms ( 5.69%)
--- mutex
Showing nodes accounting for 42.72s, 100% of 42.72s total
         0     0%     0%     42.72s   100%  example.com/lock38.(*till).sell
    42.72s   100%   100%     42.72s   100%  sync.(*Mutex).Unlock
```

The CPU profile says: hardly anything to do. The mutex profile says: all goroutines together have waited many seconds for the lock in `sell`, because `printBill` stands inside it. **Take the slow thing out of the lock**, and you're done.

In a service, you must switch both on: `runtime.SetMutexProfileFraction(100)` (every hundredth case) and `runtime.SetBlockProfileRate(10_000)` (waiting from about 10 microseconds). The mutex profile names the one who **held** the lock, the block profile the one who **waited**. Why are they off at first? Because each recorded case costs a look at the clock and the whole stack, and that right in the hottest places. So take coarse values like these, not 1.

### The execution trace: everything, to the microsecond

A profile is a statistic. Sometimes you need the **course**: why did exactly this request take 80 ms? The execution trace records each event: goroutine starts, waits, is awakened, gets a core, GC begins.

```bash
mkdir -p ~/code/trace38 && cd ~/code/trace38
cat > main.go <<'END'
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"runtime/trace"
	"sync"
	"time"
)

func main() {
	f, err := os.Create("trace.out")
	if err != nil {
		log.Fatal(err)
	}
	defer f.Close()
	if err := trace.Start(f); err != nil {
		log.Fatal(err)
	}
	defer trace.Stop()

	ctx, task := trace.NewTask(context.Background(), "order")
	defer task.End()
	var wg sync.WaitGroup
	for _, thing := range []string{"latte", "cake", "tea"} {
		wg.Go(func() {
			defer trace.StartRegion(ctx, thing).End()
			time.Sleep(5 * time.Millisecond)
		})
	}
	wg.Wait()
	fmt.Println("written")
}
END
go run main.go && ls -s trace.out
```

```text title="Example run"
written
4 trace.out
```

A **task** is one job, even if several goroutines work on it: here the order. A **region** is a piece of work inside one goroutine. `ctx` tells the region to which task it belongs. The line with `defer` does two things: `StartRegion` runs **at once**, and only `.End()` waits until the function ends.

(With `trace.Log(ctx, "table", "5")`, you put a small note into the trace, for example the number of the order.)

```boxes
title What the trace shows, simplified: time runs to the right
row P 0
seg main starts all | | gray | 3
seg latte | sleeps | blue | 2
seg nothing to do | | gray | 9
seg latte ends | | blue | 3
row P 1
seg | | gray | 3
seg cake | sleeps | orange | 2
seg nothing to do | | gray | 9
seg cake ends | | orange | 3
```

`go tool trace trace.out` opens it in the browser. Begin with **View trace by proc**. There you see one line per P and coloured bars for goroutines. **User-defined tasks** and **User-defined regions** are lists with the durations. What you find there and nowhere else:

- a goroutine was **ready but got no core** for 20 ms ([scheduler](/programming/go/35-scheduler/))
- all wait while only one is working: the parallelism exists only on paper
- the GC runs exactly in the slow request, and it must assist

**The rare hiccup** happens once a day, never when you are recording. For this, since Go 1.25, there is the **flight recorder**: it always keeps the last seconds in memory, and you write them away when something strange happens, like the black box of an aeroplane:

```go title="recorder/main.go"
package main

import (
	"bytes"
	"fmt"
	"runtime/trace"
	"time"
)

func main() {
	fr := trace.NewFlightRecorder(trace.FlightRecorderConfig{MinAge: 2 * time.Second})
	if err := fr.Start(); err != nil {
		fmt.Println(err)
		return
	}
	defer fr.Stop()

	for i := range 5 {
		start := time.Now()
		if i == 3 {
			time.Sleep(60 * time.Millisecond) // the hiccup
		}
		if d := time.Since(start); d > 50*time.Millisecond {
			var out bytes.Buffer // in reality, a file
			_, err := fr.WriteTo(&out)
			fmt.Println("request", i, "was slow, trace saved:", out.Len() > 0, err)
		}
	}
}
```

```text
request 3 was slow, trace saved: true <nil>
```

### Whose load is it? Labels

In a service, all customers run through the same functions. With labels, you can separate them in the profile:

```go norun
pprof.Do(ctx, pprof.Labels("route", r.Pattern), func(ctx context.Context) {
	next.ServeHTTP(w, r)
})
```

Then: `go tool pprof -tagfocus=route=... cpu.out`, `go tool pprof -tags cpu.out` shows the share of each value, and with `-tagroot=route`, the routes stand at the top of the flame graph, each one with its own calls below it. As middleware, that's three lines, and the answer to "which route costs me the most money?". Goroutines started in it inherit the labels.

### The compiler learns: PGO

If the compiler knows which functions are hot, it can put them right into their callers and arrange the code better. You give it a CPU profile from **production** under the name `default.pgo` beside your `main.go`. `go build` finds it by itself. That is **profile-guided optimization**, and typically brings 2 to 14 percent, without a change to the code.

```bash
mkdir -p ~/code/pgo && cd ~/code/pgo
go mod init example.com/pgo
cat > main.go <<'END'
package main

import (
	"flag"
	"fmt"
	"os"
	"runtime/pprof"
	"strings"
	"time"
)

type drink interface{ price(n int) int }
type latte struct{ cents int }
type tea struct{ cents int }

func (l *latte) price(n int) int { return n * l.cents }
func (t *tea) price(n int) int   { return n * t.cents }

func sum(ds []drink) (s int) {
	for i, d := range ds {
		s += d.price(i)
	}
	return s
}

func main() {
	profile := flag.String("profile", "", "write a CPU profile")
	flag.Parse()
	if *profile != "" {
		f, _ := os.Create(*profile)
		defer f.Close()
		if err := pprof.StartCPUProfile(f); err != nil {
			fmt.Println(err)
			return
		}
		defer pprof.StopCPUProfile()
	}
	ds := make([]drink, 1000)
	for i := range ds {
		ds[i] = &latte{450}
		if i%50 == 0 {
			ds[i] = &tea{300}
		}
	}
	total := 0
	best := time.Hour
	for range 10 {
		start := time.Now()
		for range 100_000 {
			total += sum(ds)
		}
		best = min(best, time.Since(start))
	}
	fmt.Fprintln(os.Stderr, strings.TrimSpace(fmt.Sprint(best.Round(time.Millisecond))), total != 0)
}
END
go build -o plain . && ./plain -profile default.pgo
go build -gcflags=-m=2 -o learned . 2>&1 | grep 'PGO devirtualizing'
./learned
go version -m learned | grep pgo | sed 's|/.*/||'
```

```text title="Example run"
go: creating new go.mod: module example.com/pgo
227ms true
./main.go:21:15: PGO devirtualizing interface call d.price to (*latte).price
200ms true
	path	example.com/pgo
	mod	example.com/pgo	(devel)	
	build	-pgo=default.pgo
```

The first number is without, the last one with the profile. The compiler has seen that `d.price` is nearly always the one of `latte`. So it asks "is it a latte?" and calculates at once, without the detour through the [interface](/programming/go/10-interfaces/). Such a small loop is the best case. In a whole service, expect the few percent from above. The profile may be some weeks old. You put it into Git and renew it now and then.

## Worked example: a service under load

A small shop service. Under load, it only manages a fraction of what you expect. **Step 1: load and profile at the same time.**

```bash
mkdir -p ~/code/svc && cd ~/code/svc
go mod init example.com/svc
cat > svc.go <<'END'
package svc

import (
	"encoding/json"
	"fmt"
	"net/http"
	"strings"
)

type Cake struct {
	Name  string `json:"name"`
	Cents int    `json:"cents"`
	Text  string `json:"text"`
}

var cakes = func() (cs []Cake) {
	for i := range 500 {
		cs = append(cs, Cake{fmt.Sprintf("Cake %03d", i), 400 + i, strings.Repeat("very good ", 5)})
	}
	return cs
}()

func Search(w http.ResponseWriter, r *http.Request) {
	q := r.FormValue("q")
	var hits []Cake
	for _, c := range cakes {
		if strings.Contains(strings.ToLower(c.Name+" "+c.Text), strings.ToLower(q)) {
			hits = append(hits, c)
		}
	}
	b, err := json.MarshalIndent(hits, "", "  ")
	if err != nil {
		http.Error(w, "something went wrong", http.StatusInternalServerError)
		return
	}
	w.Write(b)
}
END
cat > svc_test.go <<'END'
package svc

import (
	"net/http/httptest"
	"testing"
)

func BenchmarkSearch(b *testing.B) {
	b.ReportAllocs()
	for b.Loop() {
		w := httptest.NewRecorder()
		Search(w, httptest.NewRequest("GET", "/search?q=cake+01", nil))
		if w.Body.Len() < 500 {
			b.Fatal(w.Body)
		}
	}
}
END
go test -bench . -cpuprofile cpu.out | tee old.txt | grep Benchmark
go tool pprof -top -cum -focus=svc.Search svc.test cpu.out 2>/dev/null | grep -E 'flat|svc\.|strings\.|json\.Mar|concatstr|mallocgc$' | head -14
```

```text title="Example run"
go: creating new go.mod: module example.com/svc
BenchmarkSearch-4   	   10000	    113534 ns/op	   75635 B/op	    1032 allocs/op
File: svc.test
   focus=svc.Search
      flat  flat%   sum%        cum   cum%
         0     0%     0%      1.05s 74.47%  example.com/svc.BenchmarkSearch
     0.02s  1.42%  1.42%      1.05s 74.47%  example.com/svc.Search
     0.35s 24.82% 26.24%      0.65s 46.10%  strings.ToLower
     0.03s  2.13% 28.37%      0.36s 25.53%  runtime.mallocgc
     0.01s  0.71% 38.30%      0.26s 18.44%  strings.(*Builder).Grow
     0.02s  1.42% 39.72%      0.24s 17.02%  strings.(*Builder).grow
         0     0% 41.13%      0.18s 12.77%  runtime.concatstring3
     0.03s  2.13% 43.26%      0.18s 12.77%  runtime.concatstrings
         0     0% 43.97%      0.09s  6.38%  encoding/json.MarshalIndent
         0     0% 50.35%      0.07s  4.96%  encoding/json.Marshal (inline)
         0     0% 52.48%      0.07s  4.96%  strings.Contains (inline)
```

**Step 2: read.** Look at the column `cum`: `ToLower` and the gluing (`concatstring3`) take most of the time, not JSON. For each request, 500 texts are put together and made small, always the same ones. **Step 3: think.** They never change. So do it once in advance. **Step 4: change one thing, measure:**

```bash
cd ~/code/svc
cat > svc.go <<'END'
package svc

import (
	"encoding/json"
	"fmt"
	"net/http"
	"strings"
)

type Cake struct {
	Name  string `json:"name"`
	Cents int    `json:"cents"`
	Text  string `json:"text"`

	find string // new: name and text in small letters, made once
}

var cakes = func() (cs []Cake) {
	for i := range 500 {
		c := Cake{Name: fmt.Sprintf("Cake %03d", i), Cents: 400 + i, Text: strings.Repeat("very good ", 5)}
		c.find = strings.ToLower(c.Name + " " + c.Text) // new
		cs = append(cs, c)
	}
	return cs
}()

func Search(w http.ResponseWriter, r *http.Request) {
	q := strings.ToLower(r.FormValue("q")) // once, not 500 times
	var hits []Cake
	for _, c := range cakes {
		if strings.Contains(c.find, q) { // nothing is made here any more
			hits = append(hits, c)
		}
	}
	b, err := json.MarshalIndent(hits, "", "  ")
	if err != nil {
		http.Error(w, "something went wrong", http.StatusInternalServerError)
		return
	}
	w.Write(b)
}
END
go vet . && go test -bench . | tee new.txt | grep Benchmark
```

```text title="Example run"
BenchmarkSearch-4   	   60835	     18824 ns/op	   12069 B/op	      32 allocs/op
```

**Step 5: stop in time.** The next bar is now JSON. Is it worth it? How many requests per second do you need? If you can answer 20,000 and 200 come, you are finished. The best optimisation is the one you don't have to maintain.

## Demo lab: look at a running service

Time: 25 minutes. You need a browser, or you stay in the terminal.

1. A service that calculates, holds memory and lets goroutines leak, all at the same time:

   ```bash
   mkdir -p ~/code/patient && cd ~/code/patient
   cat > main.go <<'END'
   package main

   import (
   	"crypto/sha256"
   	"log"
   	"net/http"
   	_ "net/http/pprof"
   	"time"
   )

   var archive [][]byte

   func calculate() {
   	b := make([]byte, 1<<16)
   	for {
   		h := sha256.Sum256(b)
   		copy(b, h[:])
   	}
   }

   func keepEverything() {
   	for range time.Tick(10 * time.Millisecond) {
   		archive = append(archive, make([]byte, 1<<20))
   		if len(archive) > 200 {
   			return
   		}
   	}
   }

   func leak() {
   	for range 50 {
   		c := make(chan int)
   		go func() { c <- 1 }()
   	}
   }

   func main() {
   	go calculate()
   	go keepEverything()
   	leak()
   	log.Fatal(http.ListenAndServe("127.0.0.1:18038", nil))
   }
   END
   go build -o patient main.go
   ```

2. Three questions, three profiles:

   ```bash
   cd ~/code/patient
   ./patient > log.txt 2>&1 & p=$!
   sleep 3
   U=http://127.0.0.1:18038/debug/pprof
   echo "1. Who calculates?"
   go tool pprof -top -cum "$U/profile?seconds=2" 2>/dev/null | grep 'main\.'
   echo "2. Who holds memory?"
   go tool pprof -top "$U/heap?gc=1" 2>/dev/null | grep 'main\.'
   echo "3. Who will never wake up?"
   curl -s "$U/goroutineleak?debug=1" | grep -E 'total|main\.'
   kill $p
   ```

   ```text title="Example run"
   1. Who calculates?
            0     0%   100%      1.99s   100%  main.calculate
   2. Who holds memory?
     210.49MB 99.76% 99.76%   210.49MB 99.76%  main.keepEverything
   3. Who will never wake up?
   goroutineleak profile: total 50
   #	0x68155d	main.leak.func1+0x1d	/home/mira/code/patient/main.go:33
   ```

3. In the browser: start the service again, and `go tool pprof -http=: "http://127.0.0.1:18038/debug/pprof/profile?seconds=5"` (with quotes, because `?` is a special sign for the shell). Look at Flame Graph, Top and Source.

## Exercises

**Recall**

1. What does `flat` mean, what does `cum` mean?
2. Why does a CPU profile show nothing if a program waits for the database?
3. What is the difference between `inuse_space` and `alloc_space`?

**Apply**

4. Take a CPU profile of one of your own programs. What is the widest bar? Did you expect it?
5. Repair `till.sell`, so that `BenchmarkSell` becomes many times as fast.
6. Write a middleware with `pprof.Labels` for the route.

**Troubleshoot**

7. In the profile of a service: 35 percent `runtime.gcBgMarkWorker`, 15 percent `runtime.mallocgc`. What do you do next?
8. The memory of a service rises by 50 MB per hour. Describe your way to the line.
9. p50 is 5 ms, p99 800 ms. The CPU profile looks quite normal. Which tool now, and why?

**Design**

10. A colleague makes a function ten times as fast. It accounts for 2 percent of the time. How much faster does the program get?
11. Do you switch on profiling in production?
12. "Premature optimization is the root of all evil." When is it not premature?

<details>
<summary>Solutions</summary>

1. Time in the function itself; time in it and in all that it calls.
2. Whoever waits uses no CPU. The notes are only taken from those who are just running.
3. What is held now; everything since the start, including what was cleaned up long ago.
4. Your own observation. The answer to the second question is usually no.
5. `t.mu.Lock(); t.total += cents; t.mu.Unlock(); t.printBill()`. Or with `atomic.Int64`.
6. As in the text: `pprof.Do(r.Context(), pprof.Labels("route", ...), func(ctx context.Context) { next.ServeHTTP(w, r.WithContext(ctx)) })`. `r.Pattern` is only known behind the mux, so put this around the single handlers, or take the path without numbers.
7. The program allocates too much. Heap profile with `alloc_space` and `alloc_objects`, remove the largest. If there is memory to spare, `GOGC=200` as a first help.
8. Two heap profiles, one hour apart, `-base`. Look at the grown places, `inuse_space`. In addition the number of goroutines: if it rises too, the goroutine profile.
9. The execution trace, best with a flight recorder that is triggered at more than 500 ms. A profile is an average over all, the 1 percent disappears in it. Or a [distributed trace](/programming/go/33-metrics-and-traces/) if other services are involved.
10. By 1.8 percent. The rest of 98 percent stays (Amdahl's law).
11. Yes: the door inside, protected. It costs nothing as long as nobody asks. Continuous profiling (Pyroscope, Parca) about 1 percent.
12. When a measurement shows that it counts. And with decisions that are hard to change later: data formats, interfaces, the number of trips over the network.

</details>

## Break-fix scenario

Time limit: 30 minutes. Run `bash ~/learn/labs/programming/go/38-profiling/break.sh`. It makes `~/code/broken38`. Run it as it says.

**What Mira reports:** "The list of our best customers takes ages. Lena has already bought a faster computer. It doesn't help."

`TestFast` must be green, and the result must stay the same. **First take a profile, then look at the code.** Write down your guess before.

<details>
<summary>Solution</summary>

1. `go test -run Fast -cpuprofile cpu.out`, `go tool pprof -top -cum cpu.out`. The widest bar is not the sorting and not `time.Parse`, but the question about `known`: for each order, it walks through the whole list of customers with `slices.Contains`. 40,000 orders times up to 20,000 customers. A `map[string]bool` instead (or simply ask `sums`).
2. After that, it takes a hundredth of the time. Look at the profile again: now `sort.Slice` is the widest bar. But 3 lists in 0.04 seconds are enough. Stop here.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A function has flat 0.1 s and cum 9 s. What does this mean?
- It is very slow itself
+ It calls something that is slow
- It is called rarely
! Go down from there to the one that works itself.

? What does the width of a bar in a flame graph say?
+ The share of the time
- When it happened
- The number of lines
! Left and right mean nothing.

? A service is slow, but the CPU is at 5 percent. Which profile first?
- CPU
+ Goroutine
- Heap
! Everybody is waiting. The question is for what.

? With which view of the heap profile do you search for a leak? Type its name.
= inuse_space
! Best as a difference of two profiles.

? How often per second does the CPU profile look? Type the number.
= 100
! After 10 seconds, about 1000 notes per busy core.

? What shows why **one** single request was slow?
- The CPU profile
+ The execution trace
- `go vet`
! It records the course, not a statistic.

? What must the file with the profile for PGO be called, beside `main.go`? Type it.
= default.pgo
! `go build` finds it by itself.

? What do you do with several findings?
- Change all at once
+ Change one, then measure again
- The smallest first
! Otherwise you don't know what helped.

? Where do you offer `/debug/pprof`?
- On the public address, it's harmless
+ Only inside, for example on 127.0.0.1
- Nowhere, ever
! It shows the inside and costs time.

? What does the flight recorder do?
+ It always keeps the last seconds of the trace, to be saved when needed
- It films the screen
- It writes everything to the disk
! For the rare hiccup.
```

## Common mistakes

- **Optimising by feeling.**
- **Profiling without load, or with toy data.** Three orders are always fast.
- **Taking `runtime.*` for the guilty one.** `mallocgc` and `memmove` are the result. Look who calls them (`-peek mallocgc`).
- **Comparing two single measurements.** Use [benchstat](/programming/go/17-benchmarks-and-fuzzing/) with ten.
- **Going on forever.** Set a goal before you start.

## In production

- **Continuous profiling** has an answer to "what was at 3:14?", because it was already running. An agent on each node, or a small library in the program, takes a short CPU profile again and again, for example 10 seconds of each minute, and sends it to a central place, with labels for service and version. So you can compare yesterday's version with today's. (Tools: Pyroscope, Parca.)
- **Take the profile before the restart.** A restart repairs the symptom and destroys the evidence. Heap, goroutine, 10 seconds of CPU: one small script.

- **Keep the sick one.** `kubectl label pod shop-7 app=sick --overwrite`: with the wrong label, it no longer gets requests, and the deployment starts a healthy one in its place. Now you have all the time in the world to look at it.
- **Costs:** 10 percent less CPU over 400 containers are a real sum on the bill. The flame graph over everything shows where they hide: usually in JSON, in logging, and in things that nobody needs any more.

## The same idea in other languages

- **[Python](/programming/python/34-performance/):** `cProfile`, and `py-spy`, which looks into a running program from outside.
- **[Rust](/programming/rust/43-performance/):** `perf` and `cargo flamegraph`. No runtime that helps, but the kernel can do it.
- **Everywhere:** eBPF profilers look at all programs of a machine at the same time, whatever they are written in.

## Oral questions

1. *A service is slow. How do you go about it?* Strong answer: metric, CPU busy or waiting, matching profile, under load, one change, measure, goal. ([Mental model](#mental-model))
2. *How does the CPU profiler work?* Strong answer: samples, 100 per second, signal, stack, statistic, small cost. ([Basics](#the-basics-first))
3. *What is the difference between a profile and a trace?* Strong answer: statistic against course, many against one, cost, scheduler and GC visible. ([Execution trace](#the-execution-trace-everything-to-the-microsecond))
4. *How do you find a memory leak?* Strong answer: two profiles, difference, `inuse_space`, goroutines, sub-slices, maps. ([Memory](#memory-four-views-of-one-profile))
5. *What is PGO?* Strong answer: profile from production, inlining, devirtualising, `default.pgo`, a few percent for nothing. ([PGO](#the-compiler-learns-pgo))

## Cheat sheet

| Task | Command |
| --- | --- |
| From a benchmark | `go test -bench X -cpuprofile cpu.out -memprofile mem.out` |
| Web view | `go tool pprof -http=: cpu.out` |
| Table | `go tool pprof -top -cum cpu.out` |
| Line by line | `go tool pprof -list 'Func' cpu.out` |
| Who calls it? | `go tool pprof -peek 'mallocgc' cpu.out` |
| Difference | `go tool pprof -base old.out new.out` |
| Running service | `go tool pprof "http://localhost:6060/debug/pprof/profile?seconds=30"` |
| Allocations | `-sample_index=alloc_objects` |
| Trace | `curl -o t.out '.../debug/pprof/trace?seconds=5'; go tool trace t.out` |
| PGO | `cp cpu.out default.pgo; go build` |

## Primary sources

- [Diagnostics](https://go.dev/doc/diagnostics) and [Profile-guided optimization](https://go.dev/doc/pgo)
- [The Go blog: Profiling Go Programs](https://go.dev/blog/pprof)
- [The Go blog: More powerful Go execution traces](https://go.dev/blog/execution-traces-2024)
- [The Go blog: Flight Recorder in Go](https://go.dev/blog/flight-recorder)
- [Package `net/http/pprof`](https://pkg.go.dev/net/http/pprof)

```next
The monthly report: 40 seconds have become one. You had spent the whole Saturday on the wrong three percent, and you will never do that again. (You will. But less often.)
On your walk through the runtime, you have passed a door several times. A yellow sign hangs on it: `unsafe`. And beside it another one, `import "C"`. Behind them, Go's rules no longer apply. It's time to see what's there, so that you know when to leave the door shut.
/programming/go/39-cgo-and-unsafe/ | cgo and unsafe
```
