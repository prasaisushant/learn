#!/usr/bin/env python3
"""Check machine.py of the lab 'Bytecode and the interpreter'. It needs only the standard library."""
import importlib.util
import pathlib
import sys
import threading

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
    sys.exit("usage: check.py MACHINE.PY")
program = load_module(sys.argv[1])


def go(steps, names=None, limit=3):
    """Run the machine, but do not wait forever."""
    answer = []

    def start():
        try:
            answer.append((program.run(steps, {} if names is None else names), None))
        except Exception as error:
            answer.append((None, error))

    helper = threading.Thread(target=start, daemon=True)
    helper.start()
    helper.join(timeout=limit)
    if not answer:
        raise AssertionError(f"the machine is still running after {limit} seconds")
    value, error = answer[0]
    if error:
        raise error
    return value


@check("run: CONST, OP and RETURN, with the order of left and right")
def _():
    for sign, wanted in {"+": 9, "-": 5, "*": 14, "/": 3.5, "<": False, ">": True, "==": False}.items():
        equal(go([("CONST", 7), ("CONST", 2), ("OP", sign), ("RETURN",)]), wanted, f"7 {sign} 2")


@check("run: LOAD and STORE, and the end without RETURN")
def _():
    names = {"price": 390}
    equal(go([("LOAD", "price"), ("CONST", 2), ("OP", "*"), ("STORE", "total")], names), None)
    equal(names, {"price": 390, "total": 780}, "names afterwards")


@check("run: RETURN ends the program, and only then")
def _():
    names = {}
    equal(go([("CONST", 0), ("RETURN",), ("CONST", 1), ("STORE", "x")], names), 0)
    equal(names, {}, "names afterwards")


@check("run: jumps, with a loop that adds up 1 to 100")
def _():
    loop = [
        ("CONST", 0), ("STORE", "sum"),
        ("CONST", 0), ("LOAD", "n"), ("OP", "<"), ("JUMP_IF_FALSE", 15),
        ("LOAD", "sum"), ("LOAD", "n"), ("OP", "+"), ("STORE", "sum"),
        ("LOAD", "n"), ("CONST", 1), ("OP", "-"), ("STORE", "n"),
        ("JUMP", 2),
        ("LOAD", "sum"), ("RETURN",),
    ]
    equal(go(loop, {"n": 100}), 5050)
    equal(go(loop, {"n": 0}), 0, "with n = 0")


@check("run: unknown names and unknown steps")
def _():
    raises(NameError, go, [("LOAD", "nobody")])
    raises(ValueError, go, [("EXPLODE", 1)])
    raises(ValueError, go, [("CONST", 1), ("CONST", 1), ("OP", "@")])


@check("compile_expression: the steps in the right order")
def _():
    equal(list(program.compile_expression("(price - 40) * 2")), [
        ("LOAD", "price"), ("CONST", 40), ("OP", "-"), ("CONST", 2), ("OP", "*"), ("RETURN",),
    ])


@check("compile_expression and run together calculate like Python")
def _():
    names = {"a": 7, "b": 2.5, "long_name": -3}
    for text in ["a", "1 + 2 * 3", "(1 + 2) * 3", "a - b - 1", "a / (b - 1) / 2", "a * b < 100",
                 "a - 7 == 0", "long_name * long_name > a", "((((a))))"]:
        equal(go(program.compile_expression(text), dict(names)), eval(text, dict(names)), text)


@check("compile_expression: refuses everything else")
def _():
    for text in ["open('x')", "a.b", "a[0]", "'text'", "lambda: 1", "2 ** 9", "1 +", "x = 1", "a < b < 3", "[1]"]:
        raises(ValueError, program.compile_expression, text)


report()
