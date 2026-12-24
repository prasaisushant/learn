---
title: Running other programs
description: Start other programs from Python with subprocess. Output, exit codes, timeouts, pipes, whole process groups, and why shell=True is dangerous.
sidebar:
  label: Running other programs
  order: 23
---

*Tested with Python 3.14.6 on Linux. Time: about 60 minutes with the lab.*

```story
A guest may give a playlist a name. The program of the café then calls `mkdir` with this name.
On Friday, somebody calls the playlist `summer; rm -r ~`.
The program does exactly what it was told.
```

```guess
? Python should call `mkdir` with a name that a guest has typed. Which way is safe?
- `os.system("mkdir " + name)`
- `subprocess.run(f"mkdir '{name}'", shell=True)`
+ `subprocess.run(["mkdir", "--", name])`
! In a list, each entry is exactly one argument, whatever signs are in it. In a text, a shell looks for `;`, `'` and `$` first.
```

## The basics first

### Hire somebody

You do not have to bake each cake yourself. You can call the bakery: say what you want, wait, and look at what arrives. In the same way, Python can start another program:

```python title="hire.py"
import subprocess

result = subprocess.run(["ls", "-l", "/etc/hostname"], capture_output=True, text=True)

print("code:  ", result.returncode)
print("output:", result.stdout)
```

```text title="Example run"
code:   0
output: -rw-r--r-- 1 root root 6 Dec 24 08:01 /etc/hostname

```

1. The command is a **list**: first the program, then each argument as an entry of its own.
2. `run` starts it and **waits** until it has ended.
3. `capture_output=True` collects what it writes. Without it, the output goes directly to your terminal.
4. `text=True` gives you text. Without it, you get bytes.
5. `returncode` is the exit code. You know from the last page: 0 is good. A **negative** number means that the program was ended by a signal: `-15` for `SIGTERM`, `-9` for `SIGKILL`. With -9 that you did not send yourself, think of the kernel, which was running out of memory. (A shell shows the same as 143 and 137, so 128 plus the number.)

### When it does not work

```python title="fails.py"
import subprocess

result = subprocess.run(["ls", "/no/such/place"], capture_output=True, text=True)
print("code:", result.returncode)
print("error:", result.stderr)
print("... and the program goes on")
```

```text
code: 2
error: ls: cannot access '/no/such/place': No such file or directory

... and the program goes on
```

**Python does not complain.** For Python, everything has worked: the other program was started, and it has ended. If you do not look at the code, you do not notice anything. This is the most common mistake on this page. The cure is one word, `check=True`:

```python title="checked.py"
import subprocess

try:
    subprocess.run(["ls", "/no/such/place"], capture_output=True, text=True, check=True)
except subprocess.CalledProcessError as error:
    print("code:", error.returncode)
    print("said:", error.stderr.strip())
```

```text
code: 2
said: ls: cannot access '/no/such/place': No such file or directory
```

Now a code other than 0 becomes an exception, and errors cannot be overlooked. **Make `check=True` a habit.** Leave it out only if you look at the code yourself.

```scene
title Python hires, waits, and checks
p person 0,0.7 "Python" "your program"
k gear 50,0.7 "kernel" "starts it"
c box 100,0.7 "ls" "a new process"
step `run` asks the kernel for a new process, with this list of arguments. | p>k "ls, -l" blue | hi p
step The kernel starts it. From now on, there are two processes. | k>c "start" blue | hi c
step Python waits, and collects what the other one writes. | c>p "stdout, stderr" orange | hi p
step The other one ends. The kernel tells Python its exit code. | c>k "exit" gray ; k>p "code 2" red | hi p
step With `check=True`, a 2 becomes an exception. | | hi p
```

:::tip[First visit?]
Learn one line by heart: `subprocess.run([...], capture_output=True, text=True, check=True, timeout=60)`. It is right in 9 of 10 cases. The part about the shell explains why the brackets matter. Pipes and process groups are for special cases.
:::

## Why this matters

A backup program called `pg_dump` and packed its output. For three months, `pg_dump` had ended with an error, because the password had changed. Nobody had looked at the exit code. The files were there every night, each with 20 bytes: an empty, but correctly packed nothing. They noticed it on the day of the restore.

One `check=True` would have raised the alarm on the first night.

## Objectives

After this page you can:

- start a program, hand over arguments and input, and read its output
- make sure that an error is never overlooked
- stop a program that takes too long, with all its children
- explain why `shell=True` is dangerous, and what to use instead
- read the output line by line while the program is still running
- connect programs, and control environment and directory
- decide when not to call another program

## Prerequisites

- [Command-line tools](/programming/python/22-command-line-tools/): exit codes, the three exits
- [Errors](/programming/python/10-errors/), [Files](/programming/python/09-files-and-paths/)
- Processes and signals from the Linux pages

## Mental model

```mermaid
flowchart LR
  I["input="] -->|stdin| C["the other process"]
  C -->|stdout| O["result.stdout"]
  C -->|stderr| E["result.stderr"]
  C -->|exit code| R["result.returncode"]
