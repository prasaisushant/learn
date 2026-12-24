def longest_run(numbers):
    values = set(numbers)
    best = 0
    for x in values:
        if x - 1 in values:
            continue            # not the start of a run
        end = x
        while end + 1 in values:
            end += 1
        best = max(best, end - x + 1)
    return best
