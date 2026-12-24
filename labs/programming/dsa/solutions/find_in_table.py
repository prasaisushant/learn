def find_in_table(table, wanted):
    r, c = 0, len(table[0]) - 1
    while r < len(table) and c >= 0:
        if table[r][c] == wanted:
            return True
        if table[r][c] < wanted:
            r += 1
        else:
            c -= 1
    return False
