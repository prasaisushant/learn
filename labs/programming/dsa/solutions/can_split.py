def can_split(text, words):
    possible = [True] + [False] * len(text)
    for i in range(1, len(text) + 1):
        for w in words:
            if len(w) <= i and possible[i - len(w)] and text.startswith(w, i - len(w)):
                possible[i] = True
                break
    return possible[-1]
