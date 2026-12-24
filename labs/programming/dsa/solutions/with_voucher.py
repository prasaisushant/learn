import heapq

def with_voucher(n, roads, start, goal):
    near = [[] for _ in range(n)]
    for a, b, price in roads:
        near[a].append((b, price))
        near[b].append((a, price))
    best = [[float("inf")] * 2 for _ in range(n)]     # best[place][used]
    best[start][0] = 0
    heap = [(0, start, 0)]
    while heap:
        cost, place, used = heapq.heappop(heap)
        if place == goal:
            return cost
        if cost > best[place][used]:
            continue
        for there, price in near[place]:
            options = [(cost + price, used)]
            if not used:
                options.append((cost + price // 2, 1))
            for new, u in options:
                if new < best[there][u]:
                    best[there][u] = new
                    heapq.heappush(heap, (new, there, u))
    return -1
