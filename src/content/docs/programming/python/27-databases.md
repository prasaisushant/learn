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

con.execute("DROP TABLE IF EXISTS stock")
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
2. `CREATE TABLE` makes a table with three columns. Each one has a name and a type. If the table is already there, this is an error. **And it is already there when you start the program a second time:** the file `cup.db` stays, which is the whole point of a database. Therefore, this practice program first throws the old table away with `DROP TABLE IF EXISTS`. In a real program, you do the opposite: `CREATE TABLE IF NOT EXISTS` leaves an existing table with all its rows alone.
3. `INSERT INTO ... VALUES` adds a row. Text in SQL stands in **single** quotes.
4. **`con.commit()` makes everything final.** Without it, all is gone at the end.
5. `SELECT columns FROM table WHERE condition` asks. Each row comes as a tuple.

SQL words in capitals are only a habit, so that they can be seen better in the middle of Python.

Something has gone wrong while trying? Delete the file `cup.db`, and run `first.py` again. Then you are back at these three rows.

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

- Run it twice, and the second number is `(9,)`: the three rows were added again. Nothing in this table forbids it. How a table can forbid it comes under "Let the database say no".
- The first `?` gets the first value, the second one the second value. There are no quotes around the `?`.
- The values are always a tuple or a list. For a single one, `(branch,)` with a comma.
- `fetchall()` gives a list of all rows. `fetchone()` gives one row, or `None`.
- `executemany` runs the same for each entry of a list.
- **The star has two meanings.** `SELECT *` means "all columns". `count(*)` means "the number of rows".
- `row[1]` is hard to read. If you write `con.row_factory = sqlite3.Row` directly after `connect`, each row also knows the names: `row["kilos"]`. The numbers still work.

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
        con.execute(
            "UPDATE stock SET kilos = kilos - ? WHERE branch = 'station' AND product = 'coffee'",
            (amount,),
        )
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
- For the PostgreSQL part: `pip install 'psycopg[binary]' psycopg_pool`, and a server. The quickest way is a container: `docker run --rm -e POSTGRES_PASSWORD=secret -p 127.0.0.1:5432:5432 postgres:16`. Here, `-e` hands over the password that the server shall use, and `-p` makes its port 5432 reachable, only from your own computer. The command keeps this terminal busy, so work in a second one. `Ctrl+C` ends the server, and `--rm` then removes it together with all its data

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

Four words do nearly everything: `SELECT` (read), `INSERT` (add), `UPDATE` (change), `DELETE` (remove). A small helper prints results, so that the SQL is the main thing here.

