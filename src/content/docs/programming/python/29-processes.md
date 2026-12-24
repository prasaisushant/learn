---
title: Processes
description: Use all processor cores with process pools, know how processes start and what may travel between them, split work well, and survive a worker that dies.
sidebar:
  label: Processes
  order: 29
---

*Tested with Python 3.14.6 on Linux with 4 processor cores. Time: about 80 minutes with the lab.*

```story
Twelve thousand photos of receipts. Your program makes them smaller, one after the other. You try it with four threads. Exactly as slow as before.
You look into the kitchen. Four cooks, four stoves, but only one knife. Whoever has the knife cuts, and the three others watch.
Lena does not buy more cooks. She buys three more knives.
```

```guess
? You give 4 processes on 4 cores a task of 40 seconds. How long does it take at best?
- 40 seconds
+ A bit more than 10 seconds
- Exactly 10 seconds
! The work can be divided by 4. But starting the processes, handing out the work and collecting the results are extra. With a tiny task, it can even take longer than before.
```

## The basics first

### Four programs instead of four threads

A thread is a second place in the same program. A **process** is a second **program**, with its own memory, its own Python, and therefore its own GIL. The operating system gives each one its own core.

The nice thing: the pool looks the same. Only its name and one line are different:

```python title="cores.py"
import time
from concurrent.futures import ProcessPoolExecutor


def calculate(_):
    total = 0
    for number in range(15_000_000):
        total += number * number
    return total


if __name__ == "__main__":
    start = time.perf_counter()
    for number in range(4):
        calculate(number)
    print(f"in turn:     {time.perf_counter() - start:.2f} s")

    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(calculate, range(4)))
    print(f"4 processes: {time.perf_counter() - start:.2f} s, {len(results)} results")
```

```text title="Example run"
in turn:     3.15 s
4 processes: 1.26 s, 4 results
```

The new line is `if __name__ == "__main__":`. You know it from the page about [modules](/programming/python/11-modules-and-packages/). Here it is **necessary**: each new process reads your file once, to learn what `calculate` is. Without this line, each one would start four more processes while reading.

```python title="no_guard.py"
from concurrent.futures import ProcessPoolExecutor

with ProcessPoolExecutor(2) as pool:
    print(list(pool.map(abs, [-1, -2])))
```

```bash hidden
python3 no_guard.py 2>&1 | grep -A2 '^RuntimeError\|^        An attempt\|BrokenProcessPool:' | head -7
```

```text title="Example run, shortened"
RuntimeError: 
        An attempt has been made to start a new process before the
        current process has finished its bootstrapping phase.
```

Python notices it and stops. This message always means: the guard is missing.

### Everybody has a copy

```python title="own_list.py"
from concurrent.futures import ProcessPoolExecutor

done = []


def shrink(photo):
    done.append(photo)
    return f"{photo}: small, my list has {len(done)}"


if __name__ == "__main__":
    with ProcessPoolExecutor(1) as pool:
        for answer in pool.map(shrink, ["a.jpg", "b.jpg"]):
            print(answer)
    print("in the main program:", done)
```

```text
a.jpg: small, my list has 1
b.jpg: small, my list has 2
in the main program: []
```

The process has filled **its own** list. The list of the main program has never heard of it. With threads, sharing was the danger. With processes, nothing is shared, and everything that should come back must be **returned**.

```scene
title Sending work to another process
m pc 0,1 "main program" "its own memory"
a gear 60,0 "process 1" "core 1"
b gear 60,1 "process 2" "core 2"
c gear 60,2 "process 3" "core 3"
r list 100,1 "results" "in order"
step The main program starts the workers. Each one is a complete Python of its own. | m>a "start" gray ; m>b "start" gray ; m>c "start" gray | hi a,b,c
step The arguments are packed into bytes, and sent. | m>a "a.jpg" blue ; m>b "b.jpg" blue ; m>c "c.jpg" blue | hi m
step All of them calculate at the same time, each on its own core. | | hi a,b,c
step The results are packed, too, and come back. The main program puts them in order. | a>m "small" green ; b>m "small" green ; c>m "small" green ; m>r green | hi r
```

:::tip[First visit?]
Read "What may travel?" and "Large enough pieces", then do the lab. The rest is for the day when a worker disappears.
:::

## Why this matters

