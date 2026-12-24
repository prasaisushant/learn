---
title: Values and variables
description: Numbers, text, True and False, None, how names point to values, rounding, exact money, and converting between types.
sidebar:
  label: Values and variables
  order: 3
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

```story
The tips of the day were 0.10 from the first guest and 0.20 from the second one. Lena's program says 0.30000000000000004.
"Is my computer broken?" asks Lena.
"No," you say. "All computers do this. The one in your bank, too." She does not look relieved.
```

```guess
? What does Python answer to `0.1 + 0.2 == 0.3`, which asks "are these two equal?"
- `True`
+ `False`
- An error
! A computer stores 0.1 only nearly, not exactly. At the end of this page, you know why, and how a bank calculates correctly.
```

## The basics first

### Every value has a type

You would not multiply a name by a phone number. Values are of different kinds, and each kind allows different things. In Python, the kind of a value is its **type**:

```cards
list | `int` | A whole number: `7`, `-3`, `1000000`. For counting
chart | `float` | A number with decimals: `3.5`, `0.13`. For measuring
letter | `str` | A text ("string" of characters): `"harbour"`. In quotes
yes | `bool` | Only two values: `True` or `False`. The answer to a yes-or-no question
question | `None` | "Nothing here." A value that says that there is no value
```

You can ask any value for its type:

```python
print(type(7))
print(type(3.5))
print(type("harbour"))
print(type(True))
print(type(None))
```

```text
<class 'int'>
<class 'float'>
<class 'str'>
<class 'bool'>
<class 'NoneType'>
```

Read `<class 'int'>` simply as "type int".

(An example without a file name means: save it as `try.py`, or any name you like, and run it. Or type the lines after `>>>`.)

### The type decides what an operation does

Look at the same sign, `+`, with two kinds of values:

```python
print(2 + 3)
print("2" + "3")
```

```text
5
23
```

Between numbers, `+` adds. Between texts, it joins them. `"2"` in quotes is not a number. It is a text that happens to look like one, in the same way as the painting of a pipe is not a pipe.

And if you mix them?

```python
print("Total: " + 910)
```

```text
Traceback (most recent call last):
  File "/home/mira/python/try.py", line 1, in <module>
    print("Total: " + 910)
          ~~~~~~~~~~^~~~~
TypeError: can only concatenate str (not "int") to str
```

Python refuses. It could guess, but a wrong guess would give you a wrong report. (Some other languages do guess here. You will be glad that Python does not.)

### A variable is a name tag

Many books say: "A variable is a box in which you put a value." For Python, this picture is wrong, and it causes trouble later. Take this one instead: **the value is a thing, and the variable is a name tag tied to it.**

```scene
title A name is a tag on a value
a letter 0,0 "price"
b letter 0,1.3 "old_price"
v1 box 100,0 "3" "a value"
v2 box 100,1.3 "4" "a value"
step `price = 3` ties the tag `price` to the value 3. | a>v1 "price" blue | hi a,v1
step `old_price = price` ties a **second tag** to the same value. Nothing is copied. | a>v1 "" blue ; b>v1 "old_price" orange | hi b,v1
step `price = 4` moves the tag `price` to another value. The other tag stays where it is. | a>v2 "price" blue ; b>v1 "old_price" orange | hi a,v2
```

```python title="tags.py"
price = 3
old_price = price
price = 4
print(price, old_price)
```

```text
4 3
```

The assignment `price = 4` never changes the value 3. It takes the tag off and ties it to something else. Keep this picture. It explains some of the strangest surprises in Python, on the page about [lists](/programming/python/06-lists-and-tuples/).

:::tip[First visit?]
The most important parts are: the five types, `int()` and `str()` to convert, and that money does not belong in a `float`. You can read the sections about memory and about bits later.
:::

## Why this matters

A monitoring script read the used space of a disk from a file and compared it with a limit: "is `"95"` larger than `"100"`?" The answer was yes. The values were texts, and texts are compared character by character, as in a dictionary: `9` comes after `1`. An alarm went off every night, until somebody switched it off. Two months later, the disk was really full.

