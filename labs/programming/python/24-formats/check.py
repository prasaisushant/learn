#!/usr/bin/env python3
"""Check convert.py of the lab 'JSON, YAML, TOML and CSV'."""
import importlib.util
import pathlib
import sys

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


if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
program = load_module(sys.argv[1])


import json
import tempfile

work = tempfile.TemporaryDirectory()
folder = pathlib.Path(work.name)
target = folder / "out.jsonl"


def convert(text):
    """Convert this text, as Excel would save it. Return the number and the output lines."""
    source = folder / "in.csv"
    source.write_bytes(("\ufeff" + text.replace("\n", "\r\n")).encode())
    target.unlink(missing_ok=True)
    number = program.convert(source, target)
    return number, [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines()]


@check("the file deliveries.csv")
def _():
    number = program.convert(pathlib.Path(__file__).with_name("deliveries.csv"), target)
    lines = [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines()]
    equal(number, 3, "number of lines")
    equal(lines, [
        {"day": "2026-11-03", "item": "tea", "count": 12, "cents": 123450},
        {"day": "2026-11-04", "item": "cake; large", "count": 3, "cents": 1350},
        {"day": "2026-11-30", "item": "Café crème", "count": 7, "cents": 2450},
    ], "output")


@check("columns in another order, and additional ones")
def _():
    _, lines = convert("Betrag;X;Menge;Datum;Artikel\n4,35;?;1;01.12.2026;tea\n")
    equal(lines, [{"day": "2026-12-01", "item": "tea", "count": 1, "cents": 435}])


@check("money is exact")
def _():
    amounts = {"0,29": 29, "1,15": 115, "8,20": 820, "1.000.000,01": 100000001, "19,99": 1999}
    for text, cents in amounts.items():
        _, lines = convert(f"Datum;Artikel;Menge;Betrag\n01.12.2026;tea;1;{text}\n")
        equal((lines[0]["cents"], type(lines[0]["cents"]).__name__), (cents, "int"), f"cents of {text}")


@check("a missing column is named")
def _():
    error = raises(ValueError, convert, "Datum;Artikel;Menge\n01.12.2026;tea;1\n")
    if "Betrag" not in str(error):
        raise AssertionError(f"'Betrag' is not in the message: {error}")


BAD = "Datum;Artikel;Menge;Betrag\n01.12.2026;tea;1;1,00\n31.02.2026;tea;1;1,00\n01.12.2026;tea;1;1,00\n01.12.2026;tea;many;1,00\n01.12.2026;tea;1;free\n01.12.2026;tea;1;12.50\n01.12.2026;tea\n"


@check("all bad lines are named together")
def _():
    text = str(raises(ValueError, convert, BAD))
    for number in ["3", "5", "6", "7", "8"]:
        if f"line {number}" not in text:
            raise AssertionError(f"'line {number}' is not in the message:\n{text}")
    if "line 2" in text or "line 4" in text:
        raise AssertionError(f"lines 2 and 4 are right, but in the message:\n{text}")


@check("after an error, no file is left behind")
def _():
    raises(ValueError, convert, BAD)
    left = sorted(path.name for path in folder.iterdir() if path.name != "in.csv")
    equal(left, [], "files in the directory")


@check("a file without any delivery")
def _():
    equal(convert("Datum;Artikel;Menge;Betrag\n"), (0, []))


report()
