"""Task 2: three faults in thirty lines. This program runs, and gives
wrong results.
"""


def add_order(name, price, orders=[]):
    """Append an order to the list, and return the list. Without a list,
    begin a new one.
    """
    orders.append({"name": name, "price": price})
    return orders


def remove_free(orders):
    """Remove all orders that cost nothing from this list, and return it."""
    for order in orders:
        if order["price"] == 0:
            orders.remove(order)
    return orders


def read_prices(lines):
    """Turn lines such as "tea;2.40" into {"tea": 240} with whole cents.

    A line that is wrong raises a ValueError that contains the line. Empty
    lines are skipped.
    """
    prices = {}
    for line in lines:
        try:
            name, price = line.strip().split(";")
            prices[name] = int(float(price) * 100)
        except:
            pass
    return prices
