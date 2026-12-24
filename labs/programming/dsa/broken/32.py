def subsets(nums):
    result, way = [], []

    def go(start):
        result.append(way[:])
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue
            way.append(nums[i])
            go(i + 1)
            way.pop()

    go(0)
    return result
