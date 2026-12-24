---
title: Values and types
description: Variables, numbers, text, true and false, constants, zero values and conversions, and why Go never mixes them by itself.
sidebar:
  label: Values and types
  order: 2
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
Your program runs in all four branches. The screens greet the guests, and everybody is happy for one day.
Then the web shop sells its first coffee: 3.50. Ten of them should cost 35. Your program adds up a day with 1,000 sales of 0.10 each, and the screen says 99.9999999999986.
Mira looks at the number for a long time. "Where is the rest of my money?" It is a very old question, and it has a very exact answer.
```

```guess
? What does Go print for `7 / 2`?
- 3.5
+ 3
- An error
! Both numbers are whole numbers, so the result is a whole number too. The rest is cut off, not rounded. In Go, the **type** of the values decides what an operation does. That is the topic of this page.
```

## The basics first

A program needs to remember things: a price, a name, whether the shop is open. For this, it has **variables**. A variable is a box with a label. You put a value into it, and later you use the label to get it back.

```go title="price/main.go"
package main

import "fmt"

func main() {
	branch := "harbour"
	cups := 3
	price := 3.5
	open := true

	fmt.Println(branch, cups, price, open)

	cups = cups + 1
	fmt.Println("Now it is", cups)
}
```

```text
harbour 3 3.5 true
Now it is 4
```

Read `branch := "harbour"` like this: "make a new box with the label `branch`, and put this text in". The sign `:=` makes the box. Later, `cups = cups + 1` has only `=`. The box is there already, so this only changes its content.

`cups = cups + 1` is not mathematics. It is an instruction: first calculate the right side (3 + 1), then put the result into the box on the left.

**Each box takes only one kind of thing.** This kind is called the **type**. Go sees the first value and decides the type:

```boxes
title Four boxes, four types
row
seg branch | string: text | blue
seg cups | int: whole number | green
seg price | float64: number with a point | orange
seg open | bool: true or false | purple
```

The type of a box never changes. If you try it, the program is not even built:

```go title="wrongtype/main.go" fails
package main

import "fmt"

func main() {
	cups := 3
	cups = "three"
	fmt.Println(cups)
}
```

```text
# command-line-arguments
wrongtype/main.go:7:9: cannot use "three" (untyped string constant) as int value in assignment
```

Think of the drawer for spoons in a kitchen. You can put other spoons in. A pan does not fit. This feels like a limit, but it is a promise: whoever opens this drawer will always find a spoon.

:::tip[First visit?]
Read [Make a variable](#make-a-variable), [Whole numbers](#whole-numbers), [Numbers with a point](#numbers-with-a-point-and-why-money-is-different) and [Print with a pattern](#print-with-a-pattern-printf). Bits, constants without a type and overflow can wait.
:::

## Why this matters

In 1996, the first Ariane 5 rocket was lost about 40 seconds after its start. A program had put a large number into a box that was made for small ones. The number did not fit, the computer reported an error, and the rocket turned away.

In daily work, the damage is smaller and the reason is the same. A counter becomes negative after two billion requests. A price is one cent wrong. A size in megabytes is added to one in bytes. Go stops many of these mistakes at build time, if you use types as they are meant.

## Objectives

After this page you can:

- make variables in the three usual ways, and say when each one fits
- choose the right number type, and say what happens when a number is too large
- explain why `0.1 + 0.2` is not `0.3`, and store money correctly
- convert between types, and read numbers from text
- name the zero value of each basic type
- print values in a clean table with `Printf`

## Prerequisites

- [Your first Go program](/programming/go/01-first-program/)

## Mental model

```mermaid
flowchart LR
  A["cups := 3"] --> B[Name: cups]
  A --> C[Type: int]
  A --> D[Value: 3]
  B -->|fixed| E[Used in the code]
  C -->|fixed| F[Decides what is allowed<br/>and how much memory]
  D -->|may change| G[Lies in memory]
```

Every variable has a name, a type and a value. Name and type are fixed when you write the program. Only the value changes while it runs.

## In depth

### Make a variable

| You write | Meaning | When |
| --- | --- | --- |
| `cups := 3` | New box, type from the value | Nearly always inside a function |
| `var cups int` | New box of the type `int`, with the value 0 | You have no first value yet |
| `var cups int = 3` | Type and value both written | Rare. Only if the type should not be the automatic one |
| `cups = 4` | Change the content of an existing box | After it was made |

`:=` works only inside functions. Outside of them, you write `var`:

```go title="variables/main.go"
package main

import "fmt"

var shopName = "Blue Cup" // visible in all functions of this package

func main() {
	var guests int
	fmt.Println("Before opening:", guests)

	guests = 12
	table, seats := "window", 4 // two boxes in one line

	fmt.Println(shopName, guests, table, seats)
}
```

```text
Before opening: 0
Blue Cup 12 window 4
```

Two rules that you will meet on the first day:

**1. A variable inside a function must be used.** Otherwise, the build fails:

```go title="unused/main.go" fails
package main

