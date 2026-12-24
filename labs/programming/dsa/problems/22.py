def _bst(r, low=0, n=10):
    root = None
    for v in r.sample(range(25), r.randint(low, n)):
        node, new = root, structures.TreeNode(v)
        if root is None: root = new; continue
        while True:
            side = "left" if v < node.val else "right"
            if getattr(node, side) is None: setattr(node, side, new); break
            node = getattr(node, side)
    return structures.tree_values(root) if root else []

def _full(n):
    def build(lo, hi):
        if lo >= hi: return None
        m = (lo + hi) // 2
        return structures.TreeNode(m, build(lo, m), build(m + 1, hi))
    return structures.tree_values(build(0, n))

def _check(values):
    """The sorted values of a correct search tree, or None. And whether it is balanced."""
    ok = [True]
    def walk(n, lo, hi):
        if not n: return [], 0
        if not lo < n.val < hi: ok[0] = False
        a, h = walk(n.left, lo, n.val); b, k = walk(n.right, n.val, hi)
        if abs(h - k) > 1: ok.append(False)
        return a + [n.val] + b, max(h, k) + 1
    try:
        inside = walk(structures.make_tree(values), float("-inf"), float("inf"))[0]
    except TypeError:
        return None, False
    return (inside if ok[0] else None), len(ok) == 1

P("is_search_tree", "def is_search_tree(root):",
  "At each node, all values on the left must be smaller, and all on the right larger. Is this true for the whole tree?",
  [(([8, 3, 10, 1, 6],), True), (([5, 3, 8, None, None, 4, 9],), False), (([],), True), (([2, 2],), False)],
  small=lambda r: ((_bst(r) if r.random() < .5 else structures.random_tree(r, [r.randint(0, 9) for _ in range(r.randint(0, 5))])),),
  big=lambda r: (_full(60_000),), takes=("tree",))

P("insert_value", "def insert_value(root, value):",
  "Insert value into the search tree and return the root. It is not in the tree yet. Any correct search tree is accepted.",
  [(([8, 3, 10, 1], 6), [8, 3, 10, 1, 6]), (([], 5), [5])],
  small=lambda r: (lambda t: (t, r.choice([v for v in range(30) if v not in t])))(_bst(r)), big=lambda r: (_full(60_000), 60_000), takes=("tree", None), gives="tree",
  accept=lambda a, got, want: _check(got)[0] == sorted([v for v in a[0] if v is not None] + [a[1]]))

P("delete_value", "def delete_value(root, value):",
  "Delete value from the search tree, if it is in it, and return the root. Any correct search tree is accepted.",
  [(([8, 3, 10, 1, 6], 3), [8, 6, 10, 1]), (([8, 3, 10], 8), [10, 3]), (([], 5), []), (([5], 5), []), (([5], 4), [5])],
  small=lambda r: (_bst(r), r.randint(0, 24)), big=lambda r: (_full(60_000), 30_000), takes=("tree", None), gives="tree",
  accept=lambda a, got, want: _check(got)[0] == sorted(v for v in a[0] if v is not None and v != a[1]))

P("kth_in_tree", "def kth_in_tree(root, k):",
  "Return the k-th smallest value of the search tree. k is between 1 and the number of nodes.",
  [(([8, 3, 10, 1, 6], 3), 6), (([5], 1), 5), (([2, 1, 3], 3), 3)],
  small=lambda r: (lambda t: (t, r.randint(1, len([v for v in t if v is not None]))))(_bst(r, 1)), big=lambda r: (_full(60_000), 5), takes=("tree", None))

P("balanced_from_sorted", "def balanced_from_sorted(nums):",
  "nums is sorted, without duplicates. Build a search tree with these values in which the heights left and right differ by at most 1 at each node. O(n).",
  [(([1, 2, 3, 4, 5],), [3, 2, 5, 1, None, 4]), (([],), []), (([7],), [7])],
  small=lambda r: (sorted(r.sample(range(30), r.randint(0, 12))),), big=lambda r: (list(range(60_000)),), gives="tree",
  accept=lambda a, got, want: _check(got) == (a[0], True))
