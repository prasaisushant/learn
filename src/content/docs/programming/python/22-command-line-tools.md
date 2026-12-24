---
title: Command-line tools
description: Build tools that others like to use, with argparse, subcommands, configuration, exit codes, pipes, a dry run, and safe questions.
sidebar:
  label: Command-line tools
  order: 22
---

*Tested with Python 3.14.6 on Linux. Time: about 75 minutes with the lab.*

```story
Lena wants the report for November, but only for the harbour. In your program, it says `month = "2026-12"` in line 4.
"I only have to change this line, right?" She changes it. She also deletes a quotation mark by accident.
A tool that others can only use with an editor is not a tool. It is a half-open machine with the cables hanging out.
```

```guess
? A program ends with an error. Who finds out first?
- The person who reads the text on the screen
+ Often another program, by a number that you cannot see
- Nobody
! Pipelines, cron and systemd do not read your text. They look at the exit code. If it is 0, everything is fine for them, whatever stands on the screen.
```

## The basics first

### Knobs on the outside

A coffee machine has knobs: size, strength, start. Nobody opens it to get a large cup. A command-line tool has knobs, too. You have used hundreds of them:

```bash norun
ls -l --sort=size /var/log
```

| Part | Name | Here |
| --- | --- | --- |
| `ls` | the command | list files |
| `-l` | a short option, a switch: on or off | show details |
| `--sort=size` | a long option **with a value** | sort by size |
| `/var/log` | a positional argument: its place says what it is | which directory |

In Python, all these words are in `sys.argv`, as a list of texts. You could take them apart yourself. But then you would have to handle `-l`, `--sort size`, `--sort=size`, wrong names, missing values and `--help` by hand. The module `argparse` does it.

### The first tool

```python title="report.py"
import argparse

parser = argparse.ArgumentParser(description="Show the sales of the Blue Cup.")
parser.add_argument("month", help="for example 2026-11")
parser.add_argument("--branch", help="only this branch")
parser.add_argument("--top", type=int, default=3, help="how many lines (default: %(default)s)")
parser.add_argument("-v", "--verbose", action="store_true", help="say more")
args = parser.parse_args()

print(args)
```

```bash
python3 report.py 2026-11 --branch harbour --top 5
```

```text
Namespace(month='2026-11', branch='harbour', top=5, verbose=False)
```

Four calls, and you have a real tool. Look at them:

1. `"month"` without a dash is a **positional** argument. It must be there.
2. `"--branch"` with dashes is an **option**. It may be missing. Then the value is `None`.
3. `type=int` turns the text into a number, and refuses `--top many`.
4. `default=3` is used if the option is missing.
5. `action="store_true"` makes a switch: `False`, and `True` if it is given.
6. The result is an object with one attribute per argument: `args.month`, `args.top`.
7. In a help text, `%(default)s` is replaced by the default value. This notation is older than f-strings, and `argparse` has kept it.

And you get the best part for free:

```bash
python3 report.py --help
```

```text
usage: report.py [-h] [--branch BRANCH] [--top TOP] [-v] month

Show the sales of the Blue Cup.

positional arguments:
  month            for example 2026-11

options:
  -h, --help       show this help message and exit
  --branch BRANCH  only this branch
  --top TOP        how many lines (default: 3)
  -v, --verbose    say more
```

```bash
python3 report.py 2026-11 --top many
echo "exit code: $?"
```

```text
usage: report.py [-h] [--branch BRANCH] [--top TOP] [-v] month
report.py: error: argument --top: invalid int value: 'many'
exit code: 2
```

A clear message, on the standard error, with the exit code 2, which means "wrong usage" by tradition. You have not written a single `if` for that.

```scene
title Three exits, for three readers
t gear 0,0.7 "Your tool" "report.py"
o pipe 60,0 "stdout" "the result"
e file 60,0.9 "stderr" "messages"
x bell 60,1.8 "exit code" "a number"
n gear 100,0 "next program" "grep, a file"
h person 100,0.9 "a human" "reads"
p terminal 100,1.8 "a pipeline" "decides"
step The result, and nothing else, goes to the standard output. | t>o "lines" blue ; o>n "" blue | hi o,n
step Progress, warnings and errors go to the standard error. So they do not end up in the file of the user. | t>e "3 files skipped" orange ; e>h "" orange | hi e,h
step At the end, the tool says with a number whether it has worked. | t>x "0 or 1" red ; x>p "" red | hi x,p
```

