---
title: Logs, metrics and traces
description: Seeing what a running service does. Structured logs and spans with tracing, numbers for Prometheus, journeys through several services with OpenTelemetry, and what all this costs.
sidebar:
  label: Logs, metrics and traces
  order: 40
---

*Tested with Rust 1.100.1 (edition 2024), tracing 0.1, prometheus-client 0.26 and OpenTelemetry 0.33. Time: about 100 minutes with the lab.*

```story
Monday. "The till is somehow slow", says Mira. "How slow?" "Somehow." "Since when?" "Since... it feels like Friday."
Lena opens the log. 40 lines per second. `ok`. `starting`. `done`. `here 2`. `here 2` was written by herself, in October, at eleven o'clock at night.
"Nine hundred milliseconds are hiding in there somewhere", she says. Ada pulls up a chair. "You are looking for a noise in a house with all the lights off. Let us first install some switches."
```

```guess
? Your service answers in 45 milliseconds **on average**. Can it be that every tenth guest waits for almost half a second?
+ Yes
- No, then the average would be higher
! 90 guests at 5 ms and 10 guests at 400 ms: the average is 44.5 ms. The average hides exactly those who are annoyed. That is why one looks at percentiles: "99 of 100 are quicker than ..."
```

## The basics first

### Three kinds of lamps

```cards
list | Logs | What happened? Single events with details: "order 7 refused, reason: no milk"
chart | Metrics | How much, how often, how quickly? Numbers over time, cheap, good for alarms
eye | Traces | Where did the time go? The journey of one request through all services
```

Usually, they are used in this order: a **metric** raises the alarm, a **trace** shows the place, the **log** tells the reason.

### The first log

In Rust, nearly everybody uses the crate `tracing`. A second one, `tracing-subscriber`, decides what happens with the events: which ones, in which form, where to.

```bash
cargo new cafe -q
cd cafe
cargo add tracing -q
cargo add tracing-subscriber --features env-filter,json -q
cargo add tokio --features full -q
cargo add anyhow -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
```

```rust title="src/main.rs"
use tracing::{debug, error, info, warn};
use tracing_subscriber::EnvFilter;

fn main() {
    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    tracing_subscriber::fmt().with_env_filter(filter).without_time().with_ansi(false).init();

    let table = 4;
    info!(table, drink = "Latte", cents = 450, "order accepted");
    debug!(table, "looking at the stock");
    warn!(left_ml = 180, "milk is running low");
    error!(error = %std::io::Error::other("no paper"), "cannot print the receipt");
}
```

```bash
cargo build -q
./target/debug/cafe
echo "---"
RUST_LOG=debug ./target/debug/cafe | head -n 2
echo "---"
RUST_LOG=error ./target/debug/cafe
```

```text
 INFO cafe: order accepted table=4 drink="Latte" cents=450
 WARN cafe: milk is running low left_ml=180
ERROR cafe: cannot print the receipt error=no paper
---
 INFO cafe: order accepted table=4 drink="Latte" cents=450
DEBUG cafe: looking at the stock table=4
---
ERROR cafe: cannot print the receipt error=no paper
```

- `info!(table, drink = "Latte", "order accepted")`: first **fields** with names, then a fixed sentence. `table` alone is short for `table = table`.
- `%value` uses `Display`, `?value` uses `Debug`. Without a sign: numbers, texts and `bool`.
- `EnvFilter` reads the variable `RUST_LOG`. So you can make a running installation talk more without building it anew.
- `cafe` in front of the sentence is the module from which the message comes. `RUST_LOG=cafe=debug,sqlx=warn` sets a level for each one.
- `.without_time()` is only for this page, so that the output is the same each time. `.with_ansi(false)` switches off the colours.

| Level | For |
| --- | --- |
| `error!` | Somebody must do something |
| `warn!` | Strange, but it goes on |
| `info!` | Important events: started, order accepted |
| `debug!` | For searching, normally off |
| `trace!` | Every little step |

### Why fields and not sentences?

`"order for table 4 accepted, Latte, 450 cents"` can be read by a person. But a program that shall find all orders above 400 cents needs fields. With one word more, they become JSON:

```rust title="src/main.rs"
use tracing::info;

fn main() {
    tracing_subscriber::fmt().json().flatten_event(true).without_time().init();
    info!(table = 4, drink = "Latte", cents = 450, "order accepted");
    info!(table = 7, drink = "Tea", cents = 280, "order accepted");
}
```

