---
title: Functions
description: Parameters, several return values, errors as values, defer, closures, and what happens in memory during a call.
sidebar:
  label: Functions
  order: 4
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
"The discount is now 15 percent," says Mira on Monday.
You change it in the web shop. You change it in the report. On Wednesday, the cash desk at the market still gives 10. On Friday, you find a fourth place, in a program that you had forgotten.
Four copies of the same calculation, and each one lives its own life. What if the bill had exactly **one** place, with a name, and everybody could ask it?
```

```guess
? A function gets a copy of a number and changes it. What does the caller see afterwards?
- The changed number
+ The old number
- An error
! Go always gives a **copy** to a function. Whatever the function does with its copy, your own box stays as it was. This makes programs calm: nobody changes your numbers behind your back.
```

## The basics first

A **function** is a piece of work with a name. You have used many already: `fmt.Println`, `strconv.Atoi`. And you have written one: `main`. Now you write your own.

Think of the coffee machine. You put something in (water, beans) and press a button. Something comes out. You don't need to know what happens inside. A function is such a machine:

```go title="bill2/main.go"
package main

import "fmt"

func total(cups int, priceCents int) int {
	return cups * priceCents
}

func main() {
	small := total(2, 350)
	large := total(40, 350)
	fmt.Println(small, large)
}
```

```text
700 14000
```

```boxes
title The parts of a function
row
seg func | "a function follows" | gray | 1
seg total | its name | blue | 1
seg (cups int, priceCents int) | what goes in | green | 3
seg int | what comes out | orange | 1
row
seg { return cups * priceCents } | the work. return gives the result back | purple
```

What happened at `total(2, 350)`:

```scene
title A call: go there, work, come back
m person 0,0.6 "main"
f gear 60,0.6 "total" "cups=2, price=350"
r box 100,0.6 "small" "700"
step `main` stops for a moment and hands over two values. | m>f "2, 350" blue | hi f
step `total` puts them into its own boxes `cups` and `priceCents`, and calculates. | | hi f
step `return` ends the function and brings the result back. | f>m "700" green | hi m
step `main` goes on in the same line and puts the 700 into `small`. | m>r "" gray | hi r
```

Two words that people mix up: a **parameter** is the box in the function (`cups`). An **argument** is the value that you put in (`2`). The order decides which value goes into which box.

If parameters have the same type, you may write the type once: `func total(cups, priceCents int) int`.

:::tip[First visit?]
Read [Several results](#several-results), [Errors are values](#errors-are-normal-values) and [`defer`](#defer-clean-up-later-guaranteed). Closures are the hardest part of this page. Read them, but don't worry if you need a second visit.
:::

## Why this matters

A backup tool opened a file for each customer and closed it at the end of the function. But in one of six ways through the function, it returned earlier, and the file stayed open. After some thousand customers with this special case, the limit for open files was reached. The system refused to open another one, and the backup stopped. In the middle, silently, for eleven nights.

One line would have prevented it: `defer file.Close()`. It means: "when this function ends, in whatever way, close the file". Good functions are short, do one thing, tell the truth about errors, and clean up after themselves.

## Objectives

After this page you can:

- write functions with parameters and one or several results
- return an error, and handle it in the caller
- explain why a function cannot change the caller's number
- use `defer` for cleaning up, and predict the order
- pass a function to another function, and explain a closure
- say what the call stack is, and read it in a panic

## Prerequisites

- [Decisions and loops](/programming/go/03-decisions-and-loops/)

## Mental model

```mermaid
flowchart TB
  subgraph main
    A["total(2, 350)"]
  end
  subgraph "total: its own room"
    B["cups = 2<br/>priceCents = 350"]
    C["return 700"]
  end
  A -->|copies of the values| B
  B --> C
  C -->|copy of the result| A
```

Each call gets a room of its own with its own boxes. Values are carried in as copies, and the result is carried out as a copy. When the function ends, the room is cleared. The next call gets a new one.

## In depth

### Why functions?

1. **One place.** The discount changes, you change one line.
2. **A name.** `if isOpen(hour)` says more than `if hour >= 7 && hour < 18`.
3. **Testing.** You can check a small function with ten examples. A `main` with 200 lines, you can only try out.

A good function does one thing, and its name says which. If you need the word "and" to describe it, it is often two functions.

Length alone is no reason to cut. A function that simply does one step after the other, or that is one large `switch`, may be long. If you cut it into `step1` and `step2`, each used only once, the reader only has to jump more.

### A function without a result

If nothing comes out, leave the type away:

```go title="greet/main.go"
package main

