def all_distances(n, roads):
    far = float("inf")
    d = [[far] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for a, b, length in roads:
        d[a][b] = min(d[a][b], length)
        d[b][a] = min(d[b][a], length)
    for via in range(n):                          # must be the outermost loop
        for i in range(n):
            for j in range(n):
                if d[i][via] + d[via][j] < d[i][j]:
                    d[i][j] = d[i][via] + d[via][j]
    return [[x if x < far else -1 for x in row] for row in d]
