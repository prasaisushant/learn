---
title: Events and streams
description: A log that many can read, each at their own speed. Offsets, order per key, delivery at least once, back pressure and late events, with a small Kafka of your own on the disk.
sidebar:
  label: Events and streams
  order: 43
---

*Tested with Python 3.14.6 on Linux. The parts about Kafka come from its documentation, and were not run for this page. Time: about two hours with the lab.*

```story
At first, only the kitchen wanted to know about each order. Then the accounts. Then the screen in Mira's office. For each of them, Sam built in a call. Now taking an order means four calls, and if the statistics program is down, there is no coffee.
On Monday, someone new starts in the office, and wants to find out which cake sells on rainy days. "For that, I need all orders since January."
"They are in the queue," says Sam, and then goes quiet. In the queue, there is only what is *not yet* done. What was done is gone.
On the shelf behind Mira stands a thick book. Each evening, she writes down what has happened that day. She has never crossed out a line. Everybody may read in it, and each one has a bookmark of their own.
```

```guess
? Four programs want to know about each new order. What does the order service have to do for this?
- Call all four, one after the other
- Put four slips into four queues
+ Write one line into a book, and not care who reads it
! The service does not even know its readers. A fifth one can come without a single line being changed, and can start reading at page 1.
```

## The basics first

### An event, and a log

An **event** is a sentence in the past tense: "Ana ordered two coffees at 12:03." It has happened. One cannot change it any more, only write down another one: "Ana cancelled at 12:05."

A **log** is a list of events to which one can only add at the end. Each entry has a number, its **offset**:

```python title="book.py"
book = []


def write(event):
    book.append(event)


write("ana ordered coffee")
write("ben ordered cake")

bookmarks = {"kitchen": 0, "accounts": 0}


def read(reader):
    """Return the next event for a reader, and move its bookmark."""
    offset = bookmarks[reader]
    if offset == len(book):
        return None
    bookmarks[reader] = offset + 1
    return book[offset]


print("kitchen: ", read("kitchen"))
print("kitchen: ", read("kitchen"))
print("accounts:", read("accounts"))
write("ana cancelled coffee")
print("kitchen: ", read("kitchen"))
print("bookmarks:", bookmarks)
bookmarks["weather research"] = 0
print("new:     ", read("weather research"))
```

```text
kitchen:  ana ordered coffee
kitchen:  ben ordered cake
accounts: ana ordered coffee
kitchen:  ana cancelled coffee
bookmarks: {'kitchen': 3, 'accounts': 1}
new:      ana ordered coffee
```

Three things are different from a [queue](/programming/python/42-job-queue/):

1. **Reading takes nothing away.** The event remains, and everybody sees it.
2. **The bookmark belongs to the reader,** not to the entry. The accounts may be slow without disturbing the kitchen.
3. **One can go back.** Set the bookmark to 0, and read everything again. For example with a repaired program.

This is all. Apache Kafka, the best-known system of this kind, is at its core exactly this list, on many computers.

```scene
title One book, three bookmarks
p cafe 0,0.8 "orders" "writes"
l book 45,0.8 "the log" "0 1 2 3 4 5"
k tool 100,0 "kitchen" "at 5"
a chart 100,0.9 "accounts" "at 2"
n person 100,1.8 "new reader" "at 0"
step The order service writes one line at the end. More, it does not know. | p>l "event 5" blue | hi l
step The kitchen reads along, and is always up to date. | l>k "5" green | hi k
step The accounts are slower. They are three behind. This is called the lag. | l>a "2" orange | hi a
step Somebody new comes, and begins on page 1. Nobody is disturbed by it. | l>n "0, 1, 2 ..." blue | hi n
```

### Queue or log?

| | Queue | Log |
| --- | --- | --- |
| An entry is | a task: "send mail" | a fact: "order received" |
| It is for | **one** worker | **all** who want to |
| After reading | gone | remains, for days or forever |
| Order | not guaranteed | guaranteed (within a partition, see below) |
| If one entry fails | it is put aside, the others go on | the reader stands still, or must skip it |
| Looking back | not possible | possible |

A rule of thumb: if you tell someone **what to do**, take a queue. If you tell **what has happened**, take a log.

:::tip[First visit?]
With this, you understand what people mean when they say Kafka, Kinesis, or event stream. Read "When do I move the bookmark?" as well, since most mistakes are made there. The rest is for those who build or operate it.
:::

## Why this matters

Logs are hidden in the foundations of nearly everything. A database first writes each change to a log (*write-ahead log*), and its copies on other servers simply read along. Git is a log of changes. `journald` is one, too. And in large companies, a central log connects hundreds of programs that know nothing about each other.

They bring their own problems with them. The typical ones are: "the statistics are 3 percent too high", "after the restart, the order of things is wrong", "the reader is six hours behind, and nobody noticed". After this page, you will be able to say within a minute where each of these comes from.

## Objectives

After this page you can:

- choose between a queue and a log
- store a log on the disk so that it survives a power failure
- move bookmarks so that nothing is lost, and nothing is counted twice
- keep the order per guest, and still use several readers
- deal with a writer that is faster than the reader
- calculate per time window, although events arrive late

## Prerequisites

- [A job queue, step by step](/programming/python/42-job-queue/): at least once, idempotent
- [Generators](/programming/python/12-generators/), [Files](/programming/python/09-files-and-paths/), [Databases](/programming/python/27-databases/)

## Mental model

