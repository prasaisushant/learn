---
title: Choosing between them
description: Threads, processes, asyncio, interpreters or free-threaded Python. Two questions decide, measurements confirm, and the best program is often the one that needs none of them.
sidebar:
  label: Choosing between them
  order: 31
---

*Tested with Python 3.14.6, the normal and the free-threaded build, on Linux with 4 processor cores. Time: about 70 minutes with the lab.*

```story
Sam wants to speed up the evening report. It takes 90 seconds. Sam builds a pool with 32 threads, then one with 16 processes, and then everything with asyncio. Two days later, it takes 84 seconds.
Lena looks over Sam's shoulder. "What does it actually do in these 90 seconds?"
Silence. Nobody has looked.
It loads the same price list from the web shop again for each of the 900 orders.
```

```guess
? What is the first step when a program is too slow?
- Start several threads
- Buy a faster computer
+ Find out what it spends its time with
! Two days of work with threads cannot beat the one line that loads the list only once. The report now takes 0.3 seconds, with a single thread.
```

## The basics first

### Two questions

**Question 1: is my program waiting, or is it calculating?** You can see it without any tool, with `time`:

```python title="waiting.py"
import time

time.sleep(1)
```

```python title="calculating.py"
total = 0
for number in range(20_000_000):
    total += number * number
```

```bash hidden
for f in waiting calculating; do ( time python3 $f.py ); done
```

```bash norun
time python3 waiting.py
time python3 calculating.py
```

```text title="Example run"

real	0m1.041s
user	0m0.024s
sys	0m0.012s

real	0m2.807s
user	0m2.790s
sys	0m0.016s
```

The form is minutes and seconds: `0m1.041s` is 0 minutes and 1.041 seconds.

`real` is the time on the clock on the wall. `user` is the time in which a processor core worked for your program. `sys` is the time in which the kernel worked for it, for example with files.

- `user` is much smaller than `real`: it is **waiting**. For the network, the disk, another program.
- `user` is about as large as `real`: it is **calculating**, on one core.
- `user` is **larger** than `real`: it is calculating on several cores at the same time. Three seconds of work in one second on the clock means that about three cores were busy.

**Question 2: how many things at the same time?** Three, a hundred, ten thousand?

### The answer

```cards
clock | It waits, up to some hundred things | A **thread pool**. Your functions stay as they are, and most libraries work
bell | It waits, thousands of things | **asyncio**. Also if you have to cancel a lot, or if your framework is built on it
gear | It calculates | A **process pool**, one process per core
yes | It is fast enough | **Nothing.** One thing after the other is the program with the fewest mistakes
```

With this, you are right in nine out of ten cases. The rest of the page is about the tenth, and about the reasons.

```scene
title Where does the time go?
q bell 0,0.8 "too slow" "what now?"
m eye 33,0.8 "measure" "real, user"
w clock 66,0 "waiting" "user is small"
c gear 66,1.6 "calculating" "user = real"
t person 100,0 "threads" "or asyncio"
p server 100,1.6 "processes" "one per core"
step Before everything else, look at where the time goes. | q>m blue | hi m
step The program waits: for the network, the disk, or others. More of them can wait at the same time. | m>w blue ; w>t green | hi w,t
step The program calculates: only more cores help, so processes. | m>c orange ; c>p green | hi c,p
```

:::tip[First visit?]
Two questions and four cards: you can go to the lab with that. Read "Before you make anything parallel" as well. It saves the most time of all.
:::

## Why this matters

A team rewrote a service from threads to asyncio, in three months, "because it is faster". Before, it had handled 300 requests per second. Afterwards, 280. It had never had more than 50 connections at once, and its time was spent in a slow query of the database.

An index took ten minutes. After that, it was 4,000 per second, and it would have been the same with the old version.

## Objectives

After this page you can:

- decide with two questions and a measurement
- name costs and dangers of each way, with numbers
- combine asyncio with processes
- judge whether free-threaded Python is something for you
- explain why your decision is right, also to somebody who has read another article

## Prerequisites

- [Threads](/programming/python/28-threads/), [Processes](/programming/python/29-processes/), [asyncio](/programming/python/30-asyncio/)

## Mental model

```mermaid
flowchart TB
  A["Is it too slow?"] -->|no| Z["Leave it as it is"]
  A -->|yes| B["Measure. Can the work be avoided?<br/>cache, index, one query instead of 900"]
  B -->|"yes"| Z2["Do that first"]
  B -->|"no, it waits"| C{"How many at once?"}
  B -->|"no, it calculates"| D{"Is there a library<br/>that does it in C?"}
  C -->|"up to hundreds"| E["thread pool"]
  C -->|"thousands"| F["asyncio"]
  D -->|yes| G["NumPy, Polars, ..."]
  D -->|no| H["process pool"]
```

**Concurrency** means: many things are under way at the same time. **Parallelism** means: many things are calculated at the same moment. One barista with 60 discs is concurrent. Four cooks with four knives are parallel. asyncio is only the first. Processes are both.

## In depth

### Before you make anything parallel

Four cores bring at most a factor of 4. These things often bring 10 to 1,000:

1. **Do not do it at all.** Is the result needed? Has it already been there? A cache, `functools.cache`.
2. **Ask once instead of 900 times.** One query with a `JOIN`, one API call for a hundred entries.
3. **The right data structure.** `if name in list` with 100,000 entries, a hundred thousand times, takes minutes. With a `set`, it takes a moment.
4. **An index** in the database.
5. **A library in C** or Rust. NumPy, Polars, `orjson`.

How to find the place is described in stage 6, in the page about performance.

### All five ways, measured

The same two tasks, each in five ways. Task 1 waits: 200 times 50 milliseconds. Task 2 calculates: 8 pieces.

```python title="five_ways.py"
import asyncio
import sys
import time
from concurrent.futures import InterpreterPoolExecutor, ProcessPoolExecutor, ThreadPoolExecutor


def wait(_):
    time.sleep(0.05)


def calculate(_):
    total = 0
    for number in range(4_000_000):
        total += number * number


async def wait_async():
    async with asyncio.TaskGroup() as group:
        for _ in range(200):
            group.create_task(asyncio.sleep(0.05))


def clock(name, action):
    start = time.perf_counter()
    action()
    print(f"  {name:<24}{time.perf_counter() - start:6.2f} s")


def in_pool(kind, workers, work, count):
    with kind(workers) as pool:
        list(pool.map(work, range(count)))


if __name__ == "__main__":
    print("200 x waiting")
    clock("in turn", lambda: [wait(n) for n in range(200)])
    clock("50 threads", lambda: in_pool(ThreadPoolExecutor, 50, wait, 200))
    clock("asyncio", lambda: asyncio.run(wait_async()))
    clock("4 processes", lambda: in_pool(ProcessPoolExecutor, 4, wait, 200))
    print("8 x calculating, GIL", "on" if sys._is_gil_enabled() else "off")
    clock("in turn", lambda: [calculate(n) for n in range(8)])
    clock("4 threads", lambda: in_pool(ThreadPoolExecutor, 4, calculate, 8))
    clock("4 processes", lambda: in_pool(ProcessPoolExecutor, 4, calculate, 8))
    clock("4 interpreters", lambda: in_pool(InterpreterPoolExecutor, 4, calculate, 8))
```

```bash hidden
python3 five_ways.py; echo; python3.14t five_ways.py | sed -n '/calculating/,$p'
```

```text title="Example run: python3, and the second part with python3.14t"
200 x waiting
  in turn                  10.04 s
  50 threads                0.21 s
  asyncio                   0.05 s
  4 processes               2.65 s
8 x calculating, GIL on
  in turn                   1.66 s
  4 threads                 1.91 s
  4 processes               0.60 s
  4 interpreters            0.69 s

8 x calculating, GIL off
  in turn                   1.50 s
  4 threads                 0.44 s
  4 processes               0.59 s
  4 interpreters            0.76 s
```

