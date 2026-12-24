class Sheet:
    def __init__(self):
        self.number = {}
        self.formula = {}

    def set(self, cell, number):
        self.formula.pop(cell, None)
        self.number[cell] = number

    def _reaches(self, start, goal):
        """Does the value of start depend on goal?"""
        stack, seen = [start], set()
        while stack:
            cell = stack.pop()
            if cell == goal:
                return True
            if cell not in seen:
                seen.add(cell)
                stack.extend(self.formula.get(cell, []))
        return False

    def total(self, cell, cells):
        if any(self._reaches(c, cell) for c in cells):
            return False
        self.number.pop(cell, None)
        self.formula[cell] = list(cells)
        return True

    def get(self, cell):
        known = {}

        def value(c):
            if c not in known:
                if c in self.formula:
                    known[c] = sum(value(d) for d in self.formula[c])
                else:
                    known[c] = self.number.get(c, 0)
            return known[c]

        return value(cell)
