def rounds_needed(n, rules):
    after = [[] for _ in range(n)]
    waits_for = [0] * n
    for a, b in rules:
        after[a].append(b)
        waits_for[b] += 1

    now = [i for i in range(n) if waits_for[i] == 0]
    rounds = done = 0
    while now:
        rounds += 1
        done += len(now)
        following = []
        for step in now:
            for other in after[step]:
                waits_for[other] -= 1
                if waits_for[other] == 0:
                    following.append(other)
        now = following
    return rounds if done == n else -1
