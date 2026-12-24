def best_loot(values):
    before, now = 0, 0                 # f(i - 2), f(i - 1)
    for value in values:
        before, now = now, max(now, before + value)
    return now
