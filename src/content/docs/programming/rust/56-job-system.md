---
title: "A job system"
description: Build nightshift, a job queue on PostgreSQL. Lending with SKIP LOCKED, leases that run out, work and receipt in one transaction, schedules, and a test that switches off the power in the middle of the work until every job has been done exactly once.
sidebar:
  label: A job system
  order: 56
---

*Tested with Rust 1.100.1 (edition 2024), sqlx 0.9, PostgreSQL 18. Time: about 3 hours with the lab.*

```story
"Who sent the statements?", asks Ada. Silence. "Nobody", says Ben. "It's done by the script. At night." "And who checks whether it has?" Silence again.
Ada fetches a corkboard and forty cards. On each one stands a café. "New rule. Whoever begins one takes the card, and writes on it: *Ben, back by 3:20*. Whoever has finished puts it into the box, **in the same movement** in which the statement goes into the envelope. And if it is 3:21, and the card is not in the box?"
"Then I have fallen asleep", says Ben.
"Then somebody else takes the card. And if you wake up afterwards?" Ben thinks for a long time. "Then I'm not allowed to put it into the box any more. It isn't my card now." "You've just invented a distributed system", says Ada.
```

```guess
? A worker calculates a statement, saves it, and is then to mark the job as done. Between these two steps, the power fails. What happens after the restart?
- Nothing, the statement exists after all
+ The job is not marked, so it is done again: two statements
- The database notices it
! Unless both steps are **one**: saving and marking in the same transaction. This is the most important line on this page.
```

## The basics first

### What is a job system?

Some work does not have to be done at once, while the guest is waiting: calculating a statement, sending an email, converting a picture. The program writes down a **job**, says "thank you, we'll take care of it", and somebody else does it later. This somebody is called a **worker**. There may be many of them, on several computers.

You know queues from [gRPC and message queues](/programming/rust/41-grpc-and-queues/). A job system is a queue with a memory:

| Question | Answer |
| --- | --- |
| What has to be done? | A row in a table |
| Who is doing it? Until when? | A **lease** in this row |
| It has failed. And now? | Again, after a pause. After 5 attempts: "dead", a person has a look |
| Every night at 3? | A **schedule** that makes jobs |
| Was it done? When? Why not? | Look into the table |

### Why a table in the database?

There are special programs for queues. But if your data are in PostgreSQL anyway, a table there has an unbeatable advantage: **the job and the data live in the same place**, so they can change in the same transaction. If the order is rolled back, the job for its receipt has never existed. If the job is done, its result is there. No in between.

```scene
title The way of a card
o person 0,1.2 "Order" "writes the job"
t db 40,1.2 "Table jobs" ""
w1 gear 80,0 "Worker 1" ""
w2 gear 80,2.4 "Worker 2" ""
o -- t
t -- w1
t -- w2
step A job is written: waiting. | o>t "statement, café 7" blue | t
step Worker 1 takes it: running, attempt 1, lease until 3:20. | t>w1 "attempt 1" blue | w1
step Worker 1 disappears. No message, no error. Nothing. | w1>t "..." red | w1
step 3:21. The lease has run out. Worker 2 takes the job: attempt 2. | t>w2 "attempt 2" orange | w2
step Worker 2 saves the statement and "done" in one transaction. | w2>t "statement + done" green | t
step Worker 1 wakes up and wants to finish. But the table says attempt 2. Refused, everything of worker 1 is rolled back. | w1>t "attempt 1? no" red | t
```

:::tip[First visit?]
Read the basics, "Lending", and "Work and receipt together". Then the worked example, in which you shoot at the workers. You will need these three ideas in every larger program, in whatever language.
:::

## Why this matters

On 17 June 2012, a Sunday, a program at the British bank RBS was updated. Not the bank software itself, only the one that starts the **nightly jobs** in the right order: bookings, interest, balances. When there were problems, the update was removed again. Nobody had tested whether the old version could deal with what the new one had left behind. It could not.

From 20 June on, the jobs no longer ran through. What was not booked during one night was missing in the next one. More than **6.5 million customers** were concerned: wrong balances, late mortgage payments, no wages. It took several weeks. The authorities imposed fines of 56 million pounds together.

The job system is the inconspicuous program in the background on which everything hangs. It has to know at any time: what has been done, what hasn't, and what may be done **once more**.

## Objectives

After this page you can:

- build a queue in PostgreSQL that distributes jobs to many workers without disputes
- recognise dead workers with leases, and lock out those who come back
- make the effect of a job happen exactly once, and say when that is impossible
- plan repetitions, pauses, and an end
- start schedules in several workers at the same time without doing anything twice
- stop workers without losing work

## Prerequisites

