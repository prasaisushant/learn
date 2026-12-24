---
title: Large systems
description: Why healthy parts can form a sick whole, and what helps. Retry storms, time limits, bulkheads and circuit breakers in Rust, tests with simulated accidents, changing a running system, and the architecture of large Rust projects.
sidebar:
  label: Large systems
  order: 58
---

*Tested with Rust 1.100.1 (edition 2024), tokio 1.55, rand 0.10, serde 1. All accidents are simulated, so you get the same numbers. Time: about 2.5 hours with the lab.*

```story
On the wall hangs the map with forty cafés. Ada gives Lena the red pen. "Show me the place at which one single slow printer brings down all forty."
"None", says Lena. "Each program is tested. Each one is in Rust. Nothing can crash." Ada draws a small cross at café 23. The printer for receipts. "It has no paper. It isn't broken, it just doesn't answer. Who is waiting for it?"
Lena thinks. The till is waiting for the printer. The central server is waiting for the till. The doorman is waiting for the server. And the guest, in all forty cafés, is waiting for the doorman.
"Oh", says Lena.
```

```guess
? A server can do 1,000 requests per second and gets 900. For two seconds, it is ten times slower. Then it is completely healthy again. When do the guests get their answers in time again?
- After two seconds
- After about ten seconds
+ Perhaps never again
! If each guest patiently tries again, the server is busy for ever with questions whose askers have already gone. You'll see it below, with numbers.
```

## The basics first

### The whole can be ill although all parts are healthy

Up to now, you have looked for faults **in** a program. In a large system, there are faults that are in none of the programs, but **between** them. Two of them are behind most of the big failures:

- **Waiting:** something is slow, so everybody in front of it is slow as well.
- **Repeating:** something is overloaded, so all of them ask once more, and thereby overload it further.

```scene
title One printer without paper
g person 0,1 "Guests" "of 40 cafés"
d balancer 30,1 "Doorman" "is waiting"
s server 62,1 "Server" "100 places"
p printer 100,0 "Printer 23" "no paper"
x db 100,2.2 "Database" "healthy, bored"
g -- d
d -- s
s -- p
s -- x
step All is well. An order occupies a place for 5 milliseconds. | g>d>s>x "order" blue | x
step Printer 23 has no paper. It gives no error. It gives nothing at all. | s>p "receipt?" orange | p
step Each receipt keeps its place while waiting. After 2.5 seconds, all 100 are taken by waiting ones. | s>p "receipt? receipt? receipt?" red | s,p
step New orders find no place. They do not need a printer at all. | g>d "latte!" red; d>s "no place" red | d,s
step With a rule "at most 10 may wait for the printer", 90 places stay free. | g>d>s>x "latte!" green; s>p "only 10" orange | s,x
```

### How many are inside at the same time?

There is one formula that you should know by heart, and it is short. **Little's law**:

**inside at the same time = arrivals per second × time that each one stays**

- Orders: 400 per second × 0.005 seconds = **2** places. That is nothing.
- Receipts: 40 per second × 0.02 seconds = **0.8** places. Nothing either.
- Receipts without paper, with 30 seconds of patience: 40 × 30 = **1,200** places. We have 100.

It is enough for a café, too: if 60 guests come per hour, and each one stays for half an hour, 30 chairs are taken. You did not need any knowledge about the guests for this.

:::tip[First visit?]
Read the basics, "The storm that does not end" and "The printer without paper". Those are the two failures that you will certainly meet one day.
:::

## Why this matters

On 7 December 2021, a large part of the internet was missing in the US: streaming, deliveries, vacuum cleaners. At Amazon, an automatic program had enlarged one service in the region Northern Virginia. A large number of internal clients opened connections all at once, and the network devices between two networks were overloaded.

That would have been over quickly. But the delays caused errors, the errors caused new attempts, and these kept the devices overloaded. It started at 7:30 in the morning, and the network had fully recovered at 2:22 in the afternoon. The clients did have code to hold back in such a case. In the report it says that a hidden fault in it stopped them from doing so. This code had been running for years, and nobody had noticed, because the case had never occurred.

This has a name: a **metastable failure**. The trigger is long gone, and the system keeps itself in the bad state. Researchers have examined 21 such failures at large and small companies. In more than half of them, it was **repeating** that kept the failure alive.

## Objectives

After this page you can:

- calculate with Little's law how much waiting a service can stand
- recognise a retry storm, and say which means helps against it and which does not
- build a budget for repeating, a bulkhead and a circuit breaker
- test accidents by simulation, and repeat each one exactly
- change a data format while old and new programs run at the same time
- cut a large Rust project in such a way that you can still change it after years

## Prerequisites

- [tokio](/programming/rust/32-tokio/), above all `Semaphore` and `timeout`, and [Async in depth](/programming/rust/33-async-in-depth/)
- [Data formats](/programming/rust/36-data-formats/), [Modules and crates](/programming/rust/23-modules/)
- Helpful: at least one of the systems of this stage, such as [the load balancer](/programming/rust/52-load-balancer/)

## Mental model

```mermaid
flowchart TD
  H["Healthy<br/>900 of 1,000 per second"] -->|"a small jolt: 2 slow seconds"| O["Overloaded<br/>a queue has formed"]
  O -->|"guests give up,<br/>server does not notice"| W["Work for nobody"]
  W -->|"guests ask again:<br/>up to 4 times as many"| O
  O -->|"throw old things away,<br/>repeat little"| H
```

Think of a street with a traffic jam. The accident was cleared away an hour ago, and still the cars are standing. The jam feeds itself: as many arrive at the end as leave at the front. It only dissolves if **fewer arrive** for a while.

## In depth

The project has a library with the tools, and three small programs that cause accidents.

```bash
cargo new storm -q
cd storm
cargo add rand serde_json -q
cargo add serde --features derive -q
cargo add tokio --features full,test-util -q
mkdir -p src/bin
```

### The storm that does not end

