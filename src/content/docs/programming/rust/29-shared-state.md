---
title: Shared state
description: Arc, Mutex, RwLock and Condvar, how locks go wrong (races, deadlocks, long waits), and how to choose between locks and channels.
sidebar:
  label: Shared state
  order: 29
---

*Tested with Rust 1.100.1 (edition 2024) on a computer with 4 cores. Time: about 90 minutes with the lab.*

```story
One milk tank, four nozzles. Nozzle 1 looks: 300 millilitres left. Enough for a Latte. At the same moment, nozzle 2 looks: 300 millilitres left. Enough for a Latte.
Both of them open the valve. A Latte needs 250.
"Half a Latte for each", says Ada, and mops the floor. "Both have looked properly. Both were right. And still it is wrong."
```

```guess
? Four threads each add 1 to a common number, 100,000 times. In a language without protection: what can come out at the end?
- Always 400,000
- Always a little less than 400,000
+ Any number up to 400,000, a different one each time
! Adding is three steps: read, calculate, write back. If two threads read the same old value, one of the additions is lost. In Rust, this program does not compile. Below, you will see what it asks for instead.
```

## The basics first

### One key for the storeroom

In the café, there is a storeroom with **one** key. Whoever wants to go in takes the key. Whoever comes in the meantime waits. After that, the key is hung up again. So there is never more than one person inside.

In a program, this is a **mutex** (*mutual exclusion*). In Rust, the special thing about it is: the data lies **inside** the storeroom. There is no way past the key.

```bash
cargo new tank -q
cd tank
```

```rust title="src/main.rs"
use std::sync::Mutex;

fn main() {
    let tank = Mutex::new(1000);

    {
        let mut milk = tank.lock().unwrap();
        *milk -= 250;
        println!("{milk} ml left");
    }

    println!("{}", tank.lock().unwrap());
}
```

```bash
cargo run -q
```

```text
750 ml left
750
```

1. `Mutex::new(1000)` puts the number into the storeroom.
2. `tank.lock()` waits for the key, and gives a **guard** (`MutexGuard`). With `*milk`, you get to the number, as with a reference.
3. At the `}`, the guard is dropped, and with it, the key is given back. There is no `unlock()` that you could forget. You know this principle from the page about smart pointers: `Drop`.
4. `unwrap()` is there for a rare case, which comes below ("poisoned").

### With several threads

```rust title="src/main.rs"
use std::sync::Mutex;
use std::thread;

fn main() {
    let cups = Mutex::new(0);

    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..100_000 {
                    *cups.lock().unwrap() += 1;
                }
            });
        }
    });

    println!("{}", cups.into_inner().unwrap());
}
```

```bash
cargo run -q
```

```text
400000
```

Exactly 400,000, each time. The threads only borrow `cups` with `&`, and still they may change the number: a mutex has **inner mutability**, like `RefCell`, but safe for threads. `into_inner()` takes the value out at the end, without a lock, because now nobody else has it.

### When threads live longer: Arc

With `thread::spawn`, nobody knows who will be finished last. So who owns the tank? **All of them together.** For this, there is `Arc`: like `Rc`, but its counter is safe for threads.

```rust title="src/main.rs"
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    let tank = Arc::new(Mutex::new(1000));
    let mut nozzles = Vec::new();

    for number in 1..=3 {
        let tank = Arc::clone(&tank);
        nozzles.push(thread::spawn(move || {
            let mut milk = tank.lock().unwrap();
            *milk -= 250;
            println!("nozzle {number}: {milk} ml left");
        }));
    }

    for nozzle in nozzles {
        nozzle.join().unwrap();
    }
    println!("at the end: {}", tank.lock().unwrap());
}
```

```bash
cargo run -q
```

```text title="Example run"
nozzle 1: 750 ml left
nozzle 2: 500 ml left
nozzle 3: 250 ml left
at the end: 250
```

`Arc::clone` does not copy the tank, only the entry ticket. `Arc<Mutex<T>>` is the most common combination: `Arc` for "belongs to several", `Mutex` for "one after the other".

:::tip[First visit?]
`Mutex` and `Arc` cover nine of ten cases. Then read "Check and act in one go" and "Deadlock", because the compiler does **not** protect you from these two. `RwLock` and `Condvar` can wait until you need them.
:::

## Why this matters

On 14 August 2003, the lights went out for 50 million people in the north-east of the United States and in Canada. In the control room of an electricity company, the alarm program had been silent for an hour. Two parts of the program had been allowed to write to the same data at the same time. The result was garbage, and the alarm hung in an endless loop. Nobody was told that anything was wrong, so nobody did anything.

