---
title: Decorators and closures
description: What the @ sign does, how to write decorators for timing, retries and caching, decorators with settings, and the traps.
sidebar:
  label: Decorators and closures
  order: 15
---

*Tested with Python 3.14.6 on Linux. Time: about 75 minutes with the lab.*

```story
"I want to know how long each step of the evening report takes," says Mira.
There are 30 functions. You could write a line with the start time at the top of each one, and a line with the end time at each `return`. That would be about 80 changed places, and 80 more when she does not want it any more.
Or you write one function, and 30 times a single line that begins with `@`.
```

```guess
? What does `@timer` above `def report():` mean?
- `report` is started by a timer
+ `report = timer(report)`
- `report` runs only once
! That is really all. A decorator is a function that gets a function and gives one back. The rest of this page follows from this one line.
```

## The basics first

### Wrap a gift

You have a gift. You put it into a box with a ribbon. Whoever gets it opens the ribbon first, then finds the gift. **The gift itself has not changed.** You only put something around it.

A decorator does this with a function. Let us build one in small steps. First, by hand:

```python title="wrap.py"
def greet():
    print("  good evening")

def with_lines(function):
    def wrapper():
        print("before")
        function()
        print("after")
    return wrapper

greet = with_lines(greet)
greet()
```

```text
before
  good evening
after
```

