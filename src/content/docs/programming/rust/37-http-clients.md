---
title: HTTP clients
description: Asking other services over HTTP with reqwest. Time limits, trying again without doing damage, limits for size and number, connections that are used again, and tests against a server of your own.
sidebar:
  label: HTTP clients
  order: 37
---

*Tested with Rust 1.100.1 (edition 2024), reqwest 0.13 and Tokio 1.55. Time: about 100 minutes with the lab.*

```story
Tuesday. Mira's tool orders 20 kilograms of beans from the supplier. It waits. It waits. Then: "error: connection closed".
"So it has not worked", says Ben, and presses Enter again. The same error. Once more.
On Thursday, a lorry stands in front of the café. 60 kilograms. All three orders had arrived. Only the **answers** had been lost.
Lena strokes one of the bags. "How can I know whether an order has arrived if the answer is missing?" "You can't", says Ada. "Nobody can. But you can build it so that it doesn't matter."
```

```guess
? A service is overloaded and answers slowly. Its 1,000 clients give up after one second, and each tries again three times. What happens?
- The service recovers, because the clients give up earlier
+ It gets up to four times the load, and does not get up again
- Nothing, the requests are the same
! This is called a retry storm. Trying again is medicine for small, short faults, and poison for overload. You will learn how to give the right dose.
```

## The basics first

### Something to ask

For this page we need a server that behaves badly on purpose. Here it is, in Python. You do not have to understand it, just let it run:

```bash
cargo new supplier -q
cd supplier
cargo add reqwest --features json,query,stream -q
cargo add tokio --features full -q
cargo add serde --features derive -q
cargo add anyhow fastrand -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml

cat > server.py << 'END'
import json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

orders, state = {}, {"flaky": 0, "connections": 0, "requests": 0}

class Supplier(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def setup(self):
        state["connections"] += 1
        super().setup()
    def log_message(self, *args):
        pass
    def answer(self, status, value, **headers):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for name, text in headers.items():
            self.send_header(name.replace("_", "-"), text)
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/price/arabica":
            self.answer(200, {"kind": "arabica", "cents": 1890})
        elif path == "/slow":
            time.sleep(3)
            self.answer(200, "at last")
        elif path == "/flaky":
            state["flaky"] += 1
            if state["flaky"] % 3:
                self.answer(503, {"error": "busy"}, Retry_After="0")
            else:
                self.answer(200, "good")
        elif path == "/echo":
            self.answer(200, {"path": self.path, "agent": self.headers["User-Agent"]})
        elif path == "/state":
            self.answer(200, {"orders": len(orders), "connections": state["connections"]})
        elif path == "/endless":
            self.send_response(200)
            self.end_headers()
            while True:
                self.wfile.write(b"beans " * 10000)
        else:
            self.answer(404, {"error": "no such thing"})
    def do_POST(self):
        order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        key = self.headers["Idempotency-Key"] or f"without key {len(orders)}"
        first_time = key not in orders
        orders.setdefault(key, order)
        if first_time:
            self.close_connection = True    # the order is in, but the answer is lost
        else:
            self.answer(201, {"accepted": orders[key]["kilos"]})

class Quiet(ThreadingHTTPServer):
    def handle_error(self, request, address):
        pass

Quiet(("127.0.0.1", 8300), Supplier).serve_forever()
END
python3 server.py > server.log 2>&1 &
echo $! > server.pid
sleep 1
```

### The first request

```rust title="src/main.rs"
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Price {
    kind: String,
    cents: u32,
}

#[tokio::main]
async fn main() -> Result<(), reqwest::Error> {
    let response = reqwest::get("http://127.0.0.1:8300/price/arabica").await?;
    println!("{}", response.status());
    let price: Price = response.json().await?;
    println!("{} costs {} cents", price.kind, price.cents);
    Ok(())
}
```

```bash
cargo run -q
```

```text
200 OK
arabica costs 1890 cents
```

There are **two** `.await`, because there are two waits:

1. `get(...).await`: until the **head** of the answer is there, with status and headers.
2. `json().await`: until the **body** has arrived and has become a `Price`, with serde.

A short reminder about HTTP: a request has a method (`GET` reads, `POST` brings something), an address, headers, and perhaps a body. The answer has a status number: 2xx good, 4xx you have made a mistake, 5xx the server has a problem. More about it in [HTTP](/networking/26-http/).

### An error is not always an error

