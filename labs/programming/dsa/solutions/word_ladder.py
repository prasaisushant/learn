from collections import deque
from string import ascii_lowercase

def word_ladder(start, goal, words):
    left = set(words)
    left.discard(start)
    line = deque([(start, 1)])
    while line:
        word, count = line.popleft()
        if word == goal:
            return count
        for i in range(len(word)):
            for c in ascii_lowercase:
                other = word[:i] + c + word[i + 1:]
                if other in left:
                    left.remove(other)
                    line.append((other, count + 1))
    return 0
