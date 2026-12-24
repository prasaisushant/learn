---
title: "Project: monitoring system"
description: A small Prometheus with an alarm manager. Agents measure, a server stores 18 million values in plain files, rules decide, and only alarms that matter wake somebody up.
sidebar:
  label: "Project: monitoring system"
  order: 55
---

*Tested with Python 3.14.6 on Linux. Standard library only. Time: about two weeks of evenings.*

```story
3:07. Lena's phone rings. "CPU on web2 is above 80 %." She gets up, opens the laptop, looks. 41 %.
3:19. "CPU on web2 is above 80 %." 3:20. "CPU on web2 is OK." 3:21. "CPU on web2 is above 80 %."
At 3:22, she puts the phone into the drawer of the kitchen table, under the tea towels.
At 4:10, the disk of db1 is full. No café can take an order. The phone rings under the tea towels, eleven times.
"The alarm worked," says Sam in the morning. "No," says Lena. "It has taught me not to listen."
```

```guess
? Which part of a monitoring system is the most difficult one?
- Measuring many values every few seconds
- Storing millions of values
+ Deciding when to say nothing
! Measuring and storing are 150 lines, and you know everything that is needed. An alarm that is believed is the real work.
```

## What you build

It is called `lookout`, and consists of the same parts as Prometheus and its Alertmanager:

```mermaid
flowchart LR
  A1["agent on web1"] -->|"POST /push"| S["server"]
  A2["agent on db1"] -->|"POST /push"| S
  S --> D[("store:<br/>16 bytes per value")]
  D --> J["judge:<br/>rules, every 10 s"]
  J --> K["dispatcher:<br/>who must know?"]
  K -->|"wake"| P["Lena's phone"]
  K -->|"tell"| C["chat"]
  S -->|"I am alive"| O["outside service"]
```

There is one difference: with Prometheus, the server fetches the values (*pull*), here, the agents send them (*push*). You will see at the end what that means.

```cards
disk | From lesson 9 and 42 | Files that survive a crash
chart | From lesson 47 | Which values are worth an alarm
run | From lesson 41 | Repeat, buffer, never lose silently
bell | From project 2 | Silence is an alarm too
```

:::tip[How to work]
Each part gets the time as an argument, `now`, and never asks the clock itself. Then you can let a whole night pass in the tests in a tenth of a second. Without this, you would have to wait five minutes for "longer than five minutes".
:::

## Prerequisites

- [Watching a program: traces and metrics](/programming/python/47-observing/), [Living with failure](/programming/python/41-failure/)
- [Threads](/programming/python/28-threads/), [HTTP and APIs](/programming/python/25-http-and-apis/)
- [Project: backup checker](/programming/python/50-project-backup-checker/) for the idea of "too old"
- [Regular expressions](/programming/python/56-regular-expressions/), for the search patterns

Make the package first. All commands on this page run in `~/python`, the directory above it:

```bash norun
cd ~/python
mkdir -p lookout
touch lookout/__init__.py
```

## Step 1: the store

**The task:** keep pairs of time and value, for each server and each metric. Find a time range quickly. Throw old things away cheaply.

First the calculation: 7 servers with 10 metrics each, one value every 10 seconds, 30 days.

```python title="calculate.py"
values = 7 * 10 * (86_400 // 10) * 30
print(f"{values:,} values")
print(f"{values * 16 / 1e6:,.0f} MB with 16 bytes each")
print(f"{values * len('2027-03-14T03:07:10Z web2 cpu_percent 41.25') / 1e6:,.0f} MB as lines of text")
```

```text
18,144,000 values
290 MB with 16 bytes each
780 MB as lines of text
```

**How do you get a value into 16 bytes?** Not as text, but in the form in which the processor itself stores it. The module `struct` translates:

```python title="sixteen.py"
import struct

POINT = struct.Struct("<dd")
raw = POINT.pack(1_800_000_000.0, 41.25)
print(raw.hex(" "), "->", len(raw), "bytes")
print(POINT.unpack(raw))
```

```text
00 00 00 80 74 d2 da 41 00 00 00 00 00 a0 44 40 -> 16 bytes
(1800000000.0, 41.25)
```

`"<dd"` is the pattern: `d` is a `float` with 8 bytes, twice, and `<` fixes the order of the bytes, so that the file can also be read on another computer.

If every entry has the same length, something wonderful happens: **entry number 5,000 is at position 5,000 × 16.** You can jump there without having read anything before it. And since the times are in order, you can search by halving, directly in the file.

```python title="lookout/store.py"
"""Values over time, in plain files: <directory>/<host>/<metric>/<day>, 16 bytes per value."""

import bisect
import math
import os
import re
import struct
import threading
from pathlib import Path

POINT = struct.Struct("<dd")
DAY = 86_400
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}")


class Store:
    def __init__(self, directory, keep_days=30):
        self.directory, self.keep_days = Path(directory), keep_days
        self.lock = threading.Lock()
        self.newest = {}  # (host, metric): (time, value)
        for path in sorted(self.directory.glob("*/*/*")):
            size = path.stat().st_size
            if size % POINT.size:  # a crash in the middle of writing
                os.truncate(path, size - size % POINT.size)
            if size >= POINT.size:
                key = path.parent.parent.name, path.parent.name
                self.newest[key] = self._point(path, path.stat().st_size // POINT.size - 1)

    def _path(self, host, metric, day):
        return self.directory / host / metric / f"{day:06}"

    @staticmethod
    def _point(path, number):
        with open(path, "rb") as file:
            file.seek(number * POINT.size)
            return POINT.unpack(file.read(POINT.size))

    def add(self, host, metric, when, value, now):
        """Store one value. Return False if we already have it, or a newer one."""
        for name in (host, metric):
            if not NAME.fullmatch(name):
                raise ValueError(f"not a good name: {name!r}")
        if not (math.isfinite(when) and math.isfinite(value)):
            raise ValueError(f"{host} {metric}: {value} is not a usable number")
        if when > now + 60:
            raise ValueError(f"{host} {metric}: the time is {when - now:.0f} s in the future")
        with self.lock:
            if (host, metric) in self.newest and when <= self.newest[host, metric][0]:
                return False
            if when < now - self.keep_days * DAY:
                return False
            path = self._path(host, metric, int(when // DAY))
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "ab") as file:
                file.write(POINT.pack(when, value))
            self.newest[host, metric] = when, value
            return True

    def metrics(self):
        """Return all pairs (host, metric)."""
        with self.lock:
            return sorted(self.newest)

    def points(self, host, metric, start, end):
        """Return all (time, value) with start <= time <= end."""
        found = []
        for day in range(int(start // DAY), int(end // DAY) + 1):
            try:
                with open(self._path(host, metric, day), "rb") as file:
                    count = os.fstat(file.fileno()).st_size // POINT.size

                    def time_of(number, file=file):
                        file.seek(number * POINT.size)
                        return POINT.unpack(file.read(POINT.size))[0]

                    first = bisect.bisect_left(range(count), start, key=time_of)
                    last = bisect.bisect_right(range(count), end, key=time_of)
                    file.seek(first * POINT.size)
                    found += POINT.iter_unpack(file.read((last - first) * POINT.size))
            except FileNotFoundError:
                pass
        return found

    def last(self, host, metric, now, within):
        """Return the newest (time, value) up to `now` that is not older than `within` seconds, or None."""
        newest = self.newest.get((host, metric))
        if newest and newest[0] > now:  # somebody asks about the past
            newest = next(reversed(self.points(host, metric, now - within, now)), None)
        return newest if newest and newest[0] >= now - within else None

    def clean(self, now):
        """Delete the days that are too old."""
        limit = int(now // DAY) - self.keep_days
        for path in self.directory.glob("*/*/*"):
            if int(path.name) < limit:
                path.unlink()


def thin(points, start, end, parts):
    """Combine into at most `parts` pieces: a list of (time, lowest, average, highest)."""
    width, pieces = (end - start) / parts, {}
    for when, value in points:
        pieces.setdefault(min(int((when - start) / width), parts - 1), []).append(value)
    return [(start + number * width, min(some), sum(some) / len(some), max(some)) for number, some in sorted(pieces.items())]
```