1. `with_lines` gets a function as its argument. You know that functions are values.
2. In it, a new function `wrapper` is defined. It does something before, calls the original, and does something after.
3. `with_lines` gives back this new function. It carries the original with it. This is a **closure**: the "recipe with a note in the envelope" from the page about [functions](/programming/python/08-functions/#functions-in-functions-closures).
4. `greet = with_lines(greet)` ties the old name to the new function. Whoever calls `greet` now gets the box, with the gift inside.

And now the short form. These two are exactly the same:

```python title="at.py"
def with_lines(function):
    def wrapper():
        print("before")
        function()
        print("after")
    return wrapper

@with_lines
def greet():
    print("  good evening")

greet()
```

```text
before
  good evening
after
```

The `@` saves the line `greet = with_lines(greet)`, and it stands at the top, where the reader sees it at once.

```scene
title A call goes through the box to the original
c person 0,0.7 "Caller" "greet()"
w parcel 50,0.7 "wrapper" "the box"
f gear 100,0.7 "greet" "the original"
step The name `greet` now belongs to the wrapper. The call lands there. | c>w "greet()" blue | hi w
step The wrapper does its part: write a log line, look at the clock, check a permission. | | hi w
step Then it calls the original. | w>f "call" orange | hi f
step The result comes back through the wrapper, which can look at it or change it. | f>w "result" green ; w>c "result" green | hi c
```

:::tip[First visit?]
Understand `@x` as `f = x(f)`, and learn the full pattern in the next section. The three ready ones, `lru_cache`, `wraps` and `contextmanager`, are useful every day. The part about decorators with settings is the hardest of this stage. Take it slowly, or come back.
:::

## Why this matters

An internal service had 60 addresses for administrators. In each function, the first line had to be `check_permission(user)`. A new colleague wrote number 61 and forgot it. It could delete customers. An external test found it after four months.

With a decorator, the check is visible above each function, `@admin_only`, and a test can go through all functions and ask whether it is there. Many frameworks work like this: web addresses, permissions, retries, caching, metrics. If you understand the `@`, half of their magic is gone.

## Objectives

After this page you can:

- explain what `@decorator` does, without the word "magic"
- write a decorator that works for any function
- write a decorator with settings, such as `@retry(times=3)`
- use `functools.wraps`, `lru_cache` and `singledispatch`
- say when the code of a decorator runs
- name the risks of a cache

## Prerequisites

- [Functions](/programming/python/08-functions/): functions as values, closures, `*args` and `**kwargs`
- [Errors](/programming/python/10-errors/#worked-example): `with_retry`

## Mental model

```mermaid
flowchart LR
  D["def f"] -->|"at the def line"| T["decorator(f)"]
  T --> W["wrapper, which remembers f"]
  W -->|"tied to the name"| N["f"]
  C["later: f(1, 2)"] --> N
```

There are two moments, and mixing them up causes most of the confusion. The **decorator** runs **once**, when Python reads the `def`. The **wrapper** runs at **each call**.

## In depth

### The full pattern

The first version cannot do much: no arguments, no result. This is the form that you will write from now on:

```python title="timed.py"
import functools
import time


def timed(function):
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return function(*args, **kwargs)
        finally:
            print(f"{function.__name__}: {time.perf_counter() - start:.1f} s")
    return wrapper


@timed
def add_slowly(a, b, *, pause=0.1):
    """Add two numbers, without hurry."""
    time.sleep(pause)
    return a + b


print(add_slowly(2, 3, pause=0.2))
print(add_slowly.__name__, "|", add_slowly.__doc__)
```

```text
add_slowly: 0.2 s
5
add_slowly | Add two numbers, without hurry.
```

- `*args, **kwargs` accepts everything and hands it on unchanged. So the decorator fits every function.
- `return function(...)` hands on the result. **If you forget this `return`, every decorated function gives `None`.**
- `try` and `finally` measure the time even if the function fails.
- `@functools.wraps(function)` copies the name and the docstring of the original to the wrapper. Without it, every decorated function would be called `wrapper` in tracebacks and in the help.

### When does what run?

```python title="when.py"
def loud(function):
    print("decorating", function.__name__)
    def wrapper(*args, **kwargs):
        print("calling", function.__name__)
        return function(*args, **kwargs)
    return wrapper

print("start")

@loud
def cook():
    return "soup"

print("defined, not called")
cook()
cook()
```

```text
start
decorating cook
defined, not called
calling cook
calling cook
```

"decorating" appears once, at the `def` line, so already while the module is imported. That is why a decorator can also **register** functions, without changing them at all:

```python title="register.py"
COMMANDS = {}

def command(function):
    COMMANDS[function.__name__] = function
    return function

@command
def start(name):
    return f"starting {name}"

@command
def stop(name):
    return f"stopping {name}"

print(sorted(COMMANDS))
print(COMMANDS["stop"]("web"))
```

```text
['start', 'stop']
stopping web
```

Web frameworks do exactly this. `@app.get("/orders")` puts your function into a table: "for this address, call this one."

### Decorators with settings

`@retry(times=3)` has brackets. So there is a call, and its result is the decorator. We need one more layer:

```python title="retry.py"
import functools
import time


def retry(times, wait=0.1, on=(ConnectionError, TimeoutError)):
    """Call the function again after certain errors."""
    def decorator(function):
        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return function(*args, **kwargs)
                except on as error:
                    if attempt == times:
                        raise
                    print(f"{function.__name__}, attempt {attempt}: {error}")
                    time.sleep(wait)
        return wrapper
    return decorator


answers = [ConnectionError("lost"), TimeoutError("too slow"), "42 orders"]


@retry(times=3)
def count_orders():
    answer = answers.pop(0)
    if isinstance(answer, Exception):
        raise answer
    return answer


print(count_orders())
```

```text
count_orders, attempt 1: lost
count_orders, attempt 2: too slow
42 orders
```

```boxes
title Three layers, and when each one runs
row 1. retry(times=3)
seg keeps the settings | runs once, at the @ line | purple
row 2. decorator(function)
seg gets the function, gives back the wrapper | runs once, directly after it | blue
row 3. wrapper(...)
seg does the work | runs at each call | green
```

Read `@retry(times=3)` as `count_orders = retry(times=3)(count_orders)`. First, `retry(times=3)` is called and gives back `decorator`. Then this one gets the function.

The typical mistake is `@retry` **without** brackets, if they are needed. Then your function lands in the parameter `times`, and the name `count_orders` now belongs to `decorator`, which still waits for a function. So the call ends with this confusing message:

```text
TypeError: retry.<locals>.decorator() missing 1 required positional argument: 'function'
```

When you read `decorator() missing ... 'function'`, think of forgotten brackets.

### Several decorators

```python title="stack.py"
def tag(name):
    def decorator(function):
        def wrapper():
            return f"<{name}>{function()}</{name}>"
        return wrapper
    return decorator

@tag("b")
@tag("i")
def text():
    return "Blue Cup"

print(text())
```

```text
<b><i>Blue Cup</i></b>
```

The one that stands closest to the function is applied first, so it is the inner box. The order matters. With `@timed` above `@retry(...)`, you measure all attempts together. The other way round, each one is measured alone. With a permission check, the check must be **outside**, and a cache inside of it. Otherwise, the cache gives secret data to everybody.

### Ready to use: caching

```python title="cache.py"
from functools import lru_cache


@lru_cache(maxsize=100)
def region_of(server):
    print("  (asking the slow inventory for", server + ")")
    return "eu" if server.startswith("b") else "us"


print(region_of("beans"))
print(region_of("beans"))
print(region_of("web1"))
print(region_of.cache_info())
```

```text
  (asking the slow inventory for beans)
eu
eu
  (asking the slow inventory for web1)
us
CacheInfo(hits=1, misses=2, maxsize=100, currsize=2)
```

The second question for `beans` was not asked any more. `lru_cache` keeps the result for each combination of arguments in a dictionary. *LRU* means "least recently used": if there are more than `maxsize` entries, the one that was not used for the longest time is dropped. `hits` counts answers from the cache, `misses` real calls. `currsize` is the number of results that are stored now. `region_of.cache_clear()` empties it.

What you must know before you use it:

1. **All arguments must be hashable.** With a list, you get a `TypeError`.
2. **Results never expire.** If the inventory changes, the cache does not know. For data with an expiry date, you need another tool, or the lab of this page.
3. **Everybody gets the same object.** If the function returns a list, and somebody changes it, the cache is damaged. Return tuples.
4. **Never without a limit for unlimited input.** `@functools.cache` and `maxsize=None` keep everything forever. With user names as arguments, this is a memory leak.
5. **On methods, `self` is part of the key.** The cache keeps the objects alive. For one value per object, there is `@functools.cached_property`.
6. **Results are kept, errors are not.** If the function raises an exception, the next call tries again. That is good. But if it catches the error itself and gives back `None`, this `None` is a result and stays in the cache.
7. **Several threads can calculate the same thing at the same time.** The cache is not damaged by this. But while the first call is still running, there is no result yet, so a second one starts, too. If this hurts, see [Threads](/programming/python/28-threads/).

`cached_property` puts the value into the object itself. You refresh it with `del server.region`, and it disappears together with the object. It needs the dictionary of the object, so it does not work with `slots=True`.

### Ready to use: other friends

| Decorator | What it does |
| --- | --- |
| `@functools.wraps(f)` | Copies the name and docstring to a wrapper |
| `@functools.cached_property` | A property that is calculated once per object |
| `@contextlib.contextmanager` | Turns a generator into a `with` |
| `@functools.singledispatch` | One function, different bodies for each type of the first argument |
| `@dataclass`, `@total_ordering` | Decorators for classes: they get a class and give it back with more methods |

```python title="dispatch.py"
from functools import singledispatch


@singledispatch
def to_text(value):
    return str(value)


@to_text.register
def _(value: list):
    return ", ".join([to_text(v) for v in value])


@to_text.register
def _(value: bool):
    return "yes" if value else "no"


print(to_text([1, True, ["a", False]]))
```

```text
1, yes, a, no
```

1. `@singledispatch` makes `to_text` the standard version, for all types without their own.
2. `@to_text.register` adds a version. Here, Python really reads a type hint: `value: list` says that this version is for lists. Normally, hints change nothing when the program runs. This is an exception.
3. Both new functions are called `_`, "a name that nobody needs". Everybody calls `to_text`, and it chooses the version by the type of the first argument.

Also useful is `functools.partial`. It is no decorator, but a close relative. It fills in some arguments in advance:

```python title="partly.py"
from functools import partial


def connect(host, port=5432, timeout=5):
    return f"{host}:{port}, {timeout} s"


to_int = partial(int, base=16)
database = partial(connect, "db1", timeout=1)
print(to_int("ff"), database(), database(6432), database(timeout=30), sep="\n")
print(database.func.__name__, database.args, database.keywords)
```

```text
255
db1:5432, 1 s
db1:6432, 1 s
db1:5432, 30 s
connect ('db1',) {'timeout': 1}
```

New arguments by position come **behind** the stored ones. An argument with a name replaces the stored one. And unlike with a closure, you can look into it, as the last line shows.

**A decorator for a class** works in the same way: it gets the class, changes it, and gives it back.

```python title="classdeco.py"
def with_repr(cls):
    """Add a readable __repr__, if the class has none of its own."""
    def show(self):
        values = ", ".join([f"{k}={v!r}" for k, v in self.__dict__.items()])
        return f"{type(self).__name__}({values})"
    if "__repr__" not in cls.__dict__:
        cls.__repr__ = show
    return cls


@with_repr
class Server:
    def __init__(self, name, port):
        self.name = name
        self.port = port


print(Server("beans", 443))
```

```text
Server(name='beans', port=443)
```

`cls.__dict__` contains only what stands in this class itself. `hasattr(cls, "__repr__")` would be useless here. It is always true, since every class inherits one from `object`. `@dataclass` does nothing else, only with more methods.

### Change values in the envelope: `nonlocal`

A wrapper sometimes wants to remember something, such as the number of calls:

```python title="nonlocal.py"
import functools


def counted(function):
    calls = 0

    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        nonlocal calls
        calls += 1
        print(f"call {calls} of {function.__name__}")
        return function(*args, **kwargs)
    return wrapper


@counted
def ring():
    return "ding"


ring()
ring()
```

```text
call 1 of ring
call 2 of ring
```

Without `nonlocal`, `calls += 1` would make `calls` a local name of `wrapper`, and you would get an `UnboundLocalError`. `nonlocal` says: "I mean the one in the function around me." It is the little sister of `global`, and it is much less harmful, since only this one closure sees the value.

How can somebody outside read this number? A function is an object, too, so you can attach an attribute to it. If you write `wrapper.calls = calls` after the counting, then `ring.calls` gives the number. `wraps` has used the same way since the beginning of this page: `__name__` is also only an attribute.

### A decorator as a class

If there is more to remember, a class with `__call__` is often clearer. The object **is** then the wrapper, and what it remembers lies in `self`, where everybody can read it:

```python title="countclass.py"
import functools


class Counted:
    """Count calls and errors of a function."""

    def __init__(self, function):
        functools.update_wrapper(self, function)
        self.function = function
        self.calls = 0
        self.errors = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        try:
            return self.function(*args, **kwargs)
        except Exception:
            self.errors += 1
            raise


@Counted
def parse(text):
    return int(text)


parse("5")
try:
    parse("x")
except ValueError:
    pass
print(parse.__name__, parse.calls, parse.errors)
```

```text
parse 2 1
```

`@Counted` calls `Counted(parse)`, so `parse` is now an object of this class. `parse("5")` calls its `__call__`. No `nonlocal`, no nested functions. `update_wrapper` does the same as `wraps`.

This form has one weakness: above a **method**, it loses `self`. Normal functions bring the object along, [with their `__get__`](/programming/python/14-data-model/#behind-the-scenes-descriptors-__new__-metaclasses), and our object has none. For methods, write the decorator as a function.

If the decorator has a setting, the object keeps the setting, and `__call__` gets the function:

```python title="limit.py"
import functools


class MaxCalls:
    """Allow only a fixed number of calls."""

    def __init__(self, limit):
        self.limit = limit

    def __call__(self, function):
        left = self.limit

        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            nonlocal left
            if left == 0:
                raise RuntimeError(f"{function.__name__}: limit of {self.limit} calls reached")
            left -= 1
            return function(*args, **kwargs)
        return wrapper


@MaxCalls(2)
def order():
    return "ok"


print(order(), order())
order()
```

```text
ok ok
Traceback (most recent call last):
  File "/home/mira/python/limit.py", line 29, in <module>
    order()
    ~~~~~^^
  File "/home/mira/python/limit.py", line 17, in wrapper
    raise RuntimeError(f"{function.__name__}: limit of {self.limit} calls reached")
RuntimeError: order: limit of 2 calls reached
```

### When you should not decorate

A decorator hides something. That is its purpose and its danger. The reader sees `cook()` and does not see that three retries, a cache and a permission check are behind it.

- Good: things that have nothing to do with the content of the function, and are the same for many. Time, log, retry, permission, registration.
- Bad: a part of the logic. If the function is wrong without its decorator, the logic belongs into the function.
- For one single place, an ordinary call such as `with_retry(lambda: ...)` is often clearer.

```fact
The idea is older than the sign.
`staticmethod` existed in Python before the `@`. People wrote `f = staticmethod(f)` below the function, sometimes 50 lines further down, where nobody saw it. The sign came with version 2.4, after a discussion about its look that filled hundreds of mails.
```

## Worked example

**Problem:** three functions call an external service. We want a log line for each call, with the arguments, the result or the error, and the time. The password must not appear.

1. **Is it the same for all, and independent of the content?** Yes. A good case for a decorator.
2. **Which settings are needed?** The names of the arguments to hide. And whether the result may be shown: `login` gives back a token, and for whoever reads the log, a token is as good as the password. So three layers.
3. **What must not change?** The result, the errors, and the name of the function.

   ```python title="audit.py"
   import functools
   import time


   def audited(hide=(), show_result=True):
       """Print one line for each call, without the hidden parts."""
       def decorator(function):
           @functools.wraps(function)
           def wrapper(*args, **kwargs):
               shown = [repr(a) for a in args]
               shown += [f"{k}={'***' if k in hide else repr(v)}" for k, v in kwargs.items()]
               call = f"{function.__name__}({', '.join(shown)})"
               start = time.perf_counter()
               try:
                   result = function(*args, **kwargs)
               except Exception as error:
                   print(f"{call} failed with {type(error).__name__}")
                   raise
               millis = (time.perf_counter() - start) * 1000
               shown_result = repr(result) if show_result else "***"
               print(f"{call} -> {shown_result} in {millis:.0f} ms")
               return result
           return wrapper
       return decorator


   @audited(hide={"password"}, show_result=False)
   def login(user, *, password):
       if password != "blue":
           raise PermissionError("wrong password")
       return "token-1"


   login("lena", password="blue")
   try:
       login("tom", password="red")
   except PermissionError as error:
       print("the caller sees:", error)
   ```

   ```text
   login('lena', password=***) -> *** in 0 ms
   login('tom', password=***) failed with PermissionError
   the caller sees: wrong password
   ```

4. **What if somebody calls `login("lena", "blue")`?** Then the password would be in `args` and in the log. The `*` in the definition of `login` prevents it: the password must be named. Two small decisions protect each other.
5. **`except Exception` here?** Yes, because the wrapper hides nothing. It notes the error and hands it on with `raise`.

## Demo lab

Files are in
[`labs/programming/python/15-decorators`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/15-decorators).

You write `deco.py` with three decorators. The check imports it.

1. `twice`: calls the function two times with the same arguments, and gives back the **second** result.
2. `require(name)`: a decorator with a setting. The decorated function gets a dictionary `user` as its first argument. If `name` is not in `user["roles"]`, it raises a `PermissionError` and does not call the function.
3. `cache_for(seconds, clock=time.monotonic)`: keeps results like `lru_cache`, but each one only for this time. It must work with several arguments, also with named ones. The clock can be handed in, so that nobody must wait in a test.
4. All three keep the name and the docstring of the function.
5. `python3 check.py ~/python/deco.py`. Expected: `8 of 8 correct`.

Hint for 3: a dictionary in the middle layer. As a key, use `(args, tuple(sorted(kwargs.items())))`. As a value, use a pair of the time and the result.

<details>
<summary>Solution</summary>

```python title="deco.py" norun
import functools
import time


def twice(function):
    """Call the function two times."""
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        function(*args, **kwargs)
        return function(*args, **kwargs)
    return wrapper


def require(name):
    """Allow the call only for users with this role."""
    def decorator(function):
        @functools.wraps(function)
        def wrapper(user, *args, **kwargs):
            if name not in user["roles"]:
                raise PermissionError(f"the role {name!r} is needed")
            return function(user, *args, **kwargs)
        return wrapper
    return decorator


def cache_for(seconds, clock=time.monotonic):
    """Keep each result for some seconds."""
    def decorator(function):
        saved = {}

        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            now = clock()
            if key in saved:
                stored_at, result = saved[key]
                if now - stored_at < seconds:
                    return result
            result = function(*args, **kwargs)
            saved[key] = (now, result)
            return result
        return wrapper
    return decorator
```

This cache never removes old keys. For a few hundred keys, that is fine. For unlimited input, add a limit. (For example: if there are more than 1000 entries, delete the oldest one with `del saved[next(iter(saved))]`. A dictionary keeps the order in which the keys came.)

</details>

## Exercises

**Recall**

1. Write `@log` above `def f()` in the long form, without `@`.
2. What does `functools.wraps` do?
3. When does the decorator run, and when the wrapper?

**Apply**

4. Write a decorator `no_negative` that raises a `ValueError` if the result of the function is below zero.
5. Write a decorator `returns_list` that turns a generator function into a function that returns a list.
6. With `partial`, make a function `log_error` out of `print`, which writes to the standard error and begins with `ERROR:`.

**Troubleshoot**

7. Since a function was decorated, it always gives `None`. What is missing?
8. `TypeError: unhashable type: 'list'` for a function with `@lru_cache`. Name two solutions.
9. A page still shows the old price, one hour after the change. The function has `@lru_cache`. Explain it, and suggest a solution.

**Design**

10. In which order do you put `@require("admin")`, `@cache_for(60)` and `@timed`? Give your reasons.
11. A colleague wants `@send_mail_on_error` on 200 functions. What do you ask?
12. For a function that charges money, somebody wants `@retry(times=5)`. What do you say?

<details>
<summary>Solutions</summary>

1. `f = log(f)`, below the function.
2. It copies the name, the docstring and more from the original to the wrapper, so help and tracebacks stay right.
3. The decorator once, when the `def` is read, so at the import. The wrapper at each call.
4. ```python
   import functools

   def no_negative(function):
       @functools.wraps(function)
       def wrapper(*args, **kwargs):
           result = function(*args, **kwargs)
           if result < 0:
               raise ValueError(f"{function.__name__} gave {result}")
           return result
       return wrapper

   @no_negative
   def change(paid, price):
       return paid - price

   print(change(1000, 770))
   try:
       change(500, 770)
   except ValueError as error:
       print(error)
   ```

   ```text
   230
   change gave -270
   ```

5. The same pattern, with `return list(function(*args, **kwargs))`.
6. `log_error = partial(print, "ERROR:", file=sys.stderr)`, after `import sys` and `from functools import partial`.
7. The `return` in front of the call in the wrapper.
8. Hand over a tuple instead of a list, or cache one level further inside, where the arguments are simple. Turning the list into a tuple in the decorator works, too.
9. The result was kept and never expires. Use a cache with a time, empty it when the price changes (`cache_clear`), or do not cache prices. With several processes, each one has its own cache, so some requests show the old price and some the new one.
10. `@timed` at the top, if you want to measure what the user feels. Then `@require("admin")`, and `@cache_for(60)` at the bottom. The check must be outside the cache. And here, the user is an argument of the function, and a dictionary is not hashable. The cache would have to work without the user, or the key must contain them.
11. How many mails arrive when the database is down? 200 functions, many calls per second. Better: log errors, count them, and raise one alarm by a rule.
12. If the answer is lost after the charge has worked, the customer pays five times. A retry is only allowed if the operation can be repeated safely, for example with a unique number for the order that the other side checks.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory contains two decorators. One counts the calls, and the other one puts a text in front of the result:

```python title="broken.py" norun
import functools


def counted(function):
    calls = 0

    def wrapper(*args):
        calls += 1
        wrapper.calls = calls
        function(*args)
    return wrapper


def prefix(text):
    def wrapper(function):
        return text + function()
    return wrapper


@counted
def add(a, b=0):
    """Add two numbers."""
    return a + b


@prefix("Blue ")
def name():
    return "Cup"


print(add(1, 2))
print(add(5, b=5))
print(add.__name__, add.calls)
print(name())
```

**What Lena reports:** "Four lines at the bottom, and none of them works."

The right output:

```text title="Example run"
3
10
add 2
Blue Cup
```

<details>
<summary>Solution</summary>

1. `UnboundLocalError` for `calls`: add `nonlocal calls`.
2. `function(*args)` needs a `return` in front of it.
3. `add(5, b=5)`: the wrapper must accept `**kwargs` and hand them on.
4. The name would be `wrapper`: `@functools.wraps(function)`.
5. `prefix` has only two layers. `name` is a text after the decorating, and `name()` ends with `'str' object is not callable`. The third layer is missing:

```python title="prefix.py" norun
def prefix(text):
    def decorator(function):
        @functools.wraps(function)
        def wrapper():
            return text + function()
        return wrapper
    return decorator
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the long form of `@log` above `def f()`?
- `log(f())`
+ `f = log(f)`
- `f = log`
! The decorator gets the function itself, not its result.

? When does the decorator function run?
+ Once, when the `def` is read
- At each call
- When the program ends
! The wrapper runs at each call.

? Type the decorator from `functools` that keeps the name of the original function. Only its name.
= wraps
= functools.wraps
= @functools.wraps
= @wraps
! `@functools.wraps(function)` stands above the wrapper.

? A decorated function always gives `None`. What was forgotten?
- `*args`
+ The `return` before the call of the original
- The `@`
! The wrapper must hand on the result.

? How many nested functions does `@retry(times=3)` need?
- One
- Two
+ Three
! One for the settings, one for the function, one for the calls.

? `@a` stands above `@b`, and `@b` above `def f`. What is the result?
+ `f = a(b(f))`
- `f = b(a(f))`
- `f = a(f) + b(f)`
! The closest one is applied first and is the inner box.

? What is the risk of `@lru_cache` for data that change?
- The function becomes slower
- The cache is emptied too often
+ Old results are given out forever
! There is no expiry date in it.

? Type the word that allows a wrapper to change a variable of the function around it.
= nonlocal
! `global` would mean the names of the whole file.

? Which arguments does `@lru_cache` accept?
- All
+ Only hashable ones
- Only texts
! They become the key of a dictionary.

? What is a good task for a decorator?
+ Measuring the time of many functions
- Calculating the price of an order
- Replacing a loop
! Something that is the same for many functions and has nothing to do with their content.
```

## Common mistakes

- **`@retry` instead of `@retry()`**, or the other way round.
- **Printing in the decorator instead of in the wrapper.** Then it appears once at the import.
- **Caching functions with side effects.** The second time, nothing happens.
- **Too many layers.** If a traceback shows ten wrappers, nobody finds the error quickly.

## In production

- **Web frameworks** use decorators for addresses (`@app.get("/health")`), **pytest** for fixtures and parameters, **task queues** for jobs. In each case, the function is put into a table.
- **Metrics and traces:** `@REQUEST_TIME.time()` of the Prometheus library is a decorator like `timed`.
- **AWS Lambda and others:** a cache on the level of the module survives between calls of the same instance. That is wanted for connections, and dangerous for data of customers.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | No `@`. A function that gets a function and gives one back is common for web servers, and is called *middleware*. You write the call visibly: `logged(auth(handler))` |
| Rust | `#[...]` looks similar, but it is a macro: it writes code while compiling. Closures say exactly what they borrow or own |
| Java | `@Something` is only a note on the code. A framework such as Spring reads it and does the work |

## Oral questions

1. *What is a decorator?* Strong answer: a function that takes a function and returns one, `f = d(f)`, applied once at the definition. ([Wrap a gift](#wrap-a-gift))
2. *Write a decorator that measures time.* Strong answer: `wraps`, `*args, **kwargs`, `return`, `finally`. ([The full pattern](#the-full-pattern))
3. *What is a closure?* Strong answer: a function together with the variables of the function around it, which live on. ([nonlocal](#change-values-in-the-envelope-nonlocal))
4. *What must you think about before caching?* Strong answer: expiry, size, key, shared objects, several processes, permissions. ([Caching](#ready-to-use-caching))
5. *When is a decorator bad style?* Strong answer: when it hides logic, or when it is used once. ([When you should not decorate](#when-you-should-not-decorate))

## Cheat sheet

```python norun
import functools


def name(setting):                        # leave out this layer without settings
    def decorator(function):
        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            # before
            result = function(*args, **kwargs)
            # after
            return result
        return wrapper
    return decorator
```

| Task | How |
| --- | --- |
| Remember results | `@functools.lru_cache(maxsize=1000)` |
| Empty the cache, look at it | `f.cache_clear()`, `f.cache_info()` |
| Once per object | `@functools.cached_property` |
| Fill in arguments | `functools.partial(f, 1, b=2)` |
| The original function | `f.__wrapped__`, if `wraps` was used |
| Change an outer variable | `nonlocal x` |

## Primary sources

- [`functools`](https://docs.python.org/3/library/functools.html)
- [Function definitions, with decorators](https://docs.python.org/3/reference/compound_stmts.html#function-definitions)
- [PEP 318: decorators for functions and methods](https://peps.python.org/pep-0318/)

```next
You read `@` without fear, and add timing, retries and caching to a function with one line.
A new colleague calls `with_retry("3", action)` instead of `with_retry(action, 3)`. The program starts, runs for two hours, and crashes when it reaches this line for the first time. An editor could have shown this before the first start.
/programming/python/16-type-hints/ | Type hints
```
