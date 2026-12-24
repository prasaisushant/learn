---
title: HTTP and APIs
description: Talk to web services from Python. Requests and answers, keys, timeouts, pages, retries with growing pauses, limits, and orders that are never sent twice.
sidebar:
  label: HTTP and APIs
  order: 25
---

*Tested with Python 3.14.6 and httpx 0.29 on Linux. Time: about 90 minutes with the lab.*

```story
The web shop has an API. "Easy," says Sam, "three lines." And it works.
On Saturday, the café is full. The shop answers slowly. Sam's program waits, and waits. When it gives up, Sam has it try again. At once. Without a pause. Together with 40 others that do the same.
Now the shop does not answer at all any more. And one guest has ordered the same cake four times.
```

```guess
? You send an order to an API and get no answer, only a timeout. What do you know?
- The order did not arrive
- The order did arrive
+ Nothing: perhaps it arrived, and only the answer was lost
! This small gap is the reason for half of this page. You cannot close it. But you can make sure that it does no harm.
```

## The basics first

### Order at the counter

You go to the counter and say what you want: "Order number 17, please." You get an answer: "Here it is", "There is no such order", or "We are closed at the moment, come back later". That is HTTP. A program that offers such a counter for other programs has an **API**.

For practising, you need a shop of your own. In the lab directory [`25-http`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/25-http), there is `shop_api.py`. Start it in a **second terminal**, and let it run:

```bash norun
python3 shop_api.py
```

As a client, we use the library **httpx**. Install it in your environment: `.venv/bin/pip install httpx`. Then, in the first terminal, activate the environment with `source .venv/bin/activate`, so that `python3` is the right one:

```python title="first_call.py"
import httpx

response = httpx.get("http://127.0.0.1:8000/status")

print(response.status_code)
print(response.headers["content-type"])
print(response.text)
print(response.json()["status"])
```

```text
200
application/json
{"status": "ok", "orders": 250}
ok
```

1. `httpx.get(address)` sends the question and waits for the answer.
2. `status_code` is a number with three digits: how did it go?
3. `headers` are the notes on the envelope: which kind of content, how long, and more. Capital letters in the names do not matter.
4. `text` is the content as text, `json()` is the same, already parsed.

### The numbers

| Number | Meaning | Whose turn is it? |
| --- | --- | --- |
| 2xx | It has worked. 200 OK, 201 created, 204 no content | |
| 3xx | It is somewhere else | httpx follows only with `follow_redirects=True` |
| 4xx | **Your** mistake. 400 bad request, 401 who are you?, 403 you may not, 404 not found, 422 wrong content, 429 too often | Change something, then ask again |
| 5xx | A mistake **over there**. 500 internal error, 502 and 504 a proxy got no answer, 503 not at the moment | Wait, perhaps try again |

```python title="not_found.py"
import httpx

response = httpx.get("http://127.0.0.1:8000/orders/17")
print(response.status_code, response.json())

try:
    response.raise_for_status()
except httpx.HTTPStatusError as error:
    print(error)
```

```text
401 {'error': 'a valid key is needed'}
Client error '401 Unauthorized' for url 'http://127.0.0.1:8000/orders/17'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/401
```

Be careful with 3xx if you use the library `requests` instead: it follows by itself. And after 301, 302 or 303, a POST becomes a **GET without content**. So a wrong address can end with a friendly 200, and your data was never delivered. `response.history` shows the stops on the way, and `allow_redirects=False` forbids it.

As with other programs: **a bad number is no exception**. `raise_for_status()` turns it into one. Make it a habit, directly after the call.

### With a key

The shop wants to know who is asking:

```python title="with_key.py"
import httpx

KEY = "blue-key"

response = httpx.get(
    "http://127.0.0.1:8000/orders",
    params={"item": "tea", "page": 1},
    headers={"Authorization": f"Bearer {KEY}"},
    timeout=5,
)
response.raise_for_status()
data = response.json()
print(response.url)
print(len(data["orders"]), "orders, next page:", data["next"])
print(data["orders"][0])
```

```text
http://127.0.0.1:8000/orders?item=tea&page=1
83 orders, next page: None
{'id': 3, 'item': 'tea', 'cups': 4}
```

