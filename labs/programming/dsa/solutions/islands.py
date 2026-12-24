def islands(grid):
    rows, cols = len(grid), len(grid[0])
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != 1:
                continue
            count += 1
            grid[r][c] = 0                      # the tick: land becomes water
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= y2 < rows and 0 <= x2 < cols and grid[y2][x2] == 1:
                        grid[y2][x2] = 0
                        stack.append((y2, x2))
    return count