Learn to read the first line, since you meet it in every tool: what stands in square brackets may be missing. Capital letters such as `BRANCH` are a placeholder for your value. `month` has no brackets, so it must be there. Later you will also see `{text,json}` for "one of these", `[FILE ...]` for "any number", and `[--json | --csv]` for "at most one of them".

:::tip[First visit?]
Learn `add_argument` with a position, an option, a type and a switch, and `sys.exit` with a number. Then you can build useful tools. Subcommands, environment variables and the dry run make them professional.
:::

## Why this matters

A tool with the name `cleanup` deleted old snapshots in the cloud. It asked "Really delete? (y/n)". This was sensible, until it was started by cron at night, where nobody answers. So somebody built in an option `--yes`. A year later, a colleague wanted to see what the tool **would** do, and wanted to type `cleanup --help`. They pressed the arrow key to save some typing, and an old line came up: `cleanup --yes`. Enter.

There was no `--dry-run`, the output did not say in which account it was working, and the exit code was always 0. Each of these three things costs ten lines. All three are on this page.

## Objectives

After this page you can:

- describe a tool with `argparse`, also with subcommands
- check values at the entrance, with clear messages
- separate result, messages and exit code
- read settings from options, environment variables and files, in the right order
- write tools that work in pipes
- protect dangerous actions with a dry run and a question
- test a tool without starting it

## Prerequisites

- [Functions](/programming/python/08-functions/), [Errors](/programming/python/10-errors/): `main`, exit codes
- [Modules](/programming/python/11-modules-and-packages/), [Testing](/programming/python/18-testing/), [Logging](/programming/python/21-logging/)
- Pipes and redirections from the Linux pages

## Mental model

```mermaid
flowchart LR
  A["argv, environment, file"] --> P["parse and check"] --> F["plain functions<br/>know nothing about the terminal"] --> O["output and exit code"]
```

The knobs are at the edge, the machine is inside. `main` turns words into values, calls ordinary functions, and turns their result into text and a number. So you can test the inside without a terminal, and use it in a web service tomorrow.

## In depth

### The arguments of `add_argument`

| Argument | Effect | Example |
| --- | --- | --- |
| `type` | A function that turns the text into a value | `type=int`, `type=Path` |
| `default` | The value if it is missing | `default=3` |
| `choices` | Only these values | `choices=["text", "json"]` |
| `required` | An option that must be there | `required=True` |
| `action` | What happens | `"store_true"`, `"append"`, `"count"`, `"version"`, `argparse.BooleanOptionalAction` |
| `nargs` | How many values | `"*"` any number, `"+"` at least one, `"?"` none or one |
| `metavar` | The name in the help | `metavar="FILE"` |
| `dest` | The name of the attribute | `dest="output"` |
| `help` | The explanation | |

`type` can be **any** function. If it raises a `ValueError`, there is a standard message. With `ArgumentTypeError`, you write your own:

```python title="month_tool.py"
import argparse
from datetime import date
from pathlib import Path


def month(text):
    """Turn '2026-11' into the first day of this month."""
    try:
        return date.fromisoformat(text + "-01")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a month such as 2026-11") from None


parser = argparse.ArgumentParser()
parser.add_argument("month", type=month)
parser.add_argument("files", type=Path, nargs="*", metavar="FILE")
parser.add_argument("--format", choices=["text", "json"], default="text")
parser.add_argument("-v", "--verbose", action="count", default=0)
parser.add_argument("--skip", action="append", default=[], metavar="BRANCH")
print(parser.parse_args())
```

```bash
python3 month_tool.py 2026-11 a.txt b.txt -vv --skip market --skip airport
python3 month_tool.py november
python3 month_tool.py 2026-11 --format xml
```

