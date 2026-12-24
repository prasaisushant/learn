def second_best(sales):
    best = second = None
    for value in sales:
        if best is None or value > best:
            second = best
            best = value
        elif value < best and (second is None or value > second):
            second = value
    return second
