---
title: Testing
description: Let the computer check your program, with pytest. Good test cases, fixtures, fakes for time and network, coverage, and what tests cannot show.
sidebar:
  label: Testing
  order: 18
---

*Tested with Python 3.14.6 and pytest 9 on Linux. Time: about 90 minutes with the lab.*

```story
"Only one line," says Sam. The discount for groups should begin at six guests, not at five.
You try it with six guests. Right. You publish it.
On Monday, a bill for one single guest shows a negative amount. Nobody tried one guest. Why should they? "We changed nothing there."
```

```guess
? A program has 30 tests, and all are green. What does this prove?
- The program has no bugs
+ In these 30 cases, it does what the tests expect
- The program is fast enough
! No more, and no less. The art is to choose the 30 cases so that the next mistake falls into one of them.
```

## The basics first

### A question with a known answer

Before the cook sends out a new soup, somebody tastes it. A test is the same: **you call your function with something whose result you know, and compare.** But the computer tastes, it takes a millisecond, and it never forgets one of the thirty pots.

You know `assert` already. It says: "This must be true, otherwise stop." With it, a test is a normal function:

```python title="bill.py"
def discount(guests, amount):
    """Return the amount to pay in cents. From 6 guests on, 10 percent less."""
    if guests > 6:
        return amount - amount // 10
    return amount
```

```python title="test_bill.py"
from bill import discount


def test_small_group_pays_all():
    assert discount(2, 1000) == 1000


def test_six_guests_get_ten_percent():
    assert discount(6, 1000) == 900
```

The library **pytest** finds and runs it. It is not part of Python, so put it into the environment of your project: `uv add --dev pytest`, or `.venv/bin/pip install pytest`. Then:

```bash
pytest
```

```text title="Example run"
============================= test session starts ==============================
platform linux -- Python 3.14.6, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/mira/python
plugins: cov-7.1.0
collected 2 items

test_bill.py .F                                                          [100%]

=================================== FAILURES ===================================
_______________________ test_six_guests_get_ten_percent ________________________

    def test_six_guests_get_ten_percent():
>       assert discount(6, 1000) == 900
E       assert 1000 == 900
E        +  where 1000 = discount(6, 1000)

test_bill.py:9: AssertionError
=========================== short test summary info ============================
FAILED test_bill.py::test_six_guests_get_ten_percent - assert 1000 == 900
========================= 1 failed, 1 passed in 0.03s ==========================
```

Read it slowly, since you will see it every day:

1. `collected 2 items`: pytest has found two tests. It looks for files `test_*.py`, and in them for functions `test_*`. You do not have to register anything.
2. `.F`: one character for each test. A dot is "passed", `F` is "failed".
3. The line with `>` is the place, and the lines with `E` explain it: `assert 1000 == 900`. **On the left is what came out, on the right what was expected.** It even shows where the 1000 came from.
4. The last line is the summary.

The test is right, and the program is wrong: `> 6` should be `>= 6`. Repair it, and run again. `-q` means "quiet", with less text:

```bash
sed -i 's/guests > 6/guests >= 6/' bill.py
pytest -q
```

```text title="Example run"
..                                                                       [100%]
2 passed in 0.00s
```

(`sed` has repaired the line here. You use your editor.) From now on, these two questions are asked at each run, forever. **A test is a question that you never have to ask by hand again.**

```scene
title A test guards what you have understood once
y person 0,0.7 "You" "change a line"
c file 45,0.7 "bill.py" "the program"
t yes 100,0 "30 old cases" "as before?"
n star 100,1.4 "1 new case" "the change"
step You change one line, for one case that you have in mind. | y>c "edit" blue | hi y
step The new test asks about this case. | c>n "right?" green | hi n
step The old tests ask about everything that you do **not** have in mind now. | c>t "still right?" orange | hi t
step One is red: a bill for one guest. You know it after one second, and not on Monday. | t>y "1 failed" red | hi y,t
```

:::tip[First visit?]
Learn: a file `test_X.py`, functions `test_...`, `assert`, and `pytest -q`. Add `pytest.raises` and `parametrize`. With these, you can test everything from stages 1 and 2. Fixtures and fakes come when your functions touch files, time or the network.
:::

