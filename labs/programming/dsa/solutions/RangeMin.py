class RangeMin:
    def __init__(self, nums):
        self.n = len(nums)
        self.tree = [0] * self.n + list(nums)              # the leaves are in the back half
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = min(self.tree[2 * i], self.tree[2 * i + 1])

    def change(self, i, value):
        i += self.n
        self.tree[i] = value
        while i > 1:
            i //= 2
            self.tree[i] = min(self.tree[2 * i], self.tree[2 * i + 1])

    def smallest(self, a, b):
        result = float("inf")
        left, right = a + self.n, b + self.n + 1           # right is not included any more
        while left < right:
            if left % 2:                                   # left is a right child
                result = min(result, self.tree[left])
                left += 1
            if right % 2:
                right -= 1
                result = min(result, self.tree[right])
            left //= 2
            right //= 2
        return result
