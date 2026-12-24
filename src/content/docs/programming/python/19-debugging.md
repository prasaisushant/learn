---
title: Debugging
description: Find the cause of a mistake step by step, with long tracebacks, the debugger pdb, halving, the smallest example, and programs that hang.
sidebar:
  label: Debugging
  order: 19
---

*Tested with Python 3.14.6 on Linux. Time: about 75 minutes with the lab.*

```story
The evening report is 7 cups too high. Only on Tuesdays.
Lena's colleague has a method: change something, start again, look whether it is better. After two hours, eleven lines are different, the report is 9 cups too high, and nobody knows any more what the program looked like in the morning.
You sit down, change nothing, and ask a question.
```

```guess
? A calculation in 1,000 steps gives a wrong result. After how many looks do you know the wrong step, if you look cleverly?
- About 1,000
- About 500
+ About 10
! Look in the middle: is it still right there? Then the mistake is in the second half. Each look halves the rest, and 2 to the power of 10 is 1,024.
```

## The basics first

### A detective does not guess

A bad detective has a suspect and looks for evidence. A good one collects facts and excludes. Debugging is not a talent. It is a procedure with five steps:

1. **Repeat it.** With which input does it always happen? Without this, you can never know whether you have repaired it.
2. **Make it small.** Remove everything that is not needed for the mistake.
3. **Look.** What is really in the variables, at the place where you **believe** you know it?
4. **One guess, one test.** "If this is the reason, then I must see ... here." Change **one** thing.
5. **Repair the cause**, write a test for it, and take back everything that you tried on the way.

The mistake is always in a place where you think: "I do not have to look there, this is certainly right."

### The oldest tool: print

```python title="stock.py"
def total(deliveries):
    result = 0
    seen = []
    for name, count in deliveries:
        if name in seen:
            continue
        seen.append(name)
        print(f"{name=} {count=} {result=}")
        result += count
    return result


print(total([("cups", 7), ("plates", 4), ("cups ", 7), ("cups", 7)]))
```

```text
name='cups' count=7 result=0
name='plates' count=4 result=7
name='cups ' count=7 result=11
18
```

The form `{name=}` shows the name **and** the value, and it shows a text with its quotation marks. So you see what `print(name)` would have hidden: `'cups '` with a space at the end. That is why it was counted twice.

`print` is fine for a quick look. Its weakness: for each new question, you must change the program and start again. And afterwards, you must remove all of them.

### Stop the time: `breakpoint()`

What you really want is this: the program stops at a certain line, and you can look around as long as you like. This is a **debugger**. Python has one built in, it is called `pdb`. Write one line at the place that interests you:

```python title="stock2.py" norun
def total(deliveries):
    result = 0
    seen = []
    for name, count in deliveries:
        if name in seen:
            continue
        breakpoint()
        seen.append(name)
        result += count
    return result


print(total([("cups", 7), ("plates", 4), ("cups ", 7), ("cups", 7)]))
```

Now start it with `python3 stock2.py`. The program stops there, and you get the prompt `(Pdb)`. Everything after it is typed by you:

```text title="Example run"
> /home/mira/python/stock2.py(7)total()
-> breakpoint()
(Pdb) p name, count, result
('cups', 7, 0)
(Pdb) c
> /home/mira/python/stock2.py(7)total()
-> breakpoint()
(Pdb) c
> /home/mira/python/stock2.py(7)total()
-> breakpoint()
(Pdb) p name
'cups '
(Pdb) p seen
['cups', 'plates']
(Pdb) q
Quitting pdb will kill the process. Quit anyway? [y/n]
```

1. The line with `>` says where you are: the file, the line number in brackets, and the function. The line with `->` shows this line of the program. Here, it is `breakpoint()` itself. When you move on with `n`, it is always the line that comes **next** and has not run yet.
2. `p` means "print". You can write any expression after it.
3. `c` means "continue": go on until the next stop. In a loop, it is the next round.
4. In the third round, you see `'cups '`, although `seen` contains `'cups'`. **There it is.**
5. `q` means "quit". If the stop came from `breakpoint()`, Python asks once more. Answer with `y`.

