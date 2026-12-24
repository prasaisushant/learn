def count_bits(n):
    ones = [0] * (n + 1)
    for x in range(1, n + 1):
        ones[x] = ones[x & (x - 1)] + 1
    return ones
