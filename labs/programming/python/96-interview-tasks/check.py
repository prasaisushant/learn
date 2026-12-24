#!/usr/bin/env python3
"""Check your solutions: python3 check.py ~/python/tasks [number ...]"""

import asyncio
import importlib.util
import os
import pathlib
import pickle
import random
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter

CHECKS = {}


def equal(got, wanted, what="result"):
    if got != wanted:
        raise AssertionError(f"{what}: expected {str(wanted)[:200]}, got {str(got)[:200]}")


def error_of(function, *arguments):
    """Return the exception that the call raises, or None."""
    try:
        function(*arguments)
    except Exception as error:
        return error


def is_error(got, kind, what):
    if not isinstance(got, kind):
        raise AssertionError(f"{what}: expected {kind.__name__}, got {got!r}")


def task(function):
    CHECKS[int(function.__name__[1:])] = function
    return function


@task
def t1(m):
    lines = ["10.0.0.2 GET /\n", "10.0.0.1 GET /\n", "\n", "   \n", "10.0.0.2 x\n", "  10.0.0.3\n", "10.0.0.1 y\n"]
    equal(m.top(lines, 2), [("10.0.0.1", 2), ("10.0.0.2", 2)], "same number, then the alphabet")
    equal(m.top(lines, 99), [("10.0.0.1", 2), ("10.0.0.2", 2), ("10.0.0.3", 1)], "n larger than the number of addresses")
    equal((m.top([], 3), m.top(lines, 0)), ([], []), "no lines, and n = 0")
    peak = memory_of(lambda: m.top((f"10.0.0.{number % 7} GET /menu/{number:0100}\n" for number in range(100_000)), 3))
    equal(peak < 2_000_000, True, f"needs {peak / 1e6:.0f} MB, does it keep all the lines?")


def memory_of(function):
    import tracemalloc
    tracemalloc.start()
    try:
        function()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


@task
def t2(m):
    m.add_order("tea", 240)
    equal(m.add_order("cake", 380), [{"name": "cake", "price": 380}], "a second list")
    mine = []
    equal(m.add_order("tea", 1, mine) is mine, True, "a list that is handed over is used, even if it is empty")
    orders = [{"name": name, "price": price} for name, price in (("a", 0), ("b", 0), ("c", 5), ("d", 0))]
    equal([order["name"] for order in m.remove_free(orders)], ["c"], "remove_free")
    equal(len(orders), 1, "the list itself has been changed")
    equal(m.read_prices(["tea;2.40", "", "cake;1.15\n", "water;0.29", "  \n", "wine;4.35"]), {"tea": 240, "cake": 115, "water": 29, "wine": 435}, "read_prices")
    for line in ("juice", "juice;two", "a;b;3"):
        error = error_of(m.read_prices, ["tea;2.40", line])
        is_error(error, ValueError, f"line {line!r}")
        equal(line in str(error), True, f"the line {line!r} is in the message")


@task
def t3(m):
    equal(m.most_guests([]), (0, None), "nobody")
    equal(m.most_guests([(10, 30), (30, 50)]), (1, 10), "one leaves, one comes")
    equal(m.most_guests([(10, 60), (20, 30), (25, 40), (50, 55)]), (3, 25), "three at the same time")
    equal(m.most_guests([(5, 9), (1, 3), (1, 2), (6, 8)]), (2, 1), "reached twice: the first time counts")
    chance = random.Random(4)
    for _ in range(200):
        visits = [(begin, begin + chance.randint(1, 9)) for begin in (chance.randint(0, 30) for _ in range(chance.randint(1, 12)))]
        there = [sum(came <= minute < left for came, left in visits) for minute in range(50)]
        equal(m.most_guests(list(visits)), (max(there), there.index(max(there))), f"visits {visits}")
    begin = time.perf_counter()
    m.most_guests([(chance.randint(0, 10**9), 2 * 10**9) for _ in range(200_000)])
    equal(time.perf_counter() - begin < 5, True, "200,000 visits within 5 seconds")