import "fmt"

func greet(name string, open bool) {
	if !open {
		fmt.Println("Sorry,", name, "- we are closed")
		return
	}
	fmt.Println("Welcome,", name)
}

func main() {
	greet("Lena", true)
	greet("Tom", false)
}
```

```text
Welcome, Lena
Sorry, Tom - we are closed
```

`return` without a value ends the function at once. At the last line, it ends by itself.

If a function promises a result, **every** way through it must end with a `return`. The compiler checks this:

```go title="missing/main.go" fails
package main

import "fmt"

func size(ml int) string {
	if ml < 200 {
		return "small"
	}
}

func main() {
	fmt.Println(size(150))
}
```

```text
# command-line-arguments
missing/main.go:9:1: missing return
```

### Several results

A Go function can give back more than one value. Then the types stand in brackets:

```go title="split/main.go"
package main

import "fmt"

func splitCents(cents int) (int, int) {
	return cents / 100, cents % 100
}

func main() {
	euros, rest := splitCents(1922)
	fmt.Println(euros, rest)

	onlyEuros, _ := splitCents(999)
	fmt.Println(onlyEuros)
}
```

```text
19 22
9
```

You must accept all results. If you do not need one, put it into `_`, the **blank identifier**. It is a box without a bottom: everything that you put in is gone.

You may pass the results on directly, `f(g())`, if they are **all** arguments of `f` and fit exactly. `f(g(), 1)` doesn't compile if `g` has several results. Then store them in variables first.

### Errors are normal values

What should a function do if it cannot do its work? In many languages, it "throws an exception", which flies through the program until somebody catches it. In Go, an error is simply **one of the results**, always the last one:

```go title="price2/main.go"
package main

import (
	"errors"
	"fmt"
)

func pricePerCup(totalCents, cups int) (int, error) {
	if cups == 0 {
		return 0, errors.New("no cups, so there is no price per cup")
	}
	return totalCents / cups, nil
}

func main() {
	price, err := pricePerCup(1050, 3)
	if err != nil {
		fmt.Println("error:", err)
		return
	}
	fmt.Println("price:", price)

	price, err = pricePerCup(1050, 0)
	if err != nil {
		fmt.Println("error:", err)
		return
	}
	fmt.Println("price:", price)
}
```

```text
price: 350
error: no cups, so there is no price per cup
```

- The type `error` is for exactly this purpose. `errors.New("...")` makes one.
- `nil` means "no error".
- **First look at `err`, then use the other value.** If there is an error, the other value is usually zero and has no meaning.

You will write `if err != nil` very often. Some people make jokes about it. But look at what you get: at each place where something can go wrong, you **see** it in the code, and you decide.

To add details, use `fmt.Errorf`. It works like `Printf`, but gives back an error:

```go title="errorf/main.go"
package main

import (
	"fmt"
	"strconv"
)

func parseCups(text string) (int, error) {
	n, err := strconv.Atoi(text)
	if err != nil {
		return 0, fmt.Errorf("reading the number of cups: %w", err)
	}
	if n < 0 {
		return 0, fmt.Errorf("cups must not be negative, got %d", n)
	}
	return n, nil
}

func main() {
	_, err := parseCups("three")
	fmt.Println(err)
	_, err = parseCups("-3")
	fmt.Println(err)
}
```

```text
reading the number of cups: strconv.Atoi: parsing "three": invalid syntax
cups must not be negative, got -3
```

`%w` puts the old error into the new one ("wrap"). So the message says what you were doing **and** what went wrong. The lesson [Errors](/programming/go/11-errors/) covers this in full.

### Copies go in

```go title="copy/main.go"
package main

import "fmt"

func addTip(cents int) {
	cents = cents + 100
	fmt.Println("inside:", cents)
}

func main() {
	bill := 700
	addTip(bill)
	fmt.Println("outside:", bill)
}
```

```text
inside: 800
outside: 700
```

`addTip` has a box of its own with the name `cents`. It got a copy of 700. When it changes its box, `bill` does not notice.

To bring a change out, **return** it: `bill = withTip(bill)`. This is the clearest way. The other way uses a pointer and comes in [lesson 8](/programming/go/08-pointers/).

:::note[Always copies, but of what?]
Some values contain a reference to other memory, for example slices and maps. Go copies them too, but the copy refers to the **same** data. It is like a copy of a key: two keys, one room. You will see it in the next lesson.
:::

### Any number of arguments

`fmt.Println` accepts as many values as you like. With three dots, your functions can do that too:

```go title="variadic/main.go"
package main

