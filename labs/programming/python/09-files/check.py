#!/usr/bin/env python3
"""Check rotate.py of the lab 'Files and paths'."""
import gzip
import pathlib
import subprocess
import sys
import tempfile


def make(directory, count):
    """Create report files and a file that must stay."""
    for day in range(1, count + 1):
        (directory / f"report-2026-12-{day:02}.txt").write_text(f"day {day}\n", encoding="utf-8")
    (directory / "notes.md").write_text("stay\n", encoding="utf-8")


def rotate(directory, keep):
    result = subprocess.run(
        [sys.executable, program, str(directory), str(keep)],
        capture_output=True, text=True, timeout=10,
    )
    return result.stdout.strip() or result.stderr.strip()


def look(directory):
    """Return the names of the files, sorted."""
    return sorted(path.name for path in directory.iterdir())


def expected_names(count, keep):
    names = ["notes.md"]
    for day in range(1, count + 1):
        end = "" if day > count - keep else ".gz"
        names.append(f"report-2026-12-{day:02}.txt{end}")
    return sorted(names)


def case(count, calls):
    """Create files, call the program for each (keep, output), compare output and files."""
    with tempfile.TemporaryDirectory() as name:
        directory = pathlib.Path(name)
        make(directory, count)
        for keep, wanted in calls:
            got = rotate(directory, keep)
            if got != wanted:
                return f"KEEP {keep}: expected the output {wanted!r}, got {got!r}"
        wanted_names = expected_names(count, min(calls[-1][0], count))
        if look(directory) != wanted_names:
            return f"expected the files {wanted_names}\ngot {look(directory)}"
        for path in directory.glob("*.gz"):
            day = int(path.name[15:17])
            try:
                text = gzip.decompress(path.read_bytes()).decode()
            except (OSError, EOFError) as error:
                return f"{path.name} is not a complete gzip file: {error}"
            if text != f"day {day}\n":
                return f"{path.name} has the wrong content: {text!r}"
    return None


if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
program = str(pathlib.Path(sys.argv[1]).resolve())
results = [
    ("ten files, keep three", case(10, [(3, "kept 3, packed 7")])),
    ("a second run changes nothing", case(10, [(3, "kept 3, packed 7"), (3, "kept 3, packed 0")])),
    ("KEEP is larger than the number of files", case(4, [(9, "kept 4, packed 0")])),
    ("KEEP 0 packs all", case(4, [(0, "kept 0, packed 4")])),
    ("a directory without reports", case(0, [(3, "kept 0, packed 0")])),
]
for name, problem in results:
    print(("ok     " if problem is None else "WRONG  ") + name)
    if problem:
        print("       " + problem.replace("\n", "\n       "))
good = sum(problem is None for _, problem in results)
print(f"{good} of {len(results)} correct")
sys.exit(good != len(results))