- [Databases](/programming/rust/39-databases/): transactions, `FOR UPDATE`, sqlx, `#[sqlx::test]`
- [gRPC and message queues](/programming/rust/41-grpc-and-queues/): "at least once"
- [Async in depth](/programming/rust/33-async-in-depth/): `select!`, `JoinSet`, cancelling

## Mental model

A job is a small state machine, and each arrow is exactly **one** `UPDATE`:

```mermaid
stateDiagram-v2
  [*] --> waiting: add
  waiting --> running: take, attempt + 1
  running --> done: done, together with the work
  running --> waiting: failed, with a pause
  running --> waiting: lease has run out
  running --> dead: fifth attempt
  dead --> waiting: a person decides
```

## In depth

### The table

```bash
docker run --rm -d --name rust-pg -e POSTGRES_PASSWORD=beans -p 127.0.0.1:55432:5432 postgres:18 > /dev/null
until docker exec rust-pg pg_isready -q -h 127.0.0.1; do sleep 0.2; done

cargo new nightshift -q
cd nightshift
mkdir migrations tests
cargo add anyhow rand serde_json tracing tracing-subscriber -q
cargo add tokio-util --features rt -q
cargo add tokio --features full -q
cargo add sqlx --features runtime-tokio,postgres,macros,migrate,json -q
```

```sql title="migrations/1_jobs.sql"
CREATE TABLE jobs (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind        text        NOT NULL,
    payload     jsonb       NOT NULL,
    -- Whoever gives the same key twice gets only one job.
    key         text        UNIQUE,
    state       text        NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting', 'running', 'done', 'dead')),
    run_at      timestamptz NOT NULL DEFAULT now(),
    attempt     int         NOT NULL DEFAULT 0,
    lease_until timestamptz,
    error       text
);
-- Small and fast, however many finished jobs there are.
CREATE INDEX jobs_waiting ON jobs (run_at, id) WHERE state = 'waiting';
CREATE INDEX jobs_running ON jobs (lease_until) WHERE state = 'running';

CREATE TABLE schedules (
    name    text        PRIMARY KEY,
    kind    text        NOT NULL,
    payload jsonb       NOT NULL,
    every   interval    NOT NULL CHECK (every > '0'),
    next_at timestamptz NOT NULL
);

-- Wakes the workers as soon as the transaction with the new job is through.
CREATE FUNCTION jobs_wake() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_notify('jobs', '');
    RETURN NULL;
END $$;
CREATE TRIGGER jobs_wake AFTER INSERT ON jobs FOR EACH STATEMENT EXECUTE FUNCTION jobs_wake();
```

- **`key ... UNIQUE`:** whoever adds a job gives it a name, "statement January 7" for example. The second time, nothing happens. So the one who *orders* may also repeat without harm.
- **`WHERE state = 'waiting'` at the index:** a *partial* index. After a year, there are 5 million finished jobs in the table, and 12 waiting ones. The index contains only the 12.
- **`pg_notify`** rings a bell for everybody who is listening. It only rings when the transaction is through.
- **No column "worker name"** is needed for the logic. (For people it would be nice.)

### Lending

Ten workers ask at the same time for the oldest job. All of them find the same one. What now?

- Without a lock: all ten do it.
- With `FOR UPDATE`: nine wait until the first one has finished. In a line. For nothing.
- With `FOR UPDATE SKIP LOCKED`: whoever finds a locked row **skips** it and takes the next one.

