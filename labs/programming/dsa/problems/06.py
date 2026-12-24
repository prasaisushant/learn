P("pair_with_sum", "def pair_with_sum(prices, target):",
  "Return the positions [i, j] with i < j of two values of the list prices that add up to target. If there are several pairs, return any. If there is none, return [].",
  [(([350, 420, 290, 510], 710), [1, 2]), (([5, 5], 10), [0, 1]), (([5, 1], 10), []), (([], 3), [])],
  small=lambda r: ([r.randint(-5, 9) for _ in range(r.randint(0, 7))], r.randint(-3, 14)),
  big=lambda r: ([r.randint(1, 10**9) * 2 for _ in range(200_000)], 7),
  accept=lambda a, got, want: got == want if not want else (isinstance(got, (list, tuple)) and len(got) == 2 and 0 <= got[0] < got[1] < len(a[0]) and a[0][got[0]] + a[0][got[1]] == a[1]))

P("group_mixed_names", "def group_mixed_names(words):",
  "Two words belong together if they consist of the same letters, each the same number of times. Return a list of the groups. The order of the groups and of the words in them does not matter.",
  [((["tea", "eat", "latte", "ate"],), [["tea", "eat", "ate"], ["latte"]]), (([],), []), ((["", ""],), [["", ""]])],
  small=lambda r: (["".join(r.choice("ab") for _ in range(r.randint(0, 3))) for _ in range(r.randint(0, 7))],),
  big=lambda r: (["".join(r.choice("abcdefgh") for _ in range(8)) for _ in range(40_000)],),
  accept=lambda a, got, want: isinstance(got, list) and sorted(map(sorted, got)) == sorted(map(sorted, want)))

P("first_single", "def first_single(text):",
  "Return the position of the first character of text that occurs only once, or -1.",
  [(("tomato",), 2), (("aabb",), -1), (("",), -1)],
  small=lambda r: ("".join(r.choice("abcd") for _ in range(r.randint(0, 7))),),
  big=lambda r: ("abcdefghijklmnopqrstuvwxy" * 8000 + "z",))

P("same_pattern", "def same_pattern(first, second):",
  "Return True if the characters of first can be replaced so that second comes out. Each character always becomes the same one, and two different characters never become the same.",
  [(("egg", "add"), True), (("foo", "bar"), False), (("ab", "aa"), False), (("", ""), True), (("a", "ab"), False)],
  small=lambda r: ("".join(r.choice("abc") for _ in range(r.randint(1, 5))), "".join(r.choice("abc") for _ in range(r.randint(1, 5)))) if r.random() < .3 else (lambda n: ("".join(r.choice("abc") for _ in range(n)), "".join(r.choice("xyz") for _ in range(n))))(r.randint(0, 4)),
  big=lambda r: ("abcd" * 50_000, "wxyz" * 50_000))