```text
Namespace(month=datetime.date(2026, 11, 1), files=[PosixPath('a.txt'), PosixPath('b.txt')], format='text', verbose=2, skip=['market', 'airport'])
usage: month_tool.py [-h] [--format {text,json}] [-v] [--skip BRANCH]
                     month [FILE ...]
month_tool.py: error: argument month: 'november' is not a month such as 2026-11
usage: month_tool.py [-h] [--format {text,json}] [-v] [--skip BRANCH]
                     month [FILE ...]
month_tool.py: error: argument --format: invalid choice: 'xml' (choose from 'text', 'json')
```

(`date.fromisoformat` turns a text such as `2026-11-01` into a date, and raises a `ValueError` for anything else.)

`-vv` counts to 2: many tools use one `v` for INFO and two for DEBUG. `append` collects a list. **Check at the entrance:** behind `parse_args`, the month is a real date, and nobody has to think about wrong texts any more.

Three details that surprise people later:

- **`append` with a default adds to it.** With `default=["tmp"]`, `--skip logs` gives `["tmp", "logs"]`. If the default should only count when nobody says anything, give no default and write `skip = args.skip or ["tmp"]`.
- **A switch with two sides:** `action=argparse.BooleanOptionalAction` makes both `--delete` and `--no-delete` out of one line. This is useful if the default is "on".
- **Long options can be shortened.** `--verb` works, as long as only one option begins like this. That is a trap for scripts: a new option `--verbatim` in the next version, and `--verb` is suddenly wrong usage. `ArgumentParser(allow_abbrev=False)` switches it off.

### Subcommands: one tool, several jobs

`git commit`, `docker run`, `kubectl get`: one name, many jobs. Each one has its own arguments:

```python title="cup.py"
import argparse
import sys


def list_reports(args):
    print("listing", args.branch or "all branches")
    return 0


def delete_reports(args):
    if args.keep < 1:
        print("cup: --keep must be at least 1", file=sys.stderr)
        return 2
    print("deleting, but keeping", args.keep)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="cup", description="Work with the evening reports.")
    parser.add_argument("--version", action="version", version="cup 1.2.0")
    commands = parser.add_subparsers(required=True, metavar="COMMAND")

    command = commands.add_parser("list", help="show the reports")
    command.add_argument("--branch")
    command.set_defaults(run=list_reports)

    command = commands.add_parser("delete", help="delete old reports")
    command.add_argument("--keep", type=int, required=True, metavar="N")
    command.set_defaults(run=delete_reports)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
```

```bash
python3 cup.py list --branch harbour
python3 cup.py delete --keep 0
echo "exit code: $?"
python3 cup.py --help
```

```text
listing harbour
cup: --keep must be at least 1
exit code: 2
usage: cup [-h] [--version] COMMAND ...

Work with the evening reports.

positional arguments:
  COMMAND
    list      show the reports
    delete    delete old reports

options:
  -h, --help  show this help message and exit
  --version   show program's version number and exit
```

1. `add_subparsers` opens a place for commands, `add_parser` adds one. It is a complete parser of its own.
2. `set_defaults(run=list_reports)` puts the function itself into the result. So `args.run(args)` calls the right one, without a chain of `if`. Functions are values.
3. `main(argv=None)`: with `None`, `argparse` takes the real `sys.argv`. **A test hands in a list:** `main(["delete", "--keep", "0"])`.
4. `main` returns the exit code, and only the last line really ends the program.

### Exit codes

| Code | Meaning |
| --- | --- |
| 0 | It has worked |
| 1 | It has not worked, or the answer is no (as with `grep`: nothing found) |
| 2 | Wrong usage |
| 130 | Ended with Ctrl+C (128 + signal 2) |

Decide on a few and **write them into the help**. For checks that monitoring starts, there is an old agreement from Nagios: 0 is OK, 1 is a warning, 2 is critical, 3 is unknown.

`sys.exit("text")` prints the text on the standard error and ends with 1. In an exit code, there is room for 0 to 255 only. 256 becomes 0, so "everything is fine". Never return a **number of errors** as the exit code.

### Settings: who wins?

A value can come from several places. Users expect this order, from strong to weak:

1. Option on the command line: `--region us`, for this one call
2. Environment variable: `CUP_REGION=us`, for this terminal or this service
3. Configuration file, for this machine or this project
4. The default in the program