func main() {
	cups := 3
}
```

```text
# command-line-arguments
unused/main.go:4:2: declared and not used: cups
```

It often finds a real mistake: you calculated something and then used the wrong name.

"Used" means **read**. `n = 2` alone doesn't count, that only writes. Parameters, constants and variables outside of functions may stay unused, because others might need them.

**2. `:=` needs at least one new name.** If all names exist already, use `=`:

```go title="twice/main.go" fails
package main

import "fmt"

func main() {
	cups := 3
	cups := 4
	fmt.Println(cups)
}
```

```text
# command-line-arguments
twice/main.go:7:7: no new variables on left side of :=
```

With one new name, the others are only given a new value. So this makes **one** variable `err`, not two:

```go norun
a, err := strconv.Atoi("4")
b, err := strconv.Atoi("5") // b is new, err is the same as above
```

**Names.** Go people write `orderCount`, not `order_count`. Abbreviations keep one size: `userID`, `httpURL`, `ServeHTTP`, not `userId` or `getHttpUrl`. At the beginning of a small name, the whole abbreviation is small: `urlPath`, `idList`. Short names are fine if they are used only for a few lines (`i`, `n`). The longer the way between making and using, the clearer the name should be. A name must not start with a digit, and words such as `func` or `if` are taken.

A name may contain letters, digits and `_`. The letters may come from any language, so `größe` is allowed. A minus is not: `web-port` means "`web` minus `port`".

### Zero values: no box is ever empty

What is in a box if you don't put anything in? In some languages, it is rubbish that was left in memory. In Go, there is a fixed answer for each type, the **zero value**:

```go title="zero/main.go"
package main

import "fmt"

func main() {
	var number int
	var price float64
	var name string
	var open bool

	fmt.Printf("%d %g %q %t\n", number, price, name, open)
}
```

```text
0 0 "" false
```

`%q` prints text with quotes, so that you can see the empty text `""`. The other signs are explained [below](#print-with-a-pattern-printf).

| Type | Zero value |
| --- | --- |
| All numbers | `0` |
| `string` | `""`, a text with no letters |
| `bool` | `false` |

This is useful. A counter can start without preparation. But be careful: from the value alone, you cannot see the difference between "zero cups sold" and "nobody has entered a number". You will learn an answer in the lesson about [pointers](/programming/go/08-pointers/).

### Whole numbers

For whole numbers, take `int`. It is right in nine of ten cases.

```go title="ints/main.go"
package main

import "fmt"

func main() {
	fmt.Println(7+2, 7-2, 7*2)
	fmt.Println(7/2, 7%2)
	fmt.Println(-7/2, -7%2)

	minutes := 135
	fmt.Println(minutes/60, "hours and", minutes%60, "minutes")
}
```

```text
9 5 14
3 1
-3 -1
2 hours and 15 minutes
```

- `/` between whole numbers cuts off everything behind the point.
- `%` is the **remainder**: what is left over. 7 divided by 2 is 3, and 1 is left.
- Together they split a number into parts, such as minutes into hours and minutes.
- As in school, `*`, `/` and `%` come before `+` and `-`. Among themselves, they go from left to right: `s%3600/60` first takes the remainder. Brackets change the order.
- For negative numbers, Go cuts towards zero: `-7/2` is `-3`, not `-4`. Python would say `-4`.

Changing a value based on itself is so common that there are short forms:

| Short | Long |
| --- | --- |
| `cups += 5` | `cups = cups + 5` |
| `cups -= 2`, `cups *= 3`, `cups /= 4` | the same with other operations |
| `cups++` | `cups = cups + 1` |
| `cups--` | `cups = cups - 1` |

`cups++` is an instruction of its own in Go. You cannot write it inside another calculation.

**Different sizes.** Memory consists of **bytes**, and each byte has 8 **bits**, tiny switches that are on or off. More switches can show more different numbers. So there are whole numbers in several sizes:

| Type | Bits | From | To |
| --- | --- | --- | --- |
| `int8` | 8 | -128 | 127 |
| `int16` | 16 | -32,768 | 32,767 |
| `int32`, also called `rune` | 32 | about -2.1 billion | about 2.1 billion |
| `int64` | 64 | about -9.2 quintillion (a 9 with 18 digits behind it) | about 9.2 quintillion |
| `uint8`, also called `byte` | 8 | 0 | 255 |
| `uint16` | 16 | 0 | 65,535 |
| `uint32` | 32 | 0 | about 4.3 billion |
| `uint64` | 64 | 0 | about 18.4 quintillion |
| `uint` | 64 on today's servers | 0 | like `uint64` |
| `int` | 64 on today's servers (32 on old 32-bit computers) | as `int64` | as `int64` |

The `u` stands for "unsigned": without a minus sign. A `uint16` has exactly the size of a network port. `byte` is what files and network connections consist of. Use the special sizes when something outside gives you a fixed format. Otherwise, use `int`.

Don't take `uint` only because a number "can never be negative". `stock - 1` with a stock of 0 becomes a gigantic number, as you will see now.

**When the box is too small.** This is called an **overflow**:

```go title="overflow/main.go"
package main

import "fmt"

