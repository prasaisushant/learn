---
title: Atomics and memory ordering
description: Numbers that several threads change without a lock, why the processor may change the order of your lines, and how to build a lock yourself.
sidebar:
  label: Atomics and memory ordering
  order: 30
---

*Tested with Rust 1.100.1 (edition 2024) on an x86-64 computer with 4 cores. Time: about 100 minutes with the lab.*

```story
"Do you want to see something that cannot happen?", asks Zoë.
Two notes lie on the table, both with a 0. Lena writes a 1 on hers, and then looks at Zoë's. Zoë writes a 1 on hers, and then looks at Lena's. Whoever looks second must see a 1, no matter how fast they are.
Zoë lets the computer play it 100,000 times. "In a handful of rounds, **both** have seen a 0", she says.
"Impossible", says Lena. "Then both looked before both wrote!" "Exactly", says Zoë. "Your processor does not do things in the order in which you have written them. It only acts as if."
```

```guess
? Why does a processor carry out steps in another order than you have written them?
- Because of errors in production
+ Because it is faster not to wait, and a single thread never notices it
- Because Rust's compiler has a mistake
! Writing to memory takes long. So the core puts the value into a small note pad and goes on at once. Only **other** cores can notice that the value is not yet there. Today you will learn how to say "here, the order is important".
```

## The basics first

### Adding in one single step

`count += 1` consists of three steps: read, add, write back. For a processor, there is also a special command that does all three in **one**, so that nobody can get in between. A number that is changed like this is called **atomic** (from the Greek word for "indivisible").

```bash
cargo new counter -q
cd counter
```

```rust title="src/main.rs"
use std::sync::atomic::{AtomicU32, Ordering};
use std::thread;

static CUPS: AtomicU32 = AtomicU32::new(0);

fn main() {
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..100_000 {
                    CUPS.fetch_add(1, Ordering::Relaxed);
                }
            });
        }
    });
    println!("{}", CUPS.load(Ordering::Relaxed));
}
```

```bash
cargo run -q
```

```text
400000
```

1. `AtomicU32` is a `u32` with special doors. There are also `AtomicU64`, `AtomicUsize`, `AtomicBool` and others.
2. `fetch_add(1, ...)` adds 1 and gives back the **old** value. No lock, no `mut`.
3. `load` reads, `store` writes.
4. `Ordering::Relaxed` says how strict the order must be. For a pure counter, the least strict one is right. We come to the others in a moment.

What happens if it is **not** in one step? We take it apart, on purpose:

```rust title="src/main.rs"
use std::sync::atomic::{AtomicU32, Ordering};
use std::thread;

static CUPS: AtomicU32 = AtomicU32::new(0);

fn main() {
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..100_000 {
                    let old = CUPS.load(Ordering::Relaxed);
                    CUPS.store(old + 1, Ordering::Relaxed);
                }
            });
        }
    });
    println!("{}", CUPS.load(Ordering::Relaxed));
}
```

```bash
cargo run -q
```

```text title="Example run"
157166
```

A large part of the cups is lost. Each access on its own is atomic, but not the two together. The same gap as with the milk tank on the page before.

### A stop sign

The second most common use is a flag: "please stop".

```rust title="src/main.rs"
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::Duration;

fn main() {
    let stop = AtomicBool::new(false);
    thread::scope(|s| {
        s.spawn(|| {
            while !stop.load(Ordering::Relaxed) {
                thread::sleep(Duration::from_millis(5));
            }
            println!("the worker cleans up");
        });
        thread::sleep(Duration::from_millis(20));
        stop.store(true, Ordering::Relaxed);
    });
    println!("done");
}
```

```bash
cargo run -q
```

```text
the worker cleans up
done
```

:::tip[First visit?]
Counters with `fetch_add`, flags with `AtomicBool`: take these two with you, with `Relaxed`, and use `Mutex` for everything else. This is enough for years. The rest of the page explains how the machine works underneath. It is one of the most difficult subjects of this course, and one of the most beautiful. Come back when you are curious.
:::

## Why this matters

In 2014, a fault was repaired in the Linux kernel. In 2015, companies still met it on their servers and searched for weeks: programs stopped now and then, for no reason, for ever. The lock was free, but a waiting thread was never woken up. In the code of the `futex`, on which every `Mutex` is built, a **barrier** was missing in one path. It is a command to the processor: "first finish what you have written, then look". On most computers, it worked by chance. On certain processors with many cores, programs hung after days.

