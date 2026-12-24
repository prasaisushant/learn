---
title: Functions
description: Give a name to a piece of work, parameters and return values, scope, default values and their trap, type hints, and splitting a program into parts.
sidebar:
  label: Functions
  order: 8
---

*Tested with Python 3.14.6. Time: about 100 minutes with the lab.*

```story
In your report program, the line that cleans a branch name stands five times. Yesterday, the airport began to write its name with a `-`. You changed the line in four places.
Tonight, the report has two airports.
"Which one is real?" asks Mira.
```

```guess
? What does a function give back if it has no `return`?
- Nothing, so using the result is an error
- `0`
+ `None`
! Every call gives a value. Without a `return`, it is `None`. Now you also know where the surprising `None` of the earlier pages came from.
```

## The basics first

### Give the work a name

You have used functions since your first line: `print`, `len`, `int`. Now you make your own. A function is a small recipe with a name. You write it down **once**, and then you order it as often as you like:

```python title="clean.py"
def clean(name):
    name = name.strip().lower()
    return name.replace("-", "")

print(clean("  Harbour "))
print(clean("AIR-PORT"))
```

```text
harbour
airport
```

Piece by piece:

| Part | Meaning |
| --- | --- |
| `def` | "Define": here comes a new function |
| `clean` | Its name. Choose a verb, because a function **does** something |
| `(name)` | What it needs. This is a **parameter**: an empty place that is filled at each call |
| `:` and four spaces | The block that belongs to it |
| `return` | "This is the result, and I am finished" |

`clean("AIR-PORT")` is a **call**. The value in the brackets is the **argument**. It gets tied to the name `name`, the block runs, and the result takes the place of the call.

And the airport? If its rule changes, you change **one** line.

### Defining is not running

```python title="order.py"
print("1")

def greet():
    print("3: hello")

print("2")
greet()
```

```text
1
2
3: hello
```

At `def`, Python only remembers the recipe. The block runs when somebody writes the name **with brackets**. `greet` without brackets is the recipe itself, and `greet()` cooks it.

```scene
title What happens at total = add(910, 1240)
c person 0,0.6 "Your program" "waits"
f gear 100,0.6 "add(a, b)" "return a + b"
step Your program reaches the call and stops there. The two values go to the function. | c>f "910, 1240" blue | hi c
step In the function, `a` is tied to 910 and `b` to 1240. The block runs. | | hi f
step `return` sends one value back. The names `a` and `b` disappear. | f>c "2150" green | hi f
step Your program continues exactly where it had stopped. The call has become the value 2150. | | hi c
```

### `return` and `print` are not the same

This is the most common confusion at the beginning. `print` shows something to a **person**. `return` gives something to the **program**:

```python title="versus.py"
def add_print(a, b):
    print(a + b)

def add_return(a, b):
    return a + b

x = add_print(2, 3)
y = add_return(2, 3)
print("x is", x, "and y is", y)
```

```text
5
x is None and y is 5
```

The first function shows 5 on the screen, and then the value is gone. With the second one, you can go on calculating. Think of a waiter: one shouts the bill through the room, the other one brings it to you. **Let functions return, and print only at the very end of the program.** Then you can use the same function for a report, a test and a web page.

:::tip[First visit?]
Learn `def`, parameters, `return`, and default values with their trap. The parts about `*args`, closures and `lambda` are for reading other people's code. Come back to them after some days.
:::

## Why this matters

A backup script had grown to 900 lines without a single function. It contained the rule "how old may a backup be?" in three places: 24 hours, 24 hours, and 48 hours. Nobody knew whether the 48 was a mistake or had a reason, and nobody dared to change it. When the backup failed on a Friday, the third place said that everything was fine until Sunday.

A function is not mainly a way to type less. It is a way to have each rule **in one place, with a name, where you can test it**. This is the first and most important tool for programs that are larger than one screen.

## Objectives

After this page you can:

- write functions with parameters, default values and return values
- call them by position and by name, and force the clear form
- explain where a name is visible, and why `UnboundLocalError` happens
- explain and avoid the trap of a mutable default value
- split a program into input, work and output, with a `main` function
- add type hints and a docstring

## Prerequisites

- [Lists and tuples](/programming/python/06-lists-and-tuples/): two names for one list
- [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/)

## Mental model

```mermaid
flowchart LR
  I["Input: arguments"] --> F["Function: a closed kitchen"]
  F --> O["Output: return value"]
  F -.->|"side effects: print, files, network"| W["The world"]
```

A good function is a kitchen with two windows. Ingredients come in through one, and the dish goes out through the other. Whoever orders does not need to know what happens inside. Everything that goes another way, such as a changed list, a written file or a printed line, is a **side effect**. You need side effects, but keep them few, and in places where people expect them.

