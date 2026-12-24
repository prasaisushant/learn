---
title: Errors
description: Exceptions in Python, try and except, what to catch and what not, finally, your own exception types, and messages that help at night.
sidebar:
  label: Errors
  order: 10
---

*Tested with Python 3.14.6 on Linux. Time: about 90 minutes with the lab.*

```story
Your program read 211 reports and stopped at number 212. "I can repair that," says a colleague of Lena who has read a little about Python. Around everything, the colleague writes: "try it, and if something goes wrong, do nothing."
Now the program always runs to the end. Everybody is happy. For eleven days.
Then Mira asks why December has no sales.
```

```guess
? Which program is more dangerous in a company?
- One that crashes with a long, ugly message
+ One that hides an error and goes on
- Both are the same
! A crash is seen on the same day. A hidden error produces wrong numbers for weeks, and people make decisions with them.
```

## The basics first

### An error is a message that travels upwards

If Python cannot do something, it creates an **exception**: an object with a kind and a message. You have seen many of them: `ValueError`, `KeyError`, `FileNotFoundError`. If nobody deals with it, it travels up from function to function, and at the top, it ends the program with a traceback.

Think of a small company. A worker finds that a part is missing. If the worker cannot solve it, the boss gets the message. If the boss has no solution either, it goes to the director. And if nobody has one, the factory stops.

```scene
title An exception climbs up until somebody catches it
r file 0,1 "read()" "file is missing"
b gear 50,1 "report()" "no idea"
m crown 100,1 "main()" "has a plan"
step `read` cannot open the file. An exception appears, and `read` ends at once. | | hi r
step It goes to the caller, `report`. There is no `try` here, so `report` ends, too. | r>b "FileNotFoundError" red | hi b
step In `main`, a `try` with a fitting `except` is waiting. The exception is caught. | b>m "FileNotFoundError" red | hi m
step `main` prints a clear message and goes on with the next file. | | hi m
```

### Catch it: `try` and `except`

```python title="ask.py"
def to_number(text):
    try:
        return int(text)
    except ValueError:
        return None

print(to_number("910"))
print(to_number("ten"))
```

```text
910
None
```

Read it as: "**Try** this. If a `ValueError` happens in it, do that instead." Exactly this happens:

1. Python runs the `try` block.
2. If everything works, the `except` block is skipped.
3. If an exception happens, the rest of the `try` block is skipped. Python looks for an `except` that fits the kind.
4. If one fits, its block runs, and the program goes on below. The error is dealt with.
5. If none fits, the exception travels on.

### Name what you expect

The most important word is the one behind `except`. It says **which** error you have a plan for:

```python title="read.py"
from pathlib import Path

for name in ["missing.txt", "/etc"]:
    try:
        print(Path(name).read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(name, "is not there, I use an empty report")
    except IsADirectoryError as error:
        print("skipped:", error)
```

```text
missing.txt is not there, I use an empty report
skipped: [Errno 21] Is a directory: '/etc'
```

`Errno` is the number that the kernel uses for this kind of problem: 2 is "no such file", 13 is "no permission", 21 is "is a directory". The words behind it say the same. In the program, the number is in `error.errno`, and the module `errno` has names for all of them. So `if error.errno == errno.ENOSPC` asks for "the disk is full", for which there is no exception of its own.

You can have several plans, one below the other. `as error` ties a name to the exception, so you can look at it or show it. Python **deletes this name** at the end of the `except` block. If you need the error later, keep it under another name inside the block: `problem = error`. Otherwise, you get a `NameError`.

```cards
yes | Catch it | You know this error, and you have a sensible plan: another value, the next file, a second try
no | Let it go | You have no plan. Then the crash, with its traceback, is the **best** thing that can happen
```

:::tip[First visit?]
Learn `try`, `except` with an exact kind, `raise`, and the rule "no plan, no `except`". `else`, `finally` and chains of exceptions come next. Groups are for later, when you do many things at once.
:::

## Why this matters

A job copied customer data into a new system. The central loop had `except Exception: pass`, which means "whatever happens, ignore it". (`pass` is the word for "do nothing". A block needs at least one line, and `pass` fills the place.) It had been added because of three broken entries. Months later, the password of the database changed. Each write failed now, and each failure was ignored. The job ran for nine days, "successfully", and copied nothing at all.

