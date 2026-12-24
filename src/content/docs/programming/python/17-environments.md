---
title: Environments and dependencies
description: Install libraries without breaking other programs, with venv, pip and uv. Version ranges, lock files, hashes, updates, and the dangers of foreign code.
sidebar:
  label: Environments and dependencies
  order: 17
---

*Tested with Python 3.14.6, pip 26 and uv 0.11 on Linux. Time: about 75 minutes with the lab. You need an internet connection.*

```story
"It works on my machine," writes Sam, and sends you a program.
On beans, it says `ModuleNotFoundError: No module named 'rich'`. You install `rich`. Now Sam's program runs.
Ten minutes later, Lena calls: the evening report is dead. It also uses `rich`, but an older one.
Two programs want two versions of the same thing, and there is only one shelf.
```

```guess
? How do you let two programs use two different versions of the same library on one computer?
- That is not possible
- You need two users
+ Each program gets its own directory for libraries
! Such a directory is called a *virtual environment*. It is much simpler than its name.
```

## The basics first

### A library from the internet

In the page about [modules](/programming/python/11-modules-and-packages/), all imports came from your own files or from the standard library. But there are more than 600,000 projects that other people have published, on **PyPI**, the *Python Package Index*. `pip` is the program that fetches them. Each one is called a **package** or a *dependency*, because your program depends on it.

Picture the kitchen of the Blue Cup. If all four branches cooked in one kitchen, and somebody replaced the salt with sea salt, all four soups would change. **So each program gets its own small kitchen.**

### Your first environment

```bash
python3 -m venv .venv
ls .venv
```

```text
bin
include
lib
lib64
pyvenv.cfg
```

`python3 -m venv` starts the module `venv`, and `.venv` is the name of the new directory. The dot makes it hidden, and nearly everybody uses this name. (If Ubuntu complains that `ensurepip` is missing, run `sudo apt install python3-venv`.)

| Inside | What it is |
| --- | --- |
| `bin` | `python`, `pip`, and the commands of the packages that you install |
| `lib` | The installed packages, in `lib/python3.14/site-packages` |
| `include` | For packages with parts in C. Usually empty |
| `lib64` | Only a link to `lib`, on some systems |
| `pyvenv.cfg` | A small text file: "I am an environment, and my real Python is there" |

Now install something into it:

```bash
.venv/bin/pip install rich
```

```text title="Example run"
Collecting rich
  Downloading rich-15.0.0-py3-none-any.whl.metadata (18 kB)
Collecting markdown-it-py>=2.2.0 (from rich)
  Downloading markdown_it_py-4.4.0-py3-none-any.whl.metadata (8.1 kB)
Collecting pygments<3.0.0,>=2.13.0 (from rich)
  Downloading pygments-2.21.1-py3-none-any.whl.metadata (2.5 kB)
Collecting mdurl~=0.1 (from markdown-it-py>=2.2.0->rich)
  Downloading mdurl-0.1.2-py3-none-any.whl.metadata (1.6 kB)
Downloading rich-15.0.0-py3-none-any.whl (310 kB)
Downloading pygments-2.21.1-py3-none-any.whl (1.3 MB)
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 1.3/1.3 MB 42.9 MB/s  0:00:00
Downloading markdown_it_py-4.4.0-py3-none-any.whl (100 kB)
Downloading mdurl-0.1.2-py3-none-any.whl (10.0 kB)
Installing collected packages: pygments, mdurl, markdown-it-py, rich

Successfully installed markdown-it-py-4.4.0 mdurl-0.1.2 pygments-2.21.1 rich-15.0.0
```

You wanted one package and got four. `rich` itself needs `markdown-it-py` and `pygments`, and `markdown-it-py` needs `mdurl`. These are **indirect** dependencies.

And now the decisive experiment:

```bash
.venv/bin/python -c "import rich; print('found:', rich.__file__)"
python3 -c "import rich"
```

```text
found: /home/mira/python/.venv/lib/python3.14/site-packages/rich/__init__.py
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import rich
ModuleNotFoundError: No module named 'rich'
```

(`-c` runs the text after it as a program.) The Python in the environment finds `rich`. The other one does not know anything about it. **Two kitchens.**

