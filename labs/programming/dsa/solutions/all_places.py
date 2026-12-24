def all_places(text, pattern):
    joined = pattern + "\0" + text
    table = [0] * len(joined)
    k = 0
    for i in range(1, len(joined)):
        while k and joined[k] != joined[i]:
            k = table[k - 1]
        if joined[k] == joined[i]:
            k += 1
        table[i] = k
    m = len(pattern)
    return [i - 2 * m for i in range(2 * m, len(joined)) if table[i] == m]