func main() {
	var small uint8 = 255
	small++
	fmt.Println(small)

	var stock uint = 0
	stock--
	fmt.Println(stock)

	var counter int32 = 2147483647
	counter++
	fmt.Println(counter)
}
```

```text
0
18446744073709551615
-2147483648
```

```scene
title An old car: after 999 comes 000
a gear 5,0.6 "254"
b gear 50,0.6 "255" "all switches on"
c gear 95,0.6 "0" "all switches off"
step A `uint8` has eight switches. With 255, all of them are on. | a>b "+1" blue | hi b
step One more? There is no ninth switch. All go to zero, and nobody tells you. | b>c "+1" red | hi c
```

There is **no error and no message**. The program goes on with a wrong number. With `int`, this is nearly impossible in practice: at one million steps per second, it would take about 290,000 years.

If the compiler can see the problem in advance, it refuses: `var x uint8 = 300` does not build.

### Numbers with a point, and why money is different

`float64` is for numbers with a point. "Float" comes from "floating point": the point can move, so the same box holds very large and very small numbers.

```go title="floats/main.go"
package main

import "fmt"

func main() {
	fmt.Println(7.0 / 2.0)

	a := 0.1
	b := 0.2
	fmt.Println(a + b)
	fmt.Println(a+b == 0.3)

	total := 0.0
	for range 1000 {
		total += 0.10
	}
	fmt.Println(total)
}
```

```text
3.5
0.30000000000000004
false
99.9999999999986
```

(`for range 1000 { ... }` does the block 1,000 times. The next lesson explains it. `==` asks "are these equal?".)

There is the missing money of the story. Why?

Imagine that you may write numbers only with ten digits. How do you write one third? 0.3333333333. This is close, but not exact. Three times this number is 0.9999999999 and not 1.

The computer has the same problem, but with **other numbers**. It counts with twos and not with tens. It can write a half, a quarter and an eighth exactly. But **one tenth** has no end for it, as one third has no end for us. So 0.1 is stored as a number that is very, very close to 0.1. After a thousand additions, the tiny mistakes become visible.

This is not a mistake in Go. Every language does it, because the processor does it.

**Two rules follow:**

1. **Never compare floats with `==`.** Ask if they are close enough: `math.Abs(a-b) < 0.000001`. `math.Abs` removes a minus sign.
2. **Never store money in a float.** Store the smallest unit as a whole number:

```go title="money/main.go"
package main

import "fmt"

func main() {
	priceCents := 350
	total := 0
	for range 1000 {
		total += priceCents
	}
	fmt.Printf("%d.%02d\n", total/100, total%100)
}
```

```text
3500.00
```

The whole program calculates in cents. Only at the very end, for people, you set a point. `total/100` gives the part before it, `total%100` the cents. `%02d` means "at least two digits, filled up with a zero", so that 5 cents become `05`.

Floats are right for everything that is measured: temperature, load, percent, distances. There, the tenth digit does not matter.

`float32` exists too. It needs half the memory and has only about seven correct digits. From 16,777,216 on, it can't even count any more: adding 1 changes nothing. (`float64` reaches 9 quadrillion.) So count with whole numbers, never with a float. Use `float64` unless you store millions of values.

**Very special floats.** A float divided by zero gives no error. It gives `+Inf` (infinite) or `NaN` ("not a number"):

```go title="inf/main.go"
package main

import (
	"fmt"
	"math"
)

func main() {
	zero := 0.0
	fmt.Println(1/zero, zero/zero)
	nan := math.NaN()
	fmt.Println(nan == nan)
}
```

```text
+Inf NaN
false
```

`NaN` is not equal to anything, not even to itself. You meet it in monitoring when a rate is calculated from 0 requests. With whole numbers it is different: dividing by zero stops the program with a **panic**. You will meet a panic in the lab below, and this one in lesson 4.

### Text: `string`

```go title="text/main.go"
package main

import "fmt"

func main() {
	first := "Blue"
	second := "Cup"
	name := first + " " + second
	fmt.Println(name, len(name))

	path := `C:\tills\new`
	fmt.Println(path)

	fmt.Println("line one\nline two\twith a tab, and a \"quote\"")
}
```

```text
Blue Cup 8
C:\tills\new
line one
line two	with a tab, and a "quote"
```

- `+` joins texts. It does not add a space by itself.
- `len` gives the length in **bytes**. For simple English text, this is the number of letters. For `é` or an emoji, it is more. The lesson [Strings](/programming/go/07-strings/) explains why.
- With normal quotes `"`, the backslash is special: `\n` is a new line, `\t` a tab, `\"` a quote, `\\` a backslash.
- With backquotes `` ` ``, everything stays as it is, even over several lines. This is good for paths, patterns and pieces of configuration.

A text cannot be changed in place. `name = name + "!"` makes a **new** text and puts it into the box.

### True and false: `bool`

A `bool` has only two values. Usually it comes from a comparison:

```go title="bools/main.go"
package main

import "fmt"