```scene
title The debugger stops the time
y person 0,0.7 "You" "(Pdb)"
l gear 50,0.7 "The program" "standing still"
v box 100,0 "name, result" "the variables"
n file 100,1.4 "the next line" "not yet run"
step The program comes to `breakpoint()` and stops. Nothing is lost. | l>y "I am in line 7" gray | hi l
step You look at everything, in any order, as often as you like. | y>v "p name" blue | hi y,v
step You let exactly one line run. | y>l "n" green ; l>n "one step" green | hi n
step Or you let it go on to the next stop. | y>l "c" green | hi l
```

:::tip[First visit?]
Learn the five steps, `f"{x=}"`, and `breakpoint()` with the commands `p`, `n`, `c` and `q`. With these, you find 90 percent of all mistakes. "After the crash" and "programs that hang" are for the day when you need them, and that day will come.
:::

## Why this matters

A job lost about 3 of 40,000 invoices each night. Four people looked at the code for a week. Everybody had a theory: the network, the database, "Python and threads". Each theory was built in, with a new version, and each time they waited one night.

The fifth one did not look at the code, but compared: which three are missing? Yesterday's, too? All of them had an amount of exactly `0.00`. In the code stood `if amount:`. You know this trap since the page about [decisions](/programming/python/05-decisions-and-loops/). The search took 20 minutes, since it began with the **data** and not with a theory.

## Objectives

After this page you can:

- read a long traceback, also with several causes
- move through a program with `pdb`, up and down the stack
- look at a program after a crash
- find the wrong step by halving, in data and in the history of Git
- build the smallest example that still shows the mistake
- find out where a program hangs, without stopping it

## Prerequisites

- [Running Python](/programming/python/02-running-python/): the parts of a traceback
- [Errors](/programming/python/10-errors/): causes with `from`
- [Testing](/programming/python/18-testing/)

## Mental model

```mermaid
flowchart LR
  S["The start:<br/>all values are right"] --> M["?"] --> E["The end:<br/>the result is wrong"]
  M -->|"right here? search to the right"| E
  M -->|"wrong here? search to the left"| S
```

Between the last place where everything is right and the first place where something is wrong lies the mistake. **Debugging means bringing these two places closer together.** The place of the crash is only where it was noticed. The cause is often far before it.

## In depth

### Read a long traceback

```python title="orders.py"
def parse(line):
    name, count = line.split(";")
    return {"name": name, "count": count}


def load(lines):
    return [parse(line) for line in lines]


def report(orders):
    total = 0
    for order in orders:
        total += order["count"]
    return total


orders = load(["tea;2", "cake;1"])
print(report(orders))
```

```text
Traceback (most recent call last):
  File "/home/mira/python/orders.py", line 18, in <module>
    print(report(orders))
          ~~~~~~^^^^^^^^
  File "/home/mira/python/orders.py", line 13, in report
    total += order["count"]
TypeError: unsupported operand type(s) for +=: 'int' and 'str'
```

1. **Begin at the bottom:** kind and message. A number plus a text. So somewhere, a number is a text.
2. **Go up to the first line of your own code.** In programs with frameworks, 30 lines may belong to foreign libraries. Skip them. Look for paths of your project.
3. **Ask: which value is wrong, and where does it come from?** `order["count"]` is a text. `report` has only received it. It was created in `parse`. So the crash is in line 13, and **the mistake is in line 3**: `int(count)` is missing.

If there are several tracebacks, look at the sentence between them:

| Sentence | Meaning | Read first |
| --- | --- | --- |
| `The above exception was the direct cause of the following exception` | Somebody wrote `raise ... from error` | The first one, it is the cause |
| `During handling of the above exception, another exception occurred` | In the `except`, a second mistake happened | Both. The second one is often a bug in your error handling |

