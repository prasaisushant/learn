from bisect import bisect_left

def find_rotated(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] <= nums[-1]:
            hi = mid
        else:
            lo = mid + 1
    cut = lo
    if target <= nums[-1]:
        i = bisect_left(nums, target, cut, len(nums))
    else:
        i = bisect_left(nums, target, 0, cut)
    return i if i < len(nums) and nums[i] == target else -1
