---
title: Text
description: Strings in Python, cutting and cleaning text, f-strings, splitting lines of a log, and Unicode and bytes.
sidebar:
  label: Text
  order: 4
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

```story
Tonight, the four branches sent this:
"harbour;1240" and "STATION ; 910" and "Market;655 " and "airpört;1080".
"A child can read that," says Lena. "Yes," you say. "A child can. A computer sees four different ways to be wrong."
```

```guess
? How many of these are the same for Python: `"Market"`, `"market"`, `"market "`?
- All three
- Two of them
+ None of them
! Python compares each character. A capital letter is another character, and so is a space at the end, which nobody can see on the screen.
```

## The basics first

### A text is a row of characters

A text is called a **string**, because its characters are lined up like pearls on a string. Each one has a number, its **index**. And the counting starts at **zero**:

```boxes
title The text "harbour" and the number of each character
row Index
seg 0 | | gray
seg 1 | | gray
seg 2 | | gray
seg 3 | | gray
seg 4 | | gray
seg 5 | | gray
seg 6 | | gray
row Text
seg h | | blue
seg a | | blue
seg r | | blue
seg b | | blue
seg o | | blue
seg u | | blue
seg r | | blue
row From the end
seg -7 | | orange
seg -6 | | orange
seg -5 | | orange
seg -4 | | orange
seg -3 | | orange
seg -2 | | orange
seg -1 | | orange
```

```python title="index.py"
branch = "harbour"
print(branch[0])
print(branch[3])
print(branch[-1])
print(len(branch))
```

```text
h
b
r
7
```

- `branch[0]` is the first character. Why zero? Read the index as "how many steps from the beginning?". For the first one, you take no step.
- Negative numbers count from the end. `-1` is always the last one, no matter how long the text is.
- `len` gives the length: 7. So the last index is 6. `branch[7]` ends with `IndexError: string index out of range`.

### Cut out a piece

`text[start:stop]` cuts out a part. It is called a **slice**. The start is included, the stop is **not**:

```python title="slice.py"
line = "2026-12-24 harbour"
print(line[0:4])
print(line[5:7])
print(line[:10])
print(line[11:])
```

```text
2026
12
2026-12-24
harbour
```

If you leave out the start, it begins at the first character. If you leave out the stop, it goes to the end. Negative numbers count from the end here, too: `line[-7:]` is "the last seven", so `harbour`.

A slice never fails. What lies beyond the end is simply left out: `"abc"[1:99]` is `"bc"`, and `"abc"[10:]` is an empty text. Only a single index such as `"abc"[10]` is an error.

Why is the stop not included? Imagine that the numbers stand on the **cuts between** the characters. Then `[0:4]` is what lies between cut 0 and cut 4. And there is a nice result: the length of the piece is stop minus start.

### Put values into a text

This is what you will do most often. Put an `f` before the quote, and then everything in `{ }` is replaced by its value:

```python title="fstring.py"
branch = "harbour"
sales = 1240
print(f"The branch {branch} sold {sales} today.")
print(f"That is {sales / 11} per hour.")
print(f"That is {sales / 11:.2f} per hour.")
```

```text
The branch harbour sold 1240 today.
That is 112.72727272727273 per hour.
That is 112.73 per hour.
```

This is an **f-string** (formatted string). In the braces, you can also calculate. And after a colon, you say how the value should look: `.2f` means "two decimals". Without the `f` before the quote, Python prints the braces as they are. That is the most common mistake with it.

### Clean it

A string has its own tools. You write them behind a dot. Such a tool that belongs to a value is called a **method**:

```python title="clean.py"
raw = "  HARBOUR "
print(raw.strip())
print(raw.strip().lower())
print(f"[{raw}]")
```

```text
HARBOUR
harbour
[  HARBOUR ]
```

`strip()` removes spaces and line ends on both sides, and `lower()` makes small letters. You can hang one behind the other, and they work from left to right. The trick with `[ ]` makes invisible spaces visible.

And look at the last line: **`raw` has not changed.** A method of a string never changes the string. It gives you a new one. If you want to keep it, tie a name to it: `clean = raw.strip().lower()`.

