P("common_beat", "def common_beat(periods):",
  "Jobs run every periods[i] minutes, and all have just started together. After how many minutes do they all start together again for the first time?",
  [(([4, 6],), 12), (([5],), 5), (([2, 3, 4],), 12), (([15, 25, 10],), 150)],
  small=lambda r: ([r.randint(1, 12) for _ in range(r.randint(1, 5))],), big=lambda r: ([r.randint(1, 10**9) for _ in range(300)],))

P("count_primes", "def count_primes(n):",
  "How many prime numbers are smaller than n?",
  [((10,), 4), ((0,), 0), ((2,), 0), ((3,), 1), ((100,), 25)],
  small=lambda r: (r.randint(0, 400),), big=lambda r: (2_000_000,), seconds=3)

P("column_name", "def column_name(n):",
  "Columns of a spreadsheet are called A, B, ... Z, AA, AB, ... Return the name of column n. The first one is 1.",
  [((1,), "A"), ((26,), "Z"), ((27,), "AA"), ((28,), "AB"), ((52,), "AZ"), ((701,), "ZY"), ((703,), "AAA")],
  small=lambda r: (r.randint(1, 20_000),), big=lambda r: (10**18,))

P("zeros_at_end", "def zeros_at_end(n):",
  "How many zeros are at the end of n! = 1 * 2 * ... * n?",
  [((3,), 0), ((5,), 1), ((10,), 2), ((25,), 6), ((0,), 0)],
  small=lambda r: (r.randint(0, 300),), big=lambda r: (10**15,))

P("ways_to_choose", "def ways_to_choose(n, k):",
  "In how many ways can k of n people be chosen? Return the remainder of the number when divided by 1_000_000_007.",
  [((5, 2), 10), ((4, 0), 1), ((3, 5), 0), ((100, 50), 538992043)],
  small=lambda r: (r.randint(0, 60), r.randint(0, 60)), big=lambda r: (200_000, 100_000 - r.randint(0, 99)), seconds=2)
