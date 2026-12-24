---
title: Shared memory
description: Data races, the race detector, Mutex, RWMutex, atomic values, Once, and the memory model in plain words.
sidebar:
  label: Shared memory
  order: 22
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
"Milk: 12" stands on the list at the wall. Lena reads 12, takes one, writes 11. In the same second, Tom reads 12, takes one, writes 11.
Two bottles are gone, one is missing on the list. Nobody has made a mistake. Everybody did it exactly right.
In the evening there is no milk, although the list says 3. "It happens only on Saturdays," says Mira. Of course. Only on Saturdays do two people stand in front of the list.
```

```guess
? 1000 goroutines do `milk--` once. `milk` was 1000. What is it afterwards?
- 0
- Always the same wrong number
+ Something between 0 and 999, different each time
! `milk--` looks like one step. In truth, it is three: read, subtract, write. If two do it at the same moment, one of the results is lost. Such a mistake is called a **data race**. It is the most hated mistake in the world of programs, because it disappears when you look for it.
```

## The basics first

See it with your own eyes:

```go title="milk/main.go"
package main

import (
	"fmt"
	"sync"
)

func main() {
	milk := 0
	var wg sync.WaitGroup
	for range 10 {
		wg.Go(func() {
			for range 1_000_000 {
				milk++
			}
		})
	}
	wg.Wait()
	fmt.Println(milk, "of 10000000")
}
```

```text title="Example run"
5474080 of 10000000
```

Millions are missing. (Run it a few times: the number changes, and by luck it can even be right. That is what makes it so mean.) No error, no warning, only a wrong number. The cure is a **lock**. In Go, it is called `sync.Mutex` (from "mutual exclusion"):

```go title="milk2/main.go"
package main

import (
	"fmt"
	"sync"
)

func main() {
	var mu sync.Mutex
	milk := 0
	var wg sync.WaitGroup
	for range 10 {
		wg.Go(func() {
			for range 1_000_000 {
				mu.Lock()
				milk++
				mu.Unlock()
			}
		})
	}
	wg.Wait()
	fmt.Println(milk, "of 10000000")
}
```

```text
10000000 of 10000000
```

It is the key to the bathroom. `Lock` takes it, and if it is not there, you wait. `Unlock` hangs it back. Between the two, you are alone. (The code between them is called the **critical section**.) There is also `TryLock`, which returns `false` instead of waiting. It fits only for work that you may skip because somebody else is just doing it. In a loop, it would be a bad `Lock`.

Is it fair? Not quite. Somebody who is just passing by may take the key before the one who is being woken up. That's faster for all. But whoever has waited for more than a millisecond then gets it handed over directly. So nobody waits for ever.

```scene
title One key for the list
l person 0,0 "Lena" "wants to write"
t person 0,1.2 "Tom" "wants to write"
k key 50,0.6 "mu" "one key"
m list 100,0.6 "milk" "12"
step Lena takes the key. | l>k "Lock" blue | hi l
step Tom wants it too. It is gone, so he waits. | t>k "Lock ..." red | hi t
step Lena reads 12 and writes 11, alone. Then she hangs the key back. | l>m "11" green; l>k "Unlock" blue | hi m
step Now Tom gets it. He reads 11 and writes 10. | t>m "10" green | hi m
```

:::tip[First visit?]
Remember three things: a value that several goroutines **write** needs a lock. A lock and its data belong together in one struct. And run your tests with `-race`. The rest are finer tools.
:::

## Why this matters

Between 1985 and 1987, the radiation machine Therac-25 gave several patients far too much radiation. People died. One of the causes was a data race: if the operator typed quickly enough, two tasks disturbed each other. In all tests, nobody had typed so fast.

A race is not found by looking hard, and not by testing for long. It needs a tool, and habits. Both are on this page.

## Objectives

After this page you can:

- explain what a data race is, and find it with `-race`
- protect data with `Mutex` and `RWMutex`
- build types that are safe for many goroutines
- use atomic values and `sync.Once`
- say in plain words what the memory model promises
- avoid deadlocks with locks

## Prerequisites

- [Goroutines](/programming/go/20-goroutines/)
- [Channels](/programming/go/21-channels/)
- [Structs and methods](/programming/go/09-structs-and-methods/): pointer receivers

## Mental model

A **data race** needs three things at once:

```cards
person | Two goroutines | touch the same variable at the same time
tool | At least one writes | Only reading is always safe
lock | No order between them | no lock, no channel, no waiting
```

Take one of the three away, and it is no race any more. So you have three ways out: do not share, do not change, or protect.

## In depth

### The race detector

It needs a C compiler. If you see `-race requires cgo`, install one: `sudo apt install gcc`.

```bash
cd ~/code && go run -race milk/main.go 2>&1 | head -16
```

```text title="Example run"
==================
WARNING: DATA RACE
Read at 0x00c00009c028 by goroutine 9:
  main.main.func1()
      /home/mira/code/milk/main.go:14 +0x37

