---
title: Decisions and loops
description: if, elif and else, what counts as true, for and while, break and continue, match, and loops that end when they should.
sidebar:
  label: Decisions and loops
  order: 5
---

*Tested with Python 3.14.6. Time: about 90 minutes with the lab.*

```story
Your program handles one line and ends. Lena starts it four times each evening. "It is better than before," she says politely.
Then a guest pays 10 for something that costs 10.50, and the cash desk says: "Change: -1 and 50 cents." The guest waits for the money.
Your program can calculate. It cannot **think about** what it has calculated. Today it learns to.
```

```guess
? How often does this print something: `for n in range(1, 4): print(n)`?
- Four times
+ Three times
- Once
! It prints 1, 2 and 3. The end is not included, exactly as with a slice of a text. This rule is everywhere in Python.
```

## The basics first

### A decision: `if`

```python title="change.py"
change = -50

if change < 0:
    print("Not enough money!")
    print("Still missing:", -change, "cents")
else:
    print("Change:", change, "cents")

print("Next guest, please.")
```

```text
Not enough money!
Still missing: 50 cents
Next guest, please.
```

Read it aloud. It is nearly English. Then look at the form, because Python is strict here:

1. After `if` comes a question whose answer is `True` or `False`. Then a **colon**.
2. The lines below are moved to the right by **four spaces**. This is the **block**. It runs only if the answer is `True`.
3. `else:` stands under the `if`, with a colon, too. Its block runs if the answer is `False`.
4. The last line is not moved to the right. So it belongs to nobody, and it always runs.

In most languages, brackets show what belongs together. In Python, **the spaces do**. What your eyes see is what the computer does:

```boxes
title The spaces on the left decide what belongs to the if
row Always
seg if change < 0: | the question | blue
row 4 spaces
seg print("Not enough money!") | only if True | green
row Always
seg else: | otherwise | blue
row 4 spaces
seg print("Change:", change) | only if False | orange
row Always
seg print("Next guest, please.") | belongs to nobody, always runs | gray
```

:::note[Four spaces, no tabs]
Set your editor to insert four spaces when you press Tab. A mix of tabs and spaces looks right and is not. Python then stops with `TabError`. In `nano`, put `set tabsize 4` and `set tabstospaces` into `~/.nanorc`.
:::

### A repetition: `for`

"Do this **for each** branch":

```python title="branches.py"
for branch in ["station", "harbour", "market"]:
    print("Report for", branch)
print("Finished.")
```

```text
Report for station
Report for harbour
Report for market
Finished.
```

The square brackets hold a **list**, several values in a row. It has its own page, the next one. The `for` line says: take one value after the other, tie the name `branch` to it, and run the block.

```scene
title The name branch moves from value to value
l list 0,0.6 "The list" "three values"
b letter 50,0.6 "branch" "a name tag"
p gear 100,0.6 "The block" "print(...)"
step First round: `branch` is tied to `"station"`, and the block runs. | l>b "station" blue ; b>p "" green | hi b
step The end of the block. Python goes back up and takes the next value. | l>b "harbour" blue ; b>p "" green | hi b
step And again. | l>b "market" blue ; b>p "" green | hi b
step Nothing is left. The loop ends, and Python goes on with the line after the block. | | hi l
```

### A repetition until something changes: `while`

"**While** the water is cold, wait." You use `while` if you do not know before how many rounds there will be:

```python title="boil.py"
temperature = 20

while temperature < 100:
    temperature = temperature + 30
    print("Now it has", temperature)

print("Tea!")
```

```text
Now it has 50
Now it has 80
Now it has 110
Tea!
```

Before **each** round, Python asks the question again. As soon as the answer is `False`, it goes on below the block. If nothing in the block ever changes the answer, the loop never ends. Then you press Ctrl+C.

```cards
question | `if` | Once or not at all
list | `for` | Once for each thing. You know the things
clock | `while` | Again and again, until the answer changes
```

:::tip[First visit?]
Learn `if` with `else`, `for` over a list, and `while` with a counter. `match`, `else` at a loop, and `enumerate` are comfortable extras. Come back to them.
:::

## Why this matters

A script should delete temporary files and wait until a service answers. It contained `while not ready:` and no limit. One night, the service did not come back. The script asked 3000 times per second, wrote each failure into a log, and after five hours the log had filled the disk. Now ten services were down instead of one.

