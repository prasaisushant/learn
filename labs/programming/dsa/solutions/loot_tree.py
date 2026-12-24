from structures import make_tree

def loot_tree(root):
    def go(node):
        if node is None:
            return 0, 0
        left_without, left_with = go(node.left)
        right_without, right_with = go(node.right)
        without = max(left_without, left_with) + max(right_without, right_with)
        with_me = node.val + left_without + right_without
        return without, with_me

    return max(go(root))