```rust title="src/main.rs"
#[tokio::main]
async fn main() {
    let missing = reqwest::get("http://127.0.0.1:8300/price/tea").await;
    println!("404:           {:?}", missing.map(|r| r.status()));

    let missing = reqwest::get("http://127.0.0.1:8300/price/tea").await.and_then(|r| r.error_for_status());
    println!("checked:       {}", missing.unwrap_err());

    let nobody = reqwest::get("http://127.0.0.1:1/").await;
    println!("nobody there:  {}", nobody.unwrap_err());
}
```

```bash
cargo run -q
```

```text
404:           Ok(404)
checked:       HTTP status client error (404 Not Found) for url (http://127.0.0.1:8300/price/tea)
nobody there:  error sending request for url (http://127.0.0.1:1/)
```

For `reqwest`, "404" is a **successful** conversation: question asked, answer received. Only `error_for_status()` makes an `Err` out of 4xx and 5xx. If you forget it, your program tries to read a price out of an error page, and reports a confusing JSON error.

```cards
yes | Answer 2xx | It worked
no | Answer 4xx | The question was wrong. Asking again does not help
bell | Answer 5xx | The server has a problem. Later, perhaps
bad | No answer | Nobody knows whether it has worked
```

:::tip[First visit?]
Remember `error_for_status()` and "Time limits", since without these two, no client is finished. Read "Trying again" before you ever write a loop around a request.
:::

## Why this matters

On 20 September 2015, a part of Amazon's database service DynamoDB in us-east-1 became slow for a short moment. The storage servers asked an internal service for their list of tasks, did not get it within the time limit, and tried again. All of them, again and again. The internal service was so busy with these repeated questions that it could not get up any more. Even adding more capacity was not possible at first, because of the load. Amazon had to pause the questions. In total, it took about five hours, and many other services were pulled down with it.

The first cause was small. The repetition made it large. A good client is polite, above all when the other side is not well.

## Objectives

After this page you can:

- send requests and turn answers into types
- set the right time limits, and explain what each one covers
- decide which failures may be tried again, and how
- make orders safe against lost answers, with an idempotency key
- limit how much you accept and how many requests you send
- use connections again
- test a client without the internet

## Prerequisites

- [Tokio](/programming/rust/32-tokio/), [Data formats](/programming/rust/36-data-formats/), [Errors](/programming/rust/15-errors/)
- [HTTP](/networking/26-http/)

## Mental model

```scene
title Three ways of losing a request
c laptop 0,0.8 "Client" ""
s server 73,0.8 "Supplier" ""
d db 100,0.8 "Orders" ""
c -- s
s -- d
step Case 1: the request does not arrive at all. Nothing has happened. Trying again is right. | c>s "order" red | c
step Case 2: the server has begun, and then dies. Is the order in, or not? Unknown. | c>s "order" blue; s>d "?" orange | s
step Case 3: everything has worked. Only the answer is lost. | c>s>d "order" green; s>c "yes!" red | d
step Seen from the client, all three look exactly the same: silence. That is why trying again needs a plan. | c>c "?" red | c
```

## In depth

### One client for everything

`reqwest::get` builds a new client for each call. For more than one request, make **one** `Client` and use it again. It keeps connections open and uses them for the next request (*keep-alive*):

```rust title="src/main.rs"
use reqwest::Client;
use std::time::Duration;

const BASE: &str = "http://127.0.0.1:8300";

async fn connections() -> Result<u64, reqwest::Error> {
    #[derive(serde::Deserialize)]
    struct State {
        connections: u64,
    }
    Ok(reqwest::get(format!("{BASE}/state")).await?.json::<State>().await?.connections)
}

#[tokio::main]
async fn main() -> Result<(), reqwest::Error> {
    let before = connections().await?;
    for _ in 0..20 {
        reqwest::get(format!("{BASE}/price/arabica")).await?.bytes().await?;
    }
    let middle = connections().await?;

    let client = Client::builder()
        .user_agent("cafe-orders/1.0")
        .connect_timeout(Duration::from_secs(2))
        .timeout(Duration::from_secs(10))
        .build()?;
    for _ in 0..20 {
        client.get(format!("{BASE}/price/arabica")).send().await?.bytes().await?;
    }
    let after = connections().await?;
    println!("20 requests, always new: {} connections", middle - before - 1);
    println!("20 requests, one client: {} connection", after - middle - 1);
    Ok(())
}
```

```bash
cargo run -q
```

```text title="Example run"
20 requests, always new: 20 connections
20 requests, one client: 1 connection
```

With `https`, a new connection costs two to three journeys there and back before the first byte of your question is on its way. At 50 milliseconds per journey, that is over 100 milliseconds, for nothing.

`Client` is an `Arc` inside: `client.clone()` is cheap, and all clones share the same connections. Put it into your state once, at the start.

### Time limits

**reqwest has no time limit unless you set one.** Without it, a silent server holds your task for ever.

