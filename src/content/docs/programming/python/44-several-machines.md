---
title: Several machines
description: Two computers, two truths. Copies, majorities, locks with an expiry date, choosing a leader, clocks that lie, and what "consistent" really means.
sidebar:
  label: Several machines
  order: 44
---

*Tested with Python 3.14.6 and SQLite on Linux. Time: about two hours with the lab.*

```story
The book with all orders now exists twice: one copy in the station branch, one in the harbour. If one burns, the other is there.
On Sunday, an excavator cuts the cable between the two. Both keep working. At the station, a guest cancels voucher 77. At the harbour, a second later, somebody else pays with it.
On Monday, the cable is mended. Two books lie side by side on the counter, and on page 412 they say different things.
"Which one is right?" asks Sam.
"Both," says Lena. "Each one has written down exactly what it saw."
Mira looks from one to the other. "Then one of you should have said *I don't know* on Sunday."
```

```guess
? Two servers each hold a copy, and can no longer reach each other. One of them does not get an answer any more. What does it know?
- The other one is broken
- The cable is broken
+ Only that no answer comes. It cannot tell the two apart
! That is the core of all problems on this page. From inside, "you are dead", "you are slow" and "the cable is cut" look exactly the same.
```

## The basics first

### Why a second machine at all?

There are two good reasons, and they lead to different designs:

```cards
shield | So that one may fail | The same data several times. This is called **replication**
chart | Because one is not enough | Different data on each machine. This is called **sharding**, or partitioning
```

The price for both is the same: until now, there was **one** place at which something was true. Now there are several, and the messages between them can be late, lost, or arrive twice.

### A copy that lags behind

The simplest copy: one machine takes the orders (the *leader*), and passes them on to another one (the *follower*). The question is **when** the guest gets the answer:

```python title="copy_lag.py"
class Server:
    def __init__(self):
        self.orders = []


def take_order(leader, follower, order, wait_for_copy, cable=True):
    leader.orders.append(order)
    if cable:
        follower.orders.append(order)
    elif wait_for_copy:
        leader.orders.pop()
        return "sorry, not possible at the moment"
    return "thank you!"


for wait in (False, True):
    leader, follower = Server(), Server()
    answers = [take_order(leader, follower, number, wait, cable=number < 3) for number in range(5)]
    promised = answers.count("thank you!")
    print(f"wait for the copy: {wait!s:<6} promised: {promised}, leader burns, still there: {len(follower.orders)}")
```

```text
wait for the copy: False  promised: 5, leader burns, still there: 3
wait for the copy: True   promised: 3, leader burns, still there: 3
```

- **Not waiting** (*asynchronous*): quick, and it goes on without a cable. But if the leader burns, 2 promised orders are gone.
- **Waiting** (*synchronous*): nothing that was promised is lost. But without a cable, there are no orders at all.

There is no third way that has both advantages. You can only choose which disadvantage you can live with. And you choose **per kind of data**: a like may be lost, a payment may not.

### Three are better than two

With two machines, waiting has a bad side: now *both* must be running. That is less reliable than one alone! With **three**, there is a trick: wait for **two of three**. Then any one may fail, and everything goes on.

```scene
title The majority decides
a server 0,0.8 "A" "station"
b server 50,0 "B" "harbour"
c server 100,0.8 "C" "market"
g phone 50,1.7 "guest" "voucher 77"
step All three are connected. A leads. An order counts as soon as two have it. | g>a "order" blue; a>b "copy" blue | hi a,b
step The cable to A is cut. A is alone now, one of three. It must not promise anything any more. | g>a "?" red | hi a
step B and C see each other. They are two of three, a majority, and choose B as the new leader. | b>c "I lead" green | hi b,c
step Orders go on, through B. A knows by itself that it has lost its right, since it has no majority. | g>b "order" green; b>c "copy" green | hi b,c
step The cable is back. A sees that there is a newer leader, and copies what it has missed. | b>a "what you missed" blue | hi a
```

Why is it impossible for two leaders to be valid at the same time? Because two groups of two do not fit into three machines. **Any two majorities have at least one member in common,** and this one knows about it. That is the whole trick behind etcd, ZooKeeper, and the control plane of Kubernetes. The best-known recipe for it is called **Raft**: the machines choose a leader by majority, the leader writes everything into a log, and an entry counts as soon as a majority has copied it.

| Machines | Majority | How many may fail |
| --- | --- | --- |
| 1 | 1 | 0 |
| 2 | 2 | 0 |
| 3 | 2 | **1** |
| 4 | 3 | 1 |
| 5 | 3 | **2** |

That is why it is nearly always 3 or 5. The fourth machine costs money, and does not bring anything.

:::tip[First visit?]
Remember: silence tells you nothing, and the majority decides. If you **use** etcd, a cloud database or Kubernetes, you now know what they do inside. The next sections matter as soon as several copies of your *own* program are running.
:::

## Why this matters

As soon as you start your service twice, it is a distributed system. Then questions come up that did not exist before: which of the two sends the daily report? What if both do? What if one of them thinks that it is the leader, and is not any more?

