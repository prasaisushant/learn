#!/usr/bin/env python3
"""Check client.py of the lab 'HTTP and APIs'. It needs httpx."""
import importlib.util
import pathlib
import random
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


if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: python3 check.py YOUR_PROGRAM.py")
if importlib.util.find_spec("httpx") is None:
    sys.exit(f"{sys.executable} has no httpx. Use the Python of the environment in which you installed it.")

# The pauses may contain chance. For the check, chance always takes the largest value.
random.uniform = lambda low, high: high
random.random = lambda: 0.999

program = load_module(sys.argv[1])


import itertools
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

KEY = "s3cr3t-key"


class BadShop(ThreadingHTTPServer):
    """A shop that follows a plan of faults: one entry per request.

    An entry is None (work normally), a status code, (code, Retry-After),
    "drop" (close without an answer) or "lost" (do the work, then close without an answer).
    """

    daemon_threads = True

    def __init__(self, plan):
        super().__init__(("127.0.0.1", 0), Handler)
        self.plan = itertools.chain(plan, itertools.repeat(None))
        self.requests = []
        self.orders = {}
        self.sleeps = []

    def handle_error(self, request, address):
        pass


class Handler(BaseHTTPRequestHandler):
    def finish_with(self, code, data, headers=None):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def handle_one(self):
        shop = self.server
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        shop.requests.append((self.command, self.path))
        fault = next(shop.plan)
        if fault == "drop":
            return
        if isinstance(fault, int):
            self.finish_with(fault, {"error": "fault"})
            return
        if isinstance(fault, tuple):
            self.finish_with(fault[0], {"error": "slow down"}, {"Retry-After": str(fault[1])})
            return
        if self.headers.get("Authorization") != f"Bearer {KEY}":
            self.finish_with(401, {"error": "a valid key is needed"})
            return
        if self.command == "GET":
            page = int(parse_qs(urlsplit(self.path).query).get("page", ["1"])[0])
            orders = [{"id": page * 10 + n, "item": "tea", "cups": n} for n in range(3)]
            self.finish_with(200, {"orders": orders, "next": f"/orders?page={page + 1}" if page < 3 else None})
            return
        key = self.headers.get("Idempotency-Key") or f"none-{len(shop.requests)}"
        order = shop.orders.setdefault(key, json.loads(body) | {"id": 1000 + len(shop.orders)})
        if fault != "lost":
            self.finish_with(201, order)

    do_GET = do_POST = handle_one

    def log_message(self, *values):
        pass


def open_shop(plan=(), key=KEY):
    """Return a bad shop and a client for it, whose pauses are only noted."""
    shop = BadShop(plan)
    threading.Thread(target=shop.serve_forever, daemon=True).start()
    client = program.ShopClient(f"http://127.0.0.1:{shop.server_port}", key, sleep=shop.sleeps.append, timeout=2)
    return shop, client


WANTED = [10, 11, 12, 20, 21, 22, 30, 31, 32]


@check("all orders of all pages")
def _():
    _, client = open_shop()
    equal([order["id"] for order in client.orders()], WANTED)


@check("page 2 is fetched only when it is needed")
def _():
    shop, client = open_shop()
    stream = client.orders()
    for _ in range(3):
        next(stream)
    equal(len(shop.requests), 1, "requests after three orders")


@check("503, 502, 504 and lost connections are repeated, with growing pauses")
def _():
    shop, client = open_shop([503, 502, "drop", 504])
    equal([order["id"] for order in client.orders()], WANTED)
    equal(len(shop.sleeps), 4, "number of pauses")
    if min(shop.sleeps) <= 0 or shop.sleeps[-1] <= shop.sleeps[0]:
        raise AssertionError(f"the pauses do not grow: {shop.sleeps}")


@check("Retry-After is respected")
def _():
    shop, client = open_shop([(429, 7)])
    list(client.orders())
    if len(shop.sleeps) != 1 or shop.sleeps[0] < 7:
        raise AssertionError(f"expected one pause of at least 7 seconds, got {shop.sleeps}")


@check("after five failures, there is a ShopError")
def _():
    shop, client = open_shop([503] * 20)
    raises(program.ShopError, lambda: list(client.orders()))
    equal(len(shop.requests), 5, "requests")
    shop, client = open_shop(["drop"] * 20)
    raises(program.ShopError, lambda: list(client.orders()))
    equal(len(shop.requests), 5, "requests with lost connections")


@check("404, 422 and 500 are not repeated, and the code is in the message")
def _():
    for code in (404, 422, 500):
        shop, client = open_shop([code])
        error = raises(program.ShopError, lambda c=client: list(c.orders()))
        equal((len(shop.requests), str(code) in str(error)), (1, True), f"requests, and {code} in the message")


@check("a wrong key: ShopError, without the key in it")
def _():
    _, client = open_shop(key="wr0ng-key")
    error = raises(program.ShopError, lambda: list(client.orders()))
    equal(("401" in str(error), "wr0ng" in str(error)), (True, False), "401 in the message, key in the message")


@check("an order is created exactly once, even if answers are lost")
def _():
    shop, client = open_shop(["lost", 503, "lost"])
    number = client.create_order("cake", 1)
    equal((number, len(shop.orders)), (1000, 1), "number, and orders in the shop")
    equal(client.create_order("cake", 1), 1001, "number of a second order")


report()
