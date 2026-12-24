def queens(n):
    columns, falling, rising = set(), set(), set()

    def go(r):
        if r == n:
            return 1
        count = 0
        for c in range(n):
            if c in columns or r - c in falling or r + c in rising:
                continue
            columns.add(c)
            falling.add(r - c)
            rising.add(r + c)
            count += go(r + 1)
            columns.remove(c)
            falling.remove(r - c)
            rising.remove(r + c)
        return count

    return go(0)
