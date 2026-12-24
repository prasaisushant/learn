def cheapest_network(n, cables):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            a = boss[a]
        return a

    total, missing = 0, n - 1
    for a, b, cost in sorted(cables, key=lambda cable: cable[2]):
        if find(a) != find(b):
            boss[a] = b
            total += cost
            missing -= 1
    return total if missing == 0 else -1
