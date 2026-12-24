def fits_pattern(name, pattern):
    fits = [True] + [False] * len(name)              # the empty pattern fits only the empty name
    for p in pattern:
        if p == "*":
            for i in range(1, len(name) + 1):
                fits[i] = fits[i] or fits[i - 1]     # once possible, always possible
        else:
            for i in range(len(name), 0, -1):        # from the right: the value of the row before
                fits[i] = fits[i - 1] and p in ("?", name[i - 1])
            fits[0] = False
    return fits[-1]
