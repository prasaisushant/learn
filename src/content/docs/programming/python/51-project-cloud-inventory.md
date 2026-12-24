---
title: "Project: cloud inventory"
description: Three providers, three formats, limits and failures. One program that asks all of them at the same time, says honestly what it does not know, and shows what has changed since yesterday.
sidebar:
  label: "Project: cloud inventory"
  order: 51
---

*Tested with Python 3.14.6 and httpx 0.28 on Linux. Time: about three evenings.*

```story
The bill is 40 % higher than in the winter. "We have eleven servers," says Lena.
"Fourteen," says Sam.
Accounting has three contracts: one with a large provider, one with a small one, and one with a company that sends its list as a table, because "that is how we have always done it".
Lena logs in to all three pages, copies, sorts, crosses out. After an hour, she has a list. There are 23. Four of them are called `test`. Nobody knows whom the one named `old-do-not-delete` belongs to.
"Good," says Mira. "And tomorrow?"
```

```guess
? Two of three providers answer, the third one does not. What does a good inventory do?
- It stops with an error
- It shows the servers of the two
+ It shows the servers of the two, says loudly that the third is missing, and ends with an error code
! Half a list that looks complete is the most dangerous result. Somebody will conclude from it that the missing servers have been deleted.
```

## What you build

```mermaid
flowchart LR
  T["clouds.toml"] --> M["gather.py<br/>all at once"]
  M --> N["north<br/>pages, limits"]
  M --> B["blue<br/>offset, sometimes 503"]
  M --> O["old<br/>CSV, slow"]
  N --> S["Server<br/>one shape for all"]
  B --> S
  O --> S
  S --> R["Report, JSON, difference"]
```

Behind it is the pattern that you meet everywhere in operations: **several foreign formats, one own one.** The three adapters are the only places that know about the peculiarities of a provider.

```cards
internet | From lesson 25 | httpx, pages, 429 and repetition
switch | From lesson 30 | asyncio: many at once, with a limit
key | From lesson 39 | Secrets from the environment
shield | From lesson 41 | A deadline for everything, partial results
```

:::tip[How to work]
Read a step, write it, start the practice clouds, look. Then compare. In each answer of an API, look at what stands **around** the list: `next_page_token`, or `total`. That is where it says how it goes on.
:::

## Prerequisites

- [HTTP and APIs](/programming/python/25-http-and-apis/), [asyncio](/programming/python/30-asyncio/)
- [Living with failure](/programming/python/41-failure/), [Servers, cloud and Kubernetes](/programming/python/26-servers-and-cloud/)
- An [environment](/programming/python/17-environments/) with `httpx`

Make the package first. All commands on this page run in `~/python`, the directory above it:

```bash norun
cd ~/python
mkdir -p inventory
touch inventory/__init__.py
```

## Step 0: three clouds in one file

You do not need any accounts. This program pretends to be three providers, with everything that annoys people about real ones. They have 204 servers together, many more than the Blue Cup, so that turning pages is worth it. You only need to copy this file, not to understand it. (`do_GET` is called for each request. You will build such a server yourself in [project 7](/programming/python/55-project-monitoring-system/).)

