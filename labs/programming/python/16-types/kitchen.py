from dataclasses import dataclass


@dataclass
class Order:
    item: str
    table: int
    minutes: int


def find(orders, table):
    """Return the first order of a table, or None."""
    for order in orders:
        if order.table == table:
            return order
    return None


def describe(orders, table):
    """Return a text about the first order of a table."""
    order = find(orders, table)
    return order.item.upper()


def total_minutes(orders):
    """Return the sum of all minutes."""
    return str(sum(order.minutes for order in orders))


def slowest(orders):
    """Return the order that takes longest, or None."""
    return max(orders, key=lambda order: order.minutes)


if __name__ == "__main__":
    orders = [Order("tea", 4, 3), Order("cake", 7, 12)]
    print(describe(orders, 4), total_minutes(orders), slowest(orders))
