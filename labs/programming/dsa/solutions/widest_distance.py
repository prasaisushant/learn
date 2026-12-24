def widest_distance(places, guests):
    places = sorted(places)

    def possible(distance):
        count, last = 1, places[0]
        for p in places:
            if p - last >= distance:
                count += 1
                last = p
        return count >= guests

    lo, hi = 1, places[-1] - places[0] + 1
    while lo < hi:
        mid = (lo + hi) // 2
        if not possible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo - 1
