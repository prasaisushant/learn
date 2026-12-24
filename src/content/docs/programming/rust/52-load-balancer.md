---
title: "A load balancer"
description: Build doorman, an HTTP load balancer in async Rust. Choosing a backend, health checks, retries that do no harm, limits, reload without interruption and a graceful end, each part tested and measured.
sidebar:
  label: A load balancer
  order: 52
---

*Tested with Rust 1.100.1 (edition 2024), hyper 1.13, Tokio 1.55. Time: about 3 hours with the lab.*

```story
31 December, 23:40. The whole town wants a drink before midnight. In the office, the one server of all forty cafés is gasping.
"We have three of them now", says Lena proudly. "I have put two more beside it."
"And who tells the cafés which one to ask?", says Emil.
Silence. Then Zoë puts on her coat, goes to the door of the café, and stands there with a list. "Good evening! You please to till 2. You to till 3. Till 1? No, till 1 is just being cleaned up after."
Not a single guest has noticed that till 1 was on fire for a moment. "You are a load balancer", says Emil. "I am a **doorman**", says Zoë.
```

```guess
? Ten tills. One has a new employee who needs ten times as long. The doorman sends the guests to the tills strictly in turn. How long does the slowest guest wait after nine seconds of rush?
- Ten times as long as the others: 0.1 seconds
- About 1 second
+ Almost a minute
! Each guest who is sent to the slow till makes the queue longer, and nobody looks at it. "Fair" is not the same as "good". You measure it below: 46 seconds.
```

## The basics first

### What is a load balancer?

A program in front of several equal programs. It takes each request, chooses one of the programs behind it, passes the request on, and brings back the answer. The programs behind it are called **backends**. Requests that are under way right now are **in flight**.

```scene
title The doorman
g phone 0,1.2 "Guests" "know one address"
d balancer 45,1.2 "Doorman" "chooses"
a server 98,0 "Till 1" "busy: 7"
b server 98,1.2 "Till 2" "busy: 2"
c server 98,2.4 "Till 3" "ill"
g -- d
d -- a
d -- b
d .. c
step A request comes in. The guest knows only the address of the doorman. | g>d "GET /order" blue | d
step The doorman looks at who is healthy, and who has little to do. | d>b "2 are fewer than 7" green | b
step The answer goes back the same way. | b>d>g "till 2" green | g
step In between, he asks everybody again and again: are you well? | d>a "health?" gray; d>b "health?" gray; d>c "health?" red | d
step Till 3 does not answer. It gets no more guests, until it is well again. The guests notice nothing. | c>d "..." red | c
```

You win three things: more power (three tills), safety (one may die), and quiet updates (one after the other).

### The smallest one: 25 lines

The simplest doorman understands nothing at all of what is said. It connects two network connections, and pushes the bytes back and forth:

```bash
cargo new porter -q
cd porter
cargo add tokio --features full -q
```

```rust title="src/main.rs"
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use tokio::io::copy_bidirectional;
use tokio::net::{TcpListener, TcpStream};

static TURN: AtomicUsize = AtomicUsize::new(0);
const TILLS: [&str; 3] = ["127.0.0.1:7001", "127.0.0.1:7002", "127.0.0.1:7003"];

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:7000").await?;
    loop {
        let (mut guest, _) = listener.accept().await?;
        tokio::spawn(async move {
            let till = TILLS[TURN.fetch_add(1, Relaxed) % TILLS.len()];
            match TcpStream::connect(till).await {
                Ok(mut till) => drop(copy_bidirectional(&mut guest, &mut till).await),
                Err(error) => eprintln!("{till}: {error}"),
            }
        });
    }
}
```

Two tills with Python, the third one is missing:

```bash
cargo build -q
for port in 7001 7002; do
  mkdir -p till$port && echo "till $port" > till$port/index.html
  python3 -m http.server -d till$port $port > /dev/null 2>&1 &
done
./target/debug/porter 2>&1 &
sleep 1
for i in 1 2 3 4; do curl -sS http://127.0.0.1:7000/ 2>&1; done
kill $(jobs -p)
```

```text
till 7001
till 7002
127.0.0.1:7003: Connection refused (os error 111)
curl: (56) Recv failure: Connection reset by peer
till 7001
```

- `TURN.fetch_add(1, ..) % 3`: 0, 1, 2, 0, 1, 2 ... This method is called **round robin**, strictly in turn.
- `copy_bidirectional` copies in both directions at the same time until both sides have finished.
- The third guest gets nothing. The doorman does not know that till 3 is missing, and he keeps sending every third guest there.

This is a load balancer for **layer 4** (TCP). It works with everything, also with a database. A load balancer for **layer 7** understands HTTP. It can do more: see errors, repeat requests, distribute each request on its own, even if they come over the same connection. We build one of this kind.

:::tip[First visit?]
Read up to "Which one?" with the measurement, and then the section "Retries that do no harm". These two ideas you need even if you never write a load balancer. The code comes after.
:::

## Why this matters

On 16 November 2021, for half an hour many well-known websites showed only "404": all those that stood behind the load balancers of Google Cloud. The tills were running. The doorman had forgotten everybody.

The reason was a race condition in the pipeline that brings new settings to the load balancers. In rare cases, it wrote a damaged settings file, and that *after* the check. The bug had been there for half a year. The bitter part: an engineer had **found** it four days earlier. The repair was already on its way to the last computers. About 30 minutes more, and it would have been done.

Two lessons for today. A doorman that everything depends on must **check new settings itself**, as the last one, and keep the old ones if in doubt. And whatever you build in here protects or concerns everybody.

## Objectives

After this page you can:

- explain layer 4 and layer 7, and choose
- compare four ways of distributing, and say why "two random ones" is so popular
- write health checks that do not wobble, and that do not switch off everything
- decide which request may be repeated
- limit the number of requests in flight, and refuse early
- exchange settings without losing a request, and end without breaking off anybody

## Prerequisites

- [Async in depth](/programming/rust/33-async-in-depth/), [HTTP clients](/programming/rust/37-http-clients/), [Web services](/programming/rust/38-web-services/)
- [Shared state](/programming/rust/29-shared-state/) and [Atomics](/programming/rust/30-atomics/)

## Mental model

A load balancer is a **chain of decisions** for each request, and each one can say no:

```mermaid
flowchart TD
  A["Request comes in"] --> B{"Is there a place?"}
  B -->|no| X["503, at once"]
  B -->|yes| C["Choose: healthy,<br/>two random ones, the freer one"]
  C --> D["Pass on, with a time limit"]
  D -->|answer| E["Pass back.<br/>Place and lease are free<br/>when the last byte is out"]
  D -->|"failed, and<br/>repeating is harmless"| C
  D -->|"failed, otherwise"| Y["502"]
  D -->|too slow| Z["504"]
```

Beside it, two tasks run all the time: one asks for the health, the other waits for new settings.

## In depth

### Which one?

Four ways of choosing:

| Name | Method |
| --- | --- |
| Round robin | In turn |
| Random | Roll the dice |
| Least connections | The one with the fewest requests in flight |
| Power of two choices (P2C) | Take two at random, and of these the one with fewer |

Do not believe, measure. Here is a whole evening rush as a simulation: 6,000 guests, 10 tills, one of them ten times slower. Tokio's paused clock from [Async in depth](/programming/rust/33-async-in-depth/) makes minutes into milliseconds.

```bash
cd ..
cargo new pick -q
cd pick
cargo add rand -q
cargo add tokio --features full,test-util -q
```

```rust title="src/main.rs"
use rand::{Rng, RngExt, SeedableRng, rngs::StdRng, seq::IndexedRandom};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::sync::Mutex as Queue;
use tokio::time::{Instant, sleep, sleep_until};

const CASHIERS: usize = 10;

#[derive(Clone, Copy, Debug)]
enum How {
    InTurn,
    Random,
    Least,
    TwoRandom,
}

fn choose(how: How, turn: usize, seen: &[usize], rng: &mut impl Rng) -> usize {
    match how {
        How::InTurn => turn % CASHIERS,
        How::Random => rng.random_range(0..CASHIERS),
        How::Least => (0..CASHIERS).min_by_key(|&i| seen[i]).unwrap(),
        How::TwoRandom => {
            let all: Vec<usize> = (0..CASHIERS).collect();
            all.sample(rng, 2)
                .copied()
                .min_by_key(|&i| seen[i])
                .unwrap()
        }
    }
}

/// `news`: how old the numbers are by which we choose.
async fn run(how: How, news: Duration) -> [u128; 2] {
    let mut rng = StdRng::seed_from_u64(7);
    let waiting: Arc<Vec<AtomicUsize>> =
        Arc::new((0..CASHIERS).map(|_| AtomicUsize::new(0)).collect());
    let cashiers: Arc<Vec<Queue<()>>> = Arc::new((0..CASHIERS).map(|_| Queue::new(())).collect());
    let times = Arc::new(Mutex::new(vec![]));
    let start = Instant::now();
    let (mut seen, mut last) = (vec![0; CASHIERS], start);
    let mut guests = vec![];
    for turn in 0..6000 {
        sleep_until(start + Duration::from_micros(1500) * turn as u32).await;
        if news.is_zero() || last.elapsed() >= news {
            seen = waiting.iter().map(|w| w.load(Relaxed)).collect();
            last = Instant::now();
        }
        let i = choose(how, turn, &seen, &mut rng);
        let (waiting, cashiers, times) = (waiting.clone(), cashiers.clone(), times.clone());
        guests.push(tokio::spawn(async move {
            let came = Instant::now();
            waiting[i].fetch_add(1, Relaxed);
            let turn = cashiers[i].lock().await;
            // Number 0 has a new employee. He needs ten times as long.
            sleep(Duration::from_millis(if i == 0 { 100 } else { 10 })).await;
            drop(turn);
            waiting[i].fetch_sub(1, Relaxed);
            times.lock().unwrap().push(came.elapsed().as_millis());
        }));
    }
    for guest in guests {
        guest.await.unwrap();
    }
    let mut times = times.lock().unwrap().clone();
    times.sort();
    [times[times.len() / 2], times[times.len() * 99 / 100]]
}

#[tokio::main(flavor = "current_thread", start_paused = true)]
async fn main() {
    for (news, name) in [(0, "fresh numbers"), (100, "numbers up to 100 ms old")] {
        println!("{name}");
        for how in [How::InTurn, How::Random, How::Least, How::TwoRandom] {
            let [middle, p99] = run(how, Duration::from_millis(news)).await;
            println!(
                "  {:<10} middle {middle:>4} ms   99 % {p99:>6} ms",
                format!("{how:?}")
            );
        }
    }
}
```

```bash
cargo run -q
```

```text
fresh numbers
  InTurn     middle   10 ms   99 %  46000 ms
  Random     middle   17 ms   99 %  45909 ms
  Least      middle   10 ms   99 %    100 ms
  TwoRandom  middle   11 ms   99 %    206 ms
numbers up to 100 ms old
  InTurn     middle   10 ms   99 %  46000 ms
  Random     middle   17 ms   99 %  45909 ms
  Least      middle  299 ms   99 %   3744 ms
  TwoRandom  middle   19 ms   99 %    608 ms
```

"99 %" means: 99 of 100 guests had to wait at most this long. Look at each line:

- **In turn** and **random**: the slow till gets a tenth of all guests, but it can only serve a tenth of that. The queue grows until closing time. 46 seconds.
- **Least**: perfect, with fresh numbers.
- **With numbers 100 ms old**, "least" is suddenly bad. Why? For 100 ms, *all* guests run to the same till, which had been the freest. Then all to the next one. This is called **herd behaviour**.
- **Two random ones** is good in both cases. Chance spreads the herd, and the comparison avoids the slow one.

When do you have old numbers? As soon as there is **more than one doorman**. Each knows only his own guests. That is why nginx, HAProxy and Envoy all offer the method with two random ones.

```fact
The proof is from 1996, from a doctoral thesis by Michael Mitzenmacher. With one random choice, the longest queue grows like log n / log log n, with two only like log log n. A third choice brings hardly anything more. One of the biggest profits for one more line of code.
```

### Alive, or only a bit tired?

There are two ways to learn about the health of a backend:

- **Active:** the doorman asks by himself, `GET /health`, every second.
- **Passive:** he watches the real requests. If a connection fails, that is a report too, and it comes earlier.

We use both. And a single failure must not count, otherwise a backend goes in and out with every lost packet. So: out after **3** failures in a row, in again after **2** successes in a row.

```boxes
title Reports and state
row Reports
seg bad | | red | 1
seg bad | | red | 1
seg ok | | green | 1
seg bad | | red | 1
seg bad | | red | 1
seg bad | | red | 1
seg ok | | green | 1
seg ok | | green | 1
row State
seg in | the counter starts again after "good" | green | 5.1
seg out | | red | 1.9
seg in | | green | 1
```

