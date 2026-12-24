#!/usr/bin/env python3
"""Check cache.py of the lab 'Threads and the GIL'. It needs only the standard library."""
import importlib.util
import pathlib
import sys
import threading
import time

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
    sys.exit("usage: check.py CACHE.PY")
program = load_module(sys.argv[1])


def at_once(actions, limit=5):
    """Start all actions at the same moment, each in its own thread. Return their results."""
    gate = threading.Barrier(len(actions))
    answers = [None] * len(actions)

    def start(number, action):
        gate.wait(timeout=limit)
        try:
            answers[number] = action()
        except Exception as error:
            answers[number] = error

    threads = [threading.Thread(target=start, args=pair, daemon=True) for pair in enumerate(actions)]
    for thread in threads:
        thread.start()
    end = time.monotonic() + limit
    for thread in threads:
        thread.join(timeout=max(0, end - time.monotonic()))
    if any(thread.is_alive() for thread in threads):
        raise AssertionError(f"still running after {limit} seconds, perhaps a deadlock")
    return answers


class Loader:
    """A slow source that writes down who has asked."""

    def __init__(self, seconds=0.0):
        self.seconds = seconds
        self.calls = []

    def __call__(self, key):
        self.calls.append(key)
        time.sleep(self.seconds)
        return f"value of {key}"


@check("a missing value is loaded, a known one is not loaded again")
def _():
    cache, load = program.Cache(), Loader()
    equal([cache.get("a", load), cache.get("a", load), cache.get("b", load)], ["value of a", "value of a", "value of b"])
    equal(load.calls, ["a", "b"], "calls of load")


@check("50 threads want the same key: loaded once, all get the value")
def _():
    cache, load = program.Cache(), Loader(0.2)
    answers = at_once([lambda: cache.get("a", load)] * 50)
    equal(set(answers), {"value of a"}, "answers")
    equal(load.calls, ["a"], "calls of load")


@check("different keys do not wait for each other")
def _():
    cache, load = program.Cache(), Loader(0.3)
    start = time.monotonic()
    at_once([lambda key=key: cache.get(key, load) for key in "abcdefgh"])
    took = time.monotonic() - start
    if took > 1.2:
        raise AssertionError(f"8 keys with 0.3 seconds each took {took:.1f} s, so they were loaded in turn")


@check("a known key does not wait while another one is loading")
def _():
    cache = program.Cache()
    cache.get("known", Loader())
    slow = threading.Thread(target=cache.get, args=("slow", Loader(1.0)), daemon=True)
    slow.start()
    time.sleep(0.1)
    start = time.monotonic()
    cache.get("known", Loader())
    if time.monotonic() - start > 0.5:
        raise AssertionError("the known key had to wait for the slow one")


@check("an error reaches the caller, is not saved, and leaves no lock behind")
def _():
    cache = program.Cache()

    def fail(_key):
        raise ConnectionError("the database is away")

    raises(ConnectionError, cache.get, "a", fail)
    equal(at_once([lambda: cache.get("a", Loader())]), ["value of a"], "the next call")


@check("None is a value, too")
def _():
    cache, calls = program.Cache(), []

    def load(key):
        calls.append(key)

    equal([cache.get("a", load), cache.get("a", load)], [None, None])
    equal(calls, ["a"], "calls of load")


@check("forget: the next call loads again, unknown keys are fine")
def _():
    cache, load = program.Cache(), Loader()
    cache.get("a", load)
    cache.forget("a")
    cache.forget("never seen")
    cache.get("a", load)
    equal(load.calls, ["a", "a"], "calls of load")


report()
