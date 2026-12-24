"""Tell people about alarms. Sam's version, simulated for one hour."""

told = set()
quiet = {}
minute = 0


def send(text):
    """The phone network is down from 0:10 to 0:14."""
    if 10 <= minute < 15:
        return False
    print(f"0:{minute:02} {text}")
    return True


def silence(host, until):
    quiet[host] = until


def step(firing):
    """`firing`: the names of the servers that have an alarm right now."""
    for host in sorted(firing - told):
        if quiet.get(host, 0) > minute:
            continue
        told.add(host)
        send(f"ALARM {host}")
    for host in sorted(told - firing):
        told.remove(host)
        send(f"over {host}")


silence("WEB2", until=35)  # announced maintenance
for minute in range(60):
    firing = set()
    if 10 <= minute < 40:
        firing.add("db1")
    if 20 <= minute < 30:
        firing.add("web2")
    step(firing)