And then the case that everybody forgets. **All** are ill at the same time. What is more probable: that ten computers die in the same second, or that the check is broken? (A renamed path `/health`, for example.) So, if nobody is healthy, we choose among *all*. In the worst case, the guest gets an error, which they would have got anyway. Envoy calls it *panic mode*.

Here is the pool, the first part of our project `doorman`:

```bash
cd ..
cargo new doorman -q
cd doorman
mkdir examples
cargo add anyhow arc-swap http-body-util rand toml tracing tracing-subscriber -q
cargo add hyper --features full -q
cargo add hyper-util --features client-legacy,http1,server,server-graceful,tokio -q
cargo add serde --features derive -q
cargo add tokio --features full -q
cargo add --dev axum -q
```

```rust title="src/pool.rs"
use rand::seq::IndexedRandom;
use std::net::SocketAddr;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::{Arc, Mutex};

/// So many failures in a row, and a backend is out.
const FALL: u32 = 3;
/// So many successes in a row, and it is in again.
const RISE: u32 = 2;

struct Health {
    up: bool,
    /// Reports in a row that contradict `up`.
    against: u32,
}

pub struct Backend {
    pub address: SocketAddr,
    active: AtomicUsize,
    health: Mutex<Health>,
}

impl Backend {
    fn new(address: SocketAddr) -> Arc<Self> {
        let health = Mutex::new(Health {
            up: true,
            against: 0,
        });
        Arc::new(Backend {
            address,
            active: AtomicUsize::new(0),
            health,
        })
    }

    pub fn active(&self) -> usize {
        self.active.load(Relaxed)
    }

    pub fn is_up(&self) -> bool {
        self.health.lock().unwrap().up
    }

    /// Something has worked with this backend, or has not.
    pub fn report(&self, ok: bool) {
        let mut health = self.health.lock().unwrap();
        if ok == health.up {
            health.against = 0;
            return;
        }
        health.against += 1;
        if health.against >= if health.up { FALL } else { RISE } {
            *health = Health { up: ok, against: 0 };
            tracing::warn!(backend = %self.address, up = ok, "changed");
        }
    }
}

/// One request that is with a backend right now. Counts itself out when it is dropped.
pub struct Lease(Arc<Backend>);

impl Lease {
    fn new(backend: &Arc<Backend>) -> Self {
        backend.active.fetch_add(1, Relaxed);
        Lease(backend.clone())
    }

    pub fn backend(&self) -> &Arc<Backend> {
        &self.0
    }
}

impl Drop for Lease {
    fn drop(&mut self) {
        self.0.active.fetch_sub(1, Relaxed);
    }
}

pub struct Pool {
    backends: Vec<Arc<Backend>>,
}

impl Pool {
    /// Backends that were already in the old pool keep their numbers and their health.
    pub fn new(addresses: &[SocketAddr], old: Option<&Pool>) -> Self {
        let known = |address| old?.backends.iter().find(|b| b.address == address).cloned();
        let backends = addresses
            .iter()
            .map(|&a| known(a).unwrap_or_else(|| Backend::new(a)))
            .collect();
        Pool { backends }
    }

    pub fn backends(&self) -> &[Arc<Backend>] {
        &self.backends
    }

    /// Two at random, and of these the one with less to do.
    pub fn pick(&self, not: Option<SocketAddr>) -> Option<Lease> {
        let others = || self.backends.iter().filter(|b| Some(b.address) != not);
        let mut choice: Vec<_> = others().filter(|b| b.is_up()).collect();
        if choice.is_empty() {
            // Everybody ill at the same time? Then rather the check is ill.
            choice = others().collect();
        }
        let two = choice.sample(&mut rand::rng(), 2);
        two.min_by_key(|b| b.active()).map(|b| Lease::new(b))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pool(count: u16) -> Pool {
        let addresses: Vec<_> = (1..=count)
            .map(|port| SocketAddr::from(([127, 0, 0, 1], port)))
            .collect();
        Pool::new(&addresses, None)
    }

    #[test]
    fn the_one_with_less_to_do_gets_it() {
        let pool = pool(2);
        let leases: Vec<_> = (0..10).map(|_| pool.pick(None).unwrap()).collect();
        assert_eq!(
            pool.backends()
                .iter()
                .map(|b| b.active())
                .collect::<Vec<_>>(),
            [5, 5]
        );
        drop(leases);
        assert_eq!(
            pool.backends()
                .iter()
                .map(|b| b.active())
                .collect::<Vec<_>>(),
            [0, 0]
        );
    }

    #[test]
    fn out_after_three_and_in_after_two() {
        let pool = pool(1);
        let backend = &pool.backends()[0];
        let mut seen = vec![];
        for ok in [
            false, false, true, false, false, false, true, false, true, true,
        ] {
            backend.report(ok);
            seen.push(if backend.is_up() { '+' } else { '-' });
        }
        assert_eq!(String::from_iter(seen), "+++++----+");
    }

    #[test]
    fn a_reload_keeps_health_and_numbers() {
        let old = pool(2);
        let lease = old.pick(None).unwrap();
        let busy = lease.backend().address;
        (0..3).for_each(|_| lease.backend().report(false));
        let new = Pool::new(&[busy], Some(&old));
        assert!(!new.backends()[0].is_up());
        drop(lease);
        assert_eq!(new.backends()[0].active(), 0);
    }
}
```

Pay attention to `Lease`. "One more in flight" and "one fewer" always belong together, on every way out: answer, error, time limit, and also when the guest simply hangs up. With async, a function can end at *any* `.await`, without another line of it running. Only `Drop` runs always. So: **what is counted belongs into a guard**, never into two separate lines.

### Retries that do no harm

A backend dies in the middle of a request. May the doorman ask another one?

| Situation | Again? |
| --- | --- |
| Connection refused | Yes. The backend has seen nothing of it |
| Connection broken off, `GET` | Yes. Reading twice does no harm |
| Connection broken off, `POST` | **No.** Perhaps the coffee has already been ordered |
| Time limit reached | No, not even with `GET`. See below |

Methods for which repeating changes nothing are called **idempotent**: GET, HEAD, PUT, DELETE. hyper knows them: `method.is_idempotent()`.

Why not after a time limit? Because the backends are then usually overloaded. If each doorman sends every request twice at this moment, the load doubles exactly when there is already too much of it. This is a **retry storm**, and it has turned many small faults into large ones. So at most **one** repetition, and never because of slowness.