Previous write at 0x00c00009c028 by goroutine 8:
  main.main.func1()
      /home/mira/code/milk/main.go:14 +0x49

Goroutine 9 (running) created at:
  sync.(*WaitGroup).Go()
      /usr/local/go1.27.5/src/sync/waitgroup.go:238 +0x72

Goroutine 8 (running) created at:
  sync.(*WaitGroup).Go()
```

`-race` builds a watched program. It notes for each access who, where and when. The report tells you:

- **`Read at ... by goroutine`** and the line: one side.
- **`Previous write at ... by goroutine`** and the line: the other side.
- **`Goroutine ... created at`**: where they were started.
- The watched program ends with exit code 66. `go run` and `go test` then end with 1. Neither is 0, so a pipeline notices it.

It never invents anything: **what it reports is a real mistake.** But it sees only what really happens during this run. So use it with your tests, always: `go test -race ./...`. The program gets 2 to 20 times slower and needs 5 to 10 times more memory. That's fine for tests, and too much for production.

### The lock belongs to the data

A lock that lies around somewhere is soon forgotten. Put both into one struct, and let nobody touch the data without it:

```go title="stock/main.go"
package main

import (
	"fmt"
	"maps"
	"sync"
)

// Stock is safe for use by many goroutines.
type Stock struct {
	mu    sync.Mutex // protects items
	items map[string]int
}

func (s *Stock) Put(name string, n int) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.items == nil {
		s.items = map[string]int{}
	}
	s.items[name] += n
}

// Take removes n pieces, or nothing at all.
func (s *Stock) Take(name string, n int) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.items[name] < n {
		return false
	}
	s.items[name] -= n
	return true
}

func (s *Stock) Snapshot() map[string]int {
	s.mu.Lock()
	defer s.mu.Unlock()
	return maps.Clone(s.items)
}

func main() {
	var s Stock
	s.Put("cake", 100)

	var wg sync.WaitGroup
	sold := make([]int, 50)
	for i := range sold {
		wg.Go(func() {
			for range 10 {
				if s.Take("cake", 1) {
					sold[i]++
				}
			}
		})
	}
	wg.Wait()

	total := 0
	for _, n := range sold {
		total += n
	}
	fmt.Println("sold", total, "left", s.Snapshot())
}
```

```text
sold 100 left map[cake:0]
```

500 guests want cake, 100 pieces exist, exactly 100 are sold. Four habits are in this code:

1. **`mu` stands directly above what it protects**, with a comment.
2. **`defer s.mu.Unlock()` directly after `Lock`.** So the key is hung back even after a `return` in the middle or a panic.
3. **Checking and taking happen under one lock.** Two safe methods, `Has` and `Remove`, would not be enough: between them, another one could take the last piece. This is a **race condition**, even without a data race, and no tool finds it.
4. **`Snapshot` returns a copy.** If you gave out the map itself, everybody could read it without the lock.

### Never copy a lock

A struct with a `Mutex` must not be copied. The copy would have its own key. So: pointer receivers, and pass it on as a pointer. `go vet` reports it: `passes lock by value`.

### Hold it briefly

While you hold the lock, all others wait. So no network, no disk, no slow calculation inside:

```go norun
// wrong: all wait for the slowest server
s.mu.Lock()
price := askSupplier(name)
s.prices[name] = price
s.mu.Unlock()

// right: first the slow part, then quickly under the lock
price := askSupplier(name)
s.mu.Lock()
s.prices[name] = price
s.mu.Unlock()
```

### Many readers, few writers: `RWMutex`

`sync.RWMutex` has two keys: any number of readers at the same time (`RLock`), or exactly one writer (`Lock`). It sounds as if it were always better. But it does more bookkeeping. Let us measure. (`b.RunParallel` runs the loop in several goroutines at once, and `pb.Next()` hands out the rounds to them until all are used up.)

```bash
mkdir -p ~/code/locks && cd ~/code/locks
go mod init example.com/locks
cat > locks_test.go <<'END'
package locks

import (
	"sync"
	"sync/atomic"
	"testing"
)

func BenchmarkCounter(b *testing.B) {
	b.Run("mutex", func(b *testing.B) {
		var mu sync.Mutex
		n := 0
		b.RunParallel(func(pb *testing.PB) {
			for pb.Next() {
				mu.Lock()
				n++
				mu.Unlock()
			}
		})
	})
	b.Run("atomic", func(b *testing.B) {
		var n atomic.Int64
		b.RunParallel(func(pb *testing.PB) {
			for pb.Next() {
				n.Add(1)
			}
		})
	})
	b.Run("channel", func(b *testing.B) {
		ch := make(chan int, 100)
		done := make(chan int)
		go func() {
			n := 0
			for v := range ch {
				n += v
			}
			done <- n
		}()
		b.RunParallel(func(pb *testing.PB) {
			for pb.Next() {
				ch <- 1
			}
		})
		close(ch)
		<-done
	})
}

