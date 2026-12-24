#!/usr/bin/env python3
"""Check lookout of the lab 'Project: monitoring system'. It needs Linux."""
import importlib
import itertools
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

results = []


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

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
    sys.exit("usage: python3 check.py ~/python/lookout   (the directory of the package)")
package = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(package.parent))
store_module, rules_module, alarms_module = (importlib.import_module(f"{package.name}.{name}") for name in ("store", "rules", "alarms"))
Store, Judge, Dispatcher = store_module.Store, rules_module.Judge, alarms_module.Dispatcher

BEGIN = 1_800_000_000.0
RULES = """
[[rule]]
name = "full"
metric = "disk"
above = 90
clear = 80
for = "2m"
level = "wake"
hint = "clean up"

[[rule]]
name = "few guests"
metric = "guests"
below = 5
for = "0s"
level = "tell"

[[rule]]
name = "silent"
silent = "3m"
level = "wake"
"""


def new_directory():
    return pathlib.Path(tempfile.mkdtemp())


def judge(*hosts, store=None, state=None, now=BEGIN):
    hosts, rules, _ = rules_module.load(f"hosts = {json.dumps(hosts)}\n{RULES}")
    store = store or Store(new_directory())
    return Judge(hosts, rules, store, now, state), store


@check("store: finds exactly the right values, over several days and after a restart")
def _():
    directory = new_directory()
    store = Store(directory)
    all_points = [(BEGIN + number * 977.5, number / 3) for number in range(600)]  # almost 7 days
    for when, value in all_points:
        equal(store.add("web1", "cpu", when, value, when), True, "add")
    for one in (store, Store(directory)):
        for start, end in ((0, 1), (0, 2e9), (100, 101), (977.5, 1955), (86_400, 200_000), (-1e5, 0), (6e5, 9e5)):
            wanted = [point for point in all_points if BEGIN + start <= point[0] <= BEGIN + end]
            equal(list(map(tuple, one.points("web1", "cpu", BEGIN + start, min(BEGIN + end, BEGIN + 1e6)))) == wanted, True, f"points from {start} to {end}")
        equal(one.last("web1", "cpu", BEGIN + 5000, 1000), (BEGIN + 4887.5, 5 / 3), "last value in the past")
        equal(one.last("web1", "cpu", BEGIN + 1e6, 1000), None, "a value that is too old")
        equal(one.last("web9", "cpu", BEGIN, 1000), None, "a server that does not exist")


@check("store: half an entry, repetitions, wrong clocks, and cleaning up")
def _():
    directory = new_directory()
    store = Store(directory, keep_days=3)
    for number in range(10):
        store.add("web1", "cpu", BEGIN + number, number, BEGIN + number)
    file = next(path for path in directory.rglob("*") if path.is_file())
    with open(file, "ab") as target:
        target.write(b"\1\2\3\4\5")
    store = Store(directory, keep_days=3)
    equal([store.add("web1", "cpu", BEGIN + number, 77, BEGIN + 20) for number in (3, 9, 10)], [False, False, True], "add again")
    equal([value for _, value in store.points("web1", "cpu", BEGIN, BEGIN + 99)], [*map(float, range(10)), 77.0], "values")
    for arguments in ((BEGIN + 9e6, 1), (BEGIN + 11, float("nan")), (BEGIN + 11, float("inf"))):
        raises(ValueError, store.add, "web1", "cpu", *arguments, BEGIN + 20)
    for name in ("../x", "", "a/b", ".", "..", "a" * 300, "x\n"):
        raises(ValueError, store.add, name, "cpu", BEGIN + 11, 1, BEGIN + 20)
    later = BEGIN + 5 * 86_400
    store.add("web1", "cpu", later, 5, later)
    store.clean(later)
    equal(len(store.points("web1", "cpu", BEGIN, later)), 1, "values after cleaning")


