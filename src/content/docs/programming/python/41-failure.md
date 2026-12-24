---
title: Living with failure
description: The bank does not answer, and the café keeps running. Time budgets, polite retries, circuit breakers, bulkheads, half-finished payments, and tests that break things on purpose.
sidebar:
  label: Living with failure
  order: 41
---

*Tested with Python 3.14.6 on Linux. Time: about 100 minutes with the lab.*

```story
Saturday, 12:40. The bank does not say "no". It does not say anything.
At the harbour branch, the first till sends a payment, and waits. The second one, too. The third, the fourth. The queue is out on the street now. Behind the counter stand four people with nothing to do.
The bitter part: nine of the ten guests want to pay in cash.
"Why can I not take cash if the *bank* is broken?" asks Lena.
Sam looks at the code. There is no reason. It just waits. For how long? Sam searches for the number. There is none.
```

```guess
? Ten services each work 99.9 percent of the time. Your program needs all ten for each order. How often does it work?
- 99.9 percent of the time
+ About 99 percent of the time
- 100 percent, the failures cancel each other out
! 0.999 multiplied by itself ten times is 0.990. This is 7 hours without orders each month, although each single part only fails for 43 minutes. Whoever needs many parts must be able to live with the failure of some.
```

## The basics first

### Three ways of failing

```cards
no | It says no | An error, at once. The friendliest way: you know where you stand
clock | It is slow | The answer comes, but after 40 seconds. The most dangerous way: it blocks everything
question | It says nothing | Did it arrive? Was it done? You do not know, and will never find out by waiting
```

Beginners prepare for the first way. The big failures come from the second and third. An error costs a millisecond. Waiting costs a till, a thread, a connection, and in the end all of them.

### How a slow bank stops the cash

A small model: four tills, that is four threads. Each guest needs one. Every fifth pays by card, and the bank does not answer:

```python title="tills.py"
import sys
import time
from concurrent.futures import ThreadPoolExecutor

LIMIT = float(sys.argv[1])


def bank():
    """The bank hangs. After LIMIT seconds, we give up."""
    time.sleep(min(LIMIT, 2))
    raise TimeoutError


def serve(number):
    try:
        if number % 5 == 0:
            bank()
        return "served"
    except TimeoutError:
        return "please pay in cash"


start = time.perf_counter()
with ThreadPoolExecutor(4) as tills:
    results = list(tills.map(serve, range(40)))
print(f"limit {LIMIT} s: {time.perf_counter() - start:.1f} seconds for 40 guests,", results.count("served"), "without the bank")
```

```bash
python3 tills.py 99
python3 tills.py 0.1
```

```text title="Example run"
limit 99.0 s: 4.0 seconds for 40 guests, 32 without the bank
limit 0.1 s: 0.2 seconds for 40 guests, 32 without the bank
```

(The bank of our model answers never. So that you do not have to wait for 99 seconds, the program calculates with at most 2.)

In the first run, 32 guests who do not need the bank at all are waiting for it. In the second, there is one number more: a **timeout**. The bank is just as broken, and the café works.

This is the first rule, and the most important one: **every call to the outside has a time limit.** Not because it is polite, but because without it, the failure of the other one becomes your own.

### And then? Plan B

After the timeout comes the more interesting question: what does the guest get now? There are only four answers:

| Answer | Example |
| --- | --- |
| **Leave it out** | No recommendation "guests also bought" today |
| **Use something old** | The price list from ten minutes ago |
| **Do it later** | The mail goes into a queue |
| **Say no, quickly** | "Card payment does not work at the moment. Cash?" |

Which one is right is not decided by the programmer, but by Mira. It is a question about the café. So ask it **before** Saturday.

```scene
title Three nets, one below the other
o cafe 0,0.6 "order" "must succeed"
t clock 34,0.6 "timeout" "0.5 s"
b shield 67,0.6 "breaker" "stop asking"
k db 100,0.6 "bank" "silent"
c yes 34,1.8 "plan B" "cash"
step The till asks the bank, but gives it only half a second. | o>t>b>k "pay" blue | hi t
step No answer. The timeout frees the till, and plan B takes over. | t>c "too late" orange; c>o "cash?" green | hi c
step After five failures, the breaker jumps out. From now on, nobody waits even half a second. | b>t "open" red | hi b
step After 30 seconds, it lets a single call through as a test. | b>k "are you back?" blue | hi k
step The bank answers. The breaker closes, and everything is as before. | k>b>t>o "paid" green | hi b
```

:::tip[First visit?]
Take away: a timeout for everything, and a plan B for everything that is not absolutely necessary. This covers most of it. The rest of the page is for systems with several parts of your own.
:::

