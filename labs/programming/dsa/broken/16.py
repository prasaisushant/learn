def first_and_last(nums, target):
    def first(ok):
        lo, hi = 0, len(nums) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if ok(nums[mid]):
                hi = mid
            else:
                lo = mid + 1
        return lo

    begin = first(lambda x: x >= target)
    end = first(lambda x: x > target)
    return [begin, end - 1] if begin < end else [-1, -1]
