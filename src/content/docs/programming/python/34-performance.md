---
title: Performance
description: Measure before you change anything. timeit, cProfile, py-spy and flame graphs, growth with the amount of data, better data structures, NumPy, and limits that keep it fast.
sidebar:
  label: Performance
  order: 34
---

*Tested with Python 3.14.6, py-spy 0.4 and NumPy 2.5 on Linux. Your times will be different, the proportions will not. Time: about 100 minutes with the lab.*

```story
The monthly report takes 14 minutes. Everybody has an opinion. "It is the database," says Lena. "It is Python," says Sam, "we should write it in Rust." "It is the old server," says Mira, and already looks for a new one.
You say nothing. You type one line, and wait 14 minutes.
Then you turn the screen around. 13 minutes and 20 seconds of it are spent in a function called `format_date`.
```

```guess
? You make a function twice as fast. It is responsible for 5 percent of the running time. How much faster is the whole program?
- Twice as fast
- About a quarter faster
+ About 2.5 percent faster
! 95 percent stay as they were. That is why the most important question is not "how do I make it faster?", but "**what** do I make faster?"
```

## The basics first

### Look first

`cProfile` comes with Python. It counts for every function how often it was called, and how long it took. You do not have to change your program at all:

```python title="report.py"
from datetime import datetime

DAYS = [f"2026-{month:02}-{day:02}" for month in range(1, 13) for day in range(1, 29)]


def load():
    return [(DAYS[n % len(DAYS)], n % 500) for n in range(100_000)]


def format_date(text):
    return datetime.strptime(text, "%Y-%m-%d").strftime("%d.%m.")


def add_up(sales):
    totals = {}
    for day, cents in sales:
        name = format_date(day)
        totals[name] = totals.get(name, 0) + cents
    return totals


print(len(add_up(load())), "days")
```

```bash
python3 -m cProfile -s cumulative report.py | grep -E 'ncalls|report.py|strptime|strftime' | head -9
```

```text title="Example run, only the interesting lines"
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
        1    0.002    0.002    1.863    1.863 report.py:1(<module>)
        1    0.064    0.064    1.822    1.822 report.py:14(add_up)
   100000    0.070    0.000    1.735    0.000 report.py:10(format_date)
   100000    0.083    0.000    1.462    0.000 {built-in method strptime}
   100000    0.099    0.000    1.373    0.000 _strptime.py:812(_strptime_datetime_datetime)
   100000    0.666    0.000    1.275    0.000 _strptime.py:516(_strptime)
   100002    0.037    0.000    0.282    0.000 _strptime.py:29(_getlang)
   100038    0.204    0.000    0.204    0.000 {method 'strftime' of 'datetime.date' objects}
```

The columns:

| Column | Meaning |
| --- | --- |
| `ncalls` | How often the function was called |
| `tottime` | Seconds in the function **itself**, without the functions that it calls |
| `percall` | `tottime` divided by `ncalls` |
| `cumtime` | Seconds in the function **together** with everything that it calls |
| `percall` | The same with `cumtime` |
| `filename:lineno(function)` | The file, the line in which the function begins, and its name. `<module>` is the file itself, outside of all functions. Curly brackets mean: written in C, so there is no file |

If a function calls itself, `ncalls` shows two numbers: `21891/1` means 21,891 calls in all, and one of them came from outside.

`-s cumulative` sorts by `cumtime`. Read it from the top to the bottom, like a story: the program took this long, nearly everything of it in `add_up`, nearly everything of that in `format_date`, and there, it is `strptime`. The addition itself takes hardly any time.

And now look at `ncalls`: 100,000 calls. But a year has only 336 different days here!

### Then change one thing

```python title="report2.py"
import time
from functools import cache

import report

start = time.perf_counter()
report.add_up(report.load())
before = time.perf_counter() - start

report.format_date = cache(report.format_date)
start = time.perf_counter()
report.add_up(report.load())
after = time.perf_counter() - start
print(f"{before:.2f} s -> {after:.2f} s, {before / after:.0f} times faster")
```

```bash hidden
python3 report2.py | tail -1
```

```text title="Example run, the last line"
0.65 s -> 0.02 s, 29 times faster
```

One word. No Rust, no new server. The number of days in a year does not grow, so a [cache without a limit](/programming/python/32-memory/) is harmless here.

