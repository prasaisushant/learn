def smallest_truck(weights, days):
    def trips(limit):
        count, load = 1, 0
        for w in weights:
            if load + w > limit:
                count += 1
                load = 0
            load += w
        return count

    lo, hi = max(weights), sum(weights)
    while lo < hi:
        mid = (lo + hi) // 2
        if trips(mid) <= days:
            hi = mid
        else:
            lo = mid + 1
    return lo
