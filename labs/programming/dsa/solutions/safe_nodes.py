from collections import deque

def safe_nodes(near):
    before = [[] for _ in near]
    open_ways = [len(ways) for ways in near]
    for a, ways in enumerate(near):
        for b in ways:
            before[b].append(a)
    line = deque(i for i, count in enumerate(open_ways) if count == 0)
    safe = []
    while line:
        node = line.popleft()
        safe.append(node)
        for other in before[node]:
            open_ways[other] -= 1
            if open_ways[other] == 0:
                line.append(other)
    return sorted(safe)
