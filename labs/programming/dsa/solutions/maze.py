from collections import deque

def maze(grid, breaks):
    rows, cols = len(grid), len(grid[0])
    start = (0, 0, breaks)
    seen = {start}
    line = deque([(start, 0)])
    while line:
        (r, c, left), steps = line.popleft()
        if (r, c) == (rows - 1, cols - 1):
            return steps
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols:
                state = (r2, c2, left - grid[r2][c2])
                if state[2] >= 0 and state not in seen:
                    seen.add(state)
                    line.append((state, steps + 1))
    return -1
