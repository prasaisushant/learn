class PriceSpan:
    def __init__(self):
        self.stack = []

    def next(self, price):
        days = 1
        while self.stack and self.stack[-1][0] <= price:
            days += self.stack.pop()[1]
        self.stack.append((price, days))
        return days
