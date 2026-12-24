def in_table(table, target):
    cols = len(table[0])
    lo, hi = 0, len(table) * cols
    while lo < hi:
        mid = (lo + hi) // 2
        if table[mid // cols][mid % cols] >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo < len(table) * cols and table[lo // cols][lo % cols] == target
