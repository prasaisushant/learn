---
title: Memory
description: Where values live. Stack and heap, escape analysis, what an allocation costs, struct layout, cache lines, and slices that hold a gigabyte hostage.
sidebar:
  label: Memory
  order: 36
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 100 minutes with the exercises.*

```story
The evaluation of the logs runs every night. It needs 4 minutes. A student whom Lena knows from the bakery course looks at your code, changes two lines and says: "Try again." 38 seconds.
"What did you do?" "Nothing special. Your program made 900 million little boxes and threw them away again. Now it makes 12."
You had not seen a single box. Nowhere does it say `new`. So who made them?
```

```guess
? Which of these two lines puts a value on the heap: `p := new(int)` or `x := 5`?
- The first one, because of `new`
- The second one
+ It depends on neither. The compiler looks at what happens afterwards
! In Go, neither `new` nor `&` decides where something lives. The compiler asks: could somebody still need the value when the function has ended? Only then does it have to go to the heap. On this page, you ask it to show you its decisions.
```

## The basics first

There are two places for values:

```cards
box | The stack | The tray of a function call. All local values lie on it. If the function ends, the tray is taken away, with everything on it. Costs practically nothing.
house | The heap | The storeroom. Things stay as long as somebody points to them. Somebody must find a place for each one, and somebody must clean up later: the [garbage collector](/programming/go/37-garbage-collector/).
```

Each goroutine has its own stack. The heap is shared by all.

```go title="places/main.go"
package main

import (
	"fmt"
	"testing"
)

type cup struct{ size, sugar int }

func onStack() int {
	c := cup{3, 1}
	p := &c // a pointer, but it doesn't leave the function
	return p.size + p.sugar
}

func onHeap() *cup {
	c := cup{3, 1}
	return &c // somebody still needs it afterwards
}

var keep *cup

func main() {
	fmt.Println("onStack:", testing.AllocsPerRun(1000, func() { onStack() }), "allocations")
	fmt.Println("onHeap: ", testing.AllocsPerRun(1000, func() { keep = onHeap() }), "allocations")
}
```

```text
onStack: 0 allocations
onHeap:  1 allocations
```

An **allocation** is the act of getting a place on the heap. In C, `onHeap` would be a classic mistake: a pointer to a tray that has already been taken away. In Go, it is correct. The compiler sees that the value **escapes**, and puts it into the storeroom from the start.

