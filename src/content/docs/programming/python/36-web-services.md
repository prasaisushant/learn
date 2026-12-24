---
title: Web services
description: Build a service with FastAPI that checks its input, answers under load, says whether it is healthy, and stops without losing a single order.
sidebar:
  label: Web services
  order: 36
---

*Tested with Python 3.14.6, FastAPI on Starlette 1.11 and Uvicorn 0.58, on Linux with 4 processor cores. Time: about 100 minutes with the lab.*

```story
Friday, five past twelve. The harbour branch is full. Sam has improved a small thing in the order service and starts the new version. It takes four seconds.
In these four seconds, seven guests pressed "Order". Their phones showed a turning circle, then "Something went wrong". Three pressed again, and got two lunches. Four went to the bakery next door.
"But the update worked," says Sam. "Everything is green."
"Yes," says Lena. "It was only not there for a moment." She looks at the empty table by the window. "How does one change a wheel while driving?"
```

```guess
? A service is stopped while it is working on an order. What happens to the order?
- It is always lost
- The operating system finishes it
+ That depends on whether the program listens to the signal to stop
! Kubernetes, systemd and Docker first ask politely, with the signal `SIGTERM`. Whoever hears it can finish the work, and go. Whoever does not is switched off some seconds later, in the middle of a sentence.
```

## The basics first

### A service is a function that waits

Until now, your programs started, did something, and ended. A **web service** starts and waits. A request comes in, a function is called, its result goes back. Then it waits again, for months.

In [HTTP and APIs](/programming/python/25-http-and-apis/), you were the guest who orders. Now you are the kitchen. With the library **FastAPI**, one function is enough. Uvicorn is the program that listens to the network and calls your function:

```bash norun
pip install fastapi uvicorn
```

```python title="hello.py"
from fastapi import FastAPI

app = FastAPI()


@app.get("/price/{item}")
def price(item: str, amount: int = 1):
    prices = {"coffee": 280, "cake": 420}
    return {"item": item, "cents": prices.get(item, 0) * amount}
```

- `app` is the service. The [decorator](/programming/python/15-decorators/) `@app.get("/price/{item}")` says: if somebody sends `GET` for this path, call the function below.
- `{item}` in the path becomes the argument `item`.
- `amount` is not in the path. So it comes from the part after the question mark.
- The dictionary that you return becomes JSON.

Start it. `hello:app` means: from the file `hello.py`, the variable `app`:

```bash norun
uvicorn hello:app --port 8000
```

It now waits. Open a second terminal, and ask:

```bash hidden
uvicorn hello:app --port 8000 > log.txt 2>&1 &
echo $! > pid; sleep 2
```

```bash
curl -s "http://127.0.0.1:8000/price/coffee?amount=3"
```

```text
{"item":"coffee","cents":840}
```

### The types are the doorman

And now somebody sends nonsense:

```bash
curl -s -w "\nstatus %{http_code}\n" "http://127.0.0.1:8000/price/coffee?amount=many"
```

```text
{"detail":[{"type":"int_parsing","loc":["query","amount"],"msg":"Input should be a valid integer, unable to parse string as an integer","input":"many"}]}
status 422
```

You have not written any check. FastAPI reads the [type hint](/programming/python/16-type-hints/) `amount: int`, and does not even let the request through to your function. The answer says exactly **where** (`loc`: in the `query`, `amount`), **what** (`msg`), and what came in (`input`). The status 422 means "I understand the format, but the content is wrong".

And there is a present: open `http://127.0.0.1:8000/docs` in the browser. There is a finished manual for your service, with buttons to try it out. It is made from the same types.

```bash hidden
kill $(cat pid); sleep 1
```

```scene
title The way of a request
g phone 0,0.7 "guest" "GET /price"
u server 33,0.7 "Uvicorn" "speaks HTTP"
f shield 66,0.7 "FastAPI" "checks"
y gear 100,0.7 "your function" "decides"
step A guest sends some text through the network. | g>u "text" blue | hi u
step Uvicorn takes it apart: method, path, headers, body. | u>f "GET, path" blue | hi u
step FastAPI finds the function, and turns text into the types that you asked for. If it does not fit, it answers with 422 itself. | f>u "422" red | hi f
step If it fits, your function gets clean values. | f>y "'coffee', 3" green | hi y
step The dictionary goes back, and arrives as JSON with status 200. | y>f>u>g "840" green | hi g
```

:::tip[First visit?]
With this, you can already build something useful. Read on until "`def` or `async def`?", because this is where most services go wrong. Come back for the rest when the first service goes into production.
:::

## Why this matters

Nearly everything that you operate is a web service: the shop, the metrics, the API of Kubernetes itself. And the small internal service that "only" one team uses becomes important faster than anyone thinks.

A real pattern from many post-mortems: a service answers in 10 milliseconds. One day, a colleague adds an `async def` function that makes one slow, blocking call. In the test, everything is fine: one request, 2 seconds, right result. In production, the **whole** service stands still for 2 seconds at each call, health check included. Kubernetes sees "does not answer", and restarts the container. All requests in it are lost, the others get more load, and are restarted, too. One word in front of one function.

## Objectives

After this page you can:

- build a service with FastAPI that validates paths, queries, headers and bodies
- choose between `def` and `async def`, and explain why the wrong choice stops everything
- decide how many workers you need, and where the state must live
- answer the questions "alive?" and "ready?" separately
- stop a service so that no request is lost, and prove it
- test it without a network

## Prerequisites

- [HTTP and APIs](/programming/python/25-http-and-apis/), [Type hints](/programming/python/16-type-hints/), [asyncio](/programming/python/30-asyncio/)
- [Threads and the GIL](/programming/python/28-threads/)
- Nice to have: [Running well](/programming/deploying/03-running-well/), which explains signals and health checks for all languages

