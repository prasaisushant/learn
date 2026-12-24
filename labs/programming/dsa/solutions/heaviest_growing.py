def heaviest_growing(nums, weights, limit):
    """Strictly growing, each step at most `limit`. Values from 0 on."""
    n = max(nums) + 1
    best = [0] * (2 * n)                                 # a tree of maxima over the VALUES

    def largest(a, b):                                   # as in RangeMin
        result, l, r = 0, a + n, b + n + 1
        while l < r:
            if l % 2:
                result = max(result, best[l])
                l += 1
            if r % 2:
                r -= 1
                result = max(result, best[r])
            l //= 2
            r //= 2
        return result

    for x, weight in zip(nums, weights):
        total = weight + largest(max(0, x - limit), x - 1)
        i = x + n
        while i and best[i] < total:                     # further up, too, as long as it is larger
            best[i] = total
            i //= 2
    return max(best)
