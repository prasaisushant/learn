---
title: How async works
description: What a future is, how polling and wakers work, what the compiler makes of async fn, and a small executor of your own in 60 lines.
sidebar:
  label: How async works
  order: 31
---

*Tested with Rust 1.100.1 (edition 2024), only the standard library. Time: about 90 minutes with the lab.*

```story
In the café at the market, there is only one waiter: Zoë's brother Emil. Forty tables. He brings the menu to table 1 and goes on at once. Takes the order at table 2. Brings the bill to table 3. When somebody rings the little bell, he goes there.
In the new café next door, there is one waiter **per table**. They all stand beside their guests and wait until the soup has been eaten. They have hired forty, and they are bored.
"Your server is the café next door", says Emil to Lena. "And it wants to hire 10,000."
```

```guess
? You call an `async` function: `let x = brew();`. What happens?
- It starts in the background
- It runs to the end, and the result is in x
+ Nothing at all
! An `async` function only gives you a **plan**. Nobody works on it until somebody asks "how far are you?" Today you will write this "somebody" yourself.
```

## The basics first

### Waiting is not working

A web service receives an order, asks the database, and answers. The calculation takes 0.1 milliseconds, waiting for the database takes 20. A thread that does this sleeps 99.5 percent of the time. But it occupies memory, and the operating system has to administrate it.

There are two ways to look after many who wait:

| | Threads | Async |
| --- | --- | --- |
| In the café | One waiter per table | One waiter for all tables |
| When something has to wait | The whole thread sleeps | The task steps aside, the thread does something else |
| Cost for each one | Some 10 kilobytes, and work for the kernel | Often a few hundred bytes |
| Good for | Calculating | Waiting for network, time, other services |

### The two words

```rust norun
async fn order() -> u32 {
    let price = ask_the_price().await;
    price + 50
}
```

- `async fn`: this function can **stop in the middle** and be continued later.
- `.await`: this is a place where it may stop. "Wait here until the result is there. In the meantime, others may use the thread."

### The first program

The standard library can do very little by itself: it knows the words, but it has no waiter. So we take the smallest one there is, `poll_once`, which asks a single time:

```bash
cargo new waiter -q
cd waiter
```

```rust title="src/main.rs"
use std::pin::pin;
use std::task::{Context, Poll, Waker};

async fn brew() -> u32 {
    println!("water, beans, go");
    250
}

fn main() {
    let plan = brew();
    println!("we have a plan");

    let mut plan = pin!(plan);
    let mut context = Context::from_waker(Waker::noop());
    match plan.as_mut().poll(&mut context) {
        Poll::Ready(ml) => println!("ready: {ml} ml"),
        Poll::Pending => println!("not yet"),
    }
}
```

```bash
cargo run -q
```

```text
we have a plan
water, beans, go
ready: 250 ml
```

Look at the order of the output:

1. `brew()` did **nothing**. "we have a plan" comes first.
2. Such a plan is called a **future**: a value that will be there in the future.
3. `poll` means: "how far are you?" Only now does the code inside `brew` run.
4. The answer is `Poll::Ready(value)` or `Poll::Pending`, "not yet".

`pin!` and `Context` are explained below. For now: `pin!` nails the future down at its place, and the `Context` contains the bell.

:::tip[First visit?]
Three sentences are enough for the next page: an `async fn` gives a plan. `.await` is a place where others may work in between. Somebody must drive the whole thing, the **runtime**. If you only want to **use** async, go on to [Tokio](/programming/rust/32-tokio/), and come back when a message with `Pin` or `Send` puzzles you.
:::

## Why this matters

In 1999, Dan Kegel wrote an article with the title "The C10K problem". Computers were quick enough for ten thousand guests at the same time, but the servers broke down, because they started one thread or one process for each guest. The answer was the principle of the one waiter. nginx is built like that, and also Node.js. The price was code full of callbacks that nobody could read.

`async` / `await` is the attempt to have both: code that reads from top to bottom, and a machine that never stands around. In Rust, there is something special about it: the runtime is not part of the language, but a library. So the same principle works on a server with 64 cores and in Bruna's chip with 256 kilobytes of memory.

## Objectives

After this page you can:

- explain the difference between a future and a thread
- write a future by hand, with `poll`
- say what a waker does, and what happens without it
- describe which state machine the compiler makes of an `async fn`
- write an executor that looks after many tasks on one thread
- explain what `Pin` is for

