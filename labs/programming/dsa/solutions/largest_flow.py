from collections import deque

def largest_flow(n, pipes, source, goal):
    room = [dict() for _ in range(n)]
    for a, b, litres in pipes:
        room[a][b] = room[a].get(b, 0) + litres
        room[b].setdefault(a, 0)

    total = 0
    while True:
        came_from = {source: None}
        line = deque([source])
        while line and goal not in came_from:
            node = line.popleft()
            for other, free in room[node].items():
                if free > 0 and other not in came_from:
                    came_from[other] = node
                    line.append(other)
        if goal not in came_from:
            return total

        way, node = [], goal
        while came_from[node] is not None:
            way.append((came_from[node], node))
            node = came_from[node]
        litres = min(room[a][b] for a, b in way)
        for a, b in way:
            room[a][b] -= litres
            room[b][a] += litres              # may be taken back later
        total += litres
