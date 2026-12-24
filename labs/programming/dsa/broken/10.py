def count_sums(numbers, goal):
    seen = set()
    now = total = 0
    for x in numbers:
        now += x
        seen.add(now)
        if now - goal in seen:
            total += 1
    return total