The mistake had been in the program for years. It needed a few milliseconds of bad luck. The engineers needed weeks to find it in millions of lines of code.

Safe Rust makes exactly this kind of mistake impossible. But **not** every mistake with several threads is of this kind. This page shows both sides.

## Objectives

After this page you can:

- protect shared data with `Mutex` and `RwLock`, and share it with `Arc`
- tell a data race from a race condition, and avoid the second one
- keep locks short, and recognise guards that live too long
- prevent deadlocks, and find them in a hanging program
- wait for a condition with `Condvar`
- choose between a lock, a channel and an atomic number

## Prerequisites

- [Threads and channels](/programming/rust/28-threads-and-channels/)
- [Smart pointers](/programming/rust/21-smart-pointers/): `Rc`, `RefCell`, `Drop`

## Mental model

```scene
title One key
a run 0,0 "Nozzle 1" ""
b run 0,1.4 "Nozzle 2" ""
k key 45,0.7 "Key" "only one"
m db 95,0.7 "Milk" "300 ml"
a -- k
b -- k
k -- m
step Nozzle 1 takes the key. | a>k "lock()" blue | a,k
step Nozzle 2 also wants it. The key is not there. Nozzle 2 sleeps, and needs no processor time. | b>k "waits" orange | b
step Nozzle 1 looks and takes, both with the key in its hand. | a>k>m "300, enough: minus 250" green | m
step The guard is dropped. The key hangs there again. | k>a "}" gray | k
step Now nozzle 2 is woken up. It sees the new number, not the old one. | b>k>m "50, not enough!" red | b,m
```

## In depth

### Check and act in one go

This program compiles, has no data race, and is still wrong:

```rust title="src/main.rs"
use std::sync::Mutex;
use std::thread;
use std::time::Duration;

fn main() {
    let tank = Mutex::new(300_i32);
    thread::scope(|s| {
        for _ in 0..2 {
            s.spawn(|| {
                let enough = *tank.lock().unwrap() >= 250;
                thread::sleep(Duration::from_millis(10));
                if enough {
                    *tank.lock().unwrap() -= 250;
                }
            });
        }
    });
    println!("{} ml", tank.lock().unwrap());
}
```

```bash
cargo run -q
```

```text
-200 ml
```

```boxes
title The gap between looking and taking
row Nozzle 1
seg looks: 300 | lock | blue | 1
seg | nobody holds the lock | gray | 1.5
seg takes 250 | lock | red | 1
row Nozzle 2
seg | | gray | 0.5
seg looks: 300 | lock | blue | 1
seg | | gray | 1.2
seg takes 250 | lock | red | 1
```

Minus 200 millilitres. The key was given back between looking and taking. In this gap, the world changed. Such a mistake is called a **race condition**: the result depends on who is quicker.

| | Data race | Race condition |
| --- | --- | --- |
| What | Two threads use the same memory at the same time, unarranged | The order of correct steps is wrong |
| Consequence | Garbage, crash, anything | A wrong result |
| In safe Rust | Impossible | **Possible** |

The repair: one lock for the whole decision. And best of all, build it so that nobody can do it wrong:

```rust title="src/main.rs"
use std::sync::Mutex;
use std::thread;

struct Tank {
    milk: Mutex<u32>,
}

impl Tank {
    /// Takes `ml` if there is enough. Looks and takes under the same lock.
    fn take(&self, ml: u32) -> Result<u32, u32> {
        let mut milk = self.milk.lock().unwrap();
        match milk.checked_sub(ml) {
            Some(left) => {
                *milk = left;
                Ok(left)
            }
            None => Err(*milk),
        }
    }
}

fn main() {
    let tank = Tank { milk: Mutex::new(300) };
    let mut results: Vec<_> = thread::scope(|s| {
        let all = [(); 2].map(|()| s.spawn(|| tank.take(250)));
        all.into_iter().map(|w| w.join().unwrap()).collect()
    });
    results.sort();
    println!("{results:?}");
}
```

```bash
cargo run -q
```

```text
[Ok(50), Err(50)]
```

One got it, the other one was told that there are only 50 left. The mutex is now a **private field**, and the method is the only door. This is the best pattern for shared data: callers do not even notice that there is a lock.

You will find the same mistake again in databases ("read the balance, then write the new one") and with files ("does it exist? then create it"). It is always the gap between looking and acting.

### Keep it short: how long does a guard live?

