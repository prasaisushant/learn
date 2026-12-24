def two_teams(n, dislikes):
    near = [[] for _ in range(n)]
    for a, b in dislikes:
        near[a].append(b)
        near[b].append(a)

    team = [None] * n
    for start in range(n):
        if team[start] is not None:
            continue
        team[start] = 0
        stack = [start]
        while stack:
            node = stack.pop()
            for other in near[node]:
                if team[other] is None:
                    team[other] = 1 - team[node]
                    stack.append(other)
                elif team[other] == team[node]:
                    return False
    return True
