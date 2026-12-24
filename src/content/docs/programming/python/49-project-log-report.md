---
title: "Project: log report"
description: Build a program that reads millions of log lines in a little memory, and says in seconds who asks the most, which pages are slow, and what is failing.
sidebar:
  label: "Project: log report"
  order: 49
---

*Tested with Python 3.14.6 on Linux with 4 CPU cores. Standard library only. Time: about two evenings.*

```story
Monday morning. On the server lies a file, 2 gigabytes, one line per request. It has been growing for months, and nobody has ever opened it.
"Which page is the slowest?" asks Mira.
Sam opens the file in the editor. The laptop starts to blow warm air. After four minutes, the editor disappears.
"Everything we want to know is in there," says Lena. "It just tells it in the wrong order."
```

```guess
? You want the time that 95 % of all requests stay below, for 50 million requests. How many of the 50 million times must you keep in memory?
- All of them, otherwise it is only guessed
- About 5 %
+ None. About 100 counters are enough, if a deviation of a few percent does not matter
! You will build this: boxes whose size grows with the value. The result is off by at most 5 %, and the memory stays the same for a thousand lines or a billion.
```

## What you build

```mermaid
flowchart LR
  F1["access.log"] --> P["line.py<br/>text to record"]
  F2["access.log.1.gz"] --> P
  P --> S["stats.py<br/>count, never collect"]
  S --> R["report.py<br/>text or JSON"]
```

Three parts, and none knows more than it needs: one understands a line, one counts, one shows. In the end, a package that is started with `python3 -m logreport access.log*`.

```cards
eye | From lesson 4 and 24 | Take a line apart, dates with a time zone
pipe | From lesson 12 | Generators: one line at a time
terminal | From lesson 22 | Options, standard input, exit codes
gear | From lesson 29 | Several files on several cores
```

:::tip[How to work]
Read the description of a step, and try it yourself first. Then compare. Your solution may look different. `check.py` in the lab only looks at what comes out.
:::

## Prerequisites

- [Generators](/programming/python/12-generators/), [Command-line tools](/programming/python/22-command-line-tools/)
- [Data formats](/programming/python/24-data-formats/), [Processes](/programming/python/29-processes/), [Performance](/programming/python/34-performance/)
- [Regular expressions](/programming/python/56-regular-expressions/), for the search patterns

## Step 0: a log to practise with

You probably do not have a busy web server at home. So this program writes a log, with everything that real ones contain: numbers in the paths, broken lines, and one page that is slow only sometimes.

```python title="make_log.py"
"""Write an invented access log in the format of nginx, plus the duration at the end."""

import datetime
import random
import sys

count, seed = int(sys.argv[1]), int(sys.argv[2])
dice = random.Random(seed)
now = datetime.datetime(2027, 3, 1, 6, 0, tzinfo=datetime.UTC) + datetime.timedelta(days=seed)
for number in range(count):
    now += datetime.timedelta(seconds=dice.expovariate(5))
    path, usual = dice.choices(
        [("/menu", 0.004), ("/orders/{}", 0.012), ("/orders", 0.030), ("/report", 0.8), ("/wp-login.php", 0.001)],
        [50, 30, 15, 1, 4],
    )[0]
    path = path.format(dice.randrange(1, 99999)) + dice.choice(["", "", "?lang=en"])
    status = 404 if "wp-" in path else dice.choices([200, 500, 302], [978, 2, 20])[0]
    seconds = usual * dice.lognormvariate(0, 0.5) + (2 if status == 500 else 0)
    address = "203.0.113.66" if "wp-" in path else f"10.0.{dice.randrange(4)}.{dice.randrange(250)}"
    stamp = now.strftime("%d/%b/%Y:%H:%M:%S +0000")
    print(f'{address} - - [{stamp}] "GET {path} HTTP/1.1" {status} {dice.randrange(200, 9000)} {seconds:.3f}')
    if number % 10_000 == 77:
        print(r'198.51.100.9 - - [' + stamp + r'] "\x16\x03\x01" 400 150 0.000')
        print("10.0.0.1 - - [cut off in the midd")
```

