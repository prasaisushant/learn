#!/usr/bin/env python3
"""Check cafe.py of the lab 'Classes'."""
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


import dataclasses


def table_with(*prices):
    table = program.Table(4)
    for price in prices:
        table.add(program.Order("tea", price))
    return table


@check("Order is a frozen data class")
def _():
    order = program.Order("tea", 250)
    equal((order.item, order.price), ("tea", 250), "item and price")
    equal(order, program.Order("tea", 250), "an order with the same values")
    raises(dataclasses.FrozenInstanceError, setattr, order, "price", 1)


@check("a negative price is a ValueError")
def _():
    raises(ValueError, program.Order, "tea", -1)
    equal(program.Order("water", 0).price, 0, "price 0")


@check("a new table is open and empty")
def _():
    table = program.Table(4)
    equal((table.state, table.total, len(table.orders)), ("open", 0, 0), "state, total, number of orders")


@check("add and total, and two tables do not share their orders")
def _():
    one, two = table_with(250, 450), program.Table(5)
    equal((one.total, two.total), (700, 0), "the totals of both tables")


@check("pay gives the change and closes the table")
def _():
    table = table_with(770)
    equal(table.pay(1000), 230, "change")
    equal(table.state, "paid", "state")


@check("too little money is a ValueError, and the table stays open")
def _():
    table = table_with(770)
    raises(ValueError, table.pay, 500)
    equal(table.state, "open", "state")
    equal(table.pay(770), 0, "change")


@check("a paid table takes no order and no second payment")
def _():
    table = table_with(770)
    table.pay(770)
    raises(ValueError, table.add, program.Order("cake", 450))
    raises(ValueError, table.pay, 770)
    equal(table.total, 770, "total")


@check("state cannot be set from outside")
def _():
    raises(AttributeError, setattr, table_with(770), "state", "paid")


@check("orders is a tuple")
def _():
    equal(table_with(250).orders, (program.Order("tea", 250),))


report()