```bash
cargo build -q
./target/debug/cafe
./target/debug/cafe | jq -r 'select(.cents > 400) | "table \(.table): \(.drink)"'
```

```text
{"level":"INFO","message":"order accepted","table":4,"drink":"Latte","cents":450,"target":"cafe"}
{"level":"INFO","message":"order accepted","table":7,"drink":"Tea","cents":280,"target":"cafe"}
table 4: Latte
```

At home, take the form for people. On the server, take JSON. The code is the same.

:::tip[First visit?]
`info!` with fields and an `EnvFilter` are enough for each small program. Read "Spans" next, since they make a log readable when many things run at the same time. Metrics and traces are for services that somebody has to look after at night.
:::

## Why this matters

On 4 January 2021, the first working day of the year, Slack was down for hours. Its engineers wanted to look at their dashboards, and the dashboards did not load either: the monitoring depended on the same overloaded network as Slack itself. They still had the raw logs and the command line, and with those they found the cause.

Two things follow from that. First: without lamps, even very good people search in the dark. Second: the lamp must not be connected to the same fuse as the thing that you want to look at.

## Objectives

After this page you can:

- write logs with levels and fields, for people and for machines
- keep the messages of one request together with spans, also in async code
- count, and measure durations, in a form that Prometheus understands
- say why an average lies, and what a percentile is
- follow a request through several services
- find out where the time goes, without guessing
- keep secrets out of the logs, and the cost small

## Prerequisites

- [Tokio](/programming/rust/32-tokio/), [Web services](/programming/rust/38-web-services/)
- Docker, for the example with traces

## Mental model

```scene
title Spans are like boxes in boxes
r box 0,0.8 "request" "id=7, 900 ms"
p box 45,0 "price" "20 ms"
b box 45,0.8 "brew" "60 ms"
s box 45,1.6 "print" "810 ms"
l list 90,0.8 "Event" "no paper"
r -- p
r -- b
r -- s
s -- l
step A span has a name, fields, a beginning and an end. The request is the outer box. | r>r "id=7" blue | r
step Each larger step opens a box of its own inside. | r>p "20 ms" green; r>b "60 ms" green; r>s "810 ms" red | p,b,s
step An event knows in which boxes it lies. So "no paper" also carries id=7. | s>l "id=7" orange | l
step And at once you can see where the 900 milliseconds are. | r>s "here!" red | s
```

## In depth

### Spans

Two orders at the same time, and their messages are mixed up. Which "done" belongs to whom?

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::sleep;
use tracing::{info, instrument};

#[instrument]
async fn order(id: u32, drink: &str) {
    info!("accepted");
    grind(if id == 1 { 30 } else { 10 }).await;
    info!("done");
}

#[instrument(skip(ms))]
async fn grind(ms: u64) {
    sleep(Duration::from_millis(ms)).await;
    info!("beans are ground");
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().without_time().with_ansi(false).with_target(false).init();
    tokio::join!(order(1, "Latte"), order(2, "Tea"));
}
```

```bash
cargo run -q
```

```text
 INFO order{id=1 drink="Latte"}: accepted
 INFO order{id=2 drink="Tea"}: accepted
 INFO order{id=2 drink="Tea"}:grind: beans are ground
 INFO order{id=2 drink="Tea"}: done
 INFO order{id=1 drink="Latte"}:grind: beans are ground
 INFO order{id=1 drink="Latte"}: done
```

`#[instrument]` above a function opens a span for each call. Its name is the name of the function, its fields are the parameters. Every message inside carries all of it, also those from `grind`, which knows nothing about an `id`.

- `skip(ms)`: do not record this parameter. `skip_all` for all of them. Necessary for large things, for secrets, and for types without `Debug`.
- `#[instrument(err)]` writes an event if the function gives `Err`.
- `fields(order_id = tracing::field::Empty)`, and later `Span::current().record("order_id", 7)`: for something that you only learn on the way.

:::caution[Never hold span.enter() across an .await]
In normal code, `let _guard = span.enter();` is fine. In async code, it is wrong: at the `.await`, the thread goes on to **another** task while the span is still open. Then foreign messages carry your number. Take `#[instrument]`, or `future.instrument(span)`. Both open and close the box at each poll.
:::

### Where does the time go?

The subscriber can report how long each span has lasted. It even distinguishes two kinds:

```rust title="src/main.rs"
use std::time::Duration;
use tokio::time::sleep;
use tracing::instrument;
use tracing_subscriber::fmt::{format::FmtSpan, time::uptime};

#[instrument]
async fn order(id: u32) {
    price().await;
    print_receipt().await;
}

#[instrument]
async fn price() {
    sleep(Duration::from_millis(20)).await;
}

#[instrument]
async fn print_receipt() {
    sleep(Duration::from_millis(30)).await;
    std::thread::sleep(Duration::from_millis(80)); // should not be here
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().with_timer(uptime()).with_ansi(false).with_span_events(FmtSpan::CLOSE).init();
    order(7).await;
}
```

```bash
cargo run -q
```

```text title="Example run"
   0.021560721s  INFO order{id=7}:price: cafe: close time.busy=37.2µs time.idle=21.3ms
   0.132994234s  INFO order{id=7}:print_receipt: cafe: close time.busy=84.3ms time.idle=27.0ms
   0.133052314s  INFO order{id=7}: cafe: close time.busy=84.6ms time.idle=48.3ms
```

- `uptime()` shows the seconds since the start instead of the date, in front of each line.
- `time.busy`: the span was really running on a thread.
- `time.idle`: it waited at an `.await`.

`price` has waited for 20 ms, and that is fine: the thread was free. `print_receipt` was **busy** for 80 ms. For async code, this is the alarm signal: here, somebody blocks the waiter. One look, and you know the difference between "the database is slow" and "we are blocking".

### What belongs in a log, and what does not

- **One important line per request**, at the end, with everything in it: route, status, duration, customer number. This is worth more than twenty small ones.
- **An error is logged once**, there where it is dealt with. Whoever only hands it on with `?` adds context, but does not log. Otherwise the same fault stands there five times.
- **Never:** passwords, tokens, card numbers, complete messages with personal data. Logs are copied, kept for a long time, and read by many.

Let the type help you:

```rust title="src/main.rs"
use std::fmt;
use tracing::info;

/// Shows itself to nobody.
struct Secret(String);

impl fmt::Debug for Secret {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("***")
    }
}

#[derive(Debug)]
#[expect(dead_code, reason = "only shown with Debug")]
struct Login {
    user: &'static str,
    password: Secret,
}

fn main() {
    tracing_subscriber::fmt().without_time().with_ansi(false).init();
    let login = Login { user: "zoe", password: Secret("croissant".into()) };
    info!(?login, "somebody logs in");
    println!("the password still exists, {} characters", login.password.0.len());
}
```

```bash
cargo run -q
```

```text
 INFO cafe: somebody logs in login=Login { user: "zoe", password: *** }
the password still exists, 9 characters
```

The crate `secrecy` has a finished type like this one, and it also wipes the memory afterwards.

### What does it cost?

```rust title="src/main.rs"
use std::hint::black_box;
use std::time::Instant;
use tracing::{debug, info};

fn main() {
    tracing_subscriber::fmt().json().with_writer(std::io::sink).with_max_level(tracing::Level::INFO).init();
    let rounds = 1_000_000_u32;

    let start = Instant::now();
    for number in 0..rounds {
        debug!(number = black_box(number), "switched off");
    }
    println!("switched off: {:>5.1} ns per message", start.elapsed().as_nanos() as f64 / f64::from(rounds));

    let start = Instant::now();
    for number in 0..rounds {
        info!(number = black_box(number), "switched on");
    }
    println!("as JSON:      {:>5.0} ns per message", start.elapsed().as_nanos() as f64 / f64::from(rounds));
}
```

```bash
cargo run -q --release
```

```text title="Example run"
switched off:   0.4 ns per message
as JSON:        998 ns per message
```

A message that is switched off costs next to nothing, so leave `debug!` in the code. But note: the arguments are only calculated if the message is on. That is why it is a macro. If you calculate something **before** it, it costs always.

One that is switched on costs the formatting, and above all the **writing**. By default, each line goes to stdout at once, and if the reader at the other end is slow, your service waits. The crate `tracing-appender` puts a queue and a separate thread in between (`non_blocking`). If the queue is full, it throws messages away instead of stopping the service. Usually, this is the right decision, but you should know about it.

### Metrics

A counter in memory that is read every 15 seconds. That is all. The usual system is **Prometheus**: it calls the address `/metrics` of each service regularly and stores the numbers.

```bash
cargo add prometheus-client -q
```

