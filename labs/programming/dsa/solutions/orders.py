def orders(nums):
    result, way = [], []
    used = [False] * len(nums)

    def go():
        if len(way) == len(nums):
            result.append(way[:])          # a copy!
            return
        for i, x in enumerate(nums):
            if not used[i]:
                used[i] = True             # choose
                way.append(x)
                go()                       # go deeper
                way.pop()                  # take it back
                used[i] = False

    go()
    return result
