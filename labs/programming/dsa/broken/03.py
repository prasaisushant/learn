def longest_run(numbers):
    numbers = sorted(numbers)
    best = current = 1
    for i in range(1, len(numbers)):
        if numbers[i] == numbers[i - 1] + 1:
            current += 1
        else:
            best = max(best, current)
            current = 1
    return best
