def quarter_turn(table):
    n = len(table)
    for r in range(n):
        for c in range(n):
            table[r][c], table[c][r] = table[c][r], table[r][c]
    table = [row[::-1] for row in table]
