# The kitchen closes

Use only `tokio::time`, since the tests run with a stopped clock.

**1. `Kitchen`** (`src/lib.rs`)

- `Kitchen::new()`
- `order(drink) -> Result<String, Closed>`: takes 100 milliseconds, then writes the drink into the book (`self.book()`), and gives back `"hot DRINK"`.
  Whatever has been begun must get into the book, even if the guest leaves (that is, if the future of `order` is dropped).
- `book() -> Vec<String>`: all finished drinks.
- `close(limit) -> usize`: from now on, `order` gives `Err(Closed)`. Waits until everything that has begun is finished, but at most for `limit`. Gives back how many orders were not finished.

`TaskTracker` and `CancellationToken` of `tokio-util` are ready for you.

**2. `read_messages(line, sender)`**: reads messages of exactly 4 bytes from the line, and sends each one into the channel as a `[u8; 4]`. Ends when the line is closed, or when nobody receives any more. It runs as a task of its own, so that a `select!` on the other side of the channel cannot cut a message in two.
