---
title: "Project: job system"
description: A queue as a server of its own, with a journal on the disk, workers on any machine, and a program that kills all of them again and again. No job may be lost.
sidebar:
  label: "Project: job system"
  order: 53
---

*Tested with Python 3.14.6 on Linux. Standard library only. Time: about a week of evenings.*

```story
The mail to all 3,000 guests is running. After 1,204, somebody stumbles over the cable of web1.
"Start again from the beginning?" asks Sam. "Then 1,204 people get it twice."
"Or not at all, then 1,796 get nothing," says Lena.
Mira remembers the board in the kitchen of her grandmother's restaurant. Each order was a piece of paper on a nail. The cook took one, held it while cooking, and only when the plate had gone out did it go into the fire. When a cook fainted, somebody else picked up the paper from the floor.
"The paper was never gone," she says. "Only sometimes, somebody got two soups."
```

```guess
? The server says "stored" and the computer loses its power one millisecond later. What must have happened before it was allowed to say "stored"?
- The job is in the memory of the server
- `file.write(...)` has returned
+ `os.fsync` has returned
! `write` only hands the bytes over to Linux, which keeps them in memory for up to 30 seconds. Only `fsync` waits for the disk.
```

## What you build

In [lesson 42](/programming/python/42-job-queue/), the queue was a table in SQLite, on **one** machine. Now it becomes a server that anybody on the network can talk to, and you build what the database did for you: surviving.

```mermaid
flowchart LR
  P["producers"] -->|"put"| S
  W1["worker"] -->|"take, extend, done"| S["server<br/>state in memory"]
  W2["worker"] --> S
  S -->|"first here"| J["journal on disk"]
  J -.->|"after a restart: read again"| S
```

Redis, etcd and PostgreSQL are built around the same idea: **the memory is the state, the journal is the truth.**

```cards
sleep | From lesson 42 | Lease, attempt as a token, dead jobs
db | From lesson 43 | A log with checksums, a torn end
switch | From lesson 30 | A server with asyncio
shield | From lesson 41 | Clients that try again, and may do so
```

:::tip[How to work]
The parts are small, 50 to 150 lines each. Build them in this order, and play with each one before you go on. If you get stuck in step 3, go back to step 1: nearly all mistakes in the server are really mistakes in the rules.
:::

## Prerequisites

- [A job queue](/programming/python/42-job-queue/), [Events and streams](/programming/python/43-streams/)
- [asyncio](/programming/python/30-asyncio/), [Living with failure](/programming/python/41-failure/)

Make the package first. All commands on this page run in `~/python`, the directory above it:

```bash norun
cd ~/python
mkdir -p jobsystem
touch jobsystem/__init__.py
```

## Step 1: the rules, without a network and without a disk

**The task:** a class `State` that knows all jobs. The special thing about it: it is split into two halves.

- **Commands** (`put`, `take`, `done`, ...) look, decide, and return an **event**: a small dictionary that says what has happened. They change nothing.
- **`apply(event)`** changes the state. It decides nothing, asks no clock, and rolls no dice.

Why the trouble? Because you can write the events down. After a crash, you read them all again, apply them in the same order, and are **exactly** where you were. That only works if `apply` always does the same for the same event.

