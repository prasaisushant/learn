#!/usr/bin/env python3
"""Check jobs.py of the lab 'A job queue, step by step'. It needs only the standard library."""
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
if len(sys.argv) == 5 and sys.argv[1] == "--worker":
    # A worker of the last check: takes jobs, writes each effect down, until it is killed.
    module = load_module(sys.argv[2])
    queue = module.Jobs(sys.argv[3], lease=0.6, max_attempts=1000, base=0.01)
    while True:
        job = queue.take()
        if job is None:
            time.sleep(0.02)
            continue
        time.sleep(0.02)
        with open(sys.argv[4], "a") as effects:
            effects.write(f"{job.data['number']}\n")
        queue.finish(job)

if len(sys.argv) != 2:
    sys.exit("usage: python3 check.py ~/python/jobs.py")
program = pathlib.Path(sys.argv[1]).resolve()
module = load_module(program)
work = tempfile.TemporaryDirectory()


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


def make(**options):
    clock = Clock()
    path = pathlib.Path(tempfile.mkdtemp(dir=work.name)) / "jobs.db"
    return module.Jobs(path, clock=clock, **options), clock, path


@check("add, take, finish")
def _():
    jobs, _, _ = make()
    equal(jobs.take(), None, "take from an empty queue")
    first = jobs.add("mail", {"to": "ana", "copies": [1, 2]})
    second = jobs.add("mail", {"to": "ben"})
    job = jobs.take()
    equal((job.id, job.attempt, job.kind, job.data), (first, 1, "mail", {"to": "ana", "copies": [1, 2]}))
    equal(jobs.take().id, second, "the second job")
    equal(jobs.take(), None, "both are taken")
    equal((jobs.finish(job), jobs.finish(job)), (True, False), "finishing twice")


@check("jobs survive a restart of the program")
def _():
    jobs, clock, path = make()
    jobs.add("mail", {"to": "ana"})
    jobs.add("mail", {"to": "ben"})
    jobs.take()
    again = module.Jobs(path, clock=clock)
    equal((again.take().data, again.take()), ({"to": "ben"}, None))


@check("lease: a job of a dead worker comes back")
def _():
    jobs, clock, _ = make(lease=30)
    jobs.add("mail", {})
    jobs.take()
    clock.now += 29
    equal(jobs.take(), None, "after 29 seconds")
    clock.now += 1
    job = jobs.take()
    equal(job and job.attempt, 2, "attempt after 30 seconds")


@check("a late worker is refused")
def _():
    jobs, clock, _ = make(lease=30)
    jobs.add("mail", {})
    late = jobs.take()
    clock.now += 60
    new = jobs.take()
    equal((jobs.finish(late), jobs.fail(late, "x"), jobs.extend(late)), (False, False, False), "late worker")
    equal(jobs.stats()["running"], 1, "still running")
    equal(jobs.finish(new), True, "the right worker")


@check("extend: a living worker keeps its job")
def _():
    jobs, clock, _ = make(lease=30)
    jobs.add("mail", {})
    job = jobs.take()
    for _ in range(5):
        clock.now += 20
        equal(jobs.extend(job), True)
        equal(jobs.take(), None, "for somebody else")
    clock.now += 31
    equal(jobs.extend(job), True, "expired, but nobody else has taken it")
    equal(jobs.finish(job), True)


@check("fail: growing pauses, then dead")
def _():
    jobs, clock, _ = make(max_attempts=3, base=60)
    id = jobs.add("mail", {"to": "x"})
    for pause in (60, 120):
        equal(jobs.fail(jobs.take(), "no address"), True)
        clock.now += pause - 1
        equal(jobs.take(), None, f"one second before the pause of {pause} s ends")
        clock.now += 1
    equal(jobs.dead(), [], "dead after two attempts")
    jobs.fail(jobs.take(), ValueError("still no address"))
    clock.now += 10_000
    equal(jobs.take(), None, "a dead job")
    equal([tuple(row) for row in jobs.dead()], [(id, "mail", {"to": "x"}, "still no address")])


@check("a job that crashes every worker becomes dead, and can be revived")
def _():
    jobs, clock, _ = make(max_attempts=3, lease=30)
    id = jobs.add("bomb", {})
    jobs.add("mail", {})
    taken = []
    for _ in range(9):
        job = jobs.take()
        taken.append(job and job.id)
        if job and job.kind == "mail":
            jobs.finish(job)
        clock.now += 31
    equal(taken.count(id), 3, "how often the bomb was handed out")
    equal([row[0] for row in jobs.dead()], [id], "dead jobs")
    jobs.revive(id)
    job = jobs.take()
    equal((job.id, job.attempt, jobs.dead()), (id, 1, []), "after revive")


@check("key and delay")
def _():
    jobs, clock, _ = make()
    first = jobs.add("report", {"day": 1}, key="report-1")
    equal(jobs.add("report", {"day": 1}, key="report-1"), first, "the same key")
    jobs.finish(jobs.take())
    equal(jobs.add("report", {"day": 1}, key="report-1"), first, "the same key after finishing")
    equal(jobs.take(), None, "nothing new")
    jobs.add("mail", {"n": 1}, delay=60)
    jobs.add("mail", {"n": 2})
    equal(jobs.take().data, {"n": 2}, "the one without a delay")
    equal(jobs.take(), None, "before the delay is over")
    clock.now += 60
    equal(jobs.take().data, {"n": 1}, "after the delay")


@check("stats")
def _():
    jobs, _, _ = make(max_attempts=1)
    equal(jobs.stats(), {"waiting": 0, "running": 0, "done": 0, "dead": 0})
    for number in range(6):
        jobs.add("mail", {"n": number})
    jobs.finish(jobs.take())
    jobs.fail(jobs.take(), "x")
    jobs.take()
    equal(jobs.stats(), {"waiting": 3, "running": 1, "done": 1, "dead": 1})


@check("four workers, killed again and again: no job is lost")
def _():
    path = pathlib.Path(work.name) / "storm.db"
    effects = pathlib.Path(work.name) / "effects.txt"
    effects.touch()
    jobs = module.Jobs(path)
    for number in range(500):
        jobs.add("count", {"number": number})

    def start():
        return subprocess.Popen([sys.executable, __file__, "--worker", program, path, effects])

    workers = [start() for _ in range(4)]
    dice = random.Random(42)
    killed, begin = 0, time.monotonic()
    try:
        while jobs.stats()["done"] < 500:
            if time.monotonic() - begin > 60:
                raise AssertionError(f"after 60 seconds: {jobs.stats()}")
            time.sleep(0.25)
            if killed < 12:
                place = dice.randrange(4)
                workers[place].kill()
                workers[place].wait()
                workers[place] = start()
                killed += 1
    finally:
        for worker in workers:
            worker.kill()
            worker.wait()
    numbers = [int(line) for line in effects.read_text().split()]
    equal(sorted(set(numbers)), list(range(500)), "jobs that were done")
    print(f"       ({killed} workers killed, {len(numbers)} times worked for 500 jobs)")


report()