```rust title="src/queue.rs"
//! The table and the rules. Every function is one statement or one transaction.
use serde_json::Value;
use sqlx::{PgExecutor, PgPool, PgTransaction, Result};
use std::time::Duration;

/// After so many attempts, a job is dead. Then a person has to look at it.
pub const ATTEMPTS: i32 = 5;

#[derive(Clone, Debug, PartialEq, sqlx::FromRow)]
pub struct Job {
    pub id: i64,
    pub kind: String,
    pub payload: Value,
    /// Counts up with every start. It is also the proof that this start is still the valid one.
    pub attempt: i32,
}

/// Works on a pool, or in your own transaction. `None`: there is already a job with this key.
pub async fn add(
    db: impl PgExecutor<'_>,
    kind: &str,
    payload: Value,
    key: Option<&str>,
) -> Result<Option<i64>> {
    sqlx::query_scalar(
        "INSERT INTO jobs (kind, payload, key) VALUES ($1, $2, $3)
         ON CONFLICT (key) DO NOTHING RETURNING id",
    )
    .bind(kind)
    .bind(payload)
    .bind(key)
    .fetch_optional(db)
    .await
}

/// Lends out jobs that are due. Several workers never get the same one.
pub async fn take(db: &PgPool, most: i64, lease: Duration) -> Result<Vec<Job>> {
    sqlx::query_as(
        "UPDATE jobs SET state = 'running', attempt = attempt + 1, lease_until = now() + $2
         WHERE id IN (
             SELECT id FROM jobs WHERE state = 'waiting' AND run_at <= now()
             ORDER BY run_at, id LIMIT $1
             FOR UPDATE SKIP LOCKED)
         RETURNING id, kind, payload, attempt",
    )
    .bind(most)
    .bind(lease)
    .fetch_all(db)
    .await
}

/// "I'm still working on it." `false`: the job is no longer yours. Stop at once.
pub async fn extend(db: &PgPool, job: &Job, lease: Duration) -> Result<bool> {
    let query = sqlx::query(
        "UPDATE jobs SET lease_until = now() + $3
         WHERE id = $1 AND attempt = $2 AND state = 'running'",
    );
    Ok(query.bind(job.id).bind(job.attempt).bind(lease).execute(db).await?.rows_affected() == 1)
}

/// Belongs into the same transaction as the work itself. `false`: the job is no longer yours.
pub async fn done(work: &mut PgTransaction<'_>, job: &Job) -> Result<bool> {
    let query = sqlx::query(
        "UPDATE jobs SET state = 'done', lease_until = NULL, error = NULL
         WHERE id = $1 AND attempt = $2 AND state = 'running'",
    );
    Ok(query.bind(job.id).bind(job.attempt).execute(&mut **work).await?.rows_affected() == 1)
}

/// Puts the job back, with a pause that grows. Or it is dead.
pub async fn failed(db: &PgPool, job: &Job, error: &str) -> Result<()> {
    let pause = pause(job.attempt, rand::random());
    let query = sqlx::query(
        "UPDATE jobs SET state = CASE WHEN attempt >= $3 THEN 'dead' ELSE 'waiting' END,
             run_at = now() + $4, lease_until = NULL, error = $5
         WHERE id = $1 AND attempt = $2 AND state = 'running'",
    );
    query.bind(job.id).bind(job.attempt).bind(ATTEMPTS).bind(pause).bind(error).execute(db).await.map(drop)
}

/// 1 s, 2 s, 4 s ... at most an hour, and of that between half and all, so that not all come back together.
pub fn pause(attempt: i32, chance: f64) -> Duration {
    let full = 2f64.powi(attempt - 1).min(3600.0);
    Duration::from_millis((full * (0.5 + chance / 2.0) * 1000.0) as u64)
}

/// Jobs whose worker has not been heard from any more. Gives their number.
pub async fn rescue(db: &PgPool) -> Result<u64> {
    let query = sqlx::query(
        "UPDATE jobs SET state = CASE WHEN attempt >= $1 THEN 'dead' ELSE 'waiting' END,
             run_at = now(), lease_until = NULL, error = 'the worker has disappeared'
         WHERE state = 'running' AND lease_until < now()",
    );
    Ok(query.bind(ATTEMPTS).execute(db).await?.rows_affected())
}

/// Makes jobs out of the schedules that are due. May run in all workers at the same time.
pub async fn tick(db: &PgPool) -> Result<usize> {
    let mut all = db.begin().await?;
    let due: Vec<(String, String, Value, String)> = sqlx::query_as(
        "SELECT name, kind, payload, name || ' ' || next_at::text FROM schedules
         WHERE next_at <= now() FOR UPDATE SKIP LOCKED",
    )
    .fetch_all(&mut *all)
    .await?;
    for (name, kind, payload, key) in &due {
        add(&mut *all, kind, payload.clone(), Some(key)).await?;
        // After a long break, one job is enough. It does not have to catch up on all of them.
        sqlx::query(
            "UPDATE schedules SET next_at = next_at + every * ceil(
                 extract(epoch FROM now() - next_at) / extract(epoch FROM every) + 0.000001)
             WHERE name = $1",
        )
        .bind(name)
        .execute(&mut *all)
        .await?;
    }
    all.commit().await?;
    Ok(due.len())
}
```

Go through it function by function. Each one is short, but nearly every word carries weight:

- **`add(db: impl PgExecutor)`** accepts a pool **or** a transaction. This is the outbox from page [41](/programming/rust/41-grpc-and-queues/), without an outbox.
- **`take`** marks and gets in one statement. The lease is given by the clock of the **database** (`now()`), never by that of the worker. There is only one clock that counts.
- **`attempt = $2`** stands in `extend`, `done` and `failed`. The number is a **fencing token**: a kind of pass that becomes invalid as soon as somebody gets a newer one. Without it, a worker that had been asleep could close somebody else's job.
- **`failed`** calculates the pause: 1 s, 2 s, 4 s ... Half of it is random. Otherwise, a hundred jobs that failed together (the mail server was gone) would all come back in the same second.

