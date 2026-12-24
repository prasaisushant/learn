def insert_range(ranges, new):
    begin, end = new
    before = [r for r in ranges if r[1] < begin]
    after = [r for r in ranges if r[0] > end]
    for r in ranges[len(before):len(ranges) - len(after)]:
        begin, end = min(begin, r[0]), max(end, r[1])
    return before + [[begin, end]] + after