While you hold the key, all others wait. So never do anything slow with it: no network, no disk, no `println!` in a hot loop.

```rust title="src/main.rs"
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

fn slow_call(order: u32) -> u32 {
    thread::sleep(Duration::from_millis(50));
    order * 2
}

fn measure(name: &str, task: impl Fn(&Mutex<Vec<u32>>) + Sync) {
    let list = Mutex::new(vec![1, 2, 3, 4]);
    let start = Instant::now();
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| task(&list));
        }
    });
    println!("{name}: about {} ms", start.elapsed().as_millis() / 50 * 50);
}

fn main() {
    measure("guard lives during the call", |list| {
        let mut list = list.lock().unwrap();
        if let Some(order) = list.pop() {
            slow_call(order);
        }
    });
    measure("take out, let go, then call", |list| {
        let order = list.lock().unwrap().pop();
        if let Some(order) = order {
            slow_call(order);
        }
    });
}
```

```bash
cargo run -q
```

```text title="Example run"
guard lives during the call: about 200 ms
take out, let go, then call: about 50 ms
```

Four times as slow, only because of the place of one word. In the second version, the guard is a **temporary** value: it has no name, and dies at the `;`.

You must know one trap by heart. Where do these guards end?

| Code | The lock is held |
| --- | --- |
| `let x = m.lock().unwrap().pop();` | Until the `;` |
| `let g = m.lock().unwrap();` | Until the end of the block, or `drop(g)` |
| `match m.lock().unwrap().pop() { ... }` | During the **whole** `match`! |
| `while let Some(x) = m.lock().unwrap().pop() { ... }` | During the whole body, in each round! |
| `if let Some(x) = m.lock().unwrap().pop() { ... } else { ... }` | During the first block. Since edition 2024 no longer in `else` |
| `let _ = m.lock();` | Not at all! `_` drops at once |

In case of doubt: a `let` line of its own that takes the value out, and then work with it.

### Deadlock: everybody waits for everybody

Two storerooms, two keys. Ada has the milk key and needs the beans key. Ben has the beans key and needs the milk key. Both are polite, and wait. For ever.

```rust norun
// Thread 1                          // Thread 2
let milk = milk.lock().unwrap();     let beans = beans.lock().unwrap();
let beans = beans.lock().unwrap();   let milk = milk.lock().unwrap();
```

```scene
title The circle
a person 0,0 "Ada" ""
b person 100,1.2 "Ben" ""
m key 100,0 "Milk key" ""
n key 0,1.2 "Beans key" ""
a -- m
m -- b
b -- n
n -- a
step Ada takes the milk key. Ben takes the beans key. | a>m "has" green; b>n "has" green | a,b
step Now Ada wants the beans key. But Ben has it. She waits. | a>n "wants" red | n
step And Ben wants the milk key. But Ada has it. He waits. The circle is closed. | b>m "wants" red | a,b,m,n
```

The compiler does not see this, and the program gives no message. It only stands still. Protection:

1. **One lock** instead of two, if the data belongs together: `Mutex<Stock { milk, beans }>`. The best solution.
2. **Always the same order.** If everybody takes milk first and then beans, there can be no circle. Write the order down where the fields are.
3. **Hold only one at a time.** Take out, let go, then take the next one.
4. Never call foreign code (a closure, a method of a trait) while you hold a lock. You do not know which locks it takes.

Even with one single lock, you can catch yourself: whoever calls `lock()` a second time in the **same** thread waits for himself. Rust's `Mutex` is not *reentrant*.

And how do you find it in a running program? Zero percent processor, and no answer. The debugger shows where each thread stands:

```rust title="src/main.rs"
use std::sync::Mutex;
use std::thread;
use std::time::Duration;

static MILK: Mutex<u32> = Mutex::new(10);
static BEANS: Mutex<u32> = Mutex::new(10);

fn latte() {
    let _milk = MILK.lock().unwrap();
    thread::sleep(Duration::from_millis(100));
    let _beans = BEANS.lock().unwrap();
}

fn refill() {
    let _beans = BEANS.lock().unwrap();
    thread::sleep(Duration::from_millis(100));
    let _milk = MILK.lock().unwrap();
}

fn main() {
    let one = thread::spawn(latte);
    let two = thread::spawn(refill);
    one.join().unwrap();
    two.join().unwrap();
    println!("done");
}
```

```bash
cargo build -q
timeout 2 ./target/debug/tank
echo "exit code $?"
```

```text
exit code 124
```

124 is the exit code of `timeout`: it had to stop the program. "done" never came. With `gdb` (`sudo apt install gdb`), you look inside:

```bash norun
./target/debug/tank &
sudo gdb -p $! -batch -ex 'thread apply all bt' 2>/dev/null | grep -E '^Thread|tank::'
kill %1
```

```text title="Example run"
Thread 3 (Thread 0x7f4c76dff6c0 (LWP 11749) "tank"):
#3  0x... in std::sys::sync::mutex::futex::Mutex::lock (self=0x... <tank::BEANS>) at ...
#5  0x... in tank::latte () at src/main.rs:11
Thread 2 (Thread 0x7f4c76bfe6c0 (LWP 11750) "tank"):
#3  0x... in std::sys::sync::mutex::futex::Mutex::lock (self=0x... <tank::MILK>) at ...
#5  0x... in tank::refill () at src/main.rs:17
Thread 1 (Thread 0x7f4c771a4780 (LWP 11747) "tank"):
#7  0x... in tank::main () at src/main.rs:23
```

`bt` (*backtrace*) shows for each thread who has called whom. (We have shortened the long addresses.) Thread 3 stands in `latte`, line 11, and wants `BEANS`. Thread 2 stands in `refill`, line 17, and wants `MILK`. Thread 1 is `main` and waits in `join`. The circle lies before you.

### Poisoned locks

What if a thread panics **while** it holds the lock? Perhaps it had only done half of its change. Rust marks the mutex as **poisoned**, and each further `lock()` gives an `Err`:

```rust title="src/main.rs"
use std::sync::{Mutex, PoisonError};
use std::thread;

fn main() {
    let stock = Mutex::new(vec!["milk"]);
    let result = thread::scope(|s| {
        s.spawn(|| {
            let mut stock = stock.lock().unwrap();
            stock.clear();
            panic!("no beans");
        })
        .join()
    });
    println!("thread failed: {}, poisoned: {}", result.is_err(), stock.is_poisoned());

    let stock = stock.lock().unwrap_or_else(PoisonError::into_inner);
    println!("{} things left", stock.len());
}
```

```bash
cargo run -q 2>/dev/null
```

```text
thread failed: true, poisoned: true
0 things left
```

- `lock().unwrap()` says: if somebody died in here, I don't want to go on either. For most programs, this is right.
- `unwrap_or_else(PoisonError::into_inner)` says: I know, and I take the data all the same. Only right when half a change cannot do any harm, for example with a simple counter.

### Many readers, few writers: RwLock

The menu is read a thousand times and changed once a day. With a `Mutex`, the readers would have to wait for each other, for no reason. An `RwLock` has two kinds of keys: **any number** of readers at the same time, **or** one writer. Exactly the rule of the borrow checker, but while the program runs.

```rust title="src/main.rs"
use std::collections::BTreeMap;
use std::sync::RwLock;
use std::thread;

fn main() {
    let menu = RwLock::new(BTreeMap::from([("Tea", 280)]));

    thread::scope(|s| {
        for _ in 0..3 {
            s.spawn(|| assert!(menu.read().unwrap().contains_key("Tea")));
        }
        s.spawn(|| menu.write().unwrap().insert("Mocha", 480));
    });

    println!("{:?}", menu.read().unwrap());
}
```

```bash
cargo run -q
```

```text
{"Mocha": 480, "Tea": 280}
```

Don't take it automatically: an `RwLock` has more to administrate than a `Mutex`. It only pays off when the readers hold it for a **long** time (going through a large list). For a quick look, a `Mutex` is often just as fast or faster. Measure.

For values that are **replaced as a whole**, such as a configuration, there is a neat third way: `RwLock<Arc<Config>>`. The reader holds the lock only for the moment of `Arc::clone`, and then works with its copy in peace. The writer puts in a new `Arc`. (The crate `arc-swap` does it without any lock.)

### Set once, then only read

```rust title="src/main.rs"
use std::collections::HashMap;
use std::sync::{LazyLock, OnceLock};

static PRICES: LazyLock<HashMap<&str, u32>> = LazyLock::new(|| {
    println!("(the list is made)");
    HashMap::from([("Tea", 280), ("Latte", 450)])
});

static BRANCH: OnceLock<String> = OnceLock::new();

fn main() {
    println!("start");
    println!("{:?} {:?}", PRICES.get("Tea"), PRICES.get("Mocha"));

    BRANCH.set("harbour".into()).expect("only set here");
    println!("{} {:?}", BRANCH.get().unwrap(), BRANCH.set("station".into()));
}
```

```bash
cargo run -q
```

```text
start
(the list is made)
Some(280) None
harbour Err("station")
```

