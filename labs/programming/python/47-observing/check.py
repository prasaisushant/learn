#!/usr/bin/env python3
"""Check observe.py of the lab 'Observing the whole'. It needs only the standard library."""
import asyncio
import importlib.util
import pathlib
import queue
import sys
import threading
import time
import types
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
    sys.exit("usage: python3 check.py ~/python/observe.py")
module = load_module(sys.argv[1])


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def tree(spans):
    """Return {name: name of the parent}."""
    names = {one.span_id: one.name for one in spans}
    return {one.name: names.get(one.parent_id) for one in spans}


@check("span: nested, with times, attributes and errors")
def _():
    clock = Clock()
    tracer = module.Tracer(clock)
    with tracer.span("order", guest="ana") as order:
        clock.now = 1
        with tracer.span("voucher"):
            clock.now = 3

        def pay():
            with tracer.span("pay"):
                raise KeyError("card")

        raises(KeyError, pay)
        with tracer.span("receipt"):
            clock.now = 4
    equal(tree(tracer.finished), {"voucher": "order", "pay": "order", "receipt": "order", "order": None}, "tree")
    by_name = {one.name: one for one in tracer.finished}
    equal((by_name["voucher"].start, by_name["voucher"].end), (1, 3), "times of voucher")
    equal((order.start, order.end, order.attributes, order.error), (0, 4, {"guest": "ana"}, None), "order")
    equal("card" in (by_name["pay"].error or ""), True, "the error is noted in pay")
    equal(len({one.trace_id for one in tracer.finished}), 1, "number of traces")
    with tracer.span("next"):
        pass
    equal(tracer.finished[-1].trace_id != order.trace_id, True, "the next order has its own trace")


@check("asyncio: 50 requests at the same time do not get mixed up")
def _():
    tracer = module.Tracer()

    async def step(number):
        with tracer.span(f"step {number}"):
            await asyncio.sleep(0.001 * (number % 5))

    async def request(number):
        with tracer.span(f"request {number}"):
            await asyncio.sleep(0.001 * (number % 3))
            await step(number)

    async def main():
        await asyncio.gather(*(request(number) for number in range(50)))

    asyncio.run(main())
    parents = tree(tracer.finished)
    for number in range(50):
        equal(parents[f"step {number}"], f"request {number}", f"parent of step {number}")


@check("inject and extract: the standard, and no fear of rubbish")
def _():
    tracer = module.Tracer()
    equal(tracer.inject(), None, "inject outside of a span")
    with tracer.span("order") as one:
        header = tracer.inject()
    equal(header, f"00-{one.trace_id}-{one.span_id}-01", "header")
    equal((len(one.trace_id), len(one.span_id)), (32, 16), "length of the IDs")
    with tracer.span("worker", parent=module.extract(header)) as other:
        with tracer.span("inside") as inside:
            pass
    equal((other.trace_id, other.parent_id), (one.trace_id, one.span_id), "worker belongs to order")
    equal((inside.trace_id, inside.parent_id), (one.trace_id, other.span_id), "inside belongs to worker")
    a, b = "a" * 32, "b" * 16
    for bad in (None, "", "hello", f"00-{a}-{b}", f"00-{'0' * 32}-{b}-01", f"00-{a}-{'0' * 16}-01",
                f"00-{a[:-1]}-{b}-01", f"00-{a.upper()}-{b}-01", f"00-{a}-{b}-01\n", 7):
        equal(module.extract(bad), None, f"extract({bad!r})")


@check("submit: the context goes along into the threads")
def _():
    tracer = module.Tracer()

    def ask(name, wait):
        with tracer.span(name):
            time.sleep(wait)
        return name

    with ThreadPoolExecutor(4) as pool, tracer.span("order"):
        futures = [tracer.submit(pool, ask, f"ask {number}", 0.005) for number in range(12)]
        equal([future.result() for future in futures], [f"ask {number}" for number in range(12)], "results")
    parents = tree(tracer.finished)
    equal({parents[f"ask {number}"] for number in range(12)}, {"order"}, "parents")


