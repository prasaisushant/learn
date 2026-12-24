---
title: Decisions and loops
description: if, switch and the one loop of Go, for. How to leave a loop, how to wait with a limit, and how to find a loop that never ends.
sidebar:
  label: Decisions and loops
  order: 3
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
23:00 at the harbour. The screen says "Welcome!" to an empty street and two seagulls.
At 23:05, the web shop accepts an order for a hot coffee, "ready in five minutes". The guest walks through the rain, finds a dark door, and writes a review. One star.
Your program can calculate, but it cannot decide. It goes straight ahead, like a train without switches. Today you lay the switches.
```

```guess
? Many languages have three or four kinds of loops. How many does Go have?
+ One
- Three
- None
! Only `for`. It has four shapes, and with them it does everything. Fewer words to learn, and foreign code is easier to read.
```

## The basics first

### Decide: `if`

```go title="open/main.go"
package main

import "fmt"

func main() {
	hour := 23

	if hour >= 7 && hour < 18 {
		fmt.Println("Welcome to the Blue Cup")
	} else {
		fmt.Println("We are closed. See you at 7")
	}

	fmt.Println("(end of program)")
}
```

```text
We are closed. See you at 7
(end of program)
```

Read it aloud: "**If** the hour is at least 7 and less than 18, do this. Or **else**, do that."

```scene
title One of two ways, never both
q question 0,0.6 "hour >= 7 ..." "true or false?"
a cafe 55,0 "Welcome"
b sleep 55,1.2 "Closed"
e yes 100,0.6 "Go on"
step The program comes to the question. With 23, the answer is `false`. | | hi q
step So it skips the first block and does the one after `else`. | q>b "false" red | hi b
step After that, both ways meet again. The next line runs in any case. | b>e "" gray | hi e
```

The form:

1. After `if` comes a question whose answer is `true` or `false`. No round brackets are needed.
2. The curly brackets hold the block. They are always required, even around a single line.
3. `else` stands on the same line as the closing `}`. You can leave out the whole `else` part.

### Repeat: `for`

```go title="repeat/main.go"
package main

import "fmt"

func main() {
	for i := range 3 {
		fmt.Println("Cup number", i)
	}

	water := 20
	for water < 100 {
		water = water + 30
		fmt.Println("The water has", water, "degrees")
	}
	fmt.Println("Coffee!")
}
```

```text
Cup number 0
Cup number 1
Cup number 2
The water has 50 degrees
The water has 80 degrees
The water has 110 degrees
Coffee!
```

The first loop runs a fixed number of times. `range 3` gives 0, 1 and 2: three numbers, beginning with zero. Programmers count from zero, and you will get used to it.

The second loop runs **as long as** the question is answered with `true`. Before each round, Go asks again. At 110, the answer is `false`, so the loop ends.

```cards
question | `if` | Once, or not at all
list | `for i := range 3` | A known number of times
clock | `for water < 100` | Until something changes
```

:::tip[First visit?]
Learn `if` with `else`, `for i := range n` and `for condition`. Then do the [worked example](#worked-example-wait-until-a-branch-answers). `switch` and labels can wait for the second visit.
:::

## Why this matters

A program restarted a service when it did not answer. The loop around it had no pause and no limit. One night, the database was slow for a minute. The program restarted the service 400 times in this minute, and each restart opened new connections to the database. A small problem became a large one, and it was made by a loop.

Loops are the reason why computers are useful, and why they can do damage so quickly. A person makes a mistake once. A loop makes it ten thousand times before you have finished your coffee.

## Objectives

After this page you can:

- write decisions with `if`, `else if`, `else` and `switch`
- keep the normal way of a program on the left side, without nesting
- write all four shapes of `for`
- leave a loop or skip a round, also from an inner loop
- write a loop that waits for something, with a limit and a pause
- say why a loop never ends, and stop it

## Prerequisites

- [Values and types](/programming/go/02-values-and-types/): comparisons, `&&`, `||`, `!`

## Mental model

```mermaid
flowchart TD
  A[Next line] --> B{Question:<br/>true or false?}
  B -->|"false"| C[Line after the block]
  B -->|"true"| D[Block]
  D -->|"if: go on"| C
  D -->|"for: ask again"| B
