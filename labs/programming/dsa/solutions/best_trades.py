def best_trades(prices):
    free, have, sold = 0, float("-inf"), float("-inf")
    for price in prices:
        free, have, sold = max(free, sold), max(have, free - price), have + price
    return max(free, sold)