`[Previous line repeated 995 more times]` means a function that calls itself without an end.

### The commands of pdb

You do not have to change the program. `python3 -m pdb PROGRAM ARGUMENTS` starts it in the debugger and stops at the first line:

```text title="Example run"
> orders.py(1)<module>()
-> def parse(line):
(Pdb) b 13
Breakpoint 1 at orders.py:13
(Pdb) c
> orders.py(13)report()
-> total += order["count"]
(Pdb) p order
{'name': 'tea', 'count': '2'}
(Pdb) w
  /usr/lib/python3.14/bdb.py(913)run()
-> exec(cmd, globals, locals)
  <string>(1)<module>()
  orders.py(18)<module>()
-> print(report(orders))
> orders.py(13)report()
-> total += order["count"]
(Pdb) u
> orders.py(18)<module>()
-> print(report(orders))
(Pdb) p type(orders)
<class 'list'>
(Pdb) q
```

`b 13` sets a stop at line 13, `c` runs until there, `w` shows the way that led here, `u` goes up to the caller. The first two entries of `w`, `bdb.py` and `<string>`, belong to the debugger itself.

| Command | Long form | What it does |
| --- | --- | --- |
| `n` | `next` | Run this line, and stop at the next one in this function |
| `s` | `step` | The same, but go **into** a function that is called |
| `r` | `return` | Run until this function ends |
| `unt` | `until` | Like `n`, but do not go back in a loop. So you leave the loop |
| `c` | `continue` | Run until the next stop |
| `l`, `ll` | `list`, `longlist` | Show the code around, or the whole function |
| `p X`, `pp X` | | Show a value, `pp` with nice line breaks |
| `a` | `args` | The arguments of this function |
| `w` | `where` | The stack: who called whom |
| `u`, `d` | `up`, `down` | Go to the caller, and back |
| `b 11` | `break` | A stop at line 11. `b file.py:11`, or `b function` |
| `b 11, count == 0` | | Only if the condition is true |
| `cl 1` | `clear` | Delete stop number 1 |
| `display X` | | Show X again at each stop, if it has changed |
| `interact` | | A normal Python prompt with all variables |
| `!x = 5` | | Run a line of Python, even change a variable. The `!` helps if the name is also a command |
| `q` | `quit` | End |
| Enter | | Repeat the last command |

The **condition** is the greatest help in a loop with 40,000 rounds: `b 9, amount == 0` stops only at the interesting ones.

In VS Code and PyCharm, you have the same with the mouse: click beside the line number, press F5. On a server, you only have `pdb`. That is why it is worth learning.

### After the crash

The program has crashed after two hours. Do you have to start again? Not if it was started under the debugger. It then waits before the first line, and with `c` you let it run:

```bash norun
python3 -m pdb orders.py
```

```text title="Example run"
> orders.py(1)<module>()
-> def parse(line):
(Pdb) c
Traceback (most recent call last):
  File "/usr/lib/python3.14/pdb.py", line 3656, in main
    pdb._run(target)
    ~~~~~~~~^^^^^^^^
  File "/usr/lib/python3.14/pdb.py", line 2566, in _run
    self.run(target.code)
    ~~~~~~~~^^^^^^^^^^^^^
  File "/usr/lib/python3.14/bdb.py", line 913, in run
    exec(cmd, globals, locals)
    ~~~~^^^^^^^^^^^^^^^^^^^^^^
  File "<string>", line 1, in <module>
  File "orders.py", line 18, in <module>
    print(report(orders))
          ~~~~~~^^^^^^^^
  File "orders.py", line 13, in report
    total += order["count"]
TypeError: unsupported operand type(s) for +=: 'int' and 'str'
Uncaught exception. Entering post mortem debugging
Running 'cont' or 'step' will restart the program
> orders.py(13)report()
-> total += order["count"]
(Pdb) p order
{'name': 'tea', 'count': '2'}
(Pdb) u
> orders.py(18)<module>()
-> print(report(orders))
(Pdb) p orders
[{'name': 'tea', 'count': '2'}, {'name': 'cake', 'count': '1'}]
(Pdb) q
```

