def count_paths(grid):
    rows, cols = len(grid), len(grid[0])
    ways = [[0] * (cols + 1) for _ in range(rows + 1)]
    ways[0][1] = 1                                  # so that the first cell becomes 1
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            if grid[r - 1][c - 1] == 0:
                ways[r][c] = ways[r - 1][c] + ways[r][c - 1]
    return ways[rows][cols]
