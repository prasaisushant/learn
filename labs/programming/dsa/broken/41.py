class ChangingSums:
    def __init__(self, nums):
        self.nums = list(nums)
        self.tree = [0] * (len(nums) + 1)
        for i, value in enumerate(nums):
            self.add(i, value)

    def add(self, i, more):
        i += 1
        while i < len(self.tree):
            self.tree[i] += more
            i += i & -i

    def change(self, i, value):
        self.add(i, value - self.nums[i])

    def between(self, a, b):
        return self.first(b + 1) - self.first(a)

    def first(self, count):
        total = 0
        while count:
            total += self.tree[count]
            count -= count & -count
        return total
