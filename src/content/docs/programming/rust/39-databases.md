---
title: Databases
description: PostgreSQL from Rust with sqlx. Queries that are checked while compiling, pools, transactions, races between two buyers, migrations without a break, and tests with a real database.
sidebar:
  label: Databases
  order: 39
---

*Tested with Rust 1.100.1 (edition 2024), sqlx 0.9 and PostgreSQL 18. Time: about 110 minutes with the lab.*

```story
One croissant is left. At counter 1, Zoë presses "sell". At counter 2, Emil presses "sell", in the same second. Both screens say: "Thank you!"
Two guests hold out their hands. One croissant lies on the plate.
"But I have used a transaction", says Lena. "Both times!"
"A transaction", says Ada, "makes sure that all of it happens or none of it. Nobody has promised you that you are **alone**." She cuts the croissant in half. "Come, we'll look at what the two of them have seen."
```

```guess
? Your service has a pool of 10 connections to the database. Each request needs one for 20 milliseconds. How many requests per second are possible at most?
- 10
- 200
+ 500
! One connection does 50 requests per second (1,000 / 20). Ten do 500. If the query takes 200 milliseconds instead, only 50 are left. So when "the pool is too small", the cause is mostly a slow query.
```

## The basics first

### A database to play with

We use PostgreSQL. With Docker, one command is enough:

```bash
docker run --rm -d --name rust-pg -e POSTGRES_PASSWORD=beans -p 127.0.0.1:55432:5432 postgres:18 > container.txt
until docker exec rust-pg pg_isready -q -h 127.0.0.1; do sleep 0.2; done
echo ready
```

```text
ready
```

- `--rm`: the container disappears when it is stopped, with all its data. Right for playing.
- `-d`: in the background. `--name rust-pg`: so that we find it again.
- `-e POSTGRES_PASSWORD=beans`: sets the password. The user is called `postgres`.
- `-p 127.0.0.1:55432:5432`: port 5432 in the container can be reached here as 55432, only from this machine.
- `pg_isready` asks whether it already accepts guests. The second line waits until it does.

Now the project. `sqlx` is an async library for SQL. You write normal SQL, and it takes care of the rest:

```bash
cargo new shop -q
cd shop
cargo add sqlx --features runtime-tokio,postgres,macros,migrate -q
cargo add tokio --features full -q
cargo add anyhow -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
```

### Writing and reading

```rust title="src/main.rs"
use sqlx::PgPool;

#[derive(Debug, sqlx::FromRow)]
struct Item {
    id: i32,
    name: String,
    stock: i32,
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;

    sqlx::query("DROP TABLE IF EXISTS items").execute(&pool).await?;
    sqlx::query("CREATE TABLE items (id serial PRIMARY KEY, name text NOT NULL UNIQUE, stock int NOT NULL)")
        .execute(&pool)
        .await?;

    for (name, stock) in [("croissant", 1), ("cake", 5), ("bagel", 0)] {
        sqlx::query("INSERT INTO items (name, stock) VALUES ($1, $2)").bind(name).bind(stock).execute(&pool).await?;
    }

    let there: Vec<Item> =
        sqlx::query_as("SELECT id, name, stock FROM items WHERE stock > $1 ORDER BY name").bind(0).fetch_all(&pool).await?;
    for item in &there {
        println!("{} {}: {}", item.id, item.name, item.stock);
    }
    Ok(())
}
```

```bash
cargo run -q
```

```text
2 cake: 5
1 croissant: 1
```

- `PgPool` is a **pool**: a small group of open connections that are used again and again. Every query takes one and gives it back.
- `$1`, `$2` are places. `.bind(value)` fills them, in this order. The values travel **separately** from the SQL.
- `query` for commands, `query_as` for rows that become a struct. `#[derive(sqlx::FromRow)]` connects columns to fields by name.
- `execute`: no rows wanted. It tells you how many rows were changed.

| Call | Gives |
| --- | --- |
| `fetch_all` | A `Vec` with all rows |
| `fetch_optional` | `Option`: one row or none |
| `fetch_one` | One row. None is an error, `RowNotFound` |
| `fetch` | A stream, row by row, for very large results |

### Never glue SQL together

What if a guest types in this name: `x'; DROP TABLE items; --`?

With `.bind(...)`, nothing at all happens. It is simply a strange name that does not exist. But if you put texts together with `format!`, the name becomes a **command**. This is called *SQL injection*, and it has been one of the most frequent gaps for 25 years. `sqlx` makes it hard to do this by mistake:

```rust fails title="src/main.rs"
#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = sqlx::PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;
    let name = std::env::args().nth(1).unwrap_or_default();
    sqlx::query(&format!("SELECT * FROM items WHERE name = '{name}'")).fetch_all(&pool).await?;
    Ok(())
}
```

```bash
cargo check -q 2>&1 | head -n 14
```

