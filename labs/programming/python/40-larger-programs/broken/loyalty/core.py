from loyalty.store import STORE


def stamp(guest):
    """Add a stamp, and return whether this coffee is free."""
    count = STORE.load().get(guest, 0) + 1
    free = count > 10
    STORE.save(guest, 0 if free else count)
    return free
