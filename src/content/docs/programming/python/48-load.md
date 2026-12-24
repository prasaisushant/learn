---
title: Load and limits
description: At which guest does it break? Honest load tests, the law of queues, caches that help and caches that kill, the right size of a pool, and saying "no" in time.
sidebar:
  label: Load and limits
  order: 48
---

*Tested with Python 3.14.6 on Linux with 4 CPU cores. Time: about two hours with the lab. Your times will be different, the shapes of the curves will not.*

```story
In three weeks, there is the town festival. "Last year there were 200 guests in an hour," says Sam. "This year there will be 2,000."
"One coffee takes 15 seconds," says Lena. "So we can manage 240 an hour with one machine. For 200, that was enough."
"Then why was the queue 20 metres long last year?" asks Mira.
Lena opens her mouth, and closes it again. 200 is less than 240. There should not have been a queue at all.
"The guests don't come every 18 seconds," says Sam from behind the counter. "They come when the train arrives."
```

```guess
? One worker needs 10 ms per request on average, so manages 100 per second. 90 per second arrive, at random times. How long does a request take on average, waiting included?
- About 10 ms, since there is room for everybody
- About 20 ms
+ About 100 ms
! At 90 % load, a request waits about nine times as long as the work takes, although nothing is "full". That is the most important curve on this page.
```

## The basics first

### Two numbers that everybody mixes up

```cards
chart | Throughput | How **many** requests per second get done
clock | Latency | How **long** one of them takes
```

A motorway at night: low throughput, low latency. In the evening rush: high throughput, everything is a bit slower. In a traffic jam: both are bad. A system does not simply slow down evenly. Up to a certain point, you notice nothing, and then it goes quickly.

### See the curve

This little program simulates one worker, and guests who come at random. No network, no waiting, only a calculation:

```python title="curve.py"
import random


def simulate(per_second, work=0.010, count=200_000, seed=1):
    """One worker. Return the average time from arriving to being finished, in ms."""
    dice = random.Random(seed)
    now = free_at = total = 0.0
    for _ in range(count):
        now += dice.expovariate(per_second)
        begin = max(now, free_at)
        free_at = begin + dice.expovariate(1 / work)
        total += free_at - now
    return total / count * 1000


for rate in (10, 50, 70, 80, 90, 95, 99):
    ms = simulate(rate)
    print(f"{rate:>3} per second {ms:7.0f} ms {'#' * round(ms / 20)}")
```

```text
 10 per second      11 ms #
 50 per second      20 ms #
 70 per second      33 ms ##
 80 per second      50 ms ##
 90 per second      99 ms #####
 95 per second     220 ms ###########
 99 per second    1059 ms #####################################################
```

- **`expovariate(rate)`** gives random intervals, as they arise when many guests come independently of each other: often short ones, sometimes a long one. The work varies in the same way, 10 ms on average.
- **`max(now, free_at)`**: you begin when you arrive, or when the one before you is finished.

From 50 to 80 % load, the time more than doubles. From 90 to 99 %, it becomes about ten times as long. The worker is not slower: each one still needs 10 ms. Everything else is **waiting in the queue**.

The formula behind it, for this simple case: `time = work / (1 - load)`. At 90 %: 10 / 0.1 = 100 ms. At 50 %: 20 ms.

So the rule in operations is: **plan for 60 to 70 % load, not for 100.** The rest is not wasted. It is the price for guests who come when the train arrives.

:::tip[First visit?]
Take with you: the queue grows long before everything is full. If your service "suddenly" becomes slow, it has usually been close to the bend for a long time. The next sections show how to find the bend **before** the guests do.
:::

## Why this matters

"Will it hold?" is asked before every advertisement, every sale and every start of term. Without a measurement, there are two answers: hope, or five times too many servers. With one, you know the number, *and* which part gives in first.

And there is a second question that is even more important: **what happens beyond the limit?** A good system then serves as many as before, and turns the rest away politely. A bad one serves nobody any more.

## Objectives

After this page you can:

- run a load test that does not lie, and read its result
- calculate how many run at the same time, and how large a pool must be
- find the part that limits everything
- use a cache with an expiry date, without a stampede when it runs out
- limit a rate, and refuse in time
- say how many servers are needed for the festival

## Prerequisites

- [Performance](/programming/python/34-performance/), [Choosing between threads, processes and asyncio](/programming/python/31-choosing/)
- [Living with failure](/programming/python/41-failure/), [Observing the whole](/programming/python/47-observing/)

## Mental model

```mermaid
flowchart LR
  G["Guests"] --> L["Limit<br/>who may come in?"]
  L -->|"too many"| N["429 / 503<br/>quickly"]
  L --> Q["Queue<br/>short!"]
  Q --> W["Workers<br/>pool"]
  W --> C["Cache"]
  C -->|"not there"| D["Database<br/>the narrowest part"]
```

The narrowest part decides about everything. Making another one wider changes nothing, or even makes it worse, because even more are pushing towards the narrow one.

## In depth

### Little's law: the only formula you need by heart

> **At the same time = per second × duration**