## In depth

### Arguments by position and by name

```python title="args.py"
def report(branch, amount, currency="EUR", decimals=2):
    return f"{branch}: {amount:.{decimals}f} {currency}"

print(report("harbour", 1240))
print(report("harbour", 1240, "USD"))
print(report("harbour", 1240, decimals=0))
print(report(amount=655, branch="market"))
```

```text
harbour: 1240.00 EUR
harbour: 1240.00 USD
harbour: 1240 EUR
market: 655.00 EUR
```

1. `currency="EUR"` in the `def` line is a **default value**. The caller may leave it out. Parameters with a default come after those without.
2. The third argument by position goes to the third parameter.
3. `decimals=0` names the parameter. So you can skip `currency`. After the first argument with a name, all others need one, too. Otherwise: `SyntaxError: positional argument follows keyword argument`.
4. With names, the order does not matter.

(In an f-string, a format can contain braces, too: `{decimals}` puts the 2 or the 0 there.)

If something does not fit, the message is very precise:

```python title="wrongargs.py"
def report(branch, amount):
    return f"{branch}: {amount}"

print(report("harbour"))
```

```text
Traceback (most recent call last):
  File "/home/mira/python/wrongargs.py", line 4, in <module>
    print(report("harbour"))
          ~~~~~~^^^^^^^^^^^
TypeError: report() missing 1 required positional argument: 'amount'
```

### Force names for switches

What does this do? `delete("backup", True, False)`. Nobody can know without looking it up. With a single `*` in the list of parameters, everything after it **must** be named:

```python title="star.py"
def delete(name, *, dry_run=True, force=False):
    action = "would delete" if dry_run else "deleting"
    return f"{action} {name}, force={force}"

print(delete("backup"))
print(delete("backup", dry_run=False))
print(delete("backup", False))
```

```text
would delete backup, force=False
deleting backup, force=False
Traceback (most recent call last):
  File "/home/mira/python/star.py", line 7, in <module>
    print(delete("backup", False))
          ~~~~~~^^^^^^^^^^^^^^^^^
TypeError: delete() takes 1 positional argument but 2 were given
```

And look at the default: `dry_run=True`. The dangerous function does nothing until somebody asks for it clearly. Make this your habit for everything that deletes.

(You may also see a `/` in the help of functions, such as `len(obj, /)`. It is the opposite: what stands before it can **not** be named.)

### The trap of the default value

Here is one of the most famous surprises in Python:

```python title="trap.py"
def add_order(order, orders=[]):
    orders.append(order)
    return orders

print(add_order("tea"))
print(add_order("coffee"))
```

```text
['tea']
['tea', 'coffee']
```

Why is the tea in the second list? **The default value is created once, when Python reads the `def` line**, and not at each call. There is one single list, and all calls without an own list share it. You know the rest: it can change, and there are several names for it.

```scene
title One default list for all calls
d gear 50,0 "def add_order" "runs once"
l list 50,1.3 "the default list" "exists once"
a run 0,1.3 "1st call" "tea"
b run 100,1.3 "2nd call" "coffee"
step Python reads the `def` line and makes **one** empty list. | d>l "[ ]" blue | hi d,l
step The first call has no list of its own and uses this one. | a>l "tea" green | hi l
step The second call uses **the same** one. The tea is still there. | b>l "coffee" red | hi l
```

The cure is always the same: take `None` as the default, and make the list inside. The block runs at each call, so there is a new list each time:

```python title="cure.py"
def add_order(order, orders=None):
    if orders is None:
        orders = []
    orders.append(order)
    return orders

print(add_order("tea"))
print(add_order("coffee"))
```

```text
['tea']
['coffee']
```

Rule: **never use `[]`, `{}` or `set()` as a default value.** Numbers, texts, `None` and tuples are safe, because they cannot change. The same trap exists with the time: `def log(when=datetime.now())` shows the time of the program start forever.

### Give back more than one value, or leave early

```python title="stats.py"
def stats(numbers):
    """Return the smallest, the largest and the average number."""
    if not numbers:
        return None
    return min(numbers), max(numbers), sum(numbers) / len(numbers)

low, high, average = stats([910, 1240, 655])
print(low, high, average)
print(stats([]))
```

```text
655 1240 935.0
None
```

1. `return a, b, c` gives a tuple, and the caller unpacks it.
2. `return` ends the function at once, wherever it stands. So you check the problems at the top and leave. This is the flat style from the page about decisions, and in functions it is even nicer than with `continue`.
3. The text in three quotes, directly under `def`, is the **docstring**. `help(stats)` shows it. Its first line says what the function does, as an order: "Return ...".