**How `points` finds the right place without reading everything.** All entries are equally long, and in the order of time. So entry number 5,000 begins at byte `5000 * POINT.size`. `bisect_left(range(count), start, key=time_of)` searches as you do in a dictionary: open it in the middle, then decide for the left or right half. `range(count)` stands for the numbers of all entries. For each number it wants to look at, it calls `time_of`, which reads just this one entry. With 100,000 entries, 17 looks are enough. `bisect_left` gives the first entry from `start` on, `bisect_right` the first one after `end`. And `iter_unpack` cuts the bytes in between into entries.

Four decisions are hidden in it:

- **`when <= newest` is ignored, without an error.** So an agent may send the same values again if it has not received an answer. That is the [key against double execution](/programming/python/41-failure/) once more, and here it costs nothing.
- **A time in the future is an error.** A server whose clock is a year ahead would otherwise block its own series: everything that comes afterwards would be "older".
- **One file per day.** To delete old values, a file is deleted, not rewritten. `clean` is fast, no matter how much is in there.
- **No `fsync`.** If the power fails, about the last half minute is missing, since Linux may keep written data in memory for that long. For orders, that would be unacceptable. For the CPU of 30 seconds ago, it is a good price. If the *program* crashes, nothing is lost, as the operating system already has the values.

`thin` is for drawing: a screen is 1,000 points wide, a week has 60,000 values. Watch what happens if you keep only the average:

```bash
rm -rf /tmp/lookout-try
cat > try_store.py <<'END'
import random
import time

from lookout.store import Store, thin

random.seed(7)
begin = 1_800_000_000
store = Store("/tmp/lookout-try")
clock = time.perf_counter()
for number in range(7 * 8640):
    when = begin + number * 10
    value = 100.0 if number in range(30_000, 30_012) else random.uniform(20, 30)  # two minutes at 100 %
    store.add("web2", "cpu_percent", when, value, now=when)
print(f"stored 7 days in {time.perf_counter() - clock:.1f} s")

end = begin + 7 * 86_400
clock = time.perf_counter()
hour = store.points("web2", "cpu_percent", begin + 4 * 86_400, begin + 4 * 86_400 + 3600)
print(f"{len(hour)} values of one hour in {(time.perf_counter() - clock) * 1000:.2f} ms")
pieces = thin(store.points("web2", "cpu_percent", begin, end), begin, end, 28)
print("highest average:", round(max(piece[2] for piece in pieces), 1))
print("highest maximum:", max(piece[3] for piece in pieces))
END
python3 try_store.py
du -sh --apparent-size /tmp/lookout-try
```

```text
stored 7 days in 1.1 s
361 values of one hour in 1.07 ms
highest average: 25.4
highest maximum: 100.0
945K	/tmp/lookout-try
```

In the average, the two minutes at 100 % have disappeared. Many colourful dashboards do exactly that if you zoom out. So always keep the maximum too.

## Step 2: rules, and a judge

**The task:** out of values, make a decision: is something wrong with this server?

```bash
cat > lookout.toml <<'END'
hosts = ["web1", "web2", "db1"]

[notify]
wake = ["sh", "-c", "cat >> /tmp/lookout-phone"]
tell = ["sh", "-c", "cat >> /tmp/lookout-chat"]

[[rule]]
name = "disk nearly full"
metric = "disk_percent"
above = 90
clear = 85
for = "2m"
level = "wake"
hint = "delete old logs: /var/log/till"

[[rule]]
name = "cpu busy"
metric = "cpu_percent"
above = 80
clear = 60
for = "10m"
level = "tell"

[[rule]]
name = "server silent"
silent = "3m"
level = "wake"
END
```

Three words stand against the night with the tea towels:

| Word | Meaning | Against what |
| --- | --- | --- |
| `for = "10m"` | Only if it has been like this for 10 minutes | Short peaks that end on their own |
| `clear = 60` | It is only over when the value is below 60, and not already at 79.9 | A value that dances around the limit (*flapping*) |
| `level` | `wake` for the phone, `tell` for the chat | Everything being equally loud |

An alarm therefore has three states:

```mermaid
stateDiagram-v2
  [*] --> fine
  fine --> pending: above the limit
  pending --> fine: below the limit
  pending --> firing: long enough
  firing --> fine: below clear
```

