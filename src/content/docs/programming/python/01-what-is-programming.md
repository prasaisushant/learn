---
title: What is programming?
description: Program, source code, interpreter and compiler explained from zero, how a programmer thinks, and your first program.
sidebar:
  label: What is programming?
  order: 1
---

*You need no knowledge of programming for this page. Tested with Python 3.14.6. Time: about 60 minutes with the exercises.*

```story
The Blue Cup is a small café. Mira owns it, Lena looks after the money and the shifts, and you look after the computers. By now, the Blue Cup has four branches: station, harbour, market and airport. Every evening, each branch sends its sales in a small list. Lena copies the numbers into one table, adds them up, and writes the total to Mira. It takes her two hours. Every evening.
"Last Tuesday I typed 9100 instead of 910," she says. "Nobody noticed for three days."
You look at the lists. They look the same every day. The work is the same every day. Why is a **person** doing this?
```

```guess
? A computer adds four numbers for Lena. About how many such additions can one ordinary CPU core do in one second?
- About a thousand
- About a million
+ More than a billion
! A core does several billion simple steps per second. Python needs many of those steps for one addition, so a Python program does "only" some ten million per second. Lena needs two hours for a few hundred.
```

## The basics first

### A program is a recipe

A **program** is a list of instructions that a computer follows, one after the other. You know such lists: a recipe is one.

```cards
list | Ingredients | What goes in. In a program: the **input**, such as the sales of four branches
gear | Steps | What is done with it, in a fixed order. In a program: the **instructions**
cafe | The dish | What comes out. In a program: the **output**, such as the total
person | The cook | Who follows the steps. In a program: the **computer**
```

But there is one large difference. A cook thinks. If a recipe says "add salt", a cook takes a pinch, not the whole packet. **A computer never thinks.** It does exactly what is written, even if it is nonsense. It never asks "are you sure?", and it never guesses what you meant.

This has a bad side and a good side:

- The bad side: you must be exact. One missing bracket, and the program does not start.
- The good side: a correct program is correct every evening. It is never tired, and it never types 9100 instead of 910.

### Be exact: an experiment without a computer

Write down how to make a cup of tea, for somebody who takes every word literally. Your first try may be:

1. Boil water.
2. Put the tea in the cup.
3. Pour in the water.

Now read it like a computer. How much water? In what? Which tea, and is it still in its box? When does the tea come out again? A better version:

1. Put 300 ml of water into the kettle.
2. Switch the kettle on.
3. **Wait until** the water boils.
4. Put one tea bag into an empty cup.
5. Pour the water into the cup.
6. Wait 4 minutes.
7. Take the tea bag out.
8. **If** the guest wants sugar, add one spoon.
9. **Repeat** all steps **for each** guest.

Look at the bold words. They are the whole secret of programming. Every program in the world, from a calculator to a search engine, is made of these four things:

```cards
list | One after the other | Do this, then do that. The normal case
question | A decision | **If** something is true, do this. If not, do something else
clock | A repetition | Do this **for each** guest, or **while** the water is cold
box | A memory | Remember something under a name, such as `guests` or `total`
```

You will learn each of them on its own page. A fixed list of exact steps that solves a problem is called an **algorithm**. Your tea recipe is one.

:::tip[First visit?]
Do not try to learn words by heart. Read this page once, type the few lines of Python yourself, and go on. Everything comes back on later pages.
:::

## Why this matters

A team keeps 40 servers. Each month, somebody logs in to each of them and checks whether the backup exists. One month, that person is ill, and the colleague forgets server 31. In the same month, server 31 dies. There is no backup.

No tool was missing. The work was described on a page in the wiki, and it was even correct. But a person followed it, and people skip steps. A program of 20 lines would have checked all 40 servers every night and written a message when something was missing.

That is why people who run systems learn to program: not to build the next big application, but because **repeated work belongs to a machine**.

## Objectives

After this page you can:

