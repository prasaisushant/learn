---
title: "Project: a log analyser"
description: Sum up gigabytes of web server logs with a fixed amount of memory, with percentiles, top lists, tests and measurements.
sidebar:
  label: "Project: a log analyser"
  order: 27
---

*Tested with Rust 1.100.1 (edition 2024). Time: about 4 hours.*

```story
Bruna has a small web server, for orders. R. built it. It writes one line for each request. Nobody has ever deleted a line.
"14 gigabytes", says Ada. "And your laptop has 8 gigabytes of memory."
"I only want one night", says Lena. "The 23rd of December 2014. That is when R. was here for the last time." She looks at the calendar of that year. "It was a Tuesday."
She opens the file in the editor. The fan starts. Then the mouse stops. Then everything stops.
```

```guess
? A file has 10 million lines. You want the average, and also the time that 99 percent of the answers stay below. How much do you have to remember while reading?
- All 10 million times, else it is not possible
- For the average two numbers, for the 99 percent all times
+ For the average two numbers, for the 99 percent about a thousand counters, if a small error is all right
! You will build exactly this today. The error is at most 6 percent, and the memory does not depend on the length of the file: 8 kilobytes for ten lines or for ten billion.
```

## What you build

A program `loglens` that reads web server logs and writes a report:

```text
loglens [--top N] FILE...        FILE - is standard input
```

One line of the log looks like this:

```text
192.0.2.17 - - [23/Dec/2014:07:14:09 +0000] "GET /menu?lang=de HTTP/1.1" 200 512 0.012
```

| Part | Meaning |
| --- | --- |
| `192.0.2.17` | The address of the guest's device |
| `- -` | Two fields for user names, nearly always empty |
| `[23/Dec/2014:07:14:09 +0000]` | Day, time, and distance to world time |
| `"GET /menu?lang=de HTTP/1.1"` | Method, path with question part, protocol |
| `200` | The status: 2xx is good, 4xx a mistake of the guest, 5xx a mistake of the server |
| `512` | Size of the answer in bytes |
| `0.012` | How long the answer took, in seconds |

The rules of the game:

- **The memory does not grow with the file.** Neither with its length, nor with what stands in it. Somebody from outside decides what is in a log.
- One broken line does not stop anything. It is counted.
- It works behind a pipe, so also with packed files: `zcat old.gz | loglens -`.

```mermaid
flowchart LR
  F["log, any size"] -->|"one line at a time"| P["Entry::parse"]
  P -->|"status, hour"| N["a few counters"]
  P -->|"duration"| H["Histogram<br/>976 boxes"]
  P -->|"path"| T["Top<br/>at most 10,000 names"]
  N --> R["report"]
  H --> R
  T --> R
```

## What you practise

- A library with modules, and a thin program around it ([Modules](/programming/rust/23-modules/))
- Borrowing instead of copying: an entry that points into the line ([Lifetimes](/programming/rust/12-lifetimes/))
- Unit, property and integration tests ([Testing](/programming/rust/24-testing/))
- Two small, famous methods for large data: a histogram with growing boxes, and the most frequent names in little memory
- Measuring instead of guessing

You need everything up to [Designing an interface](/programming/rust/26-interface-design/). The skeleton with tests is in the lab: `./27-project-log-analyser/setup.sh`.

:::tip[How to work with this page]
For each step: read the task and the idea, close the page, build it, compare. The two methods in steps 3 and 4 are the difficult part. Take a pen, and play them through with five numbers.
:::

## Step 1: a log to practise with, and a first try

We have no 14 gigabytes, so we make a log. A program that only belongs to the project, but not to the product, goes to `examples/`:

```bash
cargo new --lib loglens -q
cd loglens
mkdir examples
```

```rust title="examples/generate.rs"
//! Writes a made-up log: `cargo run -r --example generate -- LINES > access.log`

use std::io::{self, BufWriter, Write};

/// A tiny random number generator (xorshift). The same start gives the same log.
struct Random(u64);

impl Random {
    fn below(&mut self, limit: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0 % limit
    }
}

fn main() -> io::Result<()> {
    let lines: u64 = std::env::args()
        .nth(1)
        .and_then(|a| a.parse().ok())
        .unwrap_or(1000);
    let mut random = Random(0x1234_5678_9abc_def1);
    let mut out = BufWriter::new(io::stdout().lock());
    for i in 0..lines {
        let second = i * 86_400 / lines;
        let (hour, minute, second) = (second / 3600, second / 60 % 60, second % 60);
        let mut address = format!("192.0.2.{}", random.below(250));
        let mut request = match random.below(100) {
            0..40 => "GET /".to_string(),
            40..70 => format!(
                "GET /menu?lang={}",
                ["en", "de", "fr"][random.below(3) as usize]
            ),
            70..85 => "GET /style.css".to_string(),
            85..97 => format!("GET /order/{}", random.below(lines * 10)),
            _ => "POST /order".to_string(),
        };
        let mut status = if random.below(1000) == 0 { 404 } else { 200 };
        let mut micros = 800 + random.below(12_000);
        if random.below(200) == 0 {
            micros += 300_000 + random.below(900_000);
        }
        // Something is wrong at night.
        if hour == 2 && random.below(10) < 3 {
            address = "203.0.113.9".to_string();
            request = "POST /names/free".to_string();
            status = 500;
            micros = 2_000_000 + random.below(500_000);
        }
        let bytes = 200 + random.below(9_000);
        writeln!(
            out,
            "{address} - - [23/Dec/2014:{hour:02}:{minute:02}:{second:02} +0000] \"{request} HTTP/1.1\" {status} {bytes} {}.{:06}",
            micros / 1_000_000,
            micros % 1_000_000,
        )?;
    }
    out.flush()
}
```