Read it line by line, and explain each number to yourself:

- **Waiting:** threads need four rounds of 50, asyncio only one. Four processes are the wrong tool: 50 rounds.
- **Calculating:** four threads with the GIL bring nothing. Processes and interpreters use all the cores.
- **Without the GIL** (`python3.14t`), the threads are as good as processes. The two lines "in turn" are nearly the same, and that is misleading: the machine was not equally fast in both runs.

### What does one more cost?

```python title="costs.py"
import asyncio
import threading
import time


def memory():
    """Return the memory of this process in KiB, as Linux sees it."""
    with open("/proc/self/status") as file:
        return next(int(line.split()[1]) for line in file if line.startswith("VmRSS"))


async def many_tasks(count):
    tasks = [asyncio.create_task(asyncio.sleep(1)) for _ in range(count)]
    await asyncio.sleep(0)  # let the others go first, so that all tasks really begin
    after = memory()
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    return after


before = memory()
start = time.perf_counter()
stop = threading.Event()
threads = [threading.Thread(target=stop.wait) for _ in range(1000)]
for thread in threads:
    thread.start()
took = time.perf_counter() - start
print(f"one thread: {(memory() - before) / 1000:6.1f} KiB, {took * 1000:6.0f} microseconds to start")
stop.set()
for thread in threads:
    thread.join()

before = memory()
start = time.perf_counter()
after = asyncio.run(many_tasks(50_000))
print(f"one task:   {(after - before) / 50_000:6.1f} KiB")
```

```text title="Example run"
one thread:   21.2 KiB,    120 microseconds to start
one task:      1.2 KiB
```

The function `memory` reads a file that is not on any disk. Under `/proc/self/`, Linux describes the program that is just reading, and in `status`, the line `VmRSS` says how much real memory it occupies, in KiB.

A thread costs some tens of KiB and is started in a fraction of a millisecond, a task one or two KiB. A **process** costs about 10 to 30 **mebi**bytes, plus everything that your program imports. A thousand threads are possible. It is not the memory that speaks against them, but that nobody can cancel them any more, and that the operating system has to change between all of them.

### What goes wrong?

Speed is only half of it. The other half is what you will be looking for at night:

| | Threads | Processes | asyncio |
| --- | --- | --- | --- |
| Shared memory | Yes, so races everywhere | No | Yes, but others come in only at an `await` |
| Typical fault | Race, deadlock | Memory full, thing cannot travel | One blocking call stops all |
| Can be ended from outside | No | Yes, hard | Yes, cleanly |
| One crash in C code | Takes all with it | Only the worker | Takes all with it |
| Existing code | Stays as it is | Almost as it is | Has to be rewritten |
| Works with every library | If it is made for threads | Yes | Only with those for `async` |

### Combining

Real programs do both: download (waiting), then calculate, then save (waiting). Then an event loop conducts, and hands over the calculating to a process pool. The calculating is `hashlib.pbkdf2_hmac` here. It hashes the data a million times in a row, on purpose, so that it takes long. Programs store passwords in this way, so that a thief cannot try out many of them. The arguments are the name of the hash, the data, an additional ingredient ("salt"), and the number of rounds:

```python title="combined.py"
import asyncio
import hashlib
import time
from concurrent.futures import ProcessPoolExecutor


async def download(name):
    await asyncio.sleep(0.2)
    return name.encode() * 1000


def stretch(data):
    return hashlib.pbkdf2_hmac("sha256", data, b"salt", 1_000_000).hex()[:8]


async def handle(name, pool):
    data = await download(name)
    loop = asyncio.get_running_loop()
    return name, await loop.run_in_executor(pool, stretch, data)


async def main():
    start = time.perf_counter()
    with ProcessPoolExecutor(4) as pool:
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(handle(f"file {n}", pool)) for n in range(8)]
    print(tasks[0].result(), f"{time.perf_counter() - start:.1f} s for {len(tasks)}")


if __name__ == "__main__":
    asyncio.run(main())
```

