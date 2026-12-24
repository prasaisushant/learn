class Breaker:
    def __init__(self, failures, pause, clock):
        self.failures, self.pause, self.clock = failures, pause, clock
        self.count = 0
        self.opened_at = 0

    def call(self, function):
        if self.count >= self.failures:
            if self.clock() - self.opened_at < self.pause:
                return "not asked"
        try:
            result = function()
        except Exception as error:
            self.count += 1
            self.opened_at = self.clock()
            return type(error).__name__
        return result


now = 0


def bank():
    if now in (10, 20, 30):
        raise TimeoutError
    if now % 7 == 0:
        raise ValueError("this card has expired")
    return "paid"


breaker = Breaker(failures=3, pause=30, clock=lambda: now)
results = []
for now in range(1, 200):
    results.append(breaker.call(bank))
for kind in ("paid", "ValueError", "TimeoutError", "not asked"):
    print(f"{kind:<13}{results.count(kind)}")