## Prerequisites

- [Threads and channels](/programming/rust/28-threads-and-channels/), [Shared state](/programming/rust/29-shared-state/)
- [Traits](/programming/rust/17-traits/), [Smart pointers](/programming/rust/21-smart-pointers/): `Box<dyn Trait>`

## Mental model

```scene
title One waiter and many tables
w person 50,0 "Executor" "one thread"
a person 0,1.4 "Task A" ""
b person 50,1.4 "Task B" ""
c person 100,1.4 "Task C" ""
w -- a
w -- b
w -- c
step The executor asks task A: how far are you? A must wait for the network, leaves a bell, and says "not yet". | w>a "poll" blue; a>w "Pending" orange | a
step The thread is free at once. It asks B. B also waits. | w>b "poll" blue; b>w "Pending" orange | b
step C has everything it needs, and is finished. | w>c "poll" blue; c>w "Ready" green | c
step Now nobody can work. The executor sleeps. It does not go round and ask all the time. | | w
step The network has data for A. A's bell rings: **wake**. | a>w "wake()" red | a
step Only A is asked again. It goes on exactly where it had stopped. | w>a "poll" blue; a>w "Ready" green | a
```

Three roles, which you will find in every runtime:

- the **future**: knows its work and where it is at the moment,
- the **executor**: decides who is asked next,
- the **waker**: the bell. "It is worth asking me again."

## In depth

### The trait behind it

```rust norun
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
}
```

This is the whole interface. One rule belongs to it, and it is the most important sentence of this page: **whoever returns `Pending` must have made sure that `cx.waker()` will be called later.** Otherwise nobody ever asks again, and the task hangs for ever.

### A future by hand

We write a kitchen timer. A thread sleeps, sets "done", and rings:

```rust title="src/main.rs"
use std::pin::{Pin, pin};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};
use std::time::{Duration, Instant};

#[derive(Default)]
struct Shared {
    done: bool,
    waker: Option<Waker>,
}

struct Timer(Arc<Mutex<Shared>>);

impl Timer {
    fn new(duration: Duration) -> Self {
        let shared = Arc::new(Mutex::new(Shared::default()));
        let clock = Arc::clone(&shared);
        thread::spawn(move || {
            thread::sleep(duration);
            let mut shared = clock.lock().unwrap();
            shared.done = true;
            if let Some(waker) = shared.waker.take() {
                waker.wake();
            }
        });
        Self(shared)
    }
}

impl Future for Timer {
    type Output = ();

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        let mut shared = self.0.lock().unwrap();
        if shared.done {
            Poll::Ready(())
        } else {
            shared.waker = Some(cx.waker().clone());
            Poll::Pending
        }
    }
}

/// The bell of `block_on`: wakes up the sleeping thread.
struct ThreadBell(Thread);

impl Wake for ThreadBell {
    fn wake(self: Arc<Self>) {
        self.0.unpark();
    }
}

/// The smallest executor: drives one future to its end.
fn block_on<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let waker = Waker::from(Arc::new(ThreadBell(thread::current())));
    let mut context = Context::from_waker(&waker);
    let mut asked = 0;
    loop {
        asked += 1;
        if let Poll::Ready(value) = future.as_mut().poll(&mut context) {
            println!("(asked {asked} times)");
            return value;
        }
        thread::park();
    }
}

async fn soup() -> &'static str {
    println!("the soup is on the stove");
    Timer::new(Duration::from_millis(100)).await;
    println!("the lid lifts");
    Timer::new(Duration::from_millis(100)).await;
    "soup"
}

fn main() {
    let start = Instant::now();
    println!("{}", block_on(soup()));
    println!("{} ms", start.elapsed().as_millis() / 100 * 100);
}
```

```bash
cargo run -q
```

```text
the soup is on the stove
the lid lifts
(asked 3 times)
soup
200 ms
```

Take your time for this program. It contains everything.

- `Timer::poll`: if the time is over, `Ready`. If not, it puts the bell (the `Waker`) down for the clock, and says `Pending`.
- The clock thread sets `done` and calls `wake()`. Both under the same lock, so that nothing gets lost in between.
- `thread::park()` puts the thread to sleep, `unpark()` wakes it up. If `unpark` comes **before** `park`, `park` returns at once. So here, too, nothing gets lost.
- `block_on` asks, sleeps, asks. Asked three times for two waits: at the beginning, after the first bell, after the second bell. In between, the thread needed **no** processor time.

