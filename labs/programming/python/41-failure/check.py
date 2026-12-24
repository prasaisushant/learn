#!/usr/bin/env python3
"""Check resilience.py of the lab 'Living with failure'. It needs only the standard library."""
import importlib.util
import pathlib
import sys
import threading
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
    sys.exit("usage: python3 check.py ~/python/resilience.py")
tools = load_module(sys.argv[1])


class Clock:
    """A clock that only moves when somebody sleeps."""

    def __init__(self):
        self.now, self.pauses = 100.0, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.pauses.append(seconds)
        self.now += seconds


def failing(*errors, result="ok"):
    """Return a function that raises these errors one after the other, then returns."""
    waiting = list(errors)
    calls = []

    def function(*arguments):
        calls.append(arguments)
        if waiting:
            raise waiting.pop(0)
        return result

    function.calls = calls
    return function


@check("Deadline")
def _():
    clock = Clock()
    deadline = tools.Deadline(5, clock)
    equal(deadline.left(), 5)
    equal(deadline.left(at_most=2), 2)
    clock.now += 4
    equal(deadline.left(at_most=2), 1)
    clock.now += 1
    raises(TimeoutError, deadline.left)


def retry(function, clock, attempts=4, base=1, seconds=100, dice=lambda: 1.0):
    return tools.retry(function, attempts=attempts, base=base, deadline=tools.Deadline(seconds, clock),
                       sleep=clock.sleep, dice=dice)


@check("retry: growing pauses, then success")
def _():
    clock = Clock()
    function = failing(TimeoutError(), ConnectionResetError(), TimeoutError())
    equal(retry(function, clock), "ok")
    equal(clock.pauses, [1, 2, 4], "pauses")
    clock = Clock()
    retry(failing(TimeoutError(), TimeoutError()), clock, base=0.1, dice=lambda: 0.5)
    equal([round(pause, 3) for pause in clock.pauses], [0.05, 0.1], "pauses with dice 0.5 and base 0.1")


@check("retry: gives up, and lets other errors through")
def _():
    clock = Clock()
    last = TimeoutError("the last one")
    function = failing(TimeoutError(), TimeoutError(), last, TimeoutError())
    equal(raises(TimeoutError, retry, function, clock, 3) is last, True, "it must raise the last error")
    equal((len(function.calls), len(clock.pauses)), (3, 2), "calls and pauses")
    function = failing(ValueError("wrong card"), TimeoutError())
    raises(ValueError, retry, function, Clock())
    equal(len(function.calls), 1, "calls after a ValueError")


@check("retry: never waits beyond the deadline")
def _():
    clock = Clock()
    function = failing(*[TimeoutError()] * 9)
    raises(TimeoutError, retry, function, clock, 9, 1, 5)
    equal((clock.pauses, len(function.calls)), ([1, 2], 3), "pauses and calls with a budget of 5 s")


def state(breaker, function=None):
    """Return ok, failed or open for a call."""
    try:
        breaker.call(function or failing())
    except tools.BreakerOpen:
        return "open"
    except Exception:
        return "failed"
    return "ok"


def bad():
    raise TimeoutError


@check("Breaker: opens after failures in a row")
def _():
    breaker = tools.Breaker(3, 30, Clock())
    equal(breaker.call(lambda a, b: a + b, 1, 2), 3, "arguments are passed on")
    equal([state(breaker, bad), state(breaker, bad), state(breaker), state(breaker, bad), state(breaker, bad)],
          ["failed", "failed", "ok", "failed", "failed"])
    equal([state(breaker, bad), state(breaker), state(breaker)], ["failed", "open", "open"])
    untouched = failing()
    state(breaker, untouched)
    equal(len(untouched.calls), 0, "calls while open")


@check("Breaker: test call, closing and opening again")
def _():
    clock = Clock()
    breaker = tools.Breaker(2, 30, clock)
    state(breaker, bad), state(breaker, bad)
    clock.now += 29
    equal(state(breaker), "open", "after 29 seconds")
    clock.now += 1
    equal([state(breaker, bad), state(breaker)], ["failed", "open"], "after a failed test call")
    clock.now += 30
    equal([state(breaker), state(breaker, bad), state(breaker)], ["ok", "failed", "ok"], "after a good test call")


@check("Breaker: healthy errors do not count")
def _():
    breaker = tools.Breaker(2, 30, Clock())

    def refused():
        raise ValueError("this card has expired")

    equal([state(breaker, refused) for _ in range(5)] + [state(breaker)], ["failed"] * 5 + ["ok"])
    equal([state(breaker, bad), state(breaker, refused), state(breaker, bad), state(breaker)],
          ["failed", "failed", "failed", "ok"], "a refused card between two failures")


@check("Breaker: several threads")
def _():
    clock = Clock()
    breaker = tools.Breaker(1, 30, clock)
    together = threading.Barrier(3, timeout=5)
    with ThreadPoolExecutor(3) as pool:
        for answer in [pool.submit(breaker.call, together.wait) for _ in range(3)]:
            try:
                answer.result(10)
            except threading.BrokenBarrierError:
                raise AssertionError("only one call at a time gets through. Is the lock held during the call?") from None
    state(breaker, bad)
    clock.now += 30
    inside, go = threading.Event(), threading.Event()

    def slow():
        inside.set()
        go.wait(5)

    test = threading.Thread(target=breaker.call, args=(slow,))
    test.start()
    inside.wait(5)
    second = state(breaker)
    go.set()
    test.join()
    equal((second, state(breaker)), ("open", "ok"), "second call during the test call, and afterwards")


@check("Breaker: a late answer changes nothing")
def _():
    breaker = tools.Breaker(1, 30, Clock())
    inside, go = threading.Event(), threading.Event()

    def slow():
        inside.set()
        go.wait(5)

    early = threading.Thread(target=breaker.call, args=(slow,))
    early.start()
    inside.wait(5)
    state(breaker, bad)
    go.set()
    early.join()
    equal(state(breaker), "open", "after a success that began before the breaker opened")


@check("Bulkhead")
def _():
    bulkhead = tools.Bulkhead(2)
    equal(bulkhead.call(lambda: bulkhead.call(lambda x: x * 2, 21)), 42, "two places")
    raises(tools.Full, bulkhead.call, lambda: bulkhead.call(lambda: bulkhead.call(lambda: 1)))
    for _ in range(3):
        raises(TimeoutError, bulkhead.call, bad)
    equal(bulkhead.call(lambda: bulkhead.call(lambda: 1)), 1, "places after errors")


@check("with_fallback")
def _():
    told = []
    equal(tools.with_fallback(lambda: 1, lambda: 2, told.append), 1)
    equal(told, [], "messages after a success")
    for error in (TimeoutError(), ConnectionRefusedError(), tools.BreakerOpen(), tools.Full()):
        told.clear()
        equal(tools.with_fallback(failing(error), lambda: 2, told.append), 2, type(error).__name__)
        equal(told, [error], "messages")
    raises(KeyError, tools.with_fallback, failing(KeyError("typo")), lambda: 2, told.append)


report()
