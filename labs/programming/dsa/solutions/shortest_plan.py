import heapq
from collections import Counter, deque

def shortest_plan(tasks, pause):
    ready = [-count for count in Counter(tasks).values()]
    heapq.heapify(ready)
    pausing = deque()                      # (free again at, how many are left)
    time = 0
    while ready or pausing:
        if pausing and pausing[0][0] <= time:
            heapq.heappush(ready, pausing.popleft()[1])
        if ready:
            left = heapq.heappop(ready) + 1    # negative: one less to do
            if left:
                pausing.append((time + pause + 1, left))
        time += 1
    return time
