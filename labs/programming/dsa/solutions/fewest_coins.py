def fewest_coins(coins, amount):
    impossible = amount + 1                  # more than there can ever be
    few = [0] + [impossible] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a:
                few[a] = min(few[a], few[a - c] + 1)
    return few[amount] if few[amount] < impossible else -1