A loop without an end, a check that is never true, an `else` in the wrong column: these are the typical mistakes in automation, and they are expensive, because a computer repeats a mistake very quickly.

## Objectives

After this page you can:

- write decisions with `if`, `elif` and `else`, also with several conditions
- say what counts as true and what as false
- choose between `for` and `while`
- use `range`, `enumerate`, `break` and `continue`
- write a loop that waits for something, with a limit and pauses
- find an endless loop and a mistake in the indentation

## Prerequisites

- [Values and variables](/programming/python/03-values-and-variables/): comparisons, `and`, `or`, `not`
- [Text](/programming/python/04-text/): `split`, `strip`, f-strings

## Mental model

```mermaid
flowchart TB
  S["next line"] --> Q{"Question: True or False?"}
  Q -->|True| B["Block"]
  Q -->|False| N["Line after the block"]
  B -->|"if: go on"| N
  B -->|"while: ask again"| Q
```

A program is a finger that moves over the lines. Without decisions, it goes straight down. `if` lets it skip lines, and a loop lets it jump back up. If you do not understand a program, take a pencil, be the finger, and write down the values in each round. This is the oldest method to find a bug, and still one of the best.

## In depth

### More than two ways: `elif`

```python title="disk.py"
used = 87

if used >= 95:
    print("CRITICAL: call somebody")
elif used >= 80:
    print("WARNING: look at it today")
elif used >= 60:
    print("NOTICE: plan more space")
else:
    print("OK")
```

```text
WARNING: look at it today
```

`elif` means "else if". Python goes from top to bottom and takes the **first** fitting block, and only this one. 87 is also larger than 60, but this question is never asked.

So the order matters. If `used >= 60` stood first, a disk with 99 percent would only get a "notice". **Put the strictest question first.**

Now compare it with several single `if`:

```python title="wrong.py"
used = 97

if used >= 95:
    print("CRITICAL")
if used >= 80:
    print("WARNING")
```

```text
CRITICAL
WARNING
```

These are two independent questions, and both answers are yes. Use `elif` if only one of the cases can be true. Use several `if` if the questions have nothing to do with each other.

### Conditions with several parts

```python title="open.py"
hour = 19
day = "Sunday"

if day == "Saturday" or day == "Sunday":
    print("weekend")

if day in ("Saturday", "Sunday"):
    print("weekend, shorter")

if not 7 <= hour < 18:
    print("closed")
```

```text
weekend
weekend, shorter
closed
```

The typical mistake: `if day == "Saturday" or "Sunday":`. It sounds right in English. Python reads it as `(day == "Saturday") or ("Sunday")`, and a text that is not empty counts as true. So the condition is **always** true. Write the comparison twice, or use `in`.

Python is lazy, in a good sense. In `a and b`, if `a` is false, the result is clear, and `b` is not looked at. In `a or b`, the same happens if `a` is true. This is called **short-circuit**. The result is the value at which Python stopped, and not always `True` or `False`:

```python
print("" or "nobody")
print("Lena" or "nobody")
print("prod" and "eu-west")
```

```text
nobody
Lena
eu-west
```

So `name or "nobody"` means "the name, or if it is empty, `nobody`". You will see this often. The short-circuit can also protect you:

```python
days = 0
total = 0
if days > 0 and total / days > 1000:
    print("good week")
else:
    print("no data, or a quiet week")
```

```text
no data, or a quiet week
```

The division by zero never happens, because the first part already said no. In the other order, the program would crash.

### What counts as true

You can put any value after `if`, not only a `bool`. Python then asks: "is there something?"

| Counts as false | Counts as true |
| --- | --- |
| `False`, `None` | `True` |
| `0`, `0.0` | Every other number, also `-1` |
| `""`, the empty text | Every other text, also `" "`, `"0"` and `"False"` |
| An empty list, an empty dictionary | One with content |

So this is the usual way to ask for an empty input:

```python
name = ""
if not name:
    print("Please type a name")
```

```text
Please type a name
```

:::caution[Zero is not nothing]
`if sales:` is false for `None`, and also for `0`. If a branch was open and sold nothing, this treats it like a missing report. If you mean "has a value arrived?", write `if sales is not None:`.
:::

### Leave early instead of nesting

Blocks can stand in blocks, each four spaces further to the right. After the third level, nobody understands it any more:

