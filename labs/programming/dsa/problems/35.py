P("count_paths", "def count_paths(grid):",
  "You go from the upper left to the lower right cell, only to the right or down. 1 is a wall, 0 is free. In how many ways is this possible?",
  [(([[0, 0, 0], [0, 1, 0], [0, 0, 0]],), 2), (([[0, 1], [0, 0]],), 1), (([[1]],), 0), (([[0, 0, 0], [0, 0, 0]],), 3)],
  small=lambda r: (lambda h, w: ([[int(r.random() < 0.25) for _ in range(w)] for _ in range(h)],))(r.randint(1, 5), r.randint(1, 5)), big=lambda r: ([[0] * 300 for _ in range(300)],))

P("cheapest_path", "def cheapest_path(grid):",
  "You go from the upper left to the lower right cell, only to the right or down. Each cell costs its number. Return the smallest sum, first and last cell included.",
  [(([[1, 3, 1], [1, 5, 1], [4, 2, 1]],), 7), (([[1, 2, 3], [4, 5, 6]],), 12), (([[5]],), 5)],
  small=lambda r: (lambda h, w: ([[r.randint(0, 9) for _ in range(w)] for _ in range(h)],))(r.randint(1, 5), r.randint(1, 5)), big=lambda r: ([[r.randint(0, 99) for _ in range(400)] for _ in range(400)],))

_w = lambda r, letters, low, high: "".join(r.choice(letters) for _ in range(r.randint(low, high)))

P("common_letters", "def common_letters(a, b):",
  "Strike out letters in both texts until the same is left in both. The order stays. Return the greatest possible length of what is left.",
  [(("abcde", "ace"), 3), (("abc", "def"), 0), (("", "abc"), 0), (("bqdab", "abcbdab"), 4)],
  small=lambda r: (_w(r, "abc", 0, 7), _w(r, "abc", 0, 7)), big=lambda r: (_w(r, "abcd", 700, 700), _w(r, "abcd", 700, 700)), seconds=3)

P("edit_distance", "def edit_distance(a, b):",
  "One step inserts a letter, deletes one, or replaces one. How few steps turn a into b?",
  [(("kitten", "sitting"), 3), (("horse", "ros"), 3), (("", "abc"), 3), (("tea", "tea"), 0)],
  small=lambda r: (_w(r, "abc", 0, 6), _w(r, "abc", 0, 6)), big=lambda r: (_w(r, "abcd", 600, 600), _w(r, "abcd", 600, 600)), seconds=3)

P("largest_square", "def largest_square(grid):",
  "The table contains 0 and 1. Return the area of the largest square that consists only of 1.",
  [(([[1, 0, 1, 0, 0], [1, 0, 1, 1, 1], [1, 1, 1, 1, 1], [1, 0, 0, 1, 0]],), 4), (([[0]],), 0), (([[1, 1], [1, 1]],), 4)],
  small=lambda r: (lambda h, w: ([[int(r.random() < 0.75) for _ in range(w)] for _ in range(h)],))(r.randint(1, 6), r.randint(1, 6)), big=lambda r: ([[1] * 400 for _ in range(400)],))
