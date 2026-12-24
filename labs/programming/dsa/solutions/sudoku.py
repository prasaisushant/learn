def sudoku(board):
    rows = [set() for _ in range(9)]
    cols = [set() for _ in range(9)]
    boxes = [set() for _ in range(9)]
    empty = []
    for r in range(9):
        for c in range(9):
            x = board[r][c]
            if x:
                rows[r].add(x)
                cols[c].add(x)
                boxes[r // 3 * 3 + c // 3].add(x)
            else:
                empty.append((r, c))

    def possible(cell):
        r, c = cell
        return set(range(1, 10)) - rows[r] - cols[c] - boxes[r // 3 * 3 + c // 3]

    def go():
        if not empty:
            return True
        cell = min(empty, key=lambda x: len(possible(x)))
        r, c = cell
        b = r // 3 * 3 + c // 3
        empty.remove(cell)
        for x in possible(cell):
            board[r][c] = x
            for group in (rows[r], cols[c], boxes[b]):
                group.add(x)
            if go():
                return True
            for group in (rows[r], cols[c], boxes[b]):
                group.remove(x)
        board[r][c] = 0
        empty.append(cell)
        return False

    go()
    return board