```

The other program is a closed box with one entrance and three exits. It shares **nothing** with you: no variables, no memory. It gets a copy of your environment variables and starts in your current directory.

## In depth

### All important arguments of `run`

| Argument | Effect |
| --- | --- |
| `capture_output=True` | Collect stdout and stderr |
| `text=True` | Text instead of bytes. With `encoding="utf-8"`, you say which one |
| `check=True` | An exit code other than 0 raises `CalledProcessError` |
| `timeout=60` | After this many seconds, it is killed, and `TimeoutExpired` is raised |
| `input="..."` | Written to its standard input |
| `cwd="/srv"` | Start in this directory |
| `env={...}` | These environment variables, **instead of** yours |
| `stdout=file` | Write directly into an open file |
| `stderr=subprocess.STDOUT` | Mix the errors into the output |
| `stdout=subprocess.PIPE` | Lay a pipe from its output to your program. `capture_output=True` does this for both outputs. With `Popen`, you read it through `process.stdout` |
| `stdout=subprocess.DEVNULL` | Throw it away |
| `start_new_session=True` | A process group of its own, see below |
| `user="backup"`, `group=...` | Start it as another user. Only root may do that |

The other program gets only the three standard connections. Your other open files and sockets are not passed on. (If one should be, there is `pass_fds`.) In older code, you will see `preexec_fn`, a function that runs shortly before the start. It can hang if your program has threads, so use the arguments above instead.

For one additional variable, copy the environment and add to it: `env=os.environ | {"PGPASSFILE": "/run/secret"}`. If you hand over only `{"X": "1"}`, there is no `PATH` any more, and many programs fail in a strange way.

If the program does not exist at all, you get a `FileNotFoundError`. `shutil.which("pg_dump")` tells you beforehand: it gives the path or `None`.

### Why no shell?

```python title="shell.py"
import subprocess

name = "summer; echo YOU HAVE BEEN HACKED"

print("with a shell:")
subprocess.run(f"echo {name}", shell=True)

print("with a list:")
subprocess.run(["echo", name])
```

```text
with a shell:
summer
YOU HAVE BEEN HACKED
with a list:
summer; echo YOU HAVE BEEN HACKED
```

With `shell=True`, Python does not start `echo`, but `/bin/sh`, and hands it the complete text. The shell does what a shell does: it looks for `;`, `|`, `$( )`, `*` and quotation marks. The guest's text becomes **part of your program**. This is called *command injection*, and it is one of the oldest and most serious security holes.

With a list, no shell is involved. The kernel receives the arguments one by one. A `;` is just a character.

| In the shell | In Python |
| --- | --- |
| `*.txt` | `Path(".").glob("*.txt")` |
| `~`, `$HOME` | `Path.home()`, `os.environ["HOME"]` |
| `> file` | `stdout=file` |
| `2>&1` | `stderr=subprocess.STDOUT` |
| `cd /srv && ls` | `cwd="/srv"` |
| `VAR=1 command` | `env=os.environ \| {"VAR": "1"}` |
| `a \| b` | See below, or do the work of `b` in Python |

There is a second, smaller trap, even with a list. If the name begins with a dash, such as `-rf`, the program takes it for an option. The `--` before it says: "from here on, only names." Most programs understand it.

In old programs, you will find `os.system("command")`. It starts a shell in the same way, prints directly to the terminal, knows no timeout, and gives you only a number. Replace it with `run`.

If you really need a shell, for a **fixed** text of your own, that is allowed. Then it is `/bin/sh`, and on Ubuntu this is not Bash. `[[ ]]` and `file{1..3}` do not work there. If foreign text must go into it, `shlex.quote(text)` makes it harmless for `sh`. And `shlex.split("ls -l 'my file'")` cuts a line into a list, as the shell would do it. **Never put a secret into the arguments:** everybody can read them with `ps`. Use `input`, a file, or `env`.

### Too long: timeouts

```python title="slow.py"
import subprocess
import time

