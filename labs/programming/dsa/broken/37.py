def best_trades(prices):
    free, have = 0, float("-inf")
    for price in prices:
        free, have = max(free, have + price), max(have, free - price)
    return free
