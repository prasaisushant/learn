def fewest_days(hours, limit):
    n = len(hours)
    full = (1 << n) - 1
    total = [0] * (full + 1)                          # the hours of each set
    for s in range(1, full + 1):
        low = s & -s                                  # its lowest member
        total[s] = total[s ^ low] + hours[low.bit_length() - 1]

    best = [0] + [n] * full
    for s in range(1, full + 1):
        low = s & -s
        group = s
        while group:                                  # every part of s
            if group & low and total[group] <= limit:
                best[s] = min(best[s], best[s ^ group] + 1)
            group = (group - 1) & s
    return best[full]