Two things in the next program are new. `":memory:"` instead of a file name gives you a database that lives only in memory and is gone at the end, which is ideal for trying things out. And `executescript` runs several commands at once, separated by `;`.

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
    GROUP BY drink ORDER BY sum(cents) DESC""")
show("only drinks sold more than once", """
    SELECT drink, count(*) FROM orders GROUP BY drink HAVING count(*) > 1""")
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
-- only drinks sold more than once
   latte 3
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
2. `GROUP BY drink` makes one row of all rows with the same drink. For the others, you need a function: `count`, `sum`, `avg`, `min`, `max`. `WHERE` filters rows **before** grouping, `HAVING` filters groups **after** it, so mocha and tea are gone in the third answer.
3. `JOIN ... ON` puts rows of two tables together when the condition is true. If a column name exists in both, write the table in front.
4. With `JOIN`, the airport would be missing, since it has no order. `LEFT JOIN` keeps all rows of the left table, and fills up with `NULL`. `AS b` gives a short name. Two details in this question:
   - `count(o.id)` counts only rows in which `o.id` is not `NULL`, so the airport gets 0. `count(*)` would count the filled-up row as well, and give 1.
   - `b.name` stands in no function, although we group by `b.id`. This is allowed here, because `id` is the primary key: one number, one name. In other cases, PostgreSQL refuses it, and SQLite silently takes the value of **any** row of the group.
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
- **Names of tables and columns cannot be a `?`.** You get `near "?": syntax error`. If you need a variable one, compare it with a fixed list: `if column not in {"name", "city"}: raise ValueError(...)`.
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

About `autocommit`: the old default of `sqlite3` begins transactions by itself, but only before `INSERT`, `UPDATE`, `DELETE` and `REPLACE`, not before `CREATE TABLE`. If you forget the `commit` there, the table is in the file and its rows are not, which confuses everybody. With `autocommit=False`, there is **always** a transaction, and you commit. This is also how `psycopg` does it.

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

- `timeout=10`: if somebody else is writing, wait up to 10 seconds before `database is locked`. There is one case in which it does not wait, and it is shown directly below.
- `WAL` (*write-ahead log*): readers and the writer no longer block each other. The setting stays in the file.
- Never put the file on a network drive, and never simply copy it while it is in use. For a backup, there is `con.backup(other_connection)`.

**The case in which the timeout does not help:** your transaction has **read** something, then somebody else writes and commits, and then you want to write, too. What you have read is now out of date. Waiting would not make it new again, so the error comes at once:

```python title="locked.py"
import sqlite3
import time

a = sqlite3.connect("shared.db", timeout=5, autocommit=True)
a.execute("PRAGMA journal_mode = WAL")
a.execute("CREATE TABLE IF NOT EXISTS stock (kilos INTEGER)")
a.execute("INSERT INTO stock VALUES (60)")
a.autocommit = False
b = sqlite3.connect("shared.db", timeout=5, autocommit=False)

a.execute("SELECT kilos FROM stock").fetchone()
with b:
    b.execute("UPDATE stock SET kilos = 55")

start = time.monotonic()
try:
    a.execute("UPDATE stock SET kilos = 40")
except sqlite3.OperationalError as error:
    print(f"{error}, after {time.monotonic() - start:.0f} seconds")

a.rollback()
with a:
    a.execute("UPDATE stock SET kilos = kilos - 20")
print(a.execute("SELECT kilos FROM stock").fetchone())
a.close()
b.close()
```

```text
database is locked, after 0 seconds
(35,)
```

So: begin a transaction that will write with the **writing** command, or roll back and repeat the whole of it, including the reading.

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
2. **The place is called `%s`**, for every type, always without quotes. It has nothing to do with the `%` of Python. If you hand over values, a real percent sign in the SQL is written as `%%`. Without values, psycopg sends the text as it is, and a single `%` is right.
3. **`with psycopg.connect(...)` commits at the end, and also closes.** For a transaction inside, there is `with con.transaction():`.
4. `row_factory=dict_row` gives dictionaries instead of tuples.
5. A list is a single value here: `= ANY(%s)`. `IN %s` does not work.
6. `timestamptz` is a point in time with a time zone, and becomes a `datetime` that knows its zone. Always use this one.
7. If you want euros instead of cents for money, the type is `numeric(10, 2)`: ten digits, two of them after the point. It becomes a `Decimal`. Never use `real` or `double precision` for money, since they are the `float` of the database.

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

In the first line, `23505` is the official number of this error (`sqlstate`), which is the same in every program that speaks with PostgreSQL. `error.diag` holds the details, here the name of the rule that was broken. PostgreSQL itself gave this name to the primary key of `stock`.

The second message surprises everybody once: after an error, PostgreSQL refuses **everything** until the `rollback`. A `with con.transaction():` around the risky part does this for you. You can also put one **inside** of another. Then an error in the inner block takes back only the inner part (this is called a *savepoint*), and the outer transaction goes on:

```python title="savepoint.py"
import os

import psycopg

with psycopg.connect(os.environ["DATABASE_URL"]) as con:
    con.execute("DROP TABLE IF EXISTS arrivals")
    con.execute("CREATE TABLE arrivals (sack integer PRIMARY KEY)")
    with con.transaction():
        for sack in (1, 2, 2, 3):
            try:
                with con.transaction():
                    con.execute("INSERT INTO arrivals VALUES (%s)", (sack,))
            except psycopg.errors.UniqueViolation:
                print("sack", sack, "was already there")
    print(con.execute("SELECT count(*) FROM arrivals").fetchone())
```

```text
sack 2 was already there
(3,)
```

**Which errors are worth trying again?** Ask yourself: can it be better in a minute?

| Error | What has happened | Try again? |
| --- | --- | --- |
| `UniqueViolation`, `CheckViolation` and other rules | Your data breaks a rule | No. It will be the same tomorrow |
| `OperationalError`: refused, connection lost | The server is away, or starting again | Yes, with a new connection and the growing pauses of the page [HTTP and APIs](/programming/python/25-http-and-apis/#try-again-but-politely) |
| `OperationalError`: wrong password, unknown database | Wrong settings. It has the same class! | No. So always limit the number of tries |
| `DeadlockDetected`, `SerializationFailure` | Another transaction was in your way | Yes, the **whole** transaction, on the same connection |
| `LockNotAvailable`, `QueryCanceled` | A time limit was reached | Sometimes. Ask first what took so long |

The last two rows are subclasses of `OperationalError`. So write their `except` **before** the one for `OperationalError`.

**One case has no good answer:** the connection breaks *during* the commit. Was it saved, or not? You cannot know. So repeat only what does no harm when it happens twice: "set to 40", or an `INSERT` with a key that you have chosen yourself, so that the second one is refused. It is the same thought as the idempotency key of the page about HTTP.

### Two at the same time

Two programs read "60 kilos". Both calculate, and both write. One of the two changes is lost:

```scene
title The lost update
a laptop 0,0.2 "Lena" "sells 20"
b laptop 0,1.6 "Sam" "sells 5"
d db 100,0.9 "station" "60 kg"
step Both ask at nearly the same time. Both hear: 60. | d>a "60" blue ; d>b "60" blue | hi a,b
step Lena calculates 60 - 20, and writes 40. That is right. | a>d "40" green | hi a,d
step Sam still believes in the 60, and writes 55. | b>d "55" red | hi b,d
step Now the table says 55, but only 35 kilos are left. Nobody got an error. | | hi d
```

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

There is also a fourth one: let PostgreSQL watch over it.

### How much may a transaction see of the others?

This is what the **isolation level** decides. PostgreSQL has three of them:

| Level | What you see | What you must do |
| --- | --- | --- |
| `READ COMMITTED`, the default | Each command sees everything that is committed at **its** start. Two equal `SELECT`s can give different answers | Think of the lost update yourself, with the three ways above |
| `REPEATABLE READ` | The whole transaction works with **one** picture of the data, taken at its first command | Be ready for a `SerializationFailure` when you change a row that somebody else has changed since |
| `SERIALIZABLE` | As if all transactions ran one after the other | The same, and more often |

With the two higher levels, the error is not a fault, but the plan: the database says "your picture is out of date, once again, please". So there must be a loop that repeats the **whole** transaction, including the reading:

```python title="again.py"
import os
import random
import time

import psycopg
from psycopg import IsolationLevel
from psycopg.errors import DeadlockDetected, SerializationFailure

url = os.environ["DATABASE_URL"]
READ = "SELECT kilos FROM stock WHERE branch = 'station'"
WRITE = "UPDATE stock SET kilos = %s WHERE branch = 'station'"


def sell(con, amount, *, tries=5, disturb=None):
    """Take some kilos away. Repeat the whole transaction if somebody was in the way."""
    for attempt in range(1, tries + 1):
        try:
            with con.transaction():
                seen = con.execute(READ).fetchone()[0]
                if disturb and attempt == 1:
                    disturb()
                con.execute(WRITE, (seen - amount,))
            return attempt
        except (SerializationFailure, DeadlockDetected) as error:
            print("again:", str(error).splitlines()[0])
            time.sleep(random.uniform(0, 0.05 * 2**attempt))
    raise RuntimeError(f"no success after {tries} tries")


with psycopg.connect(url, autocommit=True) as a, psycopg.connect(url, autocommit=True) as b:
    a.execute(WRITE, (60,))
    a.isolation_level = IsolationLevel.REPEATABLE_READ
    print("tries:", sell(a, 20, disturb=lambda: sell(b, 5)))
    print("left:", a.execute(READ).fetchone()[0])
```

```text
again: could not serialize access due to concurrent update
tries: 2
left: 35
```

1. `disturb` plays the bad luck: in the middle of the first try, the other connection sells 5 kilos.
2. The `UPDATE` then fails, `con.transaction()` rolls back, and the second try reads the new 55. In the end, 35 are left, which is right.
3. `autocommit=True` in psycopg means that a transaction exists only where you write `with con.transaction():`. This makes it clear where each one begins and ends.
4. The number of tries is limited, and the pause has some chance in it, so that two rivals do not meet again and again.

Which one should you take? For most programs, the default level with "let the database calculate" or `FOR UPDATE`. The higher levels are good when a decision depends on **many** rows, for example "at least one waiter must stay on duty".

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
print(f"new connection each time: {(time.perf_counter() - start) / 100 * 1000:.2f} ms")

with ConnectionPool(url, min_size=1, max_size=4, timeout=5) as pool:
    pool.wait()
    start = time.perf_counter()
    for _ in range(100):
        with pool.connection() as con:
            con.execute("SELECT 1")
    print(f"from the pool:            {(time.perf_counter() - start) / 100 * 1000:.2f} ms")
```

```text title="Example run"
new connection each time: 9.16 ms
from the pool:            0.25 ms
```

The time is divided by the 100 rounds, and times 1000 makes milliseconds of it.

A pool keeps some connections open, and lends them out. `min_size` are always open, `max_size` is the most, and `pool.wait()` waits until the first ones are there. `with pool.connection()` commits and gives it back. If all are lent out, the next one waits, here at most 5 seconds (`timeout`). Set `max_size` with a calculation: *10 containers × 4 processes × `max_size` 10 = 400 connections*. This is how a service that is scaled up stops its own database. For many clients, a pooler such as **PgBouncer** stands in front.

PgBouncer is usually set to *transaction mode*: your program gets a real connection only for the length of **one transaction**, and perhaps another one for the next. So everything that belongs to a connection and not to a transaction breaks:

| Does not work any more | Instead |
| --- | --- |
| `SET lock_timeout = ...` | `SET LOCAL ...`, which is valid for this transaction only |
| `pg_advisory_lock` (a lock with a name of your own) | `pg_advisory_xact_lock` |
| Temporary tables over several transactions, `LISTEN` | A direct connection, past PgBouncer |
| Prepared statements, which psycopg makes by itself for repeated queries | `psycopg.connect(..., prepare_threshold=None)`, or the setting `max_prepared_statements` in a newer PgBouncer |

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

`SCAN` means: read every row. `SEARCH ... USING INDEX` means: look it up, as in the index of a book. 
In PostgreSQL, write `EXPLAIN (ANALYZE, BUFFERS)` in front. It really runs the query, and tells you more:

```python title="pg_plan.py"
import os

import psycopg

with psycopg.connect(os.environ["DATABASE_URL"]) as con:
    con.execute("DROP TABLE IF EXISTS receipts")
    con.execute("CREATE TABLE receipts (id serial PRIMARY KEY, customer integer, cents integer)")
    con.execute("""INSERT INTO receipts (customer, cents)
                   SELECT n % 50000, 300 FROM generate_series(1, 200000) AS n""")
    con.execute("ANALYZE receipts")
    for step in ("without", "with"):
        if step == "with":
            con.execute("CREATE INDEX receipts_customer ON receipts (customer)")
        print("--", step, "an index")
        plan = "EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM receipts WHERE customer = 4711"
        for (line,) in con.execute(plan):
            print(line)
```

```text title="Example run"
-- without an index
Seq Scan on receipts  (cost=0.00..3582.00 rows=4 width=12) (actual time=0.218..9.156 rows=4 loops=1)
  Filter: (customer = 4711)
  Rows Removed by Filter: 199996
  Buffers: shared hit=1082
Planning:
  Buffers: shared hit=18 read=1
Planning Time: 0.147 ms
Execution Time: 9.173 ms
-- with an index
Index Scan using receipts_customer on receipts  (cost=0.42..19.73 rows=4 width=12) (actual time=0.026..0.031 rows=4 loops=1)
  Index Cond: (customer = 4711)
  Buffers: shared hit=4 read=3
Planning:
  Buffers: shared hit=5 read=1
Planning Time: 0.157 ms
Execution Time: 0.055 ms
```

Read it from the inside to the outside, and look at these words:

- `Seq Scan` is reading everything. `Index Scan` is looking it up. `Bitmap Heap Scan` is in between: first it collects from the index where the rows are, then it fetches them.
- **The first bracket is an estimate,** the second one, after `actual`, is what really happened. `rows=4` in both: the database knows its data well. If the two are far apart, such as 1 and 90,000, it plans with old numbers, and often badly. `ANALYZE receipts` renews them. Usually, PostgreSQL does this by itself.
- `Rows Removed by Filter` was read for nothing. A large number here calls for an index.
- `Buffers` counts blocks of 8 KiB: `hit` came from memory, `read` from the disk or the system.

- Build an index for columns that stand in `WHERE`, in `JOIN ... ON`, or in `ORDER BY`. A primary key already has one.
- Each index costs space, and makes writing slower. So not for every column.
- `WHERE lower(name) = ?` cannot use an index on `name`. Build one on the result: `CREATE INDEX branches_lower ON branches (lower(name))`.
- An index on a column in which nearly all rows have the same value, such as `done`, helps nobody who searches for this value. Reading everything is then faster, and the database does so.

**The other slow thing is not visible in any plan:** a query in a loop. First 1 query for 500 orders, and then 500 for the customers. It is called the **N+1 problem**:

```python title="n_plus_one.py"
import sqlite3

con = sqlite3.connect(":memory:", autocommit=False)
con.executescript("""
    CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
    CREATE TABLE orders (id INTEGER PRIMARY KEY, customer INTEGER, cents INTEGER);
