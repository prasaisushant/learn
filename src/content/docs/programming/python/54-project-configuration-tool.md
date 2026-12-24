---
title: "Project: configuration tool"
description: A small Ansible in under 400 lines. Describe how a server should look, send a program over SSH, change only what differs, show everything beforehand, and do nothing at the second run.
sidebar:
  label: "Project: configuration tool"
  order: 54
---

*Tested with Python 3.14.6 and OpenSSH on Linux. Standard library only. Time: about a week of evenings.*

```story
web3 is broken, and a new one is standing there, empty. "Just set it up like web1," says Mira.
Sam opens a terminal. How *is* web1 set up? There is a note, two years old. There is a history with 2,000 commands, half of which were mistakes. And there is a line in a settings file that nobody can explain, with the comment `# IMPORTANT`.
It takes three days. A week later, the menu on web3 is in English, and nobody knows why.
"We have been writing down what we **did**," says Lena. "We should have written down how it should **be**."
```

```guess
? A script contains the line `echo "max_guests = 60" >> /etc/till.conf`. It is run on the same server every night. What does the file look like after a month?
- The line is in it once
+ The line is in it 30 times
- Linux ignores repeated lines
! `>>` describes an action. "There is exactly one line `max_guests = 60` in the file" describes a state. A tool that works with states may be run as often as you like.
```

## What you build

It is called `tidy`. You give it a file with the desired state, and it does the rest:

```mermaid
flowchart LR
  F["servers.toml<br/>how it should be"] --> P["plan.py<br/>check, fill in"]
  P --> R["run.py<br/>all servers at once"]
  R -->|"ssh: program + tasks"| A1["agent.py on web1"]
  R -->|"ssh"| A2["agent.py on web2"]
  A1 -->|"one line of JSON per task"| R
```

Ansible works in the same way: nothing is installed on the servers. A small Python program travels over SSH, does its work, reports, and is gone again. All that is needed over there is SSH and `python3`.

```cards
file | From lesson 24 | TOML, checked strictly before anything happens
terminal | From lesson 23 and 26 | `ssh`, exit codes, several servers
shield | From lesson 41 | Repeatable steps
key | From lesson 39 | Secrets, and what you do not show
```

:::tip[How to work]
Build the agent first, and try it out on your own computer, in a directory under `/tmp`. SSH comes last. It is the smallest part: 20 lines.
:::

:::caution
This tool changes files. For practising, only take paths under `/tmp`, a container or a virtual machine, and always run it with `--check` first.
:::

## Prerequisites

- [Servers, cloud and Kubernetes](/programming/python/26-servers-and-cloud/), [Other programs](/programming/python/23-other-programs/)
- [Files and paths](/programming/python/09-files-and-paths/), [Living with failure](/programming/python/41-failure/)
- [Regular expressions](/programming/python/56-regular-expressions/), for the search patterns

Make the package first. All commands on this page run in `~/python`, the directory above it:

```bash norun
cd ~/python
mkdir -p tidy
touch tidy/__init__.py
```

## Step 1: the agent

**The task:** a program in a single file, with the standard library only. It gets a list of tasks, and prints one JSON object per task. There are four kinds:

| Kind | Makes sure that |
| --- | --- |
| `file` | A file has this content and these rights, or does not exist |
| `directory` | A directory exists, with these rights |
| `line` | Exactly this line is in the file, in place of the one that fits a pattern |
| `command` | A command has run, unless a condition says that it is not necessary |

Each kind does the same three things: **look, compare, change.** And only if it is not running on trial.

```python title="tidy/agent.py"
"""Runs on the server. Only the standard library, and no other file of this project."""

import difflib
import json
import os
import re
import stat
import subprocess
import tempfile


def read(path):
    """Return the text of a file, or None if there is none."""
    try:
        with open(path, encoding="utf-8", newline="") as file:
            return file.read()
    except FileNotFoundError:
        return None


def mode_of(path):
    return stat.S_IMODE(os.stat(path).st_mode)


def replace(path, text, mode):
    """Exchange a file in one step, so nobody ever sees half of it. Keep owner and rights."""
    path = os.path.realpath(path)
    old = os.stat(path) if os.path.exists(path) else None
    number, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tidy-")
    try:
        with open(number, "w", encoding="utf-8", newline="") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(new, mode if mode is not None else stat.S_IMODE(old.st_mode) if old else 0o644)
        if old and (old.st_uid, old.st_gid) != (os.geteuid(), os.getegid()):
            os.chown(new, old.st_uid, old.st_gid)
        os.replace(new, path)
    except BaseException:
        os.unlink(new)
        raise


