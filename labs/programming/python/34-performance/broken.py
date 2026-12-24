import re
import time

PRODUCTS = ["blue cup coffee", "latte", "green tea", "a" * 26 + "!"]
ORDERS = [PRODUCTS[number % 3] for number in range(60_000)] + PRODUCTS[3:]


def is_valid(name):
    return re.match(r"^(\w+\s?)+$", name) is not None


def next_order(queue):
    return queue.pop(0)


def summary(orders):
    queue = list(orders)
    text = ""
    refused = []
    while len(queue) > 0:
        name = next_order(queue)
        if is_valid(name):
            text = text + name[0]
        else:
            refused.append(name)
    return len(text), refused


start = time.perf_counter()
print(summary(ORDERS))
print(f"{time.perf_counter() - start:.2f} s")
