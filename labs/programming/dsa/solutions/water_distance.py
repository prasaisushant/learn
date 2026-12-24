from collections import deque

def water_distance(grid):
    rows, cols = len(grid), len(grid[0])
    far = [[None] * cols for _ in range(rows)]
    line = deque()
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 0:
                far[r][c] = 0
                line.append((r, c))
    while line:
        r, c = line.popleft()
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols and far[r2][c2] is None:
                far[r2][c2] = far[r][c] + 1
                line.append((r2, c2))
    return far
