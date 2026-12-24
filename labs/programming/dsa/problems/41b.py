def _calls(r, n, k, lim):
    c = [("FirstFree", ([r.randint(0, lim) for _ in range(n)],))]
    for _ in range(k):
        c.append(r.choice([("change", (r.randrange(n), r.randint(0, lim))), ("first", (r.randint(1, lim + 1),))]))
    return c

def _boxes(r, n, lim):
    out = []
    for _ in range(n):
        x1, x2 = sorted(r.sample(range(lim), 2))
        y1, y2 = sorted(r.sample(range(lim), 2))
        out.append((x1, y1, x2, y2))
    return out

P("FirstFree", "class FirstFree:\n    def __init__(self, nums): ...\n    def change(self, i, value): ...\n    def first(self, x): ...",
  "nums holds the free seats of each table. change(i, value) replaces one number. first(x) returns the first table with at least x free seats (x is at least 1), or -1. Both in O(log n).",
  [([("FirstFree", ([3, 5, 7, 9],)), ("first", (6,)), ("first", (4,)), ("first", (10,)), ("change", (1, 8)), ("first", (6,))], [None, 2, 1, -1, None, 1]),
   ([("FirstFree", ([9, 5, 7, 3],)), ("first", (6,))], [None, 0])],
  small=lambda r: _calls(r, r.randint(1, 9), 12, 9), big=lambda r: _calls(r, 50_000, 40_000, 10**6), design=True, seconds=3)

P("heaviest_growing", "def heaviest_growing(nums, weights, limit):",
  "Strike out numbers until the rest grows strictly, and each step is at most limit. Return the greatest total weight of the rest. No number and no weight is negative.",
  [(([4, 2, 1, 4, 3, 4, 5, 8, 15], [1] * 9, 3), 5), (([1, 9, 2, 3], [1, 50, 1, 1], 100), 51), (([7], [3], 1), 3)],
  small=lambda r: (lambda n: ([r.randint(0, 9) for _ in range(n)], [r.randint(1, 9) for _ in range(n)], r.randint(1, 9)))(r.randint(1, 9)),
  big=lambda r: ([r.randint(0, 100_000) for _ in range(30_000)], [r.randint(1, 99) for _ in range(30_000)], 20_000), seconds=4)

P("covered_area", "def covered_area(rectangles):",
  "Each rectangle is (x1, y1, x2, y2), with x1 < x2 and y1 < y2. How large is the area that is covered by at least one of them?",
  [(([(0, 0, 4, 2), (1, 1, 3, 5)],), 14), (([(0, 0, 2, 2), (0, 0, 2, 2)],), 4), (([(-3, -3, -1, -1)],), 4)],
  small=lambda r: (_boxes(r, r.randint(1, 5), 8),), big=lambda r: (_boxes(r, 2_500, 10**6),), seconds=5)