func main() {
	guests, seats := 17, 24

	fmt.Println(guests < seats, guests == seats, guests != seats)

	raining := false
	fmt.Println(guests < seats && !raining)
	fmt.Println(guests > seats || raining)
}
```

```text
true false true
true
false
```

| Sign | Meaning | | Sign | Meaning |
| --- | --- | --- | --- | --- |
| `==` | equal | | `&&` | and: both must be true |
| `!=` | not equal | | `\|\|` | or: at least one must be true |
| `<`, `<=` | smaller, smaller or equal | | `!` | not: turns true into false |
| `>`, `>=` | larger, larger or equal | | | |

`=` puts something into a box. `==` asks a question. In Go, the compiler catches it if you mix them up.

Go stops as early as it can. In `a && b`, if `a` is false, `b` is not looked at any more. This is called **short-circuit**, and it lets you write `seats != 0 && guests/seats > 2` without a division by zero.

If both stand in one line, `&&` comes first, like times before plus: `a || b && c` means `a || (b && c)`. Write the brackets anyway. Then nobody has to know.

### Go never mixes types by itself

```go title="mix/main.go" fails
package main

import "fmt"

func main() {
	cups := 3
	price := 3.5
	fmt.Println(cups * price)
}
```

```text
# command-line-arguments
mix/main.go:8:14: invalid operation: cups * price (mismatched types int and float64)
```

"Mismatched types" means: these two do not fit together. Many languages would silently convert one of them. Go wants you to say which way you mean it. A **conversion** looks like a function call with the name of the type:

```go title="convert/main.go"
package main

import (
	"fmt"
	"math"
)

func main() {
	cups := 3
	price := 3.5

	fmt.Println(float64(cups) * price)
	fmt.Println(cups * int(price))

	exact := 3.99
	fmt.Println(int(exact), int(-exact))
	fmt.Println(math.Round(exact), int(math.Round(exact)))

	big := 300
	fmt.Println(uint8(big))
}
```

```text
10.5
9
3 -3
4 4
44
```

Three things to see here:

1. `float64(cups) * price` gives 10.5. `cups * int(price)` gives 9. The place of the conversion changes the result.
2. `int(exact)` is 3. It cuts off, it does not round. Use `math.Round` before, if you want to round (2.5 gives 3). `math.Floor` always goes down (-2.5 gives -3), `math.Ceil` always up.
3. `uint8(big)` is 44. The number does not fit, the upper bits are cut off, and **there is no error**. Before a conversion into a smaller type, check the size yourself. With a decimal number that is much too large, or with the result of 0/0, `int(x)` gives **some** number, and which one depends on the processor.

With a constant, the compiler does see the loss. `int(3.99)` or `uint8(300)`, written directly, does not build: `cannot convert 3.99 (untyped float constant) to type int`. With a variable, it cannot know the value in advance, so it trusts you.

### Numbers from text, and text from numbers

Everything that comes from outside is text: arguments, files, answers from the network. `"42"` is not 42. The package `strconv` ("string conversion") translates:

```go title="parse/main.go"
package main

import (
	"fmt"
	"strconv"
)

func main() {
	n, err := strconv.Atoi("42")
	fmt.Println(n+1, err)

	n, err = strconv.Atoi("42 cups")
	fmt.Println(n, err)

	text := strconv.Itoa(42)
	fmt.Println(text + "!")

	fmt.Println(string(rune(42)))
}
```

```text
43 <nil>
0 strconv.Atoi: parsing "42 cups": invalid syntax
42!
*
```

`Atoi` gives back **two** values: the number, and an error. If everything went well, the error is `nil`, which means "nothing". If not, it says what was wrong, and you must not use the number: it is 0 if the text is no number, and the largest or smallest possible `int` if the number does not fit. You will see this pair of value and error everywhere in Go. The names are old: "ASCII to integer" and back.

You can also ask **what kind** of error it was. The package has two fixed ones: `errors.Is(err, strconv.ErrSyntax)` means "that's no number", and `errors.Is(err, strconv.ErrRange)` means "a number, but it doesn't fit into the type". (How `errors.Is` works comes in [Errors](/programming/go/11-errors/).)

| From | To | Use |
| --- | --- | --- |
| `string` | `int` | `strconv.Atoi(s)` |
| `string` | `int64` | `strconv.ParseInt(s, 10, 64)`: number system 10, at most 64 bits. With 16 it reads `ff`, and with **0** it looks at the beginning of the text itself: `0xff`, `0b101`, `0o755`. The way back: `strconv.FormatInt(10, 2)` gives `1010` |
| `string` | `float64` | `strconv.ParseFloat(s, 64)`: 64 bits, so a `float64` |
| `string` | `bool` | `strconv.ParseBool(s)`: understands `true`, `false`, `1`, `0`, `t`, `f` |
| `int` | `string` | `strconv.Itoa(n)`, or `fmt.Sprint(n)`: like `Println`, but it gives back the text and prints nothing |

The last line of the program is a trap. `string(rune(42))` does not give `"42"`. It gives the character with the number 42, a star.

### Constants

A **constant** is a value that never changes, and that is known **while the program is being built**: a number, a text, another constant, or a calculation with them. `const start = time.Now()` is not possible, because the time is known only when the program runs. The compiler guards it:

```go title="constants/main.go"
package main

import "fmt"

const (
	maxGuests = 24
	taxRate   = 0.13
)

const (
	small = iota + 1
	medium
	large
)

