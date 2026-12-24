import heapq

def closest_points(points, k):
    heap = []                                  # (-distance, x, y): the farthest on top
    for x, y in points:
        item = (-(x * x + y * y), x, y)
        if len(heap) < k:
            heapq.heappush(heap, item)
        elif item > heap[0]:
            heapq.heapreplace(heap, item)
    return [[x, y] for _, x, y in heap]
