def find_words(grid, words):
    root = {}
    for word in words:
        node = root
        for c in word:
            node = node.setdefault(c, {})
        node["word"] = word

    found = []
    def walk(r, c, node):
        letter = grid[r][c]
        if letter not in node:
            return
        child = node[letter]
        if "word" in child:
            found.append(child.pop("word"))          # each word only once
        grid[r][c] = "#"                             # used on this way
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < len(grid) and 0 <= c2 < len(grid[0]):
                walk(r2, c2, child)
        grid[r][c] = letter                          # free again
        if not child:
            del node[letter]                         # nothing left to find here

    for r in range(len(grid)):
        for c in range(len(grid[0])):
            walk(r, c, root)
    return sorted(found)