func main() {
	fmt.Println(maxGuests, taxRate)
	fmt.Println(small, medium, large)

	const kib = 1024
	fmt.Println(5 * kib * kib)
}
```

```text
24 0.13
1 2 3
5242880
```

- With a name in place of a number, the reader knows what 24 means, and you change it in one place.
- `iota` counts the lines in a `const` block, beginning with 0. Lines without a value repeat the formula of the line before. So `small` is 1, `medium` 2, `large` 3. This is how Go makes lists of fixed choices.

**The trap: `iota` counts lines, and lines move.** Suppose you store these numbers in a file or a database:

```go title="shifted/main.go"
package main

import "fmt"

const ( // last year
	waiting = iota
	brewing
	done
)

const ( // this year: somebody sorted "paused" in
	newWaiting = iota
	newBrewing
	newPaused
	newDone
)

func main() {
	stored := done // an old order in the file: 2
	fmt.Println("stored:", stored)
	fmt.Println("read as paused:", stored == newPaused)
	fmt.Println("read as done:", stored == newDone)
}
```

```text
stored: 2
read as paused: true
read as done: false
```

All finished orders of last year are suddenly "paused". Nobody changed the data, and no compiler complained. So:

- Use `iota` freely for values that never leave the program.
- If a number is **stored or sent**, write it out: `done = 2`. Or store a text, `"done"`.
- Add new ones only at the **end**, and never give an old number a new meaning.

Constants have a nice speciality. A constant without a written type fits into every type that can hold it:

(The compiler calculates with them exactly. So `0.1+0.2 == 0.3` is **true** for constants, though it's false for variables. And `1 << 100` is allowed, as long as you make something smaller out of it before you store it.)

```go title="untyped/main.go"
package main

import (
	"fmt"
	"time"
)

const factor = 2

func main() {
	var a int = 10
	var b float64 = 1.5
	fmt.Println(a*factor, b*factor)

	fmt.Println(3 * time.Second)

	seconds := 3
	fmt.Println(time.Duration(seconds) * time.Second)
}
```

```text
20 3
3s
3s
```

`factor` works with `int` and with `float64`. The number `3` in `3 * time.Second` is also such a constant, so it fits. But the **variable** `seconds` has the fixed type `int`, so it needs a conversion. `time.Duration` is the type for a length of time. You will write this line very often.

### Your own types

You can give a type a new name. It looks small and prevents expensive mistakes:

```go title="owntype/main.go" fails
package main

import "fmt"

type Cents int
type Grams int

func main() {
	var price Cents = 350
	var coffee Grams = 18
	fmt.Println(price + 50)
	fmt.Println(price + coffee)
}
```

```text
# command-line-arguments
owntype/main.go:12:14: invalid operation: price + coffee (mismatched types Cents and Grams)
```

Both are whole numbers inside. Still, the compiler knows that money and weight must not be added. `price + 50` would be fine, because 50 is a constant without a type.

### Print with a pattern: `Printf`

`Println` is quick. For a clean output, use `fmt.Printf`. The first argument is a pattern, and each `%` in it is a place for one of the values:

```go title="table/main.go"
package main

import "fmt"

func main() {
	fmt.Printf("%-10s|%6s|%8s\n", "Drink", "Cups", "Total")
	fmt.Printf("%-10s|%6d|%8.2f\n", "Espresso", 12, 30.0)
	fmt.Printf("%-10s|%6d|%8.2f\n", "Latte", 7, 31.5)

	value := 3.5
	fmt.Printf("%v has the type %T\n", value, value)
}
```

```text
Drink     |  Cups|   Total
Espresso  |    12|   30.00
Latte     |     7|   31.50
3.5 has the type float64
```

```boxes
title Read %8.2f from the left
row
seg % | here comes a value | gray
seg 8 | at least 8 places wide | blue
seg .2 | two digits after the point | green
seg f | a float | orange
```

| Sign | For |
| --- | --- |
| `%v` | Any value, in a sensible form. The one to take if you are not sure |
| `%d` | Whole number |
| `%f`, `%.2f` | Float, with two digits after the point |
| `%g` | Float, as short as possible: `3.5`, not `3.500000` |
| `%s` | Text |
| `%q` | Text in quotes. Shows spaces and empty texts |
| `%t` | `true` or `false` |
| `%T` | The **type** of the value. Good for looking around |
| `%x`, `%b` | Whole number in hexadecimal, in binary. With a text, `%x` shows its bytes: `hi` gives `6869` |
| `%o` | Whole number in octal. `%O` writes `0o` in front |
| `%6d`, `%-10s` | At least 6 wide. A minus sets it to the left |
| `%05d` | Filled with zeros |
| `%%` | A percent sign |

`Printf` does not end the line, so you write `\n`. If you want the text in a variable and not on the screen, use `fmt.Sprintf`. The S stands for "string".

A `*` takes the width from the arguments: `fmt.Printf("%-*s|\n", 8, "tea")` prints `tea     |`. That's useful if you first have to look how long the longest name is.

If the number of values is wrong, you see `%!d(MISSING)` or `%!(EXTRA ...)` in the output. `go vet` finds this before.

### Bits, for the day when you need them

```guess
? In a file permission such as `rwxr-x---`, each letter is a yes or a no. How could a program store nine of them in one single number?
- With nine numbers in a list
+ Each bit of the number is one of the nine answers
- It is not possible
! Bits are tiny switches, so one number is a row of switches. Permissions, network masks and flags all work like this.
```

```go title="bits/main.go"
package main

