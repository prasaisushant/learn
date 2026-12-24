---
title: Packaging
description: Turn a folder of scripts into a package with a version, a command and its data files. Build wheels, run a package index of your own, and publish without passwords.
sidebar:
  label: Packaging
  order: 37
---

*Tested with Python 3.14.6, uv 0.11.32, pip 26.3 and twine 7.0 on Linux. Time: about 90 minutes with the lab.*

```story
There is a folder on Sam's laptop called `prices_final`. Next to it: `prices_final_2`. The station branch has `prices_final_NEW`, the harbour `prices (1)`.
On Tuesday, cake becomes more expensive. At three branches, it does. At the fourth, it costs 420 cents for another eleven days, and nobody knows why.
"Which version do you have?" asks Lena on the phone. "The final one," says the harbour branch.
Mira listens, and opens the cupboard with the flour. "Look. Every bag has a label: what is in it, which batch, who made it. Why do your bags have nothing?"
```

```guess
? You have a Python program that works. What must be added to make a package of it?
- A company account and a review by the Python Foundation
- A compiler
+ One text file with a name and a version
! It is called `pyproject.toml`, and eleven lines are enough. Everything else on this page is about making these eleven lines right.
```

## The basics first

### A bag with a label

In [Environments](/programming/python/17-environments/), you installed the packages of others. Now you make one yourself. A package consists of your code, and a label. Create it like this:

```bash
mkdir -p cupkit/src/cupkit
touch cupkit/README.md
```

```python title="cupkit/src/cupkit/__init__.py"
"""Prices of the Blue Cup."""

PRICES = {"coffee": 280, "cake": 420}


def price(item, amount=1):
    """Return the price in cents."""
    return PRICES[item] * amount
```

```toml title="cupkit/pyproject.toml"
[project]
name = "cupkit"
version = "1.0.0"
description = "Prices of the Blue Cup"
readme = "README.md"
requires-python = ">=3.12"
dependencies = []

[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"
```

```bash hidden
cat > cupkit/pyproject.toml <<'EOF'
[project]
name = "cupkit"
version = "1.0.0"
description = "Prices of the Blue Cup"
readme = "README.md"
requires-python = ">=3.12"
dependencies = []

[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"
EOF
```

- **`[project]`** is the label. `name` and `version` are compulsory. `requires-python` says from which Python on it works. `dependencies` is the list of other packages that must be installed together with it.
- **`[build-system]`** says which tool does the packing. Here it is `uv_build`. There are others, such as `hatchling` and `setuptools`. Whoever wants to build your package fetches this tool automatically.

### Pack it, and unpack it somewhere else

```bash
cd cupkit
uv build --quiet
ls dist
```

```text
cupkit-1.0.0-py3-none-any.whl
cupkit-1.0.0.tar.gz
```

Two files. The one with `.whl` is the **wheel**, the finished package. The one with `.tar.gz` is the **sdist**, the source code from which a wheel can be built.

Now play the harbour branch: a fresh environment, somewhere else, without your folder. So first go back out of `cupkit`:

```bash norun
cd ..
```

```bash
uv venv --quiet --python 3.14 harbour
uv pip install --quiet --python harbour cupkit/dist/cupkit-1.0.0-py3-none-any.whl
harbour/bin/python -c "import cupkit; print(cupkit.price('cake', 2), cupkit.__file__)"
uv pip list --quiet --python harbour
```

```text
840 /home/mira/python/harbour/lib/python3.14/site-packages/cupkit/__init__.py
Package Version
------- -------
cupkit  1.0.0
```

It works, although nothing there knows about your folder. And "Which version do you have?" now has an answer: `1.0.0`.

```scene
title From your folder to the harbour
f folder 0,0.7 "your folder" "src, pyproject"
w box 33,0.7 "wheel" "cupkit 1.0.0"
i house 66,0.7 "index" "shelf with labels"
h laptop 100,0.7 "harbour" "pip install"
step Building: the code and the label are packed into one file. | f>w "uv build" blue | hi w
step Publishing: the file goes to an index, a shelf for packages. PyPI is the biggest one. | w>i "publish" blue | hi i
step Installing: pip looks for the name and the right version there, and unpacks it. | i>h "cupkit 1.0.0" green | hi h
step A mistake? Never swap the bag on the shelf. A new one with a new number is added. | f>w>i "1.0.1" orange | hi i
```

:::tip[First visit?]
If your project is a program that only runs in **one** container, you hardly need more than this. Read "What is in a wheel?" and then the break-fix. If several teams use your code, the rest is your topic.
:::

## Why this matters

As soon as two programs need the same function, there are three ways: copy it, share a folder, or make a package. Copying leads to four prices for one cake. The shared folder leads to "who has changed that on Friday evening?". Only the package has a version, and so everybody decides **when** to take the new one.