def lines_of(text):
    """Split only at the real line break. splitlines() also cuts at other characters, and would lose them."""
    return text.removesuffix("\n").split("\n") if text else []


def difference(path, old, new):
    lines = difflib.unified_diff(lines_of(old), lines_of(new), "before", "after", lineterm="", n=1)
    return [f"{path}:", *list(lines)[2:]]


def write_if_needed(path, old, new, mode, trial):
    """The core of two kinds. Return the differences: an empty list means that nothing was to be done."""
    changes = difference(path, old, new) if old != new else []
    if mode is not None and old is not None and mode_of(path) != mode:
        changes.append(f"mode {mode_of(path):04o} -> {mode:04o}")
    if changes and not trial:
        if old != new:
            replace(path, new, mode)
        else:
            os.chmod(path, mode)
    return changes


def do_file(task, trial):
    path, old = task["path"], read(task["path"])
    if task.get("state") == "absent":
        if not os.path.lexists(path):
            return []
        if not trial:
            os.unlink(path)
        return [f"{path}: removed"]
    return write_if_needed(path, old, task["content"], task.get("mode"), trial)


def do_directory(task, trial):
    path, mode = task["path"], task.get("mode")
    if not os.path.isdir(path):
        if not trial:
            os.makedirs(path)
            if mode is not None:
                os.chmod(path, mode)
        return [f"{path}: created"]
    if mode is not None and mode_of(path) != mode:
        before = mode_of(path)
        if not trial:
            os.chmod(path, mode)
        return [f"{path}: mode {before:04o} -> {mode:04o}"]
    return []


def do_line(task, trial):
    path, line, old = task["path"], task["line"], read(task["path"])
    lines = lines_of(old)
    fits = re.compile(task["match"]).search if "match" in task else lambda other: other == line
    places = [number for number, other in enumerate(lines) if fits(other)]
    if places:
        lines[places[0]] = line
        for number in reversed(places[1:]):
            del lines[number]
    else:
        lines.append(line)
    new = "\n".join(lines) + "\n"
    if old is not None and not old.endswith("\n") and new == old + "\n":
        new = old
    return write_if_needed(path, old, new, None, trial)