import "fmt"

const (
	read  = 4 // 100
	write = 2 // 010
	exec  = 1 // 001
)

func main() {
	perm := read | exec
	fmt.Printf("%03b\n", perm)
	fmt.Println(perm&write != 0, perm&read != 0)
	perm = perm &^ read
	fmt.Printf("%03b\n", perm)
	fmt.Println(1<<10, 1024>>3)
}
```

```text
101
false true
001
1024 128
```

| Sign | Name | What it does |
| --- | --- | --- |
| `\|` | or | A switch is on if it is on in one of both. For "add this permission" |
| `&` | and | On only if it is on in both. For "is this permission there?" |
| `&^` | and not | Turns these switches off |
| `^` | exclusive or | On if exactly one of both is on |
| `<<`, `>>` | shift | Moves all switches to the left or right. One step left doubles the number |

You can also write numbers in other systems: `0b101` is binary, `0o755` octal (for file permissions), `0xff` hexadecimal. And `1_000_000` with underscores is easier to read.

**Careful with a 0 in front:** `010` is octal too, even without the `o`, and means 8. The opposite mistake is more frequent: `os.WriteFile(name, data, 600)`. Without the `0o`, this is the normal number 600, in octal 1130, and then not even you may read the file. The rights of files always begin with `0o`: `0o600`.

Two details about shifting. What is pushed over the edge is lost without a message, and `x << 64` of a 64-bit number is 0. And `>>` always rounds **down**: `-5 >> 1` is -3, but `-5 / 2` is -2.

## Worked example: the bill of the web shop

An order: 3 coffees at 3.50, 2 cakes at 4.20, a discount of 10 percent, and 13 percent tax. How much is it?

**Step 1: decide the types before writing code.** Money: whole cents, `int`. Numbers of things: `int`. Percent: whole numbers too, so that no float is needed at all.

**Step 2: the calculation:**

```go title="bill/main.go"
package main

import "fmt"