`params` builds the part after the `?` and takes care of special characters: `{"q": "tea & cake"}` becomes `q=tea+%26+cake`. The `&` would otherwise begin a new parameter. `Bearer` means: "whoever carries this key may come in." In a real program, the key comes from an environment variable or a file, never from the code.

```scene
title A question, and what can go wrong
c laptop 0,0.7 "Your program" "client"
n cloud 50,0.7 "the network" "loses things"
s server 100,0.7 "The shop" "server"
step You ask. The question can get lost already on the way. | c>n "GET /orders" blue ; n>s "GET /orders" blue | hi c
step The shop works on it. It can crash or be overloaded. | | hi s
step The answer comes back. **It can get lost, too.** Then the shop has done everything, and you know nothing. | s>n "200" green ; n>c "200" green | hi n
step So every call needs three answers from you: how long do I wait? Do I try again? What if it was already done? | | hi c
```

:::tip[First visit?]
Learn `httpx.get` with `params`, `headers` and `timeout`, and `raise_for_status()`. Then go to "Pages". The part about retries is the heart of this page. Read it again before you build something that runs every night.
:::

## Why this matters

A cloud provider had a disturbance of four minutes. After that, its login service did not come up again for hours. The reason were the clients: all programs in the world had been trying again, every second, without a pause. As soon as the service answered for a moment, a million requests fell upon it, and it went down again. This is called a **retry storm**. The friendly programs were part of the attack.

The cure is not on the server. It is in five lines of each client: wait, longer each time, and not all at the same moment.

## Objectives

After this page you can:

- send requests with parameters, headers and content
- read the answer, and tell the four families of status codes apart
- keep keys safe
- fetch all pages of a long list
- set timeouts, and retry in a way that helps the other side
- make sure that nothing is ordered twice
- test an API client without the internet

## Prerequisites

- [HTTP in the networking pages](/networking/)
- [JSON](/programming/python/24-data-formats/), [Errors](/programming/python/10-errors/), [Generators](/programming/python/12-generators/)
- [Environments](/programming/python/17-environments/): installing httpx

## Mental model

```mermaid
flowchart LR
  Q["request"] --> A{"answer?"}
  A -->|"2xx"| OK["use it"]
  A -->|"4xx"| ME["my mistake:<br/>report, do not repeat"]
  A -->|"429, 502, 503, 504,<br/>timeout"| W["wait, longer each time"]
  W -->|"not too often"| Q
  W -->|"enough"| F["give up with a clear error"]
```

## In depth

### A client that keeps the connection

`httpx.get` opens a connection for each call and closes it again. For HTTPS, this costs several journeys through the network each time. A `Client` keeps it open, and common settings stand in one place:

```python title="client_demo.py"
import httpx

with httpx.Client(
    base_url="http://127.0.0.1:8000",
    headers={"Authorization": "Bearer blue-key", "User-Agent": "cup-report/1.0"},
    timeout=5,
) as client:
    print(client.get("/orders/17").json())
    created = client.post("/orders", json={"item": "tea", "cups": 2})
    print(created.status_code, created.headers["location"])
    wrong = client.post("/orders", json={"item": "tea"})
    print(wrong.status_code, wrong.text)
```

```text title="Example run"
{'id': 17, 'item': 'soup', 'cups': 3}
201 /orders/251
422 {"error": "expected item and cups"}
```

- `base_url` is put in front of each path.
- `User-Agent` says who you are. Then the people of the API can contact you, before they block you.
- `json=` turns the dictionary into JSON **and** sets the right header. `data=` would send a form, as a web page does (`item=tea&cups=2`, with another header), `files=` a file, `content=` raw bytes.
- `response.is_success` is true for every 2xx. (In `requests`, there is `response.ok`, which is also true for 3xx.) And `client.request("GET", url)` does the same as `client.get(url)`. It is useful if the method comes from a variable.

| Method | For | May be repeated? |
| --- | --- | --- |
| GET | read | yes |
| PUT | set completely | yes, the result is the same |
| DELETE | delete | yes, afterwards it is gone |
| PATCH | change a part | depends |
| POST | create, trigger | **no**, each time something new |

