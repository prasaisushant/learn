---
title: Threads and channels
description: Do several things at the same time with threads, borrow safely with scopes, and hand values from one thread to another through channels.
sidebar:
  label: Threads and channels
  order: 28
---

*Tested with Rust 1.100.1 (edition 2024) on a computer with 4 cores. Time: about 90 minutes with the lab.*

```story
It is Saturday, half past eight. Bruna brews one coffee, then the next one, then the next one. The queue reaches to the door.
"She has four nozzles", says Ben. "Why does she only ever use one?"
Lena looks into the program. `for order in orders { brew(order); }`. One after the other, for twelve years. Three nozzles have never been warm.
"R. did not dare to", says Ada. "In C, I would not have dared either. In Rust, you can."
```

```guess
? One thread needs 8 seconds for a calculation. You split it up among 4 threads on 4 cores, but a quarter of the work cannot be split up. How long does it take?
- 2 seconds
+ 3.5 seconds
- 8 seconds
! 2 seconds that cannot be split, plus 6 seconds divided by 4. And with a thousand cores, it would still be more than 2 seconds. The part that must run alone decides. This is called **Amdahl's law**.
```

## The basics first

```bars
title 8 seconds of work, of which 2 cannot be split up (Amdahl's law)
1 core | 100 | 8.0 s | gray
2 cores | 62 | 5.0 s | blue
4 cores | 44 | 3.5 s | blue
8 cores | 34 | 2.75 s | green
1000 cores | 25 | 2.0 s | green
```

### One program, several workers

So far, your programs had one worker who goes through the lines from top to bottom. Such a worker is called a **thread**. A program can have several of them, and each one works at its own place in the code. On a computer with 4 cores, 4 threads really run at the same moment.

```bash
cargo new nozzles -q
cd nozzles
```

```rust title="src/main.rs"
use std::thread;
use std::time::Duration;

fn main() {
    let worker = thread::spawn(|| {
        for i in 1..=3 {
            println!("worker: cup {i}");
            thread::sleep(Duration::from_millis(10));
        }
    });

    for i in 1..=3 {
        println!("main: bill {i}");
        thread::sleep(Duration::from_millis(10));
    }

    worker.join().unwrap();
    println!("all done");
}
```

```bash
cargo run -q
```

```text title="Example run"
main: bill 1
worker: cup 1
main: bill 2
worker: cup 2
main: bill 3
worker: cup 3
all done
```

What happened:

1. `thread::spawn(|| { ... })` starts a new worker. The closure is its task. `spawn` returns **immediately**, and does not wait.
2. Now two threads are running. Their lines are mixed. Run it again, and the order can be different. Nobody promises you an order.
3. `spawn` gives back a **handle** (`JoinHandle`). `worker.join()` waits until the worker has finished.
4. Without `join`, `main` could reach its end first. And when `main` ends, **the whole program** ends, with all threads, also in the middle of a cup.

### Getting a result back

What the closure returns comes out of `join`:

```rust title="src/main.rs"
use std::thread;

fn main() {
    let cups = vec![3, 5, 8, 2];
    let worker = thread::spawn(move || cups.iter().sum::<u32>());
    println!("the sum is {}", worker.join().unwrap());
}
```

```bash
cargo run -q
```

```text
the sum is 18
```

Note the word `move`. Leave it out, and you get:

```bash
sed -i 's/move ||/||/' src/main.rs
cargo check 2>&1 | head -n 16
```

```text title="Example run"
    Checking nozzles v0.1.0 (/home/mira/rust/nozzles)
error[E0373]: closure may outlive the current function, but it borrows `cups`, which is owned by the current function
 --> src/main.rs:5:32
  |
5 |     let worker = thread::spawn(|| cups.iter().sum::<u32>());
  |                                ^^ ---- `cups` is borrowed here
  |                                |
  |                                may outlive borrowed value `cups`
  |
note: function requires argument type to outlive `'static`
 --> src/main.rs:5:18
  |
