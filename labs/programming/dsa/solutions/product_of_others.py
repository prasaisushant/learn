def product_of_others(numbers):
    n = len(numbers)
    result = [1] * n
    left = 1
    for i in range(n):
        result[i] = left           # product of everything before i
        left *= numbers[i]
    right = 1
    for i in range(n - 1, -1, -1):
        result[i] *= right         # times everything after i
        right *= numbers[i]
    return result
