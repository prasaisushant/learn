def ends_only(cards, k):
    rest = len(cards) - k
    window = sum(cards[:rest])
    smallest = window
    for i in range(rest, len(cards)):
        window += cards[i] - cards[i - rest]
        smallest = min(smallest, window)
    return sum(cards) - smallest
