---
title: Style and checks
description: One look for all code, a tool that finds mistakes without running anything, and gates before each commit and in the pipeline, with Ruff.
sidebar:
  label: Style and checks
  order: 20
---

*Tested with Python 3.14.6 and Ruff 0.17 on Linux. Time: about 60 minutes with the lab.*

```story
Sam sends a change with one new line. The comparison shows 214 changed lines.
Sam's editor has turned all `'` into `"`, and broken long lines in other places. Somewhere among the 214 stands the one that matters.
Lena, you and Sam discuss quotation marks for half an hour. Then Mira comes in and asks, quite friendly, whether the evening report is ready.
```

```guess
? Who should decide in a team where the line breaks go?
- The person with the most experience
- Everybody for their own files
+ A program
! It does not matter much **how** it looks. It matters that it always looks the same, and that nobody has to talk about it any more.
```

## The basics first

### Two helpers

**The formatter** is like an iron. It changes how the code looks, but never what it does: spaces, line breaks, quotation marks.

**The linter** is like a proofreader. It reads the code without running it, and says: "This name is never used. This name does not exist. This `except` is dangerous."

For Python, there have been many tools for this: Black, isort, Flake8, Pylint. Today, **Ruff** does the work of most of them in one program. It is so fast that you do not notice it. Install it in the environment of your project: `uv add --dev ruff`, or `.venv/bin/pip install ruff`.

Here is a file as it comes from a hurried evening:

```python title="evening.py"
import os
import json

def report( data,limit = 10 ):
    result=[ ]
    for name,sales in data.items( ):
        if sales>limit : result.append( name )
    retrun result

print(report({'station':12,'harbour':4}))
```

```bash
ruff check evening.py
```

```text title="Example run"
invalid-syntax: Simple statements must be separated by newlines or semicolons
  --> evening.py:8:12
   |
 6 |     for name,sales in data.items( ):
 7 |         if sales>limit : result.append( name )
 8 |     retrun result
   |            ^^^^^^
 9 |
10 | print(report({'station':12,'harbour':4}))
   |

Found 1 error.
```

One letter exchanged, and Python itself could not run it. Repair it, and let the iron run over it:

```bash
sed -i 's/retrun/return/' evening.py
ruff format evening.py
cat evening.py
```

```text title="Example run"
1 file reformatted
import os
import json


def report(data, limit=10):
    result = []
    for name, sales in data.items():
        if sales > limit:
            result.append(name)
    return result


print(report({"station": 12, "harbour": 4}))
```

The same program, and you can read it. Now the proofreader again:

```bash
ruff check evening.py
```

```text title="Example run"
I001 [*] Import block is un-sorted or un-formatted
 --> evening.py:1:1
  |
1 | / import os
2 | | import json
  | |___________^
help: Organize imports
  |
1 + import json
2 | import os
  - import json
3 |
  |

F401 [*] `os` imported but unused
 --> evening.py:1:8
  |
1 | import os
  |        ^^
2 | import json
  |
help: Remove unused import: `os`
  |
  - import os
1 | import json
  |

F401 [*] `json` imported but unused
 --> evening.py:2:8
  |
1 | import os
2 | import json
  |        ^^^^
help: Remove unused import: `json`
  |
1 | import os
  - import json
2 |
  |