You will rarely write such code yourself. But whoever debugs services must know that it exists, and must recognise it when somebody proposes "let's just do it without a lock, it's faster".

## Objectives

After this page you can:

- use atomic numbers and flags correctly
- write a value depending on the old one, with `try_update` and `compare_exchange`
- explain why cores see things in a different order
- choose between `Relaxed`, `Release` / `Acquire` and `SeqCst`
- build a simple lock, and explain why you do not use it
- check such code with `loom`, which tries all orders

## Prerequisites

- [Threads and channels](/programming/rust/28-threads-and-channels/), [Shared state](/programming/rust/29-shared-state/)

## Mental model

```scene
title Each core has a note pad
a gear 0,0 "Core 1" ""
b gear 100,0 "Core 2" ""
p list 25,0.8 "Note pad 1" "not yet sent"
q list 75,0.8 "Note pad 2" "not yet sent"
m db 50,1.6 "Memory" "A = 0, B = 0"
a -- p
b -- q
p -- m
q -- m
a -- m
b -- m
step Core 1 writes A = 1. The memory is slow, so the value only goes onto the note pad. | a>p "A = 1" blue | p
step Core 2 writes B = 1, also onto its note pad. | b>q "B = 1" blue | q
step Core 1 reads B from the memory. There is still a 0. | m>a "B = 0" red | a
step Core 2 reads A. There is still a 0, too. | m>b "A = 0" red | b
step Only now, the note pads are sent off. Too late. Both have seen a 0. | p>m "A = 1" gray; q>m "B = 1" gray | m
step `SeqCst` means: send off the note pad **before** you read on. Then it cannot happen. | a>p>m "A = 1" green; m>a "B" green | a,m
```

The compiler does similar things: it moves lines if a single thread does not notice. So there are **two** who change the order, the compiler and the processor. An `Ordering` binds both of them.

## In depth

### Seeing the impossible

Here is Zoë's game. `Barrier` is a meeting point: `wait()` lets nobody go on until both are there, so that both begin at the same time.

```rust title="src/main.rs"
use std::sync::Barrier;
use std::sync::atomic::{AtomicU32, Ordering};
use std::thread;

static A: AtomicU32 = AtomicU32::new(0);
static B: AtomicU32 = AtomicU32::new(0);

/// Plays 100,000 rounds. How often have both seen a 0?
fn play(order: Ordering, order_read: Ordering) -> u32 {
    let together = Barrier::new(2);
    let seen = [AtomicU32::new(9), AtomicU32::new(9)];
    let player = |me: usize, mine: &AtomicU32, other: &AtomicU32| {
        let mut both_zero = 0;
        for _ in 0..100_000 {
            together.wait();
            mine.store(1, order);
            let value = other.load(order_read);
            seen[me].store(value, Ordering::Relaxed);
            together.wait();
            both_zero += u32::from(seen.iter().all(|s| s.load(Ordering::Relaxed) == 0));
            together.wait();
            mine.store(0, Ordering::Relaxed);
        }
        both_zero
    };
    thread::scope(|s| {
        s.spawn(|| player(1, &B, &A));
        player(0, &A, &B)
    })
}

fn main() {
    println!("Relaxed: {} times", play(Ordering::Relaxed, Ordering::Relaxed));
    println!("SeqCst:  {} times", play(Ordering::SeqCst, Ordering::SeqCst));
}
```

```bash
cargo run -q --release
```

```text title="Example run"
Relaxed: 4 times
SeqCst:  0 times
```

There it is, the impossible. A few times in 100,000 rounds. Your number will be a different one, perhaps 0, so run it several times. This is what makes such mistakes so nasty: a thousand tests are green, and on Saturday it happens.

### The four orders

| Ordering | Promise | For |
| --- | --- | --- |
| `Relaxed` | This one number is changed without gaps. Says **nothing** about other memory | Counters, statistics, simple stop flags |
| `Release` (when writing) | Everything that I have written before is visible to whoever reads this value with `Acquire` | "The parcel is packed" |
| `Acquire` (when reading) | If I see the value of a `Release`, I also see everything that was written before it | "I open the parcel" |
| `AcqRel` | Both at once, for operations that read and write | `fetch_sub`, `compare_exchange` |
| `SeqCst` | In addition, all threads agree on **one** common order of all `SeqCst` operations | When two different atomics depend on each other, as in the game above |

