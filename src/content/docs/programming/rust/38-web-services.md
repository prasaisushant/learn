---
title: Web services
description: A web interface with axum. Routes, checked input, shared state, honest errors, layers for all requests, protection against overload, access rights, a graceful stop, and tests without a network.
sidebar:
  label: Web services
  order: 38
---

*Tested with Rust 1.100.1 (edition 2024), axum 0.8, tower-http 0.7 and Tokio 1.55. Time: about 110 minutes with the lab.*

```story
The other cafés in the town want to order through Mira's system. "Then we need a web interface", says Ada. "And from that moment on, we have to think differently."
"Why?", asks Lena. "Because up to now, everybody who used our program wanted it to work."
That night, the first version is online for two hours. In the morning, Lena looks at the log. 4,112 requests. Eleven of them from cafés. The others asked for `/wp-admin.php`, `/.env`, and `/orders/1`, `/orders/2`, `/orders/3`, one after the other.
"Who is that?" "The internet", says Ada. "It says good morning."
```

```guess
? A service answers a request in 100 milliseconds, and it receives 200 requests per second. How many requests are in the house at the same time, on average?
- 200
+ 20
- 2
! 200 per second times 0.1 seconds. This is **Little's law**. It becomes interesting when the database gets slow: at 5 seconds, 1,000 requests are suddenly in the house, with the same number of guests. Exactly this kills most services, and you will build the protection against it below.
```

## The basics first

### Hello, web

`axum` is the usual web library in the world of Tokio.

```bash
cargo new cafe -q
cd cafe
cargo add axum -q
cargo add tokio --features full -q
cargo add serde --features derive -q
cargo add serde_json anyhow -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
```

```rust title="src/main.rs"
use axum::{Router, routing::get};

async fn hello() -> &'static str {
    "Welcome to the Blue Cup\n"
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let app = Router::new().route("/", get(hello));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

A server does not end by itself. So we start it in the background, ask it with `curl`, and stop it again:

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
curl -s http://127.0.0.1:8400/
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8400/nothing
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8400/
kill $SERVER
```

```text
Welcome to the Blue Cup
404
405
```

- A `Router` is a table: which address leads to which function.
- `get(hello)`: only for the method `GET`. A `POST` to the same address gets 405, "method not allowed".
- `hello` is a **handler**: an async function. What it gives back becomes the answer.
- `curl -s` is quiet, `-o /dev/null` throws the body away, `-w '%{http_code}\n'` prints only the status.

### Input: extractors

A handler says in its parameters what it needs. axum fetches it out of the request:

```rust title="src/main.rs"
use axum::extract::{Path, Query};
use axum::http::StatusCode;
use axum::{Json, Router, routing::{get, post}};
use serde::{Deserialize, Serialize};

#[derive(Deserialize)]
struct Search {
    #[serde(default)]
    text: String,
    limit: Option<usize>,
}

#[derive(Deserialize)]
struct NewOrder {
    drink: String,
    cups: u8,
}

#[derive(Serialize)]
struct Order {
    id: u32,
    drink: String,
    cups: u8,
}

async fn table(Path(number): Path<u8>) -> String {
    format!("table {number} is free\n")
}

async fn drinks(Query(search): Query<Search>) -> Json<Vec<&'static str>> {
    let all = ["Latte", "Tea", "Latte Macchiato"];
    Json(all.into_iter().filter(|d| d.contains(&search.text)).take(search.limit.unwrap_or(10)).collect())
}

async fn order(Json(new): Json<NewOrder>) -> (StatusCode, Json<Order>) {
    (StatusCode::CREATED, Json(Order { id: 1, drink: new.drink, cups: new.cups }))
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let app = Router::new()
        .route("/tables/{number}", get(table))
        .route("/drinks", get(drinks))
        .route("/orders", post(order));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
ask() { curl -s -w '  [%{http_code}]\n' "$@"; }
ask http://127.0.0.1:8400/tables/4
ask http://127.0.0.1:8400/tables/four
ask "http://127.0.0.1:8400/drinks?text=Latte&limit=1"
ask --json '{"drink": "Tea", "cups": 2}' http://127.0.0.1:8400/orders
ask --json '{"drink": "Tea", "cups": 999}' http://127.0.0.1:8400/orders
ask --json '{"drink": "Tea"' http://127.0.0.1:8400/orders
kill $SERVER
```

```text
table 4 is free
  [200]
Invalid URL: Cannot parse `four` to a `u8`  [400]
["Latte"]  [200]
{"id":1,"drink":"Tea","cups":2}  [201]
Failed to deserialize the JSON body into the target type: cups: invalid value: integer `999`, expected u8 at line 1 column 28  [422]
Failed to parse the request body as JSON: EOF while parsing an object at line 1 column 15  [400]
```

| Extractor | Takes |
| --- | --- |
| `Path(x): Path<T>` | A part of the address: `{number}` |
| `Query(x): Query<T>` | What comes after the `?` |
| `Json(x): Json<T>` | The body, as JSON. Must be the **last** parameter |
| `State(x): State<T>` | What all handlers share (see below) |
| `HeaderMap` | All headers |

`Path(number): Path<u8>` looks strange, but you know it: it is a **pattern** in the parameter list, which unpacks the struct at once.

And look at the bad requests: `four` is not a `u8`, 999 does not fit, the JSON is incomplete. Your handler was **never called** for them. The type has done the work.

`curl --json` sends the text as JSON with the right header.

