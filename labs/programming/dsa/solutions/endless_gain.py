def endless_gain(n, roads):
    best = [0] * n                        # as if we started everywhere at once
    for _ in range(n):
        changed = False
        for a, b, cost in roads:
            if best[a] + cost < best[b]:
                best[b] = best[a] + cost
                changed = True
        if not changed:
            return False                  # quiet: no such circle
    return True                           # still changes in round n