A team moved a nightly calculation into a container, with 2 cores on a machine with 64. The program asked: "How many cores are there?", was told 64, and started 64 processes. Each one loaded the same 300 megabytes of data. The container had 4 gigabytes. The kernel stopped one process after the other, and the program reported: `A process in the process pool was terminated abruptly`. Nobody had changed anything in the code.

## Objectives

After this page you can:

- use several cores with a process pool
- say what can be sent to another process, and what it costs
- divide work into pieces of a good size, and put the results together
- choose the right number of processes, in a container too
- explain what happens if a worker dies
- describe `spawn`, `forkserver` and `fork`

## Prerequisites

- [Threads and the GIL](/programming/python/28-threads/)
- Processes, signals and memory from the [Linux](/linux/) pages

## Mental model

```mermaid
flowchart LR
  W["all the work"] --> S["split<br/>into pieces"]
  S --> P1["process 1"] --> J["put together"]
  S --> P2["process 2"] --> J
  S --> P3["process 3"] --> J
```

This form is called **map and reduce**. Splitting and putting together are done by one alone. So the profit depends on how small these two parts are.

## In depth

### What may travel?

Between two processes, only bytes can travel. Python packs each argument and each result with `pickle`, and unpacks it on the other side. Numbers, texts, lists, dictionaries, dataclasses, `Path`: all fine. What does not work are things that belong to **this** process:

```python title="luggage.py"
import pickle
import threading


def show(name, thing):
    try:
        print(f"{name:<12}{len(pickle.dumps(thing)):>9} bytes")
    except Exception as error:
        print(f"{name:<12}no: {error}")


show("number", 7)
show("list", list(range(100_000)))
show("function", show)
show("lambda", lambda x: x)
show("lock", threading.Lock())
show("open file", open("luggage.py"))
```

```text title="Example run"
number              5 bytes
list           368931 bytes
function           32 bytes
lambda      no: Can't pickle <function <lambda> at 0x7fd392351bc0>: it's not found as __main__.<lambda>
lock        no: cannot pickle '_thread.lock' object
open file   no: cannot pickle 'TextIOWrapper' instances
```

- A function only travels as its **name**. The other process looks for it in its own copy of the module. A lambda has no name that could be found. So a worker function always stands at the top level of a file.
- Open files, connections and locks do not travel. Open them **inside** the worker.
- **An object of your own class** also travels only as a name: the name of the module, the name of the class, and the attributes. When it is unpacked, `__init__` is **not** called. So if the class has been renamed or moved in between, unpacking fails, and an attribute that was added later is missing in old objects. Between a program and its workers, this cannot happen. But do not put pickles into files, queues or caches that must survive a new version of your program. Take JSON for that.

**Send the address, not the parcel.** Do not send a picture of 5 megabytes, but its path. The worker reads it itself, writes the result itself, and returns only a short message.

:::danger[Never unpack foreign pickles]
A pickle may contain commands that are run while unpacking. Between your own processes, this is fine. But never load one that comes from the internet or from a user. The page about security shows an example.
:::

### Large enough pieces

Every journey costs time, some tenths of a millisecond. If the work takes less, you lose:

```python title="pieces.py"
import time
from concurrent.futures import ProcessPoolExecutor


def tiny(number):
    return number * number


if __name__ == "__main__":
    numbers = range(20_000)
    start = time.perf_counter()
    list(map(tiny, numbers))
    print(f"no processes:       {time.perf_counter() - start:.2f} s")
    with ProcessPoolExecutor(4) as pool:
        pool.submit(tiny, 1).result()
        for size in (1, 100, 10_000):
            start = time.perf_counter()
            list(pool.map(tiny, numbers, chunksize=size))
            print(f"chunksize {size:>6}:   {time.perf_counter() - start:.2f} s")
```

```text title="Example run"
no processes:       0.00 s
chunksize      1:   4.23 s
chunksize    100:   0.06 s
chunksize  10000:   0.02 s
```

`chunksize` packs several entries into one parcel. It helps a lot, and still, in this example, doing it alone is the fastest. Rule of thumb: **one piece should take at least a tenth of a second.** Not too large either: with four huge pieces, three processes may wait for the last one. Four to ten pieces per process is a good start.

### The part that cannot be divided

If one tenth of a task has to be done by one alone, even a thousand cores make it at most ten times as fast:

```bars
title How much faster, if 10 percent cannot be divided?
2 cores | 18 | 1.8 times | blue
4 cores | 31 | 3.1 times | blue
8 cores | 47 | 4.7 times | blue
16 cores | 64 | 6.4 times | orange
1000 cores | 99 | 9.9 times | red
```

This is **Amdahl's law**. With `p` for the part that can be divided and `n` cores, the factor is `1 / ((1 - p) + p / n)`. In practice, the undivided part is usually: reading the input, starting the processes, sending, and putting together.

### How many processes?

For calculating work: as many as there are cores **for you**. More of them only push each other aside.

```python title="how_many.py"
import os

print("cores in the machine:   ", os.cpu_count())
print("cores that I may use:   ", os.process_cpu_count())
```

```bash hidden
python3 how_many.py; echo; taskset -c 0,1 python3 how_many.py
```

```text title="Example run: normally, and with taskset -c 0,1"
cores in the machine:    4
cores that I may use:    4

cores in the machine:    4
cores that I may use:    2
```

`process_cpu_count` takes into account to which cores the process is **bound** (`taskset`, `cpuset`). It is what the pool uses without a number. But a limit such as `cpu: "2"` in Kubernetes, or `--cpus 2` in Docker, is something else: a **share of time**, not a binding. **Python does not see it**, and takes all 64 cores of the machine. In a container, always set the number yourself:

- as an option or environment variable of your program, equal to the limit
- or with `PYTHON_CPU_COUNT=2`, which Python understands since version 3.13

And calculate the memory: number × memory of one worker. Memory usually runs out before the cores do.

### If a worker dies

An exception in a worker comes back in the future, as with threads. For this, it has to travel, too. Python packs the arguments that were given to `super().__init__(...)`, and calls your class with them again on the other side. With a class of your own, this can go wrong:

```python title="own_error.py"
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool


class BadError(Exception):
    def __init__(self, server, code):
        super().__init__(f"{server} ended with {code}")  # only one argument


class GoodError(Exception):
    def __init__(self, server, code):
        super().__init__(server, code)  # the same two as above
        self.server, self.code = server, code

    def __str__(self):
        return f"{self.server} ended with {self.code}"


def work(kind):
    raise kind("web2", 3)


if __name__ == "__main__":
    for kind in (GoodError, BadError):
        with ProcessPoolExecutor(1) as pool:
            try:
                pool.submit(work, kind).result()
            except GoodError as error:
                print("good:", error)
            except BrokenProcessPool:
                print("bad: the whole pool is broken, and nobody knows why")
```

```bash hidden
python3 own_error.py 2>/dev/null
```

```text
good: web2 ended with 3
bad: the whole pool is broken, and nobody knows why
```

`BadError` is packed with one text, and unpacking calls `BadError("web2 ended with 3")`: the second argument is missing. This happens in the part of the pool that collects the results, so the pool gives up. **Hand over all arguments of your `__init__` to `super().__init__`, unchanged, and build the text in `__str__`.** You can test it in one line: `pickle.loads(pickle.dumps(GoodError("web2", 3)))`.

A process can also be killed as a whole, for example by the kernel if the memory is full:

```python title="dead.py"
import os
import signal
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool


def work(number):
    if number == 3:
        os.kill(os.getpid(), signal.SIGKILL)
    return number * 10


if __name__ == "__main__":
    with ProcessPoolExecutor(1) as pool:
        futures = [pool.submit(work, number) for number in range(1, 6)]
        for number, future in enumerate(futures, start=1):
            try:
                print(number, future.result())
            except BrokenProcessPool as error:
                print(number, type(error).__name__)
```

```text title="Example run"
1 10
2 20
3 BrokenProcessPool
4 BrokenProcessPool
5 BrokenProcessPool
```

**The whole pool is broken**, also for 4 and 5, which had nothing to do with it. What is to be done?

1. Look for the reason: `dmesg` or `journalctl -k` with "Out of memory", in Kubernetes `OOMKilled`. Usually, there are too many workers, or the pieces are too large.
2. Save intermediate results, so that not everything is lost. One result file per piece is enough.
3. Create a new pool, and repeat only what is missing. If the same piece kills the worker a second time, put it aside.