```fact
Why can a worker "sleep" at all? A virtual machine is moved to another host. A laptop lid closes. The kernel has no memory left and swaps. A garbage collector stops the whole program: with very large Java programs, this has already taken minutes. The program itself notices nothing of it: for it, two instructions follow each other directly.
```

### Work and receipt together

What does "exactly once" mean? The work can be **started** several times, you can't prevent that. But its **effect** can happen once, if it is in the same database: work and `done` in one transaction. Either both or neither.

And if the effect is outside, an email or a payment for example? Then there is always a gap. For this, give the other side an **idempotency key**: "payment for job 4711". If it comes again, the other side knows it already. (Each good payment service offers this. You know it from [HTTP clients](/programming/rust/37-http-clients/).) With email, there is no such thing. There you must choose: rather twice, or rather not at all.

```rust title="src/worker.rs"
use crate::queue::{self, Job};
use anyhow::{Context, bail};
use sqlx::postgres::PgListener;
use sqlx::{PgPool, PgTransaction};
use std::sync::Arc;
use std::time::Duration;
use tokio::task::JoinSet;
use tokio::time::{MissedTickBehavior, interval, sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::AbortOnDropHandle;

/// The work itself. Everything that is written with `work` counts only if the job is finished.
pub trait Work: Send + Sync + 'static {
    fn run(&self, job: &Job, work: &mut PgTransaction<'_>)
    -> impl Future<Output = anyhow::Result<()>> + Send;
}

#[derive(Clone, Copy)]
pub struct Settings {
    /// So many jobs at the same time.
    pub hands: usize,
    pub lease: Duration,
    /// Look into the table at least this often, also if nobody has called.
    pub look: Duration,
    /// When stopping: how long the running jobs may still take.
    pub end: Duration,
}

/// Runs until `stop`, and then finishes what it has begun.
pub async fn run(
    db: PgPool,
    work: impl Work,
    settings: Settings,
    stop: CancellationToken,
) -> anyhow::Result<()> {
    let work = Arc::new(work);
    let mut bell = PgListener::connect_with(&db).await?;
    bell.listen("jobs").await?;
    let mut look = interval(settings.look);
    look.set_missed_tick_behavior(MissedTickBehavior::Delay);
    let mut running = JoinSet::new();

    while !stop.is_cancelled() {
        let free = settings.hands - running.len();
        if free > 0 {
            // A short failure of the database is no reason to die.
            match queue::take(&db, free as i64, settings.lease).await {
                Ok(jobs) => {
                    for job in jobs {
                        running.spawn(one(db.clone(), work.clone(), job, settings.lease));
                    }
                }
                Err(error) => tracing::error!(%error, "can't fetch any jobs"),
            }
        }
        tokio::select! {
            _ = running.join_next(), if !running.is_empty() => {}
            _ = bell.recv(), if running.len() < settings.hands => {}
            _ = look.tick() => {
                let care = async { anyhow::Ok((queue::rescue(&db).await?, queue::tick(&db).await?)) };
                match care.await {
                    Ok((0, _)) => {}
                    Ok((lost, _)) => tracing::warn!(lost, "taken over from dead workers"),
                    Err(error) => tracing::error!(%error, "can't look after the table"),
                }
            }
            _ = stop.cancelled() => {}
        }
    }
    let rest = async { while running.join_next().await.is_some() {} };
    if timeout(settings.end, rest).await.is_err() {
        // Their leases run out, and somebody else takes over.
        tracing::warn!("some jobs were not finished in time");
    }
    Ok(())
}

/// One job, from the start to the entry in the table.
async fn one<W: Work>(db: PgPool, work: Arc<W>, job: Job, lease: Duration) {
    let (inner_db, inner_job) = (db.clone(), job.clone());
    // A task of its own, so that a panic does not take the worker with it. But it ends when we end.
    let mut task = AbortOnDropHandle::new(tokio::spawn(async move {
        let mut transaction = inner_db.begin().await?;
        work.run(&inner_job, &mut transaction).await?;
        if !queue::done(&mut transaction, &inner_job).await? {
            bail!("the job belongs to somebody else by now"); // and everything is rolled back
        }
        transaction.commit().await.context("commit")
    }));
    let lost = async {
        loop {
            sleep(lease / 3).await;
            match timeout(lease / 3, queue::extend(&db, &job, lease)).await {
                Ok(Ok(true)) => {}
                Ok(Ok(false)) => return,
                problem => tracing::warn!(id = job.id, ?problem, "can't extend"),
            }
        }
    };
    let result = tokio::select! {
        result = &mut task => result,
        () = lost => {
            tracing::warn!(id = job.id, "somebody else has it, stopping");
            return; // and with it goes the task
        }
    };
    let error = match result {
        Ok(Ok(())) => return,
        Ok(Err(error)) => format!("{error:#}"),
        Err(panic) => format!("{panic}"),
    };
    tracing::warn!(id = job.id, attempt = job.attempt, error, "failed");
    if let Err(error) = queue::failed(&db, &job, &error).await {
        // No matter: the lease runs out.
        tracing::error!(id = job.id, %error, "can't note the failure");
    }
}
```

