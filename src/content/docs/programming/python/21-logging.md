---
title: Logging
description: What a program should tell about its night, with levels, handlers, structured JSON logs, request numbers, and what must never be in a log.
sidebar:
  label: Logging
  order: 21
---

*Tested with Python 3.14.6 on Linux. Time: about 75 minutes with the lab.*

```story
At 3:12 a.m., the backup did not run. In the morning, you open the log. It contains 40,000 lines like this:
"here", "here 2", "ok", "in loop", "None".
Somebody had built in `print`, a year ago, while searching for another mistake.
Among them stands one line that would have explained everything. You find it at noon.
```

```guess
? Your program runs fine all night and writes 2 million log lines. Who pays for this?
- Nobody, text is free
+ You: with money for storage, and with time, when you search for the one line that matters
- The users, because the program is much slower
! Good logging is not much logging. It is knowing which questions you will ask in the morning.
```

## The basics first

### A ship's logbook

On a ship, somebody writes down what happens: time, place, event. Not each wave. But the course, a change of the weather, a damage. If something goes wrong, others can read the book and understand the night.

`print` is a call across the deck. A **log** has more: the time, how important it is, and who says it.

```python title="first.py"
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

logging.debug("reading line 17")
logging.info("backup started")
logging.warning("disk is 85 percent full")
logging.error("cannot copy orders.db")
```

```text title="Example run"
2026-12-24 09:25:47,038 INFO backup started
2026-12-24 09:25:47,039 WARNING disk is 85 percent full
2026-12-24 09:25:47,039 ERROR cannot copy orders.db
```

1. `basicConfig` is called **once**, at the start of the program. It says from which level on something is written, and what a line looks like.
2. In the format, `%(asctime)s` is replaced by the time (after the comma stand the milliseconds), `%(levelname)s` by the level, and `%(message)s` by your text.
3. The line with `debug` is missing. `level=logging.INFO` means: "only INFO and more important ones."

**That is the great advantage over `print`:** the lines for searching can stay in the program. Normally they are silent. When you need them, you change **one** word, and not a hundred places.

### Five levels

| Level | Number | Question | Example |
| --- | --- | --- | --- |
| `DEBUG` | 10 | Do I need it only when searching? | `reading line 17` |
| `INFO` | 20 | Is it a normal, important step? | `backup finished, 12 files` |
| `WARNING` | 30 | Is it strange, but it goes on? | `second attempt for web1` |
| `ERROR` | 40 | Did something that was asked for fail? | `cannot copy orders.db` |
| `CRITICAL` | 50 | Can the program itself not go on? | `no connection to the database, stopping` |

A good test for ERROR: **should a human look at it?** If not, it is a WARNING at most. If 300 errors a day are "normal", nobody sees number 301.

```scene
title One message, and its way out
c gear 0,0.7 "Your code" "log.info(...)"
l list 33,0.7 "Logger" "important enough?"
h1 gear 66,0 "Handler 1" "from INFO on"
h2 gear 66,1.4 "Handler 2" "from ERROR on"
o1 file 100,0 "stderr" "all lines"
o2 letter 100,1.4 "alarm" "only the bad ones"
step The code reports something. It does not know where it will land. | c>l "INFO" blue | hi c
step The logger compares the level. Below it, the message ends here, and costs nearly nothing. | l>h1 "yes" green | hi l
step Each handler decides again. The first one writes to the standard error. | h1>o1 "line" green | hi h1
step The second one takes only errors. An INFO does not get through. | | hi h2
step An ERROR goes both ways. | l>h1 "ERROR" red ; l>h2 "ERROR" red ; h2>o2 "alarm" red | hi o1,o2
```

:::tip[First visit?]
Learn `basicConfig`, the five levels, `log = logging.getLogger(__name__)`, and `log.exception` in an `except`. This is enough for a script. Structured logs, request numbers and filters become important when several programs or many users are involved.
:::

## Why this matters

A shop system wrote each failed login into the log, with all fields of the form, "to help with the search". The log went into a central system that 200 employees could read. Many people type their password into the field for the user name, or the right password with a wrong user name. After two years, there were hundreds of thousands of real passwords in plain text. The company had to inform all customers.

Nobody had planned it. It was one line: `log.info("login failed: %s", form)`. A log is a **copy of your data in a place with other rules**: other readers, other storage times, often another country. So this page also has a part about what does not belong there.

## Objectives

After this page you can:

- choose the right level
- set up logging in a program, with a logger for each module
- log errors with their traceback, and only once
- write logs that a machine can search
- connect all lines of one request
- keep secrets out of the log
- find out why a line appears twice or not at all

