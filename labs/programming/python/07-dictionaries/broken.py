yesterday = ["anna", "ben", "carl", "anna"]
today = ["ben", "dora", "ben"]

counts = {}
for guest in today:
    counts[guest] += 1

missing = {}
for guest in yesterday:
    if guest not in today:
        missing.add(guest)

print("today:", counts)
print("best guest:", max(counts))
print("missing:", missing)