- **`trait Work`** gets the transaction handed to it: `work: &mut PgTransaction`. That is an invitation in the signature: write **with this**, then it counts together.
- **Two tasks per job:** one works, the other one extends the lease every third of its time. If it hears "no longer yours", it breaks off the work. The transaction is dropped, and with it everything is rolled back.
- **`tokio::spawn` for the work:** a panic becomes a `JoinError`, and thus an ordinary failure. The worker lives on. But a spawned task goes on running, even if nobody is waiting for it any more. `AbortOnDropHandle` prevents that: if we are dropped, it ends as well.
- **The bell, and additionally a look every now and then.** Notifications can get lost, for example when the connection has just been interrupted. So the bell is only for speed. Correctness comes from looking.
- **`rescue` and `tick` run in every worker.** Nobody is the boss, so nobody can fail as the boss. The database sorts it out.

### Schedules

"Every night at 3" sounds simple, until three workers all look at the clock at 3. `tick` solves it in the same way: whoever gets the row makes the job **and** moves `next_at` on, in one transaction. All the others skip it. The key `night 2027-01-04 03:00` is a second belt.

And if the whole system was down for a week? Should seven jobs start then? It depends on the job. "Clear away" is enough once. "Statement of the day" is needed for each day. Ours: once, and the next time in the future. The important thing is that you **decided** it.

One warning for people with calendars: in the night in which the clocks change, 2:30 exists twice, or not at all. So plan nightly work in UTC, or not between 1 and 3.

## Worked example

The nightly statements. Café 13 has a problem.

```sql title="migrations/2_statements.sql"
CREATE TABLE statements (
    cafe  int  NOT NULL,
    month text NOT NULL,
    made  timestamptz NOT NULL DEFAULT now()
);
```

On purpose **without** `UNIQUE (cafe, month)`: if anything is done twice, we want to see it.

```rust title="src/main.rs"
use anyhow::{Context, bail};
use nightshift::queue::{self, Job};
use nightshift::worker::{Settings, Work, run};
use serde_json::json;
use sqlx::postgres::PgPoolOptions;
use sqlx::{PgPool, PgTransaction};
use std::time::Duration;
use tokio::signal::unix::{SignalKind, signal};
use tokio_util::sync::CancellationToken;
use tracing::Level;

const HANDS: usize = 4;

struct Office;

impl Work for Office {
    async fn run(&self, job: &Job, work: &mut PgTransaction<'_>) -> anyhow::Result<()> {
        match job.kind.as_str() {
            "statement" => {
                let cafe = job.payload["cafe"].as_i64().context("no café")? as i32;
                let month = job.payload["month"].as_str().context("no month")?;
                tokio::time::sleep(Duration::from_millis(300)).await; // a lot to calculate
                if cafe == 13 {
                    bail!("the turnover of café 13 is missing");
                }
                let query = sqlx::query("INSERT INTO statements (cafe, month) VALUES ($1, $2)");
                query.bind(cafe).bind(month).execute(&mut **work).await?;
            }
            other => bail!("nobody here can do \"{other}\""),
        }
        Ok(())
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt()
        .without_time()
        .with_target(false)
        .with_ansi(false)
        .with_max_level(Level::WARN)
        .init();
    let url = std::env::var("DATABASE_URL").context("DATABASE_URL is missing")?;
    let db = PgPoolOptions::new().max_connections(2 * HANDS as u32 + 2).connect(&url).await?;
    sqlx::migrate!().run(&db).await?;

    let arguments: Vec<String> = std::env::args().skip(1).collect();
    match arguments.iter().map(String::as_str).collect::<Vec<_>>()[..] {
        ["order", month] => order(&db, month).await,
        ["work"] => {
            let stop = CancellationToken::new();
            let mut end = signal(SignalKind::terminate())?;
            let ending = stop.clone();
            tokio::spawn(async move {
                end.recv().await;
                ending.cancel();
            });
            let settings = Settings {
                hands: HANDS,
                lease: Duration::from_secs(2),
                look: Duration::from_millis(500),
                end: Duration::from_secs(10),
            };
            run(db, Office, settings, stop).await
        }
        ["look"] => look(&db).await,
        _ => bail!("usage: nightshift order MONTH | work | look"),
    }
}

/// One statement for each café. Whoever calls this twice does no harm.
async fn order(db: &PgPool, month: &str) -> anyhow::Result<()> {
    let mut all = db.begin().await?;
    let mut new = 0;
    for cafe in 1..=40 {
        let key = format!("statement {month} {cafe}");
        let payload = json!({ "cafe": cafe, "month": month });
        new += queue::add(&mut *all, "statement", payload, Some(&key)).await?.iter().count();
    }
    all.commit().await?;
    println!("{new} new jobs");
    Ok(())
}

async fn look(db: &PgPool) -> anyhow::Result<()> {
    let states: Vec<(String, i64)> =
        sqlx::query_as("SELECT state, count(*) FROM jobs GROUP BY state ORDER BY state")
            .fetch_all(db)
            .await?;
    let (all, different): (i64, i64) =
        sqlx::query_as("SELECT count(*), count(DISTINCT (cafe, month)) FROM statements")
            .fetch_one(db)
            .await?;
    println!("jobs: {states:?}, statements: {all}, of these different: {different}");
    Ok(())
}
```

