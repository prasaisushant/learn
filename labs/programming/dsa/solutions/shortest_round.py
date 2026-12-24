def shortest_round(dist):
    n = len(dist)
    inf = float("inf")
    best = [[inf] * n for _ in range(1 << n)]
    best[1][0] = 0
    for done in range(1, 1 << n, 2):                    # place 0 is always done: odd numbers only
        for here in range(n):
            so_far = best[done][here]
            if so_far == inf:
                continue
            for there in range(n):
                bit = 1 << there
                if done & bit == 0 and so_far + dist[here][there] < best[done | bit][there]:
                    best[done | bit][there] = so_far + dist[here][there]
    return min(best[-1][here] + dist[here][0] for here in range(n))
