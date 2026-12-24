def _calls(r, name, n, k, big=False):
    lim = 10**6 if big else 9
    c = [(name, ([r.randint(-lim, lim) for _ in range(n)],))]
    for _ in range(k):
        a, b = sorted((r.randrange(n), r.randrange(n)))
        if name == "ChangingSums": c.append(r.choice([("change", (r.randrange(n), r.randint(-lim, lim))), ("between", (a, b))]))
        elif name == "RangeMin": c.append(r.choice([("change", (r.randrange(n), r.randint(-lim, lim))), ("smallest", (a, b))]))
        else: c.append(r.choice([("add", (a, b, r.randint(-lim, lim))), ("highest", (a, b))]))
    return c

P("ChangingSums", "class ChangingSums:\n    def __init__(self, nums): ...\n    def change(self, i, value): ...\n    def between(self, a, b): ...",
  "change(i, value) replaces the number at place i. between(a, b) returns the sum of the places a to b, both included. Both in O(log n).",
  [([("ChangingSums", ([1, 3, 5],)), ("between", (0, 2)), ("change", (1, 2)), ("between", (0, 2)), ("between", (1, 1))], [None, 9, None, 8, 2])],
  small=lambda r: _calls(r, "ChangingSums", r.randint(1, 9), 12), big=lambda r: _calls(r, "ChangingSums", 50_000, 40_000, True), design=True, seconds=3)

P("RangeMin", "class RangeMin:\n    def __init__(self, nums): ...\n    def change(self, i, value): ...\n    def smallest(self, a, b): ...",
  "change(i, value) replaces the number at place i. smallest(a, b) returns the smallest number of the places a to b, both included. Both in O(log n).",
  [([("RangeMin", ([5, 2, 8, 4],)), ("smallest", (0, 3)), ("smallest", (2, 3)), ("change", (1, 9)), ("smallest", (0, 2)), ("smallest", (3, 3))], [None, 2, 4, None, 5, 4])],
  small=lambda r: _calls(r, "RangeMin", r.randint(1, 9), 12), big=lambda r: _calls(r, "RangeMin", 50_000, 40_000, True), design=True, seconds=3)

P("RangeAdd", "class RangeAdd:\n    def __init__(self, nums): ...\n    def add(self, a, b, value): ...\n    def highest(self, a, b): ...",
  "add(a, b, value) adds the value to all places a to b. highest(a, b) returns the largest number of the places a to b. Both ends are included, and both are O(log n).",
  [([("RangeAdd", ([1, 2, 3, 4],)), ("highest", (0, 3)), ("add", (0, 1, 5)), ("highest", (0, 3)), ("highest", (2, 2)), ("add", (1, 3, -4)), ("highest", (1, 3))], [None, 4, None, 7, 3, None, 3])],
  small=lambda r: _calls(r, "RangeAdd", r.randint(1, 9), 12), big=lambda r: _calls(r, "RangeAdd", 50_000, 20_000, True), design=True, seconds=4)

P("smaller_behind", "def smaller_behind(nums):",
  "For each number: how many numbers to the right of it are smaller? Return the list.",
  [(([5, 2, 6, 1],), [2, 1, 1, 0]), (([-1, -1],), [0, 0]), (([],), [])],
  small=lambda r: ([r.randint(-5, 5) for _ in range(r.randint(0, 9))],), big=lambda r: ([r.randint(-10**9, 10**9) for _ in range(50_000)],), seconds=3)