- `Random` is a tiny generator for random numbers (*xorshift*: move bits, mix them with `^`). With the same start, it always gives the same row. So your log is exactly the same as ours. Never use such a thing for passwords.
- `0..40 =>` in `match`: 40 percent of the requests go to `/`.
- `<< 13` moves the bits 13 places to the left, `>> 7` seven to the right.

```bash
cargo run -q --release --example generate -- 2000000 > access.log
ls -lh access.log | cut -d ' ' -f 5
head -n 3 access.log
```

```text title="Example run"
165M
192.0.2.238 - - [23/Dec/2014:00:00:00 +0000] "GET / HTTP/1.1" 200 357 0.009153
192.0.2.182 - - [23/Dec/2014:00:00:00 +0000] "GET /style.css HTTP/1.1" 200 488 0.005158
192.0.2.144 - - [23/Dec/2014:00:00:00 +0000] "GET / HTTP/1.1" 200 8979 0.001986
```

Now the program that everybody writes first: read the file, go through the lines, count.

```rust title="examples/naive.rs"
use std::collections::HashMap;

fn main() {
    let file = std::env::args().nth(1).expect("a file");
    let text = std::fs::read_to_string(file).expect("readable");
    let mut paths: HashMap<&str, u64> = HashMap::new();
    for line in text.lines() {
        *paths.entry(line.split(' ').nth(6).unwrap_or("")).or_default() += 1;
    }
    println!("{} lines, {} different paths", text.lines().count(), paths.len());
}
```

```bash
cargo build -q --release --examples
./target/release/examples/naive access.log
```

```text
2000000 lines, 235321 different paths
```

It works. But how much memory does it need? We take away its memory, and see. `ulimit -v 50000` allows a program at most 50,000 kilobytes of address space, here only inside the brackets:

```bash
(ulimit -v 50000; ./target/release/examples/naive access.log 2>&1 | sed -n '3p')
```

```text title="Example run"
readable: Kind(OutOfMemory)
```

There are **two** reasons why it needs so much. The first one is visible: the whole file is in memory. The second one is hidden: there are nearly 240,000 different paths, because each order has its own number. The `HashMap` grows with them. Reading line by line cures only the first one.

## Step 2: one line

**Task:** turn a line into a struct, without copying a single text out of it. If the line looks different, give `None`.

**The idea:** all texts in `Entry` are `&'a str`, windows into the line. Cut from the left to the right with `split_once`, and let `?` handle everything unexpected.

```rust title="src/entry.rs"
//! Reads one line of the log, without copying anything out of it.

/// One request. All texts point into the line.
#[derive(Debug, PartialEq, Clone, Copy)]
pub struct Entry<'a> {
    pub address: &'a str,
    /// 0 to 23.
    pub hour: u8,
    pub method: &'a str,
    pub path: &'a str,
    pub status: u16,
    /// How long the answer took, in microseconds.
    pub micros: u64,
}

impl<'a> Entry<'a> {
    /// Gives `None` if the line does not have the known form.
    pub fn parse(line: &'a str) -> Option<Self> {
        let (address, rest) = line.split_once(' ')?;
        let (_, rest) = rest.split_once('[')?;
        let (time, rest) = rest.split_once(']')?;
        let (request, rest) = rest.strip_prefix(" \"")?.split_once('"')?;

        let hour = time.split(':').nth(1)?.parse().ok().filter(|h| *h < 24)?;

        let mut request = request.split(' ');
        let (method, target) = (request.next()?, request.next()?);
        let path = target.split_once('?').map_or(target, |(path, _)| path);

        let mut numbers = rest.split_ascii_whitespace();
        let status = numbers.next()?.parse().ok()?;
        let seconds: f64 = numbers.nth(1)?.parse().ok()?;
        if !(0.0..1e6).contains(&seconds) {
            return None;
        }
        let micros = (seconds * 1e6).round() as u64;

        Some(Self {
            address,
            hour,
            method,
            path,
            status,
            micros,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    const LINE: &str =
        r#"192.0.2.17 - - [24/Dec/2014:07:14:09 +0000] "GET /menu?lang=de HTTP/1.1" 200 512 0.012"#;

    #[test]
    fn a_normal_line() {
        let expected = Entry {
            address: "192.0.2.17",
            hour: 7,
            method: "GET",
            path: "/menu",
            status: 200,
            micros: 12_000,
        };
        assert_eq!(Entry::parse(LINE), Some(expected));
    }

    #[test]
    fn broken_lines() {
        for end in 0..LINE.len() - 5 {
            assert_eq!(Entry::parse(&LINE[..end]), None, "the first {end} bytes");
        }
        for (from, to) in [
            ("07:14", "24:14"),
            ("200", "abc"),
            ("0.012", "NaN"),
            ("0.012", "-1"),
        ] {
            assert_eq!(Entry::parse(&LINE.replace(from, to)), None, "{to}");
        }
    }

    proptest! {
        #[test]
        fn never_panics(line in ".*") {
            let _ = Entry::parse(&line);
        }
    }
}
```

