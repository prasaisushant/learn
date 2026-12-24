from collections import deque

def fewest_turns(goal, forbidden):
    seen = set(forbidden)
    if "0000" in seen:
        return -1
    queue = deque([("0000", 0)])
    seen.add("0000")
    while queue:
        now, turns = queue.popleft()
        if now == goal:
            return turns
        for i in range(4):
            for step in (1, 9):                      # +9 is the same as -1
                digit = str((int(now[i]) + step) % 10)
                nxt = now[:i] + digit + now[i + 1:]
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, turns + 1))
    return -1
