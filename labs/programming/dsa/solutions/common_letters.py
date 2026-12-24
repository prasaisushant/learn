def common_letters(a, b):
    above = [0] * (len(b) + 1)
    for x in a:
        now = [0]
        for j, y in enumerate(b, 1):
            now.append(above[j - 1] + 1 if x == y else max(above[j], now[j - 1]))
        above = now
    return above[-1]
