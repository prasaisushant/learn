#!/usr/bin/env python3
"""Check jobsystem of the lab 'Project: job system'. It needs only the standard library."""
import json
import pathlib
import random
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

results = []


def equal(got, wanted, what="result"):
    if got != wanted:
        raise AssertionError(f"{what}: expected {wanted!r}, got {got!r}")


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

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
    sys.exit("usage: python3 check.py ~/python/jobsystem   (the directory of the package)")
package = pathlib.Path(sys.argv[1]).resolve()


def free_port():
    with socket.socket() as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


class Line:
    """A connection to the server. One JSON object per line."""

    def __init__(self, port):
        self.socket = socket.create_connection(("127.0.0.1", port), timeout=15)
        self.file = self.socket.makefile("rwb")

    def send(self, text):
        self.file.write(text.encode() + b"\n")
        self.file.flush()

    def answer(self):
        line = self.file.readline()
        if not line:
            raise ConnectionError("the server has closed the connection")
        return json.loads(line)

    def ask(self, do, **values):
        self.send(json.dumps({"do": do, **values}))
        answer = self.answer()
        if "ok" not in answer:
            raise AssertionError(f"{do} {values}: {answer}")
        return answer["ok"]


class Server:
    def __init__(self, lease=30, max_attempts=5, base=1, directory=None):
        self.directory = pathlib.Path(directory or tempfile.mkdtemp())
        self.options = ["--lease", lease, "--max-attempts", max_attempts, "--base", base]
        self.port, self.parts = free_port(), []
        self.start()

    def command(self, *arguments):
        return [sys.executable, "-m", package.name, "--port", str(self.port), *map(str, arguments)]

    def spawn(self, *arguments):
        return subprocess.Popen(self.command(*arguments), cwd=package.parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def start(self, wait=True):
        self.process = self.spawn("serve", self.directory, *self.options)
        begin = time.monotonic()
        while wait and time.monotonic() - begin < 15:
            try:
                return Line(self.port).socket.close()
            except OSError:
                if self.process.poll() is not None:
                    break
                time.sleep(0.03)
        if wait:
            raise AssertionError("the server does not start")

    def kill(self):
        self.process.kill()
        self.process.wait()

    def line(self):
        return Line(self.port)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        for part in [*self.parts, self.process]:
            part.kill()
            part.wait()


@check("put and take: in order, a key only once, with a delay")
def _():
    with Server() as server:
        line = server.line()
        first = line.ask("put", kind="mail", data={"to": "ana ☕"}, key="a")
        second = line.ask("put", kind="mail", data=None, key="b")
        equal(line.ask("put", kind="mail", data={"to": "other"}, key="a"), first, "number for a known key")
        line.ask("put", kind="late", data=1, key="c", delay=0.6)
        job = line.ask("take", wait=0)
        equal(job, {"id": first, "attempt": 1, "kind": "mail", "data": {"to": "ana ☕"}, "key": "a"}, "first job")
        equal(line.ask("take", wait=0)["id"], second, "second job")
        equal(line.ask("take", wait=0), None, "a job with a delay, too early")
        begin = time.monotonic()
        equal(line.ask("take", wait=5)["kind"], "late", "a job with a delay, after waiting")
        equal(time.monotonic() - begin < 2, True, "take must not wait longer than necessary")
        equal(line.ask("status"), {"waiting": 0, "running": 3, "done": 0, "dead": 0}, "status")


@check("leases: expired, extended, and the dead man who comes back")
def _():
    with Server(lease=0.6) as server:
        line = server.line()
        id = line.ask("put", kind="x", data=0, key="a")
        old = line.ask("take", wait=0)
        for _ in range(4):
            time.sleep(0.3)
            equal(line.ask("extend", id=id, attempt=old["attempt"]), True, "extend")
        new = line.ask("take", wait=3)
        equal((new["id"], new["attempt"]), (id, 2), "taken again after the lease")
        for command, more in (("done", {}), ("fail", {"error": "x"}), ("extend", {})):
            equal(line.ask(command, id=id, attempt=1, **more), False, f"{command} with the old attempt")
        equal(line.ask("done", id=id, attempt=2), True, "done with the new attempt")
        equal(line.ask("done", id=id, attempt=2), True, "done repeated")
        equal(line.ask("done", id=99, attempt=1), False, "done for an unknown job")


@check("fail: a growing pause, then dead, then revived")
def _():
    with Server(max_attempts=3, base=0.3) as server:
        line = server.line()
        id = line.ask("put", kind="x", data=0, key="a")
        moments = []
        for attempt in (1, 2, 3):
            equal(line.ask("take", wait=5)["attempt"], attempt, "attempt")
            moments.append(time.monotonic())
            equal(line.ask("fail", id=id, attempt=attempt, error=f"no {attempt}"), True, "fail")
        gaps = [b - a for a, b in zip(moments, moments[1:])]
        equal(0.25 < gaps[0] < 0.55 and 0.55 < gaps[1] < 0.95, True, f"pauses of about 0.3 and 0.6 s, measured {gaps}")
        equal(line.ask("status")["dead"], 1, "dead")
        dead = line.ask("dead")
        equal((dead[0]["id"], dead[0]["error"]), (id, "no 3"), "list of the dead")
        equal(line.ask("revive", id=id), True, "revive")
        equal(line.ask("take", wait=1)["attempt"], 1, "attempt after revive")
        equal(line.ask("revive", id=id), False, "revive for a job that is not dead")


@check("wrong questions get an error, and the connection survives")
def _():
    with Server() as server:
        line = server.line()
        for text in ("hello", "[]", "{}", '{"do": "dance"}', '{"do": "put"}', '{"do": "put", "kind": 7}', '{"do": "done", "id": "1", "attempt": 1}'):
            line.send(text)
            equal(list(line.answer()), ["error"], f"answer to {text}")
        equal(line.ask("status")["waiting"], 0, "jobs afterwards")


@check("SIGKILL: everything that was confirmed is still there")
def _():
    with Server(max_attempts=1) as server:
        line = server.line()
        ids = [line.ask("put", kind="x", data=n, key=f"k{n}") for n in range(20)]
        second = server.spawn("serve", server.directory, *server.options)  # started twice by mistake
        try:
            equal(second.wait(10) != 0, True, "a second server on the same directory ends with an error")
        except subprocess.TimeoutExpired:
            second.kill()
            raise AssertionError("a second server runs on the same directory") from None
        ids += [line.ask("put", kind="x", data=n, key=f"k{n}") for n in range(20, 50)]
        for number in range(10):
            job = line.ask("take", wait=0)
            if number < 4:
                line.ask("done", id=job["id"], attempt=1)
            elif number < 6:
                line.ask("fail", id=job["id"], attempt=1, error="broken")
        for _ in range(3):
            server.kill()
            server.start()
        line = server.line()
        equal(line.ask("status"), {"waiting": 40, "running": 4, "done": 4, "dead": 2}, "status after three restarts")
        equal(line.ask("done", id=ids[8], attempt=1), True, "a worker finishes a job from before the restart")
        equal(line.ask("put", kind="x", data=0, key="k0"), ids[0], "the key of a finished job is still known")
        equal(line.ask("put", kind="x", data=0, key="new") > max(ids), True, "a new job has a new number")
        equal(line.ask("take", wait=0)["data"], 10, "the next job")


def journal(server):
    files = [path for path in server.directory.rglob("*") if path.is_file() and path.stat().st_size]
    equal(len(files), 1, "number of files with content in the directory")
    return files[0]


@check("a torn end is cut off, damage in the middle stops the start")
def _():
    with Server() as server:
        line = server.line()
        for number in range(20):
            line.ask("put", kind="x", data=f"job-{number:02}", key=f"k{number}")
        server.kill()
        path = journal(server)
        good = path.read_bytes()
        path.write_bytes(good + good[-60:-20])
        server.start()
        line = server.line()
        equal(line.ask("status")["waiting"], 20, "jobs after a torn end")
        line.ask("put", kind="x", data=0, key="after")
        server.kill()
        server.start()
        equal(server.line().ask("status")["waiting"], 21, "jobs after writing behind a torn end")
        server.kill()
        path = journal(server)
        path.write_bytes(path.read_bytes().replace(b"job-07", b"job-77"))
        server.start(wait=False)
        try:
            equal(server.process.wait(timeout=10) != 0, True, "exit code with a damaged line")
        except subprocess.TimeoutExpired:
            raise AssertionError("the server starts with a damaged journal") from None


@check("100 waiting workers get 100 different jobs at once")
def _():
    with Server() as server:
        lines = [server.line() for _ in range(100)]
        for line in lines:
            line.send(json.dumps({"do": "take", "wait": 10}))
        time.sleep(0.3)
        begin = time.monotonic()
        with ThreadPoolExecutor(20) as pool:
            list(pool.map(lambda n: server.line().ask("put", kind="x", data=n, key=f"k{n}"), range(100)))
        got = {line.answer()["ok"]["data"] for line in lines}
        equal(got, set(range(100)), "jobs")
        equal(time.monotonic() - begin < 5, True, f"took {time.monotonic() - begin:.1f} s")


TASKS = """
import sqlite3, time
from contextlib import closing
from {package}.worker import task

def write(sql, *values):
    with closing(sqlite3.connect({path!r}, timeout=20)) as db, db:
        db.execute(sql, values)

@task("book")
def book(data, key):
    write("INSERT INTO attempts VALUES (?)", key)
    time.sleep(data.get("sleep", 0))
    write("INSERT INTO effects VALUES (?, ?) ON CONFLICT DO NOTHING", key, data["n"])
"""


def room(server):
    """Create a tasks file, and a database for its effects. Return both paths."""
    path = pathlib.Path(tempfile.mkdtemp())
    with closing(sqlite3.connect(path / "effects.db")) as db, db:
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("CREATE TABLE attempts (key TEXT)")
        db.execute("CREATE TABLE effects (key TEXT PRIMARY KEY, n INTEGER)")
    (path / "tasks.py").write_text(TASKS.format(package=package.name, path=str(path / "effects.db")))
    return path / "tasks.py", path / "effects.db"


def query(database, sql):
    with closing(sqlite3.connect(database, timeout=20)) as db:
        return db.execute(sql).fetchall()


def wait_for(condition, seconds, what):
    begin = time.monotonic()
    while not condition():
        if time.monotonic() - begin > seconds:
            raise AssertionError(f"after {seconds} seconds: {what}")
        time.sleep(0.05)


@check("worker: extends long jobs, unknown kinds die, SIGTERM finishes the job")
def _():
    with Server(lease=0.8, max_attempts=2, base=0.05) as server:
        tasks, database = room(server)
        line = server.line()
        line.ask("put", kind="book", data={"n": 1, "sleep": 2.5}, key="long")
        line.ask("put", kind="unknown", data=None, key="u")
        server.parts = [server.spawn("worker", tasks, "--every", 0.2) for _ in range(2)]
        wait_for(lambda: line.ask("status")["done"] == 1, 15, "the long job is not done")
        equal(query(database, "SELECT count(*) FROM attempts"), [(1,)], "attempts for the long job")
        wait_for(lambda: line.ask("status")["dead"] == 1, 15, "the job of an unknown kind is not dead")
        line.ask("put", kind="book", data={"n": 2, "sleep": 1}, key="last")
        wait_for(lambda: line.ask("status")["running"] == 1, 10, "the last job is not running")
        for part in server.parts:
            part.send_signal(signal.SIGTERM)
        equal([part.wait(timeout=10) for part in server.parts], [0, 0], "exit codes after SIGTERM")
        equal(line.ask("status")["done"], 2, "done after SIGTERM")


@check("chaos: 300 jobs, four workers, everything is killed again and again")
def _():
    with Server(lease=1, max_attempts=100, base=0.05) as server:
        tasks, database = room(server)
        start = lambda: server.spawn("worker", tasks, "--every", 0.3)  # noqa: E731
        server.parts = [start() for _ in range(4)]
        dice, kills, stored, done, begin = random.Random(54), 0, 0, 0, time.monotonic()
        line, next_kill = server.line(), time.monotonic() + 0.3
        while done < 300:
            if time.monotonic() - begin > 100:
                raise AssertionError(f"after 100 seconds, only {done} of 300 jobs are done")
            if kills < 30 and time.monotonic() > next_kill:
                victim, next_kill = dice.randrange(5), time.monotonic() + 0.25
                kills += 1
                if victim == 4:
                    server.kill()
                    server.start()
                else:
                    server.parts[victim].kill()
                    server.parts[victim].wait()
                    server.parts[victim] = start()
            try:
                if stored < 300:
                    line.ask("put", kind="book", data={"n": stored, "sleep": 0.03}, key=f"order-{stored}")
                    stored += 1
                else:
                    done = line.ask("status")["done"]
                    time.sleep(0.05)
            except OSError:
                line = server.line()
        equal(query(database, "SELECT count(*), sum(n) FROM effects"), [(300, sum(range(300)))], "effects")
        attempts = query(database, "SELECT count(*) FROM attempts")[0][0]
        equal(attempts < 450, True, f"{attempts} attempts for 300 jobs")
        print(f"       ({kills} kills, {attempts} attempts, every effect exactly once)")


report()
