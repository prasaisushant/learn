# A bank for coffee points

This lab needs PostgreSQL. With Docker:

    docker run --rm -d --name rust-pg -e POSTGRES_PASSWORD=beans -p 127.0.0.1:55432:5432 postgres:18
    export DATABASE_URL=postgres://postgres:beans@127.0.0.1:55432/postgres

When you have finished: `docker stop rust-pg`.

The tables are in `migrations/`. Fill in `src/lib.rs`:

1. `open(customer, points)`: a new account. `false` if the number is taken already.
2. `balance(customer)`: `None` if there is no such customer.
3. `transfer(key, wish)`:
   - 0 or fewer points, or sender = receiver: `Nonsense`.
   - One of the two does not exist: `NobodyThere`.
   - This key has already been done: `KnownAlready`, and nothing changes.
   - Too few points: `NotEnough`. The key is then **not** used up.
   - Otherwise: `Done`, both accounts and the row in `transfers` in one transaction.
   - All of this must also hold when 100 transfers run at the same time, in both directions.
4. `history(customer, limit)`: the newest first.

`cargo test open`, `cargo test transfers` and so on run a part of the tests.
