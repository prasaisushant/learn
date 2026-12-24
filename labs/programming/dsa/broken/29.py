import heapq

def times_from(n, roads, start):
    near = [[] for _ in range(n)]
    for a, b, minutes in roads:
        near[a].append((b, minutes))
    best = [-1] * n
    best[start] = 0
    heap = [(0, start)]
    while heap:
        time, node = heapq.heappop(heap)
        for other, minutes in near[node]:
            if best[other] == -1:
                best[other] = time + minutes
                heapq.heappush(heap, (best[other], other))
    return best
