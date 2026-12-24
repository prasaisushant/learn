from bisect import bisect_right

class TimeStore:
    def __init__(self):
        self.times, self.values = {}, {}

    def put(self, key, value, time):
        self.times.setdefault(key, []).append(time)
        self.values.setdefault(key, []).append(value)

    def get(self, key, time):
        i = bisect_right(self.times.get(key, []), time)
        return self.values[key][i - 1] if i else ""
