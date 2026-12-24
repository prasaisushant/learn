P("fewest_deletions", "def fewest_deletions(text):",
  "The text consists of the brackets ( ) [ ]. How few of them must be deleted, so that every bracket has its partner in the right order?",
  [(("([)]",), 2), (("(()",), 1), (("()[]",), 0), (("",), 0), (("([])[)]",), 1)],
  small=lambda r: ("".join(r.choice("()[]") for _ in range(r.randint(0, 10))),), big=lambda r: ("".join(r.choice("()[]") for _ in range(120)),), seconds=5)

P("different_digits", "def different_digits(low, high):",
  "How many numbers from low to high (both included, low is at least 1) have only different digits?",
  [((10, 327), 247), ((1, 20), 19), ((11, 11), 0), ((1, 9), 9)],
  small=lambda r: (lambda a, b: (min(a, b), max(a, b)))(r.randint(1, 3000), r.randint(1, 3000)), big=lambda r: (r.randint(1, 10**9), r.randint(10**17, 10**18)), seconds=4)

P("fewest_days", "def fewest_days(hours, limit):",
  "Each task takes hours[i], and never more than limit. A day has limit hours, and a task must not be split over two days. How few days are enough?",
  [(([1, 2, 3], 3), 2), (([3, 1, 3, 1, 1], 8), 2), (([5, 4, 3, 3], 8), 2), (([4], 4), 1)],
  small=lambda r: (lambda limit: ([r.randint(1, limit) for _ in range(r.randint(1, 7))], limit))(r.randint(2, 12)),
  big=lambda r: ([r.randint(1, 9) for _ in range(12)], 14), seconds=6)