If a library loses a little memory with each piece, replace the workers from time to time. `multiprocessing.Pool(4, maxtasksperchild=100)` does this after every 100 pieces. `ProcessPoolExecutor` has the option `max_tasks_per_child=100` for it, but **do not use it with Python 3.14**: it contains a fault that was only repaired in 3.15. When a worker reaches its limit and pieces are still waiting, the pool can stand still forever, without a message. Until then, create a new pool for each large batch.

In contrast to threads, processes **can** be ended from outside. Since Python 3.14, there is `pool.terminate_workers()`, or `pool.kill_workers()` for the ones that do not listen.

### How a process begins

There are three ways, and they have different traps:

| Way | What happens | Good and bad |
| --- | --- | --- |
| `spawn` | A new Python starts, and reads your file | Clean, but slow: some 50 milliseconds, plus all imports. The standard on macOS and Windows |
| `forkserver` | A clean helper process is started once, and is copied for each worker | Clean and fast. The standard on Linux since Python 3.14 |
| `fork` | The running process is copied, with everything in memory | Very fast. But if other threads are running, their locks are copied too, perhaps locked forever |

Until Python 3.13, `fork` was the standard on Linux. That is why older programs work without the guard, and find global variables already filled in the worker. After the change to 3.14, they stop. The clean solution is to hand over what is needed. The emergency exit is `ProcessPoolExecutor(mp_context=multiprocessing.get_context("fork"))`.

**Prepare once, use often:** if each worker needs something large, such as a loaded table or a connection, do not send it with each piece. Use an `initializer`:

```python title="prepare.py"
import os
from concurrent.futures import ProcessPoolExecutor

prices = {}


def prepare(currency):
    print("worker is loading the prices")
    prices.update({"coffee": 3, "tea": 2, "currency": currency})


def bill(order):
    product, amount = order
    return f"{prices[product] * amount} {prices['currency']}"


if __name__ == "__main__":
    orders = [("coffee", 2), ("tea", 5), ("coffee", 1)]
    with ProcessPoolExecutor(1, initializer=prepare, initargs=("euro",)) as pool:
        print(list(pool.map(bill, orders)))
```

```text
worker is loading the prices
['6 euro', '10 euro', '3 euro']
```

### When they have to talk after all

The module `multiprocessing` has everything that you know from threads, for processes: `Process`, `Queue`, `Event`, `Lock`. Use them if the workers run all the time, instead of doing one piece after the other:

```python title="by_hand.py"
import multiprocessing
import os
import signal
import sys


def work(how, answers):
    answers.put(f"{how}: started")
    if how == "exit":
        sys.exit(3)
    if how == "error":
        raise ValueError("bad coffee")
    if how == "killed":
        os.kill(os.getpid(), signal.SIGKILL)


if __name__ == "__main__":
    for how in ("good", "exit", "error", "killed"):
        answers = multiprocessing.SimpleQueue()
        process = multiprocessing.Process(target=work, args=(how, answers))
        process.start()
        text = answers.get()
        process.join()
        print(text, "-> exit code", process.exitcode)
```

```bash hidden
python3 by_hand.py 2>/dev/null
```

```text
good: started -> exit code 0
exit: started -> exit code 3
error: started -> exit code 1
killed: started -> exit code -9
```

1. `Process(target=..., args=...)`, `start` and `join` are the same as with threads. But an exception does **not** come back. You only learn how it ended.
2. **`process.exitcode`** says it after `join()`: 0 is good, 1 is an exception, and any other positive number comes from `sys.exit`. A **negative** number is a signal: -9 was killed with `SIGKILL`, -15 ended with `SIGTERM`. `None` means that it is still running.
3. **First `get()`, then `join()`.** What a process puts into a queue goes through a pipe, and a pipe only holds about 64 KiB. If there is more in it, the process cannot end before somebody has read it. If you wait for its end first, both wait forever.

Three things more:

- **`Value`** is a single number that all processes see: `counter = multiprocessing.Value("i", 0)`, where `"i"` stands for integer. Its lock protects only one reading or one writing. `counter.value += 1` is both, so additions get lost. Write `with counter.get_lock(): counter.value += 1`.
- **`shared_memory`** is a piece of memory that several processes see directly, without packing. It is worth it for large tables of numbers, and is mostly used together with NumPy. An example comes directly below.
- **`Manager`** gives a dictionary that all can use. Each access is a journey to another process, so it is slow. In most cases, returning results is better.