Found 3 errors.
[*] 3 fixable with `--fix`.
```

1. `I001` and `F401` are the names of the rules: imports in the wrong order, and imported but never used. With `ruff rule F401`, you get an explanation with examples.
2. The arrow shows file, line and column.
3. `[*]` means: "I can repair this myself." `ruff check --fix` does it.
4. `help` says what to do, and below it, `-` marks a line that would go, `+` one that would come.

```scene
title Two gates before the others see it
y person 0,0.7 "You" "a change"
f gear 33,0.7 "format" "how it looks"
l eye 66,0.7 "check" "what is suspicious"
t office 100,0.7 "The team" "sees the change"
step You save. Your editor calls the formatter by itself. | y>f "file" blue | hi y,f
step The linter reads every line, in milliseconds. | f>l "neat" green | hi l
step If it finds something, you know it before anybody else. | l>y "F401" red | hi y
step What the team sees contains only the change that matters. | l>t "1 line" green | hi t
```

:::tip[First visit?]
Three commands are enough: `ruff format .`, `ruff check .`, and `ruff check --fix .` (the dot means "this directory and everything below"). Let your editor do it when you save. The rest of the page is about the choice of rules and about teams.
:::

## Why this matters

An `except:` without a kind was in a program that moved files between two storage systems. It was written years ago, "for safety". One day, the target was full. Every copy failed, the `except:` swallowed it, and the next line deleted the original. 11,000 files.

Rule `E722` finds this line. It is switched on by default. Somebody would have had to run the tool. **A check that only runs when somebody thinks of it does not run.** So this page is less about style than about the question of how a check happens by itself.

## Objectives

After this page you can:

- format and check a project with Ruff
- name the most important rules and the real mistakes behind them
- choose rules for a project, and allow an exception with a reason
- set up a check before each commit, and the same one in the pipeline
- name things so that others understand them
- say what no tool can see

## Prerequisites

- [Errors](/programming/python/10-errors/), [Type hints](/programming/python/16-type-hints/), [Environments](/programming/python/17-environments/), [Testing](/programming/python/18-testing/)
- Git: what a commit is

## Mental model

```mermaid
flowchart LR
  E["Editor<br/>while typing"] --> C["Before the commit<br/>seconds"] --> P["Pipeline<br/>minutes, cannot be skipped"] --> R["A colleague<br/>hours"] --> U["The user<br/>days"]
```

The further to the right a mistake is found, the more it costs. All checks have one purpose: **to push the finding to the left.** And the human in the review should look for what a machine cannot see.

## In depth

### The style that all agree on

The official style guide is [PEP 8](https://peps.python.org/pep-0008/). The formatter takes care of most of it. What it cannot do for you are the **names**:

| Thing | Form | Example |
| --- | --- | --- |
| Variable, function, module | small letters with `_` | `order_count`, `load_report` |
| Class, exception | Capital letters, without `_` | `ReportError` |
| Constant | all capitals | `MAX_RETRIES` |
| Not for others | with `_` at the front | `_cache` |
| Deliberately unused | only `_` | `for _ in range(3)` |

And the content of a name counts more than its form:

- Say **what it is**, not which type: `servers`, not `server_list` or `data2`.
- A function is a verb: `send_alarm`. A question sounds like one: `is_open`, `has_backup`.
- Put the unit into it: `timeout_seconds`, `size_bytes`, `price_cents`. This has prevented real accidents.
- The larger the area in which a name is valid, the longer it may be. In a loop of two lines, `n` is fine.

A **comment** says why, not what. `count += 1  # add one` is noise. `# The API counts from 1, see ticket 482` is a present for your future self.

### Rules that find real mistakes

Ruff knows more than 900 rules, sorted by letters. By default, only a careful selection from several groups is active. Here is a program that runs, looks harmless, and contains seven traps, most of which you know:

```python title="traps.py"
import subprocess


def add(name, names=[]):
    names.append(name)
    return names


def read(path):
    try:
        return open(path).read()
    except:
        return None


def buttons():
    result = []
    for number in range(3):
        result.append(lambda: number)
    return result


def show(directory):
    assert directory, "directory is missing"
    subprocess.run(f"ls {directory}", shell=True)


def price(value):
    total = value * 2
    return value
```

```bash
ruff check --select E,F,B,S,SIM,PTH --output-format concise traps.py
```

```text title="Example run"
traps.py:4:21: B006 Do not use mutable data structures for parameter defaults
traps.py:11:16: PTH123 `open()` should be replaced by `Path.open()`
traps.py:12:5: E722 Do not use bare `except`
traps.py:19:31: B023 Function definition does not bind loop variable `number`
traps.py:24:5: S101 Use of `assert` detected
traps.py:25:5: S602 `subprocess` call with `shell=True` identified, security issue
traps.py:29:5: F841 Local variable `total` is assigned to but never used
Found 7 errors.
2 unsafe fixes available with `--fix --unsafe-fixes`.
```