`Release` and `Acquire` always go together, as a pair, on the **same** variable. Think of a parcel with a flag at the letter box:

```scene
title Pack first, then raise the flag
a person 0,0.6 "Sender" ""
p parcel 50,0 "DATA" "42"
f bell 50,1.2 "READY" "the flag"
b person 100,0.6 "Receiver" ""
a -- p
a -- f
p -- b
f -- b
step The sender puts the data into the box. | a>p "42" blue | p
step Then the sender raises the flag, with `Release`: "what I did before belongs to it". | a>f "true, Release" green | f
step The receiver sees the flag, with `Acquire`. | f>b "true, Acquire" green | b
step So the data is surely there. With `Relaxed`, the receiver could see the flag and still find the old, empty box. | p>b "42" green | b
```

```rust title="src/main.rs"
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::thread;

static DATA: AtomicU64 = AtomicU64::new(0);
static READY: AtomicBool = AtomicBool::new(false);

fn main() {
    thread::spawn(|| {
        DATA.store(42, Ordering::Relaxed);
        READY.store(true, Ordering::Release);
    });

    while !READY.load(Ordering::Acquire) {
        std::hint::spin_loop();
    }
    println!("{}", DATA.load(Ordering::Relaxed));
}
```

```bash
cargo run -q
```

```text
42
```

`DATA` itself may be `Relaxed`. The pair on `READY` arranges the order for everything before it. `spin_loop()` tells the processor: "I am only waiting", so that it saves energy.

An unpleasant truth: on x86 processors, `Relaxed` would work here as well, because this processor keeps such an order by itself. On ARM (telephones, new Macs, many cloud servers), it goes wrong now and then. "It works on my computer" says nothing here.

A `Mutex` does all this for you: `lock` is an `Acquire`, unlocking is a `Release`. That's why you always see the newest data after `lock`.

### Change only if nobody was quicker

`fetch_add`, `fetch_sub`, `fetch_max` are ready-made. For everything else, there is **compare and exchange**: "if there is still *this* value, put in *that* one. Otherwise tell me what is there."

```rust title="src/main.rs"
use std::sync::atomic::{AtomicU32, Ordering};
use std::thread;

struct Tank(AtomicU32);

impl Tank {
    /// Takes `ml` if there is enough, without a lock.
    fn take(&self, ml: u32) -> Result<u32, u32> {
        let mut now = self.0.load(Ordering::Relaxed);
        loop {
            let left = now.checked_sub(ml).ok_or(now)?;
            match self.0.compare_exchange_weak(now, left, Ordering::Relaxed, Ordering::Relaxed) {
                Ok(_) => return Ok(left),
                Err(newer) => now = newer,
            }
        }
    }
}

fn main() {
    let tank = Tank(AtomicU32::new(1_000));
    let taken: usize = thread::scope(|s| {
        let all = [(); 8].map(|()| s.spawn(|| (0..100).filter(|_| tank.take(30).is_ok()).count()));
        all.into_iter().map(|w| w.join().unwrap()).sum()
    });
    println!("{taken} times taken, {} ml left", tank.0.load(Ordering::Relaxed));
}
```

```bash
cargo run -q
```

```text
33 times taken, 10 ml left
```

Read `take` like a careful shopper:

1. Look: there are 1000.
2. Calculate: 970 would be left.
3. `compare_exchange`: "if there are **still** 1000, make 970 of it." If yes, done.
4. If somebody was quicker, you get the new number, and begin again at 2.

- The two orderings are for the case of success and the case of failure.
- `_weak` may also fail without a reason. On some processors, it is faster, and in a loop it does not matter.
- `try_update` writes this loop for you: `tank.try_update(Relaxed, Relaxed, |now| now.checked_sub(30))`. (In older code, you find it under the name `fetch_update`.)

This is called **optimistic**: work as if you were alone, and check at the end. You will meet the same idea again in databases (a `version` column) and in Kubernetes (`resourceVersion`).

### Building a lock yourself

With an `AtomicBool`, you can build a lock. We need `UnsafeCell` for it, the heart of all inner mutability, and `unsafe`, where **we** guarantee what the compiler cannot check. The page about unsafe Rust explains both thoroughly. Here, only look at the orders:

```rust title="src/main.rs"
use std::cell::UnsafeCell;
use std::ops::{Deref, DerefMut};
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;

pub struct SpinLock<T> {
    locked: AtomicBool,
    value: UnsafeCell<T>,
}

// SAFETY: the flag only ever lets one thread at the value.
unsafe impl<T: Send> Sync for SpinLock<T> {}

pub struct Guard<'a, T>(&'a SpinLock<T>);

impl<T> SpinLock<T> {
    pub const fn new(value: T) -> Self {
        Self { locked: AtomicBool::new(false), value: UnsafeCell::new(value) }
    }

    pub fn lock(&self) -> Guard<'_, T> {
        while self.locked.swap(true, Ordering::Acquire) {
            while self.locked.load(Ordering::Relaxed) {
                std::hint::spin_loop();
            }
        }
        Guard(self)
    }
}

impl<T> Deref for Guard<'_, T> {
    type Target = T;
    fn deref(&self) -> &T {
        // SAFETY: whoever has the guard has the lock.
        unsafe { &*self.0.value.get() }
    }
}

impl<T> DerefMut for Guard<'_, T> {
    fn deref_mut(&mut self) -> &mut T {
        // SAFETY: whoever has the guard has the lock, and `&mut self` is unique.
        unsafe { &mut *self.0.value.get() }
    }
}

impl<T> Drop for Guard<'_, T> {
    fn drop(&mut self) {
        self.0.locked.store(false, Ordering::Release);
    }
}

fn main() {
    let list = SpinLock::new(Vec::new());
    thread::scope(|s| {
        for n in 0..4 {
            let list = &list;
            s.spawn(move || (0..1_000).for_each(|i| list.lock().push(n * i)));
        }
    });
    println!("{} entries", list.lock().len());
}
```

```bash
cargo run -q --release
```

```text
4000 entries
```

- `swap(true)` puts in `true` and gives back what was there before. Only whoever gets back `false` has the lock.
- `Acquire` when locking, `Release` when unlocking: whoever comes next sees everything that the one before has written. If you make both `Relaxed`, the lock itself would still be right, but the **content** could be old.
- The inner loop only reads. So it does not fight for the memory with the others all the time.

It is called a *spin lock*, since it turns in circles while waiting. And that is why you should **not** use it: if the thread with the lock is put to sleep by the operating system, all others burn processor time for nothing. The `Mutex` of the standard library turns in circles for only a short time, and then goes to sleep properly (with the help of the kernel, `futex`).

### Letting a machine try all orders: loom

How do you test something that goes wrong once in 100,000 times, and only on another processor? **loom** replaces threads and atomics by its own, and plays through **all** possible orders, including those that only ARM would do:

```bash
cargo new --lib parcel -q
cd parcel
cargo add --dev loom -q
```

```rust title="src/lib.rs"
#[cfg(test)]
mod tests {
    use loom::sync::Arc;
    use loom::sync::atomic::{AtomicBool, AtomicU32, Ordering};
    use loom::thread;

    fn parcel(write: Ordering, read: Ordering) {
        loom::model(move || {
            let data = Arc::new(AtomicU32::new(0));
            let ready = Arc::new(AtomicBool::new(false));

            let (data2, ready2) = (Arc::clone(&data), Arc::clone(&ready));
            thread::spawn(move || {
                data2.store(42, Ordering::Relaxed);
                ready2.store(true, write);
            });

            if ready.load(read) {
                assert_eq!(data.load(Ordering::Relaxed), 42);
            }
        });
    }

    #[test]
    fn with_release_and_acquire() {
        parcel(Ordering::Release, Ordering::Acquire);
    }

    #[test]
    fn with_relaxed() {
        parcel(Ordering::Relaxed, Ordering::Relaxed);
    }
}
```

```bash
cargo test -q 2>&1 | grep -E 'panicked|left|right|^test result: F'
```

```text title="Example run"
thread 'tests::with_relaxed' (13388) panicked at src/lib.rs:19:17:
assertion `left == right` failed
  left: 0
 right: 42
test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Within milliseconds, and on an x86 computer on which this mistake could never happen in reality, loom has found the order in which the flag is there and the data is not. The test with `Release` and `Acquire` passes: there, no such order exists.

In real projects, you use `loom`'s types only in the tests, with `#[cfg(loom)]`. Whoever writes code with atomics that is more than a counter needs such a tool.

### False sharing: slow without a reason

Memory does not travel byte by byte between the cores, but in **cache lines** of 64 bytes. If two threads write to **different** numbers that lie in the same line, the line has to be sent back and forth all the time:

```bash
cd ..
```

```rust title="src/main.rs"
use std::hint::black_box;
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;
use std::time::Instant;

#[repr(align(128))]
struct Alone(AtomicU64);

fn run(name: &str, counters: [&AtomicU64; 4]) {
    let start = Instant::now();
    thread::scope(|s| {
        for counter in counters {
            s.spawn(move || {
                for _ in 0..20_000_000 {
                    black_box(counter).fetch_add(1, Ordering::Relaxed);
                }
            });
        }
    });
    println!("{name}: {} ms", start.elapsed().as_millis());
}

fn main() {
    let close = [0; 4].map(AtomicU64::new);
    let apart = [0; 4].map(|n| Alone(AtomicU64::new(n)));
    run("side by side  ", close.each_ref());
    run("128 bytes each", apart.each_ref().map(|a| &a.0));
}
```

```bash
cargo run -q --release
```

```text title="Example run"
side by side  : 1738 ms
128 bytes each: 225 ms
```

```boxes
title Two ways of putting four counters into memory
row Side by side
seg 1 | core 1 | blue | 1
seg 2 | core 2 | green | 1
seg 3 | core 3 | orange | 1
seg 4 | core 4 | purple | 1
seg one single line | travels back and forth | red | 3
row Apart
seg 1 | its own line | blue | 2
seg 2 | its own line | green | 2
seg 3 | its own line | orange | 2
seg 4 | its own line | purple | 2
```

The same work, the same number of threads, no common number. Only the distance is different. `#[repr(align(128))]` says: begin at an address that is divisible by 128. (Twice 64, because many processors fetch two lines at once.) The crate `crossbeam-utils` has `CachePadded` for this.

This is also the reason why a common atomic counter became slower with four threads on the page before: all of them pull at the same line.

## Worked example

The till wants to know: how many guests are being served **right now**, and what was the highest number today? Many threads, very often, so without a lock.

**1. Which numbers?** `now` and `highest`. Do they depend on each other? Yes: `highest` must never be smaller than `now`.

**2. First draft:** when a guest comes, `now.fetch_add(1)`. This gives the old number, so `new = old + 1`. Then `highest.fetch_max(new)`. When the guest leaves, `now.fetch_sub(1)`.

**3. The gap:** between the two lines, somebody who looks could see `now = 5, highest = 4`. Is this bad? For a display, no. The next moment, it is right again. We write it into the documentation. If it **were** bad, a `Mutex` with both numbers would be the right answer, and not a cleverer trick.

**4. Forgetting to count down?** Impossible, if a guard does it (`Drop`).

```rust title="src/main.rs"
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::thread;
use std::time::Duration;

#[derive(Default)]
struct Guests {
    now: AtomicU32,
    highest: AtomicU32,
}

struct Visit<'a>(&'a Guests);

impl Guests {
    fn arrives(&self) -> Visit<'_> {
        let new = self.now.fetch_add(1, Relaxed) + 1;
        self.highest.fetch_max(new, Relaxed);
        Visit(self)
    }

    /// For a display. `highest` may be one step behind for a moment.
    fn look(&self) -> (u32, u32) {
        (self.now.load(Relaxed), self.highest.load(Relaxed))
    }
}

impl Drop for Visit<'_> {
    fn drop(&mut self) {
        self.0.now.fetch_sub(1, Relaxed);
    }
}

fn main() {
    let guests = Guests::default();
    thread::scope(|s| {
        for _ in 0..5 {
            s.spawn(|| {
                let _visit = guests.arrives();
                thread::sleep(Duration::from_millis(50));
            });
        }
    });
    let _late = guests.arrives();
    println!("{:?}", guests.look());
}
```

```bash
cargo run -q
```

```text
(1, 5)
```

Why is `Relaxed` enough? Because no other data hangs on these numbers. Nobody concludes from "now = 0" that some memory may be freed. As soon as somebody does that (`Arc` does exactly this!), you need `Release` and `Acquire`.

**What you should remember:** Does other data hang on this number? No: `Relaxed`. Yes: `Release` and `Acquire`. Do two atomics depend on each other? Then take a `Mutex`.

## Demo lab

