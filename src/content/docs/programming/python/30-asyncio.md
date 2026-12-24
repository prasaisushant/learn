---
title: asyncio
description: Thousands of waiting tasks in a single thread. The event loop, coroutines, task groups, timeouts, cancelling, limits, streams, and a loop that you build yourself.
sidebar:
  label: asyncio
  order: 30
---

*Tested with Python 3.14.6 and httpx 0.29 on Linux. Time: about 110 minutes with the lab.*

```story
New: at the Blue Cup, you order at the counter, and get a small plastic disc. You sit down. When your coffee is ready, the disc hums.
Before, there was a queue in front of the counter. Now, 60 guests are waiting, and one barista serves all of them without running. The barista never waits. Whoever has a humming disc is next.
Sam looks at the disc for a long time. "That is only one person. How can it be faster than with four?"
```

```guess
? A program with one single thread should keep 10,000 connections open. Is that possible?
- No, each connection needs its own thread
- Only with 10,000 cores
+ Yes, if it never stops to wait for a single one
! For the operating system, 10,000 open connections are only a list. The program asks: "Which of them has something new?" Then it works on those, one after the other, and asks again.
```

## The basics first

### `async` and `await`

```python title="hello_async.py"
import asyncio
import time


async def ask(server):
    await asyncio.sleep(0.5)
    return f"{server} is fine"


async def main():
    start = time.perf_counter()
    print(await ask("beans"))
    print(await ask("web1"))
    print(f"{time.perf_counter() - start:.1f} s")


asyncio.run(main())
```

```text
beans is fine
web1 is fine
1.0 s
```

1. **`async def`** makes a function that can pause. It is called a **coroutine**.
2. **`await`** means: "I have to wait here. Meanwhile, somebody else may go on." You may write it only inside of `async def`.
3. `asyncio.sleep` is the sleep that lets others go on. It stands for the network again.
4. `asyncio.run(main())` starts everything. It stands once in the program, at the very end. **Inside** of an `async def`, there is already a loop, so you write `await f()`. A second `asyncio.run` there fails with `asyncio.run() cannot be called from a running event loop`.

But it took a whole second! Of course: nobody else was there who could have gone on. `await` alone does nothing at the same time. It only **allows** it.

### Several at once

```python title="group.py"
import asyncio
import time


async def ask(server):
    await asyncio.sleep(0.5)
    return f"{server} is fine"


async def main():
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(ask(server)) for server in ["beans", "web1", "web2", "db1"]]
    for task in tasks:
        print(task.result())
    print(f"{time.perf_counter() - start:.1f} s")


asyncio.run(main())
```

```text
beans is fine
web1 is fine
web2 is fine
db1 is fine
0.5 s
```

- `create_task` starts a coroutine **beside** the others. Such a running coroutine is called a **task**. It is the plastic disc.
- `asyncio.TaskGroup()` holds tasks together. At the end of the `async with` block, all of them are finished. No task gets lost. This idea has a name, **structured concurrency**: no task lives longer than the block in which it was started.

### One barista

```scene
title One thread, three guests
l person 50,0 "event loop" "the barista"
a person 0,1 "task 1"
b person 50,1 "task 2"
c person 100,1 "task 3"
step Task 1 runs until its first await. It has asked something, and now has to wait. | l>a "run" blue | hi a
step So the loop goes on to task 2, and then to task 3. Each one runs until its await. | l>b "run" blue ; l>c "run" blue | hi b,c
step Now all three wait. The loop asks the operating system: who has got an answer? | | hi l
step Task 3 has. It goes on, exactly behind its await. | l>c "go on" green | hi c
step Task 1 calculates for two seconds without an await. Now all the others are stuck. | l>a "run" red | hi a
```

The barista is the **event loop**. It always lets **one** task run, and only gets it back at an `await`. That is the great difference from threads: nobody is interrupted in the middle. A task gives the turn away itself. Everything good and everything bad about `asyncio` follows from this sentence.

### The most important mistake

```python title="blocked.py"
import asyncio
import time


async def heartbeat():
    for _ in range(3):
        print("  still here")
        await asyncio.sleep(0.1)


async def bad():
    time.sleep(0.5)
    print("bad is finished")


async def main():
    async with asyncio.TaskGroup() as group:
        group.create_task(heartbeat())
        group.create_task(bad())


asyncio.run(main())
```

```text
  still here
bad is finished
  still here
  still here
```

`time.sleep` does not know the disc. It stands at the counter and blocks **everybody**. The same is true of `requests.get`, `subprocess.run`, `psycopg.connect`, reading a huge file, and long calculations. In a coroutine, everything that takes long needs a variant with `await`.

:::tip[First visit?]
Remember three words: `async def`, `await`, `TaskGroup`. Read "Not too many at once" and "Timeouts and cancelling", then do the lab. "Build a loop yourself" is a treat for a quiet evening.
:::

## Why this matters

A service answered in 20 milliseconds, for months. Then somebody added a harmless line for a report: `requests.get(...)`, in a function with `async`. Once a minute, this line waited two seconds for a slow partner.

