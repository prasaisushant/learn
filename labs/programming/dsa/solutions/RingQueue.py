class RingQueue:
    def __init__(self, size):
        self.places = [None] * size
        self.front = 0
        self.count = 0

    def add(self, x):
        if self.count == len(self.places):
            return False
        end = (self.front + self.count) % len(self.places)
        self.places[end] = x
        self.count += 1
        return True

    def take(self):
        if self.count == 0:
            return None
        x = self.places[self.front]
        self.places[self.front] = None
        self.front = (self.front + 1) % len(self.places)
        self.count -= 1
        return x