func BenchmarkRead(b *testing.B) {
	m := map[int]int{1: 1}
	b.Run("mutex", func(b *testing.B) {
		var mu sync.Mutex
		b.RunParallel(func(pb *testing.PB) {
			for pb.Next() {
				mu.Lock()
				_ = m[1]
				mu.Unlock()
			}
		})
	})
	b.Run("rwmutex", func(b *testing.B) {
		var mu sync.RWMutex
		b.RunParallel(func(pb *testing.PB) {
			for pb.Next() {
				mu.RLock()
				_ = m[1]
				mu.RUnlock()
			}
		})
	})
}
END
go test -bench=. | grep ns/op
```

```text title="Example run"
go: creating new go.mod: module example.com/locks
BenchmarkCounter/mutex-4         	32690575	        53.75 ns/op
BenchmarkCounter/atomic-4        	48225651	        26.33 ns/op
BenchmarkCounter/channel-4       	17299164	        78.36 ns/op
BenchmarkRead/mutex-4            	24294354	        60.13 ns/op
BenchmarkRead/rwmutex-4          	16705219	        79.15 ns/op
```

(`b.RunParallel` runs the loop in several goroutines at the same time.) For tiny work inside the lock, all of them are fast, and `RWMutex` is no real gain over the plain lock, here it is even slower. It pays off when reading takes **long** and writing is rare. Begin with `Mutex`. The channel is the slowest one here: it is a tool for handing over, not for counting.

Why is it no gain here? Each reader must also write: it enters itself in a counter, "one more reader". All cores fight for this one counter. The more cores, the worse. (On your computer, `rwmutex` may be a little ahead. The two are close together.) `RWMutex` is worth it if the reading takes long.

**The trap: never take the reading key twice.** As soon as a writer waits, no **new** readers are let in, otherwise the writer would never get its turn. Now imagine this:

```scene
title One goroutine, two reading keys, everything stands still
a person 0,0 "reader"
b person 0,1.3 "writer"
m key 100,0.65 "RWMutex"
step The reader takes the first reading key. | a>m "RLock" green | hi a,m
step A writer comes. It must wait until all readers are gone. | b>m "Lock: waiting" amber | hi b
step The reader calls a method that also takes a reading key. New readers must wait behind the writer. | a>m "RLock: waiting" red | hi a
step The reader waits for the writer, the writer for the reader. For ever. | | hi a,b
```

It works in every test and hangs once a week in production, whenever a writer comes in between. It happens where one method calls another: `Total()` takes `RLock` and calls `Count()`, which takes `RLock` as well. The cure: methods that need the lock but don't take it, with a name that says so, `countLocked()`. The public ones take the key once and only call these.

### Atomic values

For a single number or a single pointer, there is something lighter than a lock. The processor can do "read, add, write" as **one** step:

```go title="atomics/main.go"
package main

import (
	"fmt"
	"sync"
	"sync/atomic"
)

type Config struct {
	Open bool
	Tax  int
}

func main() {
	var requests atomic.Int64
	var wg sync.WaitGroup
	for range 100 {
		wg.Go(func() {
			for range 10_000 {
				requests.Add(1)
			}
		})
	}
	wg.Wait()
	fmt.Println(requests.Load())

	var config atomic.Pointer[Config]
	config.Store(&Config{Open: true, Tax: 13})
	c := config.Load()
	config.Store(&Config{Open: false, Tax: 15})
	fmt.Println(*c, *config.Load())

	var started atomic.Bool
	fmt.Println(started.CompareAndSwap(false, true), started.CompareAndSwap(false, true))
}
```

```text
1000000
{true 13} {false 15}
true false
```

- **`Add`, `Load`, `Store`**: change, read, set. `Add` returns the new value. And **`Swap(x)`** sets a new value and returns the **old** one, in one step: "give me the number of guests since the last time, and begin again at 0".
- **`atomic.Pointer[Config]`** is a treasure for services: the whole configuration is exchanged at once. Who has loaded the old one works on with it in peace. **Never change** a loaded one, always make a new one. (In older code, you see `atomic.Value`. It takes any type, but always the **same** one: storing two different kinds of errors in it is a panic.)

  Two rules for this. Call `Load` **once** per request and hand the pointer on, or one request mixes two configurations. And things that were **built** from it, an open port, a pool of connections, an HTTP client, don't change by themselves. Build them anew, or say in the log "this needs a restart".
- **`CompareAndSwap(old, new)`**: "if it is still `old`, make it `new`, and tell me if it worked". Here, only the first one gets `true`. All clever lock-free programs are built from this. (Clever, and hard: under load, the failed attempts repeat and burn computing time, and only a single value changes at once. Take a lock unless a measurement forces you.)

Two atomic values that belong together are **not** protected together. As soon as there are two of them, take a lock.

**In older code**, you see functions on a normal number: `atomic.AddInt64(&n, 1)`, `atomic.LoadInt64(&n)`. They do the same, with a trap: **every** access must use them, reading too. A single plain `fmt.Println(n)` somewhere is a data race again. With the type `atomic.Int64`, you can't forget it. (And on small 32-bit processors, the old functions can crash with `unaligned 64-bit atomic operation`. The type never does.)

**Don't copy them**, just like a lock. `snapshot := counters` copies a struct with atomics past the protection, and `go vet` complains: `assignment copies lock value ... contains sync/atomic.noCopy`. If you want a picture to hand out, write a second struct with normal `int64` fields and fill it with `Load`.

### Only once: `sync.Once`

```go title="once/main.go"
package main

