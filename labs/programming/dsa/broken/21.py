def longest_way(root):
    def height(node):
        if node is None:
            return 0
        return max(height(node.left), height(node.right)) + 1

    if root is None:
        return 0
    return height(root.left) + height(root.right)