:::tip[First visit?]
With `Router`, `Path`, `Json` and `State`, you can build a web interface. Then read "Whose order is it?", because everybody forgets this one once, and "Errors". Layers and overload are for the day when the service goes out into the world.
:::

## Why this matters

In September 2022, the data of about 9.5 million people were stolen from the Australian telephone company Optus: names, dates of birth, passport numbers. The Australian regulator wrote in its lawsuit that no clever attack had been necessary. An interface that was hardly used any more had been reachable from the internet, and a coding error had switched off its access control four years earlier. The error had been noticed and repaired at the main address, but not at the second one.

The language does not protect you from this. The type system can say "this is a number from 1 to 255". It cannot know whether **you** may see order number 4712. This page shows how to build it so that forgetting becomes difficult.

## Objectives

After this page you can:

- build a web interface with routes, checked input and JSON answers
- share state between all requests
- give errors that help the caller and betray nothing
- put layers around everything: time limit, size, log, access
- check whose data are being asked for
- stay alive under overload, and stop gracefully
- test the whole service without a network

## Prerequisites

- [Tokio](/programming/rust/32-tokio/), [Data formats](/programming/rust/36-data-formats/), [HTTP clients](/programming/rust/37-http-clients/)
- [HTTP](/networking/26-http/)

## Mental model

```scene
title A request passes through the onion
g person 0,0.8 "Guest" ""
l eye 28,0.8 "Log, trace" "outermost layer"
t clock 52,0.8 "Limits" "time, size, number"
a shield 76,0.8 "Access" "who is it?"
h gear 100,0.8 "Handler" "your function"
g -- l
l -- t
t -- a
a -- h
step The request goes from the outside to the inside. Each layer may look at it, change it, or send it back. | g>l>t>a>h "GET /orders/7" blue | h
step The answer takes the same way back. The log layer now knows the status and the duration. | h>a>t>l>g "200" green | l
step Without a valid token, the access layer turns round. The handler never hears about it. | g>l>t>a "no token" red; a>t>l>g "401" red | a
step If there are too many in the house, the limit turns the guest away at once. A quick no is better than a slow nothing. | g>l>t "one too many" orange; t>l>g "503" orange | t
```

Such a layer is called **middleware**. In Rust, they come from the crate `tower`, and work with axum, with gRPC, and with HTTP clients.

## In depth

### Shared state

Database, settings, counters: things that all requests need. They go into a struct, and the router gets it with `with_state`:

```rust title="src/main.rs"
use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::{Json, Router, routing::get};
use std::collections::BTreeMap;
use std::sync::{Arc, Mutex};

#[derive(Clone)]
struct App {
    name: &'static str,
    stock: Arc<Mutex<BTreeMap<String, u32>>>,
}

async fn all(State(app): State<App>) -> Json<serde_json::Value> {
    let stock = app.stock.lock().unwrap().clone();
    Json(serde_json::json!({ "shop": app.name, "stock": stock }))
}

async fn take(State(app): State<App>, Path(kind): Path<String>) -> Result<String, StatusCode> {
    let mut stock = app.stock.lock().unwrap();
    let left = stock.get_mut(&kind).ok_or(StatusCode::NOT_FOUND)?;
    *left = left.checked_sub(1).ok_or(StatusCode::CONFLICT)?;
    Ok(format!("{left} left\n"))
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let stock = BTreeMap::from([("arabica".to_string(), 1)]);
    let app = App { name: "Blue Cup", stock: Arc::new(Mutex::new(stock)) };
    let router = Router::new()
        .route("/stock", get(all))
        .route("/stock/{kind}/take", axum::routing::post(take))
        .with_state(app);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, router).await
}
```

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
ask() { curl -s -w '  [%{http_code}]\n' "$@"; }
ask -X POST http://127.0.0.1:8400/stock/arabica/take
ask -X POST http://127.0.0.1:8400/stock/arabica/take
ask -X POST http://127.0.0.1:8400/stock/tea/take
ask http://127.0.0.1:8400/stock
kill $SERVER
```

```text
0 left
  [200]
  [409]
  [404]
{"shop":"Blue Cup","stock":{"arabica":0}}  [200]
```

- For each request, axum **clones** the state. So everything large in it is behind an `Arc`, or is a cheap handle by itself (a database pool, a `reqwest::Client`).
- A `std` mutex is right here, because no `.await` happens while it is locked. See [Tokio](/programming/rust/32-tokio/#a-lock-across-await).
- `Result<String, StatusCode>`: an `Err` also becomes an answer. The `?` works.
- If you forget `with_state`, it does not compile.

If the state lies in the memory of the server, it is gone after a restart, and with two servers there are two truths. For anything that must stay: a [database](/programming/rust/39-databases/).

### Errors

A caller needs: a status, a name for the error that a program can check, and a sentence for people. A caller must **not** get: SQL, file names, addresses of inner servers. So we build one error type of our own, and teach it how to become an answer:

```rust title="src/main.rs"
use axum::extract::{FromRequest, Path, rejection::JsonRejection};
use axum::http::StatusCode;
use axum::response::{IntoResponse, Response};
use axum::{Json, Router, routing::{get, post}};
use serde::Deserialize;
use serde_json::{Value, json};