```python title="clouds.py"
"""Three invented cloud providers on one port, each with its own peculiarities."""

import csv
import io
import json
import random
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

dice = random.Random(51)
SIZES = ["small", "small", "medium", "large"]


def servers(prefix, count):
    for number in range(count):
        yield {
            "id": f"{prefix}-{number:03}",
            "name": dice.choice(["web", "db", "test", "build"]) + f"-{number}",
            "size": dice.choice(SIZES),
            "running": dice.random() > 0.2,
            "owner": dice.choice(["lena", "sam", "shop", None]),
            "created": f"202{dice.randrange(3, 7)}-0{dice.randrange(1, 10)}-15T10:00:00Z",
        }


NORTH, BLUE, OLD = list(servers("n", 120)), list(servers("b", 75)), list(servers("o", 9))
north_times, blue_count = [], 0


class Clouds(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        handler = {"/north/servers": self.north, "/blue/v1/instances": self.blue, "/old/list.csv": self.old}.get(url.path)
        if handler is None:
            return self.answer(404, {"error": "no such page"})
        handler(dict(parse_qsl(url.query)))

    def north(self, query):
        """20 per page with a token for the next one. At most 5 requests per second."""
        if self.headers.get("Authorization") != "Bearer north-secret":
            return self.answer(401, {"error": "wrong token"})
        now = time.monotonic()
        north_times[:] = [moment for moment in north_times if now - moment < 1]
        if len(north_times) >= 5:
            return self.answer(429, {"error": "slow down"}, {"Retry-After": "1"})
        north_times.append(now)
        start = int(query.get("page_token", "p0")[1:])
        items = [
            {"id": s["id"], "name": s["name"], "machine_type": s["size"], "status": "RUNNING" if s["running"] else "TERMINATED",
             "labels": {"owner": s["owner"]} if s["owner"] else {}, "created_at": s["created"]}
            for s in NORTH[start:start + 20]
        ]
        self.answer(200, {"items": items} | ({"next_page_token": f"p{start + 20}"} if start + 20 < len(NORTH) else {}))

    def blue(self, query):
        """Pages with an offset. Every fourth request fails."""
        global blue_count
        blue_count += 1
        if self.headers.get("Authorization") != "Bearer blue-secret":
            return self.answer(403, {"message": "forbidden"})
        if blue_count % 4 == 0:
            return self.answer(503, {"message": "try again"})
        offset, limit = int(query.get("offset", 0)), min(int(query.get("limit", 25)), 25)
        rows = [
            {"InstanceId": s["id"], "InstanceType": s["size"], "State": {"Name": "running" if s["running"] else "stopped"},
             "LaunchTime": s["created"], "Tags": [{"Key": "Name", "Value": s["name"]}] + ([{"Key": "Owner", "Value": s["owner"]}] if s["owner"] else [])}
            for s in BLUE[offset:offset + limit]
        ]
        self.answer(200, {"total": len(BLUE), "instances": rows})

    def old(self, query):
        """One table, after half a second of thinking."""
        if self.headers.get("X-Api-Key") != "old-secret":
            return self.answer(401, {"error": "who are you?"})
        time.sleep(float(query.get("sleep", 0.5)))
        text = io.StringIO()
        writer = csv.writer(text, delimiter=";")
        writer.writerow(["Server No", "Hostname", "Size", "Active", "Contact", "Since"])
        for s in OLD:
            writer.writerow([s["id"], s["name"], s["size"].upper(), "yes" if s["running"] else "no", s["owner"] or "", s["created"][:10]])
        self.answer(200, text.getvalue(), {"Content-Type": "text/csv"})

    def answer(self, status, body, headers=None):
        data = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(status)
        for name, value in ({"Content-Type": "application/json", "Content-Length": str(len(data))} | (headers or {})).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Clouds).serve_forever()
```

Get to know them first, by hand. You should do this with each foreign API before you write a single line:

```bash
python3 clouds.py 18051 > /dev/null 2>&1 & sleep 0.5
at=http://127.0.0.1:18051
curl -s -H 'Authorization: Bearer north-secret' "$at/north/servers?page_token=p100" | tail -c 180; echo
curl -s -H 'Authorization: Bearer blue-secret' "$at/blue/v1/instances?offset=0&limit=1"; echo
curl -s -H 'X-Api-Key: old-secret' "$at/old/list.csv" | head -3
for n in 1 2 3 4 5 6; do curl -s -o /dev/null -w '%{http_code} ' -H 'Authorization: Bearer north-secret' "$at/north/servers"; done
kill $!
```

```text
"sam"}, "created_at": "2026-06-15T10:00:00Z"}, {"id": "n-119", "name": "db-119", "machine_type": "small", "status": "RUNNING", "labels": {}, "created_at": "2024-05-15T10:00:00Z"}]}
{"total": 75, "instances": [{"InstanceId": "b-000", "InstanceType": "large", "State": {"Name": "running"}, "LaunchTime": "2024-08-15T10:00:00Z", "Tags": [{"Key": "Name", "Value": "build-0"}]}]}
Server No;Hostname;Size;Active;Contact;Since
o-000;db-0;SMALL;yes;shop;2024-06-15
o-001;build-1;SMALL;yes;lena;2024-06-15
200 200 200 200 429 429
```

Three times the same facts, in three languages:

| | north | blue | old |
| --- | --- | --- | --- |
| Log in | `Bearer` token | `Bearer` token | `X-Api-Key` |
| Pages | `next_page_token` | `offset`, `total` | All at once |
| Running? | `RUNNING` | `State.Name` | `yes` |
| Owner | `labels.owner` | List of `Key` and `Value` | Column `Contact` |
| Quirk | 429 when asked too quickly | 503 now and then | Slow |

## Step 1: one shape

**The task:** a class `Server` that suits all three, and has only the fields that you need in the report. Then the settings.

```python title="inventory/model.py"
"""What a server is, no matter where it runs."""

import os
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True)
class Server:
    cloud: str
    id: str
    name: str
    size: str
    running: bool
    owner: str | None
    created: str


@dataclass(frozen=True)
class Cloud:
    name: str
    kind: str
    url: str
    token: str


class ConfigError(Exception):
    pass


def day(text):
    """Turn any of the times that the providers send into a day in UTC, such as 2026-05-01."""
    moment = datetime.fromisoformat(text)
    return (moment.astimezone(UTC) if moment.tzinfo else moment).date().isoformat()


def load(text, environment=os.environ):
    """Return (clouds, prices)."""
    try:
        data = tomllib.loads(text)
        entries = [(one["name"], one["kind"], one["url"], one["token_env"]) for one in data["cloud"]]
    except (tomllib.TOMLDecodeError, KeyError, TypeError) as error:
        raise ConfigError(f"settings: {error!r}") from None
    missing = [variable for *_, variable in entries if not environment.get(variable)]
    if missing:
        raise ConfigError(f"these variables are not set: {', '.join(missing)}")
    if strange := [variable for *_, variable in entries if not environment[variable].isascii()]:
        raise ConfigError(f"these variables contain characters that no token has: {', '.join(strange)}")
    if len({name for name, *_ in entries}) < len(entries):
        raise ConfigError("two clouds have the same name")
    return [Cloud(name, kind, url.rstrip("/"), environment[variable]) for name, kind, url, variable in entries], data.get("prices", {})
```

```bash
cat > clouds.toml <<'END'
[[cloud]]
name = "north"
kind = "north"
url = "http://127.0.0.1:18051/north"
token_env = "NORTH_TOKEN"

[[cloud]]
name = "blue"
kind = "blue"
url = "http://127.0.0.1:18051/blue"
token_env = "BLUE_TOKEN"

[[cloud]]
name = "old"
kind = "old"
url = "http://127.0.0.1:18051/old"
token_env = "OLD_KEY"

[prices]
small = 6
medium = 25
large = 90
END
```

In the file is only the **name of the variable** with the secret. So `clouds.toml` may go into Git.

`frozen=True` protects the servers from being changed by accident, and makes them usable in sets.

A token with an `ö` or a typographical quotation mark in it was copied wrongly, and cannot be sent in a header at all. So `load` checks this, and names only the variable, not the content.

## Step 2: one patient question

**The task:** `Asker.get(url, ...)` returns a good answer or raises `CloudError`. In between, it does everything that you know from [lesson 41](/programming/python/41-failure/): repeat what is worth repeating, wait as long as the other side says, and never exceed the deadline.

```python title="inventory/ask.py"
"""Ask an API patiently, but not forever."""

import asyncio
import random

import httpx

AGAIN = {429, 500, 502, 503, 504}


class CloudError(Exception):
    """This cloud cannot be asked. The text says why, without any secret."""


class Asker:
    def __init__(self, client, headers, at_once=4, attempts=5, base=0.2):
        self.client, self.headers = client, headers
        self.attempts, self.base = attempts, base
        self.door = asyncio.Semaphore(at_once)

    async def get(self, url, **params):
        problem = ""
        for attempt in range(self.attempts):
            wait = self.base * 2**attempt * random.uniform(0.5, 1)
            try:
                async with self.door:
                    response = await self.client.get(url, params=params, headers=self.headers)
            except (httpx.RequestError, httpx.InvalidURL) as error:
                problem = type(error).__name__
            else:
                if response.status_code == 200:
                    return response
                problem = f"status {response.status_code}"
                if response.status_code not in AGAIN:
                    break
                after = response.headers.get("Retry-After", "")
                if after.isdecimal():
                    wait = int(after) + wait
            if attempt + 1 < self.attempts:
                await asyncio.sleep(wait)
        raise CloudError(f"{httpx.URL(url).path}: {problem}")
```

