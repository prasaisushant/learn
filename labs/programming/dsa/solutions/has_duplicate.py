def has_duplicate(numbers):
    seen = set()
    for x in numbers:
        if x in seen:
            return True
        seen.add(x)
    return False
