---
title: A job queue, step by step
description: Build a queue that loses no job, even if you kill its workers in the middle. Leases, late workers, dead letters, idempotent work and the outbox, in 100 lines of Python.
sidebar:
  label: A job queue, step by step
  order: 42
---

*Tested with Python 3.14.6 and SQLite on Linux. Time: about two hours with the lab.*

```story
Since Saturday, everything unimportant happens "later". Sam has written it down in a list in memory: 300 mails, 40 receipts, the points of the day.
At 21:15, Sam delivers a new version. The program restarts. It takes two seconds.
The list is empty.
"Later" has become "never", for 340 things, and nobody knows which ones.
Next to the coffee machine, Mira has a rail for the order slips. Whoever begins one pulls it halfway out. When it is done, it goes on the nail. "If somebody falls over in the kitchen," says Mira, "their slip is still hanging there. Halfway out. Then somebody else takes it."
```

```guess
? A worker is switched off in the middle of a job. What must a good queue do with this job?
- Forget it, since it was already begun
+ Give it to somebody else after some time
- Wait until the same worker comes back
! But this means that a job can sometimes be done **twice**. There is no queue that does each job exactly once under all circumstances. You will see why, and how one gets along with it.
```

## The basics first

### What a queue is for

```boxes
title Taking an order
row without a queue
seg order | 20 ms | green
seg mail | 900 ms, the guest is waiting | red
seg points | 300 ms | red
row with a queue
seg order | 20 ms | green
seg note | 1 ms: "send mail, add points" | blue
```

The guest gets an answer after 21 milliseconds. A second program, the **worker**, does the rest. This brings three things:

1. **Speed** for the guest.
2. **Independence:** if the mail server is down, the notes wait. Nobody notices.
3. **Levelling:** at noon, 500 jobs come at once. The worker does them one after the other, instead of falling over.

### Step 1: a table instead of a list

A list in memory dies with the program. So the notes go into a [database](/programming/python/27-databases/). One row per job:

```python title="step1.py"
import json
import sqlite3


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.execute("PRAGMA journal_mode = WAL")
    with db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id    INTEGER PRIMARY KEY,
                kind  TEXT NOT NULL,
                data  TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'waiting'
            )""")
    return db


def add(db, kind, **data):
    with db:
        db.execute("INSERT INTO jobs (kind, data) VALUES (?, ?)", (kind, json.dumps(data)))


if __name__ == "__main__":
    db = connect("step1.db")
    add(db, "mail", to="ana", text="Thank you!")
    add(db, "points", guest="ana", points=3)
    for row in db.execute("SELECT * FROM jobs"):
        print(row)
```

```text
(1, 'mail', '{"to": "ana", "text": "Thank you!"}', 'waiting')
(2, 'points', '{"guest": "ana", "points": 3}', 'waiting')
```

- `timeout=10`: if another program is just writing, wait for up to 10 seconds.
- `journal_mode = WAL` lets several read while one writes.
- `data` is JSON, so each kind of job can have different details.

### Step 2: two workers, one job

A worker looks for a waiting job, marks it, does it. It sounds simple, and contains the oldest mistake in this field:

```python title="step2.py"
import multiprocessing
import time

from step1 import connect


def take_careless(db):
    row = db.execute("SELECT id FROM jobs WHERE state = 'waiting' ORDER BY id LIMIT 1").fetchone()
    if row is None:
        return None
    time.sleep(0.001)
    with db:
        db.execute("UPDATE jobs SET state = 'running' WHERE id = ?", row)
    return row[0]


def take(db):
    with db:
        row = db.execute("""
            UPDATE jobs SET state = 'running'
            WHERE id = (SELECT id FROM jobs WHERE state = 'waiting' ORDER BY id LIMIT 1)
            RETURNING id""").fetchone()
    return row and row[0]


def work(take, path, done):
    db = connect(path)
    while (id := take(db)) is not None:
        done.put(id)
    done.put(None)


if __name__ == "__main__":
    for function in (take_careless, take):
        path = f"{function.__name__}.db"
        db = connect(path)
        with db:
            db.executemany("INSERT INTO jobs (kind, data) VALUES (?, ?)", [("mail", "{}")] * 200)
        done = multiprocessing.Queue()
        workers = [multiprocessing.Process(target=work, args=(function, path, done)) for _ in range(4)]
        for worker in workers:
            worker.start()
        ids, finished = [], 0
        while finished < 4:
            id = done.get()
            if id is None:
                finished += 1
            else:
                ids.append(id)
        print(f"{function.__name__:<14}{len(ids)} mails for 200 jobs, {len(set(ids))} different")
```

```text title="Example run"
take_careless 684 mails for 200 jobs, 200 different
take          200 mails for 200 jobs, 200 different
```

Three small things in the code:

- `return row and row[0]`: if `row` is `None`, the result is `None`, otherwise it is `row[0]`. `and` gives back the first value that counts as false, or else the last one.
- Each worker puts the numbers of its jobs into the common queue `done`, and at its end a `None`. When four `None`s have come, all are finished.
- `len(ids)` counts every mail, `len(set(ids))` each job only once.

Between "is it still free?" and "I will take it", others look, too. That is a [race](/programming/python/28-threads/), only across processes. `take` does both in **one** command. The database lets only one writer in at a time, so nobody comes in between. `RETURNING` gives back the changed row.

