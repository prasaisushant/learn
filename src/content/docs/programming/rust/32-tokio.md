---
title: Tokio
description: The usual async runtime. Tasks, timers, time limits, channels, select, network connections, limits for parallel work, and what to do with blocking code.
sidebar:
  label: Tokio
  order: 32
---

*Tested with Rust 1.100.1 (edition 2024) and Tokio 1.55. Time: about 100 minutes with the lab.*

```story
Lena's own runtime from yesterday has 60 lines. She is proud of it. "Can it talk to the network?", asks Ada. "No." "Can it use four cores?" "No." "Does it notice if somebody hangs?"
Lena sighs. "How many lines has the one that can do all that?"
"Tokio? About 90,000", says Ada. "And ten years of nights in which somebody was woken up. You get them for one line in `Cargo.toml`."
```

```guess
? One thread, a server with 100 guests. **One** of them triggers a calculation that takes 2 seconds, inside an `async fn`. What do the other 99 notice?
- Nothing, that is what async is for
+ They all wait 2 seconds
- Only the next guest waits
! A task only makes room for others at an `.await`. A calculation has none. The one waiter is sitting at table 1, and calculating. This is the most frequent mistake with async, and you will measure it below.
```

## The basics first

### The first program

```bash
cargo new async-cafe -q
cd async-cafe
cargo add tokio --features full -q
```

`--features full` switches on everything. For learning, this is right.

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::sleep;

#[tokio::main]
async fn main() {
    println!("water on");
    sleep(Duration::from_millis(100)).await;
    println!("tea is ready");
}
```

```bash
cargo run -q
```

```text
water on
tea is ready
```

`#[tokio::main]` is a macro. It turns your `async fn main` into a normal `main` that starts a runtime and gives it your future. You wrote the same yourself on the page before: `block_on(...)`.

`tokio::time::sleep` is **not** `std::thread::sleep`. The first one says "wake me later", and the thread is free. The second one puts the whole thread to sleep. A small difference in writing, a huge one in effect.

### Two things at the same time

```rust title="src/main.rs"
use std::time::{Duration, Instant};
use tokio::time::sleep;

async fn cook(what: &str, ms: u64) -> String {
    sleep(Duration::from_millis(ms)).await;
    format!("hot {what}")
}

#[tokio::main]
async fn main() {
    let start = Instant::now();
    let soup = cook("soup", 100).await;
    let bread = cook("bread", 100).await;
    println!("one after the other: {soup}, {bread}, {} ms", start.elapsed().as_millis() / 50 * 50);

    let start = Instant::now();
    let (soup, bread) = tokio::join!(cook("soup", 100), cook("bread", 100));
    println!("together:            {soup}, {bread}, {} ms", start.elapsed().as_millis() / 50 * 50);
}
```

```bash
cargo run -q
```

```text
one after the other: hot soup, hot bread, 200 ms
together:            hot soup, hot bread, 100 ms
```

```boxes
title await one after the other, and join!
row One after the other
seg soup | 100 ms | blue | 1
seg bread | 100 ms | orange | 1
row join!, soup
seg soup | 100 ms | blue | 1
seg | done | gray | 1
row join!, bread
seg bread | 100 ms | orange | 1
seg | done | gray | 1
```

`tokio::join!` drives several futures **within one task**, and waits for all of them. If they give a `Result` and you want to stop at the first error, take `tokio::try_join!`.

### A task of its own: spawn

`tokio::spawn` is for async what `thread::spawn` is for threads. The task runs on by itself, perhaps on another core:

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::sleep;

#[tokio::main]
async fn main() {
    let mut tables = Vec::new();
    for number in 1..=3 {
        tables.push(tokio::spawn(async move {
            sleep(Duration::from_millis(30 * (4 - number))).await;
            println!("table {number} has eaten");
            number * 10
        }));
    }

    let mut sum = 0;
    for table in tables {
        sum += table.await.unwrap();
    }
    println!("{sum} euros");
}
```

```bash
cargo run -q
```

```text
table 3 has eaten
table 2 has eaten
table 1 has eaten
60 euros
```

- `spawn` starts **immediately**, without `.await`. It is the exception to the rule "nothing happens".
- It gives a `JoinHandle`. `.await` on it waits and gives a `Result`: an `Err` if the task has panicked or was stopped.
- `async move { ... }` is a future without a name, similar to a closure. `move` for the same reason as with threads: the task can live longer than this function.
- When `main` ends, all tasks end. As with threads.

:::tip[First visit?]
`#[tokio::main]`, `.await`, `join!`, `spawn`: with these four, you can read most async programs. Then read "Never block the waiter", because it concerns everybody, and "Time limits". You will need `select!` only when you write servers.
:::

