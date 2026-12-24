def largest_area(heights):
    best = 0
    stack = []
    for i, h in enumerate(heights + [0]):       # a bar of height 0 clears the pile
        while stack and heights[stack[-1]] >= h:
            height = heights[stack.pop()]
            left = stack[-1] if stack else -1
            best = max(best, height * (i - left - 1))
        stack.append(i)
    return best
