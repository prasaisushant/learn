def counting_sort(nums, top):
    count = [0] * (top + 1)
    for x in nums:
        count[x] += 1
    result = []
    for value, times in enumerate(count):
        result += [value] * times
    return result
