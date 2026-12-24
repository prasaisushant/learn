def complete(words, typed):
    root = {"words": []}
    for word in sorted(words):
        node = root
        for c in word:
            node = node.setdefault(c, {"words": []})
            if len(node["words"]) < 3:
                node["words"].append(word)

    result = []
    node = root
    for c in typed:
        node = node.get(c, {"words": []})
        result.append(node["words"])
    return result
