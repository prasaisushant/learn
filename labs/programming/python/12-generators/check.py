#!/usr/bin/env python3
"""Check stream.py of the lab 'Generators'."""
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


from itertools import count, cycle, islice


@check("read_records gives dictionaries and skips empty lines")
def _():
    lines = ["name=beans load=3.5\n", "\n", "name=web1 load=0.2\n"]
    wanted = [{"name": "beans", "load": "3.5"}, {"name": "web1", "load": "0.2"}]
    equal(list(program.read_records(lines)), wanted)


@check("read_records works with endless input")
def _():
    lines = (f"name=s{number}\n" for number in count(1))
    equal(list(islice(program.read_records(lines), 2)), [{"name": "s1"}, {"name": "s2"}])


@check("where yields only the right records")
def _():
    records = [{"name": "a", "up": "yes"}, {"name": "b"}, {"name": "c", "up": "no"}, {"name": "d", "up": "yes"}]
    equal([record["name"] for record in program.where(records, "up", "yes")], ["a", "d"])


@check("where works with endless input")
def _():
    records = cycle([{"name": "a"}, {"name": "b"}])
    equal(list(islice(program.where(records, "name", "b"), 2)), [{"name": "b"}, {"name": "b"}])


@check("running_total")
def _():
    equal(list(program.running_total([1, 2, 3])), [1, 3, 6])
    equal(list(program.running_total([])), [], "result for no numbers")


@check("running_total works with endless input")
def _():
    equal(list(islice(program.running_total(count(1)), 4)), [1, 3, 6, 10])


@check("without_repeats compares with the item before")
def _():
    equal(list(program.without_repeats("aabba")), ["a", "b", "a"])


@check("without_repeats keeps a first item None, and works with endless input")
def _():
    equal(list(program.without_repeats([None, None, 1])), [None, 1])
    equal(list(islice(program.without_repeats(cycle("aab")), 3)), ["a", "b", "a"])


report()
