def slowest_speed(boxes, hours):
    def enough(speed):
        return sum((b + speed - 1) // speed for b in boxes) <= hours

    lo, hi = 1, max(boxes)
    while lo < hi:
        mid = (lo + hi) // 2
        if enough(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