## Why this matters

A backup program had an option `--keep 0`. In the code stood `files[:-keep]`. You know this trap from the page about [files](/programming/python/09-files-and-paths/): with 0, the list is empty, so nothing was deleted, and the disk ran full. Somebody "repaired" it, and now it deleted the newest backup as well. Two weeks later, they needed exactly this one.

One test with `keep=0` and one with `keep=1` would have taken five minutes. This is the typical picture: not the difficult mathematics is wrong, but the **edge**: 0, 1, empty, exactly the limit, one more.

## Objectives

After this page you can:

- write tests with pytest and read their output
- choose cases systematically, above all at the edges
- test errors, output, files and environment variables
- replace time, network and randomness by something that you control
- write a program so that it can be tested
- judge what coverage says and what it does not

## Prerequisites

- [Functions](/programming/python/08-functions/), [Errors](/programming/python/10-errors/)
- [Decorators](/programming/python/15-decorators/): only that `@x` above a function changes or registers it
- [Environments](/programming/python/17-environments/): installing pytest

## Mental model

```mermaid
flowchart LR
  A["Arrange<br/>create what is needed"] --> B["Act<br/>one call"] --> C["Assert<br/>compare with the known answer"]
```

Nearly every good test has these three parts, often with an empty line between them. If "act" consists of five calls, it is five tests.

And there are three sizes:

```boxes
title Many small ones, few large ones
row End to end: the whole program, as a user
seg 3 | seconds, breaks easily | red
row Integration: several parts, a real database
seg 20 | tenths of a second | orange
row Unit: one function
seg 200 | milliseconds, shows the exact place | green
```

The small ones show you **where** something is broken. The large ones show **that** the parts fit together. You need both, but not equally many.

## In depth

### Which cases?

Do not take many cases, but **different** ones. Ask these questions about each input:

| Question | For `discount(guests, amount)` |
| --- | --- |
| A normal case | 2 guests |
| Exactly the limit, one below, one above | 6, 5, 7 |
| Zero, one, empty | 1 guest, amount 0 |
| Very large, or an odd value | amount 999: which way is it rounded? |
| Something forbidden | -1 guests: what should happen? |
| A case that was wrong before | The one from Monday |

The last line is the most valuable habit of all: **if you find a bug, first write a test that shows it (red). Then repair it (green).** So you know that the test really catches it, and the bug never comes back unnoticed.

A table of cases is written with `parametrize`:

```python title="test_cases.py"
import pytest

from bill import discount


@pytest.mark.parametrize(
    ("guests", "amount", "expected"),
    [
        (1, 1000, 1000),
        (5, 1000, 1000),
        (6, 1000, 900),
        (7, 1000, 900),
        (6, 0, 0),
        (6, 999, 900),
    ],
)
def test_discount(guests, amount, expected):
    assert discount(guests, amount) == expected
```

```bash
pytest -v test_cases.py
```

```text title="Example run"
============================= test session starts ==============================
platform linux -- Python 3.14.6, pytest-9.2.0, pluggy-1.7.0 -- /home/mira/python/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/mira/python
plugins: cov-7.1.0
collecting ... collected 6 items

test_cases.py::test_discount[1-1000-1000] PASSED                         [ 16%]
test_cases.py::test_discount[5-1000-1000] PASSED                         [ 33%]
test_cases.py::test_discount[6-1000-900] PASSED                          [ 50%]
test_cases.py::test_discount[7-1000-900] PASSED                          [ 66%]
test_cases.py::test_discount[6-0-0] PASSED                               [ 83%]
test_cases.py::test_discount[6-999-900] PASSED                           [100%]

============================== 6 passed in 0.02s ===============================
```

`-v` ("verbose") shows each test with its name. The first argument of `parametrize` contains the names of the parameters, the second one a list of tuples. pytest calls the function once per tuple, and each one is a test of its own. So if one fails, you still see all the others.

### Compare the right things

- **Lists, dictionaries, data classes:** simply `==`. pytest shows the first difference.
- **Decimal numbers:** `0.1 + 0.2 == 0.3` is false, you know why. Use `assert x == pytest.approx(0.3)`.
- **Sets**, if the order does not matter: `assert set(names) == {"a", "b"}`.
- **Part of a text:** `assert "line 3" in message`. Do not compare long texts completely, or you must change ten tests for each comma.