```boxes
title Which time limit covers what?
row Course
seg connect | TCP, TLS | blue | 2
seg wait | the server is thinking | gray | 3
seg body | the answer arrives | green | 3
row connect_timeout
seg only this | | orange | 2
seg | | gray | 6
row read_timeout
seg | | gray | 2
seg read_timeout | longest break without any data | purple | 6
row timeout
seg timeout | everything together | red | 8
```

```rust title="src/main.rs"
use std::error::Error;
use std::time::Duration;

#[tokio::main]
async fn main() -> Result<(), reqwest::Error> {
    let client = reqwest::Client::builder().timeout(Duration::from_secs(10)).build()?;
    let url = "http://127.0.0.1:8300/slow";

    let problem = client.get(url).timeout(Duration::from_millis(200)).send().await.unwrap_err();
    println!("{problem}");
    println!("because: {:?}", problem.source().map(ToString::to_string));
    println!("timeout {}, connect {}, status {:?}", problem.is_timeout(), problem.is_connect(), problem.status());
    Ok(())
}
```

```bash
cargo run -q
```

```text
error sending request for url (http://127.0.0.1:8300/slow)
because: Some("operation timed out")
timeout true, connect false, status None
```

- The limit on the single request beats the one on the client.
- For small answers: `connect_timeout` 1 to 3 seconds, and `timeout` a little longer than the slowest normal answer (p99 of your measurements).
- For large downloads, `timeout` is wrong, since a good download may take an hour. There: `read_timeout`, "30 seconds without a single byte".
- `source()` has the actual reason. `anyhow` with `{:#}` prints the whole chain.

And think of the **chain**: a guest waits for at most 3 seconds. Your server calls a second one with a limit of 10 seconds. Then it works for 7 seconds for a guest who has gone. The limits must become **smaller** from outside to inside.

### Sending something

```rust title="src/main.rs"
use reqwest::{Client, Url, header};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut headers = header::HeaderMap::new();
    let mut token = header::HeaderValue::from_str(&format!("Bearer {}", "secret-token"))?;
    token.set_sensitive(true);
    headers.insert(header::AUTHORIZATION, token);
    println!("{headers:?}");
    let client = Client::builder().user_agent("cafe/1.0").default_headers(headers).build()?;

    let echo = client
        .get("http://127.0.0.1:8300/echo")
        .query(&[("kind", "dark & strong"), ("page", "2")])
        .send()
        .await?
        .text()
        .await?;
    println!("{echo}");

    let mut url = Url::parse("http://127.0.0.1:8300/price")?;
    url.path_segments_mut().expect("has a path").push("../secret?x");
    println!("{url}");
    Ok(())
}
```

```bash
cargo run -q
```

```text
{"authorization": Sensitive}
{"path": "/echo?kind=dark+%26+strong&page=2", "agent": "cafe/1.0"}
http://127.0.0.1:8300/price/..%2Fsecret%3Fx
```

- `query` turns special characters into a safe form: a space becomes `+`, `&` becomes `%26`. **Never** build addresses with `format!` from foreign texts. With `path_segments_mut().push(...)`, a foreign name stays one single part of the path, even if there is `../` in it.
- `set_sensitive(true)`: `Debug` then only prints `Sensitive`. So the token does not end up in a log.
- `.json(&value)` sends a type as JSON, `.body(bytes)` anything at all.

### Trying again

Which failures may be tried again?

| What happened | Again? |
| --- | --- |
| The connection could not be made (`is_connect()`) | Yes, nothing has arrived |
| 429 Too Many Requests, 503 Service Unavailable | Yes, after a pause. `Retry-After` says how long |
| 500, 502, 504, time limit, connection broken off | Only if repeating does no harm |
| 400, 401, 403, 404, 422 | No. The same question gets the same answer |

"Does no harm" has a name: **idempotent**. Doing it twice has the same effect as doing it once. `GET`, `PUT` ("the stock **is** 5") and `DELETE` are meant to be like this. `POST` ("**one more** order") is not.

And how long do you wait in between? Four rules:

1. **Longer each time** (*exponential backoff*): 100 ms, 200, 400, 800 ...
2. **With chance** (*jitter*). If 1,000 clients were cut off at the same moment, they would otherwise all come back at the same moment.
3. **An upper limit** for the number of tries (3 is plenty) and for the total time.
4. **Only in one place.** If three layers try three times each, the last one gets 27 requests.

```bars
title Requests that arrive at the bottom when each layer tries 3 times
1 layer | 11 | 3 | green
2 layers | 33 | 9 | orange
3 layers | 100 | 27 | red
```

