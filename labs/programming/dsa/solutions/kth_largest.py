from random import choice

def kth_largest(nums, k):
    while True:
        pivot = choice(nums)
        larger = [x for x in nums if x > pivot]
        equal = nums.count(pivot)
        if k <= len(larger):
            nums = larger
        elif k <= len(larger) + equal:
            return pivot
        else:
            k -= len(larger) + equal
            nums = [x for x in nums if x < pivot]
