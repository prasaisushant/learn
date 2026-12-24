from structures import make_tree, tree_values

def delete_value(root, value):
    if root is None:
        return None
    if value < root.val:
        root.left = delete_value(root.left, value)
    elif value > root.val:
        root.right = delete_value(root.right, value)
    elif root.left is None:
        return root.right
    elif root.right is None:
        return root.left
    else:
        follower = root.right
        while follower.left:
            follower = follower.left
        root.val = follower.val
        root.right = delete_value(root.right, follower.val)
    return root
