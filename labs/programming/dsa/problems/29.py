def _roads(r, n, m, low=1):
    out = {}
    for _ in range(m):
        a, b = r.randrange(n), r.randrange(n)
        if a != b: out[a, b] = r.randint(low, 9)
    return [[a, b, w] for (a, b), w in out.items()]

P("times_from", "def times_from(n, roads, start):",
  "Each road [a, b, minutes] leads one way from a to b. Return a list with the shortest time from start to each node, and -1 for nodes that cannot be reached.",
  [((4, [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 5]], 0), [0, 3, 1, 8]), ((2, [], 0), [0, -1]), ((1, [], 0), [0])],
  small=lambda r: (lambda n: (n, _roads(r, n, r.randint(0, 3 * n)), r.randrange(n)))(r.randint(1, 7)), big=lambda r: (20_000, _roads(r, 20_000, 100_000), 0), seconds=3)

P("cheapest_flight", "def cheapest_flight(n, flights, start, goal, stops):",
  "Each flight [a, b, price] leads one way. Return the cheapest price from start to goal with at most stops stops in between, or -1.",
  [((4, [[0, 1, 100], [1, 2, 100], [2, 3, 100], [0, 3, 500]], 0, 3, 1), 500), ((4, [[0, 1, 100], [1, 2, 100], [2, 3, 100], [0, 3, 500]], 0, 3, 2), 300), ((2, [], 0, 1, 5), -1)],
  small=lambda r: (lambda n: (n, _roads(r, n, r.randint(0, 3 * n)), *r.sample(range(n), 2), r.randint(0, 4)))(r.randint(2, 7)), big=lambda r: (100, [[a, b, r.randint(1, 1000)] for a in range(100) for b in range(100) if a != b], 0, 99, 40), seconds=3)

P("least_effort", "def least_effort(heights):",
  "Go from the upper left to the lower right cell, up, down, left, right. The effort of a way is the largest difference in height between two cells that follow each other on it. Return the smallest possible effort.",
  [(([[1, 2, 2], [3, 8, 2], [5, 3, 5]],), 2), (([[5]],), 0), (([[1, 9]],), 8)],
  small=lambda r: (lambda h, w: ([[r.randint(0, 9) for _ in range(w)] for _ in range(h)],))(r.randint(1, 4), r.randint(1, 4)), big=lambda r: ([[r.randint(0, 10**6) for _ in range(100)] for _ in range(100)],))

P("endless_gain", "def endless_gain(n, roads):",
  "Each road [a, b, cost] leads one way, and the cost can be negative. Is there a circle whose costs add up to less than 0?",
  [((3, [[0, 1, 2], [1, 2, -4], [2, 0, 1]]), True), ((3, [[0, 1, 2], [1, 2, -1], [2, 0, 1]]), False), ((1, []), False)],
  small=lambda r: (lambda n: (n, _roads(r, n, r.randint(0, 2 * n), -3)))(r.randint(1, 6)), big=lambda r: (400, [[i, i + 1, 1] for i in range(399)] + _roads(r, 400, 3000)), seconds=3)

P("all_distances", "def all_distances(n, roads):",
  "Roads [a, b, length] can be used in both directions. Return a table with the shortest distance between all pairs, -1 if there is no way.",
  [((3, [[0, 1, 4], [1, 2, 1], [0, 2, 7]]), [[0, 4, 5], [4, 0, 1], [5, 1, 0]]), ((2, []), [[0, -1], [-1, 0]])],
  small=lambda r: (lambda n: (n, _roads(r, n, r.randint(0, 2 * n))))(r.randint(1, 6)), big=lambda r: (120, _roads(r, 120, 2000)), seconds=4)