Everything that comes from outside is a text at first: files, the command line, the network, environment variables. Knowing **what type you have in your hand** prevents a large part of all bugs in small programs.

## Objectives

After this page you can:

- name the basic types and find the type of a value
- explain what an assignment does, with names and values
- choose between `/`, `//` and `%`, and round a number
- explain why `0.1 + 0.2` is not exactly `0.3`, and calculate money correctly
- convert between text and numbers, and read the errors when it fails

## Prerequisites

- [Running Python](/programming/python/02-running-python/): scripts, the interactive mode, reading a traceback

## Mental model

```mermaid
flowchart LR
  n1["name: sales"] --> v1["value 910, type int"]
  n2["name: best"] --> v1
  n3["name: branch"] --> v2["value 'harbour', type str"]
```

Names are on the left, values are on the right. A **value** has a type and never changes it. A **name** has no type. It can point to a number now and to a text a line later, although that confuses the readers.

## In depth

### Names: rules and habits

The rules, which Python checks:

- Letters, digits and `_`. No spaces, no `-`.
- Not a digit at the beginning: `branch2` is fine, `2branch` is a syntax error.
- Large and small letters are different: `Total` and `total` are two names.
- Not one of the words that the language uses itself, such as `if`, `for`, `class` or `None`. They are called **keywords**.

The habits, which people check:

- Small letters, with `_` between words: `open_days`. This style is called *snake case*.
- `ALL_CAPS` for a fixed value that is never changed: `TAX_RATE = 0.13`. Python would allow a change. The capitals are a message to people.
- A name says what the value **means**. `d = 7` tells nothing. `open_days = 7` needs no comment. With a unit, it is even better: `timeout_seconds`, `size_gb`.

:::caution[Names that already have a job]
`list`, `str`, `sum`, `max`, `input` and `type` are names of functions. Python lets you use them for your own values, and then the function is gone in this file. `sum = 3885` works, but a later `sum(...)` ends with `TypeError: 'int' object is not callable`. If you ever see this message, search for such a name.
:::

### Assignments in short forms

```python title="assign.py"
total = 910
total = total + 1240
print(total)

total += 655
print(total)

open_at, close_at = 7, 18
print(open_at, close_at)

open_at, close_at = close_at, open_at
print(open_at, close_at)
```

```text
2150
2805
7 18
18 7
```