```rust title="src/main.rs"
use anyhow::{Context, bail};
use reqwest::{Client, Response, StatusCode, header::RETRY_AFTER};
use std::time::Duration;
use tokio::time::sleep;

/// Asks up to `times` times. Only for requests that may be repeated.
async fn get_patiently(client: &Client, url: &str, times: u32) -> anyhow::Result<Response> {
    let mut longest = Duration::from_millis(100);
    for attempt in 1.. {
        let mut pause = longest.mul_f64(fastrand::f64());
        let problem = match client.get(url).send().await {
            Ok(r) if matches!(r.status(), StatusCode::TOO_MANY_REQUESTS | StatusCode::SERVICE_UNAVAILABLE) => {
                if let Some(seconds) = r.headers().get(RETRY_AFTER).and_then(|v| v.to_str().ok()?.parse().ok()) {
                    pause = Duration::from_secs(seconds).min(Duration::from_secs(30));
                }
                r.error_for_status().expect_err("429 and 503 are errors")
            }
            Ok(response) => return response.error_for_status().context("refused for good"),
            Err(e) if e.is_timeout() || e.is_connect() || e.is_request() => e,
            Err(e) => return Err(e.into()),
        };
        if attempt >= times {
            bail!("given up after {attempt} tries: {problem}");
        }
        eprintln!("try {attempt}: {problem}");
        sleep(pause).await;
        longest *= 2;
    }
    unreachable!("the loop only ends with return")
}

#[tokio::main]
async fn main() {
    let client = Client::builder().timeout(Duration::from_secs(1)).build().unwrap();
    for path in ["flaky", "nothing", "slow"] {
        match get_patiently(&client, &format!("http://127.0.0.1:8300/{path}"), 3).await {
            Ok(response) => println!("{path}: {}", response.status()),
            Err(problem) => println!("{path}: {problem:#}"),
        }
    }
}
```

```bash
cargo run -q 2>&1
```

```text
try 1: HTTP status server error (503 Service Unavailable) for url (http://127.0.0.1:8300/flaky)
try 2: HTTP status server error (503 Service Unavailable) for url (http://127.0.0.1:8300/flaky)
flaky: 200 OK
nothing: refused for good: HTTP status client error (404 Not Found) for url (http://127.0.0.1:8300/nothing)
try 1: error sending request for url (http://127.0.0.1:8300/slow)
try 2: error sending request for url (http://127.0.0.1:8300/slow)
slow: given up after 3 tries: error sending request for url (http://127.0.0.1:8300/slow)
```

`flaky` works at the third try. `nothing` is refused at once: 404 stays 404. `slow` is given up after three time limits.

`longest.mul_f64(fastrand::f64())` picks a random time between 0 and `longest`. This is called *full jitter*, and in simulations at Amazon it was among the best.

### The lost answer: an idempotency key

And the order for the beans? `POST` must not simply be repeated. The solution: the client gives each **intention** a number of its own. All repetitions carry the same number. The server remembers which numbers it has already done.

```rust title="src/main.rs"
use reqwest::Client;
use serde::Serialize;
use std::time::Duration;

const BASE: &str = "http://127.0.0.1:8300";

#[derive(Serialize)]
struct Order {
    kilos: u32,
}

async fn send(client: &Client, order: &Order, key: Option<&str>) -> Result<String, reqwest::Error> {
    let mut request = client.post(format!("{BASE}/orders")).json(order);
    if let Some(key) = key {
        request = request.header("Idempotency-Key", key);
    }
    request.send().await?.error_for_status()?.text().await
}

async fn orders_there(client: &Client) -> Result<String, reqwest::Error> {
    client.get(format!("{BASE}/state")).send().await?.text().await
}

#[tokio::main]
async fn main() -> Result<(), reqwest::Error> {
    let client = Client::builder().timeout(Duration::from_secs(1)).build()?;
    let order = Order { kilos: 20 };

    for attempt in 1..=3 {
        println!("without key, try {attempt}: worked {}", send(&client, &order, None).await.is_ok());
    }
    println!("{}", orders_there(&client).await?);

    let key = format!("{:032x}", fastrand::u128(..));
    for attempt in 1..=2 {
        println!("with key, try {attempt}: {:?}", send(&client, &order, Some(&key)).await.ok());
    }
    println!("{}", orders_there(&client).await?);
    Ok(())
}
```

```bash
cargo run -q
```

```text title="Example run"
without key, try 1: worked false
without key, try 2: worked false
without key, try 3: worked false
{"orders": 3, "connections": 38}
with key, try 1: None
with key, try 2: Some("{\"accepted\": 20}")
{"orders": 4, "connections": 39}
```

