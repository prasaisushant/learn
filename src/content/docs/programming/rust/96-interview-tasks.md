---
title: Interview tasks
description: 15 practical Rust tasks as they are set in interviews, from counting log lines to async limits, recovery after a power cut and sound unsafe code. With tests and explained solutions.
sidebar:
  label: Interview tasks
  order: 96
---

*Tested with Rust 1.100.1, edition 2024. Time: 15 to 45 minutes per task.*

```story
The laptop is already open. "Don't worry about the names of the functions", says the friendly face. "I don't know them by heart either."
Lena looks at the empty function. Her fingers want to start at once. Then she hears Ada's voice: *First ask, then think, then write.*
"May I ask something first? What should happen with an empty log?" The friendly face puts down the pen, and leans back. It looks very content.
```

## How to work on them

```bash norun
git clone https://github.com/prasaisushant/learn.git
cd learn/labs/programming/rust
./96-interview-tasks/setup.sh
cd ~/rust-labs/96-interview-tasks
cargo test --test t01
```

If you already have the repository, begin at the third line. You get one project with 15 files, `src/t01.rs` to `src/t15.rs`, and a test for each in `tests/`. In the beginning, all of them fail.

```cards
question | 1. Ask | What may the input look like? Empty? Very large? What about ties? Say your assumptions aloud.
person | 2. Explain | One sentence about the plan, and what it costs. Only then write.
bolt | 3. The simple one first | A working simple solution is worth more than half a clever one. Improve afterwards.
eye | 4. Test | Walk through with a small example, before somebody asks you to.
```

Read the tests only when you're stuck, because in an interview you don't get to see them either. And set yourself a clock: 30 minutes. It feels different.

## 1. The busiest addresses

**Basic** · Reading, maps, sorting

**Goal.** Read a log line by line, count, sort.

**Setup.** The file `src/t01.rs`:

```rust norun
use std::io::{self, BufRead};

/// The n addresses with the most lines in the log, the largest first.
/// With the same number, the address decides, in the order of the alphabet.
/// The address is the first word of a line. Empty lines don't count.
pub fn top(log: impl BufRead, n: usize) -> io::Result<Vec<(String, u32)>> {
    todo!()
}
```

**Your task.** Write `top`. It gets a log and gives the addresses with the most lines.

**How to check.**

```bash norun
cargo test --test t01
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::collections::HashMap;
use std::io::{self, BufRead};

/// The n addresses with the most lines in the log, the largest first.
/// With the same number, the address decides, in the order of the alphabet.
/// The address is the first word of a line. Empty lines don't count.
pub fn top(log: impl BufRead, n: usize) -> io::Result<Vec<(String, u32)>> {
    let mut seen: HashMap<String, u32> = HashMap::new();
    for line in log.lines() {
        let line = line?;
        let Some(address) = line.split_whitespace().next() else { continue };
        match seen.get_mut(address) {
            Some(count) => *count += 1,
            None => {
                seen.insert(address.to_string(), 1);
            }
        }
    }
    let mut all: Vec<(String, u32)> = seen.into_iter().collect();
    all.sort_unstable_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    all.truncate(n);
    Ok(all)
}
```

- **`log.lines()`** reads line by line, so a log of 50 GB fits too. Memory grows only with the number of different addresses.
- **`line?`** hands on a read error. If you skip it with `flatten()` or `unwrap_or_default()`, the result looks complete although the disk has failed.
- **First `get_mut`, then `insert`:** `entry(address.to_string())` would be shorter, but makes a new text for each line. Here it's only made for a new address. In an interview, write the short one, and mention the other.
- **`then_with`** compares the names only if the numbers are equal. Without it, the order would be different each time, because a `HashMap` has none.

