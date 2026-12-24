def rain(heights):
    left, right = 0, len(heights) - 1
    high_left = high_right = 0
    water = 0
    while left <= right:
        if high_left <= high_right:
            high_left = max(high_left, heights[left])
            water += high_left - heights[left]
            left += 1
        else:
            high_right = max(high_right, heights[right])
            water += high_right - heights[right]
            right -= 1
    return water