## Prerequisites

- [Errors](/programming/python/10-errors/), [Modules](/programming/python/11-modules-and-packages/): `__name__`
- [Classes](/programming/python/13-classes/): inheritance
- [JSON](/programming/python/07-dictionaries-and-sets/): dictionaries. The module `json` turns them into text

## Mental model

```mermaid
flowchart LR
  A["logger shop.orders"] -->|"passes on"| B["logger shop"] -->|"passes on"| R["root logger"]
  R --> H["handler + formatter"] --> S["stderr"]
```

There are four parts, and each one has a single task:

| Part | Task |
| --- | --- |
| **Logger** | Has a name, takes the message, checks the level |
| **Handler** | Brings it somewhere: terminal, file, network |
| **Formatter** | Makes a line out of it |
| **Filter** | Can throw a message away, or add something to it |

The names form a tree with dots, like packages. A message climbs up and is given to all handlers on the way. Usually, there is only one, at the very top. **Modules only talk to their logger. The setting is made in one single place: `main`.**

Two rules explain nearly every surprise with levels:

1. **A logger without a level of its own takes the level of the nearest one above it.** `shop.orders` asks `shop`, and `shop` asks the root. `log.getEffectiveLevel()` tells you the result.
2. **The level is checked only once, at the logger that was called.** On its way up, the message is not checked again by the loggers above, only by the handlers.

```scene
title Who decides whether a line appears?
a gear 0,0.7 "shop.orders" "own level: DEBUG"
b gear 36,0.7 "shop" "no level"
c gear 70,0.7 "root" "level: INFO"
h terminal 100,0.7 "handler" "no level"
step `log.debug(...)` in `shop.orders`. This logger has the level DEBUG, so the message may start. This is the only check of a logger. | | hi a
step It climbs up. `shop` does not ask about the level. | a>b "" blue | hi b
step The root has INFO, and still lets it through. The level of the root is only for messages that are given to the root itself, or to loggers without a level of their own. | b>c "" blue | hi c
step The handler could stop it, if it had a level of its own. It has none, so the line appears. | c>h "" green | hi h
```

## In depth

### A logger for each module

```python title="shop/orders.py"
import logging

log = logging.getLogger(__name__)


def accept(order_id, amount):
    log.debug("checking order %s", order_id)
    if amount == 0:
        log.warning("order %s has the amount 0", order_id)
    log.info("order %s accepted", order_id)
```

```python title="main.py"
import logging

from shop.orders import accept


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )
    accept(17, 250)
    accept(18, 0)

    logging.getLogger("shop.orders").setLevel(logging.DEBUG)
    accept(19, 100)


if __name__ == "__main__":
    main()
```

```text title="Example run"
2026-12-24 09:25:47,096 INFO     shop.orders: order 17 accepted
2026-12-24 09:25:47,097 WARNING  shop.orders: order 18 has the amount 0
2026-12-24 09:25:47,097 INFO     shop.orders: order 18 accepted
2026-12-24 09:25:47,097 DEBUG    shop.orders: checking order 19
2026-12-24 09:25:47,097 INFO     shop.orders: order 19 accepted
```

- `__name__` is the name of the module, `shop.orders`. So each line says where it comes from.
- `getLogger` with the same name always gives **the same** object.
- You can change the level of one part of the program, as with the third order. Or make a talkative library quiet: `logging.getLogger("urllib3").setLevel(logging.WARNING)`.
- The library or module never calls `basicConfig`. Otherwise it would decide for the whole program.

| Field in the format | Meaning |
| --- | --- |
| `%(asctime)s` | Time. The form is set with `datefmt` |
| `%(levelname)-8s` | The level, filled up to 8 characters |
| `%(name)s` | Name of the logger |
| `%(message)s` | Your text |
| `%(filename)s:%(lineno)d` | File and line |
| `%(funcName)s` | Function |
| `%(process)d`, `%(threadName)s` | Process number, name of the thread |

### Hand over the values, do not build the text

```python norun
log.debug("order %s of %s", order_id, customer)     # good
log.debug(f"order {order_id} of {customer}")        # works, but
```

In the first form, the text is only put together **if** the line is really written. In the second one, always. The bigger advantage: the pattern `"order %s of %s"` stays the same for all orders. So a tool can count "how often did this message occur?" Inside the message, it is `%s`, for historical reasons. (`%s` takes any value as text, `%d` a whole number, `%.1f` a number with one decimal, and `%r` shows the value as `repr` does, with quotation marks.) If a value is expensive to calculate, ask before: `if log.isEnabledFor(logging.DEBUG):`.

