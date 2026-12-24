---
title: Classes
description: Keep data and its rules together, objects and self, properties, inheritance and composition, data classes, and when a class is not needed.
sidebar:
  label: Classes
  order: 13
---

*Tested with Python 3.14.6 on Linux. Time: about 100 minutes with the lab.*

```story
In the program for the tables, somebody wrote `table["paid"] = "yes"`. Somewhere else, the code asks `if table["paid"] is True`. So table 7 paid twice.
"Who may change this value?" you ask.
Lena looks through the program. The answer is: everybody, from everywhere.
```

```guess
? What is `"harbour".upper()`?
- Something that has nothing to do with classes
+ A call of a method of an object of the class `str`
- A function with the name `harbour`
! You have used classes since the first page. Every value in Python is an object, and its type is its class. Now you build your own.
```

## The basics first

### A form and the filled-in forms

At a rental desk for bicycles, there is one **empty form**: name, bicycle, date. For each customer, one copy is filled in. The empty form exists once, the filled-in ones exist as often as you like.

- The empty form is the **class**. It says which data there are, and what you can do with them.
- A filled-in form is an **object** (also called an *instance*). It has its own data.

```python title="table.py"
class Table:
    def __init__(self, number):
        self.number = number
        self.orders = []

    def order(self, item, price):
        self.orders.append((item, price))

    def bill(self):
        return sum([price for _, price in self.orders])


one = Table(1)
two = Table(2)
one.order("coffee", 350)
one.order("cake", 420)
two.order("tea", 300)
print(one.bill(), two.bill())
print(one.number, one.orders)
```

```text
770 300
1 [('coffee', 350), ('cake', 420)]
```

Step by step:

1. `class Table:` begins the form. Class names are written with capital letters and without `_`: `TableOrder`.
2. A function in a class is a **method**.
3. `Table(1)` makes a new object. Python then calls the method `__init__` by itself, so that the object gets its first data. The name has two underscores on each side.
4. `self.number = number` stores a value **in this object**. Such a value is called an **attribute**. `__init__` only fills the form in and gives nothing back. A `return self` at its end is an error.
5. `one.order("coffee", 350)` calls a method for the object `one`.

### What is `self`?

`self` is the object for which the method was called. These two lines are the same:

```python title="self.py"
class Table:
    def __init__(self, number):
        self.number = number

    def show(self):
        return f"table {self.number}"

one = Table(1)
print(one.show())
print(Table.show(one))
```

```text
table 1
table 1
```

Python takes the object before the dot and puts it into the first place. That is all of the magic. In the call, you write one argument less than in the `def` line. The name `self` is only a habit, but everybody keeps it.

```scene
title One recipe, many tables
a box 0,0 "one" "number 1"
b box 0,1.3 "two" "number 2"
c list 100,0.65 "class Table" "order, bill"
step `one.bill()`: the method belongs to the class. The object goes along as `self`. | a>c "self = one" blue | hi a,c
step The method looks at the orders of **this** object and gives the sum. | c>a "770" green | hi a
step `two.bill()` runs the same method with another `self`, and so with other data. | b>c "self = two" orange | hi b,c
step The two tables know nothing of each other. | c>b "300" green | hi b
```

