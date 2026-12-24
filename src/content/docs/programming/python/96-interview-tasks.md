---
title: Interview tasks
description: 13 practical Python tasks as in an interview. Write and repair small programs, checked automatically, each with a full solution and what the other person looks for.
sidebar:
  label: Interview tasks
  order: 96
---

*Tested with Python 3.14.6 on Linux. Each check of tasks 1 to 12 fails at the beginning, and passes with the solution shown here.*

In many interviews, you share your screen and get a small program. Either something is missing, or something is broken. People then watch **how** you work. These 13 tasks are made in the same way.

```story
"This is from the hospital," says Lena's cousin, and puts a list on the table. "Thirteen small things. Nobody does all of them in an hour. Pick one, and talk while you work."
You pick the third one, and are silent for two minutes. She coughs. "I can't see your thoughts," she says. "I'd rather hear a wrong one than none."
```

```cards
clock | Set a clock | 15 minutes for a basic task, 25 for an intermediate one, 40 for an advanced one
person | Speak aloud | "I start with the empty list. What should come out there?"
list | Cases first | Ask or write down the special cases before you type: empty, one, double, very many, broken
eye | Simple first | A clear solution that works beats a clever one that is half finished
shield | No looking | Open the solution only after your own try, also after a failed one
```

Prepare the tasks once. This copies the files into your own directory:

```bash norun
mkdir -p ~/python/tasks
cp -n ~/learn/labs/programming/python/96-interview-tasks/start/*.py ~/python/tasks/
```

`-n` does not overwrite anything that is already there, so your work is safe. Check task 3, for example, with:

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 3
```

Without a number, all twelve are checked. Only the standard library is needed.

| Task | Level | Kind | Topic |
| --- | --- | --- | --- |
| [1. The busiest addresses](#1-the-busiest-addresses) | Basic | Write | Files, dictionaries, sorting |
| [2. Four faults in thirty lines](#2-four-faults-in-thirty-lines) | Basic | Repair | Lists, defaults, errors |
| [3. How full was it?](#3-how-full-was-it) | Basic | Write | Sorting, thinking in events |
| [4. Ask many, but not all at once](#4-ask-many-but-not-all-at-once) | Intermediate | Write | Threads, time limits |
| [5. The service that stands still](#5-the-service-that-stands-still) | Intermediate | Repair | asyncio |
| [6. Try again, politely](#6-try-again-politely) | Intermediate | Write | Decorators, failures |
| [7. The end of a very long file](#7-the-end-of-a-very-long-file) | Intermediate | Write | Files, bytes |
| [8. Correct, and far too slow](#8-correct-and-far-too-slow) | Intermediate | Repair | Performance |
| [9. Everybody asks for the same](#9-everybody-asks-for-the-same) | Advanced | Write | Threads, locks, caching |
| [10. Five holes](#10-five-holes) | Advanced | Repair | Security |
| [11. What first?](#11-what-first) | Advanced | Write | Graphs |
| [12. After the power cut](#12-after-the-power-cut) | Advanced | Write | Durability, binary files |
| [13. The certificates](#13-the-certificates) | Advanced | Design | Planning a tool |

## 1. The busiest addresses

**Basic** · Files, dictionaries, sorting

**Goal.** Count and sort, without keeping a large file in memory.

**Setup.** The file `~/python/tasks/t01.py`:

```python norun
"""Task 1: the busiest addresses."""


def top(lines, n):
    """Return the n addresses with the most lines, as a list of (address,
    number), the largest first.

    The address is the first word of a line. Lines without a word do not
    count. With the same number, the address decides, in the order of the
    alphabet. `lines` can be an open file of many gigabytes.
    """
```

**Your task.** Write `top`. It gets the lines of a log.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 1
```

<details>
<summary>Show the solution</summary>

```python norun
import heapq
from collections import Counter


def top(lines, n):
    counts = Counter(words[0] for line in lines if (words := line.split(maxsplit=1)))
    return heapq.nsmallest(n, counts.items(), key=lambda pair: (-pair[1], pair[0]))
```

**What the other person looks for:**

- **You do not call `readlines()`.** The loop takes one line at a time. The memory only grows with the number of different addresses.
- **The order with equal numbers.** `Counter.most_common` keeps the order of appearance there, so it is not enough. The key `(-number, address)` says both wishes at once.
- `sorted(...)[:n]` is just as good. `heapq.nsmallest` avoids sorting everything if there are millions of addresses.

