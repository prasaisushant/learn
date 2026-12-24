class MinHeap:
    def __init__(self):
        self.a = []

    def smallest(self):
        return self.a[0]

    def push(self, x):
        a = self.a
        a.append(x)
        i = len(a) - 1
        while i > 0 and a[(i - 1) // 2] > a[i]:
            parent = (i - 1) // 2
            a[parent], a[i] = a[i], a[parent]
            i = parent

    def pop(self):
        a = self.a
        top, last = a[0], a.pop()
        if a:
            a[0] = last
            i = 0
            while 2 * i + 1 < len(a) and a[2 * i + 1] < a[i]:
                child = 2 * i + 1
                a[i], a[child] = a[child], a[i]
                i = child
        return top