def spans(*rows):
    return [types.SimpleNamespace(span_id=a, parent_id=b, name=a, start=c, end=d) for a, b, c, d in rows]


@check("self_times: overlaps, and children that outlive their parent")
def _():
    def near(rows, wanted):
        got = module.self_times(spans(*rows))
        equal({name: round(seconds, 6) for name, seconds in got.items()}, wanted, "self times")

    near([("a", None, 0, 10)], {"a": 10})
    near([("c", "a", 5, 6), ("b", "a", 1, 3), ("a", None, 0, 10)], {"a": 7, "b": 2, "c": 1})
    near([("a", None, 0, 10), ("b", "a", 1, 6), ("c", "a", 2, 4), ("d", "a", 5, 8)], {"a": 3, "b": 5, "c": 2, "d": 3})
    near([("a", None, 0, 10), ("b", "a", 8, 30)], {"a": 8, "b": 22})
    near([("a", None, 0, 10), ("b", "a", 12, 30)], {"a": 10, "b": 18})
    near([("b", "elsewhere", 1, 2)], {"b": 1})


@check("Histogram: boxes, percentiles, the last bound")
def _():
    histogram = module.Histogram([2, 0.1, 0.5])
    equal(histogram.quantile(0.5), None, "empty")
    for value in [0.05] * 90 + [0.5] * 10:
        histogram.observe(value)
    equal(round(histogram.quantile(0.45), 6), 0.05, "p45")
    equal(round(histogram.quantile(0.95), 6), 0.3, "p95 (a value of 0.5 belongs to the box up to 0.5)")
    for _ in range(100):
        histogram.observe(60)
    equal(histogram.quantile(0.99), 2, "p99 above the last bound")


@check("Histogram: merge is right, averages are not; many threads")
def _():
    web1, web2 = module.Histogram([0.1, 0.5, 2]), module.Histogram([0.1, 0.5, 2])
    with ThreadPoolExecutor(8) as pool:
        for _ in range(8):
            pool.submit(lambda: [web1.observe(0.05) for _ in range(5000)])
    for _ in range(400):
        web2.observe(1)
    both = web1.merge(web2)
    equal(round(both.quantile(0.5), 4), 0.0505, "p50 of both")
    equal(round(web1.quantile(0.5), 4), 0.05, "web1 is unchanged")
    raises(ValueError, web1.merge, module.Histogram([0.1, 0.5]))


@check("should_wake: only if all windows burn")
def _():
    hour, five = 14.4, 14.4
    equal(module.should_wake([(200, 10_000, hour), (20, 1000, five)], 0.999), True, "both at 20")
    equal(module.should_wake([(200, 10_000, hour), (0, 1000, five)], 0.999), False, "already over")
    equal(module.should_wake([(5, 10_000, hour), (20, 1000, five)], 0.999), False, "only a hiccup")
    equal(module.should_wake([(0, 0, hour), (0, 0, five)], 0.999), False, "no requests")
    equal(module.should_wake([(200, 10_000, hour)], 0.99), False, "a softer target")


@check("one order through HTTP and a queue gives one tree")
def _():
    tracer, jobs = module.Tracer(), queue.Queue()

    class Shop(BaseHTTPRequestHandler):
        def do_POST(self):
            with tracer.span("POST /orders", parent=module.extract(self.headers.get("traceparent"))):
                with tracer.span("save"):
                    jobs.put({"trace": tracer.inject()})
                self.send_response(201)
                self.end_headers()

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Shop)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tracer.span("guest"):
            request = urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}/orders", b"", {"traceparent": tracer.inject()}
            )
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            equal(opener.open(request, timeout=5).status, 201, "status")
        job = jobs.get(timeout=5)
        with tracer.span("worker", parent=module.extract(job["trace"])):
            pass
        begin = time.monotonic()
        while len(tracer.finished) < 4 and time.monotonic() - begin < 5:
            time.sleep(0.01)
    finally:
        server.shutdown()
        server.server_close()
    equal(tree(tracer.finished), {"guest": None, "POST /orders": "guest", "save": "POST /orders", "worker": "save"}, "tree")
    equal(len({one.trace_id for one in tracer.finished}), 1, "number of traces")


report()