```python title="nested.py"
line = "station;910"

if line:
    if ";" in line:
        branch, sales = line.split(";")
        if sales.isdecimal():
            print("ok", branch, sales)
        else:
            print("not a number")
    else:
        print("no separator")
else:
    print("empty")
```

```text
ok station 910
```

(`isdecimal()` is true if a text consists only of the digits 0 to 9, or the digits of another script. A minus sign or a decimal point makes it false, so it fits only whole numbers from 0 on. A better way comes on the page about [errors](/programming/python/10-errors/). There is also `isdigit()`. It accepts characters such as `²` too, with which `int()` then fails.) Turn the questions around, and ask for the **problems** first. Then the normal case stands at the end, without nesting:

```python title="flat.py"
line = "station;910"

if not line:
    print("empty")
elif ";" not in line:
    print("no separator")
elif not line.split(";")[1].strip().isdecimal():
    print("not a number")
else:
    branch, sales = line.split(";")
    print("ok", branch, sales)
```

```text
ok station 910
```

### A short decision in one line

```python
sales = 910
status = "good" if sales > 800 else "weak"
print(status)
```

```text
good
```

The first value is used if the condition is true, otherwise the last one. It is good for small things. Do not put one into another.

### Count: `range`

```python title="count.py"
for n in range(3):
    print("Round", n)

print(list(range(1, 6)))
print(list(range(0, 100, 25)))
print(list(range(5, 0, -1)))
```

```text
Round 0
Round 1
Round 2
[1, 2, 3, 4, 5]
[0, 25, 50, 75]
[5, 4, 3, 2, 1]
```

- `range(3)` gives 0, 1, 2: three numbers, beginning with zero.
- `range(1, 6)` begins with 1 and ends **before** 6.
- The third value is the step. With a negative step, it counts down.

A `range` does not hold all numbers in memory. It gives out one after the other, so `range(1_000_000_000)` costs nothing. `list(...)` is here only to show all of them at once.

### Each thing with its number: `enumerate`

Coming from other languages, people write `for i in range(len(branches))` and then `branches[i]`. In Python, go directly over the things. If you need the number as well, take `enumerate`:

```python title="menu.py"
branches = ["station", "harbour", "market"]
for number, branch in enumerate(branches, start=1):
    print(f"{number}. {branch}")
```

```text
1. station
2. harbour
3. market
```

Two lists side by side? `zip` gives you one of each per round, as a zip fastener does:

```python title="zip.py"
branches = ["station", "harbour", "market"]
sales = [910, 1240, 655]
for branch, amount in zip(branches, sales, strict=True):
    print(f"{branch:<10}{amount:>6}")
```

```text
station      910
harbour     1240
market       655
```

`strict=True` makes it an error if the lists have different lengths. Without it, `zip` silently stops at the shorter one, and the last branches are missing in your report.

### Collect a result in a loop

Nearly every loop that calculates has the same three parts: a start value **before**, a change **inside**, and the use **after**:

```python title="sum.py"
total = 0
largest = None

for amount in [910, 1240, 655, 1080]:
    total += amount
    if largest is None or amount > largest:
        largest = amount

print(total, largest)
```

```text
3885 1240
```

Follow it with a pencil:

| Round | `amount` | `total` after it | `largest` after it |
| --- | --- | --- | --- |
| before | | 0 | None |
| 1 | 910 | 910 | 910 |
| 2 | 1240 | 2150 | 1240 |
| 3 | 655 | 2805 | 1240 |
| 4 | 1080 | 3885 | 1240 |

This is the algorithm with the five cards from the first page. Why does `largest` begin with `None` and not with 0? Because with 0, the result would be wrong for a list with only negative numbers. (Python has `sum()` and `max()` for exactly this. But you must be able to write it yourself, because the next question will be one for which there is no ready function.)

### Stop, skip: `break` and `continue`

```python title="log.py"
lines = ["ok", "", "ok", "ERROR disk full", "ok"]

for line in lines:
    if not line:
        continue
    if line.startswith("ERROR"):
        print("Found:", line)
        break
    print("read:", line)
```

```text
read: ok
read: ok
Found: ERROR disk full
```

- `continue`: this round is over, go to the next one. The empty line is skipped.
- `break`: the whole loop is over. The last `"ok"` is never read.

`break` leaves only the **innermost** loop. If loops are inside each other, the outer one goes on.

A loop can have an `else`, too. It runs if the loop came to its natural end, **without** `break`. The name is unlucky. Read it as "if nothing was found":

