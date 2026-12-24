---
title: "Project: a health checker"
description: An async service that watches many addresses, tells when one goes down or comes back, shows a status page, and stops gracefully.
sidebar:
  label: "Project: a health checker"
  order: 34
---

*Tested with Rust 1.100.1 (edition 2024) and Tokio 1.55. Time: about 5 hours.*

```story
Monday, seven in the morning. The branch at the airport calls: "Since yesterday noon, nobody has been able to order." Since **yesterday noon**.
"Nobody told us", says Ben. "The computer knew it", says Ada. "It had simply not been asked."
On Wednesday, Ben's little script is running, which asks every ten seconds. On Thursday night, it sends 212 messages: "down", "up", "down", "up". The Wi-Fi at the harbour has a loose contact. On Friday, Ben switches off his telephone.
"A guard who always shouts is as useless as one who sleeps", says Zoë. "Build a good one."
```

```guess
? Your guard asks an address every 10 seconds. How often in a row should it fail before the guard wakes somebody up?
- Once, every second counts
+ About three times
- Thirty times
! A single failure is usually a lost packet. Three in a row are no accident any more, and you know it after 30 seconds. Nearly all large systems (load balancers, Kubernetes) work like this, and also have a second number for the way back.
```

## What you build

A service `watchman`:

```text
watchman CONFIG LISTEN_ADDRESS
```

The configuration has one line per address: name, seconds between two checks, address.

```text
# name   every  address
shop     10     http://shop.example/health
till     5      tcp://10.0.0.7:9000
```

The demands on it, which come from real operation:

- Hundreds of addresses, without starting all checks in the same moment.
- Each check has a time limit. At most 50 run at the same time.
- A message only for **changes**: down after 3 failures in a row, up after 2 successes.
- A status page for the browser that shows the newest state.
- With SIGTERM or Ctrl+C, it stops politely, and never takes longer than 10 seconds.

```mermaid
flowchart LR
  C["config"] --> W1["watch_one<br/>shop"]
  C --> W2["watch_one<br/>till"]
  C --> W3["watch_one<br/>..."]
  S(["Semaphore<br/>50 tickets"]) -.-> W1
  S -.-> W2
  W1 -->|"mpsc: Report"| Q["collect<br/>owns all states"]
  W2 --> Q
  W3 --> Q
  Q -->|"mpsc: Event"| M["main<br/>prints messages"]
  Q -->|"watch: newest overview"| P["page<br/>web server"]
  G["browser"] --> P
```

## What you practise

- One task per address, limits, time limits ([Tokio](/programming/rust/32-tokio/))
- An owner for the state instead of a lock, `mpsc` and `watch`
- Graceful stop with a token and a tracker ([Async in depth](/programming/rust/33-async-in-depth/))
- Keeping the logic free of network and clock, so that it can be tested
- Tests against a real little server

The skeleton with all tests is in the lab: `./34-project-health-checker/setup.sh`.

:::tip[How to work with this page]
Go step by step, and look at the picture above again and again. Each step has its own tests: `cargo test state`, `cargo test config`, and so on. If you are stuck for more than 20 minutes, read the solution of this step, close it, and write it from memory.
:::

## Step 1: the decision, without network and without clock

```bash
cargo new watchman -q
cd watchman
cargo add anyhow -q
cargo add tokio --features full -q
cargo add tokio-util --features rt -q
cargo add --dev tokio --features test-util -q
```

**Task:** a type `State` that takes in results (`true` or `false`), and says when the health changes. No network, no time, no async. This is the heart of the service, and it fits on one page.

**Think first:** which cases are there? One failure among successes. Three failures. Failures that continue: only **one** message. And at the very beginning, when nothing is known yet?