`pdb` catches the exception, says `Entering post mortem debugging`. The first files in the traceback, `pdb.py` and `bdb.py`, are the debugger, skip them. Now you stand **at the place of the crash, with all variables**. `p order` shows the value that was a text. With `u`, you go up to the caller. 
For a long job, take `python3 -m pdb -c continue PROGRAM`. `-c` gives `pdb` its first command, so the program runs at once and stops if it crashes. If it ends **well**, `pdb` says `The program finished and will be restarted`, and waits at line 1. Leave with `q` there. `c` would run the whole job a second time.

With pytest, it is `pytest --pdb`: at the first red test, you are in it. In a program of your own, `python3 -i PROGRAM` keeps the prompt open after the end, and there, `import pdb; pdb.pm()` leads to the last crash.

### Halve it

With 40,000 lines of data and one that is bad, do not read. Cut:

```python title="halve.py"
def process(lines):
    for line in lines:
        int(line.split(";")[1])


def first_bad(lines):
    """Return the index of the first line that process cannot handle."""
    low, high = 0, len(lines)
    looks = 0
    while high - low > 1:
        middle = (low + high) // 2
        looks += 1
        try:
            process(lines[low:middle])
        except (ValueError, IndexError):
            high = middle
        else:
            low = middle
    print("looks:", looks)
    return low


lines = [f"cup;{number}" for number in range(40_000)]
lines[31_337] = "cup;twelve"
bad = first_bad(lines)
print(bad, lines[bad])
```

```text
looks: 15
31337 cup;twelve
```

If the first half goes through, the bad line is in the second half, and `low` moves up. Otherwise `high` moves down. After 15 looks, one is left. By hand, it is the same: `head -n 20000 data.txt > half.txt`, start the program, look, and halve again.

**Git can do the same with time.** "Two weeks ago, it worked." Between then and now, there are 200 changes:

```bash norun
git bisect start
git bisect bad
git bisect good v1.4
git bisect run pytest -q test_report.py
git bisect reset
```

`bad` means "the current version is broken", `good v1.4` "this old one was fine". Git takes a version in the middle and runs your test. The exit code says good or bad, and Git halves on. After about 8 rounds, it names the first bad change. This is one more reason for small changes and good tests. `reset` brings you back to where you were.

### The smallest example

Your program has 2,000 lines, a database and a queue. The mistake needs perhaps five of them. **Take away, piece by piece, and check after each step whether it still happens:**

1. Replace the database by a fixed list.
2. Throw out functions that have nothing to do with it.
3. Make the data shorter: one entry instead of 400.
4. If the mistake disappears, put the last piece back. **It has something to do with it.** Now you have learned something.

In half of the cases, you see the reason yourself on the way. In the other half, you have a small file that you can show to somebody. Every maintainer of a library will ask for exactly this.

And if nothing helps: explain the program aloud, line by line, to somebody who knows nothing about it. It can be a rubber duck. "Here, I take the name, which is never empty, because... oh." It is called *rubber duck debugging*, and it works, since you must say aloud what you had only assumed.

### The program hangs

No crash, no output, nothing. What is it doing? First ask the system, with the tools from the Linux pages: does `top` show 100 percent CPU? Then it runs in circles. 0 percent? Then it is waiting for something: network, a lock, a file, the keyboard.

Then ask Python. Ctrl+C gives a traceback that shows where it was. On a server, you do not want to stop it. Prepare your program with two lines:

```python title="hang.py" norun
import faulthandler
import signal
import time

faulthandler.register(signal.SIGUSR1)


def wait_for_answer():
    time.sleep(60)


def main():
    wait_for_answer()


main()
```

```bash
python3 hang.py &
sleep 1
kill -USR1 $!
sleep 0.3
kill $!
```

