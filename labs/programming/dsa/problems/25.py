def _w(r, n=4): return "".join(r.choice("abc") for _ in range(r.randint(1, n)))

P("Trie", "class Trie:",
  "add(word) stores a word. has(word) says whether exactly this word was stored. begins(start) says whether any stored word begins with start. Each in O(length).",
  [(([("Trie", ()), ("add", ("tea",)), ("add", ("team",)), ("has", ("tea",)), ("has", ("te",)), ("begins", ("te",)), ("begins", ("to",))]), [None, None, None, True, False, True, False])],
  small=lambda r: [("Trie", ())] + [(r.choice(["add", "add", "has", "begins"]), (_w(r),)) for _ in range(12)],
  big=lambda r: [("Trie", ())] + [("add", ("a" * 100 + format(i, "05d"),)) for i in range(10_000)] + [("begins", ("a" * 100 + "x",)), ("has", ("a" * 100 + "99999",))] * 5_000, design=True)

P("WordBook", "class WordBook:",
  "add(word) stores a word. find(pattern) says whether a stored word fits the pattern. A dot in the pattern stands for any one letter.",
  [(([("WordBook", ()), ("add", ("tea",)), ("add", ("milk",)), ("find", ("t.a",)), ("find", ("..",)), ("find", ("mil.",)), ("find", ("m.k",))]), [None, None, None, True, False, True, False])],
  small=lambda r: [("WordBook", ())] + [(lambda m: (m, ("".join("." if m == "find" and r.random() < .4 else c for c in _w(r)),)))(r.choice(["add", "find"])) for _ in range(12)],
  big=lambda r: [("WordBook", ())] + [("add", ("".join(r.choice("abcdefgh") for _ in range(8)),)) for _ in range(20_000)] + [("find", ("ab.d.fgh",))] * 2_000, design=True)

P("complete", "def complete(words, typed):",
  "words are different. After each letter of typed, propose the (at most) three words that are first in the alphabet among those that begin with what has been typed so far. Return a list of these lists.",
  [((["tea", "team", "toast", "tart", "ten"], "tea"), [["tart", "tea", "team"], ["tea", "team", "ten"], ["tea", "team"]]), ((["a"], "b"), [[]])],
  small=lambda r: (sorted({_w(r) for _ in range(r.randint(1, 8))}, key=lambda w: r.random()), _w(r)),
  big=lambda r: (list({"".join(r.choice("ab") for _ in range(12)) + str(i) for i in range(20_000)}), "ababababab" * 50))

def _grid(r, h, w, letters="abc"): return [[r.choice(letters) for _ in range(w)] for _ in range(h)]

P("find_words", "def find_words(grid, words):",
  "grid is a table of letters. A word can be read by going from cell to neighbouring cell (up, down, left, right), using each cell at most once per word. Return all words that can be found, sorted. words are different.",
  [(([["t", "e", "a"], ["o", "n", "m"], ["x", "x", "s"]], ["tea", "ten", "team", "toe", "mat"]), ["tea", "team", "ten"]), (([["a"]], ["a", "aa"]), ["a"])],
  small=lambda r: (_grid(r, r.randint(1, 3), r.randint(1, 3)), sorted({_w(r, 5) for _ in range(r.randint(1, 8))})),
  big=lambda r: (_grid(r, 12, 12, "ab"), ["ab" * 4 + "".join(r.choice("abc") for _ in range(3)) + str(i) for i in range(3_000)]), seconds=6)

P("route", "def route(rules, address):",
  "rules is a dictionary from a beginning (a text of 0 and 1, possibly empty) to a name. Return the name of the longest beginning that fits the address, or None.",
  [(({"": "internet", "10": "office", "1011": "lab"}, "10110001"), "lab"), (({"": "internet", "10": "office", "1011": "lab"}, "10010001"), "office"), (({"11": "a"}, "1011"), None)],
  small=lambda r: ({"".join(r.choice("01") for _ in range(r.randint(0, 4))): f"r{i}" for i in range(r.randint(0, 6))}, "".join(r.choice("01") for _ in range(6))),
  big=lambda r: ({format(i, "016b")[:r.randint(1, 16)]: str(i) for i in range(50_000)}, "0101010101010101"))
