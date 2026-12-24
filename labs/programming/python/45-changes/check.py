#!/usr/bin/env python3
"""Check changes.py of the lab 'State and changes'. It needs only the standard library."""
import importlib.util
import pathlib
import random
import sqlite3
import subprocess
import sys
import tempfile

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
    sys.exit("usage: python3 check.py ~/python/changes.py")
module = load_module(sys.argv[1])


def database():
    return sqlite3.connect(":memory:", isolation_level=None)


GUESTS = ("001-guests", "CREATE TABLE guests (id INTEGER PRIMARY KEY, name TEXT)")
FULL = ("002-full", "ALTER TABLE guests ADD COLUMN full_name TEXT")


def fill(db):
    db.execute("INSERT INTO guests (name) VALUES ('ana')")


@check("migrate: each step once, texts and functions")
def _():
    db = database()
    equal(module.migrate(db, [GUESTS]), ["001-guests"], "first run")
    steps = [GUESTS, FULL, ("003-fill", fill)]
    equal(module.migrate(db, steps), ["002-full", "003-fill"], "second run")
    equal(module.migrate(db, steps), [], "third run")
    equal(db.execute("SELECT name, full_name FROM guests").fetchall(), [("ana", None)], "content")


@check("migrate: a step that fails leaves nothing behind")
def _():
    db = database()

    def half(db):
        db.execute("INSERT INTO guests (name) VALUES ('half')")
        raise RuntimeError("power cut")

    error = raises(RuntimeError, module.migrate, db, [GUESTS, ("002-half", half), ("003-fill", fill)])
    equal(str(error), "power cut", "the original error")
    equal(db.execute("SELECT count(*) FROM guests").fetchone()[0], 0, "rows after the error")
    equal(module.migrate(db, [GUESTS, ("002-half", fill)]), ["002-half"], "after the repair")
    raises(sqlite3.OperationalError, module.migrate, db, [GUESTS, ("002-half", fill), ("003", "CREATE TABEL x (a)")])
    equal(db.in_transaction, False, "a transaction is still open")


@check("migrate: notices changed, missing and squeezed-in steps")
def _():
    db = database()
    module.migrate(db, [GUESTS, FULL])
    tables = "SELECT count(*) FROM sqlite_master"
    before = db.execute(tables).fetchone()
    more = ("003-more", "CREATE TABLE more (a)")
    for what, steps in {
        "changed": [GUESTS, ("002-full", FULL[1] + " "), more],
        "missing": [GUESTS, more],
        "squeezed in": [GUESTS, ("001b", "CREATE TABLE b (a)"), FULL],
        "empty": [],
    }.items():
        try:
            module.migrate(db, steps)
        except module.Changed:
            pass
        else:
            raise AssertionError(f"{what}: expected Changed, but there was no error")
        equal(db.execute(tables).fetchone(), before, f"{what}: number of tables")


def orders(count):
    db = database()
    db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, price REAL, cents INTEGER)")
    db.executemany("INSERT INTO orders (id, price) VALUES (?, ?)", ((n * 3, n / 100) for n in range(1, count + 1)))
    return db


@check("backfill: portions, gaps, does not overwrite")
def _():
    db = orders(1050)
    db.execute("UPDATE orders SET cents = -1 WHERE id = 30")
    equal(list(module.backfill(db, "orders", "cents", "round(price * 100)", batch=500)), [1500, 3000, 3150], "last ids")
    wrong = db.execute("SELECT id, cents FROM orders WHERE cents IS NOT id / 3").fetchall()
    equal(wrong, [(30, -1)], "rows that differ (order 30 already had a value)")
    equal(list(module.backfill(db, "orders", "cents", "0", start=3000)), [3150], "with start=3000")