```scene
title The circle of performance
a question 0,0.7 "How fast" "must it be?"
b eye 33,0 "measure" "with real data"
c gear 66,0 "change" "one thing"
d chart 100,0.7 "measure again" "same data"
e yes 50,1.6 "stop" "good enough"
step Begin with a goal, such as "the report in under a minute". Without a goal, you will never be finished. | a>b blue | hi a
step Measure with real data. The place is nearly always somewhere else than you think. | b>c blue | hi b
step Change only one thing. With two at once, you do not know which one it was. | c>d orange | hi c
step Measure again. If it brought nothing, take it back. Faster and uglier is only worth it if it is really faster. | d>b gray | hi d
step Goal reached? Then stop. Every further second is taken from other work. | d>e green | hi e
```

:::tip[First visit?]
Remember the circle, and the command `python3 -m cProfile -s cumulative`. Read "How does it grow?" next, since most of the big wins are there. Then do the lab.
:::

## Why this matters

A shop was growing. With 1,000 products, the page for the sales took 0.1 seconds. With 10,000 it took 10 seconds, and with 30,000 it was a minute and a half. Three larger servers in a row did not help.

In the code: `if product in sold_products`, and `sold_products` was a list. For each product, the whole list was searched. One word, `set(...)` around the list, made 0.2 seconds of it. The servers had cost 40,000 euros.

## Objectives

After this page you can:

- measure a program with `time`, `cProfile`, `timeit` and py-spy
- read a profile and a flame graph
- recognise how the time grows with the amount of data
- choose the right data structure
- say when NumPy, Polars or another language helps
- prevent your program from slowly becoming slow again

## Prerequisites

- [Choosing between them](/programming/python/31-choosing/): waiting or calculating
- [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/)
- For the tools: `pip install py-spy numpy`
- [Regular expressions](/programming/python/56-regular-expressions/), for the search patterns

## Mental model

```mermaid
flowchart TB
  T["total time"] --> W["waiting<br/>(network, disk, database)"]
  T --> C["calculating"]
  W --> W1["fewer journeys:<br/>one query instead of 900"]
  C --> C1["fewer steps:<br/>algorithm, data structure, cache"]
  C1 --> C2["cheaper steps:<br/>NumPy, library in C or Rust"]
  C2 --> C3["more cores"]
```

The order is important: from the top to the bottom it gets more expensive, and brings less.

## In depth

### How does it grow?

A single measurement tells you how fast it is **now**. The more important question is: what if there is ten times as much data?

```python title="grow.py"
import time


def in_list(count):
    known = list(range(count))
    return sum(1 for n in range(count) if n in known)


def in_set(count):
    known = set(range(count))
    return sum(1 for n in range(count) if n in known)


print("  count    list      set")
for count in (1_000, 2_000, 4_000, 8_000):
    row = []
    for function in (in_list, in_set):
        start = time.perf_counter()
        function(count)
        row.append(time.perf_counter() - start)
    print(f"{count:>7}{row[0]:>8.4f}{row[1]:>9.5f}")
```

```text title="Example run"
  count    list      set
   1000  0.0037  0.00009
   2000  0.0182  0.00020
   4000  0.0548  0.00026
   8000  0.2228  0.00065
```

Twice as much data:

- With the `set`, it takes about twice as long. That is as good as it gets, if you have to touch everything once. It is called **O(n)**, "linear".
- With the list, it takes **four** times as long. O(n²), "quadratic": a loop in a loop. With ten times as much data, a hundred times as long.

`n in known` looks the same both times! In a list, it is a loop that you do not see. In a set, Python calculates from the value where it must be, and looks only there.

The course on algorithms explains the [big O](/programming/dsa/02-big-o/) in detail. For your daily work, these hidden loops are enough:

| Looks harmless | Is a loop | Better |
| --- | --- | --- |
| `x in my_list`, `my_list.index(x)`, `my_list.count(x)` | over the whole list | `set`, `dict`, `Counter` |
| `my_list.pop(0)`, `my_list.insert(0, x)` | moves all the others | `collections.deque` |
| `text += line` in a loop | may copy everything each time | collect in a list, then `"".join(parts)` |
| `min(my_list)` again and again | over the whole list | `heapq` |
| `sorted(...)` in each round | sorts everything again | sort once, or `bisect.insort` |
| a query in a loop | a journey each time | one query for all |