And what does `.await` do? It polls the inner future. If this one says `Pending`, the outer one says `Pending`, too, and remembers the place.

### What the compiler makes of async fn

`soup` has three sections, separated by two `.await`. The compiler turns it into an enum, about like this:

```rust norun
enum Soup {
    Start,
    WaitingFirst(Timer),
    WaitingSecond(Timer),
    Done,
}

impl Future for Soup {
    type Output = &'static str;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<&'static str> {
        loop {
            match &mut *self {
                Soup::Start => {
                    println!("the soup is on the stove");
                    *self = Soup::WaitingFirst(Timer::new(Duration::from_millis(100)));
                }
                Soup::WaitingFirst(timer) => match Pin::new(timer).poll(cx) {
                    Poll::Pending => return Poll::Pending,
                    Poll::Ready(()) => {
                        println!("the lid lifts");
                        *self = Soup::WaitingSecond(Timer::new(Duration::from_millis(100)));
                    }
                },
                Soup::WaitingSecond(timer) => match Pin::new(timer).poll(cx) {
                    Poll::Pending => return Poll::Pending,
                    Poll::Ready(()) => {
                        *self = Soup::Done;
                        return Poll::Ready("soup");
                    }
                },
                Soup::Done => panic!("asked again after the end"),
            }
        }
    }
}
```

```mermaid
stateDiagram-v2
  direction LR
  [*] --> Start
  Start --> WaitingFirst: first poll
  WaitingFirst --> WaitingFirst: Pending
  WaitingFirst --> WaitingSecond: timer 1 ready
  WaitingSecond --> WaitingSecond: Pending
  WaitingSecond --> Done: timer 2 ready
```

```boxes
title Who runs when, on a single thread
row Task A
seg runs | | blue | 1
seg waits | needs no thread | gray | 4
seg runs | | blue | 1
row Task B
seg | | gray | 1
seg runs | | green | 1
seg waits | | gray | 3
seg runs | | green | 1
row The thread
seg A | | blue | 1
seg B | | green | 1
seg sleeps | no load | gray | 2
seg B | | green | 1
seg A | | blue | 1
```

This explains a lot:

- **Why nothing happens at the call:** you only get the value `Soup::Start`.
- **Why it is so small:** everything that must survive an `.await` is in the enum. No stack for each task. So a future is as large as its largest section.
- **Why a large array across an `.await` is bad:** it travels in the enum.

```rust title="src/main.rs"
async fn small() {
    std::future::ready(()).await;
}

async fn large() {
    let picture = [0_u8; 10_000];
    std::future::ready(()).await;
    println!("{}", picture.len());
}

async fn calls_large() {
    large().await;
}

fn main() {
    println!("small: {} bytes", size_of_val(&small()));
    println!("large: {} bytes", size_of_val(&large()));
    println!("calls_large: {} bytes", size_of_val(&calls_large()));
}
```

```bash
cargo run -q
```

```text title="Example run"
small: 2 bytes
large: 10002 bytes
calls_large: 10003 bytes
```

### An executor for many tasks

`block_on` looks after one future. A real executor has a **queue** of tasks. Whoever is woken up lines up again:

```rust title="src/main.rs"
use std::collections::VecDeque;
use std::pin::Pin;
use std::sync::mpsc::{Receiver, SyncSender, sync_channel};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::time::{Duration, Instant};

type BoxFuture = Pin<Box<dyn Future<Output = ()> + Send>>;

/// A task is its own bell: waking up means lining up again.
struct Task {
    future: Mutex<Option<BoxFuture>>,
    queue: SyncSender<Arc<Task>>,
}

impl Wake for Task {
    fn wake(self: Arc<Self>) {
        let queue = self.queue.clone();
        queue.send(self).expect("the executor is alive");
    }
}

struct Executor {
    queue: SyncSender<Arc<Task>>,
    ready: Receiver<Arc<Task>>,
}

impl Executor {
    fn new() -> Self {
        let (queue, ready) = sync_channel(10_000);
        Self { queue, ready }
    }

    fn spawn(&self, future: impl Future<Output = ()> + Send + 'static) {
        let future = Mutex::new(Some(Box::pin(future) as BoxFuture));
        let task = Task { future, queue: self.queue.clone() };
        self.queue.send(Arc::new(task)).expect("there is room");
    }

    /// Works until all tasks are done.
    fn run(self) -> usize {
        drop(self.queue);
        let mut polls = 0;
        for task in self.ready {
            let mut slot = task.future.lock().unwrap();
            let Some(mut future) = slot.take() else { continue };
            let waker = Waker::from(Arc::clone(&task));
            polls += 1;
            if future.as_mut().poll(&mut Context::from_waker(&waker)).is_pending() {
                *slot = Some(future);
            }
        }
        polls
    }
}

/// One single clock for all timers.
#[derive(Default)]
struct Clock(Mutex<VecDeque<(Instant, Waker)>>);

static CLOCK: Clock = Clock(Mutex::new(VecDeque::new()));

impl Clock {
    fn run(&self) {
        loop {
            std::thread::sleep(Duration::from_millis(1));
            let now = Instant::now();
            let mut waiting = self.0.lock().unwrap();
            let (due, later): (VecDeque<_>, _) = waiting.drain(..).partition(|(at, _)| *at <= now);
            *waiting = later;
            drop(waiting);
            due.into_iter().for_each(|(_, waker)| waker.wake());
        }
    }
}

struct Sleep(Instant);

impl Future for Sleep {
    type Output = ();
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if Instant::now() >= self.0 {
            return Poll::Ready(());
        }
        CLOCK.0.lock().unwrap().push_back((self.0, cx.waker().clone()));
        Poll::Pending
    }
}

fn sleep(ms: u64) -> Sleep {
    Sleep(Instant::now() + Duration::from_millis(ms))
}

async fn table(number: u32) {
    sleep(100).await;
    if number < 3 {
        println!("table {number}: soup");
    }
    sleep(100).await;
    if number < 3 {
        println!("table {number}: bill");
    }
}

fn main() {
    std::thread::spawn(|| CLOCK.run());
    let executor = Executor::new();
    for number in 0..5_000 {
        executor.spawn(table(number));
    }
    let start = Instant::now();
    let polls = executor.run();
    println!("5000 tables, {polls} polls, {} ms", start.elapsed().as_millis() / 100 * 100);
}
```

```bash
cargo run -q --release
```

```text title="Example run"
table 0: soup
table 1: soup
table 2: soup
table 0: bill
table 1: bill
table 2: bill
5000 tables, 15000 polls, 200 ms
```

```bars
title 5,000 tasks that each wait for 200 ms
One after the other | 100 | 1000 s | red
All of them on one thread, with our executor | 1 | 0.2 s | green
```

5,000 tables, each of them waits 200 milliseconds, and all together take 200 milliseconds. On **one** thread (plus one for the clock). With 5,000 real threads, it would also work, but each one would need a stack.

Follow one task through the program:

1. `spawn` packs the future into a `Box` and puts it into the queue.
2. `run` takes it out and polls it. It reaches `sleep(100).await`. `Sleep::poll` gives the bell to the clock, and says `Pending`. The future goes back into its slot.
3. After 100 milliseconds, the clock calls `wake()`. For our `Task`, this means: put yourself into the queue.
4. `run` polls it again. It goes on after the first `.await`.
5. When it says `Ready`, it is not put back. With the last task, the last sender of the queue also dies, and the loop in `run` ends.

`future: Mutex<Option<...>>` is there because the bell can be rung from any thread.

What do real runtimes have in addition? Several worker threads that take tasks from each other, a clever clock, and above all a **reactor**: instead of a clock thread, it asks the kernel (`epoll` on Linux): "tell me when one of these 10,000 connections has something". Then it rings the right bells.

### What is Pin for?

Look at this function:

```rust norun
async fn report() {
    let text = String::from("Tuesday");
    let word = &text[0..4];
    save().await;
    println!("{word}");
}
```

`text` and `word` must survive the `.await`, so both are in the enum. But `word` points **to** `text`, thus into the same enum. If somebody moved the enum to another place in memory (into a `Vec`, or out of a function), `word` would point to the old place. A dangling pointer!

`Pin<&mut T>` is the promise: **this value will not be moved any more.** That is why `poll` demands a `Pin`. In daily life, you need three things about it:

| You have | You need | Write |
| --- | --- | --- |
| A future in a local variable | To poll it, or to use it several times | `let mut f = pin!(f);` |
| Futures of different types in a list | One type | `Box::pin(f)`, type `Pin<Box<dyn Future<Output = T>>>` |
| An `async fn` that calls itself | A size that is known | `Box::pin(f(n - 1)).await` |

If you only use `.await`, the compiler does it for you.

### async does not mean at the same time

```rust norun
let soup = cook_soup().await;    // 100 ms
let bread = bake_bread().await;  // 100 ms
```

This takes 200 milliseconds: first one, then the other. `.await` means "I wait". To do two things at the same time **within one task**, somebody must poll both of them. We write `join` for two:

```rust title="src/join.rs"
use std::pin::{Pin, pin};
use std::task::{Context, Poll};

/// Drives two futures at the same time, and waits for both.
pub async fn join<A: Future, B: Future>(a: A, b: B) -> (A::Output, B::Output) {
    let (mut a, mut b) = (pin!(a), pin!(b));
    let (mut first, mut second) = (None, None);
    std::future::poll_fn(move |cx| {
        ask(&mut a, &mut first, cx);
        ask(&mut b, &mut second, cx);
        match (first.take(), second.take()) {
            (Some(x), Some(y)) => Poll::Ready((x, y)),
            (x, y) => {
                (first, second) = (x, y);
                Poll::Pending
            }
        }
    })
    .await
}

/// Asks only as long as there is no result yet.
fn ask<F: Future>(future: &mut Pin<&mut F>, result: &mut Option<F::Output>, cx: &mut Context<'_>) {
    if result.is_none()
        && let Poll::Ready(value) = future.as_mut().poll(cx)
    {
        *result = Some(value);
    }
}
```

`poll_fn` makes a future out of a closure. In each round, both are asked, if they are not ready yet. One thread, two things in progress. With Tokio, you simply write `tokio::join!(a, b)`.

## Worked example

"The order service hangs", says Ben. "Not all of it. Always only single guests. Processor load 0." In the code, there is a hand-written future:

```rust title="src/main.rs"
use std::pin::{Pin, pin};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Waker};
use std::thread;
use std::time::Duration;

#[derive(Default)]
struct Bell {
    ready: AtomicBool,
    waker: Mutex<Option<Waker>>,
}

struct Ready(Arc<Bell>);

impl Future for Ready {
    type Output = ();
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.0.ready.load(Ordering::Acquire) {
            return Poll::Ready(());
        }
        thread::sleep(Duration::from_millis(20)); // makes the bad luck certain
        *self.0.waker.lock().unwrap() = Some(cx.waker().clone());
        Poll::Pending
    }
}

fn main() {
    let bell = Arc::new(Bell::default());
    let kitchen = Arc::clone(&bell);
    let mut future = pin!(Ready(bell));
    let worker = thread::spawn(move || {
        thread::sleep(Duration::from_millis(10));
        kitchen.ready.store(true, Ordering::Release);
        let waker = kitchen.waker.lock().unwrap().take();
        println!("kitchen: ready, is there a bell? {}", waker.is_some());
        waker.inspect(Waker::wake_by_ref);
    });
    let first = future.as_mut().poll(&mut Context::from_waker(Waker::noop()));
    worker.join().unwrap();
    println!("first question: {first:?}, and nobody will ever ask again");
}
```

```bash
cargo run -q
```

```text
kitchen: ready, is there a bell? false
first question: Pending, and nobody will ever ask again
```

**What happened, step by step:**

1. The future looks: not ready.
2. The kitchen becomes ready, looks for a bell, and finds **none**. So it does not ring.
3. The future puts down its bell, too late, and says `Pending`.
4. Nobody asks again. The guest waits for ever.

A **lost wakeup**: again the gap between looking and acting, as with the milk tank. Two repairs are possible:

- Both under **one** lock, as in our `Timer`.
- Or: put down the bell **first**, and then look (once more). If it becomes ready in between, you see it yourself.

```rust norun
fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
    *self.0.waker.lock().unwrap() = Some(cx.waker().clone());
    if self.0.ready.load(Ordering::Acquire) { Poll::Ready(()) } else { Poll::Pending }
}
```

**What you should remember:** bell first, then look. And when a task hangs for ever with no load, ask: who should have rung?

## Demo lab

