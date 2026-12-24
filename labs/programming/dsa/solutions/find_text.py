def find_text(text, pattern):
    table = [0] * len(pattern)
    k = 0
    for i in range(1, len(pattern)):
        while k and pattern[k] != pattern[i]:
            k = table[k - 1]
        if pattern[k] == pattern[i]:
            k += 1
        table[i] = k

    k = 0
    for i, letter in enumerate(text):
        while k and pattern[k] != letter:
            k = table[k - 1]
        if pattern[k] == letter:
            k += 1
        if k == len(pattern):
            return i - k + 1
    return -1