```text title="Example run"
error[E0277]: dynamic SQL strings should be audited for possible injections
   --> src/main.rs:5:17
    |
  5 |     sqlx::query(&format!("SELECT * FROM items WHERE name = '{name}'")).fetch_all(&pool).await?;
    |     ----------- ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ dynamic SQL string
    |     |
    |     required by a bound introduced by this call
    |
    = help: the trait `SqlSafeStr` is not implemented for `&std::string::String`
    = note: prefer literal SQL strings with bind parameters or `QueryBuilder` to add dynamic data to a query.
            
            To bypass this error, manually audit for potential injection vulnerabilities and wrap with `AssertSqlSafe()`.
            For details, see the docs for `SqlSafeStr`.
```

`query` only accepts texts that were already fixed when the program was compiled (`&'static str`). For the rare case that you really must build SQL (a table name out of a fixed list, for example), there is `AssertSqlSafe(...)`. The name says who bears the responsibility: you.

:::tip[First visit?]
`PgPool`, `query_as`, `bind`, `fetch_all`: that is everyday life. Then read "A transaction" and the riddle of the last croissant, because this fault is in very many programs. Migrations come when your table has to change for the first time.
:::

## Why this matters

Flexcoin was a kind of bank for Bitcoin. In March 2014, somebody found out that a transfer between two accounts first looked at the balance, and changed it a moment later. They sent thousands of transfers at the same time. Each one saw the old balance, before the others had taken anything away. The accounts were overdrawn, 896 bitcoins were gone, and Flexcoin closed for ever.

It is the same fault as the croissant. In a shop, it costs a croissant.

## Objectives

After this page you can:

- read and write rows with types
- let the compiler check your SQL against the real database
- choose the size of a pool, and recognise when it is empty
- use a transaction, and know what it does **not** protect against
- sell the last croissant only once, in three different ways
- change tables while the program is running
- test against a real database

## Prerequisites

- [Tokio](/programming/rust/32-tokio/), [Data formats](/programming/rust/36-data-formats/), [Web services](/programming/rust/38-web-services/)
- A little SQL: `SELECT`, `INSERT`, `UPDATE`, `WHERE`. This page explains the rest
- Docker, for the examples

## Mental model

```scene
title A pool of connections
r list 0,0.8 "Requests" "hundreds"
p key 36,0.8 "Pool" "10 connections"
d server 73,0.8 "PostgreSQL" "one process each"
f disk 100,0.8 "Disk" ""
r -- p
p -- d
d -- f
step Each request borrows a connection, and gives it back afterwards. Opening a new one each time would cost several milliseconds. | r>p>d "query" blue | p
step All are lent out? Then the next one waits, by default for up to 30 seconds. | r>p "waiting" orange | r,p
step During a transaction, the connection belongs to one request alone, from BEGIN to COMMIT. | p>d "BEGIN" purple; p>d "COMMIT" purple | d
step Whoever holds a transaction and in between calls a slow service over HTTP keeps a connection occupied that others are waiting for. | p>p "doing nothing" red | p
```

## In depth

### SQL that the compiler checks

With `query!` (with an exclamation mark), `sqlx` connects to the database **during compiling**, and lets it check your SQL. For this, it needs the address in the variable `DATABASE_URL`:

```bash
echo 'DATABASE_URL=postgres://postgres:beans@127.0.0.1:55432/postgres' > .env
```

```rust fails title="src/main.rs"
use sqlx::PgPool;

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;
    let row = sqlx::query!("SELECT name, stok FROM items WHERE id = $1", 1).fetch_one(&pool).await?;
    println!("{}: {}", row.name, row.stock);
    Ok(())
}
```

```bash
cargo check -q 2>&1 | head -n 6
```

```text title="Example run"
error: error returned from database: column "stok" does not exist at line 3861
 --> src/main.rs:6:15
  |
6 |     let row = sqlx::query!("SELECT name, stok FROM items WHERE id = $1", 1).fetch_one(&pool).await?;
  |               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
```

A typing mistake in SQL, found by the compiler, without a single test. And if it is right:

```rust title="src/main.rs"
use sqlx::PgPool;

#[derive(Debug)]
struct Item {
    name: String,
    stock: i32,
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;

    let row = sqlx::query!("SELECT name, stock FROM items WHERE id = $1", 1).fetch_one(&pool).await?;
    println!("{}: {}", row.name, row.stock);

    let item = sqlx::query_as!(Item, "SELECT name, stock FROM items WHERE name = $1", "tea").fetch_optional(&pool).await?;
    println!("{}", item.map_or("no tea".to_string(), |i| format!("{}: {}", i.name, i.stock)));

    let sum = sqlx::query_scalar!("SELECT sum(stock) FROM items").fetch_one(&pool).await?;
    println!("{sum:?}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
croissant: 1
no tea
Some(6)
```

