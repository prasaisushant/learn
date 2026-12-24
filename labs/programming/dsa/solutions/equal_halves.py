def equal_halves(nums):
    total = sum(nums)
    if total % 2:
        return False                         # an odd sum cannot be halved
    half = total // 2
    possible = [True] + [False] * half
    for x in nums:
        for s in range(half, x - 1, -1):
            possible[s] = possible[s] or possible[s - x]
    return possible[half]