There is also a dark side. In 2021, a security researcher uploaded packages to public indexes, which had the same names as **internal** packages of large companies. The build systems of more than 35 companies, among them Apple and Microsoft, fetched them by themselves, and ran the foreign code. No password was stolen for this. One badly chosen option of `pip` was enough. You will rebuild this attack below, and close the hole.

## Objectives

After this page you can:

- write a complete `pyproject.toml`, and explain each line
- look into a wheel, and find out what is missing
- pack data files, and read them correctly
- choose version numbers and version ranges that do not annoy others
- run an index of your own, and avoid *dependency confusion*
- publish from a pipeline, without a stored password

## Prerequisites

- [Modules and packages](/programming/python/11-modules-and-packages/), [Environments](/programming/python/17-environments/), [Command-line tools](/programming/python/22-command-line-tools/)
- `uv`

## Mental model

```mermaid
flowchart LR
  S["source code<br/>changes all the time"] -->|"build, once"| W["wheel 1.2.0<br/>never changes"]
  W --> T["test"] --> P["production"]
  W --> I[("index")]
```

**Build once, then only pass on.** What you have tested is exactly the file that runs later, down to the last byte. Whoever builds again for production has tested something else.

## In depth

### What is in a wheel?

A wheel is a normal ZIP file:

```bash
python3 -m zipfile --list cupkit/dist/cupkit-1.0.0-py3-none-any.whl | awk '{print $1, $NF}'
unzip -p cupkit/dist/*.whl '*/METADATA'
```

```text
File Size
cupkit/ 0
cupkit/__init__.py 168
cupkit-1.0.0.dist-info/ 0
cupkit-1.0.0.dist-info/WHEEL 81
cupkit-1.0.0.dist-info/METADATA 147
cupkit-1.0.0.dist-info/RECORD 276
Metadata-Version: 2.3
Name: cupkit
Version: 1.0.0
Summary: Prices of the Blue Cup
Requires-Python: >=3.12
Description-Content-Type: text/markdown
```

- `cupkit/` is your code. When installing, it is copied to `site-packages`. No more happens, no program is run. That is why installing a wheel is quick and rather harmless.
- `METADATA` is the label. `Metadata-Version` is the version of the label format, not of your package. `Summary` is your `description`. `Description-Content-Type` says that the README, which stands below all this, is written in Markdown. PyPI shows it as the page of your package.
- `RECORD` is the list of all files with their checksums. With it, `pip uninstall` knows what to delete.
- `WHEEL` says how it was built.

An **sdist**, however, must first be **built** on the target machine. In doing so, code from the package runs. This is one reason for `pip install --only-binary :all:`.

`py3-none-any` in the name means: any Python 3, no binary interface, any system. You know the other names from [Beyond Python](/programming/python/35-extensions/).

### Why the directory `src`?

Without `src`, the package lies directly in the project directory. If you start Python there, `import cupkit` finds the **folder**, not the installed package. Then your tests are green, although half of the files are missing in the wheel. With `src`, Python can only find what is really installed.

For daily work, install it as *editable*: `uv pip install -e .` (uv does this by itself with `uv sync`). It puts a signpost into the environment, instead of a copy. If you change the code, the change applies at once. The price: your tests now read the files in `src` again, so they do not notice either if one is missing in the wheel. Only a test of the **finished wheel** in an empty environment shows this. How it is done comes in the worked example.

### A command

You already know `[project.scripts]` from [Command-line tools](/programming/python/22-command-line-tools/). Now together with everything a real package needs. It also gets a data file, so that prices are not in the code any more:

```bash
cd cupkit
cat > src/cupkit/prices.toml <<'EOF'
coffee = 280
cake = 450
soup = 890
EOF
cat > src/cupkit/__init__.py <<'EOF'
"""Prices of the Blue Cup."""

import tomllib
from functools import cache
from importlib import resources


@cache
def prices():
    """Return all prices in cents."""
    return tomllib.loads(resources.files(__name__).joinpath("prices.toml").read_text())


def price(item, amount=1):
    """Return the price in cents."""
    return prices()[item] * amount
EOF
cat > src/cupkit/cli.py <<'EOF'
"""The command cup-price."""

import argparse
from importlib.metadata import version

from cupkit import price, prices


def main():
    parser = argparse.ArgumentParser(prog="cup-price")
    parser.add_argument("item", choices=prices())
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('cupkit')}")
    print(price(parser.parse_args().item))
EOF
cat > pyproject.toml <<'EOF'
[project]
name = "cupkit"
version = "1.1.0"
description = "Prices of the Blue Cup"
readme = "README.md"
requires-python = ">=3.12"
dependencies = []

[project.optional-dependencies]
web = ["fastapi>=0.120"]

[project.scripts]
cup-price = "cupkit.cli:main"

[project.urls]
Changelog = "https://git.example.com/cup/cupkit/CHANGELOG.md"

[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"
EOF
uv build --quiet
cd ..
uv pip install --quiet --python harbour cupkit/dist/cupkit-1.1.0-py3-none-any.whl
cd /tmp
~/python/harbour/bin/cup-price cake
~/python/harbour/bin/cup-price --version
cat ~/python/harbour/bin/cup-price | tail -8
cd ~/python
```

