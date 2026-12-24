def _busy(r, n, top):
    p = sorted(r.sample(range(top), min(2 * n, top // 2 * 2)))
    return [[a, b] for a, b in zip(p[::2], p[1::2])]

P("common_gap", "def common_gap(a, b, length):",
  "a and b are the free times of two people as [begin, end], each list sorted and without overlaps. Return the earliest common time [begin, begin + length] in which both are free all the time, or an empty list.",
  [(([[10, 50], [60, 120], [140, 210]], [[0, 15], [60, 70]], 8), [60, 68]), (([[10, 50], [60, 120], [140, 210]], [[0, 15], [60, 70]], 12), []), (([], [[1, 5]], 2), []), (([[1, 5]], [[3, 8]], 2), [3, 5]), (([[0, 100]], [[1, 2], [50, 90]], 10), [50, 60])],
  small=lambda r: (_busy(r, r.randint(0, 5), 24), _busy(r, r.randint(0, 5), 24), r.randint(1, 6)), big=lambda r: (_busy(r, 50_000, 10**6), _busy(r, 50_000, 10**6), 10**6))

P("all_free", "def all_free(calendars):",
  "Each calendar contains the appointments of one person as [begin, end], sorted. Return all pieces of time in which nobody has an appointment, between the first and the last appointment of all, as [begin, end], in order.",
  [(([[[1, 2], [5, 6]], [[1, 3]], [[4, 10]]],), [[3, 4]]), (([[[1, 3], [6, 7]], [[2, 4]], [[2, 5], [9, 12]]],), [[5, 6], [7, 9]]), (([[[1, 5]]],), []), (([[[1, 2]], [[2, 4]]],), [])],
  small=lambda r: ([_busy(r, r.randint(0, 3), 20) for _ in range(r.randint(1, 4))],), big=lambda r: ([_busy(r, 2_000, 10**6) for _ in range(30)],))
