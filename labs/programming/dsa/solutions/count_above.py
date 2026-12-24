def count_above(temperatures, limit):
    count = 0
    for value in temperatures:
        if value > limit:
            count += 1
    return count
