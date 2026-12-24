def lonely_number(nums):
    x = 0
    for number in nums:
        x ^= number
    return x
