def all_know(n, calls):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    groups = n
    if groups == 1:
        return 0
    for time, a, b in sorted(calls):
        x, y = find(a), find(b)
        if x != y:
            boss[x] = y
            groups -= 1
            if groups == 1:
                return time
    return -1