1. `./30-atomics/setup.sh`, then `cd ~/rust-labs/30-atomics`.
2. `TASK.md` describes three small tools: an `IdMaker` that never gives out a number twice, a `Limiter` that allows at most `n` requests per second without a lock, and a `Once` flag with which exactly one of many threads wins.
3. Write for each `Ordering` a comment with the reason. The solution does this, too. Compare the reasons, not only the code.
4. `cargo test`, then `./30-atomics/teardown.sh`.

## Exercises

**Recall**

1. What does `fetch_add` give back?
2. What does `Acquire` guarantee, and under which condition?
3. Why is `load` followed by `store` not a replacement for `fetch_add`?

**Apply**

4. Write `fn double(n: &AtomicU32)` that doubles the value safely.
5. A program should count how often each of the status classes 2xx to 5xx occurs. Which type do you take?
6. Exactly one of ten threads should do the cleaning. How do you decide which one, without a lock?

**Troubleshoot**

7. A flag `READY` and a table. Works for years, and after moving to ARM servers, there are empty tables once a day. Where do you look?
8. Four counters in an array, one for each thread. It is slower than with one thread. Why?
9. In a review, you see `Ordering::SeqCst` everywhere. Is this wrong?

**Design**

10. When is an atomic number **not** suitable, although it concerns only numbers?
11. A colleague has written a queue without locks, 200 lines with atomics. What do you ask?
12. How would you count requests in a web service with 32 cores if the counter itself becomes the bottleneck?

<details>
<summary>Solutions</summary>

1. The value before the addition.
2. If it reads a value that was written with `Release`, everything that the writer wrote before is visible.
3. Between the two, another thread can write. Its addition is then lost.
4. `n.try_update(Relaxed, Relaxed, |x| Some(x * 2)).ok();`, or a loop with `compare_exchange_weak`.
5. `[AtomicU64; 6]`, `counts[class].fetch_add(1, Relaxed)`.
6. `if !DONE.swap(true, AcqRel) { clean() }`: only the first one gets back `false`.
7. At the orderings: the table must be written before `READY.store(true, Release)`, and read after `READY.load(Acquire)`. With `Relaxed`, x86 hides the mistake. Better: `OnceLock`.
8. False sharing: they lie in the same cache line. Put them apart, or count in a local variable and add it once at the end.
9. Not wrong, but often a sign that nobody has thought about it. It costs a little time. More important is whether the algorithm is right, and `SeqCst` does not repair a wrong one.
10. When several numbers must fit together (balance and number of bookings), or when the calculation has several steps. Then `Mutex`.
11. Why not `crossbeam` or a `Mutex`? Where is the measurement that shows the lock was too slow? Is there a test with `loom`? Who can repair it in two years?
12. One counter per thread or core, each in its own cache line, and add them up only when somebody asks.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./30-atomics/break.sh`, then `~/rust-labs/30-atomics-broken`.

**The message:** "Our seats! 100 seats for the concert in the café, and 100-something tickets have been sold. We use atomics, so it must be safe!"

<details>
<summary>Solution</summary>

1. `cargo test` a few times: `sold` is above 100, a different number each time. So a race condition.
2. In `book`, there is `if self.free.load(..) > 0 { self.free.fetch_sub(1, ..); return true }`. Each line is atomic, both together are not.
3. When the last seat is there, three threads see `1`, and all three subtract. The number goes below 0, and with a `u32` this means 4,294,967,295 free seats. From now on, everybody gets a ticket.
4. Repair: `try_update` with `checked_sub`. It checks and changes in one step.
5. Note: atomics protect **one** operation. Whoever needs two needs `compare_exchange` or a lock.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does atomic mean?
- Especially small
+ Indivisible: nobody sees a half-finished step
- Without errors
! The processor does reading, calculating and writing in one step.

? Which ordering is enough for a pure counter?
= Relaxed | Ordering::Relaxed
! No other data hangs on it.

? What does fetch_add(1, ...) give back if there was a 5? Type the number.
= 5
! The old value. The new one is one more.

? Who may change the order of your lines, as long as a single thread does not notice?
- Only the compiler
- Only the processor
+ Both
! An Ordering binds both.

? Which pair belongs together for "pack the parcel, then raise the flag"?
+ Release when writing, Acquire when reading
- Acquire when writing, Release when reading
- Relaxed for both
! And both on the same variable, the flag.

? Type the name of the operation that only writes when the old value is still there.
= compare_exchange | compare_exchange_weak | compare and exchange
! If somebody was quicker, you get the new value and try again.

? Why does a wrong ordering often go unnoticed on x86?
- x86 has only one core
+ x86 keeps more of the order by itself than ARM does
- The compiler repairs it
! That is why loom, which also tries the other orders, is so valuable.

? What is false sharing?
- Two threads write the same number
+ Two threads write different numbers that lie in the same cache line
- A mutex that is never unlocked
! The line has to go back and forth between the cores all the time.

? Why should you not use the self-made spin lock?
- It is not safe
+ While waiting, it burns processor time, also if the owner of the lock is sleeping
- It only works with two threads
! Mutex goes to sleep properly after a short time.

? Two atomics always have to fit together. What is the simplest right solution?
+ A Mutex around both
- SeqCst for both
- Relaxed for both
! No ordering makes one step out of two operations.
```

