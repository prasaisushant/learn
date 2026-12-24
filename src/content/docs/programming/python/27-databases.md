---
title: Databases
description: SQL from the first table to joins, parameters against SQL injection, transactions, locks, indexes, PostgreSQL with psycopg, pools and migrations.
sidebar:
  label: Databases
  order: 27
---

*Tested with Python 3.14.6, SQLite 3.53 and psycopg 3.3 against PostgreSQL 16, on Linux. Time: about 100 minutes with the lab.*

```story
Mira moves 20 kilos of coffee from the station to the harbour. The program takes 20 away from the station. Then the power fails.
In the morning, the station has 20 kilos less. The harbour does not have more. According to the computer, 20 kilos of coffee do not exist any more.
"Who has stolen it?" asks Mira. Nobody. It fell into the gap between two lines of code.
```

```guess
? How do you make sure that nothing gets lost between two steps, even if the power fails exactly there?
- Do the two steps faster, so that nothing fits in between
- Write both numbers into a second file first
+ Tell the database that both steps belong together
! The second answer is not bad: a database does exactly that inside, very carefully. You only have to say what belongs together.
```

## The basics first

### Why not simply a file?

A JSON file is fine as long as **one** program writes a **small** file **sometimes**. A database solves what comes after that:

```cards
db | It finds | "All orders from the harbour over 10 euros in March", without reading everything
person | It lets many write | Two programs at the same time do not destroy each other's work
shield | It keeps its promises | What it has confirmed is there, also after a power failure. Half a step does not exist
```

Most databases keep data in **tables**, with columns and rows. The language in which you ask is **SQL**. It is 50 years old, and nearly the same in every one of these databases.

### The first table

**SQLite** is a complete database in one file, without a server. It comes with Python. It is on every phone, and in your browser.

```python title="first.py"
import sqlite3

con = sqlite3.connect("cup.db", autocommit=False)

con.execute("CREATE TABLE stock (branch TEXT, product TEXT, kilos INTEGER)")
con.execute("INSERT INTO stock VALUES ('station', 'coffee', 60)")
con.execute("INSERT INTO stock VALUES ('harbour', 'coffee', 5)")
con.execute("INSERT INTO stock VALUES ('harbour', 'sugar', 12)")
con.commit()

for row in con.execute("SELECT branch, kilos FROM stock WHERE product = 'coffee'"):
    print(row)
con.close()
```

```text
('station', 60)
('harbour', 5)
```

1. `connect` opens the file, or creates it. You get a **connection**. Always write `autocommit=False` with it. You will see why in a moment.
2. `CREATE TABLE` makes a table with three columns. Each one has a name and a type.
3. `INSERT INTO ... VALUES` adds a row. Text in SQL stands in **single** quotes.
4. **`con.commit()` makes everything final.** Without it, all is gone at the end.
5. `SELECT columns FROM table WHERE condition` asks. Each row comes as a tuple.

SQL words in capitals are only a habit, so that they can be seen better in the middle of Python.

### Put values in: with a question mark

The name of the branch usually comes from a variable. Then write a `?`, and hand over the values **separately**:

```python title="parameters.py"
import sqlite3

con = sqlite3.connect("cup.db", autocommit=False)
branch = "harbour"
rows = con.execute(
    "SELECT product, kilos FROM stock WHERE branch = ? AND kilos < ?", (branch, 10)
).fetchall()
print(rows)

new = [("market", "coffee", 8), ("airport", "coffee", 31), ("Mira's corner", "tea", 2)]
con.executemany("INSERT INTO stock VALUES (?, ?, ?)", new)
con.commit()
print(con.execute("SELECT count(*) FROM stock").fetchone())
con.close()
```

```text
[('coffee', 5)]
(6,)
```

- The first `?` gets the first value, the second one the second value. There are no quotes around the `?`.
- The values are always a tuple or a list. For a single one, `(branch,)` with a comma.
- `fetchall()` gives a list of all rows. `fetchone()` gives one row, or `None`.
- `executemany` runs the same for each entry of a list.

Never build an SQL text with an f-string. Why, you will see below, and it is one of the most important rules in this whole course.

### Both or nothing

```scene
title A transaction
a db 0,0.8 "station" "60 kg"
p laptop 50,0.8 "Program" "moves 20"
b db 100,0.8 "harbour" "5 kg"
step The program takes 20 away. The database notes it, but it is not valid yet. | p>a "-20" orange | hi p,a
step Now the power fails. | | hi p
step At the next start, the database sees: there was no commit. It throws the half step away. | | hi a
step With both steps and a commit, both are valid, in the same moment. | p>a "-20" green ; p>b "+20" green | hi a,b
```

```python title="move.py"
import sqlite3

con = sqlite3.connect("cup.db", autocommit=False)


def kilos(branch):
    query = "SELECT kilos FROM stock WHERE branch = ? AND product = 'coffee'"
    return con.execute(query, (branch,)).fetchone()[0]


def move(amount, *, fail):
    with con:
        con.execute("UPDATE stock SET kilos = kilos - ? WHERE branch = 'station'", (amount,))
        if fail:
            raise RuntimeError("the power fails")
        con.execute(
            "UPDATE stock SET kilos = kilos + ? WHERE branch = 'harbour' AND product = 'coffee'",
            (amount,),
        )


try:
    move(20, fail=True)
except RuntimeError as error:
    print(error, "->", kilos("station"), kilos("harbour"))
move(20, fail=False)
print("moved ->", kilos("station"), kilos("harbour"))
con.close()
```

