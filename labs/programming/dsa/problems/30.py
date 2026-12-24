def _uf(r, n, m):
    calls = [("UnionFind", (n,))]
    for _ in range(m):
        k = r.choice(["join", "join", "same", "groups"])
        calls.append((k, () if k == "groups" else (r.randrange(n), r.randrange(n))))
    return calls

P("UnionFind", "class UnionFind:",
  "UnionFind(n) begins with n nodes, 0 to n - 1, each in a group of its own. join(a, b) puts the groups of a and b together and returns True, or returns False if they are in the same group already. same(a, b) says whether they are in the same group. groups() returns the number of groups.",
  [(([("UnionFind", (4,)), ("join", (0, 1)), ("join", (2, 3)), ("same", (0, 2)), ("join", (1, 3)), ("same", (0, 2)), ("join", (0, 3)), ("groups", ())]), [None, True, True, False, True, True, False, 1])],
  small=lambda r: _uf(r, r.randint(1, 6), 10), big=lambda r: [("UnionFind", (60_000,))] + [("join", (i + 1, i)) for i in range(59_999)] + [("same", (0, i)) for i in range(30_000)], design=True)

def _ring(r):
    n = r.randint(3, 8); links = [[i, r.randrange(i)] for i in range(1, n)]
    have = {frozenset(l) for l in links}; free = [[a, b] for a in range(n) for b in range(a) if frozenset((a, b)) not in have]
    links.append(r.choice(free) if free else [0, 1]); r.shuffle(links); return (n, links)

P("extra_link", "def extra_link(n, links):",
  "A tree with the nodes 0 to n - 1 has got one link too many, so there is exactly one circle. Return a link that can be removed so that it is a tree again. If there are several, return the one that comes last in links.",
  [((3, [[0, 1], [0, 2], [1, 2]]), [1, 2]), ((5, [[0, 1], [1, 2], [2, 3], [0, 3], [0, 4]]), [0, 3])],
  small=_ring, big=lambda r: (60_000, [[i, i + 1] for i in range(59_999)] + [[59_999, 0]]))

P("cheapest_network", "def cheapest_network(n, cables):",
  "Each cable [a, b, cost] could connect a and b. Choose cables so that everybody is connected with everybody, as cheaply as possible. Return the total cost, or -1 if it is impossible.",
  [((4, [[0, 1, 1], [1, 2, 2], [0, 2, 3], [2, 3, 4]]), 7), ((3, [[0, 1, 5]]), -1), ((1, []), 0)],
  small=lambda r: (lambda n: (n, [[r.randrange(n), r.randrange(n), r.randint(1, 9)] for _ in range(r.randint(n - 1, 3 * n))]))(r.randint(1, 7)), big=lambda r: (20_000, [[r.randrange(i), i, r.randint(1, 10**6)] for i in range(1, 20_000)] + [[r.randrange(20_000), r.randrange(20_000), r.randint(1, 10**6)] for _ in range(60_000)]), seconds=3)

P("all_know", "def all_know(n, calls):",
  "At first, each of n people knows only their own news. Each call [time, a, b] connects a and b from this time on, so that news flows between everybody who is connected. calls is not sorted. Return the earliest time at which all n are connected, or -1.",
  [((4, [[5, 2, 3], [1, 0, 1], [3, 1, 2], [9, 0, 3]]), 5), ((3, [[1, 0, 1]]), -1), ((1, []), 0)],
  small=lambda r: (lambda n: (n, [[t, r.randrange(n), r.randrange(n)] for t in r.sample(range(1, 50), r.randint(0, 3 * n))]))(r.randint(1, 6)), big=lambda r: (50_000, [[i, i - 1, i] for i in range(49_999, 0, -1)]))

def _accounts(r):
    return ([[r.choice("AB")] + sorted({f"{r.choice('abcdefgh')}@x" for _ in range(r.randint(1, 3))}) for _ in range(r.randint(1, 6))],)

P("merge_accounts", "def merge_accounts(accounts):",
  "Each account is a list: a name, then its addresses. Two accounts belong to the same person if they share an address (the same name is not enough). Return for each person a sorted list of all addresses, and sort these lists.",
  [(([["Ana", "a@x", "b@x"], ["Ana", "c@x"], ["Ana", "b@x", "d@x"], ["Ben", "e@x"]],), [["a@x", "b@x", "d@x"], ["c@x"], ["e@x"]])],
  small=_accounts, big=lambda r: ([["N", f"{i}@x", f"{i + 1}@x"] for i in range(30_000)],))