```python title="jobsystem/state.py"
"""All jobs, and the rules. No network, no disk, no clock of its own."""

import heapq
from dataclasses import dataclass


@dataclass
class Job:
    id: int
    kind: str
    data: object
    key: str | None
    until: float
    state: str = "waiting"
    attempt: int = 0
    error: str | None = None


class State:
    """`until` means: not before (waiting), lent until (running), finished at (done)."""

    def __init__(self, lease=30.0, max_attempts=5, base=1.0):
        self.lease, self.max_attempts, self.base = lease, max_attempts, base
        self.jobs, self.keys, self.last_id = {}, {}, 0
        self.order = []

    # Commands: decide, and return (event or None, answer).

    def put(self, now, kind, data=None, key=None, delay=0):
        if key is not None and key in self.keys:
            return None, self.keys[key]
        id = self.last_id + 1
        return {"e": "put", "id": id, "kind": kind, "data": data, "key": key, "until": now + delay}, id

    def take(self, now):
        """Return an event for the job that has waited longest, or for one that must be given up."""
        while self.order and self.order[0][0] <= now:
            until, id = self.order[0]
            job = self.jobs.get(id)
            if job and job.until == until and job.state in ("waiting", "running"):
                if job.state == "running" and job.attempt >= self.max_attempts:
                    return {"e": "dead", "id": id, "error": job.error or "the worker disappeared"}, None
                return {"e": "take", "id": id, "until": now + self.lease}, id
            heapq.heappop(self.order)
        return None, None

    def _mine(self, id, attempt):
        job = self.jobs.get(id)
        return job if job and job.attempt == attempt and job.state == "running" else None

    def extend(self, now, id, attempt):
        if not self._mine(id, attempt):
            return None, False
        return {"e": "extend", "id": id, "until": now + self.lease}, True

    def done(self, now, id, attempt):
        job = self.jobs.get(id)
        if job and job.state == "done" and job.attempt == attempt:
            return None, True
        if not self._mine(id, attempt):
            return None, False
        return {"e": "done", "id": id, "until": now}, True

    def fail(self, now, id, attempt, error=""):
        if not self._mine(id, attempt):
            return None, False
        if attempt >= self.max_attempts:
            return {"e": "dead", "id": id, "error": error}, True
        return {"e": "fail", "id": id, "until": now + self.base * 2 ** (attempt - 1), "error": error}, True

    def revive(self, now, id):
        job = self.jobs.get(id)
        if not job or job.state != "dead":
            return None, False
        return {"e": "revive", "id": id, "until": now}, True

    # The other half: do what the event says, and nothing else.

    def apply(self, event):
        if event["e"] == "start":
            self.last_id = event["last_id"]
            return
        if event["e"] == "job":
            job = Job(**{name: value for name, value in event.items() if name != "e"})
            self.jobs[job.id] = job
            if job.key is not None:
                self.keys[job.key] = job.id
            if job.state in ("waiting", "running"):
                heapq.heappush(self.order, (job.until, job.id))
            return
        name, id = event["e"], event["id"]
        if name == "put":
            job = Job(id, event["kind"], event["data"], event["key"], event["until"])
            self.jobs[id] = job
            self.last_id = id
            if job.key is not None:
                self.keys[job.key] = id
        elif name == "forget":
            self.keys.pop(self.jobs.pop(id).key, None)
            return
        job = self.jobs[id]
        job.until = event.get("until", job.until)
        job.error = event.get("error", job.error)
        if name == "take":
            job.state, job.attempt = "running", job.attempt + 1
        elif name == "revive":
            job.state, job.attempt = "waiting", 0
        elif name in ("fail", "done", "dead"):
            job.state = {"fail": "waiting"}.get(name, name)
        if job.state in ("waiting", "running"):
            heapq.heappush(self.order, (job.until, id))

    # Looking.

    def next_due(self):
        return self.order[0][0] if self.order else None

    def counts(self):
        result = dict.fromkeys(("waiting", "running", "done", "dead"), 0)
        for job in self.jobs.values():
            result[job.state] += 1
        return result
```

Four details that are easily overlooked:

- **`start` and `job`** are two events that no command returns. They are a shortcut for step 2: "here is a finished job", in place of its whole history.
- **The heap contains old entries.** If a lease is extended, there are two entries for the job. Removing the old one would be slow. So it stays, and `take` notices that `until` no longer fits, and throws it away. This is called *lazy deletion*.
- **`done` twice is not an error.** If the answer to the first one got lost, the worker asks again, and gets `True` again.
- **An expired lease and a waiting job are the same thing** for `take`: a job whose time has come.

Try it, with a clock that you turn yourself:

```python title="try_state.py"
from jobsystem.state import State

state = State(lease=30, max_attempts=2, base=1)


def do(name, now, *arguments):
    event, answer = getattr(state, name)(now, *arguments)
    if event:
        state.apply(event)
    print(f"{now:>3} s  {name:<5} -> {answer!s:<6} {state.counts()}")


do("put", 0, "mail", {"to": "ana"}, "mail-ana")
do("put", 0, "mail", {"to": "ana"}, "mail-ana")
do("take", 1)
do("take", 2)
do("take", 31)
do("done", 32, 1, 1)
do("done", 33, 1, 2)
do("done", 34, 1, 2)
```

```text
  0 s  put   -> 1      {'waiting': 1, 'running': 0, 'done': 0, 'dead': 0}
  0 s  put   -> 1      {'waiting': 1, 'running': 0, 'done': 0, 'dead': 0}
  1 s  take  -> 1      {'waiting': 0, 'running': 1, 'done': 0, 'dead': 0}
  2 s  take  -> None   {'waiting': 0, 'running': 1, 'done': 0, 'dead': 0}
 31 s  take  -> 1      {'waiting': 0, 'running': 1, 'done': 0, 'dead': 0}
 32 s  done  -> False  {'waiting': 0, 'running': 1, 'done': 0, 'dead': 0}
 33 s  done  -> True   {'waiting': 0, 'running': 0, 'done': 1, 'dead': 0}
 34 s  done  -> True   {'waiting': 0, 'running': 0, 'done': 1, 'dead': 0}
```

At 32 seconds, the first worker comes back, whose lease has long run out. It has attempt 1, but attempt 2 is running: refused. This is the [token](/programming/python/42-job-queue/) that protects against the dead man.

## Step 2: the journal

**The task:** store events so that everything that was confirmed is there after a crash, and nothing else gets in its way.

What can the file look like after a power cut? Whole lines, and at the end perhaps half of one. That half one was never confirmed, so it may go. But a broken line in the **middle** is something quite different: then the disk is broken, and you must not simply carry on.

