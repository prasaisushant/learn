def next_page(token):
    """A service with three pages. It gives the entries and the token of the next page."""
    pages = {None: (["beans", "web1"], "p2"), "p2": (["web2"], "p3"), "p3": (["db1"], "")}
    return pages[token or None]


def all_servers():
    names = []
    token = None
    while True:
        entries, token = next_page(token)
        for entry in entries:
            if entry not in names:
                names.append(entry)
        if token is None:
            break
    return names


def halve_until_small(value):
    steps = 0
    while value != 1:
        value = value / 2
        steps += 1
    return steps


print(all_servers())
print(halve_until_small(8))
print(halve_until_small(10))
