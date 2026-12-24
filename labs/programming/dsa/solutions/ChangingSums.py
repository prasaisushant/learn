class ChangingSums:
    def __init__(self, nums):
        self.nums = [0] * len(nums)
        self.tree = [0] * (len(nums) + 1)              # place 0 stays empty
        for i, value in enumerate(nums):
            self.change(i, value)

    def change(self, i, value):
        more = value - self.nums[i]
        self.nums[i] = value
        i += 1
        while i < len(self.tree):
            self.tree[i] += more
            i += i & -i

    def first(self, count):
        """Sum of the first `count` numbers."""
        total = 0
        while count:
            total += self.tree[count]
            count -= count & -count
        return total

    def between(self, a, b):
        return self.first(b + 1) - self.first(a)
