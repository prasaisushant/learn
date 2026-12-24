def _table(r, rows=None, cols=None, low=0, high=9):
    rows = rows or r.randint(1, 5)
    cols = cols or r.randint(1, 5)
    return [[r.randint(low, high) for _ in range(cols)] for _ in range(rows)]

P("quarter_turn", "def quarter_turn(table):",
  "table has n rows and n columns. Turn it clockwise by a quarter. Change it in place and return nothing.",
  [(([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), [[7, 4, 1], [8, 5, 2], [9, 6, 3]]), (([[1]],), [[1]])],
  small=lambda r: (lambda n: (_table(r, n, n),))(r.randint(1, 5)),
  big=lambda r: (_table(r, 400, 400),), inplace=0)

P("spiral", "def spiral(table):",
  "Return all values of the table as one list, in the order of a spiral: along the top row to the right, down the last column, back along the bottom row, up the first column, and so on to the inside.",
  [(([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), [1, 2, 3, 6, 9, 8, 7, 4, 5]), (([[1, 2, 3]],), [1, 2, 3]), (([[1], [2]],), [1, 2])],
  small=lambda r: (_table(r),), big=lambda r: (_table(r, 400, 400),))

P("clear_lines", "def clear_lines(table):",
  "If a value is 0, set its whole row and its whole column to 0. Only the zeros of the original table count. Change the table in place and return nothing.",
  [(([[1, 1, 1], [1, 0, 1], [1, 1, 1]],), [[1, 0, 1], [0, 0, 0], [1, 0, 1]]), (([[0, 1]],), [[0, 0]])],
  small=lambda r: ([[r.choice([0, 1, 2, 3, 4]) for _ in range(c)] for c in [r.randint(1, 5)] for _ in range(r.randint(1, 5))],),
  big=lambda r: (_table(r, 400, 400, 0, 5),), inplace=0)

P("find_in_table", "def find_in_table(table, wanted):",
  "Each row is sorted from left to right, and each column from top to bottom. Return True if wanted is in the table, otherwise False. Do not look at every value.",
  [(([[1, 4, 7], [2, 5, 8], [3, 6, 9]], 5), True), (([[1, 4, 7], [2, 5, 8], [3, 6, 9]], 10), False), (([[1]], 0), False)],
  small=lambda r: (lambda t: (list(map(list, zip(*[sorted(c) for c in zip(*[sorted(row) for row in t])]))), r.randint(0, 20)))(_table(r, high=20)),
  big=lambda r: ([[i + j for j in range(700)] for i in range(700)], r.choice([-1, 2_000])), reads=10_000)

P("next_day", "def next_day(field):",
  "The game of life. field holds 1 (alive) and 0 (dead). All cells change at the same time: a living cell with 2 or 3 living neighbours (of 8) stays alive, a dead cell with exactly 3 becomes alive, all others are dead. Change field in place and return nothing.",
  [(([[0, 1, 0], [0, 1, 0], [0, 1, 0]],), [[0, 0, 0], [1, 1, 1], [0, 0, 0]]), (([[1]],), [[0]])],
  small=lambda r: (_table(r, high=1),), big=lambda r: (_table(r, 150, 150, 0, 1),), inplace=0)
