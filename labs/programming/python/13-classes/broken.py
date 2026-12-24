class Article:
    history = []

    def __init__(self, name, stock):
        self.name = name
        self.stock = stock

    def take(self, amount):
        if amount < self.stock:
            self.stock -= amount
            self.history.append(-amount)
        else:
            raise ValueError(f"only {self.stock} left")

    @property
    def is_low(self):
        return self.stock < 10


class Perishable(Article):
    def __init__(self, name, stock, days):
        self.days = days

    def is_low(self):
        return self.stock < 20


cups = Article("cups", 50)
milk = Perishable("milk", 15, days=4)
cups.take(50)
milk.take(1)
print(cups.name, cups.stock, cups.history)
print(milk.name, milk.stock, milk.history)
print("order milk:", milk.is_low)
