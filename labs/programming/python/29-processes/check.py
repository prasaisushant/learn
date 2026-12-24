#!/usr/bin/env python3
"""Check logcount.py of the lab 'Processes'. It needs only the standard library."""
import importlib.util
import multiprocessing
import pathlib
import sys
import tempfile
import threading
from collections import Counter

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

def words(path):
    """Count in the simplest possible way. This is the truth to compare with."""
    counts = Counter()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.split():
            counts[line.split()[0]] += 1
    return counts


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: check.py LOGCOUNT.PY")
    program = load_module(sys.argv[1])
    directory = tempfile.TemporaryDirectory()
    folder = pathlib.Path(directory.name)

    @check("split: covers the file without gaps, and each piece begins a line")
    def _():
        path = folder / "log.txt"
        path.write_text("".join(f"{'sale' if n % 3 else 'café'} {'x' * (n % 50)}\n" for n in range(1000)), encoding="utf-8")
        data = path.read_bytes()
        for parts in (1, 2, 3, 7, 16):
            pieces = [tuple(piece) for piece in program.split(path, parts)]
            equal((pieces[0][0], pieces[-1][1]), (0, len(data)), f"beginning and end with {parts} parts")
            for (_start, end), (start, _end) in zip(pieces, pieces[1:]):
                equal(start, end, f"beginning of the next piece with {parts} parts")
            for start, _end in pieces:
                if start and data[start - 1:start] != b"\n":
                    raise AssertionError(f"with {parts} parts, a piece begins in the middle of a line, at byte {start}")
            equal(len(pieces), parts, "number of pieces")

    @check("split: few long lines, an empty file, no newline at the end")
    def _():
        path = folder / "short.txt"
        path.write_text("a " + "x" * 500 + "\nb " + "y" * 5 + "\nc end", encoding="utf-8")
        pieces = program.split(path, 8)
        if len(pieces) > 3 or any(start >= end for start, end in pieces):
            raise AssertionError(f"3 lines cannot give these pieces: {pieces}")
        equal(sum((program.count_piece(path, *piece) for piece in pieces), Counter()), Counter("abc"), "sum of the pieces")
        path.write_text("")
        equal(list(program.split(path, 4)), [], "an empty file")

    @check("split: a cut exactly at the beginning of a line stays there")
    def _():
        path = folder / "even.txt"
        path.write_text("a 1\nb 2\nc 3\nd 4\n")
        equal([tuple(piece) for piece in program.split(path, 4)], [(0, 4), (4, 8), (8, 12), (12, 16)])

    @check("count_piece: only the lines of its own piece, as text")
    def _():
        path = folder / "even.txt"
        path.write_text("a 1\nb 2\n\nc\n")
        equal(program.count_piece(path, 4, 9), Counter({"b": 1}))
        equal(program.count_piece(path, 0, 11), Counter("abc"))

    @check("count: the same result as the simple way, with 1, 2 and 4 workers")
    def _():
        path = folder / "log.txt"
        path.write_text("".join(f"{word} {n}\n" for n, word in enumerate(["sale", "café", "refund", "sale"] * 5000)), encoding="utf-8")
        for workers in (1, 2, 4):
            equal(program.count(path, workers), words(path), f"with {workers} workers")
        path.write_text("")
        equal(program.count(path, 2), Counter(), "of an empty file")

    @check("count: really works with other processes")
    def _():
        path = folder / "large.txt"
        path.write_text("sale 390 coffee\n" * 600_000)
        seen, stop = set(), threading.Event()

        def watch():
            while not stop.wait(0.005):
                seen.update(child.pid for child in multiprocessing.active_children())

        watcher = threading.Thread(target=watch)
        watcher.start()
        try:
            equal(program.count(path, 3), Counter({"sale": 600_000}))
        finally:
            stop.set()
            watcher.join()
        if len(seen) < 2:
            raise AssertionError(f"with 3 workers, {len(seen)} other processes were seen")

    @check("count: an error in a worker reaches you")
    def _():
        path = folder / "broken.txt"
        path.write_bytes(b"sale 1\n\xff\xfe 2\nsale 3\n")
        raises(UnicodeDecodeError, program.count, path, 2)

    directory.cleanup()
    report()


# Each worker process reads this file once, so nothing may run without this line.
if __name__ == "__main__":
    main()
