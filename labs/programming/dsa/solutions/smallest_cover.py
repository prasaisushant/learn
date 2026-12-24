from collections import Counter

def smallest_cover(text, wanted):
    need = Counter(wanted)          # how many of each are still needed
    missing = len(wanted)           # how many characters are missing in all
    best = (0, len(text) + 1)
    left = 0
    for right, c in enumerate(text):
        if need[c] > 0:
            missing -= 1
        need[c] -= 1                # can become negative: more than enough
        while missing == 0:
            if right - left < best[1] - best[0]:
                best = (left, right)
            out = text[left]
            need[out] += 1
            if need[out] > 0:
                missing += 1
            left += 1
    if best[1] > len(text):
        return ""
    return text[best[0]:best[1] + 1]
