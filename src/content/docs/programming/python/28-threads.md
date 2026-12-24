---
title: Threads and the GIL
description: Wait for many things at once with thread pools, understand the GIL, find races, use locks and queues, avoid deadlocks, and stop threads cleanly.
sidebar:
  label: Threads and the GIL
  order: 28
---

*Tested with Python 3.14.6, the normal and the free-threaded build, on Linux with 4 processor cores. Time: about 90 minutes with the lab.*

```story
Friday evening. Forty tables, one waiter: Sam, who usually writes programs and is only helping out tonight. Sam goes to table 1, takes the order, walks to the kitchen, and stands there until the food is ready. Eight minutes. Then table 2.
"What are you doing there?" asks Lena. "I am waiting." "For the kitchen? You could have asked all the others in this time!"
Your report does exactly the same with 200 servers.
```

```guess
? Your computer has 4 processor cores. How many servers can one program sensibly wait for at the same time?
- 4
- 8
+ Hundreds
! Waiting is not work. A waiter can only carry four plates, but have forty tables waiting for the kitchen. The number of cores only matters if there is something to calculate.
```

## The basics first

### Waiting in turn

This program asks four servers. `time.sleep` stands for the time until the answer comes:

```python title="in_turn.py"
import time


def ask(server):
    time.sleep(0.5)
    return f"{server} is fine"


start = time.perf_counter()
for server in ["beans", "web1", "web2", "db1"]:
    print(ask(server))
print(f"{time.perf_counter() - start:.1f} s")
```

```text
beans is fine
web1 is fine
web2 is fine
db1 is fine
2.0 s
```

Four times half a second. The processor had nothing to do nearly all the time.

### Waiting together

A **thread** is a second (third, fourth ...) place in your program at which it runs. All of them run in the same program, and see the same variables. You rarely create them yourself. You order a **pool**, a team of threads, and give it work:

```python title="together.py"
import time
from concurrent.futures import ThreadPoolExecutor


def ask(server):
    time.sleep(0.5)
    return f"{server} is fine"


start = time.perf_counter()
with ThreadPoolExecutor(max_workers=10) as pool:
    for answer in pool.map(ask, ["beans", "web1", "web2", "db1"]):
        print(answer)
print(f"{time.perf_counter() - start:.1f} s")
```

```text
beans is fine
web1 is fine
web2 is fine
db1 is fine
0.5 s
```

1. `ThreadPoolExecutor(max_workers=10)` is a team of at most 10 threads.
2. `pool.map(ask, servers)` calls `ask` for each server, each one in a thread of the team. The results come in the **order of the list**, no matter who was first.
3. At the end of the `with` block, the program waits until everybody is finished.

`pool.map` reads the **whole** list at once, and orders everything before the first result comes. With 200 servers, this does not matter. With 10 million lines of a file, all of them are in memory, and with an endless source, it never begins. Since Python 3.14, `pool.map(ask, lines, buffersize=100)` reads at most 100 ahead.

`ask` has not changed at all. This is why the pool is the first choice: the function does not know that it is one of many.

```scene
title One waiter, or four orders at once
p pc 0,1.2 "Program" "4 threads"
a server 100,0 "beans"
b server 100,0.8 "web1"
c server 100,1.6 "web2"
d server 100,2.4 "db1"
step In turn: ask one, wait, and only then ask the next one. | p>a "?" blue | hi p,a
step Together: four threads ask, one directly after the other. | p>a "?" blue ; p>b "?" blue ; p>c "?" blue ; p>d "?" blue | hi p
step Now all four wait. The processor has nothing to do. | | hi a,b,c,d
step The answers come in any order. The total time is that of the slowest one, not the sum. | c>p "fine" green ; a>p "fine" green ; d>p "fine" green ; b>p "fine" green | hi p
```

### Two hands in one drawer

Threads see the same variables. That is practical, and dangerous. Two waiters sell the last cake:

```python title="last_cake.py"
import time
from concurrent.futures import ThreadPoolExecutor

cakes = 1


def sell(guest):
    global cakes
    if cakes > 0:
        time.sleep(0.01)  # write the bill
        cakes = cakes - 1
        return f"{guest}: one cake, please"
    return f"{guest}: sold out"


with ThreadPoolExecutor() as pool:
    for answer in pool.map(sell, ["Ana", "Ben"]):
        print(answer)
print("cakes left:", cakes)
```

```text
Ana: one cake, please
Ben: one cake, please
cakes left: -1
```

Both looked into the showcase before one of them took the cake. **Between looking and taking, somebody else was there.** This is called a **race**. The cure is a **lock**: a key that exists only once. Whoever holds it may go to the showcase, and the others wait:

```python title="with_lock.py"
import threading
import time
from concurrent.futures import ThreadPoolExecutor

cakes = 1
showcase = threading.Lock()


def sell(guest):
    global cakes
    with showcase:
        if cakes > 0:
            time.sleep(0.01)
            cakes = cakes - 1
            return f"{guest}: one cake, please"
    return f"{guest}: sold out"


with ThreadPoolExecutor() as pool:
    for answer in pool.map(sell, ["Ana", "Ben"]):
        print(answer)
print("cakes left:", cakes)
```

```text title="Example run"
Ana: one cake, please
Ben: sold out
cakes left: 0
```

It can also be Ben who gets the cake: whoever takes the lock first. But it is never both.

Looking **and** taking stand in the same `with` block. That is the whole trick, and the whole difficulty.

:::tip[First visit?]
With `ThreadPoolExecutor`, `map` and the rule "do not change shared things", you can solve most tasks. Read "Results and errors" and "The GIL" as well, and then do the lab.
:::

## Why this matters

A service had a small cache in a dictionary: "if the key is not there, load it, and put it in". It worked for two years. Then a value expired at the busiest minute of the day, and 300 threads found at the same time that it was missing. All 300 asked the database for the same thing. The database fell over, so nothing could be loaded, so the value was still missing, so the next 300 asked.

No line was wrong when you read it on its own. Mistakes with threads do not stand in a line. They stand **between** two lines, and they do not come when you are testing, but when there is much going on.

## Objectives

After this page you can:

- run waiting work in a thread pool, and collect results and errors
- explain what the GIL is, what it protects, and what it does not
- find a race, and repair it with a lock
- pass work between threads with a queue
- recognise a deadlock, and avoid it
- stop threads cleanly

## Prerequisites

- [Errors](/programming/python/10-errors/), [Functions](/programming/python/08-functions/), and [Servers, cloud and Kubernetes](/programming/python/26-servers-and-cloud/) as the example
- What a process is, from the [Linux](/linux/) pages

## Mental model

```mermaid
flowchart LR
  subgraph P["one process: one memory"]
    T1["thread 1<br/>own place in the code,<br/>own local variables"]
    T2["thread 2"]
    T3["thread 3"]
    M["shared: global variables,<br/>objects that several know"]
    T1 --> M
    T2 --> M
    T3 --> M
  end
```

**Local variables belong to one thread. Everything that two threads can reach is dangerous as soon as one of them changes it.** If nothing is changed, or nothing is shared, there is no problem. Good programs with threads therefore share as little as possible.

## In depth

### Results and errors

`map` is comfortable, but the first exception ends the loop. With `submit`, you get a **future** for each call, a voucher for a later result:

```python title="futures.py"
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

SECONDS = {"beans": 0.3, "web1": 0.1, "web2": 0.2}


def ask(server):
    time.sleep(SECONDS[server])
    if server == "web2":
        raise ConnectionError("no route to host")
    return "fine"


with ThreadPoolExecutor(max_workers=10) as pool:
    futures = {pool.submit(ask, server): server for server in SECONDS}
    for future in as_completed(futures):
        server = futures[future]
        try:
            print(server, "->", future.result())
        except OSError as error:
            print(server, "-> ERROR", error)
```

```text
web1 -> fine
web2 -> ERROR no route to host
beans -> fine
```

1. `submit(function, arguments...)` returns at once. Watch out: `ask`, not `ask()`.
2. `as_completed` gives the futures in the order in which they are **finished**.
3. `future.result()` gives the result, or raises the exception of the thread here, at your place.
4. The dictionary `futures` remembers which voucher belongs to which server. This is the usual pattern.

**The great trap:** if you never call `result()`, you never learn that something failed. The exception lies in the voucher, and nobody reads it.

