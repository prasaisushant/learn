class RangeSum:
    def __init__(self, numbers):
        self.before = [0]
        for x in numbers:
            self.before.append(self.before[-1] + x)

    def between(self, i, j):
        return self.before[j + 1] - self.before[i]