5 |     let worker = thread::spawn(|| cups.iter().sum::<u32>());
  |                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
help: to force the closure to take ownership of `cups` (and any other referenced variables), use the `move` keyword
  |
```

The compiler thinks further than most people: the new thread may live **longer** than this function. Then `cups` would be gone, and the thread would read freed memory. In C, exactly this happens, once a month, on the server. With `move`, the list **belongs** to the thread, and the question disappears.

### Handing things over: a channel

Two threads often have to talk with each other. The simplest way is like the hatch between kitchen and counter: one side puts something in, the other one takes it out. In Rust, this is a **channel**:

```rust title="src/main.rs"
use std::sync::mpsc;
use std::thread;

fn main() {
    let (sender, receiver) = mpsc::channel();

    let kitchen = thread::spawn(move || {
        for drink in ["Latte", "Tea", "Mocha"] {
            sender.send(drink).unwrap();
        }
    });

    for drink in receiver {
        println!("{drink} is ready");
    }
    kitchen.join().unwrap();
    println!("the kitchen is closed");
}
```

```bash
cargo run -q
```

```text
Latte is ready
Tea is ready
Mocha is ready
the kitchen is closed
```

1. `mpsc::channel()` gives two ends: one for sending, one for receiving.
2. `sender.send(x)` puts `x` in. The thread goes on at once.
3. `for drink in receiver` takes out one after the other. If nothing is there, it **waits**.
4. The loop ends when the last sender is gone. Here this happens at the end of the closure: `sender` belongs to it, so it is dropped there.

`mpsc` means *multiple producer, single consumer*: many may send, one receives.

:::tip[First visit?]
`spawn`, `join`, `move`, `channel`: with these four words, you can already make most programs faster. Then read "Borrowing with a scope", because you will use it most often in practice. "How many threads?" can wait.
:::

## Why this matters

Between 1985 and 1987, the *Therac-25*, a machine for radiation therapy, gave six patients far too much radiation. Several died. One of the causes: two parts of the program ran at the same time. If the operator typed very quickly, one part changed a value while the other one was still reading it. For months, nobody could reproduce it, because nobody in the workshop typed that fast.

Such a mistake is called a **data race**: two threads use the same memory at the same time, at least one of them writes, and nobody arranges the order. In C, C++, Java and Go, the program compiles all the same. In Rust, it does **not compile**. You have paid for this with the borrow checker. Now you get the reward.

## Objectives

After this page you can:

- start threads, wait for them, and take their results
- borrow data in threads with `thread::scope`
- connect threads with channels, and say when a channel ends
- slow down a fast sender, so that the memory does not fill up
- decide how many threads make sense
- deal with panics in threads

## Prerequisites

- [Closures](/programming/rust/19-closures/): `move`
- [Ownership](/programming/rust/08-ownership/) and [Borrowing](/programming/rust/09-borrowing/)

## Mental model

```scene
title A kitchen with a hatch
m person 0,0.8 "main" "takes orders"
a run 45,0 "Thread A" ""
b run 45,0.8 "Thread B" ""
c run 45,1.6 "Thread C" ""
r pipe 90,0.8 "Channel" "ready cups"
m -- a
m -- b
m -- c
a -- r
b -- r
c -- r
step main starts three workers and gives each one its part. From now on, the part belongs to the worker. | m>a "1 to 10"; m>b "11 to 20"; m>c "21 to 30" | a,b,c
step They all work at the same time. Nobody sees what is on the table of the others. So nobody can disturb anybody. | | a,b,c
step Whoever is ready puts the result into the channel. The order is that of finishing, not that of starting. | b>r "B is first" green | r
step The others follow. | a>r "A" green; c>r "C" green | r
step When the last sender is gone, the receiver knows: nothing more is coming. | | r
```

The sentence for it comes from the world of Go: **do not communicate by sharing memory, share memory by communicating.** In Rust, it is even stricter: whatever you send, you no longer have.

## In depth

### Sending means giving away

```rust fails title="src/main.rs"
use std::sync::mpsc;

