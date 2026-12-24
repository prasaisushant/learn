---
title: State and changes
description: Rebuild the shop while guests are in it. Migrations in small steps, two versions at the same time, copying in the background, APIs that grow without breaking, and switches for new features.
sidebar:
  label: State and changes
  order: 45
---

*Tested with Python 3.14.6, SQLite, and PostgreSQL 16 with psycopg on Linux. Time: about two hours with the lab.*

```story
The counter in the station branch must move two metres to the left. "We close on Monday," says Sam, "and open on Wednesday."
"The station never closes," says Mira.
Lena draws. First, a second counter appears on the left. For a few days, both are open. Then the coffee machine is moved, on a quiet evening. After that, a sign: *please order on the left.* When nobody has come to the right one for a week, they carry it out.
"This takes three weeks instead of two days!" says Sam.
"And on not a single one of them," says Lena, "will a guest go without coffee. And if the left one is no good, we simply go back to the right one."
```

```guess
? Your program runs in 4 copies. You roll out a new version, one copy after the other. The column `name` is now called `full_name`. When does something break?
- Never, the database knows both names
- Only if the migration contains a mistake
+ In any case: during the rollout, old and new copies are running at the same time, and one of the two does not find its column
! There is no order that works. Before: the old ones break. Afterwards: the new ones. The change itself must be made in several steps.
```

## The basics first

### Code is replaced, data remains

You can throw away a program and start a new one, in seconds. The **data** stays. It has been written by all versions that ever existed, and it will be read by versions that do not exist yet.

```cards
sleep | Old data | was written by an earlier version. The new one must be able to read it
gear | Old programs | still run during the rollout, and after going back
parcel | Messages under way | lie in the queue, and come from yesterday's version
phone | Other people's programs | use your API, and change when *they* want to
```

So the question with each change is not "does the new version work?". It is: **"Does the new one work together with the old one, in both directions?"**

### Two directions

```python title="compat.py"
def read_v1(order):
    return f"{order['guest']}: {order['cents']}"


def read_v2(order):
    tip = order.get("tip", 0)
    return f"{order['guest']}: {order['cents'] + tip}"


from_v1 = {"guest": "ana", "cents": 450}
from_v2 = {"guest": "ben", "cents": 450, "tip": 50}

print("new reads old:", read_v2(from_v1))
print("old reads new:", read_v1(from_v2))
```

```text
new reads old: ana: 450
old reads new: ben: 450
```

- **Backward compatible:** the new program reads old data. Here thanks to `.get("tip", 0)`: a missing field has a meaning.
- **Forward compatible:** the old program reads new data. Here since it ignores what it does not know.

Everyone thinks of the first one. The second one is forgotten, and you need it on the worst day: when you **go back** to the old version, and the new one has already written data.

**The same trap with `pickle`.** Whoever stores objects with [`pickle`](/programming/python/39-security/), for example in a queue or a cache, meets it in a way that is hard to recognise. When reading, Python does **not** call `__init__`. It makes an empty object, and puts the stored attributes back. So a new field with a default does not get its default:

```python title="old_pickle.py"
import pickle
from dataclasses import dataclass


@dataclass
class Job:
    guest: str


stored = pickle.dumps(Job("ana"))  # written by the old version


@dataclass
class Job:  # the new version has one more field
    guest: str
    tags: list | None = None
    priority: int = 0

    def __setstate__(self, state):
        self.__dict__.update({"tags": []} | state)


job = pickle.loads(stored)
print(job.guest, job.tags, job.priority)
print("really stored in the object:", vars(job))
```

```text
ana [] 0
really stored in the object: {'tags': [], 'guest': 'ana'}
```

`__setstate__` is called by `pickle` with the stored attributes, if the class has it. Here we fill in `tags`. Without it, `job.tags` would come from the class: `None` in this case. And with `field(default_factory=list)`, there is no value in the class at all, so you get an `AttributeError`, in the middle of the rollout. In the long run, JSON with a version number is the better choice, as below under "Messages from yesterday".

### The recipe: expand and contract

Every change that does not fit in both directions can be taken apart into steps that do:

```scene
title Renaming a column without a stop
old server 0,0 "version 1" "name"
new server 0,1.4 "version 2, 3" "both, then full_name"
db db 60,0.7 "guests" "table"
job gear 100,0.7 "copier" "in the background"
step Expand: the table gets a second column, `full_name`, which may be empty. Version 1 does not notice. | db>db "+ column" blue | hi db
step Version 2 is rolled out. It writes both columns, and still reads the old one. Version 1 is still running next to it. | old>db "name" blue; new>db "both" green | hi new
step When no version 1 is running any more, a program copies the old rows, in small portions. | job>db "copy" blue | hi job
step Version 3 reads the new column. It still writes both, so that one can go back. | db>new "full_name" green | hi new
step Contract: days later, version 4 only knows the new one. Only then is the old column deleted. | db>db "- column" red | hi db
```

Five small steps instead of one large one. The first four can be undone, and the last one comes only when nobody needs the way back any more. Nobody notices any of them.

The order in the middle is the important thing: first **write both everywhere**, then copy. The other way round, an old copy of the program writes a row after the copier has passed, and this row remains empty.

:::tip[First visit?]
Remember the recipe: add, write both, copy, read the new one, remove. It fits tables, APIs, messages, configuration, and even counters in a café. The next sections show how to do each step in practice.
:::

## Why this matters

Ask a team what causes their breakdowns. The honest answer is nearly always: we changed something. That does not mean that one should change less. Rare, large changes are worse, since nobody can say which of the 200 things it was. The way out is to make changes **small, reversible, and boring**.

For somebody in operations, this is the part of programming that they see most of. "Can we go back?" is a question that you ask at two in the morning, and that was decided weeks before.

## Objectives

After this page you can:

- take a dangerous change apart into harmless steps
- write a small migration tool that notices changed files, and never does anything twice
- copy millions of rows in the background, stop, and continue
- explain why `ALTER TABLE` can bring everything to a standstill in milliseconds, and prevent it
- say which changes to an API break others
- switch a new feature on for 5 % of the guests