```bash
printf 'pub mod queue;\npub mod worker;\n' > src/lib.rs
cargo build -q
export DATABASE_URL=postgres://postgres:beans@127.0.0.1:55432/postgres
target/debug/nightshift order 2027-01
target/debug/nightshift order 2027-01
target/debug/nightshift look
```

```text
40 new jobs
0 new jobs
jobs: [("waiting", 40)], statements: 0, of these different: 0
```

Ordered twice, but only 40 jobs. Now three workers, with 4 hands each. In the middle of the work, we shoot down the first one:

```bash
export DATABASE_URL=postgres://postgres:beans@127.0.0.1:55432/postgres
N=target/debug/nightshift
$N work & one=$!
$N work & two=$!
$N work & three=$!
sleep 0.7
kill -9 $one; wait $one 2> /dev/null
$N look
echo "--- the leases of the dead worker run out"
sleep 3
$N look
echo "--- and some time later"
sleep 14
$N look
kill $two $three; wait
```

```text title="Example run"
jobs: [("done", 14), ("running", 12), ("waiting", 14)], statements: 14, of these different: 14
--- the leases of the dead worker run out
 WARN taken over from dead workers lost=4
 WARN failed id=13 attempt=2 error="the turnover of café 13 is missing"
jobs: [("done", 39), ("waiting", 1)], statements: 39, of these different: 39
--- and some time later
 WARN failed id=13 attempt=3 error="the turnover of café 13 is missing"
 WARN failed id=13 attempt=4 error="the turnover of café 13 is missing"
 WARN failed id=13 attempt=5 error="the turnover of café 13 is missing"
jobs: [("dead", 1), ("done", 39)], statements: 39, of these different: 39
```

Three things to see:

1. When the worker died, twelve jobs were "running", four of them with it. Nobody has cancelled those. After 2 seconds, their lease was over, and another worker reported: "taken over from dead workers, lost=4".
2. In the end: 39 statements, **39 different ones**. Not one twice, not one missing.
3. Café 13 has failed five times, with growing pauses, and is now **dead**. It does not disappear quietly. It stands there with its reason and waits for a person.

What does the person do in the morning?

```bash
docker exec rust-pg psql -U postgres -c "SELECT id, payload, attempt, error FROM jobs WHERE state = 'dead'"
docker exec rust-pg psql -U postgres -c "UPDATE jobs SET state = 'waiting', attempt = 0, run_at = now() WHERE state = 'dead'"
docker stop rust-pg > /dev/null
```

```text
 id |             payload              | attempt |               error                
----+----------------------------------+---------+------------------------------------
 13 | {"cafe": 13, "month": "2027-01"} |       5 | the turnover of café 13 is missing
(1 row)

UPDATE 1
```

First repair the cause, then set it back. A `SELECT` as the control centre: this is what makes a table so pleasant.

**What you should remember:** Lend instead of giving away. Whoever does not report loses the lease, and whoever has lost it may not finish any more. Effect and receipt in one transaction. And whatever fails for good must lie somewhere where a person will find it.

## Demo lab

In `src/queue.rs`, four functions are empty: `take`, `done`, `failed`, `rescue`. The worker and the tests are finished.

```bash norun
docker run --rm -d --name rust-pg -e POSTGRES_PASSWORD=beans -p 127.0.0.1:55432:5432 postgres:18
export DATABASE_URL=postgres://postgres:beans@127.0.0.1:55432/postgres
./56-job-system/setup.sh
cd ~/rust-labs/56-job-system
cargo test
```

The queen of the tests is `each_job_has_its_effect_exactly_once`: 100 jobs, each one fails or panics now and then, and every few moments the worker loses its power. In the end there must be exactly 100 statements.

## Exercises

### Recall

1. What does `SKIP LOCKED` do?
2. What is a fencing token, and what is it with us?
3. Why does a worker extend its lease, instead of simply getting a long one?

