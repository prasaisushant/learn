def best_piece(nums):
    ends_here = best = nums[0]
    for x in nums[1:]:
        ends_here = max(ends_here + x, x)
        best = max(best, ends_here)
    return best
