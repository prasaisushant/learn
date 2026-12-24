# A job queue on PostgreSQL

You need a database:

    docker run --rm -d --name rust-pg -e POSTGRES_PASSWORD=beans -p 127.0.0.1:55432:5432 postgres:18
    export DATABASE_URL=postgres://postgres:beans@127.0.0.1:55432/postgres

In `src/queue.rs`, four functions are empty. The table is in `migrations/1_jobs.sql`, the worker is finished.

- `take(db, most, lease)`: lends out up to `most` jobs that are waiting and due, the oldest first. They become `running`, `attempt` grows by 1, `lease_until` is now + `lease`. Several workers may never get the same job, and may not wait for each other.
- `done(work, job)`: in the given transaction, the job becomes `done`. But only if it still belongs to this attempt. The answer says whether it did.
- `failed(db, job, error)`: back to `waiting`, with the error, and with `run_at` after the pause (`pause(..)`). Or `dead`, if that was attempt number `ATTEMPTS`. Again only for this attempt.
- `rescue(db)`: all running jobs whose lease has run out go back to `waiting` (or `dead` after the last attempt), with the error "the worker has disappeared". Gives their number.

Test: `cargo test`. Take the clock of the database (`now()`), never your own.

Hint: a `Duration` can be bound to a parameter directly, it becomes an `interval`. `CASE WHEN .. THEN .. ELSE .. END` chooses a state.