### Errors with a traceback

```python title="copy_all.py"
import logging

log = logging.getLogger("backup")


def copy(name):
    if name == "orders.db":
        raise PermissionError(f"no right to read {name}")


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    failed = 0
    for name in ["menu.txt", "orders.db"]:
        try:
            copy(name)
        except OSError:
            log.exception("cannot copy %s", name)
            failed += 1
        else:
            log.info("copied %s", name)
    log.info("finished, failed=%d", failed)


main()
```

```text title="Example run"
INFO copied menu.txt
ERROR cannot copy orders.db
Traceback (most recent call last):
  File "/home/mira/python/copy_all.py", line 16, in main
    copy(name)
    ~~~~^^^^^^
  File "/home/mira/python/copy_all.py", line 8, in copy
    raise PermissionError(f"no right to read {name}")
PermissionError: no right to read orders.db
INFO finished, failed=1
```

`log.exception` is `log.error` plus the traceback. It belongs only into an `except`. For other levels, there is `exc_info=True`: `log.warning("...", exc_info=True)`.

**Log or raise, but not both.** If each floor logs the error and raises it again, the same mistake appears five times in the log, and in the morning, you search for five mistakes. The rule: whoever **handles** the error logs it. Whoever passes it on is silent.

And for everything that nobody caught, `sys.excepthook` can help: a function that gets each uncaught error before the program ends. So it also lands in the log, in the right format:

```python title="uncaught.py"
import logging
import sys

log = logging.getLogger("backup")


def log_uncaught(kind, error, traceback):
    log.critical("the program ends", exc_info=(kind, error, traceback))


sys.excepthook = log_uncaught
logging.basicConfig(format="%(levelname)s %(name)s %(message)s")
int("ten")
```

```text title="Example run"
CRITICAL backup the program ends
Traceback (most recent call last):
  File "/home/mira/python/uncaught.py", line 13, in <module>
    int("ten")
    ~~~^^^^^^^
ValueError: invalid literal for int() with base 10: 'ten'
```

### Structured logs: lines for machines

"How many orders over 100 euros failed in the harbour yesterday?" From sentences, this is hard to answer. From fields, it is easy. So services write one JSON object per line:

```python title="json_log.py"
import json
import logging
import sys
from datetime import UTC, datetime

STANDARD = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    """Write each message as one JSON object per line."""

    def format(self, record):
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for name, value in vars(record).items():
            if name not in STANDARD:
                entry[name] = value
        if record.exc_info:
            entry["traceback"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def set_up(level=logging.INFO):
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=level, handlers=[handler], force=True)


set_up()
log = logging.getLogger("shop")
log.info("order accepted", extra={"order_id": 17, "branch": "harbour", "cents": 12500})
try:
    1 / 0
except ZeroDivisionError:
    log.exception("order failed", extra={"order_id": 18, "branch": "harbour", "cents": 14000})
```

```text title="Example run"
{"time": "2026-12-24T09:25:47.210+00:00", "level": "INFO", "logger": "shop", "message": "order accepted", "order_id": 17, "branch": "harbour", "cents": 12500}
{"time": "2026-12-24T09:25:47.210+00:00", "level": "ERROR", "logger": "shop", "message": "order failed", "order_id": 18, "branch": "harbour", "cents": 14000, "traceback": "Traceback (most recent call last):\n  File \"/home/mira/python/json_log.py\", line 37, in <module>\n    1 / 0\n    ~~^~~\nZeroDivisionError: division by zero"}
```

1. For each message, `logging` creates a **LogRecord**, an object with all its details. The formatter makes a text out of it.
2. `extra` adds fields of your own as attributes of the record. `STANDARD` contains the names that every record has: `makeLogRecord({})` creates an empty record, `vars(x)` gives the attributes of an object as a dictionary, like `x.__dict__`, and `set` keeps the names. So what is left over is yours. (Do not use one of the standard names for your own field. `extra={"name": "harbour"}` is a `KeyError`, and the same goes for `args`, `module` and `message`. Write `branch_name`.)
3. `getMessage()` puts the values into the message. `created` is the time in seconds, `UTC` the time zone. **Servers write UTC**, so that logs from different places fit together.
4. `default=str` turns everything that JSON does not know into text, such as a `Path`.
5. The traceback is **one** field. So the error stays one line, with `\n` in it, and is not cut into 20 pieces.
6. `StreamHandler(sys.stdout)` writes to an open stream, here the standard output. `setFormatter` gives it our formatter. `handlers=[handler]` uses it instead of the usual one, and `force=True` removes handlers that were there before.
7. `record.exc_info` contains the caught error, if there is one, and `formatException` makes the text of the traceback from it. `timespec="milliseconds"` cuts the time after three decimals.

