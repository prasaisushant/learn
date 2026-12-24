"""An order that asks three suppliers at the same time, with a small tracer."""

import contextvars
import itertools
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from types import SimpleNamespace

current = contextvars.ContextVar("current", default=None)
numbers = itertools.count(1)
finished = []


@contextmanager
def span(name):
    parent = current.get()
    number = next(numbers)
    one = SimpleNamespace(name=name, id=number, parent=parent, trace=parent.trace if parent else number)
    token = current.set(one)
    try:
        yield one
        current.reset(token)
    finally:
        finished.append(one)


def ask(supplier):
    with span(f"ask {supplier}"):
        time.sleep(0.01)


def pay():
    with span("pay"):
        raise TimeoutError("the bank does not answer")


with span("order"):
    with ThreadPoolExecutor() as pool:
        futures = [pool.submit(ask, name) for name in "ABC"]
    try:
        pay()
    except TimeoutError:
        pass
    with span("send receipt"):
        pass

print("traces:", len({one.trace for one in finished}))
for one in sorted(finished[:3], key=lambda one: one.name) + finished[3:]:
    print(one.name, "<-", one.parent and one.parent.name)
