---
title: Performance
description: Making programs quick, with measurements instead of guesses. Benchmarks, profiles and flame graphs, what the memory has to do with it, avoiding copies and allocations, and using several cores.
sidebar:
  label: Performance
  order: 43
---

*Tested with Rust 1.100.1 (edition 2024) on Ubuntu 24.04, x86-64, 4 virtual cores. Time: about 110 minutes with the lab.*

```story
New Year is coming, and with it the evaluation of the year: all sales of all branches. Three million lines, and Lena's program needs half a second for them. "Good enough", says Lena.
"I'll make it ten times quicker", says Zoë. "And I don't even want to know what it calculates."
"Without knowing it?" "I only ask it two questions: how often do you fetch something from the cellar? And how often do you buy a new cup, although there is one standing in front of you?"
An hour later, Lena owes her a hot chocolate. With cream.
```

```guess
? You add up a table with 4,000 times 4,000 numbers. Once row by row, once column by column. The same numbers, the same number of additions. What does the clock say?
- Both take equally long
- Column by column is a little slower, perhaps 10 percent
+ Column by column is several times slower
! The processor never fetches one number, but always 64 bytes at once. Row by row, it gets 16 numbers with one trip. Column by column, it makes a trip for each one. You will measure it below.
```

## The basics first

### Three rules

1. **First correct, then clear, then quick.** Most code runs so rarely that its speed does not matter.
2. **Measure before you change something.** Nearly everybody guesses the wrong place. Also the experts. They have simply stopped believing their guesses.
3. **Measure afterwards.** If it is not quicker, take the change back.

### The simplest measurement

```bash
cargo new speed -q
cd speed
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
```

```rust title="src/main.rs"
use std::hint::black_box;
use std::time::Instant;

/// Runs something 5 times and gives the quickest time in milliseconds.
fn best<T>(name: &str, mut work: impl FnMut() -> T) {
    let mut best = f64::INFINITY;
    for _ in 0..5 {
        let start = Instant::now();
        black_box(work());
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    println!("{name:<28}{best:>8.2} ms");
}

fn main() {
    let numbers: Vec<u64> = (0..5_000_000).collect();
    best("sum", || black_box(&numbers).iter().sum::<u64>());
    best("sum, nobody wants it", || {
        numbers.iter().sum::<u64>();
    });
}
```

```bash
cargo run -q
echo "---"
cargo run -q --release
```

```text title="Example run"
sum                            21.38 ms
sum, nobody wants it           21.16 ms
---
sum                             1.42 ms
sum, nobody wants it            0.00 ms
```

Two traps at once:

- **Debug builds** say nothing about speed. Always `--release`.
- **The compiler throws away what nobody needs.** The second sum is never calculated in the release build. `black_box` is a box that the compiler can't look into. It has to assume that the value is used.

Why the **quickest** of five, and not the average? Disturbances (another program, a cold memory) can only make it slower, never quicker. So the best one is nearest to the truth.

:::tip[First visit?]
Learn "The cellar" and "New cups". These two ideas explain most differences. A profile you need as soon as a program of your own is too slow for you.
:::

## Why this matters

For seven years, millions of people waited up to six minutes until the game *GTA Online* had loaded. In 2021, a player with the name t0st had enough. They looked with a profiler, although they did not have the source code, and found two places. A list of goods of 10 MB was read with a function that measured the length of the **whole** rest of the text for each single number. And each new entry was compared with all entries so far. Their repair cut the loading time by 70 percent. The company took it over, and paid them 10,000 dollars.

In all these years, "loading simply takes a while" had been a good enough explanation. Nobody had looked.

## Objectives

After this page you can:

- measure without fooling yourself
- read a profile and a flame graph
- explain what the cache is, and arrange data accordingly
- find and avoid unnecessary allocations and copies
- write a benchmark that also warns you next year
- decide when several cores are worth it

## Prerequisites

- [Stack and heap](/programming/rust/07-stack-and-heap/), [Iterators](/programming/rust/20-iterators/), [Collections](/programming/rust/16-collections/)
- [Building and releasing](/programming/rust/42-building-and-releasing/), for the profiles

## Mental model

