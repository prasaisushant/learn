---
title: "A database server"
description: Build pantry, a small database server that speaks the language of Redis. Reading a protocol from a stream, pipelining, one thread that owns all data, group commit and backpressure, measured with 80,000 safe writes per second.
sidebar:
  label: A database server
  order: 54
---

*Tested with Rust 1.100.1 (edition 2024), Tokio 1.55, redis-cli and redis-benchmark 7.0. Time: about 3 hours with the lab.*

```story
Mira has never let anybody into her pantry except herself. "If two people take from the shelves at the same time, nothing is right afterwards."
On New Year's Day, she sits down in front of it on a stool and opens the hatch in the door. Whoever wants something shouts it in. She fetches it, crosses it out in her book, and hands it out.
"One person for forty cafés?" Ben shakes his head. "She'll be overwhelmed." Ada looks at her watch. "She has just done nineteen orders in one go. She collected the slips, went in once, and wrote it all down with **one** signature. How long does she need for the shelf? One second. And for the signature? A minute."
Ben thinks. "So it isn't Mira who is slow. It's the pen."
```

```guess
? A database server does all reads and writes in **one single thread**, and brings every write to the disk before it answers. How many writes per second does it manage with 50 clients?
- About 50
- About 5,000
+ More than 50,000
! With 50 clients, there are always several writes waiting. All of them share one trip to the disk. You will measure it yourself further down.
```

## The basics first

### A counter in front of the store

The last page built a store: a **library**. It lives inside one program. A **database server** puts a counter in front of it: a program that waits on a network address, and a language that the guests speak.

You could invent your own language. But then nobody would have a client for it. We take the language of **Redis**, one of the most used databases in the world. It is called RESP, it fits on a postcard, and there are clients for each programming language. This is how a request looks on the wire:

```text
*2\r\n
$3\r\n
GET\r\n
$3\r\n
tea\r\n
```

Read it aloud: "Two texts follow. The first one has 3 bytes: GET. The second one has 3 bytes: tea." `\r\n` are the two signs for the end of a line (*carriage return, line feed*), in network texts nearly always both.

And the answers. The first sign says what it is:

| Answer | Meaning |
| --- | --- |
| `+OK\r\n` | A short word |
| `$3\r\n280\r\n` | A text with 3 bytes |
| `$-1\r\n` | Nothing there |
| `:281\r\n` | A number |
| `-ERR unknown command\r\n` | An error |

### Why does the length come first?

You could also separate texts with a special sign, a comma for example. But what if there is a comma in the text? Then you have to mark it, and look for it, sign by sign. If the length stands in front, the reader knows at once how much is coming, and the contents may be **anything**: a picture, a line break, `\r\n` itself.

The price: the reader must **not believe** the length. Whoever is on the other end can write anything there.

:::tip[First visit?]
Read up to "One thread owns everything", including the measurement of the group commit. This is the core. The parser is good practice for later.
:::

## Why this matters

In December 2025, a hole in MongoDB became known, and it was given the name **MongoBleed** (CVE-2025-14847). The server accepts compressed messages. In the message stands how long it will be when it is unpacked. An attacker writes there: "very long", and sends little. The server fetched the large piece of memory, unpacked the little into it, and went on working as if the whole piece were full. In the rest stood what had been there before: contents of other users, passwords, keys. Parts of it came back in the error message.

No password was needed for that. The hole had been there for years, in all versions from 3.6 on. Within a few days, there were programs that used it, and more than 80,000 servers were reachable on the open internet.

One number from outside, not checked. In safe Rust, this kind of hole does not exist: `vec![0; n]` contains zeros, and `slice.get(..n)` counts. But "please reserve 4 GB for me" works in every language. So: check each length, before you do anything with it.

## Objectives

After this page you can:

- read a protocol out of a stream that arrives in any pieces
- use `BytesMut` and `Bytes` to pass on data without copying
- explain why one thread without locks is often faster than many with locks
- build a group commit
- find each place where a guest can take memory from you, and close it
- end a server so that every answer that was promised arrives

## Prerequisites

- [A storage engine](/programming/rust/53-storage-engine/): log, `sync_data`, exchange with `rename`
- [Tokio](/programming/rust/32-tokio/), [Async in depth](/programming/rust/33-async-in-depth/), [Threads and channels](/programming/rust/28-threads-and-channels/)

## Mental model

```scene
title The hatch
a phone 0,0 "Guest A" "3 requests"
b phone 0,1.5 "Guest B" "1 request"
c phone 0,3 "Guest C" "reads slowly"
q list 45,1.5 "Slips" "at most 100"
k person 80,1.5 "Keeper" "owns all data"
d disk 80,3.2 "Log" "one sync"
a -- q
b -- q
c -- q
q -- k
k -- d
step Each guest has their own task. It reads bytes and makes whole requests of them. | a>q "INCR x3" blue; b>q "SET" blue | a,b
step The keeper takes all the slips that are there. Not only one. | q>k "4 requests" orange | k
step He carries them out one after the other, in memory. This takes microseconds. | k>k "" gray | k
step Then he writes all changes into the log, with one sync. This is the slow part, and it is shared. | k>d "one signature" red | d
step Only now does everybody hear "OK". | k>q>a "3 answers" green; q>b "OK" green | a,b
step Guest C does not fetch their answers. Only their own task waits. Nobody else notices. | q>c "..." gray | c
```

