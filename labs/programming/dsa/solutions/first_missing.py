def first_missing(numbers):
    n = len(numbers)
    for i in range(n):
        while 1 <= numbers[i] <= n and numbers[numbers[i] - 1] != numbers[i]:
            home = numbers[i] - 1
            numbers[i], numbers[home] = numbers[home], numbers[i]
    for i in range(n):
        if numbers[i] != i + 1:
            return i + 1
    return n + 1