:::caution[Sometimes a value, sometimes None]
`stats([])` gives `None`, and `low, high, average = stats([])` then crashes with `cannot unpack non-iterable NoneType object`. If "nothing" is possible, the caller must check for it. The better way, an error with a clear name, comes on the page about errors in stage 2.
:::

### Where a name is visible: scope

Names that you create in a function live only there. Each call gets its own fresh set, and it is thrown away at the end:

```python title="scope.py"
rate = 0.13

def tax(price):
    result = price * rate
    return result

print(tax(100))
print(result)
```

```text
13.0
Traceback (most recent call last):
  File "/home/mira/python/scope.py", line 8, in <module>
    print(result)
          ^^^^^^
NameError: name 'result' is not defined
```

The function can **read** `rate` from outside. But nobody outside can see `result`. That is a feature. Otherwise, a function of a colleague with a variable `i` could destroy yours.

Python looks for a name in this order, and takes the first hit. People call it **LEGB**:

```boxes
title Python looks from the inside to the outside
row 1. Local
seg names in this function | result, price | blue
row 2. Enclosing
seg names in a function around it | rare, see closures | purple
row 3. Global
seg names of the whole file | rate, tax | green
row 4. Built-in
seg names that Python brings | print, len, sum | gray
```

Now the strange error:

```python title="unbound.py"
count = 0

def visit():
    count = count + 1

visit()
```

```text
Traceback (most recent call last):
  File "/home/mira/python/unbound.py", line 6, in <module>
    visit()
    ~~~~~^^
  File "/home/mira/python/unbound.py", line 4, in visit
    count = count + 1
            ^^^^^
UnboundLocalError: cannot access local variable 'count' where it is not associated with a value
```

But `count` is there, in line 1! Python decides **before** the function runs: if a name is assigned anywhere in a function, it is local in the **whole** function. So `count + 1` wants to read a local `count` that has no value yet.

You can allow it with `global count` as the first line of the function. **Avoid it.** A function that changes names outside is hard to test and hard to understand, since its result depends on what happened before. Give the value in, and take the new one out:

```python title="pure.py"
def visit(count):
    return count + 1

count = 0
count = visit(count)
count = visit(count)
print(count)
```

```text
2
```

A function whose result depends only on its arguments, without side effects, is called **pure**. The same input gives the same output, today and next year. You can test it in one line.

### Any number of arguments: `*args` and `**kwargs`

```python title="many.py"
def total(*amounts):
    print(amounts)
    return sum(amounts)

print(total(910, 1240, 655))

def tag(server, **labels):
    print(server, labels)

tag("beans", role="cash", city="Bergen")

numbers = [1, 2, 3]
settings = {"role": "web", "city": "Oslo"}
print(total(*numbers))
tag("web1", **settings)
```

```text
(910, 1240, 655)
2805
beans {'role': 'cash', 'city': 'Bergen'}
(1, 2, 3)
6
web1 {'role': 'web', 'city': 'Oslo'}
```

- In a `def`, `*amounts` collects all further values into a **tuple**, and `**labels` collects all further named values into a **dictionary**.
- In a **call**, the stars do the opposite. They open a list or a dictionary and hand over its content one by one.

People usually call them `*args` and `**kwargs` (keyword arguments). You will see `def wrapper(*args, **kwargs)` in many programs. It means: "I accept everything and pass it on."

### Functions are values, too

A function is an object like any other. You can tie a second name to it, put it into a dictionary, or hand it to another function:

```python title="values.py"
def start(name):
    return f"starting {name}"

def stop(name):
    return f"stopping {name}"

actions = {"start": start, "stop": stop}

for line in ["start web", "stop db", "paint wall"]:
    word, name = line.split()
    action = actions.get(word)
    if action is None:
        print("unknown:", word)
    else:
        print(action(name))
```

```text
starting web
stopping db
unknown: paint
```

The dictionary replaces a long chain of `if` and `elif`. A new command is one more line. And now `sorted(files, key=len)` has no secret any more. You hand over the function `len`, and `sorted` calls it for each entry.

A `lambda` is a small function without a name, for one single expression. These two are the same:

```python title="lam.py"
def double(x):
    return x * 2

twice = lambda x: x * 2
print(double(4), twice(4))
```

```text
8 8
```

Use it only directly in a call, such as `key=lambda pair: pair[1]`. As soon as you want to give it a name, use `def`. In a traceback, a `lambda` is only called `<lambda>`.

### Functions in functions: closures