First, the budget. The idea: repeating is good if *one* request was unlucky, and harmful if *all* are unlucky. So each client gets a purse. Every new request puts 0.1 into it, each repetition costs 1. In everyday life there is always enough in it. If everything fails, it is empty very quickly, and then at most a tenth is added.

```rust title="src/budget.rs"
/// Repeating is allowed, but only for a small part of all requests.
/// Each first attempt puts 0.1 into the purse, each repetition costs 1.
pub struct Budget {
    purse: f64,
}

const SHARE: f64 = 0.1;
const MOST: f64 = 10.0;

impl Default for Budget {
    fn default() -> Self {
        Budget { purse: MOST }
    }
}

impl Budget {
    pub fn first_attempt(&mut self) {
        self.purse = (self.purse + SHARE).min(MOST);
    }

    pub fn may_repeat(&mut self) -> bool {
        // A tiny bit less than 1, because ten times 0.1 is not exactly 1.
        let enough = self.purse > 0.999;
        if enough {
            self.purse -= 1.0;
        }
        enough
    }
}
```

`MOST` prevents a quiet night from saving up a storm for the morning. And now the experiment:

```rust title="src/main.rs"
//! A server for 1,000 requests per second gets 900. For two seconds, it is ten times slower.
//! What happens afterwards? 60 seconds of simulated time, in a few seconds of real time.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use storm::budget::Budget;
use tokio::sync::{Semaphore, oneshot};
use tokio::time::{Instant, sleep, sleep_until, timeout};

const PATIENCE: Duration = Duration::from_millis(200);

#[derive(Clone, Copy)]
struct Plan {
    name: &'static str,
    /// The server does not begin with requests that have already waited for too long.
    drops_old: bool,
    budget: bool,
    attempts: u32,
}

struct World {
    plan: Plan,
    start: Instant,
    hands: Semaphore,
    budget: Mutex<Budget>,
    /// Answers in time, for each 10 seconds.
    good: [AtomicU32; 6],
    /// What the server has worked on.
    worked: AtomicU32,
}

impl World {
    fn second(&self) -> usize {
        self.start.elapsed().as_secs() as usize
    }

    /// One request inside the server. It does not notice if the guest has gone.
    async fn serve(self: Arc<Self>, sent: Instant, answer: oneshot::Sender<()>) {
        let _hand = self.hands.acquire().await.unwrap();
        if self.plan.drops_old && sent.elapsed() > PATIENCE / 2 {
            return;
        }
        self.worked.fetch_add(1, Relaxed);
        let slow = (10..12).contains(&self.second());
        sleep(Duration::from_millis(if slow { 100 } else { 10 })).await;
        let _ = answer.send(());
    }

    /// One guest: one or more attempts, with 200 ms patience each.
    async fn guest(self: Arc<Self>) {
        let came = self.second() / 10;
        self.budget.lock().unwrap().first_attempt();
        for attempt in 0..self.plan.attempts {
            if attempt > 0 && self.plan.budget && !self.budget.lock().unwrap().may_repeat() {
                return;
            }
            let (answer, answered) = oneshot::channel();
            tokio::spawn(self.clone().serve(Instant::now(), answer));
            if let Ok(Ok(())) = timeout(PATIENCE, answered).await {
                self.good[came].fetch_add(1, Relaxed);
                return;
            }
        }
    }
}

async fn run(plan: Plan) {
    let world = Arc::new(World {
        plan,
        start: Instant::now(),
        hands: Semaphore::new(10),
        budget: Mutex::default(),
        good: Default::default(),
        worked: AtomicU32::new(0),
    });
    let mut rng = StdRng::seed_from_u64(1);
    let mut next = world.start;
    while world.start.elapsed() < Duration::from_secs(60) {
        tokio::spawn(world.clone().guest());
        // On average 1.11 ms, so 900 per second, but irregularly, as in life.
        next += Duration::from_secs_f64(-(1.0 - rng.random::<f64>()).ln() / 900.0);
        sleep_until(next).await;
    }
    let good: Vec<String> =
        world.good.iter().map(|g| format!("{:>4} %", g.load(Relaxed) * 100 / 9000)).collect();
    println!("{:<34} {}   work: {:>6}", plan.name, good.join(" "), world.worked.load(Relaxed));
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    println!("{:<34}   0-10  10-20  20-30  30-40  40-50  50-60", "served in time, second");
    for (name, drops_old, budget, attempts) in [
        ("up to 4 attempts", false, false, 4),
        ("4 attempts, with a budget", false, true, 4),
        ("only one attempt", false, false, 1),
        ("4 attempts, server drops old ones", true, false, 4),
        ("budget, and dropping", true, true, 4),
    ] {
        run(Plan { name, drops_old, budget, attempts }).await;
    }
}
```

How it works:

- **`hands`** are ten hands with 10 ms per request: 1,000 per second. Whoever finds no free hand stands in the queue. (A `Semaphore` in tokio is fair: first come, first served.)
- **`serve` is a task of its own.** That is what makes it realistic: the guest gives up after 200 ms, but their request is still in the server's queue. On a real network it is the same, the server often notices nothing.
- **`start_paused = true`:** tokio's clock is stopped, and jumps ahead as soon as all tasks are only waiting. 60 seconds pass in a fraction of a second. You know this from the tests with [tokio](/programming/rust/32-tokio/).
- **`-(1 - x).ln() / 900`** makes irregular gaps with an average of 1/900 of a second. That is how independent guests arrive: sometimes three at once, sometimes none for a while.
- **`seed_from_u64(1)`:** chance, but the same one each time.

Build the library's list, with some files that come only later:

```rust title="src/lib.rs"
pub mod breaker;
pub mod budget;
pub mod disk;
pub mod notebook;
pub mod order;
```

