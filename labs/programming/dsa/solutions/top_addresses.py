from collections import Counter

def top_addresses(lines, k):
    errors = Counter()
    for line in lines:
        parts = line.split()
        if len(parts) == 3 and int(parts[2]) >= 500:
            errors[parts[0]] += 1
    return sorted(errors, key=lambda a: (-errors[a], a))[:k]