<details>
<summary>Solutions</summary>

1. Rows that somebody else has locked are skipped, instead of waiting for them.
2. A number that grows with each lending. Whoever comes with an older one is refused. With us: `attempt`.
3. With a long lease, it takes long until somebody notices a death. With a short one that is extended, the reaction is quick, and work may take as long as it wants.

</details>

### Apply

1. Give jobs a `priority int`. What do you change?
2. Write `add_later(.., run_at)`: "remind the café in three days".
3. Finished jobs are to be deleted after 30 days. With which part of the system do you do that?

<details>
<summary>Solutions</summary>

1. The column, the index `(priority DESC, run_at, id) WHERE state = 'waiting'`, and `ORDER BY priority DESC, run_at, id` in `take`. Warning: unimportant ones may now wait for ever. A remedy is to let the priority grow with the waiting time.
2. An additional column in the `INSERT`: `run_at`. `take` already looks at it. Attention: the bell rings at the wrong time. No harm is done, because `look` comes regularly.
3. With itself: a schedule "clear away", every day, and in the work: `DELETE FROM jobs WHERE state = 'done' AND run_at < now() - interval '30 days'`. With millions of rows in portions of 10,000.

</details>

### Troubleshoot

1. All jobs are waiting, the workers are running, and nothing happens. Where do you look?
2. A job takes an hour, and since it was introduced, the whole database has become slower and slower. Why?
3. Every Monday at 9 the mail provider reports "too many requests" and blocks you.

<details>
<summary>Solutions</summary>

1. `SELECT kind, run_at, attempt, error FROM jobs WHERE state = 'waiting' ORDER BY run_at LIMIT 5`. Is `run_at` in the future (all in their pause after a failure)? Then stands the reason in `error`. Otherwise in `pg_stat_activity`: does somebody hold a lock? And are the workers connected to the *same* database?
2. The work holds a transaction open for an hour. PostgreSQL can't clear away old versions of rows during that time, in all tables. So long work: without a transaction, and at the end a short one for result and `done`. Or divided into many small jobs.
3. Too many hands at the same time. Give this kind of job its own limit: a `Semaphore` in the worker for one process, for several processes a small table with the permitted number, or a separate queue with few hands.

</details>

### Design

1. One café orders 50,000 pictures to be converted. All the others wait for hours behind it. What do you do?
2. "First calculate, then make a PDF, then send." How do you build chains?
3. When does a table no longer suffice?

<details>
<summary>Solutions</summary>

1. Fairness: take at most n running jobs per café (`tenant`). In `take`, sort by `row_number() OVER (PARTITION BY tenant ORDER BY id)` instead of `run_at`: everybody's first one, then everybody's second one.
2. Each step adds the next job, in the same transaction in which it finishes itself. So the chain can stop at any place, but never break. For many branches, with waiting for people, there are special systems such as Temporal. They do exactly this, only more comfortably.
3. From some thousands of jobs per second on, or if thousands of workers keep asking. Then NATS, Kafka, SQS. But first measure: most systems never get there.

</details>

## Break-fix scenario

Time limit: 30 minutes. `./56-job-system/break.sh`, then `~/rust-labs/56-job-system-broken`.

**The message:** "After the restart last night, four cafés have two statements. And one job stands on *done*, although the worker says that it was still in the middle of it."

<details>
<summary>Solution</summary>

1. `each_job_has_its_effect_exactly_once` counts more than 100. In `worker.rs`, the transaction is committed **first**, and after that `done` is noted in a second one. Between these two lines lies the power cut. Repair: `done` with the same transaction, then one `commit`.
2. `whoever_was_thought_dead_may_not_finish`: the old worker may close the job of the new one. In `done` stands `WHERE id = $1 AND state = 'running'`, without `attempt`. "Running" is true, only not with him. Repair: compare `attempt` as well.
3. Lesson: for each step ask, "what if this line is the last one?" And: "what if I have been asleep for a minute before this line?"

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Which addition to FOR UPDATE makes workers take the next job, instead of waiting for a locked one?
= SKIP LOCKED | skip locked
! Without it, all of them stand in a line.

? A worker does not report any more. How does the system notice?
- It sends a message when it dies
+ Its lease runs out
- The database calls it
! Dead ones send no messages. So only silence counts.

? The worker was only asleep, and wants to finish afterwards. What prevents that?
+ The attempt number no longer matches
- The state is no longer running
- Nothing
! The state can very well be running, but with somebody else.

? How does the effect of a job happen exactly once?
- With a lock on the computer
+ Result and "done" are in the same transaction
- By trying only once
! Starting several times is allowed, the effect counts once.

? What do you give to an external payment service so that nothing is paid twice?
= idempotency key | idempotency-key | an idempotency key | Idempotency-Key
! The same key means: the same payment.

