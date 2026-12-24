P("fewest_coins", "def fewest_coins(coins, amount):",
  "There are as many of each coin as you like. How few coins make exactly the amount? If it is impossible, return -1.",
  [(([1, 3, 4], 6), 2), (([3, 5], 9), 3), (([2], 3), -1), (([1], 0), 0), (([1, 2, 5], 11), 3)],
  small=lambda r: (r.sample(range(1, 9), r.randint(1, 4)), r.randint(0, 14)), big=lambda r: ([3, 7, 11, 24, 37], 20_000), seconds=3)

P("best_loot", "def best_loot(values):",
  "Choose numbers so that no two of them stand side by side, and their sum is as large as possible. Return the sum. No number is negative.",
  [(([2, 7, 9, 3, 1],), 12), (([1, 2, 3, 1],), 4), (([2, 1, 1, 2],), 4), (([],), 0), (([5],), 5)],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 9))],), big=lambda r: ([r.randint(0, 100) for _ in range(100_000)],))

P("best_piece", "def best_piece(nums):",
  "Return the largest sum of a piece without gaps. The piece has at least one number.",
  [(([-2, 1, -3, 4, -1, 2, 1, -5, 4],), 6), (([-3, -1, -2],), -1), (([5],), 5), (([5, 4, -1, 7, 8],), 23)],
  small=lambda r: ([r.randint(-6, 6) for _ in range(r.randint(1, 9))],), big=lambda r: ([r.randint(-100, 100) for _ in range(100_000)],))

P("decode_ways", "def decode_ways(digits):",
  "A = 1, B = 2, ... Z = 26. The digits were written without spaces. In how many ways can they be read as letters? A number never begins with 0.",
  [(("12",), 2), (("226",), 3), (("06",), 0), (("10",), 1), (("2101",), 1), (("27",), 1)],
  small=lambda r: ("".join(r.choice("01226") for _ in range(r.randint(1, 9))),), big=lambda r: ("1" * 3000,))

P("can_split", "def can_split(text, words):",
  "Can the text be cut completely into words from the list? Each word may be used several times.",
  [(("milktea", ["milk", "tea"]), True), (("teatime", ["tea", "tim"]), False), (("catsandog", ["cats", "dog", "sand", "and", "cat"]), False), (("aaab", ["a", "aa", "aab"]), True)],
  small=lambda r: ("".join(r.choice("ab") for _ in range(r.randint(1, 9))), list({"".join(r.choice("ab") for _ in range(r.randint(1, 3))) for _ in range(r.randint(1, 3))})),
  big=lambda r: ("a" * 2000 + "b", ["a" * k for k in range(1, 11)]))