```python title="find.py"
for port in [80, 443, 8080]:
    if port == 22:
        print("SSH is open")
        break
else:
    print("no SSH")
```

```text
no SSH
```

### Wait for something, but not forever

This is the loop that you will write most often in operations: ask again until a service answers. Do it with a limit and with pauses:

```python title="wait.py"
import time

answers = ["down", "down", "up", "up", "up"]  # stands for a real check
limit = 5
wait = 0.1

for attempt in range(1, limit + 1):
    status = answers[attempt - 1]
    print(f"attempt {attempt}: {status}")
    if status == "up":
        print("ready")
        break
    time.sleep(wait)
    wait = wait * 2
else:
    print("gave up after", limit, "attempts")
```

```text
attempt 1: down
attempt 2: down
attempt 3: up
ready
```

Four things make it safe:

1. **A limit.** `for` with a `range` always ends.
2. **A pause.** `time.sleep` waits for a number of seconds and uses no CPU meanwhile.
3. **Growing pauses.** The wait doubles each time: 0.1, 0.2, 0.4 and so on. A service that is just starting is not disturbed by hundreds of questions. This is called **exponential backoff**.
4. **A clear end if it fails.** The `else` says so. A script that simply goes on is worse than one that stops.

### `while True` with an exit in the middle

Sometimes, the natural place for the question is in the middle: first ask the user, then check. Then you write a loop that would never end, and leave it with `break`:

```python title="ask.py"
while True:
    answer = input("Sales (empty line to end): ")
    if not answer:
        break
    if not answer.isdecimal():
        print("Please type a whole number.")
        continue
    print("Thank you:", int(answer))
```

```bash
printf '910\nabc\n1240\n\n' | python3 ask.py
```

```text
Sales (empty line to end): Thank you: 910
Sales (empty line to end): Please type a whole number.
Sales (empty line to end): Thank you: 1240
Sales (empty line to end):
```

(Here, `printf` types for us, so the input itself is not visible, and the questions stand in one line with the answers.) This is a good form. `while True` is dangerous only if there is no `break` that is sure to be reached.

### `match`: one value, many cases

If you compare **one** value with many possibilities, `match` is easier to read than a long chain of `elif`:

```python title="match.py"
for status in [200, 204, 404, 503, 999]:
    match status:
        case 200:
            text = "ok"
        case 201 | 202:
            text = "accepted"
        case 204:
            text = "ok, without content"
        case 404:
            text = "not found"
        case code if 500 <= code < 600:
            text = f"error {code} on the server"
        case _:
            text = "unknown"
    print(status, text)
```

```text
200 ok
204 ok, without content
404 not found
503 error 503 on the server
999 unknown
```

- `|` means "or".
- `case code if ...` ties a name to the value and asks an extra question.
- `_` fits everything. It belongs at the end.

`match` can do more. It can look into the **shape** of data, and take it apart at the same time:

```python title="command.py"
for line in ["start web", "stop", "copy a.txt b.txt", "dance now"]:
    match line.split():
        case ["start", name]:
            print("starting", name)
        case ["stop"]:
            print("stopping everything")
        case ["copy", source, target]:
            print(f"copying {source} to {target}")
        case [other, *rest]:
            print("I do not know", other)
```

```text
starting web
stopping everything
copying a.txt to b.txt
I do not know dance
```

`["start", name]` fits a list with exactly two entries whose first one is `"start"`. The second gets the name `name`. `*rest` takes everything that is left.

After you know [dictionaries](/programming/python/07-dictionaries-and-sets/), come back for one more form. `case {"type": "alert", "host": str(host)}:` fits a dictionary that has these two keys, in which `type` is `"alert"` and `host` is a text. Other keys in it do not matter. This is very practical for messages from other programs. (So `case {}:` fits **every** dictionary, not only an empty one.)

:::caution[A trap with names]
`case limit:` does **not** compare with your variable `limit`. It fits everything, and ties the name `limit` to it. In a `case`, write real values, or use `case x if x == limit:`.
:::

### Loops in loops, and what they cost

```python title="pairs.py"
for a in ["beans", "cafe2"]:
    for b in ["db", "web", "mail"]:
        print(a, "->", b)
```

```text
beans -> db
beans -> web
beans -> mail
cafe2 -> db
cafe2 -> web
cafe2 -> mail
```