fn main() {
    let (sender, receiver) = mpsc::channel();
    let order = String::from("Latte");
    sender.send(order).unwrap();
    println!("{order}");
    println!("{}", receiver.recv().unwrap());
}
```

```bash
cargo check 2>&1 | grep -E '^error|value (moved|borrowed)'
```

```text
error[E0382]: borrow of moved value: `order`
  |                 ----- value moved here
  |                ^^^^^ value borrowed here after move
error: could not compile `nozzles` (bin "nozzles") due to 1 previous error
```

In Go, you can go on changing a value after sending it, and then two threads work on it. Here, ownership prevents it. And it costs nothing: only the few bytes of the `String` go through the channel (pointer, length, capacity), not the text.

### Which values may go to another thread?

Two traits give the answer. You never write them yourself, the compiler works them out:

| Trait | Means | Not the case for |
| --- | --- | --- |
| `Send` | The value may be **moved** into another thread | `Rc<T>`, `MutexGuard` |
| `Sync` | Several threads may **look at it** at the same time (`&T` is `Send`) | `Cell<T>`, `RefCell<T>`, `Rc<T>` |

```rust fails title="src/main.rs"
use std::rc::Rc;
use std::thread;

fn main() {
    let menu = Rc::new(String::from("Latte"));
    let copy = Rc::clone(&menu);
    thread::spawn(move || println!("{copy}")).join().unwrap();
    println!("{menu}");
}
```

```bash
cargo check 2>&1 | grep -A 1 -E '^error|= help'
```

```text title="Example run"
error[E0277]: `Rc<String>` cannot be sent between threads safely
   --> src/main.rs:7:19
--
    = help: within `{closure@src/main.rs:7:19: 7:26}`, the trait `Send` is not implemented for `Rc<String>`
note: required because `copy` is used within this closure
--
error: could not compile `nozzles` (bin "nozzles") due to 1 previous error
```

`Rc` counts its owners with a normal number. If two threads count at the same time, a count is lost, and the memory is freed too early. `Arc` (*atomic reference counted*) counts in a way that is safe for threads, and it is used in exactly the same way. More about it on the next page.

A struct is `Send` if all its fields are. That is why the message sometimes names a type deep inside. Read the `note:` lines: they show the way there.

### Borrowing with a scope

With `spawn`, everything must be moved in, or live for ever. Often this is annoying: four threads should only **read** one large list. `thread::scope` solves it. It guarantees that all threads have finished before it returns:

```rust title="src/main.rs"
use std::thread;

fn main() {
    let cups: Vec<u64> = (1..=1_000).collect();
    let size = cups.len().div_ceil(4);

    let sums: Vec<u64> = thread::scope(|s| {
        let workers: Vec<_> = cups
            .chunks(size)
            .map(|part| s.spawn(move || part.iter().sum::<u64>()))
            .collect();
        workers.into_iter().map(|w| w.join().unwrap()).collect()
    });

    println!("{sums:?}");
    println!("{} from {} values", sums.iter().sum::<u64>(), cups.len());
}
```

```bash
cargo run -q
```

```text
[31375, 93875, 156375, 218875]
500500 from 1000 values
```

```boxes
title One list, four windows, nothing copied
row cups
seg 1 to 250 | thread 1 | blue
seg 251 to 500 | thread 2 | green
seg 501 to 750 | thread 3 | orange
seg 751 to 1000 | thread 4 | purple
row Sums
seg 31375 | | blue
seg 93875 | | green
seg 156375 | | orange
seg 218875 | | purple
```

1. `thread::scope(|s| ...)` opens a room. `s.spawn` starts threads **in** it.
2. `cups.chunks(size)` gives four windows into the list, without copying. The threads **borrow** them.
3. At the end of the scope, Rust waits for all threads. So nobody can hold a window after that, and `cups` can be used again.
4. The results come in the order of the `join`s, not in the order of finishing. That is why the output is the same each time.

Also note the `collect()` after the first `map`. Iterators are lazy: without it, each thread would only be started when the one before had already been joined. The program would be right, but not one bit faster. A popular mistake!

With `chunks_mut`, each thread even gets a part that it may **write** to. The borrow checker knows that the parts do not overlap.

### Several senders, and the end of a channel

```rust title="src/main.rs"
use std::sync::mpsc;
use std::thread;

