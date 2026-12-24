#!/usr/bin/env python3
"""Check applog.py of the lab 'Logging'."""
import importlib.util
import pathlib
import sys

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


if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
program = load_module(sys.argv[1])


import io
import json
import logging


def lines_of(action, **options):
    """Set up logging, run the action, and return the lines as dictionaries."""
    stream = io.StringIO()
    program.set_up(stream, **options)
    action(logging.getLogger("shop.orders"))
    lines = stream.getvalue().splitlines()
    try:
        return [json.loads(line) for line in lines]
    except ValueError as error:
        raise AssertionError(f"not one JSON object per line: {lines}") from error


@check("one JSON object with time, level, logger, message")
def _():
    (entry,) = lines_of(lambda log: log.info("order %s accepted", 17))
    equal([entry.get(k) for k in ("level", "logger", "message")], ["INFO", "shop.orders", "order 17 accepted"])
    if not str(entry.get("time")).endswith("+00:00"):
        raise AssertionError(f"the time is not UTC with +00:00: {entry.get('time')}")
    equal(set(entry), {"time", "level", "logger", "message"}, "keys")


@check("the level is respected")
def _():
    equal(len(lines_of(lambda log: log.debug("x"))), 0, "DEBUG lines with the level INFO")
    equal(len(lines_of(lambda log: log.debug("x"), level=logging.DEBUG)), 1, "DEBUG lines with the level DEBUG")


@check("set_up twice, and still each line once")
def _():
    stream = io.StringIO()
    program.set_up(stream)
    program.set_up(stream)
    logging.getLogger("shop").info("x")
    equal(len(stream.getvalue().splitlines()), 1, "number of lines")


@check("fields from extra")
def _():
    path = pathlib.Path("a.txt")
    (entry,) = lines_of(lambda log: log.info("x", extra={"order_id": 17, "path": path}))
    equal((entry.get("order_id"), entry.get("path")), (17, "a.txt"), "order_id and path")


@check("the traceback is one field in one line")
def _():
    def fail(log):
        try:
            int("ten")
        except ValueError:
            log.exception("failed")

    (entry,) = lines_of(fail)
    if "ValueError" not in entry.get("traceback", ""):
        raise AssertionError(f"no traceback in {entry}")


@check("request adds the number, and only in the block")
def _():
    def work(log):
        log.info("before")
        with program.request("a1f3"):
            log.info("inside")
            logging.getLogger("other").info("inside")
        log.info("after")

    got = [entry.get("request_id", "missing") for entry in lines_of(work)]
    equal(got, ["missing", "a1f3", "a1f3", "missing"], "request_id")


@check("nested blocks, also after an error")
def _():
    def work(log):
        with program.request("outer"):
            try:
                with program.request("inner"):
                    log.info("x")
                    raise RuntimeError
            except RuntimeError:
                log.info("x")

    equal([entry.get("request_id") for entry in lines_of(work)], ["inner", "outer"], "request_id")


@check("secrets are replaced")
def _():
    extra = {"password": "blue", "token": "t-1", "secret": "s", "user_id": 5}
    (entry,) = lines_of(lambda log: log.info("x", extra=extra))
    equal([entry.get(k) for k in extra], ["***", "***", "***", 5], "password, token, secret, user_id")


report()
