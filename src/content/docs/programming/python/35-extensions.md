---
title: Beyond Python
description: Move one slow function to C or Rust. ctypes, the C API, PyO3 and maturin, the price of crossing the border, wheels, and how to decide whether it is worth it.
sidebar:
  label: Beyond Python
  order: 35
---

*Tested with Python 3.14.6, gcc 13, Rust 1.97, PyO3 0.29 and maturin 1.17 on Linux (x86-64). You do not need to know C or Rust. Time: about 90 minutes with the lab.*

```story
Mira's bakery makes everything itself: bread, cake, sandwiches. Only the croissants come from Marcel, two streets away. Not because Mira cannot bake. But Marcel has one machine that folds dough a hundred times faster than any hand.
Nobody would think of giving the whole bakery to Marcel because of that.
"One function in the report takes 90 percent of the time," you say. "Then we write everything in Rust," says Sam. Mira pushes a croissant over to Sam.
```

```guess
? NumPy, pandas, pydantic, Ruff, uv, cryptography. How much of the fast part of them is written in Python?
- All of it
- About half
+ Practically nothing
! The fast parts are C, C++ or Rust. Python is the friendly counter in front. Exactly this mixture made Python large: comfortable for people outside, fast inside.
```

## The basics first

### A function in C

This is a function in the language C. You do not have to be able to write it, only to recognise it:

```c title="similar.c"
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

/* How different are two pictures? 0 means the same. */
uint64_t difference(const uint8_t *a, const uint8_t *b, size_t size)
{
    uint64_t total = 0;
    for (size_t i = 0; i < size; i++)
        total += abs(a[i] - b[i]);
    return total;
}
```

- `uint8_t` is a whole number with 8 bits, so a **byte**, 0 to 255. `uint64_t` is one with 64 bits. In C, each value has a fixed size.
- `const uint8_t *a` is an **address** in memory where such bytes begin. C does not know how many there are. That is why `size` is handed over.
- The loop goes through all places, and adds up how far apart the bytes are.

C cannot be run directly. A **compiler** makes machine code of it:

```bash hidden
cat > similar.c <<'EOF'
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
uint64_t difference(const uint8_t *a, const uint8_t *b, size_t size)
{
    uint64_t total = 0;
    for (size_t i = 0; i < size; i++)
        total += abs(a[i] - b[i]);
    return total;
}
EOF
```

```bash
gcc -O2 -shared -fPIC -o similar.so similar.c
file similar.so | cut -d, -f1-2
```

```text
similar.so: ELF 64-bit LSB shared object, x86-64
```

`-O2` makes it fast. `-shared -fPIC` makes a **shared library**: not a program, but a box full of functions that others can load. On Linux, it ends with `.so`.

### Call it from Python

The module `ctypes` can open such a box:

```python title="use_c.py"
import ctypes
import time

box = ctypes.CDLL("./similar.so")
box.difference.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
box.difference.restype = ctypes.c_uint64


def in_python(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


a = bytes(range(256)) * 8000
b = a[1:] + a[:1]

start = time.perf_counter()
print("Python:", in_python(a, b), f"{(time.perf_counter() - start) * 1000:.1f} ms")
start = time.perf_counter()
print("C:     ", box.difference(a, b, len(a)), f"{(time.perf_counter() - start) * 1000:.1f} ms")
```

```text title="Example run"
Python: 4080000 87.3 ms
C:      4080000 4.0 ms
```

1. `CDLL` loads the library into your process.
2. **`argtypes` and `restype` are not optional.** They say which types the function expects and returns. The library itself does not contain this information. If you leave it out, Python guesses, and guesses wrong.
3. After that, it is a normal call.

The same result, many times faster. And the rest of your program has not changed.

```scene
title Crossing the border
p file 0,0.7 "Python" "objects"
g shield 50,0.7 "the border" "convert"
c gear 100,0.7 "C or Rust" "bare numbers"
step Python has objects, with a counter and a type. C knows only bytes. | | hi p
step At each call, the arguments are converted, or only their address is handed over. | p>g>c "address, size" blue | hi g
step On the other side, the loop runs over millions of bytes, without a single object. | | hi c
step One number comes back, and becomes an object again. | c>g>p "4080000" green | hi g
step One large call is worth it. A million tiny calls are not: then the border guards do all the work. | p>g red | hi g
```

