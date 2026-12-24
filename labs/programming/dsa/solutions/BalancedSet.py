class Node:
    def __init__(self, val):
        self.val, self.left, self.right, self.height = val, None, None, 1

def high(node):
    return node.height if node else 0

def update(node):
    node.height = max(high(node.left), high(node.right)) + 1

def rotate_right(node):
    new = node.left
    node.left, new.right = new.right, node
    update(node)
    update(new)
    return new

def rotate_left(node):
    new = node.right
    node.right, new.left = new.left, node
    update(node)
    update(new)
    return new

def fix(node):
    update(node)
    if high(node.left) > high(node.right) + 1:
        if high(node.left.left) < high(node.left.right):
            node.left = rotate_left(node.left)       # a bend: straighten it first
        return rotate_right(node)
    if high(node.right) > high(node.left) + 1:
        if high(node.right.right) < high(node.right.left):
            node.right = rotate_right(node.right)
        return rotate_left(node)
    return node

class BalancedSet:
    def __init__(self):
        self.root = None

    def insert(self, x):
        def put(node):
            if node is None:
                return Node(x)
            if x < node.val:
                node.left = put(node.left)
            elif x > node.val:
                node.right = put(node.right)
            return fix(node)
        self.root = put(self.root)

    def contains(self, x):
        node = self.root
        while node and node.val != x:
            node = node.left if x < node.val else node.right
        return node is not None

    def height(self):
        return high(self.root)