@check("rules: duration, second limit, and below")
def _():
    one, store = judge("db1")

    def fires(second, disk, guests=50):
        store.add("db1", "disk", BEGIN + second, disk, BEGIN + second)
        store.add("db1", "guests", BEGIN + second, guests, BEGIN + second)
        return sorted(entry["rule"] for entry in one.step(BEGIN + second).values())

    equal(fires(0, 95), [], "at once")
    equal(fires(60, 85), [], "in between it was good")
    equal(fires(70, 95), [], "the time begins again")
    equal(fires(180, 95), [], "after 110 s")
    equal(fires(190, 95), ["full"], "after 120 s")
    equal(fires(200, 85), ["full"], "85 is still above clear")
    equal(fires(210, 80, 4), ["few guests"], "at clear, it is over")
    equal(fires(220, 85, 5), [], "85 is below the limit")


@check("rules: silent servers, missing values, and wrong settings")
def _():
    one, store = judge("web1", "never")
    names = lambda second: sorted(f"{entry['rule']} {entry['host']}" for entry in one.step(BEGIN + second).values())  # noqa: E731
    for second in range(0, 200, 10):
        store.add("web1", "disk", BEGIN + second, 95, BEGIN + second)
        got = names(second)
    equal(got, ["full web1", "silent never"], "after 190 s")
    equal(names(900), ["full web1", "silent never", "silent web1"], "silence does not make a disk empty")
    again, _ = judge("web1", "never", store=store, now=BEGIN + 9000)
    equal(list(again.step(BEGIN + 9001)), [], "right after a break of the monitoring itself")
    again, _ = judge("web1", "never", store=store, now=BEGIN + 9000, state=json.loads(json.dumps(one.state)))
    for second in (9001, 9100, 9300):
        equal("silent on web1" in again.step(BEGIN + second), True, f"it was silent before our restart, and still is ({second})")
    store.add("web1", "disk", BEGIN + 9310, 50, BEGIN + 9310)
    equal("silent on web1" in again.step(BEGIN + 9311), False, "a sign of life ends it")
    good = 'hosts = ["a"]\n[[rule]]\nname = "x"\nmetric = "m"\nabove = 5\nlevel = "wake"\n'
    rules_module.load(good)
    for old, new in (('"wake"', '"loud"'), ("above = 5", "clear = 3"), ("above = 5", "above = 5\nclear = 6"), ("above", "abov"),
                     ('metric = "m"', ""), ("above = 5", 'above = 5\nfor = "5 minutes"'), ('hosts = ["a"]', ""), ("[[rule]]", "[[rule]")):
        raises(rules_module.RuleError, rules_module.load, good.replace(old, new))


def alarm(host, level="wake", fired=BEGIN, rule="full"):
    return {f"{rule} on {host}": {"rule": rule, "host": host, "level": level, "hint": "clean up", "since": fired, "fired": fired, "firing": True, "value": 95.0}}


@check("dispatcher: one message for many, none for nothing")
def _():
    sent = []
    one = Dispatcher(lambda level, text: sent.append((level, text)) or True, wait=30, repeat=3600)
    firing = alarm("web1") | alarm("web2", fired=BEGIN + 20) | alarm("web3", level="tell")
    one.step(BEGIN + 10, firing)
    equal(sent, [], "messages after 10 s")
    one.step(BEGIN + 30, firing)
    equal(sorted(level for level, _ in sent), ["tell", "wake"], "messages after 30 s")
    text = dict(sent)["wake"]
    equal([word in text for word in ("web1", "web2", "web3", "full", "clean up")], [True, True, False, True, True], "words in the message")
    for second in range(40, 3600, 10):
        one.step(BEGIN + second, firing)
    equal(len(sent), 2, "messages within the first hour")
    one.step(BEGIN + 3640, firing)
    equal(len(sent), 4, "after an hour, it is repeated")
    one.step(BEGIN + 3650, alarm("web2"))
    one.step(BEGIN + 3660, {})
    equal([level for level, _ in sent[4:]].count("wake"), 2, "two messages that something is over")
    short = alarm("web9", fired=BEGIN + 5000)
    one.step(BEGIN + 5010, short)
    one.step(BEGIN + 5020, {})
    one.step(BEGIN + 5100, {})
    equal([text for _, text in sent if "web9" in text], [], "messages about something that was over before anybody knew")


