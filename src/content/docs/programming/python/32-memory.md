---
title: Objects and memory
description: What a Python object really is, how reference counting and the garbage collector clean up, what things weigh, and how to find a memory leak in a running service.
sidebar:
  label: Objects and memory
  order: 32
---

*Tested with Python 3.14.6 on Linux (x86-64). Sizes in bytes differ a little between versions. Time: about 90 minutes with the lab.*

```story
Every Sunday at about four in the morning, the web shop stops. Kubernetes writes one word: `OOMKilled`. Out of memory. It starts the shop again, and until the next Sunday, everything is fine.
"Then we give it more memory," says Sam. Now it stops every second Sunday.
On Monday, the shop needs 90 megabytes. On Saturday, 900. Nobody has written `memory = memory + more`. So who is keeping all this?
```

```guess
? You delete a variable with `del big_list`. What does `del` delete?
- The list
+ The name `big_list`
- Nothing, it only marks it
! `del` takes away the name. The list itself disappears only when no name and no other object points to it any more. If a cache still knows it, it stays, for weeks if necessary.
```

## The basics first

### Names are labels

In many books, a variable is a box with something in it. In Python, that picture leads you astray. Better: the object stands on the shelf, and a name is a **label** that is tied to it with a string.

```python title="labels.py"
order = ["latte", "tea"]
bill = order
bill.append("cake")
print(order)
print("the same object:", bill is order)

copy = list(order)
print("equal:", copy == order, "- the same:", copy is order)
```

```text
['latte', 'tea', 'cake']
the same object: True
equal: True - the same: False
```

`bill = order` does not copy anything. It ties a second label to the same list. `is` asks: "Is it the same object?", and `==` asks: "Is the content equal?"

### Counting the strings

When may Python clear away an object? When no string leads to it any more. So each object has a counter:

```python title="counting.py"
import sys


class Cup:
    def __del__(self):
        print("the cup is washed")


cup = Cup()
mine = cup
print("strings:", sys.getrefcount(cup) - 1)
del cup
print("one label is gone")
del mine
print("end of the program")
```

```text
strings: 2
one label is gone
the cup is washed
end of the program
```

1. Two labels, so the counter is 2. (`getrefcount` gives one more, since its own parameter is also a string for a moment. That is why there is `- 1`. Take the number only as a hint. Inside of a function, Python 3.14 often lends out a label without counting it, and then it is one less. And for `None` or small numbers, you get a huge fixed number, since they are never cleared away.)
2. `del cup` makes it 1. Nothing happens to the object.
3. `del mine` makes it 0. The object is cleared away **at once**, still before the next line.

This is called **reference counting**. `__del__` runs when the object is cleared away. We only use it here to make it visible.

```scene
title Who still holds the list?
n1 letter 0,0 "name order" "in main"
n2 letter 0,1.2 "cache" "a dictionary"
o box 60,0.6 "the list" "count 2"
g shield 100,0.6 "memory" "free again?"
step Two strings lead to the list: a name, and an entry in the cache. | n1>o blue ; n2>o blue | hi o
step The function ends. The name order disappears, and the count falls to 1. | n2>o blue | hi n2,o
step The list stays where it is. The cache still holds it. For the computer, this is not a mistake. | n2>o red | hi n2
step Only when the entry is removed, does the count fall to 0. The memory is free at once. | o>g "free" green | hi g
```

### So what is a leak?

In Python, memory is not "forgotten", as in C. A **leak** is something that you do not need any more, but that somebody still holds. Almost always, it is one of these:

```cards
db | A cache without a limit | A global dictionary that only grows. The most frequent case by far
list | A list as a diary | A list that is only appended to, in a service that runs for months
bell | A forgotten registration | An object has registered for messages, and never logged off
clock | A never-ending task | A thread or a task that waits forever, and holds its local variables
```

:::tip[First visit?]
Read "What does it weigh?" and "Find a leak", then do the lab. The garbage collector and the allocator are for the second visit.
:::

## Why this matters

`functools.cache` in front of a function is one word, and makes it fast. In a service of a payment company, it stood in front of a function whose argument was a customer number. The service ran for years, with 200 customers. Then a big partner brought 4 million.

The cache kept each answer forever. The service grew by 2 gigabytes a day. For three weeks, the team moved the limit up. The repair was `lru_cache(maxsize=10_000)`.

