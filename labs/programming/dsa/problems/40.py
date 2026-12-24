_t = lambda r, letters, low, high: "".join(r.choice(letters) for _ in range(r.randint(low, high)))

P("find_text", "def find_text(text, pattern):",
  "Return the first place where the pattern begins in the text, or -1. The pattern has at least one letter. Read the text letter by letter, without find, index, in or slices.",
  [(("teatime", "time"), 3), (("aaab", "ab"), 2), (("abc", "x"), -1), (("ab", "abc"), -1), (("aabaaabaaac", "aabaaac"), 4)],
  small=lambda r: (_t(r, "ab", 0, 14), _t(r, "ab", 1, 4)), big=lambda r: ("a" * 100_000 + "b", "a" * 50_000 + "b"))

P("all_places", "def all_places(text, pattern):",
  "Return all places where the pattern begins in the text. They may overlap. Read the text letter by letter, without slices. The pattern has at least one letter.",
  [(("aaaa", "aa"), [0, 1, 2]), (("abcabc", "bc"), [1, 4]), (("abc", "d"), [])],
  small=lambda r: (_t(r, "ab", 0, 14), _t(r, "ab", 1, 3)), big=lambda r: ("a" * 100_000, "a" * 50_000))

P("is_repeated", "def is_repeated(text):",
  "Can the text be made by writing one shorter text several times? The text has at least one letter.",
  [(("abab",), True), (("aba",), False), (("abcabcabc",), True), (("a",), False), (("aabaab",), True)],
  small=lambda r: (_t(r, "ab", 1, 4) * r.randint(1, 3),), big=lambda r: ("a" * 100_000 + "b",))

P("mirror_in_front", "def mirror_in_front(text):",
  "You may only add letters in front. Return the shortest text that reads the same from both sides.",
  [(("aacecaaa",), "aaacecaaa"), (("abcd",), "dcbabcd"), (("",), ""), (("aba",), "aba")],
  small=lambda r: (_t(r, "abc", 0, 9),), big=lambda r: ("a" * 50_000 + "b" + "a" * 49_999,))

P("longest_twice", "def longest_twice(text):",
  "Return the length of the longest part that occurs at least twice in the text. The two places may overlap.",
  [(("banana",), 3), (("abcd",), 0), (("aaaa",), 3), (("",), 0)],
  small=lambda r: (_t(r, "abc", 0, 12),), big=lambda r: (_t(r, "ab", 4_000, 4_000) + _t(r, "ab", 1_500, 1_500) * 2,), seconds=4)

P("prefix_table", "def prefix_table(pattern):",
  "For each place i: how long is the longest beginning of pattern[:i + 1] that is also its end, but not the whole piece? Return the list.",
  [(("ABABC",), [0, 0, 1, 2, 0]), (("aaaa",), [0, 1, 2, 3]), (("a",), [0]), (("aabaaac",), [0, 1, 0, 1, 2, 2, 0])],
  small=lambda r: (_t(r, "ab", 1, 12),), big=lambda r: (("a" * 1000 + "b") * 100,))