```python title="jobsystem/journal.py"
"""An append-only file of events. What `write` has confirmed survives a crash."""

import json
import os
import zlib
from pathlib import Path


class Damaged(Exception):
    """A line in the middle of the journal is broken."""


def pack(event):
    text = json.dumps(event, separators=(",", ":"))
    return f"{zlib.crc32(text.encode()):08x} {text}\n".encode()


def unpack(line):
    """Return the event, or None if the line is not whole."""
    checksum, _, text = line.rstrip(b"\n").partition(b" ")
    if not line.endswith(b"\n") or checksum != f"{zlib.crc32(text):08x}".encode():
        return None
    return json.loads(text)


def sync_directory(path):
    """Make sure that a new or renamed file name is on the disk as well."""
    number = os.open(path, os.O_RDONLY)
    try:
        os.fsync(number)
    finally:
        os.close(number)


class Journal:
    def __init__(self, directory):
        self.path = Path(directory) / "journal"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.file = None

    def read(self):
        """Return all events. A torn last line is cut off."""
        if not self.path.exists():
            return []
        lines = self.path.read_bytes().splitlines(keepends=True)
        events = [unpack(line) for line in lines]
        if events and events[-1] is None:
            os.truncate(self.path, sum(map(len, lines[:-1])))
            events.pop()
        if None in events:
            raise Damaged(f"{self.path}, line {events.index(None) + 1}")
        return events

    def rewrite(self, events):
        """Replace the journal by a shorter one with the same result. Afterwards, it is open for writing."""
        new = self.path.with_suffix(".new")
        with open(new, "wb") as file:
            file.writelines(map(pack, events))
            file.flush()
            os.fsync(file.fileno())
        os.replace(new, self.path)
        sync_directory(self.path.parent)
        self.file = open(self.path, "ab", buffering=0)

    def write(self, events):
        """Return only when everything is on the disk."""
        data = b"".join(map(pack, events))
        if self.file.write(data) != len(data):
            raise OSError("the disk is full")
        os.fsync(self.file.fileno())
```

**Why `rewrite`?** The journal grows forever: at least three lines per job (put, take, done). At each start, it is therefore replaced by a short one, which only contains the events that are needed for today's state. The old one stays in place until the new one is completely on the disk, and then `os.replace` exchanges the two in one step. That is the trick of [files that are never half](/programming/python/09-files-and-paths/).

`sync_directory` is a detail that even databases have got wrong: the *name* of a file is stored in the directory, and this has a `fsync` of its own.

## Step 3: the server

**The task:** a server on TCP. Each line is a question in JSON, each answer as well. Simple enough to try out with `nc`:

| Question | Answer |
| --- | --- |
| `{"do": "put", "kind": "mail", "data": {...}, "key": "a", "delay": 0}` | `{"ok": 1}` (the number) |
| `{"do": "take", "wait": 10}` | `{"ok": {"id": 1, "attempt": 1, "kind": "mail", "data": {...}, "key": "a"}}` or `{"ok": null}` |
| `{"do": "extend", "id": 1, "attempt": 1}` | `{"ok": true}`, or `false`: it is no longer yours |
| `{"do": "done", "id": 1, "attempt": 1}` | the same |
| `{"do": "fail", "id": 1, "attempt": 1, "error": "..."}` | the same |
| `{"do": "status"}`, `{"do": "dead"}`, `{"do": "revive", "id": 1}` | numbers, a list, `true` or `false` |
| Something wrong | `{"error": "..."}` |

With each change, one rule applies: **first the journal, then the answer.** But a `fsync` takes milliseconds on many disks. One per question would mean a few hundred per second at most. The way out is the same as in PostgreSQL: while one `fsync` is running, more questions arrive. They are collected, and **all of them together** get the next one. This is called *group commit*.

```scene
title Three questions, one fsync
a laptop 0,0 "till 1" "put"
b laptop 0,1.1 "till 2" "put"
c laptop 0,2.2 "worker" "done"
s server 55,1.1 "server" "state in memory"
d disk 100,1.1 "journal" "fsync is slow"
step The first question changes the memory, and is written. The disk is busy now. | a>s "put" blue; s>d "1 event" orange | hi a
step Two more questions arrive in the meantime. The memory knows them at once, but nobody gets an answer yet. | b>s "put" blue; c>s "done" blue | hi b,c
step The first fsync is finished. Till 1 gets its answer. | d>s "saved" green; s>a "ok" green | hi a
step The two that were waiting are written together, with one single fsync. | s>d "2 events" orange | hi d
step And both get their answers at the same time. | d>s "saved" green; s>b "ok" green; s>c "ok" green | hi b,c
```

**How does a question wait for a disk?** With a *future*. You know it from [thread pools](/programming/python/28-threads/), and asyncio has it as well. It is an empty box: one side waits for something to be in it, and the other side puts something in.

```python title="box.py"
import asyncio


async def question(name, box):
    print(name, "is waiting")
    print(name, "got:", await box)


async def main():
    box = asyncio.get_running_loop().create_future()
    task = asyncio.create_task(question("till 1", box))
    await asyncio.sleep(0.1)
    print("the disk is ready")
    box.set_result("saved")
    await task


asyncio.run(main())
```

```text
till 1 is waiting
the disk is ready
till 1 got: saved
```

`create_future()` makes the box, `await box` waits until it is filled, and `set_result(...)` fills it. In the server, each question puts a box into the list `pending`, and waits for it. The task `writer` takes the whole list, writes everything, and then fills all the boxes.

