from math import dist, inf

def closest_pair(points):
    def solve(by_x):
        """The smallest distance, and the same points sorted by y"""
        if len(by_x) <= 1:
            return inf, by_x
        middle = len(by_x) // 2
        cut = by_x[middle][0]
        d1, low = solve(by_x[:middle])
        d2, high = solve(by_x[middle:])
        d = min(d1, d2)
        by_y = sorted(low + high, key=lambda p: p[1])
        strip = [p for p in by_y if abs(p[0] - cut) < d]
        for i, p in enumerate(strip):
            for k in range(i + 1, len(strip)):               # no slice: it would copy the whole rest
                q = strip[k]
                if q[1] - p[1] >= d:
                    break                                    # all further ones are too high
                d = min(d, dist(p, q))
        return d, by_y

    return solve(sorted(points))[0]
