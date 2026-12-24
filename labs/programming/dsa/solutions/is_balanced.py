from structures import make_tree

def is_balanced(root):
    def check(node):
        if node is None:
            return 0
        a = check(node.left)
        b = check(node.right)
        if a == -1 or b == -1 or abs(a - b) > 1:
            return -1
        return max(a, b) + 1

    return check(root) != -1
