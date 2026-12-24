def zeros_at_end(n):
    count = 0
    while n:
        n //= 5
        count += n
    return count
