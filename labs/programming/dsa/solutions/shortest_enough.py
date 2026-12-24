def shortest_enough(sales, goal):
    best = None
    left = window = 0
    for right, amount in enumerate(sales):
        window += amount
        while window >= goal:
            length = right - left + 1
            best = length if best is None else min(best, length)
            window -= sales[left]
            left += 1
    return best or 0