```rust title="src/main.rs"
use prometheus_client::encoding::{EncodeLabelSet, text::encode};
use prometheus_client::metrics::{counter::Counter, family::Family, gauge::Gauge, histogram::Histogram};
use prometheus_client::registry::Registry;

#[derive(Clone, Debug, Hash, PartialEq, Eq, EncodeLabelSet)]
struct Labels {
    route: &'static str,
    status: u16,
}

struct Metrics {
    requests: Family<Labels, Counter>,
    in_house: Gauge,
    seconds: Histogram,
}

impl Metrics {
    fn new(registry: &mut Registry) -> Self {
        let m = Metrics {
            requests: Family::default(),
            in_house: Gauge::default(),
            seconds: Histogram::new([0.01, 0.05, 0.1, 0.5, 1.0]),
        };
        registry.register("http_requests", "Requests by route and status", m.requests.clone());
        registry.register("http_in_flight", "Requests in the house right now", m.in_house.clone());
        registry.register("http_request_seconds", "Duration of a request", m.seconds.clone());
        m
    }
}

fn main() -> Result<(), std::fmt::Error> {
    let mut registry = Registry::default();
    let metrics = Metrics::new(&mut registry);

    metrics.in_house.set(3);
    for (status, seconds) in [(200, 0.02), (200, 0.03), (200, 0.07), (503, 0.8)] {
        metrics.requests.get_or_create(&Labels { route: "/orders/{id}", status }).inc();
        metrics.seconds.observe(seconds);
    }

    let mut text = String::new();
    encode(&mut text, &registry)?;
    print!("{text}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
# HELP http_requests Requests by route and status.
# TYPE http_requests counter
http_requests_total{route="/orders/{id}",status="200"} 3
http_requests_total{route="/orders/{id}",status="503"} 1
# HELP http_in_flight Requests in the house right now.
# TYPE http_in_flight gauge
http_in_flight 3
# HELP http_request_seconds Duration of a request.
# TYPE http_request_seconds histogram
http_request_seconds_sum 0.92
http_request_seconds_count 4
http_request_seconds_bucket{le="0.01"} 0
http_request_seconds_bucket{le="0.05"} 2
http_request_seconds_bucket{le="0.1"} 3
http_request_seconds_bucket{le="0.5"} 3
http_request_seconds_bucket{le="1.0"} 4
http_request_seconds_bucket{le="+Inf"} 4
# EOF
```

| Kind | Can | For |
| --- | --- | --- |
| **Counter** | Only go up | Requests, errors, bytes. The rate per second is calculated from it later |
| **Gauge** | Go up and down | Queue length, connections, temperature |
| **Histogram** | Sort values into boxes | Durations, sizes |

Read the histogram like this: `le` means "less or equal". 2 requests took up to 0.05 seconds, 3 up to 0.1, all 4 up to 1.0. The numbers include those of the smaller boxes. From this, Prometheus estimates percentiles. The boxes are fixed, so put them where it matters: if you have promised 200 ms, there must be a limit at 0.2.

`# EOF` at the end belongs to the format (OpenMetrics).

In a web service, a small handler gives out this text at `/metrics`, and one layer counts all requests. All of these types are atomics behind an `Arc`, so counting costs only some nanoseconds, and cloning shares them.

:::caution[Labels: few and known]
Each new combination of labels is a new row of numbers in Prometheus, for ever. Route and status: 20 times 10 are 200 rows. With the customer number as a label, these become millions, and Prometheus dies of it. This is called *cardinality*. So take the **pattern** `/orders/{id}`, never the real address `/orders/4711`. Customer numbers belong in logs and traces.
:::

What should you measure? For each service, the **RED** method: **R**ate (requests per second), **E**rrors, **D**uration. For each resource with a limit (pool, queue, processor), the **USE** method: **U**tilisation, **S**aturation (how many are waiting), **E**rrors.

### The average lies

```rust title="src/main.rs"
fn percentile(sorted: &[u32], percent: usize) -> u32 {
    sorted[(sorted.len() * percent / 100).min(sorted.len() - 1)]
}

fn main() {
    let mut times = vec![5; 90];
    times.extend(vec![400; 10]);
    times.sort_unstable();
    let average = f64::from(times.iter().sum::<u32>()) / times.len() as f64;
    println!("average {average} ms");
    println!("p50 {} ms, p90 {} ms, p99 {} ms", percentile(&times, 50), percentile(&times, 90), percentile(&times, 99));
}
```