import "fmt"

func sum(values ...int) int {
	total := 0
	for _, v := range values {
		total += v
	}
	return total
}

func main() {
	fmt.Println(sum(), sum(350), sum(350, 420, 280))

	today := []int{910, 1240, 655}
	fmt.Println(sum(today...))
}
```

```text
0 350 1050
2805
```

Inside the function, `values` is a slice, a list of all the arguments. In the other direction, `today...` hands over a list that you already have. The function then gets **the same** slice, not a copy: if it changes `values[0]`, your list has changed too. (With no argument at all, `values` is `nil`, an empty list: `len` gives 0, and a loop does nothing. But `values[0]` crashes.) Only the last parameter can have the three dots.

### `defer`: clean up later, guaranteed

`defer` puts a call on a list "to do when this function ends":

```go title="defer/main.go"
package main

import "fmt"

func serve(guest string, paid bool) {
	fmt.Println("open the table for", guest)
	defer fmt.Println("clean the table of", guest)

	if !paid {
		fmt.Println(guest, "left early")
		return
	}
	fmt.Println(guest, "drinks coffee")
}

func main() {
	serve("Lena", true)
	serve("Tom", false)
}
```

```text
open the table for Lena
Lena drinks coffee
clean the table of Lena
open the table for Tom
Tom left early
clean the table of Tom
```

The table is cleaned in **both** cases. You write the cleaning directly below the opening, where you still think of it. You will see this pair all the time:

```go norun
file, err := os.Open(name)
if err != nil {
	return err
}
defer file.Close()
```

`os.Open` opens a file and gives back a value for it. Some values bring their own functions along (methods, [lesson 9](/programming/go/09-structs-and-methods/)). So `file.Close()` means "close this file".

First check the error, then `defer`. If the opening failed, there is nothing to close.

**Two rules of `defer`:**

```go title="defer2/main.go"
package main

import "fmt"

func main() {
	x := 1
	defer fmt.Println("first defer, x was", x)
	defer fmt.Println("second defer")
	x = 99
	fmt.Println("end of main, x is", x)
}
```

```text
end of main, x is 99
second defer
first defer, x was 1
```

1. **Last in, first out**, like a pile of plates. What was opened last is closed first. This is nearly always what you want.
2. **The arguments are calculated at once**, not at the end. So the first line shows 1 and not 99.

   There is a trick with this that you'll see often: `defer timed("load")()`, with two pairs of brackets. `timed("load")` runs **at once**, notes the time and returns a function. Only this returned function waits until the end, and prints how long it took. If you forget the second pair, `timed` itself runs at the end, and nobody complains.

What if you need the value of the end, for example the time that something took? Then defer a function without a name. Its content runs only at the end:

```go norun
start := time.Now()
defer func() { fmt.Println("took", time.Since(start)) }()
```

`time.Now()` is the current time, `time.Since(start)` the time that has passed since `start`. The last `()` calls the function: `defer` always wants a call.

**A trap: `defer` in a loop.** `defer` waits for the end of the **function**, not of the round. If you open 10,000 files in a loop with `defer file.Close()`, all of them stay open until the end. Put the content of the loop into a function of its own. Then each file is closed after its round.

`os.Exit` ends the program at once, and no `defer` runs. The same is true for `log.Fatal`, which prints a message and then calls `os.Exit(1)`. That is why many programs have a tiny `main` that calls a function `run` and turns its error into an exit code:

```go title="run/main.go"
package main

import (
	"errors"
	"fmt"
	"os"
)

func run() error {
	defer fmt.Println("cleaned up")
	return errors.New("the milk is empty")
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "error:", err)
		os.Exit(1)
	}
}
```

```text
cleaned up
error: the milk is empty
exit status 1
```

You will meet this pattern in nearly every good Go tool. (The last line, `exit status 1`, comes from `go run`.)

### Functions are values too

You can put a function into a variable and hand it to other functions, as you do with a number:

```go title="funcvalue/main.go"
package main

import "fmt"

func regular(cents int) int   { return cents }
func happyHour(cents int) int { return cents / 2 }

func bill(cups int, price func(int) int) int {
	return cups * price(350)
}