### Read a profile

Larger programs have hundreds of lines in the profile. Save it, and look at it from different sides:

```bash
python3 -m cProfile -o report.prof report.py
python3 -c "
import pstats
stats = pstats.Stats('report.prof').strip_dirs()
stats.sort_stats('tottime').print_stats(3)
stats.print_callers('format_date')" | grep -E 'ncalls|\{|_strptime.py|report.py'
```

```text title="Example run, shortened"
336 days
   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
   100000    1.017    0.000    1.922    0.000 _strptime.py:516(_strptime)
   100038    0.334    0.000    0.334    0.000 {method 'strftime' of 'datetime.date' objects}
   100000    0.155    0.000    2.077    0.000 _strptime.py:812(_strptime_datetime_datetime)
                               ncalls  tottime  cumtime
report.py:10(format_date)  <-  100000    0.101    2.643  report.py:14(add_up)
```

`strip_dirs()` leaves out the directories in front of the file names, and `print_stats(3)` prints only the first three lines. (`336 days` is the output of the report itself, which has just run.) In the last line, `<-` means "was called by", and the three numbers belong to the calls from there.

- **`sort_stats("tottime")`** shows where the work is really done. Often, that is a function of a library at the very bottom.
- **`sort_stats("cumulative")`** shows the way there. **You** can change something where your own code calls it too often.
- `print_callers(name)` tells you who calls this function.

`cProfile` has a weakness: it disturbs each call a little. Programs with millions of tiny calls look worse than they are. And do not trust it with several threads: since Python 3.12, it also counts the calls of the other threads, but mixes up their times. For threads, take the next tool.

### Look at a running program: py-spy

For a service that is running at the moment, take a **sampling profiler**. It does not count anything. A hundred times per second, it looks from outside: "In which line are you?" What takes long will be hit often.

```bash norun
py-spy top --pid 4711
py-spy record -o flame.svg --pid 4711 --duration 30
py-spy dump --pid 4711
```

- `top` shows, like the Linux tool, which functions need the most time at the moment.
- `record` draws a **flame graph**, here from 30 seconds (`--duration`), into the file after `-o`. You open it in a browser.
- `dump` shows where each thread stands just now. This is the first thing for a service that hangs.

It hardly slows down the program, and the program need not be prepared. For someone else's process, you need rights: `sudo`, and in a container `SYS_PTRACE`. Since Python 3.15, there is a similar tool in the standard library: `python3 -m profiling.sampling`.

You can also let `py-spy` start the program itself: its command then stands after a lonely `--`, which means "from here on, these are no longer my options". `--rate 500` looks 500 times per second, and `--format raw` writes text instead of a picture. Each line is one kind of call stack, from the outside to the inside with `;` in between, and at the end the number of hits. Shortened, it looks like this: `<module>;add_up;format_date;_strptime 312`. The small program below adds up these numbers:

```bash
py-spy record --format raw --rate 500 -o stacks.txt -- python3 report.py > /dev/null 2>&1
python3 - <<'EOF'
import collections
import re

leaves = collections.Counter()
for line in open("stacks.txt"):
    stack, hits = line.rsplit(" ", 1)
    if "add_up" in stack:
        calls = [re.sub(r" \(.*", "", call) for call in stack.split(";")]
        leaves["format_date" in calls] += int(hits)
print(f"add_up: {leaves[True] / leaves.total():.0%} of the samples are in format_date")
EOF
```

```text title="Example run"
add_up: 96% of the samples are in format_date
```

**How to read a flame graph.** This is the one of `report.py`, drawn with letters. In py-spy, it hangs from the top:

```text title="A flame graph, drawn with letters"
+----------------------------------------------------------------+
| <module>  report.py                                        99% |
+----------------------------------------------------------------+
| add_up                                                     99% |
+--------------------------------------------------------------+-+
| format_date                                              96% |
+--------------------------------------+-----------------------+
| _strptime_datetime_datetime      60% |
+---------------------------------+----+
| _strptime                   52% |
+---------+-----------------------+
| _getlang|
+---------+
```