```mermaid
flowchart LR
  W["writers"] -->|"key: ana"| P0["partition 0"]
  W -->|"key: ben"| P1["partition 1"]
  P0 & P1 --> G1["group kitchen<br/>2 readers"]
  P0 & P1 --> G2["group accounts<br/>1 reader"]
```

Several rows of numbers side by side, the **partitions**. Together they form one log with a name, such as `orders`. In Kafka, such a log is called a **topic**. Within one, everything is in strict order. Between them, there is none. Each **group** has its own bookmarks, one per partition.

## In depth

### A log on the disk

A real log must survive the end of the program, also in the middle of writing. If the power fails, half a line may be at the end. So each line gets a **checksum**:

```python title="diary.py"
import fcntl
import json
import os
import pathlib
import zlib


def healthy(line):
    """Return whether a line is complete, and fits its checksum."""
    return line.endswith(b"\n") and line[:8] == b"%08x" % zlib.crc32(line[9:-1])


class Log:
    """An append-only file. One line per event: checksum, space, JSON."""

    def __init__(self, path):
        self.path = pathlib.Path(path)
        with open(self.path, "ab") as file:
            fcntl.flock(file, fcntl.LOCK_EX)  # nobody may write while we are looking
            end = 0
            for _, following, _ in self.read(0):
                end = following
            with open(self.path, "rb") as rest:
                rest.seek(end)
                if any(healthy(line) for line in rest):
                    raise ValueError(f"{self.path} is damaged in the middle, at byte {end}")
            size = os.fstat(file.fileno()).st_size
            if end < size:
                print("repaired:", size - end, "bytes cut off")
                file.truncate(end)

    def append(self, event, safe=True):
        """Write an event, and return its offset."""
        body = json.dumps(event).encode()
        with open(self.path, "ab") as file:
            fcntl.flock(file, fcntl.LOCK_EX)
            offset = file.seek(0, os.SEEK_END)
            file.write(b"%08x %s\n" % (zlib.crc32(body), body))
            if safe:
                file.flush()
                os.fsync(file.fileno())
        return offset

    def read(self, offset):
        """Yield (offset, next offset, event) from a position on."""
        with open(self.path, "rb") as file:
            file.seek(offset)
            for line in file:
                if not healthy(line):
                    return
                yield offset, offset + len(line), json.loads(line[9:-1])
                offset += len(line)


if __name__ == "__main__":
    log = Log("orders.log")
    for guest, item in [("ana", "coffee"), ("ben", "cake"), ("ana", "tea")]:
        print("written at", log.append({"guest": guest, "item": item}))
    with open("orders.log", "ab") as file:
        file.write(b'5d41402a {"guest": "ca')
    log = Log("orders.log")
    print([event["guest"] for _, _, event in log.read(0)])
```

```bash
python3 diary.py
cat orders.log
```

```text
written at 0
written at 44
written at 86
repaired: 22 bytes cut off
['ana', 'ben', 'ana']
e452344a {"guest": "ana", "item": "coffee"}
c47381d2 {"guest": "ben", "item": "cake"}
fa59a498 {"guest": "ana", "item": "tea"}
```

- The **offset** here is the position in the file, in bytes. So one can jump there directly with `seek`, without reading everything before it. Kafka counts the entries instead, and keeps a small table with positions beside it.
- **`b"%08x %s\n" % (...)`** builds the line. There are no f-strings for bytes, so the older way with `%` is used. `%08x` means: a number, written in hexadecimal, with 8 digits, filled up with zeros. `%s` puts in the bytes as they are. So the characters 0 to 7 of a line are the checksum, 8 is the space, and the JSON begins at 9. `line[9:-1]` is the JSON without the line break.
- **`crc32`** calculates a number of 32 bits from the content. If half of the line is missing, it does not fit.
- **The repair when opening:** `read` stops at the first line that is not healthy. After the loop, `end` is therefore the end of the last healthy line, and `truncate(end)` cuts off everything behind it. The half line was never confirmed to anybody, so nothing is lost.
- **But only at the end!** If healthy lines follow *behind* a damaged one, no power failure has done this, but a broken disk or a foreign program. Cutting there would delete confirmed events. So the program looks at the rest first, and stops with an error. Then a person must fetch a copy.
- **`fsync`** waits until the data is really on the disk, and not only in the memory of the kernel. This is what makes writing slow, and safe:

```python title="fsync.py"
import time

from diary import Log

for safe in (True, False):
    log = Log(f"speed-{safe}.log")
    start = time.perf_counter()
    for number in range(500):
        log.append({"number": number}, safe=safe)
    print(f"fsync {safe!s:<6}{500 / (time.perf_counter() - start):>9,.0f} events per second")
```

```text title="Example run"
fsync True      6,724 events per second
fsync False   109,242 events per second
```

(`{safe!s:<6}` turns the value into text first, as `str(safe)` does. Only then can `<6` fill it up with spaces on the right, since `True` alone counts as a number here.)

Large systems collect hundreds of events, and call `fsync` once for all of them. Or they do not wait for their own disk, but for the confirmation of two other computers.

### When do I move the bookmark?

A reader does three things: read, work, move the bookmark. The order decides everything:

```python title="crash.py"
from diary import Log

log = Log("points.log")
for guest in ("ana", "ben", "carla"):
    log.append({"guest": guest})


class Reader:
    """A reader whose power fails once, between the two steps, at Ben's event."""

    def __init__(self):
        self.bookmark, self.done, self.power_fails = 0, [], True

    def maybe_crash(self, event):
        if event["guest"] == "ben" and self.power_fails:
            self.power_fails = False
            raise RuntimeError("power failure")

    def bookmark_first(self):
        for _, following, event in log.read(self.bookmark):
            self.bookmark = following
            self.maybe_crash(event)
            self.done.append(event["guest"])

    def work_first(self):
        for _, following, event in log.read(self.bookmark):
            self.done.append(event["guest"])
            self.maybe_crash(event)
            self.bookmark = following


for way in (Reader.bookmark_first, Reader.work_first):
    reader = Reader()
    try:
        way(reader)
    except RuntimeError:
        way(reader)  # the restart: go on from the bookmark
    print(f"{way.__name__:<15}", reader.done)
```

```text
bookmark_first  ['ana', 'carla']
work_first      ['ana', 'ben', 'ben', 'carla']
```

The two methods consist of the same three lines, only in another order. The crash is always in the middle.

- **Bookmark first:** Ben is missing. *At most once.*
- **Work first:** Ben is there twice. *At least once.* This is the normal choice, and the work must stand it.

And the third way, which makes both correct: **store the bookmark together with the result, in one transaction.** Then there is no gap in which something could go wrong:

```python title="counted_once.py"
import sqlite3

from diary import Log

log = Log("sales.log")
for guest, cents in [("ana", 280), ("ben", 420), ("ana", 300)]:
    log.append({"guest": guest, "cents": cents})

db = sqlite3.connect("sales.db")
db.executescript("""
    CREATE TABLE IF NOT EXISTS totals (guest TEXT PRIMARY KEY, cents INTEGER);
    CREATE TABLE IF NOT EXISTS bookmarks (reader TEXT PRIMARY KEY, offset INTEGER);
""")


def catch_up(crash_at=None):
    row = db.execute("SELECT offset FROM bookmarks WHERE reader = 'totals'").fetchone()
    for number, (_, following, event) in enumerate(log.read(row[0] if row else 0)):
        with db:
            db.execute("INSERT INTO totals VALUES (?, ?) ON CONFLICT (guest) DO UPDATE SET cents = cents + excluded.cents",
                       (event["guest"], event["cents"]))
            if number == crash_at:
                raise RuntimeError("power failure")
            db.execute("INSERT OR REPLACE INTO bookmarks VALUES ('totals', ?)", (following,))


try:
    catch_up(crash_at=1)
except RuntimeError as error:
    print(error, db.execute("SELECT * FROM totals").fetchall())
catch_up()
catch_up()
print("in the end   ", db.execute("SELECT * FROM totals").fetchall())
```

```text
power failure [('ana', 280)]
in the end    [('ana', 580), ('ben', 420)]
```

Ben's 420 cents were already added when the crash came. But the transaction was rolled back, and the bookmark with it. After that, each event was counted exactly once, no matter how often `catch_up` runs. It works because result and bookmark lie in the **same** database. For mails, it does not work, as you know from the [job queue](/programming/python/42-job-queue/#do-it-twice-without-harm).

`ON CONFLICT ... DO UPDATE` inserts a row, or changes the existing one. `excluded` is the row that one wanted to insert.

### Partitions: order, but only where it matters

One reader is not enough for 10,000 events per second. With two readers of the same list, however, "Ana cancelled" may be worked on before "Ana ordered". The way out: nobody needs the order between Ana and Ben. Only **each guest's own** events must stay in order. So divide by a **key**:

```python title="partition.py"
import subprocess
import sys
import zlib

GUESTS = ["ana", "ben", "carla", "dana", "emil", "fee"]


def partition(key, count):
    return zlib.crc32(key.encode()) % count


print("crc32, 3 partitions:", {guest: partition(guest, 3) for guest in GUESTS})
print("crc32, 4 partitions:", {guest: partition(guest, 4) for guest in GUESTS})
code = f"print([hash(guest) % 3 for guest in {GUESTS}])"
for run in (1, 2):
    print(f"hash(), run {run}:      ", subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip())
```

```text title="Example run"
crc32, 3 partitions: {'ana': 0, 'ben': 2, 'carla': 1, 'dana': 0, 'emil': 1, 'fee': 0}
crc32, 4 partitions: {'ana': 2, 'ben': 1, 'carla': 1, 'dana': 0, 'emil': 3, 'fee': 1}
hash(), run 1:       [0, 0, 1, 0, 0, 1]
hash(), run 2:       [1, 0, 1, 2, 2, 0]
```

- The same key always gives the same partition, so all events of Ana are in one row, in order.
- **Never use `hash()` for this.** For texts, Python gives different values in each process, on purpose, as a protection against attacks on [dictionaries](/programming/python/07-dictionaries-and-sets/). After a restart, Ana's events would land somewhere else.
- **Changing the number of partitions moves the keys.** Ana's old events are in one, and the new ones in another. So choose the number generously from the beginning, for example 12 instead of 3.

**Several readers in a group** divide the partitions among themselves:

```boxes
title 4 partitions, one group
row 1 reader
seg reader A | 0, 1, 2, 3 | blue
row 2 readers
seg reader A | 0, 1 | blue
seg reader B | 2, 3 | green
row 5 readers
seg A | 0 | blue
seg B | 1 | green
seg C | 2 | purple
seg D | 3 | orange
seg E | idle | gray
```

A partition always has **exactly one** reader within a group. So the number of partitions is the upper limit for how many can work in parallel. If one disappears, the others take over its partitions. This is called *rebalancing*, and for a short time, it can happen that an event is worked on twice.

