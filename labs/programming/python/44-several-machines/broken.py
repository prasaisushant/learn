"""Two copies of a program choose a leader. The cable of A is cut at second 20."""

LEASE = 15
RESERVE = 2
HANGING = 20  # seconds until a question without a cable fails


class Lock:
    """The common place. It is right."""

    def __init__(self):
        self.owner, self.until, self.token = None, 0, 0

    def acquire(self, owner, now):
        if self.owner != owner and now < self.until:
            return None
        if self.owner != owner:
            self.token += 1
        self.owner, self.until = owner, now + LEASE
        return self.token


class Elector:
    def __init__(self, lock, watch):
        self.lock, self.watch = lock, watch
        self.leader, self.since = False, 0

    def tick(self):
        try:
            token = self.lock.acquire()
        except ConnectionError:
            return
        self.leader = token is not None
        self.since = self.watch()

    def leading(self):
        return self.leader


class Machine:
    """A simulated machine with its own time and its own line to the lock. It is right."""

    def __init__(self, name, lock, delay, cut=1000):
        self.name, self.lock, self.delay, self.cut = name, lock, delay, cut
        self.now, self.led = 0, set()
        self.elector = Elector(self, lambda: self.now)

    def wait(self, seconds):
        for _ in range(seconds):
            if self.elector.leading():
                self.led.add(self.now)
            self.now += 1

    def acquire(self):
        """Ask the lock. The answer comes after some seconds."""
        reachable = self.now < self.cut
        token = self.lock.acquire(self.name, self.now) if reachable else None
        self.wait(self.delay if reachable else HANGING)
        if not reachable:
            raise ConnectionError("no answer")
        return token

    def round(self):
        self.elector.tick()
        self.wait(1)


common = Lock()
a, b = Machine("A", common, delay=4, cut=20), Machine("B", common, delay=0)
while min(a.now, b.now) < 60:
    min(a, b, key=lambda machine: machine.now).round()

print("seconds with two leaders:", len(a.led & b.led))
print("B leads at the end:", 59 in b.led)
