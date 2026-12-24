def longest_balance(days):
    first = {0: 0}
    now = best = 0
    for i, day in enumerate(days, start=1):
        now += 1 if day == 1 else -1
        if now in first:
            best = max(best, i - first[now])
        else:
            first[now] = i
    return best
