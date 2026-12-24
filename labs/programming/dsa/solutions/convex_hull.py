def turn(a, b, c):
    """> 0: to the left, < 0: to the right, 0: straight on."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def convex_hull(points):
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def half(row):
        stack = []
        for p in row:
            while len(stack) >= 2 and turn(stack[-2], stack[-1], p) <= 0:
                stack.pop()                             # this corner is not on the outside
            stack.append(p)
        return stack[:-1]                               # the last one begins the other half

    return half(points) + half(points[::-1])