## Objectives

After this page you can:

- explain names, objects, identity and reference counts
- say when an object is cleared away, and when it is not
- explain cycles, and what the garbage collector does
- estimate what data weighs, and make it smaller
- find a leak with `tracemalloc`
- explain why memory does not always go back to the operating system

## Prerequisites

- [Classes](/programming/python/13-classes/), [Data model](/programming/python/14-data-model/), [Generators](/programming/python/12-generators/)
- Memory of a process (RSS) from the [Linux](/linux/) pages

## Mental model

```mermaid
flowchart LR
  subgraph N["names and containers"]
    A["name in a function"]
    B["entry in a dict"]
    C["attribute of an object"]
  end
  A --> O["object:<br/>type, count, value"]
  B --> O
  C --> O
  O -->|"count 0"| F["memory of Python<br/>(to be used again)"]
  F -.->|"only whole empty blocks"| S["operating system"]
```

Three layers: your objects, the store that Python manages, and the memory that the operating system sees. In your monitoring, you see only the last one.

## In depth

### What is in an object?

**Everything** in Python is an object: numbers, texts, functions, classes, modules. In memory, each one begins with the same two fields: the **counter**, and a pointer to its **type**. After that comes the content. This is why even the number 1 needs 28 bytes, instead of 4 or 8 as in C.

`id(thing)` gives the address in memory. It is unique only as long as the object lives. After that, somebody else can get the same address.

Python keeps some objects forever, and uses them again and again: `None`, `True`, `False`, the small whole numbers from -5 to 256, and many short texts from the source code. So `a is b` can be true "by chance". The rule from it: **`is` only for `None`**, and for other things that exist exactly once. For values, always `==`. Python itself warns if you write `x is "done"`: `SyntaxWarning: "is" with 'str' literal. Did you mean "=="?`

You can also use this sharing on purpose. If a program keeps a million log lines, and each one contains one of twenty server names, then a million texts lie in memory. `sys.intern(name)` gives back the same object for the same text every time, so only twenty are left.

### What does it weigh?

```python title="weigh.py"
import sys

for thing in [1, 10**30, 1.5, "", "a", "a" * 100, "é" * 100, "🍰" * 100, None, (), [], [0] * 100, {}, set()]:
    print(f"{type(thing).__name__:<9}{str(thing)[:12]:<14}{sys.getsizeof(thing):>6}")
```

```text title="Example run"
int      1                 28
int      100000000000      40
float    1.5               24
str                        41
str      a                 42
str      aaaaaaaaaaaa     141
str      éééééééééééé     157
str      🍰🍰🍰🍰🍰🍰🍰🍰🍰🍰🍰🍰     460
NoneType None              16
tuple    ()                48
list     []                56
list     [0, 0, 0, 0,     856
dict     {}                64
set      set()            216
```

The columns are the type, the first 12 characters of the value, and the bytes. So the second line is not a hundred thousand million, but the beginning of a one with 30 zeros.

- `getsizeof` weighs only the object itself, **not what it points to**. A list consists of 56 bytes and 8 bytes per entry, namely the addresses. The entries weigh extra.
- Texts use 1, 2 or 4 bytes per character, depending on the "widest" character in it. A single 🍰 makes the whole text four times as heavy.
- An empty dictionary is 64 bytes, but the first entry makes it much more.

A list that grows gets more space than it needs now, so that not every `append` has to move everything. This is why it is a little larger than its content.

### A million of the same kind

```python title="million.py"
import tracemalloc
from array import array
from dataclasses import dataclass


@dataclass
class Sale:
    till: int
    cents: int


@dataclass(slots=True)
class SlimSale:
    till: int
    cents: int


def weigh(name, build):
    tracemalloc.start()
    things = build()
    size, _peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"{name:<18}{size / 200_000:>6.0f} bytes each")
    return len(things)


numbers = range(200_000)
weigh("dictionary", lambda: [{"till": n, "cents": 390} for n in numbers])
weigh("dataclass", lambda: [Sale(n, 390) for n in numbers])
weigh("with slots", lambda: [SlimSale(n, 390) for n in numbers])
weigh("tuple", lambda: [(n, 390) for n in numbers])
weigh("two arrays", lambda: [array("q", numbers), array("q", [390]) * len(numbers)])
```

