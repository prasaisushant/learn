---
title: Pointers
description: Addresses, the signs & and *, nil, when to share and when to copy, and why Go pointers are safer than those in C.
sidebar:
  label: Pointers
  order: 8
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 75 minutes with the exercises.*

```story
Lena writes down an order at table 4: two lattes. On the way to the kitchen, the guest calls: "Three, please!" She changes the 2 into a 3, on her paper.
In the kitchen, the cook looks at **his** paper. It says 2. He has made a copy, as he always does.
"Why don't you both look at the same paper?" you ask. "Because nobody told me where it is," says the cook. That is the whole secret of pointers: telling somebody **where** it is.
```

```guess
? You give a friend your home address. The friend visits you and paints your door red. Which door is red?
+ Your door
- A copy of your door
- The door on the paper
! An address is not the house. It is a small note that leads to the house. Whoever has the note can go there and change something. A pointer is such a note.
```

## The basics first

Every value lies somewhere in memory. Memory is like a very long street, and each place has a house number, its **address**. A **pointer** is a value that contains an address.

Two signs are enough:

```cards
question | `&x` | "Where is x?" Gives the address of `x`
key | `*p` | "Go to this address." Gives the value that lies there
```

```go title="first/main.go"
package main

import "fmt"

func main() {
	cups := 2
	p := &cups

	fmt.Println("value:", cups)
	fmt.Println("through the pointer:", *p)

	*p = 3
	fmt.Println("value now:", cups)
}
```

```text
value: 2
through the pointer: 2
value now: 3
```

```scene
title p does not contain 2. It contains the way to 2
p letter 10,0.6 "p" "address 0x1040"
c box 85,0.6 "cups" "at 0x1040"
step `p := &cups` asks: "where is `cups`?" The answer, an address, goes into `p`. | c>p "0x1040" blue | hi p
step `*p` goes to this address and reads what is there: 2. | p>c "read" green | hi c
step `*p = 3` goes there and **writes**. There is only one box, so `cups` is now 3. | p>c "write 3" orange | hi c
```

The type of `p` is `*int`: "pointer to an `int`". So the star has two jobs. In front of a **type**, it means "pointer to". In front of a **variable**, it means "go there".

Now a function can change your value, because you tell it where the value is:

```go title="change2/main.go"
package main

import "fmt"

func addOneCopy(n int) {
	n++
}

func addOne(n *int) {
	*n++
}

func main() {
	cups := 2
	addOneCopy(cups)
	fmt.Println("after the copy:", cups)
	addOne(&cups)
	fmt.Println("after the pointer:", cups)
}
```

```text
after the copy: 2
after the pointer: 3
```

Go still copies the argument. But here it copies the **address**, and a copy of an address leads to the same house.