You will hardly ever build a database with copies. But you will choose one, set its switches, and be asked why data was missing after a *failover*, the switching over from a dead leader to its copy. Whoever knows this page can read the answer in the settings.

## Objectives

After this page you can:

- explain the difference between waiting and not waiting for a copy
- build a lock with an expiry date, and say what it does **not** guarantee
- choose a leader among several copies of a program
- calculate how many copies must agree when writing and reading
- explain why you may not order events by the clock
- distribute data so that a new machine does not turn everything upside down

## Prerequisites

- [Living with failure](/programming/python/41-failure/), [A job queue](/programming/python/42-job-queue/): lease and fencing token
- [Events and streams](/programming/python/43-streams/): log and partitions
- [Databases](/programming/python/27-databases/)

## Mental model

```mermaid
flowchart TB
  Q{"May two machines<br/>say different things<br/>for a short time?"}
  Q -->|"yes: likes, menus, counters"| E["each one goes on by itself<br/>merge later"]
  Q -->|"no: money, vouchers, seats"| M["ask the majority<br/>without one: refuse"]
```

This is what the famous **CAP theorem** says, without letters: *if the cable is cut*, you must choose between answering (perhaps wrongly) and refusing. As long as the cable is fine, you can have both. It is not a choice for the whole system, but for each question that you ask it.

## In depth

### A lock across machines

Within a program, a [`Lock`](/programming/python/28-threads/) is enough. Between machines, there must be a common place, and the lock needs an **expiry date**: if its owner dies, nobody else can open it otherwise. So it is a lease, as for a job:

```python title="lease_lock.py"
import sqlite3
import time


class LeaseLock:
    """A lock in a common database. It opens by itself after some time."""

    def __init__(self, path, name, owner, seconds, clock=time.time):
        self.name, self.owner, self.seconds, self.clock = name, owner, seconds, clock
        self.db = path if isinstance(path, sqlite3.Connection) else sqlite3.connect(path, timeout=10)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS locks (name TEXT PRIMARY KEY, owner TEXT, until REAL, token INTEGER)")

    def acquire(self):
        """Take or extend the lock. Return the token, or None if somebody else has it."""
        now = self.clock()
        with self.db:
            row = self.db.execute("""
                INSERT INTO locks VALUES (:name, :owner, :until, 1)
                ON CONFLICT (name) DO UPDATE SET
                    token = token + (owner != :owner OR until <= :now),
                    owner = :owner, until = :until
                WHERE owner = :owner OR until <= :now
                RETURNING token""",
                {"name": self.name, "owner": self.owner, "until": now + self.seconds, "now": now}).fetchone()
        return row and row[0]


if __name__ == "__main__":
    now = 0
    db = sqlite3.connect(":memory:")
    a = LeaseLock(db, "report", "A", 10, clock=lambda: now)
    b = LeaseLock(db, "report", "B", 10, clock=lambda: now)
    for now, who, lock in [(0, "A", a), (1, "B", b), (8, "A", a), (15, "B", b), (18, "B", b), (19, "A", a)]:
        print(f"{now:>3} s  {who} gets", lock.acquire())
```

```text
  0 s  A gets 1
  1 s  B gets None
  8 s  A gets 1
 15 s  B gets None
 18 s  B gets 2
 19 s  A gets None
```

- At 8 seconds, A **extends**. The token remains 1, since nobody else has had the lock in between.
- At 18, the lease has run out, because A has not extended it. B gets it, with the token **2**.
- A comes back at 19, and gets nothing.
- `:name` is a parameter with a name. The comparison `(owner != :owner OR until <= :now)` gives 0 or 1 in SQLite, so the token only rises when the lock is given out anew.

