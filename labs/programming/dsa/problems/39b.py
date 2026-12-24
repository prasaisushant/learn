def _points(r, n, lim):
    return [(r.randint(-lim, lim), r.randint(-lim, lim)) for _ in range(n)]

P("convex_hull", "def convex_hull(points):",
  "Put a rubber band around all points. Return its corners in any order, each one once. Points that lie on a straight part of the band are not corners.",
  [(([(0, 0), (4, 0), (4, 3), (2, 1), (0, 3), (2, 3), (2, 0)],), [(0, 0), (4, 0), (4, 3), (0, 3)]), (([(1, 1)],), [(1, 1)]), (([(0, 0), (1, 1), (2, 2)],), [(0, 0), (2, 2)]), (([(0, 0), (1, 1), (2, 2), (0, 2)],), [(0, 0), (2, 2), (0, 2)])],
  small=lambda r: (_points(r, r.randint(1, 9), 4),), big=lambda r: (_points(r, 40_000, 10**6),), seconds=3,
  accept=lambda a, got, want: isinstance(got, list) and sorted(map(tuple, got)) == sorted(want))

P("on_one_line", "def on_one_line(points):",
  "All points are different. How many of them lie on one straight line at most?",
  [(([(1, 1), (2, 2), (3, 3), (0, 4), (2, 0), (1, 2)],), 3), (([(2, 2), (1, 1), (3, 3)],), 3), (([(5, 5)],), 1), (([(0, 0), (0, 3), (0, -2), (1, 0)],), 3)],
  small=lambda r: (list(dict.fromkeys(_points(r, r.randint(1, 8), 3))),), big=lambda r: (list(dict.fromkeys(_points(r, 700, 10**6))),), seconds=5)

P("closest_pair", "def closest_pair(points):",
  "There are at least two points. How large is the smallest distance between two of them?",
  [(([(0, 0), (5, 1), (9, 9), (6, 2), (2, 7)],), 2 ** 0.5), (([(0, 0), (3, 4)],), 5.0), (([(1, 1), (1, 1), (5, 5)],), 0.0)],
  small=lambda r: (_points(r, r.randint(2, 9), 20),), big=lambda r: ([(r.randint(0, 3), 9 * i) for i in range(15_000)] + _points(r, 15_000, 10**9),), seconds=5)
