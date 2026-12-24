---
title: Regular expressions
description: Search patterns in Python from the first dot to named groups, greedy matches, replacing with a function, compiled patterns, and the traps in production.
sidebar:
  label: Regular expressions
  order: 56
---

*Tested with Python 3.14.6 on Linux. Time: about 100 minutes with the lab.*

```story
The web server of the Blue Cup writes 90,000 lines a day. Somebody is trying passwords, and Lena wants all addresses that failed.
You begin with `split`. Then a browser name contains spaces, and all your pieces move. You count from the right instead. Then a line contains a quote inside a quote.
"Do not tell the computer where to cut," says Sam. "Tell it what an address **looks like**."
```

```guess
? You want to find all dates such as `2026-12-24` in a text. What do you have to describe?
- The position of each date
+ The form: four digits, a dash, two digits, a dash, two digits
- Every possible date, in a list
! A form is enough. Such a description of a form is called a *regular expression*. The rest of this page is only about how to write forms down.
```

## The basics first

### A stencil for text

Think of a stencil, a piece of card with holes. You move it along the line. Where the letters fit the holes, you have a find.

A **regular expression** (short *regex*, or simply *pattern*) is such a stencil, written as text. In the pattern `\d\d\d`, each `\d` is a hole that only a digit fits through. Python has a module for this, called `re`:

```python title="first.py"
import re

line = "table 7 paid 350 cents"
found = re.search(r"\d\d\d", line)
print(found)
print(found.group())
print(re.search(r"\d\d\d", "table 7 paid"))
```

```text
<re.Match object; span=(13, 16), match='350'>
350
None
```

1. `re.search(pattern, text)` moves the stencil from left to right and stops at the **first** place that fits.
2. If it finds something, you get a `Match`, a small object with everything about the find. `span=(13, 16)` says where: from index 13 up to, but not including, 16. This is the same counting as in `line[13:16]`.
3. `found.group()` is the text that was found. `found[0]` is a shorter way to write it.
4. If nothing fits, you get `None`. No exception.

