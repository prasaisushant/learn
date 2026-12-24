from functools import cache

def fewest_deletions(text):
    partner = {"(": ")", "[": "]"}

    @cache
    def f(i, j):                                        # the piece from i to j, both included
        if i > j:
            return 0
        best = 1 + f(i + 1, j)                          # delete the first one
        for k in range(i + 1, j + 1):
            if partner.get(text[i]) == text[k]:
                best = min(best, f(i + 1, k - 1) + f(k + 1, j))
        return best

    return f(0, len(text) - 1)