1. Each bar is a function. Directly **above** it stands who has called it, and **below** it, what it calls itself. Many other tools draw the same picture upside down, with the flames going up. That is where the name comes from.
2. **The width is the time**, together with everything that hangs below. The order from left to right means nothing.
3. Look for wide places with **nothing below** them: there, the work is really done. Here, this is most of `_strptime`, and the right part of `format_date`, about 36 percent. (There, functions written in C are at work, such as `strftime`, and py-spy does not show those by itself.) `add_up` is even wider, but nearly its whole width is covered from below by `format_date`, so it hardly does anything itself.

| The picture | What it means | What you do |
| --- | --- | --- |
| Wide and long | Many functions on top of each other, all wide | One clear way to a single place. The best case |
| Wide, then many narrow ones | A function that calls a hundred others | No single culprit. Is the whole step necessary? |
| Narrow everywhere | Evenly distributed | The program does what it should. Now only cheaper steps or more cores help |

### Measure small things: timeit

```bash
python3 -m timeit -s "words = ['cup'] * 1000" "text = ''
for word in words: text += word"
python3 -m timeit -s "words = ['cup'] * 1000" "text = ''.join(words)"
```

```text title="Example run"
10000 loops, best of 5: 32.1 usec per loop
50000 loops, best of 5: 5.18 usec per loop
```

`-s` is the preparation, and is not measured. `timeit` finds out itself how many loops are sensible, and shows the best of five attempts. Three traps:

1. **Do not measure tiny things that do not matter.** Ten times faster of nothing is nothing.
2. **Use real values.** With 3 entries, you hardly see a difference between a list and a set. With 100,000, it is the difference between a second and an hour.
3. **Do not measure only once.** Other programs, a warm processor and an empty cache disturb.

`time.perf_counter()` is the right clock for measuring. `time.time()` can jump when the clock of the computer is set. A third clock, `time.process_time()`, only runs while the processor is **working** for your program. Together, the two answer the question "waiting or calculating?" for any part of your program:

```python title="two_clocks.py"
import time


def look(name, action):
    wall, work = time.perf_counter(), time.process_time()
    action()
    wall, work = time.perf_counter() - wall, time.process_time() - work
    print(f"{name}: {wall:.1f} s on the wall, {work:.1f} s of work")


look("sleep", lambda: time.sleep(0.5))
look("sum  ", lambda: sum(n * n for n in range(8_000_000)))
```

```text title="Example run"
sleep: 0.5 s on the wall, 0.0 s of work
sum  : 0.4 s on the wall, 0.4 s of work
```

**What does an exception cost?** `try` itself costs nothing, as long as nothing happens. Raising and catching one costs about four times as much as a `d.get(key)`, and more if it has to go up through several functions. So in a hot loop: if a key is **often** missing, take `d.get(key)` or `if key in d`. If it is nearly always there, `try` with `except KeyError` is fine.

### Many numbers: NumPy

If you have to calculate the same thing for millions of numbers, take the loop out of Python:

```python title="vector.py"
import time

import numpy

count = 2_000_000
prices = [n % 500 + 0.5 for n in range(count)]
start = time.perf_counter()
total = sum(price * 1.19 for price in prices if price > 100)
plain = time.perf_counter() - start

array = numpy.array(prices)
start = time.perf_counter()
total2 = (array[array > 100] * 1.19).sum()
fast = time.perf_counter() - start
print(f"the same: {abs(total - total2) < 1}, {plain * 1000:.0f} ms -> {fast * 1000:.0f} ms")
```

```text title="Example run"
the same: True, 83 ms -> 19 ms
```

- `array > 100` compares **all** the numbers with one call. The loop runs in C, over bare numbers without objects.
- `array[...]` with it takes only those for which it is true.
- Converting the list costs time as well. It is worth it if the data stays in the array.

Two things are different from normal Python, and both are silent:

```python title="numpy_traps.py"
import numpy

small = numpy.array([100, 50], dtype=numpy.int8)
print(small * 2)
print(small.astype(numpy.int64) * 2)

prices = numpy.array([1, 2, 3, 4])
part = prices[1:3]
part[0] = 99
print(prices)

hours, counts = numpy.unique(numpy.array([7, 8, 7, 7]), return_counts=True)
print(hours, counts)
```

```text
[-56 100]
[200 100]
[ 1 99  3  4]
[7 8] [3 1]
```

