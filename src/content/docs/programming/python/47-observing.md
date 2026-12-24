---
title: Observing the whole
description: One request, twelve parts, eleven seconds. Traces that follow a guest through all services, metrics that do not lie, and how the two and the logs lead you to the slow place.
sidebar:
  label: Observing the whole
  order: 47
---

*Tested with Python 3.14.6, prometheus-client 0.27 and opentelemetry-sdk 1.46 on Linux. Time: about two hours with the lab.*

```story
Eleven seconds for a cup of tea. The guest was friendly about it, but they noticed.
Sam looks at the web service: "All good here. Average 40 milliseconds." Lena looks at the database: "Bored." The queue is empty, the workers are asleep, all lamps are green.
"So everybody is fine," says Mira, "and the guest waited eleven seconds."
She takes a paper cup and writes a number on it. "This one goes through the whole shop now. Whoever has it in their hand writes down when they got it, and when they gave it away."
Five minutes later, the cup stands in front of them, covered in writing. And one line is eleven seconds long.
```

```guess
? 99 of 100 requests take 10 milliseconds, one takes 11 seconds. What does the average say?
- 10 milliseconds
+ About 120 milliseconds, a time that not a single guest has experienced
- 11 seconds
! (99 × 10 + 11,000) / 100. The average mixes the happy ones and the unhappy one into a guest who does not exist.
```

## The basics first

### Three questions, three tools

```cards
bell | Metrics | Numbers over time: *is something wrong, and since when?* Cheap, but without details
eye | Traces | The way of **one** request through all parts: *where is the time lost?*
file | Logs | Single events with details: *what exactly happened there?*
```

In this order, you also search: the metric wakes you, the trace shows the place, the log shows the reason. Each one alone is only a third.

You know logs from [lesson 21](/programming/python/21-logging/). There you also gave each request an ID. A trace is this idea, thought through to the end: not only *who belongs together*, but also *who called whom*, and *how long it took*.

### A trace is a tree of times

One step with a beginning, an end and a name is called a **span**. Each one knows its parent:

```python title="cup.py"
import time
from contextlib import contextmanager

depth = 0


@contextmanager
def span(name):
    global depth
    start = time.perf_counter()
    depth += 1
    try:
        yield
    finally:
        depth -= 1
        print(f"{'  ' * depth}{name}: {(time.perf_counter() - start) * 1000:.0f} ms")


with span("order tea"):
    with span("check voucher"):
        time.sleep(0.02)
    with span("save order"):
        with span("wait for a connection"):
            time.sleep(0.3)
        with span("INSERT"):
            time.sleep(0.005)
```

```text
  check voucher: 20 ms
    wait for a connection: 300 ms
    INSERT: 5 ms
  save order: 306 ms
order tea: 326 ms
```

Read it from the bottom: the order took about 330 ms. Nearly all of it was "save order", but **not** the `INSERT`: it was waiting for a connection. The database can truthfully say that it is bored.

Such a picture is normally drawn as a *waterfall*:

```bars
title One order, 326 ms
order tea | 100 | 326 ms | blue
check voucher | 6 | 20 ms | green
save order | 94 | 306 ms | blue
wait for a connection | 92 | 300 ms | red
INSERT | 2 | 5 ms | green
```

:::tip[First visit?]
If you put a span around every call that leaves your program (database, HTTP, queue), you will find most slow places in minutes. What follows is how the cup gets across the borders of processes, and how to count correctly.
:::

## Why this matters

With one program, you can use a [profiler](/programming/python/34-performance/). With twelve, each of them is fast by itself, and the time is lost **between** them: waiting for a connection, for a lock, in a queue, for the third attempt. No profiler and no log of a single service shows that.

And in an interview for operations, the question "a guest says it is slow, what do you do?" is nearly certain to come.

## Objectives

After this page you can:

- build a tracer that also works with threads and asyncio
- pass on a trace over HTTP and through a queue
- read a trace, and calculate where the time really goes
- choose between a counter, a gauge and a histogram, and calculate a percentile
- explain why a guest's ID does not belong in a metric
- turn a promise ("99.9 %") into an alarm that does not wake you for nothing

## Prerequisites

- [Logging](/programming/python/21-logging/), [Web services](/programming/python/36-web-services/), [asyncio](/programming/python/30-asyncio/)
- [A job queue](/programming/python/42-job-queue/)
- Helpful: [Observability](/observability/), the overview without programming

## Mental model

```mermaid
sequenceDiagram
  participant G as Guest
  participant W as Web service
  participant Q as Queue
  participant A as Worker
  G->>W: POST /orders
  Note over W: trace 4bf9, span a1
  W->>Q: job + "4bf9, a1"
  W-->>G: 201
  Q->>A: 9 seconds later
  Note over A: trace 4bf9, span b7, parent a1
```

Two numbers travel along: the **trace ID**, equal for the whole way, and the **ID of the span** that has just called. That is all. Each part sends its own spans to a collector, which puts the tree together from them.

## In depth

### Where is the current span?

`depth` as a global variable breaks as soon as two requests run at the same time. The right place is a **context variable**: it looks like a global one, but each thread and each asyncio task has its own value.

```python title="context.py"
import asyncio
import contextvars

current = contextvars.ContextVar("current", default="nobody")


async def database():
    await asyncio.sleep(0.01)
    return f"query for {current.get()}"


async def request(guest):
    current.set(guest)
    print(await database())


async def main():
    await asyncio.gather(request("ana"), request("ben"))
    print("outside:", current.get())


asyncio.run(main())
```

