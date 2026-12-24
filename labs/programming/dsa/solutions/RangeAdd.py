class RangeAdd:
    def __init__(self, nums):
        self.n = len(nums)
        self.top = [0] * (4 * self.n)           # the maximum, notes of this node included
        self.note = [0] * (4 * self.n)          # everything below me gets this as well
        self._build(1, 0, self.n - 1, nums)

    def _build(self, node, low, high, nums):
        if low == high:
            self.top[node] = nums[low]
            return
        mid = (low + high) // 2
        self._build(2 * node, low, mid, nums)
        self._build(2 * node + 1, mid + 1, high, nums)
        self.top[node] = max(self.top[2 * node], self.top[2 * node + 1])

    def add(self, a, b, value):
        self._add(1, 0, self.n - 1, a, b, value)

    def _add(self, node, low, high, a, b, value):
        if b < low or high < a:                 # completely outside
            return
        if a <= low and high <= b:              # completely inside
            self.top[node] += value
            self.note[node] += value
            return
        mid = (low + high) // 2
        self._add(2 * node, low, mid, a, b, value)
        self._add(2 * node + 1, mid + 1, high, a, b, value)
        self.top[node] = max(self.top[2 * node], self.top[2 * node + 1]) + self.note[node]

    def highest(self, a, b):
        return self._highest(1, 0, self.n - 1, a, b)

    def _highest(self, node, low, high, a, b):
        if b < low or high < a:
            return float("-inf")
        if a <= low and high <= b:
            return self.top[node]
        mid = (low + high) // 2
        return self.note[node] + max(self._highest(2 * node, low, mid, a, b),
                                     self._highest(2 * node + 1, mid + 1, high, a, b))
