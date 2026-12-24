class Trie:
    def __init__(self):
        self.root = {}

    def add(self, word):
        node = self.root
        for c in word:
            node = node.setdefault(c, {})
        node["end"] = True

    def walk(self, text):
        node = self.root
        for c in text:
            if c not in node:
                return None
            node = node[c]
        return node

    def has(self, word):
        node = self.walk(word)
        return node is not None and "end" in node

    def begins(self, start):
        return self.walk(start) is not None