@task
def t4(m):
    lock, now, most = threading.Lock(), 0, 0

    def ask(server):
        nonlocal now, most
        with lock:
            now += 1
            most = max(most, now)
        time.sleep(0.05 if server != "s1" else 0.15)
        with lock:
            now -= 1
        if server == "s3":
            raise OSError("broken")
        return server.upper()

    servers = [f"s{number}" for number in range(12)]
    begin = time.monotonic()
    got = m.ask_all(ask, servers, 4, 10)
    took = time.monotonic() - begin
    equal(list(got), servers, "order")
    equal((got["s0"], got["s1"]), ("S0", "S1"), "results")
    is_error(got["s3"], OSError, "result of a server with an error")
    equal(most, 4, "at the same time")
    equal(took < 0.5, True, f"it took {took:.2f} s, one after another it would be 0.7 s")
    equal(m.ask_all(ask, [], 4, 10), {}, "no servers")
    started = []

    def slow(server):
        started.append(server)
        time.sleep(0.05 if server == "s0" else 1.5)
        return "ok"

    begin = time.monotonic()
    got = m.ask_all(slow, servers, 2, 0.4)
    equal(time.monotonic() - begin < 0.9, True, f"with timeout=0.4, it took {time.monotonic() - begin:.1f} s")
    equal(got["s0"], "ok", "the one that was finished")
    equal([type(got[server]) for server in servers[1:]], [TimeoutError] * 11, "all others")
    time.sleep(1.5)
    equal(len(started) <= 4, True, f"after the timeout, new ones were started ({len(started)} in total)")


@task
def t5(m):
    stored, now, most, lock = {}, 0, 0, threading.Lock()

    def fetch(name):
        nonlocal now, most
        with lock:
            now += 1
            most = max(most, now)
        time.sleep(0.1)
        with lock:
            now -= 1
        if name.endswith("7"):
            raise OSError("not there")
        return name.upper()

    async def store(name, data):
        await asyncio.sleep(0.01)
        stored[name] = data

    async def run():
        ticks = 0

        async def heart():
            nonlocal ticks
            while True:
                await asyncio.sleep(0.01)
                ticks += 1

        beat = asyncio.create_task(heart())
        names = [f"n{number}" for number in range(20)]
        begin = time.monotonic()
        failed = await m.copy_all(names, fetch, store, 5)
        took = time.monotonic() - begin
        equal(failed, ["n17", "n7"], "failed names")
        equal(len(stored), 18, "stored names when copy_all returns")
        equal(most, 5, "at the same time")
        equal(took < 1.2, True, f"it took {took:.1f} s, about 0.5 s is possible")
        equal(ticks > took * 30, True, f"the event loop was blocked: {ticks} ticks in {took:.1f} s")
        stored.clear()
        job = asyncio.create_task(m.copy_all([f"x{number}" for number in range(60)], fetch, store, 5))
        await asyncio.sleep(0.15)
        job.cancel()
        try:
            await asyncio.wait_for(job, 2)
        except asyncio.CancelledError:
            pass
        else:
            raise AssertionError("cancelling has been swallowed")
        await asyncio.sleep(0.3)
        equal(len(stored) <= 10, True, f"after cancelling, it continued, and stored {len(stored)}")
        beat.cancel()

        class Stop(BaseException):
            """Like CancelledError, this is not an error of one name."""

        async def stop(name, data):
            raise Stop

        try:
            answer = await m.copy_all(["a"], fetch, stop, 5)
        except BaseException as error:
            equal(isinstance(error, (Stop, BaseExceptionGroup)), True, f"what comes out is {error!r}")
        else:
            raise AssertionError(f"an exception that is no Exception has been swallowed, copy_all returned {answer}")

    asyncio.run(run())


@task
def t6(m):
    pauses, calls = [], 0

    def make(fail, times, error=OSError, **more):
        nonlocal calls
        calls = 0
        pauses.clear()

        @m.retry(times, on=(OSError, KeyError), sleep=pauses.append, **more)
        def work(a, *, b):
            """The help."""
            nonlocal calls
            calls += 1
            if calls <= fail:
                raise error(f"attempt {calls}")
            return a + b
        return work

    work = make(2, 5)
    equal((work(1, b=2), calls, len(pauses)), (3, 3, 2), "result, calls and pauses")
    equal((work.__name__, work.__doc__), ("work", "The help."), "name and documentation")
    error = error_of(lambda: make(9, 4)(1, b=2))
    is_error(error, OSError, "after the last attempt")
    equal((str(error), calls, len(pauses)), ("attempt 4", 4, 3), "last error, calls, pauses (none after the last attempt)")
    is_error(error_of(lambda: make(1, 4, ValueError)(1, b=2)), ValueError, "another exception")
    equal((calls, pauses), (1, []), "calls and pauses with another exception")
    seen = [[] for _ in range(6)]
    for _ in range(300):
        error_of(lambda: make(99, 7, pause=1, longest=10)(1, b=2))
        for number, pause in enumerate(pauses):
            seen[number].append(pause)
    for some, top in zip(seen, (1, 2, 4, 8, 10, 10), strict=True):
        equal(0 <= min(some) < top * 0.2 and top * 0.8 < max(some) <= top, True, f"pauses between 0 and {top}, found {min(some):.2f} to {max(some):.2f}")
    one = m.retry(2, on=OSError, pause=0.001)(lambda: 1 / 1)
    equal(one(), 1.0, "one class for `on`, and the real time.sleep")


