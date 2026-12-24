def second_best(sales):
    best = second = 0
    for value in sales:
        if value > best:
            second = best
            best = value
        elif value > second:
            second = value
    return second