```scene
title How far away is the milk?
c gear 0,0.8 "Core" "calculates"
a box 30,0.8 "L1" ""
b box 55,0.8 "L2, L3" ""
m disk 80,0.8 "Memory" ""
s cloud 100,0.8 "SSD" "network"
c -- a
a -- b
b -- m
m -- s
step L1 is the shelf right beside the machine. One movement of the hand: about 1 nanosecond. But only 32 to 48 KB fit on it. | a>c "1 ns" green | a
step L2 and L3 are the cupboard in the kitchen: 4 to 40 nanoseconds. | b>a>c "4 to 40 ns" blue | b
step The main memory is the cellar: about 100 nanoseconds. In this time, the core could have done several hundred additions. | m>b>a>c "100 ns" orange | m
step An SSD is the shop in the next town: 100,000 nanoseconds. The network is even further away. | s>m "100,000 ns" red | s
step From the cellar, one never brings a single bottle, but always a crate: 64 bytes, a cache line. The question is only whether you need the other bottles. | m>c "64 bytes" green | c
```

## In depth

### The cellar: arrange the data

```rust title="src/main.rs"
use std::hint::black_box;
use std::time::Instant;

fn best<T>(name: &str, mut work: impl FnMut() -> T) {
    let mut best = f64::INFINITY;
    for _ in 0..5 {
        let start = Instant::now();
        black_box(work());
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    println!("{name:<28}{best:>8.2} ms");
}

const N: usize = 4_000;

struct Sale {
    cents: u32,
    _receipt: [u8; 124],
}

fn main() {
    let table = vec![1.0_f32; N * N];
    best("row by row", || {
        let (table, mut sum) = (black_box(&table), 0.0);
        for row in 0..N {
            for column in 0..N {
                sum += table[row * N + column];
            }
        }
        sum
    });
    best("column by column", || {
        let (table, mut sum) = (black_box(&table), 0.0);
        for column in 0..N {
            for row in 0..N {
                sum += table[row * N + column];
            }
        }
        sum
    });

    let sales: Vec<Sale> = (0..1_000_000).map(|cents| Sale { cents, _receipt: [0; 124] }).collect();
    let cents: Vec<u32> = sales.iter().map(|s| s.cents).collect();
    best("large structs", || sales.iter().map(|s| u64::from(s.cents)).sum::<u64>());
    best("only the numbers", || cents.iter().map(|&c| u64::from(c)).sum::<u64>());
}
```

```bash
cargo run -q --release
```

```text title="Example run"
row by row                     14.27 ms
column by column              106.93 ms
large structs                   7.55 ms
only the numbers                0.19 ms
```

```fact
The table contains decimal numbers (`f32`) for a reason. With whole numbers, both versions were equally quick in our first attempt! The compiler had noticed that the order does not matter for whole numbers, and had swapped the two loops by itself. With decimal numbers, a different order gives a slightly different rounding, so it must not do that.
```

```boxes
title What one trip to the memory brings (64 bytes)
row Large structs, 128 bytes each
seg cents | 4 bytes that we need | green | 2
seg receipt | 60 bytes for nothing | red | 9
row Only the numbers
seg 1 | | green | 1
seg 2 | | green | 1
seg 3 | | green | 1
seg 4 | | green | 1
seg 5 to 16 | 16 numbers with one trip | green | 6
```

What follows from it:

- **`Vec` is the best friend of the processor.** Everything lies in a row. It even notices the pattern and fetches the next lines in advance. A linked list jumps through the cellar, and each step is a trip.
- **Take rarely used things out of large structs** if you walk over many of them, or keep the columns separately ("struct of arrays"). Databases for evaluations work exactly like this.
- **Make types small:** `u32` instead of `u64` if it is enough. `Option<Box<T>>` instead of a rare large field.

Rust itself arranges the fields of a struct so that few gaps arise. In C, you must do this yourself. With `size_of::<T>()`, you can look:

```rust title="src/main.rs"
#![allow(dead_code)] // we only look at the sizes

use std::mem::size_of;

#[repr(C)]
struct LikeC {
    a: u8,
    b: u64,
    c: u8,
}

struct InRust {
    a: u8,
    b: u64,
    c: u8,
}

enum Event {
    Paid(u32),
    Photo([u8; 1000]),
}

enum BetterEvent {
    Paid(u32),
    Photo(Box<[u8; 1000]>),
}

fn main() {
    println!("in the order of C: {}, arranged by Rust: {}", size_of::<LikeC>(), size_of::<InRust>());
    println!("event {}, with Box {}", size_of::<Event>(), size_of::<BetterEvent>());
    println!("Option<Box<u8>>: {}", size_of::<Option<Box<u8>>>());
}
```

```bash
cargo run -q
```

```text
in the order of C: 24, arranged by Rust: 16
event 1004, with Box 16
Option<Box<u8>>: 8
```

