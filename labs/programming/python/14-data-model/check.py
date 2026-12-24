#!/usr/bin/env python3
"""Check inventory.py of the lab 'The data model'."""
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


def two():
    return program.Inventory([("web1", 2), ("beans", 4)])


@check("len and in")
def _():
    equal((len(two()), len(program.Inventory())), (2, 0), "number of servers")
    equal(("beans" in two(), "db1" in two()), (True, False), "beans in inv, db1 in inv")


@check("reading with square brackets, KeyError for an unknown name")
def _():
    equal(two()["beans"], 4)
    raises(KeyError, lambda: two()["db1"])


@check("a loop gives the names from A to Z, also twice")
def _():
    inventory = two()
    equal(list(inventory), ["beans", "web1"])
    equal(list(inventory), ["beans", "web1"], "the second loop")


@check("+ gives a new inventory, the right one wins")
def _():
    left, right = two(), program.Inventory([("beans", 8), ("db1", 16)])
    both = left + right
    equal([(name, both[name]) for name in both], [("beans", 8), ("db1", 16), ("web1", 2)])
    equal((left["beans"], len(left), len(right)), (4, 2, 2), "the old ones afterwards")


@check("== compares the content, not the order")
def _():
    equal(two() == program.Inventory([("beans", 4), ("web1", 2)]), True, "equal content")
    equal(two() == program.Inventory([("beans", 4)]), False, "different content")
    equal(two() == "beans", False, "comparison with a text")


@check("repr")
def _():
    equal(repr(two()), "Inventory([('beans', 4), ('web1', 2)])")


@check("draft keeps the changes if the block ends well")
def _():
    inventory = two()
    with inventory.draft():
        inventory.set("db1", 16)
        inventory.set("beans", 8)
    equal(list(inventory), ["beans", "db1", "web1"])
    equal(inventory["beans"], 8)


@check("draft takes the changes back after an error, and the error goes on")
def _():
    inventory = two()

    def block():
        with inventory.draft():
            inventory.set("db1", 16)
            inventory.set("beans", 8)
            raise RuntimeError("stop")

    raises(RuntimeError, block)
    equal((list(inventory), inventory["beans"]), (["beans", "web1"], 4), "names, and CPUs of beans")


report()
