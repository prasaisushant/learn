def _ranges(r, n=7, top=20, least=0):
    out = []
    for _ in range(r.randint(least, n)):
        a = r.randint(0, top); out.append([a, a + r.randint(1, 6)])
    return out

P("merge_ranges", "def merge_ranges(ranges):",
  "Each range is [begin, end]. Merge all that overlap or touch ([1, 4] and [4, 5] become [1, 5]). Return the result, sorted.",
  [(([[1, 3], [2, 6], [8, 10], [15, 18]],), [[1, 6], [8, 10], [15, 18]]), (([[4, 5], [1, 4]],), [[1, 5]]), (([[1, 9], [2, 3]],), [[1, 9]]), (([],), [])],
  small=lambda r: (_ranges(r),), big=lambda r: ([[i, i + 1] for i in r.sample(range(0, 400_000, 2), 100_000)],))

def _apart(r):
    out, x = [], 0
    for _ in range(r.randint(0, 5)):
        x += r.randint(1, 4); y = x + r.randint(0, 4); out.append([x, y]); x = y
    a = r.randint(0, 22)
    return (out, [a, a + r.randint(0, 9)])

P("insert_range", "def insert_range(ranges, new):",
  "ranges is sorted, and nothing in it overlaps or touches. Insert new, and merge where it overlaps or touches. O(n).",
  [(([[1, 3], [6, 9]], [2, 5]), [[1, 5], [6, 9]]), (([], [5, 7]), [[5, 7]]), (([[1, 5]], [6, 8]), [[1, 5], [6, 8]]), (([[3, 4]], [1, 2]), [[1, 2], [3, 4]]), (([[1, 2], [4, 5], [7, 8]], [2, 7]), [[1, 8]])],
  small=_apart, big=lambda r: ([[i, i + 1] for i in range(0, 300_000, 3)], [150_000, 150_100]))

P("rooms_needed", "def rooms_needed(meetings):",
  "Each meeting is [begin, end]. How many rooms are needed at least? If one ends at 10 and the next begins at 10, they can use the same room.",
  [(([[0, 30], [5, 10], [15, 20]],), 2), (([[7, 10], [2, 4]],), 1), (([[1, 5], [5, 8]],), 1), (([],), 0), (([[1, 3], [1, 3], [2, 4]],), 3)],
  small=lambda r: (_ranges(r),), big=lambda r: ([[i, i + 50_000] for i in range(50_000)],))

P("fewest_removed", "def fewest_removed(ranges):",
  "How many ranges must be removed at least so that no two of the rest overlap? Touching is allowed.",
  [(([[1, 2], [2, 3], [3, 4], [1, 3]],), 1), (([[1, 2], [1, 2], [1, 2]],), 2), (([[1, 100], [2, 3], [4, 5]],), 1), (([],), 0)],
  small=lambda r: (_ranges(r),), big=lambda r: ([[a, a + r.randint(1, 100)] for a in (r.randint(0, 10**6) for _ in range(100_000))],))

P("largest_number", "def largest_number(nums):",
  "Put the whole numbers (at least 0) in such an order that, written one after the other, they form the largest number. Return it as a text.",
  [(([3, 30, 34, 5, 9],), "9534330"), (([10, 2],), "210"), (([0, 0],), "0"), (([1],), "1")],
  small=lambda r: ([r.choice([r.randint(0, 9), r.randint(0, 130)]) for _ in range(r.randint(1, 7))],), big=lambda r: ([r.randint(0, 10**6) for _ in range(20_000)],), seconds=3)
