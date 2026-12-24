import random

class Node:
    def __init__(self, x, height):
        self.x = x
        self.next = [None] * height

class SkipList:
    LEVELS = 18

    def __init__(self):
        self.head = Node(None, self.LEVELS)

    def _before(self, x):
        """The last node smaller than x, for each level."""
        way, node = [None] * self.LEVELS, self.head
        for level in range(self.LEVELS - 1, -1, -1):
            while node.next[level] and node.next[level].x < x:
                node = node.next[level]
            way[level] = node
        return way

    def contains(self, x):
        node = self._before(x)[0].next[0]
        return node is not None and node.x == x

    def add(self, x):
        way = self._before(x)
        node = way[0].next[0]
        if node and node.x == x:
            return False
        height = 1
        while height < self.LEVELS and random.random() < 0.5:       # the coin
            height += 1
        new = Node(x, height)
        for level in range(height):
            new.next[level] = way[level].next[level]
            way[level].next[level] = new
        return True

    def remove(self, x):
        way = self._before(x)
        node = way[0].next[0]
        if node is None or node.x != x:
            return False
        for level in range(len(node.next)):
            way[level].next[level] = node.next[level]
        return True
