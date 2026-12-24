def largest_square(grid):
    side = 0
    above = [0] * (len(grid[0]) + 1)
    for row in grid:
        now = [0]
        for c, cell in enumerate(row, 1):
            now.append(min(above[c], now[c - 1], above[c - 1]) + 1 if cell else 0)
        side = max(side, max(now))
        above = now
    return side * side
