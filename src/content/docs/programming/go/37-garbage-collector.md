---
title: The garbage collector
description: Who cleans up while the shop is open. Marking and sweeping, GOGC and GOMEMLIMIT, pauses, sync.Pool, and settings for containers.
sidebar:
  label: The garbage collector
  order: 37
---

*Tested with Go 1.27.5 on Linux (x86-64), 4 cores. Time: about 90 minutes with the exercises.*

```story
In the evening, Lena used to close the café, put the chairs on the tables and mop. Nobody was in the way. But the harbour is open round the clock.
So now there is Pétur. He sweeps while the guests are sitting there. He takes away what nobody needs any more, and never a cup that somebody still wants to drink from. How does he know? He doesn't ask "is this rubbish?". He goes from table to table, puts a little flag on everything that belongs to somebody, and in the end he takes what has no flag.
Your Go program has a Pétur too. You have never seen him. Only on some days, you wonder why a quarter of the CPU is gone.
```

```guess
? What does the garbage collector have to look at: the living values or the dead ones?
- The dead ones, it wants to remove them
+ The living ones
- All of them
! It follows the pointers from what is surely alive. Everything it doesn't reach is dead. So the work depends on how much **lives**, not on how much rubbish there is. A program with little live data can produce rubbish cheaply.
```

## The basics first

A value on the [heap](/programming/go/36-memory/) is alive if you can reach it: from a global variable or from the stack of a goroutine, over any number of pointers. The rest is rubbish. The **garbage collector** (GC) works in rounds:

1. **Mark:** begin at the roots (globals, stacks), follow all pointers, mark everything.
2. **Sweep:** what was not marked becomes free room.

```scene
title Mark and sweep
r person 0,0.8 "roots" "stacks, globals"
a box 35,0 "order" ""
b box 35,1.6 "guest" ""
c box 70,0 "cake" ""
d box 70,0.8 "old bill" ""
e box 100,0.8 "old note" ""
step Begin at the roots. What do they point to? | r>a "mark" green; r>b "mark" green | hi r
step Go on from there. The cake belongs to the order. | a>c "mark" green | hi a,b
step The old bill points to the old note, but nobody points to the bill. Not reached. | d>e "" gray | hi d,e
step Sweep: both places are free again. | a>c "" green | hi a,b,c
```

How often does it do that? When the heap has **doubled** since the last round. You can watch it:

```bash
mkdir -p ~/code/gc && cd ~/code/gc
cat > main.go <<'END'
package main

import "fmt"

type order struct {
	id    int
	thing [100]byte
}

var live []*order // a shop with 50,000 open orders

func main() {
	for i := range 50_000 {
		live = append(live, &order{id: i})
	}
	for i := range 20_000_000 { // each new order replaces an old one
		live[i%len(live)] = &order{id: i}
	}
	fmt.Println("done", len(live))
}
END
go build -o gc main.go
GODEBUG=gctrace=1 ./gc 2> trace.txt
wc -l < trace.txt
sed -n '100p' trace.txt
```

```text title="Example run"
done 50000
318
gc 100 @0.368s 7%: 0.046+0.89+0.039 ms clock, 0.18+0.020/0.70/0.043+0.15 ms cpu, 12->13->6 MB, 14 MB goal, 0 MB stacks, 0 MB globals, 4 P
```

Take the line apart:

| Piece | Meaning |
| --- | --- |
| `gc 100 @...s` | the 100th round, so many seconds after the start |
| `...%:` | share of all CPU that the GC has used since the start |
| `a+b+c ms clock` | short stop, **marking beside the running program**, short stop |
| `... ms cpu` | the same in computing time, over all cores. The middle part is split again, `a/b/c`: help by the goroutines, marking in the background, marking in idle time |
| `stacks`, `globals` | the roots that must be looked through as well |
| `x->y->z MB` | heap at the start of the round, at the end, and of that alive |
| `... MB goal` | the round should be finished before the heap gets this large |
| `4 P` | number of [Ps](/programming/go/35-scheduler/) |

The program stands still only for `a` and `c`: fractions of a millisecond. That is the special thing about Go's GC. It is not the fastest, but it hardly ever holds up the guests.

And values **on the heap** never move. ([Stacks](/programming/go/36-memory/) do, when they grow.) The GC frees what is dead, and everything living stays where it is.

