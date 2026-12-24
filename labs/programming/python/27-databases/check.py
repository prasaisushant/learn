#!/usr/bin/env python3
"""Check stock.py of the lab 'Databases'. It needs only the standard library."""
import importlib.util
import pathlib
import sqlite3
import sys
import tempfile
from contextlib import closing, contextmanager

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

if len(sys.argv) != 2:
    sys.exit("usage: check.py STOCK.PY")
program = load_module(sys.argv[1])


@contextmanager
def stock(*rows):
    """Give a connection to a new database file with some rows, and the path of the file."""
    with tempfile.TemporaryDirectory() as directory:
        path = pathlib.Path(directory) / "stock.db"
        with closing(program.open_stock(path)) as con:
            for branch, product, kilos in rows:
                program.add(con, branch, product, kilos)
            yield con, path


def seen_by_others(path):
    """Read the table through a second connection, so only final changes are visible."""
    with closing(sqlite3.connect(path, timeout=2)) as con:
        return sorted(con.execute("SELECT branch, product, kilos FROM stock"))


@check("open_stock: a second start keeps the data, and autocommit is False")
def _():
    with stock(("station", "coffee", 60)) as (con, path):
        equal(con.autocommit, False, "autocommit")
        with closing(program.open_stock(path)):
            pass
        equal(seen_by_others(path), [("station", "coffee", 60)])


@check("the table itself refuses doubles and negative numbers")
def _():
    with stock(("station", "coffee", 60)) as (con, path):
        raises(sqlite3.IntegrityError, con.execute, "INSERT INTO stock (branch, product, kilos) VALUES ('station', 'coffee', 1)")
        con.rollback()
        raises(sqlite3.IntegrityError, con.execute, "INSERT INTO stock (branch, product, kilos) VALUES ('station', 'tea', -1)")
        con.rollback()


@check("add: creates or adds, returns the new amount, and is final")
def _():
    with stock() as (con, path):
        equal(program.add(con, "station", "coffee", 60), 60, "first time")
        equal(program.add(con, "station", "coffee", 5), 65, "second time")
        equal(seen_by_others(path), [("station", "coffee", 65)], "seen by another connection")


@check("names with a quote are only names")
def _():
    name = "Mira's corner'); DROP TABLE stock; --"
    with stock((name, "coffee", 8), ("station", "coffee", 1)) as (con, path):
        program.move(con, "coffee", 3, name, "O'Brien")
        equal(seen_by_others(path), sorted([(name, "coffee", 5), ("O'Brien", "coffee", 3), ("station", "coffee", 1)]))


@check("move: takes away and adds, also to a new branch, and all of it")
def _():
    with stock(("station", "coffee", 60), ("harbour", "coffee", 5), ("station", "tea", 9)) as (con, path):
        program.move(con, "coffee", 20, "station", "harbour")
        program.move(con, "coffee", 40, "station", "market")
        equal(seen_by_others(path), [
            ("harbour", "coffee", 25), ("market", "coffee", 40), ("station", "coffee", 0), ("station", "tea", 9),
        ])


@check("move: too little raises NotEnough, and nothing changes")
def _():
    rows = [("harbour", "coffee", 5), ("station", "coffee", 60)]
    with stock(*rows) as (con, path):
        raises(program.NotEnough, program.move, con, "coffee", 6, "harbour", "station")
        raises(program.NotEnough, program.move, con, "coffee", 1, "moon", "station")
        raises(program.NotEnough, program.move, con, "tea", 1, "station", "harbour")
        equal(seen_by_others(path), rows)
        equal(program.add(con, "station", "coffee", 1), 61, "add afterwards")


@check("move: if the second half fails, the first half is undone")
def _():
    rows = [("harbour", "coffee", 5), ("station", "coffee", 60)]
    with stock(*rows) as (con, path):
        with con:
            con.execute("""CREATE TRIGGER fire BEFORE UPDATE ON stock WHEN new.branch = 'harbour'
                           BEGIN SELECT RAISE(ABORT, 'the harbour is on fire'); END""")
        raises(sqlite3.IntegrityError, program.move, con, "coffee", 20, "station", "harbour")
        equal(con.execute("SELECT kilos FROM stock WHERE branch = 'station'").fetchone(), (60,), "station")
        equal(seen_by_others(path), rows, "seen by another connection")


@check("totals: the sum of each product")
def _():
    with stock(("station", "coffee", 60), ("harbour", "coffee", 5), ("harbour", "sugar", 12)) as (con, path):
        equal(program.totals(con), {"coffee": 65, "sugar": 12})
        program.below(con, 10)
        with closing(sqlite3.connect(path, timeout=0.5)) as other:
            try:
                other.execute("UPDATE stock SET kilos = 13 WHERE product = 'sugar'")
                other.commit()
            except sqlite3.OperationalError as error:
                raise AssertionError(f"after totals and below, nobody else can write ({error}): the reading transaction is still open") from None
    with stock() as (con, _path):
        equal(program.totals(con), {}, "of an empty table")


@check("below: fewer than the limit, sorted")
def _():
    with stock(("station", "tea", 4), ("harbour", "tea", 4), ("harbour", "coffee", 4),
               ("market", "sugar", 1), ("market", "tea", 10)) as (con, _path):
        equal(program.below(con, 10), [
            ("market", "sugar", 1), ("harbour", "coffee", 4), ("harbour", "tea", 4), ("station", "tea", 4),
        ])
        equal(program.below(con, 1), [])


report()