## Why this matters

Discord, AWS, Cloudflare, Microsoft and many others run services on Tokio. Cloudflare's proxy *Pingora*, written in Rust with Tokio, replaced nginx in 2022 for a large part of its traffic. The company reported about 70 percent less processor time and 67 percent less memory for the same load, among other things because all threads share their connections.

But most outages with Tokio come from three simple mistakes: something blocks, something has no time limit, or something has no upper limit. This page is built around these three.

## Objectives

After this page you can:

- start tasks and collect their results
- set time limits, and repeat something regularly
- recognise blocking code, and move it away
- use the right channel out of four
- wait for several things, and react to the first one with `select!`
- limit how much runs at the same time
- write a small network server

## Prerequisites

- [How async works](/programming/rust/31-how-async-works/), at least "The basics first"
- [Threads and channels](/programming/rust/28-threads-and-channels/), [Shared state](/programming/rust/29-shared-state/)

## Mental model

```scene
title What is inside Tokio
t list 0,0.8 "Tasks" "thousands"
a gear 40,0 "Worker 1" "one per core"
b gear 40,1.6 "Worker 2" "one per core"
r bell 80,0.8 "Reactor, clock" "asks the kernel"
n cloud 100,0 "Network" ""
p disk 100,1.6 "Blocking pool" "up to 512 threads"
t -- a
t -- b
a -- r
b -- r
r -- n
b -- p
step Tasks wait in queues. Each worker thread takes one and drives it until the next `.await`. | t>a "task"; t>b "task" | a,b
step The task on worker 1 waits for the network. The reactor writes down its bell, and the worker is free. | a>r "wake me when data comes" orange | r
step If worker 1 has nothing to do, it steals tasks from worker 2. So no core is idle. | b>t>a "steals" blue | a
step Data arrives. The kernel tells the reactor, the bell rings, the task lines up again. | n>r>a "data!" green | a
step Something that really blocks must go to the pool for blocking work. There, sleeping does no harm. | b>p "spawn_blocking" red | p
```

The rule for a worker: **never stay longer than about 100 microseconds between two `.await`.**

## In depth

### Never block the waiter

We measure how late a clock ticks that wants to ring every 10 milliseconds, while somebody else works:

```rust title="src/main.rs"
use std::time::{Duration, Instant};
use tokio::time::interval;

/// The largest delay of a clock that ticks every 10 ms.
async fn worst_delay() -> u128 {
    let mut clock = interval(Duration::from_millis(10));
    clock.tick().await;
    let mut worst = 0;
    for _ in 0..30 {
        let before = Instant::now();
        clock.tick().await;
        worst = worst.max(before.elapsed().as_millis());
    }
    worst.saturating_sub(10)
}

fn bill_for_a_wedding() {
    std::thread::sleep(Duration::from_millis(200));
}

async fn short_break() {
    tokio::time::sleep(Duration::from_millis(50)).await;
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let (delay, ()) = tokio::join!(worst_delay(), async { tokio::time::sleep(Duration::from_millis(200)).await });
    println!("async sleep:     about {:>3} ms late", delay / 10 * 10);

    let (delay, ()) = tokio::join!(worst_delay(), async {
        short_break().await;
        bill_for_a_wedding();
    });
    println!("blocking:        about {:>3} ms late", delay / 10 * 10);

    let (delay, bill) = tokio::join!(worst_delay(), tokio::task::spawn_blocking(bill_for_a_wedding));
    bill.unwrap();
    println!("spawn_blocking:  about {:>3} ms late", delay / 10 * 10);
}
```

```bash
cargo run -q
```

```text title="Example run"
async sleep:     about   0 ms late
blocking:        about 190 ms late
spawn_blocking:  about   0 ms late
```

```bars
title How late is a clock that should tick every 10 ms?
Others sleep with tokio::time | 1 | 0 ms | green
Somebody blocks | 100 | 190 ms | red
The same work in spawn_blocking | 1 | 0 ms | green
```

`flavor = "current_thread"` gives a runtime with a single thread, so that you see the effect clearly. With four workers, it is hidden for longer: only when **four** tasks block at the same time does everything stand still. This is exactly what makes it treacherous. It works in the test, and fails under load.

What blocks?

| Blocks | Instead |
| --- | --- |
| `std::thread::sleep` | `tokio::time::sleep` |
| `std::fs::read`, `std::net::TcpStream` | `tokio::fs`, `tokio::net` |
| Database drivers and HTTP clients that are not async | The async version, or `spawn_blocking` |
| Calculating for a long time (packing, password hashes, large JSON files) | `spawn_blocking`, or threads or `rayon` of its own |
| `std::sync::mpsc::Receiver::recv` | `tokio::sync::mpsc` |