```python title="settings.py"
import argparse
import os
import tomllib
from pathlib import Path


def get_settings(argv, environ, file):
    config = tomllib.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default=environ.get("CUP_REGION", config.get("region", "eu")))
    return parser.parse_args(argv)


file = Path("cup.toml")
print(get_settings([], {}, file).region)
file.write_text('region = "asia"\n', encoding="utf-8")
print(get_settings([], {}, file).region)
print(get_settings([], {"CUP_REGION": "us"}, file).region)
print(get_settings(["--region", "africa"], {"CUP_REGION": "us"}, file).region)
```

```text
eu
asia
us
africa
```

(`os.environ` is a dictionary with all environment variables. The real program hands it in. `tomllib` reads TOML, more on page 24.)

**Secrets do not belong on the command line.** Everybody on the machine can see them with `ps aux`, and they stay in the history of the shell. Read them from an environment variable, from a file with tight permissions, or ask with `getpass.getpass()`, which shows nothing while you type.

### A good neighbour in the pipe

```python title="upper.py"
import argparse
import sys

parser = argparse.ArgumentParser(description="Write lines in capital letters.")
parser.add_argument("files", nargs="*", metavar="FILE", help="'-' or nothing: standard input")
args = parser.parse_args()

count = 0
for name in args.files or ["-"]:
    file = sys.stdin if name == "-" else open(name, encoding="utf-8")
    with file:
        for line in file:
            count += 1
            print(line.rstrip("\n").upper())
print(f"{count} lines", file=sys.stderr)
```

```bash
printf 'station\nharbour\n' > names.txt
printf 'market\n' | python3 upper.py names.txt - 2> /dev/null | sort
```

```text
HARBOUR
MARKET
STATION
```

- Without a file, or with `-`, read from the standard input. Many tools do that.
- The result on the standard output, the count on the standard error. So `sort` gets only names. (`2> /dev/null` throws the messages away here.)
- **Line by line,** not everything at once. Then the tool also works with an endless stream.
- One line per thing, and no decoration. For programs, offer `--format json` or `--json`.

If the reader leaves early, as in `upper.py big.txt | head -1`, the next `print` gets a `BrokenPipeError`. That is no real mistake. The usual treatment:

```python title="pipe.py"
import os
import sys


def main():
    for number in range(1_000_000):
        print(number)


try:
    main()
    sys.stdout.flush()
except BrokenPipeError:
    os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    sys.exit(141)
```

```bash
python3 pipe.py | head -2
```

```text
0
1
```

The line with `dup2` puts "nowhere" in the place of the closed output. From the inside to the outside:

- `os.devnull` is the path `/dev/null`, where everything disappears.
- `os.open(..., os.O_WRONLY)` opens it "only for writing". Unlike the normal `open`, it gives only the **number** of the open file, as the kernel knows it.
- `sys.stdout.fileno()` is the number of the standard output, so 1.
- `os.dup2(a, b)` makes the number `b` point to the same place as `a`.

Otherwise Python would complain once more while it cleans up, and end with the strange exit code 120. 141 is 128 + 13, the number of the signal `SIGPIPE`. Ordinary programs such as `yes` are simply ended by this signal, and the shell shows 141. Python ignores the signal and gets an error instead.

Remember for the lab: `BrokenPipeError` belongs to the family of `OSError`. An `except OSError` for files that cannot be read also catches this one.

And if the output is a terminal, colours are nice. In a file, they are garbage. Ask `sys.stdout.isatty()`, and respect the environment variable `NO_COLOR`.

### Dangerous things: dry run and question

```python title="clean.py"
import argparse
import sys
from pathlib import Path


def clean(directory, keep, *, dry_run, assume_yes, ask=input):
    """Delete old reports. Return the exit code."""
    old = sorted(directory.glob("report-*.txt"), reverse=True)[keep:]
    if not old:
        print("nothing to delete", file=sys.stderr)
        return 0
    for path in old:
        print(("would delete" if dry_run else "to delete:"), path.name)
    if dry_run:
        return 0
    if not assume_yes:
        if ask is input and not sys.stdin.isatty():
            print("clean: no terminal to ask. Use --yes or --dry-run", file=sys.stderr)
            return 2
        if ask(f"Delete {len(old)} files in {directory.resolve()}? Type the number: ") != str(len(old)):
            print("nothing was deleted", file=sys.stderr)
            return 1
    for path in old:
        path.unlink()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Delete old reports.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--keep", type=int, default=7, metavar="N")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-n", "--dry-run", action="store_true", help="only show what would happen")
    group.add_argument("-y", "--yes", action="store_true", help="do not ask")
    args = parser.parse_args(argv)
    if args.keep < 0:
        parser.error("--keep must not be negative")
    return clean(args.directory, args.keep, dry_run=args.dry_run, assume_yes=args.yes)


if __name__ == "__main__":
    sys.exit(main())
```