- **401 and 403 are not repeated.** A wrong token does not become right at the fifth attempt. With some providers, it gets you locked out.
- **The pause lies outside of the door.** Whoever is waiting does not occupy a place.
- **`+ wait`**: if ten requests are told "in 1 second", all ten should not come back in the same instant.
- **The text of the error** contains the path, but not the whole address, since some providers want the token there.

A limit for the time is not to be found here, on purpose. It applies to the whole cloud, not to one question, and so it comes in step 4.

## Step 3: three interpreters

**The task:** one function per kind of cloud, which gets an `Asker`, and returns `Server` objects. No repetitions, no error handling: that is already done.

```python title="inventory/kinds.py"
"""One function per kind of cloud: ask, turn the pages, translate."""

import asyncio
import csv
import io

from .ask import CloudError
from .model import Server, day


async def north(cloud, ask):
    """Pages with a token. The next page is only known after this one."""
    result, params = [], {}
    while True:
        data = (await ask.get(f"{cloud.url}/servers", **params)).json()
        for item in data["items"]:
            result.append(
                Server(cloud.name, item["id"], item["name"], item["machine_type"],
                       item["status"] == "RUNNING", item["labels"].get("owner"), day(item["created_at"]))
            )
        if not data.get("next_page_token"):
            return result
        params = {"page_token": data["next_page_token"]}


def _blue_server(cloud, item):
    tags = {tag["Key"]: tag["Value"] for tag in item["Tags"]}
    return Server(cloud.name, item["InstanceId"], tags.get("Name", ""), item["InstanceType"],
                  item["State"]["Name"] == "running", tags.get("Owner"), day(item["LaunchTime"]))


async def blue(cloud, ask, size=25):
    """Pages with an offset. The first one says how many there are, so the others can be asked at once."""
    async def page(offset):
        return (await ask.get(f"{cloud.url}/v1/instances", offset=offset, limit=size)).json()

    first = await page(0)
    others = await asyncio.gather(*(page(offset) for offset in range(size, first["total"], size)))
    found = {item["InstanceId"]: _blue_server(cloud, item) for data in (first, *others) for item in data["instances"]}
    if len(found) < first["total"]:
        raise CloudError(f"only {len(found)} of {first['total']} servers seen, the list changed in the meantime")
    return list(found.values())


async def old(cloud, ask):
    """One table, separated by semicolons."""
    response = await ask.get(f"{cloud.url}/list.csv")
    table = csv.DictReader(io.StringIO(response.text), delimiter=";")
    if "Server No" not in (table.fieldnames or []):
        raise ValueError("this is not the table")
    return [
        Server(cloud.name, row["Server No"], row["Hostname"], row["Size"].lower(),
               row["Active"] == "yes", row["Contact"] or None, day(row["Since"]))
        for row in table
    ]


KINDS = {
    "north": (north, lambda token: {"Authorization": f"Bearer {token}"}),
    "blue": (blue, lambda token: {"Authorization": f"Bearer {token}"}),
    "old": (old, lambda token: {"X-Api-Key": token}),
}
```

**Tokens or offsets?** With `offset`, you can fetch all pages at once, which is quicker. But if a server is created while you are turning the pages, everything shifts by one, and one appears twice. That is why there is a dictionary with the ID as the key. The other direction is worse: if a server is **deleted** in the meantime, everything moves up by one, and one server slips through between two pages. No dictionary helps against this, so we count: fewer than `total` is a problem, and is reported. (One gap remains: if one is deleted and another one created at the same moment, the number is right again.) With a token, all this does not happen, but you must go one after the other.

**Why does `old` look at the head of the table?** If the provider shows a login page one day, there is one line of HTML, and below it not a single row. Without the check, this would be "0 servers, everything fine".

## Step 4: all at once, and honest

**The task:** `gather_all(clouds)` returns servers **and** problems. A cloud that hangs, is broken, or suddenly sends something else must not disturb the others.

