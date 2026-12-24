_mixed = lambda r: ([r.randint(-20, 20) for _ in range(r.randint(0, 12))],)

P("merge_sort", "def merge_sort(nums):",
  "Return a new sorted list. Do not use sorted() or sort(). nums stays as it is.",
  [(([5, 2, 4, 1, 3],), [1, 2, 3, 4, 5]), (([],), []), (([2, 1, 2],), [1, 2, 2]), (([7],), [7])],
  small=_mixed, big=lambda r: ([r.randint(0, 10**6) for _ in range(50_000)],), seconds=3)

P("quick_sort", "def quick_sort(nums):",
  "Sort the list in place. Do not use sorted() or sort(). The tests contain long lists that are sorted, sorted the wrong way round, and full of equal values.",
  [(([5, 2, 4, 1, 3],), [1, 2, 3, 4, 5]), (([],), []), (([2, 1, 2],), [1, 2, 2]), ((list(range(20_000)),), list(range(20_000))), ((list(range(20_000, 0, -1)),), list(range(1, 20_001))), (([1] * 20_000,), [1] * 20_000)],
  small=_mixed, big=lambda r: ([r.randint(0, 10**6) for _ in range(50_000)],), inplace=0, seconds=3)

P("counting_sort", "def counting_sort(nums, top):",
  "All numbers lie between 0 and top. Return a sorted list in O(n + top), without comparing two numbers.",
  [(([3, 1, 0, 3, 2], 3), [0, 1, 2, 3, 3]), (([], 5), []), (([0], 0), [0])],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 12))], 9), big=lambda r: ([r.randint(0, 100) for _ in range(300_000)], 100))

P("kth_largest", "def kth_largest(nums, k):",
  "Return the k-th largest number (k = 1 is the largest). Equal numbers count several times. Do not sort the whole list.",
  [(([3, 2, 1, 5, 6, 4], 2), 5), (([3, 2, 3, 1, 2, 4, 5, 5, 6], 4), 4), (([1], 1), 1)],
  small=lambda r: (lambda n: (n, r.randint(1, len(n))))([r.randint(-9, 9) for _ in range(r.randint(1, 12))]),
  big=lambda r: ([r.randint(0, 3) for _ in range(100_000)], 50_000))

P("wrong_pairs", "def wrong_pairs(nums):",
  "How many pairs stand in the wrong order, so that the larger number comes before the smaller one?",
  [(([2, 4, 1, 3],), 3), (([1, 2, 3],), 0), (([3, 2, 1],), 3), (([1, 1],), 0), (([],), 0)],
  small=_mixed, big=lambda r: (list(range(50_000, 0, -1)),), seconds=3)

P("insertion_sort", "def insertion_sort(a):",
  "Sort the list in place with insertion sort. The large test is almost sorted.",
  [(([5, 2, 4, 1],), [1, 2, 4, 5]), (([],), []), (([2, 1, 2],), [1, 2, 2])],
  small=_mixed, big=lambda r: (list(range(1, 100_000)) + [0],), inplace=0)
