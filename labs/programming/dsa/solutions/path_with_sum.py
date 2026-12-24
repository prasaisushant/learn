from structures import make_tree

def path_with_sum(root, target):
    if root is None:
        return False
    rest = target - root.val
    if root.left is None and root.right is None:
        return rest == 0
    return path_with_sum(root.left, rest) or path_with_sum(root.right, rest)
