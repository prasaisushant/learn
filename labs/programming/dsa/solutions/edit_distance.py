def edit_distance(a, b):
    above = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i]
        for j, y in enumerate(b, 1):
            if x == y:
                now.append(above[j - 1])
            else:
                now.append(1 + min(above[j - 1], above[j], now[j - 1]))
        above = now
    return above[-1]