Now `jq 'select(.message == "order failed" and .branch == "harbour" and .cents > 10000)' yesterday.log` answers the question. (`select` keeps only the objects for which the condition is true.) Or you type the same into the search of your log system. The message itself stays short and constant: `order accepted`. Everything that varies is a field. There are ready libraries for this, such as `structlog` and `python-json-logger`.

### All lines of one request

A web service handles 50 orders at once. Their lines are mixed up. So each request gets a number at the entrance, and each line carries it:

```python title="request_id.py"
import logging
from contextvars import ContextVar

request_id = ContextVar("request_id", default="-")


class AddRequestId(logging.Filter):
    def filter(self, record):
        record.request_id = request_id.get()
        return True


handler = logging.StreamHandler()
handler.addFilter(AddRequestId())
logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(request_id)s %(message)s")
log = logging.getLogger(__name__)


def pay():
    log.info("payment sent")


def handle(number):
    before = request_id.set(number)
    try:
        log.info("order received")
        pay()
    finally:
        request_id.reset(before)


log.info("service started")
handle("a1f3")
handle("b77c")
```

```text title="Example run"
- service started
a1f3 order received
a1f3 payment sent
b77c order received
b77c payment sent
```

`pay` knows nothing about the number, and it still appears in its line. A `ContextVar` is like a global variable, but **each request has its own value**, even with threads and `asyncio` (stage 5). `set` gives you a kind of receipt that remembers the value from before. `reset` with this receipt puts it back. So one block can stand inside another. The filter does not throw anything away here, since it returns `True`. It only adds a field. And notice where it hangs: **at the handler**. A filter at a logger is asked only for messages that are given to exactly this logger, not for those that climb up from below.

If the service calls another one, it passes the number on, in a header. Then you can follow a single order through ten systems. That is the basic idea of **tracing**.

### Where to?

| Place | When |
| --- | --- |
| Standard error, or standard output | In containers and with systemd. **The program only writes, and somebody else collects.** systemd puts it into the journal, Kubernetes into files that an agent reads |
| A file with `RotatingFileHandler` or `TimedRotatingFileHandler` | On a server without such a system. They begin a new file by size or time, and delete old ones |
| A file with `WatchedFileHandler` | If `logrotate` does this work. A normal `FileHandler` keeps writing into the renamed file. This one looks before each line whether the name still leads to the same file, and opens it again if not |
| syslog, a network service | With handlers of the library. Be careful: what happens if the target is slow or gone? |

Writing to the network directly from the program is tempting and risky. If the log server hangs, your shop hangs. `QueueHandler` and `QueueListener` separate this: the program puts the line into a queue, and a thread of its own sends it:

```python title="queued.py"
import logging
import queue
import time
from logging.handlers import QueueHandler, QueueListener


class SlowHandler(logging.StreamHandler):
    """Play a log server that needs 0.2 seconds per line."""

    def emit(self, record):
        time.sleep(0.2)
        super().emit(record)


lines = queue.Queue(maxsize=1000)
logging.basicConfig(level=logging.INFO, handlers=[QueueHandler(lines)])
listener = QueueListener(lines, SlowHandler())
listener.start()

start = time.perf_counter()
for number in range(3):
    logging.info("order %d", number)
print(f"the shop goes on after {time.perf_counter() - start:.2f} s")
listener.stop()
print(f"all lines are written after {time.perf_counter() - start:.2f} s")
```

```text title="Example run"
the shop goes on after 0.00 s
INFO:root:order 0
INFO:root:order 1
INFO:root:order 2
all lines are written after 0.60 s
```

1. The root logger only has the `QueueHandler`. Putting something into a queue takes microseconds.
2. The `QueueListener` has a thread of its own. It takes each line out of the queue and gives it to the slow handler.
3. `listener.stop()` at the end writes everything that is still waiting. Without it, the last lines are lost, and those are often the interesting ones.
4. `maxsize=1000` is the limit. If the queue is full, `QueueHandler` drops the line and reports a problem on standard error. For a shop, that is the right choice: losing a log line is better than losing an order.

For larger programs, the setting can stand in a dictionary or a file, with `logging.config.dictConfig`:

