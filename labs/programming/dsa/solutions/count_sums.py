def count_sums(numbers, goal):
    seen = {0: 1}
    now = total = 0
    for x in numbers:
        now += x
        total += seen.get(now - goal, 0)
        seen[now] = seen.get(now, 0) + 1
    return total