An enum is as large as its largest variant. A `Vec` with a million events needs a gigabyte in the first case, even if there is not a single photo in it. Clippy warns about this (`large_enum_variant`).

### New cups: allocations

Each `String`, each `Vec`, each `Box`, each `clone()` of these fetches memory from the heap. That is 20 to 100 nanoseconds, plus giving it back. You can count it, with an allocator of your own that passes everything on:

```rust title="src/main.rs"
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::time::Instant;

struct Counting;
static COUNT: AtomicU64 = AtomicU64::new(0);

// SAFETY: everything is passed on unchanged to the allocator of the system.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        COUNT.fetch_add(1, Relaxed);
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, pointer: *mut u8, layout: Layout) {
        unsafe { System.dealloc(pointer, layout) }
    }
}

#[global_allocator]
static ALLOCATOR: Counting = Counting;

fn count<T>(name: &str, work: impl FnOnce() -> T) {
    let (before, start) = (COUNT.load(Relaxed), Instant::now());
    let result = work();
    let time = start.elapsed().as_secs_f64() * 1000.0;
    println!("{name:<26}{:>8} allocations {time:>7.1} ms", COUNT.load(Relaxed) - before);
    drop(result);
}

fn main() {
    let lines: Vec<String> = (0..200_000).map(|n| format!("branch{};{}", n % 40, n)).collect();

    count("collect every part", || {
        let parts: Vec<Vec<String>> = lines.iter().map(|l| l.split(';').map(String::from).collect()).collect();
        parts.iter().map(|p| p[1].parse::<u64>().unwrap()).sum::<u64>()
    });
    count("only look at the part", || {
        lines.iter().map(|l| l.split_once(';').unwrap().1.parse::<u64>().unwrap()).sum::<u64>()
    });
    count("Vec that grows", || {
        let mut v = Vec::new();
        for n in 0..200_000 {
            v.push(n);
        }
        v
    });
    count("Vec with capacity", || {
        let mut v = Vec::with_capacity(200_000);
        for n in 0..200_000 {
            v.push(n);
        }
        v
    });
}
```

```bash
cargo run -q --release
```

```text title="Example run"
collect every part          600001 allocations    30.4 ms
only look at the part            0 allocations     2.3 ms
Vec that grows                  17 allocations    13.4 ms
Vec with capacity                1 allocations     0.2 ms
```

(What `unsafe` means here is explained on the next page. Until then: a promise to the compiler, with the reason written above it.)

The usual places:

| Instead of | Better |
| --- | --- |
| `fn f(name: String)` that only reads | `fn f(name: &str)` |
| `.collect::<Vec<_>>()` in the middle of a chain | Go on with the iterator |
| `format!` in a loop, for a comparison | Compare the parts |
| A new `String` in each round | One buffer outside, `clear()` in each round |
| `map.get(&key.to_string())` | `map.get(key)`, works with `&str` |
| `clone()` because of the borrow checker | Look at it again, see [Working with the borrow checker](/programming/rust/13-borrow-checker/) |

But stay calm: **one** `clone` at the start of the program costs 50 nanoseconds. Nobody will ever notice it. Only what runs a million times counts.

### Where does the time go? The profile

A profiler interrupts the program a thousand times per second, and notes in which function it is at this moment. What is noted often takes long. On Linux, this is done by `perf` (`sudo apt install linux-tools-generic`). `rustfilt` makes the names readable again that the compiler has packed (`cargo install rustfilt`):

```bash
cat >> Cargo.toml << 'END'

[profile.release]
debug = "line-tables-only"
END
```

```rust title="src/main.rs"
use std::collections::HashMap;

/// Looks harmless, and is not: `contains` searches through the whole list each time.
#[inline(never)]
fn known_guests(visits: &[u32]) -> Vec<u32> {
    let mut known = Vec::new();
    for guest in visits {
        if !known.contains(guest) {
            known.push(*guest);
        }
    }
    known
}

#[inline(never)]
fn count_visits(visits: &[u32]) -> HashMap<u32, u32> {
    let mut counts = HashMap::new();
    for guest in visits {
        *counts.entry(*guest).or_default() += 1;
    }
    counts
}

fn main() {
    let visits: Vec<u32> = (0..60_000_u32).map(|n| n.wrapping_mul(2_654_435_761) % 40_000).collect();
    println!("{} guests, {} counted", known_guests(&visits).len(), count_visits(&visits).len());
}
```