func main() {
	fmt.Println(bill(2, regular))
	fmt.Println(bill(2, happyHour))

	student := func(cents int) int { return cents * 80 / 100 }
	fmt.Println(bill(2, student))
}
```

```text
700
350
560
```

- `price func(int) int` is a parameter whose type is "a function that takes an `int` and gives back an `int`".
- `bill(2, regular)` hands over the function **itself**. There are no round brackets after `regular`. With brackets, you would call it and hand over the result.
- `student` is a function without a name, made on the spot. It is called a **function literal** or anonymous function.

What is it good for? `bill` knows how to count cups. It does not need to know the rules of prices. You can invent a new rule without touching `bill`. You will use this for sorting ("compare two things like this") and for web servers ("if this address is requested, do that").

A variable for a function can be empty too, then it is `nil`. **Calling it is a crash:** `invalid memory address or nil pointer dereference`. So if a function is optional, ask first: `if onClose != nil { onClose() }`.

### Closures: a function with a backpack

```guess
? A function makes a variable and ends. Its room is cleared. Can the variable live on?
- No, never
+ Yes, if another function still needs it
- Only if it is a constant
! An inner function can take variables of its surroundings along, like things in a backpack. As long as somebody holds this function, the backpack stays. Go notices this by itself and keeps the variable.
```

```go title="closure/main.go"
package main

import "fmt"

func newCounter() func() int {
	count := 0
	return func() int {
		count++
		return count
	}
}

func main() {
	harbour := newCounter()
	market := newCounter()

	fmt.Println(harbour(), harbour(), harbour())
	fmt.Println(market())
}
```

```text
1 2 3
1
```

Step by step:

1. `newCounter` makes a box `count` with 0.
2. It gives back a **function**. This function uses `count`, so it takes the box along.
3. `harbour` is now this function, with its own backpack. Each call increases the number in it.
4. `market` comes from a second call of `newCounter`. It has a **different** backpack, so it begins with 1.

```scene
title Two functions, two backpacks
h gear 10,0 "harbour()"
hb box 60,0 "count" "3"
m gear 10,1.2 "market()"
mb box 60,1.2 "count" "1"
h -- hb
m -- mb
```

A function that takes variables of its surroundings along is called a **closure**. Note that it takes the box itself and not a copy of the value. If somebody changes the box later, the closure sees it.

**An old trap that is gone.** Before Go 1.22, all rounds of a `for` loop shared one variable. Closures made in a loop then all saw the last value. Since 1.22, each round has its own variable:

(`var later [3]func()` makes three places for functions, with the numbers 0 to 2, and `later[i]` is place number `i`. [Lesson 5](/programming/go/05-slices/) is about such lists.)

```go title="loopvar/main.go"
package main

import "fmt"

func main() {
	var later [3]func()
	for i := range 3 {
		later[i] = func() { fmt.Print(i, " ") }
	}
	for _, f := range later {
		f()
	}
	fmt.Println()
}
```

```text
0 1 2
```

In old code, you will see a strange line `i := i` in loops. It was the protection against this trap. What counts is the version in `go.mod`: with a version below 1.22, the old rule is still used.

### Names for results

Results may have names. They are then variables that begin with the zero value:

```go title="named/main.go"
package main

import "fmt"

func minMax(a, b int) (low, high int) {
	if a < b {
		return a, b
	}
	return b, a
}

func main() {
	fmt.Println(minMax(7, 3))
}
```

```text
3 7
```

The names are good documentation: `(low, high int)` says more than `(int, int)`. You could even write `return` alone, and Go would take the current values of `low` and `high` (a "naked return"). Avoid this in functions of more than a few lines, because nobody sees any more what comes back.

There is one real use: a `defer` can still change a named result. The lesson about errors shows it.

### A function that calls itself

A directory contains directories, which contain directories. For such things, a function can call itself. This is **recursion**:

```go title="recursion/main.go"
package main

import "fmt"

func countdown(n int) {
	if n == 0 {
		fmt.Println("coffee!")
		return
	}
	fmt.Println(n)
	countdown(n - 1)
}

func main() {
	countdown(3)
}
```

```text
3
2
1
coffee!
```

Every recursion needs two things: a case that ends (`n == 0`), and a step that comes closer to it (`n - 1`). If the first one is missing, the rooms pile up until the memory limit is reached:

```go title="forever/main.go" norun
package main

func forever(n int) int {
	return forever(n+1) + 1
}

