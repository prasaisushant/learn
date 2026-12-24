def pay_exactly(prices, money):
    prices = sorted(prices)
    result, way = [], []

    def go(start, left):
        if left == 0:
            result.append(way[:])
            return
        for i in range(start, len(prices)):
            if prices[i] > left:
                break                              # all later ones are too large
            way.append(prices[i])
            go(i, left - prices[i])                # i, not i + 1: again allowed
            way.pop()

    go(0, money)
    return result