- `LazyLock`: is calculated at the first use, exactly once, even if ten threads come at the same time.
- `OnceLock`: is set once from outside, for example from the arguments of the program.
- After that, reading needs no waiting.

Global values are convenient, and they make tests difficult. Use them for things that really exist once per program (a compiled pattern, a table), not for the state of the program.

### Waiting for something to change: Condvar

A nozzle waits for beans. Asking all the time, "are there beans now?", would keep a core busy. A **condition variable** (`Condvar`) lets a thread sleep until another one wakes it up:

```rust title="src/main.rs"
use std::collections::VecDeque;
use std::sync::{Condvar, Mutex};
use std::thread;

struct Queue {
    items: Mutex<VecDeque<u32>>,
    limit: usize,
    not_empty: Condvar,
    not_full: Condvar,
}

impl Queue {
    fn new(limit: usize) -> Self {
        Self { items: Mutex::default(), limit, not_empty: Condvar::new(), not_full: Condvar::new() }
    }

    fn put(&self, item: u32) {
        let items = self.items.lock().unwrap();
        let mut items = self.not_full.wait_while(items, |q| q.len() >= self.limit).unwrap();
        items.push_back(item);
        self.not_empty.notify_one();
    }

    fn take(&self) -> u32 {
        let items = self.items.lock().unwrap();
        let mut items = self.not_empty.wait_while(items, |q| q.is_empty()).unwrap();
        let item = items.pop_front().expect("not empty");
        self.not_full.notify_one();
        item
    }
}

fn main() {
    let queue = Queue::new(2);
    let sum: u32 = thread::scope(|s| {
        s.spawn(|| (1..=100).for_each(|n| queue.put(n)));
        let takers = [(); 2].map(|()| s.spawn(|| (0..50).map(|_| queue.take()).sum::<u32>()));
        takers.into_iter().map(|t| t.join().unwrap()).sum()
    });
    println!("{sum}");
}
```

```bash
cargo run -q
```

```text
5050
```

You have built a channel with a limit and several receivers. The important line is `wait_while(items, condition)`:

1. As long as the condition is true, it gives the **key back and falls asleep**, both in one step.
2. When somebody calls `notify_one()`, it wakes up, takes the key again, and checks the condition **once more**.

Why once more? Another thread may have been quicker. And threads may also wake up without a reason (*spurious wakeup*). That's why you never wait without a condition. `notify_all()` wakes up everybody, `wait_timeout_while` also has a time limit.

### What does a lock cost?

```rust title="src/main.rs"
use std::hint::black_box;
use std::sync::Mutex;
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;
use std::time::Instant;

const ROUNDS: u64 = 2_000_000;

fn measure(name: &str, threads: u64, task: impl Fn() + Sync) {
    let start = Instant::now();
    thread::scope(|s| {
        for _ in 0..threads {
            s.spawn(|| (0..ROUNDS / threads).for_each(|_| task()));
        }
    });
    println!("{name:<24} {:>4} ns per addition", start.elapsed().as_nanos() as u64 / ROUNDS);
}

fn main() {
    let locked = Mutex::new(0_u64);
    let atomic = AtomicU64::new(0);
    for threads in [1, 4] {
        measure(&format!("mutex, {threads} thread(s)"), threads, || *black_box(&locked).lock().unwrap() += 1);
        measure(&format!("atomic, {threads} thread(s)"), threads, || {
            black_box(&atomic).fetch_add(1, Ordering::Relaxed);
        });
    }
}
```

```bash
cargo run -q --release
```

```text title="Example run"
mutex, 1 thread(s)         22 ns per addition
atomic, 1 thread(s)         9 ns per addition
mutex, 4 thread(s)        141 ns per addition
atomic, 4 thread(s)        16 ns per addition
```

```bars
title Nanoseconds per addition, in our measurement
Mutex, 1 thread | 16 | 22 | green
Atomic, 1 thread | 6 | 9 | green
Mutex, 4 threads | 100 | 141 | red
Atomic, 4 threads | 11 | 16 | orange
```

One free lock costs next to nothing, some nanoseconds. What costs is the **waiting** and the moving around: with four threads, each addition takes longer than with one. Four workers, less done per second. This is called *contention*. Remedies:

- **Less often:** each thread counts for itself and adds its result once at the end. (That is what we did with the log analyser.)
- **Smaller:** several locks for several parts, such as one for each branch. The crate `dashmap` is a `HashMap` built like this.
- **Atomic numbers**, for single counters. They are the subject of the next page.

