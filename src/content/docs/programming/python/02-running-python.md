---
title: Running Python
description: The interpreter and its versions, scripts, the interactive mode, the shebang line, arguments of python3, and how to read an error message.
sidebar:
  label: Running Python
  order: 2
---

*Tested with Python 3.14.6 on Linux. Ubuntu 26.04 LTS brings Python 3.14. Time: about 75 minutes with the lab.*

```story
Lena has saved your program on her own machine. "It does not work," she writes.
You ask the question that you will ask a thousand times in your life: "What **exactly** does it say?"
She sends three pictures. Three different messages. "I tried it in three ways," she explains.
```

```guess
? Lena typed `total.py` and pressed Enter, in the directory where the file lies. What does the shell answer?
- It runs the program
+ `command not found`
- `Permission denied`
! The shell looks for commands only in the directories of `PATH`, not in the current one. You know this from the page [The shell](/linux/01-shell/). Here you learn what to do about it.
```

## The basics first

### Python is a program like any other

`python3` is a file on the disk, like `ls`. You start it, it runs, it ends. What it does depends on what you give it:

```cards
file | Give it a file | `python3 total.py`. It reads the file, does what is written there, and ends. This is a **script**
person | Give it nothing | `python3`. It waits for you, and answers each line at once. This is the **interactive mode**
letter | Give it a line | `python3 -c 'print(2 + 3)'`. Good for a quick test in the shell
parcel | Give it a module | `python3 -m json.tool`. It starts a tool that Python brings with it
```

Where is it, and which one is it? Ask the shell and Python itself:

```bash norun
command -v python3
python3 --version
```

On Ubuntu 26.04, you get:

```text title="Example run"
/usr/bin/python3
Python 3.14.4
```

The version has three numbers. **3** is the big one: Python 2 is an old, different language and dead since 2020. **14** is the yearly release, which brings new features each October. The last number, **4**, counts the corrections. If your last number is another one, everything on these pages still works.

:::note[`python` or `python3`?]
On Ubuntu, there is no command `python`, only `python3`. On other systems, `python` may exist, and on very old ones it is Python 2. Always type `python3`, and it is clear for everybody.
:::

### Talk to Python: the interactive mode

Type `python3` without anything else, and press Enter. A new prompt appears: `>>>`. Now you are not in the shell any more. You are talking to Python.

```scene
title Who is listening? Look at the prompt
y person 0,0.7 "You"
s terminal 60,0 "Shell" "prompt: $"
p gear 60,1.4 "Python" "prompt: >>>"
step With the prompt `$`, the **shell** listens. It understands `ls` and `cd`. | y>s "ls" blue | hi s
step You type `python3`, and the shell starts Python. | s>p "starts" green | hi s
step With the prompt `>>>`, **Python** listens. It understands `2 + 3`, but not `ls`. | y>p "2 + 3" blue | hi p
step You type `exit` or press Ctrl+D. Python ends, and the shell listens again. | p>s "ends" green | hi s
```

Here is a short conversation. You type only what stands after `>>>`. The lines without it are answers:

```text title="Example run"
>>> 2 + 3
5
>>> "Blue" + "Cup"
'BlueCup'
>>> total = 910
>>> total
910
>>> exit
```

You did not need `print`. The interactive mode shows the value of each line by itself. **A script does not do that.** A line `2 + 3` in a file is calculated and then forgotten. This surprises nearly everybody once.

The interactive mode is called **REPL**: read, evaluate, print, loop. Read a line, work it out, print the result, and start again. Use it for questions of the type "what does Python do if ...?". It is faster than any search.

:::tip[First visit?]
Learn three things here: start a script with `python3 FILE`, try things after `>>>`, and read an error message from the bottom. The section about the first line of a script can wait until you need it.
:::

## Why this matters

A nightly report stopped without anybody noticing. The administrator had updated the server, and the new system had a new Python. The program ended each night at 02:00 with an error in line 3. The message was in the log for five weeks: a missing module, by name, with the file and the line. Nobody had read it, because "it is a Python thing".