For each of the 2 outer values, the inner loop runs 3 times: 6 rounds. With 10 servers and 10 targets, it is 100. With 10,000 and 10,000, it is 100 million. That takes several seconds even if nothing happens in it, and minutes or hours if each round does real work. The program was quick in the test. When something becomes slow, look for a loop in a loop first. The page about [dictionaries](/programming/python/07-dictionaries-and-sets/) shows how to get rid of most of them.

## Worked example

**Problem:** the branches send several lines. Some are broken. Lena wants the total of the good lines, and a list of the bad ones, with their numbers.

1. **What comes out?** For each bad line, its number and the reason. At the end, the total and how many lines were good.
2. **By hand:** I take a line. If it is empty, I skip it. If there is no `;`, or no number after it, I note it as bad. Otherwise, I add.
3. **What are my memories?** `total` and `good`, both begin with 0.
4. **Write it, with the problems first:**

   ```python title="report.py"
   text = """harbour;1240
   STATION ; 910

   market
   airport;ten
   market;655"""

   total = 0
   good = 0

   for number, line in enumerate(text.splitlines(), start=1):
       line = line.strip()
       if not line:
           continue

       branch, separator, sales = line.partition(";")
       sales = sales.strip()

       if not separator:
           print(f"line {number}: no separator: {line!r}")
           continue
       if not sales.isdecimal():
           print(f"line {number}: not a number: {sales!r}")
           continue

       total += int(sales)
       good += 1

   print(f"{good} good lines, total {total}")
   ```

   ```text
   line 4: no separator: 'market'
   line 5: not a number: 'ten'
   3 good lines, total 2805
   ```

   `splitlines()` cuts a text into its lines. `!r` in an f-string shows a text with its quotes, so you can see spaces and empty texts.

5. **Check by hand:** 1240 + 910 + 655 = 2805. And three good lines. Right.
6. **Look at the structure.** All problems leave the round with `continue`. What stands at the end of the block is the normal case, and it has no nesting.

The important decision was not technical: **a bad line does not stop the report, but it does not disappear either.** It is shown, with its number. A program that silently skips bad data is worse than one that crashes.

## Demo lab

Files are in
[`labs/programming/python/05-decisions`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/05-decisions).

You build a small cash desk, `desk.py`, in four steps. Run it after each one.

1. In a loop, ask `Price in cents: `. An empty input ends the loop. For everything that is not a whole number, print `Not a number` and ask again. Add the prices.
2. After the loop, print the total, for example `Total: 7.70`.
3. Ask `Paid in cents: `. (You may trust this input.) If it is too little, print `Still missing: 2.70`. If it is exact, print `Thank you`. Otherwise, print `Change: 2.30`.
4. Print the change in coins. The coins are 200, 100, 50, 20, 10 and 5 cents. For each kind that is needed, print one line, such as `1 x 200`. Use `//` and `%` in a loop.

   ```text title="Example run"
   Price in cents: 350
   Price in cents: abc
   Not a number
   Price in cents: 420
   Price in cents:
   Total: 7.70
   Paid in cents: 1000
   Change: 2.30
   1 x 200
   1 x 20
   1 x 10
   ```

5. Run `python3 check.py ~/python/desk.py` from the lab directory. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```python title="desk.py" norun
total = 0

while True:
    answer = input("Price in cents: ").strip()
    if not answer:
        break
    if not answer.isdecimal():
        print("Not a number")
        continue
    total += int(answer)

print(f"Total: {total / 100:.2f}")
paid = int(input("Paid in cents: "))
change = paid - total

if change < 0:
    print(f"Still missing: {-change / 100:.2f}")
elif change == 0:
    print("Thank you")
else:
    print(f"Change: {change / 100:.2f}")
    for coin in [200, 100, 50, 20, 10, 5]:
        count = change // coin
        change = change % coin
        if count > 0:
            print(f"{count} x {coin}")
```

The calculation is done in whole cents. Only the text for people is divided by 100.

</details>

## Exercises

**Recall**

1. How does Python know which lines belong to an `if`?
2. Which of these count as false: `0`, `"0"`, `""`, `None`, `" "`?
3. What is the difference between `break` and `continue`?

**Apply**

4. Print the numbers from 1 to 15. For multiples of 3, print `Fizz` instead, for multiples of 5 `Buzz`, and for multiples of both `FizzBuzz`. (This is a famous interview question.)
5. Count how many words in `"error ok ok error ok timeout error"` are `error`. Use a loop, not `count`.
6. Print a small bar chart for the sales 910, 1240 and 655: one `#` for each full 100.