```python title="jobsystem/server.py"
"""The queue as a server. One JSON object per line, in both directions."""

import asyncio
import fcntl
import json
import logging
import math
import os
import signal
import time

from .journal import Journal
from .state import State

log = logging.getLogger("jobsystem")
KEEP_DONE = 86400
ALLOWED = {
    "put": {"kind": str, "data": object, "key": (str, type(None)), "delay": (int, float)},
    "extend": {"id": int, "attempt": int},
    "done": {"id": int, "attempt": int},
    "fail": {"id": int, "attempt": int, "error": str},
    "revive": {"id": int},
}


def depth(value):
    """Return how deeply lists and dictionaries are nested."""
    level, count = [value], 0
    while level:
        count += 1
        level = [inner for one in level if isinstance(one, (dict, list)) for inner in (one.values() if isinstance(one, dict) else one)]
    return count


class Server:
    def __init__(self, directory, **rules):
        self.state, self.journal = State(**rules), Journal(directory)
        self.pending, self.work = [], asyncio.Event()
        self.news = asyncio.Event()
        self.stopping = False

    def load(self):
        """Read the journal, and replace it by the shortest one with the same result."""
        now = time.time()
        for event in self.journal.read():
            self.state.apply(event)
        for job in list(self.state.jobs.values()):
            if job.state == "done" and job.until < now - KEEP_DONE:
                self.state.apply({"e": "forget", "id": job.id})
        self.journal.rewrite(self.snapshot())

    def snapshot(self):
        yield {"e": "start", "last_id": self.state.last_id}
        for job in self.state.jobs.values():
            yield {"e": "job", **vars(job)}

    async def commit(self, event):
        """Apply an event, and return only when it and all before it are on the disk."""
        if event:
            self.state.apply(event)
        saved = asyncio.get_running_loop().create_future()
        self.pending.append((event, saved))
        self.work.set()
        await saved

    async def writer(self):
        """Write everything that has gathered since the last time, with a single fsync."""
        while True:
            await self.work.wait()
            self.work.clear()
            batch, self.pending = self.pending, []
            try:
                if events := [event for event, _ in batch if event]:
                    await asyncio.to_thread(self.journal.write, events)
            except OSError as error:
                log.critical("cannot write the journal: %s", error)
                os._exit(1)
            for _, saved in batch:
                if not saved.done():
                    saved.set_result(None)

    async def take(self, wait):
        end = time.time() + wait
        while not self.stopping:
            event, id = self.state.take(time.time())
            if event:
                job = self.state.jobs[event["id"]]
                ticket = {"id": id, "attempt": job.attempt + 1, "kind": job.kind, "data": job.data, "key": job.key}
                await self.commit(event)
                if id:
                    return ticket
                continue
            now = time.time()
            if now >= end:
                break
            pause = min(end, self.state.next_due() or end) - now
            self.news.clear()
            try:
                async with asyncio.timeout(max(pause, 0.001)):
                    await self.news.wait()
            except TimeoutError:
                pass
        return None

    async def answer(self, question):
        name = question.pop("do", None)
        if name == "take":
            return await self.take(min(float(question.get("wait", 0)), 60))
        if name == "status":
            return self.state.counts()
        if name == "dead":
            return [vars(job) for job in self.state.jobs.values() if job.state == "dead"]
        if name not in ALLOWED:
            raise ValueError(f"unknown command {name!r}")
        for field, value in question.items():
            if field not in ALLOWED[name] or not isinstance(value, ALLOWED[name][field]) or isinstance(value, bool) and field != "data":
                raise ValueError(f"{name}: wrong field {field!r}")
        if not math.isfinite(question.get("delay", 0)):
            raise ValueError("put: wrong field 'delay'")
        if depth(question.get("data")) > 100:
            raise ValueError("put: the data is nested too deeply")
        event, result = getattr(self.state, name)(time.time(), **question)
        await self.commit(event)
        if event:
            self.news.set()
        return result

    async def client(self, reader, writer):
        try:
            while line := await reader.readline():
                try:
                    question = json.loads(line)
                    if not isinstance(question, dict):
                        raise ValueError("not an object")
                    result = {"ok": await self.answer(question)}
                except (ValueError, TypeError, RecursionError) as error:
                    result = {"error": str(error)}
                writer.write(json.dumps(result).encode() + b"\n")
                await writer.drain()
        except ValueError:
            writer.write(b'{"error": "the line is too long, 1 MB is allowed"}\n')
        except (ConnectionError, asyncio.CancelledError):
            pass
        finally:
            writer.close()

    async def run(self, port):
        self.lock = open(self.journal.path.with_suffix(".lock"), "w")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise OSError(f"another server is already working with {self.journal.path}") from None
        self.load()
        writer, stop = asyncio.create_task(self.writer()), asyncio.Event()
        for number in (signal.SIGTERM, signal.SIGINT):
            asyncio.get_running_loop().add_signal_handler(number, stop.set)
        server = await asyncio.start_server(self.client, "127.0.0.1", port, limit=1 << 20)
        log.info("ready on port %d with %s", port, self.state.counts())
        await stop.wait()
        self.stopping = True
        self.news.set()
        server.close()
        while self.pending:
            await asyncio.sleep(0.01)
        await asyncio.sleep(0.05)
        writer.cancel()
        server.close_clients()
```

