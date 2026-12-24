import heapq

def start_order(needs):
    missing = {service: len(before) for service, before in needs.items()}
    waiting = {service: [] for service in needs}
    for service, before in needs.items():
        for b in before:
            waiting[b].append(service)
    ready = [s for s in needs if missing[s] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        service = heapq.heappop(ready)
        order.append(service)
        for w in waiting[service]:
            missing[w] -= 1
            if missing[w] == 0:
                heapq.heappush(ready, w)
    return order if len(order) == len(needs) else []