(`--select` chooses groups of rules, `concise` shows one line for each finding. An **unsafe** fix is a repair that may change what the program does, for example because it deletes a calculation. Ruff does it only if you ask for it with `--unsafe-fixes`. Read the difference with `git diff` afterwards.) Go through the list. Each line is a story from an earlier page:

| Rule | The trap behind it |
| --- | --- |
| `B006` | The default value is one single list for all calls |
| `E722` | An `except` that also catches Ctrl+C and hides everything |
| `PTH123` | `open` instead of `Path.read_text()`. Here, there is more to it: nobody closes the file |
| `B023` | The function in the loop sees the variable, not its value. All three buttons show 2 |
| `S101` | `assert` disappears with `python3 -O`. Not for checks of input. In tests, it is right |
| `S602` | `shell=True` with foreign text: somebody can call the directory `; rm -r ~`. More in stage 4 |
| `F841` | A result is calculated and never used. Usually a typing mistake: here, `return total` was meant |

One more rule that you will see in every file: **all imports stand at the top**, directly after the docstring, in three groups with an empty line between them. First the standard library, then the installed packages, then your own modules. So everybody sees at a glance what the program needs, and a missing package is noticed at the start, not after an hour. The rules with `I` sort them for you.

A helpful selection of groups for a start:

| Letters | From | Finds |
| --- | --- | --- |
| `E`, `W` | pycodestyle | Style, `E722` |
| `F` | Pyflakes | Unknown and unused names. Nearly always right |
| `I` | isort | Order of the imports |
| `B` | flake8-bugbear | Typical traps |
| `UP` | pyupgrade | Old forms for which there is a newer one |
| `SIM` | simplify | Things that can be written more simply |
| `S` | bandit | Security |
| `PTH` | use-pathlib | `os.path` instead of `pathlib` |
| `RUF` | Ruff itself | Various things, also forgotten exceptions |
| `N` | pep8-naming | The form of names, as in the table above |
| `T10` | debugger | A forgotten `breakpoint()` |

### Settings for the whole project