:::tip[First visit?]
You need index, slice, f-strings, `strip`, `lower` and `split`. The section about Unicode explains strange characters such as `Ã¶`. Read it when you meet them, but do read it then.
:::

## Why this matters

A script created user accounts from a list. One line in the list ended with a space that nobody saw. The script created the account `"anna "`. Anna could not log in, the help desk looked at the list, and the name was obviously right. It took two hours until somebody counted the characters.

Logs, configurations, output of commands, answers of APIs: most of your work with Python is **text in, text out**. If you can cut, clean and format text safely, you can already connect most systems with each other.

## Objectives

After this page you can:

- pick characters and slices, from both ends
- clean and compare text that comes from people
- split a line into its fields and join it again
- format numbers, columns and dates in an f-string
- explain the difference between characters and bytes, and repair a wrong encoding

## Prerequisites

- [Values and variables](/programming/python/03-values-and-variables/): types, `int()` and `str()`

## Mental model

```mermaid
flowchart LR
  A["Raw text: '  HARBOUR ; 1240 '"] -->|split| B["Pieces"]
  B -->|strip, lower| C["Clean pieces"]
  C -->|int| D["Real values"]
  D -->|f-string| E["Text for people"]
```

Nearly every small tool does this: cut, clean, convert, **then** work, and format at the very end. Between C and D, you leave the world of texts. Do your calculations there, with real numbers.

## In depth

### Quotes, special characters and long texts

Single and double quotes do the same. Take the one that is not in the text:

```python title="quotes.py"
print("It's open")
print('He said "yes"')
print("Line one\nLine two")
print("Name:\tMira")
print("C:\\new\\table")
print(r"C:\new\table")
```

```text
It's open
He said "yes"
Line one
Line two
Name:	Mira
C:\new\table
C:\new\table
```

The backslash `\` begins a special character, a so-called **escape sequence**:

| Written | Meaning |
| --- | --- |
| `\n` | New line |
| `\t` | Tab: jump to the next column |
| `\\` | One real backslash |
| `\"` | A quote inside a text with the same quotes |

With an `r` before the quote (raw), the backslash means nothing special. It is common for Windows paths and for [search patterns](/programming/python/56-regular-expressions/), a small language for finding things in texts. It has a page of its own.

Two texts directly next to each other are joined, without any sign: `"Blue " "Cup"` is `"Blue Cup"`. This is practical for long texts in brackets. It is also a trap: if you forget a comma in `["web1" "web2"]`, the list has one entry, `web1web2`, and nobody complains.

For several lines, use three quotes:

```python title="long.py"
message = """Dear Mira,
the backup is finished.
"""
print(message)
print("-" * 20)
```

```text
Dear Mira,
the backup is finished.

--------------------
```

The empty line before the dashes comes from the end of the text: it has its own line end, and `print` adds one more. `"-" * 20` repeats a text.

`print` itself has two settings that you will want. `end` is what it writes at the end, normally `\n`. `sep` is what it writes between the values, normally a space. You write such a setting as `name=value` in the brackets. This is not a variable: it only tells `print` which of its settings you mean. If you leave it out, the normal value is used. Many functions have such settings, and you will meet them all the time from now on.

```python
print("Copying", end=" ... ")
print("done")
print("harbour", 1240, "ok", sep=";")
```

```text
Copying ... done
harbour;1240;ok
```

### Search in a text

```python title="search.py"
line = "2026-12-24 05:30:11 ERROR backup: disk full"
print("ERROR" in line)
print("WARN" in line)
print(line.startswith("2026"))
print(line.endswith(("full", "failed")))
print(line.find("backup"))
print(line.find("restore"))
print(line.count(":"))
```

```text
True
False
True
True
26
-1
3
```

- `in` answers most questions. It gives `True` or `False`.
- `startswith` and `endswith` look only at the border. With an extra pair of brackets, you can give several texts, and one of them must fit.
- `find` gives the **index** of the first place, or `-1` if the text is not there.

:::caution[Do not use `find` as a yes-or-no question]
`-1` counts as true, and a hit at the very beginning gives `0`, which counts as false. So it is wrong in both directions. Ask with `in`.
:::

### Change a text

A string can never be changed. It is **immutable**. `branch[0] = "H"` ends with `TypeError: 'str' object does not support item assignment`. Each method gives you a new string:

