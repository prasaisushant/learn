def covered_area(rectangles):
    ys = sorted({y for x1, y1, x2, y2 in rectangles for y in (y1, y2)})
    place = {y: i for i, y in enumerate(ys)}
    cover, length = [0] * (4 * len(ys)), [0] * (4 * len(ys))

    def change(node, low, high, a, b, by):              # low to high: leaves, pieces between two ys
        if b < low or high < a:
            return
        mid = (low + high) // 2
        if a <= low and high <= b:
            cover[node] += by
        else:
            change(2 * node, low, mid, a, b, by)
            change(2 * node + 1, mid + 1, high, a, b, by)
        if cover[node]:
            length[node] = ys[high + 1] - ys[low]
        elif low == high:
            length[node] = 0
        else:
            length[node] = length[2 * node] + length[2 * node + 1]

    events = []
    for x1, y1, x2, y2 in rectangles:
        events.append((x1, 1, y1, y2))
        events.append((x2, -1, y1, y2))
    area, before = 0, 0
    for x, by, y1, y2 in sorted(events):
        area += length[1] * (x - before)                # the strip since the last stop
        before = x
        change(1, 0, len(ys) - 2, place[y1], place[y2] - 1, by)
    return area