```text
query for ana
query for ben
outside: nobody
```

`database` was not told who is asking, and knows it nevertheless. The two do not disturb each other, although they run in the same thread. For asyncio, this works by itself, since each task gets a **copy** of the context when it is created. For a thread pool, it does not:

```python title="context_threads.py"
import contextvars
from concurrent.futures import ThreadPoolExecutor

current = contextvars.ContextVar("current", default="nobody")
current.set("ana")

with ThreadPoolExecutor() as pool:
    print("without:", pool.submit(current.get).result())
    print("with:   ", pool.submit(contextvars.copy_context().run, current.get).result())
```

```text
without: nobody
with:    ana
```

`copy_context()` takes a photo of all context variables, and `.run(f)` calls `f` in it. `asyncio.to_thread` does this for you.

### A tracer in 50 lines

```python title="tracer.py"
import contextvars
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field

current = contextvars.ContextVar("current_span", default=None)
finished = []


@dataclass
class Span:
    name: str
    trace_id: str
    span_id: str
    parent_id: str | None
    start: float
    end: float | None = None
    error: str | None = None
    attributes: dict = field(default_factory=dict)


@contextmanager
def span(name, parent=None, **attributes):
    """Measure one step. `parent` is only needed when it comes from another process."""
    parent = parent or current.get()
    one = Span(
        name,
        parent.trace_id if parent else os.urandom(16).hex(),
        os.urandom(8).hex(),
        parent.span_id if parent else None,
        time.time(),
        attributes=attributes,
    )
    token = current.set(one)
    try:
        yield one
    except BaseException as error:
        one.error = repr(error)
        raise
    finally:
        one.end = time.time()
        current.reset(token)
        finished.append(one)


if __name__ == "__main__":
    try:
        with span("order tea", guest="ana"):
            with span("check voucher"):
                pass
            with span("pay", amount=300):
                raise TimeoutError("bank")
    except TimeoutError:
        pass
    names = {one.span_id: one.name for one in finished}
    for one in finished:
        print(f"{one.name:<14} parent: {names.get(one.parent_id)!s:<10} error: {one.error}  {one.attributes}")
    print("trace IDs:", len({one.trace_id for one in finished}))
```

```text
check voucher  parent: order tea  error: None  {}
pay            parent: order tea  error: TimeoutError('bank')  {'amount': 300}
order tea      parent: None       error: TimeoutError('bank')  {'guest': 'ana'}
trace IDs: 1
```

- **`token = current.set(...)`** and **`current.reset(token)`**: at the end, exactly the state from before is restored. In `finally`, so also after an error.
- **`os.urandom(16)`**: 128 random bits. Two machines will never think up the same number, without having to agree on it.
- **The inner spans are finished first.** So they arrive at the collector before their parents. It must cope with that.
- **`attributes`** may contain what a metric may not: the guest, the number of the order. A trace is a single event, so it can be as detailed as a log.

### Across the border: `traceparent`

When calling another service, both numbers go into a header. Its form is a standard, so that all languages and tools understand each other:

```python title="propagate.py"
import re
from types import SimpleNamespace

PATTERN = re.compile(r"00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})")


def inject(span, sampled=True):
    return f"00-{span.trace_id}-{span.span_id}-{'01' if sampled else '00'}"


def extract(header):
    """Return the parent from a header, or None if there is none, or it is broken."""
    match = PATTERN.fullmatch(header or "")
    if not match or set(match[1]) == {"0"} or set(match[2]) == {"0"}:
        return None
    return SimpleNamespace(trace_id=match[1], span_id=match[2], sampled=bool(int(match[3], 16) & 1))


one = SimpleNamespace(trace_id="4bf92f3577b34da6a3ce929d0e0e4736", span_id="00f067aa0ba902b7")
header = inject(one)
print("traceparent:", header)
print(extract(header))
print(extract("hello"))
```

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
namespace(trace_id='4bf92f3577b34da6a3ce929d0e0e4736', span_id='00f067aa0ba902b7', sampled=True)
None
```

| Part | Meaning |
| --- | --- |
| `00` | Version of the format |
| 32 characters | Trace ID |
| 16 characters | ID of the span that is calling |
| `01` | Flags. The last bit means: this trace is recorded (*sampled*) |

In `extract`, `int(match[3], 16)` reads the flags as a hexadecimal number, and `& 1` keeps only its last bit: `& ` compares two numbers bit by bit, and gives a 1 where both have one. IDs that consist only of zeros mean "invalid" in the standard, and are therefore refused.

A broken header must **never** make a request fail. It comes from outside, so it is checked like any other input. If it is wrong, a new trace begins.

**Through a queue** it goes the same way: the header is stored as a field in the job. It often makes sense there to keep the two apart: the time in the queue is its own span, from the time of storing until the time of fetching.

### Reading a trace: self time

In a large trace, the longest span is always the outermost one, which says nothing. The interesting question is how much time a span has spent **itself**, without its children:

```python title="self_time.py"
def self_times(spans):
    """Return {name: seconds} without the time in which at least one child was running."""
    children = {}
    for one in spans:
        children.setdefault(one["parent"], []).append(one)
    result = {}
    for one in spans:
        covered, reached = 0.0, one["start"]
        for child in sorted(children.get(one["id"], []), key=lambda child: child["start"]):
            begin, end = max(child["start"], reached), min(child["end"], one["end"])
            if end > begin:
                covered += end - begin
                reached = end
        result[one["name"]] = round(one["end"] - one["start"] - covered, 3)
    return result


