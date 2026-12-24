from structures import make_tree

def good_nodes(root):
    def count(node, largest):
        if node is None:
            return 0
        good = 1 if node.val >= largest else 0
        largest = max(largest, node.val)
        return good + count(node.left, largest) + count(node.right, largest)

    return count(root, float("-inf"))