```text
the power fails -> 60 5
moved -> 40 25
```

`with con:` is a frame around a **transaction**. If the block ends well, it does a `commit`. If an exception leaves it, it does a `rollback`, and everything since the last commit has never happened.

One trap: `with con:` does **not** close the connection. For this, you need `con.close()`, or `contextlib.closing`.

:::tip[First visit?]
Read "SQL in ten minutes" and "SQL injection", then do the lab. PostgreSQL, locks and pools come when you need them.
:::

## Why this matters

The internet page of a shop had a search field. In the code: `f"SELECT * FROM products WHERE name = '{text}'"`. Somebody typed a text with a quote in it, and after it a second question to the database. The page showed 80,000 customers, with addresses and passwords.

This attack is older than many of those who fall for it. It has needed a protection of **one character** since the beginning: the `?`.

## Objectives

After this page you can:

- create tables, and ask with `SELECT`, `JOIN` and `GROUP BY`
- hand over values safely, and explain SQL injection
- use transactions, and say what belongs in one
- let the database itself forbid impossible values
- work with PostgreSQL: connect, errors, pool, locks
- find out why a query is slow, and build an index
- change a table that is already in use

## Prerequisites

- [Errors](/programming/python/10-errors/) and `with`, [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/)
- [Overview of databases](/databases/) as a map
- For the PostgreSQL part: `pip install 'psycopg[binary]' psycopg_pool`, and a server. The quickest way is a container: `docker run --rm -e POSTGRES_PASSWORD=secret -p 127.0.0.1:5432:5432 postgres:16`

## Mental model

```mermaid
flowchart LR
  P["Program"] -->|"SQL with places"| C["Connection"]
  P -->|"values, separately"| C
  C --> T["Transaction:<br/>BEGIN ... COMMIT"]
  T --> L["Log on the disk<br/>(first)"] --> D["Tables and indexes<br/>(later)"]
```

The SQL text and the values travel separately, and never touch each other. And first, the database writes into its log what it is going to do. That is why it can clean up after a power failure.

## In depth

### SQL in ten minutes

Four words do nearly everything: `SELECT` (read), `INSERT` (add), `UPDATE` (change), `DELETE` (remove). A small helper prints results, so that the SQL is the main thing here:

```python title="tour.py"
import sqlite3

con = sqlite3.connect(":memory:", autocommit=False)
con.executescript("""
    CREATE TABLE branches (
        id   INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        city TEXT
    );
    CREATE TABLE orders (
        id        INTEGER PRIMARY KEY,
        branch_id INTEGER NOT NULL REFERENCES branches (id),
        drink     TEXT NOT NULL,
        cents     INTEGER NOT NULL CHECK (cents > 0)
    );
    INSERT INTO branches (name, city) VALUES
        ('station', 'Old Town'), ('harbour', 'Port'), ('airport', NULL);
    INSERT INTO orders (branch_id, drink, cents) VALUES
        (1, 'latte', 390), (1, 'tea', 250), (2, 'latte', 410), (2, 'latte', 410), (2, 'mocha', 450);
""")


def show(title, query, values=()):
    print("--", title)
    for row in con.execute(query, values):
        print("  ", *row)


show("sorted, only the first two", "SELECT drink, cents FROM orders ORDER BY cents DESC, id LIMIT 2")
show("one row per drink", """
    SELECT drink, count(*), sum(cents) FROM orders
    GROUP BY drink HAVING count(*) >= 1 ORDER BY sum(cents) DESC""")
show("two tables together", """
    SELECT branches.name, orders.drink FROM orders
    JOIN branches ON branches.id = orders.branch_id WHERE orders.cents > ?""", (400,))
show("also those without an order", """
    SELECT b.name, count(o.id) FROM branches AS b
    LEFT JOIN orders AS o ON o.branch_id = b.id GROUP BY b.id""")
show("without a city", "SELECT name FROM branches WHERE city IS NULL")
```

```text
-- sorted, only the first two
   mocha 450
   latte 410
-- one row per drink
   latte 3 1210
   mocha 1 450
   tea 1 250
-- two tables together
   harbour latte
   harbour latte
   harbour mocha
-- also those without an order
   station 2
   harbour 3
   airport 0
-- without a city
   airport
```

**The tables:**

- **`PRIMARY KEY`** is the column by which each row is known. An `INTEGER PRIMARY KEY` is numbered by SQLite itself.
- `NOT NULL`: must have a value. `UNIQUE`: no value twice. `CHECK`: a condition that must be true.
- `REFERENCES branches (id)` is a **foreign key**: the number must exist in the other table. An order does not contain the name of the branch, only its number. So the name stands in one place, and can be changed there.
- Money is an `INTEGER` in cents, for the reasons you know from [Values and variables](/programming/python/03-values-and-variables/).

**The questions:**

1. `ORDER BY ... DESC` sorts downwards, `ASC` upwards. **Without `ORDER BY`, no order is promised**, even if it looks right for months. `LIMIT 2` gives at most two rows.
2. `GROUP BY drink` makes one row of all rows with the same drink. For the others, you need a function: `count`, `sum`, `avg`, `min`, `max`. `WHERE` filters rows **before** grouping, `HAVING` filters groups **after** it.
3. `JOIN ... ON` puts rows of two tables together when the condition is true. If a column name exists in both, write the table in front.
4. With `JOIN`, the airport would be missing, since it has no order. `LEFT JOIN` keeps all rows of the left table, and fills up with `NULL`. `AS b` gives a short name.
5. **`NULL` means "unknown"**, not 0, and not empty text. `city = NULL` is never true, not even if it is `NULL`: nobody knows whether two unknown things are equal. Therefore, there is `IS NULL`. In Python, `NULL` becomes `None`.

