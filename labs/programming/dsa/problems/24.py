import math

_t = lambda r, low=0, n=9: structures.random_tree(r, [r.randint(0, 9) for _ in range(r.randint(low, n))])

P("rotate_tree", "def rotate_tree(root):",
  "Rotate the tree to the right: the left child becomes the root, the old root becomes its right child, and the subtree between them changes its parent. Return the new root. Without a left child, nothing changes.",
  [(([4, 2, 5, 1, 3],), [2, 1, 4, None, None, 3, 5]), (([1],), [1]), (([],), []), (([1, None, 2],), [1, None, 2]), (([2, 1],), [1, None, 2])],
  small=lambda r: (_t(r),), takes=("tree",), gives="tree")

def _set_calls(r, n):
    return [("BalancedSet", ())] + [r.choice([("insert", (r.randint(0, 20),)), ("insert", (r.randint(0, 20),)), ("contains", (r.randint(0, 20),))]) for _ in range(n)]

def _set_ok(calls, got, want):
    if len(got) != len(want): return False
    inside = set()
    for (name, values), g, w in zip(calls, got, want):
        if name == "insert": inside.add(values[0])
        if name == "height":
            if type(g) is not int or not math.log2(len(inside) + 1) <= g <= 2 * math.log2(len(inside) + 1) + 1: return False
            if len(inside) == 3 and g != 2: return False
        elif g != w: return False
    return True

P("BalancedSet", "class BalancedSet:",
  "A search tree that keeps itself balanced. insert(x) adds x (nothing happens if it is there already), contains(x) returns True or False, height() returns the number of nodes on the longest way down. The height must stay below 2 * log2(n + 1) + 1, whatever the order. With three values it must be 2.",
  [(([("BalancedSet", ())] + [("insert", (i,)) for i in range(1, 8)] + [("height", ()), ("contains", (4,)), ("contains", (9,))]), [None] * 8 + [3, True, False]), ([("BalancedSet", ()), ("insert", (3,)), ("insert", (1,)), ("insert", (2,)), ("height", ())], [None] * 4 + [2]), ([("BalancedSet", ()), ("insert", (1,)), ("insert", (3,)), ("insert", (2,)), ("height", ())], [None] * 4 + [2])],
  small=lambda r: _set_calls(r, 14) + [("height", ())], big=lambda r: [("BalancedSet", ())] + [("insert", (i,)) for i in range(20_000)] + [("height", ())] + [("contains", (i,)) for i in range(20_000)],
  design=True, seconds=3, accept=_set_ok)

def _bst(r):
    root = None
    for v in r.sample(range(25), r.randint(0, 10)):
        node, new = root, structures.TreeNode(v)
        if root is None: root = new; continue
        while True:
            side = "left" if v < node.val else "right"
            if getattr(node, side) is None: setattr(node, side, new); break
            node = getattr(node, side)
    return structures.tree_values(root) if root else []

def _check(values):
    ok = [True]
    def walk(n, lo, hi):
        if not n: return [], 0
        if not lo < n.val < hi: ok[0] = False
        a, h = walk(n.left, lo, n.val); b, k = walk(n.right, n.val, hi)
        if abs(h - k) > 1: ok[0] = False
        return a + [n.val] + b, max(h, k) + 1
    inside = walk(structures.make_tree(values), float("-inf"), float("inf"))[0]
    return inside if ok[0] else None

P("balance_tree", "def balance_tree(root):",
  "Build a search tree with the same values in which the heights left and right differ by at most 1 at each node. The large test is a chain of 50,000 nodes.",
  [(([1, None, 2, None, 3],), [2, 1, 3]), (([],), []), (([2, 1, 3],), [2, 1, 3])],
  small=lambda r: (_bst(r),), big=lambda r: ([0] + [x for i in range(1, 50_000) for x in (None, i)],), takes=("tree",), gives="tree",
  accept=lambda a, got, want: _check(got) == sorted(v for v in a[0] if v is not None))

def _pages(keys, width):
    if len(keys) <= width: return [keys, []]
    step = len(keys) / (width + 1); cuts = [int(step * (i + 1)) for i in range(width)]
    parts, last = [], 0
    for c in cuts: parts.append(keys[last:c]); last = c + 1
    return [[keys[c] for c in cuts], [_pages(p, width) for p in parts + [keys[last:]]]]

P("pages_read", "def pages_read(page, key):",
  "A page of a B-tree is a list [keys, children]. keys is sorted. A leaf has no children, every other page has one more child than keys: child i holds what is smaller than keys[i], the last child what is larger than all keys. Search key, and return [is it there?, how many pages were read].",
  [(([[10, 20], [[[3, 7], []], [[12], []], [[25, 30], []]]], 12), [True, 2]), (([[10, 20], [[[3, 7], []], [[12], []], [[25, 30], []]]], 20), [True, 1]), (([[10, 20], [[[3, 7], []], [[12], []], [[25, 30], []]]], 8), [False, 2]), (([[5], []], 6), [False, 1])],
  small=lambda r: (_pages(sorted(r.sample(range(60), r.randint(1, 40))), r.randint(2, 4)), r.randint(0, 60)), big=lambda r: (_pages(list(range(0, 400_000, 2)), 100), 200_001))
