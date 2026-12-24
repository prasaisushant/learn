#!/usr/bin/env python3
"""Check vouchers of the lab 'Project: small service'. It needs fastapi, uvicorn and prometheus-client."""
import hashlib
import http.client
import json
import os
import pathlib
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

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
    sys.exit("usage: python3 check.py ~/python/vouchers   (the directory of the package)")
package = pathlib.Path(sys.argv[1]).resolve()
KEYS = ",".join(f"{name}:{hashlib.sha256(f'{name}-key'.encode()).hexdigest()}" for name in ("station", "harbour"))
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def free_port():
    with socket.socket() as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


class Service:
    """The service as a real process."""

    def __init__(self, path=None, keys=KEYS):
        self.path = path or pathlib.Path(tempfile.mkdtemp()) / "data" / "vouchers.db"
        self.path.parent.mkdir(exist_ok=True)
        self.port, self.keys = free_port(), keys
        self.start()

    def start(self):
        environment = {**os.environ, "VOUCHERS_DB": str(self.path), "VOUCHERS_KEYS": self.keys}
        self.process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", f"{package.name}.app:app", "--port", str(self.port), "--no-access-log"],
            cwd=package.parent, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        begin = time.monotonic()
        while self.process.poll() is None:
            try:
                if self.get("/health/ready")[0] == 200:
                    return
            except OSError:
                pass
            if time.monotonic() - begin > 20:
                break
            time.sleep(0.05)
        if self.keys == KEYS:
            raise AssertionError("the service does not start")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.process.kill()
        self.process.wait()

    def ask(self, method, path, body=None, key=None, till="station-key"):
        """Return (status, content)."""
        headers = {"Content-Type": "application/json"}
        if till:
            headers["Authorization"] = f"Bearer {till}"
        if key:
            headers["Idempotency-Key"] = key
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data, headers, method=method)
        try:
            with opener.open(request, timeout=15) as answer:
                status, text = answer.status, answer.read().decode()
        except urllib.error.HTTPError as error:
            status, text = error.code, error.read().decode()
        try:
            return status, json.loads(text)
        except ValueError:
            return status, text

    def get(self, path, **options):
        return self.ask("GET", path, **options)

    def issue(self, cents, key="issue-0001", **options):
        status, answer = self.ask("POST", "/vouchers", {"cents": cents}, key, **options)
        equal(status, 201, f"status for a new voucher ({answer})")
        return answer["code"]

    def redeem(self, code, cents, key, **options):
        return self.ask("POST", f"/vouchers/{code}/redemptions", {"cents": cents}, key, **options)


@check("issue, look up, redeem")
def _():
    with Service() as service:
        code = service.issue(5000)
        equal(service.get(f"/vouchers/{code}"), (200, {"code": code, "balance": 5000}), "a new voucher")
        equal(service.redeem(code, 1200, "pay-00001"), (201, {"code": code, "cents": 1200, "balance": 3800}), "redeemed")
        status, answer = service.redeem(code, 3801, "pay-00002")
        equal((status, answer["balance"]), (409, 3800), "one cent too much")
        equal(service.redeem(code, 3800, "pay-00003", till="harbour-key")[1]["balance"], 0, "everything")
        equal(service.redeem("NO-SUCH-CODE", 1, "pay-00004")[0], 404, "unknown code when redeeming")
        equal(service.get("/vouchers/NO-SUCH-CODE")[0], 404, "unknown code when looking up")
        codes = {service.issue(1, f"issue-1{number:03}") for number in range(20)}
        equal(len(codes), 20, "different codes")
        equal(min(map(len, codes)) >= 12, True, "a code has at least 12 characters")


@check("repeated requests get the old answer")
def _():
    with Service() as service:
        code = service.issue(5000)
        status, again = service.ask("POST", "/vouchers", {"cents": 5000}, "issue-0001")
        equal((status, again["code"]), (200, code), "issuing repeated")
        first = service.redeem(code, 1000, "pay-00001")[1]
        service.redeem(code, 1000, "pay-00002")
        equal(service.redeem(code, 1000, "pay-00001"), (200, first), "redeeming repeated")
        equal(service.redeem(code, 1001, "pay-00001")[0], 409, "the same key with another amount")
        other = service.issue(5000, "issue-0002")
        equal(service.redeem(other, 1000, "pay-00001")[0], 409, "the same key with another voucher")
        equal(service.redeem(code, 1000, "pay-00001", till="harbour-key")[0], 201, "the same key of another till")
        equal(service.get(f"/vouchers/{code}")[1]["balance"], 2000, "balance")


