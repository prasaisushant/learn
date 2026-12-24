---
title: Plugins and extensions
description: A program that strangers extend without opening your code. Registries, contracts that are checked, plugins from files and packages, separate processes, and what happens when one of them misbehaves.
sidebar:
  label: Plugins and extensions
  order: 46
---

*Tested with Python 3.14.6 and uv 0.11 on Linux. Time: about two hours with the lab.*

```story
The till can print receipts. Then the harbour wants a line with the ferry times on it. The airport wants everything in English as well. The market wants a joke.
Lena opens the code, adds an `if branch == "harbour"`, then a second one, then a third. In June there are 31 of them, and each request lands on her desk.
"How does the wall socket do it?" asks Mira.
"What do you mean?"
"The electrician who put it in twenty years ago didn't know our coffee machine. And yet it fits."
Lena looks at the wall for a long time. Two holes, 230 volts, and a promise.
```

```guess
? Your program loads plugins that other people have written. What may such a plugin do on the computer?
- Only what your interface offers
- Everything, except for reading files
+ Everything that your program itself may do: read files, delete, open connections
! Within one Python process there are no walls. A plugin is not a guest at the counter, but one behind it. This decides how you load it, and from whom.
```

## The basics first

### A list of functions is enough

A program that can be extended has **places** where others hang something in. In the simplest case, this is a list:

```python title="receipt.py"
extras = []


def extra(function):
    """Register a function that adds one line to each receipt."""
    extras.append(function)
    return function


def receipt(order):
    lines = [f"{order['product']}: {order['cents'] / 100:.2f}"]
    for function in extras:
        lines.append(function(order))
    return "\n".join(lines)


@extra
def ferry(order):
    return "next ferry: 14:10"


@extra
def joke(order):
    return f"{order['product']}s have no legs, and still they run out."


print(receipt({"product": "croissant", "cents": 280}))
```

```text
croissant: 2.80
next ferry: 14:10
croissants have no legs, and still they run out.
```

You know [`@extra`](/programming/python/15-decorators/) already: `extra(ferry)` is called, puts the function in the list, and gives it back unchanged. Flask, FastAPI and pytest all work this way.

What matters: **`receipt` no longer knows who is there.** The arrow has turned round. Before, the till knew the harbour. Now the harbour knows the till.

```cards
pipe | Place (hook) | Where something can be hung in: "after an order", "one line on the receipt"
key | Contract | What the function gets, what it returns, what it must not do
folder | Discovery | How the program finds the plugins: a list, a directory, installed packages
shield | Protection | What happens if one is slow, broken or malicious
```

### From a list to other files

So far, everything is in one file. The next step: the program looks into a directory, and loads whatever lies there. Whoever puts in a file has extended the program:

```python title="till.py"
import importlib.util
import pathlib
import sys


def load(path):
    """Run a Python file as a module, and return it."""
    name = f"till_plugins.{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    order = {"product": "tea", "cents": 300}
    for path in sorted(pathlib.Path("extras").glob("*.py")):
        module = load(path)
        print(f"{module.__name__}: {module.line(order)}")
```

```bash
mkdir -p extras
echo 'def line(order): return "next ferry: 14:10"' > extras/ferry.py
echo 'def line(order): return "Thank you! " + "*" * (order["cents"] // 100)' > extras/stars.py
python3 till.py
```

```text
till_plugins.ferry: next ferry: 14:10
till_plugins.stars: Thank you! ***
```

The four steps in `load` are what `import` does behind the scenes, only with a path that you choose:

1. **`spec_from_file_location(name, path)`**: a description, what the module is called and where it lies.
2. **`module_from_spec`**: an empty module.
3. **`sys.modules[name]`**: Python's list of all loaded modules. Some things (such as `dataclass`) look there.
4. **`exec_module`**: only now is the code in the file run.

The prefix `till_plugins.` prevents a plugin called `json.py` from getting in the way of the real `json`. And `sorted` makes sure that the order is the same on every computer.

:::tip[First visit?]
With a registry and a directory, you can go a long way. What comes now is what makes the difference between a trick and a system that lives for years: contracts, packages, and dealing with bad plugins.
:::

## Why this matters

You use such systems every day: pytest plugins, Ansible modules, Terraform providers, `kubectl` with its extensions, Jenkins, Grafana, VS Code. When one of them does not start, you need to know how it **finds** its plugins. And if you write a tool for several teams, this structure is the difference between "please open a ticket" and "just put it in".

## Objectives

After this page you can:

- build a registry, and load plugins from a directory
- write a contract as a `Protocol`, and check it when loading
- offer a plugin as a package with an entry point
- keep one broken plugin from tearing everything down
- decide between a function, a class and a separate process
- change an interface without breaking plugins you do not know

## Prerequisites

- [Decorators](/programming/python/15-decorators/), [Modules and imports](/programming/python/11-modules-and-packages/), [Protocols](/programming/python/40-larger-programs/)
- [Packaging](/programming/python/37-packaging/): `pyproject.toml`, wheels
- [Running other programs](/programming/python/23-other-programs/)

## Mental model

```mermaid
flowchart LR
  P["Program"] -->|"offers"| H["Hooks<br/>the contract"]
  A["Plugin A"] -->|"fulfils"| H
  B["Plugin B"] -->|"fulfils"| H
  M["Manager"] -->|"finds, checks, calls, protects"| A
  M --> B
  P --> M
```

The program and the plugin do not know each other. Both only know the contract. The **manager** is the only place that knows that plugins can be bad.

## In depth

### The contract

"Write a function `line`" is not enough. What does it get? May it return `None`? Is it called for each order or once a day? A contract that is written down as a [`Protocol`](/programming/python/40-larger-programs/) can be checked, by mypy in the author's editor:

```python title="contract.py"
import inspect
from typing import Protocol


class ReceiptPlugin(Protocol):
    """Adds lines to a receipt.

    `lines` is called once per receipt, and must answer within 100 ms.
    It gets a copy of the order. It returns a list, which may be empty.
    """

    api = 1
    name: str

    def lines(self, order: dict) -> list[str]: ...


def problems(plugin):
    """Say everything that is wrong at once, before the plugin is used."""
    found = []
    if not isinstance(getattr(plugin, "name", None), str):
        found.append("needs a `name`")
    if getattr(plugin, "api", None) != 1:
        found.append(f"is for interface {getattr(plugin, 'api', None)}, this program has 1")
    lines = getattr(plugin, "lines", None)
    if not callable(lines):
        found.append("needs a method `lines`")
    else:
        try:
            inspect.signature(lines).bind({})
        except TypeError as error:
            found.append(f"`lines` must accept an order: {error}")
    return found


class Ferry:
    name = "ferry"
    api = 1

    def lines(self, order):
        return ["next ferry: 14:10"]


class Broken:
    api = 2

    def lines(self):
        return "14:10"


print(problems(Ferry()))
print(*problems(Broken()), sep="\n")
```

```text
[]
needs a `name`
is for interface 2, this program has 1
`lines` must accept an order: too many positional arguments
```

- **`inspect.signature(f)`** describes which parameters a function has. `.bind({})` tries out whether a call with one argument would fit, **without calling it.**
- **Collect all problems,** instead of failing at the first one. The author is a stranger who cannot ask you.
- **`api = 1`** is the most important line. Without a number, you can never change anything, as you know from the [last page](/programming/python/45-changes/).

**When to check?** When loading, not when calling. A till that reports at eight in the morning "plugin ferry does not fit" is a nuisance. One that crashes at the first receipt at 12:30 is a queue out to the street.

### Three shapes

| Shape | Good for | Example |
| --- | --- | --- |
| A **function** with a decorator | One place, no state | Flask routes, `pytest.fixture` |
| A **class or object** with several methods | Several places, own settings | Ansible plugins for the output and the inventory, database drivers |
| Many small **hooks**, of which one fulfils any number | Large programs with dozens of places | pytest, with the library `pluggy` |

The third one deserves a look. Each hook has a name, and a plugin only implements those that interest it:

```python title="hooks.py"
import inspect


class Hooks:
    def __init__(self):
        self.plugins = []

    def call(self, name, **values):
        """Call the hook in every plugin that has it, with the arguments that it wants."""
        results = []
        for plugin in self.plugins:
            function = getattr(plugin, name, None)
            if function is not None:
                wanted = inspect.signature(function).parameters
                results.append(function(**{key: values[key] for key in wanted}))
        return results


class Statistics:
    def __init__(self):
        self.count = 0

    def order_paid(self, order):
        self.count += 1


class Mail:
    def order_paid(self, order, guest):
        print(f"mail to {guest}: {order['product']}")

    def shop_closes(self):
        print("mail to Mira: good night")


hooks = Hooks()
statistics = Statistics()
hooks.plugins += [statistics, Mail()]
hooks.call("order_paid", order={"product": "tea"}, guest="ana", branch="harbour")
hooks.call("shop_closes")
print("counted:", statistics.count)
```

