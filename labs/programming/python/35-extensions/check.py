#!/usr/bin/env python3
"""Check similar.py of the lab 'Beyond Python'. It needs gcc."""
import faulthandler
import importlib.util
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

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

if len(sys.argv) != 2:
    sys.exit("usage: python3 check.py ~/python/similar.py")
program = pathlib.Path(sys.argv[1]).resolve()
if shutil.which("gcc") is None:
    sys.exit("gcc is missing. Install it with: sudo apt install gcc")

# After a crash in C, this prints the Python line in which it happened.
faulthandler.enable()

work = tempfile.TemporaryDirectory()
place = pathlib.Path(work.name) / "with_library"
alone = pathlib.Path(work.name) / "without_library"
for directory in (place, alone):
    directory.mkdir()
    shutil.copy(program, directory / "similar.py")
source = pathlib.Path(__file__).resolve().with_name("similar.c")
subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", place / "similar.so", source], check=True)

os.chdir("/")
similar = load_module(place / "similar.py")
rng = random.Random(35)


def slow_difference(a, b):
    return sum(abs(x - y) for x, y in zip(a, b, strict=True))


@check("difference: small pictures")
def _():
    equal(similar.difference(b"abc", b"abc"), 0, "the same picture")
    equal(similar.difference(b"\x00\xff", b"\xff\x00"), 510, "opposite picture")
    a, b = rng.randbytes(5000), rng.randbytes(5000)
    equal(similar.difference(a, b), slow_difference(a, b), "random picture")


@check("difference: a result with more than 32 bits")
def _():
    size = 20_000_000
    equal(similar.difference(bytes(size), b"\xff" * size), 255 * size)


@check("difference: different sizes raise a ValueError")
def _():
    raises(ValueError, similar.difference, b"abc", b"ab")
    raises(ValueError, similar.difference, b"", b"ab")


@check("closest: finds the right picture")
def _():
    pictures = [rng.randbytes(256) for _ in range(200)]
    needle = bytes(20) + pictures[137][20:]
    equal(similar.closest(needle, b"".join(pictures)), 137)
    equal(similar.closest(pictures[0], b"".join(pictures)), 0, "the first one")
    equal(similar.closest(pictures[199], b"".join(pictures)), 199, "the last one")


@check("closest: wrong sizes raise a ValueError")
def _():
    for needle, pictures in [(b"ab", b"abc"), (b"", b"abc"), (b"ab", b""), (b"", b"")]:
        raises(ValueError, similar.closest, needle, pictures)


@check("bytes, bytearray and memoryview are accepted")
def _():
    for kind in (bytes, bytearray, memoryview):
        equal(similar.difference(kind(b"abc"), b"abd"), 1, f"difference with {kind.__name__}")
        equal(similar.closest(kind(b"ab"), kind(b"xxabyy")), 1, f"closest with {kind.__name__}")


@check("everything else raises a TypeError")
def _():
    for wrong in ("abc", 3, None, [1, 2, 3]):
        raises(TypeError, similar.difference, wrong, b"abc")
        raises(TypeError, similar.difference, b"abc", wrong)
        raises(TypeError, similar.closest, b"abc", wrong)


@check("without similar.so, the import explains what to do")
def _():
    code = "import similar"
    run = subprocess.run([sys.executable, "-c", code], cwd=alone, capture_output=True, text=True)
    last = (run.stderr.strip().splitlines() or ["no error"])[-1]
    if not last.startswith("ImportError") or "gcc" not in last:
        raise AssertionError(f"expected an ImportError with the gcc command, got: {last}")


report()