A café into which 2 guests come per minute, and each stays for 30 minutes, has 60 guests in it. Always, no matter how it is built. It is just as true for requests:

| Question | Calculation |
| --- | --- |
| 200 requests per second, 50 ms each. How many are running at once? | 200 × 0.05 = **10** |
| Each needs a database connection for 5 ms. How large must the pool be? | 200 × 0.005 = 1. With room for bursts: 3 to 5 |
| 8 workers, 40 ms per request. How many per second at most? | 8 / 0.04 = **200** |
| The bank suddenly takes 3 s instead of 50 ms. How many are running now? | 200 × 3 = **600** |

The last line explains most large breakdowns: nothing has become *more*, only slower. And suddenly, 600 threads, connections and memory for 600 are needed. That is why each call needs a [time limit](/programming/python/41-failure/).

### A load test, and how it lies

There are two kinds of load, and they give quite different results:

- **Closed:** 10 simulated guests. Each sends a request, waits for the answer, and sends the next one.
- **Open:** 100 requests per second arrive, no matter whether the old ones are finished. That is how real guests behave.

Here is a server that stands still for one second in the middle of the test (as with a garbage collection, or a lock):

```python title="load_lies.py"
import asyncio
import statistics
import time

lock = asyncio.Lock()
begin = 0.0


async def server():
    """2 ms per request, one after another. After one second, it stands still for a second."""
    async with lock:
        passed = time.monotonic() - begin
        await asyncio.sleep(2 - passed if 1 < passed < 2 else 0.002)


async def closed(seconds):
    times = []
    while time.monotonic() - begin < seconds:
        start = time.monotonic()
        await server()
        times.append(time.monotonic() - start)
        await asyncio.sleep(0.008)
    return times


async def arrive_at(moment):
    await asyncio.sleep(moment)
    await server()
    return time.monotonic() - begin - moment


async def open_load(seconds, per_second):
    return await asyncio.gather(*(arrive_at(n / per_second) for n in range(int(seconds * per_second))))


async def main():
    global begin
    for name, test in (("closed", closed(4)), ("open  ", open_load(4, 100))):
        begin = time.monotonic()
        times = await test
        cuts = statistics.quantiles(times, n=100)
        print(f"{name} {len(times):>4} requests   p50 {cuts[49] * 1000:4.0f} ms   p95 {cuts[94] * 1000:4.0f} ms   p99 {cuts[98] * 1000:4.0f} ms")


asyncio.run(main())
```

```text
closed  288 requests   p50    2 ms   p95    2 ms   p99    3 ms
open    400 requests   p50    7 ms   p95  852 ms   p99  977 ms
```

The same server, the same standstill. The closed test says "p99 is fine". For while the server was standing still, the tester was **politely waiting**, and measured only *one* slow request. The 100 real guests who would have come in this second do not appear.

This mistake has a name, *coordinated omission*, and many tools make it by default. So:

- **Give the test a rate,** not a number of users. With `wrk2`: `-R`, with `k6`: `constant-arrival-rate`, with `vegeta`: `-rate`.
- **Measure from the moment at which the request *should* have started.** `arrive_at` does this with `begin + moment`.

More rules for an honest test:

1. **The tester runs on a different machine.** Otherwise, the two take the CPU from each other.
2. **Data as in reality.** 10 orders fit in every memory, 10 million do not. And not always the same guest, otherwise you are measuring the cache.
3. **Warm up,** and then for minutes, not seconds.
4. **Raise in steps** until it breaks. "It held 500" says nothing about the limit.
5. **Watch the server while doing so,** otherwise you know afterwards *that* it breaks, but not *where*.
6. **Never against systems of others, and against production only after agreement.** A load test is an attack that one has permission for.

### Find the narrowest part

The result of a test in steps typically looks like this:

```text title="A typical result (made up)"
 offered    done    p50     p99    errors   CPU web   CPU db   waiting for the pool
   100       100    12 ms   30 ms   0 %       10 %      5 %       0
   200       200    12 ms   35 ms   0 %       20 %     10 %       0
   400       400    15 ms   90 ms   0 %       40 %     20 %       2
   600       510   800 ms    4 s    3 %       52 %     25 %      95
   800       480     6 s    10 s   40 %       55 %     24 %     600
```

How to read it:

- **Up to 400**, "done" is equal to "offered". That is the healthy area.
- **At 600**, "done" remains at about 500. That is the **capacity**. Everything above it queues up.
- **At 800**, even *less* gets done than at 600. The system is working on requests whose guests have long gone.
- **Neither CPU is full!** So more servers would change nothing. The last column names the culprit: the pool.

Remember this for the interview: when latency rises, and no CPU is full, then something is **waiting**. For a pool, a lock, a disk, or another service.

And after the repair, the next part is the narrowest one. That is normal. You are finished when the limit is above what you need, and not when there is none left.

### Why more workers do not help forever

If 5 % of the work can only be done by one at a time (one lock, one counter, one leader), what do many workers bring?

```python title="amdahl.py"
def speedup(workers, serial):
    return 1 / (serial + (1 - serial) / workers)


for serial in (0.0, 0.05, 0.25):
    row = "".join(f"{speedup(n, serial):7.1f}" for n in (1, 2, 4, 16, 64, 1000))
    print(f"{serial:>4.0%} alone: {row}")
```

