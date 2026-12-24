from collections import deque

def window_max(nums, k):
    line = deque()                         # positions, their values go down
    result = []
    for i, x in enumerate(nums):
        while line and nums[line[-1]] <= x:
            line.pop()                     # smaller and older: useless
        line.append(i)
        if line[0] == i - k:
            line.popleft()                 # too old
        if i >= k - 1:
            result.append(nums[line[0]])
    return result