1. `./31-how-async-works/setup.sh`, then `cd ~/rust-labs/31-how-async-works`.
2. You build parts of a runtime, only with the standard library: `block_on`, a one-time channel (`oneshot`: one sender, the receiver is a future), and `race` (two futures, the quicker one wins).
3. The tests check that the thread really sleeps: they count how often your future is polled.
4. `cargo test`, then compare with the solution.
5. `./31-how-async-works/teardown.sh`

## Exercises

**Recall**

1. What are the two possible answers of `poll`?
2. What must a future have done before it returns `Pending`?
3. What are the three roles in a runtime?

**Apply**

4. Write a future `Ready(u32)` that immediately gives its number.
5. Write a future `Twice` that says `Pending` at the first question (and has itself woken up at once), and `Ready` at the second.
6. How large is the future of an `async fn` with `let list = vec![0u8; 10_000];` across an `.await`, roughly?

**Troubleshoot**

7. `warning: unused implementer of Future that must be used`. What was forgotten?
8. A self-written future works, but the processor is at 100 percent. What does it do wrong?
9. `recursion in an async fn requires boxing`. Why, and what helps?

**Design**

10. When do you take threads, and when async?
11. Why is there no executor in Rust's standard library?
12. Your colleague wants to write an own runtime for a product. What do you say?

<details>
<summary>Solutions</summary>

1. `Poll::Ready(value)` and `Poll::Pending`.
2. Made sure that the `Waker` from the context will be called when it is worth asking again.
3. Future (the work), executor (asks), waker (the bell).
4. `impl Future for Ready { type Output = u32; fn poll(self: Pin<&mut Self>, _: &mut Context<'_>) -> Poll<u32> { Poll::Ready(self.0) } }`
5. A field `asked: bool`. At the first time: `self.asked = true; cx.waker().wake_by_ref(); Poll::Pending`. This is what `yield_now` does: "let the others go first".
6. About 24 bytes plus the state: the `Vec` is only a pointer, a length and a capacity. The 10,000 bytes lie in the heap.
7. The `.await`. The plan was made and thrown away.
8. It calls `wake_by_ref()` at each `Pending`. So it is asked again at once, all the time. That is waiting in circles.
9. The enum would contain itself, so it would be infinitely large. `Box::pin(...)` puts the inner one into the heap.
10. Threads for calculating and for a few parallel things. Async when very many things wait at the same time, above all for the network. A command-line tool with three requests does not need async.
11. Because there is no one right one: a server wants many threads, a chip has not even an operating system. The trait `Future` is the common plug.
12. Only for learning. Fair distribution, timers, network, stopping and debugging: thousands of hours are in Tokio.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./31-how-async-works/break.sh`, then `~/rust-labs/31-how-async-works-broken`.

**The message:** "The program prints the first table, and then it stands still. The kitchen says it has rung!"

<details>
<summary>Solution</summary>

1. `timeout 5 cargo run`: "table 1: soup", then nothing. No processor load. So: a missing bell.
2. In `Timer::poll`, look at the line with the waker: `shared.waker.get_or_insert_with(|| cx.waker().clone())`. It only puts down a bell if there is **none yet**.
3. The program polls the timer first in a `race` with another future, and later alone, from another `block_on`. The bell of the first one is still there. It wakes up a waker that nobody listens to any more.
4. The rule from the documentation: with each `poll`, only the **newest** waker counts. A task can move to another executor or another thread.
5. Repair: always replace it, `shared.waker = Some(cx.waker().clone())`. To save the clone, there is `waker.clone_from(cx.waker())`, which does nothing if both are the same.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does the call of an async fn give back?
- The result
+ A future, on which nobody has worked yet
- A thread
! Only polling, usually by .await and a runtime, sets it in motion.

? What does Poll::Pending mean?
- An error
+ Not finished yet, I will ring the bell
- The future is empty
! And whoever says it must have arranged for the bell.

? Type the name of the thing that rings the bell for the executor.
= Waker | waker
! It comes from the Context in poll.

? What does the thread do while a task waits at .await?
- It sleeps with the task
+ It can work on other tasks
- It ends
! That is the whole point of async.

? What does the compiler make of an async fn?
- A thread
- A callback for each line
+ An enum with one state for each place where it can wait
! The variables that must survive an .await are in it.

? let a = f().await; let b = g().await; Each takes 1 second. How many seconds together? Type the number.
= 2
! .await waits. For both at the same time, you need join.

? What is Pin for?
+ It guarantees that a future is no longer moved in memory
- It ties a task to a core
- It keeps the future secret
! Because a future can contain pointers to itself.

? A task hangs, the processor does nothing. What is the likely cause?
- An endless loop
+ Nobody rang the bell: a lost wakeup
- Too little memory
! Put down the bell first, then look.

? Which part asks the kernel which connections have something new?
- The future
- The waker
+ The reactor
! On Linux with epoll.

? For what is async a bad choice?
- A chat server with 50,000 connections
+ Calculating prime numbers on all cores
- A proxy
! Nothing waits there. Threads or rayon are right.
```