@check("dispatcher: failed sending, restart, and silence")
def _():
    sent, works = [], False

    def send(level, text):
        if works:
            sent.append(text)
        return works

    one = Dispatcher(send, wait=0, repeat=3600)
    for second in range(0, 100, 10):
        one.step(BEGIN + second, alarm("db1"))
    equal(one.told, {}, "nothing has been told")
    works = True
    one.step(BEGIN + 100, alarm("db1"))
    equal(len(sent), 1, "messages as soon as it works")
    one = Dispatcher(send, wait=0, repeat=3600, told=json.loads(json.dumps(one.told)),
                     quiet=[{"host": "web1", "until": BEGIN + 500, "reason": "maintenance"}])
    both = alarm("db1") | alarm("web1")
    one.step(BEGIN + 110, both)
    equal(len(sent), 1, "after a restart, and during a silence")
    one.step(BEGIN + 501, both)
    equal((len(sent), "web1" in sent[-1]), (2, True), "after the silence")
    works = False
    one.step(BEGIN + 510, {})
    works = True
    one.step(BEGIN + 520, {})
    equal((len(sent), "db1" in sent[-1] and "web1" in sent[-1]), (3, True), "the end is not lost either")


class System:
    """A real server, with commands that write into files."""

    def __init__(self, hosts=("web1", "web2")):
        self.path = new_directory()
        with socket.socket() as one:
            one.bind(("127.0.0.1", 0))
            self.port = one.getsockname()[1]
        words = "\n".join(f'{name} = ["sh", "-c", "cat >> {self.path}/{name}"]' for name in ("wake", "tell", "alive"))
        rules = RULES.replace('"3m"', '"4s"').replace('"2m"', '"1s"')
        (self.path / "config.toml").write_text(f"hosts = {json.dumps(hosts)}\n[notify]\n{words}\n{rules}")
        self.running = []
        self.start()

    def run(self, *arguments):
        process = subprocess.Popen([sys.executable, "-m", package.name, *arguments], cwd=package.parent, stderr=open(self.path / "log", "ab"),
                                   env={**os.environ, "LOOKOUT_TOKEN": "tea"})
        self.running.append(process)
        return process

    def start(self):
        self.server = self.run("server", str(self.path / "config.toml"), "--data", str(self.path / "data"), "--port", str(self.port), "--every", "0.2", "--wait", "0")
        end = time.monotonic() + 15
        while self.ask("/alarms")[0] != 200:
            if time.monotonic() > end:
                raise AssertionError(f"the server does not start: {(self.path / 'log').read_text()[-300:]}")
            time.sleep(0.05)

    def ask(self, path, data=None, token="tea"):
        """Return (status, answer)."""
        body = data if data is None or isinstance(data, bytes) else json.dumps(data).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", body, {"Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(request, timeout=10) as answer:
                text = answer.read()
                return answer.status, json.loads(text) if answer.headers.get_content_type() == "application/json" else text.decode()
        except urllib.error.HTTPError as error:
            return error.code, None
        except OSError:
            return 0, None

    def text(self, name):
        path = self.path / name
        return path.read_text() if path.exists() else ""

    def push(self, host, metric, value):
        return self.ask("/push", {"host": host, "points": [[metric, time.time(), value]]})

    def __enter__(self):
        return self

    def __exit__(self, *_):
        for process in self.running:
            process.kill()
            process.wait()