```text title="Example run"
dictionary           224 bytes each
dataclass            128 bytes each
with slots            88 bytes each
tuple                104 bytes each
two arrays            16 bytes each
```

- `slots=True` tells Python that there will be no other attributes. Then no dictionary has to be prepared for them. **This is only true if all classes in the family join in.** If the parent or the child is written without slots, the dictionary is back, and with it most of the weight. So also write `slots=True` at every child class, and in a normal class without attributes of its own, `__slots__ = ()`.
- An `array` stores the bare numbers one behind the other, `"q"` stands for 8 bytes with a sign. No object, no counter. NumPy and Polars do the same.
- **The best saving is not to collect them at all.** A [generator](/programming/python/12-generators/) needs only one sale at a time.

### Rings: the garbage collector

Counting has a gap. If two objects hold **each other**, neither of them ever reaches 0:

```scene
title Two that hold each other
n letter 0,0.8 "names a, b" "in the program"
a box 50,0 "table A" "count 2"
b box 50,1.6 "table B" "count 2"
g eye 100,0.8 "collector" "looks now and then"
step Each table is held by a name, and by the other table. Both have the count 2. | n>a blue ; n>b blue ; a>b orange ; b>a orange | hi a,b
step The names are gone. The count falls to 1, not to 0. Nobody can reach them any more, but they stay. | a>b orange ; b>a orange | hi a,b
step The collector comes, and asks: is there a string from outside to this group? | g>a "?" purple ; g>b "?" purple | hi g
step There is none. The two only hold each other. So both are cleared away. | | hi g
```

```python title="ring.py"
import gc


class Table:
    def __init__(self, name):
        self.name = name
        self.guest = None

    def __del__(self):
        print("cleared:", self.name)


gc.disable()
a, b = Table("A"), Table("B")
a.guest, b.guest = b, a
del a, b
print("no label any more, but still there")
print("found by the collector:", gc.collect() >= 2)
gc.enable()
```

```text
no label any more, but still there
cleared: A
cleared: B
found by the collector: True
```

For such rings, there is a second cleaner, the **garbage collector** (GC). From time to time, it looks at all containers, and searches for groups that are held only by themselves.

It works in three **generations**: new objects are looked at often, those that have survived two rounds only rarely. The idea behind it: most objects die young. `gc.get_threshold()` shows when it starts. The first number is the number of new containers after which the youngest generation is checked.

**When do you have to think about it?** Rarely:

- The GC stops your program for a moment, usually for less than a millisecond, with many millions of objects for much longer. Large web services sometimes call `gc.freeze()` after the start: it takes everything that has been loaded so far out of the search.
- If you suspect that a service is slow because of these pauses, measure them. `gc.callbacks` is a list. Every function in it is called at the start and at the end of each round, with `"start"` or `"stop"` and a dictionary that contains the generation. Write down the times, and compare them with your slow requests. If they fit together, `gc.set_threshold(50_000)` makes the rounds rarer, at the price of more garbage in between.
- Some programs switch the collector off for a moment, with `gc.disable()`. Whoever does this first asks with `gc.isenabled()`, and restores the old state in a `finally`.
- If your memory falls after `gc.collect()`, you have rings. Typical: child objects that know their parents, and stored exceptions, since these hold the whole call stack with all local variables.

Python 3.14 first came with a new collector, which worked in small steps. In real services, it needed too much memory, and since 3.14.5, the old one is back. A good example of the fact that measurements in the laboratory do not replace production.

### Weak references

Sometimes you want to know something without holding it. For this, there are strings that do not count:

```python title="weak.py"
import weakref


class Photo:
    def __init__(self, name):
        self.name = name


known = weakref.WeakValueDictionary()
photo = Photo("receipt.jpg")
known["receipt.jpg"] = photo
print(list(known))
del photo
print(list(known))
```

```text
['receipt.jpg']
[]
```

For a single object, there is `weakref.ref`. You call it to look whether the object is still there:

```python title="weak_one.py"
import weakref


class Photo:
    pass


photo = Photo()
seen = weakref.ref(photo)
print(seen() is photo)
del photo
print(seen())

try:
    weakref.ref([1, 2])
except TypeError as error:
    print(error)
```

```text
True
None
cannot create weak reference to 'list' object
```