## Mental model

```mermaid
flowchart LR
  LB["load balancer<br/>asks: ready?"] --> W1 & W2
  subgraph M["one machine or container"]
    W1["worker 1<br/>event loop<br/>+ thread pool"]
    W2["worker 2<br/>event loop<br/>+ thread pool"]
  end
  W1 & W2 --> DB[("database<br/>everything that must last")]
```

Three sentences carry this whole page:

1. A worker is **one process** with one event loop. Whoever blocks the loop blocks everybody.
2. A worker **forgets everything** when it stops, and knows nothing about its neighbours. What must last belongs in the database.
3. A worker **can go at any time**. So the going must be a normal event, not an accident.

## In depth

### Who is who

| Name | What it is |
| --- | --- |
| **ASGI** | An agreement: how a server calls a Python application. Asynchronous |
| WSGI | The older agreement, one thread per request. Flask and classic Django use it |
| **Uvicorn** | A server for ASGI. Speaks HTTP to the outside |
| Gunicorn | A server for WSGI |
| **Starlette** | The basis under FastAPI: paths, requests, answers |
| **Pydantic** | Checks and converts data by type hints |
| **FastAPI** | Connects Starlette and Pydantic, and writes the documentation |

ASGI looks mysterious, but it is just one function with three arguments. This is a complete service without any framework:

```python title="bare.py"
async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    text = f"You asked for {scope['method']} {scope['path']}\n".encode()
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-type", b"text/plain")]})
    await send({"type": "http.response.body", "body": text})
```

```bash
uvicorn bare:app --port 8001 --log-level warning & sleep 1.5
curl -s http://127.0.0.1:8001/hello
kill %1
```

```text
You asked for GET /hello
```

`scope` describes the request, `receive` brings the body in pieces, `send` sends the answer in pieces. Everything else is comfort on top of it.

- `scope["headers"]` is a list of pairs of `bytes`, with the names in small letters. So you ask with `dict(scope["headers"]).get(b"x-request-id")`.
- `scope["type"]` can also be `"websocket"`, a connection that stays open in both directions, or `"lifespan"`, which announces the start and the end of the service. The older WSGI knows neither of them.

For comparison, a complete WSGI service. The standard library brings a small server for trying it out:

```python title="old_bare.py"
import threading
import urllib.request
from wsgiref.simple_server import WSGIRequestHandler, make_server


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def app(environ, start_response):
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [f"You asked for {environ['REQUEST_METHOD']} {environ['PATH_INFO']}".encode()]


with make_server("127.0.0.1", 0, app, handler_class=Quiet) as server:
    threading.Thread(target=server.handle_request).start()
    print(urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/hello").read())
```

```text
b'You asked for GET /hello'
```

The function gets everything about the request in one dictionary, calls `start_response` once, and returns a list of `bytes`. It occupies its thread until everything is finished. This is the whole difference: there is no `await` in it.

### Input: path, query, header, body

A real order comes as a body in JSON. For this, you write a **model**, a class that describes the data:

```python title="orders.py"
import threading
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Orders of the Blue Cup")
orders = {}
lock = threading.Lock()  # protects orders


class NewOrder(BaseModel):
    table: int = Field(ge=1, le=40)
    item: str = Field(min_length=1, max_length=50)
    amount: int = Field(default=1, ge=1, le=20)


class Order(NewOrder):
    id: int


@app.post("/orders", status_code=201)
def create(order: NewOrder, user_agent: Annotated[str | None, Header()] = None) -> Order:
    with lock:
        number = len(orders) + 1
        orders[number] = Order(id=number, **order.model_dump())
    print("order", number, "from", user_agent)
    return orders[number]


@app.get("/orders/{number}")
def read(number: int) -> Order:
    if number not in orders:
        raise HTTPException(404, f"there is no order {number}")
    return orders[number]


@app.get("/orders")
def find(table: int | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 20) -> list[Order]:
    found = [order for order in list(orders.values()) if table is None or order.table == table]
    return found[:limit]
```

FastAPI decides by simple rules where a value comes from:

1. The name is in the path: from the **path**.
2. The type is a model: from the **body**.
3. Otherwise: from the **query**, the part after `?`.
4. If something else is wanted, you say it with `Annotated[..., Header()]`. The name `user_agent` becomes the header `User-Agent`.

`ge` means "greater or equal", `le` "less or equal". `-> Order` checks and filters the **answer**: a field that is not in `Order` never leaves the house. This way, an internal field such as a password hash cannot slip out by accident.

`status_code=201` means "created". `HTTPException` ends the function, and sends the given status. It can also send headers along: `HTTPException(401, "who are you?", headers={"WWW-Authenticate": "Bearer"})`.

`order.model_dump()` makes a normal dictionary out of the model, and the two stars hand over its entries as named arguments. So the new `Order` gets everything from the `NewOrder`, and an `id` in addition.

**Why the lock?** Functions with `def` run in several threads, as the next section shows. Without the lock, two guests could get the same number in the same moment, and the second order would replace the first.

**The order of the functions matters.** FastAPI goes through the paths from the top to the bottom, and takes the first one that fits. If you want a path `/orders/today`, it must stand **above** `/orders/{number}`. Otherwise, `today` is taken for a number, and the guest gets a 422.

```bash hidden
uvicorn orders:app --port 8000 > log.txt 2>&1 &
echo $! > pid; sleep 2
```

```bash
U=http://127.0.0.1:8000/orders
curl -s $U -H 'Content-Type: application/json' -d '{"table": 4, "item": "coffee"}'; echo
curl -s $U -H 'Content-Type: application/json' -d '{"table": 99, "item": ""}' | python3 -c '
import json, sys
for problem in json.load(sys.stdin)["detail"]:
    print(problem["loc"], problem["msg"])'
curl -s $U/7; echo
curl -s "$U?table=4&limit=5"; echo
```