### SQL injection

```python title="injection.py"
import sqlite3

con = sqlite3.connect(":memory:", autocommit=False)
con.execute("CREATE TABLE users (name TEXT, code TEXT)")
con.executemany("INSERT INTO users VALUES (?, ?)", [("mira", "4711"), ("lena", "0815")])

typed = "nobody' OR '1'='1"

unsafe = f"SELECT name, code FROM users WHERE name = '{typed}'"
print(unsafe)
print("unsafe:", con.execute(unsafe).fetchall())
print("safe:  ", con.execute("SELECT name, code FROM users WHERE name = ?", (typed,)).fetchall())
```

```text
SELECT name, code FROM users WHERE name = 'nobody' OR '1'='1'
unsafe: [('mira', '4711'), ('lena', '0815')]
safe:   []
```

The quote in the typed text **ends** the text in SQL, and the rest becomes part of the command. It is the same mistake as with `shell=True`: data has become code. With the `?`, the database has already understood the command before it sees the value. So the value can only be a value.

- This also protects you from harmless people who are called O'Brien.
- **Names of tables and columns cannot be a `?`.** If you need a variable one, compare it with a fixed list: `if column not in {"name", "city"}: raise ValueError(...)`.
- `LIKE ?` with `(f"%{word}%",)` searches for a part. The percent signs belong to the value.

### Let the database say no

The rules of a table are valid for every program, also for the one that somebody will write next year.

```python title="rules.py"
import sqlite3

con = sqlite3.connect(":memory:", autocommit=True)
con.execute("PRAGMA foreign_keys = ON")
con.autocommit = False
con.executescript("""
    CREATE TABLE branches (name TEXT PRIMARY KEY);
    CREATE TABLE stock (
        branch  TEXT NOT NULL REFERENCES branches (name),
        product TEXT NOT NULL,
        kilos   INTEGER NOT NULL CHECK (kilos >= 0),
        PRIMARY KEY (branch, product)
    ) STRICT;
    INSERT INTO branches VALUES ('station');
    INSERT INTO stock VALUES ('station', 'coffee', 10);
""")
con.commit()

for query in [
    "UPDATE stock SET kilos = kilos - 20",
    "INSERT INTO stock VALUES ('station', 'coffee', 1)",
    "INSERT INTO stock VALUES ('moon', 'coffee', 1)",
    "INSERT INTO stock VALUES ('station', 'tea', 'much')",
]:
    try:
        with con:
            con.execute(query)
    except sqlite3.IntegrityError as error:
        print(error)

upsert = """
    INSERT INTO stock VALUES (?, ?, ?)
    ON CONFLICT (branch, product) DO UPDATE SET kilos = kilos + excluded.kilos
    RETURNING kilos"""
with con:
    print(con.execute(upsert, ("station", "coffee", 5)).fetchone())
    print(con.execute(upsert, ("station", "sugar", 3)).fetchone())
```

```text
CHECK constraint failed: kilos >= 0
UNIQUE constraint failed: stock.branch, stock.product
FOREIGN KEY constraint failed
cannot store TEXT value in INTEGER column stock.kilos
(15,)
(3,)
```

1. A key can consist of **two** columns: each product exists only once per branch.
2. **SQLite checks foreign keys only if you switch it on**, for each connection, and outside of a transaction. That is why this program starts with `autocommit=True`. PostgreSQL always checks.
3. Without `STRICT`, SQLite would accept the text `much` in a number column. Use it for new tables.
4. `INSERT ... ON CONFLICT ... DO UPDATE` is called an **upsert**: add the row, or change it if it exists. `excluded` stands for the row that you wanted to add. This makes a program **repeatable without harm**.
5. `RETURNING` gives back values of the changed rows, without a second question.

### Transactions: what belongs in one?

- **Everything that is only true together.** Taking away and adding. An order and its items.
- **Nothing that takes long.** No HTTP call, no question to a human. A transaction holds locks, and the others are waiting.
- **Commit in batches when loading much.** A commit makes the disk write for real, and that is slow:

```python title="batches.py"
import pathlib
import sqlite3
import time

rows = [(n, f"order {n}") for n in range(2_000)]
for name, together in [("one commit per row", False), ("one commit for all", True)]:
    pathlib.Path("speed.db").unlink(missing_ok=True)
    con = sqlite3.connect("speed.db", autocommit=False)
    con.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, text TEXT)")
    start = time.perf_counter()
    for row in rows:
        con.execute("INSERT INTO t VALUES (?, ?)", row)
        if not together:
            con.commit()
    con.commit()
    print(f"{name}: {time.perf_counter() - start:.3f} s")
    con.close()
```

```text title="Example run"
one commit per row: 1.468 s
one commit for all: 0.004 s
```

The four promises of a transaction have the short name **ACID**: *atomic* (all or nothing), *consistent* (the rules are true afterwards), *isolated* (others do not see half a step), *durable* (confirmed means it is there).

About `autocommit`: the old default of `sqlite3` begins transactions by itself, but not always, and confuses everybody. With `autocommit=False`, there is **always** a transaction, and you commit. This is also how `psycopg` does it.