```bash
touch report-1.txt report-2.txt report-3.txt
python3 clean.py . --keep 1 --dry-run
python3 clean.py . --keep 1
echo "exit code: $?"
```

```text
would delete report-2.txt
would delete report-1.txt
to delete: report-2.txt
to delete: report-1.txt
clean: no terminal to ask. Use --yes or --dry-run
exit code: 2
```

1. The list is made **once**, and shown, and exactly this list is deleted. A dry run with its own code would show something else one day.
2. The question names the number and the full path, and wants the number as an answer. A "y" is typed too quickly.
3. Without a terminal, the tool does not wait forever, but ends with a clear message.
4. `add_mutually_exclusive_group` forbids both options together.
5. `ask=input` is handed in, so that a test can answer. `ask is input` means: nobody has handed in anything else, so there is a real human. Only then does the check for a terminal make sense. (Without a terminal, `input` can also end with an `EOFError`, because there is nothing to read.)
6. `--keep -1` would turn the meaning around, because `[-1:]` is the **last** entry. So `main` refuses it. `parser.error(...)` prints your message below the usage and ends with exit code 2.

### Stop politely

With Ctrl+C, Python raises a `KeyboardInterrupt`, and the user sees a long traceback. Catch it at the very outside:

```python norun
if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("stopped", file=sys.stderr)
        sys.exit(130)
```

`with` and `finally` still clean up on the way. `kill` sends another signal, `SIGTERM`. By default, it ends Python at once, **without** `finally`. How a service handles this comes in stage 7.

### Other libraries, and a real command

**Typer** and **Click** are popular libraries that build the parser from functions and type hints. They are pleasant for large tools, and they are a dependency. `argparse` is always there. **Rich** makes tables and progress bars.

To let users type `cup` instead of `python3 cup.py`, add an entry in `pyproject.toml`:

```toml
[project.scripts]
cup = "cup:main"
```

It means: the command `cup` calls the function `main` in the module `cup`. After `uv tool install .`, it is there. More in stage 7.

```fact
Why do options begin with a dash?
In Multics, the ancestor of Unix, somebody needed a character that hardly any file name began with. The double dash came much later from the GNU project, because the letters were used up. If you have a file with the name `-rf`, write `--` before it: from there on, everything is a file name. `argparse` knows this, too.
```

## Worked example

**Problem:** Lena should be able to call `sales harbour --month 2026-11`, and the pipeline of the tax office wants the same as JSON.

1. **First the machine, without knobs.** A function that gets values and gives values:

   ```python title="sales.py"
   import argparse
   import json
   import sys

   SALES = [
       {"branch": "harbour", "month": "2026-11", "cents": 90_000},
       {"branch": "harbour", "month": "2026-12", "cents": 40_000},
       {"branch": "station", "month": "2026-11", "cents": 70_000},
   ]


   def find(sales, branch, month):
       """Return the matching entries. month can be None."""
       return [s for s in sales if s["branch"] == branch and month in (None, s["month"])]


   def as_text(entries):
       return "\n".join(f"{e['month']}  {e['cents'] / 100:>10.2f}" for e in entries)


   def main(argv=None):
       parser = argparse.ArgumentParser(
           prog="sales",
           description="Show the sales of a branch.",
           epilog="exit codes: 0 found, 1 nothing found, 2 wrong usage",
       )
       parser.add_argument("branch")
       parser.add_argument("--month", help="for example 2026-11 (default: all)")
       parser.add_argument("--format", choices=["text", "json"], default="text")
       args = parser.parse_args(argv)

       entries = find(SALES, args.branch, args.month)
       if not entries:
           print(f"sales: nothing found for {args.branch!r}", file=sys.stderr)
           return 1
       print(json.dumps(entries) if args.format == "json" else as_text(entries))
       return 0


   if __name__ == "__main__":
       sys.exit(main())
   ```