:::tip[First visit?]
You now know the idea, and that is enough for many. Read "Do I need this?" at once, since the answer is mostly no. The part about Rust is the way that you would take today.
:::

## Why this matters

You will probably write few extensions yourself. But you use dozens of them every day, and they cause the strangest problems in operation:

A team changed its container image from Debian to Alpine, to save 80 megabytes. After that, the build took 25 minutes instead of 1, and needed a C compiler. Some weeks later, a service crashed with `Segmentation fault`, without a traceback. Both had the same reason: the ready-made packages for one C library do not fit the other one. After this page, you will know in a minute what is going on.

## Objectives

After this page you can:

- decide whether an extension is worth it, and what to try before
- call a function in C with `ctypes`
- build a Python module in Rust with PyO3 and maturin
- explain what the crossing of the border costs, and where the dangers are
- read the name of a wheel, and understand problems with Alpine and "building wheel failed"

## Prerequisites

- [Performance](/programming/python/34-performance/), [Objects and memory](/programming/python/32-memory/), [Environments](/programming/python/17-environments/)
- A compiler: `sudo apt install gcc`. For the Rust part: [rustup](https://rustup.rs/)
- The [Rust course](/programming/rust/) if you want to understand every character

## Mental model

```mermaid
flowchart TB
  A["your program in Python<br/>95 percent of the code"] --> B["one function with a clear border:<br/>bytes in, number out"]
  B --> C["C or Rust<br/>5 percent of the code,<br/>95 percent of the time"]
```

An extension should have a **narrow** border: few functions, simple types, a lot of work per call. If you want to hand over a complicated tree of your own objects, the border is in the wrong place.

## In depth

### Do I need this?

Go through this list from the top to the bottom, and stop at the first yes:

1. Have I measured, and is **one** calculating function responsible for most of the time?
2. Is there a better algorithm or data structure?
3. **Is there already a library?** For numbers NumPy, for tables Polars, for pictures Pillow or OpenCV, for JSON `orjson`, for text searches `re2`. In nine out of ten cases, this is the end.
4. Does **Numba** help? It translates a Python function with number loops into machine code, if you write `@njit` above it.
5. Only now: write it yourself. In Rust, if you are free to choose. In C, if there is already a C library that you want to use.

An extension costs something for as long as it lives: a second language in the team, a compiler in the pipeline, a build for each platform. For a tool that runs for 40 seconds once a day, it is not worth it.

### The most important ways

| Way | What it is | Good for |
| --- | --- | --- |
| `ctypes` | In the standard library, no compiler needed for the glue | Quickly call a function of an existing library |
| `cffi` | Similar, reads the declarations of C itself | Larger C libraries |
| Cython | Python with types, becomes C | Speeding up existing Python step by step |
| C API | The interface that Python itself is made with | Understanding what everybody else is built on |
| **PyO3 + maturin** | Rust as a Python module | New extensions |
| Numba | Translates while running | Number loops over NumPy arrays |

### A module in Rust

Rust has two great advantages here: the compiler prevents errors in memory, and the tools do everything around it. A project needs three files. First, the description for Rust, `Cargo.toml`:

```toml title="Cargo.toml"
[package]
name = "cupfast"
version = "0.1.0"
edition = "2024"

[lib]
name = "cupfast"
crate-type = ["cdylib"]

[dependencies]
pyo3 = "0.29"
```

`cdylib` means: build a shared library, as with `-shared` above. PyO3 is the library that connects Rust and Python. Then the description for Python, `pyproject.toml`:

```toml title="pyproject.toml"
[build-system]
requires = ["maturin>=1.17,<2"]
build-backend = "maturin"

[project]
name = "cupfast"
version = "0.1.0"
requires-python = ">=3.12"
```

And the function, in `src/lib.rs`:

```rust title="src/lib.rs"
use pyo3::prelude::*;

/// Fast helpers for the pictures of the Blue Cup.
#[pymodule]
mod cupfast {
    use pyo3::exceptions::PyValueError;
    use pyo3::prelude::*;

    /// Return how different two pictures are: 0 means the same.
    #[pyfunction]
    fn difference(py: Python<'_>, a: &[u8], b: &[u8]) -> PyResult<u64> {
        if a.len() != b.len() {
            return Err(PyValueError::new_err("the pictures have different sizes"));
        }
        Ok(py.detach(|| a.iter().zip(b).map(|(x, y)| u64::from(x.abs_diff(*y))).sum()))
    }
}
```

1. **`#[pymodule]` and `#[pyfunction]`** make a Python module and a Python function out of them. The comments with `///` become the docstring.
2. **`a: &[u8]`** is a view of bytes that knows its own length. PyO3 checks the type at the border: if somebody hands over a text, there is a `TypeError`, not a crash.
3. **`PyResult<u64>`** says: either a number, or a Python exception. `Err(...)` becomes a normal `ValueError`.
4. **`py.detach(...)`** gives the GIL away while the calculation is running. So [threads](/programming/python/28-threads/) really calculate at the same time here. This is allowed because no Python object is touched in it.
5. The last line reads: go through both side by side, take the distance of each pair, make a large number out of it, add up.

Build it, and install it into the active environment:

```bash norun
pip install maturin
maturin develop --release
```

`--release` is important: without it, Rust builds a slow version for debugging. And now it is a module like any other:

```python title="use_rust.py"
import time
from concurrent.futures import ThreadPoolExecutor

import cupfast

a = bytes(range(256)) * 80_000
b = a[1:] + a[:1]

start = time.perf_counter()
for _ in range(8):
    result = cupfast.difference(a, b)
alone = time.perf_counter() - start
print(result, f"{alone / 8 * 1000:.1f} ms for 20 MB")

start = time.perf_counter()
with ThreadPoolExecutor(4) as pool:
    list(pool.map(lambda _: cupfast.difference(a, b), range(8)))
print(f"4 threads: {alone / (time.perf_counter() - start):.1f} times faster")

for wrong in [(b"abc", b"ab"), ("text", b"ab")]:
    try:
        cupfast.difference(*wrong)
    except (ValueError, TypeError) as error:
        print(type(error).__name__, "-", str(error).splitlines()[0])
```

```text title="Example run"
40800000 13.5 ms for 20 MB
4 threads: 2.0 times faster
ValueError - the pictures have different sizes
TypeError - 'str' object is not an instance of 'bytes'
```

### What does the border cost?

```python title="border.py"
import ctypes
import timeit

box = ctypes.CDLL("./similar.so")
box.difference.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
box.difference.restype = ctypes.c_uint64


def in_python(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


print("  bytes    Python         C")
for size in (1, 10, 100, 10_000):
    a, b = bytes(size), b"\x01" * size
    slow = min(timeit.repeat(lambda: in_python(a, b), number=200, repeat=5)) / 200
    fast = min(timeit.repeat(lambda: box.difference(a, b, size), number=200, repeat=5)) / 200
    print(f"{size:>7}{slow * 1e6:>8.1f} us{fast * 1e6:>8.2f} us")
```

```text title="Example run"
  bytes    Python         C
      1     0.6 us    0.80 us
     10     1.1 us    0.82 us
    100     4.0 us    0.53 us
  10000   379.2 us    7.22 us
```

The way across the border and back takes about half a microsecond, no matter how much there is to do. With one byte, C is even slower than Python here. With 10,000 bytes, it is about fifty times faster. So **hand over the whole loop, not the inside of the loop**. If you call the function a million times with one pair each, you pay the border a million times.

Also expensive: a list of a million Python numbers must be taken apart one by one. `bytes`, `array` and NumPy arrays, however, lie in memory in one piece. Only the address travels. This is called the *buffer protocol*, and in Python, you can use it yourself with `memoryview`.

### What can go wrong?

In Python, the worst thing is an exception. On the other side, the safety net is missing:

```python title="crash.py"
import ctypes

box = ctypes.CDLL("./similar.so")
box.difference.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
box.difference(b"abc", b"abd", 10_000_000_000)
print("never reached")
```

```bash
python3 crash.py; echo "exit code $?"
python3 -X faulthandler crash.py 2>&1 | grep -A3 'Fatal'
```

```text title="Example run"
/bin/bash: line 1: 21244 Segmentation fault      python3 crash.py
exit code 139
Fatal Python error: Segmentation fault

Current thread 0x00007f9f3e6a6740 [python3] (most recent call first):
  File "/home/mira/python/crash.py", line 5 in <module>
```

The function was told that there are 10 billion bytes. It believed it, and read on, until it came to memory that does not belong to it. The kernel then ended the **whole process**: `SIGSEGV`, signal 11, exit code 139. No `except` can catch this.

- **`-X faulthandler`**, or `PYTHONFAULTHANDLER=1`, prints the Python line in which it happened. Switch it on in every service. It costs nothing.
- Reading a little too far does **not** crash. It gives a wrong result, or secrets out of the memory. This is how the famous security hole Heartbleed worked.
- In Rust, `a[i]` checks the limit, and `iter()` cannot go too far at all. So for new code: Rust.

With the C API, there is something else: you count the references yourself. One forgotten `Py_DECREF` is a leak, one too many is a crash, somewhere else, an hour later.

### Under the hood: a module in C

This is what everything else is built on. A module in C, as small as possible:

```bash
cat > cupc.c <<'EOF'
#include <Python.h>

static PyObject *twice(PyObject *module, PyObject *argument)
{
    long number = PyLong_AsLong(argument);
    if (number == -1 && PyErr_Occurred())
        return NULL;
    return PyLong_FromLong(number * 2);
}

static PyMethodDef methods[] = {
    {"twice", twice, METH_O, "Return a number times two."},
    {NULL, NULL, 0, NULL},
};

static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT, "cupc", "A module in C.", 0, methods,
};

PyMODINIT_FUNC PyInit_cupc(void)
{
    return PyModuleDef_Init(&definition);
}
EOF
INCLUDE=$(python3 -c "import sysconfig; print(sysconfig.get_path('include'))")
gcc -O2 -shared -fPIC -I"$INCLUDE" -o cupc.so cupc.c
python3 -c "
import cupc
print(cupc.twice(21))
try:
    cupc.twice('x')
except TypeError as error:
    print(error)"
```

```text
42
'str' object cannot be interpreted as an integer
```

1. Everything that comes from Python or goes there is a `PyObject *`: the address of an object.
2. `PyLong_AsLong` unpacks a C number from the object, and `PyLong_FromLong` packs one up again.
3. **`return NULL` means "an exception was raised"**. The text of the exception was prepared before by `PyLong_AsLong`.
4. The table `methods` says which function has which name in Python.
5. On `import cupc`, Python looks for `cupc.so`, and calls `PyInit_cupc`.

`len`, `dict` and `print` are written in exactly this way. PyO3 writes all of this for you.

### Wheels: how it gets to others

Your users have no compiler. So you deliver finished packages, **wheels**. The name says for whom:

```text
cupfast-0.1.0-cp314-cp314-manylinux_2_34_x86_64.whl
   |      |     |     |          |          |
 name  version  |     |          |      processor
             Python 3.14, and    Linux with glibc 2.34
             its binary interface  or newer
```

- **`cp314`**: only for CPython 3.14. With `cp312-abi3`, a single wheel works for 3.12 and all later versions (in PyO3: the feature `abi3-py312`).
- **`cp314t`**: for the free-threaded build.
- **`manylinux_2_34`**: glibc, the C library of the system, must be at least as new as this. That is why wheels are built on **old** systems: maturin offers ready containers, or `--zig`.
- **`musllinux`**: for Alpine, which has another C library, musl. If a package has no such wheel, `pip` must build it itself. This is the 25 minutes from the beginning.
- **`py3-none-any`**: pure Python. Fits everywhere.

So if you see `error: Failed building wheel for ...`, first ask: **why is it being built at all?** Mostly, there is no finished wheel yet for this combination: a brand-new Python version, Alpine, or an ARM processor. The answer is usually another version or another image, not a compiler in your container. `pip install --only-binary :all:` makes `pip` say no at once, instead of beginning to build.

To build for all platforms, use GitHub Actions with `maturin generate-ci github`, or with `cibuildwheel` for C.

```fact
Two of the fastest Python tools contain hardly any Python.
Ruff checks a hundred thousand lines in a fraction of a second, and uv installs packages ten to a hundred times faster than pip. Both are written in Rust, and are delivered as wheels: `pip install ruff` downloads a finished program. So Python has become a way of distributing programs in other languages.
```

## Worked example

**Problem:** which of the 3,000 stored receipts is most similar to the new one? Each one is a small picture with 64 × 64 grey values, so 4,096 bytes. In Python, it takes about 0.6 seconds per question, and there are 12,000 questions.

1. **Measured:** 98 percent in `difference`.
2. **Is there a library?** NumPy could do it. We will compare with it.
3. **Where is the border?** `difference` for one pair would be 3,000 crossings per question. Better: hand over **all** pictures in one piece, and get back the number of the best one.
4. **Compare all of them,** with the same result:

```python title="closest.py"
import ctypes
import pathlib
import random
import subprocess
import time

import numpy

SOURCE = r"""
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

long closest(const uint8_t *needle, const uint8_t *all, size_t size, size_t count)
{
    uint64_t best = UINT64_MAX;
    long place = -1;
    for (size_t n = 0; n < count; n++) {
        const uint8_t *picture = all + n * size;
        uint64_t total = 0;
        for (size_t i = 0; i < size; i++)
            total += abs(needle[i] - picture[i]);
        if (total < best) {
            best = total;
            place = (long)n;
        }
    }
    return place;
}
"""
pathlib.Path("closest.c").write_text(SOURCE)
subprocess.run(["gcc", "-O3", "-shared", "-fPIC", "-o", "closest.so", "closest.c"], check=True)
box = ctypes.CDLL("./closest.so")
box.closest.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_size_t]
box.closest.restype = ctypes.c_long

SIZE, COUNT = 64 * 64, 3000
random.seed(1)
everything = random.randbytes(SIZE * COUNT)
needle = bytearray(everything[1234 * SIZE:1235 * SIZE])
needle[:100] = bytes(100)
needle = bytes(needle)


def in_python():
    pictures = (everything[n * SIZE:(n + 1) * SIZE] for n in range(COUNT))
    totals = [sum(abs(x - y) for x, y in zip(needle, picture)) for picture in pictures]
    return totals.index(min(totals))


def in_numpy():
    table = numpy.frombuffer(everything, dtype=numpy.uint8).reshape(COUNT, SIZE).astype(numpy.int16)
    wanted = numpy.frombuffer(needle, dtype=numpy.uint8).astype(numpy.int16)
    return int(numpy.abs(table - wanted).sum(axis=1).argmin())


def in_c():
    return box.closest(needle, everything, SIZE, COUNT)


for function in (in_python, in_numpy, in_c):
    start = time.perf_counter()
    place = function()
    print(f"{function.__name__:<10} receipt {place}, {(time.perf_counter() - start) * 1000:7.1f} ms")
```

```text title="Example run"
in_python  receipt 1234,   588.9 ms
in_numpy   receipt 1234,    31.6 ms
in_c       receipt 1234,     4.2 ms
```

5. **The decision:** NumPy brings most of it, with two lines and without a compiler. If this is enough: stop here. If not, C or Rust brings another large step, since it creates no intermediate tables.

And do not forget the simplest question: do all 3,000 have to be compared? If the receipts have a date, a dictionary by date reduces them to 10. That beats every language.

## Demo lab

Files are in
[`labs/programming/python/35-extensions`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/35-extensions).

In the directory is `similar.c`, with two finished functions, `difference` and `closest`. You build the safe counter in front of it: a Python module that nobody can crash. Copy `similar.c` to `~/python`, and build it there:

```bash norun
gcc -O3 -shared -fPIC -o similar.so similar.c
```

Then write `similar.py`:

1. It loads `similar.so` from the directory in which `similar.py` itself lies, no matter from where the program was started.
2. `difference(a, b)` returns the difference of two pictures as a number. Different lengths raise a `ValueError`.
3. `closest(needle, pictures)`: `pictures` is `bytes` with all pictures one after the other. Returns the number of the most similar one. If the length of `pictures` is not a multiple of the length of `needle`, or if one of the two is empty, it raises a `ValueError`.
4. Both accept `bytes`, `bytearray` and `memoryview`. Everything else raises a `TypeError`, and never leads to a crash.
5. If `similar.so` is missing, the import raises an `ImportError` that says how to build it.
6. `python3 check.py ~/python/similar.py`. Expected: `8 of 8 correct`. The check builds the C file itself in a temporary directory, so you need `gcc`.

Hint: `bytes(x)` makes bytes out of all three. But `bytes(5)` also works, and gives five zeros! So check the type first.

<details>
<summary>Solution</summary>

```python title="similar.py" norun
"""Compare pictures quickly. The work is done by similar.c."""

import ctypes
import pathlib

_LIBRARY = pathlib.Path(__file__).with_name("similar.so")
try:
    _box = ctypes.CDLL(str(_LIBRARY))
except OSError as error:
    raise ImportError(
        f"{_LIBRARY} cannot be loaded. Build it with: gcc -O3 -shared -fPIC -o similar.so similar.c"
    ) from error

_box.difference.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
_box.difference.restype = ctypes.c_uint64
_box.closest.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_size_t]
_box.closest.restype = ctypes.c_long


def _as_bytes(thing):
    if not isinstance(thing, (bytes, bytearray, memoryview)):
        raise TypeError(f"expected bytes, got {type(thing).__name__}")
    return bytes(thing)


def difference(a, b):
    """Return how different two pictures are: 0 means the same."""
    a, b = _as_bytes(a), _as_bytes(b)
    if len(a) != len(b):
        raise ValueError(f"the pictures have different sizes: {len(a)} and {len(b)}")
    return _box.difference(a, b, len(a))


def closest(needle, pictures):
    """Return the number of the picture that is most similar to the needle."""
    needle, pictures = _as_bytes(needle), _as_bytes(pictures)
    if not needle or not pictures or len(pictures) % len(needle):
        raise ValueError("pictures must contain one or more pictures of the same size as the needle")
    return _box.closest(needle, pictures, len(needle), len(pictures) // len(needle))
```

All checks happen **before** the border, in Python, where a mistake is an exception. Behind it, there is only calculating. With `ctypes.CDLL`, the GIL is given away during the call, so threads calculate in parallel here, too.

</details>

## Exercises

**Recall**

1. What do `argtypes` and `restype` do, and why does Python need them?
2. Why is a call with one byte not faster in C than in Python?
3. What does `py.detach` do in PyO3, and when is it allowed?

**Apply**

4. The C library of the system has a function `getpid()` without arguments, which returns an `int`. Call it with `ctypes.CDLL(None)`, and compare the result with `os.getpid()`.
5. Look at the page of `numpy` on PyPI, under "Download files". Which wheel does your computer take? And one with Alpine on ARM?
6. If you know some Rust: add a function `closest` to the module `cupfast`.

**Troubleshoot**

7. A container ends with exit code 139, and there is nothing in the log. What has happened, and what do you switch on?
8. `pip install` in the pipeline says `error: command 'gcc' failed: No such file or directory`, since the new Python version was released a week ago. What do you do?
9. `ImportError: ... version 'GLIBC_2.38' not found`. Explain it.

**Design**

10. A colleague wants to move the reading of settings from a YAML file to Rust, "for speed". It takes 20 milliseconds, once at the start. What do you say?
11. Your extension should have the function `process(order)` with an order object of your program. Why is the border in a bad place, and how is it better?
12. Slim Debian or Alpine as the base for Python containers? Give reasons.

<details>
<summary>Solutions</summary>

1. They say in which form arguments and results travel. The library contains no types, only addresses.
2. The conversion at the border takes longer than the work itself.
3. It gives the GIL away. It is allowed as long as no Python object is touched.
4. ```python title="pid.py"
   import ctypes
   import os

   system = ctypes.CDLL(None)
   system.getpid.argtypes = []
   system.getpid.restype = ctypes.c_int
   print(system.getpid() == os.getpid())
   ```

   ```text
   True
   ```

5. On a normal PC with Linux: `cp314-cp314-manylinux..._x86_64`. For Alpine on ARM: `musllinux..._aarch64`.
6. Arguments `needle: &[u8], pictures: &[u8]`, check the lengths, `pictures.chunks_exact(needle.len())` gives the pictures, and `.enumerate().min_by_key(...)` the best one.
7. 139 = 128 + 11, so `SIGSEGV`. Code in C has touched foreign memory. `PYTHONFAULTHANDLER=1` shows the Python line. After that, look at which extension was updated last.
8. There is no finished wheel for this version yet, so `pip` wants to build. Stay with the previous Python version for some weeks. Installing a compiler is the second-best way.
9. The library was built on a newer system than the one on which it runs. Build it on an older system, or in a manylinux container.
10. 20 milliseconds once: nobody will notice. The extension, however, would have to be maintained and built for years.
11. It would have to ask Python for each attribute, so it would cross the border again and again, and would depend on your class. Better: take out the needed numbers before, and hand over bytes, arrays or a few simple values.
12. Slim Debian. Nearly all wheels fit, builds are quick, and glibc is what the libraries were tested with. Alpine saves some megabytes, and costs you time, unless all your packages are pure Python or have `musllinux` wheels.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory are `broken.c` and `broken.py`. They add up the sales of the **first three** branches, in cents:

```c title="broken.c"
long add_up(const long *values, int count)
{
    long total = 0;
    for (int i = 0; i <= count; i++)
        total += values[i];
    return total;
}
```

```python title="broken.py" norun
import ctypes
import pathlib
import subprocess
import tempfile

here = pathlib.Path(__file__).parent
target = pathlib.Path(tempfile.mkdtemp()) / "broken.so"
subprocess.run(["gcc", "-shared", "-fPIC", "-o", target, here / "broken.c"], check=True)
box = ctypes.CDLL(str(target))

sales = [1_500_000_000, 1_200_000_000, 1_800_000_000, 7]
array = (ctypes.c_long * len(sales))(*sales)
print("first three:", box.add_up(array, 3))
print("first one:  ", box.add_up(array, 1))
```

**What Lena reports:** "The first three branches have a sum of 205 million? They have 4.5 thousand million! And for the first one alone, it says something negative."

The right output:

```text title="Example run"
first three: 4500000000
first one:   1500000000
```

<details>
<summary>Solution</summary>

There are two mistakes, one on each side of the border.

1. **In Python:** `restype` is missing. Then `ctypes` assumes an `int` with 32 bits, and cuts off the upper half of the 64. Large numbers become wrong, or negative. `box.add_up.restype = ctypes.c_long`, and `argtypes = [ctypes.POINTER(ctypes.c_long), ctypes.c_int]`.
2. **In C:** `i <= count` runs once too often. With the first three, the 7 of the fourth is added, and with `count` 4, it would read behind the end. Right: `i < count`.

The second one is the more dangerous one: you only see it by the last digit. In Rust, you would write `values.iter().sum()`, and could make neither of the two mistakes.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? When is an extension of your own worth it?
- As soon as Python is too slow
+ When one measured, calculating function needs most of the time, and no library does it
- For reading files
! First algorithm, then library, then an extension.

? What does `restype` tell `ctypes`?
- How many arguments there are
+ Which type the function returns
- Where the library is
! Without it, Python assumes an `int` with 32 bits.

? A function in C should process a million numbers. What is best?
- One million calls with one number each
+ One call with all numbers in one piece
- One thousand calls per second
! Each crossing of the border costs time.

? Exit code 139 of a container means:
- An exception was not caught
- The memory was full
+ A segmentation fault, usually in an extension
! 128 + 11, the signal `SIGSEGV`.

? Type the option of `python3 -X` that prints the Python line after a crash in C.
= faulthandler
= -X faulthandler
! Or the environment variable `PYTHONFAULTHANDLER=1`.

? What is a wheel?
+ A finished package, which needs no compiler when it is installed
- The source code of a package
- A virtual environment
! Its name says for which Python and which system.

? A package has wheels for `manylinux`, but not for `musllinux`. What happens on Alpine?
- It is installed as usual
+ `pip` tries to build it from source
- It runs more slowly
! For this, it needs a compiler, and time.

? What does the feature `abi3` bring?
- Three times the speed
- Three processors at once
+ One wheel for several versions of Python
! It uses only the stable part of the interface.

? What is an important reason to choose Rust instead of C for new extensions?
+ The compiler prevents reading behind the end of the data
- Rust needs no compiler
- Rust knows Python objects from the start
! Such mistakes in C are crashes or security holes.

? Why can several threads calculate at the same time in an extension?
- They always can
+ If the extension gives the GIL away during the calculation
- Because C has no threads
! With PyO3: `py.detach(...)`.
```

## Common mistakes

- **Extensions out of enthusiasm.** Nobody in the team can repair it when you are on holiday.
- **Forgetting `--release`,** and wondering why Rust is so slow.
- **Checking the inputs on the far side.** Check them in Python, before the border.
- **Different results.** Rounding and overflow behave differently in C. Keep the Python version, and compare both with random data.

## In production

- **A fallback:** many libraries try `import _fast`, and take the slow Python version if it is missing. So the program runs everywhere.
- **Updates:** extensions bring their own C libraries with them, inside of the wheel. A security hole in OpenSSL is therefore not repaired by `apt upgrade`, but by a new version of the package. Your scanner must look into the wheels.
- **Memory:** `tracemalloc` does not see what an extension requests. Watch the memory of the whole process.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `cgo` calls C. The border is expensive there, too, and the simple static binary is lost. Mostly, it is avoided: Go itself is fast enough |
| Rust | Calls C directly with `extern "C"`, in an `unsafe` block. In the other direction, it can take the place of C everywhere, as here |
| Java | JNI, and more comfortable since version 22: the Foreign Function and Memory API |
| Node.js | Also native modules, with the same problems with Alpine. For Rust: `napi-rs` |

## Oral questions

1. *Python is slow. Why is so much data processing done with it?* Strong answer: C, C++ and Rust inside, Python as glue, narrow border, large pieces. ([Mental model](#mental-model))
2. *When would you write an extension?* Strong answer: the list, from measuring to maintenance. ([Do I need this?](#do-i-need-this))
3. *What is dangerous about C in a Python process?* Strong answer: crash of the whole process, silent reading of foreign memory, reference counts, faulthandler. ([What can go wrong?](#what-can-go-wrong))
4. *Why is the build in your Alpine container so slow?* Strong answer: musl, no matching wheels, building from source, change to slim. ([Wheels](#wheels-how-it-gets-to-others))
5. *What do you look at when designing the interface?* Strong answer: few calls, simple types in one piece, checks before, GIL away. ([What does the border cost?](#what-does-the-border-cost))

## Cheat sheet

| Task | How |
| --- | --- |
| Build a C library | `gcc -O3 -shared -fPIC -o x.so x.c` |
| Load it | `ctypes.CDLL("./x.so")` |
| Types | `f.argtypes = [...]`, `f.restype = ctypes.c_uint64` |
| New Rust module | `maturin new --bindings pyo3 name` |
| Build and install | `maturin develop --release` |
| Build a wheel | `maturin build --release` |
| Pipeline for all platforms | `maturin generate-ci github` |
| Where did it crash? | `PYTHONFAULTHANDLER=1` |
| No building when installing | `pip install --only-binary :all: package` |
| Which wheels fit here? | `pip debug --verbose` |

## Primary sources

- [PyO3](https://pyo3.rs/), [maturin](https://www.maturin.rs/)
- Python documentation: [`ctypes`](https://docs.python.org/3/library/ctypes.html), [extending Python with C](https://docs.python.org/3/extending/extending.html)
- [Platform tags of wheels](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/)

```next
You know the machine now, from the label on an object to the machine code. When something is slow or grows, you do not guess any more.
And now? All of this runs on your computer. Mira wants the report as a web page, for all four branches, day and night, with updates while guests are ordering. "It has to run," she says. That is a different sport.
/programming/python/36-web-services/ | Web services
```