An operation that you can repeat without harm is called **idempotent**. This word will accompany you to the last page of the course.

### Timeouts: four of them

```python title="slow_call.py"
import time

import httpx

start = time.monotonic()
try:
    httpx.get("http://127.0.0.1:8000/slow", timeout=httpx.Timeout(1, connect=3))
except httpx.TimeoutException as error:
    print(type(error).__name__, f"after {time.monotonic() - start:.0f} second")
try:
    httpx.get("http://127.0.0.1:9", timeout=1)
except httpx.TransportError as error:
    print(type(error).__name__, error)
```

```text
ReadTimeout after 1 second
ConnectError [Errno 111] Connection refused
```

| Timeout | Until when do I wait for ... |
| --- | --- |
| `connect` | the connection |
| `read` | the **next piece** of the answer |
| `write` | sending the next piece |
| `pool` | a free connection in the client |

In `httpx.Timeout(1, connect=3)`, the first number counts for all four, and `connect=3` replaces it for this one.

Note the `read`: a server that sends one byte every four seconds never reaches a limit of five seconds. If you need a limit for the whole, check the clock yourself. httpx uses 5 seconds if you say nothing. The library `requests` waits **forever** without `timeout`, and that has stopped many a night job.

The family of exceptions: `httpx.HTTPError` is above all. Below it, there is `TransportError` for everything without an answer (with `TimeoutException`, `ConnectError` and others), and `HTTPStatusError` from `raise_for_status`.

### Pages

No API gives you a million entries at once. You get a page, and a hint where it goes on:

```python title="pages.py"
import httpx


def all_orders(client):
    """Yield every order, page by page."""
    url = "/orders"
    while url:
        response = client.get(url)
        response.raise_for_status()
        data = response.json()
        yield from data["orders"]
        url = data["next"]


def main():
    headers = {"Authorization": "Bearer blue-key"}
    with httpx.Client(base_url="http://127.0.0.1:8000", headers=headers) as client:
        print(sum(1 for _ in all_orders(client)) >= 250)


if __name__ == "__main__":
    main()
```

```text
True
```

The generator hides the pages. Whoever uses it sees one long stream and may stop at any time. There are three usual forms:

| Form | Looks like | Remember |
| --- | --- | --- |
| Address of the next page | `"next": "/orders?page=2"`, or a header `Link` | Take it as it is, do not build it |
| Token (*cursor*) | `"next_token": "a8f..."` | Send it back unchanged. Most stable |
| Number | `?page=2&per_page=100` | If something new comes in while you read, entries move, and you see some twice or never |

The most frequent bug with APIs: **only the first page is read**, and in the test with 20 entries, nobody notices.

### Try again, but politely

Which errors go away by themselves? Timeouts, broken connections, 429, 502, 503, 504. Which do not? 400, 401, 403, 404, 422: the same question gets the same answer.

```python title="polite.py"
import random
import time

import httpx

TRY_AGAIN = {429, 502, 503, 504}


def get_with_retry(client, url, *, attempts=5, base=0.1, longest=10):
    """GET with growing pauses. Return the answer, or raise the last error."""
    for attempt in range(1, attempts + 1):
        wait = random.uniform(0, min(longest, base * 2**attempt))
        try:
            response = client.get(url)
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as error:
            if error.response.status_code not in TRY_AGAIN or attempt == attempts:
                raise
            reason = error.response.status_code
            if "retry-after" in error.response.headers:
                wait = float(error.response.headers["retry-after"])
        except httpx.TransportError as error:
            if attempt == attempts:
                raise
            reason = type(error).__name__
        print(f"attempt {attempt}: {reason}, trying again")
        time.sleep(wait)


with httpx.Client(base_url="http://127.0.0.1:8000", timeout=2) as client:
    print(get_with_retry(client, "/flaky").json())
    print(get_with_retry(client, "/limited").json())
```

```text
attempt 1: 503, trying again
attempt 2: 503, trying again
{'status': 'ok'}
attempt 1: 429, trying again
{'status': 'ok'}
```