- explain what a program, source code, an interpreter and a compiler are
- write exact steps for a small task, with decisions and repetitions
- run a Python program that is stored in a file
- say what each line of a first program does
- tell a syntax error, a runtime error and a wrong result apart

## Prerequisites

You need a Linux machine and the [first steps in the shell](/linux/01-shell/): opening a terminal, `cd`, `ls`, and creating a file with an editor. No machine yet? See [Get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice).

## Mental model

```mermaid
flowchart LR
  A["Your idea"] --> B["Source code: text that you write"]
  B --> C["Python reads it and does it"]
  C --> D["Output"]
  D -->|"not what you wanted? change the text"| B
```

Programming is this circle. You write a little, run it, look, and correct it. Nobody writes 200 lines and then starts them for the first time. Experienced people do not make fewer circles. They make **smaller** ones.

## In depth

### Your first program

Create a directory for this course, and go into it:

```bash norun
mkdir -p ~/python
cd ~/python
```

Open a new file in an editor, for example with `nano hello.py`, and type this one line:

```python title="hello.py"
print("Good morning, Blue Cup!")
```

Save it and leave the editor. In `nano`, press Ctrl+O, Enter, and then Ctrl+X. Now run it:

```bash
python3 hello.py
```

It prints:

```text
Good morning, Blue Cup!
```

That is a complete program. What happened?

1. The shell started the program `python3` and gave it the name of your file.
2. `python3` opened `hello.py` and read the text.
3. It found the word `print` with something in brackets. `print` is a **function**: a finished tool with a name. This one writes text to the screen.
4. It gave `print` the text between the quotes. The quotes are not part of the text. They only show where it begins and ends.
5. The file ended, so `python3` ended too, and the shell showed its prompt again.

What each character is for:

| Part | Meaning |
| --- | --- |
| `print` | The name of the function |
| `(` and `)` | "Do it now, with what is between us". Without them, nothing is printed |
| `"` and `"` | Start and end of a text |
| `Good morning, Blue Cup!` | The text. Here you may write what you like |

### More than one line

Python goes from top to bottom, one line after the other. Type this as `evening.py`:

```python title="evening.py"
print("Sales of today")
print(910 + 1240 + 655 + 1080)
print("Have a nice evening!")
```

```bash
python3 evening.py
```

```text
Sales of today
3885
Have a nice evening!
```

The second line has no quotes, so it is not a text but a calculation. Python calculates first and then prints the result. Now you see what the quotes do. Compare:

```python title="quotes.py"
print("910 + 1240")
print(910 + 1240)
```

```text
910 + 1240
2150
```

With quotes, Python prints the characters as they are. Without quotes, it works with them. This is the first important rule of the language: **quotes mean "this is only text, do not look inside".**

### Give things a name

Mira wants to change the numbers every day, and nobody should search for them in the middle of a formula. So we give each number a name:

```python title="total.py"
station = 910
harbour = 1240
market = 655
airport = 1080

total = station + harbour + market + airport
print("Total of today:", total)
```

```text
Total of today: 3885
```

Read `station = 910` as: "From now on, the name `station` stands for 910." The `=` is not a question and not an equation. It is an order: work out the right side, and put the name on it. Such a name is called a **variable**. The page [Values and variables](/programming/python/03-values-and-variables/) explains it completely.

`print` got two things here, separated by a comma. It prints both, with a space between them.

```scene
title What Python does with the line total = station + harbour
a box 0,0 "station" "910"
b box 0,1.2 "harbour" "1240"
p gear 50,0.6 "Python" "adds"
t box 100,0.6 "total" "not there yet"
step First the right side. Python looks up what `station` stands for. | a>p "910" blue | hi a
step Then it looks up `harbour`. | b>p "1240" blue | hi b
step It adds both numbers: 2150. | | hi p
step Only now it looks at the left side, and gives the name `total` to the result. | p>t "2150" green | hi t
```