```scene
title The rail with the slips
o cafe 0,0.6 "order" "writes slips"
q list 40,0.6 "the queue" "waiting, running"
a gear 80,0 "worker 1"
b gear 80,1.2 "worker 2"
n yes 100,0.6 "the nail" "done"
step The order writes a slip, and is finished at once. | o>q "mail to ana" blue | hi q
step Worker 1 takes it, in one single movement. For all others, it is gone. | q>a "job 1, until 12:05" green | hi a
step Worker 1 falls over. The slip still says "worker 1, until 12:05". | | hi a
step 12:05 has passed. The slip counts as free again, and worker 2 takes it. | q>b "job 1, second attempt" orange | hi b
step Done, and onto the nail. | b>n "done" green | hi n
```

:::tip[First visit?]
You now know the core idea: notes in a table, taken in one command. If you only want to **use** a queue, read "Do it twice without harm" and "Ready-made queues" next. Whoever wants to know how it survives a crash, reads on.
:::

## Why this matters

Queues are everywhere, often under other names: Kubernetes works through a queue of changes, a pipeline is a queue, mail servers have been one for forty years. And whoever uses one meets the same four questions every time: What if a worker dies? What if it is only slow? What if a job always fails? What if it is done twice?

Those who have never built one learn the answers from failures. You build one now, and it stays under 100 lines. After that, you will read the manual of every other queue as if you had written it.

## Objectives

After this page you can:

- build a queue on a database, with several workers
- explain a lease, and choose its length
- stop a worker that has been presumed dead from doing damage
- sort out jobs that always fail
- write work so that doing it twice does no harm
- prevent an order from being stored without its job

## Prerequisites

- [Databases](/programming/python/27-databases/): transactions
- [Processes](/programming/python/29-processes/), [Living with failure](/programming/python/41-failure/)
- [Containers](/programming/python/38-containers/): `SIGTERM`

## Mental model

```mermaid
stateDiagram-v2
  [*] --> waiting: add
  waiting --> running: take, with a lease
  running --> done: finish
  running --> waiting: fail, try later
  running --> waiting: lease expired
  running --> dead: too many attempts
  dead --> waiting: a person says "again"
```

A job is always in exactly **one** state, and each arrow is **one** transaction. If the power goes off, it is before or after the arrow, never in between.

## In depth

### Step 3: the lease

If a worker is killed, its job remains `running` forever. How do you notice that it is dead? You cannot: a dead worker and a slow one look the same from outside. So the job is only **lent**, until a certain time. This is called a *lease*:

```python title="queue3.py"
import json
import sqlite3
import time


class Jobs:
    def __init__(self, path, lease=30.0, clock=time.time):
        self.lease, self.clock = lease, clock
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute("PRAGMA journal_mode = WAL")
        with self.db:
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id       INTEGER PRIMARY KEY,
                    kind     TEXT NOT NULL,
                    data     TEXT NOT NULL,
                    state    TEXT NOT NULL DEFAULT 'waiting',
                    attempt  INTEGER NOT NULL DEFAULT 0,
                    until    REAL NOT NULL DEFAULT 0
                )""")

    def add(self, kind, **data):
        with self.db:
            return self.db.execute(
                "INSERT INTO jobs (kind, data) VALUES (?, ?)", (kind, json.dumps(data))).lastrowid

    def take(self):
        """Lend the next job, and return (id, attempt, kind, data), or None."""
        now = self.clock()
        with self.db:
            row = self.db.execute("""
                UPDATE jobs SET state = 'running', attempt = attempt + 1, until = ?
                WHERE id = (SELECT id FROM jobs
                            WHERE state = 'waiting' OR (state = 'running' AND until <= ?)
                            ORDER BY id LIMIT 1)
                RETURNING id, attempt, kind, data""", (now + self.lease, now)).fetchone()
        return row and (*row[:3], json.loads(row[3]))

    def finish(self, id, attempt):
        """Mark as done. Return False if the job no longer belongs to this attempt."""
        with self.db:
            return self.db.execute(
                "UPDATE jobs SET state = 'done' WHERE id = ? AND attempt = ? AND state = 'running'",
                (id, attempt)).rowcount == 1
```

(`lastrowid` in `add` is the number that the database has given to the new row.)

New are two columns, `attempt` and `until`, and the second half of the `WHERE`: a job that is running, but whose time has expired, counts as free.

Now the hard test. A worker takes a job, and is killed with `SIGKILL` in the middle of it, without any chance to clean up:

```python title="worker3.py"
import os
import sys
import time

from queue3 import Jobs

jobs = Jobs("queue3.db", lease=1.0)
while (job := jobs.take()) is None:
    time.sleep(0.1)
id, attempt, kind, data = job
print(f"{sys.argv[1]}: job {id}, attempt {attempt}: {kind} to {data['to']}", flush=True)
time.sleep(0.5)
if sys.argv[1] == "worker 1":
    os.kill(os.getpid(), 9)
print(f"{sys.argv[1]}: finished:", jobs.finish(id, attempt))
```

```bash
python3 -c "from queue3 import Jobs; Jobs('queue3.db').add('mail', to='ana')"
python3 worker3.py "worker 1" 2>/dev/null; echo "exit code $?"
python3 worker3.py "worker 2"
```

