def number_ranges(nums):
    result = []
    begin = 0
    for i, x in enumerate(nums):
        if i + 1 == len(nums) or nums[i + 1] != x + 1:
            result.append(str(x) if i == begin else f"{nums[begin]}-{x}")
            begin = i + 1
    return result
