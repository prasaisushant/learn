---
title: Iterators
description: What stands behind range over a function. Write your own iterators, chain them, stop early without leaks, and pull values one by one.
sidebar:
  label: Iterators
  order: 14
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 75 minutes with the exercises.*

```story
The log of the harbour branch has 80 million lines. You want to see the first five errors.
Your function `readLines` returns a slice with all lines. The laptop thinks. The fan gets loud. After four minutes, it needs 11 gigabytes of memory. Then the program is dead, and you have not seen a single error.
Tom calls. "Do you also bring all cakes to the table," he asks, "when somebody orders one?"
```

```guess
? `for name := range maps.Keys(m)`: what does `maps.Keys` return?
- A slice with all keys
+ A function
- A special type of the compiler
! `for ... range` can walk through a **function**. The function hands over one value after the other, and stops when nobody wants more. Nothing is collected before. This is what Tom's waiter does.
```

## The basics first

A slice is the whole cake counter on your table. An **iterator** is a waiter: "Here is one. Another one? Here you are. Enough? Good."

```go title="waiter/main.go"
package main

import "fmt"

func cakes(yield func(string) bool) {
	fmt.Println("  (kitchen cuts the first piece)")
	if !yield("cheesecake") {
		return
	}
	fmt.Println("  (kitchen cuts the second piece)")
	if !yield("brownie") {
		return
	}
	fmt.Println("  (kitchen cuts the third piece)")
	yield("carrot cake") // the last one: nothing follows, so no check is needed
}

func main() {
	for c := range cakes {
		fmt.Println("eating", c)
		if c == "brownie" {
			break
		}
	}
	fmt.Println("full")
}
```

```text
  (kitchen cuts the first piece)
eating cheesecake
  (kitchen cuts the second piece)
eating brownie
full
```

The third piece was never cut. Here is what happened:

1. `range cakes` calls the function `cakes`.
2. `yield` is a function which **Go** makes for you. It is the body of your loop. Each `yield("...")` runs the body once.
3. `yield` returns `true` for "please go on" and `false` for "enough" (after `break` or `return`).
4. On `false`, the iterator **must** stop. (After the last `yield`, it ends anyway.) That's why there is the `if !yield(...) { return }`.
5. Although the body is now a function, `return` in it still leaves **your** function. And a `defer` in it runs when your function ends, not after each round.

```scene
title Loop and iterator take turns
l person 5,0.6 "the loop" "eats"
k gear 100,0.6 "cakes" "the iterator"
step The loop begins. Go calls `cakes`. | l>k "start" blue | hi k
step `yield("cheesecake")` runs the body of the loop. | k>l "cheesecake" green | hi l
step The body is done: `yield` returns true. The iterator goes on. | l>k "true" blue | hi k
step `yield("brownie")` runs the body again. | k>l "brownie" green | hi l
step The body says `break`: `yield` returns false. The iterator cleans up and returns. | l>k "false" red | hi k
```

:::tip[First visit?]
**Using** iterators is easy, and you need it all the time: `slices.Sorted(maps.Keys(m))`. Writing your own is needed less often. Read the first two parts of "In depth", and come back later for the rest.
:::

## Why this matters

- **Memory:** a file with 50 gigabytes can be read with some kilobytes.
- **Time:** if you need only the first match, the rest is never calculated.
- **Order:** the one who produces and the one who uses are separated, without building a list in between.

Before iterators came (in Go 1.23), each library had its own way: `for rows.Next()`, `for scanner.Scan()`, `r.Read()`, with `Close` and `Err` in three places. You will still meet all of them.

## Objectives

After this page you can:

- use the iterators of `slices`, `maps` and `strings`
- write an iterator with `iter.Seq` and `iter.Seq2`
- chain iterators, and handle endless ones
- report errors out of an iterator
- clean up correctly when the loop stops early
- take values one by one with `iter.Pull`

## Prerequisites