- `query!` makes a struct without a name for each query, with the right types.
- Can a column be `NULL`? Then it is an `Option`. `sum` over an empty table gives `NULL`, therefore `Some(6)`.
- In CI, there is no database while compiling. `cargo sqlx prepare` (from the tool `sqlx-cli`) stores the results of the check in the folder `.sqlx`, which goes into Git.

Which one should you take? `query!` for everything that is fixed. `query_as` with `.bind` if you do not want to have a database for compiling.

### A transaction: all or nothing

An order consists of two steps: reduce the stock, write down the sale. If the program dies in between, a croissant is missing, and nobody knows why.

```rust title="src/main.rs"
use anyhow::ensure;
use sqlx::PgPool;

async fn sell(pool: &PgPool, item: &str, count: i32) -> anyhow::Result<()> {
    let mut tx = pool.begin().await?;
    sqlx::query("INSERT INTO sales (item, count) VALUES ($1, $2)").bind(item).bind(count).execute(&mut *tx).await?;
    let changed = sqlx::query("UPDATE items SET stock = stock - $2 WHERE name = $1 AND stock >= $2")
        .bind(item)
        .bind(count)
        .execute(&mut *tx)
        .await?
        .rows_affected();
    ensure!(changed == 1, "not enough {item}");
    tx.commit().await?;
    Ok(())
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;
    sqlx::query("DROP TABLE IF EXISTS sales").execute(&pool).await?;
    sqlx::query("CREATE TABLE sales (id serial PRIMARY KEY, item text NOT NULL, count int NOT NULL)").execute(&pool).await?;

    for count in [3, 3] {
        match sell(&pool, "cake", count).await {
            Ok(()) => println!("{count} cakes sold"),
            Err(problem) => println!("{problem}"),
        }
    }
    let sales: i64 = sqlx::query_scalar("SELECT count(*) FROM sales").fetch_one(&pool).await?;
    let stock: i32 = sqlx::query_scalar("SELECT stock FROM items WHERE name = 'cake'").fetch_one(&pool).await?;
    println!("{sales} sale written down, {stock} cakes left");
    Ok(())
}
```

```bash
cargo run -q
```

```text
3 cakes sold
not enough cake
1 sale written down, 2 cakes left
```

The second sale has already written its row into `sales`, and then failed. The row is **gone again**. Why? `ensure!` leaves the function, `tx` is dropped, and `Drop` rolls everything back (*rollback*). Forgetting is impossible: only what reaches `commit` counts. It is the same pattern as with the lock.

`&mut *tx` looks strange. A `Transaction` is not a connection, but it can be used like one (`Deref`, from [Trait objects and conversions](/programming/rust/18-trait-objects/)). `*tx` is the connection, `&mut` borrows it for this one query.

### The last croissant

Now to the riddle. This is how Lena wrote it:

```rust title="src/main.rs"
use sqlx::PgPool;
use std::time::Duration;

/// Looks first, then writes. In a transaction!
async fn sell_wrong(pool: &PgPool) -> Result<bool, sqlx::Error> {
    let mut tx = pool.begin().await?;
    let stock: i32 = sqlx::query_scalar("SELECT stock FROM items WHERE name = 'croissant'").fetch_one(&mut *tx).await?;
    if stock < 1 {
        return Ok(false);
    }
    tokio::time::sleep(Duration::from_millis(20)).await; // a little calculating
    sqlx::query("UPDATE items SET stock = $1 WHERE name = 'croissant'").bind(stock - 1).execute(&mut *tx).await?;
    tx.commit().await?;
    Ok(true)
}

/// Way 1: the condition stands in the UPDATE itself.
async fn sell_in_one_step(pool: &PgPool) -> Result<bool, sqlx::Error> {
    let done = sqlx::query("UPDATE items SET stock = stock - 1 WHERE name = 'croissant' AND stock >= 1").execute(pool).await?;
    Ok(done.rows_affected() == 1)
}

/// Way 2: lock the row while looking.
async fn sell_with_lock(pool: &PgPool) -> Result<bool, sqlx::Error> {
    let mut tx = pool.begin().await?;
    let stock: i32 =
        sqlx::query_scalar("SELECT stock FROM items WHERE name = 'croissant' FOR UPDATE").fetch_one(&mut *tx).await?;
    if stock < 1 {
        return Ok(false);
    }
    sqlx::query("UPDATE items SET stock = $1 WHERE name = 'croissant'").bind(stock - 1).execute(&mut *tx).await?;
    tx.commit().await?;
    Ok(true)
}

async fn put_one_back(pool: &PgPool) -> Result<(), sqlx::Error> {
    sqlx::query("UPDATE items SET stock = 1 WHERE name = 'croissant'").execute(pool).await.map(|_| ())
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;

    put_one_back(&pool).await?;
    let (zoe, emil) = tokio::try_join!(sell_wrong(&pool), sell_wrong(&pool))?;
    println!("look, then write: Zoë {zoe}, Emil {emil}");

    put_one_back(&pool).await?;
    let (zoe, emil) = tokio::try_join!(sell_in_one_step(&pool), sell_in_one_step(&pool))?;
    println!("in one step:      sold {}", u8::from(zoe) + u8::from(emil));

    put_one_back(&pool).await?;
    let (zoe, emil) = tokio::try_join!(sell_with_lock(&pool), sell_with_lock(&pool))?;
    println!("FOR UPDATE:       sold {}", u8::from(zoe) + u8::from(emil));
    Ok(())
}
```