func main() {
	forever(0)
}
```

It ends with `runtime: goroutine stack exceeds 1000000000-byte limit` and `fatal error: stack overflow`, and then a very long list.

This is a **fatal** error: it ends the whole program, and no `recover` (see below) can catch it. So be careful with nested data from outside. A stranger can send you a list in a list in a list, a million deep. Count along, and stop early:

```go title="depth/main.go"
package main

import (
	"errors"
	"fmt"
)

// deep counts how many opening brackets stand inside each other.
func deep(s string, depth int) (int, error) {
	if depth > 100 {
		return 0, errors.New("nested too deeply")
	}
	if s == "" || s[0] != '[' {
		return depth, nil
	}
	return deep(s[1:], depth+1)
}

func main() {
	fmt.Println(deep("[[[", 0))
	long := ""
	for range 5000 {
		long += "["
	}
	fmt.Println(deep(long, 0))
}
```

```text
3 <nil>
0 nested too deeply
```

New signs, which lessons 5 and 7 explain: `s[0]` is the first sign of the text, `'['` in single quotes is one single sign, and `s[1:]` is the text without its first sign.

A function that lives in a variable can't simply call itself. `sum := func(n int) int { ... sum(n-1) }` gives `undefined: sum`, because the name exists only after the whole line. Make the variable first, then fill it:

```go title="self/main.go"
package main

import "fmt"

func main() {
	var sum func(int) int
	sum = func(n int) int {
		if n == 0 {
			return 0
		}
		return n + sum(n-1)
	}
	fmt.Println(sum(4))
}
```

```text
10
```

### The call stack

While `main` waits for `serve`, and `serve` waits for `Println`, Go must remember where to go back to. It keeps the rooms on a pile, the **call stack**. When a program crashes, it shows this pile:

```go title="stack/main.go" fails
package main

import "fmt"

func perCup(total, cups int) int {
	return total / cups
}

func report(total int) {
	fmt.Println(perCup(total, 0))
}

func main() {
	report(700)
}
```

```text title="Example run"
panic: runtime error: integer divide by zero

goroutine 1 [running]:
main.perCup(...)
	/home/mira/code/stack/main.go:6
main.report(0x26c0de1081e0?)
	/home/mira/code/stack/main.go:10 +0xa
main.main()
	/home/mira/code/stack/main.go:14 +0x18
exit status 2
```

How to read it:

1. The first line says **what** happened: a division by zero.
2. The list below begins with the **innermost** function. So `perCup` was running, called by `report`, called by `main`.
3. Below each function is the file with the line. The first line that belongs to **your** code is the place to look at first.
4. `goroutine 1 [running]` is the main strand of the program (more in lesson 20). `+0x18` is a place inside the compiled function. You can ignore both.
5. In the brackets, you may see the arguments in hexadecimal. A `?` behind a number means "maybe not correct any more", and `...` means "unknown". Both happen because Go has optimized the call. So trust the line numbers more than these values.

Read the stack from top to bottom: "where did it crash, and how did we get there?"

```scene
title The pile grows with each call
m box 12,2 "main" "waits"
r box 45,2 "report" "waits"
p box 78,2 "perCup" "is running"
step The program starts. Only main is on the pile. | | hi m
step main calls report and waits for it. | m>r "report(700)" blue | hi r
step report calls perCup and waits. Now three are on the pile. | r>p "perCup(700, 0)" blue | hi p
step perCup divides by zero. Go prints the pile, the newest first: perCup, report, main. | p>r "panic" red; r>m "panic" red | hi p
```

One more word to a special name that has nothing to do with the stack: `init`. A function `init()` runs automatically before `main`. Use it rarely, because hidden work at the start is hard to test.

## Worked example: one place for the bill

You turn the bill of lesson 2 into functions. There should be one place for each rule.

**Step 1: write down the questions, each with a name.** What is the discount? What is the tax? How does an amount look for people?

**Step 2: a function for each, and one that joins them:**

```go title="bill3/main.go"
package main

import (
	"errors"
	"fmt"
	"os"
)

const (
	discountPercent = 15
	taxPercent      = 13
)

// percentOf returns the given percent of cents, rounded to whole cents.
func percentOf(cents, percent int) int {
	return (cents*percent + 50) / 100
}

// format turns 1922 into "19.22".
func format(cents int) string {
	return fmt.Sprintf("%d.%02d", cents/100, cents%100)
}

