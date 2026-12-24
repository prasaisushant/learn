---
title: Interview questions
description: 112 Python interview questions from basic to advanced, each with a short answer, the details, and the question that often comes next.
sidebar:
  label: Interview questions
  order: 95
---

*For Python 3.14. Almost everything here is taught in the lessons, and each answer links to its lesson.*

These are 112 questions as they are asked in interviews for work with Python: for developers, and for DevOps and platform engineers who write tools, automation and services. The answers are closed, so that you can try first.

```cards
person | 1. Say it aloud | Answer as if somebody sat in front of you. Knowing it and saying it are two different things
eye | 2. Compare | Open the block. "Short answer" is what you can say in 30 seconds
book | 3. Go deeper | Read the details, and open the lesson if something is new
clock | 4. Come back | Note the questions that you missed, and try them again after a few days
```

**What does a good answer look like?** First one clear sentence that answers the question. Then the reason, or how you would check it. Then one trap or one experience. Then stop, and let the other person ask.

```story
Lena has a cousin who runs the computers of a hospital. She is looking for somebody, and is sitting at table four.
"What is a dictionary?" she asks Sam, to begin with. Sam says: "A dictionary has keys and values."
"And what do you say?" she asks you. "It finds a value by its key, in one step, no matter how large it is. That is why I reach for it as soon as I see a search inside a loop."
She stirs her coffee, and closes the list with the easy questions.
```