fn main() {
    let (sender, receiver) = mpsc::channel();

    thread::scope(|s| {
        for branch in ["station", "harbour", "market"] {
            let sender = sender.clone();
            s.spawn(move || {
                for cups in 1..=2 {
                    sender.send((branch, cups)).unwrap();
                }
            });
        }
        drop(sender);

        let mut all: Vec<_> = receiver.iter().collect();
        all.sort();
        println!("{all:?}");
    });
}
```

```bash
cargo run -q
```

```text
[("harbour", 1), ("harbour", 2), ("market", 1), ("market", 2), ("station", 1), ("station", 2)]
```

Each thread has its own copy of the sender. And then this inconspicuous `drop(sender)`: the **original** still belongs to `main`. As long as it lives, more could come, so the loop at the receiver would wait for ever. This is the most frequent mistake with channels. The break-fix scenario is about it.

The rules for the end:

| Situation | What happens |
| --- | --- |
| All senders are gone | The receiver takes out the rest, then the loop ends (`recv` gives `Err`) |
| The receiver is gone | `send` gives an `Err`, with the value in it. The thread can stop working |
| Nothing there, senders alive | `recv` waits. `try_recv` comes back at once, `recv_timeout` after a time |

### A fast sender and a slow receiver

`mpsc::channel()` has no limit. If orders come in faster than they are brewed, they pile up until the memory is full. The solution is a channel with a **limited number of places**:

```rust title="src/main.rs"
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

fn main() {
    let (sender, receiver) = mpsc::sync_channel(2);
    let start = Instant::now();

    let counter = thread::spawn(move || {
        for order in 1..=6 {
            sender.send(order).unwrap();
            println!("{:>3} ms: order {order} accepted", start.elapsed().as_millis() / 50 * 50);
        }
    });

    for _order in receiver {
        thread::sleep(Duration::from_millis(100));
    }
    counter.join().unwrap();
}
```

```bash
cargo run -q
```

```text title="Example run"
  0 ms: order 1 accepted
  0 ms: order 2 accepted
  0 ms: order 3 accepted
100 ms: order 4 accepted
200 ms: order 5 accepted
300 ms: order 6 accepted
```

```boxes
title A channel with two places
row In the kitchen
seg order 1 | is being brewed | green | 1
row In the channel
seg order 2 | waits | blue | 1
seg order 3 | waits | blue | 1
row At the counter
seg order 4 | send() waits until a place is free | red | 1
```

The first three go in at once: one is already being brewed, two are waiting. From then on, `send` **waits** until a place is free. The counter becomes as slow as the machine. This is called **backpressure**, and it is one of the most important ideas for stable systems. You will meet it again with Tokio, web services and message queues.

Remember it like this: every queue needs a limit. If you do not set it, the memory of the computer sets it, and at night.

`sync_channel(0)` has no place at all: sender and receiver must meet, hand in hand.

### What if a thread panics?

```rust panics title="src/main.rs"
use std::thread;

fn main() {
    let worker = thread::spawn(|| {
        let beans: Vec<u32> = Vec::new();
        beans[0]
    });
    match worker.join() {
        Ok(first) => println!("{first}"),
        Err(_) => println!("the worker is gone, the program lives on"),
    }

    thread::scope(|s| {
        s.spawn(|| panic!("no milk"));
    });
    println!("nobody gets here");
}
```

```bash
cargo run -q 2>&1 | grep -v 'note:'
echo "exit code ${PIPESTATUS[0]}"
```

```text title="Example run"

