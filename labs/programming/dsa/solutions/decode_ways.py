def decode_ways(digits):
    before, now = 0, 1
    for i, d in enumerate(digits):
        ways = 0
        if d != "0":
            ways += now
        if i > 0 and 10 <= int(digits[i - 1] + d) <= 26:
            ways += before
        before, now = now, ways
    return now