```bash
cargo run -q
```

```text
average 44.5 ms
p50 5 ms, p90 400 ms, p99 400 ms
```

```bars
title The same 100 requests, four numbers
p50, half are quicker | 2 | 5 ms | green
average | 11 | 44.5 ms | gray
p90 | 100 | 400 ms | red
p99 | 100 | 400 ms | red
```

**p99 = 400 ms** means: 99 of 100 are at least as quick, one is slower or equal. "Only one percent", you may think. But if a page needs 50 requests, 40 percent of all pages meet at least one of them (1 minus 0.99 to the power of 50).

And never average percentiles: the mean of the p99 of ten servers is a number without a meaning. Add up the histograms, then calculate.

### Traces: across the borders of services

A span ends at the border of the program. For the journey to go on in the next service, the caller sends a number along, in the header `traceparent`. **OpenTelemetry** is the common standard for it, with libraries for all languages. For looking at it, we start Jaeger:

```bash
docker run --rm -d --name rust-jaeger -p 127.0.0.1:56686:16686 -p 127.0.0.1:54317:4317 jaegertracing/jaeger:2.23.0 > container.txt
cargo add opentelemetry opentelemetry_sdk opentelemetry-http tracing-opentelemetry -q
cargo add opentelemetry-otlp --features grpc-tonic -q
cargo add axum -q
cargo add reqwest --no-default-features -q
```

Port 4317 (here 54317) receives the spans, 16686 (here 56686) has the page to look at. The program plays two services: the till, and the kitchen with a web server of its own.

```rust title="src/main.rs"
use axum::http::HeaderMap;
use axum::{Router, routing::get};
use opentelemetry::{global, trace::TracerProvider};
use opentelemetry_http::{HeaderExtractor, HeaderInjector};
use opentelemetry_otlp::{SpanExporter, WithExportConfig};
use opentelemetry_sdk::{Resource, propagation::TraceContextPropagator, trace::SdkTracerProvider};
use std::time::Duration;
use tokio::time::sleep;
use tracing::{Instrument, Span, info_span, instrument};
use tracing_opentelemetry::OpenTelemetrySpanExt;
use tracing_subscriber::prelude::*;

// ---- the till ----

#[instrument]
async fn order(drink: &str) -> Result<String, reqwest::Error> {
    look_up_price().await;
    let mut headers = HeaderMap::new();
    let context = Span::current().context();
    global::get_text_map_propagator(|p| p.inject_context(&context, &mut HeaderInjector(&mut headers)));
    println!("sent along: {:?}", headers["traceparent"]);
    reqwest::Client::new().get("http://127.0.0.1:8501/brew").headers(headers).send().await?.text().await
}

#[instrument]
async fn look_up_price() {
    sleep(Duration::from_millis(20)).await;
}

// ---- the kitchen ----

async fn brew(headers: HeaderMap) -> &'static str {
    let span = info_span!("brew");
    let caller = global::get_text_map_propagator(|p| p.extract(&HeaderExtractor(&headers)));
    if let Err(problem) = span.set_parent(caller) {
        eprintln!("no connection to the caller: {problem}");
    }
    async {
        sleep(Duration::from_millis(80)).await;
        "one Latte"
    }
    .instrument(span)
    .await
}

// ---- both ----

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let exporter = SpanExporter::builder().with_tonic().with_endpoint("http://127.0.0.1:54317").build()?;
    let provider = SdkTracerProvider::builder()
        .with_resource(Resource::builder().with_service_name("cafe").build())
        .with_batch_exporter(exporter)
        .build();
    global::set_text_map_propagator(TraceContextPropagator::new());
    tracing_subscriber::registry()
        .with(tracing_subscriber::EnvFilter::new("cafe=info"))
        .with(tracing_opentelemetry::layer().with_tracer(provider.tracer("cafe")))
        .init();

    let listener = tokio::net::TcpListener::bind("127.0.0.1:8501").await?;
    tokio::spawn(async move { axum::serve(listener, Router::new().route("/brew", get(brew))).await });

    println!("{}", order("Latte").await?);
    provider.shutdown()?; // sends what is still waiting
    Ok(())
}
```

```bash
cargo run -q
```

```text title="Example run"
sent along: "00-916a7b9ec67545f25e2c12be2e916c69-84a8525f55e6fbc5-01"
one Latte
```

