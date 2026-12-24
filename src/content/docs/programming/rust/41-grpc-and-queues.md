---
title: gRPC and message queues
description: Two ways for services to talk to each other. Calls with a fixed contract through Protocol Buffers and tonic, and messages that wait safely until a worker has time. With deadlines, streams, repetitions and dead letters.
sidebar:
  label: gRPC and message queues
  order: 41
---

*Tested with Rust 1.100.1 (edition 2024), tonic 0.14, async-nats 0.53 and NATS 2.12. Time: about 110 minutes with the lab.*

```story
Thursday, 12:14, the busiest minute of the week. The printer worker has just taken a receipt out of the queue, and at that very moment, the power plug is pulled. By the vacuum cleaner. By Ben.
At 12:15, everything is running again. "And the receipt?", asks Lena. "Printed, or not?"
The worker does not know. It had taken it. Whether the paper came out, nobody has written down.
"Then you have the choice", says Ada. "Either sometimes one receipt is missing. Or sometimes one comes out twice." "And if I want neither?" "Then", says Ada, "you have to think a little harder than the vacuum cleaner."
```

```guess
? Can a queue promise that each message is processed **exactly once**, whatever happens?
- Yes, the good ones can do that
+ No. It can deliver again if in doubt, and your program must recognise repetitions
- Yes, if it saves everything to disk
! Between "work done" and "told the queue", the program can always die. Then nobody knows it. So the honest promise is "at least once", and the rest is your task. You'll see that it isn't difficult.
```

## The basics first

### Calling or sending?

```scene
title Two ways of talking
a phone 0,0.2 "Till" "calls"
b laptop 0,1.4 "Till" "sends"
k gear 100,0.2 "Kitchen" "must be there now"
q list 50,1.4 "Queue" "keeps it safe"
w gear 100,1.4 "Printer worker" "when it has time"
a -- k
b -- q
q -- w
step A call: I ask, and wait for the answer. Both must be there at the same time. Right for "what does this cost?" | a>k "price?" blue; k>a "450" green | a,k
step A message: I hand it in, and go on. The queue has it safely. | b>q "print this" blue; q>b "saved" green | q
step The worker fetches it when it has time. If it is just being restarted, the message waits. | q>w "receipt 7" orange | w
```

For calls between your own services, many take **gRPC**. For messages, a **message queue** (NATS, RabbitMQ, Kafka, or the queues of the clouds). This page shows both, first the calls.

### A contract that both sides know

With JSON over HTTP, the form of the messages is in people's heads, or in a document that is out of date. With gRPC, it stands in a **file** that both sides turn into code. This file is written in the language of *Protocol Buffers*, "protobuf" for short.

You need the program `protoc`, which reads such files:

```bash norun
sudo apt install protobuf-compiler
```

```bash
cargo new kitchen -q
cd kitchen
cargo add tonic tonic-prost prost tokio-stream anyhow -q
cargo add tokio --features full -q
cargo add --build tonic-prost-build -q
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml

mkdir -p proto
cat > proto/kitchen.proto << 'END'
syntax = "proto3";
package cafe.kitchen.v1;

service Kitchen {
  rpc Order(OrderRequest) returns (OrderReply);
  rpc Watch(WatchRequest) returns (stream Step);
}

message OrderRequest {
  string drink = 1;
  uint32 cups = 2;
  optional string note = 3;
}

message OrderReply {
  uint64 id = 1;
}

message WatchRequest {
  uint64 id = 1;
}

message Step {
  string text = 1;
}
END

cat > build.rs << 'END'
fn main() -> std::io::Result<()> {
    tonic_prost_build::compile_protos("proto/kitchen.proto")
}
END
```

- A `service` has several `rpc` (*remote procedure call*): functions that run somewhere else.
- A `message` is a struct. The numbers `= 1`, `= 2` are not values, but the **names of the fields on the wire**. More about it in a moment.
- `stream Step`: not one answer, but a series.
- `build.rs` is run by Cargo **before** your program is compiled. Here, it makes Rust code out of the `.proto` file: structs, a client, and a trait for the server.

### Server and client

