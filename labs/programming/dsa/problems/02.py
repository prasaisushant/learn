P("has_duplicate", "def has_duplicate(numbers):",
  "Return True if at least one value occurs twice or more in the list numbers, otherwise False.",
  [(([3, 1, 4, 1],), True), (([1, 2, 3],), False), (([],), False)],
  small=lambda r: ([r.randint(0, 20) for _ in range(r.randint(0, 7))],),
  big=lambda r: (r.sample(range(10**9), 100_000),))

P("missing_ticket", "def missing_ticket(tickets):",
  "The list tickets holds n different numbers out of 0, 1, 2, ..., n, in any order. Exactly one number is missing. Return it.",
  [(([3, 0, 1],), 2), (([0],), 1), (([1],), 0), (([],), 0)],
  small=lambda r: (lambda n: (r.sample(range(n + 1), n),))(r.randint(0, 9)),
  big=lambda r: (r.sample(range(200_001), 200_000),))

P("shared_customers", "def shared_customers(first, second):",
  "Return the sorted list of all customer numbers that occur in both lists. Each number appears once in the answer.",
  [(([4, 9, 5, 4], [9, 4, 9, 8]), [4, 9]), (([1], [2]), []), (([], [1]), [])],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 7))], [r.randint(0, 9) for _ in range(r.randint(0, 7))]),
  big=lambda r: ([r.randint(0, 10**9) for _ in range(100_000)], [r.randint(0, 10**9) for _ in range(100_000)]))
