#!/usr/bin/env python3
"""Check pick.py of the lab 'Command-line tools'."""
import pathlib
import subprocess
import sys
import tempfile

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
program = str(pathlib.Path(sys.argv[1]).resolve())
work = tempfile.TemporaryDirectory()
folder = pathlib.Path(work.name)
(folder / "a.txt").write_text("one two  three\nfour five six\n", encoding="utf-8")
(folder / "b.csv").write_text("tea;250;yes\ncake;450\nsoup;;no\n", encoding="utf-8")
(folder / "short.txt").write_text("one\nalpha beta gamma\ntwo x\n", encoding="utf-8")


def run(*arguments, typed=""):
    return subprocess.run(
        [sys.executable, program, *arguments],
        cwd=folder, input=typed, capture_output=True, text=True, timeout=10,
    )


def compare(result, out, code, err_parts=()):
    if "Traceback" in result.stderr:
        return "a traceback:\n" + result.stderr
    if (result.stdout, result.returncode) != (out, code):
        return f"expected exit code {code} and\n{out}got exit code {result.returncode} and\n{result.stdout}{result.stderr}"
    for part in err_parts:
        if part not in result.stderr:
            return f"{part!r} is not on the standard error: {result.stderr!r}"
    if not err_parts and result.stderr:
        return f"nothing expected on the standard error, got {result.stderr!r}"
    return None


def wrong_usage():
    for value in ["0", "a", "1,,2", "1,-2"]:
        problem = compare(run(f"--columns={value}", "a.txt"), "", 2, [value])
        if problem:
            return f"-c {value}: {problem}"
    return compare(run("a.txt"), "", 2, ["--columns"])


def endless():
    """Close the pipe early, as head -1 does."""
    producer = subprocess.Popen(["yes", "a b"], stdout=subprocess.PIPE)
    process = subprocess.Popen(
        [sys.executable, program, "-c", "2"],
        stdin=producer.stdout, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    producer.stdout.close()
    try:
        first = process.stdout.readline()
        process.stdout.close()
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        return "the program does not end after the reader is gone"
    finally:
        producer.kill()
        producer.wait()
    errors = process.stderr.read()
    if first != "b\n" or errors:
        return f"expected the line 'b' and no message, got {first!r} and\n{errors}"
    return None


results = [
    ("columns of a file, in the given order", compare(run("-c", "3,1", "a.txt"), "three one\nsix four\n", 0)),
    ("the long option", compare(run("--columns", "2", "a.txt"), "two\nfive\n", 0)),
    ("a wrong list of columns is wrong usage", wrong_usage()),
    ("another delimiter, with an empty column", compare(run("-c", "1,2", "-d", ";", "b.csv"), "tea;250\ncake;450\nsoup;\n", 0)),
    ("standard input, without files", compare(run("-c", "2", typed="a b\n"), "b\n", 0)),
    ("standard input as -, between files", compare(run("-c", "1", "a.txt", "-", "a.txt", typed="x y\n"), "one\nfour\nx\none\nfour\n", 0)),
    ("short lines are skipped and counted", compare(run("-c", "3", "short.txt"), "gamma\n", 1, ["2 lines skipped"])),
    ("a missing file does not stop the others", compare(run("-c", "1", "no.txt", "a.txt"), "one\nfour\n", 1, ["no.txt"])),
    ("endless input, and a reader that leaves", endless()),
]
for name, problem in results:
    print(("ok     " if problem is None else "WRONG  ") + name)
    if problem:
        print("       " + problem.rstrip().replace("\n", "\n       "))
good = sum(problem is None for _, problem in results)
print(f"{good} of {len(results)} correct")
sys.exit(good != len(results))
