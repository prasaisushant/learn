#!/usr/bin/env python3
"""Check the package portlist of the lab 'Modules and packages'."""
import ast
import pathlib
import subprocess
import sys

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
    sys.exit("Usage: python3 check.py DIRECTORY   (the one that contains portlist)")
directory = pathlib.Path(sys.argv[1]).resolve()
package = directory / "portlist"
TARGETS = ["10.0.0.5 80", "10.0.0.300 80", "10.0.0.7 http"]


def python(*arguments):
    return subprocess.run([sys.executable, *arguments], cwd=directory, capture_output=True, text=True, timeout=10)


def files():
    wanted = ["__init__.py", "errors.py", "parsing.py", "output.py", "__main__.py"]
    missing = [name for name in wanted if not (package / name).is_file()]
    return f"missing in {package}: {', '.join(missing)}" if missing else None


def same_output():
    monolith = pathlib.Path(__file__).with_name("monolith.py")
    wanted = python(str(monolith), *TARGETS).stdout
    got = python("-m", "portlist", *TARGETS)
    if got.stdout != wanted:
        return f"expected:\n{wanted}got:\n{got.stdout}{got.stderr}"
    return None


def exit_codes():
    bad = python("-m", "portlist", *TARGETS).returncode
    good = python("-m", "portlist", TARGETS[0]).returncode
    return None if (bad, good) == (1, 0) else f"expected 1 with bad targets and 0 without, got {bad} and {good}"


def silent():
    for name in ["portlist", "portlist.errors", "portlist.parsing", "portlist.output", "portlist.__main__"]:
        result = python("-c", f"import {name}; print('imported')", "10.0.0.5 80")
        if result.returncode or result.stdout != "imported\n" or result.stderr:
            return f"import {name} does more than define things. Is the start below 'if __name__'?\n{result.stdout}{result.stderr}"
    return None


def offered():
    code = "import portlist; print(portlist.parse_target('10.0.0.5 80'))"
    result = python("-c", code)
    return None if result.stdout == "('10.0.0.5', 80)\n" else f"portlist.parse_target does not work:\n{result.stdout}{result.stderr}"


def independent():
    for name in ["errors.py", "output.py"]:
        path = package / name
        if not path.is_file():
            return f"{name} is missing"
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = ["portlist"] if node.level else [node.module]
            if any(other.split(".")[0] == "portlist" for other in names):
                return f"{name} imports from the package in line {node.lineno}"
    return None


results = [
    ("all five files exist", files()),
    ("the same output as monolith.py", same_output()),
    ("exit code 1 for bad targets, otherwise 0", exit_codes()),
    ("no output when a module is imported", silent()),
    ("__init__.py offers parse_target", offered()),
    ("errors.py and output.py are independent", independent()),
]
for name, problem in results:
    print(("ok     " if problem is None else "WRONG  ") + name)
    if problem:
        print("       " + problem.rstrip().replace("\n", "\n       "))
good = sum(problem is None for _, problem in results)
print(f"{good} of {len(results)} correct")
sys.exit(good != len(results))