```rust title="src/lib.rs"
//! Sums up web server logs of any size, with a fixed amount of memory.

pub mod entry;
```

```bash
cargo add --dev proptest -q
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s
```

- `numbers.nth(1)` jumps over the size: it gives the element after the next one.
- The part behind `?` is cut off, or else `/menu?lang=de` and `/menu?lang=fr` would be two paths.
- `filter(|h| *h < 24)` and the range for `seconds`: the hour will be used as an **index** later. A value from outside must be checked before, or else one line with "99 o'clock" brings the program down.
- `r#"..."#` is a text in which `"` needs no `\`.
- The test `broken_lines` cuts the line off after each possible byte. Such a loop finds more than ten examples by hand.

## Step 3: percentiles in 8 kilobytes

**Why not the average?** 99 answers take 10 milliseconds and one takes 5 seconds. The average says 60 milliseconds, which **nobody** has experienced. The **percentile** says it better: p50 is the time that half of the guests stay below, p99 the time for 99 of 100.

The exact way: keep all values, sort them, take the one at place 99 percent. For 10 million values, that is 80 megabytes.

**The idea:** we do not need to know whether it was 412 or 415 milliseconds. So we put up **boxes** and only count how many values fall into each one. If all boxes had the same width, they would be too coarse for the small values and too fine for the large ones. So the boxes grow: each time the value doubles, they become twice as wide.

```boxes
title Below each box: how many values it holds. Four boxes for each doubling (we take 16)
row
seg 4 | 1 | green
seg 5 | 1 | green
seg 6 | 1 | green
seg 7 | 1 | green
seg 8-9 | 2 | blue
seg 10-11 | 2 | blue
seg 12-13 | 2 | blue
seg 14-15 | 2 | blue
seg 16-19 | 4 | orange
seg 20-23 | 4 | orange
```

So the error is always small **compared with the value**: with 16 boxes for each doubling, at most 1/16, thus 6.25 percent. And 61 doublings times 16 are enough for every number that fits into a `u64`: 976 counters of 8 bytes.

**How do you find the right box?** In the binary system, this is easy. 1000 is `1111101000`, ten digits. Keep the first five digits (`11111`, that is 31) and throw away the other five. How many you threw away says which doubling it is, and the kept digits say which box in it.

**Task:** write `index(value)`, `upper(index)` (the largest value in the box) and `percentile`.

```rust title="src/histogram.rs"
//! Counts how often which duration appears, with a fixed amount of memory.

/// Each doubling of the value is cut into 16 equal boxes.
const PARTS: u64 = 16;
const BOXES: usize = 61 * PARTS as usize;

#[derive(Debug, Clone, PartialEq)]
pub struct Histogram {
    boxes: Vec<u64>,
    count: u64,
}

impl Default for Histogram {
    fn default() -> Self {
        Self {
            boxes: vec![0; BOXES],
            count: 0,
        }
    }
}

/// The box of a value. Up to 31, each value has its own box.
fn index(value: u64) -> usize {
    if value < PARTS {
        return value as usize;
    }
    let shift = value.ilog2() - PARTS.ilog2();
    let part = value >> shift; // from 16 to 31
    (u64::from(shift) * PARTS + part) as usize
}

/// The largest value that belongs into this box.
fn upper(index: usize) -> u64 {
    let index = index as u64;
    if index < 2 * PARTS {
        return index;
    }
    let shift = index / PARTS - 1;
    let part = index % PARTS + PARTS;
    (part << shift) + ((1 << shift) - 1)
}

impl Histogram {
    pub fn add(&mut self, value: u64) {
        self.boxes[index(value)] += 1;
        self.count += 1;
    }

    /// The value that `percent` of all values do not exceed. At most 6.25 % too high.
    pub fn percentile(&self, percent: f64) -> Option<u64> {
        let wanted = (self.count as f64 * percent / 100.0).ceil().max(1.0) as u64;
        let mut seen = 0;
        self.boxes.iter().enumerate().find_map(|(i, n)| {
            seen += n;
            (seen >= wanted).then(|| upper(i))
        })
    }