thread '<unnamed>' (5235) panicked at src/main.rs:6:14:
index out of bounds: the len is 0 but the index is 0
the worker is gone, the program lives on

thread '<unnamed>' (5236) panicked at src/main.rs:14:20:
no milk

thread 'main' (5172) panicked at src/main.rs:13:5:
a scoped thread panicked
exit code 101
```

- A panic ends only **its** thread. `join` gives an `Err`. So check it: with `.join().unwrap()`, the panic is passed on. That is nearly always what you want.
- If nobody calls `join`, the thread dies **silently**. The message stands in the log, and the program goes on without this worker. Bad: a service that looks healthy and no longer does anything.
- A scope passes on the panic by itself, if you have not fetched it with `join`.

### How many threads?

A thread is not free. It has its own stack (2 megabytes of address space, of which only the used part really costs memory), and starting takes some time. Let us measure:

```rust title="src/main.rs"
use std::hint::black_box;
use std::thread;
use std::time::Instant;

fn work(from: u64, to: u64) -> u64 {
    (from..to).map(|n| black_box(n) % 7).sum()
}

fn main() {
    println!("cores: {:?}", thread::available_parallelism());

    let start = Instant::now();
    for _ in 0..1_000 {
        thread::spawn(|| {}).join().unwrap();
    }
    println!("starting a thread: {} microseconds", start.elapsed().as_micros() / 1_000);

    const N: u64 = 400_000_000;
    for threads in [1, 2, 4, 8, 64] {
        let start = Instant::now();
        let sum: u64 = thread::scope(|s| {
            let part = N / threads;
            let all: Vec<_> = (0..threads).map(|i| s.spawn(move || work(i * part, (i + 1) * part))).collect();
            all.into_iter().map(|w| w.join().unwrap()).sum()
        });
        println!("{threads:>2} threads: {:>4} ms (sum {sum})", start.elapsed().as_millis());
    }
}
```

```bash
cargo run -q --release
```

```text title="Example run"
cores: Ok(4)
starting a thread: 53 microseconds
 1 threads:  475 ms (sum 1199999997)
 2 threads:  366 ms (sum 1199999997)
 4 threads:  189 ms (sum 1199999997)
 8 threads:  167 ms (sum 1199999997)
64 threads:  169 ms (sum 1199999997)
```

- `black_box` prevents the compiler from calculating the result in advance.
- Up to the number of cores, it becomes clearly faster. After that, hardly anything is gained: 64 threads are not better than 8, they only take turns. (Small differences are chance. Our computer is a virtual one and shares its cores with others. Your numbers will look different, but the pattern will be the same.)
- For work that **calculates**: as many threads as cores. `available_parallelism()` tells you, and it also respects the limits of a container.
- For work that mostly **waits** (network, disk): more threads can make sense. With thousands of waiting tasks, `async` is better, from the page after next on.
- Never start one thread **per request** without a limit. 10,000 guests, 10,000 threads, and the computer only administrates.

For calculations on lists, the crate `rayon` does everything at once: `cups.par_iter().map(f).sum()`. It divides the work itself, and if one thread is ready earlier, it takes work from the others. In real projects, this is usually the best choice.

## Worked example

[Our log analyser](/programming/rust/27-project-log-analyser/) used one core. Now four. The question is not "how do I start threads?" but "**what can be split up?**"

**1. What are the independent parts?** Every line stands on its own. So the file can be cut, if the cuts are at line breaks.

**2. What does each part need of its own?** Its own counters. Nobody writes into a common table. That's why no lock is needed.

**3. How are the results put together?** Add them up. (For the histogram, we have written `merge` for exactly this.)

```rust title="src/main.rs"
use std::collections::BTreeMap;
use std::thread;