```text title="Example run"
('file 0', '8da5f85d') 0.8 s for 8
```

`run_in_executor(pool, function, *arguments)` gives something that you can `await`. While the processes calculate, the loop goes on downloading. Two rules: **one** place decides how many are under way, and nothing is stored without a limit between the steps. If the download is faster than the calculation, a limit has to slow it down. You will build this in the lab.

### Free-threaded Python: for whom?

`python3.14t` is a second build of the same version. You install it with `uv python install 3.14t`. What you should know before you use it:

- **A single thread is somewhat slower,** in our repeated measurements by 10 to 20 percent, and memory use is somewhat higher, because each object needs more protection. The single run above does not show it. One run is not a measurement.
- **Libraries with C code must be prepared for it.** If one is not, Python switches the GIL on again when importing it, and prints a warning. So check in your running program with `sys._is_gil_enabled()`.
- **Your own races become visible.** `count += 1` without a lock went well by chance before. Now it no longer does.
- `python3.14t -X gil=1` switches the GIL on, which is good for comparing.

It is worth trying if you calculate on **large shared data** that would be expensive to send to processes. For everything else, the normal build is the calm choice today. This may be different in a few years, so repeat the measurement with each new version.

### Several machines

If one computer is not enough, none of the ways on this page helps. Then many copies of the program take jobs from a **common queue**. The nice thing: each copy can then be quite simple, one job after the other. Kubernetes starts more of them. So before you put threads, processes and asyncio into one program, ask yourself whether three simple copies would do the same. In stage 8, you will build that.

```fact
The free lunch was over in 2005.
Until then, every program became faster by itself, since each new processor had more clock cycles. Then heat put an end to it, at about 4 gigahertz. In a famous article with this title, Herb Sutter wrote that from now on, processors get more cores instead, and programs have to learn to use them. That is why you have been reading four pages about it.
```

## Worked example

**Problem:** four tasks from the Blue Cup. What do you take, and why?

1. **"Every night, copy 40 large files to the backup server with `rsync`."** The programs wait for the disk and the network, and do the work outside of Python. A thread pool with 4 threads and `subprocess.run`. Not 40: the disk becomes slower if everybody pulls at it.
2. **"A page shows live prices to 8,000 guests."** Thousands of open connections with little traffic. asyncio.
3. **"Read the amounts from 12,000 photos of receipts."** Calculating, and each photo is independent. A process pool. The worker gets the path. Or, if the library does it itself in C and gives the GIL away, threads: **measure it.**
4. **"Add up 50 orders for the evening report."** Nothing at all. It takes 0.01 seconds.

A small tool helps with "measure it". It tries a function with different pools, and prints how much it brings:

```python title="which.py"
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from zlib import compress


def in_python(_):
    return sum(number * number for number in range(1_500_000))


def in_c(_):
    return len(compress(b"receipt " * 4_000_000, 6))


def network(_):
    time.sleep(0.1)


def which(work, count=12, workers=4):
    """Return how many times faster threads and processes are than one after the other."""
    def clock(kind):
        with kind(workers) as pool:
            list(pool.map(abs, range(100)))  # let all workers start
            start = time.perf_counter()
            list(pool.map(work, range(count)))
            return time.perf_counter() - start

    start = time.perf_counter()
    for number in range(count):
        work(number)
    alone = time.perf_counter() - start
    return alone / clock(ThreadPoolExecutor), alone / clock(ProcessPoolExecutor)


if __name__ == "__main__":
    for work in (in_python, in_c, network):
        threads, processes = which(work)
        print(f"{work.__name__:<10} threads x{threads:.1f}  processes x{processes:.1f}")
```