```python title="inventory/gather.py"
"""Ask all clouds at the same time."""

import asyncio
import csv

import httpx

from .ask import Asker, CloudError
from .kinds import KINDS


async def one_cloud(cloud, client, limit):
    """Return (servers, None) or ([], reason)."""
    if cloud.kind not in KINDS:
        return [], f"unknown kind {cloud.kind!r}"
    fetch, headers = KINDS[cloud.kind]
    try:
        async with asyncio.timeout(limit):
            return await fetch(cloud, Asker(client, headers(cloud.token))), None
    except TimeoutError:
        return [], f"no complete answer within {limit:g} s"
    except CloudError as error:
        return [], str(error)
    except (KeyError, TypeError, ValueError, AttributeError, csv.Error) as error:
        return [], f"the answer does not look as expected: {type(error).__name__}"


async def gather_all(clouds, limit=20.0):
    """Return (sorted servers, {cloud: reason})."""
    async with httpx.AsyncClient(timeout=5) as client:
        results = await asyncio.gather(*(one_cloud(cloud, client, limit) for cloud in clouds))
    servers = sorted(
        (server for found, _ in results for server in found),
        key=lambda server: (server.cloud, server.id),
    )
    return servers, {cloud.name: reason for cloud, (_, reason) in zip(clouds, results, strict=True) if reason}
```

**All or nothing per cloud:** if page 4 of 6 fails, the first three are thrown away. 60 of 120 servers would be the worst of all results, since nobody can tell that it is half.

**Only the type of the error** goes into the report, and not its text. In the text of foreign errors, there may be anything, even the header with the token.

`json.JSONDecodeError` is a `ValueError`, so a page with HTML instead of JSON is covered as well.

## Step 5: a report that somebody reads

**The task:** a summary, and the **difference** to the last time. The second one is the more useful one: nobody reads a list of 204 servers every day, but everybody reads "3 new ones, one of them large, without an owner".

```python title="inventory/report.py"
"""Texts, and the difference between two days."""

from collections import Counter


def summary(servers, problems, prices):
    for cloud, reason in problems.items():
        yield f"!! {cloud} IS MISSING: {reason}"
    clouds = Counter(server.cloud for server in servers)
    running = Counter(server.cloud for server in servers if server.running)
    cost = Counter()
    for server in servers:
        if server.running:
            cost[server.cloud] += prices.get(server.size, 0)
    yield f"{'cloud':<10}{'servers':>8}{'running':>9}{'per month':>11}"
    for cloud in sorted(clouds):
        yield f"{cloud:<10}{clouds[cloud]:>8}{running[cloud]:>9}{cost[cloud]:>11,}"
    yield f"{'total':<10}{clouds.total():>8}{running.total():>9}{cost.total():>11,}"
    nobody = [server for server in servers if server.running and not server.owner]
    nobody.sort(key=lambda server: (-prices.get(server.size, 0), server.created))
    if nobody:
        yield f"\n{len(nobody)} running without an owner, the most expensive ones:"
        yield from (f"  {one.cloud}/{one.id} {one.name}, {one.size}, since {one.created}" for one in nobody[:3])
    if unknown := sorted({server.size for server in servers} - prices.keys()):
        yield f"\nno price for: {', '.join(unknown)}"


def difference(before, after, problems):
    """Compare two lists. A cloud that is missing today is not compared, or all its servers would look deleted."""
    old = {(one.cloud, one.id): one for one in before if one.cloud not in problems}
    new = {(one.cloud, one.id): one for one in after}
    for key in sorted(new.keys() - old.keys()):
        one = new[key]
        yield f"+ {one.cloud}/{one.id} {one.name}, {one.size}, {one.owner or 'nobody'}"
    for key in sorted(old.keys() - new.keys()):
        yield f"- {key[0]}/{key[1]} {old[key].name}"
    for key in sorted(old.keys() & new.keys()):
        for field in ("name", "size", "running", "owner"):
            a, b = getattr(old[key], field), getattr(new[key], field)
            if a != b:
                yield f"~ {key[0]}/{key[1]} {field}: {a} -> {b}"
```

