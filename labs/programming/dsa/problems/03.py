P("best_profit", "def best_profit(prices):",
  "prices[i] is the price of a sack of beans on day i. Buy one sack on one day and sell it on a later day. Return the largest profit, or 0 if there is no profit.",
  [(([7, 2, 5, 1, 6, 4],), 5), (([9, 7, 4],), 0), (([],), 0), (([3],), 0)],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))],),
  big=lambda r: ([r.randint(0, 10**6) for _ in range(200_000)],))

P("longest_run", "def longest_run(numbers):",
  "Return the length of the longest run of whole numbers without a gap, such as 4, 5, 6, that can be made from the values of the list numbers. The order in the list does not matter.",
  [(([50, 4, 7, 6, 90, 5],), 4), (([1, 2, 2, 3],), 3), (([],), 0), (([8],), 1), (([0, -1, 1],), 3)],
  small=lambda r: ([r.randint(-6, 9) for _ in range(r.randint(0, 9))],),
  big=lambda r: (lambda a: (r.shuffle(a), (a,))[1])(list(range(100_000)) + [r.randint(0, 10**9) for _ in range(50_000)]))

P("most_wanted", "def most_wanted(orders):",
  "orders is a list with at least one drink. One drink makes up more than half of the list. Return it.",
  [((["tea", "latte", "latte"],), "latte"), ((["tea"],), "tea"), ((["a", "b", "a", "c", "a"],), "a")],
  small=lambda r: (lambda k, n: (lambda a: (r.shuffle(a), (a,))[1])(["x"] * k + [r.choice("abc") for _ in range(n)]))(r.randint(3, 6), r.randint(0, 2)),
  big=lambda r: (lambda a: (r.shuffle(a), (a,))[1])(["x"] * 100_001 + [r.choice("abc") for _ in range(100_000)]))
