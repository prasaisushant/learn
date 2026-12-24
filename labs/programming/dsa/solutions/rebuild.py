from structures import TreeNode, tree_values

def rebuild(preorder, inorder):
    place = {value: i for i, value in enumerate(inorder)}
    roots = iter(preorder)

    def build(lo, hi):                     # the part lo to hi - 1 of inorder
        if lo == hi:
            return None
        node = TreeNode(next(roots))
        middle = place[node.val]
        node.left = build(lo, middle)      # first left, as in preorder
        node.right = build(middle + 1, hi)
        return node

    return build(0, len(inorder))
