#!/usr/bin/env python3
"""Check runner.py of the lab 'Running other programs'."""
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


import os
import time


@check("the output of a command, with arguments that need no quotes")
def _():
    equal(program.run(["echo", "a b", ";", "$HOME"]), "a b ; $HOME\n")


@check("a text instead of a list is a TypeError")
def _():
    raises(TypeError, program.run, "echo hello")


@check("a bad exit code, with name, code and last line of the message")
def _():
    command = ["sh", "-c", "echo first >&2; echo the reason >&2; exit 7"]
    text = str(raises(program.CommandError, program.run, command))
    for part in ["sh", "7", "the reason"]:
        if part not in text:
            raise AssertionError(f"{part!r} is not in the message: {text}")
    if "first" in text:
        raise AssertionError(f"only the last line belongs into the message: {text}")


@check("a bad exit code without any message")
def _():
    raises(program.CommandError, program.run, ["false"])


@check("a program that does not exist")
def _():
    text = str(raises(program.CommandError, program.run, ["no-such-tool-here"]))
    if "no-such-tool-here" not in text:
        raise AssertionError(f"the name is not in the message: {text}")


@check("typed goes to the standard input")
def _():
    equal(program.run(["sort"], typed="b\na\n"), "a\nb\n")


@check("extra_env is added to the environment")
def _():
    out = program.run(["sh", "-c", 'echo "$CUP_TEST"; echo "$PATH"'], extra_env={"CUP_TEST": "blue"})
    equal(out.splitlines(), ["blue", os.environ["PATH"]])


@check("after the timeout, all children are gone")
def _():
    start = time.monotonic()
    marker = f"3{os.getpid()}"  # an unusual number of seconds, to find the process again
    command = ["sh", "-c", f"sleep {marker}; echo never"]
    try:
        program.run(command, timeout=0.5)
    except program.CommandError as error:
        if "timeout" not in str(error).lower():
            raise AssertionError(f"the word timeout is not in the message: {error}") from error
    else:
        raise AssertionError("expected a CommandError")
    if time.monotonic() - start > 5:
        raise AssertionError("it took more than 5 seconds")
    time.sleep(0.1)
    for path in pathlib.Path("/proc").glob("[0-9]*/cmdline"):
        try:
            words = path.read_bytes().split(b"\0")
        except OSError:
            continue
        if words[:2] == [b"sleep", marker.encode()]:
            os.kill(int(path.parent.name), 9)
            raise AssertionError("the child 'sleep' was still running")


@check("values of extra_env do not appear in messages")
def _():
    command = ["sh", "-c", 'echo "wrong password: $CUP_SECRET" >&2; exit 1']
    text = str(raises(program.CommandError, lambda: program.run(command, extra_env={"CUP_SECRET": "s3cr3t"})))
    if "s3cr3t" in text or "***" not in text:
        raise AssertionError(f"expected *** instead of the value: {text}")


report()