spans = [
    {"id": 1, "parent": None, "name": "order", "start": 0.0, "end": 1.0},
    {"id": 2, "parent": 1, "name": "ask stock", "start": 0.1, "end": 0.5},
    {"id": 3, "parent": 1, "name": "ask bank", "start": 0.1, "end": 0.7},
    {"id": 4, "parent": 3, "name": "network", "start": 0.2, "end": 0.6},
]
for name, seconds in self_times(spans).items():
    print(f"{name:<10} {seconds:.1f} s")
```

```text
order      0.4 s
ask stock  0.4 s
ask bank   0.2 s
network    0.4 s
```

Look at it on a line of time. One box is 0.1 seconds:

```text
              0.0       0.5       1.0
order         |==||==========||=====|     0.1 + 0.3 without a child = 0.4
  ask stock       ========                0.1 to 0.5
  ask bank        ============            0.1 to 0.7
    network         ========              0.2 to 0.6
```

"ask stock" and "ask bank" ran at the same time. Whoever simply adds up the children gets 1.0 s and a self time of 0. So overlapping times may only be counted once: that is what `reached` is for.

And the order itself spent 0.4 s without anyone having a span. **Gaps are the best finds:** waiting for a lock, a [garbage collection](/programming/python/32-memory/), a forgotten `sleep`. If you see a gap, put a span in it.

Patterns that you will recognise at a glance:

| Picture | What it is |
| --- | --- |
| 80 short, equal spans one after another | A query in a loop (*N+1*). Fetch all in one |
| Three equal ones, the third one is good | [Repetition](/programming/python/41-failure/) after a time limit |
| A staircase: each begins when the last one ends | Could they run [at the same time](/programming/python/31-choosing/)? |
| A long gap at the beginning | Waiting: for a connection, a thread, a place in the queue |

### The real thing: OpenTelemetry

Nobody writes their own tracer for production. The standard is called **OpenTelemetry**. The words are the same as above. For this and the next example, install two packages into your [environment](/programming/python/17-environments/): `pip install opentelemetry-sdk prometheus-client`.

```python title="otel.py"
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

memory = InMemorySpanExporter()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(memory))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("blue-cup.till")

headers = {}
with tracer.start_as_current_span("order tea") as span:
    span.set_attribute("order.cents", 300)
    TraceContextTextMapPropagator().inject(headers)

context = TraceContextTextMapPropagator().extract(headers)
with tracer.start_as_current_span("worker: print receipt", context=context):
    pass

first, second = memory.get_finished_spans()
print("header has 55 characters:", len(headers["traceparent"]) == 55)
print("same trace:", first.context.trace_id == second.context.trace_id)
print("parent of the second one is the first one:", second.parent.span_id == first.context.span_id)
print(dict(first.attributes))
```

```text
header has 55 characters: True
same trace: True
parent of the second one is the first one: True
{'order.cents': 300}
```

- The **exporter** sends the spans somewhere. Here into memory, for testing. In production: `OTLPSpanExporter` to a collector, and from there to Jaeger, Tempo or a cloud service.
- The **processor** decides when. `SimpleSpanProcessor` sends each one at once, and waits for it. In production, take the `BatchSpanProcessor`: it collects, and sends in the background.
- **A worker that does ten jobs in one go** has a question: a span can have only one parent, but the ten jobs come from ten traces. For this, there are **links**: the span of the worker notes the ten others, without being their child. Or it simply makes one span per job.
- For FastAPI, `httpx`, `psycopg` and many more, there are ready-made packages (`opentelemetry-instrumentation-...`) that create the spans for you. You only write those that belong to your subject.

**How many?** Storing every trace of a large system is expensive. *Head sampling* decides at the beginning (for example 1 %), and the flag in the header tells everybody. It is cheap, but misses the one in a thousand that was slow. *Tail sampling* decides at the end, in the collector: keep all with errors, all slow ones, and 1 % of the rest.

### Metrics: how the numbers travel

With metrics, your program does not send anything. It only counts, and shows the current state on a page, usually `/metrics`. **Prometheus**, a database for such numbers, comes by every 15 seconds or so, reads the page, and stores the values together with the time. This is called *scraping*. **Grafana** draws the curves from it, and Prometheus itself checks the rules for alarms.

```scene
title From the counter to the alarm
s server 0,0.7 "web service" "counts, shows /metrics"
p db 50,0.7 "Prometheus" "asks every 15 s"
g chart 100,0 "Grafana" "draws curves"
a bell 100,1.4 "Alertmanager" "wakes people"
step The service counts in memory. Each order costs less than a microsecond. | | hi s
step Prometheus fetches the page, and writes down: 12:00:15, 4711 orders. | p>s "GET /metrics" blue; s>p "4711" green | hi p
step Somebody opens the dashboard. Grafana asks Prometheus, and never the service. | g>p "rate?" blue; p>g "38 per minute" green | hi g
step A rule is broken for five minutes. Prometheus reports it, and the Alertmanager finds the right person. | p>a "errors above 2 %" red | hi a
```

### Metrics: three kinds

```python title="metrics.py"
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest

registry = CollectorRegistry()
orders = Counter("cafe_orders", "Orders since the start", ["branch"], registry=registry)
waiting = Gauge("cafe_queue_waiting", "Jobs in the queue", registry=registry)
duration = Histogram("cafe_request_seconds", "Duration of a request", buckets=[0.1, 0.5, 2], registry=registry)

orders.labels(branch="station").inc()
orders.labels(branch="station").inc()
waiting.set(7)
for seconds in (0.04, 0.06, 0.3, 11):
    duration.observe(seconds)

for line in generate_latest(registry).decode().splitlines():
    if not line.startswith("#") and "_created" not in line:
        print(line)
```

```text
cafe_orders_total{branch="station"} 2.0
cafe_queue_waiting 7.0
cafe_request_seconds_bucket{le="0.1"} 2.0
cafe_request_seconds_bucket{le="0.5"} 3.0
cafe_request_seconds_bucket{le="2.0"} 3.0
cafe_request_seconds_bucket{le="+Inf"} 4.0
cafe_request_seconds_count 4.0
cafe_request_seconds_sum 11.4
```

- **`["branch"]`** is the list of *labels*, and `.labels(branch="station")` chooses one of the counters behind the name. Each branch has its own.
- **`buckets`** are the upper bounds of the boxes in the histogram.
- **`generate_latest`** makes the text of the page `/metrics`. In a real service, `start_http_server(8000)` or a [route](/programming/python/36-web-services/) shows it. We leave out the lines with explanations (`#`), and the times at which the counters were created.
- **`registry`** is the list of all metrics that belong on the page. Without this argument, each metric registers in one common list for the whole process. That is convenient, and has a trap: whoever creates the same metric twice, for example inside a function or in two tests, gets `ValueError: Duplicated timeseries in CollectorRegistry`. So create metrics **once**, at the top of a module, or give each test its own registry.

| Kind | Can | Ask it |
| --- | --- | --- |
| **Counter** | Only rise. `inc()`, `inc(5)`. A negative number is a `ValueError` | *How quickly* does it rise? `rate(...)` |
| **Gauge** | Rise and fall. `set(7)`, `inc()`, `dec()` | *How high* is it right now? |
| **Histogram** | Counts in boxes | *How many were below 0.5 s?* |

Read the histogram: `le` means *less or equal*. Two requests took at most 0.1 s, three at most 0.5 s, still three at most 2 s, and four in total (`+Inf`). So each box contains the ones before it. `_sum` and `_count` give the average.

A counter goes back to 0 when the program restarts. `rate` in Prometheus notices this. So store the raw counter, and never your own "orders per minute".

**Several worker processes behind one port** are a trap. Each process counts for itself, and at each visit, Prometheus reaches a different one: 4711, then 1203, then 4715. Each fall looks like a restart, and `rate` gives nonsense. There are two ways out: one process per container, so that Prometheus visits each of them separately. Or the *multiprocess mode* of the library, in which all processes write their numbers into a common directory, and whoever is asked adds them up:

```python title="several_processes.py"
import os
import tempfile

os.environ["PROMETHEUS_MULTIPROC_DIR"] = tempfile.mkdtemp()  # before the import, and empty at each start

import multiprocessing

from prometheus_client import CollectorRegistry, Counter, generate_latest
from prometheus_client.multiprocess import MultiProcessCollector

ORDERS = Counter("cafe_orders", "Orders since the start")


def worker(number):
    ORDERS.inc(number)


if __name__ == "__main__":
    context = multiprocessing.get_context("fork")
    workers = [context.Process(target=worker, args=(number,)) for number in (10, 20, 30)]
    for one in workers:
        one.start()
    for one in workers:
        one.join()
    registry = CollectorRegistry()
    MultiProcessCollector(registry)
    print(generate_latest(registry).decode().splitlines()[-1])
```

```text
cafe_orders_total 60.0
```

### Percentiles, and how to get them wrong

"p99 = 2 s" means: 99 % of the requests were faster than 2 s. From a histogram, one can only **estimate** this, since the exact values are gone:

```python title="quantile.py"
def quantile(q, buckets):
    """Estimate from [(upper bound, number up to there)], as histogram_quantile does in Prometheus."""
    rank = q * buckets[-1][1]
    lower, before = 0.0, 0
    for upper, count in buckets:
        if count >= rank and count > before:
            if upper == float("inf"):
                return lower
            return lower + (upper - lower) * (rank - before) / (count - before)
        lower, before = upper, count
    return lower


web1 = [(0.1, 990), (0.5, 1000), (2, 1000), (float("inf"), 1000)]
web2 = [(0.1, 0), (0.5, 4), (2, 40), (float("inf"), 40)]
both = [(bound, a + b) for (bound, a), (_, b) in zip(web1, web2)]
p1, p2 = quantile(0.95, web1), quantile(0.95, web2)
print(f"p95 web1: {p1:.3f} s, web2: {p2:.3f} s")
print(f"average of the two: {(p1 + p2) / 2:.3f} s")
print(f"added up first:     {quantile(0.95, both):.3f} s")
```

```text
p95 web1: 0.096 s, web2: 1.917 s
average of the two: 1.006 s
added up first:     0.100 s
```

