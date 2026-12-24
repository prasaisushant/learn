def first_day(blooms, bunches, size):
    if bunches * size > len(blooms):
        return -1

    def works(day):
        made = row = 0
        for b in blooms:
            row = row + 1 if b <= day else 0
            if row == size:
                made, row = made + 1, 0
        return made >= bunches

    low, high = min(blooms), max(blooms)
    while low < high:
        middle = (low + high) // 2
        if works(middle):
            high = middle
        else:
            low = middle + 1
    return low