```python title="lookout/rules.py"
"""Decide what is wrong. This file knows nothing about messages, and never asks the clock."""

import re
import tomllib
from dataclasses import dataclass

UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86_400}
LEVELS = ("wake", "tell")
FRESH = 120  # a value older than this says nothing about now


class RuleError(Exception):
    """The settings are wrong."""


def seconds(text):
    found = re.fullmatch(r"(\d+)([smhd])", str(text))
    if not found:
        raise RuleError(f"{text!r} is not a time such as \"5m\"")
    return int(found[1]) * UNITS[found[2]]


@dataclass(frozen=True)
class Rule:
    name: str
    level: str
    hold: int
    metric: str | None = None
    above: bool = True
    limit: float = 0
    clear: float = 0
    hint: str = ""

    def is_bad(self, value, already):
        """`already`: the alarm is firing. Then the value must come back further."""
        border = self.clear if already else self.limit
        return value > border if self.above else value < border


def read_rule(entry):
    entry = dict(entry)
    try:
        name, level = entry.pop("name"), entry.pop("level")
        if level not in LEVELS:
            raise RuleError(f"level must be one of {', '.join(LEVELS)}")
        hint = entry.pop("hint", "")
        if "silent" in entry:
            rule = Rule(name, level, seconds(entry.pop("silent")), hint=hint)
        else:
            above = "above" in entry
            limit = entry.pop("above" if above else "below")
            clear = entry.pop("clear", limit)
            if not all(type(one) in (int, float) for one in (limit, clear)):
                raise RuleError("the limit and clear must be numbers")
            if (clear > limit) if above else (clear < limit):
                raise RuleError("clear is on the wrong side of the limit")
            rule = Rule(name, level, seconds(entry.pop("for", "0s")), entry.pop("metric"), above, limit, clear, hint)
    except (KeyError, TypeError, RuleError) as error:
        what = f"{error} is missing" if isinstance(error, KeyError) else error
        raise RuleError(f"rule {name if 'name' in locals() else '?'!r}: {what}") from None
    if entry:
        raise RuleError(f"rule {name!r}: unknown: {', '.join(sorted(entry))}")
    return rule


def load(text):
    """Return (hosts, rules, commands)."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise RuleError(f"not valid TOML: {error}") from None
    rules = [read_rule(entry) for entry in data.get("rule", [])]
    if len({rule.name for rule in rules}) != len(rules):
        raise RuleError("two rules have the same name")
    if not data.get("hosts"):
        raise RuleError("'hosts' is missing: which servers should exist?")

    return data["hosts"], rules, data.get("notify", {})


class Judge:
    """Look at all rules for all servers. `state` contains what is pending or firing."""

    def __init__(self, hosts, rules, store, now, state=None):
        self.hosts, self.rules, self.store, self.begin = hosts, rules, store, now
        known = {(rule.name, host) for rule in rules for host in hosts}
        self.state = {key: entry for key, entry in (state or {}).items() if (entry["rule"], entry["host"]) in known}

    def step(self, now):
        """Bring the state up to date, and return the alarms that are firing: {key: entry}."""
        for host in self.hosts:
            for rule in self.rules:
                key = f"{rule.name} on {host}"
                old = self.state.get(key)
                if rule.metric is None:
                    since, value = self.last_sign(host), None
                    bad = now - since >= rule.hold
                    if old and old["firing"] and since <= max(self.begin, old["fired"]):
                        bad = True  # only a real sign of life ends this alarm, not our own restart
                else:
                    point = self.store.last(host, rule.metric, now, FRESH)
                    if point is None:  # we know nothing. Neither good nor bad news
                        if old and not old["firing"]:
                            del self.state[key]  # the time without values does not count for `hold`
                        continue
                    since, value = now, point[1]
                    bad = rule.is_bad(value, old is not None and old["firing"])
                if not bad:
                    self.state.pop(key, None)
                    continue
                entry = old or {"since": since, "firing": False}
                entry |= {"rule": rule.name, "host": host, "level": rule.level, "hint": rule.hint, "value": value}
                if not entry["firing"] and now - entry["since"] >= rule.hold:
                    entry |= {"firing": True, "fired": now}
                self.state[key] = entry
        return {key: entry for key, entry in self.state.items() if entry["firing"]}

    def last_sign(self, host):
        """When did we last hear from this server? At the earliest, when we began to listen."""
        times = [self.store.newest[key][0] for key in self.store.metrics() if key[0] == host]
        return max([self.begin, *times])
```

Follow one alarm through `step`, with the rule "cpu busy": above 80, clear at 60, for 10 minutes.

| Time | Value | `old` before | What happens | `state` afterwards |
| --- | --- | --- | --- | --- |
| 12:00 | 50 | nothing | 50 is not above 80 | nothing |
| 12:01 | 85 | nothing | Above 80. A new entry, `since` is 12:01 | pending |
| 12:05 | 90 | pending | Still above. Only 4 of 10 minutes | pending |
| 12:11 | 88 | pending | 10 minutes are full, `fired` is 12:11 | **firing** |
| 12:15 | 70 | firing | Now the border is `clear`, 60. Still bad | **firing** |
| 12:20 | 55 | firing | Below 60. The entry is deleted | nothing |

Everything that is in `state` and not firing is on probation. The dispatcher only sees those that fire.


Read these three places again, they are the difference between a toy and a tool:

- **`continue` if there is no fresh value.** If the disk was full and the server then goes silent, "the disk is OK again" would be a lie. So a firing alarm is frozen. One that is only pending begins anew, since nobody knows how the value was in the meantime. The rule `server silent` takes care of the rest.
- **`hosts` is in the settings.** A server that has *never* sent anything does not appear in the data. Only somebody who knows who should be there can notice who is missing.
- **`self.begin`.** If the monitoring itself was off for an hour, all the last values are an hour old. Without this line, its first action would be to wake Lena because of all seven servers. The reverse is just as important: if db1 was already reported as silent *before* the restart, our own restart is no sign of life from db1. The alarm stays until a new value arrives.

And now a CPU that dances around the limit for an hour, once with a naive rule, and once with ours:

```python title="try_rules.py"
import random
import tempfile

from lookout.rules import Judge, Rule
from lookout.store import Store

naive = Rule("naive", "wake", 0, "cpu", True, 80, 80)
better = Rule("better", "tell", 600, "cpu", True, 80, 60)
random.seed(3)
begin = 1_800_000_000
store = Store(tempfile.mkdtemp())
judge = Judge(["web2"], [naive, better], store, begin)
fired = {"naive": 0, "better": 0}
before = {}
for second in range(0, 3600, 10):
    now = begin + second
    store.add("web2", "cpu", now, random.gauss(81, 4) if second < 1800 else random.gauss(95, 2), now)
    firing = judge.step(now)
    for key in firing.keys() - before.keys():
        fired[firing[key]["rule"]] += 1
        if firing[key]["rule"] == "better":
            print(f"better: fires after {second // 60} minutes")
    before = firing
print(fired)
```

