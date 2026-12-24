class Node:
    def __init__(self, key=None, value=None):
        self.key, self.value = key, value
        self.before = self.after = None

class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.nodes = {}
        self.first, self.last = Node(), Node()           # two dummies
        self.first.after, self.last.before = self.last, self.first

    def _take_out(self, node):
        node.before.after = node.after
        node.after.before = node.before

    def _put_in_front(self, node):
        node.before, node.after = self.first, self.first.after
        node.after.before = node
        self.first.after = node

    def get(self, key):
        if key not in self.nodes:
            return -1
        node = self.nodes[key]
        self._take_out(node)
        self._put_in_front(node)
        return node.value

    def put(self, key, value):
        if key in self.nodes:
            self._take_out(self.nodes[key])
        elif len(self.nodes) == self.capacity:
            oldest = self.last.before
            self._take_out(oldest)
            del self.nodes[oldest.key]                   # this is why the node knows its key
        self.nodes[key] = Node(key, value)
        self._put_in_front(self.nodes[key])
