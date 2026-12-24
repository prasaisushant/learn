def most_wanted(orders):
    candidate, strength = None, 0
    for drink in orders:
        if strength == 0:
            candidate = drink
        strength += 1 if drink == candidate else -1
    return candidate