Now open `http://127.0.0.1:56686` in the browser, choose the service `cafe`, and click on the trace. Or ask with `curl`:

```bash
sleep 1
from=$(date -u -d '-1 hour' +%Y-%m-%dT%H:%M:%SZ)
to=$(date -u -d '+1 minute' +%Y-%m-%dT%H:%M:%SZ)
curl -s "http://127.0.0.1:56686/api/v3/traces?query.service_name=cafe&query.start_time_min=$from&query.start_time_max=$to" |
  jq -r '[.result.resourceSpans[].scopeSpans[].spans[]] | sort_by(.startTimeUnixNano)[] |
    "\(.name): \(((.endTimeUnixNano | tonumber) - (.startTimeUnixNano | tonumber)) / 10000000 | floor * 10) ms, parent \(.parentSpanId // "none")"'
docker stop rust-jaeger > container.txt
```

```text title="Example run"
order: 100 ms, parent none
look_up_price: 20 ms, parent 84a8525f55e6fbc5
brew: 80 ms, parent 84a8525f55e6fbc5
```

`brew` has a parent, although it ran in another "service". This is the whole trick: `traceparent` has the form `00-TRACE-SPAN-01`. The kitchen takes over the number of the trace and enters the span of the caller as the parent.

- `inject_context` writes the header, `extract` reads it. For axum and reqwest, there are finished layers for this, so nobody has to do it by hand in each handler.
- Nobody stores all traces. **Sampling** picks some: for example 1 percent of the normal ones, and all with errors.
- Write the trace number into every log line. Then you get from the trace to the log with one click.

## Worked example

Back to Monday. "Somehow slow." Lena puts a span around each step and looks at the end of one order. What does she do with it?

```bash
cargo remove opentelemetry opentelemetry_sdk opentelemetry-http tracing-opentelemetry opentelemetry-otlp axum reqwest prometheus-client -q
```

```rust title="src/main.rs"
use std::sync::Arc;
use std::time::Duration;
use tokio::{sync::Mutex, time::sleep};
use tracing::{Instrument, info_span, instrument};
use tracing_subscriber::fmt::{format::FmtSpan, time::uptime};

#[instrument(skip(printer))]
async fn order(id: u32, printer: Arc<Mutex<()>>) {
    sleep(Duration::from_millis(15)).instrument(info_span!("price")).await;
    sleep(Duration::from_millis(40 + 5 * u64::from(id))).instrument(info_span!("brew")).await;
    let paper = printer.lock().instrument(info_span!("wait_for_printer")).await;
    sleep(Duration::from_millis(300)).instrument(info_span!("print")).await;
    drop(paper);
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt().with_timer(uptime()).with_ansi(false).with_target(false).with_span_events(FmtSpan::CLOSE).init();
    let printer = Arc::new(Mutex::new(()));
    let orders = (1..=3).map(|id| tokio::spawn(order(id, Arc::clone(&printer))));
    for order in orders.collect::<Vec<_>>() {
        order.await.unwrap();
    }
}
```

```bash
cargo run -q | grep 'id=3'
cd ..
```

```text title="Example run"
   0.016778594s  INFO order{id=3}:price: close time.busy=27.1µs time.idle=16.3ms
   0.073123048s  INFO order{id=3}:brew: close time.busy=18.8µs time.idle=56.2ms
   0.665982790s  INFO order{id=3}:wait_for_printer: close time.busy=22.0µs time.idle=593ms
   0.966974617s  INFO order{id=3}:print: close time.busy=31.4µs time.idle=301ms
   0.967052521s  INFO order{id=3}: close time.busy=531µs time.idle=966ms
```

**1. Read the largest number.** `print` takes 300 ms. That is a lot, but it is not 900.

**2. Look for waiting.** `wait_for_printer`: 600 ms. The third guest waits until two others have been printed.

**3. Understand the cause.** One printer, one lock, three guests at the same time. On Friday, the new receipts with a logo were introduced. Before that, printing took 30 ms.

**4. Decide.** The guest does not need to wait for paper at all. Printing goes into a queue with a worker of its own. The answer to the guest is then finished after about 70 ms.

Notice what was **not** done: nobody has optimised the price or the brewing. Without the numbers, somebody would certainly have done that.

**What you should remember:** Put a span around everything that **waits** for something. The time of waiting is nearly always the answer, and it does not show up in any other measurement.

## Demo lab