```text title="Example run"
in_python  threads x0.8  processes x2.6
in_c       threads x2.6  processes x3.2
network    threads x4.0  processes x3.9
```

`in_c` is the interesting line: compression is calculating work, and yet threads help, since `zlib` gives the GIL away. If threads bring the same as processes, take threads: nothing has to travel.

## Demo lab

Files are in
[`labs/programming/python/31-choosing`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/31-choosing).

Build the conductor that combines waiting and calculating, and does not fill up the memory. Write `conductor.py`:

1. `async def run(names, fetch, work, pool, *, limit=8)`: for each name, first `await fetch(name)`, and then `work(data)` in the `pool`. The pool is any executor, and belongs to the caller.
2. It returns `(results, errors)`, two dictionaries in the order of `names`. An `Exception` from `fetch` or from `work` ends up in `errors`.
3. At most `limit` names are **under way** at the same time: from the beginning of `fetch` to the end of `work`. So never more than `limit` downloads lie in memory.
4. The event loop is never blocked while `work` is calculating.
5. `names` can be a generator with a million entries. It is read only as fast as the names are needed: at most `limit` + 1 names ahead.
6. `python3 check.py ~/python/conductor.py`. Expected: `6 of 6 correct`.

Hint for 5: take the semaphore with `await door.acquire()` **before** you fetch the next name and create its task, and give it back at the end of the task.

<details>
<summary>Solution</summary>

```python title="conductor.py" norun
import asyncio


async def run(names, fetch, work, pool, *, limit=8):
    """Fetch and process all names, with at most `limit` of them under way."""
    loop = asyncio.get_running_loop()
    door = asyncio.Semaphore(limit)
    results, errors, order = {}, {}, []

    async def handle(name):
        try:
            data = await fetch(name)
            results[name] = await loop.run_in_executor(pool, work, data)
        except Exception as error:
            errors[name] = error
        finally:
            door.release()

    async with asyncio.TaskGroup() as group:
        for name in names:
            await door.acquire()
            order.append(name)
            group.create_task(handle(name))
    return (
        {name: results[name] for name in order if name in results},
        {name: errors[name] for name in order if name in errors},
    )
```

If the semaphore were taken **inside** the task, as in the page before, a million tasks would be created at once, and all of them would wait at the door. Here, the loop that creates the tasks waits. That is backpressure up to the source. The same function works with threads, processes or interpreters: the caller decides, by handing over the pool.

</details>

## Exercises

**Recall**

1. What do `real` and `user` say about a program?
2. What is the difference between concurrency and parallelism?
3. Name three ways to make a program faster without making it parallel.

**Apply**

4. `real 12.0, user 11.8, sys 0.1`: what do you use? And with `real 12.0, user 0.4, sys 0.1`?
5. And with 4 cores: `real 3.1, user 11.9, sys 0.2`? What does this program do?
6. Run `five_ways.py` with 200 threads instead of 50. What do you expect for the waiting? Check it.

**Troubleshoot**

7. After the change to `python3.14t`, a program is not faster, and there is a `RuntimeWarning` about the GIL at the start. What has happened?
8. A program with asyncio makes thumbnails of pictures in a coroutine, and is slower than the old one with processes. Why?
9. With 4 processes, a task is 1.1 times as fast. Give three possible reasons.

**Design**

10. For each: a scanner for 65,000 ports, a converter for 500 videos with `ffmpeg`, a web service for 20 colleagues.
11. A colleague wants to change a tool that runs once a night for 4 minutes to asyncio. What do you ask?
12. An importer reads 10 million rows from a file, checks each row (calculating), and writes to PostgreSQL. Sketch it.

<details>
<summary>Solutions</summary>

