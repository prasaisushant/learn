def ways_to_pay(coins, amount):
    ways = [1] + [0] * amount
    for c in coins:                          # coins outside: the order does not count
        for a in range(c, amount + 1):
            ways[a] += ways[a - c]
    return ways[amount]