**A hot key** remains a problem: if the airport makes half of all orders, and the branch is the key, then one reader has half of the work, no matter how many there are. Then choose a finer key, for example the number of the order.

### When the writer is faster

A writer makes 1,000 events per second, the reader manages 600. What happens to the other 400? There are exactly four possibilities:

| | What happens | Good for |
| --- | --- | --- |
| **Buffer without a limit** | Memory grows until the program dies | Nothing. Yet it is the default nearly everywhere |
| **Brake** the writer (*back pressure*) | The writer waits until there is room | Files, imports, everything that can wait |
| **Throw away** | The oldest or newest are lost | Measurements, positions, video |
| **Store on disk** | The lag grows, and is caught up at night | Logs such as Kafka, as long as the disk is big enough |

Braking is one word in Python: `maxsize`.

```python title="brake.py"
import queue
import threading
import time


def run(maxsize):
    shelf, highest = queue.Queue(maxsize), 0

    def reader():
        while shelf.get() is not None:
            time.sleep(0.001)

    thread = threading.Thread(target=reader)
    thread.start()
    start = time.perf_counter()
    for number in range(500):
        shelf.put(number)
        highest = max(highest, shelf.qsize())
    print(f"maxsize {maxsize:>2}: writer ready after {time.perf_counter() - start:.2f} s, at most {highest} on the shelf")
    shelf.put(None)
    thread.join()


run(0)
run(10)
```

```text title="Example run"
maxsize  0: writer ready after 0.00 s, at most 500 on the shelf
maxsize 10: writer ready after 0.56 s, at most 10 on the shelf
```

With `maxsize=0`, there is no limit. The writer is quickly done, and everything lies in memory. With 10, `put` waits as soon as the shelf is full. The writer becomes exactly as slow as the reader, and never more than 10 things lie around. [Generators](/programming/python/12-generators/) do this by themselves: nothing is made before somebody asks for it.

**The lag** is the difference between the end of the log and the bookmark. It is the most important number for each reader. Give the alarm in **time**, not in events: "the accounts are 20 minutes behind".

### Keeping, cleaning, compacting

A log cannot grow forever. There are two ways:

1. **By age:** everything older than 7 days is deleted. A reader that was switched off for longer has lost something. So the lag alarm must come much earlier.
2. **Compacting:** for each key, only the **last** event remains. Good for states: "price of cake: 450". Whoever reads the whole log then knows all current prices, without the history.

```python
events = [("cake", 420), ("coffee", 280), ("cake", 450), ("soup", 890), ("soup", None)]

compacted = {}
for key, value in events:
    compacted.pop(key, None)
    compacted[key] = value
print(list(compacted.items()))
```

```text
[('coffee', 280), ('cake', 450), ('soup', None)]
```

`None` means "deleted", and is called a *tombstone*. It must remain for a while, so that slow readers also find out that there is no soup any more.

### The state is only a summary

If all events are kept, then every state can be calculated from them: the open orders, the totals, the points of Ana. Such a calculated state is called a **projection**. If it is wrong because the program had a mistake, you repair the program, delete the state, and read from the beginning. For the person with the rainy days, it is one more projection. So that it can begin in January, Sam has once written the old orders from the database into the new log, in the right order. This is called *backfilling*.

If you go so far as to store **only** events, and no current state at all, this is called *event sourcing*. Banks have worked like this for 500 years: an account is not a number, but a list of bookings. But it has a price: each question needs a projection, and old events must remain readable forever. So use it where the history itself is valuable, and not everywhere.

**Events must be able to grow.** A reader written today will still read events in three years, and new readers will read very old ones:

- New fields only as an addition, and optional. Readers ignore what they do not know.
- Never change the meaning of a field. `price` in euros, and later in cents under the same name: a catastrophe without any error message.
- If it is not possible otherwise: a new kind of event, `order_received_v2`.

### Late events, and windows

"How many orders per minute?" sounds easy. But the airport's line was interrupted, and the orders from 12:01 only arrive at 12:07. There are **two** times:

- **Event time:** when it happened. It is in the event.
- **Processing time:** when you saw it. Depends on network, restarts and lag.

Nearly always, you want the first one. But then: when is the minute 12:01 finished? You never know for certain. So you agree on how long to wait. This border is called a **watermark**:

```python title="windows.py"
from collections import Counter

EVENTS = [("12:01", "harbour"), ("12:01", "market"), ("12:02", "harbour"), ("12:03", "harbour"),
          ("12:01", "airport"), ("12:05", "market"), ("12:02", "airport"), ("12:09", "market")]


def minutes(clock):
    hours, minute = clock.split(":")
    return int(hours) * 60 + int(minute)


def count_per_minute(events, patience):
    """Yield (minute, count) as soon as a minute counts as finished."""
    open_windows, newest = Counter(), 0
    for clock, branch in events:
        time = minutes(clock)
        newest = max(newest, time)
        if time < newest - patience:
            yield clock, f"too late: {branch}"
            continue
        open_windows[clock] += 1
        for finished in sorted(window for window in open_windows if minutes(window) < newest - patience):
            yield finished, open_windows.pop(finished)
    yield from sorted(open_windows.items())


for patience in (0, 2):
    print(f"patience {patience}:", *count_per_minute(EVENTS, patience))
```