One more limit is due to us: we do not keep the body of a request, because it could be a gigabyte. What has been sent is gone. So we repeat only requests without a body.

### Better "full" than "slow for everybody"

What happens if more comes than all of them can manage? Without a limit, the queues grow, everybody waits, everybody gets a time limit, presses "reload", and even more comes. The tills work at full power on answers that nobody is waiting for any more.

So a limit: `max_in_flight`. It is a `Semaphore`, and we do not wait for a place, but only *try* (`try_acquire_owned`). Whoever finds no place gets a **503** within a millisecond, with `Retry-After: 1`. Sending away one guest honestly is kinder than letting all of them stand. The page [Large systems](/programming/rust/58-large-systems/) goes deeper into this.

### Passing on, properly

```rust title="src/proxy.rs"
use crate::Settings;
use crate::pool::Lease;
use http_body_util::combinators::BoxBody;
use http_body_util::{BodyExt, Empty, Full};
use hyper::body::{Body, Bytes, Frame, Incoming, SizeHint};
use hyper::header::{HeaderMap, HeaderName, HeaderValue};
use hyper::{Request, Response, StatusCode, Uri, Version};
use hyper_util::client::legacy::{Client, connect::HttpConnector};
use std::net::SocketAddr;
use std::pin::Pin;
use std::sync::Arc;
use std::task::{Context, Poll};
use std::time::Duration;
use tokio::sync::OwnedSemaphorePermit;
use tokio::time::timeout;

pub type AnyBody = BoxBody<Bytes, hyper::Error>;
pub type Caller = Client<HttpConnector, AnyBody>;

/// These concern only one connection, and must not be passed on.
const ONE_HOP: [&str; 8] = [
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
];

/// The answer of a backend. As long as it flows, the lease and the place are taken.
struct Tracked {
    inner: Incoming,
    _lease: Lease,
    _place: OwnedSemaphorePermit,
}

impl Body for Tracked {
    type Data = Bytes;
    type Error = hyper::Error;

    fn poll_frame(
        mut self: Pin<&mut Self>,
        cx: &mut Context,
    ) -> Poll<Option<Result<Frame<Bytes>, hyper::Error>>> {
        Pin::new(&mut self.inner).poll_frame(cx)
    }

    fn is_end_stream(&self) -> bool {
        self.inner.is_end_stream()
    }

    fn size_hint(&self) -> SizeHint {
        self.inner.size_hint()
    }
}

pub fn text(status: StatusCode, text: &'static str) -> Response<AnyBody> {
    let mut answer = Response::new(Full::from(text).map_err(|never| match never {}).boxed());
    *answer.status_mut() = status;
    if status == StatusCode::SERVICE_UNAVAILABLE {
        answer
            .headers_mut()
            .insert("retry-after", HeaderValue::from_static("1"));
    }
    answer
}

fn clean(headers: &mut HeaderMap) {
    // "Connection: x-something" names further headers of this kind.
    let named: Vec<HeaderName> = headers
        .get_all("connection")
        .iter()
        .filter_map(|value| value.to_str().ok())
        .flat_map(|value| value.split(','))
        .filter_map(|name| name.trim().parse().ok())
        .collect();
    for name in named {
        headers.remove(name);
    }
    for name in ONE_HOP {
        headers.remove(name);
    }
}

pub async fn handle(
    settings: Arc<Settings>,
    caller: Caller,
    guest: SocketAddr,
    request: Request<Incoming>,
) -> Response<AnyBody> {
    let Ok(place) = settings.places.clone().try_acquire_owned() else {
        return text(
            StatusCode::SERVICE_UNAVAILABLE,
            "full, please come back in a second\n",
        );
    };
    let limit = Duration::from_millis(settings.config.answer_ms);
    let (mut parts, body) = request.into_parts();
    clean(&mut parts.headers);
    parts.version = Version::HTTP_11;
    let from = match parts
        .headers
        .get("x-forwarded-for")
        .and_then(|v| v.to_str().ok())
    {
        Some(earlier) => format!("{earlier}, {}", guest.ip()),
        None => guest.ip().to_string(),
    };
    parts.headers.insert(
        "x-forwarded-for",
        from.parse().expect("an address is a valid header"),
    );

    // Only what has no body can be sent a second time: we do not keep the body.
    let mut again = body.is_end_stream();
    let mut body = Some(body.boxed());
    let mut not = None;
    loop {
        let Some(lease) = settings.pool.pick(not) else {
            return text(StatusCode::BAD_GATEWAY, "nobody there\n");
        };
        let backend = lease.backend().clone();
        let path = parts.uri.path_and_query().map_or("/", |p| p.as_str());
        let mut parts_now = parts.clone();
        parts_now.uri = Uri::builder()
            .scheme("http")
            .authority(backend.address.to_string())
            .path_and_query(path)
            .build()
            .expect("all parts are valid");
        let body_now = body
            .take()
            .unwrap_or_else(|| Empty::new().map_err(|never| match never {}).boxed());

        match timeout(
            limit,
            caller.request(Request::from_parts(parts_now, body_now)),
        )
        .await
        {
            Ok(Ok(mut answer)) => {
                backend.report(true);
                clean(answer.headers_mut());
                return answer.map(|inner| {
                    Tracked {
                        inner,
                        _lease: lease,
                        _place: place,
                    }
                    .boxed()
                });
            }
            Ok(Err(error)) => {
                backend.report(false);
                tracing::info!(backend = %backend.address, %error, "failed");
                // Never reached: harmless. Otherwise only if asking twice changes nothing.
                if again && (error.is_connect() || parts.method.is_idempotent()) {
                    again = false;
                    not = Some(backend.address);
                    continue;
                }
                return text(StatusCode::BAD_GATEWAY, "the backend has failed\n");
            }
            Err(_) => {
                backend.report(false);
                return text(StatusCode::GATEWAY_TIMEOUT, "the backend is too slow\n");
            }
        }
    }
}
```

What is worth looking at:

1. **`Tracked`.** An answer is not finished when its head arrives. The body may flow for minutes. So the lease and the place wander into the body, and are only free when the last byte has gone out, or the guest is gone.
2. **Nothing is collected.** `Incoming` is a stream. A film of 5 GB goes through with a few kilobytes of memory. And if the guest reads slowly, we also read slowly from the backend: backpressure, for free.
3. **`clean`.** Some headers apply only from one station to the next (*hop by hop*), such as `Connection`. Whoever passes them on invites attacks (*request smuggling*).
4. **`X-Forwarded-For`.** The backend sees only the doorman as the caller. So he writes on it where the guest came from. A guest can write lies in there. Therefore we *append*, and the backend believes only the last entry.
5. **502, 503, 504:** the backend has failed, I'm full, the backend is too slow. Three different alarms for whoever is on duty.

