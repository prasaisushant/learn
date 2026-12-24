P("lonely_number", "def lonely_number(nums):",
  "Every number stands in the list twice, only one stands there once. Return it. O(n) time, O(1) memory.",
  [(([4, 1, 2, 1, 2],), 4), (([7],), 7), (([0, 3, 0],), 3)],
  small=lambda r: (lambda v: (r.sample(v[1:] * 2 + v[:1], 2 * len(v) - 1),))(r.sample(range(-9, 10), r.randint(1, 6))), big=lambda r: (list(range(100_000)) * 2 + [-1],))

P("two_lonely", "def two_lonely(nums):",
  "Every number stands in the list twice, only two different ones stand there once. Return these two in any order. O(n) time, O(1) memory.",
  [(([1, 2, 1, 3, 2, 5],), [3, 5]), (([0, 1],), [0, 1]), (([4, -4],), [4, -4])],
  small=lambda r: (lambda v: (r.sample(v[2:] * 2 + v[:2], 2 * len(v) - 2),))(r.sample(range(-9, 10), r.randint(2, 7))), big=lambda r: (list(range(100_000)) * 2 + [-1, 200_000],),
  accept=lambda a, got, want: isinstance(got, (list, tuple)) and sorted(got) == sorted(want))

P("count_bits", "def count_bits(n):",
  "Return a list: for each number from 0 to n, how many ones are in its binary form? O(n), without bin() and bit_count().",
  [((5,), [0, 1, 1, 2, 1, 2]), ((0,), [0]), ((8,), [0, 1, 1, 2, 1, 2, 2, 3, 1])],
  small=lambda r: (r.randint(0, 70),), big=lambda r: (300_000,))

P("turn_bits", "def turn_bits(n):",
  "n is a number with 32 bits, 0 to 2 ** 32 - 1. Return the number whose 32 bits stand in the opposite order.",
  [((1,), 2**31), ((0,), 0), ((43261596,), 964176192), ((2**32 - 1,), 2**32 - 1)],
  small=lambda r: (r.randrange(2**32),), big=None)

P("largest_xor", "def largest_xor(nums):",
  "Return the largest value of a ^ b for two numbers of the list. No number is negative, and all are below 2 ** 31. The same place may be used twice.",
  [(([3, 10, 5, 25, 2, 8],), 28), (([7],), 0), (([1, 2, 3],), 3)],
  small=lambda r: ([r.randint(0, 40) for _ in range(r.randint(1, 8))],), big=lambda r: ([r.randrange(2**31) for _ in range(20_000)],), seconds=3)