- [Functions](/programming/go/04-functions/): functions as values, closures
- [Generics](/programming/go/12-generics/)

## Mental model

```mermaid
flowchart LR
  F["file, 80 million lines"] -->|one| A["lines()"] -->|one| B["only errors"] -->|one| C["first 5"] -->|one| D["your loop"]
  D -.->|"enough: false"| C -.-> B -.-> A -.->|"closes the file"| F
```

Values travel to the right, one at a time. "Enough" travels to the left, and everybody cleans up.

## In depth

### The names of the types

The package `iter` has names for the two forms:

```go norun
type Seq[V any]     func(yield func(V) bool)
type Seq2[K, V any] func(yield func(K, V) bool)
```

`Seq` gives one value per round, `Seq2` gives two, such as key and value. An iterator is not magic: it is only a function with this signature.

You already use many of them:

```go title="library/main.go"
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

func main() {
	stock := map[string]int{"tea": 12, "milk": 4, "beans": 9}

	fmt.Println(slices.Sorted(maps.Keys(stock)))
	fmt.Println(slices.Max(slices.Collect(maps.Values(stock))))

	for part := range strings.SplitSeq("station,harbour,market", ",") {
		fmt.Print(part, " ")
	}
	fmt.Println()

	for i, v := range slices.Backward([]string{"first", "second", "third"}) {
		fmt.Print(i, "=", v, " ")
	}
	fmt.Println()

	for pair := range slices.Chunk([]int{1, 2, 3, 4, 5}, 2) {
		fmt.Print(pair, " ")
	}
	fmt.Println()
}
```

```text
[beans milk tea]
12
station harbour market 
2=third 1=second 0=first 
[1 2] [3 4] [5]
```

| Function | What it does |
| --- | --- |
| `slices.Collect(seq)` | makes a slice of it |
| `slices.Sorted(seq)` | the same, sorted |
| `slices.Values(s)`, `slices.All(s)` | from a slice to an iterator |
| `maps.Keys(m)`, `maps.Values(m)`, `maps.All(m)` | from a map |
| `maps.Collect(seq2)` | makes a map of pairs |
| `strings.SplitSeq`, `strings.Lines`, `strings.FieldsSeq` | parts of a text, without a slice. `Lines` **keeps** the `\n` at the end of each line, `SplitSeq` removes the separator |
| `slices.Backward(s)` | position and value, from the end to the beginning |
| `slices.Chunk(s, n)` | groups of n, good for "delete 100 at a time" |

### Write one with parameters

An iterator often needs a parameter. So you write a function that **returns** an iterator:

```go title="opening/main.go"
package main

import (
	"fmt"
	"iter"
	"time"
)

// Every returns all times from start on, step by step, without an end.
func Every(start time.Time, step time.Duration) iter.Seq[time.Time] {
	return func(yield func(time.Time) bool) {
		t := start
		for {
			if !yield(t) {
				return
			}
			t = t.Add(step)
		}
	}
}

func main() {
	open := time.Date(2030, 5, 6, 7, 30, 0, 0, time.UTC)
	for t := range Every(open, 45*time.Minute) {
		if t.Hour() >= 10 {
			break
		}
		fmt.Print(t.Format("15:04"), " ")
	}
	fmt.Println()
}
```

```text
07:30 08:15 09:00 09:45
```

And `"15:04"`? `Format` wants an **example**: how would the moment 2 January 2006, 15:04:05 look? So `15:04` means hour and minute, and `2006-01-02` is a date. Always this one moment, otherwise you get nonsense.

This iterator is **endless**. As a slice, it would be impossible. Here, it is no problem, because the loop decides when it is enough. But be careful: `slices.Collect(Every(...))` would never come back.

### Chains: filter, change, first n