```text
mail to ana: tea
mail to Mira: good night
counted: 1
```

Look at `wanted`: the program offers `order`, `guest` and `branch`, and each plugin **takes what it needs**. So you can add a fourth value next year, without breaking a single old plugin. This small trick is the reason why pytest plugins from ten years ago still run.

### Installed as a package: entry points

Copying files into a directory works in your own house. For everybody else, there is something better: a plugin is a normal package, installed with `pip`, and it **announces itself**. For this, there is a section in its `pyproject.toml`:

```bash
mkdir -p ferry-plugin/src
cat > ferry-plugin/pyproject.toml <<'END'
[project]
name = "blue-cup-ferry"
version = "1.2.0"

[project.entry-points."blue_cup.receipt"]
ferry = "blue_cup_ferry:Ferry"

[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"
END
mkdir -p ferry-plugin/src/blue_cup_ferry
cat > ferry-plugin/src/blue_cup_ferry/__init__.py <<'END'
class Ferry:
    name = "ferry"
    api = 1

    def lines(self, order):
        return ["next ferry: 14:10"]
END
uv venv --quiet --python 3.14 shop
uv pip install --quiet --python shop/bin/python ./ferry-plugin
cat shop/lib/python3.14/site-packages/blue_cup_ferry-1.2.0.dist-info/entry_points.txt
```

```text
[blue_cup.receipt]
ferry = blue_cup_ferry:Ferry
```

- **`"blue_cup.receipt"`** is the *group*. You think it up, and it must be unique in the world. So the name of your program belongs in it.
- **`ferry = "blue_cup_ferry:Ferry"`**: a name, then module, colon, object.
- During installation, only this small text file is written. **Nothing is imported for it.**

The program asks for its group:

```python title="find.py"
from importlib.metadata import entry_points

for entry in entry_points(group="blue_cup.receipt"):
    print(entry.name, "->", entry.value, "from", entry.dist.name, entry.dist.version)
    plugin = entry.load()()
    print(plugin.lines({}))
```

```bash
shop/bin/python find.py
```

```text
ferry -> blue_cup_ferry:Ferry from blue-cup-ferry 1.2.0
['next ferry: 14:10']
```

`entry.load()` does the `import`, and gives you the object behind the colon, here the class. The second pair of brackets creates an object from it. Up to `load()`, not a single line of the plugin has been run. So you can list what is installed even if one of them is broken.

You have used exactly this for a long time: the [command of your package](/programming/python/37-packaging/) (`[project.scripts]`) is an entry point too, in the group `console_scripts`.

### When a plugin misbehaves

A plugin is code that you do not control, called at a place that you must keep alive. Four kinds of trouble, four answers:

```python title="guarded.py"
import copy
import logging
import time

logging.basicConfig(format="%(levelname)s %(message)s", level=logging.INFO)
log = logging.getLogger("plugins")


class Guard:
    """Calls a plugin so that it can do as little damage as possible."""

    def __init__(self, name, function, max_errors=3, slow=0.1):
        self.name, self.function = name, function
        self.max_errors, self.slow, self.errors = max_errors, slow, 0

    def __call__(self, order):
        if self.errors >= self.max_errors:
            return []
        start = time.perf_counter()
        try:
            result = self.function(copy.deepcopy(order))
            if not isinstance(result, list):
                raise TypeError(f"returned {type(result).__name__}, not a list")
        except Exception as error:
            self.errors += 1
            log.error("plugin %s: %r (%d of %d)", self.name, error, self.errors, self.max_errors)
            if self.errors == self.max_errors:
                log.error("plugin %s is switched off", self.name)
            return []
        self.errors = 0
        if (seconds := time.perf_counter() - start) > self.slow:
            log.warning("plugin %s was slow: %.1f s", self.name, seconds)
        return result


def greedy(order):
    order["cents"] = 0
    return ["everything for free!"]


def lazy(order):
    time.sleep(0.3)
    return ["zzz"]


order = {"product": "tea", "cents": 300}
broken = Guard("broken", lambda order: order["colour"])
for _ in range(4):
    broken(order)
print(Guard("greedy", greedy)(order), order)
print(Guard("lazy", lazy)(order))
```

```text
ERROR plugin broken: KeyError('colour') (1 of 3)
ERROR plugin broken: KeyError('colour') (2 of 3)
ERROR plugin broken: KeyError('colour') (3 of 3)
ERROR plugin broken is switched off
['everything for free!'] {'product': 'tea', 'cents': 300}
WARNING plugin lazy was slow: 0.3 s
['zzz']
```