```text
worker 1: job 1, attempt 1: mail to ana
/bin/bash: line 2:  2992 Killed                  python3 worker3.py "worker 1" 2> /dev/null
exit code 137
worker 2: job 1, attempt 2: mail to ana
worker 2: finished: True
```

137 means killed, as in [Containers](/programming/python/38-containers/). The job was not lost.

**How long should a lease be?** Too short, and a slow job is given out twice. Too long, and after a crash, everything waits for it. The usual way out: a short one, for example 30 seconds, and the worker **extends** it as long as it lives. This is called a *heartbeat*. You will build `extend` in the lab, and the heartbeat itself in exercise 4.

### Step 4: the dead man who comes back

Now the case that hardly anybody thinks of. The worker is **not** dead. It was only stopped for a minute, for example because the machine was overloaded, or somebody closed the lid of the laptop. Then it wakes up, and carries on, as if nothing had happened:

```python title="late.py"
from queue3 import Jobs

now = 0
jobs = Jobs(":memory:", lease=30, clock=lambda: now)
jobs.add("mail", to="ana")

first = jobs.take()
print("12:00 worker 1 takes job", first[0], "attempt", first[1], "and falls asleep")
now = 60
second = jobs.take()
print("12:01 worker 2 takes job", second[0], "attempt", second[1])
print("12:01 worker 1 wakes up, finish:", jobs.finish(first[0], first[1]))
print("12:02 worker 2 is ready, finish:", jobs.finish(second[0], second[1]))
```

```text
12:00 worker 1 takes job 1 attempt 1 and falls asleep
12:01 worker 2 takes job 1 attempt 2
12:01 worker 1 wakes up, finish: False
12:02 worker 2 is ready, finish: True
```

The `False` is the point. `finish` asks not only for the job, but also for the **attempt**. Worker 1 has the slip with the number 1, but the valid one is number 2 by now. Such a number, which rises with each handing out, is called a **fencing token**: whoever comes with an old one stays outside of the fence.

Without this check, worker 1 could change a job that no longer belongs to it. It would be marked as done, although worker 2 is still in the middle of it. Worse, if worker 1 reports a **failure**: then the job is `waiting` again, and a third worker takes it, or it even ends as `dead`, although worker 2 is just finishing it properly. The state would no longer say what is really happening.

### Step 5: jobs that never work

An order with the address `ana@@example` will fail forever. Without a rule, the worker takes it again and again, and does nothing else any more. This is called a **poison pill**. Two rules help:

1. **Pauses that grow:** after a failure, the job is `waiting` again, but only from a later time on. 1 minute, 2, 4, 8, as with [retries](/programming/python/25-http-and-apis/#try-again-but-politely).
2. **An end:** after, for example, 5 attempts, it goes into the state `dead`, together with the last error. This is the **dead letter queue**, after the office at the post where letters without a recipient end up.

A job in there is not rubbish. It is a promise that you have not kept. So: an alarm when one arrives, and a way to say "again" after the cause has been repaired.

And count the attempt when **taking**, not when failing. If a job makes the worker crash (because it needs too much memory, for example), then nobody ever gets to report a failure. If the attempt is counted beforehand, this one ends up with the dead letters after five crashes, too.

### Do it twice without harm

Why can no queue guarantee "exactly once"? Look at the last two steps of a worker:

```text
1.  send mail
2.  finish(job)
```

If it dies **between** 1 and 2, the mail is out, but the job is not finished. So it comes a second time. If you turn the order round, first `finish` and then send, the mail can be lost. There is no third order. You have the choice:

| Order | Name | Means |
| --- | --- | --- |
| Finish, then do | at most once | Something can be lost. Good for measurements that come again in a second |
| **Do, then finish** | **at least once** | Something can happen twice. The normal choice |

So the **work** must stand being done twice. This is called *idempotent*, and there are three ways:

**1. Set instead of add.** "Points = 13" can be repeated, "points + 3" cannot.

**2. Do the work and the finishing in one transaction.** This only works if both are in the same database. Then it really is exactly once.

**3. Remember what has been done,** in the same transaction as the effect:

```python title="twice.py"
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE points (guest TEXT PRIMARY KEY, points INTEGER);
    CREATE TABLE seen (job INTEGER PRIMARY KEY);
    INSERT INTO points VALUES ('ana', 10);
""")


def add_points(job, guest, points):
    with db:
        new = db.execute("INSERT OR IGNORE INTO seen VALUES (?)", (job,)).rowcount
        if new:
            db.execute("UPDATE points SET points = points + ? WHERE guest = ?", (points, guest))


for attempt in range(3):
    add_points(job=7, guest="ana", points=3)
    print("after attempt", attempt + 1, db.execute("SELECT points FROM points").fetchone()[0])
```

```text
after attempt 1 13
after attempt 2 13
after attempt 3 13
```

For foreign services: give the number of the job along as an [idempotency key](/programming/python/25-http-and-apis/#never-order-twice). For a mail, a small rest remains. A second "Thank you!" is unpleasant, but not terrible. A lost one could be.

### The outbox: order and job, both or neither

```python norun
store_order(order)
queue.add("mail", to=order.guest)
```

What if the program dies between the two lines? Then there is an order without a mail. If you swap them, there may be a mail without an order. If orders and queue are in the **same database**, the solution is one word: *transaction*.

```python title="outbox.py"
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE orders (id INTEGER PRIMARY KEY, guest TEXT);
    CREATE TABLE jobs (id INTEGER PRIMARY KEY, kind TEXT, data TEXT);
""")


def order(guest, crash=False):
    with db:
        id = db.execute("INSERT INTO orders (guest) VALUES (?)", (guest,)).lastrowid
        if crash:
            raise SystemExit("power failure")
        db.execute("INSERT INTO jobs (kind, data) VALUES ('mail', ?)", (str(id),))


order("ana")
try:
    order("ben", crash=True)
except SystemExit as error:
    print(error)
for table in ("orders", "jobs"):
    print(table, db.execute(f"SELECT count(*) FROM {table}").fetchone()[0])
```

```text
power failure
orders 1
jobs 1
```

Ben's order does not exist, and neither does his mail. This is right: he has seen an error, and orders again.

And if the queue is somewhere else, for example in the cloud, or in **Redis**, a server that keeps keys and values in memory? Then you still write the job into a table **first**, the *outbox*, in the same transaction. A small second program carries it from there to the real queue. It may do so twice, since at-least-once applies anyway.

This is the strongest argument for starting with a queue in your own database: **no second system, and no gap in between.**

### The whole worker

```python title="worker.py"
import signal
import threading
import time

from queue3 import Jobs

stop = threading.Event()
signal.signal(signal.SIGTERM, lambda number, frame: stop.set())


def send_mail(to):
    time.sleep(0.3)
    print("mail to", to, flush=True)


HANDLERS = {"mail": send_mail}
jobs = Jobs("worker.db")
while not stop.is_set():
    job = jobs.take()
    if job is None:
        stop.wait(0.2)
        continue
    id, attempt, kind, data = job
    try:
        HANDLERS[kind](**data)
    except Exception as error:
        print(f"job {id}, attempt {attempt}: {type(error).__name__}: {error}", flush=True)
    else:
        jobs.finish(id, attempt)
print("no new jobs, bye")
```

```bash
python3 -c "
from queue3 import Jobs
jobs = Jobs('worker.db')
for guest in ('ana', 'ben', 'carla'):
    jobs.add('mail', to=guest)"
python3 worker.py & sleep 0.6
kill -TERM $!; wait $!
python3 -c "
import sqlite3
print(sqlite3.connect('worker.db').execute('SELECT id, state FROM jobs').fetchall())"
```

```text title="Example run"
mail to ana
mail to ben
no new jobs, bye
[(1, 'done'), (2, 'done'), (3, 'waiting')]
```

`SIGTERM` came during a mail. The worker finished it, took no new one, and left. The rest is waiting for the next version. Sam's delivery at 21:15 would have gone unnoticed.

**Two things are still missing here,** since `queue3.py` cannot do them yet:

- After an error, this worker only prints a line. The job comes back when its lease is over, again and again, without a growing pause, and never becomes `dead`. That is exactly what step 5 forbids. The method `fail` for this comes in the lab.
- `finish` may return `False`. That belongs into the log as a warning.

**If there is nothing to do,** the worker asks every 0.2 seconds. That is called *polling*. It is simple and robust. With PostgreSQL, `LISTEN` and `NOTIFY` can wake it up at once. But keep the polling as a safety net, since a wake-up call can get lost.

### With PostgreSQL: several takers at once

In SQLite, only one writes at a time. This is enough for some hundred jobs per second. PostgreSQL can do more, with one addition:

```sql
UPDATE jobs SET state = 'running', attempt = attempt + 1, until = now() + interval '30 seconds'
WHERE id = (SELECT id FROM jobs
            WHERE state = 'waiting' OR (state = 'running' AND until <= now())
            ORDER BY id LIMIT 1
            FOR UPDATE SKIP LOCKED)
RETURNING id, attempt, kind, data;
```

`FOR UPDATE` locks the chosen row, and **`SKIP LOCKED`** says: "if somebody is already holding it, do not wait, take the next one". So ten workers take ten different jobs at the same time. Nearly all queues on PostgreSQL are built on these two words.

After some months, such a table has millions of `done` jobs and ten open ones. An index that contains **only the open ones** stays tiny. It is called a *partial index*:

```sql
CREATE INDEX CONCURRENTLY open_jobs ON jobs (id) WHERE state IN ('waiting', 'running');
```

PostgreSQL only uses it if the query excludes the finished ones as clearly as the index does, so repeat the condition: `WHERE state IN ('waiting', 'running') AND ...`. And one property of PostgreSQL hits queues especially hard: each `UPDATE` writes a new version of the row, and the old one stays behind as a *dead row*, until the cleaner `VACUUM` comes. A job is changed at least twice. So check with `SELECT n_live_tup, n_dead_tup, last_autovacuum FROM pg_stat_user_tables WHERE relname = 'jobs'` whether the cleaner keeps up. A transaction that stays open for hours keeps it from doing so.

### What you must watch

| Number | Means |
| --- | --- |
| **Age of the oldest waiting job** | The most important one. 5,000 waiting jobs are fine, if the oldest is 3 seconds old |
| Waiting | If it only ever grows, there are too few workers |
| Attempts per job | If it rises, something is wrong in the work, or the lease is too short |
| Dead | Each single one wants to be looked at |

And clean up: delete what has been `done` for some days. Otherwise, the table grows forever, and `take` becomes slow. An index on `(state, id)` helps, too.

**Order is not guaranteed.** With two workers, job 5 may be finished before job 4. If "cancel" must not overtake "order", then a queue is the wrong tool, or both need the same key. This is the topic of the [next page](/programming/python/43-streams/).

### Ready-made queues

| Name | Needs | Good for |
| --- | --- | --- |
| Celery | Redis or RabbitMQ | The old hand. Can do everything, has many settings |
| RQ, Dramatiq | Redis (Dramatiq also RabbitMQ) | Simpler, smaller |
| Procrastinate | PostgreSQL | No second system, transaction with your data |
| SQS, Cloud Tasks, Service Bus | the cloud | Nobody has to operate it |

Behind the names, there are only a few kinds of systems, and each has its own answer to "what if a worker dies?":

| | A worker dies in the middle | What is good | What is missing |
| --- | --- | --- | --- |
| **Your database** | The lease runs out | One transaction with the order | Very many jobs per second |
| **Redis**, a server that keeps everything in memory | With the simple `BLPOP` (take and delete), the job is **gone** | Very fast, simple | After a power failure, the last second may be missing, or everything, depending on the setting |
| **RabbitMQ**, a server only for queues, and SQS | Without a confirmation, the job is handed out again | Confirming, trying again and dead letters are built in | One more system, no common transaction |
| **Kafka**, a log | The bookmark stays where it was | Many readers, reading again from the beginning | Confirming, a pause or a priority for a **single** job |

With Redis, there is a safer way than `BLPOP`: `BLMOVE` moves the job into a second list, in one step, and it is only deleted from there when it is finished. Somebody then has to look regularly for what has been lying there for too long. That is the lease again, only by hand. Kafka's way is the topic of the next page.

You know the questions to ask them by now: what does the lease look like (in SQS, it is called *visibility timeout*)? Is a job confirmed **before** or **after** the work? (Celery: before! `task_acks_late=True` changes it.) Where do the dead letters go? Does Redis write to disk, or is everything gone after a power failure?

```fact
The word "queue" is five letters, and four of them are waiting.
Only the first one is pronounced. The others stand behind it, in silence. The word comes from the French word for "tail". Computers had queues early on, too: around 1950, at the EDSAC computer in Cambridge, paper tapes with programs hung on a line like laundry, and the operator took the next one from the front.
```

## Worked example

**Problem:** the harbour branch reports: "Some guests get the receipt three times." The queue has a lease of 30 seconds.

**1. What do three times mean?** Three attempts, of which each got as far as the mail. So look at the attempts:

```sql
SELECT attempt, count(*) FROM jobs WHERE kind = 'receipt' GROUP BY attempt;
```

Most have 1. About 40 have 3 or more. The table does not say from when they are, but the log of the workers does: all of them are from Friday, between 18:00 and 19:00.

**2. What was then?** The receipts of the airport, with thousands of lines. Making the PDF took 50 seconds. The lease was 30.

**3. What happened:** follow the clock.

| Second | Worker 1 | Worker 2 | Worker 3 |
| --- | --- | --- | --- |
| 0 | takes the job, until 30 | | |
| 30 | still making the PDF | takes the same job, until 60 | |
| 50 | **sends the mail**. `finish`: `False` | making the PDF | |
| 60 | | still making the PDF | takes the same job, until 90 |
| 80 | | **sends the mail**. `finish`: `False` | making the PDF |
| 110 | | | **sends the mail** |

This could go on forever, since each one is too slow. It stopped at three because at second 90, all workers were busy with other large receipts, and nobody took it a fourth time. So the third one was still the valid one at second 110, and its `finish` counted. Nobody had looked at the two `False` before.

**4. Three repairs, in this order:**

- **Heartbeat:** the worker extends its lease every 10 seconds, as long as it is working.
- **Do not ignore `False`:** write it into the log as a warning. It always means "the lease is too short, or the machine was standing still".
- **Two jobs instead of one:** first "make the PDF", which may run as often as it likes, then "send". Now, a repetition can only affect the quick part.

**5. And the guarantee?** There is none for the mail. But "three times" has become "once in a blue moon, twice".

## Demo lab

Files are in
[`labs/programming/python/42-job-queue`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/42-job-queue).

Write `jobs.py` with the class `Jobs(path, lease=30.0, max_attempts=5, base=60.0, clock=time.time)`. Start from `queue3.py`, and extend it:

1. `add(kind, data, *, key=None, delay=0)` returns the number. `data` is a dictionary. With a `key`, there is only ever one job: a second `add` with the same key returns the number of the first. With `delay`, it may only be taken after that many seconds.
2. `take()` returns a `Job(id, attempt, kind, data)` (a named tuple or a data class), or `None`. Oldest first. If a job whose lease has expired already has `max_attempts` attempts, it is not handed out again, but becomes `dead`.
3. `finish(job)` and `extend(job)` return `True`, or `False` if the job no longer belongs to this attempt. `extend` renews the lease from now on. If the lease has expired, but nobody else has taken the job, both still work.
4. `fail(job, error)` returns `True` or `False` in the same way. The job waits for `base * 2 ** (attempt - 1)` seconds. After `max_attempts`, it becomes `dead`. The text of the last error is kept.
5. `dead()` returns a list of `(id, kind, data, error)`. `revive(id)` lets a dead one start again with zero attempts.
6. `stats()` returns `{"waiting": ..., "running": ..., "done": ..., "dead": ...}`.
7. `python3 check.py ~/python/jobs.py`. At the end, it starts four workers with 500 jobs, and kills them again and again with `SIGKILL`. Expected: `10 of 10 correct`.

<details>
<summary>Solution</summary>

```python title="jobs.py" norun
"""A job queue in SQLite. A job is done at least once, even if workers are killed."""

import json
import sqlite3
import time
from typing import Any, NamedTuple


class Job(NamedTuple):
    id: int
    attempt: int
    kind: str
    data: dict[str, Any]


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id      INTEGER PRIMARY KEY,
    kind    TEXT NOT NULL,
    data    TEXT NOT NULL,
    key     TEXT UNIQUE,
    state   TEXT NOT NULL DEFAULT 'waiting',
    attempt INTEGER NOT NULL DEFAULT 0,
    until   REAL NOT NULL,
    error   TEXT
)"""


class Jobs:
    """`until` means: not before this time (waiting), or lent until this time (running)."""

    def __init__(self, path, lease=30.0, max_attempts=5, base=60.0, clock=time.time):
        self.lease, self.max_attempts, self.base, self.clock = lease, max_attempts, base, clock
        self.db = sqlite3.connect(path, timeout=30)
        self.db.execute("PRAGMA journal_mode = WAL")
        with self.db:
            self.db.execute(SCHEMA)
            self.db.execute("CREATE INDEX IF NOT EXISTS next_job ON jobs (state, until)")

    def add(self, kind, data, *, key=None, delay=0):
        with self.db:
            row = self.db.execute(
                "INSERT INTO jobs (kind, data, key, until) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (key) DO NOTHING RETURNING id",
                (kind, json.dumps(data), key, self.clock() + delay),
            ).fetchone()
            if row is None:
                row = self.db.execute("SELECT id FROM jobs WHERE key = ?", (key,)).fetchone()
        return row[0]

    def take(self):
        now = self.clock()
        with self.db:
            self.db.execute(
                "UPDATE jobs SET state = 'dead', error = coalesce(error, 'the worker disappeared') "
                "WHERE state = 'running' AND until <= ? AND attempt >= ?",
                (now, self.max_attempts),
            )
            row = self.db.execute(
                "UPDATE jobs SET state = 'running', attempt = attempt + 1, until = ? "
                "WHERE id = (SELECT id FROM jobs WHERE state IN ('waiting', 'running') AND until <= ? "
                "            ORDER BY id LIMIT 1) "
                "RETURNING id, attempt, kind, data",
                (now + self.lease, now),
            ).fetchone()
        return row and Job(*row[:3], json.loads(row[3]))

    def _change(self, job, changes, *values):
        """Change a job, but only if it still belongs to this attempt."""
        with self.db:
            return self.db.execute(
                f"UPDATE jobs SET {changes} WHERE id = ? AND attempt = ? AND state = 'running'",
                (*values, job.id, job.attempt),
            ).rowcount == 1

    def finish(self, job):
        return self._change(job, "state = 'done'")

    def extend(self, job):
        return self._change(job, "until = ?", self.clock() + self.lease)

    def fail(self, job, error):
        if job.attempt >= self.max_attempts:
            return self._change(job, "state = 'dead', error = ?", str(error))
        pause = self.base * 2 ** (job.attempt - 1)
        return self._change(job, "state = 'waiting', until = ?, error = ?", self.clock() + pause, str(error))

    def dead(self):
        rows = self.db.execute("SELECT id, kind, data, error FROM jobs WHERE state = 'dead' ORDER BY id")
        return [(id, kind, json.loads(data), error) for id, kind, data, error in rows]

    def revive(self, id):
        with self.db:
            self.db.execute(
                "UPDATE jobs SET state = 'waiting', attempt = 0, until = ? WHERE id = ? AND state = 'dead'",
                (self.clock(), id),
            )

    def stats(self):
        found = dict(self.db.execute("SELECT state, count(*) FROM jobs GROUP BY state"))
        return {state: found.get(state, 0) for state in ("waiting", "running", "done", "dead")}
```

All changes by a worker go through `_change`. So the check of the attempt is in **one** place, and cannot be forgotten. The f-string there is harmless: `changes` comes only from this class, never from outside.

One small thing: after `revive`, the attempts begin at 1 again. A worker that had been asleep since the very first attempt could then slip through. If you want to be completely sure, use a second column that never goes back.

</details>

## Exercises

**Recall**

1. Why is `SELECT` followed by `UPDATE` not enough for taking a job?
2. What is a lease, and what happens when it expires?
3. What does `finish` return for a worker that comes too late, and why?

**Apply**

4. Let `worker.py` use your `jobs.py` from the lab, with a new database file. Then write a heartbeat for it: a thread that calls `extend` every 10 seconds as long as the job is running. Mind: a connection to SQLite belongs to one thread.
5. Which of these jobs are idempotent, and how do you repair the others? a) "set the price of cake to 420", b) "raise the price of cake by 20", c) "delete picture 7", d) "send Ana 10 euros".
6. Add priorities: jobs of the kind `alarm` before all others. What must not happen to the others?

