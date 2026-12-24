P("longest_growing", "def longest_growing(nums):",
  "Strike out numbers until the rest grows strictly. How long can the rest be?",
  [(([10, 9, 2, 5, 3, 7, 101, 18],), 4), (([7, 7, 7],), 1), (([],), 0), (([0, 1, 0, 3, 2, 3],), 4)],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 10))],), big=lambda r: ([r.randint(0, 10**9) for _ in range(100_000)],))

P("best_trades", "def best_trades(prices):",
  "You own at most one share. You may buy and sell as often as you like, but after a sale you must wait for one day before you buy again. Return the greatest profit.",
  [(([1, 2, 3, 0, 2],), 3), (([5, 4, 3],), 0), (([1, 4],), 3), (([1, 2, 4],), 3)],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(1, 9))],), big=lambda r: ([r.randint(0, 1000) for _ in range(100_000)],))

P("burst", "def burst(balloons):",
  "If you burst a balloon, you get its number times the numbers of its left and right neighbour (missing neighbours count as 1). Then the neighbours move together. Return the greatest sum if you burst all.",
  [(([3, 1, 5, 8],), 167), (([1, 5],), 10), (([],), 0), (([4],), 4)],
  small=lambda r: ([r.randint(0, 6) for _ in range(r.randint(0, 6))],), big=lambda r: ([r.randint(1, 100) for _ in range(120)],), seconds=4)

P("can_win", "def can_win(n, moves):",
  "There are n sweets on a pile. Two players take turns, and each takes as many as one of the numbers in moves. Whoever cannot take any more loses. Both play perfectly. Does the first player win?",
  [((7, [1, 3, 4]), False), ((6, [1, 2]), False), ((5, [1, 2]), True), ((0, [1]), False), ((1, [2]), False)],
  small=lambda r: (r.randint(0, 20), sorted(r.sample(range(1, 8), r.randint(1, 4)))), big=lambda r: (50_000, sorted(r.sample(range(1, 60), 20))))

P("loot_tree", "def loot_tree(root):",
  "The houses form a tree. Two houses that are directly connected must not both be robbed. Return the greatest sum. No value is negative.",
  [(([3, 2, 3, None, 3, None, 1],), 7), (([3, 4, 5, 1, 3, None, 1],), 9), (([],), 0), (([4, 1, None, 2, None, 3],), 7)],
  small=lambda r: (structures.random_tree(r, [r.randint(0, 9) for _ in range(r.randint(0, 9))]),), big=lambda r: (list(range(60_000)),), takes=("tree",))

P("shortest_round", "def shortest_round(dist):",
  "dist[a][b] is the distance from place a to place b. Begin at place 0, visit each place exactly once, and return to 0. Return the shortest length.",
  [(([[0, 10, 15, 20], [10, 0, 35, 25], [15, 35, 0, 30], [20, 25, 30, 0]],), 80), (([[0, 5], [7, 0]],), 12), (([[0]],), 0)],
  small=lambda r: (lambda n: ([[0 if a == b else r.randint(1, 20) for b in range(n)] for a in range(n)],))(r.randint(1, 6)),
  big=lambda r: ([[0 if a == b else r.randint(1, 99) for b in range(13)] for a in range(13)],), seconds=5)
