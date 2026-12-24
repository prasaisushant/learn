def best_pack(weights, values, limit):
    best = [0] * (limit + 1)
    for weight, value in zip(weights, values):
        for w in range(limit, weight - 1, -1):           # from right to left!
            best[w] = max(best[w], best[w - weight] + value)
    return best[limit]