### New settings without a break

At 23:50, a fourth till is added. Nobody may notice.

```scene
title Exchange under full load
r1 phone 0,0 "Guest A" "since 23:49"
r2 phone 0,2 "Guest B" "new"
p star 45,1 "current" "a pointer"
s1 file 98,0 "Old settings" "3 tills"
s2 file 98,2 "New settings" "4 tills"
r1 -- s1
r2 -- p
p -- s1
p -- s2
step Guest A came in when the old settings applied. The request holds an Arc on them. | r1>s1 "Arc" blue | r1,s1
step New settings are read and checked. If anything is wrong, this is the end, and everything remains as it was. | s2>p "valid?" orange | s2
step The pointer is moved, in one single instruction. | p>s2 "store" green | p
step Guest B sees the new ones. Guest A calmly finishes with the old ones. | r2>p>s2 "load" green; r1>s1 "" blue | r1,r2
step Guest A has finished. The last Arc is gone, and with it the old settings. | r1>s1 "Drop" gray | s1
```

This pattern is called *read, copy, update*. The crate `arc-swap` provides it: `load_full()` gives an `Arc`, `store()` exchanges it. No lock, so no request ever waits because of a reload.

```rust title="src/config.rs"
use anyhow::{Context, ensure};
use serde::Deserialize;
use std::net::SocketAddr;
use std::path::Path;

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub listen: SocketAddr,
    pub backends: Vec<SocketAddr>,
    /// More requests than this at the same time are refused.
    #[serde(default = "thousand")]
    pub max_in_flight: usize,
    /// How long a backend may take until its answer begins.
    #[serde(default = "thousand_ms")]
    pub answer_ms: u64,
    /// Pause between two health checks.
    #[serde(default = "thousand_ms")]
    pub check_ms: u64,
}

fn thousand() -> usize {
    1000
}

fn thousand_ms() -> u64 {
    1000
}

impl Config {
    pub fn read(path: &Path) -> anyhow::Result<Self> {
        let text = std::fs::read_to_string(path)
            .with_context(|| format!("{} can't be read", path.display()))?;
        let config: Config =
            toml::from_str(&text).with_context(|| format!("{} is wrong", path.display()))?;
        config.check()?;
        Ok(config)
    }

    pub fn check(&self) -> anyhow::Result<()> {
        ensure!(
            !self.backends.is_empty(),
            "no backends: this would refuse everybody"
        );
        ensure!(
            self.max_in_flight > 0,
            "max_in_flight is 0: this would refuse everybody"
        );
        ensure!(
            self.answer_ms > 0 && self.check_ms > 0,
            "a time of 0 makes no sense"
        );
        Ok(())
    }
}
```

`deny_unknown_fields`: a typing mistake such as `max_inflight` is an error, and not a limit that is silently missing. And `check` says no to settings that are valid, but nonsense. Think of the 404 from the beginning.

```rust title="src/lib.rs"
pub mod config;
pub mod pool;
pub mod proxy;

use anyhow::Context;
use arc_swap::ArcSwap;
use config::Config;
use http_body_util::{BodyExt, Empty};
use hyper::service::service_fn;
use hyper::{Request, server::conn::http1};
use hyper_util::client::legacy::Client;
use hyper_util::rt::{TokioExecutor, TokioIo, TokioTimer};
use hyper_util::server::graceful::GracefulShutdown;
use pool::Pool;
use proxy::Caller;
use std::convert::Infallible;
use std::net::SocketAddr;
use std::sync::Arc;
use std::time::Duration;
use tokio::net::TcpListener;
use tokio::sync::{Semaphore, watch};
use tokio::task::{JoinHandle, JoinSet};
use tokio::time::{sleep, timeout};

/// Everything that a reload changes, exchanged as a whole.
pub struct Settings {
    pub config: Config,
    pub pool: Pool,
    pub places: Arc<Semaphore>,
}

impl Settings {
    fn new(config: Config, old: Option<&Settings>) -> Self {
        let pool = Pool::new(&config.backends, old.map(|o| &o.pool));
        let places = Arc::new(Semaphore::new(config.max_in_flight));
        Settings {
            config,
            pool,
            places,
        }
    }
}

pub struct Doorman {
    pub address: SocketAddr,
    current: Arc<ArcSwap<Settings>>,
    stop: watch::Sender<bool>,
    work: JoinHandle<()>,
}

impl Doorman {
    pub async fn start(config: Config) -> anyhow::Result<Self> {
        config.check()?;
        let listener = TcpListener::bind(config.listen)
            .await
            .with_context(|| format!("{} is not free", config.listen))?;
        let address = listener.local_addr()?;
        let current = Arc::new(ArcSwap::from_pointee(Settings::new(config, None)));
        let (stop, stopped) = watch::channel(false);
        let work = tokio::spawn(serve(listener, current.clone(), stopped));
        Ok(Doorman {
            address,
            current,
            stop,
            work,
        })
    }

    pub fn settings(&self) -> Arc<Settings> {
        self.current.load_full()
    }

    pub fn reload(&self, config: Config) -> anyhow::Result<()> {
        config.check()?;
        let old = self.current.load_full();
        anyhow::ensure!(
            config.listen == old.config.listen,
            "the address can only be changed by a restart"
        );
        self.current
            .store(Arc::new(Settings::new(config, Some(&old))));
        Ok(())
    }

    /// Lets nobody in any more, and waits until all guests have been served.
    pub async fn stop(self, longest: Duration) -> anyhow::Result<()> {
        self.stop.send_replace(true);
        timeout(longest, self.work)
            .await
            .context("some guests were still there")??;
        Ok(())
    }
}

async fn serve(
    listener: TcpListener,
    current: Arc<ArcSwap<Settings>>,
    mut stopped: watch::Receiver<bool>,
) {
    let caller: Caller = Client::builder(TokioExecutor::new())
        .pool_timer(TokioTimer::new())
        .build_http();
    let checks = tokio::spawn(check_health(current.clone(), caller.clone()));
    let open = GracefulShutdown::new();
    loop {
        let (stream, guest) = tokio::select! {
            accepted = listener.accept() => match accepted {
                Ok(accepted) => accepted,
                Err(error) => {
                    // For example "too many open files". It does not help to try at once.
                    tracing::error!(%error, "nobody can come in");
                    sleep(Duration::from_millis(100)).await;
                    continue;
                }
            },
            _ = stopped.changed() => break,
        };
        let _ = stream.set_nodelay(true);
        let (current, caller) = (current.clone(), caller.clone());
        let service = service_fn(move |request| {
            let (settings, caller) = (current.load_full(), caller.clone());
            async move { Ok::<_, Infallible>(proxy::handle(settings, caller, guest, request).await) }
        });
        let connection = http1::Builder::new()
            .timer(TokioTimer::new())
            .header_read_timeout(Duration::from_secs(10))
            .serve_connection(TokioIo::new(stream), service);
        let connection = open.watch(connection);
        tokio::spawn(async move {
            if let Err(error) = connection.await {
                tracing::debug!(%error, "connection ended");
            }
        });
    }
    drop(listener);
    checks.abort();
    open.shutdown().await;
}

async fn check_health(current: Arc<ArcSwap<Settings>>, caller: Caller) {
    loop {
        let settings = current.load_full();
        let pause = Duration::from_millis(settings.config.check_ms);
        let mut round = JoinSet::new();
        for backend in settings.pool.backends().iter().cloned() {
            let caller = caller.clone();
            round.spawn(async move {
                let body = Empty::new().map_err(|never| match never {}).boxed();
                let request = Request::get(format!("http://{}/health", backend.address))
                    .body(body)
                    .expect("a valid request");
                let answer = timeout(pause, caller.request(request)).await;
                backend.report(matches!(answer, Ok(Ok(answer)) if answer.status().is_success()));
            });
        }
        round.join_all().await;
        sleep(pause).await;
    }
}
```