```text
better: fires after 39 minutes
{'naive': 44, 'better': 1}
```

In the first half hour, the CPU jitters around 81 %, in the second, it is really stuck at 95 %. The naive rule would have made the phone ring for each jitter. The better one has reported the one thing that happened.

## Step 3: whoever wakes, must have a reason

**The task:** out of firing alarms, make messages. As few as possible, but without ever losing one.

The obvious way: "if an alarm begins, send a message". But what if the sending fails? What if the program restarts right now? What if a switch breaks, and 40 servers go silent at once?

Remember the [configuration tool](/programming/python/54-project-configuration-tool/): describe the state, not the action. Here it works in the same way. There is a list of **what is firing**, and a list of **what we have told people**. The job of the dispatcher is to make the second one equal to the first one.

```python title="lookout/alarms.py"
"""Tell people what they do not know yet. Compare what is firing with what we have told."""

import time


def describe(message):
    """Return the text for a message."""
    lines = []
    for title, word in (("new", "ALARM"), ("still", "STILL"), ("over", "over")):
        rules = {}
        for entry in message[title]:
            rules.setdefault(entry["rule"], []).append(entry)
        for rule, entries in rules.items():
            names = ", ".join(sorted(entry["host"] + (f" ({entry['value']:g})" if entry.get("value") is not None and title != "over" else "") for entry in entries))
            lines.append(f"{word}: {rule}: {names}")
            if title != "over" and entries[0]["hint"]:
                lines.append(f"  -> {entries[0]['hint']}")
    return "\n".join(lines)


class Dispatcher:
    """`send(level, text)` returns True if the message has arrived for certain."""

    def __init__(self, send, wait=30, repeat=4 * 3600, told=None, quiet=None):
        self.send, self.wait, self.repeat = send, wait, repeat
        self.told = told or {}    # key: entry, with the time "told"
        self.quiet = quiet or []  # [{"host": ..., "until": ..., "reason": ...}]

    def step(self, now, firing):
        self.quiet = [one for one in self.quiet if one["until"] > now]
        silenced = {one["host"] for one in self.quiet}
        for level in ("wake", "tell"):
            new = {key: entry for key, entry in firing.items()
                   if entry["level"] == level and key not in self.told and entry["host"] not in silenced}
            if new and now - min(entry["fired"] for entry in new.values()) < self.wait:
                new = {}  # wait a moment: maybe more come, and one message is enough
            still = {key: entry for key, entry in firing.items() if entry["level"] == level and key in self.told
                     and now - self.told[key]["told"] >= self.repeat and entry["host"] not in silenced}
            over = {key: entry for key, entry in self.told.items() if entry["level"] == level and key not in firing}
            if not (new or still or over):
                continue
            message = {"new": list(new.values()), "still": list(still.values()), "over": list(over.values())}
            if not self.send(level, describe(message)):
                continue  # nothing is noted down, so the next step tries it again
            for key, entry in (new | still).items():
                self.told[key] = {**entry, "told": now}
            for key in over:
                del self.told[key]


def when(seconds):
    return time.strftime("%H:%M", time.gmtime(seconds))
```

Look at what you get for free with this idea:

- **Sending fails?** `told` remains unchanged, so in 10 seconds everything is tried again, with the state of *then*.
- **It is over before anybody was told?** Then there is nothing to say. No message, and no "over" for something that nobody knew about.
- **Restart?** Save `told`, load `told`, done.
- **40 servers at once?** One message with 40 names, thanks to `wait`.

Lena's night, simulated: at 1:00, a switch breaks for 20 minutes, which means four servers are silent. At 2:00, the disk of db1 becomes full, and the phone network is down until 2:10. Nobody does anything until 7:00.

```python title="night.py"
import tempfile

from lookout.alarms import Dispatcher, when
from lookout.rules import Judge, Rule
from lookout.store import Store

HOUR = 3600
midnight = 1_800_000_000 // 86_400 * 86_400
servers = ["web1", "web2", "web3", "web4", "db1"]
rules = [Rule("server silent", "wake", 180), Rule("disk nearly full", "wake", 120, "disk", True, 90, 85, "delete old logs")]
attempts = 0


def phone(level, text):
    global attempts
    if 2 * HOUR < now - midnight < 2 * HOUR + 600:
        attempts += 1
        return False
    print(f"--- {when(now)} {level}\n{text}")
    return True


store = Store(tempfile.mkdtemp())
judge, dispatcher = Judge(servers, rules, store, midnight), Dispatcher(phone)
for second in range(0, 7 * HOUR + 600, 10):
    now = midnight + second
    for name in servers:
        if name != "db1" and 1 * HOUR <= second < 1 * HOUR + 1200:
            continue
        full = name == "db1" and 2 * HOUR <= second < 7 * HOUR
        store.add(name, "disk", now, 97 if full else 40, now)
    dispatcher.step(now, judge.step(now))
print(f"--- {attempts} attempts failed in between")
```

```text
--- 01:03 wake
ALARM: server silent: web1, web2, web3, web4
--- 01:20 wake
over: server silent: web1, web2, web3, web4
--- 02:10 wake
ALARM: disk nearly full: db1 (97)
  -> delete old logs
--- 06:10 wake
STILL: disk nearly full: db1 (97)
  -> delete old logs
--- 07:00 wake
over: disk nearly full: db1
--- 45 attempts failed in between
```

A whole night with two real faults: five messages. And every one of them says something that Lena did not know, or has forgotten. (The times are UTC.)

## Step 4: the server

**The task:** accept values, let the judge and the dispatcher run every few seconds, save the state, and show everything.

We take the small HTTP server from the standard library, so that `lookout` needs no installation at all. You have not built one with it yet, so first the smallest one that can do something:

```python title="tiny_server.py"
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def answer(self, text):
        body = text.encode()
        self.send_response(200)                            # HTTP/1.0 200 OK
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()                                 # the empty line
        self.wfile.write(body)

    def do_GET(self):
        self.answer(f"you asked for {self.path}")

    def do_POST(self):
        size = int(self.headers["Content-Length"])
        self.answer(f"you sent {self.rfile.read(size).decode()!r}")

    def log_message(self, text, *values):
        """Do not write a line for each request."""


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
address = f"http://127.0.0.1:{server.server_port}"
print(urllib.request.urlopen(f"{address}/points?host=db1").read().decode())
print(urllib.request.urlopen(f"{address}/push", data=b"42").read().decode())
server.shutdown()
```

```text
you asked for /points?host=db1
you sent '42'
```

- For **each request**, the server creates a new `Handler` object, in a thread of its own. It calls the method whose name is `do_` plus the HTTP method: `do_GET`, `do_POST`.
- `self.path` is the path with everything after the `?`, and `self.headers` are the headers. `self.rfile` is the file from which one **reads** the body, `self.wfile` the one into which one **writes** the answer.
- Port `0` means "any free one". `server_port` says which one it was.
- `urlopen` with `data` sends a `POST`.

Since the server creates the objects itself, you cannot hand anything over to `__init__`. In `serve` below, there is therefore the line `type("OurHandler", (Handler,), {"monitor": monitor, "token": token})`. It creates a subclass while the program is running, with two attributes, and is the short form of `class OurHandler(Handler): monitor = ...; token = ...`.

```python title="lookout/server.py"
"""HTTP around it: accept values, judge every few seconds, show everything."""

import hmac
import html
import json
import logging
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .alarms import Dispatcher
from .rules import Judge, RuleError
from .store import Store, thin

log = logging.getLogger("lookout")
MOST = 5_000_000  # bytes per request


class Monitor:
    """Everything together. All access to judge and dispatcher goes through the lock."""

    def __init__(self, hosts, rules, commands, directory, wait=30, now=None):
        if missing := sorted({rule.level for rule in rules} - commands.keys()):
            raise RuleError(f"there is no command for {', '.join(missing)} under [notify]")
        self.hosts, self.commands = hosts, commands
        self.store = Store(Path(directory) / "values")
        self.path, self.lock = Path(directory) / "state.json", threading.Lock()
        saved = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.judge = Judge(hosts, rules, self.store, now or time.time(), saved.get("alarms"))
        self.dispatcher = Dispatcher(self.send, wait, told=saved.get("told"), quiet=saved.get("quiet"))
        self.last_step, self.cleaned = 0.0, 0

    def run_command(self, name, text):
        """Hand a text to a command. Return True if it was successful."""
        if name not in self.commands:
            return True
        try:
            done = subprocess.run(self.commands[name], input=text + "\n", text=True, capture_output=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired) as error:
            log.error("command %s: %s", name, error)
            return False
        if done.returncode:
            log.error("command %s: exit code %d: %s", name, done.returncode, done.stderr.strip()[-200:])
        return done.returncode == 0

    def send(self, level, text):
        log.info("message (%s): %s", level, text.replace("\n", " | "))
        return self.run_command(level, text)

    def step(self, now):
        with self.lock:
            self.dispatcher.step(now, self.judge.step(now))
            self.save()
            self.last_step = now
        if now // 3600 != self.cleaned:
            self.store.clean(now)
            self.cleaned = now // 3600
        self.run_command("alive", "alive")

    def save(self):
        text = json.dumps({"alarms": self.judge.state, "told": self.dispatcher.told, "quiet": self.dispatcher.quiet})
        new = self.path.with_suffix(".new")
        with open(new, "w") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.replace(new, self.path)

    def silence(self, host, seconds, reason, now):
        if host not in self.hosts:
            raise ValueError(f"{host!r} is not in the settings")
        with self.lock:
            self.dispatcher.quiet.append({"host": host, "until": now + seconds, "reason": reason})
            self.save()

    def push(self, data, now):
        """Store {"host": ..., "points": [[metric, time, value], ...]}. Bad points do not harm the good ones."""
        if data["host"] not in self.hosts:
            raise ValueError(f"{data['host']!r} is not in the settings")
        new, refused = 0, []
        for metric, when, value in data["points"]:
            try:
                new += self.store.add(data["host"], metric, float(when), float(value), now)
            except (ValueError, TypeError) as error:
                refused.append(str(error))
        if refused and len(refused) == len(data["points"]):
            raise ValueError(refused[0])
        return {"new": new} | ({"refused": len(refused), "first": refused[0]} if refused else {})

    def page(self, now):
        """A page for people: one line per series, with a small picture of the last hour."""
        rows = []
        for host, metric in self.store.metrics():
            pieces = thin(self.store.points(host, metric, now - 3600, now), now - 3600, now, 120)
            top = max([100.0, *(piece[3] for piece in pieces)])
            line = " ".join(f"{(piece[0] - now + 3600) / 15:.1f},{30 - piece[3] / top * 28:.1f}" for piece in pieces)
            rows.append(f"<tr><td>{html.escape(host)}<td>{html.escape(metric)}<td>{self.store.newest[host, metric][1]:.1f}"
                        f'<td><svg width="240" height="32"><polyline points="{line}" fill="none" stroke="teal"/></svg>')
        with self.lock:
            alarms = [f"<li>{html.escape(key)}: {'FIRING' if entry['firing'] else 'pending'}" for key, entry in self.judge.state.items()]
        return ('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="10"><title>lookout</title>'
                f"<h1>{len(alarms) or 'No'} alarms</h1><ul>{''.join(alarms)}</ul><table>{''.join(rows)}</table>")


class Handler(BaseHTTPRequestHandler):
    monitor, token = None, ""
    timeout = 20

    def answer(self, code, data, kind="application/json"):
        body = (data if isinstance(data, str) else json.dumps(data)).encode()
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url, now = urlsplit(self.path), time.time()
        if url.path == "/":
            return self.answer(200, self.monitor.page(now), "text/html")
        if url.path == "/health":
            late = now - self.monitor.last_step
            return self.answer(200 if late < 60 else 503, {"last_step_seconds_ago": round(late, 1)})
        if url.path == "/alarms":
            with self.monitor.lock:
                return self.answer(200, self.monitor.judge.state)
        if url.path == "/points":
            query = {key: values[0] for key, values in parse_qs(url.query).items()}
            try:
                start = now - min(float(query.get("seconds", 3600)), self.monitor.store.keep_days * 86_400)
                return self.answer(200, self.monitor.store.points(query["host"], query["metric"], start, now))
            except (KeyError, ValueError) as error:
                return self.answer(400, {"error": f"{type(error).__name__}: {error}"})
        self.answer(404, {"error": "there is nothing here"})

    def do_POST(self):
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or int(size) > MOST:
            self.close_connection = True
            return self.answer(413, {"error": f"at most {MOST} bytes, with Content-Length"})
        body = self.rfile.read(int(size))
        if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {self.token}".encode()):
            return self.answer(401, {"error": "wrong token"})
        try:
            data = json.loads(body)
            if self.path == "/push":
                return self.answer(200, self.monitor.push(data, time.time()))
            if self.path == "/silence":
                self.monitor.silence(str(data["host"]), float(data["seconds"]), str(data["reason"]), time.time())
                return self.answer(200, {"ok": True})
        except (ValueError, KeyError, TypeError) as error:
            return self.answer(400, {"error": f"{type(error).__name__}: {error}"})
        self.answer(404, {"error": "there is nothing here"})

    def log_message(self, text, *values):
        log.debug(text, *values)


def serve(monitor, address, port, token, every, stop):
    """Run until the event `stop` is set."""
    handler = type("OurHandler", (Handler,), {"monitor": monitor, "token": token})
    server = ThreadingHTTPServer((address, port), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log.info("listening on port %d", server.server_port)
    while not stop.wait(every):
        try:
            monitor.step(time.time())
        except Exception:
            log.exception("step failed")  # no "alive" either, so somebody outside notices
    server.shutdown()
```