```python title="config.py"
import logging
import logging.config

logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"short": {"format": "%(levelname)s %(name)s %(message)s"}},
    "handlers": {
        "screen": {"class": "logging.StreamHandler", "formatter": "short"},
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "app.log",
            "maxBytes": 1_000_000,
            "backupCount": 5,
            "level": "ERROR",
            "formatter": "short",
        },
    },
    "loggers": {"urllib3": {"level": "WARNING"}},
    "root": {"level": "INFO", "handlers": ["screen", "file"]},
})

log = logging.getLogger("shop")
log.info("started")
log.error("printer is out of paper")
with open("app.log", encoding="utf-8") as file:
    print("in the file:", file.read())
```

```text title="Example run"
INFO shop started
ERROR shop printer is out of paper
in the file: ERROR shop printer is out of paper
```

| Key | Meaning |
| --- | --- |
| `version` | Always 1. It is the version of this format |
| `formatters`, `handlers`, `loggers` | One entry per part. The name, such as `short` or `screen`, is chosen by you |
| `class` | Which handler |
| `formatter: short` | Points to the entry `short` above |
| `level` at a handler | This handler only takes messages from this level on |
| `filename`, `maxBytes`, `backupCount` | Arguments of the handler. Here: begin a new file at 1 MB, keep 5 old ones |
| `loggers` | Settings for single loggers. Here, the library `urllib3` should only report warnings |
| `root` | The top logger, with the list of its handlers |

`disable_existing_loggers` is `True` by default, and then all loggers that were already created become silent. This has cost many people an afternoon. Always set it to `False`.

### What never belongs into a log

- Passwords, keys, tokens, cookies, complete headers and complete forms
- Card numbers, health data, and as few personal data as possible. The number of the customer instead of name and address
- Complete content from users without a check

The last point has two reasons. The amount: somebody sends 5 MB. And **forged lines**:

```python title="forged.py"
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
name = "tom\nINFO login of admin successful"
logging.warning("login failed: %s", name)
logging.warning("login failed: %r", name)
```

```text title="Example run"
WARNING login failed: tom
INFO login of admin successful
WARNING login failed: 'tom\nINFO login of admin successful'
```

In the first case, the user has written a line into your logbook. With `%r`, or with JSON, the line break stays visible as `\n`, and it is one line.

The best protection is **not to hand it over**. As a second net, a filter can blacken known patterns in the finished text:

```python title="blacken.py"
import logging
import re

SECRET = re.compile(r"\b(password|token|key)=\S+", re.IGNORECASE)


class HideSecrets(logging.Filter):
    def filter(self, record):
        record.msg = SECRET.sub(r"\1=***", record.getMessage())
        record.args = None
        return True


handler = logging.StreamHandler()
handler.addFilter(HideSecrets())
logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(message)s")
logging.info("calling %s?token=%s", "https://api.example/orders", "s3cr3t")
```

```text title="Example run"
calling https://api.example/orders?token=***
```

`getMessage()` puts the values into the text, the pattern (see [Regular expressions](/programming/python/56-regular-expressions/)) replaces the secret, and the result becomes the new message. `args = None` is necessary, because the values are already in it. In the lab, you do the same for the fields in `extra`. But no filter knows all secrets. For your own classes, `field(repr=False)` in a data class helps: then the password does not appear when the object is logged.

### How much?

For a service, a good measure is this: **one line at INFO per request**, with everything that matters as fields: what, for whom, result, duration. Plus one line for the start with the version and the settings (without secrets), and one for the stop.

If a line appears 10,000 times per second, it is not a log line, but a **metric**: a number that you count, and of which you see a curve. Logs tell the story of one case, metrics show the state of the whole, traces the way through several systems. More in [observability](/observability/).

### Twice, or not at all

| You see | Reason |
| --- | --- |
| Nothing below WARNING | No setting was made. The default is WARNING |
| `basicConfig` has no effect | There was already a handler, for example from an earlier call. `force=True`, or call it only once |
| Each line twice | A handler at a logger **and** one at the root. The message climbs up. Attach handlers only at the top, or set `log.propagate = False` |
| Lines multiply with each call | `addHandler` in a function that runs several times |
| One module is silent | `disable_existing_loggers`, or its own level is too high |
| Nothing in the test | pytest catches it. Use the fixture `caplog`: `assert "no paper" in caplog.text` |
| A line such as `WARNING:root:disk 91 %` | No format was set. These are the level, the name of the logger, and the text. `root` means that somebody called `logging.warning(...)` directly |

With `caplog`, you can also test more exactly. `caplog.records` is the list of the records, each with `.levelname`, `.name` and `.getMessage()`. And `with caplog.at_level(logging.INFO, logger="disk"):` sets the level for one block.

