def rooms_needed(meetings):
    moments = []
    for begin, end in meetings:
        moments.append((begin, 1))
        moments.append((end, -1))
    most = in_use = 0
    for _, change in sorted(moments):
        in_use += change
        most = max(most, in_use)
    return most
