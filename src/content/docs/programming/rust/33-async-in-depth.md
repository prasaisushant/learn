---
title: Async in depth
description: What happens when a future is dropped, which operations may be interrupted, graceful shutdown, streams, async traits, Send errors, and how to find a hanging task.
sidebar:
  label: Async in depth
  order: 33
---

*Tested with Rust 1.100.1 (edition 2024), Tokio 1.55, tokio-util 0.7 and futures 0.3. Time: about 100 minutes with the lab.*

```story
"I have paid", says the guest, and shows the phone. 4.50, booked. "We have no order from you", says Ben.
Lena finds it in the evening. The website has a time limit: 2 seconds for everything. On this day, the payment service needed 1.98 seconds. Then the order was to be written down. For this, 0.02 seconds were left.
"The time limit has worked perfectly", says Ada. "It has just cut the program in two. Right between taking and writing down."
```

```guess
? An `async fn` is waiting at an `.await`, and its future is dropped. What happens to the lines after this `.await`?
- They are still carried out, quickly
+ They are never carried out, and there is no error
- The program panics
! The future is only a value. If it is dropped, its variables are cleaned up (`Drop`), and that was it. No exception, no message. Whoever does not know this will search for a long time.
```

## The basics first

### A future can end at any .await

You have learnt that a future is a plan that somebody drives forward. If this somebody loses interest, the plan is thrown away. In async Rust, this is quite normal, and it is called **cancellation**:

```bash
cargo new cancel -q
cd cancel
cargo add tokio --features full -q
```

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::{sleep, timeout};

