def two_lonely(nums):
    both = 0
    for x in nums:
        both ^= x
    bit = both & -both              # one place at which the two differ
    a = 0
    for x in nums:
        if x & bit:
            a ^= x
    return [a, a ^ both]