import (
	"fmt"
	"sync"
)

var menu = sync.OnceValue(func() []string {
	fmt.Println("loading the menu ...")
	return []string{"latte", "tea"}
})

func main() {
	var wg sync.WaitGroup
	for range 5 {
		wg.Go(func() { _ = menu() })
	}
	wg.Wait()
	fmt.Println(len(menu()))
}
```

```text
loading the menu ...
2
```

The basic form is the type `sync.Once` with one method: `once.Do(f)` calls `f` at the first time. Whoever comes in the meantime waits until `f` is ready. Every later call does nothing.

`sync.OnceValue` makes a function that does its work only at the first call. All others wait for it and get the same result. It is good for expensive things that not every run needs. With an error: `sync.OnceValues`. But an error is remembered too, so it is not good for things that should be tried again. (In older code, you see `var once sync.Once` and `once.Do(f)`. The "once" belongs to this variable: a second call does nothing, even with **another** function.)

### `sync.Cond`: wake up, something has changed

A tray with room for 3 cups. Lena puts cups on it, Tom takes them away. If the tray is empty, Tom waits. If it is full, Lena waits. With a [channel](/programming/go/21-channels/) with 3 places, this is one line, and that's the right way. But sometimes the state is more complicated: "wait until **two** cups are there, and one of them is a latte". For this, there is `sync.Cond`, a bell that hangs at a lock:

```go title="cond/main.go"
package main

import (
	"fmt"
	"sync"
)

// Tray holds up to 3 cups.
type Tray struct {
	mu      sync.Mutex
	changed *sync.Cond
	cups    []string
	closed  bool
}

func NewTray() *Tray {
	t := &Tray{}
	t.changed = sync.NewCond(&t.mu) // the bell belongs to this lock
	return t
}

func (t *Tray) Put(cup string) {
	t.mu.Lock()
	defer t.mu.Unlock()
	for len(t.cups) == 3 { // for, not if!
		t.changed.Wait()
	}
	t.cups = append(t.cups, cup)
	t.changed.Broadcast()
}

// TakeTwo waits until there are two. ok is false if the shop has closed.
func (t *Tray) TakeTwo() (two []string, ok bool) {
	t.mu.Lock()
	defer t.mu.Unlock()
	for len(t.cups) < 2 && !t.closed {
		t.changed.Wait()
	}
	if len(t.cups) < 2 {
		return nil, false
	}
	two = append(two, t.cups[:2]...)
	t.cups = t.cups[2:]
	t.changed.Broadcast()
	return two, true
}

func (t *Tray) Close() {
	t.mu.Lock()
	defer t.mu.Unlock()
	t.closed = true
	t.changed.Broadcast()
}