The last line shows a limit: plain lists, dictionaries, tuples, numbers and texts cannot be held weakly. Objects of your own classes can.

When the last real label is gone, the entry disappears by itself. This is right for lists such as "all objects that are open at the moment". For a cache whose purpose is to **keep** things, it is not suitable. There, you need a limit.

### Caches with a limit

```python title="limits.py"
from functools import lru_cache


@lru_cache(maxsize=2)
def price(product):
    print("loading", product)
    return len(product) * 100


for product in ["tea", "latte", "tea", "mocha", "tea", "latte"]:
    price(product)
print(price.cache_info())
```

```text
loading tea
loading latte
loading mocha
loading latte
CacheInfo(hits=2, misses=4, maxsize=2, currsize=2)
```

**LRU** means *least recently used*: if it is full, whatever was not used for the longest time goes. Look at the course of events: `mocha` pushes out `latte`, because `tea` was used in between. So `latte` must be loaded again at the end. `hits` and `misses` belong in your monitoring: a cache that is never hit costs only memory.

Watch out with methods: `@lru_cache` on a method keeps `self` as a part of the key. So the object stays as long as the cache does.

### Find a leak

`tracemalloc` writes down for every piece of memory in which line it was requested. Two photos of it, and the difference tells you who has grown:

```python title="find_leak.py"
import tracemalloc

seen = {}


def render(order):
    page = f"<html>order {order}</html>" * 20
    seen[order] = page
    return len(page)


tracemalloc.start()
for order in range(100):
    render(order)
before = tracemalloc.take_snapshot()
for order in range(100, 2100):
    render(order)
after = tracemalloc.take_snapshot()

for change in after.compare_to(before, "lineno")[:2]:
    place = change.traceback[0]
    print(f"line {place.lineno}: {change.size_diff / 1024:+.0f} KiB in {change.count_diff:+} pieces")
```

```text title="Example run"
line 7: +961 KiB in +2000 pieces
line 8: +68 KiB in +0 pieces
```

1. First let it run for a while. Imports and first caches are not a leak.
2. Then take the first photo, work, take the second one. In each `change`, `size_diff` is the difference in bytes, `count_diff` the difference in pieces, and `traceback[0]` the place, with `filename` and `lineno`. In a real service with many files, print the `filename` as well. The `+` in the format makes Python write the sign also for positive numbers.
3. `compare_to(before, "lineno")` sorts by the size of the change. Line 7 has created 2,000 texts that are all still there. 2,000 orders, 2,000 pieces: **that is the pattern of a leak.** Line 8 is the dictionary `seen` itself. It is still one single piece, so `+0`, but it had to become larger for the 2,000 new entries. With `"traceback"` instead of `"lineno"`, and `tracemalloc.start(10)`, you see the whole way there.

The line tells you where it was **created**. Who is **holding** it? Ask the garbage collector:

```python title="who_holds.py"
import gc

from find_leak import seen

page = seen[2000]
for holder in gc.get_referrers(page):
    if holder is not globals():
        print(type(holder).__name__, len(holder), "the dictionary seen:", holder is seen)
```

```bash hidden
python3 who_holds.py | tail -1
```

```text title="Example run, the last line"
dict 2100 the dictionary seen: True
```

`gc.get_referrers(page)` returns all containers in which `page` stands. One of them is always `globals()`, the dictionary with all names of this file, since we have just given it the name `page` here. We leave this one out.

In a running service:

- `tracemalloc` costs memory and time, often a quarter or more. Switch it on for one copy only, with `PYTHONTRACEMALLOC=1`, or by a signal.
- **memray** is a tool that you can attach to a running process, and it also sees the memory of C libraries. `tracemalloc` does not see that.
- Count your own things, and put them into the monitoring: length of the caches, of the queues, number of tasks. A curve that only rises is a leak, long before the memory is full.

### "I have deleted it, and nothing becomes free"

```python title="rss.py"
def rss():
    """Return the memory of this process in MiB, as the operating system sees it."""
    with open("/proc/self/status") as file:
        kib = next(int(line.split()[1]) for line in file if line.startswith("VmRSS"))
    return f"{kib / 1024:.0f} MiB"


print("start:              ", rss())
things = [str(number) * 5 for number in range(2_000_000)]
print("two million texts:  ", rss())
keep = things[::1000]
del things
print("only 2,000 are left:", rss())
del keep
print("nothing is left:    ", rss())
```