Now the most important lines, one by one:

- **The lock comes before everything else.** `load` rewrites the journal. If somebody starts a second server on the same directory by mistake, it would exchange the file under the feet of the first one. That one would go on writing into a file that no longer has a name, and everything it confirms from then on would be gone after the next restart. `LOCK_NB` means: do not wait, fail at once. The operating system releases the lock when the process ends, no matter how.

- **`commit` applies first, and writes afterwards.** Is this not the wrong way round? The next question must already see the change, otherwise two workers get the same job. The **answer** only goes out after the `fsync`. If the server dies in between, nobody has learned anything about it.
- **`commit(None)`** for a repeated `put` with the same key. Nothing has changed, but perhaps the first one is still on its way to the disk. So this answer has to wait in line as well.
- **The ticket is made before `await`.** Afterwards, the job could already look different, since others have had their turn in between. After each `await`, ask yourself: is what I know still true?
- **`os._exit(1)` if the disk fails.** The memory now knows things that the disk does not. From here on, each answer would be a lie. Better to die, and to begin again from the journal.
- **`last_id` is in the snapshot,** since otherwise, after forgetting the newest job, its number would be given out again. Then an old worker could finish a new job.
- **`take` with `wait`:** the question stays open until something comes. So a worker does not have to ask ten times per second. This is called *long polling*.
- **If a worker dies while it is waiting,** the server does not notice, and gives it a job into the void. The lease collects it again. You see: there are cases that you do not have to handle, because a general one does it.
- **Whatever comes in is checked before it is applied,** since the journal never forgets. JSON in Python knows the value `NaN`, "not a number". It is a `float`, but each comparison with it is `False`. As a `delay`, it would stand at the top of the heap forever, and nobody would ever get a job again, not even after a restart. The same goes for data that is nested a thousand times: it could be stored, but not be written out again.
- **`127.0.0.1`:** there is no password here. Whoever can reach the port can store jobs. For several machines, see "Extend it".

## Step 4: client and worker

**The task:** a client that survives a restart of the server. And a worker that takes jobs, extends while it is working, and ends cleanly.

May the client simply repeat each question if the connection breaks? Go through them:

| Question | Sent twice |
| --- | --- |
| `put` with a key | Harmless, the number of the first one comes |
| `put` **without** a key | Two jobs. So the client thinks up a key itself |
| `take` | The first job lies in the void until its lease expires. Harmless, only slow |
| `done`, `fail`, `extend` | Protected by the attempt |

```python title="jobsystem/client.py"
"""Talk to the server, and survive its restarts."""

import json
import random
import socket
import time
import uuid


class Refused(Exception):
    """The server did not understand the question. Repeating does not help."""


class Client:
    def __init__(self, port, patience=30.0):
        self.port, self.patience = port, patience
        self.connection = None

    def ask(self, do, answer_within=10.0, **values):
        """Send a question until there is an answer, at most as long as our patience lasts."""
        line, end, pause = json.dumps({"do": do, **values}).encode() + b"\n", time.monotonic() + self.patience, 0.05
        while True:
            try:
                if self.connection is None:
                    self.connection = socket.create_connection(("127.0.0.1", self.port), timeout=5)
                    self.lines = self.connection.makefile("rb")
                self.connection.settimeout(answer_within)
                self.connection.sendall(line)
                answer = self.lines.readline()
                if not answer.endswith(b"\n"):
                    raise ConnectionError("the server has closed the connection")
                break
            except OSError:
                self.close()
                if time.monotonic() > end:
                    raise
                time.sleep(pause * random.uniform(0.5, 1))
                pause = min(pause * 2, 1)
        answer = json.loads(answer)
        if "error" in answer:
            raise Refused(answer["error"])
        return answer["ok"]

    def put(self, kind, data=None, key=None, delay=0):
        return self.ask("put", kind=kind, data=data, key=key or uuid.uuid4().hex, delay=delay)

    def take(self, wait=0):
        return self.ask("take", answer_within=wait + 10, wait=wait)

    def close(self):
        if self.connection:
            self.lines.close()
            self.connection.close()
            self.connection = None
```

After a time limit, the connection must be **closed**, not reused. Otherwise, the late answer to the old question comes, and is taken for the answer to the new one.