**Troubleshoot**

7. The queue has 40,000 waiting jobs, ten workers, and the CPU of all of them is at 2 percent. What are they waiting for, and what do you check?
8. Since the last delivery, the same job comes again and again, the attempts rise, but there is no error message anywhere. What is happening to the workers?
9. Some orders have no job, although `add` comes directly after `store_order`. Explain it.

**Design**

10. A job renders a video, and takes 3 hours. How do you deal with lease, restart and delivery of new versions?
11. When is a queue the wrong solution, although something takes long?
12. Each night at 3, a report should be made, exactly once, although three schedulers are running, for safety. How?

<details>
<summary>Solutions</summary>

1. Between the two, another worker can see the same row. Both take it.
2. A loan with an end. After that, the job counts as free, and somebody else may take it.
3. `False`, since the attempt number is no longer valid. Otherwise it would mark somebody else's work as finished.
4. ```python norun
   def keep_alive(job, done):
       jobs = Jobs("heart.db")
       while not done.wait(10):
           if not jobs.extend(job):
               print("lost job", job.id)
               return


   done = threading.Event()
   thread = threading.Thread(target=keep_alive, args=(job, done))
   thread.start()
   try:
       handle(job)
   finally:
       done.set()
       thread.join()
   ```

   It opens a connection of its own.