## Why this matters

Large failures rarely have a large cause. Mostly, they go like this: a small part becomes slow. All others wait for it, and use up their threads. The users press "reload". Now three times as many requests come. The part, which was just about to recover, collapses. This is called a **cascading failure**, and it often continues after the original cause has long been repaired.

You cannot prevent parts from failing. You can only decide what happens **then**. This is the difference between "the recommendations are missing" and "the shop is down".

## Objectives

After this page you can:

- give each call a time limit, and hand on a time budget through several layers
- explain when retrying helps, and when it makes everything worse
- build a circuit breaker and a bulkhead, and choose their numbers
- get along with "I do not know whether it happened"
- test failures on purpose

## Prerequisites

- [HTTP and APIs](/programming/python/25-http-and-apis/), with retries and the idempotency key
- [Threads](/programming/python/28-threads/), [Web services](/programming/python/36-web-services/)
- [Designing a larger program](/programming/python/40-larger-programs/): the bank as a plug

## Mental model

```mermaid
flowchart LR
  A["must<br/>take the order"] --> R["result for the guest"]
  B["should<br/>current prices"] -.->|"else: old ones"| R
  C["can<br/>recommendations"] -.->|"else: leave out"| R
  A --> Q[("queue")] --> D["later<br/>mail, statistics"]
```

Sort everything that your program calls into these four boxes. **Only what is in "must" may bring you down.** Usually, it is less than you think.

## In depth

### What is a good time limit?

Not "30 seconds, to be on the safe side". Look at how long the other one really needs. If 99 of 100 calls are finished after 200 milliseconds (this value is called **p99**), then 400 to 600 milliseconds are a good limit. Whoever is not back after that is most probably not coming back.

If you have several calls one after the other, single limits are not enough. Three calls with 2 seconds each are 6 seconds, but the guest is gone after 3. So you hand on a **budget**, a fixed time at which everything must be over:

```python title="budget.py"
import time


class Deadline:
    """A fixed end for several steps together."""

    def __init__(self, seconds, clock=time.monotonic):
        self.clock = clock
        self.end = clock() + seconds

    def left(self, at_most=float("inf")):
        """Return the seconds that a step may take, or raise TimeoutError."""
        rest = self.end - self.clock()
        if rest <= 0:
            raise TimeoutError("the time budget is used up")
        return min(rest, at_most)


def step(name, needs, limit):
    print(f"{name:<8} may take {limit:.1f} s", end=" ")
    time.sleep(min(needs, limit))
    print("ok" if needs <= limit else "too slow")


budget = Deadline(1.0)
for name, needs in [("prices", 0.3), ("stock", 0.5), ("bank", 0.6), ("mail", 0.1)]:
    try:
        step(name, needs, budget.left(at_most=0.8))
    except TimeoutError as error:
        print(name, "not started:", error)
```

```text title="Example run"
prices   may take 0.8 s ok
stock    may take 0.7 s ok
bank     may take 0.2 s too slow
mail not started: the time budget is used up
```

- **`time.monotonic`**, not `time.time`. The normal clock can be put forward or back. The monotonic one only ever goes forward. But its number only has a meaning on this one computer, since it counts from some moment such as the start of the machine. Never send it to another server. Send the seconds that are **left**.
- **`mail` is not even started.** Working for somebody who has already left is the most useless work in an overloaded system.
- Between services, the rest travels in a header. gRPC, a tool with which services call each other's functions over the network, does this by itself. In Go, it is built into every call, as [`context`](/programming/go/23-context/).

### When retrying kills

