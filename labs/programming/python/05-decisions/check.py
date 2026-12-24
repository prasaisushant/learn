#!/usr/bin/env python3
"""Checks desk.py. You do not need to understand this file yet."""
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
for name, typed, wanted, unwanted in [
    ("two prices and change", "350\n420\n\n1000\n", ["Total: 7.70", "Change: 2.30", "1 x 200", "1 x 20", "1 x 10"], ["x 100", "x 50", "x 5\n"]),
    ("a wrong input is asked again", "350\nabc\n\n350\n", ["Not a number", "Total: 3.50", "Thank you"], ["Change"]),
    ("not enough money", "770\n\n500\n", ["Still missing: 2.70"], ["Change", " x "]),
    ("exact money", "100\n\n100\n", ["Total: 1.00", "Thank you"], ["Change", "Still"]),
    ("the same coin twice", "10\n\n450\n", ["Change: 4.40", "2 x 200", "2 x 20"], ["x 100"]),
    ("nothing was sold", "\n0\n", ["Total: 0.00", "Thank you"], []),
]:
    out, err = run(program, typed)
    out += "\n"
    missing = [w for w in wanted if w not in out]
    extra = [u for u in unwanted if u in out]
    problem = None
    if err:
        problem = "your program ended with: " + err.strip().splitlines()[-1]
    elif missing or extra:
        problem = f"missing: {missing}  should not appear: {extra}"
    results.append((name, problem))

report(results)