```text
{"table":4,"item":"coffee","amount":1,"id":1}
['body', 'table'] Input should be less than or equal to 40
['body', 'item'] String should have at least 1 character
{"detail":"there is no order 7"}
[{"table":4,"item":"coffee","amount":1,"id":1}]
```

```bash hidden
kill $(cat pid); sleep 1
```

`curl -d` sends a body, and makes it a `POST`. `-H` adds a header. Both mistakes are reported **at once**, not one after the other.

**`limit` has a maximum, and this is not a detail.** A list without an upper limit is fine with 50 orders. With 5 million, one single request fills the memory. Each list needs a limit.

### `def` or `async def`?

FastAPI accepts both, but treats them completely differently:

```python title="two_ways.py"
import time

from fastapi import FastAPI

app = FastAPI()


@app.get("/wrong")
async def wrong():
    time.sleep(0.2)
    return "done"


@app.get("/right")
def right():
    time.sleep(0.2)
    return "done"
```

`time.sleep` stands for everything that blocks: `requests`, `psycopg.connect`, a large file. Now ten guests at the same time:

```python title="ten_guests.py"
import time
from concurrent.futures import ThreadPoolExecutor

import httpx


def ask(path):
    return httpx.get(f"http://127.0.0.1:8000{path}", timeout=10).status_code


for path in ("/wrong", "/right"):
    start = time.perf_counter()
    with ThreadPoolExecutor(10) as pool:
        list(pool.map(ask, [path] * 10))
    print(f"{path:<7}{time.perf_counter() - start:.1f} seconds")
```

```bash
uvicorn two_ways:app --port 8000 --log-level warning & sleep 2
python3 ten_guests.py
kill %1
```

```text title="Example run"
/wrong 2.1 seconds
/right 0.3 seconds
```

- **`async def` runs on the event loop itself.** While `time.sleep` sleeps, the loop sleeps. One after the other, ten times 0.2 seconds. The health check waits in the same queue.
- **`def` runs in a thread pool,** which FastAPI has ready for it. The loop stays free. By default, there are 40 threads per worker, so 40 at the same time.

| Your function | Write |
| --- | --- |
| calls something that blocks: `requests`, `psycopg` in the normal way, files | `def` |
| only uses `await`, for example with `httpx.AsyncClient` | `async def` |
| you do not know | **`def`**. It does not stop the whole service. But several run at the same time, so shared data needs a lock |
| calculates for seconds | Neither. A process pool, or a job queue |

So `async` is not "faster". It is a promise: *I never block.* If you cannot keep it, do not make it.

### Workers: several processes

One worker uses about one core, because of the [GIL](/programming/python/28-threads/). `--workers 4` starts four processes. And then this happens:

```python title="counter.py"
import os

from fastapi import FastAPI

app = FastAPI()
count = 0


@app.get("/")
def visit():
    global count
    count += 1
    return {"visitor": count, "worker": os.getpid() % 100}
```

```bash
uvicorn counter:app --port 8000 --workers 3 --log-level error & sleep 3
for i in 1 2 3 4 5 6 7 8; do curl -s http://127.0.0.1:8000/; echo; done
kill %1; sleep 1
```

```text title="Example run"
{"visitor":1,"worker":85}
{"visitor":1,"worker":86}
{"visitor":2,"worker":86}
{"visitor":3,"worker":86}
{"visitor":1,"worker":87}
{"visitor":2,"worker":87}
{"visitor":4,"worker":86}
{"visitor":3,"worker":87}
```

There are several "first visitors". Each worker has its own memory, so its own `count`. The same goes for our dictionary `orders`: an order that worker 1 has taken does not exist for worker 2. In the test with one worker, everything is right.

The rule: **a service keeps nothing in memory that somebody would miss.** Orders go into the database, sessions into the database or Redis. A cache is allowed, since it may be empty at any time.

How many workers? On a server of your own: about one per core. **In Kubernetes: one per container,** and more containers instead. Then Kubernetes sees each one, measures each one, and restarts only the broken one.

### Start and end: lifespan