@task
def t7(m):
    path = pathlib.Path(tempfile.mkdtemp()) / "log"

    def last(data, n):
        path.write_bytes(data)
        return m.last_lines(path, n)

    equal(last(b"a\nb\nc\n", 2), ["b", "c"], "the simple case")
    equal(last(b"a\nb\nc", 2), ["b", "c"], "without a line break at the end")
    equal(last(b"a\nb\n", 9), ["a", "b"], "fewer lines than wanted")
    equal((last(b"", 3), last(b"a\n", 0)), ([], []), "an empty file, and n = 0")
    equal(last(b"\n\n\n", 2), ["", ""], "empty lines")
    equal(last("é☕\n".encode() + b"\xff!\n", 2), ["é☕", "\ufffd!"], "UTF-8, and a broken character")
    chance = random.Random(1)
    for size in (1, 100, 4095, 4096, 8193, 70_000):
        lines = ["é☕x" * chance.randint(0, size // 4) for _ in range(30)]
        equal(last("\n".join(lines).encode() + b"\n", 20) == lines[-20:], True, f"lines with up to {size} characters")
    with open(path, "wb") as file:
        file.seek(30_000_000_000)  # a file with a hole: it does not need this space on the disk
        file.write(b"\nyesterday\ntoday\n")
    begin = time.perf_counter()
    equal(m.last_lines(path, 2), ["yesterday", "today"], "30 GB")
    equal(time.perf_counter() - begin < 1, True, "30 GB within a second")


@task
def t8(m):
    chance = random.Random(2)
    guests = [(number, f"guest {number}") for number in chance.sample(range(10_000), 3000)]
    orders = [(chance.choice(guests)[0] if chance.random() < 0.9 else -1, chance.randint(0, 900)) for _ in range(5000)]
    blocked = [number for number, _ in chance.sample(guests, 500)]

    def simple(orders, guests, blocked):
        some = Counter(guest for guest, _ in orders)
        return "".join(f"{name};{some[number]};{sum(cents for guest, cents in orders if guest == number)}\n"
                       for number, name in guests if some[number] and number not in blocked)

    small = orders[:300], guests[:100], blocked
    equal(m.report(*small), simple(*small), "a small report")
    equal(m.report([(1, 0)], [(1, "a"), (2, "b")], []), "a;1;0\n", "an order with 0 cents counts")
    many = [(chance.choice(guests)[0], 5) for _ in range(100_000)]
    begin = time.perf_counter()
    m.report(many, guests, blocked)
    took = time.perf_counter() - begin
    equal(took < 0.5, True, f"100,000 orders took {took:.1f} s, 0.05 s is possible")


@task
def t9(m):
    now, calls = 0.0, Counter()

    def load(key):
        calls[key] += 1
        if key == "slow":
            time.sleep(0.4)
        else:
            time.sleep(0.05)
        if key == "bad" and calls[key] == 1:
            raise OSError("not today")
        return f"{key}{calls[key]}"

    cache = m.Cache(load, keep=10, clock=lambda: now)

    def together(*keys):
        got = [None] * len(keys)
        gate = threading.Barrier(len(keys))

        def one(place, key):
            gate.wait()
            try:
                got[place] = cache.get(key)
            except Exception as error:
                got[place] = error

        threads = [threading.Thread(target=one, args=pair, daemon=True) for pair in enumerate(keys)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(3)
        equal(any(thread.is_alive() for thread in threads), False, "somebody waits forever")
        return got

    equal(together(*["tea"] * 10), ["tea1"] * 10, "ten at the same time")
    now = 9.9
    equal((cache.get("tea"), calls["tea"]), ("tea1", 1), "after 9.9 s")
    now = 10.1
    equal(together(*["tea"] * 10), ["tea2"] * 10, "after 10.1 s, loaded once more, and only once")
    other = threading.Thread(target=cache.get, args=("slow",), daemon=True)
    other.start()
    time.sleep(0.05)
    begin = time.monotonic()
    cache.get("cake")
    equal(time.monotonic() - begin < 0.25, True, "a slow key holds up another one")
    other.join()
    got = together(*["bad"] * 5)
    equal([type(one) for one in got], [OSError] * 5, "all get the error")
    equal(calls["bad"], 1, "calls with an error")
    equal(cache.get("bad"), "bad2", "the error is not remembered")


@task
def t10(m):
    base = pathlib.Path(tempfile.mkdtemp())
    connection = sqlite3.connect(":memory:")
    connection.executescript("CREATE TABLE guests (number INTEGER, name TEXT); INSERT INTO guests VALUES (1,'Mira'),(2,'O''Brien'),(3,'Mira')")
    equal(m.find_guest(connection, "Mira"), [1, 3], "find_guest")
    equal((m.find_guest(connection, "O'Brien"), m.find_guest(connection, "x' OR '1'='1")), ([2], []), "find_guest with quotation marks")
    menus = base / "menus"
    (menus / "old").mkdir(parents=True)
    (base / "menus-secret").mkdir()
    for path in (menus / "monday.txt", menus / "old" / "1.txt", base / "secret.txt", base / "menus-secret" / "x.txt"):
        path.write_text(path.name)
    (menus / "way-out").symlink_to(base / "secret.txt")
    equal((m.read_menu(menus, "monday.txt"), m.read_menu(str(menus), "old/1.txt")), ("monday.txt", "1.txt"), "read_menu")
    for name in ("../secret.txt", str(base / "secret.txt"), "old/../../secret.txt", "../menus-secret/x.txt", "way-out"):
        is_error(error_of(m.read_menu, menus, name), ValueError, f"read_menu {name!r}")
    for name in ("two words", "a;touch HACKED;", "-l", "$(touch HACKED)"):
        path = base / name
        path.write_text("1\n2\n")
        old = os.getcwd()
        os.chdir(base)
        try:
            equal((m.count_lines(path), m.count_lines(name)), (2, 2), f"count_lines {name!r}")
        finally:
            os.chdir(old)
    equal((base / "HACKED").exists(), False, "a foreign command was executed")
    basket = {"tea": 2, "é": 1}
    cookie = m.save_basket(basket)
    equal((type(cookie), m.load_basket(cookie)), (bytes, basket), "the basket")

    class Evil:
        def __reduce__(self):
            return os.system, (f"touch {base}/PICKLE",)

    for bad in (pickle.dumps(Evil()), b"", b"\xff\xfe", b"[1, 2]", b'{"tea": "many"}', b'{"tea": -5}', b"7", b"[" * 200_000):
        is_error(error_of(m.load_basket, bad), ValueError, f"load_basket {bad[:20]!r}")
    equal((base / "PICKLE").exists(), False, "the cookie has executed a command")
    equal([m.is_admin(*pair) for pair in (("a", "a"), ("b", "a"), (None, None), ("", ""), (None, "a"), ("é", "a"))], [True] + [False] * 5, "is_admin")
    equal("compare_digest" in pathlib.Path(m.__file__).read_text(), True, "a comparison that always takes the same time")


@task
def t11(m):
    equal(m.waves({"shop": ["db", "cache"], "cache": ["db"]}), [["db"], ["cache"], ["shop"]], "the example")
    equal(m.waves({}), [], "nothing")
    equal(m.waves({"c": [], "a": [], "b": ["a"], "d": ["a", "a"]}), [["a", "c"], ["b", "d"]], "sorted waves, and something named twice")
    many = [f"n{number}" for number in range(12)]
    equal(m.waves({name: ["a"] for name in many}), [["a"], sorted(many)], "twelve in one wave, sorted")
    error = error_of(m.waves, {"0x": ["a"], "a": ["b"], "b": ["c"], "c": ["a"]})
    is_error(error, m.Circle, "a circle, and somebody outside who needs it")
    equal((len(error.path), "0x" in error.path), (4, False), f"the path {error.path} contains only the circle")
    needs = {"x": ["a"], "a": ["b"], "b": ["c"], "c": ["a"], "y": []}
    error = error_of(m.waves, needs)
    is_error(error, m.Circle, "a circle")
    path = error.path
    equal(len(path) == 4 and path[0] == path[-1] and all(two in needs[one] for one, two in zip(path, path[1:], strict=False)), True, f"the path {path} is a circle")
    is_error(error_of(m.waves, {"a": ["a"]}), m.Circle, "it needs itself")
    before = {"a": ["b"]}
    m.waves(before)
    equal(before, {"a": ["b"]}, "the argument after the call")
    begin = time.perf_counter()
    equal(len(m.waves({str(number): [str(number + 1)] for number in range(100_000)})), 100_001, "100,000 in a row")
    equal(time.perf_counter() - begin < 5, True, "100,000 in a row within 5 seconds")


@task
def t12(m):
    path = pathlib.Path(tempfile.mkdtemp()) / "store"
    strange = "a\nb\t\"☕\0"
    one = m.Store(path)
    equal(one.get("tea"), None, "an unknown key")
    for number in range(50):
        one.set("tea", str(number))
    one.set(strange, strange)
    one.set("gone", "x")
    one.set("gone", None)
    one.close()
    one = m.Store(path)
    equal((one.get("tea"), one.get(strange), one.get("gone")), ("49", strange, None), "after opening again")
    one.close()
    whole = path.read_bytes()
    first = path.with_name("first")
    two = m.Store(first)
    two.set("a", "1")
    size = first.stat().st_size
    two.set("b", "2")
    two.close()
    data = first.read_bytes()
    for cut in range(size, len(data)):
        first.write_bytes(data[:cut])
        two = m.Store(first)
        equal((two.get("a"), two.get("b")), ("1", None), f"half an entry ({cut - size} bytes of it)")
        two.set("c", "3")
        two.close()
        two = m.Store(first)
        equal((two.get("a"), two.get("c")), ("1", "3"), "writing after half an entry, and opening again")
        two.close()
    broken = bytearray(whole)
    broken[len(broken) // 2] ^= 1
    path.write_bytes(broken)
    is_error(error_of(m.Store, path), ValueError, "damage in the middle")
    path.write_bytes(whole)
    one = m.Store(path)
    one.compact()
    equal(path.stat().st_size < len(whole) / 5, True, "size after compact")
    one.set("new", "1")
    one.close()
    one = m.Store(path)
    equal((one.get("tea"), one.get("new"), one.get("gone")), ("49", "1", None), "after compact, and another set")
    one.close()
    equal("replace" in pathlib.Path(m.__file__).read_text(), True, "compact exchanges the file in one step")
    real, calls = os.fsync, []

    def counting(number):
        calls.append(number)
        return real(number)

    one = m.Store(path)
    os.fsync = counting
    if hasattr(m, "fsync"):  # from os import fsync
        m.fsync = counting
    try:
        one.set("tea", "50")
    finally:
        os.fsync = real
    one.close()
    equal(len(calls) >= 1, True, "set calls os.fsync before it returns")
    code = ("import importlib.util as u, sys\ns = u.spec_from_file_location('m', sys.argv[1]); m = u.module_from_spec(s); s.loader.exec_module(m)\n"
            "store = m.Store(sys.argv[2])\nnumber = int(store.get('n') or 0)\nprint(number, flush=True)\n"
            "while True:\n    number += 1\n    store.set('n', str(number))\n    print(number, flush=True)\n    if number % 7 == 0: store.compact()\n")
    crash, last = path.with_name("crash"), 0
    for number in range(12):
        child = subprocess.Popen([sys.executable, "-c", code, m.__file__, str(crash)], stdout=subprocess.PIPE, text=True)
        first_line = child.stdout.readline()
        equal(first_line != "" and int(first_line) in (last, last + 1), True, f"after kill -9 number {number}: confirmed was {last}, found {first_line!r}")
        time.sleep(0.02 + number * 0.007)
        child.send_signal(signal.SIGKILL)
        rest = child.communicate()[0]
        lines = [line for line in (first_line + rest).splitlines(keepends=True) if line.endswith("\n")]
        last = int(lines[-1])


def main():
    if len(sys.argv) < 2 or not pathlib.Path(sys.argv[1]).is_dir():
        sys.exit("usage: python3 check.py ~/python/tasks [number ...]")
    numbers = [int(number) for number in sys.argv[2:]] or sorted(CHECKS)
    good = 0
    for number in numbers:
        try:
            spec = importlib.util.spec_from_file_location(f"t{number:02}", pathlib.Path(sys.argv[1]).resolve() / f"t{number:02}.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            CHECKS[number](module)
            print(f"ok     task {number}")
            good += 1
        except AssertionError as error:
            print(f"WRONG  task {number}\n       {error}")
        except Exception as error:
            print(f"WRONG  task {number}\n       unexpected {type(error).__name__}: {error}")
    print(f"{good} of {len(numbers)} correct")
    sys.stdout.flush()
    os._exit(good != len(numbers))  # do not wait for threads that never end


main()