    pub fn merge(&mut self, other: &Self) {
        for (mine, theirs) in self.boxes.iter_mut().zip(&other.boxes) {
            *mine += theirs;
        }
        self.count += other.count;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    #[test]
    fn small_and_empty() {
        let mut histogram = Histogram::default();
        assert_eq!(histogram.percentile(50.0), None);
        for value in 1..=10 {
            histogram.add(value);
        }
        assert_eq!(histogram.percentile(50.0), Some(5));
        assert_eq!(histogram.percentile(99.0), Some(10));
        histogram.add(u64::MAX);
        assert_eq!(histogram.percentile(100.0), Some(u64::MAX));
    }

    proptest! {
        #[test]
        fn close_to_the_exact_answer(
            mut values in prop::collection::vec(0u64..100_000_000, 1..300),
            percent in 1.0f64..100.0,
        ) {
            let mut histogram = Histogram::default();
            values.iter().for_each(|v| histogram.add(*v));
            values.sort();
            let place = (values.len() as f64 * percent / 100.0).ceil() as usize;
            let exact = values[place - 1];
            let found = histogram.percentile(percent).expect("not empty");
            prop_assert!(found >= exact, "{found} < {exact}");
            prop_assert!(found - exact <= exact / 16, "{found} is far from {exact}");
        }
    }
}
```

```bash
echo 'pub mod histogram;' >> src/lib.rs
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.05s
```

- `value.ilog2()` is the place of the highest binary digit, counted from 0. For 1000, it is 9 (because 2⁹ = 512 fits in, 2¹⁰ = 1024 does not).
- `value >> shift` throws away `shift` digits. It is the same as dividing by 2 as many times.
- `percentile` goes through the boxes and adds up, until enough values are behind it. It gives the **upper** edge of the box, so the answer is never too low. With response times, that is the honest direction.
- The property test compares with the slow, exact way: sort and look. This is the pattern "fast against simple" from the page about testing.
- `merge` will be useful when several threads or several servers each fill a histogram of their own. With percentiles themselves, you **cannot** do this: the average of two p99 values means nothing.

This is the principle of *HdrHistogram* and of Prometheus' "native histograms". You have built the heart of it in 40 lines.

## Step 4: the most frequent paths, with limited memory

**The problem:** each order has its own path, `/order/7341`. And an attacker can ask for a million paths that do not exist, only to fill your memory. We want to know the ten most frequent ones. But we may not keep all of them, and we don't know in advance which ones will be frequent.

**The idea** (Misra and Gries, 1982): imagine a table with only 3 chairs.

1. Somebody comes whose name already sits there: this person gets one more coin.
2. Somebody new comes, and a chair is free: sit down, one coin.
3. Somebody new comes, and all chairs are taken: **everybody at the table pays one coin**, and the new one goes away as well. Who has no coin left, stands up.

```scene
title Three chairs, many names
n person 0,1 "Next request" ""
a box 50,0 "Chair 1" "/ : 3 coins"
b box 50,1 "Chair 2" "/menu : 2 coins"
c box 50,2 "Chair 3" "/order/17 : 1 coin"
x bad 100,1 "Gone" ""
n -- a
n -- b
n -- c
c -- x
step `/menu` comes again. It sits there already: one more coin, so 3. | n>b "/menu" green | b
step `/order/18` is new, and there is no free chair. | n>c "/order/18" orange | a,b,c
step Everybody pays one coin. `/` and `/menu` have 2 left. `/order/17` has none left and must go. Chair 3 is free. | c>x "0 coins" red
step The rare ones come and go. A frequent one always earns more than it pays. In the end, it still sits there. |  | a,b
```

Why does it work? Each time that everybody pays, 4 requests cancel each other: three at the table and the new one. With `n` requests, this can happen at most `n / 4` times. So nobody loses more than `n / 4` coins, and who has come more often than that is still there **for sure**. With 10,000 chairs, that is 0.01 percent of all requests.

**Task:** write it, and also count how often everybody has paid. This number tells the reader how far off the result can be.

```rust title="src/top.rs"
//! Finds the most frequent texts, also when there are more different ones than fit into memory.

use std::collections::HashMap;

/// Keeps at most `room` texts (the method of Misra and Gries).
#[derive(Debug, Clone)]
pub struct Top {
    counts: HashMap<String, u64>,
    room: usize,
    missing: u64,
}

impl Top {
    pub fn new(room: usize) -> Self {
        Self {
            counts: HashMap::new(),
            room: room.max(1),
            missing: 0,
        }
    }

    pub fn add(&mut self, text: &str) {
        if let Some(count) = self.counts.get_mut(text) {
            *count += 1;
        } else if self.counts.len() < self.room {
            self.counts.insert(text.to_string(), 1);
        } else {
            // No room: everybody pays one. Who has nothing left, goes.
            self.missing += 1;
            self.counts.retain(|_, count| {
                *count -= 1;
                *count > 0
            });
        }
    }

    /// The first `n`, most frequent first. The true number is at most `missing()` higher.
    pub fn first(&self, n: usize) -> Vec<(&str, u64)> {
        let mut all: Vec<_> = self.counts.iter().map(|(t, c)| (t.as_str(), *c)).collect();
        all.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
        all.truncate(n);
        all
    }

