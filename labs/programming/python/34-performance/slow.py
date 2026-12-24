"""Five functions that calculate correctly, and are far too slow. Copy the file, and make them fast."""


def best_sellers(products, n):
    """Return the n most frequent products with their number."""
    counted = []
    for product in products:
        if product not in [name for name, _number in counted]:
            counted.append((product, products.count(product)))
    counted.sort(key=lambda pair: pair[1], reverse=True)
    return counted[:n]


def with_names(orders, customers):
    """Replace the number of the customer by the name in each order."""
    result = []
    for number, cents in orders:
        name = "?"
        for customer_number, customer_name in customers:
            if customer_number == number:
                name = customer_name
                break
        result.append((name, cents))
    return result


def moving_sum(values, size):
    """Return the sum of each group of neighbours."""
    sums = []
    for start in range(len(values) - size + 1):
        sums.append(sum(values[start:start + size]))
    return sums


def serve(guests, seats):
    """Return the names in the order in which they are served, at most as many as there are seats."""
    queue = list(guests)
    served = []
    while len(queue) > 0 and len(served) < seats:
        name, ready = queue.pop(0)
        if ready:
            served.append(name)
        else:
            queue = queue + [(name, True)]
    return served


def longest_run(days):
    """Return the length of the longest series of successive days."""
    best = 0
    for day in days:
        length = 0
        while day + length in days:
            length += 1
        if length > best:
            best = length
    return best


if __name__ == "__main__":
    days = [(number * 7) % 1000 for number in range(1000)]
    names = [f"product {number % 700}" for number in range(3000)]
    people = [(number, f"guest {number}") for number in range(3000)]
    best_sellers(names, 3)
    with_names([(number, 390) for number in range(3000)], people)
    moving_sum(list(range(5000)), 1000)
    serve([(name, number % 2 == 0) for number, name in people], 3000)
    longest_run(days)