| Method | What it gives | Example | Result |
| --- | --- | --- | --- |
| `strip()` | Without spaces and line ends at both sides | `" a b ".strip()` | `"a b"` |
| `rstrip()`, `lstrip()` | Only right, only left | `"a \n".rstrip()` | `"a"` |
| `lower()`, `upper()` | All small, all large | `"Beans".upper()` | `"BEANS"` |
| `casefold()` | Like `lower`, stronger, for comparing | `"Straße".casefold()` | `"strasse"` |
| `title()` | Each word with a capital | `"blue cup".title()` | `"Blue Cup"` |
| `replace(a, b)` | Each `a` becomes `b` | `"1,240".replace(",", "")` | `"1240"` |
| `removeprefix(p)` | Without this beginning | `"www.cup.org".removeprefix("www.")` | `"cup.org"` |
| `removesuffix(s)` | Without this ending | `"a.log".removesuffix(".log")` | `"a"` |
| `zfill(n)` | Zeros on the left up to a length | `"7".zfill(3)` | `"007"` |

A trap: **`strip` with characters is not `removesuffix`**. It takes a *set* of characters and removes them in any order:

```python
print("catalog.log".strip(".log"))
print("catalog.log".removesuffix(".log"))
```

```text
cata
catalog
```

`strip(".log")` means "remove each `.`, `l`, `o` and `g` at both ends". So it also eats the end of `catalog`.

### Split and join

`split` cuts a text at a separator and gives you the pieces as a **list**. The next page but one explains lists. For now, it is enough that you can pick a piece with its index:

```python title="split.py"
line = "harbour;1240;2026-12-24"
parts = line.split(";")
print(parts)
print(parts[0])
print(int(parts[1]) + 100)

branch, sales, day = line.split(";")
print(branch, day)
```

```text
['harbour', '1240', '2026-12-24']
harbour
1340
harbour 2026-12-24
```

`split` can also stop early: `"a:b:c".split(":", 1)` cuts only once, at the first place: `['a', 'b:c']`. `rsplit(":", 1)` does the same from the right: `['a:b', 'c']`. This is right for an address with a port, where only the last `:` counts.

The last form gives each piece its own name. The number of names must be right. With another number of pieces, you get `ValueError: too many values to unpack` or `not enough values to unpack`. That is good: a broken line does not slip through.

**Without a separator**, `split()` behaves in a special way. It cuts at every amount of spaces, tabs and line ends, and it never gives empty pieces. This fits the output of commands:

```python
row = "root      812  0.0   1.2"
print(row.split())
print(row.split(" "))
print("2026-12-24 05:30 backup: disk full on beans".split(maxsplit=2))
```

```text
['root', '812', '0.0', '1.2']
['root', '', '', '', '', '', '812', '', '0.0', '', '', '1.2']
['2026-12-24', '05:30', 'backup: disk full on beans']
```

Look at the difference in the second line. And `maxsplit=2` stops after two cuts, so the message at the end stays in one piece.

The opposite of `split` is `", ".join(parts)`. Use it when you put many pieces together. In a loop with `text = text + piece`, Python has to make a new, longer text each time, since a text cannot change. With thousands of pieces, that becomes slow.

If you want exactly one cut, `partition` is the safest tool. It always gives three pieces: before, the separator, and after:

```python
name, _, value = "PATH=/usr/bin:/opt/a=b/bin".partition("=")
print(name)
print(value)
```

```text
PATH
/usr/bin:/opt/a=b/bin
```

The second `=` stays untouched. The name `_` is a habit: "I do not need this one."

`join` goes the other way. It belongs to the **separator**, which looks strange at first. Read it as "a comma, please join these":

```python
print(", ".join(["harbour", "station", "market"]))
```

```text
harbour, station, market
```

### f-strings in detail

After the colon stands the **format**. The most useful ones:

```python title="format.py"
sales = 1240.5
share = 0.3175
branch = "harbour"
print(f"{sales:.2f}")
print(f"{sales:,.2f}")
print(f"{share:.1%}")
print(f"{7:03}")
print(f"{493:o} {255:x} {10:b}")
print(f"[{branch:<12}]")
print(f"[{branch:>12}]")
print(f"[{branch:^12}]")
print(f"[{branch:.<12}]")
print(f"{branch=}")
print(f"{{not replaced}}")
```

