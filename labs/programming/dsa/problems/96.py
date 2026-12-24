P("top_addresses", "def top_addresses(lines, k):",
  "Each line of a log is \"address path status\". Return the k addresses with the most requests whose status is 500 or higher, the one with the most first. With equal numbers, the smaller text comes first. Lines with another number of parts are ignored.",
  [((["10.0.0.7 /pay 500", "10.0.0.9 /pay 200", "10.0.0.7 /pay 503", "broken line", "10.0.0.2 / 502"], 2), ["10.0.0.7", "10.0.0.2"]), (([], 3), [])],
  small=lambda r: ([r.choice(["x", "a b", f"10.0.0.{r.randint(1, 4)} /p {r.choice([200, 404, 500, 503])}", f"10.0.0.{r.randint(1, 4)} /q {r.choice([500, 502])}"]) for _ in range(r.randint(0, 12))], r.randint(1, 3)),
  big=lambda r: ([f"10.0.{r.randint(0, 200)}.{r.randint(0, 200)} /p {r.choice([200, 500])}" for _ in range(100_000)], 10))

P("compare_versions", "def compare_versions(a, b):",
  "Versions consist of numbers with dots. Return -1 if a is older than b, 1 if it is newer, and 0 if both are the same. Missing parts count as 0.",
  [(("1.9", "1.10"), -1), (("1.0", "1"), 0), (("2.0.1", "2"), 1), (("1.01", "1.001"), 0)],
  small=lambda r: tuple(".".join(str(r.choice([0, 0, 1, 2, 10])) for _ in range(r.randint(1, 4))) for _ in range(2)), big=lambda r: (".".join(["1"] * 50_000), ".".join(["1"] * 50_000 + ["0"])))

P("quiet_alerts", "def quiet_alerts(events, pause):",
  "events contains [time, name], sorted by time. A message for a name is sent only if none was sent for it within the last `pause` seconds (exactly `pause` seconds later is allowed again). Return the events that are sent.",
  [(([[1, "disk"], [2, "cpu"], [5, "disk"], [11, "disk"], [12, "cpu"]], 10), [[1, "disk"], [2, "cpu"], [11, "disk"], [12, "cpu"]]), (([], 5), [])],
  small=lambda r: (sorted([r.randint(0, 20), r.choice(["cpu", "disk"])] for _ in range(r.randint(0, 10))), r.randint(1, 6)), big=lambda r: (sorted([r.randint(0, 10**6), f"n{r.randint(0, 999)}"] for _ in range(100_000)), 300))

def _needs(r):
    n = [f"s{i}" for i in range(r.randint(1, 6))]
    return ({a: sorted(r.sample([b for b in n if b != a], r.randint(0, min(2, len(n) - 1)))) if r.random() < 0.6 else [] for a in n},)

P("start_order", "def start_order(needs):",
  "needs says for each service which others must run before it. Return an order for starting them. If several could be next, the smallest name comes first. If there is a circle, return an empty list. Every service is a key.",
  [(({"web": ["db", "cache"], "db": [], "cache": [], "mail": ["db"]},), ["cache", "db", "mail", "web"]), (({"a": ["b"], "b": ["a"]},), [])],
  small=_needs, big=lambda r: ({f"s{i:05}": [f"s{r.randrange(i):05}"] if i else [] for i in range(50_000)},))

P("large_folders", "def large_folders(files, limit):",
  "files contains [path, size], for example [\"/var/log/a\", 5]. The size of a folder is that of all files in it, at any depth. Return all folders with at least the size limit, sorted by name. The top folder is \"/\".",
  [(([["/var/log/a", 5], ["/var/log/b", 7], ["/var/x", 1], ["/etc/y", 2]], 12), ["/", "/var", "/var/log"]), (([], 1), [])],
  small=lambda r: ([["/" + "".join(r.choice("ab") + "/" for _ in range(r.randint(0, 3))) + f"f{i}", r.randint(1, 9)] for i in range(r.randint(0, 6))], r.randint(1, 20)),
  big=lambda r: ([["/" + "".join(r.choice("abcdefgh") + "/" for _ in range(6)) + f"f{i}", r.randint(1, 99)] for i in range(50_000)], 5_000))

def _cache(r, keys, n, cap):
    c, t = [("ExpiringCache", (cap,))], 0
    for _ in range(n):
        t += r.randint(0, 2); k = f"k{r.randrange(keys)}"
        c.append(("put", (k, r.randint(0, 99), t, r.randint(1, 8))) if r.random() < 0.5 else ("get", (k, t)))
    return c

