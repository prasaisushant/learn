P("RecentCalls", "class RecentCalls:",
  "ping(t) reports a call at time t (milliseconds, always larger than before). It returns how many calls there were from t - 3000 to t, both included.",
  [(([("RecentCalls", ()), ("ping", (1,)), ("ping", (100,)), ("ping", (3001,)), ("ping", (3002,))]), [None, 1, 2, 3, 3])],
  small=lambda r: [("RecentCalls", ())] + [("ping", (t,)) for t in sorted(r.sample(range(1, 9000), r.randint(1, 10)))],
  big=lambda r: [("RecentCalls", ())] + [("ping", (t,)) for t in range(1, 60_000)], design=True)

def _ring_calls(r, n, size):
    return [("RingQueue", (size,))] + [r.choice([("add", (r.randint(1, 9),)), ("add", (r.randint(1, 9),)), ("take", ())]) for _ in range(n)]

P("RingQueue", "class RingQueue:",
  "A queue with space for size values (size at least 1). add(x) puts x at the end and returns True, or returns False if it is full. take() removes the oldest value and returns it, or returns None if it is empty. Use one list of fixed length.",
  [(([("RingQueue", (2,)), ("add", (1,)), ("add", (2,)), ("add", (3,)), ("take", ()), ("add", (3,)), ("take", ()), ("take", ()), ("take", ())]), [None, True, True, False, 1, True, 2, 3, None])],
  small=lambda r: _ring_calls(r, 14, r.randint(1, 4)), big=lambda r: _ring_calls(r, 90_000, 30_000), design=True)

P("TwoStackQueue", "class TwoStackQueue:",
  "A queue that uses only two stacks (lists with append and pop() at the end). add(x) returns nothing. take() removes the oldest value and returns it, empty() tells whether nothing is in it. take is called only if there is something.",
  [(([("TwoStackQueue", ()), ("add", (1,)), ("add", (2,)), ("take", ()), ("add", (3,)), ("take", ()), ("empty", ()), ("take", ()), ("empty", ())]), [None, None, None, 1, None, 2, False, 3, True])],
  small=lambda r: _queue_calls(r, 12), big=lambda r: [("TwoStackQueue", ())] + [("add", (i,)) for i in range(50_000)] + [("take", ()), ("add", (0,))] * 25_000, design=True)

def _queue_calls(r, n):
    calls, size = [("TwoStackQueue", ())], 0
    for _ in range(n):
        if size and r.random() < .45:
            calls.append(("take", ())); size -= 1
        elif r.random() < .3:
            calls.append(("empty", ()))
        else:
            calls.append(("add", (r.randint(1, 9),))); size += 1
    return calls

P("window_max", "def window_max(nums, k):",
  "A window of length k moves over the list, one step at a time. Return the largest value of each window. k is at least 1 and at most the length of the list.",
  [(([4, 2, 1, 5, 3, 2, 1], 3), [4, 5, 5, 5, 3]), (([7], 1), [7]), (([3, 2, 1], 2), [3, 2])],
  small=lambda r: (lambda n: (n, r.randint(1, len(n))))([r.randint(-5, 9) for _ in range(r.randint(1, 9))]),
  big=lambda r: (list(range(100_000, 0, -1)), 50_000))

P("shortest_with_sum", "def shortest_with_sum(nums, target):",
  "Return the length of the shortest piece in a row whose sum is at least target (target is at least 1). The numbers may be negative. 0 if there is none.",
  [(([4, -3, 5, 2], 6), 2), (([2, -1, 2], 3), 3), (([1], 2), 0), (([5], 5), 1)],
  small=lambda r: ([r.randint(-5, 6) for _ in range(r.randint(1, 9))], r.randint(1, 12)),
  big=lambda r: ([r.randint(-9, 10) for _ in range(100_000)], 10**6))