A connection pool is opened once at the start, not at each request. For this, there is a [context manager](/programming/python/14-data-model/) around the whole life of the service, in the form for `async` that you know from the page about [asyncio](/programming/python/30-asyncio/#async-with-and-async-for):

```python title="life.py"
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request


class Pool:
    def __init__(self):
        print("pool opened", flush=True)

    def close(self):
        print("pool closed", flush=True)


@asynccontextmanager
async def lifespan(app):
    app.state.pool = Pool()
    yield
    app.state.pool.close()


app = FastAPI(lifespan=lifespan)


def get_pool(request: Request):
    return request.app.state.pool


@app.get("/")
def home(pool=Depends(get_pool)):
    return type(pool).__name__
```

```bash
uvicorn life:app --port 8000 --log-level warning & sleep 2
curl -s http://127.0.0.1:8000/; echo
kill %1; sleep 1
```

```text
pool opened
"Pool"
pool closed
```

Everything before `yield` happens before the first request, everything after it when the service stops, once the last request has been answered.

`app.state` is an empty object that belongs to the application. You may put onto it whatever all requests should share. The name `pool` is our own. Inside of a function that is called for a request, `request.app` leads back to the application.

`Depends(get_pool)` says: "before you call me, call `get_pool`, and give me the result". This is called **dependency injection**, a big word for "do not fetch it yourself, have it brought to you". The advantage shows in the test: there, you replace `get_pool` by something false, without touching the function. Logins are also checked in this way: `user = Depends(current_user)`.

**A dependency can also clean up.** With `yield` instead of `return`, it is a frame around the request, just as `lifespan` is a frame around the whole service. This is the usual way to lend a database connection:

```python title="borrow.py"
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()


def connection():
    print("  borrow a connection")
    try:
        yield "connection 7"
    finally:
        print("  give it back")


Connection = Annotated[str, Depends(connection)]


def current_user(con: Connection):
    print("  look up the user with", con)
    return "ana"


@app.get("/orders")
def orders(con: Connection, user: Annotated[str, Depends(current_user)]):
    print("  read the orders of", user, "with", con)
    return ["coffee"]


with TestClient(app) as client:
    print(client.get("/orders").json())
```

```text
  borrow a connection
  look up the user with connection 7
  read the orders of ana with connection 7
  give it back
['coffee']
```

1. Everything before `yield` runs before your function. The value after `yield` is handed over. The `finally` runs after your function, also after an exception.
2. **Dependencies can need others:** `current_user` wants a connection itself.
3. Both want one, but it was borrowed only once. **Within one request, each dependency is called only once**, and all get the same value. The next request gets a new one.
4. `Annotated[str, Depends(...)]` with a name of its own saves you from writing it again in each function. `con=Depends(connection)` is the short, older form.

### Alive, and ready

Two different questions, with two different consequences:

| Question | Path | If the answer is no |
| --- | --- | --- |
| Are you **alive**? | `/health/live` | Restart the container |
| Are you **ready** for guests? | `/health/ready` | Send no requests for now, but let it live |

```python title="health.py"
from fastapi import FastAPI, HTTPException

app = FastAPI()
app.state.database_ok = True


@app.get("/health/live")
async def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    if not app.state.database_ok:
        raise HTTPException(503, "the database does not answer")
    return {"status": "ok"}
```

**The most expensive mistake here:** the database is asked in `live`. If the database has a short break, all containers are "dead", and Kubernetes restarts all of them at the same time. The database comes back, and is run over by a hundred starting programs. A restart does not repair a foreign database. So `live` asks nothing except itself.

**And in `ready`?** There, opinions differ, and both sides have a point. Asking the database is right if nothing at all works without it: a copy that cannot reach it, for example because of its own broken network, gets no guests. But if all copies share one database, a short break makes **all** of them unready at the same moment. The load balancer then has nobody left, and the guest sees its bare error page instead of your friendly one. So: ask in `ready` only what this copy cannot do anything without, with a short time limit, and never a service that you could also manage without for a while.

And `live` is `async def` on purpose: this way, it runs on the event loop. If the loop is blocked, it does not answer. That is exactly what it should find out.

### The clean stop

Uvicorn listens to `SIGTERM`. We test it, with a request that takes two seconds:

```python title="slow_order.py"
import asyncio

from fastapi import FastAPI

app = FastAPI()


@app.get("/")
async def order():
    await asyncio.sleep(2)
    return "your coffee"
```

```bash
uvicorn slow_order:app --port 8000 > log.txt 2>&1 & PID=$!
sleep 2
curl -s http://127.0.0.1:8000/ -o answer.txt -w 'old guest: %{http_code}\n' & CURL=$!
sleep 0.5
kill -TERM $PID
sleep 0.5
curl -s http://127.0.0.1:8000/ -w 'new guest: %{http_code}, exit code of curl %{exitcode}\n'
wait $CURL
wait $PID
grep -v process log.txt | tail -5
```

```text
new guest: 000, exit code of curl 7
old guest: 200
INFO:     Shutting down
INFO:     Waiting for connections to close. (CTRL+C to force quit)
INFO:     127.0.0.1:47984 - "GET / HTTP/1.1" 200 OK
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
```

1. The old guest still gets their coffee, although the signal came in the middle of it.
2. The new guest is turned away: status `000` means "no answer at all", and exit code 7 "connection refused". After the signal, Uvicorn accepts nothing new.
3. Then the end of `lifespan` runs, and the process goes.

So is everything fine? Almost. Those are the four seconds of Sam. When a container is stopped, the load balancer hears about it **at the same time**, not before. For some seconds, it still sends new guests, and they stand in front of a closed door.

The solution: keep the door open for a while after the signal, and only then close it. Uvicorn has an option for this. In ships and aeroplanes, somebody who can still do something, but is about to leave, is called a *lame duck*:

```bash
uvicorn slow_order:app --port 8000 --timeout-lame-duck 3 > log.txt 2>&1 & PID=$!
sleep 2
kill -TERM $PID
sleep 0.5
curl -s http://127.0.0.1:8000/ -o answer.txt -w 'new guest: %{http_code}\n'
```

```text
new guest: 200
```

```bash hidden
sleep 3
```

If your server does not have such an option, use a `preStop` hook in Kubernetes with `sleep 5`. It does the same: first wait, then signal.

`--timeout-graceful-shutdown 20` is the other limit: after 20 seconds, even the last guest is disconnected. It must be **shorter** than the patience of the system above: Kubernetes waits 30 seconds, Docker 10. After that, there is `SIGKILL`, which nobody can hear.

```bars
title The time of a stop, in Kubernetes (30 seconds)
lame duck | 17 | 5 s: still accept new guests | orange
finish | 67 | up to 20 s: finish the old requests | blue
reserve | 16 | 5 s for lifespan and surprises | green
```

### Pressing "Order" twice

The guest does not know whether their order has arrived. So they press again. `GET` may be repeated as often as you like, since it changes nothing. A `POST` creates a second lunch.

The solution is an **idempotency key**: the app thinks up a random number per order, and sends it with each attempt. The service remembers it:

1. Key unknown: create the order, and store it **together with the key**, in the same transaction.
2. Key known, same content: return the **old** order. Nothing new is created.
3. Key known, other content: error 409, a "conflict". Something is wrong with the sender.

Two questions remain. **For how long?** Longer than any sender tries again, so usually between a day and a week. After that, a job at night deletes the old keys. **And if the second attempt comes while the first is still running?** Then the key is known, but there is no result yet. Either let the second one wait for the first, or answer 409 with `Retry-After`. Never start the work a second time.

You will build this in the lab. In the Go course, there is [the same with a database](/programming/go/30-http-servers/#worked-example-buy-pressed-twice).

### Something around everything: middleware

What should happen at **every** request does not belong in every function. A *middleware* lies around all of them like the shell around a nut:

```scene
title Through the shell, twice
g phone 0,0.8 "Guest" "GET /orders"
m shield 40,0.8 "Middleware" "clock, number"
f gear 80,0.8 "Your function" "returns orders"
l list 40,2 "Log" "one line"
step The request reaches the middleware first. It notes the time and the number. | g>m "request" blue | hi m
step call_next hands the request on to the inside. | m>f "call_next" blue | hi f
step The answer comes back through the same shell. | f>m "answer" green | hi m
step Now the middleware knows how long it took. It writes a line, adds a header, and lets the answer out. | m>g "answer + number" green ; m>l "200, quick" orange | hi g,l
```

The example uses `TestClient`, which calls your application directly, without a port. For this, install `httpx2` (`pip install httpx2`). The next section says more about it.

```python title="middle.py"
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

app = FastAPI()


@app.middleware("http")
async def observe(request: Request, call_next):
    number = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:8]
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = number
        return response
    finally:
        print(f"id={number} {request.method} {request.url.path} {status}",
              "quick" if time.perf_counter() - start < 0.5 else "slow")


@app.get("/")
def home():
    return "hello"


@app.get("/broken")
def broken():
    return 1 / 0


with TestClient(app, raise_server_exceptions=False) as client:
    client.get("/", headers={"X-Request-ID": "abc123"})
    client.get("/nothing", headers={"X-Request-ID": "def456"})
    client.get("/broken", headers={"X-Request-ID": "777"})
```

```text
id=abc123 GET / 200 quick
id=def456 GET /nothing 404 quick
id=777 GET /broken 500 quick
```

1. `@app.middleware("http")` registers the function. Like a [decorator](/programming/python/15-decorators/), it stands around something else, here around all your functions together.
2. `await call_next(request)` is the whole rest of the service. What stands above it happens on the way in, and what stands below it on the way out.
3. **Why `try` and `finally`?** If your function raises an exception that nobody has expected, `call_next` raises it, too. Without the `finally`, exactly these requests would be missing in the log. The answer 500 itself is made further outside, so it carries no `X-Request-ID`. (`raise_server_exceptions=False` tells `TestClient` to behave like a real server here, and to answer with 500.)
4. If you have several, **the one that was added last lies on the outside**. It sees the request first, and the answer last.

The **request ID** connects the log lines of several services: the first one makes it up, all others pass it on. If a guest reports an error with this number, you find all of its lines within seconds.

### Test without a network

`TestClient` is used like the clients that you know from the page about [HTTP](/programming/python/25-http-and-apis/). Inside, it uses `httpx2`, the successor of `httpx`:

```python title="test_orders.py"
import pytest
from fastapi.testclient import TestClient

import orders


@pytest.fixture
def client():
    orders.orders.clear()
    with TestClient(orders.app) as client:
        yield client


def test_an_order_can_be_read_again(client):
    created = client.post("/orders", json={"table": 4, "item": "cake"})
    assert created.status_code == 201
    assert client.get(f"/orders/{created.json()['id']}").json() == created.json()


@pytest.mark.parametrize("body", [{}, {"table": 0, "item": "cake"}, {"table": 4, "item": ""}])
def test_nonsense_is_refused(client, body):
    assert client.post("/orders", json=body).status_code == 422
    assert client.get("/orders").json() == []
```

```bash
pytest -q test_orders.py 2>&1 | sed 's/ in .*s$//' | grep passed
```

```text
4 passed
```

The `with` is important: only then does `lifespan` run. What you replace for the test, you write into `app.dependency_overrides[get_pool] = lambda: FakePool()`.

```fact
Your service greets strangers after a few minutes.
A new server with a public address gets its first requests within minutes, long before anyone knows its name. Programs go through the whole internet, and ask for `/.env`, `/wp-login.php` and `/.git/config`. This is not an attack on you. It is the rain. But it falls into every open window.
```

## Worked example

**Problem:** since Monday, the order service "hangs sometimes for some seconds". The CPU is at 5 percent. Kubernetes restarts it about ten times a day, with the reason `Liveness probe failed`.

**1. Read the numbers.** 5 percent CPU: it does not calculate, it waits. And if the *liveness* probe hangs, then the **event loop** is waiting. So somewhere, there is something blocking in an `async def`.

**2. What has changed on Monday?** `git log --since` shows: "Send receipt by mail".

```python title="receipt.py"
import time

from fastapi import FastAPI

app = FastAPI()


def send_mail(address):
    time.sleep(1.5)


@app.get("/health/live")
async def live():
    return "ok"


@app.post("/receipts/{address}")
async def receipt(address: str):
    send_mail(address)
    return "sent"
```

**3. Prove it, before you repair it.** A receipt, and the health check at the same time:

```python title="prove.py"
import sys
import threading
import time

import httpx

U = "http://127.0.0.1:8000"
guest = threading.Thread(target=lambda: httpx.post(U + "/receipts/ana", timeout=9))
guest.start()
time.sleep(0.2)
start = time.perf_counter()
httpx.get(U + "/health/live", timeout=9)
print(sys.argv[1], f"live answered after {time.perf_counter() - start:.1f} s")
guest.join()
```

```bash
uvicorn receipt:app --port 8000 --log-level error & sleep 2
python3 prove.py "before:"
kill %1; sleep 1
sed -i 's/^async def receipt/def receipt/' receipt.py
uvicorn receipt:app --port 8000 --log-level error & sleep 2
python3 prove.py "after: "
kill %1
```

```text title="Example run"
before: live answered after 1.4 s
after:  live answered after 0.0 s
```

**4. Repaired, by deleting one word.** But think further: the mail server may need 30 seconds one day. Then 40 guests occupy all 40 threads, and the service stands still again. A mail does not belong in a request at all, but in a [job queue](/programming/python/42-job-queue/): accept, write down, answer, send later.

**5. Never again.** Uvicorn itself does not warn. But with `PYTHONASYNCIODEBUG=1`, asyncio reports everything that holds the loop for longer than 0.1 seconds. Switch this on in the test environment.

## Demo lab

Files are in
[`labs/programming/python/36-web-services`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/36-web-services).

Write `service.py`, the order service of the Blue Cup. The variable is called `app`. The memory is enough for storing here, since the check uses one worker.

1. `GET /health/live` always answers `{"status": "ok"}`.
2. `GET /health/ready` answers the same if `app.state.ready` is `True`, else with status 503. At the start, `lifespan` sets it to `True`, and at the end to `False`.
3. `POST /orders` with `table` (1 to 40), `item` (1 to 50 characters) and `amount` (1 to 20, without it: 1) creates an order. Status 201, the answer contains the three fields and the `id`, beginning with 1. Everything wrong: 422.
4. If the header `Idempotency-Key` is sent: at the second time with the same content, the **old** order comes, with status 200. With other content: status 409.
5. `GET /orders/{number}` returns an order, or 404. `GET /orders?table=4&limit=10` returns a list. `limit` is 1 to 100, without it: 20.
6. Each answer of your functions, also 404 and 422, carries `X-Request-ID`: the one from the request, or else a new one.
7. `GET /report` calls the function `make_report()` from your file, which does `time.sleep(1)` and returns `{"orders": how many}`. Ten of them at the same time must take less than 3 seconds, and `/health/live` must answer at once meanwhile.
8. A `SIGTERM` during a report: the report still arrives.

`python3 check.py ~/python/service.py`, in an environment with `fastapi`, `uvicorn` and `httpx2`. Expected: `9 of 9 correct`.

Hint for 4: a function can have a parameter `response: Response`, and set `response.status_code = 200` with it.

<details>
<summary>Solution</summary>

```python title="service.py" norun
"""The order service of the Blue Cup."""

import threading
import time
import uuid
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field


class NewOrder(BaseModel):
    table: int = Field(ge=1, le=40)
    item: str = Field(min_length=1, max_length=50)
    amount: int = Field(default=1, ge=1, le=20)


class Order(NewOrder):
    id: int


orders = {}
seen = {}
lock = threading.Lock()


@asynccontextmanager
async def lifespan(app):
    app.state.ready = True
    yield
    app.state.ready = False


app = FastAPI(title="Orders of the Blue Cup", lifespan=lifespan)


@app.middleware("http")
async def request_id(request: Request, call_next):
    number = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    response = await call_next(request)
    response.headers["X-Request-ID"] = number
    return response


@app.get("/health/live")
async def live():
    return {"status": "ok"}


@app.get("/health/ready")
async def ready():
    if not app.state.ready:
        raise HTTPException(503, "not ready")
    return {"status": "ok"}


@app.post("/orders", status_code=201)
def create(
    new: NewOrder,
    response: Response,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> Order:
    with lock:
        if idempotency_key in seen:
            old_request, order = seen[idempotency_key]
            if old_request != new:
                raise HTTPException(409, "this key was used for another order")
            response.status_code = 200
            return order
        order = Order(id=len(orders) + 1, **new.model_dump())
        orders[order.id] = order
        if idempotency_key is not None:
            seen[idempotency_key] = (new, order)
        return order


@app.get("/orders/{number}")
def read(number: int) -> Order:
    if number not in orders:
        raise HTTPException(404, f"there is no order {number}")
    return orders[number]


@app.get("/orders")
def find(table: int | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 20) -> list[Order]:
    found = [order for order in list(orders.values()) if table is None or order.table == table]
    return found[:limit]


def make_report():
    time.sleep(1)
    return {"orders": len(orders)}


@app.get("/report")
def report():
    return make_report()
```

**Why the lock?** `def` functions run in several threads. Without the lock, two requests with the same key could both see "unknown", and create two orders. This is the race from [Threads and the GIL](/programming/python/28-threads/). With a database, a `UNIQUE` rule on the key does the same job, even across several workers.

`report` is a `def`, since `make_report` blocks. That is all that point 7 asks for.

</details>

## Exercises

**Recall**

1. What is the difference between FastAPI, Uvicorn and ASGI?
2. Where does FastAPI take each argument from in `def f(number: int, order: NewOrder, limit: int = 10)` with the path `/x/{number}`?
3. What happens after `SIGTERM`, step by step?

**Apply**

4. Add `DELETE /orders/{number}` to `orders.py`: status 204 without content, or 404. Careful: after the first deletion, `len(orders) + 1` is no longer a free number. Why, and what do you take instead?
5. Write a dependency `api_key` that reads the header `X-API-Key`, and answers with 401 if it is not `beans`. Use `secrets.compare_digest(a, b)` for comparing two `bytes`. It takes equally long for every wrong key, and why this matters is explained on the page about [security](/programming/python/39-security/).
6. Test it with `TestClient`, once with and once without the key.

**Troubleshoot**

7. A colleague: "Sometimes an order that I have just created is not found. If I reload, it is there." In the test, it never happens. What do you ask first?
8. At each deployment, there are about twenty errors `connection refused`. The program handles `SIGTERM` correctly. What is missing?
9. Under load, all answers take exactly one second longer for each 40 guests. What are you looking at?

**Design**

10. A report takes four minutes. The colleague wants to raise all timeouts to five minutes. What do you suggest?
11. `/health/ready` should check the database, the payment service and the mail server. Which of them do you leave in?
12. The service runs in Kubernetes with 4 cores per container and `--workers 4`. Give reasons for one worker per container.

<details>
<summary>Solutions</summary>

1. ASGI is the agreement, Uvicorn the server that speaks HTTP and keeps to it, FastAPI the framework that your functions are registered with.
2. `number` from the path, `order` from the body, `limit` from the query.
3. Uvicorn accepts no new connections (with *lame duck*, somewhat later), finishes the running requests, at most until `--timeout-graceful-shutdown`, then runs the part after `yield`, and ends itself.
4. and 5. and 6.

   ```python title="more_orders.py"
   import secrets
   from typing import Annotated

   from fastapi import Depends, FastAPI, Header, HTTPException
   from fastapi.testclient import TestClient


   def api_key(x_api_key: Annotated[str, Header()] = ""):
       if not secrets.compare_digest(x_api_key.encode(), b"beans"):
           raise HTTPException(401, "wrong key")


   app = FastAPI()
   orders = {1: "coffee"}


   @app.delete("/orders/{number}", status_code=204, dependencies=[Depends(api_key)])
   def delete(number: int):
       if orders.pop(number, None) is None:
           raise HTTPException(404, "there is no such order")


   client = TestClient(app)
   print(client.delete("/orders/1").status_code)
   key = {"X-API-Key": "beans"}
   print(client.delete("/orders/1", headers=key).status_code)
   print(client.delete("/orders/1", headers=key).status_code)
   ```

   ```text
   401
   204
   404
   ```

   With `dependencies=[...]` in the decorator, the check runs, but its result is not handed over. That is right here, since nobody needs it.

   About the numbers: with the orders 1 and 2, delete 1, and `len(orders) + 1` gives 2 again. The new order would replace the old one. Take a counter that only goes up: `numbers = itertools.count(1)`, and `next(numbers)` for each order. A database has this built in.

7. "How many workers or containers are running, and where are the orders stored?" Probably in the memory of one worker.
8. The time between the signal and the moment at which the load balancer knows it. `--timeout-lame-duck 5`, or `preStop` with `sleep 5`.
9. At the thread pool with 40 places. Each call takes a second. Shorten it, make it really asynchronous, or raise the limit of threads if the database can stand it.
10. A job: `POST /reports` answers at once with 202 and a number. The guest asks `GET /reports/7` for the state. Each long connection would otherwise break at some proxy, and at each deployment.
11. At most the database, if really nothing works without it. If payment is missing, guests can still read the menu. Without the mail server, one sends later. Whoever makes everything a condition falls over with the weakest of them.
12. Kubernetes sees and limits the container, not the process. If one of four workers leaks memory, all four die. With one per container, it is easier to scale, measure and restart. Then request one core, not four.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`, the service for vouchers. Start it with `uvicorn broken:app`:

```python title="broken.py" norun
import time

from fastapi import FastAPI

app = FastAPI()
vouchers = {"SUMMER": 1, "WELCOME": 100}


def ask_bank():
    time.sleep(0.3)


@app.get("/health/live")
async def live():
    return "ok"


@app.post("/redeem/{code}")
async def redeem(code: str):
    if vouchers.get(code, 0) > 0:
        ask_bank()
        vouchers[code] -= 1
        return {"ok": True}
    return {"ok": False}
```

**What Lena reports:** "When twenty guests redeem at the same time, everything is frozen for six seconds, health check included. Sam has simply deleted the `async` in front of `redeem`. Now it is fast, but the voucher `SUMMER`, which exists exactly **once**, was redeemed by several guests."

With `python3 try_it.py` from the lab directory, you see both. It starts the service by itself, and sends 20 guests with `WELCOME`, then 20 with `SUMMER`. Expected at the end:

```text title="Example run"
20 guests: under 2 seconds
health check: quick
SUMMER redeemed: 1
```

Why was the first version right, but slow? And how do you get both?

<details>
<summary>Solution</summary>

In the first version, the blocking call held the event loop. As a side effect, only one guest at a time was in the function. So the race could never happen. The slowness **covered up** the second mistake.

With `def`, 20 threads run at the same time. Between "is there still one?" and "take one away", there are 0.3 seconds. All of them see the 1.

First take it away, under a lock, then ask the bank. If the bank says no, give it back:

```python title="fixed.py" norun
lock = threading.Lock()


@app.post("/redeem/{code}")
def redeem(code: str):
    with lock:
        if vouchers.get(code, 0) <= 0:
            return {"ok": False}
        vouchers[code] -= 1
    try:
        ask_bank()
    except Exception:
        with lock:
            vouchers[code] += 1
        raise
    return {"ok": True}
```

The lock is **not** held while asking the bank. Otherwise everything would be slow again.

And with several workers? Then the lock no longer helps, since each process has its own. There, the database does it in one single step: `UPDATE vouchers SET left = left - 1 WHERE code = %s AND left > 0`. Whoever changes one row has won.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A function calls `requests.get(...)`, which blocks. How do you write it in FastAPI?
+ `def`
- `async def`
- It makes no difference
! `def` runs in the thread pool. In `async def`, it would block the whole event loop.

? A request has `amount=many`, but the function says `amount: int`. What happens?
- The function gets the text "many"
- The service crashes
+ FastAPI answers with 422, and the function is not called
! The types are checked before.

? Type the signal with which Kubernetes and Docker ask a process to stop.
= SIGTERM
= TERM
! If it does not go, `SIGKILL` follows, and nobody can catch that.

? With `--workers 4`, a global counter shows different numbers. Why?
- The threads disturb each other
+ Each worker is a process with its own memory
- The load balancer counts wrongly
! What must be common belongs in the database.

? The database has a short break. What should `/health/live` answer?
+ "ok"
- An error, so that the container is restarted
- It should wait for the database
! A restart does not repair the database. That is a case for `/health/ready`.

? What does `--timeout-lame-duck 5` do?
- It answers more slowly for 5 seconds
- It stops the service after 5 seconds without requests
+ It keeps accepting new connections for 5 seconds after the signal
! This covers the time until the load balancer knows that this instance is leaving.

? A guest sends the same order twice with the same idempotency key. What does the service answer?
- An error 500
+ The order that already exists
- A second order
! The key says: this is the same wish, not a new one.

? What is the advantage of `-> Order` at the function?
+ Fields that do not belong in the answer are removed
- The function becomes faster
- The order is stored
! So no internal field slips out by accident.

? How do you test an endpoint without starting a server?
- That is not possible
+ With `TestClient(app)`
- With `uvicorn --test`
! It calls the application directly. With `with`, `lifespan` runs, too.

? How many workers per container are usual in Kubernetes?
+ One
- One per guest
- Always four
! More containers instead of more processes: each one can be seen, limited and restarted.
```

## Common mistakes

- **`async def` out of habit.** The default for normal Python code is `def`.
- **State in global variables,** which works in the test with one worker.
- **Starting as `sh -c "uvicorn ..."`.** Then the shell gets the signal, not Uvicorn. More about this in [Containers](/programming/python/38-containers/).
- **`--reload` in production.** It watches files, and is only meant for development.
- **`--host 0.0.0.0` on your laptop.** Then everybody in the café's Wi-Fi can use your service. In the container, however, you need it.

## In production

- **There is something in front:** nginx, Traefik or the load balancer of the cloud. It does TLS, limits the size of bodies, and stands up to slow clients. Uvicorn does not limit the size of a body itself.
- **The address of the guest** is then in `X-Forwarded-For`. Uvicorn believes this header only from `127.0.0.1`. Set `--forwarded-allow-ips` to the address of your proxy, never to `*` if the service can be reached directly.
- **Protect yourself from too much:** `--limit-concurrency 200` answers with 503 instead of slowly suffocating. A quick no is better than a yes that never comes.
- **Metrics:** requests per second, errors, and time (as p50, p95, p99) per path. More about this in stage 8.
- **Timeouts for everything that you call yourself.** A service without them becomes as slow as the slowest of its neighbours.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/30-http-servers/) | The server is in the standard library. Each request has its own goroutine, so blocking is allowed everywhere. The clean stop is `server.Shutdown(ctx)`, but you catch the signal yourself |
| [Rust](/programming/rust/) | `axum` on Tokio. Types check the input, as here, but already when compiling. Blocking in `async` is the same mistake |
| [Java](/programming/deploying/05-java-applications/) | Spring Boot: one thread per request, or virtual threads. `server.shutdown=graceful` |
| [Node.js](/programming/deploying/10-nodejs-production/) | A single event loop, with no thread pool for your functions. Whoever calculates blocks everybody |

## Oral questions

1. *What happens between the click and your function?* Strong answer: proxy, Uvicorn, ASGI, middleware, path, types, 422 or call. ([The types are the doorman](#the-types-are-the-doorman))
2. *When `def`, when `async def`?* Strong answer: event loop, thread pool with 40, what blocking does to the health check. ([`def` or `async def`?](#def-or-async-def))
3. *How do you deploy without an error for a guest?* Strong answer: ready, lame duck, finish, the order of the timeouts, idempotency as the second safety net. ([The clean stop](#the-clean-stop))
4. *What belongs in liveness, what in readiness?* Strong answer: consequence of each one, no foreign systems in live, restart storms. ([Alive, and ready](#alive-and-ready))
5. *Your service should cope with ten times as many guests. What do you do?* Strong answer: measure, state out, more containers, pool sizes of the database, caches, queues, limits. ([Workers](#workers-several-processes))

## Cheat sheet

| Task | How |
| --- | --- |
| Start for development | `uvicorn main:app --reload` |
| Start in production | `uvicorn main:app --host 0.0.0.0 --port 8000 --timeout-lame-duck 5 --timeout-graceful-shutdown 20` |
| Limits for a value | `Annotated[int, Query(ge=1, le=100)]`, `Field(max_length=50)` |
| Read a header | `x_token: Annotated[str \| None, Header()] = None` |
| Error | `raise HTTPException(404, "text")` |
| Once at the start and end | `FastAPI(lifespan=...)` |
| Have something brought | `pool=Depends(get_pool)` |
| Around everything | `@app.middleware("http")` |
| Test | `with TestClient(app) as client:` |
| Replace in the test | `app.dependency_overrides[get_pool] = ...` |
| Find what blocks | `PYTHONASYNCIODEBUG=1` |

## Primary sources

- [FastAPI](https://fastapi.tiangolo.com/), with a chapter about [`async`](https://fastapi.tiangolo.com/async/)
- [Settings of Uvicorn](https://www.uvicorn.org/settings/)
- [The ASGI specification](https://asgi.readthedocs.io/en/latest/specs/main.html)
- [HTTP semantics, RFC 9110](https://www.rfc-editor.org/rfc/rfc9110)

```next
Your service checks its guests, does not freeze, and leaves like a polite waiter: the last table is served first.
Now the station branch would like to use your order module, too. Sam sends the folder by mail. One week later, there are three versions of it, and nobody knows which one is the right one. How does code travel properly?
/programming/python/37-packaging/ | Packaging
```