- **One may not average percentiles.** web2 only had 40 requests, web1 had 1000. In the average of the two, both weigh the same, and the result is ten times too high. Add up the **boxes** first, then calculate. That is the reason why histograms exist.
- **The boxes decide the precision.** Within a box, an even distribution is assumed. If your promise is "below 300 ms", then 0.3 must be a bound.
- **An answer above the last bound** cannot be estimated. You get this last bound.

### Labels: the explosion

Each combination of labels is a separate series of numbers, in memory, forever:

```python title="cardinality.py"
from math import prod

labels = {"branch": 4, "method": 5, "path": 20, "status": 8}
print("reasonable:   ", f"{prod(labels.values()):>12,}")
print("with guest ID:", f"{prod(labels.values()) * 50_000:>12,}")
```

```text
reasonable:           3,200
with guest ID:  160,000,000
```

The rule: a label may only have values that you could count on your fingers, more or less, and that do not come from outside. **No IDs, no e-mail addresses, no raw paths** (`/orders/{id}` instead of `/orders/4711`), no error texts. This belongs in the trace and the log.

And how does one come from the metric to the single case? With an **exemplar**: a histogram remembers one trace ID for each box. In Grafana, this is the small dot that you click on, next to the peak in the curve. And because the trace ID also stands in every log line, you get from there to the log. **The trace ID is the thread that ties all three together.**

### What to measure

You do not need 400 curves. Two lists with three letters have proved themselves:

- **RED**, for everything that answers requests: **R**ate (how many), **E**rrors (how many went wrong), **D**uration (percentiles, not the average).
- **USE**, for everything that can become full (CPU, disk, pool, queue): **U**tilisation, **S**aturation (how much is waiting), **E**rrors.

In the story, everybody had measured U: the database was bored. Nobody had measured S: how many are waiting **for a connection**.

### From a promise to an alarm

Mira promises: 99.9 % of all orders succeed, measured over 30 days. The share that you really measure, for example 99.94 %, is called the **SLI** (*service level indicator*). The target for it, 99.9 %, is the **SLO** (*service level objective*). The rest, 0.1 %, is the **error budget**: so much may go wrong. The question for an alarm is not "are there errors?" (there always are), but "**how quickly** are we using up the budget?"

```python title="burn.py"
def burn_rate(errors, total, target=0.999):
    """1.0 means: the budget is used up exactly at the end of the period."""
    return (errors / total) / (1 - target) if total else 0.0


for errors, total in [(1, 1000), (5, 1000), (144, 10_000), (1000, 1000)]:
    rate = burn_rate(errors, total)
    print(f"{errors:>5} of {total:>6} failed: burn rate {rate:6.1f}, budget for 30 days gone in {30 * 24 / rate:6.1f} h")
```

```text
    1 of   1000 failed: burn rate    1.0, budget for 30 days gone in  720.0 h
    5 of   1000 failed: burn rate    5.0, budget for 30 days gone in  144.0 h
  144 of  10000 failed: burn rate   14.4, budget for 30 days gone in   50.0 h
 1000 of   1000 failed: burn rate 1000.0, budget for 30 days gone in    0.7 h
```

- **14.4** and more, measured over an hour: wake somebody up. In this hour, 2 % of the monthly budget has gone.
- **About 1 to 3**, over days: a ticket for tomorrow.

So that it neither fires at each hiccup nor goes on for an hour after the end, two windows are combined: "over 14.4 in the last hour **and** in the last 5 minutes". This way, there are few alarms, and each one means: guests are noticing it right now.

**What an alarm must say.** It wakes a person at three in the morning who was dreaming of something else:

```text title="An alarm that helps (made up)"
Orders fail at the harbour branch: 2.1 % in the last hour (normal: 0.05 %)
Since:      02:41
Affected:   guests who pay by card, about 40 so far
Dashboard:  https://grafana.example/d/orders?var-branch=harbour
First steps: https://wiki.example/runbooks/orders-fail
```

What, how badly, since when, who is affected, where to look, and what to do first. The page with the first steps is called a **runbook**.

**When everything is ringing at once,** the database is down, and 60 services report errors. The *Alertmanager* of Prometheus has two remedies. **Grouping:** all alarms of one service or place come as one message. **Inhibition:** as long as "the database is down" is ringing, "orders fail" stays silent, since it is only a consequence.

