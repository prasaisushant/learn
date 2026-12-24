import heapq
from collections import Counter

def no_neighbours(text):
    count = Counter(text)
    if max(count.values()) > (len(text) + 1) // 2:
        return ""
    heap = [(-n, c) for c, n in count.items()]
    heapq.heapify(heap)
    result = []
    waiting = None
    while heap:
        n, c = heapq.heappop(heap)
        result.append(c)
        if waiting:
            heapq.heappush(heap, waiting)
        waiting = (n + 1, c) if n + 1 < 0 else None
    return "".join(result)
