P("rotate_right", "def rotate_right(items, k):",
  "Move each value of the list items k places to the right. What falls out at the end comes back at the front. Change the list in place and return nothing. k can be larger than the list.",
  [(([1, 2, 3, 4, 5], 2), [4, 5, 1, 2, 3]), (([1, 2], 3), [2, 1]), (([], 4), []), (([7], 0), [7])],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 7))], r.randint(0, 20)),
  big=lambda r: (list(range(200_000)), 99_999), inplace=0)

P("add_one", "def add_one(digits):",
  "digits holds the digits of a whole number, the first one on the left. Return the digits of the number plus one.",
  [(([1, 2, 9],), [1, 3, 0]), (([9, 9],), [1, 0, 0]), (([0],), [1])],
  small=lambda r: ([int(c) for c in str(r.choice([r.randint(0, 9999), 10 ** r.randint(0, 5) - 1]))],),
  big=lambda r: ([9] * 200_000,))

P("leaders", "def leaders(numbers):",
  "A value is a leader if it is larger than every value to its right. The last value is always one. Return all leaders in the order of the list.",
  [(([16, 17, 4, 3, 5, 2],), [17, 5, 2]), (([1, 2, 3],), [3]), (([],), []), (([4, 4],), [4])],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))],),
  big=lambda r: (list(range(200_000, 0, -1)),))

P("first_missing", "def first_missing(numbers):",
  "Return the smallest whole number larger than 0 that does not occur in the list numbers. The list can hold negative values and duplicates. You may change it.",
  [(([3, 4, -1, 1],), 2), (([1, 2, 0],), 3), (([7, 8],), 1), (([],), 1), (([1, 1],), 2)],
  small=lambda r: ([r.randint(-3, 8) for _ in range(r.randint(0, 8))],),
  big=lambda r: (lambda a: (r.shuffle(a), (a,))[1])(list(range(1, 200_001))))