```go title="chainseq/main.go"
package main

import (
	"fmt"
	"iter"
	"slices"
)

func Filter[V any](seq iter.Seq[V], keep func(V) bool) iter.Seq[V] {
	return func(yield func(V) bool) {
		for v := range seq {
			if keep(v) && !yield(v) {
				return
			}
		}
	}
}

func First[V any](seq iter.Seq[V], n int) iter.Seq[V] {
	return func(yield func(V) bool) {
		if n <= 0 {
			return
		}
		i := 0
		for v := range seq {
			i++
			if !yield(v) || i == n {
				return
			}
		}
	}
}

func numbers(yield func(int) bool) {
	for i := 1; ; i++ { // no question in the middle: it runs without an end
		fmt.Print("<", i, ">")
		if !yield(i) {
			return
		}
	}
}

func main() {
	sevens := Filter(numbers, func(n int) bool { return n%7 == 0 })
	fmt.Println("nothing has happened yet")
	result := slices.Collect(First(sevens, 3))
	fmt.Println()
	fmt.Println(result)
}
```

```text
nothing has happened yet
<1><2><3><4><5><6><7><8><9><10><11><12><13><14><15><16><17><18><19><20><21>
[7 14 21]
```

Two things to see. **First:** when `Filter` was called, no number was made. An iterator is only a plan until somebody walks through it. **Second:** after 21, the endless `numbers` stopped. The "enough" went back through the whole chain, because each `return` inside a `range` tells the one before.

Do not overdo it. A plain loop with an `if` is often easier to read than three nested functions. Chains are worth it when the parts are used in several places.

### Errors: where do they go?

Reading a file can fail in the middle. A `Seq` has no place for an error. The usual way is `iter.Seq2[V, error]`:

```go title="lines/main.go"
package main

import (
	"bufio"
	"fmt"
	"iter"
	"os"
	"strings"
)

// Lines returns the lines of a file, one by one.
func Lines(name string) iter.Seq2[string, error] {
	return func(yield func(string, error) bool) {
		f, err := os.Open(name)
		if err != nil {
			yield("", err)
			return
		}
		defer func() {
			f.Close()
			fmt.Println("  (file closed)")
		}()

		sc := bufio.NewScanner(f)
		for sc.Scan() {
			if !yield(sc.Text(), nil) {
				return
			}
		}
		if err := sc.Err(); err != nil {
			yield("", err)
		}
	}
}

func main() {
	// Name, content, rights (as with chmod). If it fails, Lines below will report it.
	os.WriteFile("/tmp/shop.log", []byte("INFO open\nERROR oven\nINFO sale\nERROR milk\n"), 0o644)

	for line, err := range Lines("/tmp/shop.log") {
		if err != nil {
			fmt.Println("error:", err)
			return
		}
		if strings.HasPrefix(line, "ERROR") {
			fmt.Println("first error:", line)
			break
		}
	}

	for _, err := range Lines("/tmp/no-such.log") {
		fmt.Println("error:", err)
	}
}
```

```text
first error: ERROR oven
  (file closed)
error: open /tmp/no-such.log: no such file or directory
```

**The `defer` inside the iterator** is the trick. No matter how the loop ends, by `break`, by `return`, by a panic or at the end of the file, the file is closed. The user of `Lines` cannot forget it any more.

The weak side: the user can write `for line := range Lines(...)` and not see the error. So say in the comment that there is one.

The older way is a function that you hand in: `Lines(name, func(line string) error)`. There, the user gets one normal error at the end, and nobody can overlook it. But `break` and `return` don't work inside it. To stop early, one must return a special error, and filter it out again outside. You'll find both ways in libraries.

### What happens if you ignore the `false`?

```go title="ignore/main.go" fails
package main

import "fmt"

func bad(yield func(int) bool) {
	for i := range 5 {
		yield(i)
	}
}

func main() {
	for i := range bad {
		fmt.Println(i)
		if i == 1 {
			break
		}
	}
}
```

