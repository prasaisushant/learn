#!/usr/bin/env python3
"""Checks queue_desk.py. You do not need to understand this file yet."""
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
for name, typed, wanted in [
    ("add and list", "add Anna\nadd Ben\nlist\n\n", ["Anna is number 1", "Ben is number 2", "Anna, Ben"]),
    ("vip goes first", "add Anna\nvip Mira\nlist\nnext\n\n", ["Anna is number 1", "Mira goes first", "Mira, Anna", "Mira, please!"]),
    ("next on an empty list", "next\n\n", ["Nobody is waiting"]),
    ("leave", "add Ben\nleave Ben\nleave Ben\n\n", ["Ben is number 1", "Bye Ben", "Ben is not here"]),
    ("an empty list", "list\n\n", ["(empty)"]),
    ("an unknown command", "dance\n\n", ["Unknown command"]),
]:
    out, err = run(program, typed)
    got = [part.strip() for part in out.replace("> ", "\n").splitlines() if part.strip() not in ("", ">")]
    problem = None
    if err:
        problem = "your program ended with: " + err.strip().splitlines()[-1]
    elif got != wanted:
        problem = f"expected {wanted}\ngot      {got}"
    results.append((name, problem))

report(results)