    pub fn missing(&self) -> u64 {
        self.missing
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    #[test]
    fn exact_while_there_is_room() {
        let mut top = Top::new(3);
        "b a b c b a".split(' ').for_each(|t| top.add(t));
        assert_eq!(top.first(2), [("b", 3), ("a", 2)]);
        assert_eq!(top.missing(), 0);
    }

    proptest! {
        #[test]
        fn never_too_high_and_never_far_too_low(texts in prop::collection::vec("[a-f]", 0..200)) {
            let mut top = Top::new(3);
            texts.iter().for_each(|t| top.add(t));
            prop_assert!(top.first(9).len() <= 3);
            prop_assert!(top.missing() <= texts.len() as u64 / 4);
            for letter in ["a", "b", "c", "d", "e", "f"] {
                let exact = texts.iter().filter(|t| *t == letter).count() as u64;
                let found = top.first(9).iter().find(|(t, _)| *t == letter).map_or(0, |(_, c)| *c);
                prop_assert!(found <= exact && exact <= found + top.missing());
            }
        }
    }
}
```

```bash
echo 'pub mod top;' >> src/lib.rs
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.24s
```

- `retain` keeps only those for which the closure gives `true`. Here, it changes the counter at the same time.
- Is it slow to go through 10,000 chairs? It happens rarely: before everybody can pay again, the chairs must first be filled. On average, each request costs the same small amount.
- `text.to_string()` copies only when somebody **sits down**, not for each line. For the most frequent case, `get_mut` with a `&str` is enough.

Such methods have a name: **sketches**. They answer questions about huge amounts of data nearly correctly, with tiny memory and a known limit for the error.

## Step 5: putting it together

**Task:** a `Summary` that reads from any `BufRead` and writes to any `Write`. So the tests need no files.

```rust title="src/summary.rs"
//! Adds up all requests, and writes the report.

use crate::entry::Entry;
use crate::histogram::Histogram;
use crate::top::Top;
use std::io::{self, BufRead, Read, Write};

/// So many different texts are kept for each list.
const ROOM: usize = 10_000;
/// A longer line is not a log line.
const LONGEST_LINE: u64 = 64 * 1024;

#[derive(Debug)]
pub struct Summary {
    requests: u64,
    unreadable: u64,
    /// By first digit: `classes[5]` are the errors of the server.
    classes: [u64; 6],
    hours: [Hour; 24],
    durations: Histogram,
    paths: Top,
    failing: Top,
}

#[derive(Debug, Default, Clone, Copy)]
struct Hour {
    requests: u64,
    errors: u64,
}

impl Default for Summary {
    fn default() -> Self {
        Self {
            requests: 0,
            unreadable: 0,
            classes: [0; 6],
            hours: [Hour::default(); 24],
            durations: Histogram::default(),
            paths: Top::new(ROOM),
            failing: Top::new(ROOM),
        }
    }
}

impl Summary {
    pub fn add(&mut self, entry: &Entry) {
        self.requests += 1;
        if let Some(class) = self.classes.get_mut(usize::from(entry.status / 100)) {
            *class += 1;
        }
        let hour = &mut self.hours[usize::from(entry.hour)];
        hour.requests += 1;
        self.durations.add(entry.micros);
        self.paths.add(entry.path);
        if entry.status >= 500 {
            hour.errors += 1;
            self.failing
                .add(&format!("{} {}", entry.address, entry.path));
        }
    }

    /// Reads line by line, always into the same buffer.
    pub fn read(&mut self, mut input: impl BufRead) -> io::Result<()> {
        let mut line = Vec::new();
        loop {
            line.clear();
            let length = (&mut input)
                .take(LONGEST_LINE)
                .read_until(b'\n', &mut line)?;
            if length == 0 {
                return Ok(());
            }
            if line.last() != Some(&b'\n') && length as u64 == LONGEST_LINE {
                input.skip_until(b'\n')?;
                self.unreadable += 1;
                continue;
            }
            match std::str::from_utf8(&line).ok().and_then(Entry::parse) {
                Some(entry) => self.add(&entry),
                None => self.unreadable += 1,
            }
        }
    }

    pub fn write(&self, out: &mut impl Write, top: usize) -> io::Result<()> {
        writeln!(out, "requests    {:>12}", self.requests)?;
        writeln!(out, "unreadable  {:>12}", self.unreadable)?;
        for (class, count) in self.classes.iter().enumerate().skip(2) {
            writeln!(out, "status {class}xx  {count:>12}")?;
        }
        for percent in [50.0, 95.0, 99.0, 99.9] {
            if let Some(micros) = self.durations.percentile(percent) {
                let name = format!("p{percent}");
                writeln!(out, "{name:<11} {:>9.1} ms", micros as f64 / 1000.0)?;
            }
        }

        writeln!(out, "\nhour    requests    errors")?;
        for (number, hour) in self.hours.iter().enumerate() {
            if hour.requests > 0 {
                writeln!(out, "{number:>4} {:>11} {:>9}", hour.requests, hour.errors)?;
            }
        }
        self.list(out, "most wanted", &self.paths, top)?;
        self.list(out, "most server errors", &self.failing, top)
    }