In these two seconds, the service answered **nobody**: 3,000 connections, one thread, and it was standing at the counter. The health check failed as well. So Kubernetes ended the pod, the others got more work, and one after the other failed. The line had passed all the tests.

## Objectives

After this page you can:

- explain what an event loop does, and when it changes tasks
- run many tasks with `TaskGroup`, with a limit and with timeouts
- cancel tasks, and clean up correctly
- recognise blocking calls, and move them away
- read and write over the network with streams, and with httpx
- look into a running program
- build a small event loop

## Prerequisites

- [Threads and the GIL](/programming/python/28-threads/) for the comparison
- [Generators](/programming/python/12-generators/), at least for the part "Build a loop yourself"
- [HTTP and APIs](/programming/python/25-http-and-apis/) for the example with httpx

## Mental model

```mermaid
flowchart TB
  R["list of tasks<br/>that can go on"] --> T["take one,<br/>run it until its next await"]
  T --> R
  R -->|"the list is empty"| O["ask the operating system:<br/>which connection has data,<br/>which time is over?"]
  O --> R
```

That is really all. The operating system can watch thousands of connections with one call (`epoll` on Linux), and only says which of them have something new.

## In depth

### Calling is not running

```python title="forgotten.py"
import asyncio


async def save():
    print("saved")


async def main():
    save()
    print("type:", type(save()).__name__)


asyncio.run(main())
```

```text title="Example run"
/home/mira/python/forgotten.py:9: RuntimeWarning: coroutine 'save' was never awaited
  save()
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
/home/mira/python/forgotten.py:10: RuntimeWarning: coroutine 'save' was never awaited
  print("type:", type(save()).__name__)
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
type: coroutine
```

`save()` runs nothing. It creates a coroutine object, a recipe that nobody cooks. "saved" is never printed. The warning **`was never awaited`** always means: an `await` or a `create_task` is missing. In your tests, let it count as an error: `filterwarnings = ["error"]` in the settings of pytest.

There are three ways to run a coroutine:

| Call | Meaning |
| --- | --- |
| `await f()` | Run it now, and wait for the result. One after the other |
| `group.create_task(f())` | Start it beside the others, and belong to the group |
| `asyncio.create_task(f())` | Start it beside the others, and belong to nobody. Keep the task in a variable, or Python may throw it away while it is running |

Prefer the group. With the third way, errors get lost easily, as with threads. The only trace is the message **`Task exception was never retrieved`** in the log: a task has failed, and nobody has asked for its result. It appears only when Python throws the task away. If a list still holds the task, it does not appear at all.

**A coroutine is used up after one `await`.** A task is not:

```python title="twice.py"
import asyncio


async def ask():
    return "fine"


async def main():
    task = asyncio.create_task(ask())
    print(await task, await task)
    recipe = ask()
    print(await recipe)
    try:
        await recipe
    except RuntimeError as error:
        print("ERROR", error)


asyncio.run(main())
```

```text
fine fine
fine
ERROR cannot reuse already awaited coroutine
```

This is why `functools.lru_cache` does not work with an `async def`. It saves the coroutine and not the result, and the second caller gets a used one.

### If one fails

```python title="group_error.py"
import asyncio


async def ask(server, seconds, fail=False):
    try:
        await asyncio.sleep(seconds)
    except asyncio.CancelledError:
        print(server, "was cancelled")
        raise
    if fail:
        raise ConnectionError(f"{server}: no route")
    print(server, "is fine")


async def main():
    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(ask("beans", 0.1))
            group.create_task(ask("web1", 0.2, fail=True))
            group.create_task(ask("web2", 5))
    except* ConnectionError as errors:
        print("failed:", errors.exceptions)


asyncio.run(main())
```

```text
beans is fine
web2 was cancelled
failed: (ConnectionError('web1: no route'),)
```

**All or nothing:** if one task fails, the group cancels all others, waits until they have cleaned up, and raises the errors together as an `ExceptionGroup`. `except*` with a star takes out those that fit. This is right if the parts belong together.

For a report about 200 servers, it is wrong. There, one dead server must not stop the others. Then catch the error **inside** the task, and return it as a result. The worked example shows this.

You will also often see `await asyncio.gather(a(), b())`. It returns the results as a list, in the order in which **you** named them, no matter who was finished first. If one fails, the others go on **without anybody waiting for them**, unless you write `return_exceptions=True`. Then the errors stand in the list, like results. The group is the newer and safer way.

And if you want to use each result as soon as it is there? For this, there is `asyncio.as_completed`:

```python title="as_they_come.py"
import asyncio


async def ask(server, seconds):
    await asyncio.sleep(seconds)
    if server == "web2":
        raise ConnectionError("no route")
    return "fine"


async def main():
    tasks = [
        asyncio.create_task(ask("beans", 0.3), name="beans"),
        asyncio.create_task(ask("web2", 0.1), name="web2"),
        asyncio.create_task(ask("web1", 0.2), name="web1"),
    ]
    async for task in asyncio.as_completed(tasks):
        try:
            print(task.get_name(), "->", await task)
        except ConnectionError as error:
            print(task.get_name(), "-> ERROR", error)


asyncio.run(main())
```

