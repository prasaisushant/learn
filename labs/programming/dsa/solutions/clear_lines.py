def clear_lines(table):
    rows, cols = len(table), len(table[0])
    first_row = any(value == 0 for value in table[0])
    first_col = any(row[0] == 0 for row in table)

    for r in range(1, rows):
        for c in range(1, cols):
            if table[r][c] == 0:
                table[r][0] = table[0][c] = 0
    for r in range(1, rows):
        for c in range(1, cols):
            if table[r][0] == 0 or table[0][c] == 0:
                table[r][c] = 0

    if first_row:
        for c in range(cols):
            table[0][c] = 0
    if first_col:
        for r in range(rows):
            table[r][0] = 0
