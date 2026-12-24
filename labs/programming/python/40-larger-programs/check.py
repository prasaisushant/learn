#!/usr/bin/env python3
"""Check the package vouchers of the lab 'Designing a larger program'. It needs only the standard library."""
import ast
import dataclasses
import itertools
import logging
import pathlib
import sys
import tempfile
from datetime import date, timedelta

results = []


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
    sys.exit("usage: python3 check.py ~/python/vouchers")
package = pathlib.Path(sys.argv[1]).resolve()
if package.name != "vouchers":
    sys.exit("the directory of the package must be called vouchers")
for name in ("core.py", "service.py", "sqlite_store.py"):
    if not (package / name).is_file():
        sys.exit(f"{name} is missing in {package}")
sys.path.insert(0, str(package.parent))
from vouchers import core, service, sqlite_store  # noqa: E402

DAY = date(2027, 3, 1)
LAST = DAY + timedelta(days=365)


class MemoryStore:
    def __init__(self):
        self.vouchers = {}

    def save(self, voucher):
        self.vouchers[voucher.code] = voucher

    def load(self, code):
        return self.vouchers.get(code)


class Messenger:
    def __init__(self, broken=False):
        self.broken, self.told = broken, []

    def tell(self, guest, text):
        if self.broken:
            raise ConnectionError("no mail today")
        self.told.append((guest, text))


def make_shop(store, messenger=None, today=lambda: DAY):
    codes = map("code-{}".format, itertools.count(1))
    return service.VoucherShop(store, messenger or Messenger(), codes.__next__, today)


@check("core: make_voucher")
def _():
    voucher = core.make_voucher("a1", "ana", 5000, DAY)
    equal(voucher, core.Voucher("a1", "ana", 5000, LAST))
    raises(dataclasses.FrozenInstanceError, setattr, voucher, "cents", 1)
    for cents in (500, 20_000):
        equal(core.make_voucher("a1", "ana", cents, DAY).cents, cents)
    for guest, cents in (("ana", 499), ("ana", 20_001), ("ana", -500), ("", 5000)):
        raises(core.VoucherError, core.make_voucher, "a1", guest, cents, DAY)


@check("core: redeem returns a new voucher")
def _():
    voucher = core.make_voucher("a1", "ana", 5000, DAY)
    equal(core.redeem(voucher, 700, DAY), core.Voucher("a1", "ana", 4300, LAST))
    equal(voucher.cents, 5000, "the old voucher")
    equal(core.redeem(voucher, 5000, LAST).cents, 0, "everything, on the last day")


@check("core: redeem refuses")
def _():
    voucher = core.make_voucher("a1", "ana", 5000, DAY)
    for cents, day in ((5001, DAY), (0, DAY), (-1, DAY), (100, LAST + timedelta(days=1))):
        raises(core.VoucherError, core.redeem, voucher, cents, day)


@check("service: sell and redeem")
def _():
    store, messenger = MemoryStore(), Messenger()
    shop = make_shop(store, messenger)
    sold = shop.sell("ana", 5000)
    equal((sold.code, store.load("code-1")), ("code-1", sold))
    equal([guest for guest, text in messenger.told if "code-1" in text], ["ana"], "messages with the code")
    equal(shop.redeem("code-1", 700).cents, 4300)
    equal(shop.redeem("code-1", 300).cents, 4000, "after the second time")
    equal(store.load("code-1").cents, 4000, "in the store")


@check("service: refused things change nothing")
def _():
    store, messenger = MemoryStore(), Messenger()
    shop = make_shop(store, messenger)
    raises(core.VoucherError, shop.sell, "ana", 1)
    equal((store.vouchers, messenger.told), ({}, []), "store and messages")
    raises(core.VoucherError, shop.redeem, "unknown", 100)
    shop.sell("ana", 5000)
    code = next(iter(store.vouchers))
    raises(core.VoucherError, shop.redeem, code, 9999)
    equal(store.load(code).cents, 5000, "in the store")
    late = make_shop(store, today=lambda: LAST + timedelta(days=1))
    raises(core.VoucherError, late.redeem, code, 100)


@check("service: sells although telling fails")
def _():
    store = MemoryStore()
    logging.disable()
    sold = make_shop(store, Messenger(broken=True)).sell("ana", 5000)
    logging.disable(logging.NOTSET)
    equal(store.load(sold.code), sold)


@check("sqlite_store: the same contract")
def _():
    with tempfile.TemporaryDirectory() as directory:
        path = pathlib.Path(directory) / "test.db"
        store = sqlite_store.SqliteStore(path)
        equal(store.load("nothing"), None)
        shop = make_shop(store)
        shop.sell("ana", 5000)
        shop.sell("ben", 900)
        shop.redeem("code-1", 700)
        again = sqlite_store.SqliteStore(path)
        equal(again.load("code-1"), core.Voucher("code-1", "ana", 4300, LAST), "after opening it again")
        equal(again.load("code-2").cents, 900)


def imported(name):
    """Return the names of all modules that a file of the package imports."""
    found = set()
    for node in ast.walk(ast.parse((package / name).read_text())):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            base = ("vouchers." if node.level else "") + (node.module or "")
            found |= {base.rstrip("."), *(f"{base.rstrip('.')}.{alias.name}" for alias in node.names)}
    return found


@check("the core knows nobody")
def _():
    names = imported("core.py")
    wrong = [name for name in names if name.split(".")[0] in {"vouchers", "sqlite3", "smtplib", "random", "secrets"}]
    equal(sorted(wrong), [], "forbidden imports in core.py")
    calls = {node.attr for node in ast.walk(ast.parse((package / "core.py").read_text()))
             if isinstance(node, ast.Attribute)} & {"today", "now"}
    equal(calls, set(), "core.py asks for the time itself")


@check("the service knows only the core")
def _():
    names = [name for name in imported("service.py") if name.startswith("vouchers") or name == "sqlite3"]
    wrong = [name for name in names if name != "vouchers" and not name.startswith("vouchers.core")]
    equal(wrong, [], "forbidden imports in service.py")


report()