:::tip[First visit?]
Take [the two settings](#the-two-settings) with you, above all `GOMEMLIMIT` in containers. How marking works inside is for later.
:::

## Why this matters

For most services, the GC is invisible: 1 to 5 percent of the CPU. Two situations make it visible. **One:** very many allocations. Then it runs constantly and eats 25 percent and more. **Two:** a container with a memory limit. The GC knows nothing about the limit, unless you tell it. The program is killed with "OOMKilled", although half of its memory was rubbish that only had to be swept.

## Objectives

After this page you can:

- explain marking, sweeping and the short stops
- calculate how much memory a program takes with a certain `GOGC`
- set `GOMEMLIMIT` for a container, and say when that goes wrong
- read `gctrace`, and decide between "allocate less" and "turn a screw"
- use `sync.Pool`, cleanups and weak pointers correctly

## Prerequisites

- [Memory](/programming/go/36-memory/)
- [The scheduler](/programming/go/35-scheduler/)

## Mental model

```mermaid
flowchart LR
  I["quiet: program allocates, heap grows"] -->|"goal nearly reached"| S1["stop, under 0.1 ms: switch on"]
  S1 --> M["mark: 25 percent of the CPU, program goes on"]
  M --> S2["stop, under 0.1 ms: finish"]
  S2 --> W["sweep: bit by bit, on the side"]
  W --> I
```

Memory against computing time: that is the whole trade. If you let more rubbish lie around, you have to sweep less often. **The amount of work per round depends on the living data. The number of rounds depends on how much you produce, and on how much room you allow.**

## In depth

### How can one mark while others are moving things?

Pétur has already been to table 1 and has put flags there. Now a guest carries a cup from table 5 (not visited yet) to table 1. Pétur comes to table 5, doesn't see the cup, and later it has no flag. He throws away a full cup.

So there is a rule: **during marking, whoever moves a pointer reports it.** The compiler builds a small check into each writing of a pointer, the **write barrier**. If marking is in progress, the pointer is written on a list, and the GC looks at it as well. That's why everything is slightly slower during marking.

In the literature, you read of three colours. It is the same idea:

- **white:** not yet seen. At the end: rubbish
- **grey:** seen, but its pointers have not been followed yet. This is the to-do list
- **black:** done

If no grey ones are left, the marking is finished.

### Green Tea: sweeping by the shelf

Since Go 1.26, the marking works differently from before. The old way jumped from value to value, across the whole memory. For each jump, the processor waited for the [main memory](/programming/go/36-memory/#neighbours-in-the-cache). The new way, called **Green Tea**, collects: it puts not single values but whole **pages** (8 KB with values of the same size) on the to-do list, and then looks at everything that was marked on such a page in one go. Pétur now goes shelf by shelf instead of zigzag. That saves 10 to 40 percent of the GC work in programs that keep it busy, and on newer processors a bit more, because they can check many values at once.

You don't have to do anything for it. But when comparing old measurements, think of it.

### The two settings

**`GOGC`** (default 100) says how much rubbish may collect: 100 percent of the living heap. Roughly:

> goal = living heap × (1 + GOGC/100)

The real peak may lie above it, because the program goes on taking memory while the GC is marking. With a tiny heap and very many allocations, as in the next example, that is a lot. With hundreds of megabytes alive, it hardly shows.

```bash
cd ~/code/gc
cat > run.sh <<'END'
# prints rounds, CPU time and the highest memory use of one run
# shift: the first argument is the name, the rest are settings. %U: CPU time in seconds
name=$1; shift
env "$@" GODEBUG=gctrace=1 bash -c 'TIMEFORMAT="%U"; time ./gc > /dev/null' 2> t.txt
# the number before the first -> of each round, and of those the largest
peak=$(grep '^gc ' t.txt | sed 's/.*, \([0-9]*\)->.*/\1/' | sort -n | tail -1)
printf '%-28s %4s rounds, CPU %5s s, largest heap %3s MB\n' "$name" "$(grep -c '^gc ' t.txt)" "$(tail -1 t.txt)" "$peak"
END
bash run.sh "GOGC=50" GOGC=50
bash run.sh "GOGC=100" GOGC=100
bash run.sh "GOGC=400" GOGC=400
bash run.sh "GOGC=off GOMEMLIMIT=100MiB" GOGC=off GOMEMLIMIT=100MiB
```

```text title="Example run"
GOGC=50                       602 rounds, CPU 2.447 s, largest heap  12 MB
GOGC=100                      320 rounds, CPU 1.730 s, largest heap  19 MB
GOGC=400                       77 rounds, CPU 1.177 s, largest heap  39 MB
GOGC=off GOMEMLIMIT=100MiB     27 rounds, CPU 1.139 s, largest heap  85 MB
```

The first three lines are the trade in numbers: more memory, fewer rounds, less CPU.

**`GOMEMLIMIT`** is a limit for everything that Go takes: heap, stacks, administration. If the program gets near it, the GC runs more often, no matter what `GOGC` says. In a container that is exactly what was missing:

```boxes
title Container with a limit of 512 MB
row Quiet, 200 MB live: goal 400 MB, all is well
seg live | 200 | green | 20
seg rubbish | up to 200 | orange | 20
seg air | | gray | 11
row Small rush, 270 MB live: goal 540 MB, too much
seg live | 270 | green | 27
seg rubbish | up to 242 | orange | 24
seg kill | | red | 3
row The same rush with GOMEMLIMIT=460MiB: sweeps earlier
seg live | 270 | green | 27
seg rubbish | up to 190 | orange | 19
seg air | | gray | 5
```

**The recipe for a container:** `GOMEMLIMIT` to about 90 percent of the limit, leave `GOGC` at 100. The 10 percent are for what Go doesn't count: C libraries, the program itself, the kernel's buffers. Go does **not** set it by itself, unlike `GOMAXPROCS`.

In Kubernetes, it can be done in the description of the pod: a variable with `resourceFieldRef: limits.memory` gives the full 100 percent. (If the kernel kills a container because of its memory, Kubernetes shows the word `OOMKilled`.) For 90, write the number yourself, or calculate it at the start with `debug.SetMemoryLimit`.

### When the limit turns into a trap

What if the **living** data alone need more than `GOMEMLIMIT`? Sweeping finds nothing. The GC starts again at once, and again. So that the program doesn't do anything else any more, it may use at most 50 percent of the CPU. Then it simply takes more memory than the limit says. `GOMEMLIMIT` is therefore a **soft** limit: a request, not a wall.

If you see a service that suddenly needs double the CPU and whose memory is stuck just under the limit: this is it. The cure is not the screw. Either there is a leak, or it simply needs more memory.

**`GOGC=off` with `GOMEMLIMIT`** (last line above) uses all the room before sweeping. Good for a job that has the container for itself. For a service whose load varies, I'd leave `GOGC` on.

### Who pays? Mark assists

What if goroutines produce faster than the GC can mark? Then everyone who allocates must **help**: with each allocation, mark a little. This is called an **assist**. In a [profile](/programming/go/38-profiling/), you see it as `runtime.gcAssistAlloc`. For the guests, it means: a request gets slower, exactly when there is a rush. So a bad p99 with a good p50 is often caused by the GC, even though its stops are tiny.

### Less rubbish: `sync.Pool`

Large buffers that are needed again and again, very briefly: lend them out instead of making new ones.

```bash
mkdir -p ~/code/pool37 && cd ~/code/pool37
go mod init example.com/pool37
cat > page_test.go <<'END'
package pool37

import (
	"bytes"
	"io"
	"sync"
	"testing"
)

var row = bytes.Repeat([]byte("carrot cake "), 20)

func fill(b *bytes.Buffer) {
	for range 100 {
		b.Write(row)
	}
}

func pageNew(w io.Writer) {
	var b bytes.Buffer
	fill(&b)
	w.Write(b.Bytes())
}

var buffers = sync.Pool{New: func() any { return new(bytes.Buffer) }}

func pagePool(w io.Writer) {
	b := buffers.Get().(*bytes.Buffer)
	defer buffers.Put(b)
	b.Reset() // there is still something from the last one in it
	fill(b)
	w.Write(b.Bytes())
}

func BenchmarkNew(b *testing.B) {
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			pageNew(io.Discard)
		}
	})
}

func BenchmarkPool(b *testing.B) {
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			pagePool(io.Discard)
		}
	})
}
END
go test -bench . -benchmem | grep Benchmark
```

```text title="Example run"
go: creating new go.mod: module example.com/pool37
BenchmarkNew-4    	   61180	     19934 ns/op	   65232 B/op	       8 allocs/op
BenchmarkPool-4   	 6182020	       319.1 ns/op	       0 B/op	       0 allocs/op
```

Three rules, and each violation is a nasty mistake:

1. **Reset before use.** Otherwise the next guest reads the bill of the last one. This has really happened, in large systems.
2. **After `Put`, never touch it again**, and don't return `b.Bytes()`. Somebody else is already writing into it.
3. **Don't put back giants.** One request with 50 MB, and the pool keeps 50 MB. `if b.Cap() > 64<<10 { return }`.

A pool is not a cache: the GC may empty it at any time. For things that must be closed (connections), it is the wrong tool.

### Clean up something that is not memory

Files and connections are closed with `defer f.Close()`. Not by the GC: nobody knows when it comes. As a safety net below it, there is **`runtime.AddCleanup`** (since 1.24), the better successor of `SetFinalizer`:

```go title="cleanup/main.go"
package main

import (
	"fmt"
	"runtime"
	"time"
	"weak"
)

type menu struct{ pages [1 << 20]byte }

func main() {
	m := new(menu)
	runtime.AddCleanup(m, func(name string) { fmt.Println("cleaned up:", name) }, "menu")
	w := weak.Make(m) // a pointer that doesn't hold

	fmt.Println("there:", w.Value() != nil)
	runtime.KeepAlive(m) // until here, m is needed

	runtime.GC()
	time.Sleep(10 * time.Millisecond)
	fmt.Println("there:", w.Value() != nil)
}
```

```text
there: true
cleaned up: menu
there: false
```

`AddCleanup` takes three things: the pointer to watch, a function, and a value that this function gets later. **The trap:** neither the function nor the value may use `m` itself. Otherwise `m` is still needed, forever, and the cleanup never comes. Hand over only what must be cleaned up, such as the name or the number of a file. If you hand over `m` directly, you get a panic. But if the function only contains it by accident (`func(int) { m.log() }`), nobody tells you.

Why better than `SetFinalizer`? The finalizer gets the whole object and can bring it back to life, so its memory comes free only one round later. In a circle of objects, it may never run. And there can only be one per object.

**`weak.Pointer`** remembers something without keeping it alive. With it, you build caches that let go by themselves when nobody else needs the value. The package `unique` works like that inside: it stores equal texts only once (`unique.Make(s)`).

`unique.Make(s)` returns a **handle** of 8 bytes. Two handles are compared like two pointers, no matter how long the texts are, and `h.Value()` gives the text back. This pays off if few different texts occur millions of times.

Storing equal texts only once is called **interning**. In your struct, you then write the handle and not the text: `Branch unique.Handle[string]` instead of `Branch string`, and fill it with `unique.Make("harbour")`. That's 8 bytes instead of 16, and the letters lie in memory only once. Each `Make` looks into a common table, so do it when reading in, not at each comparison.

### Turn a screw, or allocate less?

| You see | Do |
| --- | --- |
| GC under 5 percent | nothing |
| GC 10 to 30 percent, enough memory free | raise `GOGC` to 200 or 400. One line, done |
| GC 10 to 30 percent, no memory free | [profile](/programming/go/38-profiling/) the allocations, remove the largest |
| OOMKilled, live heap far below the limit | set `GOMEMLIMIT` |
| OOMKilled, live heap near the limit | leak, or too little memory. Heap profile |
| live heap many GB, with countless small pointers | fewer pointers: values in slices, numbers instead of pointers |

## Worked example: a garbage collector in 60 lines

**What does it need?** Values with pointers, roots, a to-do list. **Step 1: the storeroom** is a slice of cells. **Step 2: mark** from the roots with a to-do list (the grey ones). **Step 3: sweep:** go through all, free the unmarked, remove the marks for the next round.

```go title="toygc/main.go"
package main

import (
	"fmt"
	"slices"
)

type cell struct {
	name   string // "" means free
	refs   []int  // points to other cells
	marked bool
}

type heap struct {
	cells []cell
	roots []int
}

func (h *heap) alloc(name string, refs ...int) int {
	i := slices.IndexFunc(h.cells, func(c cell) bool { return c.name == "" })
	if i < 0 {
		h.cells = append(h.cells, cell{})
		i = len(h.cells) - 1
	}
	h.cells[i] = cell{name: name, refs: refs}
	return i
}

func (h *heap) collect() (looked int, freed []string) {
	grey := slices.Clone(h.roots) // the to-do list
	for len(grey) > 0 {
		i := grey[len(grey)-1]
		grey = grey[:len(grey)-1]
		if h.cells[i].marked {
			continue
		}
		h.cells[i].marked = true // now it is black
		looked++
		grey = append(grey, h.cells[i].refs...)
	}
	for i := range h.cells {
		c := &h.cells[i]
		if !c.marked && c.name != "" {
			freed = append(freed, c.name)
			*c = cell{}
		}
		c.marked = false
	}
	return looked, freed
}

func main() {
	h := &heap{}
	cake := h.alloc("cake")
	order := h.alloc("order", cake)
	bill := h.alloc("old bill")
	note := h.alloc("old note", bill)
	h.cells[bill].refs = []int{note} // the two point to each other
	h.roots = []int{order}

	fmt.Println(h.collect())
	fmt.Println("the next one gets place", h.alloc("tea"))
	h.roots = nil
	fmt.Println(h.collect())
}
```

```text
2 [old bill old note]
the next one gets place 2
0 [cake order tea]
```

**Step 4: look at the circle.** Bill and note point to each other. A system that only counts "how many point to me?" (reference counting, as with `Rc` in Rust) would never free them: both have the count 1. Python counts too, and therefore needs a second collector just for such circles. Marking doesn't care. If no way leads there from the roots, it's gone.

The real one (`runtime/mgc.go`) adds: all this while others are writing, on several cores, and with statistics on when to begin.

## Demo lab: from the kill to the limit

Time: 25 minutes. You play a container with 360 MB that kills whoever takes more.

1. A program with 200 MB of living data and constant new rubbish. It has a guard built in, which plays the kernel:

   ```bash
   mkdir -p ~/code/oom && cd ~/code/oom
   cat > main.go <<'END'
   package main

   import (
   	"fmt"
   	"os"
   	"runtime/metrics"
   	"time"
   )

   // guard ends the program if Go holds more than limit MB, like the kernel in a container.
   func guard(limit uint64) {
   	s := []metrics.Sample{{Name: "/memory/classes/total:bytes"}, {Name: "/memory/classes/heap/released:bytes"}}
   	for ; ; time.Sleep(100 * time.Microsecond) {
   		metrics.Read(s)
   		if mb := (s[0].Value.Uint64() - s[1].Value.Uint64()) >> 20; mb > limit {
   			fmt.Printf("OOMKilled at %d MB\n", mb)
   			os.Exit(137)
   		}
   	}
   }

   var sink []byte

   func main() {
   	live := make([][]byte, 200)
   	for i := range live {
   		live[i] = make([]byte, 1<<20)
   	}
   	go guard(360)
   	start := time.Now()
   	for i := 0; time.Since(start) < 2*time.Second; i++ {
   		sink = make([]byte, 64<<10)
   		if i%32 == 0 {
   			time.Sleep(50 * time.Microsecond) // a guest thinks
   		}
   		live[i%200][0]++
   	}
   	fmt.Println("alive after two seconds")
   }
   END
   go build -o oom main.go
   ./oom; echo "exit code $?"
   GOMEMLIMIT=300MiB ./oom; echo "exit code $?"
   ```

   (In `runtime/metrics`, each value has a kind. A name that doesn't exist gives `KindBad`, and `Uint64()` on the wrong kind is a panic. So in a real program, ask `s[0].Value.Kind() == metrics.KindUint64` once at the start.)

   ```text title="Example run"
   OOMKilled at 361 MB
   exit code 137
   alive after two seconds
   exit code 0
   ```

2. Calculate: 200 MB live, `GOGC=100`. What is the goal? About 400 MB. The container allows 360. The GC sees no reason to hurry, and the kernel no reason to wait.

3. Now set the limit **too low**: `GODEBUG=gctrace=1 GOMEMLIMIT=180MiB ./oom 2>&1 | tail -2`. The living data alone need more. The number behind `gc` is the number of the round: now there are hundreds or thousands, and still the heap stays at 200 MB. The limit is a request. Here, a round is cheap, because our blocks contain no pointers: look at the percent value in the line. With many small values and pointers, the same thing becomes the **death spiral**: up to half of the computing time goes into cleaning, and nothing gets free.

## Exercises

**Recall**

1. What is a root?
2. What do `GOGC=100` and `GOGC=400` mean?
3. Why is `GOMEMLIMIT` called soft?

**Apply**

4. A program has 300 MB of living data. What peak do you expect with `GOGC=100`, 50, 200?
5. Write a pool for `[]byte` that doesn't keep anything over 1 MB.
6. Print from the running program how much of the CPU the GC has used (`/cpu/classes/gc/total:cpu-seconds` and `/cpu/classes/total:cpu-seconds`).

**Troubleshoot**

7. Since the traffic has grown, CPU is at 100 percent, memory is stuck exactly at `GOMEMLIMIT`. Diagnosis?
8. In one of a thousand answers, there is a piece of another customer's answer. In the last version, somebody introduced `sync.Pool`. Which two mistakes do you search for?
9. `gctrace` shows 40 rounds per second, `4->4->1 MB, 4 MB goal`. What is special about a program with so little living data, and what helps?

**Design**

10. A job reads 20 GB, calculates and ends after 3 minutes. Container with 4 GB. Which settings?
11. "Go has a garbage collector, so it isn't suitable for a trading system." What do you say?
12. You want to keep 200 million small records in memory. How do you store them so that the GC doesn't notice?

<details>
<summary>Solutions</summary>

1. A place from which marking begins: global variables, and the stacks of all goroutines.
2. The next round is finished when as much rubbish as living data has come together, or four times as much.
3. If the living data don't fit, Go exceeds it instead of standing still.
4. Roughly 600, 450, 900 MB.
5. Like `sync.Pool{New: func() any { b := make([]byte, 0, 4096); return &b }}`, and in `put`: `if cap(*b) <= 1<<20 { *b = (*b)[:0]; pool.Put(b) }`. One stores `*[]byte`, because putting a slice into an `any` would itself be an allocation.
6. Two `metrics.Sample`, `metrics.Read(s)`, divide the two `Float64()`. The numbers are updated with each GC round.
7. The living data don't fit into the limit any more, the GC runs constantly. Give it more memory or keep less. Heap profile.
8. `Reset` forgotten, or `Bytes()` of the buffer used or returned after `Put`.
9. The heap never goes below a goal of 4 MB. With tiny live data and much rubbish, there are many rounds, each one very cheap. `GOGC=400` moves the goal to 16 MB and quarters the number. Or `GOMEMLIMIT` with `GOGC=off`.
10. `GOGC=off`, `GOMEMLIMIT=3600MiB`. It uses the room and hardly ever sweeps.
11. The stops are under a millisecond, often under 0.1. For most trading systems, that's enough, and critical paths can be written without allocations. For microseconds guaranteed, one takes C++, Rust or hardware.
12. Without pointers: a `[]record` with numbers instead of strings, texts in one large `[]byte` with positions. Such blocks are not looked through. Or a database.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/37-garbage-collector/break.sh`. It makes `~/code/broken37`. Run the tests as it says.

**What Lena reports:** "Since the bills are 'faster', Þórdís gets the bill of table 4 on hers. And it's not even faster!"

All tests must be green, also with `go test -race -count=20`.

<details>
<summary>Solution</summary>

1. `b.Reset()` is missing after `Get`: the old bill is still in the buffer.
2. `Bill` returns `b.Bytes()`. This points into the buffer, which has already been given back. Return a copy: `b.String()`, or `bytes.Clone(b.Bytes())`.
3. `runtime.GC()` "to clean up" at every tenth table. It empties the pool too and makes everything slow. Remove it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does the work of one GC round mainly depend on?
- The amount of rubbish
+ The amount of living data
- The number of functions
! It only follows what can be reached.

? 200 MB live, `GOGC=100`. How large does the heap get, roughly?
- 200 MB
+ 400 MB
- 300 MB
! 100 percent rubbish on top.

? Which variable tells Go about the memory limit of the container? Type it.
= GOMEMLIMIT
! Set it to about 90 percent of the limit.

? Two dead values point to each other. What does the GC of Go do?
+ It frees both
- It keeps both forever
- It reports an error
! No way leads there from the roots.

? How long does a Go program usually stand still per round?
+ Fractions of a millisecond
- About 100 milliseconds
- As long as marking takes
! Marking happens beside the running program.

? What must you do with a buffer from `sync.Pool` before using it? Type the method of `bytes.Buffer`.
= Reset
! There may be something from the last user in it.

? What do you do if the GC needs 20 percent of the CPU and there is plenty of memory?
+ Raise `GOGC`
- Lower `GOGC`
- `runtime.GC()` more often
! More room, fewer rounds.

? What happens if the living data are larger than `GOMEMLIMIT`?
- The program is ended
+ The GC runs very often, and the limit is exceeded
- Nothing special
! It may use at most half of the CPU.

? Who closes a forgotten file reliably and in time?
- The garbage collector
+ Nobody. Only `defer f.Close()`
- `sync.Pool`
! A cleanup is only a safety net.

? What is it called when a goroutine must help with marking because it allocates a lot? Type the word.
= assist
= mark assist
! It makes single requests slower during a rush.
```

## Common mistakes

- **Container without `GOMEMLIMIT`.**
- **`GOMEMLIMIT` = container limit, to the byte.** No air for the rest.
- **Lowering `GOGC` against a leak.** It delays the end and costs CPU.
- **Pools everywhere.** For small things, the pool costs more than the allocation.
- **Finalizers for business logic.**

## In production

- **Metrics:** `go_gc_duration_seconds` (stops), `go_memstats_heap_alloc_bytes`, `go_gc_gomemlimit_bytes`, and the share of the GC in the CPU.
- **The saw-tooth in the memory graph is healthy.** Only if the **lower** points rise over days is there a leak.
- **After each Go version, measure again.** The GC has changed in nearly every version, almost always for the better.

## The same idea in other languages

- **[Python](/programming/python/32-memory/):** counts references and frees at once. A second collector finds the circles.
- **[Rust](/programming/rust/08-ownership/):** no garbage collector. The compiler knows from the ownership where each value ends.
- **Java:** moves values around when cleaning up, and distinguishes young and old ones. Faster allocations, many more screws.

## Oral questions

1. *How does Go's garbage collector work?* Strong answer: concurrent mark and sweep, roots, three colours, write barrier, two short stops, doesn't move anything. ([Basics](#the-basics-first), [Marking](#how-can-one-mark-while-others-are-moving-things))
2. *What do `GOGC` and `GOMEMLIMIT` do?* Strong answer: ratio against live, soft limit, formula, container recipe, death spiral. ([Two settings](#the-two-settings))
3. *A pod is OOMKilled. How do you go about it?* Strong answer: live heap or rubbish, limit set, heap profile, goroutines, memory outside of Go. ([Turn a screw](#turn-a-screw-or-allocate-less))
4. *When does `sync.Pool` help, and what are its dangers?* Strong answer: large, short-lived, often, reset, not after put, giants, emptied at any time. ([Less rubbish](#less-rubbish-syncpool))
5. *The stops are short, but p99 is bad. Can it be the GC all the same?* Strong answer: assists, 25 percent of the CPU, caches, allocate less. ([Who pays](#who-pays-mark-assists))

## Cheat sheet

| Task | How |
| --- | --- |
| Watch | `GODEBUG=gctrace=1 ./prog` |
| Less often | `GOGC=200` |
| Limit | `GOMEMLIMIT=460MiB` |
| In the program | `debug.SetGCPercent(200)` (returns the old value; -1 switches it off, as `GOGC=off` does), `debug.SetMemoryLimit(n)` |
| Pool | `b := p.Get().(*bytes.Buffer); b.Reset(); defer p.Put(b)` |
| Safety net | `runtime.AddCleanup(ptr, f, arg)` |
| Doesn't hold | `weak.Make(ptr)`, `.Value()` |
| Force a round (tests only) | `runtime.GC()` |
| Share of the CPU | `/cpu/classes/gc/total:cpu-seconds` |

## Primary sources

- [A Guide to the Go Garbage Collector](https://go.dev/doc/gc-guide), with a small simulator
- [The Go blog: The Green Tea Garbage Collector](https://go.dev/blog/greenteagc)
- [`runtime/mgc.go`](https://go.dev/src/runtime/mgc.go), the comment at the beginning
- [Package `runtime`: environment variables](https://pkg.go.dev/runtime#hdr-Environment_Variables)

```next
Pétur sweeps on. Nobody has complained for weeks, and he takes that as the highest praise.
You can now say how the memory behaves. But when a service is slow, there are 20,000 lines in front of you, and everybody has a suspicion. Lena suspects the database, Tom the network, you the JSON. In experience, all three are wrong. There is a tool that has no opinion. It simply looks.
/programming/go/38-profiling/ | Profiling
```