```text
1240.50
1,240.50
31.8%
007
755 ff 1010
[harbour     ]
[     harbour]
[  harbour   ]
[harbour.....]
branch='harbour'
{not replaced}
```

| Format | Meaning |
| --- | --- |
| `.2f` | Two decimals |
| `,.2f` | The same, with commas for thousands |
| `.1%` | As a percentage: times 100, one decimal, and the sign |
| `03` | At least three places, filled with zeros |
| `o`, `x`, `b` | Octal, hexadecimal, binary |
| `<12`, `>12`, `^12` | At least 12 places: left, right, centre |
| `.<12` | The same, filled with dots |
| `{name=}` | The name **and** the value. Made for a quick look while you search a bug |
| `{{` and `}}` | A real brace |

With this, a report gets straight columns. Texts go to the left, numbers to the right:

```python title="table.py"
print(f"{'Branch':<10}{'Sales':>10}")
print(f"{'harbour':<10}{1240:>10,.2f}")
print(f"{'station':<10}{910:>10,.2f}")
```

Two things are new here. First: Python code stands in the braces, so a fixed text such as `'Branch'` needs quotes of its own there, and different ones from those outside. It only stands in braces so that it gets a width. Second: the parts of a pattern can be combined, always in this order:

| Part of `>10,.2f` | Meaning |
| --- | --- |
| `>` | to the right |
| `10` | 10 characters wide |
| `,` | commas between the thousands |
| `.2` | two places after the point |
| `f` | written as a normal decimal number |

```text
Branch         Sales
harbour     1,240.00
station       910.00
```

Dates have their own signs. `%Y` is the year with four digits, `%m` the month, `%d` the day, `%H` and `%M` the hour and the minute:

```python
from datetime import datetime

moment = datetime(2026, 12, 24, 5, 30)
print(f"{moment:%Y-%m-%d %H:%M}")
print(f"backup-{moment:%Y%m%d}.tar.gz")
```

The numbers in `datetime(2026, 12, 24, 5, 30)` are year, month, day, hour and minute. What you leave out, such as the seconds, is 0. The word stands twice in the first line because the module is called `datetime`, and the tool in it has the same name.

```text
2026-12-24 05:30
backup-20261224.tar.gz
```

For the current time, take `datetime.now()`. The order year, month, day is the best one for file names, because the alphabetical order is then also the order in time.

:::note[Older ways]
In older programs, you will see `"%s sold %d" % (branch, sales)` and `"{} sold {}".format(branch, sales)`. They do the same. Read them, but write f-strings.
:::

### Characters are numbers: Unicode

A computer stores only numbers. So each character must have one. For decades, there were many different tables, and a text from Greece was nonsense in Norway. **Unicode** is one table for all writing systems of the world. Each character has a number, its **code point**:

```python
print(ord("A"), ord("ö"), ord("☕"))
print(chr(9749))
print("a" < "b", "Z" < "a")
```

```text
65 246 9749
☕
True True
```

`ord` gives the number of a character, and `chr` goes back. This also explains why the comparison of texts is not a dictionary: the capitals A to Z have smaller numbers than the small letters a to z, so `"Z"` comes before `"a"`. And letters such as `ö` or `É` come after `z`.

### Text and bytes

**In plain words.** The code point is the number of a character in a large catalogue. But a disk and a network cable know only **bytes**, numbers from 0 to 255. The coffee cup has the number 9749, and that does not fit into one byte. So we need a rule for how to pack such numbers into bytes. This rule is called an **encoding**. The one that nearly everybody uses is **UTF-8**.

```scene
title A text must be packed for the journey, and unpacked with the same rule
a letter 0,0 "str" "airpört"
b parcel 50,0 "bytes" "61 69 72 ..."
c letter 100,0 "str" "airpört"
a -- b
b -- c
step Inside Python, you have a **text** (`str`): characters, no matter how they are stored. | | hi a
step For the disk or the network, it is packed with a rule: `encode`. | a>b "encode, UTF-8" blue | hi b
step The other side unpacks it with the **same** rule: `decode`. | b>c "decode, UTF-8" green | hi c
step With another rule, the parcel opens too, but the content is nonsense: `airpÃ¶rt`. | b>c "decode, Latin-1" red | hi c
```

