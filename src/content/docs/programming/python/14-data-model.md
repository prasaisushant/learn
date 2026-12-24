---
title: The data model
description: Special methods that let your objects work with print, len, for, in, ==, + and with, and how to write your own iterators and context managers.
sidebar:
  label: The data model
  order: 14
---

*Tested with Python 3.14.6 on Linux. Time: about 80 minutes with the lab.*

```story
"`len` works with texts, lists, dictionaries and sets," says Lena. "So the people who made Python built these four into it."
"No," you say. "`len` knows none of them. It asks each object the same polite question. And whoever can answer is in."
"Could our table answer, too?"
"In two lines."
```

```guess
? What does Python do when it sees `a + b`?
- It checks if both are numbers, and adds them in the CPU
+ It calls a method of `a`: `a.__add__(b)`
- It converts both to text first
! This is why `+` can add numbers and join texts and lists. The meaning is not in the sign, but in the type of `a`.
```

## The basics first

### Questions with two underscores

You already know one method with two underscores on each side: `__init__`. You never call it yourself. Python does, when an object is created. There are many more of these, and each one is the answer to a certain question. They are called **special methods**, or *dunder methods* (from "double underscore").

```python title="table.py"
class Table:
    def __init__(self, number, orders):
        self.number = number
        self.orders = orders

    def __len__(self):
        return len(self.orders)

    def __repr__(self):
        return f"Table({self.number}, {self.orders})"

    def __contains__(self, item):
        return item in self.orders


table = Table(4, ["tea", "cake"])
print(len(table))
print(table)
print("tea" in table)
```

```text
2
Table(4, ['tea', 'cake'])
True
```

| You write | Python asks |
| --- | --- |
| `len(table)` | `table.__len__()` |
| `print(table)` | `table.__str__()`, and if there is none, `table.__repr__()` |
| `"tea" in table` | `table.__contains__("tea")` |

```scene
title len knows nothing about tables. It only asks
y person 0,0.7 "You" "len(table)"
p gear 50,0.7 "Python" "len()"
t box 100,0 "Table" "has __len__"
n box 100,1.4 "int" "has none"
step You ask for the length. | y>p "len(table)" blue | hi y
step Python does not look at the kind of the object. It asks: do you have `__len__`? | p>t "__len__?" blue | hi t
step The table answers, and you get the number. | t>p "2" green ; p>y "2" green | hi y
step For a number, nobody answers. You get `TypeError: object of type 'int' has no len()`. | p>n "__len__?" red | hi n
```

This is the **data model** of Python: a list of agreements. Whoever keeps an agreement can join in, without asking for permission or belonging to a certain family.

### The most useful one: `__repr__`

If you write only one special method, take `__repr__`. Without it, you see `<__main__.Table object at 0x7f3a5c1b2e40>`, in each debug output and each log. With it, you see what is in it. (A data class writes it for you.)

There are two texts for an object:

- `__repr__`: for **developers**. Exact, at best so that you could copy it back into the code. `repr(x)`, `{x!r}` and the interactive mode use it, and so do lists for their entries.
- `__str__`: for **users**. Readable. `print(x)`, `str(x)` and `{x}` use it. If it is missing, `__repr__` steps in.

```python
from datetime import date

day = date(2026, 12, 24)
print(day)
print(repr(day))
print([day])
```

```text
2026-12-24
datetime.date(2026, 12, 24)
[datetime.date(2026, 12, 24)]
```

