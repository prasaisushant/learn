from structures import TreeNode, make_tree, tree_values

def balance_tree(root):
    values, stack, node = [], [], root
    while node or stack:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        values.append(node.val)
        node = node.right

    def build(lo, hi):
        if lo >= hi:
            return None
        middle = (lo + hi) // 2
        return TreeNode(values[middle], build(lo, middle), build(middle + 1, hi))

    return build(0, len(values))
