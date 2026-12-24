def best_day(sales):
    if not sales:
        return -1
    best = 0
    for day in range(1, len(sales)):
        if sales[day] > sales[best]:
            best = day
    return best
