def fewest_removed(ranges):
    kept = 0
    free_from = float("-inf")
    for begin, end in sorted(ranges, key=lambda r: r[1]):
        if begin >= free_from:
            kept += 1
            free_from = end
    return len(ranges) - kept