### Comments: notes for people

Everything after a `#` until the end of the line is a **comment**. Python skips it. It is for the next person who reads the file, and that person is often you, in six months.

```python title="comment.py"
# The branch at the airport reports in the morning of the next day.
airport = 1080
print(airport)  # check by hand on Mondays
```

```text
1080
```

A good comment says **why**, because the code itself already says **what**. `x = 5  # set x to 5` helps nobody.

### Source code, interpreter, compiler

The text in `hello.py` is called **source code**. A CPU cannot read it. A CPU understands only **machine code**: numbers that mean "add", "copy" or "jump". So somebody must translate. There are two basic ways, and you can imagine a book in a foreign language:

```scene
title Two ways from your text to the CPU
s1 file 0,0 "hello.go" "source code"
c gear 35,0 "Compiler" "translates once"
m chip 68,0 "Program" "machine code"
x1 run 100,0 "Runs" ""
s2 file 0,1.4 "hello.py" "source code"
i person 50,1.4 "Interpreter" "always present"
x2 run 100,1.4 "Runs" ""
s1>c "" blue
c>m "" blue
m>x1 "" green
s2>i "" orange
i>x2 "line by line" green
```

- A **compiler** translates the whole book **before** you read it. The result is a new file with machine code. You can run it without the compiler. C, Go and Rust work like this.
- An **interpreter** sits beside you and translates **while** you read. There is no second file for you to handle, but the interpreter must be there each time. Python works like this, and the program `python3` is the interpreter.

| | Compiler | Interpreter |
| --- | --- | --- |
| Start after a change | Translate first, then run | Run at once |
| Speed of the program | Very high | Lower |
| Needed on the server | Only the finished program | The interpreter, in a fitting version |
| Many mistakes are found | Before the start | While running, when the line is reached |

The last row matters most in daily work. A Python program can run for a week and then fail in a line that was never reached before. Tests are the answer to that, and they get their own page.

(To be exact: Python also translates your file into an internal form first, called **bytecode**, and then runs that. You do not see it. A later part of the course opens this box.)

### Three kinds of mistakes

Everybody makes mistakes, every day. What makes you fast is to know **which kind** is in front of you.

**1. The syntax error: Python cannot read it.** The **syntax** is the grammar of the language. Here, a bracket is missing at the end:

```python title="broken1.py"
print("Good morning")
print("Sales of today"
```

```text
  File "/home/mira/python/broken1.py", line 2
    print("Sales of today"
         ^
SyntaxError: '(' was never closed
```

(In your output, the path of your own directory stands in the first line. That is the case in all examples.)

```text title="The last line again"
SyntaxError: '(' was never closed
```

Notice what is **not** there: "Good morning". Python reads the whole file first. If the grammar is wrong anywhere, it runs nothing at all.

**2. The runtime error: Python can read it, but cannot do it.** Also called an **exception**:

```python title="broken2.py"
print("Good morning")
print(910 / 0)
print("Good evening")
```

```text
Good morning
Traceback (most recent call last):
  File "/home/mira/python/broken2.py", line 2, in <module>
    print(910 / 0)
          ~~~~^~~
ZeroDivisionError: division by zero
```

This looks worse than it is. Read it from the bottom: the **last line** says what is wrong. The line with `File` says **where**: in line 2. Below it stands this line of your program, and the marks `~~~~^~~` point at the exact place. The next page explains such messages completely.

Now the first line did run. Then came a division by zero, which has no result, and Python stopped. "Good evening" was never printed.

**3. The logic error: Python does it, and it is wrong.** This is the worst one, because nobody tells you:

```python title="broken3.py"
# The average sales of our four branches
print(910 + 1240 + 655 + 1080 / 4)
```

```text
3075.0
```

(The `.0` is normal: a division in Python always gives a number with decimals.)