```bash
cargo run -q
```

```text
look, then write: Zoë true, Emil true
in one step:      sold 1
FOR UPDATE:       sold 1
```

```scene
title What both have seen
z person 0,0 "Zoë" ""
e person 0,1.6 "Emil" ""
d db 80,0.8 "items" "croissant: 1"
z -- d
e -- d
step Zoë's transaction reads the stock: 1. | d>z "1" green | z
step Emil's transaction also reads: 1. Zoë has not written anything yet. | d>e "1" green | e
step Zoë writes 1 - 1 = 0, and commits. | z>d "0" blue | d
step Emil still has his 1 from before. He writes 1 - 1 = 0, and commits. | e>d "0" red | d
step Two sold, and the stock is 0. Not even minus 1, so nobody will notice it. | d>d "?" red | d
```

It is "check and act" from [Shared state](/programming/rust/29-shared-state/), only that now the two sides are two connections. Rust can't help you here: the data are outside of the program.

By default, PostgreSQL works with the level **read committed**: each query sees what others have finished **up to then**. It does not stop two of them from looking at the same thing. The ways out:

| Way | When |
| --- | --- |
| **1. All in one `UPDATE`** with a condition, then look at `rows_affected()` | Whenever possible. Simple and quick |
| **2. `SELECT ... FOR UPDATE`** locks the row until the end of the transaction | When there is something to calculate in between |
| **3. The level `SERIALIZABLE`:** the database behaves as if all went one after the other. If that does not work out, one of them gets an error (code `40001`) and must **start again from the beginning** | For complicated rules over several rows |
| **In addition: a rule in the table**, `CHECK (stock >= 0)`, `UNIQUE (table, hour)` | Always. The last line of defence, which no program can forget |

And `FOR UPDATE` can also form deadlocks if two transactions lock the same rows in a different order. PostgreSQL notices it after one second and stops one of them (code `40P01`). The remedy is the same as with locks: always in the same order.

### Recognising errors of the database

"This name exists already" is not a fault, but a normal answer. So make a type of your own out of it:

```rust title="src/main.rs"
use sqlx::PgPool;

#[derive(Debug)]
enum AddError {
    ExistsAlready,
    Other(sqlx::Error),
}

impl From<sqlx::Error> for AddError {
    fn from(problem: sqlx::Error) -> Self {
        match &problem {
            sqlx::Error::Database(e) if e.is_unique_violation() => AddError::ExistsAlready,
            _ => AddError::Other(problem),
        }
    }
}

async fn add(pool: &PgPool, name: &str) -> Result<i32, AddError> {
    let id = sqlx::query_scalar("INSERT INTO items (name, stock) VALUES ($1, 0) RETURNING id").bind(name).fetch_one(pool).await?;
    Ok(id)
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;
    sqlx::query("DELETE FROM items WHERE name = 'muffin'").execute(&pool).await?;
    for _ in 0..2 {
        match add(&pool, "muffin").await {
            Ok(id) => println!("added, id is positive: {}", id > 0),
            Err(AddError::ExistsAlready) => println!("exists already"),
            Err(AddError::Other(problem)) => return Err(problem),
        }
    }
    Ok(())
}
```

```bash
cargo run -q
```

```text
added, id is positive: true
exists already
```

`RETURNING id` gives back the number that the database has assigned, without a second query.

Do **not** ask first "does it exist?" and then insert. Two at the same time would both hear "no". Just insert, and treat the refusal. Or, if you do not care: `INSERT ... ON CONFLICT (name) DO NOTHING`.

### The pool

```rust title="src/main.rs"
use sqlx::postgres::{PgConnectOptions, PgPoolOptions};
use std::time::{Duration, Instant};

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let options: PgConnectOptions = "postgres://postgres:beans@127.0.0.1:55432/postgres".parse()?;
    let pool = PgPoolOptions::new()
        .max_connections(2)
        .acquire_timeout(Duration::from_millis(300))
        .connect_with(options.application_name("shop").options([("statement_timeout", "5s")]))
        .await?;

    let start = Instant::now();
    let query = || sqlx::query("SELECT pg_sleep(0.1)").execute(&pool);
    tokio::try_join!(query(), query(), query(), query())?;
    println!("4 queries of 100 ms, 2 connections: about {} ms", start.elapsed().as_millis() / 50 * 50);

    let _first = pool.begin().await?;
    let _second = pool.begin().await?;
    println!("a third one: {}", pool.begin().await.err().expect("none is free"));
    Ok(())
}
```