```text title="Example run"
start:               12 MiB
two million texts:   180 MiB
only 2,000 are left: 165 MiB
nothing is left:     13 MiB
```

Python gets memory from the operating system in large blocks, divides them itself, and gives back only blocks that are **completely** empty. If a single small text is left in a block, it stays. 2,000 texts out of 2 million, well distributed, hold nearly everything.

This is only so for small things, up to 512 bytes. For anything larger, such as a text of several megabytes, Python asks separately, and it goes back at once.

This is not a leak: the free places in the blocks are used again for new objects. The curve rises once, and then stays. A **leak** rises again and again. What helps against high peaks: do not have everything in memory at the same time, or do the heavy work in a separate [process](/programming/python/29-processes/) that ends afterwards. If a process ends, everything goes back, always.

### Do not rely on `__del__`

It runs when the counter falls to 0. With rings, this happens at some time, at the end of the program perhaps not at all, and other implementations of Python do it differently. So for files, connections and locks: always `with`.

And if somebody forgets the `with`? For a safety net, `weakref.finalize` is better than `__del__`:

```python title="safety_net.py"
import weakref


def give_back(number):
    print("connection", number, "given back")


class Connection:
    def __init__(self, number):
        self.close = weakref.finalize(self, give_back, number)


first, second, third = Connection(1), Connection(2), Connection(3)
first.close()
first.close()
del second
print("end of the program")
```

```text
connection 1 given back
connection 2 given back
end of the program
connection 3 given back
```

1. `weakref.finalize(object, function, arguments...)` calls the function **once**: when you call it yourself, when the object is cleared away, or at the latest at the normal end of the program. A second call does nothing.
2. The function and its arguments must **not** contain the object itself. So hand over the number, and not `self`, and never `self.some_method`. Otherwise this very net holds the object, and it is never cleared away.

```fact
A counter that everybody changes is expensive.
Even to look at `None`, Python used to increase its counter and decrease it again, thousands of millions of times a day, worldwide. Since version 3.12, `None`, small numbers and some others are "immortal": their counter never changes. This was also a condition for a Python without the GIL, because with several threads, all of them would have been queuing for the counter of `None`.
```

## Worked example

**Problem:** the web shop from the beginning. 90 megabytes on Monday, 900 on Saturday.

1. **Leak, or only a peak?** The curve in the monitoring rises evenly, also at night. A leak.
2. **What grows with it?** Not the time, but the number of requests. So something is kept per request.
3. **Reproduce it in small:** call the handler 1,000 times, and measure the memory per call. In a healthy program, this is about 0.

```python title="shop.py"
import time
import tracemalloc


class Shop:
    def __init__(self):
        self.recent = []

    def handle(self, request):
        started = time.monotonic()
        answer = {"id": request, "body": f"order {request} " * 50}
        self.recent.append((started, answer))
        return answer["id"]


def growth(action, runs=1000):
    """Return how many bytes are left behind by each call."""
    for number in range(runs):
        action(number)
    tracemalloc.start()
    for number in range(runs):
        action(number)
    size, _peak = tracemalloc.get_traced_memory()
    top = tracemalloc.take_snapshot().statistics("lineno")[0]
    tracemalloc.stop()
    return size // runs, top.traceback[0].lineno


if __name__ == "__main__":
    shop = Shop()
    each, line = growth(shop.handle)
    print(f"{each} bytes stay after each request, most of them from line {line}")
```

```text title="Example run"
847 bytes stay after each request, most of them from line 11
```

4. **The line:** the answers. Who holds them? `self.recent`, which somebody built in for a page with "the last requests", which nobody has been using since the summer.
5. **The repair:** `collections.deque(maxlen=100)` instead of a list. It throws away the oldest entry by itself.
6. **The test, so that it does not come back:** `assert growth(shop.handle, runs=10_000)[0] < 50`. A leak is a bug like any other, so it gets a test. Why 10,000 runs? The repaired shop still keeps the **last 100** answers. Divided by 1,000 calls, they look like 50 to 90 bytes per call, although nothing grows. Divided by 10,000, only a few bytes are left. The leak, however, stays at 847, no matter how often you call.

