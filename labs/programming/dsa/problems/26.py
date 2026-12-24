def _links(r, n, m):
    out = set()
    for _ in range(m):
        a, b = r.randrange(n), r.randrange(n)
        if a != b and (b, a) not in out: out.add((a, b))
    return [list(x) for x in out]
def _graph(r, top=8):
    n = r.randint(1, top); return n, _links(r, n, r.randint(0, n + 2))

P("groups", "def groups(n, links):",
  "There are n nodes, 0 to n - 1. Each link [a, b] can be used in both directions. Into how many groups do the nodes fall, if everybody who can reach each other belongs together?",
  [((5, [[0, 1], [1, 2], [3, 4]]), 2), ((3, []), 3), ((1, []), 1), ((3, [[0, 1], [1, 2], [2, 0]]), 1)],
  small=_graph, big=lambda r: (100_000, [[i, i + 1] for i in range(99_999) if i % 1000]))

P("fewest_steps", "def fewest_steps(n, links, start, goal):",
  "Links can be used in both directions. Return how many links the shortest way from start to goal has, or -1.",
  [((6, [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]], 0, 4), 3), ((2, [], 0, 1), -1), ((2, [[0, 1]], 1, 1), 0), ((5, [[0, 1], [0, 4], [1, 2], [2, 3], [3, 4]], 0, 2), 2)],
  small=lambda r: (lambda n, l: (n, l, r.randrange(n), r.randrange(n)))(*_graph(r)),
  # a chain of diamonds: whoever marks a node too late doubles the queue at each one
  big=lambda r: (60_000, [x for i in range(0, 59_997, 3) for x in ([i, i + 1], [i, i + 2], [i + 1, i + 3], [i + 2, i + 3])], 0, 59_997))

P("opens_all", "def opens_all(rooms):",
  "rooms[i] is the list of keys that lie in room i. Room 0 is open, all others are locked. Can you get into every room?",
  [(([[1], [2], [3], []],), True), (([[1, 3], [3, 0, 1], [2], [0]],), False), (([[]],), True)],
  small=lambda r: (lambda n: ([[r.randrange(n) for _ in range(r.randint(0, 2))] for _ in range(n)],))(r.randint(1, 7)), big=lambda r: ([[i + 1] for i in range(99_999)] + [[]],))

P("is_tree", "def is_tree(n, links):",
  "Are the n nodes and the links (no link twice) a tree? That means: everybody can reach everybody, and there is no circle.",
  [((5, [[0, 1], [0, 2], [0, 3], [1, 4]]), True), ((5, [[0, 1], [1, 2], [2, 3], [1, 3], [1, 4]]), False), ((1, []), True), ((4, [[0, 1], [1, 2], [2, 0]]), False)],
  small=lambda r: (lambda n: (n, [[i, r.randrange(i)] for i in range(1, n)] if r.random() < .5 else _links(r, n, n - 1)))(r.randint(1, 7)), big=lambda r: (100_000, [[i, i + 1] for i in range(99_999)]))

P("word_ladder", "def word_ladder(start, goal, words):",
  "In each step you may change one letter, and each new word must be in words. Return how many words the shortest row from start to goal has (both counted), or 0. All words are equally long.",
  [(("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]), 5), (("hit", "cog", ["hot", "dot"]), 0), (("a", "c", ["a", "b", "c"]), 2)],
  small=lambda r: (lambda w: (w(), w(), sorted({w() for _ in range(12)})))(lambda: "".join(r.choice("abc") for _ in range(3))),
  big=lambda r: ("aaaaaa", "dddddd", [a + b + c + d + e + f for a in "abcd" for b in "abcd" for c in "abcd" for d in "abcd" for e in "abcd" for f in "abcd"]))