start = time.monotonic()
try:
    subprocess.run(["sleep", "30"], timeout=0.5)
except subprocess.TimeoutExpired as error:
    print(error)
print(f"after {time.monotonic() - start:.1f} seconds")
```

```text
Command '['sleep', '30']' timed out after 0.5 seconds
after 0.5 seconds
```

Without `timeout`, your program waits as long as the other one, so perhaps forever. Everything that touches a network needs one.

There is a trap: `run` kills **only the program that it started itself**. If this one has started others, for example a script that calls `sleep`, they live on, without a parent, and nobody knows about them:

```python title="group.py"
import os
import signal
import subprocess


def run_group(command, timeout):
    """Run a command. After the timeout, end it with all its children."""
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
    )
    try:
        out, err = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, out, err)


def still_running():
    """Return how many processes 'sleep 33' there are."""
    result = subprocess.run(["pgrep", "-c", "-f", "^sleep 33$"], capture_output=True, text=True)
    return int(result.stdout)


COMMAND = ["sh", "-c", "sleep 33; echo done"]

try:
    subprocess.run(COMMAND, capture_output=True, timeout=0.5)
except subprocess.TimeoutExpired:
    print("after run:      ", still_running())
subprocess.run(["pkill", "-f", "^sleep 33$"])

try:
    run_group(COMMAND, timeout=0.5)
except subprocess.TimeoutExpired:
    print("after run_group:", still_running())
```

```text
after run:       1
after run_group: 0
```

1. `Popen` is the general tool below `run`: it starts the program and returns **at once**. You decide when to wait.
2. `start_new_session=True` puts the new process at the head of a group of its own. All its children belong to this group.
3. `communicate` sends input, collects both outputs, and waits.
4. `os.killpg` sends a signal to the **whole group**: first politely, `SIGTERM`. Then it waits at most two seconds for the program itself, and sends `SIGKILL`, which nobody can ignore. This second signal is always sent, because a grandchild may have ignored the first one. If nobody is left in the group, there is a `ProcessLookupError`, and that is good news.
5. `CompletedProcess` is the kind of object that `run` also gives back. So whoever calls `run_group` sees no difference.
6. `sh -c TEXT` lets a shell run the text. It stands here for a script: the shell is our child, and `sleep` is **its** child. The text is fixed and our own, so this is allowed.
7. `pgrep -c -f` counts the processes whose command line fits (`^` and `$` mean the beginning and the end), and `pkill` ends them. After `run`, the `sleep` was still there.

While a process from `Popen` is running, `process.poll()` gives `None`, and later the exit code. It does not wait. And every child must be collected once, with `wait`, `poll` or `communicate`. Otherwise it stays in the table of the kernel as a *zombie*. A program that starts many others can collect any of them with `os.waitpid(-1, 0)`.

### Read while it is running

`run` gives you everything at the end. For a program that runs for an hour, you want to see its lines at once:

```python title="follow.py"
import subprocess
import sys

CHILD = "import time\nfor n in (1, 2, 3):\n    print('step', n, flush=True)\n    time.sleep(0.1)"

command = [sys.executable, "-c", CHILD]
with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process:
    for line in process.stdout:
        print("it says:", line.rstrip())
print("code:", process.returncode)
```

```text
it says: step 1
it says: step 2
it says: step 3
code: 0
```

`process.stdout` is like an open file. As a context manager, `Popen` waits at the end. (`sys.executable` is the path of the Python that is running just now. So the child runs in the same environment.)

**Why do lines sometimes come only at the end, all at once?** Many programs collect their output if it does not go to a terminal, until a block of some kilobytes is full (128 in Python 3.14). That is called buffering, and it happens in the **other** program. In Python, `flush=True`, `python3 -u` or `PYTHONUNBUFFERED=1` helps, in others an option such as `grep --line-buffered`.

:::caution[The classic deadlock]
If you create **two** pipes, `stdout=PIPE` and `stderr=PIPE`, and read only one of them, the other one gets full after 64 KB. The child waits until somebody empties it. You wait for the child. Nobody ever moves again. Use `communicate`, which reads both at the same time, or lead both into one with `stderr=subprocess.STDOUT`.
:::

### Connect two programs

The shell way is `pg_dump cafe | gzip > cafe.sql.gz`. In Python, you often only need one half, because the other half exists in the library:

```python title="pack.py"
import gzip
import shutil
import subprocess
from pathlib import Path


