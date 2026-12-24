from collections import deque

def fire_minutes(grid):
    rows, cols = len(grid), len(grid[0])
    best = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 2:
                line = deque([(r, c, 0)])
                while line:
                    y, x, minute = line.popleft()
                    best = max(best, minute)
                    for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= y2 < rows and 0 <= x2 < cols and grid[y2][x2] == 1:
                            grid[y2][x2] = 2
                            line.append((y2, x2, minute + 1))
    if any(1 in row for row in grid):
        return -1
    return best