**In plain words.** Lena's grandmother gives her a recipe with a note in the envelope: "13 percent." Whenever Lena cooks it, she uses the note, although her grandmother is not there any more. A function can carry such an envelope:

```python title="closure.py"
def make_tax(rate):
    def tax(price):
        return price * rate
    return tax

food = make_tax(0.05)
wine = make_tax(0.20)
print(food(100), wine(100))
```

```text
5.0 20.0
```

`make_tax` makes a new function and gives it back. The call of `make_tax` is long over, but the inner function still knows its `rate`. Such a function with its envelope is a **closure**. On this rests a very useful tool, the **decorator**, which gets its own page in stage 2.

The trap: the envelope contains the **name**, not the value at that time. For the example, you need two forms of `lambda`. `lambda: n` takes nothing and gives back `n`. `lambda n=n: n` has a parameter `n` with a default value: the left `n` is the parameter, the right one is the value of the loop at this moment.

```python title="late.py"
later = [lambda: n for n in range(3)]
print([f() for f in later])

fixed = [lambda n=n: n for n in range(3)]
print([f() for f in fixed])
```

```text
[2, 2, 2]
[0, 1, 2]
```

All three look at `n` when they are **called**, and then the loop is finished and `n` is 2. In the second version, a default value stores the number at once. (Here, the thing about default values helps us.)

### A function that calls itself

A directory contains files and further directories, which contain files and further directories. How do you add up the sizes? With a function that hands the smaller problem to **itself**. This is called **recursion**:

```python title="size.py"
tree = {"logs": {"app.log": 40, "old": {"app.log.1": 25, "app.log.2": 10}}, "notes.txt": 3}

def size(directory):
    total = 0
    for content in directory.values():
        if isinstance(content, dict):
            total += size(content)
        else:
            total += content
    return total

print(size(tree))
```

```text
78
```

(`isinstance(x, dict)` asks: is `x` a dictionary?) How can one function run three times at once? Each call has its own `total`, and waits until the inner one has answered:

| Call | What it sees | Waits for | Gives back |
| --- | --- | --- | --- |
| `size(tree)` | `logs`, and `notes.txt` with 3 | `size(logs)` | 75 + 3 = **78** |
| `size(logs)` | `app.log` with 40, and `old` | `size(old)` | 40 + 35 = **75** |
| `size(old)` | two files, 25 and 10 | nobody | **35** |

Read the first two columns from top to bottom: this is the way down. Then read the last column from bottom to top: this is how the answers travel back up. If you would like to see more of this, there is [a whole page about it](/programming/dsa/04-recursion/) in the course on algorithms.

Every recursion needs a case that does **not** call again. Here it is the file. Without it, Python stops after about 1000 levels with `RecursionError: maximum recursion depth exceeded`. Use recursion for things that are trees. For everything else, a loop is simpler.

### Type hints

You may write down which types you expect:

```python title="hints.py"
def tax(price: float, rate: float = 0.13) -> float:
    """Return the tax for a price."""
    return price * rate

def names(rows: list[tuple[str, int]]) -> list[str]:
    return [name for name, _ in rows]

def find(name: str, servers: dict[str, int]) -> int | None:
    return servers.get(name)

print(tax(100), names([("harbour", 1240)]), find("x", {}))
print(tax("ab", 2))
```

```text
13.0 ['harbour'] None
abab
```

- `price: float` is the expected type, and `-> float` the type of the result.
- `list[str]` is a list of texts. `int | None` means: a whole number or nothing.
- `tuple[str, int]` is a tuple with exactly two parts, a text and then a number.
- `dict[str, int]` is a dictionary: the keys are texts, the values are numbers.
- Read nested hints from the outside to the inside: `list[tuple[str, int]]` is a list, in it are tuples, in them a text and a number.
- `-> None` means that the function gives nothing back.

Now look at the last line of the output. We handed over a text, and Python **did not complain**. It ignores the hints while running. They are for people, for your editor, and for checking tools such as mypy, which find the mistake before the start. Write them from today on. They force you to think about what goes in and what comes out.

### Build a program from parts

Now everything comes together. This is the form that nearly every script should have:

```python title="evening.py"
#!/usr/bin/env python3
"""Evening report of the Blue Cup."""
import sys


def parse(line: str) -> tuple[str, int] | None:
    """Return branch and amount, or None for a bad line."""
    branch, _, amount = line.partition(";")
    if not amount.strip().isdecimal():
        return None
    return branch.strip().lower(), int(amount)


def add_up(lines: list[str]) -> tuple[dict[str, int], list[str]]:
    """Return the total per branch, and the bad lines."""
    totals: dict[str, int] = {}
    bad = []
    for line in lines:
        row = parse(line)
        if row is None:
            bad.append(line)
            continue
        branch, amount = row
        totals[branch] = totals.get(branch, 0) + amount
    return totals, bad


def show(totals: dict[str, int]) -> str:
    """Return the report as text."""
    rows = [f"{branch:<10}{amount:>8,}" for branch, amount in sorted(totals.items())]
    rows.append(f"{'total':<10}{sum(totals.values()):>8,}")
    return "\n".join(rows)


def main() -> int:
    totals, bad = add_up(sys.stdin.read().splitlines())
    print(show(totals))
    for line in bad:
        print(f"bad line: {line!r}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
```

```bash
printf 'harbour;1240\nSTATION ; 910\nmarket;ten\nharbour;60\n' | python3 evening.py
echo "exit code: $?"
```

```text
harbour      1,300
station        910
total        2,210
bad line: 'market;ten'
exit code: 1
```

What is new, and why:

1. **`parse`, `add_up` and `show` are pure.** They get values and give values. No `input`, no `print`. You can try each one alone.
2. **`main` does the talking with the world.** `sys.stdin.read()` reads everything that comes through the pipe. The bad lines go to the standard error (`file=sys.stderr`), so they do not mix with the report.
3. **`totals: dict[str, int] = {}`.** A variable can have a hint, too. Python ignores it. It tells the reader and the checker what will be in this empty dictionary. In most cases, such as `bad = []`, you can leave it out: whoever reads the next lines sees it.
4. **`return 1 if bad else 0`** becomes the exit code through `sys.exit`. So a pipeline notices the bad line.
5. **`if __name__ == "__main__":`** Every file has a name in the variable `__name__`. If you **run** the file, it is `"__main__"`. If another program **imports** it, it is the name of the file, `"evening"`. So `main` starts only if you run it, and others can use `parse` without starting the whole report:

```bash
python3 -c 'from evening import parse; print(parse(" Market ; 655"))'
```

```text
('market', 655)
```

### How large should a function be?

There is no exact number, but there are good questions:

- Can I say what it does in **one** sentence without "and"? If not, cut it.
- Do I see it completely on one screen?
- Do I need a comment to separate two parts? Then the second part is probably a function, and the comment is its name.
- Do two functions share five parameters? Then these belong together, in a tuple, a dictionary, or a class, which you learn in stage 2.

But do not cut out of duty. Three lines that are used once, and that nobody needs to understand alone, can stay where they are.

```fact
A new function call is cheap, but not free.
Python needs about 30 to 50 billionths of a second for one. For a report, that is nothing. In a loop with a hundred million rounds, it is several seconds.
```

## Worked example

**Problem:** this works, but nobody wants to touch it. Split it:

```python title="before.py"
data = ["beans 91 100", "cafe2 40 100", "nas 990 1000"]
for d in data:
    p = d.split()
    x = int(p[1]) / int(p[2]) * 100
    if x >= 95:
        print("CRITICAL " + p[0] + " " + str(round(x)) + "%")
    elif x >= 80:
        print("WARNING " + p[0] + " " + str(round(x)) + "%")
```

```text
WARNING beans 91%
CRITICAL nas 99%
```

1. **Before I change anything: keep the output.** It is my test. The new version must print exactly the same.
2. **Which jobs are in there?** Take the line apart. Calculate the percentage. Judge. Print. That is four, in one loop.
3. **The judgement is the rule** that will change most often. So it becomes a function with a name, and the limits become parameters:

   ```python title="after.py"
   def parse(line: str) -> tuple[str, int, int]:
       name, used, size = line.split()
       return name, int(used), int(size)


   def judge(percent: float, warn: float = 80, crit: float = 95) -> str:
       if percent >= crit:
           return "CRITICAL"
       if percent >= warn:
           return "WARNING"
       return "OK"


   def main() -> None:
       for line in ["beans 91 100", "cafe2 40 100", "nas 990 1000"]:
           name, used, size = parse(line)
           percent = used / size * 100
           state = judge(percent)
           if state != "OK":
               print(f"{state} {name} {percent:.0f}%")


   main()
   ```

   ```text
   WARNING beans 91%
   CRITICAL nas 99%
   ```

4. **Same output.** Good.
5. **Now I can test the rule at its borders**, where the mistakes live, without any disk:

   ```python title="borders.py"
   def judge(percent, warn=80, crit=95):
       if percent >= crit:
           return "CRITICAL"
       if percent >= warn:
           return "WARNING"
       return "OK"

   for percent, expected in [(79.9, "OK"), (80, "WARNING"), (94.9, "WARNING"), (95, "CRITICAL")]:
       assert judge(percent) == expected, percent
   print("all fine")
   ```

   ```text
   all fine
   ```

   `assert` does nothing if the condition is true, and stops the program with an `AssertionError` if not. This is your first automatic test. Stage 3 has a page about it.

