from collections import deque

def shortest_time(minutes, rules):
    n = len(minutes)
    after = [[] for _ in range(n)]
    waits_for = [0] * n
    for a, b in rules:
        after[a].append(b)
        waits_for[b] += 1

    begin = [0] * n                          # earliest possible beginning
    free = deque(i for i in range(n) if waits_for[i] == 0)
    end = 0
    while free:
        step = free.popleft()
        done = begin[step] + minutes[step]
        end = max(end, done)
        for other in after[step]:
            begin[other] = max(begin[other], done)
            waits_for[other] -= 1
            if waits_for[other] == 0:
                free.append(other)
    return end