| Topic | Questions | Basic | Intermediate | Advanced |
| --- | --- | --- | --- | --- |
| [The language](#the-language) | 22 | 11 | 11 | 0 |
| [Projects, tests and tools](#projects-tests-and-tools) | 15 | 6 | 8 | 1 |
| [At the same time: threads, processes, asyncio](#at-the-same-time-threads-processes-asyncio) | 12 | 3 | 6 | 3 |
| [Inside Python: memory and speed](#inside-python-memory-and-speed) | 10 | 2 | 5 | 3 |
| [Services, data and containers](#services-data-and-containers) | 14 | 3 | 10 | 1 |
| [Automation and the cloud](#automation-and-the-cloud) | 8 | 1 | 7 | 0 |
| [Complex systems](#complex-systems) | 14 | 0 | 9 | 5 |
| [What is wrong here?](#what-is-wrong-here) | 6 | 1 | 4 | 1 |
| [Scenarios: what do you do?](#scenarios-what-do-you-do) | 7 | 0 | 5 | 2 |
| [How you work](#how-you-work) | 4 | 0 | 4 | 0 |

After the questions, go on with the [interview tasks](/programming/python/96-interview-tasks/). There, you write and repair code yourself.

## The language

<details>
<summary><strong>Basic</strong> · What kind of language is Python, and what is it good for?</summary>

**Short answer.** Python is an interpreted language with dynamic types and a garbage collector. It is read and written quickly, and there is a library for almost everything. That makes it the first choice for automation, for work with data, and for many services.

**Go deeper.** Be exact about "interpreted": the source text is first compiled into bytecode, and a program called CPython executes it. Python is a weak choice where every microsecond counts, for programs that must be one small file, and for phones and browsers. [Two questions](/programming/python/31-choosing/#two-questions)

**They may ask next.** *Why is it so popular in operations?* It is on almost every Linux server, connects shell, cloud and APIs, and somebody else can still read the script in two years.

</details>

<details>
<summary><strong>Basic</strong> · What is a variable in Python?</summary>

**Short answer.** A name that is stuck to a value, like a tag. `b = a` does not copy anything. It sticks a second name to the same value.

**Go deeper.** This explains most surprises of beginners: if the value can be changed, as with a list, the change is visible through both names. Types belong to the values, not to the names. [A variable is a name tag](/programming/python/03-values-and-variables/#a-variable-is-a-name-tag)

**They may ask next.** *How do you make a real copy?* `a.copy()` or `a[:]` for one level, `copy.deepcopy(a)` for lists in lists.

</details>

<details>
<summary><strong>Basic</strong> · What does this print?</summary>

```python
a = [1, 2]
b = a
b += [3]
a = a + [4]
print(a, b)
```

<details>
<summary>Show the answer</summary>

```text
[1, 2, 3, 4] [1, 2, 3]
```

**Short answer.** `+=` changes the list itself, so both names see the 3. `a + [4]` builds a new list, and only the name `a` moves to it.

**Go deeper.** With a tuple or a text, `+=` cannot change anything, so there it makes a new value. The same two characters do different things, depending on the type. [Two names, one list](/programming/python/06-lists-and-tuples/#two-names-one-list)

**They may ask next.** *What does `a is b` give at the end?* `False`, since after the third step there are two lists.

</details>

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>is</code> and <code>==</code>?</summary>

**Short answer.** `==` asks whether two values are equal. `is` asks whether they are the same object in memory.

**Go deeper.** `is` belongs to `None`, `True`, `False` and to sentinels of your own. For numbers and texts, `is` sometimes works by accident, since Python reuses small numbers and some texts. Tests that depend on this break later. [`is` and `==`](/programming/python/03-values-and-variables/#is-and-)

**They may ask next.** *Why `if x is None` and not `if x == None`?* A class can redefine `==`. NumPy, for example, returns a whole array of answers. `is` cannot be redefined.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between a list, a tuple, a set and a dictionary?</summary>

**Short answer.** A list is a row that can be changed. A tuple is a row that cannot. A set contains each value once, without positions. A dictionary finds a value by its key.

**Go deeper.** The choice depends on the question that you ask most often. "Is x in it?" takes one step with a set or dictionary, and a walk through everything with a list. [What is fast, what is slow](/programming/python/06-lists-and-tuples/#what-is-fast-what-is-slow), [How it can be so fast: hashing](/programming/python/07-dictionaries-and-sets/#how-it-can-be-so-fast-hashing)

**They may ask next.** *Can a list be the key of a dictionary?* No. It can change, and then its hash would no longer fit. A tuple of unchangeable values is fine.

</details>

<details>
<summary><strong>Intermediate</strong> · What does this print, and why?</summary>

```python
def add(item, basket=[]):
    basket.append(item)
    return basket

add("tea")
print(add("cake"))
```

<details>
<summary>Show the answer</summary>

```text
['tea', 'cake']
```

**Short answer.** The default value is created once, when `def` is executed, not at each call. So all calls share one list.

**Go deeper.** The repair: `basket=None` in the first line, and `if basket is None: basket = []` in the body. Linters find it (rule B006 of ruff). The same happens with `when=datetime.now()`: the time of the start remains forever. [The trap of the default value](/programming/python/08-functions/#the-trap-of-the-default-value)

**They may ask next.** *Is there a good use for it?* Rarely, for example as a simple memory between calls. `functools.cache` says it more clearly.

</details>

</details>

<details>
<summary><strong>Intermediate</strong> · What does this print, and why?</summary>

```python
functions = [lambda: number for number in range(3)]
print([function() for function in functions])
```

<details>
<summary>Show the answer</summary>

```text
[2, 2, 2]
```

**Short answer.** The functions remember the variable `number`, not its value at that time. When they are called, the loop is over and `number` is 2.

**Go deeper.** This is called late binding. In practice, it bites with callbacks and with tasks for threads that are created in a loop. The repair is `lambda number=number: number`, or `functools.partial`. [Functions in functions: closures](/programming/python/08-functions/#functions-in-functions-closures)

**They may ask next.** *Why does the default value help?* It is evaluated when the function is made, so each one gets its own value.

</details>

</details>

<details>
<summary><strong>Basic</strong> · What do <code>*args</code> and <code>**kwargs</code> mean?</summary>

**Short answer.** In a definition, `*args` collects all further positional arguments in a tuple, and `**kwargs` all further named ones in a dictionary. In a call, the stars do the opposite: they unpack.

**Go deeper.** They are useful in decorators and for passing things on. In your own interfaces, they hide what is allowed, so a typing mistake in a name is only noticed much later, or never. [Any number of arguments: `*args` and `**kwargs`](/programming/python/08-functions/#any-number-of-arguments-args-and-kwargs)

**They may ask next.** *What does a single `*` in the list of parameters mean?* Everything after it can only be given by name. Good for switches such as `dry_run=True`.

</details>

<details>
<summary><strong>Basic</strong> · Why is <code>0.1 + 0.2 == 0.3</code> false?</summary>

**Short answer.** A `float` stores numbers in binary, with 53 digits. 0.1 has no exact form there, just as 1/3 has none in decimal.

**Go deeper.** Compare with `math.isclose`. For money, use `Decimal`, made from a text, or whole cents. This is not a fault of Python: Go, Java and JavaScript give the same result. [Numbers with decimals: `float`](/programming/python/03-values-and-variables/#numbers-with-decimals-float), [Money](/programming/python/03-values-and-variables/#money)

**They may ask next.** *What does `Decimal(0.1)` give?* The ugly exact value of the float. `Decimal("0.1")` is what you want.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>str</code> and <code>bytes</code>?</summary>

**Short answer.** `str` is a row of characters. `bytes` is a row of numbers from 0 to 255. An encoding, almost always UTF-8, translates between them.

**Go deeper.** Files, networks and other programs only know bytes. So decode at the entrance, work with text inside, encode at the exit. `len("é")` can be 1 or 2, because there are two ways to write it. [Text and bytes](/programming/python/04-text/#text-and-bytes)

**They may ask next.** *A program breaks with `UnicodeDecodeError`. What now?* Find out the real encoding of the source, and state it. `errors="ignore"` only hides the damage.

</details>

<details>
<summary><strong>Intermediate</strong> · Explain list comprehension against generator expression.</summary>

**Short answer.** `[x * 2 for x in rows]` builds the whole list at once. `(x * 2 for x in rows)` gives one value after another when somebody asks, and needs almost no memory.

**Go deeper.** For a file of 10 GB, that decides whether the program works at all. The price: a generator can be walked through only once, has no length, and errors appear only when it is consumed. [Why it is worth it](/programming/python/12-generators/#why-it-is-worth-it), [The trap: a generator is used up](/programming/python/12-generators/#the-trap-a-generator-is-used-up)

**They may ask next.** *When is the list better?* If you need the values several times, need their number, or if there are few.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens with a <code>for</code> loop inside?</summary>

**Short answer.** Python calls `iter()` on the object and gets an iterator. Then it calls `next()` on it again and again, until `StopIteration` comes.

**Go deeper.** That is why files, dictionaries, generators and your own classes with `__iter__` all work in the same loop. An iterator is a bookmark. A list can give out many bookmarks, a generator is its own bookmark. [What `for` really does: iterators](/programming/python/12-generators/#what-for-really-does-iterators)

**They may ask next.** *Why does it go wrong if you remove things from a list while walking through it?* The iterator only counts positions. If something moves up, the next one is skipped.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a decorator?</summary>

**Short answer.** A function that takes a function and returns another one, usually with something around it. `@timed` above `def f` means the same as `f = timed(f)`.

**Go deeper.** Typical uses: measuring, retrying, caching, permissions, registering routes. `functools.wraps` keeps the name and the documentation. A decorator with settings needs three levels: settings, function, call. [The full pattern](/programming/python/15-decorators/#the-full-pattern), [Decorators with settings](/programming/python/15-decorators/#decorators-with-settings)

**They may ask next.** *When is it executed?* The decorator once, at the definition, so when the module is imported. The envelope at each call.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>with</code> do, and how do you write your own?</summary>

**Short answer.** It guarantees that something is cleaned up, no matter how the block ends: files, locks, connections. The object needs `__enter__` and `__exit__`, or you use `contextlib.contextmanager` with a `yield`.

**Go deeper.** In the generator version, the `yield` must stand in `try: ... finally:`, otherwise the cleaning up is skipped after an error. `__exit__` may swallow the error by returning `True`, which you should almost never do. [Your own `with`: context managers](/programming/python/14-data-model/#your-own-with-context-managers)

**They may ask next.** *What if `__enter__` itself fails?* Then `__exit__` is not called. So acquire one thing per context manager.

</details>

<details>
<summary><strong>Basic</strong> · How do you handle errors well in Python?</summary>

**Short answer.** Catch only what you expect, as near as possible to the place where you can do something about it. Let everything else pass, up to one place that logs it and ends with an exit code.

**Go deeper.** `except Exception: pass` hides typing mistakes too. A bare `except:` even catches `KeyboardInterrupt`. When translating errors, use `raise ShopError(...) from error`, so that the cause stays visible. [The wide net](/programming/python/10-errors/#the-wide-net), [Turn one error into another, and keep the cause](/programming/python/10-errors/#turn-one-error-into-another-and-keep-the-cause)

**They may ask next.** *What are `else` and `finally` for?* `else` runs if there was no error, and keeps the `try` small. `finally` runs always.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between a class attribute and an attribute of the instance?</summary>

**Short answer.** One in the class body is shared by all objects. One that is set with `self.x = ...` belongs to a single object.

**Go deeper.** The trap is a list or dictionary in the class body: all objects append to the same one. In data classes, Python refuses a list as a default, and you write `field(default_factory=list)`. [Attributes of the class, and the trap](/programming/python/13-classes/#attributes-of-the-class-and-the-trap)

**They may ask next.** *What does `self.count += 1` do if `count` is in the class?* It reads from the class and writes to the object. From then on, the object has its own.

</details>

<details>
<summary><strong>Intermediate</strong> · When do you use inheritance, and when composition?</summary>

**Short answer.** Inheritance if B really is an A and can be used everywhere in its place. Otherwise composition: B *has* an A and uses it.

**Go deeper.** Inheritance couples closely: a change in the parent class can break all children. In Python, you rarely need it for shared interfaces, since a protocol only asks for the right methods. [Composition: something has something](/programming/python/13-classes/#composition-something-has-something), [Protocols: the type of a duck](/programming/python/16-type-hints/#protocols-the-type-of-a-duck)

**They may ask next.** *What is the MRO?* The *method resolution order*: the order in which Python searches the classes for a method. A child comes before its parents, and parents from left to right. With several parents, it decides who is `super()`. You see it in `Class.__mro__`.

</details>

<details>
<summary><strong>Intermediate</strong> · What are data classes for?</summary>

**Short answer.** `@dataclass` writes `__init__`, `__repr__` and `__eq__` for you, out of a list of fields with types. For things that mostly consist of data.

**Go deeper.** `frozen=True` prevents changes and makes the object usable as a key. `slots=True` saves memory and finds typing mistakes in names. `kw_only=True` protects from mixed-up arguments. [Data classes](/programming/python/13-classes/#data-classes)

**They may ask next.** *And pydantic?* It also *checks and converts* the values. Use it at the border, where data come from outside. Data classes do not check the types.

</details>

<details>
<summary><strong>Intermediate</strong> · Which rule connects <code>__eq__</code> and <code>__hash__</code>?</summary>

**Short answer.** If two objects are equal, they must have the same hash. Otherwise, a dictionary does not find them again.

**Go deeper.** If a class defines only `__eq__`, Python sets `__hash__` to `None`, and the objects can no longer be keys. The hash may only depend on values that never change. [Equal and hashable: `__eq__` and `__hash__`](/programming/python/14-data-model/#equal-and-hashable-__eq__-and-__hash__)

**They may ask next.** *And the other way round: same hash, but not equal?* That is allowed. It is called a collision, and only costs a little time.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>__slots__</code> do?</summary>

**Short answer.** It lists the allowed attributes. The objects then have no dictionary of their own, need clearly less memory, and typing mistakes in names cause an error.

**Go deeper.** It pays off with hundreds of thousands of small objects. Measure with `tracemalloc`, not with `sys.getsizeof`, which does not count the contents. [A million of the same kind](/programming/python/32-memory/#a-million-of-the-same-kind)

**They may ask next.** *What if even that is too much?* Do not store them as objects: `array`, NumPy, or process them as a stream.

</details>

<details>
<summary><strong>Basic</strong> · What are type hints, and what happens to them when the program runs?</summary>

**Short answer.** Notes about which types are expected. Python itself does not check them. Tools such as mypy or pyright do, before the program runs.

**Go deeper.** They pay off most at the borders of functions and in larger teams. Some libraries, such as FastAPI and pydantic, read them at run time. `def f(x: int)` still accepts a text. [What hints do at runtime](/programming/python/16-type-hints/#what-hints-do-at-runtime)

**They may ask next.** *How do you introduce them into an old project?* Step by step: new code and the most used modules first, strict rules per directory, and the check in the pipeline.

</details>

<details>
<summary><strong>Intermediate</strong> · What is duck typing, and what does a <code>Protocol</code> add?</summary>

**Short answer.** It does not matter what a value *is*, only what it *can do*. A `Protocol` writes down these abilities, so that a tool can check them, without anybody having to inherit from it.

**Go deeper.** This is close to the interfaces of Go. In tests, it is practical: a simple class with the same method replaces the real mail server. [Protocols: the type of a duck](/programming/python/16-type-hints/#protocols-the-type-of-a-duck), [A plug: what I need, not who does it](/programming/python/40-larger-programs/#a-plug-what-i-need-not-who-does-it)

**They may ask next.** *Difference to an abstract class (`ABC`)?* There, classes must inherit, and Python refuses at run time to create an object if a method is missing.

</details>

## Projects, tests and tools

<details>
<summary><strong>Basic</strong> · What is a virtual environment, and why does each project need one?</summary>

**Short answer.** A directory with its own packages for one project. So two projects can use different versions, and the Python of the system remains untouched.

**Go deeper.** Technically, it is a link to a Python and a file `pyvenv.cfg`, which changes the path where packages are searched for. Activating only changes `PATH`. You can also call `.venv/bin/python` directly, which is the better way in services and cron jobs. [How does the environment work?](/programming/python/17-environments/#how-does-the-environment-work)

**They may ask next.** *What does `externally-managed-environment` mean?* The system protects its own packages. The answer is an environment, or `pipx`/`uv tool` for programs, not `--break-system-packages`.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>pyproject.toml</code> and a lock file?</summary>

**Short answer.** `pyproject.toml` contains the wishes: "httpx, at least 0.28". The lock file contains the exact result: every package, also the indirect ones, with version and checksum.

**Go deeper.** The lock file belongs in Git. The pipeline and the image install exactly from it, for example with `uv sync --locked`. A library publishes only ranges, as otherwise it would clash with others. [The wish list and the exact list](/programming/python/17-environments/#the-wish-list-and-the-exact-list)

**They may ask next.** *How do you then get security updates?* Regularly on purpose: a tool opens a change with new versions, the tests decide.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>ModuleNotFoundError</code>, although the package is installed. How do you proceed?</summary>

**Short answer.** Almost always, it is a different Python than you think. I look at `sys.executable` and `sys.path` in exactly this environment, and install with `python -m pip`, so with the same Python.

**Go deeper.** Further causes: a file of your own with the name of the module, for example `random.py`, a missing `-m` when starting inside a package, or a different user in a service. [An import fails: the checklist](/programming/python/11-modules-and-packages/#an-import-fails-the-checklist)

**They may ask next.** *Why `python -m pip` instead of `pip`?* `pip` can belong to another Python that comes first in `PATH`.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a circular import, and how do you get rid of it?</summary>

**Short answer.** Two modules import each other. One of them then sees a half-finished one, and there is an `ImportError` or `AttributeError`.

**Go deeper.** It is usually a sign of a wrong division. Move the common part into a third module. An import within a function helps quickly, but hides the problem. If it is only about type hints: `if TYPE_CHECKING:`. [Circular imports](/programming/python/11-modules-and-packages/#circular-imports)

**They may ask next.** *How do you prevent it from coming back?* With a test or a tool that forbids directions, for example "the core imports nothing from the web part". [Let a test guard the direction](/programming/python/40-larger-programs/#let-a-test-guard-the-direction)

</details>

<details>
<summary><strong>Basic</strong> · What does <code>if __name__ == "__main__":</code> do?</summary>

**Short answer.** The code below it runs only if the file is started, not if it is imported.

**Go deeper.** Without it, an import would start the program. Tests could not load it, and with `spawn` or `forkserver`, `multiprocessing` ends with a `RuntimeError`, because each new process would start the whole program again. [Import runs the file](/programming/python/11-modules-and-packages/#import-runs-the-file), [How a process begins](/programming/python/29-processes/#how-a-process-begins)

**They may ask next.** *Better than that?* A function `main()` that returns an exit code, and a command in `pyproject.toml`.

</details>

<details>
<summary><strong>Basic</strong> · How do you test a function that depends on the time or on the network?</summary>

**Short answer.** I pass these things in from outside: the clock as an argument, the client as an object. In the test, I give it a fake.

**Go deeper.** If the code cannot be changed, `monkeypatch` helps. For HTTP, `httpx.MockTransport`, or a small real server in the test. Do not replace too much: a test that only checks its own fakes is worthless. [Time, network, chance: fakes](/programming/python/18-testing/#time-network-chance-fakes), [Test without the internet](/programming/python/25-http-and-apis/#test-without-the-internet)

**They may ask next.** *What is the risk of fakes?* They behave as you imagine the real thing. So have a few tests against the real thing too.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a fixture in pytest?</summary>

**Short answer.** A function that prepares something for a test, and cleans it up afterwards. The test names it as a parameter.

**Go deeper.** `yield` separates preparing from cleaning up. `scope="session"` creates it only once, good for a database, but then the tests are no longer independent. [Fixtures: what a test needs](/programming/python/18-testing/#fixtures-what-a-test-needs)

**They may ask next.** *How do you test ten inputs without ten functions?* `@pytest.mark.parametrize`. Each case is counted and reported on its own.

</details>

<details>
<summary><strong>Intermediate</strong> · What does a coverage of 95 % tell you?</summary>

**Short answer.** That 95 % of the lines were executed during the tests. It says nothing about whether somebody looked at the result.

**Go deeper.** The number is useful in the other direction: what is *never* executed? To test the tests, change the code on purpose and see whether one fails (mutation testing). [Do the tests test anything?](/programming/python/18-testing/#do-the-tests-test-anything)

**They may ask next.** *Which goal would you set?* None for the whole. Rather: new code is tested, and the dangerous parts have tests for their errors.

</details>

<details>
<summary><strong>Basic</strong> · Which checks run in your pipeline for a Python project?</summary>

**Short answer.** Formatting and linting with ruff, types with mypy or pyright, tests with pytest, and a check for known holes, such as `pip-audit`. All with the versions from the lock file.

**Go deeper.** The quick ones first, so that errors come after seconds. Locally, the same commands run before the commit. [And once more in the pipeline](/programming/python/20-style-and-checks/#and-once-more-in-the-pipeline), [Let machines look](/programming/python/39-security/#let-machines-look)

**They may ask next.** *A linter reports 3,000 things in an old project. What now?* Format once in a separate commit, put the rest on a list of exceptions, and switch on one rule after another.

</details>

<details>
<summary><strong>Basic</strong> · Why logging instead of <code>print</code>?</summary>

**Short answer.** Logs have a level, a time and a source, and can be switched on and off from outside. `print` goes to standard output, where the result of the program belongs.

**Go deeper.** A logger per module, `log.info("order %s", number)` instead of a finished text, `log.exception` in the `except`. In containers, one line of JSON per event to standard output or error. [A logger for each module](/programming/python/21-logging/#a-logger-for-each-module), [Structured logs: lines for machines](/programming/python/21-logging/#structured-logs-lines-for-machines)

**They may ask next.** *Every line appears twice. Why?* Two handlers, usually one at the logger and one at the root, or `basicConfig` plus a library. [Twice, or not at all](/programming/python/21-logging/#twice-or-not-at-all)

</details>

<details>
<summary><strong>Intermediate</strong> · How do you find an error that only happens in production?</summary>

**Short answer.** First collect facts: log, traceback, version, input, since when. Then I make it repeatable, as small as possible. Then one assumption, one experiment.

**Go deeper.** With `git bisect`, I find the change that brought it. For running programs: `py-spy dump` shows where each thread stands without stopping it. [Halve it](/programming/python/19-debugging/#halve-it), [The program hangs](/programming/python/19-debugging/#the-program-hangs)

**They may ask next.** *And if it cannot be repeated?* Add what was missing in the log, and wait for the next time. But say so openly.

</details>

<details>
<summary><strong>Intermediate</strong> · What makes a command line tool good for operations?</summary>

**Short answer.** `--help`, clear exit codes, results to standard output and messages to standard error, `--dry-run` for dangerous things, and it stops cleanly at Ctrl+C and SIGTERM.

**Go deeper.** Settings in a clear order: argument before environment before file before default. No secrets as arguments, since everybody can see them in `ps`. [Exit codes](/programming/python/22-command-line-tools/#exit-codes), [Settings: who wins?](/programming/python/22-command-line-tools/#settings-who-wins)

**They may ask next.** *`mytool | head` ends with `BrokenPipeError`. What is that?* `head` has finished and closed the pipe. A good tool ends quietly then. [A good neighbour in the pipe](/programming/python/22-command-line-tools/#a-good-neighbour-in-the-pipe)

</details>

<details>
<summary><strong>Intermediate</strong> · What is dangerous about <code>subprocess.run(command, shell=True)</code>?</summary>

**Short answer.** If a value from outside is in the text, somebody can append commands: `; rm -rf ...`. With a list and without a shell, the value stays one single argument.

**Go deeper.** Also always: `check=True`, `timeout=`, and `--` before names that could begin with a hyphen. If it goes over SSH, there is a shell on the other side again, so `shlex.quote`. [Why no shell?](/programming/python/23-other-programs/#why-no-shell)

**They may ask next.** *What happens to the children when the timeout strikes?* Only the direct child is killed. For a whole group: `start_new_session=True` and `os.killpg`. [Too long: timeouts](/programming/python/23-other-programs/#too-long-timeouts)

</details>

<details>
<summary><strong>Intermediate</strong> · What is a wheel, and why do some packages have so many of them?</summary>

**Short answer.** A finished package as a ZIP file, which only has to be unpacked. If it contains machine code, one is needed for each system, processor and Python version.

**Go deeper.** The name says it: `numpy-2.4-cp314-cp314-manylinux_2_28_x86_64.whl`. If there is no fitting one, `pip` builds from source, and suddenly needs a compiler. The classic: Alpine with musl instead of glibc. [Wheels: how it gets to others](/programming/python/35-extensions/#wheels-how-it-gets-to-others), [Which base?](/programming/python/38-containers/#which-base)

**They may ask next.** *What does `py3-none-any` mean?* Pure Python, runs everywhere.

</details>

<details>
<summary><strong>Advanced</strong> · What is dependency confusion?</summary>

**Short answer.** An attacker publishes a package with the name of your internal one on PyPI, with a higher version. If `pip` asks both indexes, the higher one wins, and foreign code is executed in your pipeline.

**Go deeper.** `--extra-index-url` is the hole. Protection: a single index that passes on the rest, or uv, where a package can be tied to an index, plus checksums from the lock file. [Dependency confusion: the attack, rebuilt](/programming/python/37-packaging/#dependency-confusion-the-attack-rebuilt)

**They may ask next.** *Why is the installation alone already dangerous?* Building from source executes code of the package. `--only-binary :all:` prevents that.

</details>

## At the same time: threads, processes, asyncio

<details>
<summary><strong>Basic</strong> · What is the GIL?</summary>

**Short answer.** A lock in CPython: only one thread executes Python bytecode at a time. Threads therefore help with waiting, but not with calculating.

**Go deeper.** During waiting for network or disk, it is released. NumPy and other C libraries release it too for long calculations. Since 3.14, there is an officially supported build without it, which has to be installed separately. [The GIL](/programming/python/28-threads/#the-gil), [Free-threaded Python: for whom?](/programming/python/31-choosing/#free-threaded-python-for-whom)

**They may ask next.** *Does the GIL protect my data?* No. It protects the inside of Python, not your logic. Between reading and writing, another thread can have its turn, for example as soon as there is a function call in between. That a bare `x += 1` usually survives in today's version is chance, not a promise. [The GIL does not protect your program](/programming/python/28-threads/#the-gil-does-not-protect-your-program)

</details>

<details>
<summary><strong>Basic</strong> · Threads, processes or asyncio: how do you decide?</summary>

**Short answer.** First question: does the program wait or calculate? When calculating: processes, or a library in C. When waiting: threads for a few dozen, asyncio for thousands of connections.

**Go deeper.** And before that: is once at a time quick enough? Asyncio demands that *all* libraries play along. One blocking call stops everything. [Two questions](/programming/python/31-choosing/#two-questions), [The answer](/programming/python/31-choosing/#the-answer)

**They may ask next.** *200 servers over SSH?* Threads, 20 to 50 at once. The work is done by `ssh`, and threads are the simplest thing.

</details>

<details>
<summary><strong>Intermediate</strong> · Your program with 8 processes is slower than with one. Why?</summary>

**Short answer.** Probably the pieces are too small. Everything that goes to a process and back must be packed with pickle, sent and unpacked. That can cost more than the work.

**Go deeper.** Larger pieces (`chunksize`), send names of files instead of their contents, and calculate the results together in the child. Also check whether there really are 8 processors, for example in a container. [Large enough pieces](/programming/python/29-processes/#large-enough-pieces), [How many processes?](/programming/python/29-processes/#how-many-processes)

**They may ask next.** *What does Amdahl's law say?* The part that cannot be divided limits everything. With 10 % of it, more than 10 times faster is impossible.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a race condition? Give an example in Python.</summary>

**Short answer.** The result depends on who comes first. Example: two threads read the stock 1, both see "still there", and both sell the last cake.

**Go deeper.** It is always "check, then act" or "read, calculate, write". The whole has to be inside one lock. With several processes or machines, a lock in the program does not help: then the database must do it. [Two hands in one drawer](/programming/python/28-threads/#two-hands-in-one-drawer), [Two at the same time](/programming/python/27-databases/#two-at-the-same-time)

**They may ask next.** *How do you find one?* Hardly by testing. By reading: which data are shared, and which lock belongs to them? In a test, a short `sleep` between reading and writing makes it visible.

</details>

<details>
<summary><strong>Intermediate</strong> · How does a deadlock happen, and how do you prevent it?</summary>

**Short answer.** Two threads hold one lock each, and wait for that of the other one. Always take locks in the same order, then it is impossible.

**Go deeper.** Also: hold them only briefly, do not call foreign code or the network while holding one, and use `queue.Queue` rather than sharing. `py-spy dump` shows who is waiting where. [Deadlock](/programming/python/28-threads/#deadlock)

**They may ask next.** *Can a single thread do that alone?* Yes, if it takes a normal `Lock` twice. `RLock` allows it.

</details>

<details>
<summary><strong>Basic</strong> · What does <code>await</code> do?</summary>

**Short answer.** It says: I am waiting for something here, others may go on in the meantime. Only at these places does the event loop switch between tasks.

**Go deeper.** So between two `await`s, nobody interrupts you. This makes some locks unnecessary. But whoever calculates for a long time without `await` blocks all others. [One barista](/programming/python/30-asyncio/#one-barista)

**They may ask next.** *What happens if you forget the `await`?* You only have a coroutine object, nothing runs. Python warns: "coroutine ... was never awaited". [Calling is not running](/programming/python/30-asyncio/#calling-is-not-running)

</details>

<details>
<summary><strong>Intermediate</strong> · An asyncio service hangs for a moment every few minutes. What do you suspect?</summary>

**Short answer.** Something is blocking the event loop: `time.sleep`, `requests`, a large JSON, a slow DNS query, password hashing.

**Go deeper.** `asyncio.run(main(), debug=True)` reports steps that take longer than 0.1 seconds. The repair: `await asyncio.to_thread(...)`, or a process for calculations. [The most important mistake](/programming/python/30-asyncio/#the-most-important-mistake), [When something blocks](/programming/python/30-asyncio/#when-something-blocks)

**They may ask next.** *How do you notice it in production?* Measure the delay of the loop: a task that sleeps for 0.1 s and looks at how late it is.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>gather</code> or <code>TaskGroup</code>?</summary>

**Short answer.** `TaskGroup`. If one task fails, it cancels the others, waits for them, and reports all errors together. With `gather`, the others simply continue.

**Go deeper.** This is structured concurrency: no task lives longer than its block. The errors come as an `ExceptionGroup`, caught with `except*`. [If one fails](/programming/python/30-asyncio/#if-one-fails)

**They may ask next.** *I want all the results, including errors.* Catch the error within the task and return it, or `gather(..., return_exceptions=True)`.

</details>

<details>
<summary><strong>Advanced</strong> · What must you watch out for when a task is cancelled?</summary>

**Short answer.** `CancelledError` is thrown in at the `await`. Clean up in `finally`, and then let the error pass. Whoever swallows it breaks timeouts and TaskGroups.

**Go deeper.** `CancelledError` does not inherit from `Exception`, so `except Exception` does not catch it. But a bare `except:` does. And `asyncio.create_task` needs a reference that you keep, or the task can disappear. [Timeouts and cancelling](/programming/python/30-asyncio/#timeouts-and-cancelling)

**They may ask next.** *What about work in `to_thread`?* It cannot be cancelled. Only the waiting for it ends, the thread continues.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you limit how many requests run at the same time?</summary>

**Short answer.** With threads: `ThreadPoolExecutor(20)`. With asyncio: a `Semaphore(20)`, or 20 workers that take from a `Queue`.

**Go deeper.** The queue with a limited size is better for very many jobs, since with the semaphore, 1 million tasks already exist and wait. Why limit? You protect the other side, and your own number of open files. [Not too many at once](/programming/python/30-asyncio/#not-too-many-at-once)

**They may ask next.** *How do you find the right number?* Measure: raise it until the throughput no longer grows. More only makes the waiting longer. [See the curve](/programming/python/48-load/#see-the-curve)

</details>

<details>
<summary><strong>Advanced</strong> · What do you know about <code>fork</code>, <code>spawn</code> and <code>forkserver</code>?</summary>

**Short answer.** `fork` copies the running process, quick, but dangerous with threads: a lock that another thread was holding remains locked forever in the child. `spawn` starts a new Python. `forkserver` copies a clean helper process.

**Go deeper.** Since Python 3.14, `forkserver` is the default on Linux, `spawn` on macOS and Windows. So the child does not inherit global variables that were changed later, and everything has to be able to travel with pickle. [How a process begins](/programming/python/29-processes/#how-a-process-begins)

**They may ask next.** *The old program worked with global variables, with 3.14 it does not. What do you do?* Hand the data over with `initializer=` and arguments. Temporarily: `multiprocessing.get_context("fork")`.

</details>

<details>
<summary><strong>Advanced</strong> · A worker process was killed by the OOM killer. What does the parent see?</summary>

**Short answer.** With `ProcessPoolExecutor`, all open futures end with `BrokenProcessPool`, and the pool is unusable. With `multiprocessing.Pool`, the job may be lost and the parent waits forever.

**Go deeper.** So: rather the executor, a new pool after the error, and retry pieces individually, since one of them is probably the culprit. If each piece loses a little memory, a new pool per batch helps. (`max_tasks_per_child` would be made for it, but can hang forever before Python 3.15.) [If a worker dies](/programming/python/29-processes/#if-a-worker-dies)

**They may ask next.** *How do you recognise the OOM killer?* Exit code -9, so signal 9, and a line in `journalctl -k`.

</details>

## Inside Python: memory and speed

<details>
<summary><strong>Basic</strong> · How does Python free memory?</summary>

**Short answer.** Each object counts how many references point to it. At zero, it is freed immediately. For objects that point to each other in a ring, a garbage collector searches from time to time.

**Go deeper.** `del x` only removes the name, not necessarily the object. A leak in Python therefore means: something still holds a reference, usually a dictionary, a cache or a list at module level. [Counting the strings](/programming/python/32-memory/#counting-the-strings), [Rings: the garbage collector](/programming/python/32-memory/#rings-the-garbage-collector)

**They may ask next.** *Can the garbage collector be switched off?* Yes, `gc.disable()`. The counting continues, only rings remain. Some services do this against pauses. Measure before.

</details>

<details>
<summary><strong>Intermediate</strong> · The memory of a service grows by the hour. How do you search?</summary>

**Short answer.** Compare two snapshots with `tracemalloc`: which line has allocated more and more? Then ask who is holding these objects.

**Go deeper.** Typical culprits: a cache without a limit, `functools.cache` on a method, growing global lists, tasks that never end. If Python's own numbers do not grow, but those of the process do, the leak is in a C library, or the memory is fragmented. [Find a leak](/programming/python/32-memory/#find-a-leak)

**They may ask next.** *What helps immediately?* A limit and a restart after N requests, for example `--limit-max-requests` in uvicorn. That is a plaster, not a cure.

</details>

<details>
<summary><strong>Intermediate</strong> · I have deleted a large list. Why does the process not become smaller?</summary>

**Short answer.** Python and the C library keep freed memory for the next time. It is only returned if whole areas are free.

**Go deeper.** In one single corner, a small object can hold an area of 1 MB. So avoid the peak: process as a stream, or do the large thing in a process of its own, which gives back everything at its end. ["I have deleted it, and nothing becomes free"](/programming/python/32-memory/#i-have-deleted-it-and-nothing-becomes-free)

**They may ask next.** *Is this a leak?* Only if it continues to grow under the same load. A plateau is not one.

</details>

<details>
<summary><strong>Intermediate</strong> · Why is Python slower than Go or C?</summary>

**Short answer.** Each step is decided at run time: which types are these, which `+` belongs to them, where does the result go? Every number is an object in memory. In C, `a + b` is one machine instruction.

**Go deeper.** The adaptive interpreter since 3.11 remembers the types it has seen and takes shortcuts. In practice, it is often unimportant, because the time is spent in the database or on the network. [Why is Python slow?](/programming/python/33-bytecode/#why-is-python-slow), [The adaptive interpreter](/programming/python/33-bytecode/#the-adaptive-interpreter)

**They may ask next.** *What do you do if it matters?* Measure, a better algorithm, less work, a ready library in C, and only then your own extension or a different language. [Do I need this?](/programming/python/35-extensions/#do-i-need-this)

</details>

<details>
<summary><strong>Basic</strong> · A script is too slow. What is your first step?</summary>

**Short answer.** Measure where the time goes, with `cProfile`, or py-spy if it is already running. Not guess.

**Go deeper.** Then the largest item first. Often it is a search in a list within a loop, or the same query a thousand times. Afterwards, measure again, and check that the result is the same. [Look first](/programming/python/34-performance/#look-first), [Read a profile](/programming/python/34-performance/#read-a-profile)

**They may ask next.** *When do you stop?* When the goal is reached. So agree on a goal before.

</details>

<details>
<summary><strong>Intermediate</strong> · What does this cost, and how do you make it better?</summary>

```python norun
for order in orders:              # 100,000
    if order.guest in blocked:    # a list with 10,000 names
        reject(order)
```

<details>
<summary>Show the answer</summary>

**Short answer.** For each order, the whole list is searched: up to a billion comparisons. `blocked = set(blocked)` before the loop makes it 100,000 lookups.

**Go deeper.** It is about how the effort grows, not about the seconds today: O(n × m) against O(n + m). Such places do not stand out with 100 test entries. [How does it grow?](/programming/python/34-performance/#how-does-it-grow)

**They may ask next.** *When is the list still better?* With a handful of entries, there is no difference. And if the values cannot be hashed.

</details>

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>functools.cache</code> do, and what can go wrong?</summary>

**Short answer.** It remembers the result for each combination of arguments. The arguments must be hashable. It has no limit, so it grows forever if there are many different ones.

**Go deeper.** `lru_cache(maxsize=1000)` limits it. On a method, it also holds `self`, and the objects are never freed. And it never becomes outdated: for prices or permissions, you need an expiry time. [Ready to use: caching](/programming/python/15-decorators/#ready-to-use-caching), [Caches with a limit](/programming/python/32-memory/#caches-with-a-limit)

**They may ask next.** *With 8 worker processes?* Each one has its own cache. For a common one, take Redis, and think about how it becomes invalid.

</details>

<details>
<summary><strong>Advanced</strong> · What happens between <code>python app.py</code> and the first executed line?</summary>

**Short answer.** The text is split into tokens, turned into a tree, and compiled into bytecode, one code object per function. The interpreter then executes this step by step.

**Go deeper.** Imported modules are stored as `.pyc` in `__pycache__`, with the time and size of the source, so that this is skipped the next time. The started file itself is not stored. `dis.dis(f)` shows the steps. [Four stations](/programming/python/33-bytecode/#four-stations), [Where do the steps stay?](/programming/python/33-bytecode/#where-do-the-steps-stay)

**They may ask next.** *Is it worth delivering only the `.pyc` files to hide the code?* No, they can be translated back quite well.

</details>

<details>
<summary><strong>Advanced</strong> · Numpy is a hundred times faster than my loop. Why?</summary>

**Short answer.** The loop runs in C, over numbers that lie directly next to each other in memory, all of the same type. No objects, no type questions, and the processor calculates several at once.

**Go deeper.** The gain is only there if whole arrays are calculated. A Python loop over the elements of an array is even slower than over a list. [Many numbers: NumPy](/programming/python/34-performance/#many-numbers-numpy)

**They may ask next.** *What must you watch out for?* Fixed sizes: `int64` overflows silently, unlike the integers of Python. And cutting out gives a view, not a copy.

</details>

<details>
<summary><strong>Advanced</strong> · When would you write an extension in C or Rust, and what do you watch out for?</summary>

**Short answer.** If a profile shows a small, calculating part, and no library has it already. Then few, large calls, since each crossing of the border costs.

**Go deeper.** In C, an error is not an exception, but a crash of the whole process, or a security hole. Rust with PyO3 prevents most of this. And you need wheels for every platform. [What does the border cost?](/programming/python/35-extensions/#what-does-the-border-cost), [What can go wrong?](/programming/python/35-extensions/#what-can-go-wrong)

**They may ask next.** *Cheapest way to call an existing C library?* `ctypes` or `cffi`, without a compiler on the target. But declare `argtypes` and `restype`, or it crashes.

</details>

## Services, data and containers

<details>
<summary><strong>Basic</strong> · Which timeouts does an HTTP client need?</summary>

**Short answer.** One for connecting, one for reading, and one for the whole. Without any, a call can wait forever, and at some point all threads are waiting.

**Go deeper.** The read timeout only counts the pause between two pieces. A server that sends one byte every second never triggers it. `requests` has no timeout at all by default, httpx has 5 seconds. [Timeouts: four of them](/programming/python/25-http-and-apis/#timeouts-four-of-them)

**They may ask next.** *How do you choose the value?* From the measured times of the other side, a little above the p99, and less than your own caller is prepared to wait. [What is a good time limit?](/programming/python/41-failure/#what-is-a-good-time-limit)

</details>

<details>
<summary><strong>Intermediate</strong> · When may you repeat a failed request?</summary>

**Short answer.** If repeating does no harm: with GET, PUT and DELETE by definition, with POST only with a key against double execution. And only for errors that can go away: 429, 502, 503, 504, connection errors.

**Go deeper.** With growing pauses, chance (jitter), a limit, and `Retry-After`. After a timeout, you do *not know* whether it was executed. [Try again, but politely](/programming/python/25-http-and-apis/#try-again-but-politely), [Never order twice](/programming/python/25-http-and-apis/#never-order-twice)

**They may ask next.** *Why chance?* Otherwise, all clients come back at the same moment, and knock the server over again. [When retrying kills](/programming/python/41-failure/#when-retrying-kills)

</details>

<details>
<summary><strong>Intermediate</strong> · <code>def</code> or <code>async def</code> in FastAPI?</summary>

**Short answer.** `async def` only if everything in it is awaited. If it calls blocking things, such as a normal database driver, take `def`. FastAPI then runs it in a thread.

**Go deeper.** The bad case is `async def` with a blocking call: it stops *all* requests of this process. The pool for `def` has 40 threads, which can also be a limit. [`def` or `async def`?](/programming/python/36-web-services/#def-or-async-def)

**They may ask next.** *How many workers?* About one per processor when calculating. In Kubernetes, usually one per pod, and more pods.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you make sure that no request gets lost when a service is restarted?</summary>

**Short answer.** After SIGTERM: no longer ready, accept nothing new, finish what is running, close the connections, end. All within a time limit.

**Go deeper.** In Kubernetes, new requests still arrive for a few seconds, since the information spreads slowly. So a short pause in `preStop`. And Python must receive the signal at all: `CMD ["python", ...]` as a list, not through a shell. [The clean stop](/programming/python/36-web-services/#the-clean-stop), [Process 1 is different](/programming/python/38-containers/#process-1-is-different)

**They may ask next.** *What is the difference between "alive" and "ready"?* Not alive leads to a restart, not ready only to no traffic. The database never belongs in "alive": a restart does not repair it. It belongs in "ready" only if nothing works without it. Even then there is a price: if all copies share one database, a short break makes all of them unready at the same moment, and the guests see the error page of the load balancer instead of yours. [Alive, and ready](/programming/python/36-web-services/#alive-and-ready)

</details>

<details>
<summary><strong>Basic</strong> · How do you prevent SQL injection?</summary>

**Short answer.** Never put values into the SQL text, but hand them over separately: `execute("... WHERE name = ?", (name,))`. The database then never takes them for commands.

**Go deeper.** An f-string is wrong here, even with careful quoting. Names of tables and columns cannot be handed over in this way: choose them from a fixed list. In addition, a database user with few rights. [SQL injection](/programming/python/27-databases/#sql-injection)

**They may ask next.** *Does an ORM protect?* Yes, as long as you do not use its door for raw SQL with an f-string.

</details>

<details>
<summary><strong>Intermediate</strong> · Two guests book the last table at the same time. How do you prevent a double booking?</summary>

**Short answer.** Let the database decide: a unique constraint, or an `UPDATE ... WHERE free > 0`, and look at how many rows were changed. "First read, then write" in Python is not enough.

**Go deeper.** `SELECT ... FOR UPDATE` locks the row. Or `SERIALIZABLE`, and repeat if there is a conflict. A lock in the program does not help as soon as there are two processes. [Two at the same time](/programming/python/27-databases/#two-at-the-same-time), [Let the database say no](/programming/python/27-databases/#let-the-database-say-no)

**They may ask next.** *What do you show the second guest?* A clear 409, with "just gone", and not an error 500.

</details>

<details>
<summary><strong>Intermediate</strong> · A page needs 3 seconds, the database is bored. What do you suspect?</summary>

**Short answer.** The N+1 problem: one query for the list, and then one for each entry. 500 quick queries with 5 ms each.

**Go deeper.** You see it by counting the queries per request, or in a trace. The repair: a join, or one query with `= ANY(...)`. [Why is it slow?](/programming/python/27-databases/#why-is-it-slow), [And ORMs?](/programming/python/27-databases/#and-orms)

**They may ask next.** *If it is a single slow query?* `EXPLAIN ANALYZE`, and look for a scan through everything where an index is missing.

</details>

<details>
<summary><strong>Intermediate</strong> · How large should the pool of database connections be?</summary>

**Short answer.** Smaller than most think. The database works on about as many queries at once as it has processors, a few more for waiting on the disk. The rest only waits there instead of here.

**Go deeper.** Calculate it across all processes: 4 workers × 5 pods × 20 = 400 connections, PostgreSQL allows 100 by default. Set a time limit for waiting for one. [Pools: smaller than you think](/programming/python/48-load/#pools-smaller-than-you-think), [Many connections: a pool](/programming/python/27-databases/#many-connections-a-pool)

**They may ask next.** *How do you calculate the need?* Little's law: requests per second × seconds per query. 200 × 0.01 = 2 are busy on average.

</details>

<details>
<summary><strong>Intermediate</strong> · What does a good Dockerfile for Python look like?</summary>

**Short answer.** A slim base with a fixed version, first the lock file and the packages, then the code, two stages, its own user, `CMD` as a list, and `PYTHONUNBUFFERED=1`.

**Go deeper.** The order decides about the cache: a change in the code must not install all packages anew. `.dockerignore` keeps `.git`, `.venv` and `.env` out. [The image as it should be](/programming/python/38-containers/#the-image-as-it-should-be), [`.dockerignore`: first forbid everything](/programming/python/38-containers/#dockerignore-first-forbid-everything)

**They may ask next.** *Why not Alpine?* It uses musl instead of glibc. Many wheels do not fit, are built from source, and the image ends up larger and slower to build.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>docker logs</code> stays empty, although the program prints. Why?</summary>

**Short answer.** If the output is not a terminal, Python collects it in a buffer of a few kilobytes. It appears later, or never, if the process is killed.

**Go deeper.** `PYTHONUNBUFFERED=1`, `python -u`, or logging, which writes to standard error after each line. [Empty logs](/programming/python/38-containers/#empty-logs)

**They may ask next.** *Does this cost speed?* Only with a great many lines. Then the number of lines is the actual problem.

</details>

<details>
<summary><strong>Advanced</strong> · In the container with 1 CPU, your program starts 64 threads. Why, and what do you do?</summary>

**Short answer.** `os.cpu_count()` shows the processors of the machine, not the limit of the container. `os.process_cpu_count()` considers the allowed cores, but not a quota either. So state the number explicitly.

**Go deeper.** Quotas slow the process down in pieces: it runs for a few milliseconds and is then stopped for the rest of the period. Libraries such as NumPy have their own variables (`OMP_NUM_THREADS`). [Processor: Python counts the wrong cores](/programming/python/38-containers/#processor-python-counts-the-wrong-cores)

**They may ask next.** *And memory?* Python knows no limit either. It grows until the kernel kills the process, exit code 137. [Memory: Python does not know the limit](/programming/python/38-containers/#memory-python-does-not-know-the-limit)

</details>

<details>
<summary><strong>Basic</strong> · Why must you never load a <code>pickle</code> from a stranger?</summary>

**Short answer.** Loading executes commands that are in the file. A pickle is not data, but a small program.

**Go deeper.** You cannot make it safe with a check beforehand. For data between programs: JSON, with a check of the form at the entrance. The same goes for `yaml.load` without the safe loader and for `eval`. [Why `pickle` cannot be made safe](/programming/python/39-security/#why-pickle-cannot-be-made-safe)

**They may ask next.** *Where does it hide?* In models for machine learning, in caches, in queues, and in session cookies of old web frameworks.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you store passwords?</summary>

**Short answer.** Not at all if possible, but use a login service. Otherwise with a slow function made for it, such as Argon2 or `hashlib.scrypt`, with a salt of its own for each one.

**Go deeper.** SHA-256 is too fast: a graphics card tries billions per second. Compare with `hmac.compare_digest`. Make random values with `secrets`, never with `random`. [Passwords](/programming/python/39-security/#passwords), [Tokens that nobody can forge](/programming/python/39-security/#tokens-that-nobody-can-forge)

**They may ask next.** *And secrets that the program itself needs?* From files or environment variables that the platform supplies, never in Git, the image, arguments or logs.

</details>

<details>
<summary><strong>Intermediate</strong> · Your service loads a picture from an address that the user enters. What can happen?</summary>

**Short answer.** It becomes a messenger into your internal network: `http://169.254.169.254/` gives credentials in the cloud, or it reaches the admin page of another service. This is called SSRF.

**Go deeper.** Allow only http and https, resolve the name yourself, refuse internal addresses, check each redirect again, and connect to exactly the address that was checked. Better still: a proxy that only lets certain goals through. [Your service as a messenger: SSRF](/programming/python/39-security/#your-service-as-a-messenger-ssrf)

**They may ask next.** *Why is checking the name not enough?* The name can point to a harmless address during the check, and to an internal one a moment later.

</details>

## Automation and the cloud

<details>
<summary><strong>Basic</strong> · You have to run a command on 200 servers. How do you build this in Python?</summary>

**Short answer.** A function for one server that returns a result, never an exception, with a timeout. A pool with 20 to 50 threads around it. At the end a table, and an exit code that says whether all succeeded.

**Go deeper.** `ssh -o BatchMode=yes -o ConnectTimeout=5 -- host command`, with `subprocess`. Exit code 255 comes from SSH itself, all others from the command. For regular configuration, take Ansible. [Many servers](/programming/python/26-servers-and-cloud/#many-servers)

**They may ask next.** *How do you prevent a mistake from hitting all 200?* Dry run, one server first, then waves, and stop at the first failures.

</details>

<details>
<summary><strong>Intermediate</strong> · Where does boto3 get its credentials from, and which way is best?</summary>

**Short answer.** It searches in a fixed order: arguments, environment, files in the home directory, then the role of the machine or pod. On servers, the role is best, since there is nothing to steal and it is renewed by itself.

**Go deeper.** In pipelines: OIDC instead of stored keys. Always check with `sts get-caller-identity` as whom you are working before anything is deleted. [Where do the credentials come from?](/programming/python/26-servers-and-cloud/#where-do-the-credentials-come-from)

**They may ask next.** *The list shows only 1,000 objects. Why?* The answer comes in pages. Use a paginator. [Pages](/programming/python/25-http-and-apis/#pages)

</details>

<details>
<summary><strong>Intermediate</strong> · What does idempotent mean, and how do you build it?</summary>

**Short answer.** Executing it several times has the same effect as once. Describe the desired state, look, and only change the difference.

**Go deeper.** Creating a directory: `mkdir(exist_ok=True)`. A line in a file: search and replace instead of appending. For orders: a key that the database only accepts once. [the agent](/programming/python/54-project-configuration-tool/#step-1-the-agent), [Never order twice](/programming/python/25-http-and-apis/#never-order-twice)

**They may ask next.** *How do you test it?* Run it twice. The second run must change nothing.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you write a script that deletes old things in the cloud?</summary>

**Short answer.** It shows by default what it would delete, and only does it with an explicit switch. It has a protection list, an upper limit, and a log of everything.

**Go deeper.** If it wants to delete more than, say, 20 %, it stops: probably the query is wrong and not the world. Everything unknown is kept. Work with a role that is only allowed to do this. [The rules for programs with great power](/programming/python/26-servers-and-cloud/#the-rules-for-programs-with-great-power), [What you build](/programming/python/51-project-cloud-inventory/#what-you-build)

**They may ask next.** *The API gives an empty list of what is in use. What does your script do?* It stops. Empty can mean "no permission", and otherwise everything would be deleted.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you replace a file so that nobody ever sees half of it?</summary>

**Short answer.** Write into a new file in the same directory, `flush` and `os.fsync`, then `os.replace`. The exchange is a single step.

**Go deeper.** The same directory, since across file systems it would be a copy. Take over the rights. For safety against a power failure, also `fsync` the directory. [Write without losing anything](/programming/python/09-files-and-paths/#write-without-losing-anything)

**They may ask next.** *Two programs do that at the same time?* Both files are whole, but one change is lost. Then you need a lock, or a database.

</details>

<details>
<summary><strong>Intermediate</strong> · A cron job in Python: what must you think of?</summary>

**Short answer.** A full path to the Python of the environment, a time limit, a lock against running twice, logs, an exit code that somebody looks at, and an alarm if it did *not* run.

**Go deeper.** cron has a different `PATH` and different variables than your terminal. The lock with `fcntl.flock` disappears by itself if the process dies, unlike a file. [The modes of `open`](/programming/python/09-files-and-paths/#the-modes-of-open), [All important arguments of `run`](/programming/python/23-other-programs/#all-important-arguments-of-run), [What you build](/programming/python/50-project-backup-checker/#what-you-build)

**They may ask next.** *How do you notice that it no longer runs?* It leaves behind the time of its last success, and a different system alarms if it is too old.

</details>

<details>
<summary><strong>Intermediate</strong> · Which traps does YAML have?</summary>

**Short answer.** `no` and `on` become truth values, `1.10` becomes the number 1.1, and `22:30` can become the number 1350, because YAML 1.1 reads it with base 60 (22 × 60 + 30). So put texts in quotes.

**Go deeper.** Load with `yaml.safe_load` and then check the form, for example with pydantic. For your own settings, TOML is the calmer choice, and it is in the standard library for reading. [YAML: friendly, and full of traps](/programming/python/24-data-formats/#yaml-friendly-and-full-of-traps)

**They may ask next.** *How do you load a file with several documents?* `safe_load_all`, common in Kubernetes.

</details>

<details>
<summary><strong>Intermediate</strong> · Python or Bash?</summary>

**Short answer.** Bash if it is mainly about calling programs one after another, on one page. Python as soon as there are data structures, error handling, tests or HTTP.

**Go deeper.** A practical sign: the first array or the first JSON in Bash. And Python inside a minimal image is sometimes not available, then Bash or Go is the better way. [Should you call it at all?](/programming/python/23-other-programs/#should-you-call-it-at-all)

**They may ask next.** *And Python or Go?* Go for a tool that must run on many machines without installation, or for many connections. Python for speed of development, data and gluing. See [the Go course](/programming/go/).

</details>

## Complex systems

<details>
<summary><strong>Intermediate</strong> · What is a circuit breaker?</summary>

**Short answer.** If a service fails several times, the breaker opens: calls fail immediately, without waiting. After some time, it lets a single one through as a test.

**Go deeper.** It protects both sides: the caller from full waiting rooms, the sick service from load. It does not replace timeouts, but builds on them. [The breaker](/programming/python/41-failure/#the-breaker)

**They may ask next.** *What do you show in the meantime?* Plan B: the last known value, a reduced page, or "later". This has to be decided beforehand, not at night. [And then? Plan B](/programming/python/41-failure/#and-then-plan-b)

</details>

<details>
<summary><strong>Intermediate</strong> · Is there "exactly once" with queues?</summary>

**Short answer.** Not with delivery. If the confirmation gets lost, the queue has to send again, or lose the job. So at least once, and the processing must be harmless when repeated.

**Go deeper.** With a key per job, and the effect and the note "done" in one transaction, the *effect* comes exactly once. [Do it twice without harm](/programming/python/42-job-queue/#do-it-twice-without-harm)

**They may ask next.** *And an email?* There, it is not possible. You can only choose: rather twice or rather never.

</details>

<details>
<summary><strong>Advanced</strong> · An order goes into the database and an event into the queue. How do you make sure that neither is missing?</summary>

**Short answer.** The outbox pattern: write the event into a table in the same transaction as the order. A second program reads this table and sends it.

**Go deeper.** Without this, there is always a moment between the two writes in which the program can die. The second program sends at least once, so the receivers must be able to cope with repetitions. [The outbox: order and job, both or neither](/programming/python/42-job-queue/#the-outbox-order-and-job-both-or-neither)

**They may ask next.** *And a transaction across both systems?* Two-phase commit exists: first ask all participants whether they can do it, and only if all say yes, tell all to do it. But it locks for a long time if a participant is missing, and most queues do not support it.

</details>

<details>
<summary><strong>Advanced</strong> · A worker with a lease of 30 seconds was frozen for 40 seconds. What can happen?</summary>

**Short answer.** Its job has long been given to another one. When it wakes up, it does not know that, and writes its old result over the new one.

**Go deeper.** Protection: a number that grows with each assignment, a fencing token. The place where it writes refuses smaller numbers. A clock in the worker is not enough, since it can be frozen right after looking at it. [the dead man who comes back](/programming/python/42-job-queue/#step-4-the-dead-man-who-comes-back), [A lock across machines](/programming/python/44-several-machines/#a-lock-across-machines)

**They may ask next.** *What can freeze a process?* Too little CPU in a container, swap, a virtual machine that is being moved, a debugger.

</details>

<details>
<summary><strong>Intermediate</strong> · Queue or log (such as Kafka)?</summary>

**Short answer.** In a queue, a job disappears when it is done, and any worker takes the next one. In a log, everything remains, and each reader has their own bookmark.

**Go deeper.** Queue for work that somebody has to do. Log for events that several want to read, also later, and in order. Order exists only within a partition, so choose the key accordingly. [Queue or log?](/programming/python/43-streams/#queue-or-log), [Partitions: order, but only where it matters](/programming/python/43-streams/#partitions-order-but-only-where-it-matters)

**They may ask next.** *A reader falls behind. What do you do?* Measure the lag, more partitions and readers, process in batches. And find out whether one bad message is blocking everything.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you store data so that they survive a power failure?</summary>

**Short answer.** First append the change to a log and `fsync` it, then say "stored". At the start, read the log again and throw away a torn end.

**Go deeper.** `write` alone only reaches the memory of the operating system. Each entry has a length and a checksum, so that half an entry is recognised. This is how databases do it (write-ahead log). [the journal](/programming/python/53-project-job-system/#step-2-the-journal), [A log on the disk](/programming/python/43-streams/#a-log-on-the-disk)

**They may ask next.** *`fsync` is slow. What then?* Collect the entries of several clients, and confirm them with a single `fsync` (group commit).

</details>

<details>
<summary><strong>Advanced</strong> · Three machines have to agree on who is the leader. Why three, and how?</summary>

**Short answer.** A majority decides. With three, one may fail. With two, neither would have a majority if the connection breaks, so two are no better than one.

**Go deeper.** Each term of office has a number. Whoever sees a higher one gives up. In practice, you take etcd, Consul, or a lease in the database, and do not write it yourself. [Who is the leader?](/programming/python/44-several-machines/#who-is-the-leader), [Majorities, calculated](/programming/python/44-several-machines/#majorities-calculated)

**They may ask next.** *Is there really never more than one leader?* There can be two who *believe* it for a short time. So the leader must prove itself with its number for everything it writes.

</details>

<details>
<summary><strong>Advanced</strong> · How do you rename a column without downtime?</summary>

**Short answer.** In several steps: add the new column, write both, copy the old data in small pieces, read the new one, stop writing the old one, delete it later. Each step can be taken back, except the last ones: once nobody writes the old column any more, going back means copying back, and once it is deleted, only the backup helps. So wait a few days before each of these two.

**Go deeper.** The reason: during the change, old and new code run at the same time. And `ALTER TABLE` needs a lock. If it waits for a long query, everyone else waits behind it, so set `lock_timeout`. [The recipe: expand and contract](/programming/python/45-changes/#the-recipe-expand-and-contract), [`ALTER TABLE` and the queue that nobody sees](/programming/python/45-changes/#alter-table-and-the-queue-that-nobody-sees)

**They may ask next.** *How do you know that the copy is right?* Read both for a while and count the differences. [Trust, but compare](/programming/python/45-changes/#trust-but-compare)

</details>

<details>
<summary><strong>Intermediate</strong> · The service can handle 500 requests per second. Now 800 are coming. What happens, and what should happen?</summary>

**Short answer.** Without protection, the queue grows, all wait longer and longer, clients give up and repeat, and in the end almost nobody gets an answer. It should refuse 300 immediately, with 503 and `Retry-After`.

**Go deeper.** Limit the queue and look at the age of the waiting: do not start anything whose caller has already left. Then the 500 still work well. [Turn away in time](/programming/python/48-load/#turn-away-in-time), [Limits: who may come in?](/programming/python/48-load/#limits-who-may-come-in)

**They may ask next.** *Why does the answer time already rise at 80 %?* Requests come by chance, not evenly. The closer to the limit, the longer the queue, and it explodes shortly before 100 %.

</details>

<details>
<summary><strong>Intermediate</strong> · What does a trace show that logs and metrics do not?</summary>

**Short answer.** Where the time of *one* request went, across all services. Metrics say *that* it is slow, traces *where*, logs *why*.

**Go deeper.** The header `traceparent` carries the number along. Without passing it on, the trace ends there. Usually only a sample is kept, but preferably all the slow and faulty ones. [Three questions, three tools](/programming/python/47-observing/#three-questions-three-tools), [Across the border: `traceparent`](/programming/python/47-observing/#across-the-border-traceparent)

**They may ask next.** *May the guest number be a label in a metric?* No. Every value creates a new series, and the memory of the monitoring explodes. It belongs in the log or trace. [Labels: the explosion](/programming/python/47-observing/#labels-the-explosion)

</details>

<details>
<summary><strong>Intermediate</strong> · The average response time is 80 ms, and guests complain. Why?</summary>

**Short answer.** The average hides the slow ones. With p99 = 4 s, every hundredth request is terrible, and of the pages that need 30 requests, about every fourth one contains one (1 − 0.99³⁰ = 26 %).

**Go deeper.** Calculated: 1 − 0.99³⁰ ≈ 26 % of such pages are affected. Percentiles of several servers must not be averaged. You add up the boxes of the histograms. [Percentiles, and how to get them wrong](/programming/python/47-observing/#percentiles-and-how-to-get-them-wrong)

**They may ask next.** *What are typical causes?* Waiting for a connection from the pool, a cache that is just expiring, locks, a single slow neighbour.

</details>

<details>
<summary><strong>Intermediate</strong> · When should an alarm wake somebody?</summary>

**Short answer.** If guests are affected, or will be soon, and a person can and must do something now. Everything else belongs in a ticket or in the chat.

**Go deeper.** Alarm at the symptom, not at the cause: "orders fail", not "CPU at 80 %". With a duration against short peaks, grouping, and a hint on what to do. [From a promise to an alarm](/programming/python/47-observing/#from-a-promise-to-an-alarm), [rules, and a judge](/programming/python/55-project-monitoring-system/#step-2-rules-and-a-judge)

**They may ask next.** *Who watches the monitoring?* It regularly sends a sign of life to somebody outside, who alarms if it is missing.

</details>

<details>
<summary><strong>Advanced</strong> · How do you divide a program of 50,000 lines?</summary>

**Short answer.** By topics, not by kind: "orders", "guests", each with its own interface. In the middle the rules, without a database and web. The outside depends on the inside, never the other way round.

**Go deeper.** You notice good borders by the fact that a change usually stays within one directory. A test guards the directions of the imports. Separate services only if teams or load demand it, since a function call then becomes a network that can fail. [The layers, with code](/programming/python/40-larger-programs/#the-layers-with-code), [One program or many services?](/programming/python/40-larger-programs/#one-program-or-many-services)

**They may ask next.** *How do you start in an old, tangled one?* Tests around the part that has to change anyway, take out the decision, repeat. No large rebuild.

</details>

<details>
<summary><strong>Intermediate</strong> · What must a plugin system be able to do?</summary>

**Short answer.** A clear contract, finding the plugins, and a border: one broken plugin must not bring everything down.

**Go deeper.** Entry points find installed packages. `try` around each call protects from exceptions, but not from endless loops, memory and malice. Only a process of its own with a time limit helps there. [The contract](/programming/python/46-plugins/#the-contract), [When a plugin misbehaves](/programming/python/46-plugins/#when-a-plugin-misbehaves)

**They may ask next.** *The interface has to change. How?* Give it a version number, add new things so that old ones still run, warn, and only remove them later.

</details>

## What is wrong here?

<details>
<summary><strong>Basic</strong> · Find the fault.</summary>

```python norun
try:
    save(order)
except:
    print("something went wrong")
```

<details>
<summary>Show the answer</summary>

**Short answer.** Everything is caught, even Ctrl+C and typing mistakes in the code. What went wrong is thrown away, and the program continues as if it had been saved.

**Go deeper.** Better: catch the expected error, `log.exception(...)`, and then `raise` or an answer that says that nothing was saved. [The wide net](/programming/python/10-errors/#the-wide-net)

**They may ask next.** *When is a wide `except Exception` right?* At the outermost border, for example per job in a worker: log it, mark the job as failed, go on.

</details>

</details>

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```python norun
async def report(guests):
    for guest in guests:
        response = requests.get(f"{URL}/{guest}")
        await store(response.json())
```

<details>
<summary>Show the answer</summary>

**Short answer.** `requests` blocks the event loop: during each query, the whole program stands still. In addition, there is no timeout, no check of the status, and everything runs one after another.

**Go deeper.** With `httpx.AsyncClient`, a semaphore and a `TaskGroup`, it becomes parallel and polite. [The most important mistake](/programming/python/30-asyncio/#the-most-important-mistake), [Not too many at once](/programming/python/30-asyncio/#not-too-many-at-once)

**They may ask next.** *And if there is only this one library?* `await asyncio.to_thread(requests.get, url, timeout=5)`.

</details>

</details>

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```python norun
if not os.path.exists("/tmp/report.lock"):
    open("/tmp/report.lock", "w").close()
    make_report()
    os.remove("/tmp/report.lock")
```

<details>
<summary>Show the answer</summary>

**Short answer.** Between looking and creating, a second process can do the same. And if `make_report` fails, the lock remains there forever.

**Go deeper.** Creating with `open(path, "x")` is one single step. Better still is `fcntl.flock`, which the operating system releases at the end of the process, no matter how it ends. [Look before you leap, or ask forgiveness](/programming/python/10-errors/#look-before-you-leap-or-ask-forgiveness)

**They may ask next.** *And across two servers?* A file is not enough. Then a lease in the database, with a fencing token.

</details>

</details>

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```python norun
@app.get("/files/{name:path}")
def download(name: str):
    return FileResponse(f"/srv/menus/{name}")
```

<details>
<summary>Show the answer</summary>

**Short answer.** `../../etc/passwd` leaves the directory. The user may read every file that the service may read.

**Go deeper.** Build the path, make it absolute with `resolve()`, and then check with `is_relative_to("/srv/menus")`. Or better, do not use names from outside at all, but numbers from the database. [File names from strangers](/programming/python/39-security/#file-names-from-strangers)

**They may ask next.** *Is it enough to remove `../`?* No. `....//` becomes `../` after removing, an absolute path needs no dots, and links lead out too.

</details>

</details>

<details>
<summary><strong>Intermediate</strong> · Find the fault.</summary>

```python norun
def total(orders):
    return sum(order.price for order in orders if order.price > 0) / len(orders)

print(total(row for row in rows))
```

<details>
<summary>Show the answer</summary>

**Short answer.** A generator has no `len()`, so there is a `TypeError`. It would also be empty after the sum. And it divides by all orders, not by the counted ones, and by zero if there are none.

**Go deeper.** Collect it once: `prices = [order.price for order in orders if order.price > 0]`, and handle the empty case explicitly. The name does not fit either: it is an average. [The trap: a generator is used up](/programming/python/12-generators/#the-trap-a-generator-is-used-up)

**They may ask next.** *Which test would have found this?* One that hands over a generator, as the program does, one with an empty list, and one with a price of 0. [Which cases?](/programming/python/18-testing/#which-cases)

</details>

</details>

<details>
<summary><strong>Advanced</strong> · Find the fault.</summary>

```python norun
pool = ThreadPoolExecutor(4)

def make_menu(day):
    parts = [pool.submit(load, day, kind) for kind in KINDS]
    return [part.result() for part in parts]

menus = list(pool.map(make_menu, DAYS))
```

<details>
<summary>Show the answer</summary>

**Short answer.** The outer tasks occupy all 4 threads and wait for inner tasks, which find no free thread. The program stands still forever.

**Go deeper.** A task must not wait for something that needs the same pool. Two pools, or load everything flat in one level. It always works with three days, and from four on it can stand still, depending on who is quicker. That is why it only appears in production. [Deadlock](/programming/python/28-threads/#deadlock), [How many threads?](/programming/python/28-threads/#how-many-threads)

**They may ask next.** *How do you see it?* `py-spy dump`: all threads are in `result()`.

</details>

</details>

## Scenarios: what do you do?

<details>
<summary><strong>Intermediate</strong> · After the update to Python 3.14, a service no longer starts. How do you proceed?</summary>

**Short answer.** Read the error, usually a package without a fitting wheel or a removed module. Roll back in production, and look for it calmly in a copy.

**Go deeper.** Read "What's New", let the tests run with `-W error::DeprecationWarning` on the *old* version, update the packages first and Python afterwards. Typical for 3.14: another way of starting processes, and annotations that are evaluated later. [Updating: neither never nor always](/programming/python/17-environments/#updating-neither-never-nor-always), [How a process begins](/programming/python/29-processes/#how-a-process-begins)

**They may ask next.** *How do you prevent the next surprise?* The pipeline already tests with the next version, in a job that is allowed to fail.

</details>

<details>
<summary><strong>Intermediate</strong> · At 100 % CPU, a service no longer answers. You are not allowed to restart it yet. What do you do?</summary>

**Short answer.** `py-spy dump --pid` shows where each thread stands, without changing anything. Two or three times in a row: if it always stands in the same place, that is the loop.

**Go deeper.** `py-spy record` draws a picture over 30 seconds. Then take the server out of the load balancer, save the data, and only then restart. [Look at a running program: py-spy](/programming/python/34-performance/#look-at-a-running-program-py-spy)

**They may ask next.** *It shows a regular expression. What is behind it?* Probably a pattern that tries out endlessly many combinations with a certain text (ReDoS). [Patterns that never finish](/programming/python/39-security/#patterns-that-never-finish)

</details>

<details>
<summary><strong>Intermediate</strong> · The pipeline fails once in 20 runs, always with a different test. What do you do?</summary>

**Short answer.** I do not click on "again", but search for the common cause: order of the tests, shared data, the clock, the network, too little time.

**Go deeper.** Run them in random order and many times, until it can be repeated. Typical: a test leaves something behind that another one needs or that disturbs it. Whoever gets used to red no longer notices the real error. [Good tests, bad tests](/programming/python/18-testing/#good-tests-bad-tests)

**They may ask next.** *What do you do until then?* Take the test out visibly, with a ticket and a date. Not a silent repetition.

</details>

<details>
<summary><strong>Intermediate</strong> · You take over a service without tests and documentation. The first week?</summary>

**Short answer.** First run it, and find out who uses it and how it is delivered. Then secure the most important paths with a few tests from outside. Only then change anything.

**Go deeper.** Read the logs, the last changes and the tickets. Lock the versions if there is no lock file yet. Write down what you learn. [Bring an old project into order](/programming/python/20-style-and-checks/#bring-an-old-project-into-order)

**They may ask next.** *Your first change?* Something small and useful, to get to know the way into production.

</details>

<details>
<summary><strong>Advanced</strong> · Management wants to rewrite the Python service in Go because it is "slow". What do you say?</summary>

**Short answer.** First a question: what is slow, for whom, and what is the goal? Then measure. Usually, the time is spent in the database or waiting, and Go would wait just as long.

**Go deeper.** Often, one index or one saved N+1 is enough. If it is really the calculation: only this part, as an extension or as a small service. A complete rewrite costs months and brings new faults. [Look first](/programming/python/34-performance/#look-first), [Two questions](/programming/python/31-choosing/#two-questions)

**They may ask next.** *When would you agree?* If memory per connection, start time or delivery as one file are really the problem, and the team knows Go or wants to learn it.

</details>

<details>
<summary><strong>Advanced</strong> · You discover that a package in your lock file was taken over by an attacker two days ago. What do you do?</summary>

**Short answer.** First find out whether the bad version ran anywhere: laptops, pipelines, images, servers. Everything that was accessible there counts as stolen, so replace the keys. Then clean versions, and rebuild the images.

**Go deeper.** In this order, since replacing the package does not bring the stolen keys back. Inform the security team immediately, and keep the traces. Afterwards: checksums, waiting a few days with new versions, pipelines with few rights. [The packages of others](/programming/python/39-security/#the-packages-of-others)

**They may ask next.** *How do you find out in which images it is?* With a list of contents for each image (SBOM), or by searching the lock files of the delivered versions.

</details>

<details>
<summary><strong>Intermediate</strong> · You have to import a file of 200 GB into a database every night. How?</summary>

**Short answer.** As a stream: read line by line, check, write in batches of a few thousand, with `COPY` in PostgreSQL. Remember the position, so that it can continue after an abort.

**Go deeper.** Bad lines go into a file of their own, with number and reason, and above a certain number it stops. First load into a new table, then swap it in one step: nobody sees half of it. [Files that are larger than the memory](/programming/python/09-files-and-paths/#files-that-are-larger-than-the-memory), [Connect them like pipes](/programming/python/12-generators/#connect-them-like-pipes)

**They may ask next.** *It takes 10 hours, and there are only 6.* Measure where: reading, checking or writing. Then divide the file at line borders among processes, and create the indexes only after loading.

</details>

## How you work

<details>
<summary><strong>Intermediate</strong> · How do you review Python code of others?</summary>

**Short answer.** First: does it solve the right problem, and what happens in the case of an error? Then tests, names and borders. I leave the formatting to the machine.

**Go deeper.** In Python, I specifically look for: wide `except`, missing timeouts, SQL or shell with f-strings, changeable default values, blocking calls in `async`. [What no tool sees](/programming/python/20-style-and-checks/#what-no-tool-sees)

**They may ask next.** *How do you say that something is not good?* As a question or with a reason and a suggestion, and I separate "must" from "I would do it like this".

</details>

<details>
<summary><strong>Intermediate</strong> · How do you decide on a new package?</summary>

**Short answer.** Do I really need it, or is it 20 lines, or in the standard library? Then: is it maintained, how many further packages does it bring, does the licence fit?

**Go deeper.** Each package is foreign code that runs with your rights, also at the next update. Check the spelling of the name, since there are copies with typing mistakes on purpose. [Foreign code is foreign code](/programming/python/17-environments/#foreign-code-is-foreign-code), [The packages of others](/programming/python/39-security/#the-packages-of-others)

**They may ask next.** *And if a package is no longer maintained?* Plan the replacement. If your code uses it only in one place, that is one afternoon.

</details>

<details>
<summary><strong>Intermediate</strong> · Tell me about a mistake that you made.</summary>

**Short answer.** Take a real one. What happened, how you noticed it, what you did immediately, what you changed so that it does not happen again. One minute.

**Go deeper.** People listen for whether you look for the cause in the system ("the script had no dry run") or only for a culprit, also when it is yourself. If you do not have one from work: one of the [projects](/programming/python/50-project-backup-checker/) of this course is an honest answer.

**They may ask next.** *What did your team learn from it?* Name the check, the test or the limit that exists since then.

</details>

<details>
<summary><strong>Intermediate</strong> · What is new in Python that you find useful?</summary>

**Short answer.** One thing that you have really used, and say what for. For example `TaskGroup` (3.11), better error messages (3.10 to 3.14), or the interpreter without the GIL (officially supported since 3.14).

**Go deeper.** An honest "I use X, and I have only read about Y" is better than a list. [If one fails](/programming/python/30-asyncio/#if-one-fails), [Free-threaded Python: for whom?](/programming/python/31-choosing/#free-threaded-python-for-whom)

**They may ask next.** *How do you keep up to date?* "What's New" for each version, once a year. That is an hour.

</details>

## The last five minutes

"Do you have any questions for us?" is a part of the interview. Good questions show how you work, and they help you to decide:

- How does a change get from a laptop into production here, and how long does it take?
- When were you last woken at night, and what did you change afterwards?
- Which Python version runs in your oldest service, and who takes care of it?
- What would you like to have repaired after my first three months?

```next
Lena's cousin nods. "You can talk about it. Now I'd like to see it." She turns her laptop round. On the screen is a program that somebody wrote at four in the morning, and that has been running in the hospital ever since.
"It works," she says. "Mostly. Find out when it does not."
/programming/python/96-interview-tasks/ | Interview tasks
```
