"""Task 8: correct, and far too slow. Make it at least 50 times faster.
The result must remain the same.
"""


def report(orders, guests, blocked):
    """Return one line per guest with at least one order that counts, in
    the order of `guests`.

    orders: a list of (guest number, cents). guests: a list of (number,
    name), each number once. blocked: a list of guest numbers whose orders
    do not count.
    """
    text = ""
    for number, name in guests:
        total = 0
        count = 0
        for guest, cents in orders:
            if guest == number and guest not in blocked:
                total = total + cents
                count = count + 1
        if count > 0:
            text = text + name + ";" + str(count) + ";" + str(total) + "\n"
    return text