2. **Try it as a human, as a machine, and with a mistake:**

   ```bash
   python3 sales.py harbour
   python3 sales.py harbour --month 2026-11 --format json
   python3 sales.py habrour
   echo "exit code: $?"
   ```

   ```text
   2026-11      900.00
   2026-12      400.00
   [{"branch": "harbour", "month": "2026-11", "cents": 90000}]
   sales: nothing found for 'habrour'
   exit code: 1
   ```

3. **Test it without starting a program.** `find` and `as_text` are ordinary functions. For the whole, `capsys` from the page about testing helps:

   ```python title="test_sales.py"
   from sales import main


   def test_nothing_found(capsys):
       assert main(["market"]) == 1

       output = capsys.readouterr()
       assert output.out == ""
       assert "market" in output.err
   ```

   ```bash
   pytest -q test_sales.py
   ```

   ```text title="Example run"
   .                                                                        [100%]
   1 passed in 0.01s
   ```

   The test also makes sure that the message does **not** go to the standard output.

## Demo lab

Files are in
[`labs/programming/python/22-cli`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/22-cli).

You write `pick.py`, a small relative of `cut`. It takes columns out of lines.

1. `python3 pick.py -c 1,3 FILE...` prints the columns 1 and 3 of each line. Columns are separated by white space, and the output by one space.
2. `-c` (long: `--columns`) is required. A wrong value, such as `0` or `a`, is wrong usage: exit code 2, and the message contains the wrong value.
3. `-d ';'` (long: `--delimiter`) sets another separator for the input and the output.
4. Without files, or with `-`, it reads the standard input.
5. If a line has too few columns, it is skipped. At the end, the number of skipped lines is written to the standard error, for example `pick: 2 lines skipped`, and the exit code is 1.
6. A file that cannot be read gives a message with its name on the standard error, and the other files are still handled. Exit code 1.
7. It must work with an endless input: `yes 'a b' | python3 pick.py -c 2 | head -1` ends at once, without a traceback.
8. `python3 check.py ~/python/pick.py`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```python title="pick.py" norun
import argparse
import os
import sys


def columns(text):
    """Turn '1,3' into [1, 3]."""
    try:
        numbers = [int(part) for part in text.split(",")]
    except ValueError:
        numbers = [0]
    if min(numbers) < 1:
        raise argparse.ArgumentTypeError(f"{text!r} is not a list of columns such as 1,3")
    return numbers


def pick(lines, numbers, delimiter):
    """Yield the chosen columns of each line, or None if there are too few."""
    for line in lines:
        fields = line.rstrip("\n").split(delimiter)
        if len(fields) < max(numbers):
            yield None
        else:
            yield (delimiter or " ").join(fields[n - 1] for n in numbers)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print some columns of each line.")
    parser.add_argument("-c", "--columns", type=columns, required=True, metavar="LIST")
    parser.add_argument("-d", "--delimiter", metavar="TEXT", help="default: white space")
    parser.add_argument("files", nargs="*", metavar="FILE")
    args = parser.parse_args(argv)

    code = skipped = 0
    for name in args.files or ["-"]:
        try:
            with sys.stdin if name == "-" else open(name, encoding="utf-8") as file:
                for result in pick(file, args.columns, args.delimiter):
                    if result is None:
                        skipped += 1
                    else:
                        print(result)
        except BrokenPipeError:
            raise
        except (OSError, UnicodeDecodeError) as error:
            print(f"pick: {name}: {getattr(error, 'strerror', None) or error}", file=sys.stderr)
            code = 1
    if skipped:
        print(f"pick: {skipped} lines skipped", file=sys.stderr)
        code = 1
    return code


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.stdout.flush()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        exit_code = 141
    sys.exit(exit_code)
```

`BrokenPipeError` is also an `OSError`. So it must be let through before the general case. A file that is not UTF-8 raises a `UnicodeDecodeError`. This is no `OSError` and has no `strerror`, so `getattr` takes the error itself for the message.