// total returns what the guest pays for the given item prices.
func total(itemCents ...int) (int, error) {
	if len(itemCents) == 0 {
		return 0, errors.New("the order is empty")
	}
	sum := 0
	for _, c := range itemCents {
		if c < 0 {
			return 0, fmt.Errorf("negative price: %d", c)
		}
		sum += c
	}
	net := sum - percentOf(sum, discountPercent)
	return net + percentOf(net, taxPercent), nil
}

func run() error {
	t, err := total(350, 350, 350, 420, 420)
	if err != nil {
		return fmt.Errorf("calculating the bill: %w", err)
	}
	fmt.Println("Total:", format(t))

	_, err = total()
	return err
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "error:", err)
		os.Exit(1)
	}
}
```

```text
Total: 18.15
error: the order is empty
exit status 1
```

**Step 3: look at what you have won.**

- The second call, `total()` without items, is there to see the error on its way: from `total` through `run` to `main`.
- Mira's 15 percent stand in **one** line.
- `percentOf` rounds correctly, and everybody who uses it does too.
- `total` does not print. It calculates and returns. So the web shop, the report and the cash desk can all use it. **Functions that calculate should not print.** This is the most useful habit on this page.
- The comment above a function starts with its name. `go doc` shows it as documentation.

**Step 4: the check by hand.** 1890 minus 15 percent (283.5, rounded 284) is 1606. 13 percent of it is 208.78, rounded 209. Together 1815. It is right.

## Demo lab: the size tool gets parts

Time: 25 minutes. You take apart the tool `size` and make it accept several values.

1. Write it new, in functions:

   ```bash
   mkdir -p ~/code/size && cd ~/code/size
   [ -f go.mod ] || go mod init example.com/size
   ```

   ```go title="size/main.go"
   package main

   import (
   	"errors"
   	"fmt"
   	"os"
   	"strconv"
   )

   // human returns bytes as text with a fitting unit, such as "2.2 MiB".
   func human(bytes int64) string {
   	value := float64(bytes)
   	unit := "B"
   	for _, next := range []string{"KiB", "MiB", "GiB", "TiB"} {
   		if value < 1024 {
   			break
   		}
   		value /= 1024
   		unit = next
   	}
   	return fmt.Sprintf("%.1f %s", value, unit)
   }

   func parse(text string) (int64, error) {
   	n, err := strconv.ParseInt(text, 10, 64)
   	if err != nil {
   		return 0, err
   	}
   	if n < 0 {
   		return 0, errors.New("a size cannot be negative")
   	}
   	return n, nil
   }

   func run(args []string) error {
   	if len(args) == 0 {
   		return errors.New("usage: size BYTES...")
   	}
   	for _, arg := range args {
   		n, err := parse(arg)
   		if err != nil {
   			return fmt.Errorf("argument %q: %w", arg, err)
   		}
   		fmt.Println(human(n))
   	}
   	return nil
   }

   func main() {
   	if err := run(os.Args[1:]); err != nil {
   		fmt.Fprintln(os.Stderr, "size:", err)
   		os.Exit(1)
   	}
   }
   ```

   (Without an argument, the tool now ends with 1 and no longer with 2, because `main` treats all errors alike. If a script must tell the two apart, check the arguments in `main` and end with 2 there.)

   `os.Args[1:]` means "everything from position 1 on", so all arguments without the name of the program. The next lesson explains this cut.

2. Try it:

   ```bash
   go build -o size .
   ./size 1023 1024 2350990
   ./size 10 -5 20
   ./size
   ```

   ```text
   1023.0 B
   1.0 KiB
   2.2 MiB
   10.0 B
   size: argument "-5": a size cannot be negative
   size: usage: size BYTES...
   ```

3. In the second call, 10 was printed, but 20 was not. The program stops at the first error. Is this good? For a tool that shows sizes, one could also go on and report the bad ones at the end. For a tool that deletes things, stopping is right. It is a decision, and now it stands in one place, in `run`.

4. Look at the documentation of your own function:

   ```bash
   go doc -u -cmd . human
   ```

   ```text
   package main // import "example.com/size"

   func human(bytes int64) string
       human returns bytes as text with a fitting unit, such as "2.2 MiB".
   ```

   `-u` also shows names with a small letter, and `-cmd` is needed because the package is a program and not a library.

## Exercises

**Recall**

1. What is the difference between a parameter and an argument?
2. In which order do three `defer` calls run?
3. Which result is the error, by convention, and what does `nil` mean there?

**Apply**

4. Write `func isOpen(hour int) bool` for the opening hours from 7 to 18. Use it for the hours 6, 7, 17 and 18.
5. Write `func divide(a, b float64) (float64, error)`. It should give an error for a division by zero.
6. Write `func repeat(n int, f func(int))` that calls `f` with 0, 1, ... up to n-1. Use it to print the squares of the numbers from 0 to 4.

**Troubleshoot**

7. `func reset(count int) { count = 0 }` has no effect. Why, and what are two ways to repair it?
8. A program opens 5,000 files in a loop, each with `defer f.Close()`. On a server with a limit of 4,096 open files, it fails with `too many open files`. Explain it and repair it.
9. `defer fmt.Println("took", time.Since(start))` always shows about 0 seconds. Why?

**Design**

10. A function `calculateAndPrintAndSave` has 80 lines. How do you take it apart?
11. When should a function return an error, and when should it only print a message?
12. A function has seven parameters of the type `string`. What can go wrong, and what would you do?

<details>
<summary>Solutions</summary>

1. The parameter is the box in the function. The argument is the value that the caller puts in.
2. The last one first.
3. The last result. `nil` means that there was no error.
4. `func isOpen(hour int) bool { return hour >= 7 && hour < 18 }`. The results are false, true, true, false. No `if` is needed: the comparison is already a `bool`.
5. `if b == 0 { return 0, errors.New("division by zero") }`, then `return a / b, nil`.
6. For example:

    ```go
    package main

    import "fmt"

    func repeat(n int, f func(int)) {
    	for i := range n {
    		f(i)
    	}
    }

    func main() {
    	repeat(5, func(i int) { fmt.Print(i*i, " ") })
    	fmt.Println()
    }
    ```

    ```text
    0 1 4 9 16
    ```

7. `count` is a copy. Return the new value (`count = reset()`), or use a pointer, which is the topic of lesson 8.
8. `defer` runs at the end of the function, not of the round. Move the work for one file into a function of its own with its own `defer`.
9. The arguments of a deferred call are calculated at once, so directly after the start. Use a function without a name: `defer func() { fmt.Println("took", time.Since(start)) }()`. Its content runs at the end.
10. One function calculates and returns a value. One turns it into text. One saves it. A small function calls all three. Then you can test the first two without files and without a screen.
11. A function that others use returns the error, because only the caller knows what to do: try again, stop, or go on. Printing is the job of `main` or of the outermost part.
12. Two arguments can be swapped, and the compiler does not notice, because all are texts. Use your own types, or a struct with names for the fields (lesson 9).

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/04-functions/break.sh`. It makes `~/code/broken04`.

