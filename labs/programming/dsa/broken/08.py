def triples_to_zero(numbers):
    a = sorted(numbers)
    result = []
    for i in range(len(a) - 2):
        left, right = i, len(a) - 1
        while left < right:
            total = a[i] + a[left] + a[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                result.append([a[i], a[left], a[right]])
                left += 1
                right -= 1
    return result
