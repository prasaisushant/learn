def fewest_steps(n, links, start, goal):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    distance = {start: 0}
    line = [start]
    while line:
        node = line.pop()
        if node == goal:
            return distance[node]
        for other in near[node]:
            if other not in distance:
                distance[other] = distance[node] + 1
                line.append(other)
    return -1
