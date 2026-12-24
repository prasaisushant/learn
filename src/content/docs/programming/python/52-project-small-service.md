---
title: "Project: small service"
description: Vouchers are money. An API that never pays twice, survives being killed, tells how it is doing, and goes all the way into a container and a pipeline.
sidebar:
  label: "Project: small service"
  order: 52
---

*Tested with Python 3.14.6, FastAPI 0.168, uvicorn, prometheus-client 0.27 and Docker on Linux. Time: about four evenings.*

```story
The vouchers are kept in a school notebook next to the till. On page 31 it says: "77: 50 euros. -12. -8,50. ask Sam?"
On Saturday, a guest pays with voucher 77 at the station. At the same moment, their sister pays with a photo of it at the harbour. There, the notebook is a copy from Thursday.
"It is only 30 euros," says Sam.
"It is 30 euros every Saturday," says Lena, and opens a new file.
"What must it be able to do?" asks Mira.
"Three things. Issue, look up, redeem." Lena thinks for a moment. "And above all, one thing it must *not* do."
```

```guess
? The till sends "redeem 12 euros". The answer gets lost on the way, so the till sends it again. What must the service do?
- Redeem 12 euros again, since a new request has come
- Return an error, since it is already done
+ Recognise the request, book nothing, and give the same answer as the first time
! The till cannot tell whether the first one arrived. Only the service can. For this, each redemption needs a number that the till has thought up.
```

## What you build

```mermaid
flowchart LR
  T1["till, station"] --> A
  T2["till, harbour"] --> A["app.py<br/>HTTP, keys, limits"]
  P["Prometheus"] -->|"/metrics"| A
  A --> S["store.py<br/>rules about money"]
  S --> D["SQLite<br/>on a volume"]
```

Six endpoints, three of them about money, in about 300 lines. What makes the difference is everything around them: what happens with two at the same time, when it is killed, when somebody tries out codes, and how a new version gets in.

```cards
server | From lesson 36 | FastAPI, checking input, health
db | From lesson 27 | Transactions, rules in the table
chart | From lesson 47 | Metrics with sensible labels
box | From lesson 37 to 39 | Image, pipeline, secrets
```

:::tip[How to work]
Begin with `store.py`, and test it, before you write a line of HTTP. Whoever starts with the web service ends up with the rules about money spread over all the endpoints.
:::

## Prerequisites

- [Web services](/programming/python/36-web-services/), [Databases](/programming/python/27-databases/), [Containers](/programming/python/38-containers/)
- [Security](/programming/python/39-security/), [Observing the whole](/programming/python/47-observing/)
- An environment with `fastapi`, `uvicorn`, `prometheus-client`, `pytest`, `httpx2`

Make the package first. All commands on this page run in `~/python`, the directory above it:

```bash norun
cd ~/python
mkdir -p vouchers tests
touch vouchers/__init__.py
```

## Step 1: the rules about money

**The task:** a class `Store` with `issue`, `find` and `redeem`. It knows nothing about HTTP.

Think about the table first. The obvious one has a column `balance`, which is changed at each redemption. Then the notebook knows *that* 8.50 is missing, but not since when, or why. So better: **write down each movement, and never change anything.** The balance is the sum.

