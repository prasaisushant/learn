#!/usr/bin/env python3
"""Check conductor.py of the lab 'Choosing between them'. It needs only the standard library."""
import asyncio
import importlib.util
import itertools
import pathlib
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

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
    sys.exit("usage: check.py CONDUCTOR.PY")
program = load_module(sys.argv[1])


def run(coroutine, limit=10):
    """Run a coroutine, but do not wait forever."""
    async def limited():
        task = asyncio.ensure_future(coroutine)
        done, _ = await asyncio.wait([task], timeout=limit)
        if not done:
            task.cancel()
            raise AssertionError(f"still running after {limit} seconds")
        return task.result()

    return asyncio.run(limited())


class Kitchen:
    """Fetches and works, and counts how many names are under way."""

    def __init__(self, fetching=0.01, working=0.01):
        self.fetching, self.working = fetching, working
        self.lock = threading.Lock()
        self.now = self.most = 0
        self.threads = set()

    async def fetch(self, name):
        with self.lock:
            self.now += 1
            self.most = max(self.most, self.now)
        await asyncio.sleep(self.fetching)
        if name == "gone":
            with self.lock:
                self.now -= 1
            raise ConnectionError("gone")
        return name.encode()

    def work(self, data):
        try:
            self.threads.add(threading.current_thread().name)
            time.sleep(self.working)
            if data == b"rotten":
                raise ValueError("rotten")
            return data.decode().upper()
        finally:
            with self.lock:
                self.now -= 1


@check("fetches, works in the pool, and keeps the order")
def _():
    kitchen = Kitchen()
    with ThreadPoolExecutor(3, thread_name_prefix="cook") as pool:
        results, errors = run(program.run(["c", "a", "b"], kitchen.fetch, kitchen.work, pool))
    equal(list(results.items()), [("c", "C"), ("a", "A"), ("b", "B")])
    equal(errors, {}, "errors")
    if not all(name.startswith("cook") for name in kitchen.threads):
        raise AssertionError(f"work ran in {kitchen.threads}, and not in the pool")


@check("errors from fetch and from work are collected")
def _():
    kitchen = Kitchen()
    with ThreadPoolExecutor(3) as pool:
        results, errors = run(program.run(["a", "gone", "rotten", "b"], kitchen.fetch, kitchen.work, pool, limit=2))
    equal(results, {"a": "A", "b": "B"})
    equal([(name, type(error)) for name, error in errors.items()],
          [("gone", ConnectionError), ("rotten", ValueError)], "errors")


@check("never more than the limit from the beginning of fetch to the end of work")
def _():
    kitchen = Kitchen(fetching=0.001, working=0.02)
    names = [f"n{number}" for number in range(40)]
    with ThreadPoolExecutor(2) as pool:
        results, _errors = run(program.run(names, kitchen.fetch, kitchen.work, pool, limit=5))
    equal(len(results), 40, "number of results")
    equal(kitchen.most, 5, "most names under way")


@check("fetching and working overlap, so it is fast")
def _():
    kitchen = Kitchen(fetching=0.1, working=0.1)
    names = [f"n{number}" for number in range(16)]
    start = time.monotonic()
    with ThreadPoolExecutor(8) as pool:
        run(program.run(names, kitchen.fetch, kitchen.work, pool, limit=8))
    took = time.monotonic() - start
    if took > 1.2:
        raise AssertionError(f"16 names, 8 under way, 0.2 seconds each: expected about 0.4 s, took {took:.1f} s")


@check("the event loop goes on while the pool is working")
def _():
    kitchen = Kitchen(fetching=0, working=0.4)
    beats = []

    async def heart():
        while True:
            beats.append(time.monotonic())
            await asyncio.sleep(0.01)

    async def scene(pool):
        task = asyncio.create_task(heart())
        await program.run(["a", "b"], kitchen.fetch, kitchen.work, pool)
        task.cancel()

    with ThreadPoolExecutor(2) as pool:
        run(scene(pool))
    pause = max((b - a for a, b in zip(beats, beats[1:])), default=9)
    if pause > 0.2:
        raise AssertionError(f"the loop stood still for {pause:.2f} seconds")


@check("a long generator is only read as far as needed")
def _():
    kitchen = Kitchen(fetching=0.01, working=0.01)
    read, ahead = 0, []

    def names():
        nonlocal read
        for number in itertools.count():
            if number == 60:
                return
            read += 1
            ahead.append(read - len(done))
            yield f"n{number}"

    done = []

    def work(data):
        answer = kitchen.work(data)
        done.append(answer)
        return answer

    with ThreadPoolExecutor(2) as pool:
        results, _errors = run(program.run(names(), kitchen.fetch, work, pool, limit=4))
    equal(len(results), 60, "number of results")
    if max(ahead) > 6:
        raise AssertionError(f"with limit=4, {max(ahead)} names were read ahead")


report()