```python title="bytes.py"
name = "airpört"
data = name.encode("utf-8")
print(data)
print(len(name), len(data))
print(data.decode("utf-8"))
print(data.decode("latin-1"))
```

```text
b'airp\xc3\xb6rt'
7 8
airpört
airpÃ¶rt
```

1. `encode` turns a `str` into `bytes`. The `b` before the quote marks this type. `\xc3\xb6` are two bytes in hexadecimal: the packed `ö`.
2. The text has 7 characters, but 8 bytes. In UTF-8, the English letters need one byte, `ö` needs two, `€` and `☕` need three, and most emoji need four.
3. `decode` with the right rule gives the text back.
4. With the wrong rule, you get the famous `Ã¶`. **Now you can read this sign: somebody has unpacked UTF-8 as Latin-1.** Nothing is lost yet. The bytes are still right.

If the bytes cannot be UTF-8 at all, Python stops:

```python
print(b"airp\xf6rt".decode("utf-8"))
```

```text
Traceback (most recent call last):
  File "/home/mira/python/try.py", line 1, in <module>
    print(b"airp\xf6rt".decode("utf-8"))
          ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xf6 in position 4: invalid start byte
```

The error names the byte (`0xf6`) and the position. `0xf6` is `ö` in Latin-1, so the file probably comes from an old system. The right answer is to decode it with `latin-1` or `cp1252` (Windows), and not to throw the character away.

Sometimes only single bytes are broken, in a log for example, and you still want to read the rest. Then say what should happen to them, with `errors=`:

```python title="broken_bytes.py"
data = b"caf\xe9 opened, 5\xe2\x82\xac"
print(data.decode("utf-8", errors="replace"))
print(data.decode("utf-8", errors="backslashreplace"))
print(data.decode("utf-8", errors="ignore"))
```

```text
caf� opened, 5€
caf\xe9 opened, 5€
caf opened, 5€
```

`replace` puts a sign there that everybody recognises, good for showing logs. `backslashreplace` shows which byte it was, good for searching. `ignore` drops it silently, and is almost never right. When you import data, stay with the normal behaviour, the error. `open(...)` and `subprocess.run(...)` have the same setting.

Three rules:

1. Decode **once**, when data comes in. Work with `str` inside. Encode **once**, when it goes out.
2. Always say which encoding you mean, for example `"utf-8"`.
3. `bytes` and `str` never mix. `"a" + b"b"` is a `TypeError`. But comparing them is allowed, and always gives `False`: `b"OK" == "OK"`. If a comparison never fits although both look right, check whether one of them is `bytes`.

If you take single parts out of `bytes`, you get numbers: `b"GET"[0]` is `71`. A slice gives `bytes` again: `b"GET"[0:2]` is `b"GE"`. And like texts, `bytes` cannot be changed.

### Letters that look the same

Some characters exist in two forms: `ö` as one character, or as `o` plus two dots. They look the same and are not equal:

```python title="normal.py"
import unicodedata

one = "\u00f6"
two = "o\u0308"
print(one, two, one == two, len(one), len(two))
print(unicodedata.normalize("NFC", two) == one)
```

```text
ö ö False 1 2
True
```

(`\u00f6` writes a character with its number.) macOS often gives file names in the second form. If two names look equal but are not, print `len` of both, or `ascii(name)`, which shows each unusual character as a number. `normalize("NFC", ...)` brings them into the short form.

```fact
The longest word is not always the longest text.
The flag of a country is two characters for Unicode, and the family emoji with two parents and two children has seven: four people, joined by three invisible connectors. `len("👨‍👩‍👧‍👦")` gives 7.
```

## Worked example

**Problem:** the monitoring system wants the slowest requests. This is one line from the access log of the web shop. You need the address, the path, the status and the time in milliseconds:

```text title="Example run"
203.0.113.7 - - [24/Dec/2026:05:30:11 +0000] "GET /menu?lang=en HTTP/1.1" 200 5123 0.184
```

What the parts mean, from left to right:

