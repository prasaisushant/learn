def _cache(r, name, cap, keys, n):
    c = [(name, (cap,))]
    for _ in range(n): c.append(("put", (r.randrange(keys), r.randint(0, 99))) if r.random() < 0.5 else ("get", (r.randrange(keys),)))
    return c

P("LRUCache", "class LRUCache:\n    def __init__(self, capacity): ...\n    def get(self, key): ...\n    def put(self, key, value): ...",
  "A cache with a fixed number of places. get returns the value, or -1. put stores or replaces. If a new key does not fit, the one goes that was used longest ago (get and put both count as use). Both in O(1).",
  [([("LRUCache", (2,)), ("put", (1, 10)), ("put", (2, 20)), ("get", (1,)), ("put", (3, 30)), ("get", (2,)), ("get", (3,)), ("put", (1, 11)), ("put", (4, 40)), ("get", (3,)), ("get", (1,))],
    [None, None, None, 10, None, -1, 30, None, None, -1, 11])],
  small=lambda r: _cache(r, "LRUCache", r.randint(1, 4), 7, 20), big=lambda r: _cache(r, "LRUCache", 20_000, 40_000, 120_000), design=True, seconds=3)

P("LFUCache", "class LFUCache:\n    def __init__(self, capacity): ...\n    def get(self, key): ...\n    def put(self, key, value): ...",
  "Like LRUCache, but the key goes that was used least often. If several were used equally often, the one goes that was used longest ago. A new key begins with one use. Both in O(1).",
  [([("LFUCache", (2,)), ("put", (1, 10)), ("put", (2, 20)), ("get", (1,)), ("put", (3, 30)), ("get", (2,)), ("get", (3,)), ("get", (1,)), ("get", (1,)), ("put", (4, 40)), ("get", (3,)), ("get", (1,))],
    [None, None, None, 10, None, -1, 30, 10, 10, None, -1, 10])],
  small=lambda r: _cache(r, "LFUCache", r.randint(1, 4), 7, 20), big=lambda r: _cache(r, "LFUCache", 20_000, 40_000, 120_000), design=True, seconds=3)

def _random_ok(calls, got, want):
    if not isinstance(got, list) or len(got) != len(calls): return False
    now, picked = set(), []
    for (m, a), g, w in zip(calls[1:], got[1:], want[1:]):
        if m == "pick":
            if g not in now: return False
            picked.append(g)
            if len(picked) == 2_000 and any(not 0.5 < picked.count(x) * len(now) / 2_000 < 1.6 for x in now): return False
            continue
        picked = []
        if g is not w: return False
        elif m == "add": now.add(a[0])
        else: now.discard(a[0])
    return True

def _random_calls(r, keys, n):
    c, now = [("RandomSet", ())], set()
    for _ in range(n):
        k, x = r.randrange(keys), r.random()
        if x < 0.45: c.append(("add", (k,))); now.add(k)
        elif x < 0.75 or not now: c.append(("remove", (k,))); now.discard(k)
        else: c.append(("pick", ()))
    return c

P("RandomSet", "class RandomSet:\n    def __init__(self): ...\n    def add(self, x): ...\n    def remove(self, x): ...\n    def pick(self): ...",
  "add and remove return True if something has changed, otherwise False. pick returns any element, each one with the same probability; it is only called if there is one. All in O(1).",
  [([("RandomSet", ()), ("add", (1,)), ("add", (1,)), ("remove", (2,)), ("add", (2,)), ("remove", (1,)), ("pick", ())], [None, True, False, False, True, True, 2]),
   ([("RandomSet", ())] + [("add", (i,)) for i in range(10)] + [("pick", ())] * 2_000, [None] + [True] * 10 + ["any, equally often"] * 2_000)],
  small=lambda r: _random_calls(r, 6, 20), big=lambda r: _random_calls(r, 50_000, 120_000), design=True, accept=_random_ok, seconds=3)

def _time_calls(r, keys, n):
    c, t = [("TimeStore", ())], 0
    for _ in range(n):
        if r.random() < 0.5: t += r.randint(1, 3); c.append(("put", (f"k{r.randrange(keys)}", f"v{r.randrange(99)}", t)))
        else: c.append(("get", (f"k{r.randrange(keys)}", r.randint(0, t + 2))))
    return c

P("TimeStore", "class TimeStore:\n    def __init__(self): ...\n    def put(self, key, value, time): ...\n    def get(self, key, time): ...",
  "put stores a value with its time; the times grow from call to call. get returns the value that the key had at this time, so the last one stored at or before it, or an empty text.",
  [([("TimeStore", ()), ("put", ("price", "3.20", 1)), ("get", ("price", 1)), ("get", ("price", 3)), ("put", ("price", "3.50", 4)), ("get", ("price", 4)), ("get", ("price", 3)), ("get", ("price", 0)), ("get", ("cake", 9))],
    [None, None, "3.20", "3.20", None, "3.50", "3.20", "", ""])],
  small=lambda r: _time_calls(r, 3, 16), big=lambda r: _time_calls(r, 3, 120_000), design=True)

def _feed_calls(r, users, n):
    c, k = [("NewsFeed", ())], 0
    for _ in range(n):
        x, a = r.random(), r.randrange(users)
        if x < 0.4: k += 1; c.append(("post", (a, k)))
        elif x < 0.6: c.append(("follow", (a, r.randrange(users))))
        elif x < 0.7: c.append(("unfollow", (a, r.randrange(users))))
        else: c.append(("feed", (a,)))
    return c

P("NewsFeed", "class NewsFeed:\n    def __init__(self): ...\n    def post(self, user, message): ...\n    def follow(self, user, other): ...\n    def unfollow(self, user, other): ...\n    def feed(self, user): ...",
  "feed returns the at most 10 newest messages of the user and of all whom the user follows, newest first. Following oneself changes nothing.",
  [([("NewsFeed", ()), ("post", (1, 101)), ("feed", (1,)), ("follow", (1, 2)), ("post", (2, 102)), ("feed", (1,)), ("unfollow", (1, 2)), ("feed", (1,)), ("feed", (3,))],
    [None, None, [101], None, None, [102, 101], None, [101], []])],
  small=lambda r: _feed_calls(r, 4, 30), big=lambda r: _feed_calls(r, 300, 60_000), design=True, seconds=4)