### Activate, for lazy fingers

Writing `.venv/bin/` each time is tedious. So there is a script:

```bash norun
source .venv/bin/activate
```

After it, the prompt begins with `(.venv)`, and `python` and `pip` mean the ones of the environment. `deactivate` ends this. It is valid only for this one terminal.

What does it do? Only this: it puts `.venv/bin` **at the beginning of `PATH`**. You know the rest from the Linux pages: the first hit wins. No magic, and nothing is "running".

```bash
echo "before: $(command -v python3)"
source .venv/bin/activate
echo "after:  $(command -v python3)"
```

```text title="Example run"
before: /usr/bin/python3
after:  /home/mira/python/.venv/bin/python3
```

```scene
title Two programs, two kitchens
p gear 0,0 "report.py" "Lena"
s gear 0,1.4 "sam.py" "Sam"
a folder 55,0 ".venv of the report" "rich 13"
b folder 55,1.4 ".venv of Sam" "rich 15"
g cloud 100,0.7 "PyPI" "all versions"
step Each project has its own directory `.venv`. | | hi a,b
step pip fetches packages from PyPI, and puts them into one of them. | g>a "rich 13" blue ; g>b "rich 15" green | hi g
step The report starts with its own Python and finds version 13. | p>a "import rich" blue | hi p,a
step Sam's program finds version 15. Neither one notices the other. | s>b "import rich" green | hi s,b
```

:::tip[First visit?]
Learn the two lines `python3 -m venv .venv` and `.venv/bin/pip install NAME`, and the rule **one environment for each project**. Then read about lock files, since you will meet them in every company. The part about uv shows the modern way to do all of this faster.
:::

## Why this matters

A team installed its tools "just quickly" with `sudo pip install` on a server. One of the packages brought a newer version of a library that the package manager of the distribution also used. From then on, `apt` ended with a traceback, and security updates did not work any more. Nobody noticed for five weeks.

Another team had no fixed versions. The pipeline built on Friday evening, without any change in the code, and the new image failed. A dependency of a dependency had published a new version one hour before. "We changed nothing" was true, and it was exactly the problem: they had left the decision to strangers.

## Objectives

After this page you can:

- create an environment, use it with and without activating, and delete it
- explain why Ubuntu refuses `pip install` outside an environment
- read and write version ranges
- explain the difference between "what I want" and "what exactly was installed"
- build the same environment on another machine, with checksums
- manage a project with uv
- judge the risk of a new dependency

## Prerequisites

- [Modules and packages](/programming/python/11-modules-and-packages/), above all `sys.path`
- [Users and packages on Linux](/linux/): `PATH`, `apt`

## Mental model

```mermaid
flowchart LR
  W["What I want<br/>rich, at least 14"] -->|"resolve"| L["Lock file<br/>exact versions of everything, with checksums"]
  L -->|"install"| E1["your computer"]
  L -->|"install"| E2["Sam's computer"]
  L -->|"install"| E3["the server"]
```

Remember three things and their owners:

1. **The wish:** a short list, written by a person, with ranges.
2. **The lock file:** a long list, written by a program, with exact versions. It goes into Git.
3. **The environment:** the installed files. It never goes into Git. You can delete it at any time and build it again.

## In depth

### Why Ubuntu says no

```bash norun
pip install rich
```

```text title="Example run"
error: externally-managed-environment

× This environment is externally managed
╰─> To install Python packages system-wide, try apt install
    python3-xyz, where xyz is the package you are trying to
    install.
```

The Python in `/usr/bin` belongs to the distribution. Tools of the system are written in it. If you replace a library there, you may break them, as in the story above. So Debian and Ubuntu have locked it. The text suggests `--break-system-packages`. The name says what it does. **Do not use it.** Make an environment.

| You want | You use |
| --- | --- |
| A library for your project | An environment, `pip` or `uv` |
| A finished tool for yourself, such as `httpie` | `uv tool install httpie`, or `pipx install httpie` |
| A library that a tool of the system needs | `apt install python3-NAME` |

### How does the environment work?

```bash
cat .venv/pyvenv.cfg | head -3
.venv/bin/python -c "import sys; print(sys.prefix); print(sys.base_prefix); print(sys.path[-1])"
```