An average of 3075, although the best branch sold only 1240? Python did exactly what is written there. A division comes before an addition, as in school, so only 1080 was divided. Right is `(910 + 1240 + 655 + 1080) / 4`, which is 971.25.

```cards
no | Syntax error | The grammar is wrong. **Nothing** runs. Easy to find: Python shows the place
bolt | Runtime error | A step is impossible. Everything **before** it did run. Python shows the line
eye | Logic error | No message, but a wrong result. You find it only if you **check the result** against something you know
```

:::caution[The habit that saves you]
Before you run a program, think about what should come out. For the average, "somewhere between 655 and 1240" is enough. Then a 3075 jumps at you.
:::

### How to split a problem

A blank file is frightening. "Write a program for the evening report" is too big for one step. So cut it until each piece is small enough to do. Always ask these questions, in this order:

1. **What comes out?** Write an example by hand. For Mira: `Total of today: 3885`.
2. **What goes in?** Four numbers, one per branch.
3. **How would I do it with paper?** Take the first number, add the second one, and so on.
4. **What can go wrong?** A branch sends nothing. A branch sends the same list twice.
5. **What is the smallest version that is useful?** One total for four fixed numbers. That is `total.py` above, and it already works.

Then add **one** thing at a time, and run it after each one. This way you always know which change broke it: the last one.

### Why Python?

There are hundreds of languages. Python is a good first one for people who run systems:

- It reads almost like English, so you fight with the problem and not with the language.
- Nearly every Linux server has it, because parts of the system are written in it.
- For nearly every task there is a finished part: for web addresses, for AWS, for Kubernetes, for spreadsheets.

It also has limits, and you should know them from the start. It is slower than Go or Rust, often by a factor of 10 to 100 for pure calculation. A program needs a Python interpreter on the server. And many mistakes show up only while the program runs. For a report, a check or an automation, none of this hurts.

```fact
The name has nothing to do with the snake.
Guido van Rossum, who published Python in 1991, was a fan of the British comedy group Monty Python. That is why examples in the documentation are full of spam and eggs.
```

## Worked example

**Problem:** the airport branch was closed on two of seven days this week and sold 5400 in total. Mira asks: "How much do they sell on an open day?"

1. **What comes out?** One number. My estimate: a bit more than 1000, since 5400 divided by 5 is about that.
2. **What goes in?** The total, the days of the week, and the closed days. I give each a name, because next week other numbers come:

   ```python title="airport.py"
   total = 5400
   days = 7
   closed = 2

   open_days = days - closed
   print("Per open day:", total / open_days)
   ```

   ```text
   Per open day: 1080.0
   ```

3. **Check:** 1080 is close to the estimate, and 5 times 1080 is 5400. Good. The `.0` is there because a division in Python always gives a number with decimals.
4. **What can go wrong?** If the branch was closed on all seven days, `open_days` is 0, and we get the error with the division by zero. I know this now, and I can handle it as soon as I have learned decisions.

Notice step 1. The estimate came **before** the program.

## Demo lab

Files are in
[`labs/programming/python/01-first-program`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/01-first-program). You can also create the file yourself. It takes 10 minutes.

1. In `~/python`, create `week.py`. Give names to the sales of three days: `monday` is 910, `tuesday` is 875, and `wednesday` is 1002.
2. Print the text `Three days:` and the sum of the three. Expected:

   ```text title="Example run"
   Three days: 2787
   ```

3. Break it on purpose: remove the last bracket. Run it, and read the message. Which line does it name? Put the bracket back.
4. Break it in another way: write `mondy` instead of `monday` in the sum. Expected: the last line of the message is `NameError: name 'mondy' is not defined. Did you mean: 'monday'?`
5. Repair it, and run it a last time. Expected: the line from step 2.

There is nothing to clean up. Keep the directory `~/python` for the next pages.

## Exercises

**Recall**

1. What is source code?
2. What is the difference between an interpreter and a compiler?
3. A program prints its first two lines and then an error message. Was it a syntax error?

