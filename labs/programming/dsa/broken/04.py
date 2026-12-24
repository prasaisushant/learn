def power(x, n):
    if n == 0:
        return 0
    if n % 2 == 0:
        return power(x, n // 2) * power(x, n // 2)
    return x * power(x, n - 1)