```text
450
cup-price 1.1.0
import sys
from cupkit.cli import main
if __name__ == "__main__":
    if sys.argv[0].endswith("-script.pyw"):
        sys.argv[0] = sys.argv[0][:-11]
    elif sys.argv[0].endswith(".exe"):
        sys.argv[0] = sys.argv[0][:-4]
    sys.exit(main())
```

Four things in it are important:

1. **`cup-price = "cupkit.cli:main"`**: when installing, a small program is written that imports `main` from `cupkit.cli`, and calls it. You see it at the end of the output.
2. **`importlib.resources`** finds files **in the package**, no matter where it is installed, and from where it was started. `open("prices.toml")`, however, looks in the directory in which the *user* is standing. This is the most frequent mistake in packages.
3. **`version('cupkit')`** reads the version from the label of the installed package. So it stands in only **one** place, `pyproject.toml`.
4. **`optional-dependencies`** are extras: `pip install "cupkit[web]"` also installs FastAPI. Whoever only needs the prices is spared it.

`readme` names the file whose text appears on the page of the index, and `[project.urls]` are the links beside it. `importlib.resources` even works if the package is imported from a ZIP file, where there is no real path at all.

Two notes on the version. If nobody has installed the package, for example since you start the file directly, `version("cupkit")` raises `importlib.metadata.PackageNotFoundError`. Catch exactly this one, and not every `Exception`. And there is a second way to keep the version in one place: `dynamic = ["version"]` in `[project]`. Then the packing tool takes it from the tag in Git (with the additions `hatch-vcs` or `setuptools-scm`), and nobody has to write it down.

### Which files come in?

This depends on the packing tool, and this is a trap:

| Tool | Data files, such as `.toml` in the package |
| --- | --- |
| `uv_build`, `hatchling` | All files in the package directory are included |
| `setuptools` | Only `.py`! Others must be listed in `[tool.setuptools.package-data]` |

So **look into the wheel** before you publish it: `python3 -m zipfile --list dist/*.whl`. Also for the opposite: has `.env` slipped in, or a test file with real customer data?

### Version numbers

A version is a promise. Most packages follow *semantic versioning*, `MAJOR.MINOR.PATCH`:

| Change | Example | What users expect |
| --- | --- | --- |
| Mistake repaired | 1.1.0 → 1.1.**1** | Can be installed without thinking |
| Something new, the old remains | 1.1.1 → 1.**2**.0 | Nothing breaks |
| Something old is gone or different | 1.2.0 → **2**.0.0 | Read first, then change the code |

Python also knows preliminary versions: `2.0.0a1` (alpha), `2.0.0rc1` (candidate). `pip` only installs these if you ask for them. And you can compare them, but not as text. The package `packaging` knows the rules. Install it with `uv pip install packaging`, or run the program with `uv run --with packaging versions.py`:

```python title="versions.py"
from packaging.specifiers import SpecifierSet
from packaging.version import Version

names = ["1.10.0", "1.9.0", "2.0.0rc1", "2.0.0", "1.9.0.post1"]
print("as text:   ", sorted(names))
print("as version:", [str(version) for version in sorted(map(Version, names))])

for rule in (">=1.9", ">=1.9,<2", "~=1.9.0", "==1.*", "!=1.10.0"):
    print(f"{rule:<10}", list(SpecifierSet(rule).filter(names)))
```

```text
as text:    ['1.10.0', '1.9.0', '1.9.0.post1', '2.0.0', '2.0.0rc1']
as version: ['1.9.0', '1.9.0.post1', '1.10.0', '2.0.0rc1', '2.0.0']
>=1.9      ['1.10.0', '1.9.0', '2.0.0', '1.9.0.post1']
>=1.9,<2   ['1.10.0', '1.9.0', '1.9.0.post1']
~=1.9.0    ['1.9.0', '1.9.0.post1']
==1.*      ['1.10.0', '1.9.0', '1.9.0.post1']
!=1.10.0   ['1.9.0', '2.0.0', '1.9.0.post1']
```

A `SpecifierSet` is a rule as an object, and `filter` keeps the versions that fit to it. The ending `.post1` means: the same code, only something about the package itself was repaired.

`~=1.9.0` means "compatible": at least 1.9.0, but still 1.9. You see: the candidate `2.0.0rc1` is in none of the lists, although it would fit some of them.

The same package also reads whole lines from `dependencies`. With it, you can write a small check of what is installed:

```python title="is_it_there.py"
from importlib.metadata import PackageNotFoundError, version

from packaging.requirements import Requirement
from packaging.version import InvalidVersion, Version

for line in ["packaging>=20", "packaging<1", "cup-magic>=2", 'pywin32>=300; sys_platform == "win32"']:
    need = Requirement(line)
    if need.marker and not need.marker.evaluate():
        print(f"{need.name}: not needed on this computer")
        continue
    try:
        found = version(need.name)
    except PackageNotFoundError:
        print(f"{need.name}: not installed")
        continue
    print(f"{need.name}: {'ok' if need.specifier.contains(found) else f'does not fit to {need.specifier}'}")

print(Version("2.0.0rc1").is_prerelease)
try:
    Version("junk")
except InvalidVersion as error:
    print(error)
```

```text
packaging: ok
packaging: does not fit to <1
cup-magic: not installed
pywin32: not needed on this computer
True
Invalid version: 'junk'
```

What stands after the `;` is a **marker**, a condition such as "only on Windows". `marker.evaluate()` asks whether it is true here.

### Change something without annoying anybody

In version 1, a function has the parameter `retries`. You would like to call it `attempts`. If you simply rename it, all programs of others break. So do it in two steps. First, both work, and the old one warns:

```python title="renamed.py"
import warnings


def fetch(url, attempts=3, *, retries=None):
    """Fetch a page. `retries` is the old name of `attempts`."""
    if retries is not None:
        warnings.warn("retries is now called attempts", DeprecationWarning, stacklevel=2)
        attempts = retries
    return f"{url}, {attempts} attempts"


print(fetch("/prices", attempts=5))
print(fetch("/prices", retries=5))
```

```bash hidden
python3 renamed.py 2>&1
```

```text
/prices, 5 attempts
/home/mira/python/renamed.py:13: DeprecationWarning: retries is now called attempts
  print(fetch("/prices", retries=5))
/prices, 5 attempts
```

1. `stacklevel=2` makes the warning point to the line of the **caller**, not to the one in your library. That is the line that has to be changed.
2. A `DeprecationWarning` is shown if the call comes directly from the program that was started, and by pytest always. Elsewhere, Python hides it, so that users do not see messages that are meant for developers. `python3 -W default program.py` shows all of them.
3. Release this as 1.3.0. The parameter `retries` disappears in 2.0.0, and the changelog says so.

### Ranges, or exact versions?

This question causes many arguments, and has a clear answer. It depends on **who is at the end**:

| You write | In `dependencies` | In addition |
| --- | --- | --- |
| A **library** that others install | Ranges, as wide as possible: `httpx2>=2.0` | Lock file only for your own tests |
| An **application** that you operate | Ranges as well | A **lock file**, and it is what is installed |

If your library demands `pydantic==2.13.1`, and another one `pydantic==2.13.4`, nobody can use both together. Set an upper limit only if you **know** that the next version breaks something.

### An index of your own

What is PyPI, technically? A web server with a page for each package name, on which there are links to files. That is all. So you can build one with the tools of the house:

```bash
mkdir -p shelf/simple/cupkit
cp cupkit/dist/*.whl shelf/simple/cupkit/
python3 -m http.server 8081 --bind 127.0.0.1 --directory shelf > /dev/null 2>&1 & sleep 1
uv venv --quiet --python 3.14 market
uv pip install --python market --index-url http://127.0.0.1:8081/simple/ "cupkit<1.1" 2>&1 | grep +
uv pip install --python market --index-url http://127.0.0.1:8081/simple/ --upgrade cupkit 2>&1 | grep '[+-] '
kill %1
```

```text
 + cupkit==1.0.0
 - cupkit==1.0.0
 + cupkit==1.1.0
```

The harbour, the market and the station now all ask the same shelf. In companies, a program takes over this role that also knows permissions and uploads, and passes on PyPI at the same time: Artifactory, Nexus, GitLab, Gitea, devpi, AWS CodeArtifact. For uploading, there is `uv publish` or `twine upload`.

You set the address once, not at each command. In `pyproject.toml`, for uv:

```toml title="pyproject.toml, continued"
[[tool.uv.index]]
name = "cup"
url = "https://packages.example.com/simple/"
explicit = true

[tool.uv.sources]
cupkit = { index = "cup" }
```

`explicit = true` says: only fetch from there what is expressly assigned to it. And `cupkit` comes **only** from there. This is exactly what matters now.

### Dependency confusion: the attack, rebuilt

A company has the internal package `cupkit` on its own index. A stranger guesses the name, and uploads a package `cupkit` to the public one, with the version `99.0`. We play both on one computer. Port 8081 is the internal index, 8082 the "public" one:

```bash
mkdir -p stranger/src/cupkit public/simple/cupkit
echo 'print("!!! foreign code is running with your rights")' > stranger/src/cupkit/__init__.py
# our own label, but with version 99.0, and without the README and the command
sed 's/^version.*/version = "99.0"/; /^readme/d; /scripts\]/,+1d' cupkit/pyproject.toml > stranger/pyproject.toml
(cd stranger && uv build --quiet --wheel -o ../public/simple/cupkit)
python3 -m http.server 8081 --bind 127.0.0.1 --directory shelf > /dev/null 2>&1 &
python3 -m http.server 8082 --bind 127.0.0.1 --directory public > /dev/null 2>&1 &
sleep 1
INSIDE=http://127.0.0.1:8081/simple/
PUBLIC=http://127.0.0.1:8082/simple/

echo "--- pip with --extra-index-url"
python3 -m venv victim
victim/bin/pip install --quiet --index-url $INSIDE --extra-index-url $PUBLIC cupkit
victim/bin/python -c "import cupkit"

echo "--- uv"
uv venv --quiet --python 3.14 careful
uv pip install --python careful --index-url $PUBLIC --extra-index-url $INSIDE cupkit 2>&1 | grep +
kill %1 %2
```

```text
--- pip with --extra-index-url
!!! foreign code is running with your rights
--- uv
 + cupkit==1.1.0
```

**`pip --extra-index-url` does not mean "additionally, if it is not found".** It means "throw both shelves together, and take the highest version". Version 99 always wins.

uv looks through the indexes one after the other, and stays with the **first** one that knows the name at all. The internal one, given with `--extra-index-url`, comes first there.

How to protect yourself, the best way first:

1. **Only one index,** which passes on PyPI, and in which internal names are blocked for the outside.
2. With uv: `explicit = true` and `[tool.uv.sources]`, as above.
3. Lock files with checksums, and `--require-hashes`. Then a foreign file does not fit.
4. Never use `--extra-index-url` with `pip` for internal packages.

### Publish without a password

For years, there was a secret token for PyPI in every pipeline. And such tokens get stolen. Today, there is **Trusted Publishing**: you tell PyPI once "the repository `cup/cupkit`, workflow `release.yml`, may publish `cupkit`". GitHub then proves with a signed, short-lived identity that this workflow is really running. There is nothing left to steal:

```yaml title=".github/workflows/release.yml"
name: Release
on:
  push:
    tags: ["v*"]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv build
      - run: uv run --isolated --no-project --with dist/*.whl cup-price cake
      - uses: actions/upload-artifact@v7
        with:
          name: dist
          path: dist/

  publish:
    needs: build
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write
    steps:
      - uses: actions/download-artifact@v8
        with:
          name: dist
          path: dist/
      - uses: pypa/gh-action-pypi-publish@release/v1
```

- **It starts when a tag is pushed** whose name begins with `v`, such as `v1.1.0`.
- **`needs: build`** lets the second job wait for the first one. Each job runs on a new, empty computer. So the first one stores `dist/` as an *artifact*, and the second one fetches it from there. `with` contains the settings for such a ready-made step.
- **Two jobs:** in `build`, foreign code runs (the packing tool and your dependencies). Only `publish` may publish, and it runs nothing foreign.
- **`id-token: write`** is the permission to have such an identity issued.
- **`environment: pypi`** allows a rule in GitHub, for example "one person must agree".
- The line with `uv run --isolated` installs the **finished wheel** into an empty environment, and tries it out. It finds forgotten data files and dependencies.

