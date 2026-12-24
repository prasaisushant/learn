def prefix_table(pattern):
    table = [0] * len(pattern)
    k = 0                                       # so many letters fit at the moment
    for i in range(1, len(pattern)):
        while k and pattern[k] != pattern[i]:
            k = table[k - 1]                    # the next shorter possibility
        if pattern[k] == pattern[i]:
            k += 1
        table[i] = k
    return table