5. a) yes. b) no: remember the number of the job, or write the target price into it. c) yes, if "already gone" is not an error. d) no, and this is the most dangerous one: with the number of the job as the key for the bank.
6. `ORDER BY kind != 'alarm', id`. The comparison gives 0 for alarms and 1 for all others, and 0 comes first when sorting. The others must not starve: if alarms come without a pause, nothing else is ever done. Better: reserve one worker for the rest.
7. They are waiting for something from outside, for example a slow mail server. More workers may help, or a limit there prevents it. Look at the duration per job, and at the timeout.
8. They die, probably with 137 for lack of memory. A killed process cannot report anything. `attempt` is counted when taking, so the job ends up with the dead letters after some time.
9. The program was stopped between the two lines, for example at a delivery. Both into one transaction, or an outbox.
10. A short lease with a heartbeat. Cut it into parts of a few minutes, and store after each one how far you are. So a restart costs minutes instead of hours. When delivering, let old workers finish, and give only new jobs to the new ones.
11. When the guest needs the result at once in order to go on. Or when the order must be kept strictly. Or when it takes long because a database index is missing.
12. All three call `add("report", {...}, key="report-2027-03-01")`. The key lets the job into the queue only once. It may still be **worked on** twice, after a crash. So the report must stand that, for example by always being written to the same file name.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`, Sam's version of `finish` and `take`, with a simulated morning:

```python title="broken.py" norun
class Jobs:
    def __init__(self):
        self.jobs = {}

    def add(self, text):
        self.jobs[len(self.jobs) + 1] = {"text": text, "state": "waiting", "attempt": 0, "until": 0}

    def take(self, now):
        for id, job in self.jobs.items():
            if job["state"] == "waiting" or job["state"] == "running" and job["until"] <= now:
                job.update(state="running", until=now + 30)
                return id, job["attempt"]

    def finish(self, id, attempt):
        self.jobs[id]["state"] = "done"

    def fail(self, id, attempt):
        job = self.jobs[id]
        job["attempt"] += 1
        job["state"] = "dead" if job["attempt"] >= 3 else "waiting"