```text
  0% alone:     1.0    2.0    4.0   16.0   64.0 1000.0
  5% alone:     1.0    1.9    3.5    9.1   15.4   19.6
 25% alone:     1.0    1.6    2.3    3.4    3.8    4.0
```

The columns are 1, 2, 4, 16, 64 and 1000 workers. With 5 % alone, it ends at a factor of 20, even with a thousand. This is called *Amdahl's law*. In reality, it is even worse, as they get in each other's way, and from a certain number on, it goes **down** again.

### Pools: smaller than you think

If the narrowest part is a pool, everybody wants to make it larger. Often, that is wrong. A database with 8 cores can only calculate 8 queries at the same time. With 300 connections, it switches between them, and all become slower.

A simulation with a database that has 4 cores, and where each additional query that runs at the same time costs 3 % for switching:

```python title="pool_size.py"
def throughput(pool, cores=4, work=0.010, switching=0.03):
    """Queries per second, if there are always enough waiting."""
    overload = max(0, pool - cores)
    return min(pool, cores) / (work * (1 + switching * overload))


for pool in (1, 2, 4, 8, 20, 50, 100):
    rate = throughput(pool)
    print(f"pool {pool:>3}: {rate:4.0f} per second, each one takes {pool / rate * 1000:5.0f} ms {'#' * round(rate / 10)}")
```

```text
pool   1:  100 per second, each one takes    10 ms ##########
pool   2:  200 per second, each one takes    10 ms ####################
pool   4:  400 per second, each one takes    10 ms ########################################
pool   8:  357 per second, each one takes    22 ms ####################################
pool  20:  270 per second, each one takes    74 ms ###########################
pool  50:  168 per second, each one takes   298 ms #################
pool 100:  103 per second, each one takes   970 ms ##########
```

The model is simple, but the shape is real. For PostgreSQL, a well-known rule of thumb for the start is `cores × 2 + number of disks`, for **all** copies of your program together. Then measure. And do not forget the multiplication: 6 copies × 4 processes × a pool of 10 = 240 connections.

### Caches

A cache remembers answers, so that the narrow part is asked less often. The hit ratio decides, and it is treacherous:

| Hit ratio | Reach the database, of 1000 | Compared with 99 % |
| --- | --- | --- |
| 99 % | 10 | 1 × |
| 98 % | 20 | **2 ×** |
| 90 % | 100 | 10 × |
| 0 % (cache restarted) | 1000 | **100 ×** |

"Only one percent worse" can mean twice the load. And if your database only manages 50, then the cache is no longer an acceleration, but a **part that everything depends on**. Its restart is a breakdown.

[`functools.lru_cache`](/programming/python/34-performance/) has no expiry date. Here is one that has, and that solves the best-known problem at the same time: if a popular entry runs out, a hundred requests notice it at the same moment, and all a hundred ask the database. This is the **stampede**.

```python title="cache.py"
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor


class Cache:
    """Remembers results for some time. For each key, only one calculates, the others wait for it."""

    def __init__(self, seconds, clock=time.monotonic):
        self.seconds, self.clock = seconds, clock
        self.values, self.running = {}, {}
        self.lock = threading.Lock()

    def get(self, key, load):
        with self.lock:
            value, until = self.values.get(key, (None, float("-inf")))
            if self.clock() < until:
                return value
            future = self.running.get(key)
            mine = future is None
            if mine:
                future = self.running[key] = Future()
        if not mine:
            return future.result()
        try:
            value = load(key)
        except BaseException as error:
            with self.lock:
                del self.running[key]
            future.set_exception(error)
            raise
        with self.lock:
            self.values[key] = value, self.clock() + self.seconds
            del self.running[key]
        future.set_result(value)
        return value


if __name__ == "__main__":
    questions = []

    def database(key):
        questions.append(key)
        time.sleep(0.1)
        return f"menu for {key}"

    cache = Cache(seconds=60)
    with ThreadPoolExecutor(100) as pool:
        answers = list(pool.map(lambda _: cache.get("station", database), range(100)))
    print(len(answers), "answers,", len(set(answers)), "different,", len(questions), "question to the database")
```

```text
100 answers, 1 different, 1 question to the database
```

- **`Future`** is a box for a result that comes later, as you know it from [thread pools](/programming/python/28-threads/). The first one creates it, and all others wait with `.result()`. This is called *single flight*.
- **`load(key)` is called without the lock.** Otherwise, the whole cache would stand still for as long as one entry is loading.
- **An error is passed on to all that are waiting, but not stored.** The next one tries again. This is one of the rare places where `except BaseException` is right. If the first one is stopped by Ctrl + C, for example, the others would otherwise wait for a result that never comes. The `raise` at the end passes the error on as usual.

Four more things that belong to a cache in practice:

1. **Scatter the expiry date:** `seconds * random.uniform(0.9, 1.1)`. Otherwise, everything that was loaded together at the start runs out together.
2. **A limit for the size.** Without one, it is a [memory leak](/programming/python/32-memory/) with a good reputation. See below.
3. **Remember "does not exist" too,** for a short time. Otherwise, somebody who asks for made-up numbers always gets through to the database.
4. **Rather old than nothing:** if the database does not answer, a menu from ten minutes ago is better than an error page (*stale if error*).

**Who has to go when the cache is full?** Usually the entry that has not been used for the longest time (*least recently used*, LRU). `OrderedDict` from `collections` is a dictionary that can also change its order:

```python title="lru.py"
from collections import OrderedDict

cache = OrderedDict()


def use(key, max_size=3):
    cache[key] = f"menu for {key}"
    cache.move_to_end(key)           # the newest stands at the end
    if len(cache) > max_size:
        gone, _ = cache.popitem(last=False)  # from the front: the one unused for longest
        print("thrown away:", gone)


for branch in ("station", "harbour", "market", "station", "airport"):
    use(branch)
print(list(cache))
```

```text
thrown away: harbour
['market', 'station', 'airport']
```

The station was loaded first, but used again in the meantime. So the harbour had to go. `popitem()` without `last=False` would take the last one.

And before you build one: *how old may the answer be?* If nobody can answer this, it is not yet time for a cache.

### Limits: who may come in?

A single customer with a faulty script must not take the place of all the others. The usual method is the **token bucket**: a bucket with 10 coins into which 5 new ones fall per second. Each request takes one. If the bucket is empty, you have to wait.

```python title="bucket.py"
class Bucket:
    """Allows `rate` per second on average, and `burst` at once."""

    def __init__(self, rate, burst, clock):
        self.rate, self.burst, self.clock = rate, burst, clock
        self.coins, self.last = burst, clock()

    def take(self):
        """Return 0 if allowed, otherwise the seconds until the next coin."""
        now = self.clock()
        self.coins = min(self.burst, self.coins + (now - self.last) * self.rate)
        self.last = now
        if self.coins >= 1:
            self.coins -= 1
            return 0
        return (1 - self.coins) / self.rate


now = 0.0
bucket = Bucket(rate=5, burst=10, clock=lambda: now)
for now, count in [(0.0, 12), (1.0, 6), (60.0, 12)]:
    answers = [bucket.take() for _ in range(count)]
    print(f"at {now:>4} s: {answers.count(0)} of {count} allowed, then wait {answers[-1]:.1f} s")
```

```text
at  0.0 s: 10 of 12 allowed, then wait 0.2 s
at  1.0 s: 5 of 6 allowed, then wait 0.2 s
at 60.0 s: 10 of 12 allowed, then wait 0.2 s
```

No thread fills the bucket. It calculates at each request how many coins would have fallen in since then. So one million buckets cost nothing except memory. The rest of the waiting time belongs in the answer: status `429`, header `Retry-After`. Round it up to whole seconds with `math.ceil`, since the header knows no fractions. A `0` would mean "come back at once".

There is an even simpler method: count per minute, and begin at 0 with each new minute (*fixed window*). It has a weak spot: whoever sends 100 requests at 12:00:59 and 100 more at 12:01:00 gets twice the limit through within two seconds.

**Several servers, one limit.** If each of five copies has its own bucket, the customer gets five times as much. For an exact limit, the counter must be in a common place, and "add one, and look" must be **one** step. Redis has `INCR` for this: it raises a number by 1, and returns the new one. Two servers never get the same number.

```python title="shared_limit.py"
import logging

import redis

COUNT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('PEXPIRE', KEYS[1], ARGV[1])
end
return {count, redis.call('PTTL', KEYS[1])}
"""


def allowed(db, customer, limit, milliseconds=60_000):
    """Return (allowed, seconds until the window ends)."""
    try:
        count, rest = db.eval(COUNT, 1, f"limit:{customer}", milliseconds)
    except (redis.ConnectionError, redis.TimeoutError) as error:
        logging.warning("no limit at the moment: %s", type(error).__name__)
        return True, 0
    return count <= limit, 0 if count <= limit else rest / 1000


db = redis.Redis(socket_timeout=0.1)
db.delete("limit:ana")
answers = [allowed(db, "ana", limit=3) for _ in range(5)]
print("allowed:", [good for good, _ in answers])
print("come back in about", round(answers[-1][1]), "seconds")

broken = redis.Redis(port=1, socket_timeout=0.1)
print("without Redis:", allowed(broken, "ana", limit=3))
```

```text
allowed: [True, True, True, False, False]
come back in about 60 seconds
WARNING:root:no limit at the moment: ConnectionError
without Redis: (True, 0)
```

- The first request of a window creates the counter, and gives it an end with `PEXPIRE` (in milliseconds). `PTTL` says how much of it is left. All of it is in one small script, which Redis runs as **one** step, as with the [lock](/programming/python/44-several-machines/). Otherwise, a crash between `INCR` and `PEXPIRE` would leave a counter that never ends, and Ana would be locked out forever.
- **If Redis is gone,** everybody is let in here, and a warning is written. For a limit that is to be fair, this is right. For a limit that protects against guessing passwords, you would rather refuse.

### Turn away in time