```text
patience 0: ('12:01', 2) ('12:02', 1) ('12:01', 'too late: airport') ('12:03', 1) ('12:02', 'too late: airport') ('12:05', 1) ('12:09', 1)
patience 2: ('12:01', 3) ('12:02', 1) ('12:02', 'too late: airport') ('12:03', 1) ('12:05', 1) ('12:09', 1)
```

The watermark is `newest - patience`. With 0 minutes, the results come at once, but the airport is missing. With 2, the minute 12:01 is complete, but its result comes later, and at 12:05 it is over: the second one of the airport is too late even now.

**With several partitions,** each one has its own watermark, and the smallest one counts for all. Otherwise, a slow partition would lose its events. This has a side effect that causes much searching: if **no** events come in one partition, for example because the market is closed on Sundays, its watermark stands still. Then no window ever closes, no results come, and the memory fills up. The remedy: leave a partition out of the calculation if it has been silent for some minutes, or let every writer send a small sign of life now and then.

So it is a trade between **quick and complete**. What to do with those that are too late is a question for Mira: ignore, correct the result afterwards, or put them aside.

### Kafka, seen with these eyes

You now know nearly all of its words. The library `confluent-kafka` looks like this (not run here, since it needs a server):

```python norun
from confluent_kafka import Consumer, Producer

producer = Producer({"bootstrap.servers": "kafka:9092", "acks": "all", "enable.idempotence": True})
producer.produce("orders", key="ana", value=b'{"item": "coffee"}')
producer.flush()

consumer = Consumer({
    "bootstrap.servers": "kafka:9092",
    "group.id": "accounts",
    "enable.auto.commit": False,
    "auto.offset.reset": "earliest",
})
consumer.subscribe(["orders"])
while True:
    message = consumer.poll(1.0)
    if message is None or message.error():
        continue
    handle(message.value())
    consumer.commit(message)
```

| Setting | You know it as |
| --- | --- |
| `bootstrap.servers` | the first address to ask. From there, the library learns about all other servers |
| `subscribe(["orders"])` | the topics that this reader wants. Its partitions are given to it |
| `poll(1.0)` | wait for the next event, for at most 1 second. If none has come, it returns `None` |
| `message.error()` | there is a message about a problem instead of an event, otherwise `None` |
| `message.value()` | the content, as bytes |
| `key` | decides on the partition |
| `acks: all` | only confirmed when all copies in sync have it (instead of `fsync`) |
| `enable.idempotence` | a repeated sending does not create a second entry |
| `group.id` | the name on the bookmark |
| `enable.auto.commit: False` | I move the bookmark myself, **after** the work |
| `auto.offset.reset: earliest` | without a bookmark, begin at the front |
| `flush()` | `produce` only collects. Without `flush` at the end, the last events are lost |

**Automatic commit** is the default, and moves the bookmark every 5 seconds. In this library, a thread in the background does it, and it counts everything as read that `poll` has handed over, even if you are still working on it. If the program crashes at this moment, the event is lost. So switch it off, as above, whenever an event matters. (The library for Java moves the bookmark only inside of `poll`. There, it becomes dangerous when another thread does the work.)

Do you need Kafka? It is a system that wants to be operated. For some hundred events per second, a table in PostgreSQL with a rising number is enough, and each reader remembers how far it has come. (Mind the trap below.) In between, there are Redis Streams, NATS, and the services of the clouds (Kinesis, Pub/Sub, Event Hubs).

:::caution[The trap of the rising number]
The number is given out when a row is **inserted**. But other people see the row only when it is **committed**. With two writers, this can happen: A inserts number 1 and is slow. B inserts number 2 and commits. The reader sees 2, and notes "I am at 2". Now A commits, and the 1 is there, but the reader never looks back. The event is lost, silently.

The simplest repair is that the writers queue up: `SELECT pg_advisory_xact_lock(43)` before the `INSERT`, in the same transaction. This is a lock with a number of your choice, and it ends with the transaction. So the order of the numbers is also the order of the commits.
:::

### Redis Streams: a log that remembers who has what

If you already have a Redis, its *streams* are often enough. They stand between a log and a queue: the events remain, but within a group, each event goes to **one** reader, and Redis remembers that it is still **pending** until this one confirms it. Here, a worker named `w1` takes two events, confirms one, and dies:

```python title="redis_stream.py"
import redis

db = redis.Redis(decode_responses=True)
db.delete("orders")
for guest in ("ana", "ben", "carla"):
    db.xadd("orders", {"guest": guest})
db.xgroup_create("orders", "kitchen", id="0")


def new_events(worker, count):
    """Take events that nobody in the group has got yet."""
    answer = db.xreadgroup("kitchen", worker, {"orders": ">"}, count=count)
    return answer[0][1] if answer else []


(first, _), (second, _) = new_events("w1", 2)
db.xack("orders", "kitchen", first)
for number, event in new_events("w2", 10):
    print("w2 does:      ", event["guest"])
    db.xack("orders", "kitchen", number)

waiting = db.xpending("orders", "kitchen")
print("pending:      ", waiting["pending"], [(one["name"], one["pending"]) for one in waiting["consumers"]])

_, taken, _ = db.xautoclaim("orders", "kitchen", "w2", min_idle_time=0)
print("w2 takes over:", [event["guest"] for _, event in taken])
```

```text
w2 does:       carla
pending:       1 [('w1', 1)]
w2 takes over: ['ben']
```

