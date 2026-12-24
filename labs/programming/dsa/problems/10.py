P("RangeSum", "class RangeSum:",
  "RangeSum(numbers) prepares a list. between(i, j) returns the sum of the values from position i to position j, both included. There are very many calls of between.",
  [(([("RangeSum", ([3, 1, 4, 1, 5],)), ("between", (1, 3)), ("between", (0, 4)), ("between", (2, 2))]), [None, 6, 14, 4])],
  small=lambda r: (lambda a: [("RangeSum", (a,))] + [("between", (lambda x: (x[0], x[1]))(sorted((r.randrange(len(a)), r.randrange(len(a)))))) for _ in range(5)])([r.randint(-9, 9) for _ in range(r.randint(1, 8))]),
  big=lambda r: [("RangeSum", ([1] * 50_000,))] + [("between", (i, 49_999 - i)) for i in range(20_000)], design=True)

P("count_sums", "def count_sums(numbers, goal):",
  "Return how many pieces of the list (without gaps, at least one value) have exactly the sum goal. Values can be negative.",
  [(([1, 1, 1], 2), 2), (([1, 2, 3], 3), 2), (([1, -1, 0], 0), 3), (([], 0), 0)],
  small=lambda r: ([r.randint(-3, 3) for _ in range(r.randint(0, 9))], r.randint(-4, 5)),
  big=lambda r: ([r.randint(-3, 3) for _ in range(200_000)], 2))

P("product_of_others", "def product_of_others(numbers):",
  "Return a list in which each place holds the product of all other values. Do not use division. The list has at least two values.",
  [(([1, 2, 3, 4],), [24, 12, 8, 6]), (([0, 5],), [5, 0]), (([0, 0, 2],), [0, 0, 0])],
  small=lambda r: ([r.randint(-3, 4) for _ in range(r.randint(2, 7))],),
  big=lambda r: ([r.choice([1, -1]) for _ in range(200_000)],))

P("busiest_hour", "def busiest_hour(shifts, hours):",
  "Each shift is a pair (start, end): the person works from hour start up to, but not including, hour end. 0 <= start < end <= hours. Return a list with the number of people for each hour from 0 to hours - 1.",
  [(([(0, 3), (1, 4)], 5), [1, 2, 2, 1, 0]), (([], 2), [0, 0])],
  small=lambda r: (lambda h: ([(lambda s: (s, r.randint(s + 1, h)))(r.randrange(h)) for _ in range(r.randint(0, 5))], h))(r.randint(1, 8)),
  big=lambda r: ([(r.randint(0, 40_000), r.randint(50_000, 100_000)) for _ in range(100_000)], 100_000))

P("longest_balance", "def longest_balance(days):",
  "days contains only 0 and 1. Return the length of the longest piece (without gaps) with as many zeros as ones.",
  [(([0, 1, 0],), 2), (([0, 0, 1, 1, 0],), 4), (([1, 1],), 0), (([],), 0)],
  small=lambda r: ([r.randint(0, 1) for _ in range(r.randint(0, 10))],),
  big=lambda r: ([r.randint(0, 1) for _ in range(200_000)],))
