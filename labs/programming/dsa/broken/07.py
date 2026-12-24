def longest_mirror(text):
    best = ""
    for middle in range(1, len(text)):
        left = right = middle
        while left > 0 and right < len(text) and text[left] == text[right]:
            left -= 1
            right += 1
        if right - left - 1 > len(best):
            best = text[left + 1:right]
    return best