P("ExpiringCache", "class ExpiringCache:\n    def __init__(self, capacity): ...\n    def put(self, key, value, now, life): ...\n    def get(self, key, now): ...",
  "An LRU cache whose entries also expire: an entry stored at `now` is valid until before now + life. get returns the value, or None. If there is no space for a new key, first all expired entries go. Only if none has expired, the one goes that was used longest ago (put and a successful get count as use). The times never go back.",
  [([("ExpiringCache", (2,)), ("put", ("a", 1, 0, 10)), ("put", ("b", 2, 1, 2)), ("get", ("b", 2)), ("put", ("c", 3, 3, 9)), ("get", ("a", 4)), ("get", ("b", 4)), ("get", ("a", 10))], [None, None, None, 2, None, 1, None, None])],
  small=lambda r: _cache(r, 6, 25, r.randint(1, 4)), big=lambda r: _cache(r, 3_000, 40_000, 1_000), design=True)

P("fits_pattern", "def fits_pattern(name, pattern):",
  "Does the pattern fit the whole name? `?` stands for exactly one character, `*` for any number of them, also none.",
  [(("access.log", "*.log"), True), (("access.log.1", "*.log"), False), (("web12", "web??"), True), (("", "*"), True), (("aab", "a*c"), False)],
  small=lambda r: ("".join(r.choice("ab") for _ in range(r.randint(0, 7))), "".join(r.choice("ab*?") for _ in range(r.randint(0, 6)))), big=lambda r: ("a" * 1500 + "b", "*a" * 400 + "*c"), seconds=3)

def _roads(r, n, m, top):
    return [[*r.sample(range(n), 2), r.randint(1, top) * 2] for _ in range(m)]

P("with_voucher", "def with_voucher(n, roads, start, goal):",
  "Places 0 to n - 1, roads [a, b, price] usable in both directions, all prices even. You have one voucher: once, you may pay half of a road's price. Return the lowest price from start to goal, or -1.",
  [((4, [[0, 1, 4], [1, 3, 10], [0, 2, 6], [2, 3, 6]], 0, 3), 9), ((2, [], 0, 1), -1), ((1, [], 0, 0), 0)],
  small=lambda r: (lambda n: (n, _roads(r, n, r.randint(0, 8), 9), r.randrange(n), r.randrange(n)))(r.randint(2, 6)), big=lambda r: (20_000, _roads(r, 20_000, 60_000, 500), 0, 19_999), seconds=3)

P("fair_split", "def fair_split(sizes, workers):",
  "Give each job to exactly one worker. Return the smallest possible load of the busiest worker. There are at most 14 jobs.",
  [(([3, 2, 3], 3), 3), (([1, 2, 4, 7, 8], 2), 11), (([5], 2), 5)],
  small=lambda r: ([r.randint(1, 9) for _ in range(r.randint(1, 7))], r.randint(1, 4)), big=lambda r: ([r.randint(50, 100) for _ in range(12)], 4), seconds=5)

def _sheet(r, cells, n):
    c = [("Sheet", ())]
    for _ in range(n):
        a, x = f"c{r.randrange(cells)}", r.random()
        if x < 0.35: c.append(("set", (a, r.randint(-9, 9))))
        elif x < 0.6: c.append(("total", (a, [f"c{r.randrange(cells)}" for _ in range(r.randint(1, 3))])))
        else: c.append(("get", (a,)))
    return c

def _sheet_big(r):
    c = [("Sheet", ()), ("set", ("c0", 1))]
    for i in range(1, 40): c.append(("total", (f"c{i}", [f"c{i - 1}", f"c{i - 1}"])))
    return c + [("get", ("c39",)), ("set", ("c0", 2)), ("get", ("c39",))]

P("Sheet", "class Sheet:\n    def __init__(self): ...\n    def set(self, cell, number): ...\n    def total(self, cell, cells): ...\n    def get(self, cell): ...",
  "A small spreadsheet. set writes a number into a cell. total makes the cell the sum of the others (one may occur several times) and returns True. If this would create a circle, nothing changes, and it returns False. get returns the present value; empty cells count as 0. set removes a formula.",
  [([("Sheet", ()), ("set", ("a", 2)), ("total", ("b", ["a", "a"])), ("total", ("c", ["b", "a"])), ("get", ("c",)), ("set", ("a", 5)), ("get", ("c",)), ("total", ("a", ["c"])), ("get", ("a",))], [None, None, True, True, 6, None, 15, False, 5])],
  small=lambda r: _sheet(r, 5, 25), big=_sheet_big, design=True)
