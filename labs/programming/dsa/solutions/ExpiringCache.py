import heapq
from collections import OrderedDict

class ExpiringCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()                     # key -> (value, end), oldest use first
        self.ends = []                                # heap of (end, key), may contain old ones

    def _clear(self, now):
        while self.ends and self.ends[0][0] <= now:
            end, key = heapq.heappop(self.ends)
            if key in self.data and self.data[key][1] == end:
                del self.data[key]

    def put(self, key, value, now, life):
        if key not in self.data and len(self.data) >= self.capacity:
            self._clear(now)
            if len(self.data) >= self.capacity:
                self.data.popitem(last=False)
        self.data[key] = (value, now + life)
        self.data.move_to_end(key)
        heapq.heappush(self.ends, (now + life, key))

    def get(self, key, now):
        if key not in self.data:
            return None
        value, end = self.data[key]
        if end <= now:
            del self.data[key]
            return None
        self.data.move_to_end(key)
        return value
