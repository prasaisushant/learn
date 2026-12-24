P("fewest_jumps", "def fewest_jumps(jumps):",
  "You stand at place 0. From place i, you may jump up to jumps[i] places forward. Return the smallest number of jumps to the last place, or -1.",
  [(([2, 3, 1, 1, 4],), 2), (([3, 2, 1, 0, 4],), -1), (([0],), 0), (([1, 2, 3],), 2)],
  small=lambda r: ([r.randint(0, 3) for _ in range(r.randint(1, 9))],), big=lambda r: ([50_000 - i for i in range(50_000)] if r.random() < 0.5 else [r.randint(20_000, 30_000) for _ in range(50_000)],))

P("where_to_start", "def where_to_start(fuel, cost):",
  "Filling stations stand in a circle. At station i you get fuel[i] litres, and the way to the next one costs cost[i]. The tank is empty at the beginning. Return the first station from which you get all the way round, or -1. ",
  [(([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]), 3), (([2, 3, 4], [3, 4, 3]), -1), (([5], [4]), 0)],
  small=lambda r: (lambda n: ([r.randint(0, 6) for _ in range(n)], [r.randint(0, 6) for _ in range(n)]))(r.randint(1, 7)), big=lambda r: ([1] * 99_998 + [0, 2], [1] * 100_000),
  accept=lambda a, got, want: got == want or (type(got) is int and 0 <= got < len(a[0]) and want != -1 and _round(a, got)))

def _round(a, s):
    tank, n = 0, len(a[0])
    for k in range(n):
        tank += a[0][(s + k) % n] - a[1][(s + k) % n]
        if tank < 0: return False
    return True

P("cut_text", "def cut_text(text):",
  "Cut the text into as many pieces as possible, so that no letter occurs in two pieces. Return the lengths of the pieces.",
  [(("ababcbacadefegdehijhklij",), [9, 7, 8]), (("abc",), [1, 1, 1]), (("aba",), [3])],
  small=lambda r: ("".join(r.choice("abcdef") for _ in range(r.randint(1, 10))),), big=lambda r: ("a" * 100_000 + "b" * 100_000,))

P("sweets", "def sweets(points):",
  "Children stand in a row. Each gets at least one sweet, and whoever has more points than a neighbour gets more sweets than this neighbour. Return the smallest total number of sweets.",
  [(([1, 0, 2],), 5), (([1, 2, 2],), 4), (([3, 2, 1],), 6), (([5],), 1)],
  small=lambda r: ([r.randint(0, 4) for _ in range(r.randint(1, 9))],), big=lambda r: (list(range(100_000, 0, -1)),))

P("shortest_code", "def shortest_code(counts):",
  "counts says how often each letter occurs. Each letter gets a code of 0 and 1, and no code is the beginning of another one. Return the smallest possible length of the whole coded text. There are at least two letters.",
  [(([5, 1, 1, 2],), 15), (([1, 1],), 2), (([45, 13, 12, 16, 9, 5],), 224)],
  small=lambda r: ([r.randint(1, 20) for _ in range(r.randint(2, 8))],), big=lambda r: ([r.randint(1, 10**6) for _ in range(50_000)],))
