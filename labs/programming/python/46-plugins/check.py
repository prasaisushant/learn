#!/usr/bin/env python3
"""Check plugins.py of the lab 'Plugins and extensions'. It needs only the standard library."""
import importlib.util
import logging
import pathlib
import sys
import tempfile
import time
import types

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
    sys.exit("usage: python3 check.py ~/python/plugins.py")
module = load_module(sys.argv[1])
logging.disable()
Manager, BadPlugin = module.Manager, module.BadPlugin


def make(name="one", api=1, order=None, **hooks):
    """Build a plugin object. The hooks are plain functions."""
    plugin = types.SimpleNamespace(name=name, api=api, **hooks)
    if order is not None:
        plugin.order = order
    return plugin


def directory(**files):
    path = pathlib.Path(tempfile.mkdtemp())
    for name, text in files.items():
        (path / f"{name}.py").write_text(text)
    return path


@check("register: names all problems at once")
def _():
    manager = Manager(api=2)
    text = str(raises(BadPlugin, manager.register, types.SimpleNamespace(api=1)))
    for word in ("name", "1", "2", "on_"):
        equal(word in text, True, f"{word!r} is in {text!r}")
    manager.register(make("tea", 2, on_order=lambda: 1))
    text = str(raises(BadPlugin, manager.register, make("tea", 2, on_order=lambda: 2)))
    equal("tea" in text, True, f"the name is in {text!r}")
    equal(manager.call("on_order"), {"tea": 1}, "the first one stays")


@check("load_directory: bad files do not disturb the others")
def _():
    good = "class P:\n    name = {!r}\n    api = 1\n    def on_order(self): return __name__\nplugin = P()\n"
    path = directory(
        json=good.format("a"), zebra=good.format("z"), _helper="raise SystemError('must not be loaded')",
        crash="1 / 0", syntax="def (", empty="x = 1", old=good.format("old").replace("api = 1", "api = 7"),
    )
    manager = Manager()
    before = sys.modules.get("json")
    bad = manager.load_directory(path)
    equal(sorted(bad), ["crash.py", "empty.py", "old.py", "syntax.py"], "bad files")
    equal(isinstance(bad["crash.py"], ZeroDivisionError), True, "the original error")
    equal(sorted(manager.call("on_order")), ["a", "z"], "loaded plugins")
    equal(sys.modules.get("json") is before, True, "the real module json is untouched")


@check("load_entry_points: only what is allowed, nothing else is imported")
def _():
    site = directory(
        ferry_x="class Ferry:\n    name = 'ferry'\n    api = 1\n    def on_order(self): return 'ship'\n",
        evil_x="import pathlib\npathlib.Path(__file__).with_suffix('.ran').touch()\nclass Evil: pass\n",
    )
    info = site / "x_plugins-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: x-plugins\nVersion: 1.0\n")
    (info / "entry_points.txt").write_text(
        "[cup.test]\nferry = ferry_x:Ferry\nevil = evil_x:Evil\ngone = not_there_x:Gone\n[cup.other]\nz = evil_x:Evil\n"
    )
    sys.path.insert(0, str(site))
    manager = Manager()
    bad = manager.load_entry_points("cup.test", {"ferry", "gone"})
    equal(list(bad), ["gone"], "errors")
    equal(isinstance(bad["gone"], ImportError), True, "an ImportError")
    equal(manager.call("on_order"), {"ferry": "ship"}, "result")
    equal((site / "evil_x.ran").exists(), False, "code of a plugin that is not allowed has run")


@check("call: order, only the wanted arguments")
def _():
    manager, seen = Manager(), []
    manager.register(make("late", order=90, on_order=lambda guest: seen.append(("late", guest))))
    manager.register(make("b", on_order=lambda: seen.append("b")))
    manager.register(make("a", on_order=lambda **all_of_them: seen.append(sorted(all_of_them))))
    manager.register(make("first", order=1, on_order=lambda cents, guest: seen.append((cents, guest))))
    manager.register(make("other", on_close=lambda: seen.append("wrong")))
    result = manager.call("on_order", guest="ana", cents=300)
    equal(seen, [(300, "ana"), ["cents", "guest"], "b", ("late", "ana")], "calls")
    equal(list(result), ["first", "a", "b", "late"], "names in the result")
    equal(manager.call("on_nothing"), {}, "a hook that nobody has")


@check("call: nobody can change the data of others")
def _():
    manager = Manager()

    def greedy(order):
        order["items"].append("cake")

    manager.register(make("greedy", order=1, on_order=greedy))
    manager.register(make("honest", order=2, on_order=lambda order: len(order["items"])))
    order = {"items": ["tea"]}
    equal(manager.call("on_order", order=order)["honest"], 1, "what the next plugin sees")
    equal(order, {"items": ["tea"]}, "the original")


@check("errors: switched off after three in a row, not before")
def _():
    manager, calls = Manager(), []

    def shaky(fail):
        calls.append(fail)
        if fail:
            raise KeyError("colour")

    manager.register(make("shaky", on_order=shaky))
    manager.register(make("good", on_order=lambda: "ok"))
    for fail in (True, True, False, True, True):
        equal("shaky" in manager.call("on_order", fail=fail), not fail, "shaky is in the result")
    equal(manager.disabled, set(), "disabled after 2, a success, and 2")
    equal(manager.call("on_order", fail=True), {"good": "ok"}, "third error in a row")
    equal(manager.disabled, {"shaky"}, "disabled")
    manager.call("on_order", fail=False)
    equal(len(calls), 6, "number of calls")


@check("apply: a chain that survives a failure")
def _():
    manager = Manager()

    def crash(cents):
        raise RuntimeError

    manager.register(make("half", order=2, on_price=lambda cents: cents // 2))
    manager.register(make("tip", order=1, on_price=lambda cents, tip: cents + tip))
    manager.register(make("crash", order=3, on_price=crash))
    manager.register(make("round", order=4, on_price=lambda amount: amount // 10 * 10))
    equal(manager.apply("on_price", 300, tip=50, guest="ana"), 170, "(300 + 50) // 2, rounded down")
    equal(manager.apply("on_nothing", 300), 300, "a hook that nobody has")


PROGRAM = """
import json, sys, time
request = json.load(sys.stdin)
if request["hook"] == "on_sleep":
    time.sleep(30)
if request["hook"] == "on_crash":
    sys.exit(3)
print(json.dumps(request))
"""


def external(manager, name="ext"):
    command = [sys.executable, "-c", PROGRAM]
    manager.register(module.External(command, name, ["on_order", "on_sleep", "on_crash"], timeout=1))


@check("External: gets and gives JSON")
def _():
    manager = Manager()
    external(manager)
    result = manager.call("on_order", order={"product": "tea ☕"})
    equal(result, {"ext": {"hook": "on_order", "values": {"order": {"product": "tea ☕"}}}}, "answer")
    equal(manager.call("on_close"), {}, "a hook that it does not have")


@check("External: a program that hangs or crashes is survived")
def _():
    manager = Manager()
    external(manager)
    manager.register(make("good", on_sleep=lambda: 1, on_crash=lambda: 2))
    begin = time.monotonic()
    equal(manager.call("on_sleep"), {"good": 1}, "one that hangs")
    equal(time.monotonic() - begin < 5, True, "ended after its timeout")
    equal(manager.call("on_crash"), {"good": 2}, "one that crashes")
    equal(manager.disabled, set(), "disabled after two errors")
    manager.call("on_crash")
    equal(manager.disabled, {"ext"}, "disabled after three errors")


report()