? Why is part of the pause random?
- To make it unpredictable for attackers
+ So that jobs that failed together don't all come back together
- Because the clock is not exact
! This is called jitter.

? What happens after the fifth failure?
- The job is deleted
- It starts again immediately
+ It becomes dead and stays there with its error
! A person has to look at it.

? Three workers run the schedule at the same time. How many jobs come into being at 3 o'clock?
= 1 | one
! One gets the row, the others skip it.

? Whose clock decides when a lease ends?
- That of the worker
+ That of the database
- That of the one who added the job
! Clocks of different computers are never the same.

? Why does the worker also look into the table without a notification?
+ Because notifications can get lost
- Because it is faster
- Because PostgreSQL requires it
! The bell is for speed, looking is for correctness.
```

## Common mistakes

- Noting "done" after the commit of the work, or before it.
- A lease without extension that is shorter than the longest work.
- Repeating for ever. A job that can never work blocks a hand until eternity.
- Throwing away errors. "failed" without a reason helps nobody at night.
- Putting large data into the `payload`. Better the number of the order: at the time of the work, its contents may have changed anyway.
- Changing the form of the `payload` while old jobs are still waiting. The new program must be able to read the old ones.

## In production

Finished ones for Rust with PostgreSQL: `apalis`, `sqlxmq`, `graphile_worker`, or `pgmq` as an extension of the database. With what you know now, you can judge them: do they extend leases? Do they have fencing? Can you add a job in your own transaction?

Three numbers belong on the wall ([Metrics](/programming/rust/40-observability/)):

- **Age of the oldest waiting job.** Better than the number of waiting ones: 10,000 quick ones are nothing, a single one from yesterday is an alarm.
- Dead jobs.
- For each schedule: when did it last **succeed**? Raise the alarm if that is too long ago. Because a job that never starts reports no error. This is exactly what happened at 3:07 in the café.

## The same idea in other languages

| Language | What it looks like there |
| --- | --- |
| Python | Celery and RQ, or by yourself: [A job queue](/programming/python/42-job-queue/). The rules are word for word the same |
| Go | River (also on PostgreSQL), [the job scheduler of the Go course](/programming/go/45-job-scheduler/) |
| Ruby | Sidekiq, and GoodJob on PostgreSQL |
| Kubernetes | `Job` and `CronJob`: a pod as an attempt, `backoffLimit` as the number of repetitions |

## Oral questions

1. Explain to Ben why he may not put the card into the box after waking up. (See [Lending](#lending))
2. What does "exactly once" really mean, and when can't it be had? ([Work and receipt together](#work-and-receipt-together))
3. What happens step by step when a worker dies? ([The basics first](#why-a-table-in-the-database))
4. How do several workers run the same schedule without a boss? ([Schedules](#schedules))
5. Which three numbers do you watch in a job system? ([In production](#in-production))

## Cheat sheet

| Goal | Way |
| --- | --- |
| Lend | `UPDATE .. WHERE id IN (SELECT .. FOR UPDATE SKIP LOCKED) RETURNING ..` |
| Only once by name | `key UNIQUE`, `ON CONFLICT (key) DO NOTHING` |
| Lease | `lease_until = now() + $1`, extend at a third |
| Lock out sleepers | `WHERE id = $1 AND attempt = $2` |
| Effect once | work and `done` in one transaction |
| Wake up | `pg_notify` and `PgListener`, plus a look now and then |
| Pause | `2^(n-1)` seconds, half of it random, with a maximum |
| Fast in spite of history | `CREATE INDEX .. WHERE state = 'waiting'` |

## Primary sources

- [FCA: fine for RBS, NatWest and Ulster Bank](https://www.fca.org.uk/news/press-releases/fca-fines-rbs-natwest-and-ulster-bank-ltd-42m-for-it-failures)
- [PostgreSQL: SELECT, the section about SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html) and [NOTIFY](https://www.postgresql.org/docs/current/sql-notify.html)
- [Martin Kleppmann: How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html), about sleepers and fencing tokens
- [Google SRE Book: Distributed Periodic Scheduling with Cron](https://sre.google/sre-book/distributed-periodic-scheduling/)
- [AWS: Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)

```next
win A night shift that nobody has to supervise: it can fall asleep, crash and burn, and in the morning everything is there exactly once.
hook "Forty cafés", says Zoë. "Each one has a till server, a database, a backup, an address." She counts on her fingers. "And yesterday, somebody deleted the server of café 9 by mistake. By hand." She looks at Lena. "I don't want to say *how* any more. I want to write on a slip: *there shall be a café 9*. And then somebody runs around, day and night, and sees to it that it's true."
/programming/rust/57-kubernetes-operator/ | A Kubernetes operator
```