The rule in the middle is the most important one: **an answer goes out only when the change is safe.** This also applies to those who only read. Otherwise somebody could see a value that no longer exists after a power cut.

## In depth

### A stream has no messages

A common mistake of beginners with network programs: to believe that one `write` on one side is one `read` on the other. TCP knows only a **stream of bytes**. Two requests can arrive in one piece, or one request in five pieces.

```boxes
title Sent: two requests. Arrived: three pieces.
row Sent
seg SET tea 280 | request 1 | blue | 5
seg GET tea | request 2 | green | 3
row Arrived
seg SET te | read 1 | gray | 2.6
seg a 280, GET | read 2 | gray | 3.9
seg tea | read 3 | gray | 1.5
```

So the reader needs a buffer, and a function with **three** possible answers:

1. Here is a whole request, and so many bytes of it are used up.
2. Not enough yet. Ask me again when more has come.
3. This will never become a request.

In Rust, that is the type `Result<Option<Request>, Nonsense>`. Whoever forgets one of the three has a server that hangs or crashes.

```bash
cargo new pantry -q
cd pantry
cargo add anyhow bytes tokio-util -q
cargo add tokio --features full -q
cargo add --dev rand -q
```

```rust title="src/resp.rs"
//! The language of Redis (RESP 2). A request is a list of texts:
//! *2 CRLF $3 CRLF GET CRLF $3 CRLF tea CRLF
use bytes::{Buf, Bytes, BytesMut};

pub type Request = Vec<Bytes>;

/// All texts together.
pub const LONGEST: usize = 1 << 20;
const MOST_TEXTS: usize = 1000;

#[derive(Debug, PartialEq)]
pub struct Nonsense(pub &'static str);

/// Takes one request out of the buffer. `None`: not everything has arrived yet.
pub fn take(buffer: &mut BytesMut) -> Result<Option<Request>, Nonsense> {
    let Some((ends, length)) = measure(buffer)? else {
        return Ok(None);
    };
    let whole = buffer.split_to(length).freeze();
    Ok(Some(
        ends.into_iter()
            .map(|(start, end)| whole.slice(start..end))
            .collect(),
    ))
}

/// Where each text begins and ends, and how long the whole request is. Copies nothing.
#[allow(clippy::type_complexity)]
fn measure(buffer: &[u8]) -> Result<Option<(Vec<(usize, usize)>, usize)>, Nonsense> {
    let mut rest = buffer;
    let Some(count) = number(&mut rest, b'*')? else {
        return Ok(None);
    };
    if count == 0 || count > MOST_TEXTS {
        return Err(Nonsense("invalid number of texts"));
    }
    let mut places = vec![];
    for _ in 0..count {
        let Some(length) = number(&mut rest, b'$')? else {
            return Ok(None);
        };
        let start = buffer.len() - rest.len();
        if start.saturating_add(length) > LONGEST {
            return Err(Nonsense("request too long"));
        }
        if rest.len() < length + 2 {
            return Ok(None);
        }
        if &rest[length..length + 2] != b"\r\n" {
            return Err(Nonsense("the length does not fit the text"));
        }
        places.push((start, start + length));
        rest.advance(length + 2);
    }
    Ok(Some((places, buffer.len() - rest.len())))
}

/// A sign, a number, CRLF.
fn number(rest: &mut &[u8], sign: u8) -> Result<Option<usize>, Nonsense> {
    let Some(&first) = rest.first() else {
        return Ok(None);
    };
    if first != sign {
        return Err(Nonsense("unexpected sign"));
    }
    // A number needs few digits. Whoever sends more does not mean one.
    let line = &rest[1..rest.len().min(12)];
    let Some(end) = line.windows(2).position(|two| two == b"\r\n") else {
        return if line.len() == 11 {
            Err(Nonsense("number too long"))
        } else {
            Ok(None)
        };
    };
    let digits = str::from_utf8(&line[..end]).map_err(|_| Nonsense("not a number"))?;
    let number = digits.parse().map_err(|_| Nonsense("not a number"))?;
    rest.advance(1 + end + 2);
    Ok(Some(number))
}

pub fn write_request(out: &mut Vec<u8>, texts: &[&[u8]]) {
    out.extend(format!("*{}\r\n", texts.len()).bytes());
    texts.iter().for_each(|text| write_text(out, Some(text)));
}

pub fn write_text(out: &mut Vec<u8>, text: Option<&[u8]>) {
    match text {
        None => out.extend(b"$-1\r\n"),
        Some(text) => {
            out.extend(format!("${}\r\n", text.len()).bytes());
            out.extend(text);
            out.extend(b"\r\n");
        }
    }
}

pub fn write_number(out: &mut Vec<u8>, number: i64) {
    out.extend(format!(":{number}\r\n").bytes());
}

pub fn write_ok(out: &mut Vec<u8>, word: &str) {
    out.extend(format!("+{word}\r\n").bytes());
}

pub fn write_error(out: &mut Vec<u8>, text: &str) {
    out.extend(format!("-ERR {text}\r\n").bytes());
}

#[cfg(test)]
mod tests {
    use super::*;
    use rand::{RngExt, SeedableRng, rngs::StdRng};

    #[test]
    fn however_it_is_cut_the_result_is_the_same() {
        let mut bytes = vec![];
        write_request(&mut bytes, &[b"SET", b"tea", b"2\r\n80"]);
        write_request(&mut bytes, &[b"GET", b""]);
        for cut in 0..=bytes.len() {
            let (mut buffer, mut seen) = (BytesMut::new(), vec![]);
            for part in [&bytes[..cut], &bytes[cut..]] {
                buffer.extend_from_slice(part);
                while let Some(request) = take(&mut buffer).unwrap() {
                    seen.push(request);
                }
            }
            assert_eq!(
                seen,
                [vec!["SET", "tea", "2\r\n80"], vec!["GET", ""]],
                "cut after {cut}"
            );
        }
    }

    #[test]
    fn nonsense_is_refused_early() {
        for bytes in [
            "hello",
            "*-1\r\n",
            "*0\r\n",
            "*99999999999999",
            "*1\r\n$999999999\r\n",
            "*1\r\n$1\r\nabc",
            "*1\r\n:1\r\n",
        ] {
            assert!(take(&mut bytes.as_bytes().into()).is_err(), "{bytes:?}");
        }
    }

    #[test]
    fn random_bytes_never_panic() {
        let mut rng = StdRng::seed_from_u64(1);
        for _ in 0..200_000 {
            let length = rng.random_range(0..20);
            let bytes: Vec<u8> = (0..length)
                .map(|_| b"*$\r\n0123a-"[rng.random_range(0..10)])
                .collect();
            let _ = take(&mut bytes.as_slice().into());
        }
    }
}
```