**They may ask next.** *And if there are too many different addresses for the memory?* Divide the lines into 100 files by a hash of the address, count each file on its own, and combine the 100 best lists. The lesson for it: [Generators](/programming/python/12-generators/). The same task is in [the Go course](/programming/go/96-interview-tasks/#1-the-busiest-addresses), if you want to compare.

</details>

## 2. Four faults in thirty lines

**Basic** · Lists, defaults, errors

**Goal.** Read foreign code, and find what a test with one example does not show.

**Setup.** The file `~/python/tasks/t02.py`:

```python norun
"""Task 2: four faults in thirty lines. This program runs, and gives
wrong results.
"""


def add_order(name, price, orders=[]):
    """Append an order to the list, and return the list. Without a list,
    begin a new one.
    """
    orders.append({"name": name, "price": price})
    return orders


def remove_free(orders):
    """Remove all orders that cost nothing from this list, and return it."""
    for order in orders:
        if order["price"] == 0:
            orders.remove(order)
    return orders


def read_prices(lines):
    """Turn lines such as "tea;2.40" into {"tea": 240} with whole cents.

    A line that is wrong raises a ValueError that contains the line. Empty
    lines are skipped.
    """
    prices = {}
    for line in lines:
        try:
            name, price = line.strip().split(";")
            prices[name] = int(float(price) * 100)
        except:
            pass
    return prices
```

**Your task.** The three functions run, and give wrong results in certain cases. Their descriptions are right. Repair the code. There are four faults, and two of them are in `read_prices`.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 2
```

<details>
<summary>Show the solution</summary>

```python norun
from decimal import Decimal


def add_order(name, price, orders=None):
    if orders is None:
        orders = []
    orders.append({"name": name, "price": price})
    return orders


def remove_free(orders):
    orders[:] = [order for order in orders if order["price"] != 0]
    return orders


def read_prices(lines):
    prices = {}
    for line in lines:
        if not line.strip():
            continue
        try:
            name, price = line.strip().split(";")
            prices[name] = int(Decimal(price) * 100)
        except (ValueError, ArithmeticError) as error:
            raise ValueError(f"wrong line: {line!r}") from error
    return prices
```

**What the other person looks for:**

- **`orders=[]`** is created only once, so all callers share one list. Watch out with the repair: `orders or []` would throw away an empty list that somebody hands over. `is None` is the right question.
- **Removing while walking** skips the next one. `orders[:] = ...` changes the list itself, as promised in the description. `orders = ...` would only move the name.
- **`int(1.15 * 100)` is 114**, since 1.15 is not exact as a `float`. `Decimal` from the text is. Its errors, for example with `tea;abc` or `tea;inf`, are not `ValueError`, but belong to the family `ArithmeticError`.
- **`except: pass`** hides every wrong line. In a price list, a missing price is worse than an abort.

**They may ask next.** *Which tool would have found some of this?* ruff with the rules B006 (default value), B909 (changing while walking, still a preview rule), E722 (bare `except`). The rounding is found only by a test. See [Style and checks](/programming/python/20-style-and-checks/).

</details>

## 3. How full was it?

**Basic** · Sorting, thinking in events

**Goal.** Find the right view of a problem.

**Setup.** The file `~/python/tasks/t03.py`:

```python norun
"""Task 3: how full was it?"""


def most_guests(visits):
    """Return (number, minute): the largest number of guests at the same
    time, and when this was reached first.

    `visits` is a list of (came, left) in minutes. Whoever leaves at 30 is
    no longer there at 30. Without visits, the answer is (0, None). There
    can be a million visits.
    """
```

**Your task.** Write `most_guests`. Draw three visits as lines on paper first.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 3
```

<details>
<summary>Show the solution</summary>

```python norun
def most_guests(visits):
    changes = []
    for came, left in visits:
        changes.append((came, 1))
        changes.append((left, -1))
    changes.sort()  # same minute: -1 before 1, so first leave, then come

    now, best, when = 0, 0, None
    for minute, change in changes:
        now += change
        if now > best:
            best, when = now, minute
    return best, when
```

**What the other person looks for:**

- **The idea:** you do not look at guests, but at changes. Each visit is a plus one and a minus one. Sorted by time, one pass is enough.
- **The border:** leaving at 30 and coming at 30 is not at the same time. As `(30, -1)` is sorted before `(30, 1)`, this works by itself. Say it aloud, or write a comment, since nobody sees it otherwise.
- **The effort:** sorting, so n log n. The obvious way, going through all visits for each minute, takes minutes × visits.

**They may ask next.** *Where do you need this at work?* The largest number of connections at the same time, how many licences are needed, whether two maintenance windows overlap. The method is called *sweep line*. More in [the DSA course](/programming/dsa/).

</details>

## 4. Ask many, but not all at once

**Intermediate** · Threads, time limits

**Goal.** Work with many slow servers, and never wait forever.

**Setup.** The file `~/python/tasks/t04.py`:

```python norun
"""Task 4: ask many, but not all at once."""


def ask_all(function, servers, at_once, timeout):
    """Call function(server) for each server, at most `at_once` at the
    same time.

    Return a dictionary {server: result} in the order of `servers`. If the
    function raises an exception, the exception itself is the result. If
    the whole takes longer than `timeout` seconds, return at once, with a
    TimeoutError as the result for all servers that are not finished. Do
    not start any new ones then.
    """
```

**Your task.** Write `ask_all`. It is the core of every tool that asks 200 servers.

**A hint.** `with ThreadPoolExecutor(...)` waits for all threads at its end, which does not fit here. Look at [`wait(futures, timeout)` and `shutdown(wait=False, cancel_futures=True)`](/programming/python/28-threads/#results-and-errors).

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 4
```

<details>
<summary>Show the solution</summary>

```python norun
from concurrent.futures import ThreadPoolExecutor, wait


def ask_all(function, servers, at_once, timeout):
    pool = ThreadPoolExecutor(at_once)
    futures = {server: pool.submit(function, server) for server in servers}
    done, _ = wait(futures.values(), timeout)
    pool.shutdown(wait=False, cancel_futures=True)

    results = {}
    for server, future in futures.items():
        if future not in done:
            results[server] = TimeoutError(f"{server}: not finished after {timeout} s")
        else:
            results[server] = future.exception() or future.result()
    return results
```

**What the other person looks for:**

- **The error is a result.** One broken server must not hide the answers of 199 others.
- **`with ThreadPoolExecutor(...)` is a trap here:** at its end, it waits for all threads, no matter what the time limit says. So `shutdown(wait=False, cancel_futures=True)`.
- **Be honest about the limits:** a running thread cannot be killed. The function returns, but the thread continues in the background, and Python waits for it at the end of the program. So each call needs its own timeout too.

**They may ask next.** *How would you choose `at_once`?* Raise it until it no longer gets faster, or until the other side complains. See [Many servers](/programming/python/26-servers-and-cloud/#many-servers) and [How many threads?](/programming/python/28-threads/#how-many-threads).

</details>

## 5. The service that stands still

**Intermediate** · asyncio

**Goal.** Know the five classic faults with asyncio.

**Setup.** The file `~/python/tasks/t05.py`:

```python norun
"""Task 5: the service that stands still. Five faults. The functions
`fetch` and `store` are given to it.

`fetch(name)` is a normal function that waits for the network, for example
0.2 seconds. `await store(name, data)` saves something.
"""

import asyncio


async def copy_all(names, fetch, store, at_once=10):
    """Copy everything, at most `at_once` at the same time. Return the
    names that have failed, sorted.

    An error with one name does not disturb the others. If somebody
    cancels copy_all, everything stops.
    """
    failed = []

    async def copy(name):
        try:
            data = fetch(name)
            store(name, data)
        except BaseException:
            failed.append(name)

    for name in names:
        asyncio.create_task(copy(name))
    return sorted(failed)
```

**Your task.** `copy_all` returns immediately, with an empty list, and almost nothing has been copied. Find all five faults, and explain each of them before you repair it.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 5
```

<details>
<summary>Show the solution</summary>

```python norun
import asyncio


async def copy_all(names, fetch, store, at_once=10):
    failed = []
    free = asyncio.Semaphore(at_once)

    async def copy(name):
        async with free:
            try:
                data = await asyncio.to_thread(fetch, name)
                await store(name, data)
            except Exception:
                failed.append(name)

    async with asyncio.TaskGroup() as group:
        for name in names:
            group.create_task(copy(name))
    return sorted(failed)
```

**What the other person looks for:**

1. **`fetch(name)` blocks the event loop.** It is a normal function that waits. `asyncio.to_thread` moves it into a thread.
2. **`store(...)` without `await`** does nothing. Python even says so: "coroutine ... was never awaited".
3. **Nobody waits for the tasks.** `create_task` only starts them. The `TaskGroup` waits, and cancels everything if somebody cancels it.
4. **`except BaseException`** also swallows `CancelledError`. `except Exception` lets it pass.
5. **`at_once` was not used at all.** The description promises a limit, and with 10,000 names, 10,000 would begin at once. A `Semaphore` lets only so many through.

**They may ask next.** *What about a million names?* Then a million tasks exist and wait. Take ten workers that fetch from a queue. See [Not too many at once](/programming/python/30-asyncio/#not-too-many-at-once).

</details>

## 6. Try again, politely

**Intermediate** · Decorators, failures

**Goal.** Write a decorator with settings, and know why chance belongs in it.

**Setup.** The file `~/python/tasks/t06.py`:

```python norun
"""Task 6: try again, politely."""


def retry(times, on, pause=0.5, longest=30, sleep=None):
    """A decorator with settings.

    Call the function at most `times` times, as long as it raises one of
    the exceptions in `on` (one class or a tuple). All others pass at
    once. After the last attempt, its exception passes. Wait between the
    attempts: before the second one a random time between 0 and `pause`,
    before the third one between 0 and 2 * pause, then 4 * pause and so
    on, but never more than `longest`. `sleep` is used for waiting. None
    means time.sleep. The function keeps its name and its documentation.
    """
```

**Your task.** Write `retry`. It is used like this: `@retry(5, on=(ConnectionError, TimeoutError))`.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 6
```

<details>
<summary>Show the solution</summary>

```python norun
import functools
import random
import time


def retry(times, on, pause=0.5, longest=30, sleep=None):
    sleep = sleep or time.sleep

    def decorator(function):
        @functools.wraps(function)
        def envelope(*args, **kwargs):
            for attempt in range(1, times):
                try:
                    return function(*args, **kwargs)
                except on:
                    sleep(random.uniform(0, min(longest, pause * 2 ** (attempt - 1))))
            return function(*args, **kwargs)  # the last attempt: its exception simply passes

        return envelope

    return decorator
```

**What the other person looks for:**

- **Three levels:** settings, function, call. `functools.wraps` keeps name and documentation.
- **The last attempt stands outside the loop.** So there is no pause after it, and its exception passes with the original traceback.
- **Only the exceptions in `on`.** A `TypeError` does not go away by repeating.
- **`sleep` can be exchanged,** so the test runs in milliseconds.

**They may ask next.** *May you put this around every function?* No, only if repeating does no harm. A payment needs a key against double execution. See [Try again, but politely](/programming/python/25-http-and-apis/#try-again-but-politely) and [When retrying kills](/programming/python/41-failure/#when-retrying-kills).

</details>

## 7. The end of a very long file

**Intermediate** · Files, bytes

**Goal.** Move around in a file instead of reading it.

**Setup.** The file `~/python/tasks/t07.py`:

```python norun
"""Task 7: the end of a very long file."""


def last_lines(path, n):
    """Return the last n lines as a list of texts, without the line
    breaks. Like `tail -n`.

    The file can have 100 GB, so do not read all of it. It is UTF-8.
    Characters that are broken are replaced. A last line without a line
    break counts, too.
    """
```

**A hint.** `file.seek(0, os.SEEK_END)` puts the finger at the end of the file and returns this position, which is the size in bytes.

**Your task.** Write `last_lines`. The check uses a file of 30 GB. (It consists almost entirely of a hole, and needs no space on the disk.)

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 7
```

<details>
<summary>Show the solution</summary>

```python norun
import os

BLOCK = 65_536


def last_lines(path, n):
    if n <= 0:
        return []
    with open(path, "rb") as file:
        position = file.seek(0, os.SEEK_END)
        blocks, breaks = [], 0
        while position > 0 and breaks <= n:
            size = min(BLOCK, position)
            position -= size
            file.seek(position)
            blocks.append(file.read(size))
            breaks += blocks[-1].count(b"\n")
    lines = b"".join(reversed(blocks)).split(b"\n")
    if lines[-1] == b"":
        lines.pop()  # the file ends with a line break
    return [line.decode("utf-8", errors="replace") for line in lines[-n:]]
```

**What the other person looks for:**

- **From the back, in blocks,** until enough line breaks have been seen. One more than `n`, since the last one may be the end of the last line.
- **Count and cut in bytes, decode at the very end.** A block can begin in the middle of a character. If you decode each block on its own, it breaks.
- **The blocks are collected in a list** and joined once. `data = block + data` would copy everything again each time.

**They may ask next.** *And `tail -f`?* Remember the position, look regularly for more, and notice when the file has been replaced (another inode) or has become smaller. See [The position: a finger in the book](/programming/python/09-files-and-paths/#the-position-a-finger-in-the-book).

</details>

## 8. Correct, and far too slow

**Intermediate** · Performance

**Goal.** See how the effort grows, and change the structure instead of details.

**Setup.** The file `~/python/tasks/t08.py`:

```python norun
"""Task 8: correct, and far too slow. Make it at least 50 times faster.
The result must remain the same.
"""


def report(orders, guests, blocked):
    """Return one line per guest with at least one order that counts, in
    the order of `guests`.

    orders: a list of (guest number, cents). guests: a list of (number,
    name), each number once. blocked: a list of guest numbers whose orders
    do not count.
    """
    text = ""
    for number, name in guests:
        total = 0
        count = 0
        for guest, cents in orders:
            if guest == number and guest not in blocked:
                total = total + cents
                count = count + 1
        if count > 0:
            text = text + name + ";" + str(count) + ";" + str(total) + "\n"
    return text
```

**Your task.** `report` gives the right result. With 100,000 orders, it takes several seconds, on our computer 7. Make it at least 50 times faster. (The check is already content with half a second.)

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 8
```

<details>
<summary>Show the solution</summary>

```python norun
def report(orders, guests, blocked):
    blocked = set(blocked)
    totals = {}
    for guest, cents in orders:
        if guest not in blocked:
            count, total = totals.get(guest, (0, 0))
            totals[guest] = count + 1, total + cents
    lines = []
    for number, name in guests:
        if number in totals:
            count, total = totals[number]
            lines.append(f"{name};{count};{total}\n")
    return "".join(lines)
```

**What the other person looks for:**

- **Before:** for each guest, all orders. That is 3,000 × 100,000 comparisons. In addition, for each order that fits, a search through the whole list of the blocked ones.
- **After:** go through the orders once, and collect into a dictionary. A set for the blocked ones. It took 0.02 seconds here.
- **The trap:** "count > 0", and not "total > 0". An order with 0 cents counts. That is why you keep the old version, and compare the results of both.

**They may ask next.** *How did you know where the time goes?* Measure with `python3 -m cProfile -s cumulative`, even if you see it at once. See [How does it grow?](/programming/python/34-performance/#how-does-it-grow).

</details>

## 9. Everybody asks for the same

**Advanced** · Threads, locks, caching

**Goal.** Build something that is right even if ten threads come at the same moment.

**Setup.** The file `~/python/tasks/t09.py`:

```python norun
"""Task 9: everybody asks for the same."""

import time


class Cache:
    """Remember the results of load(key) for `keep` seconds. Used by many
    threads.

    - If ten threads ask for the same missing key at the same time, load
      is called once, and all get the result.
    - A slow load for one key does not hold up the questions for others.
    - If load raises an exception, all who are waiting get it. It is not
      remembered: the next question tries again.
    """

    def __init__(self, load, keep, clock=time.monotonic):
        self.load, self.keep, self.clock = load, keep, clock

    def get(self, key):
        """Return the value."""
```

**Your task.** Write `Cache`. At the moment an entry expires, a hundred requests must not all run to the database.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 9
```

<details>
<summary>Show the solution</summary>

```python norun
import threading
import time
from concurrent.futures import Future


class Cache:
    def __init__(self, load, keep, clock=time.monotonic):
        self.load, self.keep, self.clock = load, keep, clock
        self.lock = threading.Lock()
        self.entries = {}  # key: (future, valid until). While loading, the end is None

    def get(self, key):
        with self.lock:
            future, end = self.entries.get(key, (None, 0))
            mine = future is None or (end is not None and self.clock() >= end)
            if mine:
                future = Future()
                self.entries[key] = future, None
        if mine:  # load without holding the lock
            try:
                value = self.load(key)
            except BaseException as error:
                with self.lock:
                    del self.entries[key]
                future.set_exception(error)
            else:
                with self.lock:
                    self.entries[key] = future, self.clock() + self.keep
                future.set_result(value)
        return future.result()
```

**What the other person looks for:**

- **The first one leaves a promise.** A `Future` is entered under the lock. Everyone who comes later finds it, and waits for its result.
- **The lock is not held while loading.** Otherwise, a slow key would stop all others.
- **Order after an error:** first remove the entry, then `set_exception`. The other way round, somebody who asks again immediately could still find the broken one.
- **`BaseException`**, since otherwise everybody would wait forever if the loading thread ends with `SystemExit`.

**They may ask next.** *What is missing for real use?* A limit for the number of entries. And the choice to return the old value while a new one is being loaded. See [Caches](/programming/python/48-load/#caches).

</details>

## 10. Five holes

**Advanced** · Security

**Goal.** Recognise at a glance what happens with values from outside.

**Setup.** The file `~/python/tasks/t10.py`:

```python norun
"""Task 10: five holes. Repair them, without changing what honest guests
see.
"""

import pickle
import sqlite3
import subprocess
from pathlib import Path


def find_guest(connection: sqlite3.Connection, name):
    """Return the numbers of all guests with this name."""
    return [row[0] for row in connection.execute(f"SELECT number FROM guests WHERE name = '{name}' ORDER BY number")]


def read_menu(directory, name):
    """Return the text of a menu from the directory, for example
    read_menu("/srv/menus", "monday.txt").

    Everything that is not in the directory raises a ValueError.
    """
    return (Path(directory) / name).read_text()


def count_lines(path):
    """Return the number of lines, with the program wc."""
    return int(subprocess.run(f"wc -l < {path}", shell=True, capture_output=True, text=True).stdout)


def load_basket(cookie: bytes):
    """Return the basket that the browser has sent back to us. It was made
    by save_basket. Anything else: ValueError.
    """
    return pickle.loads(cookie)


def save_basket(basket: dict) -> bytes:
    return pickle.dumps(basket)


def is_admin(token, right_token):
    """Is it the right token? If none is set (None or empty), nobody is an
    administrator.
    """
    return token == right_token
```

**Your task.** Five functions, five holes. For each one, say first what an attacker would enter, and only then repair it.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 10
```

<details>
<summary>Show the solution</summary>

```python norun
import hmac
import json
import sqlite3
import subprocess
from pathlib import Path


def find_guest(connection: sqlite3.Connection, name):
    return [row[0] for row in connection.execute("SELECT number FROM guests WHERE name = ? ORDER BY number", (name,))]


def read_menu(directory, name):
    base = Path(directory).resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise ValueError(f"{name!r} is not a menu")
    return path.read_text()


def count_lines(path):
    with open(path, "rb") as file:
        done = subprocess.run(["wc", "-l"], stdin=file, capture_output=True, text=True, check=True, timeout=60)
    return int(done.stdout)


def load_basket(cookie: bytes):
    try:
        basket = json.loads(cookie)
    except RecursionError as error:  # nested very deeply. All its other errors are ValueErrors
        raise ValueError("this is not a basket") from error
    if not isinstance(basket, dict) or not all(type(number) is int and number > 0 for number in basket.values()):
        raise ValueError("this is not a basket")
    return basket


def save_basket(basket: dict) -> bytes:
    return json.dumps(basket).encode()


def is_admin(token, right_token):
    if not token or not right_token:
        return False
    return hmac.compare_digest(token.encode(), right_token.encode())
```

**What the other person looks for:**

1. **SQL:** `x' OR '1'='1` returns all guests. A question mark in the SQL, and the value separately.
2. **Path:** `../secret.txt`, an absolute path, or a link. First `resolve()`, then `is_relative_to`. Comparing the texts with `startswith` would let `menus-secret` through.
3. **Shell:** a file with the name `a;rm -rf ~;`. No shell. The file is opened by Python itself, so not even a name such as `-l` can be taken for an option.
4. **Pickle:** loading executes foreign code. JSON only contains data. And even then: check the form, since `{"tea": -5}` is valid JSON too. A cookie of 200,000 times `[` ends in a `RecursionError`, which is not a `ValueError`, so it is translated. The guest can still change their basket. If they must not be able to, sign it with `hmac`.
5. **Token:** if none is set, `None == None` is true, and everybody is an administrator. And `==` stops at the first different character, which can be measured. `hmac.compare_digest` always takes the same time.

**They may ask next.** *Which of them does a tool find?* `ruff --select S` reports the f-string in SQL, the shell and pickle. It finds neither the path nor the empty token. See [Security](/programming/python/39-security/).

</details>

## 11. What first?

**Advanced** · Graphs

**Goal.** Recognise a well-known problem in a story.

**Setup.** The file `~/python/tasks/t11.py`:

```python norun
"""Task 11: what first?"""


class Circle(Exception):
    """The services need each other in a circle. `path` shows it, for
    example ["a", "b", "a"].
    """

    def __init__(self, path):
        super().__init__(" -> ".join(path))
        self.path = path


def waves(needs):
    """Return in which order services can be started, as a list of waves.

    `needs` is for example {"shop": ["db", "cache"], "cache": ["db"]}.
    Then the answer is [["db"], ["cache"], ["shop"]]. All services of one
    wave can be started at the same time, each one as early as possible.
    Each wave is sorted. A service that only appears on the right side
    needs nothing. With a circle, raise Circle. There can be 100,000
    services in a row.
    """
```

**Your task.** Write `waves`. It is about the order in which services are started, and just as well about packages, migrations or steps of a pipeline.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 11
```

<details>
<summary>Show the solution</summary>

```python norun
class Circle(Exception):
    def __init__(self, path):
        super().__init__(" -> ".join(path))
        self.path = path


def waves(needs):
    waiting = {name: set(others) for name, others in needs.items()}
    needed_by = {}
    for name, others in needs.items():
        for other in others:
            waiting.setdefault(other, set())
            needed_by.setdefault(other, []).append(name)

    result = []
    ready = sorted(name for name, others in waiting.items() if not others)
    while ready:
        result.append(ready)
        following = set()
        for done in ready:
            del waiting[done]
            for name in needed_by.get(done, []):
                if name in waiting:
                    waiting[name].discard(done)
                    if not waiting[name]:
                        following.add(name)
        ready = sorted(following)

    if waiting:  # everybody who is left waits for somebody who is left
        path, place = [min(waiting)], {}
        while path[-1] not in place:
            place[path[-1]] = len(path) - 1
            path.append(min(waiting[path[-1]]))
        raise Circle(path[place[path[-1]]:])
    return result
```

**What the other person looks for:**

- **Its name is topological sorting.** Take all that need nothing, remove them from the lists of the others, repeat.
- **The reverse list `needed_by`** makes it quick. Without it, you would go through everybody for each wave, and with 100,000 in a row, it would never end.
- **No recursion.** With 100,000 in a row, there would be a `RecursionError`.
- **A circle:** everybody who is left waits for somebody who is left. So just keep following one, and at some point somebody appears twice. The message shows the path, since "there is a circle" helps nobody. The way into the circle does not belong to it and is cut off. The dictionary `place` remembers who stands where. Searching in the list instead would take minutes with a circle of 100,000.

**They may ask next.** *Is there something ready-made?* Yes, `graphlib.TopologicalSorter` in the standard library, also with a list of the circle. In an interview: name it, and offer both. More in [the DSA course](/programming/dsa/).

</details>

## 12. After the power cut

**Advanced** · Durability, binary files

**Goal.** Store data so that "saved" really means saved.

**Setup.** The file `~/python/tasks/t12.py`:

```python norun
"""Task 12: after the power cut."""


class Store:
    """A small database for texts, in a single file. After `set` has
    returned, the value survives any crash.

    - A crash in the middle of `set` can leave half an entry at the end.
      It is removed when opening.
    - Damage in the middle of the file is not hidden: opening raises
      ValueError.
    - Keys and values can contain any characters, also line breaks.
    - compact() makes the file small again: only the current values. A
      crash during this must not lose anything.
    """

    def __init__(self, path):
        self.path = path

    def get(self, key):
        """Return the value, or None."""

    def set(self, key, value):
        """Save a value. None deletes the key."""

    def compact(self):
        """Rewrite the file with the current values only."""

    def close(self):
        """Release the file."""
```

**Your task.** Write `Store`. The check cuts off the last entry at every single position, changes a bit in the middle, and shoots the program down twelve times with `kill -9`.

**How to check.**

```bash norun
python3 ~/learn/labs/programming/python/96-interview-tasks/check.py ~/python/tasks 12
```

<details>
<summary>Show the solution</summary>

```python norun
import json
import os
import zlib
from pathlib import Path


def pack(key, value):
    """One entry is one line: a checksum, and JSON, in which a line break is written as \\n."""
    data = json.dumps([key, value]).encode()
    return b"%08x %s\n" % (zlib.crc32(data), data)


class Store:
    def __init__(self, path):
        self.path, self.values = Path(path), {}
        self.path.with_name(self.path.name + ".new").unlink(missing_ok=True)
        self.file = open(self.path, "a+b")
        self.sync_directory()  # the file may be new
        self.file.seek(0)
        good = 0
        for line in self.file:
            if not line.endswith(b"\n"):
                self.file.truncate(good)  # nobody was told that this was stored
                break
            checksum, _, data = line.rstrip(b"\n").partition(b" ")
            if checksum != b"%08x" % zlib.crc32(data):
                self.file.close()
                raise ValueError(f"{self.path}: damaged at position {good}")
            self.apply(*json.loads(data))
            good += len(line)

    def sync_directory(self):
        """Make sure that the name of the file survives a power failure, too."""
        directory = os.open(self.path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)

    def apply(self, key, value):
        if value is None:
            self.values.pop(key, None)
        else:
            self.values[key] = value

    def get(self, key):
        return self.values.get(key)

    def set(self, key, value):
        self.file.write(pack(key, value))
        self.file.flush()
        os.fsync(self.file.fileno())
        self.apply(key, value)

    def compact(self):
        new = self.path.with_name(self.path.name + ".new")
        with open(new, "wb") as file:
            for key, value in self.values.items():
                file.write(pack(key, value))
            file.flush()
            os.fsync(file.fileno())
        os.replace(new, self.path)
        self.file.close()
        self.file = open(self.path, "a+b")  # at once: the old file has no name any more
        self.sync_directory()

    def close(self):
        self.file.close()
```

**What the other person looks for:**

- **Append, `flush`, `fsync`, and only then return.** `flush` only hands the data to the operating system.
- **Half a line at the end is not damage.** Nobody was told that it was stored. It has to be cut off, though, not just ignored: otherwise the next entry would be attached to it.
- **A whole line with a wrong checksum is damage.** Then an honest error is better than silently missing data.
- **`compact` works next to the old file,** and exchanges it in one step. A left-over `.new` is deleted when opening. After the exchange, the new file is opened at once. If something failed in between, each later `set` would write into a file without a name, and everything would be lost at the end.
- **The directory needs `fsync` too.** The name of a file is stored in its directory, not in the file. Without it, a new file can be missing as a whole after a power failure.
- **JSON makes one line out of everything,** also out of a line break.

**They may ask next.** *What is still missing?* A lock, so that two programs do not open the same file (`fcntl.flock`). And group commits for speed. `kill -9` also does not test a real power failure: the operating system survives, and so does what was not yet on the disk. You find the large version in [the job system](/programming/python/53-project-job-system/).

</details>

## 13. The certificates

**Advanced** · Planning a tool

**Goal.** Think aloud through a tool, from the wish to the operation. No code.

**Setup.** Paper, or an empty page.

**Your task.** "We have 500 addresses with certificates. Twice this year, one has expired, and nobody noticed. Build something." You have 15 minutes. First ask questions, then explain your plan: what does it look like, what can go wrong, how does it get into operation, and how do you notice that it no longer works?

**How to check.** Compare with the list in the solution. Give yourself a point for each item that you said on your own. 8 of 12 is a very good result.

<details>
<summary>Show the solution</summary>

**Questions first:**

1. Where does the list of the 500 addresses come from, and who keeps it up to date? The two that expired were perhaps not on any list.
2. Who has to know about it, and how long do they need for a new certificate? This decides whether you warn 7 or 30 days before.

**The plan:**

3. A small Python program that runs once a day. It is not a service, there is nothing to keep open.
4. For each address: connect, fetch the certificate, read the end date. This is one function that always returns a result, also in the case of an error.
5. 50 threads, and a time limit per address and for the whole. 500 addresses at 5 seconds each would be 42 minutes one after another.
6. The date is only one of the checks. The name must fit, and the chain must be complete. An expired certificate must not prevent you from *reading* it.
7. The decision "good, soon, bad" is separate from the network, so it can be tested without it.

**The operation:**

8. "Not reachable" is a result of its own, not "good". Repeat once before you report it.
9. One message for all together, sorted by urgency, to the people responsible. Not 40 single ones, and not every day the same.
10. The numbers also go to the monitoring that already exists. Maybe that can already do it: the *blackbox exporter* of Prometheus measures exactly this. Buying or taking over is a good answer.
11. A sign of life after each run. If the tool itself is dead, that looks like "all good".

**And the best sentence:**

12. "The real solution is that certificates are renewed automatically. The tool then only checks whether that has worked."

**What the other person looks for:** whether you ask before you build, whether you think about failure, and whether you find the simple way. This is project 2, the [backup checker](/programming/python/50-project-backup-checker/), with a different subject.

</details>

## After the tasks

Were some of them too difficult? That is the use of them. Note the topic, open the lesson, and try again in a week, from the empty file. The second time, it goes three times as fast, and the third time, you can explain it to somebody.

```next
"When can you start?" asks Lena's cousin. You did not finish number twelve. She did not mind. You had said aloud what was missing, and how you would find it.
Keep one page within reach for the first weeks: all the lines that nobody knows by heart.
/programming/python/99-cheat-sheet/ | Python cheat sheet
```
