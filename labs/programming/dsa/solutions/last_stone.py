def last_stone(stones):
    total = sum(stones)
    sums = {0}
    for x in stones:
        sums |= {s + x for s in sums if s + x <= total // 2}
    return total - 2 * max(sums)
