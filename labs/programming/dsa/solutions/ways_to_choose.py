def ways_to_choose(n, k):
    p = 1_000_000_007
    if k < 0 or k > n:
        return 0
    k = min(k, n - k)                       # 98 of 100 is the same as 2 of 100
    top = bottom = 1
    for i in range(1, k + 1):
        top = top * (n - k + i) % p
        bottom = bottom * i % p
    return top * pow(bottom, -1, p) % p