The program has become longer. But each part can be understood, tested and changed alone. Changing code without changing what it does is called **refactoring**.

## Demo lab

Files are in
[`labs/programming/python/08-functions`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/08-functions).

You write a module of useful functions, `tools.py`. The check imports it and calls each function. So write only functions, and put your own tries below `if __name__ == "__main__":`.

1. `human(size)`: turns bytes into a text. `human(512)` is `"512 B"`, `human(2048)` is `"2.0 KiB"`, and `human(5 * 1024 * 1024)` is `"5.0 MiB"`. Go up to `GiB`. Hint: a loop over the units that divides by 1024 as long as the number is 1024 or more.
2. `duration(seconds)`: `duration(59)` is `"59s"`, `duration(200)` is `"3m 20s"`, and `duration(7265)` is `"2h 1m 5s"`.
3. `parse_env(text)`: gives a dictionary for lines such as `PORT=8080`. Empty lines and lines that begin with `#` are skipped. A value may contain `=`.
4. `chunks(items, size)`: cuts a list into pieces. `chunks([1, 2, 3, 4, 5], 2)` is `[[1, 2], [3, 4], [5]]`. You need this for APIs that accept only 100 entries at once.
5. `merge(old, new=None)`: gives a **new** dictionary from both, where `new` wins. It must not change `old`, and it must also work without `new`.
6. `python3 check.py ~/python/tools.py`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

```python title="tools.py"
def human(size: float) -> str:
    """Return a size in bytes as text, such as 2.0 KiB."""
    if size < 1024:
        return f"{size} B"
    for unit in ["KiB", "MiB", "GiB"]:
        size = size / 1024
        if size < 1024:
            break
    return f"{size:.1f} {unit}"


def duration(seconds: int) -> str:
    """Return seconds as text, such as 3m 20s."""
    hours, rest = seconds // 3600, seconds % 3600
    minutes, rest = rest // 60, rest % 60
    if hours:
        return f"{hours}h {minutes}m {rest}s"
    if minutes:
        return f"{minutes}m {rest}s"
    return f"{rest}s"


def parse_env(text: str) -> dict[str, str]:
    """Return the settings of a text with lines such as PORT=8080."""
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, value = line.partition("=")
        result[name] = value
    return result


def chunks(items: list, size: int) -> list[list]:
    """Return the list cut into pieces of at most size entries."""
    return [items[i:i + size] for i in range(0, len(items), size)]


def merge(old: dict, new: dict | None = None) -> dict:
    """Return a new dictionary. Values of new win."""
    return old | (new or {})


if __name__ == "__main__":
    print(human(2048), duration(7265), chunks([1, 2, 3, 4, 5], 2))
```

```text
2.0 KiB 2h 1m 5s [[1, 2], [3, 4], [5]]
```

After the loop, `unit` still has its last value. In Python, a `for` block is no scope of its own.

</details>

## Exercises

**Recall**

1. What is the difference between a parameter and an argument?
2. When is a default value created?
3. What does `if __name__ == "__main__":` do?

**Apply**

4. Write `is_valid_port(text)`. It gives `True` for a text that is a whole number from 1 to 65535.
5. Write `average(numbers)`, which gives `None` for an empty list. Add type hints and a docstring.
6. Write `retry(action, times)`. It calls the function `action` up to `times` times, until the result is `True`, and gives `True` or `False` back.

**Troubleshoot**

7. `result = sorted_names(names)` gives `None`, although the function prints the right list. What is missing?
8. A function `def log(text, when=datetime.now())` writes the same time for hours. Why?
9. `UnboundLocalError` for `total`, although `total = 0` stands at the top of the file. Explain it, and repair it without `global`.

**Design**

10. A function has the parameters `(host, port, user, password, timeout, retries, verbose, dry_run)`. What do you improve?
11. A colleague writes one function `do_report()` that reads files, calculates, prints and sends an email. Which functions do you suggest?
12. When is `None` as a result for "it did not work" a bad idea?

<details>
<summary>Solutions</summary>

1. The parameter is the name in the `def` line. The argument is the value in the call.
2. Once, when Python runs the `def` line.
3. It is true only if the file is run directly. If it is imported, the block is skipped.
4. ```python
   def is_valid_port(text: str) -> bool:
       return text.isdecimal() and 1 <= int(text) <= 65535

   print(is_valid_port("443"), is_valid_port("0"), is_valid_port("http"), is_valid_port("70000"))
   ```

   ```text
   True False False False
   ```

   The short-circuit protects `int` from a text that is not a number. `isdecimal` fits here, while `isdigit` would let a `²` through, and `int` would fail.