```bash
cargo run -q
```

```text title="Example run"
4 queries of 100 ms, 2 connections: about 250 ms
a third one: pool timed out while waiting for an open connection
```

- **How large?** Small! A database with 8 cores works best with about 20 to 30 busy connections **altogether**. If you have 6 servers with a pool of 50 each, these are 300, and PostgreSQL allows 100 by default.
- `acquire_timeout`: how long to wait for a free one. The default of 30 seconds is much too long for a web service. Better a quick 503.
- `statement_timeout`: the database itself stops a query that takes too long. Set it always. If your guest leaves and the future is dropped, the query may otherwise run on inside the database.
- `application_name` stands in PostgreSQL's list of connections (`pg_stat_activity`), so that you can see who is there.

:::caution[The classic deadlock of a pool]
A function holds a transaction (connection 1) and in it calls another one that takes `&pool` and fetches connection 2. With 10 such requests at the same time and a pool of 10, all of them have their first one and wait for their second one. Nothing moves any more. So hand the transaction **on**, as `&mut PgConnection`, and never take a second connection inside.
:::

### Many rows

Inserting 10,000 rows with 10,000 commands means 10,000 journeys there and back. One command with lists:

```rust title="src/main.rs"
use sqlx::PgPool;
use std::time::Instant;

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;
    let names: Vec<String> = (0..2_000).map(|i| format!("item {i}")).collect();
    let counts: Vec<i32> = (0..2_000).collect();

    let start = Instant::now();
    for (name, count) in names.iter().zip(&counts) {
        sqlx::query("INSERT INTO sales (item, count) VALUES ($1, $2)").bind(name).bind(count).execute(&pool).await?;
    }
    println!("one by one: {} ms", start.elapsed().as_millis());

    let start = Instant::now();
    sqlx::query("INSERT INTO sales (item, count) SELECT * FROM unnest($1::text[], $2::int[])")
        .bind(&names)
        .bind(&counts)
        .execute(&pool)
        .await?;
    println!("in one go:  {} ms", start.elapsed().as_millis());
    Ok(())
}
```

```bash
cargo run -q --release
```

```text title="Example run"
one by one: 1623 ms
in one go:  10 ms
```

`unnest` makes rows out of lists. The first way also waits for the disk after **each** row, because each command is a small transaction of its own.

The same trap when reading is called **N+1**: one query for 100 orders, and then one for the customer of each order. These are 101 queries. Take a `JOIN`, or `WHERE id = ANY($1)` with a list.

### Changing tables: migrations

The structure of the database belongs into Git, as numbered steps:

```bash
mkdir -p migrations
cat > migrations/0001_drinks.sql << 'END'
CREATE TABLE drinks (
    id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  text NOT NULL UNIQUE,
    cents int  NOT NULL CHECK (cents > 0)
);
END
cat > migrations/0002_drinks_active.sql << 'END'
ALTER TABLE drinks ADD COLUMN active boolean NOT NULL DEFAULT true;
END
```

```rust title="src/main.rs"
use sqlx::PgPool;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;
    sqlx::migrate!().run(&pool).await?;
    sqlx::migrate!().run(&pool).await?;
    let steps: Vec<(i64, String)> =
        sqlx::query_as("SELECT version, description FROM _sqlx_migrations ORDER BY version").fetch_all(&pool).await?;
    println!("{steps:?}");
    let bad = sqlx::query("INSERT INTO drinks (name, cents) VALUES ('Water', 0)").execute(&pool).await;
    println!("{}", bad.unwrap_err());
    Ok(())
}
```

```bash
cargo run -q
```

```text
[(1, "drinks"), (2, "drinks active")]
error returned from database: new row for relation "drinks" violates check constraint "drinks_cents_check" at line 2092
```

- `migrate!()` puts the files of the folder `migrations` **into the program**, and runs those that are still missing. A table called `_sqlx_migrations` remembers which ones are done. The second call does nothing.
- The last line comes from the rule `CHECK (cents > 0)` in the table. (The number after "line" is a place in the source code of PostgreSQL, not in your file.)
- Never change a file that has already run somewhere. `sqlx` compares checksums, and refuses. Write a new step.

And in operation? During a release, the old and the new program run **at the same time** for a while. So every step must fit both. Renaming a column takes four releases, not one:

```boxes
title Renaming "cents" to "price_cents" without a break
row Release 1
seg add new column | old and new exist | blue
row Release 2
seg write both, read old | copy old rows in small portions | green
row Release 3
seg read new | still write both | orange
row Release 4
seg drop the old one | nobody uses it any more | red
```

This is called **expand and contract**. In addition, set `lock_timeout` for migrations: an `ALTER TABLE` that waits for a long query makes everybody behind it wait, too.