1. **Numbers have a fixed size**, the `dtype`. `int8` has 8 bits, and reaches from -128 to 127. 200 does not fit, so it wraps around to -56, without any error. `astype` makes a copy with a larger type. The normal type for whole numbers is `int64`, which is large enough for most things.
2. **A slice is a window, not a copy.** Whoever changes `part`, changes `prices`. With a list, this would not happen. If you need your own, write `prices[1:3].copy()`. (A choice such as `array[array > 100]` always makes a copy.)

The last two lines are no trap, but useful: `unique` with `return_counts=True` is the `Counter` of NumPy.

For tables with names and texts, **Polars** and **DuckDB** do the same, and use all cores. They read CSV and Parquet files themselves. If you are writing loops over rows of a large table: stop, and look at one of these two.

### Do less

The fastest step is the one that is not done:

- **Cache:** `@lru_cache(maxsize=...)` for functions that always give the same result for the same arguments.
- **Stop early:** `any(...)` stops at the first hit. A generator only creates what is really asked for.
- **Prepare once:** build a dictionary before the loop instead of searching in the loop.
- **Do it at another time:** calculate the report at night, and show it during the day.
- **In batches:** 1,000 rows per `INSERT`, 100 entries per API call.

And small things in hot places: regular expressions that are used often with `re.compile`, one `with open(...)` around the loop and not in it, no log message per row.

### Slow for some

For a service, the average says little. If 99 answers take 10 milliseconds and one takes 5 seconds, the average is 60, and nobody has ever seen 60.

```python title="percentile.py"
from statistics import mean, quantiles

times = [10] * 980 + [200] * 15 + [5000] * 5
cuts = quantiles(times, n=1000)
print(f"average {mean(times):.0f} ms")
print(f"p50 {cuts[499]:.0f} ms, p99 {cuts[989]:.0f} ms, p99.9 {cuts[998]:.0f} ms")
```

```text
average 38 ms
p50 10 ms, p99 200 ms, p99.9 5000 ms
```

`quantiles(times, n=1000)` cuts the sorted times into 1,000 equal parts, and returns the 999 borders between them. The first border has the index 0, so border number 990, the one below which 99 percent lie, is `cuts[989]`.

**p99** means: 99 percent of the answers are faster than this. If a page needs 50 calls, about 40 percent of all guests get at least one from the slowest hundredth. So work on the slow ones: they usually have a **different** reason from the normal ones, such as an empty cache, a lock, a retry or the garbage collector.

### Keep it fast

Programs do not become slow on one day, but by two percent each week. Against this helps:

- **A test with a limit,** generous enough that it does not fail by chance. Better than seconds is counting: "at most 3 queries for this page".
- **A measurement of growth:** run it with 1,000 and with 4,000 entries. If the time is much more than four times as long, something quadratic has crept in.
- **A curve in the monitoring** with p50 and p99, for each important action.

```fact
The most famous sentence about performance is usually only half quoted.
"Premature optimization is the root of all evil," wrote Donald Knuth in 1974. The sentence before it says that this is true for about 97 percent of the time. And the one after it: "Yet we should not pass up our opportunities in that critical 3%." Which 3 percent these are, he adds, you only find out by measuring.
```

## Worked example

**Problem:** a program looks for customers who have ordered in both shops, the one at the station and the one on the web. With the test data it takes no time, with the real data 20 minutes.

```python title="both.py"
import random
import time


def both_slow(station, web):
    found = []
    for customer in station:
        if customer in web and customer not in found:
            found.append(customer)
    return found


def both_fast(station, web):
    web = set(web)
    return [customer for customer in dict.fromkeys(station) if customer in web]


def grows(function, small=2_000):
    """Return how many times longer it takes with four times as much data."""
    times = []
    for count in (small, small * 4):
        random.seed(1)
        a = [random.randrange(count * 2) for _ in range(count)]
        b = [random.randrange(count * 2) for _ in range(count)]
        times.append(min(clock(function, a, b) for _ in range(3)))
    return times[1] / times[0]


def clock(function, *arguments):
    start = time.perf_counter()
    function(*arguments)
    return time.perf_counter() - start


if __name__ == "__main__":
    random.seed(2)
    a, b = ([random.randrange(3000) for _ in range(2000)] for _ in range(2))
    print("same result:", both_slow(a, b) == both_fast(a, b))
    print(f"slow: 4 x data = {grows(both_slow):.0f} x time")
    print(f"fast: 4 x data = {grows(both_fast, 50_000):.0f} x time")
```

