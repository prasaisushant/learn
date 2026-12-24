from collections import deque

def letter_order(words):
    after = {c: set() for word in words for c in word}
    waits_for = dict.fromkeys(after, 0)
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a != b:
                if b not in after[a]:
                    after[a].add(b)
                    waits_for[b] += 1
                break
        else:
            if len(first) > len(second):
                return ""

    free = deque(c for c in after if waits_for[c] == 0)
    order = []
    while free:
        c = free.popleft()
        order.append(c)
        for other in after[c]:
            waits_for[other] -= 1
            if waits_for[other] == 0:
                free.append(other)
    return "".join(order) if len(order) == len(after) else ""
