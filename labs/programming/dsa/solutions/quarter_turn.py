def quarter_turn(table):
    n = len(table)
    for r in range(n):
        for c in range(r + 1, n):
            table[r][c], table[c][r] = table[c][r], table[r][c]
    for row in table:
        row.reverse()