</details>

## Exercises

**Recall**

1. What is the difference between a positional argument and an option?
2. What does the exit code 2 mean by tradition?
3. In which order do option, environment variable, file and default count?

**Apply**

4. Write the `add_argument` for: `--timeout`, a decimal number, default 5 seconds. For: one or more file names. For: `--quiet`, a switch.
5. Your tool gives a list of servers. How do you make it so that it can be used in a pipe and by a human?
6. Write a test that checks that `cup.py delete` without `--keep` ends with the code 2. (`argparse` raises a `SystemExit` with the attribute `code`.)

**Troubleshoot**

7. `python3 tool.py --top 5` fails with `'<' not supported between instances of 'int' and 'str'`. What is missing?
8. Your tool prints "ERROR: disk full", and the pipeline is still green. Why?
9. `python3 tool.py list > servers.txt`, and in the file stands `Connecting...` as the first line. What is wrong?

**Design**

10. A tool restarts servers. Which options do you give it, and what is the default?
11. Somebody wants to pass the password with `--password`. What do you offer?
12. When is a tool with subcommands better than several tools?

<details>
<summary>Solutions</summary>

1. The position decides the meaning, and it is usually required. An option has a name and is usually optional.
2. Wrong usage: unknown option, missing argument, impossible value.
3. Option, environment variable, file, default. The most specific wins.
4. `add_argument("--timeout", type=float, default=5.0, metavar="SECONDS")`, `add_argument("files", nargs="+")`, `add_argument("--quiet", action="store_true")`.
5. One name per line on the standard output, everything else on the standard error, `--format json` for programs. A nice table only if `sys.stdout.isatty()`, or with an option.
6. ```python title="test_cup.py" norun
   import pytest

   from cup import main


   def test_keep_is_required():
       with pytest.raises(SystemExit) as caught:
           main(["delete"])

       assert caught.value.code == 2
   ```

   `caught.value` is the exception.
7. `type=int`. Without it, the value is a text.
8. The exit code is 0. Return 1 from `main`, and use `sys.exit(main())`.
9. The message goes to the standard output. It belongs to the standard error.
10. Names as arguments, never "all" by default. `--dry-run`, `--yes`, a limit such as `--max 5`, a pause between two servers. The default asks and shows the account and the number.
11. An environment variable, `--password-file`, or a question with `getpass`. On the command line, everybody could see it.
12. If the jobs belong together, share settings such as region and login, and users should find them in one `--help`. If they have nothing in common, make separate tools.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory should count the lines of files and complain about files that are too long:

```python title="broken.py" norun
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("files", nargs="+")
parser.add_argument("--max", default=100)
parser.add_argument("--strict", type=bool, default=False)
args = parser.parse_args()

too_long = 0
for name in args.files:
    try:
        count = len(open(name).readlines())
    except OSError:
        print("cannot read", name)
        continue
    print(name, count)
    if count > args.max:
        print("WARNING: too long:", name)
        too_long += 1

if args.strict:
    exit(too_long)
```

**What Lena reports:** "It crashes with `--max 10`. With `--strict False`, it is strict. And yesterday, 256 files were too long, and the pipeline was green."

Rules: `--strict` is a switch. The exit code is 1 if a file could not be read, or if it is too long in the strict mode. Messages do not belong to the result.

<details>
<summary>Solution</summary>

1. `--max` needs `type=int`. The default was a number, a given value would be a text. That is why it worked in the first test, without the option.
2. `type=bool`: `bool("False")` is `True`, since every text that is not empty counts as true. Use `action="store_true"`.
3. `exit(256)` becomes 0. Use `sys.exit(1 if failed else 0)`.
4. `cannot read` must also lead to the code 1, and both messages go to `sys.stderr`.
5. The files are never closed: `with open(name, encoding="utf-8") as file:` and `count = sum(1 for _ in file)`, which does not load the whole file.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which type do the values in `sys.argv` have?
+ Always text
- Text or number, depending on the input
- Whatever `argparse` wants
! `type=int` makes a number out of it.