### Errors must come, too

```python title="test_errors.py"
import pytest


def parse_port(text):
    number = int(text)
    if not 1 <= number <= 65535:
        raise ValueError(f"port must be from 1 to 65535, got {number}")
    return number


def test_port_too_large():
    with pytest.raises(ValueError, match="got 70000"):
        parse_port("70000")


def test_forgotten_check():
    with pytest.raises(ValueError):
        parse_port("80")
```

```bash
pytest -q test_errors.py
```

```text title="Example run"
.F                                                                       [100%]
=================================== FAILURES ===================================
_____________________________ test_forgotten_check _____________________________

    def test_forgotten_check():
>       with pytest.raises(ValueError):
             ^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE ValueError

test_errors.py:17: Failed
=========================== short test summary info ============================
FAILED test_errors.py::test_forgotten_check - Failed: DID NOT RAISE ValueError
1 failed, 1 passed in 0.01s
```

`pytest.raises` is a context manager. The test passes if exactly this kind of error comes in the block. `match` looks for a pattern in the message. If no error comes, the test fails, as the second one shows (it is wrong on purpose). Always give the message, too. `ValueError` alone can also come from a completely different place, such as `int("x")`.

### Fixtures: what a test needs

Many tests need the same preparation. A **fixture** is a function that prepares something. A test gets it by simply **naming it as a parameter**:

```python title="test_fixture.py"
import pytest


@pytest.fixture
def report(tmp_path):
    path = tmp_path / "report.txt"
    path.write_text("station;1000\nharbour;400\n", encoding="utf-8")
    yield path
    print("clean up after", path.name)


def total(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return sum(int(line.split(";")[1]) for line in lines)


def test_total(report):
    assert total(report) == 1400


def test_total_of_empty_file(report):
    report.write_text("", encoding="utf-8")
    assert total(report) == 0
```

```bash
pytest -q -s test_fixture.py
```

```text title="Example run"
.clean up after report.txt
.clean up after report.txt

2 passed in 0.01s
```

1. pytest sees the parameter `report`, looks for a fixture with this name, and runs it.
2. Everything before `yield` is preparation. The value after `yield` goes to the test. Everything after it is clean-up, even if the test has failed. You know this pattern from `contextmanager`.
3. **Each test gets a fresh one.** So the second test can destroy the file without any danger for the first one.
4. `tmp_path` is a fixture that comes with pytest: a new, empty directory for each test. **A test never writes to real directories.**
5. `-s` shows the output of `print`. Without it, pytest shows it only for failed tests.

| Fixture of pytest | What you get |
| --- | --- |
| `tmp_path` | An empty directory as a `Path` |
| `monkeypatch` | Change something for this one test: `setenv`, `delenv`, `setattr`, `chdir`. Everything is restored afterwards |
| `capsys` | What was printed: `capsys.readouterr().out` and `.err` |
| `caplog` | The log lines. You will need it on the page about logging |

Fixtures for several files belong in a file named `conftest.py`. pytest finds it by itself. With `@pytest.fixture(scope="session")`, something expensive is prepared only once for all tests, such as a database. Then the tests must not disturb each other.

### Time, network, chance: fakes

This function is hard to test:

```python title="greeting.py"
from datetime import datetime


def greeting():
    if datetime.now().hour < 12:
        return "good morning"
    return "good evening"
```

Its result depends on when you ask. In the morning, your test is green, in the afternoon red. The cure is an old friend, **handing it in**:

```python title="greeting2.py"
from datetime import datetime


def greeting(now):
    if now.hour < 12:
        return "good morning"
    return "good evening"


print(greeting(datetime(2026, 12, 24, 11, 59)))
print(greeting(datetime(2026, 12, 24, 12, 0)))
```

```text
good morning
good evening
```

The program calls `greeting(datetime.now())`, the test gives a fixed time. **What is difficult to test usually has a hidden input.** Make it visible, and the test becomes easy. The same goes for a `Monitor` with its channel, as on the page about [classes](/programming/python/13-classes/):

