from structures import make_tree

def inorder(root):
    result, stack = [], []
    node = root
    while node or stack:
        while node:                 # left, as far as possible
            stack.append(node)
            node = node.left
        node = stack.pop()
        result.append(node.val)
        node = node.right
    return result