```text title="Example run"
home = /usr/bin
include-system-site-packages = false
version = 3.14.6
/home/mira/python/.venv
/usr
/home/mira/python/.venv/lib/python3.14/site-packages
```

`home` is the directory of the real Python. `include-system-site-packages = false` means that the packages of the system are not visible in here.

`.venv/bin/python` is only a link to the real Python. When it starts, it finds `pyvenv.cfg` next to it. So it sets `sys.prefix` to the environment and searches for packages there. The standard library still comes from the original (`base_prefix`). This explains three things:

- An environment is small, since Python itself is not copied.
- In a program, `sys.prefix != sys.base_prefix` means "I am running in an environment".
- **You cannot move it.** The scripts in `bin` contain the full path in their first line. Delete it and create it again.

In a service of systemd, or in cron, nobody activates anything. Write the full path: `ExecStart=/opt/report/.venv/bin/python -m report`. That is all it needs.

### Look at what is there

```bash
.venv/bin/pip list
.venv/bin/pip show rich | sed -n "1,3p"
```

```text title="Example run"
Package        Version
-------------- -------
markdown-it-py 4.4.0
mdurl          0.1.2
pip            26.1.2
Pygments       2.21.1
rich           15.0.0
Name: rich
Version: 15.0.0
Summary: Render rich text, tables, progress bars, syntax highlighting, markdown and more to the terminal
```

| Command | What it does |
| --- | --- |
| `pip list` | All packages, with versions. `--outdated` shows only those with a newer version |
| `pip show NAME` | Details: license, directory, `Requires` (what it needs), `Required-by` (who needs it) |
| `pip freeze` | All packages in the form `name==version`, for a file |
| `pip check` | Checks whether all versions fit together |
| `pip uninstall NAME` | Removes one package, but not its dependencies |
| `pip download`, `pip cache` | Fetch without installing, and manage the local copies |

### Version numbers and ranges

Most projects count like this: `15.2.1` is **major**.**minor**.**patch**. A patch repairs, a minor adds, a major may break something. This is called *semantic versioning*. It is a promise by people, not a law of nature.

| You write | It means |
| --- | --- |
| `rich` | Any version, usually the newest |
| `rich==14.1.0` | Exactly this one |
| `rich>=14` | 14 or newer |
| `rich>=14,<16` | A range. The comma means "and" |
| `rich~=14.1` | "Compatible": at least 14.1, but below 15 |
| `rich~=14.1.0` | At least 14.1.0, but below 14.2 |
| `rich!=14.0.1` | Not this one, because it has a known bug |
| `httpx[http2]` | With the *extra* `http2`, so with additional packages |
| `tomli; python_version < "3.11"` | Only under this condition |

In the shell, put quotation marks around it: `pip install "rich>=14"`. Without them, `>` is a redirection, and you get a file with the name `=14`.

### The wish list and the exact list

The oldest and simplest way is a text file:

```bash
echo 'rich>=14,<16' > requirements.in
.venv/bin/pip install -q -r requirements.in
.venv/bin/pip freeze > requirements.txt
cat requirements.txt
```

```text title="Example run"
markdown-it-py==4.4.0
mdurl==0.1.2
Pygments==2.21.1
rich==15.0.0
```

- `requirements.in` is your wish: one line.
- `requirements.txt` is the photograph of what was installed: four exact lines. `-r` installs everything from a file.

On the other machine: `pip install -r requirements.txt`. Now both have exactly the same.

`pip freeze` has two weaknesses. It cannot tell what you wanted and what only came along. And it trusts that nobody has exchanged a file on the way. A real **lock file** solves both. This one is made by `uv`, which you will meet below (`pip-tools` can do the same). For now, install it into the environment with `.venv/bin/pip install uv`, and write `.venv/bin/uv` instead of `uv`:

```bash
uv pip compile -q --generate-hashes requirements.in | sed -n "1,12p"
```