```python title="test_fake.py"
def check_servers(names, ask, send):
    """Send an alarm for each server that does not answer."""
    for name in names:
        try:
            ask(name)
        except TimeoutError:
            send(f"{name} does not answer")


def test_alarm_only_for_dead_server():
    def ask(name):
        if name == "web1":
            raise TimeoutError
        return "ok"

    messages = []

    check_servers(["beans", "web1"], ask, messages.append)

    assert messages == ["web1 does not answer"]
```

```bash
pytest -q test_fake.py
```

```text title="Example run"
.                                                                        [100%]
1 passed in 0.01s
```

`ask` is a **fake**: a small, simple replacement that behaves as you need it. And `messages.append` is already a complete "mail system". Could you create a real timeout with a real server in a test? Yes, slowly and unreliably. The fake does it in no time.

If you cannot change the code, replace the name from outside for one test:

```python title="test_patch.py"
import shutil
from types import SimpleNamespace


def disk_is_full(path):
    usage = shutil.disk_usage(path)
    return usage.used / usage.total > 0.9


def test_full_disk(monkeypatch):
    def fake(path):
        return SimpleNamespace(total=100, used=95, free=5)

    monkeypatch.setattr(shutil, "disk_usage", fake)

    assert disk_is_full("/")
```

```bash
pytest -q test_patch.py
```

```text title="Example run"
.                                                                        [100%]
1 passed in 0.01s
```

`SimpleNamespace(...)` makes a simple object with these attributes. `monkeypatch.setattr(OBJECT, "NAME", NEW)` exchanges an attribute and puts the old one back afterwards. The important question is always: **where is the name looked up?** If the program says `from shutil import disk_usage`, it has its own name for it. Then you must replace `yourmodule.disk_usage`, not `shutil.disk_usage`. (You know this from "a copy of the name, not of the module".)

The standard library has `unittest.mock` for the same purpose. A `Mock()` accepts every call and remembers it: `mock.assert_called_once_with("web1")`. It is powerful and tempting. **A `Mock` says yes to everything, also to methods that do not exist.** Use `create_autospec(TheClass)`, which knows the real form, or write small fakes.

| Word | Meaning |
| --- | --- |
| Stub | Gives fixed answers |
| Fake | Really works, but simply, such as a dictionary instead of a database |
| Mock | Also remembers how it was called, and you check this |

### Test the whole program

```python title="test_cli.py"
import subprocess
import sys


def test_exit_code_for_missing_file(tmp_path):
    result = subprocess.run(
        [sys.executable, "-c", "import sys; open(sys.argv[1])", str(tmp_path / "no.txt")],
        capture_output=True, text=True, timeout=10,
    )

    assert result.returncode == 1
    assert "No such file" in result.stderr
```

```bash
pytest -q test_cli.py
```

```text title="Example run"
.                                                                        [100%]
1 passed in 0.05s
```

This test starts a second Python, as a user would. (`-c "..."` stands here for your program.) It is slower, but it checks arguments, exit code and messages together. Two or three of these for each program are enough. More about `subprocess` comes in stage 4.

### Coverage: what was never run?

`pytest-cov` notes which lines were run during the tests:

```python title="fee.py"
def fee(weight, express=False):
    price = 500
    if weight > 10:
        price += 200
    if express:
        price *= 2
    return price
```

```python title="test_fee.py"
from fee import fee


def test_fee():
    assert fee(5) == 500
    assert fee(20) == 700
```

```bash
pytest -q --cov=fee --cov-branch --cov-report=term-missing test_fee.py
```

```text title="Example run"
.                                                                        [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.14.6-final-0 ________________

Name     Stmts   Miss Branch BrPart  Cover   Missing
----------------------------------------------------
fee.py       7      1      4      1    82%   6
----------------------------------------------------
TOTAL        7      1      4      1    82%
1 passed in 0.03s
```

| Column | Meaning |
| --- | --- |
| `Stmts` | Statements in the file |
| `Miss` | Of these, never run |
| `Branch`, `BrPart` | Ways at an `if`, and those of which only one side was tried |
| `Cover` | The share that was run |
| `Missing` | The line numbers. `6` was never reached |

Nobody has ever tried `express`. That is the value of coverage: **it shows with certainty what is not tested.** It does not show what is tested **well**. A test without any `assert` also gives 100 percent. So do not hunt for the number. Look at the missing lines and ask: is this dangerous?

