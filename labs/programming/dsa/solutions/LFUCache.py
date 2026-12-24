from collections import OrderedDict, defaultdict

class LFUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.value, self.uses = {}, {}
        self.groups = defaultdict(OrderedDict)       # number of uses -> keys, oldest first
        self.least = 0

    def _use(self, key):
        n = self.uses[key]
        del self.groups[n][key]
        if not self.groups[n]:
            del self.groups[n]                       # otherwise empty groups pile up
            if self.least == n:
                self.least = n + 1
        self.uses[key] = n + 1
        self.groups[n + 1][key] = None

    def get(self, key):
        if key not in self.value:
            return -1
        self._use(key)
        return self.value[key]

    def put(self, key, value):
        if key in self.value:
            self._use(key)
        else:
            if len(self.value) == self.capacity:
                old, _ = self.groups[self.least].popitem(last=False)
                if not self.groups[self.least]:
                    del self.groups[self.least]
                del self.value[old], self.uses[old]
            self.uses[key] = self.least = 1
            self.groups[1][key] = None
        self.value[key] = value