The `r` before the quote makes a **raw** text, in which a backslash is only a backslash. Write it before every pattern. Why, you will see [further below](#why-the-r).

### The four building blocks

Every pattern is made of four kinds of blocks. With this table you can read most patterns that you will ever meet:

| Block | Examples | Meaning |
| --- | --- | --- |
| **What** fits here? | `a` `.` `\d` `[a-f]` | One character: exactly `a`, any one, a digit, one of these |
| **How often?** | `*` `+` `?` `{3}` | The thing before it: 0 or more, 1 or more, 0 or 1, exactly 3 times |
| **Where?** | `^` `$` `\b` | No character, only a place: beginning, end, edge of a word |
| **Together** | `( )` `\|` | A group, and "or" |

```python title="blocks.py"
import re

line = "GET /menu/7 took 48 ms"
print(re.search(r"\d+", line).group())
print(re.search(r"\d+ ms", line).group())
print(re.search(r"/[a-z]+/\d", line).group())
print(re.search(r"GET|POST", line).group())
```

```text
7
48 ms
/menu/7
GET
```

Read the third one aloud: "a slash, then one or more small letters, then a slash, then a digit". That is how you should read every pattern: **from left to right, one block after the other.** Nobody can read a pattern at one glance, not even people who write them every day.

:::tip[First visit?]
With these two parts you can already search in logs. For the lab, you also need [groups](#groups-take-out-the-parts) and [the function for each task](#which-function-for-which-question). Read [Greedy and lazy](#greedy-and-lazy) when a pattern finds too much, and [Patterns that hang](#patterns-that-hang-a-program) before you use a pattern on input from strangers.
:::

## Why this matters

Logs, output of commands, configuration files, names of files: an operations engineer reads text that was made for humans, all day long. Where the borders are clear, `split` is better. Where only the **form** is clear, you need a pattern. The same patterns work, with small differences, in `grep`, `sed`, nginx, Prometheus, the search of your editor, Go, Rust, and the alarms of your log system.

And patterns have caused large outages. In 2019, one single pattern in a firewall brought down the network of Cloudflare for about half an hour. You will learn why, and how to avoid it.

## Objectives

After this page you can:

- read a pattern block by block, and write your own
- choose between `search`, `fullmatch`, `finditer`, `findall`, `sub` and `split`
- take out parts by name
- explain why a pattern finds too much or nothing, and repair it
- check input completely, without the usual hole at the end
- say when a pattern is the wrong tool
- recognise a pattern that can hang your program

## Prerequisites

- [Text](/programming/python/04-text/): slices, `split`, and f-strings
- [Errors](/programming/python/10-errors/): what a program does with a line that does not fit
- Useful: [search patterns in the Linux course](/linux/19-text-tools/), for `grep`

## Mental model

```mermaid
flowchart LR
  P["pattern as text"] -->|"re.compile"| C["finished pattern"]
  C --> S{"does it fit, from this place?"}
  T["your text"] --> S
  S -->|yes| M["Match: text, places, groups"]
  S -->|"no: one character further"| S
  S -->|"end of the text"| N["None"]
```

Keep one sentence in mind: **a pattern describes a form, and the engine tries each place from left to right until one fits.** And "tries" is meant seriously. If something does not fit, it goes back and tries another way. This explains both the surprises and the danger.

## In depth

### One character: classes

| Written | Fits exactly one | Opposite |
| --- | --- | --- |
| `a`, `7`, `-` | This character | |
| `.` | Any character except a line end | |
| `\d` | A digit | `\D` anything but a digit |
| `\w` | A letter, a digit or `_` | `\W` |
| `\s` | White space: blank, tab, line end | `\S` |
| `[abc]` | `a` or `b` or `c` | `[^abc]` none of them |
| `[a-z0-9_-]` | One from the ranges, or `_` or `-` | |

Square brackets always stand for **one** character. `[abc]` is not the word abc. Inside the brackets, `.` and `+` are normal characters. A `-` stands at the end, so that it does not mean "from to". And a `^` at the **beginning** turns the choice round.

If you want a real dot outside of brackets, write `\.`. The backslash takes away the special meaning. This is needed for `. ^ $ * + ? { } [ ] \ | ( )`:

```python title="dots.py"
import re

for text in ["10.0.0.5", "10x0y0z5"]:
    print(text, bool(re.search(r"10.0.0.5", text)), bool(re.search(r"10\.0\.0\.5", text)))

name = "report (1).txt"
print(re.escape(name))
```

```text
10.0.0.5 True True
10x0y0z5 True False
report\ \(1\)\.txt
```

The pattern without backslashes also fits the second text, which is not an address at all. A `Match` counts as true and `None` as false, so `bool` shows whether there was a find. `re.escape` puts in all backslashes for you. Use it whenever a piece of the pattern comes from a variable.

One surprise: for text, `\d` and `\w` know all scripts of the world. `\d` also fits the digit `٣`, and `\w` fits `é`. That is good for names, and wrong for port numbers and IDs. For those, write `[0-9]`, or give the flag `re.ASCII` (you will see flags soon).

### How often: quantifiers

| Written | The thing before it, how often? | Example | Fits |
| --- | --- | --- | --- |
| `*` | 0 or more | `ab*` | `a`, `ab`, `abbb` |
| `+` | 1 or more | `ab+` | `ab`, `abbb`, not `a` |
| `?` | 0 or 1: "may be missing" | `https?` | `http`, `https` |
| `{4}` | Exactly 4 | `[0-9]{4}` | `2026` |
| `{1,3}` | 1 to 3 | `[0-9]{1,3}` | `7`, `42`, `255` |
| `{2,}` | 2 or more | `a{2,}` | `aa`, `aaaa`, not `a` |

It always belongs to the **one** thing before it. In `ab*`, only the `b` is repeated. If a longer piece should be repeated, put it into a group: `(ab)*`.

Beginners from the shell mix up two languages here. In the shell, `*.log` means "anything, then .log". In a pattern, `*` alone means nothing. "Anything" is `.*`: any character, any number of times. So `*.log` becomes `.*\.log`.

### Which function for which question

The same pattern, different questions:

```python title="functions.py"
import re

text = "beans-5kg, sugar-10kg, milk"
number = r"[0-9]+"
print("search:   ", re.search(number, text))
print("match:    ", re.match(number, text))
print("fullmatch:", re.fullmatch(number, "5"), re.fullmatch(number, "5kg"))
print("findall:  ", re.findall(number, text))
print("finditer: ", [(m.group(), m.start()) for m in re.finditer(number, text)])
print("sub:      ", re.sub(number, "N", text))
print("split:    ", re.split(r",\s*", text))
```

```text
search:    <re.Match object; span=(6, 7), match='5'>
match:     None
fullmatch: <re.Match object; span=(0, 1), match='5'> None
findall:   ['5', '10']
finditer:  [('5', 6), ('10', 17)]
sub:       beans-Nkg, sugar-Nkg, milk
split:     ['beans-5kg', 'sugar-10kg', 'milk']
```

| Function | Question | Gives |
| --- | --- | --- |
| `re.search(p, t)` | Is it **somewhere** in the text? | `Match` or `None` |
| `re.fullmatch(p, t)` | Does the **whole** text have this form? | `Match` or `None` |
| `re.match(p, t)` | Does the text **begin** like this? | `Match` or `None` |
| `re.finditer(p, t)` | Where are all of them? | One `Match` after the other, for a loop |
| `re.findall(p, t)` | All of them, only as text | A list |
| `re.sub(p, new, t)` | Replace all of them | A new text |
| `re.split(p, t)` | Cut at everything that has this form | A list |

Three rules that save you hours:

- To **check** something, use `fullmatch`. With `search`, `table 5; closed` is a correct number, since there is a 5 in it.
- `match` is easily misread. It looks at the beginning only, and does not care about the end.
- To **find** things, take `finditer` when you need the place or several parts, and `findall` for simple lists.

### The answer can be `None`

This is the error that everybody makes in the first week:

```python title="nothing.py"
import re

line = "station;closed"
sales = int(re.search(r"[0-9]+", line).group())
```

```text
Traceback (most recent call last):
  File "/home/mira/python/nothing.py", line 4, in <module>
    sales = int(re.search(r"[0-9]+", line).group())
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'group'
```

The pattern found nothing, `search` gave `None`, and `None` has no `group`. The question "and if it does not fit?" belongs to every pattern. The short form with `:=` asks it in the same line:

```python title="nothing2.py"
import re

for line in ["harbour;1240", "station;closed"]:
    if found := re.search(r"[0-9]+", line):
        print(line, "->", int(found.group()))
    else:
        print(line, "-> no number")
```

```text
harbour;1240 -> 1240
station;closed -> no number
```

### Groups: take out the parts

Round brackets do two things. They hold a piece together, and they **remember** what fitted there. Look at a line of a web server:

```python title="groups.py"
import re

line = '10.0.4.17 - - [24/Dec/2026:09:14:03 +0545] "GET /menu HTTP/1.1" 200 5123'
found = re.search(r'"(\S+) (\S+) (\S+)" ([0-9]{3})', line)
print(found.group(0))
print(found.group(1), found.group(2), found.group(4))
print(found.groups())
```

```text
"GET /menu HTTP/1.1" 200
GET /menu 200
('GET', '/menu', 'HTTP/1.1', '200')
```

- `group(0)` is always the whole find.
- `group(1)` is what fitted into the first pair of brackets. Count the **opening** brackets from left to right.
- `groups()` gives all of them as a tuple.

Numbers are a trap. Whoever adds a group in front moves all the others. So give them names: `(?P<name>...)`.

```python title="names.py"
import re

LINE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) [^"]*" (?P<status>[0-9]{3}) (?P<size>[0-9]+|-)'
)
line = '10.0.4.17 - - [24/Dec/2026:09:14:03 +0545] "GET /menu HTTP/1.1" 200 5123'
found = LINE.fullmatch(line)
print(found["ip"], found["path"], int(found["status"]))
for name, value in found.groupdict().items():
    print(f"{name:<8}{value!r}")
```

```text
10.0.4.17 /menu 200
ip      '10.0.4.17'
time    '24/Dec/2026:09:14:03 +0545'
method  'GET'
path    '/menu'
status  '200'
size    '5123'
```

1. `(?P<ip>\S+)` is a group with the name `ip`. The `P` stands for Python, where this spelling was invented.
2. `found["ip"]` reads it, as in a dictionary. `groupdict()` gives a real dictionary of all names.
3. `\[` is a real bracket. `[^\]]+` means "one or more characters that are not `]`". This is the best block of all for "everything up to the next bracket". In the same way, `[^"]*` is "everything up to the next quote".
4. Everything in a group is **text**. The status is `'200'`, so `int` is needed for calculating.
5. Two texts directly after each other in brackets become one. So a long pattern fits on several lines.
6. `re.compile` makes a finished pattern, to use many times. It comes [further below](#compile-a-pattern-and-set-flags).

```scene
title The pattern walks along the line and puts pieces into named boxes
l file 0,1 "one line" "of the log"
e gear 50,1 "pattern" "tries from the left"
a box 100,0 "ip" "10.0.4.17"
b box 100,1 "path" "/menu"
c box 100,2 "status" "200"
step The pattern gets the whole line. | l>e "" blue | hi e
step `(?P<ip>\S+)`: everything up to the first blank goes into the box `ip`. | e>a "" green | hi a
step It walks on over the time and the method. What fits `(?P<path>\S+)` goes into `path`. | e>b "" green | hi b
step Three digits go into `status`. If anything on the way does not fit, there are no boxes at all, only `None`. | e>c "" green | hi c
```

If you need brackets only to hold something together, begin them with `?:`. Then they remember nothing: `(?:GET|POST) /menu`. An optional group that was not used is `None`:

```python title="optional.py"
import re

ADDRESS = re.compile(r"(?P<host>[a-z0-9.-]+)(?::(?P<port>[0-9]+))?")
for text in ["web1:8080", "web1"]:
    found = ADDRESS.fullmatch(text)
    print(found["host"], found["port"], int(found["port"] or 80))
```

```text
web1 8080 8080
web1 None 80
```

Read the end slowly: `(?: ... )?` is a piece that remembers nothing and may be missing. In it stands a real `:`, and then the group `port`. So the colon belongs to the optional piece, and is not in the port.

`findall` changes its answer when there are groups. Without groups, it gives the whole finds. With one group, it gives **only this group**. With several groups, it gives tuples:

```python title="findall.py"
import re

text = "web1:8080 web2:9090"
print(re.findall(r"web[0-9]:[0-9]+", text))
print(re.findall(r"web[0-9]:([0-9]+)", text))
print(re.findall(r"(web[0-9]):([0-9]+)", text))
```

```text
['web1:8080', 'web2:9090']
['8080', '9090']
[('web1', '8080'), ('web2', '9090')]
```

This is useful if you know it. If you only wanted to hold something together, write `(?:...)`.

### Places: beginning, end, edge of a word

These blocks fit a **place** between characters and take no character:

| Written | Place |
| --- | --- |
| `^` | The beginning of the text |
| `$` | The end of the text, **or before a line end that is the last character** |
| `\A`, `\z` | Really the beginning, really the end (`\z` since Python 3.14, before that `\Z`) |
| `\b` | The edge of a word: on one side `\w`, on the other not |

```python title="places.py"
import re

text = "error in terror-report: 2 errors"
print(re.findall(r"error", text))
print(re.findall(r"\berror\b", text))
print(bool(re.search(r"^[a-z]+$", "harbour\n")), bool(re.fullmatch(r"[a-z]+", "harbour\n")))
```

```text
['error', 'error', 'error']
['error']
True False
```

The last line shows a hole that has let strange input into many programs: with `^...$`, a name with a line end behind it is accepted. `fullmatch` is strict. This is one more reason to check with `fullmatch`.

### Why the `r`

Two programs read your pattern, one after the other. First Python reads the text in quotes, where `\n` or `\b` already have a meaning. Then `re` reads what is left.

```python title="raw.py"
import re

print(len("\b"), len(r"\b"))
print(re.findall("\bcafe\b", "the cafe"), re.findall(r"\bcafe\b", "the cafe"))
```

```text
1 2
[] ['cafe']
```

In a normal text, `"\b"` is **one** character, a backspace. The pattern searches for a backspace, finds none, and does not complain. With `r`, both characters arrive at `re`, which reads them as "edge of a word". With `"\d"` you get a warning, `invalid escape sequence`. So: always `r`, then you never need to think about it.

### Greedy and lazy

`*`, `+` and `?` are **greedy**. They take as much as they can, and give back only if the rest does not fit otherwise:

```python title="greedy.py"
import re

line = 'name="Mira" city="Kathmandu"'
print(re.findall(r'"(.*)"', line))
print(re.findall(r'"(.*?)"', line))
print(re.findall(r'"([^"]*)"', line))
```

```text
['Mira" city="Kathmandu']
['Mira', 'Kathmandu']
['Mira', 'Kathmandu']
```

1. `.*` runs to the end of the line. Then it goes back, character by character, until a quote fits. That is the **last** quote.
2. `.*?` is **lazy**. It takes as little as possible, and one more only if the rest does not fit. It stops at the **next** quote.
3. `[^"]*` says what you really mean: "no quotes in here". It cannot run too far. This is the best one, since it is fast and clear.

```scene
title Greedy runs to the end and comes back
a file 0,0 "quote 1" "before Mira"
b file 33,0 "quote 2" "after Mira"
c file 66,0 "quote 3" "before Kathmandu"
d file 100,0 "quote 4" "after Kathmandu"
step Both patterns begin at the first quote. | | hi a
step Greedy, `.*`: it jumps to the end of the line, and the first quote on the way back is number 4. One find, much too long. | a>d "greedy" red | hi a,d
step The lazy pattern, and also the one that says "no quotes in here", stop at quote 2. That was the first find. | a>b "lazy" green | hi a,b
step Then the search goes on behind it, and finds the second pair. | c>d "lazy" green | hi c,d
```

### Replace with `sub`

```python title="replace.py"
import re

line = "login mira@bluecup.example from 10.0.4.17 token=s3cr3t-77"
line = re.sub(r"token=\S+", "token=***", line)
print(line)
print(re.sub(r"([0-9]+\.[0-9]+\.[0-9]+)\.[0-9]+", r"\1.x", line))
print(re.sub(r"(?P<user>\w+)@(?P<host>\S+)", r"\g<user> at \g<host>", line))
print(re.sub(r"[0-9]+", lambda found: str(int(found.group()) * 2), "2 coffee, 3 cake"))
print(re.subn(r"o", "0", "coffee room"))
```

```text
login mira@bluecup.example from 10.0.4.17 token=***
login mira@bluecup.example from 10.0.4.x token=***
login mira at bluecup.example from 10.0.4.17 token=***
4 coffee, 6 cake
('c0ffee r00m', 3)
```

- `\1` in the replacement is the first group. For names, it is `\g<user>`. Here, too, use a raw text.
- Instead of a replacement, you can hand over a **function**. It gets each `Match` and gives back the new text. With this, a simple program for templates takes three lines.
- `subn` also tells how many were replaced. `sub(..., count=1)` replaces only the first.

If you search for a fixed text, `text.replace("a", "b")` is simpler and faster.

### Compile a pattern, and set flags

`re.compile` reads the pattern once and gives you an object. It has the same functions, without the pattern as first argument: `LINE.search(text)`, `LINE.fullmatch(text)`, `LINE.sub(new, text)`.

There are two reasons to do this. First, the pattern gets a **name** and stands at the beginning of the file. Second, an error in it shows itself at the start, not in the middle of the night. (Speed is hardly a reason. `re` remembers the patterns that you used last.)

Flags change how the pattern is read:

| Flag | Effect |
| --- | --- |
| `re.IGNORECASE` | Capitals and small letters are the same |
| `re.MULTILINE` | `^` and `$` also fit at each line |
| `re.DOTALL` | `.` also fits a line end |
| `re.ASCII` | `\d`, `\w`, `\s` only for ASCII |
| `re.VERBOSE` | Blanks and line ends in the pattern do not count, and `#` begins a comment |

Several flags are joined with `|`. `VERBOSE` turns a riddle into something that a colleague can read:

```python title="verbose.py"
import re

DURATION = re.compile(r"""
    (?P<number> [0-9]+ )      # 30, 5, 12
    \s*                       # perhaps a blank
    (?P<unit> [smhd] )        # seconds, minutes, hours, days
""", re.VERBOSE | re.IGNORECASE)

SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def seconds(text):
    found = DURATION.fullmatch(text.strip())
    if found is None:
        raise ValueError(f"not a duration: {text!r} (use for example 30s, 5m, 2h)")
    return int(found["number"]) * SECONDS[found["unit"].lower()]


print(seconds("90s"), seconds("5 m"), seconds("2H"))

CONFIG = "port=80\n# old\nhost=web1\n"
print(re.findall(r"^(\w+)=(.*)$", CONFIG, re.MULTILINE))
try:
    re.compile(r"(?P<ip>\S+")
except re.PatternError as error:
    print("bad pattern:", error)
```

```text
90 300 7200
[('port', '80'), ('host', 'web1')]
bad pattern: missing ), unterminated subpattern at position 0
```

A pattern can come from a user or a configuration file. If it is wrong, `re.compile` raises `re.PatternError`. (Before Python 3.13 it was called `re.error`. The old name still works.)

### Look without taking

Sometimes something must stand before or behind, but should not belong to the find:

| Written | Meaning |
| --- | --- |
| `(?=...)` | Behind this place comes ... |
| `(?!...)` | Behind this place comes **no** ... |
| `(?<=...)` | Before this place stands ... |
| `(?<!...)` | Before this place stands **no** ... |

```python title="look.py"
import re

text = "coffee 350 cents, table 7, cake 420 cents"
print(re.findall(r"[0-9]+(?= cents)", text))
print(re.findall(r"(?<=table )[0-9]+", text))
print(re.findall(r"\b(\w+) \1\b", "close the the door"))
```

```text
['350', '420']
['7']
['the']
```

These four are called *look-arounds*. You rarely need them. A group is nearly always enough: `([0-9]+) cents` gives the same with `findall`.

The last line shows one more block. A backslash with a number **inside** the pattern means "the same text as in this group again". So it finds words that were typed twice.

### Patterns that hang a program

The engine tries all ways. For most patterns there are only a few. But if one repetition stands inside another, there can be millions:

```python title="hang.py"
import re
import time

for length in [18, 20, 22]:
    text = "a" * length + "!"
    start = time.perf_counter()
    re.fullmatch(r"(a+)+", text)
    slow = time.perf_counter() - start
    start = time.perf_counter()
    re.fullmatch(r"a+", text)
    quick = time.perf_counter() - start
    print(f"{length} letters: {slow * 1000:8.1f} ms   {quick * 1000:.3f} ms")
```

```text title="Example run"
18 letters:     16.6 ms   0.104 ms
20 letters:     67.1 ms   0.017 ms
22 letters:    274.8 ms   0.017 ms
```

`(a+)+` can divide the letters in many ways: all in one group, or 1 and 17, or 2 and 16, and so on. The `!` at the end does not fit, so the engine tries **every** way before it gives up. Each further letter doubles the time. With 40 letters, it is hours. `a+` accepts exactly the same texts and has only one way.

If the text comes from a stranger, one line of it is enough to stop your service. This is called **ReDoS**, and [Security](/programming/python/39-security/) shows it with a web service. Your protection:

1. No repetition inside a repetition, if both can fit the same characters. `(\w+\s?)+` is the typical one.
2. Say what may stand there: `[^"]*` instead of `.*`.
3. Limit the length of the text **before** the pattern sees it.
4. Since Python 3.11 there are `a++` and `(?>...)`, which never give back what they have taken. With them, the engine has no other ways to try.

Go and Rust use engines that never go back. They cannot hang like this, but they have no `\1` and no look-arounds.

### When a pattern is the wrong tool

- **There is a parser.** JSON, YAML, HTML, CSV, addresses, dates and URLs have nested or tricky rules. Use `json`, `csv`, `ipaddress`, `datetime.strptime`, `urllib.parse`. A correct pattern for an IP address is very long. `ipaddress.ip_address(text)` is one call.
- **The borders are fixed.** `line.split(";")` is clearer than any pattern.
- **A fixed text.** `"ERROR" in line`, `line.startswith("#")`.
- **You own the program that writes the text.** Then let it write JSON.

```fact
The idea is as old as the first computers.
In 1951, the mathematician Stephen Kleene described "regular events" to understand nerve cells. The star in `a*` is still called the Kleene star. In the 1960s, Ken Thompson built it into an editor. Its command "global, regular expression, print" was written `g/re/p`, and this gave a famous program its name.
```

## Worked example

**Problem:** the login log of the server. Which addresses failed at least three times, and with which users?

```bash
cat > auth.log <<'EOF'
Dec 24 09:14:01 web1 sshd[811]: Failed password for root from 203.0.113.9 port 40022 ssh2
Dec 24 09:14:03 web1 sshd[811]: Failed password for invalid user admin from 203.0.113.9 port 40023 ssh2
Dec 24 09:14:04 web1 sshd[815]: Accepted publickey for mira from 10.0.4.17 port 51000 ssh2
Dec 24 09:14:09 web1 sshd[819]: Failed password for invalid user test from 203.0.113.9 port 40031 ssh2
Dec 24 09:15:22 web1 sshd[820]: Failed password for lena from 10.0.4.18 port 51020 ssh2
Dec 24 09:15:30 web1 CRON[822]: session opened for user root
EOF
```

1. **Look at real lines and mark what changes.** Fixed: `Failed password for`, `from`, `port`. Changing: user, address, port number. And there are two kinds: with and without `invalid user`.
2. **Begin with the fixed part, and test it.** I count the finds before I go on:

   ```python title="step1.py"
   import re
   from pathlib import Path

   text = Path("auth.log").read_text(encoding="utf-8")
   print(len(re.findall(r"Failed password for", text)))
   ```

   ```text
   4
   ```

3. **Put in the parts, one after the other.** The user is `\S+`. `invalid user ` may be missing, so it gets `(?:...)?`. The address is `\S+`, too: `sshd` writes it, so I do not need to check it.
4. **Write the program, and count what did not fit:**

   ```python title="failed.py"
   import re
   from collections import defaultdict

   FAILED = re.compile(
       r"Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+) port [0-9]+"
   )

   users = defaultdict(list)
   unread = 0
   with open("auth.log", encoding="utf-8") as file:
       for line in file:
           if found := FAILED.search(line):
               users[found["ip"]].append(found["user"])
           elif "Failed" in line:
               unread += 1

   for ip, names in users.items():
       if len(names) >= 3:
           print(ip, len(names), ",".join(sorted(set(names))))
   print("failed lines that I could not read:", unread)
   ```

   ```text
   203.0.113.9 3 admin,root,test
   failed lines that I could not read: 0
   ```

5. **Check by hand:** three lines for `203.0.113.9`, one for `10.0.4.18`. Right.

The last line of the output is the most important one for the future. After an update, `sshd` may write its lines in another way. Then a program without this counter says "no attacks", and everybody is happy. A pattern that fits nothing is silent. So let it speak.

## Demo lab

Files are in
[`labs/programming/python/56-regular-expressions`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/56-regular-expressions).

Write `patterns.py` with four functions. The check imports it.

1. `parse_line(line)` takes a line of a web server, as in [the section about groups](#groups-take-out-the-parts). It gives a dictionary with `ip`, `time`, `method`, `path`, `status` and `size`. `status` and `size` are numbers. If the size is `-`, it is 0. If the line does not fit, the function gives `None`. After the size, more text may follow (for example the browser).
2. `valid_host(name)` gives `True` if the **whole** name is correct: small letters, digits and `-`, 1 to 63 characters, no `-` at the beginning or the end. Otherwise it gives `False`.
3. `hide_secrets(line)` replaces the value behind `password=`, `token=` and `key=` with `***`. Capitals do not matter, and the name stays as it was written. A value ends at a blank, `&` or `;`. Other words that only **end** in `key`, such as `monkey=3`, stay as they are.
4. `fill(template, values)` replaces `{{ name }}` with `values["name"]`. The blanks inside the brackets may be missing. An unknown name is a `KeyError`.
5. Test your program, then run:

   ```bash norun
   cd ~/learn/labs/programming/python/56-regular-expressions
   python3 check.py ~/python/patterns.py
   ```

   Expected: `12 of 12 correct`.

<details>
<summary>Solution</summary>

```python title="patterns.py" norun
"""Four small helpers with patterns."""
import re

LINE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) [^"]*" (?P<status>[0-9]{3}) (?P<size>[0-9]+|-)'
)
HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
SECRET = re.compile(r"\b(password|token|key)=[^\s&;]+", re.IGNORECASE)
PLACE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


def parse_line(line):
    """Return the parts of a line, or None if it does not fit."""
    found = LINE.match(line)
    if found is None:
        return None
    parts = found.groupdict()
    parts["status"] = int(parts["status"])
    parts["size"] = 0 if parts["size"] == "-" else int(parts["size"])
    return parts


def valid_host(name):
    """Is the whole text a correct name of a host?"""
    return HOST.fullmatch(name) is not None


def hide_secrets(line):
    """Replace the values of secrets with stars."""
    return SECRET.sub(r"\1=***", line)


def fill(template, values):
    """Replace each {{ name }} with its value."""
    return PLACE.sub(lambda found: str(values[found[1]]), template)
```

In `HOST`, the first character stands alone. Then comes an optional piece: up to 61 characters that may be `-`, and one last character that may not. This makes 63 at most, and a name with one character also works. `match` is right in `parse_line`, since more text may follow.

</details>

## Exercises

**Recall**

1. What is the difference between `search`, `match` and `fullmatch`?
2. What does `[^,]+` mean, and what does `^,` mean?
3. Why do you write `r` before a pattern?

**Apply**

4. Find all dates in the text `"backup 2026-12-24 ok, 2026-12-23 failed"`.
5. From `"disk=81% cpu=7% mem=64%"`, make the dictionary `{"disk": 81, "cpu": 7, "mem": 64}`.
6. Turn `"24.12.2026"` into `"2026-12-24"` with `sub`.

**Troubleshoot**

7. `re.search(r"v[0-9]+.[0-9]+", "v1x4")` finds something. What is wrong?
8. A colleague checks user names with `re.match(r"[a-z]+", name)`, and `mira; reboot` is accepted. Explain it.
9. `re.findall(r"(GET|POST) /\S+", log)` should give the whole requests and gives only `['GET', 'GET']`. Why?

**Design**

10. You must read the list of disks from the output of a command. The columns are separated by several blanks. Pattern or `split`?
11. A web form lets users search the logs with their own patterns. What can go wrong, and what do you do?
12. How do you test a pattern that will run for years?

<details>
<summary>Solutions</summary>

1. `search` finds the first place anywhere. `match` tries only the beginning and ignores the rest. `fullmatch` wants the whole text to fit.
2. `[^,]+` is one or more characters that are not a comma. `^,` is a comma at the beginning of the text.
3. So that Python does not change the backslashes. `"\b"` would be a backspace.
4. ```python
   import re

   print(re.findall(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "backup 2026-12-24 ok, 2026-12-23 failed"))
   ```

   ```text
   ['2026-12-24', '2026-12-23']
   ```

5. ```python
   import re

   text = "disk=81% cpu=7% mem=64%"
   print({name: int(value) for name, value in re.findall(r"(\w+)=([0-9]+)%", text)})
   ```

   ```text
   {'disk': 81, 'cpu': 7, 'mem': 64}
   ```

6. ```python
   import re

   print(re.sub(r"([0-9]{2})\.([0-9]{2})\.([0-9]{4})", r"\3-\2-\1", "24.12.2026"))
   ```

   ```text
   2026-12-24
   ```

7. The `.` is any character. A real dot is `\.`.
8. `match` only looks at the beginning. `mira` fits, and the rest is ignored. Use `fullmatch`.
9. With one group, `findall` gives only this group. Write `(?:GET|POST) /\S+`.
10. `line.split()`, without an argument, cuts at any amount of white space. If a column can contain blanks, ask the command for JSON, or limit the cuts with `maxsplit`.
11. A bad pattern raises `re.PatternError`, which you show to the user. A nasty one hangs the process. Limit the length of the lines, and run the search in a process of its own that you can stop after two seconds. Or offer only a search for fixed text, with `re.escape`.
12. Keep a file with real lines: some that must fit, with the expected parts, and some that must not. Add each line that ever caused trouble. In the program, count the lines that did not fit, and raise an alarm if there are many.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory should print the path and the time of slow requests:

```python title="broken.py" norun
import re

LOG = """\
path="/menu" user="mira" ms=48
path="/order" user="lena" ms=1240
path="/pay" user="" ms=2300
path="/health" ms=2
"""

LINE = re.compile("path=\"(.*)\" user=\"(.+)\" ms=(\d*)")

for line in LOG.splitlines():
    found = LINE.search(line)
    path, user, ms = found.groups()
    if ms > "1000":
        print(path, user or "nobody", ms)
```

**What Lena reports:** "It warns about something with a backslash, prints a strange first line, and then it crashes."

The right output:

```text title="Example run"
/order lena 1240
/pay nobody 2300
```

<details>
<summary>Solution</summary>

1. The warning: the pattern is not raw. Write `r'path="([^"]*)" ...'`. With single quotes outside, the backslashes before the quotes are gone, too.
2. The strange line is `/menu mira 48`: `ms` is a text, and `"48" > "1000"` is true, since `4` comes after `1`. Convert with `int`.
3. `user="(.+)"` wants at least one character, so the line with the empty user does not fit, and `found` is `None`. Write `([^"]*)`.
4. The last line has no user at all. This piece may be missing: `(?: user="([^"]*)")?`.
5. And a line that does not fit must not crash the program: `if found is None: continue`, better with a message or a counter.

```python title="repaired.py"
import re

LOG = """\
path="/menu" user="mira" ms=48
path="/order" user="lena" ms=1240
path="/pay" user="" ms=2300
path="/health" ms=2
"""

LINE = re.compile(r'path="([^"]*)"(?: user="([^"]*)")? ms=([0-9]+)')

for line in LOG.splitlines():
    found = LINE.search(line)
    if found is None:
        print("cannot read:", line)
        continue
    path, user, ms = found.groups()
    if int(ms) > 1000:
        print(path, user or "nobody", ms)
```

```text
/order lena 1240
/pay nobody 2300
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `re.search` give if nothing fits?
- An empty text
+ `None`
- A `ValueError`
! Therefore ask before you call `.group()`.

? Which function checks whether the whole text has the form?
- `re.search`
- `re.match`
+ `re.fullmatch`
! `match` ignores the rest, and `search` ignores both sides.

? How many characters does `[abc]` fit? Type the number.
= 1
! Square brackets are a choice for one character.

? Which pattern fits only a real dot?
- `.`
+ `\.`
- `.*`
! Without the backslash, it is any character.

? Type the result of `re.findall(r"[0-9]+", "7 and 42")[1]`, without quotes.
= 42
! All finds, as texts, in a list. The second one is `"42"`.

? A text contains two pieces in quotes. Which one finds each piece alone?
- `"(.*)"`
+ `"([^"]*)"`
- `"(.+)"`
! The other two are greedy and run to the last quote.

? How do you read the group with the name `ip` from the Match `m`? Type it.
= m["ip"]
= m['ip']
= m.group("ip")
= m.group('ip')
! Both spellings do the same.

? `re.findall(r"(a)(b)", "abab")` gives a list of what?
- Texts
+ Tuples
- `Match` objects
! With several groups, each find is a tuple of its groups.

? Which pattern is dangerous with text from strangers?
- `[a-z]+`
+ `([a-z]+)+`
- `[a-z]{1,20}`
! A repetition inside a repetition can be divided in millions of ways.

? You want to check an IP address. What is best?
- A pattern with four groups of digits
+ `ipaddress.ip_address(text)`
- `text.count(".") == 3`
! There is a parser, and it also knows IPv6 and refuses 999.
```

## Common mistakes

- **No `r`** before the pattern.
- **`.group()` without asking for `None`.**
- **`search` or `match` for checking input.** Use `fullmatch`.
- **`.*` where `[^"]*` is meant.**
- **An open dot:** `10.0.0.5` also fits `10x0y0z5`.
- **Patterns as long as a line,** without names and without `VERBOSE`. In half a year you cannot read it yourself.
- **A pattern for JSON or HTML.** It works with the example, and not with the real data.

## In production

- **Count the lines that did not fit,** and show the number as a metric. A change of the log format is otherwise invisible.
- **Test with real lines,** kept in a file in the project.
- **Input from outside:** limit the length first, and use simple patterns without nested repetition.
- **Put secrets out of logs** with `sub` in one central place, but do not rely on it. It is better not to log them at all.
- **Other tools speak other dialects.** `grep` without `-E` wants `\+` and `\(`, `grep` knows `\d` only with `-P`, and Go, Rust and Prometheus have no look-arounds.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go: package `regexp` | Never goes back, so it cannot hang. No look-arounds, no `\1`. Raw texts stand in backticks |
| Rust: crate `regex` | Not in the standard library. Also never goes back. The names are written `(?P<ip>...)` or `(?<ip>...)` |
| Bash: `[[ $line =~ pattern ]]` | The groups are in the array `BASH_REMATCH` |
| JavaScript: `/pattern/g` | Part of the language itself. The names are written `(?<ip>...)` |

## Oral questions

1. *When do you use a pattern, and when not?* Strong answer: if only the form is clear; not for fixed borders, fixed text, or formats with a parser. ([When a pattern is the wrong tool](#when-a-pattern-is-the-wrong-tool))
2. *What does greedy mean?* Strong answer: take as much as possible and give back if necessary; lazy with `?`; better a class such as `[^"]*`. ([Greedy and lazy](#greedy-and-lazy))
3. *How do you check input safely?* Strong answer: `fullmatch`, only the allowed characters, a limited length; `$` lets a line end through. ([Places](#places-beginning-end-edge-of-a-word))
4. *What is ReDoS?* Strong answer: nested repetition, the number of ways doubles with each character, one short text blocks a process. ([Patterns that hang](#patterns-that-hang-a-program))
5. *Your parser of logs reports nothing since Tuesday. What do you suspect?* Strong answer: the format has changed and the pattern fits nothing; count unread lines.

## Cheat sheet

| Task | How |
| --- | --- |
| Find the first | `if m := re.search(p, t): m[0]` |
| Check everything | `re.fullmatch(p, t)` |
| All, as texts | `re.findall(p, t)` |
| All, with places | `for m in re.finditer(p, t)` |
| Replace | `re.sub(p, r"\1", t)`, or a function |
| Cut | `re.split(r",\s*", t)` |
| Digit, word, blank | `\d` `\w` `\s`, opposites `\D` `\W` `\S` |
| One of, none of | `[a-z_]`, `[^"]` |
| How often | `*` `+` `?` `{2,4}`, lazy with `?` behind |
| Named group | `(?P<ip>\S+)`, read with `m["ip"]`, `m.groupdict()` |
| Group without memory | `(?:...)` |
| Edge of a word | `\b` |
| Text from a variable | `re.escape(name)` |
| Readable | `re.compile(r"""...""", re.VERBOSE)` |

## Primary sources

- [`re`: regular expression operations](https://docs.python.org/3/library/re.html)
- [Regular expression HOWTO](https://docs.python.org/3/howto/regex.html)
- [Cloudflare: details of the outage on July 2, 2019](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/)
- [Russ Cox: Regular expression matching can be simple and fast](https://swtch.com/~rsc/regexp/regexp1.html)

```next
The second stage is done. You read and write files safely, handle errors honestly, build packages, stream data of any size, write classes that a machine can check, and take any line of text apart.
Sam sends you a program: "It works on my machine." On yours, `import requests` fails. You install it, and now another program is broken, because it needs an older version. How do hundreds of projects live on one computer without killing each other?
/programming/python/17-environments/ | Environments and dependencies
```
