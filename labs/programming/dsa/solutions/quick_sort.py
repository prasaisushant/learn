from random import randint

def quick_sort(nums):
    def sort(lo, hi):
        while lo < hi:
            pivot = nums[randint(lo, hi)]
            low, i, high = lo, lo, hi
            while i <= high:
                if nums[i] < pivot:
                    nums[low], nums[i] = nums[i], nums[low]
                    low += 1
                    i += 1
                elif nums[i] > pivot:
                    nums[high], nums[i] = nums[i], nums[high]
                    high -= 1
                else:
                    i += 1
            if low - lo < hi - high:          # the smaller part by recursion
                sort(lo, low - 1)
                lo = high + 1
            else:
                sort(high + 1, hi)
                hi = low - 1

    sort(0, len(nums) - 1)
