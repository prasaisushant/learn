class MinStack:
    def __init__(self):
        self.stack = []

    def push(self, x):
        low = min(x, self.stack[-1][1]) if self.stack else x
        self.stack.append((x, low))

    def pop(self):
        self.stack.pop()

    def top(self):
        return self.stack[-1][0]

    def smallest(self):
        return self.stack[-1][1]