**What they look for:** that you ask about ties and about the size of the file **before** you write. More in [Counting](/programming/rust/16-collections/#counting-the-most-useful-line-of-this-page).

</details>

## 2. Who is in the shop?

**Basic** · Slices, sorting, `match`

**Goal.** Sort first, then walk through once.

**Setup.** The file `src/t02.rs`:

```rust norun
/// Somebody is in the shop from `from` to `to`, in hours. `to` is not included.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Shift {
    pub from: u32,
    pub to: u32,
}

/// The times in which at least one person is there, sorted, and as few as possible:
/// 8-12 and 12-15 become 8-15.
pub fn merge(shifts: &[Shift]) -> Vec<Shift> {
    todo!()
}
```

**Your task.** Several people have shifts. Write `merge`, which says from when to when at least one of them is there.

**How to check.**

```bash norun
cargo test --test t02
```

<details>
<summary>Show the solution</summary>

```rust norun
/// Somebody is in the shop from `from` to `to`, in hours. `to` is not included.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Shift {
    pub from: u32,
    pub to: u32,
}

/// The times in which at least one person is there, sorted, and as few as possible:
/// 8-12 and 12-15 become 8-15.
pub fn merge(shifts: &[Shift]) -> Vec<Shift> {
    let mut sorted = shifts.to_vec();
    sorted.sort_unstable_by_key(|s| s.from);
    let mut merged: Vec<Shift> = Vec::new();
    for shift in sorted {
        match merged.last_mut() {
            Some(last) if shift.from <= last.to => last.to = last.to.max(shift.to),
            _ => merged.push(shift),
        }
    }
    merged
}
```

- **Sorted by beginning**, a shift can only touch the last one of the result. That turns a comparison of all with all into a single walk.
- **`last_mut()`** gives an `Option<&mut Shift>`, and with the guard `if shift.from <= last.to` it's changed in place.
- **`max`** is what is mostly forgotten: 9-10 lies inside 8-18, and must not shorten it.
- The cost is that of sorting, O(n log n).

**What they look for:** that you name the case "one inside the other" by yourself. More in [match](/programming/rust/05-decisions-and-loops/#match-every-case-gets-an-answer).

</details>

## 3. Three faults in twelve lines

**Basic** · Finding faults, text, numbers

**Goal.** Find the inputs at which a harmless-looking function panics.

**Setup.** The file `src/t03.rs`:

```rust norun
/// The first `max` letters of a name, for the small display.
pub fn short(name: &str, max: usize) -> &str {
    &name[..max]
}

/// The average price in cents. `None` if there is nothing.
pub fn average(prices: &[u32]) -> Option<u32> {
    let sum: u32 = prices.iter().sum();
    Some(sum / prices.len() as u32)
}

/// How much the guest gets back. `None` if it isn't enough.
pub fn change(paid: u32, price: u32) -> Option<u32> {
    Some(paid - price)
}
```

**Your task.** The three functions work in the shop window, but not in life. Find an input for each at which it panics or gives nonsense, then repair it. The signatures stay.

**How to check.**

```bash norun
cargo test --test t03
```

<details>
<summary>Show the solution</summary>

```rust norun
/// The first `max` letters of a name, for the small display.
pub fn short(name: &str, max: usize) -> &str {
    match name.char_indices().nth(max) {
        Some((end, _)) => &name[..end],
        None => name,
    }
}

/// The average price in cents. `None` if there is nothing.
pub fn average(prices: &[u32]) -> Option<u32> {
    let sum: u64 = prices.iter().map(|&p| u64::from(p)).sum();
    let average = sum.checked_div(prices.len() as u64)?;
    u32::try_from(average).ok()
}

/// How much the guest gets back. `None` if it isn't enough.
pub fn change(paid: u32, price: u32) -> Option<u32> {
    paid.checked_sub(price)
}
```

- **`short`:** `&name[..max]` counts bytes, not letters. With "Zoë" and 3, it cuts through the ë and panics, and with a name that is too short as well. `char_indices().nth(max)` gives the position at which the letter number `max` begins.
- **`average`:** an empty list divides by 0. And the sum of large prices doesn't fit into a `u32`. `checked_div` gives `None` for 0, and `u64` gives room.
- **`change`:** `paid - price` panics in a debug build. In a release build, the guest gets about 42 million back, in euros. `checked_sub` says what is meant.

**What they look for:** that you look for inputs systematically: empty, one, very large, not ASCII, equal. More in [When a number does not fit](/programming/rust/02-values-and-types/#when-a-number-does-not-fit).

</details>

## 4. Understanding an order

**Intermediate** · Parsing, own errors, `FromStr`

**Goal.** Turn text into types, with errors that help.

**Setup.** The file `src/t04.rs`:

```rust norun
use std::fmt;
use std::str::FromStr;

#[derive(Debug, PartialEq)]
pub struct Line {
    pub count: u32,
    pub drink: String,
}

#[derive(Debug, PartialEq)]
pub enum OrderError {
    Empty,
    BadCount(String),
    NoDrink,
}

impl fmt::Display for OrderError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            OrderError::Empty => write!(f, "the order is empty"),
            OrderError::BadCount(text) => write!(f, "{text:?} is not a number from 1 to 99"),
            OrderError::NoDrink => write!(f, "after the number, the drink is missing"),
        }
    }
}

impl std::error::Error for OrderError {}

/// "2x flat white" or "tea". Without a number, it is one.
/// A number is there if the first word begins with a digit.
impl FromStr for Line {
    type Err = OrderError;

    fn from_str(text: &str) -> Result<Self, Self::Err> {
        todo!()
    }
}

/// All lines of an order, separated by commas. The first fault ends it.
pub fn order(text: &str) -> Result<Vec<Line>, OrderError> {
    todo!()
}
```

**Your task.** "2x flat white, tea" should become a list. Write `from_str` for one line and `order` for all.

**How to check.**

```bash norun
cargo test --test t04
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::fmt;
use std::str::FromStr;

#[derive(Debug, PartialEq)]
pub struct Line {
    pub count: u32,
    pub drink: String,
}

#[derive(Debug, PartialEq)]
pub enum OrderError {
    Empty,
    BadCount(String),
    NoDrink,
}

impl fmt::Display for OrderError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            OrderError::Empty => write!(f, "the order is empty"),
            OrderError::BadCount(text) => write!(f, "{text:?} is not a number from 1 to 99"),
            OrderError::NoDrink => write!(f, "after the number, the drink is missing"),
        }
    }
}

impl std::error::Error for OrderError {}

/// "2x flat white" or "tea". Without a number, it is one.
/// A number is there if the first word begins with a digit.
impl FromStr for Line {
    type Err = OrderError;

    fn from_str(text: &str) -> Result<Self, Self::Err> {
        let text = text.trim();
        if text.is_empty() {
            return Err(OrderError::Empty);
        }
        if !text.starts_with(|c: char| c.is_ascii_digit()) {
            return Ok(Line { count: 1, drink: text.to_string() });
        }
        let (number, drink) = text.split_once(' ').unwrap_or((text, ""));
        let count = number
            .strip_suffix('x')
            .and_then(|n| n.parse().ok())
            .filter(|n| (1..=99).contains(n))
            .ok_or_else(|| OrderError::BadCount(number.to_string()))?;
        match drink.trim() {
            "" => Err(OrderError::NoDrink),
            drink => Ok(Line { count, drink: drink.to_string() }),
        }
    }
}

/// All lines of an order, separated by commas. The first fault ends it.
pub fn order(text: &str) -> Result<Vec<Line>, OrderError> {
    text.split(',').map(str::parse).collect()
}
```

- **`FromStr`** gives you `"2x tea".parse::<Line>()` for free. That is the expected place for such code.
- **`strip_suffix`, `parse`, `filter`** in one chain of `Option`: whatever goes wrong, at the end there is one single error, with the text that was wrong.
- **`collect()` into a `Result<Vec<_>, _>`** stops at the first error. It's the shortest line of the solution, and the one that people notice.
- **The error is an enum**, so a program can react to it, and has `Display`, so that a person can read it.

**What they look for:** no `unwrap` on foreign text. More in [Your own error type](/programming/rust/15-errors/#your-own-error-type).

</details>

## 5. A cache that forgets

**Intermediate** · Collections, generics, ownership

**Goal.** Combine two structures so that both questions are quick.

**Setup.** The file `src/t05.rs`:

```rust norun
use std::collections::HashMap;
use std::hash::Hash;

/// Keeps at most `limit` values. If it is full, the one that was not used for the longest time goes.
pub struct Cache<K, V> {
    values: HashMap<K, V>, // and whatever else you need
}

impl<K: Hash + Eq + Clone, V> Cache<K, V> {
    pub fn new(limit: usize) -> Self {
        todo!()
    }

    /// Reading counts as using.
    pub fn get(&mut self, key: &K) -> Option<&V> {
        todo!()
    }

    pub fn put(&mut self, key: K, value: V) {
        todo!()
    }

    pub fn len(&self) -> usize {
        todo!()
    }

    pub fn is_empty(&self) -> bool {
        self.values.is_empty()
    }
}
```

**Your task.** Write a cache with a limit. If it's full, the value goes that was not used for the longest time (*least recently used*). It must not search through all of them for that.

**How to check.**

```bash norun
cargo test --test t05
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::collections::{BTreeMap, HashMap};
use std::hash::Hash;

/// Keeps at most `limit` values. If it is full, the one that was not used for the longest time goes.
pub struct Cache<K, V> {
    limit: usize,
    clock: u64,
    values: HashMap<K, (u64, V)>,
    by_age: BTreeMap<u64, K>,
}

impl<K: Hash + Eq + Clone, V> Cache<K, V> {
    pub fn new(limit: usize) -> Self {
        Cache { limit, clock: 0, values: HashMap::new(), by_age: BTreeMap::new() }
    }

    /// Reading counts as using.
    pub fn get(&mut self, key: &K) -> Option<&V> {
        let (used, value) = self.values.get_mut(key)?;
        let key = self.by_age.remove(used)?;
        self.clock += 1;
        *used = self.clock;
        self.by_age.insert(self.clock, key);
        Some(value)
    }

    pub fn put(&mut self, key: K, value: V) {
        if self.limit == 0 {
            return;
        }
        self.clock += 1;
        if let Some((used, _)) = self.values.insert(key.clone(), (self.clock, value)) {
            self.by_age.remove(&used);
        }
        self.by_age.insert(self.clock, key);
        if self.values.len() > self.limit
            && let Some((_, oldest)) = self.by_age.pop_first()
        {
            self.values.remove(&oldest);
        }
    }

    pub fn len(&self) -> usize {
        self.values.len()
    }

    pub fn is_empty(&self) -> bool {
        self.values.is_empty()
    }
}
```

- **Two views of the same things:** the map finds by key, the `BTreeMap` sorts by the number of the last use. Its first entry is always the oldest. All steps are O(log n).
- **`clock`** isn't a time, only a counter. Real clocks could give two equal values.
- **In `get`**, `values` and `by_age` are borrowed separately. This works because they are two fields. With a method in between that takes `&mut self`, the borrow checker would refuse.
- The textbook uses a doubly linked list, O(1). In Rust, you would build it with numbers in a `Vec` instead of pointers. Say so, and explain why you take the simple way first. In real projects: the crate `lru` or `moka`.

**What they look for:** that both structures always stay in step, also when replacing. More in [The borrow checker](/programming/rust/13-borrow-checker/#3-taking-a-field-out-of-a-borrowed-struct).

</details>

## 6. Runs of equal things

**Intermediate** · Iterators, traits, generics

**Goal.** Write an iterator adapter of your own, as lazy as the ones of the standard library.

**Setup.** The file `src/t06.rs`:

```rust norun
/// Groups equal neighbours: a a b a becomes (a, 2) (b, 1) (a, 1).
pub struct Runs<I: Iterator> {
    inner: I, // and whatever else you need
}

impl<I: Iterator<Item: PartialEq>> Iterator for Runs<I> {
    type Item = (I::Item, usize);

    fn next(&mut self) -> Option<Self::Item> {
        todo!()
    }
}

/// Gives every iterator the method `runs`.
pub trait RunsExt: Iterator + Sized {
    fn runs(self) -> Runs<Self>;
}

impl<I: Iterator<Item: PartialEq>> RunsExt for I {
    fn runs(self) -> Runs<Self> {
        Runs { inner: self }
    }
}
```

**Your task.** `"aaba".chars().runs()` should give `('a', 2)`, `('b', 1)`, `('a', 1)`, for every iterator whose elements can be compared.

**How to check.**

```bash norun
cargo test --test t06
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::iter::Peekable;

/// Groups equal neighbours: a a b a becomes (a, 2) (b, 1) (a, 1).
pub struct Runs<I: Iterator> {
    inner: Peekable<I>,
}

impl<I: Iterator<Item: PartialEq>> Iterator for Runs<I> {
    type Item = (I::Item, usize);

    fn next(&mut self) -> Option<Self::Item> {
        let first = self.inner.next()?;
        let mut count = 1;
        while self.inner.next_if(|next| *next == first).is_some() {
            count += 1;
        }
        Some((first, count))
    }
}

/// Gives every iterator the method `runs`.
pub trait RunsExt: Iterator + Sized {
    fn runs(self) -> Runs<Self>;
}

impl<I: Iterator<Item: PartialEq>> RunsExt for I {
    fn runs(self) -> Runs<Self> {
        Runs { inner: self.peekable() }
    }
}
```

- **`Peekable`** allows a look at the next element without taking it. `next_if` takes it only if the condition is right. Without this, you would have to store the first element of the next group yourself.
- **`RunsExt`** is a trait with an implementation for **all** iterators. That is how `itertools` adds its methods. Whoever wants them writes `use`.
- **Nothing is collected**, so it works with an endless input, too. One test checks precisely this.
- `Item: PartialEq` in `Iterator<Item: PartialEq>` is short for a `where` clause.

**What they look for:** that you know why it's lazy, and what `collect` would have destroyed. More in [Your own iterator](/programming/rust/20-iterators/#your-own-iterator).

</details>

## 7. Many hands

**Intermediate** · Threads, `scope`, atomics

**Goal.** Distribute work over threads without copying the data.

**Setup.** The file `src/t07.rs`:

```rust norun
/// Calculates `work` for each element with `threads` threads. The results keep the order.
pub fn parallel_map<T, R, F>(items: &[T], threads: usize, work: F) -> Vec<R>
where
    T: Sync,
    R: Send,
    F: Fn(&T) -> R + Sync,
{
    todo!()
}
```

**Your task.** Write `parallel_map`. It should have the results in the order of the input, use at most `threads` threads, and one slow element should not hold up the others.

**How to check.**

```bash norun
cargo test --test t07
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;
use std::thread;

/// Calculates `work` for each element with `threads` threads. The results keep the order.
pub fn parallel_map<T, R, F>(items: &[T], threads: usize, work: F) -> Vec<R>
where
    T: Sync,
    R: Send,
    F: Fn(&T) -> R + Sync,
{
    let next = AtomicUsize::new(0);
    let (sender, results) = mpsc::channel();
    thread::scope(|scope| {
        for _ in 0..threads.max(1) {
            let sender = sender.clone();
            let (next, work) = (&next, &work);
            scope.spawn(move || {
                loop {
                    let index = next.fetch_add(1, Ordering::Relaxed);
                    let Some(item) = items.get(index) else { break };
                    let _ = sender.send((index, work(item)));
                }
            });
        }
    });
    drop(sender);
    let mut all: Vec<(usize, R)> = results.into_iter().collect();
    all.sort_unstable_by_key(|(index, _)| *index);
    all.into_iter().map(|(_, result)| result).collect()
}
```

- **`thread::scope`** allows the threads to borrow `items` and `work`, because it waits for all of them. No `Arc`, no `'static`.
- **`fetch_add` on `next`** hands out the work piece by piece. If you cut the list into four equal parts beforehand, the thread with the slow elements works alone at the end.
- **`Relaxed`** is enough: only the number itself matters, and it is never given out twice. The results travel through the channel, which takes care of the order.
- **`F: Sync`**, because all threads call the same closure at the same time, and `R: Send`, because the results move over. The compiler asks for both, if you forget them.
- In real life, one line with `rayon`: `items.par_iter().map(work).collect()`.

**What they look for:** the reason for each bound in the signature. More in [Borrowing with a scope](/programming/rust/28-threads-and-channels/#borrowing-with-a-scope).

</details>

## 8. Ask many, but not all at once

**Advanced** · tokio, limits, cancelling

**Goal.** The most frequent async task of all: many questions, one limit, time limits, and clearing up.

**Setup.** The file `src/t08.rs`:

```rust norun
use std::time::Duration;

/// Asks all addresses, at most `at_once` at the same time, each one for at most `patience`.
/// `None` stands for an answer that came too late. The results keep the order.
/// If nobody waits for the result any more, all running questions end.
pub async fn ask_all<F, Fut>(
    addresses: Vec<String>,
    at_once: usize,
    patience: Duration,
    ask: F,
) -> Vec<Option<String>>
where
    F: Fn(String) -> Fut,
    Fut: Future<Output = String> + Send + 'static,
{
    todo!()
}
```

**Your task.** Write `ask_all`. Late answers become `None`, waiting for a free place doesn't count as being late, and if the caller gives up, nothing may go on running.

**How to check.**

```bash norun
cargo test --test t08
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::Semaphore;
use tokio::task::JoinSet;
use tokio::time::timeout;

/// Asks all addresses, at most `at_once` at the same time, each one for at most `patience`.
/// `None` stands for an answer that came too late. The results keep the order.
/// If nobody waits for the result any more, all running questions end.
pub async fn ask_all<F, Fut>(
    addresses: Vec<String>,
    at_once: usize,
    patience: Duration,
    ask: F,
) -> Vec<Option<String>>
where
    F: Fn(String) -> Fut,
    Fut: Future<Output = String> + Send + 'static,
{
    let mut results = vec![None; addresses.len()];
    let places = Arc::new(Semaphore::new(at_once));
    let mut tasks = JoinSet::new();
    for (index, address) in addresses.into_iter().enumerate() {
        let question = ask(address);
        let places = places.clone();
        tasks.spawn(async move {
            let _place = places.acquire_owned().await.expect("nobody closes it");
            (index, timeout(patience, question).await.ok())
        });
    }
    while let Some(done) = tasks.join_next().await {
        let (index, answer) = done.expect("a question has panicked");
        results[index] = answer;
    }
    results
}
```

- **`JoinSet`** aborts all its tasks when it is dropped. With `tokio::spawn` and a list of handles, they would go on running, and one test finds that.
- **The place is taken first, then the clock starts.** If `timeout` is around both, the last ones fail only because they stood in the queue.
- **`_place`** with a name keeps the place until the end of the block. With `let _ = ...` it would be given back at once. A popular trap.
- **The index travels along**, because the answers come in any order.
- A shorter way is `futures::stream::iter(..).buffered(at_once)`, without tasks of its own.

**What they look for:** that you ask what should happen with late ones, and what if the caller gives up. More in [Not all at once](/programming/rust/32-tokio/#not-all-at-once-semaphore).

</details>

## 9. Not so fast

**Intermediate** · Token bucket, time, testing

**Goal.** Limit requests, and stay testable while doing so.

**Setup.** The file `src/t09.rs`:

```rust norun
use std::time::{Duration, Instant};

/// Allows `per_second` requests per second on average, and up to `burst` at once.
pub struct Limiter {
    // your fields
}

impl Limiter {
    /// At the beginning, the bucket is full.
    pub fn new(per_second: u32, burst: u32, now: Instant) -> Self {
        todo!()
    }

    /// `Ok` if the request may pass. Otherwise the time after which it is worth asking again.
    pub fn check(&mut self, now: Instant) -> Result<(), Duration> {
        todo!()
    }
}
```

**Your task.** Write a limiter with a bucket: it's filled steadily, and each request takes a token out. If it's empty, say when it's worth coming back.

**How to check.**

```bash norun
cargo test --test t09
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::time::{Duration, Instant};

/// Allows `per_second` requests per second on average, and up to `burst` at once.
pub struct Limiter {
    per_second: f64,
    burst: f64,
    tokens: f64,
    last: Instant,
}

impl Limiter {
    /// At the beginning, the bucket is full.
    pub fn new(per_second: u32, burst: u32, now: Instant) -> Self {
        let burst = f64::from(burst);
        Limiter { per_second: f64::from(per_second), burst, tokens: burst, last: now }
    }

    /// `Ok` if the request may pass. Otherwise the time after which it is worth asking again.
    pub fn check(&mut self, now: Instant) -> Result<(), Duration> {
        let passed = now.saturating_duration_since(self.last);
        self.last = self.last.max(now);
        self.tokens = (self.tokens + passed.as_secs_f64() * self.per_second).min(self.burst);
        if self.tokens >= 1.0 {
            self.tokens -= 1.0;
            return Ok(());
        }
        Err(Duration::from_secs_f64((1.0 - self.tokens) / self.per_second))
    }
}
```

- **Nobody fills anything:** there is no task in the background. With each question, you calculate how much has been added since last time.
- **The time is a parameter.** So the tests need no `sleep`, and check ten hours in a microsecond.
- **`.min(self.burst)`**: otherwise a quiet night would save up a storm for the morning.
- **`saturating_duration_since`** and `max`: a time that lies before the last one adds nothing, and doesn't turn the clock back.
- The answer with the waiting time fits directly into `Retry-After`.

**What they look for:** no thread, no real clock, and the limit on top. More in [The storm that does not end](/programming/rust/58-large-systems/#the-storm-that-does-not-end).

</details>

## 10. Everybody asks for the same

**Advanced** · async, `OnceCell`, locks

**Goal.** A hundred guests, one question.

**Setup.** The file `src/t10.rs`:

```rust norun
/// Remembers answers. If many ask for the same at once, only one question goes out.
#[derive(Default)]
pub struct Answers {
    // your fields
}

impl Answers {
    /// An error is not remembered: the next one may try again.
    pub async fn get<F, Fut>(&self, key: &str, ask: F) -> Result<String, String>
    where
        F: FnOnce() -> Fut,
        Fut: Future<Output = Result<String, String>>,
    {
        todo!()
    }
}
```

**Your task.** The price comes from a slow service. If a hundred ask for the same at the same moment, only one question should go out. Different keys must not wait for each other, and an error isn't remembered.

**How to check.**

```bash norun
cargo test --test t10
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use tokio::sync::OnceCell;

/// Remembers answers. If many ask for the same at once, only one question goes out.
#[derive(Default)]
pub struct Answers {
    cells: Mutex<HashMap<String, Arc<OnceCell<String>>>>,
}

impl Answers {
    /// An error is not remembered: the next one may try again.
    pub async fn get<F, Fut>(&self, key: &str, ask: F) -> Result<String, String>
    where
        F: FnOnce() -> Fut,
        Fut: Future<Output = Result<String, String>>,
    {
        let cell = {
            let mut cells = self.cells.lock().unwrap();
            cells.entry(key.to_string()).or_default().clone()
        };
        cell.get_or_try_init(ask).await.cloned()
    }
}
```

- **Two levels:** a short lock around the map, only to get the cell. The long waiting takes place in the cell, one per key. The guard is inside a block of its own, so it doesn't live across the `.await`.
- **`tokio::sync::OnceCell`** is a place that is filled once. `get_or_try_init` lets one begin, the others wait. If it fails, the next one may try.
- **If the first one is cancelled**, another one takes over. With a solution of your own with a channel, this is the case that is usually forgotten.
- What is missing here: an expiry time and a limit for the size. Say that. The crate `moka` has both.

**What they look for:** that the lock isn't held during the question. More in [A lock across .await](/programming/rust/32-tokio/#a-lock-across-await).

</details>

## 11. Frames out of a stream

**Advanced** · Bytes, protocols, foreign input

**Goal.** Make messages out of pieces, and don't believe a stranger.

**Setup.** The file `src/t11.rs`:

```rust norun
use bytes::{Bytes, BytesMut};

pub const MAX: usize = 1024;

#[derive(Debug, PartialEq)]
pub struct TooLarge(pub usize);

/// A frame: 4 bytes with the length (big endian), then the content.
/// `Ok(None)`: not complete yet, `input` stays as it is.
/// More than `MAX` bytes of content are refused, before memory is reserved for them.
pub fn frame(input: &mut BytesMut) -> Result<Option<Bytes>, TooLarge> {
    todo!()
}
```

**Your task.** From the network come bytes in any pieces. Write `frame`, which gives the next complete message, or says that something is still missing.

**How to check.**

```bash norun
cargo test --test t11
```

<details>
<summary>Show the solution</summary>

```rust norun
use bytes::{Buf, Bytes, BytesMut};

pub const MAX: usize = 1024;

#[derive(Debug, PartialEq)]
pub struct TooLarge(pub usize);

/// A frame: 4 bytes with the length (big endian), then the content.
/// `Ok(None)`: not complete yet, `input` stays as it is.
/// More than `MAX` bytes of content are refused, before memory is reserved for them.
pub fn frame(input: &mut BytesMut) -> Result<Option<Bytes>, TooLarge> {
    let Some(head) = input.first_chunk::<4>() else { return Ok(None) };
    let length = u32::from_be_bytes(*head) as usize;
    if length > MAX {
        return Err(TooLarge(length));
    }
    if input.len() < 4 + length {
        input.reserve(4 + length - input.len());
        return Ok(None);
    }
    input.advance(4);
    Ok(Some(input.split_to(length).freeze()))
}
```

- **Check the length before you reserve.** Otherwise four bytes from a stranger are enough to take four gigabytes of memory.
- **`Ok(None)` changes nothing in the input**, so the function can simply be called again with more bytes.
- **`split_to(..).freeze()`** hands out the content without copying it: `Bytes` is a view with a counter.
- **The test** cuts the same text into pieces of every size. That finds nearly all mistakes of this kind.
- This is precisely the job of `Decoder` in `tokio-util`.

**What they look for:** that you think of an attacker without being asked. More in [A stream has no messages](/programming/rust/54-database-server/#a-stream-has-no-messages).

</details>

## 12. The kitchen that never closes

**Advanced** · Finding faults, channels, tasks

**Goal.** Find two faults in foreign async code, one that panics and one that hangs.

**Setup.** The file `src/t12.rs`:

```rust norun
use tokio::sync::{mpsc, oneshot};
use tokio::task::JoinHandle;

pub struct Job {
    pub number: u32,
    pub done: oneshot::Sender<u32>,
}

/// A kitchen with one cook. The queue has 10 places.
pub struct Kitchen {
    jobs: mpsc::Sender<Job>,
    cook: JoinHandle<u32>,
}

impl Kitchen {
    pub fn open() -> Self {
        let (jobs, mut queue) = mpsc::channel::<Job>(10);
        let cook = tokio::spawn(async move {
            let mut cooked = 0;
            while let Some(job) = queue.recv().await {
                job.done.send(job.number * 2).unwrap();
                cooked += 1;
            }
            cooked
        });
        Kitchen { jobs, cook }
    }

    /// `None` if the kitchen is closed.
    pub async fn order(&self, number: u32) -> Option<u32> {
        let (done, answer) = oneshot::channel();
        self.jobs.send(Job { number, done }).await.ok()?;
        answer.await.ok()
    }

    /// Only hands it in, and doesn't wait for it.
    pub async fn hand_in(&self, number: u32) {
        let (done, _) = oneshot::channel();
        let _ = self.jobs.send(Job { number, done }).await;
    }

    /// Accepts nothing more, finishes everything in the queue, and says how many there were in total.
    pub async fn close(self) -> u32 {
        self.cook.await.expect("the cook has panicked")
    }
}
```

**Your task.** Two complaints have come in: "As soon as one guest leaves, nobody gets anything any more", and "When closing, the program hangs". Find both causes, and repair them.

**How to check.**

```bash norun
cargo test --test t12
```

<details>
<summary>Show the solution</summary>

```rust norun
use tokio::sync::{mpsc, oneshot};
use tokio::task::JoinHandle;

pub struct Job {
    pub number: u32,
    pub done: oneshot::Sender<u32>,
}

/// A kitchen with one cook. The queue has 10 places.
pub struct Kitchen {
    jobs: mpsc::Sender<Job>,
    cook: JoinHandle<u32>,
}

impl Kitchen {
    pub fn open() -> Self {
        let (jobs, mut queue) = mpsc::channel::<Job>(10);
        let cook = tokio::spawn(async move {
            let mut cooked = 0;
            while let Some(job) = queue.recv().await {
                // The guest may have gone. The others are still waiting.
                let _ = job.done.send(job.number * 2);
                cooked += 1;
            }
            cooked
        });
        Kitchen { jobs, cook }
    }

    /// `None` if the kitchen is closed.
    pub async fn order(&self, number: u32) -> Option<u32> {
        let (done, answer) = oneshot::channel();
        self.jobs.send(Job { number, done }).await.ok()?;
        answer.await.ok()
    }

    /// Only hands it in, and doesn't wait for it.
    pub async fn hand_in(&self, number: u32) {
        let (done, _) = oneshot::channel();
        let _ = self.jobs.send(Job { number, done }).await;
    }

    /// Accepts nothing more, finishes everything in the queue, and says how many there were in total.
    pub async fn close(self) -> u32 {
        drop(self.jobs);
        self.cook.await.expect("the cook has panicked")
    }
}
```

- **The panic:** `send` on a `oneshot` fails if the receiver has gone. That's not an error of the kitchen, only a guest who didn't want to wait. With `unwrap`, it kills the cook, and all others then get `None`.
- **The hanging:** `recv()` gives `None` only when **all** senders are gone. In `close`, `self.jobs` was still alive while waiting, because fields that weren't used are only cleared away at the end of the function. So `drop(self.jobs)` first.
- **How do you find it?** Ask at each `.await`: "Who has to do something so that this one ends?" In `close`, the answer is: "I myself, but only afterwards."

**What they look for:** that you explain the cause before you change something. More in [The end of a channel](/programming/rust/28-threads-and-channels/#several-senders-and-the-end-of-a-channel).

</details>

## 13. After the power cut

**Advanced** · Files, checksums, recovery

**Goal.** Read a log so that no half entry is taken for a whole one.

**Setup.** The file `src/t13.rs`:

```rust norun
/// One entry of the log: length (4 bytes), checksum (4 bytes), content. All little endian.
pub fn entry(content: &[u8]) -> Vec<u8> {
    let sum = crc32fast::hash(content);
    todo!()
}

/// Reads a log after a power cut. Gives all whole entries from the front,
/// and the position up to which the file is good. Everything behind it gets cut off.
pub fn recover(log: &[u8]) -> (Vec<&[u8]>, usize) {
    todo!()
}
```

**Your task.** Write `entry`, which packs an entry, and `recover`, which gives back everything good from the front, and the position up to which the file is all right.

**How to check.**

```bash norun
cargo test --test t13
```

<details>
<summary>Show the solution</summary>

```rust norun
/// One entry of the log: length (4 bytes), checksum (4 bytes), content. All little endian.
pub fn entry(content: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(8 + content.len());
    out.extend_from_slice(&(content.len() as u32).to_le_bytes());
    out.extend_from_slice(&crc32fast::hash(content).to_le_bytes());
    out.extend_from_slice(content);
    out
}

/// Reads a log after a power cut. Gives all whole entries from the front,
/// and the position up to which the file is good. Everything behind it gets cut off.
pub fn recover(log: &[u8]) -> (Vec<&[u8]>, usize) {
    let mut entries = Vec::new();
    let mut rest = log;
    while let Some((content, behind)) = one(rest) {
        entries.push(content);
        rest = behind;
    }
    (entries, log.len() - rest.len())
}

fn one(log: &[u8]) -> Option<(&[u8], &[u8])> {
    let (length, log) = log.split_first_chunk::<4>()?;
    let (sum, log) = log.split_first_chunk::<4>()?;
    let (content, rest) = log.split_at_checked(u32::from_le_bytes(*length) as usize)?;
    // Eight zeros would be a valid empty entry. A file often ends with zeros after a power cut.
    let good = !content.is_empty() && crc32fast::hash(content) == u32::from_le_bytes(*sum);
    good.then_some((content, rest))
}
```

- **`split_first_chunk::<4>()`** gives an array and the rest, or `None`. So no index can go wrong, and the function `one` consists only of question marks.
- **`split_at_checked`** is `None` if the length points beyond the end: a half entry, or a broken length.
- **The zeros:** length 0 with checksum 0 is mathematically right, because the checksum of nothing is 0. After a power cut, files often end with zeros. So empty entries are refused. That's what the third test is about.
- **Stop at the first damaged one**, even if good ones seem to follow: their order is no longer certain.
- The position is needed to cut the file there. Otherwise the next entries would be behind the rubbish, and lost.

**What they look for:** that you know what the checksum does **not** cover here: the length. A broken length is mostly noticed by the content that no longer fits. More in [A frame that proves itself](/programming/rust/53-storage-engine/#a-frame-that-proves-itself).

</details>

## 14. Two at once

**Advanced** · `unsafe`, soundness

**Goal.** A small safe function around unsafe code, with a reason for each promise.

**Setup.** The file `src/t14.rs`:

```rust norun
/// Two elements at once, both for changing. `None` if they are the same or don't exist.
pub fn pair_mut<T>(items: &mut [T], a: usize, b: usize) -> Option<(&mut T, &mut T)> {
    todo!()
}
```

**Your task.** Write `pair_mut`, with raw pointers. No call, however foolish, may lead to undefined behaviour.

**How to check.**

```bash norun
cargo test --test t14
```

<details>
<summary>Show the solution</summary>

```rust norun
/// Two elements at once, both for changing. `None` if they are the same or don't exist.
pub fn pair_mut<T>(items: &mut [T], a: usize, b: usize) -> Option<(&mut T, &mut T)> {
    if a == b || a >= items.len() || b >= items.len() {
        return None;
    }
    let start = items.as_mut_ptr();
    // SAFETY: Both positions are inside the slice, and they are different, so the two
    // references never point at the same element. `items` stays borrowed for as long as they live.
    unsafe { Some((&mut *start.add(a), &mut *start.add(b))) }
}
```

- **Why the compiler refuses the direct way:** `(&mut items[a], &mut items[b])` borrows the whole list twice. It does not know that `a` and `b` are different.
- **The three checks** are what makes the promise true. If `a == b` were missing, there would be two `&mut` to the same element, and that is undefined behaviour, even if nobody writes.
- **`// SAFETY:`** says why it is right, not what the line does.
- **The lifetimes** come from the signature: both references keep `items` borrowed.
- **Check it with `cargo +nightly miri test --test t14`**.
- And then say: "In real code, I would take `items.get_disjoint_mut([a, b])` from the standard library." This is the best sentence in this task.

**What they look for:** that you'd rather avoid `unsafe`, but can reason about it. More in [A safe shell](/programming/rust/44-unsafe-rust/#a-safe-shell-split-a-list-in-two).

</details>

## 15. A hundred times faster

**Intermediate** · Performance, measuring

**Goal.** Read a slow function, name the causes, and remove them.

**Setup.** The file `src/t15.rs`:

```rust norun
/// For each drink that was ordered: how many different guests have ordered it.
/// Sorted by the name of the drink. An order is (guest, drink).
pub fn guests_per_drink(orders: &[(u32, String)]) -> Vec<(String, usize)> {
    let mut result: Vec<(String, Vec<u32>)> = Vec::new();
    for (guest, drink) in orders.to_vec() {
        match result.iter_mut().find(|(name, _)| *name == drink) {
            Some((_, guests)) => {
                if !guests.contains(&guest) {
                    guests.push(guest);
                }
            }
            None => result.push((drink, vec![guest])),
        }
    }
    result.sort();
    result.into_iter().map(|(drink, guests)| (drink, guests.len())).collect()
}
```

**Your task.** The function is correct, but with 200,000 orders it takes seconds. Make it fast. The result must stay the same.

**How to check.**

```bash norun
cargo test --test t15
```

<details>
<summary>Show the solution</summary>

```rust norun
use std::collections::HashMap;

/// For each drink that was ordered: how many different guests have ordered it.
/// Sorted by the name of the drink. An order is (guest, drink).
pub fn guests_per_drink(orders: &[(u32, String)]) -> Vec<(String, usize)> {
    let mut guests: HashMap<&str, Vec<u32>> = HashMap::new();
    for (guest, drink) in orders {
        guests.entry(drink).or_default().push(*guest);
    }
    let mut result: Vec<(String, usize)> = guests
        .into_iter()
        .map(|(drink, mut ids)| {
            ids.sort_unstable();
            ids.dedup();
            (drink.to_string(), ids.len())
        })
        .collect();
    result.sort_unstable();
    result
}
```

- **`guests.contains`** walks through the whole list for each order: 200,000 times up to 10,000 comparisons. That's nearly all of the time, O(n²).
- **`orders.to_vec()`** copies 200,000 texts, only to read them. Here `&str` as the key is enough. New texts are made only for the result.
- **Collect first, then `sort` and `dedup`** at the end is often faster than a `HashSet` per drink: the numbers lie side by side in memory. A `HashSet` would be right as well.
- In our measurement without `--release`: 6.0 seconds before, 0.18 after. So it isn't quite a hundred times, but the gap grows with each additional order.

**What they look for:** that you measure before and after, and look for the cause in the algorithm first, not in the small things. More in [Three rules](/programming/rust/43-performance/#three-rules).

</details>

## After the tasks

If you can do ten of these fifteen without looking, in 30 minutes each, you are well prepared. Come back to the others after some days, with an empty file.

And the tasks without code? "Design a job system." "How would you build a cache for forty cafés?" For those, you have the last stage of the course. Take a sheet of paper, and answer in this order: what must it be able to do, how much of it per second, what may get lost, what happens when a part fails. Then draw. The [load balancer](/programming/rust/52-load-balancer/), the [storage engine](/programming/rust/53-storage-engine/), the [job system](/programming/rust/56-job-system/) and [Large systems](/programming/rust/58-large-systems/) are precisely such answers.

For more tasks about algorithms, there's [a course of its own](/programming/dsa/).

```next
win You have solved real interview tasks, with a test at your back, and you can say why your solution is right.
hook "Thank you", says the friendly face at the door. "One more thing. That notebook you've been holding on to all the time, what is in it?" Lena laughs. "Oh, that. That's only my cheat sheet."
/programming/rust/99-cheat-sheet/ | Cheat sheet
```