```text title="Example run"
same result: True
slow: 4 x data = 15 x time
fast: 4 x data = 6 x time
```

1. **Growth first:** four times the data, about sixteen times the time. That is quadratic, so no faster computer will help. The fast version should come to 4. It is a little more, since the larger set no longer fits into the fast memory next to the processor. Real measurements are never exactly like the theory.
2. **Find the hidden loops:** `in web` and `not in found`, both on lists.
3. **Repair:** a `set` for the questions. `dict.fromkeys` removes doubles, and keeps the order.
4. **Compare the results of both versions** with random data. A fast program with a wrong result is no progress. So keep the slow version in the tests.

## Demo lab

Files are in
[`labs/programming/python/34-performance`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/34-performance).

`slow.py` contains five functions that calculate correctly, but become unbearable with much data. Copy it to `~/python/fast.py`, and make them fast there. The results must stay **exactly** the same.

1. `best_sellers(products, n)`: the `n` most frequent products, with their number. For equal numbers, the one that came first in the list.
2. `with_names(orders, customers)`: replaces the customer number in each order by the name. `customers` is a list of `(number, name)`. Unknown ones get `"?"`.
3. `moving_sum(values, size)`: the sums of each `size` neighbours in a row. `[1, 2, 3, 4]` with 2 gives `[3, 5, 7]`.
4. `serve(guests, seats)`: guests are called from the front of a queue. Guests who are not ready (`False`) go to the back once, and are ready then. Returns the order in which they are served.
5. `longest_run(days)`: the length of the longest series of successive days in an unordered list of numbers.
6. First run a profile, and guess before you look: `python3 -m cProfile -s tottime slow.py`.
7. `python3 check.py ~/python/fast.py`. Expected: `10 of 10 correct`. For each function, the check tests the result and the time with 100,000 entries or more.

<details>
<summary>Solution</summary>

```python title="fast.py" norun
from collections import Counter, deque


def best_sellers(products, n):
    """Return the n most frequent products with their number."""
    return Counter(products).most_common(n)


def with_names(orders, customers):
    """Replace the number of the customer by the name in each order."""
    names = {}
    for number, name in customers:
        names.setdefault(number, name)
    return [(names.get(number, "?"), cents) for number, cents in orders]


def moving_sum(values, size):
    """Return the sum of each group of neighbours."""
    if size > len(values):
        return []
    current = sum(values[:size])
    sums = [current]
    for position in range(size, len(values)):
        current += values[position] - values[position - size]
        sums.append(current)
    return sums


def serve(guests, seats):
    """Return the names in the order in which they are served, at most as many as there are seats."""
    queue = deque(guests)
    served = []
    while queue and len(served) < seats:
        name, ready = queue.popleft()
        if ready:
            served.append(name)
        else:
            queue.append((name, True))
    return served


def longest_run(days):
    """Return the length of the longest series of successive days."""
    known = set(days)
    best = 0
    for day in known:
        if day - 1 not in known:
            end = day
            while end in known:
                end += 1
            best = max(best, end - day)
    return best
```

- `most_common` sorts equal numbers by their first appearance, like the slow version.
- With `setdefault`, the first name wins if a number appears twice. The slow version did the same, and such details are lost most easily.
- `moving_sum` does not add up everything again, but adds the new one and takes away the old one. This is called a *sliding window*.
- `longest_run` starts only at days that have no predecessor. So each day is visited at most twice, although there is a loop in the loop.

</details>

## Exercises

**Recall**

1. What is the difference between `tottime` and `cumtime`?
2. What does O(n²) mean for you, if the amount of data becomes ten times as large?
3. Why is `x in my_set` faster than `x in my_list`?

**Apply**

4. Profile one of your own programs from this course. Which function is at the top with `-s tottime`? Did you expect it?
5. Measure with `timeit` from how many entries on a `set` is faster than a list when searching for the last entry.
6. Write a decorator `slow_warning(limit)` that prints a warning if a function takes longer than `limit` seconds.

**Troubleshoot**

7. The profile shows 95 percent in `{method 'recv' of '_socket.socket' objects}`. What does it tell you?
8. After your change, the test data takes 10 percent less time. A colleague measures it again, and gets 5 percent more. What was wrong?
9. A service has a good average, but some users complain. What do you look at?

**Design**

