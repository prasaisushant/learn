from functools import cache

def fewest_deletions(text):
    partner = {"(": ")", "[": "]"}

    @cache
    def f(i, j):
        if i > j:
            return 0
        best = 1 + f(i + 1, j)
        if text[i] in partner and text[j] == partner[text[i]]:
            best = min(best, f(i + 1, j - 1))
        return best

    return f(0, len(text) - 1)
