from collections import deque
from structures import make_tree

def levels(root):
    result = []
    line = deque([root] if root else [])
    while line:
        level = []
        for _ in range(len(line)):          # exactly this level
            node = line.popleft()
            level.append(node.val)
            if node.left:
                line.append(node.left)
            if node.right:
                line.append(node.right)
        result.append(level)
    return result