A connection that breaks is not always harmless. `ConnectTimeout` and `ConnectError` mean: nobody has seen your question. After a `ReadTimeout`, the server may have done everything. For a GET, this does not matter. For a POST, read the next section.

Four rules are in the program:

1. **Growing pauses** (*exponential backoff*): at most 0.2, 0.4, 0.8 seconds and so on, `base * 2 ** attempt`. A service that is on the ground gets more and more air. `longest` limits it.
2. **Chance** (*jitter*): `random.uniform(0, ...)`. If 1,000 clients fail at the same second, they must not come back at the same second. Some prefer half fixed and half chance, `random.uniform(0.5, 1) * ...`. Then the pause is never close to zero.
3. **`Retry-After` wins.** If the server says how long, then so long. (It can also be a date. Real libraries handle both.)
4. **An end.** After five attempts, there is an error. Whoever has called you may also have a time limit.

And one more rule for large systems: **only one floor repeats.** If each of three layers tries 4 times, 4 × 4 × 4 = 64 requests arrive at the bottom. You find ready solutions in the library `tenacity`, and simple ones in `httpx.HTTPTransport(retries=3)`, but this one only repeats failed **connections**.

```bars
title Who comes back when? Wait at most, by attempt (base 0.1)
after attempt 1 | 12 | 0.2 s | green
after attempt 2 | 25 | 0.4 s | green
after attempt 3 | 50 | 0.8 s | blue
after attempt 4 | 100 | 1.6 s | orange
after attempt 5 | 0 | no pause, it gives up | red
```

### Never order twice

Back to the four cakes. A POST timed out. If you repeat it, there may be two orders. If you do not, there may be none. The way out: **the order gets a number from you before the first attempt.** All attempts carry the same one:

```python title="once.py"
import uuid

import httpx

with httpx.Client(base_url="http://127.0.0.1:8000", headers={"Authorization": "Bearer blue-key"}) as client:
    key = str(uuid.uuid4())
    numbers = set()
    for attempt in range(3):
        response = client.post(
            "/orders", json={"item": "cake", "cups": 1}, headers={"Idempotency-Key": key},
        )
        print("status", response.status_code)
        numbers.add(response.json()["id"])
    print("different orders:", len(numbers))
```

```text
status 201
status 200
status 200
different orders: 1
```

`uuid4` gives a random number that practically never repeats. The first time, the server answers 201, created. After that, it recognizes the key and answers 200 with the **same** order. Nothing was created a second time. Payment services such as Stripe work like this. It needs the help of the server. If the API does not offer it, look before you repeat: "is there already an order with my number?"

**The key is made once per order, not once per attempt.** If you put `uuid4()` into the loop, everything was in vain.

### Large answers, piece by piece

`response.text` holds everything in memory. For a file of 5 GB:

```python norun
with client.stream("GET", "/backup.tar") as response:
    response.raise_for_status()
    with open("backup.tar.part", "wb") as file:
        for piece in response.iter_bytes():
            file.write(piece)
```

Afterwards compare a checksum, if the server offers one, and only then rename the file. The header `content-length` also helps, but only if nothing was packed on the way: with `content-encoding: gzip`, it counts the packed bytes. Send `Accept-Encoding: identity` to forbid that.

The `with` is important here. As long as the answer is neither read to the end nor closed, it occupies its connection. A client has 100 of them. If you forget the `with`, everything works for a day, and then every call ends with `PoolTimeout`. A longer timeout only delays it.

### Safety

- **HTTPS, and never `verify=False`.** It switches off the check whether you are really talking to the right server. For an internal certificate authority, hand over its certificate: `context = ssl.create_default_context(cafile="company-ca.pem")`, and then `httpx.Client(verify=context)`.
- **Keys never in the address:** `?key=...` lands in the logs of every proxy. In the header, it does not.
- **Log the address and the number, not the headers.**
- **Foreign addresses:** if users may tell your server which address to fetch, they can ask it for internal ones, such as `http://169.254.169.254/` with the keys of the cloud. This is called SSRF. Allow only known hosts.

### Test without the internet

The client asks a *transport*. You can exchange it for one that answers from your test:

```python title="test_pages.py"
import httpx

from pages import all_orders


def answer(request):
    if request.url.params.get("page") == "2":
        return httpx.Response(200, json={"orders": [{"id": 3}], "next": None})
    return httpx.Response(200, json={"orders": [{"id": 1}, {"id": 2}], "next": "/orders?page=2"})


def test_all_pages_are_read():
    client = httpx.Client(transport=httpx.MockTransport(answer), base_url="http://shop")

    assert [order["id"] for order in all_orders(client)] == [1, 2, 3]
```

```bash
pytest -q test_pages.py
```

```text title="Example run"
.                                                                        [100%]
1 passed in 0.16s
```

`answer` gets each request and decides what comes back. So you can also create a 503, an HTML page or a timeout (`raise httpx.ReadTimeout("slow")`), which you would never get on demand from the real API.

### httpx, requests, urllib

| Library | Notes |
| --- | --- |
| `requests` | The classic one. In countless programs. No default timeout, no async |
| `httpx` | Nearly the same usage, timeouts by default, HTTP/2, and also with `asyncio` (stage 5) |
| `httpx2` | The continuation of `httpx` by other people, since `httpx` itself changes only rarely. Used in nearly the same way, `import httpx2`. Look at both when you start something new |
| `urllib.request` | In the standard library. Enough for a simple GET without dependencies. No default timeout either |
| The SDK of the provider | For AWS, Azure, Kubernetes and others. It already knows pages, retries and signatures. Next page |

With `requests`, it is `requests.Session()` instead of `httpx.Client()`, and nearly everything else is called the same. Its exceptions are all below `requests.RequestException`: `ConnectTimeout` (never arrived), `ReadTimeout` (perhaps done), and `ConnectionError`.

```fact
418: I'm a teapot.
This status code really exists. It comes from an April Fools' joke of 1998, the protocol for coffee machines on the internet. When somebody wanted to remove it from the lists in 2017, there was so much protest that the number is now officially reserved.
```

## Worked example

**Problem:** "How many cups of each kind were ordered?" The answer should be printed every evening, without supervision.

1. **Read the documentation of the API first,** and look for five things: login, pages, limits, error format, idempotency. For our shop, it stands at the top of `shop_api.py`.
2. **Decide what happens when something fails.** The number must be complete, or there must be an error. Half a sum is worse than none.
3. **Layers:** one function that fetches, one that calculates, one that prints.

   ```python title="cups.py"
   import os
   import sys
   from collections import Counter

   import httpx


   def all_orders(client):
       """Yield every order, page by page."""
       url = "/orders"
       while url:
           response = client.get(url)
           response.raise_for_status()
           data = response.json()
           yield from data["orders"]
           url = data["next"]


   def cups_per_item(orders):
       """Return how many cups of each kind were ordered."""
       cups = Counter()
       for order in orders:
           cups[order["item"]] += order["cups"]
       return cups


   def main():
       key = os.environ.get("SHOP_KEY")
       if not key:
           sys.exit("cups: the environment variable SHOP_KEY is missing")
       with httpx.Client(
           base_url=os.environ.get("SHOP_URL", "http://127.0.0.1:8000"),
           headers={"Authorization": f"Bearer {key}"},
           timeout=10,
       ) as client:
           try:
               cups = cups_per_item(all_orders(client))
           except httpx.HTTPStatusError as error:
               sys.exit(f"cups: the shop said {error.response.status_code}: {error.response.text[:200]}")
           except httpx.TransportError as error:
               sys.exit(f"cups: no answer from the shop: {type(error).__name__}")
       for item, count in cups.most_common():
           print(f"{item:<6}{count:>5}")


   if __name__ == "__main__":
       main()
   ```

   ```bash
   python3 cups.py
   SHOP_KEY=wrong python3 cups.py
   SHOP_KEY=blue-key SHOP_URL=http://127.0.0.1:9 python3 cups.py
   SHOP_KEY=blue-key python3 cups.py | wc -l
   ```

   ```text
   cups: the environment variable SHOP_KEY is missing
   cups: the shop said 401: {"error": "a valid key is needed"}
   cups: no answer from the shop: ConnectError
   3
   ```

4. **Three different errors, three different sentences.** On Monday morning, you know at once whether the key, the network or the shop was the reason.
5. **What is missing?** The retry. That is your lab.