```rust title="src/main.rs"
pub mod kitchen {
    tonic::include_proto!("cafe.kitchen.v1");
}

use kitchen::kitchen_client::KitchenClient;
use kitchen::kitchen_server::{Kitchen, KitchenServer};
use kitchen::{OrderReply, OrderRequest, Step, WatchRequest};
use std::time::Duration;
use tokio::sync::mpsc;
use tokio_stream::wrappers::ReceiverStream;
use tonic::{Request, Response, Status, transport::Server};

struct Bruna;

#[tonic::async_trait]
impl Kitchen for Bruna {
    async fn order(&self, request: Request<OrderRequest>) -> Result<Response<OrderReply>, Status> {
        let order = request.into_inner();
        if order.cups == 0 {
            return Err(Status::invalid_argument("cups must be at least 1"));
        }
        println!("kitchen: {} x {}, note {:?}", order.cups, order.drink, order.note);
        Ok(Response::new(OrderReply { id: 7 }))
    }

    type WatchStream = ReceiverStream<Result<Step, Status>>;

    async fn watch(&self, _request: Request<WatchRequest>) -> Result<Response<Self::WatchStream>, Status> {
        let (sender, steps) = mpsc::channel(4);
        tokio::spawn(async move {
            for text in ["grinding", "brewing", "ready"] {
                if sender.send(Ok(Step { text: text.into() })).await.is_err() {
                    return; // nobody is watching any more
                }
            }
        });
        Ok(Response::new(ReceiverStream::new(steps)))
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tokio::spawn(Server::builder().add_service(KitchenServer::new(Bruna)).serve("127.0.0.1:8600".parse()?));
    tokio::time::sleep(Duration::from_millis(100)).await;

    let mut client = KitchenClient::connect("http://127.0.0.1:8600").await?;
    let reply = client.order(OrderRequest { drink: "Latte".into(), cups: 2, note: None }).await?;
    println!("till: order {}", reply.into_inner().id);

    let refused = client.order(OrderRequest::default()).await.unwrap_err();
    println!("till: {:?}, {}", refused.code(), refused.message());

    let mut steps = client.watch(WatchRequest { id: 7 }).await?.into_inner();
    while let Some(step) = steps.message().await? {
        println!("till: {}", step.text);
    }
    Ok(())
}
```

```bash
cargo run -q
```

```text
kitchen: 2 x Latte, note None
till: order 7
till: InvalidArgument, cups must be at least 1
till: grinding
till: brewing
till: ready
```

Normally, server and client are two programs, perhaps in two languages. Here they are together, so that you can try it out quickly.

- `include_proto!` fetches the generated code. The name is the `package` of the file.
- The server is a **trait**: `Kitchen`. If you forget a function, it does not compile.
- `client.order(...)` looks like a normal call. But behind it is a network, with everything that you know from [HTTP clients](/programming/rust/37-http-clients/).
- `Status` is the error of gRPC: a code out of a fixed list, and a text.

:::tip[First visit?]
Know what a `.proto` file is, and that a queue keeps messages safe. Then read "At least once" and the worked example. This idea is needed everywhere, also without gRPC and without NATS.
:::

## Why this matters

On 25 December 2021, about 75,000 payments in Britain went out twice: wages, bills. The bank Santander had carried out planned payments of 2,000 companies a second time, together 130 million pounds. The bank named a scheduling fault as the reason. Getting back the money, on Christmas Day, from customers of many other banks, was not so easy.

"Run it again if in doubt" is a good rule. But only if the second run **notices** that there has been a first one.

## Objectives

After this page you can:

- describe a service in a `.proto` file, and change it later without breaking anybody
- build a server and a client with tonic, with streams and errors
- set a deadline that travels through all services
- decide between a call and a message
- explain "at most once", "at least once" and "exactly once"
- build a worker that loses nothing and does nothing twice
- deal with messages that always fail

## Prerequisites

- [HTTP clients](/programming/rust/37-http-clients/), [Web services](/programming/rust/38-web-services/), [Databases](/programming/rust/39-databases/)
- Docker, for the queue

## Mental model

```scene
title A message with a lease
q list 0,0.8 "Queue" "receipt 7"
w gear 57,0.8 "Worker" ""
p printer 100,0.8 "Printer" ""
q -- w
w -- p
step The worker takes the message. The queue does not delete it. It lends it out, for 30 seconds for example. | q>w "receipt 7, for 30 s" blue | q
step The worker does its work. | w>p "print" orange | p
step It reports: done. Only now does the queue delete the message. This is called acknowledging, ack. | w>q "ack" green | q
step And if the worker dies before that? The time runs out, nobody has reported, and the next worker gets the message. | q>w "receipt 7, second try" red | w
```

