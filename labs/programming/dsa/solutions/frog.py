def frog(stones):
    arrive = {s: set() for s in stones}
    arrive[0].add(0)
    for s in stones:
        for k in arrive[s]:
            for jump in (k - 1, k, k + 1):
                if jump > 0 and s + jump in arrive:
                    arrive[s + jump].add(jump)
    return bool(arrive[stones[-1]])
