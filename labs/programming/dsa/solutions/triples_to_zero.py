def triples_to_zero(numbers):
    a = sorted(numbers)
    result = []
    for i in range(len(a) - 2):
        if a[i] > 0:
            break                              # three positive numbers never make 0
        if i > 0 and a[i] == a[i - 1]:
            continue                           # this first number was done already
        left, right = i + 1, len(a) - 1
        while left < right:
            total = a[i] + a[left] + a[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                result.append([a[i], a[left], a[right]])
                left += 1
                while left < right and a[left] == a[left - 1]:
                    left += 1                  # the same second number again
    return result