## Prerequisites

- [Databases](/programming/python/27-databases/): transactions, changing a table
- [Events and streams](/programming/python/43-streams/) for the part about messages
- [Web services](/programming/python/36-web-services/)

## Mental model

```mermaid
flowchart LR
  A["Schema<br/>expand"] --> B["Code<br/>writes both"] --> C["Data<br/>copy"] --> D["Code<br/>reads new"] --> E["Schema<br/>contract"]
  D -.->|"back is possible"| B
  E -.->|"no way back"| X["only a backup"]
```

Between the boxes, time passes: a release, a day, a week. **Rolling out code and changing the schema are two separate events.** Whoever does both in one go has to undo both in one go.

## In depth

### A migration tool

A migration is a small step that changes the schema. All of them lie in the repository, in order. The database remembers which of them it already has. That is all that Alembic, Flyway and Django migrations do at the core:

```python title="migrate.py"
import hashlib
import sqlite3


class Changed(Exception):
    """A migration that has already run looks different now."""


def migrate(db, steps):
    """Run all steps that are missing, each one in its own transaction. Return their names."""
    db.execute("CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY, checksum TEXT NOT NULL)")
    done = dict(db.execute("SELECT name, checksum FROM migrations"))
    new = []
    for name, sql in steps:
        checksum = hashlib.sha256(sql.encode()).hexdigest()[:12]
        if name in done:
            if done[name] != checksum:
                raise Changed(f"{name} has already run, but its text was changed afterwards")
            continue
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute(sql)
            db.execute("INSERT INTO migrations VALUES (?, ?)", (name, checksum))
        except BaseException:
            db.execute("ROLLBACK")
            raise
        db.execute("COMMIT")
        new.append(name)
    return new


STEPS = [
    ("001-guests", "CREATE TABLE guests (id INTEGER PRIMARY KEY, name TEXT)"),
    ("002-full-name", "ALTER TABLE guests ADD COLUMN full_name TEXT"),
]

if __name__ == "__main__":
    db = sqlite3.connect(":memory:", isolation_level=None)
    print(migrate(db, STEPS[:1]))
    print(migrate(db, STEPS))
    print(migrate(db, STEPS))
    try:
        migrate(db, [("001-guests", "CREATE TABLE guests (id INTEGER PRIMARY KEY)"), STEPS[1]])
    except Changed as error:
        print("refused:", error)
```

```text
['001-guests']
['002-full-name']
[]
refused: 001-guests has already run, but its text was changed afterwards
```

- **`isolation_level=None`** switches off the automatic transactions of the module `sqlite3`, so that `BEGIN` and `COMMIT` stand exactly where we want them. It is the older name for what `autocommit=True` does in [Databases](/programming/python/27-databases/).
- **`BEGIN IMMEDIATE`** takes the lock for writing at once, and not only at the first change. So two migrations can never run at the same time: the second one waits here.
- **The step and the note about it in one transaction.** If it crashes in between, neither of the two has happened. SQLite and PostgreSQL can do this for `CREATE` and `ALTER`. MySQL cannot: there, each `ALTER` counts at once, and a step should therefore contain only one.
- **The checksum** notices when somebody "quickly corrects" an old migration. It would run differently on a new machine than it did in production, and the two would differ forever. The rule: never change what has run. Write a new one.