**Reading opens a transaction, too.** "Always" includes a simple `SELECT`. It stays open until you commit, and in SQLite, an open reading transaction keeps everybody else from committing: after some seconds, they get `database is locked`. A service that reads once in the morning and then waits for guests would block all writers until the evening. So put reading into `with con:` as well, and fetch all rows inside it.

### SQLite in real life

SQLite allows **one writer** at a time, and many readers. That is enough for astonishingly much: for tools, for devices, for small services on one server. Three settings for services:

```python title="settings.py"
import sqlite3

con = sqlite3.connect("service.db", timeout=10, autocommit=True)
print(con.execute("PRAGMA journal_mode = WAL").fetchone())
con.execute("PRAGMA foreign_keys = ON")
con.autocommit = False
con.close()
```

```text
('wal',)
```

- `timeout=10`: if somebody else is writing, wait up to 10 seconds before `database is locked`.
- `WAL` (*write-ahead log*): readers and the writer no longer block each other. The setting stays in the file.
- Never put the file on a network drive, and never simply copy it while it is in use. For a backup, there is `con.backup(other_connection)`.

### PostgreSQL

If several servers want to write, you need a database with a server. PostgreSQL is a good choice for nearly everything. The driver for Python is `psycopg`, version 3:

```python title="pg_first.py"
import os

import psycopg
from psycopg.rows import dict_row

with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5, row_factory=dict_row) as con:
    con.execute("DROP TABLE IF EXISTS stock")
    con.execute("""
        CREATE TABLE stock (
            branch  text NOT NULL,
            product text NOT NULL,
            kilos   integer NOT NULL CHECK (kilos >= 0),
            changed timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (branch, product)
        )""")
    con.execute("INSERT INTO stock VALUES (%s, %s, %s)", ("station", "coffee", 60))
    con.execute("INSERT INTO stock VALUES (%(b)s, %(p)s, %(k)s)", {"b": "harbour", "p": "coffee", "k": 5})
    names = ["station", "harbour", "moon"]
    query = "SELECT branch, kilos, changed FROM stock WHERE branch = ANY(%s) ORDER BY kilos"
    for row in con.execute(query, (names,)):
        print(row["branch"], row["kilos"], type(row["changed"]).__name__, row["changed"].tzinfo is not None)
```

```bash norun
export DATABASE_URL='postgresql://postgres:secret@127.0.0.1:5432/postgres'
python3 pg_first.py
```

```text
harbour 5 datetime True
station 60 datetime True
```

What is different from `sqlite3`:

1. **The address:** `postgresql://user:password@host:port/database`. It contains a password, so it comes from the environment.
2. **The place is called `%s`**, for every type, always without quotes. It has nothing to do with the `%` of Python. A real percent sign in the SQL is written as `%%`.
3. **`with psycopg.connect(...)` commits at the end, and also closes.** For a transaction inside, there is `with con.transaction():`.
4. `row_factory=dict_row` gives dictionaries instead of tuples.
5. A list is a single value here: `= ANY(%s)`. `IN %s` does not work.
6. `timestamptz` is a point in time with a time zone, and becomes a `datetime` that knows its zone. Always use this one.

**Errors** have classes, one for each cause:

```python title="pg_errors.py"
import os

import psycopg

with psycopg.connect(os.environ["DATABASE_URL"]) as con:
    try:
        con.execute("INSERT INTO stock VALUES ('station', 'coffee', 1)")
    except psycopg.errors.UniqueViolation as error:
        print(type(error).__name__, error.sqlstate, error.diag.constraint_name)
    try:
        con.execute("SELECT 1")
    except psycopg.errors.InFailedSqlTransaction as error:
        print(error)
    con.rollback()
    with con.transaction():
        con.execute("UPDATE stock SET kilos = 7 WHERE branch = 'harbour'")
    print(con.execute("SELECT kilos FROM stock WHERE branch = 'harbour'").fetchone())

try:
    psycopg.connect("postgresql://mira:wrong@127.0.0.1:1/cup", connect_timeout=2)
except psycopg.OperationalError as error:
    print(str(error).splitlines()[0])
```

```text
UniqueViolation 23505 stock_pkey
current transaction is aborted, commands ignored until end of transaction block
(7,)
connection failed: connection to server at "127.0.0.1", port 1 failed: Connection refused
```

The second message surprises everybody once: after an error, PostgreSQL refuses **everything** until the `rollback`. A `with con.transaction():` around the risky part does this for you.