def dump(command, target):
    """Write the packed output of a command to a file, or leave no file behind."""
    temporary = target.with_name(target.name + ".tmp")
    try:
        with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
            with gzip.open(temporary, "wb") as file:
                shutil.copyfileobj(process.stdout, file)
        if process.returncode != 0:
            raise subprocess.CalledProcessError(process.returncode, command)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


dump(["echo", "a lot of data"], Path("good.gz"))
print(gzip.decompress(Path("good.gz").read_bytes()))
try:
    dump(["sh", "-c", "echo half; exit 1"], Path("bad.gz"))
except subprocess.CalledProcessError as error:
    print(error)
print("bad.gz exists:", Path("bad.gz").exists())
```

```text
b'a lot of data\n'
Command '['sh', '-c', 'echo half; exit 1']' returned non-zero exit status 1.
bad.gz exists: False
```

`copyfileobj` copies in pieces, so 50 GB flow through a few kilobytes of memory. Only if the exit code is 0, the file gets its real name. **This is the backup program that would have saved the company from above.**

If you do connect two processes, hand the output of the first one to the second one:

```python title="twoprograms.py"
import subprocess

first = subprocess.Popen(["printf", "%s\n", "station", "harbour", "market"], stdout=subprocess.PIPE)
second = subprocess.Popen(["sort"], stdin=first.stdout, stdout=subprocess.PIPE, text=True)
first.stdout.close()

