def all_free(calendars):
    busy = sorted(piece for calendar in calendars for piece in calendar)
    gaps = []
    if not busy:
        return gaps
    end = busy[0][1]
    for begin, stop in busy:
        if begin > end:
            gaps.append([end, begin])
        end = max(end, stop)
    return gaps