```

Imagine your finger on the text of the program. It moves down, line by line. `if` lets it skip some lines. `for` lets it jump back up. If you do not understand a program, take paper, be the finger, and write down the values in each round. This works for every bug in this lesson.

## In depth

### Several ways: `else if`

```go title="disk/main.go"
package main

import "fmt"

func main() {
	used := 87

	if used >= 95 {
		fmt.Println("CRITICAL: call somebody")
	} else if used >= 80 {
		fmt.Println("WARNING: look at it today")
	} else if used >= 60 {
		fmt.Println("NOTICE: plan more space")
	} else {
		fmt.Println("OK")
	}
}
```

```text
WARNING: look at it today
```

Go tries the questions from top to bottom and takes the **first** one that is true. Only this one block runs. 87 is also larger than 60, but this question is not asked any more.

So the order matters. If `used >= 60` stood on top, a disk with 99 percent would only get a "NOTICE". **The strictest question comes first.**

The question must be a real `bool`. In some languages, `if used` means "if it is not zero". Go does not allow this:

```go title="notbool/main.go" fails
package main

import "fmt"

func main() {
	used := 87
	if used {
		fmt.Println("something is used")
	}
}
```

```text
# command-line-arguments
notbool/main.go:7:5: non-boolean condition in if statement
```

Write what you mean: `if used != 0`.

### A small step before the question

`if` may do one small instruction first. A semicolon separates it from the question:

```go title="ifshort/main.go"
package main

import (
	"fmt"
	"strconv"
)

func main() {
	input := "17"

	if n, err := strconv.Atoi(input); err != nil {
		fmt.Println("Not a number:", err)
	} else {
		fmt.Println("Twice as many:", n*2)
	}
}
```

```text
Twice as many: 34
```

Read it in two parts: "Translate the text and call the results `n` and `err`. **If** `err` is not `nil`, then ...". `nil` means "nothing", so `err != nil` means "there is an error".

`n` and `err` live only inside this `if` and its `else`. After the last `}`, they are gone. This is good: they are not in the way later.

### Where a name is valid: blocks and shadows

A variable lives from the line where it is made to the end of its block `{ }`. This area is its **scope**. Inner blocks can see outer variables, but not the other way round.

Here is the trap that nearly everybody falls into once:

```go title="shadow/main.go"
package main

import "fmt"

func main() {
	price := 350
	happyHour := true

	if happyHour {
		price := 250
		fmt.Println("inside:", price)
	}
	fmt.Println("outside:", price)
}
```

```text
inside: 250
outside: 350
```

The guest pays 350 in the happy hour. Why?

```scene
title Two boxes with the same label
o box 12,0.6 "price" "350, outer block" blue
i box 60,0.6 "price" "250, inner block" orange
p terminal 100,0.6 "Println"
group "{ inner block }" i
step `price := 250` has a colon. So it makes a **new** box, and this box lives only inside the block. | | hi i
step Inside, the new box hides the old one. This is called a shadow. | i>p "250" orange | hi i
step The block ends, and the inner box is gone. The outer one was never changed. | o>p "350" blue | hi o
```

The repair is one sign: `price = 250` without the colon. **If a value inside a block "does not stick", look for `:=`.**

Neither the compiler nor `go vet` warns you, because hiding a name (*shadowing*) is allowed. It works with the names of Go itself too. `len`, `cap`, `max`, `min`, `new`, `copy`, `string`, `error` and `true` are no reserved words, only names that exist already. After `len := 3`, the call `len(x)` fails with `cannot call len (variable of type int)`. So call it `n` or `count`.

### Handle problems first, then leave

Programs get hard to read when each question sits inside another one. Turn the questions around: ask for the **problem** first, and leave. In `main`, `return` leaves the program:

```go title="early/main.go"
package main

import (
	"fmt"
	"strconv"
)