```text title="Example run"
0
1
panic: runtime error: range function continued iteration after function for loop body returned false

goroutine 1 [running]:
main.main-range1(...)
	/home/mira/code/ignore/main.go:12
main.bad(...)
	/home/mira/code/ignore/main.go:7
main.main()
	/home/mira/code/ignore/main.go:12 +0x8a
exit status 2
```

`main.main-range1` is the body of the loop in `main`. Go has made a function out of it, as you have learned: this is `yield`.

Go notices and stops the program with a clear message. This is a bug in the iterator, not in the loop.

### Walk once or many times?

Most iterators can be walked through again and again: each `range` starts from the beginning. `Lines` opens the file again each time. Others work only once, for example if they read from a network connection. Write it into the comment: *"The iterator can be used only once."*

### Take one at a time: `iter.Pull`

With `for range`, the iterator holds the wheel. Sometimes **you** want to say when the next value comes, for example if you walk through **two** sources at the same time:

```go title="pull/main.go"
package main

import (
	"fmt"
	"iter"
	"slices"
)

// Merge joins two sorted sequences into one sorted sequence.
func Merge(a, b iter.Seq[int]) iter.Seq[int] {
	return func(yield func(int) bool) {
		nextA, stopA := iter.Pull(a)
		defer stopA()
		nextB, stopB := iter.Pull(b)
		defer stopB()

		x, okA := nextA()
		y, okB := nextB()
		for okA || okB {
			if okA && (!okB || x <= y) {
				if !yield(x) {
					return
				}
				x, okA = nextA()
			} else {
				if !yield(y) {
					return
				}
				y, okB = nextB()
			}
		}
	}
}

func main() {
	station := slices.Values([]int{801, 815, 903})
	harbour := slices.Values([]int{805, 806, 910, 922})
	for t := range Merge(station, harbour) {
		fmt.Print(t, " ")
	}
	fmt.Println()
}
```

```text
801 805 806 815 903 910 922
```

`iter.Pull` gives you two functions: `next` brings one value and an `ok`, `stop` says "I need no more". After that, `next` only gives the zero value and `false`. Calling `stop` twice does no harm. **Always `defer stop()`**, or the other side waits forever, and its files stay open.

Merging sorted sources is the heart of many databases. You will build one in [A storage engine](/programming/go/41-storage-engine/).

`Pull` is slower than `range`, because there is a switch to and fro for every value. Use it only when you need it.

### How fast is it?

The compiler builds simple iterators directly into the loop, so there is hardly any difference to a plain loop. But if you already **have** a slice, walk through the slice. An iterator around it gives you nothing.

## Worked example: all pages of a list

An API returns orders in pages, 3 at a time, with a sign for the next page. Nearly every cloud API does this. The user wants to write only: `for o := range orders`.

**Step 1: what does the user not want to know?** That there are pages, and what the sign looks like.

**Step 2: hide it in an iterator:**

```go title="pages/main.go"
package main

import (
	"errors"
	"fmt"
	"iter"
)

type page struct {
	orders []int
	next   string
}

// fetch plays the server.
func fetch(token string) (page, error) {
	fmt.Printf("  [request %q]\n", token)
	switch token {
	case "":
		return page{[]int{7731, 7732, 7733}, "p2"}, nil
	case "p2":
		return page{[]int{7734, 7735, 7736}, "p3"}, nil
	}
	return page{}, errors.New("server is tired")
}

// Orders returns all orders. It asks for a page only when it is needed.
func Orders() iter.Seq2[int, error] {
	return func(yield func(int, error) bool) {
		token := ""
		for {
			p, err := fetch(token)
			if err != nil {
				yield(0, fmt.Errorf("orders, page %q: %w", token, err))
				return
			}
			for _, o := range p.orders {
				if !yield(o, nil) {
					return
				}
			}
			if p.next == "" {
				return
			}
			token = p.next
		}
	}
}

func main() {
	for o := range Orders() {
		fmt.Println("order", o)
		if o == 7732 {
			break
		}
	}

	fmt.Println("all:")
	n := 0
	for _, err := range Orders() {
		if err != nil {
			fmt.Println("after", n, "orders:", err)
			break
		}
		n++
	}
}
```

