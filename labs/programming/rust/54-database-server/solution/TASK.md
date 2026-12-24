# A server that speaks the language of Redis

Two places are empty:

- `src/resp.rs`, `measure(buffer)`: where does each text of the first request begin and end (places in the buffer), and how long is the whole request? A request is `*COUNT CRLF`, then for each text `$LENGTH CRLF`, the bytes, `CRLF`. The function `number` reads a sign with a number, and moves on.
  - `Ok(None)` if not everything has arrived yet.
  - `Nonsense("invalid number of texts")` for 0 texts or more than `MOST_TEXTS`.
  - `Nonsense("request too long")` as soon as it is certain that the request goes beyond `LONGEST` bytes. Say this **before** the bytes have arrived.
  - `Nonsense("the length does not fit the text")` if there is no CRLF after a text.
- `src/keeper.rs`, `Keeper::run(jobs)`: wait for at least one job, and take along up to 1,000 that are already there. Carry out all their requests (`carry_out` appends the answer and, for changes, the log). As soon as the answer of a guest has `LARGE` bytes, the remaining requests go back as `rest`. Then write the log of the whole group with one `sync_data`. Only then send the answers. A guest who has gone is not an error. If the log can't be written, end with an error, without answers. End when nobody can send any more.

Test: `cargo test --lib`, then `cargo test`.

Hint: `jobs.blocking_recv_many(&mut group, 1000)` gives the number, 0 means the end.