enum ApiError {
    NotFound,
    BadInput(String),
    Internal(anyhow::Error),
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            ApiError::NotFound => (StatusCode::NOT_FOUND, "not_found", "there is no such thing".into()),
            ApiError::BadInput(why) => (StatusCode::UNPROCESSABLE_ENTITY, "bad_input", why),
            ApiError::Internal(problem) => {
                eprintln!("internal error: {problem:#}");
                (StatusCode::INTERNAL_SERVER_ERROR, "internal", "something went wrong on our side".into())
            }
        };
        (status, Json(json!({ "error": code, "message": message }))).into_response()
    }
}

/// So that `?` works with every normal error.
impl<E: Into<anyhow::Error>> From<E> for ApiError {
    fn from(problem: E) -> Self {
        ApiError::Internal(problem.into())
    }
}

/// Like `Json`, but its errors have our form.
#[derive(FromRequest)]
#[from_request(via(axum::Json), rejection(ApiError))]
struct Input<T>(T);

impl From<JsonRejection> for ApiError {
    fn from(problem: JsonRejection) -> Self {
        ApiError::BadInput(problem.body_text())
    }
}

#[derive(Deserialize)]
struct NewOrder {
    cups: u8,
}

async fn create(Input(order): Input<NewOrder>) -> Result<Json<Value>, ApiError> {
    if order.cups == 0 {
        return Err(ApiError::BadInput("cups must be at least 1".into()));
    }
    Ok(Json(json!({ "cups": order.cups })))
}