### Do the tests test anything?

Try the opposite: put a mistake into the program on purpose, and see whether a test becomes red. Change `>` to `>=`, or delete a line. If everything stays green, a test is missing. This is called **mutation testing**, and there are tools that do it by themselves (`mutmut`, `cosmic-ray`). In the lab, you will be tested in this way.

### Good tests, bad tests

- **Independent.** Each one runs alone and in any order, and the result is always the same.
- **Repeatable.** No real time, no network, no chance. A test that is red sometimes is called **flaky**. It is worse than none, because people learn to ignore red. Repair it at once, or delete it.
- **Fast.** If all of them take more than a minute, nobody runs them any more.
- **Clear.** The name says what is broken: `test_empty_file_gives_zero`, not `test_3`.
- **About the behaviour, not the inside.** If you rename a private method, and 40 tests are red, they have tested the wrong thing.

### Everyday commands

| Command | What it does |
| --- | --- |
| `pytest -q` | All tests, short output |
| `pytest test_bill.py::test_discount` | Only this one |
| `pytest -k "fee and not express"` | Only those whose names fit |
| `pytest -x` | Stop at the first failure |
| `pytest --lf` | Only the ones that failed the last time ("last failed") |
| `pytest --durations=5` | The five slowest |
| `pytest --pdb` | At a failure, open the debugger. Comes on the next page |
| `pytest -m "not slow"` | Without those marked with `@pytest.mark.slow` |

The settings are in `pyproject.toml`:

```toml
[tool.pytest]
testpaths = ["tests"]
addopts = ["-ra", "--strict-markers"]
markers = ["slow: takes more than a second"]
```

`-ra` lists at the end why tests were skipped or failed, `--strict-markers` complains about typing mistakes in marks. (In versions before 9, the table is called `[tool.pytest.ini_options]`.)

```fact
"Testing shows the presence, not the absence of bugs."
Edsger Dijkstra said this in 1969. Your 30 green tests prove 30 cases. That is why it is so important which 30.
```

## Worked example

**Problem:** `rotate` from the lab about files should be tested. It keeps the newest files and packs the others. How do you get from "deletes files" to safe tests?

1. **Separate thinking from doing.** Which files go? That is a pure function: names in, names out. No disk is needed.

   ```python title="rotate.py"
   def choose_old(names, keep):
       """Return the names that are not among the newest ones."""
       if keep < 0:
           raise ValueError("keep must not be negative")
       return sorted(names, reverse=True)[keep:]


   def rotate(directory, keep):
       """Delete old reports. Return the names of the deleted ones."""
       old = choose_old([p.name for p in directory.glob("report-*.txt")], keep)
       for name in old:
           (directory / name).unlink()
       return old
   ```

2. **Go through the questions about the cases:** normal, 0, exactly as many as there are, more, none at all, forbidden.
3. **Write a table for the pure part, and two tests with a real directory for the rest:**

   ```python title="test_rotate.py"
   import pytest

   from rotate import choose_old, rotate

   NAMES = ["report-1.txt", "report-3.txt", "report-2.txt"]


   @pytest.mark.parametrize(
       ("keep", "expected"),
       [
           (0, ["report-3.txt", "report-2.txt", "report-1.txt"]),
           (1, ["report-2.txt", "report-1.txt"]),
           (3, []),
           (9, []),
       ],
   )
   def test_choose_old(keep, expected):
       assert choose_old(NAMES, keep) == expected


   def test_no_files():
       assert choose_old([], 2) == []


   def test_negative_keep_is_refused():
       with pytest.raises(ValueError, match="negative"):
           choose_old(NAMES, -1)


   @pytest.fixture
   def reports(tmp_path):
       for name in [*NAMES, "notes.md"]:
           (tmp_path / name).write_text("x", encoding="utf-8")
       return tmp_path


   def test_only_old_reports_are_deleted(reports):
       rotate(reports, 1)

       assert sorted(p.name for p in reports.iterdir()) == ["notes.md", "report-3.txt"]


   def test_second_run_deletes_nothing(reports):
       rotate(reports, 1)

       assert rotate(reports, 1) == []
   ```

   ```bash
   pytest -q test_rotate.py
   ```

   ```text title="Example run"
   ........                                                                 [100%]
   8 passed in 0.01s
   ```