You will meet programs in Python that others have written, on servers that others have built. To help, you must answer three questions in the first two minutes: **which** Python runs, **what** does it run, and **what does the error say**?

## Objectives

After this page you can:

- start a script, a single line, a module and the interactive mode
- find out which Python runs, and which version it is
- turn a script into a command, with a first line and the right permission
- read an error message completely, from the last line to the first
- find help in the terminal, without the internet

## Prerequisites

- [What is programming?](/programming/python/01-what-is-programming/)
- [The shell](/linux/01-shell/): `PATH`, exit codes
- [Permissions](/linux/03-permissions/): `chmod` and the right to execute

## Mental model

```mermaid
flowchart TB
  A["python3 total.py"] --> B["Read the whole file"]
  B -->|"grammar wrong"| E1["SyntaxError, nothing has run. Exit code 1"]
  B -->|"grammar right"| C["Run line by line"]
  C -->|"a step is impossible"| E2["Traceback. Exit code 1"]
  C -->|"end of the file"| D["Exit code 0"]
```

The **exit code** is how a program tells the shell whether it worked: 0 means yes, everything else means no. Python sets it for you. That is why a pipeline or a timer notices when your script fails.

## In depth

### Four ways to start Python

**A script.** The normal case. Create `total.py`:

```python title="total.py"
station = 910
harbour = 1240
print("Total:", station + harbour)
```

```bash
python3 total.py
```

```text
Total: 2150
```

**One line.** The option `-c` (command) takes the program from the command line:

```bash
python3 -c 'print(60 * 60 * 24)'
```

```text
86400
```

Use single quotes outside, so that the shell leaves everything alone, and double quotes inside for Python.

**A module.** Python brings a large collection of finished parts, the **standard library**. Each part is a **module**. Some of them are also small programs, and `-m` (module) starts them. This one makes JSON readable:

```bash
echo '{"branch": "station", "sales": 910}' | python3 -m json.tool
```

```text
{
    "branch": "station",
    "sales": 910
}
```

And `python3 -m http.server 8000` shares the current directory over HTTP until you press Ctrl+C. It is handy for a test. It has no protection at all, so never leave it running where others can reach it.

**Then stay.** With `-i` (interactive), Python runs the script and then gives you the `>>>`, with all names still there: `python3 -i total.py`. Type `station`, and you see 910. That is a quick way to look inside after an error.

JSON is a way to write data as text, with names and values in braces. Many programs exchange data in this form.

The options that you will meet later. You do not need them today, so just remember that this table is here:

| Option | Meaning |
| --- | --- |
| `-c 'CODE'` | Run this text |
| `-m MODULE` | Run a module as a program |
| `-i` | Go to the interactive mode afterwards |
| `-V`, `--version` | Show the version and end |
| `-u` | Unbuffered: send each output at once. See [In production](#in-production) |
| `-X importtime` | Show how long the loading of each module takes, for slow starts |
| `-I` | Isolated: ignore settings of the user and the current directory. Good for system jobs |

### The interactive mode, with its tools

Since Python 3.13, it has colours, a history over several lines, and useful keys:

| Key | What it does |
| --- | --- |
| Arrow up, arrow down | Earlier lines. A block of several lines comes back as one piece |
| Tab | Complete a name |
| F1 | Help. Leave it with `q` |
| F2 | Look through the history |
| F3 | Paste mode, for a larger piece of code with empty lines |
| Ctrl+C | Forget the current line, or stop what is running |
| Ctrl+D, or `exit` | Leave |

Did you notice that Python answered `'BlueCup'` with quotes, although `print` shows none? After `>>>`, Python shows a text the way you would type it, so that you see at once that it is a text. `print` shows only the content. Single quotes `'...'` and double quotes `"..."` mean the same.

One name is special: `_` (underscore) holds the last result. After `1240 * 0.13`, you can type `_ + 1240`.

And there is `...`. This prompt means: "I am still waiting, the line is not finished." You see it when a bracket is open. If you are lost, press Ctrl+C.

Play with it for two minutes. Nothing can break: try `7 * 24 * 60`, `"ha" * 20`, `len("Blue Cup")` and `10 / 3`. What does `"ha" * 0` give?

You also see `...` when a line ends with a colon, and a block belongs to it (from [page 5](/programming/python/05-decisions-and-loops/) on). Python cannot know when your block is complete. So **a block ends with an empty line: press Enter once more.**

```text
>>> for name in ["Mira", "Lena"]:
...     print(name)
...
Mira
Lena
```

(You will learn what `for` does soon. This is only about the empty line.)

### Ask Python for help

You do not need a browser for most questions. `help` shows the description of anything:

```bash
python3 -c 'help(len)'
```

```text
Help on built-in function len in module builtins:

len(obj, /)
    Return the number of items in a container.
```

*Built-in* means that `len` is always there, without fetching anything. Such functions live in a module that is called `builtins`.

How to read this:

- `len` is the name, and `obj` is what you give it.
- The `/` says that you write only the value, without a name for it. You can ignore it for now.
- The last line says what it does. "Container" means: something that holds other things, such as a list. It works for a text, too: `len("Blue Cup")` is 8.

In the interactive mode, type `help(len)`. Long texts open in a viewer, as with `man`. Leave it with `q`.

### Make it a command

Lena does not want to type `python3`. She wants to type a command. Now look at her three pictures.

**Picture 1.** She typed `total.py`:

```bash
total.py
```

```text title="Example run"
total.py: command not found
```

The shell searches only the directories in `PATH`. For a file right here, she must say so: `./total.py`. The dot stands for the current directory.

**Picture 2.** She typed `./total.py`:

```bash
./total.py
```

```text title="Example run"
bash: ./total.py: Permission denied
```

A new file may be read and written, but not executed. `chmod +x total.py` gives this right.

**Picture 3.** Now it runs, but with a very strange message:

```bash
chmod +x total.py
./total.py
```

```text title="Example run"
./total.py: line 1: station: command not found
./total.py: line 2: harbour: command not found
./total.py: line 3: syntax error near unexpected token `"Total:",'
./total.py: line 3: `print("Total:", station + harbour)'
```

Who is speaking here? Not Python. **It is Bash.** Nobody told the system that this text is Python, so the shell tried to read it as its own language.

The cure is a first line that names the interpreter. It begins with `#!` and is called the **shebang**:

```python title="total.py"
#!/usr/bin/env python3
station = 910
harbour = 1240
print("Total:", station + harbour)
```

```bash
chmod +x total.py
./total.py
```

```text
Total: 2150
```

```scene
title What happens with ./total.py
s terminal 0,0 "Shell"
k shield 50,0 "Kernel"
f file 50,1.3 "total.py" "#!/usr/bin/env python3"
p gear 100,0 "python3"
step The shell asks the kernel to start the file. | s>k "start ./total.py" blue | hi s
step The kernel checks the right to execute, and reads the first two characters: `#!`. | f>k "#!" orange | hi k,f
step So this is a text for another program. The kernel starts that one, and gives it the name of the file. | k>p "total.py" green | hi p
step Python reads the file. For Python, the first line begins with `#`, so it is only a comment. | | hi p
```

Why `/usr/bin/env python3`, and not `/usr/bin/python3`? `env` searches `PATH` for `python3` and starts the first one that it finds. So it also works if somebody uses a virtual environment, which has its own Python (you will learn this on the page [Environments](/programming/python/17-environments/)). For a system job that must always use the Python of the system, write the full path `/usr/bin/python3`.

The three rules together:

1. The first line is `#!/usr/bin/env python3`, with nothing before it, not even an empty line.
2. `chmod +x FILE`.
3. Start it as `./FILE`, or put it into a directory of `PATH`, such as `~/.local/bin`. There, many people leave out the `.py`, since a command does not show in which language it is written.

### Read an error message

This program has a mistake. You do not know functions of your own yet, but you can still read it: `def` gives a name to a few lines, and `average(...)` runs them.

```python title="report.py"
def average(total, days):
    return total / days


def show(name, total, days):
    print(name, average(total, days))


show("Station", 5460, 6)
show("Airport", 0, 0)
```

```bash
python3 report.py
```

```text
Station 910.0
Traceback (most recent call last):
  File "/home/mira/python/report.py", line 10, in <module>
    show("Airport", 0, 0)
    ~~~~^^^^^^^^^^^^^^^^^
  File "/home/mira/python/report.py", line 6, in show
    print(name, average(total, days))
                ~~~~~~~^^^^^^^^^^^^^
  File "/home/mira/python/report.py", line 2, in average
    return total / days
           ~~~~~~^~~~~~
ZeroDivisionError: division by zero
```

This block is called a **traceback**: the way back to the mistake. Beginners look at the top, or not at all. **Read it from the bottom:**

1. **The last line: what happened.** `ZeroDivisionError` is the kind of the error, and the words after the colon are the details. A number was divided by zero.
2. **The entry above it: where.** File `report.py`, line 2, inside `average`. Below it stands the line itself, and the row of `~` and `^` marks the exact part. The `^` points to the division sign.
3. **The entries above that: how we got there.** Line 6 in `show` had called `average`. And line 10 had called `show`. `<module>` means: in the file itself, not inside a function.

So the story, from top to bottom, is: line 10 called `show`, that called `average`, and there it broke. The top entry says "most recent call last" to remind you of this order.

Which line do you repair? Not always the last one. The division in line 2 is fine. The bad **input** comes from line 10: 0 days. A traceback shows where it broke, and you must find out where it went wrong.

### Syntax errors look different

```python title="price.py"
price = 3.5
if price > 3
    print("expensive")
```

```text
  File "/home/mira/python/price.py", line 2
    if price > 3
                ^
SyntaxError: expected ':'
```

There is no "Traceback", because nothing ran. Python shows the place and says what it had expected: a colon at the end of the line.

Sometimes the mistake is **before** the marked place. If a bracket is not closed in line 5, Python may stumble only in line 6. If a marked line looks right, check the one above it.

### The errors that you will meet this week

| Message | What it means | Look for |
| --- | --- | --- |
| `SyntaxError: '(' was never closed` | A bracket is open | The end of the marked line |
| `SyntaxError: unterminated string literal` | A closing quote is missing | Quotes of two different kinds |
| `IndentationError: unexpected indent` | Spaces at the beginning of a line where none belong | Spaces, or a mix with tabs |
| `NameError: name 'x' is not defined` | Nobody has given a value to this name | A typing mistake, or missing quotes |
| `TypeError` | The right operation for the wrong kind of value, such as text plus number | The [kind of each value](/programming/python/03-values-and-variables/) |
| `ValueError` | The right kind, but a value that does not fit | What came from outside |
| `ModuleNotFoundError: No module named 'x'` | A part is not installed for **this** Python | Which `python3` is running? |
| `FileNotFoundError` | The file is not there, seen from the current directory | `pwd`, and the path |

:::danger[Never name your file like a module]
If your own file is called `json.py`, `random.py` or `test.py`, then Python may find **your** file when a program asks for the module of the same name. The result is a very confusing error in a program that worked yesterday. Give your scripts names that say what they do, such as `sales_report.py`.
:::

### Which Python is this?

There can be several Pythons on one machine: that of the system, one in `/usr/local`, and one in each virtual environment. This is the most common reason for "it works for me". Python can tell you about itself:

```python title="which.py"
import sys

print(sys.executable)
print(sys.version)
print(sys.argv)
```

`import sys` loads the module `sys`, which knows about the running interpreter. Run it, and add two words at the end:

```bash
python3 which.py station 910
```

```text title="Example run"
/usr/bin/python3
3.14.4 (main, Apr  8 2026, 04:02:51) [GCC 15.2.0]
['which.py', 'station', '910']
```

- `sys.executable`: the path of the interpreter that is running right now. If you are in doubt, put these two lines at the top of a script: `import sys` and `print(sys.executable)`.
- `sys.version`: the version, then the build and its date, then the compiler that built Python itself.
- `sys.argv`: the words from the command line, first the name of the script, then your **arguments**. This is how a script gets input from the shell. You will use it as soon as you know [lists](/programming/python/06-lists-and-tuples/).

:::caution[The Python of the system belongs to the system]
Parts of Ubuntu are written in Python and use `/usr/bin/python3`. Do not replace it, and do not remove it. If you need another version, install it **beside** the first one. Stage 3 shows how.
:::

### The `__pycache__` directory

Sooner or later, a directory `__pycache__` appears beside your files. Python has translated a file that was imported into bytecode and keeps the result, so that the next start is faster. You may delete it at any time. It does not belong in Git.

## Worked example

**Problem:** a job on a server fails. You get this from the log, and you have never seen the program:

```text title="Example run"
Traceback (most recent call last):
  File "/opt/reports/nightly.py", line 41, in <module>
    main()
    ~~~~^^
  File "/opt/reports/nightly.py", line 36, in main
    send(build(date))
         ~~~~~^^^^^^
  File "/opt/reports/nightly.py", line 12, in build
    import yaml
ModuleNotFoundError: No module named 'yaml'
```

1. **The last line first.** The module `yaml` is missing. So it is not a mistake in a calculation. Something about the **installation** is wrong.
2. **Where?** Line 12 of `nightly.py`, in `build`. The file is in `/opt/reports`. The calls above it are the normal way through the program and do not matter here.
3. **Missing for whom?** For the Python that ran the job. How is it started? You look at the first line of the file, `head -1 /opt/reports/nightly.py`, and find `#!/usr/bin/env python3`. So it takes the first `python3` of `PATH`.
4. **Compare.** As yourself, `python3 -c 'import yaml'` works without a message. In the job, it does not. So there are two Pythons, or two environments. A timer or cron has a much shorter `PATH` than your shell.
5. **Prove it.** Print `sys.executable` in both cases. You see two different paths.
6. **Repair.** Write the full path of the right interpreter into the first line, or install the module for the Python that the job uses.

You did not read the program. The message, the first line and one test were enough.

## Demo lab

Files are in
[`labs/programming/python/02-running`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/02-running).

1. Create `~/python/tax.py` with a first line for `env`, two names (`price = 100` and `rate = 0.13`), and a line that prints `price * rate`.
2. Run it with `python3 tax.py`. Expected: `13.0`.
3. Run it as `./tax.py`. Expected: `Permission denied`.
4. `chmod +x tax.py`, then `./tax.py`. Expected: `13.0`.
5. Check the exit code with `echo $?` directly after it. Expected: `0`.
6. Change `rate` to `rte` in the last line, and run it again. Expected: a traceback with `NameError`, and then `echo $?` shows `1`.
7. Repair it. Make it a real command:

   ```bash norun
   mkdir -p ~/.local/bin
   cp tax.py ~/.local/bin/tax
   ```

   Open a new terminal, and type `tax` in any directory. Expected: `13.0`. (On Ubuntu, `~/.local/bin` is in `PATH` if it existed when you logged in. If the command is not found, log out and in again.)
8. Clean up: `rm ~/.local/bin/tax`.

## Exercises

**Recall**

1. What is the difference between the prompts `$` and `>>>`?
2. What does `python3 -m` do?
3. Which part of a traceback do you read first?

**Apply**

4. Calculate in one line of the shell, without a file, how many minutes a year with 365 days has.
5. Turn `hello.py` from the last page into a command that starts with `./hello.py`.
6. Find out with Python's own help what the function `abs` does.

**Troubleshoot**

7. `./job.py` prints `import: command not found`. What is missing?
8. The line `2 + 3` in a script shows nothing. Why?
9. A colleague's program ends with `ModuleNotFoundError`, but on your machine it runs. Which command do you ask the colleague to run first?

**Design**

10. A script runs from cron with the system's Python. Which first line do you choose, and why?
11. Your team has Python scripts on 50 servers with three different Ubuntu versions. What do you write down or check, so that an update does not break them?
12. When do you use the interactive mode, and when a file?

<details>
<summary>Solutions</summary>

1. `$` is the shell. `>>>` is Python in the interactive mode. They understand different languages.
2. It searches for a module by its name and runs it as a program, for example `python3 -m json.tool`.
3. The last line: the kind of the error and its details. Then the entry directly above it.
4. ```bash
   python3 -c 'print(365 * 24 * 60)'
   ```

   ```text
   525600
   ```

5. Put `#!/usr/bin/env python3` into the first line, and run `chmod +x hello.py`.
6. `python3 -c 'help(abs)'`, or `help(abs)` after `>>>`. It gives the absolute value: the number without its sign. `abs(-5)` is 5.
7. The first line with `#!`. Without it, the shell reads the file, and `import` is not a command of the shell. (If you have ImageMagick, `import` even exists there and takes a picture of your screen. That is confusing.)
8. A script prints only what you give to `print`. Only the interactive mode shows values by itself.
9. `python3 -c 'import sys; print(sys.executable, sys.version)'`. The `;` separates two instructions in one line. It shows whether you both talk about the same Python.
10. `#!/usr/bin/python3`. It does not depend on `PATH`, which is short and different in cron.
11. The Python version of each system, the modules that each script needs, a test run after an update, and an alarm if a script ends with an exit code that is not 0.
12. Interactive for a question or a quick try. A file for everything that you will run a second time, or that somebody else should see.

</details>

## Break-fix scenario

Time limit: 15 minutes. In a copy of the lab directory, run `./break.sh`. It creates `greet.py`.

**What Lena reports:** "I start it with `./greet.py`, exactly as you said. I get one error after another."

The right output is one line: `Good morning, Station! Open for 7 hours.` Repair the file so that `./greet.py` prints it. Do not read `break.sh` before.

<details>
<summary>Solution</summary>

1. `Permission denied`: `chmod +x greet.py`.
2. Then messages from Bash, such as `opened: command not found`. The first line of the file is **empty**, and the `#!` stands only in line 2. It must be the very first line. `head -3 greet.py` shows it. Remove the empty line.
3. Then a `SyntaxError`: `unterminated string literal`. The text begins with `"` and ends with `'`. Use the same quote on both sides.
4. Then a `NameError`: `brnch` instead of `branch`.

Four faults, and each message named the next one. That is normal. Repair one, run again, read again.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the option of `python3` that runs the text which follows it as a program.
= -c
! As in `python3 -c 'print(2 + 3)'`.

? Where do you begin to read a traceback?
- At the first line
+ At the last line
- In the middle
! The last line says what happened. The entry above it says where.

? A script starts without a shebang line, as `./job.py`. Who tries to read it?
- Python, because of the ending `.py`
+ The shell, as shell commands
- Nobody
! Linux does not look at the ending of the name.

? Type the two characters that begin a shebang line.
= #!
! They must be the very first characters of the file.

? A script ends with an uncaught error. What is its exit code?
- 0
+ 1
- 404
! So the shell, a timer or a pipeline can see that it failed.

? What does `sys.executable` tell you?
- Whether the file has the right to execute
+ The path of the running interpreter
- The name of your script
! It is the best first question for "it works on my machine".

? You see the prompt `...` in the interactive mode. What does it mean?
- Python is busy
- The program has crashed
+ Python waits for the rest of your input
! Often, a bracket is still open. Ctrl+C takes you back.

? `ModuleNotFoundError: No module named 'yaml'`. What is the most likely reason?
+ The module is not installed for this Python
- A typing mistake in a number
- The disk is full
! Another Python on the same machine may well have it.

? Why should your own script not be called `json.py`?
- The name is reserved by Linux
+ Python may load your file instead of its own module
- Files must not have the name of a format
! It then breaks every program in this directory that uses the real module.

? Type the command that shows the description of the function `len` after the prompt `>>>`.
= help(len)
! Leave a long text with `q`.
```

## Common mistakes

- **Typing shell commands after `>>>`**, or Python after `$`. Look at the prompt first.
- **Repairing the line where it broke**, although the bad value came from somewhere else.
- **Installing a module, but for another Python.** Check `sys.executable`.
- **Windows line endings.** A script that was edited on Windows can end with `env: 'python3\r': No such file or directory`. The invisible `\r` belongs to the end of the line. `sed -i 's/\r$//' FILE` removes it.

## In production

- **Output comes late.** In a terminal, Python shows each line at once. If the output goes to a file, a pipe or the log of a container, it is collected first and written in larger pieces. It then looks as if the program hangs, or the last lines are missing after a crash. Start it with `python3 -u`, or set `PYTHONUNBUFFERED=1`. You will see this in many Dockerfiles, and now you know why.
- **Containers** take a fixed version, such as `python:3.14-slim`, and not `latest`. Otherwise, a rebuild in October suddenly brings a new Python.
- **systemd and cron** have a short `PATH` and another current directory. Use full paths for the interpreter and for files.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: first program](/programming/go/01-first-program/) | `go run` translates and starts, `go build` makes a file. There is no `PATH` question for the finished program, since it brings everything along |
| [Rust: first program](/programming/rust/01-first-program/) | `rustup` manages several versions, and `cargo` builds, starts and tests. The error messages have numbers that you can look up |

## Oral questions

1. *A script works by hand but not from cron. What do you check?* Strong answer: which Python (`sys.executable`), `PATH`, current directory, user, modules, and where the output went. ([Which Python is this?](#which-python-is-this))
2. *What does the kernel do with a file that begins with `#!`?* Strong answer: it checks the execute right, reads the interpreter's path, and starts that program with the file name. ([Make it a command](#make-it-a-command))
3. *Explain this traceback to me.* Strong answer: from the bottom, kind, place, way to it, and the difference between where it broke and where it went wrong. ([Read an error message](#read-an-error-message))
4. *Why `env python3`, and when not?* Strong answer: the first one of `PATH`, so virtual environments work; a full path for system jobs.
5. *A container prints nothing for minutes, then everything at once.* Strong answer: buffered output, `-u` or `PYTHONUNBUFFERED`.

## Cheat sheet

| Task | Command |
| --- | --- |
| Run a script | `python3 FILE.py` |
| Run one line | `python3 -c 'CODE'` |
| Run a module | `python3 -m MODULE` |
| Interactive mode, leave it | `python3`, then `exit` or Ctrl+D |
| Look inside after a script | `python3 -i FILE.py` |
| Version and path | `python3 -c 'import sys; print(sys.version, sys.executable)'` |
| Help | `help(NAME)` after `>>>` |
| Script as a command | `#!/usr/bin/env python3` in line 1, `chmod +x FILE`, `./FILE` |
| Output at once | `python3 -u`, `PYTHONUNBUFFERED=1` |

## Primary sources

- [Command line and environment](https://docs.python.org/3/using/cmdline.html)
- [Using the Python interpreter](https://docs.python.org/3/tutorial/interpreter.html)
- [Errors and exceptions](https://docs.python.org/3/tutorial/errors.html)
- `man 2 execve`, section "Interpreter scripts"

```next
You can start Python in four ways, make a script a command, and read a traceback from the bottom.
Lena's program runs now. She adds the tips of the day, 0.10 and 0.20, and Python says that this is 0.30000000000000004. "Is my computer broken?" she asks.
/programming/python/03-values-and-variables/ | Values and variables
```