- **`BytesMut`** (from the crate `bytes`) is a buffer that grows at the back and is cut off at the front. `split_to(n)` separates the first `n` bytes **without copying**: both parts point into the same memory.
- **`freeze()`** makes a `Bytes` of it: unchangeable, and shared, like an `Arc<[u8]>` with a section. `whole.slice(5..8)` is again only a pointer. So a request with ten texts needs not a single copy.
- **`measure` first looks at everything**, and only then something is taken out of the buffer. "Not enough yet" must not change anything.
- **Limits everywhere:** the number of texts, the length of all together, even the number of digits. The number of bytes that a guest can make us keep is therefore known: a bit more than 1 MB.

The three tests at the end are the usual ones for each parser: cut at **every** place, known nonsense, and 200,000 times random rubbish. The last one should rather come from a real fuzzer, see [Testing](/programming/rust/24-testing/).

### One thread owns everything

Now the data. The obvious way is `Arc<Mutex<HashMap>>`. It works. But think about what happens during writing: the lock must be held until the `sync` is through, and that takes a thousand times longer than the change itself. Everybody waits for one.

The other way: the data belong to **one** thread. Nobody else can even reach them. Whoever wants something sends a message with a way back:

```mermaid
flowchart TD
  A["Task of guest A"] -->|"Job { requests, answer }"| C["mpsc channel<br/>at most 100"]
  B["Task of guest B"] --> C
  C --> K["Keeper thread<br/>HashMap, no lock"]
  K -->|"oneshot"| A
  K -->|"oneshot"| B
```

This pattern is called an **actor**. It has a great side effect: everything happens strictly one after the other. `INCR` reads and writes, and nobody can come in between. No data races, no deadlocks, nothing to think about. Redis itself works like this.

