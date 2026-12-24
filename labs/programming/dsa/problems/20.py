_t = lambda r, low=0, n=10: structures.random_tree(r, [r.randint(-5, 9) for _ in range(r.randint(low, n))])
_big = list(range(65_535))

P("height", "def height(root):",
  "Return how many nodes the longest way from the root down to a leaf has. An empty tree has the height 0.",
  [(([8, 3, 10, None, 6],), 3), (([],), 0), (([1],), 1), (([1, 2, None, 3],), 3)],
  small=lambda r: (_t(r),), big=lambda r: (_big,), takes=("tree",))

P("inorder", "def inorder(root):",
  "Return the values in the order left, node, right. Do it without recursion: the large test is a chain of 60,000 nodes.",
  [(([8, 3, 10, None, 6],), [3, 6, 8, 10]), (([],), []), (([1, None, 2],), [1, 2])],
  small=lambda r: (_t(r),), big=lambda r: ([0] + [x for i in range(1, 60_000) for x in (i, None)],), takes=("tree",))

P("levels", "def levels(root):",
  "Return a list for each level, from top to bottom, with the values from left to right.",
  [(([8, 3, 10, None, 6],), [[8], [3, 10], [6]]), (([],), []), (([1],), [[1]])],
  small=lambda r: (_t(r),), big=lambda r: (_big,), takes=("tree",))

P("turn_tree", "def turn_tree(root):",
  "Exchange left and right at each node, and return the root.",
  [(([8, 3, 10, None, 6],), [8, 10, 3, None, None, 6]), (([],), []), (([1, 2],), [1, None, 2])],
  small=lambda r: (_t(r),), big=lambda r: (_big,), takes=("tree",), gives="tree")

P("same_tree", "def same_tree(a, b):",
  "Do both trees have the same shape and the same values?",
  [(([1, 2, 3], [1, 2, 3]), True), (([1, 2], [1, None, 2]), False), (([], []), True), (([1], []), False), (([1, 2, 3], [1, 2, 4]), False)],
  small=lambda r: (lambda a: (a, a[:] if r.random() < .5 else _t(r, 0, 3)))(_t(r, 0, 4)), big=lambda r: (_big, _big[:]), takes=("tree", "tree"))

P("right_view", "def right_view(root):",
  "You stand to the right of the tree. Return the values that you see, from top to bottom: the last one of each level.",
  [(([8, 3, 10, None, 6],), [8, 10, 6]), (([],), []), (([1, 2],), [1, 2])],
  small=lambda r: (_t(r),), big=lambda r: (_big,), takes=("tree",))