func main() {
	t := NewTray()
	var wg sync.WaitGroup
	wg.Go(func() {
		for {
			two, ok := t.TakeTwo()
			if !ok {
				fmt.Println("closed")
				return
			}
			fmt.Println("Tom carries", two)
		}
	})
	for _, cup := range []string{"latte", "tea", "cocoa", "espresso", "mocha", "chai"} {
		t.Put(cup)
	}
	t.Close()
	wg.Wait()
}
```

```text
Tom carries [latte tea]
Tom carries [cocoa espresso]
Tom carries [mocha chai]
closed
```

- **`Wait`** gives the lock back, sleeps, and takes the lock again before it returns. All in one, so no bell can be missed.
- **Always in a `for` with the condition.** When you wake up, somebody else may have been faster. So look again.
- **`Signal`** wakes one, **`Broadcast`** wakes all. If you are not sure, take `Broadcast`.

It has weaknesses: it can't be used in a `select`, and knows no time limit and no context. So first try a channel.

### `sync.Map` and `sync.Pool`

- **`sync.Map`**: a map with a built-in lock. It has no types and is made for special cases: keys that are written once and read often. Otherwise, take a normal map with a `Mutex`. Its second special case: several goroutines that each look after their **own** keys. `Store(k, v)` writes, `Load(k)` gives value and `ok`, and there is no length. Its most useful method is `actual, loaded := m.LoadOrStore(key, value)`: look and enter in one step. If `loaded` is true, somebody was faster, and `actual` is theirs. If you have opened a connection for it, close yours.
- **`sync.Pool`**: a box with used buffers, so that not each request makes new ones. It takes work from the [garbage collector](/programming/go/37-garbage-collector/). The content can disappear at any time. Use it only if a profile shows that you need it.

### The memory model in plain words

```guess
? One goroutine writes `data = 42` and then `ready = true`. Another one waits until `ready` is true and then prints `data`. Without a lock. What can it print?
- 42, for certain
+ 42, or 0, or it waits forever
! The compiler and the processor may change the order, as long as **one** goroutine doesn't notice it. The other one may see `ready` before `data`. Or the compiler sees that nobody in this loop changes `ready`, and reads it only once.
```

Each core has its own notebook, called a cache. What one writes into it is not seen at once by the others. The **memory model** says when it is certain that one goroutine sees what another one has written. The word for it is **happens before**.

**What Go promises:** if your program has no data race, then it behaves **as if all goroutines took turns**, one step at a time. Within one goroutine, the order stays as written. How they are mixed, nobody promises. So you check a program in two steps. First: which event orders the accesses to each shared variable? Then: is the result right for **every** mixture?

A race can do worse things than show an old value. A slice consists of three numbers, an interface of two, and they aren't written in one step. Whoever reads in between gets the new length with the old shelf, or the type of one value with the data of another. So there is **no harmless race**.

And don't trust "it has always worked". Processors differ: on Intel and AMD, the others see your changes in the right order, on ARM not necessarily. Many a program ran for years and broke on the day it moved to ARM. The mistake was there from the beginning.

You only need this list. Two rules come first. In **one** goroutine, the earlier line happens before the later one. And it works like a **chain**: if A comes before B, and B before C, then A comes before C.

| This | happens before this |
| --- | --- |
| the `go` statement | the beginning of the new goroutine |
| `mu.Unlock()` | the next `mu.Lock()` |
| sending on a channel | the end of the receiving |
| `close(ch)` | the receive that sees the closing |
| receiving from a channel with `C` places | the end of the sending that comes `C` later. So a channel with one place works as a lock |
| the end of a task in `wg.Go` | the return of `wg.Wait()` |
| an atomic `Store` | the `Load` that sees its value |

Now you can prove that the example is right if `ready` is an `atomic.Bool`: `data = 42` comes before the `Store` (same goroutine). The `Store` comes before the `Load` that sees `true` (table). The `Load` comes before the printing (same goroutine). A chain, so 42 it is.

(All atomic operations of a program also have one common order that everyone agrees on. So if two goroutines each do "store mine, then load yours", at least one of them sees the other. With normal variables, both can miss each other.)

Everything else has no order. The Go authors write in this document: *"If you must read the rest of this document to understand the behavior of your program, you are being too clever. Don't be clever."*

### Deadlock with two locks

Lena takes the key to the storage and then wants the one to the till. Tom has the one to the till and wants the one to the storage. Both wait forever:

```go title="twolocks/main.go"
package main

import (
	"fmt"
	"sync"
	"time"
)

type account struct {
	mu    sync.Mutex
	cents int
}

func transfer(from, to *account, cents int) {
	from.mu.Lock()
	defer from.mu.Unlock()
	time.Sleep(10 * time.Millisecond) // makes the bad moment certain
	to.mu.Lock()
	defer to.mu.Unlock()
	from.cents -= cents
	to.cents += cents
}

func main() {
	a, b := &account{cents: 100}, &account{cents: 100}
	var wg sync.WaitGroup
	wg.Go(func() { transfer(a, b, 10) })
	wg.Go(func() { transfer(b, a, 20) })
	wg.Wait()
	fmt.Println(a.cents, b.cents)
}
```

```bash
cd ~/code && go run twolocks/main.go 2>&1 | grep -E "^fatal|^goroutine|twolocks"
```

```text title="Example run"
fatal error: all goroutines are asleep - deadlock!
goroutine 1 [sync.WaitGroup.Wait]:
	/home/mira/code/twolocks/main.go:29 +0x13d
goroutine 7 [sync.Mutex.Lock]:
	/home/mira/code/twolocks/main.go:18 +0x9c
	/home/mira/code/twolocks/main.go:27 +0x25
goroutine 8 [sync.Mutex.Lock]:
	/home/mira/code/twolocks/main.go:18 +0x9c
	/home/mira/code/twolocks/main.go:28 +0x25
