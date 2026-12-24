from bisect import bisect_left

def longest_growing(nums):
    ends = []                          # ends[k]: smallest end of a sequence of length k + 1
    for x in nums:
        i = bisect_left(ends, x)
        if i == len(ends):
            ends.append(x)
        else:
            ends[i] = x
    return len(ends)