async fn receipt(Path(id): Path<u32>) -> Result<String, ApiError> {
    if id > 100 {
        return Err(ApiError::NotFound);
    }
    let text = std::fs::read_to_string(format!("/secret/place/{id}.txt"))?;
    Ok(text)
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let app = Router::new().route("/orders", post(create)).route("/receipts/{id}", get(receipt));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

```bash fails
cargo add axum --features macros -q
cargo build -q 2>&1 | head -n 12
```

```text title="Example run"
error[E0119]: conflicting implementations of trait `From<JsonRejection>` for type `ApiError`
  --> src/main.rs:40:1
   |
29 | impl<E: Into<anyhow::Error>> From<E> for ApiError {
   | ------------------------------------------------- first implementation here
...
40 | impl From<JsonRejection> for ApiError {
   | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ conflicting implementation for `ApiError`

For more information about this error, try `rustc --explain E0119`.
error: could not compile `cafe` (bin "cafe") due to 1 previous error
```

An interesting error, and a good opportunity to repeat something from [Traits](/programming/rust/17-traits/). Our `impl From<E>` holds for **every** `E` that can become an `anyhow::Error`. `JsonRejection` can, so there would be two implementations for the same type. Rust does not allow that. The way out: the special case gets its own way, without `From`. We write the extractor by hand:

```rust title="src/main.rs"
use axum::extract::{FromRequest, Path, Request};
use axum::http::StatusCode;
use axum::response::{IntoResponse, Response};
use axum::{Json, Router, routing::{get, post}};
use serde::{Deserialize, de::DeserializeOwned};
use serde_json::{Value, json};

enum ApiError {
    NotFound,
    BadInput(String),
    Internal(anyhow::Error),
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            ApiError::NotFound => (StatusCode::NOT_FOUND, "not_found", "there is no such thing".into()),
            ApiError::BadInput(why) => (StatusCode::UNPROCESSABLE_ENTITY, "bad_input", why),
            ApiError::Internal(problem) => {
                eprintln!("internal error: {problem:#}");
                (StatusCode::INTERNAL_SERVER_ERROR, "internal", "something went wrong on our side".into())
            }
        };
        (status, Json(json!({ "error": code, "message": message }))).into_response()
    }
}

/// So that `?` works with every normal error.
impl<E: Into<anyhow::Error>> From<E> for ApiError {
    fn from(problem: E) -> Self {
        ApiError::Internal(problem.into())
    }
}

/// Like `Json`, but its errors have our form.
struct Input<T>(T);

impl<S: Send + Sync, T: DeserializeOwned> FromRequest<S> for Input<T> {
    type Rejection = ApiError;
    async fn from_request(request: Request, state: &S) -> Result<Self, ApiError> {
        match Json::from_request(request, state).await {
            Ok(Json(value)) => Ok(Input(value)),
            Err(problem) => Err(ApiError::BadInput(problem.body_text())),
        }
    }
}

#[derive(Deserialize)]
struct NewOrder {
    cups: u8,
}

async fn create(Input(order): Input<NewOrder>) -> Result<Json<Value>, ApiError> {
    if order.cups == 0 {
        return Err(ApiError::BadInput("cups must be at least 1".into()));
    }
    Ok(Json(json!({ "cups": order.cups })))
}

async fn receipt(Path(id): Path<u32>) -> Result<String, ApiError> {
    if id > 100 {
        return Err(ApiError::NotFound);
    }
    let text = tokio::fs::read_to_string(format!("/secret/place/{id}.txt")).await?;
    Ok(text)
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let app = Router::new().route("/orders", post(create)).route("/receipts/{id}", get(receipt));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
ask() { curl -s -w '  [%{http_code}]\n' "$@"; }
ask --json '{"cups": 0}' http://127.0.0.1:8400/orders
ask --json '{"cups": "two"}' http://127.0.0.1:8400/orders
ask http://127.0.0.1:8400/receipts/999
ask http://127.0.0.1:8400/receipts/7
kill $SERVER
echo "--- the log:"
cat server.log
```

```text
{"error":"bad_input","message":"cups must be at least 1"}  [422]
{"error":"bad_input","message":"Failed to deserialize the JSON body into the target type: cups: invalid type: string \"two\", expected u8 at line 1 column 14"}  [422]
{"error":"not_found","message":"there is no such thing"}  [404]
{"error":"internal","message":"something went wrong on our side"}  [500]
--- the log:
internal error: No such file or directory (os error 2)
```

The guest reads "something went wrong on our side". The log has the whole truth. An extractor of your own is only one trait with one function, and it is the best place for checks that many handlers need.

### Layers for everything

Time limit, size limit, log: nobody wants to write these into each handler.

```bash
cargo add tower-http --features timeout,limit,trace,catch-panic -q
cargo add tower --features util,limit,load-shed -q
cargo add tracing-subscriber -q
```

```rust title="src/main.rs"
use axum::{Router, extract::DefaultBodyLimit, http::StatusCode, routing::{get, post}};
use std::time::Duration;
use tower::ServiceBuilder;
use tower_http::{catch_panic::CatchPanicLayer, timeout::TimeoutLayer, trace::TraceLayer};

async fn slow() -> &'static str {
    tokio::time::sleep(Duration::from_secs(60)).await;
    "never seen\n"
}

async fn buggy() -> &'static str {
    let empty: Vec<&str> = Vec::new();
    empty[0]
}

async fn upload(body: String) -> String {
    format!("{} bytes\n", body.len())
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    tracing_subscriber::fmt().with_max_level(tracing_subscriber::filter::LevelFilter::DEBUG).init();
    let layers = ServiceBuilder::new()
        .layer(TraceLayer::new_for_http())
        .layer(CatchPanicLayer::new())
        .layer(TimeoutLayer::with_status_code(StatusCode::SERVICE_UNAVAILABLE, Duration::from_millis(300)))
        .layer(DefaultBodyLimit::max(1000));
    let app = Router::new()
        .route("/slow", get(slow))
        .route("/buggy", get(buggy))
        .route("/upload", post(upload))
        .layer(layers);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

```bash
cargo build -q
NO_COLOR=1 ./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
ask() { curl -s -w '  [%{http_code}]\n' "$@"; }
ask http://127.0.0.1:8400/slow
ask http://127.0.0.1:8400/buggy
ask --data "small" http://127.0.0.1:8400/upload
head -c 5000 /dev/zero | tr '\0' 'x' | ask --data @- http://127.0.0.1:8400/upload
kill $SERVER
echo "--- the log, shortened:"
grep -o 'uri=/[a-z]*.*finished.*latency=[0-9]* ms status=[0-9]*' server.log
```

```text title="Example run"
  [503]
Service panicked  [500]
5 bytes
  [200]
Failed to buffer the request body: length limit exceeded  [413]
--- the log, shortened:
uri=/slow version=HTTP/1.1}: tower_http::trace::on_response: finished processing request latency=302 ms status=503
uri=/buggy version=HTTP/1.1}: tower_http::trace::on_response: finished processing request latency=0 ms status=500
uri=/upload version=HTTP/1.1}: tower_http::trace::on_response: finished processing request latency=0 ms status=200
uri=/upload version=HTTP/1.1}: tower_http::trace::on_response: finished processing request latency=0 ms status=413
```

- `ServiceBuilder` puts the layers in the order in which you read them: the first one is the outermost. With several `.layer(...)` calls directly on the router, it is the other way round: the **last** one is the outermost. This has already confused many people. So use one `ServiceBuilder`.
- `TimeoutLayer`: when the time is up, the handler's future is dropped. So everything from [Async in depth](/programming/rust/33-async-in-depth/) about cutting off applies: what if the money has already been taken?
- `CatchPanicLayer`: a panic becomes a clean 500. Without it, the connection simply breaks off. In both cases, the server keeps running, since each connection is a task.
- `DefaultBodyLimit`: axum has a limit of 2 MB for bodies by itself. Here, it is only 1,000 bytes.

A layer of your own is an async function:

```rust norun
async fn add_header(request: Request, next: Next) -> Response {
    let mut response = next.run(request).await; // everything further in
    response.headers_mut().insert("x-served-by", HeaderValue::from_static("bruna"));
    response
}
// .layer(axum::middleware::from_fn(add_header))
```

### Whose order is it?

Two different questions, which are often confused:

- **Authentication** (401 if missing): *who* are you?
- **Authorisation** (403, or 404): may you do *this*, with *this* thing?

The first one is easy to put at the front door. The second must be asked at **every single thing**. The visitor who asked for `/orders/1`, `/orders/2`, `/orders/3` was looking for services that forget it.

The trick in Rust: make "who is it" a **type** that can only come from a checked token. And make the function that fetches an order **demand** this type.

```rust title="src/main.rs"
use axum::extract::{FromRequestParts, Path, State};
use axum::http::{StatusCode, header::AUTHORIZATION, request::Parts};
use axum::{Router, routing::get};
use std::sync::Arc;

/// A checked customer. The only way to get one is through a valid token.
#[derive(Clone, Copy, PartialEq)]
struct Customer(u32);

impl FromRequestParts<Arc<Store>> for Customer {
    type Rejection = StatusCode;
    async fn from_request_parts(parts: &mut Parts, store: &Arc<Store>) -> Result<Self, StatusCode> {
        let header = parts.headers.get(AUTHORIZATION).and_then(|v| v.to_str().ok());
        let token = header.and_then(|v| v.strip_prefix("Bearer ")).ok_or(StatusCode::UNAUTHORIZED)?;
        store.customer_for(token).ok_or(StatusCode::UNAUTHORIZED)
    }
}

