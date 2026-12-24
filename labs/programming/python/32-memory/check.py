#!/usr/bin/env python3
"""Check memory.py of the lab 'Objects and memory'. It needs only the standard library."""
import importlib.util
import pathlib
import sys
import threading
import tracemalloc
from collections import deque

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
    sys.exit("usage: check.py MEMORY.PY")
program = load_module(sys.argv[1])


@check("BoundedCache: saves, returns, replaces, and has a length")
def _():
    cache = program.BoundedCache(3)
    cache.put("a", 1)
    cache.put("b", None)
    cache.put("a", 2)
    equal([cache.get("a"), cache.get("b", "missing"), cache.get("c"), cache.get("c", 7)], [2, None, None, 7])
    equal(len(cache), 2, "length")


@check("BoundedCache: the one that was not used for the longest time goes")
def _():
    cache = program.BoundedCache(3)
    for key in "abc":
        cache.put(key, key)
    cache.get("a")
    cache.put("b", "new")
    cache.put("d", "d")
    equal([cache.get(key) for key in "abcd"], ["a", "new", None, "d"])
    for number in range(1000):
        cache.put(number, number)
    equal(len(cache), 3, "length after 1,000 entries")


@check("deep_size: lists, tuples, sets and dictionaries with their content")
def _():
    text, number = "x" * 1000, 10**40
    size = sys.getsizeof
    for thing in ([text, number], (text, number), {text, number}, frozenset([text, number]), {text: number}):
        equal(program.deep_size(thing), size(thing) + size(text) + size(number), type(thing).__name__)
    equal(program.deep_size([[[text]]]), 3 * size([text]) + size(text), "three lists in each other")


@check("deep_size: each object counts once")
def _():
    text = "x" * 1000
    many = [text] * 100
    equal(program.deep_size(many), sys.getsizeof(many) + sys.getsizeof(text))
    equal(program.deep_size(text), sys.getsizeof(text), "a single text")


@check("deep_size: rings come to an end")
def _():
    ring = [None]
    ring[0] = ring
    answer = []
    helper = threading.Thread(target=lambda: answer.append(program.deep_size(ring)), daemon=True)
    helper.start()
    helper.join(timeout=3)
    if not answer:
        raise AssertionError("no answer after 3 seconds, or an error")
    equal(answer[0], sys.getsizeof(ring))


@check("deep_size: attributes of objects, with and without slots")
def _():
    class Normal:
        def __init__(self, text):
            self.text = text

    class Slim:
        __slots__ = ("empty", "text")

        def __init__(self, text):
            self.text = text

    text = "x" * 50_000
    for kind in (Normal, Slim):
        size = program.deep_size(kind(text))
        if not 50_000 <= size <= 52_000:
            raise AssertionError(f"an object of {kind.__name__} with a text of 50,000 characters weighs {size}")


@check("growth: finds a leak, and how large it is")
def _():
    kept = []
    each = program.growth(lambda: kept.append(bytearray(2000)), runs=300)
    if not 2000 <= each <= 2300:
        raise AssertionError(f"about 2,060 bytes stay after each call, but the result is {each}")
    equal(len(kept), 600, "number of calls with runs=300")


@check("growth: a healthy function leaves nothing, and the measuring is switched off again")
def _():
    recent = deque(maxlen=200)
    each = program.growth(lambda: recent.append(bytearray(2000)), runs=300)
    if each > 1500:
        raise AssertionError(f"200 entries stay for 300 calls, but the result is {each}")
    each = program.growth(lambda: sum(range(100)))
    if each > 10:
        raise AssertionError(f"nothing stays, but the result is {each}")
    equal(tracemalloc.is_tracing(), False, "tracemalloc is still running")


report()
