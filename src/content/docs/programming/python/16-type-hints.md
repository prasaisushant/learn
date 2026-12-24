---
title: Type hints
description: Write down which types you expect, let mypy find mistakes before the start, and use None safely, protocols, generics, TypedDict and Literal.
sidebar:
  label: Type hints
  order: 16
---

*Tested with Python 3.14.6 and mypy 2 on Linux. Time: about 75 minutes with the lab.*

```story
The new colleague is called Sam, and Sam is good. In the first week, Sam changed `find_table`, so that it gives `None` if there is no such table. A sensible change.
In eleven other places, the program goes on with the result as if there were always a table.
Python said nothing. The tests said nothing. On Saturday, a guest said something.
```

```guess
? A function is written as `def tax(price: float) -> float`. You call `tax("ten")`. When does Python notice the wrong type?
- Before the start
- At the call, because of the hint
+ Only if something in the function does not work with a text
! Python itself ignores the hints. A second program must read them. Today you meet it.
```

## The basics first

### A label on the box

In the storage room, there are boxes with labels: "cups, 20 pieces". The label does not stop you from putting plates into the box. But whoever reads it knows what should be in it. And a careful person who goes through the room once a day finds each wrong box at once.

**Type hints are the labels.** And the careful person is a program, a *type checker*. You know the notation from the page about [functions](/programming/python/08-functions/#type-hints):

```python title="tables.py"
def find_table(number: int, tables: dict[int, str]) -> str | None:
    """Return the name of the guest, or None."""
    return tables.get(number)


guests = {4: "Anna", 7: "Ben"}
print(find_table(4, guests).upper())
print(find_table("7", guests))
```

```text
ANNA
None
```

It runs, and the second line is even wrong without any message: `"7"` is a text, the keys are numbers, so nobody is found.

### Let somebody check it

The best-known checker is **mypy**. It does not come with Python. You install it into a directory of its own, a *virtual environment*. Stage 3 explains it. For now, these two lines are enough:

```bash norun
python3 -m venv ~/python/venv
~/python/venv/bin/pip install mypy
```

(If Ubuntu says that `ensurepip` is not available, run `sudo apt install python3-venv` first.) Then:

```bash norun
source ~/python/venv/bin/activate
mypy tables.py
```

The first line switches the environment on for this terminal, so that the command `mypy` is found. In a new terminal, you must repeat it. The second line prints:

```text
tables.py:7: error: Item "None" of "str | None" has no attribute "upper"  [union-attr]
tables.py:8: error: Argument 1 to "find_table" has incompatible type "str"; expected "int"  [arg-type]
Found 2 errors in 1 file (checked 1 source file)
```

**mypy has not run the program.** It has only read it. Look at what it found:

1. Line 7: `find_table` can give `None`, and `None` has no `upper`. With table 5, the program would crash. That is exactly Sam's bug.
2. Line 8: the first argument should be a number, and is a text.

The word in square brackets at the end is the name of the rule. With it, you can search for an explanation.

```scene
title The checker reads, Python runs
f file 0,0.7 "tables.py" "with type hints"
m eye 60,0 "mypy" "only reads"
p gear 60,1.4 "python3" "only runs"
y person 100,0 "You" "before the start"
g cafe 100,1.4 "The guest" "on Saturday"
step You run the checker, after each change or in the pipeline. | f>m "reads the labels" blue | hi m
step It finds what does not fit together, in all files at once. | m>y "2 errors" green | hi y
step Python ignores the labels, and runs. | f>p "runs" gray | hi p
step What nobody checked before is found by somebody else. | p>g "crash" red | hi g
```

:::tip[First visit?]
Learn the hints for simple types, for lists and dictionaries, and `X | None`. Then run mypy on your own programs of this stage. Protocols and generics are for larger programs.
:::

## Why this matters

A provider library changed: `list_servers()` used to give a list of texts, and now it gives a list of objects. A cleaning tool compared `if server in keep_list`. An object is never equal to a text, so **no** server was in the list of those to keep. The tool wanted to delete everything. A limit of 10 deletions per run was the only thing that saved the company.

A type checker in its strict mode (`mypy --strict`, you will see it below) would have shown one red line: comparison between things that can never be equal. It takes seconds, and it runs before anything happens.

## Objectives

After this page you can:

- annotate functions, collections, and values that may be missing
- run mypy and read its messages
- explain "narrowing", and handle `None` correctly
- describe dictionaries and fixed choices exactly
- use a protocol instead of inheritance, and write a simple generic function
- introduce types step by step into an old program

## Prerequisites

- [Functions](/programming/python/08-functions/), [Classes](/programming/python/13-classes/), [The data model](/programming/python/14-data-model/): duck typing

## Mental model

```mermaid
flowchart LR
  O["Outside: files, network, users"] -->|"unknown, check it here"| B["Border: parse and validate"]
  B -->|"known types"| I["Inside: the checker proves that all parts fit"]
```

Hints prove nothing about data from **outside**. A JSON file does not read your labels. So check once, at the border, and turn the data into a clear type, such as a data class. Behind the border, you can trust the types, and mypy watches over them.

## In depth

### The vocabulary

| Hint | Meaning |
| --- | --- |
| `int`, `float`, `str`, `bool`, `bytes` | Simple types. Where `float` is expected, an `int` is fine, too |
| `list[str]` | A list of texts |
| `dict[str, int]` | A dictionary: the type of the keys, the type of the values |
| `set[int]` | A set |
| `tuple[str, int]` | Exactly two entries, of these types |
| `tuple[int, ...]` | Any number of `int` |
| `int \| str` | One or the other |
| `str \| None` | A text or nothing. In older code: `Optional[str]` |
| `Path`, `datetime`, your own class | Every class is a type |
| `Callable[[int, str], bool]` | A function that gets an `int` and a `str`, and gives a `bool` |
| `Any` | Anything. The checker looks away |
| `object` | Anything, but you may do nothing special with it before you have checked |
| `-> None` | The function gives nothing back |

For parameters, be generous. For results, be exact. If a function only loops over something, `Iterable[str]` is better than `list[str]`, because then a set, a tuple and a generator are welcome, too:

```python title="generous.py"
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence


def longest(names: Iterable[str]) -> str:
    return max(names, key=len)


def apply(action: Callable[[str], str], names: Sequence[str]) -> list[str]:
    return [action(name) for name in names]


def lines(text: str) -> Iterator[str]:
    yield from text.splitlines()


def show(settings: Mapping[str, int]) -> None:
    for name, value in settings.items():
        print(name, value)


print(longest({"db1", "beans"}), apply(str.upper, ["a", "b"]), list(lines("x\ny")))
show({"port": 80})
```

```text
beans ['A', 'B'] ['x', 'y']
port 80
```

| Type from `collections.abc` | What it promises |
| --- | --- |
| `Iterable[T]` | `for` works |
| `Sequence[T]` | Also `len` and an index, but no change. Lists, tuples, texts |
| `Mapping[K, V]` | Like a dictionary, but read-only |
| `Iterator[T]` | What a generator function gives back |

`Sequence` and `Mapping` also say: **"I will not change what you give me."** mypy checks that you keep this promise.

This promise has a practical side. A function with `values: list[float]` refuses a `list[int]`, and that surprises everybody. The reason: the function could append `2.5`, and the owner's list of whole numbers would be spoiled. With `Sequence[float]`, a `list[int]` is welcome, since nothing can be put in. So if mypy refuses a list, take `Sequence`.

These names are not only hints. They are real parents. If your class inherits from `collections.abc.Sequence` and has `__getitem__` and `__len__`, you get the loop, `in`, `reversed`, `index` and `count` for free.

### Variables: usually no hint needed

mypy finds out most things by itself. `count = 0` is an `int`, everybody sees that. A hint is needed when an empty container begins:

```python title="empty.py"
totals: dict[str, int] = {}
names = []
print(totals, names)
```

```bash
mypy empty.py
```

```text
empty.py:2: error: Need type annotation for "names" (hint: "names: list[<type>] = ...")  [var-annotated]
Found 1 error in 1 file (checked 1 source file)
```

### Narrowing: the checker follows your thoughts

```python title="narrow.py"
def port_of(settings: dict[str, str]) -> int:
    text = settings.get("port")
    reveal_type(text)
    if text is None:
        raise ValueError("the port is missing")
    reveal_type(text)
    return int(text)
```

```bash
mypy narrow.py
```

```text
narrow.py:3: note: Revealed type is "str | None"
narrow.py:6: note: Revealed type is "str"
Success: no issues found in 1 source file
```

`reveal_type` is a question to mypy: "What do you think this is?" Only mypy knows this name. If you run the file with `python3`, you get a `NameError`. So remove it after looking. Before the `if`, `text` is a text or `None`. After it, `None` is impossible, because then the function would be over. mypy has understood this. It is called **narrowing**. It works with `is None`, `isinstance`, `==`, `in`, `match`, and an early `return` or `raise`.

If you put the test into a function of your own, mypy does not see it. Then say it in the hint of the result: `def is_text(x: object) -> TypeIs[str]:` (from `typing`) means "if this gives `True`, `x` is a `str`, and otherwise it is not". mypy believes you and does not check the body. The older `TypeGuard[str]` says something only about the `True` case.

So the usual answer to an error with `None` is not a trick, but an honest question: **what should happen if there is nothing?** Decide, write it down, and mypy is satisfied.

:::caution[Do not silence it with `assert` or `cast` without thinking]
`assert table is not None` makes mypy quiet, and at runtime it is a check. That is fine, if it can really never be `None`. `cast(str, x)` only claims something and checks nothing. `# type: ignore` switches off the message for a line. If you need it, add the name of the rule and a reason: `# type: ignore[arg-type]  # wrong hint in library x, version 2.1`.
:::

### Fixed choices: `Literal`, and dictionaries: `TypedDict`

```python title="exact.py"
from typing import Literal, TypedDict

Level = Literal["ok", "warning", "critical"]


class Alarm(TypedDict):
    server: str
    level: Level
    value: float


def send(alarm: Alarm) -> None:
    print(alarm["server"], alarm["level"])


send({"server": "beans", "level": "warning", "value": 91})
send({"server": "beans", "level": "warn", "value": 91})
send({"server": "beans", "level": "ok"})
```

```bash
mypy exact.py
```

```text
exact.py:17: error: Incompatible types (expression has type "Literal['warn']", TypedDict item "level" has type "Literal['ok', 'warning', 'critical']")  [typeddict-item]
exact.py:18: error: Missing key "value" for TypedDict "Alarm"  [typeddict-item]
Found 2 errors in 1 file (checked 1 source file)
```

- `Literal[...]` allows only these values. A typing mistake is found at once.
- `TypedDict` describes a dictionary with fixed keys, for example the answer of an API. At runtime, it is a completely normal dictionary.
- If a key may be missing, write `note: NotRequired[str]` (from `typing`), and read it with `alarm.get("note")`. This is not the same as `note: str | None`: there, the key must be present, and its value may be `None`.

For your own data inside the program, a data class is usually better. `TypedDict` is for dictionaries that somebody else gives you.

Two whole numbers can mean very different things. `NewType` keeps them apart: after `TableId = NewType("TableId", int)`, a function with the parameter `table: TableId` refuses a simple `int`, and you must write `TableId(7)`. When the program runs, it is only an `int`.

A name for a longer type, as `Level` here, can also be written with the statement `type`: `type Level = Literal["ok", "warning"]`, since Python 3.12.

### `match` with all cases

```python title="all_cases.py"
from typing import Literal, assert_never

Level = Literal["ok", "warning", "critical"]


def icon(level: Level) -> str:
    match level:
        case "ok":
            return "."
        case "warning":
            return "!"
        case _:
            assert_never(level)
```

```bash
mypy all_cases.py
```

```text
all_cases.py:13: error: Argument 1 to "assert_never" has incompatible type "Literal['critical']"; expected "Never"  [arg-type]
Found 1 error in 1 file (checked 1 source file)
```

`assert_never` says: "Nobody can arrive here." mypy checks this claim and finds that `"critical"` still can. (`Never` in the message is the type without any value. "Expected Never" means: something can still arrive.) If it happens while the program runs, `assert_never` raises an `AssertionError`. If somebody adds a new level next year, mypy shows **all** places that must be extended. For large programs, this is worth gold.

### Protocols: the type of a duck

On the page about classes, the `Monitor` needed "something with `send`". How do you write this as a type, without a common parent?

```python title="proto.py"
from typing import Protocol


class Channel(Protocol):
    def send(self, text: str) -> None: ...


class Mail:
    def send(self, text: str) -> None:
        print("mail:", text)


class Broken:
    def send(self, text: int) -> None:
        print(text)


def alarm(channel: Channel) -> None:
    channel.send("disk is full")


alarm(Mail())
alarm(Broken())
```

```bash
mypy proto.py
```

```text
proto.py:23: error: Argument 1 to "alarm" has incompatible type "Broken"; expected "Channel"  [arg-type]
proto.py:23: note: Following member(s) of "Broken" have conflicts:
proto.py:23: note:     Expected:
proto.py:23: note:         def send(self, text: str) -> None
proto.py:23: note:     Got:
proto.py:23: note:         def send(self, text: int) -> None
Found 1 error in 1 file (checked 1 source file)
```

`Mail` does not mention `Channel` anywhere. It fits, because it has the right method. That is duck typing, but checked. For a program that should be easy to test, protocols are the best way to describe what a part **needs** from the outside. (`...` as a body means: "nothing here, only the form counts".)

A method also fits if it accepts **more** than the protocol asks for, for example with an extra argument that has a default.

Can you ask at runtime? `isinstance(x, Channel)` is an error at first. With `@runtime_checkable` (from `typing`) above the protocol, it works. But then Python only looks whether there is something with the **name** `send`. It does not look at the arguments. `Broken` would pass this test, and fail at the call. So this is a help for messages and no replacement for mypy.

### Generics: the same type comes out

```python title="generic.py"
from collections.abc import Iterable


def first[T](items: Iterable[T], default: T) -> T:
    """Return the first entry, or the default."""
    for item in items:
        return item
    return default


class Stack[T]:
    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        return self._items.pop()


reveal_type(first([1, 2], 0))
reveal_type(first(["a"], "-"))
orders = Stack[str]()
orders.push("tea")
orders.push(5)
```

```bash
mypy generic.py
```

```text
generic.py:22: note: Revealed type is "int"
generic.py:23: note: Revealed type is "str"
generic.py:26: error: Argument 1 to "push" of "Stack" has incompatible type "int"; expected "str"  [arg-type]
Found 1 error in 1 file (checked 1 source file)
```

**In plain words:** with `Any`, you would say "something goes in, something comes out". `T` says "**the same** kind that goes in comes out". `T` is a placeholder. With a function, mypy fills it in at each call. With a class, you say it yourself: `Stack[str]()` is a stack for texts. (Python itself ignores the `[str]`.) The brackets `[T]` behind the name exist since Python 3.12. In older code, you see `T = TypeVar("T")`.

A limit is possible: `def largest[T: (int, float)](...)` allows only these two, and `[T: Sized]` everything that has a `len`.

Generic types have a direction, and there are names for it, which you will find in messages and documentation:

| Name | Which types | In plain words |
| --- | --- | --- |
| Covariant | Only give something out: `Iterable`, `Sequence` | A source of apples is also a source of fruit |
| Contravariant | Only take something in: the arguments of a `Callable` | A bin for all fruit is also a bin for apples |
| Invariant | Both: `list`, `dict` | A box for apples is not a box for fruit, since somebody would put a pear in |

The same thinking applies to a method in a child class: it must accept at least everything that the method of the parent accepts. Otherwise mypy reports `[override]`.

Sometimes the type of the result depends on the arguments. Then write several heads with `@overload`, and one body:

```python title="overloads.py"
from typing import overload

SETTINGS = {"port": "8080"}


@overload
def setting(name: str) -> str | None: ...
@overload
def setting(name: str, default: str) -> str: ...
def setting(name: str, default: str | None = None) -> str | None:
    return SETTINGS.get(name, default)


reveal_type(setting("port"))
reveal_type(setting("port", "80"))
```

```bash
mypy overloads.py
```

```text
overloads.py:14: note: Revealed type is "str | None"
overloads.py:15: note: Revealed type is "str"
Success: no issues found in 1 source file
```

The heads are only for mypy. When the program runs, only the last function counts.

A decorator needs one more thing. The wrapper should accept the same arguments as the original. `P` stands for all of them. `P.args` are the ones by position, `P.kwargs` the ones by name, and `R` is the type of the result:

```python title="deco_types.py"
import functools
from collections.abc import Callable


def logged[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @functools.wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        print("calling", function.__name__)
        return function(*args, **kwargs)
    return wrapper


@logged
def add(a: int, b: int) -> int:
    return a + b


add(1, "2")
```

```bash
mypy deco_types.py
```

```text
deco_types.py:18: error: Argument 2 to "add" has incompatible type "str"; expected "int"  [arg-type]
Found 1 error in 1 file (checked 1 source file)
```

You do not have to write this from memory. Copy it when you need it.

If the decorator hands in an extra first argument, such as a connection, this is `Callable[Concatenate[Connection, P], R]` for the function that comes in, and `Callable[P, R]` for the one that goes out. And in quick code, you will see `Callable[..., Any]`: any arguments, any result, nothing is checked.

### How strict?

By default, mypy skips functions without any hints. That is good for the beginning, and it is a trap: an old file without hints always shows "Success".

```python title="old.py"
def broken(a, b):
    return a + b + "x" + 5


broken(1, 2)
```

```bash
mypy old.py
mypy --strict old.py
```

```text
Success: no issues found in 1 source file
old.py:1: error: Function is missing a type annotation  [no-untyped-def]
old.py:5: error: Call to untyped function "broken" in typed context  [no-untyped-call]
Found 2 errors in 1 file (checked 1 source file)
```

The settings belong into the file `pyproject.toml`, so that everybody in the team uses the same ones:

```toml
[tool.mypy]
strict = true

[[tool.mypy.overrides]]
module = "old_reports.*"
ignore_errors = true
```

This format is called TOML, and it looks like this:

| Line | Meaning |
| --- | --- |
| `[tool.mypy]` | Here begin the settings for mypy |
| `strict = true` | One setting: name, `=`, value |
| `[[tool.mypy.overrides]]` | Double brackets: here begins **one entry of a list**. You can have several such blocks |
| `module = "old_reports.*"` | For which modules this entry is. `*` means everything below |
| `ignore_errors = true` | Show no messages for them |

More about TOML is on the page about [data formats](/programming/python/24-data-formats/).

`strict` is a bundle of about a dozen switches. One of them is `warn_unused_ignores`: it reports each `# type: ignore` that is no longer needed. So old exceptions do not pile up.

For a new project, begin with `strict = true`. For an old one, go in steps:

1. Run mypy as it is, and repair what it finds. There are usually real bugs among it.
2. Put it into the pipeline, so that it does not get worse.
3. Write hints for the parts that many others use first. There, each hint helps the most.
4. Switch on `strict` module by module.

Other checkers are Pyright, which many editors use, and newer, very fast ones written in Rust. They read the same hints, and sometimes judge differently in details. Choose one for the pipeline.

### What hints do at runtime

Nothing, unless somebody looks at them. They are stored, and a program can read them:

```python title="runtime.py"
from dataclasses import dataclass, fields


@dataclass
class Server:
    name: str
    cpus: int


print([(f.name, f.type.__name__) for f in fields(Server)])
print(Server(name=5, cpus="many"))
```

```text
[('name', 'str'), ('cpus', 'int')]
Server(name=5, cpus='many')
```

`fields` gives a description of each attribute of a data class, with its name and type. Even a data class accepts nonsense.

Two more things about the runtime:

- What is **in** a list cannot be asked. `isinstance(x, list[int])` is a `TypeError`. Write `isinstance(x, list) and all([isinstance(i, int) for i in x])`.
- Since Python 3.14, hints are evaluated only when somebody asks for them. So a class can use its own name in a hint, without quotes. The other side: a hint with a typing mistake, such as `name: strr`, is no error at the start. mypy finds it. But some libraries use the hints to really check and convert data: **Pydantic** and **FastAPI**. You will use them in stage 7, at the border to the outside.

```fact
The largest programs in Python would hardly be possible without this.
Dropbox had more than four million lines of Python and began to add types when nobody could remember any more which function gives what. The author of Python himself worked on mypy there.
```

## Worked example

**Problem:** this function has worked for a year. Sam wants to use it and asks: "What do I have to hand in, and what do I get?" Nobody knows for certain.

```python title="untyped.py"
def summarize(data, limit=None):
    result = {}
    for item in data:
        if limit and item["used"] < limit:
            continue
        result.setdefault(item["region"], []).append(item["name"])
    return result


print(summarize([{"name": "beans", "region": "eu", "used": 91}], limit=80))
```

```text
{'eu': ['beans']}
```

1. **What goes in?** Look at what the function does with it. `for item in data`: something to loop over. `item["used"]`, `["region"]`, `["name"]`: dictionaries with these keys. So a `TypedDict`.
2. **What comes out?** Region to list of names: `dict[str, list[str]]`.
3. **`limit`** is a number or `None`.
4. **Write it down, and ask the checker:**

   ```python title="typed.py"
   from collections.abc import Iterable
   from typing import TypedDict


   class Disk(TypedDict):
       name: str
       region: str
       used: float


   def summarize(data: Iterable[Disk], limit: float | None = None) -> dict[str, list[str]]:
       """Return the names of the disks per region, only those from the limit on."""
       result: dict[str, list[str]] = {}
       for item in data:
           if limit is not None and item["used"] < limit:
               continue
           result.setdefault(item["region"], []).append(item["name"])
       return result


   print(summarize([{"name": "beans", "region": "eu", "used": 91}], limit=80))
   ```

   ```bash
   python3 typed.py
   mypy --strict typed.py
   ```

   ```text
   {'eu': ['beans']}
   Success: no issues found in 1 source file
   ```

5. **What did I notice while writing?** `if limit` treated a limit of 0 like "no limit". Here, the result is the same, since nothing is below 0. But the question "what does 0 mean?" came only because I had to write down the type. This happens often: hints find bugs in your **thinking**.
6. **Sam's question is answered** by one line. And the editor shows it, while Sam is typing.

## Demo lab

Files are in
[`labs/programming/python/16-types`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/16-types).

1. Copy `kitchen.py` into `~/python`. It has no hints and three hidden bugs. Run it. It works, for the example data.
2. Run `mypy kitchen.py`. Expected: `Success: no issues found in 1 source file`. This says nothing, because there are no hints.
3. Add hints to all functions. What you should know: an order has an item, a table number and minutes. `find` may give nothing. `slowest` gets something to loop over.
4. Run `mypy --strict kitchen.py`. It finds two of the three bugs. The third one you find by asking yourself, for each function: what if there is nothing?
5. Repair them. If no order is found, `describe` gives the text `unknown order`. For an empty list, `slowest` gives `None`. The sum of the minutes is a number.
6. `python3 check.py ~/python/kitchen.py`. Expected: `6 of 6 correct`. The check looks at the behaviour, and at whether all functions have hints. It does not need mypy.

<details>
<summary>Solution</summary>

```python title="kitchen.py" norun
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass
class Order:
    item: str
    table: int
    minutes: int


def find(orders: Iterable[Order], table: int) -> Order | None:
    """Return the first order of a table, or None."""
    for order in orders:
        if order.table == table:
            return order
    return None


def describe(orders: Iterable[Order], table: int) -> str:
    """Return a text about the first order of a table."""
    order = find(orders, table)
    if order is None:
        return "unknown order"
    return order.item.upper()


def total_minutes(orders: Iterable[Order]) -> int:
    """Return the sum of all minutes."""
    return sum(order.minutes for order in orders)


def slowest(orders: Iterable[Order]) -> Order | None:
    """Return the order that takes longest, or None."""
    return max(orders, key=lambda order: order.minutes, default=None)


if __name__ == "__main__":
    orders = [Order("tea", 4, 3), Order("cake", 7, 12)]
    print(describe(orders, 4), total_minutes(orders), slowest(orders))
```

The three bugs: `describe` crashed for an unknown table. `total_minutes` gave a text. `slowest` crashed for an empty list. The last one is not found by mypy, but writing `-> Order | None` makes you ask the question. If you found it by yourself while writing the hints, the method has worked.

</details>

## Exercises

**Recall**

1. What does Python do with type hints at runtime?
2. What is the difference between `list[int]` and `tuple[int, int]`?
3. What is narrowing?

**Apply**

4. Write the head of a function that gets a list of paths and a function for filtering, and gives a dictionary from path to size.
5. Describe this answer of an API with a `TypedDict`: `{"id": 7, "status": "running", "ip": null}`. The status can only be `running` or `stopped`.
6. Write a protocol `Store` with `read(name)`, which gives bytes, and `write(name, data)`.

**Troubleshoot**

7. mypy says: `Item "None" of "Match[str] | None" has no attribute "group"`. What does it want from you? (`re.search` looks for a form in a text, and gives a `Match` or `None`. The next page is about it.)
8. mypy says "Success", although a function is obviously wrong. Name two possible reasons.
9. A function has the parameter `names: list[str]`, and mypy refuses a tuple. What do you change?

**Design**

10. Where in a program is it **not** enough to rely on hints?
11. You inherit 30,000 lines without hints. How do you begin?
12. A colleague writes `Any` everywhere, "so that mypy is quiet". What do you say?

<details>
<summary>Solutions</summary>

1. It stores them and ignores them. Libraries such as Pydantic can read them.
2. Any number of whole numbers in a list that can change, against exactly two in a tuple.
3. The checker follows the conditions in the code and knows afterwards more exactly which types are still possible.
4. `def sizes(paths: Iterable[Path], keep: Callable[[Path], bool]) -> dict[Path, int]:`
5. ```python
   from typing import Literal, TypedDict

   class Vm(TypedDict):
       id: int
       status: Literal["running", "stopped"]
       ip: str | None

   vm: Vm = {"id": 7, "status": "running", "ip": None}
   print(vm)
   ```

   ```text
   {'id': 7, 'status': 'running', 'ip': None}
   ```

6. ```python norun
   class Store(Protocol):
       def read(self, name: str) -> bytes: ...
       def write(self, name: str, data: bytes) -> None: ...
   ```

7. A search gives `None` if nothing fits. Handle this case first, with `if match is None:`, and then use `match.group()`.
8. The function has no hints and is skipped. Or an `Any` is involved, for example from a library without types, and everything that touches `Any` becomes `Any`.
9. `Iterable[str]` or `Sequence[str]`, because the function only reads.
10. At every border to the outside: files, network, environment variables, users, databases. There, you must really check.
11. Run mypy without strict and repair the findings. Put it into the pipeline. Then add hints from the inside out: first the small functions that everybody uses. New code only with hints. No big rewrite.
12. `Any` switches the checker off, and it spreads. `object` or a real type is honest. For a hard place, one `# type: ignore[rule]` with a reason is better, since you can find and count these.

</details>

## Break-fix scenario

Time limit: 20 minutes. Copy `broken.py` from the lab directory and run `mypy --strict broken.py` on it.

```python title="broken.py"
from dataclasses import dataclass


@dataclass
class Backup:
    server: str
    size_gb: float | None


def total_size(backups: list[Backup]) -> float:
    total = 0.0
    for backup in backups:
        total += backup.size_gb
    return total


def newest(names: dict[str, int]) -> str:
    return sorted(names.items(), key=lambda pair: pair[1])[-1]


def report(backups: list[Backup], limit: int = "100") -> str:
    if total_size(backups) > limit:
        return "too large"


backups = [Backup("beans", 40), Backup("web1", None)]
print(total_size(backups))
print(newest({"mon": 1, "tue": 2}))
print(report(backups))
```

```bash
mypy --strict broken.py
```

```text
broken.py:13: error: Unsupported operand types for + ("float" and "None")  [operator]
broken.py:13: note: Right operand is of type "float | None"
broken.py:18: error: Incompatible return value type (got "tuple[str, int]", expected "str")  [return-value]
broken.py:21: error: Missing return statement  [return]
broken.py:21: error: Incompatible default for parameter "limit" (default has type "str", parameter has type "int")  [assignment]
Found 4 errors in 1 file (checked 1 source file)
```

**What Lena reports:** "It crashes. And please do not only make the messages go away."

The size of a failed backup is `None` and counts as 0. The right output:

```text title="Example run"
40.0
tue
ok
```

<details>
<summary>Solution</summary>

1. `size_gb` can be `None`. Decide what that means. Here: skip it, with `if backup.size_gb is not None:`.
2. `newest` gives the pair `("tue", 2)`, not the name. Add `[0]` at the end, or write `max(names, key=lambda name: names[name])`.
3. The default `"100"` is a text. Write `100`.
4. `report` gives `None` if nothing is too large. Add `return "ok"` at the end.

Four messages, four real bugs, and none of them needed a run of the program.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does Python do if an argument does not fit its type hint?
- It stops with a `TypeError`
+ Nothing because of the hint
- It converts the value
! Only a separate checker reads the hints.

? Type the hint for "a text or nothing".
= str | None
= None | str
= Optional[str]
! `Optional[str]` is the older spelling.

? A function only loops over its argument. Which hint accepts as much as possible, and still lets mypy check the call?
- `list[str]`
+ `Iterable[str]`
- `Any`
! Then lists, tuples, sets and generators are welcome.

? mypy says "Success" for a file without any hints. What does this mean?
- The file has no bugs
+ Hardly anything, functions without hints are skipped
- Python has checked it
! Use `--strict`, or write hints.

? What does `Literal["up", "down"]` allow?
+ Only these two texts
- Every text
- A list with two texts
! A typing mistake such as `"dwon"` is found.

? After `if x is None: return`, what does mypy know about `x`?
- Nothing new
- That it is `None`
+ That it is not `None`
! This is narrowing.

? What does a protocol describe?
+ Which methods something must have, without a common parent
- How two machines talk to each other
- The order of function calls
! It is checked duck typing.

? What does the `T` in `def first[T](items: list[T]) -> T` say?
- Any type goes in, any type comes out
+ The type of the entries is also the type of the result
- The function works only with texts
! With `Any`, this connection would be lost.

? Where must you really check data, although there are hints?
- In each function
- Nowhere
+ At the border to the outside
! Files and networks do not read your hints.

? Type the special function that asks mypy which type it sees at a place. Only its name.
= reveal_type
= reveal_type()
! Remove it before you run the program. Python itself does not know this name.
```

## Common mistakes

- **Believing that hints check the input.**
- **`list = []` as a default with a perfect hint.** mypy does not warn about this trap. Other tools do, such as Ruff in stage 3.
- **Hints that lie.** `-> dict`, although `None` is possible, is worse than no hint.
- **Too exact types.** `dict[str, dict[str, list[tuple[int, str]]]]` cries for a data class.

## In production

- **In the pipeline**, mypy runs next to the tests. It checks **all** paths, also those for which nobody has written a test.
- **Libraries** often bring their types with them. For others, there are packages such as `types-PyYAML` or `boto3-stubs`. If you write a library with hints yourself, put an empty file `py.typed` into the package. Without it, checkers do not trust the hints inside and report `import-untyped`. For a foreign library without any types, set `ignore_missing_imports = true` for exactly this module, not for all.
- **Infrastructure tools** such as Pulumi use the hints to show you in the editor which settings a cloud resource has.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | Types are required, and the compiler builds nothing that does not fit. An interface works like a protocol: whoever has the methods fits |
| Rust | The strictest of the four. There is no `None` that you can forget: `Option` must be opened before use |
| TypeScript | The same story as Python: JavaScript plus types that are checked before the start and are gone while running |

## Oral questions

1. *What do type hints bring, if Python ignores them?* Strong answer: checker before the start, editor, documentation that cannot get old, safe changes. ([Let somebody check it](#let-somebody-check-it))
2. *How do you deal with `X | None`?* Strong answer: decide, narrow, no blind `assert`. ([Narrowing](#narrowing-the-checker-follows-your-thoughts))
3. *Protocol or abstract class?* Strong answer: the user describes what it needs, no common parent, foreign classes fit; against a shared body and an explicit family. ([Protocols](#protocols-the-type-of-a-duck))
4. *Where do types end?* Strong answer: at the border; validation, then trusted inside. ([Mental model](#mental-model))
5. *How do you introduce types into an old program?* Strong answer: step by step, pipeline, important interfaces first, strict per module. ([How strict?](#how-strict))

## Cheat sheet

| Task | How |
| --- | --- |
| Function | `def f(a: int, b: str = "x") -> bool:` |
| May be missing | `str \| None` |
| Collections | `list[str]`, `dict[str, int]`, `tuple[int, ...]` |
| Only read | `Iterable[T]`, `Sequence[T]`, `Mapping[K, V]` |
| Function as an argument | `Callable[[int], str]` |
| Empty container | `totals: dict[str, int] = {}` |
| Fixed values | `Literal["a", "b"]`, or an `Enum` |
| Dictionary with fixed keys | `class X(TypedDict):` |
| Something with these methods | `class X(Protocol):` |
| Generic | `def first[T](items: list[T]) -> T:` |
| Check | `mypy --strict FILE` |
| Ask, ignore a line | `reveal_type(x)`, `# type: ignore[rule]` |

## Primary sources

- [`typing`](https://docs.python.org/3/library/typing.html)
- [mypy documentation](https://mypy.readthedocs.io/), with a good cheat sheet
- [The typing specification](https://typing.python.org/en/latest/spec/)

```next
A machine now reads your classes and functions, and finds the wrong type before a guest does.
But most of what an administrator reads has no types at all: logs, output of commands, configuration files. `split` cuts at a sign. What do you do if you do not know the sign, but only what the thing **looks like**?
/programming/python/56-regular-expressions/ | Regular expressions
```