def do_command(task, trial):
    if "creates" in task and os.path.exists(task["creates"]):
        return []
    if "unless" in task and subprocess.run(task["unless"], shell=True, capture_output=True).returncode == 0:
        return []
    if not trial:
        done = subprocess.run(task["command"], shell=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if done.returncode:
            raise RuntimeError(f"exit code {done.returncode}: {(done.stderr or done.stdout).strip()[-300:]}")
    return [f"run: {task['command']}"]


KINDS = {"file": do_file, "directory": do_directory, "line": do_line, "command": do_command}


def work(tasks, handlers, trial):
    """Yield one result per task. Stop at the first failure, but run the handlers that are already due."""
    due, failed = [], False
    for task in tasks:
        try:
            changes = KINDS[task["kind"]](task, trial)
        except Exception as error:
            yield {"name": task["name"], "state": "failed", "error": f"{type(error).__name__}: {error}"}
            failed = True
            break
        if changes and task.get("notify") and task["notify"] not in due:
            due.append(task["notify"])
        yield {"name": task["name"], "state": "changed" if changes else "ok", "changes": changes}
    for handler in handlers:
        if handler["name"] in due:
            try:
                yield {"name": handler["name"], "state": "changed", "changes": do_command(handler, trial)}
            except Exception as error:
                yield {"name": handler["name"], "state": "failed", "error": str(error)}
                failed = True
    yield {"end": True, "failed": failed}


def main(order):
    for result in work(**order):
        print(json.dumps(result), flush=True)
```

Take your time for these:

- **`write_if_needed` compares before it writes.** If everything is right, the file is not touched, not even its time stamp. That matters: other programs react to changes.
- **`replace`** creates the new file in the **same directory**, since `os.replace` is only one step within the same file system. `realpath` makes sure that a symbolic link remains a link, and its target is changed.
- **`difflib.unified_diff`** compares two lists of lines, and writes the result in the form that you know from [Git](/programming/git/). `n=1` shows one unchanged line around each change, and `lineterm=""` adds no line breaks of its own. The first two lines are the names `before` and `after`, and `[2:]` cuts them off. A line such as `@@ -3,2 +3,2 @@` means: from line 3 on, 2 lines, before and afterwards.
- **`lines_of` instead of `splitlines()`.** This method also cuts at characters such as `\r`, a form feed, or a special line break from Word. When the lines are put together again, these characters would be gone, in the whole file, and the difference would not even show it.
- **`mode` is set before the exchange.** The other way round, a file with a password would be readable by everybody for a moment.
- **Handlers:** "restart the service, but only if its settings have changed, and only once at the end, even if three files have changed".
- **After a failure,** the tasks after it are not executed, but the handlers that are already due are. Otherwise, the settings would be new, the service would still be running with the old ones, and at the next run, nothing has changed any more, so nobody ever restarts it. (Ansible needs the option `--force-handlers` for this.)
- **One gap remains,** and you should know it: if the handler *itself* fails, or the connection breaks just before it, then the next run sees nothing but `ok`, and does not restart anything. Then do it by hand. A cure would be a small file, "handler due", which the agent writes before the change, and deletes only after the handler has succeeded.

Try it out, on trial and for real, and then once more:

```python title="try_agent.py"
from tidy.agent import work

tasks = [
    {"name": "shop directory", "kind": "directory", "path": "/tmp/shop", "mode": 0o755},
    {"name": "settings", "kind": "file", "path": "/tmp/shop/till.conf", "content": "branch = harbour\nmax_guests = 40\n", "notify": "restart till"},
    {"name": "more guests", "kind": "line", "path": "/tmp/shop/till.conf", "match": "^max_guests", "line": "max_guests = 60", "notify": "restart till"},
]
handlers = [{"name": "restart till", "command": "echo restarted >> /tmp/shop/log"}]
for title in ("first run", "second run"):
    print(title)
    for result in work(tasks, handlers, trial=False):
        print("  ", result)
```

```bash
rm -rf /tmp/shop
python3 try_agent.py
cat /tmp/shop/log
```

```text
first run
   {'name': 'shop directory', 'state': 'changed', 'changes': ['/tmp/shop: created']}
   {'name': 'settings', 'state': 'changed', 'changes': ['/tmp/shop/till.conf:', '@@ -0,0 +1,2 @@', '+branch = harbour', '+max_guests = 40']}
   {'name': 'more guests', 'state': 'changed', 'changes': ['/tmp/shop/till.conf:', '@@ -1,2 +1,2 @@', ' branch = harbour', '-max_guests = 40', '+max_guests = 60']}
   {'name': 'restart till', 'state': 'changed', 'changes': ['run: echo restarted >> /tmp/shop/log']}
   {'end': True, 'failed': False}
second run
   {'name': 'shop directory', 'state': 'ok', 'changes': []}
   {'name': 'settings', 'state': 'changed', 'changes': ['/tmp/shop/till.conf:', '@@ -1,2 +1,2 @@', ' branch = harbour', '-max_guests = 60', '+max_guests = 40']}
   {'name': 'more guests', 'state': 'changed', 'changes': ['/tmp/shop/till.conf:', '@@ -1,2 +1,2 @@', ' branch = harbour', '-max_guests = 40', '+max_guests = 60']}
   {'name': 'restart till', 'state': 'changed', 'changes': ['run: echo restarted >> /tmp/shop/log']}
   {'end': True, 'failed': False}
restarted
restarted
```

And? Look at the second run. **It has changed something!** `settings` writes 40, `more guests` writes 60, and at the next run, everything starts again. Two tasks are fighting for the same line. Each on its own is repeatable, together they are not.

This happens in real life too, with two teams. The sign is always the same: a tool that reports "changed" at every run. The rule: **one owner per file.** Either the whole file, or single lines.

## Step 2: the plan

**The task:** `load(text, directory)` reads the settings, and returns finished tasks for each server. **All** mistakes must be found here, on your computer, before the first server has been touched. Half a change on 40 servers because of a typing mistake in line 90 is not a good day.

```bash
cat > servers.toml <<'END'
[vars]
max_guests = 60

[hosts.web1]
groups = ["web"]
vars = { branch = "station", room = "/tmp/web1" }

[hosts.web2]
groups = ["web"]
vars = { branch = "harbour", room = "/tmp/web2", max_guests = 25 }

[[task]]
name = "directory of the till"
hosts = ["web"]
kind = "directory"
path = "{{ room }}/till"
mode = "0750"

[[task]]
name = "settings of the till"
hosts = ["web"]
kind = "file"
path = "{{ room }}/till/till.conf"
source = "till.conf"
mode = "0640"
notify = "restart till"

[[task]]
name = "help desk"
hosts = ["web2"]
kind = "line"
path = "{{ room }}/till/contacts"
match = "^help:"
line = "help: lena"

[[handler]]
name = "restart till"
command = "echo restarted at $(date +%H:%M) >> {{ room }}/till/log"
END
cat > till.conf <<'END'
# managed by tidy, changes here will be overwritten
branch = {{ branch }}
max_guests = {{ max_guests }}
END
```

`{{ name }}` is replaced by a value. It first looks at the server, then at the `[vars]` for all of them. An unknown name is an error, and not an empty text: `rm -rf {{ rooom }}/old` would otherwise become `rm -rf /old`.

```python title="tidy/plan.py"
"""Read the settings, check everything, and produce the finished tasks for each server."""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

FIELDS = {  # kind: (required, optional)
    "file": ({"path"}, {"content", "source", "mode", "state"}),
    "directory": ({"path"}, {"mode"}),
    "line": ({"path", "line"}, {"match"}),
    "command": ({"command"}, {"creates", "unless"}),
}
COMMON = {"name", "kind", "hosts", "notify", "secret"}
TEXTS = ("name", "path", "content", "source", "line", "match", "command", "creates", "unless", "notify")
VALUE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class PlanError(Exception):
    """The settings are wrong. The text contains one problem per line."""


@dataclass
class Host:
    name: str
    address: str
    tasks: list = field(default_factory=list)
    handlers: list = field(default_factory=list)
    secret: set = field(default_factory=set)


def fill(value, variables):
    """Replace {{ name }}. Only texts contain any."""
    if not isinstance(value, str):
        return value

    def one(found):
        if found[1] not in variables:
            raise KeyError(found[1])
        return str(variables[found[1]])

    return VALUE.sub(one, value)


def wrong_types(entry):
    """Yield a problem for each field that should be a text, and is none."""
    yield from (f"{key!r} must be a text" for key in TEXTS if key in entry and not isinstance(entry[key], str))


def problems_of(task, handlers):
    """Yield what is wrong with a task, no matter for which server."""
    kind = task.get("kind")
    if kind not in FIELDS:
        yield f"unknown kind {kind!r}, there are {', '.join(FIELDS)}"
        return
    if wrong := list(wrong_types(task)):
        yield from wrong
        return
    required, optional = FIELDS[kind]
    yield from (f"{key!r} is missing" for key in sorted(required - task.keys()))
    yield from (f"unknown field {key!r}" for key in sorted(task.keys() - required - optional - COMMON))
    if not isinstance(task.get("hosts"), list) or not task["hosts"]:
        yield "'hosts' must be a list of servers and groups"
    if "mode" in task and not (isinstance(task["mode"], str) and re.fullmatch("0?[0-7]{3}", task["mode"])):
        yield f"mode {task['mode']!r} is not a text such as \"0644\""
    if kind == "file" and task.get("state", "present") not in ("present", "absent"):
        yield f"unknown state {task['state']!r}"
    if kind == "file" and task.get("state") != "absent" and ("content" in task) == ("source" in task):
        yield "either 'content' or 'source' is needed"
    if "notify" in task and task["notify"] not in handlers:
        yield f"there is no handler {task['notify']!r}"
    if "match" in task:
        try:
            found = re.search(task["match"], task.get("line", ""))
        except re.error as error:
            yield f"match is not a pattern: {error}"
        else:
            if not found and "{{" not in task["match"] + task.get("line", ""):
                yield "match does not fit the line itself, so each run would add one more"


def load(text, directory="."):
    """Return a list of Host, or raise PlanError with all problems."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise PlanError(f"not valid TOML: {error}") from None
    problems = [f"unknown section {key!r}" for key in sorted(data.keys() - {"vars", "hosts", "task", "handler"})]
    hosts, groups, variables = {}, {}, {}
    for name, entry in data.get("hosts", {}).items():
        hosts[name] = Host(name, entry.get("address", name))
        variables[name] = {"host": name} | data.get("vars", {}) | entry.get("vars", {})
        for group in entry.get("groups", []):
            groups.setdefault(group, []).append(name)
    handlers = {}
    for number, one in enumerate(data.get("handler", []), 1):
        title = f"handler {one.get('name', number)!r}"
        problems += [f"{title}: {problem}" for problem in wrong_types(one)]
        problems += [f"{title}: {key!r} is missing" for key in ("name", "command") if key not in one]
        problems += [f"{title}: unknown field {key!r}" for key in sorted(one.keys() - {"name", "command", "creates", "unless"})]
        if isinstance(one.get("name"), str):
            handlers[one["name"]] = one

    def finish(entry, host, title):
        """Fill in the values of one server."""
        try:
            done = {key: fill(value, variables[host]) for key, value in entry.items() if key not in ("hosts", "source", "secret")}
            if "source" in entry:
                done["content"] = fill(Path(directory, entry["source"]).read_text(encoding="utf-8"), variables[host])
            if "mode" in entry:
                done["mode"] = int(entry["mode"], 8)
            return done
        except KeyError as error:
            problems.append(f"{title}: {error} is not known for {host}")
        except (OSError, UnicodeDecodeError) as error:
            problems.append(f"{title}: {error}")

    for number, task in enumerate(data.get("task", []), 1):
        title = f"task {task.get('name', number)!r}"
        found = [f"{title}: {problem}" for problem in problems_of(task, handlers)]
        if "name" not in task:
            found.append(f"{title}: 'name' is missing")
        chosen = []
        for name in task["hosts"] if isinstance(task.get("hosts"), list) else []:
            members = list(hosts) if name == "all" else groups.get(name) or ([name] if name in hosts else [])
            if not members:
                found.append(f"{title}: there is no server or group {name!r}")
            chosen += members
        if found:
            problems += found
            continue
        for name in dict.fromkeys(chosen):
            hosts[name].tasks.append(finish(task, name, title))
            if task.get("secret"):
                hosts[name].secret.add(task["name"])
    for title, handler in handlers.items():
        for name, host in hosts.items():
            if any(task and task.get("notify") == title for task in host.tasks):
                host.handlers.append(finish(handler, name, f"handler {title!r}"))
    if not hosts:
        problems.append("there is no server under [hosts]")
    if problems:
        raise PlanError("\n".join(dict.fromkeys(problems)))
    return list(hosts.values())
```

**`VALUE.sub(one, value)`** calls the function `one` for each place that fits the pattern, and puts in what it returns. `found[1]` is what stood in the first pair of brackets, so the name between `{{` and `}}`.

**Why `mode = "0640"` as a text?** The number `640` in TOML is six hundred and forty, and `0o640` would be right, but nobody writes that. This exact mistake is a classic in Ansible: `mode: 644` without quotation marks gives files with quite strange rights. So numbers are refused.

```bash
cat > wrong.toml <<'END'
[hosts.web1]
[[task]]
name = "settings"
hosts = ["web", "web1"]
kind = "file"
path = "/etc/{{ product }}.conf"
content = "x"
mode = 644
[[task]]
name = "clean up"
hosts = ["web1"]
kind = "comand"
END
python3 -c '
from tidy.plan import load
from pathlib import Path
load(Path("wrong.toml").read_text())' 2>&1 | grep -v '^ \|Traceback'
```

```text
tidy.plan.PlanError: task 'settings': mode 644 is not a text such as "0644"
task 'settings': there is no server or group 'web'
task 'clean up': unknown kind 'comand', there are file, directory, line, command
```

There is a fourth mistake in the file: nobody knows `{{ product }}`. It is only reported at the next run, since the values are filled in once a task itself is right.

## Step 3: over the wire

**The task:** send the agent and the tasks to all servers at the same time, and collect the answers.

How does a program get onto a server without copying it there? `python3 -` reads its program from the standard input. So you send the text of `agent.py`, and one line at the end that starts it with the tasks:

```python title="tidy/run.py"
"""Send the agent to the servers, and collect its answers."""

import json
import shlex
import subprocess
from concurrent.futures import ThreadPoolExecutor
from importlib.resources import files

SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "ServerAliveInterval=10"]


def run_host(host, trial, ssh_options=(), limit=600):
    """Return (host, results, problem)."""
    order = json.dumps({"tasks": host.tasks, "handlers": host.handlers, "trial": trial})
    program = f"{files(__package__).joinpath('agent.py').read_text()}\nmain(json.loads({order!a}))\n"
    if host.address == "local":
        command = ["python3", "-"]
    else:
        command = [*SSH, *ssh_options, "--", host.address, "python3 -"]
    try:
        done = subprocess.run(command, input=program, capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return host, [], f"not finished within {limit} s"
    except OSError as error:
        return host, [], str(error)
    results = []
    for line in done.stdout.splitlines():
        try:
            results.append(json.loads(line))
        except ValueError:
            return host, results, f"strange answer: {line[:80]!r}"
    if not results or "end" not in results[-1]:
        reason = done.stderr.strip().splitlines()[-1:] or [f"exit code {done.returncode}"]
        return host, results, f"broke off: {reason[0]}"
    return host, results[:-1], None


def run_all(hosts, trial, ssh_options="", at_once=20):
    """Yield the results in the order of the servers. All of them work at the same time."""
    options = shlex.split(ssh_options)
    with ThreadPoolExecutor(at_once) as pool:
        yield from pool.map(lambda host: run_host(host, trial, options), hosts)
```

- **`pool.map`** gives the results in the order of the servers, so that two runs can be compared easily. The price: if the first server hangs, you see nothing of the others until it is ready. If you prefer to see whoever is finished first, use `as_completed`, as in [project 1](/programming/python/49-project-log-report/).
- **`!a`** in an f-string means `ascii(...)`: a text with quotation marks, in which everything unusual is replaced by `\u...`. So no content, however strange, can break out of the program. It is [not put together as shell text](/programming/python/39-security/) anywhere.
- **`{"end": True}`** is the last line. If it is missing, the connection broke off, and you know that you know nothing about the rest. Without it, "three tasks good" would look like success, although there were five.
- **`-T`**: no terminal. **`BatchMode=yes`**: never wait for a password that nobody types in.
- **The program is not visible in `ps`** on the server, as it comes over the standard input. With arguments on the command line, everybody could read the secrets in it.

## Step 4: the command

```python title="tidy/__main__.py"
"""python3 -m tidy servers.toml --check"""

import argparse
import sys
from pathlib import Path

from .plan import PlanError, load
from .run import run_all


def show(host, results, problem):
    """Print the results of one server, and return the numbers."""
    numbers = dict.fromkeys(("ok", "changed", "failed"), 0)
    for result in results:
        numbers[result["state"]] += 1
        if result["state"] != "ok":
            print(f"{host.name:<8} {result['state']:<8} {result['name']}")
        secret = result["name"] in host.secret
        for line in result.get("changes", []):
            print(f"         | {'(secret)' if secret else line}")
            if secret:
                break
        if "error" in result:
            print(f"         ! {'(secret)' if secret else result['error']}")
    if problem:
        numbers["failed"] += 1
        print(f"{host.name:<8} failed   {problem}")
    return numbers


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tidy", description="Bring servers into the described state.")
    parser.add_argument("config", type=Path, metavar="FILE")
    parser.add_argument("--check", action="store_true", help="only show what would be changed")
    parser.add_argument("--limit", metavar="NAMES", help="only these servers, separated by commas")
    parser.add_argument("--ssh-options", default="", metavar="TEXT", help='for example "-F my_ssh_config"')
    args = parser.parse_args(argv)
    try:
        hosts = load(args.config.read_text(encoding="utf-8"), args.config.parent)
        if args.limit:
            wanted = set(args.limit.split(","))
            if unknown := wanted - {host.name for host in hosts}:
                raise PlanError(f"--limit: there is no server {', '.join(sorted(unknown))}")
            hosts = [host for host in hosts if host.name in wanted]
    except (OSError, UnicodeDecodeError, PlanError) as error:
        print(f"tidy: {error}", file=sys.stderr)
        return 2

    table = {}
    for host, results, problem in run_all([host for host in hosts if host.tasks], args.check, args.ssh_options):
        table[host.name] = show(host, results, problem)
    print()
    for name, numbers in table.items():
        print(f"{name:<8} " + "  ".join(f"{word}: {count}" for word, count in numbers.items()))
    if args.check:
        print("this was only a trial, nothing has been changed")
    return 1 if any(numbers["failed"] for numbers in table.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
```

Only what is **not** as it should be is shown. With 40 servers and 200 tasks, you would otherwise not see the one line that matters.

## Step 5: against real servers

To try it, you need two machines with SSH. Virtual machines or containers are best. Here, for simplicity, it is one computer that appears under two names, with an SSH server of its own on port 18057. That is why each server has its own `room` in the settings.

For this, the SSH **server** must be installed. On Ubuntu: `sudo apt install openssh-server`. If you do not want that, leave out this step, and write `address = "local"` under `[hosts.web1]` and `[hosts.web2]`. Then `run.py` starts the agent on your own computer, without SSH.

The options of `sshd`: `-f /dev/null` means no settings file. `-h` is the key with which the server identifies itself, and `-p` the port. `AuthorizedKeysFile` says who may come in: only the owner of our new key. `StrictModes=no` switches off the check of the rights of your home directory, only for this experiment. And into `PidFile`, it writes its process number, so that we can end it later.

```bash
rm -rf /tmp/web1 /tmp/web2
ssh-keygen -q -t ed25519 -N '' -f key; ssh-keygen -q -t ed25519 -N '' -f hostkey
/usr/sbin/sshd -f /dev/null -h $PWD/hostkey -p 18057 -o ListenAddress=127.0.0.1 -o StrictModes=no \
  -o AuthorizedKeysFile=$PWD/key.pub -o PidFile=$PWD/sshd.pid
cat > ssh_config <<END
Host web1 web2
  HostName 127.0.0.1
  Port 18057
  User $(id -un)
  IdentityFile $PWD/key
  UserKnownHostsFile $PWD/known_hosts
  StrictHostKeyChecking accept-new
  LogLevel ERROR
END
ssh -F ssh_config web1 'echo connected'
ssh -F ssh_config web2 'echo connected'
echo "=== trial"; python3 -m tidy servers.toml --ssh-options "-F ssh_config" --check --limit web2
echo "=== for real"; python3 -m tidy servers.toml --ssh-options "-F ssh_config"
echo "=== again"; python3 -m tidy servers.toml --ssh-options "-F ssh_config"; echo "exit code $?"
```

```text
connected
connected
=== trial
web2     changed  directory of the till
         | /tmp/web2/till: created
web2     changed  settings of the till
         | /tmp/web2/till/till.conf:
         | @@ -0,0 +1,3 @@
         | +# managed by tidy, changes here will be overwritten
         | +branch = harbour
         | +max_guests = 25
web2     changed  help desk
         | /tmp/web2/till/contacts:
         | @@ -0,0 +1 @@
         | +help: lena
web2     changed  restart till
         | run: echo restarted at $(date +%H:%M) >> /tmp/web2/till/log

web2     ok: 0  changed: 4  failed: 0
this was only a trial, nothing has been changed
=== for real
web1     changed  directory of the till
         | /tmp/web1/till: created
web1     changed  settings of the till
         | /tmp/web1/till/till.conf:
         | @@ -0,0 +1,3 @@
         | +# managed by tidy, changes here will be overwritten
         | +branch = station
         | +max_guests = 60
web1     changed  restart till
         | run: echo restarted at $(date +%H:%M) >> /tmp/web1/till/log
web2     changed  directory of the till
         | /tmp/web2/till: created
web2     changed  settings of the till
         | /tmp/web2/till/till.conf:
         | @@ -0,0 +1,3 @@
         | +# managed by tidy, changes here will be overwritten
         | +branch = harbour
         | +max_guests = 25
web2     changed  help desk
         | /tmp/web2/till/contacts:
         | @@ -0,0 +1 @@
         | +help: lena
web2     changed  restart till
         | run: echo restarted at $(date +%H:%M) >> /tmp/web2/till/log

web1     ok: 0  changed: 3  failed: 0
web2     ok: 0  changed: 4  failed: 0
=== again

web1     ok: 2  changed: 0  failed: 0
web2     ok: 3  changed: 0  failed: 0
exit code 0
```

**The run "again" is the most important one.** Not a single `changed`. This is the test that every tool of this kind must pass, and you should do it with each new task.

One thing about the trial: the first task has not really created the directory. So a later task that *looks into* it, for example a `command` with `unless`, can report something else than it will in reality. A trial is a good forecast, not a promise. Ansible and Terraform have the same limit.

And now somebody changes something by hand, and one server is not reachable:

```bash
sed -i 's/60/600/' /tmp/web1/till/till.conf
chmod 666 /tmp/web1/till/till.conf
cat >> servers.toml <<'END'

[hosts.web3]
address = "web3.invalid"
groups = ["web"]
vars = { branch = "market", room = "/tmp/web3" }
END
python3 -m tidy servers.toml --ssh-options "-F ssh_config"; echo "exit code $?"
kill $(cat sshd.pid)
```

```text
web1     changed  settings of the till
         | /tmp/web1/till/till.conf:
         | @@ -2,2 +2,2 @@
         |  branch = station
         | -max_guests = 600
         | +max_guests = 60
         | mode 0666 -> 0640
web1     changed  restart till
         | run: echo restarted at $(date +%H:%M) >> /tmp/web1/till/log
web3     failed   broke off: ssh: Could not resolve hostname web3.invalid: Name or service not known

web1     ok: 1  changed: 2  failed: 0
web2     ok: 3  changed: 0  failed: 0
web3     ok: 0  changed: 0  failed: 1
exit code 1
```

The change by hand (this is called *drift*) has been found, shown and corrected, and web3 has not held up the others. If you run `--check` every night and get an alarm at `changed`, you know the next morning who has been working by hand.

## Step 6: check it

```bash norun
python3 ~/learn/labs/programming/python/54-project-configuration-tool/check.py ~/python/tidy
```

Expected: `9 of 9 correct`. The check does not need an SSH server. It puts a pretended `ssh` into the `PATH`, which executes everything locally, writes down how it was called, and is sometimes "broken". It expects:

| What | Exactly |
| --- | --- |
| `python3 -m tidy FILE [--check] [--limit NAMES] [--ssh-options TEXT]` | Settings as in `servers.toml` |
| Output | The word `changed` or `failed` in the line with the name of the task, and at the end one line per server such as `web1  ok: 2  changed: 1  failed: 0` |
| Second run | Nothing `changed`, no file touched |
| `--check` | Changes nothing at all |
| Wrong settings | All problems, exit code 2, no server contacted |
| A task fails | The rest of this server is skipped, due handlers run, exit code 1 |
| `secret = true` | Neither content nor differences in the output |
| Content | Any text, also with quotation marks, line breaks and `${...}` |

## Extend it

1. **Kinds `package` and `service`,** with `apt-get` and `systemctl`. How do you find out what is installed?
2. **As root:** `sudo -n python3 -` instead of `python3 -`. What must be in the settings of `sudo`?
3. **In waves:** first one server, then five, then the rest. Stop if something fails.
4. **A summary by change:** "the same change on 38 servers" instead of 38 times the same text.

<details>
<summary>Hints</summary>

1. `dpkg-query -W -f '${Status} ${Version}' nginx`, and `systemctl is-active`, `systemctl is-enabled`. Install all packages in a single call, since `apt-get` locks.
2. `sudo -n` fails instead of asking. A rule for `python3 -` means: this user may do everything as root. So protect the key as you would protect the root password.
3. Split the list, call `run_all` for each part, check `failed` after each one. This is `serial` in Ansible.
4. A dictionary from `tuple(changes)` to a list of servers.

</details>

## Break-fix scenario

Time limit: 20 minutes. In the lab directory is `broken.py`, with Sam's version of `line`. It works on a file in a temporary directory.

```bash norun
python3 broken.py
```

**What Lena reports:** "It reports `changed` at every single run. And since yesterday, everybody has been able to read the file with the password."

The right output:

```text title="Example run"
run 1: changed
run 2: ok
run 3: ok
max_guests = 60
password = tea
rights: 600
```

<details>
<summary>Solution</summary>

1. The pattern `^max_guests=` does not fit the line that the function itself writes: `max_guests = 60`, with spaces. So at each run, it finds nothing, and appends one more. The pattern must fit both the old and the **new** line: `^max_guests\s*=`. A good tool checks this itself, as our `plan.py` does: if `match` does not fit `line`, refuse.
2. A new file gets the usual rights, 644, and then takes the place of the old one. Take the rights over before `os.replace`: `shutil.copymode(path, new)`. But even then, everybody can read the password in the new file for a moment. So create it with narrow rights **before** anything is in it: `new.touch(mode=0o600)`, then write, then `copymode`, then `os.replace`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 7 of 8 before you go on.

```quiz
? What describes a state, not an action?
- "Append this line"
+ "This line is in the file exactly once"
- "Restart the service"
! A state can be demanded as often as you like.

? What should the second run of such a tool report?
- The same as the first one
+ Nothing has changed
- An error
! If not, two tasks are fighting, or one is not repeatable.

? How does the agent get to the server?
- It must be installed there beforehand
+ As text through SSH to the standard input of `python3 -`
- With `scp` to `/tmp`
! Nothing remains there.

? Why is there a last line `{"end": true}`?
+ If it is missing, the connection broke off, and the rest is unknown
- JSON demands it
- So that SSH ends
! Otherwise, half a result would look like a whole one.

? When does a handler run?
- After every task
+ Once at the end, if a task that names it has changed something
- At every run
! Three changed files, one restart.

? Which option of `ssh` prevents it from asking for a password? `-o ____=yes`
= BatchMode
! A program cannot type.

? Why is a variable that does not exist an error?
- Because of the speed
+ An empty text in its place could be dangerous
- TOML demands it
! `rm -rf {{ typo }}/old` becomes `rm -rf /old`.

? What is drift?
- A slow network
+ The real state moves away from the described one, for example by changes by hand
- A clock that is wrong
! A nightly `--check` finds it.
```

## Oral questions

1. *What does idempotent mean, and how do you achieve it?* Strong answer: state instead of action, look, compare, change, second run, one owner per file. ([Step 1](#step-1-the-agent))
2. *How does Ansible work, technically?* Strong answer: SSH, Python program over the wire, JSON back, no agent installed, handlers, trial. ([What you build](#what-you-build), [Step 3](#step-3-over-the-wire))
3. *How do you change a file safely?* Strong answer: new file in the same directory, rights first, fsync, replace, link, owner. ([Step 1](#step-1-the-agent))
4. *How do you bring a change to 200 servers without a catastrophe?* Strong answer: check beforehand, trial, one first, in waves, stop at failures, way back in Git. ([Extend it](#extend-it))

## Primary sources

- [Ansible: developing modules](https://docs.ansible.com/ansible/latest/dev_guide/developing_modules_general.html)
- [Ansible: check mode](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html)
- [ssh(1)](https://man.openbsd.org/ssh)
- [rename(2)](https://man7.org/linux/man-pages/man2/rename.2.html)

```next
web4 was ready in 40 seconds. Sam has framed the old note with the 2,000 commands. It hangs next to the coffee machine.
Seven machines, all the same, all in order. At this moment. Who is looking at them at three in the morning? And who decides whether it is worth waking somebody up?
/programming/python/55-project-monitoring-system/ | Project: monitoring system
```
