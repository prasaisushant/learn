class FirstFree:
    def __init__(self, nums):
        self.n = 1
        while self.n < len(nums):
            self.n *= 2
        self.tree = [0] * self.n + list(nums) + [0] * (self.n - len(nums))
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = max(self.tree[2 * i], self.tree[2 * i + 1])

    def change(self, i, value):
        i += self.n
        self.tree[i] = value
        while i > 1:
            i //= 2
            self.tree[i] = max(self.tree[2 * i], self.tree[2 * i + 1])

    def first(self, x):
        if self.tree[1] < x:
            return -1
        i = 1
        while i < self.n:
            i = 2 * i + 1 if self.tree[2 * i + 1] >= x else 2 * i
        return i - self.n
