#!/usr/bin/env python3
"""Check delivery.py of the lab 'Debugging'."""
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


@check("load skips bad lines of both kinds, and counts from 1")
def _():
    lines = ["harbour;3\n", "market;seven\n", "station;2\n", "\n"]
    equal(program.load(lines), ([("harbour", 3), ("station", 2)], [2, 4]))


@check("total contains every order")
def _():
    equal(program.total([("harbour", 3), ("station", 2), ("market", 4)]), 9)


@check("largest_branch compares the sums")
def _():
    equal(program.largest_branch([("station", 1), ("harbour", 3), ("airport", 2), ("airport", 2)]), "airport")
    equal(program.largest_branch([("station", 1), ("harbour", 3)]), "harbour")


@check("average")
def _():
    equal(program.average([("harbour", 3), ("station", 2), ("market", 4)]), 3)


@check("the whole program with orders.txt")
def _():
    path = pathlib.Path(sys.argv[1]).resolve()
    result = subprocess.run(
        [sys.executable, str(path), str(path.with_name("orders.txt"))],
        capture_output=True, text=True, timeout=20,
    )
    wanted = "total 24010\nskipped [2718]\nlargest branch harbour\naverage 6.004\n"
    if result.stdout != wanted:
        raise AssertionError(f"expected:\n{wanted}got:\n{result.stdout}{result.stderr}")


report()