```python title="vouchers/store.py"
"""The rules about money. Nothing in here knows about HTTP."""

import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import dataclass

LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

MIGRATIONS = [
    """CREATE TABLE vouchers (
        code TEXT PRIMARY KEY,
        issued_at REAL NOT NULL
    ) STRICT""",
    """CREATE TABLE bookings (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL REFERENCES vouchers (code),
        key TEXT NOT NULL UNIQUE,
        cents INTEGER NOT NULL CHECK (cents <> 0),
        till TEXT NOT NULL,
        booked_at REAL NOT NULL
    ) STRICT""",
    "CREATE INDEX bookings_of_code ON bookings (code)",
]


class Unknown(Exception):
    """There is no such voucher."""


class NotEnough(Exception):
    def __init__(self, balance):
        super().__init__(f"only {balance} cents are left")
        self.balance = balance


class KeyReused(Exception):
    """The same key was used for a different request."""


@dataclass(frozen=True)
class Booking:
    id: int
    code: str
    cents: int
    balance: int
    repeated: bool = False


class Store:
    def __init__(self, path):
        self.path = path

    @contextmanager
    def transaction(self):
        """A connection of our own. BEGIN IMMEDIATE lets only one writer in at a time."""
        with closing(sqlite3.connect(self.path, timeout=5, isolation_level=None)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("PRAGMA synchronous = FULL")
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")

    def prepare(self):
        """Create or update the tables. May be called at each start."""
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA journal_mode = WAL")
        with self.transaction() as db:
            done = db.execute("PRAGMA user_version").fetchone()[0]
            for number, sql in enumerate(MIGRATIONS[done:], done + 1):
                db.execute(sql)
                db.execute(f"PRAGMA user_version = {number}")

    def check(self):
        """Raise an error if the database cannot be used."""
        with closing(sqlite3.connect(self.path, timeout=1)) as db:
            db.execute("SELECT count(*) FROM vouchers").fetchone()

    @staticmethod
    def _balance(db, code):
        balance, known = db.execute(
            "SELECT (SELECT coalesce(sum(cents), 0) FROM bookings WHERE code = :code), "
            "EXISTS (SELECT 1 FROM vouchers WHERE code = :code)", {"code": code}
        ).fetchone()
        if not known:
            raise Unknown(code)
        return balance

    def _book(self, db, code, key, cents, till):
        old = db.execute("SELECT id, code, cents, till FROM bookings WHERE key = ?", (key,)).fetchone()
        if old:
            id, *before = old
            if before != [code, cents, till]:
                raise KeyReused(key)
            after = db.execute("SELECT sum(cents) FROM bookings WHERE code = ? AND id <= ?", (code, id)).fetchone()[0]
            return Booking(id, code, cents, after, repeated=True)
        balance = self._balance(db, code)
        if balance + cents < 0:
            raise NotEnough(balance)
        id = db.execute(
            "INSERT INTO bookings (code, key, cents, till, booked_at) VALUES (?, ?, ?, ?, ?)", (code, key, cents, till, time.time())
        ).lastrowid
        return Booking(id, code, cents, balance + cents)

    def issue(self, key, cents, till):
        """Create a voucher. The same key returns the same voucher."""
        with self.transaction() as db:
            old = db.execute("SELECT code FROM bookings WHERE key = ?", (key,)).fetchone()
            code = old[0] if old else "-".join("".join(secrets.choice(LETTERS) for _ in range(4)) for _ in range(3))
            if not old:
                db.execute("INSERT INTO vouchers VALUES (?, ?)", (code, time.time()))
            return self._book(db, code, key, cents, till)

    def redeem(self, code, key, cents, till):
        with self.transaction() as db:
            return self._book(db, code, key, -cents, till)

    def balance(self, code):
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            return self._balance(db, code)
```

Go through the decisions:

- **`STRICT`** makes SQLite reject a text such as `'abc'` in an `INTEGER` column. Without it, it is accepted silently. (A text that looks like a number, `'12'`, becomes the number 12 in both cases.)
- **`cents INTEGER`:** never a floating point number for money.
- **`key ... UNIQUE`:** the database itself guarantees that no request is booked twice. Even if the code above it has a mistake.
- **`BEGIN IMMEDIATE`:** checking the balance and booking belong together. With a plain `BEGIN`, two tills could both read "30 euros" first, and both book.
- **`synchronous = FULL`:** `COMMIT` only returns when the data is really on the disk. It is slower, and the reason why you may say "booked" afterwards.
- **A code such as `K7QM-X2PD-9HTR`** is random, and comes from [`secrets`](/programming/python/39-security/). There is no `0`, `O`, `1`, `I`, `L`, since somebody will read it out on the telephone. With 31 letters and 12 places, there are about 8 × 10¹⁷ of them.