```python title="inventory/__main__.py"
"""python3 -m inventory clouds.toml"""

import argparse
import asyncio
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .gather import gather_all
from .model import ConfigError, Server, load
from .report import difference, summary


def main(argv=None):
    parser = argparse.ArgumentParser(prog="inventory", description="List the servers of all clouds.")
    parser.add_argument("config", metavar="FILE")
    parser.add_argument("--json", action="store_true", help="for programs")
    parser.add_argument("--compare", metavar="FILE", help="show the difference to a list that --json has written")
    parser.add_argument("--limit", type=float, default=20, metavar="SECONDS", help="per cloud (default: 20)")
    args = parser.parse_args(argv)
    try:
        clouds, prices = load(Path(args.config).read_text(encoding="utf-8"))
        before = json.loads(Path(args.compare).read_text(encoding="utf-8")) if args.compare else None
    except (OSError, ValueError, ConfigError) as error:
        print(f"inventory: {error}", file=sys.stderr)
        return 2

    servers, problems = asyncio.run(gather_all(clouds, args.limit))
    for cloud, reason in problems.items():
        print(f"inventory: {cloud}: {reason}", file=sys.stderr)
    if args.json:
        print(json.dumps({"problems": problems, "servers": [asdict(one) for one in servers]}, indent=1))
    elif before is not None:
        old = [Server(**one) for one in before["servers"]]
        skip = problems.keys() | before["problems"].keys()
        print("\n".join(difference(old, [one for one in servers if one.cloud not in skip], skip)) or "nothing has changed")
    else:
        print("\n".join(summary(servers, problems, prices)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
```

```bash
export NORTH_TOKEN=north-secret BLUE_TOKEN=blue-secret OLD_KEY=old-secret
python3 clouds.py 18051 > /dev/null 2>&1 & sleep 0.5
time python3 -m inventory clouds.toml
kill $!
```

```text
cloud      servers  running  per month
blue            75       57      2,009
north          120       99      3,074
old              9        7        126
total          204      163      5,209

39 running without an owner, the most expensive ones:
  north/n-101 db-101, large, since 2024-04-15
  blue/b-065 db-65, large, since 2024-06-15
  blue/b-000 build-0, large, since 2024-08-15

real	0m1.587s
user	0m0.325s
sys	0m0.043s
```

The last lines are from `time`. How many requests were that? `north` has 6 pages, but only 5 per second are allowed. So it was sent away once, waited, and came back. In `blue`, one of four fails. You see nothing of either. That is what step 2 was for.

And now the bad day: a wrong key for one, and yesterday's list to compare with:

```bash
export NORTH_TOKEN=north-secret BLUE_TOKEN=blue-secret OLD_KEY=old-secret
python3 clouds.py 18051 > /dev/null 2>&1 & sleep 0.5
python3 -m inventory clouds.toml --json > yesterday.json
sed -i '0,/"size": "large"/s//"size": "small"/; s/n-007/n-999/' yesterday.json
sleep 1
OLD_KEY=wrong python3 -m inventory clouds.toml --compare yesterday.json
echo "exit code $?"
kill $!
```

```text
inventory: old: /old/list.csv: status 401
+ north/n-007 web-7, large, sam
- north/n-999 web-7
~ blue/b-000 size: small -> large
exit code 1
```

(`sed` has faked the list from yesterday a bit, so that there is something to see.)

The nine servers of `old` do **not** appear as deleted, since nobody knows anything about them today. That is the answer to the question at the beginning.

## Step 6: check it

```bash norun
.venv/bin/python ~/learn/labs/programming/python/51-project-cloud-inventory/check.py ~/python/inventory
```

Expected: `9 of 9 correct`. The check brings its own three clouds, which behave worse and worse. It expects:

| What | Exactly |
| --- | --- |
| `python3 -m inventory FILE [--json] [--compare FILE] [--limit SECONDS]` | Settings as in `clouds.toml`, secrets from the environment |
| `--json` | `problems` (cloud: reason) and `servers` with the seven fields, sorted by cloud and ID |
| Without `--json` | A summary. A cloud that is missing is named in it |
| `--compare` | One line per change, beginning with `+ cloud/id` (new), `- cloud/id` (gone) or `~ cloud/id` (changed) |
| `created` | The day in UTC, such as `2026-05-01` |
| Exit code | 0, or 1 if a cloud is missing, 2 for wrong settings |
| 429 | Respect `Retry-After` |
| 401, 403 | Ask only once |
| Time | Everything at the same time, no cloud longer than `--limit` |
| Secrets | Never in an output |

## Extend it