```text title="Example run"
# This file was autogenerated by uv via the following command:
#    uv pip compile --generate-hashes requirements.in
markdown-it-py==4.4.0 \
    --hash=sha256:54aabf22be5c222fb6267aa11bed4c616658c7cee1ba0dc9bd87a1e3258395ad \
    --hash=sha256:fd3818d620986c906b06e15cd8d2013a55fe58c948ce1fe6f2ebf926145a0503
    # via rich
mdurl==0.1.2 \
    --hash=sha256:84008a41e51615a49fc9966191ff91509e3c40b939176e643fd50a5c2196b8f8 \
    --hash=sha256:bb413d29f5eea38f31dd4754dd7377d4465116fb207585f97bf925588687c1ba
    # via markdown-it-py
pygments==2.21.1 \
    --hash=sha256:25abec17e464ad42ce80606a0f2f9d9097c59868e168ec41f28620c1d74f15e6 \
```

- In the command, `-q` means "quiet", and `--generate-hashes` "write the checksums, too". (`sed` shows only the first lines.)
- `--hash=sha256:...` is the checksum of each allowed file. If one single bit is different, `pip` refuses to install it.
- `# via` tells you **why** a package is there. That is priceless when you ask, two years later, "who needs this?"

With `pip install --require-hashes -r requirements.txt`, a package without a checksum is an error. One single `--hash` in the file switches this on for **all** packages, also without the option. So it is all or nothing: either every package has its checksums, also the indirect ones, or none has.

```boxes
title The same project, three lists
row The wish
seg rich>=14,<16 | written by you, 1 line | purple
row The lock file
seg rich==15... , pygments==2... , ... | written by a program, with checksums | blue
row The environment
seg about 500 files | made by pip, never in Git | green
```

### When versions do not fit together

```bash
.venv/bin/pip install "rich==15.0.0" "markdown-it-py==2.1.0" 2>&1 | sed -n "/^ERROR: Cannot/,/depends on/p"
```

```text title="Example run"
ERROR: Cannot install markdown-it-py==2.1.0 and rich==15.0.0 because these package versions have conflicting dependencies.

The conflict is caused by:
    The user requested markdown-it-py==2.1.0
    rich 15.0.0 depends on markdown-it-py>=2.2.0
```

(`sed` shows only the important part.) Read it from the top: what you asked for, and who asked for something else. No version can satisfy both. Then there are only these ways:

1. Loosen your own wish. Is the fixed version really needed?
2. Update the package that has the old requirement.
3. Put the two parts into two environments, if they are separate programs.

On the internet you will find a fourth one: `pip install --no-deps`. It installs only this one package and does not look at its wishes at all. The message is gone, and the conflict is still there. It now comes back as a strange error while the program runs.

`pip` chooses versions for **everything together** only within one call. So always install from the complete list, and never "one more package" by hand, which nobody writes down.

### uv: everything in one tool