func main() {
	input := "12"
	seats := 24

	guests, err := strconv.Atoi(input)
	if err != nil {
		fmt.Println("Please type a number")
		return
	}
	if guests <= 0 {
		fmt.Println("At least one guest, please")
		return
	}
	if guests > seats {
		fmt.Println("Sorry, we have only", seats, "seats")
		return
	}

	fmt.Println("A table for", guests, "is reserved")
}
```

```text
A table for 12 is reserved
```

The normal case stands at the left edge, from top to bottom. The problems are small steps to the right. You can read the main way by moving your eyes down the left side. Nearly all good Go code looks like this, and reviewers will ask you for it. Because of `return`, no `else` is needed.

### Many cases: `switch`

If you compare one value with many possibilities, `switch` is clearer than a chain of `else if`:

```go title="switch/main.go"
package main

import "fmt"

func main() {
	day := "Saturday"

	switch day {
	case "Saturday", "Sunday":
		fmt.Println("Open from 9 to 20")
	case "Monday":
		fmt.Println("Closed")
	default:
		fmt.Println("Open from 7 to 18")
	}
}
```

```text
Open from 9 to 20
```

- One `case` can list several values.
- `default` is for everything else. You can leave it out.
- Only **one** case runs. In C or Java, the program falls into the next case if you forget the word `break`. In Go, it does not. If you really want this, write `fallthrough` as the last line of a case. The next body then runs **without its question being asked**, and only this one: in `switch 3 { case 3: fmt.Println("A"); fallthrough; case 7: fmt.Println("B"); case 9: fmt.Println("C") }`, you see A and B, though 3 is not 7. You will rarely see it.

Without a value after `switch`, each case is a question of its own. It is a tidy way to write a long `else if`:

```go title="switch2/main.go"
package main

import "fmt"

func main() {
	status := 503

	switch {
	case status < 300:
		fmt.Println("ok")
	case status < 400:
		fmt.Println("moved")
	case status < 500:
		fmt.Println("your mistake")
	default:
		fmt.Println("our mistake, try again later")
	}
}
```

```text
our mistake, try again later
```

### The four shapes of `for`

**Shape 1: a number of rounds.**

```go title="for1/main.go"
package main

import "fmt"

func main() {
	for i := range 3 {
		fmt.Print(i, " ")
	}
	fmt.Println()

	for range 3 {
		fmt.Print("beep ")
	}
	fmt.Println()
}
```

```text
0 1 2 
beep beep beep
```

If you do not need the number, leave it out. This shape exists since Go 1.22. In older code, you will see shape 2 in its place.

**Shape 2: start, question, step.** The classic form with three parts:

```go title="for2/main.go"
package main

import "fmt"

func main() {
	for i := 10; i > 0; i -= 3 {
		fmt.Print(i, " ")
	}
	fmt.Println("go!")
}
```

```text
10 7 4 1 go!
```

```boxes
title for i := 10; i > 0; i -= 3
row
seg i := 10 | once, before the first round | blue
seg i > 0 | before **each** round: go on? | green
seg i -= 3 | after each round | orange
```

Use it if you count down, begin elsewhere, or take larger steps.

**Shape 3: only a question.** You saw it with the water. It is what other languages call `while`.

**Shape 4: nothing.** It runs forever, until something inside leaves it:

```go title="for4/main.go"
package main

import "fmt"

func main() {
	cups := 0
	for {
		cups++
		if cups == 3 {
			break
		}
	}
	fmt.Println("Stopped at", cups)
}
```

```text
Stopped at 3
```

Every server has such a loop at its heart: wait for a request, answer it, start again.

`for` can also walk through a text, a list or a map: `for i, x := range list`. You will use this from the next lessons on, more often than any other shape.

### Leave a loop, or skip a round

```go title="breakcontinue/main.go"
package main

import "fmt"

func main() {
	for table := range 8 {
		if table == 2 {
			continue // table 2 is broken, go to the next one
		}
		if table == 5 {
			break // stop completely
		}
		fmt.Println("clean table", table)
	}
	fmt.Println("done")
}
```

```text
clean table 0
clean table 1
clean table 3
clean table 4
done
```

| Word | What it does |
| --- | --- |
| `continue` | Ends **this round** and begins the next one |
| `break` | Ends **the whole loop** |
| `return` | Ends the whole function |

`break` ends only the innermost loop. And here is a trap: inside a `switch`, it ends the `switch`, not the loop around it. For these cases, give the loop a name, a **label**:

```go title="label/main.go"
package main

