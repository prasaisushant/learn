def extra_link(n, links):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    for a, b in links:
        x, y = find(a), find(b)
        if x == y:
            return [a, b]
        boss[x] = y