```python title="jobsystem/worker.py"
"""Take jobs and execute them, one after another."""

import logging
import signal
import threading

from .client import Client

log = logging.getLogger("jobsystem.worker")
TASKS = {}


def task(kind):
    """Register a function for one kind of job. It gets the data and a key that is unique for the job."""
    def register(function):
        TASKS[kind] = function
        return function
    return register


class Heart:
    """Extends the lease in the background for as long as the job is running."""

    def __init__(self, port, job, every):
        self.client, self.job, self.every = Client(port), job, every
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.beat, daemon=True)

    def beat(self):
        while not self.stop.wait(self.every):
            try:
                if not self.client.ask("extend", id=self.job["id"], attempt=self.job["attempt"]):
                    log.warning("job %d now belongs to somebody else", self.job["id"])
                    return
            except OSError as error:
                log.warning("cannot extend: %s", error)

    def __enter__(self):
        self.thread.start()

    def __exit__(self, *_):
        self.stop.set()


def execute(client, job, every):
    token = {"id": job["id"], "attempt": job["attempt"]}
    try:
        with Heart(client.port, job, every):
            TASKS[job["kind"]](job["data"], job["key"])
    except Exception as error:
        log.warning("job %d, attempt %d: %r", job["id"], job["attempt"], error)
        client.ask("fail", **token, error=repr(error)[:500])
    else:
        client.ask("done", **token)


def run(port, every=10.0):
    """Work until SIGTERM. The current job is always finished."""
    stop = threading.Event()
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, lambda *_: stop.set())
    client = Client(port, patience=5)
    while not stop.is_set():
        try:
            if job := client.take(wait=1):
                execute(client, job, every)
        except OSError as error:
            log.warning("no server: %s", error)
```

An **unknown kind of job** gives a `KeyError` in `execute`, and so `fail`. It tries again a few times, and then lies with the dead ones, where somebody finds it. This happens in practice if the producers were updated before the workers.

```python title="jobsystem/__main__.py"
"""python3 -m jobsystem serve | worker | put | status | dead | revive"""

import argparse
import asyncio
import importlib.util
import json
import logging
import sys

from . import worker
from .client import Client, Refused
from .server import Server


def main():
    parser = argparse.ArgumentParser(prog="jobsystem")
    parser.add_argument("--port", type=int, default=18054)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="run the server")
    serve.add_argument("directory")
    serve.add_argument("--lease", type=float, default=30)
    serve.add_argument("--max-attempts", type=int, default=5)
    serve.add_argument("--base", type=float, default=1, help="pause after the first failure, then doubled")
    work = commands.add_parser("worker", help="execute jobs")
    work.add_argument("tasks", help="a Python file with @task functions")
    work.add_argument("--every", type=float, default=10, help="extend the lease this often")
    put = commands.add_parser("put", help="store a job")
    put.add_argument("kind")
    put.add_argument("data", type=json.loads, nargs="?")
    put.add_argument("--key")
    put.add_argument("--delay", type=float, default=0)
    commands.add_parser("status")
    commands.add_parser("dead")
    commands.add_parser("revive").add_argument("id", type=int)
    args = parser.parse_args()
    logging.basicConfig(format="%(levelname)s %(message)s", level=logging.INFO)

    if args.command == "serve":
        asyncio.run(Server(args.directory, lease=args.lease, max_attempts=args.max_attempts, base=args.base).run(args.port))
        return 0
    if args.command == "worker":
        spec = importlib.util.spec_from_file_location("jobsystem_tasks", args.tasks)
        spec.loader.exec_module(importlib.util.module_from_spec(spec))
        worker.run(args.port, args.every)
        return 0
    client = Client(args.port, patience=3)
    try:
        if args.command == "put":
            print(client.put(args.kind, args.data, args.key, args.delay))
        else:
            print(json.dumps(client.ask(args.command, **({"id": args.id} if args.command == "revive" else {}))))
    except (OSError, Refused) as error:
        print(f"jobsystem: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

```bash
cat > tasks.py <<'END'
from jobsystem.worker import task

@task("mail")
def mail(data, key):
    if "@" not in data["to"]:
        raise ValueError(f"no address: {data['to']}")
    print("sent to", data["to"], flush=True)
