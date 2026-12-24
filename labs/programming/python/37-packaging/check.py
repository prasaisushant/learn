#!/usr/bin/env python3
"""Check the project cup-receipt of the lab 'Packaging'. It needs uv."""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile

results = []


def equal(got, wanted, what="result"):
    if got != wanted:
        raise AssertionError(f"{what}: expected {wanted!r}, got {got!r}")


def check(name):
    """Run the function below as one check."""
    def decorator(function):
        try:
            function()
        except AssertionError as error:
            results.append((name, str(error) or "not as expected"))
        except Exception as error:
            results.append((name, f"unexpected {type(error).__name__}: {error}"))
        else:
            results.append((name, None))
        return function
    return decorator


def report():
    for name, problem in results:
        print(("ok     " if problem is None else "WRONG  ") + name)
        if problem:
            print("       " + problem.replace("\n", "\n       "))
    good = sum(problem is None for _, problem in results)
    print(f"{good} of {len(results)} correct")
    sys.exit(good != len(results))

if len(sys.argv) != 2:
    sys.exit("usage: python3 check.py ~/python/cup-receipt")
project = pathlib.Path(sys.argv[1]).resolve()
if not (project / "pyproject.toml").is_file():
    sys.exit(f"there is no pyproject.toml in {project}")
if shutil.which("uv") is None:
    sys.exit("uv is missing. The lesson 'Environments' explains how to install it")

settings = tomllib.loads((project / "pyproject.toml").read_text())
work = tempfile.TemporaryDirectory()
base = pathlib.Path(work.name)
elsewhere = base / "elsewhere"
elsewhere.mkdir()


def run(*command, wanted=0):
    """Run a command in an empty directory, and return its result."""
    result = subprocess.run([str(part) for part in command], cwd=elsewhere, capture_output=True, text=True)
    if result.returncode != wanted:
        raise AssertionError(f"{pathlib.Path(str(command[0])).name}: exit code {result.returncode} "
                             f"instead of {wanted}\n{(result.stderr or result.stdout).strip()[-600:]}")
    return result


def wheel():
    found = list((base / "dist").glob("cup_receipt-1.2.0-*.whl"))
    if not found:
        raise AssertionError("there is no wheel cup_receipt-1.2.0-*.whl. Repair the build first")
    return found[0]


@check("pyproject.toml: name, version, Python")
def _():
    label = settings.get("project", {})
    equal(label.get("name", "").replace("_", "-"), "cup-receipt", "name")
    equal(label.get("version"), "1.2.0", "version")
    equal(label.get("requires-python"), ">=3.12", "requires-python")


@check("pyproject.toml: the dependency has a lower limit")
def _():
    needed = settings.get("project", {}).get("dependencies", [])
    found = [text for text in needed if text.lower().startswith("tabulate")]
    equal(len(found), 1, f"entries for tabulate in {needed}")
    if "==" in found[0] or not (">=" in found[0] or "~=" in found[0]):
        raise AssertionError(f"expected a range such as tabulate>=0.9, got {found[0]!r}")


@check("the project can be built")
def _():
    run("uv", "build", "--quiet", "--out-dir", base / "dist", project)
    wheel()
    equal(len(list((base / "dist").glob("*.tar.gz"))), 1, "number of sdists")


@check("wheel: the texts are in it, the tests are not")
def _():
    names = zipfile.ZipFile(wheel()).namelist()
    equal("cup_receipt/texts.toml" in names, True, "cup_receipt/texts.toml in the wheel")
    equal([name for name in names if "test" in name], [], "tests in the wheel")
    if not list((project / "tests").glob("test_*.py")):
        raise AssertionError("there is no tests/test_*.py in the project")


python = base / "env" / "bin" / "python"
command = base / "env" / "bin" / "cup-receipt"


@check("the command works in a fresh environment, from another directory")
def _():
    run("uv", "venv", "--quiet", "--python", sys.executable, base / "env")
    run("uv", "pip", "install", "--quiet", "--python", python, wheel())
    if not command.exists():
        raise AssertionError("after installing, there is no command cup-receipt")
    lines = run(command, "de", "coffee=280", "cake=450").stdout.splitlines()
    equal([line.split() for line in lines],
          [["Die", "Blaue", "Tasse"], ["coffee", "2.80"], ["cake", "4.50"], ["Summe", "7.30"], ["Vielen", "Dank!"]])


def installed():
    if not command.exists():
        raise AssertionError("the command is not installed. Repair the check above first")


@check("--version comes from the label")
def _():
    installed()
    equal(run(command, "--version").stdout.strip(), "cup-receipt 1.2.0")
    copies = [path.name for path in project.glob("src/**/*.py") if "1.2.0" in path.read_text()]
    equal(copies, [], "files that repeat the version")


@check("from cup_receipt import receipt")
def _():
    installed()
    code = "from cup_receipt import receipt; print(receipt('fr', {'tea': 250}))"
    words = run(python, "-c", code).stdout.split()
    equal(words, "La Tasse Bleue tea 2.50 Total 2.50 Merci beaucoup !".split())


@check("an unknown language: exit code 2, message on stderr")
def _():
    installed()
    result = run(command, "xx", "tea=250", wanted=2)
    if "Traceback" in result.stderr or not result.stderr.strip():
        raise AssertionError(f"expected a short message on stderr, got {result.stderr[-200:]!r}")


report()