## Demo lab

Files are in
[`labs/programming/python/25-http`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/25-http).

You write `client.py`, a client for the shop that survives a bad Saturday. The check brings its own shop, which behaves very badly. Install httpx in the environment first.

1. `class ShopError(Exception)`.
2. `class ShopClient` with `__init__(self, base_url, key, *, sleep=time.sleep, timeout=5)`. **All waiting goes through `sleep`**, so that a test does not have to wait.
3. `client.orders()` yields all orders of all pages. It must not fetch page 2 before somebody wants an order from it.
4. 429, 502, 503, 504, and every `httpx.TransportError` are repeated, with growing pauses and at most **five** attempts in all. If there is a `Retry-After`, wait at least this long.
5. All other errors (4xx, 500) are not repeated. They become a `ShopError` with the status code in the message, and the key never appears in it.
6. After five failures, there is a `ShopError`, too.
7. `client.create_order(item, cups)` creates an order and returns its number (`id`). Even if answers get lost, there is only **one** order at the end.
8. `.venv/bin/python check.py ~/python/client.py`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```python title="client.py" norun
import random
import time
import uuid

import httpx

TRY_AGAIN = {429, 502, 503, 504}
ATTEMPTS = 5


class ShopError(Exception):
    """The shop could not do what was asked."""


class ShopClient:
    """A client that repeats what can be repeated."""

    def __init__(self, base_url, key, *, sleep=time.sleep, timeout=5):
        self._sleep = sleep
        self._http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {key}"},
            timeout=timeout,
        )

    def _request(self, method, url, **options):
        """Send a request, repeat it if this makes sense, and return the parsed answer."""
        for attempt in range(ATTEMPTS):
            wait = random.uniform(0.5, 1) * 2**attempt / 2
            try:
                response = self._http.request(method, url, **options)
            except httpx.TransportError as error:
                reason = type(error).__name__
            else:
                if response.is_success:
                    return response.json()
                reason = f"status {response.status_code}"
                if response.status_code not in TRY_AGAIN:
                    raise ShopError(f"{method} {url}: {reason}: {response.text[:200]}")
                wait = max(wait, float(response.headers.get("retry-after", 0)))
            if attempt < ATTEMPTS - 1:
                self._sleep(wait)
        raise ShopError(f"{method} {url}: {reason}, gave up after {ATTEMPTS} attempts")

    def orders(self):
        """Yield all orders."""
        url = "/orders"
        while url:
            data = self._request("GET", url)
            yield from data["orders"]
            url = data["next"]

    def create_order(self, item, cups):
        """Create one order, exactly once. Return its number."""
        headers = {"Idempotency-Key": str(uuid.uuid4())}
        data = self._request("POST", "/orders", json={"item": item, "cups": cups}, headers=headers)
        return data["id"]
```

The pauses are half fixed and half chance: `2**attempt / 2` is 0.5, 1, 2 and 4 seconds, and `uniform(0.5, 1)` takes something between half and all of it. So they always grow. `else` after `try` runs if there was no exception.

The key for the order is created in `create_order`, outside of the loop in `_request`. So all attempts have the same one.

</details>

## Exercises

**Recall**

1. What is the difference between 401 and 403? Between 502 and 500?
2. Which of the methods GET, POST, PUT, DELETE are idempotent?
3. What are the four rules of a polite retry?

**Apply**

4. Write the call: search for `blue cup` at `/search`, with the parameter `q`, and a limit of 3 seconds.
5. An API gives `{"items": [...], "nextToken": "abc"}`, and wants the token as the parameter `token`. In the last answer, `nextToken` is missing. Write the generator.
6. Write a `MockTransport` function that answers 503 the first time, and then 200.

**Troubleshoot**

7. `response.json()` raises a `JSONDecodeError`, and the status is 200. What do you do?
8. Your report always shows exactly 100 servers. What do you suspect?
9. At exactly 0:00, the API answers 429 for all your 300 jobs. Name two measures.

**Design**

