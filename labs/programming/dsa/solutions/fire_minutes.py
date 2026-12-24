from collections import deque

def fire_minutes(grid):
    rows, cols = len(grid), len(grid[0])
    line = deque()
    trees = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 2:
                line.append((r, c))
            elif grid[r][c] == 1:
                trees += 1

    minutes = 0
    while line and trees:
        minutes += 1
        for _ in range(len(line)):               # exactly one minute
            r, c = line.popleft()
            for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= r2 < rows and 0 <= c2 < cols and grid[r2][c2] == 1:
                    grid[r2][c2] = 2
                    trees -= 1
                    line.append((r2, c2))
    return minutes if trees == 0 else -1