5. ```python
   def average(numbers: list[float]) -> float | None:
       """Return the average, or None for an empty list."""
       if not numbers:
           return None
       return sum(numbers) / len(numbers)

   print(average([1, 2, 6]), average([]))
   ```

   ```text
   3.0 None
   ```

6. ```python
   def retry(action, times: int) -> bool:
       for _ in range(times):
           if action():
               return True
       return False

   answers = [False, False, True]
   print(retry(lambda: answers.pop(0), 5), answers)
   ```

   ```text
   True []
   ```

   `action` without brackets is the function, and `action()` calls it.

7. The `return`. Printing is not giving back.
8. The default value is calculated once, at the start. Use `when=None`, and set the time inside.
9. The function assigns `total` somewhere, so the name is local everywhere in it. Give `total` in as an argument and return the new value.
10. Everything from `timeout` on should need a name (`*`) and have a default value. `host`, `port`, `user` and `password` belong together in one object. The password must never appear in a log. `dry_run` should be `True` by default if something is deleted.
11. `read_reports`, `add_up` (pure), `format_report` (pure), `send_mail`, and a `main` that connects them. Then the calculation can be tested without files and without email.
12. If the caller can forget to check it, and the program goes on with a wrong state. Or if you need to know **why** it did not work. For that, there are exceptions.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory keeps a list of open orders per table:

```python title="broken.py" norun
served = 0

def new_table(number, orders=[]):
    return {"number": number, "orders": orders}

def order(table, item, price):
    table["orders"].append((item, price))
    print(len(table["orders"]))

def bill(table):
    total = 0
    for item, price in table["orders"]:
        total += price
        return total

def serve(table):
    served = served + len(table["orders"])
    table["orders"].clear()

one = new_table(1)
two = new_table(2)
count = order(one, "coffee", 350)
order(one, "cake", 420)
order(two, "tea", 300)
print("table 1 has", count, "order after the first one")
print("bill 1:", bill(one))
print("bill 2:", bill(two))
serve(one)
print("served:", served)
```

**What Lena reports:** "Table 2 pays for the coffee of table 1. The bills are too low. And then it crashes."

The right output:

```text title="Example run"
table 1 has 1 order after the first one
bill 1: 770
bill 2: 300
served: 2
```

<details>
<summary>Solution</summary>

1. `orders=[]`: both tables share the default list. Use `orders=None`, and in the function `if orders is None: orders = []`. (Not `orders or []`: if somebody hands over a list that is still empty, `or` would replace it by another one, and the orders would never arrive.)
2. `order` prints the number instead of returning it. So numbers appear on the screen, and `count` is `None`. Use `return len(table["orders"])`.
3. The `return total` in `bill` is in the loop, so it leaves after the first round. Move it to the left, under the `for`.
4. `serve` assigns `served`, so the name is local: `UnboundLocalError`. Let the function return the number, and calculate outside: `served += serve(one)`.

```python title="fixed.py"
def new_table(number, orders=None):
    if orders is None:
        orders = []
    return {"number": number, "orders": orders}

def order(table, item, price):
    table["orders"].append((item, price))
    return len(table["orders"])

def bill(table):
    return sum([price for _, price in table["orders"]])

def serve(table):
    count = len(table["orders"])
    table["orders"].clear()
    return count

served = 0
one = new_table(1)
two = new_table(2)
count = order(one, "coffee", 350)
order(one, "cake", 420)
order(two, "tea", 300)
print("table 1 has", count, "order after the first one")
print("bill 1:", bill(one))
print("bill 2:", bill(two))
served += serve(one)
print("served:", served)
```