10. Your service calls another one, which has been down for ten minutes. Each of your users now waits for 5 attempts. What would be better?
11. A payment was sent, and there was a timeout. The API has no idempotency key. What do you do?
12. Your boss wants to ask an API for changes every second. What do you suggest?

<details>
<summary>Solutions</summary>

1. 401: the server does not know who you are (key missing or wrong). 403: it knows you, but you may not. 500: the program over there has crashed. 502: a proxy in front of it got no sensible answer from it.
2. GET, PUT, DELETE. POST is not.
3. Growing pauses, chance, `Retry-After` has priority, an end.
4. `httpx.get(base + "/search", params={"q": "blue cup"}, timeout=3)`.
5. ```python norun
   def all_items(client):
       token = None
       while True:
           params = {"token": token} if token else {}
           response = client.get("/items", params=params)
           response.raise_for_status()
           data = response.json()
           yield from data["items"]
           token = data.get("nextToken")
           if not token:
               return
   ```

6. ```python norun
   calls = []

   def answer(request):
       calls.append(request)
       return httpx.Response(503 if len(calls) == 1 else 200, json={"status": "ok"})
   ```

7. Look at `response.headers["content-type"]` and `response.text[:200]`. Often, it is a login page after a redirect, or a proxy.
8. Only the first page is read.
9. Do not start all at the same time (a random delay of some minutes), and share a limit: a queue with few workers instead of 300 at once. And of course, respect `Retry-After`.
10. After some failures, do not ask at all for a while, and tell the user at once: "not available at the moment". This is a *circuit breaker*, and it comes in stage 8. Or give a slightly old answer from a cache.
11. Do not simply repeat. First ask: "is there a payment for order 4711?" If the API cannot even do that, a human must look. For money, no guessing.
12. Ask whether the API offers *webhooks*, so that it calls you when something changes. Otherwise ask less often, with `If-None-Match` and an *ETag*: if nothing has changed, a very short 304 comes back.

</details>

## Break-fix scenario

Time limit: 25 minutes. The shop from `shop_api.py` must be running. `broken.py` in the lab directory counts the tea orders and creates a new order:

```python title="broken.py" norun
import time
import uuid

import httpx

client = httpx.Client(base_url="http://127.0.0.1:8000")


def retry(action):
    while True:
        try:
            return action()
        except Exception:
            time.sleep(0)


def tea_orders():
    response = client.get("/orders?item=tea&key=blue-key")
    return len(response.json()["orders"])


def order(item):
    response = client.post(
        "/orders",
        json={"item": item, "cups": 1},
        headers={"Authorization": "Bearer blue-key", "Idempotency-Key": str(uuid.uuid4())},
    )
    response.raise_for_status()
    return response.json()["id"]


print("status:", retry(lambda: client.get("/flaky").json()))
print("tea:", retry(tea_orders))
print("cake ordered:", retry(lambda: order("cake")) > 250)
```

**What Lena reports:** "It hangs with full CPU, and the terminal of the shop is running like mad. The first line is also strange: it says *please try again* and goes on."

Directly after a fresh start of the shop, the right output is:

```text title="Example run"
status: {'status': 'ok'}
tea: 83
cake ordered: True
```

(For more than 100 tea orders, it should also work.)

<details>
<summary>Solution</summary>

1. `/flaky` answers 503, which is no exception. Without `raise_for_status()`, the error text is taken for the answer.
2. `retry` never ends, does not wait, and also repeats mistakes that will never go away: `except Exception` catches the `KeyError` for `orders`. Repeat only for `httpx.TransportError` and for 429, 502, 503, 504, at most five times, with growing pauses.
3. The reason for the `KeyError`: the key is in the address. This API wants it in the header, and it does not belong into an address anyway. The answer was 401. With `raise_for_status()`, you would have seen it at once.
4. Only the first page is read. Follow `next`.
5. The `uuid4()` is created in the function that is repeated, so there is a new one for each attempt. Create it outside, and hand it in.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The server answers 404. What does `httpx.get` do?
- It raises an exception
+ It returns the answer, as always
- It tries again
! `raise_for_status()` makes an exception out of it.

? Which status code should you not repeat?
- 503
- 429
+ 422
! The same wrong content gets the same answer.