struct Cup(&'static str);

impl Drop for Cup {
    fn drop(&mut self) {
        println!("  {} is washed up", self.0);
    }
}

async fn order() {
    let _cup = Cup("the cup");
    println!("  taking the money");
    sleep(Duration::from_millis(80)).await;
    println!("  writing down the order");
}

#[tokio::main]
async fn main() {
    for limit in [200, 50] {
        println!("limit {limit} ms:");
        let result = timeout(Duration::from_millis(limit), order()).await;
        println!("  in time: {}", result.is_ok());
    }
}
```

```bash
cargo run -q
```

```text
limit 200 ms:
  taking the money
  writing down the order
  the cup is washed up
  in time: true
limit 50 ms:
  taking the money
  the cup is washed up
  in time: false
```

In the second round, "taking the money" stands there, but not "writing down the order". The function has simply ended in the middle. The only thing that still happens is `Drop`: the cup is washed up.

When is a future dropped?

- `timeout` is over.
- Another branch in `select!` was quicker.
- `task.abort()`, or a `JoinSet` that is dropped.
- A guest closes the connection, and the web framework drops the future of this request.
- With `try_join!`: another one gave an error.

### The remedy: what must be finished gets a task of its own

A task that you have started with `spawn` is independent. If you drop its handle, it runs on. So what must not be cut in two goes into a task:

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::{sleep, timeout};

async fn pay_and_write_down() -> u32 {
    println!("taking the money");
    sleep(Duration::from_millis(80)).await;
    println!("writing down the order");
    4711
}

#[tokio::main]
async fn main() {
    let task = tokio::spawn(pay_and_write_down());
    match timeout(Duration::from_millis(50), task).await {
        Ok(number) => println!("order {}", number.unwrap()),
        Err(_) => println!("to the guest: we are still working on it"),
    }
    sleep(Duration::from_millis(100)).await;
}
```

```bash
cargo run -q
```

```text
taking the money
to the guest: we are still working on it
writing down the order
```

Now the time limit only ends the **waiting**, not the work. The guest gets an honest answer, and the order exists.

:::tip[First visit?]
Take two sentences with you: every `.await` can be the last line that is carried out. And: what belongs together goes into a task of its own. Then read "Stopping gracefully", which every service needs. The other sections are for the day on which the compiler gives you a strange message about `Send`, or a task hangs.
:::

## Why this matters

With threads, you cannot simply stop a piece of work from outside, neither in Rust nor in Java. In Go, a function must look at its `context` itself. Async Rust is different: **everything** can be stopped at each `.await`, without its cooperation. This is a great strength: time limits work with every library, and no abandoned work is left behind.

But it is also the source of the most difficult mistakes in async Rust. The team of Oxide, who build whole server racks with Rust, have written long reports about hangs and lost data that arose from exactly this. The rules on this page come from such experience.

## Objectives

After this page you can:

- say what happens when a future is dropped, and where
- judge whether an operation may be interrupted (*cancel safety*)
- end a service gracefully, with a signal to all tasks
- work with streams, and limit how much runs in parallel
- use async functions in traits, also with `dyn`
- read messages about `Send` and `'static`
- find out why a task hangs

## Prerequisites

- [How async works](/programming/rust/31-how-async-works/) and [Tokio](/programming/rust/32-tokio/)

## Mental model

```scene
title Where can the scissors cut?
s bad 50,0 "Scissors" "timeout, select, abort"
a box 0,1 "Take money" ""
b box 33,1 ".await" "payment service"
c box 66,1 "Write down" ""
d box 100,1 "Answer" ""
a -- b
b -- c
c -- d
s -- b
step The task runs from left to right. Between two `.await`, nobody can interrupt it. | a>b "runs" green | a
step At the `.await`, it gives the thread back. Only here, the scissors can cut. | s>b "cut" red | b
step All that comes afterwards does not take place. The money is gone, the order does not exist. | | c,d
step So ask at each `.await`: if this were the last line, would the world be in order? | | b
```

## In depth

### Cancel safety: may I interrupt this?

In a loop with `select!`, the slower branch is dropped in each round and created again. With `recv()`, this does no harm: either it has taken an element, and then it has won, or it has taken none. With other operations, it does harm:

```rust title="src/main.rs"
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt, DuplexStream, duplex};
use tokio::time::{interval, sleep};

/// Reads a message of 6 bytes, and ticks at the same time.
async fn wrong(mut line: DuplexStream) {
    let mut clock = interval(Duration::from_millis(30));
    loop {
        let mut message = [0; 6];
        tokio::select! {
            result = line.read_exact(&mut message) => {
                match result {
                    Ok(_) => println!("message: {:?}", String::from_utf8_lossy(&message)),
                    Err(_) => return println!("the end"),
                }
            }
            _ = clock.tick() => {}
        }
    }
}

#[tokio::main]
async fn main() {
    let (mut sender, receiver) = duplex(64);
    let reader = tokio::spawn(wrong(receiver));
    for part in ["Lat", "te ", "Mocha "] {
        sender.write_all(part.as_bytes()).await.unwrap();
        sleep(Duration::from_millis(50)).await;
    }
    drop(sender);
    reader.await.unwrap();
}
```

```bash
cargo run -q
```

```text title="Example run"
message: "Mocha "
the end
```

"Latte " has disappeared. What happened: `read_exact` had already taken "Lat" out of the line and was waiting for three more bytes. Then the clock ticked. `read_exact` was dropped, and with it the three bytes. The same happened to "te ". With slightly different times, only one of the two would have been lost, and then every message after it would be shifted by three letters.

`duplex` is a line within the program, with two ends. Good for tests.

The documentation of Tokio says for each function whether it is *cancel safe*:

| Safe | Not safe |
| --- | --- |
| `mpsc::Receiver::recv`, `watch::Receiver::changed` | `read_exact`, `read_to_end`, `read_line` |
| `TcpListener::accept` | `write_all` (part may already be sent) |
| `read`, `write` (one single time) | `Mutex::lock`, `Semaphore::acquire` (you lose your place in the queue) |
| `interval.tick()` | Your own `async fn` with more than one `.await`, usually |

**Repair 1:** do not create the future anew in each round. Keep it outside, nailed down with `pin!`, and only poll it with `&mut`:

```rust norun
let mut reading = pin!(read_message(&mut line));
loop {
    tokio::select! {
        message = &mut reading => break message,
        _ = clock.tick() => println!("still waiting"),
    }
}
```

**Repair 2, usually the best:** a task of its own reads and sends whole messages into a channel. In the `select!`, there is then only `recv()`, which is safe.

### Stopping gracefully

When a new version is rolled out, the system sends the signal SIGTERM to the old one, and waits for about 30 seconds. In this time, the service should: accept nothing new, finish what has begun, and then go. For this, there is `CancellationToken` in the crate `tokio-util`:

```bash
cargo add tokio-util --features rt -q
```

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::{interval, sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;

async fn guest(number: u32) {
    sleep(Duration::from_millis(70)).await;
    println!("guest {number} is served");
}

async fn accept_guests(stop: CancellationToken, tasks: TaskTracker) {
    let mut door = interval(Duration::from_millis(30));
    for number in 1.. {
        tokio::select! {
            () = stop.cancelled() => return println!("the door is closed"),
            _ = door.tick() => {
                tasks.spawn(guest(number));
            }
        }
    }
}

#[tokio::main]
async fn main() {
    let stop = CancellationToken::new();
    let tasks = TaskTracker::new();
    tasks.spawn(accept_guests(stop.clone(), tasks.clone()));

    sleep(Duration::from_millis(75)).await; // here: wait for the signal
    println!("signal: please stop");
    stop.cancel();
    tasks.close();
    match timeout(Duration::from_secs(10), tasks.wait()).await {
        Ok(()) => println!("everybody has been served, good night"),
        Err(_) => println!("{} tasks did not finish in time", tasks.len()),
    }
}
```

```bash
cargo run -q
```

```text
guest 1 is served
signal: please stop
the door is closed
guest 2 is served
guest 3 is served
everybody has been served, good night
```

```boxes
title Stopping in the right order
row The door
seg accepts guests | | green | 3
seg closed | from the signal on | red | 4
row Guests inside
seg are served | | blue | 3
seg are served to the end | nobody is cut off | blue | 2.5
seg | | gray | 1.5
row main
seg waits for the signal | | gray | 3
seg waits for the tasks | at most 10 s | orange | 2.5
seg good night | | green | 1.5
```

1. The **token** is a bell that everybody can hear. `cancelled()` waits for it. Copies are cheap. With `child_token()`, you can stop a part.
2. Only **the door** listens to it. The guests inside are not cut off, but served to the end.
3. The **TaskTracker** counts the running tasks. `close()` says "nothing more is coming", `wait()` waits until the counter is at 0.
4. A **time limit** around it all: a guest who never leaves must not prevent the closing. It must be shorter than the time that the system gives you.

In a real service, the line with `sleep` is this:

```rust norun
use tokio::signal::unix::{SignalKind, signal};

let mut term = signal(SignalKind::terminate())?;
tokio::select! {
    _ = term.recv() => {}                  // from systemd, Docker, Kubernetes
    _ = tokio::signal::ctrl_c() => {}      // from the keyboard
}
```

We no longer need the crate in the next examples:

```bash
cargo remove tokio-util -q
```

### Streams: many values, one after the other

An iterator gives values. If you have to **wait** for each value, it is called a stream (`Stream`, from the crate `futures`). The most useful thing about it is `buffer_unordered`: "work on at most n at the same time, and give me the results as they are finished":

```bash
cargo add futures -q
```

```rust title="src/main.rs"
use futures::StreamExt;
use std::time::{Duration, Instant};
use tokio::time::sleep;

async fn size_of(page: u64) -> u64 {
    sleep(Duration::from_millis(20)).await;
    page * 100
}

#[tokio::main]
async fn main() {
    let start = Instant::now();
    let sum: u64 = futures::stream::iter(1..=100)
        .map(size_of)
        .buffer_unordered(25)
        .filter(|size| std::future::ready(size % 200 == 0))
        .fold(0, |sum, size| async move { sum + size })
        .await;
    println!("{sum} after about {} ms", start.elapsed().as_millis() / 20 * 20);
}
```

```bash
cargo run -q
```

```text
255000 after about 80 ms
```

100 pages of 20 milliseconds each, 25 at a time: 80 milliseconds. No semaphore, no `spawn`, no channel. `buffered(25)` does the same, but keeps the original order.

A warning: the futures inside `buffer_unordered` run **within your one task**, and only when somebody asks the stream. If your loop body between two elements takes long, they all stand still meanwhile, and their time limits run out. For long work: `spawn`.

```bash
cargo remove futures -q
```

### Async functions in traits

```rust title="src/main.rs"
trait PriceSource {
    async fn price(&self, drink: &str) -> Option<u32>;
}

struct Fixed(u32);

impl PriceSource for Fixed {
    async fn price(&self, _drink: &str) -> Option<u32> {
        Some(self.0)
    }
}

async fn show(source: &impl PriceSource) {
    println!("{:?}", source.price("Tea").await);
}

#[tokio::main]
async fn main() {
    show(&Fixed(280)).await;
}
```

```bash
cargo run -q
```

```text
Some(280)
```

This works, as long as the type is known while compiling (generics). There are two limits:

- **`dyn PriceSource` does not work:** each implementation has a future of a different size, and the compiler does not know how much room to reserve.
- In a public trait, you cannot say whether the future is `Send`, so `tokio::spawn` can fail with it.

For both, the solution is a future in a box. By hand, or with the crate `async-trait`, which writes exactly this for you:

```rust title="src/main.rs"
use std::pin::Pin;

type BoxFuture<'a, T> = Pin<Box<dyn Future<Output = T> + Send + 'a>>;

trait PriceSource: Send + Sync {
    fn price<'a>(&'a self, drink: &'a str) -> BoxFuture<'a, Option<u32>>;
}

struct Fixed(u32);
struct Nothing;

impl PriceSource for Fixed {
    fn price<'a>(&'a self, _drink: &'a str) -> BoxFuture<'a, Option<u32>> {
        Box::pin(async move { Some(self.0) })
    }
}

impl PriceSource for Nothing {
    fn price<'a>(&'a self, _drink: &'a str) -> BoxFuture<'a, Option<u32>> {
        Box::pin(async { None })
    }
}

#[tokio::main]
async fn main() {
    let sources: Vec<Box<dyn PriceSource>> = vec![Box::new(Nothing), Box::new(Fixed(280))];
    for source in &sources {
        println!("{:?}", source.price("Tea").await);
    }
}
```

```bash
cargo run -q
```

```text
None
Some(280)
```

One allocation per call. For a call over the network, you will never notice it.

### Messages about Send and 'static

`tokio::spawn` demands two things: `Send` (the task may change to another core) and `'static` (it may live longer than the function that starts it). The three most frequent messages, and what helps:

| Message | Cause | Remedy |
| --- | --- | --- |
| `future cannot be sent between threads safely`, with `Rc`, `RefCell` or `MutexGuard` | Such a value lives **across** an `.await` | `Arc` instead of `Rc`. Or a block, so that it dies before |
| `borrowed data escapes outside of function`, `argument requires that ... must outlive 'static` | The task borrows something, usually `&self` | Give it a clone of its own: `let me = Arc::clone(&self);` or `self: Arc<Self>` |
| `async block may outlive the current function` | `move` is missing | `async move { ... }` |

If you do not need `spawn`, you do not have these demands: `join!`, `select!` and streams stay within the task, and may borrow whatever they like. Often this is the simpler way.

```rust title="src/main.rs"
use std::rc::Rc;
use std::time::Duration;

#[tokio::main]
async fn main() {
    let task = tokio::spawn(async {
        let length = {
            let word = Rc::new("Latte");
            word.len()
        };
        tokio::time::sleep(Duration::from_millis(1)).await;
        length
    });
    println!("{}", task.await.unwrap());
}
```

```bash
cargo run -q
```

```text
5
```

The `Rc` dies at the end of the inner block, before the `.await`. So it is not in the state machine, and the future is `Send`. A `drop(word)` also works, but the block is easier to see.

### Finding a hanging task

"The service does nothing any more, processor load 0." With threads, you look with `gdb`. With async, you only see workers that are waiting for work. The tasks are values somewhere in the heap. What helps:

1. **`tokio-console`:** shows all tasks, since when they have been waiting, and at which line. It needs the crate `console-subscriber`, and `RUSTFLAGS="--cfg tokio_unstable"` when building.
2. **A time limit around everything** that could wait, with a log entry. Then the program itself says where it hangs. The simplest method, and it also works in production.
3. **A dump of all tasks** (`Handle::dump`), on Linux, also with `tokio_unstable`.

And then go through this list of suspects:

- A `Sender` that still lives, so `recv` never gives `None`.
- A lock whose owner waits for something that needs the same lock.
- A channel that is full, whose receiver is itself waiting for the sender. (Two actors that ask each other!)
- Something blocks all workers.
- A ticket of a `Semaphore` that is never given back, for example since each task needs **two** and all of them have one.
- A future of your own without a bell.

### Futures that stand still

One more trap, which even experts step into. In a `select!`, one of the futures is only **borrowed** (`&mut work`) and goes on living after the `select!`. In the block after `=>`, nobody polls it. If this block now waits for something that `work` holds, for example a lock, everything stands still:

```rust norun
let mut work = pin!(needs_the_lock());
tokio::select! {
    () = &mut work => {}
    () = sleep(Duration::from_millis(5)) => {
        // `work` may already have the lock, and nobody drives it any more.
        lock.lock().await; // waits for ever
    }
}
```

The rule: in the block after `=>`, do not wait for anything that could depend on a future that is standing still. Or give `work` a task of its own, then it is always driven. The team of Oxide has given this trap the name **futurelock**.

## Worked example

Back to the guest who has paid. We rebuild `order` so that a time limit can do no harm. Zoë writes four steps on the board, and asks at each one: "if the scissors cut **here**?"

1. Check the stock. Cut: nothing has happened. Fine.
2. Write down the order as **open**. Cut: there is an open order without money. Harmless, a cleaner finds it later.
3. Take the money. Cut: we do not know whether it has worked! But we have the open order, and can ask.
4. Mark the order as **paid**. Cut: like 3.

```mermaid
stateDiagram-v2
  direction LR
  [*] --> Open: write down the intention
  Open --> Paid: money is there
  Open --> Refused: no money
  Open --> Open: program died, ask again
```

Two changes result from this: first write down the intention, then act. And steps 3 and 4 run in a task of their own.

```rust title="src/main.rs"
use std::collections::BTreeMap;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::time::{sleep, timeout};

#[derive(Debug, Clone, Copy, PartialEq)]
enum State {
    Open,
    Paid,
    Refused,
}

#[derive(Default)]
struct Orders(Mutex<BTreeMap<u32, State>>);

impl Orders {
    fn set(&self, number: u32, state: State) {
        self.0.lock().unwrap().insert(number, state);
    }

    fn all(&self) -> BTreeMap<u32, State> {
        self.0.lock().unwrap().clone()
    }
}

/// The payment service. The number makes sure that it never books twice.
async fn take_money(number: u32, ms: u64) -> bool {
    sleep(Duration::from_millis(ms)).await;
    number != 3
}

async fn order(orders: Arc<Orders>, number: u32, ms: u64) -> State {
    orders.set(number, State::Open);
    let task = tokio::spawn(async move {
        let state = if take_money(number, ms).await { State::Paid } else { State::Refused };
        orders.set(number, state);
        state
    });
    task.await.expect("the payment task does not panic")
}

#[tokio::main]
async fn main() {
    let orders = Arc::new(Orders::default());
    for (number, ms) in [(1, 20), (2, 150), (3, 20)] {
        let answer = timeout(Duration::from_millis(100), order(Arc::clone(&orders), number, ms)).await;
        println!("guest {number}: {}", match answer {
            Ok(state) => format!("{state:?}"),
            Err(_) => "we are checking your payment".into(),
        });
    }
    sleep(Duration::from_millis(100)).await;
    println!("{:?}", orders.all());
}
```

```bash
cargo run -q
```

```text
guest 1: Paid
guest 2: we are checking your payment
guest 3: Refused
{1: Paid, 2: Paid, 3: Refused}
```

Guest 2 got an honest interim answer, and shortly after that, the order was marked as paid. What remains is the case that the **whole program** dies between 2 and 4. For this, an open order stands in the database, and after the restart, somebody asks the payment service: "what became of number 2?" That is why the number goes along with it. This property, asking twice without booking twice, is called **idempotency**. You will meet it in every distributed system of this course.

**What you should remember:** At each `.await`: if this were the last line, would the world be in order? If not: write down the intention first, and give the critical part a task of its own.

## Demo lab

1. `./33-async-in-depth/setup.sh`, then `cd ~/rust-labs/33-async-in-depth`.
2. `TASK.md` describes a kitchen: `Kitchen::order(drink)` gives the drink, or an error if the kitchen is closed. `Kitchen::close(limit)` ends it gracefully: nothing new, finish what has begun, but wait at most for `limit`.
3. The second task is `read_messages`: reads messages from a line and sends them into a channel, so that a `select!` with a clock loses nothing.
4. The tests cut futures at unpleasant places, and check that no order gets lost.
5. `cargo test`, then compare with the solution, then `./33-async-in-depth/teardown.sh`.

## Exercises

**Recall**

1. Name three ways in which a future is dropped before it is finished.
2. What still happens to a dropped future?
3. What is the difference between dropping a `JoinHandle` and dropping a `JoinSet`?

**Apply**

4. Write a `select!` that gives up waiting for `work` when a `CancellationToken` rings.
5. Fetch 1,000 addresses, 50 at a time, and print each result at once.
6. How do you write a function that starts a task from `&self`?

**Troubleshoot**

7. In a loop with `select!`, a line is lost now and then: `line = reader.read_line(&mut text)`. Why, and what do you do?
8. After `cancel()`, the program never ends. `TaskTracker::wait` waits for ever. Name two possible reasons.
9. `the trait PriceSource is not dyn compatible`. What does it mean, and what helps?

**Design**

10. A guest closes the browser in the middle of an order. What should the server do? Distinguish between reading and writing.
11. How long should the time limit for a graceful stop be, if Kubernetes waits for 30 seconds?
12. When do you take `spawn`, and when `join!` or a stream?

<details>
<summary>Solutions</summary>

1. `timeout` is over, another branch of a `select!` was first, `abort()` on the task. Also: `try_join!` with an error, a dropped `JoinSet`, a closed connection.
2. Its local variables are dropped, so `Drop` runs: files are closed, locks and tickets are given back.
3. A dropped `JoinHandle` lets the task run on. A dropped `JoinSet` stops all its tasks.
4. `tokio::select! { result = work => Some(result), () = token.cancelled() => None }`. In shorter form: `token.run_until_cancelled(work).await`.
5. `let mut results = stream::iter(addresses).map(fetch).buffer_unordered(50); while let Some(r) = results.next().await { println!("{r:?}"); }`
6. With an `Arc`: `fn start(self: &Arc<Self>) { let me = Arc::clone(self); tokio::spawn(async move { me.work().await }); }`
7. `read_line` is not cancel safe: a half-read line is lost when another branch wins. A separate task reads lines and sends them into a channel. (`lines().next_line()` is safe, since it keeps the half line in the reader.)
8. A task does not listen to the token (for example a loop without `select!`). `close()` was forgotten. A task waits in `recv` for a sender that lives in another task.
9. The trait has an `async fn`, so each implementation has a future of its own size. `async-trait`, or a `Box::pin` by hand. Or generics instead of `dyn`.
10. Reading: stop, nobody needs the result. The framework does it by itself by dropping. Writing: carry on, in a task of its own, so that no half things arise.
11. Shorter, for example 20 to 25 seconds, so that afterwards there is time to write logs and close connections. After 30 seconds, SIGKILL comes, without `Drop`.
12. `spawn` when the work should go on independently, take long, or use several cores. `join!` or streams when it belongs to one request: borrowing is allowed, and everything stops together.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./33-async-in-depth/break.sh`, then `~/rust-labs/33-async-in-depth-broken`.

**The message:** "On stopping, some orders get lost each time. The log says 'stopped gracefully'!"

<details>
<summary>Solution</summary>

1. `cargo test`: 17 orders were accepted, only 10 were written.
2. Follow an order: `accept` puts it into a channel, `writer` takes orders out, collects them in a `Vec`, and writes five at a time. When the token rings, `writer` returns.
3. What is where at this moment? Some orders are in the `Vec`, others perhaps still in the channel. Both are dropped. No error, since dropping is not an error.
4. The first repair, "write the rest in the branch of the token", is not enough: the channel still has something in it.
5. The right order for stopping goes **in the direction of the flow**: close the door first (drop the sender). The `writer` does not listen to the token at all. It works until `recv` gives `None`, which means "nothing more is coming, for certain", then writes the rest, and ends.
6. Rule: the source gets the stop signal, all others notice it by the end of their channel.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Where can a future be cut off?
- Anywhere, also in the middle of a calculation
+ Only at an .await
- Only at the end of a function
! Between two .await, it runs without interruption.

? A future is dropped at an .await. What is still executed?
- The rest of the function
- Nothing at all
+ The Drop of its local variables
! Files are closed, locks are given back.

? You drop the JoinHandle of a spawned task. What happens to the task?
+ It runs on
- It is stopped at once
- It panics
! To stop it, call abort(). A JoinSet does it by itself.

? Why is read_exact not cancel safe?
- It is too slow
+ It has perhaps already taken bytes out of the line, and they are lost with it
- It does not work with select
! recv() either has an element or not. There is nothing half.

? Type the name of the type in tokio-util that tells many tasks: please stop.
= CancellationToken
! cancelled() waits for the signal, cancel() triggers it.

? Which part of a service should hear the stop signal first?
- The database
+ The source, that is, the door through which new work comes
- All at the same time
! All others notice the end by their closed channel.

? What does buffer_unordered(25) do?
- It splits a list into pieces of 25
+ It works on at most 25 futures at the same time and gives the results as they are finished
- It waits until 25 results are there
! buffered(25) keeps the order.

? Why does dyn not work directly with an async fn in a trait?
+ Each implementation has a future of a different size
- async is not allowed in traits
- dyn is not Send
! In a box, all are the same size: one pointer.

? spawn complains that Rc is not Send. The Rc is only used before the .await. What is the simplest remedy?
+ Put it into a block that ends before the .await
- Use unsafe
- Remove the .await
! Then it is not part of the state that must survive.

? What is it called when a repeated request has no additional effect?
= idempotent | idempotency
! With it, you may simply ask again after a time limit.
```

## Common mistakes

- **A time limit around something that writes**, without thinking about the half-finished state.
- **`select!` in a loop with an operation that is not cancel safe.**
- **All tasks listen to the stop signal**, and the ones in the middle throw away what they are holding.
- **No time limit for the graceful stop.** Then the system kills you, without `Drop`.
- **`tokio::spawn` without an owner.** Nobody knows about the task, nobody waits for it, nobody hears its panic.
- **Two actors that ask each other** and both wait for the answer.

## In production

- In Kubernetes, new requests still arrive for some seconds after SIGTERM, until all load balancers know about it. So: first report "not ready", wait a few seconds, then close the door. More under [graceful stop](/programming/rust/#stage-6-tools-and-services).
- Give each request **one** deadline at the beginning, and hand it on. Not 2 seconds for each of five steps.
- Write down for each `pub async fn` in a library whether it is cancel safe. Tokio does the same.
- Look through your code for `select!` and `timeout`, and ask the question from the worked example at each one. In a team, this is one of the most valuable reviews.

## The same idea in other languages

| | Rust | Python | [Go](/programming/go/23-context/) |
| --- | --- | --- | --- |
| How is something stopped? | The future is dropped at the next `.await` | `CancelledError` is raised at the `await` | The function looks at `ctx.Done()` itself |
| Can the code react? | Only with `Drop`, not async | Yes, with `try` / `finally`, also with `await` | Yes, completely free |
| Can it be ignored? | No | Yes, if somebody catches the exception | Yes, if nobody looks |
| Typical mistake | Half-finished work | A swallowed `CancelledError` | A goroutine that never ends |
| Stop signal for all | `CancellationToken` | `TaskGroup`, `Event` | `context` |

## Oral questions

1. What is cancellation in async Rust, and why is it a danger and a strength at the same time? (See [A future can end at any .await](#a-future-can-end-at-any-await).)
2. What does cancel safe mean? Give an example of both. ([Cancel safety](#cancel-safety-may-i-interrupt-this))
3. Describe the graceful stop of a service, step by step. ([Stopping gracefully](#stopping-gracefully))
4. A task hangs. How do you proceed? ([Finding a hanging task](#finding-a-hanging-task))
5. How do you make sure that nobody pays without an order? ([Worked example](#worked-example))

## Cheat sheet

| You want | Write |
| --- | --- |
| Do not cut in two | `tokio::spawn(...)`, then `.await` on the handle |
| Drive the same future on in a loop | `let mut f = pin!(f);`, in `select!`: `x = &mut f => ...` |
| Stop signal | `CancellationToken`: `cancel()`, `cancelled().await`, `child_token()` |
| Wait for all tasks | `TaskTracker`: `spawn`, `close()`, `wait().await` |
| At most n at the same time | `stream::iter(x).map(f).buffer_unordered(n)` |
| Next element of a stream | `while let Some(x) = stream.next().await` |
| An async trait with `dyn` | Crate `async-trait`, or `BoxFuture` |
| Signals | `tokio::signal::ctrl_c()`, `unix::signal(SignalKind::terminate())` |
| See the tasks | `tokio-console` |

## Primary sources

- [Tokio: select! and cancellation safety](https://docs.rs/tokio/latest/tokio/macro.select.html#cancellation-safety)
- [Tokio: Graceful shutdown](https://tokio.rs/tokio/topics/shutdown)
- [The async book](https://rust-lang.github.io/async-book/)
- Oxide: [RFD 400, Dealing with cancel safety](https://rfd.shared.oxide.computer/rfd/400) and [RFD 609, Futurelock](https://rfd.shared.oxide.computer/rfd/609)
- [`futures::stream`](https://docs.rs/futures/latest/futures/stream/trait.StreamExt.html)

```next
win You look at each `.await` and see the scissors. That is what distinguishes people who write async code from people who can be woken up for it at night.
hook Time to put it all together: a service that looks after hundreds of addresses, day and night, notices when one goes down, does not raise a false alarm, and says goodbye politely.
/programming/rust/34-project-health-checker/ | Project: a health checker
```