```bash
python3 make_log.py 300000 1 > access.log
python3 make_log.py 100000 0 | gzip > access.log.1.gz
ls -sh access.log access.log.1.gz
head -3 access.log
```

```text
 25M access.log
1.2M access.log.1.gz
10.0.3.201 - - [02/Mar/2027:06:00:00 +0000] "GET /orders HTTP/1.1" 200 3639 0.046
10.0.2.184 - - [02/Mar/2027:06:00:00 +0000] "GET /menu HTTP/1.1" 200 3948 0.008
10.0.3.185 - - [02/Mar/2027:06:00:00 +0000] "GET /menu HTTP/1.1" 200 675 0.011
```

(`dice.lognormvariate(0, 0.5)` gives random numbers as the durations of real pages have them: most are near 1, and a few are much larger.)

The second line, piece by piece:

| Part | Meaning |
| --- | --- |
| `10.0.2.184` | Who asked |
| `- -` | Two fields for user names. Nearly always empty |
| `[02/Mar/2027:06:00:00 +0000]` | When, with the difference to UTC |
| `"GET /menu HTTP/1.1"` | What: method, path, version |
| `200` `3948` | Status, size of the answer in bytes |
| `0.008` | Duration in seconds. In nginx, you must switch this on: `$request_time` in the `log_format` |

Now and then, the program also writes two broken lines (look at its end). The one with `\x16\x03\x01` is taken from real life: that is somebody speaking HTTPS to an HTTP port. You will find it in each log on the internet.

## Step 1: understand one line

First a place for the program. It is a [package](/programming/python/11-modules-and-packages/), so a directory with an `__init__.py`:

```bash norun
cd ~/python
mkdir -p logreport
touch logreport/__init__.py
```

At the end, it will look like this. All commands on this page run in `~/python`, the directory **above** the package, since `python3 -m logreport` looks for it there:

```tree
title The files at the end
folder ~/python | here you type the commands
  file make_log.py | writes the log to practise with
  file access.log | the log
  folder logreport | the package
    file __init__.py | empty
    file line.py | understands one line
    file stats.py | counts
    file read.py | opens files
    file report.py | shows the result
    file __main__.py | the command
```

**The task:** a function `parse(line)` that returns a record, or `None` if the line cannot be understood. No file, no counting. So it can be tested in a second.

Think first: what may *not* happen? One broken line in 50 million must not stop the program. But it must not disappear silently either. `None` leaves the decision to the one who is asking.

```python title="logreport/line.py"
"""One line of an access log."""

import re
from datetime import datetime
from typing import NamedTuple

LINE = re.compile(
    r'(?P<address>\S+) \S+ \S+ \[(?P<time>\d\d/[A-Z][a-z]{2}/\d{4}(?::\d\d){3} [+-]\d{4})\] '
    r'"(?P<method>[A-Z]+) (?P<path>\S+)[^"]*" (?P<status>\d{3}) (?P<size>\d+|-) (?P<seconds>\d+\.\d+)'
)
NUMBER = re.compile(r"/(\d+|[0-9a-f]{8}-[0-9a-f-]{27})(?=/|$)")


class Record(NamedTuple):
    address: str
    time: str
    method: str
    path: str
    status: int
    seconds: float

    @property
    def moment(self):
        """The time as an object. Expensive, so only when somebody needs it."""
        return datetime.strptime(self.time, "%d/%b/%Y:%H:%M:%S %z")


def parse(line):
    """Return a Record, or None if this is not a proper line."""
    found = LINE.match(line)
    if not found:
        return None
    address, time, method, path, status, _, seconds = found.groups()
    return Record(address, time, method, NUMBER.sub("/{id}", path.partition("?")[0]), int(status), float(seconds))
```

```python title="try_line.py"
from logreport.line import parse

line = '10.0.1.45 - - [02/Mar/2027:06:00:00 +0000] "GET /orders/4711?lang=en HTTP/1.1" 200 812 0.004'
record = parse(line)
print(record)
print(record.moment)
print(parse("10.0.0.1 - - [cut off in the midd"))
```

```text
Record(address='10.0.1.45', time='02/Mar/2027:06:00:00 +0000', method='GET', path='/orders/{id}', status=200, seconds=0.004)
2027-03-02 06:00:00+00:00
None
```

