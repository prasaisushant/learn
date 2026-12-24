class TwoStackQueue:
    def __init__(self):
        self.inbox = []
        self.outbox = []

    def add(self, x):
        self.inbox.append(x)

    def take(self):
        if not self.outbox:
            while self.inbox:
                self.outbox.append(self.inbox.pop())
        return self.outbox.pop()

    def empty(self):
        return not self.inbox and not self.outbox
