_t = lambda r, low=0, n=10: structures.random_tree(r, [r.randint(-6, 9) for _ in range(r.randint(low, n))])
_big = list(range(65_535))

P("is_balanced", "def is_balanced(root):",
  "At each node, the heights of the left and the right subtree may differ by at most 1. Is this true for the whole tree? Aim for O(n). (The judge only measures the time, and cannot tell O(n) from O(n log n) here.)",
  [(([1, 2, 3, None, None, 4, 5],), True), (([1, 2, None, 3],), False), (([],), True), (([1, 2, 3, 4, None, None, 5, 6, None, None, 7],), False)],
  small=lambda r: (_t(r, 0, 7),), big=lambda r: (_big,), takes=("tree",))

P("longest_way", "def longest_way(root):",
  "Return the length of the longest way between any two nodes, counted in links. It does not have to lead through the root.",
  [(([1, 2, 3, 4, 5],), 3), (([1],), 0), (([],), 0), (([1, 2, None, 3, 4, 5, None, None, 6],), 4)],
  small=lambda r: (_t(r),), big=lambda r: ([0] + [x for i in range(1, 9_000) for x in (i, None)],), takes=("tree",))

P("best_path", "def best_path(root):",
  "A path runs from any node to any node along the links, each node at most once. Return the largest sum of the values on a path. The tree has at least one node.",
  [(([-10, 9, 20, None, None, 15, 7],), 42), (([-3],), -3), (([2, -1],), 2), (([1, 2, 3],), 6)],
  small=lambda r: (_t(r, 1),), big=lambda r: (_big,), takes=("tree",))

P("path_with_sum", "def path_with_sum(root, target):",
  "Is there a way from the root down to a leaf whose values have the sum target? An empty tree has no way.",
  [(([5, 4, 8, 11, None, 13, 4], 20), True), (([1, 2], 1), False), (([], 0), False), (([1, 2, 3], 5), False), (([0], 0), True)],
  small=lambda r: (_t(r), r.randint(-5, 15)), big=lambda r: (_big, -1), takes=("tree", None))

def _two(r):
    n = r.randint(2, 10); a, b = r.sample(range(n), 2)
    return (structures.random_tree(r, r.sample(range(n), n)), a, b)

P("lowest_common", "def lowest_common(root, a, b):",
  "All values are different, and a and b are in the tree. Return the value of the lowest node that has both of them below it. A node also counts as below itself.",
  [(([3, 5, 1, 6, 2, 0, 8], 6, 2), 5), (([3, 5, 1, 6, 2, 0, 8], 5, 2), 5), (([3, 5, 1, 6, 2, 0, 8], 6, 8), 3)],
  small=_two, big=lambda r: (_big, 65_533, 65_534), takes=("tree", None, None))

def _orders(r):
    n = r.randint(0, 10); values = r.sample(range(20), n)
    root = structures.make_tree(structures.random_tree(r, values)); pre, ino = [], []
    def walk(x):
        if x: pre.append(x.val); walk(x.left); ino.append(x.val); walk(x.right)
    walk(root)
    return (pre, ino)

P("rebuild", "def rebuild(preorder, inorder):",
  "All values are different. Build the tree again from both orders: preorder (node, left, right) and inorder (left, node, right). O(n).",
  [(([8, 3, 6, 10], [3, 6, 8, 10]), [8, 3, 10, None, 6]), (([], []), []), (([1, 2], [2, 1]), [1, 2])],
  small=_orders, big=lambda r: (lambda n: (n, n[::-1]))(list(range(9_000))), gives="tree", seconds=0.5)

P("good_nodes", "def good_nodes(root):",
  "A node is good if no node on the way from the root to it has a larger value. How many good nodes are there?",
  [(([3, 1, 4, 3, None, 1, 5],), 4), (([3, 3, None, 4, 2],), 3), (([1],), 1), (([],), 0)],
  small=lambda r: (_t(r),), big=lambda r: (_big,), takes=("tree",))
