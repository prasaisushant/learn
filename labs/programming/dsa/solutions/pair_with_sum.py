def pair_with_sum(prices, target):
    seen = {}
    for i, price in enumerate(prices):
        partner = target - price
        if partner in seen:
            return [seen[partner], i]
        seen[price] = i
    return []
