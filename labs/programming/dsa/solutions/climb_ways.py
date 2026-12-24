def climb_ways(steps):
    known = {0: 1, 1: 1}

    def ways(n):
        if n not in known:
            known[n] = ways(n - 1) + ways(n - 2)
        return known[n]

    return ways(steps)