import "fmt"

func main() {
search:
	for row := range 3 {
		for seat := range 4 {
			fmt.Println("look at row", row, "seat", seat)
			if row == 1 && seat == 1 {
				fmt.Println("free!")
				break search
			}
		}
	}
	fmt.Println("done")
}
```

```text
look at row 0 seat 0
look at row 0 seat 1
look at row 0 seat 2
look at row 0 seat 3
look at row 1 seat 0
look at row 1 seat 1
free!
done
```

`break search` leaves the loop with the name `search`, so both of them. `continue search` exists too. A better way is often a function of its own with `return`. You will learn it on the next page. (There is a `goto` in Go as well. You will hardly ever need it, but you may meet it in generated code.)

### Loops in loops cost more than you think

In the last example, the inner block ran up to 3 × 4 times. With 10,000 users and 10,000 groups, a loop in a loop has 100 million rounds:

```bars
title Rounds, if a list of n things is compared with itself
n = 10 | 1 | 100 | green
n = 100 | 5 | 10,000 | green
n = 1,000 | 30 | 1 million | orange
n = 10,000 | 100 | 100 million | red
```

(The bars are not to scale. The last one would reach to the next street.) A program that is quick with test data and terribly slow with real data often has such a place. The lesson about [maps](/programming/go/06-maps/) shows the cure.

### When a loop does not end

This program never stops. Why?

```go title="endless/main.go" norun
package main

import "fmt"

func main() {
	cups := 0
	for cups < 10 {
		fmt.Println("still", cups)
	}
}
```

Nothing in the block changes `cups`. So the question has the same answer forever. Press **Ctrl+C** to stop it.

A list for this case:

1. Which value does the question use?
2. Does **every** way through the block change it? A `continue` may jump over the line that does.
3. Does it change in the right direction?
4. Can it jump over the end? `for i := 0; i != 10; i += 3` goes 0, 3, 6, 9, 12 and never hits 10. Use `<` in place of `!=`.

In a program that hangs without output, press **Ctrl+\\**. A Go program then prints where it is at this moment, with the line number, and stops.

## Worked example: wait until a branch answers

After a restart, the computer of a branch needs some time. Your program should ask it again and again, but not forever.

**Step 1: what do we need?** A number of attempts, a pause between them, and a clear end in both cases: success and failure.

**Step 2: write it with a fake branch.** The real network comes later. For now, a variable says at which attempt the branch is ready:

```go title="wait/main.go"
package main

import (
	"fmt"
	"os"
	"time"
)