struct Store {
    tokens: Vec<(&'static str, Customer)>,
    orders: Vec<(Customer, &'static str)>,
}

impl Store {
    fn customer_for(&self, token: &str) -> Option<Customer> {
        self.tokens.iter().find(|(t, _)| *t == token).map(|(_, c)| *c)
    }

    /// There is no function that gives an order **without** asking for whom.
    fn order(&self, asked_by: Customer, id: usize) -> Option<&'static str> {
        self.orders.get(id).filter(|(owner, _)| *owner == asked_by).map(|(_, text)| *text)
    }
}

async fn order(me: Customer, State(store): State<Arc<Store>>, Path(id): Path<usize>) -> Result<String, StatusCode> {
    store.order(me, id).map(|text| format!("{text}\n")).ok_or(StatusCode::NOT_FOUND)
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let store = Store {
        tokens: vec![("harbour-token", Customer(1)), ("market-token", Customer(2))],
        orders: vec![(Customer(1), "20 kg Arabica"), (Customer(2), "5 kg Robusta")],
    };
    let app = Router::new().route("/orders/{id}", get(order)).with_state(Arc::new(store));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
ask() { curl -s -w '  [%{http_code}]\n' "$@"; }
ask http://127.0.0.1:8400/orders/0
ask -H 'Authorization: Bearer harbour-token' http://127.0.0.1:8400/orders/0
ask -H 'Authorization: Bearer harbour-token' http://127.0.0.1:8400/orders/1
kill $SERVER
```

```text
  [401]
20 kg Arabica
  [200]
  [404]
```

- `FromRequestParts` is an extractor that only needs the head of the request, not the body. If the parameter `me: Customer` stands in a handler, nobody gets in without a token.
- The foreign order gives **404**, not 403. A 403 would betray that number 1 exists.
- In a real service, tokens are not in a list. Store only their hash, like passwords, or check signed ones (JWT, from an identity service). And compare secrets with a function that always takes the same time (crate `subtle`), so that nobody can guess them by measuring.

### When too many come

Without a limit, every service takes on everything. What then happens has always the same course:

```scene
title How a service drowns
g phone 0,0.8 "Guests" "200 per second"
s server 52,0.8 "Service" "20 in the house"
d db 100,0.8 "Database" "100 ms"
g -- s
s -- d
step Normal: 200 per second, each stays for 0.1 seconds. 20 are in the house. | g>s>d "200/s" green | s
step The database gets slow: 5 seconds. Now 1,000 are in the house, with the same crowd at the door. | s>d "waits" orange | d
step Each one needs memory and a connection. Everything gets even slower. After 10 seconds, the guests give up, and try again. | g>s "400/s" red | s
step The service works at full power, on answers that nobody is waiting for any more. | s>d "for nothing" red | s,d
```

The remedy: a fixed upper limit, and a **quick no** above it. This is called *load shedding*:

```rust title="src/main.rs"
use axum::{Router, error_handling::HandleErrorLayer, http::StatusCode, routing::get};
use std::time::Duration;
use tower::{BoxError, ServiceBuilder, limit::GlobalConcurrencyLimitLayer, load_shed::LoadShedLayer};

async fn work() -> &'static str {
    tokio::time::sleep(Duration::from_millis(500)).await;
    "done\n"
}

async fn too_many(_problem: BoxError) -> (StatusCode, [(&'static str, &'static str); 1], &'static str) {
    (StatusCode::SERVICE_UNAVAILABLE, [("retry-after", "2")], "too many guests, please come back soon\n")
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let protection = ServiceBuilder::new()
        .layer(HandleErrorLayer::new(too_many))
        .layer(LoadShedLayer::new())
        .layer(GlobalConcurrencyLimitLayer::new(5));
    let app = Router::new()
        .route("/work", get(work))
        .layer(protection)
        .route("/live", get(|| async { "ok\n" }));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
for i in $(seq 20); do
  curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8400/work &
done > codes.txt
sleep 0.2
curl -s http://127.0.0.1:8400/live
sleep 1
sort codes.txt | uniq -c
kill $SERVER
```

```text
ok
      5 200
     15 503
```

- `GlobalConcurrencyLimitLayer(5)`: at most 5 at the same time, all routes together. It is a semaphore, as you know it. Alone, it would let the others **wait**.
- `LoadShedLayer`: no waiting, an error at once.
- `HandleErrorLayer`: makes an answer out of the error. axum demands that every error becomes an answer.
- `/live` is added after the layer, so it is **outside**. Even a full house must be able to say that it is alive.

How large should the limit be? Little's law: normal rate times normal duration, times 2 to 3 as a reserve. For the café: 20 in the house, so 50.

### Stopping gracefully

```rust title="src/main.rs"
use axum::{Router, routing::get};
use std::time::Duration;
use tokio::signal::unix::{SignalKind, signal};

async fn slow_order() -> &'static str {
    tokio::time::sleep(Duration::from_millis(500)).await;
    "your order is complete\n"
}

async fn stop_signal() {
    let mut terminate = signal(SignalKind::terminate()).expect("signals are available");
    tokio::select! {
        _ = terminate.recv() => {}
        _ = tokio::signal::ctrl_c() => {}
    }
    println!("no new guests any more");
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let app = Router::new().route("/order", get(slow_order));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).with_graceful_shutdown(stop_signal()).await?;
    println!("good night");
    Ok(())
}
```

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
curl -s http://127.0.0.1:8400/order > answer.txt &
GUEST=$!
sleep 0.1
kill $SERVER
sleep 0.1
curl -s -o /dev/null http://127.0.0.1:8400/order
echo "a new guest: curl exit code $?"
wait $GUEST
cat answer.txt
wait $SERVER
cat server.log
```