[In HTTP and APIs](/programming/python/25-http-and-apis/#try-again-but-politely), you learned to repeat politely. It helps against a **short, rare** disturbance. Against **overload**, it is poison. A model: a server manages 100 requests per second. 80 come. In second 5, there is a hiccup: for 3 seconds, it manages only 20.

```python title="storm.py"
import collections


def simulate(retries):
    """Return the successful requests for each of 30 seconds."""
    waiting = collections.deque()
    good = []
    for second in range(30):
        waiting.extend([(second, retries)] * 80)
        capacity = 20 if 5 <= second < 8 else 100
        done = 0
        for _ in range(min(capacity, len(waiting))):
            started, left = waiting.popleft()
            if second - started <= 1:
                done += 1
            elif left:
                waiting.append((second, left - 1))
        good.append(done)
    return good


for retries in (0, 3):
    print(f"{retries} retries:", *simulate(retries))
```

```text
0 retries: 80 80 80 80 80 20 20 0 0 20 40 60 80 100 100 100 100 80 80 80 80 80 80 80 80 80 80 80 80 80
3 retries: 80 80 80 80 80 20 20 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0
```

How the model works: `waiting` is the queue of the server. Each entry says when the request was started, and how many attempts it still has. In each second, 80 new ones join at the end. Then the server takes as many as it manages from the front. If a request is at most one second old, it counts as good. If it is older, the client has given up in the meantime, and, if it has attempts left, it stands at the end of the queue again as a new request.

The same as a picture, without repeating and with:

```bars
title Good answers per second
Second 3, no retries | 80 | 80 | green
Second 3, 3 retries | 80 | 80 | green
Second 13, no retries | 100 | 100 | green
Second 13, 3 retries | 1 | 0 | red
Second 29, no retries | 80 | 80 | green
Second 29, 3 retries | 1 | 0 | red
```

Each request that is older than one second is worthless, because the client has given up. But the server does not know this, and works on it all the same. Without repeating, the system needs a while until the old ones are gone, and is healthy again. With three repetitions, the queue consists of old requests forever. The hiccup lasted 3 seconds, and the failure never ends, although the server is fully intact.

This state is called **metastable**: the overload keeps itself alive. Remedies:

1. **A retry budget:** at most 10 percent of all requests may be repetitions. In normal times, you do not notice it. In the storm, it prevents the storm.
2. **Only one layer repeats.**
3. **Short queues.** Whoever does not fit in gets a 503 at once. An old request is worth nothing.
4. **Newest first** under overload. It sounds unfair, but the oldest ones have already left.

### The breaker

If the bank has failed 20 times in a row, the 21st attempt is not worth half a second of a till. A **circuit breaker** works like the one in your fuse box:

```mermaid
stateDiagram-v2
  [*] --> closed
  closed --> open: 5 failures in a row
  open --> half_open: after 30 seconds
  half_open --> closed: test call succeeds
  half_open --> open: test call fails
```

```python title="breaker.py"
import threading
import time


class BreakerOpen(Exception):
    """The call was not even tried."""


class Breaker:
    def __init__(self, failures=5, pause=30.0, clock=time.monotonic):
        self.failures, self.pause, self.clock = failures, pause, clock
        self.count = 0
        self.opened_at = None
        self.testing = False
        self.lock = threading.Lock()

    def call(self, function, *arguments):
        with self.lock:
            if self.opened_at is not None:
                if self.testing or self.clock() - self.opened_at < self.pause:
                    raise BreakerOpen
                self.testing = True
        try:
            result = function(*arguments)
        except Exception:
            with self.lock:
                self.count += 1
                if self.testing or self.count >= self.failures:
                    self.opened_at = self.clock()
                self.testing = False
            raise
        with self.lock:
            self.count, self.opened_at, self.testing = 0, None, False
        return result


now = 0.0
breaker = Breaker(failures=3, pause=30, clock=lambda: now)


def bank():
    if now < 50:
        raise TimeoutError
    return "paid"


for now in (0, 1, 2, 3, 20, 33, 40, 64, 65):
    try:
        print(f"{now:>3} s:", breaker.call(bank))
    except (TimeoutError, BreakerOpen) as error:
        print(f"{now:>3} s:", type(error).__name__)
```

```text
  0 s: TimeoutError
  1 s: TimeoutError
  2 s: TimeoutError
  3 s: BreakerOpen
 20 s: BreakerOpen
 33 s: TimeoutError
 40 s: BreakerOpen
 64 s: paid
 65 s: paid
```

The clock is a trick for trying things out. `clock=lambda: now` hands in a function that returns our variable `now`, and the loop `for now in (0, 1, ...)` sets it. So 65 seconds pass in an instant.

Read the output line by line: three real failures. At 3 and 20 seconds, the bank is not even asked. At 33, one test call, which fails, so another 30 seconds. At 64, the test succeeds, and everything is normal.

Four details in which home-made breakers are often wrong:

- **The function runs without the lock.** Otherwise only one till could pay at a time.
- **Only one test call at a time.** Otherwise, after 30 seconds, all waiting ones fall upon the patient together.
- **Not every error counts.** A 404 or "card expired" is a healthy answer. Only timeouts, broken connections and 5xx say something about the state of the other side. The short version above is careless here: `except Exception` counts everything.
- **Late answers.** A call that began *before* the breaker opened may come back afterwards. It must not close the breaker, and must not pass for the test call. The short version forgets this as well. In the lab, you close both gaps.

And one breaker **per counterpart**. If payment and prices share one, the prices are gone when the bank is down. If your service runs in five copies, each copy has its own breaker in memory. That is fine: each one notices by itself after a few calls, and nothing has to be shared.

### The bulkhead

A ship has walls inside, so that a leak only fills one chamber. In a program: the bank may occupy **at most two** of the four tills.

```python title="bulkhead.py"
import threading
import time
from concurrent.futures import ThreadPoolExecutor

bank_places = threading.BoundedSemaphore(2)


def pay_by_card():
    if not bank_places.acquire(blocking=False):
        return "full"
    try:
        time.sleep(0.5)
        return "timeout"
    finally:
        bank_places.release()


def serve(number):
    return pay_by_card() if number % 2 else "cash"


start = time.perf_counter()
with ThreadPoolExecutor(4) as tills:
    results = list(tills.map(serve, range(40)))
print({kind: results.count(kind) for kind in ("cash", "timeout", "full")}, f"{time.perf_counter() - start:.1f} s")
```

```text title="Example run"
{'cash': 20, 'timeout': 2, 'full': 18} 0.5 s
```

A [semaphore](/programming/python/28-threads/) counts free places. `blocking=False` means: do not wait, say at once whether there is one. All 20 cash guests are served. Two tills hang for half a second, the other two do all the rest, and whoever finds the bank "full" hears it at once.

A pool of its own per counterpart does the same: a small pool for the bank, another one for the rest. The connection pool of your [database](/programming/python/27-databases/) is a bulkhead, too.

### "I do not know whether it happened"

The timeout for a payment tells you: *you* have stopped waiting. It says **nothing** about whether the bank has booked the money. There are three possibilities, and they look exactly the same to you:

```text
1.  you ---- X      bank      The request was lost.       Not paid.
2.  you ----------> bank      The bank crashed.           Perhaps paid.
3.  you <---- X --- bank      The answer was lost.        Paid!
```

No program in the world can tell them apart by waiting. What helps is a sequence that can be continued **after each possible point of failure**:

```python title="payment.py"
import sqlite3


class Bank:
    """A bank that knows its payments by our number. It loses its first answer."""

    def __init__(self):
        self.booked, self.lose = {}, True

    def pay(self, key, cents):
        self.booked.setdefault(key, cents)
        if self.lose:
            self.lose = False
            raise TimeoutError
        return "ok"


db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE payments (id TEXT PRIMARY KEY, cents INTEGER, state TEXT)")
bank = Bank()


def start(id, cents):
    with db:
        db.execute("INSERT INTO payments VALUES (?, ?, 'pending')", (id, cents))
    finish(id, cents)


def finish(id, cents):
    try:
        bank.pay(id, cents)
    except TimeoutError:
        print(id, "unknown, will be clarified later")
        return
    with db:
        db.execute("UPDATE payments SET state = 'paid' WHERE id = ?", (id,))
    print(id, "paid")


def clarify():
    for id, cents in db.execute("SELECT id, cents FROM payments WHERE state = 'pending'").fetchall():
        finish(id, cents)


start("order-17", 890)
clarify()
print("booked at the bank:", bank.booked)
```

```text
order-17 unknown, will be clarified later
order-17 paid
booked at the bank: {'order-17': 890}
```

1. **First write down what you intend to do,** with a number, state `pending`. If the program crashes now, the intention is still there.
2. **Then do it,** with this number as the [idempotency key](/programming/python/25-http-and-apis/#never-order-twice).
3. **Then write down that it is done.**
4. A second program looks regularly for what has been `pending` for too long, and **repeats it with the same number**. If the bank had already booked it, nothing happens twice.

"Pending" is not a mistake in the design, but the honest state. Show it to the guest as well: "Your payment is being checked."

**And if step 3 of 5 fails for good?** The table is booked, the cake is ordered, the card is refused. There is no transaction across several services. So each step needs a **counter-step**: cancel the cake, release the table. In reverse order. This is called a *saga*. The counter-steps must be repeatable, too, since they can fail as well.

### Protect yourself, too

You are also the bank for somebody. When too much comes, a service without limits becomes slower for all, until nobody gets anything any more. So **refuse early**:

- A limit for requests at the same time, and beyond this at once 503. `uvicorn --limit-concurrency 200` does it, but without the header `Retry-After`. If you want to tell the clients when to come back, write a [middleware](/programming/python/36-web-services/) with a semaphore, or let the load balancer do it.
- Throw away the unimportant things first: the report for the office before the order of the guest.
- A limit per client, so that a single one with a mistake in a loop does not harm all the others.

### Break it on purpose

What you have never seen failing, you do not know. In a test, you put an adapter in between that has bad days:

```python title="flaky.py"
import random


class Flaky:
    """Wrap an object, and let some of its calls fail."""

    def __init__(self, real, rate, seed=0):
        self.real, self.rate, self.dice = real, rate, random.Random(seed)

    def __getattr__(self, name):
        method = getattr(self.real, name)

        def call(*arguments):
            fate = self.dice.random()
            if fate < self.rate / 2:
                raise TimeoutError("lost on the way there")
            result = method(*arguments)
            if fate < self.rate:
                raise TimeoutError("lost on the way back")
            return result

        return call


class Bank:
    def __init__(self):
        self.booked = {}

    def pay(self, key, cents):
        self.booked[key] = cents


bank = Bank()
shaky = Flaky(bank, rate=0.5)
for number in range(1000):
    while True:
        try:
            shaky.pay(f"order-{number}", 100)
            break
        except TimeoutError:
            pass
print("payments:", len(bank.booked), "cents:", sum(bank.booked.values()))
```

```text
payments: 1000 cents: 100000
```

`__getattr__` is called by Python for every name that an object does not have. So `Flaky` fits around any object.

Half of all calls fail, in both directions, and at the end there are exactly 1,000 payments. `seed` makes chance repeatable: if the test is red once, it will be red again. "Lost on the way **back**" is the case that nearly everybody forgets to test.

In larger systems, this is called **chaos engineering**: a tool switches off real servers, first in the test environment, later also in production, during working hours, with an announcement. Not in order to break something, but to find out whether the plan B really exists.

```fact
Netflix let a monkey loose in its data centre.
The program was called Chaos Monkey, and randomly switched off servers in production, during working hours, on purpose. The idea behind it: if a server will fail at some time anyway, then better on a Tuesday at eleven, when everybody is awake. After a few months, nobody noticed any more when one was missing. That was exactly the goal.
```

## Worked example

**Problem:** Mira's question after the Saturday: "What does each part cost us if it fails?" Sam and Lena sit down with a list:

| Call | Box | Limit | If it fails |
| --- | --- | --- | --- |
| Store the order (own database) | must | 1 s | Error message, the order does not exist |
| Bank | should | 0.8 s, breaker | Offer cash. For an unknown result: `pending`, clarify every minute |
| Prices from the centre | should | 0.3 s | The last known ones, at most one day old |
| Points for regular guests | can | 0.2 s | Leave out, and add at night |
| Mail with the receipt | later | none | Queue, for up to 24 hours |

**What they noticed while doing this:**

1. The mail was sent **before** the order was stored. So there were receipts for orders that did not exist.
2. Three of the five calls were in "must" only because nobody had thought about it.
3. For "prices at most one day old", they need a warning: old prices are good for an hour, but nobody may fail to notice it for a week. **A plan B without an alarm becomes the normal state.**

**The test:** next Tuesday at 10, Lena pulls out the cable to the bank. For the first time, on purpose. It takes 40 seconds until somebody finds the button for cash. They make it larger.

## Demo lab

Files are in
[`labs/programming/python/41-failure`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/41-failure).

Write `resilience.py`, your own small toolbox. All times come from a `clock` that is handed in, and all pauses go through `sleep`. So the check runs in a fraction of a second.

1. `Deadline(seconds, clock=time.monotonic)` with `left(at_most=inf)`, as above.
2. `retry(function, *, attempts, base, deadline, sleep=time.sleep, dice=random.random)`: calls `function()`. After a `TimeoutError` or `ConnectionError`, it waits for `dice() * base * 2 ** number` seconds (`number` is 0 after the first failure), and tries again. After the last attempt, it raises the last error. **It does not wait if the pause would go beyond the deadline**: then it raises the error at once. All other errors go through immediately.
3. `Breaker(failures, pause, clock=time.monotonic)` with `call(function, *arguments)`, and the exception `BreakerOpen`. Only `TimeoutError` and `ConnectionError` count as failures. Every other exception shows that the other side is alive, so it counts like a success, and is passed on. Only one test call at a time, and the function runs without the lock. If a call began before the breaker opened, and ends after that, its result changes nothing.
4. `Bulkhead(places)` with `call(function, *arguments)`, and the exception `Full`. It never waits, and always gives the place back.
5. `with_fallback(function, fallback, on_failure)`: returns `function()`. If it raises `TimeoutError`, `ConnectionError`, `BreakerOpen` or `Full`, it calls `on_failure(error)`, and returns `fallback()`.
6. `python3 check.py ~/python/resilience.py`. Expected: `11 of 11 correct`.

<details>
<summary>Solution</summary>

```python title="resilience.py" norun
"""Tools for a world in which things fail."""

import random
import threading
import time

FAILURES = (TimeoutError, ConnectionError)


class BreakerOpen(Exception):
    """The breaker is open, and the call was not tried."""


class Full(Exception):
    """All places are taken, and the call was not tried."""


class Deadline:
    def __init__(self, seconds, clock=time.monotonic):
        self.clock = clock
        self.end = clock() + seconds

    def left(self, at_most=float("inf")):
        rest = self.end - self.clock()
        if rest <= 0:
            raise TimeoutError("the time budget is used up")
        return min(rest, at_most)


def retry(function, *, attempts, base, deadline, sleep=time.sleep, dice=random.random):
    for number in range(attempts):
        try:
            return function()
        except FAILURES:
            if number == attempts - 1:
                raise
            pause = dice() * base * 2**number
            if pause >= deadline.end - deadline.clock():
                raise
        sleep(pause)


class Breaker:
    def __init__(self, failures, pause, clock=time.monotonic):
        self.failures, self.pause, self.clock = failures, pause, clock
        self.count = 0
        self.opened_at = None
        self.testing = False
        self.lock = threading.Lock()

    def call(self, function, *arguments):
        test = False
        with self.lock:
            if self.opened_at is not None:
                if self.testing or self.clock() - self.opened_at < self.pause:
                    raise BreakerOpen
                self.testing = test = True
        try:
            result = function(*arguments)
        except FAILURES:
            self._finished(test, good=False)
            raise
        except BaseException:
            self._finished(test, good=True)
            raise
        self._finished(test, good=True)
        return result

    def _finished(self, test, good):
        with self.lock:
            if self.opened_at is not None and not test:
                return  # began before the breaker opened: too late to say anything
            if test:
                self.testing = False
            if good:
                self.count, self.opened_at = 0, None
            else:
                self.count += 1
                if test or self.count >= self.failures:
                    self.opened_at = self.clock()


class Bulkhead:
    def __init__(self, places):
        self.places = threading.BoundedSemaphore(places)

    def call(self, function, *arguments):
        if not self.places.acquire(blocking=False):
            raise Full
        try:
            return function(*arguments)
        finally:
            self.places.release()


def with_fallback(function, fallback, on_failure):
    try:
        return function()
    except (*FAILURES, BreakerOpen, Full) as error:
        on_failure(error)
        return fallback()
```

`sleep(pause)` stands outside of the `except`, so the old error is no longer held while sleeping.

`test` is a local variable, so each call knows about itself whether it is the test call. `self.testing` is common to all, and says whether one is on its way.

**In which order does one put them together?** From the outside to the inside: fallback, bulkhead, breaker, retry, timeout, call. If the retry is *inside* the breaker, three quick attempts count as one failure. If it is outside, an open breaker is asked again and again. The bulkhead stands *outside* of the breaker, because `Full` says nothing about the bank: inside, our breaker would take it for a healthy answer, and set its counter back to zero.

</details>

## Exercises

**Recall**

1. Why is a slow counterpart more dangerous than one that is switched off?
2. What do the three states of a breaker mean?
3. Name the four possible answers to "what now?" after a failure.

**Apply**

4. Calculate: a page needs 5 services with 99.5 percent each. How often does it work, if all of them are "must"? And if only two are?
5. In `storm.py`, build in a retry budget: at most 8 repetitions per second in total. Does the system recover?
6. In `tills.py`, put a `Breaker` in front of `bank`. How long do the 40 guests take with a limit of 0.5 seconds?

**Troubleshoot**

7. A service has a timeout of 5 seconds for the database, and its own clients have one of 3 seconds. What happens under load?
8. After a failure of ten minutes, everything is intact again, but the service remains at 100 percent CPU, and nearly all answers are errors. What is this called, and how do you get out of it?
9. On the statement of a guest, the same payment appears twice. The log says: `timeout`, `retry`, `ok`. Which line of code are you looking for?

**Design**

10. The guest cancels a trip: flight, hotel and rental car have been booked at three foreign services. Design the sequence.
11. "If the cache fails, we simply ask the database." Why is this plan B dangerous?
12. How would you introduce failure tests in a team that is afraid of them?

<details>
<summary>Solutions</summary>

1. It occupies threads, connections and memory of all who wait for it. An error frees them at once.
2. Closed: everything goes through. Open: nothing goes through. Half open: one test call decides.
3. Leave it out, use something old, do it later, say no quickly.
4. 0.995⁵ = 97.5 percent. With two: 0.995² = 99.0 percent.
5. ```python title="storm_budget.py"
   import collections


   def simulate(retries, budget):
       waiting, good = collections.deque(), []
       for second in range(30):
           waiting.extend([(second, retries)] * 80)
           capacity = 20 if 5 <= second < 8 else 100
           done, repeated = 0, 0
           for _ in range(min(capacity, len(waiting))):
               started, left = waiting.popleft()
               if second - started <= 1:
                   done += 1
               elif left and repeated < budget:
                   repeated += 1
                   waiting.append((second, left - 1))
           good.append(done)
       return good


   print(*simulate(3, 8))
   ```

   ```text
   80 80 80 80 80 20 20 0 0 12 24 36 48 60 72 84 96 100 100 100 96 80 80 80 80 80 80 80 80 80
   ```

   It recovers, only somewhat later than without repetitions. The budget must be smaller than the reserve of the server, here 20 per second.
6. Put the classes `BreakerOpen` and `Breaker` from above into the file, and change `serve`. Both errors now lead to the same plan B:

   ```python norun
   breaker = Breaker(3, 30)


   def serve(number):
       try:
           if number % 5 == 0:
               breaker.call(bank)
           return "served"
       except (TimeoutError, BreakerOpen):
           return "please pay in cash"
   ```

   With 40 guests, you hardly see a difference: about 1 second both times. The first four card guests begin at the same time, before anybody knows anything. The till that is free first already takes the next card guest while the third failure has not been counted yet. After that, everything goes at once. Now try `range(200)`: **5 seconds** without the breaker, and still **1 second** with it. The failure no longer grows with the number of guests.
7. The client gives up after 3 seconds, and repeats. The service works on for another 2 seconds for nobody. Limits must become **shorter** from the outside to the inside.
8. Metastable: the repetitions keep up the overload. Let less in: block part of the requests, empty the queues, then slowly open again.
9. The one in which the key is created. It is inside the loop, so each attempt has a new one.
10. Write down the cancellation as `pending`, with a state for each of the three. Cancel each one with its own key, as often as necessary. If one refuses for good, a person must look at it. Only when all three are through: "cancelled".
11. The cache was there because the database could not stand the load. It falls over next. Limit how many may go through, and serve old values.
12. Begin small: a test with `Flaky`. Then in the test environment, announced, with a stop button. Write down before what you expect. Celebrate every surprise, since you have found it on a Tuesday morning.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`, a breaker by Sam, with a simulation:

```python title="broken.py" norun
class Breaker:
    def __init__(self, failures, pause, clock):
        self.failures, self.pause, self.clock = failures, pause, clock
        self.count = 0
        self.opened_at = 0

    def call(self, function):
        if self.count >= self.failures:
            if self.clock() - self.opened_at < self.pause:
                return "not asked"
        try:
            result = function()
        except Exception as error:
            self.count += 1
            self.opened_at = self.clock()
            return type(error).__name__
        return result


now = 0


def bank():
    if now in (10, 20, 30):
        raise TimeoutError
    if now % 7 == 0:
        raise ValueError("this card has expired")
    return "paid"


breaker = Breaker(failures=3, pause=30, clock=lambda: now)
results = []
for now in range(1, 200):
    results.append(breaker.call(bank))
for kind in ("paid", "ValueError", "TimeoutError", "not asked"):
    print(f"{kind:<13}{results.count(kind)}")
```

**What Lena reports:** "The bank had three short hiccups, each ten seconds apart. In between, everything went well. Nevertheless, the till refused cards for half of the day."

The right output:

```text title="Example run"
paid         168
ValueError   28
TimeoutError 3
not asked    0
```

<details>
<summary>Solution</summary>

1. **`count` is never set back.** It should count failures *in a row*, but counts all since the start. After a success: `self.count = 0`. Without this, the breaker also never really closes again: each single later failure opens it at once for 30 seconds.
2. **An expired card is not a failure of the bank.** The bank has answered, and quickly. Only `TimeoutError` and `ConnectionError` count, and every other answer sets the counter back:

```python norun
        try:
            result = function()
        except (TimeoutError, ConnectionError) as error:
            self.count += 1
            self.opened_at = self.clock()
            return type(error).__name__
        except Exception as error:
            self.count = 0
            return type(error).__name__
        self.count = 0
        return result
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the first protection for every call to the outside?
- A second server
+ A time limit
- A retry
! Without it, the failure of the other one becomes your own.

? A payment ended with a timeout. What do you know?
- It was not booked
- It was booked
+ Nothing. Perhaps it was booked, perhaps not
! That is why it needs a number of its own, with which one can safely repeat.

? What does an open breaker do?
+ It refuses calls at once, without asking the other side
- It lets all calls through
- It repeats each call
! This way, nobody waits, and the other side can recover.

? When does repeating make everything worse?
- After a short break in the line
+ When the other side is overloaded
- When the request is a GET
! More requests come to somebody who already has too many.

? What does a bulkhead prevent?
+ That one slow counterpart occupies all threads
- That the program crashes
- That orders come in twice
! It limits how many places a single one may take.

? Which clock do you use for time limits? Type the function of the module `time`.
= monotonic
= time.monotonic
= monotonic()
= time.monotonic()
! It never jumps, not even when the time of the computer is corrected.

? Which answer counts as a failure for the breaker?
- 404, the article does not exist
- "Card expired"
+ No answer within the limit
! The first two show that the other side is alive.

? The outer service has a limit of 3 seconds. What should the inner one have?
+ Less than 3 seconds
- Exactly 3 seconds
- 30 seconds, to be on the safe side
! Otherwise it works for somebody who has long gone.

? What is a saga?
- A very long log file
+ A sequence of steps, each of which has a counter-step
- A kind of database
! It takes the place of a transaction where several services are involved.

? Old prices are shown because the centre does not answer. What is missing if nobody notices this for a week?
- A longer timeout
+ An alarm
- A second breaker
! A plan B without an alarm silently becomes the normal state.
```

## Common mistakes

- **`except Exception: pass`** as a plan B. It also hides typing mistakes in your own code. Catch only what really means "the other side has failed".
- **Repeating in each layer.** Three layers with 4 attempts each are 64 calls at the bottom.
- **A plan B that has never run.** It is an assumption, not a protection.
- **The same numbers for everything.** The bank may take 800 milliseconds, the cache 50.

## In production

- **Three numbers per counterpart** on the dashboard: requests, failures, duration as p99. Plus the state of the breaker.
- **Goals instead of perfection:** "99.9 percent of the orders in under a second, per month" leaves 43 minutes. As long as some of them are left, you may take risks and deliver new things. When they are used up, stability comes first. This is the *error budget* from [SRE](/sre/).
- **Restart must be cheap.** If a program can be killed at any time and starts in two seconds, then "switch off and on again" is a real strategy.
- **After a failure:** a report without looking for a guilty person. What happened, why did it get so big, which net was missing?

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/23-context/) | The budget is part of the language's style: `context.WithTimeout` is handed through all functions |
| [Rust](/programming/rust/32-tokio/) | `tokio::time::timeout` around each future. The library `tower` contains breakers, limits and retries as layers |
| [Java](/programming/deploying/05-java-applications/) | `Resilience4j`, with the same words as here |
| In front of the program | A proxy or a *service mesh* (Envoy, Istio) can do timeouts, retries and breakers without code. But it does not know plan B |

In Python, there are `tenacity` (retries) and `pybreaker`. After this page, you can judge their settings.

## Oral questions

1. *A service that you depend on becomes slow. What happens in your system?* Strong answer: threads, queues, cascades, then the nets one after the other. ([How a slow bank stops the cash](#how-a-slow-bank-stops-the-cash))
2. *Explain a circuit breaker, and how you would choose its numbers.* Strong answer: three states, which errors count, one test call, one per counterpart. ([The breaker](#the-breaker))
3. *A payment times out. What now?* Strong answer: three possibilities, intention first, key, clarify, honest state. ([I do not know](#i-do-not-know-whether-it-happened))
4. *When are retries harmful?* Strong answer: overload, metastable state, budget, one layer. ([When retrying kills](#when-retrying-kills))
5. *How do you know that your nets hold?* Strong answer: fakes with failures, both directions, practice in production, alarm for plan B. ([Break it on purpose](#break-it-on-purpose))

## Cheat sheet

| Danger | Net |
| --- | --- |
| Waits forever | Timeout, about 2 to 3 times the p99 |
| Many steps, one guest | `Deadline`, handed on |
| Short disturbance | Retry with growing, random pauses |
| Longer failure | Breaker, one per counterpart |
| One occupies everything | Bulkhead: semaphore or its own pool |
| Unknown result | `pending`, idempotency key, clarify later |
| Several foreign services | Saga with counter-steps |
| Too many requests | Refuse early with 503 |
| Nobody knows whether it works | `Flaky` in tests, practice alarms |

## Primary sources

- [Amazon Builders' Library: timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- [Google SRE book: addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [Metastable failures in distributed systems](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s11-bronson.pdf)
- [Martin Fowler: circuit breaker](https://martinfowler.com/bliki/CircuitBreaker.html)

```next
Saturday can come. The till gives the bank half a second, offers cash, and clarifies the rest later.
"Clarifies later", "sends the mail later", "adds the points at night". This word "later" now appears everywhere. But who does it? And what if this somebody is switched off in the middle of it?
/programming/python/42-job-queue/ | A job queue, step by step
```
