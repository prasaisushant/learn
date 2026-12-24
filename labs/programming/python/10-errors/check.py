#!/usr/bin/env python3
"""Check settings.py of the lab 'Errors'."""
import importlib.util
import pathlib
import sys

results = []


def load_module(path):
    """Import the program of the reader from a file."""
    path = pathlib.Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def equal(got, wanted, what="result"):
    if got != wanted:
        raise AssertionError(f"{what}: expected {wanted!r}, got {got!r}")


def raises(kind, action, *arguments):
    """Return the error that the call raises. Any other end is a mistake."""
    try:
        got = action(*arguments)
    except kind as error:
        return error
    except Exception as error:
        raise AssertionError(f"expected {kind.__name__}, got {type(error).__name__}: {error}") from error
    raise AssertionError(f"expected {kind.__name__}, but the call gave {got!r}")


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


if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
program = load_module(sys.argv[1])


import subprocess
import tempfile

work = tempfile.TemporaryDirectory()
folder = pathlib.Path(work.name)


def write(name, text):
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


@check("load gives a dictionary, without comments and empty lines")
def _():
    path = write("good.conf", "# main\n\nport=8080\nname = beans\n")
    equal(dict(program.load(path)), {"port": "8080", "name": "beans"})


@check("a missing file is a SettingsError with the path")
def _():
    path = folder / "missing.conf"
    error = raises(program.SettingsError, program.load, path)
    if str(path) not in str(error):
        raise AssertionError(f"the path is not in the message: {error}")


@check("the cause of the error is kept")
def _():
    error = raises(program.SettingsError, program.load, folder / "missing.conf")
    if not isinstance(error.__cause__, FileNotFoundError):
        raise AssertionError("raise the new error with 'from error'")


@check("a line without = is reported with its number")
def _():
    path = write("bad.conf", "# main\nport=80\nhello\n")
    error = raises(program.SettingsError, program.load, path)
    if "line 3" not in str(error):
        raise AssertionError(f"'line 3' is not in the message: {error}")


@check("port gives a number")
def _():
    for text, number in [("1", 1), ("8080", 8080), ("65535", 65535)]:
        equal(program.port({"port": text}), number)


@check("a missing or wrong port is a SettingsError that shows the value")
def _():
    for settings in [{}, {"port": "http"}, {"port": "0"}, {"port": "65536"}, {"port": "-1"}]:
        error = raises(program.SettingsError, program.port, settings)
        for part in ["port", *settings.values()]:
            if part not in str(error):
                raise AssertionError(f"{part!r} is not in the message: {error}")


@check("other errors are not hidden: load(None) is a TypeError")
def _():
    raises(TypeError, program.load, None)


@check("as a program: the port, or one line and exit code 1")
def _():
    def start(path):
        return subprocess.run([sys.executable, sys.argv[1], str(path)], capture_output=True, text=True, timeout=10)

    good = start(write("good.conf", "port=8080\n"))
    equal((good.stdout, good.returncode), ("8080\n", 0), "output and exit code")
    bad = start(folder / "missing.conf")
    equal(bad.returncode, 1, "exit code for a missing file")
    if "Traceback" in bad.stderr or len((bad.stdout + bad.stderr).strip().splitlines()) != 1:
        raise AssertionError(f"expected one line, got:\n{bad.stdout}{bad.stderr}")


report()