`OperationalError` stands for "the database is not reachable, or has gone away". Only this one is worth trying again, with the growing pauses of the page [HTTP and APIs](/programming/python/25-http-and-apis/#try-again-but-politely). A `UniqueViolation` will be the same tomorrow.

### Two at the same time

Two programs read "60 kilos". Both calculate, and both write. One of the two changes is lost:

```python title="lost.py"
import os

import psycopg

url = os.environ["DATABASE_URL"]
READ = "SELECT kilos FROM stock WHERE branch = 'station'"
WRITE = "UPDATE stock SET kilos = %s WHERE branch = 'station'"

with psycopg.connect(url) as a, psycopg.connect(url) as b:
    seen_a = a.execute(READ).fetchone()[0]
    seen_b = b.execute(READ).fetchone()[0]
    a.execute(WRITE, (seen_a - 20,))
    a.commit()
    b.execute(WRITE, (seen_b - 5,))
    b.commit()
    print("60 - 20 - 5 =", a.execute(READ).fetchone()[0])
    a.rollback()

    a.execute(READ + " FOR UPDATE")
    b.execute("SET lock_timeout = '300ms'")
    try:
        b.execute(READ + " FOR UPDATE")
    except psycopg.errors.LockNotAvailable as error:
        print("b:", str(error).splitlines()[0])
```

```text
60 - 20 - 5 = 55
b: canceling statement due to lock timeout
```

Both were in a transaction, and it did not help! A transaction makes a step whole. It does not automatically protect you from an old value. Three ways out:

1. **Let the database calculate:** `SET kilos = kilos - 20`. This is the best one, if it is possible.
2. **Lock the row while reading:** `SELECT ... FOR UPDATE`. The next one has to wait until your commit. If two programs lock two rows in different order, both wait for each other: a **deadlock**. PostgreSQL notices it, and stops one of them. Always lock in the same order.
3. **Check when writing:** `UPDATE ... SET kilos = 40 WHERE branch = 'station' AND kilos = 60`. If `cursor.rowcount` is 0, somebody was faster: read again. You know this as "409 Conflict" from Kubernetes.

### Many connections: a pool

Each connection to PostgreSQL is a process on the server, with several megabytes of memory. By default, 100 are allowed. Opening one costs time:

```python title="pool.py"
import os
import time

import psycopg
from psycopg_pool import ConnectionPool

url = os.environ["DATABASE_URL"]

start = time.perf_counter()
for _ in range(100):
    with psycopg.connect(url) as con:
        con.execute("SELECT 1")
print(f"new connection each time: {(time.perf_counter() - start) * 10:.2f} ms")

with ConnectionPool(url, min_size=1, max_size=4, timeout=5) as pool:
    pool.wait()
    start = time.perf_counter()
    for _ in range(100):
        with pool.connection() as con:
            con.execute("SELECT 1")
    print(f"from the pool:            {(time.perf_counter() - start) * 10:.2f} ms")
```

```text title="Example run"
new connection each time: 9.16 ms
from the pool:            0.25 ms
```

A pool keeps some connections open, and lends them out. `with pool.connection()` commits and gives it back. Set `max_size` with a calculation: *10 containers × 4 processes × `max_size` 10 = 400 connections*. This is how a service that is scaled up stops its own database. For many clients, a pooler such as **PgBouncer** stands in front.

### Why is it slow?

Ask the database how it is going to work: `EXPLAIN`.

```python title="index.py"
import sqlite3
import time

con = sqlite3.connect(":memory:", autocommit=False)
con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer INTEGER, cents INTEGER)")
rows = ((n % 50_000, 300) for n in range(500_000))
con.executemany("INSERT INTO orders (customer, cents) VALUES (?, ?)", rows)
query = "SELECT sum(cents) FROM orders WHERE customer = 4711"


def measure(title):
    start = time.perf_counter()
    con.execute(query).fetchone()
    took = (time.perf_counter() - start) * 1000
    print(f"{title}: {took:.3f} ms, {con.execute('EXPLAIN QUERY PLAN ' + query).fetchone()[3]}")


measure("without index")
con.execute("CREATE INDEX orders_customer ON orders (customer)")
measure("with index")
```

```text title="Example run"
without index: 19.832 ms, SCAN orders
with index: 0.117 ms, SEARCH orders USING INDEX orders_customer (customer=?)
```

`SCAN` means: read every row. `SEARCH ... USING INDEX` means: look it up, as in the index of a book. In PostgreSQL, write `EXPLAIN (ANALYZE, BUFFERS)` in front. There, `Seq Scan` is reading everything, and `Index Scan` is looking it up.

- Build an index for columns that stand in `WHERE`, in `JOIN ... ON`, or in `ORDER BY`. A primary key already has one.
- Each index costs space, and makes writing slower. So not for every column.
- `WHERE lower(name) = ?` cannot use an index on `name`.

**The other slow thing is not visible in any plan:** a query in a loop. First 1 query for 500 orders, and then 500 for the customers. It is called the **N+1 problem**. Each one takes only 1 millisecond, and together with the way through the network they are a second. The cure is a `JOIN`, or `= ANY(%s)` with all numbers at once.

**Large results:** `fetchall()` gets everything into memory. In PostgreSQL, a loop over `con.execute()` does so too. Use a cursor on the server: `with con.cursor(name="big") as cur:`. For loading very much, `COPY` is the fastest way.

### Change a table that is in use

Tables change with the program. Such a change is called a **migration**: a numbered SQL file, which runs exactly once in each database.

```python title="migrate.py"
import sqlite3

MIGRATIONS = [
    "CREATE TABLE stock (branch TEXT, kilos INTEGER)",
    "ALTER TABLE stock ADD COLUMN product TEXT NOT NULL DEFAULT 'coffee'",
    "CREATE INDEX stock_product ON stock (product)",
]


def migrate(con):
    """Bring the database to the newest version. Return the numbers that were run."""
    done = []
    version = con.execute("PRAGMA user_version").fetchone()[0]
    for number, sql in enumerate(MIGRATIONS[version:], start=version + 1):
        with con:
            con.execute(sql)
            con.execute(f"PRAGMA user_version = {number}")
        done.append(number)
    return done


con = sqlite3.connect(":memory:", autocommit=False)
print(migrate(con))
print(migrate(con))
```

```text
[1, 2, 3]
[]
```

`user_version` is a number that SQLite keeps for you in the file. The f-string is allowed here, since `number` was counted by the program itself, and `PRAGMA` knows no `?`. For PostgreSQL, take a tool: **Alembic** in Python, or Flyway.

The hard part is not the tool. During a rollout, the **old and the new** version of your program run at the same time, and both must be able to work with the table. So never rename a column in one step, but in several: add the new one, write both, copy the old values, read the new one, and only then, one release later, delete the old one. This is called *expand and contract*.

### And ORMs?

An **ORM** such as SQLAlchemy or the one in Django turns rows into objects, and writes the SQL for you. This saves much typing in large applications. It does not save you from understanding SQL: whoever does not know it, will not notice the N+1 problem. For tools, `sqlite3` or `psycopg` is enough.

```fact
SQLite is probably the most widespread database in the world, with an estimated trillion files in use.
Three people look after it. It has about 590 times as much test code as program code, and they have promised to support it until the year 2050. The Library of Congress recommends the format for storing data for the long term.
```

## Worked example

**Problem:** "Is it getting better or worse?" The report of the last page should remember every day, and compare.

1. **Which question do I want to ask?** "How much has each server grown since a certain day?" From this follows the table: one row per server and day.
2. **What makes a row unique?** Server **and** day. So the program may run twice a day without harm.
3. **The comparison:** the same table twice, once for the old day, once for the new one.

```python title="history.py"
import sqlite3
from contextlib import closing

SCHEMA = """
    CREATE TABLE IF NOT EXISTS disk (
        server TEXT NOT NULL,
        day    TEXT NOT NULL,
        used   INTEGER NOT NULL CHECK (used BETWEEN 0 AND 100),
        PRIMARY KEY (server, day)
    ) STRICT"""


def open_history(path):
    con = sqlite3.connect(path, timeout=10, autocommit=False)
    with con:
        con.execute(SCHEMA)
    return con


def save(con, day, values):
    """Save the percentage of each server for a day. A second run replaces the first one."""
    with con:
        con.executemany(
            """INSERT INTO disk VALUES (?, ?, ?)
               ON CONFLICT (server, day) DO UPDATE SET used = excluded.used""",
            [(server, day, used) for server, used in values.items()],
        )


def growth(con, old_day, new_day):
    """Return (server, old, new) for servers with both days, the largest growth first."""
    return con.execute(
        """SELECT new.server, old.used, new.used
           FROM disk AS new JOIN disk AS old ON old.server = new.server
           WHERE old.day = ? AND new.day = ?
           ORDER BY new.used - old.used DESC, new.server""",
        (old_day, new_day),
    ).fetchall()


if __name__ == "__main__":
    with closing(open_history(":memory:")) as con:
        save(con, "2026-11-24", {"beans": 41, "web1": 12, "db1": 60})
        save(con, "2026-12-01", {"beans": 70, "web1": 12, "db1": 58, "web2": 5})
        save(con, "2026-12-01", {"beans": 71})
        for server, old, new in growth(con, "2026-11-24", "2026-12-01"):
            days = f"full in {(100 - new) / (new - old) * 7:.0f} days" if new > old else ""
            print(f"{server:<6} {old:>3}% -> {new:>3}%  {days}")
```

```text
beans   41% ->  71%  full in 7 days
web1    12% ->  12%  
db1     60% ->  58%
```

**What does it teach?** Days in the form `2026-12-01` can be compared and sorted as text, which is the reason for this form. `web2` is missing in the comparison, since it is new: is this what Mira wants? With a `LEFT JOIN`, it would be there. And the last column is the first forecast of your life as an engineer: *beans* will be full in a week.

## Demo lab

Files are in
[`labs/programming/python/27-databases`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/27-databases).

You write `stock.py`, the program that never loses coffee again. It only needs the standard library.

1. `class NotEnough(Exception)`.
2. `open_stock(path)` returns a connection with `autocommit=False`, and creates the table `stock` with `branch`, `product` and `kilos` if it is missing. Each pair of branch and product exists once, and the database itself refuses negative numbers.
3. `add(con, branch, product, kilos)` adds to what is there, or creates the row. It returns the new amount.
4. `move(con, product, kilos, source, target)` moves, all or nothing. If the source has too little, or nothing at all, it raises `NotEnough`, and nothing has changed. The target may be new.
5. `totals(con)` returns a dictionary: product to the sum over all branches.
6. `below(con, limit)` returns a list of `(branch, product, kilos)` with **fewer** than `limit` kilos, smallest first, then by branch and product.
7. After `add` and `move`, the changes are final: another connection sees them.
8. `python3 check.py ~/python/stock.py`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```python title="stock.py" norun
import sqlite3


class NotEnough(Exception):
    """The source has less than what should be moved."""


SCHEMA = """
    CREATE TABLE IF NOT EXISTS stock (
        branch  TEXT NOT NULL,
        product TEXT NOT NULL,
        kilos   INTEGER NOT NULL CHECK (kilos >= 0),
        PRIMARY KEY (branch, product)
    ) STRICT"""

ADD = """
    INSERT INTO stock VALUES (?, ?, ?)
    ON CONFLICT (branch, product) DO UPDATE SET kilos = kilos + excluded.kilos
    RETURNING kilos"""


def open_stock(path):
    """Open the database, and create the table if it is missing."""
    con = sqlite3.connect(path, timeout=10, autocommit=False)
    with con:
        con.execute(SCHEMA)
    return con


def add(con, branch, product, kilos):
    """Add kilos to a branch. Return the new amount."""
    with con:
        return con.execute(ADD, (branch, product, kilos)).fetchone()[0]


def move(con, product, kilos, source, target):
    """Move kilos between two branches, all or nothing."""
    with con:
        changed = con.execute(
            "UPDATE stock SET kilos = kilos - ? WHERE branch = ? AND product = ? AND kilos >= ?",
            (kilos, source, product, kilos),
        ).rowcount
        if changed == 0:
            raise NotEnough(f"{source} has less than {kilos} kg of {product}")
        con.execute(ADD, (target, product, kilos)).fetchone()


def totals(con):
    """Return the sum of each product over all branches."""
    with con:
        return dict(con.execute("SELECT product, sum(kilos) FROM stock GROUP BY product"))


def below(con, limit):
    """Return the rows with fewer kilos than the limit, smallest first."""
    with con:
        return con.execute(
            "SELECT branch, product, kilos FROM stock WHERE kilos < ? ORDER BY kilos, branch, product",
            (limit,),
        ).fetchall()
```

`rowcount` says how many rows an `UPDATE` has changed. Looking and taking away happen in **one** command, so nobody can come in between.

`totals` and `below` only read, and still use `with con:`. It ends the reading transaction. Without it, nobody else could write any more.

</details>

## Exercises

**Recall**

1. What does `with con:` do in `sqlite3`, and what does it not do?
2. Why is `WHERE city = NULL` never true?
3. What do the four letters of ACID mean?

**Apply**

Use the tables of `tour.py`.

4. Write the question for the sales of each branch in cents, highest first, also for branches without orders.
5. Write the command that deletes all orders under 300 cents. How do you find out how many there were?
6. Write the search for branches whose name contains a word that a user has typed.

**Troubleshoot**

7. `sqlite3.ProgrammingError: Incorrect number of bindings supplied. The current statement uses 1, and there are 7 supplied.` The call was `con.execute("... WHERE branch = ?", ("station"))`. Explain the 7.
8. Your program writes 500 rows, ends without an error, and the table is empty. Why?
9. After scaling to 30 pods, PostgreSQL says `FATAL: sorry, too many clients already`. What do you do?

**Design**

10. In one transaction, a program books an order, sends an e-mail, and then commits. What can go wrong, and how is it better?
11. SQLite or PostgreSQL: a tool on your laptop, a shop with three web servers, a sensor in the fridge?
12. A column `phone` should become `mobile`. The service may not stand still. Write down the steps.

<details>
<summary>Solutions</summary>

1. It does a commit, or a rollback after an exception. It does not close.
2. `NULL` means "unknown". A comparison with something unknown is itself unknown, so not true. `IS NULL` is right.
3. Atomic, consistent, isolated, durable.
4. `SELECT b.name, coalesce(sum(o.cents), 0) AS total FROM branches AS b LEFT JOIN orders AS o ON o.branch_id = b.id GROUP BY b.id ORDER BY total DESC`. The sum of nothing is `NULL`. `coalesce` takes the first value that is not `NULL`. Without it, you get `None` for the airport, which is also a correct answer here.
5. `con.execute("DELETE FROM orders WHERE cents < ?", (300,)).rowcount`, and then commit. It is wise to run it as a `SELECT` first.
6. `con.execute("SELECT name FROM branches WHERE name LIKE ?", (f"%{word}%",))`.
7. `("station")` is not a tuple, only a text in brackets, and it has 7 characters. Each one was taken as a value. Right: `("station",)`.
8. There was no `commit`.
9. Calculate: pods × processes × pool size. Make the pool smaller, or put PgBouncer in front. More `max_connections` costs memory, and only moves the limit.
10. The e-mail is gone, and then the commit fails: the customer has a confirmation without an order. And while the mail server is slow, the transaction holds its locks. Better: in the same transaction, write a row "send an e-mail" into a table. After the commit, a second program sends it. This is called an *outbox*. You will build it in stage 8.
11. SQLite. PostgreSQL, since three servers write. SQLite.
12. Add `mobile`. A version that writes both and reads `phone`. Copy old values in small batches. A version that reads `mobile`. A version that no longer writes `phone`. Delete `phone`. Each step can be rolled back.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory saves orders, and afterwards lists what has not been paid:

```python title="broken.py" norun
import pathlib
import sqlite3
import tempfile

PATH = pathlib.Path(tempfile.mkdtemp()) / "orders.db"
ORDERS = [
    ("station", 390, "2026-12-01"),
    ("harbour", 450, None),
    ("Mira's corner", 1200, None),
]


def save(orders):
    con = sqlite3.connect(PATH, autocommit=False)
    con.execute("CREATE TABLE IF NOT EXISTS orders (branch TEXT, cents INTEGER, paid_on TEXT)")
    for branch, cents, paid_on in orders:
        con.execute(f"INSERT INTO orders VALUES ('{branch}', {cents}, '{paid_on}')")
    con.close()


def unpaid():
    con = sqlite3.connect(PATH, autocommit=False)
    rows = con.execute("SELECT branch, cents FROM orders WHERE paid_on = NULL").fetchall()
    con.close()
    return rows


save(ORDERS)
print("not paid:")
for branch, cents in unpaid():
    print(f"  {branch}: {cents / 100:.2f}")
```

**What Lena reports:** "It only breaks since we have Mira's corner. I took out the quote, and then it said `no such table`. And once, it said that everybody had paid. I do not believe that."

The right output:

```text title="Example run"
not paid:
  harbour: 4.50
  Mira's corner: 12.00
```

<details>
<summary>Solution</summary>

1. The f-string: the quote in "Mira's" ends the text. Use `?` for all three values. This also repairs a second, silent mistake: `None` was saved as the **text** `None`, and not as `NULL`.
2. There is no `commit`. So at `close()`, everything is thrown away, even the table itself. `with con:` around the writing.
3. `= NULL` is never true. `IS NULL`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What protects you from SQL injection?
- Quotes around the value
- An f-string with `!r`
+ A `?` or `%s` in the SQL, and the values separately
! The command is understood before the value is seen.

? Type the method that makes your changes final. Only its name.
= commit
= commit()
= con.commit()
! `with con:` calls it for you at the end of the block.

? An exception leaves a `with con:` block. What happens?
- The changes until then stay
+ All changes since the last commit are undone
- The connection is closed
! That is the rollback.

? Which condition finds rows without a value?
- `WHERE city = NULL`
- `WHERE city = ''`
+ `WHERE city IS NULL`
! A comparison with something unknown is never true.

? You want all branches, also those without orders. Which join do you need?
- `JOIN`
+ `LEFT JOIN`
- `UNION`
! It keeps all rows of the left table.

? A query without `ORDER BY` has given the rows in order for months. What may you rely on?
- They are always sorted by the primary key
- They come in the order in which they were added
+ On nothing
! No order is promised.

? Two programs read 60 and both write a new value. What is the simplest protection?
- A faster server
+ `SET kilos = kilos - 20`
- `autocommit=True`
! Reading, calculating and writing become a single step in the database.

? `EXPLAIN QUERY PLAN` says `SCAN orders`. What does it mean?
+ Every row is read
- An index is used
- The table is damaged
! With a suitable index, it says `SEARCH`.

? For which problem do you need a pool?
- Too many rows in a table
+ Opening connections takes long, and their number is limited
- Two programs write the same row
! It keeps some of them open, and lends them out.

? After an error, PostgreSQL refuses every command in the transaction. Type the method that you need, only its name.
= rollback
= rollback()
= con.rollback()
! Or use `with con.transaction():` around the risky part.
```

## Common mistakes

- **Building SQL with an f-string,** "because the value comes from us". Until it no longer does.
- **Forgetting the commit,** or committing in the middle of what belongs together.
- **A query in a loop.** One question for all is nearly always possible.
- **`SELECT *` in a program.** When somebody adds a column, the numbers of the columns change.

## In production

- **Rights:** the program does not need to be the owner of the tables. A report needs only `SELECT`.
- **Limits:** `statement_timeout` and `idle_in_transaction_session_timeout` in PostgreSQL stop queries and forgotten transactions that hold up everybody else.
- **Backups** count only after a restore that you have tried out. `pg_dump` for small ones, base backups with the log for large ones.
- **Watch:** number of connections, slowest queries (`pg_stat_statements`), lag of the replicas, free disk.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `database/sql` in the standard library **is** already a pool. You commit yourself, and `defer tx.Rollback()` cleans up. For PostgreSQL, the driver is `pgx` |
| Rust | `sqlx` can check your SQL against a real database while compiling. A transaction that is not committed is rolled back when it is dropped |
| Shell | `sqlite3 cup.db "SELECT ..."` and `psql -c`. Without parameters in the same sense, so only for values that are your own |

## Oral questions

1. *What is SQL injection, and how do you prevent it?* Strong answer: data becomes code, parameters, table names from a fixed list, few rights. ([SQL injection](#sql-injection))
2. *What does a transaction promise, and what does it not?* Strong answer: ACID, but not against an old value that you have read before. ([Two at the same time](#two-at-the-same-time))
3. *A query is slow. How do you proceed?* Strong answer: `EXPLAIN`, scan or index, N+1, size of the result. ([Why is it slow?](#why-is-it-slow))
4. *How large should a pool be?* Strong answer: pods times processes times size stays under the limit, PgBouncer. ([A pool](#many-connections-a-pool))
5. *How do you rename a column without downtime?* Strong answer: two versions run at once, expand and contract. ([Change a table](#change-a-table-that-is-in-use))

## Cheat sheet

| Task | How |
| --- | --- |
| Open SQLite | `sqlite3.connect(path, timeout=10, autocommit=False)` |
| Transaction | `with con:` |
| Values | `con.execute("... WHERE a = ?", (value,))`, in psycopg `%s` |
| Many rows | `con.executemany(sql, list_of_tuples)` |
| Read | `for row in con.execute(...)`, `.fetchone()`, `.fetchall()` |
| Number of changed rows | `con.execute(...).rowcount` |
| Add or change | `INSERT ... ON CONFLICT (key) DO UPDATE SET x = excluded.x` |
| PostgreSQL | `with psycopg.connect(url, connect_timeout=5) as con:` |
| Lock a row | `SELECT ... FOR UPDATE` |
| Pool | `with ConnectionPool(url, max_size=4) as pool:`, `with pool.connection() as con:` |
| How does it work? | `EXPLAIN QUERY PLAN ...`, in PostgreSQL `EXPLAIN (ANALYZE, BUFFERS) ...` |

## Primary sources

- Python documentation: [`sqlite3`](https://docs.python.org/3/library/sqlite3.html)
- [psycopg 3](https://www.psycopg.org/psycopg3/docs/), [PostgreSQL documentation](https://www.postgresql.org/docs/current/)
- [When to use SQLite](https://sqlite.org/whentouse.html)
- [OWASP: SQL injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)

```next
Your tools can now talk to everything: to people, programs, files, APIs, servers, clouds, clusters and databases. And no coffee disappears any more.
But they do one thing after the other. The report asks 200 servers, and waits 200 times. For 7 minutes, the computer does nearly nothing. Can one program wait for 200 things at the same time?
/programming/python/28-threads/ | Threads and the GIL
```