At about 850 bytes per request, how many does it take for 800 megabytes? About a million, so 160,000 a day, on six days. This fits, so we have found the whole leak, and not only a part of it. **Always do this calculation.**

## Demo lab

Files are in
[`labs/programming/python/32-memory`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/32-memory).

Write `memory.py`, your own toolbox against leaks:

1. `class BoundedCache` with `BoundedCache(size)`, `get(key, default=None)`, `put(key, value)` and `len(cache)`. If it is full, `put` removes the entry that was not used for the longest time. `get` and `put` both count as "used".
2. `deep_size(thing)` returns the bytes of an object together with everything in it: lists, tuples, sets, dictionaries (keys and values), and the attributes of objects, with and without `slots`.
3. Each object counts only once, even if it appears several times. Rings do not lead to an endless loop.
4. `growth(action, runs=1000)` returns the bytes that stay after each call of `action()`, as a number. First, it lets `action` run `runs` times without measuring.
5. `python3 check.py ~/python/memory.py`. Expected: `8 of 8 correct`.

Hints: a dictionary remembers the order in which entries were added, and `next(iter(d))` is the oldest key. Remember visited objects by `id(...)`. Attributes stand in `vars(thing)`, and the names of slots in `__slots__` of the class. Each class only names its **own** slots there, so look at all classes in `type(thing).__mro__`. `cls.__dict__.get("__slots__", ())` gives the ones of a single class.

<details>
<summary>Solution</summary>

```python title="memory.py" norun
import sys
import tracemalloc


class BoundedCache:
    """Keep at most `size` entries, and drop the one that was not used for the longest time."""

    def __init__(self, size):
        self._size = size
        self._entries = {}

    def __len__(self):
        return len(self._entries)

    def get(self, key, default=None):
        if key not in self._entries:
            return default
        value = self._entries.pop(key)
        self._entries[key] = value
        return value

    def put(self, key, value):
        self._entries.pop(key, None)
        self._entries[key] = value
        if len(self._entries) > self._size:
            del self._entries[next(iter(self._entries))]


def parts(thing):
    """Return the objects that an object points to."""
    if isinstance(thing, dict):
        return [*thing.keys(), *thing.values()]
    if isinstance(thing, (list, tuple, set, frozenset)):
        return list(thing)
    found = []
    if hasattr(thing, "__dict__"):
        found.append(vars(thing))
    for cls in type(thing).__mro__:
        slots = cls.__dict__.get("__slots__", ())
        for name in (slots,) if isinstance(slots, str) else slots:
            if hasattr(thing, name):
                found.append(getattr(thing, name))
    return found


def deep_size(thing):
    """Return the size of an object with everything in it. Each object counts once."""
    seen, total, waiting = set(), 0, [thing]
    while waiting:
        current = waiting.pop()
        if id(current) in seen or isinstance(current, type):
            continue
        seen.add(id(current))
        total += sys.getsizeof(current)
        waiting.extend(parts(current))
    return total


def growth(action, runs=1000):
    """Return the bytes that are left behind by each call."""
    for _ in range(runs):
        action()
    tracemalloc.start()
    try:
        for _ in range(runs):
            action()
        size, _peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return size / runs
```

Taking an entry out and putting it in again moves it to the end. So the oldest one always stands at the beginning. `deep_size` uses a list of things that are still to be visited instead of recursion, so a very deeply nested structure does not break it. How this works is explained in the course on [algorithms](/programming/dsa/).

</details>

## Exercises

**Recall**

1. What does `b = a` do if `a` is a list?
2. When does reference counting clear an object away, and in which case does it fail?
3. What does `sys.getsizeof([big_text])` not count?

**Apply**

4. A service keeps the last 500 errors for a page. Which type do you use?
5. A list contains 5 million measured values as `float`. How much memory does it need, roughly? What would you take instead?
6. Write a test that fails if `parse_line` leaves more than 100 bytes behind per call.

**Troubleshoot**

7. The memory of a service rises for an hour after the start, and then stays the same for weeks. Is this a leak?
8. After an exception was saved in `self.last_error`, a 200 megabyte table stays in memory. What is the connection?
9. `tracemalloc` shows 50 MiB, and the operating system shows 900. Where can the rest be?

**Design**