1. `./40-observability/setup.sh`, then `cd ~/rust-labs/40-observability`.
2. A finished little service without any lamps. You add: a layer that writes exactly one line per request with route, status and duration; metrics at `/metrics` (RED, with a histogram); and a request number in every message, also those from deep inside.
3. The tests catch the log in memory and read it. They also check that the token never appears, and that `/orders/1` and `/orders/2` are the same row in the metrics.
4. `cargo test`, then compare with the solution, then `./40-observability/teardown.sh`.

## Exercises

**Recall**

1. What is the difference between an event and a span?
2. Which three kinds of metrics are there? One example each.
3. What does "p95 = 120 ms" mean?

**Apply**

4. Write an event of the level `warn` with the fields `branch` and `error` (as `Display`).
5. Put `#[instrument]` above `async fn login(user: &str, password: &str)`. What must you think of?
6. You promise "99 percent of all requests below 300 ms". Which box limits does your histogram need?

**Troubleshoot**

7. Messages of different customers have the wrong request number, only under load. What do you look for?
8. After a release, the memory use of Prometheus has become ten times as large. What has probably changed?
9. The last lines before a crash are always missing in the log. Name a possible reason.

**Design**

10. Which four alarms would you set for a web service, and which ones not?
11. How do you find the cause when 1 of 1,000 requests takes 8 seconds?
12. Who monitors the monitoring?

<details>
<summary>Solutions</summary>