func main() {
	const (
		coffeeCents     = 350
		cakeCents       = 420
		discountPercent = 10
		taxPercent      = 13
	)

	sum := 3*coffeeCents + 2*cakeCents
	discount := sum * discountPercent / 100
	net := sum - discount
	tax := (net*taxPercent + 50) / 100
	total := net + tax

	fmt.Printf("%-10s%4d.%02d\n", "Sum", sum/100, sum%100)
	fmt.Printf("%-10s%4d.%02d\n", "Discount", discount/100, discount%100)
	fmt.Printf("%-10s%4d.%02d\n", "Tax", tax/100, tax%100)
	fmt.Printf("%-10s%4d.%02d\n", "Total", total/100, total%100)
}
```

```text
Sum         18.90
Discount     1.89
Tax          2.21
Total       19.22
```

**Step 3: understand the two tricks.**

- `sum * discountPercent / 100`: first multiply, then divide. The other way, `discountPercent / 100` would be `10 / 100`, and this is 0 for whole numbers. The discount would vanish.
- `(net*taxPercent + 50) / 100`: dividing cuts off. By adding half of 100 before, it rounds correctly. 221.13 cents stay 221, and 221.50 would become 222. (This works for positive amounts.)

**Step 4: check it by hand.** 3 × 3.50 + 2 × 4.20 = 18.90. Minus 10 percent = 17.01. 13 percent of it = 2.21. Together 19.22. It is right.

## Demo lab: a converter for sizes

You write a tool that shows how large something in bytes is. Time: 20 minutes.

1. Make the module:

   ```bash
   mkdir -p ~/code/size && cd ~/code/size
   go mod init example.com/size
   ```

2. Write `main.go`. `os.Args` holds the arguments of the program: `os.Args[0]` is its own name, `os.Args[1]` the first argument.

   ```go title="size/main.go"
   package main

   import (
   	"fmt"
   	"os"
   	"strconv"
   )

   func main() {
   	bytes, err := strconv.ParseInt(os.Args[1], 10, 64)
   	fmt.Println("error:", err)

   	mib := float64(bytes) / (1024 * 1024)
   	mb := float64(bytes) / 1_000_000
   	fmt.Printf("%d bytes = %.2f MiB = %.2f MB\n", bytes, mib, mb)
   }
   ```

3. Try good and bad input:

   ```bash
   go build -o size .
   ./size 2350990
   ./size 2MB
   ./size 99999999999999999999
   ```

   ```text
   error: <nil>
   2350990 bytes = 2.24 MiB = 2.35 MB
   error: strconv.ParseInt: parsing "2MB": invalid syntax
   0 bytes = 0.00 MiB = 0.00 MB
   error: strconv.ParseInt: parsing "99999999999999999999": value out of range
   9223372036854775807 bytes = 8796093022208.00 MiB = 9223372036854.78 MB
   ```

   In the second case, the text is not a number. In the third one, the number does not fit into 64 bits. In both cases, the program still prints a line with a wrong result, because nothing tells it to stop. You will repair this with `if` in the next lesson.

4. Start it without an argument:

   ```bash fails
   ./size
   ```

   ```text title="Example run"
   panic: runtime error: index out of range [1] with length 1

   goroutine 1 [running]:
   main.main()
   	/home/mira/code/size/main.go:10 +0x193
   ```

   The program tried to take argument 1, and there is none. This is a **panic**: Go stops the program, because going on makes no sense. The line with `main.go:` shows where it happened. After a panic, the exit code is 2. Other programs use 2 for their own purposes, so look for the word `panic:`.

   And the lines in between? `goroutine 1` is the main strand of your program, the one that starts with `main`. `[running]` says that it was working just then. `main.main()` is the function `main` in the package `main`. `+0x193` is a place inside the machine code. You can ignore it.

5. MiB or MB? 1 MB is 1,000,000 bytes, 1 MiB is 1024 × 1024 = 1,048,576. Disk makers use the first one, memory uses the second one. In Kubernetes, `500M` and `500Mi` are different limits.

## Exercises

**Recall**

1. What is the difference between `:=` and `=`?
2. What are the zero values of `int`, `string` and `bool`?
3. What is `17 / 5`, and what is `17 % 5`?

**Apply**

4. Write a program that splits 10,000 seconds into hours, minutes and seconds, and prints them as `02:46:40`.
5. Print the average of the three numbers 3, 4 and 4 with two digits after the point.
6. Define your own type `Celsius` for floats. Convert 36.6 degrees into Fahrenheit (times 9, divided by 5, plus 32), and print it with one digit after the point.

**Troubleshoot**

7. A program shows `Discount: 0`, although the formula is `total * (discountPercent / 100)`. Why?
8. A counter for received bytes became negative after about 2 GB. What is the type of the counter, and how do you repair it?
9. `wait := 5` and then `time.Sleep(wait * time.Second)` does not build. (`time.Sleep` lets the program wait.) Why does `time.Sleep(5 * time.Second)` build?

**Design**

10. How would you store these: a price, a temperature, a network port, a phone number, "has paid"?
11. Two services exchange prices as JSON. One sends `3.5`, the other expects cents. What do you suggest?
12. When is your own type such as `type Cents int` worth the extra typing?

<details>
<summary>Solutions</summary>

1. `:=` makes a new variable and gives it a value. `=` changes an existing one.
2. `0`, `""`, `false`.
3. `3` and `2`.
4. For example:

    ```go
    package main

    import "fmt"

    func main() {
    	s := 10000
    	fmt.Printf("%02d:%02d:%02d\n", s/3600, s%3600/60, s%60)
    }
    ```

    ```text
    02:46:40
    ```

5. `fmt.Printf("%.2f\n", float64(3+4+4)/3)` prints `3.67`. The conversion must come before the division. `float64((3+4+4)/3)` would print `3.00`.
6. `type Celsius float64`, `c := Celsius(36.6)`, `fmt.Printf("%.1f\n", c*9/5+32)` prints `97.9`.
7. `discountPercent / 100` is calculated first. With whole numbers it is 0. Write `total * discountPercent / 100`.
8. `int32`. The largest value is 2,147,483,647. One more, and it becomes negative. Use `int64` (or `int`).
9. `5` in the code is a constant without a type, so it fits to `time.Duration`. `wait` is a variable of the type `int`. Write `time.Duration(wait) * time.Second`.
10. Price: `int` in cents. Temperature: `float64`. Port: `uint16`, or `int` with a check. Phone number: `string`, because it can begin with 0 or `+`, and nobody calculates with it. "Has paid": `bool`.
11. Whole cents, and the unit in the name of the field: `"price_cents": 350`. Then nobody can mistake it, and no float is involved.
12. When two values with the same basic type must not be mixed up, such as cents and grams, user number and order number, or seconds and milliseconds.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/02-values-and-types/break.sh`. It makes `~/code/broken02`.

**What Mira reports:** "The evening report is nonsense. We sold 300 coffees at 3.50 with 5 percent discount. It should say 997.50. The program runs without any error, and shows something else."

Find **three** mistakes in the calculation.

<details>
<summary>Solution</summary>

Print the values between the steps, one after the other, for example with `fmt.Println("cups", cups)`. Compare each one with your own calculation.

1. `var cups uint8 = uint8(sold)`: 300 does not fit into a `uint8`, so it becomes 44. Use `int`.
2. `discountPercent / 100` is `5 / 100`, which is 0 for whole numbers. Multiply first: `sum * discountPercent / 100`.
3. The output uses `%d.%d` in place of `%d.%02d`. For 997.50 you would not notice it. For an amount such as 997.05, it would print `997.5`.

The compiler was silent, because every line is correct Go. For a calculation, always check one example by hand.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which type does `x := 5` get?
+ int
- float64
- int8
! Whole numbers get `int`, numbers with a point `float64`.

? What is `9 / 4` in Go? Type it.
= 2
! Both are whole numbers. The rest is cut off. `9 % 4` is 1.

