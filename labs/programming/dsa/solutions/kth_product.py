def kth_product(rows, cols, k):
    lo, hi = 1, rows * cols
    while lo < hi:
        mid = (lo + hi) // 2
        if sum(min(mid // i, cols) for i in range(1, rows + 1)) >= k:
            hi = mid
        else:
            lo = mid + 1
    return lo