func main() {
	const maxAttempts = 5
	readyAt := 3 // our fake branch answers at the third attempt

	pause := 100 * time.Millisecond
	ok := false
	for attempt := 1; attempt <= maxAttempts; attempt++ {
		if attempt >= readyAt {
			fmt.Println("attempt", attempt, "- the branch answers")
			ok = true
			break
		}
		if attempt == maxAttempts {
			fmt.Println("attempt", attempt, "- no answer")
			break // no reason to wait after the last one
		}
		fmt.Println("attempt", attempt, "- no answer, waiting", pause)
		time.Sleep(pause)
		pause *= 2
	}

	if !ok {
		fmt.Fprintln(os.Stderr, "gave up after", maxAttempts, "attempts")
		os.Exit(1)
	}
	fmt.Println("open the shop")
}
```

```text
attempt 1 - no answer, waiting 100ms
attempt 2 - no answer, waiting 200ms
attempt 3 - the branch answers
open the shop
```

**Step 3: understand each decision.**

- `time.Sleep(pause)` lets the program wait. It uses no processor time while it sleeps.
- `pause *= 2` doubles the pause each time: 100, 200, 400 milliseconds. This is called **backoff**. If the branch has a real problem, we do not bother it more and more.
- `ok` remembers how the loop ended. After it, there are two possible reasons for being here: success or no more attempts. The program must know which one.
- The failure goes to the error output, with exit code 1, so that a script around it notices.

**Step 4: test the failure too.** Set `readyAt := 99` and run it again. A loop like this is only finished when you have seen both ends.

## Demo lab: the size tool learns to say no

In the last lesson, the tool `size` crashed without an argument and printed nonsense for bad input. You repair both. Time: 20 minutes.

1. Go to the directory, or make it new:

   ```bash
   mkdir -p ~/code/size && cd ~/code/size
   [ -f go.mod ] || go mod init example.com/size
   ```

2. Write `main.go`:

   ```go title="size/main.go"
   package main

   import (
   	"fmt"
   	"os"
   	"strconv"
   )

   func main() {
   	if len(os.Args) != 2 {
   		fmt.Fprintln(os.Stderr, "usage: size BYTES")
   		os.Exit(2)
   	}

   	bytes, err := strconv.ParseInt(os.Args[1], 10, 64)
   	if err != nil || bytes < 0 {
   		fmt.Fprintln(os.Stderr, "size: not a valid number of bytes:", os.Args[1])
   		os.Exit(1)
   	}

   	value := float64(bytes)
   	unit := "B"
   	for _, next := range []string{"KiB", "MiB", "GiB", "TiB"} {
   		if value < 1024 {
   			break
   		}
   		value /= 1024
   		unit = next
   	}
   	fmt.Printf("%.1f %s\n", value, unit)
   }
   ```

   Why once `os.Exit(2)` and once `os.Exit(1)`? It is a habit of many tools: 2 means "you have called me in a wrong way", 1 means "the work has failed".

   Two things are new. `len(os.Args)` is the number of arguments, with the program's name included. So exactly one argument means 2. And `[]string{...}` is a list of texts, a **slice**. `for _, next := range list` gives you one after the other. The `_` stands for the position, which we do not need. Lesson 5 explains both fully.

3. Test it with a loop of the shell:

   ```bash
   go build -o size .
   for x in 0 1023 1024 2350990 5000000000 2MB -5; do ./size $x; done
   ./size
   echo "exit code: $?"
   ```

   ```text
   0.0 B
   1023.0 B
   1.0 KiB
   2.2 MiB
   4.7 GiB
   size: not a valid number of bytes: 2MB
   size: not a valid number of bytes: -5
   usage: size BYTES
   exit code: 2
   ```

4. Compare with a tool that you trust:

   `numfmt` writes numbers in a form for people. `--to=iec` means steps of 1024.

   ```bash
   numfmt --to=iec 2350990
   ```

   ```text
   2.3M
   ```

   It says 2.3M, because `numfmt` always rounds up, and we round to the nearest. If two tools differ, find out why before you decide that one is wrong.

## Exercises

**Recall**

1. What is the difference between `break` and `continue`?
2. Which numbers does `for i := range 4` give?
3. What happens in a `switch` after the matching case has run?

**Apply**

4. Print the numbers from 1 to 20. For multiples of 3, print `coffee`, for multiples of 5 `cake`, for multiples of both `menu`.
5. Print a triangle of stars: one star in the first line, five in the fifth. Do not use `strings.Repeat`.
6. A pot holds 1,500 ml. Each cup takes 220 ml. Count with a loop how many full cups there are, and how much is left.

**Troubleshoot**

7. In a loop with a `switch` inside, a colleague writes `break` in a case to end the loop. The loop goes on. Why?
8. `found := false`. Inside the loop, there is `found := true`. After the loop, `found` is always false. Why does it still build, if the inner `found` is used in a `Println`?
9. This loop never ends: `for i := uint8(0); i < 256; i++`. Explain it. (The compiler may refuse it. Why?)

**Design**

10. A program checks if a service is back. Which three numbers should be configurable, and which values would you choose?
11. When do you take `switch`, and when `if`?
12. A loop deletes old files. What should it do before the first deletion, and what if one file cannot be deleted?

<details>
<summary>Solutions</summary>

1. `continue` ends only this round, `break` ends the loop.
2. 0, 1, 2, 3.
3. The `switch` is over. Go does not fall into the next case.
4. The question for both must come first:

    ```go
    package main

    import "fmt"

    func main() {
    	for n := 1; n <= 20; n++ {
    		switch {
    		case n%15 == 0:
    			fmt.Print("menu ")
    		case n%3 == 0:
    			fmt.Print("coffee ")
    		case n%5 == 0:
    			fmt.Print("cake ")
    		default:
    			fmt.Print(n, " ")
    		}
    	}
    	fmt.Println()
    }
    ```

    ```text
    1 2 coffee 4 cake coffee 7 8 coffee cake 11 coffee 13 14 menu 16 17 coffee 19 cake
    ```

5. A loop in a loop:

    ```go
    package main

    import "fmt"

    func main() {
    	for row := 1; row <= 5; row++ {
    		for range row {
    			fmt.Print("*")
    		}
    		fmt.Println()
    	}
    }
    ```

    ```text
    *
    **
    ***
    ****
    *****
    ```

6. `for pot >= 220 { pot -= 220; cups++ }` gives 6 cups, and 180 ml are left. You can check it with `1500/220` and `1500%220`.
7. Inside a `switch`, `break` ends the `switch`. Use a label (`break search`), or put the loop into a function and use `return`.
8. `:=` makes a new variable in the inner block. It is used there, so the compiler is satisfied. The outer one never changes. Use `=`.
9. A `uint8` can hold at most 255, so it would always be smaller than 256: after 255 comes 0. The compiler sees that the constant 256 does not fit into a `uint8` and refuses to build. With a variable in place of 256, it could not see it.
10. The number of attempts (or the total time), the first pause, and the largest pause. For example 10 attempts, 1 second, at most 30 seconds. Also useful: a time limit for each single attempt.
11. `switch` for one value with several possibilities, or more than about three ways. `if` for one or two questions, and always for "handle the problem and leave".
12. Show the list, or offer a dry run. Check that the directory is the right one. If one file fails: report it, go on with the others, and end with an exit code that is not 0.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/03-decisions-and-loops/break.sh`. It makes `~/code/broken03`.