? Type the number of the status code for "too many requests".
= 429
! Look for the header `Retry-After`.

? Why do you add chance to the pauses?
+ So that not all clients come back at the same moment
- So that nobody can guess the time
- So that it is faster
! Otherwise, they fall upon the service like a wave.

? You send a POST and get a timeout. What is true?
- Nothing was created
+ Perhaps it was created
- It was created for sure
! The answer can be lost as well as the question.

? Where is an idempotency key created?
- At each attempt, anew
- On the server
+ Once, before the first attempt
! All attempts carry the same one.

? Your list always has exactly 100 entries. What was probably forgotten?
+ The other pages
- The key
- `json()`
! In the test with 20 entries, nobody notices.

? Which header usually carries the key? Type its name.
= Authorization
! For example `Authorization: Bearer ...`.

? What is the advantage of `httpx.Client` over `httpx.get`?
- It can also send POST
+ It keeps connections open, and holds common settings
- It needs no timeout
! For HTTPS, this saves several journeys each time.

? What does `verify=False` do?
- It makes the program faster and is harmless
- It switches off the timeout
+ It switches off the check who is on the other side
! Anybody on the way could read and change everything.
```

## Common mistakes

- **No timeout.** The program hangs on the one night when it matters.
- **`except Exception` around the call,** and then "try again". It also repeats your own typing mistakes.
- **Trusting the content.** An API can also change. Check it at the border, as on the last page.
- **One connection per call** in a loop with 10,000 rounds.

## In production

- **Watch the calls to others:** number, duration, errors, for each target. Then you know at once whether you or they are the reason.
- **Know your limits:** many APIs send headers such as `X-RateLimit-Remaining`. Slow down **before** it is 0.
- **Rotate keys** without a stop: for a while, both the old and the new one are valid.
- **Pass on the number of the request** in a header, see the page about [logging](/programming/python/21-logging/#all-lines-of-one-request).

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | `net/http` in the standard library is enough for production. But the default client has **no** timeout, as in `requests`. You must close the body yourself |
| Rust | The library `reqwest`. The answer goes directly into a type, with `serde` |
| Shell | `curl --fail --retry 5 --max-time 10`. Without `--fail`, a 500 also counts as a success there |

## Oral questions

1. *How do you build a retry?* Strong answer: which errors, growing pauses, jitter, `Retry-After`, an end, only one layer. ([Try again, but politely](#try-again-but-politely))
2. *What does idempotent mean, and why is it important?* Strong answer: repeat without harm, methods, key, lost answers. ([Never order twice](#never-order-twice))
3. *Which timeouts are there?* Strong answer: connect, read, write, pool; read is per piece. ([Timeouts](#timeouts-four-of-them))
4. *How do you read a long list from an API?* Strong answer: pages, generator, token, entries that move. ([Pages](#pages))
5. *How do you test an API client?* Strong answer: transport or fake, produce errors, few real calls. ([Test without the internet](#test-without-the-internet))

## Cheat sheet

| Task | How |
| --- | --- |
| Client | `httpx.Client(base_url=..., headers={...}, timeout=5)` |
| Read | `client.get("/x", params={"page": 2})` |
| Send JSON | `client.post("/x", json={...})` |
| Check | `response.raise_for_status()` |
| Content | `response.json()`, `.text`, `.content`, `.headers` |
| No answer | `except httpx.TransportError` |
| Bad status | `except httpx.HTTPStatusError as e: e.response.status_code` |
| Large files | `with client.stream("GET", url) as r: for piece in r.iter_bytes():` |
| Exactly once | `Idempotency-Key`, created before the first attempt |
| Test | `httpx.Client(transport=httpx.MockTransport(f))` |

## Primary sources

- [httpx](https://www.python-httpx.org/), [requests](https://requests.readthedocs.io/)
- [RFC 9110: HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110)
- [AWS: exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)

```next
Your client waits politely, reads every page, and never orders the same cake twice.
The Blue Cup now has twelve servers, a cloud account and a small Kubernetes cluster. "Which of them have no backup?" asks Mira. You could click through three websites. Or you ask all of them from one program.
/programming/python/26-servers-and-cloud/ | Servers, cloud and Kubernetes
```