A limit per customer does not help if too many customers come. For this, the service itself needs a limit, and the queue in front of it must be **short**. Compare two services with 4 workers at 10 ms each (so 400 per second), if 600 per second arrive, and each guest leaves after one second:

```python title="shedding.py"
import heapq
import random


def simulate(max_waiting, per_second=600, seconds=30, workers=4, work=0.010, patience=1.0):
    """Return how many guests per second got an answer while they were still there."""
    dice = random.Random(3)
    free = [0.0] * workers
    begins = []
    now, happy, refused = 0.0, 0, 0
    while now < seconds:
        now += dice.expovariate(per_second)
        while begins and begins[0] <= now:
            heapq.heappop(begins)
        if len(begins) >= max_waiting:
            refused += 1
            continue
        begin = max(now, heapq.heappop(free))
        heapq.heappush(free, begin + work)
        heapq.heappush(begins, begin)
        if begin + work - now <= patience:
            happy += 1
    return happy / seconds, refused / seconds


for limit in (20, 100, 1_000_000):
    happy, refused = simulate(limit)
    print(f"at most {limit:>9,} waiting: {happy:4.0f} per second happy, {refused:4.0f} politely refused")
```

```text
at most        20 waiting:  401 per second happy,  197 politely refused
at most       100 waiting:  403 per second happy,  194 politely refused
at most 1,000,000 waiting:   39 per second happy,    0 politely refused
```

[`heapq`](/programming/python/34-performance/) always gives the smallest number: the worker that is free first. `begins` contains the moments at which those in the queue will have their turn.

With a short queue, the service works at full capacity, and a third is told "not now" within a millisecond. With an endless queue, **nearly nobody** is served in time, although all the workers are working all the time: for guests who have already left. And when they press "reload", it becomes 1,200.

So: **a queue is there for bursts, not for permanent overload.** Its length is `patience × throughput` at most. Here, that would be 400. Everything beyond this is guaranteed to be in vain.

In a web service, this is a few lines:

```python title="In the service" norun
slots = asyncio.Semaphore(20)


async def limited(request, handler):
    if slots.locked():
        return Response(status_code=503, headers={"Retry-After": "1"})
    async with slots:
        return await handler(request)
```

`locked()` says whether all 20 places are taken. Leave the [health check](/programming/python/36-web-services/) out of this. Otherwise, Kubernetes restarts the pod under load, and the remaining ones get even more.

### How many servers for the festival?

```python title="festival.py"
import math


def servers(peak, per_server, load=0.65, may_fail=1):
    """How many are needed if each one is only used up to `load`, and some may fail."""
    return math.ceil(peak / (per_server * load)) + may_fail


orders_per_hour = 2000
requests_per_order = 12
average = orders_per_hour * requests_per_order / 3600
peak = average * 5
print(f"average {average:.1f} per second, peak {peak:.0f} per second")
print("servers:", servers(peak, per_server=40))
```

```text
average 6.7 per second, peak 33 per second
servers: 3
```

- **`per_server`** comes from *your* load test, not from the internet.
- **`peak = average * 5`**: the train. Take the factor from your own curves of last year.
- **`load=0.65`** because of the bend in the curve.
- **`may_fail=1`** since one also fails during a festival, especially then.

And at the end the question that is most often forgotten: do the **others** hold as well? The database, the bank, the printer?

```fact
A law was proved after everybody had long been using it.
Little's law sounds obvious: at the same time = rate × duration. John Little proved it in 1961, although his colleagues had been calculating with it for years. What is astonishing about it is what does *not* appear in it: neither how the guests arrive, nor in what order they are served, nor how many workers there are. It is true for cafés, motorways, hospitals and databases.
```

## Worked example

**Problem:** one week before the festival. The test in steps shows: at 70 requests per second, p99 jumps from 80 ms to 3 seconds. 34 are needed. "Fits twice," says Sam. Does it?

**1. Which test?** Look at the script: 50 users, closed. So repeat it, open. Now the bend is already at 60.

**2. Which data?** The test always orders "tea" at the station. With random products and branches: 38. The cache had flattered it.

**3. Where is it narrow?** CPU at 30 %, database at 15 %. In the [trace](/programming/python/47-observing/), nearly all the time is spent waiting for `UPDATE counters SET orders = orders + 1`. One row that *every* order changes. It stays locked from the `UPDATE` until the end of the transaction, and everybody else queues up behind it. With random products, the transaction still has to fetch the price after the `UPDATE`, so the row is locked for 25 ms. 1 / 0.025 = 40 per second. This is precisely the limit. With "tea", the price came from the cache, and the row was free again after 14 ms. Therefore the bend was at 60 to 70.

**4. More servers?** No, they would only wait in front of the same row. The counter can be calculated: `SELECT count(*)`, once a minute, from a cache. One line less, and the bend is at 190.

**5. What happens at 250?** Everything becomes slow for everybody. So a limit of 20 at the same time per server, above that `503`, and the app shows "a moment, please" and tries again with [jitter](/programming/python/41-failure/).

**6. The calculation:** 34 at the peak, 190 per server. One is enough, a second one in case of failure. The team had already ordered twelve.

## Demo lab

