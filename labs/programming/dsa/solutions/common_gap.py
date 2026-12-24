def common_gap(a, b, length):
    i = j = 0
    while i < len(a) and j < len(b):
        begin = max(a[i][0], b[j][0])
        end = min(a[i][1], b[j][1])
        if end - begin >= length:
            return [begin, begin + length]
        if a[i][1] < b[j][1]:                # whoever ends first is finished
            i += 1
        else:
            j += 1
    return []
