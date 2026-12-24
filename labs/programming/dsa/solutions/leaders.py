def leaders(numbers):
    result = []
    largest = None
    for value in reversed(numbers):
        if largest is None or value > largest:
            result.append(value)
            largest = value
    result.reverse()
    return result