1. **It raises an error:** caught, with its **name** in the log. Without the name, everybody will say that *your* program is broken.
2. **It keeps on raising:** switched off after the third time, as with a [circuit breaker](/programming/python/41-failure/).
3. **It changes the data:** it gets a deep copy.
4. **It is slow:** this can be measured, but **not prevented.** You cannot stop a function in Python from outside. The same goes for a crash in C code, for memory, for `os._exit()`.

For number 4, there is only one answer:

### A plugin as a process of its own

Terraform, `git`, `kubectl`, and Docker do it like this: each plugin is a **program**. They talk over standard input and output. This gives you real walls, and the plugin may be written in any language:

```python title="external.py"
import json
import subprocess


class External:
    """A plugin that is a program: JSON in, JSON out."""

    def __init__(self, command, timeout=1.0):
        self.command, self.timeout = command, timeout

    def __call__(self, request):
        try:
            done = subprocess.run(self.command, input=json.dumps(request), capture_output=True, text=True, timeout=self.timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"no answer within {self.timeout} s") from None
        if done.returncode != 0:
            raise RuntimeError(f"exit code {done.returncode}: {done.stderr.strip()[-200:]}")
        return json.loads(done.stdout)


if __name__ == "__main__":
    shell = "read order; echo '[\"greetings from Bash\"]'"
    print(External(["bash", "-c", shell])({"product": "tea"}))
    for command in (["bash", "-c", "sleep 5"], ["bash", "-c", "echo no milk >&2; exit 3"]):
        try:
            External(command)({})
        except RuntimeError as error:
            print("caught:", error)
```

```text
['greetings from Bash']
caught: no answer within 1.0 s
caught: exit code 3: no milk
```

| | In the same process | Its own process |
| --- | --- | --- |
| A call costs | Less than a microsecond | Some milliseconds, for Python about 20 |
| Crash, endless loop, memory | Takes your program with it | Can be ended |
| Dependencies | One version for everybody | Each has its own |
| Language | Python | Any |
| Rights | Yours | Can be limited: another user, a container |

If the start is too expensive, the process keeps running, and answers one line per question. That is how language servers in your editor work, and Terraform providers, too. (They use gRPC, in which the messages have a fixed form, in place of JSON.)

### Whom do you trust?

There is no way in Python to run foreign code safely in the same process. All attempts ("we'll just forbid `import os`") have been circumvented. So the question is not technical, but: **who may put something in?**

- **The plugin directory must only be writable by those who may change the program itself.** Otherwise, whoever can write a file there becomes your program, with all its [rights](/programming/python/39-security/).
- **Loading everything that is installed is convenient.** But then each package that comes along as a dependency can hang itself in. For important programs: a list in the configuration of which ones are **allowed**.
- **Really foreign code** (uploaded by customers) belongs in a container or a virtual machine, without a network, with a limit for time and memory.

### Settings and order

Two questions that come up as soon as there are more than three plugins:

**Who gets which settings?** Each plugin has its own section, under its name. The program does not look inside, and the plugin checks it itself:

```toml title="till.toml"
[plugins.ferry]
enabled = true
harbour = "north"

[plugins.joke]
enabled = false
```

**Who comes first?** For receipts, it does not matter. For a chain in which each one changes the value of the last one, it does. The simplest thing that works: a number (`order = 50`), then sorted by `(order, name)`. The name as a second key makes sure that the result is the same everywhere, even for equal numbers. Systems with "before X, after Y" exist, but they are hard to explain, and hard to debug.

### The interface lives longer than you do

With the first foreign plugin, your interface is a promise. The rules of [the last page](/programming/python/45-changes/) apply, and three more:

1. **Offer little.** Everything that you hand over will be used. If the plugin gets the whole `app` object, everything in it has become the interface.
2. **Give things, do not let them be fetched.** `lines(order)`, not `lines()` with `import till; till.current_order`.
3. **Use it yourself.** Write your own features as plugins as well. Then you notice quickly what is missing. Half of pytest consists of plugins that come with it.
4. **Test with the plugins of the others.** Before a new version of your program goes out, let the pipeline install the ten most used plugins in their published versions, and run a small contract test with each: load, call once, check the answer. If one turns red, *you* have broken something, and you know it before their users do. In addition, publish a test version (*release candidate*) some weeks earlier.

```fact
In pytest, nearly everything is a plugin.
Even finding the tests, the output with the dots, and the good error messages at `assert` are plugins that hang in the same hooks that are open to you. `pytest --trace-config` lists them, dozens of them. The library behind it, `pluggy`, has only a few hundred lines, and is also used by tox and Datasette.
```

