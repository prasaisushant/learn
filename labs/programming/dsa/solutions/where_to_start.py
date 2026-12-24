def where_to_start(fuel, cost):
    if sum(fuel) < sum(cost):
        return -1
    start = tank = 0
    for i in range(len(fuel)):
        tank += fuel[i] - cost[i]
        if tank < 0:
            start = i + 1
            tank = 0
    return start