out, _ = second.communicate(timeout=10)
print(out, end="")
print("codes:", first.wait(timeout=10), second.returncode)
```

```text
harbour
market
station
codes: 0 0
```

1. Both are started with `Popen`, so they run at the same time. `stdin=first.stdout` lays the pipe from one to the other.
2. **`first.stdout.close()` looks strange, but it is important.** Your program also holds an end of this pipe. If the second program ends early, as `head -1` does, the first one must notice that nobody reads any more. It notices only when **all** ends are closed. Without this line, `yes | head -1` would hang forever.
3. Check **both** exit codes. A shell also shows only the last one by default, which is why `set -o pipefail` exists.

### Should you call it at all?

| Better in Python | Better with the other program |
| --- | --- |
| `ls`, `cp`, `mkdir`, `rm`: `pathlib`, `shutil` | `pg_dump`, `rsync`, `ffmpeg`, `terraform`: years of work |
| `curl`: `httpx`, `requests` | `systemctl`, `ip`: the official way into the system |
| `grep`, `sed`, `cut`: text methods | `git`: works well with `--porcelain` |
| `date`: `datetime` | |

Each call costs a few milliseconds, depends on a program that must be installed, and gives you only text. If you must read this text, look for an output that is made for machines: `--json`, `--porcelain`, `-o json`. The nice table for humans changes with each version and each language. If there is no other way, set `env=os.environ | {"LC_ALL": "C"}`, so that at least the language is fixed.

```fact
A process is born as a twin.
Unix has no command "start program X". It has `fork`, which doubles the running process, and `exec`, which replaces the content of a process by another program. A shell does both for each command that you type. Python mostly takes a faster shortcut today, but the idea has been the same since 1970.
```

## Worked example

**Problem:** a tool should show which services of systemd have failed, and `systemctl` sometimes hangs.

1. **Which form of output?** `systemctl --failed` prints a nice table. In its manual, there is `--output=json` for `list-units`. We take this one.
2. **Which things can go wrong?** The program does not exist (in a container). It hangs. It ends with an error. The output is no JSON. Each one should give a clear message. (In the code, `splitlines()[-1:]` gives an empty list if there was no message at all. `[-1]` would be an `IndexError`.)
3. **Separate calling from understanding,** so that the second part can be tested without systemd:

   ```python title="failed_units.py"
   import json
   import subprocess


   class CommandError(Exception):
       """Another program could not do its work."""


   def run(command, timeout=10):
       """Return the standard output of a command. Every problem is a CommandError."""
       try:
           result = subprocess.run(
               command, capture_output=True, text=True, check=True, timeout=timeout,
           )
       except FileNotFoundError as error:
           raise CommandError(f"{command[0]} is not installed") from error
       except subprocess.TimeoutExpired as error:
           raise CommandError(f"{command[0]} did not answer within {timeout} seconds") from error
       except subprocess.CalledProcessError as error:
           last = error.stderr.strip().splitlines()[-1:]
           raise CommandError(f"{command[0]} ended with {error.returncode}: {''.join(last)}") from error
       return result.stdout


   def failed_units(text):
       """Return the names from the JSON output of systemctl."""
       return [unit["unit"] for unit in json.loads(text) if unit["active"] == "failed"]


   SAMPLE = '[{"unit": "backup.service", "active": "failed"}, {"unit": "ssh.service", "active": "active"}]'
   print(failed_units(SAMPLE))

   for command in [["no-such-tool"], ["sleep", "5"], ["ls", "/nowhere"]]:
       try:
           run(command, timeout=0.3)
       except CommandError as error:
           print("error:", error)
   ```

   ```text
   ['backup.service']
   error: no-such-tool is not installed
   error: sleep did not answer within 0.3 seconds
   error: ls ended with 2: ls: cannot access '/nowhere': No such file or directory
   ```

4. **The real call** is `failed_units(run(["systemctl", "list-units", "--output=json"]))`.
5. **One place for all calls.** Now every program that you start has a timeout and a check, and nobody can forget it. Such a small `run` of your own is found in nearly every good tool.

## Demo lab

Files are in
[`labs/programming/python/23-subprocess`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/23-subprocess).

You write `runner.py`. The check imports it.

1. `class CommandError(Exception)`.
2. `run(command, *, timeout=60, typed=None, extra_env=None)` runs a list and returns the standard output as text.
3. A text instead of a list raises a `TypeError`. So nobody uses it with a shell by accident.
4. An exit code other than 0 raises a `CommandError`, with the name of the program, the code, and the **last line** of its standard error in the message.
5. A program that does not exist is a `CommandError`, too.
6. After the timeout, there is a `CommandError` with the word `timeout`, and **no child of the program is still running**.
7. `typed` is sent to its standard input. `extra_env` is **added** to the environment.
8. The values of `extra_env` never appear in an error message, since they may be secrets. Replace them by `***`.
9. `python3 check.py ~/python/runner.py`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```python title="runner.py" norun
import os
import signal
import subprocess


class CommandError(Exception):
    """Another program could not do its work."""


def _kill_group(process):
    """End a process and all its children."""
    for number in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, number)
        except ProcessLookupError:
            return
        try:
            process.communicate(timeout=1)
        except subprocess.TimeoutExpired:
            pass