```rust title="src/keeper.rs"
//! One thread owns all data. It alone reads and changes it, one request after the other.
use crate::resp::{self, Request};
use anyhow::{Context, bail};
use bytes::{Bytes, BytesMut};
use std::collections::HashMap;
use std::fs::{self, File, OpenOptions};
use std::io::Write;
use std::path::Path;
use tokio::sync::{mpsc, oneshot};

/// Some requests of one guest, and the way back for all answers together.
pub struct Job {
    pub requests: Vec<Request>,
    pub answer: oneshot::Sender<Answer>,
}

pub struct Answer {
    pub bytes: Vec<u8>,
    /// For these there was no room any more. Please ask again when the bytes are gone.
    pub rest: Vec<Request>,
}

/// When so many bytes have been collected for one guest, it is enough for now.
const LARGE: usize = 1 << 20;

pub struct Keeper {
    data: HashMap<Bytes, Bytes>,
    log: File,
}

impl Keeper {
    pub fn open(path: &Path) -> anyhow::Result<Self> {
        let mut data = HashMap::new();
        if path.exists() {
            let mut buffer = BytesMut::from(fs::read(path)?.as_slice());
            let whole = buffer.len();
            loop {
                match resp::take(&mut buffer) {
                    Ok(Some(request)) => match request.as_slice() {
                        // `copy_from_slice`: otherwise each small key keeps the whole file in memory.
                        [name, key, value] if name == "SET" => {
                            data.insert(Bytes::copy_from_slice(key), Bytes::copy_from_slice(value));
                        }
                        [name, key] if name == "DEL" => drop(data.remove(key)),
                        _ => bail!("{}: unknown entry", path.display()),
                    },
                    Ok(None) => break, // the end, or torn off by a power cut
                    Err(error) => bail!(
                        "{} is damaged at byte {}: {}",
                        path.display(),
                        whole - buffer.len(),
                        error.0
                    ),
                }
            }
        }
        // A new file with only what is still valid, exchanged in one step.
        let new = path.with_extension("new");
        let mut bytes = vec![];
        for (key, value) in &data {
            resp::write_request(&mut bytes, &[b"SET", key, value]);
        }
        fs::write(&new, bytes)?;
        File::open(&new)?.sync_all()?;
        fs::rename(&new, path)?;
        let folder = path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."));
        File::open(folder)?.sync_all()?;
        let log = OpenOptions::new().append(true).open(path)?;
        Ok(Keeper { data, log })
    }

    /// Runs until nobody can send any more.
    pub fn run(mut self, mut jobs: mpsc::Receiver<Job>) -> anyhow::Result<()> {
        let (mut group, mut log) = (vec![], vec![]);
        // Waits for one job, and takes along everything else that is already there.
        while jobs.blocking_recv_many(&mut group, 1000) > 0 {
            let mut answers = vec![];
            for job in group.drain(..) {
                let (mut bytes, mut requests) = (vec![], job.requests.into_iter());
                while bytes.len() < LARGE
                    && let Some(request) = requests.next()
                {
                    self.carry_out(&request, &mut bytes, &mut log);
                }
                answers.push((
                    job.answer,
                    Answer {
                        bytes,
                        rest: requests.collect(),
                    },
                ));
            }
            if !log.is_empty() {
                self.log.write_all(&log).context("writing the log")?;
                self.log.sync_data().context("syncing the log")?;
                log.clear();
            }
            // Only now may anybody hear about it.
            for (guest, answer) in answers {
                let _ = guest.send(answer); // the guest may have left
            }
        }
        Ok(())
    }

    fn carry_out(&mut self, request: &[Bytes], out: &mut Vec<u8>, log: &mut Vec<u8>) {
        let name = request[0].to_ascii_uppercase();
        match (name.as_slice(), &request[1..]) {
            (b"PING", []) => resp::write_ok(out, "PONG"),
            (b"GET", [key]) => resp::write_text(out, self.data.get(key).map(|value| &value[..])),
            (b"SET", [key, value]) => {
                self.set(key, Bytes::copy_from_slice(value), log);
                resp::write_ok(out, "OK");
            }
            (b"DEL", keys @ [_, ..]) => {
                let mut count = 0;
                for key in keys {
                    if self.data.remove(key).is_some() {
                        resp::write_request(log, &[b"DEL", key]);
                        count += 1;
                    }
                }
                resp::write_number(out, count);
            }
            (b"INCR", [key]) => {
                let old = self.data.get(key).map_or(Some(0), |value| {
                    str::from_utf8(value).ok()?.parse::<i64>().ok()
                });
                match old.and_then(|number| number.checked_add(1)) {
                    Some(new) => {
                        // In the log stands the result, not "one more". So it can be read twice.
                        self.set(key, new.to_string().into(), log);
                        resp::write_number(out, new);
                    }
                    None => resp::write_error(out, "value is not an integer or out of range"),
                }
            }
            (b"DBSIZE", []) => resp::write_number(out, self.data.len() as i64),
            (b"PING" | b"GET" | b"SET" | b"DEL" | b"INCR" | b"DBSIZE", _) => {
                resp::write_error(out, "wrong number of arguments");
            }
            _ => resp::write_error(out, "unknown command"),
        }
    }

    fn set(&mut self, key: &Bytes, value: Bytes, log: &mut Vec<u8>) {
        resp::write_request(log, &[b"SET", key, &value]);
        match self.data.get_mut(key) {
            Some(old) => *old = value,
            None => drop(self.data.insert(Bytes::copy_from_slice(key), value)),
        }
    }
}
```

The heart is `blocking_recv_many`: it waits until **at least one** job is there, and then takes along **all** the others that are already waiting. While the keeper is with the disk, new ones collect. So the groups become larger by themselves the more there is to do. No timer, no setting.

Four more things worth looking at:

- **A real thread, not a task.** `sync_data` blocks. In a Tokio task, it would hold up a thread of the runtime. `blocking_recv_many` is the bridge between both worlds.
- **The log speaks RESP too.** It consists of requests. So reading it is simply: carry out everything once more. (The AOF file of Redis works in this way.) We have saved the checksum here, the price is explained in the exercises.
- **`INCR` is not in the log**, but `SET orders 2000`. A log should contain **results**. If something is carried out twice by accident, nothing happens. The same goes for anything that depends on the clock or on chance.
- **`Bytes::copy_from_slice`** in `set`: here we copy on purpose. A `Bytes` with 3 bytes keeps the **whole** buffer alive that it was cut out of. Without the copy, a small key could hold on to a megabyte. This is the other side of "without copying".

