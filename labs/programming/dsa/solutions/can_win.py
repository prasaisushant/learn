def can_win(n, moves):
    wins = [False] * (n + 1)
    for pile in range(1, n + 1):
        wins[pile] = any(m <= pile and not wins[pile - m] for m in moves)
    return wins[n]