Practise first on [TestPyPI](https://test.pypi.org/), the training ground.

**A published version can never be replaced.** Even if you delete it, its number is used up. If it is broken, you *yank* it: nobody gets it any more by accident, but whoever has pinned it exactly can still install it. Then publish the next number.

### Without an index

- **A tool for people:** `uv tool install cupkit` (or `pipx install`) puts it into an environment of its own, and only the command into the path. `uvx --from cupkit cup-price cake` runs it once, without installing it. If the command has the same name as the package, `uvx NAME` is enough, as with `uvx ruff`.
- **Straight from Git:** `cupkit @ git+https://git.example.com/cup/cupkit@v1.1.0`. Good for the beginning. But it is built anew each time, and tags can be moved.
- **One single file:** the module `zipapp` packs a program into a `.pyz`. Python must be installed on the target.
- **A container:** the most frequent way for services. This is the next page.

```fact
Wheels are said to have their name from a joke about cheese.
PyPI was nicknamed "the Cheese Shop", after the Monty Python sketch about a cheese shop that has no cheese. In fact, PyPI was almost empty in the beginning. And what do you find in a cheese shop? Wheels of cheese. Today there are more than half a million projects on the shelf.
```

## Worked example

**Problem:** the station branch installs `cupkit` 1.1.0, and sees `ModuleNotFoundError: No module named 'httpx2'`. "It works for me," says Sam, and that is true.

**1. Whose environment is right?** Sam's has everything that was ever installed. The station's is fresh. The fresh one is telling the truth.

**2. What does the label say?**

```bash norun
unzip -p cupkit-1.1.0-py3-none-any.whl '*/METADATA' | grep Requires-Dist
```

No output. The package claims to need nothing.

**3. The reason:** Sam has installed `httpx2` with `uv pip install`, not with `uv add`. Only the latter writes it into `pyproject.toml`.

**4. The repair** is one command, and a new version, because 1.1.0 is already on the shelf:

```bash norun
uv add "httpx2>=2.0"
uv version --bump patch
```

`uv version --bump patch` turns 1.1.0 into 1.1.1.

**5. Never again:** the pipeline tests the **wheel** in an empty environment, not the folder. This one line would have found it:

```bash norun
uv run --isolated --no-project --with dist/*.whl python -c "import cupkit"
```

## Demo lab

Files are in
[`labs/programming/python/37-packaging`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/37-packaging).

In the directory `start` are two loose files that Sam has been sending around by mail: `receipt.py` and `texts.toml`. The program prints a receipt in one of three languages. It only works if you are standing in its directory. Look:

```bash norun
cd start
uv run --with tabulate receipt.py de coffee=280 cake=450
```

Make a proper project of it in `~/python/cup-receipt`:

1. The package is called `cup-receipt`, the module `cup_receipt`, the version is `1.2.0`. It works from Python 3.12 on. It uses the directory `src`.
2. It names its dependency `tabulate`, with a lower limit, and without `==`.
3. After installing, there is a command `cup-receipt`, which does the same as the script, from any directory.
4. `cup-receipt --version` prints `cup-receipt 1.2.0`. The version stands only in `pyproject.toml`.
5. `from cup_receipt import receipt` works. `receipt("de", {"coffee": 280})` returns the text.
6. An unknown language ends with exit code 2, and a message on stderr.
7. There is a test in `tests/`, which does **not** end up in the wheel.
8. `python3 check.py ~/python/cup-receipt`. It builds the project with `uv`, installs the wheel into a fresh environment, and tries it out. Expected: `8 of 8 correct`.

Hint: in names of packages, `-`, `_` and `.` count as the same, and so do large and small letters. `Cup_Receipt` and `cup-receipt` are one project. But Python cannot import a name with `-`, so the directory is called `cup_receipt`.

<details>
<summary>Solution</summary>

```toml title="pyproject.toml"
[project]
name = "cup-receipt"
version = "1.2.0"
description = "Receipts of the Blue Cup in three languages"
requires-python = ">=3.12"
dependencies = ["tabulate>=0.9"]

[project.scripts]
cup-receipt = "cup_receipt.cli:main"

[dependency-groups]
dev = ["pytest>=9"]

[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"
```

```python title="src/cup_receipt/__init__.py" norun
"""Receipts of the Blue Cup."""

import tomllib
from functools import cache
from importlib import resources

from tabulate import tabulate


@cache
def texts():
    """Return the texts of all languages."""
    return tomllib.loads(resources.files(__name__).joinpath("texts.toml").read_text(encoding="utf-8"))


def receipt(language, items):
    """Return the receipt for a dictionary of names and prices in cents."""
    words = texts()[language]
    rows = [(name, f"{cents / 100:.2f}") for name, cents in items.items()]
    rows.append((words["total"], f"{sum(items.values()) / 100:.2f}"))
    table = tabulate(rows, tablefmt="plain", colalign=("left", "right"), disable_numparse=True)
    return f"{words['title']}\n{table}\n{words['thanks']}"
```

```python title="src/cup_receipt/cli.py" norun
"""The command cup-receipt."""

import argparse
from importlib.metadata import version

from cup_receipt import receipt, texts


def item(text):
    """Turn coffee=280 into ("coffee", 280)."""
    name, _, cents = text.partition("=")
    return name, int(cents)


def main():
    parser = argparse.ArgumentParser(prog="cup-receipt")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('cup-receipt')}")
    parser.add_argument("language", choices=texts())
    parser.add_argument("items", nargs="+", type=item, metavar="NAME=CENTS")
    arguments = parser.parse_args()
    print(receipt(arguments.language, dict(arguments.items)))
```

```python title="tests/test_receipt.py" norun
from cup_receipt import receipt


def test_total():
    assert "7.30" in receipt("en", {"coffee": 280, "cake": 450})
```

`texts.toml` lies next to `__init__.py` in `src/cup_receipt/`. `argparse` ends with code 2 by itself if the language is not in `choices`. `[dependency-groups]` is for development only, and does not appear in the wheel.

</details>

## Exercises

**Recall**

1. What is the difference between a wheel and an sdist?
2. Why does `open("prices.toml")` not belong in a package?
3. What does `pip` do with `--index-url A --extra-index-url B`, if both know the package?

**Apply**

4. Build `cupkit` 1.1.0 again with `hatchling` instead of `uv_build`. Only the block `[build-system]` changes: `requires = ["hatchling"]`, `build-backend = "hatchling.build"`. Compare the contents of both wheels.
5. Add a second command to `cupkit`, `cup-list`, which prints all items. Raise the version. Which number do you choose, and why?
6. Write `dependencies` for a library that uses `httpx2`. You know that it needs a function from 2.4, and that 3.0 will remove one that you need.

**Troubleshoot**

7. After `pip install cupkit`, the import says `ModuleNotFoundError: No module named 'cupkit'`, although `pip list` shows it. Where do you look?
8. The upload says `400 File already exists`. The colleague wants to delete the old file. What do you say?
9. Tests are green, but with every user, a template is missing. How do you find it, and how do you prevent it?

**Design**

10. Four services use the same module for logins. Package, copy, or a service of its own?
11. Your library supports Python 3.12 to 3.14. The colleague wants to raise the limit to 3.14, "because it is newer". What speaks against it, and when is it right?
12. How would you organise internal packages in a company with 30 developers? Name the index, the names, the pipeline, and the rights.

<details>
<summary>Solutions</summary>

1. A wheel is finished, and is only unpacked. An sdist is source code, and must be built, which runs code.
2. It is looked for in the directory in which the user is standing. `importlib.resources` looks in the package.
3. It puts the offers of both together, and takes the highest version. That is the hole of *dependency confusion*.
4. The code is the same. Only the line `Generator` in `WHEEL`, and small things in the metadata, differ. The format is a standard, the tool can be exchanged.
5. A function `def list_items(): print(*prices(), sep="\n")`, and `cup-list = "cupkit.cli:list_items"`. Version 1.2.0: something new, nothing old has changed.
6. `httpx2>=2.4,<3`. Here, the upper limit is justified, because you know the reason.
7. First: does `pip` belong to the same Python? `python -m pip list` instead of `pip list`. Then look into the wheel: perhaps the directory is missing in it, or has another name.
8. Never. The same number with other content breaks checksums, and nobody knows any more what they have. Raise the version. On PyPI, it is not possible anyway.
9. `python3 -m zipfile --list` shows that it is missing. It was not packed. In the pipeline, test the wheel in an empty environment, and use `src`.
10. A package, since it is code that hardly ever changes and must be fast. But only if all four update it regularly. If each has its own version for years, a service of its own is better.
11. It excludes users for no reason. It is right when you need something from 3.14, or when an old version gets no more security updates.
12. One index that passes on PyPI, and blocks internal names for the outside. A common prefix, such as `cup-`. One template with a pipeline: test, build, try the wheel, publish at a tag. Everybody may read, only the pipeline may write.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken/`, the package `cup-menu`. Sam says: "In my folder, it runs." Build it, and try it in an empty environment:

```bash norun
cd broken
uv build --quiet
uv run --isolated --no-project --with dist/*.whl cup-menu
```

**What the station branch reports:** "First it said that a module is missing. Then Sam sent a new version, and now it says `FileNotFoundError`."

The right output:

```text title="Example run"
Menu of the Blue Cup
coffee  280
cake    450
```

Find both mistakes in `pyproject.toml`. The Python code is fine.

<details>
<summary>Solution</summary>

1. `dependencies` is empty, although `cup_menu` imports `tabulate`. Add `dependencies = ["tabulate>=0.9"]`.
2. The package is built with `setuptools`, and this only takes `.py` files. `python3 -m zipfile --list dist/*.whl` shows it: `menu.toml` is not in it. Add:

   ```toml
   [tool.setuptools.package-data]
   cup_menu = ["*.toml"]
   ```

Then delete `dist` and `build`, and build again. In Sam's folder, everything worked, because `menu.toml` lay next to the code there, and `tabulate` had been installed for something else long ago.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which file makes a package out of a directory with Python code?
- `requirements.txt`
+ `pyproject.toml`
- `Makefile`
! It contains the label, and says which tool does the packing.

? What happens when a wheel is installed?
+ Its files are unpacked, and small programs for its commands are written
- Its `setup.py` is run
- It is compiled
! That is why it is quick, and does not need a compiler.

? How do you read a data file of your own package?
- `open("prices.toml")`
- `open("/usr/lib/prices.toml")`
+ `importlib.resources.files("cupkit").joinpath("prices.toml").read_text()`
! It finds the file no matter where the package is installed.

? You remove a function that others use. The version was 1.4.2. Type the next one.
= 2.0.0
! Something old is gone, so the first number rises.

? Which entry belongs in `dependencies` of a library?
+ `httpx2>=2.0`
- `httpx2==2.18.2`
- `httpx2`, and a lock file in the wheel
! Exact versions of several libraries would contradict each other.

? `pip install --index-url INTERNAL --extra-index-url PUBLIC cupkit`. Which version is installed?
- Always the one from INTERNAL
- Always the one from PUBLIC
+ The highest one that one of the two has
! That is why a stranger with version 99 wins.

? Why does the code lie in `src/`?
+ So that the tests use the installed package, not the folder by accident
- Because Python only looks there
- So that it becomes faster
! This way, missing files are noticed.

? What does Trusted Publishing replace?
- The version number
+ The stored password or token in the pipeline
- The tests
! The pipeline proves its identity with a short-lived, signed certificate.

? Version 1.3.0 on PyPI is broken. What do you do?
- Upload the repaired file under the same number
+ Yank it, and publish 1.3.1
- Nothing, users will notice it
! A number that was published once always means the same file.

? Type the command with which uv builds a wheel and an sdist.
= uv build
! The results are in `dist/`.
```

## Common mistakes

- **Testing the folder, not the wheel.** Then exactly the two mistakes of the break-fix remain undiscovered.
- **The version in two places,** in `pyproject.toml` and in `__version__`. After three months, they differ.
- **A name that already exists,** for example `utils`. Look on PyPI first, and use a prefix. This also goes for the **directory** in the package. Two packages with different names can both contain a directory `utils`. `pip` installs both without a word, the second one overwrites the files of the first, and if you uninstall one, half of the other is gone, too.
- **Old files in `dist/` and `build/`.** Delete them before you build, or `dist/*.whl` fits two versions.
- **Old instructions with `setup.py`.** It still works, but `python setup.py install` has long been outdated.

## In production

- **Build once, and pass on the same file** through all stages.
- **Keep the internal index alive.** If it is down, nobody can deploy. It needs a backup and monitoring like a database.
- **Traceability:** each version has a tag in Git with the same number, and a changelog that is written for the users, not for the authors.
- **Look at what is inside.** `twine check dist/*` checks the label. PyPI shows for packages from Trusted Publishing from which commit they come.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/13-packages-and-modules/) | No packing at all. The name is the address in Git, the version a tag, and a public checksum database notices if a tag is moved |
| [Rust](/programming/rust/23-modules/) | `cargo publish` uploads source code to crates.io. Each user builds it. Yanking exists there too |
| [Java](/programming/deploying/04-java-basics/) | `.jar`, also a ZIP file, in Maven repositories. Names begin with a domain that belongs to you, so *dependency confusion* is harder |
| [Node.js](/programming/deploying/09-nodejs-basics/) | npm. Internal packages have a *scope*, `@cup/prices`, which is firmly assigned to an index |

## Oral questions

1. *What happens from `uv build` to `import` on another computer?* Strong answer: packing tool, wheel with label, index, version choice, unpacking to `site-packages`. ([Pack it](#pack-it-and-unpack-it-somewhere-else))
2. *How does dependency confusion work, and how do you prevent it?* Strong answer: highest version of both indexes, one index, fixed assignment, checksums. ([Dependency confusion](#dependency-confusion-the-attack-rebuilt))
3. *Exact versions or ranges?* Strong answer: library or application, lock file, conflicts. ([Ranges, or exact versions?](#ranges-or-exact-versions))
4. *How do you publish safely from a pipeline?* Strong answer: short-lived identity, two jobs, test the wheel, a person agrees, never replace a number. ([Publish without a password](#publish-without-a-password))
5. *"It works on my machine." What do you look at first with a package?* Strong answer: the contents of the wheel, `Requires-Dist`, an empty environment. ([Worked example](#worked-example))

## Cheat sheet

| Task | How |
| --- | --- |
| New package | `uv init --package name` |
| Build | `uv build` |
| Look inside | `python3 -m zipfile --list dist/*.whl` |
| Read the label | `unzip -p dist/*.whl '*/METADATA'` |
| Try it in an empty environment | `uv run --isolated --no-project --with dist/*.whl command` |
| Raise the version | `uv version --bump patch` (`minor`, `major`) |
| Install for development | `uv pip install -e .`, `uv sync` |
| Use an index | `--index-url URL`, or `[[tool.uv.index]]` |
| Publish | `uv publish`, `twine upload dist/*` |
| Install a tool | `uv tool install name`, once: `uvx name` |
| Version at run time | `importlib.metadata.version("name")` |

## Primary sources

- [Python Packaging User Guide](https://packaging.python.org/), with the [reference for `pyproject.toml`](https://packaging.python.org/en/latest/specifications/pyproject-toml/)
- [Version numbers](https://packaging.python.org/en/latest/specifications/version-specifiers/)
- [Building and publishing with uv](https://docs.astral.sh/uv/guides/package/)
- [Trusted Publishing](https://docs.pypi.org/trusted-publishers/)
- [Dependency Confusion, the original report](https://medium.com/@alex.birsan/dependency-confusion-4a5d60fec610)

```next
Your code now has a label, a number and a place on the shelf. "Which version do you have?" has an answer that is not "the final one".
But the package still needs a Python, the right one, and a system around it. At the airport, there is an old server on which Sam may not install anything. What if you did not send the bag of flour, but the whole kitchen?
/programming/python/38-containers/ | Containers
```
