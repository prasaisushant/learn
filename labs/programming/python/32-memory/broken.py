import tracemalloc
from functools import cache

listeners = []


class Basket:
    def __init__(self, visitor):
        self.visitor = visitor
        self.notes = "x" * 1000
        listeners.append(self.price_changed)

    def price_changed(self, product):
        self.notes = f"new price for {product}"

    def close(self):
        pass


@cache
def greeting(visitor):
    return f"Hello, visitor {visitor}! " * 20


def visit(visitor):
    basket = Basket(visitor)
    text = greeting(visitor)
    basket.close()
    return len(text)


for visitor in range(100):
    visit(visitor)
tracemalloc.start()
for visitor in range(100, 3100):
    visit(visitor)
kib = tracemalloc.get_traced_memory()[0] / 1024
print(f"left behind by 3,000 visits: {kib:.0f} KiB")
