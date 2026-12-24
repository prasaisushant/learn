def cheapest_path(grid):
    best = [float("inf")] * len(grid[0])
    best[0] = 0
    for row in grid:
        for c, cost in enumerate(row):
            left = best[c - 1] if c > 0 else float("inf")
            best[c] = min(best[c], left) + cost      # best[c] is still the value from above
    return best[-1]