1. `total = total + 1240` looks wrong if you read `=` as "is equal". Read it as an order: calculate the right side with the old value, then tie the name to the result.
2. `total += 655` is the short form of the same thing. It exists for the others, too: `-=`, `*=`, `/=`. (For numbers and texts, both forms do exactly the same. With [lists](/programming/python/06-lists-and-tuples/#two-names-one-list), there is a difference that you will see there.)
3. `open_at, close_at = 7, 18` gives two names at once.
4. And so, two names can swap their values in one line. The right side is complete before any name changes.

### Whole numbers: `int`

An `int` in Python can be as large as you like. In many other languages, a whole number has a fixed size, such as 64 bits, and strange things happen beyond it. Python simply takes more memory:

```python
print(2 ** 64)
print(2 ** 200)
print(1_000_000)
```

```text
18446744073709551616
1606938044258990275541962092341162602522202993782792835301376
1000000
```

`**` means "to the power of". In `1_000_000`, the `_` is only for your eyes.

The operations:

| Sign | Meaning | Example | Result |
| --- | --- | --- | --- |
| `+` `-` `*` | Plus, minus, times | `7 * 3` | `21` |
| `/` | Division, **always** gives a `float` | `8 / 2` | `4.0` |
| `//` | Division without a remainder ("floor") | `17 // 5` | `3` |
| `%` | The remainder ("modulo") | `17 % 5` | `2` |
| `**` | Power | `2 ** 10` | `1024` |

`//` and `%` belong together, and they are more useful than they look. 200 minutes, in hours and minutes:

```python title="minutes.py"
minutes = 200
print(minutes // 60, "hours and", minutes % 60, "minutes")
```

```text
3 hours and 20 minutes
```

60 fits 3 times into 200, and 20 are left. Other uses: `n % 2 == 0` is true for even numbers, and `n % 100 == 0` is true for each hundredth line, if you want to print a sign of progress.

:::note[Negative numbers]
`//` always goes **down**, not towards zero: `-7 // 2` is `-4`. And `-7 % 2` is `1`. In C and Go, both are different. Remember it when you move code between languages.
:::

**The order of operations** is as in school: first `**`, then `*`, `/`, `//` and `%`, then `+` and `-`. With the same rank, it goes from left to right. (Only `**` goes from right to left: `2 ** 3 ** 2` is `2 ** 9`, so 512.) If you have to think about it, set brackets. They cost nothing.

**Other number systems.** Permissions, addresses and masks are often written in other systems. `0o` means octal, `0x` hexadecimal, and `0b` binary:

```python
print(0o755, 0xff, 0b1010)
print(oct(493), hex(255), bin(10))
```

```text
493 255 10
0o755 0xff 0b1010
```

The first line reads such numbers, and the second line writes them, as texts. They are only different spellings of the same number.

### Numbers with decimals: `float`

Why does 0.1 + 0.2 fail? First, look at it:

```python
print(0.1 + 0.2)
print(0.1 + 0.2 == 0.3)
```

```text
0.30000000000000004
False
```

**In plain words.** Try to write one third as a decimal number: 0.3333 and so on. You must stop somewhere, and then it is not exactly one third any more. Three times 0.3333 is 0.9999, and not 1. Nobody would say that your pen is broken.

A computer has the same problem, but with other numbers. It writes numbers in the binary system, with halves, quarters, eighths and so on. In this system, one **tenth** never ends. The computer has 64 bits for a `float`, so it must stop, and stores the nearest number that it can write:

```python
from decimal import Decimal

print(Decimal(0.1))
print(Decimal(0.5))
```

```text
0.1000000000000000055511151231257827021181583404541015625
0.5
```

(`from decimal import Decimal` loads a tool from the standard library. Here it shows us what is really stored.) 0.1 is a tiny bit too large. 0.5 is one half, so it fits exactly.

Python normally hides this, because it prints the shortest number that leads to the same stored value. Only after a calculation, the small errors can add up and become visible.

Two rules follow from it:

1. **Never compare two floats with `==`.** Ask whether they are close: `math.isclose(a, b)`. "Close" means: the difference is at most a billionth of the larger number. That is made for rounding mistakes. If you mean something else by it, say so: `math.isclose(a, b, abs_tol=0.01)` accepts a difference of up to 0.01. You also need `abs_tol` when you compare with 0, since a billionth of nothing is nothing.
2. **Never use `float` for money.** See below.

There is one special `float` that you should have seen once: `nan`, "not a number". Sensors and data tools use it for "the measurement is missing or broken". It is not equal to anything, and not larger or smaller either:

```python title="nan.py"
import math

temperature = float("nan")
print(temperature > 80, temperature <= 80, temperature == temperature)
print(math.isnan(temperature))
```

```text
False False False
True
```

The danger: `if temperature > 80:` raises no alarm, although nobody knows how hot it is. So first ask `math.isnan(x)`.

For temperatures, load or distances, `float` is perfect. It has about 15 to 17 correct digits. No thermometer is as exact as that.

```python
import math

print(math.isclose(0.1 + 0.2, 0.3))
print(1e3, 2.5e-3)
print(10 / 4, 10 // 4)
print(float("inf") > 10 ** 100)
```

```text
True
1000.0 0.0025
2.5 2
True
```

`1e3` means 1 times 10 to the power of 3. `e-3` moves the decimal point three places to the left. `float("inf")` is "infinite", larger than each number. It is handy as a start value when you search for the smallest one.

### Rounding

```python
print(round(3.14159, 2))
print(round(971.25))
print(round(2.5), round(3.5))
```

```text
3.14
971
2 4
```

The second value of `round` is the number of decimals. And look at the last line: 2.5 becomes 2, and 3.5 becomes 4. Python rounds a half to the nearest **even** number. If it always went up, the sum of many rounded numbers would become too large. This is called *banker's rounding*.

And there is one more surprise:

```python
print(round(2.675, 2))
```

```text
2.67
```

Not 2.68, and that has nothing to do with even numbers. 2.675 cannot be stored exactly as a `float`. What is stored is 2.67499999999999982, so a little **less** than the half. If you need the rounding that people do on paper, take `Decimal`, as you will see in a moment.

`round` changes the value. If you only want to **show** fewer decimals, format the text instead. The page about [text](/programming/python/04-text/) shows how.

### Money

All the trouble comes from the places after the point. If you count in whole cents, there are none, and nothing can be inexact. There are two correct ways:

**Way 1: whole numbers in the smallest unit.** Payment systems do it like this. 3.50 is stored as `350`:

```python title="cents.py"
coffee = 350
cake = 420
total = 2 * coffee + cake
print(total // 100, "and", total % 100, "cents")
```

```text
11 and 20 cents
```

**Way 2: the type `Decimal`.** It calculates in the decimal system, as you do on paper:

```python title="money.py"
from decimal import Decimal

print(Decimal("0.10") + Decimal("0.20"))
print(Decimal("3.50") * 3)
print(Decimal(0.10))
```

```text
0.30
10.50
0.1000000000000000055511151231257827021181583404541015625
```

Look at the last line. Here somebody forgot the quotes. Then Python makes a `float` first, and the damage is done before `Decimal` sees the number. **Always give `Decimal` a text or a whole number.** It is slower than `float`, but for money this does not matter.

**`Decimal` has to round, too.** One third has no end, on paper either. `Decimal` stops after 28 digits. So for money, you say yourself when you want two places, with `quantize`:

```python title="cents.py"
from decimal import ROUND_HALF_UP, Decimal

print(Decimal(1) / 3)
print(Decimal(1) / 3 * 3)

cent = Decimal("0.01")
tax = Decimal("2.65") * Decimal("0.13")
print(tax)
print(tax.quantize(cent, rounding=ROUND_HALF_UP))
print(Decimal("2.675").quantize(cent, rounding=ROUND_HALF_UP))
```

```text
0.3333333333333333333333333333
0.9999999999999999999999999999
0.3445
0.34
2.68
```

- The second line is not 1, since the third was already cut off.
- `quantize(cent)` means "with as many places as `0.01` has". `ROUND_HALF_UP` rounds a half up, as at school. If you leave it out, a half goes to the even digit, as with `round`.
- A `Decimal` and a `float` do not mix: `Decimal("2.65") * 0.13` is a `TypeError`. This is on purpose, so write the rate as `Decimal("0.13")`.

**When do you round?** That is not a question for Python, but for the accountant. If you round the tax on each line of a bill, the sum can be a cent different from rounding once at the end. Both are possible. Ask which rule applies, write it down, and use it everywhere.

### True and False: `bool`

A comparison gives a `bool`:

```python title="compare.py"
station = 910
print(station > 1000)
print(station == 910)
print(station != 910)
print(500 <= station < 1000)
print("market" == "Market")
```

```text
False
True
False
True
False
```

`500 <= station < 1000` is two questions in one: `500 <= station and station < 1000`. You can chain all comparisons in this way.

| Sign | Question |
| --- | --- |
| `==` | Are they equal? |
| `!=` | Are they different? |
| `<` `>` | Smaller, larger? |
| `<=` `>=` | Smaller or equal, larger or equal? |

**One `=` ties a name. Two `==` ask a question.** Everybody mixes them up at the beginning.

You can join several with `and`, `or` and `not`:

```python
open_today = True
rain = False
print(open_today and rain)
print(open_today or rain)
print(not rain)
```

```text
False
True
True
```

- `and`: both must be true.
- `or`: at least one must be true.
- `not`: turns it around.

If you mix them, Python first does the comparisons, then `not`, then `and`, and `or` last:

```python
print(True or False and False)
print((True or False) and False)
print(not 7 <= 20 < 18)
```

```text
True
False
True
```

In the first line, `False and False` is done first. The last line means `not (7 <= 20 < 18)`: "it is not between 7 and 18". When `and` and `or` stand together, set brackets, and nobody has to think about it.

And something practical: `True` counts as 1, and `False` as 0. So `sum([True, False, True])` is 2. In this way, you can count how many answers were yes.

You will need all of this on the page [Decisions and loops](/programming/python/05-decisions-and-loops/).

### Nothing: `None`

`None` means "there is no value here". That is something different from 0 and from an empty text:

- Sales of `0`: the branch was open and sold nothing.
- Sales of `None`: we do not know. The list has not arrived.

If you mix up these two, your average is wrong. To test for it, write `is None`:

```python
airport = None
print(airport is None)
print(airport == 0)
```

```text
True
False
```

`None` also appears without being invited. `print` shows something on the screen, but it gives nothing back:

```python
result = print("hello")
print(result)
```

```text
hello
None
```

If you see an unexpected `None`, somebody has probably used the result of a function that has no result.

### From one type to another

Everything that comes from outside is a text. `input()` asks the user a question and gives you the answer, **always as a `str`**:

```python title="ask.py"
answer = input("Sales of today: ")
print(answer * 2)
print(int(answer) * 2)
```

You type 910, and get:

```text title="Example run"
Sales of today: 910
910910
1820
```

`"910" * 2` repeats the text twice. That is no error, only nonsense. `int(answer)` makes a number out of the text.

(If nobody can type, because the program is started by a timer or the input is at its end, `input` stops with `EOFError: EOF when reading a line`. EOF means "end of file".)

| Function | Makes | Example | Result |
| --- | --- | --- | --- |
| `int(x)` | A whole number | `int("42")` | `42` |
| `float(x)` | A number with decimals | `float("3.5")` | `3.5` |
| `str(x)` | A text | `str(910)` | `"910"` |
| `bool(x)` | `True` or `False` | `bool(0)` | `False` |

What they accept, and what they refuse:

```python
print(int(" 42 "))
print(int(3.99))
print(int("ff", 16))
print(int("3.5"))
```

```text
42
3
255
Traceback (most recent call last):
  File "/home/mira/python/try.py", line 4, in <module>
    print(int("3.5"))
          ~~~^^^^^^^
ValueError: invalid literal for int() with base 10: '3.5'
```

1. Spaces around the number are fine.
2. `int` of a `float` **cuts off** the decimals. It does not round.
3. The second value is the number system. `ff` in the hexadecimal system is 255.
4. A text with a decimal point is not a whole number, so `int` refuses. Use `float("3.5")`.

This last error, `ValueError: invalid literal for int()`, shows you in quotes the text that it got. **Look at it closely.** Often it is an empty text `''`, or there is a unit in it, such as `'910 USD'`.

:::caution[`bool("False")` is `True`]
`bool` of a text only asks whether the text is empty. Every text with at least one character counts as true, also `"False"` and `"0"`. If you read a switch such as `DEBUG=false` from the environment, compare the text: `value == "true"`.
:::

### `is` and `==`

- `==` asks: do they look the same?
- `is` asks: is it **the same thing**, two tags on one value?

Think of two bank notes of 10. They are worth the same (`==`), but they are two pieces of paper (not `is`). For numbers and texts, always use `==`. Python sometimes keeps one single copy of small values to save memory, so `is` can be true by accident. Use `is` only for `None`, `True` and `False`, of which there is exactly one each.

### What a value costs

Each value in Python is an **object**: a small package in memory with a type, a counter of how many names point to it, and the data. That is comfortable, and it costs space:

```python
import sys

print(sys.getsizeof(1))
print(sys.getsizeof(1.0))
print(sys.getsizeof("harbour"))
```

```text
28
24
48
```

The numbers are bytes. A whole number in C or Go needs 8 of them, or less. That is one reason why ten million numbers in Python need much more memory than you would expect. When the counter reaches zero, nobody can reach the value any more, and Python frees the memory at once. You never have to do it yourself. Stage 6 explains this in detail.

## Worked example

**Problem:** the backup of `beans`, the server of the café, has 187,904,819,200 bytes. The line can copy 40 MB per second. Mira asks: "Is it finished when we open at 7:00, if it starts at 5:30?"

1. **Estimate first.** 188 billion bytes are about 188 GB. At 40 MB per second, 1 GB takes 25 seconds. 188 times 25 is about 4700 seconds, a little less than 80 minutes. There are 90. It will be close.
2. **Units.** A MB in network speeds has 1,000,000 bytes. (A MiB, 1024 times 1024 bytes, would be another unit. See [Bits, bytes and number systems](/networking/00-2-bits-and-numbers/).)
3. **Write it with names that carry their units:**

   ```python title="backup.py"
   size_bytes = 187_904_819_200
   speed = 40_000_000  # bytes per second

   seconds = size_bytes / speed
   minutes = seconds / 60
   available = 90

   print("Minutes needed:", round(minutes, 1))
   print("In time:", minutes < available)
   print("Minutes left:", round(available - minutes, 1))
   ```

   ```text
   Minutes needed: 78.3
   In time: True
   Minutes left: 11.7
   ```

4. **Check against the estimate:** a little less than 80 minutes. It fits.
5. **Answer Mira like a person:** "Yes, but with less than 12 minutes to spare. If the backup grows by 15 percent, it is too late." You can find this last number yourself: 90 divided by the minutes needed.

## Demo lab

Files are in
[`labs/programming/python/03-values`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/03-values).

1. Write `receipt.py`. It asks two questions with `input()`: `Coffees: ` and `Paid: `. A coffee costs 3.50. Work in cents, so the price is 350.
2. "Paid" is in whole units, for example `20`. Print the change in the form `Change: 9 and 50 cents`.
3. Run it with 3 coffees and 20 paid:

   ```text title="Example run"
   Coffees: 3
   Paid: 20
   Change: 9 and 50 cents
   ```

4. Test the borders: 0 coffees and 0 paid. Expected: `Change: 0 and 0 cents`.
5. Type `three` for the coffees. Expected: a traceback that ends with `ValueError: invalid literal for int() with base 10: 'three'`.
6. Now pay too little: 3 coffees and 10 paid. Expected with a program like the one in the solution: `Change: -1 and 50 cents`. That is wrong: 50 cents are missing. Can you explain it? (Look at the note about negative numbers.)

<details>
<summary>Solution</summary>

```python title="receipt.py" norun
price = 350
coffees = int(input("Coffees: "))
paid = int(input("Paid: ")) * 100

change = paid - coffees * price
print("Change:", change // 100, "and", change % 100, "cents")
```

For step 6: the change is -50 cents. `-50 // 100` goes down to -1, and `-50 % 100` is 50. Together it is still correct, since -100 plus 50 is -50, but no guest understands it. On the page about decisions, you can catch this case.

</details>

## Exercises

**Recall**

1. Name the type of each value: `5`, `5.0`, `"5"`, `False`, `None`.
2. What is the difference between `=` and `==`?
3. What do `17 // 5` and `17 % 5` give?

**Apply**

4. Ask for a temperature in Celsius and print it in Fahrenheit: times 9, divided by 5, plus 32. Test with 100. The result must be 212.0.
5. A log contains the duration `93784` seconds. Print it as days, hours, minutes and seconds.
6. Three friends pay 10.00 together. Calculate in cents what each one pays, and how many cents are left.

**Troubleshoot**

7. `print("Sales: " + 910)` fails. Give two repairs.
8. A script reads two numbers with `input()` and prints their sum. For 10 and 20 it prints `1020`. Why?
9. A check says `if used == 0.3`, and it never fires, although the log shows `0.3`. Explain it, and name a better way.

**Design**

10. You store prices for a shop. Which type do you choose, and which unit? Defend it.
11. A sensor sends the temperature every minute. Sometimes it sends nothing. How do you store "nothing", and why not as 0?
12. Give better names: `x = 86400`, `t = 30`, `data2 = "harbour"`.

<details>
<summary>Solutions</summary>

1. `int`, `float`, `str`, `bool`, `NoneType` (this is the name of the type of `None`).
2. `=` ties a name to a value. `==` asks whether two values are equal.
3. `3` and `2`.
4. ```python norun
   celsius = float(input("Celsius: "))
   print(celsius * 9 / 5 + 32)
   ```

5. ```python
   total = 93784
   days = total // 86400
   rest = total % 86400
   hours = rest // 3600
   rest = rest % 3600
   print(days, "d", hours, "h", rest // 60, "min", rest % 60, "s")
   ```

   ```text
   1 d 2 h 3 min 4 s
   ```

6. `1000 // 3` is 333 cents for each one, and `1000 % 3` is 1 cent that is left.
7. `print("Sales: " + str(910))`, or simply `print("Sales:", 910)`, where the comma allows different types.
8. `input()` gives texts, and `+` joins them. Convert both with `int()`.
9. The value may be 0.30000000000000004, and the log shows it rounded. Use `math.isclose(used, 0.3)`, or better, ask for `>=` a limit.
10. A whole number of cents, or `Decimal`. Not `float`, because small errors add up. Write the unit into the name: `price_cents`.
11. As `None`. A 0 is a real temperature, and it would make the average wrong.
12. For example `SECONDS_PER_DAY`, `timeout_seconds`, `branch`.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.py` in the lab directory should split the tips fairly:

```python title="broken.py" norun
# Split the tips of the day between the people on duty
tips = input("Tips today: ")
people = input("People on duty: ")
each = tips / people
left = tips - each * people
print("Each one gets " + each)
print("Left over: " + left)
```

**What Lena reports:** "I type 47 and 4, and it crashes. I want whole numbers. Each one gets 11, and 3 are left over."

<details>
<summary>Solution</summary>

1. `TypeError: unsupported operand type(s) for /: 'str' and 'str'`. Both inputs are texts. Put `int(...)` around both `input(...)`.
2. Then `can only concatenate str (not "float") to str`. Use a comma in `print`, or `str(each)`.
3. Now it runs and prints 11.75, with 0.0 left over. That is a logic error for Lena's wish. Use `//` for whole numbers, and then `left` is right by itself. `tips % people` gives the same.

```python title="fixed.py" norun
tips = int(input("Tips today: "))
people = int(input("People on duty: "))
print("Each one gets", tips // people)
print("Left over:", tips % people)
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `print("4" * 3)` print?
- `12`
+ `444`
- An error
! A text times a number repeats the text.

? Type the result of `23 % 5`.
= 3
! 5 fits four times into 23, and 3 are left.

? What does `10 / 5` give?
- `2`
+ `2.0`
- `"2"`
! The sign `/` always gives a `float`.

? Which type does `input()` give you if the user types 42?
- `int`
+ `str`
- It depends on the input
! Always a text. Convert it with `int()`.

? After `a = 5`, `b = a`, `a = 7`: what is `b`?
+ `5`
- `7`
- `None`
! The name `a` moves to another value. The tag `b` stays.

? Which one is right for money?
- `Decimal(0.10)`
+ `Decimal("0.10")`
- `float("0.10")`
! Without quotes, the inexact `float` is made first.

? Type the result of `int(7.9)`.
= 7
! `int` cuts off the decimals. It does not round.

? What is `bool("False")`?
+ `True`
- `False`
- An error
! Every text that is not empty counts as true.

? How do you test whether `x` has the value `None`?
- `x = None`
+ `x is None`
- `x == 0`
! There is only one `None`, so `is` fits.

? You see `TypeError: 'int' object is not callable` at `sum(...)`. What is the cause?
- `sum` needs more memory
- The numbers are too large
+ Somebody has used `sum` as a name for a number
! Then the function is hidden. Choose another name, such as `total`.
```

## Common mistakes

- **Forgetting that input is text.** Compare `"95" > "100"`, which is true, with `95 > 100`.
- **Using `0` for "unknown".**
- **Rounding in the middle of a calculation.** Round once, at the end, for the reader.
- **Believing that `x = y` makes a copy.** It makes a second name.

## In production

- **Environment variables** are always texts. `PORT=8080` in a container arrives as `"8080"`. Convert it once, at the start, and fail with a clear message if it is wrong.
- **JSON** has numbers without a fixed type. Very large IDs can lose digits in JavaScript, which has only `float` numbers up to about 9 quadrillion for exact whole values. That is why many APIs send IDs as texts.
- **Kubernetes** has its own spellings: `500m` CPU is 0.5, and `256Mi` is 256 times 1024 times 1024 bytes. A tool that reads them must convert them.
- **Timestamps** are often seconds since 1970, and sometimes milliseconds. A number that is 1000 times too large is the typical sign.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: values and types](/programming/go/02-values-and-types/) | Every variable has a fixed type. Whole numbers have a size and wrap around if they get too large. In Python, they simply grow |
| [Rust: values and types](/programming/rust/02-values-and-types/) | Also with sizes. A number that does not fit stops a test build with an error. Variables cannot be changed, unless you write `mut` |

## Oral questions

1. *Why is `0.1 + 0.2 != 0.3`?* Strong answer: binary fractions, 64 bits, the nearest value, not a bug of Python, and what to use instead. ([Numbers with decimals](#numbers-with-decimals-float))
2. *What happens in memory at `b = a`?* Strong answer: a second name for the same object, no copy, the counter goes up. ([A variable is a name tag](#a-variable-is-a-name-tag))
3. *`is` or `==`?* Strong answer: identity against equality, `is` only for `None` and friends. ([is and ==](#is-and-))
4. *How do you read a number from a configuration safely?* Strong answer: it is a text, convert it early, check the range, a clear error.
5. *Python integers never overflow. What is the price?* Strong answer: objects, more memory, slower than machine numbers. ([What a value costs](#what-a-value-costs))

## Cheat sheet

| Task | How |
| --- | --- |
| Type of a value | `type(x)` |
| Text to number | `int("42")`, `float("3.5")`, `int("ff", 16)` |
| Number to text | `str(42)`, `hex(255)`, `oct(493)`, `bin(10)` |
| Whole division, remainder | `17 // 5`, `17 % 5` |
| Round | `round(x, 2)` |
| Are floats equal? | `math.isclose(a, b)` |
| Exact decimals | `Decimal("0.10")` |
| Is it nothing? | `x is None` |
| Swap | `a, b = b, a` |
| Ask the user | `input("Question: ")`, always a `str` |

## Primary sources

- [Built-in types](https://docs.python.org/3/library/stdtypes.html)
- [Floating-point arithmetic: issues and limitations](https://docs.python.org/3/tutorial/floatingpoint.html)
- [`decimal`](https://docs.python.org/3/library/decimal.html)
- [Naming and binding](https://docs.python.org/3/reference/executionmodel.html#naming-and-binding)

```next
You know the five basic types, you calculate money without losing a cent, and you know why `"95"` is larger than `"100"`.
Lena's branches send their names, too. One writes `Harbour`, one writes `HARBOUR `, with a space at the end, and one writes `harbour;1240;2026-12-24`. For Python, these are three different branches.
/programming/python/04-text/ | Text
```