**Who runs it?** Not each copy of the program when it starts: four copies, four attempts at the same time, and an old copy that restarts. Let it run **once**, as a separate step of the pipeline before the rollout. And if you must do it at the start nevertheless, then with a lock: `SELECT pg_advisory_lock(17)` waits until nobody else has the lock with [the number 17](/programming/python/44-several-machines/#what-to-take-in-practice). It is held until `pg_advisory_unlock(17)` or until the connection ends. Its sister `pg_advisory_xact_lock(17)` lets go by itself at the end of the transaction.

### `ALTER TABLE` and the queue that nobody sees

On PostgreSQL, adding a column takes one millisecond. And yet, this millisecond brings down whole shops. You need three connections to see it (`DATABASE_URL` is set as in [Databases](/programming/python/27-databases/)):

```python title="lock_queue.py"
import os
import threading
import time

import psycopg

url = os.environ["DATABASE_URL"]
begin = time.monotonic()


def say(text):
    print(f"{time.monotonic() - begin:4.1f} s  {text}")


def report():
    with psycopg.connect(url) as con:
        con.execute("SELECT count(*) FROM shop_guests")
        say("report has read, but its transaction stays open")
        time.sleep(3)
    say("report is finished")


def change():
    time.sleep(0.5)
    with psycopg.connect(url) as con:
        say("ALTER TABLE begins")
        con.execute("ALTER TABLE shop_guests ADD COLUMN full_name text")
        say("ALTER TABLE has got its lock")


def guest():
    time.sleep(1)
    say("a guest only wants to read")
    with psycopg.connect(url) as con:
        con.execute("SELECT name FROM shop_guests LIMIT 1")
    say("the guest has an answer")


with psycopg.connect(url) as con:
    con.execute("DROP TABLE IF EXISTS shop_guests")
    con.execute("CREATE TABLE shop_guests (id int PRIMARY KEY, name text)")
threads = [threading.Thread(target=job) for job in (report, change, guest)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
```

```text
 0.0 s  report has read, but its transaction stays open
 0.5 s  ALTER TABLE begins
 1.0 s  a guest only wants to read
 3.0 s  report is finished
 3.0 s  ALTER TABLE has got its lock
 3.0 s  the guest has an answer
```

```scene
title The queue at the door of the table
r chart 0,0 "report" "reads for a long time"
t db 100,0.9 "shop_guests" "the table"
a tool 0,1 "ALTER TABLE" "needs it alone"
g person 0,2 "guest" "only wants to read"
step The report reads. It has a weak lock. Others may read and write along with it. | r>t "weak lock" green | hi r,t
step The change needs the table for itself alone. It cannot begin, and waits at the door. | a>t "waits" orange | hi a
step The guest would fit in with the report. But there is a queue at the door, and the change stands in front. | g>t "waits, too" red | hi g
step The report is finished. The change gets the table, for one millisecond. | a>t "strongest lock" blue | hi a,t
step And only then the guest. For three seconds, nobody could read. | g>t "reads" green | hi g
```

What happened here?

1. The report holds a **weak** lock on the table. Others may read and write, but nobody may rebuild it.
2. `ALTER TABLE` needs the **strongest** lock, called `AccessExclusiveLock`. It waits for the report.
3. The guest only wants to read. This would fit together with the report. But the guest stands **behind** the `ALTER` in the queue, and waits as well.

So a long report plus a harmless `ALTER` means: nobody reads any more, for as long as the report takes. The solution is one line. Whoever does not get the lock quickly gives up, and tries again later:

```python title="lock_timeout.py"
import os

import psycopg

url = os.environ["DATABASE_URL"]
with psycopg.connect(url) as report, psycopg.connect(url) as change:
    report.execute("SELECT count(*) FROM shop_guests")
    try:
        change.execute("SET lock_timeout = '200ms'")
        change.execute("ALTER TABLE shop_guests ADD COLUMN IF NOT EXISTS tip int")
    except psycopg.errors.LockNotAvailable as error:
        change.rollback()
        print("given up:", error)
```

```text
given up: canceling statement due to lock timeout
```

`lock_timeout` only limits the **waiting** for a lock, not the work itself.

**And if it has already happened?** Then find out who is waiting, and for whom, and cancel the one at the front of the queue:

```sql
SELECT pid, state, wait_event_type, pg_blocking_pids(pid) AS waits_for, left(query, 40) AS query
FROM pg_stat_activity WHERE datname = current_database();
SELECT pg_cancel_backend(4711);
```

`pg_stat_activity` has one row per connection. `pg_blocking_pids` gives the numbers of the processes that stand in its way. `pg_cancel_backend(pid)` stops the running command of one connection, here the `ALTER`. But a connection that says `idle in transaction` is not running a command. It has opened a transaction, and does nothing. Then only `pg_terminate_backend(pid)` helps, which closes the whole connection.

| Change in PostgreSQL | Dangerous? | Better |
| --- | --- | --- |
| Add a column, empty or with a fixed default | Quick | With `lock_timeout` |
| `CREATE INDEX` | Blocks writing for as long as it is building | `CREATE INDEX CONCURRENTLY`, see below |
| `SET NOT NULL` | Checks all rows under the strongest lock | First `CHECK (x IS NOT NULL) NOT VALID`, then `VALIDATE CONSTRAINT`, then `SET NOT NULL` |
| Change a type | Often rewrites the whole table | A new column, and the recipe |
| Rename, delete | Quick, but old programs break | The recipe |

**Why is one change quick, and the other one slow?** A new column with a fixed default only changes the *description* of the table. PostgreSQL notes there "whoever does not have this column, has the value 0", and touches no row. Changing `integer` into `bigint`, however, makes each value larger. So every single row and all indexes are written anew, and during all this time, the strongest lock is held.

**Building an index without a stop.** `CONCURRENTLY` lets others go on writing. For this, it needs several transactions of its own, and so it cannot stand inside of one. `psycopg` opens one by itself, unless you say `autocommit=True`:

```python title="index_build.py"
import os

import psycopg

url = os.environ["DATABASE_URL"]
BUILD = "CREATE UNIQUE INDEX CONCURRENTLY one_name ON shop_guests (name)"
INVALID = "SELECT indexrelid::regclass::text FROM pg_index WHERE NOT indisvalid"

with psycopg.connect(url) as con:
    try:
        con.execute("SELECT 1")
        con.execute(BUILD)
    except psycopg.errors.ActiveSqlTransaction as error:
        con.rollback()
        print("refused:", error)

with psycopg.connect(url, autocommit=True) as con:
    con.execute("TRUNCATE shop_guests")
    con.execute("INSERT INTO shop_guests (id, name) VALUES (1, 'ana'), (2, 'ana')")
    try:
        con.execute(BUILD)
    except psycopg.errors.UniqueViolation:
        print("broken off, left behind:", con.execute(INVALID).fetchall())
    con.execute("DROP INDEX CONCURRENTLY one_name")
    con.execute("DELETE FROM shop_guests WHERE id = 2")
    con.execute(BUILD)
    print("second attempt, invalid:", con.execute(INVALID).fetchall())
```

```text
refused: CREATE INDEX CONCURRENTLY cannot run inside a transaction block
broken off, left behind: [('one_name',)]
second attempt, invalid: []
```

If the building breaks off, for example because of two equal names, or because somebody presses Ctrl + C, then a half index stays behind. It is marked as **invalid**: no query uses it, but each write has to maintain it. So after a failure, first look for it, then `DROP INDEX CONCURRENTLY`, and begin again. Migration tools have a switch per step for "without a transaction".

**The numbers run out.** A column `id integer` ends at 2,147,483,647, and then no order can be stored any more. This has stopped well-known companies for hours. So make new tables with `bigint` from the beginning. With an old, large one, take the recipe: add an empty column `new_id bigint`, write both, copy in portions, and build a unique index with `CONCURRENTLY`. The last step is a short exchange in **one** transaction:

```python title="bigger_ids.py"
import os

import psycopg

url = os.environ["DATABASE_URL"]
with psycopg.connect(url, autocommit=True) as con:
    con.execute("DROP TABLE IF EXISTS shop_orders")
    con.execute("CREATE TABLE shop_orders (id serial PRIMARY KEY, guest text)")
    con.execute("INSERT INTO shop_orders (guest) VALUES ('ana'), ('ben')")

    # expand and copy (in real life: write both, and copy in portions)
    con.execute("ALTER TABLE shop_orders ADD COLUMN new_id bigint")
    con.execute("UPDATE shop_orders SET new_id = id WHERE new_id IS NULL")
    con.execute("ALTER TABLE shop_orders ADD CONSTRAINT filled CHECK (new_id IS NOT NULL) NOT VALID")
    con.execute("ALTER TABLE shop_orders VALIDATE CONSTRAINT filled")
    con.execute("CREATE UNIQUE INDEX CONCURRENTLY orders_new_id ON shop_orders (new_id)")

    with con.transaction():
        con.execute("SET LOCAL lock_timeout = '200ms'")
        con.execute("ALTER TABLE shop_orders DROP CONSTRAINT shop_orders_pkey")
        con.execute("ALTER TABLE shop_orders ALTER COLUMN id DROP DEFAULT")
        con.execute("ALTER TABLE shop_orders ALTER COLUMN id DROP NOT NULL")
        con.execute("ALTER TABLE shop_orders RENAME COLUMN id TO old_id")
        con.execute("ALTER TABLE shop_orders RENAME COLUMN new_id TO id")
        con.execute("ALTER TABLE shop_orders ADD CONSTRAINT shop_orders_pkey PRIMARY KEY USING INDEX orders_new_id")
        con.execute("ALTER SEQUENCE shop_orders_id_seq AS bigint OWNED BY shop_orders.id")
        con.execute("ALTER TABLE shop_orders ALTER COLUMN id SET DEFAULT nextval('shop_orders_id_seq')")

    con.execute("INSERT INTO shop_orders (guest) VALUES ('carla')")
    print(con.execute("SELECT id, guest, old_id FROM shop_orders ORDER BY id").fetchall())
    print(con.execute("SELECT pg_typeof(id)::text FROM shop_orders LIMIT 1").fetchone()[0])
```

```text
[(1, 'ana', 1), (2, 'ben', 2), (3, 'carla', None)]
bigint
```

All the slow work was done before, so the exchange only takes milliseconds: names are swapped, the finished index becomes the primary key (`USING INDEX`), and the counter (*sequence*) that gives out the numbers now belongs to the new column. The counter must become `bigint` as well, which is easily forgotten. If other tables refer to the number, their columns go through the same recipe before, with a foreign key that is first `NOT VALID` and then validated.

`NOT VALID` means: the rule counts for new rows from now on, the old ones are not checked yet. `VALIDATE` checks them later, and others can go on reading and writing meanwhile.

### Copying in the background

`UPDATE guests SET full_name = name` for 50 million rows is **one** transaction. It locks all the rows, takes an hour, and if it breaks off after 59 minutes, everything was for nothing. In PostgreSQL, there is one more thing: each changed row is written anew, and the old version may only be cleaned up after the end. So the table grows to about double the size (*bloat*). In portions, it is harmless:

```python title="backfill.py"
import sqlite3
import time


def backfill(db, batch=1000, pause=0.0):
    """Copy name to full_name in small steps. Yield how many rows were done. Can be stopped at any time."""
    last = 0
    while True:
        with db:
            ids = [row[0] for row in db.execute("SELECT id FROM guests WHERE id > ? ORDER BY id LIMIT ?", (last, batch))]
            if not ids:
                return
            changed = db.execute(
                "UPDATE guests SET full_name = name WHERE id BETWEEN ? AND ? AND full_name IS NULL", (ids[0], ids[-1])
            ).rowcount
        last = ids[-1]
        yield changed
        time.sleep(pause)


if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE guests (id INTEGER PRIMARY KEY, name TEXT, full_name TEXT)")
    db.executemany("INSERT INTO guests (name) VALUES (?)", ((f"guest {n}",) for n in range(10_000)))
    db.execute("UPDATE guests SET full_name = 'Ana Silva' WHERE id = 5")

    first = backfill(db)
    print("three portions:", [next(first) for _ in range(3)])
    print("a new start:   ", list(backfill(db)))
    print("still empty:   ", db.execute("SELECT count(*) FROM guests WHERE full_name IS NULL").fetchone()[0])
    print("guest 5:       ", db.execute("SELECT full_name FROM guests WHERE id = 5").fetchone()[0])
```

```text
three portions: [999, 1000, 1000]
a new start:    [0, 0, 0, 1000, 1000, 1000, 1000, 1000, 1000, 1000]
still empty:    0
guest 5:        Ana Silva
```

Four details that make the difference:

- **`full_name IS NULL`** makes the step [repeatable](/programming/python/41-failure/), and protects what the new version has already written. Guest 5 keeps the right name, and so the first portion only counts 999.
- **`id > ? ORDER BY id LIMIT ?`** jumps to the place by the index. `OFFSET 40000000` would count 40 million rows each time.
- **One transaction per portion:** locks are only held for a moment.
- **`pause`** leaves air for the guests. Good tools measure how far the [copies lag behind](/programming/python/44-several-machines/#a-copy-that-lags-behind), and slow down by themselves.

Afterwards, you **check**, before you read the new column: `SELECT count(*) ... WHERE full_name IS DISTINCT FROM name` in PostgreSQL. `IS DISTINCT FROM` also compares empty values correctly, unlike `<>`.

### Trust, but compare

Sometimes it is not a column that is replaced, but a whole calculation, or a service. You do not have to believe that the new one is right. Let both calculate, use the old result, and write down the differences:

```python title="shadow.py"
def old_price(cents, percent):
    return cents - cents * percent // 100


def new_price(cents, percent):
    return round(cents * (100 - percent) / 100)


differences = []


def price(cents, percent):
    result = old_price(cents, percent)
    try:
        other = new_price(cents, percent)
        if other != result:
            differences.append((cents, percent, result, other))
    except Exception as error:
        differences.append((cents, percent, result, repr(error)))
    return result


for cents in range(100, 1000):
    price(cents, 15)
print(len(differences), "of 900 differ, for example", differences[0])
```

```text
427 of 900 differ, for example (104, 15, 89, 88)
```

The guests have noticed nothing, and you have learned something: the two versions round differently. Which one is right? Now you can ask Mira, **before** 400 guests do. This is called a *shadow* or *dark launch*. It is only allowed for things without effects: whoever compares two payment services this way charges twice.

If you replace a whole old system like that, one path after another, with a [proxy](/programming/python/36-web-services/) in front that decides who answers, this is called the *strangler* pattern, after a plant that grows around a tree.

### APIs: what breaks others?

| Change | Does it break anyone? |
| --- | --- |
| New field in an answer | No, if the others ignore what is unknown. That is how it should be agreed |
| New optional field in a question | No |
| New **required** field in a question | **Yes** |
| Remove or rename a field in an answer | **Yes** |
| Another type (`5` becomes `"5"`) | **Yes** |
| New value (`state: "refunded"`) | Often, namely everybody with `if ... else` |
| A field that was always filled can now be `null` | **Yes** |
| Same field, other meaning (cents become euros) | **Yes**, and nobody notices. The worst one |

This can be checked by a program, in the pipeline, before it is merged:

```python title="breaking.py"
def breaking(old, new):
    """Compare two descriptions {field: (type, required)} of a question and its answer."""
    problems = []
    for field, (kind, required) in new["question"].items():
        if required and not old["question"].get(field, (None, False))[1]:
            problems.append(f"question: {field} is now required")
    for part in ("question", "answer"):
        for field, (kind, _) in old[part].items():
            if field in new[part] and new[part][field][0] != kind:
                problems.append(f"{part}: {field} changes from {kind} to {new[part][field][0]}")
    for field in old["answer"].keys() - new["answer"].keys():
        problems.append(f"answer: {field} is missing")
    return problems


v1 = {"question": {"guest": ("str", True)}, "answer": {"id": ("int", True), "cents": ("int", True)}}
v2 = {"question": {"guest": ("str", True), "tip": ("int", False)}, "answer": {"id": ("int", True), "cents": ("int", True), "state": ("str", True)}}
v3 = {"question": {"guest": ("str", True), "branch": ("str", True)}, "answer": {"id": ("str", True), "price": ("int", True)}}
print("1 to 2:", breaking(v1, v2))
print("1 to 3:", *breaking(v1, v3), sep="\n  ")
```

```text
1 to 2: []
1 to 3:
  question: branch is now required
  answer: id changes from int to str
  answer: cents is missing
```

For FastAPI services, take the generated `openapi.json`, and a ready-made tool such as `oasdiff`.

**If it has to break:** a new address next to the old one (`/v2/orders`), both for some time. Inside, `/v1` should only be a thin translation to the new code, not a copy of it. Announce the end in the answers themselves:

```text title="Headers of an old address"
Deprecation: @1798761600
Sunset: Thu, 01 Jul 2027 00:00:00 GMT
Link: <https://blue-cup.example/docs/v2>; rel="deprecation"
```

`Deprecation` says since when the address is considered outdated, as a Unix time with an `@`. `Sunset` says when it will be switched off. And **count who still uses it**, by client name. "Nobody uses this any more" must be a number, not a feeling.

If it is not a web address, but a function in a library of yours, the announcement is a `DeprecationWarning`: `warnings.warn("wait is deprecated, use timeout", DeprecationWarning, stacklevel=2)`. The complete example is in [Packages and publishing](/programming/python/37-packaging/). The teams that use it can turn the warning into an error in their tests, with `python3 -W error::DeprecationWarning -m pytest`, and so find each place before the function disappears.

### Messages from yesterday

In a [log](/programming/python/43-streams/), there are events from three years ago, and somebody will read them again from the beginning. You cannot change them. So each one carries its version, and a chain of small steps lifts it up to today's form:

```python title="upcast.py"
def to_2(event):
    """Version 2 stores cents instead of euros."""
    euros = event.pop("euros")
    return event | {"cents": round(euros * 100)}


def to_3(event):
    """Version 3 knows several branches. Before that, there was only one."""
    return event | {"branch": "station"}


STEPS = {1: to_2, 2: to_3}
NEWEST = 3


def upcast(event):
    event = dict(event)
    version = event.pop("version", 1)
    if version > NEWEST:
        raise ValueError(f"version {version} is from the future, I know {NEWEST}")
    while version < NEWEST:
        event = STEPS[version](event)
        version += 1
    return event | {"version": version}


print(upcast({"guest": "ana", "euros": 4.5}))
print(upcast({"version": 2, "guest": "ben", "cents": 300}))
```

```text
{'guest': 'ana', 'cents': 450, 'branch': 'station', 'version': 3}
{'guest': 'ben', 'cents': 300, 'branch': 'station', 'version': 3}
```

The rest of the program only knows version 3. When there is a fourth one, you write **one** function, and not a fourth case in twenty places. The order of the rollout: **first those that read, then those that write.** Otherwise, "from the future" is raised.

### Switches: rolling out is not switching on

If a new feature sits behind a switch (*feature flag*), the code can be in production for days before anybody sees it. And switching off takes a second instead of a rollout. For a part of the guests, each one is given a fixed number between 0 and 99:

```python title="flags.py"
import hashlib


def enabled(flag, guest, percent):
    """Always the same answer for the same guest."""
    number = int.from_bytes(hashlib.sha256(f"{flag}/{guest}".encode()).digest()[:4]) % 100
    return number < percent


guests = [f"guest-{number}" for number in range(10_000)]
at_5 = {guest for guest in guests if enabled("new-menu", guest, 5)}
at_20 = {guest for guest in guests if enabled("new-menu", guest, 20)}
other = {guest for guest in guests if enabled("quick-pay", guest, 5)}
print(len(at_5), len(at_20), "all from the first group are still in it:", at_5 <= at_20)
print("in both 5 % groups:", len(at_5 & other))
```

```text
505 1989 all from the first group are still in it: True
in both 5 % groups: 28
```

- **No `random`:** otherwise the menu would change each time the page is loaded.
- **No `hash()`:** for texts, it is [different in each process](/programming/python/07-dictionaries-and-sets/).
- **The name of the switch belongs in it.** Otherwise, the same 5 % would be the guinea pigs for everything.

The price: each switch doubles the number of possible states. Ten switches, 1024 programs. So each one gets an owner and an end date, and is **removed** when it is at 100 %.

### Ways to roll out

| Way | How | Going back |
| --- | --- | --- |
| **Rolling** | One copy after the other. The default in [Kubernetes](/programming/deploying/18-kubernetes/) | Roll again, takes minutes |
| **Blue/green** | The new version is started completely next to the old one, then all are redirected | Redirect, takes seconds. Needs double the machines |
| **Canary** | First 1 % of the requests to the new one. Look at the errors, then more | Redirect 1 % |

With **all three**, two versions work with the same database for a time. None of them saves you from the recipe.

**How long must a canary run?** Until the numbers mean something. Compare the **rate** of errors, not their number, since the canary gets fewer requests:

| Requests to the new version | Errors there | Expected, with 0.5 % as before | What it tells you |
| --- | --- | --- | --- |
| 20 | 1 (5 %) | 0.1 | Hardly anything. A single unlucky guest looks like this |
| 2,000 | 11 (0.55 %) | 10 | Normal |
| 2,000 | 40 (2 %) | 10 | Real. Go back |

A rule of thumb: with the old rate, about 10 errors should be expected before you judge. If one error in 200 is normal, you need 2,000 requests. A service with 3 requests per minute therefore needs a canary for half a day, not for five minutes.

```fact
In 2012, a trading company in New York rolled out new software to eight servers.
On one of the eight, it was forgotten. The new version reused an old switch that had once meant something completely different. On the eighth server, code woke up that had not been used for years, and bought and sold shares without pause. After 45 minutes, about 440 million dollars were gone, and with them the independence of the company. Its name was Knight Capital. The lessons: never give an old switch a new meaning, delete dead code, and check that all copies have the same version.
```

## Worked example

**Problem:** the prices are stored in euros as a floating point number (`price REAL`). They should become whole cents. The shop has 4 copies of the program, 3 million orders, and an app on the phones of guests that reads `price`.

**1. Who reads and writes this?** Search the code, *and* look at the statistics: which users connect to the database? The search finds the shop. The statistics show a report that accounting wrote themselves. Nobody knew about it.

**2. The steps.**

| Step | What | Back? |
| --- | --- | --- |
| 1 | `ADD COLUMN cents bigint` (empty), with `lock_timeout` | delete it |
| 2 | Version 2: writes `price` and `cents`, reads `price`. The API also gives `cents` | version 1 |
| 3 | Check that no version 1 is running any more | |
| 4 | Copy in portions: `cents = round(price * 100)` where empty | stop it |
| 5 | Compare: how many rows differ? `WHERE abs(price * 100 - cents) > 0.001` | |
| 6 | Version 3: reads `cents`, still writes both | version 2 |
| 7 | New app reads `cents`. Count the old ones | |
| 8 | Accounting changes its report | |
| 9 | Months later: version 4 without `price`, then delete the column | **backup** |

**3. What step 5 finds:** 212 rows differ. All of them have a price such as `4.355`: discounts that had never been rounded. (The comparison needs the small tolerance. As you know from [Numbers](/programming/python/03-values-and-variables/), `4.35 * 100` does not give exactly 435 in floating point numbers. Without the tolerance, thousands of harmless rows would appear.) This is not a mistake of the migration. It is one that had always been there, and it is now visible for the first time.

**4. Why is the API not changed in step 6?** Since the app lies on the guests' phones. Nobody can force them to update. `price` stays in the answer for as long as the counter says that somebody asks for it. It costs one line.

## Demo lab

Files are in
[`labs/programming/python/45-changes`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/45-changes).

Write `changes.py`, the toolbox of this page:

1. `migrate(db, steps)`: each step is `(name, action)`. An action is an SQL text or a function that gets `db`. One transaction per step, result: a list of the new names. For texts, store a checksum, and raise `Changed` if it is different. For functions, the name is enough. Raise `Changed` as well if a step that has run is **missing** in `steps`, or if a new one stands **before** one that has already run.
2. `backfill(db, table, target, source, batch=1000)`: a generator as above, for any column. `source` is an SQL expression such as `round(price * 100)`. It yields the last `id` after each portion, and only fills empty rows. With `start=` one can continue after a certain `id`.
3. `Upcaster()` with the decorator `@step(1)`: the function lifts version 1 up to 2. `newest` is a property. Calling `upcaster(event)` returns a new event and leaves the old one unchanged. A gap in the chain raises `ValueError` **when registering or calling**, and so does an event from the future.
4. `breaking(old, new)` as above, as a sorted list. In addition: a field in the answer that was required before and is now optional gives `answer: cents may be missing now`.
5. `Flag(name, percent=0, only=())` with `enabled(guest)`. Guests in `only` always get it.
6. `python3 check.py ~/python/changes.py`. Expected: `9 of 9 correct`. One check interrupts the copying, while an "old" and a "new" version keep writing.

<details>
<summary>Solution</summary>

```python title="changes.py" norun
"""Tools for changing a system that must not stand still."""

import hashlib


class Changed(Exception):
    """The list of migrations does not fit what has already run."""


def migrate(db, steps):
    """Run the missing steps. The connection must have isolation_level=None."""
    db.execute(
        "CREATE TABLE IF NOT EXISTS migrations (number INTEGER PRIMARY KEY, name TEXT UNIQUE, checksum TEXT NOT NULL)"
    )
    done = db.execute("SELECT name, checksum FROM migrations ORDER BY number").fetchall()
    names = [name for name, _ in steps]
    if names[: len(done)] != [name for name, _ in done]:
        raise Changed(f"already done: {[name for name, _ in done]}, but the list begins with {names[: len(done)]}")
    new = []
    for number, (name, action) in enumerate(steps):
        checksum = "function" if callable(action) else hashlib.sha256(action.encode()).hexdigest()
        if number < len(done):
            if done[number][1] != checksum:
                raise Changed(f"{name} was changed after it had run")
            continue
        db.execute("BEGIN IMMEDIATE")
        try:
            if callable(action):
                action(db)
            else:
                db.execute(action)
            db.execute("INSERT INTO migrations VALUES (?, ?, ?)", (number, name, checksum))
        except BaseException:
            db.execute("ROLLBACK")
            raise
        db.execute("COMMIT")
        new.append(name)
    return new


def backfill(db, table, target, source, batch=1000, start=0):
    """Fill the empty rows of a column in portions. The names come from the programmer, never from a user."""
    last = start
    while True:
        ids = [row[0] for row in db.execute(f"SELECT id FROM {table} WHERE id > ? ORDER BY id LIMIT ?", (last, batch))]
        if not ids:
            return
        with db:
            db.execute(
                f"UPDATE {table} SET {target} = {source} WHERE id BETWEEN ? AND ? AND {target} IS NULL",
                (ids[0], ids[-1]),
            )
        last = ids[-1]
        yield last


class Upcaster:
    def __init__(self):
        self.steps = {}

    @property
    def newest(self):
        return max(self.steps, default=0) + 1

    def step(self, version):
        def register(function):
            self.steps[version] = function
            return function

        return register

    def __call__(self, event):
        event = dict(event)
        version = event.pop("version", 1)
        if version > self.newest:
            raise ValueError(f"version {version} is from the future, the newest one is {self.newest}")
        while version < self.newest:
            if version not in self.steps:
                raise ValueError(f"there is no step from version {version}")
            event = self.steps[version](event)
            version += 1
        return event | {"version": version}


def breaking(old, new):
    problems = []
    for field, (_, required) in new["question"].items():
        if required and not old["question"].get(field, (None, False))[1]:
            problems.append(f"question: {field} is now required")
    for part in ("question", "answer"):
        for field, (kind, _) in old[part].items():
            if field in new[part] and new[part][field][0] != kind:
                problems.append(f"{part}: {field} changes from {kind} to {new[part][field][0]}")
    for field, (_, required) in old["answer"].items():
        if field not in new["answer"]:
            problems.append(f"answer: {field} is missing")
        elif required and not new["answer"][field][1]:
            problems.append(f"answer: {field} may be missing now")
    return sorted(problems)


class Flag:
    def __init__(self, name, percent=0, only=()):
        self.name, self.percent, self.only = name, percent, frozenset(only)

    def enabled(self, guest):
        if guest in self.only:
            return True
        digest = hashlib.sha256(f"{self.name}/{guest}".encode()).digest()
        return int.from_bytes(digest[:4]) % 100 < self.percent
```

`event` is copied flatly. If a step changes something in a nested list, it changes the original as well. Then `copy.deepcopy` belongs there, or, better, steps that build something new.

</details>

## Exercises

**Recall**

1. What is the difference between backward and forward compatible? When do you need the second one?
2. Why does copying come after "write both", and not before?
3. Why may one not change a migration that has already run?

**Apply**

4. Write the steps for splitting the column `address` into `street` and `city`.
5. Add a function `status(db, steps)` to `migrate.py` that only shows what is missing, and changes nothing.
6. `state` has the values `open` and `paid`. `refunded` is added. Write the reading side so that an unknown value does not break anything.

**Troubleshoot**

7. A rollout begins, and all the pages stand still for four minutes. The log of the database shows `ALTER TABLE ... waiting for AccessExclusiveLock`. What happened, and what do you do right now?
8. After going back to the old version: `KeyError: 'cents'` in some orders. Explain it.
9. A copier with `OFFSET` starts at 20,000 rows per second and is at 300 after an hour. Why?

**Design**

10. Somebody suggests: "The migrations run automatically when the program starts." When is this fine, and when not?
11. An API has 200 users outside your company. One field must change its meaning. Make a plan.
12. Your team has 34 switches, and nobody knows which are still needed. What do you do, and how do you prevent it in future?

<details>
<summary>Solutions</summary>

1. New reads old; old reads new. The second during the rollout, and when going back.
2. Otherwise, old copies of the program write rows that are empty in the new column, after the copier has passed.
3. Existing databases have the old form, new ones get the new one. They differ from then on, and nobody notices it at first.
4. Two empty columns; write all three; copy (with a list of those that cannot be split automatically); compare; read the new ones; stop writing `address`; delete it.
5. ```python title="status.py"
   import sqlite3

   from migrate import STEPS, migrate


   def status(db, steps):
       try:
           done = {row[0] for row in db.execute("SELECT name FROM migrations")}
       except sqlite3.OperationalError:
           done = set()
       return [name for name, _ in steps if name not in done]


   db = sqlite3.connect(":memory:", isolation_level=None)
   print(status(db, STEPS))
   migrate(db, STEPS[:1])
   print(status(db, STEPS))
   ```

   ```text
   ['001-guests', '002-full-name']
   ['002-full-name']
   ```
6. `match` with a last case `case other:` that writes a warning and shows "unknown", instead of treating everything that is not `open` as paid.
7. The `ALTER` waits for a long transaction, and everybody else waits behind it. Right now: find the `ALTER` in `pg_stat_activity`, and cancel it with `pg_cancel_backend(pid)`. Then `lock_timeout`, and try again when the long transaction is over.
8. The new version has written orders that the old one cannot read: the change was not forward compatible. Write both for a while.
9. `OFFSET n` reads and throws away n rows, each time. Remember the last `id` instead.
10. Fine with a single copy, and for tools on one computer (SQLite). With several copies, they compete, the start takes long, and the health check kills the program in the middle of it.
11. Never change the meaning. A new field with a new name, both filled. Announce it, `Deprecation` and `Sunset`, count the users of the old one, write to the last ones personally, then switch off for an hour on trial.
12. Log for two weeks which are asked for, and with what result. Remove everything that is always on or always off, code included. In future: an owner and an end date for each one, and a test that fails after this date.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`. It simulates the rollout from the story about `name` and `full_name`, with guests who sign up in every phase, and at the end with one step back.

```bash norun
python3 broken.py
```

**What Lena reports:** "After the change, some guests have no name. And when we went back to version 2, others were missing."

The right output:

```text title="Example run"
version 3 sees 60 of 60 names
back to version 2: it sees 72 of 72 names
```

Look at the order in `PLAN`, and at what `version_3` writes. There are two mistakes.

<details>
<summary>Solution</summary>

1. `copy` stands before `finish rollout of 2`. While copying, version 1 is still running, and afterwards writes rows without `full_name`. Exchange the two lines.
2. `version_3` only writes the new column. As long as you want to be able to go back, it must fill both:

```python norun
def version_3(name):
    db.execute("INSERT INTO guests (name, full_name) VALUES (?, ?)", (name, name))
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? During a rolling update, how many versions of your program work with the database?
= 2
~ two
! That is why each change must fit both.

? What is the right order?
- Copy, write both, read the new one, delete
+ Add, write both, copy, read the new one, delete
- Add, read the new one, copy, delete
! Otherwise there are rows that the copier does not see any more.

? You notice a typing mistake in a migration that has already run in production. What do you do?
- Correct it, since it is only a small thing
+ Write a new migration
- Delete the entry from the table of migrations
! What has run is history.

? An `ALTER TABLE` waits for a long report. What happens to somebody who only wants to read?
- They read as usual
+ They wait too, behind the ALTER
- They get an error at once
! That is why one sets a lock_timeout.

? Which PostgreSQL setting limits the waiting for a lock?
= lock_timeout
! Give up, try again later.

? Why does one copy in small portions?
+ Locks are short, and one can stop and continue
- It is quicker as a whole
- It needs no index
! It even takes a little longer as a whole.

? Which change to an API breaks nobody who sticks to the rules?
- A new required field in the question
- Cents become euros in the same field
+ A new field in the answer
! Whoever reads should ignore what they do not know.

? In which order do you roll out a new version of an event?
+ First those that read, then those that write
- First those that write, then those that read
- It does not matter
! Otherwise, readers meet events from the future.

? Why does one not use `random()` for a switch at 5 %?
- It is too slow
+ The same guest would get another answer each time
- It is not random enough
! A fixed number per guest, calculated from their name.

? Which step can only be undone with a backup?
- Adding a column
- Reading the new column
+ Deleting the old column
! So do this last, and late.
```

## Common mistakes

- **Rolling out the migration and the code in one step.** Then neither can be undone separately.
- **"We will do the contract step later."** And three years on, there are four columns for the same thing. Write it into the calendar on the day you begin.
- **Testing a migration only with an empty database.** On ten rows, everything is quick. Test it on a copy with real sizes, and measure.
- **Going back never tried.** Whoever has never gone back cannot do it, but only hopes so.

## In production

- **Going back is a part of the plan:** before the rollout, there is one sentence about how, and up to which step it is possible.
- **Watch the numbers after each step,** not only at the end: errors, duration, number of locks waiting.
- **The version is in each log line and in a metric.** "Are all copies new?" must be a question of ten seconds.
- **Friday afternoon** is only a problem if going back is difficult. If you are afraid of it, repair the process, not the calendar.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/) | `goose`, `golang-migrate`, often built into the program with `embed`. An unknown JSON field is ignored by default |
| [Rust](/programming/rust/) | `sqlx migrate` with checksums. `match` must name all cases, so a new value is noticed when compiling |
| [Java](/programming/deploying/05-java-applications/) | Flyway and Liquibase, usually at the start of the program, with a lock |
| [Pipelines](/programming/deploying/17-pipelines/) | Where the step "migrate" belongs: before the rollout, as its own job |

## Oral questions

1. *Rename a column in a running system.* Strong answer: two versions, expand and contract, the order, copying, comparing, back. ([The recipe](#the-recipe-expand-and-contract))
2. *A harmless `ALTER TABLE` stopped everything. Why?* Strong answer: strongest lock, queue, long transaction, `lock_timeout`. ([ALTER TABLE and the queue](#alter-table-and-the-queue-that-nobody-sees))
3. *How do you update 50 million rows?* Strong answer: portions by key, repeatable, pause, lag, check. ([Copying in the background](#copying-in-the-background))
4. *Which changes to an API are safe?* Strong answer: add yes, remove and reinterpret no, new address, deprecation, counting. ([APIs](#apis-what-breaks-others))
5. *What are feature flags for, and what do they cost?* Strong answer: rolling out is not switching on, fixed groups, number of states, cleaning up. ([Switches](#switches-rolling-out-is-not-switching-on))

## Cheat sheet

| Word | Meaning |
| --- | --- |
| Backward compatible | New reads old |
| Forward compatible | Old reads new |
| Expand and contract | Add, write both, copy, read new, remove |
| Migration | A step for the schema, once, in order, with a checksum |
| Backfill | Copying old rows in portions |
| `lock_timeout` | Give up waiting for a lock |
| `CREATE INDEX CONCURRENTLY` | Index without blocking writing |
| `NOT VALID`, `VALIDATE` | A rule for new rows now, for old ones later |
| Shadow, dark launch | Calculate along, compare, do not use it |
| Upcasting | Lift old events to the newest form |
| Rolling, blue/green, canary | One by one, all at once next to it, 1 % first |
| Feature flag | Switch a feature without a rollout |

## Primary sources

- [Martin Fowler: Parallel Change](https://martinfowler.com/bliki/ParallelChange.html)
- [PostgreSQL: ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html) and [explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html)
- [Alembic, the migration tool for SQLAlchemy](https://alembic.sqlalchemy.org/)
- [RFC 9745: the Deprecation header](https://www.rfc-editor.org/rfc/rfc9745) and [RFC 8594: Sunset](https://www.rfc-editor.org/rfc/rfc8594)
- [SEC order about Knight Capital](https://www.sec.gov/litigation/admin/2013/34-70694.pdf)

```next
You can rebuild a running system without anyone noticing. This is not a trick, but patience in the right order.
Up to now, you were the one who changed the program. But what if others want to do that? Every branch needs its own special thing, and you do not want to be asked each time. How do you build something that strangers can extend, without ever opening your code?
/programming/python/46-plugins/ | Plugins and extensions
```