- **`Pool::new(.., old)`** takes over the backends that stay. Otherwise, all numbers would be 0 after a reload, and ill backends would be healthy again.
- **`accept` can fail**, for example with "too many open files". With `?`, the doorman would be dead. Without a pause, it would run in circles at 100 %. So: report, take a short breath, go on.
- **`header_read_timeout`:** whoever connects and says nothing is thrown out after 10 seconds. Otherwise a single laptop could take all connections (an attack named *Slowloris*).
- **`GracefulShutdown`** from hyper-util: idle connections are closed at once, the others after their current answer.

## Worked example

Now everything together. The program reacts to two signals: **HUP** means "read your settings again", **TERM** means "please finish".

The folder `doorman` now contains `pool.rs`, `proxy.rs`, `config.rs` and `lib.rs`. What is missing is the program itself:

```rust title="src/main.rs"
use anyhow::Context;
use doorman::{Doorman, config::Config};
use std::path::PathBuf;
use std::time::Duration;
use tokio::signal::unix::{SignalKind, signal};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt()
        .without_time()
        .with_target(false)
        .init();
    let path = PathBuf::from(
        std::env::args()
            .nth(1)
            .context("usage: doorman CONFIG.toml")?,
    );
    let mut reload = signal(SignalKind::hangup())?;
    let mut end = signal(SignalKind::terminate())?;

    let door = Doorman::start(Config::read(&path)?).await?;
    tracing::info!("open at {}", door.address);
    loop {
        tokio::select! {
            _ = reload.recv() => match Config::read(&path).and_then(|config| door.reload(config)) {
                Ok(()) => tracing::info!("new settings"),
                Err(error) => tracing::error!("keeping the old settings: {error:#}"),
            },
            _ = end.recv() => break,
            _ = tokio::signal::ctrl_c() => break,
        }
    }
    tracing::info!("closing, waiting for the guests");
    door.stop(Duration::from_secs(20)).await
}
```

And a till to try out, as an example program:

```rust title="examples/till.rs"
//! A small backend. Usage: till PORT DELAY_MS
use axum::{Router, routing::get};
use std::time::Duration;

#[tokio::main]
async fn main() {
    let arguments: Vec<u64> = std::env::args()
        .skip(1)
        .map(|a| a.parse().expect("a number"))
        .collect();
    let (port, delay) = (arguments[0], Duration::from_millis(arguments[1]));
    let order = move || async move {
        tokio::time::sleep(delay).await;
        format!("till {port}\n")
    };
    let app = Router::new()
        .route("/order", get(order).post(order))
        .route("/health", get(|| async { "fine" }));
    let listener = tokio::net::TcpListener::bind(("127.0.0.1", port as u16))
        .await
        .unwrap();
    axum::serve(listener, app).await.unwrap();
}
```

```toml title="doorman.toml"
listen = "127.0.0.1:7000"
backends = ["127.0.0.1:7001", "127.0.0.1:7002", "127.0.0.1:7003"]
```

```bash
cargo build -q --all-targets
```

**Act 1: a till dies.** Three tills, the third one is slow. We send 200 orders, 20 at the same time. (`xargs -P 20` runs up to 20 commands at the same time.) Then we shoot down till 1.

```bash
T=target/debug/examples/till
$T 7001 5 & one=$!
$T 7002 5 &
$T 7003 100 &
sleep 0.5
target/debug/doorman doorman.toml > doorman.log 2>&1 & door=$!
sleep 0.5
orders() { seq 200 | xargs -P 20 -I{} curl -s http://127.0.0.1:7000/order | sort | uniq -c; }
echo "three tills:"; orders
kill -9 $one; wait $one 2> /dev/null
echo "till 1 is dead:"; orders
sleep 3
sed 's/\x1b\[[0-9;]*m//g' doorman.log
kill $door; kill $(jobs -p) 2> /dev/null
```

```text title="Example run"
three tills:
     90 till 7001
     94 till 7002
     16 till 7003
till 1 is dead:
    177 till 7002
     23 till 7003
 INFO open at 127.0.0.1:7000
 INFO failed backend=127.0.0.1:7001 error=client error (Connect)
 INFO failed backend=127.0.0.1:7001 error=client error (Connect)
 WARN changed backend=127.0.0.1:7001 up=false
 INFO failed backend=127.0.0.1:7001 error=client error (Connect)
```

200 orders, one dead till, and not one guest has got an error. And the slow till 3 got fewer guests all by itself. Nobody has told the doorman that it is slow.

**Act 2: new settings.** First with a typing mistake, then properly. Meanwhile, a slow order is under way.