### Backpressure

Where can somebody make us keep more and more?

| Where | Limit |
| --- | --- |
| Guests | `Semaphore`: 1,000 |
| One half request | `LONGEST`: 1 MB |
| Many whole requests of one guest | `PIPELINE`: 1,000 per round. Meanwhile, nothing more is read |
| Jobs in the channel | `WAITING`: 100, then `send` waits |
| Answers | `LARGE`: 1 MB per round |
| A guest who does not read | `PATIENCE`: after 10 seconds, out |
| The data themselves | None! See the exercises |

The line "answers" is the sneaky one. A request with 30 bytes, `GET film`, can have an answer of a megabyte. A thousand of them in one go: a gigabyte of memory for one guest. So the keeper stops after one megabyte, and gives the **remaining requests back**. The task first sends what it has, and only then asks again. If the guest reads slowly, that goes slowly. Nobody else notices.

As long as we do not read, the network buffers fill up, and then the *sender* has to wait. The brake reaches all the way through the network to the guest. That is backpressure, with no additional line of code. The only condition: **never read more than you can carry**.

```rust title="src/lib.rs"
pub mod keeper;
pub mod resp;

use anyhow::Context;
use bytes::BytesMut;
use keeper::{Job, Keeper};
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{Semaphore, mpsc, oneshot};
use tokio::time::timeout;
use tokio_util::sync::CancellationToken;

const MOST_GUESTS: usize = 1000;
/// So many jobs may wait for the keeper. Then the guests have to wait.
const WAITING: usize = 100;
/// So many requests of one guest are done together.
const PIPELINE: usize = 1000;
/// Whoever does not take their answers for this long is thrown out.
const PATIENCE: Duration = Duration::from_secs(10);

/// Runs until `stop`. Then everybody gets the answers to what they have already asked.
pub async fn serve(
    listener: TcpListener,
    path: &Path,
    stop: CancellationToken,
) -> anyhow::Result<()> {
    let keeper = Keeper::open(path)?;
    let (jobs, waiting) = mpsc::channel(WAITING);
    let end = stop.clone();
    let keeper = std::thread::spawn(move || {
        // If the keeper gives up, nobody can be served any more.
        let _end = end.drop_guard();
        keeper.run(waiting)
    });

    let places = Arc::new(Semaphore::new(MOST_GUESTS));
    loop {
        let (place, accepted) = tokio::select! {
            both = async { (places.clone().acquire_owned().await, listener.accept().await) } => both,
            _ = stop.cancelled() => break,
        };
        let (stream, guest) = match accepted {
            Ok(accepted) => accepted,
            Err(error) => {
                eprintln!("nobody can come in: {error}");
                tokio::time::sleep(Duration::from_millis(100)).await;
                continue;
            }
        };
        let (jobs, stop) = (jobs.clone(), stop.clone());
        tokio::spawn(async move {
            if let Err(error) = talk(stream, jobs, stop).await {
                eprintln!("{guest}: {error:#}");
            }
            drop(place);
        });
    }
    // When the last guest has gone, the last sender is gone. Then the keeper ends.
    drop(jobs);
    tokio::task::spawn_blocking(|| keeper.join())
        .await?
        .ok()
        .context("the keeper has panicked")?
}

async fn talk(
    mut stream: TcpStream,
    jobs: mpsc::Sender<Job>,
    stop: CancellationToken,
) -> anyhow::Result<()> {
    stream.set_nodelay(true)?;
    let mut buffer = BytesMut::with_capacity(16 * 1024);
    loop {
        // Everything that has already arrived completely.
        let mut requests = vec![];
        let mut nonsense = None;
        while requests.len() < PIPELINE && nonsense.is_none() {
            match resp::take(&mut buffer) {
                Ok(Some(request)) => requests.push(request),
                Ok(None) => break,
                Err(error) => nonsense = Some(error),
            }
        }
        let quiet = requests.is_empty();
        while !requests.is_empty() {
            let (answer, answered) = oneshot::channel();
            jobs.send(Job { requests, answer })
                .await
                .ok()
                .context("the keeper is gone")?;
            let answer = answered.await.context("the keeper is gone")?;
            timeout(PATIENCE, stream.write_all(&answer.bytes))
                .await
                .context("does not take the answers")??;
            requests = answer.rest;
        }
        if quiet && nonsense.is_none() {
            let read = tokio::select! {
                read = stream.read_buf(&mut buffer) => read?,
                _ = stop.cancelled() => return Ok(()),
            };
            if read == 0 {
                return Ok(());
            }
        }
        if let Some(error) = nonsense {
            let mut out = vec![];
            resp::write_error(&mut out, &format!("Protocol error: {}", error.0));
            timeout(PATIENCE, stream.write_all(&out))
                .await
                .context("does not take the answers")??;
            return Ok(());
        }
    }
}
```

