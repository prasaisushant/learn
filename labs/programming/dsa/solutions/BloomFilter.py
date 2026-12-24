import hashlib
import math

class BloomFilter:
    def __init__(self, count, error):
        self.size = math.ceil(-count * math.log(error) / math.log(2) ** 2)      # how many bits
        self.hashes = max(1, round(self.size / count * math.log(2)))            # how many places
        self.bits = bytearray(self.size // 8 + 1)

    def _places(self, text):
        digest = hashlib.blake2b(text.encode(), digest_size=16).digest()
        a, b = int.from_bytes(digest[:8]), int.from_bytes(digest[8:])
        return [(a + i * b) % self.size for i in range(self.hashes)]

    def add(self, text):
        for p in self._places(text):
            self.bits[p // 8] |= 1 << (p % 8)

    def maybe(self, text):
        return all((self.bits[p // 8] >> (p % 8)) & 1 for p in self._places(text))
