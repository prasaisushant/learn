def route(rules, address):
    root = {}
    for start, name in rules.items():
        node = root
        for bit in start:
            node = node.setdefault(bit, {})
        node["name"] = name

    node = root
    for bit in address:
        if bit not in node:
            break
        node = node[bit]
    return node.get("name", root.get("name"))