They belong into `pyproject.toml`, so that the editor, the commit and the pipeline judge in the same way:

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "UP", "SIM", "S", "PTH", "RUF", "T10"]
ignore = ["E501"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["S101"]
```

- `line-length`: where the formatter breaks. 88 is the default. Which number you take is nearly unimportant.
- `select` lists the groups. Begin with `E`, `F`, `I` and `B`, and add one group at a time.
- `ignore` switches off single rules. `E501` is "line too long". The formatter already takes care of that.
- `per-file-ignores`: in tests, `assert` is the normal thing.

Which Python version is assumed? Ruff reads `requires-python` from the same file.

### Exceptions, with a reason

Sometimes the rule is right in general, and wrong here:

```python title="noqa.py"
import subprocess

COMMAND = "sort names.txt | uniq -c"
subprocess.run(COMMAND, shell=True, check=False)  # noqa: S602  fixed text, no input from outside
```

```bash
ruff check --select S602 noqa.py
```

```text title="Example run"
All checks passed!
```

`# noqa: S602` ("no quality assurance") allows exactly this rule in exactly this line. Always give the rule and the reason. A bare `# noqa` switches off everything in this line, also mistakes that will come in the future. The rule `RUF100` finds exceptions that are not needed any more.

### Automatically, before each commit

Git can run a program before each commit. If it ends with an exit code other than 0, there is no commit. The simple version is a file `.git/hooks/pre-commit`. (More about hooks is in the [Git course](/programming/git/).)

```bash title=".git/hooks/pre-commit" norun
#!/bin/sh
set -e
ruff format --check .
ruff check .
```

Make it executable with `chmod +x .git/hooks/pre-commit`. Otherwise Git only prints a hint, ignores the file, and commits. And `ruff` must be found: the environment must be active, or you write `uv run ruff`.

`--check` changes nothing. It only says whether something would be changed. But `.git/hooks` is not part of the repository, so your colleagues do not have this file. The tool **pre-commit** solves this with a file that everybody gets:

```yaml title=".pre-commit-config.yaml"
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.8
    hooks:
      - id: ruff-check
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-yaml
      - id: check-added-large-files
      - id: detect-private-key
```

| Field | Meaning |
| --- | --- |
| `repo` | Where the hook comes from |
| `rev` | Its exact version. So all have the same one |
| `hooks`, `id` | Which of the hooks in that repository you want |
| `args` | Additional arguments |

You can also add a check of your own, from the same repository:

```yaml
  - repo: local
    hooks:
      - id: file-size
        name: no large files
        entry: python3 tools/check_size.py --max-kb 500
        language: system
        types: [python]
```

`entry` is the command. pre-commit adds the names of the changed files at its end, so your script finds them in `sys.argv`. `language: system` means "no environment of its own, use what is there", and `types` limits the hook to some kinds of files.

Each person runs `uvx pre-commit install` once. After that, it runs at each commit, only for the changed files. `detect-private-key` stops you before a key gets into Git. That alone is worth it, because what was once published in Git must be regarded as stolen.

Keep this gate **fast**, below five seconds. Otherwise, people go around it with `git commit --no-verify`. The slow tests belong into the pipeline.

### And once more in the pipeline

The hook is a service for you. The pipeline is the rule for all:

```yaml title=".github/workflows/check.yml"
name: check
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv sync --locked
      - run: uv run ruff format --check .
      - run: uv run ruff check .
      - run: uv run mypy .
      - run: uv run pytest
```

| Line | Meaning |
| --- | --- |
| `on` | When it runs: for each pull request, and for each push to `main` |
| `permissions` | What the job may do with the repository. Here it may only read. If somebody smuggles a bad package into your checks, it cannot change anything |
| `jobs` | One or more jobs. They run at the same time, each on its own machine |
| `runs-on` | Which kind of machine |
| `steps` | What happens, one after the other |
| `uses` | Take a finished step that somebody has published. Behind the `@` is its version |
| `run` | Run this command |

The format of this file is YAML: the indentation says what belongs together, and a `-` begins an entry of a list. You learn it on the page about [data formats](/programming/python/24-data-formats/).

First the fast and cheap checks, then the slow ones. Each `run` with an exit code other than 0 stops the job. **The same commands as on your computer,** with the same versions from the lock file. "Only the pipeline is red" then becomes rare.

If it gets too slow, there are three ways. Several jobs, for example one for the style and one for the tests, run at the same time. `uv run pytest -n auto` (extension `pytest-xdist`) spreads the tests over all cores, if they are independent of each other. And a **cache** keeps the downloaded packages from one run to the next. `setup-uv` does this by itself, and the lock file is the key: if it changes, a new cache begins.

### Bring an old project into order

1. **One** commit that contains only `ruff format .`, and nothing else. Agree on a day for it, so that nobody has open work.
2. Write its number into a file `.git-blame-ignore-revs`, and run `git config blame.ignoreRevsFile .git-blame-ignore-revs` once in each clone. Then `git blame` skips this commit, and still shows who really wrote a line. (GitHub reads the file without this setting.)
3. Switch on `F` and `E`, and repair by hand. Read each finding. Among them, there are real bugs.
4. For the next groups: `ruff check --add-noqa` marks all old places. From now on, only **new** ones are refused. Clean up the old ones little by little.

Never mix formatting and changes in one commit. You have seen the reason at the top of this page.

### What no tool sees

- Whether the function calculates the right thing. That is a matter for tests.
- Whether the name lies. `def get_user()`, which also deletes something, is formally perfect.
- Whether the code is needed at all.
- Whether the next person understands it.

These are the questions for a **review by a human**. If the machine takes care of commas, there is time for them. A good review comment asks or explains: "What happens here with an empty list?" is better than "wrong". And a change of 80 lines gets real answers, one of 2,000 gets "looks good to me".

```fact
A foolish consistency is the hobgoblin of little minds.
This sentence is the headline of a section in PEP 8 itself. The style guide says there that readable is more important than its own rules, and that you should know when to break them.
```

## Worked example

**Problem:** you take over a small tool. The first five minutes with it:

```python title="inherited.py"
import os, sys
import json
from pathlib import Path

def Load(p):
    f = open(p)
    d = json.load(f)
    return d

def biggest(d, n=3):
    l = sorted(d.items(), key=lambda x: x[1], reverse=True)
    if n == None: n = len(d)
    return [k for k,v in l][:n]

if __name__ == '__main__':
    print(biggest({'a': 1, 'b': 5}))
```

1. **Does it run, and are there tests?** It prints `['b', 'a']`. I write down this output. Whatever I do now must not change it.
2. **Format, as its own commit.** `ruff format inherited.py`.
3. **Look at the findings before repairing:**

   ```bash
   ruff format -q inherited.py
   ruff check --select E,F,I,B,SIM --output-format concise inherited.py
   ```

   ```text title="Example run"
   inherited.py:1:1: E401 [*] Multiple imports on one line
   inherited.py:1:1: I001 [*] Import block is un-sorted or un-formatted
   inherited.py:1:8: F401 [*] `os` imported but unused
   inherited.py:1:12: F401 [*] `sys` imported but unused
   inherited.py:3:21: F401 [*] `pathlib.Path` imported but unused
   inherited.py:7:9: SIM115 Use a context manager for opening files
   inherited.py:13:5: E741 Ambiguous variable name: `l`
   inherited.py:14:13: E711 Comparison to `None` should be `cond is None`
   Found 8 errors.
   [*] 5 fixable with `--fix` (1 unsafe fix available with `--fix --unsafe-fixes`).
   ```

4. **Let the machine do the certain things:**

   ```bash
   ruff check --select E,F,I,B,SIM --fix -q --output-format concise inherited.py
   ```

   ```text title="Example run"
   inherited.py:5:9: SIM115 Use a context manager for opening files
   inherited.py:11:5: E741 Ambiguous variable name: `l`
   inherited.py:12:13: E711 Comparison to `None` should be `cond is None`
   ```

   What is left needs a decision. `E711`: `n is None` is right, but the repair is not made by itself, because `==` can have another meaning for some types. `E741`: the name `l` looks like a 1. `SIM115`: use `with`, or better `Path(p).read_text()`.
5. **Now the names,** which no tool can choose: `Load` becomes `load_sizes`, `p` becomes `path`, `d` becomes `sizes`, `biggest(sizes, count)`.
6. **Same output?** Yes. Commit. Three small commits, and each one can be understood in a minute.

## Demo lab

Files are in
[`labs/programming/python/20-style`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/20-style).

1. Copy `messy.py` and `pyproject.toml` into a directory `~/python/lab20/`. Create an environment there, and install Ruff.
2. Run `python3 messy.py`, and keep the output. It must stay the same, except for step 5.
3. `ruff format messy.py`, and look at the result.
4. `ruff check messy.py`. The file `pyproject.toml` has chosen the rules. First use `--fix`, then repair the rest by hand. **No `noqa`.**
5. One of the findings hides a real bug: the second list in the output contains something that belongs into the first one. After the repair, the output changes.
6. `~/python/lab20/.venv/bin/python check.py ~/python/lab20/messy.py`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```python title="messy.py" norun
"""Find servers with little free space."""

from pathlib import Path


class DiskError(Exception):
    """The free space of a server cannot be read."""


def load(path):
    """Return a dictionary from server to free gigabytes."""
    free = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        name, value = line.split(";")
        try:
            free[name] = int(value)
        except ValueError as error:
            raise DiskError(f"{name}: {value!r} is not a number") from error
    return free


def low(free, limit, found=None):
    """Add the names of servers below the limit to found, and return it."""
    if found is None:
        found = []
    for name, value in free.items():
        if value < limit and name not in found:
            found.append(name)
    return found


if __name__ == "__main__":
    print(low({"beans": 5, "web1": 80}, 10))
    print(low({"db1": 3, "web2": 90}, 10))
```

The real bug is `B006`, the list as a default value. So `beans` appeared in the second list, too. `B904` wants the `from error`. The unused imports were removed by `--fix`. The line with `count` you delete by hand, since its repair counts as unsafe.

</details>

## Exercises

**Recall**

1. What is the difference between a formatter and a linter?
2. What does `# noqa: B006` do, and what is missing in it?
3. Why is the check in the pipeline necessary, although there is a hook?

**Apply**

4. Find better names: `def proc(l, t):` gives all servers from `l` whose last backup is older than `t` hours.
5. Write the commands with which a pipeline checks format and rules without changing anything.
6. In the directory `scripts/`, `print` is fine, and elsewhere it is not (rule `T201`). Write the settings.

**Troubleshoot**

7. The pipeline says "would reformat bill.py", but on your computer, everything is fine. Name two possible reasons.
8. After you switched on ten groups at once, there are 1,900 findings, and nobody looks at them any more. What do you do?
9. Ruff says `F821 Undefined name 'totl'`. But the tests are all green. How can that be?

**Design**

10. A colleague wants a rule "no function longer than 20 lines", enforced by the pipeline. What do you say?
11. Which checks do you put before the commit, and which only into the pipeline? Formatter, linter, mypy, 40 seconds of tests, a search for passwords.
12. In a review, somebody comments 30 times on spaces. What do you change?

<details>
<summary>Solutions</summary>

1. The formatter changes the look and never the meaning. The linter points out suspicious places.
2. It allows this rule in this line. The reason is missing.
3. A hook can be skipped, or somebody has never installed it. The pipeline is the same for all.
4. `def servers_with_old_backup(servers, max_age_hours):`
5. `ruff format --check .` and `ruff check .`
6. ```toml
   [tool.ruff.lint]
   extend-select = ["T201"]

   [tool.ruff.lint.per-file-ignores]
   "scripts/*" = ["T201"]
   ```

   `extend-select` adds a rule to the ones that are already active.
7. Another version of Ruff, or other settings, for example because you started it in another directory. A lock file and `pyproject.toml` solve both. Or you simply forgot to commit the formatted file.
8. Go back to `E` and `F`. Then one group at a time. Mark old places with `--add-noqa`, so that new ones stand out.
9. No test ever runs this line. The linter reads all of them. That is its strength.
10. Length is a hint, not a law. Cut a clear list of 25 steps into three pieces, and it becomes harder to read. As a warning in the review, it is fine, as a gate, people will go around it.
11. Before the commit: formatter, linter, search for passwords. All fast. In the pipeline: these again, plus mypy and the tests. If mypy is fast enough, it may also run before.
12. A formatter, in the hook and in the pipeline. Then nobody ever comments on spaces again.

</details>

## Break-fix scenario

Time limit: 20 minutes. The pipeline has been red for two days. A colleague says: "That is only style. Switch the checks off, we must publish." Copy `broken.py` from the lab directory, and run `ruff check --select E,F,B broken.py`.

```python title="broken.py" norun
import json


def load(path):
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError) as error:
        raise RuntimeError(f"cannot load {pth}")


def checks(servers):
    result = []
    for name in servers:
        result.append(lambda: f"checking {name}")
    return result


def status(code):
    if code == 200:
        return "ok"
    if code is 503:
        return "busy"
    return "unknown"


def count(servers, seen={}):
    for name in servers:
        seen[name] = seen.get(name, 0) + 1
    return seen


for check in checks(["beans", "web1"]):
    print(check())
print(status(int("503")))
count(["beans"])
print(count(["beans"]))
try:
    load("/no/such/file")
except RuntimeError as error:
    print(error)
```

**What Lena reports:** "Is it really only style?"

The right output:

```text title="Example run"
checking beans
checking web1
busy
{'beans': 1}
cannot load /no/such/file
```

<details>
<summary>Solution</summary>

1. `F821`: `pth` does not exist. It would crash with a `NameError`, but only on the day when a file is missing. Write `path`.
2. `B904`: add `from error`. And with that, `F841` for `error` disappears.
3. `B023`: both functions print `web1`. Fix the value: `lambda name=name: f"checking {name}"`, or use `functools.partial`.
4. `F632`: `is` compares the identity. `503` from a calculation is another object, so the answer is `unknown`. Write `==`.
5. `B006`: the dictionary as a default value is shared by all calls. Use `seen=None`, and create it in the function.

Five findings, five real bugs. The answer to the colleague: "It is only style" is true for the formatter, not for the linter.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a formatter never change?
- Line breaks
+ What the program does
- Quotation marks
! It only irons.

? Type the command that formats all files in the current directory with Ruff.
= ruff format .
= ruff format
= uv run ruff format .
! Without an argument, it also takes the current directory.

? What does the linter do?
- It runs the program and watches
+ It reads the code and points out suspicious places
- It repairs all bugs
! So it also sees lines that no test has ever run.

? Which name is the best one?
- `t`
- `timeout`
+ `timeout_seconds`
! With the unit, nobody has to guess.

? What does `ruff check --fix` do?
+ It repairs the findings for which there is a safe repair
- It repairs everything
- It deletes the files with mistakes
! The rest needs a decision by you.

? How do you allow one exception correctly?
- Switch off the rule for the whole project
- `# noqa`
+ `# noqa: S602` with a reason
! As narrow as possible, and explained.

? Why should the check before a commit be fast?
+ Otherwise, people skip it
- Because Git ends after five seconds
- To save electricity
! Slow tests belong into the pipeline.

? What does rule `B006` find?
- An unused import
+ A list or dictionary as a default value
- A line that is too long
! There is only one object for all calls.

? You bring an old project into order. How do you format it?
- Together with the next change
- File by file, when you happen to touch one
+ In one commit of its own
! And its number goes into `.git-blame-ignore-revs`.

? What can no tool find?
- An unused name
+ That a name promises something else than the function does
- An `except` without a kind
! For this, there are people.
```

## Common mistakes

- **Discussing the settings for weeks.** Take the defaults, begin, and change something only if it really hurts.
- **Everything at once.** 1,900 findings help nobody.
- **`noqa` as a reflex.** First read `ruff rule`. Often, the rule is right.
- **Different versions** on the computers and in the pipeline.

## In production

- The same idea exists for everything that you write as an infrastructure engineer: `terraform fmt` and `tflint`, `ansible-lint`, `yamllint`, `hadolint` for Dockerfiles, `shellcheck` for shell scripts. All of them fit into the same hook file.
- **Protected branches:** the main branch accepts only changes with a green pipeline and a review. Only this makes the rule a rule.
- **A search for secrets** (`gitleaks`, or the one of the platform) runs over each commit.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/01-first-program/) | `gofmt` comes with the language, has no settings, and everybody uses it. Python's formatters learned from it. `go vet` is the linter |
| [Rust](/programming/rust/01-first-program/) | `cargo fmt` and `cargo clippy`. Clippy is famous for explaining each hint very well |
| JavaScript | Prettier and ESLint, or Biome for both |

## Oral questions

1. *What is the benefit of a formatter?* Strong answer: no discussions, small comparisons, the review looks at the content. ([Two helpers](#two-helpers))
2. *Name three rules that find real bugs.* Strong answer: `B006`, `E722`, `F821`, with the trap behind them. ([Rules that find real mistakes](#rules-that-find-real-mistakes))
3. *Where do you run checks?* Strong answer: editor, hook, pipeline; fast ones first; the pipeline is binding. ([Mental model](#mental-model))
4. *How do you introduce a linter into an old project?* Strong answer: format separately, few rules, mark the old, refuse the new. ([Old project](#bring-an-old-project-into-order))
5. *What do you look for in a review?* Strong answer: right result, edge cases, names, understandable, needed at all. ([What no tool sees](#what-no-tool-sees))

## Cheat sheet

| Task | How |
| --- | --- |
| Format | `ruff format .` |
| Only check the format | `ruff format --check .`, `--diff` shows the differences |
| Find mistakes | `ruff check .` |
| Repair | `ruff check --fix .` |
| Explain a rule | `ruff rule B006` |
| Count by rule | `ruff check --statistics .` |
| Allow one line | `# noqa: S602  reason` |
| Mark all old findings | `ruff check --add-noqa .` |
| Hooks for all | `.pre-commit-config.yaml`, `pre-commit install` |
| Run all hooks now | `pre-commit run --all-files` |

## Primary sources

- [PEP 8: style guide](https://peps.python.org/pep-0008/)
- [Ruff documentation](https://docs.astral.sh/ruff/), with [all rules](https://docs.astral.sh/ruff/rules/)
- [pre-commit](https://pre-commit.com/)

```next
A machine now reads every line before a human does, and your reviews are about things that matter.
The program is on the server, well tested and neatly formatted. At 3 a.m., something goes wrong. You are asleep, there is no debugger, and in the morning, only one question counts: what has it told you about the night?
/programming/python/21-logging/ | Logging
```
