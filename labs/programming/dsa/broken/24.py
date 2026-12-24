from structures import TreeNode

def rotate_tree(root):
    if root is None or root.left is None:
        return root
    new = root.left
    root.left = None
    new.right = root
    return new
