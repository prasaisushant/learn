import hashlib
from bisect import bisect_right, insort

def place(text):
    return int.from_bytes(hashlib.blake2b(text.encode(), digest_size=8).digest())

class HashRing:
    def __init__(self, servers, copies=150):
        self.copies = copies
        self.ring = []                                   # (place, server), sorted
        for server in servers:
            self.join(server)

    def join(self, server):
        for i in range(self.copies):
            insort(self.ring, (place(f"{server}#{i}"), server))

    def leave(self, server):
        self.ring = [(p, s) for p, s in self.ring if s != server]

    def where(self, key):
        i = bisect_right(self.ring, (place(key), "\uffff"))
        return self.ring[i % len(self.ring)][1]          # after the last one comes the first