type Counts = BTreeMap<String, u32>;

/// Cuts a text into about `n` parts, always behind a line break.
fn split_at_lines(mut text: &str, n: usize) -> Vec<&str> {
    let size = text.len().div_ceil(n).max(1);
    let mut parts = Vec::new();
    while !text.is_empty() {
        let after = text.as_bytes().iter().skip(size - 1).position(|b| *b == b'\n');
        let end = after.map_or(text.len(), |i| size + i);
        let (part, rest) = text.split_at(end);
        parts.push(part);
        text = rest;
    }
    parts
}

fn count(part: &str) -> Counts {
    let mut counts = Counts::new();
    for status in part.lines().filter_map(|l| l.split(' ').nth(1)) {
        *counts.entry(status.to_string()).or_default() += 1;
    }
    counts
}

fn merge(mut all: Counts, part: Counts) -> Counts {
    for (status, n) in part {
        *all.entry(status).or_default() += n;
    }
    all
}

fn main() {
    let log: String = (0..100_000).map(|i| format!("/order/{i} {}\n", if i % 50 == 0 { 500 } else { 200 })).collect();
    let parts = split_at_lines(&log, 4);
    let total = thread::scope(|s| {
        let workers: Vec<_> = parts.iter().map(|p| s.spawn(|| count(p))).collect();
        workers.into_iter().map(|w| w.join().unwrap()).fold(Counts::new(), merge)
    });
    println!("{} parts, {total:?}", parts.len());
    assert_eq!(total, count(&log), "the same as with one thread");
}
```

```bash
cargo run -q
```

```text
4 parts, {"200": 98000, "500": 2000}
```

- Cutting at a line break (a byte that never appears inside another character in UTF-8) is always safe for `split_at`.
- The last line of `main` is the most important test for all parallel programs: **the result must be the same as with one thread.**

This pattern is called *map and reduce*: calculate in parts, then put together. Whole data centres work according to it.

**What you should remember:** What is independent? What does each one need of its own? How is it put together? If you can answer these three questions, the threads are only writing work.

## Demo lab

1. `./28-threads-and-channels/setup.sh`, then `cd ~/rust-labs/28-threads-and-channels`.
2. `TASK.md` describes three functions: `best_day` (calculate in parts with a scope), `brew_all` (orders go through a limited channel to four nozzles, and the results come back), and `first_answer` (ask three price services at once and take the quickest).
3. The tests check the results, and also the **time**: with one thread, they are too slow.
4. `cargo test`, then compare with the solution.
5. `./28-threads-and-channels/teardown.sh`

## Exercises

**Recall**

1. What happens to a running thread when `main` ends?
2. When does the loop `for x in receiver` end?
3. What does it mean that a type is `Send`?

**Apply**

4. Write a function `max_of(list: &[u32]) -> Option<u32>` that uses two threads in a scope.
5. A thread is to report its progress every second, while `main` waits. Which tool do you use?
6. How do you wait for a result for at most 2 seconds?

**Troubleshoot**

7. A program with `list.iter().map(|x| s.spawn(...)).map(|w| w.join().unwrap()).sum()` is exactly as slow as with one thread. Why?
8. `closure may outlive the current function, but it borrows ...`. Name two repairs.
9. The memory of a service grows whenever the database is slow. Two threads are connected by `mpsc::channel()`. What do you change?

**Design**

10. 10,000 pictures are to be made smaller. 8 cores. How many threads, and how do you distribute the pictures?
11. When is it **not** worth splitting up?
12. A worker thread of a service may panic. What should the service do?

<details>
<summary>Solutions</summary>

1. It is stopped in the middle, without `Drop`. So `join` the threads whose work matters.
2. When all senders have been dropped and everything has been taken out.
3. It may be moved into another thread.
4. `let (a, b) = list.split_at(list.len() / 2); thread::scope(|s| { let w = s.spawn(|| a.iter().max()); b.iter().max().max(w.join().unwrap()).copied() })`
5. A channel. `main` receives and prints. Not a common variable.
6. `receiver.recv_timeout(Duration::from_secs(2))`.
7. Iterators are lazy: start, join, start, join. Put `collect::<Vec<_>>()` in between.
8. `move`, or `thread::scope` if you want to go on using the data afterwards.
9. `mpsc::sync_channel(100)`: then the sender waits. Also decide what should happen to those who wait too long.
10. 8 threads (`available_parallelism`), since it is calculation. Not in 8 fixed parts, because pictures are of different size: a common queue, from which each one takes the next picture. Or `rayon`, which does this.
11. When the work takes less time than starting the threads (some 10 microseconds), when the parts depend on each other, or when the disk is the limit and not the processor.
12. Notice it (`join`, or the end of the channel), log it, and either start the worker again or end the whole service, so that something above it restarts it. Never go on silently.

</details>

## Break-fix scenario

Time limit: 15 minutes. `./28-threads-and-channels/break.sh`, then `~/rust-labs/28-threads-and-channels-broken`.

**The message:** "The evening report prints nothing at all, and the program never ends. The processor does nothing, either."

<details>
<summary>Solution</summary>

1. `timeout 5 cargo run` confirms it: silence. 0 percent processor means: somebody **waits**. (An endless loop would be at 100 percent.)
2. Who can wait here? `join` and `recv`. The branches have finished. So it is the loop `for sale in receiver`.
3. When does this loop end? When **all** senders are gone. Count them: three copies in the threads, and the original in `main`. It lives until the end of `main`, which is never reached.
4. Repair: `drop(sender);` after the loop that starts the threads. Or better, so that nobody forgets it: give the original away to the last thread, or create the channel in a function of its own that only returns the receiver.
5. To see where a hanging program is waiting: `gdb -p PID`, then `thread apply all bt` (*backtrace* of all threads).

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does thread::spawn do?
- Runs the closure and waits for it
+ Starts a new thread and returns at once
- Runs the closure when the program ends
! For waiting, there is join.

? main ends, and a thread is still working. What happens?
- The program waits for the thread
+ The program ends, and the thread is stopped
- The thread goes on in the background
! Whoever wants the work to be finished must call join.

? Type the keyword before the closure that gives the captured values to the thread.
= move
! Then the values belong to the thread, and nobody has to ask how long they live.

? Which tool allows threads to borrow local data?
= thread::scope | std::thread::scope | scope
! It guarantees that all threads are finished before the data goes away.

? Why must the original sender often be dropped?
- To save memory
+ Because the receiver waits as long as any sender still exists
- Because only three senders are allowed
! It is the most frequent reason for hanging programs with channels.

? What does sync_channel(2) do when two values are already waiting?
- It throws away the oldest one
- It gives an error
+ send waits until there is room
! So a fast sender adapts to a slow receiver.

? Which type may not be moved into another thread?
- String
+ Rc<String>
- Arc<String>
! Rc counts with a normal number. For threads there is Arc.

? 8 cores, pure calculation. How many threads are a good start? Type the number.
= 8
! More would only take turns on the same cores.

? A thread panics. What happens to the others?
+ They go on, and join on the thread gives an Err
- All threads stop at once
- The program ends with exit code 101 in any case
! That is why nobody notices it if you never look at the handle.

? Half of the work can not be split up. What is the most that you can gain, with any number of cores? Type the factor.
= 2 | 2x | two
! The half that runs alone always remains. That is Amdahl's law.
```

