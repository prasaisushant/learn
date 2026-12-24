from structures import make_tree

def lowest_common(root, a, b):
    def find(node):
        if node is None or node.val in (a, b):
            return node
        left, right = find(node.left), find(node.right)
        if left and right:
            return node
        return left or right

    return find(root).val
