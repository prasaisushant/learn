def weak_links(n, links):
    near = [[] for _ in range(n)]
    for i, (a, b) in enumerate(links):
        near[a].append((b, i))                              # i is the number of the link
        near[b].append((a, i))

    number = [None] * n
    low = [0] * n
    count = 0
    result = []
    for root in range(n):
        if number[root] is not None:
            continue
        number[root] = low[root] = count
        count += 1
        stack = [(root, None, None, iter(near[root]))]     # node, parent, link on which we came
        while stack:
            node, parent, came, ways = stack[-1]
            other, i = next(ways, (None, None))
            if other is None:                             # finished: report to the parent
                stack.pop()
                if parent is not None:
                    low[parent] = min(low[parent], low[node])
                    if low[node] > number[parent]:
                        result.append(sorted([parent, node]))
            elif number[other] is None:                   # go down
                number[other] = low[other] = count
                count += 1
                stack.append((other, node, i, iter(near[other])))
            elif i != came:                               # a way back up
                low[node] = min(low[node], number[other])
    return sorted(result)
