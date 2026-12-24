def missing_ticket(tickets):
    n = len(tickets)
    return n * (n + 1) // 2 - sum(tickets)