10. A colleague wants to restart the service every night, "then the leak does not matter". What do you say?
11. A program reads a file with 20 million lines, and must find the 10 largest amounts. How do you do it with a constant amount of memory?
12. Which three curves do you put into the monitoring to notice leaks early?

<details>
<summary>Solutions</summary>

1. It ties a second name to the same list. Nothing is copied.
2. At once, when the last reference is gone. It fails with rings. For them, there is the garbage collector.
3. The text. It counts only the list with the address of the text.
4. `collections.deque(maxlen=500)`.
5. 8 bytes for the address and 24 for the object, so 32 × 5 million = 160 megabytes. As `array("d")`, or in NumPy, 40.
6. ```python norun
   def test_no_leak():
       assert growth(lambda: parse_line("station;2026-12-01;390")) < 100
   ```

7. No. Caches are filling up, and reach their limit. A leak would go on rising.
8. An exception has a traceback, and that holds the call stack with all local variables. One of them was the table. Save only the text: `str(error)` or a formatted traceback.
9. In C libraries, which request memory themselves, in free places of Python's blocks after a peak, in the imported modules, and in memory of threads.
10. As a first aid at night, it is fine. But it hides the reason, and with twice the traffic, a day is no longer enough. Look for it at the same time, and write down the date by which the restart must go.
11. Read line by line with a generator, and keep only ten: `heapq.nlargest(10, amounts)`.
12. RSS of the process, the size of each cache and each queue, and the number of open tasks, threads or connections.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory is a small part of the web shop. It simulates 3,000 visits, and prints what is left in memory at the end:

```python title="broken.py" norun
import tracemalloc
from functools import cache

listeners = []


class Basket:
    def __init__(self, visitor):
        self.visitor = visitor
        self.notes = "x" * 1000
        listeners.append(self.price_changed)

    def price_changed(self, product):
        self.notes = f"new price for {product}"

    def close(self):
        pass


@cache
def greeting(visitor):
    return f"Hello, visitor {visitor}! " * 20


def visit(visitor):
    basket = Basket(visitor)
    text = greeting(visitor)
    basket.close()
    return len(text)


for visitor in range(100):
    visit(visitor)
tracemalloc.start()
for visitor in range(100, 3100):
    visit(visitor)
kib = tracemalloc.get_traced_memory()[0] / 1024
print(f"left behind by 3,000 visits: {kib:.0f} KiB")
```

**What Lena reports:** "Each basket is closed properly. I have checked it. And still, it grows."

After the repair, less than 100 KiB should be left. `greeting` should still have a cache, and `price_changed` should still be called for open baskets.

<details>
<summary>Solution</summary>

There are two leaks. `tracemalloc` shows both lines, if you print `take_snapshot().statistics("lineno")[:3]`.

1. **The registration.** `listeners` holds a method of each basket, and a method holds its object. In `close`, log off again: `listeners.remove(self.price_changed)`. Even better is a `with` for the basket, so that nobody can forget `close`. A `weakref.WeakMethod` would be the way if you cannot rely on it.
2. **The cache without a limit.** There is an entry for each visitor, forever. `@lru_cache(maxsize=100)`. Or without a cache, since joining a text is no work at all.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `del name` do?
- It deletes the object
+ It removes the name, and the count of the object falls by one
- It calls the garbage collector
! Only at 0 does the object disappear.

? For which value is a comparison with `is` right?
- `1000`
- `"station"`
+ `None`
! It exists exactly once.

? Two objects hold each other, and nobody else holds them. Who clears them away?
- Reference counting
+ The garbage collector
- Nobody
! It searches for groups that are held only by themselves.

? Type the module of the standard library that shows in which line memory was requested.
= tracemalloc
! Two snapshots, and then `compare_to`.

? What is the most frequent memory leak in Python services?
- An error in the garbage collector
+ A cache or a list that only grows
- Texts that are too long
! Something is held although nobody needs it.

? What does `sys.getsizeof(my_list)` count?
+ The list with the addresses of its entries
- The list with everything in it
- The memory of the whole process
! The entries weigh extra.

? A million small objects of a dataclass need too much memory. What helps with one word?
- `frozen=True`
+ `slots=True`
- `order=True`
! No room for further attributes has to be kept.

? The memory rises during a large calculation, and stays high afterwards, but does not rise any more. What is it?
- A leak
+ Free places in Python's blocks, which will be used again
- A mistake in the operating system
! Only completely empty blocks are given back.

