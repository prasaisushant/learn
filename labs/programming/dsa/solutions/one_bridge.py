def one_bridge(grid):
    n = len(grid)
    island = [[0] * n for _ in range(n)]
    size = {0: 0}

    def around(r, c):
        for y, x in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= y < n and 0 <= x < n:
                yield y, x

    for r in range(n):
        for c in range(n):
            if grid[r][c] and not island[r][c]:
                number = len(size)
                island[r][c] = number
                stack, count = [(r, c)], 0
                while stack:
                    cell = stack.pop()
                    count += 1
                    for y, x in around(*cell):
                        if grid[y][x] and not island[y][x]:
                            island[y][x] = number
                            stack.append((y, x))
                size[number] = count

    best = max(size.values())
    for r in range(n):
        for c in range(n):
            if not grid[r][c]:
                near = {island[y][x] for y, x in around(r, c)}      # a set: each only once
                best = max(best, 1 + sum(size[i] for i in near))
    return best
