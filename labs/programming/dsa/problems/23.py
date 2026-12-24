def _heap_calls(r, n, name="MinHeap"):
    calls, size = [(name, ())], 0
    for _ in range(n):
        if size and r.random() < .45:
            m = r.choice(["pop", "smallest"]); calls.append((m, ())); size -= m == "pop"
        else:
            calls.append(("push", (r.randint(-9, 9),))); size += 1
    return calls

P("MinHeap", "class MinHeap:",
  "push(x) adds a value, smallest() returns the smallest one, pop() removes and returns it. push and pop in O(log n), smallest in O(1). Do not use heapq. pop and smallest are called only if there is something.",
  [(([("MinHeap", ()), ("push", (5,)), ("push", (2,)), ("push", (8,)), ("smallest", ()), ("pop", ()), ("pop", ()), ("push", (1,)), ("pop", ()), ("pop", ())]), [None, None, None, None, 2, 2, 5, None, 1, 8])],
  small=lambda r: _heap_calls(r, 16), big=lambda r: [("MinHeap", ())] + [("push", (i,)) for i in range(30_000, 0, -1)] + [("pop", ())] * 30_000, design=True, seconds=3)

P("closest_points", "def closest_points(points, k):",
  "Return the k points (x, y) that are closest to (0, 0), in any order. Points are given as lists [x, y]. If several are equally far away, any of them may be taken.",
  [(([[1, 3], [-2, 2]], 1), [[-2, 2]]), (([[3, 3], [5, -1], [-2, 4]], 2), [[3, 3], [-2, 4]]), (([[0, 0]], 1), [[0, 0]])],
  small=lambda r: (lambda p: (p, r.randint(1, len(p))))([[r.randint(-5, 5), r.randint(-5, 5)] for _ in range(r.randint(1, 9))]),
  big=lambda r: ([[r.randint(-10**4, 10**4), r.randint(-10**4, 10**4)] for _ in range(100_000)], 20),
  accept=lambda a, got, want: isinstance(got, (list, tuple)) and all([list(q) for q in got].count(list(p)) <= a[0].count(list(p)) for p in got[:50]) and sorted(x * x + y * y for x, y in got) == sorted(x * x + y * y for x, y in a[0])[:a[1]])

P("merge_sorted", "def merge_sorted(lists):",
  "Each list is sorted. Return one sorted list with all values. With n values in k lists: O(n log k).",
  [(([[1, 4, 5], [1, 3, 4], [2, 6]],), [1, 1, 2, 3, 4, 4, 5, 6]), (([],), []), (([[], [1]],), [1])],
  small=lambda r: ([sorted(r.randint(0, 9) for _ in range(r.randint(0, 5))) for _ in range(r.randint(0, 5))],),
  big=lambda r: ([sorted(r.randint(0, 10**6) for _ in range(20)) for _ in range(5_000)],))

P("RunningMedian", "class RunningMedian:",
  "add(x) takes a number. median() returns the median of all numbers so far: the middle one, or the average of the two in the middle. add in O(log n), median in O(1). median is called only if there is a number.",
  [(([("RunningMedian", ()), ("add", (1,)), ("add", (2,)), ("median", ()), ("add", (3,)), ("median", ())]), [None, None, None, 1.5, None, 2])],
  small=lambda r: [("RunningMedian", ()), ("add", (r.randint(-9, 9),))] + [c for _ in range(r.randint(1, 8)) for c in (("add", (r.randint(-9, 9),)), ("median", ()))],
  big=lambda r: [("RunningMedian", ())] + [c for _ in range(50_000) for c in (("add", (r.randint(-10**6, 10**6),)), ("median", ()))], design=True)

P("shortest_plan", "def shortest_plan(tasks, pause):",
  "tasks is a text, each letter one task of one time unit. Between two tasks with the same letter there must be at least pause other units (other tasks or idle time). Return the smallest number of units in which everything is done.",
  [(("AAABBB", 2), 8), (("ACABDB", 1), 6), (("AAA", 0), 3), (("AAA", 2), 7), (("A", 5), 1)],
  small=lambda r: ("".join(r.choice("ABCD") for _ in range(r.randint(1, 9))), r.randint(0, 4)),
  big=lambda r: ("".join(r.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(20_000)), 30))