**Apply**

4. Write a program that prints your name on one line and the result of 24 times 365 on the next. The sign for multiplication is `*`.
5. Mira buys 12 bags of coffee for 18 each and 5 boxes of cups for 7 each. Print the text `To pay:` and the amount. Use names for the four numbers.
6. Write exact steps, in English, for: "Find the largest of five numbers that are written on five cards. You may look at only one card at a time."

**Troubleshoot**

7. `print("Total)` gives an error. Why?
8. A program contains `print("total")`, but it should show the number behind the name `total`. What is wrong?
9. This should print the average of 10 and 20, but prints 20.0: `print(10 + 20 / 2)`. Repair it.

**Design**

10. Lena wants a program for her evening report. Write down what goes in, what comes out, and three things that can go wrong.
11. Name one task in your own week that a program should do, and one that it should not. Give a reason for each.
12. A colleague wants to write the complete report program, 300 lines, before the first run. What do you suggest, and why?

<details>
<summary>Solutions</summary>

1. The text of a program, as a person writes it.
2. A compiler translates the whole program before it runs, into a new file. An interpreter reads the source code and carries it out while it runs, and must be present each time.
3. No. With a syntax error, nothing runs at all. It was a runtime error.
4. ```python
   print("Lena")
   print(24 * 365)
   ```

   ```text
   Lena
   8760
   ```

5. ```python
   bags = 12
   bag_price = 18
   boxes = 5
   box_price = 7
   print("To pay:", bags * bag_price + boxes * box_price)
   ```

   ```text
   To pay: 251
   ```

6. Take the first card and remember its number as "largest so far". For each other card: look at it. If its number is larger than "largest so far", remember this number instead. After the last card, "largest so far" is the answer. This is a real algorithm, and you will write it in Python soon.
7. The closing quote is missing, so Python cannot see where the text ends. It is a syntax error.
8. The quotes. With them, it is only a text. `print(total)` shows the value.
9. `print((10 + 20) / 2)`. The division would otherwise come first.
10. In: one list per branch and the date. Out: one line with the total, perhaps one line per branch. Wrong: a list is missing, a list arrives twice, a number is unreadable or impossible, such as 9100.
11. A good answer has a reason with **repetition** and **fixed rules** for the program, and with **judgement** or "I do it once" for the person.
12. Start with the smallest useful version, for one branch, and run it after each small change. Otherwise, all mistakes appear together, and nobody knows which line causes which.

</details>

## Break-fix scenario

Time limit: 10 minutes. Copy `broken.py` from the lab directory into `~/python`, or type it:

```python title="broken.py" norun
# Evening report of the Blue Cup
print("Evening report"
station = 910
harbour = 1240
print("Total:", station + harbor)
print("Average:", station + harbour / 2)
```

**What Lena reports:** "It does not start. And I do not trust the average, even if you get it to run."

There are three mistakes, one of each kind. The right output is:

```text title="Example run"
Evening report
Total: 2150
Average: 1075.0
```

<details>
<summary>Solution</summary>

1. **Syntax error:** the closing bracket is missing in line 2. Python says `'(' was never closed` and runs nothing.
2. **Runtime error:** after the repair, line 5 stops with a `NameError`, because `harbor` is not `harbour`. Names must be written the same way every time.
3. **Logic error:** now it runs, but the average is 1530.0, larger than both numbers. The sum needs brackets: `(station + harbour) / 2`.

Python found the first two. Only a person who thinks about the result finds the third.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a computer do if an instruction is allowed but makes no sense?
- It asks you what you mean
+ It does exactly what is written
- It skips the instruction
! It never guesses. That is why you check the result.

? Type the command that runs the program `report.py` in the current directory.
= python3 report.py
! You start the interpreter and give it the name of the file.

? What does `print("2 + 3")` print?
- `5`
+ `2 + 3`
- An error
! Quotes mean: this is only text.