```text
  [request ""]
order 7731
order 7732
all:
  [request ""]
  [request "p2"]
  [request "p3"]
after 6 orders: orders, page "p3": server is tired
```

**Step 3: look at the requests.** The first loop needed only two orders, so only **one** page was fetched. The second loop got all pages, and saw the error in the middle, together with what had been read so far.

## Demo lab: the first errors of a giant log

Time: 25 minutes. You build the pipeline from the picture above, and compare it with the slice.

1. Make a log with 5 million lines (about 130 MB):

   ```bash
   mkdir -p ~/code/biglog && cd ~/code/biglog
   awk 'BEGIN { for (i = 1; i <= 5000000; i++) print (i % 1000 ? "INFO" : "ERROR"), "order", i, "table 4" }' > big.log
   ls -lh big.log | awk '{print $5}'
   ```

   ```text
   128M
   ```

2. The program knows two ways, `slice` and `iter`:

   ```bash
   cat > main.go <<'END'
   package main

   import (
   	"bufio"
   	"fmt"
   	"iter"
   	"os"
   	"strings"
   )

   func lines(name string) iter.Seq2[string, error] {
   	return func(yield func(string, error) bool) {
   		f, err := os.Open(name)
   		if err != nil {
   			yield("", err)
   			return
   		}
   		defer f.Close()
   		sc := bufio.NewScanner(f)
   		for sc.Scan() {
   			if !yield(sc.Text(), nil) {
   				return
   			}
   		}
   		if err := sc.Err(); err != nil {
   			yield("", err)
   		}
   	}
   }

   func main() {
   	n := 0
   	if len(os.Args) > 1 && os.Args[1] == "slice" {
   		data, _ := os.ReadFile("big.log")
   		for _, l := range strings.Split(string(data), "\n") {
   			if strings.HasPrefix(l, "ERROR") {
   				fmt.Println(l)
   				if n++; n == 3 {
   					break
   				}
   			}
   		}
   		return
   	}
   	for l, err := range lines("big.log") {
   		if err != nil {
   			fmt.Fprintln(os.Stderr, err)
   			os.Exit(1)
   		}
   		if strings.HasPrefix(l, "ERROR") {
   			fmt.Println(l)
   			if n++; n == 3 {
   				break
   			}
   		}
   	}
   }
   END
   go build -o biglog main.go
   ./biglog iter
   ```

   ```text
   ERROR order 1000 table 4
   ERROR order 2000 table 4
   ERROR order 3000 table 4
   ```

3. Compare time and memory. `/usr/bin/time -f` prints what you ask for: `%e` is the time in seconds, `%M` is the highest use of memory in kilobytes. If the program is missing, `sudo apt install time` brings it.

   ```bash
   /usr/bin/time -f '%e s  %M KB' ./biglog slice > /dev/null
   /usr/bin/time -f '%e s  %M KB' ./biglog iter > /dev/null
   ```

   ```text title="Example run"
   0.29 s  264196 KB
   0.00 s  2136 KB
   ```

   Same result. One of them read the whole file, the other one only 3000 lines.

4. Clean up: `rm big.log`.

## Exercises

**Recall**

1. What does `yield` do, and what does its result mean?
2. What is the difference between `iter.Seq` and `iter.Seq2`?
3. How do you make a slice out of an iterator?

**Apply**

4. Write `Countdown(n int) iter.Seq[int]`, from `n` to 0.
5. Write `Map[A, B any](seq iter.Seq[A], f func(A) B) iter.Seq[B]`.
6. Write a type `Tree` with `Value`, `Left`, `Right`, and a method `All() iter.Seq[int]` that gives the values in order. (A method with a pointer receiver may also be **called** on a `nil` pointer. Only going to a field panics. So the method can ask `if t == nil` first.)

