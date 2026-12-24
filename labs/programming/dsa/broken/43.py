import hashlib
from bisect import bisect_right

def place(text):
    return int.from_bytes(hashlib.blake2b(text.encode(), digest_size=8).digest())

class HashRing:
    def __init__(self, servers):
        self.servers = list(servers)
        self._build()

    def _build(self):
        self.ring = sorted((place(f"{number}#{i}"), server)
                           for number, server in enumerate(self.servers) for i in range(150))

    def join(self, server):
        self.servers.append(server)
        self._build()

    def leave(self, server):
        self.servers.remove(server)
        self._build()

    def where(self, key):
        i = bisect_right(self.ring, (place(key), "\uffff"))
        return self.ring[i % len(self.ring)][1]