10. Somebody suggests rewriting a slow Python service in Go. What do you want to know before?
11. A search over 50,000 products should react while typing. What do you prepare?
12. How do you prevent a page from going from 3 queries to 300 without anybody noticing?

<details>
<summary>Solutions</summary>

1. Without, and with the called functions.
2. A hundred times as long.
3. A set calculates from the value where it must be. A list has to compare one after the other.
4. Your own result. Often it is reading, taking apart, or a library function.
5. `python3 -m timeit -s "a = list(range(5))" "4 in a"`, and the same with `set(range(5))`. With 1 to 5 entries, there is hardly a difference, and with 1,000 the set is hundreds of times faster.
6. ```python norun
   def slow_warning(limit):
       def decorate(function):
           @functools.wraps(function)
           def wrapper(*args, **kwargs):
               start = time.perf_counter()
               try:
                   return function(*args, **kwargs)
               finally:
                   took = time.perf_counter() - start
                   if took > limit:
                       print(f"{function.__name__} took {took:.2f} s", file=sys.stderr)
           return wrapper
       return decorate
   ```

7. The program is waiting for the network. Calculating faster brings nothing. Fewer calls, or several at the same time.
8. It was only measured once, and the change is smaller than the fluctuation. Repeat several times, compare the best values, and use larger data.
9. p99 and p99.9 instead of the average. And whether the slow ones have something in common: a certain customer, much data, the first call after a pause.
10. Where the time goes. If it is waiting for the database, it will do so in Go as well. If it is one function, a library or an extension for this function is enough. And: how many of you know Go?
11. An index: a dictionary from the first three letters to the products, or the search of the database. Load once, keep in memory. And ask only after a short pause in typing.
12. With a test that counts the queries of the page, and fails above a limit. In the monitoring: queries per request.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory reads orders from a queue, and checks the names of the products. It has only 60,000 orders, but takes many seconds. Do not guess: profile it first.

```python title="broken.py" norun
import re
import time

PRODUCTS = ["blue cup coffee", "latte", "green tea", "a" * 26 + "!"]
ORDERS = [PRODUCTS[number % 3] for number in range(60_000)] + PRODUCTS[3:]


def is_valid(name):
    return re.match(r"^(\w+\s?)+$", name) is not None


def next_order(queue):
    return queue.pop(0)


def summary(orders):
    queue = list(orders)
    text = ""
    refused = []
    while len(queue) > 0:
        name = next_order(queue)
        if is_valid(name):
            text = text + name[0]
        else:
            refused.append(name)
    return len(text), refused


start = time.perf_counter()
print(summary(ORDERS))
print(f"{time.perf_counter() - start:.2f} s")
```

**What Lena reports:** "It hangs at the very end, at the last order. When I take one letter away from it, it takes half as long. When I add one, twice as long!"

The right output, in less than a tenth of a second:

```text title="Example run"
(60000, ['aaaaaaaaaaaaaaaaaaaaaaaaaa!'])
0.04 s
```

<details>
<summary>Solution</summary>

The profile shows `match` at the top, and `pop` after it.

1. **The regular expression.** `(\w+\s?)+` can divide 26 letters into groups in millions of ways, since the space is optional. If it does not fit at the end, it tries **all** of them. One letter more doubles the time. This is called *catastrophic backtracking*, and it has already brought down large websites. If somebody from outside can choose the text, it is even an attack (ReDoS). Write it so that there is only one way: `r"\w+(\s\w+)*\s?"` with `re.fullmatch`.
2. **`pop(0)`** moves all the others each time. A `for` loop over the list is enough, or `deque.popleft()`.
3. `text = text + ...` only to count the letters: count directly.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the first step with a slow program?
- Rewrite the innermost loop
+ Measure where the time goes
- Use more cores
! The place is nearly always somewhere else than expected.

? A function has a `tottime` of 0.1 and a `cumtime` of 50 seconds. What does it mean?
- It is slow itself
+ The functions that it calls are slow
- It was called 500 times
! Go one level further down.

? Twice the data takes four times as long. How does the program grow?
- Linear
+ Quadratic
- Not at all
! Typical: a loop in a loop, often a hidden one.

? Which line hides a loop over the whole data?
- `x in my_dict`
- `my_list.append(x)`
+ `x in my_list`
! A list has to compare one after the other.

