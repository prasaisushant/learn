P("best_pack", "def best_pack(weights, values, limit):",
  "Thing i weighs weights[i] and is worth values[i]. Each exists once, and cannot be divided. Return the greatest value that fits into the limit.",
  [(([6, 5, 5], [30, 24, 24], 10), 48), (([1, 3, 4, 5], [1, 4, 5, 7], 7), 9), (([5], [10], 4), 0), (([], [], 5), 0)],
  small=lambda r: (lambda n: ([r.randint(1, 8) for _ in range(n)], [r.randint(0, 9) for _ in range(n)], r.randint(0, 18)))(r.randint(0, 7)),
  big=lambda r: ([r.randint(1, 100) for _ in range(100)], [r.randint(1, 100) for _ in range(100)], 5000), seconds=3)

P("equal_halves", "def equal_halves(nums):",
  "All numbers are larger than 0. Can they be divided into two groups with the same sum?",
  [(([1, 5, 11, 5],), True), (([1, 2, 3, 5],), False), (([2, 2],), True), (([1],), False)],
  small=lambda r: ([r.randint(1, 9) for _ in range(r.randint(1, 8))],), big=lambda r: ([r.randint(1, 100) * 2 for _ in range(199)] + [2],))

P("ways_to_pay", "def ways_to_pay(coins, amount):",
  "There are as many of each coin as you like. How many different selections make exactly the amount? The order does not count.",
  [((([1, 2, 5]), 5), 4), (([2], 3), 0), (([3], 0), 1), (([1, 2], 3), 2)],
  small=lambda r: (r.sample(range(1, 9), r.randint(1, 4)), r.randint(0, 14)), big=lambda r: ([1, 2, 5, 10, 20, 50, 100, 200], 10_000))

P("plus_minus", "def plus_minus(nums, target):",
  "Write + or - in front of each number. In how many ways is the result target? No number is negative.",
  [(([1, 1, 1, 1, 1], 3), 5), (([1], 1), 1), (([1], 2), 0), (([0, 1], 1), 2)],
  small=lambda r: ([r.randint(0, 5) for _ in range(r.randint(1, 8))], r.randint(-8, 8)), big=lambda r: ([2 * r.randint(0, 25) for _ in range(100)], 10))

P("last_stone", "def last_stone(stones):",
  "Take any two stones and knock them together. Equal ones break, otherwise the difference is left of the heavier one. Go on until at most one is left. Return its smallest possible weight, or 0.",
  [(([2, 7, 4, 1, 8, 1],), 1), (([31, 26, 33, 21, 40],), 5), (([3],), 3), (([1, 1],), 0)],
  small=lambda r: ([r.randint(1, 9) for _ in range(r.randint(1, 7))],), big=lambda r: ([r.randint(1, 100) for _ in range(150)],))