1. **A real provider:** AWS, with [boto3](/programming/python/26-servers-and-cloud/) in a thread (`asyncio.to_thread`), since boto3 does not know asyncio.
2. **As metrics:** `servers{cloud="north",running="true"}`, and an alarm if a cloud has been missing for a day.
3. **Kinds as [plugins](/programming/python/46-plugins/),** so that other teams can add their provider.
4. **Who is expensive for no reason?** Combine with the CPU usage from your monitoring.

<details>
<summary>Hints</summary>

1. `async def aws(cloud, ask)`, and in it `await asyncio.to_thread(list_all)`. The paginator repeats by itself. One region per call, so a `gather` over all regions. Remember that a time limit does not stop a thread, it only stops waiting for it.
2. Metrics only for clouds that have answered. Otherwise, zero servers are reported, and that is a lie.
3. `entry_points(group="inventory.kinds")`, contract: an `async` function plus the headers.
4. Below 5 % for 14 days is a good question, and not yet an answer. Ask the owner.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`: three invented clouds without a network, and a program that asks all of them.

```bash norun
python3 broken.py
```

**What Lena reports:** "One cloud was down, and the whole list was empty. And when everything works, it takes three times as long as the slowest one."

The right output:

```text title="Example run"
north: 40 servers
blue: MISSING (connection refused)
old: 9 servers
took less than 0.5 s: True
```

<details>
<summary>Solution</summary>

1. `for cloud in clouds: await ask(cloud)` asks one after another. `asyncio.gather(*(ask(cloud) for cloud in clouds))` asks all at once.
2. The `try` is around everything. The first error ends the loop, and throws away what the others have already delivered. The `try` belongs around **one** cloud, inside of `ask`, or take `gather(..., return_exceptions=True)`, and look at each result.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 7 of 8 before you go on.

```quiz
? Page 4 of 6 cannot be fetched. What does the program report for this cloud?
- The servers from the first three pages
+ That this cloud is missing
- 0 servers
! Half a list does not look like half a list.

? Which header says how long to wait after a 429?
= Retry-After
! Add a random part, or all come back at once.

? Why is a 401 not repeated?
+ A wrong token does not become right by itself
- It costs money
- The status means "later"
! And too many attempts can lock the account.

? What is the disadvantage of pages with an offset?
- They are slower
+ If something is added meanwhile, entries shift, and appear twice or not at all
- One cannot fetch them at the same time
! Remove duplicates by the ID.

? Where does the token belong?
- In `clouds.toml`
- In the program
+ In an environment variable, or a store for secrets
! In the file is only the name of the variable.

? One cloud is missing today. What does the comparison with yesterday show for its servers?
- All of them as deleted
+ Nothing, they are not compared
- All of them as new
! "I do not know" is not "gone".

? Why does the time limit stand around the whole cloud, and not only around one request?
+ 100 pages of 4 seconds each would otherwise take 7 minutes
- httpx has no time limit
- Because of the semaphore
! Many small waits add up.

? Which exit code does the program have if one of three clouds is missing?
= 1
! So that a script or a timer notices it.
```

## Oral questions

1. *How do you fetch data from several APIs with different formats?* Strong answer: own model, adapters, one common patient client, at the same time. ([What you build](#what-you-build))
2. *How do you deal with limits of an API?* Strong answer: semaphore, 429, Retry-After, jitter, which ones not to repeat. ([Step 2](#step-2-one-patient-question))
3. *Why is a partial result dangerous?* Strong answer: looks complete, false conclusions, name what is missing, exit code. ([Step 4](#step-4-all-at-once-and-honest))
4. *How does turning pages work, and what goes wrong?* Strong answer: token or offset, shifting, total, forgetting the last page. ([Step 3](#step-3-three-interpreters))

## Primary sources

- [httpx: async support](https://www.python-httpx.org/async/)
- [asyncio: timeouts](https://docs.python.org/3/library/asyncio-task.html#timeouts)
- [MDN: Retry-After](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Retry-After)
- [Google AIP-158: pagination](https://google.aip.dev/158)

```next
Every morning at seven, there is a line now: "nothing has changed". And once: "+ north/n-121 miner-1, large, nobody." That was a password that somebody had published by mistake. Found after five hours, and not with the bill.
So far, your programs have asked others. The next one is asked itself, day and night, and it must not forget anything.
/programming/python/52-project-small-service/ | Project: small service
```
