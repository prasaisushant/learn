from collections import deque

def right_view(root):
    result = []
    line = deque([root] if root else [])
    while line:
        result.append(line[-1].val)
        for _ in range(len(line)):
            node = line.popleft()
            if node.left:
                line.append(node.left)
            if node.right:
                line.append(node.right)
    return result