```text title="Example run"
Current thread 0x00007fdfb3dbd740 [python3] (most recent call first):
  File "/home/mira/python/hang.py", line 9 in wait_for_answer
  File "/home/mira/python/hang.py", line 13 in main
  File "/home/mira/python/hang.py", line 16 in <module>
```

Because of `faulthandler.register`, the signal `USR1` does not end the program. (A program that is **not** prepared like this is killed by it. So look into the source before you try it on a living service.) `faulthandler` writes where each thread is at the moment ("most recent call **first**", so this time, the top line is the interesting one), and the program goes on. (Here, the last line ends it. `$!` is the process number of the last program started in the background.)

For a service, a file is better than the terminal: `stacks = open("stacks.txt", "a")`, and then `faulthandler.register(signal.SIGUSR1, file=stacks, all_threads=True)`. Keep the name `stacks` as long as the program lives, otherwise Python closes the file. This even works if the program is stuck deep inside a library written in C.

If nothing is prepared, there are two ways from outside:

- `py-spy dump --pid 1234` shows the stack of any running Python program. It must be installed (`uvx py-spy`), and it needs the right to look into other processes, so usually `sudo`.
- `python3 -m pdb -p 1234`, since Python 3.14, connects the debugger to a running program of the same Python version. It really stops the program while you look, so be careful in production. And it gets in only when Python runs its next instruction. If the program is blocked because it waits for the network or a disk, you see nothing. For such a hang, use `py-spy dump`.

### Strange cases

| You observe | Think of |
| --- | --- |
| It works here, but not there | Another Python, other packages, another directory, environment variables, time zone, user |
| It happens only sometimes | Order of threads, time, chance, order of files (`glob` is not sorted), leftovers of the last run |
| It disappears when you add `print` | Time. Threads or processes that overtake each other |
| Your change has no effect | You are changing another file than the one that runs. `print(__file__)` |
| It is impossible | One of your assumptions is false. Write them down and check each one |

`python3 -X dev PROGRAM` switches on additional checks: files that were never closed, forgotten `await`, old functions. Try it when something is strange, and always in tests.

### What remains in the program?

- Remove each `breakpoint()`. In a service without a terminal, there is nobody who types, and the program simply ends. A tool finds forgotten ones, see the next page. In an emergency, `PYTHONBREAKPOINT=0` switches all of them off.
- **Write a test for the bug.** You have the smallest example, so it is nearly finished.
- Ask: where else is the same thought? A mistake that you made once, you often made three times.
- Ask: why did nobody notice? Perhaps a check at the border is missing, or a log line.

```fact
A real insect sticks in the logbook.
In 1947, engineers found a moth in a relay of the computer Mark II. They taped it into the book and wrote: "First actual case of bug being found." The joke works only because the word "bug" was already usual for a technical mistake. Edison used it in the 1870s.
```

## Worked example

**Problem:** the report is too high on Tuesdays. The program:

```python title="weekly.py"
RATES = {"mon": 1, "tue": 1}


def add_bonus(rates):
    rates["tue"] += 1
    return rates


def cups(day, orders):
    return orders * RATES[day]


def report(orders):
    lines = []
    for day, count in orders:
        lines.append((day, cups(day, count)))
    special = add_bonus(RATES)
    lines.append(("bonus", special["tue"]))
    return lines


print(report([("mon", 5), ("tue", 7)]))
print(report([("mon", 5), ("tue", 7)]))
```

```text
[('mon', 5), ('tue', 7), ('bonus', 2)]
[('mon', 5), ('tue', 14), ('bonus', 3)]
```

