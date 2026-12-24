#!/usr/bin/env python3
"""Check fast.py of the lab 'Performance'. It needs only the standard library."""
import copy
import importlib.util
import pathlib
import random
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
    sys.exit("usage: check.py FAST.PY")
program = load_module(sys.argv[1])
slow = load_module(pathlib.Path(__file__).with_name("slow.py"))
LIMIT = 2.0  # seconds. A good solution needs less than a tenth of it.


def same(name, *cases):
    """Compare a function with the slow version."""
    for case in cases:
        before = copy.deepcopy(case)
        equal(getattr(program, name)(*case), getattr(slow, name)(*before), f"{name}{str(before)[:120]}")
        equal(case, before, f"{name} must not change its arguments")


def quick(name, *case):
    """Return the result, and complain if it takes too long."""
    answer = []

    def start():
        begin = time.perf_counter()
        try:
            result = getattr(program, name)(*case)
            answer.append((result, time.perf_counter() - begin))
        except Exception as error:
            answer.append((error, 0))

    helper = threading.Thread(target=start, daemon=True)
    helper.start()
    helper.join(timeout=LIMIT)
    if not answer:
        raise AssertionError(f"{name} is not finished after {LIMIT:.0f} seconds")
    result, _took = answer[0]
    if isinstance(result, Exception):
        raise result
    return result


rng = random.Random(4)
N = 100_000


@check("best_sellers: the same results")
def _():
    many = [rng.choice("abcdefgh") for _ in range(200)]
    same("best_sellers", ([], 3), (list("bbaacc"), 2), (list("abcab"), 9), (many, 5), (many, 0))


@check("best_sellers: fast")
def _():
    products = [f"p{number}" for number in range(N)] + ["p7", "p5", "p7"]
    equal(quick("best_sellers", products, 2), [("p7", 3), ("p5", 2)])


@check("with_names: the same results")
def _():
    same("with_names", ([(1, 390), (9, 250), (1, 100)], [(1, "Ana"), (2, "Ben"), (1, "Otto")]), ([], []), ([(1, 5)], []))


@check("with_names: fast")
def _():
    people = [(number, f"guest {number}") for number in range(N)]
    result = quick("with_names", [(number, 1) for number in reversed(range(N))], people)
    equal((result[0], len(result)), ((f"guest {N - 1}", 1), N))


@check("moving_sum: the same results")
def _():
    values = [rng.randrange(-50, 50) for _ in range(60)]
    same("moving_sum", ([1, 2, 3, 4], 2), (values, 1), (values, 7), (values, 60), (values, 61), ([], 3))


@check("moving_sum: fast")
def _():
    result = quick("moving_sum", [1] * N, N // 2)
    equal((len(result), set(result)), (N // 2 + 1, {N // 2}))


@check("serve: the same results")
def _():
    guests = [(f"g{number}", rng.random() < 0.5) for number in range(50)]
    same("serve", (guests, 50), (guests, 30), (guests, 0), ([], 5), ([("Ana", False), ("Ben", True)], 5))


@check("serve: fast")
def _():
    result = quick("serve", [(number, number % 2 == 1) for number in range(2 * N)], 2 * N)
    equal((len(result), result[0], result[-1]), (2 * N, 1, 2 * N - 2))


@check("longest_run: the same results")
def _():
    same("longest_run", ([],), ([5],), ([3, 1, 2, 9, 8, 2, 2],), ([rng.randrange(80) for _ in range(60)],))


@check("longest_run: fast")
def _():
    days = list(range(N)) + list(range(2 * N, 2 * N + 50))
    rng.shuffle(days)
    equal(quick("longest_run", days), N)


report()