```fact
The logbook got its name from a piece of wood.
Sailors threw a log tied to a rope with knots over the stern, and counted the knots that ran through their fingers in half a minute. That was the speed. They wrote it into the "log book". That is also why ships still travel in *knots*.
```

## Worked example

**Problem:** the nightly backup should tell in the morning what happened. Today, it contains 14 `print`.

1. **Write down the questions first.** Did it run at all? Until when? How many files, how many bytes? What failed, and why? With which version and settings?
2. **From the questions to the lines:** one at the start, one per failed file, one at the end with the numbers. Not one per file at INFO, but at DEBUG.
3. **Build it:**

   ```python title="nightly.py"
   import logging
   import sys
   import time

   log = logging.getLogger("nightly")


   def copy(name):
       if name == "orders.db":
           raise TimeoutError("the storage did not answer")
       return 1000


   def backup(names):
       """Copy all files. Return the number of failed ones."""
       start = time.monotonic()
       size = failed = 0
       log.info("backup started files=%d", len(names))
       for name in names:
           try:
               size += copy(name)
           except OSError as error:
               failed += 1
               log.error("copy failed file=%r error=%s: %s", name, type(error).__name__, error)
           else:
               log.debug("copied file=%r", name)
       level = logging.ERROR if failed else logging.INFO
       log.log(level, "backup finished ok=%d failed=%d bytes=%d seconds=%.0f",
               len(names) - failed, failed, size, time.monotonic() - start)
       return failed


   def main():
       level = logging.DEBUG if "--debug" in sys.argv else logging.INFO
       logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(message)s")
       return 1 if backup(["menu.txt", "orders.db", "staff.txt"]) else 0


   sys.exit(main())
   ```

   ```text title="Example run"
   2026-12-24 09:25:47,457 INFO backup started files=3
   2026-12-24 09:25:47,457 ERROR copy failed file='orders.db' error=TimeoutError: the storage did not answer
   2026-12-24 09:25:47,457 ERROR backup finished ok=2 failed=1 bytes=2000 seconds=0
   ```

4. **`name=value` in the text** is a middle way: readable for people, and easy to search. `log.log(LEVEL, ...)` takes the level as a value.
5. **`log.error` instead of `log.exception`:** a timeout of the storage is an expected case. Kind and text are enough. The traceback would only be noise. For unexpected errors, you want it.
6. **What if it does not run at all?** Then there is no line, and nobody complains. No log helps here. You need somebody outside who waits for the line "backup finished" and raises the alarm if it is missing.

## Demo lab

Files are in
[`labs/programming/python/21-logging`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/21-logging).

You write `applog.py`, a small module that all programs of the Blue Cup could use. The check imports it.

1. `set_up(stream, level=logging.INFO)` sets up the root logger with exactly **one** handler that writes to `stream`. If it is called twice, each line still appears once.
2. Each line is one JSON object with the keys `time`, `level`, `logger`, `message`. The time ends with `+00:00`, so it is UTC.
3. Fields from `extra` appear in the object.
4. With `log.exception`, there is a key `traceback`, and it is still a single line.
5. `with request("a1f3"):` is a context manager. All lines in the block, from any logger, have the key `request_id`. Outside of it, the key is missing. Two blocks can be nested, and after the inner one, the outer number is valid again.
6. The values of fields named `password`, `token` or `secret` are replaced by `"***"`.
7. `python3 check.py ~/python/applog.py`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```python title="applog.py" norun
import json
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime

STANDARD = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}
SECRET = {"password", "token", "secret"}
_request_id = ContextVar("request_id", default=None)


class JsonFormatter(logging.Formatter):
    """Write each message as one JSON object per line."""

    def format(self, record):
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if _request_id.get() is not None:
            entry["request_id"] = _request_id.get()
        for name, value in vars(record).items():
            if name not in STANDARD:
                entry[name] = "***" if name in SECRET else value
        if record.exc_info:
            entry["traceback"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def set_up(stream, level=logging.INFO):
    """Send all messages to the stream, one JSON object per line."""
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=level, handlers=[handler], force=True)


@contextmanager
def request(number):
    """Add this number to all lines in the block."""
    token = _request_id.set(number)
    try:
        yield
    finally:
        _request_id.reset(token)
```

</details>

## Exercises

**Recall**

1. Order these levels: WARNING, DEBUG, CRITICAL, INFO, ERROR.
2. Which part decides **where** a line goes, and which one what it **looks like**?
3. What does `log.exception` do in addition to `log.error`?

**Apply**

