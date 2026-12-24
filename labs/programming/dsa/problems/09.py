P("best_week", "def best_week(sales, k):",
  "Return the largest sum of k neighbouring values of the list sales. 1 <= k <= len(sales).",
  [(([2, 1, 5, 1, 3, 2], 3), 9), (([-4, -2], 1), -2), (([7], 1), 7)],
  small=lambda r: (lambda a: (a, r.randint(1, len(a))))([r.randint(-5, 9) for _ in range(r.randint(1, 8))]),
  big=lambda r: ([r.randint(-1000, 1000) for _ in range(200_000)], 100_000))

P("longest_different", "def longest_different(text):",
  "Return the length of the longest piece of text (without gaps) in which no character occurs twice.",
  [(("abcabcbb",), 3), (("bbbb",), 1), (("",), 0), (("pwwkew",), 3), (("abba",), 2)],
  small=lambda r: ("".join(r.choice("abcd") for _ in range(r.randint(0, 9))),),
  big=lambda r: ("".join(chr(200 + i) for i in range(5000)) * 40,))

P("shortest_enough", "def shortest_enough(sales, goal):",
  "All values are larger than 0. Return the length of the shortest piece of the list (without gaps) whose sum is at least goal, or 0 if there is none. goal is larger than 0.",
  [(([2, 3, 1, 2, 4, 3], 7), 2), (([1, 1], 5), 0), (([], 1), 0), (([9], 9), 1)],
  small=lambda r: ([r.randint(1, 9) for _ in range(r.randint(0, 8))], r.randint(1, 25)),
  big=lambda r: ([1] * 200_000, 100_000))

P("longest_two_kinds", "def longest_two_kinds(fruits):",
  "Return the length of the longest piece of the list (without gaps) that contains at most two different values.",
  [(([1, 2, 1],), 3), (([0, 1, 2, 2],), 3), (([],), 0), (([5, 5, 5],), 3)],
  small=lambda r: ([r.randint(0, 3) for _ in range(r.randint(0, 9))],),
  big=lambda r: ([1, 2] * 100_000,))

P("smallest_cover", "def smallest_cover(text, wanted):",
  "Return the shortest piece of text (without gaps) that contains every character of wanted, as often as it occurs there. Return an empty text if there is none. If several are equally short, any is fine. wanted is not empty.",
  [(("ADOBECODEBANC", "ABC"), "BANC"), (("a", "aa"), ""), (("a", "a"), "a"), (("", "x"), "")],
  small=lambda r: ("".join(r.choice("abc") for _ in range(r.randint(0, 10))), "".join(r.choice("abc") for _ in range(r.randint(1, 3)))),
  big=lambda r: ("a" * 100_000 + "b" + "c" * 60_000, "abc"),
  accept=lambda a, got, want: got == want if not want else (isinstance(got, str) and len(got) == len(want) and got in a[0] and all(got.count(c) >= a[1].count(c) for c in a[1])))

P("count_products_below", "def count_products_below(numbers, limit):",
  "All values are whole numbers larger than 0. Return how many pieces of the list (without gaps, at least one value) have a product smaller than limit.",
  [(([10, 5, 2, 6], 100), 8), (([1, 2, 3], 0), 0), (([1, 1], 2), 3)],
  small=lambda r: ([r.randint(1, 6) for _ in range(r.randint(0, 8))], r.randint(0, 40)),
  big=lambda r: ([1] * 100_000 + [r.randint(1, 9) for _ in range(100_000)], 10**6))
