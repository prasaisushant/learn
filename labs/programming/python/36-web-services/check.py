#!/usr/bin/env python3
"""Check service.py of the lab 'Web services'. It needs fastapi, uvicorn and httpx2."""
import contextlib
import importlib.util
import pathlib
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx2
from fastapi.testclient import TestClient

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
    sys.exit("usage: python3 check.py ~/python/service.py")
program = pathlib.Path(sys.argv[1]).resolve()
service = load_module(program)


@contextlib.contextmanager
def client():
    """A client that also runs the start and the end of the application."""
    with TestClient(service.app) as connection:
        yield connection


def status(response, wanted, what):
    equal(response.status_code, wanted, f"status of {what}")
    return response.json() if response.content else None


@check("health: live and ready")
def _():
    with client() as web:
        equal(status(web.get("/health/live"), 200, "live"), {"status": "ok"})
        equal(status(web.get("/health/ready"), 200, "ready"), {"status": "ok"})
        service.app.state.ready = False
        status(web.get("/health/ready"), 503, "ready, when app.state.ready is False")
        status(web.get("/health/live"), 200, "live, when app.state.ready is False")
    equal(service.app.state.ready, False, "app.state.ready after the end")


@check("orders: create and read")
def _():
    with client() as web:
        first = status(web.post("/orders", json={"table": 4, "item": "coffee"}), 201, "the first order")
        equal(first, {"id": first.get("id"), "table": 4, "item": "coffee", "amount": 1})
        equal(first["id"], 1, "id of the first order")
        second = status(web.post("/orders", json={"table": 5, "item": "cake", "amount": 20}), 201, "the second order")
        equal(second["id"], 2, "id of the second order")
        equal(status(web.get("/orders/2"), 200, "reading it"), second)
        status(web.get("/orders/999"), 404, "an unknown order")


@check("orders: nonsense is refused with 422")
def _():
    good = {"table": 4, "item": "coffee", "amount": 1}
    with client() as web:
        for change in ({"table": 0}, {"table": 41}, {"item": ""}, {"item": "x" * 51}, {"amount": 0}, {"amount": 21}):
            status(web.post("/orders", json=good | change), 422, f"an order with {change}")
        status(web.post("/orders", json={}), 422, "an empty order")


@check("orders: list with table and limit")
def _():
    with client() as web:
        for _ in range(25):
            web.post("/orders", json={"table": 33, "item": "tea"})
        web.post("/orders", json={"table": 34, "item": "tea"})
        equal(len(web.get("/orders").json()), 20, "length without a limit")
        equal(len(web.get("/orders?table=33&limit=100").json()), 25, "orders of table 33")
        equal([order["table"] for order in web.get("/orders?table=34").json()], [34], "orders of table 34")
        equal(len(web.get("/orders?table=33&limit=3").json()), 3, "length with limit=3")
        for limit in (0, 101):
            status(web.get(f"/orders?limit={limit}"), 422, f"limit={limit}")


@check("Idempotency-Key")
def _():
    order = {"table": 7, "item": "soup"}
    key = {"Idempotency-Key": "k1"}
    with client() as web:
        first = status(web.post("/orders", json=order, headers=key), 201, "the first attempt")
        again = status(web.post("/orders", json=order, headers=key), 200, "the second attempt")
        equal(again, first, "answer to the second attempt")
        status(web.post("/orders", json=order | {"item": "cake"}, headers=key), 409, "the same key, other content")
        other = status(web.post("/orders", json=order, headers={"Idempotency-Key": "k2"}), 201, "another key")
        equal(other["id"] != first["id"], True, "another key makes a new order")
        equal(len(web.get("/orders?table=7").json()), 2, "orders of table 7")


@check("X-Request-ID on every answer")
def _():
    with client() as web:
        equal(web.get("/health/live", headers={"X-Request-ID": "abc"}).headers.get("x-request-id"), "abc")
        equal(web.get("/orders/999", headers={"X-Request-ID": "def"}).headers.get("x-request-id"), "def")
        made = [web.get("/health/live").headers.get("x-request-id") for _ in range(2)]
        if not all(made) or made[0] == made[1]:
            raise AssertionError(f"expected two new numbers, got {made}")


with socket.socket() as finder:
    finder.bind(("127.0.0.1", 0))
    port = finder.getsockname()[1]
url = f"http://127.0.0.1:{port}"
server = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", f"{program.stem}:app", "--port", str(port), "--log-level", "error"],
    cwd=program.parent,
)
for _ in range(100):
    try:
        httpx2.get(url + "/health/live", timeout=5)
        break
    except httpx2.TransportError:
        time.sleep(0.1)

with ThreadPoolExecutor(10) as pool:

    def reports(number):
        return [pool.submit(httpx2.get, url + "/report", timeout=30) for _ in range(number)]

    @check("report: ten at the same time")
    def _():
        start = time.perf_counter()
        for answer in reports(10):
            equal(sorted(status(answer.result(), 200, "the report")), ["orders"], "fields of the report")
        seconds = time.perf_counter() - start
        if seconds > 3:
            raise AssertionError(f"ten reports took {seconds:.1f} seconds")

    @check("health check during a report")
    def _():
        running = reports(3)
        time.sleep(0.3)
        start = time.perf_counter()
        httpx2.get(url + "/health/live", timeout=30)
        seconds = time.perf_counter() - start
        for answer in running:
            answer.result()
        if seconds > 0.5:
            raise AssertionError(f"live answered after {seconds:.1f} seconds")

    @check("SIGTERM during a report: it still arrives")
    def _():
        running = reports(3)
        time.sleep(0.3)
        server.terminate()
        for answer in running:
            status(answer.result(), 200, "the report")
        server.wait(10)

if server.poll() is None:
    server.kill()
report()
