def share_coins(root):
    moves = 0

    def surplus(node):
        nonlocal moves
        if node is None:
            return 0
        left, right = surplus(node.left), surplus(node.right)
        moves += abs(left) + abs(right)
        return node.val + left + right - 1

    surplus(root)
    return moves

from structures import make_tree
