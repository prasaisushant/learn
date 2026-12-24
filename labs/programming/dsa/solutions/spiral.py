def spiral(table):
    top, bottom = 0, len(table) - 1
    left, right = 0, len(table[0]) - 1
    result = []
    while top <= bottom and left <= right:
        for c in range(left, right + 1):              # top row, to the right
            result.append(table[top][c])
        top += 1
        for r in range(top, bottom + 1):              # last column, down
            result.append(table[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):      # bottom row, to the left
                result.append(table[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top - 1, -1):      # first column, up
                result.append(table[r][left])
            left += 1
    return result
