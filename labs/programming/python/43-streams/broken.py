"""Orders in four partitions, and the accounts as a reader that crashes once."""

import subprocess
import sys

GUESTS = ["ana", "ben", "carla", "dana", "emil", "fee"]


def partition(guest):
    return hash(guest) % 4


log = [[] for _ in range(4)]
for number in range(12):
    guest = GUESTS[number % 6]
    log[partition(guest)].append({"order": number, "guest": guest})

accounts = set()
crashes = [5]


def book(event):
    """Write an order into the accounts. The sixth order makes the program crash, once."""
    if event["order"] in crashes:
        crashes.remove(event["order"])
        raise RuntimeError("out of memory")
    accounts.add(event["order"])


bookmark = [0, 0, 0, 0]


def account():
    for number, events in enumerate(log):
        while bookmark[number] < len(events):
            event = events[bookmark[number]]
            bookmark[number] += 1
            book(event)


if __name__ == "__main__":
    code = "import broken; print([broken.partition(guest) for guest in broken.GUESTS])"
    runs = {subprocess.run([sys.executable, "-c", code], cwd=sys.path[0], capture_output=True, text=True).stdout
            for _ in range(5)}
    print("same partition after a restart:", len(runs) == 1)
    while True:
        try:
            account()
            break
        except RuntimeError:
            pass
    print(f"after the crash: {len(accounts)} of 12 orders in the accounts")
