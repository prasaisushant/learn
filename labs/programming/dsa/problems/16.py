P("binary_search", "def binary_search(nums, target):",
  "nums is sorted, without duplicates. Return the position of target, or -1.",
  [(([2, 5, 8, 12, 16, 23, 38], 23), 5), (([2, 5, 8], 6), -1), (([], 1), -1), (([4], 4), 0), (([1, 3], 3), 1)],
  small=lambda r: (sorted(r.sample(range(12), r.randint(0, 8))), r.randint(-1, 12)),
  big=lambda r: (list(range(0, 2_000_000, 2)), 1_999_999), reads=200)

P("first_and_last", "def first_and_last(nums, target):",
  "nums is sorted and may contain duplicates. Return the first and the last position of target as a list, or [-1, -1].",
  [(([1, 3, 3, 3, 7, 9], 3), [1, 3]), (([1, 3], 2), [-1, -1]), (([], 0), [-1, -1]), (([5, 5], 5), [0, 1])],
  small=lambda r: (sorted(r.randint(0, 5) for _ in range(r.randint(0, 9))), r.randint(-1, 6)),
  big=lambda r: ([1] * 300_000 + [7] * 400_000 + [9] * 300_000, 7), reads=200)

def _turned(r):
    n = sorted(r.sample(range(14), r.randint(1, 9))); k = r.randrange(len(n))
    return (n[k:] + n[:k], r.randint(0, 13))

P("find_rotated", "def find_rotated(nums, target):",
  "A sorted list without duplicates was cut at one place, and the two parts were exchanged. Return the position of target, or -1.",
  [(([15, 18, 2, 3, 6, 12], 3), 3), (([15, 18, 2, 3, 6, 12], 18), 1), (([15, 18, 2, 3], 4), -1), (([1, 2, 3], 3), 2), (([3, 1], 1), 1)],
  small=_turned, big=lambda r: (list(range(700_000, 1_000_000)) + list(range(700_000)), 699_999), reads=200)

P("find_peak", "def find_peak(nums):",
  "Neighbours are never equal. Return a position whose value is larger than its neighbours. Outside of the list, everything counts as smaller. If there are several, any of them is right.",
  [(([1, 4, 6, 3],), 2), (([1, 2, 3],), 2), (([3, 2, 1],), 0), (([5],), 0)],
  small=lambda r: ((lambda n: [x for i, x in enumerate(n) if i == 0 or n[i - 1] != x])([r.randint(0, 9) for _ in range(r.randint(1, 9))]),),
  big=lambda r: (list(range(1_000_000)),),
  accept=lambda a, got, want: type(got) is int and 0 <= got < len(a[0]) and all(j < 0 or j >= len(a[0]) or a[0][j] < a[0][got] for j in (got - 1, got + 1)), reads=200)

P("in_table", "def in_table(table, target):",
  "Each row of the table is sorted, and each row begins with a larger number than the last one of the row above. Is target in the table?",
  [(([[1, 3, 5], [7, 9, 11], [20, 30, 40]], 9), True), (([[1, 3, 5], [7, 9, 11]], 6), False), (([[1]], 1), True)],
  small=lambda r: (lambda h, w, n: ([n[i * w:i * w + w] for i in range(h)], r.randint(0, 20)))(*(lambda h, w: (h, w, sorted(r.sample(range(21), h * w))))(r.randint(1, 4), r.randint(1, 5))),
  big=lambda r: ([list(range(i * 1000, i * 1000 + 1000)) for i in range(1000)], 999_999), reads=200)

P("median_of_two", "def median_of_two(a, b):",
  "Two sorted lists, not both empty. Return the median of all numbers together, as if they were in one sorted list: the middle one, or the average of the two in the middle. Do not merge them.",
  [(([1, 3], [2]), 2), (([1, 2], [3, 4]), 2.5), (([], [5]), 5), (([1, 2, 5], []), 2), (([1, 1, 9], [2, 3, 4, 10]), 3)],
  small=lambda r: (lambda n, i: (sorted(n[:i]), sorted(n[i:])))(*(lambda n: (n, r.randint(0, len(n))))([r.randint(0, 12) for _ in range(r.randint(1, 11))])),
  big=lambda r: (list(range(500_000)), list(range(250_000, 1_000_000))), reads=200)
