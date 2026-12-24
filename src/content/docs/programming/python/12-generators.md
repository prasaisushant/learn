---
title: Comprehensions and generators
description: Build lists, sets and dictionaries in one line, produce values one at a time with yield, and connect small steps to a pipeline that needs hardly any memory.
sidebar:
  label: Comprehensions and generators
  order: 12
---

*Tested with Python 3.14.6 on Linux. Time: about 80 minutes with the lab.*

```story
"Bring me all plates from the storage room," says the cook to a new helper. The helper carries 400 plates into the small kitchen. Nobody can move any more. The cook needed three.
The next helper asks: "One?" and brings one plate. When the cook asks again, there is the next one.
Your program is the first helper. Today, it becomes the second one.
```

```guess
? `sum([n for n in range(10_000_000)])` and `sum(n for n in range(10_000_000))` give the same result. What is different?
- The second one is a syntax error
+ The first one needs hundreds of megabytes of memory, the second one nearly nothing
- Nothing
! The square brackets build the whole list first. Without them, there is only one number at a time.
```

## The basics first

### From a loop to one line

You have often written this pattern: an empty list, a loop, and `append`:

```python title="loop.py"
sales = [910, 640, 1240]

good = []
for amount in sales:
    if amount > 800:
        good.append(amount * 2)
print(good)

print([amount * 2 for amount in sales if amount > 800])
```

```text
[1820, 2480]
[1820, 2480]
```

The last line is a **comprehension**. It does the same. Read it in this order:

```boxes
title [amount * 2 for amount in sales if amount > 800]
row You read it
seg 2. what goes in | amount * 2 | green
seg 1. from where | for amount in sales | blue
seg 3. which ones | if amount > 800 | orange
```

The brackets decide what you get:

```python title="kinds.py"
names = ["Mira", "Lena", "Tom", "Lena"]
print([len(n) for n in names])
print({len(n) for n in names})
print({n: len(n) for n in names})
```

```text
[4, 4, 3, 4]
{3, 4}
{'Mira': 4, 'Lena': 4, 'Tom': 3}
```

`[ ]` makes a list, `{ }` a set, and `{ : }` a dictionary.

### One at a time: `yield`

A normal function works, gives **one** result, and is over. A **generator** gives a value, **pauses**, and goes on later at exactly the same place. The word for it is `yield`:

```python title="helper.py"
def plates():
    print("  (walks to the storage room)")
    yield "plate 1"
    print("  (walks again)")
    yield "plate 2"
    print("  (nothing left)")

for plate in plates():
    print("the cook gets", plate)
```

```text
  (walks to the storage room)
the cook gets plate 1
  (walks again)
the cook gets plate 2
  (nothing left)
```

Look at the order of the lines. The helper does not walk twice and then hand over two plates. Each walk happens only when the cook asks for the next one.

```scene
title return ends the function, yield only pauses it
c person 0,0.6 "The loop" "wants the next one"
g run 100,0.6 "The generator" "sleeps at yield"
step The loop asks for a value. The generator wakes up and runs to the first `yield`. | c>g "next?" blue | hi g
step It hands over the value and falls asleep. All its variables are kept. | g>c "plate 1" green | hi c
step The loop does its work. Then it asks again, and the generator goes on **after** the `yield`. | c>g "next?" blue | hi g
step When the generator comes to its end, it says "nothing left", and the loop stops. | g>c "end" gray | hi c
```

### Why it is worth it

```python title="memory.py"
import sys

numbers = [n for n in range(1_000_000)]
stream = (n for n in range(1_000_000))
print(sys.getsizeof(numbers))
print(sys.getsizeof(stream))
print(sum(numbers) == sum(stream))
```

```text
8448728
200
True
```

These are bytes: 8 million for the list (and the numbers themselves come on top), and about 200 for the generator, no matter how many numbers it will produce. With round brackets instead of square ones, you write a small generator without `def`. It is called a **generator expression**.