""")
con.executemany("INSERT INTO customers VALUES (?, ?)", [(n, f"guest {n}") for n in range(500)])
con.executemany("INSERT INTO orders (customer, cents) VALUES (?, ?)", [(n, 300) for n in range(500)])
con.commit()

queries = 0


def count(_):
    global queries
    queries += 1


con.set_trace_callback(count)

one = []
for customer, cents in con.execute("SELECT customer, cents FROM orders ORDER BY id").fetchall():
    name = con.execute("SELECT name FROM customers WHERE id = ?", (customer,)).fetchone()[0]
    one.append((name, cents))
print("in a loop:", queries, "queries")

queries = 0
two = con.execute("""SELECT c.name, o.cents FROM orders AS o
                     JOIN customers AS c ON c.id = o.customer ORDER BY o.id""").fetchall()
print("with JOIN:", queries, "query, same result:", one == two)
```

```text
in a loop: 501 queries
with JOIN: 1 query, same result: True
```

(`set_trace_callback` calls a function for every command that SQLite runs. It is good for finding such loops.) With the way through a network, each query takes perhaps 1 millisecond, so the loop needs half a second and the `JOIN` nearly nothing. If a `JOIN` does not fit, ask for all numbers at once with `= ANY(%s)`.

**Large results:** `fetchall()` gets everything into memory. There is something between one row and all of them: `cursor.fetchmany(1000)` gives the next 1,000 rows, and an empty list at the end. In PostgreSQL, however, a normal cursor has already fetched everything before the first row reaches you. Use a cursor on the server: `with con.cursor(name="big") as cur:`, and loop over `cur`.

If you hand out rows with a generator, whoever stops early should close it, or the transaction stays open: `with contextlib.closing(rows_of_march(con)) as rows:`.

**For loading very much,** `COPY` is the fastest way:

```python title="load.py"
import os
import time

import psycopg

rows = [(n, n % 500, 300) for n in range(20_000)]

with psycopg.connect(os.environ["DATABASE_URL"]) as con, con.cursor() as cur:
    cur.execute("CREATE TEMPORARY TABLE loaded (id integer, customer integer, cents integer)")
    start = time.perf_counter()
    for row in rows:
        cur.execute("INSERT INTO loaded VALUES (%s, %s, %s)", row)
    print(f"INSERT: {time.perf_counter() - start:.2f} s")
    start = time.perf_counter()
    with cur.copy("COPY loaded (id, customer, cents) FROM STDIN") as copy:
        for row in rows:
            copy.write_row(row)
    print(f"COPY:   {time.perf_counter() - start:.2f} s")
    print(cur.execute("SELECT count(*) FROM loaded").fetchone())
```

```text title="Example run"
INSERT: 1.68 s
COPY:   0.01 s
(40000,)
```

`COPY ... FROM STDIN` opens one long stream, and `write_row` puts a row into it. It is one single command, so it is all or nothing: one bad row, and none of them is there.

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

The hard part is not the tool. During a rollout, the **old and the new** version of your program run at the same time, and both must be able to work with the table. So never rename a column in one step, but in several. This is called *expand and contract*. The column `phone` becomes `mobile`:

```scene
title A new name without a pause
o server 0,0.3 "Old version" "reads phone"
n server 0,1.5 "New version" "reads mobile"
p db 100,0.3 "phone" "column"
m db 100,1.5 "mobile" "column"
step At the start, everybody writes and reads phone. | o>p "reads, writes" blue | hi o,p
step Expand: the new column is there, still empty. The old version does not mind. | o>p "reads, writes" blue | hi m
step The next version writes both and reads phone. Then the old values are copied. | o>p "reads, writes" blue ; o>m "writes" orange | hi o,m
step A newer version reads mobile, and still writes both. If it is bad, you can go back. | n>m "reads, writes" green ; n>p "writes" orange | hi n,m
step The last version knows only mobile. | n>m "reads, writes" green | hi n,m
step Contract: only now does the old column go. This cannot be taken back, so wait some days, and make a backup. | n>m "reads, writes" green | hi m
```

### And ORMs?

An **ORM** such as SQLAlchemy or the one in Django turns rows into objects, and writes the SQL for you. This saves much typing in large applications. It does not save you from understanding SQL: whoever does not know it, will not notice the N+1 problem. For tools, `sqlite3` or `psycopg` is enough.

You may also mix the two in one application: the ORM for ordinary work with single objects, and plain SQL for reports, for loading very much, and for special things such as locks. Every ORM has a way to send SQL over its own connection. Use it, so that both are in the same transaction.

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
from datetime import date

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
        between = (date.fromisoformat("2026-12-01") - date.fromisoformat("2026-11-24")).days
        for server, old, new in growth(con, "2026-11-24", "2026-12-01"):
            days = f"full in {(100 - new) / (new - old) * between:.0f} days" if new > old else ""
            print(f"{server:<6} {old:>3}% -> {new:>3}%  {days}")
```

```text
beans   41% ->  71%  full in 7 days
web1    12% ->  12%  
db1     60% ->  58%
```

**What does it teach?** Days in the form `2026-12-01` can be compared and sorted as text, which is the reason for this form. `web2` is missing in the comparison, since it is new: is this what Mira wants?

A `LEFT JOIN` brings it back, but only if you also move a condition. This is a famous trap. `WHERE old.day = ?` is checked **after** the join, and for `web2`, `old.day` is `NULL`, so the row is thrown out again. The condition belongs to the join:

```sql
SELECT new.server, old.used, new.used
FROM disk AS new LEFT JOIN disk AS old ON old.server = new.server AND old.day = ?
WHERE new.day = ?
ORDER BY new.used - old.used DESC, new.server
```

Now `web2` comes with `None` as its old value, and the output needs an `if old is None:`. And the last column is the first forecast of your life as an engineer: *beans* will be full in a week.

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
12. Add `mobile`. A version that writes both and reads `phone`. Copy old values in small batches. A version that reads `mobile`. A version that no longer writes `phone`. Delete `phone`. Each step can be rolled back, except the last one: the data is gone, and an older version would fail. So wait with it for some days, and make a backup before.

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