- **`talk`** has a simple order: use up what is in the buffer, and read only when there is not one whole request left in it. If you turn it round (first read, then use up *one*), you get a famous fault: two requests arrive together, one is answered, and the second lies in the buffer until the guest says something again. But they are waiting for the answer. Both wait for ever.
- **`select!` only around the reading.** `read_buf` can be broken off safely: either something has been read, or not. If we also waited for `stop` while writing, half an answer could go out.
- **Ending goes by itself, from the back to the front:** no new guests, the tasks end, with them the last `Sender`, then `blocking_recv_many` gives 0, and the keeper ends.
- **`drop_guard`:** if the keeper dies (disk full), the server ends as well. A server that still accepts guests but can't write any more is worse than none.

## Worked example

```rust title="src/main.rs"
use anyhow::Context;
use std::path::PathBuf;
use tokio::net::TcpListener;
use tokio::signal::unix::{SignalKind, signal};
use tokio_util::sync::CancellationToken;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let mut arguments = std::env::args().skip(1);
    let address = arguments.next().context("usage: pantry ADDRESS FILE")?;
    let path = PathBuf::from(arguments.next().context("usage: pantry ADDRESS FILE")?);
    let listener = TcpListener::bind(&address)
        .await
        .with_context(|| format!("{address} is not free"))?;
    let stop = CancellationToken::new();
    let mut end = signal(SignalKind::terminate())?;
    let ending = stop.clone();
    tokio::spawn(async move {
        tokio::select! { _ = end.recv() => {}, _ = tokio::signal::ctrl_c() => {} }
        ending.cancel();
    });
    println!("open at {address}");
    pantry::serve(listener, &path, stop).await?;
    println!("closed");
    Ok(())
}
```

```bash
cargo build -q --release
```

Now the great moment. We take the **real** client of Redis (`sudo apt install redis-tools`). `-p` is the port:

```bash
target/release/pantry 127.0.0.1:7379 pantry.log > /dev/null & server=$!
sleep 0.3
redis-cli -p 7379 SET tea 280
redis-cli -p 7379 INCR tea
redis-cli -p 7379 GET tea
redis-cli -p 7379 GET milk
redis-cli -p 7379 DANCE
kill -9 $server; wait $server 2> /dev/null

echo "--- killed, and started again"
target/release/pantry 127.0.0.1:7379 pantry.log > /dev/null & server=$!
sleep 0.3
redis-cli -p 7379 GET tea
cat pantry.log
kill $server; wait
```

```text
OK
281
281

ERR unknown command

--- killed, and started again
281
*3
$3
SET
$3
tea
$3
281
```

The empty line is the answer to `GET milk`: nothing there. (If you type it into a terminal yourself, `redis-cli` writes `(nil)`.) And the log at the end contains only one entry, although there had been two changes: at the start, the keeper has tidied up.

A program that we have never seen, written in C, talks to our server. It doesn't know the difference. That is what a protocol is good for.

**Now the measurement.** `redis-benchmark` plays many clients. `-t set,get`: these two commands. `-n`: so many requests. `-c`: so many clients. `-P`: so many requests in one go. `-q`: only the results.

```bash
target/release/pantry 127.0.0.1:7379 fast.log > /dev/null & server=$!
sleep 0.3
measure() { redis-benchmark -p 7379 -q "$@" 2> /dev/null | tr '\r' '\n' | grep ' requests per second'; }
echo "1 client:";                measure -t set -n 5000 -c 1
echo "50 clients:";              measure -t set,get -n 100000 -c 50
echo "50 clients, 16 at once:";  measure -t set,get -n 400000 -c 50 -P 16
kill $server; wait
```

```text title="Example run"
1 client:
SET: 4757.37 requests per second, p50=0.175 msec
50 clients:
SET: 79808.46 requests per second, p50=0.463 msec
GET: 117924.53 requests per second, p50=0.319 msec
50 clients, 16 at once:
SET: 658978.56 requests per second, p50=0.991 msec
GET: 1346801.38 requests per second, p50=0.391 msec
```

Read it slowly, because it is the whole lesson in a few lines. Each `SET` is **on the disk** before the answer goes out:

- **One client** is alone with the disk. For each request one `sync`.
- **50 clients** are many times faster, although the same single thread is working. They share the `sync`.
- **Pipelining:** the client sends 16 requests without waiting for the answers. That saves 15 trips through the network, and makes the groups still larger.

Nobody has more threads, more processors, or a better disk. Only less **waiting**.

**What you should remember:** A stream has no messages, so ask "whole, not yet, or nonsense?". One owner instead of many locks. Collect while waiting for the disk. Answer only when it is safe. And for each piece of memory: who limits it?

## Demo lab

Two places are empty: `measure` in `resp.rs`, and the loop in `Keeper::run`.

```bash norun
./54-database-server/setup.sh
cd ~/rust-labs/54-database-server
cargo test
```

