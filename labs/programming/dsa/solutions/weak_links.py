def weak_links(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)

    number = [None] * n
    low = [0] * n
    count = 0
    result = []
    for root in range(n):
        if number[root] is not None:
            continue
        number[root] = low[root] = count
        count += 1
        stack = [(root, -1, iter(near[root]))]
        while stack:
            node, parent, ways = stack[-1]
            other = next(ways, None)
            if other is None:                             # finished: report to the parent
                stack.pop()
                if parent != -1:
                    low[parent] = min(low[parent], low[node])
                    if low[node] > number[parent]:
                        result.append(sorted([parent, node]))
            elif number[other] is None:                   # go down
                number[other] = low[other] = count
                count += 1
                stack.append((other, node, iter(near[other])))
            elif other != parent:                         # a way back up
                low[node] = min(low[node], number[other])
    return sorted(result)