```python title="shared.py"
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.shared_memory import SharedMemory


def fill(name, start, end):
    """Write into a part of the memory that everybody sees."""
    block = SharedMemory(name=name)
    for place in range(start, end):
        block.buf[place] = place % 7
    block.close()


if __name__ == "__main__":
    size = 1_000_000
    block = SharedMemory(create=True, size=size)
    try:
        with ProcessPoolExecutor(2) as pool:
            half = size // 2
            pool.submit(fill, block.name, 0, half).result()
            pool.submit(fill, block.name, half, size).result()
        print("sum:", sum(block.buf[:size]))
    finally:
        block.close()
        block.unlink()
```

```text
sum: 2999997
```

Only the **name** of the block travels to the workers. `block.buf` behaves like a list of bytes. Every process calls `close()` when it no longer needs the block. `unlink()` removes it for all, and is called **exactly once**, by the one who created it, in a `finally`. If you forget it, the memory stays occupied: on Linux, the block is a file under `/dev/shm`.

If you need this often, you are on the way to a system with several programs. Then a real queue is better: in stage 8, you will build one that survives even a power failure.

### Several interpreters in one process

New in Python 3.14: `InterpreterPoolExecutor`. It starts threads, but each one gets its own interpreter with its own GIL. So they calculate in parallel, begin faster than processes, and share nothing by accident.

```python title="interpreters.py"
import os
import time
from concurrent.futures import InterpreterPoolExecutor

from cores import calculate


def who(_):
    return os.getpid()


if __name__ == "__main__":
    start = time.perf_counter()
    with InterpreterPoolExecutor(max_workers=4) as pool:
        list(pool.map(calculate, range(4)))
        print("other processes:", set(pool.map(who, range(4))) - {os.getpid()})
    print(f"4 interpreters: {time.perf_counter() - start:.2f} s")
```

```text title="Example run"
other processes: set()
4 interpreters: 1.28 s
```

Arguments and results are copied between the interpreters, usually packed with `pickle` as with processes. So large objects cost time here, too.

It is still young: not every library with C code works in it, and a crash takes all of them down. Keep it in mind, and take processes for now.

```fact
Google became large with this pattern.
In 2004, two engineers described how they calculate the index of the internet: split, let thousands of cheap computers work, put together, and repeat the pieces whose computer has died. The article "MapReduce" is 13 pages long. From its idea came Hadoop, and a whole branch of industry. Your pool with four processes is the same thing, only smaller.
```

## Worked example

**Problem:** Mira wants to know which hour is the busiest. For this, there are 8 files with cash register logs, 300,000 lines each.

1. **Kind of work?** Taking lines apart: calculating. So processes.
2. **What is a piece?** One file. The worker gets the **path**, not the content.
3. **What comes back?** A small `Counter`, with at most 24 entries.
4. **Putting together:** counters can be added.

`make_logs` only invents the files. `random.seed(1)` makes the "random" numbers the same in every run. `random.choices` picks `k` values from the hours, and `weights` says how likely each one is: 7 o'clock with weight 9 comes nine times as often as 20 o'clock with weight 1.

```python title="busiest.py"
import pathlib
import random
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor


def make_logs(directory, files=8, lines=300_000):
    random.seed(1)
    directory.mkdir(exist_ok=True)
    for number in range(files):
        hours = random.choices(range(7, 21), weights=[9, 8, 5, 3, 4, 7, 6, 3, 2, 3, 5, 4, 2, 1], k=lines)
        rows = (f"2026-12-{number + 1:02} {hour:02}:15 till-1 sale 390\n" for hour in hours)
        (directory / f"day{number}.log").write_text("".join(rows))


def hours_of(path):
    """Count the sales of each hour in one file."""
    counts = Counter()
    with open(path, encoding="utf-8") as file:
        for line in file:
            _day, clock, _till, kind, _cents = line.split()
            if kind == "sale":
                counts[int(clock[:2])] += 1
    return counts


def hours_of_all(paths, workers):
    total = Counter()
    with ProcessPoolExecutor(workers) as pool:
        for counts in pool.map(hours_of, paths):
            total += counts
    return total


if __name__ == "__main__":
    make_logs(pathlib.Path("logs"))
    paths = sorted(pathlib.Path("logs").glob("*.log"))
    for workers in (1, 2, 4):
        start = time.perf_counter()
        total = hours_of_all(paths, workers)
        print(f"{workers} workers: {time.perf_counter() - start:.2f} s, {total.most_common(2)}")
```

