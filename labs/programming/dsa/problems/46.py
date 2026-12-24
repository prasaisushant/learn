P("number_ranges", "def number_ranges(nums):",
  "nums is sorted, and all numbers are different. Write numbers that follow each other directly as \"begin-end\", a single one as \"x\". Return the list of texts.",
  [(([0, 1, 2, 4, 5, 7],), ["0-2", "4-5", "7"]), (([],), []), (([3],), ["3"])],
  small=lambda r: (sorted(r.sample(range(15), r.randint(0, 10))),), big=lambda r: (sorted(r.sample(range(200_000), 100_000)),))

P("ends_only", "def ends_only(cards, k):",
  "Cards with points lie in a row. You take exactly k cards, each time from the left or the right end. Return the largest possible sum.",
  [(([1, 2, 3, 4, 5, 6, 1], 3), 12), (([2, 2, 2], 2), 4), (([9, 7, 7, 9, 7, 7, 9], 7), 55)],
  small=lambda r: (lambda a: (a, r.randint(1, len(a))))([r.randint(1, 9) for _ in range(r.randint(1, 9))]), big=lambda r: ([r.randint(1, 99) for _ in range(100_000)], 50_000))

P("full_minutes", "def full_minutes(songs):",
  "songs contains lengths in seconds. How many pairs of songs last a whole number of minutes together?",
  [(([30, 20, 150, 100, 40],), 3), (([60, 60, 60],), 3), (([10],), 0)],
  small=lambda r: ([r.choice([20, 30, 40, 60, 80, 120, 7]) for _ in range(r.randint(1, 9))],), big=lambda r: ([r.randint(1, 500) for _ in range(100_000)],))

def _fits(t):
    d = 0
    for c in t:
        d += (c == "(") - (c == ")")
        if d < 0: return False
    return d == 0
def _sub(a, b):
    it = iter(b); return all(c in it for c in a)

P("repair_brackets", "def repair_brackets(text):",
  "Remove as few round brackets as possible so that all the others fit. Letters stay. If there are several ways, any of them is right.",
  [(("le(t(s)go",), "let(s)go"), (("a)b(c)d",), "ab(c)d"), (("))((",), "")],
  small=lambda r: ("".join(r.choice("(()))ab") for _ in range(r.randint(0, 9))),), big=lambda r: ("(" * 50_000 + "a" + ")" * 40_000,),
  accept=lambda a, got, want: isinstance(got, str) and len(got) == len(want) and _fits(got) and _sub(got, a[0]))

P("no_neighbours", "def no_neighbours(text):",
  "Put the letters in another order so that no two equal ones stand side by side. Return any such text, or an empty one if it is impossible.",
  [(("aab",), "aba"), (("aaab",), ""), (("a",), "a")],
  small=lambda r: ("".join(r.choice("aabc") for _ in range(r.randint(1, 8))),), big=lambda r: ("".join(r.choice("abcdefgh") for _ in range(50_000)),),
  accept=lambda a, got, want: got == want if not want else isinstance(got, str) and sorted(got) == sorted(a[0]) and all(x != y for x, y in zip(got, got[1:])))

def _tree(r):
    n = r.randint(1, 9); v = [0] * n
    for _ in range(n): v[r.randrange(n)] += 1
    return (structures.random_tree(r, v),)

P("share_coins", "def share_coins(root):",
  "A tree with n nodes contains n coins altogether; the value of a node is its number of coins. One move brings one coin over one link. How few moves are needed until each node has exactly one?",
  [(([3, 0, 0],), 2), (([0, 3, 0],), 3), (([1],), 0), (([1, 0, 2],), 2)],
  small=_tree, big=lambda r: ([65_535] + [0] * 65_534,), takes=("tree",))

P("frog", "def frog(stones):",
  "Stones lie in a river at the places stones, sorted, the first at 0. The first jump has length 1. After a jump of length k, the next has length k - 1, k or k + 1, always forward and only onto stones. Does the frog reach the last stone?",
  [(([0, 1, 3, 5, 6, 8, 12, 17],), True), (([0, 1, 2, 3, 4, 8, 9, 11],), False), (([0, 2],), False), (([0, 1],), True)],
  small=lambda r: ([0, 1] + sorted(r.sample(range(2, 16), r.randint(1, 8))),), big=lambda r: (list(range(1500)) + [10**9],), seconds=4)

P("best_jobs", "def best_jobs(begins, ends, pays):",
  "Job i lasts from begins[i] to ends[i] and pays pays[i]. You do one job at a time; a new one may begin when the last one ends. Return the greatest total pay.",
  [(([1, 2, 3, 3], [3, 4, 5, 6], [50, 10, 40, 70]), 120), (([1, 2, 3, 4, 6], [3, 5, 10, 6, 9], [20, 20, 100, 70, 60]), 150), (([1, 1, 1], [2, 3, 4], [5, 6, 4]), 6)],
  small=lambda r: (lambda j: ([a for a, _, _ in j], [b for _, b, _ in j], [p for _, _, p in j]))([(lambda a: (a, a + r.randint(1, 5), r.randint(1, 9)))(r.randint(0, 10)) for _ in range(r.randint(1, 8))]),
  big=lambda r: (lambda j: ([a for a, _, _ in j], [b for _, b, _ in j], [p for _, _, p in j]))([(lambda a: (a, a + r.randint(1, 1000), r.randint(1, 999)))(r.randint(0, 10**6)) for _ in range(50_000)]))

P("one_bridge", "def one_bridge(grid):",
  "A square grid contains water (0) and land (1). You may turn at most one 0 into a 1. How large can the largest island become? (Neighbours: up, down, left, right.)",
  [(([[1, 0], [0, 1]],), 3), (([[1, 1], [1, 0]],), 4), (([[1, 1], [1, 1]],), 4), (([[0]],), 1)],
  small=lambda r: (lambda n: ([[int(r.random() < 0.5) for _ in range(n)] for _ in range(n)],))(r.randint(1, 5)), big=lambda r: ([[int(r.random() < 0.55) for _ in range(300)] for _ in range(300)],), seconds=3)

P("skyline", "def skyline(houses):",
  "houses contains [left, right, height]. Seen from far away, they form one outline. Return its points [x, height], one for each place where the height changes, from left to right. The last one has the height 0.",
  [(([[2, 9, 10], [3, 7, 15], [5, 12, 12], [15, 20, 10], [19, 24, 8]],), [[2, 10], [3, 15], [7, 12], [12, 0], [15, 10], [20, 8], [24, 0]]), (([[0, 2, 3], [2, 5, 3]],), [[0, 3], [5, 0]]), (([],), [])],
  small=lambda r: (sorted([(lambda a: [a, a + r.randint(1, 6), r.randint(1, 5)])(r.randint(0, 10)) for _ in range(r.randint(0, 6))]),), big=lambda r: (sorted([(lambda a: [a, a + r.randint(1, 5000), r.randint(1, 10**6)])(r.randint(0, 10**6)) for _ in range(40_000)]),))
