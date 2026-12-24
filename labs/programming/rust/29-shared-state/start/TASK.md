# Accounts of the guests

**1. `Accounts`** (`src/accounts.rs`). All methods take `&self` and may be called by many threads at the same time.

- `Accounts::new(n)`: `n` accounts with 0 cents, numbered from 0.
- `pay_in(account, cents)`
- `balance(account) -> u32`
- `total() -> u64`: all accounts together. It must be right at **every** moment, also while others transfer.
- `transfer(from, to, cents) -> Result<(), Problem>`: everything or nothing. Problems: `NoSuchAccount`, `TooLittle`. A transfer to the same account is allowed and changes nothing.

You choose the fields yourself. Think first: which data belongs together?

**2. `Gate`** (`src/gate.rs`). At most `n` threads are inside at the same time.

- `Gate::new(n)`
- `enter(&self) -> Pass<'_>` waits until there is room. When the `Pass` is dropped, the place is free again. You need a `Mutex`, a `Condvar`, and `Drop`.