## Common mistakes

- **Forgetting `.await`.** Nothing happens. The compiler warns: take the warning seriously.
- **Believing that `.await` makes things faster.** One after the other remains one after the other.
- **`Pending` without a bell**, or a bell in every round (100 percent load).
- **Keeping the first waker** instead of the newest one.
- **Blocking inside a future** (`thread::sleep`): the waiter sits down at table 1. All others wait. More about it on the next page.
- **Async everywhere, because it is modern.** It costs clarity. It needs a reason.

## In production

- You will hardly ever write `poll` yourself. But messages such as "future is not `Send`" and "cannot be unpinned" can only be understood by those who have seen it once.
- Futures that become too large slow down copying. Clippy's lint `large_futures` finds them. `Box::pin` helps.
- For embedded devices, there is `embassy`, an executor without an operating system. The same `async fn`, no threads at all. More in stage 7.

## The same idea in other languages

| | Rust | Python | [Go](/programming/go/20-goroutines/) |
| --- | --- | --- | --- |
| Words | `async fn`, `.await` | `async def`, `await` | None: every function can be stopped |
| Who drives it? | A library, such as Tokio | `asyncio`, in the standard library | The runtime, built in |
| A call starts it? | No | No | `go f()` starts at once |
| Memory for each one | As much as the variables need | An object, some kilobytes | A stack of its own, from 2 kilobytes on |
| Several cores | Yes | Usually one | Yes |

In Go, you do not see where a function may be stopped. In Rust and Python, you see each place (`.await`). That is more to write, and more to know when debugging.

## Oral questions

1. Explain async with a waiter, and say where the picture has its limits. (See [Mental model](#mental-model).)
2. What happens, step by step, when a task waits at `sleep(100).await`? ([An executor for many tasks](#an-executor-for-many-tasks))
3. How does a lost wakeup arise? ([Worked example](#worked-example))
4. What does the compiler make of an `async fn`, and what follows from it for the size? ([What the compiler makes of async fn](#what-the-compiler-makes-of-async-fn))
5. Why does `poll` need a `Pin`? ([What is Pin for?](#what-is-pin-for))

## Cheat sheet

| Term | Meaning |
| --- | --- |
| `Future` | A plan with `poll` |
| `Poll::Ready(x)`, `Poll::Pending` | Finished, not yet |
| `cx.waker().clone()` | Take the bell with you |
| `waker.wake()` | Ring |
| Executor | Asks those whose bell has rung |
| Reactor | Gets the news from the kernel |
| Runtime | Executor, reactor and clock together, such as Tokio |
| `pin!(f)` | Nail down here |
| `Box::pin(f)` | Nail down in the heap |
| `std::future::poll_fn(\|cx\| ...)` | A future from a closure |
| `std::future::ready(x)` | Immediately ready |

## Primary sources

- [The async book](https://rust-lang.github.io/async-book/)
- [`Future`](https://doc.rust-lang.org/std/future/trait.Future.html), [`Waker`](https://doc.rust-lang.org/std/task/struct.Waker.html), [`std::pin`](https://doc.rust-lang.org/std/pin/) in the standard library
- [Tokio tutorial: Async in depth](https://tokio.rs/tokio/tutorial/async)
- Dan Kegel: [The C10K problem](http://www.kegel.com/c10k.html)

```next
win You have built a runtime. From now on, `async` is not magic for you, but an enum and a bell.
hook Emil's method has one weak point. A guest asks him to calculate the bill for a wedding, by hand. It takes ten minutes. And 39 tables wait, although their food has been ready for a long time.
/programming/rust/32-tokio/ | Tokio
```