```text
a new guest: curl exit code 7
your order is complete
no new guests any more
good night
```

The guest who was already inside got their order. The new one gets "connection refused" (that is `curl` exit code 7).

axum waits **without a limit** here. So put a time limit around it, as in the [health checker](/programming/rust/34-project-health-checker/). And in Kubernetes, there is one more thing: after SIGTERM, new requests may still arrive for some seconds, until everybody knows that this address is going. So first let `/ready` answer with 503, wait for about 5 seconds, and only then close the door.

Two questions that an outside system asks:

| Address | Question | If not |
| --- | --- | --- |
| `/live` | Is the process alive at all? | It is restarted |
| `/ready` | Should it get guests right now? | It gets none, and keeps running |

Never ask the database in `/live`. Otherwise a slow database restarts **all** your servers.

### Testing without a network

A `Router` is a *service* in the sense of `tower`: something that takes a request and gives an answer. So you can call it directly, without a port:

```bash
cargo add --dev http-body-util -q
```

```rust title="src/lib.rs"
use axum::{Json, Router, http::StatusCode, routing::post};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
struct Order {
    cups: u8,
}

async fn create(Json(order): Json<Order>) -> (StatusCode, Json<Order>) {
    (StatusCode::CREATED, Json(order))
}

pub fn app() -> Router {
    Router::new().route("/orders", post(create))
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::body::Body;
    use axum::http::Request;
    use http_body_util::BodyExt;
    use tower::ServiceExt;

    async fn post_order(body: &'static str) -> (StatusCode, String) {
        let request = Request::post("/orders").header("content-type", "application/json").body(Body::from(body)).unwrap();
        let response = app().oneshot(request).await.unwrap();
        let status = response.status();
        let bytes = response.into_body().collect().await.unwrap().to_bytes();
        (status, String::from_utf8(bytes.to_vec()).unwrap())
    }

    #[tokio::test]
    async fn good_and_bad_orders() {
        assert_eq!(post_order(r#"{"cups":2}"#).await, (StatusCode::CREATED, r#"{"cups":2}"#.to_string()));
        assert_eq!(post_order(r#"{"cups":999}"#).await.0, StatusCode::UNPROCESSABLE_ENTITY);
        assert_eq!(post_order("oops").await.0, StatusCode::BAD_REQUEST);
    }
}
```

```bash
cargo test -q --lib 2>&1 | grep result
```

```text title="Example run"
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

`oneshot` from `ServiceExt` sends exactly one request. For this, the function `app()` that builds the router lives in the library, and `main` only opens the port. Do it like this from the first day on.

### Some more things

- **Many entries:** never give back everything. `?limit=50&after=1234`, where `after` is the last number seen. With `offset`, the database must skip more and more rows.
- **Streams to the browser:** `axum::response::Sse` for news in one direction, `axum::extract::ws` for both directions.
- **TLS:** mostly, a proxy in front does it (nginx, Envoy, a cloud load balancer). It also protects against guests who send one byte per minute (*slowloris*). `axum::serve` is kept simple on purpose and has no settings for this.
- **Reading a description:** `utoipa` makes an OpenAPI description out of your handlers.

## Worked example

"Orders come in twice", say the cafés. Their client tries again when an answer is lost. You know the solution from the other side: the idempotency key. What must the **server** do?

1. **Same key, same content:** give the old answer again, and do nothing.
2. **Same key, other content:** that is a mistake of the caller. Say so (422).
3. **Two at the same moment:** only one may win. So look and enter **under the same lock**.
4. **No key:** refuse it (400), and say why. Otherwise nobody will ever use it.

```rust title="src/main.rs"
use axum::extract::State;
use axum::http::{HeaderMap, StatusCode};
use axum::{Json, Router, routing::post};
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::collections::hash_map::Entry;
use std::sync::{Arc, Mutex};

#[derive(Clone, PartialEq, Deserialize)]
struct NewOrder {
    drink: String,
    cups: u8,
}

#[derive(Clone, Serialize)]
struct Accepted {
    id: usize,
}

type Done = Arc<Mutex<HashMap<String, (NewOrder, Accepted)>>>;