**Troubleshoot**

7. `panic: runtime error: range function continued iteration after function for loop body returned false`. Who made the mistake?
8. A program hangs at `slices.Collect(x)`. What could be the reason?
9. A program that uses `iter.Pull` has more and more open files. What is missing?

**Design**

10. A function returns all 20 branches. Slice or iterator?
11. A function returns all rows of a table with a billion entries. How do you design it, with errors?
12. Your iterator can be walked through only once. How do you tell people?

<details>
<summary>Solutions</summary>

1. It runs the body of the loop once with this value. `true` means go on, `false` means stop.
2. One value per round, or two.
3. `slices.Collect(seq)`.
4. `return func(yield func(int) bool) { for i := n; i >= 0; i-- { if !yield(i) { return } } }`.
5. `return func(yield func(B) bool) { for v := range seq { if !yield(f(v)) { return } } }`.
6. For example:

    ```go
    package main

    import (
    	"fmt"
    	"iter"
    )

    type Tree struct {
    	Value       int
    	Left, Right *Tree
    }

    func (t *Tree) All() iter.Seq[int] {
    	return func(yield func(int) bool) { t.walk(yield) }
    }

    func (t *Tree) walk(yield func(int) bool) bool {
    	if t == nil {
    		return true
    	}
    	return t.Left.walk(yield) && yield(t.Value) && t.Right.walk(yield)
    }

    func main() {
    	t := &Tree{5, &Tree{2, nil, &Tree{3, nil, nil}}, &Tree{9, nil, nil}}
    	for v := range t.All() {
    		if v > 5 {
    			break
    		}
    		fmt.Println(v)
    	}
    }
    ```

    ```text
    2
    3
    5
    ```

    `walk` gives the "enough" back as a result, so that the whole tree stops.

7. The author of the iterator. After `yield` returned `false`, it called `yield` again.
8. The iterator is endless, or it waits for something that never comes.
9. `defer stop()`.
10. A slice. It is small, and the user can count it, sort it and use it twice.
11. `iter.Seq2[Row, error]`. The rows are fetched in groups, and a `defer` closes the connection.
12. In the comment of the function: "The iterator can be used only once."

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/14-iterators/break.sh`. It makes `~/code/broken14`.

**What Tom reports:** "The night report should show the first two errors of the log. It shows them, and then it crashes. And our colleague says that the file is never closed."

It should print `ERROR oven`, `ERROR milk`, `closed`, `done`.

<details>
<summary>Solution</summary>

1. `errorsOnly` ignores the result of `yield`. Write `if !yield(l) { return }`.
2. In `lines`, the closing stands at the end of the function. If the loop stops early, the `return` jumps over it. Put it into a `defer` directly after opening.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is an iterator in Go?
- A special type of the compiler
+ A function that gets a function `yield`
- A pointer into a slice
! `iter.Seq[V]` is only a name for its signature.

? What does it mean if `yield` returns `false`?
+ The loop wants no more values
- There was an error
- The value was `false`
! It happens after `break` or `return` in the loop.

? What must the iterator do then?
- Try again
+ Return
- Call `panic`
! If it calls `yield` again, the program panics.

? Which function makes a sorted slice out of an iterator? Type it with its package.
= slices.Sorted
! For example `slices.Sorted(maps.Keys(m))`.

? Which type fits for "a line, or an error"?
- `iter.Seq[string]`
+ `iter.Seq2[string, error]`
- `[]error`
! Two values per round.

? When does the work of an iterator begin?
- When the function is called that returns it
+ When somebody walks through it
- When the program starts
! Before that, it is only a plan.

? Where do you close a file that an iterator opened?
- After the last line of the loop
+ In a `defer` inside the iterator
- The garbage collector does it in time
! So it is closed after a `break` too.

? What does `slices.Collect` do with an endless iterator?
- It takes the first 1000 values
+ It never comes back
- It returns an empty slice
! It collects until there is no memory left.

? What must you never forget with `next, stop := iter.Pull(seq)`? Type the statement with its keyword.
= defer stop()
! Otherwise the other side waits forever.

? You have a slice with 20 names. What do you return?
+ The slice
- An iterator
- A channel
! An iterator is worth it for big, slow or endless sources.
```