A repeated request gets the balance **of that time** (`id <= ?`), so exactly the same answer as at first.

Try to break it. 40 tills at the same moment, one voucher with 100 euros, 7 euros each:

```python title="try_store.py"
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from vouchers.store import NotEnough, Store

store = Store(tempfile.mkdtemp() + "/vouchers.db")
store.prepare()
code = store.issue("first", 10_000, "office").code


def till(number):
    try:
        store.redeem(code, f"till-{number}", 700, "station")
        return "booked"
    except NotEnough:
        return "refused"


with ThreadPoolExecutor(40) as pool:
    print(Counter(pool.map(till, range(40))))
print("left:", store.balance(code), "cents")
print("again:", store.redeem(code, "till-0", 700, "station").repeated if till(0) == "booked" else "was refused at first")
```

```text title="Example run"
Counter({'refused': 26, 'booked': 14})
left: 200 cents
again: True
```

14 × 7 = 98. Two euros are left, whatever the order. Now change `BEGIN IMMEDIATE` to `BEGIN`, and run it a few times. (SQLite notices the conflict, and raises "database is locked". Other databases simply book.)

## Step 2: HTTP around it

**The task:** translate between HTTP and the store. The errors of the store become status codes. Whoever has no key does not get in.

| Request | Answer |
| --- | --- |
| `POST /vouchers` with `{"cents": 5000}` | 201, code and balance |
| `GET /vouchers/{code}` | 200, balance |
| `POST /vouchers/{code}/redemptions` with `{"cents": 1200}` | 201, 404 unknown, 409 not enough |
| Without the header `Idempotency-Key`, or wrong amounts | 422 |
| The same key, the same content | 200, the same answer as at first |
| The same key, other content | 409 |
| Without a valid `Authorization: Bearer ...` | 401 |

