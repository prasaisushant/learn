---
title: Slices
description: Lists that grow. Length and capacity, append, cutting, copying, sorting, and the trap of two slices that share memory.
sidebar:
  label: Slices
  order: 5
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 2 hours with the exercises.*

```story
412 orders in one day. You stopped at `order17 :=`, because Lena looked over your shoulder and started to laugh.
"In the kitchen," she says, "we have one long shelf. Not 412 small ones." You need such a shelf for values. One name, many places, and it should grow when a new order comes in.
Go has one. It is wonderful, and it has a secret: sometimes two people believe that they each have their own shelf, and it is the same one.
```

```guess
? `a := []int{1, 2, 3}`, then `b := a`, then `b[0] = 99`. What is in `a[0]`?
- 1
+ 99
- An error
! `b := a` copies only a small note that says **where** the shelf is. Both notes point to the same shelf. You learned that Go always copies. It does. But here it copies the note and not the shelf.
```

## The basics first

A **slice** is a row of values of the same type. Each value has a number, its **index**, and the counting begins with 0:

```go title="orders/main.go"
package main

import "fmt"

func main() {
	orders := []int{350, 420, 280}

	fmt.Println(orders)
	fmt.Println("first:", orders[0])
	fmt.Println("how many:", len(orders))
	fmt.Println("last:", orders[len(orders)-1])

	orders[1] = 450
	orders = append(orders, 500)
	fmt.Println(orders)
}
```

```text
[350 420 280]
first: 350
how many: 3
last: 280
[350 450 280 500]
```

```boxes
title The slice orders at the beginning
row Index
seg 0 | | gray
seg 1 | | gray
seg 2 | | gray
row Value
seg 350 | | blue
seg 420 | | blue
seg 280 | | blue
```

- `[]int` means "a slice of whole numbers". `[]string` is a slice of texts, and so on.
- `orders[0]` is the first value. Why zero? The index says how many steps you go from the beginning. To the first one, you go zero steps.
- So the last value has the index `len(orders) - 1`.
- `append` adds a value at the end. It gives back the longer slice, and you must store it: `orders = append(orders, 500)`.

To visit all values, use `range`. In each round, it gives you the index and the value. How many rounds there will be is decided **once, at the beginning**:

```go title="walk/main.go"
package main

import "fmt"

func main() {
	branches := []string{"station", "harbour", "market"}

	for i, name := range branches {
		fmt.Println(i, name)
	}

	total := 0
	for _, cents := range []int{350, 420, 280} {
		total += cents
	}
	fmt.Println("total:", total)
}
```

```text
0 station
1 harbour
2 market
total: 1050
```

If you do not need the index, throw it away with `_`. If you need only the index, write `for i := range branches`.

:::caution[The most frequent mistake]
`for x := range orders` gives you the **index** and not the value. The numbers 0, 1, 2 look so harmless that people calculate with them. For the values, write `for _, x := range orders`.
:::

