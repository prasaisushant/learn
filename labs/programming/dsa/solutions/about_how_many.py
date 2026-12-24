import hashlib
import math

def about_how_many(items, bits=12):
    groups = 1 << bits
    longest = [0] * groups
    for item in items:
        h = int.from_bytes(hashlib.blake2b(item.encode(), digest_size=8).digest())
        group, rest = h & (groups - 1), h >> bits      # the last 12 bits, and the others
        run = (rest & -rest).bit_length() if rest else 64 - bits + 1    # place of the lowest 1
        longest[group] = max(longest[group], run)

    guess = 0.7213 / (1 + 1.079 / groups) * groups ** 2 / sum(2.0 ** -r for r in longest)
    empty = longest.count(0)
    if guess <= 2.5 * groups and empty:                # few elements: count the empty groups
        guess = groups * math.log(groups / empty)
    return round(guess)