```bash
T=target/debug/examples/till
$T 7002 5 &
$T 7003 2000 &
sleep 0.5
echo 'listen = "127.0.0.1:7000"
backends = ["127.0.0.1:7003"]
answer_ms = 5000' > doorman.toml
target/debug/doorman doorman.toml > doorman.log 2>&1 & door=$!
sleep 0.5
(curl -s http://127.0.0.1:7000/order; echo "  the slow order has arrived") & order=$!
sleep 0.2

echo 'listen = "127.0.0.1:7000"
backend = ["127.0.0.1:7002"]' > doorman.toml
kill -HUP $door; sleep 0.3
echo 'listen = "127.0.0.1:7000"
backends = ["127.0.0.1:7002"]' > doorman.toml
kill -HUP $door; sleep 0.3
curl -s http://127.0.0.1:7000/order
kill -TERM $door
wait $door; echo "doorman has ended with $?"
wait $order
sed 's/\x1b\[[0-9;]*m//g' doorman.log
kill $(jobs -p) 2> /dev/null
```

```text title="Example run"
till 7002
till 7003
  the slow order has arrived
doorman has ended with 0
 INFO open at 127.0.0.1:7000
ERROR keeping the old settings: doorman.toml is wrong: TOML parse error at line 2, column 1
  |
2 | backend = ["127.0.0.1:7002"]
  | ^^^^^^^
unknown field `backend`, expected one of `listen`, `backends`, `max_in_flight`, `answer_ms`, `check_ms`

 INFO new settings
 INFO closing, waiting for the guests
```

The slow order ran on till 3 while the settings changed twice, and even while the doorman was closing. He waited for it.

**Act 3: how much does the doorman cost?**

```bash
cargo build -q --release --all-targets
T=target/release/examples/till
$T 7001 0 & $T 7002 0 &
echo 'listen = "127.0.0.1:7000"
backends = ["127.0.0.1:7001", "127.0.0.1:7002"]' > doorman.toml
target/release/doorman doorman.toml > /dev/null & door=$!
sleep 0.5
ask() { curl -s -w '%{stderr}%{time_starttransfer}\n' $(for i in $(seq 1000); do echo http://127.0.0.1:$1/order; done) 2>&1 > /dev/null | sort -n | sed -n 500p; }
echo "directly:   $(ask 7001) s"
echo "through it: $(ask 7000) s"
kill $(jobs -p)
```

```text title="Example run"
directly:   0.001281 s
through it: 0.001438 s
```