```python title="vouchers/app.py"
"""HTTP around the store."""

import hashlib
import hmac
import logging
import os
import sqlite3
import time
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest
from pydantic import BaseModel, ConfigDict, Field

from .store import KeyReused, NotEnough, Store, Unknown

log = logging.getLogger("vouchers")


def read_keys(text):
    """Turn 'station:SHA256,harbour:SHA256' into a dictionary."""
    pairs = [part.strip().partition(":") for part in text.split(",") if part.strip()]
    if not pairs or any(not name or len(digest) != 64 for name, _, digest in pairs):
        raise RuntimeError("VOUCHERS_KEYS must look like name:sha256,name:sha256")
    return {name: digest for name, _, digest in pairs}


class Amount(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    cents: int = Field(ge=1, le=50_000)


class Answer(BaseModel):
    code: str
    cents: int
    balance: int


class Balance(BaseModel):
    code: str
    balance: int


def create_app(path=None, keys=None):
    registry = CollectorRegistry()
    requests = Counter("vouchers_requests", "Requests", ["method", "route", "status"], registry=registry)
    duration = Histogram("vouchers_request_seconds", "Duration", ["route"], buckets=[0.005, 0.02, 0.1, 0.5, 2], registry=registry)
    redeemed = Counter("vouchers_redeemed_cents", "Money that was redeemed", ["till"], registry=registry)

    @asynccontextmanager
    async def lifespan(app):
        app.state.keys = read_keys(keys or os.environ["VOUCHERS_KEYS"])
        app.state.store = Store(path or os.environ["VOUCHERS_DB"])
        app.state.store.prepare()
        yield

    app = FastAPI(title="Vouchers of the Blue Cup", lifespan=lifespan)

    def till(request: Request, authorization: Annotated[str, Header()] = "") -> str:
        """Return the name of the till, or refuse."""
        digest = hashlib.sha256(authorization.removeprefix("Bearer ").encode()).hexdigest()
        found = [name for name, known in request.app.state.keys.items() if hmac.compare_digest(digest, known)]
        if not found:
            raise HTTPException(401, "a valid key is needed", {"WWW-Authenticate": "Bearer"})
        return found[0]

    def store(request: Request) -> Store:
        return request.app.state.store

    Till = Annotated[str, Depends(till)]
    TheStore = Annotated[Store, Depends(store)]
    Key = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=100)]

    @app.middleware("http")
    async def observe(request: Request, call_next):
        start, status = time.perf_counter(), 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            route = getattr(request.scope.get("route"), "path", "unknown")
            method = request.method if request.method in {"GET", "POST"} else "other"
            requests.labels(method, route, status).inc()
            duration.labels(route).observe(time.perf_counter() - start)

    @app.exception_handler(Unknown)
    async def unknown(request, error):
        return JSONResponse({"detail": "there is no such voucher"}, 404)

    @app.exception_handler(NotEnough)
    async def not_enough(request, error):
        return JSONResponse({"detail": str(error), "balance": error.balance}, 409)

    @app.exception_handler(KeyReused)
    async def key_reused(request, error):
        return JSONResponse({"detail": "this Idempotency-Key was used for something else"}, 409)

    @app.exception_handler(sqlite3.OperationalError)
    async def database(request, error):
        log.error("database: %s", error)
        return JSONResponse({"detail": "please try again"}, 503, {"Retry-After": "1"})

    def answer(booking, response):
        if booking.repeated:
            response.status_code = 200
        return Answer(code=booking.code, cents=abs(booking.cents), balance=booking.balance)

    @app.post("/vouchers", status_code=201)
    def issue(amount: Amount, key: Key, till: Till, store: TheStore, response: Response) -> Answer:
        return answer(store.issue(f"{till}/{key}", amount.cents, till), response)

    @app.get("/vouchers/{code}")
    def look_up(code: str, till: Till, store: TheStore) -> Balance:
        return Balance(code=code, balance=store.balance(code))

    @app.post("/vouchers/{code}/redemptions", status_code=201)
    def redeem(code: str, amount: Amount, key: Key, till: Till, store: TheStore, response: Response) -> Answer:
        booking = store.redeem(code, f"{till}/{key}", amount.cents, till)
        if not booking.repeated:
            redeemed.labels(till).inc(amount.cents)
        return answer(booking, response)

    @app.get("/health/live")
    async def live():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready(store: TheStore):
        store.check()
        return {"status": "ok"}

    @app.get("/metrics")
    async def metrics():
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
```

What is worth a second look:

- **The keys are stored as SHA-256.** Whoever sees the settings of the service cannot pay with them. This is enough for long random keys. For *passwords* of people, it would not be ([lesson 39](/programming/python/39-security/)).
- **`compare_digest` for all of them,** and no early exit. So the time does not reveal anything.
- **`{till}/{key}`:** two tills may think up the same key without getting in each other's way.
- **`strict=True, extra="forbid"`:** `"1200"` as text and a misspelled `cent` are errors. With money, one does not guess.
- **`route` instead of the path** in the metrics. Otherwise, each voucher would be its own series of numbers, **and the codes would be readable in the monitoring.** For the same reason, only known methods are written down: a stranger may send any word as a method, `FOO1`, `FOO2`, and each would be a new series.
- **`@app.exception_handler(Unknown)`:** FastAPI calls this function whenever an endpoint raises `Unknown`, no matter how deep inside. So the endpoints need no `try`, and the store does not need to know what a status code is.
- **`create_app(...)`** is a function, so that each test gets its own app. `app` at the end is for uvicorn.
- **The endpoints with a database are `def`,** and so run in a thread. SQLite would block the event loop otherwise.

A code is as good as money. Look at the log: uvicorn writes the path, so also the code, into each line. Therefore, below, there is `--no-access-log`.