### Testing with a real database

Do not imitate the database. Its rules are part of your logic. `#[sqlx::test]` gives **each test a fresh database of its own**, with all migrations:

```rust title="src/lib.rs"
use sqlx::PgPool;

pub async fn add_drink(pool: &PgPool, name: &str, cents: i32) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO drinks (name, cents) VALUES ($1, $2)").bind(name).bind(cents).execute(pool).await.map(|_| ())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[sqlx::test]
    async fn drinks_have_a_price(pool: PgPool) {
        assert!(add_drink(&pool, "Tea", 280).await.is_ok());
        assert!(add_drink(&pool, "Water", 0).await.is_err());
    }

    #[sqlx::test]
    async fn names_are_unique(pool: PgPool) {
        assert!(add_drink(&pool, "Tea", 280).await.is_ok());
        assert!(add_drink(&pool, "Tea", 300).await.is_err());
    }
}
```

```bash
export DATABASE_URL=postgres://postgres:beans@127.0.0.1:55432/postgres
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.41s
```

Both tests add "Tea" and do not disturb each other.

## Worked example

From [Web services](/programming/rust/38-web-services/), one thing is still open: the idempotency key must live as long as the order. What do we need?

1. **Who guarantees "only once"?** Not our program, but the table: `UNIQUE` on the key.
2. **In which order?** First the key with the order. If that is refused, the order exists already: read it and give it back.
3. **Everything in one transaction.** If the stock is not enough, the key must disappear too. Otherwise a later try with this key would hear "done already".

```rust title="src/main.rs"
use sqlx::PgPool;

#[derive(Debug, PartialEq)]
enum Outcome {
    New(i32),
    Known(i32),
    SoldOut,
}

async fn order(pool: &PgPool, key: &str, item: &str) -> Result<Outcome, sqlx::Error> {
    let mut tx = pool.begin().await?;
    let id: Option<i32> = sqlx::query_scalar(
        "INSERT INTO orders (key, item) VALUES ($1, $2) ON CONFLICT (key) DO NOTHING RETURNING id",
    )
    .bind(key)
    .bind(item)
    .fetch_optional(&mut *tx)
    .await?;
    let Some(id) = id else {
        let old = sqlx::query_scalar("SELECT id FROM orders WHERE key = $1").bind(key).fetch_one(&mut *tx).await?;
        return Ok(Outcome::Known(old));
    };
    let changed = sqlx::query("UPDATE items SET stock = stock - 1 WHERE name = $1 AND stock >= 1")
        .bind(item)
        .execute(&mut *tx)
        .await?
        .rows_affected();
    if changed == 0 {
        return Ok(Outcome::SoldOut); // tx is dropped: the row with the key disappears again
    }
    tx.commit().await?;
    Ok(Outcome::New(id))
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let pool = PgPool::connect("postgres://postgres:beans@127.0.0.1:55432/postgres").await?;
    sqlx::query("DROP TABLE IF EXISTS orders").execute(&pool).await?;
    sqlx::query("CREATE TABLE orders (id serial PRIMARY KEY, key text NOT NULL UNIQUE, item text NOT NULL)").execute(&pool).await?;
    sqlx::query("UPDATE items SET stock = 1 WHERE name = 'croissant'").execute(&pool).await?;

    let same_key = futures(&pool, ["a", "a", "a", "a"]).await?;
    println!("new: {}", same_key.iter().filter(|o| matches!(o, Outcome::New(_))).count());
    println!("known: {}", same_key.iter().filter(|o| matches!(o, Outcome::Known(_))).count());
    println!("{:?}", order(&pool, "b", "croissant").await?);
    println!("{:?}", order(&pool, "a", "croissant").await?);
    Ok(())
}

/// Four orders at the same time.
async fn futures(pool: &PgPool, keys: [&str; 4]) -> Result<[Outcome; 4], sqlx::Error> {
    let [a, b, c, d] = keys.map(|key| order(pool, key, "croissant"));
    let (a, b, c, d) = tokio::try_join!(a, b, c, d)?;
    Ok([a, b, c, d])
}
```

```bash
cargo run -q
cd ..
docker stop rust-pg > container.txt
```

```text
new: 1
known: 3
SoldOut
Known(1)
```

And if two with the same key come at the same moment? The second `INSERT` **waits** until the first transaction is finished. Only then does the database know whether there is a conflict. You did not have to write a single lock.

**What you should remember:** Let the database guarantee what must always hold: `UNIQUE`, `CHECK`, and conditions in the `UPDATE`. Your program only asks how it turned out.

## Demo lab

