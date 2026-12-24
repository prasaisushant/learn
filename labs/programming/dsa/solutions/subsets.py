def subsets(nums):
    nums = sorted(nums)
    result, way = [], []

    def go(start):
        result.append(way[:])                      # every state is a result
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue                           # the same choice on the same level
            way.append(nums[i])
            go(i + 1)
            way.pop()

    go(0)
    return result
