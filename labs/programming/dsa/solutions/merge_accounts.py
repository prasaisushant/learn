from collections import defaultdict

def merge_accounts(accounts):
    boss = list(range(len(accounts)))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    first_seen = {}
    for i, (_, *addresses) in enumerate(accounts):
        for address in addresses:
            if address in first_seen:
                boss[find(i)] = find(first_seen[address])
            else:
                first_seen[address] = i

    people = defaultdict(list)
    for address, i in first_seen.items():
        people[find(i)].append(address)
    return sorted(sorted(addresses) for addresses in people.values())
