#!/usr/bin/env python3
"""Check limits.py of the lab 'Load and limits'. It needs only the standard library."""
import asyncio
import importlib.util
import pathlib
import sys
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
    sys.exit("usage: python3 check.py ~/python/limits.py")
module = load_module(sys.argv[1])


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


@check("Bucket: a burst, then the rate, never more than burst")
def _():
    clock = Clock()
    bucket = module.Bucket(5, 10, clock)
    answers = [bucket.take() for _ in range(12)]
    equal(answers[:10], [0] * 10, "the first 10")
    equal([round(answer, 6) for answer in answers[10:]], [0.2, 0.2], "waiting time")
    clock.now = 0.1
    equal(round(bucket.take(), 6), 0.1, "waiting time after 0.1 s")
    clock.now = 1000
    equal([bucket.take() for _ in range(20)].count(0), 10, "after a long break")
    allowed = 0
    for step in range(1, 1001):
        clock.now = 1000 + step / 100
        allowed += bucket.take() == 0
    equal(49 <= allowed <= 51, True, f"{allowed} allowed in 10 seconds, expected about 50")


@check("Limiter: one bucket per key, limited memory")
def _():
    clock = Clock()
    limiter = module.Limiter(1, 2, clock, max_keys=3)
    equal([limiter.take("ana") == 0 for _ in range(3)], [True, True, False], "ana")
    equal(limiter.take("ben"), 0, "ben is not affected by ana")
    limiter.take("carla")
    equal(limiter.take("ana") > 0, True, "ana is still limited")
    limiter.take("dana")
    equal(limiter.take("ana") > 0, True, "ana was used recently, so ben is thrown away")


def cache(seconds=60, max_size=100, **options):
    clock = Clock()
    return clock, module.Cache(seconds, max_size, clock, **options)


@check("Cache: remembers, runs out, stays small, also remembers None")
def _():
    clock, one = cache(max_size=2)
    asked = []

    def load(key):
        asked.append(key)
        return None if key == "unicorn" else key.upper()

    equal([one.get("tea", load), one.get("tea", load)], ["TEA", "TEA"], "values")
    equal([one.get("unicorn", load), one.get("unicorn", load)], [None, None], "a value that is None")
    equal(asked, ["tea", "unicorn"], "questions")
    one.get("tea", load)
    one.get("cake", load)
    one.get("tea", load)
    equal(asked, ["tea", "unicorn", "cake"], "tea was used recently, so unicorn is thrown away")
    one.get("unicorn", load)
    equal(len(asked), 4, "unicorn is loaded again")
    clock.now = 60
    one.get("unicorn", load)
    equal(len(asked), 5, "after the expiry date")


@check("Cache: 50 threads, one question. Other keys do not wait")
def _():
    _, one = cache()
    asked = []

    def slow(key):
        asked.append(key)
        time.sleep(0.2)
        return key

    with ThreadPoolExecutor(51) as pool:
        futures = [pool.submit(one.get, "tea", slow) for _ in range(50)]
        time.sleep(0.05)
        begin = time.monotonic()
        equal(pool.submit(one.get, "cake", str.upper).result(), "CAKE", "another key")
        equal(time.monotonic() - begin < 0.1, True, "another key does not wait for tea")
        equal({future.result() for future in futures}, {"tea"}, "answers")
    equal(asked, ["tea"], "questions")


@check("Cache: errors reach all who wait, are not stored, old values help")
def _():
    clock, one = cache(stale=100)

    def fail(key):
        time.sleep(0.05)
        raise TimeoutError("database")

    with ThreadPoolExecutor(5) as pool:
        futures = [pool.submit(one.get, "tea", fail) for _ in range(5)]
        equal([type(future.exception(timeout=5)) for future in futures], [TimeoutError] * 5, "errors")
    equal(one.get("tea", str.upper), "TEA", "the next attempt")
    clock.now = 159
    equal(one.get("tea", fail), "TEA", "an old value, 99 seconds after its expiry date")
    clock.now = 161
    raises(TimeoutError, one.get, "tea", fail)


@check("run_load: an open load, measured from the planned start")
def _():
    async def main():
        lock = asyncio.Lock()
        number = 0

        async def server():
            nonlocal number
            async with lock:
                number += 1
                await asyncio.sleep(0.4 if number == 20 else 0.0005)

        return await module.run_load(server, 100, 1)

    begin = time.monotonic()
    report = asyncio.run(main())
    equal((report.count, report.errors), (100, 0), "count and errors")
    equal(0.9 < time.monotonic() - begin < 1.6, True, "duration of about one second")
    equal(report.quantile(0.1) < 0.1, True, "p10 is small")
    equal(0.15 < report.quantile(0.9) < 0.45, True, f"p90 is {report.quantile(0.9):.3f} s, it must show the standstill")
    equal(report.quantile(1) >= 0.39, True, "the largest value")


@check("run_load: errors are counted, not raised; a blocked loop counts")
def _():
    async def main():
        number = 0

        async def server():
            nonlocal number
            number += 1
            if number % 4 == 0:
                raise ConnectionError
            if number == 21:
                time.sleep(0.3)

        return await module.run_load(server, 100, 0.6)

    report = asyncio.run(main())
    equal((report.count, report.errors), (60, 15), "count and errors")
    late = sum(one > 0.1 for one in report.times)
    equal(late >= 10, True, f"{late} requests over 0.1 s. Measure from the planned start, not from the real one")
    equal(module.Report([], 3).quantile(0.5), None, "no successful request")


@check("Gate: full means no, at once, and places come back")
def _():
    async def main():
        gate = module.Gate(3)

        async def one():
            try:
                async with gate:
                    await asyncio.sleep(0.02)
                    return "ok"
            except module.Overloaded:
                return "full"

        loop = asyncio.get_running_loop()
        begin = loop.time()
        equal((await asyncio.gather(*(one() for _ in range(10)))).count("ok"), 3, "allowed")
        equal(loop.time() - begin < 0.2, True, "nobody waits")

        async def crash():
            async with gate:
                raise KeyError

        for _ in range(5):
            try:
                await crash()
            except KeyError:
                pass
        equal((await asyncio.gather(*(one() for _ in range(3)))), ["ok"] * 3, "after errors, all places are free")

    asyncio.run(main())


@check("servers: rounded up, with a reserve")
def _():
    equal(module.servers(34, 40), 3, "34 per second, 40 per server")
    equal(module.servers(100, 100, load=1, may_fail=0), 1, "exactly one")
    equal(module.servers(1000, 100, load=0.5, may_fail=2), 22, "20 plus 2")


report()
