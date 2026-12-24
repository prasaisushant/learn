"""The node types that the problems use, and helpers to build and show them.

LeetCode writes a linked list as [1, 2, 3] and a tree in level order, as in
[8, 3, 10, None, 6]. The judge does the same with the functions below.
"""
from collections import deque


class ListNode:
    """One node of a linked list."""

    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


class TreeNode:
    """One node of a binary tree."""

    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def make_list(values):
    """[1, 2, 3] becomes 1 -> 2 -> 3. Returns the first node, or None."""
    dummy = tail = ListNode()
    for value in values:
        tail.next = ListNode(value)
        tail = tail.next
    return dummy.next


def list_values(node, limit=1_000_000):
    """1 -> 2 -> 3 becomes [1, 2, 3]. Stops with an error if the list is a circle."""
    values = []
    while node:
        values.append(node.val)
        node = node.next
        if len(values) > limit:
            raise ValueError("this list never ends: it contains a circle")
    return values


def make_tree(values):
    """Level order becomes a tree. The children of a missing node are left out."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    waiting = deque([root])
    rest = iter(values[1:])
    while waiting:
        node = waiting.popleft()
        for side in ("left", "right"):
            value = next(rest, None)
            if value is not None:
                child = TreeNode(value)
                setattr(node, side, child)
                waiting.append(child)
    return root


def tree_values(root):
    """A tree becomes level order, without the None values at the end."""
    values = []
    waiting = deque([root])
    while waiting:
        node = waiting.popleft()
        if node is None:
            values.append(None)
            continue
        values.append(node.val)
        waiting.append(node.left)
        waiting.append(node.right)
    while values and values[-1] is None:
        values.pop()
    return values


def random_tree(r, values):
    """A tree of random shape with these values, in level order. r is a random.Random."""
    root, free = None, []
    for value in values:
        node = TreeNode(value)
        if root is None:
            root = node
        else:
            parent, side = free.pop(r.randrange(len(free)))
            setattr(parent, side, node)
        free += [(node, "left"), (node, "right")]
    return tree_values(root) if root else []