## Common mistakes

- **No `join`.** The program ends too early, and sometimes the last lines are missing. "Sometimes" is the sign.
- **`map(spawn).map(join)` without `collect`.** Everything one after the other.
- **Forgotten `drop(sender)`.** The receiver waits for ever.
- **Channels without a limit** between a fast and a slow part.
- **`sleep` to wait for another thread.** It works on your laptop. Use `join` or a channel.
- **One thread for each small thing.** Starting costs more than the work itself.

## In production

- Give threads names: `thread::Builder::new().name("brewer-1".into()).spawn(...)`. The name stands in panic messages, in `top -H` and in the debugger. Worth gold at night.
- `thread::available_parallelism()` looks at the cgroup limits of a container. Still make the number settable: the best number is found by measuring.
- Measure whether splitting up helps **before** you make the code more complicated. A better algorithm with one thread often wins against four threads.
- The crate `crossbeam-channel` has channels with **several receivers** and a `select!` over several channels. For worker pools, it is more comfortable than `mpsc`.

## The same idea in other languages

| | Rust | [Python](/programming/python/23-other-programs/) | [Go](/programming/go/20-goroutines/) |
| --- | --- | --- | --- |
| Start | `thread::spawn`, a thread of the operating system | `threading.Thread`, or processes | `go f()`, a light goroutine |
| Calculates at the same time? | Yes | Usually not: the common Python has a lock (the GIL). Therefore processes | Yes |
| Wait | `join()` | `join()` | `sync.WaitGroup` |
| Queue | `mpsc::sync_channel(n)` | `queue.Queue(maxsize=n)` | [`make(chan T, n)`](/programming/go/21-channels/) |
| Who ends the queue? | Dropping the last sender | A special value, or `shutdown()` | `close(ch)`, only once, and only by the sender |
| Data race | Does not compile | Rare, but possible | Compiles. `go test -race` finds many |