```

The cure is a fixed **order**: everybody always takes the lock with the smaller number first. For example, each account has an `id`, and `transfer` locks the one with the smaller `id` first. Or, simpler: one lock for all accounts. This is fast enough more often than you think. (With `TryLock` and "then I'll give mine back and try again", you only get a new problem: both give back, both try again, in step, for ever. This is a [livelock](/programming/go/25-concurrency-faults/).)

A second trap: a `Mutex` in Go doesn't know who holds it. If a method with the lock calls another method that also locks, it waits for itself. Write a private method without the lock, `takeLocked`, and call this one from both.

## Worked example: make the cache safe

The [cache from lesson 12](/programming/go/12-generics/#worked-example-a-cache-that-forgets) breaks as soon as two requests come at once: `fatal error: concurrent map writes`. **Step 1: what is shared?** The map `m`. **Step 2: put a lock around it?** But `load` asks the supplier and takes a second. With the lock held, everybody would wait. **Step 3:** without the lock, a hundred requests for the same price would ask the supplier a hundred times. We want: each key is loaded only once, and only those who want this key wait.

```go title="safecache/main.go"
package main

import (
	"fmt"
	"sync"
	"sync/atomic"
	"time"
)

type entry[V any] struct {
	once  sync.Once
	value V
	err   error
}

type Cache[K comparable, V any] struct {
	load func(K) (V, error)

	mu sync.Mutex // protects m, but not the loading
	m  map[K]*entry[V]
}

func New[K comparable, V any](load func(K) (V, error)) *Cache[K, V] {
	return &Cache[K, V]{load: load, m: map[K]*entry[V]{}}
}

func (c *Cache[K, V]) Get(key K) (V, error) {
	c.mu.Lock()
	e, ok := c.m[key]
	if !ok {
		e = &entry[V]{}
		c.m[key] = e
	}
	c.mu.Unlock()

	e.once.Do(func() { e.value, e.err = c.load(key) })
	return e.value, e.err
}

