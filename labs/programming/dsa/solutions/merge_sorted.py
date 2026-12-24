import heapq

def merge_sorted(lists):
    heap = [(values[0], which, 0) for which, values in enumerate(lists) if values]
    heapq.heapify(heap)
    result = []
    while heap:
        value, which, i = heap[0]
        result.append(value)
        if i + 1 < len(lists[which]):
            heapq.heapreplace(heap, (lists[which][i + 1], which, i + 1))
        else:
            heapq.heappop(heap)
    return result
