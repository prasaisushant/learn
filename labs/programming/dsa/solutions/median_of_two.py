def median_of_two(a, b):
    if len(a) > len(b):
        a, b = b, a
    half = (len(a) + len(b) + 1) // 2
    lo, hi = 0, len(a)
    while lo < hi:
        i = (lo + hi) // 2
        if a[i] >= b[half - i - 1]:
            hi = i
        else:
            lo = i + 1
    i, j = lo, half - lo
    left = max(a[i - 1:i] + b[j - 1:j] if j else a[i - 1:i])
    if (len(a) + len(b)) % 2:
        return left
    right = min(a[i:i + 1] + b[j:j + 1])
    return (left + right) / 2
