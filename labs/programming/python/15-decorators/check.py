#!/usr/bin/env python3
"""Check deco.py of the lab 'Decorators and closures'."""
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


def counting():
    """Return a function that notes its calls, and the list of the calls."""
    calls = []

    def add(a, b=0):
        """Add two numbers."""
        calls.append((a, b))
        return a + b + len(calls)

    return add, calls


@check("twice calls two times and gives the second result")
def _():
    add, calls = counting()
    equal(program.twice(add)(10, b=5), 17)
    equal(calls, [(10, 5), (10, 5)], "calls")


@check("require lets the right role through")
def _():
    @program.require("admin")
    def delete(user, name, force=False):
        return (user["name"], name, force)

    lena = {"name": "lena", "roles": ["guest", "admin"]}
    equal(delete(lena, "web1", force=True), ("lena", "web1", True))


@check("require stops others before the function runs")
def _():
    calls = []

    @program.require("admin")
    def delete(user):
        calls.append(user)

    raises(PermissionError, delete, {"name": "tom", "roles": ["guest"]})
    equal(calls, [], "calls of the function")


@check("cache_for keeps a result")
def _():
    add, calls = counting()
    cached = program.cache_for(60)(add)
    equal((cached(1, 2), cached(1, 2), len(calls)), (4, 4, 1), "both results and the number of calls")


@check("cache_for forgets it after the time")
def _():
    now = [100.0]
    add, calls = counting()
    cached = program.cache_for(60, clock=lambda: now[0])(add)
    cached(1)
    now[0] = 159
    cached(1)
    equal(len(calls), 1, "calls after 59 seconds")
    now[0] = 161
    cached(1)
    equal(len(calls), 2, "calls after 61 seconds")


@check("cache_for tells different arguments apart, also named ones")
def _():
    add, calls = counting()
    cached = program.cache_for(60)(add)
    cached(1, b=2)
    cached(1, b=3)
    cached(2, b=2)
    cached(1, b=2)
    equal(len(calls), 3, "calls")


@check("two functions do not share a cache")
def _():
    decorator = program.cache_for(60)
    equal((decorator(lambda x: x)(1), decorator(lambda x: -x)(1)), (1, -1))


@check("names and docstrings stay")
def _():
    for decorator in [program.twice, program.require("admin"), program.cache_for(60)]:
        add, _calls = counting()
        done = decorator(add)
        equal((done.__name__, done.__doc__), ("add", "Add two numbers."), "name and docstring")


report()
