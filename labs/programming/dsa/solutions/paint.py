def paint(image, r, c, colour):
    old = image[r][c]
    if old == colour:
        return image                         # otherwise: an endless loop
    rows, cols = len(image), len(image[0])
    image[r][c] = colour
    stack = [(r, c)]
    while stack:
        y, x = stack.pop()
        for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= y2 < rows and 0 <= x2 < cols and image[y2][x2] == old:
                image[y2][x2] = colour
                stack.append((y2, x2))
    return image