First `cargo test --lib` until the parser is right. Then the seven tests in `tests/server.rs`: crumbs, halves, order, 2,000 orders at the same time with a power cut afterwards, nonsense, a lazy reader, ending.

## Exercises

### Recall

1. Which three answers can the parser give?
2. Why does the keeper send the answers only after the `sync`, also to those who only read?
3. What is pipelining?

<details>
<summary>Solutions</summary>

1. A whole request, not enough yet, nonsense: `Ok(Some(..))`, `Ok(None)`, `Err(..)`.
2. A reader in the same group may have seen the new value. If the power failed now, they would know something that no longer exists.
3. Sending several requests without waiting for each answer. The answers come in the same order.

</details>

### Apply

1. Add `EXISTS key [key ...]`, which gives the number of existing keys.
2. Add `MGET key [key ...]`. The answer is a list: `*2\r\n` and then the two texts.
3. Add an expiry: `SET key value EX 60`, after 60 seconds the key is gone. What stands in the log?

<details>
<summary>Solutions</summary>

1. `(b"EXISTS", keys @ [_, ..]) => resp::write_number(out, keys.iter().filter(|k| self.data.contains_key(*k)).count() as i64)`.
2. `out.extend(format!("*{}\r\n", keys.len()).bytes());` and then `write_text(out, self.data.get(key).map(|v| &v[..]))` for each key. Think of the limit for answers: 1,000 keys with 1 MB each. So also give up with an error when `out` becomes too large.
3. The **time of day** at which it ends, never "60 seconds". Otherwise the 60 seconds begin anew with each restart. In memory: `HashMap<Bytes, (Bytes, Option<SystemTime>)>`. When reading, check whether the time is over, and additionally throw out some expired ones from time to time, otherwise the never-read ones stay for ever. (Redis does both.)

</details>

### Troubleshoot

1. A client says: "With one request it works. With two directly one after the other, it hangs."
2. After a power cut the server refuses to start: "pantry.log is damaged at byte 40960: unexpected sign". The file ends with zeros. Why, and what do you do?
3. The server needs 3 GB of memory for 500 MB of data.

<details>
<summary>Solutions</summary>

