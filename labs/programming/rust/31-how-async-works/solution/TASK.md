# Parts of a runtime

Only with the standard library. Fill in `src/lib.rs`.

1. `block_on(future)`: polls the future until it is ready. In between, the thread sleeps with `thread::park()`. The bell is a struct with an `Arc`, for which you implement `Wake`.
   Hint: `pin!(future)`, `Waker::from(Arc::new(...))`, `Context::from_waker(&waker)`.

2. `oneshot()` gives a `Sender<T>` and a `Receiver<T>`. `sender.send(value)` sends one single value. The `Receiver` is a **future**: `receiver.await` gives `Some(value)`, or `None` if the sender was dropped without sending.
   Hint: a common `Arc<Mutex<...>>` with the value, a flag "closed" and the newest waker. `Sender` needs a `Drop`.

3. `race(a, b)`: asks both in each round. Whoever is ready first wins: `Either::Left(value)` or `Either::Right(value)`. If both are ready at once, the left one.
   Hint: `std::future::poll_fn` and `pin!`.

The tests also check that nobody asks in circles.
