def _g(r, letters, top=5): 
    h, w = r.randint(1, top), r.randint(1, top); return [[r.choice(letters) for _ in range(w)] for _ in range(h)]

P("islands", "def islands(grid):",
  "1 is land, 0 is water. Land that touches up, down, left or right belongs to one island. How many islands are there?",
  [(([[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]],), 2), (([[0]],), 0), (([[1, 0], [0, 1]],), 2)],
  small=lambda r: (_g(r, [0, 1]),), big=lambda r: ([[1] * 400 for _ in range(400)],))

P("paint", "def paint(image, r, c, colour):",
  "Paint the cell (r, c), and everything of the same colour that is connected with it (up, down, left, right), with the new colour. Return the image.",
  [(([[1, 1, 1], [1, 1, 0], [1, 0, 1]], 1, 1, 2), [[2, 2, 2], [2, 2, 0], [2, 0, 1]]), (([[0, 0], [0, 0]], 0, 0, 0), [[0, 0], [0, 0]])],
  small=lambda r: (lambda g: (g, r.randrange(len(g)), r.randrange(len(g[0])), r.randint(0, 2)))(_g(r, [0, 1, 1])), big=lambda r: ([[1] * 400 for _ in range(400)], 0, 0, 2))

P("fire_minutes", "def fire_minutes(grid):",
  "0 is empty, 1 a tree, 2 a burning tree. Each minute, the fire jumps from every burning tree to its neighbours (up, down, left, right). After how many minutes do all trees burn? -1 if some never do.",
  [(([[2, 1, 1], [1, 1, 0], [0, 1, 1]],), 4), (([[2, 1, 1], [0, 1, 1], [1, 0, 1]],), -1), (([[0, 2]],), 0), (([[0]],), 0)],
  small=lambda r: (_g(r, [0, 1, 1, 1, 2], 4),), big=lambda r: ([[2] + [1] * 399] + [[1] * 400 for _ in range(399)],))

P("water_distance", "def water_distance(grid):",
  "0 is water, 1 is land. Return a table that says for each cell how many steps (up, down, left, right) it is to the nearest water. There is at least one 0.",
  [(([[0, 0, 0], [0, 1, 0], [1, 1, 1]],), [[0, 0, 0], [0, 1, 0], [1, 2, 1]]), (([[0]],), [[0]])],
  small=lambda r: (lambda g: (g[0].__setitem__(0, 0), (g,))[1])(_g(r, [0, 1, 1, 1])), big=lambda r: ([[0] + [1] * 399] + [[1] * 400 for _ in range(399)],))

P("maze", "def maze(grid, breaks):",
  "0 is free, 1 is a wall. You go from the upper left corner to the lower right one, up, down, left, right. You may break through at most breaks walls. Both corners are free. Return the smallest number of steps, or -1.",
  [(([[0, 0, 0], [1, 1, 0], [0, 0, 0], [0, 1, 1], [0, 0, 0]], 1), 6), (([[0, 1, 1], [1, 1, 1], [1, 0, 0]], 1), -1), (([[0]], 0), 0), (([[0, 1, 0]], 1), 2)],
  small=lambda r: (lambda g: (g[0].__setitem__(0, 0), g[-1].__setitem__(-1, 0), (g, r.randint(0, 3)))[2])(_g(r, [0, 1])), big=lambda r: ([[0] * 100] + [[1] * 99 + [0] if i % 2 else [0] * 100 for i in range(99)], 5))