1. An event is a moment. A span has a beginning and an end, and contains events and other spans.
2. Counter (requests), gauge (length of a queue), histogram (duration).
3. 95 of 100 requests took at most about 120 ms.
4. `warn!(branch, error = %problem, "cannot reach the branch");`.
5. The password would be recorded. `#[instrument(skip(password))]`, better a type that never shows itself.
6. In any case, one at exactly 0.3, and some around it: 0.05, 0.1, 0.2, 0.3, 0.5, 1.
7. For `span.enter()` in async code, with the guard across an `.await`. Under load, other tasks run in between.
8. A new label with many different values, for example a customer number, or the real address instead of the pattern.
9. The writer is `non_blocking`, and its guard was dropped too early, or `std::process::exit` or `abort` ended the program before the queue was empty.
10. Rate of errors, p99 of the duration, saturation (pool or queue nearly full), and "no more requests at all". Not: processor above 80 percent. An alarm should say that **guests** notice something.
11. With traces that keep all slow ones (sampling at the end, *tail sampling*). Then look at the longest span, and at what is waiting there. If necessary, more spans in this place.
12. Something outside, on another fuse: an outside service that expects a sign of life, or a second, small Prometheus. See Slack.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./40-observability/break.sh`, then `~/rust-labs/40-observability-broken`.

**The message:** "Prometheus is swelling up, half of the log lines have the request number of somebody else, and the security team has found a token in the log."

<details>
<summary>Solution</summary>

1. `cargo test` confirms all three.
2. **Prometheus:** the label `route` has `request.uri().path()`, so there is one row per order. Repair: `MatchedPath` from axum, the pattern.
3. **Wrong numbers:** in the layer stands `let _guard = span.enter();`, and after it `next.run(request).await`. At the first `.await`, the thread takes over the next request, and the span is still open. Repair: `next.run(request).instrument(span).await`.
4. **The token:** the span is made with `?request.headers()`. Repair: only take single, harmless fields. A list of what is **allowed** is safer than a list of what is forbidden.
5. Lesson: all three faults never show themselves with a single request on your own computer. Therefore test logs and metrics, just like everything else.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What tells you most quickly that something is wrong in general?
+ A metric
- A log line
- A trace
! Then the trace shows the place, and the log the reason.

? What does the sign % do in info!(error = %problem)?
- It calculates percent
+ It uses Display
- It hides the value
! The question mark uses Debug.

? Which attribute opens a span for each call of a function?
= instrument | #[instrument] | tracing::instrument
! The parameters become fields, unless you skip them.

? Why is span.enter() dangerous in async code?
- It is too slow
+ At the .await, the span stays open while other tasks run on the thread
- It does not compile
! Use #[instrument] or .instrument(span).

? A span shows a large time.busy and a small time.idle in an async function. What does it mean?
- The database is slow
+ Something is calculating or blocking on the thread
- The network is slow
! Waiting at an .await would be idle.

? Which kind of metric fits the number of requests since the start?
= counter
! It only goes up. The rate is calculated from it.

? Why does a customer number not belong in a label?
+ Each value makes a new row for ever, and Prometheus runs out of memory
- Labels can only hold texts
- It is too slow to count
! It belongs in logs and traces.

? 90 requests take 5 ms, 10 take 400 ms. What is the p50 in ms?
= 5
! Half of them are at least as quick as this. The average of 44.5 describes nobody.

? How does a second service know that it belongs to the same trace?
- Through the time
- Through the IP address
+ Through a header with the number of the trace
! It is called traceparent.

? Where should an error be logged?
- In every function that it passes through
+ Once, where it is dealt with
- Never, metrics are enough
! In between, you only add context.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| `println!` in a service | No level, no fields, no filter | `tracing` |
| Text with values glued in | Nobody can filter it | Fields |
| `?request`, `?config` | Secrets in the log | Single fields, `Secret` types |
| The real address as a label | Too many rows | `MatchedPath` |
| Only averages | The annoyed guests are invisible | p50, p95, p99 |
| An alarm for each little thing | Nobody looks any more | Only what guests notice |

## In production

- Write logs to stdout. Collecting, sending and deleting them is the task of the surroundings (systemd, Docker, Kubernetes).
- Put the version of the program into each start message and into a metric (`build_info`). The first question in each incident is: "Has something been released?"
- Install a panic hook that writes the panic as an event with `error!`. Otherwise it stands on stderr without a request number.
- For async programs: `tokio-console` shows living tasks, and `tokio-metrics` measures how long tasks wait until they get their turn.
- Try out in quiet times whether you find an artificial fault with your lamps. What is missing then would also be missing at night.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Logs with fields | `tracing` | [`logging`](/programming/python/21-logging/), `structlog` | `log/slog` |
| Context of a request | Spans | `contextvars` | `context.Context`, handed through by hand |
| Metrics | `prometheus-client`, `metrics` | `prometheus_client` | [`client_golang`](/programming/go/33-metrics-and-traces/) |
| Traces | OpenTelemetry | OpenTelemetry | OpenTelemetry |

The metrics and the traces look the same in all languages. That is the purpose of the standards: Jaeger shows one journey through a service in Go and one in Rust in the same picture.

## Oral questions

1. What are logs, metrics and traces each good for, and in which order do you use them? (See [Three kinds of lamps](#three-kinds-of-lamps).)
2. Explain why spans need special care in async code. ([Spans](#spans))
3. Why does the average lie, and what do you do instead? ([The average lies](#the-average-lies))
4. How does a trace get across the border of a service? ([Traces](#traces-across-the-borders-of-services))
5. A service is "somehow slow". Describe your way to the cause. ([Worked example](#worked-example))

## Cheat sheet

```rust norun
tracing_subscriber::fmt().json().with_env_filter(EnvFilter::from_default_env()).init();
info!(table, cents = 450, error = %e, items = ?list, "fixed sentence");
#[instrument(skip(password), err)] async fn login(..) { }
future.instrument(info_span!("name", id)).await      // never span.enter() across .await
.with_span_events(FmtSpan::CLOSE)                    // time.busy, time.idle

Family<Labels, Counter>    .get_or_create(&labels).inc()
Gauge                      .set(3)  .inc()  .dec()
Histogram::new([0.05, 0.1, 0.3, 1.0])    .observe(seconds)
encode(&mut text, &registry)?                        // at /metrics

RUST_LOG=info,cafe=debug,sqlx=warn
```

## Primary sources

- [tracing](https://docs.rs/tracing) and [tracing-subscriber](https://docs.rs/tracing-subscriber)
- [Prometheus: histograms](https://prometheus.io/docs/practices/histograms/) and [names and labels](https://prometheus.io/docs/practices/naming/)
- [OpenTelemetry for Rust](https://opentelemetry.io/docs/languages/rust/) and [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [Google SRE book: monitoring](https://sre.google/sre-book/monitoring-distributed-systems/)
- [Slack's outage on January 4th 2021](https://slack.engineering/slacks-outage-on-january-4th-2021/)

```next
win You no longer guess. "Somehow slow" has become "600 milliseconds of waiting for the printer, since Friday".
hook Printing now goes into a queue. But on Thursday, the worker crashes, with a receipt in its hand. Is this one lost now, or will it be printed twice? Unfortunately, there is no third possibility. Or is there?
/programming/rust/41-grpc-and-queues/ | gRPC and message queues
```