@check("server: wrong requests are refused, and nothing leaves the directory")
def _():
    with System() as system:
        equal(system.push("web1", "disk", 40), (200, {"new": 1}), "a good request")
        good = {"host": "web1", "points": [["disk", time.time(), 1]]}
        equal(system.ask("/push", good, token="coffee")[0], 401, "wrong token")
        equal(system.ask("/silence", {"host": "web1", "seconds": 60, "reason": "x"}, token="")[0], 401, "silence without a token")
        for data in (b"{", b"[]", b"7", {"host": "web1"}, {"host": "web7", "points": []}, {"host": "web1", "points": [["disk", 1]]},
                     {"host": "web1", "points": [["../../x", time.time(), 1]]}, {"host": "web1", "points": [["disk", time.time() + 1e6, 1]]},
                     {"host": "web1", "points": [["disk", "soon", 1]]}, {"host": "web1", "points": [[7, time.time(), 1]]}):
            equal(system.ask("/push", data)[0], 400, f"status for {str(data)[:60]}")
        equal(system.ask("/nothing")[0], 404, "unknown address")
        day = f"{int(time.time() // 86_400):06}"
        (system.path / "secret").mkdir()
        (system.path / "secret" / day).write_bytes(store_module.POINT.pack(time.time(), 1234.5) if hasattr(store_module, "POINT") else bytes(16))
        code, answer = system.ask("/points?host=..%2F..&metric=secret&seconds=60")
        equal((code, answer), (400, None), "/points with host=../.. reads a file outside the data directory")
        for query in ("host=web1", "host=web1&metric=disk&seconds=x", "host=web1&metric=disk&seconds=nan"):
            equal(system.ask(f"/points?{query}")[0], 400, f"/points?{query}")
        equal(len(system.ask("/points?host=web1&metric=disk&seconds=1e300")[1]), 1, "a very long time")
        code, page = system.ask("/")
        equal((code, "web1" in page, "disk" in page), (200, True, True), "the page for people")


@check("server: alarm, silence, sign of life, and kill -9 in between")
def _():
    with System() as system:
        def feed(seconds, disk):
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                system.push("web1", "disk", disk)
                system.push("web2", "disk", 99)
                time.sleep(0.1)

        equal(system.ask("/silence", {"host": "web2", "seconds": 600, "reason": "maintenance"})[0], 200, "silence")
        feed(2.5, 95)
        equal((system.text("wake").count("web1"), system.text("wake").count("web2")), (1, 0), "names in the messages")
        equal(system.text("alive") != "", True, "sign of life")
        equal(system.ask("/health")[0], 200, "/health")
        system.server.kill()
        system.server.wait()
        time.sleep(0.5)
        system.start()
        feed(2.5, 95)
        equal((system.text("wake").count("web1"), system.text("wake").count("web2")), (1, 0), "names in the messages after the restart")
        feed(1, 20)
        equal(system.text("wake").count("web1"), 2, "names after the end")
        system.server.terminate()
        equal(system.server.wait(10), 0, "exit code after SIGTERM")


@check("agent: measures, and hands in later what the server has missed")
def _():
    with System(("web1",)) as system:
        system.run("agent", "--server", f"http://127.0.0.1:{system.port}", "--name", "web1", "--every", "0.2")
        time.sleep(2)
        system.server.kill()
        system.server.wait()
        time.sleep(2.5)
        system.start()
        time.sleep(2)
        for metric, top in (("cpu_percent", 100), ("memory_percent", 100), ("disk_percent", 100)):
            points = system.ask(f"/points?host=web1&metric={metric}&seconds=60")[1]
            equal(len(points) > 15, True, f"{metric}: only {len(points)} values")
            equal(all(0 <= value <= top for _, value in points), True, f"{metric}: all between 0 and {top}")
            gap = max(two[0] - one[0] for one, two in itertools.pairwise(points))
            equal(gap < 1.2, True, f"{metric}: gap of {gap:.1f} s, although the agent was running")


report()
