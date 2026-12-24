#!/usr/bin/env python3
"""Check cluster.py of the lab 'Several machines'. It needs only the standard library."""
import importlib.util
import pathlib
import random
import sqlite3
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

if len(sys.argv) != 2:
    sys.exit("usage: python3 check.py ~/python/cluster.py")
module = load_module(sys.argv[1])


class Time:
    """A clock that only moves when the check says so."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def locks(*names, seconds=10):
    clock, db = Time(), sqlite3.connect(":memory:")
    return clock, [module.LeaseLock(db, "report", name, seconds, clock) for name in names]


@check("LeaseLock: one owner, extending, taking over with a new token")
def _():
    clock, (a, b) = locks("A", "B")
    first = a.acquire()
    equal(isinstance(first, int), True, "the token is a number")
    equal(b.acquire(), None, "B while A has it")
    clock.now += 8
    equal(a.acquire(), first, "token after extending")
    clock.now += 8
    equal(b.acquire(), None, "B, 8 seconds after the extension")
    clock.now += 2
    second = b.acquire()
    equal(second is not None and second > first, True, "B gets a higher token after the end")
    equal(a.acquire(), None, "A, which was too late")


@check("LeaseLock: release opens early, but only the own lock")
def _():
    clock, (a, b, c) = locks("A", "B", "C")
    first = a.acquire()
    b.release()
    equal(b.acquire(), None, "B after releasing a lock that belongs to A")
    a.release()
    second = b.acquire()
    equal(second is not None and second > first, True, "B gets a higher token after release")
    b.release()
    third = b.acquire()
    equal(third is not None and third > second, True, "the same owner after release gets a higher token")
    clock.now += 11
    a.release()
    fourth = c.acquire()
    equal(fourth is not None and fourth > third, True, "C gets a higher token after the end")


class Line:
    """The way to the lock. It can be slow, or cut."""

    def __init__(self, lock, clock):
        self.lock, self.clock, self.intact, self.delay = lock, clock, True, 0

    def acquire(self):
        if not self.intact:
            self.clock.now += self.delay
            raise ConnectionError("cut")
        token = self.lock.acquire()
        self.clock.now += self.delay
        return token


@check("Elector: stops in time when the cable is cut or slow")
def _():
    clock, (a, b) = locks("A", "B", seconds=15)
    line = Line(a, clock)
    one, two = (module.Elector(lock, 15, 2, clock) for lock in (line, b))
    equal(one.leading, False, "leading before the first tick")
    line.delay = 4
    one.tick()
    two.tick()
    equal((one.leading, two.leading), (True, False), "after the first tick")
    line.intact, line.delay = False, 0
    clock.now = 1012.5
    one.tick()
    equal(one.leading, True, "12.5 seconds after the question, cable cut")
    clock.now = 1013.5
    equal(one.leading, False, "13.5 seconds after the question (the answer took 4 seconds)")
    clock.now = 1015
    two.tick()
    equal((one.leading, two.leading), (False, True), "after the lease has run out")
    line.intact = True
    one.tick()
    equal((one.leading, two.leading), (False, True), "A is back")


@check("two electors in 300 random worlds: never two leaders")
def _():
    dice = random.Random(44)
    seconds_led = 0
    for world in range(300):
        clock, pair = locks("A", "B", seconds=15)
        lines = [Line(lock, clock) for lock in pair]
        electors = [module.Elector(line, 15, 2, clock) for line in lines]
        for _ in range(60):
            clock.now += dice.random() * 3
            number = dice.randrange(2)
            lines[number].intact = dice.random() < 0.6
            lines[number].delay = dice.choice([0, 0, 1, 4])
            electors[number].tick()
            leading = [one.leading for one in electors]
            if all(leading):
                raise AssertionError(f"two leaders in world {world}")
            seconds_led += any(leading)
    if seconds_led < 6000:
        raise AssertionError("there is hardly ever a leader at all")


@check("Replica: ignores old versions, and can be down")
def _():
    replica = module.Replica()
    equal(replica.read("x"), (0, None), "unknown key")
    replica.write("x", 2, "new")
    replica.write("x", 1, "old")
    replica.write("x", 2, "also 2")
    equal(replica.read("x"), (2, "new"), "after an old and an equal version")
    replica.up = False
    raises(ConnectionError, replica.read, "x")
    raises(ConnectionError, replica.write, "x", 3, "y")


def store(n=3, w=2, r=2):
    replicas = [module.Replica() for _ in range(n)]
    return replicas, module.QuorumStore(replicas, w, r)


@check("QuorumStore: one of three may be missing, two may not")
def _():
    replicas, quorum = store()
    equal(quorum.get("x"), None, "unknown key")
    replicas[0].up = False
    quorum.put("x", "one")
    replicas[0].up, replicas[1].up = True, False
    equal(quorum.get("x"), "one", "a different copy is missing when reading")
    replicas[2].up = False
    raises(module.NoQuorum, quorum.get, "x")
    raises(module.NoQuorum, quorum.put, "x", "two")
    replicas, quorum = store(w=3, r=1)
    replicas[0].up = False
    raises(module.NoQuorum, quorum.put, "x", "one")


@check("QuorumStore: reading brings copies up to date")
def _():
    replicas, quorum = store()
    quorum.put("x", "one")
    replicas[2].up = False
    quorum.put("x", "two")
    replicas[2].up = True
    equal(replicas[2].read("x")[1], "one", "copy 3 before reading")
    equal(quorum.get("x"), "two", "get")
    equal(len({replica.read("x") for replica in replicas}), 1, "number of different states after reading")


@check("QuorumStore: 2000 random steps, each read sees the last write")
def _():
    dice = random.Random(7)
    replicas, quorum = store(5, 3, 3)
    truth = {}
    for number in range(2000):
        for replica in replicas:
            replica.up = True
        for replica in dice.sample(replicas, dice.randrange(3)):
            replica.up = False
        key = dice.choice("abc")
        if dice.random() < 0.5:
            quorum.put(key, number)
            truth[key] = number
        else:
            equal(quorum.get(key), truth.get(key), f"step {number}, key {key}")


@check("rendezvous and owners: even, stable, few moves")
def _():
    nodes = ["a", "b", "c", "d"]
    keys = [f"guest-{number}" for number in range(4000)]
    before = {key: module.rendezvous(key, nodes) for key in keys}
    for node in nodes:
        part = list(before.values()).count(node)
        equal(800 < part < 1200, True, f"{node} has {part} of 4000 keys, about 1000")
    equal([module.rendezvous(key, nodes[::-1]) for key in keys], list(before.values()), "other order of the nodes")
    for key in keys:
        after = module.rendezvous(key, [*nodes, "e"])
        if after not in (before[key], "e"):
            raise AssertionError(f"{key} moves from {before[key]} to {after}, although only e is new")
        three = module.owners(key, nodes, 3)
        equal((len(set(three)), three[0]), (3, before[key]), "number of owners, and the first one")
        rest = [node for node in nodes if node != three[0]]
        equal(module.rendezvous(key, rest), three[1], "who takes over when the first one fails")


report()
