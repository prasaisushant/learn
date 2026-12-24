def _rules(r, n, m, circle=.4):
    order = r.sample(range(n), n); out = set()
    for _ in range(m):
        i, j = r.randrange(n), r.randrange(n)
        if i == j: continue
        if i > j and r.random() > circle: i, j = j, i
        out.add((order[i], order[j]))
    return [list(x) for x in sorted(out)]

def _order_ok(a, got, want):
    n, rules = a
    if want == []: return got == []
    if not isinstance(got, list) or sorted(got) != list(range(n)): return False
    place = {x: i for i, x in enumerate(got)}
    return all(place[x] < place[y] for x, y in rules)

P("build_order", "def build_order(n, rules):",
  "There are n steps, 0 to n - 1. Each rule [a, b] says: a must be done before b. Return the steps in an order that obeys all rules, or an empty list if this is impossible. Any correct order is accepted.",
  [((4, [[0, 1], [0, 2], [1, 3], [2, 3]]), [0, 1, 2, 3]), ((2, [[0, 1], [1, 0]]), []), ((1, []), [0])],
  small=lambda r: (lambda n: (n, _rules(r, n, r.randint(0, n))))(r.randint(1, 7)), big=lambda r: (100_000, [[i + 1, i] for i in range(99_999)]), accept=_order_ok)

P("rounds_needed", "def rounds_needed(n, rules):",
  "Each rule [a, b] says: a must be finished before b begins. Any number of steps can be done at the same time, and each takes one round. How many rounds are needed? -1 if it is impossible.",
  [((4, [[0, 1], [0, 2], [1, 3], [2, 3]]), 3), ((2, [[0, 1], [1, 0]]), -1), ((3, []), 1)],
  small=lambda r: (lambda n: (n, _rules(r, n, r.randint(0, n), .2)))(r.randint(1, 7)), big=lambda r: (100_000, [[i + 1, i] for i in range(99_999)]))

P("shortest_time", "def shortest_time(minutes, rules):",
  "Step i takes minutes[i]. Each rule [a, b] says: a must be finished before b begins. Any number of steps can run at the same time. After how many minutes is everything finished? The rules contain no circle.",
  [(([3, 2, 5], [[0, 2], [1, 2]]), 8), (([4], []), 4), (([1, 2, 3, 4], [[0, 1], [1, 3], [0, 2]]), 7)],
  small=lambda r: (lambda n: ([r.randint(1, 9) for _ in range(n)], _rules(r, n, r.randint(0, n), 0)))(r.randint(1, 7)), big=lambda r: ([1] * 100_000, [[i + 1, i] for i in range(99_999)]))

P("safe_nodes", "def safe_nodes(near):",
  "near[i] lists the nodes to which one-way links lead from i. A node is safe if every way that begins there comes to an end after some steps (never runs in a circle). Return all safe nodes, sorted.",
  [(([[1, 2], [2, 3], [5], [0], [5], [], []],), [2, 4, 5, 6]), (([[0]],), []), (([[]],), [0])],
  small=lambda r: (lambda n: ([sorted({r.randrange(n) for _ in range(r.randint(0, 2))}) for _ in range(n)],))(r.randint(1, 7)), big=lambda r: ([[i + 1] for i in range(99_999)] + [[]],))

def _letters_ok(a, got, want):
    if want == "": return got == ""
    if not isinstance(got, str) or sorted(got) != sorted(set("".join(a[0]))): return False
    key = lambda w: [got.index(c) for c in w]
    return all(key(x) <= key(y) for x, y in zip(a[0], a[0][1:]))

def _words(r):
    alphabet = r.sample("abcde", 5); w = ["".join(r.choice(alphabet[:4]) for _ in range(r.randint(1, 3))) for _ in range(r.randint(1, 6))]
    return (sorted(w, key=lambda x: [alphabet.index(c) for c in x]) if r.random() < .7 else w,)

P("letter_order", "def letter_order(words):",
  "words are sorted, but in an alphabet that you do not know. Return all letters that occur, as a text, in an order that fits. Any fitting order is accepted. If the words contradict each other, return an empty text.",
  [((["wrt", "wrf", "er", "ett", "rftt"],), "wertf"), ((["z", "x", "z"],), ""), ((["abc", "ab"],), ""), ((["z", "z"],), "z")],
  small=_words, big=lambda r: (sorted("".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(8)) for _ in range(20_000)),), accept=_letters_ok)
