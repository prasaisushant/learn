def merge_into(first, m, second):
    i, j = m - 1, len(second) - 1
    for write in range(len(first) - 1, -1, -1):
        if j < 0:
            break                      # the rest of first is in place already
        if i >= 0 and first[i] > second[j]:
            first[write] = first[i]
            i -= 1
        else:
            first[write] = second[j]
            j -= 1