```text title="Example run"
1 workers: 1.45 s, [(7, 348356), (8, 309751)]
2 workers: 0.55 s, [(7, 348356), (8, 309751)]
4 workers: 0.38 s, [(7, 348356), (8, 309751)]
```

Compare with Amdahl: not quite four times, because starting the processes also counts. The first line looks a little too bad: it is the first one to read the files, and it starts the helper process for all. Such side effects are the reason why you measure several times, and never trust a single number. But the same numbers every time, and this is the more important result. **A parallel program must give the same answer as the slow one.** Therefore, keep the slow way as a test.

## Demo lab

Files are in
[`labs/programming/python/29-processes`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/29-processes).

What do you do if it is **one** huge file? You split it at places where a line ends. Each worker opens the file itself, jumps to its beginning, and reads up to its end. Write `logcount.py`:

1. `split(path, parts)` returns a list of `(start, end)` in bytes. Together, they cover the file without gaps and without overlaps, in the right order. Each piece begins at the beginning of a line. There are at most `parts` pieces, none of them is empty, and an empty file gives `[]`.
2. `count_piece(path, start, end)` returns a `Counter` of the first word of each line between these positions. Open the file in binary mode (`"rb"`), so that bytes and positions fit together. The words in the counter are text, not bytes.
3. `count(path, workers)` splits the file into 4 pieces per worker, counts them with a process pool, and returns the sum as a `Counter`.
4. If `count_piece` raises an exception, `count` passes it on.
5. `python3 check.py ~/python/logcount.py`. Expected: `7 of 7 correct`.

You need two methods of files: `file.seek(position)` jumps to a byte, and `file.tell()` says where you are. Tip for `split`: jump to the place where a cut would be ideal, and read to the end of the line with `readline()`.

Tip for `count`: the worker function needs three arguments. `pool.map(f, list_a, list_b, list_c)` takes one from each list for every call, and `itertools.repeat(path)` is a list that always gives the same thing. Or use `submit`.

<details>
<summary>Solution</summary>

```python title="logcount.py" norun
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat


def split(path, parts):
    """Return at most `parts` byte ranges that end at line ends and cover the whole file."""
    size = os.path.getsize(path)
    cuts = {0, size}
    with open(path, "rb") as file:
        for number in range(1, parts):
            file.seek(max(0, size * number // parts - 1))
            file.readline()
            cuts.add(file.tell())
    ordered = sorted(cuts)
    return list(zip(ordered, ordered[1:]))


def count_piece(path, start, end):
    """Count the first word of each line in a byte range."""
    counts = Counter()
    with open(path, "rb") as file:
        file.seek(start)
        while file.tell() < end:
            words = file.readline().split(maxsplit=1)
            if words:
                counts[words[0].decode()] += 1
    return counts


def count(path, workers):
    """Count the first word of each line of a file with several processes."""
    pieces = split(path, workers * 4)
    total = Counter()
    with ProcessPoolExecutor(workers) as pool:
        starts = [start for start, _end in pieces]
        ends = [end for _start, end in pieces]
        for counts in pool.map(count_piece, repeat(path), starts, ends):
            total += counts
    return total
```

`pool.map` takes several lists, like the normal `map`, and `repeat(path)` gives the same path again and again. The `- 1` in `split` takes care of the case that a cut lies exactly at the beginning of a line. A set removes double cuts, which happen with very long lines. This way, tools with "parallel" in their name read files of many gigabytes.

</details>

## Exercises

**Recall**

1. Why do processes help with calculating work, and threads do not?
2. Why does a program with a process pool need `if __name__ == "__main__":`?
3. What does "a function travels as its name" mean?

**Apply**

4. Change `cores.py` to 8 processes on your 4 cores. What do you expect? Measure.
5. Write a program that calculates the SHA-256 of all files of a directory with a process pool. (With a file that was opened with `"rb"`: `hashlib.file_digest(file, "sha256").hexdigest()`)
6. How many times faster does a task become at most with 8 cores, if 25 percent of it cannot be divided?

**Troubleshoot**

