from collections import Counter
from math import gcd

def on_one_line(points):
    best = min(len(points), 1)
    for i, (x, y) in enumerate(points):
        directions = Counter()
        for x2, y2 in points[i + 1:]:
            dx, dy = x2 - x, y2 - y
            g = gcd(dx, dy)
            directions[dx // g, dy // g] += 1
        best = max(best, max(directions.values(), default=0) + 1)
    return best