| Part | Meaning |
| --- | --- |
| `203.0.113.7` | the address of the visitor |
| `- -` | two fields for a user name, empty here |
| `[24/Dec/2026:05:30:11 +0000]` | date, time, and the distance to UTC |
| `GET /menu?lang=en HTTP/1.1` | what was asked for: method, path, version of the protocol |
| `200` | the status: all good |
| `5123` | size of the answer in bytes |
| `0.184` | how long it took, in seconds |

1. **Look for borders that are always there.** The quotes are. They cut the line into three parts: before, the request, after.
2. **Cut there first**, and look at the pieces before you go on:

   ```python title="logline.py"
   line = '203.0.113.7 - - [24/Dec/2026:05:30:11 +0000] "GET /menu?lang=en HTTP/1.1" 200 5123 0.184'

   before, request, after = line.split('"')
   print(f"{before=}")
   print(f"{request=}")
   print(f"{after=}")
   ```

   ```text
   before='203.0.113.7 - - [24/Dec/2026:05:30:11 +0000] '
   request='GET /menu?lang=en HTTP/1.1'
   after=' 200 5123 0.184'
   ```

3. **Now each piece is easy.** The address is the first word of `before`. The request has three words. The rest has three numbers:

   ```python title="logline2.py"
   line = '203.0.113.7 - - [24/Dec/2026:05:30:11 +0000] "GET /menu?lang=en HTTP/1.1" 200 5123 0.184'

   before, request, after = line.split('"')
   address = before.split()[0]
   method, target, version = request.split()
   status, size, seconds = after.split()
   path, _, query = target.partition("?")
   millis = float(seconds) * 1000

   print(f"{address:<15} {status} {millis:>6.0f} ms  {path}")
   ```

   ```text
   203.0.113.7     200    184 ms  /menu
   ```

4. **What can go wrong?** A path with a quote in it would give more than three pieces, and Python would stop with `too many values to unpack`. For a report, that is better than a wrong number. Later you will catch such lines and count them.

Why not count characters and write `line[62:67]`? Because the address of the next line has another length. **Cut at signs, not at positions**, unless the format really has fixed positions, as a date does.

## Demo lab

Files are in
[`labs/programming/python/04-text`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/04-text).

Write `parse.py`. It asks for one line of a branch and prints it in a clean form.

1. Read the line with `input("Line: ")`.
2. Split it at `;` into two names, `branch` and `sales`.
3. Clean `branch` with `strip` and `lower`. Turn `sales` into a number. (`int` allows spaces around it.)
4. Print both in columns: the branch 10 places, left. The sales 8 places, right, with a comma for thousands.
5. Test it with all four lines from the beginning of this page:

   ```text title="Example run"
   Line: STATION ; 910
   station        910
   ```

   And with `harbour;12400`:

   ```text title="Example run"
   Line: harbour;12400
   harbour     12,400
   ```

6. Test it with `market`, without a number. Expected: `ValueError: not enough values to unpack (expected 2, got 1)`.
7. Now let a program check yours. It starts your program with several lines, and tells you which ones are wrong. It is in the lab files. If you do not have them yet, fetch them once, for all lessons:

   ```bash norun
   git clone https://github.com/prasaisushant/learn.git ~/learn
   ```

   This makes the directory `~/learn`. The labs of this course are in `~/learn/labs/programming/python`. Then go there, and start the check:

   ```bash norun
   cd ~/learn/labs/programming/python/04-text
   python3 check.py ~/python/parse.py
   ```

   Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```python title="parse.py" norun
line = input("Line: ")
branch, sales = line.split(";")
branch = branch.strip().lower()
sales = int(sales)
print(f"{branch:<10}{sales:>8,}")
```

</details>

## Exercises

**Recall**

1. Which character is `"harbour"[1]`, and which one is `"harbour"[-2]`?
2. Why does `name.upper()` alone in a line change nothing?
3. What is the difference between `split()` and `split(" ")`?

**Apply**

4. From `path = "/var/log/shop/app-2026-12-24.log"`, print only the date. Find a way without counting positions from the start.
5. Print `0.0734` as `7.3%`, `1048576` with commas, and `5` as `005`.
6. Is a word the same forwards and backwards? `text[::-1]` gives a text backwards (the third number is the step). Ask for a word and print `True` or `False`. Large and small letters should not matter.

**Troubleshoot**