7. `_pickle.PicklingError: Can't pickle <function <lambda> ...>`. What do you do?
8. A program worked with Python 3.12. With 3.14, a worker says `KeyError`, since a global dictionary is empty. Explain it.
9. With 4 processes, your program takes twice as long as with one. Name two possible reasons.

**Design**

10. 10,000 photos, each 5 megabytes, should be made smaller. What does the worker get, and what does it return?
11. A program downloads 1,000 files, and unpacks them. The download waits, and the unpacking calculates. How do you build it?
12. A run of 6 hours breaks off after 5 hours, because one worker has died. How do you design it so that this does not hurt?

<details>
<summary>Solutions</summary>

1. Each process has its own interpreter, and thus its own GIL.
2. A new process reads the file. Without the guard, it would start processes again.
3. Only module and name are sent. The function must be found under this name in the other process.
4. About the same as with 4: there are only 4 cores, and changing costs a little.
5. ```python title="hashes.py"
   import hashlib
   import pathlib
   import sys
   from concurrent.futures import ProcessPoolExecutor


   def digest(path):
       with open(path, "rb") as file:
           return hashlib.file_digest(file, "sha256").hexdigest()


   if __name__ == "__main__":
       paths = [p for p in sorted(pathlib.Path(sys.argv[1]).iterdir()) if p.is_file()]
       with ProcessPoolExecutor() as pool:
           for path, value in zip(paths, pool.map(digest, paths)):
               print(value, path)
   ```

   `hashlib` gives the GIL away with large data, so a thread pool would do just as well here. Measure!
6. `1 / (0.25 + 0.75 / 8)`, so about 2.9 times.
7. Write a normal function at the top level of the file. If it needs a fixed argument, `functools.partial(function, value)` can travel.
8. Since 3.14, `forkserver` is the standard on Linux instead of `fork`. The worker no longer gets a copy of the filled memory. Hand over the data, or load it in an `initializer`.
9. The pieces are too small, or the arguments and results are too large, so that packing dominates. Or the memory is full, and the computer swaps.
10. It gets the path of the photo and the path of the result. It returns the name, and perhaps the new size.
11. A thread pool for the download, which hands the paths to a process pool. The thread that downloads can call `processes.submit(unpack, path)`. In between, a limit, so that the disk does not fill up.
12. One result file per piece, written completely and then renamed. At the start, skip everything that is already there. Then a second start continues where the first one stopped.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory calculates the sales of each branch, and Sam has "only quickly" made it parallel:

```python title="broken.py" norun
from concurrent.futures import ProcessPoolExecutor

SALES = {
    "station": "390 250 410",
    "harbour": "450 450",
    "market": "390 2S0",
    "airport": "250",
}
totals = {}


def add_up(branch):
    totals[branch] = sum(int(cents) for cents in SALES[branch].split())


with ProcessPoolExecutor(4) as pool:
    pool.map(add_up, SALES)

for branch in SALES:
    print(branch, totals.get(branch, "nothing"))
```

**What Lena reports:** "First came a wall of errors. Sam added a line, and now it says that nobody has sold anything. Not a single error message."

The right output:

```text title="Example run"
station 1050
harbour 900
market ERROR invalid literal for int() with base 10: '2S0'
airport 250
```

<details>
<summary>Solution</summary>

1. The guard `if __name__ == "__main__":` is missing. This is the line that Sam added.
2. Each worker fills its own `totals`. The function must **return** the sum.
3. Nobody reads the results of `pool.map`, so the mistake in `market` (an `S` instead of a `5`) is invisible. If you simply read them in a loop, the first exception ends the loop, and the airport would be missing. Therefore, `submit` for each branch, and `result()` in a `try`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which work gets faster with a process pool?
- Asking 200 servers
+ Making 10,000 pictures smaller
- Waiting for a database
! Calculating work, one core each.

? A worker appends something to a global list. What does the main program see?
+ Nothing
- The new entry
- An error
! Each process has its own memory.

? Type the special name with which you compare `__name__`, so that the file can be read by a worker without harm.
= __main__
= "__main__"
! `if __name__ == "__main__":`

? What is best to send to a worker that should change a large file?
- The content of the file
- The open file
+ The path
! An open file cannot travel, and the content is expensive.

? A pool does 20,000 tiny tasks, and is slower than a simple loop. What is the first remedy?
- More processes
+ Larger pieces, for example with `chunksize`
- Threads
! Each journey costs time.

