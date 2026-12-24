P("best_day", "def best_day(sales):",
  "Return the position of the largest value in the list sales. If it occurs several times, return the first position. If the list is empty, return -1.",
  [(([910, 1240, 655, 1080],), 1), (([700, 900, 900],), 1), (([],), -1), (([-5, -2, -9],), 1)],
  small=lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 8))],),
  big=lambda r: ([r.randint(0, 10**9) for _ in range(200_000)],))

P("count_above", "def count_above(temperatures, limit):",
  "Return how many values of the list temperatures are larger than limit.",
  [(([71, 80, 85, 80, 92], 80), 2), (([], 10), 0), (([5, 5], 5), 0)],
  small=lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))], r.randint(0, 9)),
  big=lambda r: ([r.randint(0, 100) for _ in range(200_000)], 50))

P("second_best", "def second_best(sales):",
  "Return the second largest different value of the list sales, or None if there is none.",
  [(([910, 1240, 655, 1080],), 1080), (([900, 900, 700],), 700), (([5, 5],), None), (([],), None), (([-3, -1],), -3)],
  small=lambda r: ([r.randint(-5, 5) for _ in range(r.randint(0, 7))],),
  big=lambda r: ([r.randint(0, 10**9) for _ in range(200_000)],))

P("is_rising", "def is_rising(numbers):",
  "Return True if each value of the list numbers is larger than the one before it, otherwise False.",
  [(([1, 4, 9],), True), (([1, 4, 4],), False), (([],), True), (([7],), True)],
  small=lambda r: (sorted(r.sample(range(12), r.randint(0, 5))) if r.random() < .5 else [r.randint(0, 9) for _ in range(r.randint(0, 5))],),
  big=lambda r: (list(range(200_000)),))
