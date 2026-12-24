def best_week(sales, k):
    window = sum(sales[:k])
    best = window
    for new in range(k, len(sales)):
        window += sales[new] - sales[new - k]
        best = max(best, window)
    return best
