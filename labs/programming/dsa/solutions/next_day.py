def next_day(field):
    rows, cols = len(field), len(field[0])
    for r in range(rows):
        for c in range(cols):
            alive = 0
            for nr in range(max(0, r - 1), min(rows, r + 2)):
                for nc in range(max(0, c - 1), min(cols, c + 2)):
                    if (nr, nc) != (r, c):
                        alive += field[nr][nc] % 2          # the old state
            if alive == 3 or (alive == 2 and field[r][c] % 2):
                field[r][c] += 2                            # note the new state
    for row in field:
        for c in range(cols):
            row[c] //= 2                                    # keep only the new one