? What does `print(2 + 3 * 4)` print? Type it.
= 14
! The multiplication comes first, as in school.

? Which kind of mistake gives no message at all?
- A syntax error
- A runtime error
+ A logic error
! The program runs and shows a wrong result.

? A file has 50 correct lines. In line 51, a bracket is missing. What does Python run?
+ Nothing
- Lines 1 to 50
- Everything except line 51
! It checks the grammar of the whole file before it starts.

? Type the character that starts a comment.
= #
! Python skips everything after it, up to the end of the line.

? What does `total = 5 + 5` do?
- It asks whether `total` is 10
- It prints 10
+ It gives the name `total` to the value 10
! The right side is worked out first. Nothing is printed without `print`.

? Which program must be on a server to run a Python file?
- A compiler for Python
+ The Python interpreter
- No other program
! `python3` reads your file each time it runs.

? You changed three things, and now the program fails. What would have helped?
- A faster computer
+ Running it after each change
- More comments
! With one change at a time, the last one is the cause.
```

## Common mistakes

- **Copying instead of typing.** Reading code feels like understanding it. Type the examples yourself in the first weeks, because your fingers and eyes must learn the brackets and quotes.
- **Not reading the message.** Beginners see "error" and change something at random. The last line says what happened, nearly always in plain words.
- **Changing five things at once.**
- **Believing the output because there is output.** A number on the screen is not yet a correct number.

## In production

- Most programs around servers are small: checks, reports, clean-up jobs. Often 20 to 200 lines, and often Python.
- The interpreter is part of what you deliver. A container for a Python program contains Python in one fixed version, plus your files.
- In a pipeline, a machine runs your program after each change, together with tests. That is the circle from the mental model, automated.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: first program](/programming/go/01-first-program/) | A compiler translates everything once, before the start. You give away one finished file, and the other machine does not need Go |
| [Rust: first program](/programming/rust/01-first-program/) | The same way, with a stricter compiler that refuses many mistakes that Python would show only while running |

## Oral questions

1. *What happens between `python3 hello.py` and the output?* Strong answer: the shell starts the interpreter, which reads the file, checks the grammar, translates it to bytecode, and runs it from top to bottom. ([Your first program](#your-first-program))
2. *Interpreter or compiler: what does it mean for operations?* Strong answer: what must be on the server, when mistakes show up, start and speed. ([Source code, interpreter, compiler](#source-code-interpreter-compiler))
3. *Name three kinds of mistakes and how you find each.* Strong answer: syntax before the start, runtime at the line, logic only by checking against a known result. ([Three kinds of mistakes](#three-kinds-of-mistakes))
4. *How do you begin with a task that seems too big?* Strong answer: output first, input, by hand, what can go wrong, smallest useful version. ([How to split a problem](#how-to-split-a-problem))
5. *When would you not automate something?* Strong answer: done once, needs judgement, or the program costs more than it saves.

## Cheat sheet

| What | How |
| --- | --- |
| Run a program | `python3 FILE.py` |
| Print a text | `print("text")` |
| Print a result | `print(5 * 7)` |
| Print a text and a value | `print("Total:", total)` |
| Give a value a name | `total = 910` |
| Comment | `# for people` |
| Calculate | `+` `-` `*` `/`, brackets first |

Four parts of every program: one after the other, decision, repetition, memory. Three kinds of mistakes: syntax, runtime, logic.

## Primary sources

- [The Python tutorial: an informal introduction](https://docs.python.org/3/tutorial/introduction.html)
- [`print()`](https://docs.python.org/3/library/functions.html#print)
- [General Python FAQ: why is it called Python?](https://docs.python.org/3/faq/general.html)

```next
You have written programs, broken them on purpose, and repaired them again.
You send `total.py` to Lena. Two minutes later she writes: "It says *command not found*. And yesterday it said something with *Permission denied*." On your machine, it works.
/programming/python/02-running-python/ | Running Python
```