**`Monitor` refuses to start if a level has no command** under `[notify]`. With a typing mistake such as `wakee`, each alarm would otherwise count as delivered, and nobody would get it.

**The path of a request is dangerous** if it becomes the name of a file. `/points?host=../../etc` looks into other directories. `add` checks the names, `points` does not yet. You will repair that in a moment, in the check at the latest. Try to see it yourself first.

**Who watches the watchman?** If `lookout` itself is dead, there are no alarms, and that looks exactly like a quiet night. So after *every successful step*, it runs the command `alive`. This would call an address at an outside service, which alarms if the calls stop. It is called a *dead man's switch*, after the pedal that a train driver has to keep pressed.

## Step 5: the agent, and the command

**The task:** measure, and send. If the server is not there, keep the values and hand them in later, with the time at which they were **measured**.

```python title="lookout/agent.py"
"""Measure this computer, and send the values to the server."""

import collections
import http.client
import json
import logging
import os
import shutil
import time
import urllib.error
import urllib.request

log = logging.getLogger("lookout.agent")


def cpu_times():
    """Return (busy, all) since the start of the computer, in ticks."""
    with open("/proc/stat") as file:
        ticks = [int(word) for word in file.readline().split()[1:9]]
    return sum(ticks) - ticks[3] - ticks[4], sum(ticks)  # without idle and iowait


def memory_percent():
    with open("/proc/meminfo") as file:
        sizes = {line.split(":")[0]: int(line.split()[1]) for line in file}
    return 100 * (1 - sizes["MemAvailable"] / sizes["MemTotal"])


class Agent:
    def __init__(self, url, host, token, most=20_000):
        self.url, self.host, self.token = url, host, token
        self.waiting = collections.deque(maxlen=most)  # if it is full, the oldest are dropped
        self.before = cpu_times()

    def measure(self, now):
        busy, total = cpu_times()
        disk = shutil.disk_usage("/")
        values = {"memory_percent": memory_percent(), "load1": os.getloadavg()[0], "disk_percent": 100 * disk.used / (disk.used + disk.free)}
        if total > self.before[1]:
            values["cpu_percent"] = 100 * (busy - self.before[0]) / (total - self.before[1])
        self.before = busy, total
        self.waiting.extend([name, now, value] for name, value in values.items())

    def send(self):
        """Send what is waiting. Only throw it away once the server has confirmed it."""
        while self.waiting:
            part = [self.waiting[number] for number in range(min(len(self.waiting), 1000))]
            request = urllib.request.Request(
                f"{self.url}/push", json.dumps({"host": self.host, "points": part}).encode(),
                {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(request, timeout=5) as answer:
                    answer.read()
            except urllib.error.HTTPError as error:
                log.error("the server refuses: %d %s", error.code, error.read()[:200])
                if error.code != 400:
                    return
            except (OSError, http.client.HTTPException) as error:
                log.warning("cannot send, %d values are waiting: %s", len(self.waiting), error)
                return
            for _ in part:
                self.waiting.popleft()

    def run(self, every, stop):
        while not stop.wait(every):
            self.measure(time.time())
            self.send()
```

**Two kinds of errors when the server dies.** If it cannot be reached, this is an `OSError`. If it dies in the *middle* of its answer, it is an `http.client.HTTPException`, which is not an `OSError`. Without the second one, a restart of the server at the wrong moment would end the agent, together with everything that is waiting.

Status 400 is thrown away, everything else is kept. Why? 400 means "nothing in here can be used", and it will not get any better in an hour. (Single bad values do not lead to a 400. The server stores the good ones, and answers how many it has refused.) If the agent kept them, it would hang on them forever, and never send a new value again. This is the [poison message](/programming/python/42-job-queue/).

