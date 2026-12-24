from collections import deque

def shortest_with_sum(nums, target):
    best = len(nums) + 1
    total = 0
    line = deque([(0, 0)])                 # (total, how many numbers are in it)
    for j, x in enumerate(nums, start=1):
        total += x
        while line and total - line[0][0] >= target:
            best = min(best, j - line.popleft()[1])
        while line and line[-1][0] >= total:
            line.pop()
        line.append((total, j))
    return best if best <= len(nums) else 0
