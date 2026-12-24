def shared_beginning(words):
    first = words[0]
    for i, letter in enumerate(first):
        for word in words:
            if i == len(word) or word[i] != letter:
                return first[:i]
    return first
