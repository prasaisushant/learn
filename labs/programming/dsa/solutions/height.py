from structures import make_tree

def height(root):
    if root is None:
        return 0
    return max(height(root.left), height(root.right)) + 1