4. Which level? a) a file was skipped, because it is empty, which happens each night, b) the second of three attempts has failed, c) all three attempts have failed, d) the port is already in use, and the service cannot start, e) the SQL text of each query.
5. Write the line that makes the library `boto3` report only warnings and more.
6. Improve: `log.info(f"User {user} bought {n} things for {cents}")`.

**Troubleshoot**

7. Your module writes `log.info(...)`, and nothing appears. Name two reasons.
8. After a change, each line appears twice. What do you look for?
9. In the log stands `TypeError: not all arguments converted during string formatting`, from `log.info("finished", count)`. What is wrong?

**Design**

10. A service with 2,000 requests per second. Your boss wants "everything logged, just in case". What do you suggest?
11. In the log system, you find access tokens of customers. In which order do you act?
12. How does the on-call person find out that a nightly job did not run at all?

<details>
<summary>Solutions</summary>

1. DEBUG, INFO, WARNING, ERROR, CRITICAL.
2. The handler, and the formatter.
3. It adds the traceback of the current exception.
4. a) INFO, or even DEBUG, since it is normal. b) WARNING. c) ERROR. d) CRITICAL. e) DEBUG.
5. `logging.getLogger("boto3").setLevel(logging.WARNING)`. Usually, you also need it for `botocore`.
6. `log.info("purchase", extra={"user_id": user_id, "items": n, "cents": cents})`, with the number of the customer, not the name. Or `log.info("purchase user_id=%s items=%d cents=%d", user_id, n, cents)`.
7. Nobody has set up logging, so WARNING is the limit. Or the level of the root, of this logger or of the handler is higher.
8. A second handler: at a logger below the root, or a function for setting up that runs twice.
9. There is no `%s` in the text for the value. `logging` reports this on the standard error and goes on, it does not crash the program.
10. One line per request with fields, details only for errors and for a small sample (for example 1 of 100), DEBUG switched on for a short time and for single parts, metrics for quantities, and a storage time of some weeks. Calculate the price: 2,000 lines of 500 bytes per second are 86 GB per day.
11. First stop the source, so that no more come. Then make the tokens invalid, because they must be regarded as stolen. Then delete the lines, also in copies and backups. Find out who could read them, inform the person responsible for data protection, and add a test.
12. By a signal that is missing: the job reports at the end to a monitoring system ("dead man's switch"), and this one raises the alarm if nothing has come by 4 a.m.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory is the logging of a small shop:

```python title="broken.py" norun
import logging
import sys

logging.warning("shop starts")


def get_log(name):
    log = logging.getLogger(name)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    log.addHandler(handler)
    return log


def login(user, password):
    log = get_log("shop.login")
    log.info("login user=%s password=%s", user, password)
    if password != "blue":
        log.error("login failed user=" + user)


def pay(cents):
    log = get_log("shop.pay")
    try:
        100 / cents
    except ZeroDivisionError as error:
        log.error("payment failed", error)


logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(levelname)s %(name)s %(message)s")
login("lena", "blue")
login("tom\nINFO shop.login login user=admin", "red")
pay(0)
```

**What Lena reports:** "Many lines are there twice or three times. The INFO lines are missing. And yesterday, when a colleague switched on INFO for a moment, I could read my password."

The right output, for example (the traceback is allowed to look different):

```text title="Example run"
WARNING root shop starts
INFO shop.login login user='lena'
INFO shop.login login user='tom\nINFO shop.login login user=admin'
WARNING shop.login login failed user='tom\nINFO shop.login login user=admin'
ERROR shop.pay payment failed
Traceback (most recent call last):
  ...
ZeroDivisionError: division by zero
```

<details>
<summary>Solution</summary>

1. `logging.warning(...)` before the setting calls `basicConfig` by itself, without your format. The later `basicConfig` then has no effect, so the level stays at WARNING, and INFO is missing. Put the setting at the top.
2. `get_log` adds a new handler at each call. Therefore the lines multiply. And the message also climbs up to the root. Remove the function, and use `logging.getLogger("shop.login")`.
3. The password is in the message. Take it out. There is no reason for it.
4. The user name can forge a line. Use `%r`.
5. `log.error("payment failed", error)`: a value without `%s` in the text. `logging` prints its own error about it. Use `log.exception("payment failed")`.
6. A wrong password is not an ERROR of the shop. WARNING, or even INFO, is right.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the advantage of `logging` over `print`?
- It is faster
+ Level, time and target can be changed in one place
- It repairs errors
! The lines for searching can stay in the program, silently.

? The first of three attempts fails, and the second one works. Which level fits?
- `DEBUG`
+ `WARNING`
- `CRITICAL`
! Strange, but it goes on. Nobody has to get up.

