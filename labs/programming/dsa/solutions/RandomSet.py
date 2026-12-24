import random

class RandomSet:
    def __init__(self):
        self.items = []
        self.place = {}

    def add(self, x):
        if x in self.place:
            return False
        self.place[x] = len(self.items)
        self.items.append(x)
        return True

    def remove(self, x):
        if x not in self.place:
            return False
        i, last = self.place[x], self.items[-1]
        self.items[i] = last                 # the last one moves into the gap
        self.place[last] = i
        self.items.pop()
        del self.place[x]                    # at the very end: x may be the last one itself
        return True

    def pick(self):
        return random.choice(self.items)