7. A program prints `Hello {name}`. What is missing?
8. A file name is cleaned with `name.strip(".txt")`, and `text.txt` becomes `e`. Explain it.
9. A web page shows `CafÃ©`. What happened, and is the data lost?

**Design**

10. Users type the name of their branch. Which steps make `" Harbour"`, `"HARBOUR"` and `"harbour "` equal? When could cleaning too much be dangerous?
11. You design a line format for a log that programs should read. How do you separate the fields, if the message may contain spaces and semicolons?
12. Your tool reads files from ten old systems. How do you handle the encoding?

<details>
<summary>Solutions</summary>

1. `a` and `u`.
2. A string cannot be changed. The method gives a new one, and nobody keeps it. Write `name = name.upper()`.
3. `split()` cuts at any amount of white space and gives no empty pieces. `split(" ")` cuts at each single space.
4. ```python
   path = "/var/log/shop/app-2026-12-24.log"
   print(path.removesuffix(".log")[-10:])
   ```

   ```text
   2026-12-24
   ```

5. ```python
   print(f"{0.0734:.1%} {1048576:,} {5:03}")
   ```

   ```text
   7.3% 1,048,576 005
   ```

6. ```python norun
   word = input("Word: ").strip().casefold()
   print(word == word[::-1])
   ```

7. The `f` before the quote.
8. `strip(".txt")` removes each of the characters `.`, `t` and `x` at both ends, in any order. On the left, only the first `t` goes. On the right, `.txt` goes, and then also the `t` and the `x` of `text`. Only the `e` is left. Use `removesuffix(".txt")`.
9. UTF-8 bytes were decoded as Latin-1 or cp1252. Nothing is lost, as long as nobody saves the wrong text again. Decode it with the right encoding.
10. `strip()` and `casefold()`. Too much is dangerous if two different things become equal: passwords, file names on Linux, or user names of a system that makes a difference between large and small letters.
11. Put the free text at the **end** and split with `maxsplit`, or use a format that has rules for this, such as JSON with one object per line.
12. Write down the encoding per system, and give it to `decode` explicitly. If it is unknown: try UTF-8 first, since wrong data nearly never fits by accident. Report files that fail, instead of dropping characters.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.py` in the lab directory should print a small table from two lines:

```python title="broken.py" norun
line1 = "Harbour ;1240"
line2 = "station;910"

name1, sales1 = line1.split(",")
name2, sales2 = line2.split(";")
name1.strip().lower()

total = sales1 + sales2
print(f"{name1:<10}{sales1:>8}")
print(f"{name2:<10}{sales2:>8}")
print("{'total':<10}{total:>8}")
```

**What Lena reports:** "First it crashed. My colleague repaired something, and now the total is wrong and the last line looks like code."

The right output:

```text title="Example run"
harbour       1240
station        910
total         2150
```

<details>
<summary>Solution</summary>

1. `split(",")` in the first line: the separator is `;`. The error is `not enough values to unpack`.
2. `name1.strip().lower()` throws its result away. Write `name1 = name1.strip().lower()`.
3. `sales1 + sales2` joins two texts to `1240910`. Convert both with `int()`.
4. The `f` is missing in the last line.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the result of `"beans"[0:3]`, without quotes.
= bea
! Index 0, 1 and 2. The stop is not included.

? What is `"beans"[-1]`?
- `b`
+ `s`
- An error
! Negative numbers count from the end.

? After `name = "Mira"` and `name.lower()`, what is `name`?
+ `Mira`
- `mira`
- `None`
! A string never changes. The method gives a new one.

? Which one shows 3.14159 as `3.14`?
- `f"{x:2}"`
+ `f"{x:.2f}"`
- `f"{x:.2}"`
! `.2f` means two decimals. `.2` alone would mean two digits in total.

? Type the method that removes spaces and line ends at both sides of a text. Only its name.
= strip
= strip()
= .strip()
! `rstrip` and `lstrip` work only on one side.

? `"a;b;c".split(";")` gives how many pieces? Type the number.
= 3
! Two cuts give three pieces.

? How do you test whether `line` contains `ERROR`?
- `line.find("ERROR")`
+ `"ERROR" in line`
- `line == "ERROR"`
! `find` gives an index, and `-1` counts as true.

? The text `ö` has one character. How many bytes does it have in UTF-8? Type the number.
= 2
! English letters need one byte, many others two, three or four.

? What do you do with a `str` before it goes into the network?
+ `encode` it into bytes
- `decode` it into bytes
- Nothing, a cable carries characters
! `encode` packs, and `decode` unpacks.

? You see `Ã¶` instead of `ö`. What is the cause?
- The font is missing
+ UTF-8 bytes were decoded with another encoding
- The disk is broken
! The bytes are still right. Decode them again as UTF-8.
```