**What Lena reports:** "The program should find the first free table and say its number. But with 9 tables it says that nothing is free. And since we have 10 tables, it does not stop at all."

The tables 3 and 6 are free. So `go run . 9` should print `free table: 3`, and `go run . 10` too. Use Ctrl+C if it does not stop.

<details>
<summary>Solution</summary>

1. **`table := t` inside the block** makes a new variable, a shadow. The outer `table` stays at -1. Write `table = t`. And the line `_ = table`? It only pretends to use the variable, so that the compiler does not complain about it. That is how the mistake stayed hidden. Remove it.
2. **`break` stands inside the `switch`**, so it only ends the `switch`. The loop goes on. With the first repair alone, you would see the *last* free table. Give the loop a label, or write the case as an `if`.
3. **`t != tables` with steps of 3**: with 9 tables it goes 0, 3, 6, 9 and ends. That is luck. With 10, it goes 0, 3, 6, 9, 12 and never hits 10. The step must be `t++`, because every table counts, and the question `t < tables`.

If you found only the first two, run it with 10, 8 and 1 too. A loop needs tests at its borders.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many rounds does `for i := 0; i <= 5; i++` have? Type the number.
~ 6
~ six
! 0, 1, 2, 3, 4, 5. The sign `<=` includes the 5.

? What does Go do after a matching `case`?
+ It leaves the `switch`
- It runs the next case too
- It checks all other cases
! Only `fallthrough` goes into the next case.

? Which word ends the whole loop? Type it.
= break
! `continue` ends only the current round.

? `if x := 5; x > 3 { ... }`. Where can you use `x`?
- Everywhere below
+ Only in this `if` and its `else`
- Only in the question
! Its scope is the `if` statement.

? What is wrong with `if count { ... }` if `count` is an `int`?
+ The question must be true or false
- Round brackets are missing
- Nothing
! Write `count != 0`.

? A value that you change inside an `if` is unchanged after it. What do you look for first?
- A missing `else`
+ `:=` inside the block
- A missing `return`
! The colon makes a new variable, a shadow of the outer one.

? In which order do you write `used >= 60`, `used >= 95`, `used >= 80` in a chain of `else if`?
- 60, 80, 95
+ 95, 80, 60
- The order does not matter
! The first true question wins, so the strictest one comes first.

? What does `for { }` do?
- Nothing at all
- It is an error
+ It runs forever
! Without a question, there is no reason to stop.

? What does `return` in the middle of `main` do?
- It jumps to the start of the loop
+ It ends the program
- It ends only the current loop
! It leaves the function. When `main` is left, the program is over.