`spawn_blocking(closure)` runs the closure in a separate pool of threads, made for waiting. It has up to 512 threads. Note: a running `spawn_blocking` cannot be stopped from outside.

`tokio::fs` does nothing else inside: for normal files, there is no "wake me later" in most kernels. So for many small files, one `spawn_blocking` around all of them is quicker than a hundred `tokio::fs` calls.

### Time limits

Whatever goes over the network needs a time limit. Without one, a silent partner stops you for ever.

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::{sleep, timeout};

async fn price_service(ms: u64) -> Result<u32, String> {
    sleep(Duration::from_millis(ms)).await;
    Ok(450)
}

#[tokio::main]
async fn main() {
    for ms in [20, 5_000] {
        match timeout(Duration::from_millis(100), price_service(ms)).await {
            Ok(Ok(price)) => println!("{price} cents"),
            Ok(Err(problem)) => println!("the service says: {problem}"),
            Err(_elapsed) => println!("no answer after 100 ms"),
        }
    }
}
```

```bash
cargo run -q
```

```text
450 cents
no answer after 100 ms
```

`timeout` puts a second `Result` around it: the outer one says whether it was in time, the inner one what the service answered. When the time is over, the inner future is simply **dropped**. So it stops at its current `.await`. What this means is the main subject of the next page.

Regular work is done by `interval`:

```rust norun
let mut clock = tokio::time::interval(Duration::from_secs(60));
clock.set_missed_tick_behavior(MissedTickBehavior::Delay);
loop {
    clock.tick().await; // the first time at once
    check_the_beans().await;
}
```

The second line answers the question "what if one round takes 3 minutes?" Without it, the clock catches up with the missed ticks, all at once (`Burst`). `Delay` counts anew from now on, `Skip` jumps to the next planned time.

### Collecting many results: JoinSet

```rust title="src/main.rs"
use std::time::Duration;
use tokio::task::JoinSet;
use tokio::time::sleep;