```text
web2 -> ERROR no route
web1 -> fine
beans -> fine
```

The loop gives you the tasks in the order in which they are finished. You still write `await task`: it does not wait any more, but gives you the result, or raises the error. If you leave the loop early, the other tasks go on. Then cancel each one with `task.cancel()`, and wait until they have cleaned up, with `await asyncio.gather(*tasks, return_exceptions=True)`.

### Not too many at once

10,000 tasks are cheap for you. For the other side, they are an attack. A **semaphore** is a doorman who lets only so many in at the same time:

```python title="limit.py"
import asyncio
import time

inside = most = 0


async def ask(number, door):
    global inside, most
    async with door:
        inside += 1
        most = max(most, inside)
        await asyncio.sleep(0.01)
        inside -= 1
    return number


async def main():
    door = asyncio.Semaphore(100)
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        for number in range(10_000):
            group.create_task(ask(number, door))
    print(f"most at the same time: {most}, {time.perf_counter() - start:.1f} s")


asyncio.run(main())
```

```text title="Example run"
most at the same time: 100, 1.2 s
```

Ten thousand tasks, one thread. If even the list of tasks becomes too large, take an `asyncio.Queue(maxsize=...)` with a fixed number of workers, exactly as with [threads](/programming/python/28-threads/#queues-hand-over-instead-of-sharing).

**And races?** `inside += 1` needs no lock here: there is no `await` in this line, so nobody can come in between. But this is only true **between two awaits**. "Look, `await`, act" is the last cake again. For that, there is `asyncio.Lock`.

### Timeouts and cancelling

```python title="cancel.py"
import asyncio


async def work():
    print("connection open")
    try:
        await asyncio.sleep(10)
    finally:
        print("connection closed")


async def main():
    try:
        async with asyncio.timeout(0.2):
            await work()
    except TimeoutError:
        print("took too long")

    task = asyncio.create_task(work())
    await asyncio.sleep(0.1)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("cancelled:", task.cancelled())


asyncio.run(main())
```

```text
connection open
connection closed
took too long
connection open
connection closed
cancelled: True
```

Something that threads cannot do: **a task can be ended from outside**. `cancel()` raises a `CancelledError` in the task, at exactly the `await` where it is waiting. So `finally` and `async with` clean up as usual. `asyncio.timeout` uses the same mechanism, and makes a `TimeoutError` of it.

The rules:

1. **Clean up with `finally`,** or with `async with`.
2. **Never swallow a `CancelledError`.** If you catch it, `raise` it again. Otherwise, the task lives on, and whoever cancelled it waits forever. It is no `Exception`, but a `BaseException`, so `except Exception` leaves it alone. A bare `except:` does not.
3. A task can only be cancelled at an `await`. If it calculates, nothing happens.
4. With `asyncio.timeout`, you can limit a whole **block**, with several calls in it. For the time of an entire request, this is better than a timeout for each call. In older programs, you see `await asyncio.wait_for(work(), timeout=0.2)`, which does the same for a single call.
5. **Keep the cleaning short.** An `await` in a `finally` works normally after a cancellation. But if a second `cancel()` comes, for example since the whole program is ending, it interrupts the cleaning, too. And as long as you clean up, everybody else waits. Put an `asyncio.timeout` around it.

**Some things must not be cancelled in the middle,** such as saving a payment. `asyncio.shield` stands in front of a task: whoever waits is cancelled, and the task itself goes on:

```python title="shield.py"
import asyncio


async def save():
    await asyncio.sleep(0.2)
    print("payment saved")


async def main():
    saving = asyncio.create_task(save())
    try:
        async with asyncio.timeout(0.1):
            await asyncio.shield(saving)
    except TimeoutError:
        print("the guest is not waiting any longer")
    await saving


asyncio.run(main())
```

```text
the guest is not waiting any longer
payment saved
```

Keep the task in a variable, as here, and wait for it at some point. The shield does not protect against the end of the program: `asyncio.run` cancels everything that is still running.

### When something blocks

If there is no variant with `await`, put the call into a thread:

```python title="to_thread.py"
import asyncio
import time


def old_library(number):
    time.sleep(0.3)
    return number * 2


async def main():
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(asyncio.to_thread(old_library, n)) for n in range(4)]
    print([task.result() for task in tasks], f"{time.perf_counter() - start:.1f} s")


asyncio.run(main())
```

```text
[0, 2, 4, 6] 0.3 s
```

`asyncio.to_thread` lends a thread from a small pool. Calculating work belongs in processes: `await asyncio.get_running_loop().run_in_executor(process_pool, f, x)`.

**And the other direction?** Sometimes a thread wants to tell the loop something, for example a library that calls your function from its own thread. The tools of asyncio, such as `asyncio.Queue`, are **not** made for several threads. There is exactly one door into the loop from outside, `loop.call_soon_threadsafe`:

```python title="from_a_thread.py"
import asyncio
import threading
import time


def sensor(loop, readings):
    """Runs in a thread of its own, and knows nothing about async."""
    for degrees in (91, 93, 96):
        time.sleep(0.05)
        loop.call_soon_threadsafe(readings.put_nowait, degrees)
    loop.call_soon_threadsafe(readings.shutdown)


async def main():
    readings = asyncio.Queue()
    loop = asyncio.get_running_loop()
    threading.Thread(target=sensor, args=(loop, readings)).start()
    while True:
        try:
            print("reading:", await readings.get())
        except asyncio.QueueShutDown:
            break


asyncio.run(main())
```

```text
reading: 91
reading: 93
reading: 96
```

`call_soon_threadsafe(function, arguments...)` says to the loop: "Please call this yourself, as soon as you have time." The function and its arguments are separated by a comma, as with `submit`. If the thread wants to run a whole coroutine and wait for its result, there is `asyncio.run_coroutine_threadsafe(coroutine, loop).result()`.

To start **other programs** without blocking the loop, there is `asyncio.create_subprocess_exec`:

```python title="programs.py"
import asyncio
from asyncio.subprocess import PIPE


async def run(*command, limit):
    """Run a program. Return exit code and output, or raise a TimeoutError."""
    process = await asyncio.create_subprocess_exec(*command, stdout=PIPE, stderr=PIPE)
    try:
        async with asyncio.timeout(limit):
            out, _err = await process.communicate()
        return process.returncode, out.decode().strip()
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


async def main():
    print(await run("echo", "hello", limit=1))
    try:
        await run("sleep", "60", limit=0.2)
    except TimeoutError:
        print("sleep took too long, and was killed")


asyncio.run(main())
```

```text
(0, 'hello')
sleep took too long, and was killed
```

It is like `subprocess.run` from the page about [other programs](/programming/python/23-other-programs/), in single steps. You must do the cleaning yourself: without the `finally`, the program would go on running after a timeout.

**How do you find such a call?** With `asyncio.run(main(), debug=True)`, or the environment variable `PYTHONASYNCIODEBUG=1`. Then Python reports everything that has held the loop for longer than 0.1 seconds:

```bash norun
PYTHONASYNCIODEBUG=1 python3 blocked.py
```

```bash hidden
PYTHONASYNCIODEBUG=1 python3 blocked.py 2>&1 | grep Executing | sed -E 's/ result=.*( took.*)/ ...>\1/'
```

```text title="Example run: the interesting line, shortened"
Executing <Task finished name='Task-3' coro=<bad() done, defined at /home/mira/python/blocked.py:11> ...> took 0.501 seconds
```

### `async with` and `async for`

A `with` whose beginning or end must wait, such as opening a connection, is an `async with`. A loop in which each step must wait is an `async for`. You write both kinds as in the pages about [errors](/programming/python/10-errors/) and [generators](/programming/python/12-generators/), only with `async` in front:

```python title="async_tools.py"
import asyncio
from contextlib import asynccontextmanager


@asynccontextmanager
async def connection(name):
    await asyncio.sleep(0.01)
    print("open", name)
    try:
        yield name.upper()
    finally:
        await asyncio.sleep(0.01)
        print("close", name)


async def pages(count):
    for number in range(1, count + 1):
        await asyncio.sleep(0.01)
        yield f"page {number}"


async def main():
    async with connection("shop") as shop:
        async for page in pages(2):
            print(shop, page)
        print([page async for page in pages(3)])


asyncio.run(main())
```

```text
open shop
SHOP page 1
SHOP page 2
['page 1', 'page 2', 'page 3']
close shop
```

httpx offers the same methods as in the page about HTTP, only with `await`. `shop_api.py` is the shop from the lab of that page:

```python title="async_shop.py"
import asyncio

import httpx


async def main():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=5) as client:
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(client.get("/status")) for _ in range(20)]
        print({task.result().status_code for task in tasks}, len(tasks))


asyncio.run(main())
```

```text title="Example run"
{200} 20
```

For PostgreSQL, there is `psycopg.AsyncConnection`, for web services FastAPI. The older `aiohttp` is another widespread HTTP library.

### Streams: speak with the network directly

A server that keeps thousands of connections is ten lines long:

```python title="echo.py"
import asyncio


async def serve(reader, writer):
    async for line in reader:
        writer.write(b"you said: " + line)
        await writer.drain()
    writer.close()


async def guest(port, number):
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(f"hello from {number}\n".encode())
    await writer.drain()
    async with asyncio.timeout(20):
        answer = await reader.readline()
    writer.close()
    return answer.decode().strip()


async def main():
    async with await asyncio.start_server(serve, "127.0.0.1", 0, backlog=500) as server:
        port = server.sockets[0].getsockname()[1]
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(guest(port, n)) for n in range(400)]
        print(len(tasks), "guests, the last one:", tasks[-1].result())


asyncio.run(main())
```

```text
400 guests, the last one: you said: hello from 399
```

1. `await asyncio.start_server(...)` opens the port, and gives you a server. `async with` in front of it closes the server at the end. These are two steps in one line: first wait for the server, then use it as a frame.
2. The server calls `serve` for each new connection, in a task of its own. `reader` and `writer` are its two directions.
3. Port 0 means: choose a free one. Which one was it? `server.sockets[0].getsockname()` gives address and port of the open socket as a tuple, and `[1]` is the port. `backlog=500` is the number of guests who may wait at the door until the server lets them in.
4. `writer.write` only puts bytes into a buffer. **`await writer.drain()`** waits if the other side does not read fast enough. Without it, a slow guest fills up your memory. This is backpressure again.
5. A real server also needs a timeout for reading, a limit for the length of a line, and a limit for the number of connections. By default, a line may have 64 KiB.

### Stop cleanly

If Kubernetes or systemd wants to end your service, it sends `SIGTERM`. In asyncio, you can turn it into something that a task can wait for:

```python title="graceful.py"
import asyncio
import os
import signal


async def worker(stop):
    number = 0
    while not stop.is_set():
        number += 1
        await asyncio.sleep(0.1)
        print("finished job", number)


async def main():
    stop = asyncio.Event()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, stop.set)
    async with asyncio.TaskGroup() as group:
        group.create_task(worker(stop))
        await asyncio.sleep(0.25)
        os.kill(os.getpid(), signal.SIGTERM)
    print("everything is closed, goodbye")


asyncio.run(main())
```

```text
finished job 1
finished job 2
finished job 3
everything is closed, goodbye
```

The signal arrived in the middle of job 3, and it was finished first. Ctrl+C is already built in: `asyncio.run` cancels the main task, so all the `finally` blocks run.

### Look into a running program

Since Python 3.14, you can look from outside into any running program with asyncio:

```bash norun
sudo python3 -m asyncio pstree 4711
```

```text title="Example run, paths shortened"
└── (T) Task-1
    └──  main tool.py:4
        └──  TaskGroup.__aexit__ asyncio/taskgroups.py:72
            └──  TaskGroup._aexit asyncio/taskgroups.py:121
                ├── (T) ask beans
                │   └──  f tool.py:2
                │       └──  sleep asyncio/tasks.py:704
                └── (T) ask web1
                    └──  f tool.py:2
                        └──  sleep asyncio/tasks.py:704
```

It draws a tree of all tasks: who is waiting for whom, and in which line. `(T)` marks a task with its name, and below it, you see the coroutines, from the outside to the inside. Here, both tasks are waiting in a `sleep`. The lines with `__aexit__` belong to Python itself: this is the end of an `async with` block, so `main` is standing at the end of its group, and waits for the two. `ps` instead of `pstree` gives a table. `sudo` is needed because looking into the memory of another process is a special right. Nothing has to be prepared for this in the program. Give your tasks names (`create_task(..., name="ask beans")`), and you will be grateful at three in the morning.

Inside the program, `asyncio.all_tasks()` gives the set of all tasks. A useful value for monitoring is the **delay of the loop**: a task sleeps for one second again and again, and measures by how much longer it took. If this is more than some milliseconds, something is blocking.

### Build a loop yourself

What is an event loop inside? You know [generators](/programming/python/12-generators/): functions that pause at `yield`, and go on with `next`. More is not needed:

```python title="small_loop.py"
import heapq
import time


def sleep(seconds):
    yield time.monotonic() + seconds


def ask(server, seconds):
    print("asking", server)
    yield from sleep(seconds)
    print("answer from", server)


def run(tasks):
    waiting = [(0, number, task) for number, task in enumerate(tasks)]
    while waiting:
        wake_at, number, task = heapq.heappop(waiting)
        time.sleep(max(0, wake_at - time.monotonic()))
        try:
            heapq.heappush(waiting, (next(task), number, task))
        except StopIteration:
            pass


start = time.monotonic()
run([ask("beans", 0.3), ask("web1", 0.1), ask("web2", 0.2)])
print(f"{time.monotonic() - start:.1f} s")
```

```text
asking beans
asking web1
asking web2
answer from web1
answer from web2
answer from beans
0.3 s
```

1. A task is a generator. With `yield`, it says: "Wake me at this time."
2. `heapq` keeps a list in which the smallest entry always comes first: whoever has to be woken next. The `number` decides when two have the same time.
3. `run` sleeps until then, lets the task go on with `next`, and sorts it in again. `StopIteration` means: finished.
4. **`yield from` is the `await`** of this small world. In fact, `await` was made from it. The real loop waits for connections as well, with `select`, but the heart is the same.

`time.sleep` appears only once, in the loop itself. This is the whole difference between waiting and letting others go on.

```fact
The number 10,000 has a name of its own.
In 1999, a web page asked how a single server can serve 10,000 guests at once: "the C10K problem". At that time, a thread or process per guest was usual, and computers collapsed under it. The answers of that time, `epoll` and event loops, are today in nginx, Node.js, Redis and in your ten lines above. In 2012, the engineers of WhatsApp reported more than 2 million connections on one server.
```

## Worked example

**Problem:** the morning check should ask 1,000 devices: cash registers, ovens, scales. At most 100 at the same time, at most one second for each, and one retry. The report names everybody.

1. **1,000 waiting things:** possible with threads, comfortable with asyncio.
2. **One dead device must not stop the others.** So the task catches its errors and returns them.
3. **The time limit** is around the call, and not around the waiting for the doorman. Otherwise, devices at the end of the queue would fail without having been asked.

```python title="devices.py"
import asyncio
import time

failed_once = set()


async def ask(number):
    """Stands for a network call. Every 100th device is dead, every 50th fails at first."""
    if number % 100 == 0:
        await asyncio.sleep(3600)
    await asyncio.sleep(0.05)
    if number % 50 == 0 and number not in failed_once:
        failed_once.add(number)
        raise ConnectionError("connection reset")
    return "fine"


async def check(number, door, *, attempts=2, limit=1.0):
    """Ask one device. Always return a text, never raise an OSError."""
    for attempt in range(1, attempts + 1):
        try:
            async with door, asyncio.timeout(limit):
                return await ask(number)
        except OSError as error:
            problem = str(error) or f"no answer within {limit} s"
    return f"ERROR {problem}"


async def main():
    door = asyncio.Semaphore(100)
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        tasks = {n: group.create_task(check(n, door)) for n in range(1, 1001)}
    results = {number: task.result() for number, task in tasks.items()}
    bad = {number: text for number, text in results.items() if text != "fine"}
    print(f"{len(results)} asked, {len(bad)} bad, {time.perf_counter() - start:.1f} s")
    print("first two:", list(bad.items())[:2])


asyncio.run(main())
```

```text title="Example run"
1000 asked, 10 bad, 2.5 s
first two: [(100, 'ERROR no answer within 1.0 s'), (200, 'ERROR no answer within 1.0 s')]
```

`async with door, asyncio.timeout(limit)`: first through the door, and only then does the clock start. `TimeoutError` is an `OSError` and has no text of its own, therefore the `or`. In turn, it would have taken more than a minute.

## Demo lab

Files are in
[`labs/programming/python/30-asyncio`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/30-asyncio).

Write `many.py` with two coroutines that you can really use:

1. `ask_all(names, ask, *, limit=10, timeout=1.0)` awaits `ask(name)` for each name, and returns `(results, errors)`, two dictionaries in the order of `names`. `errors` contains the exceptions.
2. At most `limit` calls run at the same time. Each one has `timeout` seconds. The waiting for its turn does not count.
3. Every `Exception` from `ask` ends up in `errors`, and does not disturb the others. A timeout appears as a `TimeoutError`.
4. If `ask_all` itself is cancelled, all running calls are cancelled, too, and `ask_all` ends with `CancelledError`.
5. `first(calls)` gets a list of coroutines, starts all of them, and returns the result of the first one that is **successful**. It cancels the others, and waits until they have cleaned up.
6. If all fail, `first` raises an `ExceptionGroup` with all errors.
7. `python3 check.py ~/python/many.py`. Expected: `8 of 8 correct`.

Hint for `first`: `asyncio.as_completed`, and the sentence about leaving its loop early, under [If one fails](#if-one-fails). Several errors go into one with `ExceptionGroup("text", [error, error])`.

<details>
<summary>Solution</summary>

```python title="many.py" norun
import asyncio


async def ask_all(names, ask, *, limit=10, timeout=1.0):
    """Ask all names at the same time. Return results and errors, in the order of the names."""
    door = asyncio.Semaphore(limit)
    results, errors = {}, {}

    async def one(name):
        try:
            async with door, asyncio.timeout(timeout):
                results[name] = await ask(name)
        except Exception as error:
            errors[name] = error

    async with asyncio.TaskGroup() as group:
        for name in names:
            group.create_task(one(name))
    return (
        {name: results[name] for name in names if name in results},
        {name: errors[name] for name in names if name in errors},
    )


async def first(calls):
    """Return the result of the first successful call, and cancel the others."""
    tasks = [asyncio.create_task(call) for call in calls]
    errors = []
    try:
        async for task in asyncio.as_completed(tasks):
            try:
                return await task
            except Exception as error:
                errors.append(error)
        raise ExceptionGroup("no call was successful", errors)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
```

`except Exception` leaves the `CancelledError` alone, so cancelling from outside works without a single line for it. The `TaskGroup` passes it on to its tasks. In `first`, the `finally` block does this. `gather(..., return_exceptions=True)` waits for all of them without raising. Asking two servers and taking the faster one is called *hedging*. Large companies do it to hide slow outliers.

</details>

## Exercises

**Recall**

1. When does the event loop change from one task to another?
2. What does the call `ask("beans")` do if `ask` was written with `async def`?
3. Why is `except:` without a type especially bad in a coroutine?

**Apply**

4. Write a coroutine `countdown(n)` that prints a number every second, and run two of them at the same time.
5. Write an async generator `ticks(seconds)` that yields a number every `seconds`, endlessly. How does the caller stop it?
6. Write the measurement of the delay of the loop as a coroutine `watch_loop(limit)`, which prints a warning.

**Troubleshoot**

7. `RuntimeWarning: coroutine 'send' was never awaited`. What is wrong?
8. Your program with asyncio takes 200 × 0.1 seconds for 200 calls, exactly as long as before. There is an `await` in front of each call. Why?
9. Now and then, a service with asyncio does not answer for some seconds, and the processor is idle. How do you find the reason?

**Design**

10. When do you take asyncio, and when a thread pool?
11. A web service should send an e-mail after each order. A colleague writes `asyncio.create_task(send(order))`, and answers at once. What can go wrong?
12. A chat server sends each message to 5,000 guests. One guest has a very bad connection. How do you prevent the others from having to wait for them?

<details>
<summary>Solutions</summary>

1. Only at an `await` where the task really has to wait, or when it ends.
2. Nothing runs. It returns a coroutine object. Only `await` or `create_task` makes it run.
3. It also catches the `CancelledError`. Then the task cannot be ended any more.
4. ```python title="countdown.py"
   import asyncio


   async def countdown(n):
       for number in range(n, 0, -1):
           print(number)
           await asyncio.sleep(1)


   async def main():
       async with asyncio.TaskGroup() as group:
           group.create_task(countdown(3))
           group.create_task(countdown(2))


   asyncio.run(main())
   ```

5. ```python title="ticks.py"
   import asyncio
   from itertools import count


   async def ticks(seconds):
       for number in count(1):
           await asyncio.sleep(seconds)
           yield number


   async def main():
       async for number in ticks(0.1):
           print(number)
           if number == 3:
               break


   asyncio.run(main())
   ```

   With `break`, or with an `asyncio.timeout` around the loop.
6. ```python norun
   async def watch_loop(limit=0.1):
       loop = asyncio.get_running_loop()
       while True:
           before = loop.time()
           await asyncio.sleep(1)
           late = loop.time() - before - 1
           if late > limit:
               print(f"the loop was blocked for {late:.2f} s")
   ```

7. `send(...)` was called without `await`. It has never run.
8. `await` in a loop waits for each one before the next one starts. Only `create_task` starts them beside each other.
9. A blocking call. Use debug mode in a test environment, and look with `python3 -m asyncio pstree` or `py-spy dump` in which line it stands. Typical: `requests`, `time.sleep`, name resolution, a database driver without `async`.
10. asyncio for very many connections, long waiting, and if cancelling matters, or if the framework is already built on it. A thread pool for some dozens of calls, if the libraries know no `async`.
11. If the service ends, the e-mail is lost. Errors are not noticed. And without a reference, the task may disappear. Better: write it into the database or a queue first, and let a worker send it.
12. One task and one `asyncio.Queue(maxsize=...)` for each guest. The sender uses `put_nowait`. If a queue is full, this guest is too slow: throw away old messages, or close the connection.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory asks five branches, and prints a dot for each tenth of a second, so that Lena can see that it is working. At most one second should be needed:

```python title="broken.py" norun
import asyncio
import time


async def dots():
    while True:
        try:
            print(".", flush=True)
            await asyncio.sleep(0.1)
        except:
            print("dots were disturbed")


async def ask(branch):
    time.sleep(0.3)
    if branch == "airport":
        raise ConnectionError("no route")
    return f"{branch}: fine"


async def main():
    waiting = asyncio.create_task(dots())
    for branch in ["station", "harbour", "market", "airport", "office"]:
        print(await ask(branch))
    waiting.cancel()
    await waiting


asyncio.run(main())
```

**What Lena reports:** "There are no dots, and it is slow. At the airport, everything stops. And then the dots begin, and they do not stop any more!"

The right output, in less than half a second:

```text title="Example run"
.
.
.
station: fine
harbour: fine
market: fine
airport: ERROR no route
office: fine
```

One dot more or less is fine. End the hanging program from a second terminal with `pkill -9 -f broken.py`.

<details>
<summary>Solution</summary>

1. `time.sleep` blocks the loop, so there are no dots. `await asyncio.sleep(0.3)`.
2. `await` in the loop: one after the other. Create the tasks in a `TaskGroup`, and print the results in order afterwards.
3. The error of the airport must be caught inside the task, and be returned as a text. Otherwise, the group cancels all the others.
4. The bare `except:` swallows the `CancelledError`. At the end, `asyncio.run` cancels all tasks that are left, and waits for them. But `dots` lives on, so it waits forever. Remove the `try`. Outside, after `cancel()`, catch the `CancelledError`, or start `dots` in a way that nobody has to wait for it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many threads does an event loop need for 5,000 waiting connections?
- 5,000
- One for each core
+ One
! It asks the operating system which of them has something new.

? What does `await` mean?
- Do this at the same time as the rest
+ I wait here, and others may go on in the meantime
- Do this in a thread
! Whether others are there is another question.

? A coroutine calls `time.sleep(2)`. What happens to the other tasks?
- They go on
+ They all stand still for two seconds
- They are cancelled
! There is only one thread, and it is asleep.

? Type the class of asyncio that holds tasks together and waits for all of them at the end.
= TaskGroup
= asyncio.TaskGroup
= TaskGroup()
! `async with asyncio.TaskGroup() as group:`

? One task of a `TaskGroup` fails. What happens to the others?
- They go on
+ They are cancelled
- They are repeated
! If you do not want this, catch the error inside the task.

? You await `f(1)` and then `f(2)`, each one second. How long does it take?
+ 2 seconds
- 1 second
- 0 seconds
! Only tasks run beside each other.

? Which exception is raised in a task when it is cancelled? Type its name.
= CancelledError
= asyncio.CancelledError
! Clean up, and pass it on.

? You must call an old library that waits without `await`. What do you use?
- `asyncio.gather`
+ `asyncio.to_thread`
- `asyncio.Lock`
! It lends a thread for the call.

? When do you need an `asyncio.Lock`?
- For each `+= 1`
- Never, since there is only one thread
+ When there is an `await` between looking and changing
! Others can come in only at an `await`.

? What does `await writer.drain()` do?
- It closes the connection
+ It waits if the other side reads too slowly
- It empties the disk
! Without it, the memory fills up.
```

## Common mistakes

- **A blocking call in a coroutine.** One line stops everybody.
- **`await` in a loop,** and wondering why it is not faster.
- **Forgetting the limit.** 10,000 calls at the same moment look like an attack.
- **Mixing.** A normal function cannot use `await`. If one function deep inside becomes `async`, all above it must, too. So decide early, and keep the calculating core free of it.

## In production

- **Measure the delay of the loop,** and the number of tasks. If the number rises all the time, tasks are getting stuck.
- **Several cores:** one process per core, each with its own loop. Web servers such as Uvicorn do this with `--workers`.
- **uvloop** is a faster event loop in C, and is often used under web services. First measure whether the loop is your problem at all.
- **Tests:** `pytest` needs a plugin such as `pytest-asyncio` or `anyio`. For single tests, `asyncio.run(...)` in a normal test is enough.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | [Goroutines](/programming/go/20-goroutines/) look like normal code: no `async`, no `await`, and nobody can block the others. Cancelling goes through a [context](/programming/go/23-context/), and each function has to look at it |
| Rust | Also `async` and `await`, with a library such as Tokio as the loop. Dropping a task cancels it. Blocking calls are just as dangerous there |
| JavaScript | An event loop is always running, and `await` looks the same. A called function starts at once there, even without `await` |

## Oral questions

1. *How can one thread serve 10,000 connections?* Strong answer: waiting is no work, epoll, list of ready tasks. ([Mental model](#mental-model))
2. *What does it mean to "block the loop", and how do you notice it?* Strong answer: no await, all stand still, debug mode, delay of the loop, `to_thread`. ([When something blocks](#when-something-blocks))
3. *What happens when a task is cancelled?* Strong answer: exception at the `await`, `finally`, do not swallow. ([Timeouts and cancelling](#timeouts-and-cancelling))
4. *`gather` or `TaskGroup`?* Strong answer: behaviour in case of errors, nobody gets lost, ExceptionGroup. ([If one fails](#if-one-fails))
5. *Build an event loop on the whiteboard.* Strong answer: generators, sorted by time, go on, sort in again. ([Build a loop yourself](#build-a-loop-yourself))

## Cheat sheet

| Task | How |
| --- | --- |
| Start | `asyncio.run(main())` |
| Several at once | `async with asyncio.TaskGroup() as g: t = g.create_task(f())`, `t.result()` |
| Limit | `door = asyncio.Semaphore(100)`, `async with door:` |
| Timeout | `async with asyncio.timeout(5):` |
| Cancel | `task.cancel()`, then `await task` |
| As they finish | `async for task in asyncio.as_completed(tasks):` |
| Blocking function | `await asyncio.to_thread(f, x)` |
| Signals | `loop.add_signal_handler(signal.SIGTERM, stop.set)` |
| Find blocking calls | `PYTHONASYNCIODEBUG=1` |
| Look inside from outside | `python3 -m asyncio pstree PID` |

## Primary sources

- Python documentation: [`asyncio`](https://docs.python.org/3/library/asyncio.html), [developing with asyncio](https://docs.python.org/3/library/asyncio-dev.html)
- [PEP 492: `async` and `await`](https://peps.python.org/pep-0492/), [PEP 654: exception groups](https://peps.python.org/pep-0654/)
- [The C10K problem](http://www.kegel.com/c10k.html)

```next
One barista, 8,000 guests, and nobody waits in vain. You even know how to build the loop yourself.
Now you have three tools: threads, processes, asyncio. "And which one should I take?" asks Sam. "I have read four articles, and each one says something different." It takes two questions to decide.
/programming/python/31-choosing/ | Choosing between them
```