    fn list(&self, out: &mut impl Write, title: &str, list: &Top, top: usize) -> io::Result<()> {
        writeln!(out, "\n{title}")?;
        for (text, count) in list.first(top) {
            writeln!(out, "{count:>12}  {text}")?;
        }
        if list.missing() > 0 {
            writeln!(out, "              (each up to {} more)", list.missing())?;
        }
        Ok(())
    }
}
```

```rust title="src/main.rs"
use loglens::summary::Summary;
use std::fs::File;
use std::io::{self, BufReader, BufWriter, ErrorKind, Write};
use std::process::ExitCode;

const USAGE: &str = "usage: loglens [--top N] FILE...   (FILE - is standard input)";

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        // `loglens ... | head` closes the pipe early. That is no error.
        Err(e) if is_broken_pipe(&e) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("loglens: {e:#}");
            ExitCode::from(2)
        }
    }
}

fn is_broken_pipe(error: &anyhow::Error) -> bool {
    let io = error.downcast_ref::<io::Error>();
    io.is_some_and(|e| e.kind() == ErrorKind::BrokenPipe)
}

fn run() -> anyhow::Result<()> {
    use anyhow::Context;

    let mut top = 5;
    let mut files = Vec::new();
    let mut args = std::env::args().skip(1);
    while let Some(arg) = args.next() {
        if arg == "--top" {
            let number = args.next().context(USAGE)?;
            top = number
                .parse()
                .with_context(|| format!("bad number {number:?}"))?;
        } else {
            files.push(arg);
        }
    }
    anyhow::ensure!(!files.is_empty(), USAGE);

    let mut summary = Summary::default();
    for file in &files {
        if file == "-" {
            summary.read(io::stdin().lock()).context("standard input")?;
        } else {
            let input = File::open(file).with_context(|| file.clone())?;
            let input = BufReader::with_capacity(256 * 1024, input);
            summary.read(input).with_context(|| file.clone())?;
        }
    }

    let mut out = BufWriter::new(io::stdout().lock());
    summary.write(&mut out, top)?;
    out.flush()?;
    Ok(())
}
```

```rust title="tests/report.rs"
use loglens::summary::Summary;

const LOG: &str = r#"192.0.2.1 - - [23/Dec/2014:07:00:00 +0000] "GET / HTTP/1.1" 200 512 0.010
192.0.2.1 - - [23/Dec/2014:07:00:01 +0000] "GET /menu?lang=de HTTP/1.1" 200 512 0.010
this is no log line
192.0.2.9 - - [23/Dec/2014:08:00:00 +0000] "POST /order HTTP/1.1" 502 0 2.000
192.0.2.1 - - [23/Dec/2014:08:00:03 +0000] "GET /menu HTTP/1.1" 404 512 0.010"#;

const EXPECTED: &str = "\
requests               4
unreadable             1
status 2xx             2
status 3xx             0
status 4xx             1
status 5xx             1
p50              10.2 ms
p95            2031.6 ms
p99            2031.6 ms
p99.9          2031.6 ms

hour    requests    errors
   7           2         0
   8           2         1

most wanted
           2  /menu

most server errors
           1  192.0.2.9 /order
";

#[test]
fn the_whole_report() {
    let mut summary = Summary::default();
    summary
        .read(LOG.as_bytes())
        .expect("reading from memory works");
    let mut report = Vec::new();
    summary
        .write(&mut report, 1)
        .expect("writing to memory works");
    assert_eq!(String::from_utf8_lossy(&report), EXPECTED);
}

#[test]
fn an_endless_line_does_no_harm() {
    let mut log = vec![b'x'; 1_000_000];
    log.push(b'\n');
    log.extend_from_slice(LOG.as_bytes());
    let mut summary = Summary::default();
    summary
        .read(log.as_slice())
        .expect("reading from memory works");
    let mut report = Vec::new();
    summary
        .write(&mut report, 1)
        .expect("writing to memory works");
    assert!(String::from_utf8_lossy(&report).contains("unreadable             2"));
}
```

```bash
echo 'pub mod summary;' >> src/lib.rs
cargo add anyhow -q
cargo clippy -q --all-targets
cargo test -q 2>&1 | grep result
```

```text title="Example run"
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.27s
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

Four places in `read` are worth a second look:

- `line.clear()` empties the buffer, but **keeps its memory**. So for 10 million lines, there is one buffer, and not 10 million `String`s.
- `read_until(b'\n', ...)` reads bytes. `lines()` would stop at the first line that is not UTF-8, and attackers like to send exactly such lines.
- `.take(LONGEST_LINE)`: without it, a file without a single line break would be read into memory completely. This is the door that most people forget.
- `(&mut input).take(...)`: `take` wants to own its input. With `&mut`, we only lend it.

And in `main.rs`: `is_broken_pipe` lets the program end quietly if somebody writes `loglens big.log | head -1`.

