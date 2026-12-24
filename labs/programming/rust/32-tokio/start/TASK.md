# Four tools for async services

Fill in `src/lib.rs`. The tests run with a stopped clock, so use only `tokio::time`, not `std::time`.

1. `check_all(addresses, at_once, limit, check)`: calls `check(address)` for all of them, at most `at_once` at the same time, each with the time limit `limit`. Gives back one entry per address, in the **original order**: `Some(result)`, or `None` if it took too long.

2. `retry(times, first_pause, action)`: calls `action()` until it gives `Ok`, at most `times` times. Between two tries, it waits: first `first_pause`, then twice as long each time. After the last try, it gives back the last error, without waiting again.

3. `collect(orders, size, longest_wait, bundles)`: takes orders out of `orders` and sends them on as bundles (`Vec`). A bundle goes out when it has `size` entries, or when its **first** entry has waited for `longest_wait`. When `orders` is closed, the rest goes out, and the function ends. Never send an empty bundle.

4. `Ticker::start(every, action)`: a task that calls `action()` regularly, for the first time after `every`. When the `Ticker` is dropped, the task ends. Hint: `JoinHandle::abort`.