```rust title="src/state.rs"
//! Decides when an address counts as down. Pure logic, without network and clock.

/// After so many failures in a row, an address counts as down.
pub const FAILURES: u32 = 3;
/// After so many successes in a row, it counts as up again.
pub const SUCCESSES: u32 = 2;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Health {
    Unknown,
    Up,
    Down,
}

#[derive(Debug, Clone, PartialEq)]
pub struct State {
    pub health: Health,
    /// How many results in a row have spoken against `health`.
    against: u32,
}

impl Default for State {
    fn default() -> Self {
        Self {
            health: Health::Unknown,
            against: 0,
        }
    }
}

impl State {
    /// Takes in a result. Gives the new health if it has changed.
    pub fn add(&mut self, ok: bool) -> Option<Health> {
        let (seen, needed) = if ok {
            (Health::Up, SUCCESSES)
        } else {
            (Health::Down, FAILURES)
        };
        if seen == self.health {
            self.against = 0;
            return None;
        }
        self.against += 1;
        // At the beginning, one single success is enough.
        let first = self.health == Health::Unknown && ok;
        if self.against >= needed || first {
            *self = Self {
                health: seen,
                against: 0,
            };
            return Some(seen);
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// `+` is a good result, `-` a bad one. Gives all changes.
    fn play(results: &str) -> Vec<Health> {
        let mut state = State::default();
        results
            .chars()
            .filter_map(|c| state.add(c == '+'))
            .collect()
    }

    #[test]
    fn one_failure_is_no_alarm() {
        assert_eq!(play("+--+-+--+"), [Health::Up]);
    }

    #[test]
    fn three_in_a_row_are_an_alarm() {
        assert_eq!(play("+---"), [Health::Up, Health::Down]);
        assert_eq!(play("---"), [Health::Down]);
        assert_eq!(
            play("+-------"),
            [Health::Up, Health::Down],
            "only one message"
        );
    }

    #[test]
    fn comes_back_after_two() {
        assert_eq!(play("---+-+-"), [Health::Down]);
        assert_eq!(play("---+-++"), [Health::Down, Health::Up]);
    }
}
```

```rust title="src/lib.rs"
//! Watches many addresses, and tells when one goes down or comes back.

pub mod state;
```

```bash
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

```boxes
title Results of the checks (+ good, - failed), and what the guard makes of them
row Result
seg + | | green
seg - | | red
seg + | | green
seg - | | red
seg - | | red
seg - | | red
seg - | | red
seg + | | green
seg + | | green
row Health
seg Up | message: up | green | 5
seg Down | after the third: message: down | red | 3
seg Up | | green | 1
```

- `against` counts results that contradict the current health. As soon as one confirms it, the counter is back at 0. So "down, up, down, up" never gives an alarm.
- Two different numbers for the two directions are called **hysteresis**. A heating thermostat does the same, so that it does not click all the time.
- `play("+---")` is a tiny language for the tests. It costs three lines, and now each case is one line that you can read aloud.

## Step 2: the configuration

**Task:** read the file, and collect **all** mistakes instead of stopping at the first one. Whoever has made three typing mistakes wants to know three.

```rust title="src/config.rs"
//! Reads the list of addresses.

use std::time::Duration;

#[derive(Debug, Clone, PartialEq)]
pub enum Kind {
    /// Only connect: is somebody there?
    Tcp,
    /// Also ask for this path, and expect a status from 200 to 399.
    Http { path: String },
}

#[derive(Debug, Clone, PartialEq)]
pub struct Target {
    pub name: String,
    /// `host:port`
    pub address: String,
    pub kind: Kind,
    pub every: Duration,
}

/// One line per address: `NAME SECONDS tcp://HOST:PORT` or `NAME SECONDS http://HOST[:PORT]/PATH`.
/// Empty lines and lines with `#` are skipped. Gives all mistakes at once.
pub fn parse(text: &str) -> Result<Vec<Target>, Vec<String>> {
    let mut targets = Vec::new();
    let mut mistakes = Vec::new();
    for (number, line) in (1..).zip(text.lines()) {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        match parse_line(line) {
            Ok(target) => targets.push(target),
            Err(problem) => mistakes.push(format!("line {number}: {problem}")),
        }
    }
    if mistakes.is_empty() {
        Ok(targets)
    } else {
        Err(mistakes)
    }
}

