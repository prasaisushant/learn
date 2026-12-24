from structures import make_tree

def best_path(root):
    best = float("-inf")
    def report(node):
        nonlocal best
        if node is None:
            return 0
        a = max(report(node.left), 0)
        b = max(report(node.right), 0)
        best = max(best, a + node.val + b)
        return node.val + max(a, b)

    report(root)
    return best