A Go program starts 100,000 goroutines without a problem. In Rust, `async` tasks have this role. They come on the page "Tokio".

## Oral questions

1. What is the difference between `spawn` and `scope`? (See [Borrowing with a scope](#borrowing-with-a-scope).)
2. Why can there be no data race in safe Rust? ([Which values may go to another thread?](#which-values-may-go-to-another-thread))
3. What is backpressure, and what happens without it? ([A fast sender and a slow receiver](#a-fast-sender-and-a-slow-receiver))
4. How do you find out how many threads are right? ([How many threads?](#how-many-threads))
5. How do you make an existing calculation parallel? Which three questions do you ask? ([Worked example](#worked-example))

## Cheat sheet

| You want | Write |
| --- | --- |
| Start a thread | `let h = thread::spawn(move \|\| ...);` |
| Wait and take the result | `h.join().unwrap()` |
| Borrow local data | `thread::scope(\|s\| { s.spawn(\|\| ...); })` |
| Cut a list | `list.chunks(n)`, `list.chunks_mut(n)` |
| Channel, unlimited | `mpsc::channel()` |
| Channel with a limit | `mpsc::sync_channel(100)` |
| Take out everything | `for x in receiver` |
| Take out, do not wait | `receiver.try_recv()` |
| Wait for a limited time | `receiver.recv_timeout(d)` |
| Number of cores | `thread::available_parallelism()` |
| Everything parallel, simply | crate `rayon`: `.par_iter()` |

## Primary sources

- [The Rust book, chapter 16: Fearless concurrency](https://doc.rust-lang.org/book/ch16-00-concurrency.html)
- [`std::thread`](https://doc.rust-lang.org/std/thread/) and [`std::sync::mpsc`](https://doc.rust-lang.org/std/sync/mpsc/)
- [rayon](https://docs.rs/rayon/) and [crossbeam-channel](https://docs.rs/crossbeam-channel/)
- N. Leveson, C. Turner: *An Investigation of the Therac-25 Accidents* (1993)

```next
win Bruna uses all four nozzles, and the compiler guarantees that nobody gets in anybody's way.
hook But there is only **one** milk tank, and four nozzles want to know how much is left. They cannot each have a tank of their own. How do four threads change one single number?
/programming/rust/29-shared-state/ | Shared state
```
