from collections import defaultdict

def use_all_tickets(tickets, start):
    left = defaultdict(list)
    for a, b in sorted(tickets, reverse=True):
        left[a].append(b)                     # the first in the alphabet is at the end
    stack, row = [start], []
    while stack:
        here = stack[-1]
        if left[here]:
            stack.append(left[here].pop())
        else:
            row.append(stack.pop())           # stuck: written down from the back
    return row[::-1]