```bash
cargo build -q --release
perf record -q -F 999 -g -o perf.data ./target/release/speed 2> /dev/null
perf report -i perf.data --stdio --no-children -g none --percent-limit 2 2> /dev/null | rustfilt | grep -v '^#' | grep -v '^$'
```

```text title="Example run"
39409 guests, 39409 counted
    97.06%  speed    speed                 [.] speed::known_guests
```

- `-F 999`: 999 samples per second. `-g`: also note who has called whom.
- `[profile.release] debug = ...` gives the names and lines to the profile. The program is just as quick.
- `#[inline(never)]` is only here so that both functions stay visible. Otherwise the compiler builds small ones into `main`.

More than nine tenths of the time are in `known_guests`. Nobody would have to think about `count_visits` any more. The repair is a `HashSet`: instead of up to 40,000 comparisons per guest, a single look. It is GTA's mistake.

A **flame graph** shows the same as a picture. `cargo install flamegraph`, then `cargo flamegraph`. (On a Mac, or if you like it more comfortable: `samply record ./target/release/speed`.)

```boxes
title How to read a flame graph
row
seg main | everything is in here | gray | 10
row
seg known_guests | wide means: much time | red | 8.8
seg count | narrow | green | 1.2
row
seg contains | called by known_guests | orange | 9.2
seg | | gray | 0.8
```

The **width** is the share of time. From bottom to top it is "calls". The order from left to right means nothing. Look for wide plateaus.

