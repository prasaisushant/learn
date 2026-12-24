import heapq

def times_from(n, roads, start):
    near = [[] for _ in range(n)]
    for a, b, minutes in roads:
        near[a].append((b, minutes))

    best = [-1] * n
    heap = [(0, start)]
    while heap:
        time, node = heapq.heappop(heap)
        if best[node] != -1:
            continue                            # an old entry: already final
        best[node] = time
        for other, minutes in near[node]:
            if best[other] == -1:
                heapq.heappush(heap, (time + minutes, other))
    return best