:::tip[First visit?]
Learn comprehensions with one `for` and one `if`. Learn what `yield` does. Then look at the pipeline in the section [Connect them like pipes](#connect-them-like-pipes). The tools of `itertools` are for looking up.
:::

## Why this matters

A service offered an export of all orders. It collected them in a list and then wrote a file. With 10,000 orders, it was perfect. After three years, there were 6 million, and the container needed 5 GB of memory for some seconds. It was killed, started again, the customer clicked again, and it was killed again.

The repair was one changed function. It handed over each order as soon as the database delivered it. The memory went from 5 GB to 60 MB, and the first line reached the customer after 20 milliseconds, not after a minute.

## Objectives

After this page you can:

- write comprehensions, and say when a loop is better
- explain what `yield` does, and how a generator differs from a list
- process data of any size with constant memory
- connect generators to a pipeline
- avoid the trap that a generator is empty after one use
- use the most important tools of `itertools`

## Prerequisites

- [Lists and tuples](/programming/python/06-lists-and-tuples/), [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/)
- [Files and paths](/programming/python/09-files-and-paths/#files-that-are-larger-than-the-memory): reading line by line

## Mental model

```mermaid
flowchart LR
  subgraph L[List]
    l1["make all"] --> l2["store all"] --> l3["use them"]
  end
  subgraph G[Generator]
    g1["make one"] --> g2["use it"] --> g1
  end
```

A list is a lake: all water is there at once, and you can walk around it as often as you like. A generator is a river: it flows past you, and what has passed is gone.

## In depth

### Comprehensions with more parts

```python title="more.py"
servers = {"eu": ["beans", "db1"], "us": ["web1"]}
print([name for names in servers.values() for name in names])
print([f"{region}/{name}" for region, names in servers.items() for name in names])
print(["big" if n > 800 else "small" for n in [910, 640]])
```

```text
['beans', 'db1', 'web1']
['eu/beans', 'eu/db1', 'us/web1']
['big', 'small']
```

1. Two `for` in one comprehension are read from left to right, like loops inside each other: the outer one first.
2. An `if` **behind** the `for` decides *whether* a value gets in. An `if ... else` **before** the `for` decides *which* value gets in.

When is a loop better? If you must think twice while reading, if there are two conditions and a calculation, or if you do something other than building a value. This is bad style: `[print(n) for n in names]`. It builds a list of `None` that nobody wants. Use a `for`.

### What `for` really does: iterators

Behind every `for` stand two functions, `iter` and `next`:

```python title="protocol.py"
names = ["Mira", "Lena"]
it = iter(names)
print(next(it))
print(next(it))
print(next(it, "nothing left"))
print(next(it))
```

```text
Mira
Lena
nothing left
Traceback (most recent call last):
  File "/home/mira/python/protocol.py", line 6, in <module>
    print(next(it))
          ~~~~^^^^
StopIteration
```

- An **iterable** is anything that you can put behind `in`: a list, a text, a dictionary, an open file, a generator. `iter` asks it for an iterator.
- An **iterator** is the finger that moves through it. `next` gives the next value and moves on.
- At the end, `next` raises `StopIteration`. A `for` loop catches it for you and ends quietly. With a second argument, `next` gives this instead.

There is a trap here. If you call `next(it)` yourself **inside a generator** and it is at its end, the `StopIteration` must not get out. The loop outside would take it for a normal end, and data would be lost without a word. Python therefore makes a loud error of it: `RuntimeError: generator raised StopIteration`. In a generator, write `next(it, None)` and check, or catch the `StopIteration` and leave with `return`.

`iter` has a second form with two arguments. `iter(function, end)` calls the function again and again, until it gives `end`. So `for piece in iter(lambda: file.read(4096), b""):` does the same as `while piece := file.read(4096):`.

A list can give out as many fingers as you like. A generator **is** its own finger. There is only one, and it only moves forward.

### The trap: a generator is used up

```python title="empty.py"
amounts = (n for n in [910, 640, 1240])
print(max(amounts))
print(sum(amounts))
```

```text
1240
0
```

No error, only a wrong number. `max` has drunk the river. For `sum`, nothing is left, and the sum of nothing is 0.

If you need the data more than once, make a list (`amounts = list(...)`), or create the generator again each time. For the same reason, `len(amounts)` is a `TypeError`: nobody knows how many will come. To count, you must let them flow past: `sum(1 for _ in amounts)`.

### Functions that yield

```python title="chunks.py"
def chunks(items, size):
    """Yield lists of at most size entries."""
    chunk = []
    for item in items:
        chunk.append(item)
        if len(chunk) == size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk

for part in chunks(range(7), 3):
    print(part)
```

```text
[0, 1, 2]
[3, 4, 5]
[6]
```

Compare it with `chunks` in the lab about functions. That one needed `len(items)` and slices, so it needed a list. This one takes **anything** that you can go through: a file, a generator, the pages of an API.

The second `if` sends out the last, incomplete piece. Forgetting it is a classic bug: with 7 entries, one is lost, and with 6 in the test, nobody notices it.

:::note[Nothing happens until somebody asks]
Calling `chunks(...)` runs **not one line** of it. It only creates the generator. If you check the arguments in it and raise an error, the error appears only at the first `next`, perhaps far away. Therefore, some programs have a normal function that checks, and gives back an inner generator:

```python title="early.py"
def chunks(items, size):
    if size < 1:
        raise ValueError(f"size must be at least 1, got {size}")
    return _chunks(items, size)


def _chunks(items, size):
    for start in range(0, len(items), size):
        yield items[start:start + size]


print(list(chunks("abcde", 2)))
chunks("abcde", 0)
```

```text
['ab', 'cd', 'e']
Traceback (most recent call last):
  File "/home/mira/python/early.py", line 13, in <module>
    chunks("abcde", 0)
    ~~~~~~^^^^^^^^^^^^
  File "/home/mira/python/early.py", line 3, in chunks
    raise ValueError(f"size must be at least 1, got {size}")
ValueError: size must be at least 1, got 0
```

There is no `yield` in `chunks`, so it is a normal function and runs at once. The error comes in the line that made the mistake.
:::

### Connect them like pipes

In the shell, you write `cat log | grep slow | head`. Each program does one small thing, and nobody stores everything. Generators do the same in Python:

```bash
for n in $(seq 1 5000); do echo "customer$((n % 7)) /page$((n % 3)) $((n % 1000))"; done > access.log
```

```python title="pipeline.py"
from itertools import islice
from pathlib import Path


def read_lines(path):
    with Path(path).open(encoding="utf-8") as file:
        for line in file:
            yield line.rstrip("\n")


def parse(lines):
    for line in lines:
        customer, page, millis = line.split()
        yield {"customer": customer, "page": page, "millis": int(millis)}


def slow(requests, limit):
    for request in requests:
        if request["millis"] >= limit:
            yield request


requests = slow(parse(read_lines("access.log")), limit=990)
only_mine = (r for r in requests if r["customer"] == "customer3")
for request in islice(only_mine, 3):
    print(request)
```

```text
{'customer': 'customer3', 'page': '/page0', 'millis': 990}
{'customer': 'customer3', 'page': '/page1', 'millis': 997}
{'customer': 'customer3', 'page': '/page2', 'millis': 991}
```

```scene
title One line at a time runs through the whole pipe
f file 0,0.6 "read_lines" "38 GB"
p gear 33,0.6 "parse" "one line"
s eye 66,0.6 "slow" "one entry"
u person 100,0.6 "You" "want 3"
step You ask for one result. The question runs back through the pipe to the file. | u>s "next?" blue ; s>p "next?" blue ; p>f "next?" blue | hi u
step One line comes, is taken apart and checked. If it is not slow, `slow` asks for the next one by itself. | f>p "line" green ; p>s "entry" green | hi s
step A hit goes to you. Everything before it is already forgotten. | s>u "hit" green | hi u
step After three hits, you stop asking. **The rest of the 38 GB is never read.** | | hi u
```

Each function is small, can be tested with a short list, and can be used again in another pipe. `islice` takes a slice of something that has no index. `islice(x, 3)` is like `head -3`.

### `yield from`

To hand on everything from another generator:

```python title="tree.py"
def files(tree, path=""):
    """Yield the path and size of each file in nested dictionaries."""
    for name, content in tree.items():
        if isinstance(content, dict):
            yield from files(content, f"{path}{name}/")
        else:
            yield f"{path}{name}", content

tree = {"logs": {"app.log": 40, "old": {"app.log.1": 25}}, "notes.txt": 3}
for path, size in files(tree):
    print(path, size)
```

```text
logs/app.log 40
logs/old/app.log.1 25
notes.txt 3
```

It is short for `for x in files(...): yield x`. With trees, it is very practical.

It can do a little more. A generator may end with `return value`. A `for` loop never sees this value, but `yield from` gives it to you:

```python title="returned.py"
def rows(name, lines):
    count = 0
    for line in lines:
        yield f"{name}: {line}"
        count += 1
    return count


def everything():
    total = yield from rows("a.txt", ["one", "two"])
    total += yield from rows("b.txt", ["three"])
    yield f"{total} lines"


print(list(everything()))
```

```text
['a.txt: one', 'a.txt: two', 'b.txt: three', '3 lines']
```

### `itertools`: ready parts for pipes

```python title="iter.py"
from itertools import batched, chain, count, groupby, islice, pairwise, takewhile

print(list(chain([1, 2], [3])))
print(list(batched("abcdefg", 3)))
print(list(pairwise([10, 13, 19])))
print(list(islice(count(100, 10), 4)))
print(list(takewhile(lambda n: n < 5, [1, 4, 6, 2])))
for key, group in groupby(["a1", "a2", "b1", "a3"], key=lambda t: t[0]):
    print(key, list(group))
```

```text
[1, 2, 3]
[('a', 'b', 'c'), ('d', 'e', 'f'), ('g',)]
[(10, 13), (13, 19)]
[100, 110, 120, 130]
[1, 4]
a ['a1', 'a2']
b ['b1']
a ['a3']
```

| Tool | What it does |
| --- | --- |
| `chain(a, b)` | First all of `a`, then all of `b` |
| `batched(x, n)` | Pieces with `n` entries, as tuples. Ready since Python 3.12 |
| `pairwise(x)` | Each neighbour with the next one. Good for differences between measurements |
| `count(start, step)` | Counts forever. Only with something that stops |
| `islice(x, n)` | The first `n` |
| `takewhile(f, x)` | As long as `f` is true. Then it stops for good |
| `groupby(x, key)` | Groups of **neighbours** with the same key |
| `tee(x, 2)` | Two iterators out of one. It keeps everything that the slower one has not taken yet. If one runs to the end first, all data are in memory, and a list would have been simpler |

Look at the last three lines of the output: `a` appears twice. `groupby` does not sort. It is like `uniq` in the shell: sort first, or use a dictionary as on the page about [dictionaries](/programming/python/07-dictionaries-and-sets/#group).

### Generators and open files

```python title="lazyfile.py"
def lines(path):
    with open(path, encoding="utf-8") as file:
        return (line.strip() for line in file)

print(next(lines("access.log")))
```

```text
Traceback (most recent call last):
  File "/home/mira/python/lazyfile.py", line 5, in <module>
    print(next(lines("access.log")))
          ~~~~^^^^^^^^^^^^^^^^^^^^^
  File "/home/mira/python/lazyfile.py", line 3, in <genexpr>
    return (line.strip() for line in file)
                                     ^^^^
ValueError: I/O operation on closed file.
```

The generator expression is created, the function returns, `with` closes the file, and only **then** somebody asks for the first line. Too late. The cure is `yield` in the `with` block, as in `read_lines` above. There, the function is not over between two values, so the file stays open until the end.

And if nobody reads to the end? Then the file is closed when the generator is thrown away. Python raises a `GeneratorExit` at the paused `yield`, and `with` and `finally` do their work. You can also do it yourself, at once, with `generator.close()`.

`GeneratorExit` is not a child of `Exception`, so `except Exception` around a `yield` is fine. A bare `except:` is not. It would swallow the wish to stop, and Python complains with `RuntimeError: generator ignored GeneratorExit`.

One detail of the short form in round brackets: the source of its first `for` is looked up **at once**, and all the rest only when somebody asks. So `(x * rate for x in prices)` takes the `prices` of now, but the `rate` of later.

### Send values in: only to recognise it

A `yield` can also receive something: `x = yield`, with `gen.send(5)` from outside. `send` continues the generator, `x` becomes 5, and `send` gives back what the next `yield` hands out. (The generator must first be brought to its first `yield`, with `next(gen)`.) Early asynchronous Python was built on this. Today, `async` and `await` do that job, and you will rarely write `send` yourself. But the idea "a function that pauses and goes on later" comes back in stage 5, and there it is the heart of everything.

```fact
A generator can be endless, and that is perfectly normal.
`count()` never stops. It costs nothing until somebody asks. Unique numbers for orders, or the waiting times 1, 2, 4, 8 and so on for retries, are often written as an endless generator, and the user decides when it is enough.
```

## Worked example

**Problem:** a temperature sensor in the cold room writes one line every minute. Find the places where the temperature was above 8 degrees for at least three measurements **in a row**. The file has years of data.

1. **What do I need to remember?** Not the whole file. Only the current run of high values.
2. **What comes out?** The beginning and the length of each long run. So a generator that yields a result when a run ends.
3. **Write it, with a test list instead of the file:**

   ```python title="cold.py"
   def alarms(rows, limit=8.0, minimum=3):
       """Yield start, length and maximum of each long run above the limit."""
       start, values = None, []
       for time, degrees in rows:
           if degrees > limit:
               if not values:
                   start = time
               values.append(degrees)
               continue
           if len(values) >= minimum:
               yield start, len(values), max(values)
           values = []
       if len(values) >= minimum:
           yield start, len(values), max(values)


   def parse(lines):
       for line in lines:
           time, degrees = line.split()
           yield time, float(degrees)


   test = ["10:00 4.1", "10:01 8.5", "10:02 9.0", "10:03 4.0",
           "10:04 8.1", "10:05 8.9", "10:06 9.4", "10:07 5.0",
           "10:08 9.0", "10:09 9.1", "10:10 9.9"]
   for alarm in alarms(parse(test)):
       print(alarm)
   ```

   ```text
   ('10:04', 3, 9.4)
   ('10:08', 3, 9.9)
   ```

4. **Check by hand,** with a table. What is in `values` after each measurement?

   | Time | Degrees | `values` after it | Comes out |
   | --- | --- | --- | --- |
   | 10:00 | 4.1 | empty | |
   | 10:01 | 8.5 | 8.5. `start` is 10:01 | |
   | 10:02 | 9.0 | 8.5, 9.0 | |
   | 10:03 | 4.0 | empty again | Nothing: only two values |
   | 10:04 | 8.1 | 8.1. `start` is 10:04 | |
   | 10:05 | 8.9 | 8.1, 8.9 | |
   | 10:06 | 9.4 | 8.1, 8.9, 9.4 | |
   | 10:07 | 5.0 | empty again | `('10:04', 3, 9.4)` |

   `continue` jumps to the next measurement, so the lower half of the loop is reached only by a low value: a run has ended. The first run has only two values, so no alarm. The second one has three. The third one ends with the data, and is found only because of the last `if`.
5. **Use it for the real file:** `alarms(parse(read_lines("cold.log")))`. Not one character in `alarms` changes. That is the reward for separating "where the data come from" from "what is done with them".

## Demo lab

Files are in
[`labs/programming/python/12-generators`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/12-generators).

You write `stream.py` with four generators. The check also tests that you are not collecting everything: it gives you endless input.

1. `read_records(lines)`: takes lines of the form `name=beans load=3.5` and yields a dictionary for each one, `{"name": "beans", "load": "3.5"}`. Empty lines are skipped.
2. `where(records, name, value)`: yields only the records in which the key `name` has this value. A record without this key is skipped.
3. `running_total(numbers)`: yields the sum so far after each number. For `1, 2, 3`, it yields `1, 3, 6`.
4. `without_repeats(items)`: yields each item only if it is different from the one **before**. For `a a b b a`, it yields `a b a`. (Careful with the first item. It can be `None`.)
5. `python3 check.py ~/python/stream.py`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```python title="stream.py" norun
def read_records(lines):
    """Yield a dictionary for each line such as 'name=beans load=3.5'."""
    for line in lines:
        fields = line.split()
        if not fields:
            continue
        record = {}
        for field in fields:
            key, _, value = field.partition("=")
            record[key] = value
        yield record


def where(records, name, value):
    """Yield the records in which name has this value."""
    for record in records:
        if name in record and record[name] == value:
            yield record


def running_total(numbers):
    """Yield the sum so far after each number."""
    total = 0
    for number in numbers:
        total += number
        yield total


def without_repeats(items):
    """Yield each item that differs from the one before it."""
    first = True
    last = None
    for item in items:
        if first or item != last:
            yield item
        first = False
        last = item
```

</details>

## Exercises

**Recall**

1. What is the difference between `[x for x in a]` and `(x for x in a)`?
2. What happens to the variables of a generator at a `yield`?
3. Why does a second loop over a generator do nothing?

**Apply**

4. From `["80/tcp", "53/udp", "443/tcp"]`, make a sorted list of the tcp ports as numbers, in one line.
5. Write a generator `backoff(first, limit)` that yields 1, 2, 4, 8 and so on, but never more than `limit`, without an end. Show the first six for `backoff(1, 10)`.
6. Read a file and give the last 5 lines, with constant memory. (Hint: `deque` from the page about lists.)

**Troubleshoot**

7. A function `def ids(rows): yield rows[0]` is called as `ids(rows)` in a line of its own, and seems to do nothing. Why?
8. `if records:` should check whether a generator has data. It is always true. Explain it, and suggest a way.
9. A report shows a correct maximum, but the average is a `ZeroDivisionError`. The data come from a generator. What happened?

**Design**

10. An API gives 100 entries per page and a number for the next page. You have a function `get_page(number)`. It gives `{"entries": [...], "next": 2}`, and on the last page, `next` is `None`. Sketch a generator `all_entries()` that hides this from the user.
11. When is a list the better choice, although a generator would save memory?
12. A colleague wants to write one large function that reads, filters, converts and uploads. Which parts do you suggest, and what becomes easier?

<details>
<summary>Solutions</summary>

1. The first one builds the complete list at once. The second one is a generator and makes each value only when asked.
2. They are kept, together with the position, until the next request.
3. It only moves forward. After the first loop, it is at its end.
4. ```python
   print(sorted([int(p.split("/")[0]) for p in ["80/tcp", "53/udp", "443/tcp"] if p.endswith("/tcp")]))
   ```

   ```text
   [80, 443]
   ```

5. ```python
   from itertools import islice

   def backoff(first, limit):
       wait = first
       while True:
           yield wait
           wait = min(wait * 2, limit)

   print(list(islice(backoff(1, 10), 6)))
   ```

   ```text
   [1, 2, 4, 8, 10, 10]
   ```

6. `with open(path, encoding="utf-8") as file: last = deque(file, maxlen=5)`. The deque goes through all lines and keeps only the last five.
7. The call only creates the generator. Nobody asks for a value, so no line of it runs.
8. A generator is an object that is not empty in the sense of `if`. Try to take the first one: `first = next(records, None)`, and check that. If you need the rest, `chain([first], records)` puts it back.
9. `max` has used up the generator. Then both the sum and the count are 0. Make a list, or calculate everything in one loop.
10. ```python norun
    def all_entries(get_page):
        page = 1
        while page is not None:
            answer = get_page(page)
            yield from answer["entries"]
            page = answer.get("next")
    ```

    The user writes `for entry in all_entries(...)`, and if they stop after 20 entries, no further page is loaded.

11. If the data are small, if you need them several times, if you need `len` or an index, or if you want to sort.
12. `read`, `keep`, `convert` and `upload`, connected as a pipe. Each can be tested alone with a short list, the memory stays small, and a second source needs only a new `read`.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory should print statistics for pieces of a data stream:

```python title="broken.py" norun
def numbers(lines):
    for line in lines:
        if line.strip():
            return int(line)


def pieces(values, size):
    piece = []
    for value in values:
        piece.append(value)
        if len(piece) == size:
            yield piece
            piece.clear()


data = ["4", "8", "", "15", "16", "23"]
values = numbers(data)
print("count:", sum(1 for _ in values))
for piece in list(pieces(values, 2)):
    print(piece, sum(piece) / len(piece))
```

**What Lena reports:** "`TypeError: 'int' object is not iterable`. My colleague changed one word, and now it prints the count, and nothing else."

The right output:

```text title="Example run"
count: 5
[4, 8] 6.0
[15, 16] 15.5
[23] 23.0
```

<details>
<summary>Solution</summary>

1. `return` ends the function at the first number. It must be `yield`.
2. `sum(1 for _ in values)` uses up the generator. Make a list, `values = list(numbers(data))`, and use `len(values)`.
3. `piece.clear()` empties the **same** list that was just handed over. With `list(...)` around it, all pieces are one and the same list. Two names, one list, once more. Write `piece = []`, which makes a new one.
4. The last, incomplete piece is missing. After the loop: `if piece: yield piece`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `{n % 3 for n in range(9)}` give?
- A list with 9 numbers
+ A set with 3 numbers
- A dictionary
! Braces without a colon make a set, and it keeps each value once.

? Type the word that hands over a value and pauses the function.
= yield
! `return` would end it.

? `g = (n for n in [1, 2, 3])`. You run `sum(g)` twice. What is the second result?
- 6
+ 0
- An error
! The generator is used up, and the sum of nothing is 0.

? When does the code inside a generator function begin to run?
- At the call
+ When the first value is requested
- At the end of the program
! The call only creates the generator.

? What does `[x if x > 0 else 0 for x in a]` do with a negative number?
+ It puts a 0 into the list
- It leaves it out
- It stops
! To leave it out, the `if` stands behind the `for`.

? Why does a pipeline of generators need so little memory?
- It compresses the data
- It writes to the disk
+ Only one entry is under way at a time
! Each step asks the one before it for the next entry.

? Type the function that asks an iterator for its next value. Only its name.
= next
= next()
! At the end, it raises `StopIteration`, or gives its second argument.

? `groupby` gives the same key twice. Why?
- It has a bug
+ The data were not sorted by the key
- The key function is missing
! It groups only neighbours, like `uniq`.

? You need `len`, sorting, and two passes. What do you take?
+ A list
- A generator
- Two generators at the same time
! A generator can do none of this.

? A generator reads a file in a `with` block and yields its lines. When is the file closed?
- At the first `yield`
- Never
+ When the generator is at its end or is thrown away
! The function is only paused at a `yield`, so the block is still active.
```

## Common mistakes

- **Using a generator twice.** The most common one, and it is silent.
- **Comprehensions as puzzles.** Three `for` in one line impress nobody who has to repair it.
- **`list(...)` in the middle of a pipe.** It stores everything again and destroys the advantage.
- **`sorted` in a pipe** must read everything. There is no other way.

## In production

- **Exports and downloads:** web frameworks accept a generator as the answer and send it piece by piece. Memory stays constant.
- **Batches for APIs and databases:** `batched(rows, 500)` is the usual form for writing many entries. One call per entry is slow, and one call with a million entries fails.
- **Back pressure:** in a pipe of generators, the slowest step sets the pace by itself, since nobody produces before he is asked. Between machines, this must be built. Stage 8 does.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | Functions as iterators work with `for ... range` since Go 1.23. Between goroutines, a channel plays the part of the river |
| Rust | Iterators are lazy, and chains such as `.filter().map()` are the normal style. The compiler turns them into code as fast as a loop |
| JavaScript | `function*` and `yield` as in Python. `map` and `filter` of arrays, however, build a complete new array each time |

## Oral questions

1. *What is a generator, and when do you use one?* Strong answer: values on demand, pause with kept state, constant memory, one pass; for large or endless data. ([One at a time](#one-at-a-time-yield))
2. *What does a `for` loop do under the hood?* Strong answer: `iter`, `next`, `StopIteration`. ([What for really does](#what-for-really-does-iterators))
3. *An export kills the container when customers are large. What do you do?* Strong answer: find where everything is collected, stream from the source to the answer, check for hidden `list` and `sorted`. ([Connect them like pipes](#connect-them-like-pipes))
4. *What are the traps of generators?* Strong answer: used up after one pass, nothing runs until asked, closed resources, late errors. ([The trap](#the-trap-a-generator-is-used-up))
5. *Comprehension or loop?* Strong answer: building a value with one condition against side effects and complex logic. ([Comprehensions with more parts](#comprehensions-with-more-parts))

## Cheat sheet

| Task | How |
| --- | --- |
| List, set, dict | `[f(x) for x in a if c]`, `{f(x) for x in a}`, `{k: v for k, v in p}` |
| Choose the value | `[a if c else b for x in y]` |
| Flatten | `[x for row in rows for x in row]` |
| Generator in one line | `(f(x) for x in a)` |
| Generator function | `yield x`, `yield from other` |
| Next, with a default | `next(it, None)` |
| First n | `list(islice(it, n))` |
| Pieces | `batched(it, n)` |
| Count | `sum(1 for _ in it)` |
| Chain, neighbours | `chain(a, b)`, `pairwise(a)` |

## Primary sources

- [Functional programming HOWTO: iterators and generators](https://docs.python.org/3/howto/functional.html)
- [`itertools`](https://docs.python.org/3/library/itertools.html)
- [Yield expressions](https://docs.python.org/3/reference/expressions.html#yield-expressions)

```next
You let 38 GB flow through a program that needs hardly any memory, and stop as soon as you have enough.
A table in the café has a number, a list of orders, a bill, and rules: nobody may pay twice. So far, you carry a dictionary from function to function and hope that everybody keeps to the rules.
/programming/python/13-classes/ | Classes
```
