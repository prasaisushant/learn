from structures import make_tree

def longest_way(root):
    best = 0
    def height(node):
        nonlocal best
        if node is None:
            return 0
        a, b = height(node.left), height(node.right)
        best = max(best, a + b)            # what I know
        return max(a, b) + 1               # what I report

    height(root)
    return best
