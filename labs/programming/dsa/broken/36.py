def equal_halves(nums):
    total = sum(nums)
    if total % 2:
        return False
    half = total // 2
    possible = [True] + [False] * half
    for x in nums:
        for s in range(x, half + 1):
            possible[s] = possible[s] or possible[s - x]
    return possible[half]
