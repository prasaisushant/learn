P("pair_in_sorted", "def pair_in_sorted(prices, target):",
  "prices is sorted from small to large. Return the positions [i, j] with i < j of two values that add up to target, or []. Any pair is fine. Use O(1) extra memory.",
  [(([2, 3, 5, 8, 11], 10), [0, 3]), (([1, 2], 5), []), (([], 1), []), (([5, 5], 10), [0, 1])],
  small=lambda r: (sorted(r.randint(-5, 9) for _ in range(r.randint(0, 7))), r.randint(-3, 14)),
  big=lambda r: (sorted(r.randint(1, 10**9) * 2 for _ in range(200_000)), 10**9 + 1),
  accept=lambda a, got, want: got == want if not want else (isinstance(got, (list, tuple)) and len(got) == 2 and 0 <= got[0] < got[1] < len(a[0]) and a[0][got[0]] + a[0][got[1]] == a[1]))

P("zeros_to_end", "def zeros_to_end(numbers):",
  "Move all zeros of the list to its end. The other values keep their order. Change the list in place and return nothing.",
  [(([0, 3, 0, 1, 12],), [3, 1, 12, 0, 0]), (([0],), [0]), (([],), []), (([1, 2],), [1, 2])],
  small=lambda r: ([r.choice([0, 0, 1, 2, 3]) for _ in range(r.randint(0, 8))],),
  big=lambda r: ([r.randint(0, 3) for _ in range(200_000)],), inplace=0)

P("most_water", "def most_water(walls):",
  "walls[i] is the height of a thin wall at position i. Two walls and the ground hold water: distance times the height of the lower wall. Return the largest amount.",
  [(([1, 8, 6, 2, 5, 4, 8, 3, 7],), 49), (([1, 1],), 1), (([3],), 0)],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(1, 9))],),
  big=lambda r: ([r.randint(0, 10**4) for _ in range(200_000)],))

P("triples_to_zero", "def triples_to_zero(numbers):",
  "Return all different triples of values from three different positions whose sum is 0. Each triple is a list. The order of the triples and of the values in them does not matter.",
  [(([-1, 0, 1, 2, -1, -4],), [[-1, -1, 2], [-1, 0, 1]]), (([0, 0, 0, 0],), [[0, 0, 0]]), (([1, 2],), [])],
  small=lambda r: ([r.randint(-4, 4) for _ in range(r.randint(0, 9))],),
  big=lambda r: ([r.randint(-10**6, 10**6) for _ in range(1500)],), seconds=4,
  accept=lambda a, got, want: isinstance(got, list) and sorted(map(sorted, got)) == sorted(map(sorted, want)))

P("merge_into", "def merge_into(first, m, second):",
  "first holds m sorted values, followed by exactly as many zeros as second has values. second is sorted. Merge second into first, so that first is sorted. Change first in place and return nothing.",
  [(([1, 4, 7, 0, 0], 3, [2, 9]), [1, 2, 4, 7, 9]), (([0], 0, [3]), [3]), (([1], 1, []), [1])],
  small=lambda r: (lambda a, b: (a + [0] * len(b), len(a), b))(sorted(r.randint(-5, 9) for _ in range(r.randint(0, 5))), sorted(r.randint(-5, 9) for _ in range(r.randint(0, 5)))),
  big=lambda r: (sorted(r.randint(1, 10**9) for _ in range(100_000)) + [0] * 100_000, 100_000, sorted(r.randint(1, 10**9) for _ in range(100_000))), inplace=0)

P("rain", "def rain(heights):",
  "heights[i] is the height of a column of width 1. After rain, water stands between higher columns. Return how many units of water stay.",
  [(([3, 0, 2, 0, 4],), 7), (([1, 2, 3],), 0), (([],), 0), (([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1],), 6)],
  small=lambda r: ([r.randint(0, 5) for _ in range(r.randint(0, 9))],),
  big=lambda r: ([r.randint(0, 10**5) for _ in range(200_000)],))
