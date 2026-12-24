def longest_mirror(text):
    def grow(left, right):
        while left >= 0 and right < len(text) and text[left] == text[right]:
            left -= 1
            right += 1
        return left + 1, right      # the last good borders, right is not included

    best = (0, 0)
    for middle in range(len(text)):
        for start, end in (grow(middle, middle), grow(middle, middle + 1)):
            if end - start > best[1] - best[0]:
                best = (start, end)
    return text[best[0]:best[1]]