1. **Repeat it.** The first call gives 7 for `tue`, the second one 14. The same input, two results! So there is something that survives between the calls.
2. **What can survive?** Global variables, class attributes, default values, files, caches. Here, there is one: `RATES`.
3. **Guess, and predict:** "If `RATES` is the reason, then it must be different before the second call."

   ```text title="Example run"
   > weekly.py(1)<module>()
   -> RATES = {"mon": 1, "tue": 1}
   (Pdb) b report
   Breakpoint 1 at weekly.py:14
   (Pdb) c
   > weekly.py(14)report()
   -> lines = []
   (Pdb) p RATES
   {'mon': 1, 'tue': 1}
   (Pdb) c
   [('mon', 5), ('tue', 7), ('bonus', 2)]
   > weekly.py(14)report()
   -> lines = []
   (Pdb) p RATES
   {'mon': 1, 'tue': 2}
   (Pdb) q
   ```

   Right. `tue` was 1, and now it is 2.
4. **Who changes it?** `add_bonus` gets the same dictionary and changes it. Two names, one object, once more.
5. **Repair the cause:** `return rates | {"tue": rates["tue"] + 1}`. This makes a new dictionary. (Wrong would be to set `RATES` back at the beginning of `report`. This only hides it.)
6. **Write a test:** call `report` twice with the same input and compare. **And look for siblings:** which other functions change their arguments?

## Demo lab

Files are in
[`labs/programming/python/19-debugging`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/19-debugging).

The rule of this lab: **do not read the program from top to bottom.** Use the debugger, and find each mistake by looking at values.

1. `./setup.sh ~/python/lab19` creates `delivery.py` and `orders.txt` with 4,000 lines.
2. Run `python3 delivery.py orders.txt` in this directory. It crashes. Start it with `python3 -m pdb -c continue delivery.py orders.txt`, and look at the bad line with `p line` and `p number`. Then compare the number with what `grep -n seven orders.txt` says.
3. This is the rule for bad lines: they are skipped, and their numbers, counted from 1, are printed. The program has a place for that, but it does not work. Find out why.
4. Now it runs, but the numbers are wrong. Right would be: `total 24010`, `skipped [2718]`, `largest branch harbour`, and `average 6.004`. Put a stop into each function with `b FUNCTION`, and compare what you see with what you expect.
5. Repair the program. There are four mistakes in all.
6. `python3 check.py ~/python/lab19/delivery.py`. Expected: `5 of 5 correct`.

<details>
<summary>Hint</summary>

Do not use 4,000 lines for looking. Make a file with three lines whose result you can calculate in your head. `head -n 3 orders.txt > small.txt` gives you one. The two calls of the program with `small.txt` and with an empty line in it show nearly everything.

</details>

<details>
<summary>Solution</summary>

1. `p line` after the crash shows `'harbour;seven\n'`. In `load`, only `IndexError` is caught, but `int("seven")` raises a `ValueError`. Write `except (IndexError, ValueError):`.
2. The number of the skipped line is one too small, 2717 instead of 2718: `enumerate(lines)` begins at 0. Write `enumerate(lines, start=1)`.
3. `total` is too small by the first order: in `total`, the loop runs over `orders[1:]`. Perhaps the file once had a headline.
4. `largest_branch` gives the wrong one: `max(sums)` compares the **names** of the dictionary. With `key=sums.get`, it compares the values.

The average is right as soon as `total` is right. It was only a consequence. Did you search there first?

</details>

## Exercises

**Recall**

1. What are the five steps?
2. What is the difference between `n` and `s` in pdb?
3. Why is the place of the crash often not the place of the mistake?

**Apply**

4. A loop runs over 40,000 invoices. You want to stop only where `amount` is negative. Name two ways.
5. A program crashes only after two hours. How do you start it, so that you can look around after the crash?
6. Between version 2.0 and today, there are 500 changes. About how many tests does `git bisect` need?

**Troubleshoot**

7. You have changed a line in `reports.py`, and nothing changes. What do you check?
8. A service hangs. `top` shows 0 percent CPU. How do you find the place without stopping it?
9. A test is red only if you run all of them. Which kind of mistake is it, and how do you find the partner?

**Design**