A profile sees only what **calculates**. If your program is waiting (disk, network, locks), nothing is there to see. For that, you need spans, from [Logs, metrics and traces](/programming/rust/40-observability/#where-does-the-time-go).

### Benchmarks that stay

For a function that must stay quick, take `criterion`. It measures many times, calculates the spread, and compares with the last time:

```bash
mkdir -p benches
cargo add --dev criterion -q
cat >> Cargo.toml << 'END'

[[bench]]
name = "guests"
harness = false
END
cat > benches/guests.rs << 'END'
use criterion::{Criterion, criterion_group, criterion_main};
use std::collections::HashSet;
use std::hint::black_box;

fn with_list(visits: &[u32]) -> usize {
    let mut known = Vec::new();
    for guest in visits {
        if !known.contains(guest) {
            known.push(*guest);
        }
    }
    known.len()
}

fn with_set(visits: &[u32]) -> usize {
    visits.iter().collect::<HashSet<_>>().len()
}

fn bench(c: &mut Criterion) {
    for size in [10, 1_000] {
        let visits: Vec<u32> = (0..size).collect();
        c.bench_function(&format!("list {size}"), |b| b.iter(|| with_list(black_box(&visits))));
        c.bench_function(&format!("set {size}"), |b| b.iter(|| with_set(black_box(&visits))));
    }
}

criterion_group!(benches, bench);
criterion_main!(benches);
END
cargo bench -q --bench guests -- --warm-up-time 0.5 --measurement-time 1 2> /dev/null | grep -A1 -E '^(list|set)' | grep time
```

```text title="Example run"
list 10                 time:   [107.54 ns 110.97 ns 115.28 ns]
set 10                  time:   [160.80 ns 161.91 ns 163.61 ns]
list 1000               time:   [42.312 µs 44.194 µs 46.352 µs]
set 1000                time:   [14.148 µs 14.329 µs 14.549 µs]
```

`harness = false` means: no test frame from Rust, criterion brings its own. The three numbers are the lower limit, the best estimate, the upper limit.

And look at the first two lines: with **10** entries, the "bad" list is quicker! For few things, a `Vec` that one simply walks through is hard to beat. So always measure with the sizes that really occur.

In CI, measuring times is unreliable, since other programs run on the same machine. There, count instructions instead of time: `iai-callgrind`.

### What the compiler does by itself, and what it can't

"Use iterators, because indexes are slow" is an old piece of advice. Is it still true? And there is a second question: three sums over the same amount of data. Do they take equally long?

```rust title="src/main.rs"
use std::hint::black_box;
use std::time::Instant;

fn best<T>(name: &str, mut work: impl FnMut() -> T) {
    let mut best = f64::INFINITY;
    for _ in 0..9 {
        let start = Instant::now();
        for _ in 0..10_000 {
            black_box(work());
        }
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    println!("{name:<28}{best:>8.2} ms");
}

fn with_index(a: &[u32], b: &[u32]) -> u32 {
    let mut sum = 0_u32;
    for i in 0..a.len() {
        sum = sum.wrapping_add(a[i].wrapping_mul(b[i]));
    }
    sum
}

fn with_zip(a: &[u32], b: &[u32]) -> u32 {
    a.iter().zip(b).fold(0, |sum, (x, y)| sum.wrapping_add(x.wrapping_mul(*y)))
}

/// Eight running sums, one for each lane. At the end, they are added up.
fn in_lanes(numbers: &[f32]) -> f32 {
    let mut lanes = [0.0_f32; 8];
    let (chunks, rest) = numbers.as_chunks::<8>();
    for chunk in chunks {
        for (lane, number) in lanes.iter_mut().zip(chunk) {
            *lane += number;
        }
    }
    lanes.iter().sum::<f32>() + rest.iter().sum::<f32>()
}

fn main() {
    let (a, b) = (vec![3_u32; 4_000], vec![5_u32; 4_000]);
    best("with index", || with_index(black_box(&a), black_box(&b)));
    best("with zip", || with_zip(black_box(&a), black_box(&b)));

    let decimal = vec![1.5_f32; 4_000];
    best("sum of u32", || black_box(&a).iter().sum::<u32>());
    best("sum of f32", || black_box(&decimal).iter().sum::<f32>());
    best("sum of f32, 8 lanes", || in_lanes(black_box(&decimal)));
}
```

```bash
cargo run -q --release
```

```text title="Example run"
with index                      9.61 ms
with zip                        9.62 ms
sum of u32                      2.37 ms
sum of f32                     27.61 ms
sum of f32, 8 lanes             3.42 ms
```

- **Index or iterator: the same.** The compiler has recognised that `i` never runs over the edge, or checks it only once at the beginning. The old advice has expired, at least for this simple case. Take iterators because they are easier to read and can't run over the edge, not because of the speed. And distrust old speed tricks, also the ones on this page: measure.
- **Whole numbers are added several at once** (*SIMD*: one instruction, many numbers). The compiler does that by itself.
- **With decimal numbers, it must not.** `(a + b) + c` and `a + (b + c)` differ in the last digit. So it adds them strictly one after the other. If the last digit does not matter to you, you must say so: with eight sums side by side, it is allowed again.

The website [godbolt.org](https://godbolt.org) shows the machine code for each function.

Further screws, in this order: a quicker hash function when keys are not from strangers (`rustc-hash`, `foldhash`), LTO (see the page before), `target-cpu=native` if the program runs only on this one machine. And only at the very end, `unsafe`. It is hardly ever worth it.

### Several cores

If the work can be divided, `rayon` is the shortest way: `iter()` becomes `par_iter()`.

```bash
cargo add rayon -q
```

```rust title="src/main.rs"
use rayon::prelude::*;
use std::time::Instant;

fn is_prime(n: u32) -> bool {
    n > 1 && (2..).take_while(|d| d * d <= n).all(|d| n % d != 0)
}

fn main() {
    let start = Instant::now();
    let one = (0..3_000_000).filter(|&n| is_prime(n)).count();
    let single = start.elapsed();

    let start = Instant::now();
    let many = (0..3_000_000_u32).into_par_iter().filter(|&n| is_prime(n)).count();
    let parallel = start.elapsed();

    assert_eq!(one, many);
    println!("{one} primes, one core {} ms, four cores {} ms", single.as_millis(), parallel.as_millis());
}
```

```bash
cargo run -q --release
```

```text title="Example run"
216816 primes, one core 713 ms, four cores 179 ms
```

Two limits: small pieces of work (below about 10 microseconds) are eaten up by the distribution. And if all cores fetch from the cellar, the stairs become the bottleneck: a simple sum over a large list hardly becomes quicker with 8 cores. Avoiding trips to the cellar is worth more than running down with eight people.

Never use `rayon` directly inside an async handler. That is blocking work, see [Tokio](/programming/rust/32-tokio/#never-block-the-waiter).

## Worked example

Now to the bet. A file with 3 million sales, one per line: `BRANCH;CENTS`. Lena's program:

```rust title="src/main.rs"
use std::collections::HashMap;
use std::time::Instant;

fn make_file() -> std::io::Result<()> {
    let names = ["harbour", "station", "market", "airport", "old-mill"];
    let text: String = (0..3_000_000_usize).map(|n| format!("{};{}\n", names[n * 7 % 5], 200 + n % 700)).collect();
    std::fs::write("sales.txt", text)
}

fn lena() -> Vec<(String, u64)> {
    let text = std::fs::read_to_string("sales.txt").unwrap();
    let lines: Vec<String> = text.lines().map(String::from).collect();
    let mut sums: HashMap<String, u64> = HashMap::new();
    for line in &lines {
        let parts: Vec<&str> = line.split(';').collect();
        *sums.entry(parts[0].to_string()).or_insert(0) += parts[1].parse::<u64>().unwrap();
    }
    let mut sums: Vec<_> = sums.into_iter().collect();
    sums.sort();
    sums
}

/// No copies: the lines are windows into the text, the names too.
fn zoe() -> Vec<(String, u64)> {
    let text = std::fs::read("sales.txt").unwrap();
    sum_up(&text).into_iter().map(|(name, sum)| (String::from_utf8_lossy(name).into_owned(), sum)).collect()
}

fn sum_up(text: &[u8]) -> Vec<(&[u8], u64)> {
    let mut sums: Vec<(&[u8], u64)> = Vec::new();
    let mut rest = text;
    while let Some(middle) = rest.iter().position(|&b| b == b';') {
        let name = &rest[..middle];
        let mut cents = 0;
        let mut end = middle + 1;
        while rest[end] != b'\n' {
            cents = cents * 10 + u64::from(rest[end] - b'0');
            end += 1;
        }
        // Five branches: walking through a short list beats every hash map.
        match sums.iter_mut().find(|(n, _)| *n == name) {
            Some((_, sum)) => *sum += cents,
            None => sums.push((name, cents)),
        }
        rest = &rest[end + 1..];
    }
    sums.sort();
    sums
}

/// The same, with four pieces that are cut at line ends.
fn zoe_with_four_cores() -> Vec<(String, u64)> {
    let text = std::fs::read("sales.txt").unwrap();
    let mut pieces = Vec::new();
    let mut rest = text.as_slice();
    for left in (1..=4).rev() {
        let guess = rest.len() / left;
        let cut = rest[guess..].iter().position(|&b| b == b'\n').map_or(rest.len(), |p| guess + p + 1);
        let (piece, other) = rest.split_at(cut);
        pieces.push(piece);
        rest = other;
    }
    let mut total = std::collections::BTreeMap::new();
    std::thread::scope(|s| {
        let workers: Vec<_> = pieces.into_iter().map(|piece| s.spawn(move || sum_up(piece))).collect();
        for worker in workers {
            for (name, sum) in worker.join().unwrap() {
                *total.entry(String::from_utf8_lossy(name).into_owned()).or_insert(0) += sum;
            }
        }
    });
    total.into_iter().collect()
}

fn main() -> std::io::Result<()> {
    make_file()?;
    let right = lena();
    for (name, function) in [("Lena", lena as fn() -> _), ("Zoë", zoe), ("Zoë, 4 cores", zoe_with_four_cores)] {
        let start = Instant::now();
        assert_eq!(function(), right);
        println!("{name:<14}{:>5} ms", start.elapsed().as_millis());
    }
    println!("{:?}", right[0]);
    Ok(())
}
```

```bash
cargo run -q --release
rm sales.txt
cd ..
```

```text title="Example run"
Lena            521 ms
Zoë              74 ms
Zoë, 4 cores     25 ms
("airport", 330890000)
```

What Zoë has done, step by step, with a measurement after each one:

1. **No copies of the lines.** `lines` was a second copy of the whole file, in three million small pieces. Gone.
2. **No list for two parts, no new `String` for a name** that has already occurred a hundred thousand times.
3. **No check for UTF-8, no general `parse`:** digits are digits. (This is only allowed because the file comes from us. For foreign files, you need error handling here. The lab does it properly.)
4. **Four cores**, but only at the very end. If you do this first, you have four slow workers.

The `assert_eq!` in the measurement is no decoration. A quick wrong result is the most expensive kind of nonsense.

**What you should remember:** First measure, then find the one place that matters. Fetch less, copy less, and only then more hands. And compare the result with the slow version.

## Demo lab

1. `./43-performance/setup.sh`, then `cd ~/rust-labs/43-performance`.
2. A slow but correct program finds the 10 best customers in a large log. `src/slow.rs` stays as it is, it is the judge. You write `src/quick.rs`.
3. The tests compare both, also with strange input. `cargo run --release` measures. The goal: at least 5 times quicker (our solution: more than 60 times), with at most 100 allocations for the calculation.
4. Before you begin: **write down your guess** where the time goes. Then look with `perf`.
5. Compare with the solution, then `./43-performance/teardown.sh`.

## Exercises

**Recall**

1. What does `black_box` do, and why is it needed?
2. How large is a cache line, and why does it matter?
3. What does the width of a bar in a flame graph mean?

**Apply**

4. Write the head of a function that only reads a list of names. No unnecessary allocations for the caller.
5. A loop makes a `String` with `format!` a million times and writes it into a file. Improve it.
6. How do you find out how many bytes your type `Order` has?

**Troubleshoot**

7. A colleague reports: "My function takes 0.3 nanoseconds!" What do you suspect?
8. With 8 threads, the program is as slow as with one. Name three possible causes.
9. A profile shows a flat line: no function above 2 percent, and yet the program needs 10 seconds. What do you look at next?

**Design**

10. When is it right **not** to optimise?
11. 1 million customers with 30 fields each. An evaluation always needs only two of them. How do you store them?
12. How do you make sure that the program is still quick in a year?

<details>
<summary>Solutions</summary>

1. It prevents the compiler from throwing away a calculation whose result nobody uses, or from calculating it in advance.
2. 64 bytes on usual processors (128 on some from Apple). The memory is always fetched in such pieces. Things that lie side by side come along for free.
3. The share of the samples in which this function, or something that it called, was running. So its share of the time.
4. `fn longest(names: &[String]) -> Option<&str>`, or more general `names: &[impl AsRef<str>]`.
5. `let mut out = BufWriter::new(file);` and `writeln!(out, "{a};{b}")?;` without `format!`. At the end, `flush()`.
6. `println!("{}", std::mem::size_of::<Order>());`. Contents on the heap are not included.
7. The compiler has removed it, or calculated the result in advance. 0.3 ns is one single step of the clock.
8. A lock around everything. Shared counters (false sharing). The memory is the bottleneck. Or the pieces are too small. See [Atomics](/programming/rust/30-atomics/).
9. At waiting: disk, network, locks, `sleep`. A profile of the processor does not show it. `perf trace`, `strace -c`, spans.
10. When nobody is waiting for it, when it makes the code harder to understand without a measured benefit, and when a simpler solution (an index, a cache, a larger machine) achieves the same.
11. The two fields as separate `Vec`s, in the same order as the rest. Or a file format by columns, like Parquet.
12. A benchmark in CI that counts instructions, a limit that turns the build red, and a measurement of the real duration in operation.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./43-performance/break.sh`, then `~/rust-labs/43-performance-broken`.

**The message:** "A colleague has made the evaluation 'much quicker'. That is true. But since then, now and then a customer is missing in the list."

<details>
<summary>Solution</summary>

1. `cargo test` compares with the slow version, and all four tests are red. Begin with the smallest one, `a_small_log`: three lines, and Ben is missing.
2. The first fault: when the text is cut into pieces for the threads, the cut is made anywhere. The line in the middle of the cut is torn into two halves, and both are "damaged lines" that are skipped. In a file with a million lines, only three are lost. That is why nobody noticed it for so long. Repair: move the cut to the next line end.
3. Now three tests are green. Only `many_customers` stays red. The second fault: instead of the name, only a hash of 16 bits is compared, "because that is quicker". So two different names with the same hash become one customer. With 5,000 customers and 65,536 possible hashes, that happens to many. Repair: use the hash only to find the shelf, and there compare **the name**.
4. Lesson: keep the slow version as a judge, and compare with random data. And test with much data: the second fault is invisible with ten customers.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What do you do first when a program is too slow?
- Add more threads
- Replace the slowest-looking function
+ Measure where the time goes
! Guesses are wrong surprisingly often.

? Which function hides a value from the optimiser?
= black_box | std::hint::black_box
! Otherwise the compiler may remove the whole calculation.

? How many bytes does the processor usually fetch from the memory at once?
= 64
! A cache line. So neighbours are free.

? Why is a Vec usually quicker than a linked list, even for inserting in the middle?
+ Its elements lie side by side, and the processor fetches them in advance
- It needs no memory
- Linked lists are forbidden in Rust
! Each step in a linked list can be a trip to the main memory.

? What does a wide bar in a flame graph mean?
- The function is called often
+ Much of the time is spent in it or in what it calls
- The function needs much memory
! How often it is called is not shown.

? A profile shows nothing noticeable, but the program takes 10 seconds. What is likely?
+ It is waiting, for the disk, the network or a lock
- The profiler is broken
- It is as quick as possible
! A profile of the processor only sees calculating.

? How large is an enum?
- As large as the variant that is in it
+ As large as its largest variant, plus the mark
- Always 8 bytes
! A Box around the large content helps.

? Which method avoids the growing of a Vec if you know the length?
= with_capacity | Vec::with_capacity
! One allocation instead of many, and no copying.

? A list with 10 entries: HashSet or Vec with contains?
- Always HashSet
+ Vec is probably quicker, measure it
- No difference
! Walking over ten neighbours costs less than calculating a hash.

? What must stand beside every measurement of a quicker version?
- The date
- The name of the author
+ A check that the result is still the same
! Quick and wrong is easy.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Measuring in debug | Conclusions about nothing | `--release` |
| Optimising by feeling | Work at the wrong place | A profile |
| `clone()` in the inner loop | Millions of allocations | Borrow |
| `contains` on a long `Vec`, in a loop | Quadratic: twice the data, four times the time | `HashSet` |
| Threads first | Four slow workers | First less work, then more workers |
| `unsafe` "for speed" | Danger, mostly without a benefit | Measure first whether the check costs anything at all |

## In production

- Continuous profiling (Parca, Pyroscope) takes samples all the time, with about 1 percent load. Then you can ask on Monday what happened on Friday.
- Measure with real data. Artificial ones are too regular: the processor guesses them too well.
- Look at p99 and memory, not only at the throughput.
- Write next to every trick **why** it is there, with the measured number. Otherwise somebody "tidies it up" in a year.

## The same idea in other languages

| | Rust | [Python](/programming/python/34-performance/) | [Go](/programming/go/38-profiling/) |
| --- | --- | --- | --- |
| Profiler | `perf`, `samply` | `py-spy`, `cProfile` | `pprof`, built in |
| Benchmarks | `criterion` | `timeit`, `pyperf` | `go test -bench`, built in |
| Allocations | Visible in the code | Everywhere, not visible | The compiler decides (*escape analysis*) |
| Data side by side | `Vec<T>` | Only with NumPy | `[]T` |

The cache is the same for all. In Python, a list holds only **pointers**, so each number is a trip to the cellar. That is why NumPy is so much quicker: it does with the data what `Vec<u32>` does.

## Oral questions

1. Explain with an example why the arrangement of data decides about speed. (See [The cellar](#the-cellar-arrange-the-data).)
2. A program is too slow. Describe your way from the first measurement to the end. ([Where does the time go?](#where-does-the-time-go-the-profile))
3. Which traps are there when writing benchmarks? ([The simplest measurement](#the-simplest-measurement), [Benchmarks that stay](#benchmarks-that-stay))
4. How do you find unnecessary allocations, and what do you do about them? ([New cups](#new-cups-allocations))
5. When do several cores help, and when not? ([Several cores](#several-cores))

## Cheat sheet

```bash norun
cargo build --release                         # with debug = "line-tables-only"
perf record -F 999 -g ./target/release/NAME && perf report
cargo flamegraph                              # or: samply record ./target/release/NAME
perf stat ./target/release/NAME               # cycles, instructions, cache misses
valgrind --tool=dhat ./target/release/NAME    # every allocation
cargo bench
```

| Operation | About |
| --- | --- |
| One addition | 0.3 ns |
| L1, L2, L3 | 1, 4, 20 to 40 ns |
| Main memory | 100 ns |
| An allocation | 20 to 100 ns |
| Lock without a queue | 15 to 25 ns |
| A system call | 100 to 500 ns |
| Reading from an SSD | 100 µs |
| There and back in a data centre | 500 µs |
| There and back, Europe to the USA | 100 ms |

## Primary sources

- [The Rust Performance Book](https://nnethercote.github.io/perf-book/) by Nicholas Nethercote
- [Criterion.rs](https://bheisler.github.io/criterion.rs/book/)
- [Brendan Gregg: flame graphs](https://www.brendangregg.com/flamegraphs.html) and [perf examples](https://www.brendangregg.com/perf.html)
- [t0st: How I cut GTA Online loading times by 70%](https://nee.lv/2021/02/28/How-I-cut-GTA-Online-loading-times-by-70/)
- [Ulrich Drepper: What every programmer should know about memory](https://people.freebsd.org/~lstewart/articles/cpumemory.pdf)

```next
win You no longer guess, you look. And you know why Zoë's two questions are enough for most programs: how often to the cellar, how many new cups?
hook Twice on this page, there was a strange word: `unsafe`. Is that a door through which all the dangers of C come back in? Yes. And today you will open it, with a helmet on.
/programming/rust/44-unsafe-rust/ | Unsafe Rust
```
