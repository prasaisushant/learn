P("whole_root", "def whole_root(n):",
  "Return the square root of n (at least 0), cut off to a whole number. Do not use a root function or ** 0.5.",
  [((16,), 4), ((17,), 4), ((0,), 0), ((1,), 1), ((24,), 4), ((25,), 5)],
  small=lambda r: (r.randint(0, 200),), big=lambda r: (10**40 + 12345,))

P("slowest_speed", "def slowest_speed(boxes, hours):",
  "Each hour, a machine works on one box and packs up to speed pieces from it. If a box is finished earlier, the rest of the hour is lost. Return the smallest whole speed at which all boxes are done within hours. hours is at least the number of boxes.",
  [(([3, 6, 7, 11], 8), 4), (([30, 11, 23, 4, 20], 5), 30), (([30, 11, 23, 4, 20], 6), 23), (([1], 5), 1)],
  small=lambda r: (lambda b: (b, r.randint(len(b), len(b) + 12)))([r.randint(1, 15) for _ in range(r.randint(1, 5))]),
  big=lambda r: ([r.randint(1, 10**9) for _ in range(10_000)], 50_000), seconds=3)

P("smallest_truck", "def smallest_truck(weights, days):",
  "Parcels are loaded in the given order, one trip per day. Return the smallest load the truck must be able to carry so that everything is delivered within days.",
  [(([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5), 15), (([3, 2, 2, 4, 1, 4], 3), 6), (([5], 3), 5), (([1, 9, 1], 1), 11)],
  small=lambda r: (lambda w: (w, r.randint(1, len(w) + 1)))([r.randint(1, 9) for _ in range(r.randint(1, 8))]),
  big=lambda r: ([r.randint(1, 500) for _ in range(50_000)], 700), seconds=3)

P("widest_distance", "def widest_distance(places, guests):",
  "places are different positions on a bench, unsorted. Seat the guests (at least 2, at most as many as places) so that the smallest distance between two of them is as large as possible. Return this distance.",
  [(([1, 2, 4, 8, 9], 3), 3), (([5, 1], 2), 4), (([1, 2, 3], 3), 1)],
  small=lambda r: (lambda p: (p, r.randint(2, len(p))))(r.sample(range(30), r.randint(2, 8))),
  big=lambda r: (r.sample(range(10**9), 50_000), 20_000), seconds=4)

P("kth_product", "def kth_product(rows, cols, k):",
  "In a multiplication table, the cell in row i and column j (both from 1) holds i * j. Return the k-th smallest number of the table. Equal numbers count several times.",
  [((3, 3, 5), 3), ((2, 3, 6), 6), ((1, 1, 1), 1)],
  small=lambda r: (lambda a, b: (a, b, r.randint(1, a * b)))(r.randint(1, 6), r.randint(1, 6)),
  big=lambda r: (20_000, 30_000, 300_000_000), seconds=3)