@check("backfill: stopped and continued, while two versions keep writing")
def _():
    db, dice = orders(2000), random.Random(45)

    def order():
        cents = dice.randrange(100, 900)
        db.execute("INSERT INTO orders (price, cents) VALUES (?, ?)", (cents / 100, cents))

    last, portions, finished = 0, 0, False
    while not finished:
        copier = module.backfill(db, "orders", "cents", "round(price * 100)", batch=100, start=last)
        for _ in range(dice.randrange(1, 4)):
            if portions < 22:
                order()
            equal(db.in_transaction, False, "a transaction is open between two portions")
            place = next(copier, None)
            if place is None:
                finished = True
                break
            last = place
            portions += 1
            if portions > 40:
                raise AssertionError("more than 40 portions, about 22 were expected")
        copier.close()
    equal(db.execute("SELECT count(*) FROM orders WHERE cents IS NOT round(price * 100)").fetchone()[0], 0, "wrong rows")


def upcaster():
    up = module.Upcaster()

    @up.step(1)
    def to_2(event):
        euros = event.pop("euros")
        return event | {"cents": round(euros * 100)}

    @up.step(2)
    def to_3(event):
        return event | {"branch": "station"}

    return up, to_2


@check("Upcaster: lifts every version, leaves the original alone")
def _():
    up, to_2 = upcaster()
    equal(up.newest, 3, "newest")
    old = {"guest": "ana", "euros": 4.5}
    wanted = {"guest": "ana", "cents": 450, "branch": "station", "version": 3}
    equal(up(old), wanted, "from version 1, without a number")
    equal(old, {"guest": "ana", "euros": 4.5}, "the original")
    equal(up({"version": 2, "guest": "ana", "cents": 450}), wanted, "from version 2")
    equal(up(wanted), wanted, "from version 3")
    equal(to_2({"euros": 1}), {"cents": 100}, "the function can still be called itself")


@check("Upcaster: the future and gaps are errors")
def _():
    up, _ = upcaster()
    raises(ValueError, up, {"version": 4})

    def gap():
        broken = module.Upcaster()
        broken.step(1)(dict)
        broken.step(3)(dict)
        broken({"version": 1})

    raises(ValueError, gap)


@check("breaking: finds what hurts others, and nothing else")
def _():
    def api(question, answer):
        return {"question": question, "answer": answer}

    old = api({"guest": ("str", True), "note": ("str", False)}, {"id": ("int", True), "cents": ("int", True), "tip": ("int", False)})
    fine = api({"guest": ("str", False), "x": ("int", False)}, {**old["answer"], "tip": ("int", True), "state": ("str", True)})
    equal(module.breaking(old, old), [], "no change")
    equal(module.breaking(old, fine), [], "only harmless changes")
    bad = api({"guest": ("int", True), "note": ("str", True), "branch": ("str", True)}, {"id": ("str", True), "cents": ("int", False)})
    equal(module.breaking(old, bad), [
        "answer: cents may be missing now",
        "answer: id changes from int to str",
        "answer: tip is missing",
        "question: branch is now required",
        "question: guest changes from str to int",
        "question: note is now required",
    ], "many changes")


@check("Flag: fixed groups that grow, independent of each other")
def _():
    guests = [f"guest-{number}" for number in range(5000)]

    def group(name, percent):
        flag = module.Flag(name, percent)
        return {guest for guest in guests if flag.enabled(guest)}

    five, half = group("menu", 5), group("menu", 50)
    equal((group("menu", 0), group("menu", 100)), (set(), set(guests)), "0 and 100 percent")
    equal(170 < len(five) < 330, True, f"{len(five)} of 5000 at 5 percent, about 250")
    equal(five <= half, True, "whoever was in it at 5 is also in it at 50 percent")
    equal(len(five & group("pay", 5)) < 60, True, "two switches meet different guests")
    code = "import sys; sys.path.insert(0, sys.argv[1]); import changes_under_test as m; print(sum(m.Flag('menu', 50).enabled(f'guest-{n}') << n for n in range(64)))"
    with tempfile.TemporaryDirectory() as directory:
        pathlib.Path(directory, "changes_under_test.py").write_bytes(pathlib.Path(sys.argv[1]).read_bytes())
        answers = {subprocess.run([sys.executable, "-c", code, directory], capture_output=True, text=True).stdout for _ in range(3)}
    equal(len(answers), 1, "number of different answers in three processes")
    equal(module.Flag("menu", 0, only=["lena"]).enabled("lena"), True, "only")


report()