@check("wrong input: 422. Without a valid key: 401")
def _():
    with Service() as service:
        for body in ({}, {"cents": 0}, {"cents": -1}, {"cents": "12"}, {"cents": 2.5}, {"cents": 50001}, {"cents": 5, "x": 1}):
            equal(service.ask("POST", "/vouchers", body, "issue-0001")[0], 422, f"status for {body}")
        equal(service.ask("POST", "/vouchers", {"cents": 5})[0], 422, "without Idempotency-Key")
        code = service.issue(100)
        for till in (None, "wrong", "station-key2", KEYS.split(":")[1][:64]):
            equal(service.get(f"/vouchers/{code}", till=till)[0], 401, f"with the key {till!r}")
            equal(service.redeem(code, 1, "pay-00001", till=till)[0], 401, f"redeeming with the key {till!r}")


@check("60 redemptions at the same time: never below zero")
def _():
    with Service() as service:
        code = service.issue(10_000)
        with ThreadPoolExecutor(30) as pool:
            statuses = list(pool.map(lambda n: service.redeem(code, 700, f"pay-{n % 40:05}")[0], range(60)))
        equal(statuses.count(201), 14, f"redeemed (statuses: {sorted(set(statuses))})")
        equal(service.get(f"/vouchers/{code}")[1]["balance"], 200, "balance")


@check("killed ten times: nothing is lost, nothing booked twice")
def _():
    with Service() as service:
        code, done, dice = service.issue(50_000), 0, random.Random(52)
        kills, stop = 0, threading.Event()

        def killer():
            nonlocal kills
            while kills < 10 and not stop.wait(0.05 + dice.random() / 10):
                service.process.kill()
                service.process.wait()
                service.start()
                kills += 1

        thread = threading.Thread(target=killer)
        thread.start()
        begin = time.monotonic()
        while (thread.is_alive() or done < 200) and done < 5000:
            if time.monotonic() - begin > 90:
                stop.set()
                raise AssertionError("after 90 seconds, it is still not finished")
            try:
                status, _ = service.redeem(code, 3, f"pay-{done:05}")
            except (OSError, http.client.HTTPException):
                time.sleep(0.01)
                continue
            if status in (200, 201):
                done += 1
        thread.join()
        equal(service.get(f"/vouchers/{code}")[1]["balance"], 50_000 - 3 * done, f"balance after {done} redemptions")
        print(f"       (killed {kills} times, {done} redemptions)")


@check("SIGTERM: ends quickly, and everything is still there")
def _():
    with Service() as service:
        code = service.issue(700)
        service.process.terminate()
        service.process.wait(timeout=5)
        with Service(service.path) as again:
            equal(again.get(f"/vouchers/{code}")[1]["balance"], 700, "balance after a new start")


@check("health: ready without a database is 503, live stays 200")
def _():
    with Service() as service:
        equal((service.get("/health/live", till=None)[0], service.get("/health/ready", till=None)[0]), (200, 200), "at first")
        shutil.move(service.path.parent, service.path.parent.with_name("gone"))
        equal((service.get("/health/live")[0], service.get("/health/ready")[0]), (200, 503), "without the directory")


@check("metrics: counted by route, without any code")
def _():
    with Service() as service:
        code = service.issue(700)
        service.get(f"/vouchers/{code}")
        service.get("/vouchers/WRONG-CODE")
        service.get("/no/such/page")
        text = service.get("/metrics", till=None)[1]
        lines = [line for line in text.splitlines() if line.startswith("vouchers_requests_total{") and 'route="/vouchers/{code}"' in line]
        equal(sorted((line.split('status="')[1][:3], line.split()[-1]) for line in lines), [("200", "1.0"), ("404", "1.0")], "requests per status")
        equal([word for word in (code, "WRONG-CODE", "no/such", "station-key") if word in text], [], "what must not be readable")


@check("wrong settings: it does not start")
def _():
    for keys in ("", "station", "station:abc"):
        with Service(keys=keys) as service:
            equal(service.process.poll() not in (None, 0), True, f"it ends with an error for VOUCHERS_KEYS={keys!r}")


report()
