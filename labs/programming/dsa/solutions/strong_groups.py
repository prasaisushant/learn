def strong_groups(n, links):
    after = [[] for _ in range(n)]
    before = [[] for _ in range(n)]
    for a, b in links:
        after[a].append(b)
        before[b].append(a)

    finished, seen = [], [False] * n
    for root in range(n):
        if seen[root]:
            continue
        seen[root] = True
        stack = [(root, iter(after[root]))]
        while stack:
            node, ways = stack[-1]
            other = next(ways, None)
            if other is None:
                stack.pop()
                finished.append(node)
            elif not seen[other]:
                seen[other] = True
                stack.append((other, iter(after[other])))

    groups, taken = [], [False] * n
    for root in reversed(finished):
        if taken[root]:
            continue
        taken[root] = True
        group, stack = [], [root]
        while stack:
            node = stack.pop()
            group.append(node)
            for other in before[node]:
                if not taken[other]:
                    taken[other] = True
                    stack.append(other)
        groups.append(sorted(group))
    return sorted(groups)