:::tip[First visit?]
Learn `class`, `__init__`, `self` and methods. Then jump to [Data classes](#data-classes), which save you most of the writing. Inheritance is important for reading other people's code. You will need it less often yourself than old books say.
:::

## Why this matters

Imagine a program that manages virtual machines with dictionaries. A machine has a `state`. In twelve places, code changes it. One place sets `"deleted"` and forgets to free the address. Another one starts a machine that is just being deleted. Each place is right on its own, and together they are chaos.

If a class `Machine` has the only method that may change the state, then the rule stands in **one** place, and it is always checked. That is the real purpose of classes: not to describe the world, but to keep data and the rules for them together.

## Objectives

After this page you can:

- write a class with attributes and methods, and explain `self`
- protect the rules of an object, and use a property
- explain the difference between attributes of a class and of an object, and its trap
- write a data class
- choose between inheritance and composition
- decide when a function or a dictionary is enough

## Prerequisites

- [Functions](/programming/python/08-functions/), [Lists and tuples](/programming/python/06-lists-and-tuples/#two-names-one-list)
- [Errors](/programming/python/10-errors/): `raise`

## Mental model

```mermaid
flowchart LR
  o1["object one: number=1, orders=[...]"] -->|"its class"| C["class Table: order(), bill()"]
  o2["object two: number=2, orders=[...]"] -->|"its class"| C
  C -->|"its parent"| O["object"]
```

If you write `one.x`, Python searches in this order: first in the object itself, then in its class, then in the parents of the class. The first hit wins. (There is one exception: a [property](#properties-a-value-that-is-calculated-or-checked) in the class goes before the object.) Nearly everything on this page follows from this one rule.

## In depth

### Look inside

An object keeps its attributes in a dictionary:

```python title="inside.py"
class Table:
    def __init__(self, number):
        self.number = number

one = Table(1)
one.number = 5
one.colour = "blue"
print(one.__dict__)
print(type(one), isinstance(one, Table))
print(hasattr(one, "size"), getattr(one, "size", "unknown"))
print(one.nubmer)
```

```text
{'number': 5, 'colour': 'blue'}
<class '__main__.Table'> True
False unknown
Traceback (most recent call last):
  File "/home/mira/python/inside.py", line 11, in <module>
    print(one.nubmer)
          ^^^^^^^^^^
AttributeError: 'Table' object has no attribute 'nubmer'. Did you mean: 'number'?
```

- You can change attributes from outside, and even add new ones. Python does not forbid it.
- `isinstance(x, C)` asks if `x` is an object of the class `C`.
- `hasattr(x, "size")` asks if there is such an attribute. `getattr(x, "size")` is the same as `x.size`, but the name is a text, so it can come from a variable. With a third value, it is like `.get()` of a dictionary: this value is the answer if there is no such attribute.
- A typing mistake while **reading** gives an `AttributeError`, with a suggestion. A typing mistake while **writing**, such as `one.nubmer = 7`, silently creates a new attribute. Type checkers find that.

### Rules: check at the door

An object should never be in a state that makes no sense. So check in `__init__`, and let changes go through methods:

```python title="machine.py"
class Machine:
    """A virtual machine with a fixed life: new, running, stopped, deleted."""

    ALLOWED = {
        "new": {"running"},
        "running": {"stopped"},
        "stopped": {"running", "deleted"},
        "deleted": set(),
    }

    def __init__(self, name, cpus):
        if cpus < 1:
            raise ValueError(f"cpus must be at least 1, got {cpus}")
        self.name = name
        self.cpus = cpus
        self._state = "new"

    def change_to(self, state):
        """Change the state, if this step is allowed."""
        if state not in self.ALLOWED[self._state]:
            raise ValueError(f"{self.name}: {self._state} -> {state} is not allowed")
        self._state = state


vm = Machine("web1", 2)
vm.change_to("running")
vm.change_to("deleted")
```

```text
Traceback (most recent call last):
  File "/home/mira/python/machine.py", line 27, in <module>
    vm.change_to("deleted")
    ~~~~~~~~~~~~^^^^^^^^^^^
  File "/home/mira/python/machine.py", line 21, in change_to
    raise ValueError(f"{self.name}: {self._state} -> {state} is not allowed")
ValueError: web1: running -> deleted is not allowed
```

The underscore in `_state` says to others: "This is internal. Do not touch it from outside." Python does not enforce it, but tools warn you, and in a review, it is a clear sign. (Two underscores, `__state`, make Python change the name internally to `_Machine__state`. This prevents accidents with child classes. You will rarely need it.)

A thing with a fixed set of states and allowed steps is called a **state machine**. You will meet it in orders, deployments, connections, and jobs.

### Properties: a value that is calculated or checked

People should be able to **read** the state, but not set it. A property looks like an attribute and is a method:

```python title="prop.py"
class Disk:
    def __init__(self, size, used):
        self.size = size
        self.used = used

    @property
    def percent(self):
        return self.used / self.size * 100

    @property
    def used(self):
        return self._used

    @used.setter
    def used(self, value):
        if not 0 <= value <= self.size:
            raise ValueError(f"used must be from 0 to {self.size}, got {value}")
        self._used = value


disk = Disk(100, 40)
disk.used = 90
print(disk.percent)
disk.used = 900
```

```text
90.0
Traceback (most recent call last):
  File "/home/mira/python/prop.py", line 24, in <module>
    disk.used = 900
    ^^^^^^^^^
  File "/home/mira/python/prop.py", line 17, in used
    raise ValueError(f"used must be from 0 to {self.size}, got {value}")
ValueError: used must be from 0 to 100, got 900
```

- `@property` stands above a method without further arguments. Then you read it without brackets: `disk.percent`. It is calculated each time, so it can never be out of date.
- `@used.setter` is the method that runs at `disk.used = ...`. Notice that `__init__` uses it, too: the check cannot be avoided.
- Without a setter, writing is an error: `disk.percent = 5` ends with `AttributeError: property 'percent' of 'Disk' object has no setter`.

The `@` is a **decorator**. Two pages further, you learn how it works. A good consequence: begin with simple attributes. If a rule comes later, turn the attribute into a property, and nobody who uses the class must change anything. So you do not need `get_x()` and `set_x()` methods as in Java.

### Attributes of the class, and the trap

`ALLOWED` above stood directly in the class. It exists once for all objects. For constants, this is right. For something that can change, it is a trap that you know already:

```python title="shared.py"
class Table:
    orders = []

    def order(self, item):
        self.orders.append(item)

one, two = Table(), Table()
one.order("tea")
print(two.orders)
```

```text
['tea']
```

One list for all tables, exactly as with the default value of a function. `self.orders` was not found in the object, so Python took the one of the class. **Everything that belongs to one object is created in `__init__`.**

### Methods without `self`

```python title="kinds.py"
class Server:
    def __init__(self, name, port):
        self.name = name
        self.port = port

    @classmethod
    def from_text(cls, text):
        """Return a server from a text such as 'beans:443'."""
        name, _, port = text.partition(":")
        return cls(name, int(port or 443))

    @staticmethod
    def is_valid_port(port):
        return 1 <= port <= 65535

server = Server.from_text("beans")
print(server.name, server.port, Server.is_valid_port(0))
```

```text
beans 443 False
```

- A `@classmethod` gets the class instead of an object, as `cls`. Its main use is a second way to create an object: from a text, a file, or a JSON answer. You know such a method already: `datetime.fromtimestamp(...)`.
- A `@staticmethod` gets neither. It is a normal function that lives in the class because it belongs to the subject. Often, a function in the module is just as good.

### Data classes

Most classes begin with the same boring lines. `@dataclass` writes them for you:

```python title="data.py"
from dataclasses import dataclass, field


@dataclass
class Order:
    item: str
    price: int
    extras: list[str] = field(default_factory=list)

    @property
    def text(self):
        return f"{self.item} {self.price / 100:.2f}"


a = Order("coffee", 350)
b = Order("coffee", 350)
print(a)
print(a == b)
print(a.text)
a.extras.append("milk")
print(b.extras)
```

```text
Order(item='coffee', price=350, extras=[])
True
coffee 3.50
[]
```

You list the attributes with their types, and you get `__init__`, a readable output, and a sensible `==` (without it, two objects are equal only if they are the same one). `default_factory=list` calls `list()` for each new object. If you write `extras: list[str] = []`, Python refuses with a `ValueError`. Here, somebody has learned from the trap.

Three options that are worth knowing:

| Option | Effect |
| --- | --- |
| `frozen=True` | Attributes cannot be changed. Then the object can be a key in a dictionary, if all its values are hashable, too (so a tuple instead of a list) |
| `kw_only=True` | At creation, every value must be named: `Order(item="tea", price=300)` |
| `slots=True` | No dictionary per object. Less memory, and a typing mistake while writing is an error |

```python title="frozen.py"
from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class Address:
    host: str
    port: int = 443


a = Address("beans")
print({a: "ok"}[Address("beans", 443)])
print(replace(a, port=80))
a.port = 80
```

```text
ok
Address(host='beans', port=80)
Traceback (most recent call last):
  File "/home/mira/python/frozen.py", line 13, in <module>
    a.port = 80
    ^^^^^^
  File "<string>", line 16, in __setattr__
dataclasses.FrozenInstanceError: cannot assign to field 'port'
```

(The entry `File "<string>"` in the traceback is code that `@dataclass` has written for you. In general, skip entries that are not your files, and look for the lowest one that is. Here, this is line 13 of `frozen.py`.)

`frozen` is only as deep as the first floor. If an attribute is a list, nobody can replace the list, but `x.items.append(2)` still works.

`replace` makes a changed **copy**. Data that never change are easier to understand: whoever has them knows that nobody will change them behind their back. For a check or a conversion after the creation, there is the method `__post_init__`.

### Fixed choices: `Enum`

If a value can be only one of a few, do not use free text. `"runing"` is a valid text, but not a valid state:

```python title="enums.py"
from enum import Enum


class State(Enum):
    RUNNING = "running"
    STOPPED = "stopped"


print(State("running") is State.RUNNING)
print(State.STOPPED.value, [s.name for s in State])
print(State("runing"))
```

```text
True
stopped ['RUNNING', 'STOPPED']
Traceback (most recent call last):
  File "/home/mira/python/enums.py", line 11, in <module>
    print(State("runing"))
          ~~~~~^^^^^^^^^^
  File "/usr/lib/python3.14/enum.py", line 709, in __call__
    return cls.__new__(cls, value)
           ~~~~~~~~~~~^^^^^^^^^^^^
  File "/usr/lib/python3.14/enum.py", line 1194, in __new__
    raise ve_exc
ValueError: 'runing' is not a valid State
```

The mistake is found at the border, when the text comes in, and not later in some comparison.

If two names have the same value, the second one is only another name for the first (an *alias*). A loop shows it once, and there is no error. Write `@enum.unique` above the class if this should be forbidden.

When **several** choices can be true at once, such as permissions, take `Flag`:

```python title="flags.py"
from enum import Flag, auto


class Right(Flag):
    READ = auto()
    WRITE = auto()
    DELETE = auto()


lena = Right.READ | Right.WRITE
print(lena, lena.value, Right.WRITE in lena, Right.DELETE in lena)
print(lena & ~Right.WRITE)
```

```text
Right.READ|WRITE 3 True False
Right.READ
```

`auto()` gives the numbers 1, 2, 4 and so on, one bit for each. `|` puts them together, `in` asks, and `& ~` takes one away. It is the same idea as the permissions `rwx` of a file.

### Inheritance: a special kind of something

A class can take over everything from another one, and change or add parts:

```python title="inherit.py"
class Check:
    def __init__(self, name):
        self.name = name

    def run(self):
        raise NotImplementedError

    def report(self):
        return f"{self.name}: {'ok' if self.run() else 'FAILED'}"


class DiskCheck(Check):
    def __init__(self, name, used, limit=80):
        super().__init__(name)
        self.used = used
        self.limit = limit

    def run(self):
        return self.used < self.limit


class PortCheck(Check):
    def __init__(self, name, open_ports, port):
        super().__init__(name)
        self.ok = port in open_ports

    def run(self):
        return self.ok


for check in [DiskCheck("root", 91), PortCheck("web", {80, 443}, 443)]:
    print(check.report())
```

```text
root: FAILED
web: ok
```

1. `class DiskCheck(Check)` means: a `DiskCheck` **is a** `Check`. It has the method `report`, although it is not written there.
2. `super().__init__(name)` calls the method of the parent. If you forget it, `self.name` is missing.
3. `report` stands in the parent and calls `self.run()`. Python searches from the **object** upwards, so it finds the `run` of the child. That is the trick of this pattern: the parent knows the course of events, and the child fills in one step.
4. `raise NotImplementedError` in the parent means "a child must write this". If a child forgets it, the call of `run` ends with this error.
5. The loop at the end does not care which kind of check it has. Everything that has a `report` fits. This is called **polymorphism**, a big word for a simple thing.

```scene
title check.report(): the search always begins at the bottom
o box 0,0 "the object" "DiskCheck, name=root"
d gear 50,0 "DiskCheck" "has run"
p gear 100,0 "Check" "has report"
step `check.report()`: Python asks the object, and then its class `DiskCheck`. There is no `report`. | o>d "report?" gray | hi d
step So it asks the parent. `Check` has it, and it runs, with our object as `self`. | d>p "report?" blue | hi p
step In `report` stands `self.run()`. The search begins **again at the object**, not in `Check`. | p>o "self.run()" orange | hi o
step `DiskCheck` has a `run`. It wins, although `Check` has one, too. | o>d "run!" green | hi d
```

A parent with missing parts is better written with the module `abc` (*abstract base class*). Then Python refuses to create an incomplete object, and not only the call fails:

```python title="abstract.py"
from abc import ABC, abstractmethod


class Check(ABC):
    @abstractmethod
    def run(self): ...


class Lazy(Check):
    pass


Lazy()
```

```text
Traceback (most recent call last):
  File "/home/mira/python/abstract.py", line 13, in <module>
    Lazy()
    ~~~~^^
TypeError: Can't instantiate abstract class Lazy without an implementation for abstract method 'run'
```

The three dots in `def run(self): ...` are not something that was cut out. `...` is a real value in Python and stands here for an empty body, like `pass`. A block of one short line may stand directly behind the colon.

`NotImplementedError` is still right in two cases: if the method is **optional** and only some children have it, or if objects of the parent itself are needed.

### Several parents, and what `super()` really means

A class may have more than one parent. This is mostly used for **mixins**: small classes that add one ability and are no complete thing themselves.

```python title="mixins.py"
class Store:
    def save(self, item):
        print("  store:", item)


class Logged(Store):
    def save(self, item):
        print("  log: saving")
        super().save(item)


class Checked(Store):
    def save(self, item):
        if not item:
            raise ValueError("nothing to save")
        print("  check: fine")
        super().save(item)


class OrderStore(Logged, Checked):
    pass


print([c.__name__ for c in OrderStore.__mro__])
OrderStore().save("2 coffee")
```

```text
['OrderStore', 'Logged', 'Checked', 'Store', 'object']
  log: saving
  check: fine
  store: 2 coffee
```

Look at the output closely. `Logged` calls `super().save(...)`, and its parent is `Store`. But `Checked` runs next! So `super()` does **not** mean "my parent".

For each class, Python makes one fixed list: in which order it searches. This is the **MRO**, the *method resolution order*. You see it in `__mro__`. The rules are simple: a child before its parents, parents from left to right, and a common parent only once, after all its children. **`super()` means: the next one in this list**, and it is the list of the real object, here an `OrderStore`.

```scene
title One list, and everybody calls the next one
a gear 0,0 "OrderStore" "has no save"
b gear 25,1 "Logged" "log, super()"
c gear 50,0 "Checked" "check, super()"
d disk 78,1 "Store" "saves"
o box 100,0 "object" "the end"
step `save` is not in `OrderStore`. The next one in the list is `Logged`. | a>b "" blue | hi b
step `super()` in `Logged` means "the next one in the list". For this object, it is `Checked`, a class that `Logged` does not even know. | b>c "super()" orange | hi c
step The next one is `Store`, the common parent. It comes only once, although two classes have it as a parent. | c>d "super()" green | hi d
```

Three pieces of advice:

- Every class in such a chain calls `super()`, with the same arguments. If one forgets it, all behind it are skipped without an error.
- The order matters. With `class OrderStore(Checked, Logged)`, the check comes first, and nothing is logged for an empty order.
- If the wishes contradict each other, for example `class User(Model, Audited)` where `Audited` is itself a child of `Model`, Python refuses: `TypeError: Cannot create a consistent method resolution order (MRO)`. Write the more special class first.

:::caution[Do not inherit from `dict` or `list`]
It looks so easy: a dictionary that makes all names small. But the built-in types are written in C, and their other methods do not call your version:

```python title="lowerdict.py"
from collections import UserDict


class Lower(dict):
    def __setitem__(self, name, value):
        super().__setitem__(name.lower(), value)


class Better(UserDict):
    def __setitem__(self, name, value):
        super().__setitem__(name.lower(), value)


for kind in [Lower, Better]:
    settings = kind(HOST="a")
    settings["Port"] = 80
    settings.update(DEBUG=True)
    print(kind.__name__, dict(settings))
```

```text
Lower {'HOST': 'a', 'port': 80, 'DEBUG': True}
Better {'host': 'a', 'port': 80, 'debug': True}
```

Only one of three ways went through `Lower.__setitem__`. `collections.UserDict` and `UserList` are made for inheriting. Or use the next idea: contain a dictionary instead of being one.
:::

### Composition: something has something

The other way to combine: an object **contains** another one. A car is not a special engine. It **has** one.

```python title="compose.py"
class Mail:
    def send(self, text):
        print("mail:", text)


class Silent:
    def send(self, text):
        pass


class Monitor:
    def __init__(self, checks, channel):
        self.checks = checks
        self.channel = channel

    def run(self):
        for name, ok in self.checks.items():
            if not ok:
                self.channel.send(f"{name} failed")


Monitor({"disk": True, "web": False}, Mail()).run()
Monitor({"disk": True, "web": False}, Silent()).run()
```

```text
mail: web failed
```

`Monitor` does not know how a message is sent. It gets a `channel` and only knows that this thing can `send`. In a test, you hand in one that sends nothing. For chat messages, you write a third class, and `Monitor` stays as it is. This handing in from outside is called **dependency injection**. The word is larger than the idea.

```scene
title Inheritance ties, composition plugs
m gear 0,0.7 "Monitor" "needs send()"
a letter 100,0 "Mail"
b voip 100,0.9 "Chat"
c sleep 100,1.8 "Silent" "for tests"
step `Monitor` has a socket: something with `send`. | | hi m
step In daily work, `Mail` is plugged in. | m>a "send" blue | hi a
step For the new team, `Chat`. Not one line of `Monitor` changes. | m>b "send" green | hi b
step In a test, nobody should get a message. | m>c "send" gray | hi c
```

Which one? Ask: **"Is every B really an A, in every situation?"** If you hesitate, use composition. Deep family trees are hard to change, because each change in a parent hits all the children. Many experienced people use inheritance for one level at most, and often only for exceptions and for parents from a library.

### When not to write a class

- A function with some arguments does the job.
- The class has only `__init__` and one more method. Then it is a function in disguise.
- You only need to keep data together, without rules: data class or named tuple.
- There is only one object of it, ever: a module with functions is enough.

Write a class when **several functions share the same data**, and rules must hold for them.

## Worked example

**Problem:** a service that is called too often gets into trouble. We want an object that allows at most N calls per time window, and refuses further ones.

1. **Which data?** The limit, the length of the window, and the times of the last calls.
2. **Which rule?** Never more than N times within the window. Nobody but the object may change the list of times. So: a class.
3. **What makes it hard to test?** The clock. A test should not wait for 60 seconds. So the clock is handed in, composition again:

   ```python title="limiter.py"
   import time
   from collections import deque


   class Limiter:
       """Allow at most limit calls within window seconds."""

       def __init__(self, limit, window, clock=time.monotonic):
           if limit < 1:
               raise ValueError(f"limit must be at least 1, got {limit}")
           self.limit = limit
           self.window = window
           self._clock = clock
           self._calls = deque()

       def allow(self):
           """Return True if this call is allowed, and count it."""
           now = self._clock()
           while self._calls and self._calls[0] <= now - self.window:
               self._calls.popleft()
           if len(self._calls) >= self.limit:
               return False
           self._calls.append(now)
           return True


   times = iter([0, 1, 2, 9, 10.5, 11.5])
   limiter = Limiter(2, 10, clock=lambda: next(times))
   print([limiter.allow() for _ in range(6)])
   ```

   ```text
   [True, True, False, False, True, True]
   ```

4. **Check by hand:** at 0 and 1, allowed. At 2 and 9, there are already two calls in the last 10 seconds, so no. At 10.5, the call from 0 has fallen out: yes. At 11.5, the one from 1 has fallen out, too: yes.
5. **Why `time.monotonic` and not `time.time`?** The normal clock can jump, when somebody or a time server sets it. `monotonic` only goes forward. For durations, always use it.

   The same clock solves another problem. A job that works and then does `sleep(60)` does not run every 60 seconds. It runs every 60 seconds **plus the time of the work**, and drifts away. Calculate the next moment instead: `next_run = start + n * 60`, and sleep only for `next_run - time.monotonic()`, if this is still more than 0.

This is a real part of real systems: a *sliding window rate limiter*. In stage 8, you build one for several machines.

## Demo lab

Files are in
[`labs/programming/python/13-classes`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/13-classes).

You write `cafe.py` with two classes for the tables of the Blue Cup. The check imports it.

1. `Order` is a frozen data class with `item` (a text) and `price` (whole cents). A negative price raises a `ValueError`. (Hint: the method `__post_init__(self)` runs directly after the creation.)
2. `Table(number)` begins with no orders and the state `"open"`.
3. `table.add(order)` adds an order. If the table is already paid, it raises a `ValueError`.
4. `table.total` is a property with the sum in cents.
5. `table.pay(amount)` gives the change back and sets the state to `"paid"`. Too little money raises a `ValueError`, and the table stays open. Paying a second time raises a `ValueError`, too.
6. `table.state` can be read, but not set from outside.
7. `table.orders` gives a **tuple** of the orders. So nobody can sneak something in with `append`.
8. `python3 check.py ~/python/cafe.py`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```python title="cafe.py" norun
from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    """One thing that a guest has ordered. The price is in cents."""

    item: str
    price: int

    def __post_init__(self):
        if self.price < 0:
            raise ValueError(f"price must not be negative, got {self.price}")


class Table:
    """A table with its orders. It can be paid once."""

    def __init__(self, number):
        self.number = number
        self._orders = []
        self._state = "open"

    @property
    def state(self):
        return self._state

    @property
    def orders(self):
        return tuple(self._orders)

    @property
    def total(self):
        return sum([order.price for order in self._orders])

    def _check_open(self):
        if self._state != "open":
            raise ValueError(f"table {self.number} is already paid")

    def add(self, order):
        self._check_open()
        self._orders.append(order)

    def pay(self, amount):
        """Close the table and return the change."""
        self._check_open()
        if amount < self.total:
            raise ValueError(f"table {self.number}: {self.total - amount} cents are missing")
        self._state = "paid"
        return amount - self.total
```

</details>

## Exercises

**Recall**

1. What is the difference between a class and an object?
2. What is `self`, and who gives it to the method?
3. What does `@dataclass` write for you?

**Apply**

4. Write a class `Counter2` with `up()`, `down()` and `value`. The value never goes below 0.
5. Write a data class `Server` with `name`, `cpus` and `tags` (an empty list by default), and sort a list of servers by their CPUs.
6. Give the `Server` a class method `from_dict(data)` that accepts a dictionary with these keys.

**Troubleshoot**

7. `TypeError: Table.order() takes 1 positional argument but 2 were given`. The call is `one.order("tea")`. What is missing?
8. A child class has its own `__init__`, and later `AttributeError: 'DiskCheck' object has no attribute 'name'`. Why?
9. Two different objects with the same data are not equal, and `print` shows `<__main__.Order object at 0x7f...>`. What is the quickest cure?

**Design**

10. You have `save_to_disk`, `save_to_s3` and `save_to_database`. How do you design this so that the rest of the program does not care?
11. `class Employee(Person)`, `class Guest(Person)`. Lena is an employee, and on Sundays she is a guest. What is the problem, and what is better?
12. A script of 40 lines reads a file and prints a sum. A colleague suggests four classes. What do you answer?

<details>
<summary>Solutions</summary>

1. The class describes data and methods, once. An object is one concrete thing of this kind, with its own data.
2. The object before the dot. Python puts it into the first place.
3. `__init__`, `__repr__` for a readable output, and `__eq__` for `==`. With options, more.
4. ```python
   class Counter2:
       def __init__(self):
           self._value = 0

       @property
       def value(self):
           return self._value

       def up(self):
           self._value += 1

       def down(self):
           self._value = max(0, self._value - 1)

   c = Counter2()
   c.up()
   c.down()
   c.down()
   print(c.value)
   ```

   ```text
   0
   ```

5. ```python title="server.py"
   from dataclasses import dataclass, field

   @dataclass
   class Server:
       name: str
       cpus: int
       tags: list[str] = field(default_factory=list)

       @classmethod
       def from_dict(cls, data):
           return cls(data["name"], data["cpus"], list(data.get("tags", [])))

   servers = [Server("beans", 4), Server.from_dict({"name": "web1", "cpus": 2})]
   print(sorted(servers, key=lambda s: s.cpus))
   ```

   ```text
   [Server(name='web1', cpus=2, tags=[]), Server(name='beans', cpus=4, tags=[])]
   ```

6. See `from_dict` above. `cls(**data)` is shorter, but it fails with an unknown key. `list(...)` copies the tags, so that the object does not share the list with the dictionary.
7. The `self` in the `def` line: `def order(self, item):`.
8. The child's `__init__` replaces the one of the parent. Call `super().__init__(name)` in it.
9. `@dataclass`.
10. Three classes with the same method, for example `save(name, data)`. The program gets one of them handed in. In a test, a fourth one that keeps everything in a dictionary.
11. With inheritance, a person has exactly one kind, for life. Better: a `Person` **has** roles, a set such as `{"employee", "guest"}`, or an object for the contract.
12. Two functions and a `main`. Classes are for shared data with rules. There are none here.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory manages the stock of the storage room:

```python title="broken.py" norun
class Article:
    history = []

    def __init__(self, name, stock):
        self.name = name
        self.stock = stock

    def take(self, amount):
        if amount < self.stock:
            self.stock -= amount
            self.history.append(-amount)
        else:
            raise ValueError(f"only {self.stock} left")

    @property
    def is_low(self):
        return self.stock < 10


class Perishable(Article):
    def __init__(self, name, stock, days):
        self.days = days

    def is_low(self):
        return self.stock < 20


cups = Article("cups", 50)
milk = Perishable("milk", 15, days=4)
cups.take(50)
milk.take(1)
print(cups.name, cups.stock, cups.history)
print(milk.name, milk.stock, milk.history)
print("order milk:", milk.is_low)
```

**What Lena reports:** "I cannot take the last 50 cups. And milk does not work at all."

The right output:

```text title="Example run"
cups 0 [-50]
milk 14 [-1]
order milk: True
```

<details>
<summary>Solution</summary>

1. `amount < self.stock` refuses the last ones. It must be `<=`.
2. `Perishable.__init__` does not call the parent: `super().__init__(name, stock)`.
3. `history = []` belongs to the class, so both articles share it. Move it into `__init__` as `self.history = []`.
4. In the child, `@property` is missing above `is_low`. So `milk.is_low` is a method object, which is always true, and `print` shows `<bound method ...>`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the name of the method that runs when a new object is created.
= __init__
= __init__()
! Two underscores on each side.

? What is `self` in `one.bill()`?
- The class `Table`
+ The object `one`
- The result
! Python puts the object before the dot into the first place.

? Where do you create a list that belongs to one object?
- Directly in the class
+ In `__init__`, as `self.items = []`
- As a default value of a parameter
! A list in the class is shared by all objects.

? What does the underscore in `_state` mean?
+ Internal, please do not use it from outside
- Python forbids access from outside
- The value is a constant
! It is an agreement, not a lock.

? How do you read a property `percent` of `disk`?
- `disk.percent()`
+ `disk.percent`
- `disk["percent"]`
! It looks like an attribute, and is calculated at each access.

? What do you get from `@dataclass(frozen=True)`?
- Faster calculations
+ Objects whose attributes cannot be changed
- A copy on the disk
! They can also be keys of a dictionary.

? Type the call that reaches the `__init__` of the parent: `______.__init__(name)`.
= super()
! Without it, the attributes of the parent are missing.

? A monitor should send its messages by mail today and by chat tomorrow. What fits best?
- `class Monitor(Mail)`
+ Hand a channel object to the monitor
- Copy the class for each channel
! Composition: the monitor has a channel, and is none.

? In which order does Python look for `one.x`?
+ Object, class, parents
- Parents, class, object
- Class, object, parents
! The first hit wins. Only a property in the class goes before the object.

? When do you not need a class?
- When several functions share data with rules
+ When one function with arguments does the job
- When objects have a life with states
! A class with only `__init__` and one method is a function in disguise.
```

## Common mistakes

- **Forgetting `self.`** In a method, `orders.append(...)` looks for a global name.
- **Deep family trees.** After three levels, nobody knows where a method comes from.
- **Doing work in `__init__`**, such as network connections. Creating an object should be quick and safe. Give it a method `connect`, or a class method that says what it does.
- **A class that knows everything**, with 40 methods. Cut it by the reasons for which it would change.

## In production

- **The Kubernetes and AWS libraries** are full of classes. With `type(x)`, `help(type(x))` and `dir(x)` (all names in an object), you find your way without documentation.
- **Settings** as a frozen data class, read once at the start: then there is one place where they are checked, and nobody can change them while the program runs.
- **Memory:** with millions of small objects, `slots=True` often saves about a third. Stage 6 measures it.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | No classes and no inheritance. A `struct` has data, functions can be attached to it, and one struct can contain another: composition only |
| Rust | A `struct` and an `impl` block with its methods, no inheritance. `self`, `&self` or `&mut self` says exactly whether a method may change the object |
| Java | Nearly everything is a class. `private` is really enforced by the language |

## Oral questions

1. *What is an object, compared with a dictionary?* Strong answer: data plus methods, a type, rules in one place, search through the class. ([Mental model](#mental-model))
2. *Inheritance or composition?* Strong answer: "is a" in every situation against "has a", dependency of parent and child, exchange in tests. ([Composition](#composition-something-has-something))
3. *Why is a mutable class attribute dangerous?* Strong answer: shared, found through the class; `__init__` or `default_factory`. ([Attributes of the class](#attributes-of-the-class-and-the-trap))
4. *How do you make sure that an object is never in an invalid state?* Strong answer: check at creation, changes only through methods, read-only properties, frozen data. ([Rules](#rules-check-at-the-door))
5. *How do you test a class that uses the clock or the network?* Strong answer: hand these in, and give a fake one in the test. ([Worked example](#worked-example))

## Cheat sheet

| Task | How |
| --- | --- |
| Class | `class Table:` with `def __init__(self, number):` |
| Object, method | `t = Table(1)`, `t.bill()` |
| Calculated value | `@property` above `def total(self):` |
| Check while writing | `@total.setter` |
| Second way to create | `@classmethod` with `cls` |
| Data class | `@dataclass`, `@dataclass(frozen=True, slots=True)` |
| List as default | `field(default_factory=list)` |
| Changed copy | `dataclasses.replace(x, port=80)` |
| Child class | `class B(A):` and `super().__init__(...)` |
| Must be filled in | `class A(ABC):` with `@abstractmethod` |
| Fixed choices | `class State(Enum):` |

## Primary sources

- [Classes](https://docs.python.org/3/tutorial/classes.html)
- [`dataclasses`](https://docs.python.org/3/library/dataclasses.html), [`enum`](https://docs.python.org/3/library/enum.html), [`abc`](https://docs.python.org/3/library/abc.html)

```next
Your tables guard their own rules, and nobody pays twice any more.
But `print(table)` shows `<__main__.Table object at 0x7f3a...>`, `len(table)` is an error, and `for order in table` as well. The types of Python can do all this. Do they have secret rights?
/programming/python/14-data-model/ | The data model
```