4. **Count:** six tests need no disk, two do. The dangerous part, `unlink`, is one line, and the second-to-last test looks at the **whole** directory afterwards. It would also notice if too much disappeared.
5. **Test the tests.** Replace `[keep:]` by `[:-keep]` for a moment. Several become red. Good.

## Demo lab

Files are in
[`labs/programming/python/18-testing`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/18-testing).

This time, **the program is finished and right**. You write the tests, and the lab checks your tests.

1. Copy `parking.py` into `~/python/lab18/`. It calculates the fee for the car park behind the market branch. Read its docstring. It contains the rules.
2. In `~/python/lab18`, create an environment and install pytest.
3. Write `test_parking.py` next to it. It should contain `from parking import fee`.
4. Run `pytest -q`. Everything must be green, since the program is right.
5. `~/python/lab18/.venv/bin/python check.py ~/python/lab18/test_parking.py`. (Use the Python of the environment, because the check needs pytest.) Expected: `9 of 9 correct`.

The check first runs your tests against the right program. Then it exchanges the program for **eight wrong ones**, each with one small mistake. For each one, at least one of your tests must become red.

<details>
<summary>Hint</summary>

The rules contain four limits: 30 minutes, each new hour, the maximum for a day, and the smallest allowed value. For each limit, test exactly the value and the one next to it. And do not forget the message of the error, and the electric cars.

</details>

<details>
<summary>Solution</summary>

```python title="test_parking.py" norun
import pytest

from parking import fee


@pytest.mark.parametrize(
    ("minutes", "expected"),
    [
        (0, 0),
        (30, 0),
        (31, 200),
        (60, 200),
        (61, 400),
        (120, 400),
        (121, 600),
        (420, 1400),
        (480, 1500),
        (1440, 1500),
    ],
)
def test_fee(minutes, expected):
    assert fee(minutes) == expected


@pytest.mark.parametrize(("minutes", "expected"), [(30, 0), (60, 100), (1440, 750)])
def test_electric_cars_pay_half(minutes, expected):
    assert fee(minutes, electric=True) == expected


def test_negative_time_is_refused():
    with pytest.raises(ValueError, match="negative"):
        fee(-1)
```

</details>

## Exercises

**Recall**

1. How does pytest find your tests?
2. What do the characters `.`, `F` and `E` in the output mean? (Guess the `E` from the page about errors: something went wrong **outside** of the test itself.)
3. What are the three parts of a test?

**Apply**

4. Write a table test for `clean(name)`, which makes `" Market "` into `"market"` and `"HAR-BOUR"` into `"harbour"`. Include an edge case.
5. Write a test that checks that `main()` prints `total: 5`. Use `capsys`.
6. A function reads the environment variable `CUP_REGION`, with `"eu"` as the default. Write two tests.

**Troubleshoot**

7. A test passes alone, and fails together with the others. What is the probable reason?
8. `monkeypatch.setattr("shutil.disk_usage", fake)` has no effect. In the program stands `from shutil import disk_usage`. Explain it.
9. Your colleague has 100 percent coverage, and the bug was in a covered line. How is that possible?

**Design**

10. How would you test a function that deletes old servers through the API of a cloud provider?
11. One test in the pipeline is red about once a week, and green after a restart. What do you suggest?
12. The boss demands "90 percent coverage by the end of the month". What do you say?

<details>
<summary>Solutions</summary>

1. Files with the name `test_*.py` (or `*_test.py`), and in them, functions `test_*` and classes `Test*`.
2. Passed, failed because of an `assert` or an error in the test, and an error in the preparation or the clean-up, so in a fixture.
3. Arrange, act, assert.
4. ```python title="test_clean.py"
   import pytest

   def clean(name):
       return name.strip().lower().replace("-", "")

   @pytest.mark.parametrize(
       ("text", "expected"),
       [(" Market ", "market"), ("HAR-BOUR", "harbour"), ("", ""), ("station", "station")],
   )
   def test_clean(text, expected):
       assert clean(text) == expected
   ```