**Now the uncomfortable truth.** This lock does not guarantee that only one works. Think of [the dead man who comes back](/programming/python/42-job-queue/#step-4-the-dead-man-who-comes-back): A has the lock, and is frozen for 20 seconds. B gets it, rightly. A wakes up **in the middle of the work**, and writes. No lock in the world can prevent this, since A does not ask it again.

Only the **place that is written to** can prevent it. It must know the token, and refuse old ones:

```python title="fence.py"
class Store:
    """Refuses everybody who comes with an older token than it has seen before."""

    def __init__(self):
        self.value, self.highest = None, 0

    def write(self, value, token):
        if token < self.highest:
            raise PermissionError(f"token {token} is too old, {self.highest} was here already")
        self.value, self.highest = value, token


store = Store()
store.write("report by A, part 1", token=1)
store.write("report by B", token=2)
try:
    store.write("report by A, part 2", token=1)
except PermissionError as error:
    print("refused:", error)
print(store.value)
```

```text
refused: token 1 is too old, 2 was here already
report by B
```

So ask yourself with each distributed lock: **is it for efficiency, or for correctness?**

- *Efficiency:* two reports by accident would only be annoying. Then a simple lock is enough, also one in Redis, see below.
- *Correctness:* two would be wrong (money, a file). Then you need a fencing token at the target, or the target does it itself in a transaction. If this works, you often no longer need the lock at all.

**The simple lock in Redis** is one command. `NX` means "only if the key does not exist yet", and `PX 10000` "delete it by yourself after 10,000 milliseconds". So it is a lease of 10 seconds:

```python title="redis_lock.py"
import secrets

import redis

db = redis.Redis(decode_responses=True)
db.delete("lock:report")

RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('DEL', KEYS[1])
end
return 0
"""


def acquire(name, milliseconds):
    """Return a secret text if we have the lock, otherwise None."""
    token = secrets.token_hex(8)
    return token if db.set(name, token, nx=True, px=milliseconds) else None


a = acquire("lock:report", 10_000)
b = acquire("lock:report", 10_000)
print("A has it:", a is not None, "| B has it:", b is not None)
print("a stranger releases:", db.eval(RELEASE, 1, "lock:report", "wrong text"))
print("A releases:         ", db.eval(RELEASE, 1, "lock:report", a))
```

```text
A has it: True | B has it: False
a stranger releases: 0
A releases:          1
```

- **Why a random text as the value?** Imagine A is slow, its lock runs out, and B gets it. If A then simply calls `DEL`, it deletes the lock of **B**. So one only deletes if the own text is still in it.
- **Why the small program in the language Lua?** `GET` first and `DEL` afterwards would be two steps, and in between, the lock can change hands. Redis runs a script as one step. `eval(script, 1, name, token)` means: one key, then the other values. In the script, they are called `KEYS[1]` and `ARGV[1]`.
- The random text is **not** a fencing token, since it does not rise. Nobody can see from it which one is newer.

### Who is the leader?

Three copies of a program are running, for safety. Only one of them should send the report. This is the lock from above, taken forever: whoever has it is the leader, and extends it regularly. If the leader dies, the lease runs out, and somebody else takes over.

The hard part is not becoming the leader, but **stopping in time**. If the leader cannot reach the common place, it cannot extend. When must it stop at the latest? *Before* its lease has run out, by its own watch:

```python title="elector.py"
class Elector:
    """Leads as long as its lease is certain, and stops before others may begin."""

    def __init__(self, lock, seconds, reserve, watch):
        self.lock, self.seconds, self.reserve, self.watch = lock, seconds, reserve, watch
        self.sure_until = float("-inf")

    def tick(self):
        """Call this regularly, for example every third of the lease."""
        asked = self.watch()
        try:
            token = self.lock.acquire()
        except ConnectionError:
            return
        self.sure_until = asked + self.seconds - self.reserve if token else float("-inf")

    @property
    def leading(self):
        return self.watch() < self.sure_until


class Cable:
    """A lock that can only be reached while the cable is intact."""

    def __init__(self, lock):
        self.lock, self.intact = lock, True

    def acquire(self):
        if not self.intact:
            raise ConnectionError
        return self.lock.acquire()


if __name__ == "__main__":
    import sqlite3

    from lease_lock import LeaseLock

    now = 0
    db = sqlite3.connect(":memory:")
    cables = {name: Cable(LeaseLock(db, "leader", name, 15, clock=lambda: now)) for name in "AB"}
    electors = {name: Elector(cable, 15, reserve=2, watch=lambda: now) for name, cable in cables.items()}
    before = None
    for now in range(31):
        cables["A"].intact = now < 10
        if now % 5 == 0:
            for elector in electors.values():
                elector.tick()
        leaders = [name for name, one in electors.items() if one.leading]
        if leaders != before:
            print(f"from second {now:>2}:", *leaders or ["nobody"])
        before = leaders
```

```text
from second  0: A
from second 18: nobody
from second 20: B
```

The cable of A is cut at second 10. Its last lease is from second 5, and is valid until 20. A stops at 18, two seconds earlier, and B gets the lease at 20. In between, **nobody** leads. This gap is wanted. A short time without a leader is harmless, a short time with two is not.

Three details that are easily overlooked:

- **`asked` is noted before the question,** not after the answer. If the answer takes 3 seconds, the lease on the other side is already 3 seconds old.
- **`watch` should be `time.monotonic`.** It does not jump, even if somebody corrects the clock.
- **Only one clock may judge the lock.** Our `LeaseLock` compares `until`, written by the clock of A, with the clock of B. In the simulation, both have the same one. If B's clock is ahead by more than `reserve`, B gets the lock while A is still leading, and there are two leaders. So on several machines, let the common place calculate the time. In PostgreSQL, write `now()` into the command instead of handing over a time.

In Kubernetes, exactly this is built in: an object of the type *Lease*. Libraries such as `kubernetes` have a ready-made elector. With the usual values (15 seconds lease, stop after 10, try every 2), you will find the three numbers of this page again.

### Majorities, calculated

With `N` copies, you can choose how many must confirm a write (`W`), and how many are asked when reading (`R`). There is one rule:

> If **R + W > N**, each read meets at least one copy that has the newest write.

```boxes
title N = 5, written to 3, asked 3: one of them is always in both groups
row written
seg A | new | green
seg B | new | green
seg C | new | green
seg D | old | gray
seg E | old | gray
row asked
seg A | not asked | gray
seg B | not asked | gray
seg C | new! | orange
seg D | old | blue
seg E | old | blue
```

```python title="quorum.py"
import itertools


def always_newest(n, w, r):
    """Try every combination of who was written to, and who is asked."""
    copies = range(n)
    return all(
        set(written) & set(asked)
        for written in itertools.combinations(copies, w)
        for asked in itertools.combinations(copies, r)
    )


for n, w, r in [(3, 2, 2), (3, 3, 1), (3, 1, 1), (3, 2, 1), (5, 3, 3), (5, 2, 3)]:
    print(f"N={n} W={w} R={r}  R+W>N: {r + w > n!s:<6} always the newest: {always_newest(n, w, r)}")
```

```text
N=3 W=2 R=2  R+W>N: True   always the newest: True
N=3 W=3 R=1  R+W>N: True   always the newest: True
N=3 W=1 R=1  R+W>N: False  always the newest: False
N=3 W=2 R=1  R+W>N: False  always the newest: False
N=5 W=3 R=3  R+W>N: True   always the newest: True
N=5 W=2 R=3  R+W>N: False  always the newest: False
```

`&` gives the intersection of two [sets](/programming/python/07-dictionaries-and-sets/). It is empty when nobody belongs to both.

- **W=2, R=2** is the balanced choice: one may be missing, for both writing and reading.
- **W=3, R=1**: reading is quick, but as soon as one copy is down, nobody can write any more.
- **W=1, R=1**: quick, always available, and sometimes old.

How does the reader know **which** of the answers is the newest one? Each value has a version number, and the highest wins. If it notices that a copy is behind, it brings it up to date on this occasion (*read repair*). You will build this in the lab. In Cassandra and DynamoDB, you can choose these numbers with each question.

One warning: even with R + W > N, there are rare gaps, for example when a write was only half successful. For things such as money, take a system with a real leader (Raft), not just a quorum.

### Clocks lie

"The newer entry wins." It sounds obvious. But the clock of the harbour is 2 seconds slow:

```python title="clocks.py"
class Branch:
    def __init__(self, clock_error):
        self.error = clock_error

    def write(self, true_time, value):
        return true_time + self.error, value


station, harbour = Branch(0), Branch(-2)
first = station.write(100, "voucher 77 = 50 euros")
second = harbour.write(101, "voucher 77 = cancelled")
print("really the last one:   ", second[1])
print("wins by the timestamp: ", max(first, second)[1])
```

```text
really the last one:    voucher 77 = cancelled
wins by the timestamp:  voucher 77 = 50 euros
```

The cancellation came later, but has the smaller timestamp, and is thrown away **silently**. This method is called *last write wins*, and it is the default in more databases than you would like. Computers in one data centre often differ by milliseconds, and sometimes by minutes, after an error.

What can take the place of the clock? One can **count** instead. For each value, each machine notes how many changes it knows from everyone:

```python title="vectors.py"
def compare(a, b):
    """Compare two versions, such as {"station": 2, "harbour": 1}."""
    names = a.keys() | b.keys()
    a_ahead = any(a.get(name, 0) > b.get(name, 0) for name in names)
    b_ahead = any(b.get(name, 0) > a.get(name, 0) for name in names)
    if a_ahead and b_ahead:
        return "at the same time, a conflict"
    return "a is newer" if a_ahead else "b is newer" if b_ahead else "equal"


print(compare({"station": 2}, {"station": 1}))
print(compare({"station": 1}, {"station": 1, "harbour": 1}))
print(compare({"station": 2}, {"station": 1, "harbour": 1}))
```

```text
a is newer
b is newer
at the same time, a conflict
```

In the third line, the station has changed something that the harbour does not know, and the other way round. No clock was involved. This **version vector** does not solve the conflict, but it **notices** it. And that is the most important thing: a conflict that one sees can be decided by a rule or a person. One that nobody sees has become a loss of data.

There is a smaller relative of it, with **one** number instead of one per machine, the **Lamport clock**. It has two rules: raise your own number by 1 for each event and each message you send. And if a message comes in, take the larger one of your own and the received number, plus 1.

```python title="lamport.py"
station, harbour = 0, 0

station += 1                             # the station sells a voucher
print("sold at", station)
station += 1                             # and sends a message about it
message = station
harbour = max(harbour, message) + 1      # the harbour receives it
print("message sent at", message, "- received at", harbour)
harbour += 1                             # and cancels the voucher
print("cancelled at", harbour)
```

```text
sold at 1
message sent at 2 - received at 3
cancelled at 4
```

So a cause always has a smaller number than its effect, no matter what the clocks on the wall say. But it does not work the other way round: from a smaller number alone, you cannot conclude that something happened **before**. Perhaps the two machines simply did not know about each other. Only the version vector can tell you that.

### Merging without a conflict

Some data can be designed so that it can always be merged, no matter in which order, and how often. The classic is a counter: each machine only counts **its own** part.

```python title="counter.py"
from functools import reduce


def merge(a, b):
    return {name: max(a.get(name, 0), b.get(name, 0)) for name in sorted(a.keys() | b.keys())}


station = {"station": 14, "harbour": 3}
harbour = {"station": 11, "harbour": 9}
market = {"market": 5}

one = reduce(merge, [station, harbour, market])
other = reduce(merge, [market, harbour, station, harbour, harbour])
print(one, "sum", sum(one.values()))
print("same result in another order, and with repetitions:", one == other)
```

```text
{'harbour': 9, 'market': 5, 'station': 14} sum 28
same result in another order, and with repetitions: True
```

`reduce` applies `merge` to the list step by step, from left to right. The larger number per machine is always the newer one, since counters only grow. Such data types are called **CRDTs**. There are ones for sets, lists and texts. With them, several people write in one document at the same time.

### What does "consistent" mean?

The word is used for five different things. Ask what is meant:

| Promise | Means | Example |
| --- | --- | --- |
| **Linearizable** | As if there were only one copy. What was confirmed is seen by everybody at once | etcd, a single PostgreSQL |
| **Read your own writes** | *You* see what you have written. Others perhaps later | Asking the leader for a few seconds after writing |
| **Monotonic reads** | You never see anything older than before | Always the same copy per guest |
| **Eventual** | If nobody writes any more, all are the same at some time | DNS, caches, many copies for reading |
| "C" in ACID | The rules of the tables are kept | Something completely different: `UNIQUE`, `CHECK` |

The most frequent mistake in practice is number two: the guest orders, is sent to the overview, this one asks a **copy** that is 200 milliseconds behind, and the order is "gone". They order again.

### Spread data: who is responsible?

For [partitions](/programming/python/43-streams/#partitions-order-but-only-where-it-matters), you calculated `crc32(key) % count`. If a fifth machine joins four others, nearly all keys move:

```python title="rendezvous.py"
import hashlib


def by_remainder(key, nodes):
    number = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8])
    return nodes[number % len(nodes)]


def rendezvous(key, nodes):
    """Each node throws a dice for the key. The highest number wins."""
    return max(nodes, key=lambda node: hashlib.sha256(f"{node}/{key}".encode()).digest())


keys = [f"guest-{number}" for number in range(10_000)]
four, five = ["a", "b", "c", "d"], ["a", "b", "c", "d", "e"]
for method in (by_remainder, rendezvous):
    moved = sum(method(key, four) != method(key, five) for key in keys)
    print(f"{method.__name__:<13} {moved / len(keys):.0%} of the keys move")
```

```text
by_remainder  80% of the keys move
rendezvous    19% of the keys move
```

In `by_remainder`, `sha256(...).digest()` gives 32 bytes that look random, but are always the same for the same key. (`hexdigest()`, which you know, is the same as text.) `[:8]` takes the first eight of them, and `int.from_bytes` reads these as one large number. The remainder of the division gives the place in the list. `rendezvous` does not even need a number: bytes can be compared directly, from left to right, like words in a dictionary. So `max` finds the largest.

With the **rendezvous** method, each pair of key and machine has a fixed number, and the machine with the highest one wins. A new one only takes over the keys at which *it* has the highest number, one fifth. All others stay where they are. For a cache, this is the difference between "a little slower" and "the database collapses, since everything is missing at once".

*Consistent hashing* with a ring does the same in another way. Go uses it in [the load balancer](/programming/go/43-load-balancer/).

### What to take, in practice

| Task | Take |
| --- | --- |
| Only one may do it, you have PostgreSQL | `pg_try_advisory_lock(17)`, see below, or simply a transaction |
| Only one may do it, you are in Kubernetes | A `Lease` object, or a `CronJob` with `concurrencyPolicy: Forbid` (no new run while the old one is still going) |
| Only once per day | A `UNIQUE` key with the date, as in the [job queue](/programming/python/42-job-queue/) |
| Configuration for everybody | etcd, Consul |
| A lock for efficiency | Redis with `SET ... NX PX` |
| Data that survives a machine | A database with copies, operated by somebody who can do it |

An **advisory lock** in PostgreSQL is a lock with a number that you choose, here 17. All of your programs must agree on what it means, since the database does not connect it with any table. `pg_try_advisory_lock(17)` answers at once: `true`, you have it, or `false`, somebody else has it. It belongs to the **connection**, so it needs no expiry date: if the program dies, the connection ends, and the lock is free. But also mind the opposite case: if only the connection breaks, the lock is free, too, while your program is still working. So write the result through **the same** connection. If it is gone, writing fails as well, and that is just right.

And before all of these: **do you need several machines at all?** One modern server manages tens of thousands of requests per second. One leader with a copy that a person switches over to is enough for more companies than you would think.

```fact
A single second brought well-known websites to their knees.
In 2012, a "leap second" was inserted into the world's time, since the earth turns a little unevenly. A mistake in the Linux kernel made many servers run at full load at this moment, among them those of well-known websites and an airline's booking system. Since then, large operators no longer insert the second in one piece, but smear it over a whole day.
```

## Worked example

**Problem:** the daily report was sent twice, on three days in one month. There are two copies of the program, and a lock in Redis with 30 seconds.

**1. Look at the times.** On all three days, the report took longer than 30 seconds (it is the end of the month, there is more data). Copy A started, the lock ran out, B looked, found it free, and started as well.

**2. "Then we take 10 minutes."** This moves the problem. If A crashes, everything waits for ten minutes. And at the end of the year, it will take 11.

**3. Extend while working.** Better. But if A is standing still for 40 seconds, because the machine is overloaded, then it does not extend either.

**4. What is this actually about?** Not that only one *works*. It is about only one report being **sent**. So look at the target:

```sql
INSERT INTO sent_reports (day) VALUES ('2027-03-31') ON CONFLICT DO NOTHING;
```

Whoever has inserted the row may send. The other one gets 0 rows back, and stops. The lock remains, for efficiency, so that normally only one calculates. The correctness now comes from the database.

**5. The remaining gap:** A inserts the row, and dies before sending. Then no report comes at all. So the row gets a state (`pending`, `sent`), and somebody clarifies it, as with the [payments](/programming/python/41-failure/#i-do-not-know-whether-it-happened). For a report, Mira decides: one twice a year is fine. The team stops here.

## Demo lab

Files are in
[`labs/programming/python/44-several-machines`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/44-several-machines).

Write `cluster.py`. The machines are simulated, so that the check can cut cables and stop clocks:

1. `LeaseLock(db, name, owner, seconds, clock)` with `acquire()` (as above, returns the token or `None`), and `release()`: gives the lock back early, but only if it still belongs to this owner. The next owner gets a higher token, also after `release`.
2. `Elector(lock, seconds, reserve, watch)` with `tick()` and `leading`. A `ConnectionError` from the lock changes nothing about the time until which it is sure.
3. `Replica()` with `write(key, version, value)` and `read(key)`, which returns `(version, value)`, or `(0, None)`. It **ignores** a write with an older or equal version. If its attribute `up` is `False`, both raise a `ConnectionError`.
4. `QuorumStore(replicas, w, r)`: `get(key)` asks **all** that can be reached, needs at least `r` answers, and returns the value with the highest version. It brings copies that are behind up to date. `put(key, value)` first finds the highest version (at least `r` answers), writes version + 1, and needs at least `w` confirmations. If there are not enough answers, both raise `NoQuorum`.
5. `rendezvous(key, nodes)` as above, and `owners(key, nodes, count)`, which returns the `count` best machines for a key, the best one first.
6. `python3 check.py ~/python/cluster.py`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```python title="cluster.py" norun
"""Small tools for programs that run on several machines."""

import hashlib


class LeaseLock:
    def __init__(self, db, name, owner, seconds, clock):
        self.db, self.name, self.owner, self.seconds, self.clock = db, name, owner, seconds, clock
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS locks "
                "(name TEXT PRIMARY KEY, owner TEXT, until REAL NOT NULL, token INTEGER NOT NULL)"
            )

    def acquire(self):
        now = self.clock()
        values = {"name": self.name, "owner": self.owner, "until": now + self.seconds, "now": now}
        with self.db:
            row = self.db.execute(
                """
                INSERT INTO locks VALUES (:name, :owner, :until, 1)
                ON CONFLICT (name) DO UPDATE SET
                    token = token + (owner != :owner OR until <= :now),
                    owner = :owner, until = :until
                WHERE owner = :owner OR until <= :now
                RETURNING token""",
                values,
            ).fetchone()
        return row and row[0]

    def release(self):
        with self.db:
            self.db.execute("UPDATE locks SET until = -1e18 WHERE name = ? AND owner = ?", (self.name, self.owner))


class Elector:
    def __init__(self, lock, seconds, reserve, watch):
        self.lock, self.seconds, self.reserve, self.watch = lock, seconds, reserve, watch
        self.sure_until = float("-inf")

    def tick(self):
        asked = self.watch()
        try:
            token = self.lock.acquire()
        except ConnectionError:
            return
        self.sure_until = asked + self.seconds - self.reserve if token else float("-inf")

    @property
    def leading(self):
        return self.watch() < self.sure_until


class NoQuorum(Exception):
    """Too few copies have answered."""


class Replica:
    def __init__(self):
        self.up = True
        self.data = {}

    def _check(self):
        if not self.up:
            raise ConnectionError("this copy cannot be reached")

    def write(self, key, version, value):
        self._check()
        if version > self.data.get(key, (0, None))[0]:
            self.data[key] = (version, value)

    def read(self, key):
        self._check()
        return self.data.get(key, (0, None))


class QuorumStore:
    def __init__(self, replicas, w, r):
        self.replicas, self.w, self.r = replicas, w, r

    def _ask(self, key):
        """Return the answers of all copies that can be reached, as (replica, version, value)."""
        answers = []
        for replica in self.replicas:
            try:
                answers.append((replica, *replica.read(key)))
            except ConnectionError:
                pass
        if len(answers) < self.r:
            raise NoQuorum(f"{len(answers)} of {self.r} answers")
        return answers

    def _write(self, replicas, key, version, value):
        """Return how many copies have confirmed."""
        confirmed = 0
        for replica in replicas:
            try:
                replica.write(key, version, value)
                confirmed += 1
            except ConnectionError:
                pass
        return confirmed

    def get(self, key):
        answers = self._ask(key)
        _, version, value = max(answers, key=lambda answer: answer[1])
        self._write([replica for replica, old, _ in answers if old < version], key, version, value)
        return value

    def put(self, key, value):
        version = max(answer[1] for answer in self._ask(key)) + 1
        confirmed = self._write(self.replicas, key, version, value)
        if confirmed < self.w:
            raise NoQuorum(f"{confirmed} of {self.w} confirmations")


def owners(key, nodes, count):
    def number(node):
        return hashlib.sha256(f"{node}/{key}".encode()).digest()

    return sorted(nodes, key=number, reverse=True)[:count]


def rendezvous(key, nodes):
    return owners(key, nodes, 1)[0]
```

Two honest remarks. If `put` raises `NoQuorum`, the value may still be on **one** copy, and appear later. "Failed" here means "I do not know", as with the bank. It can even win against a **later** value that was confirmed: if the copy with the leftover cannot be reached at the next `put`, this one does not see the version number, and gives it out a second time. Then there are two different values with the same number, and no repair notices it. Real systems therefore write into the version who has given it out, or in which term of office (in Raft, it is called *term*). And two clients that write at the same time can both choose the same version. That is why systems for money have a leader who puts everything in order.

</details>

## Exercises

**Recall**

1. Why does one take 3 or 5 machines, and not 2 or 4?
2. What does a fencing token protect you from that a lock does not?
3. What must you give up when the cable is cut?

**Apply**

4. N=5. You want 2 to be allowed to fail when reading and writing. Which W and R? And if you read a hundred times more often than you write?
5. Write `compare` for a list of versions, which returns all those that are not outdated by any other one.
6. Extend `counter.py` so that one can also subtract. Hint: two counters.

**Troubleshoot**

7. After switching over to the copy, the last 40 orders are missing. No error anywhere. Which setting are you looking for?
8. A guest changes their name, and sees the old one after saving. When they reload the page, it is right. Explain it, and name two solutions.
9. Since this morning, etcd says `etcdserver: no leader`. Two of three machines are running. Why might it be that nothing works nevertheless?

**Design**

10. A colleague stores the time of the last change, and lets the newer one win. The vouchers are in it. What do you suggest?
11. Two data centres, one database. "If one fails, the other should take over automatically." What do you need additionally, and why?
12. Which of these may be old for some seconds: menu, stock of the last cake, balance of a voucher, number of guests today, opening hours?

<details>
<summary>Solutions</summary>

1. With 2, both must live, so it is worse than one. 4 tolerate just as many failures as 3.
2. From an owner that was frozen, and writes after its lease has run out.
3. Either answering (some then refuse), or that all say the same.
4. W=3, R=3. For much reading: W=4, R=2, but then only one may fail when writing.
5. ```python title="newest.py"
   def newest(versions):
       def outdated(a, b):
           names = a.keys() | b.keys()
           return a != b and all(a.get(name, 0) <= b.get(name, 0) for name in names)

       return [a for a in versions if not any(outdated(a, b) for b in versions)]


   print(newest([{"s": 1}, {"s": 2}, {"s": 1, "h": 1}]))
   ```

   ```text
   [{'s': 2}, {'s': 1, 'h': 1}]
   ```

   Two remain, so there is a conflict.
6. One counter for plus, one for minus. Merge both separately. The value is the difference of the sums.
7. Asynchronous copying. In PostgreSQL: `synchronous_commit` and `synchronous_standby_names`. The orders were confirmed before the copy had them.
8. Written to the leader, read from a copy that is behind. Read from the leader for some seconds after writing, or remember the position of the write and wait until the copy has reached it.
9. The two do not see each other (network), or one of them is still starting and copying. Or the member list still contains a fourth one that has been removed: then the majority of 4 is 3.
10. The clocks differ, so changes disappear silently. For vouchers: **one** place that decides, with a transaction (`UPDATE ... WHERE cents >= ...`). Or store bookings instead of the balance, and add them up.
11. A third place, even a tiny one, which votes. With two, neither side can tell whether the other is dead, or only the cable. Both would take over.
12. Menu, number of guests and opening hours: yes. The last cake: better not, or one apologises. The voucher: no.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`. Two copies of a program choose a leader. In the simulation, each question of A takes 4 seconds, since its line is slow, and at second 20 its cable is cut. From then on, each question hangs for 20 seconds before it fails.

```bash norun
python3 broken.py
```

**What Lena reports:** "From second 30 on, both of them sent mails. Each one was firmly convinced that it was the leader."

The right output:

```text title="Example run"
seconds with two leaders: 0
B leads at the end: True
```

There are two mistakes in the class `Elector`. The rest is the simulated world, and is right.

<details>
<summary>Solution</summary>

1. With a `ConnectionError`, `tick` simply carries on, and `self.leader` remains `True` forever. Setting it to `False` there is not enough: the error only comes after 20 seconds of hanging, and in the meantime, B has already begun. Whoever cannot extend must stop, before the lease has run out, even in the middle of waiting. So do not remember *whether*, but **until when** one leads.
2. `self.since = self.watch()` stands **after** `acquire()`. The question takes 4 seconds, so the own idea of the lease ends later than the real one. Note the time before asking.

In `__init__`, `self.sure_until = float("-inf")` replaces the two old attributes.

```python norun
    def tick(self):
        asked = self.watch()
        try:
            token = self.lock.acquire()
        except ConnectionError:
            return
        self.sure_until = asked + LEASE - RESERVE if token else float("-inf")

    def leading(self):
        return self.watch() < self.sure_until
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Another machine does not answer. What do you know for certain?
- It is switched off
- The network is broken
+ Nothing, except that no answer came
! It may even have done what you asked it to.

? How many of 5 machines may fail if a majority is needed?
= 2
! The majority of 5 is 3.

? What happens in a cluster of three when one machine is cut off from the two others?
+ The two go on, the single one refuses
- All three go on independently
- All three stop
! Only the side with the majority may promise anything.

? A lock with a lease has run out while its owner was frozen. What protects the data?
- A longer lease
+ The target refuses old fencing tokens
- A second lock
! The owner does not know that it was frozen.

? N=3, W=2. What must R be at least, so that each read sees the newest write?
= 2
! R + W must be greater than N.

? Why is "the newer timestamp wins" dangerous?
- Timestamps need too much space
+ The clocks of different machines differ, and changes disappear silently
- It only works on Linux
! A conflict that nobody notices is a loss of data.

? A leader cannot reach the common place any more. What does it do?
- It goes on until somebody tells it to stop
+ It stops before its lease has run out, by its own watch
- It restarts the others
! A short time with no leader is better than one with two.

? A guest orders, and does not see their order in the overview. After reloading, it is there. What is missing?
- A transaction
+ "Read your own writes": the overview has asked a copy that is behind
- A lock
! Ask the leader for a short time after writing.

? What is the advantage of rendezvous hashing over `% count`?
+ When a machine is added, only a small part of the keys moves
- It is quicker to calculate
- It sorts the keys
! With the remainder, nearly all of them move.

? What does CAP say, in plain words?
- One can always have only two of three things
+ When the network is divided, one must choose between answering and being right
- Databases must have three copies
! As long as the network is intact, both are possible.
```

## Common mistakes

- **Two machines, "so that it is safe".** Without a third vote, automatic switching is a machine for producing two truths.
- **Restoring from a copy instead of from a backup.** A copy also copies `DELETE FROM orders`. Within milliseconds.
- **All three machines in the same rack.** They have the same switch, the same power, the same excavator.
- **Testing only that a machine dies,** and never that it becomes slow, or that the cable is cut on one side.

## In production

- **Watch how far the copies are behind,** in seconds, with an alarm.
- **Practise switching over,** twice a year, by day. The first time will take an hour, the fifth a minute.
- **Synchronise clocks** (chrony), and give the alarm when they deviate. Not because you rely on them, but because logs from three machines are unreadable otherwise.
- **Prefer boring technology:** a database that somebody else operates, with a clear promise in its documentation. Read this sentence there before you believe in it.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/44-consensus/) | There, you build choosing a leader by majority (Raft) yourself, and test it in 300 broken worlds. etcd and Consul are written in Go |
| [Rust](/programming/rust/) | TiKV, a distributed database with Raft, and `openraft` as a library |
| Java | ZooKeeper and Kafka. The latter now has its own Raft, and no longer needs ZooKeeper |
| Kubernetes | Everything rests on etcd. `kubectl get lease -A` shows all leaders that are in office at the moment |

## Oral questions

1. *Why three machines, and not two?* Strong answer: silence is ambiguous, majority, overlap, split brain. ([Three are better than two](#three-are-better-than-two))
2. *Explain CAP with an example from your work.* Strong answer: cut cable, choice per question, voucher against menu. ([Mental model](#mental-model))
3. *How do you build a distributed lock, and what does it not guarantee?* Strong answer: lease, token, frozen owner, efficiency or correctness. ([A lock across machines](#a-lock-across-machines))
4. *After a failover, data was missing. How can that be?* Strong answer: asynchronous copy, what was promised, settings, what it costs. ([A copy that lags behind](#a-copy-that-lags-behind))
5. *How do you order events from several machines?* Strong answer: not by the clock, version vectors, one writer, log with partitions. ([Clocks lie](#clocks-lie))

## Cheat sheet

| Word | Meaning |
| --- | --- |
| Replication | The same data several times |
| Sharding | Different data on different machines |
| Quorum, majority | More than half. R + W > N |
| Split brain | Two leaders at the same time |
| Lease | A right with an end |
| Fencing token | A number that rises. Old ones are refused |
| Linearizable | As if there were only one copy |
| Eventually consistent | Equal at some time |
| Version vector | Counts changes per machine, notices conflicts |
| CRDT | Data that can always be merged |
| Rendezvous, consistent hashing | Spread data, few moves |

## Primary sources

- [Martin Kleppmann: Designing Data-Intensive Applications](https://dataintensive.net/), the book about everything on this page
- [How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)
- [Raft, explained with pictures](https://raft.github.io/)
- [Jepsen: tests that catch databases lying](https://jepsen.io/analyses)
- [Kubernetes: Leases](https://kubernetes.io/docs/concepts/architecture/leases/)

```next
You know when three machines may speak with one voice, and when one of them must be silent. This is knowledge that separates those who use systems from those who understand them.
All of that was about failures. But the most frequent reason for a breakdown is not a fire and not an excavator. It is you, on a normal Tuesday, with a new version. How do you change something that is never allowed to stand still?
/programming/python/45-changes/ | State and changes
```