10. A customer reports: "Sometimes the total is wrong." What do you ask?
11. Your colleague has found that the mistake disappears with a `time.sleep(1)`, and wants to publish this. What do you say?
12. What do you build into a new service today, so that you can debug it at 3 a.m. in a year?

<details>
<summary>Solutions</summary>

1. Repeat it, make it small, look, one guess and one test, repair the cause and write a test.
2. `n` runs a call completely, `s` goes into the function.
3. There, the wrong value was only noticed. It was created earlier.
4. In pdb, `b 9, amount < 0`. Or in the program, `if amount < 0: breakpoint()`.
5. `python3 -m pdb -c continue PROGRAM`.
6. About 9, since 2 to the power of 9 is 512.
7. Whether this file is running at all: `print(__file__)`, or `python3 -c "import reports; print(reports.__file__)"`. Perhaps an installed copy is used, or an old process is still running.
8. 0 percent means that it is waiting. `py-spy dump --pid PID`, or `kill -USR1 PID`, if `faulthandler` was prepared.
9. Shared state. Another test leaves something behind. Halve the list of the other tests: run the first half together with the red one, and so on, until one partner is left.
10. One concrete case: which total, what was expected, when, which user, which version? Then others: what do the wrong ones have in common, and how are they different from the right ones?
11. Two things run at the same time, and one sometimes overtakes the other. The pause makes it rarer, not impossible. On a slow day, it comes back. The order must be made certain, for example by waiting for a signal instead of for time.
12. Logs with the number of the request, `faulthandler` with a signal, the version in the output, clear errors at the borders, and a way to repeat a single failed job with the same data.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory never comes to an end. Do not read the code first. Use the tools.

```python title="broken.py" norun
def next_page(token):
    """A service with three pages. It gives the entries and the token of the next page."""
    pages = {None: (["beans", "web1"], "p2"), "p2": (["web2"], "p3"), "p3": (["db1"], "")}
    return pages[token or None]


def all_servers():
    names = []
    token = None
    while True:
        entries, token = next_page(token)
        for entry in entries:
            if entry not in names:
                names.append(entry)
        if token is None:
            break
    return names


def halve_until_small(value):
    steps = 0
    while value != 1:
        value = value / 2
        steps += 1
    return steps


print(all_servers())
print(halve_until_small(8))
print(halve_until_small(10))
```

**What Lena reports:** "It needs 100 percent CPU and says nothing. After I had repaired something, it said something, and now it is hanging again."

The right output, if a value below or equal to 1 counts as small:

```text title="Example run"
['beans', 'web1', 'web2', 'db1']
3
4
```

<details>
<summary>Solution</summary>

1. Ctrl+C shows that it is in `all_servers`. Start it with `python3 -m pdb broken.py`, `b next_page`, then `c` and `p token` several times: `None`, `'p2'`, `'p3'`, `''`, `'p2'`, ... After the last page comes an empty text, not `None`, and it begins again from the start. Write `if not token:`.
2. Now `halve_until_small(10)` hangs. A stop with `display value` shows 5.0, 2.5, 1.25, 0.625. The value jumps over 1. Write `while value > 1:`. Never compare with `!=` if a step can jump over the end.

A real service with pages should also have a limit: "after 1,000 pages, stop with an error."

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the first step when debugging?
- Change something
+ Make the mistake repeatable
- Read the whole program
! Otherwise, you never know whether it is repaired.

? What does `print(f"{name=}")` show for `name = "cups "`?
- `cups`
- `name`
+ `name='cups '`
! The quotation marks make the space visible.

? Type the function call that stops a program and opens the debugger.
= breakpoint()
! Do not forget to remove it.

? Which pdb command goes into a called function?
- `n`
+ `s`
- `c`
! `s` like "step into".

? Where do you begin to read a traceback?
+ At the bottom
- At the top
- In the middle
! There stand the kind and the message. Then go up to your own code.

? 1,000 lines, one of them is bad. How many looks do you need when halving?
- 500
- 100
+ About 10
! Each look halves the rest.