## Worked example

**Problem:** your tool checks servers. Each team has its own checks. At the moment, there is a function with 900 lines in your repository, and 14 open merge requests from other teams.

**1. What is the smallest common thing?** Look at all 14: each one gets a host name and settings, and says "good" or "bad, because ...". So:

```python title="Contract" norun
def check(host: str, settings: dict) -> list[str]:
    """Return one sentence per problem. An empty list means: all good."""
```

**2. In-process or separate?** The teams are colleagues, the checks take seconds anyway (network). Some would like to write them in Go. So: a separate process, JSON in, JSON out. The 20 milliseconds do not matter here, and one check that hangs does not stop the others.

**3. How are they found?** Like with `git` and `kubectl`: each program in the `PATH` whose name begins with `servercheck-`. Installing means: putting a file in place. `shutil.which` finds one, for all of them you go through the directories.

**4. What must every team be able to do without you?** Test. So your tool gets a command `servercheck try ./servercheck-disk --host web1`, which calls exactly this one, and explains in detail what is wrong with the answer. This command saves more questions than any documentation.

**5. The first ones are your own.** The 900 lines are taken apart into 8 plugins that come with the tool. In doing so, you notice that two of them need a password. So the contract gets a field for it, **before** strangers rely on it.

## Demo lab

Files are in
[`labs/programming/python/46-plugins`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/46-plugins).

Write `plugins.py` with a class `Manager(api=1, max_errors=3)`:

1. `register(plugin)`: a plugin has `name`, `api`, optionally `order` (default 50), and methods whose names begin with `on_` as hooks. If something is wrong (no name, another `api`, a name that already exists, no hook at all), it raises `BadPlugin` with **all** problems in the text.
2. `load_directory(path)`: loads each `*.py` in it, except those that begin with `_`, and registers the object `plugin` of the module. A bad file must not disturb the others. Returns a dictionary `{file name: error}` of the bad ones.
3. `load_entry_points(group, allowed)`: only loads those whose name is in `allowed`. For the others, not even an `import` may happen. Returns a dictionary of errors as well.
4. `call(hook, **values)`: calls it in all plugins, sorted by `(order, name)`, each with only the arguments that it wants, and a deep copy of them. A hook that is written with `**values` wants everything. You recognise it by one of its parameters having the `kind` `VAR_KEYWORD`: `parameter.kind is parameter.VAR_KEYWORD`. Returns `{plugin name: result}`. Whoever raises an error is missing in the result, and is switched off after `max_errors` errors **in a row**. `disabled` is the set of names of those.
5. `apply(hook, value, **values)`: a chain. Each one gets the value of the one before as its first argument, and returns a new one. If one fails, its step is skipped.
6. `External(command, name, hooks, timeout=1)`: a program as a plugin. It can be given to `register`. The program gets `{"hook": ..., "values": {...}}` as JSON, and answers in JSON. If the hook is called by `apply`, there is one more field, `"value"`, with the value of the one before.
7. `python3 check.py ~/python/plugins.py`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```python title="plugins.py" norun
"""Find, check and call plugins, and survive them."""

import copy
import functools
import importlib.metadata
import importlib.util
import inspect
import json
import logging
import pathlib
import subprocess
import sys

log = logging.getLogger("plugins")


class BadPlugin(Exception):
    """The plugin does not fulfil the contract."""


def hooks_of(plugin):
    return {name for name in dir(plugin) if name.startswith("on_") and callable(getattr(plugin, name))}


def fitting(function, values, given=0):
    """Return only those values that the function wants. The first `given` parameters are already filled."""
    parameters = list(inspect.signature(function).parameters.values())[given:]
    if any(parameter.kind is parameter.VAR_KEYWORD for parameter in parameters):
        return values
    return {parameter.name: values[parameter.name] for parameter in parameters if parameter.name in values}


class Manager:
    def __init__(self, api=1, max_errors=3):
        self.api, self.max_errors = api, max_errors
        self.plugins = {}
        self.errors = {}

    @property
    def disabled(self):
        return {name for name, count in self.errors.items() if count >= self.max_errors}

    def register(self, plugin):
        problems = []
        name = getattr(plugin, "name", None)
        if not isinstance(name, str) or not name:
            problems.append("it needs a name")
        elif name in self.plugins:
            problems.append(f"there is already a plugin called {name}")
        if (api := getattr(plugin, "api", None)) != self.api:
            problems.append(f"it is for interface {api}, this program has {self.api}")
        if not hooks_of(plugin):
            problems.append("it has no method that begins with on_")
        if problems:
            raise BadPlugin("; ".join(problems))
        self.plugins[name] = plugin
        self.errors[name] = 0

    def load_directory(self, path):
        bad = {}
        for file in sorted(pathlib.Path(path).glob("*.py")):
            if file.name.startswith("_"):
                continue
            name = f"_loaded_plugins.{file.stem}"
            try:
                spec = importlib.util.spec_from_file_location(name, file)
                module = importlib.util.module_from_spec(spec)
                sys.modules[name] = module
                spec.loader.exec_module(module)
                if not hasattr(module, "plugin"):
                    raise BadPlugin("the file has no object called plugin")
                self.register(module.plugin)
            except Exception as error:
                sys.modules.pop(name, None)
                bad[file.name] = error
        return bad

    def load_entry_points(self, group, allowed):
        bad = {}
        for entry in importlib.metadata.entry_points(group=group):
            if entry.name not in allowed:
                continue
            try:
                self.register(entry.load()())
            except Exception as error:
                bad[entry.name] = error
        return bad

    def _having(self, hook):
        """The plugins that have this hook and are not switched off, in their fixed order."""
        disabled = self.disabled
        chosen = [one for name, one in self.plugins.items() if name not in disabled and hook in hooks_of(one)]
        return sorted(chosen, key=lambda one: (getattr(one, "order", 50), one.name))

    def _run(self, plugin, hook, first, values):
        """Return (True, result), or (False, None) if the plugin failed."""
        try:
            function = getattr(plugin, hook)
            result = function(*copy.deepcopy(first), **copy.deepcopy(fitting(function, values, len(first))))
        except Exception as error:
            self.errors[plugin.name] += 1
            log.error("plugin %s, %s: %r", plugin.name, hook, error)
            return False, None
        self.errors[plugin.name] = 0
        return True, result

    def call(self, hook, **values):
        results = {}
        for plugin in self._having(hook):
            good, result = self._run(plugin, hook, (), values)
            if good:
                results[plugin.name] = result
        return results

    def apply(self, hook, value, **values):
        for plugin in self._having(hook):
            good, result = self._run(plugin, hook, (value,), values)
            if good:
                value = result
        return value


class External:
    """A program as a plugin: JSON in, JSON out."""

    def __init__(self, command, name, hooks, timeout=1, api=1):
        self.command, self.name, self.timeout, self.api = command, name, timeout, api
        for hook in hooks:
            setattr(self, hook, functools.partial(self._ask, hook))

    def _ask(self, hook, /, *first, **values):
        request = {"hook": hook, "values": values}
        if first:
            request["value"] = first[0]
        done = subprocess.run(
            self.command, input=json.dumps(request), capture_output=True, text=True, timeout=self.timeout, check=True
        )
        return json.loads(done.stdout)
```

