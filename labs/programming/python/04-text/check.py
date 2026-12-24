#!/usr/bin/env python3
"""Checks parse.py. You do not need to understand this file yet."""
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
for line, branch, sales in [
    ("harbour;1240", "harbour", "1,240"),
    ("STATION ; 910", "station", "910"),
    ("Market;655 ", "market", "655"),
    ("airpört;1080", "airpört", "1,080"),
    ("  harbour  ;12400", "harbour", "12,400"),
]:
    out, err = run(program, line + "\n")
    wanted = f"{branch:<10}{sales:>8}"
    problem = None if out.rstrip().endswith(wanted) else f"expected {wanted!r}\ngot      {out.rstrip()!r} {err.strip()[-100:]}"
    results.append((repr(line), problem))

out, err = run(program, "market\n")
results.append(("a line without a number is an error", None if "ValueError" in err else "expected a ValueError"))

report(results)