`uv` is a newer tool, written in Rust. It does the work of `venv`, `pip`, `pip-tools`, `pipx`, and it can even fetch Python itself. It is many times faster, since it keeps each file only once on the disk. You install it as described on [its page](https://docs.astral.sh/uv/getting-started/installation/), or in an environment with `pip install uv`.

```bash
uv init cup-report 2>&1
cd cup-report
uv add -q 'rich>=14'
ls -A
cat pyproject.toml
```

```text title="Example run"
Initialized project `cup-report` at `/home/mira/python/cup-report`
.git
.gitignore
.python-version
.venv
README.md
main.py
pyproject.toml
uv.lock
[project]
name = "cup-report"
version = "0.1.0"
description = "Add your description here"
readme = "README.md"
requires-python = ">=3.14"
dependencies = [
    "rich>=14",
]
```

`.git` is there because `uv init` also begins a Git repository. `main.py` is a first program that says hello, `README.md` is an empty description, and `.python-version` contains the Python version that uv should use.

| Command | What it does |
| --- | --- |
| `uv init NAME` | Creates a project with `pyproject.toml` |
| `uv add NAME` | Writes the wish into `pyproject.toml`, updates `uv.lock`, installs |
| `uv remove NAME` | The same in reverse, together with the dependencies that nobody else needs |
| `uv add --dev pytest` | Only for developers, not for the server |
| `uv lock` | Calculates `uv.lock` again. `--upgrade` takes newer versions of everything, `--upgrade-package h11` only of this one |
| `uv sync` | Makes `.venv` exactly as `uv.lock` says. Superfluous packages are removed |
| `uv run COMMAND` | Runs something in the environment, and does `sync` before it |
| `uv tree` | Shows who needs whom |
| `uv python install 3.13` | Fetches another Python version |
| `uvx ruff` | Runs a tool once, without installing it for good |

Still in the directory `cup-report`:

```bash
uv tree 2>/dev/null
head -4 uv.lock
```

```text title="Example run"
cup-report v0.1.0
└── rich v15.0.0
    ├── markdown-it-py v4.4.0
    │   └── mdurl v0.1.2
    └── pygments v2.21.1
version = 1
revision = 3
requires-python = ">=3.14"
```

(`version` and `revision` count the format of the lock file. They have nothing to do with the version of your project.)

**`pyproject.toml`** is the file for all settings of a project, and its table `[project]` is a standard. So `pip install .` understands it, too. `dependencies` is your wish, `uv.lock` the exact list for **all** systems, with checksums. Both go into Git. `.venv` does not: `uv` has put it into `.gitignore`.

On the server, use:

```bash norun
uv sync --locked --no-dev
```

`--locked` ends with an error if `uv.lock` does not fit `pyproject.toml`. So nobody calculates new versions in secret. `--no-dev` leaves out the tools for developers. In the pipeline, leave out `--no-dev`, because the tests need pytest.

There is a similar option with a dangerous difference: `--frozen` installs what `uv.lock` says and does **not** compare it with `pyproject.toml`. An outdated lock file then stays unnoticed.

One package has a security hole, and another one forbids the repaired version? As a temporary way out, uv can overrule the wish of the other package. Write this into `pyproject.toml`, test well, and write down when it can go away again:

```toml
[tool.uv]
override-dependencies = ["h11>=0.16"]
```

There is one more practical trick. A single script can carry its wish list in itself:

```python title="hello_rich.py" norun
# /// script
# requires-python = ">=3.12"
# dependencies = ["rich"]
# ///
from rich import print

print("[bold]Blue Cup[/bold]")
```

`uv run hello_rich.py` reads the comment, creates an environment in the background, and starts the script. (The `print` of `rich` replaces the normal one here. It understands marks such as `[bold]` for bold text.)

Now go back with `cd ..`. The rest of the page belongs in the directory above.

### Updating: neither never nor always

- **Never update:** the known security holes stay open, and after three years, the jump is so large that nobody dares it.
- **Always take the newest:** your pipeline breaks whenever strangers publish something.

In between lies the usual way: fixed versions in the lock file, and a robot (Dependabot or Renovate) that proposes **small updates regularly** as a pull request. Your tests decide. Many teams wait some days before they take a new version, since most hijacked packages are found in the first days. In uv, this is `exclude-newer`.

### Foreign code is foreign code

`pip install` downloads code from strangers and runs it with **your** rights: at the latest at `import`, and for packages without a finished *wheel* already during the installation. (A wheel, `.whl`, is a finished package that is only unpacked. An `sdist`, `.tar.gz`, is source code that must be built.) What has really happened, more than once:

- **Typing mistakes:** somebody publishes `reqeusts` and waits for people with fast fingers.
- **Hijacked accounts:** a popular package gets a new version that sends environment variables to a stranger.
- **Confused names:** your company has an internal package `cup-tools`. A stranger publishes one with the same name on PyPI, with a higher version. If your pip searches in both places, the stranger wins.

Before you add a package, ask yourself:

1. Do I need it? The standard library can do a lot, and ten lines of your own need no updates.
2. Is the name right, letter by letter? Copy it from the official page of the project.
3. Is it alive? When was the last version, how many people work on it?
4. How much comes along? Look at `uv tree`.

`pip-audit` compares your list with a database of known security holes: `uvx pip-audit -r requirements.txt`. It belongs into the pipeline.

```fact
Eleven lines once stopped half of the web.
In the world of JavaScript, the author of a tiny package that fills a text up with spaces on the left removed it from the public index. Thousands of builds failed within minutes, because they needed it somewhere deep in their tree. Python has the same function built in: `"7".rjust(3)`.
```

## Worked example

**Problem:** you get Sam's program as a directory with one file. It should run on beans every night, and in one year, it should still do so.

1. **What does it need?** Read the imports.

   ```python title="sam.py"
   import json
   import sys

   from rich.table import Table
   from rich.console import Console

   table = Table("branch", "sales")
   for branch, sales in json.loads(sys.argv[1]).items():
       table.add_row(branch, str(sales))
   Console(width=40).print(table)
   ```

   `Table` gets the headlines of the columns, and `add_row` one row, as texts. `Console(width=40)` draws it, at most 40 characters wide.

   `json` and `sys` are in the standard library. `rich` is not. How do you find out? `python3 -c "import sys; print('json' in sys.stdlib_module_names)"` prints `True`.

2. **Which version?** Ask Sam for `pip show rich`. Without an answer: take the newest one, test it, and write it down.
3. **Wish and lock file:**

   ```bash
   echo 'rich>=14,<16' > requirements.in
   uv pip compile -q --generate-hashes requirements.in -o requirements.txt
   grep -c -- '--hash' requirements.txt
   ```

   ```text title="Example run"
   8
   ```

   Two checksums for each package: one for the wheel, one for the source code.
4. **Prove it with a fresh environment.** Not in your old one, where perhaps something is lying around:

   ```bash
   rm -rf .venv
   python3 -m venv .venv
   .venv/bin/pip install -q --require-hashes -r requirements.txt
   .venv/bin/python sam.py '{"station": 1000, "harbour": 400}'
   ```

   ```text
   ┏━━━━━━━━━┳━━━━━━━┓
   ┃ branch  ┃ sales ┃
   ┡━━━━━━━━━╇━━━━━━━┩
   │ station │ 1000  │
   │ harbour │ 400   │
   └─────────┴───────┘
   ```

5. **Into Git** go `sam.py`, `requirements.in`, `requirements.txt` and a `.gitignore` with the line `.venv/`.
6. **The nightly job** calls `/opt/sam/.venv/bin/python /opt/sam/sam.py`, with full paths.

## Demo lab

Files are in
[`labs/programming/python/17-environments`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/17-environments).

1. `./setup.sh ~/python/lab17` creates a project with one file, `size.py`. It prints a number of bytes in a readable form. It needs the package `humanize`.
2. In this directory, create an environment with the name `.venv`.
3. Write `requirements.in` with one line: `humanize`, at least version 4, below 5.
4. Create `requirements.txt` with exact versions **and checksums**. You can use `uv pip compile` as above. (`.venv/bin/pip install uv` gives you the command `.venv/bin/uv`.)
5. Install from `requirements.txt` into the environment.
6. Run `.venv/bin/python size.py 40000000000`. Expected: `40.0 GB`.
7. Write a `.gitignore`, so that `.venv` never gets into Git.
8. `python3 check.py ~/python/lab17`. Expected: `6 of 6 correct`.
9. Now the proof: delete `.venv`, and build it again from the files. Run the check once more.

<details>
<summary>Solution</summary>

```bash norun
cd ~/python/lab17
python3 -m venv .venv
echo 'humanize>=4,<5' > requirements.in
.venv/bin/pip install uv
.venv/bin/uv pip compile --generate-hashes requirements.in -o requirements.txt
.venv/bin/pip install --require-hashes -r requirements.txt
.venv/bin/python size.py 40000000000
echo '.venv/' > .gitignore
```

For step 9:

```bash norun
rm -r .venv
python3 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements.txt
```

This time, `uv` is not in it, since it was never on the list. That is right: it is a tool, not a dependency of the program.

</details>

## Exercises

**Recall**

1. What does `activate` change?
2. Which of these go into Git: `.venv`, `pyproject.toml`, `uv.lock`, `requirements.in`?
3. What is an indirect dependency?

**Apply**

4. Write the requirement: `httpx`, at least 0.27, but not a new major or minor version above 0.x that could break something, so below 1.
5. How do you find out who needs the package `mdurl`? Name one way with pip and one with uv.
6. Write the lines that build an environment for a program in `/opt/report` on a server and start it, without `activate`.

**Troubleshoot**

7. `pip install rich` works, and directly after it, `python3 report.py` says `No module named 'rich'`. What do you check?
8. After `mv project new-project`, `.venv/bin/pip` says `cannot execute: required file not found`. Why, and what do you do?
9. In your directory, there is suddenly a file with the name `=2`. Where does it come from?

**Design**

10. A colleague says: "Lock files are a nuisance. With `>=`, we always have the latest security." Answer.
11. For filling texts up to a width, somebody suggests a package with 40 stars and one author. What do you say?
12. A company has 60 internal programs. Would you give them one common environment on a server?

<details>
<summary>Solutions</summary>

1. It puts the directory `bin` of the environment at the beginning of `PATH`, for this terminal, and changes the prompt.
2. All except `.venv`.
3. A package that you did not ask for, but that one of your packages needs.
4. `httpx>=0.27,<1`. Projects that begin with 0 may break something in each minor version, so `httpx~=0.27.0` is more careful.
5. `pip show mdurl` shows `Required-by: markdown-it-py`. With uv, `uv tree --invert --package mdurl`, or the `# via` in the compiled file.
6. ```bash norun
   python3 -m venv /opt/report/.venv
   /opt/report/.venv/bin/pip install --require-hashes -r /opt/report/requirements.txt
   /opt/report/.venv/bin/python /opt/report/report.py
   ```

7. Whether both belong to the same Python: `command -v pip` and `command -v python3`, or `pip --version`, which shows its directory. The safest form is `python3 -m pip install ...`, since then the same Python is used for sure.
8. The first line of the scripts contains the old path. Delete `.venv` and create it again from the lock file.
9. From `pip install rich>=2` without quotation marks. The shell read `>` as a redirection.
10. With `>=`, you do not get the latest at any time, but only when somebody installs, and then unseen and without a test. A lock file with a robot that proposes updates gives you both: new versions, and a decision.
11. `rjust`, `ljust` and f-strings can do it. Every dependency costs updates, risk, and time for reading.
12. No. An update for one could break 59 others, and nobody would dare to update anything. One environment each, or one container each.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory, run `./break.sh ~/python/lab17b`. It creates a project whose environment was built by somebody else.

**What Lena reports:** "`.venv/bin/pip` does not even start. And when I repair one thing, the next one comes. It should show the size of our backup."

At the end, `.venv/bin/python size.py 1500000` should print:

```text title="Example run"
1.5 MB
```

<details>
<summary>Solution</summary>

1. `cannot execute: required file not found`. `head -1 .venv/bin/pip` shows a path that does not exist. The project was moved after the environment was built. Delete `.venv` and create it again: `python3 -m venv .venv`.
2. `.venv/bin/pip install -r requirements.txt` says `No matching distribution found for humanize==4.99.0`. Before it, there is a list of all versions that exist. Choose one of them, for example with `humanize>=4,<5`, and write down the exact version afterwards.
3. `AttributeError: module 'humanize' has no attribute 'naturalsize'`. In the project directory, there is a file `humanize.py`, "notes about humanize". It comes before the installed package in `sys.path`. Rename it to `notes.txt`. `python -c "import humanize; print(humanize.__file__)"` would have shown it at once.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a virtual environment?
- A virtual machine with Python
+ A directory with its own packages and a link to Python
- A container
! Nothing is running. It is only a directory.

? What does `source .venv/bin/activate` change?
+ The order in `PATH`, for this terminal
- The Python of the whole system
- The files of your program
! The first hit in `PATH` wins.

? Ubuntu says `externally-managed-environment`. What do you do?
- Use `--break-system-packages`
- Use `sudo pip install`
+ Create an environment
! The Python in `/usr/bin` belongs to the system.

? Type the pip command that shows whether all installed versions fit together.
= pip check
= python3 -m pip check
= .venv/bin/pip check
! It reads what each package requires and compares it with what is there.

? What does `rich>=14,<16` mean?
- 14 or 16
+ At least 14, and below 16
- Everything except 15
! The comma means "and".

? What is the job of a lock file?
+ To write down the exact versions of all packages, also the indirect ones
- To forbid the installation of packages
- To protect the environment with a password
! It is written by a program, and it goes into Git.

? Why do checksums stand in it?
- So that the download is faster
- So that the versions can be sorted
+ So that nobody can exchange a package unnoticed
! One different bit, and the installation stops.

? Type the uv command that makes the environment exactly as the lock file says.
= uv sync
= uv sync --locked
= uv sync --frozen
! It also removes packages that are not on the list. Best with `--locked`, so that an outdated lock file is noticed.

? You have renamed the project directory, and now `.venv` is broken. What do you do?
- Repair the paths by hand
+ Delete it and build it again
- Rename the directory back forever
! An environment can always be thrown away.

? What can a package do while you install or import it?
+ Everything that you can do
- Only things in its own directory
- Nothing, it is only data
! It is foreign code with your rights. So choose with care.
```

## Common mistakes

- **`sudo pip install`.** Never.
- **`.venv` in Git.** Thousands of files that do not work on another machine.
- **Installing by hand, and not writing it down.** "It works on my machine" begins exactly here.
- **Only `pip freeze`, without a wish list.** After one year, nobody knows what was wanted.
- **A test in the old environment.** Only a fresh one proves that the list is complete.

## In production

- **In a container,** the image is already a kitchen of its own. Many people still use an environment in it, since it can be copied as one directory from a build step to the final image. More in stage 7.
- **An internal index** (Artifactory, Nexus, or the registries of the cloud providers) keeps copies of all packages that were ever used. Builds work even if PyPI does not, or if an author deletes something.
- **An SBOM**, a list of all ingredients, is made from the lock file. If a new security hole is published, you ask the list, not 60 teams.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/01-first-program/) | No environment. `go.mod` is the wish, `go.sum` contains the checksums, and all versions lie side by side in one cache. The finished program contains everything |
| [Rust](/programming/rust/01-first-program/) | `Cargo.toml` and `Cargo.lock`, from the first day of the language. uv has copied much from it |
| JavaScript | `package.json`, `package-lock.json`, and one directory `node_modules` for each project, without activating |

## Oral questions

1. *What is a virtual environment, and how does it work?* Strong answer: a directory, link to Python, `pyvenv.cfg`, `sys.prefix`, `PATH`. ([How does the environment work?](#how-does-the-environment-work))
2. *Requirements with ranges, or with exact versions?* Strong answer: both, for two purposes: wish and lock. ([The wish list and the exact list](#the-wish-list-and-the-exact-list))
3. *How do you make sure that the pipeline installs the same as you?* Strong answer: lock file in Git, `--locked` or `--require-hashes`, a fresh environment. ([uv](#uv-everything-in-one-tool))
4. *Which risks does a new dependency bring?* Strong answer: foreign code, names, hijacked accounts, updates, indirect packages. ([Foreign code](#foreign-code-is-foreign-code))
5. *How often do you update?* Strong answer: small, regular, automatic proposals, tests decide, urgent ones for security. ([Updating](#updating-neither-never-nor-always))

## Cheat sheet

| Task | venv and pip | uv |
| --- | --- | --- |
| Environment | `python3 -m venv .venv` | `uv venv`, or automatic |
| Add a package | `requirements.in`, then install | `uv add NAME` |
| Lock file | `pip-compile --generate-hashes` | `uv lock` |
| Install exactly | `pip install --require-hashes -r requirements.txt` | `uv sync --locked` |
| Run | `.venv/bin/python x.py` | `uv run x.py` |
| Who needs it? | `pip show NAME` | `uv tree --invert --package NAME` |
| Newer versions | `pip list --outdated` | `uv lock --upgrade` |
| Security holes | `pip-audit` | `uvx pip-audit` |
| A tool for yourself | `pipx install NAME` | `uv tool install NAME` |

## Primary sources

- [`venv`](https://docs.python.org/3/library/venv.html)
- [Python Packaging User Guide](https://packaging.python.org/), with the rules for [version ranges](https://packaging.python.org/en/latest/specifications/version-specifiers/)
- [pip: secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/)
- [uv documentation](https://docs.astral.sh/uv/)

```next
Every program has its own kitchen, and you can build it again on any machine, bit by bit.
Sam changes one line in `bill`, "a tiny improvement". Now you want to know whether the other 30 cases are still right. You could type them all in by hand. Again. For each change.
/programming/python/18-testing/ | Testing
```
