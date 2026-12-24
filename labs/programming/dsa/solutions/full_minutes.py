def full_minutes(songs):
    seen = [0] * 60
    pairs = 0
    for s in songs:
        pairs += seen[-s % 60]
        seen[s % 60] += 1
    return pairs