**What Lena reports:** "The program reads three orders and prints the price of each one. One order is broken, and I would expect an error. Instead, it simply counts it as zero. And 'finished' appears before the orders."

It should print `order 1: 700`, then an error for order 2 on the error output, and end with exit code 1. `finished` should always be the last line of the normal output.

<details>
<summary>Solution</summary>

1. In `orderTotal`, the error of `strconv.Atoi` goes into `_`. So the text `x2` becomes 0 without a word. Take it as `err`, and return it with `fmt.Errorf("order %q: %w", text, err)`. For this, the function needs a second result of the type `error`.
2. In `main`, `fmt.Println("finished")` stands at the beginning, with a comment that it should run at the end. It needs `defer`. But then `os.Exit(1)` would skip it. So move the work into a function `run() error` with the `defer` in it, and call `os.Exit` only in `main`.

An error in `_` is one of the most frequent real mistakes. Tools such as `errcheck` search for it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `func f(a, b int) (int, error)` give back?
- One number
+ A number and an error
- A list
! Several results stand in brackets.

? A function changes its parameter `n int`. What happens to the caller's variable?
+ Nothing
- It changes too
- The compiler refuses
! The function has a copy.

? Which word makes a call run when the function ends? Type it.
= defer
! It also runs after an early `return`, and even after a panic.

? `defer print("a")`, then `defer print("b")`. What appears at the end?
- ab
+ ba
- Only b
! Last in, first out.

? What do you check first after `x, err := f()`?
- If x is zero
+ If `err` is not `nil`
- The type of x
! With an error, the other value usually has no meaning.

? What does `_` do in `n, _ := f()`?
- It keeps the value for later
+ It throws the second result away
- It checks the second result
! Be careful when the second result is an error.

? What is a closure?
- A function that closes files
+ A function that takes variables of its surroundings along
- A function without parameters
! It keeps the variable itself, not a copy of its value.