? How do you declare a switch such as `--verbose`?
- `type=bool`
+ `action="store_true"`
- `default="yes"`
! `bool("False")` is true. That is a well-known trap.

? Where do warnings and progress go?
- To the standard output
+ To the standard error
- Into the exit code
! Then the result stays clean for the next program.

? Type the exit code that means "everything has worked".
= 0
! Everything else is some kind of failure.

? Your tool returns the number of errors as its exit code. What happens with 256 errors?
- The code is 256
- The program crashes
+ The code is 0, so it looks like success
! There is room for 0 to 255 only.

? Which value wins?
- The one in the configuration file
- The environment variable
+ The option on the command line
! The most specific one, for this single call.

? What does `nargs="+"` mean?
+ One or more values
- Any number, also none
- Exactly one
! `"*"` would also allow none.

? Why does `main(argv=None)` have this parameter?
- To make it faster
+ So that a test can hand in a list of arguments
- `argparse` requires it
! With `None`, the real arguments are used.

? A tool deletes things and is started by cron. How should it react if it wants to ask a question?
- Wait
- Assume "yes"
+ End with a clear message, unless `--yes` was given
! Nobody sits at a terminal.

? Type the usual name of the option that only shows what would happen.
= --dry-run
= dry-run
= -n
! It must use the same list as the real run.
```

## Common mistakes

- **Printing everything to the standard output.** The first person who uses your tool in a pipe will notice.
- **Always 0.** The most expensive mistake on this page.
- **Doing work at import time.** Then `--help` takes five seconds, and tests are impossible.
- **Changing the meaning of an option later.** Somebody's script depends on it. Add a new one.

## In production

- **Tools for others need a version** (`--version`), a list of changes, and a clear message if something is old.
- **Idempotent:** the second run in a row changes nothing and says so. Then nobody has to be afraid of a restart.
- **Timeouts:** a tool that is started by a pipeline must never hang forever.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `flag` in the standard library is very simple. Large tools such as `kubectl` use the library Cobra. The result is one file without dependencies, ideal for tools |
| [Rust](/programming/rust/06-input-and-programs/) | The library `clap` builds the parser from the description of a type, and checks everything before `main` |

## Oral questions

1. *What makes a good command-line tool?* Strong answer: help, clear errors, three exits, pipes, dry run, idempotent. ([Mental model](#mental-model))
2. *What are exit codes for?* Strong answer: other programs decide by them, 0 to 255, documented. ([Exit codes](#exit-codes))
3. *Where do settings come from, and who wins?* Strong answer: four places, the most specific one, no secrets in options. ([Settings](#settings-who-wins))
4. *How do you test such a tool?* Strong answer: logic in functions, `main(argv)`, a few complete runs. ([Worked example](#worked-example))
5. *How do you protect a tool that deletes?* Strong answer: dry run with the same list, question with number and place, limit, no waiting without a terminal. ([Dry run and question](#dangerous-things-dry-run-and-question))

## Cheat sheet

| Task | How |
| --- | --- |
| Parser | `argparse.ArgumentParser(prog=..., description=..., epilog=...)` |
| Required value | `add_argument("name")` |
| Option with a value | `add_argument("--top", type=int, default=3)` |
| Switch | `add_argument("--quiet", action="store_true")` |
| Several values | `nargs="*"`, `nargs="+"`, `action="append"` |
| Fixed choices | `choices=["text", "json"]` |
| Subcommands | `add_subparsers(required=True)`, `add_parser`, `set_defaults(run=f)` |
| Own error of usage | `parser.error("text")`, ends with 2 |
| Message | `print(..., file=sys.stderr)` |
| End | `sys.exit(main())` |
| Terminal? | `sys.stdout.isatty()`, `sys.stdin.isatty()` |

## Primary sources

- [`argparse`](https://docs.python.org/3/library/argparse.html), with a [tutorial](https://docs.python.org/3/howto/argparse.html)
- [Command Line Interface Guidelines](https://clig.dev/)

```next
Lena calls your tools herself now, and the pipeline understands their answers.
Your tool should pack a database, and `pg_dump` can already do it perfectly. Why build it again? Python can start other programs, listen to them, and stop them if they take too long.
/programming/python/23-other-programs/ | Running other programs
```
