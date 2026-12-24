class WordBook:
    def __init__(self):
        self.root = {}

    def add(self, word):
        node = self.root
        for c in word:
            node = node.setdefault(c, {})
        node["end"] = {}

    def find(self, pattern):
        def fits(node, i):
            if i == len(pattern):
                return "end" in node
            if pattern[i] != ".":
                return pattern[i] in node and fits(node[pattern[i]], i + 1)
            return any(fits(child, i + 1) for c, child in node.items() if c != "end")

        return fits(self.root, 0)
