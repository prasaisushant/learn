def levels(root):
    result = []
    line = [root] if root else []
    while line:
        level = []
        for node in line[:2 ** len(result)][:2]:
            line = line[1:]
            level.append(node.val)
            if node.left:
                line.append(node.left)
            if node.right:
                line.append(node.right)
        result.append(level)
    return result
