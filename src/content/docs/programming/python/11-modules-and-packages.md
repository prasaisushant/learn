---
title: Modules and packages
description: Split a program into files, how import finds and loads them, packages, relative imports, circular imports, and a good project layout.
sidebar:
  label: Modules and packages
  order: 11
---

*Tested with Python 3.14.6 on Linux. Time: about 80 minutes with the lab.*

```story
Eleven scripts, and in each one a copy of the same helper functions. In seven of them, the mistake with the `-` in the branch name is repaired. In four, it is not.
"Which four?" asks Lena.
You have the same problem as with the five copies in one file. Only larger. And the solution is the same, too: write it **once**, and let the others use it.
```

```guess
? Two of your files both say `import tools`, and `tools.py` prints "hello" when it runs. How often do you see "hello"?
- Twice
+ Once
- Never
! Python runs a module only at the **first** import and remembers it. Everybody after that gets the same, finished module.
```

## The basics first

### Every file is a module

You have imported parts of Python: `import sys`, `from pathlib import Path`. The surprise is: your own files work in the same way. A file `helpers.py` is a **module** with the name `helpers`:

```python title="helpers.py"
"""Small tools for the reports of the Blue Cup."""

CURRENCY = "EUR"


def clean(name):
    return name.strip().lower().replace("-", "")
```

```python title="report.py"
import helpers

print(helpers.clean("AIR-PORT"), helpers.CURRENCY)
```

```text
airport EUR
```

Both files are in the same directory. `import helpers` runs the file `helpers.py` and ties the name `helpers` to the result. Everything that was defined in it hangs behind the dot. Notice that you write no `.py`.

### Three forms

```python title="forms.py"
import helpers
import helpers as h
from helpers import clean

print(helpers.clean("Market "), h.clean("Market "), clean("Market "))
```

```text
market market market
```

```cards
box | `import helpers` | You see at each use where it comes from. The best choice for most cases
letter | `import helpers as h` | The same, with a short name. Only for usual ones, such as `import numpy as np`
tool | `from helpers import clean` | Takes out one tool. Good if you need it often
no | `from helpers import *` | Takes out everything. Nobody knows any more where a name comes from. **Avoid it**
```

### A package is a directory of modules

When there are many modules, you put them into a directory. Then it is a **package**:

```bash
mkdir -p bluecup
printf '"""Tools of the Blue Cup."""\n' > bluecup/__init__.py
cp helpers.py bluecup/names.py
```

```python title="use.py"
from bluecup.names import clean
import bluecup.names

print(clean(" STATION"), bluecup.names.__name__)
```

```text
station bluecup.names
```

`import bluecup.names` loads the module inside, but your file only gets the **first** name, `bluecup`. A name `names` does not exist, so you always write the full path. With `import bluecup.names as names`, you get the module directly under a short name.

```tree
title The dot goes into the directory
folder your project
  file use.py | from bluecup.names import clean
  folder bluecup | the package
    file __init__.py | runs when the package is imported first
    file names.py | the module bluecup.names
```

The dot in `bluecup.names` stands for the step into the directory. `__init__.py` marks the directory as a package. It may be empty.

:::tip[First visit?]
Learn to split a program into two files, and learn what `import` does. The search path and the section about circular imports are your first-aid kit. Open it when an import fails.
:::

## Why this matters

A team moved a working script from a laptop to a server. `ModuleNotFoundError: No module named 'utils'`. Somebody added `sys.path.append("/home/dev/scripts")`, and it worked. Two years later, the directory of this person was deleted, and seven production jobs stopped on the same night. Nobody remembered the connection.

Imports are the connections between the parts of a program. If you know how Python finds things, such problems are solved in a minute. If you do not, people begin to build on luck.

## Objectives

After this page you can:

- split a program into modules and packages
- explain what happens at an import, and why it happens only once
- find out from where a module was loaded, and repair a failing import
- write code that is both a module and a program
- recognise and solve a circular import
- set up a sensible project layout

## Prerequisites

