def turn_bits(n):
    result = 0
    for _ in range(32):
        result = (result << 1) | (n & 1)          # make room, then put in the last bit of n
        n >>= 1
    return result