func main() {
	var calls atomic.Int64
	prices := New(func(item string) (int, error) {
		calls.Add(1)
		time.Sleep(100 * time.Millisecond)
		return len(item) * 100, nil
	})

	start := time.Now()
	var wg sync.WaitGroup
	for range 200 {
		wg.Go(func() { prices.Get("beans") })
		wg.Go(func() { prices.Get("milk") })
	}
	wg.Wait()
	fmt.Println(calls.Load(), "calls in", time.Since(start).Round(50*time.Millisecond))
}
```

```text
2 calls in 100ms
```

400 requests, 2 calls, and both at the same time. The big lock is held only for the look into the map. Each entry has its own `Once`: whoever comes second waits there until the first one has finished loading. The package `singleflight` from the module `golang.org/x/sync` offers the first half ready made: requests at the same time share one call. It does not **keep** the result, so you still need the map.

**Step 4: what is missing?** Errors are remembered forever, and nothing ever expires. And if `load` panics and somebody recovers, the `Once` counts as done: later calls get the value 0 without an error. (`sync.OnceValues` is safer here, it repeats the panic.) For the real one, combine it with the time from lesson 12.

## Demo lab: hunt the race

Time: 25 minutes.

1. A small service with a counter of guests:

   ```bash
   mkdir -p ~/code/hunt && cd ~/code/hunt
   go mod init example.com/hunt
   cat > door.go <<'END'
   // Package hunt counts guests at several doors.
   package hunt

   import "sync"

   type Door struct {
   	mu     sync.Mutex
   	inside map[string]bool
   	total  int
   }

   func New() *Door { return &Door{inside: map[string]bool{}} }

   func (d *Door) Enter(name string) {
   	d.mu.Lock()
   	d.inside[name] = true
   	d.mu.Unlock()
   	d.total++
   }

   func (d *Door) Leave(name string) {
   	d.mu.Lock()
   	defer d.mu.Unlock()
   	delete(d.inside, name)
   }

   func (d *Door) Inside() map[string]bool {
   	d.mu.Lock()
   	defer d.mu.Unlock()
   	return d.inside
   }

   func (d *Door) Total() int { return d.total }
   END
   cat > door_test.go <<'END'
   package hunt

   import (
   	"fmt"
   	"sync"
   	"testing"
   )

   func TestDoor(t *testing.T) {
   	d := New()
   	var wg sync.WaitGroup
   	for i := range 50 {
   		wg.Go(func() {
   			name := fmt.Sprint("guest ", i)
   			d.Enter(name)
   			_ = len(d.Inside())
   			d.Leave(name)
   		})
   	}
   	wg.Wait()
   	if got := d.Total(); got != 50 {
   		t.Errorf("Total = %d, want 50", got)
   	}
   }
   END
   go test
   go test -race -count=20 2>&1 | grep -c 'WARNING: DATA RACE'
   ```

   ```text title="Example run"
   go: creating new go.mod: module example.com/hunt
   PASS
   ok  	example.com/hunt	0.002s
   4
   ```

   Without `-race`, it is green. With it, you see the truth. `-count=20` runs the test 20 times. The number differs from run to run, and a single run can even show 0: the detector only sees what really happened.

2. Find the places with `go test -race -count=20 2>&1 | grep -A3 'Read\|Write\|write'`. There are two different mistakes. Repair both.

3. Check: `go test -race -count=20` must stay silent.

<details>
<summary>The two repairs</summary>

- `d.total++` stands after `Unlock`, and `Total` reads without the lock. Both must be inside.
- `Inside` returns the map itself. The caller reads it without the lock while others write. Return `maps.Clone(d.inside)`.

</details>

## Exercises

**Recall**

1. What three things make a data race?
2. What does `go test -race` find, and what not?
3. Name three events that make an order between two goroutines.

**Apply**

4. Write a type `Counter` with `Add(name string)` and `Top() string`, safe for many goroutines.
5. Write `SetLevel` and `Level` for a log level with an atomic value.
6. Write the bank transfer with a fixed order of locks.

**Troubleshoot**

7. `fatal error: concurrent map read and map write`. Can you catch it with `recover`? What do you do?
8. `sync: unlock of unlocked mutex`. How can this happen?
9. A service gets slower with more cores. The profile shows much time in `sync.(*Mutex).Lock`. What are the ways out?

**Design**

10. A map with settings is read 100,000 times per second and changed once a day. Which tool?
11. Would you make the type `Stock` safe for goroutines, if only one goroutine uses it?
12. Two methods, both with a lock: `if s.Has("cake") { s.Take("cake") }`. What do you say?

<details>
<summary>Solutions</summary>

1. Two goroutines at the same time on the same variable, at least one writes, no order between them.
2. Races that really happen in this run. It does not find races in code that did not run, and no logical ones ("check and then act").
3. Unlock and Lock, send and receive, the end of the goroutine and `wg.Wait()`.
4. A struct with `mu` and `map[string]int`. In `Top`, go through the map under the lock and remember the best one.
5. `var level atomic.Int32`, `level.Store(int32(l))`, `level.Load()`.
6. `first, second := from, to`, `if first.id > second.id { first, second = second, first }`, then lock `first`, then `second`. Attention if both are the same account: then lock only once.
7. No, it is a `fatal error` and not a panic. Protect the map with a lock. (The trace shows only the goroutine that **noticed** it, perhaps a harmless reader. `-race` shows both.)
8. `Unlock` was called twice, or on a copy of the struct, or in a way that did not lock before.
9. Hold it for a shorter time, split it (*sharding*: for example 64 pairs of a lock and a map. The key decides, by a hash, which pair it belongs to. Counting all then goes from pair to pair, and is no picture of one moment. Take a fixed number, a few times as many as you have cores, and measure. If everybody wants the **same** key, it gains nothing: this key lies in one drawer), atomic values, collect in each goroutine and join at the end, or `RWMutex` for long reading.
10. `atomic.Pointer` to a map that is never changed. For a change: clone, change, store.
11. No. Write into the comment: "not safe for use by several goroutines". The caller can add a lock if it is needed. The maps of Go do the same.
12. Between the two calls, somebody else can take the last piece. `Take` must check and take in one go, and say if it worked.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/22-shared-memory/break.sh`. It makes `~/code/broken22`.

**What Tom reports:** "Two tills sell the same 1000 tickets. At the end, it says that we have sold more tickets than we had. Sometimes it also just stops with `concurrent map writes`."

It often looks right. Build it and run it many times: `go build -o b . && for i in $(seq 30); do ./b 2>&1 | head -1; done | sort | uniq -c`.

It should print `sold 1000, left 0`, each time, also with `-race`.

<details>
<summary>Solution</summary>

1. `Sell` and `Left` have a value receiver, `(o Office)`. So each call locks a **copy** of the lock. `go vet` says it for both: `Sell passes lock by value`. Use `*Office` in both.
2. `Left` is checked in `main`, and only then `Sell` is called. In between, the other till sells the last one. Put the check into `Sell`, under the lock, and return a `bool`.
3. `sold++` in `main` is done by both goroutines. Use `atomic.Int64`, or count in each goroutine and add up after `wg.Wait()`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many steps is `n++` for the processor, seen simply?
- One
+ Three: read, add, write
- It depends on the number
! Between them, another goroutine can come in.

? Which option of `go test` finds data races? Type it.
= -race
! Use it in every pipeline.

? The race detector reports nothing. What does it mean?
- There is no race in the program
+ In this run, none was seen
- The program is fast
! It sees only what really runs.

? Where does the lock belong?
+ In the same struct as the data it protects
- In a global variable
- In each function that needs it
! With a comment that says what it protects.

? Why `defer mu.Unlock()` directly after `mu.Lock()`?
- It is faster
+ The key is returned on every way out, even after a panic
- The compiler wants it
! A forgotten `Unlock` stops everybody.