Files are in
[`labs/programming/python/48-load`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/48-load).

Write `limits.py`:

1. `Bucket(rate, burst, clock)` with `take()` as above, and `Limiter(rate, burst, clock, max_keys)` with `take(key)`: one bucket per key. If there are more than `max_keys`, the one that was used longest ago is thrown away. (`OrderedDict`, see "Caches".)
2. `Cache(seconds, max_size, clock, stale=0)` with `get(key, load)`: expiry date, single flight, at most `max_size` entries (the one that was used longest ago goes first). If `load` fails, and the old value expired at most `stale` seconds ago, this one is returned.
3. `async run_load(call, rate, seconds)`: an **open** load generator. Request `n` is started at `n / rate`, and is measured from this moment on. Returns a `Report(times, errors)`: the list of the seconds of all successful ones, and the number of errors. It has `count` (both together), `errors`, and `quantile(q)` of the successful ones, which is `None` if there are none.
4. `Gate(limit)` as `async with gate:`. If all places are taken, it raises `Overloaded` **at once**, without waiting.
5. `servers(peak, per_server, load=0.65, may_fail=1)`.
6. `python3 check.py ~/python/limits.py`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```python title="limits.py" norun
"""Limits, a cache, and a load generator."""

import asyncio
import math
import threading
from collections import OrderedDict
from concurrent.futures import Future
from dataclasses import dataclass


class Bucket:
    def __init__(self, rate, burst, clock):
        self.rate, self.burst, self.clock = rate, burst, clock
        self.coins, self.last = burst, clock()

    def take(self):
        now = self.clock()
        self.coins = min(self.burst, self.coins + (now - self.last) * self.rate)
        self.last = now
        if self.coins >= 1:
            self.coins -= 1
            return 0
        return (1 - self.coins) / self.rate


class Limiter:
    """One bucket per key, and a limit for the number of buckets."""

    def __init__(self, rate, burst, clock, max_keys):
        self.new = lambda: Bucket(rate, burst, clock)
        self.max_keys = max_keys
        self.buckets = OrderedDict()
        self.lock = threading.Lock()

    def take(self, key):
        with self.lock:
            if key not in self.buckets:
                self.buckets[key] = self.new()
            self.buckets.move_to_end(key)
            if len(self.buckets) > self.max_keys:
                self.buckets.popitem(last=False)
            return self.buckets[key].take()


class Cache:
    def __init__(self, seconds, max_size, clock, stale=0):
        self.seconds, self.max_size, self.clock, self.stale = seconds, max_size, clock, stale
        self.values = OrderedDict()
        self.running = {}
        self.lock = threading.Lock()

    def get(self, key, load):
        with self.lock:
            old, until = self.values.get(key, (None, float("-inf")))
            if self.clock() < until:
                self.values.move_to_end(key)
                return old
            future = self.running.get(key)
            mine = future is None
            if mine:
                future = self.running[key] = Future()
        if not mine:
            return future.result()
        try:
            value = load(key)
        except BaseException as error:
            with self.lock:
                del self.running[key]
            if isinstance(error, Exception) and self.clock() < until + self.stale:
                future.set_result(old)
                return old
            future.set_exception(error)
            raise
        with self.lock:
            self.values[key] = value, self.clock() + self.seconds
            self.values.move_to_end(key)
            if len(self.values) > self.max_size:
                self.values.popitem(last=False)
            del self.running[key]
        future.set_result(value)
        return value


@dataclass
class Report:
    times: list
    errors: int

    @property
    def count(self):
        return len(self.times) + self.errors

    def quantile(self, q):
        if not self.times:
            return None
        ordered = sorted(self.times)
        return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


async def run_load(call, rate, seconds):
    loop = asyncio.get_running_loop()
    begin = loop.time()
    times, errors = [], 0

    async def one(moment):
        nonlocal errors
        try:
            await call()
        except Exception:
            errors += 1
        else:
            times.append(loop.time() - moment)

    async with asyncio.TaskGroup() as group:
        for number in range(round(rate * seconds)):
            moment = begin + number / rate
            await asyncio.sleep(max(0, moment - loop.time()))
            group.create_task(one(moment))
    return Report(times, errors)


class Overloaded(Exception):
    """All places are taken."""


class Gate:
    def __init__(self, limit):
        self.limit, self.inside = limit, 0

    async def __aenter__(self):
        if self.inside >= self.limit:
            raise Overloaded(f"{self.limit} are already inside")
        self.inside += 1
        return self

    async def __aexit__(self, *_):
        self.inside -= 1


def servers(peak, per_server, load=0.65, may_fail=1):
    return math.ceil(peak / (per_server * load)) + may_fail
```

`Gate` needs no lock: between the check and `+= 1`, there is no `await`, so no other task can come in between. With threads, this would be wrong.

</details>

## Exercises

**Recall**

1. State Little's law, with an example of your own.
2. What is the difference between an open and a closed load test?
3. Why does one not plan servers for 100 % load?

**Apply**