### Lock or channel?

| Situation | Take |
| --- | --- |
| Work is handed on, one owner after the other | Channel |
| Several look at one state and change it for a short time | `Mutex`, hidden behind methods |
| One counter, one flag | Atomic number |
| Set once, read often | `LazyLock`, `OnceLock`, `Arc` |
| Complicated state, many different operations, much waiting | One thread **owns** the state, and all others send it messages (an *actor*) |

If you hesitate, begin with `Arc<Mutex<...>>` behind a good type. You can change the inside later, without anybody noticing.

## Worked example

Mira's four branches order from one common stock: milk **and** beans. A Latte needs both, or nothing.

**First draft:** `milk: Mutex<u32>, beans: Mutex<u32>`. We take milk, then beans. If there are no beans, we put the milk back. Zoë asks three questions:

- What does somebody see who looks in between? Milk is gone, although no Latte is made. **An intermediate state is visible.**
- What if `refill` takes the locks the other way round? **Deadlock.**
- What if we panic after the milk? **It is lost.**

All three disappear with one decision: what belongs together lies behind **one** lock.

```rust title="src/main.rs"
use std::sync::{Arc, Mutex, MutexGuard};
use std::thread;

#[derive(Debug, Clone, Copy, PartialEq)]
struct Amounts {
    milk: u32,
    beans: u32,
}

#[derive(Debug)]
struct Stock {
    amounts: Mutex<Amounts>,
}

impl Stock {
    fn new(milk: u32, beans: u32) -> Self {
        Self { amounts: Mutex::new(Amounts { milk, beans }) }
    }

    fn lock(&self) -> MutexGuard<'_, Amounts> {
        self.amounts.lock().expect("no thread panics while it holds the stock")
    }

    /// Takes everything or nothing.
    fn take(&self, need: Amounts) -> Result<(), Amounts> {
        let mut now = self.lock();
        let left = now.milk.checked_sub(need.milk).zip(now.beans.checked_sub(need.beans));
        let (milk, beans) = left.ok_or(*now)?;
        *now = Amounts { milk, beans };
        Ok(())
    }

    fn look(&self) -> Amounts {
        *self.lock()
    }
}

fn main() {
    const LATTE: Amounts = Amounts { milk: 250, beans: 18 };
    let stock = Arc::new(Stock::new(10_000, 540));

    let branches: Vec<_> = (0..4)
        .map(|_| {
            let stock = Arc::clone(&stock);
            thread::spawn(move || (0..20).filter(|_| stock.take(LATTE).is_ok()).count())
        })
        .collect();
    let made: usize = branches.into_iter().map(|b| b.join().unwrap()).sum();

    println!("{made} Lattes, left: {:?}", stock.look());
    assert_eq!(stock.look(), Amounts { milk: 10_000 - 250 * 30, beans: 0 });
}
```

```bash
cargo run -q
```

```text
30 Lattes, left: Amounts { milk: 2500, beans: 0 }
```

Read `take` as a small promise: first calculate everything, then change everything in **one** assignment. Between them, nothing can fail. `look` gives a copy and lets go at once.

The test at the end checks an **invariant**, something that must always be true: what is gone equals what was made. Such a check finds mistakes that no single thread can see.

**What you should remember:** what belongs together goes behind one lock. Check and act under the same lock. Give out copies, not guards.

## Demo lab

1. `./29-shared-state/setup.sh`, then `cd ~/rust-labs/29-shared-state`.
2. The accounts of the café: guests have credit, and can give credit to each other. `TASK.md` describes `Accounts` with `pay_in`, `transfer` and `total`.
3. The tests let 8 threads transfer at the same time, in both directions. No cent may be lost, no account may be below zero, and nobody may hang.
4. The second task is a `Gate` that lets at most `n` threads through at the same time, with a `Condvar`.
5. `cargo test`, then compare with the solution.
6. `./29-shared-state/teardown.sh`

## Exercises

**Recall**

1. When is a `Mutex` unlocked?
2. What is the difference between a data race and a race condition?
3. Why does `wait_while` check the condition again after waking up?

**Apply**

4. Write a type `Counter` with `add(&self)` and `get(&self) -> u64`, safe for threads, with a mutex inside.
5. A cache `Mutex<HashMap<String, String>>`: look up a name. If it is missing, ask a slow service, and enter it. How long do you hold the lock?
6. How do you share a configuration that is read-only after the start between 10 threads?

**Troubleshoot**

