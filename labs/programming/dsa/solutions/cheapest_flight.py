def cheapest_flight(n, flights, start, goal, stops):
    far = float("inf")
    best = [far] * n
    best[start] = 0
    for _ in range(stops + 1):
        new = best[:]                             # a copy!
        for a, b, price in flights:
            if best[a] + price < new[b]:
                new[b] = best[a] + price
        best = new
    return best[goal] if best[goal] < far else -1
