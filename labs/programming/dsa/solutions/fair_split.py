def fair_split(sizes, workers):
    sizes = sorted(sizes, reverse=True)               # 1. the largest first
    load = [0] * workers
    best = sum(sizes)

    def go(i):
        nonlocal best
        if i == len(sizes):
            best = max(load)
            return
        tried = set()
        for w in range(workers):
            if load[w] in tried or load[w] + sizes[i] >= best:    # 2. the same load again, 3. no better
                continue
            tried.add(load[w])
            load[w] += sizes[i]
            go(i + 1)
            load[w] -= sizes[i]

    go(0)
    return best
