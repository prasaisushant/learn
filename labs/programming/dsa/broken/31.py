def two_teams(n, dislikes):
    near = [[] for _ in range(n)]
    for a, b in dislikes:
        near[a].append(b)
        near[b].append(a)
    team = [None] * n
    team[0] = 0
    stack = [0]
    while stack:
        node = stack.pop()
        for other in near[node]:
            if team[other] is None:
                team[other] = 1 - team[node]
                stack.append(other)
            elif team[other] == team[node]:
                return False
    return True