4. 120 requests per second, 80 ms each, of which 20 ms with a database connection. How many run at the same time, and how many connections are needed on average?
5. Change `curve.py` so that the work always takes exactly 10 ms. What changes at 90 per second?
6. Extend `curve.py` to several workers. Compare one that needs 10 ms with two that need 20 ms each, at 90 per second.

**Troubleshoot**

7. You double the number of servers, and the throughput falls. Name two explanations.
8. Every hour, on the hour, the database is at 100 % for ten seconds. In between, there is silence. What are you looking for?
9. After a breakdown, the service comes up, and dies again within seconds. This goes on for an hour. Why, and how do you get out of it?

**Design**

10. A customer may make 100 requests per minute. There are 5 copies of your service. How do you count?
11. A page shows the number of free seats, and has 20,000 visitors in the minute when sales begin. What do you cache, and what not?
12. The boss wants to know "how many users the system can take". Which three questions do you ask back?

<details>
<summary>Solutions</summary>

1. At the same time = per second × duration. 3 mails per hour, 20 minutes each: 1 is always being worked on.
2. Closed: the next one begins after the answer, so the tester waits along. Open: requests come at a fixed rate, as real guests do.
3. The waiting time grows with 1 / (1 - load). And one may fail.
4. 120 × 0.08 = 9.6. 120 × 0.02 = 2.4 connections on average. With room for bursts, 5 or 6.
5. Replace `dice.expovariate(1 / work)` with `work`. The time at 90 falls to about 55 ms, roughly half. Even work makes queues shorter. That is why one keeps long and short jobs apart.
6. ```python title="two_slow.py"
   import heapq
   import random


   def simulate(per_second, work, workers, count=200_000):
       dice, now, total = random.Random(1), 0.0, 0.0
       free = [0.0] * workers
       for _ in range(count):
           now += dice.expovariate(per_second)
           end = max(now, heapq.heappop(free)) + dice.expovariate(1 / work)
           heapq.heappush(free, end)
           total += end - now
       return total / count * 1000


   for load in (10, 90):
       print(load, f"one quick: {simulate(load, 0.010, 1):.0f} ms, two slow: {simulate(load, 0.020, 2):.0f} ms")
   ```

   ```text
   10 one quick: 11 ms, two slow: 20 ms
   90 one quick: 99 ms, two slow: 104 ms
   ```

   At low load, the quick one is twice as good. At high load, there is hardly a difference any more: then, waiting dominates.
7. All of them wait for the same thing (one row, one lock), and get in each other's way. Or the number of connections to the database has doubled.
8. Entries that all run out on the hour, or a cron job on many machines. Scatter it.
9. The cache is empty, and everybody presses "reload" or tries again. The load is higher than before the breakdown. Let only a part in (limit), fill the cache first, then open step by step.
10. Exactly: one common counter, for example in Redis, costs a trip per request. Approximately: 20 per minute in each copy. Usually enough, if the load is spread evenly.
11. The page, pictures and the plan of the hall: yes, for minutes. The number of free seats: one second old is fine for showing. The booking itself: never from a cache, with a transaction.
12. What does a user do per minute? How slow may it be? What should happen above the limit? And, additionally: at which time of day?

</details>

## Break-fix scenario

Time limit: 20 minutes. In the lab directory is `broken.py`: a menu cache, 50 requests at the same time, and a database that counts how often it is asked. The clock is simulated.

```bash norun
python3 broken.py
```

**What Lena reports:** "The cache makes everything worse. The database is asked 50 times at the start, and again and again for a dish that does not exist."

The right output:

```text title="Example run"
50 requests for tea: database asked 1 times
20 requests for unicorn: database asked 1 times
an hour later: database asked 1 times
```

<details>
<summary>Solution</summary>

1. Between looking and storing, there is an `await`. All 50 find nothing, and all ask. Store the **task** instead of the result, before the first `await`. Then everybody waits for the same one.
2. `None` means both "not in the cache" and "the dish does not exist". So `unicorn` is never remembered. Distinguish by whether the **key** is there.

```python norun
async def get(name):
    if name not in cache or cache[name][1] <= now:
        cache[name] = asyncio.create_task(database(name)), now + 60
    return await cache[name][0]
```

For production, two more things are missing:

- If the task fails, it must be taken out of the cache. Otherwise, everybody gets the old error for 60 seconds.
- **One guest who gives up must not take the question away from all the others.** Whoever waits directly for a task, and is cancelled, for example by a time limit, cancels the task as well. Then all others who are waiting for it get a `CancelledError`, too. [`asyncio.shield`](/programming/python/30-asyncio/) protects it: `return await asyncio.shield(cache[name][0])`. Now only the waiting is cancelled, and the task goes on.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? 50 requests per second, 200 ms each. How many are running at the same time on average?
= 10
! 50 × 0.2, Little's law.

? What happens when the load goes from 50 % to 90 %?
- The time per request nearly doubles
+ The time per request becomes about five times as long
- Nothing, there is still room
! 1 / (1 - 0.5) = 2, 1 / (1 - 0.9) = 10.

? Why does a closed load test lie when the server stands still?
- It sends too many requests
+ It waits as well, and does not send the requests that would have come
- It measures the wrong server
! The mistake is called coordinated omission.