? `var name string`. What is in `name`?
- `nil`
+ The empty text `""`
- Random letters
! Every type has a zero value.

? How should a program store 19.99 euros?
- As `float64` 19.99
- As the text "19.99"
+ As the whole number 1999
! Whole cents have no rounding problem.

? `var b uint8 = 255`, then `b++`. What is `b` now? Type the number.
= 0
! An overflow. There is no error message.

? `f := 9.99`. What is `int(f)`? Type the number.
= 9
! A conversion cuts off. Use `math.Round` to round.

? `cups := 2` (an int) and `price := 1.5`. How do you multiply them?
- `cups * price`
+ `float64(cups) * price`
- `cups.price`
! Go never converts by itself.

? What does `strconv.Atoi("12a")` give back?
- 12 and no error
- A panic
+ 0 and an error
! Always look at the error before you use the number.

? Which sign in `Printf` shows the type of a value? Type it.
= %T
! A capital T. `%t` is for true and false.

? Why does `total += 0.10` not give exactly 100 after 1,000 rounds?
+ 0.1 cannot be stored exactly with binary digits
- Go rounds down after each addition
- `float64` has only two digits after the point
! It is a little like one third in our decimal system.
```

## Common mistakes

- **Money as a float.** Use whole cents, and set the point only when printing.
- **Dividing whole numbers too early.** `part / total * 100` is 0 for each part that is smaller than the total. Write `part * 100 / total`.
- **Converting after the calculation.** `float64(7 / 2)` is 3. The loss has happened before the conversion.
- **`uint` for amounts that you subtract from.** Zero minus one becomes a gigantic number.
- **Not checking before converting into a smaller type.** Go cuts off the bits without a word.

## In production

- **Counters:** use `int64` or `uint64` for bytes and requests. A 32-bit counter for bytes is full after 2 or 4 gigabytes, in seconds on a fast network.
- **JSON and large numbers:** JavaScript stores every number as a 64-bit float, so whole numbers above 9,007,199,254,740,991 lose digits in a browser. Large identification numbers travel better as text.
- **Units in names:** `timeoutSeconds`, `sizeBytes`, `priceCents`. Or, better, use a type such as `time.Duration`.
- **Security:** a conversion that cuts off a length or a size is a known kind of security hole. The tool `gosec` searches for such places.

## The same idea in other languages

- **[Python](/programming/python/03-values-and-variables/):** a name can hold a text now and a number later. Whole numbers grow without a limit, so there is no overflow. `7 / 2` is 3.5, and `7 // 2` is 3.
- **[Rust](/programming/rust/02-values-and-types/):** types are as strict as in Go. A too small box stops the program while you test, and must be handled on purpose. Variables cannot be changed unless you write `mut`.
- **Bash:** everything is text. `$((7 / 2))` gives 3, and there are no numbers with a point.
- **0.1 + 0.2** gives the same strange result in all of them (except Bash, which cannot do it at all).

## Oral questions

1. *Why does Go refuse `int * float64`?* Strong answer: no silent conversion, the programmer decides where digits are lost, an example with a different result. ([Go never mixes types](#go-never-mixes-types-by-itself))
2. *How do you store money, and why?* Strong answer: whole cents, one tenth is not exact in binary, multiply before dividing, format at the end. ([Money](#numbers-with-a-point-and-why-money-is-different))
3. *What is a zero value, and what is it good for?* Strong answer: defined start value for each type, no rubbish, but "zero" and "missing" look alike. ([Zero values](#zero-values-no-box-is-ever-empty))
4. *What happens at an overflow?* Strong answer: it wraps around without an error, example, choose the right size. ([Whole numbers](#whole-numbers))
5. *Why does `3 * time.Second` build, but `n * time.Second` does not?* Strong answer: constants without a type fit, variables have a fixed type. ([Constants](#constants))

## Cheat sheet

| Task | Code |
| --- | --- |
| New variable, change it | `x := 5`, `x = 6` |
| Without a first value | `var x int` |
| Constant | `const max = 24` |
| Whole number to float and back | `float64(n)`, `int(f)` |
| Round | `int(math.Round(f))` |
| Text to number | `n, err := strconv.Atoi(s)` |
| Number to text | `strconv.Itoa(n)`, `fmt.Sprintf("%05d", n)` |
| Cents to text | `fmt.Sprintf("%d.%02d", c/100, c%100)` |
| Show type and value | `fmt.Printf("%T %v\n", x, x)` |
| Own type | `type Cents int` |

## Primary sources

- [Language specification: types](https://go.dev/ref/spec#Types), [constants](https://go.dev/ref/spec#Constants), [conversions](https://go.dev/ref/spec#Conversions)
- [Package `fmt`: all signs for printing](https://pkg.go.dev/fmt#hdr-Printing)
- [Package `strconv`](https://pkg.go.dev/strconv)
- [The Go blog: Constants](https://go.dev/blog/constants)

```next
Your program remembers numbers and text, and no cent gets lost any more.
At 23:00, the screen in the harbour branch still says "Welcome!" to an empty street. It should look at the clock and **decide**. So far, your programs only go straight ahead.
/programming/go/03-decisions-and-loops/ | Decisions and loops
```
