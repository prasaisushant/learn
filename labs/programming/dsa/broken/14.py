def largest_area(heights):
    best = 0
    stack = []
    for i, h in enumerate(heights):
        while stack and heights[stack[-1]] >= h:
            height = heights[stack.pop()]
            left = stack[-1] if stack else 0
            best = max(best, height * (i - left - 1))
        stack.append(i)
    return best
