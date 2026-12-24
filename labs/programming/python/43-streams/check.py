#!/usr/bin/env python3
"""Check stream.py of the lab 'Events and streams'. It needs only the standard library."""
import importlib.util
import pathlib
import random
import subprocess
import sys
import tempfile
import time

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

def add_up(db, event):
    """The work of the reader in the last check: a total per guest."""
    db.execute("INSERT INTO totals VALUES (?, ?, 1) ON CONFLICT (guest) "
               "DO UPDATE SET cents = cents + excluded.cents, count = count + 1", (event["guest"], event["cents"]))


if len(sys.argv) == 5 and sys.argv[1] == "--reader":
    # A reader of the last check: works until it is killed.
    module = load_module(sys.argv[2])
    reader = module.Reader(module.Log(sys.argv[3]), sys.argv[4], "totals")

    def slowly(db, event):
        add_up(db, event)
        time.sleep(0.002)

    while True:
        reader.catch_up(slowly)
        time.sleep(0.01)

if len(sys.argv) != 2:
    sys.exit("usage: python3 check.py ~/python/stream.py")
program = pathlib.Path(sys.argv[1]).resolve()
module = load_module(program)
work = tempfile.TemporaryDirectory()


def fresh():
    return pathlib.Path(tempfile.mkdtemp(dir=work.name))


def everything(log, partition):
    return [event for _, _, event in log.read(partition)]


@check("append and read")
def _():
    log = module.Log(fresh() / "new" / "log", partitions=1)
    events = [{"guest": "ana", "text": "two lines\nand é"}, [1, 2.5, None], "tea"]
    places = [log.append("ana", event) for event in events]
    equal([partition for partition, _ in places], [0, 0, 0], "partitions")
    read = list(log.read(0))
    equal([event for _, _, event in read], events, "events")
    equal([offset for offset, _, _ in read], [offset for _, offset in places], "offsets")
    equal([following for _, following, _ in read], [read[1][0], read[2][0], log.end(0)], "next offsets")


@check("read from an offset, and with a limit")
def _():
    log = module.Log(fresh(), partitions=1)
    for number in range(10):
        log.append("x", number)
    read = list(log.read(0))
    equal([event for _, _, event in log.read(0, read[7][0])], [7, 8, 9], "from the eighth on")
    equal([event for _, _, event in log.read(0, read[2][1], limit=2)], [3, 4], "two after the third")
    equal(list(log.read(0, log.end(0))), [], "at the end")
    equal(list(log.read(0, limit=0)), [], "limit=0")


@check("the same key, the same partition, also after a restart")
def _():
    log = module.Log(fresh(), partitions=8)
    keys = [f"guest-{number}" for number in range(40)]
    first = {key: log.append(key, key)[0] for key in keys}
    equal({key: log.append(key, key)[0] for key in keys}, first, "second time")
    if len(set(first.values())) < 5:
        raise AssertionError(f"40 keys only use the partitions {sorted(set(first.values()))} of 8")
    code = (f"import sys; sys.path.insert(0, {str(program.parent)!r}); import {program.stem} as module; "
            f"log = module.Log({str(fresh())!r}, partitions=8); "
            f"print([log.append(key, 0)[0] for key in {keys!r}])")
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    equal(run.stdout.strip(), str(list(first.values())), "in a new process")


@check("the log survives closing, and a power failure in the middle of a line")
def _():
    directory = fresh()
    log = module.Log(directory, partitions=1)
    for number in range(5):
        log.append("x", {"number": number})
    end = log.end(0)
    log.append("x", {"number": 5})
    file = next(path for path in directory.rglob("*") if path.is_file())
    with open(file, "r+b") as damaged:
        damaged.truncate(log.end(0) - 4)
    log = module.Log(directory, partitions=1)
    equal(log.end(0), end, "end after the repair")
    log.append("x", {"number": 6})
    equal([event["number"] for event in everything(log, 0)], [0, 1, 2, 3, 4, 6])

    # Opening the log while somebody else is writing must not cut off anything.
    code = (f"import sys; sys.path.insert(0, {str(program.parent)!r}); import {program.stem} as module\n"
            f"log = module.Log({str(directory)!r}, partitions=1)\n"
            "for number in range(1500): log.append('x', {'number': 100 + number})")
    writer = subprocess.Popen([sys.executable, "-c", code])
    while writer.poll() is None:
        module.Log(directory, partitions=1)
    equal(writer.returncode, 0, "exit code of a writer")
    equal(len(everything(module.Log(directory, partitions=1), 0)), 1506, "events after others have opened the log during writing")