? Type the class from `collections` in which taking from the front is fast.
= deque
= collections.deque
! `popleft()` instead of `pop(0)`.

? A service in production is slow at the moment. Which tool do you use without restarting it?
- `cProfile`
- `timeit`
+ py-spy
! It looks from outside at the running process.

? What does the width of a bar in a flame graph mean?
+ The share of the time
- The number of calls
- The memory
! The order from left to right has no meaning.

? You halve the time of a part that needs 10 percent. How much does the whole gain?
- 50 percent
- 10 percent
+ 5 percent
! That is why you look for the large part.

? p99 is 800 ms. What does it mean?
- 99 percent of the answers take 800 ms
+ 99 percent of the answers are faster than 800 ms
- The average is 800 ms
! One in a hundred is slower.

? Why is NumPy fast with millions of numbers?
- It uses a faster processor
+ The loop runs in C over bare numbers
- It leaves out numbers
! No objects and no types to look at.
```

## Common mistakes

- **Making the code ugly for two percent.** Readable code can be improved later. Clever code nobody dares to touch.
- **Measuring with test data that is too small.** Quadratic things only show with quantity.
- **Changing several things at the same time.**
- **Caching what changes.** Fast, but wrong. Each cache needs an answer to "when is this no longer true?"

## In production

- **Continuous profiling:** tools such as Pyroscope or Parca take samples in production all the time. Then you can compare "before the release" and "after the release".
- **Traces** (OpenTelemetry) show for one request how much time each service and each query took. For systems with several parts, this is the first look, before any profile.
- **Load test before a campaign,** with real amounts of data. A database with 100 rows tells you nothing about one with 10 million.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | A profiler is built in: `pprof` for time, memory and goroutines, even in the running service. [Benchmarks](/programming/go/17-benchmarks-and-fuzzing/) belong to the test tool |
| Rust | `cargo bench` or the library `criterion`, and `perf` for flame graphs. Always measure with `--release` |
| Bash | `time` in front of the command. The largest gain is mostly to start fewer programs in a loop |

The hidden loops from this page are the same in all languages. A quadratic program in Rust loses against a linear one in Python, as soon as there is enough data.

## Oral questions

1. *A program has become slow. What do you do, step by step?* Strong answer: goal, measure, waiting or calculating, one change, measure again, stop. ([Then change one thing](#then-change-one-thing))
2. *What do you see in a flame graph?* Strong answer: width, who calls whom, wide ends. ([py-spy](#look-at-a-running-program-py-spy))
3. *Name three hidden loops in Python.* Strong answer: `in` list, `pop(0)`, query in a loop, with the better way. ([How does it grow?](#how-does-it-grow))
4. *Why is the average misleading?* Strong answer: outliers, percentiles, many calls per page. ([Slow for some](#slow-for-some))
5. *When is another language the right answer?* Strong answer: only after measuring, for the calculating part, first libraries and extensions. ([Mental model](#mental-model))

## Cheat sheet

| Task | How |
| --- | --- |
| Overall | `time python3 app.py` |
| Which function? | `python3 -m cProfile -s cumulative app.py` |
| Save and look | `-o app.prof`, then `pstats.Stats("app.prof")` |
| Small pieces | `python3 -m timeit -s "preparation" "code"` |
| Running service | `py-spy top --pid PID`, `py-spy record -o flame.svg --pid PID` |
| It hangs | `py-spy dump --pid PID` |
| Clock | `time.perf_counter()` |
| Search | `set`, `dict` |
| Queue | `collections.deque` |
| Count | `collections.Counter` |
| Smallest ones | `heapq.nsmallest(n, data)` |
| Numbers in masses | NumPy, Polars, DuckDB |

## Primary sources

- Python documentation: [the profilers](https://docs.python.org/3.14/library/profile.html), [`timeit`](https://docs.python.org/3/library/timeit.html), [time complexity](https://wiki.python.org/moin/TimeComplexity)
- [py-spy](https://github.com/benfred/py-spy), [flame graphs](https://www.brendangregg.com/flamegraphs.html)

```next
The report takes 40 seconds instead of 14 minutes, and you have the measurements to prove it.
One part is left: comparing pictures of receipts, billions of tiny calculations. There is no library for it, and no data structure that would help. For this one function, Python is the wrong language. Does the whole program have to be rewritten?
/programming/python/35-extensions/ | Beyond Python
```
