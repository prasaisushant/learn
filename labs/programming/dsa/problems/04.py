P("power", "def power(x, n):",
  "Return x to the power of n, without the operator ** and without pow. n is a whole number and can be negative. x is not 0 if n is negative.",
  [((2, 10), 1024), ((3, 0), 1), ((2, -2), 0.25), ((-2, 3), -8)],
  small=lambda r: (r.choice([-3, -2, -1, 1, 2, 3]), r.randint(-6, 10)),
  big=lambda r: (1, 10**15 + r.randint(0, 1000)),
  accept=lambda a, got, want: isinstance(got, (int, float)) and abs(got - want) <= 1e-9 * max(1, abs(want)))

def _nest(r, depth=0):
    return [r.randint(0, 9) if depth > 3 or r.random() < .6 else _nest(r, depth + 1) for _ in range(r.randint(0, 4))]

P("flatten", "def flatten(items):",
  "items is a list that holds whole numbers and other lists of the same kind, nested as deep as you like (up to 500 levels). Return one flat list of all numbers in the same order.",
  [(([1, [2, [3, 4]], 5],), [1, 2, 3, 4, 5]), (([],), []), (([[], [[]]],), [])],
  small=lambda r: (_nest(r),),
  big=lambda r: ([[i, [i + 1, [i + 2]]] for i in range(30_000)],))

P("climb_ways", "def climb_ways(steps):",
  "You climb a staircase with the given number of steps. Each time, you take 1 or 2 steps. Return in how many different ways you can reach the top. There is one way to climb 0 steps.",
  [((3,), 3), ((1,), 1), ((0,), 1), ((5,), 8)],
  small=lambda r: (r.randint(0, 15),), big=lambda r: (r.randint(300, 400),))

P("digit_sum", "def digit_sum(n):",
  "Return the sum of the digits of the whole number n, which is 0 or larger. Use recursion.",
  [((4096,), 19), ((0,), 0), ((7,), 7)],
  small=lambda r: (r.randint(0, 9999),), big=lambda r: (r.randint(0, 10**200),))
