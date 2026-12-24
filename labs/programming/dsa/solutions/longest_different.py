def longest_different(text):
    inside = set()
    left = best = 0
    for right, letter in enumerate(text):
        while letter in inside:
            inside.remove(text[left])
            left += 1
        inside.add(letter)
        best = max(best, right - left + 1)
    return best