fn parse_line(line: &str) -> Result<Target, String> {
    let words: Vec<_> = line.split_whitespace().collect();
    let [name, seconds, url] = words[..] else {
        return Err("expected NAME SECONDS URL".into());
    };
    let every = match seconds.parse() {
        Ok(n @ 1..=86_400) => Duration::from_secs(n),
        _ => return Err(format!("bad number of seconds {seconds:?}")),
    };
    let (address, kind) = if let Some(address) = url.strip_prefix("tcp://") {
        (address.to_string(), Kind::Tcp)
    } else if let Some(rest) = url.strip_prefix("http://") {
        let (host, path) = rest.split_once('/').unwrap_or((rest, ""));
        let port = if host.contains(':') { "" } else { ":80" };
        let path = format!("/{path}");
        (format!("{host}{port}"), Kind::Http { path })
    } else {
        return Err(format!("unknown kind of address {url:?}"));
    };
    if !address.contains(':') {
        return Err(format!("the port is missing in {url:?}"));
    }
    Ok(Target {
        name: name.into(),
        address,
        kind,
        every,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn good_lines() {
        let text = "# the café\n\nshop 30 http://shop.example/health\ntill 5 tcp://10.0.0.7:9000\n";
        let targets = parse(text).expect("all lines are good");
        let path = "/health".to_string();
        assert_eq!(targets[0].address, "shop.example:80");
        assert_eq!(targets[0].kind, Kind::Http { path });
        assert_eq!(targets[1].kind, Kind::Tcp);
        assert_eq!(targets[1].every, Duration::from_secs(5));
    }

    #[test]
    fn all_mistakes_at_once() {
        let text = "shop http://a/\nshop 0 http://a/\ntill 5 tcp://nowhere\nx 5 ftp://a:1";
        let mistakes = parse(text).unwrap_err();
        assert_eq!(mistakes.len(), 4);
        assert!(mistakes[2].starts_with("line 3: the port is missing"));
    }
}
```

- `let [name, seconds, url] = words[..] else { ... }` takes a list apart, but only if it has exactly three parts.
- `Ok(n @ 1..=86_400)` checks the range right away. 0 seconds would make `interval` panic later. Better a good message now.
- `Kind` is an enum with data: a TCP check has no path, so nobody can ask for one by mistake.

## Step 3: one check

**Task:** try one address once, and never take longer than `limit`.

```rust title="src/check.rs"
//! Tries one address once.

use crate::config::{Kind, Target};
use std::time::Duration;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::TcpStream;
use tokio::time::{Instant, timeout};

/// Gives the time that it took, or a short text with the reason.
pub async fn check(target: &Target, limit: Duration) -> Result<Duration, String> {
    let start = Instant::now();
    match timeout(limit, talk(target)).await {
        Ok(Ok(())) => Ok(start.elapsed()),
        Ok(Err(problem)) => Err(problem),
        Err(_) => Err(format!("no answer within {limit:?}")),
    }
}

async fn talk(target: &Target) -> Result<(), String> {
    let connected = TcpStream::connect(&target.address).await;
    let mut stream = connected.map_err(|e| format!("connect: {e}"))?;
    let Kind::Http { path } = &target.kind else {
        return Ok(());
    };
    let host = &target.address;
    let request = format!("GET {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n");
    let sent = stream.write_all(request.as_bytes()).await;
    sent.map_err(|e| format!("send: {e}"))?;

    // Only the first line matters, and it is never longer than this.
    let mut first = String::new();
    let mut reader = BufReader::new(stream.take(1024));
    let read = reader.read_line(&mut first).await;
    read.map_err(|e| format!("read: {e}"))?;
    let status = first.split(' ').nth(1).and_then(|s| s.parse::<u16>().ok());
    match status {
        Some(200..=399) => Ok(()),
        Some(status) => Err(format!("status {status}")),
        None => Err("this is no HTTP".into()),
    }
}
```

- **One** time limit around everything: connecting, sending, reading. If you only limited the connecting, a silent partner could hold you for ever. (This is what the break-fix scenario is about.)
- `take(1024)`: nobody can fill our memory with a first line without an end.
- The errors are short texts, since only people read them. The program itself only needs "good or not".
- Why by hand and not with an HTTP crate? For learning, and because we need only the status line. `https://` cannot be done like this. The page about HTTP clients in stage 6 shows the proper way.

`cargo test` for this step comes in step 6, together with a little server.

## Step 4: one task per address, and one that knows everything

**Task:** `start` sets everything in motion and gives back two receivers: one for changes, one for the newest overview.

```rust title="src/watch.rs"
//! One task per address, and one that collects all news.

use crate::check::check;
use crate::config::Target;
use crate::state::{Health, State};
use std::collections::BTreeMap;
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::{Semaphore, mpsc, watch};
use tokio::time::{MissedTickBehavior, interval, sleep};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;

#[derive(Debug, Clone)]
pub struct Settings {
    /// Time limit for one check.
    pub limit: Duration,
    /// So many checks may run at the same time.
    pub at_once: usize,
}

/// A change that is worth a message.
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    pub name: String,
    pub health: Health,
    pub reason: String,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Entry {
    pub health: Health,
    pub last: String,
}

/// The newest state of all addresses, for the status page.
pub type Overview = BTreeMap<String, Entry>;

struct Report {
    name: String,
    result: Result<Duration, String>,
}

/// Starts everything. The channel of events ends when the last check has ended.
pub fn start(
    targets: Vec<Target>,
    settings: &Settings,
    stop: &CancellationToken,
    tasks: &TaskTracker,
) -> (mpsc::Receiver<Event>, watch::Receiver<Overview>) {
    let tickets = Arc::new(Semaphore::new(settings.at_once.max(1)));
    let (reports, incoming) = mpsc::channel(64);
    let count = targets.len() as u32;
    for (n, target) in (0..).zip(targets) {
        // Spread the first checks over the interval, so that not all of them start together.
        let first = target.every * n / count.max(1);
        let work = watch_one(
            target,
            first,
            settings.limit,
            Arc::clone(&tickets),
            reports.clone(),
        );
        let stop = stop.clone();
        tasks.spawn(async move { stop.run_until_cancelled(work).await });
    }
    let (events, news) = mpsc::channel(64);
    let (overview, page) = watch::channel(Overview::new());
    tasks.spawn(collect(incoming, events, overview));
    (news, page)
}

async fn watch_one(
    target: Target,
    first: Duration,
    limit: Duration,
    tickets: Arc<Semaphore>,
    reports: mpsc::Sender<Report>,
) {
    sleep(first).await;
    let mut clock = interval(target.every);
    clock.set_missed_tick_behavior(MissedTickBehavior::Delay);
    loop {
        clock.tick().await;
        let ticket = tickets.acquire().await.expect("never closed");
        let result = check(&target, limit).await;
        drop(ticket);
        let name = target.name.clone();
        if reports.send(Report { name, result }).await.is_err() {
            return;
        }
    }
}

/// Owns all states alone, so there is no lock.
async fn collect(
    mut reports: mpsc::Receiver<Report>,
    events: mpsc::Sender<Event>,
    overview: watch::Sender<Overview>,
) {
    let mut states: BTreeMap<String, State> = BTreeMap::new();
    while let Some(Report { name, result }) = reports.recv().await {
        let state = states.entry(name.clone()).or_default();
        let changed = state.add(result.is_ok());
        let last = match result {
            Ok(took) => format!("{} ms", took.as_millis()),
            Err(problem) => problem,
        };
        let entry = Entry {
            health: state.health,
            last: last.clone(),
        };
        overview.send_modify(|all| {
            all.insert(name.clone(), entry);
        });
        if let Some(health) = changed {
            let event = Event {
                name,
                health,
                reason: last,
            };
            if events.send(event).await.is_err() {
                return;
            }
        }
    }
}
```

Look for these five decisions:

1. **`first`:** 300 addresses with 10 seconds each would all begin at the same moment, and every 10 seconds again. Spread out, there is one every 33 milliseconds. (In large systems, one adds chance to it, *jitter*.)
2. **The ticket is taken after the tick** and given back before `send`. Whoever waits for a slow collector must not block the checks of others.
3. **`MissedTickBehavior::Delay`:** if a check has taken long, there is no volley of late ones.
4. **`collect` owns the states.** No `Mutex` anywhere. And `watch` always holds only the newest overview: the page never sees a queue of old ones.
5. **The end:** only `watch_one` listens to the stop signal, by way of `run_until_cancelled`. When all of them are gone, all `reports` senders are gone, so `collect` ends, so `events` ends. The stop flows through the whole system by itself.

May `watch_one` be cut off at each `.await`? Yes: a check that is not finished has changed nothing in the world. This is the question from the page before, and we have written down the answer.

## Step 5: the status page and main

**Task:** a small web server. All guests get the same text. Think of silent guests, and of too many guests.

```rust title="src/page.rs"
//! A tiny web server with the status page.

use crate::state::Health;
use crate::watch::Overview;
use std::io;
use std::sync::Arc;
use std::time::Duration;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{Semaphore, watch};
use tokio::time::{sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;

/// So many guests at most. Everybody else waits at the door.
const GUESTS: usize = 100;
/// A guest who says nothing must go after this time.
const PATIENCE: Duration = Duration::from_secs(5);

pub async fn serve(
    listener: TcpListener,
    overview: watch::Receiver<Overview>,
    stop: CancellationToken,
    tasks: TaskTracker,
) {
    let seats = Arc::new(Semaphore::new(GUESTS));
    loop {
        let seat = Arc::clone(&seats).acquire_owned().await;
        let accepted = tokio::select! {
            () = stop.cancelled() => return,
            accepted = listener.accept() => accepted,
        };
        match accepted {
            Ok((stream, _)) => {
                let text = render(&overview.borrow());
                tasks.spawn(async move {
                    let _ = timeout(PATIENCE, answer(stream, text)).await;
                    drop(seat);
                });
            }
            // For example: too many open files. Take a breath instead of trying in circles.
            Err(problem) => {
                eprintln!("accept: {problem}");
                sleep(Duration::from_millis(100)).await;
            }
        }
    }
}

async fn answer(mut stream: TcpStream, text: String) -> io::Result<()> {
    let (reader, mut writer) = stream.split();
    let mut lines = BufReader::new(reader.take(8 * 1024)).lines();
    // Read the request up to the empty line. We answer the same to everybody.
    while lines.next_line().await?.is_some_and(|l| !l.is_empty()) {}
    let head = format!(
        "HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
        text.len()
    );
    writer.write_all(head.as_bytes()).await?;
    writer.write_all(text.as_bytes()).await?;
    writer.shutdown().await
}

fn render(overview: &Overview) -> String {
    let down = overview
        .values()
        .filter(|e| e.health == Health::Down)
        .count();
    let mut text = format!("{} addresses, {down} down\n", overview.len());
    for (name, entry) in overview {
        let health = format!("{:?}", entry.health);
        text += &format!("{health:<8} {name:<12} {}\n", entry.last);
    }
    text
}
```

```rust title="src/main.rs"
use anyhow::Context;
use std::time::Duration;
use tokio::net::TcpListener;
use tokio::signal::unix::{SignalKind, signal};
use tokio::time::timeout;
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;
use watchman::watch::Settings;
use watchman::{config, page, watch};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [file, address] = args.as_slice() else {
        anyhow::bail!("usage: watchman CONFIG LISTEN_ADDRESS");
    };
    let text = std::fs::read_to_string(file).with_context(|| file.clone())?;
    let targets = config::parse(&text).map_err(|m| anyhow::anyhow!(m.join("\n")))?;
    let listener = TcpListener::bind(address)
        .await
        .with_context(|| address.clone())?;
    println!(
        "watching {} addresses, page on http://{}",
        targets.len(),
        listener.local_addr()?
    );

    let settings = Settings {
        limit: Duration::from_secs(2),
        at_once: 50,
    };
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let (mut news, overview) = watch::start(targets, &settings, &stop, &tasks);
    tasks.spawn(page::serve(listener, overview, stop.clone(), tasks.clone()));

    let mut term = signal(SignalKind::terminate())?;
    loop {
        tokio::select! {
            event = news.recv() => match event {
                Some(event) => println!("{} is {:?}: {}", event.name, event.health, event.reason),
                None => break,
            },
            _ = term.recv() => break,
            _ = tokio::signal::ctrl_c() => break,
        }
    }
    println!("stopping");
    stop.cancel();
    tasks.close();
    while let Some(event) = news.recv().await {
        println!("{} is {:?}: {}", event.name, event.health, event.reason);
    }
    match timeout(Duration::from_secs(10), tasks.wait()).await {
        Ok(()) => println!("good night"),
        Err(_) => println!("{} tasks did not finish in time", tasks.len()),
    }
    Ok(())
}
```

```rust title="src/lib.rs"
//! Watches many addresses, and tells when one goes down or comes back.

pub mod check;
pub mod config;
pub mod page;
pub mod state;
pub mod watch;
```

- `Content-Length` says how long the text is, `Connection: close` that we hang up afterwards. The empty line (`\r\n\r\n`) separates head and text. More is not needed for a browser to be satisfied.
- `overview.borrow()` is a look at the newest value. It holds a lock in reading mode. So we make the text at once and let go of it, **before** the next `.await`.
- The pause after a failed `accept`: with "too many open files", `accept` fails at once again and again. Without a pause, that would be a loop with 100 percent load, exactly at the moment when the system is already in trouble.
- `main` still prints the last messages after `cancel()`, and only then waits for the tasks. If nobody emptied the channel, `collect` could get stuck at a full one.

## Step 6: tests against a real server

The unit tests check the logic. Does everything also work together? For this, the test starts a tiny web server whose answer we can switch: 200, 503, or silence.

```rust title="tests/service.rs"
use std::sync::Arc;
use std::sync::atomic::{AtomicU16, AtomicUsize, Ordering::SeqCst};
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::{sleep, timeout};
use tokio_util::sync::CancellationToken;
use tokio_util::task::TaskTracker;
use watchman::config::{Kind, Target};
use watchman::state::Health;
use watchman::watch::{Event, Settings, start};
use watchman::{check::check, page};

/// A service for tests, whose answer can be switched.
struct Service {
    address: String,
    status: Arc<AtomicU16>,
    most_guests: Arc<AtomicUsize>,
}

async fn service(delay: Duration) -> Service {
    let listener = TcpListener::bind("127.0.0.1:0").await.expect("a free port");
    let address = listener.local_addr().expect("an address").to_string();
    let status = Arc::new(AtomicU16::new(200));
    let (now, most) = (Arc::new(AtomicUsize::new(0)), Arc::new(AtomicUsize::new(0)));
    let (inside, highest) = (Arc::clone(&status), Arc::clone(&most));
    tokio::spawn(async move {
        while let Ok((mut stream, _)) = listener.accept().await {
            let (status, now, most) = (Arc::clone(&inside), Arc::clone(&now), Arc::clone(&highest));
            tokio::spawn(async move {
                most.fetch_max(now.fetch_add(1, SeqCst) + 1, SeqCst);
                let _ = stream.read(&mut [0; 1024]).await;
                sleep(delay).await;
                now.fetch_sub(1, SeqCst);
                let answer = format!("HTTP/1.1 {} X\r\n\r\n", status.load(SeqCst));
                let _ = stream.write_all(answer.as_bytes()).await;
            });
        }
    });
    Service {
        address,
        status,
        most_guests: most,
    }
}

fn target(name: &str, address: &str) -> Target {
    Target {
        name: name.into(),
        address: address.into(),
        kind: Kind::Http {
            path: "/health".into(),
        },
        every: Duration::from_millis(20),
    }
}

const SETTINGS: Settings = Settings {
    limit: Duration::from_millis(200),
    at_once: 50,
};

#[tokio::test]
async fn single_checks() {
    let quick = service(Duration::ZERO).await;
    let shop = target("shop", &quick.address);
    assert!(check(&shop, SETTINGS.limit).await.is_ok());
    quick.status.store(503, SeqCst);
    assert_eq!(check(&shop, SETTINGS.limit).await, Err("status 503".into()));

    let slow = service(Duration::from_secs(60)).await;
    let result = check(&target("slow", &slow.address), Duration::from_millis(50)).await;
    assert_eq!(result, Err("no answer within 50ms".into()));

    let nobody = check(&target("nobody", "127.0.0.1:1"), SETTINGS.limit).await;
    assert!(nobody.is_err_and(|e| e.starts_with("connect: ")));
}

#[tokio::test]
async fn tells_every_change_once_and_stops() {
    let shop = service(Duration::ZERO).await;
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let (mut news, overview) = start(
        vec![target("shop", &shop.address)],
        &SETTINGS,
        &stop,
        &tasks,
    );

    let health = |event: Option<Event>| event.map(|e| e.health);
    assert_eq!(health(news.recv().await), Some(Health::Up));
    shop.status.store(500, SeqCst);
    let down = news.recv().await.expect("an event");
    assert_eq!(
        (down.health, down.reason.as_str()),
        (Health::Down, "status 500")
    );
    assert_eq!(overview.borrow()["shop"].health, Health::Down);
    shop.status.store(200, SeqCst);
    assert_eq!(health(news.recv().await), Some(Health::Up));

    stop.cancel();
    tasks.close();
    assert_eq!(news.recv().await, None);
    let stopped = timeout(Duration::from_secs(2), tasks.wait()).await;
    assert!(stopped.is_ok(), "all tasks must end");
}

#[tokio::test]
async fn never_more_checks_than_allowed() {
    let shop = service(Duration::from_millis(10)).await;
    let targets = (0..40)
        .map(|n| target(&format!("t{n}"), &shop.address))
        .collect();
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let settings = Settings {
        at_once: 5,
        ..SETTINGS
    };
    let _news = start(targets, &settings, &stop, &tasks);
    sleep(Duration::from_millis(300)).await;
    stop.cancel();
    let most = shop.most_guests.load(SeqCst);
    assert!((2..=6).contains(&most), "{most} at the same time");
}

#[tokio::test]
async fn shows_the_page() {
    let shop = service(Duration::ZERO).await;
    let listener = TcpListener::bind("127.0.0.1:0").await.expect("a free port");
    let address = listener.local_addr().expect("an address");
    let (stop, tasks) = (CancellationToken::new(), TaskTracker::new());
    let (mut news, overview) = start(
        vec![target("shop", &shop.address)],
        &SETTINGS,
        &stop,
        &tasks,
    );
    tasks.spawn(page::serve(listener, overview, stop.clone(), tasks.clone()));
    news.recv().await.expect("the shop comes up");

    let _silent_guest = TcpStream::connect(address).await.expect("connects");
    let mut guest = TcpStream::connect(address).await.expect("connects");
    guest
        .write_all(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        .await
        .expect("sends");
    let mut answer = String::new();
    guest.read_to_string(&mut answer).await.expect("reads");
    assert!(answer.starts_with("HTTP/1.1 200 OK"));
    assert!(
        answer.contains("1 addresses, 0 down\nUp       shop"),
        "{answer}"
    );
    stop.cancel();
}
```

```bash
cargo clippy -q --all-targets
cargo test -q 2>&1 | grep result
```

```text title="Example run"
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.30s
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

Each test uses port 0, so they can all run at the same time. And no test sleeps "to be on the safe side": they wait for events (`news.recv()`).

## Step 7: a real run

Two web servers with Python (it is on every Ubuntu), one of which will die:

```bash
mkdir -p www && echo fine > www/health
(cd www && exec python3 -m http.server 8101 2> /dev/null) &
SHOP=$!
(cd www && exec python3 -m http.server 8102 2> /dev/null) &
BAR=$!
sleep 1

cat > watch.conf << 'END'
# name  every  address
shop    1      http://127.0.0.1:8101/health
bar     1      http://127.0.0.1:8102/health
wrong   1      http://127.0.0.1:8102/nothing
till    1      tcp://127.0.0.1:8999
END

cargo build -q --release
./target/release/watchman watch.conf 127.0.0.1:8100 > log.txt &
WATCH=$!
sleep 4
kill $SHOP
sleep 4
curl -s http://127.0.0.1:8100/
kill $WATCH
wait $WATCH
kill $BAR
echo "--- the log:"
cat log.txt
```

```text title="Example run"
4 addresses, 3 down
Up       bar          1 ms
Down     shop         connect: Connection refused (os error 111)
Down     till         connect: Connection refused (os error 111)
Down     wrong        status 404
--- the log:
watching 4 addresses, page on http://127.0.0.1:8100
shop is Up: 11 ms
bar is Up: 6 ms
wrong is Down: status 404
till is Down: connect: Connection refused (os error 111)
shop is Down: connect: Connection refused (os error 111)
stopping
good night
```

- `&` starts a program in the background, and `$!` is its process number.
- `curl` shows the page: which ones are down, and the last reason.
- `kill` sends SIGTERM, the same signal as systemd or Kubernetes.
- In the log, there is exactly one line for each change. That is a guard whom you can leave switched on.

And how many addresses can it handle? In our test, 2,000 addresses with a check every second needed about 20 percent of one core and 11 megabytes of memory.

## Troubleshooting

| You see | Reason |
| --- | --- |
| After Ctrl+C, it hangs | A sender still lives. Do you drop the original `reports` in `start`? Is `tasks.close()` called? |
| `there is no reactor running` | Something from Tokio was used outside of the runtime |
| `period must be non-zero` | `interval` with 0 seconds. Check it in the configuration |
| `Address already in use` | An old run is still alive. `ss -ltnp` shows it |
| All addresses are down at the same time | Then probably your own network is down. See "Make it yours", number 3 |
| `Too many open files` | `ulimit -n` shows the limit. `at_once` must stay clearly below it |

## Make it yours

1. **Jitter:** add a little chance to each interval.
2. **Metrics:** a second path, `/metrics`, with lines such as `up{name="shop"} 1`. Prometheus can read this.
3. **Is it me?** Add an address that must always be reachable. If it is down, report only that, and not 300 alarms.
4. **Reload the configuration** with SIGHUP, without a restart: stop only the tasks whose lines have changed. (`child_token()` helps.)
5. **History:** for each address, the last 50 durations and the p95. You have built the histogram already.
6. **Messages to a chat** with an HTTP request, at most one per minute, and combined into bundles. (Your `collect` from the Tokio lab.)

<details>
<summary>Hints for 3 and 4</summary>

For 3: a special line `self 1 tcp://192.168.1.1:80` (your router). `collect` knows its state, and holds back events as long as it is down.

For 4: keep a `HashMap<Target, CancellationToken>`. After reading the new file: cancel those that are no longer there, start the new ones, and leave the rest alone. `Target` needs `Eq` and `Hash` for this.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./34-project-health-checker/break.sh`, then `~/rust-labs/34-project-health-checker-broken`.

**The message:** "The guard has been silent since Sunday. The status page can be reached, but the numbers no longer change. After a restart, it works for some days."

<details>
<summary>Solution</summary>

1. "Works for some days" sounds like something that is used up slowly. "The page can be reached": so the runtime is alive, and nothing blocks. The checks are standing still.
2. What does each check need? A tick, a **ticket**, and room in the channel. Suspicion: tickets are not coming back.
3. `cargo test` confirms it: with two addresses that accept the connection and then stay silent, and only two tickets, nobody checks the third one any more.
4. In `check.rs`, the time limit is only around `TcpStream::connect`. Whoever connects and then says nothing holds the check, and with it the ticket, for ever. Each such address costs one ticket, until all 50 are gone.
5. Repair: the limit around the **whole** conversation, `timeout(limit, talk(target))`.
6. Lesson: a limited thing (ticket, connection, place) together with an unlimited wait always ends like this. It is only a question of time.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Why does the guard wait for three failures in a row?
- Because the network is too slow
+ So that a single lost packet does not raise an alarm
- Because three tasks are running
! A guard who raises false alarms is switched off.

? What is it called when switching on and switching off have different limits?
= hysteresis
! It prevents constant switching back and forth.

? Why is the decision in state.rs without network and clock?
+ So that each case can be tested in one line, without waiting
- Because async is not allowed in structs
- To save memory
! Logic in the middle, the outside world at the edge.

? Which channel gives the status page the newest overview?
= watch | tokio::sync::watch
! It keeps only the newest value. Old ones do not pile up.

? Why does collect need no Mutex?
- Because it only reads
+ Because this one task alone owns the states
- Because BTreeMap is safe for threads
! The others send it messages.

? Where does the time limit for a check belong?
- Only around the connecting
+ Around the whole conversation
- Around the whole service
! A partner who connects and stays silent would otherwise hold the ticket for ever.

? Why are the first checks spread over the interval?
+ So that not all of them start in the same moment, again and again
- So that the output is sorted
- Because Tokio can only start one task per millisecond
! Load that comes in waves is worse than the same load evenly spread.

? How does collect notice that it should stop?
- By the CancellationToken
- By an error
+ recv gives None when all watch_one tasks are gone
! The stop flows through the channels.

? accept gives the error "too many open files". What does the server do?
- It ends
+ It waits for a moment and tries again
- It tries again at once, as quickly as possible
! At once would mean 100 percent load in the middle of a problem.

? Type the name of the signal with which systemd and Kubernetes ask a service to stop.
= SIGTERM | TERM
! After the time limit, SIGKILL follows, and nobody can react to that.
```

## The same idea in other languages

[Go](/programming/go/26-project-port-checker/) builds something similar with goroutines and a `context`. The parts are the same: a limited number of workers, a time limit for each check, one place that collects. Put the two side by side: in Go, the time limit is handed into each function. In Rust, it is put around the finished future from outside.

## Oral questions

1. Draw the tasks and channels of the service from memory. Who owns what? (See [What you build](#what-you-build).)
2. Follow a stop signal through the whole program. ([Step 4](#step-4-one-task-per-address-and-one-that-knows-everything))
3. Which limits does the service have, and what would happen without each one? ([Step 5](#step-5-the-status-page-and-main))
4. How do you test a service that depends on time and network? ([Step 6](#step-6-tests-against-a-real-server))
5. The guard itself dies. Who notices it? (Think about it. An idea: somebody outside expects a sign of life every minute, a *dead man's switch*.)

## Primary sources

- [Tokio: channels](https://tokio.rs/tokio/tutorial/channels) and [graceful shutdown](https://tokio.rs/tokio/topics/shutdown)
- [RFC 9112: HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112), for the form of request and answer
- [Kubernetes: probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/), with `failureThreshold` and `successThreshold`
- [The Prometheus blackbox exporter](https://github.com/prometheus/blackbox_exporter): the large brother of your guard

```next
win You have built a real service: many tasks, clear owners, limits everywhere, a polite end. Stage 5 is done, and it was the hardest one so far.
hook In stage 6, your programs meet the rest of the world: JSON, databases, metrics, containers. First, a question about manners: why do some command-line tools feel right at once, and others don't?
/programming/rust/#stage-6-tools-and-services | Stage 6: Tools and services
```
