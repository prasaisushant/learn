def two_lonely(nums):
    both = 0
    for x in nums:
        both ^= x
    a = 0
    for x in nums:
        if x & both == both:
            a ^= x
    return [a, a ^ both]