The pattern `LINE` looks frightening, but it is only the table from above, written down from left to right:

| Piece | Fits |
| --- | --- |
| `(?P<address>\S+)` | Everything up to the next space, under the name `address` |
| `\S+ \S+` | The two fields for user names, without a name, since nobody needs them |
| `\[(?P<time>\d\d/[A-Z][a-z]{2}/\d{4}(?::\d\d){3} [+-]\d{4})\]` | The time: `02/Mar/2027`, then three times a colon with two digits, then `+0000`. `(?:...)` only holds together, and does not count as a group |
| `"(?P<method>[A-Z]+) (?P<path>\S+)[^"]*"` | Between the quotation marks: capital letters, the path, and the rest up to the next `"` |
| `(?P<status>\d{3}) (?P<size>\d+\|-)` | Three digits. The size, or a minus sign if there is none |
| `(?P<seconds>\d+\.\d+)` | A number with a point |

It is deliberately strict with the time. Otherwise, a line with `[yesterday]` would be accepted here, and crash later in `strptime`.

Three decisions are hidden in it:

- **`/orders/4711` becomes `/orders/{id}`.** Otherwise, there would be 60,000 "different pages" with one request each. It is the same thought as with [labels in metrics](/programming/python/47-observing/#labels-the-explosion). The second half of `NUMBER` recognises a UUID.
- **Everything after `?` goes away.** For the same reason, and because there are sometimes [secrets](/programming/python/39-security/) in it.
- **`moment` is calculated only on demand.** `strptime` takes longer than all the rest together. Most reports do not need it.

`(?=/|$)` means: a `/` or the end must follow, but it does not belong to the match. So `/orders/4711/items` works, and `/2fa` is left alone.

## Step 2: count without collecting

**The task:** a class `Stats` with `add(record)`. Its memory must depend on the number of *different* pages and addresses, not on the number of lines.

Counting is easy with a [`Counter`](/programming/python/07-dictionaries-and-sets/). The percentile is difficult: "95 % are faster than ..." needs all times, sorted. Or a trick: boxes, whose bounds always grow by the same **factor**, here 1.1:

```python title="logreport/stats.py"
"""Numbers about many records, in little memory."""

import math
from collections import Counter

FACTOR = 1.1


class Times:
    """Durations in boxes that become larger step by step. A percentile is off by at most about 5 %."""

    def __init__(self):
        self.boxes = Counter()
        self.count = 0
        self.total = 0.0
        self.largest = 0.0

    def add(self, seconds):
        self.boxes[math.floor(math.log(max(seconds, 1e-6), FACTOR))] += 1
        self.count += 1
        self.total += seconds
        self.largest = max(self.largest, seconds)

    def quantile(self, q):
        """Return the middle of the box in which this part of all values is reached."""
        rank, seen = q * self.count, 0
        for box in sorted(self.boxes):
            seen += self.boxes[box]
            if seen >= rank:
                return min(FACTOR ** (box + 0.5), self.largest)
        return 0.0

    def merge(self, other):
        self.boxes += other.boxes
        self.count += other.count
        self.total += other.total
        self.largest = max(self.largest, other.largest)


class Stats:
    def __init__(self):
        self.bad = 0
        self.addresses = Counter()
        self.statuses = Counter()
        self.errors = Counter()
        self.pages = {}

    @property
    def count(self):
        return self.statuses.total()

    def add(self, record):
        self.addresses[record.address] += 1
        self.statuses[record.status] += 1
        if record.status >= 500:
            self.errors[record.path] += 1
        if record.path not in self.pages:
            self.pages[record.path] = Times()
        self.pages[record.path].add(record.seconds)

    def merge(self, other):
        """Add the numbers of another part."""
        self.bad += other.bad
        self.addresses += other.addresses
        self.statuses += other.statuses
        self.errors += other.errors
        for path, times in other.pages.items():
            self.pages.setdefault(path, Times()).merge(times)
```

How does a box come about? `log(seconds, 1.1)` asks: *1.1 to the power of what gives this number?* Rounded down, this is the number of the box. Between one millisecond and one minute, there are only about 115 of them. Does it stay close enough to the truth?

```python title="try_stats.py"
import random

from logreport.stats import Times

dice = random.Random(1)
exact = sorted(dice.lognormvariate(-4, 1) for _ in range(100_000))
times = Times()
for value in exact:
    times.add(value)
for q in (0.5, 0.95, 0.99):
    real, estimate = exact[int(q * len(exact))], times.quantile(q)
    print(f"p{q * 100:.0f}: exact {real:.4f}  estimated {estimate:.4f}  {estimate / real - 1:+.1%}")
print(len(times.boxes), "boxes for", times.count, "values")
```

```text
p50: exact 0.0183  estimated 0.0192  +4.5%
p95: exact 0.0955  estimated 0.0968  +1.4%
p99: exact 0.1912  estimated 0.1886  -1.3%
86 boxes for 100000 values
```

Nobody has ever made a wrong decision because p95 was 97 ms in place of 95. This is how real monitoring systems do it as well.

And why `merge`? Counters and boxes can simply be added up, percentiles cannot. That will pay off in step 5.

## Step 3: from files to numbers

**The task:** `open_log(name)` returns the lines of a file, a compressed file, or the standard input (`-`). `analyse(lines)` returns a `Stats`. Both work line by line.

```python title="logreport/read.py"
"""From files to Stats."""

import gzip
import sys
from contextlib import nullcontext

from .line import parse
from .stats import Stats


def open_log(name):
    """Open a log for reading, compressed or not. Use it with `with`."""
    if name == "-":
        sys.stdin.reconfigure(errors="replace")
        return nullcontext(sys.stdin)
    opener = gzip.open if name.endswith(".gz") else open
    return opener(name, "rt", encoding="utf-8", errors="replace")


def analyse(lines, since=None):
    stats = Stats()
    for line in lines:
        record = parse(line)
        if record is None:
            stats.bad += bool(line.strip())
        elif since is None or record.moment >= since:
            stats.add(record)
    return stats


def analyse_file(name, since=None):
    with open_log(name) as lines:
        return analyse(lines, since)
```

- **`errors="replace"`**: strangers write into a log. One byte that is not UTF-8 would otherwise raise a `UnicodeDecodeError` at line 40 million. The standard input is already open when the program starts, so there we set it afterwards, with `reconfigure`.
- **`"rt"`** is needed for `gzip.open`, since it returns bytes otherwise.
- **`nullcontext(x)`** is a `with` that does nothing. It gives back `x`, and does not close `sys.stdin` at the end, because that does not belong to us.

## Step 4: the report

**The task:** the same numbers for people and for programs. So two functions that both get a `Stats`, and a `main` with options.

```python title="logreport/report.py"
"""Show a Stats, for people or for programs."""


def as_data(stats, top):
    """Return everything as simple values, ready for JSON."""
    pages = [
        {
            "path": path,
            "count": times.count,
            "p50": round(times.quantile(0.50), 4),
            "p95": round(times.quantile(0.95), 4),
            "max": times.largest,
            "total": round(times.total, 3),
            "errors": stats.errors[path],
        }
        for path, times in stats.pages.items()
    ]
    pages.sort(key=lambda page: (-page["total"], page["path"]))
    return {
        "requests": stats.count,
        "bad_lines": stats.bad,
        "statuses": {str(status): count for status, count in sorted(stats.statuses.items())},
        "addresses": [
            {"address": address, "count": count}
            for address, count in sorted(stats.addresses.items(), key=lambda pair: (-pair[1], pair[0]))[:top]
        ],
        "pages": pages[:top],
    }


def as_text(data):
    yield f"{data['requests']:,} requests, {data['bad_lines']} lines not understood"
    yield "status: " + "  ".join(f"{status}: {count:,}" for status, count in data["statuses"].items())
    yield ""
    yield f"{'busiest addresses':<34}{'requests':>10}"
    for row in data["addresses"]:
        yield f"{row['address'][:33]:<34}{row['count']:>10,}"
    yield ""
    yield f"{'pages by total time':<34}{'requests':>10}{'p50 ms':>9}{'p95 ms':>9}{'max ms':>9}{'errors':>8}"
    for page in data["pages"]:
        numbers = "".join(f"{page[key] * 1000:>9.0f}" for key in ("p50", "p95", "max"))
        yield f"{page['path'][:33]:<34}{page['count']:>10,}{numbers}{page['errors']:>8,}"
```

**Why sorted by total time?** `/report` takes 0.8 seconds. `/menu` takes 4 ms, but is asked for 50 times as often. The total time says where the server really spends its day, so where an improvement pays off.

```python title="logreport/__main__.py"
"""python3 -m logreport access.log*"""

import argparse
import json
import os
import signal
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import UTC, datetime

from .read import analyse_file
from .report import as_data, as_text
from .stats import Stats


def moment(text):
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a time such as 2027-03-02T06:00") from None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def positive(text):
    if not text.isdecimal() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number from 1")
    return int(text)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="logreport", description="Summarise access logs.")
    parser.add_argument("files", nargs="*", metavar="FILE", help="also .gz, or - for the standard input")
    parser.add_argument("--top", type=positive, default=5, metavar="N", help="rows per table (default: 5)")
    parser.add_argument("--since", type=moment, metavar="TIME", help="ignore older requests, UTC if there is no zone")
    parser.add_argument("--json", action="store_true", help="for programs")
    parser.add_argument("--jobs", type=positive, default=os.process_cpu_count(), metavar="N", help="files at the same time")
    args = parser.parse_args(argv)

    names = args.files or ["-"]
    total, code = Stats(), 0
    if len(names) == 1 or args.jobs == 1:
        results = ((name, analyse_file, (name, args.since)) for name in names)
        pool = None
    else:
        pool = ProcessPoolExecutor(min(args.jobs, len(names)))
        futures = {pool.submit(analyse_file, name, args.since): name for name in names}
        results = ((futures[future], future.result, ()) for future in as_completed(futures))
    for name, get, arguments in results:
        try:
            total.merge(get(*arguments))
        except (OSError, EOFError, zlib.error) as error:
            print(f"logreport: {name}: {error}", file=sys.stderr)
            code = 1
    if pool:
        pool.shutdown()

    data = as_data(total, args.top)
    print(json.dumps(data, indent=2) if args.json else "\n".join(as_text(data)))
    return code


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())
```

This `main` already contains the process pool, which only pays off in step 5. If you write it yourself, begin with the simple loop: `for name in names: total.merge(analyse_file(name, args.since))`. Then read how the pool fits in:

- `results` yields three things per file: its name, a function, and its arguments. Without a pool, this is `analyse_file` itself. With one, it is `future.result`, which only hands over what a worker has already calculated.
- So the loop below is the same for both, and in both cases, an error only appears at `get(*arguments)`, inside the `try`.
- `EOFError` comes from a `.gz` that was cut off, and `zlib.error` from one that is damaged inside. Neither is an `OSError`.

```bash
python3 -m logreport access.log
```

```text
300,000 requests, 60 lines not understood
status: 200: 281,934  302: 5,734  404: 11,760  500: 572

busiest addresses                   requests
203.0.113.66                          11,760
10.0.2.108                               352
10.0.2.241                               341
10.0.2.70                                340
10.0.3.172                               339

pages by total time                 requests   p50 ms   p95 ms   max ms  errors
/report                                3,040      788     1858     4561       9
/orders                               44,638       31       66     2106      91
/orders/{id}                          90,541       12       28     2038     176
/menu                                150,021        4        9     2018     296
/wp-login.php                         11,760        1        2        6       0
```

Read it like Lena:

- **`203.0.113.66`** alone has sent thousands of requests, for `/wp-login.php`. The Blue Cup has no WordPress at all. It is a robot looking for open doors.
- **`/report`** is only 1 % of the requests, but costs the server more time than any other page.
- **`/menu`** has a p95 of 9 ms, and a maximum of 2 seconds. And errors. Look at the last column together with `max`: whatever fails here fails after 2 seconds. That smells of a time limit somewhere behind it.

Three questions for Monday, from 300,000 lines.

`SIGPIPE` with `SIG_DFL`: so the program ends quietly if somebody writes `| head -3` behind it, as other Linux tools do. You know the longer way from [lesson 22](/programming/python/22-command-line-tools/).

## Step 5: quicker, but only after measuring

Is it quick enough, and does the memory really stay small?

```python title="measure.py"
import os
import sys
import time

command = [sys.executable, "-m", "logreport", *sys.argv[1:]]
start = time.perf_counter()
child = os.posix_spawn(command[0], command, os.environ, file_actions=[(os.POSIX_SPAWN_OPEN, 1, os.devnull, os.O_WRONLY, 0)])
_, status, usage = os.wait4(child, 0)
print(f"{time.perf_counter() - start:5.2f} s, at most {usage.ru_maxrss / 1024:3.0f} MB, exit code {os.waitstatus_to_exitcode(status)}")
```

```bash
cat access.log access.log access.log access.log > four.log
echo "one file:      $(python3 measure.py access.log)"
echo "four times it: $(python3 measure.py four.log)"
echo "with --since:  $(python3 measure.py access.log --since 2027-03-02T12:00)"
echo "four files, one core:   $(python3 measure.py --jobs 1 access.log access.log access.log access.log)"
echo "four files, four cores: $(python3 measure.py --jobs 4 access.log access.log access.log access.log)"
```

```text
one file:       1.24 s, at most  19 MB, exit code 0
four times it:  3.81 s, at most  19 MB, exit code 0
with --since:   3.24 s, at most  20 MB, exit code 0
four files, one core:    3.36 s, at most  19 MB, exit code 0
four files, four cores:  1.60 s, at most  22 MB, exit code 0
```

How does `measure.py` measure the memory of *another* program? With [`subprocess`](/programming/python/23-other-programs/), one does not learn it, so we use the tools beneath it. `os.posix_spawn` starts a program. `file_actions` says what is to happen with its files: number 1, the standard output, is opened on `/dev/null`, so thrown away. `os.wait4(child, 0)` waits for its end, and returns three things: the number of the process, its status, and what it has used. `ru_maxrss` in it is the largest memory, in kilobytes. `waitstatus_to_exitcode` turns the status into the usual exit code. That is what `/usr/bin/time -v` does as well.

- **Four times the lines, the same memory.** This was the goal.
- **`--since` costs much more** than everything else, because of `strptime` for each line. In point 2 of "Extend it", you will make exactly this part about five times quicker.
- **Four files on four cores** are more than twice as quick, not four times. Starting the workers costs time, and on a machine with four cores, other programs want to run as well. The longer the files, the less the start matters. The processes only send their finished `Stats` back, a few kilobytes. If you sent every line to a worker instead, it would be slower than with one core.

`usage` only counts the main process here, so the memory of the last line is not the whole truth.

## Step 6: check it

The lab contains `check.py`, which tests your package from the outside, on small logs with known results, and in bad moods: a broken `.gz`, a missing file, bytes that are not text.

```bash norun
cd ~/python
python3 ~/learn/labs/programming/python/49-project-log-report/check.py ~/python/logreport
```

Expected: `9 of 9 correct`. It checks:

| What | Exactly |
| --- | --- |
| `--json` | The keys from `as_data`, percentiles within 6 % |
| Bad lines | Counted, empty ones ignored |
| Paths | Without `?`, numbers and UUIDs as `{id}` |
| `--since`, `--top` | Also with another time zone in the log |
| Wrong usage | Exit code 2, and the wrong value in the message |
| A file that cannot be read | Message with its name, exit code 1, the others are still evaluated |
| `head` | Ends quietly |
| 200,000 lines | At most 60 MB of memory |

## Extend it

1. **A picture of the day:** requests and errors per hour, as a line of blocks (`▁▂▃▅▇`).
2. **Make `--since` quick.** Hint: how many *different* time stamps are there per second?
3. **Follow a file** while it is growing (`--follow`), like `tail -F`, with a new report every 10 seconds. What happens when `logrotate` renames the file?
4. **Who is a robot?** Show addresses with more than 50 % status 404.

<details>
<summary>Hints</summary>

1. A `Counter` with `record.time[:14]` as the key. No `strptime` needed. For the block: `"▁▂▃▄▅▆▇█"[count * 7 // most]`.
2. All lines of one second have the same text. `@functools.lru_cache(maxsize=1000)` around a function that turns the text into a moment. In our log, about five lines fall into each second, so `strptime` costs only about a fifth, and the whole program takes about half the time. With a real server at 500 per second, the cost disappears completely.
3. Read until the end, sleep, read on. After that, compare `os.stat(name).st_ino` with `os.fstat(file.fileno()).st_ino`: if the numbers differ, the name belongs to a new file. Read the old one to its end first.
4. `Stats` needs a second `Counter`: addresses with a 404. Do not forget `merge`.

</details>

## Break-fix scenario

Time limit: 20 minutes. In the lab directory is `broken.py`, a colleague's first version. It has the same task in 40 lines.

```bash norun
python3 broken.py
```

**What Lena reports:** "It says that `/report` takes 2.1 seconds at worst, but guests wait for ten. And it found 0 errors, on the day when everything was down."

The right output:

```text title="Example run"
/menu p95 0.010 s, 0 errors
/report p95 10.100 s, 6 errors
lines not understood: 1
```

<details>
<summary>Solution</summary>

1. The times are sorted as **text**. Then `"10.100"` comes before `"2.100"`, since `1` comes before `2`. Convert them when reading: `float(seconds)`.
2. The six failed requests have a `-` for the size, since no answer was sent. `int("-")` raises a `ValueError`, and the whole line counts as "not understood", together with its status. Look at the number of lines not understood: 7 instead of 1. That was the trace. Use `0 if size == "-" else int(size)`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 7 of 8 before you go on.

```quiz
? Why does `parse` return `None` for a broken line instead of raising an error?
- Errors are slower
+ So that the caller decides, and one line does not stop millions
- Broken lines are not interesting
! They are counted, so that nobody overlooks them.

? What does the memory of the program depend on?
- The number of lines
+ The number of different pages and addresses
- The number of cores
! That is why paths with numbers are combined.

? Why are the bounds of the boxes multiplied by 1.1 each time, and not increased by 1 ms?
- It looks nicer
+ So the relative error stays the same, for 1 ms as well as for 10 s
- `log` is quicker than adding
! With 1 ms each, a minute would need 60,000 boxes.

? How do you combine the p95 of two files?
- The average of the two
- The larger one
+ Add up the boxes, then calculate
! That is what `merge` is for.

? Why are the pages sorted by total time?
+ It shows where the server spends most of its time
- Because it is the easiest thing
- So that the slowest single request is at the top
! Number × duration.

? Which argument of `open` prevents a crash at bytes that are not UTF-8?
= errors="replace"
~ errors='replace'
~ errors=replace
~ errors
! In logs, there is what strangers have sent.

? What do the processes send back to the main process?
- All records
+ One finished `Stats` per file
- The lines that were not understood
! Few, small messages. Otherwise, the transport eats up the gain.

? What makes `--since` slow?
- Comparing two moments
+ `strptime` for each line
- Reading the file twice
! Remember the result per time stamp.
```

## Oral questions

1. *How do you evaluate a 100 GB log with 2 GB of memory?* Strong answer: line by line, count, combine keys, boxes for percentiles. ([Step 2](#step-2-count-without-collecting))
2. *How do you find the page that is worth improving?* Strong answer: number × duration, percentiles instead of the average, errors next to it. ([Step 4](#step-4-the-report))
3. *When does it help to use several processes here, and when not?* Strong answer: work per file, small results, merging, disk as the limit. ([Step 5](#step-5-quicker-but-only-after-measuring))
4. *What do you do with lines that do not fit?* Strong answer: count, show, not stop, test, look at an example. ([Step 1](#step-1-understand-one-line))

## Primary sources

- [nginx: log format and `$request_time`](https://nginx.org/en/docs/http/ngx_http_log_module.html)
- [DDSketch, the paper on boxes with a growing size](https://arxiv.org/abs/1908.10693)
- [re](https://docs.python.org/3/library/re.html), [gzip](https://docs.python.org/3/library/gzip.html)

```next
Two gigabytes of text have become twenty lines and three questions. You have built a tool that you will use at every job from now on.
It tells you what has happened. The next one is about something that has *not* happened, for eleven days, and nobody has noticed: a backup.
/programming/python/50-project-backup-checker/ | Project: backup checker
```
