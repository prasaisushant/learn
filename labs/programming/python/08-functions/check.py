#!/usr/bin/env python3
"""Checks tools.py. It imports your file and calls each function."""
import pathlib
import subprocess
import sys


def run(path, typed):
    """Run a program with typed input. Return its lines, without the questions."""
    result = subprocess.run([sys.executable, path], input=typed, capture_output=True, text=True, timeout=10)
    return result.stdout, result.stderr


def report(results):
    for name, problem in results:
        print(("ok     " if problem is None else "WRONG  ") + name)
        if problem:
            print("       " + problem.replace("\n", "\n       "))
    good = sum(problem is None for _, problem in results)
    print(f"{good} of {len(results)} correct")
    sys.exit(good != len(results))


if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
program = sys.argv[1]
results = []
import importlib.util

spec = importlib.util.spec_from_file_location("tools", program)
tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tools)

MIB = 1024 * 1024
old = {"port": 80, "debug": False}
for name, calls in {
    "human": [((0,), "0 B"), ((512,), "512 B"), ((2048,), "2.0 KiB"), ((1536,), "1.5 KiB"), ((5 * MIB,), "5.0 MiB"), ((3 * 1024 * MIB,), "3.0 GiB")],
    "duration": [((0,), "0s"), ((59,), "59s"), ((200,), "3m 20s"), ((3600,), "1h 0m 0s"), ((7265,), "2h 1m 5s")],
    "parse_env": [(("PORT=8080\n\n# comment\nURL=a=b\n",), {"PORT": "8080", "URL": "a=b"}), (("",), {})],
    "chunks": [(([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]]), (([], 3), []), (([1, 2], 2), [[1, 2]])],
    "merge": [((old, {"port": 81}), {"port": 81, "debug": False}), ((old,), {"port": 80, "debug": False})],
}.items():
    problem = None
    function = getattr(tools, name, None)
    if function is None:
        results.append((name, "the function does not exist"))
        continue
    for arguments, wanted in calls:
        try:
            got = function(*arguments)
        except Exception as error:
            got = f"{type(error).__name__}: {error}"
        if got != wanted:
            problem = f"{name}{arguments!r}\nexpected {wanted!r}\ngot      {got!r}"
            break
    if name == "merge" and problem is None and (old != {"port": 80, "debug": False} or tools.merge(old) is old):
        problem = "it must give a new dictionary and leave the old one alone"
    results.append((name, problem))

report(results)
