P("days_until_warmer", "def days_until_warmer(temps):",
  "For each day, return how many days it takes until it is warmer than on this day. 0 if that never happens.",
  [(([18, 21, 20, 17, 19, 24],), [1, 4, 3, 1, 1, 0]), (([5, 5, 5],), [0, 0, 0]), (([],), [])],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 9))],),
  big=lambda r: (list(range(100_000, 0, -1)),))

P("next_larger_in_circle", "def next_larger_in_circle(nums):",
  "The numbers stand in a circle: after the last one comes the first one. For each number, return the next larger one, or -1.",
  [(([1, 2, 1],), [2, -1, 2]), (([5, 4, 3],), [-1, 5, 5]), (([7],), [-1])],
  small=lambda r: ([r.randint(0, 6) for _ in range(r.randint(1, 8))],),
  big=lambda r: (list(range(100_000, 0, -1)),))

P("largest_area", "def largest_area(heights):",
  "Bars of width 1 stand side by side. Return the area of the largest rectangle that fits into them.",
  [(([2, 4, 5, 3, 1],), 9), (([2, 2],), 4), (([3],), 3), (([],), 0), (([1, 0, 1],), 1)],
  small=lambda r: ([r.randint(0, 6) for _ in range(r.randint(0, 9))],),
  big=lambda r: (list(range(100_000)),))

P("remove_digits", "def remove_digits(number, k):",
  "number is a text of digits. Remove exactly k of them, so that the rest, in the same order, is as small as possible. Return it as a text without leading zeros (\"0\" if nothing is left).",
  [(("52819", 2), "219"), (("10200", 1), "200"), (("9", 1), "0"), (("1234", 2), "12"), (("112", 1), "11")],
  small=lambda r: (lambda s: (s, r.randint(0, len(s))))(str(r.randint(1, 10**r.randint(1, 7)))),
  big=lambda r: ("9" * 50_000 + "1" * 50_000, 50_000))

P("PriceSpan", "class PriceSpan:",
  "Each call of next(price) brings the price of a new day. It returns for how many days in a row, up to and including today, the price was at most as high as today.",
  [(([("PriceSpan", ())] + [("next", (p,)) for p in [100, 80, 60, 70, 65, 75, 85]]), [None, 1, 1, 1, 2, 1, 4, 6])],
  small=lambda r: [("PriceSpan", ())] + [("next", (r.randint(1, 9),)) for _ in range(r.randint(1, 10))],
  big=lambda r: [("PriceSpan", ())] + [("next", (i,)) for i in range(100_000)], design=True)
