#!/usr/bin/env python3
"""Check the tests of the lab 'Testing': they must find eight wrong programs."""
import importlib.util
import pathlib
import subprocess
import sys
import tempfile

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: .venv/bin/python check.py test_parking.py")
if importlib.util.find_spec("pytest") is None:
    sys.exit(f"{sys.executable} has no pytest. Use the Python of the environment in which you installed it.")

tests = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
right = pathlib.Path(__file__).with_name("parking.py").read_text(encoding="utf-8")

# What the wrong program does, the right text, the wrong text
WRONG_PROGRAMS = [
    ("30 minutes are not free any more", "minutes <= 30", "minutes < 30"),
    ("31 minutes are free", "minutes <= 30", "minutes <= 31"),
    ("a full hour costs one hour more", "(minutes + 59) // 60", "minutes // 60 + 1"),
    ("a begun hour is not counted", "(minutes + 59) // 60", "max(minutes // 60, 1)"),
    ("there is no maximum for a day", "min(hours * 200, 1500)", "hours * 200"),
    ("electric cars pay the full price", "amount //= 2", "pass"),
    ("the maximum is halved before it is compared", "min(hours * 200, 1500)", "min(hours * 200, 750 if electric else 1500)"),
    ("negative minutes are accepted", "if minutes < 0:", "if False:"),
]


def run_tests(program):
    """Run the tests of the reader with this program. Return the exit code and the output."""
    with tempfile.TemporaryDirectory() as name:
        directory = pathlib.Path(name)
        (directory / "parking.py").write_text(program, encoding="utf-8")
        (directory / "test_parking.py").write_text(tests, encoding="utf-8")
        command = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "test_parking.py"]
        result = subprocess.run(command, cwd=directory, capture_output=True, text=True, timeout=30)
    return result.returncode, result.stdout + result.stderr


code, output = run_tests(right)
if code != 0:
    print(output)
    sys.exit("Your tests must all be green with the right program. Repair them first.")
print("ok     green with the right program")
good = 1
for title, old, new in WRONG_PROGRAMS:
    code, _ = run_tests(right.replace(old, new))
    good += code == 1
    print(f"ok     found: {title}" if code == 1 else f"WRONG  all green, although {title}")
print(f"{good} of {len(WRONG_PROGRAMS) + 1} correct")
sys.exit(good != len(WRONG_PROGRAMS) + 1)