5. ```python title="test_print.py"
   def main():
       print("total:", 2 + 3)

   def test_main_prints_the_total(capsys):
       main()

       assert capsys.readouterr().out == "total: 5\n"
   ```

6. ```python title="test_env.py"
   import os

   def region():
       return os.environ.get("CUP_REGION", "eu")

   def test_region_from_environment(monkeypatch):
       monkeypatch.setenv("CUP_REGION", "us")
       assert region() == "us"

   def test_default_region(monkeypatch):
       monkeypatch.delenv("CUP_REGION", raising=False)
       assert region() == "eu"
   ```

   With `raising=False`, it is no error if the variable does not exist. Without the `delenv`, the test would depend on your terminal.
7. The tests share something: a global variable, a file, a class attribute, a cache. An earlier test changes it. Give each one a fresh fixture.
8. The program has its own name for the function, made at the import. Replace the name in the module of the program.
9. Coverage counts lines that were **run**, not results that were compared, and not all values. `a / b` is covered with `b=2` and crashes with `b=0`.
10. Separate the decision (which ones?) from the action. Test the decision with a table. For the action, use a fake with `list` and `delete` that notes its calls. Also test the brake: more than 10 deletions are refused. And once in a while, one real test in an account for tests.
11. Take it seriously: real time, network, order or chance is involved. Repeat it 100 times to see it, find the hidden input, and hand it in. If nobody has time, remove it from the pipeline, with a ticket. An automatic restart only hides it.
12. The number is easy to reach with bad tests. Better: each bug gets a test, new code gets tests, and the dangerous parts (money, deleting, permissions) come first. Coverage shows the holes there.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory contains a small program and its tests in one file. Copy it as `test_stock.py`, and run `pytest -q test_stock.py`.

```python title="broken.py" norun
import json
from datetime import date

import pytest

STOCK = {"cups": 5}


def take(stock, name, amount):
    if stock.get(name, 0) < amount:
        raise ValueError(f"not enough {name}")
    stock[name] -= amount
    return stock


def save(stock, path):
    path.write_text(json.dumps({"day": str(date.today()), "stock": stock}), encoding="utf-8")


def test_take_two():
    assert take(STOCK, "cups", 2) == {"cups": 3}


def test_take_all():
    assert take(STOCK, "cups", 5) == {"cups": 0}


def test_take_too_many():
    with pytest.raises(Exception):
        take(STOCK, "cups")


def test_save(tmp_path):
    save({"cups": 1}, tmp_path / "s.json")
    assert (tmp_path / "s.json").read_text() == '{"day": "2026-12-01", "stock": {"cups": 1}}'


def test_unknown_article():
    take({}, "plates", 0) == {"plates": 0}
```

**What Lena reports:** "Three are red. My colleague says that at least the two green ones are fine." The colleague is wrong about one of them. Repair the tests. One of the red ones shows a real bug in the program. Taking 0 of an unknown article should simply change nothing.

<details>
<summary>Solution</summary>

1. `test_take_all` fails, since `test_take_two` has already changed the common `STOCK`. Use a fixture `stock` that returns `{"cups": 5}`, fresh for each test.
2. `test_save` depends on the date of today. Hand in the day: `def save(stock, path, day)`, and compare with a fixed `date(2026, 12, 1)`.
3. `test_take_too_many` is green for the wrong reason: the argument is missing, and the `TypeError` is also an `Exception`. Write `pytest.raises(ValueError, match="not enough")` and `take(stock, "cups", 6)`.
4. `test_unknown_article` is red because of a `KeyError`. This is the real bug: `stock[name] -= 0` needs an entry. Add `if amount == 0: return stock` at the beginning of `take`. The test itself has a fault, too: there is no `assert`, so it would accept every result. Write `assert take({}, "plates", 0) == {}`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which function does pytest run by itself?
- `check_bill()`
+ `test_bill()`
- `main()`
! Its name begins with `test_`, in a file `test_*.py`.

? The rule says "from 6 guests on". Which values are the most important for a test?
- 1, 100 and 1000
+ 5 and 6
- 6 and 60
! Mistakes live at the limits.

? Type the fixture that gives a test an empty directory.
= tmp_path
! Each test gets its own one.

