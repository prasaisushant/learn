P("car_groups", "def car_groups(goal, places, speeds):",
  "Cars drive on a road with one lane to the place goal. Nobody can overtake: whoever catches up drives on behind the slower one, as one group. In how many groups do they arrive? Whoever catches up exactly at the goal belongs to the group too. All places are different and before the goal.",
  [((12, [10, 8, 0, 5, 3], [2, 4, 1, 1, 3]), 3), ((10, [3], [3]), 1), ((100, [0, 2, 4], [4, 2, 1]), 1), ((10, [], []), 0)],
  small=lambda r: (lambda n: (20, r.sample(range(20), n), [r.randint(1, 6) for _ in range(n)]))(r.randint(1, 7)),
  big=lambda r: (10**6, r.sample(range(10**6), 60_000), [r.randint(1, 100) for _ in range(60_000)]))

P("hidden_mix", "def hidden_mix(word, text):",
  "Does the text contain a piece without gaps that consists of exactly the letters of the word, in any order?",
  [(("tea", "steam"), True), (("ab", "acb"), False), (("aab", "cbaad"), True), (("abc", "ab"), False)],
  small=lambda r: ("".join(r.choice("abc") for _ in range(r.randint(1, 4))), "".join(r.choice("abc") for _ in range(r.randint(0, 9)))),
  big=lambda r: ("a" * 30_000 + "b", "a" * 100_000))

P("fewest_turns", "def fewest_turns(goal, forbidden):",
  "A lock has four wheels with the digits 0 to 9, and shows 0000. One turn moves one wheel by one, 9 and 0 are neighbours. If the lock shows a forbidden number, it is blocked. How few turns are needed to the goal? Return -1 if it is impossible.",
  [(("0202", ["0201", "0101", "0102", "1212", "2002"]), 6), (("0009", []), 1), (("8888", ["0000"]), -1), (("0000", []), 0)],
  small=lambda r: ("".join(str(r.randint(0, 9)) for _ in range(4)), ["".join(str(r.randint(0, 9)) for _ in range(4)) for _ in range(r.randint(0, 200))]), rounds=30, seconds=3)

P("first_day", "def first_day(blooms, bunches, size):",
  "Flower i blooms from day blooms[i] on. A bunch needs size flowers that stand side by side and bloom, and each flower belongs to one bunch at most. On which day can one make so many bunches for the first time? Return -1 if it is never possible.",
  [(([1, 10, 3, 10, 2], 3, 1), 3), (([1, 10, 3, 10, 2], 3, 2), -1), (([7, 7, 7, 7, 12, 7, 7], 2, 3), 12)],
  small=lambda r: ([r.randint(1, 12) for _ in range(r.randint(1, 9))], r.randint(1, 3), r.randint(1, 3)), big=lambda r: ([r.randint(1, 10**9) for _ in range(60_000)], 3_000, 10))