## Step 6: the night of the 23rd

```bash
cargo build -q --release
./target/release/loglens access.log
```

```text
requests         2000000
unreadable             0
status 2xx       1973005
status 3xx             0
status 4xx          1907
status 5xx         25088
p50               6.9 ms
p95              12.8 ms
p99            2228.2 ms
p99.9          2490.4 ms

hour    requests    errors
   0       83334         0
   1       83333         0
   2       83333     25088
   3       83334         0
   4       83333         0
   5       83333         0
   6       83334         0
   7       83333         0
   8       83333         0
   9       83334         0
  10       83333         0
  11       83333         0
  12       83334         0
  13       83333         0
  14       83333         0
  15       83334         0
  16       83333         0
  17       83333         0
  18       83334         0
  19       83333         0
  20       83333         0
  21       83334         0
  22       83333         0
  23       83333         0

most wanted
      791153  /
      592157  /menu
      295907  /style.css
       58939  /order
       25066  /names/free
              (each up to 23 more)

most server errors
       25088  203.0.113.9 /names/free
```

Read the report from top to bottom, like a doctor:

1. **p50 is 7 milliseconds, p99 more than 2 seconds.** Most guests are happy, and one of a hundred waits for ever. The average would have hidden it.
2. **The hours:** all errors lie between 2 and 3 o'clock.
3. **The errors:** one single address, and one single path: `POST /names/free`.
4. **(each up to ... more)** under "most wanted": the memory was full, and the numbers can be too low by this much at most. Under the errors, this line is missing, so those numbers are exact.

And does it hold what it promises?

```bash
(ulimit -v 50000; ./target/release/loglens access.log | head -n 1)
gzip -k access.log
zcat access.log.gz | ./target/release/loglens - | head -n 1
```

```text
requests         2000000
requests         2000000
```

With 50 megabytes of address space, and also out of a pipe.

```story
Lena reads the last line three times. `203.0.113.9 /names/free`. Again and again, a whole hour long, and each time with an error.
"That was no attacker", she says slowly. "That was R., from home. In the middle of the night. R. tried to free the names. By hand, over the web server. And Bruna answered 500 each time, because she had no memory left even for that."
"25,000 times", says Mira quietly.
```

## Step 7: how fast is it, and why?

Ten million lines (824 megabytes), four programs, the same computer. Memory is the largest amount that was in use:

| Program | Time | Memory |
| --- | --- | --- |
| The naive one, counts only paths | 2.6 s | 900 MB |
| `awk '{c[$9]++} END{for(k in c) print k, c[k]}'`, counts only the status | 2.5 s | under 13 MB |
| `loglens`, the whole report | 3.2 s | under 13 MB |

And where do the 3.2 seconds go? We measured parts of it alone: only **reading** the lines takes 1.0 s. Reading and **parsing** takes nearly the whole time. All the counting afterwards hardly matters.

So whoever wants to make it faster must begin with `Entry::parse`, and not with the `HashMap`. Most people would have bet on the `HashMap`. That is why we measure.

A first attempt was this: the cut at the two characters `] "` became a cut at the single character `]`, followed by `strip_prefix`. Searching for one character is simpler for the standard library than searching for a text. The parsing became about 20 percent faster, with one changed line. How to find such places properly, with flame graphs and benchmarks, is the subject of a later page.

## Troubleshooting

| You see | Reason |
| --- | --- |
| `cannot move out of a mutable reference` at `take` | `use std::io::Read` is missing. Without it, the compiler finds another `take`, or none that fits `&mut` |
| All lines count as the first one | `line.clear()` is missing |
| `index out of bounds` in the histogram | `BOXES` is too small, or `shift` is wrong. Test with `u64::MAX` |
| `attempt to shift left with overflow` | The same. A shift by 64 or more is an error |
| The percentile is 0 for an empty log | `wanted` must be at least 1, or else the first box is enough |
| Very slow | Without `--release`, it is about six times slower |

## Make it yours

1. **`--status 5`**: only requests with a status of this class.
2. **`--by minute`**: for one hour, show the minutes.
3. **Peaks:** mark the hours with more than 1 percent errors with a `!`.
4. **JSON:** a second way to write the report, for other programs. (Comfortable after the page about data formats.)
5. **Several cores:** cut the file into four parts at line breaks, one `Summary` for each part, and merge them at the end. `Histogram::merge` is ready. How do you merge two `Top`s? (After stage 5.)
6. **How many different guests?** Exactly, you would need all addresses. Look for *HyperLogLog*: one million different ones, counted in 12 kilobytes, with an error of about 1 percent.

<details>
<summary>Hints for 3 and 5</summary>

For 3: `hour.errors * 100 > hour.requests`. Multiply instead of dividing, then no rounding and no division by zero.

