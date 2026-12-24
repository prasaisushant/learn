import random

def longest_twice(text):
    p = 2 ** 61 - 1
    base = random.randrange(256, p)
    letters = [ord(c) for c in text]

    def exists(length):
        first = pow(base, length - 1, p)          # what the first digit is worth
        number = 0
        for x in letters[:length]:
            number = (number * base + x) % p
        seen = {number}
        for i in range(length, len(letters)):
            number = ((number - letters[i - length] * first) * base + letters[i]) % p
            if number in seen:
                return True
            seen.add(number)
        return False

    low, high = 0, len(text)
    while high - low > 1:
        middle = (low + high) // 2
        if exists(middle):
            low = middle
        else:
            high = middle
    return low
