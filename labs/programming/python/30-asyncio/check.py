#!/usr/bin/env python3
"""Check many.py of the lab 'asyncio'. It needs only the standard library."""
import asyncio
import importlib.util
import pathlib
import sys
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
    sys.exit("usage: check.py MANY.PY")
program = load_module(sys.argv[1])


def run(coroutine, limit=5):
    """Run a coroutine, but do not wait forever."""
    async def limited():
        task = asyncio.ensure_future(coroutine)
        done, _ = await asyncio.wait([task], timeout=limit)
        if not done:
            task.cancel()
            raise AssertionError(f"still running after {limit} seconds")
        return task.result()

    return asyncio.run(limited())


class Source:
    """Answers after a while, and counts how many calls run at the same time."""

    def __init__(self, seconds):
        self.seconds = seconds  # name: seconds
        self.now = self.most = 0
        self.cancelled = []

    async def __call__(self, name):
        self.now += 1
        self.most = max(self.most, self.now)
        try:
            await asyncio.sleep(self.seconds[name])
        except asyncio.CancelledError:
            self.cancelled.append(name)
            raise
        finally:
            self.now -= 1
        if name.startswith("bad"):
            raise ConnectionError(name)
        return name.upper()


@check("ask_all: results in the given order, not in the order of the answers")
def _():
    source = Source({"a": 0.06, "b": 0.01, "c": 0.03})
    results, errors = run(program.ask_all(["a", "b", "c"], source))
    equal(list(results.items()), [("a", "A"), ("b", "B"), ("c", "C")])
    equal(errors, {}, "errors")
    equal(run(program.ask_all([], source)), ({}, {}), "without names")


@check("ask_all: at the same time, but never more than the limit")
def _():
    names = [f"n{number}" for number in range(40)]
    source = Source(dict.fromkeys(names, 0.05))
    start = time.monotonic()
    results, _errors = run(program.ask_all(names, source, limit=8))
    equal(len(results), 40, "number of results")
    equal(source.most, 8, "most calls at the same time")
    if time.monotonic() - start > 1:
        raise AssertionError("40 calls with 0.05 seconds each, 8 at once, took more than a second")


@check("ask_all: errors are collected, and do not disturb the others")
def _():
    source = Source({"a": 0.05, "bad1": 0, "b": 0.05, "bad2": 0.01})
    results, errors = run(program.ask_all(["bad2", "a", "bad1", "b"], source))
    equal(results, {"a": "A", "b": "B"})
    equal([(name, type(error).__name__) for name, error in errors.items()],
          [("bad2", "ConnectionError"), ("bad1", "ConnectionError")], "errors")


@check("ask_all: a timeout for each call, without the waiting for its turn")
def _():
    names = [f"n{number}" for number in range(6)]
    source = Source(dict.fromkeys(names, 0.1) | {"slow": 30})
    results, errors = run(program.ask_all([*names, "slow"], source, limit=1, timeout=0.25))
    equal(list(results), names, "names with a result")
    equal([type(error) for error in errors.values()], [TimeoutError], "errors")
    equal(source.cancelled, ["slow"], "cancelled calls")


@check("ask_all: cancelling it cancels the running calls")
def _():
    source = Source({"a": 30, "b": 30})

    async def scene():
        task = asyncio.create_task(program.ask_all(["a", "b"], source, timeout=60))
        await asyncio.sleep(0.05)
        task.cancel()
        await asyncio.wait([task], timeout=2)
        return task.done() and task.cancelled()

    equal(run(scene()), True, "ended with CancelledError")
    equal(sorted(source.cancelled), ["a", "b"], "cancelled calls")


@check("first: the fastest successful one wins, errors are skipped")
def _():
    source = Source({"bad": 0, "slow": 0.5, "quick": 0.05})
    start = time.monotonic()
    equal(run(program.first([source(name) for name in ["slow", "bad", "quick"]])), "QUICK")
    if time.monotonic() - start > 0.4:
        raise AssertionError("it waited for the slow one")


@check("first: the others are cancelled and have cleaned up when it returns")
def _():
    cleaned = []

    async def careful(name):
        try:
            await asyncio.sleep(30)
        finally:
            await asyncio.sleep(0.02)
            cleaned.append(name)

    async def quick():
        await asyncio.sleep(0.02)
        return "done"

    async def scene():
        answer = await program.first([careful("a"), quick(), careful("b")])
        return answer, sorted(cleaned)

    equal(run(scene()), ("done", ["a", "b"]))


@check("first: if all fail, there is an ExceptionGroup with all errors")
def _():
    source = Source({"bad1": 0, "bad2": 0.02})
    error = raises(ExceptionGroup, run, program.first([source("bad1"), source("bad2")]))
    equal(sorted(str(e) for e in error.exceptions), ["bad1", "bad2"], "errors in the group")


report()
