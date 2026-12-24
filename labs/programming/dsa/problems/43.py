def _bloom_ok(calls, got, want):
    if not isinstance(got, list) or len(got) != len(calls): return False
    inside, wrong, asked = set(), 0, 0
    for (m, a), g in zip(calls, got):
        if m == "add": inside.add(a[0])
        elif m == "maybe":
            if a[0] in inside:
                if g is not True: return False
            else:
                asked += 1; wrong += g is not False
    return wrong <= max(6, 0.03 * asked)

def _bloom(r, n, k):
    return [("BloomFilter", (max(n, 1), 0.01))] + [("add", (f"mail{i}",)) for i in range(n)] + [("maybe", (f"mail{r.randrange(2 * n + 2)}",)) for _ in range(k)]

P("BloomFilter", "class BloomFilter:\n    def __init__(self, count, error): ...\n    def add(self, text): ...\n    def maybe(self, text): ...",
  "For about count texts. maybe returns True for each text that was added. For others, it returns False, except in a fraction of about error of all cases.",
  [([("BloomFilter", (10, 0.01)), ("add", ("mira",)), ("maybe", ("mira",))], [None, None, True])],
  small=lambda r: _bloom(r, r.randint(0, 30), 20), big=lambda r: _bloom(r, 20_000, 20_000), design=True, accept=_bloom_ok, rounds=60, seconds=4)

def _ring_ok(calls, got, want):
    if not isinstance(got, list) or len(got) != len(calls): return False
    servers, at, load, asked = set(calls[0][1][0]), {}, {}, 0
    since = []
    for (m, a), g in zip(calls[1:], got[1:]):
        if m == "join": servers.add(a[0]); since.append(("join", a[0]))
        elif m == "leave": servers.discard(a[0]); since.append(("leave", a[0]))
        else:
            if g not in servers: return False
            if a[0] in at:
                old, n = at[a[0]]
                news = since[n:]
                if g != old and g not in {s for w, s in news if w == "join"} and old not in {s for w, s in news if w == "leave"}: return False
            at[a[0]] = (g, len(since)); load[g] = load.get(g, 0) + 1; asked += 1
    return asked < 5000 or max(load.values()) <= 2.2 * asked / len(load)

def _ring_calls(r, n, keys):
    names = [f"server{i}" for i in range(n)]
    ask = [("where", (f"key{k}",)) for k in range(keys)]
    out = r.choice(names)
    return [("HashRing", (names,))] + ask + [("join", ("extra",))] + ask + [("leave", (out,))] + ask

P("HashRing", "class HashRing:\n    def __init__(self, servers): ...\n    def where(self, key): ...\n    def join(self, server): ...\n    def leave(self, server): ...",
  "where returns the server for a key. If a server joins, keys may only move to it. If one leaves, only its own keys may move. The keys must be distributed roughly evenly.",
  [([("HashRing", (["a"],)), ("where", ("x",)), ("join", ("b",)), ("leave", ("a",)), ("where", ("x",))], [None, "a", None, None, "b"])],
  small=lambda r: _ring_calls(r, r.randint(2, 5), 12), big=lambda r: _ring_calls(r, 8, 8_000), design=True, accept=_ring_ok, rounds=30, seconds=4)

P("about_how_many", "def about_how_many(items):",
  "About how many different texts are in the list? You may be wrong by a few percent. Use only a few thousand small numbers as memory, no set.",
  [((["a", "b", "a"],), 2), (([],), 0)],
  small=lambda r: ([f"user{r.randrange(200)}" for _ in range(r.randint(0, 300))],), big=lambda r: ([f"user{r.randrange(10**9)}" for _ in range(100_000)],),
  accept=lambda a, got, want: isinstance(got, (int, float)) and abs(got - len(set(a[0]))) <= max(3, 0.08 * len(set(a[0]))), rounds=60, seconds=4)

def _skip_calls(r, keys, n):
    return [("SkipList", ())] + [(r.choice(["add", "add", "remove", "contains", "contains"]), (r.randrange(keys),)) for _ in range(n)]

P("SkipList", "class SkipList:\n    def __init__(self): ...\n    def add(self, x): ...\n    def remove(self, x): ...\n    def contains(self, x): ...",
  "A sorted set. add and remove return True if something has changed. Each in O(log n) on average. No sorted(), no set.",
  [([("SkipList", ()), ("add", (5,)), ("add", (2,)), ("add", (5,)), ("contains", (2,)), ("remove", (2,)), ("remove", (2,)), ("contains", (2,))], [None, True, True, False, True, True, False, False])],
  small=lambda r: _skip_calls(r, 8, 20), big=lambda r: _skip_calls(r, 30_000, 40_000), design=True, seconds=4)
