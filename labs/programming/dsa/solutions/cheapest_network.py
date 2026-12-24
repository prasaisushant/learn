def cheapest_network(n, cables):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    total, missing = 0, n - 1
    for a, b, cost in sorted(cables, key=lambda cable: cable[2]):
        x, y = find(a), find(b)
        if x != y:
            boss[x] = y
            total += cost
            missing -= 1
    return total if missing == 0 else -1