def run(command, *, timeout=60, typed=None, extra_env=None):
    """Return the standard output of a command. Every problem is a CommandError."""
    if isinstance(command, str):
        raise TypeError("command must be a list, not a text")
    extra_env = extra_env or {}

    def fail(text):
        for value in extra_env.values():
            if value:
                text = text.replace(value, "***")
        return CommandError(f"{command[0]}: {text}")

    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=os.environ | extra_env,
            start_new_session=True,
        )
    except OSError as error:
        raise fail(error.strerror) from error
    try:
        out, err = process.communicate(typed or "", timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_group(process)
        raise fail(f"timeout after {timeout} seconds") from None
    except BaseException:
        _kill_group(process)
        raise
    if process.returncode != 0:
        last = (err.strip().splitlines() or ["no message"])[-1]
        raise fail(f"exit code {process.returncode}: {last}")
    return out
```

The `except BaseException` is for Ctrl+C: the other program must not be left alone then, either.

</details>

## Exercises

**Recall**

1. What happens with `subprocess.run(["false"])`? (`false` is a program that always ends with 1.)
2. Why a list and not a text?
3. What is the difference between `run` and `Popen`?

**Apply**

4. Write the call that sends the text `"b\na\n"` through `sort`, and gives you the result.
5. Start `make` in the directory `/srv/app`, with the additional variable `DEBUG=1`, and at most 5 minutes.
6. Write the output of `df -h` directly into the file `disk.txt`.

**Troubleshoot**

7. `subprocess.run(["ls *.txt"])` gives a `FileNotFoundError`. Name both mistakes.
8. A program that you start prints its lines only at the end. Whose fault is it, and what helps?
9. Your program hangs forever when the other one prints many errors. You use `Popen` with two pipes and `process.stdout.read()`. Explain it.

**Design**

10. A colleague reads the third column of `ps aux` to find programs with much memory. What do you say?
11. You need the free space of a disk. `df`, or something else?
12. Your tool calls `ssh` on 200 servers. What must you think about?

<details>
<summary>Solutions</summary>

1. Nothing visible. `returncode` is 1, and no exception comes, since `check=True` is missing.
2. Each entry is exactly one argument. Without a shell, no character has a special meaning.
3. `run` waits until the end and gives a result. `Popen` returns at once with a running process.
4. ```python
   import subprocess

   result = subprocess.run(["sort"], input="b\na\n", capture_output=True, text=True, check=True)
   print(repr(result.stdout))
   ```

   ```text
   'a\nb\n'
   ```

5. `subprocess.run(["make"], cwd="/srv/app", env=os.environ | {"DEBUG": "1"}, timeout=300, check=True)`.
6. ```python norun
   with open("disk.txt", "w", encoding="utf-8") as file:
       subprocess.run(["df", "-h"], stdout=file, check=True)
   ```

7. It looks for a program with the name `ls *.txt`. They must be separate entries. And even then, nobody replaces the `*`, because there is no shell. Use `Path(".").glob("*.txt")`.
8. The other program buffers, because it does not write to a terminal. An option of this program helps, or `PYTHONUNBUFFERED=1` if it is Python.
9. The pipe for the errors is full, the child waits, and you wait for the end of the other pipe. `communicate()` reads both.
10. The table is for people. Better `ps -eo pid,rss,comm --no-headers`, with columns that you choose, or the library `psutil`.
11. `shutil.disk_usage("/")`. No process, no text to take apart.
12. Timeout for each one, not all at once but also not one after the other (stage 5), collecting errors instead of stopping, no question for a password (`-o BatchMode=yes`), and names that come from outside. The page about servers has more.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory packs a directory for the backup:

```python title="broken.py" norun
import subprocess
import sys


def pack(directory, target):
    command = f"tar czf {target} {directory}"
    subprocess.run(command, shell=True, capture_output=True)
    print("packed", directory)


def count_files(archive):
    output = subprocess.run(["tar", "tzf", archive], capture_output=True)
    return len([line for line in output.stdout.split("\n") if not line.endswith("/")])


pack(sys.argv[1], sys.argv[2])
print("files:", count_files(sys.argv[2]))
```

Create the test data:

```bash norun
mkdir -p "my reports"
touch "my reports/a.txt" "my reports/b.txt"
python3 broken.py "my reports" out.tar.gz
```

**What Lena reports:** "It says *packed*. Then it crashes. And the archive is broken or empty."

The right output is as follows. For a directory that does not exist, there must be the message of `tar` on the standard error, and the exit code 1:

```text title="Example run"
packed my reports
files: 2
```

<details>
<summary>Solution</summary>

1. The space in the name: the shell makes two arguments out of it. Use a list: `["tar", "czf", target, "--", directory]`. With this, the security hole is gone, too.
2. No `check=True`, and with `capture_output=True`, the message of `tar` is even hidden. Add `check=True, text=True`, catch `CalledProcessError`, and end with `sys.exit(f"tar: {error.stderr.strip()}")`.
3. `"packed"` was printed without knowing it. Now it only comes if it is true.
4. `output.stdout` is bytes, so `split("\n")` fails. Add `text=True`.
5. After the last line end, there is one more empty text, which is counted. Use `splitlines()`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A program started with `subprocess.run([...])` ends with the exit code 1. What does Python do by default?
- It raises an exception
+ Nothing, you must look at `returncode`
- It starts the program again
! `check=True` changes this.

? Why is `shell=True` with foreign text dangerous?
- It is slow
+ The text can contain commands that the shell runs
- The output gets lost
! `summer; rm -r ~` is two commands for a shell.

? Type the argument, with its value, that turns a bad exit code into an exception.
= check=True
! Make it a habit.

? What does `text=True` do?
+ You get text instead of bytes
- The program may only print text
- The command may be a text
! It also applies to `input`.

? What is right for `subprocess.run(["ls", "*.txt"])`?
- It lists all text files
+ It looks for a file with the name `*.txt`
- It is a syntax error
! Replacing the star is the job of a shell. Here, there is none.

? A script is stopped by `timeout`, but the `sleep` that it has started lives on. What helps?
- A longer timeout
- `check=True`
+ `start_new_session=True` and a signal to the whole group
! `os.killpg` reaches all of them.

? You hand over `env={"DEBUG": "1"}`. What is the result?
- `DEBUG` is added to the environment
+ The program has only this one variable, not even `PATH`
- Nothing happens
! Use `os.environ | {...}`.

? Type the method of a `Popen` object that reads both outputs and waits for the end.
= communicate
= communicate()
= process.communicate()
! It prevents the deadlock with two pipes.

? Where should a password for the other program never go?
+ Into the list of arguments
- Into its standard input
- Into a file with tight permissions
! Everybody can read arguments with `ps`.

? You want to copy a file. What is best?
- `subprocess.run(["cp", ...])`
- `os.system("cp ...")`
+ `shutil.copy2(...)`
! No second process, real exceptions, works everywhere.
```

## Common mistakes

- **No `check`, no `timeout`.** One hides errors, the other one hangs.
- **`capture_output=True`, and then ignoring `stderr`.** The only explanation is thrown away.
- **`command.split(" ")`** instead of a list. It breaks at the first name with a space.
- **Taking tables for humans apart,** although there is `--json`.

## In production

- **Containers are often very small.** The image may contain no `ps`, no `curl`, not even a shell. Check with `shutil.which` at the start, not at 3 a.m.
- **Signals:** if your service is stopped, its children should be, too. With process groups of your own, you are responsible for that.
- **Log the command,** its duration and its exit code, without secrets.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `exec.CommandContext(ctx, "ls", "-l")`. No shell by default, and the timeout comes from the context. The error must be looked at, otherwise the linter complains |
| Rust | `Command::new("ls").arg("-l").output()`. Arguments are always separate, there is no option for a shell |

## Oral questions

1. *Why is `shell=True` risky?* Strong answer: injection, with an example; list, `--`, `shlex.quote`. ([Why no shell?](#why-no-shell))
2. *How do you make sure that no error gets lost?* Strong answer: `check=True`, stderr in the message, exit codes in pipes. ([When it does not work](#when-it-does-not-work))
3. *How do you stop a program that hangs?* Strong answer: timeout, process group, `SIGTERM`, then `SIGKILL`. ([Timeouts](#too-long-timeouts))
4. *What is a deadlock with pipes?* Strong answer: 64 KB full, both wait, `communicate`. ([Read while it is running](#read-while-it-is-running))
5. *When do you call a program, when a library?* Strong answer: years of work or official way against simple things; machine-readable output. ([Should you call it at all?](#should-you-call-it-at-all))

## Cheat sheet

| Task | How |
| --- | --- |
| The normal case | `subprocess.run([...], capture_output=True, text=True, check=True, timeout=60)` |
| Read the errors | `except subprocess.CalledProcessError as e: e.returncode, e.stderr` |
| Send input | `input="..."` |
| Directory, environment | `cwd=...`, `env=os.environ \| {...}` |
| Into a file | `stdout=file` |
| Throw away | `stdout=subprocess.DEVNULL` |
| Line by line | `with subprocess.Popen(..., stdout=subprocess.PIPE, text=True) as p: for line in p.stdout:` |
| Whole group | `start_new_session=True`, `os.killpg(p.pid, signal.SIGTERM)` |
| Is it installed? | `shutil.which("NAME")` |
| Quote for a shell | `shlex.quote(text)`, `shlex.join(list)` |

## Primary sources

- [`subprocess`](https://docs.python.org/3/library/subprocess.html), above all the part on security
- [`shlex`](https://docs.python.org/3/library/shlex.html)
- [OWASP: OS command injection](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)

```next
You hire specialists, watch the clock, and never miss an error again.
Their answers often come as JSON. The settings of the café are written in YAML, the ones of your project in TOML, and the tax office sends a CSV file from Excel. Norway is missing in one of them. The reason is a single word with two letters.
/programming/python/24-data-formats/ | JSON, YAML, TOML and CSV
```