Handling errors is not about making them invisible. It is about deciding, for each kind: **who can do something about it, and what must this person know?**

## Objectives

After this page you can:

- catch exactly the errors for which you have a plan
- explain how an exception travels, and where to catch it
- use `else` and `finally`
- raise exceptions with helpful messages, and define your own kinds
- keep the original cause when you turn one error into another
- write a program that goes on after a bad file, and still reports the failure

## Prerequisites

- [Files and paths](/programming/python/09-files-and-paths/)
- [Functions](/programming/python/08-functions/), and reading a traceback from [Running Python](/programming/python/02-running-python/#read-an-error-message)

## Mental model

```mermaid
flowchart TB
  T["try block"] -->|no error| E["else block"]
  T -->|error, a kind fits| X["except block"]
  T -->|error, nothing fits| U["travels to the caller"]
  E --> F["finally block: always"]
  X --> F
  U --> F
```

## In depth

### The family of exceptions

Exceptions form a family tree. If you catch a parent, you catch all its children:

```tree
title The most important exceptions
folder BaseException
  bolt KeyboardInterrupt | Ctrl+C
  bolt SystemExit | from sys.exit()
  folder Exception | everything that a program can sensibly catch
    file ValueError | right type, wrong value
    file TypeError | wrong type
    folder LookupError
      file KeyError | not in the dictionary
      file IndexError | not in the list
    folder ArithmeticError
      file ZeroDivisionError
    folder OSError | the kernel said no
      file FileNotFoundError
      file PermissionError
      file FileExistsError
      file TimeoutError
      folder ConnectionError
        file ConnectionRefusedError | nobody listens there
        file ConnectionResetError | the other side hung up
```

So `except OSError` catches all of the problems with files and the network at once. Python takes the **first** `except` that fits, from top to bottom. Therefore, the children must stand above their parents.

Several kinds with the same plan go into one line:

```python title="several.py"
sales = {"harbour": "1240", "market": "ten"}
for branch in ["harbour", "market", "airport"]:
    try:
        print(branch, int(sales[branch]))
    except (KeyError, ValueError) as error:
        print(branch, "has no number:", type(error).__name__, error)
```

```text
harbour 1240
market has no number: ValueError invalid literal for int() with base 10: 'ten'
airport has no number: KeyError 'airport'
```

`type(error).__name__` is the name of the kind. You need it here, because the text of a `KeyError` is only the key, `'airport'`. Alone in a log, nobody would understand it. (Since Python 3.14, the brackets may be left out if there is no `as`.)

### The wide net

```python title="net.py"
def average(numbers):
    try:
        return sum(numbers) / len(numbres)
    except Exception:
        return 0

print(average([910, 1240]))
```

```text
0
```

The author wanted to be safe from an empty list. But look closely: there is a typing mistake, `numbres`. This is a `NameError`, and the wide net catches it, too. The function now gives 0 for **every** list, and nobody ever sees a message.

It can be even worse. `except:` without a kind also catches `KeyboardInterrupt`, so Ctrl+C no longer ends the program.

Rules:

1. Catch the **narrowest** kind for which you have a plan.
2. Put **as little as possible** into the `try` block, at best one line. Then it is clear where the error came from.
3. `except Exception` is right in one place: at the very top of a long-running program, or around one unit of work in a loop. And then you must **log it completely**.

### `else` and `finally`

```python title="full.py"
def load(text):
    print("open", repr(text))
    try:
        number = int(text)
    except ValueError:
        print("  bad number")
    else:
        print("  good:", number)
    finally:
        print("  close")

load("12")
load("x")
```

```text
open '12'
  good: 12
  close
open 'x'
  bad number
  close
```

- `else` runs if there was **no** error. Why not simply write it into the `try` block? Because then its own errors would be caught, too, and you wanted only those of `int`.
- `finally` runs **always**: after success, after a caught error, after an error that travels on, even after a `return`. It is for cleaning up. `with` is built on the same idea, and if there is a `with` for your thing, it is shorter.

:::danger[No `return` in `finally`]
It would swallow an error that is just travelling through. Python 3.14 warns you with a `SyntaxWarning`.
:::

### Raise an error yourself

If your function gets something that it cannot work with, say so, **at once and exactly**:

```python title="raise.py"
def split_bill(total, people):
    if people < 1:
        raise ValueError(f"people must be at least 1, got {people}")
    return total // people

print(split_bill(2000, 4))
print(split_bill(2000, 0))
```

```text
500
Traceback (most recent call last):
  File "/home/mira/python/raise.py", line 7, in <module>
    print(split_bill(2000, 0))
          ~~~~~~~~~~^^^^^^^^^
  File "/home/mira/python/raise.py", line 3, in split_bill
    raise ValueError(f"people must be at least 1, got {people}")
ValueError: people must be at least 1, got 0
```

Without the check, there would be a `ZeroDivisionError` here, and for -2 people even a wrong result. The message says three things: **what** is wrong, what was **expected**, and what was **there**. Compare it with "invalid input". At three in the morning, you will be thankful for the difference.

Now remember the function `stats` from the last page but one, which gave `None` for an empty list. With an exception, the caller cannot forget to check. If "nothing there" is a normal answer (a search without a hit), `None` is fine. If it means "I could not do my job", raise an exception.

### Your own kinds

If a caller should be able to tell your errors from others, give them a kind of their own:

```python title="own.py"
class ReportError(Exception):
    """A report cannot be used."""


class EmptyReport(ReportError):
    """The report has no lines."""


def total(text):
    if not text.strip():
        raise EmptyReport("the report has no lines")
    return sum([int(line.split(";")[1]) for line in text.splitlines()])


for text in ["harbour;1240\nstation;910", ""]:
    try:
        print(total(text))
    except ReportError as error:
        print(f"{type(error).__name__}: {error}")
```

```text
2150
EmptyReport: the report has no lines
```

`class ReportError(Exception):` means: "a new kind, a child of `Exception`". Classes are the topic of [their own page](/programming/python/13-classes/). For exceptions, these two lines are enough. The pattern is good for every larger program: **one parent** for all your errors, and children for those that somebody wants to treat differently.

### Turn one error into another, and keep the cause

The user of your program does not care about `KeyError: 'port'`. They want to know what to change in which file. So you catch the technical error and raise one that helps. With `from`, the original stays attached:

```python title="chain.py"
class ConfigError(Exception):
    """The configuration cannot be used."""


def port_of(config):
    try:
        return int(config["port"])
    except KeyError as error:
        raise ConfigError("app.conf: the setting 'port' is missing") from error
    except ValueError as error:
        raise ConfigError(f"app.conf: 'port' must be a number, got {config['port']!r}") from error


port_of({"port": "80a"})
```

```text
Traceback (most recent call last):
  File "/home/mira/python/chain.py", line 7, in port_of
    return int(config["port"])
ValueError: invalid literal for int() with base 10: '80a'

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "/home/mira/python/chain.py", line 14, in <module>
    port_of({"port": "80a"})
    ~~~~~~~^^^^^^^^^^^^^^^^^
  File "/home/mira/python/chain.py", line 11, in port_of
    raise ConfigError(f"app.conf: 'port' must be a number, got {config['port']!r}") from error
ConfigError: app.conf: 'port' must be a number, got '80a'
```

Read it from the bottom, as always: the clear message for the human is at the end. Above it stands the original, for whoever wants to go deeper.

If you raise an error in an `except` block **without** `from`, Python writes "During handling of the above exception, another exception occurred". This usually means that your repair itself has a bug.

A program can also look at the chain. After `raise ... from error`, the original is in the attribute `__cause__` of the new error. The error that was being handled is always in `__context__`, with or without `from`.

To hand on the **same** exception after you have noted something, write only `raise`:

```python title="again.py"
try:
    int("x")
except ValueError:
    print("cleaning up")
    raise
```

```text
cleaning up
Traceback (most recent call last):
  File "/home/mira/python/again.py", line 2, in <module>
    int("x")
    ~~~^^^^^
ValueError: invalid literal for int() with base 10: 'x'
```

And if you want to add a hint without changing the kind, use `error.add_note("while reading line 12")` before the `raise`. The note appears below the message.

### Look before you leap, or ask forgiveness

There are two styles:

```python title="styles.py"
from pathlib import Path

path = Path("report.txt")

if path.exists():
    print(path.read_text(encoding="utf-8"))
else:
    print("not there (asked first)")

try:
    print(path.read_text(encoding="utf-8"))
except FileNotFoundError:
    print("not there (tried it)")
```

```text
not there (asked first)
not there (tried it)
```

For files, the second one is better. Between `exists()` and `read_text()`, another program can delete the file. The question was answered, but the answer is old already. This gap is called a **race condition**. If you try it directly, there is no gap: the kernel does it or says no.

For simple values, the question is often easier to read, such as `if key in d` or `text.isdecimal()`. Both are allowed. In Python, trying is common and not slow.

### Errors in a loop: go on, but do not hide

Now your 400 reports. The program should go on after a bad one, and people must hear about it. **Collect** the failures:

```bash
mkdir -p inbox
printf 'harbour;1240\n' > inbox/1.txt
: > inbox/2.txt
printf 'market;ten\n' > inbox/3.txt
printf 'station;910\n' > inbox/4.txt
mkdir -p inbox/5.txt
```

```python title="collect.py"
import sys
from pathlib import Path


def total_of(path):
    text = path.read_text(encoding="utf-8")
    if not text:
        raise ValueError("the file is empty")
    return sum([int(line.split(";")[1]) for line in text.splitlines()])


def main():
    total = 0
    failed = []
    for path in sorted(Path("inbox").glob("*.txt")):
        try:
            total += total_of(path)
        except (OSError, ValueError, IndexError) as error:
            failed.append((path, error))

    print("total:", total)
    for path, error in failed:
        print(f"skipped {path}: {type(error).__name__}: {error}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

```bash
python3 collect.py
echo "exit code: $?"
```

```text
total: 2150
skipped inbox/2.txt: ValueError: the file is empty
skipped inbox/3.txt: ValueError: invalid literal for int() with base 10: 'ten'
skipped inbox/5.txt: IsADirectoryError: [Errno 21] Is a directory: 'inbox/5.txt'
exit code: 1
```

Three things together make this honest:

1. The good files are counted. One bad file does not stop the others.
2. Each failure is shown with **what** and **why**.
3. The exit code is 1, so a timer or a pipeline notices it.

(`inbox/5.txt` is a directory. You could avoid it with `is_file()`, but here it shows an `OSError`.)

```boxes
title The same bad file, three ways to deal with it
row Hide it
seg except Exception: pass | the total is wrong, and nobody knows | red
row Give up
seg no try at all | one file stops 399 others | orange
row Collect it
seg note it, go on, exit code 1 | the total is usable, and everybody knows what is missing | green
```

### What ends a program: `sys.exit`

`sys.exit(2)` raises the exception `SystemExit`. That is why `finally` and `with` still do their work on the way out. With a text, `sys.exit("no such directory")` prints it to standard error and ends with code 1. Good programs show a **user's** mistake like this, in one line, and keep the traceback for their own bugs:

```python title="friendly.py"
import sys
from pathlib import Path

try:
    text = Path("nothing.conf").read_text(encoding="utf-8")
except OSError as error:
    sys.exit(f"cannot read the settings: {error}")
```

```bash
python3 friendly.py
echo "exit code: $?"
```

```text
cannot read the settings: [Errno 2] No such file or directory: 'nothing.conf'
exit code: 1
```

### Keep the traceback as text

A program that runs at night must write the whole traceback somewhere, and then perhaps go on. The module `traceback` gives it to you as text. And with a few more lines, you can write what the variables were at that moment:

```python title="crashreport.py"
import traceback


def total(line):
    branch, amount = line.split(";")
    return int(amount)


try:
    total("market;ten")
except ValueError as error:
    text = traceback.format_exc()
    print(text.splitlines()[-1])
    for frame, number in traceback.walk_tb(error.__traceback__):
        code = frame.f_code
        if code.co_name != "<module>":
            print(f"in {code.co_name}, line {number}: {frame.f_locals}")
```

```text
ValueError: invalid literal for int() with base 10: 'ten'
in total, line 6: {'line': 'market;ten', 'branch': 'market', 'amount': 'ten'}
```

1. `traceback.format_exc()` is the complete traceback of the error that is being handled, as one text. This is what you write into a log. (With `logging`, `log.exception` does it for you, see [Logging](/programming/python/21-logging/).)
2. `error.__traceback__` is the way of the error through the functions. `walk_tb` goes through it, step by step, from the outside to the inside.
3. Each step has a *frame*: `f_code.co_name` is the name of the function, and `f_locals` its variables at the moment of the crash.

Be careful with the variables. There may be a password in them. Error trackers such as Sentry work exactly like this, and they have lists of names that must be hidden.

### `assert` is not for users

`assert condition, "message"` stops the program if the condition is false. It is for tests and for things that can **never** happen if your own code is right. Never check input with it. If Python runs with `-O` (optimize), all `assert` lines are left out:

```bash
python3 -c 'assert 1 > 2, "wrong"; print("still here")' 2>&1 | tail -1
python3 -O -c 'assert 1 > 2, "wrong"; print("still here")'
```

```text
AssertionError: wrong
still here
```

(Your program can ask which case it is: `__debug__` is true normally, and false with `-O`.)

### Several errors at once: exception groups

When a program does many things at the same time, several of them can fail. Since Python 3.11, an `ExceptionGroup` can carry several exceptions, and `except*` picks some kinds out of it:

```python title="group.py"
errors = [ValueError("bad number in 3.txt"), PermissionError("4.txt")]
try:
    raise ExceptionGroup("two reports failed", errors)
except* ValueError as group:
    print("values:", group.exceptions)
except* OSError as group:
    print("files:", group.exceptions)
```

```text
values: (ValueError('bad number in 3.txt'),)
files: (PermissionError('4.txt'),)
```

Unlike with `except`, **several** blocks can run here. `except*` also looks into groups inside the group. What fits no block travels on as a smaller `ExceptionGroup`. You will meet these groups with `asyncio` in stage 5. For now, it is enough to recognise them.

```fact
"Errors should never pass silently."
This is a line from the "Zen of Python", a poem with the principles of the language. Type `import this` after the prompt `>>>`, and Python shows you all of it.
```

## Worked example

**Problem:** a program asks a service for the state of an order. The service sometimes does not answer for a moment. Then it is worth trying again. But if the order does not exist, trying again is useless.

1. **Which errors are there, and who can do something?**

   | Error | Plan |
   | --- | --- |
   | No answer (`TimeoutError`, `ConnectionError`) | Wait, try again, at most 3 times |
   | Order unknown (`KeyError`) | Say so. Never repeat it |
   | Everything else | No plan. Let it go up |

2. **Write it.** The service is played by a function that fails twice:

   ```python title="retry.py"
   import time

   answers = [TimeoutError("no answer"), ConnectionResetError("connection lost"), {"A7": "ready"}]


   def ask_service(order):
       answer = answers.pop(0)
       if isinstance(answer, Exception):
           raise answer
       return answer[order]


   def with_retry(action, attempts=3, wait=0.1):
       """Call action again after a network problem."""
       for attempt in range(1, attempts + 1):
           try:
               return action()
           except (TimeoutError, ConnectionError) as error:
               if attempt == attempts:
                   raise
               print(f"attempt {attempt} failed: {error}, next one in {wait:.1f} s")
               time.sleep(wait)
               wait *= 2


   print(with_retry(lambda: ask_service("A7")))
   ```

   ```text
   attempt 1 failed: no answer, next one in 0.1 s
   attempt 2 failed: connection lost, next one in 0.2 s
   ready
   ```

   In the list `answers`, there are two exceptions that nobody has raised yet. `TimeoutError("no answer")` only **builds** the object, like any other value. Only `raise` sets it off. And `except ConnectionError` also catches the `ConnectionResetError`, since it is a child of it.
3. **Read the last attempt.** `raise` hands on the real error. The caller gets it after three attempts, instead of a mysterious `None`.
4. **Which errors are not in the `except`?** `KeyError` for an unknown order goes up at once. Good.
5. **One question remains:** is it safe to repeat the action? Asking for a state is. "Pay 20" is not, because perhaps the first attempt had worked, and only the answer was lost. Stage 8 comes back to this.

## Demo lab

Files are in
[`labs/programming/python/10-errors`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/10-errors).

You write `settings.py`, which reads and checks a configuration. The check imports it.

1. Define `class SettingsError(Exception):` with a docstring.
2. Write `load(path)`. It reads lines of the form `name=value`, skips empty lines and lines with `#`, and gives a dictionary.
3. If the file cannot be read, raise a `SettingsError` with the path in its message, and keep the cause with `from`.
4. A line without `=` is a `SettingsError` with the number of the line in the message, such as `line 3`.
5. Write `port(settings)`. It gives the setting `port` as a number. If it is missing, or not a number, or not between 1 and 65535, raise a `SettingsError` that names `port` and, if there is one, shows the wrong value.
6. All other errors must not be caught. (The check calls `load(None)` and expects a `TypeError`.)
7. Below `if __name__ == "__main__":`, print the port of the file in `sys.argv[1]`. A `SettingsError` must end the program with one line and exit code 1, without a traceback.
8. `python3 check.py ~/python/settings.py`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```python title="settings.py" norun
import sys
from pathlib import Path


class SettingsError(Exception):
    """The settings cannot be used."""


def load(path):
    """Return the settings of a file as a dictionary."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise SettingsError(f"cannot read {path}: {error.strerror}") from error
    result = {}
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, value = line.partition("=")
        if not separator:
            raise SettingsError(f"{path}, line {number}: no '=' in {line!r}")
        result[name.strip()] = value.strip()
    return result


def port(settings):
    """Return the port as a number."""
    if "port" not in settings:
        raise SettingsError("the setting 'port' is missing")
    text = settings["port"]
    try:
        number = int(text)
    except ValueError as error:
        raise SettingsError(f"port must be a number, got {text!r}") from error
    if not 1 <= number <= 65535:
        raise SettingsError(f"port must be from 1 to 65535, got {number}")
    return number


if __name__ == "__main__":
    try:
        print(port(load(sys.argv[1])))
    except SettingsError as error:
        sys.exit(f"error: {error}")
```

`strerror` of an `OSError` is only its text, such as "No such file or directory".

</details>

## Exercises

**Recall**

1. What happens to an exception that nobody catches?
2. When does `finally` run?
3. What is the difference between `raise` and `raise X from error`?

**Apply**

4. Write `ask_number(question)`, which asks with `input` until the user types a whole number.
5. Write `safe_get(data, *keys)`, which goes into nested dictionaries and lists. `safe_get(pod, "spec", "containers", 0, "image")` gives the value, or `None` if a part is missing.
6. Print one line for a missing directory, instead of a traceback, and end with exit code 2.

**Troubleshoot**

7. A program ignores Ctrl+C. Which line do you search for?
8. In the log there is only `error: 'name'`. What kind of error was it probably, and how do you improve the message?
9. The `except FileNotFoundError` is never reached, although the file is missing. Above it stands `except OSError`. Explain it.

**Design**

10. A nightly job processes 10,000 orders. 3 of them are broken. And another time, 9,998 are broken. What should happen in each case?
11. Your function looks up a user. Is "not found" an exception or a `None`? Name one case for each.
12. A web service gets an unexpected exception in one request. What does the user see, what goes into the log, and does the service end?

<details>
<summary>Solutions</summary>

1. It travels to the top and ends the program with a traceback and exit code 1.
2. Always: after success, after a caught error, and before an uncaught one travels on.
3. `raise` alone hands on the current exception. `raise X from error` raises a new one and keeps the old one as its cause.
4. ```python norun
   def ask_number(question):
       while True:
           try:
               return int(input(question))
           except ValueError:
               print("Please type a whole number.")
   ```

5. ```python
   def safe_get(data, *keys):
       for key in keys:
           try:
               data = data[key]
           except (KeyError, IndexError, TypeError):
               return None
       return data

   pod = {"spec": {"containers": [{"image": "nginx:1.29"}]}}
   print(safe_get(pod, "spec", "containers", 0, "image"), safe_get(pod, "spec", "volumes", 0))
   ```

   ```text
   nginx:1.29 None
   ```

   `LookupError` instead of the first two would do as well. The `TypeError` appears if a part is not a dictionary or a list.

6. Print the message with `print(..., file=sys.stderr)`, and then `sys.exit(2)`. (`sys.exit` with a text always gives 1.)
7. `except:` without a kind, or `except BaseException`.
8. A `KeyError`: its text is only the key. Log the kind, too, and what you were doing: `f"order {number}: {type(error).__name__}: {error}"`, or in stage 3, the whole traceback with `logging`.
9. `FileNotFoundError` is a child of `OSError`, and the first fitting `except` wins. Put the child above.
10. With 3: go on, report the three, exit code not 0 or a warning. With 9,998, something is fundamentally wrong, such as the format or the connection. Stop after, for example, 5 percent or 20 failures in a row. A limit protects you from "successfully" doing nonsense.
11. `None` for a search box, where "not found" is normal. An exception when the user must exist, for example the owner of an order. Many programs offer both, like a dictionary with `get` and `[ ]`.
12. The user sees a general message with a number to refer to, never the traceback, since it may show secrets. The log gets the full traceback and this number. The service goes on, because the other requests are fine.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory adds up reports. `./setup.sh ~/python/lab10` creates them, and `python3 broken.py ~/python/lab10` starts the program.

```python title="broken.py" norun
import sys
from pathlib import Path

total = 0
for path in sorted(Path(sys.argv[1]).glob("*.txt")):
    try:
        file = path.open(encoding="utf-8")
        for line in file:
            name, sales = line.split(";")
            total += int(sales)
        file.close()
    except:
        pass
print("total:", totl if total else total)
```

**What Lena reports:** "It says `total: 0` for an empty directory, and for the real one it crashes. My colleague says the crash is new, since the `try` was there to prevent all crashes."

With the files of `setup.sh`, the right output is as follows, with exit code 1. A report counts completely or not at all:

```text title="Example run"
total: 2150
skipped b.txt: ValueError: invalid literal for int() with base 10: 'ten\n'
```

<details>
<summary>Solution</summary>

1. The crash: `totl` is a typing mistake, outside the `try`. The last line should simply be `print("total:", total)`.
2. `except: pass` hides everything, also Ctrl+C. Name the kinds: `except (OSError, ValueError) as error`, and collect.
3. `total += ...` in the loop: in `b.txt`, the first line is good and the second one is bad. So half a file is counted. Add up in a second name, and add it to `total` only at the end of the file, in the `else`.
4. After an error, `file.close()` is skipped. Use `with`.

```python title="fixed.py" norun
import sys
from pathlib import Path

total = 0
failed = []
for path in sorted(Path(sys.argv[1]).glob("*.txt")):
    subtotal = 0
    try:
        with path.open(encoding="utf-8") as file:
            for line in file:
                name, sales = line.split(";")
                subtotal += int(sales)
    except (OSError, ValueError) as error:
        failed.append(f"skipped {path.name}: {type(error).__name__}: {error}")
    else:
        total += subtotal
print("total:", total)
for message in failed:
    print(message, file=sys.stderr)
sys.exit(1 if failed else 0)
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do you do with an error for which you have no plan?
- `except Exception: pass`
+ Let it travel on
- Print "error" and go on
! A visible crash is better than a hidden wrong result.

? Type the word that creates and throws an exception yourself.
= raise
! As in `raise ValueError("...")`.

? `except OSError` stands above `except FileNotFoundError`. The file is missing. Which block runs?
+ The one of `OSError`
- The one of `FileNotFoundError`
- Both, one after the other
! The first fitting one wins, and `FileNotFoundError` is a child of `OSError`.

? Which block runs in every case?
- `else`
- `except`
+ `finally`
! It is the place for cleaning up, if there is no `with`.

? Why should the `try` block be small?
+ So that you know which line can cause the caught error
- Because a `try` block is slow
- Because only three lines are allowed
! A large block catches errors that you did not think of.

? What does `raise ConfigError("...") from error` add?
- It repeats the action
+ It keeps the original error as the cause
- It hides the original error
! The traceback then shows both.

? A script skips 5 bad files out of 100. Which exit code is right?
- 0, because most files worked
+ Not 0, because something needs attention
- 0, if fewer than 10 percent failed
! Then a pipeline or a timer notices it.

? Type the exception that `int("abc")` raises.
= ValueError
! The type (a text) is right, but its value does not fit.

? Why is `except:` without a kind especially bad?
- It is slower
- It is a syntax error
+ It also catches Ctrl+C and `sys.exit`
! These are not children of `Exception`, for a good reason.

? Where does `assert` belong?
+ In tests and checks of your own code
- In checks of what the user types
- Around network calls
! With `python3 -O`, all `assert` lines disappear.
```

## Common mistakes

- **Catching and only printing "error".** Without the kind, the file and the reason, the message is useless.
- **Returning `None`, `-1` or `""` for a failure.** The caller goes on with it, and the crash comes later, somewhere else.
- **Logging and raising at every level.** Then the same error stands five times in the log. Either deal with it or hand it on.
- **Repeating everything.** Only errors that can disappear by themselves are worth a second try.

## In production

- **Alarms** need a non-zero exit code, or a counter of errors. A log line alone wakes nobody.
- **Kubernetes** starts a crashed container again. So "crash early and clearly" is a good strategy if a necessary setting is missing: the rollout stops, and the old version goes on.
- **Tracebacks contain data.** Some tools show the values of all variables, passwords included. Never show them to users.
- **Error messages are an interface.** People search for them, and alarms look for them. Do not change them without need.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | No exceptions for normal errors. A function gives back a result **and** an error, and you check `if err != nil` directly after the call |
| Rust | `Result` is either a value or an error, and the compiler warns if you ignore it. The `?` hands the error up, like an exception that you must write down |
| Java | Similar to Python. For some kinds, the compiler forces you to catch or announce them |

All of them answer the same question: who has a plan? In Python, the way up is invisible in the code. In Go and Rust, you see it in each line.

## Oral questions

1. *Where in a program do you catch exceptions?* Strong answer: where somebody can do something about it, narrow kinds, and at the top of the program a last place that logs everything. ([The wide net](#the-wide-net))
2. *What is wrong with `except Exception: pass`?* Strong answer: hides bugs and outages, the wrong results come later; and the one place where a wide net is right. ([The wide net](#the-wide-net))
3. *How does a batch job deal with bad entries?* Strong answer: collect, go on, report, exit code, a limit for too many failures. ([Errors in a loop](#errors-in-a-loop-go-on-but-do-not-hide))
4. *What makes a good error message?* Strong answer: what, where, expected, found, and what to do, without secrets. ([Raise an error yourself](#raise-an-error-yourself))
5. *Check first or try and catch?* Strong answer: race condition for files, readability for values. ([Look before you leap](#look-before-you-leap-or-ask-forgiveness))

## Cheat sheet

| Task | How |
| --- | --- |
| Catch one kind | `except ValueError as error:` |
| Several kinds | `except (KeyError, ValueError) as error:` |
| Only if no error | `else:` |
| Always | `finally:` |
| Raise | `raise ValueError(f"port must be a number, got {x!r}")` |
| Own kind | `class ReportError(Exception):` with a docstring |
| New error, keep the cause | `raise ConfigError("...") from error` |
| Hand on the same one | `raise` |
| Add a hint | `error.add_note("...")` |
| Name of the kind | `type(error).__name__` |
| End with a message | `sys.exit("error: ...")`, code 1 |

## Primary sources

- [Errors and exceptions](https://docs.python.org/3/tutorial/errors.html)
- [Built-in exceptions](https://docs.python.org/3/library/exceptions.html), with the whole family tree
- [The `try` statement](https://docs.python.org/3/reference/compound_stmts.html#the-try-statement)

```next
Your programs fail honestly: they go on where they can, and say exactly what is missing.
You now have eleven scripts. Each has its own copy of `parse`, of `write_safely` and of `with_retry`. You know what happens to copies.
/programming/python/11-modules-and-packages/ | Modules and packages
```
