def fewest_jumps(jumps):
    count = 0
    border = 0                 # so far do I get with count jumps
    farthest = 0               # so far with one more
    for i in range(len(jumps) - 1):
        farthest = max(farthest, i + jumps[i])
        if i == border:
            if farthest == i:
                return -1      # stuck
            count += 1
            border = farthest
    return count