- `xadd` writes at the end, and `xgroup_create(..., id="0")` creates a group with its bookmark at the beginning.
- `xreadgroup` with the sign `">"` means "only new ones, please". `decode_responses=True` gives texts instead of bytes.
- `xack` confirms one event. `xpending` shows what was handed out and never confirmed, and by whom it was taken.
- **Redis never gives Ben's event to somebody else by itself.** It stays with the dead `w1` forever. Another worker must call `xautoclaim` regularly, "give me what has been lying with someone for longer than `min_idle_time` milliseconds". In the example it is 0, and in real life, it is longer than your slowest work, for example 60,000. It is the lease from the [job queue](/programming/python/42-job-queue/#step-3-the-lease), only that you have to look yourself.
- So here, too: an event can be worked on twice. Do the work so that it stands that, and confirm **afterwards**.

```fact
The oldest known log is older than money.
In Mesopotamia, more than 5,000 years ago, people pressed signs into wet clay: so many sheep in, so much barley out. Nothing could be changed after drying, only added on a new tablet. Many researchers think that writing was not invented for stories, but for exactly this: an append-only log of deliveries.
```

## Worked example

**Problem:** the total on Mira's screen is higher than that of the till, today by 3 percent, yesterday by 1.

**1. Too high, not too low.** So something is counted twice, not lost. This points to "at least once", and to work that adds.

**2. When?** Lena compares hour by hour. The difference comes in jumps: at 9:14, 11:30 and 14:02. These are exactly the times of deliveries. So at each restart.

**3. Look at the code:**

```python norun
for offset, following, event in log.read(bookmark):
    total += event["cents"]
    count += 1
    if count % 100 == 0:
        save_total(total)
        save_bookmark(following)
```

If the program is restarted at event 180, then the bookmark is at 100, but where is the total? If `save_total` had also run at another place, for example every second for the screen, it would already contain the events up to 180. Events 101 to 180 are counted again. Precisely this was the case.

**4. The repair:** total and bookmark in one transaction, and nowhere else. The screen reads from the database.

**5. And the wrong numbers from the last days?** This is where the log shows its strength: delete the total, set the bookmark to 0, run it. After four minutes, all days are right, since January.

**6. So that it does not come back:** a small program compares the screen and the till each night. Two ways to the same number are the best alarm there is.

## Demo lab

Files are in
[`labs/programming/python/43-streams`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/43-streams).

Write `stream.py`, a small Kafka on the disk. Start from `diary.py`:

1. `Log(directory, partitions=4)`: one file per partition in the directory, which is created if necessary. When opening, a damaged end is cut off, and everything before it remains. If healthy lines follow behind a damaged one, it raises a `ValueError`, and changes nothing.
2. `append(key, event)` returns `(partition, offset)`. The same key always lands in the same partition, also after a restart of Python. `event` is anything that JSON can store.
3. `read(partition, offset=0, limit=None)` yields `(offset, next_offset, event)`, at most `limit` of them. It stops at a damaged line.
4. `end(partition)` returns the offset at which the next event will stand.
5. `Reader(log, database, name)`: `database` is a path for SQLite. `catch_up(handle)` works through everything new in all partitions, and returns the number of events. For each event, it calls `handle(db, event)` with the connection, and stores the effects of `handle` and the bookmark in **one** transaction. If `handle` raises an exception, this one event has no effect, the bookmark stays in front of it, and the exception goes through.
6. `reader.lag()` returns how many bytes it is behind, summed over all partitions. `reader.rewind()` sets all of its bookmarks to 0. Readers with different names do not influence each other.
7. `python3 check.py ~/python/stream.py`. At the end, it kills a reader again and again in the middle of its work, and compares the totals. Expected: `10 of 10 correct`.

<details>
<summary>Solution</summary>

```python title="stream.py" norun
"""A log with partitions on the disk, and readers with bookmarks in SQLite."""

import fcntl
import json
import os
import pathlib
import sqlite3
import zlib


def healthy(line):
    """Return whether a line is complete, and fits its checksum."""
    return line.endswith(b"\n") and line[:8] == b"%08x" % zlib.crc32(line[9:-1])


class Log:
    """One file per partition. One line per event: checksum, space, JSON."""

    def __init__(self, directory, partitions=4):
        self.partitions = partitions
        directory = pathlib.Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.paths = [directory / f"{number}.log" for number in range(partitions)]
        for number, path in enumerate(self.paths):
            with open(path, "ab") as file:
                fcntl.flock(file, fcntl.LOCK_EX)
                end = 0
                for _, following, _ in self.read(number):
                    end = following
                with open(path, "rb") as rest:
                    rest.seek(end)
                    if any(healthy(line) for line in rest):
                        raise ValueError(f"{path} is damaged in the middle, at byte {end}")
                if end < os.fstat(file.fileno()).st_size:
                    file.truncate(end)

    def append(self, key, event):
        partition = zlib.crc32(key.encode()) % self.partitions
        body = json.dumps(event).encode()
        with open(self.paths[partition], "ab") as file:
            fcntl.flock(file, fcntl.LOCK_EX)
            offset = file.seek(0, os.SEEK_END)
            file.write(b"%08x %s\n" % (zlib.crc32(body), body))
            file.flush()
            os.fsync(file.fileno())
        return partition, offset

    def read(self, partition, offset=0, limit=None):
        count = 0
        with open(self.paths[partition], "rb") as file:
            file.seek(offset)
            for line in file:
                if not healthy(line) or count == limit:
                    return
                yield offset, offset + len(line), json.loads(line[9:-1])
                offset += len(line)
                count += 1

    def end(self, partition):
        return self.paths[partition].stat().st_size


class Reader:
    def __init__(self, log, database, name):
        self.log, self.name = log, name
        self.db = sqlite3.connect(database, timeout=30)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS bookmarks "
                "(reader TEXT, partition INTEGER, offset INTEGER NOT NULL, PRIMARY KEY (reader, partition))"
            )

    def _bookmark(self, partition):
        row = self.db.execute(
            "SELECT offset FROM bookmarks WHERE reader = ? AND partition = ?", (self.name, partition)
        ).fetchone()
        return row[0] if row else 0

    def catch_up(self, handle):
        count = 0
        for partition in range(self.log.partitions):
            for _, following, event in self.log.read(partition, self._bookmark(partition)):
                with self.db:
                    self.db.execute(
                        "INSERT OR REPLACE INTO bookmarks VALUES (?, ?, ?)", (self.name, partition, following)
                    )
                    handle(self.db, event)
                count += 1
        return count

    def lag(self):
        return sum(self.log.end(number) - self._bookmark(number) for number in range(self.log.partitions))

    def rewind(self):
        with self.db:
            self.db.execute("DELETE FROM bookmarks WHERE reader = ?", (self.name,))
```

