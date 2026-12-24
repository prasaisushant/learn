P("is_mirror", "def is_mirror(text):",
  "Return True if text reads the same from both sides. Only letters and digits count, and capital and small letters are the same.",
  [(("Never odd or even",), True), (("coffee",), False), ((" ,",), True), (("0P",), False)],
  small=lambda r: ("".join(r.choice("aAbB1 ,") for _ in range(r.randint(0, 7))),),
  big=lambda r: ("ab ,Ba" * 40_000,))

P("longest_mirror", "def longest_mirror(text):",
  "Return the longest piece of text (without gaps) that reads the same from both sides. If several are equally long, return any of them.",
  [(("banana",), "anana"), (("abbc",), "bb"), (("a",), "a"), (("",), "")],
  small=lambda r: ("".join(r.choice("abc") for _ in range(r.randint(0, 9))),),
  big=lambda r: ("".join(r.choice("ab") for _ in range(2000)),), seconds=1,
  accept=lambda a, got, want: isinstance(got, str) and len(got) == len(want) and got in a[0] and got == got[::-1])

P("shorten", "def shorten(text):",
  "Replace each block of equal characters by the character and its number: aaabcc becomes a3b1c2. Return the new text, or the old one if the new one is not shorter.",
  [(("aaabcc",), "aaabcc"), (("aaaabbb",), "a4b3"), (("",), ""), (("abc",), "abc"), (("aaaaaaaaaaaa",), "a12")],
  small=lambda r: ("".join(r.choice("ab") * r.randint(1, 5) for _ in range(r.randint(0, 4))),),
  big=lambda r: ("a" * 100_000 + "ab" * 50_000,))

P("read_number", "def read_number(text):",
  "Read a whole number at the start of text, without int(). Skip spaces at the start, then allow one + or -, then read digits until something else comes. Without digits, return 0.",
  [(("  -42 cups",), -42), (("4193",), 4193), (("cups 7",), 0), (("+-3",), 0), (("",), 0), (("-",), 0), (("007",), 7)],
  small=lambda r: ("".join(r.choice(" +-0123a") for _ in range(r.randint(0, 6))),),
  big=lambda r: (" " * 100_000 + "123",))

P("shared_beginning", "def shared_beginning(words):",
  "Return the longest text with which all words of the list begin. The list has at least one word.",
  [((["station-1", "station-22", "stadium"],), "sta"), ((["tea", "coffee"],), ""), ((["tea"],), "tea"), ((["ab", "a"],), "a")],
  small=lambda r: (["".join(r.choice("ab") for _ in range(r.randint(0, 5))) for _ in range(r.randint(1, 4))],),
  big=lambda r: (["a" * 1000 + str(i) for i in range(200)],))