? What does `lru_cache(maxsize=100)` do with entry 101?
- It raises an exception
- It does not save it
+ It removes the one that was not used for the longest time
! LRU: least recently used.

? Where should the closing of a file stand?
- In `__del__`
+ In a `with` block
- After `gc.collect()`
! It is not certain when, and whether, `__del__` runs.
```

## Common mistakes

- **`@cache` in a service** whose arguments never repeat. Always set a limit.
- **`gc.collect()` in a loop** as a remedy. It costs time, and does not find what a cache is holding.
- **Watching only the total memory.** Then you see that it is growing, but not what.
- **A changeable default value,** `def f(items=[])`. The list belongs to the function, and lives as long as the program.

## In production

- **Set a limit for the memory** of each container, and an alarm at 80 percent. Then you see a leak before the kernel ends your service.
- **`max_requests`** in web servers such as Gunicorn restarts a worker after so many requests. This is a net for libraries that leak. Put a random part to it, so that not all of them restart at the same time.
- **After a peak:** `MALLOC_ARENA_MAX=2` can reduce the memory of programs with many threads on Linux. The C library keeps separate stores for the threads, called arenas, and this setting limits their number. Measure it before you believe it.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | No counting: a [garbage collector](/programming/go/08-pointers/) runs beside the program all the time. Rings are no problem. A leak is mostly a goroutine that never ends |
| Rust | Neither counting nor collecting: the [owner](/programming/rust/08-ownership/) clears up at the end of the block, and the compiler knows when. If you want counting, you take [`Rc`](/programming/rust/21-smart-pointers/), with the same problem of rings |
| C | You give memory back yourself with `free`. Forgetting it is a leak, and doing it twice is a security hole |

## Oral questions

1. *How does Python free memory?* Strong answer: reference counting at once, garbage collector for rings, three generations. ([Rings](#rings-the-garbage-collector))
2. *What is a memory leak in a language with a garbage collector?* Strong answer: still held but no longer needed, four typical holders. ([So what is a leak?](#so-what-is-a-leak))
3. *A service grows by 100 MB per day. How do you proceed?* Strong answer: curve, what it grows with, reproduce, two snapshots, who holds it, calculation, test. ([Worked example](#worked-example))
4. *You delete a large list, and RSS stays the same. Why?* Strong answer: blocks, single survivors, reuse, own process. (["I have deleted it"](#i-have-deleted-it-and-nothing-becomes-free))
5. *How do you store 10 million records with little memory?* Strong answer: not at all (generator), arrays or NumPy, slots, a database. ([A million of the same kind](#a-million-of-the-same-kind))

## Cheat sheet

| Task | How |
| --- | --- |
| The same object? | `a is b` |
| Number of references | `sys.getrefcount(x) - 1`, only as a hint |
| Weight without content | `sys.getsizeof(x)` |
| Who has requested memory? | `tracemalloc.start()`, `take_snapshot()`, `compare_to(old, "lineno")` |
| Who holds it? | `gc.get_referrers(x)` |
| Cache with a limit | `@lru_cache(maxsize=1000)`, `f.cache_info()`, `f.cache_clear()` |
| The last n things | `deque(maxlen=n)` |
| Know without holding | `weakref.WeakValueDictionary()`, `r = weakref.ref(x)` and `r()` |
| Safety net for cleaning up | `weakref.finalize(x, function, arguments...)` |
| Lighter objects | `@dataclass(slots=True)`, `array("d")` |
| Memory for the operating system | `VmRSS` in `/proc/self/status` |

## Primary sources

- Python documentation: [`gc`](https://docs.python.org/3/library/gc.html), [`tracemalloc`](https://docs.python.org/3/library/tracemalloc.html), [memory management](https://docs.python.org/3/c-api/memory.html)
- [Design of the garbage collector](https://github.com/python/cpython/blob/3.14/InternalDocs/garbage_collector.md)

```next
The shop has now been running for three Sundays in a row, with 90 megabytes, like on the first day.
You know what objects are, and who holds them. But who does the work? Between your text file and the processor, there is a small machine that nearly nobody has ever seen, although it runs billions of times a day.
/programming/python/33-bytecode/ | Bytecode and the interpreter
```