async fn check(branch: &'static str, ms: u64) -> Result<&'static str, String> {
    sleep(Duration::from_millis(ms)).await;
    if branch == "market" { Err(format!("{branch} is closed")) } else { Ok(branch) }
}

#[tokio::main]
async fn main() {
    let mut set = JoinSet::new();
    for (branch, ms) in [("station", 90), ("harbour", 30), ("market", 60)] {
        set.spawn(check(branch, ms));
    }
    while let Some(result) = set.join_next().await {
        println!("{:?}", result.expect("no task panics"));
    }
}
```

```bash
cargo run -q
```

```text
Ok("harbour")
Err("market is closed")
Ok("station")
```

`join_next` gives the results in the order in which they are **finished**. And if the `JoinSet` is dropped, it stops all its tasks. So nobody is left over. For groups of tasks, it is better than a `Vec<JoinHandle>`: a dropped `JoinHandle` lets its task run on, without supervision.

### Not all at once: Semaphore

10,000 addresses are to be checked. Start 10,000 tasks? Tokio can do it. The other side cannot, and your system runs out of open files. A **semaphore** has a certain number of entry tickets:

```rust title="src/main.rs"
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::time::Duration;
use tokio::sync::Semaphore;
use tokio::task::JoinSet;

static NOW: AtomicUsize = AtomicUsize::new(0);
static MOST: AtomicUsize = AtomicUsize::new(0);

async fn check(_address: usize) {
    MOST.fetch_max(NOW.fetch_add(1, Relaxed) + 1, Relaxed);
    tokio::time::sleep(Duration::from_millis(5)).await;
    NOW.fetch_sub(1, Relaxed);
}

#[tokio::main]
async fn main() {
    let tickets = Arc::new(Semaphore::new(20));
    let mut set = JoinSet::new();
    for address in 0..500 {
        let ticket = Arc::clone(&tickets).acquire_owned().await.expect("never closed");
        set.spawn(async move {
            check(address).await;
            drop(ticket);
        });
    }
    let done = set.join_all().await.len();
    println!("{done} checked, at most {} at the same time", MOST.load(Relaxed));
}
```

```bash
cargo run -q
```

```text
500 checked, at most 20 at the same time
```

```scene
title Twenty tickets for 500 addresses
l list 0,0.6 "Waiting" "480 addresses"
s key 40,0.6 "Semaphore" "20 tickets"
w run 75,0.6 "Working" "at most 20"
d yes 100,0.6 "Done" ""
l -- s
s -- w
w -- d
step Twenty addresses get a ticket and begin. The others wait at the door, without a task of their own. | l>s>w "20 tickets" blue | w
step One is finished. Its ticket is dropped, and goes back. | w>d "result" green; w>s "ticket" gray | s
step At once, the next one gets it. So there are always 20 at work, never more. | l>s>w "next" blue | w
```

`acquire_owned().await` waits until a ticket is free. When the ticket is dropped, it goes back. The ticket is taken **before** `spawn`: so at most 20 tasks exist at a time, and not 500 of which 480 wait.

### Four kinds of channels

| Channel | Senders, receivers | Keeps | For |
| --- | --- | --- | --- |
| `mpsc::channel(n)` | many, one | a queue with `n` places | Handing on work |
| `oneshot::channel()` | one, one | one single value | The answer to a question |
| `watch::channel(x)` | many, many | only the **newest** value | Configuration, "are we stopping?" |
| `broadcast::channel(n)` | many, many | each receiver gets **every** value | News for all, chat |

`mpsc` and `oneshot` together give an important pattern, the **actor**: one task owns something (the stock), and all others send it messages, with the address for the answer in them.

```rust title="src/main.rs"
use tokio::sync::{mpsc, oneshot};

enum Request {
    Take { ml: u32, answer: oneshot::Sender<Result<u32, u32>> },
    Refill(u32),
}

/// Owns the milk alone. So there is no lock.
async fn tank(mut requests: mpsc::Receiver<Request>) {
    let mut milk: u32 = 300;
    while let Some(request) = requests.recv().await {
        match request {
            Request::Take { ml, answer } => {
                let result = milk.checked_sub(ml).ok_or(milk);
                if let Ok(left) = result {
                    milk = left;
                }
                // The asker may have gone in the meantime. That is all right.
                let _ = answer.send(result);
            }
            Request::Refill(ml) => milk += ml,
        }
    }
    println!("nobody is asking any more, {milk} ml left");
}

/// The convenient outside: hides the messages.
#[derive(Clone)]
struct Tank(mpsc::Sender<Request>);

impl Tank {
    async fn take(&self, ml: u32) -> Result<u32, u32> {
        let (answer, result) = oneshot::channel();
        self.0.send(Request::Take { ml, answer }).await.expect("the tank task is running");
        result.await.expect("the tank task answers")
    }

    async fn refill(&self, ml: u32) {
        self.0.send(Request::Refill(ml)).await.expect("the tank task is running");
    }
}

#[tokio::main]
async fn main() {
    let (sender, requests) = mpsc::channel(32);
    let worker = tokio::spawn(tank(requests));
    let milk = Tank(sender);
    println!("{:?}", milk.take(250).await);
    println!("{:?}", milk.take(250).await);
    milk.refill(1_000).await;
    println!("{:?}", milk.clone().take(250).await);
    drop(milk);
    worker.await.unwrap();
}
```

```bash
cargo run -q
```

```text
Ok(50)
Err(50)
Ok(800)
nobody is asking any more, 800 ml left
```

Since only one task touches `milk`, "check and act" is safe by itself. And when the last `Tank` is dropped, the task ends cleanly.

`send(...).await` with a full channel waits: backpressure, as with `sync_channel`.

### A lock across .await

```rust fails title="src/main.rs"
use std::sync::{Arc, Mutex};
use std::time::Duration;

#[tokio::main]
async fn main() {
    let list = Arc::new(Mutex::new(vec![1]));
    tokio::spawn(async move {
        let mut list = list.lock().unwrap();
        tokio::time::sleep(Duration::from_millis(10)).await;
        list.push(2);
    })
    .await
    .unwrap();
}
```

```bash
cargo check -q 2>&1 | head -n 26
```

```text title="Example run"
error: future cannot be sent between threads safely
   --> src/main.rs:7:5
    |
  7 | /     tokio::spawn(async move {
  8 | |         let mut list = list.lock().unwrap();
  9 | |         tokio::time::sleep(Duration::from_millis(10)).await;
 10 | |         list.push(2);
 11 | |     })
    | |______^ future created by async block is not `Send`
    |
    = help: within `{async block@src/main.rs:7:18: 7:28}`, the trait `Send` is not implemented for `std::sync::MutexGuard<'_, Vec<i32>>`
note: future is not `Send` as this value is used across an await
   --> src/main.rs:9:55
    |
  8 |         let mut list = list.lock().unwrap();
    |             -------- has type `std::sync::MutexGuard<'_, Vec<i32>>` which is not `Send`
  9 |         tokio::time::sleep(Duration::from_millis(10)).await;
    |                                                       ^^^^^ await occurs here, with `mut list` maybe used later
note: required by a bound in `tokio::spawn`
   --> /home/mira/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/tokio-1.55.0/src/task/spawn.rs:176:21
    |
174 |     pub fn spawn<F>(future: F) -> JoinHandle<F::Output>
175 |     where
176 |         F: Future + Send + 'static,
    |                     ^^^^ required by this bound in `spawn`
```

Read the message from top to bottom: the future is not `Send`, since a `MutexGuard` is alive **at the `.await`**. It names both places. And why is it forbidden? The task sleeps with the key in its pocket. Another task on the **same** thread wants the key, blocks the thread, and so the first one can never go on. A deadlock.

What to do, in this order:

1. **Let go before.** Do the work with the lock in a small block, and `.await` after it. Nearly always possible.
2. Hide the lock in a struct whose methods are **not** `async`. Then it cannot happen.
3. The actor from above.
4. Only when the lock really must be held across the waiting: `tokio::sync::Mutex`, with `lock().await`. It is slower, and it can also form deadlocks.

For short, quick work without `.await`, `std::sync::Mutex` is right also in async code.

### Whoever comes first: select!

`select!` waits for several things and does the first one that is ready. The others are **dropped**:

```rust title="src/main.rs"
use std::time::Duration;
use tokio::sync::mpsc;
use tokio::time::{interval, sleep};

#[tokio::main]
async fn main() {
    let (sender, mut orders) = mpsc::channel(8);
    tokio::spawn(async move {
        for drink in ["Latte", "Tea"] {
            sleep(Duration::from_millis(40)).await;
            if sender.send(drink).await.is_err() {
                return;
            }
        }
        sleep(Duration::from_millis(40)).await;
    });

    let mut clock = interval(Duration::from_millis(50));
    clock.tick().await;
    loop {
        tokio::select! {
            order = orders.recv() => match order {
                Some(drink) => println!("order: {drink}"),
                None => break println!("closed"),
            },
            _ = clock.tick() => println!("cleaning the nozzle"),
        }
    }
}
```

```bash
cargo run -q
```

```text
order: Latte
cleaning the nozzle
order: Tea
cleaning the nozzle
closed
```

Each line has the form `PATTERN = FUTURE => WHAT_THEN`. The `loop` with a `select!` is the heart of nearly every service: orders, a clock, and "please stop", all in one task.

- If several are ready at once, `select!` picks **by chance**, so that nobody starves. With `biased;` as the first line, it goes from top to bottom.
- Which futures may you simply drop? This is called *cancel safety*. `recv` and `tick` are safe. The next page explains which are not.

### A server

```rust title="src/main.rs"
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};

