def count_primes(n):
    if n < 3:
        return 0
    prime = bytearray([1]) * n
    prime[0] = prime[1] = 0
    p = 2
    while p * p < n:
        if prime[p]:
            prime[p * p::p] = bytes(len(range(p * p, n, p)))
        p += 1
    return sum(prime)