`except Exception` is right here, and nearly nowhere else: this is the border to foreign code. `KeyboardInterrupt` and `SystemExit` are not caught by it. A plugin that calls `sys.exit()` therefore still ends the program. Whoever wants to prevent this uses `External`.

</details>

## Exercises

**Recall**

1. What are the four parts of a plugin system?
2. What happens when a package with an entry point is installed, and what only when it is loaded?
3. Why can a plugin in the same process not be stopped safely?

**Apply**

4. Write a registry `formats` with a decorator `@format("csv")`, so that `export(rows, "csv")` calls the right function. An unknown format should list all the known ones.
5. Let subclasses register themselves with `__init_subclass__`.
6. Find all programs in the `PATH` that begin with `git-`.

**Troubleshoot**

7. Your plugin is installed, but `entry_points(group=...)` does not find it. Name three causes.
8. On the developer's laptop, plugin A comes before B, on the server the other way round. The directory is read with `os.listdir`. Explain it.
9. Since the update of one plugin, a completely different one says `ImportError: cannot import name ... from 'requests'`. How does this come about, and which design avoids it?

**Design**

10. Customers should be able to upload small scripts that change their invoices. What do you build?
11. You have to add a parameter to the hook `on_order(order)`. 40 plugins that you do not know exist. How?
12. Would you make a plugin system for a tool that three colleagues use? What would have to happen so that your answer changes?

<details>
<summary>Solutions</summary>