- [Functions](/programming/python/08-functions/#build-a-program-from-parts): `if __name__ == "__main__":`
- [Files and paths](/programming/python/09-files-and-paths/): the current directory

## Mental model

```mermaid
flowchart TB
  A["import helpers"] --> B{"already loaded? (sys.modules)"}
  B -->|yes| D["tie the name"]
  B -->|no| C["search the directories in sys.path"]
  C -->|found| F["write it into sys.modules"]
  F --> E["run the file from top to bottom, once"] --> D
  C -->|not found| G["ModuleNotFoundError"]
```

Keep one sentence in mind: **`import` runs the file.** It does not "declare" something, and it does not copy text. It runs the whole file from top to bottom, once, and keeps the result.

## In depth

### Import runs the file

```python title="loud.py"
print("loud.py is running")
value = 42
```

```python title="twice.py"
import loud
import loud
from loud import value

print("value:", value)
```

```text
loud.py is running
value: 42
```

Three imports, one run. Python keeps all loaded modules in a dictionary, `sys.modules`. A module is written into it **before** its file runs, so that a second import in the meantime does not begin again. If the file ends with an exception, the module is taken out, and the next import runs the file once more from the top.

From this follow two pieces of advice:

1. A module should do nothing when it is imported, except define things. No connection to a database, no reading of files, no `print`. Everybody who imports it would have to pay for it, tests included. Work belongs into functions, and the start belongs under `if __name__ == "__main__":`.
2. The values in a module exist **once** for the whole program. If one part changes `helpers.CURRENCY`, all others see it. For a constant, this is good. For data that changes, it is a global variable in disguise.

:::caution[The started file has two names]
The file that you start is in `sys.modules` only under the name `__main__`. If `app.py` is started, and another module writes `from app import JobFailed`, Python does not find `app` and runs the file **a second time**. Now there are two classes with the name `JobFailed`, and `except JobFailed` does not catch the other one. So whatever several files need belongs into a file of its own, such as `errors.py`, and never into the one that you start.
:::

### A copy of the name, not of the module

```python title="counter_mod.py"
count = 0


def up():
    global count
    count += 1
```

```python title="stale.py"
import counter_mod
from counter_mod import count, up

up()
up()
print(count, counter_mod.count)
```

```text
0 2
```

`from counter_mod import count` ties a **new name** in your file to the value 0. Later, the module ties its own `count` to another value. Your name does not notice. You know this from the first pages: names are tags. So take functions with `from ... import`, but ask for changing values through the module.

### Where Python searches: `sys.path`

```python title="search.py"
import sys

for directory in sys.path:
    print(repr(directory))
```

```text title="Example run"
'/home/mira/python'
'/usr/lib/python314.zip'
'/usr/lib/python3.14'
'/usr/lib/python3.14/lib-dynload'
'/usr/local/lib/python3.14/dist-packages'
'/usr/lib/python3/dist-packages'
```

Python goes through this list from top to bottom, and the first hit wins:

| Entry | What it is |
| --- | --- |
| The first one | The directory of the **script** that you started. With `-c`, `-m` and in the interactive mode, it is the current directory |
| `python314.zip` | A place for a packed library. Usually it does not exist |
| `/usr/lib/python3.14` | The standard library |
| `lib-dynload` | The parts of it that are written in C |
| `dist-packages` | Installed packages. In a virtual environment and elsewhere, it is called `site-packages` |

Because your directory comes first, a file of yours named `random.py` hides the real one. You met this on the page [Running Python](/programming/python/02-running-python/). Now you see the reason. Every module can tell you where it comes from:

```bash
python3 -c 'import json; print(json.__file__.endswith("json/__init__.py"))'
python3 -c 'import helpers; print(helpers.__file__)'
```

```text
True
/home/mira/python/helpers.py
```

**`module.__file__` is the first thing to check** when an import behaves strangely. Is it the file that you think?

### An import fails: the checklist

```scene
title Four questions for ModuleNotFoundError
q question 0,0.6 "Import fails"
a gear 33,0.6 "1. Which Python?" "sys.executable"
b folder 66,0.6 "2. Which path?" "sys.path"
c file 100,0.6 "3. Is it there?" "name, __init__"
step Is it the Python that you think? Print `sys.executable`. A package that is installed for another one does not count. | q>a "" blue | hi a
step Does `sys.path` contain the directory **above** your package? | a>b "" blue | hi b
step Is the name right, with large and small letters? Is the file really there? `pip` names and import names can differ: you install `PyYAML` and import `yaml`. | b>c "" blue | hi c
step And how was the program started? A script in a package must be started with `-m`, from the project directory. | c>q "" green | hi q
```

The error `ImportError: cannot import name 'x' from 'y'` is a different one. The module was found, but it does not contain this name. Perhaps you have another version of it, or it is a circular import. `ModuleNotFoundError` is a child of `ImportError`. This matters in a pattern that you will often see, for a library that may be missing:

```python title="maybe.py"
import json

try:
    import superjson
except ModuleNotFoundError as error:
    if error.name != "superjson":
        raise
    superjson = json

print(superjson.dumps({"table": 7}))
```

```text
{"table": 7}
```

With `except ImportError` and without the `if`, a mistake **inside** the fast library would also count as "not installed". The program would quietly take the slow way, and nobody would know.

### Run a module inside a package

```bash
cat > bluecup/show.py <<'EOF'
"""Show a clean branch name."""
import sys

from bluecup.names import clean


def main():
    print(clean(sys.argv[1]))


if __name__ == "__main__":
    main()
EOF
python3 bluecup/show.py Harbour 2>&1 | tail -1
python3 -m bluecup.show Harbour
```

```text
ModuleNotFoundError: No module named 'bluecup'
harbour
```

The file is the same, but the first start fails. Why? The first entry of `sys.path` is the directory of the script, so `.../bluecup`. In there, no directory `bluecup` exists. With `-m`, Python takes the **current** directory, and from there, it finds the package.

Rule: **scripts lie outside of the package, and modules inside of it are started with `-m`**.

If a package has a file `__main__.py`, then `python3 -m bluecup` starts it. That is how `python3 -m venv` and `python3 -m http.server` work.

### Imports inside a package

Inside a package, a module can name its neighbours in two ways:

```python title="bluecup/totals.py" norun
from bluecup.names import clean   # absolute: the full path
from .names import clean          # relative: "from the same package"
```

One dot means "this package", two dots mean "the package above". Both are good. Absolute imports are easier to find with a search, and relative ones survive when the package gets another name. Choose one style for a project. Relative imports work only inside a package. In a script that you start directly, they end with `ImportError: attempted relative import with no known parent package`. The reason is a variable that Python sets for each file: `__package__`. With `python3 -m bluecup.show`, it is `"bluecup"`, and `bluecup/__init__.py` runs first. With `python3 bluecup/show.py`, it is `None`: the file does not know that it lives in a package.

### What `__init__.py` is for

It runs when the package is imported for the first time. Many packages use it to offer the important names directly:

```bash
cat > bluecup/__init__.py <<'EOF'
"""Tools of the Blue Cup."""
from bluecup.names import clean

__all__ = ["clean"]
EOF
python3 -c 'import bluecup; print(bluecup.clean(" Harbour"))'
```

```text
harbour
```

Now the user writes `bluecup.clean` and does not need to know in which file it is. You can move it later without breaking anything. `__all__` is the list of names that are meant for others. It works in every module, and it decides only one thing: what `from bluecup import *` brings along. Names that are not in the list can still be imported one by one. A name that begins with an underscore, such as `_parse`, says: "internal, do not use from outside". Python does not forbid it. It is an agreement between grown-ups.

A directory **without** `__init__.py` can also be imported. It is then a *namespace package*, a special case in which one package can be spread over several places. For your own packages, always create the file. Tools find them more reliably.

### Circular imports

```python title="orders.py"
import kitchen


def price():
    return 350


print("orders ready")
```

```python title="kitchen.py"
from orders import price


def cook():
    return price()
```

```bash
python3 -c 'import orders' 2>&1 | tail -1
```

```text
ImportError: cannot import name 'price' from 'orders' (consider renaming '/home/mira/python/orders.py' if it has the same name as a library you intended to import)
```

Be the finger, and follow it:

1. `import orders` starts to run `orders.py`. Line 1 is `import kitchen`.
2. So Python runs `kitchen.py`. Its line 1 wants `price` from `orders`.
3. `orders` is already known, but it is still in its **first line**. `price` does not exist yet. Error.

```scene
title Each one waits for the other
o file 0,0.6 "orders.py" "stopped in line 1"
k file 100,0.6 "kitchen.py" "stopped in line 1"
s box 50,1.8 "shared.py" "needs nobody"
step `orders` begins to run and wants `kitchen` first. | o>k "import kitchen" blue | hi o
step `kitchen` begins to run and wants `price` from `orders`, which has not got that far. | k>o "price?" red | hi k
step The cure: what both need goes into a third module, which imports neither of them. | o>s "" green ; k>s "" green | hi s
```

The message does not always say it clearly. Here, Python suspects a wrong file name. In a package, it says "from partially initialized module (most likely due to a circular import)". Whenever a name is missing that you can **see** in the file, think of a circle. There are three cures, from best to worst:

1. **Move what both need** into a third module. A circle nearly always means that the parts were not cut well.
2. Write `import orders`, and use `orders.price()` only **inside** a function. At the time of the call, both modules are complete.
3. Put the import into the function that needs it.

There is a special case. If you need the other module **only for a type hint**, put the import below `if TYPE_CHECKING:` (from `typing`). This name is always false when the program runs, and only the tool that checks types reads the block. You will use it on the page about [type hints](/programming/python/16-type-hints/). It does not help if the class is really needed while the program runs, for example for `isinstance`.

Good programs have a direction: `main` knows `report`, `report` knows `names`, and `names` knows nobody. Think of floors in a house. Each one stands on the floor below, and never the other way round.

### A layout for a project

```tree
title A small project that can grow
folder cup-reports
  file README.md | what it is and how to start it
  file pyproject.toml | name, version, dependencies
  folder src
    folder bluecup
      file __init__.py
      file __main__.py | the start: reads arguments, calls the others
      file names.py | pure functions
      file reports.py | reads files
      file errors.py | the exception types
  folder tests
    file test_names.py
```

Why the directory `src`? So that Python does not find your package by accident, only because you happen to stand in the project directory. You notice at once if it is not installed correctly, and not only at the customer. The file `pyproject.toml` and installing your own project are topics of stage 3 and 7. Until then, you can start it with `PYTHONPATH=src python3 -m bluecup`. The variable `PYTHONPATH` adds directories to `sys.path`.

How to cut a program into modules? By **subject**, not by kind. `reports.py` with everything about reports is good. `utils.py`, `helpers.py` and `misc.py` attract everything and mean nothing. (Yes, our first file on this page was called `helpers`. Nearly all projects begin like this. Give it a better name on the day when you can say what is in it.)

### The standard library: look there first

Python brings about 300 modules. Before you write something or install something, look there:

| Task | Module |
| --- | --- |
| Paths, files, temporary files | `pathlib`, `shutil`, `tempfile` |
| Date and time | `datetime`, `time`, `zoneinfo` |
| JSON, CSV, TOML | `json`, `csv`, `tomllib` |
| [Search patterns](/programming/python/56-regular-expressions/) in text | `re` |
| Other programs | `subprocess` |
| Command line | `argparse` |
| Logs | `logging` |
| Small database in a file | `sqlite3` |
| Checksums, secrets | `hashlib`, `secrets` |
| IP addresses | `ipaddress` |
| Counting, queues, tools for loops | `collections`, `itertools`, `functools` |

An example with IP addresses, because you need it in the lab:

```python title="addresses.py"
import ipaddress

network = ipaddress.ip_network("10.0.4.0/22")
print(network.num_addresses, ipaddress.ip_address("10.0.7.9") in network)
for text in ["10.0.0.5", "10.0.0.300"]:
    try:
        print(ipaddress.ip_address(text), "is fine")
    except ValueError as error:
        print("ValueError:", error)
```

```text
1024 True
10.0.0.5 is fine
ValueError: '10.0.0.300' does not appear to be an IPv4 or IPv6 address
```

- `10.0.4.0/22` is a block of addresses that belong together. `/22` says how large it is, here 1024 addresses. (The Networking course explains it in [Subnetting](/networking/04-subnetting/).) `num_addresses` counts them.
- `in` asks whether an address belongs to the block. Comparing texts could not do that.
- `ip_address` makes an address of a text. If there cannot be such an address, you get a `ValueError`. So this is the way to check input.

### Dates and times

Nearly every program needs `datetime`, and nearly every program gets it wrong once. The reason is one question: **whose clock?**

```python title="when.py"
from datetime import UTC, datetime, timedelta

start = datetime(2026, 12, 24, 9, 30)
print(start)
print(start + timedelta(hours=36))
print(start.strftime("%d.%m.%Y %H:%M"), start.weekday(), start.date())
print(datetime.strptime("24.12.2026 09:30", "%d.%m.%Y %H:%M") == start)

aware = datetime(2026, 12, 24, 9, 30, tzinfo=UTC)
print(aware.isoformat(), datetime.fromisoformat("2026-12-24T09:30:00+00:00") == aware)
print(aware - start)
```

```text
2026-12-24 09:30:00
2026-12-25 21:30:00
24.12.2026 09:30 3 2026-12-24
True
2026-12-24T09:30:00+00:00 True
Traceback (most recent call last):
  File "/home/mira/python/when.py", line 11, in <module>
    print(aware - start)
          ~~~~~~^~~~~~~
TypeError: can't subtract offset-naive and offset-aware datetimes
```

- A `timedelta` is a length of time. A point in time plus a length is a new point. One point minus another gives a length.
- `strftime` makes a text from a date, and `strptime` a date from a text (`f` for *format*, `p` for *parse*). `%d` is the day, `%m` the month, `%Y` the year, `%H:%M:%S` the time. `weekday()` counts from Monday as 0. In the next example you will also see `%b`, the short name of the month, and `%z`, the distance from UTC.
- `isoformat` and `fromisoformat` use the form `2026-12-24T09:30:00+00:00`. Every other language can read it, and texts of this form sort correctly, as long as all have the same time zone. Use it for files and for APIs.
- The last line fails, and that is a good thing. There are **two kinds** of `datetime`. A *naive* one, like `start`, has no time zone. It is like a note "come at half past nine", without the city. An *aware* one knows its distance from UTC. Python refuses to mix them.

So the rule is: **inside the program, everything aware and in UTC. Local time only when a human reads it.** `datetime.now(UTC)` instead of `datetime.now()`, and `datetime.fromtimestamp(x, UTC)` instead of `datetime.fromtimestamp(x)`.

For showing it, there is `zoneinfo`, with the time zones of the world and all their rules for summer time:

```python title="zones.py"
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

now = datetime(2026, 12, 24, 3, 45, tzinfo=UTC)
for zone in ["Asia/Kathmandu", "Europe/Berlin", "America/New_York"]:
    print(f"{zone:<18}{now.astimezone(ZoneInfo(zone)):%d %b %H:%M %z}")

berlin = ZoneInfo("Europe/Berlin")
evening = datetime(2026, 3, 28, 22, 0, tzinfo=berlin)
morning = datetime(2026, 3, 29, 6, 0, tzinfo=berlin)
print("on the wall:", morning - evening)
print("really:     ", morning.astimezone(UTC) - evening.astimezone(UTC))
```

```text
Asia/Kathmandu    24 Dec 09:30 +0545
Europe/Berlin     24 Dec 04:45 +0100
America/New_York  23 Dec 22:45 -0500
on the wall: 8:00:00
really:      7:00:00
```

- `astimezone(zone)` gives the **same moment**, as the clocks in this zone show it.
- In the night to 29 March, the clocks in Berlin jump from 2 to 3. The night shift lasted seven hours, not eight. If two times have the same `ZoneInfo`, Python only compares the clocks on the wall, and is wrong by an hour. So turn both into UTC **before** you calculate.

```scene
title One moment, three clocks
u clock 50,0 "UTC" "03:45"
k clock 0,1.4 "Kathmandu" "09:30"
b clock 50,1.4 "Berlin" "04:45"
n clock 100,1.4 "New York" "22:45, the day before"
step The program keeps only this one. It is the same everywhere in the world, and it never jumps. | | hi u
step For Mira in Kathmandu, it is shown with 5 hours and 45 minutes more. | u>k "+05:45" blue | hi k
step For a guest in Berlin, one hour more. In summer it would be two. The zone knows that, a fixed number does not. | u>b "+01:00" blue | hi b
step In New York, it is still yesterday. So never cut off the date before you know who is asking. | u>n "-05:00" blue | hi n
```

A job that should run every day at 7 in the morning, local time: put the wish together in the local zone, `datetime(2026, 3, 29, 7, 0, tzinfo=berlin)`, and turn it into UTC for waiting. Do not add 24 hours in UTC to the last run. Twice a year, this would be 6 or 8 o'clock.

On a **local** date, `+ timedelta(days=1)` moves only the clock on the wall: the same time tomorrow, however long the night is. That is right for "every day at 7". For "in 24 hours", turn it into UTC, add, and turn it back.

And in autumn, one hour happens twice. `2026-10-25 02:30` in Berlin can mean two moments. The attribute `fold` says which one: 0 is the first, 1 the second. It is easier not to plan anything at this time.

## Worked example

**Problem:** a script with 60 lines reads, checks and prints reports. Split it, so that a second program can use the same rules.

1. **List the functions, and what each one needs.** `clean` and `parse`: only text. `read_all`: the disk, and `parse`. `main`: all of them, and it prints.
2. **Draw the direction.** `main` → `reading` → `lines`. No arrow goes back.
3. **Create the package, from the bottom.** The parts that need nobody come first, so I can test each step:

   ```bash
   mkdir -p cup/data
   touch cup/__init__.py
   cat > cup/lines.py <<'EOF'
   """One line of a report."""


   def parse(line: str) -> tuple[str, int]:
       """Return branch and amount. Raise ValueError for a bad line."""
       branch, separator, amount = line.partition(";")
       if not separator:
           raise ValueError(f"no ';' in {line!r}")
       return branch.strip().lower(), int(amount)
   EOF
   python3 -c 'from cup.lines import parse; print(parse("Harbour; 1240"))'
   ```

   ```text
   ('harbour', 1240)
   ```

4. **Then the next floor**, and the start in `__main__.py`:

   ```bash
   cat > cup/reading.py <<'EOF'
   """Read reports from the disk."""
   from pathlib import Path

   from cup.lines import parse


   def read_all(directory: Path) -> dict[str, int]:
       totals: dict[str, int] = {}
       for path in sorted(directory.glob("*.txt")):
           for line in path.read_text(encoding="utf-8").splitlines():
               branch, amount = parse(line)
               totals[branch] = totals.get(branch, 0) + amount
       return totals
   EOF
   cat > cup/__main__.py <<'EOF'
   """Start: python3 -m cup DIRECTORY"""
   import sys
   from pathlib import Path

   from cup.reading import read_all


   def main() -> None:
       for branch, amount in read_all(Path(sys.argv[1])).items():
           print(f"{branch:<10}{amount:>8}")


   if __name__ == "__main__":
       main()
   EOF
   printf 'Harbour;1240\nstation;910\n' > cup/data/1.txt
   printf 'harbour;60\n' > cup/data/2.txt
   python3 -m cup cup/data
   ```

   ```text
   harbour       1300
   station        910
   ```

5. **The second program** now needs one line: `from cup.lines import parse`. And a new rule for branch names is changed in one place.

## Demo lab

Files are in
[`labs/programming/python/11-modules`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/11-modules).

You turn the program `monolith.py` into a package.

1. Copy `monolith.py` into `~/python/lab11/`, and run it: `python3 monolith.py '10.0.0.5 80' '10.0.0.300 80' '10.0.0.7 http'`. Keep the output.
2. Create the package `portlist` in `~/python/lab11/` with these files:
   - `__init__.py`, which offers `parse_target` directly
   - `errors.py` with the class `TargetError`
   - `parsing.py` with `parse_target`
   - `output.py` with `format_target`
   - `__main__.py` with `main`
3. No module may print or do anything when it is imported.
4. `errors.py` and `output.py` must not import anything from the package.
5. From `~/python/lab11`, run `python3 -m portlist '10.0.0.5 80' '10.0.0.300 80' '10.0.0.7 http'`. Expected: the same output as in step 1, and the same exit code: 1 if a target is bad, otherwise 0. Look at it with `echo $?` directly afterwards.
6. `python3 check.py ~/python/lab11`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

`portlist/__init__.py`:

```python norun
"""Check lists of addresses and ports."""
from portlist.errors import TargetError
from portlist.parsing import parse_target

__all__ = ["TargetError", "parse_target"]
```

`portlist/errors.py`:

```python norun
class TargetError(ValueError):
    """A target cannot be used."""
```

`portlist/parsing.py`:

```python norun
import ipaddress

from portlist.errors import TargetError


def parse_target(text: str) -> tuple[str, int]:
    """Return address and port."""
    try:
        address, port = text.split()
        ipaddress.ip_address(address)
        return address, int(port)
    except ValueError as error:
        raise TargetError(f"{text!r}: {error}") from error
```

`portlist/output.py`:

```python norun
def format_target(address: str, port: int) -> str:
    """Return a target as one line."""
    return f"{address:<16}{port:>6}"
```

`portlist/__main__.py`:

```python norun
import sys

from portlist.errors import TargetError
from portlist.output import format_target
from portlist.parsing import parse_target


def main() -> int:
    code = 0
    for text in sys.argv[1:]:
        try:
            print(format_target(*parse_target(text)))
        except TargetError as error:
            print("bad:", error)
            code = 1
    return code


if __name__ == "__main__":
    sys.exit(main())
```

</details>

## Exercises

**Recall**

1. What does Python do at the first import of a module, and what at the second?
2. In which order does Python search for a module?
3. What is `__init__.py` for?

**Apply**

4. Find out in which file the module `shutil` of your Python lies.
5. Write a module `sizes.py` with `KIB = 1024` and `to_mib(size)`, and use it from a second file. When you **run** `sizes.py`, it prints the result for 5242880. When you import it, it prints nothing.
6. List all loaded modules after `import json` whose name begins with `json`.

**Troubleshoot**

7. `AttributeError: module 'random' has no attribute 'choice'`. Which two commands do you run?
8. A test imports `app.py`, and the program begins to delete files. What is wrong in `app.py`?
9. `python3 tools/check.py` ends with `ModuleNotFoundError: No module named 'tools'`. The directory `tools` is there. Repair the start command.

**Design**

10. A program has `utils.py` with 1,400 lines. How do you go about splitting it, without a big risky change?
11. `billing` needs `customers`, and `customers` needs `billing` for one function. How do you break the circle?
12. When do you install a package from outside, when do you use the standard library, and when do you write 20 lines yourself?

<details>
<summary>Solutions</summary>

1. The first time, it searches, enters the module in `sys.modules`, and runs the file. The second time, it only takes it from there.
2. Already loaded modules and built-in ones, and then the directories in `sys.path`: first that of the script, then the standard library, then installed packages.
3. It makes a directory a package, and it runs at the first import. It can offer the important names.
4. `python3 -c 'import shutil; print(shutil.__file__)'`
5. ```python title="sizes.py"
   KIB = 1024


   def to_mib(size):
       return size / KIB / KIB


   if __name__ == "__main__":
       print(to_mib(5242880))
   ```

   ```text
   5.0
   ```

6. ```python
   import json
   import sys

   print(sorted([name for name in sys.modules if name.startswith("json")]))
   ```

   ```text
   ['json', 'json.decoder', 'json.encoder', 'json.scanner']
   ```

7. `python3 -c 'import random; print(random.__file__)'`, and then `ls`. Most likely, there is a `random.py` of your own in the directory. Rename it.
8. The work stands directly in the file and not in a function. Put it into `main()` under `if __name__ == "__main__":`.
9. `python3 -m tools.check`, from the directory above.
10. One subject at a time: move the functions about one subject into a new module with a good name, and leave an import in `utils.py`, so old users still work. Change the users step by step. At the end, `utils.py` is empty.
11. Look at what the one function really needs. Often it belongs into `billing`, or it can get the value as an argument. Otherwise, a third module for what both need.
12. Standard library first. A package for hard things that others maintain well, such as cryptography, HTTP or time zones. Your own 20 lines instead of a package that is as small as that, since each package is something that must be updated and trusted.

</details>

## Break-fix scenario

Time limit: 20 minutes. In the lab directory, run `./break.sh ~/python/shop`. It creates a small project. Start it from `~/python/shop` with `python3 -m shop`.

**What Lena reports:** "It worked yesterday. Then somebody tidied up. Now there is one import error after another."

The right output:

```text title="Example run"
table 4: 7.70
```

<details>
<summary>Solution</summary>

1. `ModuleNotFoundError: No module named 'shop.price'`: the file is called `prices.py`. `ls shop` shows it. Repair the import in `__main__.py`.
2. `ImportError: cannot import name 'price_of' from partially initialized module ...`: `prices.py` and `bills.py` import each other. `TAX` is needed by both, and `prices.py` needs nothing else from `bills.py`. Move the line `TAX = 0.10` to `prices.py`, let `bills.py` import it from there, and delete the import of `bills` in `prices.py`.
3. `AttributeError: module 'decimal' has no attribute 'Decimal'`: in the project directory, there is a file `decimal.py` that somebody created for a test. It hides the one from the standard library. The message even suggests renaming it. Delete it or rename it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `import tools` do at the first time?
- It copies the text of the file
+ It runs the file from top to bottom
- It only checks the grammar
! Afterwards, the finished module is remembered.

? Type the attribute of a module that shows from which file it was loaded.
= __file__
! For example `json.__file__`. It is the first check for strange imports.

? Which place does Python search first for a script `python3 /opt/a/run.py`?
+ `/opt/a`
- The current directory
- The standard library
! The directory of the script is the first entry of `sys.path`.

? How do you start the module `show` in the package `cup`?
- `python3 cup/show.py`
+ `python3 -m cup.show`
- `python3 cup.show`
! With `-m`, the package is found from the current directory.

? What does the dot in `from .names import clean` mean?
- The home directory
- A hidden file
+ The same package
! Two dots mean the package above.

? Type the name of the file that runs when a package is imported for the first time.
= __init__.py
! `__main__.py` runs with `python3 -m PACKAGE`.

? Two modules import each other, and one of them gets an `ImportError`. What is the best cure?
- Import with `*`
+ Move what both need into a third module
- Add a `time.sleep`
! A circle shows that the parts were cut at the wrong place.

? `from settings import DEBUG`. Later, `settings.DEBUG` is changed. What does your name `DEBUG` show?
+ The old value
- The new value
- An error
! You have your own name tag for the value of that time.

? Why should a module not connect to a database when it is imported?
- It is forbidden
+ Everybody who imports it, also a test, would connect
- The import would run twice
! Put the work into functions.

? Your file `email.py` breaks a program that sends mail. Why?
- The file is too large
- Files need another ending
+ It hides the module `email` of the standard library
! Your directory is searched first.
```

## Common mistakes

- **`sys.path.append(...)` in the code.** It ties the program to one machine. Use a package and `-m`, or install it.
- **Names of the standard library** for your own files.
- **One huge module, or fifty tiny ones.** A good module has one subject, and often 100 to 500 lines.
- **Forgetting that a running program does not reload.** If you change a module, start the program again.

## In production

- **Slow start:** each import costs time. For a command-line tool or a cloud function, it matters. `python3 -X importtime tool.py` shows which import is the slow one.
- **Containers:** `COPY src/ .` and `python3 -m bluecup` need the right working directory. An import error directly at the start of a container is nearly always a wrong `WORKDIR`, or a package that is missing in the image.
- **`PYTHONPATH`** in a service file or a Dockerfile is fine for a small internal tool. A real package with `pyproject.toml` is better, because it brings its dependencies.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | A directory is a package. Circular imports are forbidden by the compiler. Names with a capital letter are public, the others private |
| Rust | Modules are declared with `mod`, and everything is private until you write `pub`. The compiler enforces it |
| Java | One public class per file, and the directory must fit the package name |

## Oral questions

1. *What happens at `import x`?* Strong answer: `sys.modules`, search in `sys.path`, run once, tie the name. ([Mental model](#mental-model))
2. *An import works on your laptop and not on the server. How do you proceed?* Strong answer: `sys.executable`, `sys.path`, `__file__`, how it is started, and whether it is installed. ([An import fails](#an-import-fails-the-checklist))
3. *What is a circular import, and what does it tell you?* Strong answer: half-loaded module, order, and that the parts depend on each other in both directions. ([Circular imports](#circular-imports))
4. *How do you lay out a new project?* Strong answer: package under `src`, start in `__main__.py`, pure parts below, tests beside it, one direction of dependencies. ([A layout for a project](#a-layout-for-a-project))
5. *Why `if __name__ == "__main__"` if there is only one file?* Strong answer: tests and other programs can import it.

## Cheat sheet

| Task | How |
| --- | --- |
| Import | `import a.b`, `from a.b import c` |
| Where is it from? | `python3 -c 'import x; print(x.__file__)'` |
| Where is it searched? | `python3 -c 'import sys; print(sys.path)'` |
| Start a module | `python3 -m package.module` |
| Start a package | `__main__.py`, then `python3 -m package` |
| Neighbour in the package | `from .names import clean` |
| Offer names | import them in `__init__.py`, list them in `__all__` |
| Internal name | `_name` |
| Extra directory, for tests | `PYTHONPATH=src python3 -m package` |
| What makes the start slow? | `python3 -X importtime FILE.py` |

## Primary sources

- [Modules](https://docs.python.org/3/tutorial/modules.html)
- [The import system](https://docs.python.org/3/reference/import.html)
- [`src` layout against flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
- [The standard library](https://docs.python.org/3/library/)

```next
Your tools live in one package now, and a repair is made in one place.
The web shop has sent its access log: 38 GB. You want the slow requests of one customer, but only the first ten. Why should Python read 38 GB for that?
/programming/python/12-generators/ | Comprehensions and generators
```
