#!/usr/bin/env python3
"""Check kitchen.py of the lab 'Type hints'."""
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


import inspect


def orders():
    return [program.Order("tea", 4, 3), program.Order("cake", 7, 12), program.Order("soup", 4, 9)]


@check("all functions have hints for the parameters and the result")
def _():
    for name in ["find", "describe", "total_minutes", "slowest"]:
        signature = inspect.signature(getattr(program, name))
        missing = [p.name for p in signature.parameters.values() if p.annotation is inspect.Parameter.empty]
        if signature.return_annotation is inspect.Signature.empty:
            missing.append("the result")
        if missing:
            raise AssertionError(f"{name}: no hint for {', '.join(missing)}")


@check("find gives the first order, or None")
def _():
    equal(program.find(orders(), 4), orders()[0])
    equal(program.find(orders(), 99), None, "an unknown table")


@check("describe")
def _():
    equal(program.describe(orders(), 7), "CAKE")
    equal(program.describe(orders(), 99), "unknown order", "an unknown table")


@check("total_minutes is a number")
def _():
    equal(program.total_minutes(orders()), 24)


@check("slowest gives an order, or None without orders")
def _():
    equal(program.slowest(orders()), orders()[1])
    equal(program.slowest([]), None, "no orders")


@check("a generator is accepted, too")
def _():
    equal(program.total_minutes(order for order in orders()), 24)
    equal(program.slowest(order for order in orders()), orders()[1])


report()
