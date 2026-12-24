def burst(balloons):
    a = [1] + balloons + [1]                       # the missing neighbours
    n = len(a)
    best = [[0] * n for _ in range(n)]             # best[l][r]: everything BETWEEN l and r
    for width in range(2, n):                      # short pieces first
        for l in range(n - width):
            r = l + width
            best[l][r] = max(best[l][k] + a[l] * a[k] * a[r] + best[k][r]
                             for k in range(l + 1, r))
    return best[0][n - 1]