1. Time on the clock, and time in which cores worked. If `user` is small, it is waiting.
2. Many things under way, or many things calculated at the same moment.
3. Leave work out, cache, ask once instead of often, a better data structure, an index, a library in C.
4. The first one calculates: processes, if it cannot be avoided. The second one waits: threads or asyncio.
5. It is already parallel: 11.9 seconds of work in 3.1 seconds, so nearly four cores.
6. One round instead of four: a bit more than 0.05 seconds. The threads must also be started, which takes some time.
7. An imported library with C code is not prepared for it, so Python has switched the GIL on again. The warning names it. Look for a newer version.
8. Making pictures smaller is calculating. It blocks the loop, and uses only one core. Hand it over to a process pool with `run_in_executor`.
9. Pieces too small, large data that has to travel, a large part that cannot be divided, one piece much longer than all the others, or a container with only one core.
10. asyncio with a limit of some hundreds. A thread pool with `subprocess.run`, and only a few at once, since `ffmpeg` itself uses several cores. The framework decides: normal functions in FastAPI run in a thread pool, and that is enough for 20.
11. Whether anybody is disturbed by the 4 minutes. If not: leave it. If yes: what does it do in this time?
12. Read in pieces of, say, 10,000 rows. A process pool checks each piece. One task writes with `COPY`, or in batches. Between them a limit, so that reading does not run ahead. But first measure: perhaps the check is fast enough in a single process.

</details>

## Break-fix scenario

Time limit: 25 minutes. This time, nothing is broken. It is only slow. `broken.py` in the lab directory is Sam's evening report. Sam has already built in threads:

```python title="broken.py" norun
import time
from concurrent.futures import ThreadPoolExecutor

ORDERS = [(number, f"product-{number * 7919 % 3000}") for number in range(3000)]


def load_prices():
    """Stands for a call to the web shop."""
    time.sleep(0.01)
    return [(f"product-{number}", 100 + number % 50) for number in range(3000)]


def price_of(product):
    for name, cents in load_prices():
        if name == product:
            return cents
    raise KeyError(product)


def bill(order):
    _number, product = order
    return price_of(product)


start = time.perf_counter()
with ThreadPoolExecutor(32) as pool:
    total = sum(pool.map(bill, ORDERS))
print(f"total: {total / 100:.2f}")
print(f"{time.perf_counter() - start:.2f} s")
```

**What Lena reports:** "The sum is right. But why does it take seconds to add up 3,000 numbers?"

Make it take less than 0.05 seconds. The sum has to stay the same:

```text title="Example run"
total: 3735.00
0.01 s
```

<details>
<summary>Solution</summary>

1. The same price list is loaded 3,000 times. Load it **once**, before the loop.
2. The search goes through a list for each order, on average 1,500 comparisons. Make a dictionary of it: `prices = dict(load_prices())`.
3. Now there is nothing left to wait for, and hardly anything to calculate. Take the threads out: `total = sum(prices[product] for _number, product in ORDERS)`.

Three lines instead of a pool, and several hundred times faster. This is the most frequent result of a performance problem.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `time` shows real 30 s and user 0.5 s. What does the program do?
- It calculates
+ It waits
- It uses 60 cores
! Hardly any core has worked.

? 80 API calls, with a library that knows no `async`. What do you take?
+ A thread pool
- asyncio
- A process pool
! Waiting work, not too many, existing code.

? 5,000 chat connections in one service. What do you take?
- 5,000 processes
- A thread pool with 32 threads
+ asyncio
! Thousands of long-lived connections that mostly wait.

? A long calculation in pure Python, on 8 cores, with the normal build. What do you take?
- A thread pool
- asyncio
+ A process pool
! Threads would only wait for the GIL.

? Compression with `zlib` in a thread pool is four times as fast with four threads. Why, in spite of the GIL?
- Compression is waiting work
+ The C code gives the GIL away while it calculates
- `zlib` starts processes
! That is why measuring is worth it.

