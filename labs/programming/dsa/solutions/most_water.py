def most_water(walls):
    left, right = 0, len(walls) - 1
    best = 0
    while left < right:
        height = min(walls[left], walls[right])
        best = max(best, height * (right - left))
        if walls[left] < walls[right]:
            left += 1
        else:
            right -= 1
    return best