1. Places, a contract, discovery, protection.
2. When installing: only a line in `entry_points.txt`. When loading: the `import`, so its code runs.
3. Python has no way to end a function from outside. A thread cannot be killed either. Only a process can.
4. ```python title="formats.py"
   import json

   formats = {}


   def format(name):
       def register(function):
           formats[name] = function
           return function

       return register


   @format("csv")
   def to_csv(rows):
       return "\n".join(",".join(map(str, row)) for row in rows)


   @format("json")
   def to_json(rows):
       return json.dumps(rows)


   def export(rows, name):
       try:
           function = formats[name]
       except KeyError:
           raise ValueError(f"unknown format {name}, there are: {', '.join(sorted(formats))}") from None
       return function(rows)


   print(export([[1, "tea"]], "csv"))
   try:
       export([], "xml")
   except ValueError as error:
       print(error)
   ```

   ```text
   1,tea
   unknown format xml, there are: csv, json
   ```
5. ```python title="subclasses.py"
   class Check:
       known = {}

       def __init_subclass__(cls, **options):
           super().__init_subclass__(**options)
           Check.known[cls.__name__.lower()] = cls


   class Disk(Check):
       pass


   print(Check.known)
   ```

   ```text
   {'disk': <class '__main__.Disk'>}
   ```

   Python calls `__init_subclass__` each time a subclass is created. The file must be imported for this, though.
6. ```python norun
   import os
   import pathlib

   found = {}
   for directory in os.get_exec_path():
       for path in pathlib.Path(directory).glob("git-*"):
           if os.access(path, os.X_OK):
               found.setdefault(path.name, path)
   ```

   `setdefault`, since the first directory in the `PATH` wins.
7. Installed in another virtual environment; the group is written differently; it was installed before the section was added to `pyproject.toml`, and not again since then.
8. `os.listdir` returns the files in the order of the file system, which is not defined. `sorted` helps.
9. Both share one environment. The update has brought another version of `requests` with it. Separate processes with their own environments, or as few dependencies as possible in plugins.
10. No Python in your process. Either a small set of rules that they can put together (safe, usually enough), or a container without a network, with limits, per run. A third way is WebAssembly, a small format for programs that run in a closed box, and can only do what you hand in to them.
11. The manager only hands over what the function wants (`inspect.signature`). Then nobody breaks. If you did not build it like this from the beginning: a new hook `on_order_2`, and the old one is still called.
12. No: a function in a common repository is enough. The answer changes when people want to extend it who may not or should not change your repository, or when the release rhythm of the two is different.

</details>

## Break-fix scenario

Time limit: 20 minutes. In the lab directory is `broken.py`. It creates two plugins in two directories, `ferry/plugin.py` and `joke/plugin.py`, and prints a receipt with both.

```bash norun
python3 broken.py
```

**What Lena reports:** "The ferry line is there twice, the joke never. And the guest had to pay nothing."

The right output:

```text title="Example run"
tea 3.00
next ferry: 14:10
tea leaves, but coffee stays
to pay: 3.00
```

There are two mistakes, both in the lower half, below `# the program`.

<details>
<summary>Solution</summary>

1. `importlib.import_module("plugin")` looks in `sys.modules` first. After the first directory, there is already a module called `plugin` there, and the second one gets the same. Load it with `spec_from_file_location`, under a name of its own for each directory:

```python norun
def load(directory):
    name = f"plugins_{directory.name}"
    spec = importlib.util.spec_from_file_location(name, directory / "plugin.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
```

2. All plugins get the same dictionary, and one of them changes it. Give each one a copy: `module.line(copy.deepcopy(order))`. With `import copy` and `import importlib.util` at the top.

By the way, the plugin that changes the price is also wrong. But you cannot repair it, since it belongs to somebody else.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a decorator such as `@extra` do in a registry?
- It runs the function at once
+ It puts the function in a list and gives it back
- It checks the types
! The function itself remains unchanged.

? Which function reads the parameters of another function? `inspect.____`
= signature
~ signature()
! With `.bind(...)` you can try out whether a call would fit.

? When does the code of a plugin with an entry point run for the first time?
- When it is installed
- When `entry_points()` is called
+ When `load()` is called
! Up to then, it is only a line in a text file.

? When should a plugin be checked?
+ When loading, with all problems at once
- When it is called for the first time
- Never, the author has tested it
! An error at the start is a nuisance, one during operation is a breakdown.

? A plugin contains an endless loop. What helps?
- `try` and `except Exception`
- A deep copy of the data
+ Running it as its own process with a timeout
! There is no exception to catch in an endless loop.

? Why does the manager only hand over the arguments that a hook wants?
- It is quicker
+ So new arguments can be added without breaking old plugins
- So that the plugin cannot steal data
! This is the trick of pluggy and pytest.