:::tip[First visit?]
Learn `&`, `*`, and what `nil` means. Then read [Copy or share?](#copy-or-share), which is the question that you will ask yourself every day.
:::

## Why this matters

At 2:14 in the night, a service stops with one line: `panic: runtime error: invalid memory address or nil pointer dereference`. It restarts, and stops again. Somebody had added an optional field to the configuration. In one of forty branches, it was missing. The code went to an address that did not exist.

This is the most frequent crash of Go programs. After this page, you will read the message in ten seconds, find the line, and know the two ways to prevent it.

## Objectives

After this page you can:

- explain `&`, `*` and the type `*T` with a picture
- write a function that changes a value of the caller
- say what `nil` is, and prevent a crash from it
- decide if a value should be copied or shared
- explain why a function may return the address of its own variable
- read the message of a nil pointer panic

## Prerequisites

- [Functions](/programming/go/04-functions/): arguments are copies
- [Slices](/programming/go/05-slices/): the note and the shelf

## Mental model

```mermaid
flowchart LR
  subgraph "copy: two houses"
    A1["a: 2"]
    B1["b: 2"]
  end
  subgraph "pointer: one house, two notes"
    P1["p"] --> H["value: 2"]
    P2["q"] --> H
  end
```

With copies, everybody has a house of their own. Nobody is surprised, and nobody hears about changes. With pointers, several notes lead to one house. Everybody sees each change, whether they want it or not.

## In depth

### Pointers to structs

A **struct** puts several values together, and the [next lesson](/programming/go/09-structs-and-methods/) is about it. Most pointers in real programs point to structs, so here is a small one:

```go title="structptr/main.go"
package main

import "fmt"

type order struct {
	table int
	cups  int
}

func main() {
	o := order{table: 4, cups: 2}

	cook := o    // a copy: a second paper
	waiter := &o // a pointer: the same paper

	waiter.cups = 3
	fmt.Println("order: ", o)
	fmt.Println("cook:  ", cook)
	fmt.Println("waiter:", *waiter, waiter.cups)
}
```

```text
order:  {4 3}
cook:   {4 2}
waiter: {4 3} 3
```

Look at `waiter.cups`. Strictly, you would write `(*waiter).cups`: go there, then take the field `cups`. Go does this for you. So with structs, you rarely see the star.

You can also make the struct and take its address in one step. This is very common:

```go title="ampstruct/main.go"
package main

import "fmt"

type order struct {
	table int
	cups  int
}

func newOrder(table int) *order {
	o := order{table: table, cups: 1}
	return &o
}

func main() {
	a := &order{table: 7, cups: 2}
	b := newOrder(8)
	b.cups++
	fmt.Println(*a, *b)
	fmt.Println(a)
}
```

```text
{7 2} {8 2}
&{7 2}
```

`Println` shows a pointer to a struct as `&{7 2}`, so that you see the content and not only a number.

This works only if the pointer itself is what you print. If it's a **field** in another struct, you see just its address, `{Ann 0xc000012345}`, with `%+v` too. So in a log, print the inner value separately, or give the **outer** type a `String` method ([lesson 9](/programming/go/09-structs-and-methods/)). (One on the inner type helps only if the field begins with a capital letter.)

### May a function return the address of its own variable?

In `newOrder`, `o` is a variable of the function. The function ends, its room is cleared. Does the address lead to an empty house?

No. In C, this is a famous and dangerous mistake. In Go, it is safe. The compiler sees that the address leaves the function. So it puts `o` not into the room of the function, but into a general storage place, the **heap**. There, a value lives as long as **anybody** still has a pointer to it. When the last pointer is gone, the **garbage collector** takes it away.

You can ask the compiler what it decided:

```bash
go build -gcflags=-m -o /dev/null ampstruct/main.go 2>&1 | grep 'heap'
```

```text
ampstruct/main.go:11:2: moved to heap: o
ampstruct/main.go:16:7: &order{...} escapes to heap
ampstruct/main.go:19:14: *a escapes to heap
ampstruct/main.go:19:18: *b escapes to heap
```

`-gcflags=-m` means "tell me about your decisions about memory". `moved to heap: o` is exactly what I described: the variable `o` itself lives there. `escapes to heap` means: a **value** is put there, because the compiler cannot be sure how long it is needed. `&order{...}` is handed out of its function. And `*a` and `*b` go to `Println`, which takes values of every type and might keep them. So Go puts a copy of each on the heap. You don't need this in daily work. The lesson [Memory](/programming/go/36-memory/) comes back to it.

### `nil`: an address that leads nowhere

A pointer that has not been set is `nil`. Going there is impossible:

```go title="nil/main.go" fails
package main

import "fmt"

type order struct {
	table int
	cups  int
}

func find(orders []*order, table int) *order {
	for _, o := range orders {
		if o.table == table {
			return o
		}
	}
	return nil
}

func main() {
	orders := []*order{{4, 2}, {7, 1}}

	fmt.Println(find(orders, 7).cups)
	fmt.Println(find(orders, 9).cups)
}
```

```text title="Example run"
1
panic: runtime error: invalid memory address or nil pointer dereference
[signal SIGSEGV: segmentation violation code=0x1 addr=0x8 pc=0x499f07]

goroutine 1 [running]:
main.main()
	/home/mira/code/nil/main.go:23 +0xc7
exit status 2
```

(In a list of pointers, you may write `{4, 2}` in place of `&order{4, 2}`. Go adds the type and the `&` itself.)

How to read it:

1. **`nil pointer dereference`**: somebody followed a pointer that is `nil`. To "dereference" is the technical word for "go there".
2. **`[signal SIGSEGV ...]`**: the kernel stopped the access, as on the page about [signals](/linux/06-signals/#all-signals). `addr=0x8` is the address that was tried. It is not exactly 0, because the field `cups` stands 8 bytes behind the beginning of the struct. A small number here nearly always means "a field of a `nil` struct".
3. **`main.go:23`**: the line. Look there for each `.` and each `*`, and ask: which one of them can be `nil`?

Two ways to prevent it:

```go title="nilok/main.go"
package main

import (
	"errors"
	"fmt"
)

type order struct {
	table int
	cups  int
}

func find(orders []*order, table int) (*order, error) {
	for _, o := range orders {
		if o.table == table {
			return o, nil
		}
	}
	return nil, errors.New("no order for this table")
}

func main() {
	orders := []*order{{4, 2}, {7, 1}}

	o, err := find(orders, 9)
	if err != nil {
		fmt.Println("error:", err)
		return
	}
	fmt.Println(o.cups)
}
```

```text
error: no order for this table
```

The better way is this one: **a function that may find nothing says so** with an error or an `ok`. Then the caller must think about it. The other way is a check, `if o == nil`, at the place of use.

### "Missing" or "zero"

In lesson 2, there was an open question: how do you tell "0 cups sold" from "nobody has entered a number"? A pointer can say it. `nil` means "no value":

```go title="optional/main.go"
package main

import "fmt"

type report struct {
	branch string
	cups   *int
}

func show(r report) {
	if r.cups == nil {
		fmt.Println(r.branch, "- no report yet")
		return
	}
	fmt.Println(r.branch, "-", *r.cups, "cups")
}

func main() {
	show(report{"harbour", new(120)})
	show(report{"market", new(0)})
	show(report{branch: "airport"})
}
```

```text
harbour - 120 cups
market - 0 cups
airport - no report yet
```

`new(120)` makes a new `int` with the value 120 and gives you its address. You cannot write `&120`, because a plain number has no address. (With a value, `new` works since Go 1.26. In older code, you see a small helper function for this. `new(int)`, with a type, has always existed. It gives the address of a zero.)

You will need this for JSON and for Kubernetes. There, `replicas: 0` and "no `replicas` given" are two very different things, and so the field is a `*int32`.

### Copy or share?

This is the question behind all of it. For each function and each variable, ask:

(A **mutex** in this picture is a lock, like the one on a toilet door: only one part of the program may go in at a time. A copied lock protects nothing. [Lesson 22](/programming/go/22-shared-memory/) is about it.)

```mermaid
flowchart TD
  A{Must the function<br/>change the value?} -->|yes| P[Pointer]
  A -->|no| B{May this thing never exist twice?<br/>a mutex, an open file}
  B -->|yes| P
  B -->|no| C{Is it very large?<br/>hundreds of bytes}
  C -->|yes| D[Pointer, if measuring<br/>shows that it helps]
  C -->|no| V[Value]
```

**Take a value** for small things that are only read: numbers, texts, times, small structs. A copy of 50 bytes costs nearly nothing, and nobody can change it behind your back.

**Take a pointer** if the function should change something, if the thing has an identity ("this one order"), or if a copy would be wrong.

**No pointer needed** for slices, maps, functions and channels (lesson 21). They contain a reference already. A `*[]int` or `*map[string]int` is nearly always a mistake. The only reason would be that the function must exchange the whole thing: make the map if it is still `nil`, or lengthen the slice so that the caller sees it. But then it is nicer to **return** the new one, as `append` does.

"Pointers are faster" is a popular error. A pointer often moves the value to the heap, and then the garbage collector has work. For small structs, copying is usually quicker.

### The danger of sharing

```go title="surprise/main.go"
package main

import "fmt"

type config struct {
	limit int
}

func startHarbour(c *config) { c.limit = 5 }
func startMarket(c *config)  { fmt.Println("market limit:", c.limit) }

func main() {
	c := &config{limit: 100}
	startHarbour(c)
	startMarket(c)
}
```

```text
market limit: 5
```

`startMarket` did nothing wrong. Still, it has a limit of 5, because somebody else changed the shared config. In a program with 50 functions, you search for hours. So: **share only if you want to share.** For configuration, hand over a value.

### Pointers and loops

```go title="loopptr/main.go"
package main

import "fmt"

type order struct{ table, cups int }

func main() {
	orders := []order{{4, 2}, {7, 1}}

	for _, o := range orders {
		o.cups = 99
	}
	fmt.Println(orders)

	for i := range orders {
		o := &orders[i]
		o.cups = 99
	}
	fmt.Println(orders)
}
```

```text
[{4 2} {7 1}]
[{4 99} {7 99}]
```

In the first loop, `o` is a **copy** of each order. The change goes into the copy. `&orders[i]` is the address of the real place on the shelf.

But be careful: if you `append` to `orders` later, the shelf may move to another place. Your old pointer then leads to the **old** shelf, which nobody else looks at any more. So do not keep pointers into a slice that still grows. Use a slice of pointers, `[]*order`, if you need long-lived addresses.

### Compare pointers

```go title="compare2/main.go"
package main

import "fmt"

type order struct{ table, cups int }

func main() {
	a := &order{4, 2}
	b := &order{4, 2}
	c := a

	fmt.Println(a == b, a == c)
	fmt.Println(*a == *b)
}
```

```text
false true
true
```

`a == b` asks: "is it the same house?" `*a == *b` asks: "does the content look the same?" Two houses can look the same and still be two houses.

### What Go does not allow

In C, you can calculate with addresses: "the house behind this one". Many attacks on programs are based on it. Go has no such calculation. You cannot turn a number into an address, and a pointer to an `int` can never be used as one to a text. The package `unsafe` opens this door, and its name is meant seriously. It has [its own lesson](/programming/go/39-cgo-and-unsafe/).

## Worked example: move guests to another table

Lena wants to move guests: `move(from, to)`. Both tables change. If there are not enough seats, nothing may change.

**Step 1: who changes?** Two tables. So the function needs the addresses of both.

**Step 2: check first, change afterwards.** If the function fails in the middle, some guests would be lost.

```go title="move/main.go"
package main

import (
	"errors"
	"fmt"
)

type table struct {
	number int
	seats  int
	guests int
}

func move(from, to *table) error {
	if from == nil || to == nil {
		return errors.New("move: no such table")
	}
	if from == to {
		return nil
	}
	if free := to.seats - to.guests; from.guests > free {
		return fmt.Errorf("move: table %d has only %d free seats", to.number, free)
	}
	to.guests += from.guests
	from.guests = 0
	return nil
}

func main() {
	window := &table{number: 1, seats: 2, guests: 2}
	corner := &table{number: 2, seats: 6, guests: 3}

	fmt.Println(move(window, corner))
	fmt.Println(*window, *corner)

	fmt.Println(move(corner, window))
	fmt.Println(*window, *corner)

	fmt.Println(move(corner, corner), *corner)
	fmt.Println(move(corner, nil))
}
```

```text
<nil>
{1 2 0} {2 6 5}
move: table 1 has only 2 free seats
{1 2 0} {2 6 5}
<nil> {2 6 5}
move: no such table
```

**Step 3: the case that nobody thinks of.** What if both pointers lead to the **same** table? Without `from == to`, the function would first double the guests and then set them to 0. Five people would disappear. When a function gets two pointers, always ask: "what if they are the same?"

## Demo lab: see the addresses

Time: 15 minutes.

1. Write this program and run it:

   ```bash
   mkdir -p ~/code/addr && cd ~/code/addr
   cat > main.go <<'END'
   package main

   import "fmt"

   type order struct{ table, cups int }

   func byValue(o order)    { fmt.Printf("in byValue:   %p\n", &o) }
   func byPointer(o *order) { fmt.Printf("in byPointer: %p\n", o) }

   func main() {
   	o := order{4, 2}
   	fmt.Printf("in main:      %p\n", &o)
   	byValue(o)
   	byPointer(&o)
   	fmt.Printf("table at      %p\n", &o.table)
   	fmt.Printf("cups at       %p\n", &o.cups)
   }
   END
   go run main.go
   ```

   ```text title="Example run"
   in main:      0x3e8aef050090
   in byValue:   0x3e8aef0500b0
   in byPointer: 0x3e8aef050090
   table at      0x3e8aef050090
   cups at       0x3e8aef050098
   ```

2. Compare the numbers. `byValue` has a different address: it works with a copy. `byPointer` has the same one as `main`.

3. The struct and its first field have the same address. The second field is 8 bytes behind it, because an `int` has 8 bytes. Now you understand the `addr=0x8` in the panic: `nil` is 0, plus 8.

4. Run it again. The addresses are different each time. This is a protection of the system and of Go: attackers cannot know in advance where something is.

## Exercises

**Recall**

1. What do `&x` and `*p` mean?
2. What is the zero value of a pointer?
3. Why do you write `o.cups` and not `(*o).cups`?

**Apply**

4. Write `func swap(a, b *int)` that exchanges two numbers.
5. Write `func newTable(number, seats int) *table`, which returns `nil` if the number of seats is smaller than 1. Then write a better version with an error.
6. Write `func maxGuests(tables []table) *table` that returns the address of the table with the most guests **in the slice**, so that the caller can change it.

**Troubleshoot**

7. A program prints `panic: ... nil pointer dereference [signal SIGSEGV: segmentation violation code=0x1 addr=0x18 ...]`. What does `0x18` tell you?
8. `func reset(o *order) { o = &order{} }` has no effect on the caller. Why? How is it done right?
9. A colleague keeps `p := &list[0]`, then appends 1,000 values to `list`, then changes `*p`. `list[0]` stays as it was. Explain it.

**Design**

10. Value or pointer as a parameter: a date, a database connection, an order that should be marked as paid, a slice that is only read?
11. A field can be "not given", "false" or "true". How do you store it?
12. A colleague uses pointers everywhere, "because it saves memory". What do you say?

<details>
<summary>Solutions</summary>

1. The address of `x`. The value at the address `p`.
2. `nil`.
3. Go follows the pointer automatically when you use a field.
4. In Go, two assignments can happen at once:

    ```go
    package main

    import "fmt"

    func swap(a, b *int) {
    	*a, *b = *b, *a
    }

    func main() {
    	x, y := 1, 2
    	swap(&x, &y)
    	fmt.Println(x, y)
    }
    ```

    ```text
    2 1
    ```

5. `if seats < 1 { return nil }` works, but the caller easily forgets the check. Better: `func newTable(number, seats int) (*table, error)`.
6. Begin with `var best *table`. In `for i := range tables`, write `if best == nil || tables[i].guests > best.guests { best = &tables[i] }`. With `for _, t := range tables` and `&t`, you would return the address of a copy.
7. The pointer to a struct was `nil`, and the program wanted a field that is 24 bytes (hexadecimal 18) behind the beginning. So it is probably the fourth field with 8 bytes each.
8. `o` itself is a copy of the address. `o = ...` only turns this copy to another house. To change the content of the house, write `*o = order{}`.
9. `append` moved all values to a larger array. `p` still points to the old one.
10. Date: value (`time.Time` is made for it). Database connection: pointer, because it must not exist twice. Order: pointer, because it is changed. Slice: as it is.
11. As a `*bool`: `nil`, `false`, `true`. Or with your own type and three constants, which is easier to read.
12. Pointers make sharing possible, and with it surprises and `nil`. They often cost more than they save, because the value moves to the heap. Take a pointer if you want to share or change, and measure if it is about speed.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/08-pointers/break.sh`. It makes `~/code/broken08`.

**What Lena reports:** "I seat two guests at table 1 and four at table 2. But all tables stay empty. And then it crashes, because somebody asked for table 9, and we have only three."

It should print `[{1 2} {2 4} {3 0}]`, then `no table 9`, then `done`.

<details>
<summary>Solution</summary>

1. `seat(t table, ...)` gets a copy. Make it `seat(t *table, ...)`, and call `seat(&tables[0], 2)`.
2. In `find`, `for _, t := range tables` makes a copy in each round, and `&t` is the address of this copy. Write `for i := range tables { if tables[i].number == number { return &tables[i] } }`.
3. `find` returns `nil` for table 9. Check it before you use it: `if t := find(tables, 9); t == nil { fmt.Println("no table 9") }`. Better, let `find` return an error or an `ok`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which sign gives the address of a variable? Type it.
= &
! `&x` means "where is x?"

? `p := &n`, then `*p = 7`. What is `n`? Type the number.
= 7
! `*p` is the same box as `n`.

? What is the type of `&x` if `x` is a `string`?
- string
+ *string
- &string
! In front of a type, the star means "pointer to".

? What happens if you use a field through a `nil` pointer?
- You get the zero value
+ The program panics
- The compiler refuses
! "nil pointer dereference". The compiler cannot know it in advance.

? A function returns `&o`, where `o` is its own variable. What about it?
- The address is invalid afterwards
+ It is safe, `o` lives on the heap
- It works only for small values
! A value lives as long as somebody points to it.

? `a := &order{1, 2}`, `b := &order{1, 2}`. What is `a == b`?
- true
+ false
! Two different houses. `*a == *b` is true.

? How can a struct field say "no number was given"?
+ With the type `*int` and `nil`
- With the type `int` and 0
- With the type `int` and `nil`
! 0 could be a real value.

? Which of these needs a pointer so that a function can change its values?
- A map
+ A struct
- The values in a slice
! Maps and slices contain a reference already.

? `for _, o := range orders { o.paid = true }` with `[]order`. What happens to `orders`?
+ Nothing
- All are paid
- Only the last one is paid
! `o` is a copy. Use `orders[i].paid = true`.

? The panic says `addr=0x10`. What is likely?
- The memory is full
- The pointer is 16 bytes long
+ A field of a `nil` struct was used, 16 bytes behind its beginning
! `nil` is address 0, plus the distance of the field.
```

## Common mistakes

- **Using a result without checking for `nil`.**
- **`&t` of a loop variable** when you want the place in the slice.
- **`p = &other`** in a function, in the hope of changing the caller's value. Write `*p = other`.
- **Pointers to slices and maps.** They are rarely needed.
- **Pointers for speed**, without measuring.
- **Two pointers to the same thing**, in a function that expects two different ones.

## In production

- **Kubernetes objects** are full of pointers for optional fields: `*int32`, `*bool`. Always check them, or use the helper `ptr.Deref(p, defaultValue)` from `k8s.io/utils/ptr`.
- **A panic at 3 in the morning:** the line in the stack plus the small `addr` lead you to the field. Many teams find the cause from the log alone.
- **Shared data and several goroutines:** as soon as two of them have the same pointer and one writes, you need a lock. See [Shared memory](/programming/go/22-shared-memory/).

## The same idea in other languages

- **Python** has no visible pointers, but every name is one. If two names stand for the same list, a change is seen through both. For numbers and texts, you don't notice it, because they cannot be changed. `None` is similar to `nil`.
- **Rust** has references `&x` and `&mut x`. The compiler checks that nobody writes while somebody else reads, and there is no `nil`. "Maybe nothing" is an `Option`, and you must unpack it.
- **C** has the same signs as Go, but also calculations with addresses, and no garbage collector. An address can lead to a house that was torn down long ago.
- **Java:** all objects are reached through references, and `NullPointerException` is the sister of our panic.

## Oral questions

1. *What is a pointer? Explain it to somebody who does not program.* Strong answer: an address, a note that leads to the thing, everybody with the note sees the changes. ([The basics](#the-basics-first))
2. *Everything is copied in Go. How can a function change my struct?* Strong answer: the address is copied, both lead to the same value. ([The basics](#the-basics-first))
3. *When do you use a value, when a pointer?* Strong answer: change, identity, must not be copied, size only after measuring, not for slices and maps. ([Copy or share?](#copy-or-share))
4. *How do you find the cause of a nil pointer panic?* Strong answer: first own line in the stack, each `.` in it, the small address, where does the value come from, let the source return an error. ([nil](#nil-an-address-that-leads-nowhere))
5. *Why is returning `&local` safe in Go?* Strong answer: the compiler moves it to the heap, the garbage collector removes it when nobody points to it. ([Return the address](#may-a-function-return-the-address-of-its-own-variable))

## Cheat sheet

| Task | Code |
| --- | --- |
| Address of | `p := &x` |
| Read, write through it | `v := *p`, `*p = 5` |
| Type | `*int`, `*order` |
| New struct with address | `o := &order{table: 4}` |
| Pointer to a plain value | `new(5)` (since Go 1.26) |
| Field through a pointer | `o.cups` |
| Replace the whole struct | `*o = order{}` |
| Check | `if o == nil { }` |
| Address of a slice element | `&list[i]` |

## Primary sources

- [Language specification: pointer types](https://go.dev/ref/spec#Pointer_types), [address operators](https://go.dev/ref/spec#Address_operators)
- [Go FAQ: when are function parameters passed by value?](https://go.dev/doc/faq#pass_by_value)
- [Go FAQ: stack or heap?](https://go.dev/doc/faq#stack_or_heap)

```next
You know where things are, and two people can look at one paper. And a crash at an address close to zero does not frighten you any more.
An order has a table, items, a time and a price. So far, these are loose values that you carry around in both hands. What if an order were **one** thing, and knew by itself what it costs?
/programming/go/09-structs-and-methods/ | Structs and methods
```