END
python3 -m jobsystem serve store --base 0.1 --max-attempts 2 2> /dev/null & server=$!; sleep 0.5
python3 -m jobsystem put mail '{"to": "ana@example.com"}' --key mail-ana
python3 -m jobsystem put mail '{"to": "ben"}'
echo '{"do": "status"}' | nc -q 1 127.0.0.1 18054
python3 -m jobsystem worker tasks.py & worker=$!; sleep 1.5
kill $worker; wait $worker
python3 -m jobsystem status
kill -9 $server; sleep 0.2
python3 -m jobsystem serve store 2> /dev/null & server=$!; sleep 0.5
python3 -m jobsystem dead
kill $server; wait $server
wc -l store/journal; head -c 150 store/journal
```

```text
1
2
{"ok": {"waiting": 2, "running": 0, "done": 0, "dead": 0}}
sent to ana@example.com
WARNING job 2, attempt 1: ValueError('no address: ben')
WARNING job 2, attempt 2: ValueError('no address: ben')
{"waiting": 0, "running": 0, "done": 1, "dead": 1}
/bin/bash: line 17: 12694 Killed                  python3 -m jobsystem serve store --base 0.1 --max-attempts 2 2> /dev/null
[{"id": 2, "kind": "mail", "data": {"to": "ben"}, "key": "85f8ba9c4961435897546481d4d7b9f5", "until": 1798113508.471857, "state": "dead", "attempt": 2, "error": "ValueError('no address: ben')"}]
3 store/journal
48066efd {"e":"start","last_id":2}
6c93efbc {"e":"job","id":1,"kind":"mail","data":{"to":"ana@example.com"},"key":"mail-ana","until":1798113478.367426
```

After `kill -9`, the server knows everything that it knew before. Look at the last lines: that is your database.

## Step 5: chaos

Now the promise from the overview: *you may kill any part at any time*. This program stores 400 jobs, runs a server and four workers, and shoots at everything:

```python title="chaos.py"
import random
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path

from jobsystem.client import Client

PORT, COUNT, KILLS = 18055, 400, 40
room = Path(tempfile.mkdtemp())
(room / "tasks.py").write_text(f"""
import sqlite3, time
from contextlib import closing
from jobsystem.worker import task

@task("book")
def book(data, key):
    with closing(sqlite3.connect({str(room / "effects.db")!r}, timeout=20)) as db, db:
        db.execute("INSERT INTO attempts VALUES (?)", (key,))
    time.sleep(0.01)
    with closing(sqlite3.connect({str(room / "effects.db")!r}, timeout=20)) as db, db:
        db.execute("INSERT INTO effects VALUES (?, ?) ON CONFLICT DO NOTHING", (key, data["cents"]))
""")
with closing(sqlite3.connect(room / "effects.db")) as db, db:
    db.execute("PRAGMA journal_mode = WAL")
    db.execute("CREATE TABLE attempts (key TEXT)")
    db.execute("CREATE TABLE effects (key TEXT PRIMARY KEY, cents INTEGER)")


def start(*arguments):
    command = [sys.executable, "-m", "jobsystem", "--port", str(PORT), *map(str, arguments)]
    return subprocess.Popen(command, stderr=subprocess.DEVNULL)


COMMANDS = [("serve", room / "store", "--lease", 1, "--max-attempts", 100, "--base", 0.05)]
COMMANDS += [("worker", room / "tasks.py", "--every", 0.3)] * 4
parts = [start(*command) for command in COMMANDS]
client, dice = Client(PORT), random.Random(53)
begin, kills = time.monotonic(), 0
for number in range(COUNT):
    client.put("book", {"cents": number}, key=f"order-{number}")
    if number % 20 == 0:
        client.put("book", {"cents": number}, key=f"order-{number}")
while (counts := client.ask("status"))["done"] < COUNT:
    if time.monotonic() - begin > 80:
        break
    if kills < KILLS:
        victim = dice.randrange(len(parts))
        parts[victim].kill()
        parts[victim].wait()
        parts[victim] = start(*COMMANDS[victim])
        kills += 1
    time.sleep(0.1)
for part in parts[::-1]:
    part.send_signal(signal.SIGTERM)
print("exit codes after SIGTERM:", {part.wait(timeout=10) for part in parts})
with closing(sqlite3.connect(room / "effects.db")) as db:
    print(f"{kills} kills, {counts}")
    print("attempts:", db.execute("SELECT count(*) FROM attempts").fetchone()[0], f"for {COUNT} jobs")
    print("effects: ", *db.execute("SELECT count(*), sum(cents) FROM effects").fetchone(), "expected:", COUNT, sum(range(COUNT)))
```

```bash
python3 chaos.py
```

```text title="Example run"
exit codes after SIGTERM: {0}
40 kills, {'waiting': 0, 'running': 0, 'done': 400, 'dead': 0}
attempts: 410 for 400 jobs
effects:  400 79800 expected: 400 79800
```

Read the two last lines together. There were more attempts than jobs: some have been begun twice, since a worker was killed between beginning and "done". But each **effect** exists once, since the task uses the `key`.

This is the honest promise of every job system in the world: **at least once**, plus tasks that can cope with it. Whoever promises "exactly once" has hidden the second half somewhere.

## Step 6: how quick is it?

```python title="bench.py"
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

from jobsystem.client import Client

server = subprocess.Popen([sys.executable, "-m", "jobsystem", "--port", "18056", "serve", tempfile.mkdtemp(dir=".")], stderr=subprocess.DEVNULL)
try:
    for clients in (1, 8, 32):
        def many(_):
            client = Client(18056)
            for _ in range(2000 // clients):
                client.put("x")

        begin = time.perf_counter()
        with ThreadPoolExecutor(clients) as pool:
            list(pool.map(many, range(clients)))
        print(f"{clients:>3} clients: {2000 / (time.perf_counter() - begin):6,.0f} jobs per second")
finally:
    server.kill()
```

```bash
python3 bench.py
```

```text title="Example run"
  1 clients:  1,604 jobs per second
  8 clients:  4,826 jobs per second
 32 clients:  6,235 jobs per second
```

All of them with `fsync` for each confirmation. The more clients, the more of them share one: that is the group commit at work. With a single client, you see how long your disk needs.

## Step 7: check it

```bash norun
python3 ~/learn/labs/programming/python/53-project-job-system/check.py ~/python/jobsystem
```

Expected: `9 of 9 correct`. The check talks to your server over the network, in the language of the table in step 3. Inside, your program may look different, but three things are fixed. The directory contains exactly **one** file with content, the journal, with one event per line, and the texts in it can be read as they are (so it is not compressed). `dead` returns objects with at least `id` and `error`. And it understands:

```text title="Commands that are used"
python3 -m jobsystem --port P serve DIRECTORY --lease S --max-attempts N --base S
python3 -m jobsystem --port P worker TASKS.py --every S
```

It checks the rules one by one, a journal that is torn at the end, one that is broken in the middle (the server must refuse to start), 100 workers waiting at the same time, and chaos.

## Extend it

1. **Priorities:** urgent mails overtake the newsletter. What happens to the newsletter if there is always something urgent?
2. **Regular jobs:** "every night at 2". Who stores them, if three copies of the program are running?
3. **Several machines:** TLS and a password. Then: what if the server itself burns?
4. **A web page** with the numbers, the dead ones, and a button "again".

<details>
<summary>Hints</summary>

1. The heap gets `(until, -priority, id)`, but then the time still comes first. Rather one heap per priority. Against starving: every tenth job comes from the lowest one.
2. Everybody stores it, with the key `report-2027-03-12`. Only the first one counts. No leader is necessary.
3. `asyncio.start_server(..., ssl=context)`, and `{"do": "login", "token": ...}` as the first question. If the machine burns, its disk does as well: then each event must go to a second machine **before** the answer. You have arrived at [several machines](/programming/python/44-several-machines/).
4. [FastAPI](/programming/python/36-web-services/), which talks to the server through `Client`. The button needs a login, and it must not be a `GET`.

</details>

## Break-fix scenario

Time limit: 30 minutes. In the lab directory is `broken.py`, a small queue with a journal. It is "switched off" in the middle, and started again.

```bash norun
python3 broken.py
```

**What Lena reports:** "After a power cut, one confirmed job was missing. And another one did not start again, although its worker was dead."

The right output:

```text title="Example run"
after the restart: ['mail 1', 'mail 2', 'mail 3']
later, taken again: mail 1
```

<details>
<summary>Solution</summary>

1. `put` returns the number **before** the event is in the file: it only lies in the buffer of Python, and dies with the process. After `write`: `flush()`, and `os.fsync(file.fileno())`. Only then `return`.
2. `take` writes `{"e": "take"}` into the journal, but without the end of the lease. When reading it again, the job is "running" without an end. Store `until` in the event, and use it in `apply`. The rule: **everything that a decision depends on belongs in the event.**

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 7 of 8 before you go on.

```quiz
? Which function waits until the data is really on the disk? `os.____`
= fsync
~ fsync()
! `write` and `flush` only hand it over to Linux.

? Why must `apply` not look at the clock?
- It would be too slow
+ After a restart, the same events must lead to the same state
- `time.time()` is not precise
! The time is in the event.

? The last line of the journal is torn. What does the server do?
+ It cuts it off and goes on, since it was never confirmed
- It refuses to start
- It throws the whole journal away
! A broken line in the middle is something else.

? What does group commit mean?
- Several jobs are executed at the same time
+ One fsync serves all changes that have gathered
- All workers confirm together
! So throughput rises with the number of clients.

? The connection breaks after `put`. May the client send it again?
- No, never
+ Yes, if there is a key in it
- Yes, always
! Otherwise there are two jobs.

? The journal cannot be written, the disk is full. What does the server do?
- It goes on in memory, and writes later
+ It ends itself
- It deletes old jobs
! Otherwise it confirms things that are gone after the next restart.

? The worker is killed after the mail has gone out, but before `done`. What happens?
- The job is lost
+ It is executed a second time
- Nothing, the server knows that it was sent
! At least once. The task must be able to cope with it, through the key.

? Why is the journal rewritten at the start?
+ It would grow forever otherwise
- To check the checksums
- Because `fsync` demands it
! Only what is needed for today's state remains.
```

## Oral questions

1. *How does a server make sure that confirmed data survives?* Strong answer: journal before the answer, fsync, torn end, checksum, replay, snapshot. ([Step 2](#step-2-the-journal), [Step 3](#step-3-the-server))
2. *Explain "at least once".* Strong answer: lease, crash between effect and confirmation, attempt as a token, idempotent task. ([Step 5](#step-5-chaos))
3. *Why are commands and events separated?* Strong answer: decision once, repetition as often as needed, deterministic, testable without disk. ([Step 1](#step-1-the-rules-without-a-network-and-without-a-disk))
4. *How would you test such a system?* Strong answer: rules with a fake clock, broken files, killing at random, comparing effects, at least hundreds of times. ([Step 5](#step-5-chaos))

## Primary sources

- [asyncio: streams](https://docs.python.org/3/library/asyncio-stream.html)
- [PostgreSQL: reliability and the write-ahead log](https://www.postgresql.org/docs/current/wal.html)
- [Redis: persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
- [Files are hard, on fsync and its traps](https://danluu.com/file-consistency/)

```next
You have built a system that somebody can shoot at. Most people who use such systems every day have never seen one from the inside.
The seven machines on which it all runs were set up by hand, though. Each a little differently, by different people, in different moods. Then web3 breaks.
/programming/python/54-project-configuration-tool/ | Project: configuration tool
```
