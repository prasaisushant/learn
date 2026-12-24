#!/usr/bin/env python3
"""Checks drift.py. You do not need to understand this file yet."""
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
import re
import tempfile

source = pathlib.Path(program).read_text()
for name, should, real, wanted in [
    ("the example", {"web": "1.29", "db": "18", "cache": "8.2"}, {"web": "1.27", "db": "18", "mail": "3.10"},
     ["+ create cache 8.2", "~ update web 1.27 -> 1.29", "- delete mail 3.10", "Plan: 1 to create, 1 to update, 1 to delete"]),
    ("no difference", {"a": "1"}, {"a": "1"}, ["Plan: 0 to create, 0 to update, 0 to delete"]),
    ("nothing runs yet, from A to Z", {"z": "1", "b": "2"}, {}, ["+ create b 2", "+ create z 1", "Plan: 2 to create, 0 to update, 0 to delete"]),
    ("nothing should run", {}, {"z": "1", "b": "2"}, ["- delete b 2", "- delete z 1", "Plan: 0 to create, 0 to update, 2 to delete"]),
    ("two updates", {"x": "2", "c": "5"}, {"x": "1", "c": "4"}, ["~ update c 4 -> 5", "~ update x 1 -> 2", "Plan: 0 to create, 2 to update, 0 to delete"]),
]:
    text = re.sub(r"^should = .*$", lambda _: f"should = {should}", source, count=1, flags=re.M)
    text = re.sub(r"^real = .*$", lambda _: f"real = {real}", text, count=1, flags=re.M)
    with tempfile.TemporaryDirectory() as directory:
        copy = pathlib.Path(directory, "drift.py")
        copy.write_text(text)
        out, err = run(copy, "")
    problem = None
    if err:
        problem = "your program ended with: " + err.strip().splitlines()[-1]
    elif out.splitlines() != wanted:
        problem = f"expected {wanted}\ngot      {out.splitlines()}"
    results.append((name, problem))

report(results)