## Common mistakes

- **Forgetting to keep the result** of `strip`, `replace` and the others.
- **`strip(".log")` for removing an ending.** Use `removesuffix`.
- **Calculating with texts.** `"1240" + "910"` is `"1240910"`.
- **Building texts for a shell or a database with an f-string.** `f"rm {name}"` with a name from outside is a door for attackers. Stage 4 shows the safe ways. Until then: f-strings are for people, not for other programs.

## In production

- **Log lines** are often JSON today, because splitting free text breaks with each new message. The skills of this page are still needed for the other half of the world.
- **Containers** without a language setting: Python 3 uses UTF-8 in this case, but other programs in the same image may not. `LANG=C.UTF-8` helps.
- **Names in DNS, and names of many objects in Kubernetes** (for example Services) allow only small letters, digits and `-`. Tools therefore clean names, as you did: `lower()`, `replace("_", "-")`. **Labels** in Kubernetes are less strict: their values may also contain capitals, `_` and `.`. Do not change those, or they no longer match.
- **Secrets** must not get into an f-string that ends up in a log.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: strings](/programming/go/07-strings/) | A text is a row of bytes, and `len` counts bytes, not letters. In Python, `len` counts characters |
| [Rust: values and types](/programming/rust/02-values-and-types/) | Also bytes in UTF-8, but the compiler refuses an index such as `text[0]`, since it could cut a letter in half |

## Oral questions

1. *What does "strings are immutable" mean, and what follows from it?* Strong answer: methods give new strings, names must be tied again, and joining thousands of pieces with `+` in a loop copies again and again, so use `join`. ([Change a text](#change-a-text))
2. *Explain the difference between Unicode and UTF-8.* Strong answer: a table of numbers against a rule for packing them into bytes. ([Text and bytes](#text-and-bytes))
3. *How would you take a log line apart?* Strong answer: fixed borders first, `split`, `partition`, `maxsplit`, and a line that does not fit must be noticed. ([Worked example](#worked-example))
4. *Two file names look the same, but Python says they are different.* Strong answer: invisible spaces, large and small letters, two Unicode forms; print `ascii()` or `len`. ([Letters that look the same](#letters-that-look-the-same))
5. *When is an f-string dangerous?* Strong answer: when the result is read by a shell, a database or a browser.

## Cheat sheet

| Task | How |
| --- | --- |
| Character, piece, backwards | `t[0]`, `t[2:5]`, `t[::-1]` |
| Length | `len(t)` |
| Contains, begins, ends | `"x" in t`, `t.startswith("x")`, `t.endswith("x")` |
| Clean | `t.strip().casefold()` |
| Replace | `t.replace("a", "b")` |
| Cut, join | `t.split(";")`, `";".join(parts)` |
| Cut once | `t.partition("=")` |
| Remove an ending | `t.removesuffix(".log")` |
| Decimals, thousands, percent | `f"{x:.2f}"`, `f"{x:,}"`, `f"{x:.1%}"` |
| Columns | `f"{name:<10}{n:>8}"` |
| Quick look | `f"{x=}"` |
| Pack, unpack | `t.encode("utf-8")`, `b.decode("utf-8")` |

## Primary sources

- [Text sequence type: `str`](https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str)
- [Format specification](https://docs.python.org/3/library/string.html#format-specification-mini-language)
- [Unicode HOWTO](https://docs.python.org/3/howto/unicode.html)

```next
You take a messy line apart, clean it, and print it in straight columns.
But your program handles exactly **one** line, and then it ends. Four branches means starting it four times. And if somebody pays too little, it still promises "-1 and 50 cents".
/programming/python/05-decisions-and-loops/ | Decisions and loops
```