? Which deferred calls run after `os.Exit(1)`?
- All
- Only the last one
+ None
! That is why many programs put their work into `run() error`.

? In a panic message, the list of functions begins with ...
- `main`
+ the function where it crashed
- the longest function
! Below it is the function that called it, and so on.

? How do you hand over the slice `today` to `func sum(values ...int)`?
- `sum(today)`
+ `sum(today...)`
- `sum(...today)`
! The dots after the name take the slice apart.
```

## Common mistakes

- **Throwing errors away with `_`.** The program goes on with a zero and does nonsense later, somewhere else.
- **`defer` before the error check.** If `os.Open` failed, there is no file to close.
- **`defer` in a loop.** Everything stays open until the function ends.
- **Functions that calculate and print at once.** Nobody else can use them, and they are hard to test.
- **`bill(2, regular())`** in place of `bill(2, regular)`: the brackets call the function.
- **A naked `return` in a long function.** The reader must search for what comes back.

## In production

- **`main` stays tiny.** It calls `run`, prints the error and sets the exit code. All real work can then be tested.
- **Messages with a path.** `starting server: reading config: open app.yaml: no such file or directory` is a chain of `%w`. One line tells the whole story.
- **A panic in a server** should not end the whole process because of one bad request. Web servers in Go catch it per request. More in [HTTP servers](/programming/go/30-http-servers/).
- **Leaks of open files** are usually a missing `defer`. `ls /proc/PID/fd | wc -l` shows the number of open files of a process.

## The same idea in other languages

- **[Python](/programming/python/08-functions/):** a function can return several values too. But errors are exceptions: they jump out of the function by themselves, up to the next `except`. In Go, you see each possible error in the code.
- **[Rust](/programming/rust/04-functions/):** a function returns a `Result`, which is **either** a value **or** an error. The sign `?` after a call means "if it is an error, return it". It is Go's `if err != nil { return err }` in one letter.
- **`defer`:** Python uses `with open(...) as f:` for the same purpose. In Rust, a file closes itself when its variable ends.
- **Closures** exist in all three, and also in JavaScript.

## Oral questions

1. *How does Go handle errors, and what do you think about it?* Strong answer: value as the last result, checked at once, wrapped with details, visible in the code, more lines as the price. ([Errors](#errors-are-normal-values))
2. *Explain `defer` with its two rules.* Strong answer: end of the function, last in first out, arguments at once, not in loops, not after `os.Exit`. ([defer](#defer-clean-up-later-guaranteed))
3. *Why can a function not change my `int`?* Strong answer: it gets a copy, return the new value or use a pointer. ([Copies](#copies-go-in))
4. *What is a closure? Give a use for it.* Strong answer: function plus captured variables, a counter or a price rule, each call of the maker gives a new set. ([Closures](#closures-a-function-with-a-backpack))
5. *A program panics. How do you read the output?* Strong answer: first line what, then the innermost function, first line of your own code, then who called it. ([The call stack](#the-call-stack))

## Cheat sheet

| Task | Code |
| --- | --- |
| Function with a result | `func f(a, b int) int { return a + b }` |
| With an error | `func f() (int, error) { return 0, errors.New("...") }` |
| Handle it | `v, err := f(); if err != nil { return err }` |
| Add details | `fmt.Errorf("reading %s: %w", name, err)` |
| Ignore a result | `v, _ := f()` |
| Clean up | `defer file.Close()` |
| At the end, with fresh values | `defer func() { ... }()` |
| Any number of arguments | `func f(v ...int)`, call with `f(list...)` |
| Function as a parameter | `func each(f func(int) bool)` |
| Without a name | `double := func(n int) int { return n * 2 }` |

## Primary sources

- [Language specification: function declarations](https://go.dev/ref/spec#Function_declarations), [defer](https://go.dev/ref/spec#Defer_statements)
- [Effective Go: functions](https://go.dev/doc/effective_go#functions)
- [The Go blog: Defer, Panic, and Recover](https://go.dev/blog/defer-panic-and-recover)
- [The Go blog: Fixing For Loops in Go 1.22](https://go.dev/blog/loopvar-preview)

```next
Each rule has one place and a name, errors tell what happened, and tables get cleaned even if the guest runs away.
Now Mira hands you the orders of one day. There are 412 of them. You begin: `order1 := 350`, `order2 := 420`, `order3` ... Something tells you that this is not how it is done.
/programming/go/05-slices/ | Slices: lists that grow
```