```rust title="src/breaker.rs"
use std::time::{Duration, Instant};

/// So many failures in a row, and nobody is let through any more.
const FAILURES: u32 = 5;
/// After this pause, a single one may try.
const PAUSE: Duration = Duration::from_secs(5);

#[derive(Clone, Copy, Debug, PartialEq)]
enum State {
    /// Current flows. So many failures in a row.
    Closed { failures: u32 },
    /// Interrupted until then.
    Open { until: Instant },
    /// One is on the way to look. If it does not come back, the next one may go after this.
    Trying { until: Instant },
}

/// Like a fuse: it interrupts when something behind it is broken. No clock inside, the time is given.
pub struct Breaker {
    state: State,
}

impl Default for Breaker {
    fn default() -> Self {
        Breaker { state: State::Closed { failures: 0 } }
    }
}

impl Breaker {
    pub fn allows(&mut self, now: Instant) -> bool {
        match self.state {
            State::Closed { .. } => true,
            State::Open { until } | State::Trying { until } if now >= until => {
                self.state = State::Trying { until: now + PAUSE };
                true
            }
            _ => false,
        }
    }

    pub fn report(&mut self, now: Instant, ok: bool) {
        self.state = match (self.state, ok) {
            (State::Closed { .. } | State::Trying { .. }, true) => State::Closed { failures: 0 },
            (State::Closed { failures }, false) if failures + 1 < FAILURES => {
                State::Closed { failures: failures + 1 }
            }
            (State::Closed { .. } | State::Trying { .. }, false) => State::Open { until: now + PAUSE },
            // A latecomer from before the interruption. It says nothing about now.
            (open @ State::Open { .. }, _) => open,
        };
    }
}
```

```rust title="src/disk.rs"
use rand::{RngExt, SeedableRng, rngs::StdRng};

/// What our notebook needs of a disk. The real one is a file, the one for tests is below.
pub trait Disk {
    fn append(&mut self, line: &str);
    fn sync(&mut self);
}

/// A disk that behaves as badly as real ones may: what was not synced can get lost in a power cut.
pub struct SimDisk {
    safe: String,
    in_the_air: String,
    rng: StdRng,
}

impl SimDisk {
    pub fn new(seed: u64) -> Self {
        SimDisk { safe: String::new(), in_the_air: String::new(), rng: StdRng::seed_from_u64(seed) }
    }

    /// Any part of the unsynced text survives, from the front: nothing, half a line, or all.
    pub fn power_cut(&mut self) {
        let keep = self.rng.random_range(0..=self.in_the_air.len());
        self.safe.push_str(&self.in_the_air[..keep]);
        self.in_the_air.clear();
    }

    pub fn contents(&self) -> &str {
        &self.safe
    }
}

impl Disk for SimDisk {
    fn append(&mut self, line: &str) {
        self.in_the_air.push_str(line);
    }

    fn sync(&mut self) {
        self.safe.push_str(&self.in_the_air);
        self.in_the_air.clear();
    }
}
```

```rust title="src/notebook.rs"
use crate::disk::Disk;

/// Writes down orders. To save time, it syncs only after every fourth one.
pub struct Notebook<D: Disk> {
    pub disk: D,
    unsynced: Vec<u32>,
    /// true: says "written down" at once. That is the mistake.
    pub hasty: bool,
}

impl<D: Disk> Notebook<D> {
    pub fn new(disk: D, hasty: bool) -> Self {
        Notebook { disk, unsynced: Vec::new(), hasty }
    }

    /// Returns the orders that are certain from now on. Only these guests get their receipt.
    pub fn write(&mut self, order: u32) -> Vec<u32> {
        self.disk.append(&format!("{order}\n"));
        self.unsynced.push(order);
        if self.unsynced.len() == 4 {
            self.disk.sync();
            let certain = std::mem::take(&mut self.unsynced);
            return if self.hasty { vec![order] } else { certain };
        }
        if self.hasty { vec![order] } else { Vec::new() }
    }
}
```

```rust title="src/order.rs"
use serde::{Deserialize, Serialize};

/// An order as we think of it today: several items, and money in cents.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Order {
    pub items: Vec<Item>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Item {
    pub drink: String,
    pub cents: u32,
}

/// How it was in the beginning: one drink, and the price as a decimal number.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct FirstOrder {
    pub drink: String,
    pub price: f64,
}

/// Everything that may still be lying around somewhere. The new form is tried first.
#[derive(Deserialize)]
#[serde(untagged)]
enum Stored {
    Now(Order),
    First(FirstOrder),
}

impl From<Stored> for Order {
    fn from(stored: Stored) -> Self {
        match stored {
            Stored::Now(order) => order,
            Stored::First(old) => {
                let cents = (old.price * 100.0).round() as u32;
                Order { items: vec![Item { drink: old.drink, cents }] }
            }
        }
    }
}

/// Reads all forms that have ever existed.
pub fn read(json: &str) -> serde_json::Result<Order> {
    serde_json::from_str::<Stored>(json).map(Order::from)
}

/// Both forms in one text. Each side takes the fields that it knows.
#[derive(Serialize)]
struct Both<'a> {
    #[serde(flatten)]
    now: &'a Order,
    #[serde(flatten)]
    first: Option<FirstOrder>,
}

/// As long as old programs are still reading, the old fields are written as well.
pub fn write(order: &Order, old_readers: bool) -> serde_json::Result<String> {
    let first = old_readers.then(|| FirstOrder {
        drink: order.items.iter().map(|i| i.drink.as_str()).collect::<Vec<_>>().join(" + "),
        price: f64::from(order.items.iter().map(|i| i.cents).sum::<u32>()) / 100.0,
    });
    serde_json::to_string(&Both { now: order, first })
}
```