7. `while let Some(job) = jobs.lock().unwrap().pop() { run(job); }`. With 8 threads, it is as slow as with one. Why?
8. A program hangs. `top` shows 0 percent. What is your next command, and what do you look for?
9. `PoisonError` appears in the log of 200 requests. Where is the real mistake?

**Design**

10. A game with 1,000 tables, each with its own state. One lock or 1,000?
11. When do you prefer a thread that owns the state and receives messages?
12. A transfer between two accounts, each with its own `Mutex`. How do you prevent the deadlock?

<details>
<summary>Solutions</summary>

1. When the guard is dropped: at the end of its block, with `drop(guard)`, or at the `;` if it has no name.
2. A data race is unarranged access to the same memory at the same time. Impossible in safe Rust. A race condition is a wrong result because of an unlucky order. Possible in every language.
3. Because another thread may have been quicker, and because threads may wake up without a reason.
4. `struct Counter(Mutex<u64>)`, `fn add(&self) { *self.0.lock().unwrap() += 1; }`, `fn get(&self) -> u64 { *self.0.lock().unwrap() }`.
5. Lock, look up, copy out, let go. Ask the service without the lock. Lock again, enter. It is possible that two ask at the same time. This is usually acceptable. If not, you need an entry "is being fetched".
6. `Arc<Config>`, without any lock. Or `&Config` in a scope, or a `OnceLock`.
7. The guard lives during the whole body, so `run` works with the lock. Take out the job in a line of its own: `let job = jobs.lock().unwrap().pop();`.
8. `gdb -p PID -batch -ex 'thread apply all bt'`. Look for threads that stand in `lock`, `join` or `recv`, and for the line of your own code above it.
9. In the **first** panic before it. The poisoned lock is only the consequence. Search the log for the first `panicked at`.
10. One for each table, since the tables have nothing to do with each other. Around the list of tables, a separate lock that is only held for finding: `Mutex<HashMap<Id, Arc<Mutex<Table>>>>`.
11. When the operations are long or complicated, when an order must be kept, or when the state must not be moved to other threads (for example an open connection).
12. Always lock the account with the smaller number first, no matter in which direction the money goes. Or one lock around all accounts, which is sufficient for a long time.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./29-shared-state/break.sh`, then `~/rust-labs/29-shared-state-broken`.

**The message:** "The stock program hangs, always at the same time of the day: when the delivery comes while guests are ordering. Restarting helps until the next day."

<details>
<summary>Solution</summary>

1. `cargo test`: a test stops with "somebody is stuck". The test starts the work in threads and waits with a time limit. So hanging becomes a readable failure.
2. Two operations at the same time, no processor load: suspicion of a deadlock. Look for all places with `lock()`, and write down the order. `sell`: milk, then beans. `deliver`: beans, then milk. There is the circle.
3. The quick repair: the same order in `deliver`.
4. The good repair: one `Mutex` around a struct with both. Then there is no order that somebody can get wrong in a year.
5. Now a second test is still red: `report` shows milk and beans from different moments. With one lock, this is solved, too. With two locks in the right order, it would only be solved if both are held at the same time.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What does lock() give back?
- The value itself
+ A guard that gives access to the value and unlocks when it is dropped
- The number of waiting threads
! In a Result, because the lock can be poisoned.

? What is Arc for?
+ Several threads own the same value together
- It makes a value changeable
- It is a faster Mutex
! For changing, a Mutex belongs into it: Arc<Mutex<T>>.

? Two threads each check "is there enough?" and then take, with two separate locks. What is this mistake called?
- Data race
+ Race condition
- Deadlock
! No memory is broken, but the result is wrong. The compiler does not see it.

? How do you repair it?
- With a second mutex
+ Check and take under the same lock
- With a sleep in between
! Then nobody can change anything in the gap.

? How long is the lock held in: match m.lock().unwrap().pop() { ... } ?
- Until the end of the first line
+ During the whole match
- Not at all
! The temporary guard lives until the end of the match. Better a line of its own before it.

? A program hangs with 0 percent processor time. What is likely?
- An endless loop
+ Threads are waiting for each other, or for a channel
- Too many threads
! An endless loop would need 100 percent of a core.

? What prevents deadlocks with two locks?
- Two threads instead of four
+ Everybody takes the locks in the same order
- RwLock instead of Mutex
! Then no circle can arise. Even better is one lock.

? Type the name of the lock that lets in many readers or one writer.
= RwLock
! It only pays off when reading takes long.

? What happens to a Mutex when a thread panics while holding it?
= poisoned | it is poisoned | poison | poisoning
! Each further lock() then gives an Err.

? Which type is right for a table that is calculated at the first use and then only read?
- Mutex<HashMap>
+ LazyLock<HashMap>
- RefCell<HashMap>
! Exactly one thread calculates it, the others wait for it.
```

