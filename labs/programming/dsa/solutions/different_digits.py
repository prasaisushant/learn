from functools import cache

def up_to(limit):
    """How many numbers from 1 to limit have only different digits, and what is their sum?"""
    digits = str(limit)

    @cache
    def fill(i, used, at_limit, begun):
        if i == len(digits):
            return (1, 0) if begun else (0, 0)
        count = total = 0
        worth = 10 ** (len(digits) - 1 - i)                   # what a digit at this place is worth
        top = int(digits[i]) if at_limit else 9
        for d in range(top + 1):
            now_begun = begun or d > 0
            if now_begun and used >> d & 1:                   # is bit d on?
                continue                                      # already used
            now_used = used | 1 << d if now_begun else 0      # switch bit d on
            c, t = fill(i + 1, now_used, at_limit and d == top, now_begun)
            count += c
            total += t + d * worth * c                        # this digit stands in c numbers
        return count, total

    return fill(0, 0, True, False)

def different_digits(low, high):
    return up_to(high)[0] - up_to(low - 1)[0]