? Type the method that logs an error together with its traceback, in an `except`.
= log.exception
= exception
= logging.exception
= log.exception()
! It is `log.error` with `exc_info=True`.

? Where is `basicConfig` called?
- In each module
+ Once, at the start of the program
- In each function that logs
! Modules only use `getLogger(__name__)`.

? Each line appears twice. What is the most probable reason?
+ A handler at a logger and one at the root
- The level is too low
- The disk is full
! A message climbs up the tree.

? Which line is best?
- `log.info("ok")`
- `log.info(f"{form}")`
+ `log.info("order accepted", extra={"order_id": 17})`
! A constant text, and the rest as fields.

? What must never be in a log?
+ Passwords and tokens
- The time
- The number of the request
! A log has other readers and other storage times than your database.

? In which time zone do servers write their logs?
- In that of the administrator
+ In UTC
- In that of the user
! Then the lines of different machines fit together.

? Type the option with which `basicConfig` replaces existing handlers. Write it with its value.
= force=True
! Without it, a second call does nothing.

? A line comes 10,000 times per second. What would be better?
- A faster disk
- The level CRITICAL
+ A metric, so a number that you count
! Logs tell single cases, metrics show quantities.
```

## Common mistakes

- **Logging and raising again.** One mistake, five entries.
- **Everything is INFO, or everything is ERROR.** Then the levels say nothing any more.
- **`except Exception: log.error("error")`.** Which one, where, with what? Without `log.exception`, the most important thing is lost.
- **Settings in a library.** A library uses `getLogger(__name__)` and otherwise stays silent.

## In production

- **systemd:** what you write to the standard error lands in the journal: `journalctl -u backup -p err --since today`. (For the priorities, your program must write in the way that systemd understands, for example with `systemd.journal.JournalHandler`.)
- **Kubernetes:** `kubectl logs` shows only what goes to the standard output and the standard error. A file in the container is invisible, and it is gone after the restart.
- **Storage times** are decided by law, contracts and price, not by the disk. Security events are often kept longer than debug lines.
- **Change the level without a restart:** many services read it again on a signal, or offer an internal address for it.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `log/slog` in the standard library writes structured logs from the start: a message plus pairs of name and value |
| Rust | The crate `tracing` knows not only lines, but also periods of time ("spans"), to which the lines belong |
| Java | SLF4J with Logback. The same tree of loggers. Python has taken the idea from there |

## Oral questions

1. *When ERROR, when WARNING?* Strong answer: should a human act; expected or not; consequences for alarms. ([Five levels](#five-levels))
2. *How does Python decide whether and where a line appears?* Strong answer: logger, level, climbing up, handler, formatter. ([Mental model](#mental-model))
3. *What are structured logs, and why?* Strong answer: fields instead of sentences, searchable, constant message, one line per event. ([Structured logs](#structured-logs-lines-for-machines))
4. *How do you follow one request through several services?* Strong answer: number at the entrance, `ContextVar`, pass it on in a header, tracing. ([All lines of one request](#all-lines-of-one-request))
5. *What does not belong into a log?* Strong answer: secrets, personal data, raw input; and what to do if it has happened. ([What never belongs](#what-never-belongs-into-a-log))

## Cheat sheet

| Task | How |
| --- | --- |
| Set up | `logging.basicConfig(level=logging.INFO, format="...")` |
| In each module | `log = logging.getLogger(__name__)` |
| Write | `log.info("copied %s", name)` |
| With a traceback | `log.exception("...")` |
| Fields | `log.info("...", extra={"order_id": 17})` |
| Make a library quiet | `logging.getLogger("NAME").setLevel(logging.WARNING)` |
| Set up again | `basicConfig(..., force=True)` |
| Large setting | `logging.config.dictConfig({...})` |
| Files that rotate | `logging.handlers.RotatingFileHandler` |
| A value per request | `ContextVar` and a filter |
| In a test | `caplog` |

## Primary sources

- [`logging`](https://docs.python.org/3/library/logging.html), with the [how-to](https://docs.python.org/3/howto/logging.html) and the [cookbook](https://docs.python.org/3/howto/logging-cookbook.html)
- [`contextvars`](https://docs.python.org/3/library/contextvars.html)
- [OWASP: logging cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

```next
Your programs can be installed anywhere, are tested, checked, and tell you about their night. Others can trust them, and so can you.
Lena wants to use your report herself: "But with another month. And only for the harbour. And I do not want to open the file and change something in it." Time to build real tools for real people.
/programming/python/22-command-line-tools/ | Command-line tools
```