:::tip[First visit?]
Learn [how to ask the compiler](#ask-the-compiler) and read about [the slice that holds a gigabyte](#a-small-slice-holds-a-large-one). The layout of structs is for when you have millions of them.
:::

## Why this matters

Most programs never have to think about this. Correct and readable comes first. But if a service handles 50,000 requests per second, or an evaluation goes through a billion lines, then it is almost always the allocations that decide, not the calculating. One allocation costs about 20 to 100 nanoseconds, plus the cleaning up. A billion of them: a minute. And a program that keeps too much is killed by the system.

## Objectives

After this page you can:

- say where a value lives and why, and check it with the compiler
- count allocations and avoid the unnecessary ones
- find memory that is held without being needed
- arrange structs so that they take less room
- explain why two goroutines slow each other down although they share nothing

## Prerequisites

- [Pointers](/programming/go/08-pointers/), [Slices](/programming/go/05-slices/)
- [Benchmarks](/programming/go/17-benchmarks-and-fuzzing/)

## Mental model

```boxes
title The memory of a Go program
row Stacks: one per goroutine, begins at 2 KB
seg main | | blue | 3
seg goroutine 1 | | blue | 2
seg goroutine 2 | | blue | 2
row Heap: shared by all
seg live | somebody points to it | green | 5
seg rubbish | nobody points to it, not yet cleaned up | orange | 3
seg free | for new values, not yet given back | gray | 4
row What the system sees (RSS)
seg everything together, plus the program itself | | purple | 12
```

The question about each value is: **who is the last one to need it?** Only this function: stack. Somebody else: heap.

## In depth

### Ask the compiler

`go build -gcflags=-m` prints the decisions:

```bash
mkdir -p ~/code/escape && cd ~/code/escape
cat > main.go <<'END'
package main

import "fmt"

type order struct{ table int }

func returned() *order {
	o := order{4}
	return &o
}

func printed() {
	n := 7
	fmt.Println(n)
}

func unknownSize(n int) int {
	s := make([]int, n)
	return len(s)
}

func huge() int {
	s := make([]int, 100_000)
	return len(s)
}

func inGoroutine() {
	x := 0
	go func() { x++ }()
}

func fine() int {
	s := make([]int, 100)
	p := &s[3]
	*p = 2
	return s[3]
}

func main() {
	returned()
	printed()
	unknownSize(5)
	huge()
	inGoroutine()
	fine()
}
END
go build -gcflags='-m -l' main.go 2>&1 | grep -v '^#'
```

```text
./main.go:8:2: moved to heap: o
./main.go:14:13: ... argument does not escape
./main.go:14:14: 7 escapes to heap
./main.go:18:11: make([]int, n) does not escape
./main.go:23:11: make([]int, 100000) escapes to heap
./main.go:28:2: moved to heap: x
./main.go:29:5: func literal escapes to heap
./main.go:33:11: make([]int, 100) does not escape
```

Read it like this: `moved to heap: o` and `escapes to heap` mean storeroom. `does not escape` means tray. (`-l` switches **inlining** off, so that the output is shorter. Inlining means: the compiler copies the content of a small function to the place where it is called. That saves the call, and often a value can then stay on the tray.)

One line is surprising: `make([]int, n) does not escape`, although nobody knows `n`. It means: nobody needs it afterwards. So there are 32 bytes on the tray, just in case. If `n` turns out to be larger, the slice goes to the heap after all, while the program is running.

The typical reasons:

| Reason | Example |
| --- | --- |
| a pointer goes out | `return &o`, stored in a global variable, in a map, in a channel |
| put into an interface whose method the compiler doesn't know | `fmt.Println(n)`, `any` |
| too large | more than 64 KB for `make`, 128 KB for a variable |
| size not known, and not small | `make([]int, n)`, append beyond the small beginning |
| used by a goroutine or a closure that lives on | `go func() { x++ }()` |

The compiler gets smarter with each version. Since Go 1.25 and 1.26, small slices of unknown size are tried on the stack first (up to 32 bytes), also those that grow by `append`. So: **measure with your version, and don't believe old articles.**

### What is a stack, and what if it isn't enough?

A goroutine starts with 2 KB. If a function needs more, Go makes a stack of double the size, **copies everything**, and corrects all pointers into it. So a recursion a million levels deep works. At 1 GB it's over: `stack overflow`, usually an endless recursion.

```go title="grow/main.go"
package main

import (
	"fmt"
	"unsafe"
)

func deep(n int, p *int) int {
	var room [128]byte
	room[n%128] = 1
	if n == 0 {
		return *p + int(room[0])
	}
	return deep(n-1, p)
}

func main() {
	x := 41
	before := uintptr(unsafe.Pointer(&x)) // the address as a plain number
	sum := deep(1_000_000, &x)
	after := uintptr(unsafe.Pointer(&x))
	fmt.Println(sum)
	fmt.Println("x still lives at the same place:", before == after)
}
```

```text
42
x still lives at the same place: false
```

`x` has moved together with the whole stack, and `p` was corrected each time: the sum is right. (Only a plain number such as `before` is not corrected. That is why nobody should calculate with addresses. `unsafe` comes in [lesson 39](/programming/go/39-cgo-and-unsafe/).)

### Count, then save

`-benchmem` shows allocations per call. The three most frequent savings:

```bash
mkdir -p ~/code/alloc && cd ~/code/alloc
go mod init example.com/alloc
cat > alloc_test.go <<'END'
package alloc

import (
	"fmt"
	"strconv"
	"strings"
	"testing"
)

var sinkS []int
var sink string

func BenchmarkAppendGrow(b *testing.B) {
	for b.Loop() {
		var s []int
		for i := range 1000 {
			s = append(s, i)
		}
		sinkS = s
	}
}

func BenchmarkAppendRoom(b *testing.B) {
	for b.Loop() {
		s := make([]int, 0, 1000)
		for i := range 1000 {
			s = append(s, i)
		}
		sinkS = s
	}
}

func BenchmarkConcat(b *testing.B) {
	for b.Loop() {
		s := ""
		for range 100 {
			s += "latte "
		}
		sink = s
	}
}

func BenchmarkBuilder(b *testing.B) {
	for b.Loop() {
		var sb strings.Builder
		sb.Grow(600)
		for range 100 {
			sb.WriteString("latte ")
		}
		sink = sb.String()
	}
}

func BenchmarkSprintf(b *testing.B) {
	for b.Loop() {
		sink = fmt.Sprintf("table-%d", 12345)
	}
}

func BenchmarkAppendInt(b *testing.B) {
	buf := make([]byte, 0, 64)
	for b.Loop() {
		buf = append(buf[:0], "table-"...)
		buf = strconv.AppendInt(buf, 12345, 10)
	}
}
END
go test -bench . -benchmem -benchtime 200ms | grep Benchmark
```

```text title="Example run"
go: creating new go.mod: module example.com/alloc
BenchmarkAppendGrow-4   	   22090	     10750 ns/op	   25208 B/op	      12 allocs/op
BenchmarkAppendRoom-4   	   66291	      4194 ns/op	    8192 B/op	       1 allocs/op
BenchmarkConcat-4       	   11941	     19964 ns/op	   31728 B/op	      99 allocs/op
BenchmarkBuilder-4      	  615084	       558.0 ns/op	     640 B/op	       1 allocs/op
BenchmarkSprintf-4      	 2158992	        97.79 ns/op	      16 B/op	       1 allocs/op
BenchmarkAppendInt-4    	18691207	        12.70 ns/op	       0 B/op	       0 allocs/op
```

1. **Say how many are coming:** `make([]int, 0, 1000)`, `make(map[string]int, 1000)`. One place instead of ten times moving house.
2. **Don't glue texts together in a loop.** Each `+=` copies everything. `strings.Builder`.
3. **Use the same buffer again:** `buf = buf[:0]` keeps the room and begins anew. The `Append...` functions of `strconv`, `time` and `fmt` write into it. (`strconv.AppendQuote(buf, s)` for a text in quotes, for example.) Attention, the old bytes are still there: `buf[:6]` shows them again. If a password was in it, call `clear(buf)` **before** cutting.

**And when?** Only where a [profile](/programming/go/38-profiling/) shows it. `fmt.Sprintf` in an error message that comes once an hour is perfectly fine.

### A small slice holds a large one

The garbage collector cleans up what nobody points to. A slice points to its array, **the whole one**:

```go title="hostage/main.go"
package main

import (
	"bytes"
	"fmt"
	"runtime"
)

func liveMB() int {
	runtime.GC()
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	return int(m.HeapAlloc >> 20)
}

func file() []byte { return bytes.Repeat([]byte("log line "), 1<<20) } // 9 MB

func main() {
	var heads [][]byte
	for range 20 {
		heads = append(heads, file()[:10])
	}
	fmt.Println("200 bytes kept, over 170 MB used:", liveMB() > 170)

	for i := range heads {
		heads[i] = bytes.Clone(heads[i])
	}
	fmt.Println("after Clone, under 2 MB:", liveMB() < 2)
	runtime.KeepAlive(heads) // otherwise the GC might free heads before we have measured
}
```

```text
200 bytes kept, over 170 MB used: true
after Clone, under 2 MB: true
```

(`ReadMemStats` is fine for experiments. But it stops **all** goroutines for a moment. So never call it for each request. In a service, take the package [`runtime/metrics`](/programming/go/35-scheduler/), which stops nobody.)

200 bytes held 180 MB hostage. The same with strings: a short piece of a long text holds the whole one (`strings.Clone`). Whenever you **keep** a small part of something large for long, copy it.

Three more classics of "too much memory":

- **A map never gets smaller.** If it once had a million entries, it keeps their room after `delete`. If that is a problem: make a new one from time to time.
- **`s = s[1:]` as a queue** with pointers in it: what was cut off at the front is still in the array until it is moved. `s[0] = nil` before it, or `slices.Delete`, which clears.
- **[Goroutines that never end](/programming/go/25-concurrency-faults/)** hold their stack and everything in it.

### The order of the fields

A processor likes to read an 8-byte number from an address that can be divided by 8. So the compiler puts empty bytes in between (**padding**):

The exact rule has two parts. **Each field** begins at an address that can be divided by its own size: `int16` by 2, `int32` by 4, `int64`, pointers and strings by 8, a `bool` anywhere. And the **whole struct** is rounded up to its largest field, so that the next one in a list lies right too. So `struct{ a bool; b int16 }` has 4 bytes, and `struct{ a bool; b int64 }` has 16.

How large are the basic things? A pointer, a map, a channel and a function: 8 bytes each, a single address. A string: 16 (address and length). An interface: 16 (type and address). A slice: 24 (address, length, capacity).

```go title="layout/main.go"
package main

import (
	"fmt"
	"unsafe"
)

type wild struct {
	paid  bool
	cents int64
	hot   bool
	table int32
	vip   bool
}

type tidy struct {
	cents int64
	table int32
	paid  bool
	hot   bool
	vip   bool
}

func main() {
	fmt.Println("wild:", unsafe.Sizeof(wild{}), "bytes, tidy:", unsafe.Sizeof(tidy{}), "bytes")
	var w wild
	fmt.Println("wild:", unsafe.Offsetof(w.paid), unsafe.Offsetof(w.cents), unsafe.Offsetof(w.hot), unsafe.Offsetof(w.table), unsafe.Offsetof(w.vip))
}
```

```text
wild: 32 bytes, tidy: 16 bytes
wild: 0 8 16 20 24
```

```boxes
title The same five fields
row wild: 32 bytes
seg p | paid | green | 2
seg empty | | gray | 6
seg cents | | blue | 8
seg h | hot | green | 2
seg empty | | gray | 2
seg table | | orange | 4
seg v | vip | green | 2
seg empty | | gray | 6
row tidy: 16 bytes
seg cents | | blue | 8
seg table | | orange | 4
seg 3 bools | | green | 3
seg | | gray | 1
seg the other half is saved | | purple | 16
```

**Large fields first.** With a hundred million orders, that is 1.6 GB instead of 3.2. With ten, it doesn't matter: then sort the fields so that people understand them. Staticcheck does not complain about it, but `fieldalignment` (from `golang.org/x/tools`) finds such structs. One exception: an empty field (`struct{}`) belongs to the front. At the end, it gets extra room, so that its address doesn't point behind the value.

There is also a waste that you don't see here: the heap only has fixed sizes (8, 16, 24, 32, 48, 64, 80, 96, 112, 128 ... bytes, 68 **size classes**). A value of 33 bytes gets a place for 48.

**How does a value get its place so quickly?** There are four shops, from near to far:

1. Each P has a small stock of its own for each size (*mcache*). Nobody else reaches in, so no lock is needed. This is nearly always enough.
2. If it's empty, it fetches a new page with places from the common store of this size (*mcentral*). This takes a lock.
3. If that is empty too, the page heap (*mheap*) cuts off new pages.
4. And only if there are none either, Go asks the operating system.

Anything over 32 KB goes straight to number 3. This is the reason why a thousand goroutines can allocate at the same time and hardly disturb each other.

### Neighbours in the cache

Main memory is slow: about 80 nanoseconds for an access. The caches in the processor need 1 to 10. Data get there in pieces of 64 bytes, called a **cache line**. So whoever reads neighbours gets them almost for free. We compare a slice with a **linked list** (`container/list`), a chain of small boxes that lie anywhere, each with a pointer to the next one. `PushBack` hangs one on, `Front` is the first, `Next` the next one, and `Value` the content:

```bash
cd ~/code/alloc
cat > cache_test.go <<'END'
package alloc

import (
	"container/list"
	"sync"
	"sync/atomic"
	"testing"
)

const n = 1 << 20

func BenchmarkSumSlice(b *testing.B) {
	s := make([]int, n)
	for b.Loop() {
		sum := 0
		for _, v := range s {
			sum += v
		}
	}
}

func BenchmarkSumList(b *testing.B) {
	l := list.New()
	for i := range n {
		l.PushBack(i)
	}
	for b.Loop() {
		sum := 0
		for e := l.Front(); e != nil; e = e.Next() {
			sum += e.Value.(int)
		}
	}
}

type neighbours struct{ a, b atomic.Int64 }

type apart struct {
	a atomic.Int64
	_ [56]byte // so that b begins on the next cache line
	b atomic.Int64
}

func both(b *testing.B, x, y *atomic.Int64) {
	for b.Loop() {
		var wg sync.WaitGroup
		for _, c := range []*atomic.Int64{x, y} {
			wg.Go(func() {
				for range 1_000_000 {
					c.Add(1)
				}
			})
		}
		wg.Wait()
	}
}

func BenchmarkNeighbours(b *testing.B) { v := new(neighbours); both(b, &v.a, &v.b) }
func BenchmarkApart(b *testing.B)      { v := new(apart); both(b, &v.a, &v.b) }
END
go test -bench 'Sum|Neigh|Apart' -benchtime 300ms | grep Benchmark
```

```text title="Example run"
BenchmarkSumSlice-4     	     954	    406022 ns/op
BenchmarkSumList-4      	      51	   6071967 ns/op
BenchmarkNeighbours-4   	      10	  31343621 ns/op
BenchmarkApart-4        	      52	   7091949 ns/op
```

- **Slice against linked list:** same number of additions. In the list, the processor must jump to a new place for each element. That's why in Go (and nearly everywhere) the plain slice is the best data structure for a start.
- **`Neighbours` against `Apart`:** two goroutines, each with its **own** counter. But both counters lie on the same cache line, and with each write, one core takes it away from the other. That is **false sharing**. The 56 empty bytes help. You will find such `_ [56]byte` in the source of the Go runtime. In your own code, only after measuring.

### Pointer or value?

Now you know enough for the old question of whether a function should take a `*T` or a `T`:

- **Copying is cheap.** 64 bytes cost less than one jump into the main memory.
- **A pointer often forces the value onto the heap.** So pointers "to save copying" often make it slower.
- So decide **by meaning**: should the function change it, or may it not be copied (locks)? Pointer. Otherwise value, up to about 100 bytes without thinking.
- `[]order` instead of `[]*order`: one block instead of a thousand little boxes, and neighbours in the cache.

## Worked example: 900 million little boxes

Your log evaluation, reduced to the essential. A line looks like this: `harbour 200 1534`. Wanted: the bytes per branch.

**Step 1: the obvious version.** `strings.Split`, `map[string]int`. Clear, and correct. **Step 2: measure.** **Step 3: where do the allocations come from?** `s.Text()` makes a string for each line, `Split` a slice. **Step 4: do without them.** `s.Bytes()` gives a view into the buffer of the scanner, and cutting at the space needs no slice.

```bash
mkdir -p ~/code/logs36 && cd ~/code/logs36
go mod init example.com/logs36
cat > logs.go <<'END'
package logs36

import (
	"bufio"
	"bytes"
	"io"
	"strconv"
	"strings"
)

func Simple(r io.Reader) map[string]int {
	sums := map[string]int{}
	s := bufio.NewScanner(r)
	for s.Scan() {
		parts := strings.Split(s.Text(), " ")
		if len(parts) != 3 {
			continue
		}
		if n, err := strconv.Atoi(parts[2]); err == nil {
			sums[parts[0]] += n
		}
	}
	return sums
}

func Frugal(r io.Reader) map[string]int {
	sums := map[string]*int{}
	s := bufio.NewScanner(r)
	for s.Scan() {
		branch, rest, _ := bytes.Cut(s.Bytes(), []byte(" "))
		_, size, ok := bytes.Cut(rest, []byte(" "))
		if !ok {
			continue
		}
		n, err := strconv.Atoi(string(size)) // stays on the stack: short, and nobody keeps it
		if err != nil {
			continue
		}
		p := sums[string(branch)] // the compiler makes no string for looking up
		if p == nil {
			p = new(int)
			sums[string(branch)] = p // only here a real string is needed
		}
		*p += n
	}
	out := make(map[string]int, len(sums))
	for k, v := range sums {
		out[k] = *v
	}
	return out
}
END
cat > logs_test.go <<'END'
package logs36

import (
	"fmt"
	"maps"
	"strings"
	"testing"
)

var file = func() string {
	var b strings.Builder
	for i := range 100_000 {
		fmt.Fprintf(&b, "%s 200 %d\n", []string{"harbour", "station", "market", "airport"}[i%4], i%5000)
	}
	return b.String()
}()

func TestSame(t *testing.T) {
	if a, b := Simple(strings.NewReader(file)), Frugal(strings.NewReader(file)); !maps.Equal(a, b) || len(a) != 4 {
		t.Error(a, b)
	}
}

func BenchmarkSimple(b *testing.B) {
	for b.Loop() {
		Simple(strings.NewReader(file))
	}
}

func BenchmarkFrugal(b *testing.B) {
	for b.Loop() {
		Frugal(strings.NewReader(file))
	}
}
END
go test && go test -bench . -benchmem | grep Benchmark
```

```text title="Example run"
go: creating new go.mod: module example.com/logs36
PASS
ok  	example.com/logs36	0.048s
BenchmarkSimple-4   	      87	  13962793 ns/op	 6404518 B/op	  200004 allocs/op
BenchmarkFrugal-4   	     195	   6293738 ns/op	    4448 B/op	      12 allocs/op
```

From 200,000 allocations to about a dozen. **Two things about it:**

- The test `TestSame` came first. Optimising without a test is swapping a slow correct program for a fast wrong one.
- `Frugal` is harder to read, and there is a trap: `s.Bytes()` is overwritten with the next `Scan`. Whoever keeps `branch` gets rubbish. That's the price. Pay it only in the innermost loop.

## Demo lab: what does the system see?

Time: 20 minutes. "Go says 5 MB, the container says 400." Who is right?

1. A program that takes 300 MB, lets them go, and compares two views:

   ```bash
   mkdir -p ~/code/rss && cd ~/code/rss
   cat > main.go <<'END'
   package main

   import (
   	"fmt"
   	"os"
   	"runtime"
   	"runtime/debug"
   	"strings"
   )

   func show(when string) {
   	var m runtime.MemStats
   	runtime.ReadMemStats(&m)
   	b, _ := os.ReadFile("/proc/self/status")
   	_, rest, _ := strings.Cut(string(b), "VmRSS:")
   	var kb int
   	fmt.Sscan(rest, &kb)
   	fmt.Printf("%-22s live and rubbish %3d MB, kept for later %3d MB, system says %3d MB\n",
   		when, m.HeapAlloc>>20, (m.HeapIdle-m.HeapReleased)>>20, kb>>10)
   }

   func main() {
   	show("start")
   	data := make([][]byte, 300)
   	for i := range data {
   		data[i] = make([]byte, 1<<20)
   		for j := 0; j < len(data[i]); j += 4096 {
   			data[i][j] = 1 // only now does the system really give the page
   		}
   	}
   	show("300 MB taken")
   	data = nil
   	show("let go")
   	runtime.GC()
   	show("after the GC")
   	debug.FreeOSMemory()
   	show("given back")
   }
   END
   go run main.go
   ```

   ```text title="Example run"
   start                  live and rubbish   0 MB, kept for later   0 MB, system says   2 MB
   300 MB taken           live and rubbish 300 MB, kept for later   0 MB, system says 303 MB
   let go                 live and rubbish 300 MB, kept for later   0 MB, system says 303 MB
   after the GC           live and rubbish   0 MB, kept for later 300 MB, system says 303 MB
   given back             live and rubbish   0 MB, kept for later   0 MB, system says   3 MB
   ```

   (`HeapIdle` is room on the heap without values, `HeapReleased` the part of it that has already gone back to the system. The difference is kept for later.)

2. Letting go doesn't free anything. Only the garbage collector notices it. And after that, Go **keeps** the memory for a while, because it will probably need it again. It gives it back little by little in the background. `FreeOSMemory` forces it. You normally don't need that.

3. So both are right. For alarms, look at the view of the system (RSS, or `container_memory_working_set_bytes`), because that is what kills. To search for a leak, look at the live heap.

## Exercises

**Recall**

1. What decides whether a value lives on the stack or on the heap?
2. What does Go do if a stack is too small?
3. Why does a slice of 10 bytes hold 9 MB?

**Apply**

4. Find with `-gcflags=-m` out whether `x` escapes: `func f(x *int) int { return *x }`, called with `f(&n)`.
5. Write a function that joins a `[]int` to `"1,2,3"`, with one allocation.
6. Arrange this struct better: `struct { a bool; b string; c bool; d time.Time; e int32 }`. How many bytes do you save?

**Troubleshoot**

7. A service keeps "only" the last error message of each request, 10,000 of them, and uses 3 GB. The messages are cut out of the answers. What happens?
8. The memory rises for an hour after each start and then stays constant. A leak?
9. `runtime: goroutine stack exceeds 1000000000-byte limit`. What do you look for?

**Design**

10. A cache with 50 million entries `map[string]*Item`. What makes the garbage collector sweat here, and what would you do differently?
11. When is it worth getting rid of an allocation?
12. Does a function `Read` return a new `[]byte`, or does it fill one that the caller brings along?

<details>
<summary>Solutions</summary>

1. Whether the compiler can prove that nobody needs it after the end of the function, and whether it is small enough.
2. It makes one of double the size, copies and corrects the pointers.
3. It points to the array behind it. The garbage collector only knows whole arrays.
4. `x does not escape`: `f` only reads. So `n` may stay on the stack of the caller.
5. `b := make([]byte, 0, len(s)*4)`, in the loop `strconv.AppendInt(b, int64(v), 10)` and `','`, at the end `string(b)`. These are two, strictly speaking (`b` if it is large, and the string). With one: `var sb strings.Builder`, `sb.Grow(len(s)*21)`, `var tmp [20]byte`, in the loop `sb.Write(strconv.AppendInt(tmp[:0], int64(v), 10))`, at the end `sb.String()`. (In both, the comma comes **before** each number except the first: `if i > 0 { sb.WriteByte(',') }`. Otherwise you have one too many at the end.)
6. `time.Time` has 24 bytes, `string` 16. Before: 8+16+8+24+8 = 64. After, large ones first: 24+16+4+1+1+2 = 48. 16 bytes saved.
7. The short message is a part of the long answer and holds it. `strings.Clone(message)`.
8. Rather not. Caches fill up, pools reach their size. A leak doesn't stop. Compare two heap profiles with some hours in between.
9. An endless recursion. The stack trace shows the function that repeats itself. Popular: a `String()` method that calls `fmt.Sprintf("%v", x)` with itself.
10. 50 million pointers that it follows in each round. Values without pointers in large slices, and a map from a number to an index: maps whose keys and values contain no pointers are not looked through. Or keep the data outside of the program (Redis, a file).
11. If the profile shows it, and if the place is run very often. Never on suspicion.
12. Better to fill: `Read(p []byte) (int, error)`, as with `io.Reader`. Then the caller decides, and can use one buffer for a million calls.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `bash ~/learn/labs/programming/go/36-memory/break.sh`. It makes `~/code/broken36`. Run the tests as it says.

**What Tom reports:** "The mail archive only keeps the subject of each mail, a few letters. With 200 mails, the program needs 200 MB. And building the index is slow."

All tests must be green. You may not change the tests.

<details>
<summary>Solution</summary>

1. `Subject` returns a piece of the mail. The piece holds the whole mail of 1 MB. `strings.Clone(...)` before keeping it.
2. `Index` glues with `+=` in a loop: each round copies everything. `strings.Builder`, with `Grow` if you know the length.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Who decides whether a value goes to the heap?
- The word `new`
+ The compiler, by looking at who still needs it
- The programmer with `&`
! It is called escape analysis.

? With which option of `go build` do you see the decisions? Type it.
= -gcflags=-m
! `moved to heap` and `does not escape`.

? How large is the stack of a new goroutine?
+ 2 KB
- 1 MB
- 64 bytes
! It grows when needed, by copying.

? You keep `file[:10]` of a 9 MB file. How much memory is held?
- 10 bytes
+ 9 MB
- Nothing
! `bytes.Clone` helps.

? 1000 elements are appended. What saves the most allocations?
+ `make([]int, 0, 1000)` before
- `runtime.GC()` after each one
- A pointer to the slice
! One place instead of moving house again and again.

? What are the empty bytes between fields of a struct called? Type the word.
= padding
! Large fields first saves it.

? Two goroutines write to two different counters side by side and slow each other down. What is it called?
- A race
+ False sharing
- A deadlock
! Both counters lie on the same cache line.

? How many bytes does a cache line have on common processors? Type the number.
= 64
! Neighbours come along for free.

? After `data = nil`, the memory of the process stays large. Why?
- It is a leak
+ The garbage collector must run first, and Go keeps the room for a while
- `nil` doesn't work with slices
! It is given back little by little.

? What must exist before you optimise?
+ A test and a measurement
- A new server
- Pointers everywhere
! Otherwise you don't know whether it's right, or whether it's faster.
```

## Common mistakes

- **Pointers everywhere "for speed".** They make it slower more often than faster.
- **Optimising without a profile.** You polish what takes 0.1 percent.
- **`[]*T` as a habit.**
- **Keeping `s.Bytes()` or a `sql.RawBytes`** (a view into the memory of the database driver) beyond the next step.
- **`runtime.GC()` in a loop** against high memory. It only takes time. Look for who holds it.

## In production

- **`GOMEMLIMIT`** and the container limit belong together: next lesson.
- **Two heap profiles, one hour apart,** and compare with `-diff_base`: the best way to a leak.
- **`-benchmem` in the pipeline** with [benchstat](/programming/go/17-benchmarks-and-fuzzing/) for the two or three functions that really count.

## The same idea in other languages

- **[Python](/programming/python/32-memory/):** every value lies on the heap, even the number 5. That is a part of the reason why it is slower.
- **[Rust](/programming/rust/21-smart-pointers/):** you decide: `let x` is on the stack, `Box::new(x)` on the heap. The compiler proves that no pointer outlives its value.
- **Java:** objects on the heap, but the JIT compiler also does escape analysis, while the program is running.

## Oral questions

1. *Stack or heap: what's the difference, and who decides in Go?* Strong answer: tray and storeroom, costs, escape analysis, `-m`. ([Basics](#the-basics-first))
2. *Name reasons why a value escapes.* Strong answer: returned pointer, interface, closure in a goroutine, size, unknown size. ([Ask the compiler](#ask-the-compiler))
3. *How do you lower the allocations of a function?* Strong answer: measure, capacity, builder, reuse the buffer, `Append`, values instead of pointers. ([Count, then save](#count-then-save))
4. *Which memory leaks does a language with a garbage collector have?* Strong answer: sub-slices, maps that never shrink, goroutines, caches without a limit, globals. ([Small slice](#a-small-slice-holds-a-large-one))
5. *Pass by pointer or by value?* Strong answer: meaning first, copying cheap, pointers cause escape, locks, cache. ([Pointer or value](#pointer-or-value))

## Cheat sheet

| Task | How |
| --- | --- |
| Show decisions | `go build -gcflags=-m ./...` |
| Count in a test | `testing.AllocsPerRun(100, f)` |
| Count in a benchmark | `go test -bench . -benchmem` |
| Room in advance | `make([]T, 0, n)`, `make(map[K]V, n)`, `sb.Grow(n)` |
| Use a buffer again | `buf = buf[:0]` |
| Free the large one | `bytes.Clone(b)`, `strings.Clone(s)`, `slices.Clone(s)` |
| Size | `unsafe.Sizeof(x)`, `unsafe.Offsetof(x.f)` |
| Live heap | `runtime.ReadMemStats(&m)`, `m.HeapAlloc` |
| View of the system | `grep VmRSS /proc/PID/status` |

## Primary sources

- [Go FAQ: stack or heap?](https://go.dev/doc/faq#stack_or_heap)
- [The Go blog: Allocating on the Stack](https://go.dev/blog/allocation-optimizations)
- [A Guide to the Go Garbage Collector](https://go.dev/doc/gc-guide), sections on where values live and on escape analysis
- [`runtime/sizeclasses.go`](https://go.dev/src/internal/runtime/gc/sizeclasses.go)

```next
38 seconds. The student gets a cake, a whole one. "And who took away the 900 million little boxes?" asks Lena, who has been listening. A good question.
Somebody sweeps while the shop is open. While guests sit there, while Lena carries trays, while cups are still being put down. And nobody must notice, and no full cup may be taken away. How does that work?
/programming/go/37-garbage-collector/ | The garbage collector
```
