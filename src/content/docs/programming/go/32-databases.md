---
title: Databases
description: Ask, store and change with database/sql. The connection pool, transactions, the last cake for two guests, NULL, migrations and errors.
sidebar:
  label: Databases
  order: 32
---

*Tested with Go 1.27.5, SQLite (modernc.org/sqlite 1.64), pgx 5.13 and PostgreSQL 16 on Linux (x86-64). Time: about 120 minutes with the exercises.*

```story
One carrot cake is left. In the harbour, Þórdís presses "Buy". In the same second, a man at the airport does it too. Both get a mail: "Your cake is ready for you."
The program had checked it properly: is there one left? Yes. Then sell it. It did that for both, at the same time. Between the look into the display and the taking out, there were 4 milliseconds.
At the counter, two people are now standing in front of one cake. Lena cuts it in half. That works with cakes. With seats in an aeroplane, it doesn't.
```

```guess
? Your program asks first ("how many are left?") and then sells ("one less"). Both in one transaction. Is that enough against selling twice?
- Yes, that's what transactions are for
+ No, not with the normal settings of PostgreSQL
- Yes, if the program runs on only one computer
! A transaction promises "all or nothing". It does not promise by itself that nobody else reads the same number in the meantime. You will sell the cake twice on this page, **with** a transaction, and then learn three ways to prevent it.
```

## The basics first

You need no server for the start. **SQLite** is a database in a file, and there is a driver written entirely in Go:

```bash
mkdir -p ~/code/shopdb && cd ~/code/shopdb
go mod init example.com/shopdb
mkdir first
cat > first/main.go <<'END'
package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"log"

	_ "modernc.org/sqlite" // registers the driver "sqlite"
)

func main() {
	ctx := context.Background()
	db, err := sql.Open("sqlite", "file:shop.db")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()

	_, err = db.ExecContext(ctx, `CREATE TABLE IF NOT EXISTS cakes (
		name  TEXT PRIMARY KEY,
		cents INTEGER NOT NULL,
		left_ INTEGER NOT NULL CHECK (left_ >= 0)
	)`)
	if err != nil {
		log.Fatal(err)
	}

	res, err := db.ExecContext(ctx,
		`INSERT INTO cakes (name, cents, left_) VALUES (?, ?, ?), (?, ?, ?)`,
		"carrot", 520, 1, "cheese", 580, 7)
	if err != nil {
		log.Fatal(err)
	}
	n, _ := res.RowsAffected()
	fmt.Println("new rows:", n)

	var cents int
	err = db.QueryRowContext(ctx, `SELECT cents FROM cakes WHERE name = ?`, "carrot").Scan(&cents)
	fmt.Println("carrot:", cents, err)

	err = db.QueryRowContext(ctx, `SELECT cents FROM cakes WHERE name = ?`, "moon").Scan(&cents)
	fmt.Println("moon:", errors.Is(err, sql.ErrNoRows))

	rows, err := db.QueryContext(ctx, `SELECT name, left_ FROM cakes ORDER BY name`)
	if err != nil {
		log.Fatal(err)
	}
	defer rows.Close()
	for rows.Next() {
		var name string
		var left int
		if err := rows.Scan(&name, &left); err != nil {
			log.Fatal(err)
		}
		fmt.Println(name, left)
	}
	if err := rows.Err(); err != nil {
		log.Fatal(err)
	}
}
END
go mod tidy 2>/dev/null; rm -f shop.db; go run ./first
```

```text
go: creating new go.mod: module example.com/shopdb
new rows: 2
carrot: 520 <nil>
moon: true
carrot 1
cheese 7
```

Three calls, that's almost everything:

| Call | For | Gives |
| --- | --- | --- |
| `ExecContext` | change something | how many rows were affected |
| `QueryRowContext(...).Scan(&a, &b)` | exactly one row | `sql.ErrNoRows` if there is none (in a log: `sql: no rows in result set`) |
| `QueryContext` | many rows | `rows`, with a loop |

- **`database/sql`** is the common interface. The **driver** speaks with the real database. It is imported with `_`, because you only need it to register itself.
- **`?`** are placeholders. The values travel separately from the command. PostgreSQL writes them `$1`, `$2`.
- **The loop has three duties:** `defer rows.Close()`, check `Scan`, and after the loop `rows.Err()`.

```scene
title sql.DB is not a connection
g run 0,0 "goroutine 1" ""
h run 0,0.8 "goroutine 2" ""
i run 0,1.6 "goroutine 3" "waits"
p box 45,0.8 "sql.DB" "pool: at most 2"
d db 100,0.8 "database" ""
step sql.Open opens nothing yet. sql.DB is a box for connections. | p>d "" gray | hi p
step Each question takes a connection out of the box and puts it back afterwards. | g>p "query" blue; h>p "query" green; p>d "2 connections" blue | hi p
step All are taken? Then the next one waits, until one comes back. | i>p "wait" orange | hi i
```

