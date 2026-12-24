def largest_xor(nums):
    best = 0
    for k in range(30, -1, -1):
        beginnings = {x >> k for x in nums}
        wish = (best << 1) | 1                     # the next bit should be 1
        if any(p ^ wish in beginnings for p in beginnings):
            best = wish
        else:
            best = best << 1
    return best