```text
table 1 has 1 order after the first one
bill 1: 770
bill 2: 300
served: 2
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A function has only a `print` and no `return`. What is `x` after `x = f()`?
- The printed text
+ `None`
- `0`
! `print` shows something to people. It gives nothing to the program.

? Type the word that begins the definition of a function.
= def
! Then come the name, the brackets and a colon.

? Which default value is dangerous?
- `limit=10`
- `name=None`
+ `items=[]`
! There is one list for all calls, and it can change.

? What is the difference between `job` and `job()`?
+ The first is the function itself, the second one calls it
- There is none
- The first one is a syntax error
! `sorted(a, key=len)` hands over `len` without calling it.

? `def f(a, *, force=False)`. Which call is right?
- `f(1, True)`
+ `f(1, force=True)`
- `f(force, 1)`
! After the `*`, arguments must be named.

? A function assigns `n = n + 1`, and `n` exists only outside. What happens?
- The outer `n` becomes larger
- Nothing
+ `UnboundLocalError`
! An assignment makes the name local in the whole function.

? What does Python do with a wrong type if there is a type hint?
- It stops with an error
- It converts the value
+ Nothing, it ignores hints while running
! Tools such as mypy check them before the start.

? Type the value of `__name__` in a file that you run directly, without quotes.
= __main__
! If it is imported, it is the name of the file.

? Where does a function that calls itself need special care?
- It needs a `global`
+ It needs a case that does not call again
- It must not return anything
! Otherwise, it ends with `RecursionError`.

? Which function is easiest to test?
+ One that gets values and returns a value
- One that prints its result
- One that changes a global variable
! The same input always gives the same output.
```

## Common mistakes

- **Calling before defining.** Python goes from top to bottom. The `def` must have been read when the call **runs**. That is why `main()` stands at the end.
- **Forgetting the brackets:** `if is_ready:` is always true, because a function object counts as true. Write `if is_ready():`.
- **Changing an argument in secret.** If the function changes the list that it got, say so in its name, or work on a copy.
- **Too clever `lambda`s.** If you must read it twice, write a `def`.

## In production

- **AWS Lambda** and other "functions as a service" are exactly this: `def handler(event, context):`. The platform calls your function with a dictionary. What stands **outside** the function runs only at a cold start (the first call, for which the platform must start a new Python) and stays between calls, so the shared list from the trap above can mix the data of two customers there.
- **Dry run first:** tools that change servers have a mode that only shows what they would do. It is one parameter.
- **Exit codes** from `main` decide whether a pipeline goes on, or whether a Kubernetes Job is repeated.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: functions](/programming/go/04-functions/) | Types are required and checked before the start. A function often gives two values: the result and an error. There are no default values, so the trap of this page does not exist |
| [Rust: functions](/programming/rust/04-functions/) | Types are required. The last expression is the result, without `return`. The signature also says whether a function borrows a value or takes it away for good |
| JavaScript | Functions as values are used even more than in Python. A default value is made at **each** call, so `items = []` is safe there |

## Oral questions

1. *Explain the trap of the mutable default argument.* Strong answer: created once at `def`, shared, and the pattern with `None`. ([The trap of the default value](#the-trap-of-the-default-value))
2. *How does Python find the value of a name?* Strong answer: local, enclosing, global, built-in, and that an assignment makes a name local. ([Where a name is visible](#where-a-name-is-visible-scope))
3. *What is a pure function, and why do you want many of them?* Strong answer: result only from its arguments, no side effects, easy to test and to combine. ([Where a name is visible](#where-a-name-is-visible-scope))
4. *What does `if __name__ == "__main__"` do?* Strong answer: run against import, so that functions can be used and tested without starting the program. ([Build a program from parts](#build-a-program-from-parts))
5. *You inherit a script with 900 lines and no functions. How do you begin?* Strong answer: save an example of input and output, move out one rule at a time, compare after each step. ([Worked example](#worked-example))

## Cheat sheet

| Task | How |
| --- | --- |
| Define | `def name(a, b=2, *, flag=False) -> int:` |
| Give back | `return x`, several: `return x, y` |
| Empty list as default | `def f(items=None):` and `if items is None: items = []` |
| Any number | `def f(*args, **kwargs):` |
| Open a list or dict in a call | `f(*items, **settings)` |
| Without a name | `lambda x: x[1]` |
| Description | `"""Return ..."""` as the first line |
| Start only if run | `if __name__ == "__main__": sys.exit(main())` |
| Read all input | `sys.stdin.read().splitlines()` |
| To standard error | `print(text, file=sys.stderr)` |
| Quick test | `assert f(2) == 4` |

## Primary sources

- [Defining functions](https://docs.python.org/3/tutorial/controlflow.html#defining-functions)
- [Execution model: naming and binding](https://docs.python.org/3/reference/executionmodel.html)
- [Why are default values shared between objects?](https://docs.python.org/3/faq/programming.html#why-are-default-values-shared-between-objects)
- [`typing`](https://docs.python.org/3/library/typing.html)

```next
You have finished the first stage. You can write a real program: read, clean, decide, count, sort, and report, in parts that you can test one by one.
But all data still comes from the keyboard or a pipe. On beans, there is a directory with 400 old reports. One of them is empty, one is broken, and one belongs to somebody else and says *Permission denied*. Files and errors are the first two topics of the next stage.
/programming/python/09-files-and-paths/ | Files and paths
```
