import heapq

def skyline(houses):
    houses = sorted(houses)
    places = sorted({x for left, right, _ in houses for x in (left, right)})
    heap = []                                       # (-height, right)
    result = []
    i = 0
    for x in places:
        while i < len(houses) and houses[i][0] == x:
            heapq.heappush(heap, (-houses[i][2], houses[i][1]))
            i += 1
        while heap and heap[0][1] <= x:             # it has ended already
            heapq.heappop(heap)
        height = -heap[0][0] if heap else 0
        if not result or result[-1][1] != height:
            result.append([x, height])
    return result
