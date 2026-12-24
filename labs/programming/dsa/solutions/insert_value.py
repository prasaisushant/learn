from structures import TreeNode, make_tree, tree_values

def insert_value(root, value):
    new = TreeNode(value)
    if root is None:
        return new
    node = root
    while True:
        side = "left" if value < node.val else "right"
        child = getattr(node, side)
        if child is None:
            setattr(node, side, new)
            return root
        node = child