Without a key: three errors, three orders, 60 kilograms. With a key: the first answer is lost again. The second try gets the answer to the **same** order. Only one more is in the books.

```scene
title One intention, one number
c laptop 0,0.6 "Client" ""
s server 57,0.6 "Supplier" ""
d book 100,0.6 "Done list" "key, answer"
c -- s
s -- d
step The client thinks up a number for its intention, writes it down, and sends it along. | c>s "order, key 7f3a" blue | s
step The server writes the order and the key in one single step. The answer is lost. | s>d "7f3a: 20 kg" green; s>c "ok" red | d
step The client tries again, with the same number. | c>s "order, key 7f3a" blue | s
step The server knows this number. It does nothing, and repeats the old answer. | d>s>c "ok, 20 kg" green | c
```

Important: the key must arise **before** the first try, and be kept if the program can crash in between. If you make a new one for each try, it is useless. Payment services such as Stripe work exactly like this. How the server does its part is in the page about [databases](/programming/rust/39-databases/).

### Do not swallow everything

`response.text()` and `.json()` collect the whole body in memory, however large it is. If you do not trust the other side, read piece by piece and count:

```rust title="src/main.rs"
use anyhow::ensure;
use reqwest::Response;

async fn at_most(mut response: Response, limit: usize) -> anyhow::Result<Vec<u8>> {
    let announced = response.content_length().unwrap_or(0);
    ensure!(announced <= limit as u64, "announces {announced} bytes, too much");
    let mut body = Vec::new();
    while let Some(piece) = response.chunk().await? {
        ensure!(body.len() + piece.len() <= limit, "more than {limit} bytes, stopped");
        body.extend_from_slice(&piece);
    }
    Ok(body)
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    for path in ["price/arabica", "endless"] {
        let response = reqwest::get(format!("http://127.0.0.1:8300/{path}")).await?.error_for_status()?;
        match at_most(response, 1_000_000).await {
            Ok(body) => println!("{path}: {} bytes", body.len()),
            Err(problem) => println!("{path}: {problem}"),
        }
    }
    Ok(())
}
```

```bash
cargo run -q
```

```text
price/arabica: 34 bytes
endless: more than 1000000 bytes, stopped
```

With the same loop, you write a large download to disk without holding it in memory: `file.write_all(&piece).await?` instead of `extend`.

### Many requests, but not too many

The pattern from [Async in depth](/programming/rust/33-async-in-depth/): a stream with `buffer_unordered(n)`.

```bash
cargo add futures -q
```

```rust title="src/main.rs"
use futures::{StreamExt, stream};
use std::time::{Duration, Instant};

#[tokio::main]
async fn main() -> Result<(), reqwest::Error> {
    let client = reqwest::Client::builder().timeout(Duration::from_secs(5)).build()?;
    let start = Instant::now();
    let results: Vec<bool> = stream::iter(0..200)
        .map(|number| {
            let client = client.clone();
            async move {
                let url = format!("http://127.0.0.1:8300/price/{}", if number % 50 == 0 { "tea" } else { "arabica" });
                client.get(url).send().await.is_ok_and(|r| r.status().is_success())
            }
        })
        .buffer_unordered(10)
        .collect()
        .await;
    let good = results.iter().filter(|&&ok| ok).count();
    println!("{good} good, {} bad, done quickly: {}", results.len() - good, start.elapsed().as_secs() < 5);
    Ok(())
}
```

```bash
cargo run -q
```

```text
196 good, 4 bad, done quickly: true
```

10 at the same time is a polite number for a foreign server. If there is a rule such as "100 per minute", you also need a clock that hands out permits (`interval`, or the crate `governor`).

### When the other side is down: a circuit breaker

If a service has failed 20 times in a row, the 21st request will most likely fail too. But it costs your guest the full time limit. A **circuit breaker** works like the fuse at home:

```mermaid
stateDiagram-v2
  direction LR
  Closed --> Open: 5 failures in a row
  Open --> HalfOpen: after 10 seconds
  HalfOpen --> Closed: one trial works
  HalfOpen --> Open: the trial fails
```

- **Closed** (current flows): normal operation.
- **Open:** answer with an error at once, without asking. The other side can recover, and your guests do not wait.
- **Half open:** let a single request through, as a trial.

You will build it in the lab. It is pure logic with a clock, like the state in the health checker, and can be tested without a network.

### Testing without the internet

Never test against the real server of somebody else. Start one of your own on port 0, as in the health checker. For HTTP, there is the crate `wiremock`, which does this in a few lines:

```bash
cargo add --dev wiremock -q
```

