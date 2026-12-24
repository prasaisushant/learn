import threading
import time
from concurrent.futures import ThreadPoolExecutor


class Branch:
    def __init__(self, name, kilos):
        self.name = name
        self.kilos = kilos
        self.lock = threading.Lock()


BRANCHES = {name: Branch(name, 50) for name in ["station", "harbour", "market"]}


def move(source, target, kilos):
    with BRANCHES[source].lock:
        time.sleep(0.05)  # weigh the coffee
        with BRANCHES[target].lock:
            BRANCHES[source].kilos -= kilos
            BRANCHES[target].kilos += kilos


with ThreadPoolExecutor() as pool:
    pool.submit(move, "station", "harbour", 5)
    pool.submit(move, "harbour", "station", 3)
    pool.submit(move, "market", "airport", 2)

for branch in BRANCHES.values():
    print(branch.name, branch.kilos)