async fn serve(stream: TcpStream) -> std::io::Result<()> {
    let (reader, mut writer) = stream.into_split();
    let mut lines = BufReader::new(reader).lines();
    while let Some(line) = lines.next_line().await? {
        writer.write_all(format!("one {line}, coming up\n").as_bytes()).await?;
    }
    Ok(())
}

async fn guest(address: std::net::SocketAddr, drink: &str) -> std::io::Result<String> {
    let mut stream = TcpStream::connect(address).await?;
    stream.write_all(format!("{drink}\n").as_bytes()).await?;
    let mut answer = String::new();
    BufReader::new(stream).read_line(&mut answer).await?;
    Ok(answer.trim_end().to_string())
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:0").await?;
    let address = listener.local_addr()?;
    tokio::spawn(async move {
        loop {
            match listener.accept().await {
                Ok((stream, _from)) => {
                    tokio::spawn(async move {
                        if let Err(problem) = serve(stream).await {
                            eprintln!("guest lost: {problem}");
                        }
                    });
                }
                Err(problem) => eprintln!("accept: {problem}"),
            }
        }
    });

    let (a, b) = tokio::try_join!(guest(address, "Latte"), guest(address, "Tea"))?;
    println!("{a}\n{b}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
one Latte, coming up
one Tea, coming up
```

- `bind("127.0.0.1:0")`: port 0 means "any free one". `local_addr()` says which one it became. Ideal for tests.
- `accept().await` waits for the next guest. Each guest gets a task of their own, so a slow one does not hold up anybody.
- An error of **one** guest must never end the loop.
- `into_split()` separates reading and writing, so that both can be used independently.
- `BufReader`, `lines`, `write_all`: the same names as in `std::io`, only with `.await`. They come from the traits `AsyncBufReadExt` and `AsyncWriteExt`, which you must import.

What is still missing for a real server? A time limit for silent guests, an upper limit for the number of guests, a limit for the length of a line, and a graceful stop. The project at the end of this stage has all of it.

### Tests without waiting

A test for "after 30 seconds, it gives up" should not take 30 seconds. For this, Tokio needs one more feature, which `full` does not contain, because it only belongs into tests:

```bash
cargo add --dev tokio --features test-util -q
```

```rust title="src/lib.rs"
use std::time::Duration;
use tokio::time::timeout;

pub async fn patient_call(service: impl Future<Output = u32>) -> Option<u32> {
    timeout(Duration::from_secs(30), service).await.ok()
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::time::sleep;

    #[tokio::test(start_paused = true)]
    async fn gives_up_after_30_seconds() {
        let start = tokio::time::Instant::now();
        let slow = async {
            sleep(Duration::from_secs(3600)).await;
            1
        };
        assert_eq!(patient_call(slow).await, None);
        assert_eq!(start.elapsed().as_secs(), 30);
    }
}
```

```bash
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

`start_paused = true` stops Tokio's clock. When all tasks only wait, it **jumps** to the next time that somebody waits for. An hour in a millisecond. It works only with `tokio::time`, not with `std::time::Instant`.

## Worked example

The website asks three services for each page: price, stock, recommendation. "It takes 900 milliseconds", says Ben, "and if the recommendations are down, there is no page at all."

**1. What depends on what?** Nothing on anything. So all three at the same time.

**2. What is necessary, and what is nice to have?** Without a price, no page. Without a recommendation, still a page.

**3. How long do we wait at most?** 300 milliseconds for the necessary things, 100 for the extra.

```rust title="src/main.rs"
use std::time::{Duration, Instant};
use tokio::time::{sleep, timeout};

async fn service<T>(ms: u64, answer: Result<T, &'static str>) -> Result<T, &'static str> {
    sleep(Duration::from_millis(ms)).await;
    answer
}

struct Page {
    price: u32,
    stock: u32,
    also_good: Vec<&'static str>,
}

async fn page(recommendation_ms: u64) -> Result<Page, String> {
    let needed = async {
        let both = async { tokio::try_join!(service(80, Ok(450)), service(120, Ok(7))) };
        match timeout(Duration::from_millis(300), both).await {
            Ok(answer) => answer.map_err(String::from),
            Err(_) => Err("price or stock too slow".to_string()),
        }
    };
    let extra = async {
        let ask = service(recommendation_ms, Ok(vec!["Tea", "Cake"]));
        timeout(Duration::from_millis(100), ask).await.ok().and_then(Result::ok).unwrap_or_default()
    };
    let (needed, also_good) = tokio::join!(needed, extra);
    let (price, stock) = needed?;
    Ok(Page { price, stock, also_good })
}

#[tokio::main]
async fn main() {
    for ms in [50, 5_000] {
        let start = Instant::now();
        match page(ms).await {
            Ok(Page { price, stock, also_good }) => print!("{price} cents, {stock} left, also good: {also_good:?}"),
            Err(problem) => print!("no page: {problem}"),
        }
        println!(" (about {} ms)", start.elapsed().as_millis() / 20 * 20);
    }
}
```

```bash
cargo run -q
```

```text title="Example run"
450 cents, 7 left, also good: ["Tea", "Cake"] (about 120 ms)
450 cents, 7 left, also good: [] (about 120 ms)
```

The page is as slow as the slowest **necessary** service, not as slow as the sum. And if the recommendations fail, a small list is missing, and nothing more. This is called **graceful degradation**: getting worse in an orderly way.

**What you should remember:** What can run at the same time? What may be missing? How long do we wait at most? Three questions for each call to another service.

## Demo lab

1. `./32-tokio/setup.sh`, then `cd ~/rust-labs/32-tokio`.
2. `TASK.md` describes four functions: `check_all` (many addresses, at most `n` at a time, each with a time limit, results in the original order), `retry` (try again with growing pauses), `collect` (combine orders into bundles: at 10 pieces, or after 50 milliseconds, with `select!`), and `Ticker` (a task that ends when its handle is dropped).
3. The tests use the stopped clock, so they are quick although they talk about minutes.
4. `cargo test`, then compare with the solution, then `./32-tokio/teardown.sh`.

## Exercises

**Recall**

1. What is the difference between `tokio::join!` and `tokio::spawn`?
2. Why must you not call `std::thread::sleep` in an `async fn`?
3. Which of the four channels only keeps the newest value?

**Apply**

4. Write a call that asks two mirror servers and takes the first answer.
5. A password hash takes 200 ms of calculating time. Write the call in an async handler.
6. How do you make sure that a task repeats something every minute, but never two at the same time?

**Troubleshoot**

7. `future cannot be sent between threads safely ... has type MutexGuard`. Name the best repair.
8. A service with 4 cores hangs for a moment again and again, all requests at the same time. Processor load is low. What do you suspect?
9. After hours: "Too many open files". The service calls another one with `tokio::spawn` for each entry of a list. What do you change?

**Design**

10. Actor or `Arc<Mutex<...>>`: a counter? A connection to a machine that can only do one command at a time?
11. How large do you make an `mpsc` channel?
12. A command-line tool downloads 3 files and then ends. Async?

<details>
<summary>Solutions</summary>

1. `join!` drives several futures inside the current task, and they may borrow local things. `spawn` makes an independent task, which can run on another core and must own everything (`'static`, `Send`).
2. It puts the worker thread to sleep, with all the tasks that are waiting for it.
3. `watch`.
4. `tokio::select! { a = ask(one) => a, b = ask(two) => b }`. The slower one is dropped.
5. `tokio::task::spawn_blocking(move || hash(&password)).await`. And a semaphore, so that not 500 of them calculate at once.
6. One task with a loop: `interval`, `tick().await`, then do the work directly in the loop, without `spawn`. And `MissedTickBehavior::Delay`.
7. End the lock before the `.await`: take out in a block what you need, or do the whole thing in a function that is not async.
8. Something blocks the workers: a file, a driver that is not async, a long calculation, a `std` lock with much waiting. `tokio-console` shows tasks with long polls.
9. Set a limit: `Semaphore`, or `buffer_unordered(20)` of the crate `futures`. And time limits, so that hanging connections are closed.
10. Counter: an atomic. The machine: an actor, since commands must go one after the other and each one takes long.
11. So large that short peaks fit in (some 10 to 100), and so small that its content can be worked off in acceptable time. If 1,000 orders are waiting and each takes 1 second, the last guest waits 17 minutes. Better to say no early.
12. It is not necessary. Three threads with a simple client are easier. If the client is async anyway, `#[tokio::main]` does no harm.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./32-tokio/break.sh`, then `~/rust-labs/32-tokio-broken`.

**The message:** "Our status page! With one guest it is quick. With twenty, everybody waits for seconds. We have only one core on this small machine, but the page does not calculate anything!"

<details>
<summary>Solution</summary>

1. `cargo test`: 20 guests, each needs 50 milliseconds, together it takes 1 second instead of 50 milliseconds. So it goes **one after the other**, although each guest has a task.
2. What happens between two `.await`? In `load_status`, there is `std::thread::sleep`, hidden in a function called `read_sensor` (in real life: a driver that is not async).
3. Repair: `tokio::task::spawn_blocking(read_sensor).await`. Now the waiting takes place in the pool.
4. A second mistake is hidden behind it: in `status`, a `std::sync::Mutex` guards the cache, and `read_sensor` was called while holding the lock. After the repair, this no longer compiles (`MutexGuard` across `.await`). The compiler has found it for you. Take the value out, let go, load, then enter it.
5. Lesson: `async` in front of `fn` does not make what is inside async.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does #[tokio::main] do?
- It starts a new process
+ It starts a runtime and drives your async main to the end
- It makes all functions async
! Without a runtime, nobody would poll.

? Which macro drives several futures at the same time and waits for all?
= join! | tokio::join! | join
! With try_join! it stops at the first error.

? What happens with a long calculation inside an async fn?
- Tokio interrupts it and continues later
+ It holds its worker thread, and others wait
- It is moved to another core automatically
! A task only makes room at an .await.

? Where does blocking code belong?
= spawn_blocking | tokio::task::spawn_blocking
! It has threads of its own, for which waiting does no harm.

? What does timeout do with the future when the time is over?
- It lets it run on in the background
+ It drops it
- It starts it again
! It stops at its current .await.

? Which channel do you take for the one answer to one question?
= oneshot | tokio::sync::oneshot
! mpsc for work, watch for the newest value, broadcast for everybody.

? What does a Semaphore with 20 tickets do?
- It starts 20 threads
+ It lets at most 20 holders go on at the same time
- It stops after 20 tasks
! When a ticket is dropped, the next one may go.

? A std MutexGuard lives across an .await in a spawned task. What happens?
+ It does not compile, because the future is not Send
- It works, but slowly
- The lock is released during the waiting
! Let go before the .await.

? What does select! do with the futures that were not first?
- It waits for them afterwards
+ It drops them
- It keeps them for the next round
! In a loop, they are created anew, unless you keep them outside with pin!.

? A test should check a time limit of 30 seconds without taking 30 seconds. What do you write? Type the option in #[tokio::test(...)].
= start_paused = true | start_paused=true | start_paused
! The clock then jumps to the next waiting time.
```

## Common mistakes

- **Blocking calls in async code.** Number one, by a wide margin.
- **Calls without a time limit.**
- **`tokio::spawn` in a loop without an upper limit.**
- **Throwing away `JoinHandle`s.** If the task panics, nobody hears of it. Use `JoinSet`, or at least log the end.
- **`tokio::sync::Mutex` everywhere**, because "we are async". For short work, the one from `std` is better.
- **`select!` with a half-finished operation**, such as `read_exact`. The next page is about it.
- **A second runtime inside the first one** (`block_on` in an async function): it panics with "Cannot start a runtime from within a runtime".

## In production

- `tokio-console` is a `top` for tasks: which ones exist, which ones are busy for too long, which ones wait for what. Build it into your services before you need it.
- In containers, look at the number of worker threads. `available_parallelism` respects a CPU **limit**. If only a request is set, Tokio starts as many threads as the whole machine has cores. Set it with `worker_threads` or the variable `TOKIO_WORKER_THREADS`.
- Measure the delay of an `interval`, as in our experiment, and export it as a metric. If it rises, something is blocking. One of the best alarms for async services.
- Libraries should not start a runtime themselves. They offer `async fn`, and the program decides.

## The same idea in other languages

| | Rust with Tokio | Python (`asyncio`) | [Go](/programming/go/21-channels/) |
| --- | --- | --- | --- |
| Start a task | `tokio::spawn(f())` | `asyncio.create_task(f())` | `go f()` |
| Wait for several | `join!`, `JoinSet` | `asyncio.gather`, `TaskGroup` | `sync.WaitGroup`, `errgroup` |
| Time limit | `timeout(d, f())` | `asyncio.timeout(d)` | [`context.WithTimeout`](/programming/go/23-context/) |
| The first of several | `select!` | `asyncio.wait(..., FIRST_COMPLETED)` | `select { case ... }` |
| Limit | `Semaphore` | `asyncio.Semaphore` | A channel with `n` places |
| Blocking code | `spawn_blocking` | `asyncio.to_thread` | No problem, the runtime notices it |

In Go, a time limit is a request: the function must look at the `context` itself. In Rust, the future is dropped, and there is nothing that it could do about it.

## Oral questions

1. What are the parts of a runtime, and what does each one do? (See [Mental model](#mental-model).)
2. How do you notice that something blocks, and what do you do? ([Never block the waiter](#never-block-the-waiter))
3. Explain the actor pattern with a tank. ([Four kinds of channels](#four-kinds-of-channels))
4. Why must a `std` lock not be held across an `.await`? ([A lock across .await](#a-lock-across-await))
5. Which three questions do you ask for each call to another service? ([Worked example](#worked-example))

## Cheat sheet

| You want | Write |
| --- | --- |
| Start | `#[tokio::main] async fn main()` |
| Wait | `tokio::time::sleep(d).await` |
| Several at the same time, in one task | `tokio::join!(a, b)`, `try_join!` |
| An independent task | `tokio::spawn(async move { ... })` |
| A group of tasks | `JoinSet`: `spawn`, `join_next().await` |
| Time limit | `timeout(d, f()).await` |
| Regularly | `interval(d)`, `tick().await` |
| Blocking code | `spawn_blocking(move \|\| ...).await` |
| At most n | `Semaphore`, `acquire_owned().await` |
| The first one | `tokio::select! { x = a => ..., y = b => ... }` |
| Work, answer, newest value, for all | `mpsc`, `oneshot`, `watch`, `broadcast` |
| Test with a stopped clock | `#[tokio::test(start_paused = true)]` |

## Primary sources

- [Tokio tutorial](https://tokio.rs/tokio/tutorial) and [the documentation](https://docs.rs/tokio/)
- [Tokio: CPU-bound tasks and blocking code](https://docs.rs/tokio/latest/tokio/#cpu-bound-tasks-and-blocking-code)
- Alice Ryhl: [Actors with Tokio](https://ryhl.io/blog/actors-with-tokio/) and [What is blocking?](https://ryhl.io/blog/async-what-is-blocking/)
- Cloudflare: [How we built Pingora](https://blog.cloudflare.com/how-we-built-pingora-the-proxy-that-connects-cloudflare-to-the-internet/)

```next
win You can start thousands of tasks, limit them, and give each one a deadline. And nobody blocks the waiter any more.
hook A time limit drops a future in the middle of its work. The money has already been taken off the card, and the order has not yet been written. What now?
/programming/rust/33-async-in-depth/ | Async in depth
```