```rust title="src/lib.rs"
pub async fn price(client: &reqwest::Client, base: &str, kind: &str) -> Result<Option<u32>, reqwest::Error> {
    #[derive(serde::Deserialize)]
    struct Price {
        cents: u32,
    }
    let response = client.get(format!("{base}/price/{kind}")).send().await?;
    if response.status() == reqwest::StatusCode::NOT_FOUND {
        return Ok(None);
    }
    Ok(Some(response.error_for_status()?.json::<Price>().await?.cents))
}

#[cfg(test)]
mod tests {
    use super::*;
    use wiremock::matchers::{method, path};
    use wiremock::{Mock, MockServer, ResponseTemplate};

    #[tokio::test]
    async fn known_unknown_and_broken() {
        let server = MockServer::start().await;
        for (kind, answer) in [
            ("arabica", ResponseTemplate::new(200).set_body_raw(r#"{"cents": 1890}"#, "application/json")),
            ("tea", ResponseTemplate::new(404)),
            ("robusta", ResponseTemplate::new(500)),
        ] {
            let at = format!("/price/{kind}");
            Mock::given(method("GET")).and(path(at)).respond_with(answer).expect(1).mount(&server).await;
        }
        let client = reqwest::Client::new();
        assert_eq!(price(&client, &server.uri(), "arabica").await.unwrap(), Some(1890));
        assert_eq!(price(&client, &server.uri(), "tea").await.unwrap(), None);
        assert!(price(&client, &server.uri(), "robusta").await.is_err());
    }
}
```

```bash
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s
```

For this to be possible, the address of the server must be a **parameter**, not a fixed text in the function. `expect(1)` checks in addition that exactly one request has come. Also note: "404" has become `Ok(None)`. "There is no such kind" is an answer, not a fault.

### Some more things

- **TLS:** reqwest checks certificates by default, with `rustls`. `danger_accept_invalid_certs(true)` switches this off. The name is a warning. If your company has its own certificate authority, use `add_root_certificate`.
- **Redirects:** reqwest follows up to 10 by default. For requests to addresses that **users** have typed in, switch it off (`redirect::Policy::none()`), and check where the address leads. Otherwise somebody sends your server to `http://169.254.169.254/`, where clouds keep their access data. This attack is called SSRF.
- **Proxies:** the variables `HTTPS_PROXY` and `NO_PROXY` are respected.
- **Without async:** the feature `blocking` gives the same interface without `.await`. For a small tool with one request, that is quite enough. Never call it inside an async function.

## Worked example

Mira's ordering tool is written anew. What has to be decided?

1. **What does the caller want to know?** Not "status 409". But: accepted, refused, or **unknown**. "Unknown" is the honest third answer.
2. **What may be repeated?** Everything, because of the key.
3. **How long in total?** At most 5 seconds, however many tries fit into that.

```rust title="src/main.rs"
use reqwest::Client;
use std::time::Duration;
use tokio::time::{sleep, timeout};

enum Outcome {
    Accepted,
    /// The supplier has said no. Ordering again does not help.
    Refused(String),
    /// Nobody knows. Try later with the same key.
    Unknown(String),
}

async fn once(client: &Client, url: &str, key: &str, kilos: u32) -> Outcome {
    let body = format!(r#"{{"kilos": {kilos}}}"#);
    match client.post(url).header("Idempotency-Key", key).body(body).send().await {
        Ok(r) if r.status().is_success() => Outcome::Accepted,
        Ok(r) if r.status().is_client_error() => Outcome::Refused(r.status().to_string()),
        Ok(r) => Outcome::Unknown(r.status().to_string()),
        Err(problem) => Outcome::Unknown(problem.to_string()),
    }
}

async fn order(client: &Client, url: &str, key: &str, kilos: u32) -> Outcome {
    let mut last = "no answer in time".to_string();
    let tries = async {
        let mut longest = Duration::from_millis(100);
        loop {
            match once(client, url, key, kilos).await {
                Outcome::Unknown(why) => last = why,
                clear => return clear,
            }
            sleep(longest.mul_f64(fastrand::f64())).await;
            longest = (longest * 2).min(Duration::from_secs(2));
        }
    };
    let in_time = timeout(Duration::from_secs(5), tries).await;
    in_time.unwrap_or(Outcome::Unknown(last))
}

#[tokio::main]
async fn main() -> Result<(), reqwest::Error> {
    let client = Client::builder().timeout(Duration::from_secs(1)).build()?;
    for (url, key) in [("http://127.0.0.1:8300/orders", "week-51"), ("http://127.0.0.1:1/orders", "week-52")] {
        match order(&client, url, key, 20).await {
            Outcome::Accepted => println!("{key}: accepted"),
            Outcome::Refused(why) => println!("{key}: refused, {why}"),
            Outcome::Unknown(why) => println!("{key}: unknown, try again later with the same key ({why})"),
        }
    }
    Ok(())
}
```