For 5: put all counters of both into one table. If there are now more than `room`, sort by size, look at the number at place `room + 1`, and subtract it from all. Who falls to 0 or below, goes. `missing` is the sum of both, plus the subtracted number.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./27-project-log-analyser/break.sh`, then `~/rust-labs/27-project-log-analyser-broken`.

**The message:** "Since the last change, all requests are at 7 o'clock, and all for the start page. And the program needs more and more memory!" `cargo test` is red.

<details>
<summary>Solution</summary>

1. Two complaints that seem to have nothing in common: wrong numbers, and growing memory. Always look for **one** cause first.
2. `cargo test`: the whole report is wrong, but the tests of `entry`, `histogram` and `top` are green. So the parts are right, and the mistake is in between: in `summary.rs`.
3. "All like the first line": what survives from one line to the next? Only the buffer. In `read`, somebody has moved `line.clear()` out of the loop, in front of it.
4. So each line is appended behind all earlier ones. `Entry::parse` always sees the first one, and the buffer grows. Both complaints are explained.
5. Repair: `line.clear()` as the first line **in** the loop.
6. When a buffer is reused, a test with at least two different lines is a must. With only one line, everything was green.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Why does the memory of loglens not grow with the file?
- Because the file is packed
+ Because it holds only one line at a time and a fixed number of counters
- Because Rust frees memory by itself
! Both are needed: one line at a time, and limited tables.

? Why are the texts in Entry of the type &'a str?
+ They point into the line, so nothing is copied
- Because String is not allowed in a struct
- So that they can be changed
! For ten million lines, this saves thirty million small pieces of memory.

? 99 answers take 10 ms, one takes 5 s. What does the p50 say, in milliseconds? Type the number.
= 10
! Half of the guests are at 10 ms or below. The average would say about 60.

? Why do the boxes of the histogram become wider and wider?
- To save time
+ So that the error stays small compared with the value, with few boxes
- Because large values are more frequent
! 3 ms more matters with 10 ms, but not with 10 seconds.

? May you calculate the average of the p99 of two servers to get the p99 of both?
- Yes, if both have the same number of requests
- Yes, always
+ No, you must merge the histograms
! A percentile alone does not know how many values are behind it and how they are spread.

? What happens in Top when a new text comes and there is no room?
+ Every counter goes down by one, and those at 0 are removed
- The oldest text is removed
- The new text replaces the most frequent one
! Frequent ones earn more than they pay, so they stay.

? Type the name of the method that empties a Vec, but keeps its memory.
= clear | clear() | .clear()
! So the same buffer is used for each line.

? Why does read limit the length of a line?
- Because longer lines are slower
+ Because otherwise a file without line breaks would be read into memory as a whole
- Because the operating system wants it
! Whoever writes the log from outside must not decide about our memory.

? Why is the hour checked while parsing?
- So that the report looks nicer
+ Because it is later used as an index, and 99 would cause a panic
- Because u8 can not hold 24
! Check values from outside at the door.

? What took most of the time in our measurement?
- The HashMap with the paths
- Writing the report
+ Reading and parsing the lines
! Measure first. Most people guess wrong.
```

## The same idea in other languages

[Python](/programming/python/11-modules-and-packages/) reads a file line by line with `for line in file`, and [Go](/programming/go/15-project-disk-report/) with a `bufio.Scanner`, which has a limit for the length of a line built in (64 kilobytes, as we do). The two methods from steps 3 and 4 are independent of the language. The same report as a Python script took about twelve times as long in our test. For one small log, this does not matter at all. For 14 gigabytes, it is the difference between one minute and a long coffee break.

## Oral questions

1. Which two things make the memory of the naive program grow? (See [Step 1](#step-1-a-log-to-practise-with-and-a-first-try).)
2. How does the histogram find the box of a value? ([Step 3](#step-3-percentiles-in-8-kilobytes))
3. Explain the game with the chairs, and why a frequent name stays. ([Step 4](#step-4-the-most-frequent-paths-with-limited-memory))
4. Which three doors in `read` are closed against bad input? ([Step 5](#step-5-putting-it-together))
5. Why does the report show p99 and not the average? ([Step 6](#step-6-the-night-of-the-23rd))

## Primary sources

- [`BufRead::read_until`](https://doc.rust-lang.org/std/io/trait.BufRead.html#method.read_until) and [`Read::take`](https://doc.rust-lang.org/std/io/trait.Read.html#method.take)
- [HdrHistogram](https://hdrhistogram.github.io/HdrHistogram/): the histogram with growing boxes
- J. Misra, D. Gries: *Finding repeated elements*, Science of Computer Programming 2 (1982)
- [nginx: the format of the log](https://nginx.org/en/docs/http/ngx_http_log_module.html)
- [The Cargo book: examples](https://doc.rust-lang.org/cargo/reference/cargo-targets.html#examples)

```next
win You have read 824 megabytes with the memory of a single photo, and found out what happened in R.'s last night. Stage 4 is done: your code has rooms, bells, guards and clear doors.
hook Your laptop has eight cores. `loglens` used one of them. The other seven were bored. How do you let eight workers write into the same table, without them getting in each other's way?
/programming/rust/#stage-5-concurrency-and-async | Stage 5: Concurrency and async
```
