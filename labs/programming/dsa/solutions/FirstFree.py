class FirstFree:
    def __init__(self, nums):
        self.n = 1
        while self.n < len(nums):
            self.n *= 2
        self.top = [0] * self.n + list(nums) + [float("-inf")] * (self.n - len(nums))
        for i in range(self.n - 1, 0, -1):
            self.top[i] = max(self.top[2 * i], self.top[2 * i + 1])

    def change(self, i, value):
        i += self.n
        self.top[i] = value
        while i > 1:
            i //= 2
            self.top[i] = max(self.top[2 * i], self.top[2 * i + 1])

    def first(self, x):
        """The first place with a number of at least x, or -1."""
        if self.top[1] < x:
            return -1
        i = 1
        while i < self.n:
            i *= 2                                 # the left child
            if self.top[i] < x:
                i += 1                             # nobody there: the right one
        return i - self.n
