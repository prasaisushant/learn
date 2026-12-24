from structures import make_tree, tree_values

def rotate_tree(root):
    if root is None or root.left is None:
        return root
    new = root.left
    root.left = new.right          # the 3 changes its parent
    new.right = root
    return new