1. `./39-databases/setup.sh`, then `cd ~/rust-labs/39-databases`. `TASK.md` has the command that starts the database.
2. You build the heart of a small bank for coffee points: `open`, `balance`, `transfer`, `history`. Nobody may go below zero, not even when 100 transfers run at the same time. A repeated transfer with the same key counts only once. And the sum of all points never changes.
3. The tests use `#[sqlx::test]`: a database of its own for each one.
4. `cargo test`, then compare with the solution, then `./39-databases/teardown.sh`, and stop the database.

## Exercises

**Recall**

1. What does `.bind(value)` protect you against?
2. What happens if a `Transaction` is dropped without `commit`?
3. What is the difference between `fetch_one` and `fetch_optional`?

**Apply**

4. Write a query that gives the three items with the smallest stock, as `Vec<(String, i32)>`.
5. Reduce the points of customer 7 by 50, but only if they have enough. How do you find out whether it has worked?
6. Read the names for the numbers 3, 8 and 9 with a single query.

**Troubleshoot**

7. `pool timed out while waiting for an open connection`. Name three possible causes.
8. After a release, all queries hang for a minute. In the migration stands `ALTER TABLE orders ADD COLUMN ...`. What has happened?
9. Under load, now and then: `could not serialize access due to concurrent update` (40001). Is this a fault?

**Design**

10. How large do you make the pool for 5 servers and a database with 8 cores?
11. An order must be saved **and** a message sent to the kitchen. Why is this difficult, and what do you do?
12. When SQLite, when PostgreSQL?

<details>
<summary>Solutions</summary>

1. SQL injection: the value never becomes part of the command.
2. It is rolled back. Everything is as before `begin`.
3. If there is no row, `fetch_one` gives the error `RowNotFound`, `fetch_optional` gives `None`.
4. `sqlx::query_as("SELECT name, stock FROM items ORDER BY stock LIMIT 3").fetch_all(&pool).await?` with the type `Vec<(String, i32)>`. Tuples work, too.
5. `UPDATE customers SET points = points - 50 WHERE id = 7 AND points >= 50`, then `rows_affected() == 1`.
6. `SELECT name FROM items WHERE id = ANY($1)` with `.bind(vec![3, 8, 9])`.
7. A slow query holds connections for too long. A transaction stays open while something else is being waited for (an HTTP call). A function takes a second connection while it holds one. Also: the pool really is too small.
8. `ALTER TABLE` needs the table for itself for a moment. It waited for a long query, and everybody else queued up behind it. With `SET lock_timeout = '2s'`, it gives up and tries again later.
9. No, it belongs to the levels `REPEATABLE READ` and `SERIALIZABLE`. The program must start the whole transaction again.
10. Altogether about 20 to 30, so 5 each, 6 at most. Then measure.
11. Two systems, no common transaction. After the commit, the program can die before the message is sent. Solution: write the message into a table in the same transaction (*outbox*), and a separate worker sends it. See the page about message queues.
12. SQLite: one program on one machine, no server, a file. PostgreSQL: several programs or machines, much writing at the same time.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./39-databases/break.sh`, then `~/rust-labs/39-databases-broken`. It needs the database from the lab.

**The message:** "Every now and then, the whole points service stands still for a second, and then one transfer fails with a strange error. Also, somebody has minus 40 points."

<details>
<summary>Solution</summary>

1. The strange error is `deadlock detected` (40P01). `cargo test` shows it in `there_and_back`: Ada sends to Ben, while Ben sends to Ada.
2. Each transfer locks first the sender, then the receiver. Transfer 1 holds Ada and wants Ben. Transfer 2 holds Ben and wants Ada. A circle, as in [Shared state](/programming/rust/29-shared-state/).
3. Repair: always lock in the same order, for example by the smaller number: `SELECT ... WHERE id = ANY($1) ORDER BY id FOR UPDATE`.
4. The minus: the balance is read **without** `FOR UPDATE`, checked in Rust, and reduced afterwards. Two at the same time both see 60 points. With the lock from step 3, this is repaired, too. In addition, `CHECK (points >= 0)` is missing in the table. It would have made an error out of a wrong number.
5. Lesson: lock everything that you decide on, in a fixed order, before you look. And write the most important rule into the table.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Two transactions read the stock 1 at the same time, and both write 0. What prevents this?
- The transaction itself
+ The condition in the UPDATE, or a lock with FOR UPDATE
- A larger pool
! All or nothing does not mean alone.

? How does a value get safely into a query?
- With format!
+ With .bind(value) and $1
- With quotation marks around it
! The value travels separately and never becomes a command.

? A function with an open Transaction leaves with ?. What happens to the changes?
+ They are rolled back
- They are saved
- They stay open until the next restart
! Drop does the rollback. Only commit makes them valid.

? Which words lock the rows that you read in a SELECT?
= FOR UPDATE
! They stay locked until the end of the transaction.

? How many connections should a service open?
- As many as possible
- One per request
+ A few. The database works best with little more than its number of cores
! Waiting in the pool is cheaper than crowding in the database.

? What does query! do that query does not?
- It is faster at run time
+ It has the SQL checked by the database during compiling
- It protects against injection
! Both protect against injection. query! also finds typing mistakes and wrong types.

? Which rule in the table makes sure that a key exists only once?
= UNIQUE | PRIMARY KEY
! It also holds when two programs insert at the same moment.

? You want to rename a column without a break. What comes first?
- Rename it at night
+ Add the new column beside the old one
- Stop all servers
! During a release, old and new programs run at the same time.

? What is an N+1 problem?
+ One query for a list, and then one more for each entry
- A pool with one connection too many
- A counter that starts at 1
! 100 orders become 101 queries.

? What does the error 40001 in SERIALIZABLE mean for your program?
- The data are damaged
- The query has a typing mistake
+ Run the whole transaction again from the beginning
! It is part of the agreement of this level.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Look, then write | Sold twice | A condition in the `UPDATE`, `FOR UPDATE` |
| "Does it exist?" before the `INSERT` | Both hear no | `UNIQUE` and treat the refusal |
| An HTTP call within a transaction | Connections are occupied, locks are held for long | First collect everything, then a short transaction |
| A second connection inside a transaction | The pool blocks itself | Hand `&mut PgConnection` on |
| A huge pool | The database suffocates | Small, with a short `acquire_timeout` |
| Money as `float` | Cents are missing | `int` in cents, or `numeric` |

## In production

- Measure: duration of the queries, the time waiting for a connection, the number of busy ones (`pool.size()`, `pool.num_idle()`).
- `EXPLAIN (ANALYZE, BUFFERS)` in front of a slow query shows what the database really does. Mostly an index is missing.
- Let the service log in as a user that may do only what it needs. Migrations are run by another one.
- Behind a separate pool such as PgBouncer in transaction mode, prepared statements can cause trouble. Then `statement_cache_capacity(0)`, or a new version of PgBouncer (from 1.21).
- A backup that has never been restored is a hope, not a backup.

## The same idea in other languages

| | Rust (sqlx) | Python | Go |
| --- | --- | --- | --- |
| Checked SQL | `query!` while compiling | No | No, but `sqlc` makes code out of SQL |
| Forgotten rollback | `Drop` does it | `with conn.transaction()` | `defer tx.Rollback()` |
| Pool | `PgPool` | `psycopg_pool` | Built into `sql.DB` |
| Two buyers, one croissant | **The same fault** | **The same fault** | **The same fault** |

The last line is the most important one. See also [Databases in Python](/programming/python/27-databases/) and [in Go](/programming/go/32-databases/). If you prefer Rust code to SQL, there are `diesel` and `sea-orm`.

## Oral questions

1. Explain with times on a line how two transactions sell the last croissant twice. (See [The last croissant](#the-last-croissant).)
2. Which three ways are there against it, and when do you take which? ([The last croissant](#the-last-croissant))
3. How do you size a pool, and how can it block itself? ([The pool](#the-pool))
4. How do you change a table while the service is running? ([Changing tables](#changing-tables-migrations))
5. How does the database help with idempotency keys? ([Worked example](#worked-example))

## Cheat sheet

```rust norun
let pool = PgPoolOptions::new().max_connections(5).acquire_timeout(secs(2)).connect(url).await?;

