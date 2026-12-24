from collections import deque

def build_order(n, rules):
    after = [[] for _ in range(n)]
    waits_for = [0] * n                     # how many must come before
    for a, b in rules:
        after[a].append(b)
        waits_for[b] += 1

    free = deque(i for i in range(n) if waits_for[i] == 0)
    order = []
    while free:
        step = free.popleft()
        order.append(step)
        for other in after[step]:
            waits_for[other] -= 1
            if waits_for[other] == 0:
                free.append(other)
    return order if len(order) == n else []