```bash
cargo run -q
kill "$(cat server.pid)"
cd ..
```

```text
week-51: accepted
week-52: unknown, try again later with the same key (error sending request for url (http://127.0.0.1:1/orders))
```

**What you should remember:** Silence is not a "no". Give the intention a number, repeat with pauses and chance, stop after a fixed time, and say honestly "I do not know" when you do not know.

## Demo lab

1. `./37-http-clients/setup.sh`, then `cd ~/rust-labs/37-http-clients`.
2. `TASK.md` describes three parts: `pause(attempt, chance)` (pure calculation), `Breaker` (the circuit breaker, with the time as a parameter), and `Supplier::order` (with key, tries and breaker).
3. The tests start a small server on port 0, which gives a planned series of answers: 503, broken off, 201. They count how many requests arrive.
4. `cargo test`, then compare with the solution, then `./37-http-clients/teardown.sh`.

## Exercises

**Recall**

1. Why does `reqwest::get(url).await?` not report a 500?
2. Which time limit does reqwest have by default?
3. What does idempotent mean? Give an example for and one against.

**Apply**

4. Write a client with 2 seconds for connecting and 30 seconds as the longest break in a download.
5. Send `{"kilos": 5}` as JSON, and read the answer as text. Errors with the status as `Err`.
6. How do you put a user's search text safely into an address?

**Troubleshoot**

7. "error decoding response body: expected value at line 1 column 1". What do you look at first?
8. After every restart of a large service, it goes down again after 10 seconds, always at the same time as a peak of requests. What do you suspect?
9. A program that makes 500 requests per second runs out of ports ("Cannot assign requested address"). What is wrong in the code?

**Design**

10. Your page needs three foreign services. One is often slow. How do you protect your guests?
11. A user may give a picture address, which your server loads. Name four limits.
12. When should you *not* try again?

<details>
<summary>Solutions</summary>

1. A 500 is a complete answer. Only `error_for_status()` turns it into an `Err`.
2. None. You must set it.
3. Doing it several times has the same effect as doing it once. For: "set the stock to 5". Against: "add one to the stock".
4. `Client::builder().connect_timeout(Duration::from_secs(2)).read_timeout(Duration::from_secs(30)).build()?`.
5. `client.post(url).json(&Order { kilos: 5 }).send().await?.error_for_status()?.text().await?`.
6. With `.query(&[("q", text)])`. It turns special characters into a safe form.
7. At the status and the raw text of the answer. Mostly it is an error page in HTML, and `error_for_status()` is missing.
8. All clients try again at the same moment. They need pauses with chance and growing length. In addition, the service should refuse early with 503 instead of taking everything on.
9. A new `Client` for each request. So connections are never used again, and the closed ones occupy ports for another minute (`TIME_WAIT`).
10. A short time limit, all three at the same time, the slow one as "nice to have" with a replacement, a circuit breaker, and an upper limit for requests that are waiting at the same time.
11. Total time, size of the body, only `http`/`https` and no internal addresses (also after redirects), number at the same time per user. Also: the type of the file.
12. With 4xx (except 429), when the operation is not idempotent and has no key, when the guest has already gone, and when a layer above already does it.

</details>

## Break-fix scenario

Time limit: 20 minutes. `./37-http-clients/break.sh`, then `~/rust-labs/37-http-clients-broken`.

**The message:** "The supplier says that we have sent the same order three times, although we do send an idempotency key. And when they are down, they get a hundred requests per second from us."

<details>
<summary>Solution</summary>

1. `cargo test` shows two failures: three different keys arrive for one order, and the pauses are nearly zero.
2. The key is made **inside** the loop, so there is a new one for each try. For the server, these are three intentions. Repair: make it once, before the loop. Even better: the caller hands it in, and saves it.
3. In `pause`, the numbers are swapped: `chance.powi(attempt)` instead of `2.powi(attempt) * chance`. A number between 0 and 1, multiplied by itself, gets smaller and smaller. So the pauses shrink instead of growing.
4. Lesson: test the pauses as a pure function, with fixed values for chance. And in tests, look at what the **server** has seen, not only at what the client gives back.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? The server answers with 500. What does client.get(url).send().await give?
- Err
+ Ok, with a response whose status is 500
- It panics
! It was a complete conversation. error_for_status() makes an Err out of it.

? Which method turns 4xx and 5xx into an Err?
= error_for_status | error_for_status()
! Forgetting it is the most common mistake with reqwest.