? Type the git command, two words, that finds the first bad change by halving.
= git bisect
! `git bisect run` does it with a test.

? A program hangs with 100 percent CPU. What is probable?
- It is waiting for the network
+ It runs in an endless loop
- It is out of memory
! Waiting costs no CPU.

? You are in pdb after a crash and want to see the variables of the caller. Which command?
+ `u`
- `d`
- `b`
! `u` like "up".

? The mistake disappears when you add a `print`. What do you suspect?
- `print` repairs the memory
- The mistake was imagined
+ Two things run at the same time, and the time matters
! The additional time changes the order.
```

## Common mistakes

- **Changing three things at once.** Then you do not know which one helped.
- **Stopping at the first explanation.** Test it: can you switch the mistake on and off at will?
- **Blaming Python, the library or the network.** It happens, but in 99 of 100 cases, it was you or me.
- **Debugging when tired.** After two hours without progress, a walk is the best tool.

## In production

- You cannot stop a service with 1,000 users in the debugger. There, **logs, metrics and traces** are your eyes, and `py-spy` is a look through the window.
- **Copy the data, not the problem:** save the message that failed, and repeat the case on your own machine. Remove personal data from it first.
- **First stop the bleeding, then search.** Go back to the last version, and look for the cause in peace. But first save logs and a dump, because they disappear with the restart.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `delve` is the debugger. A program that receives `SIGQUIT` prints the stacks of all its goroutines, without preparation, **and then ends** |
| Rust | The compiler finds many of these mistakes before the start. `dbg!(x)` is like `{x=}`. For more, there are `gdb` and `lldb` |
| Java | `jstack PID` shows all threads, and an IDE can connect to a running service |

## Oral questions

1. *How do you go about a bug that you do not understand?* Strong answer: the five steps, data before theory, one change at a time. ([A detective does not guess](#a-detective-does-not-guess))
2. *A Python service hangs in production. What do you do?* Strong answer: CPU or waiting, `py-spy dump`, `faulthandler`, save evidence, then restart. ([The program hangs](#the-program-hangs))
3. *How do you find the change that broke something?* Strong answer: `git bisect` with a test, number of steps. ([Halve it](#halve-it))
4. *What is a minimal example good for?* Strong answer: you learn what matters, others can help, it becomes a test. ([The smallest example](#the-smallest-example))
5. *What do you do after the repair?* Strong answer: test, siblings, why not noticed, clean up. ([What remains?](#what-remains-in-the-program))

## Cheat sheet

| Task | How |
| --- | --- |
| Look at a value | `print(f"{x=}")` |
| Stop here | `breakpoint()` |
| Start in the debugger | `python3 -m pdb PROGRAM ARGS` |
| Stop at a crash | `python3 -m pdb -c continue PROGRAM` |
| Move | `n` next, `s` into, `r` out, `c` go on, `u` and `d` in the stack |
| Look | `p`, `pp`, `ll`, `a`, `w` |
| Stop on a condition | `b 11, count == 0` |
| In a test | `pytest -x --pdb` |
| Where does it hang? | `py-spy dump --pid PID`, `faulthandler` |
| Additional checks | `python3 -X dev PROGRAM` |
| Which change was it? | `git bisect start`, `bad`, `good`, `run`, `reset` |

## Primary sources

- [`pdb`](https://docs.python.org/3/library/pdb.html)
- [`faulthandler`](https://docs.python.org/3/library/faulthandler.html)
- [Development mode](https://docs.python.org/3/library/devmode.html)
- [git bisect](https://git-scm.com/docs/git-bisect)

```next
You do not guess any more. You bring "still right" and "already wrong" closer together, until the mistake has no place left to hide.
Half of the mistakes of this stage could have been seen without starting the program: a forgotten `breakpoint()`, an unused name, `except:` without a kind. Is there somebody who reads every line, never gets tired, and needs a tenth of a second?
/programming/python/20-style-and-checks/ | Style and checks
```
