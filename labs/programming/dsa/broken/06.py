def group_mixed_names(words):
    groups = {}
    for word in words:
        key = "".join(set(word))
        if key not in groups:
            groups[key] = []
        else:
            groups[key].append(word)
    return list(groups.values())