In this last case, the receipt may already have been printed. The queue cannot know. This is where "at least once" comes from.

## In depth

### Numbers instead of names

What really travels over the line?

```rust title="src/main.rs"
pub mod kitchen {
    tonic::include_proto!("cafe.kitchen.v1");
}

use kitchen::OrderRequest;
use prost::Message;

/// The same message, as somebody with an older file sees it.
#[derive(Clone, PartialEq, Message)]
struct OldOrderRequest {
    #[prost(string, tag = "1")]
    drink: String,
}

fn main() {
    let order = OrderRequest { drink: "Tea".into(), cups: 2, note: None };
    let bytes = order.encode_to_vec();
    println!("{bytes:?}");

    let old = OldOrderRequest::decode(bytes.as_slice()).unwrap();
    println!("the old one reads: {old:?}");

    let new = OrderRequest::decode(OldOrderRequest { drink: "Tea".into() }.encode_to_vec().as_slice()).unwrap();
    println!("the new one reads: {new:?}");
}
```

```bash
cargo run -q
```

```text
[10, 3, 84, 101, 97, 16, 2]
the old one reads: OldOrderRequest { drink: "Tea" }
the new one reads: OrderRequest { drink: "Tea", cups: 0, note: None }
```

```boxes
title The seven bytes of an order
row
seg 10 | field 1, a text | blue | 1.2
seg 3 | length | gray | 0.8
seg 84 101 97 | T e a | green | 2
seg 16 | field 2, a number | orange | 1.2
seg 2 | cups | green | 0.8
```

Only the **number** of the field is there, no name. From this follow the rules for changes:

| Change | Allowed? |
| --- | --- |
| Add a new field with a new number | Yes. The old side skips it, the new one gets the default |
| Rename a field | Yes on the wire, the number counts. (Not in the code, and not in JSON) |
| Remove a field | Yes, but block the number: `reserved 3;` |
| Use a number again with another meaning | **Never.** The old side reads nonsense |
| Change the type | Practically never |

And note the missing value: `cups` has become `0`. In proto3, "missing" and "0" look the same. If you need the difference, write `optional`, then it becomes an `Option` in Rust. So never give the 0 of an `enum` a real meaning, but always `UNSPECIFIED`.

The tool `buf` compares two versions of a `.proto` file and reports forbidden changes. It belongs in CI.

### Errors with a meaning

The codes of gRPC tell the caller above all one thing: may I try again?

| Code | Meaning | Again? |
| --- | --- | --- |
| `INVALID_ARGUMENT`, `NOT_FOUND`, `ALREADY_EXISTS` | The question is wrong, or the answer is no | No |
| `UNAUTHENTICATED`, `PERMISSION_DENIED` | Who are you? You may not | No |
| `UNAVAILABLE` | Not there right now | Yes, with a pause |
| `RESOURCE_EXHAUSTED` | Too much at the moment | Later |
| `DEADLINE_EXCEEDED` | The time is over. Perhaps it was done all the same | Only if repeating does no harm |
| `INTERNAL`, `UNKNOWN` | Something is broken | Rather not |