```bash
export VOUCHERS_DB=$PWD/vouchers.db
export VOUCHERS_KEYS="station:$(printf %s station-secret | sha256sum | cut -d' ' -f1)"
python3 -m uvicorn vouchers.app:app --port 18052 --no-access-log > /dev/null 2>&1 & sleep 2
api() { curl -s -w ' [%{http_code}]\n' -H 'Authorization: Bearer station-secret' -H 'Content-Type: application/json' "$@"; }
at=http://127.0.0.1:18052/vouchers
code=$(api $at -H 'Idempotency-Key: sale-0001' -d '{"cents": 5000}' | sed 's/.*"code":"\([^"]*\)".*/\1/')
{
api $at/$code/redemptions -H 'Idempotency-Key: pay-00001' -d '{"cents": 1200}'
api $at/$code/redemptions -H 'Idempotency-Key: pay-00001' -d '{"cents": 1200}'
api $at/$code/redemptions -H 'Idempotency-Key: pay-00002' -d '{"cents": 4000}'
api $at/$code
curl -s -w ' [%{http_code}]\n' $at/$code
curl -s http://127.0.0.1:18052/metrics | grep -v '^#' | grep 'requests_total\|redeemed_cents_total'
} | sed "s/$code/CODE/g"
kill $!; wait
```

```text
{"code":"CODE","cents":1200,"balance":3800} [201]
{"code":"CODE","cents":1200,"balance":3800} [200]
{"detail":"only 3800 cents are left","balance":3800} [409]
{"code":"CODE","balance":3800} [200]
{"detail":"a valid key is needed"} [401]
vouchers_requests_total{method="POST",route="/vouchers",status="201"} 1.0
vouchers_requests_total{method="POST",route="/vouchers/{code}/redemptions",status="201"} 1.0
vouchers_requests_total{method="POST",route="/vouchers/{code}/redemptions",status="200"} 1.0
vouchers_requests_total{method="POST",route="/vouchers/{code}/redemptions",status="409"} 1.0
vouchers_requests_total{method="GET",route="/vouchers/{code}",status="200"} 1.0
vouchers_requests_total{method="GET",route="/vouchers/{code}",status="401"} 1.0
vouchers_redeemed_cents_total{till="station"} 1200.0
```

The second line is the retry: 200 in place of 201, the same balance, and in the metric, only 1,200 cents have been counted.

## Step 3: tests

**The task:** each row of the table above becomes a test. Plus those that you would like to forget: two at the same time, and restart.

```python title="tests/test_app.py"
import hashlib
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from vouchers.app import create_app

KEYS = ",".join(f"{name}:{hashlib.sha256(f'{name}-key'.encode()).hexdigest()}" for name in ("station", "harbour"))


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "vouchers.db")


@pytest.fixture
def client(path):
    with TestClient(create_app(path, KEYS), headers={"Authorization": "Bearer station-key"}) as client:
        yield client


def issue(client, cents=5000, key="issue-001"):
    answer = client.post("/vouchers", json={"cents": cents}, headers={"Idempotency-Key": key})
    assert answer.status_code in (200, 201)
    return answer.json()["code"]


def redeem(client, code, cents, key, **headers):
    return client.post(f"/vouchers/{code}/redemptions", json={"cents": cents}, headers={"Idempotency-Key": key, **headers})


def test_issue_and_redeem(client):
    code = issue(client)
    answer = redeem(client, code, 1200, "pay-00001")
    assert (answer.status_code, answer.json()) == (201, {"code": code, "cents": 1200, "balance": 3800})
    assert client.get(f"/vouchers/{code}").json() == {"code": code, "balance": 3800}


def test_repeated_request_gets_the_old_answer(client):
    code = issue(client)
    assert issue(client) == code
    first = redeem(client, code, 1200, "pay-00001")
    redeem(client, code, 300, "pay-00002")
    again = redeem(client, code, 1200, "pay-00001")
    assert (again.status_code, again.json()) == (200, first.json())
    assert redeem(client, code, 1300, "pay-00001").status_code == 409
    assert client.get(f"/vouchers/{code}").json()["balance"] == 3500


def test_never_below_zero_with_many_at_once(client):
    code = issue(client, 1000)
    with ThreadPoolExecutor(20) as pool:
        codes = list(pool.map(lambda n: redeem(client, code, 300, f"pay-{n:05}").status_code, range(20)))
    assert sorted(codes) == [201] * 3 + [409] * 17
    assert client.get(f"/vouchers/{code}").json()["balance"] == 100


def test_survives_a_restart(client, path):
    code = issue(client)
    with TestClient(create_app(path, KEYS), headers={"Authorization": "Bearer harbour-key"}) as other:
        assert other.get(f"/vouchers/{code}").json()["balance"] == 5000


@pytest.mark.parametrize("body", [{}, {"cents": 0}, {"cents": -5}, {"cents": "12"}, {"cents": 1.5}, {"cents": 50_001}, {"cents": 1, "tip": 1}])
def test_wrong_amounts(client, body):
    assert client.post("/vouchers", json=body, headers={"Idempotency-Key": "issue-001"}).status_code == 422


def test_without_key_nobody_gets_in(client):
    code = issue(client)
    for value in ("", "Bearer ", "Bearer wrong", "station-key-2"):
        assert client.get(f"/vouchers/{code}", headers={"Authorization": value}).status_code == 401
    assert client.get("/health/live", headers={"Authorization": ""}).status_code == 200


def test_codes_are_not_in_the_metrics(client):
    code = issue(client)
    client.get(f"/vouchers/{code}")
    client.get("/nothing/here")
    text = client.get("/metrics").text
    assert 'route="/vouchers/{code}"' in text
    assert code not in text and "nothing" not in text
```