**Troubleshoot**

7. This never ends. Why?

   ```python norun
   n = 10
   while n > 0:
       print(n)
   n = n - 1
   ```

8. `if status == 200 or 201:` lets every status through. Explain and repair it.
9. `for i in range(1, 10)` should print ten numbers, but prints nine. Give two repairs.

**Design**

10. A script waits until a database is ready. Which limit, which pauses and which end do you choose for a pipeline that may take 10 minutes in total?
11. A file with 5000 lines has 3 bad ones. Should the program stop or go on? Name one case for each.
12. Rewrite in words, without nesting: "If the user exists, then if the password is right, then if the account is active, log in, otherwise say locked, otherwise say wrong password, otherwise say unknown."

<details>
<summary>Solutions</summary>

1. By the spaces at the beginning of the lines. All lines of a block have the same amount.
2. `0`, `""` and `None`. The texts `"0"` and `" "` are not empty.
3. `break` ends the whole loop. `continue` ends only this round.
4. ```python
   for n in range(1, 16):
       if n % 15 == 0:
           print("FizzBuzz", end=" ")
       elif n % 3 == 0:
           print("Fizz", end=" ")
       elif n % 5 == 0:
           print("Buzz", end=" ")
       else:
           print(n, end=" ")
   print()
   ```

   ```text
   1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz
   ```

   The strictest question comes first. With 3 at the top, you would never see `FizzBuzz`.

5. ```python
   count = 0
   for word in "error ok ok error ok timeout error".split():
       if word == "error":
           count += 1
   print(count)
   ```

   ```text
   3
   ```

6. ```python
   for sales in [910, 1240, 655]:
       print(f"{sales:>5} " + "#" * (sales // 100))
   ```

   ```text
     910 #########
    1240 ############
     655 ######
   ```

7. The last line is not in the block. `n` stays 10 forever. Move it four spaces to the right.
8. Python reads `(status == 200) or 201`, and 201 counts as true. Write `if status in (200, 201):`.
9. `range(1, 11)`, or `range(10)` with `print(i + 1)`.
10. For example: pauses of 1, 2, 4, 8, 16 and then 30 seconds each, at most 5 minutes in total, then a clear message and an exit code that is not 0. The limit must be clearly below that of the pipeline, so that your message appears, and not only "job was cancelled".
11. Stop: transfers of money, or a list of user accounts to delete, where half a job is worse than none. Go on, and report: statistics from a log.
12. Unknown user: say so, end. Wrong password: say so, end. Not active: say locked, end. Otherwise, log in. (A real login does **not** tell whether the name or the password was wrong, because that helps attackers.)

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory checks disks and prints one state per disk:

```python title="broken.py" norun
disks = ["root 42", "data 97", "", "backup 81", "logs n/a", "cache 60"]
critical = 0

for disk in disks:
    if not disk:
        break
    name, used = disk.split()
    if not used.isdecimal():
        print(name, "unknown")
    used = int(used)
    if used >= 60:
        print(name, "NOTICE")
    elif used >= 80:
        print(name, "WARNING")
    elif used >= 95:
        print(name, "CRITICAL")
        critical += 1
    else:
        print(name, "OK")
    print("critical disks:", critical)
```

**What Lena reports:** "The disk `data` was full yesterday, and your check only said NOTICE. And it never shows `backup`."

The right output:

```text title="Example run"
root OK
data CRITICAL
backup WARNING
logs unknown
cache NOTICE
critical disks: 1
```

<details>
<summary>Solution</summary>

1. `break` at the empty entry ends the whole loop. It must be `continue`.
2. The order of the questions: 97 is also `>= 60`. Ask for 95 first, then 80, then 60.
3. After `unknown`, the program goes on and crashes at `int("n/a")`. A `continue` is missing there.
4. The last `print` is in the block, so it appears in each round. Move it to the left border.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What shows Python the end of an `if` block?
- The word `end`
- A closing bracket
+ A line that is no longer moved to the right
! The spaces on the left are part of the language.

? Type the last number that `range(2, 8)` gives.
= 7
! The end is never included.

? `x = 90`. The questions are `if x > 50`, `elif x > 80`, `else`. Which block runs?
+ The first one
- The second one
- The first and the second one
! Only the first fitting block runs. The order is wrong here.