## Common mistakes

- **A `Mutex<()>` beside the data.** Then somebody will forget to take it. Put the data **into** the mutex.
- **Locking twice in one method chain:** `a.lock()...; self.other()`, and `other` locks as well. The thread waits for itself.
- **Giving out guards from public methods.** You lose control over how long they live.
- **`Arc<Mutex<T>>` everywhere.** If a value only goes from one to the next, a channel or simple ownership is enough.
- **Swallowing `PoisonError`** without thinking about whether half a change is dangerous.
- **`std::sync::Mutex` in `async` code across an `.await`.** Why this is forbidden is explained on the page "Tokio".

## In production

- Measure waiting time, not only errors. A service that is slow with little processor load is waiting for something: a lock, a pool, the network.
- The crate `parking_lot` has locks without poisoning, with a time limit (`try_lock_for`) and with a deadlock detector for tests.
- Write the order of the locks as a comment at the struct. It is one of the few comments that everybody will thank you for.
- Tools that try out **all** orders exist: `loom` (next page) and `shuttle`. For your own lock structures, they are a must.

## The same idea in other languages

| | Rust | Python | [Go](/programming/go/22-shared-memory/) |
| --- | --- | --- | --- |
| Lock | `Mutex<T>`, the data is inside | `threading.Lock`, beside the data | `sync.Mutex`, beside the data |
| Forget to lock | Does not compile | Possible | Possible, `-race` finds many cases |
| Forget to unlock | Impossible (`Drop`) | Impossible with `with lock:` | Possible, therefore `defer mu.Unlock()` |
| Deadlock | Possible | Possible | Possible. If **all** goroutines stand still, Go reports it |
| Many readers | `RwLock` | Not in the standard library | `sync.RWMutex` |
| Exactly once | `LazyLock`, `OnceLock` | A module variable | `sync.Once` |

## Oral questions

1. Why does the data in Rust lie inside the mutex? What does this prevent? (See [One key for the storeroom](#one-key-for-the-storeroom).)
2. Explain the difference between a data race and a race condition with an example. ([Check and act in one go](#check-and-act-in-one-go))
3. How does a deadlock arise, and how do you find it in a running program? ([Deadlock](#deadlock-everybody-waits-for-everybody))
4. How does a `Condvar` work, and why does one need a mutex for it? ([Condvar](#waiting-for-something-to-change-condvar))
5. Four threads are slower than one. How can this be, and what do you do? ([What does a lock cost?](#what-does-a-lock-cost))

## Cheat sheet

| You want | Write |
| --- | --- |
| Shared and changeable | `Arc<Mutex<T>>` |
| Take the lock | `let mut g = m.lock().unwrap();` |
| Give it back earlier | `drop(g)` |
| Only try | `m.try_lock()` |
| One value out, let go at once | `let x = m.lock().unwrap().pop();` |
| Get the value back at the end | `m.into_inner().unwrap()` |
| Many readers | `RwLock`: `read()`, `write()` |
| Exchange as a whole | `RwLock<Arc<T>>` |
| Once, at the first use | `LazyLock::new(\|\| ...)` |
| Once, from outside | `OnceLock`: `set`, `get` |
| Sleep until ... | `condvar.wait_while(guard, \|x\| still_waiting)` |
| Wake up | `notify_one()`, `notify_all()` |
| Where does it hang? | `gdb -p PID -batch -ex 'thread apply all bt'` |

## Primary sources

- [The Rust book: Shared-state concurrency](https://doc.rust-lang.org/book/ch16-03-shared-state.html)
- [`std::sync`](https://doc.rust-lang.org/std/sync/), above all [`Mutex`](https://doc.rust-lang.org/std/sync/struct.Mutex.html) and [`Condvar`](https://doc.rust-lang.org/std/sync/struct.Condvar.html)
- Mara Bos: [Rust Atomics and Locks](https://marabos.nl/atomics/), free to read
- U.S.-Canada Power System Outage Task Force: *Final Report on the August 14, 2003 Blackout* (2004)

```next
win Four nozzles, one tank, no lost millilitre. And you know the two mistakes that the compiler does not find.
hook In the measurement stood a number type that several threads may change without any lock. How can this work, if adding consists of three steps? The answer lies in the processor, and it is stranger than you think.
/programming/rust/30-atomics/ | Atomics and memory ordering
```
