def smaller_behind(nums):
    rank = {v: i for i, v in enumerate(sorted(set(nums)), 1)}
    tree = [0] * (len(rank) + 1)
    result = []
    for x in reversed(nums):
        i = rank[x] - 1                 # everything smaller than x
        count = 0
        while i:
            count += tree[i]
            i -= i & -i
        result.append(count)
        i = rank[x]                     # now I have seen x as well
        while i < len(tree):
            tree[i] += 1
            i += i & -i
    return result[::-1]