1. The loop answers only one request per `read`. The second one is in the buffer, and nobody looks.
2. The file system had already noted the new length of the file, but the contents had not arrived yet: zeros. Our RESP log can recognise a *torn* end, but not this one. Therefore frames with a checksum, as in [the storage engine](/programming/rust/53-storage-engine/#a-frame-that-proves-itself). By hand: copy the file, cut off the zeros with `truncate -s 40960`, start.
3. Either `Bytes` that keep whole buffers alive, or many small entries: each entry in the `HashMap` costs 64 bytes for the two `Bytes`, plus reserve, plus the two pieces on the heap.

</details>

### Design

1. The data don't fit into memory any more. Which ways are there?
2. One keeper uses one processor core. You have 32. What now?
3. Every guest may do everything. How would you build in a login?

<details>
<summary>Solutions</summary>

1. Refuse writes from a certain size on (with a clear error), throw out the ones that have not been used for the longest time (as a cache), or bring the values to the disk: our `cellar` in place of the `HashMap`.
2. 32 keepers, and the hash of the key decides who is responsible (*sharding*). Every guest's task distributes the requests and puts the answers in order again. What gets difficult: commands about several keys, because they may lie with two keepers. This is how Redis Cluster, ScyllaDB and Dragonfly do it.
3. The command `AUTH`, and a state in `talk`: before that, everything except `AUTH` gets an error. Compare passwords in constant time, store only their hashes, and add TLS, otherwise the password goes over the line readable. And: listen only on `127.0.0.1` by default. Many leaks came only from an open door.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./54-database-server/break.sh`, then `~/rust-labs/54-database-server-broken`.

**The message:** "Our clients in Python run wonderfully. Those in Go, which send several requests at once, hang from time to time. And yesterday, the server was simply gone, exit code 137. Just before that, somebody had begun to copy all the photos of the menu, from a very slow phone."

<details>
<summary>Solution</summary>

1. `one_and_a_half_requests` fails with "no answer". In `talk`, after the answers, there is `buffer.clear()`: "everything is done". But the end of a piece is seldom the end of a request. In the buffer, there may already be the first half of the next one. It is thrown away, its second half makes no sense on its own, and both sides wait. With one request at a time, this never happens. Repair: delete the line. `split_to` has already taken out exactly what was used up.
2. 137 is 128 + 9: ended by the kernel because of memory. `a_lazy_reader_does_not_stop_the_others` shows it: hundreds of megabytes for one guest. The keeper puts all the answers into one `Vec`, without a limit. Repair: stop at `LARGE`, and give the rest of the requests back.
3. Both faults are invisible with a well-behaved client. So test with an impatient one and with a lazy one.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? One client sends two requests with two writes. How do they arrive?
- Always in two reads
- Always in one read
+ In any pieces, but in the right order
! TCP is a stream of bytes, not of messages.

? Which type in the crate bytes can be cut off at the front without copying?
= BytesMut | bytes::BytesMut
! With split_to. Then freeze makes a Bytes of it.

? Why does the length stand before the contents in RESP?
+ So the contents may be anything, also line breaks
- Because it looks nicer
- Because of the encryption
! And the reader does not have to look for an end sign.

? What is it called when one thread owns the data and everybody else sends it messages?
= actor | Actor | an actor | actor model | actor pattern
! Redis works in this way inside.

? 50 clients write. Why is one sync enough for many of them?
- Because the disk has 50 heads
+ Because all jobs that are waiting are taken along together
- Because the sync is skipped
! Group commit: it grows by itself with the load.

? What is written into the log for INCR?
- INCR key
+ SET key with the new value
- Nothing
! Results can be read twice without harm.

? A client sends 1,000 times GET film, with 1 MB each. What does the keeper do?
- He puts all answers into memory
+ He stops after 1 MB and gives the remaining requests back
- He refuses the client
! The memory per guest must have a limit.

? Which function takes along everything that is waiting in the channel?
= blocking_recv_many | recv_many | jobs.blocking_recv_many
! It waits for at least one.

? Why does talk read only when there is no whole request in the buffer?
+ Otherwise finished requests would lie there while everybody waits
- Because reading is expensive
- Because the compiler wants it
! And this way nobody can fill the buffer without limit.

? What does the server do if the log can't be written?
- It goes on without a log
- It tries again and again
+ It ends itself
! An OK that is not true is worse than no server.
```

## Common mistakes

- `read` once, and take the result for a message.
- Allocating as much memory as a stranger says.
- `Mutex` over an `.await`, or over a `sync`.
- An unlimited channel (`unbounded_channel`). It's a queue without a door.
- A write to a guest without a time limit. A sleeping laptop holds the task for hours.
- Letting a small `Bytes` live long, which keeps a large buffer alive.

## In production

What Redis has and `pantry` does not: 200 more commands, expiry, publish and subscribe, transactions, copies on other computers, login and TLS. And the choice of how safe: `appendfsync always` (like ours), `everysec` (the default: up to one second may be lost), or `no`.

Measure latency, not only throughput. In the measurements above, the middle value (`p50`) is far under one millisecond. But look at the slowest ones too: `redis-benchmark` without `-q` shows them.

And before you build your own database: PostgreSQL manages tens of thousands of transactions per second, and other people have already made all the mistakes of these two pages for you.

## The same idea in other languages

| Language | What it looks like there |
| --- | --- |
| Go | One goroutine per guest with a `bufio.Reader`, which may simply block. The keeper is a goroutine with a channel. See [network protocols in Go](/programming/go/40-network-protocols/) |
| Python | `asyncio` streams with `readexactly(n)`. One thread by nature, so the actor comes for free: [asyncio](/programming/python/30-asyncio/) |
| C | Redis: one thread and `epoll`, its own buffers, its own strings. Fast, and each length has to be checked by hand |

## Oral questions

1. Explain to Ben why one person at the hatch is enough. (See [One thread owns everything](#one-thread-owns-everything))
2. Why must a parser know three answers? ([A stream has no messages](#a-stream-has-no-messages))
3. Where can a guest take memory from you? ([Backpressure](#backpressure))
4. What is the way of a `SET` until the client sees `OK`? ([Mental model](#mental-model))
5. Why do results belong into a log, and not commands? ([One thread owns everything](#one-thread-owns-everything))

## Cheat sheet

| Goal | Way |
| --- | --- |
| Growing read buffer | `stream.read_buf(&mut bytes_mut).await?` |
| Take the first n bytes | `buffer.split_to(n).freeze()` |
| Section without a copy | `bytes.slice(3..7)` |
| Take along everything waiting | `jobs.blocking_recv_many(&mut group, 1000)` |
| Way back for one answer | `oneshot::channel()` |
| Limit guests | `Semaphore`, `acquire_owned()` before `accept` |
| End for everybody | `CancellationToken`, `drop_guard()` |

## Primary sources

- [The Redis protocol, RESP](https://redis.io/docs/latest/develop/reference/protocol-spec/) and [persistence in Redis](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
- [Akamai about MongoBleed](https://www.akamai.com/blog/security-research/2025/dec/cve-2025-14847-all-you-need-to-know-about-mongobleed) and [the entry of the NVD](https://nvd.nist.gov/vuln/detail/CVE-2025-14847)
- [mini-redis](https://github.com/tokio-rs/mini-redis), a teaching project of the Tokio developers
- [Alice Ryhl: Actors with Tokio](https://ryhl.io/blog/actors-with-tokio/)
- [The crate bytes](https://docs.rs/bytes)

```next
win Your own database server, with a real client from outside, and 80,000 safe writes per second out of a single thread.
hook In the night, the computer with the pantry gives up the ghost. Not a power cut, not a crash: smoke. "We have the log", says Lena. "On the disk." "And where is the disk?" All of them look at the little cloud over the device. "Then we take three pantries", says Lena, "and each one writes everything down." "Good", says Emil. "And if they do not agree?"
/programming/rust/55-replicated-store/ | A replicated store
```