```python title="lookout/__main__.py"
"""python3 -m lookout server|agent|replay"""

import argparse
import logging
import os
import signal
import sys
import threading
from pathlib import Path

from .agent import Agent
from .alarms import when
from .rules import Judge, RuleError, load, seconds
from .server import Monitor, serve
from .store import Store


def replay(config, directory, length, every):
    """How often would these rules have fired in the past?"""
    hosts, rules, _ = load(config.read_text())
    store = Store(directory / "values")
    end = max((point[0] for point in store.newest.values()), default=0)
    judge, before, counts = Judge(hosts, [rule for rule in rules if rule.metric], store, 0), {}, {}
    now = end - length
    while now <= end:
        firing = judge.step(now)
        for key in firing.keys() - before.keys():
            counts[firing[key]["rule"]] = counts.get(firing[key]["rule"], 0) + 1
            print(f"{when(now)}  {key}, value {firing[key]['value']:g}")
        before, now = firing, now + every
    for rule in judge.rules:
        print(f"{rule.name}: {counts.get(rule.name, 0)} times ({rule.level})")


def main():
    parser = argparse.ArgumentParser(prog="lookout")
    parser.add_argument("--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    server = commands.add_parser("server", help="store values, and raise alarms")
    server.add_argument("config", type=Path)
    server.add_argument("--data", type=Path, default=Path("lookout-data"))
    server.add_argument("--listen", default="127.0.0.1", metavar="ADDRESS", help="only this computer by default")
    server.add_argument("--port", type=int, default=9797)
    server.add_argument("--every", type=float, default=10, help="seconds between two looks at the rules")
    server.add_argument("--wait", type=float, default=30, help="seconds to collect alarms for one message")
    agent = commands.add_parser("agent", help="measure this computer")
    agent.add_argument("--server", default="http://127.0.0.1:9797")
    agent.add_argument("--name", default=os.uname().nodename)
    agent.add_argument("--every", type=float, default=10)
    past = commands.add_parser("replay", help="try rules on stored values")
    past.add_argument("config", type=Path)
    past.add_argument("--data", type=Path, default=Path("lookout-data"))
    past.add_argument("--last", default="1d", help="for example 12h or 7d")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")

    stop = threading.Event()
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, lambda *_: stop.set())
    token = os.environ.get("LOOKOUT_TOKEN", "")
    try:
        if args.command == "replay":
            replay(args.config, args.data, seconds(args.last), 30)
            return 0
        if not token:
            raise RuleError("the variable LOOKOUT_TOKEN is missing")
        if args.command == "agent":
            Agent(args.server, args.name, token).run(args.every, stop)
        else:
            hosts, rules, notify = load(args.config.read_text())
            args.data.mkdir(parents=True, exist_ok=True)
            serve(Monitor(hosts, rules, notify, args.data, args.wait), args.listen, args.port, token, args.every, stop)
    except (RuleError, OSError) as error:
        print(f"lookout: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

**Agents on other machines** cannot reach the server like this: it only listens on `127.0.0.1`, so on its own computer. `--listen 0.0.0.0` opens it for everybody who can reach the port. But then the token travels through the network **without encryption**. So better: a proxy with TLS in front of it, or an SSH tunnel from each server, `ssh -N -L 9797:127.0.0.1:9797 lookout-server`.

## Step 6: a small emergency

Everything together, with short times, so that you do not have to wait. db1 and web1 have an agent. web2 does not, so it is silent from the beginning. After a few seconds, the server is killed with `kill -9`, and comes back.

```bash
rm -rf /tmp/lookout-data /tmp/lookout-phone /tmp/lookout-chat
export LOOKOUT_TOKEN=tea-towel
sed 's/silent = "3m"/silent = "6s"/' lookout.toml > quick.toml
start() { python3 -m lookout server quick.toml --data /tmp/lookout-data --every 0.5 --wait 2 --port 19797 2>> server.log & server=$!; }
start
python3 -m lookout agent --server http://127.0.0.1:19797 --name db1 --every 0.5 2> agent.log & db1=$!
python3 -m lookout agent --server http://127.0.0.1:19797 --name web1 --every 0.5 2> /dev/null & web1=$!
sleep 5
{ kill -9 $server; wait $server; } 2> /dev/null; sleep 3; start
sleep 5
grep -c 'cannot send' agent.log
curl -s "http://127.0.0.1:19797/points?host=db1&metric=load1&seconds=60" | python3 -c '
import itertools, json, sys
times = [point[0] for point in json.load(sys.stdin)]
print("longest gap between two values:", round(max(b - a for a, b in itertools.pairwise(times)), 1), "s")'
sleep 5
kill $db1; sleep 10
cat /tmp/lookout-phone
kill $web1 $server; wait 2> /dev/null
```

```text
6
longest gap between two values: 0.5 s
ALARM: server silent: web2
ALARM: server silent: db1
```

- The server was gone for three seconds, and there is still **no gap** in the values. The agent had kept them.
- What was on the phone: web2 has never said anything, then db1 has fallen silent. web1 is fine, and is not mentioned.

At the end, the block stops everything. To look at the page, start the server and an agent again:

```bash norun
export LOOKOUT_TOKEN=tea-towel
python3 -m lookout server quick.toml --data /tmp/lookout-data --port 19797 &
python3 -m lookout agent --server http://127.0.0.1:19797 --name db1 --every 2 &
```

Now open `http://127.0.0.1:19797/` in the browser. This is your own dashboard, in 10 lines. `kill %1 %2` ends both.

## Step 7: ask the past

How do you find the right limit? 80 %, or 90? Five minutes, or ten? Do not guess. You have the values of the last weeks. As the judge never asks the clock, you can let it judge the past:

```bash
cat > history.py <<'END'
import random
import time

from lookout.store import Store

random.seed(11)
store = Store("/tmp/lookout-history/values")
end = time.time() // 86_400 * 86_400
for number in range(8640, 0, -1):
    now = end - number * 10
    hour = (now % 86_400) / 3600
    cpu = random.gauss(45, 8) + (38 if 12 <= hour < 12.25 or int(hour * 60) % 97 < 3 else 0)
    store.add("web1", "cpu_percent", now, min(cpu, 100), now)
END
rm -rf /tmp/lookout-history; python3 history.py
echo "== for = 10m"; python3 -m lookout replay lookout.toml --data /tmp/lookout-history
sed 's/for = "10m"/for = "1m"/; s/clear = 60/clear = 80/' lookout.toml > nervous.toml
echo "== for = 1m, without clear"; python3 -m lookout replay nervous.toml --data /tmp/lookout-history | tail -2
rm -rf /tmp/lookout-history /tmp/lookout-data /tmp/lookout-try
```

```text
== for = 10m
disk nearly full: 0 times (wake)
cpu busy: 0 times (tell)
== for = 1m, without clear
disk nearly full: 0 times (wake)
cpu busy: 10 times (tell)
```

With this, you can answer the most important question before a rule goes live: "how often would it have got us out of bed last month, and would we have had anything to do?" If the answer to the second half is no, it must not wake anybody.

## Step 8: check it

```bash norun
python3 ~/learn/labs/programming/python/55-project-monitoring-system/check.py ~/python/lookout
```

Expected: `9 of 9 correct`. The check needs the functions with these names:

| What | Exactly |
| --- | --- |
| `Store(directory, keep_days)` | `add(host, metric, when, value, now)`, `points(host, metric, start, end)`, `last(host, metric, now, within)`, `clean(now)`. Survives half an entry at the end |
| `load(text)`, `Judge(hosts, rules, store, now, state)` | `step(now)` returns the firing alarms |
| `Dispatcher(send, wait, repeat, told, quiet)` | `step(now, firing)` |
| `python3 -m lookout server` and `agent` | As above, with `/push`, `/points`, `/alarms`, `/silence`, `/health` |
| Wrong requests | 400, 401, 404, 413, and never a file outside the data directory |

The last line is the one that is **not** fulfilled yet by the code on this page. Find the place, and repair it.

<details>
<summary>Solution for the hole</summary>

`points` builds a path from `host` and `metric` without checking them. With `host=../../somewhere`, it reads files in other directories, as long as their name is a number with six digits. That is not much of a loot, but the next change to this line may make it more. Put the check into the function that builds the path, then nobody can forget it:

```python norun title="lookout/store.py (changed)"
    def _path(self, host, metric, day):
        for name in (host, metric):
            if not NAME.fullmatch(name):
                raise ValueError(f"not a good name: {name!r}")
        return self.directory / host / metric / f"{day:06}"
```

`do_GET` already turns the `ValueError` into a 400. The same check in `add` stays: there, the error should come before anything else happens.

</details>

## Extend it

1. **A forecast:** `full_in = "4h"`. The disk is at 80 %, but at this speed, it will be full in four hours. That is worth more than "above 90 %".
2. **Pull instead of push:** the server fetches the values from `/metrics` of each server. What becomes easier, what more difficult?
3. **Smaller:** store the differences between two times and values, as Prometheus does. How many bytes are left per value?
4. **Two of them:** a second `lookout` on another server. How do you prevent both from waking Lena?

<details>
<summary>Hints</summary>

1. `statistics.linear_regression(times, values)` over the last hour gives slope and intercept. Only fire if the slope is positive, and the limit is reached within the time.
2. Pull: the server notices at once if a server is missing, and nobody can flood it. But it must be able to reach everyone through all firewalls, and gaps are not filled later. Short programs such as a backup are gone before they are asked.
3. If a value comes every 10 seconds, the difference of the differences of the times is almost always 0. Prometheus needs about 1 to 2 bytes per value, according to its documentation.
4. Both judge, and exchange `told` with each other. If they cannot reach each other, both send: better twice than never. This is how Alertmanager does it. See [Several machines](/programming/python/44-several-machines/).

</details>

## Break-fix scenario

Time limit: 20 minutes. In the lab directory is `broken.py`, with Sam's version of the dispatcher. It simulates one hour.

```bash norun
python3 broken.py
```

**What Lena reports:** "At 0:10, the disk of db1 was full. The phone network was down for five minutes, so be it. But I have *never* received a message. Then in the morning I got an "over" for something I knew nothing about. And web2 was restarted during the maintenance that we had announced, which woke me up."

The right output:

```text title="Example run"
0:15 ALARM db1
0:40 over db1
```

<details>
<summary>Solution</summary>

1. `told.add(key)` comes **before** the sending, and the answer of `send` is thrown away. So a failed message counts as told. Send first, and note it down only on success. Then the alarm comes at 0:15, as soon as the network is back.
2. The "over" was not wrong in itself. With the first repair, Lena knows what it is about.
3. The silence was entered for `WEB2`, and the server is called `web2`. So it silences nobody, and nobody says so. Use one form when entering: `quiet[host.lower()] = until`. Better still, refuse a server that is not in the settings, as `Monitor.silence` does: a typing mistake is then noticed in the afternoon, and not at night.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 7 of 8 before you go on.

```quiz
? Why do all parts get `now` as an argument?
- It is faster than asking the clock
+ So that tests and `replay` can use any time, without waiting
- Because of time zones
! A night passes in a tenth of a second.

? A value jumps between 79 and 81. The limit is 80. What helps best?
- Measuring more often
+ A second limit for "over", for example 60
- A limit of 81
! It is called hysteresis. Without it, the alarm goes on and off all the time.

? There is no fresh value for the disk. What should the rule do?
- Report "all good"
- Fire
+ Leave the state as it is. Another rule reports the silence
! No data is no news, neither good nor bad.

? How do you notice that the monitoring itself is dead?
- It sends an alarm
+ It regularly sends a sign of life to somebody outside, who alarms if it is missing
- Not at all
! A dead man's switch.

? How many bytes does `struct.pack("<dd", 1.0, 2.0)` give?
= 16

? You show a week in 28 points, with averages. What is missing?
- Nothing
+ Short peaks
- The time zone
! Keep the maximum too.

? The sending of a message fails. Why does it still arrive later?
- The operating system repeats it
+ Only what has been sent successfully is in `told`, so the next step finds the same difference again
- The agent repeats it
! State instead of action.

? What must an alarm have so that it may wake somebody?
- A high value
- A red colour
+ Somebody can and must do something about it now
! Everything else goes to the chat, or away.
```

## Oral questions

1. *How would you store measurements for 1,000 servers?* Strong answer: calculate first, fixed length or differences, append, a file per period, delete whole files, thinning with maximum, what may be lost. ([Step 1](#step-1-the-store))
2. *Your team ignores the alarms. What do you do?* Strong answer: count, replay, duration, second limit, levels, grouping, delete what leads to nothing. ([Step 2](#step-2-rules-and-a-judge), [Step 7](#step-7-ask-the-past))
3. *How do you make sure that no alarm gets lost, not even at a restart?* Strong answer: state against told, note down after success, save, better twice than never, sign of life outside. ([Step 3](#step-3-whoever-wakes-must-have-a-reason), [Step 4](#step-4-the-server))
4. *Push or pull?* Strong answer: firewalls, missing servers, buffering, short jobs, load. ([Extend it](#extend-it))

## Primary sources

- [Prometheus: storage](https://prometheus.io/docs/prometheus/latest/storage/)
- [Prometheus: alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)
- [Alertmanager: grouping, inhibition, silences](https://prometheus.io/docs/alerting/latest/alertmanager/)
- [Python: `struct`](https://docs.python.org/3/library/struct.html)
- [Google SRE book: monitoring distributed systems](https://sre.google/sre-book/monitoring-distributed-systems/)

```next
The phone is out of the drawer again. Last month it rang twice at night. Both times, there was something to do.
Seven tools, from the first line to a system that watches over itself. At table four sits somebody who is looking for a person who can do exactly this. She has brought questions.
/programming/python/95-interview-questions/ | Interview questions
```