? What is the first step with a slow program?
+ Measure where the time goes
- Start a pool
- Switch to the free-threaded build
! Most of the time, the work can be avoided.

? Which way lets you end a single job cleanly from outside?
- Threads
+ asyncio
- None of them
! `cancel()` raises an exception at the `await`, and `finally` cleans up.

? A library is not ready for free-threaded Python. What happens when it is imported?
- The program crashes at once
+ The GIL is switched on again, with a warning
- Nothing, it does not matter
! Check with `sys._is_gil_enabled()`.

? Type the method of the event loop that runs a function in a pool, and gives you something to await. Only its name.
= run_in_executor
= run_in_executor()
= loop.run_in_executor
! `await loop.run_in_executor(pool, work, data)`.

? One barista with 60 humming discs: what is this?
+ Concurrent, but not parallel
- Parallel, but not concurrent
- Neither
! Many things are under way, but only one is done at each moment.
```

## Common mistakes

- **Deciding by fashion.** "asyncio is faster" is only true for very many waiting things.
- **Measuring with toy data.** With 10 entries, each version is fast.
- **Mixing everything:** threads in processes in asyncio. Each additional layer multiplies the ways in which it can fail.
- **Not writing down why.** In a year, somebody will ask. Two sentences and the measured numbers in the README are enough.

## In production

- **Make the number configurable.** The best number of workers depends on the machine, the partner and the day.
- **Load tests** with real sizes, and look at the slowest one percent, not only at the average.
- **Watch the other side.** Your program became faster, and the database became slower for all others.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | There is only one answer: [goroutines](/programming/go/20-goroutines/), for waiting and for calculating. This is the main reason to choose Go for network services |
| Rust | Two answers: threads (or `rayon`) for calculating, `async` with Tokio for very many connections. The compiler prevents races |
| Java | Classic threads for everything, and since version 21 virtual threads, which are as cheap as goroutines |

## Oral questions

1. *A program is too slow. How do you proceed?* Strong answer: measure, avoid, then waiting or calculating, then how many. ([Two questions](#two-questions))
2. *When is asyncio the wrong choice?* Strong answer: calculating, few connections, libraries without async, a team without experience. ([What goes wrong?](#what-goes-wrong))
3. *Why do threads help with `zlib`, although there is the GIL?* Strong answer: C code gives it away. ([Worked example](#worked-example))
4. *What do you think of free-threaded Python?* Strong answer: what it solves, price for one thread, libraries, races become visible. ([Free-threaded Python](#free-threaded-python-for-whom))
5. *How do you connect a fast source with slow processing?* Strong answer: limit, backpressure up to the source. ([Demo lab](#demo-lab))

## Cheat sheet

| Situation | Take |
| --- | --- |
| Fast enough | nothing |
| The same work again and again | cache, one query, `dict`, index |
| Waits, up to some hundred | `ThreadPoolExecutor` |
| Waits, thousands, or much cancelling | `asyncio` |
| Calculates in Python | `ProcessPoolExecutor` |
| Calculates in a C library that gives the GIL away | `ThreadPoolExecutor` |
| Waits and calculates | `asyncio` + `loop.run_in_executor(process_pool, ...)` |
| Starts other programs | `ThreadPoolExecutor` + `subprocess.run` |
| More than one machine | a queue, and several simple copies |

## Primary sources

- Python documentation: [concurrent execution](https://docs.python.org/3/library/concurrency.html), [free-threaded Python](https://docs.python.org/3/howto/free-threading-python.html)
- [The free lunch is over](http://www.gotw.ca/publications/concurrency-ddj.htm), Herb Sutter

```next
You choose by measuring, and can explain it to everybody who has read another article.
In doing so, you have often met something strange: counters on objects, a lock for the whole interpreter, "bytecode". What is really going on in there when a line of Python runs? And where does all the memory go? Time to unscrew the machine.
/programming/python/32-memory/ | Objects and memory
```
