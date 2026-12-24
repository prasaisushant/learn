import time
from concurrent.futures import ThreadPoolExecutor

ORDERS = [(number, f"product-{number * 7919 % 3000}") for number in range(3000)]


def load_prices():
    """Stands for a call to the web shop."""
    time.sleep(0.01)
    return [(f"product-{number}", 100 + number % 50) for number in range(3000)]


def price_of(product):
    for name, cents in load_prices():
        if name == product:
            return cents
    raise KeyError(product)


def bill(order):
    _number, product = order
    return price_of(product)


start = time.perf_counter()
with ThreadPoolExecutor(32) as pool:
    total = sum(pool.map(bill, ORDERS))
print(f"total: {total / 100:.2f}")
print(f"{time.perf_counter() - start:.2f} s")
