class UnionFind:
    def __init__(self, n):
        self.boss = list(range(n))
        self.size = [1] * n
        self.count = n

    def find(self, a):
        while self.boss[a] != a:
            self.boss[a] = self.boss[self.boss[a]]      # shorten the way
            a = self.boss[a]
        return a

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.boss[b] = a                                # the smaller one goes below the larger one
        self.size[a] += self.size[b]
        self.count -= 1
        return True

    def same(self, a, b):
        return self.find(a) == self.find(b)

    def groups(self):
        return self.count