:::tip[First visit?]
Learn to make a slice, `append`, `range`, and cutting with `[1:3]`. Then read [What a slice really is](#what-a-slice-really-is), because the picture there explains every strange thing later.
:::

## Why this matters

A monitoring service kept the last 10 lines of each log file in memory. The files had hundreds of megabytes. The code looked innocent: `last := lines[len(lines)-10:]`. After some hours, the service used 30 gigabytes and was killed.

Ten lines, 30 gigabytes. The small slice was only a window on the large one, and as long as somebody looks through the window, Go must keep the whole house. This page shows you the window, the house, and how to take only ten lines with you.

## Objectives

After this page you can:

- make, read, change, extend and walk through slices
- cut a slice, and explain which indexes are included
- explain length, capacity, and what `append` does when the space is used up
- predict when two slices share memory, and make a real copy
- sort, search and remove with the package `slices`
- say when to reserve space in advance

## Prerequisites

- [Decisions and loops](/programming/go/03-decisions-and-loops/)
- [Functions](/programming/go/04-functions/): copies, functions as values

## Mental model

```mermaid
flowchart LR
  subgraph "the slice: a small note"
    P[pointer: where]
    L[len: 3]
    C[cap: 4]
  end
  subgraph "the array: the shelf"
    A0[350] --- A1[420] --- A2[280] --- A3[free]
  end
  P --> A0
```

A slice does not contain the values. It is a small note with three numbers: **where** the shelf begins, **how many** places are in use, and **how many** there are until the end. Copying a slice means copying the note.

## In depth

### Arrays: the shelf itself

The shelf under every slice is an **array**: a row of places with a **fixed** length. You rarely use one directly:

```go title="array/main.go"
package main

import "fmt"

func main() {
	var week [7]int
	week[0] = 910
	fmt.Println(week, len(week))

	other := week
	other[0] = 0
	fmt.Println(week[0], other[0])
}
```

```text
[910 0 0 0 0 0 0] 7
910 0
```

- The length belongs to the type. `[7]int` and `[8]int` are different types, and an array can never grow.
- Here, `other := week` copies **all seven values**. An array really is its values. This is the difference to a slice. `range` over an array also walks through such a copy.

Arrays are good for things with a fixed size: 7 days, 32 bytes of a checksum. For everything else, take slices. You see the difference in the brackets: with a number, it is an array. Without one, it is a slice.

Two short forms for arrays. `[...]string{"a", "b"}` lets the compiler count, so it's a `[2]string`. And you can name places: `[5]int{1, 3: 7}` puts 7 at index 3, and what you don't mention is zero: `[1 0 0 7 0]`.

### Ways to make a slice

```go title="make/main.go"
package main

import "fmt"

func main() {
	var a []int              // nothing yet
	b := []int{}             // empty
	c := make([]int, 3)      // three zeros
	d := make([]int, 0, 100) // empty, with space for 100

	fmt.Println(a, len(a), cap(a), a == nil)
	fmt.Println(b, len(b), cap(b), b == nil)
	fmt.Println(c, len(c), cap(c))
	fmt.Println(d, len(d), cap(d))

	a = append(a, 350)
	fmt.Println(a)
}
```

```text
[] 0 0 true
[] 0 0 false
[0 0 0] 3 3
[] 0 100
[350]
```

- `make` reserves space. The first number is the length, the second one the capacity.
- A slice without a value is `nil`. It is **ready to use**: `len` is 0, `range` does zero rounds, and `append` works. So `var orders []int` is the normal way to begin an empty list.
- To ask if a slice is empty, write `len(s) == 0`. This is right for both `nil` and empty.

The trap with `make`: `c := make([]int, 3)` and then `append(c, 5)` gives `[0 0 0 5]`, not `[5]`. If you want to append, the length must be 0.

### Outside the shelf

```go title="outside/main.go" fails
package main

import "fmt"

func main() {
	orders := []int{350, 420, 280}
	i := 3
	fmt.Println(orders[i])
}
```

```text title="Example run"
panic: runtime error: index out of range [3] with length 3

goroutine 1 [running]:
main.main()
	/home/mira/code/outside/main.go:8 +0x9
exit status 2
```

"Index out of range [3] with length 3": the allowed indexes are 0, 1 and 2. Go checks each access. This is good news. In C, the program would read whatever lies in memory behind the list, and many security holes have been made from exactly that.

### Cut a piece: slicing

```go title="cut/main.go"
package main

import "fmt"

func main() {
	hours := []string{"7h", "8h", "9h", "10h", "11h"}

	fmt.Println(hours[1:3])
	fmt.Println(hours[:2])
	fmt.Println(hours[3:])
	fmt.Println(hours[len(hours)-1:])
}
```

```text
[8h 9h]
[7h 8h]
[10h 11h]
[11h]
```

`[1:3]` means "from index 1, **before** index 3". Imagine the numbers not on the values, but between them, like the marks on a ruler:

```boxes
title hours[1:3] cuts at the marks 1 and 3
row
seg 7h | mark 0 is on the left | gray
seg 8h | mark 1 is on the left | green
seg 9h | | green
seg 10h | mark 3 is on the left | gray
seg 11h | | gray
```

Then everything is easy: the length is 3 - 1 = 2. `[:2]` and `[2:]` together are the whole list, with nothing missing and nothing twice. Negative indexes, as in Python, do not exist.

### What a slice really is

Now the secret. A cut does **not** copy values. It makes a second note for the same shelf:

```go title="share/main.go"
package main

import "fmt"

func main() {
	day := []int{10, 20, 30, 40, 50}
	morning := day[1:3]
	fmt.Println(morning, "len", len(morning), "cap", cap(morning))

	morning[0] = 99
	fmt.Println(day)
}
```

```text
[20 30] len 2 cap 4
[10 99 30 40 50]
```

```scene
title Two notes, one shelf
d letter 10,0 "day" "start 0, len 5, cap 5"
m letter 10,1.3 "morning" "start 1, len 2, cap 4"
s db 88,0.6 "The shelf" "10 20 30 40 50"
step `day` is a note: "begins at place 0, 5 values". | d>s "from 0" blue | hi d
step `morning := day[1:3]` writes a second note: "begins at place 1, 2 values". No value is copied. | m>s "from 1" green | hi m
step `morning[0] = 99` goes to its first place. This is place 1 of the shelf. | m>s "99" orange | hi s
step Whoever looks through `day` sees the 99 too. | d>s "sees 99" red | hi d
```

**Length** (`len`) is how many values you see. **Capacity** (`cap`) is how many places there are from your start to the end of the shelf. `morning` sees 2 values, but behind them are two more places, so its capacity is 4.

You may even cut **beyond** the length, up to the capacity: `morning[:4]` shows the two places behind it, with whatever lies there. Beyond the capacity, there is a panic. And reading with an index, `morning[2]`, is only allowed up to the length.

Why does Go do it like this? Because it is quick. Cutting a list with a billion values costs nothing: three numbers are written.

### What `append` does

```go title="grow/main.go"
package main

import "fmt"

func main() {
	var s []int
	last := -1
	for i := range 2000 {
		s = append(s, i)
		if cap(s) != last {
			fmt.Print(cap(s), " ")
			last = cap(s)
		}
	}
	fmt.Println()
}
```

```text
4 8 16 32 64 128 256 512 848 1280 1792 2560
```

These are the capacities of the shelf while it grows. `append` works like this:

```mermaid
flowchart TD
  A["append(s, x)"] --> B{Is there a free place<br/>on the shelf?}
  B -->|yes| C[Put x there.<br/>Same shelf]
  B -->|no| D[Get a new, larger shelf]
  D --> E[Copy all values over]
  E --> F[Put x there]
  C --> G[Give back a new note]
  F --> G
```

It takes a larger shelf each time: first twice as large, and for long slices in smaller steps, down to about a quarter more. The exact numbers belong to this version of Go. Don't build on them. Copying is expensive, but it becomes rare. So on average, one `append` is very cheap. (In books, this is called *amortized constant time*.)

Why does it begin with 4, although only one value was appended? This slice never leaves its function. In this case, the compiler prepares a small shelf of 32 bytes in advance, enough for four numbers. A slice that is returned or stored somewhere starts with one place, and you see 1, 2, 4, 8.

Now you see why you must write `s = append(s, x)`. `append` gives back a **new note**, maybe for a completely new shelf. Your old note does not know about it. If you forget it, the compiler helps: `append(s, i) (value of type []int) is not used`.

### The trap: `append` on a shared shelf

```guess
? `day` is `[1 2 3 4]`. You take `first := day[:2]` and append a 99 to `first`. What is in `day` afterwards?
- [1 2 3 4]
+ [1 2 99 4]
- [1 2 3 4 99]
! `first` has the length 2 and the capacity 4. So there is a "free" place behind it, at least from its point of view. `append` puts the 99 there. But for `day`, this place was not free at all.
```

```go title="trap/main.go"
package main

import (
	"fmt"
	"slices"
)

func main() {
	day := []int{1, 2, 3, 4}
	first := day[:2]
	first = append(first, 99)
	fmt.Println(day, first)

	day = []int{1, 2, 3, 4}
	first = slices.Clone(day[:2])
	first = append(first, 99)
	fmt.Println(day, first)

	day = []int{1, 2, 3, 4}
	first = day[:2:2]
	first = append(first, 99)
	fmt.Println(day, first)
}
```

```text
[1 2 99 4] [1 2 99]
[1 2 3 4] [1 2 99]
[1 2 3 4] [1 2 99]
```

Two cures:

- **`slices.Clone(s)`** makes a real copy with a shelf of its own. Clear and simple. Use this one.
- **`day[:2:2]`** has a third number, which limits the capacity. "From the beginning to 2, and the shelf ends at 2." So the next `append` must get a new shelf.

The nasty part is that this mistake shows up only **sometimes**. If the capacity happens to be full, `append` makes a new shelf, and all is well. It depends on the number of values. That is why tests with three values pass, and production fails.

**The rule:** if you keep a part of a slice, or give it to somebody who may append, make a copy.

### Slices and functions

```go title="funcs/main.go"
package main

import "fmt"

func double(values []int) {
	for i := range values {
		values[i] *= 2
	}
}

func addOne(values []int) {
	values = append(values, 1)
}

func withOne(values []int) []int {
	return append(values, 1)
}

func main() {
	s := []int{10, 20}
	double(s)
	fmt.Println(s)

	addOne(s)
	fmt.Println(s)

	s = withOne(s)
	fmt.Println(s)
}
```

```text
[20 40]
[20 40]
[20 40 1]
```

The function gets a copy of the **note**. With it, it reaches the same shelf. So:

- Changing values inside (`values[i] *= 2`) is visible outside.
- `append` inside is **not** visible outside, because the caller's note keeps its old length. Return the new slice, as `append` does itself.

In `double`, note the `values[i]`. With `for _, v := range values { v *= 2 }`, you would change only the copy `v`, and nothing happens.

### The window that keeps the house

Back to the service with 30 gigabytes. As long as one note points to a shelf, Go must keep the **whole** shelf:

```go title="window/main.go"
package main

import (
	"fmt"
	"runtime"
	"slices"
)

func usedMiB() uint64 {
	runtime.GC()
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	return m.HeapAlloc / 1024 / 1024
}

func lastTen(copyIt bool) []byte {
	big := make([]byte, 100*1024*1024)
	if copyIt {
		return slices.Clone(big[len(big)-10:])
	}
	return big[len(big)-10:]
}

func main() {
	a := lastTen(false)
	mib := usedMiB()
	fmt.Println(len(a), "bytes, memory in use:", mib, "MiB", a[0])

	a = lastTen(true)
	mib = usedMiB()
	fmt.Println(len(a), "bytes, memory in use:", mib, "MiB", a[0])
}
```

```text
10 bytes, memory in use: 100 MiB 0
10 bytes, memory in use: 0 MiB 0
```

You don't need to understand `usedMiB` yet. It cleans up and asks how much memory is in use. The important lines are in `lastTen`. Both return 10 bytes. The first one keeps 100 MiB alive.

The `a[0]` at the end of each line has a reason. Go cleans up a value as soon as nobody will use it any more. Without this later use, it would have thrown the large array away before the measurement.

### Reserve space if you know the size

If you know how many values will come, say it at the beginning:

```go title="reserve/main.go"
package main

import (
	"fmt"
	"testing"
)

const n = 100_000

func main() {
	grow := testing.AllocsPerRun(5, func() {
		var s []int
		for i := range n {
			s = append(s, i)
		}
	})
	reserved := testing.AllocsPerRun(5, func() {
		s := make([]int, 0, n)
		for i := range n {
			s = append(s, i)
		}
	})
	fmt.Println("shelves needed:", grow, "and", reserved)
}
```

```text title="Example run"
shelves needed: 25 and 1
```

`testing.AllocsPerRun` runs a function several times and counts how often it asks for memory. Without the reservation, Go had to move again and again. With it, once.

Don't overdo it. For 20 values, nobody notices the difference. For thousands, or in a place that runs a million times, it matters.

### Insert, remove, search, sort: the package `slices`

Before Go 1.21, people wrote these by hand, with many mistakes. Now there is a package:

```go title="slicespkg/main.go"
package main

import (
	"fmt"
	"slices"
)

func main() {
	s := []int{30, 10, 20, 10}

	fmt.Println(slices.Contains(s, 20), slices.Index(s, 20), slices.Index(s, 7))
	fmt.Println(slices.Max(s), slices.Min(s))

	slices.Sort(s)
	fmt.Println(s)
	fmt.Println(slices.Compact(slices.Clone(s)))

	s = slices.Insert(s, 1, 15, 16)
	fmt.Println(s)
	s = slices.Delete(s, 1, 3)
	fmt.Println(s)
	s = slices.DeleteFunc(s, func(v int) bool { return v < 15 })
	fmt.Println(s)

	fmt.Println(slices.Equal(s, []int{20, 30}))
	slices.Reverse(s)
	fmt.Println(s)
}
```

```text
true 2 -1
30 10
[10 10 20 30]
[10 20 30]
[10 15 16 10 20 30]
[10 10 20 30]
[20 30]
true
[30 20]
```

| Function | What it does |
| --- | --- |
| `Contains(s, v)`, `Index(s, v)` | Is it there? Where? (-1 means no) |
| `Sort(s)` | Sorts in place, from small to large |
| `SortFunc(s, cmp)` | Sorts by your own rule, see below |
| `BinarySearch(s, v)` | Searches very quickly in a **sorted** slice |
| `Compact(s)` | Removes **neighbours** that are the same. Sort first to remove all duplicates |
| `Insert(s, i, v...)` | Puts values in at index i |
| `Delete(s, i, j)` | Removes from i, before j |
| `DeleteFunc(s, f)` | Removes all values for which `f` says `true` |
| `Equal(a, b)` | Same length and same values? `a == b` is not allowed for slices |
| `Clone(s)`, `Reverse(s)`, `Concat(a, b)` | Copy, turn around, join |

Three things that the table doesn't say:

**`slices.Max` and `slices.Min` panic with an empty slice**, because an empty list has no largest value. Ask `len(s) > 0` first.

**Texts are sorted like bytes, not like in a dictionary.** Go compares from the left, sign by sign, and the first difference decides. So all capital letters come before all small ones, and `node10` comes before `node2`, because `1` is smaller than `2`:

```go title="sorttext/main.go"
package main

import (
	"fmt"
	"slices"
)

func main() {
	names := []string{"node2", "ant", "node10", "Zebra", "node9"}
	slices.Sort(names)
	fmt.Println(names)
	i, found := slices.BinarySearch(names, "node2")
	fmt.Println(i, found)
	i, found = slices.BinarySearch(names, "node5")
	fmt.Println(i, found, "(it would belong here)")
}
```

```text
[Zebra ant node10 node2 node9]
3 true
4 false (it would belong here)
```

**Why is `BinarySearch` so quick?** You do it with a dictionary: open it in the middle. Is your word before or after? Half of the book is gone at once. Then the middle of the rest, and so on. Ten million sorted values need only 24 looks, 100,000 need 17. (In books: O(log n).) You get the place, and "found or not". From this place, you can walk on, for example from 8000 to 9000. But the slice must be sorted, or the answer is nonsense.

Functions that make the slice shorter or longer **return** the result, so store it, as with `append`. `Sort` and `Reverse` change the values in place and return nothing.

**Your own order.** A comparison function gets two values. It gives back a negative number if the first one should stand before the second one, a positive number if it is the other way round, and 0 if it does not matter:

```go title="sortfunc/main.go"
package main

import (
	"cmp"
	"fmt"
	"slices"
	"strings"
)

func main() {
	names := []string{"station", "bar", "market", "pier"}

	slices.SortFunc(names, func(a, b string) int {
		return cmp.Or(
			cmp.Compare(len(a), len(b)),
			strings.Compare(a, b),
		)
	})
	fmt.Println(names)
}
```

```text
[bar pier market station]
```

If the function says 0, `SortFunc` may leave the two in any order. `slices.SortStableFunc` keeps the order in which they stood before. Or better, let your function decide by a second thing, for example by the name.

`cmp.Compare` gives exactly these three answers. `cmp.Or` takes the first one that is not 0. So: first by length, and if two have the same length, by the alphabet. For the other direction, swap `a` and `b`.

### `copy`, and removing by hand

In older code, you see these two:

```go title="oldway/main.go"
package main

import "fmt"

func main() {
	src := []int{1, 2, 3, 4, 5}

	dst := make([]int, 3)
	n := copy(dst, src)
	fmt.Println(dst, n)

	i := 1
	src = append(src[:i], src[i+1:]...)
	fmt.Println(src)
}
```

```text
[1 2 3] 3
[1 3 4 5]
```

- `copy(to, from)` copies as many values as fit, and tells you how many. The target must have the length already. `copy` into an empty slice copies nothing. Both may lie on the same shelf and overlap: `copy(s[1:], s)` moves everything one place to the right (the last one drops out), and nothing gets mixed up.
- The strange line with `append` removes index 1. It joins the part before it and the part after it. `slices.Delete` does the same.

If the order does not matter, there is a quicker way to remove: put the last value into the hole, and shorten the slice by one: `s[i] = s[len(s)-1]`, then `s = s[:len(s)-1]`.

**Clean the end if there are pointers inside.** The shortened slice hides the last places, but the shelf still holds them, and what they point to stays in memory. `clear(s[n:])` before `s = s[:n]` empties them: `clear` on a slice sets each value to its zero value and keeps the length. (The functions of `slices` do this by themselves.)

**Never remove inside a `for i := range orders` loop.** The number of rounds was fixed at the beginning. The list gets shorter, and at the end `orders[i]` reaches behind it: `index out of range`. Besides, the value that has moved up gets skipped. Take `slices.DeleteFunc(orders, func(o int) bool { return o == 0 })`, or build a new list.

### Rows and columns

A slice can contain slices. This gives a table:

```go title="table2/main.go"
package main

import "fmt"

func main() {
	seats := make([][]rune, 2)
	for row := range seats {
		seats[row] = []rune("....")
	}
	seats[1][2] = 'X'

	for _, row := range seats {
		fmt.Println(string(row))
	}
}
```

```text
....
..X.
```

Each row must be made in its own right. `make([][]rune, 2)` makes only two empty rows. (`rune` is the type for a single character, and **single quotes** make one: `'X'`. It is the topic of [lesson 7](/programming/go/07-strings/).)

## Worked example: the report of the day

Mira wants for each day: the number of orders, the sum, the largest one, the average, and the median. The median is the value in the middle of the sorted list. It says more than the average if one guest ordered cake for the whole office.

**Step 1: a function that calculates and does not print:**

```go title="report/main.go"
package main

import (
	"errors"
	"fmt"
	"slices"
)

func median(values []int) (int, error) {
	if len(values) == 0 {
		return 0, errors.New("median of nothing")
	}
	sorted := slices.Clone(values)
	slices.Sort(sorted)
	mid := len(sorted) / 2
	if len(sorted)%2 == 1 {
		return sorted[mid], nil
	}
	return (sorted[mid-1] + sorted[mid]) / 2, nil
}

func main() {
	orders := []int{350, 420, 8400, 280, 350}

	sum := 0
	for _, cents := range orders {
		sum += cents
	}
	m, err := median(orders)
	if err != nil {
		fmt.Println("error:", err)
		return
	}
	fmt.Println("orders: ", len(orders))
	fmt.Println("largest:", slices.Max(orders))
	fmt.Println("average:", sum/len(orders))
	fmt.Println("median: ", m)
	fmt.Println("in the order they came:", orders)
}
```

```text
orders:  5
largest: 8400
average: 1960
median:  350
in the order they came: [350 420 8400 280 350]
```

**Step 2: why the clone?** `slices.Sort` changes the slice in place. Without `Clone`, the function would sort the orders of the caller too, and the information "in the order they came" would be lost. A function named `median` must not have such a side effect.

**Step 3: the borders.** What happens with 0 values? We return an error. With 1 value, `mid` is 0, and it works. With an even number, we take the average of the two in the middle. The borders 0, 1 and 2 are where list programs break, so test them.

**Step 4: read the result.** The average says 19.60, but no normal guest paid this. The median says 3.50. In monitoring, it is the same: the average response time hides the slow ones. That is why people look at the median (p50) and at p99.

## Demo lab: watch two slices share a shelf

You see with your own eyes when a shelf changes. Time: 20 minutes.

1. Write this program. `%p` prints the address in memory where a slice begins. **Before you run it**, write down what you expect for `a` in the third block:

   ```bash
   mkdir -p ~/code/shelf && cd ~/code/shelf
   cat > main.go <<'END'
   package main

   import "fmt"

   func show(name string, s []int) {
   	fmt.Printf("%s %-12v len=%d cap=%d at %p\n", name, fmt.Sprint(s), len(s), cap(s), s)
   }

   func main() {
   	a := make([]int, 3, 4)
   	b := a
   	show("a", a)
   	show("b", b)

   	fmt.Println("append to b: there is one free place")
   	b = append(b, 7)
   	b[0] = 1
   	show("a", a)
   	show("b", b)

   	fmt.Println("append to b again: the shelf is full")
   	b = append(b, 8)
   	b[0] = 2
   	show("a", a)
   	show("b", b)
   }
   END
   go run main.go
   ```

   ```text title="Example run"
   a [0 0 0]      len=3 cap=4 at 0xe6bcedaa000
   b [0 0 0]      len=3 cap=4 at 0xe6bcedaa000
   append to b: there is one free place
   a [1 0 0]      len=3 cap=4 at 0xe6bcedaa000
   b [1 0 0 7]    len=4 cap=4 at 0xe6bcedaa000
   append to b again: the shelf is full
   a [1 0 0]      len=3 cap=4 at 0xe6bcedaa000
   b [2 0 0 7 8]  len=5 cap=8 at 0xe6bcedb0040
   ```

2. Read it. In the first two blocks, both have the same address. The change `b[0] = 1` is visible in `a`. In the third block, `b` has moved to a new address, with double the capacity. Now `b[0] = 2` does **not** reach `a` any more.

3. Change `make([]int, 3, 4)` into `make([]int, 3)` and run it again. Now `b` moves at the first `append`, and `a` never sees the 1. The same code, another result, only because of the capacity. This is why shared slices are dangerous.

## Exercises

**Recall**

1. What are the three parts of a slice?
2. Which values does `s[2:4]` contain?
3. What is the difference between `[3]int` and `[]int`?

**Apply**

4. Write `func sum(values []int) int` and `func evens(values []int) []int` (only the even numbers). `evens` must not change the input.
5. Write `func lastN(lines []string, n int) []string` that returns the last n lines. What if there are fewer than n? The result must not keep the large slice in memory.
6. Sort a list of branch names by the last letter. (`s[i]` also works for a text, and `s[len(s)-1]` is its last letter, as long as it is a plain one. Lesson 7 says more.)

**Troubleshoot**

7. `for _, v := range prices { v += 10 }` changes nothing. Why?
8. A colleague writes `result := make([]string, len(names))` and then appends in a loop. The output begins with many empty lines. Explain it.
9. A test with 3 values passes, but in production, values in a list are overwritten now and then. The code contains `head := list[:n]` and `append(head, ...)`. What happens?

**Design**

10. A function returns a list and finds nothing. Should it return `nil`, an empty slice, or an error?
11. You read a file with an unknown number of lines. Do you reserve space? And if you know the size of the file?
12. When is a slice the wrong tool?

<details>
<summary>Solutions</summary>

1. A pointer to the beginning, the length and the capacity.
2. The values at index 2 and 3.
3. The first one is an array with the fixed length 3. The second one is a slice that can grow.
4. For example:

    ```go
    package main

    import "fmt"

    func sum(values []int) int {
    	total := 0
    	for _, v := range values {
    		total += v
    	}
    	return total
    }

    func evens(values []int) []int {
    	var out []int
    	for _, v := range values {
    		if v%2 == 0 {
    			out = append(out, v)
    		}
    	}
    	return out
    }

    func main() {
    	s := []int{1, 2, 3, 4}
    	fmt.Println(sum(s), evens(s), s)
    }
    ```

    ```text
    10 [2 4] [1 2 3 4]
    ```

5. `if n > len(lines) { n = len(lines) }`, then `return slices.Clone(lines[len(lines)-n:])`. Without the `Clone`, the small slice would keep the large shelf. The built-in `min(n, len(lines))` is shorter than the `if`.
6. `slices.SortFunc(names, func(a, b string) int { return cmp.Compare(a[len(a)-1], b[len(b)-1]) })`. An empty name would cause a panic, so check for it if it can happen.
7. `v` is a copy. Write `for i := range prices { prices[i] += 10 }`.
8. `make([]string, len(names))` already contains that many empty texts. `append` puts the new ones behind them. Use `make([]string, 0, len(names))`.
9. `head` and `list` share a shelf, and `head` has free capacity from its point of view. `append` overwrites the following values of `list`. With 3 values, the capacity was full by chance. Use `slices.Clone` or `list[:n:n]`.
10. "Nothing found" is not an error. `nil` is fine, because `len` and `range` work with it. If the result becomes JSON, `nil` turns into `null` and an empty slice into `[]`. Then return an empty one. An error is for "I could not search".
11. Without knowledge, begin with `var lines []string`. If you know the size, a rough guess such as "size divided by 80" saves many moves. Measure before you care.
12. If you search by a name or number very often (use a [map](/programming/go/06-maps/)), if you constantly insert at the beginning, or if the data does not fit into memory (read it as a stream).

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `bash ~/learn/labs/programming/go/05-slices/break.sh`. It makes `~/code/broken05`.

**What Mira reports:** "The program splits the orders of the day into morning and afternoon, and adds the tip to the morning. The morning is right. But in the afternoon, the first order is always wrong. And the last order of the day is missing in the total."

It should print:

```text
morning:   [350 420 100]
afternoon: [280 500 350]
total:     2000
```

<details>
<summary>Solution</summary>

1. `morning := orders[:2]` and `afternoon := orders[2:]` share one shelf. `append(morning, tip)` writes the 100 to index 2 of the shelf, which is the first order of the afternoon. Use `slices.Clone(orders[:2])`, or `orders[:2:2]`.
2. The loop for the total goes to `i < len(all)-1`, so it leaves out the last value. Use `for _, v := range all`. With `range`, this kind of mistake cannot happen.

The total is 350 + 420 + 100 + 280 + 500 + 350 = 2000.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the index of the first value? Type the number.
= 0
! And the last one is `len(s) - 1`.

? `s := []int{5, 6, 7, 8}`. What is `s[1:3]`?
- [5 6 7]
+ [6 7]
- [6 7 8]
! From index 1, before index 3.

? What does `for x := range prices` put into `x`?
+ The index
- The value
- Both
! For the values, write `for _, x := range prices`.

? How do you add 9 to the slice `s`? Type the whole line.
= s = append(s, 9)
= s=append(s,9)
= s = append(s,9)
! `append` returns the new slice, and you must store it.

? `b := a[:]`, then `b[0] = 1`. Does `a` change?
+ Yes, both share the same array
- No, `b` is a copy
! A cut never copies values.

? What does `append` do if the capacity is used up?
- It panics
- It overwrites the oldest value
+ It takes a larger array and copies the values
! After that, the new slice does not share memory with the old one any more.

? How do you make a real copy of `s`? Type it.
= slices.Clone(s)
= slices.Clone(s) 
! The copy has a shelf of its own.

? `s := make([]int, 2)`, then `s = append(s, 5)`. What is in `s`?
- [5]
- [5 0]
+ [0 0 5]
! The length was already 2. For an empty slice with space, write `make([]int, 0, 2)`.

? What happens with `s[5]` if `s` has 5 values?
- You get 0
+ The program panics
- You get the last value
! The allowed indexes are 0 to 4.

? A slice of 10 bytes is cut from a slice of 1 GB and kept. How much memory stays in use?
- 10 bytes
+ 1 GB
- Nothing
! The whole array lives as long as one slice points to it. Clone the small part.
```

## Common mistakes

- **`append(s, x)` without storing the result.**
- **`for x := range s`** and then calculating with the index.
- **Changing the copy `v`** in `for _, v := range s`. Use `s[i]`.
- **`make([]T, n)` and then `append`.** The first n values are zeros.
- **Appending to a part of a slice** that somebody else still uses.
- **Keeping a small part of something large.** Clone it.
- **Sorting the caller's slice** in a function that should only look.

## In production

- **Limit what grows.** A slice that collects "all errors so far" in a program that runs for months is a slow memory leak. Keep the last 100, or write them out.
- **Check indexes from outside.** A page number or an offset from a request must be checked against `len` first. Otherwise, a single request causes a panic.
- **JSON:** `nil` becomes `null`. Some web pages crash because of it. Return `[]T{}` in answers of an API.
- **Performance:** the values lie side by side in memory, and the processor loves this. A walk through a slice is often faster than a "clever" structure with pointers.

## The same idea in other languages

- **[Python](/programming/python/06-lists-and-tuples/):** a list is similar, but may mix types. A cut `a[1:3]` **copies** the values there, while in Go it shares them. If you come from Python, this is the most important difference on this page. `b = a` gives two names for one list in both.
- **Rust:** `Vec` is the shelf that grows, and `&[T]` a window on it. The compiler does not allow you to append while somebody looks through a window. So the trap of this page cannot be built.
- **Java:** `ArrayList` grows in the same way. Its `subList` shares memory too, but throws an error if you change the length of the original.

## Oral questions

1. *What is a slice in memory?* Strong answer: pointer, length, capacity, the array behind it, copying copies only these three. ([What a slice really is](#what-a-slice-really-is))
2. *What happens at `append`?* Strong answer: free place or new larger array with copying, returns a new header, cheap on average. ([append](#what-append-does))
3. *Two slices, one is changed, the other changes too, but only sometimes. Explain it.* Strong answer: shared array, capacity decides, clone or three-part cut. ([The trap](#the-trap-append-on-a-shared-shelf))
4. *How can a small slice hold a lot of memory?* Strong answer: the array is kept as a whole, clone the part. ([The window](#the-window-that-keeps-the-house))
5. *Array or slice?* Strong answer: fixed length is part of the type and is copied as a whole, slices for nearly everything. ([Arrays](#arrays-the-shelf-itself))

## Cheat sheet

| Task | Code |
| --- | --- |
| Empty, ready to append | `var s []int` |
| With values, with reserved space | `[]int{1, 2}`, `make([]int, 0, 100)` |
| Append one, append another slice | `s = append(s, x)`, `s = append(s, t...)` |
| Walk | `for i, v := range s { }` |
| Cut | `s[a:b]`, `s[:b]`, `s[a:]` |
| Copy | `slices.Clone(s)` |
| Is it there? | `slices.Contains(s, x)` |
| Sort, by a rule | `slices.Sort(s)`, `slices.SortFunc(s, f)` |
| Remove index i | `s = slices.Delete(s, i, i+1)` |
| Remove by a rule | `s = slices.DeleteFunc(s, f)` |
| Last value | `s[len(s)-1]`, only if `len(s) > 0` |

## Primary sources

- [The Go blog: Go slices, usage and internals](https://go.dev/blog/slices-intro)
- [The Go blog: Arrays, slices: the mechanics of append](https://go.dev/blog/slices)
- [Package `slices`](https://pkg.go.dev/slices), [package `cmp`](https://pkg.go.dev/cmp)
- [Language specification: append and copy](https://go.dev/ref/spec#Appending_and_copying_slices)

```next
One name for 412 orders, sorted, cut and counted. And you know when two people share a shelf.
"What did order 7731 cost?" asks a guest on the phone. You walk through the whole list, one by one, while he waits. There must be a way to go **directly** to the right place.
/programming/go/06-maps/ | Maps
```