`curl` fetches 1,000 times over one connection and writes down each time until the first byte. The middle value (the 500th of 1,000 sorted ones) is shown. The difference is the price of the doorman: far below a millisecond. (The one millisecond in both numbers is the smallest pause that Tokio's clock knows, `sleep` in the till always waits for it.)

**What you should remember:** Choose by load, not by turn. Count with guards, so that nothing is forgotten. Repeat only what does no harm, and only once. Refuse early. Check new settings, exchange them in one step, and let the old ones run out.

## Demo lab

The same project, but `src/pool.rs` is empty at three places: the health with its two thresholds, the choice, and the guard.

```bash norun
./52-load-balancer/setup.sh
cd ~/rust-labs/52-load-balancer
cargo test
```

Start with the three small tests in `pool.rs`, then the ones in `tests/doorman.rs`. There are real backends in them, on random ports. `TASK.md` describes what is asked for.

## Exercises

### Recall

1. What is the difference between a load balancer for layer 4 and one for layer 7?
2. Why is "least connections" bad with old numbers?
3. What do 502, 503 and 504 mean here?

<details>
<summary>Solutions</summary>

1. Layer 4 passes on connections, without understanding the contents. Layer 7 understands HTTP: it can distribute single requests, repeat them, and see errors.
2. All of them run to the same backend until the next numbers come. The two random ones spread them.
3. 502: the backend has failed. 503: the load balancer refuses because it is full. 504: the backend has not answered in time.

</details>

### Apply

1. Some backends are twice as strong. Extend the comparison in `pick` by a weight `weight: usize`.
2. Give each answer a header `x-backend` with the address. What is it good for, and to whom should you not show it?
3. After a request, write a line with method, path, status, backend and duration.

<details>
<summary>Solutions</summary>

1. Compare the load per strength without dividing: `min_by(|a, b| (a.active() * b.weight).cmp(&(b.active() * a.weight)))`. A backend with weight 2 may have twice as many before it counts as equally busy.
2. In `handle`: `answer.headers_mut().insert("x-backend", backend.address.to_string().parse().unwrap())`. Good for finding faults ("always till 3!"). Not for strangers: it shows how your network looks inside.
3. In `lib.rs`, in the closure: keep `method` and `path` first, `let start = Instant::now();`, and after `handle` write `tracing::info!(%method, %path, status = %answer.status(), ms = start.elapsed().as_millis(), "served")`. Note: this is the time until the head, not until the end of the body.

</details>

### Troubleshoot

1. After every release of a backend there are some 502 for a few seconds, although the health check is running.
2. One backend always has `active = 40`, although it gets no requests at all.
3. All backends are "up", the guests still get 500 from one of them.

<details>
<summary>Solutions</summary>

1. The backend ends at once when it gets TERM. For up to 3 seconds, the doorman still sends to it, and a `POST` is not repeated. The backend should first answer its health check with an error, keep working for a few seconds, and only then stop. (See [Web services](/programming/rust/38-web-services/).)
2. A counter without a guard. Some way out does not count down: usually the one where the guest hangs up.
3. Status 500 does not count as a failure with us: a single faulty page would otherwise take all backends out, one after the other. Envoy compares with the others: whoever has clearly **more** errors than the rest goes out (*outlier detection*).

</details>

### Design

1. The doorman himself is now the single point that everything depends on. What do you do?
2. Shopping baskets are in the memory of a till. So the same guest must always go to the same one. How, and what speaks against it?
3. Where would you put the check "is this guest signed in?": into the doorman, or into the backends?

<details>
<summary>Solutions</summary>

1. Two of them, with one address that moves to the other in case of failure (VRRP, keepalived), or several addresses in DNS, or anycast. In the cloud: the finished service, which is built in this way inside.
2. With a cookie or a hash of the address (*sticky sessions*). If the till dies, the baskets are gone, and the load is distributed badly. Better: the baskets in a database, and tills without a memory.
3. A rough check in the doorman keeps nonsense away early. But the backends must still check themselves, because somebody can reach them inside the network without going past the doorman.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./52-load-balancer/break.sh`, then `~/rust-labs/52-load-balancer-broken`.

**The message:** "Two things since the last change. First: on busy evenings, a till sometimes gets no guests at all any more, although it is bored. After a restart of the doorman, it is all right again. Second: a café got 2 deliveries for one order. That was exactly when the server was slow."

<details>
<summary>Solution</summary>

1. The test `whoever_leaves_is_no_longer_counted` shows it: after 10 guests who hung up, `active` stays at 10. In `pool.rs`, `Drop` is missing for `Lease`. Instead, there is a method `done()`, which `handle` calls at the end. But if the guest leaves, the future is dropped in the middle, and this line never runs. After some evenings, the counter is at 50, and everybody else always looks freer. Repair: `impl Drop for Lease`, and the lease moves into `Tracked`.
2. The test `an_order_is_not_repeated`: after a time limit, the request is sent to a second backend. Even a `POST`. "Too slow" does not mean "not done". Repair: after a time limit, answer 504, and do not repeat.
3. Lesson: both faults are invisible as long as everything is quick. So test the unpleasant ways: slow, broken off, gone.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? Which method sends the guests strictly in turn?
= round robin | roundrobin | round-robin | Round robin
! It knows nothing about how busy the backends are.

? Several load balancers, each with somewhat old numbers. Which method is best?
- Least connections
+ Two random ones, and the freer one of them
- In turn
! Chance prevents the herd, the comparison avoids the slow ones.

? A POST has broken off in the middle. What does the load balancer do?
- Send it to another backend
+ Report the error
- Wait until the backend is there again
! Nobody knows whether the order has already been carried out.

? What is a method called for which repeating changes nothing?
= idempotent | Idempotent
! GET, HEAD, PUT and DELETE are meant to be so.

? All backends fail the health check at the same time. What does doorman do?
- Refuse everybody
+ Choose among all of them
- End itself
! Probably the check is broken, not everybody at once.

? Why does the lease wander into the body of the answer?
+ Because the backend is busy until the last byte has been sent
- Because the borrow checker wants it
- To make the answer smaller
! The head of an answer says nothing about how long the rest takes.

? With which status does a load balancer say "I am full"?
= 503
! With Retry-After, so that the caller knows when to come again.

? What happens to requests under way during a reload?
- They are broken off
- They change to the new settings in the middle
+ They finish with the old settings
! Each one holds an Arc on the settings that it began with.

? Which signal makes doorman read its settings again?
= HUP | SIGHUP | hup
! An old custom that nginx and many others share.

? Why no retry after a time limit?
- It would be too complicated
+ It doubles the load exactly when there is already too much of it
- hyper does not allow it
! That is a retry storm.
```

## Common mistakes

- Counting up and down in two places, instead of with a guard.
- Taking a backend out after a single failure.
- Several layers that all repeat: 3 times in the app, 3 times in the doorman, 3 times in the library are 27 requests.
- Time limits that are longer outside than inside make sense, the other way round does not: if the guest waits for 1 second and the doorman for 30, the doorman works for nobody.
- Setting `X-Forwarded-For` newly instead of appending, or believing the first entry.
- A health check that also asks the database. If the database hangs, *all* backends are out.

## In production

Normally you do not write one, you take one: nginx, HAProxy, Envoy, or that of your cloud. If you need special behaviour, there is **Pingora** from Cloudflare, a Rust framework for exactly this: you write only the decisions (`upstream_peer`, `request_filter`), it takes care of connections, HTTP/2 and TLS. The proxy of the service mesh Linkerd is written in Rust too, with `hyper` and `tower`, and it chooses by P2C.

What is still missing in ours: TLS, HTTP/2, upgrades for WebSockets, metrics ([Metrics and traces](/programming/rust/40-observability/)), and slowly warming up new backends.

A new version of the doorman itself? The old one passes on its listening socket (systemd does it with *socket activation*), or both listen with `SO_REUSEPORT` for a moment. Then the old one gets TERM.

## The same idea in other languages

| Language | What it looks like there |
| --- | --- |
| Go | `httputil.ReverseProxy` in the standard library does the passing on. Leases with `defer`. See [the Go load balancer](/programming/go/43-load-balancer/) |
| Python | Too slow for this place in the chain, but good for tests. The question of repeating is the same: [When things fail](/programming/python/41-failure/) |
| C | nginx and HAProxy. Everything by hand, very fast |

## Oral questions

1. Explain to Zoë why strictly in turn is not fair. (See [Which one?](#which-one))
2. When may a request be repeated? ([Retries that do no harm](#retries-that-do-no-harm))
3. What can go wrong with health checks? ([Alive, or only a bit tired?](#alive-or-only-a-bit-tired))
4. How does a reload work without losing a request? ([New settings without a break](#new-settings-without-a-break))
5. Why is refusing sometimes the kindest answer? ([Better "full" than "slow for everybody"](#better-full-than-slow-for-everybody))

## Cheat sheet

| Goal | Way |
| --- | --- |
| Pass on TCP | `tokio::io::copy_bidirectional(&mut a, &mut b)` |
| Two random ones | `list.sample(&mut rand::rng(), 2).min_by_key(..)` |
| Count reliably | Guard with `impl Drop` |
| A place or no | `Arc<Semaphore>`, `try_acquire_owned()` |
| Exchange settings | `ArcSwap`: `load_full()`, `store(Arc::new(..))` |
| Time limit | `tokio::time::timeout(limit, future)` |
| End gracefully | `hyper_util::server::graceful::GracefulShutdown` |
| React to HUP | `signal(SignalKind::hangup())?.recv().await` |

## Primary sources

- [Google Cloud: report about 16 November 2021](https://status.cloud.google.com/incidents/6PM5mNd43NbMqjCZ5REh)
- [Mitzenmacher: The Power of Two Choices in Randomized Load Balancing](https://www.eecs.harvard.edu/~michaelm/postscripts/tpds2001.pdf)
- [RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html), sections 7.6 (passing on) and 9.2.2 (idempotent methods)
- [Google SRE Book: Handling Overload](https://sre.google/sre-book/handling-overload/)
- [Pingora](https://github.com/cloudflare/pingora) and [hyper](https://hyper.rs/)

```next
win You have built a doorman who distributes by load, notices illness, repeats without harm, refuses kindly, and changes his instructions in the middle of the rush.
hook Midnight. Bells, fireworks, and then the light goes out in the whole street. After two minutes it is back. The tills start. And the orders of the last quarter of an hour? "I had saved them", says Lena, pale. "I am sure. I called `write`, and it said Ok."
/programming/rust/53-storage-engine/ | A storage engine
```