A `panic!` or a forgotten error becomes `UNKNOWN`. So translate your own errors on purpose, with `impl From<MyError> for Status`, and leave inner details out, as with [web services](/programming/rust/38-web-services/#errors).

### A deadline for the whole chain

With HTTP, everybody has their own time limit and knows nothing of the others. gRPC sends it **along**, in the header `grpc-timeout`:

```rust title="src/main.rs"
pub mod kitchen {
    tonic::include_proto!("cafe.kitchen.v1");
}

use kitchen::kitchen_client::KitchenClient;
use kitchen::kitchen_server::{Kitchen, KitchenServer};
use kitchen::{OrderReply, OrderRequest, Step, WatchRequest};
use std::time::Duration;
use tokio::time::sleep;
use tonic::{Request, Response, Status, transport::Server};

struct Slow;

/// Tells us when it is dropped.
struct Notice;
impl Drop for Notice {
    fn drop(&mut self) {
        println!("kitchen: I stop working on it");
    }
}

#[tonic::async_trait]
impl Kitchen for Slow {
    async fn order(&self, request: Request<OrderRequest>) -> Result<Response<OrderReply>, Status> {
        println!("kitchen: the guest waits for {:?}", request.metadata().get("grpc-timeout").expect("has a deadline"));
        let _notice = Notice;
        sleep(Duration::from_secs(60)).await;
        Ok(Response::new(OrderReply { id: 7 }))
    }

    type WatchStream = tokio_stream::Empty<Result<Step, Status>>;
    async fn watch(&self, _: Request<WatchRequest>) -> Result<Response<Self::WatchStream>, Status> {
        Err(Status::unimplemented("not today"))
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tokio::spawn(Server::builder().add_service(KitchenServer::new(Slow)).serve("127.0.0.1:8600".parse()?));
    sleep(Duration::from_millis(100)).await;

    let mut client = KitchenClient::connect("http://127.0.0.1:8600").await?;
    let mut request = Request::new(OrderRequest { drink: "Tea".into(), cups: 1, note: None });
    request.set_timeout(Duration::from_millis(200));
    let problem = client.order(request).await.unwrap_err();
    sleep(Duration::from_millis(50)).await;
    println!("till: {:?}", problem.code());
    Ok(())
}
```

```bash
cargo run -q
```

```text
kitchen: the guest waits for "200000u"
kitchen: I stop working on it
till: Cancelled
```

(`200000u` are 200,000 microseconds. And a peculiarity: if tonic's own client notices first that the time is over, it says `Cancelled`. Other libraries, and servers, say `DEADLINE_EXCEEDED`. So treat both alike.) The kitchen stops when the time is over: its future is dropped. If it calls another service itself, it should hand on **the rest of the time**, not a new full limit. Then nobody at the end of the chain works for a guest who has long gone.

### Streams, and three things about operation

- There are four kinds of `rpc`: one question, one answer. One question, many answers (`returns (stream ...)`). Many questions, one answer. And both sides at the same time, like a telephone conversation. The channel in `watch` holds 4 steps. If the watcher is slow, the kitchen waits: backpressure, right across the network.
- **Distributing the load:** gRPC keeps **one** connection (HTTP/2) for all calls. A simple load balancer that distributes *connections* then sends everything to a single server. You need one that understands HTTP/2, or a client that knows all addresses (`Channel::balance_list`).
- **Looking inside:** the bytes cannot be read by people. For trying out, there is `grpcurl`, the `curl` for gRPC. For this, the server needs the service `tonic-reflection`, and `tonic-health` for "are you alive?".
- Browsers cannot speak gRPC directly. For them, there is gRPC-Web, or simply JSON.

### A real queue

Now to the messages. We take NATS with its storage *JetStream*, because it is small and starts at once:

```bash
docker run --rm -d --name rust-nats -p 127.0.0.1:54222:4222 nats:2.12 -js > container.txt
cargo add async-nats futures -q
```

Three receipts, and a worker to whom everything happens:

```rust title="src/main.rs"
use async_nats::jetstream::{self, AckKind, consumer::pull, stream};
use futures::StreamExt;
use std::time::Duration;

#[tokio::main]
async fn main() -> Result<(), async_nats::Error> {
    let queue = jetstream::new(async_nats::connect("127.0.0.1:54222").await?);
    let stream = queue
        .create_stream(stream::Config {
            name: "RECEIPTS".into(),
            subjects: vec!["receipts.>".into()],
            retention: stream::RetentionPolicy::WorkQueue,
            ..Default::default()
        })
        .await?;
    for id in 1..=3 {
        let saved = queue.publish("receipts.print", format!("receipt {id}").into()).await?.await?;
        println!("saved as number {}", saved.sequence);
    }

    let worker = stream
        .create_consumer(pull::Config {
            durable_name: Some("printer".into()),
            ack_wait: Duration::from_millis(300),
            max_deliver: 3,
            ..Default::default()
        })
        .await?;
    let mut messages = worker.messages().await?.take(5);
    while let Some(message) = messages.next().await {
        let message = message?;
        let delivered = message.info()?.delivered;
        let text = std::str::from_utf8(&message.payload)?;
        print!("{text}, delivery {delivered}: ");
        match (text, delivered) {
            ("receipt 2", 1) => println!("the plug is pulled, no answer"),
            ("receipt 3", 1) => {
                message.ack_with(AckKind::Nak(Some(Duration::from_millis(500)))).await?;
                println!("no paper, please again in half a second");
            }
            _ => {
                message.double_ack().await?;
                println!("printed");
            }
        }
    }
    Ok(())
}
```

```bash
cargo run -q
docker stop rust-nats > container.txt
```

```text
saved as number 1
saved as number 2
saved as number 3
receipt 1, delivery 1: printed
receipt 2, delivery 1: the plug is pulled, no answer
receipt 3, delivery 1: no paper, please again in half a second
receipt 2, delivery 2: printed
receipt 3, delivery 2: printed
```

- `publish(...).await?.await?`: the first `.await` sends it. The second waits until the queue has **saved** it. Without the second one, you do not know whether it has arrived.
- `WorkQueue`: each message is for one worker, and is deleted after the `ack`.
- `ack_wait`: how long a message is lent out. It must be **longer** than the work ever takes. Otherwise a second worker begins while the first one is still busy. For long work, there is `AckKind::Progress`, "I am still at it".
- `Nak`: "I can't do it right now, please again later". Quicker than letting the time run out.
- `max_deliver: 3`: after three times, it stops. More about this below.
- `double_ack` waits until the queue has confirmed the `ack`.

### At most, at least, exactly

When does the worker say `ack`? This one decision settles everything:

```boxes
title Before or after the work?
row First ack, then work
seg ack | the queue forgets it | orange | 1
seg work | crash here: the receipt is lost | red | 3
row First work, then ack
seg work | crash here: comes again, good | green | 3
seg ack | crash just before: comes again, twice | orange | 1
```

- **At most once:** first `ack`. Something may be lost. All right for a measurement every second.
- **At least once:** first the work. Something may come twice. The normal choice.
- **Exactly once** does not exist as a property of the queue. It arises when *at least once* meets a worker that **recognises repetitions**.

How does it recognise them? You know three ways already:

1. **The work is idempotent by itself:** "set the status of order 7 to paid". Twice does no harm.
2. **A table with the numbers that are done,** in the **same transaction** as the result. That is `UNIQUE` on the key, from [Databases](/programming/rust/39-databases/#worked-example).
3. **Hand the number on:** if the work is a call to a payment service, send the number of the message as the idempotency key.

And the printer? It has no memory, no transaction. A second receipt cannot be excluded with certainty. So one decides which mistake is cheaper, and prints "COPY" on it from the second delivery on. That is not a trick. That is how honest systems look.

### The poisoned message

One message is broken, and the worker panics on it. The queue delivers it again. The worker panics again. For ever, and everything behind it waits. Therefore:

- An upper limit for the deliveries (`max_deliver`).
- After that, it goes aside into a **dead letter queue**, with the reason. Somebody gets an alarm when it is not empty.
- Growing pauses between the tries, as with HTTP clients.
- Distinguish: "cannot be read" will never work, so put it aside at once. "Database not reachable" may work later.

### Two things that are often forgotten

**Order.** With one worker, the messages come one after the other. With ten, number 5 can be finished before number 4. And a repeated one comes later anyway. If the order matters (first "opened", then "closed"), then only for **the same thing**: all messages of one customer to the same worker (Kafka calls this a *partition*), or a version number in each message, and the older one is ignored.

**Save and send.** The order goes into the database, then the message into the queue. In between, the program can die: an order without a message. The other way round: a message without an order. There is no common transaction for both. The way out is called **outbox**:

```mermaid
flowchart LR
  S["Service"] -->|"one transaction"| T[("orders<br/>+ outbox")]
  T --> R["Sender<br/>reads the outbox"]
  R -->|"publish, then mark"| Q["Queue"]
  Q --> W["Worker<br/>recognises repetitions"]
```

The message is written into a table, in the **same transaction** as the order. A small loop reads this table, sends, and marks what has been sent. If it dies between sending and marking, the message goes out twice. But that is something the worker can deal with.

And very often, a table alone is quite enough. PostgreSQL with `FOR UPDATE SKIP LOCKED` is a good queue for up to some thousand messages per second. You will build one in the last stage: [a job system](/programming/rust/#stage-8-complex-systems).

### What when?

| | Call (HTTP, gRPC) | Queue |
| --- | --- | --- |
| The answer is needed at once | Yes | No |
| The other side is away for 5 minutes | Error | Nobody notices |
| A sudden rush | Both must bear it | The queue becomes longer, the worker keeps its pace |
| Finding faults | One trace | Harder: what happened when? |
| Additional system in operation | No | Yes |

HTTP with JSON or gRPC? To the outside, and with few services: JSON, since everybody can read it. Between many services of your own, in several languages, with many calls: gRPC.

## Worked example

A worker for payments. The queue delivers at least once, the worker can die at any point. We play through **every** place where the plug can be pulled, and count at the end.

**1. What is the result, and what is the proof that it is done?** The money, and the number of the message. Both must become visible **together**.

**2. What if the proof already exists?** Then only say `ack`, and do nothing.

```rust title="src/main.rs"
use std::collections::{HashSet, VecDeque};

#[derive(Clone, Copy, Debug, PartialEq)]
enum Plug {
    BeforeWork,
    AfterWork,
    Never,
}

#[derive(Default)]
struct Bank {
    done: HashSet<u32>,
    cents: u32,
}

impl Bank {
    /// Money and proof in one step, like a transaction. `false`: was there already.
    fn pay_once(&mut self, message: u32, cents: u32) -> bool {
        let new = self.done.insert(message);
        if new {
            self.cents += cents;
        }
        new
    }
}

/// Works until the queue is empty. The plug is pulled once, at message 2.
fn run(plug: Plug, careful: bool) -> u32 {
    let mut queue = VecDeque::from([(1, 100), (2, 100), (3, 100)]);
    let (mut bank, mut careless_sum, mut pulled) = (Bank::default(), 0, plug == Plug::Never);
    while let Some(&(message, cents)) = queue.front() {
        let now = message == 2 && !pulled;
        if now && plug == Plug::BeforeWork {
            pulled = true;
            continue; // no ack: the message is still in the queue
        }
        bank.pay_once(message, cents);
        careless_sum += cents;
        if now && plug == Plug::AfterWork {
            pulled = true;
            continue;
        }
        queue.pop_front(); // ack
    }
    if careful { bank.cents } else { careless_sum }
}

fn main() {
    for plug in [Plug::Never, Plug::BeforeWork, Plug::AfterWork] {
        println!("{plug:?}: careless {}, careful {}", run(plug, false), run(plug, true));
    }
}
```

```bash
cargo run -q
cd ..
```

```text
Never: careless 300, careful 300
BeforeWork: careless 300, careful 300
AfterWork: careless 400, careful 300
```

300 is right. The careless worker pays 400 if the plug is pulled between the work and the `ack`. The careful one always pays 300.

**What you should remember:** Deliver at least once, and process idempotently. Together, that is "exactly once" as far as anybody can notice. And test it by pulling the plug at **every** place, not only at the convenient ones.

## Demo lab

1. `./41-grpc-and-queues/setup.sh`, then `cd ~/rust-labs/41-grpc-and-queues`.
2. You build the heart of a queue yourself: `put`, `take` (with a lease), `ack`, `nack`, a limit for the tries, growing pauses, and dead letters. All in memory, without a network, with the time as a parameter.
3. The hardest test: an `ack` that comes too late, when the message has already been lent to somebody else. And a random test that pulls the plug thousands of times.
4. `cargo test`, then compare with the solution, then `./41-grpc-and-queues/teardown.sh`.

## Exercises

**Recall**

1. What do the numbers in a `.proto` file mean?
2. What does a worker tell the queue with `ack`?
3. What is a dead letter queue?

**Apply**

4. Add a table number to `OrderRequest`. "No table" (to go) must be different from "table 0".
5. Your function has an error `enum StoreError { Missing, Timeout }`. Translate it into `Status`.
6. A message says: "add 50 points to customer 7". Change the message, or the worker, so that a repetition does no harm. Name two ways.

**Troubleshoot**

7. Since the new version, the old clients see `cups` = 4712. In the `.proto`, field 2 was removed, and later a new field `customer = 2` was added. Explain.
8. Some receipts are printed twice, always the long ones. `ack_wait` is 30 seconds.
9. There are three gRPC servers behind a load balancer. One of them has all the load.

**Design**

10. A guest orders. The kitchen, the stock, the bonus points and the statistics must learn about it. Calls or messages?
11. The queue grows and grows. Which three causes are possible, and what do you do about each?
12. An email must be sent for each order. "Exactly once, please."

<details>
<summary>Solutions</summary>

1. They stand for the field on the wire. They must never be used again for something else.
2. "Done. You may delete it."
3. A place for messages that have failed too often. They do not block the others, and somebody can look at them.
4. `optional uint32 table = 4;`. In Rust, `Option<u32>`.
5. `impl From<StoreError> for Status { fn from(e: StoreError) -> Self { match e { StoreError::Missing => Status::not_found("no such order"), StoreError::Timeout => Status::unavailable("please try again") } } }`.
6. The message carries a number of its own, and the worker stores it together with the points in one transaction. Or the message says the **result**, "the customer now has 250 points, version 8", and older versions are ignored.
7. Number 2 has been used again. Old clients read the customer number as cups. After removing, `reserved 2;` belongs in the message.
8. Printing long ones takes more than 30 seconds. The queue thinks that the worker is dead, and gives the message to the next one. A longer `ack_wait`, or report progress in between.
9. gRPC keeps one connection. The load balancer distributes connections, not calls. One that understands HTTP/2 is needed, or distribution in the client.
10. The kitchen perhaps with a call, if the guest should learn at once whether it works. The rest as one message "ordered", which everybody who is interested receives. So the order still works when the statistics are down.
11. More comes in than the workers can do (more workers). The work has become slower, for example the database (look for the cause, more workers would make it worse). One message fails again and again (limit, dead letters). In each case, an alarm on the **age of the oldest** message.
12. Strictly speaking, impossible: the mail server is a foreign system. Close to it: a table of the mails that have been sent, with the order number as the key, and handing this number to the mail service if it recognises repetitions. The remaining gap is tiny. Then rather twice than never.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./41-grpc-and-queues/break.sh`, then `~/rust-labs/41-grpc-and-queues-broken`.

**The message:** "Sometimes a job disappears, although no worker has finished it. And one broken job keeps two workers busy all day."

<details>
<summary>Solution</summary>

1. `cargo test` shows three failures: `a_late_ack_does_not_count`, `after_three_tries_it_goes_aside`, and `a_dead_worker_gives_nothing_back_but_the_time_does`. The last two have the same cause.
2. **The disappearing one:** worker A takes the job and is slow. The lease ends, and worker B gets it. Now A reports `ack`, and the queue deletes the job, although B is still working on it. If B then fails, the job is gone. In the code, `ack` only compares the number of the job, not of the **lease**. Repair: each lending gets a new number (a *receipt*), and only the newest one counts.
3. **The broken one:** the number of tries is counted in `nack`. But a worker that crashes does not send a `nack`. Its lease simply runs out. So this kind of failure is never counted. Repair: count in `take`, when lending.
4. Lesson: a dead worker says nothing. Everything that must be counted has to be counted **before** the work.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What identifies a field on the wire in Protocol Buffers?
- Its name
+ Its number
- Its position in the file
! That is why a number must never be used again.

? A field without optional is missing in the message. What does the receiver see?
- An error
+ The default value, for example 0 or an empty text
- None
! If you need the difference, write optional.

? Which file makes Rust code out of the .proto file before compiling?
= build.rs
! Cargo runs it before the program itself is compiled.

? Which gRPC code means "not there right now, you may try again"?
= UNAVAILABLE | Unavailable
! INVALID_ARGUMENT would get the same answer again.

? When should a worker send the ack, if nothing may be lost?
- As soon as it has the message
+ After the work
- Before the work and after it
! Otherwise a crash during the work loses the message.

? What does a queue do when the lease has run out and no ack has come?
- It deletes the message
+ It delivers it again
- It stops
! Maybe the first worker is only slow. So repetitions are always possible.

? How do you get "exactly once" in practice?
- With a more expensive queue
- With a single worker
+ At least once, plus a worker that recognises repetitions
! The proof must be saved together with the result, in one transaction.

? What does the outbox pattern solve?
+ Saving something and sending a message about it cannot be torn apart
- Too large messages
- The order of messages
! The message is written into a table in the same transaction.

? A message always fails. What must there be?
- More workers
- A longer lease
+ An upper limit, and a place for dead letters
! Otherwise it blocks workers for ever.

? Which header carries the remaining time in gRPC?
= grpc-timeout
! So each service in the chain knows how long somebody is still waiting.
```

## Common mistakes

| Mistake | Effect | Better |
| --- | --- | --- |
| Using field numbers again | Old programs read nonsense | `reserved` |
| No deadline for calls | They hang for ever | `set_timeout`, hand on the rest |
| `ack` before the work | Messages are lost | After it |
| Expecting that nothing comes twice | Paid twice | Recognise repetitions |
| No limit for tries | One broken message blocks everything | `max_deliver`, dead letters |
| Large data in messages | Slow, the queue runs full | Put the data in a store, only send the address |

## In production

- Watch the **age of the oldest message**, not only their number. 10,000 waiting ones are fine if they are finished in 20 seconds.
- Queues hide problems. A worker that has been standing still for hours looks like silence. Set an alarm.
- Put a version, a number and the trace number into every message.
- Old and new workers run at the same time during a release. So a new kind of message may only be sent when all workers can read it.
- Before deleting dead letters, find out why they are there. Build a way to send them in again after the repair.

## The same idea in other languages

| | Rust | Python | Go |
| --- | --- | --- | --- |
| gRPC | `tonic` | `grpcio` | [`google.golang.org/grpc`](/programming/go/31-grpc/) |
| Server as | A trait. A missing function does not compile | A class. A missing function answers `UNIMPLEMENTED` | An interface, also with `Unimplemented...Server` |
| Deadline | `set_timeout`, the future is dropped | `timeout=` | `context.WithTimeout`, goes along by itself |
| Queues | `async-nats`, `lapin`, `rdkafka` | `nats-py`, `pika`, Celery | `nats.go`, `amqp091-go` |

The `.proto` file is the same for all of them. A till in Python can call a kitchen in Rust, and neither of them notices the language of the other.

## Oral questions

1. When do you take a call, when a message? (See [What when?](#what-when).)
2. How may a `.proto` file change, and why exactly like this? ([Numbers instead of names](#numbers-instead-of-names))
3. Explain at most once, at least once and exactly once with a worker that dies. ([At most, at least, exactly](#at-most-at-least-exactly))
4. How do you save an order and send a message about it, without losing one of them? ([Save and send](#two-things-that-are-often-forgotten))
5. What do you do with a message that always fails? ([The poisoned message](#the-poisoned-message))

## Cheat sheet

```rust norun
// build.rs: tonic_prost_build::compile_protos("proto/x.proto")
pub mod x { tonic::include_proto!("package.name.v1"); }

#[tonic::async_trait]
impl Kitchen for Bruna {
    async fn order(&self, r: Request<In>) -> Result<Response<Out>, Status> { .. }
}
Server::builder().add_service(KitchenServer::new(Bruna)).serve(address).await?;

let mut client = KitchenClient::connect("http://...").await?;
request.set_timeout(Duration::from_millis(200));
Err(Status::not_found("..."))         status.code() == Code::Unavailable
while let Some(item) = stream.message().await? { .. }

queue.publish(subject, bytes.into()).await?.await?;       // the second one: saved
message.double_ack().await?                                // after the work
message.ack_with(AckKind::Nak(Some(pause))).await?
```

## Primary sources

- [tonic](https://docs.rs/tonic) and its [examples](https://github.com/hyperium/tonic/tree/master/examples)
- [Protocol Buffers: language guide](https://protobuf.dev/programming-guides/proto3/), section "Updating a message type"
- [gRPC: status codes](https://grpc.io/docs/guides/status-codes/) and [deadlines](https://grpc.io/docs/guides/deadlines/)
- [NATS JetStream: consumers](https://docs.nats.io/nats-concepts/jetstream/consumers)
- [CBS News on the Santander payments of 2021](https://www.cbsnews.com/news/santander-bank-seeks-to-recover-175-million-christmas-mistake)

```next
win A pulled plug costs you nothing any more: no job is lost, none counts twice, and a broken one lies aside with a label.
hook Everything works, on Lena's laptop. Now the program must go to 40 cafés: some with new servers, some with a Raspberry Pi, one with a Linux from 2014. One file, 3 megabytes, for all of them?
/programming/rust/42-building-and-releasing/ | Building and releasing
```