? How do you check that a function raises a `ValueError`?
- `assert f() == ValueError`
- `try` and `print`
+ `with pytest.raises(ValueError):`
! Add `match` for the message.

? You find a bug. What comes first?
+ A test that shows it
- The repair
- A new version
! You see it red, then green. So you know that the test works.

? A function uses `datetime.now()` inside. What is the best way to make it testable?
- Run the tests only in the morning
- Accept both results
+ Hand in the time as an argument
! Hidden inputs become visible.

? Coverage shows 100 percent. What is certain?
- There are no bugs
+ Every line was run at least once
- All results were compared
! A test without `assert` also covers lines.

? Type the option of pytest that runs only the tests that failed the last time.
= --lf
= --last-failed
! Practical while you are repairing.

? What is a flaky test?
- A very slow one
- One without an `assert`
+ One that is red sometimes, although nothing was changed
! It teaches people to ignore red.

? When does the part after `yield` in a fixture run?
+ After the test, even if it failed
- Before the test
- Only if the test failed
! It is the clean-up.
```

## Common mistakes

- **Testing only the sunny day.** The empty file, the zero and the timeout are the interesting cases.
- **Tests that repeat the program.** `assert discount(6, a) == a - a // 10` contains the same mistake as the program. Write the number: `900`.
- **Too many mocks.** Then you test whether your mocks return what you told them.
- **Tests that write into real directories**, or worse, talk to the real system.

## In production

- **The pipeline runs all tests** for each change, on a clean machine, and refuses to merge if one is red. Only this makes tests really valuable.
- **Ansible roles, Terraform modules and Helm charts** are tested as well, often with pytest: start something in a container, look at the result, remove it.
- **After an incident**, one of the measures is always a test that would have shown the mistake.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | Comes with the language: `go test`, files `_test.go`. Tables of cases are a tradition there. There is no `assert`, you write `if got != want` |
| Rust | Also built in: `cargo test`. The tests often stand in the same file, and even the examples in the documentation are run |
| Java, JavaScript | JUnit, and Jest or Vitest. Same ideas, other names |

## Oral questions

1. *How do you choose test cases?* Strong answer: normal, limits, empty, forbidden, old bugs; different ones, not many. ([Which cases?](#which-cases))
2. *How do you test code that calls an API?* Strong answer: separate the decision, hand in the client, a fake; few real integration tests. ([Fakes](#time-network-chance-fakes))
3. *What does coverage tell you?* Strong answer: with certainty what was not run, nothing about the quality. ([Coverage](#coverage-what-was-never-run))
4. *What makes a test bad?* Strong answer: flaky, slow, dependent on others, on the inside, without a clear name. ([Good tests, bad tests](#good-tests-bad-tests))
5. *Unit tests or end-to-end tests?* Strong answer: both, many small ones, few large ones, with reasons. ([Mental model](#mental-model))

## Cheat sheet

| Task | How |
| --- | --- |
| Test | `def test_name(): assert f(1) == 2` |
| Table | `@pytest.mark.parametrize(("a", "b"), [(1, 2), (3, 4)])` |
| Error | `with pytest.raises(ValueError, match="text"):` |
| Decimal numbers | `== pytest.approx(0.3)` |
| Preparation | `@pytest.fixture`, `yield` for clean-up |
| Files | `tmp_path` |
| Environment, attributes | `monkeypatch.setenv(...)`, `monkeypatch.setattr(obj, "name", new)` |
| Printed text | `capsys.readouterr().out` |
| Common fixtures | `conftest.py` |
| Skip | `@pytest.mark.skip(reason="...")`, `skipif(condition, reason="...")` |
| Coverage | `pytest --cov=PACKAGE --cov-branch --cov-report=term-missing` |

## Primary sources

- [pytest documentation](https://docs.pytest.org/)
- [`unittest.mock`](https://docs.python.org/3/library/unittest.mock.html)
- [coverage.py](https://coverage.readthedocs.io/)

```next
Your programs now have a memory. What was right once stays right.
A test is red, and you have been staring at the function for twenty minutes. It is right. It must be right. And still, `total` is 7 too large. It would be nice if you could stop the time and look inside.
/programming/python/19-debugging/ | Debugging
```