The bookmark is written **before** `handle` within the transaction. The order does not matter there, since both become valid at the same moment, or neither. It has an advantage: the transaction is already open when `handle` begins.

**Why the locks?** Opening the log is not harmless, since it repairs. Imagine a reader opens it while a writer is appending: the reader reads to the end, then the writer adds a line and says "stored", then the reader compares the size, sees "too much", and cuts off exactly this line. With `flock`, only one of them is at work, the other one waits. In the same way, two writers cannot be told the same `offset`. Kafka solves this by having one server responsible for each partition, through which all writers go. The lock only works on one computer, and only if everybody asks for it.

</details>

## Exercises

**Recall**

1. What is the difference between an event and a job?
2. What does the bookmark belong to, and what is the lag?
3. Between which events is the order guaranteed?

**Apply**

4. Extend `windows.py` by corrections: an event that is too late should give a new line `12:02 corrected`, with the new number.
5. Write a projection "open orders" from the events `ordered` and `cancelled`, each with a number. What does it do with a `cancelled` whose `ordered` it has never seen?
6. Choose key and number of partitions for: a) positions of delivery bicycles, b) bookings on accounts, c) page views of the web shop.

**Troubleshoot**

7. A reader stands still at the same offset. The log says `KeyError: 'amount'`, again and again. What has happened, and what are your options?
8. Seven readers in a group, topic with 4 partitions. "We doubled the readers, and it did not become faster." Explain.
9. A reader has been switched off for nine days. Afterwards, orders are missing, without any error. Why?

**Design**

10. The kitchen must see an order after one second at the latest, the accounts are allowed to take an hour. One log or two?
11. A guest demands that all their data be deleted. Your log can only be appended to. What do you do?
12. When is a log too much, and a table with a query every minute enough?

<details>
<summary>Solutions</summary>

1. A job says what should be done, for one worker. An event says what has happened, for everybody.
2. To the reader (group and partition). The lag is the distance from the bookmark to the end of the log.
3. Only within a partition, so between events with the same key.
4. Keep the finished numbers in a second dictionary. If a late one comes, raise the number there, and `yield clock, f"corrected: {number}"`. The receiver must be able to replace an old value.
5. A set of open numbers: `ordered` adds, `cancelled` removes with `discard`. An unknown `cancelled` must not crash it. If order per key is guaranteed, it is a sign of a mistake, so write it into the log.
6. a) number of the bicycle: order per bicycle counts. b) number of the account: strict order per account. c) number of the session, or no key at all, since the order hardly matters. Number of partitions: expected peak divided by what one reader manages, times three.
7. A *poison pill*. An event of a new or damaged kind blocks everything behind it. Options: make the reader tolerant, or put such events aside in a log of their own (*dead letter topic*), and go on. But this breaks the order for this key.
8. At most 4 can work, the other three are idle. More partitions, or make the work faster.
9. The log keeps entries for 7 days. Two days were deleted before the reader came. An alarm for the lag, and a longer time.
10. One log, two groups. Each has its own bookmark and its own speed.
11. Do not write personal data into it at all, only a number. The data is in a table where it can be deleted. Or encrypt the data per guest, and throw away the key. In a compacted log: a tombstone.
12. With few events and few readers. `SELECT ... WHERE id > ?` with a remembered number is already a log, only without a system of its own. But the writers must insert one after another (see the trap of the rising number), or the reader misses events.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`. It writes the orders of six guests, starts the reader, and lets it crash once:

```bash norun
python3 broken.py
```

**What Lena reports:** "Since the last crash, an order is missing in the accounts. And another thing: after each restart of the writer, the events of the same guest land in a different file."

The right output:

```text title="Example run"
same partition after a restart: True
after the crash: 12 of 12 orders in the accounts
```

There are two mistakes. For each one, one place in the code has to be changed.

<details>
<summary>Solution</summary>

1. `partition` uses `hash(guest) % 4`. For texts, `hash` gives other values in each process. Take `zlib.crc32(guest.encode()) % 4`.
2. In `account`, `bookmark[number] += 1` comes **before** `book(event)`. After the crash, the event counts as read, but was never booked. First work, then the bookmark. `book` remembers the numbers of the orders, so that a repetition does no harm.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What happens to an event in a log after it has been read?
- It is deleted
- It is moved to the end
+ Nothing. Others can still read it
! Only the bookmark of the reader moves.

? What is the position of an entry in a log called? Type it.
= offset
! The bookmark is an offset that a reader has stored.

? A reader first works, then moves the bookmark. What can happen in a crash?
- An event is lost
+ An event is worked on twice
- The log is damaged
! That is "at least once". The work must stand it.

? How do you count exactly once when the result is in a database?
+ Store the result and the bookmark in the same transaction
- Move the bookmark twice
- Restart less often
! Then both are valid, or neither.

? Between which events is the order guaranteed?
- Between all in the log
+ Between those in the same partition
- Between those of the same second
! That is why all events of a guest get the same key.

? Why is Python's `hash()` unsuitable for choosing the partition?
- It is too slow
- It only works with numbers
+ It gives other values for texts in each process
! `zlib.crc32` always gives the same.

? A topic has 6 partitions. How many readers of one group can work at the same time?
+ At most 6
- As many as you like
- Exactly 1
! Each partition has one reader within the group.

? What is back pressure?
- The log is read backwards
+ A slow reader brakes the writer
- Old events are deleted
! In Python for example with `queue.Queue(maxsize=10)`.

? An order from 12:01 arrives at 12:07. To which minute does it belong in the statistics of sales?
+ 12:01, the event time
- 12:07, the processing time
- To neither of them
! How long one waits for such late ones is decided by the watermark.

? The accounts have calculated wrongly for a month because of a mistake in the program. What is the advantage of a log?
- The mistake would not have happened
- The log corrects itself
+ Repair the program, set the bookmark back, and calculate everything again
! The events are still there. Only the summary was wrong.
```