? Why do programs double the pause between attempts?
+ So that a service with problems is not overloaded further
- Because `time.Sleep` accepts only even numbers
- To make the loop end earlier
! This is called backoff.
```

## Common mistakes

- **`:=` in a block where `=` was meant.** The outer variable never changes.
- **`<=` with a length.** `for i := 0; i <= len(list); i++` goes one too far. Use `range`.
- **`break` in a `switch` to end a loop.** It ends only the `switch`.
- **Waiting without a pause.** A loop without `time.Sleep` keeps one processor core at 100 percent.
- **Waiting without a limit.** "It will answer at some point" is not a plan.
- **`else` after `return`.** It is allowed, but it only adds a level. Leave it out.

## In production

- **Retry with a limit, a backoff and some chance.** If 1,000 machines wait exactly the same time, they all come back in the same moment. So a random part is added, called **jitter**. The lesson [HTTP clients](/programming/go/29-http-clients/) builds it.
- **Kubernetes does the same.** `CrashLoopBackOff` means: the container keeps failing, and the pause before the next start doubles, up to five minutes.
- **Loops that delete or restart** need a limit for how many things they may touch in one run.
- **A core at 100 percent** in a program that should only wait is nearly always a loop without a pause. The lesson [Profiling](/programming/go/38-profiling/) shows how to find the line.

## The same idea in other languages

- **[Python](/programming/python/05-decisions-and-loops/):** the spaces at the left decide what belongs to the block. In Go, the curly brackets do, and `gofmt` sets the spaces. Python has `for` for things and `while` for conditions. In Go, both are `for`.
- **True or false:** in Python, `if count:` is allowed, and 0 counts as false. Go wants a real question.
- **[Rust](/programming/rust/05-decisions-and-loops/):** `if` gives back a value, and `match` is a stricter `switch`: the compiler complains if you forget a case.
- **C and Java:** a `switch` falls into the next case without `break`. Go turned this around, because it was a source of many mistakes.

## Oral questions

1. *What is a shadowed variable, and how do you notice it?* Strong answer: `:=` in an inner block, two boxes with one name, "the value does not stick". ([Shadows](#where-a-name-is-valid-blocks-and-shadows))
2. *Why do Go programs check problems first and return?* Strong answer: the normal way stays on the left, less nesting, each check is complete. ([Handle problems first](#handle-problems-first-then-leave))
3. *Describe a good loop that waits for a service.* Strong answer: limit, pause that grows, clear result, exit code, tests for both ends. ([Worked example](#worked-example-wait-until-a-branch-answers))
4. *How do you leave two loops at once?* Strong answer: label with `break`, or a function with `return`. ([Leave a loop](#leave-a-loop-or-skip-a-round))
5. *A program uses 100 percent of one core and does nothing. What do you suspect?* Strong answer: endless loop or waiting without a pause, Ctrl+\\ shows the line, check what changes the condition. ([When a loop does not end](#when-a-loop-does-not-end))

## Cheat sheet

| Task | Code |
| --- | --- |
| Decide | `if a { } else if b { } else { }` |
| With a small step before | `if n, err := f(); err != nil { }` |
| One value, many cases | `switch x { case 1, 2: default: }` |
| Many questions | `switch { case x < 3: }` |
| n rounds | `for i := range n { }` |
| Start, question, step | `for i := 0; i < n; i++ { }` |
| As long as | `for cond { }` |
| Forever | `for { }` |
| Next round, leave | `continue`, `break` |
| Leave the outer loop | `name: for ... { for ... { break name } }` |
| Pause | `time.Sleep(200 * time.Millisecond)` |

## Primary sources

- [Language specification: statements](https://go.dev/ref/spec#Statements)
- [Effective Go: control structures](https://go.dev/doc/effective_go#control-structures)
- [Go Code Review Comments: indent error flow](https://go.dev/wiki/CodeReviewComments#indent-error-flow)

```next
Your programs decide, repeat and wait, and they stop when they should.
But look at your files. The calculation of the bill now stands in the web shop, in the report and in the cash desk program. Mira changes the discount, and you repair three places. Or was it four?
/programming/go/04-functions/ | Functions
```