```bash
python3 -m pytest -q tests
```

```text title="Example run"
.............                                                            [100%]
13 passed in 0.78s
```

## Step 4: the image

**The task:** small, without root, with the data on a volume, and with a clean end at `docker stop`. All from [lesson 38](/programming/python/38-containers/).

```bash
cat > requirements.txt <<'END'
fastapi==0.168.4
uvicorn==0.58.0
prometheus-client==0.27.0
END
cat > Dockerfile <<'END'
FROM python:3.14-slim AS build
WORKDIR /app
RUN python -m venv .venv
COPY requirements.txt ./
RUN .venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app && install --directory --owner 10001 /data
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY vouchers vouchers
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 VOUCHERS_DB=/data/vouchers.db
USER 10001
VOLUME /data
EXPOSE 8000
CMD ["uvicorn", "vouchers.app:app", "--host", "0.0.0.0", "--no-access-log", "--timeout-graceful-shutdown", "10"]
END
printf '*\n!requirements.txt\n!vouchers/*.py\n' > .dockerignore
```

```bash
docker build -q -t cup-vouchers . > /dev/null
docker run -d --name cup-vouchers --read-only --tmpfs /tmp --cap-drop ALL -v cup-vouchers:/data -p 127.0.0.1:18053:8000 \
  -e VOUCHERS_KEYS="station:$(printf %s station-secret | sha256sum | cut -d' ' -f1)" cup-vouchers > /dev/null
sleep 3
curl -s http://127.0.0.1:18053/health/ready; echo
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:18053/vouchers/ABCD
time docker stop cup-vouchers
docker inspect cup-vouchers --format 'exit code {{.State.ExitCode}}'
docker rm cup-vouchers > /dev/null; docker volume rm cup-vouchers > /dev/null
```

```text title="Example run"
{"status":"ok"}
401
cup-vouchers

real	0m0.488s
user	0m0.023s
sys	0m0.011s
exit code 0
```

**One instance, not three.** SQLite is a file, and a file belongs to one machine. For this café, one is enough by far, and simple. If you need several, replace the inside of `Store` with PostgreSQL. In `app.py`, only one line changes, the handler for `sqlite3.OperationalError`: with `psycopg`, the error is called `psycopg.OperationalError`. The tests remain. That is the real benefit of the separation from step 1. In Kubernetes, this means `replicas: 1` and `strategy: Recreate`, so that the old and the new one never use the same volume at the same time.