? Half of a task cannot be divided. How much faster can it become at most, with any number of cores?
+ Twice
- Ten times
- Without limit
! The undivided half remains.

? A container has the limit `cpu: "2"` on a machine with 64 cores. How many workers does a pool start without a number?
- 2
+ 64
- 1
! Python does not see a share of time. Set the number yourself.

? What does `BrokenProcessPool` tell you?
- A function has raised an exception
+ A worker process has died, often killed because of too little memory
- The pool has been closed twice
! All open tasks of this pool are lost.

? Which way to start is the standard on Linux since Python 3.14?
- `fork`
+ `forkserver`
- `spawn`
! So global variables are no longer copied from the running program.

? How do you check that a parallel program calculates correctly?
- It ends without an error
- It is faster
+ Its result is the same as that of the simple version
! Keep the simple version as a test.
```

## Common mistakes

- **Making something parallel before you have measured.** Often, a better data structure brings a hundred times, and four cores only four.
- **Sending large objects back and forth.** Packing then costs more than the calculation.
- **A pool inside a pool.** 8 × 8 processes push each other aside. It also happens invisibly: NumPy starts threads of its own for large matrices, one per core. In a process pool, that is processes × cores. Set the environment variables `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1` before NumPy is imported.
- **Opening a connection before starting,** and using it in the workers.

## In production

- **Limits:** set the number of workers from outside, and note cores and memory per worker in the description of the service.
- **Signals:** if somebody ends the main program with `SIGKILL`, workers can remain. With `SIGTERM`, end the pool in an orderly way.
- **More than one computer:** if one machine is not enough, look at a job queue such as Celery, or at Kubernetes jobs. For tables, there are Polars, DuckDB and Spark, which make themselves parallel.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | Not needed: [goroutines](/programming/go/20-goroutines/) use all cores in one process. Splitting and joining remain the same |
| Rust | Threads calculate on all cores. With the library `rayon`, `.iter()` becomes `.par_iter()`, and that is all |
| Bash | `xargs -P 4 -n 1 program` or GNU `parallel` start several processes, one per file. For finished programs, this is often the shortest way |

## Oral questions

1. *Thread or process?* Strong answer: waiting against calculating, shared against own memory, costs of the start and of packing. ([The basics first](#the-basics-first))
2. *What can be sent to a worker?* Strong answer: pickle, function by name, no locks and connections, paths instead of contents. ([What may travel?](#what-may-travel))
3. *Why does it not become 64 times as fast with 64 cores?* Strong answer: Amdahl, journeys, memory. ([The part that cannot be divided](#the-part-that-cannot-be-divided))
4. *Your pool dies in the container. How do you search?* Strong answer: `OOMKilled`, number of workers, share of time, memory per worker. ([If a worker dies](#if-a-worker-dies))
5. *What is the difference between fork and spawn?* Strong answer: copy or fresh start, threads and locks, the change in 3.14. ([How a process begins](#how-a-process-begins))

## Cheat sheet

| Task | How |
| --- | --- |
| Pool | `with ProcessPoolExecutor(4) as pool: pool.map(f, things, chunksize=100)` |
| Guard | `if __name__ == "__main__":` |
| Prepare each worker | `initializer=prepare, initargs=(...)` |
| Fresh workers | `multiprocessing.Pool(4, maxtasksperchild=100)`, or a new pool per batch. `max_tasks_per_child` of the executor can hang before Python 3.15 |
| Cores for me | `os.process_cpu_count()`, set with `PYTHON_CPU_COUNT` |
| End hard | `pool.terminate_workers()`, `pool.kill_workers()` |
| Another way to start | `mp_context=multiprocessing.get_context("spawn")` |
| Can it travel? | `pickle.dumps(thing)` |

## Primary sources

- Python documentation: [`concurrent.futures`](https://docs.python.org/3/library/concurrent.futures.html#processpoolexecutor), [`multiprocessing`](https://docs.python.org/3/library/multiprocessing.html), [`pickle`](https://docs.python.org/3/library/pickle.html)
- [MapReduce, 2004](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)

```next
All four cores are working, and the photos are done before the coffee is.
In the web shop, there is now a page with live prices. 8,000 guests have it open at the same time, and each one is waiting for the next change. 8,000 threads? Your server puts its hands up. There is a way with a single one.
/programming/python/30-asyncio/ | asyncio
```
