def sweets(points):
    n = len(points)
    share = [1] * n
    for i in range(1, n):
        if points[i] > points[i - 1]:
            share[i] = share[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if points[i] > points[i + 1]:
            share[i] = max(share[i], share[i + 1] + 1)
    return sum(share)