(We'll go through the last four one after the other.) Now the storm:

```bash
cargo run -q --release --bin storm
```

```text
served in time, second               0-10  10-20  20-30  30-40  40-50  50-60
up to 4 attempts                     99 %    0 %    0 %    0 %    0 %    0 %   work:  57147
4 attempts, with a budget            99 %    0 %    0 %    0 %    0 %    0 %   work:  57147
only one attempt                     99 %    0 %   55 %   99 %   99 %   98 %   work:  53541
4 attempts, server drops old ones    99 %   81 %  100 %   99 %   99 %   98 %   work:  52151
budget, and dropping                 99 %   81 %  100 %   99 %   99 %   98 %   work:  52089
```

Read it line by line, it is worth it.

1. **Up to 4 attempts:** two bad seconds, and then **never again** a good one. The server is healthy and works at full speed, without a break (57,147 requests). But it works for people who have gone. Up to 900 × 4 = 3,600 requests per second arrive, and it can do 1,000.
2. **With a budget:** still nothing! That is surprising. The budget works, only a tenth is added. But 900 plus 90 is 990, and the server can do 1,000. So the queue shrinks by 10 per second. With over a thousand in it, that takes minutes. The budget prevents it from getting worse, but it doesn't make it good again.
3. **Only one attempt:** now it recovers, after some 15 seconds. The queue shrinks by 100 per second.
4. **The server throws old requests away:** good again right after the jolt. Whoever has been in the queue for more than 100 ms is not even started any more. Because their guest will be gone soon anyway.

The lesson: **the help lies with the one who is overloaded.** Good behaviour of the clients is nice, but not enough. And throwing work away feels wrong, and is right.

```boxes
title The queue: who gets served?
row in order, without looking
seg 190 ms old | gone in a moment | red | 2
seg 180 ms old | gone in a moment | red | 2
seg 150 ms old | gone in a moment | red | 2
seg 5 ms old | gets it too late | orange | 2
row old ones out
seg 190 | out | gray | 1
seg 180 | out | gray | 1
seg 150 | out | gray | 1
seg 5 ms old | is served, and is happy | green | 5
```

Three more means of the same family:

- **Short queues.** A queue of 10 is good for bumps. A queue of 10,000 is a machine for producing old requests. That's why all queues in this course are bounded, and why [the load balancer](/programming/rust/52-load-balancer/) says 503 at once.
- **Passing on the deadline.** Send along how much time is left (gRPC does this with `grpc-timeout`). Then the third server in the chain does not begin with something that nobody is waiting for any more.
- **Sorting by importance.** Google marks requests in four classes, from "critical" to "may be dropped". Under pressure, the statistics are thrown out first, and the orders last.

And **repeat in one place only**. If three layers on top of each other each make 3 attempts, 3 × 3 × 3 = 27 requests arrive at the bottom.

### The printer without paper

Now the waiting. For this, a tool that you know from your home: the **circuit breaker**. If there is a short circuit, it interrupts, and the rest of the house still has light.

Look at `src/breaker.rs` above. It's a state machine with three states:

```mermaid
stateDiagram-v2
  Closed --> Open: 5 failures in a row
  Open --> Trying: 5 seconds are over, one may go
  Trying --> Closed: it worked
  Trying --> Open: it failed again
```

Careful with the words, they come from electricity: *closed* means that the current flows. *Open* means interrupted. Two details that are often wrong:

- **Trying lets exactly one through.** If the printer has just recovered, a crowd of 400 waiting ones would be its next end.
- **Latecomers don't count.** An answer that was sent before the interruption says nothing about now.

And it has no clock of its own: the time is given to it. So the tests need not wait for five seconds. And here is the service, with 100 places:

```rust title="src/bin/printer.rs"
//! A web service with 100 places. 400 orders per second need 5 ms each.
//! 40 receipts per second need the printer, 20 ms each. From second 10 to 20, the printer does not answer.
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use storm::breaker::Breaker;
use tokio::sync::Semaphore;
use tokio::time::{Instant, interval, sleep, timeout};

#[derive(Clone, Copy)]
struct Plan {
    name: &'static str,
    /// How long we wait for the printer.
    limit: Duration,
    /// So many of the 100 places may wait for the printer at the same time.
    printer_places: usize,
    breaker: bool,
}

struct Service {
    plan: Plan,
    start: Instant,
    places: Semaphore,
    printer_places: Semaphore,
    breaker: Mutex<Breaker>,
    /// Per 5 seconds: orders that were taken.
    orders: [AtomicU32; 6],
    receipts: AtomicU32,
    /// How often somebody has waited for the broken printer in vain.
    in_vain: AtomicU32,
}

impl Service {
    fn second(&self) -> usize {
        self.start.elapsed().as_secs() as usize
    }

    async fn printer(&self) {
        if (10..20).contains(&self.second()) {
            sleep(Duration::from_secs(60)).await; // no answer, and no error either
        }
        sleep(Duration::from_millis(20)).await;
    }

    async fn order(self: Arc<Self>) {
        let came = self.second() / 5;
        let Ok(_place) = self.places.try_acquire() else { return };
        sleep(Duration::from_millis(5)).await;
        self.orders[came].fetch_add(1, Relaxed);
    }

    async fn receipt(self: Arc<Self>) {
        let Ok(_place) = self.places.try_acquire() else { return };
        let Ok(_printer_place) = self.printer_places.try_acquire() else { return };
        if self.plan.breaker && !self.breaker.lock().unwrap().allows(Instant::now().into_std()) {
            return;
        }
        let ok = timeout(self.plan.limit, self.printer()).await.is_ok();
        self.breaker.lock().unwrap().report(Instant::now().into_std(), ok);
        if ok { &self.receipts } else { &self.in_vain }.fetch_add(1, Relaxed);
    }
}

async fn run(plan: Plan) {
    let service = Arc::new(Service {
        plan,
        start: Instant::now(),
        places: Semaphore::new(100),
        printer_places: Semaphore::new(plan.printer_places),
        breaker: Mutex::default(),
        orders: Default::default(),
        receipts: AtomicU32::new(0),
        in_vain: AtomicU32::new(0),
    });
    let mut tick = interval(Duration::from_millis(25)); // 40 times per second
    for _ in 0..30 * 40 {
        tick.tick().await;
        tokio::spawn(service.clone().receipt());
        for _ in 0..10 {
            tokio::spawn(service.clone().order());
        }
    }
    sleep(Duration::from_secs(1)).await;
    let orders: Vec<String> =
        service.orders.iter().map(|n| format!("{:>3} %", (n.load(Relaxed) * 100 / 2000).min(100))).collect();
    let (receipts, in_vain) = (service.receipts.load(Relaxed), service.in_vain.load(Relaxed));
    println!("{:<30} {}   receipts: {receipts:>4}, in vain: {in_vain}", plan.name, orders.join("  "));
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    println!("{:<30}   0-5  5-10  10-15  15-20  20-25  25-30", "orders taken, second");
    let (long, short) = (Duration::from_secs(30), Duration::from_secs(1));
    for (name, limit, printer_places, breaker) in [
        ("30 s time limit", long, 100, false),
        ("places for the printer: 10", long, 10, false),
        ("1 s time limit", short, 100, false),
        ("places, 1 s, and a fuse", short, 10, true),
    ] {
        run(Plan { name, limit, printer_places, breaker }).await;
    }
}
```

```bash
cargo run -q --release --bin printer
```

```text
orders taken, second             0-5  5-10  10-15  15-20  20-25  25-30
30 s time limit                100 %  100 %   47 %    0 %    0 %    0 %   receipts:  400, in vain: 0
places for the printer: 10     100 %  100 %  100 %  100 %  100 %  100 %   receipts:  400, in vain: 0
1 s time limit                 100 %  100 %  100 %  100 %  100 %  100 %   receipts:  800, in vain: 400
places, 1 s, and a fuse        100 %  100 %  100 %  100 %  100 %  100 %   receipts:  716, in vain: 15
```

1. **30 s time limit:** from second 10 on, each receipt takes a place and keeps it. 40 per second, so after 2.5 seconds all 100 are gone. Look: in the seconds 10 to 15, exactly about half of the orders came through. After that **none**. And even at second 20, when the printer has paper again, nothing goes, because the waiting ones are still waiting for the end of their 30 seconds. The orders never needed the printer.
2. **Places for the printer: 10.** Orders: 100 percent. One single line, `try_acquire`. This is called a **bulkhead**, after the walls in a ship: one chamber fills up with water, the ship floats.
3. **1 s time limit:** helps as well. 40 × 1 = 40 places, that fits. Little's law says so beforehand. But with 120 receipts per second, it would be over again. And 400 times somebody waited for a second in vain.
4. **All together:** only 15 waited in vain. The fuse noticed after a few failures that it's pointless, and answered at once from then on. There are a few receipts fewer than in line 3, because after the repair, it takes up to five seconds until somebody goes to look.

So which of the three? **Always the time limit** (without it, nothing else works), **the bulkhead for everything that is not essential**, and the fuse where failing quickly is worth something, because there is an alternative: "The receipt will come by email."

### Practising accidents: simulation

How do you test a power cut? You cannot pull the plug a thousand times. And if an error shows up on the 700th time, you want to have *exactly this one* once more.

You already saw the solution in [the replicated store](/programming/rust/55-replicated-store/), for networks. Now in general, it consists of three rules:

1. The core knows only a **trait** for each thing outside: disk, network, clock, chance.
2. In the test, a **simulated** version is behind it, and it is as nasty as the real one may be.
3. All chance comes from **one number**, the seed.

In `src/disk.rs`, there is the trait `Disk` with a disk that loses unsynced things in a power cut, sometimes in the middle of a line. In `src/notebook.rs`, a notebook for orders that syncs only every fourth time, to save time. That is allowed (databases call it *group commit*), as long as it doesn't say "written down" too early. And now 1,000 lives:

```rust title="src/bin/powercut.rs"
//! 1,000 lives of a notebook. Each one ends with a power cut at a random moment.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use storm::{disk::SimDisk, notebook::Notebook};

/// Everything that chance decides comes from this one number.
fn one_life(seed: u64, hasty: bool) -> Result<(), String> {
    let mut rng = StdRng::seed_from_u64(seed);
    let mut book = Notebook::new(SimDisk::new(rng.random()), hasty);
    let mut promised = Vec::new();
    for order in 1..=rng.random_range(1..20) {
        promised.extend(book.write(order));
    }
    book.disk.power_cut();
    let text = book.disk.contents();
    // A last line without its end is a half one, and does not count.
    let whole: Vec<&str> = text.split_inclusive('\n').filter(|l| l.ends_with('\n')).map(str::trim).collect();
    match promised.iter().find(|p| !whole.contains(&p.to_string().as_str())) {
        Some(lost) => Err(format!("seed {seed}: order {lost} was promised, and is gone")),
        None => Ok(()),
    }
}

fn main() {
    for hasty in [true, false] {
        let lost: Vec<u64> = (0..1000).filter(|&seed| one_life(seed, hasty).is_err()).collect();
        println!("hasty = {hasty}: {} of 1000 lives with a loss", lost.len());
        if let Some(&seed) = lost.first() {
            println!("  {:?}", one_life(seed, hasty));
            println!("  {:?}", one_life(seed, hasty));
        }
    }
}
```

```bash
cargo run -q --bin powercut
```

```text
hasty = true: 651 of 1000 lives with a loss
  Err("seed 2: order 17 was promised, and is gone")
  Err("seed 2: order 17 was promised, and is gone")
hasty = false: 0 of 1000 lives with a loss
```

The hasty one gets caught hundreds of times. And with its seed, the same accident happens again, as often as you want: with `dbg!`, with a debugger, tomorrow, on a colleague's computer. An error that you can repeat is half repaired.

Rust is especially good for this: no hidden runtime does anything by chance, and with traits and generics, the simulated disk costs nothing in the finished program. FoundationDB became famous with this method, TigerBeetle and Turso work with it too. For networks with tokio, there are the crates `turmoil` and `madsim`. Even without them, you can do a lot: tokio's paused clock, a seed, and a trait are enough, as you see. One thing to watch out for: a `HashMap` has a different order each time you start the program. In a simulation, take a `BTreeMap`.

### Rebuilding at full speed

A large system is never switched off. During each release, the old and the new program run **at the same time**, for minutes or, with old devices, for years. So each change to a format has to survive two questions:

- Can the **new** program read what the **old** one has written? (*backwards*)
- Can the **old** program read what the **new** one writes? (*forwards*)

Bruna's first order had one drink, and the price as a decimal number. Now we want several items and cents. Look at `src/order.rs`: `Order` is the way we *think* today. `Stored` is the list of everything that may still be lying around. With `untagged`, serde tries one form after the other. Only the function `read` knows the past, and the rest of the program knows only `Order`.

```rust title="src/bin/versions.rs"
use storm::order::{FirstOrder, read, write};

fn main() -> serde_json::Result<()> {
    let old_text = r#"{"drink":"latte","price":3.5}"#;
    println!("new program reads old text:  {:?}", read(old_text)?);

    let order = read(r#"{"items":[{"drink":"latte","cents":350},{"drink":"croissant","cents":220}]}"#)?;
    for old_readers in [true, false] {
        let text = write(&order, old_readers)?;
        println!("\nwritten: {text}");
        println!(
            "old program reads: {:?}",
            serde_json::from_str::<FirstOrder>(&text).map_err(|e| e.to_string())
        );
        println!("new program reads: {} items", read(&text)?.items.len());
    }
    Ok(())
}
```

```bash
cargo run -q --bin versions
```

```text
new program reads old text:  Order { items: [Item { drink: "latte", cents: 350 }] }

written: {"items":[{"drink":"latte","cents":350},{"drink":"croissant","cents":220}],"drink":"latte + croissant","price":5.7}
old program reads: Ok(FirstOrder { drink: "latte + croissant", price: 5.7 })
new program reads: 2 items

written: {"items":[{"drink":"latte","cents":350},{"drink":"croissant","cents":220}]}
old program reads: Err("missing field `drink` at line 1 column 75")
new program reads: 2 items
```

The old program can read the first text, because serde simply ignores unknown fields. It fails with the second one. So the order is important:

```cards
eye | 1. Extend | The new program can read both forms, and still writes both.
clock | 2. Wait | Until no old one is running any more, or could be rolled back to. Days, not minutes.
db | 3. Convert | Old data in the database, in small portions.
box | 4. Remove | Write only the new form. Later on, stop reading the old one, too.
```

Four small releases instead of one large one. And after **each** of them you could go back. The rule that lies behind: *never change something and its counterpart in the same release.* (This also applies to columns in the database, as on [the page about databases](/programming/rust/39-databases/).) Never do these two things: give an old field a new meaning, and use `deny_unknown_fields` on messages from other programs. The latter turns every extension into a failure.

### Forty cafés, but not one single one

All these means make failures rarer. The next question is: **how many does it hit when it happens?** This is called the *blast radius*.

```cards
box | Cells | Not one large system for 40 cafés, but four small ones for 10 each. If one breaks, 30 are still open.
clock | In steps | New versions first to one café, then a cell, then all. And in between, look at the numbers.
gear | Switches | New things behind a switch in the configuration. Switching off takes seconds, a release takes an hour.
sleep | Working without | Each café takes orders even if the centre is gone, and hands them in later.
```

You have already built all the parts: idempotent handing in from [the job system](/programming/rust/56-job-system/), changing the configuration while running from [the load balancer](/programming/rust/52-load-balancer/).

And **static stability**: a system should need nothing new in an emergency. In the case of OpenAI on [the last page](/programming/rust/57-kubernetes-operator/), the repair needed exactly the thing that was broken. So ask for every emergency plan: "What does this need itself?"

### The shape of a large Rust project

In a large project the question is no longer "does it compile?", but "**who can still change it?**" This is what has proved itself:

```tree
title One project, many crates
folder cafe | the workspace
  file Cargo.toml | one place for all versions
  folder crates
    folder domain | orders, prices, rules. No tokio, no network, no database
    folder store | speaks with PostgreSQL. Knows domain
    folder printing | speaks with printers. Knows domain
    folder telemetry | logs and metrics, the same for all
  folder bins
    folder till | main.rs puts the parts together
    folder night-shift | main.rs puts other parts together
  folder docs/decisions | why it is as it is
```

- **The arrows point inwards.** `store` knows `domain`, never the other way round. So the rules can be tested in milliseconds, and the database can be exchanged. You have done this in each project of this stage: `raft.rs` without a network, `wanted.rs` without a cluster, `Breaker` without a clock.
- **Crate borders are real borders.** Between modules, someone will take the shortcut one day. Between crates, Cargo does not allow circles. And only changed crates are built again.
- **Types as borders.** `struct CafeId(u32)` and `struct Cents(u32)` cost nothing, and nobody confuses them in a function with six numbers. The larger the project, the more this is worth, because the compiler reads all 200,000 lines, and people don't.
- **Few generics at the borders.** At the seams between large parts, a `dyn Trait` or an enum is often better: shorter build times, readable errors. Generics inside, where it matters.
- **Write down decisions.** Half a page for each: what was the question, what did we choose, what did we reject, and why. In three years, the "why" is the only thing that is not in the code.

And if you come into a large foreign project yourself? Not from the first file to the last. Rather: `cargo tree --workspace --depth 1` (which parts, who knows whom), then **one** request from `main.rs` to the database and back, then the tests, then `git log` of the file that you want to change.

### Replacing the old

"This old thing, we'll simply rewrite it." This sentence has cost more companies their health than any bug. The old program knows a thousand special cases that nobody remembers.

It goes better in pieces. Put something in front of the old one (a doorman), which passes everything through. Then replace **one** path, let both compute for a while, compare the results, and only then switch over. Then the next. This is how Bruna got her new program: first the counter through the C interface, then the recipes, and at the end, the C program was so small that it could be taken out in one evening. And this is how Rust gets into most companies: not with a large decision, but with one library, at the place where it hurts most.

## Worked example

It is Monday, 8:10. "The tills are hanging, in all cafés." You have the numbers of the last minutes. How do you proceed?

| Time | Requests per second | Working at the same time | Answers in time | CPU of the database |
| --- | --- | --- | --- | --- |
| 8:00 | 300 | 3 | 100 % | 20 % |
| 8:04 | 300 | 60 | 97 % | 21 % |
| 8:05 | 900 | 100 | 3 % | 95 % |
| 8:10 | 1,150 | 100 | 0 % | 96 % |

1. **What came first?** Not the many requests. At 8:04, there were 300 as always, but 60 at the same time instead of 3. Little: 60 = 300 × 0.2 s. So each request suddenly took 200 ms instead of 10. Something behind it became slow.
2. **What keeps it alive?** From 8:05 on, there are three to four times as many requests, although there are not more guests. Those are repetitions. And the CPU of the database is high *because of them*. Whoever looks only at 8:10 says: "The database is too small", and buys a larger one.
3. **First help, then research.** The storm must stop: let only a part through at the entrance (say 300 per second, the rest gets a 503 at once), and switch repeating off, if there is a switch. After one minute the queue is empty. Then gradually open again.
4. **Then the trigger.** 8:04: what happened there? A release? A scheduled job at 8 o'clock? In our case: a nightly report, which this Monday began at 8.
5. **And what stays?** Not "be careful with reports". Rather: the server throws away old requests, the clients get a budget, the report gets its own bulkhead of 5 connections. And an experiment in the test system that shows that it now recovers by itself.

Point 5 is the difference. The report will be there again one day, under another name. The question is not how to prevent every jolt, but: **does the system come back on its own?**

**What you should remember:** Every wait needs an end, every queue a limit, every repetition a budget. Calculate with Little how many fit in. Throw old work away. Test accidents by simulation. Change in small steps that can be taken back. And build so that a failure stays small.

## Demo lab

Four functions are empty: `may_repeat`, `allows`, `report` and `write`.

```bash norun
./58-large-systems/setup.sh
cd ~/rust-labs/58-large-systems
cargo test
cargo run --release --bin storm
cargo run --release --bin printer
```

Afterwards, play with the numbers in `src/main.rs`: with how many guests per second does "only one attempt" no longer recover either? And at what load does the budget alone suffice? (Try 700, and change the 9000 in the percentages to 7000.)

## Exercises

### Recall

1. What does Little's law say?
2. What is a metastable failure?
3. What is the difference between a bulkhead and a circuit breaker?

<details>
<summary>Solutions</summary>

1. Inside at the same time = arrivals per second × time that each one stays.
2. One in which the system remains in the bad state although the trigger has gone, because something (mostly repeating) keeps it there.
3. The bulkhead limits **how many** may wait for a thing at the same time. The circuit breaker stops asking **at all** for a while after several failures.

</details>

### Apply

1. A service has 50 connections to the database, and each query takes 20 ms. How many queries per second are possible at most?
2. You want to rename the field `drink` to `name` in all messages. Which releases do you need?
3. In `printer.rs`, 120 receipts per second arrive instead of 40. Will the time limit of 1 s alone be enough? Calculate first.

<details>
<summary>Solutions</summary>

1. 50 = x × 0.02, so x = 2,500 per second. In practice, plan for about half, because of the queues that form before.
2. First: read both (`#[serde(alias = "drink")]` at the field `name` for reading), while still writing `drink`. When all are able to read both: write `name`. When no old text is left: remove the alias.
3. 120 × 1 s = 120 places, and there are 100. No. A time limit of 0.5 s would need 60, which fits, but leaves only 40 for the orders. The bulkhead is the cleaner answer.

</details>

### Troubleshoot

1. The server has 100 % CPU and answers at normal speed, but all users see errors. How can that be?
2. After a failure of 10 minutes, everything is back. 30 seconds later, everything fails again, and so on, in a regular rhythm.
3. The simulation finds an error with seed 4711. When you run it again with 4711, all is well.

<details>
<summary>Solutions</summary>

1. It is working on old requests. The users have given up already. Measure how long requests were in the queue, and not only how long the processing took.
2. All clients come back at the same moment: with the same pause between attempts, or with caches that expire at the same time. Add chance to every pause (*jitter*), and let the clients back in gradually.
3. Then not all chance comes from the seed. Usual suspects: the order of a `HashMap`, `Instant::now()` somewhere in the core, real threads.

</details>

### Design

1. The page of the café shows the menu, the weather and recommendations. The recommendations are slow. What do you do?
2. Your team wants to divide a working program into twelve services. What do you ask?
3. Should the central server wait for the confirmation from the till before it answers the guest?

<details>
<summary>Solutions</summary>

1. The menu is essential, the others aren't. Own bulkhead, short time limit (100 ms), and if it fails, simply leave the box out or show the ones from yesterday. Nobody goes home because of a missing recommendation.
2. Which problem will it solve? Good reasons: teams that hinder each other, parts with a very different load. Against it: each function call becomes a network call, with all the problems of this page. A workspace with clean crates is often the better first step, and it can be cut up later on.
3. Better not. It writes the order down safely, answers, and a job system carries it to the till. So a hanging till hits only its own café. But the guest must be able to see the state: "accepted", then "in preparation".

</details>

## Break-fix scenario

Time limit: 25 minutes. `./58-large-systems/break.sh`, then `~/rust-labs/58-large-systems-broken`.

**The message:** "The printer service had been gone for a minute. When it came back up, it fell over at once, again and again, each time it had just started. And since the release on Thursday, the old tills have been showing an empty screen."

<details>
<summary>Solution</summary>

1. `after_the_pause_only_one_goes_to_look`: after the pause, the fuse lets everyone through. In `allows`, for `Open`, only `true` is returned, and the state does not change. So the whole crowd falls upon the printer that has just started. Repair: `self.state = State::Trying { until: now + PAUSE };` before the `true`.
2. `both_programs_can_read_during_the_change`: `write` ignores `old_readers`, so the old fields are missing. "Extend" and "remove" have been put into one release. Repair: `old_readers.then(|| ..)` instead of `None`.
3. What helped here was not a cleverer programmer, but two tests which describe a *situation* instead of a function. When repairing, keep the test first.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? 200 requests per second arrive, each one takes 0.5 seconds. How many are inside at the same time? Type the number.
= 100
! Little's law: 200 × 0.5.

? A server has recovered, but is only working on requests whose guests have gone. What is this called?
+ A metastable failure
- A memory leak
- A deadlock
! The trigger has gone, the state stays.

? In the experiment, which means brought the fastest recovery?
- A budget for repeating alone
- Only one attempt
+ The server throws old requests away
! The help lies with the one who is overloaded.

? Three layers each make 3 attempts. How many requests arrive at the bottom in the worst case? Type the number.
= 27
! 3 × 3 × 3. So repeat in one place only.

? A circuit breaker is open. What does that mean?
+ Nobody is let through
- Everybody is let through
- Exactly one is let through
! As with electricity: an open circuit is interrupted.

? What is the name of the limit "at most 10 may wait for the printer"?
= bulkhead | a bulkhead | the bulkhead
! After the walls in a ship.

? Why does all chance in a simulation come from one seed?
- It is faster
+ So that each accident can be repeated exactly
- Because Rust allows only one generator
! An error that you can repeat is half repaired.

? You want to change a message format. What does the first release do?
- Write only the new form
- Delete the old data
+ Read both forms, and still write the old fields
! Old and new programs run at the same time.

? What does serde do with unknown fields if you say nothing about it?
+ It ignores them
- It reports an error
- It stores them in a map
! That is what makes extending possible.

? In a workspace: which direction is right?
+ The database crate knows the crate with the rules
- The crate with the rules knows the database crate
- Both know each other
! The arrows point inwards, to the rules. Cargo does not allow circles anyway.
```

## Common mistakes

- No time limit. The standard of many libraries is "for ever".
- Repeating in each layer, without a budget, and without chance in the pause.
- Making queues longer "so that nothing gets lost".
- Calling a service healthy because it is working. What counts are answers **in time**.
- Combining a format change and its counterpart in one release.
- A fuse for everything. It adds states and riddles. Without an alternative for the case of failure, it brings little.
- Building for a million users when there are 40 cafés. Each of these means costs something, too.

## In production

Four numbers per service are enough for the start: requests per second, share of errors, duration (the slowest percent, not the average), and how full it is (places, connections, queue). With Little you can check whether they fit together. How to collect them: [Observability](/programming/rust/40-observability/).

You don't have to build everything by yourself: `tower` contains time limits, limits, load shedding and budgets for repeating as layers for axum and tonic. After this page you know what they do and in which order they belong: the limit at the very outside, then the time limit, then the repeating, on the inside.

And practise it. Once a quarter, in the test system, during working hours, with an announcement: "Today at 2, we take the printer's paper away." The first time, something unexpected will happen. That is what it's for.

## The same idea in other languages

| Language | What it looks like there |
| --- | --- |
| Go | `context` carries the deadline through all layers, `errgroup` and channels for limits. For tests with a jumping clock, `testing/synctest`. See [the load balancer in Go](/programming/go/43-load-balancer/) |
| Python | `asyncio.timeout`, `Semaphore`. The ideas are the same, see [Coping with failure](/programming/python/41-failure/) and [Behaviour under load](/programming/python/48-load/) |
| Java | `resilience4j` with ready-made fuses and bulkheads, one thread pool per neighbour |

The means of this page are not a matter of the language. What Rust adds: borders that the compiler checks, a program without pauses for garbage collection, and a core that can be simulated easily.

## Oral questions

1. Explain to Bruna's owner Mira why a server works at full speed, and nobody gets an answer. (See [The storm that does not end](#the-storm-that-does-not-end))
2. Why did the budget alone not help in the experiment? ([The same section](#the-storm-that-does-not-end))
3. How do you calculate if a time limit is short enough? ([How many are inside at the same time?](#how-many-are-inside-at-the-same-time))
4. Which four steps does a format change have? ([Rebuilding at full speed](#rebuilding-at-full-speed))
5. How do you replace an old system without a big bang? ([Replacing the old](#replacing-the-old))

## Cheat sheet

| Danger | Means | In Rust |
| --- | --- | --- |
| Endless waiting | Time limit | `tokio::time::timeout(d, future)` |
| One neighbour takes all places | Bulkhead | `Semaphore::try_acquire()` for each neighbour |
| Pointless asking | Circuit breaker | State machine, one may try |
| Retry storm | Budget, jitter, one layer only | A purse with 0.1 per request |
| Work for nobody | Throw away old requests | `if sent.elapsed() > LIMIT { return }` |
| Too much work | Say no at once | 503 with `Retry-After` |
| Old and new side by side | Extend, wait, convert, remove | `#[serde(default)]`, `alias`, `untagged` |
| Accidents that can't be repeated | Simulation with a seed | Trait for the outside world, `StdRng::seed_from_u64` |
| Everything fails together | Cells, steps, switches | Configuration, not code |

## Primary sources

- [Amazon: report about 7 December 2021](https://aws.amazon.com/message/12721/)
- [Metastable Failures in the Wild](https://www.usenix.org/publications/loginonline/metastable-failures-wild) (USENIX), the study with 21 failures
- Google's SRE book: [Handling Overload](https://sre.google/sre-book/handling-overload/) and [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [FoundationDB: Simulation and Testing](https://apple.github.io/foundationdb/testing.html)
- [tower](https://docs.rs/tower), [turmoil](https://docs.rs/turmoil)

```story
Mira locks the café. It's the first one, the small one, with the crooked door. Inside, Bruna is humming. On the counter lies Lena's notebook, open at the first page. *What is a program?* is written there, in the handwriting of somebody who does not dare to ask it.
"Do you know what I like best about it?", says Ada. "Not that it's fast." "But?" "That we can go home."
Outside it has begun to snow. In forty cafés, the lights go out one after the other, just as they should. Somewhere, a doorman counts to zero. A steward walks their round, finds everything in its place, and walks on.
And Bruna, who was once unable to count beyond 255, writes a number on her small display: **1,000,000**. Then she makes herself quite warm, for the morning.
```

```next
win You have gone all the way: from `println!` to storage engines, consensus, operators, and systems that come back on their own. There is no page after this one that you could not understand.
hook Only one thing is missing. Somebody will sit opposite you, with a glass of water and a friendly face, and say: "So, tell me about ownership." Would you know where to begin?
/programming/rust/95-interview-questions/ | Interview questions
```