**And who watches the watchman?** If Prometheus itself is dead, it is wonderfully quiet. So let one alarm ring **always**, and have it sent to a service somewhere else. That one calls you as soon as it *stops* hearing the alarm. You know the idea as the [dead man's switch](/programming/python/21-logging/).

```fact
The large systems of today all go back to one paper.
In 2010, Google described "Dapper", with which they followed requests through thousands of machines. It contains the words that you have learned here: trace, span, parent, sampling. A team at Twitter rebuilt it, and named it Zipkin. Uber followed with Jaeger, German for hunter. Later, OpenTelemetry brought the competing standards together.
```

## Worked example

**Problem:** "Eleven seconds for a cup of tea." It happens a few times per hour. All averages are fine.

**1. Is it true?** The histogram of the web service: p50 is 12 ms, p99 is 40 ms, p99.9 is above the last box. So yes, about one in a thousand. The average would never have shown it.

**2. One example.** The exemplar at the last box leads to a trace:

```text title="The trace (made up for this example)"
POST /orders                       11,038 ms
  SELECT voucher                        3 ms
  (nothing)                        11,012 ms
  INSERT order                          4 ms
```

**3. What is in the gap?** The code between the two queries: `with pool.connection() as con:`. So waiting for a connection. The pool has 10. The metric for "waiting for a connection" does not exist. That is the first repair: measure it.

**4. Who holds all the 10?** Look for traces in the same second. One belongs to the report for accounting, `GET /report`, and has 10 spans at the same time, each of them 11 seconds long: a colleague had made it quicker with a `gather`.

**5. The repair:** the report gets its own pool with 2 connections (the [bulkhead](/programming/python/41-failure/)), and the web service a time limit of 1 second for waiting. **6. The alarm:** "waiting for a connection, p99 above 100 ms". It would have rung three weeks earlier.

## Demo lab

Files are in
[`labs/programming/python/47-observing`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/47-observing).

Write `observe.py` with the standard library:

1. `Tracer(clock=time.time)` with `finished` (a list of spans), and `span(name, parent=None, **attributes)` as a context manager. Spans are nested by a context variable, also across `await`. An error is noted in `error`, and passed on.
2. `tracer.inject()` returns the header for the current span, or `None`. `extract(header)` returns something that one can give to `span` as `parent`, or `None` for everything that is broken.
3. `tracer.submit(pool, function, *arguments)`: like `pool.submit`, but the context goes along.
4. `self_times(spans)`: a dictionary from the span ID to the seconds without children. Children that overlap count once, and children that outlive their parent only count up to its end.
5. `Histogram(bounds)` with `observe(value)`, `merge(other)` (a new histogram; different bounds raise `ValueError`; the bounds may come in any order), and `quantile(q)` as above. An empty one returns `None`. It must be [safe for threads](/programming/python/28-threads/).
6. `should_wake(windows, target)`: `windows` is a list of `(errors, total, limit)`. True only if the burn rate is at least `limit` in **all** of them.
7. `python3 check.py ~/python/observe.py`. Expected: `9 of 9 correct`. The last check sends an order through a real HTTP service and a queue, and wants **one** tree at the end.

<details>
<summary>Solution</summary>

```python title="observe.py" norun
"""Traces and metrics, small enough to understand."""

import bisect
import contextvars
import os
import re
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field

HEADER = re.compile(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}")


@dataclass
class Span:
    name: str
    trace_id: str
    span_id: str
    parent_id: str | None
    start: float
    end: float | None = None
    error: str | None = None
    attributes: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Remote:
    """The parent in another process. Only its two numbers are known."""

    trace_id: str
    span_id: str


def extract(header):
    match = HEADER.fullmatch(header) if isinstance(header, str) else None
    if not match or set(match[1]) == {"0"} or set(match[2]) == {"0"}:
        return None
    return Remote(match[1], match[2])


class Tracer:
    def __init__(self, clock=time.time):
        self.clock = clock
        self.finished = []
        self._current = contextvars.ContextVar("current_span", default=None)

    @contextmanager
    def span(self, name, parent=None, **attributes):
        parent = parent or self._current.get()
        one = Span(
            name,
            parent.trace_id if parent else os.urandom(16).hex(),
            os.urandom(8).hex(),
            parent.span_id if parent else None,
            self.clock(),
            attributes=attributes,
        )
        token = self._current.set(one)
        try:
            yield one
        except BaseException as error:
            one.error = repr(error)
            raise
        finally:
            one.end = self.clock()
            self._current.reset(token)
            self.finished.append(one)

    def inject(self):
        one = self._current.get()
        return one and f"00-{one.trace_id}-{one.span_id}-01"

    def submit(self, pool, function, *arguments):
        return pool.submit(contextvars.copy_context().run, function, *arguments)


def self_times(spans):
    children = {}
    for one in spans:
        children.setdefault(one.parent_id, []).append(one)
    result = {}
    for one in spans:
        covered, reached = 0.0, one.start
        for child in sorted(children.get(one.span_id, []), key=lambda child: child.start):
            begin, end = max(child.start, reached), min(child.end, one.end)
            if end > begin:
                covered += end - begin
                reached = end
        result[one.span_id] = one.end - one.start - covered
    return result


class Histogram:
    def __init__(self, bounds):
        self.bounds = tuple(sorted(bounds))
        self.counts = [0] * (len(self.bounds) + 1)
        self._lock = threading.Lock()

    def observe(self, value):
        place = bisect.bisect_left(self.bounds, value)
        with self._lock:
            self.counts[place] += 1

    def merge(self, other):
        if self.bounds != other.bounds:
            raise ValueError(f"different bounds: {self.bounds} and {other.bounds}")
        result = Histogram(self.bounds)
        result.counts = [a + b for a, b in zip(self.counts, other.counts, strict=True)]
        return result

    def quantile(self, q):
        with self._lock:
            counts = list(self.counts)
        rank, before, lower = q * sum(counts), 0, 0.0
        if not sum(counts):
            return None
        for upper, count in zip(self.bounds, counts):
            if count and before + count >= rank:
                return lower + (upper - lower) * (rank - before) / count
            before, lower = before + count, upper
        return lower


def should_wake(windows, target):
    return all(total and round(errors / total / (1 - target), 6) >= limit for errors, total, limit in windows)
```

Why `round`? In floating point numbers, 144 errors in 10,000 with a target of 0.999 give 14.399999999999986, and not 14.4. Exactly at the limit, nobody would be woken up.

`bisect_left` finds the box in a few steps, also with 100 boxes. The value on the bound itself belongs to the box **up to** this bound (`le`), therefore `left`.

</details>

## Exercises

**Recall**

1. Which question does each of the three tools answer?
2. Which two numbers travel along with a request, and what for?
3. Why is a percentile more honest than an average?

**Apply**

4. Extend `cup.py` with `**attributes` that appear behind the name.
5. Write `waterfall(spans, width=40)`, which draws a trace as text, with one bar per span.
6. Write a decorator `@traced`, which puts a span with the name of the function around a call, also for `async def`.

**Troubleshoot**

7. In Jaeger, you only see traces with one span each, for two services that call each other. What do you check?
8. Prometheus needs 60 GB of memory since the last release. Where do you look?
9. The dashboard shows p99 = 10.0 s, exactly, for hours. What does this mean?

**Design**

10. Which spans, metrics and logs do you give the [job queue](/programming/python/42-job-queue/)?
11. "Let us simply store all traces." 5,000 requests per second, 20 spans each, 500 bytes per span. Calculate, and make a suggestion.
12. The alarm "CPU above 80 %" wakes the team twice a week, and nobody ever has to do anything. What do you suggest?

<details>
<summary>Solutions</summary>

1. Metrics: is something wrong, and since when? Traces: where? Logs: what exactly?
2. The trace ID ties everything together. The span ID says who called, so that a tree is created.
3. It describes a guest who exists. The average hides few, very bad cases.
4. `def span(name, **attributes)` and `print(..., attributes or "")`.
5. ```python title="waterfall.py"
   def waterfall(spans, width=40):
       begin = min(start for _, start, _ in spans)
       total = max(end for *_, end in spans) - begin
       for name, start, end in sorted(spans, key=lambda one: one[1]):
           left = round((start - begin) / total * width)
           length = max(1, round((end - start) / total * width))
           print(f"{name:<8} |{' ' * left}{'#' * length}")


   waterfall([("order", 0, 11), ("voucher", 0, 0.3), ("wait", 0.3, 10.6), ("insert", 10.6, 11)])
   ```

   ```text
   order    |########################################
   voucher  |#
   wait     | #####################################
   insert   |                                       #
   ```
6. ```python title="traced.py"
   import asyncio
   import functools
   import inspect

   from tracer import finished, span


   def traced(function):
       if inspect.iscoroutinefunction(function):
           @functools.wraps(function)
           async def wrapper(*arguments, **options):
               with span(function.__name__):
                   return await function(*arguments, **options)
       else:
           @functools.wraps(function)
           def wrapper(*arguments, **options):
               with span(function.__name__):
                   return function(*arguments, **options)
       return wrapper


   @traced
   def price():
       return 300


   @traced
   async def order():
       await asyncio.sleep(0.01)
       return price()


   print(asyncio.run(order()), [one.name for one in finished])
   ```

   ```text
   300 ['price', 'order']
   ```

   Without the case for `async`, the span would only measure how long it takes to **create** the coroutine: nothing.
7. Does the caller send `traceparent`? (Look at the header.) Does a proxy in between remove it? Does the receiver read it? Do both use the same format?
8. A new label with many values, such as an ID or a raw path. `topk(10, count by (__name__)({__name__=~".+"}))` shows the largest metrics.
9. The last bound is 10. Everything above it cannot be told apart. The real value may be 11 or 300. Add larger boxes.
10. Spans: storing, waiting in the queue, executing each attempt. Metrics: number waiting, **age of the oldest one**, duration and errors per kind of job, number of dead ones. Logs: each error with the number of the job and the trace ID.
11. 5,000 × 20 × 500 bytes = 50 MB per second, about 4.3 TB per day. Tail sampling: all errors, all above 1 s, 1 % of the rest. That is about 1 to 3 % of it.
12. Remove it. High CPU is not harm as long as guests do not notice. Instead, an alarm on the error budget. The CPU remains on the dashboard, for the search for the cause.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`: a small tracer and an order that asks three suppliers in a thread pool. One supplier always fails.

```bash norun
python3 broken.py
```

**What Lena reports:** "The suppliers appear as separate traces, without an order. And 'send receipt' hangs under 'pay', although it comes long after it."

The right output:

```text title="Example run"
traces: 1
ask A <- order
ask B <- order
ask C <- order
pay <- order
send receipt <- order
order <- None
```

<details>
<summary>Solution</summary>

1. In `span`, the old value is only restored if everything went well. `pay` raises an error, so it remains the current span, and everything after it hangs under it. The line belongs in `finally`:

```python norun
    token = current.set(one)
    try:
        yield one
    finally:
        current.reset(token)
        finished.append(one)
```

2. A thread pool does not know the context of the caller. Take it along, a separate copy for each task, since a context cannot be entered twice at the same time:

```python norun
    futures = [pool.submit(contextvars.copy_context().run, ask, name) for name in "ABC"]
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which tool shows where the time of **one** request is lost?
- A metric
+ A trace
- A log
! The metric says that something is wrong, the log says what exactly.

? What is a single step in a trace called?
= span
~ a span
! With a beginning, an end, a name and a parent.

? Why does one not use a global variable for the current span?
- It is slower
+ Several requests run at the same time, and would overwrite each other's value
- It cannot be read in functions
! `contextvars` gives each task and each thread its own value.

? What is in the header `traceparent`?
- The name of the user and the time
+ The version, the trace ID, the ID of the calling span, flags
- All spans up to now
! The spans themselves go to the collector.

? Two children of a span run at the same time, 0.4 s and 0.6 s, both starting at 0.1. The parent takes 1.0 s. What is its self time?
- 0 s
+ 0.4 s
- 1.0 s
! Together they cover the time from 0.1 to 0.7, so 0.6 s.

? Which kind of metric is right for the number of jobs that are waiting?
- Counter
+ Gauge
- Histogram
! It rises and falls.

? Three servers each report their p99. How do you get the p99 for all of them?
- The average of the three
- The largest one
+ Add up the boxes of the histograms, then calculate
! Percentiles cannot be averaged.

? Which label does **not** belong in a metric?
- branch
- status
+ guest_id
! Each value is a new series of numbers.

? The target is 99.9 %. In the last hour, 1.44 % of the requests failed. How high is the burn rate?
= 14.4
! 1.44 % / 0.1 %. Somebody is woken up.

? A trace shows a gap of 11 seconds between two spans. What do you do?
- Ignore it, nothing is happening there
+ Look at the code in between, and put a span there
- Increase the sampling
! Gaps are usually waiting: for a connection, a lock, a thread.
```

## Common mistakes

- **Averages on the dashboard.** They are always green.
- **A span for every function.** 4,000 spans per request that nobody reads. Put them at the borders, and where something waits.
- **Measuring only what was successful.** If the time limit throws an error before the measurement, the slow requests are missing exactly where you are looking. Measure in `finally`.
- **Passwords and card numbers in attributes.** Traces are read by many people. The same [rules](/programming/python/39-security/) apply as for logs.

## In production

- **If the collector is gone, nothing may happen to the guest.** Send in the background, with a full buffer: throw away, and count how many.
- **End cleanly.** The `BatchSpanProcessor` still has spans in its hands when the program stops. At a normal end, OpenTelemetry sends them by itself. But at `SIGTERM`, with which Kubernetes stops each container, Python ends at once, without cleaning up. So [handle the signal](/programming/python/38-containers/) and exit normally, or call `provider.shutdown()`. After a `SIGKILL`, the last spans are gone, and nobody can change that.
- **Name the service everywhere the same** (`service.name`), with a version. "Slower since version 214" is half of the solution.
- **A dashboard answers one question.** At the top, RED for the guest. Below, for each part, U and S. Everything else on other pages.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/33-metrics-and-traces/) | There is no hidden context: `ctx` is the first argument everywhere. More to write, but one sees where it gets lost |
| [Rust](/programming/rust/32-tokio/) | The crate `tracing`, with `#[instrument]` in front of a function. Logs and spans are the same system |
| [Java](/programming/deploying/05-java-applications/) | A file, `-javaagent:opentelemetry-javaagent.jar`, and nearly everything has spans, without changing the code |
| [Node.js](/programming/deploying/10-nodejs-production/) | `AsyncLocalStorage` is what `contextvars` is here |

## Oral questions

1. *A guest says: it is slow sometimes. How do you proceed?* Strong answer: percentile, example, trace, gap, who holds it, measurement for the future. ([Worked example](#worked-example))
2. *How does a trace get from one service to the next?* Strong answer: context variable, header, queue, two numbers, broken input. ([Across the border](#across-the-border-traceparent))
3. *Why may one not average percentiles?* Strong answer: different numbers, boxes, bounds, precision. ([Percentiles](#percentiles-and-how-to-get-them-wrong))
4. *Why did our Prometheus explode?* Strong answer: labels, product, IDs, where they belong instead. ([Labels](#labels-the-explosion))
5. *When may an alarm wake somebody up?* Strong answer: target, budget, burn rate, two windows, cause against symptom. ([From a promise to an alarm](#from-a-promise-to-an-alarm))

## Cheat sheet

| Word | Meaning |
| --- | --- |
| Trace, span | The way of a request, one step of it |
| `traceparent` | `00-<trace, 32>-<span, 16>-<flags>` |
| `ContextVar`, `copy_context().run` | Value per task, take it into a thread |
| Self time | Duration without the children |
| Counter, gauge, histogram | Only rises, rises and falls, counts in boxes |
| p99 | 99 % are faster |
| Cardinality | Number of combinations of labels |
| Exemplar | A trace ID attached to a metric |
| RED, USE | Rate, errors, duration. Utilisation, saturation, errors |
| SLO, error budget, burn rate | Target, what may go wrong, how quickly it is used up |
| Head and tail sampling | Decide at the beginning, or at the end |

## Primary sources

- [OpenTelemetry for Python](https://opentelemetry.io/docs/languages/python/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [Dapper, the paper from Google](https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/)
- [Prometheus: histograms and summaries](https://prometheus.io/docs/practices/histograms/)
- [Google SRE Workbook: alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- [contextvars](https://docs.python.org/3/library/contextvars.html)

```next
The cup with the writing on it is standing on Lena's desk now. Whoever says "it is slow" no longer gets a shrug, but an answer.
In three weeks, there is a festival in the town: ten times as many guests, for one day. Everything is fine at the moment. But at which guest does it stop being fine, and which part will give in first?
/programming/python/48-load/ | Load and limits
```