And the backup? Not with `cp`, since a copy in the middle of a booking is broken: `sqlite3 vouchers.db ".backup copy.db"`. Your [checker](/programming/python/50-project-backup-checker/) knows what to do with it.

## Step 5: the pipeline

Every push to `main` and every pull request is tested. Only from `main` does an image come out, with a name that says exactly which state is in it:

```yaml title=".github/workflows/ci.yml"
name: ci
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.14"
          cache: pip
      - run: pip install -r requirements.txt pytest httpx2 ruff pip-audit
      - run: ruff check .
      - run: python -m pytest -q tests
      - run: pip-audit -r requirements.txt
  image:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v7
      - run: echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
      - run: docker build -t ghcr.io/${{ github.repository }}:${{ github.sha }} .
      - run: docker push ghcr.io/${{ github.repository }}:${{ github.sha }}
```

`ruff` complains about lines longer than 88 characters by itself. Our lines are up to 160 long, so tell it in the file `pyproject.toml`:

```toml title="pyproject.toml"
[tool.ruff]
line-length = 160
```

And if the name of your repository contains capital letters: names of images may not. Then use `${GITHUB_REPOSITORY,,}` in place of `${{ github.repository }}` in the two last lines. In Bash, the two commas turn a text into small letters.

(This file was not run for this page.) `needs: test` and the `if` are the two lines that everything depends on: no image without green tests, none from a foreign branch. More about it in [Pipelines](/programming/deploying/17-pipelines/).

## Step 6: check it

```bash norun
.venv/bin/python ~/learn/labs/programming/python/52-project-small-service/check.py ~/python/vouchers
```

Expected: `9 of 9 correct`. The check starts `uvicorn vouchers.app:app` with `VOUCHERS_DB` and `VOUCHERS_KEYS`, and treats it badly:

| What | Exactly |
| --- | --- |
| The table from step 2 | Every status code, and the fields `code`, `cents`, `balance` |
| 60 redemptions at the same time | Never below zero |
| `SIGKILL` in the middle, ten times | Whatever was confirmed is still there, nothing is booked twice |
| `SIGTERM` | Ends within 5 seconds |
| Database gone | `/health/ready` gives 503, `/health/live` stays 200 |
| `/metrics` | `vouchers_requests_total` with `method`, `route`, `status`. No code in it |
| Wrong `VOUCHERS_KEYS` | It does not start |

## Extend it