## Common mistakes

- **Ignoring the result of `yield`.**
- **Collecting everything first, and then iterating.** Then you have the disadvantages of both.
- **Cleaning up without `defer`.**
- **Iterators for small lists.**
- **Long chains** that nobody can read at three in the morning.
- **Errors ignored** by `for line := range Lines(...)`.

## In production

- **Cloud libraries** fetch lists in pages. Your iterator hides them, as in the worked example.
- **Databases:** `for rows.Next()` is the older form of the same idea. Don't forget `rows.Close()` and `rows.Err()`.
- **Deleting in groups:** `slices.Chunk(ids, 100)` keeps each command small.
- **Limits:** `bufio.Scanner` refuses lines longer than 64 KB. A log with giant JSON lines ends with `bufio.Scanner: token too long`. `sc.Buffer(nil, 1<<20)` allows 1 MB.

## The same idea in other languages

- **[Python](/programming/python/12-generators/):** generators with `yield`. The word is the same, but there the function sleeps between two values. In Go, `yield` is a normal function call.
- **[Rust](/programming/rust/20-iterators/):** `Iterator` has a method `next()`. Chains with `.filter().map().take(5)` are the normal style there.
- **Shell:** `grep ERROR big.log | head -5`. When `head` has enough, it goes away, and `grep` gets the signal SIGPIPE. That is the `false` of `yield`.

## Oral questions

1. *How does `for range` over a function work?* Strong answer: body becomes `yield`, `true` and `false`, return on `false`. ([The basics](#the-basics-first))
2. *Iterator or slice as a result?* Strong answer: size, laziness, early stop, slice for small and for several uses. ([Why](#why-this-matters))
3. *How do you report errors from an iterator?* Strong answer: `Seq2[V, error]`, weak side, comment. ([Errors](#errors-where-do-they-go))
4. *Who closes the file if the loop breaks?* Strong answer: `defer` in the iterator. ([Errors](#errors-where-do-they-go))
5. *When do you need `iter.Pull`?* Strong answer: several sources at once, own tempo, `stop`, cost. ([Pull](#take-one-at-a-time-iterpull))

## Cheat sheet

| Task | Code |
| --- | --- |
| Type | `iter.Seq[V]`, `iter.Seq2[K, V]` |
| Write | `return func(yield func(V) bool) { if !yield(v) { return } }` |
| Use | `for v := range seq { }` |
| To a slice | `slices.Collect(seq)`, `slices.Sorted(seq)` |
| From a slice | `slices.Values(s)`, `slices.All(s)` |
| From a map | `maps.Keys(m)`, `maps.Values(m)`, `maps.All(m)` |
| Groups | `slices.Chunk(s, 100)` |
| Parts of a text | `strings.SplitSeq(s, ",")`, `strings.Lines(s)` |
| One by one | `next, stop := iter.Pull(seq); defer stop()` |

## Primary sources

- [Package `iter`](https://pkg.go.dev/iter)
- [The Go blog: Range over function types](https://go.dev/blog/range-functions)
- [Language specification: for statements with range](https://go.dev/ref/spec#For_range)

```next
Five errors out of 80 million lines, in the blink of an eye. The fan stays quiet.
You now have all parts of the language: types, interfaces, errors, packages, iterators. The next message comes at the right moment: "The disk of the station server is 97 percent full. Nobody knows what is on it." You could use `du`. But you could also build something better.
/programming/go/15-project-disk-report/ | Project: disk report
```