`future.result(timeout=5)` waits for at most 5 seconds. But this ends only the **waiting**, not the thread. **In Python, a thread cannot be killed from outside.** So every waiting action inside needs its own timeout, as in the page about [HTTP](/programming/python/25-http-and-apis/#timeouts-four-of-them). `future.cancel()` helps only with work that has not begun: it returns `True` for a waiting future, and `False` for one that is already running, which simply goes on.

**One time limit for the whole pool.** Leaving `with ThreadPoolExecutor(...)` waits for all threads, however long they take. If you want to stop waiting after a certain time, work without `with`:

```python title="all_or_time.py"
import time
from concurrent.futures import ThreadPoolExecutor, wait


def ask(seconds):
    time.sleep(seconds)
    return f"answer after {seconds} s"


pool = ThreadPoolExecutor(2)
futures = [pool.submit(ask, seconds) for seconds in (0.1, 1, 0.1, 2, 2)]
done, not_done = wait(futures, timeout=0.5)
pool.shutdown(wait=False, cancel_futures=True)

print(len(done), "finished,", len(not_done), "not")
print([future.cancelled() for future in futures])
```

```text
2 finished, 3 not
[False, False, False, False, True]
```

- `wait(futures, timeout=0.5)` waits until all are finished, or until the time is up. It returns two sets: the finished ones, and the others. It raises no exception when the time is up.
- `shutdown(wait=False, ...)` closes the pool without waiting for the threads.
- `cancel_futures=True` crosses out the work that has not begun. What is running goes on, and at its end, the program still waits for it. In the output, only the last of the five was crossed out, since the fourth had just begun when a thread became free.

### How many threads?

For waiting work: as many as the **other side** can bear. 10 to 50 is a good start. A pool with 500 threads is an attack on your own database. If you give no number, Python takes the number of cores plus 4, at most 32.

Each thread costs a little memory, and the change between them costs time. For some thousands of connections at once, there is [asyncio](/programming/python/30-asyncio/).

### The GIL

Now the other kind of work: not waiting, but calculating.

```python title="calculate.py"
import sys
import time
from concurrent.futures import ThreadPoolExecutor


def calculate(_):
    total = 0
    for number in range(3_000_000):
        total += number * number
    return total


print("GIL switched on:", sys._is_gil_enabled())
start = time.perf_counter()
for number in range(4):
    calculate(number)
print(f"in turn:   {time.perf_counter() - start:.2f} s")
start = time.perf_counter()
with ThreadPoolExecutor(4) as pool:
    list(pool.map(calculate, range(4)))
print(f"4 threads: {time.perf_counter() - start:.2f} s")
```

```bash hidden
python3 calculate.py; echo; python3.14t calculate.py
```

```text title="Example run: first python3, then python3.14t"
GIL switched on: True
in turn:   0.83 s
4 threads: 0.84 s

GIL switched on: False
in turn:   0.92 s
4 threads: 0.27 s
```

With the normal Python, four threads on four cores are **not faster**. The reason is the **GIL**, the *global interpreter lock*: one key for the whole interpreter. Only the thread that holds it may run Python code. All others wait.

```scene
title One key for the whole kitchen
k key 50,0 "GIL" "only one"
a gear 0,1.2 "Thread A" "calculates"
b gear 50,1.2 "Thread B" "calculates"
c clock 100,1.2 "Thread C" "asks a server"
step A has the key and calculates. B would like to, but must wait, although a second core is free. | k>a "key" green | hi a,k
step After 5 milliseconds, A must give the key to B. Now A waits. Nothing is won. | k>b "key" green | hi b,k
step C gets the key for a moment, sends its question, and gives the key back at once. | k>c "key" green | hi c,k
step While C waits for the answer, it needs no key. So A or B can calculate. This is why threads help with waiting. | k>a "key" green | hi a,c
```

- **A thread that waits gives the key away.** For the network, for the disk, in `time.sleep`. Therefore threads help so much with waiting work.
- A thread that calculates must give it away after 5 milliseconds if somebody else wants it.
- Some libraries written in C give it away while they calculate: compression with `zlib`, hashing of large data, much in NumPy.

**Why does it exist?** Each object in Python counts how many names point to it. If two threads changed this number at the same time, objects would disappear while they are still needed. One large lock is the simplest protection, and makes programs with a single thread fast.

**And without it?** The second run used `python3.14t`, the **free-threaded** Python. With `uv`, you get it with `uv python install 3.14t`. There, four threads really calculate on four cores. Since Python 3.14, it is officially supported, but it is a separate program, and a single thread is somewhat slower in it. The page [Choosing between them](/programming/python/31-choosing/) says when it is worth it. Until then: **for calculating work, take [processes](/programming/python/29-processes/).**

### The GIL does not protect your program

A widespread mistake: "There is the GIL, so I need no locks." You have seen the cake sold twice, with the GIL. It protects the inside of Python, not your logic between two lines.

It is even more insidious:

```python title="count.py"
import threading

count = 0


def add():
    global count
    for _ in range(200_000):
        count += 1


threads = [threading.Thread(target=add) for _ in range(4)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
print("expected 800000, got", count)
```

```bash hidden
python3 count.py; python3.14t count.py
```

```text title="Example run: first python3, then python3.14t"
expected 800000, got 800000
expected 800000, got 265647
```

This is the first program here that makes its threads by hand. `Thread(target=add)` prepares a thread that will run the function `add`. Hand over the function without brackets: with `target=add()`, you would run it yourself, on the spot, and the thread would have nothing to do. `start()` sets it going, and `join()` waits for its end. Arguments for the function go into a tuple: `Thread(target=sell, args=("Ana",))`, with the comma, even for a single one.

`count += 1` is three steps: read, add, write. In the free-threaded Python, most additions get lost. In the normal one, the result is right, **but nobody has promised you that.** In this version, the key is only passed on at certain places, and by chance none of them lies in the middle. In Python 3.9, the same program lost additions. As soon as there is a function call, an output or a network between reading and writing, it happens here, too.

So: **a right result proves nothing.** Do not think about what is atomic by chance. Protect everything that is changed by several threads.

### Locks

- **A lock belongs to data, not to code.** Write next to it what it protects. Best is a class that hides both:

```python title="stock.py"
import threading


class Stock:
    """The kilos of each branch. May be used by several threads."""

    def __init__(self, kilos):
        self._lock = threading.Lock()
        self._kilos = dict(kilos)  # protected by _lock

    def take(self, branch, amount):
        with self._lock:
            if self._kilos[branch] < amount:
                return False
            self._kilos[branch] -= amount
            return True

    def snapshot(self):
        with self._lock:
            return dict(self._kilos)


stock = Stock({"station": 10})
print(stock.take("station", 7), stock.take("station", 7), stock.snapshot())
```

```text
True False {'station': 3}
```

- `snapshot` returns a **copy**. If it returned the dictionary itself, everybody could go around the lock.
- **Hold it briefly.** Never do network or disk work while you hold a lock, or all others wait for the network with you.
- Always with `with`, so that it is given back even after an exception.
- A `Lock` cannot be taken twice by the same thread: it waits for itself, forever. `RLock` can. Often, it is a sign that a method should be divided.

### Deadlock

Two people meet in a narrow corridor, and each waits for the other to go back. With two locks:

```python title="deadlock.py"
import threading
import time

oven, fridge = threading.Lock(), threading.Lock()


def cook(name, first, second):
    with first:
        time.sleep(0.1)
        if second.acquire(timeout=1):
            second.release()
            print(name, "has both")
        else:
            print(name, "gives up")


a = threading.Thread(target=cook, args=("Ana", oven, fridge))
b = threading.Thread(target=cook, args=("Ben", fridge, oven))
a.start()
b.start()
a.join()
b.join()
```

```text title="Example run"
Ana gives up
Ben gives up
```

`second.acquire(timeout=1)` tries to get the lock for at most one second, and returns `True` or `False`. If you take a lock in this way, you must give it back yourself, with `release()`. `with first:` does both for you, which is why you should nearly always write `with`. Here, the time limit is only there so that the demonstration comes to an end.

```scene
title Each one has what the other needs
a person 0,0.8 "Ana" "has the oven"
o box 50,0 "oven" "lock 1"
f box 50,1.6 "fridge" "lock 2"
b person 100,0.8 "Ben" "has the fridge"
step Ana takes the oven. In the same moment, Ben takes the fridge. | a>o "takes" green ; b>f "takes" green | hi a,b
step Now Ana also needs the fridge. It is taken. She waits, and keeps the oven. | a>f "waits" red | hi a,f
step Ben also needs the oven. It is taken. He waits, and keeps the fridge. Nobody will ever move again. | a>f "waits" red ; b>o "waits" red | hi a,b
step The cure: everybody takes the oven first. Then Ben has to wait before he holds anything. | a>o "takes" green ; a>f "takes" green | hi a,o,f
```

Without the `timeout` of one second, both would stand there until somebody ends the program. There is no error message, no load, nothing. The rules against it:

1. Only one lock at a time, if possible.
2. If you need several, **always take them in the same order**, for example sorted by name.
3. Never call foreign functions while you hold a lock. You do not know what they lock.

**Find it:** `py-spy dump --pid 1234` shows where each thread of a running program stands. Without additional tools: put `faulthandler.register(signal.SIGUSR1)` into your service, and `kill -USR1 1234` writes the position of all threads to the standard error.

### Queues: hand over instead of sharing

The safest way is to share nothing, and to **hand over** things. A `queue.Queue` is a counter between threads: one puts something on it, another one takes it away. The lock is inside.

```python title="kitchen.py"
import queue
import threading
import time

orders = queue.Queue(maxsize=3)
done = queue.Queue()


def cook(name):
    while True:
        try:
            order = orders.get()
        except queue.ShutDown:
            return
        time.sleep(0.05)
        done.put(order)
        orders.task_done()


cooks = [threading.Thread(target=cook, args=(f"cook {n}",)) for n in range(2)]
for thread in cooks:
    thread.start()
for number in range(1, 8):
    orders.put(number)
orders.shutdown()
for thread in cooks:
    thread.join()
print("finished:", sorted(done.get() for _ in range(done.qsize())))
```

```text
finished: [1, 2, 3, 4, 5, 6, 7]
```

1. `get()` waits until something is there. `put()` waits if the queue is full.
2. **`maxsize=3` is a brake.** If the cooks are too slow, whoever brings orders has to wait. Without a limit, the orders pile up in memory until it is full. This is called *backpressure*, and it is one of the most important ideas for large systems.
3. `shutdown()` says: nothing more is coming. The cooks finish what is there, and then `get()` raises `ShutDown`. It exists since Python 3.13. In older programs, you will see a special last value, such as `None`, one for each thread.
4. `task_done()` together with `orders.join()` makes it possible to wait until everything has been worked on.
5. `done.qsize()` says how many entries are in the queue at the moment. This number is only reliable because all cooks have already gone home. While others still work, it is out of date as soon as you read it.

### Your own threads, and stopping them

For work that runs all the time in the background, you create a thread yourself:

```python title="background.py"
import threading
import time

stop = threading.Event()


def heartbeat():
    while not stop.wait(timeout=0.1):
        print("still here")


thread = threading.Thread(target=heartbeat, name="heartbeat")
thread.start()
time.sleep(0.25)
stop.set()
thread.join(timeout=2)
print("stopped:", not thread.is_alive())
```

```text
still here
still here
stopped: True
```

- An `Event` is a flag that everybody can see. `wait(timeout=...)` sleeps, and wakes up **at once** if the flag is raised. It returns `True` if the flag is up, and `False` if only the time is over. So `while not stop.wait(timeout=0.1)` means: every 0.1 seconds once more, until the flag is raised. With `time.sleep(60)`, you would wait up to a minute for the end.
- The `name` appears in logs and in `py-spy`. You can ask for it with `threading.current_thread().name`. The thread in which your program began is called `MainThread`.
- `thread.join(timeout=2)` waits for the end, but not forever.
- `daemon=True` when creating: the program does not wait for this thread at the end. It is cut off in the middle of its work, so never use it for something that writes.
- An exception in your own thread is printed, and only this thread ends. The program goes on without it, and nobody notices. A pool with futures is better here, too.

Other tools of the module, in one sentence each: `Semaphore(5)` lets five in at once. `Barrier(3)` waits until three are there. `threading.local()` has its own values for each thread, for example one connection each.

**`Condition`: wait until something is true.** An `Event` knows only yes and no. What if a waiter needs three plates at once, and the kitchen puts them out one by one?

```python title="three_plates.py"
import threading
import time

plates = 0
changed = threading.Condition()


def waiter():
    global plates
    with changed:
        while plates < 3:
            print("waiter sees", plates)
            changed.wait()
        plates -= 3
        print("waiter takes 3")


def kitchen():
    global plates
    for _ in range(3):
        time.sleep(0.05)
        with changed:
            plates += 1
            changed.notify_all()


threads = [threading.Thread(target=waiter), threading.Thread(target=kitchen)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
```

```text
waiter sees 0
waiter sees 1
waiter sees 2
waiter takes 3
```

1. A `Condition` contains a lock. `with changed:` takes it, and protects `plates`.
2. `wait()` does something special: it **gives the lock back**, sleeps, and takes the lock again before it returns. Otherwise the kitchen could never put anything out.
3. `notify_all()` wakes up all who are waiting. `notify()` wakes up only one, and if different kinds of threads wait at the same condition, it may be the wrong one.
4. **Always look again in a `while`, never with `if`.** Between the call and your turn, another waiter may have taken the plates. `changed.wait_for(lambda: plates >= 3)` contains this loop.

You will rarely need it: a `queue.Queue` is built from exactly this, and does it for you.

### What may I share?

| Thing | Shared by several threads? |
| --- | --- |
| Values that never change: numbers, texts, and tuples or frozen dataclasses that contain **only** such values | Yes. A list inside of a tuple can still be changed |
| `queue.Queue`, `threading.Event`, loggers | Yes, made for it |
| A list, a dictionary | They do not break, and a single `append` or `d[key] = value` is never lost, also in the free-threaded Python. But "look, then change" and `d[key] += 1` need a lock |
| `httpx.Client`, a boto3 **client** | Yes, according to their documentation |
| A boto3 **session** or resource, an `sqlite3` or `psycopg` connection for several transactions | No. One for each thread, or a pool |

If it is not in the documentation, assume "no".

```fact
Removing the GIL took more than 20 years.
In 1999, somebody took it out for the first time. A program with one thread was only half as fast after it. In 2007, the inventor of Python wrote that he would welcome such a change only if single-threaded programs did not become slower. It stayed like that until Sam Gross showed in 2021, with several clever ideas together, that it can be done.
```

## Worked example

**Problem:** the morning report should ask 40 servers. Some are slow, some are dead. The answer must be there after a few seconds, and nobody may be missing.

1. **Kind of work?** Waiting. So threads.
2. **What is shared?** Nothing: each call gets a name, and returns a result. Only the main thread collects.
3. **What if one never answers?** `ask` has its own time limit, and reports it as an exception.
4. **How many at once?** 20. It is a choice, so it becomes a parameter.

```python title="morning.py"
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def ask(server):
    """Stands for the SSH call. Every 13th server is dead, every 10th is slow."""
    number = int(server.removeprefix("s"))
    time.sleep(0.5 if number % 10 == 0 else 0.1)
    if number % 13 == 0:
        raise TimeoutError("no answer within 5 seconds")
    return 30 + number


def ask_all(servers, ask, *, workers=20):
    """Ask all servers at the same time. Return results and errors, both in the given order."""
    found, failed = {}, {}
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(ask, server): server for server in servers}
        for future in as_completed(futures):
            try:
                found[futures[future]] = future.result()
            except OSError as error:
                failed[futures[future]] = str(error)
    return (
        {s: found[s] for s in servers if s in found},
        {s: failed[s] for s in servers if s in failed},
    )


servers = [f"s{n:02}" for n in range(1, 41)]
start = time.perf_counter()
used, failed = ask_all(servers, ask)
print(f"{len(used)} answers, {len(failed)} errors, {time.perf_counter() - start:.1f} s")
print("full:", [s for s, percent in used.items() if percent > 65])
print("dead:", failed)
```

```text
37 answers, 3 errors, 0.7 s
full: ['s36', 's37', 's38', 's40']
dead: {'s13': 'no answer within 5 seconds', 's26': 'no answer within 5 seconds', 's39': 'no answer within 5 seconds'}
```

In turn, it would have been 5.6 seconds. `TimeoutError` is a kind of `OSError`, so one `except` is enough. All **other** exceptions are programming mistakes, and are supposed to stop the report loudly. Both dictionaries are only changed by the main thread, therefore there is no lock.

## Demo lab

Files are in
[`labs/programming/python/28-threads`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/28-threads).

You build the cache that would have saved the database in "Why this matters". Write `cache.py` with one class:

1. `Cache()` creates an empty cache.
2. `cache.get(key, load)` returns the saved value for `key`. If it is missing, it calls `load(key)`, saves the result, and returns it.
3. If 50 threads ask for the same missing key at the same time, `load` is called **once**. The others wait, and get the same value.
4. Threads that ask for **different** keys do not wait for each other while loading.
5. If `load` raises an exception, the caller gets it, and nothing is saved. The next call tries again.
6. `None` is also a value that can be saved.
7. `cache.forget(key)` removes a key. If it is not there, nothing happens.
8. `python3 check.py ~/python/cache.py`. Expected: `7 of 7 correct`.

Hint: one lock for the dictionary, held very briefly, and one lock for **each key**, held while loading.

<details>
<summary>Solution</summary>

```python title="cache.py" norun
import threading


class Cache:
    """Load each value once, even if many threads ask for it at the same time."""

    def __init__(self):
        self._lock = threading.Lock()
        self._values = {}  # protected by _lock
        self._loading = {}  # one lock for each key, protected by _lock

    def get(self, key, load):
        with self._lock:
            if key in self._values:
                return self._values[key]
            key_lock = self._loading.setdefault(key, threading.Lock())
        with key_lock:
            with self._lock:
                if key in self._values:
                    return self._values[key]
            value = load(key)
            with self._lock:
                self._values[key] = value
            return value

    def forget(self, key):
        with self._lock:
            self._values.pop(key, None)
```

The second look, after getting the lock of the key, is the decisive one: while you were waiting, somebody else has loaded the value. `load` is called without the large lock, so other keys go on. The order is always the same: first the lock of the key, then the large one, and never the other way round while holding the large one. The locks of the keys are never thrown away. For a fixed number of keys, this is fine.

**One gap remains.** Somebody changes a price in the database, and calls `forget("price")`. If in this very moment a thread is still loading the **old** price, it saves it after the `forget`, and the cache keeps the old price forever. For a cache in earnest, give each key a number that `forget` increases, and save a loaded value only if the number is still the one from before the loading. In addition, let every value expire after some time, so that no mistake lasts forever.

</details>

## Exercises

**Recall**

1. For which kind of work do threads help in normal Python, and why?
2. What is a race?
3. What happens to an exception in a function that was started with `submit`?

**Apply**

4. Change `together.py` so that at most two servers are asked at the same time. How long will it take?
5. Write a class `Counter` with `add()` and `value()` for several threads.
6. Write a function `run_every(seconds, action, stop)` for a thread. It runs `action` again and again, until the event `stop` is set.

**Troubleshoot**

7. `pool.submit(ask(server))` takes just as long as without a pool, and then there is an error. Why?
8. A service no longer answers. The processor has nothing to do, and the log is silent. What do you suspect, and what do you look at?
9. Since the pool has 200 threads instead of 20, the service has become slower. Give two possible reasons.

**Design**

10. A program reads a file with 10 million lines, and sends something to an API for each line. What do you use, so that the memory stays small?
11. A colleague puts one large lock around every method of the program, "then it is safe". What do you say?
12. Three threads want to write to the same log file. What are the possibilities?

<details>
<summary>Solutions</summary>

1. For waiting work, because a thread that waits gives the GIL away.
2. The result depends on who comes first, and somebody comes between two steps that belong together.
3. It is kept in the future, and raised by `result()`. If nobody calls it, nobody learns of it.
4. `ThreadPoolExecutor(max_workers=2)`. One second: two rounds of half a second.
5. ```python title="counter.py"
   import threading


   class Counter:
       def __init__(self):
           self._lock = threading.Lock()
           self._value = 0

       def add(self):
           with self._lock:
               self._value += 1

       def value(self):
           with self._lock:
               return self._value
   ```

6. ```python title="every.py"
   def run_every(seconds, action, stop):
       while not stop.wait(timeout=seconds):
           action()
   ```

   It waits first, and then acts. If an `action` fails, the thread ends. So in a service, there would be a `try` with a log message around it.
7. `ask(server)` is called immediately, in the main thread. The pool then gets the **result**, and tries to call a text. Right: `pool.submit(ask, server)`.
8. A deadlock, or waiting without a timeout. `py-spy dump` shows for each thread the line in which it stands.
9. The other side is overloaded, and answers more slowly. Or all are waiting for one lock, or for a small pool of connections.
10. A queue with `maxsize`, one thread that reads, several that send. If you give everything to `submit` at once, 10 million futures lie in memory.
11. Then only one thread works at a time, so you could do without threads. And calls from one method to another lead to a deadlock. A lock belongs to certain data, and is held briefly.
12. The module `logging` already has a lock inside. Or a queue, and one thread that writes (`QueueHandler`). With several **processes**, that does not help: write to the standard output, and let somebody else collect.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory moves coffee between branches, several orders at the same time:

```python title="broken.py" norun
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
```

**What Lena reports:** "It hangs. Not always the same way: with only one order, it works. And the order for the airport disappears. There is no message at all."

The right output, after a fraction of a second:

```text title="Example run"
ERROR market -> airport: unknown branch 'airport'
station 48
harbour 52
market 50
```

End the hanging program with Ctrl+C, twice if necessary.

<details>
<summary>Solution</summary>

1. **Deadlock:** the first order holds `station` and wants `harbour`, and the second one the other way round. Always lock in the same order:

   ```python norun
   first, second = sorted([source, target])
   with BRANCHES[first].lock, BRANCHES[second].lock:
   ```

2. **The lost error:** `BRANCHES["airport"]` raises a `KeyError`, which lies in a future that nobody looks at. Keep the futures, and call `result()` for each one, with `except KeyError as error`.
3. What if somebody moves from `station` to `station`? Then the same lock would be taken twice, and the program hangs again. Refuse this at the beginning.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A program asks 100 servers, one second each, with 50 threads. About how long does it take?
- 100 seconds
+ 2 seconds
- 25 seconds, on 4 cores
! Two rounds of 50. Waiting needs no core.

? In normal Python, four threads calculate on four cores. How much faster is it?
- About four times
- About twice
+ Not at all
! Only the thread that holds the GIL runs Python code.

? When does a thread give the GIL away early?
- When it calls a function
+ When it waits for the network or the disk
- Never
! That is why threads help with waiting work.

? What does `future.result()` do if the function has failed?
- It returns `None`
+ It raises the exception here
- It starts the function again
! If you never call it, the error stays invisible.

? Four threads add to a number without a lock, and the result is right. What does it prove?
- That the GIL protects you
- That `+=` is safe
+ Nothing
! It can go wrong tomorrow, on another computer or in another version.

? Type the class of the module `threading` that lets only one thread through at a time.
= Lock
= threading.Lock
= Lock()
! Used with `with`.

? Two threads need the locks A and B. What prevents a deadlock?
+ Both take A first, then B
- One takes A first, the other one B
- Both use `daemon=True`
! Always the same order.

? What is the advantage of `queue.Queue(maxsize=100)` over one without a limit?
- It is faster
- It keeps the order
+ If the consumers are too slow, the producer has to wait, and the memory stays small
! That is backpressure.

? How do you stop a thread that is in a loop?
- `thread.kill()`
+ It regularly checks an `Event`, and you set it
- With `future.result(timeout=0)`
! A thread cannot be killed from outside.

? What should you not do while you hold a lock?
- Change a dictionary
- Compare two values
+ Call an API
! All others would wait for the network, too.
```

## Common mistakes

- **Using threads to calculate faster.** Without the free-threaded build, it does not help.
- **Forgetting `result()`.** Then the program fails in silence.
- **A lock only when writing.** Whoever reads can also see a half-finished state.
- **Threads without a limit,** one for each request. The next load peak decides how many there are.

## In production

- **Give your threads names** (`thread_name_prefix="ask"` in the pool), and put `%(threadName)s` into the log format.
- **Prepare for a look inside:** `faulthandler`, and py-spy in your toolbox. In a container, it needs the right `SYS_PTRACE`, the permission to look into another process: `docker run --cap-add SYS_PTRACE ...`, or under `securityContext.capabilities.add` in Kubernetes.
- **Test with a barrier:** start many threads at the same moment with `threading.Barrier`, and run the test a hundred times. It is also worth trying your tests with `python3.14t`, since races show up there much more often.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | [Goroutines](/programming/go/20-goroutines/) are much cheaper than threads, and calculate on all cores. A [race detector](/programming/go/22-shared-memory/) finds races while your tests are running. Python has no such tool |
| Rust | The compiler refuses programs in which two threads change something without protection. A `Mutex` contains the data, so you cannot get at it without the lock |
| Bash | `command &` and `wait` start processes, not threads. `xargs -P 10` is a pool |

## Oral questions

1. *What is the GIL, and why does it exist?* Strong answer: one lock, reference counts, waiting work against calculating work, free-threaded build. ([The GIL](#the-gil))
2. *Do you need locks in spite of the GIL?* Strong answer: yes, look and act, an example. ([The GIL does not protect](#the-gil-does-not-protect-your-program))
3. *How do you prevent a deadlock?* Strong answer: one lock, same order, timeouts, no foreign code. ([Deadlock](#deadlock))
4. *What is backpressure?* Strong answer: limited queue, producer waits, memory. ([Queues](#queues-hand-over-instead-of-sharing))
5. *A cache is empty, and 300 threads want the same value. What do you do?* Strong answer: one loads, the others wait, second look, a lock for each key. ([Demo lab](#demo-lab))

## Cheat sheet

| Task | How |
| --- | --- |
| Many waiting calls | `with ThreadPoolExecutor(20) as pool: pool.map(f, things)` |
| With errors | `futures = {pool.submit(f, x): x ...}`, `as_completed(futures)`, `.result()` |
| Protect | `lock = threading.Lock()`, `with lock:` |
| Hand over | `queue.Queue(maxsize=100)`: `put`, `get`, `shutdown` |
| Stop | `stop = threading.Event()`, `while not stop.wait(1):`, `stop.set()` |
| Wait for a thread | `thread.join(timeout=2)` |
| Is the GIL on? | `sys._is_gil_enabled()` |
| Where do they hang? | `py-spy dump --pid PID`, `faulthandler` |

## Primary sources

- Python documentation: [`threading`](https://docs.python.org/3/library/threading.html), [`concurrent.futures`](https://docs.python.org/3/library/concurrent.futures.html), [`queue`](https://docs.python.org/3/library/queue.html)
- [Free-threaded Python](https://docs.python.org/3/howto/free-threading-python.html), [PEP 703](https://peps.python.org/pep-0703/)

```next
Forty servers answer in the time of the slowest one, and nobody sells the last cake twice.
Mira has photographed all the receipts of the last year: 12,000 pictures. Making them smaller takes 40 minutes, and three of your four processor cores are looking on. Threads do not help here. What does?
/programming/python/29-processes/ | Processes
```