? Which value counts as true?
- `0`
- `""`
+ `"0"`
! It is a text with one character, so it is not empty.

? Type the word that ends only the current round of a loop.
= continue
! `break` ends the whole loop.

? What is wrong with `if day == "Sat" or "Sun":`?
- `or` is not allowed after `if`
+ It is always true
- It is never true
! `"Sun"` alone counts as true. Write `day in ("Sat", "Sun")`.

? You want the position and the value in a loop. What do you use?
+ `enumerate(items)`
- `range(items)`
- `zip(items)`
! `for number, item in enumerate(items, start=1)`.

? When does the `else` of a `for` loop run?
- When the list is empty, only then
+ When the loop ended without `break`
- When the loop ended with `break`
! Read it as "nothing was found".

? A loop asks a service again and again. What must it have?
- More CPUs
- A second loop
+ A limit and pauses
! Otherwise it runs forever and disturbs the service.

? Type the key combination that stops an endless loop in the terminal, in the form `Ctrl+X`.
~ Ctrl+C
~ Ctrl-C
~ Ctrl + C
! Python ends with `KeyboardInterrupt`.
```

## Common mistakes

- **Forgetting the colon** at the end of `if`, `for` and `while`.
- **Changing a list while a loop goes over it.** Entries are skipped. The next page explains why.
- **Setting the start value inside the loop.** `total = 0` in the block starts from zero in each round.
- **An off-by-one error:** one round too many or too few. Test with 0, 1 and 2 things.

## In production

- **Health checks** in containers are such loops: Kubernetes asks every few seconds, and after several failures it acts. The words `periodSeconds` and `failureThreshold` are your pause and your limit.
- **Retries need jitter.** If 500 clients all wait exactly 1, 2 and 4 seconds, they all come back at the same moment. Add a small random time to each pause: `time.sleep(wait + random.random())`, after `import random`.
- **Batches:** a job over 10,000 servers prints its progress and can start again in the middle. Think of it before you write the loop.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: decisions and loops](/programming/go/03-decisions-and-loops/) | Curly brackets instead of indentation, and only one word for all loops: `for`. An empty text is not "false", you must compare |
| [Rust: decisions and loops](/programming/rust/05-decisions-and-loops/) | `if` and even `loop` can give a value. `match` must handle every case, or the program is not built |

## Oral questions

1. *When `for`, when `while`?* Strong answer: known things or a number of rounds against an open condition, and that a `for` always ends. ([A repetition until something changes](#a-repetition-until-something-changes-while))
2. *What counts as false in Python, and where is the trap?* Strong answer: empty things, zero, `None`; `0` and `None` are mixed up. ([What counts as true](#what-counts-as-true))
3. *How do you write a retry loop?* Strong answer: limit, growing pauses, random part, clear failure, and only for operations that may be repeated. ([Wait for something, but not forever](#wait-for-something-but-not-forever))
4. *How do you make deeply nested code readable?* Strong answer: check the problems first, `continue` or leave early, functions. ([Leave early instead of nesting](#leave-early-instead-of-nesting))
5. *A script became slow as the data grew. What do you look for?* Strong answer: a loop in a loop, and searching in a list; measure with twice the data.

## Cheat sheet

| Task | How |
| --- | --- |
| Decide | `if a:` ... `elif b:` ... `else:` |
| One of several | `if x in ("a", "b"):` |
| Short form | `y = "a" if x else "b"` |
| Each thing | `for x in things:` |
| With a number | `for n, x in enumerate(things, start=1):` |
| Two lists | `for a, b in zip(la, lb, strict=True):` |
| N rounds | `for i in range(n):` |
| Until it changes | `while condition:` |
| End the loop, end the round | `break`, `continue` |
| Wait | `time.sleep(seconds)` after `import time` |
| Many cases | `match x:` with `case 1 \| 2:` and `case _:` |

## Primary sources

- [More control flow tools](https://docs.python.org/3/tutorial/controlflow.html)
- [Truth value testing](https://docs.python.org/3/library/stdtypes.html#truth-value-testing)
- [The `match` statement](https://docs.python.org/3/reference/compound_stmts.html#the-match-statement)

```next
Your programs decide, repeat, wait without going mad, and give the right change.
Mira is happy and asks for "just one more thing": the three best days of the month, in order. So you must keep 30 numbers, sort them, and still know which day each one belongs to.
/programming/python/06-lists-and-tuples/ | Lists and tuples
```