? Latency rises, no CPU is above 30 %. What is likely?
- The servers are too weak
+ Requests are waiting for a pool, a lock or another service
- The network cable is too long
! More servers would not help here.

? The hit ratio of a cache falls from 99 % to 98 %. What does the database notice?
- One percent more load
+ Twice the load
- Nothing
! 20 instead of 10 of 1000 come through.

? What does "single flight" prevent in a cache?
- Old values
+ That many ask the database at the same time for the same missing value
- That the cache becomes too large
! One loads, the others wait for its result.

? A database with 8 cores is slow, with 400 active connections. What helps most likely?
- 800 connections
+ Far fewer connections
- A longer time limit
! It can calculate 8 at the same time. The rest is switching.

? Which status code tells a client that it is asking too often?
= 429
! With `Retry-After`. For general overload: 503.

? Why is an endless queue bad under permanent overload?
- It needs a lot of memory, nothing else
+ The workers serve guests who have long gone
- Queues are generally bad
! At the end, everything is busy, and nobody is satisfied.

? 5 % of the work can only be done one at a time. What is the highest factor that any number of workers can bring?
= 20
! 1 / 0.05, Amdahl's law.
```

## Common mistakes

- **Testing on the laptop,** with server, database and tester together. That measures the laptop.
- **"We need a cache"** as the first reaction. The first is: why is it slow? An index is always up to date.
- **Repetitions without a limit under load.** From 600 requests, it becomes 1,800. See the [breaker](/programming/python/41-failure/).
- **Scaling automatically by CPU,** when the CPU is not the narrow part. Then nothing happens, or it makes the pressure on the database worse.

## In production

- **Write the limit down:** "holds 190 per second and server, measured in this version, the narrowest part is ...". And measure again after large changes.
- **Watch the distance to the limit,** not the load alone. An alarm at 70 % gives you weeks, one at 100 % minutes.
- **Decide in advance what is switched off first.** Recommendations, statistics, pictures. Ordering last. The [switches](/programming/python/45-changes/) are made for this.
- **Practise the moment above the limit.** The most valuable minute of a load test is the one after it has broken: does it recover by itself?

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/43-load-balancer/) | The load balancer there contains a limit, health checks and distribution. `golang.org/x/sync/singleflight` does what `Future` does here. The load generators `vegeta` and `k6` are written in Go |
| [Rust](/programming/rust/33-async-in-depth/) | `tower` has limits, time limits and load shedding as layers that one stacks. `oha` is a load generator |
| [Java](/programming/deploying/05-java-applications/) | `Caffeine` is the standard for caches, `HikariCP` for pools. The documentation of the latter has the best text on the size of a pool |
| [Algorithms](/programming/dsa/) | An LRU cache is a favourite question in interviews: a dictionary plus a linked list |

## Oral questions

1. *Everything becomes slow at 80 % load, although there is room. Why?* Strong answer: random arrival, queue, curve, 60 to 70 % as a plan. ([See the curve](#see-the-curve))
2. *How do you run a load test?* Strong answer: open, separate machine, real data, in steps, watch, beyond the limit, permission. ([A load test, and how it lies](#a-load-test-and-how-it-lies))
3. *Latency is high, CPU is low. What now?* Strong answer: waiting, pool, lock, other services, trace, Little. ([Find the narrowest part](#find-the-narrowest-part))
4. *What can go wrong with a cache?* Strong answer: age, stampede, hit ratio, restart, size, missing values. ([Caches](#caches))
5. *What should a service do when too much is coming in?* Strong answer: short queue, refuse quickly, limit per customer, switch off the unimportant, recover. ([Turn away in time](#turn-away-in-time))

## Cheat sheet

| Word | Rule |
| --- | --- |
| Little | at once = per second × duration |
| Queue | time ≈ work / (1 - load) |
| Amdahl | at most 1 / (part that runs alone) |
| Planning | 60 to 70 % load, plus one that may fail |
| Open load | Fixed rate, measured from the planned start |
| Pool | Start small: cores × 2 + disks, for all together |
| Cache | Expiry date with jitter, size, single flight, "does not exist" |
| Token bucket | `rate` on average, `burst` at once, `429` with `Retry-After` |
| Load shedding | Full: `503` at once |
| Tools | `k6`, `vegeta`, `wrk2`, `oha`, `locust` (Python) |

## Primary sources

- [Google SRE Book: handling overload](https://sre.google/sre-book/handling-overload/) and [cascading failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [HikariCP: about pool sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing)
- [wrk2, with an explanation of coordinated omission](https://github.com/giltene/wrk2)
- [AWS Builders' Library: using load shedding to avoid overload](https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/)
- [locust: load tests in Python](https://docs.locust.io/)

```next
That was the last lesson. You can build a program, take it apart, rebuild it while it is running, watch it, and say when it will break. Few people who program can do all of that.
The festival went well, by the way. At 14:10, the ferry, the train and two buses arrived at the same time. The queue was six metres long, and it moved. Now it is your turn, with seven programs that somebody really needs. The first one begins with a file that nobody has ever opened.
/programming/python/49-project-log-report/ | Project: log report
```
