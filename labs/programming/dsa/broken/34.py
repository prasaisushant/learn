def fewest_coins(coins, amount):
    few = [0] * (amount + 1)
    for a in range(1, amount + 1):
        options = [few[a - c] + 1 for c in coins if c <= a]
        if options:
            few[a] = min(options)
    return few[amount]
