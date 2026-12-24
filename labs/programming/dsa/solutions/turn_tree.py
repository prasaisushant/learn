from structures import make_tree, tree_values

def turn_tree(root):
    if root:
        root.left, root.right = turn_tree(root.right), turn_tree(root.left)
    return root