## Common mistakes

- **`load`, then `store`** instead of a `fetch_...` operation.
- **"Atomic, therefore fast."** With many threads on one number, it is slow. A local counter is a hundred times faster.
- **`Relaxed` for a flag that announces other data.**
- **`SeqCst` as a remedy for a mistake that you have not understood.** The mistake becomes rarer, not gone.
- **Own lock-free structures** without `loom`, without a measurement, without a reason.
- **Waiting in a loop without sleeping** (`while !flag.load() {}`): 100 percent of a core for nothing. Use `Condvar`, a channel, or `thread::park`.

## In production

- Metrics libraries work with exactly these counters. You call `counter.inc()`, and below it is a `fetch_add(1, Relaxed)`.
- Stop flags: set in a signal handler, checked in the loop of the workers. In Stage 6, you use this for a graceful stop.
- If you move services to ARM servers (they are often cheaper), run your tests there, too. Not only build.
- Rust and C++20 have the same memory model. Whoever learns it here understands papers and kernels.

## The same idea in other languages

[Go](/programming/go/22-shared-memory/) has `sync/atomic` with `atomic.Int64`, always with the strictest order, the equivalent of `SeqCst`. So there is less to choose and less to do wrong. Java's `volatile` also means about this. In Python, the common interpreter has one large lock, so you hardly ever notice these effects, and `count += 1` can still lose something between threads.

## Oral questions

1. Why is `x += 1` with several threads not safe, and what makes it safe? (See [Adding in one single step](#adding-in-one-single-step).)
2. How can both players see a 0? ([Mental model](#mental-model))
3. Explain `Release` and `Acquire` with the parcel. ([The four orders](#the-four-orders))
4. How does a loop with `compare_exchange` work? Where else is this idea used? ([Change only if nobody was quicker](#change-only-if-nobody-was-quicker))
5. When do you prefer a `Mutex`? ([Worked example](#worked-example))

## Cheat sheet

| You want | Write |
| --- | --- |
| Count | `n.fetch_add(1, Relaxed)` |
| Remember the highest | `n.fetch_max(x, Relaxed)` |
| A stop flag | `AtomicBool`, `store(true, Relaxed)`, `load(Relaxed)` |
| Announce data | `store(true, Release)` and `load(Acquire)` |
| Exactly one wins | `!flag.swap(true, AcqRel)` |
| Change depending on the old value | `try_update(Relaxed, Relaxed, \|x\| ...)` |
| Wait for a short time | `std::hint::spin_loop()` |
| Put numbers apart | `#[repr(align(128))]` |
| Test all orders | crate `loom` |

## Primary sources

- Mara Bos: [Rust Atomics and Locks](https://marabos.nl/atomics/), the best book about this subject
- [`std::sync::atomic`](https://doc.rust-lang.org/std/sync/atomic/) and [the Rustonomicon about atomics](https://doc.rust-lang.org/nomicon/atomics.html)
- [loom](https://docs.rs/loom/)
- The kernel repair: [futex: Ensure get_futex_key_refs() always implies a barrier](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=76835b0ebf8a7fe85beb03c75121419a7dec52f0)
- P. McKenney: [Is Parallel Programming Hard?](https://mirrors.edge.kernel.org/pub/linux/kernel/people/paulmck/perfbook/perfbook.html), from the author of the kernel's memory model

```next
win You have watched your processor bend the order of things, and you know how to bind it.
hook A thread needs room and time. Bruna's new website has 10,000 guests at the same time, and nearly all of them are only waiting. Can **one** thread look after 10,000 of them?
/programming/rust/31-how-async-works/ | How async works
```