## Common mistakes

- **Events that are commands in disguise:** `send_mail` in a log. As soon as two groups read it, two mails go out.
- **Events that say too little:** `order 17 changed`. Then every reader asks the order service what has changed, and gets the state of **now**, not of then. Write into it what the readers need.
- **Work with effects outside when reading again.** Whoever reads from the beginning must not send all mails since January again. Separate projections (may be repeated) from actions.
- **Only counting, never comparing.** Without a second way to the same number, nobody notices the 3 percent.

## In production

- **An alarm for the lag, in minutes,** per group and partition. If only one partition is behind, it is a hot key or a poison pill.
- **A list of the events:** name, fields, who writes, who reads. After two years, nobody else will know. A *schema registry* checks automatically that new versions fit the old readers.
- **Keep for longer than your longest holidays.** 7 days are often too few. Disks are cheap.
- **Practise reading again,** before you need it. How long does a year take? Do the other systems stand it?

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/41-storage-engine/) | A storage engine with the same kind of log on the disk, checksum and repair included. [Channels](/programming/go/21-channels/) with a size are back pressure in memory |
| [Rust](/programming/rust/28-threads-and-channels/) | `sync_channel(10)` brakes the writer. Several well-known stream systems (Redpanda in C++, Fluvio in Rust) do without Java |
| Java | Kafka itself, and with Kafka Streams and Flink the most mature tools for windows and watermarks |
| Structures | Moving windows are a topic of their own in [algorithms](/programming/dsa/09-sliding-window/) |

## Oral questions

1. *Queue or log? Give an example of each.* Strong answer: task or fact, one or all, afterwards gone or not, order. ([Queue or log?](#queue-or-log))
2. *How do you get "exactly once"?* Strong answer: not by delivery, but by the effect. Bookmark in the transaction, or idempotent work. ([When do I move the bookmark?](#when-do-i-move-the-bookmark))
3. *How do you keep the order with ten readers?* Strong answer: key, partition, one reader per partition, hot keys, changing the number. ([Partitions](#partitions-order-but-only-where-it-matters))
4. *The reader cannot keep up. Your options?* Strong answer: four of them, lag in time, more partitions, faster work, what may be lost. ([When the writer is faster](#when-the-writer-is-faster))
5. *How do you calculate sales per minute when events come late?* Strong answer: two times, window, watermark, corrections. ([Late events, and windows](#late-events-and-windows))

## Cheat sheet

| Word | Meaning |
| --- | --- |
| Event | A fact in the past, never changed |
| Log, topic | A list to which one only adds |
| Offset | Position of an entry |
| Partition | A row with strict order. Chosen by the key |
| Group | Readers that share a bookmark and the work |
| Lag | Distance to the end. Alarm in minutes |
| At least once | Work, then the bookmark |
| Exactly once (effect) | Result and bookmark in one transaction |
| Back pressure | The slow one brakes the fast one |
| Compacting | Only the last one per key remains |
| Projection | A state calculated from events |
| Watermark | From here on, it is no longer waited for |

## Primary sources

- [Jay Kreps: The Log](https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying), the text that made the idea famous
- [Kafka documentation: design](https://kafka.apache.org/documentation/#design)
- [`confluent-kafka` for Python](https://docs.confluent.io/platform/current/clients/confluent-kafka-python/html/index.html)
- [Streaming 101, about event time and watermarks](https://www.oreilly.com/radar/the-world-beyond-batch-streaming-101/)

```next
One book, as many readers as you like, and each one can start from the beginning. You have built the heart of Kafka, and it even survives a power failure.
But the book lies on a single computer. If that one burns, everything is gone. So a second one must be there, and a third. And immediately, a question comes up that has kept clever people busy for forty years: if two of them say something different, who is right?
/programming/python/44-several-machines/ | Several machines
```