```

The program `try_it.py` next to it plays two scenes with it. **What Lena reports:** "Scene 1: a job that crashes the worker each time comes again forever. Scene 2: a worker wakes up late, and the job counts as done, although another one is still in the middle of it."

The right output:

```text title="Example run"
scene 1: handed out 3 times, then dead
scene 2: late worker refused, job is done by attempt 2
```

`python3 try_it.py broken` runs both scenes with your file `broken.py`.

<details>
<summary>Solution</summary>

1. The attempt is only counted in `fail`. A worker that crashes never gets there. Count in `take`, and sort out there what has had enough attempts:

```python norun
    def take(self, now):
        for id, job in self.jobs.items():
            expired = job["state"] == "running" and job["until"] <= now
            if expired and job["attempt"] >= 3:
                job["state"] = "dead"
            elif job["state"] == "waiting" or expired:
                job.update(state="running", until=now + 30, attempt=job["attempt"] + 1)
                return id, job["attempt"]
```

2. `finish` and `fail` get `attempt`, but do not look at it. Both must refuse when it no longer fits:

```python norun
    def _mine(self, id, attempt):
        return self.jobs[id]["state"] == "running" and self.jobs[id]["attempt"] == attempt

    def finish(self, id, attempt):
        if not self._mine(id, attempt):
            return False
        self.jobs[id]["state"] = "done"
        return True

    def fail(self, id, attempt):
        if not self._mine(id, attempt):
            return False
        self.jobs[id]["state"] = "dead" if attempt >= 3 else "waiting"
        return True