1. **An expiry date,** as a migration number 4, with the recipe from [lesson 45](/programming/python/45-changes/). What happens to old vouchers?
2. **Cancel a redemption.** Do you delete the booking?
3. **Trying out codes:** limit wrong attempts per till, with the [bucket](/programming/python/48-load/#limits-who-may-come-in).
4. **PostgreSQL** in place of SQLite. Which lines of the tests change?

<details>
<summary>Hints</summary>

1. `ALTER TABLE vouchers ADD COLUMN expires_at REAL`, empty means "never". `NULL` for the old ones, as this is what was promised to them.
2. No. A counter-booking with a plus, and a reference to the first one. Nothing is ever deleted from a cash book. For this, `redeem` gets a sibling, and the table a column `cancels INTEGER UNIQUE REFERENCES bookings (id)`. `UNIQUE`, so that nobody cancels twice.
3. Only count 404. After 10 wrong ones: 429. Otherwise, each request costs an attacker nothing.
4. In `store.py`: `SELECT ... FOR UPDATE` on the row of the voucher instead of `BEGIN IMMEDIATE`, `%s` instead of `?`, a pool. In the tests, only the fixture `path`.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`, the first version that Sam wrote. It is only the store, and a test with two tills.

```bash norun
python3 broken.py
```

**What Lena reports:** "A voucher had a balance of minus 10 euros. And a guest was charged twice, because the till has sent it again."

The right output:

```text title="Example run"
two tills at once: ['booked', 'refused'], balance 1000
sent again: balance 1000
```

<details>
<summary>Solution</summary>

1. Between reading the balance and booking, another till can come in. Both see 3000. Checking and booking belong into one transaction that only lets one in: `db.execute("BEGIN IMMEDIATE")` before the `SELECT`.
2. The key is stored, but nobody looks at it. `key TEXT UNIQUE` in the table, and before booking: is it there already? Then return without booking. Both within the same transaction.

Do not forget the `COMMIT`. With `isolation_level=None`, nobody does it for you, and closing the connection throws an open transaction away. The finished function:

```python norun
def redeem(code, key, cents):
    with closing(sqlite3.connect(path, timeout=5, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM bookings WHERE key = ?", (key,)).fetchone():
            return "booked"
        enough = balance(db, code) >= cents
        meeting_point()
        if not enough:
            return "refused"
        db.execute("INSERT INTO bookings VALUES (?, ?, ?)", (code, key, -cents))
        db.execute("COMMIT")
        return "booked"
```

The two early `return`s leave without a `COMMIT`. This is fine here, since nothing was changed.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 7 of 8 before you go on.

```quiz
? Why does the table store movements instead of a balance?
- It needs less space
+ Every change can be explained later, and the balance follows from it
- SQLite cannot change rows
! A cash book is never corrected, only continued.

? What prevents two tills from both spending the last 30 euros?
- The `Idempotency-Key`
+ Checking and booking in one transaction with `BEGIN IMMEDIATE`
- The `CHECK` in the table
! The key protects against repetitions, not against two different payments.

? The same key comes with another amount. Which status code?
= 409
! The till has a mistake, and must be told.

? Which status does a repeated, identical request get here?
= 200
! With the same content as the first answer.

? Why is there `route` and not the path in the metrics?
+ Otherwise there is one series per voucher, and the codes are readable
- The path is not known
- Prometheus does not allow slashes
! `/vouchers/{code}` in place of the code.

? The process is killed after the `COMMIT`, but before the answer. What happens at the next attempt of the till?
- It is booked twice
+ The service recognises the key and answers with the booking of the first time
- The voucher is locked
! That is what the key was for.

? Why does `/health/live` not ask the database?
- It has no key
+ A restart of the service does not repair a database
- It would be too slow
! `ready` asks it. Then no requests are sent there for a while.

? How do you back up an SQLite database that is in use?
- `cp vouchers.db copy.db`
+ `sqlite3 vouchers.db ".backup copy.db"`
- Not at all
! `cp` can catch it in the middle of a change, and misses the WAL file.
```

## Oral questions

1. *How do you make sure that a payment is not executed twice?* Strong answer: key from the client, unique in the database, same transaction, same answer, 409 for other content. ([Step 1](#step-1-the-rules-about-money))
2. *How do you design a small service so that it can be tested?* Strong answer: rules without HTTP, app as a function, own database per test, concurrency. ([Step 3](#step-3-tests))
3. *What belongs in a container image, and what does not?* Strong answer: two stages, user, volume, signals, fixed versions, no secrets. ([Step 4](#step-4-the-image))
4. *When is SQLite enough, and when not?* Strong answer: one machine, one writer at a time, backup, replicas, changing over. ([Step 4](#step-4-the-image))

## Primary sources

- [FastAPI: testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [SQLite: transactions](https://www.sqlite.org/lang_transaction.html) and [STRICT tables](https://www.sqlite.org/stricttables.html)
- [Stripe: idempotent requests](https://docs.stripe.com/api/idempotent_requests)
- [GitHub Actions: workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)

```next
The notebook lies in a drawer now. On Saturday, somebody tried it with a photo again. "Refused, 0 cents left," said the till at the harbour, quite politely.
Your service answers within milliseconds. But some work takes minutes: sending 3,000 mails, calculating the year. Who does that, and what if they fall over in the middle?
/programming/python/53-project-job-system/ | Project: job system
```