sqlx::query("UPDATE t SET a = $1 WHERE id = $2").bind(a).bind(id).execute(&pool).await?.rows_affected()
sqlx::query_as::<_, Item>("SELECT ...").fetch_all(&pool)      // FromRow, or a tuple
sqlx::query_scalar("SELECT count(*) FROM t").fetch_one(&pool)
sqlx::query_as!(Item, "SELECT ... WHERE id = $1", id)         // checked while compiling

let mut tx = pool.begin().await?;                             // drop = rollback
sqlx::query("...").execute(&mut *tx).await?;
tx.commit().await?;

sqlx::Error::RowNotFound     e.is_unique_violation()     e.code()
sqlx::migrate!().run(&pool).await?;
#[sqlx::test] async fn t(pool: PgPool) { .. }                 // DATABASE_URL
```

## Primary sources

- [sqlx](https://docs.rs/sqlx) and its [list of changes](https://github.com/launchbadge/sqlx/blob/main/CHANGELOG.md)
- [PostgreSQL: transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html) and [explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html)
- [Use The Index, Luke](https://use-the-index-luke.com/): how indexes work
- [OWASP: SQL injection](https://owasp.org/www-community/attacks/SQL_Injection)
- [Kyle Kingsbury: Jepsen, consistency models](https://jepsen.io/consistency/models)

```next
win The last croissant is sold exactly once, even if ten hands reach for it. And the database keeps watch, not your attention.
hook On Monday, the service is "somehow slow". Three services, one database, 40 log lines per second. Somewhere in there are 900 milliseconds. How do you find them without guessing?
/programming/rust/40-observability/ | Logs, metrics and traces
```