? What may a plugin in your process do?
- What the contract allows
+ Everything that your process may do
- Only call hooks
! Therefore it matters who may write to the plugin directory.

? Two plugins in different directories are both called `plugin.py`. What happens with `import plugin`, twice?
- Both are loaded
- An error
+ Both times you get the first one
! `sys.modules` remembers modules by name.

? In which order should plugins from a directory be called?
- In the order of `os.listdir`
+ In a fixed one, such as sorted by number and name
- At random, so that nobody relies on it
! Otherwise it differs from computer to computer.

? How do Terraform and git run their plugins?
+ As their own programs
- As functions in the same process
- As threads
! With real walls, and in any language.
```

## Common mistakes

- **Building the plugin system before the second use.** Two examples are needed to see what they have in common. With one, you guess.
- **Handing over the whole program object.** From then on, each of your attributes is public.
- **`except: pass` around the call.** The plugin does nothing, and nobody ever finds out why.
- **Loading at `import`.** Then `--help` takes three seconds, because 20 plugins are loaded first. Load only what is needed.

## In production

- **At the start, one log line per plugin:** name, version, where from. The first question in every fault.
- **One metric per plugin:** calls, errors, duration. Then the discussion about who is slow is a short one.
- **A switch to turn off all of them** (`--no-plugins`). If the problem is still there, it is yours.
- **Fix the versions** of the plugins as well, in the same lock file as everything else.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/) | Everything is compiled into one file. So plugins are nearly always their own processes, often with HashiCorp's `go-plugin` over gRPC. Within one program: registering in `init()` |
| [Rust](/programming/rust/18-trait-objects/) | A trait is the contract, `Box<dyn Plugin>` the object. From outside: a process, or WebAssembly with real walls |
| [Java](/programming/deploying/05-java-applications/) | `ServiceLoader` with a text file in `META-INF/services`, very similar to entry points. Jenkins and Kafka Connect give each plugin its own class loader, so versions can differ |
| Node.js | A package whose name begins with an agreed word, such as `eslint-plugin-` |

## Oral questions

1. *How does a program find its plugins? Compare three ways.* Strong answer: registry, directory, entry points, names in the PATH, when code runs. ([From a list to other files](#from-a-list-to-other-files), [entry points](#installed-as-a-package-entry-points))
2. *How do you keep a bad plugin from tearing everything down?* Strong answer: checking when loading, catching with a name, switching off, copies, its limits. ([When a plugin misbehaves](#when-a-plugin-misbehaves))
3. *In-process or separate process?* Strong answer: cost, crash, dependencies, language, rights. ([A plugin as a process of its own](#a-plugin-as-a-process-of-its-own))
4. *Can one run foreign Python code safely?* Strong answer: not in the process, container or VM, who may write. ([Whom do you trust?](#whom-do-you-trust))
5. *How do you change a plugin interface after two years?* Strong answer: version, only wanted arguments, new hook next to the old one, small surface. ([The interface lives longer than you do](#the-interface-lives-longer-than-you-do))

## Cheat sheet

| Task | Code |
| --- | --- |
| Registry | `def register(f): items.append(f); return f` |
| Load a file | `spec_from_file_location`, `module_from_spec`, `exec_module` |
| Offer an entry point | `[project.entry-points."group"]`, `name = "module:object"` |
| Find entry points | `importlib.metadata.entry_points(group="...")` |
| Load | `entry.load()` |
| Check parameters | `inspect.signature(f).bind(...)` |
| Subclasses register themselves | `__init_subclass__` |
| Its own process | `subprocess.run(command, input=json, timeout=1)` |
| Programs in the PATH | `os.get_exec_path()`, `shutil.which` |
| Many hooks | the library `pluggy` |

## Primary sources

- [Python Packaging: Creating and discovering plugins](https://packaging.python.org/en/latest/guides/creating-and-discovering-plugins/)
- [importlib.metadata: entry points](https://docs.python.org/3/library/importlib.metadata.html#entry-points)
- [importlib: importing a source file directly](https://docs.python.org/3/library/importlib.html#importing-a-source-file-directly)
- [pluggy](https://pluggy.readthedocs.io/)
- [kubectl: extending with plugins](https://kubernetes.io/docs/tasks/extend-kubectl/kubectl-plugins/)

```next
You can build a socket into which plugs fit that nobody has invented yet. And you know what to do when one of them sparks.
By now, an order runs through a web service, a queue, three workers, a log, two databases and four plugins. A guest says: "It took eleven seconds." Which of the twelve was it?
/programming/python/47-observing/ | Observing the whole
```