? What is the default time limit of a reqwest client?
- 30 seconds
- 10 seconds
+ There is none
! Always set connect_timeout and timeout.

? Why should you use one Client for all requests?
+ It keeps connections open and uses them again
- Only one is allowed per program
- Otherwise the headers are lost
! With https, each new connection costs several journeys there and back.

? What does the word for "doing it twice has the same effect as doing it once" sound like?
= idempotent | idempotency
! Such requests may be repeated without fear.

? A POST ends with a time limit. What do you know?
- The order has not arrived
- The order has arrived
+ Nothing. Both are possible
! With an idempotency key, you may simply ask again.

? What is jitter good for?
+ So that many clients do not come back at the same moment
- It makes the pauses shorter
- It hides the address of the client
! Without it, the crowd arrives in waves.

? When does the idempotency key arise?
- At each try
+ Once, before the first try
- On the server
! Otherwise the server sees several different intentions.

? Three layers each try three times. How many requests can reach the lowest service?
= 27
! 3 times 3 times 3. So try again only in one layer.

? What does an open circuit breaker do?
+ It answers with an error at once, without asking the service
- It lets everything through
- It sends each request twice
! After a pause, it lets one through as a trial.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| No time limit | Tasks pile up until nothing works | `connect_timeout`, `timeout` |
| `Client::new()` for each request | Slow, ports run out | One client, cloned |
| Trying again at once, for ever | Retry storm | Growing pauses with chance, a limit |
| Repeating `POST` without a key | Ordered twice, paid twice | Idempotency key |
| `format!("{base}/{name}")` with foreign text | Other addresses can be reached | `query`, `path_segments_mut` |
| `.text()` on foreign answers | One answer fills the memory | Read with a limit |

## In production

- Measure for each foreign service: number, duration (p50, p99), errors by kind, and the number of repetitions. When repetitions rise, something is on the way.
- Put name and version into `User-Agent`. The other side can then write to you instead of blocking you.
- Hand a request number (`X-Request-Id`, or the `traceparent` header) on, so that logs of several services can be put together.
- A **retry budget**: at most 10 percent of the requests may be repetitions. So a storm is impossible.
- reqwest has a `retry` module for simple cases, and `tower` has layers for time limits, limits and repetition, which you will meet with web services.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| Usual library | `reqwest` | [`requests`, `httpx`](/programming/python/25-http-and-apis/) | [`net/http`](/programming/go/29-http-clients/) |
| Default time limit | None | `requests`: none, `httpx`: 5 seconds | None |
| 500 is an error? | Only with `error_for_status()` | Only with `raise_for_status()` | Never, check it yourself |
| Body forgotten to close | Done by `Drop` | `with` | `defer resp.Body.Close()` |

In all three, the same trap waits: no time limit by default. And in all three, a 404 is not an error by itself.

## Oral questions

1. Name the three ways of losing a request, and why the client can't tell them apart. (See [Mental model](#mental-model).)
2. How do you try again without doing damage? Name four rules. ([Trying again](#trying-again))
3. Explain an idempotency key from beginning to end, also the part of the server. ([The lost answer](#the-lost-answer-an-idempotency-key))
4. Which time limits are there, and how do they fit together in a chain of services? ([Time limits](#time-limits))
5. How does a circuit breaker work, and whom does it protect? ([Circuit breaker](#when-the-other-side-is-down-a-circuit-breaker))

## Cheat sheet

```rust norun
let client = Client::builder()
    .user_agent("name/1.0")
    .connect_timeout(Duration::from_secs(2))
    .timeout(Duration::from_secs(10))        // .read_timeout for downloads
    .build()?;                                // once, then clone

client.get(url).query(&[("q", text)]).send().await?.error_for_status()?.json::<T>().await?
client.post(url).header("Idempotency-Key", key).json(&value).send().await?
request.bearer_auth(token)      response.status()      response.headers()
while let Some(piece) = response.chunk().await? { .. }
e.is_timeout()  e.is_connect()  e.status()  e.source()

pause = (100 ms * 2^attempt).min(limit) * chance(0..1)
```

## Primary sources

- [reqwest](https://docs.rs/reqwest)
- [RFC 9110: HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110), section 9.2.2 on idempotent methods
- [Amazon Builders' Library: timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- [Amazon's report on DynamoDB, September 2015](https://aws.amazon.com/message/5467D2/)
- [Google SRE book: addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [wiremock](https://docs.rs/wiremock)

```next
win Your client is polite, patient and honest. The lorry comes once a week, with exactly 20 kilograms.
hook Now change sides. You are the server, and thousands of clients come. Most of them have not read this page. How do you survive them?
/programming/rust/38-web-services/ | Web services
```