```

An argument that a function gets and never uses is always worth a second look.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Why does a job get a lease instead of simply the state "running"?
- So that it is done more quickly
+ So that it becomes free again if the worker dies
- So that others can see who is working
! Nobody can report their own sudden death.

? What does "at least once" mean?
- A job is always done exactly once
- A job can be lost
+ A job is never lost, but may be done twice
! That is why the work must stand being repeated.

? What is a fencing token good for?
+ To refuse a worker that comes back too late
- To encrypt the job
- To sort the jobs
! The number rises with each handing out. Old numbers no longer count.

? When is the attempt counted, so that crashes are included?
- When failing
+ When taking
- When finishing
! A crashed worker does not report anything any more.

? What is called "dead letter queue"?
- Finished jobs
- Jobs that are waiting for a worker
+ Jobs that have failed too often, and wait for a person
! They need an alarm, and a way back.

? Which two words let several workers in PostgreSQL take different jobs at the same time, without waiting for each other? Type them.
= SKIP LOCKED
! `FOR UPDATE SKIP LOCKED`: what somebody else is holding is passed over.

? Order and job should both be stored, or neither. What is the simplest solution?
- First the job, then the order
+ Both in one transaction, in the same database
- A longer pause in between
! If the queue is elsewhere, there is an outbox table.

? Which number tells you best whether the queue is healthy?
- The number of finished jobs
- The number of workers
+ The age of the oldest waiting job
! Many waiting jobs are fine, as long as they do not wait long.

? What does a worker do at `SIGTERM`?
+ Finish the current job, take no new one, end itself
- Stop at once
- Do all waiting jobs quickly
! And if the time is not enough, the lease catches it.

? Which work can be repeated without harm?
- "Add 3 points"
+ "Set the points to 13"
- "Transfer 10 euros"
! Setting instead of adding is the simplest way to idempotent work.
```

## Common mistakes

- **Large things in the job.** Put the *number* of the picture in it, not the picture. The queue remains small, and the worker gets the current state.
- **Passwords in `data`.** They stay in the table for days, and appear in each overview.
- **Changing the form of a job** while old ones are still waiting. After the delivery, the new worker reads old notes. First the worker that understands both, then the one that writes the new form.
- **An unknown `kind` as a reason to crash.** During a delivery, old and new workers run side by side.

## In production

- **Several small queues** for different things: mails must not wait behind a thousand videos.
- **A limit for waiting jobs.** A queue that grows without end only hides that something is wrong. From a certain number on, `add` says no.
- **A page for people:** what is dead, why, and a button "again".
- **Practise it:** kill a worker during working hours. If nobody notices, it is right.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/42-message-queue/) | A queue as a server of its own, with network, promises, and a log on the disk |
| [Ruby](/programming/deploying/14-ruby/) | Sidekiq with Redis, the model for many others. Since Rails 8, Solid Queue, in the database with `SKIP LOCKED` |
| [Rust](/programming/rust/32-tokio/) | Channels in Tokio are queues in memory. For jobs that must survive, a database is needed there, too |
| Structures | Priorities and times are found with a [heap](/programming/dsa/23-heaps/), waiting lines in memory with a [deque](/programming/dsa/15-queues/) |

## Oral questions

1. *Design a job queue on a database.* Strong answer: states, taking in one command, lease, attempt, dead letters, index, cleaning up. ([Mental model](#mental-model))
2. *Why is there no "exactly once"?* Strong answer: the gap between doing and confirming, both orders, exception: same transaction. ([Do it twice without harm](#do-it-twice-without-harm))
3. *A worker stands still for a minute, and then carries on. What can go wrong?* Strong answer: lease, second worker, fencing token, effects outside. ([Step 4](#step-4-the-dead-man-who-comes-back))
4. *Your queue is growing. What do you do?* Strong answer: age of the oldest, inflow against outflow, duration per job, limits behind it, more workers, saying no. ([What you must watch](#what-you-must-watch))
5. *Queue in the database or a system of its own?* Strong answer: transaction, operation, load, several consumers. ([Ready-made queues](#ready-made-queues))

## Cheat sheet

| Problem | Solution |
| --- | --- |
| Two take the same one | `UPDATE ... WHERE id = (SELECT ...) RETURNING` |
| Worker dies | Lease with `until` |
| Job takes longer | Heartbeat with `extend` |
| Worker comes back late | Check the attempt number at each change |
| Always fails | Growing pauses, then `dead` |
| Crashes the worker | Count the attempt when taking |
| Done twice | Set instead of add, table `seen`, idempotency key |
| Order without a job | One transaction, or an outbox |
| Only once per day | `key` with the date |
| PostgreSQL | `FOR UPDATE SKIP LOCKED` |

## Primary sources

- [SQLite: `RETURNING`](https://www.sqlite.org/lang_returning.html), [WAL](https://www.sqlite.org/wal.html)
- [PostgreSQL: `SKIP LOCKED`](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE)
- [Martin Kleppmann: how to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html), about leases and fencing tokens
- [Amazon SQS: visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)

```next
You can kill a worker, and no slip is lost. Few people have ever built this themselves.
A slip on the nail is finished, and nobody looks at it again. But now the kitchen wants to know about each order, and the accounts, and the statistics, and Mira's screen. The same slip for four readers, each at their own speed. And next month a fifth one comes, who wants to read everything from the beginning.
/programming/python/43-streams/ | Events and streams
```
