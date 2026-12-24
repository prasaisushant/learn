def shorten(roots, sentence):
    trie = {}
    for root in roots:
        node = trie
        for c in root:
            node = node.setdefault(c, {})
        node["end"] = root

    def replace(word):
        node = trie
        for c in word:
            if c not in node:
                return word
            node = node[c]
            if "end" in node:
                return node["end"]
        return word

    return " ".join(replace(word) for word in sentence.split())