:::tip[First visit?]
The basics and [the last cake](#two-guests-one-cake) are the heart. The settings of the pool become important as soon as a real service runs on it.
:::

## Why this matters

Nearly every service that means something has a database behind it. And nearly every bad outage has to do with it: too many connections, forgotten `rows.Close`, a transaction that stays open, a change of a table that blocks everything for ten minutes. Behind the function calls of this page are the most common incident reports of our profession.

## Objectives

After this page you can:

- ask and change with `database/sql`, safely against injection
- set the pool so that it fits to your service and to the database
- use transactions correctly and prevent selling twice in three ways
- deal with `NULL` and with errors of the database
- change tables without a break
- test code that uses a database

## Prerequisites

- [Errors](/programming/go/11-errors/), [Context](/programming/go/23-context/)
- [HTTP servers](/programming/go/30-http-servers/)
- A little SQL: `SELECT` reads rows, `INSERT` adds, `UPDATE` changes, `WHERE` chooses. The rarer words on this page:

  | Word | Meaning |
  | --- | --- |
  | `PRIMARY KEY` | the column that names each row, never twice the same |
  | `UNIQUE` | no value may stand in this column twice |
  | `REFERENCES stock(thing)` | the value must exist in the other table |
  | `CHECK (in_stock >= 0)` | the table refuses anything else |
  | `RETURNING id` | give me back values of the row that was just written |
  | `ON CONFLICT (key) DO NOTHING` | if the row is there already, leave it |
  | `ON CONFLICT ... DO UPDATE SET x = excluded.x` | if it is there already, change it. `excluded` is the row that you wanted to insert |
  | `TRUNCATE` | empty the whole table |

## Mental model

```mermaid
flowchart LR
  H["handler"] --> S["your type Store: only here is SQL"]
  S --> D["sql.DB: pool"]
  D --> C1["connection"]
  D --> C2["connection"]
  C1 --> P["PostgreSQL: one process per connection"]
  C2 --> P
```

Two things to keep in mind. **One: `*sql.DB` lives as long as the program.** Open it once in `main`, hand it on, never open it per request. **Two: a connection is expensive** for the database. PostgreSQL starts a process of its own for each one, and by default there are 100 in total, for all services together.

## In depth

### Never glue values into SQL

```bash
cd ~/code/shopdb && mkdir -p inject
cat > inject/main.go <<'END'
package main

import (
	"context"
	"database/sql"
	"fmt"
	"log"

	_ "modernc.org/sqlite"
)

func count(db *sql.DB, query string, args ...any) (n int) {
	if err := db.QueryRowContext(context.Background(), query, args...).Scan(&n); err != nil {
		log.Fatal(err)
	}
	return n
}

func main() {
	db, err := sql.Open("sqlite", "file:shop.db")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()

	fromGuest := "x' OR '1'='1"
	fmt.Println("glued:      ", count(db, "SELECT count(*) FROM cakes WHERE name = '"+fromGuest+"'"))
	fmt.Println("placeholder:", count(db, "SELECT count(*) FROM cakes WHERE name = ?", fromGuest))
}
END
go run ./inject
```

```text
glued:       2
placeholder: 0
```

In the first line, the guest has rewritten your question: "or 1 = 1" is always true. With this, one can log in without a password or read foreign orders. With a placeholder, the text remains a text.

**Placeholders are only for values.** Names of tables and columns can't be given that way. If a guest may choose the sorting, translate through a list of allowed names: `map[string]string{"price": "cents", "name": "name"}`.

### `NULL`: nothing is not zero

A column without `NOT NULL` can be empty. `Scan` into an `int` then fails: `converting NULL to int is unsupported`.

```bash
cd ~/code/shopdb && mkdir -p null
cat > null/main.go <<'END'
package main

import (
	"database/sql"
	"fmt"
	"log"

	_ "modernc.org/sqlite"
)

func main() {
	db, err := sql.Open("sqlite", ":memory:")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(1) // each connection to :memory: would get its own database

	row := func() *sql.Row { return db.QueryRow(`SELECT 1290, NULL`) }

	var cents, tip int
	fmt.Println(row().Scan(&cents, &tip))

	var safe sql.Null[int]
	fmt.Println(row().Scan(&cents, &safe), safe.Valid, safe.V)

	var ptr *int
	fmt.Println(row().Scan(&cents, &ptr), ptr == nil)
}
END
go run ./null
```

```text
sql: Scan error on column index 1, name "NULL": converting NULL to int is unsupported
<nil> false 0
<nil> true
```

`sql.Null[T]` or a pointer, both work. Better still: don't allow `NULL` where it has no meaning of its own. `NOT NULL` in the table saves a hundred checks in the code.

**And in SQL itself, `NULL` is a stubborn thing.** It isn't a value but "unknown". So `owner = NULL` is never true, not even for `NULL`, and `owner <> 'tom'` leaves out all rows without an owner. You must write `IS NULL`. The same trap in Go: if you hand over a `nil` pointer for `$1` in `owner = $1`, you find nothing, without any error. `owner IS NOT DISTINCT FROM $1` handles both.

If you don't want to see `NULL` in Go at all: `SELECT COALESCE(phone, '')` replaces it by an empty text. Then you can no longer tell "no phone" from "empty".

### Your own types in the table

A type such as `type GuestID int64` goes into the database and back by itself, because there's a normal number underneath. If your type is a struct, the driver doesn't know what to do. Two methods teach it: **`Value`** for the way in, **`Scan`** for the way back:

```bash
cd ~/code/shopdb && mkdir -p own
cat > own/main.go <<'END'
package main

import (
	"database/sql"
	"database/sql/driver"
	"fmt"
	"log"
	"strings"

	_ "modernc.org/sqlite"
)

// Tags is a list, but in the table it is one text: "hot,sweet".
type Tags struct{ list []string }

func (t Tags) Value() (driver.Value, error) { // on the way in
	return strings.Join(t.list, ","), nil
}

func (t *Tags) Scan(src any) error { // on the way back. It fills t, so it needs a pointer
	s, ok := src.(string)
	if !ok {
		return fmt.Errorf("tags: want a text, got %T", src)
	}
	t.list = strings.Split(s, ",")
	return nil
}

func main() {
	db, err := sql.Open("sqlite", ":memory:")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	var t Tags
	err = db.QueryRow(`SELECT ?`, Tags{[]string{"hot", "sweet"}}).Scan(&t)
	fmt.Println(len(t.list), t.list, err)
	fmt.Println(db.QueryRow(`SELECT 7`).Scan(&t))
}
END
go run ./own
```

```text
2 [hot sweet] <nil>
sql: Scan error on column index 0, name "7": tags: want a text, got int64
```

The interfaces behind it are called `driver.Valuer` and `sql.Scanner`. `sql.Null[T]` is built in the same way.

### Two guests, one cake

Now the story, with PostgreSQL. If you have Docker, one line is enough:

```bash norun
docker run --rm -d --name pg -e POSTGRES_PASSWORD=beans -p 127.0.0.1:5432:5432 postgres:18
until docker exec pg pg_isready -h 127.0.0.1; do sleep 1; done
```

`--rm` removes the container when you stop it (`docker stop pg`), `-d` lets it run in the background, `-e` sets the password, and the second line waits until the database answers. Without Docker, take the package of your system:

```bash norun
sudo apt install postgresql
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'beans'"
```

A program in which 20 guests want the last cake at the same time. Four ways to sell:

```bash
cd ~/code/shopdb && mkdir -p cake
cat > cake/main.go <<'END'
package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jackc/pgx/v5/pgconn"
	_ "github.com/jackc/pgx/v5/stdlib" // driver "pgx"
)

var errSoldOut = errors.New("sold out")

// inTx runs f in a transaction: all or nothing.
func inTx(ctx context.Context, db *sql.DB, opts *sql.TxOptions, f func(*sql.Tx) error) error {
	tx, err := db.BeginTx(ctx, opts)
	if err != nil {
		return err
	}
	defer tx.Rollback() // does nothing after Commit
	if err := f(tx); err != nil {
		return err
	}
	return tx.Commit()
}

// lookThenSell reads first and writes later. lock is "" or "FOR UPDATE".
func lookThenSell(ctx context.Context, tx *sql.Tx, lock string) error {
	var left int
	if err := tx.QueryRowContext(ctx, `SELECT in_stock FROM cakes WHERE name = 'carrot' `+lock).Scan(&left); err != nil {
		return err
	}
	if left == 0 {
		return errSoldOut
	}
	time.Sleep(4 * time.Millisecond) // calculate the price, print the bill
	_, err := tx.ExecContext(ctx, `UPDATE cakes SET in_stock = $1 WHERE name = 'carrot'`, left-1)
	return err
}

func oneStep(ctx context.Context, db *sql.DB) error {
	res, err := db.ExecContext(ctx, `UPDATE cakes SET in_stock = in_stock - 1 WHERE name = 'carrot' AND in_stock > 0`)
	if err != nil {
		return err
	}
	if n, err := res.RowsAffected(); err != nil || n == 0 {
		return errors.Join(err, errSoldOut)
	}
	return nil
}

func serializable(ctx context.Context, db *sql.DB) error {
	for {
		err := inTx(ctx, db, &sql.TxOptions{Isolation: sql.LevelSerializable}, func(tx *sql.Tx) error {
			return lookThenSell(ctx, tx, "")
		})
		pg, ok := errors.AsType[*pgconn.PgError](err)
		if ok && pg.Code == "40001" { // "somebody was in between, try again"
			continue
		}
		return err
	}
}

func main() {
	ctx := context.Background()
	db, err := sql.Open("pgx", "postgres://postgres:beans@127.0.0.1:5432/postgres")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(20)
	db.SetMaxIdleConns(20)
	exec := func(q string) {
		if _, err := db.ExecContext(ctx, q); err != nil {
			log.Fatal(err)
		}
	}
	exec(`DROP TABLE IF EXISTS cakes`)
	exec(`CREATE TABLE cakes (name text PRIMARY KEY, in_stock int NOT NULL)`)
	var warm sync.WaitGroup // open all 20 connections before the rush
	for range 20 {
		warm.Go(func() { exec(`SELECT pg_sleep(0.1)`) })
	}
	warm.Wait()

	for _, way := range []struct {
		name string
		sell func() error
	}{
		{"transaction only", func() error {
			return inTx(ctx, db, nil, func(tx *sql.Tx) error { return lookThenSell(ctx, tx, "") })
		}},
		{"FOR UPDATE", func() error {
			return inTx(ctx, db, nil, func(tx *sql.Tx) error { return lookThenSell(ctx, tx, "FOR UPDATE") })
		}},
		{"one step", func() error { return oneStep(ctx, db) }},
		{"serializable", func() error { return serializable(ctx, db) }},
	} {
		exec(`TRUNCATE cakes`)
		exec(`INSERT INTO cakes VALUES ('carrot', 1)`)
		var sold atomic.Int64
		var wg sync.WaitGroup
		for range 20 {
			wg.Go(func() {
				err := way.sell()
				if err == nil {
					sold.Add(1)
				} else if !errors.Is(err, errSoldOut) {
					log.Println(way.name, err)
				}
			})
		}
		wg.Wait()
		fmt.Printf("%-17s sold %d\n", way.name, sold.Load())
	}
}
END
go mod tidy 2>/dev/null; go run ./cake
```

```text title="Example run"
transaction only  sold 20
FOR UPDATE        sold 1
one step          sold 1
serializable      sold 1
```

There was one cake. With "transaction only", everybody who looked at the same moment has got one.

```scene
title Why the transaction alone is not enough
a person 0,0 "Þórdís" ""
b person 0,1 "airport" ""
d db 80,0.5 "in_stock" "1"
step Both look. Nobody has written anything yet, so both see 1. | a>d "SELECT" blue; b>d "SELECT" orange; d>a "1" blue; d>b "1" orange | hi d
step Þórdís writes 0 and commits. | a>d "UPDATE 0, COMMIT" blue | hi a
step The airport still has the old 1 in its hand. It writes 0 as well, and commits. Two sold. | b>d "UPDATE 0, COMMIT" orange | hi b
```

How much do transactions see of each other? This is called **isolation**, and there are levels:

| Level | What it promises |
| --- | --- |
| `READ COMMITTED` (default in PostgreSQL) | you only see finished work of others. But between two of your questions, it may change |
| `REPEATABLE READ` | you see the same picture during the whole transaction. If you then change a row that somebody else has changed in the meantime, PostgreSQL refuses with 40001 |
| `SERIALIZABLE` | as if all transactions ran one after the other |

In Go, you choose with `&sql.TxOptions{Isolation: ...}` at `BeginTx`. `nil` means the default, and that isn't enough here.

**The three cures:**

1. **One step:** `UPDATE ... SET in_stock = in_stock - 1 WHERE ... AND in_stock > 0`. Look and take in a single command, the database does it one after the other. If no row was affected, it was sold out. **Always try this one first**, it is the simplest and the fastest.
2. **`SELECT ... FOR UPDATE`:** "I'm looking at this row, and I'm going to change it." The next one waits until you are done. Good if you must calculate something between looking and writing. Keep this time short.
3. **`SERIALIZABLE`:** the database promises that it looks as if all came one after the other. If it cannot keep that, it breaks one off with error 40001, and **you must repeat the whole transaction**, from the first `SELECT` on. (The same goes for `REPEATABLE READ`.) Good for complicated rules over many rows.

And the safety belt below everything: `CHECK (in_stock >= 0)` in the table. It holds even if a colleague writes a program that knows nothing about all this.

### A transaction: all or nothing

You have seen `inTx` above. It is worth keeping:

- **`defer tx.Rollback()`** directly after `BeginTx`. Whatever happens, also a panic, the transaction does not stay open. After `Commit`, it does nothing.
- **Inside, use only `tx`, never `db`.** `db` takes another connection from the pool, which sees nothing of your transaction. If the pool is empty, you even wait for yourself, forever.
- **Look at the error of `Commit`.** Only when it is `nil`, the data are stored.
- **Nothing slow inside:** no HTTP calls, no waiting for people. A transaction holds locks and a connection.

If the context ends, `BeginTx` rolls back by itself.

### The pool

```go norun
db.SetMaxOpenConns(20)                  // default: no limit
db.SetMaxIdleConns(20)                  // default: 2
db.SetConnMaxLifetime(30 * time.Minute) // default: forever
db.SetConnMaxIdleTime(5 * time.Minute)
```

- **`MaxOpenConns` without a limit** means: on a rush, your service opens 500 connections. The database refuses at 100, and all other services are locked out with you. **Always set it.**
- **How many?** Calculate: copies of the service × `MaxOpenConns`, plus the others, must stay below the limit of the database. Fewer are often faster: a database with 8 cores can't work on 200 things at the same time.
- **`MaxIdleConns` of only 2** has the same effect as with [HTTP clients](/programming/go/29-http-clients/#use-connections-again): constant closing and opening. Set it to the same value.
- **`ConnMaxLifetime`** makes sure that after a move of the database, the old connections die out.

What happens if it is too small? `db.Stats()` tells you:

```bash
cd ~/code/shopdb && mkdir -p pool
cat > pool/main.go <<'END'
package main

import (
	"context"
	"database/sql"
	"fmt"
	"log"
	"sync"
	"time"

	_ "github.com/jackc/pgx/v5/stdlib"
)

func main() {
	db, err := sql.Open("pgx", "postgres://postgres:beans@127.0.0.1:5432/postgres")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(5)
	db.SetMaxIdleConns(5)

	var wg sync.WaitGroup
	start := time.Now()
	for range 20 {
		wg.Go(func() {
			if _, err := db.ExecContext(context.Background(), `SELECT pg_sleep(0.1)`); err != nil {
				log.Println(err)
			}
		})
	}
	wg.Wait()
	s := db.Stats()
	fmt.Println("time:", time.Since(start).Round(100*time.Millisecond))
	fmt.Println("open:", s.OpenConnections, "had to wait:", s.WaitCount)
	fmt.Println("waited together:", s.WaitDuration.Round(time.Second))

	// Now the most frequent leak: rows that nobody closes.
	for range 5 {
		if _, err := db.QueryContext(context.Background(), `SELECT generate_series(1, 1000)`); err != nil {
			log.Println(err)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	fmt.Println("one more:", db.PingContext(ctx), "in use:", db.Stats().InUse)
}
END
go run ./pool
```

```text
time: 400ms
open: 5 had to wait: 15
waited together: 3s
one more: context deadline exceeded in use: 5
```

Five forgotten `rows.Close()`, and the service stands still. No error, no load, only waiting. **`InUse` is constantly at the maximum, and `WaitCount` rises:** with these two numbers in your [metrics](/programming/go/33-metrics-and-traces/), you see it before the guests do.

### What the database says about errors

"The name already exists" is something else than "the database is away". The driver tells you, with a code:

```go norun
pg, ok := errors.AsType[*pgconn.PgError](err)
switch {
case ok && pg.Code == "23505":
	return ErrAlreadyExists // unique_violation
case ok && pg.Code == "23503":
	return ErrUnknownCustomer // foreign_key_violation
case errors.Is(err, sql.ErrNoRows):
	return ErrNotFound
}
```

| Code | Meaning | What to do |
| --- | --- | --- |
| `23505` | already exists | tell the caller (409) |
| `23503` | points to something that doesn't exist | tell the caller |
| `23514` | a `CHECK` says no | tell the caller |
| `40001`, `40P01` | somebody was in between, deadlock | repeat the whole transaction |
| `57014` | cancelled, for example by the context | time over or guest gone |
| `53300` | too many connections | pool too large somewhere |

**Translate at the border of your `Store`.** The handler knows only `ErrNotFound`. So you can test it without a database, and change the database without touching the handler.

### SQL for questions over several tables

So far, each question went to one table. Real questions are different: "how many orders does each guest have, and how much did they spend?" Let's ask PostgreSQL directly, with its command line `psql`:

```bash
export PGPASSWORD=beans
psql -q -h 127.0.0.1 -U postgres <<'END'
SET client_min_messages = warning;
DROP TABLE IF EXISTS bills, people;
CREATE TABLE people (id INT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE bills (id INT PRIMARY KEY, person_id INT NOT NULL REFERENCES people(id), cents INT NOT NULL);
INSERT INTO people VALUES (1, 'Tom'), (2, 'Lena'), (3, 'Mira');
INSERT INTO bills VALUES (10, 1, 420), (11, 1, 380), (12, 2, 280);

SELECT p.name, b.cents FROM people p JOIN bills b ON b.person_id = p.id ORDER BY b.id;

SELECT p.name, b.cents FROM people p LEFT JOIN bills b ON b.person_id = p.id ORDER BY p.id, b.id;

SELECT p.name, count(*) AS rows, count(b.id) AS bills, sum(b.cents), COALESCE(sum(b.cents), 0) AS total
FROM people p LEFT JOIN bills b ON b.person_id = p.id
GROUP BY p.id, p.name
ORDER BY total DESC;
END
```

```text
 name | cents 
------+-------
 Tom  |   420
 Tom  |   380
 Lena |   280
(3 rows)

 name | cents 
------+-------
 Tom  |   420
 Tom  |   380
 Lena |   280
 Mira |      
(4 rows)

 name | rows | bills | sum | total 
------+------+-------+-----+-------
 Tom  |    2 |     2 | 800 |   800
 Lena |    1 |     1 | 280 |   280
 Mira |    1 |     0 |     |     0
(3 rows)
```

- **`JOIN`** puts the rows side by side that belong together: `ON` says which. Tom has two bills, so he appears twice. Mira has none, so she **disappears**.
- **`LEFT JOIN`** keeps every row of the left table. Where there's no partner, the right side is empty (`NULL`). So Mira stays.
- **`GROUP BY`** makes one row for each person out of many. `count`, `sum`, `avg`, `min` and `max` calculate over the rows of each group.

Now look at Mira in the last table. Three traps in one line:

- `count(*)` counts **rows**, and Mira has one, the empty one. `count(b.id)` counts only values that are there: 0. That's the right one here.
- `sum` over nothing is `NULL`, not 0. `Scan` into an `int` would fail. `COALESCE(x, 0)` means "the first one that isn't `NULL`".
- If you add `WHERE b.cents > 300`, Mira is gone again: her `cents` is `NULL`, and `NULL > 300` isn't true. A condition on the right table belongs into the `ON`: `ON b.person_id = p.id AND b.cents > 300`.

### Why is this question slow? The index

A table is a pile of rows, in no order. If you look for one guest, the database must read **every** row. An **index** is what you find at the end of a thick book: the words in order, with the page number. It is a second, sorted structure beside the table.

How do you know what the database does? Ask it. `EXPLAIN ANALYZE` runs the question and shows the way:

```bash
export PGPASSWORD=beans
psql -q -At -h 127.0.0.1 -U postgres <<'END'
SET client_min_messages = warning;
DROP TABLE IF EXISTS customers;
CREATE TABLE customers (id INT PRIMARY KEY, email TEXT NOT NULL);
INSERT INTO customers SELECT n, 'guest' || n || '@example.com' FROM generate_series(1, 200000) n;
ANALYZE customers;
SET max_parallel_workers_per_gather = 0;
\echo --- without an index
EXPLAIN ANALYZE SELECT id FROM customers WHERE email = 'guest777@example.com';
CREATE INDEX customers_email ON customers (email);
\echo --- with an index
EXPLAIN ANALYZE SELECT id FROM customers WHERE email = 'guest777@example.com';
\echo --- lower() around the column
EXPLAIN ANALYZE SELECT id FROM customers WHERE lower(email) = 'guest777@example.com';
END
```

```text title="Example run"
--- without an index
Seq Scan on customers  (cost=0.00..3971.00 rows=1 width=4) (actual time=0.039..8.130 rows=1 loops=1)
  Filter: (email = 'guest777@example.com'::text)
  Rows Removed by Filter: 199999
Planning Time: 0.107 ms
Execution Time: 8.144 ms
--- with an index
Index Scan using customers_email on customers  (cost=0.42..8.44 rows=1 width=4) (actual time=0.035..0.036 rows=1 loops=1)
  Index Cond: (email = 'guest777@example.com'::text)
Planning Time: 0.181 ms
Execution Time: 0.054 ms
--- lower() around the column
Seq Scan on customers  (cost=0.00..4471.00 rows=1000 width=4) (actual time=0.507..44.288 rows=1 loops=1)
  Filter: (lower(email) = 'guest777@example.com'::text)
  Rows Removed by Filter: 199999
Planning Time: 0.038 ms
Execution Time: 44.303 ms
```

How to read it:

- **`Seq Scan`**: read the whole table, row by row. **`Index Scan`** (or `Bitmap Heap Scan`): look into the index, then fetch only the right rows.
- **`Rows Removed by Filter`** is the most honest line: so many rows were read in vain.
- `rows=1` in the first brackets is what the database **guessed**, in the second what it **found**. If both are far apart, its picture of the table is old, and `ANALYZE customers` renews it.
- `actual time` is in milliseconds, `cost` in a unit of its own.

**The third question is slow again**, in spite of the index. It is sorted by `email`, not by `lower(email)`. You need one for exactly this expression: `CREATE INDEX ON customers (lower(email))`.

An index isn't free. It takes space, and each `INSERT` must sort itself in there too. So make one for the columns by which you really search. `PRIMARY KEY` and `UNIQUE` bring their own.

### Page 5,000, please

A list with 50 orders per page. The obvious way: `LIMIT 50 OFFSET 250000`. But `OFFSET` means: read 250,000 rows, **throw them away**, and then give me 50. Each page is slower than the one before. And if a new order comes in while somebody is turning the page, everything moves by one, and they see an order twice.

Better: remember the **last row** of the page and ask for what comes after it (*keyset paging*):

```sql norun
SELECT id, created_at, thing FROM orders
WHERE (created_at, id) < ($1, $2)      -- the last row of the page before
ORDER BY created_at DESC, id DESC      -- the id decides if the times are the same
LIMIT 50;
```

With an index on `(created_at, id)`, page 5,000 is as quick as page 1. The guest gets a mark for the next page (a *cursor*) in place of a number. The price: nobody can jump directly to page 317. Who has ever done that?

### One question instead of a hundred

100 orders, and for each one a question for the name of the guest: 101 trips. At 1 ms each, that is a tenth of a second, and at 100 requests per second, 10,000 questions. It is called the **N+1 problem**. The cures:

- a `JOIN`: `SELECT o.id, g.name FROM orders o JOIN guests g ON g.id = o.guest_id`
- or all at once: `SELECT id, name FROM guests WHERE id = ANY($1)` with a slice, and a [map](/programming/go/06-maps/) in Go.

For inserting thousands of rows, pgx has `CopyFrom`. It is many times faster than single `INSERT`s.

### Change the table while the shop is open

Tables change with the program. Each change is a numbered file in the repository, a **migration**, and a tool (goose, golang-migrate, Atlas) brings each database to the newest state, exactly once per file.

The hard thing is not the tool. **While you update, old and new programs run at the same time.** You know the thought from the [contract](/programming/go/31-grpc/#worked-example-a-safe-change). If you rename the column `cents` to `price` in one step, all old programs break at once. So in small steps:

```mermaid
flowchart LR
  A["1. add the new column, may be empty"] --> B["2. program writes both, reads the old one"]
  B --> C["3. fill the old rows, in small packets"]
  C --> D["4. program reads the new one"]
  D --> E["5. program no longer writes the old one"]
  E --> F["6. delete the old column"]
```

Laborious? Yes. But after each step, all is well, and you can go back. And with PostgreSQL: `SET lock_timeout = '2s'` before each migration. Otherwise an `ALTER TABLE` that waits for a long query blocks **everybody** who comes after it. `CREATE INDEX CONCURRENTLY` builds an index without stopping those who write. It must not stand inside a transaction. And if it fails, it leaves an invalid index behind: drop it and try again.

### Which library?

| | For |
| --- | --- |
| `database/sql` with a driver | any database, small and clear |
| `pgx` directly (`pgxpool`) | only PostgreSQL: faster, `CopyFrom`, arrays, `LISTEN` |
| `sqlc` | you write SQL, it generates typed Go functions and checks the SQL while building |
| GORM, ent | much without SQL. It saves typing at the start and costs understanding later |

With `pgxpool`, nearly everything looks as you know it, only that each call wants a context:

```go norun
pool, err := pgxpool.New(ctx, "postgres://...")
err = pool.QueryRow(ctx, "SELECT cents FROM cakes WHERE name = $1", "latte").Scan(&cents)

// The transaction as a function: an error rolls back, nil commits.
err = pgx.BeginTxFunc(ctx, pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
	_, err := tx.Exec(ctx, "UPDATE cakes SET stock = stock - 1 WHERE name = $1", "latte")
	return err
})
```

A good middle way for services: SQL in files, `sqlc`, pgx.

## Worked example: a `Store` with an order

An order: one row in `orders`, and the stock goes down. Both or neither. The program from [HTTP servers](/programming/go/30-http-servers/#worked-example-buy-pressed-twice) still owes us something too: a second press on "Buy" must not give a second order, not even after a restart.

**Step 1: who guarantees "only once"?** Not the program, but the table: `UNIQUE` on the key. **Step 2: which order?** First the order with its key: if it already exists, we are finished. Then the stock. **Step 3: all in one transaction.** **Step 4: test it with a real database.** SQLite is enough here:

```bash
cd ~/code/shopdb && mkdir -p store
cat > store/store.go <<'END'
// Package store keeps orders and stock.
package store

import (
	"context"
	"database/sql"
	"errors"
	"fmt"

	_ "modernc.org/sqlite"
)

var ErrSoldOut = errors.New("sold out")

type Store struct{ db *sql.DB }

const schema = `
CREATE TABLE IF NOT EXISTS stock (
	thing    TEXT PRIMARY KEY,
	in_stock INTEGER NOT NULL CHECK (in_stock >= 0)
);
CREATE TABLE IF NOT EXISTS orders (
	id    INTEGER PRIMARY KEY,
	key   TEXT NOT NULL UNIQUE,
	thing TEXT NOT NULL REFERENCES stock (thing)
);`

// Open opens or creates the file.
func Open(ctx context.Context, file string) (*Store, error) {
	db, err := sql.Open("sqlite", "file:"+file+
		"?_pragma=busy_timeout(5000)&_pragma=journal_mode(WAL)&_pragma=foreign_keys(1)&_txlock=immediate")
	if err != nil {
		return nil, err
	}
	if _, err := db.ExecContext(ctx, schema); err != nil {
		return nil, errors.Join(fmt.Errorf("create tables: %w", err), db.Close())
	}
	return &Store{db: db}, nil
}

func (s *Store) Close() error { return s.db.Close() }

// Deliver adds n pieces.
func (s *Store) Deliver(ctx context.Context, thing string, n int) error {
	_, err := s.db.ExecContext(ctx, `INSERT INTO stock (thing, in_stock) VALUES (?, ?)
		ON CONFLICT (thing) DO UPDATE SET in_stock = in_stock + excluded.in_stock`, thing, n)
	return err
}

// Buy sells one piece. The same key always gives the same order.
func (s *Store) Buy(ctx context.Context, key, thing string) (id int64, err error) {
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return 0, err
	}
	defer tx.Rollback()

	err = tx.QueryRowContext(ctx, `INSERT INTO orders (key, thing) VALUES (?, ?)
		ON CONFLICT (key) DO NOTHING RETURNING id`, key, thing).Scan(&id)
	if errors.Is(err, sql.ErrNoRows) { // nothing was inserted: the order exists already
		err = tx.QueryRowContext(ctx, `SELECT id FROM orders WHERE key = ?`, key).Scan(&id)
		return id, err
	}
	if err != nil {
		return 0, err
	}
	res, err := tx.ExecContext(ctx,
		`UPDATE stock SET in_stock = in_stock - 1 WHERE thing = ? AND in_stock > 0`, thing)
	if err != nil {
		return 0, err
	}
	if n, err := res.RowsAffected(); err != nil {
		return 0, err
	} else if n == 0 {
		return 0, ErrSoldOut // the rollback also removes the order
	}
	return id, tx.Commit()
}
END
cat > store/store_test.go <<'END'
package store

import (
	"errors"
	"fmt"
	"path/filepath"
	"sync"
	"sync/atomic"
	"testing"
)

func open(t *testing.T) *Store {
	t.Helper()
	s, err := Open(t.Context(), filepath.Join(t.TempDir(), "test.db"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { s.Close() })
	return s
}

func TestLastCake(t *testing.T) {
	s := open(t)
	if err := s.Deliver(t.Context(), "carrot", 3); err != nil {
		t.Fatal(err)
	}
	var sold, soldOut atomic.Int64
	var wg sync.WaitGroup
	for i := range 20 {
		wg.Go(func() {
			_, err := s.Buy(t.Context(), fmt.Sprint("guest-", i), "carrot")
			switch {
			case err == nil:
				sold.Add(1)
			case errors.Is(err, ErrSoldOut):
				soldOut.Add(1)
			default:
				t.Error(err)
			}
		})
	}
	wg.Wait()
	if sold.Load() != 3 || soldOut.Load() != 17 {
		t.Errorf("sold %d, sold out %d", sold.Load(), soldOut.Load())
	}
}

func TestBuyTwice(t *testing.T) {
	s := open(t)
	if err := s.Deliver(t.Context(), "carrot", 5); err != nil {
		t.Fatal(err)
	}
	a, err1 := s.Buy(t.Context(), "page-1", "carrot")
	b, err2 := s.Buy(t.Context(), "page-1", "carrot")
	c, err3 := s.Buy(t.Context(), "page-2", "carrot")
	if err := errors.Join(err1, err2, err3); err != nil || a != b || a == c {
		t.Errorf("orders %d %d %d, %v", a, b, c, err)
	}
}
END
go vet ./store && go test -race ./store
```

```text title="Example run"
ok  	example.com/shopdb/store	1.204s
```

The last line in `Buy` deserves a look. `return id, tx.Commit()`: if `Commit` fails, the caller gets an ID **and** an error, and must believe the error.

The long address of the file in `Open` contains four settings of SQLite:

| Setting | Meaning |
| --- | --- |
| `busy_timeout(5000)` | if somebody else is writing, wait up to 5 seconds instead of giving up at once |
| `journal_mode(WAL)` | changes first go into a second file. So readers and one writer don't disturb each other ([lesson 41](/programming/go/41-storage-engine/) builds such a thing) |
| `foreign_keys(1)` | check `REFERENCES`. SQLite only does it if you ask for it |
| `_txlock=immediate` | a transaction asks for the right to write at its beginning, not in the middle |

**Why the order first and not the stock?** Imagine PostgreSQL, one piece left, and the same key twice at the same moment. If the stock came first, the second transaction would find nothing left and say "sold out" to the guest who has just bought the last piece. With the order first, `ON CONFLICT` waits for the other one and finds the existing order. That's why the `UNIQUE` stands in the table, and not only in the code.

One price of this order: if somebody buys a thing that was **never** in `stock`, `REFERENCES` already refuses the order. So `Buy` returns `FOREIGN KEY constraint failed` and not `ErrSoldOut`, and a web shop would answer 500 to a simple typing mistake. Translate this error at the border, as [above](#what-the-database-says-about-errors), into an `ErrUnknownThing` of your own.

## Demo lab: turn off the light

Time: 20 minutes. You see what "all or nothing" is worth.

1. A program that moves money from one account to the other, again and again, and is killed in the middle:

   ```bash
   cd ~/code/shopdb && mkdir -p move
   cat > move/main.go <<'END'
   package main

   import (
   	"database/sql"
   	"fmt"
   	"log"
   	"os"

   	_ "modernc.org/sqlite"
   )

   func must(err error) {
   	if err != nil {
   		log.Fatal(err)
   	}
   }

   type execer interface {
   	Exec(string, ...any) (sql.Result, error)
   }

   func move(e execer) {
   	_, err := e.Exec(`UPDATE account SET cents = cents - 1 WHERE name = 'shop'`)
   	must(err)
   	_, err = e.Exec(`UPDATE account SET cents = cents + 1 WHERE name = 'bank'`)
   	must(err)
   }

   func main() {
   	db, err := sql.Open("sqlite", "file:money.db?_pragma=synchronous(OFF)")
   	must(err)
   	switch os.Args[1] {
   	case "init":
   		_, err = db.Exec(`DROP TABLE IF EXISTS account; CREATE TABLE account (name TEXT, cents INTEGER);
   			INSERT INTO account VALUES ('shop', 1000000), ('bank', 0)`)
   		must(err)
   	case "sum":
   		var n int
   		must(db.QueryRow(`SELECT sum(cents) FROM account`).Scan(&n))
   		fmt.Print(n, " ")
   	case "single":
   		for {
   			move(db)
   		}
   	case "tx":
   		for {
   			tx, err := db.Begin()
   			must(err)
   			move(tx)
   			must(tx.Commit())
   		}
   	}
   }
   END
   go build -o mover ./move
   for way in single tx; do
     echo "== $way"; ./mover init
     for i in 1 2 3 4 5 6 7 8 9 10; do
       ./mover $way & p=$!
       sleep 0.0$((RANDOM % 5 + 4)); kill -9 $p; wait $p 2>/dev/null
       ./mover sum
     done; echo
   done 2>/dev/null
   ```

   ```text title="Example run"
   == single
   999999 999999 999999 999999 999999 999998 999997 999996 999996 999996 
   == tx
   1000000 1000000 1000000 1000000 1000000 1000000 1000000 1000000 1000000 1000000
   ```

2. Without a transaction, cents disappear, and they don't come back. With it, the sum stays right, wherever the blow hits.

   (`synchronous(OFF)` is only here so that the lab runs quickly: SQLite then doesn't wait for the disk. That survives the death of the program, but not a power cut. Never use it for real data.)

3. `kill -9` on a program that writes. How does the database know, after the restart, what was half? It has written it into a journal **beforehand**. You will build exactly this yourself, in [A storage engine](/programming/go/41-storage-engine/).

## Exercises

**Recall**

1. What is `sql.DB`: a connection, or what else?
2. What are the three duties in a loop over `rows`?
3. Why must there be nothing slow in a transaction?

**Apply**

4. Write `func (s *Store) Stock(ctx) (map[string]int, error)`.
5. Write a method `Cancel(ctx, key)`: delete the order and put the piece back.
6. Let guests sort the list by name or by price (`?sort=price`), without an injection.

**Troubleshoot**

7. The service hangs, CPU at 0. The goroutines wait in `database/sql.(*DB).conn`. What happened?
8. `FATAL: sorry, too many clients already`. There are 12 copies of your service. What do you calculate?
9. In the log: `sql: transaction has already been committed or rolled back`. How does this happen?

**Design**

10. Two warehouses, two databases. A move takes from one and gives to the other. What about "all or nothing"?
11. Do you test against SQLite if PostgreSQL runs in production?
12. A migration on a table with 200 million rows: new column with a value calculated for each row. How do you proceed?

<details>
<summary>Solutions</summary>

1. A pool of connections, safe for many goroutines, made once.
2. `defer rows.Close()`, check `Scan`, check `rows.Err()` at the end.
3. It holds a connection and locks. Others wait for both.
4. `rows, err := s.db.QueryContext(ctx, "SELECT thing, in_stock FROM stock")`, the three duties, `m[thing] = n`.
5. In a transaction: `DELETE FROM orders WHERE key = ? RETURNING thing` with `Scan` (`ErrNoRows`: does not exist), then `UPDATE stock SET in_stock = in_stock + 1 WHERE thing = ?`, `Commit`.
6. `cols := map[string]string{"name": "name", "price": "cents"}`, `col, ok := cols[r.URL.Query().Get("sort")]`, otherwise 400 or a default. Only `col` from your own list goes into the SQL.
7. The pool is empty: `rows` or `tx` were not closed, or `db` is used inside a transaction. `db.Stats().InUse` and the goroutine profile show the place.
8. 12 × `MaxOpenConns` + all others < `max_connections` minus a few for the administrators. With 100: at most about 7 per copy. Or PgBouncer in between, which shares few connections among many. (Then you may see `prepared statement "stmtcache_..." does not exist`: `pgx` prepares each query on one connection, and PgBouncer gives you another one next time. The cure: PgBouncer 1.21 or newer with `max_prepared_statements`, or `default_query_exec_mode=exec` in the address.)
9. `tx` was used after `Commit` or `Rollback`. Often the context has ended in the meantime: then `database/sql` has rolled back by itself.
10. No common transaction. Take small steps with a memory: "taken, on the way, arrived", each step in its own transaction, repeatable, and somebody who finishes what got stuck. More on this in [A message queue](/programming/go/42-message-queue/).
11. For simple SQL as a quick first test, yes. But locks, types and errors are different. For the truth, take a real PostgreSQL in a container (Testcontainers), at least in the pipeline. It stays fast if you start **one** container for all tests, create the tables once, and give each test its own copy: a schema of its own, `CREATE DATABASE ... TEMPLATE`, or a transaction that is rolled back at the end. A **schema** is a drawer for tables inside a database. With a random name, each test has its own:

    ```go norun
    func newSchema(t *testing.T, db *sql.DB) string {
    	name := "test_" + strings.ToLower(rand.Text()) // from crypto/rand
    	if _, err := db.ExecContext(t.Context(), "CREATE SCHEMA "+name); err != nil {
    		t.Fatal(err)
    	}
    	t.Cleanup(func() { // t.Context() has ended by now, so take a fresh one
    		db.ExecContext(context.Background(), "DROP SCHEMA "+name+" CASCADE")
    	})
    	return name // then: "CREATE TABLE " + name + ".orders (...)"
    }
    ```
12. Add the column, empty, without a default that is calculated. Fill it in packets of some thousand rows, with pauses. The new program writes the value for new rows already. Then `NOT NULL`, via a `CHECK ... NOT VALID` and `VALIDATE`.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `bash ~/learn/labs/programming/go/32-databases/break.sh`. It makes `~/code/broken32`, with SQLite. Start it as it says.

**What Lena reports:** "The report hangs. When it doesn't hang, more cakes are sold than there are. And for a guest who has written nothing in the note, there is a strange error with `NULL`."

It should print `sold 5 of 5` and `3 notes, 1 empty`, and end by itself.

<details>
<summary>Solution</summary>

1. `notes` never calls `rows.Close()` if it leaves the loop early with an error. The pool has 4 connections, and after four calls, everybody waits. Put `defer rows.Close()` directly after the check of the error.
2. The error comes from `Scan` of `NULL` into a `string`. Use `sql.Null[string]` or `*string`, and count if it is not valid.
3. `sell` reads the number, and writes `left-1` later. Do it in one step: `UPDATE stock SET n = n - 1 WHERE n > 0`, and look at `RowsAffected`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How often do you call `sql.Open` in a service?
+ Once, at the start
- Once per request
- Once per goroutine
! `sql.DB` is the pool for all.

? Which error does `QueryRow(...).Scan` return if there is no row? Type it.
= sql.ErrNoRows
! Usually you translate it to your own `ErrNotFound`.

? How do you protect yourself against SQL injection?
- Delete all quotes
+ Give values through placeholders
- Only allow short texts
! `?` or `$1`, and never glue.

? Two buyers, one cake. Which is the simplest safe way?
- `SELECT`, then `UPDATE` in a transaction
+ `UPDATE ... SET n = n - 1 WHERE n > 0` and count the rows
- `time.Sleep` between them
! Look and take in one single step.

? What belongs directly after `BeginTx`? Type the statement.
= defer tx.Rollback()
! After `Commit`, it does nothing.

? What is the default of `MaxOpenConns`?
- 2
- 100
+ No limit
! So always set it.

? Error 40001 with SERIALIZABLE: what do you do?
- Tell the guest
+ Repeat the whole transaction
- Repeat only the last command
! What was read may be out of date.

? Inside a transaction, you call `db.Exec` instead of `tx.Exec`. What happens?
- It is the same
+ It runs on another connection, outside of the transaction
- Go doesn't compile it
! And with an empty pool, you wait for yourself.

? How do you read a column that may be NULL?
+ Into a pointer or `sql.Null[T]`
- Into an `int`
- Not at all
! Into an `int`, `Scan` returns an error.

? You want to rename a column. What is the first step?
- Rename it at night
+ Add the new column beside the old one
- Stop all programs
! Then old and new programs work at the same time.
```

## Common mistakes

- **`rows` not closed**, especially on an early `return`.
- **`rows.Err()` forgotten.** The connection breaks after half of the rows, and the report is half, without an error.
- **Transaction open while waiting for the bank.**
- **`db.Ping` only at the start.** The database may go away later too. Handle errors where they happen.
- **Calculating in Go what the database can do.** Fetching 100,000 rows to add them up, instead of `SELECT sum(cents)`.

## In production

- **A limit for each question:** context in Go, and in addition `statement_timeout` in the database, in case somebody forgets it.

- **Forgotten transactions.** In `SELECT pid, state, xact_start FROM pg_stat_activity`, they stand as `idle in transaction`. They hold their locks, and all others wait. `statement_timeout` doesn't help, because nothing is running. `idle_in_transaction_session_timeout = '30s'` does, and by hand `SELECT pg_terminate_backend(pid)`.
- **Password not in the address in the code.** From the environment or a file, and rotate it. `pgx` can fetch it freshly for each new connection.
- **Watch `db.Stats()`:** `InUse`, `WaitCount`, `WaitDuration`.
- **Migrations as a step of their own** before the update, not at the start of each of the 12 copies at the same time.
- **Restore a backup, regularly.** A backup that nobody has ever restored is a hope.

## The same idea in other languages

- **[Python](/programming/python/27-databases/):** the DB-API with `cursor.execute(sql, params)`, or SQLAlchemy, with a pool too. Transactions with `with engine.begin()`.
- **[Rust](/programming/rust/39-databases/):** `sqlx` checks your SQL against a real database while compiling. A transaction that is dropped rolls back.
- **Java:** JDBC with HikariCP as the pool. The names of the settings are different, the numbers are the same.

## Oral questions

1. *What is a connection pool, and how do you set it?* Strong answer: expensive connections, limit of the database divided by copies, idle, lifetime, watch the waiting. ([The pool](#the-pool))
2. *Two users buy the last piece. What do you do?* Strong answer: lost update, transaction alone not enough, atomic update, `FOR UPDATE`, serializable with repetition, constraint. ([Two guests](#two-guests-one-cake))
3. *How do you deploy a change of a table without downtime?* Strong answer: old and new at the same time, add, write both, fill, switch, remove, lock timeout. ([Change the table](#change-the-table-while-the-shop-is-open))
4. *How do you recognise a leak of connections?* Strong answer: `InUse` at the maximum, waiting rises, no load, `rows` or `tx` not closed, goroutine profile. ([The pool](#the-pool))
5. *What is SQL injection, and what helps?* Strong answer: values become commands, placeholders, allowlist for names, few rights for the user. ([Never glue](#never-glue-values-into-sql))

## Cheat sheet

| Task | Code |
| --- | --- |
| Open | `db, err := sql.Open("pgx", dsn)` |
| Reachable? | `db.PingContext(ctx)` |
| Change | `res, err := db.ExecContext(ctx, q, args...)` |
| One row | `db.QueryRowContext(ctx, q, x).Scan(&a)` |
| Many | `rows, err := db.QueryContext(ctx, q)`, `defer rows.Close()`, `rows.Next`, `rows.Scan`, `rows.Err` |
| Transaction | `tx, err := db.BeginTx(ctx, nil); defer tx.Rollback(); ...; tx.Commit()` |
| May be empty | `var x sql.Null[int]` |
| Pool | `SetMaxOpenConns`, `SetMaxIdleConns`, `SetConnMaxLifetime` |
| How is it? | `db.Stats()` |
| Error code | `pg, ok := errors.AsType[*pgconn.PgError](err)` |

## Primary sources

- [Package `database/sql`](https://pkg.go.dev/database/sql) and [the tutorials about it](https://go.dev/doc/database/)
- [pgx](https://pkg.go.dev/github.com/jackc/pgx/v5)
- [PostgreSQL: Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html)
- [PostgreSQL: Error codes](https://www.postgresql.org/docs/current/errcodes-appendix.html)
- [sqlc](https://docs.sqlc.dev/)

```next
Saturday, one last cake, two guests. One gets it. The other reads: "Sold out, sorry!" No knife is needed.
Everything is correct now. But on Tuesday, Mira writes: "The shop feels slow." Feels? Since when? For whom? In the shop, the kitchen, the database? You open the logs. 80,000 lines, and none of them answers.
/programming/go/33-metrics-and-traces/ | Metrics and traces
```