@check("a changed byte is noticed")
def _():
    directory = fresh()
    log = module.Log(directory, partitions=1)
    _, first = log.append("x", {"cents": 100})
    _, second = log.append("x", {"cents": 200})
    file = next(path for path in directory.rglob("*") if path.is_file())
    content = file.read_bytes()
    place = content.index(b"200")
    file.write_bytes(content[:place] + b"900" + content[place + 3:])
    equal([event for _, _, event in log.read(0)], [{"cents": 100}], "what is read")


@check("damage in the middle is not cut off")
def _():
    directory = fresh()
    log = module.Log(directory, partitions=1)
    for number in range(5):
        log.append("x", {"cents": 100 + number})
    file = next(path for path in directory.rglob("*") if path.is_file())
    content = file.read_bytes().replace(b"101", b"901")
    file.write_bytes(content)
    raises(ValueError, module.Log, directory, 1)
    equal(file.read_bytes(), content, "the file after opening")


@check("Reader: every event once, then only new ones")
def _():
    directory = fresh()
    log = module.Log(directory / "log")
    seen = []
    reader = module.Reader(log, directory / "a.db", "a")
    for number in range(20):
        log.append(f"guest-{number % 5}", {"number": number})
    equal(reader.catch_up(lambda db, event: seen.append(event["number"])), 20, "number of events")
    equal(sorted(seen), list(range(20)))
    for guest in range(5):
        own = [number for number in seen if number % 5 == guest]
        equal(own, sorted(own), f"order for guest-{guest}")
    again = module.Reader(log, directory / "a.db", "a")
    equal(again.catch_up(lambda db, event: seen.append(event)), 0, "after a restart")
    log.append("guest-1", {"number": 20})
    equal(again.catch_up(lambda db, event: None), 1, "one new event")


@check("Reader: an error leaves no trace")
def _():
    directory = fresh()
    log = module.Log(directory / "log", partitions=1)
    for number in range(5):
        log.append("x", number)
    reader = module.Reader(log, directory / "a.db", "a")
    reader.db.execute("CREATE TABLE seen (number INTEGER)")
    reader.db.commit()
    broken = True

    def handle(db, number):
        db.execute("INSERT INTO seen VALUES (?)", (number,))
        if number == 3 and broken:
            raise KeyError("amount")

    def seen():
        return [row[0] for row in reader.db.execute("SELECT number FROM seen ORDER BY rowid")]

    for _ in range(2):
        raises(KeyError, reader.catch_up, handle)
        equal(seen(), [0, 1, 2], "effects after the error")
    broken = False
    equal((reader.catch_up(handle), seen()), (2, [0, 1, 2, 3, 4]), "after the repair")


@check("lag, rewind, and independent readers")
def _():
    directory = fresh()
    log = module.Log(directory / "log")
    a, b = (module.Reader(log, directory / "both.db", name) for name in "ab")
    for number in range(10):
        log.append(f"guest-{number}", number)
    size = sum(log.end(partition) for partition in range(4))
    equal((a.lag(), b.lag()), (size, size), "lag at the beginning")
    a.catch_up(lambda db, event: None)
    equal((a.lag(), b.lag()), (0, size), "lag after a has read")
    b.catch_up(lambda db, event: None)
    a.rewind()
    equal((a.lag(), b.lag()), (size, 0), "lag after a.rewind()")
    equal(a.catch_up(lambda db, event: None), 10, "reading again")


@check("a reader is killed again and again: the totals are right")
def _():
    directory = fresh()
    log = module.Log(directory / "log")
    dice = random.Random(43)
    wanted = {}
    for _ in range(1500):
        guest, cents = f"guest-{dice.randrange(9)}", dice.randrange(1, 900)
        log.append(guest, {"guest": guest, "cents": cents})
        total, count = wanted.get(guest, (0, 0))
        wanted[guest] = total + cents, count + 1
    database = directory / "totals.db"
    watcher = module.Reader(log, database, "totals")
    watcher.db.execute("CREATE TABLE totals (guest TEXT PRIMARY KEY, cents INTEGER, count INTEGER)")
    watcher.db.commit()

    def start():
        return subprocess.Popen([sys.executable, __file__, "--reader", program, directory / "log", database])

    reader, kills, begin = start(), 0, time.monotonic()
    try:
        while watcher.lag():
            if time.monotonic() - begin > 60:
                raise AssertionError(f"after 60 seconds, the lag is still {watcher.lag()} bytes")
            time.sleep(0.2 + dice.random() / 5)
            if kills < 8:
                reader.kill()
                reader.wait()
                reader = start()
                kills += 1
    finally:
        reader.kill()
        reader.wait()
    got = {guest: (cents, count) for guest, cents, count in watcher.db.execute("SELECT * FROM totals")}
    equal(got, wanted, "totals")
    print(f"       (reader killed {kills} times, 1500 events counted exactly once)")


report()
