from collections import Counter

def hidden_mix(word, text):
    missing = Counter(word)                  # how many of each letter are still missing
    wrong = len(missing)                     # for how many letters the number is not right
    for i, c in enumerate(text):
        missing[c] -= 1
        if missing[c] == 0:
            wrong -= 1
        elif missing[c] == -1:
            wrong += 1
        if i >= len(word):
            old = text[i - len(word)]        # leaves the window
            missing[old] += 1
            if missing[old] == 0:
                wrong -= 1
            elif missing[old] == 1:
                wrong += 1
        if wrong == 0:
            return True
    return False