? Ten goroutines only **read** a map. Is it safe?
+ Yes
- No
! A race needs somebody who writes.

? What is best for a single counter?
- A channel
+ `atomic.Int64`
- `sync.Map`
! One step for the processor.

? Two methods are both safe. Is `if s.Has(x) { s.Take(x) }` safe too?
- Yes
+ No
! Between the two calls, somebody else can come in.

? How do you avoid a deadlock with two locks?
+ Always take them in the same order
- Take them with a pause in between
- Use `RWMutex`
! Then no circle of waiting can appear.

? What does `sync.OnceValue(f)` give you?
- The value of `f`, calculated at once
+ A function that runs `f` only at the first call
- A lock
! All others wait and get the same result.
```

## What may be shared?

Before you give one value to several goroutines, look into its comment with `go doc`. These are the usual ones:

| May be used by several at once | Needs a lock, or one for each goroutine |
| --- | --- |
| `*http.Client`, `*sql.DB` | `bytes.Buffer`, `strings.Builder` |
| `*log.Logger`, `*slog.Logger` | a `map`, as soon as one writes |
| `*regexp.Regexp`, `*template.Template` | `*bufio.Writer`, `*json.Encoder` |
| `rand.IntN(6)` from `math/rand/v2` | a generator of your own from `rand.New(...)` |
| channels, all of `sync` and `atomic` | a slice, as soon as one writes to the same place or appends |

If the comment says nothing, the answer is **no**, as soon as one of them changes something.

## Common mistakes

- **"It's only one number"**, without protection.
- **Reading without a lock**, because "only the writing is dangerous". Both sides need it.
- **Giving out the protected map or slice**, in place of a copy.
- **Network calls under the lock.**
- **Copying a struct with a lock.**
- **A `time.Sleep` that makes the race disappear.** It is still there, only rarer.

## In production

- **Run the race detector in your pipeline**, and once in a while on one copy of the service with test traffic. On Linux, it needs a C compiler and `CGO_ENABLED=1`. So test in an image with `gcc`, and build the release separately with `CGO_ENABLED=0`.
- **Waiting for locks can be measured:** the mutex profile of [pprof](/programming/go/38-profiling/) shows where.
- **`GOMAXPROCS=1` hides races.** A small test container finds less than your laptop. In production, with 32 cores, they come out.

## The same idea in other languages

- **[Python](/programming/python/28-threads/):** `threading.Lock` with `with lock:`. The GIL makes single steps safe, but not `x += 1`. And versions without the GIL exist now.
- **[Rust](/programming/rust/29-shared-state/):** `Mutex<T>` **contains** the data. Without the lock, there is no way to get to it, and the compiler finds data races before the start.
- **Databases:** a transaction is the same idea for tables. `SELECT ... FOR UPDATE` is a lock.

## Oral questions

1. *What is a data race, and how do you find it?* Strong answer: three conditions, `-race`, only what runs, in tests always. ([Mental model](#mental-model))
2. *Data race or race condition: what is the difference?* Strong answer: unprotected access, or wrong order in spite of locks, check and act together. ([The lock belongs to the data](#the-lock-belongs-to-the-data))
3. *Mutex, RWMutex, atomic, channel: when do you take which?* Strong answer: default mutex, long reads, single value, handing over, measure. ([Many readers](#many-readers-few-writers-rwmutex))
4. *What does "happens before" mean?* Strong answer: when writes are seen, list of events, no cleverness. ([Memory model](#the-memory-model-in-plain-words))
5. *How can a deadlock appear with locks, and how do you prevent it?* Strong answer: circle, fixed order, hold briefly, no call from outside under a lock. ([Two locks](#deadlock-with-two-locks))

## Cheat sheet

| Task | Code |
| --- | --- |
| Lock | `mu.Lock(); defer mu.Unlock()` |
| Many readers | `mu.RLock(); defer mu.RUnlock()` |
| Counter | `var n atomic.Int64; n.Add(1); n.Load()` |
| Exchange a configuration | `var c atomic.Pointer[Config]; c.Store(&new); c.Load()` |
| Only once | `var get = sync.OnceValue(load)`, `once.Do(f)` |
| Find races | `go test -race ./...`, `go run -race .` |
| Copy before giving out | `maps.Clone(m)`, `slices.Clone(s)` |

## Primary sources

- [The Go memory model](https://go.dev/ref/mem)
- [Data race detector](https://go.dev/doc/articles/race_detector)
- [Package `sync`](https://pkg.go.dev/sync)
- [Package `sync/atomic`](https://pkg.go.dev/sync/atomic)

```next
The list on the wall is right again, even on Saturdays. The race detector watches with you.
A new problem: a guest opens the shop on the phone, waits, and closes it. Your server asks the supplier, the database and the bakery, for an answer that nobody will ever read. How does "never mind!" travel through ten functions and four goroutines?
/programming/go/23-context/ | Context
```