async fn create(
    State(done): State<Done>,
    headers: HeaderMap,
    Json(order): Json<NewOrder>,
) -> Result<(StatusCode, Json<Accepted>), (StatusCode, &'static str)> {
    let key = headers.get("idempotency-key").and_then(|v| v.to_str().ok());
    let key = key.ok_or((StatusCode::BAD_REQUEST, "the header Idempotency-Key is missing"))?;
    let mut done = done.lock().unwrap();
    let next = done.len() + 1;
    match done.entry(key.to_string()) {
        Entry::Occupied(old) if old.get().0 == order => Ok((StatusCode::OK, Json(old.get().1.clone()))),
        Entry::Occupied(_) => Err((StatusCode::UNPROCESSABLE_ENTITY, "this key belongs to another order")),
        Entry::Vacant(place) => {
            let (_, accepted) = place.insert((order, Accepted { id: next }));
            Ok((StatusCode::CREATED, Json(accepted.clone())))
        }
    }
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let app = Router::new().route("/orders", post(create)).with_state(Done::default());
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8400").await?;
    axum::serve(listener, app).await
}
```

```bash
cargo build -q
./target/debug/cafe > server.log 2>&1 &
SERVER=$!
sleep 0.3
ask() { curl -s -w '  [%{http_code}]\n' "$@" http://127.0.0.1:8400/orders; }
ask --json '{"drink": "Tea", "cups": 2}'
ask --json '{"drink": "Tea", "cups": 2}' -H 'Idempotency-Key: a1'
ask --json '{"drink": "Tea", "cups": 2}' -H 'Idempotency-Key: a1'
ask --json '{"drink": "Tea", "cups": 9}' -H 'Idempotency-Key: a1'
ask --json '{"drink": "Tea", "cups": 9}' -H 'Idempotency-Key: b2'
kill $SERVER
cd ..
```

```text
the header Idempotency-Key is missing  [400]
{"id":1}  [201]
{"id":1}  [200]
this key belongs to another order  [422]
{"id":2}  [201]
```

What is still missing for real operation: the keys must be in the **database**, in the same transaction as the order, and old ones must be deleted after a day or so. The next page does this.

**What you should remember:** Outside, nobody is your friend. Check the form with types, the owner at each single thing, and limit everything: time, size, number. And say no quickly.

## Demo lab

1. `./38-web-services/setup.sh`, then `cd ~/rust-labs/38-web-services`.
2. You build a small service for reservations: `POST /reservations`, `GET /reservations/{id}`, `DELETE /reservations/{id}`, each with a token, plus `/live`. `TASK.md` has the rules: no table twice at the same hour, foreign reservations are invisible, errors always as JSON.
3. The tests use `oneshot`, and one of them sends 50 requests for the same table at the same time.
4. `cargo test`, then compare with the solution, then `./38-web-services/teardown.sh`.

## Exercises

**Recall**

1. What is an extractor?
2. What is the difference between 401, 403 and 404 for a foreign order?
3. Why should `/live` not ask the database?

**Apply**

4. Write the route and the handler for `DELETE /orders/{id}` that gives 204 without a body.
5. A handler needs the state, a number from the address, and a JSON body. Write its head. What must be at the end?
6. Write a layer that puts the duration of each request into the header `x-time-ms`.

**Troubleshoot**

7. `the trait bound fn(...) -> ... {order}: Handler<_, _> is not satisfied`. Name three possible reasons.
8. Under load, the memory of the service grows until it is killed. The database is slow at that time. Explain the connection, and what you do.
9. After each release, some customers see "502" for a few seconds. What is missing?

**Design**

10. How do you make sure that nobody on the team forgets the check of the owner in a new handler?
11. Where do you put a limit of "100 requests per minute per customer", and what if there are ten servers?
12. A report takes 3 minutes. How do you offer it in a web interface?

<details>
<summary>Solutions</summary>

1. A type in the parameters of a handler that knows how to get itself out of a request, or how to refuse it.
2. 401: we do not know who you are. 403: we know you, but you may not. 404: also right for a foreign thing, if its existence should not be betrayed.
3. A slow database would then lead to a restart of all servers, which makes everything worse.
4. `.route("/orders/{id}", delete(remove))` and `async fn remove(Path(id): Path<u32>) -> StatusCode { StatusCode::NO_CONTENT }`.
5. `async fn change(State(app): State<App>, Path(id): Path<u32>, Json(body): Json<Change>) -> Result<..., ApiError>`. The one that reads the body stands at the end, since the body can only be read once.
6. `async fn timing(request: Request, next: Next) -> Response { let start = Instant::now(); let mut r = next.run(request).await; let ms = start.elapsed().as_millis().to_string(); r.headers_mut().insert("x-time-ms", HeaderValue::from_str(&ms).expect("digits are allowed")); r }`, then `.layer(middleware::from_fn(timing))`.
7. The function is not `async`. A parameter is not an extractor, or `Json` is not at the end. The result cannot become an answer (`IntoResponse` is missing). Also possible: something that is not `Send` lives across an `.await`. `#[axum::debug_handler]` above the function gives a much better message.
8. Little's law: longer duration means more requests at the same time, each with memory. An upper limit with load shedding, and a time limit that is shorter than the patience of the guests.
9. A graceful stop, and before that the time in which `/ready` already says no but guests are still served.
10. The functions of the store demand a `Customer` as a parameter, and there are none without it. Plus one test per route: "a foreign customer gets 404".
11. In a layer after authentication, since you must know the customer. With ten servers, each one only counts its own: count together (Redis), or divide by ten, or do it at the gateway in front.
12. `POST /reports` gives 202 with a number at once, the work goes into a queue. `GET /reports/{id}` tells the state, and later the result. See the page about message queues.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./38-web-services/break.sh`, then `~/rust-labs/38-web-services-broken`.

**The message:** "A customer has cancelled a reservation that was not theirs. And on Saturday evening, two groups had the same table."

<details>
<summary>Solution</summary>

1. `cargo test` confirms both.
2. Cancelling: `show` asks for the owner, `cancel` does not. It has been written later, by copying, and the line was lost. Repair: `cancel` in the store also **demands** the customer, compares, and removes, all under one lock.
3. The table: the check for "is it free?" takes the lock and lets it go again. Then comes an `.await` (a message to the kitchen), and only then does the entering take the lock again. In between, somebody else can look. Look and enter must happen under **one** lock. The message comes afterwards.
4. Lesson: both are the same mistakes as always: a check that somebody must remember, and "check and act" in two steps. Both are cured by a better function, not by more attention.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What must stand at the end of a handler's parameter list?
- State
- Path
+ The extractor that reads the body, such as Json
! The body can only be read once.

? A service gets 50 requests per second, each takes 2 seconds. How many are in the house at the same time?
= 100
! Little's law: rate times duration.

? Your ServiceBuilder has the layers A, B, C in this order. Which one sees the request first?
+ A
- B
- C
! In a ServiceBuilder, the first is the outermost. With .layer directly on the router, it is the last.

? A customer asks for the order of another one. Which status betrays the least?
= 404 | 404 Not Found
! 403 says that the thing exists.

? What does load shedding mean?
- Distributing requests over several servers
+ Refusing at once what is above a fixed limit
- Letting requests wait for longer
! A quick no keeps the service alive for the others.

? What does the guest read after an internal error?
- The complete error chain, so that they can help
+ A general sentence. The details are in the log
- Nothing, the connection is closed
! File names, SQL and addresses are gifts for attackers.

? What happens to the server when a handler panics?
- It ends
+ Only this one request fails, the server keeps running
- All connections are closed
! Each connection is a task. CatchPanicLayer makes a clean 500 out of it.

? Which address should say no as long as the database cannot be reached?
- /live
+ /ready
- Both
! /live would lead to a restart, which does not help the database.

? Which method calls a router in a test without a network?
= oneshot | .oneshot() | oneshot()
! It comes from tower::ServiceExt.

? Two requests for the same table arrive at the same time. What protects you?
- A quick handler
- A time limit
+ Looking and entering under one lock, or in one database transaction
! Otherwise both see a free table.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Checking the owner in the handler, by hand | Forgotten in the tenth handler | A store that demands the customer |
| Giving the text of the error to the caller | Inner details become public | An error type of your own, details in the log |
| Blocking work in a handler | All guests wait | `spawn_blocking` |
| No upper limit | The service dies when something behind it is slow | Limit and load shedding |
| `.layer` in the wrong order | The log does not see refused requests | One `ServiceBuilder`, log outermost |
| Lists without a limit | One request loads everything | `limit` with a maximum |

## In production

- Log one line per request: route (not the full address), status, duration, number of the request. The page about [observing](/programming/rust/40-observability/) shows how.
- Measure what you refuse. A rising number of 503 is an early warning.
- Bind to `127.0.0.1` if a proxy runs on the same machine, to `0.0.0.0` in a container.
- Behind a proxy, the address of the guest is in `X-Forwarded-For`. Only believe it if it comes from **your** proxy.
- Keep a list of all routes that are reachable from outside, and check it regularly. Remember the forgotten interface.

## The same idea in other languages

| | Rust (axum) | Python (FastAPI) | Go (net/http) |
| --- | --- | --- | --- |
| Input to type | Extractors, checked before the handler | Types in the parameters, checked by pydantic | By hand: `json.NewDecoder(r.Body)` |
| Layers | `tower` layers | Middleware, dependencies | Functions around an `http.Handler` |
| Forgotten error | Does not compile | Becomes a 500 | Goes on silently if `err` is not checked |
| Test without network | `oneshot` | `TestClient` | `httptest.NewRecorder` |

FastAPI and axum have the same idea: the head of the function describes what is needed. More about the Go side in [HTTP servers](/programming/go/30-http-servers/).

## Oral questions

1. Follow a request through all layers to the handler and back. (See [Mental model](#mental-model).)
2. How does a service drown, and what helps? ([When too many come](#when-too-many-come))
3. How do you design a service so that nobody can see foreign data? ([Whose order is it?](#whose-order-is-it))
4. What happens step by step from SIGTERM to the end, and why does `/ready` play a part? ([Stopping gracefully](#stopping-gracefully))
5. What does the server do with an idempotency key? ([Worked example](#worked-example))

## Cheat sheet

```rust norun
let app = Router::new()
    .route("/orders/{id}", get(show).delete(remove))
    .layer(ServiceBuilder::new()
        .layer(TraceLayer::new_for_http())                       // outermost
        .layer(TimeoutLayer::with_status_code(status, limit)))
    .with_state(state);                                          // state: Clone

async fn show(me: Customer, State(app): State<App>, Path(id): Path<u32>,
              Query(q): Query<Page>, Json(body): Json<T>) -> Result<Json<Order>, ApiError>

(StatusCode::CREATED, [("location", url)], Json(value))         // an answer
impl IntoResponse for ApiError { fn into_response(self) -> Response }
impl<S> FromRequestParts<S> for Customer { .. }                 // your own extractor
axum::serve(listener, app).with_graceful_shutdown(signal).await
app.oneshot(Request::get("/").body(Body::empty())?).await       // in tests
```

## Primary sources

- [axum](https://docs.rs/axum) and its [examples](https://github.com/tokio-rs/axum/tree/main/examples)
- [tower](https://docs.rs/tower), [tower-http](https://docs.rs/tower-http)
- [OWASP API Security Top 10](https://owasp.org/API-Security/): number 1 is exactly "Whose order is it?"
- [ACMA's statement on the Optus breach](https://www.acma.gov.au/acma-statement-2022-optus-data-breach)
- [Google SRE book: handling overload](https://sre.google/sre-book/handling-overload/)

```next
win Your service checks, limits, refuses politely, and says goodbye in good order. The internet still says good morning every night, and now gets 404.
hook But everything is in memory. One restart, and all orders are gone. Time for a database, and for a riddle: two baristas sell the last croissant at the same moment, both with a transaction. Can this go wrong?
/programming/rust/39-databases/ | Databases
```