:::tip[First visit?]
Learn `__repr__`, `__len__`, `__iter__`, and the pair `__enter__` and `__exit__` for your own `with`. The table in [All together](#all-together) is for looking things up.
:::

## Why this matters

A tool took a lock before it changed a cluster, and released it at the end. In one of 14 places, an error jumped over the release. The lock stayed, and on Monday morning, nobody could deploy. People "solved" it with a job that deleted old locks every hour. That job later deleted a lock that was still in use.

With a context manager, forgetting would have been impossible: `with cluster_lock():`, and the release also runs after an error. (Only if the process itself is killed does the lock stay. Against that, such a lock needs an expiry time, see [Several machines](/programming/python/44-several-machines/).) Writing one takes about eight lines. You learn it here.

## Objectives

After this page you can:

- explain why `len(x)`, `x + y` and `for` work with some objects and not with others
- give your own class a readable output, a length, a loop, and comparisons
- define equality and hash so that they fit together
- write your own context manager, as a class and with `yield`
- read a library that uses these methods

## Prerequisites

- [Classes](/programming/python/13-classes/)
- [Comprehensions and generators](/programming/python/12-generators/): `yield`, iterators
- [Errors](/programming/python/10-errors/): `finally`

## Mental model

```mermaid
flowchart LR
  S["Signs and functions: + == len() for in with"] --> A["agreement: a special method"]
  A --> T1["str"]
  A --> T2["list"]
  A --> T3["your class"]
```

Think of a power socket. The wall does not care whether a lamp or a coffee machine comes. It only cares about the plug. This idea is called **duck typing**: if it walks like a duck and quacks like a duck, treat it as a duck.

## In depth

### Going through it: `__iter__`

A `for` loop calls `iter(x)`, and that calls `x.__iter__()`. It must give back an iterator. The easiest way to make one is a generator, so write a `yield` in it:

```python title="iterate.py"
class Rack:
    def __init__(self, slots):
        self._slots = slots

    def __iter__(self):
        for number, server in enumerate(self._slots, start=1):
            if server is not None:
                yield number, server


rack = Rack(["beans", None, "db1"])
for number, server in rack:
    print(number, server)
print(list(rack), dict(rack), len(list(rack)))
```

```text
1 beans
3 db1
[(1, 'beans'), (3, 'db1')] {1: 'beans', 3: 'db1'} 2
```

One method, and the rack works with `for`, `list`, `dict`, `sorted`, comprehensions, and unpacking. And because each `__iter__` makes a **new** generator, you can loop several times, unlike with a bare generator.

You may also meet old classes without `__iter__` that work in a `for` loop. Then Python calls `x[0]`, `x[1]`, `x[2]` and so on, until an `IndexError` comes. `in` uses the same way out. And `reversed(x)` needs `__reversed__`, or `__len__` together with `__getitem__`.

### Access with brackets: `__getitem__`

`x[key]` calls `x.__getitem__(key)`, `x[key] = v` calls `__setitem__`, and `del x[key]` calls `__delitem__`:

```python title="caseless.py"
class Settings:
    """Settings whose names do not care about large and small letters."""

    def __init__(self, values):
        self._values = {name.lower(): value for name, value in values.items()}

    def __getitem__(self, name):
        try:
            return self._values[name.lower()]
        except KeyError:
            raise KeyError(f"{name!r}, known are: {', '.join(sorted(self._values))}") from None

    def __contains__(self, name):
        return name.lower() in self._values


settings = Settings({"Port": 8080, "Debug": False})
print(settings["PORT"], "debug" in settings)
print(settings["hots"])
```

```text
8080 True
Traceback (most recent call last):
  File "/home/mira/python/caseless.py", line 19, in <module>
    print(settings["hots"])
          ~~~~~~~~^^^^^^^^
  File "/home/mira/python/caseless.py", line 11, in __getitem__
    raise KeyError(f"{name!r}, known are: {', '.join(sorted(self._values))}") from None
KeyError: "'hots', known are: debug, port"
```

`from None` hides the original error, because here it would only repeat the same thing. The better message is worth the four lines: the next person sees at once that the name is wrong.

### Equal and hashable: `__eq__` and `__hash__`

Without further work, an object is equal only to itself. With `__eq__`, you decide what "equal" means:

```python title="equal.py"
class Version:
    def __init__(self, text):
        self.parts = tuple([int(p) for p in text.split(".")])

    def __eq__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self.parts == other.parts

    def __hash__(self):
        return hash(self.parts)


a, b = Version("1.10"), Version("1.10")
print(a == b, a is b, a == "1.10", len({a, b}))
```

```text
True False False 1
```

Two rules belong together. You know the reason from [hashing](/programming/python/07-dictionaries-and-sets/#how-it-can-be-so-fast-hashing):

1. **Equal objects must have the same hash.** Otherwise a dictionary looks on the wrong hook.
2. If you write `__eq__` and no `__hash__`, Python removes the hash. The object cannot be a key any more: `TypeError: unhashable type`. This protects you.

`NotImplemented` is a special value: "I cannot compare myself with this, ask the other one." Do not mix it up with the exception `NotImplementedError`. In the example, `a == "1.10"` goes like this: `Version` says `NotImplemented`. Then Python asks the text, and the text does not know a `Version` either. When both have no answer, `==` gives `False`.

### Order: `__lt__`

```python title="order.py"
from functools import total_ordering


@total_ordering
class Version:
    def __init__(self, text):
        self.text = text
        self.parts = tuple([int(p) for p in text.split(".")])

    def __repr__(self):
        return f"Version({self.text!r})"

    def __eq__(self, other):
        return self.parts == other.parts

    def __lt__(self, other):
        return self.parts < other.parts


versions = [Version("1.10"), Version("1.9"), Version("1.9.1")]
print(sorted(versions))
print(max(versions), Version("1.9") >= Version("1.10"))
print(sorted(["1.10", "1.9", "1.9.1"]))
```

```text
[Version('1.9'), Version('1.9.1'), Version('1.10')]
Version('1.10') False
['1.10', '1.9', '1.9.1']
```

`sorted` and `max` need only `__lt__` (*less than*, the sign `<`). `total_ordering` derives `<=`, `>` and `>=` from the two methods. And the last line shows why anybody would do this: as texts, version 1.10 would stand before 1.9. This mistake has rolled back real systems to old versions.

For data classes, `@dataclass(order=True)` compares the attributes in the order in which they are written. An attribute with `field(compare=False)` is left out of this and of `==`, for example a note or a time of reading.

### Calculating: `__add__` and friends

```python title="money.py"
class Money:
    def __init__(self, cents):
        self.cents = cents

    def __repr__(self):
        return f"Money({self.cents})"

    def __add__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.cents + other.cents)

    def __radd__(self, other):
        return self if other == 0 else NotImplemented


print(Money(350) + Money(420))
print(sum([Money(350), Money(420), Money(300)]))
print(Money(350) + 5)
```

```text
Money(770)
Money(1070)
Traceback (most recent call last):
  File "/home/mira/python/money.py", line 19, in <module>
    print(Money(350) + 5)
          ~~~~~~~~~~~^~~
TypeError: unsupported operand type(s) for +: 'Money' and 'int'
```

- `__add__` gives a **new** object and changes none of the two.
- Why `__radd__`? `sum` starts with 0 and calculates `0 + Money(350)`. The number 0 cannot do this. So Python asks the right side: `Money(350).__radd__(0)`.
- `Money(350) + 5` is refused, because nobody knows whether 5 cents or 5 euros are meant. That is a feature.

Give a sign only a meaning that everybody expects. `path / "file"` in `pathlib` is a lucky case. `server + user` would be a puzzle.

### Your own `with`: context managers

`with x as y:` is an agreement with two methods:

```python title="lock.py"
class Lock:
    def __init__(self, name):
        self.name = name

    def __enter__(self):
        print("take", self.name)
        return self

    def __exit__(self, kind, error, traceback):
        print("release", self.name, "after", kind.__name__ if kind else "success")
        return False


with Lock("cluster") as lock:
    print("working with", lock.name)

with Lock("cluster"):
    int("x")
```

```text
take cluster
working with cluster
release cluster after success
take cluster
release cluster after ValueError
Traceback (most recent call last):
  File "/home/mira/python/lock.py", line 18, in <module>
    int("x")
    ~~~^^^^^
ValueError: invalid literal for int() with base 10: 'x'
```

1. `__enter__` runs at the start. What it returns gets the name behind `as`.
2. `__exit__` runs at the end, **in every case**. If there was an error, its kind, the error itself and its traceback are the three arguments. Otherwise, all three are `None`.
3. If `__exit__` returns `True`, the error is swallowed. So nearly always return `False` or nothing.

The shorter form uses a generator. Everything before the `yield` is the entry, everything after it is the exit:

```python title="timer.py"
import time
from contextlib import contextmanager


@contextmanager
def timer(name):
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"{name}: {time.perf_counter() - start:.1f} s")


with timer("waiting"):
    time.sleep(0.2)
```

```text
waiting: 0.2 s
```

A `yield` in the middle, but no loop anywhere: this looks strange at first. Here, `yield` only means "now the block runs, wake me up afterwards":

```scene
title The function sleeps while the block runs
w gear 0,0.7 "with" "conducts"
f terminal 50,0 "timer()" "the generator"
b person 100,0.7 "your block"
step `with` starts the function. It runs down to the `yield` and falls asleep there. If it says `yield x`, this `x` gets the name behind `as`. | w>f "start" blue | hi f
step Now your block runs. The function waits, with all its variables. | w>b "run" green | hi b
step The block is finished. `with` wakes the function up, and it goes on behind the `yield`. | b>w "done" gray ; w>f "wake up" blue | hi f
step If the block ended with an error, `with` throws this error into the function, exactly at the `yield`. `finally` cleans up, and the error goes on. | w>f "error!" red | hi f
```

**The `try` and `finally` are necessary.** If an error happens in the block, it appears at the `yield`. Without `finally`, the function would end there, and nothing would be cleaned up. `time.perf_counter()` is the most exact clock for short durations.

Good things for a context manager: everything with a pair of "open and close", "take and release", "change and restore". The module `contextlib` brings some, for example `suppress(FileNotFoundError)`, which ignores exactly this error in its block.

### Objects that can be called: `__call__`

```python title="call.py"
class Greeter:
    def __init__(self, word):
        self.word = word
        self.count = 0

    def __call__(self, name):
        self.count += 1
        return f"{self.word}, {name}!"


hello = Greeter("Hello")
print(hello("Mira"), hello("Lena"), hello.count)
print(callable(hello), callable(5))
```

```text
Hello, Mira! Hello, Lena! 2
True False
```

`hello(...)` calls `hello.__call__(...)`. It is like a closure with memory that you can look into. Libraries use it for things that behave like functions but need settings.

### True or false: `__bool__`

`if x:` asks `x.__bool__()`. If there is none, it asks `x.__len__()`, and 0 means false. If there is neither, the object counts as true. So now you know **why** an empty list is false. And also a trap: your class with `__len__` counts as false as soon as it is empty. `if table:` is then not the same as `if table is not None:`.

### Attributes on demand: `__getattr__`

`__getattr__(self, name)` is called when an attribute was **not** found in the normal way. Some libraries use it to build attributes from the answer of an API:

```python title="attr.py"
class Box:
    def __init__(self, data):
        self._data = data

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(name) from None


pod = Box({"name": "web-1", "phase": "Running"})
print(pod.name, pod.phase, hasattr(pod, "node"))
```

```text
web-1 Running False
```

The first two lines of `__getattr__` look unnecessary, but they prevent an endless loop. `copy.copy(pod)` creates an object **without** `__init__`, and then asks it for some special methods. At this moment, there is no `_data` yet. Without the two lines, `self._data` would call `__getattr__` again, which asks for `self._data`, and so on until a `RecursionError`.

A module can have such a function, too. `def __getattr__(name):` at the outermost level of a file is called when somebody asks for a name that is not there. Libraries use it to load large parts only when they are needed, and to warn about old names.

It is good to know when you search for an attribute in a library and find it nowhere in the source. In your own code, use it rarely. Editors and type checkers cannot see such attributes.

### Special methods belong to the class

`len(x)`, `x + y`, `x[k]` and `for` look for their method **only in the class**, not in the object itself and not through `__getattr__`. This surprises people who build a wrapper around something:

```python title="wrapper.py"
class Wrapper:
    def __init__(self, inner):
        self.inner = inner

    def __getattr__(self, name):
        return getattr(self.inner, name)


orders = Wrapper(["tea", "coffee"])
print(orders.count("tea"))
print(len(orders))
```

```text
1
Traceback (most recent call last):
  File "/home/mira/python/wrapper.py", line 11, in <module>
    print(len(orders))
          ~~~^^^^^^^^
TypeError: object of type 'Wrapper' has no len()
```

`count` was not found and went through `__getattr__` to the list. But `len` did not ask there. A wrapper needs its own `__len__`, `__iter__` and so on, even if each has only one line.

### Behind the scenes: descriptors, `__new__`, metaclasses

You can skip this section and still write good programs for years. Read it when you want to know how `property` works, or when a library such as SQLAlchemy or Django does something that looks like magic.

**Descriptors.** Put an object with `__get__` and `__set__` into a class, and Python lets it decide what happens when somebody reads or writes this attribute. `property` is built exactly like this. Here is one of your own, a check that you can use for many attributes:

```python title="descriptor.py"
class Range:
    """An attribute that accepts only numbers from low to high."""

    def __init__(self, low, high):
        self.low = low
        self.high = high

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, owner):
        if obj is None:
            return self
        return obj.__dict__[self.name]

    def __set__(self, obj, value):
        if not self.low <= value <= self.high:
            raise ValueError(f"{self.name} must be from {self.low} to {self.high}, got {value}")
        obj.__dict__[self.name] = value


class Server:
    port = Range(1, 65535)
    load = Range(0, 100)

    def __init__(self, port, load):
        self.port = port
        self.load = load


a, b = Server(443, 20), Server(80, 95)
print(a.port, b.port, a.__dict__)
a.load = 101
```

```text
443 80 {'port': 443, 'load': 20}
Traceback (most recent call last):
  File "/home/mira/python/descriptor.py", line 33, in <module>
    a.load = 101
    ^^^^^^
  File "/home/mira/python/descriptor.py", line 18, in __set__
    raise ValueError(f"{self.name} must be from {self.low} to {self.high}, got {value}")
ValueError: load must be from 0 to 100, got 101
```

1. `port = Range(1, 65535)` stands in the class, so there is **one** `Range` object for all servers. Therefore, the value must be stored in the server (`obj`) and never in `self`. Otherwise all servers would share one port.
2. `__set_name__` is called once, when the class is built. It tells the object under which name it stands there.
3. `__get__` runs at `a.port`. If somebody asks the class, `Server.port`, then `obj` is `None`.
4. `__set__` runs at `a.port = ...`, also in `__init__`.

A descriptor with `__set__` goes before the attributes of the object. That is the exception to the search order from the page about [classes](/programming/python/13-classes/#mental-model). One with only `__get__` comes after them. Normal functions are of this second kind: their `__get__` is what puts the object into the first place, as `self`. So now you know where `self` comes from. A function that you store in **one object**, `job.run = f`, does not go this way and gets no `self`.

**`__new__`.** `Server(443, 20)` does two things: `__new__` creates the empty object, and `__init__` fills it. You nearly never write `__new__`. One trap is well known: some people use it to give back always the same object. Then `__init__` runs again each time and resets the data. A module with functions is simpler.

**Metaclasses.** A class is an object, too, and it has a class of its own, normally `type`. This "class of a class" is called a metaclass. `ABC` uses one, `ABCMeta`, to refuse incomplete objects. You will meet them in an error message: `metaclass conflict`. It means that two parents have different metaclasses, and Python cannot choose. The way out is nearly always composition instead of a second parent. And if you want to do something whenever a child class is written, for example keep a list of plugins, there is the simple method `__init_subclass__`:

```python title="plugins.py"
class Check:
    known = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        Check.known[cls.__name__] = cls


class Disk(Check):
    pass


class Port(Check):
    pass


print(list(Check.known))
```

```text
['Disk', 'Port']
```

### All together

| You write | Python calls |
| --- | --- |
| `repr(x)`, `str(x)`, `f"{x:fmt}"` | `__repr__`, `__str__`, `__format__` |
| `len(x)`, `bool(x)` | `__len__`, `__bool__` |
| `x[k]`, `x[k] = v`, `del x[k]` | `__getitem__`, `__setitem__`, `__delitem__` |
| `k in x` | `__contains__`, otherwise a loop over `__iter__` |
| `for a in x`, `next(x)` | `__iter__`, `__next__` |
| `x == y`, `x < y`, `hash(x)` | `__eq__`, `__lt__`, `__hash__` |
| `x + y`, `x - y`, `x * y`, `x / y`, `x \| y` | `__add__`, `__sub__`, `__mul__`, `__truediv__`, `__or__` |
| `x += y` | `__iadd__`, otherwise `x = x + y` |
| `x()` | `__call__` |
| `with x` | `__enter__`, `__exit__` |
| `x.name` not found | `__getattr__` |

Do not invent your own names with two underscores. They belong to the language.

```fact
Python itself is built from these agreements.
`5 + 3` is the same as `(5).__add__(3)`, and even `print` is only an object with a `__call__`. If you type `dir(5)` after the prompt, you see all the questions that a simple number can answer.
```

## Worked example

**Problem:** many scripts change a directory, set an environment variable for a moment, and forget to put it back when an error happens. We want `with changed_env(DEBUG="1"):`, which restores everything.

1. **What is the pair?** Set, and restore. So a context manager.
2. **What must I remember?** The old values. And for each name, whether it existed **at all**. "Not there" and "empty" are different.
3. **Write it with `yield`:**

   ```python title="env.py"
   import os
   from contextlib import contextmanager


   @contextmanager
   def changed_env(**values):
       """Set environment variables for a block, and restore them afterwards."""
       old = {name: os.environ.get(name) for name in values}
       os.environ.update(values)
       try:
           yield
       finally:
           for name, value in old.items():
               if value is None:
                   os.environ.pop(name, None)
               else:
                   os.environ[name] = value


   os.environ["MODE"] = "normal"
   try:
       with changed_env(MODE="test", DEBUG="1"):
           print(os.environ["MODE"], os.environ["DEBUG"])
           raise RuntimeError("something breaks")
   except RuntimeError as error:
       print("caught:", error)
   print(os.environ["MODE"], os.environ.get("DEBUG"))
   ```

   ```text
   test 1
   caught: something breaks
   normal None
   ```

4. **Test the case that matters:** the one with an error. The values are restored, and the error still reaches the caller.
5. `os.environ` is itself a good example for this page: it behaves like a dictionary, with `[ ]`, `in` and `.get`, but behind it stand the variables of the process.

## Demo lab

Files are in
[`labs/programming/python/14-data-model`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/14-data-model).

You write `inventory.py`. The check imports it.

1. `Inventory(servers=())` takes pairs of name and number of CPUs, such as `[("beans", 4), ("web1", 2)]`.
2. `len(inv)` is the number of servers, and `"beans" in inv` works.
3. `inv["beans"]` gives the CPUs. An unknown name raises a `KeyError`.
4. `for name in inv` gives the names from A to Z.
5. `a + b` gives a **new** inventory with the servers of both. For the same name, the right one wins. `a` and `b` stay as they are.
6. `a == b` is true if they contain the same, no matter in which order they were added.
7. `repr(inv)` looks like `Inventory([('beans', 4), ('web1', 2)])`, sorted by name.
8. A context manager `inv.draft()`: in the block, `inv.set(name, cpus)` can be used. If the block ends well, the changes stay. If it ends with an error, everything is as before, and the error goes on. (`@contextmanager` also works above a method with `self`. Keep a copy of the old state before the `yield`. And remember `raise` alone, from the page about errors.)
9. `python3 check.py ~/python/inventory.py`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```python title="inventory.py" norun
from contextlib import contextmanager


class Inventory:
    """Servers with their number of CPUs."""

    def __init__(self, servers=()):
        self._cpus = dict(servers)

    def __repr__(self):
        return f"Inventory({sorted(self._cpus.items())})"

    def __len__(self):
        return len(self._cpus)

    def __contains__(self, name):
        return name in self._cpus

    def __getitem__(self, name):
        return self._cpus[name]

    def __iter__(self):
        return iter(sorted(self._cpus))

    def __eq__(self, other):
        if not isinstance(other, Inventory):
            return NotImplemented
        return self._cpus == other._cpus

    def __add__(self, other):
        if not isinstance(other, Inventory):
            return NotImplemented
        return Inventory(self._cpus | other._cpus)

    def set(self, name, cpus):
        self._cpus[name] = cpus

    @contextmanager
    def draft(self):
        """Keep the changes of a block only if it ends without an error."""
        before = self._cpus.copy()
        try:
            yield self
        except BaseException:
            self._cpus = before
            raise
```

This `draft` is a small **transaction**: all or nothing. Databases do the same, and you will meet it again there. `BaseException` is right here for once, because Ctrl+C should also roll back, and the error is handed on.

</details>

## Exercises

**Recall**

1. Which method is behind `x[3]`, and which one is behind `3 in x`?
2. What is the difference between `__repr__` and `__str__`?
3. When does `__exit__` run, and what does its return value do?

**Apply**

4. Write a class `Range2(start, stop)` that works in a `for` loop **several times**, without storing a list.
5. Write a context manager `working_in(path)` that changes the current directory (`os.chdir`) and goes back afterwards.
6. Give a class `Temperature(celsius)` an order, so that `max([...])` works.

**Troubleshoot**

7. A class has `__eq__`, and since then `TypeError: unhashable type` appears at `set(items)`. Explain it.
8. `if cart:` is false, although `cart` is an object. Where do you look?
9. Your context manager with `@contextmanager` does not clean up after an error. What is missing?

**Design**

10. Which of these is a good use of `+`: joining two inventories, starting a server on a rack, adding a user to a group?
11. A class for a connection to a server: which special methods would you give it, and which not?
12. A library returns objects that can be used like dictionaries. How do you find out what they can do?

<details>
<summary>Solutions</summary>

1. `__getitem__`, and `__contains__`.
2. `__repr__` is exact, for developers and logs. `__str__` is readable, for users.
3. Always at the end of the `with` block. If it returns `True`, an error is swallowed.
4. ```python
   class Range2:
       def __init__(self, start, stop):
           self.start = start
           self.stop = stop

       def __iter__(self):
           n = self.start
           while n < self.stop:
               yield n
               n += 1

   r = Range2(2, 5)
   print(list(r), list(r))
   ```

   ```text
   [2, 3, 4] [2, 3, 4]
   ```

5. ```python norun
   import os
   from contextlib import contextmanager

   @contextmanager
   def working_in(path):
       before = os.getcwd()
       os.chdir(path)
       try:
           yield
       finally:
           os.chdir(before)
   ```

   Since Python 3.11, `contextlib.chdir` does exactly this.

6. `__lt__` with `return self.celsius < other.celsius`, or `@dataclass(order=True)`.
7. With `__eq__`, Python removes the inherited hash. Add a fitting `__hash__`, or use a frozen data class.
8. At `__bool__` and `__len__`. The cart is empty, so its length is 0. Write `if cart is not None:`, if you mean that.
9. `try:` around the `yield`, and the cleaning in `finally:`.
10. Joining two inventories. The other two are actions, and they need a method with a verb.
11. `__enter__` and `__exit__`, so that it is always closed, and `__repr__` (without the password!). No `__len__`, no `+`, no `[ ]`, as nobody could guess what they mean.
12. `type(x)`, `dir(x)`, `help(type(x))`, and try `x.keys()`. And look at the source with `inspect.getsource(type(x))`.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory has a playlist for the café and a context manager for the volume:

```python title="broken.py" norun
from contextlib import contextmanager


class Playlist:
    def __init__(self, songs):
        self.songs = songs

    def __len__(self):
        print(len(self.songs))

    def __iter__(self):
        return self.songs

    def __eq__(self, other):
        return self.songs == other

    def __repr__(self):
        print(f"Playlist({self.songs})")


volume = {"level": 5}


@contextmanager
def quiet():
    before = volume["level"]
    volume["level"] = 1
    yield
    volume["level"] = before


morning = Playlist(["Aurora", "Sunrise"])
print(len(morning), morning)
print([song.upper() for song in morning])
print(morning == Playlist(["Aurora", "Sunrise"]))
try:
    with quiet():
        raise RuntimeError("fire alarm")
except RuntimeError:
    pass
print("volume:", volume["level"])
```

**What Lena reports:** "One error after another. And after the last alarm test, the music stayed quiet all day."

The right output:

```text title="Example run"
2 Playlist(['Aurora', 'Sunrise'])
['AURORA', 'SUNRISE']
True
volume: 5
```

<details>
<summary>Solution</summary>

1. `__len__` and `__repr__` print instead of returning. The messages are `'NoneType' object cannot be interpreted as an integer` and `__str__ returned non-string (type NoneType)`. (`print` asks for `__str__`, and if there is none, `__repr__` steps in.)
2. `__iter__` must return an **iterator**, not a list: `return iter(self.songs)`. The message is `iter() returned non-iterator of type 'list'`.
3. `__eq__` compares a list with a `Playlist`. Then Python asks the other side, too, and the two ask each other until one of them compares two lists. In fact, it happens to give `True` here, by luck. Write it clearly: check with `isinstance`, and compare `self.songs == other.songs`.
4. `quiet` has no `try` and `finally` around the `yield`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the special method that `len(x)` calls.
= __len__
= __len__()
! Every type that has it works with `len`.

? Which text do you see for objects inside a list that is printed?
- `__str__`
+ `__repr__`
- The name of the variable
! So `__repr__` is the most useful one to write.

? What must `__iter__` return?
- A list
- The first entry
+ An iterator, for example by using `yield`
! A list is iterable, but it is not an iterator. Use `iter(list)`.

? You define `__eq__` and nothing else. What do you lose?
+ The object can no longer be a key of a dictionary
- The object can no longer be printed
- Nothing
! Equal objects need equal hashes, so Python removes the old hash.

? What does a `with` block guarantee?
- That no error happens in it
+ That `__exit__` runs at the end
- That the block runs only once
! Also after an error or a `return`.

? In a `@contextmanager`, where does the cleaning stand?
- Before the `yield`
+ In a `finally` after the `yield`
- In `__init__`
! Without `finally`, an error in the block would jump over it.

? `sum` of your objects fails with `unsupported operand type(s) for +: 'int' and 'Money'`. Which method is missing?
- `__sum__`
+ `__radd__`
- `__int__`
! `sum` starts with 0, so your object stands on the right side.

? Type the value that `__add__` returns if it cannot work with the other type.
= NotImplemented
! Python then asks the other object, and raises a `TypeError` if it has no answer either.

? What is "duck typing"?
- Writing types behind each name
- A typing mistake
+ What counts is what an object can do, not to which family it belongs
! If it has `__len__`, it works with `len`.

? An object without `__bool__` and `__len__` stands after `if`. What happens?
+ It counts as true
- It counts as false
- It is an error
! Only the two methods can make it false.
```

## Common mistakes

- **Returning `True` from `__exit__`** without need. It hides all errors of the block.
- **Changing an object in `__add__`.** `a + b` must not change `a`.
- **Clever signs.** If the reader must look it up, write a method with a name.
- **Passwords in `__repr__`.** They land in logs. In a data class, `field(repr=False)` hides a value.

## In production

- **Locks, transactions, open files, connections, temporary directories, changed settings:** in good Python code, all of these are used with `with`.
- **SQLAlchemy, pandas and others** build half a language with these methods: `User.age > 18` does not compare there, but creates a piece of SQL. Now you know how that is possible.
- **Mock objects in tests** answer every question with `__getattr__`. Stage 3 uses them.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | No own signs. An interface such as `io.Reader` or `fmt.Stringer` plays the part of the agreement, and a type fits if it has the methods, without announcing it |
| Rust | Traits: `Display`, `Iterator`, `Add`, `Drop`. A type must announce them, and the compiler checks everything |
| Java | `toString`, `equals`, `hashCode`, `Iterable`, `AutoCloseable`. No own signs |

## Oral questions

1. *How does `len()` know what to do?* Strong answer: a special method of the type, duck typing, and the same for all others. ([Questions with two underscores](#questions-with-two-underscores))
2. *What must hold between `__eq__` and `__hash__`?* Strong answer: equal means same hash, unchangeable basis, what goes wrong otherwise. ([Equal and hashable](#equal-and-hashable-__eq__-and-__hash__))
3. *Write a context manager for a lock.* Strong answer: `@contextmanager`, take, `try`, `yield`, `finally`, release; what happens after an error. ([Your own with](#your-own-with-context-managers))
4. *What is the difference between an iterable and an iterator?* Strong answer: `__iter__` that gives a new finger each time, against `__next__`, used up. ([Going through it](#going-through-it-__iter__))
5. *When is operator overloading a bad idea?* Strong answer: when the meaning is not obvious, or when it hides expensive work or side effects.

## Cheat sheet

| Task | Write |
| --- | --- |
| Readable in logs | `def __repr__(self): return f"Table({self.number!r})"` |
| `for` | `def __iter__(self): yield from self._items` |
| `len`, `in`, `[ ]` | `__len__`, `__contains__`, `__getitem__` |
| Equal, as a key | `__eq__` and `__hash__`, or a frozen data class |
| Sortable | `__lt__`, or a `key` in `sorted` |
| `with`, short | `@contextmanager`, `try: yield` and `finally:` |
| `with`, as a class | `__enter__`, `__exit__(self, kind, error, traceback)` |
| Ignore one error | `with contextlib.suppress(FileNotFoundError):` |
| Hide a value | `field(repr=False)` |

## Primary sources

- [Data model](https://docs.python.org/3/reference/datamodel.html)
- [`contextlib`](https://docs.python.org/3/library/contextlib.html)
- [Iterator types](https://docs.python.org/3/library/stdtypes.html#iterator-types)

```next
Your objects work with `print`, `for`, `==` and `with`, like those that Python brings with it.
On the last pages, there was a sign that you have simply copied: `@property`, `@dataclass`, `@contextmanager`. Behind this small `@` stands one of the most elegant ideas of the language.
/programming/python/15-decorators/ | Decorators and closures
```
