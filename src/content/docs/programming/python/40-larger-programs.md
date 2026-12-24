---
title: Designing a larger program
description: How to cut a program so that it can still be changed after three years. A core without a database, contracts between parts, dependencies in one direction, and decisions that are written down.
sidebar:
  label: Designing a larger program
  order: 40
---

*Tested with Python 3.14.6 on Linux. Time: about 100 minutes with the lab.*

```story
It began with 60 lines. Sam wrote them in one afternoon: take an order, calculate the price, store it, send a mail.
Now there are 2,300 lines, in one file. The bank that handles the card payments has raised its fees, and Mira wants to change to another one.
"How long will it take?" she asks.
Sam scrolls. The name of the bank occurs in 71 places. In between: prices, mails, SQL. "Three weeks," says Sam. "Perhaps four."
Mira looks through the hatch into the kitchen. "When I bought the new oven," she says, "I had to pull one plug out and put another one in. Why is there no plug here?"
```

```guess
? What makes a large program hard to change?
- It has too many lines
- It is written in the wrong language
+ Things that have nothing to do with each other are mixed in the same place
! A program with 100,000 lines can be pleasant, and one with 500 a nightmare. What counts is how much you have to **know** and **touch** for one change.
```

## The basics first

### One function that does everything

```python title="mixed.py"
import sqlite3
import smtplib


def order(guest, item, amount):
    connection = sqlite3.connect("shop.db")
    price = connection.execute("SELECT cents FROM prices WHERE item = ?", (item,)).fetchone()[0]
    total = price * amount
    if amount >= 10:
        total = total * 90 // 100
    connection.execute("INSERT INTO orders VALUES (?, ?, ?, ?)", (guest, item, amount, total))
    connection.commit()
    with smtplib.SMTP("mail.example.com") as mail:
        mail.sendmail("shop@example.com", guest, f"Thank you! {total / 100:.2f}")
```

(`smtplib` from the standard library talks to a mail server: `SMTP(address)` connects, and `sendmail(from, to, text)` hands over a mail.)

It works. Now answer three questions:

1. **Is the discount right with exactly 10?** To test it, you need a database *and* a mail server.
2. **The mail server is down. Is the order stored?** Yes, but the guest sees an error, and orders again.
3. **Mira wants a receipt on paper instead of a mail.** Where do you change it? In the same function in which the discount is.

The reason for all three: **deciding** and **doing** are mixed. The discount is a decision. It needs no database, only numbers.

### Take the decision out

```python title="prices.py"
def total(price, amount):
    """Return the total in cents. From 10 pieces on, there is a discount of 10 percent."""
    full = price * amount
    return full * 90 // 100 if amount >= 10 else full


print(total(280, 9), total(280, 10))
```

```text
2520 2520
```

Nine coffees cost as much as ten: the tenth is free. Same numbers in, same number out. No database, no mail, no network. You can test this function a thousand times per second, and understand it without knowing anything else.

This is the most important move on this page. It is called **functional core, imperative shell**: in the middle the decisions, as pure functions. Around it a thin layer that fetches, stores and sends.

```boxes
title The same program, cut in two ways
row mixed
seg order() | SQL + discount + SQL + mail, all in one | red
row separated
seg fetch | SQL | gray
seg decide | the discount | green
seg do | SQL, mail | gray
```

### A plug: what I need, not who does it

Now the mail. The function that takes orders does not need a *mail server*. It needs **somebody who informs the guest**. We write down exactly this, with a [`Protocol`](/programming/python/16-type-hints/), and let somebody hand it to us:

```python title="plug.py"
from typing import Protocol


class Messenger(Protocol):
    def tell(self, guest: str, text: str) -> None: ...


def thank(guest: str, cents: int, messenger: Messenger) -> None:
    messenger.tell(guest, f"Thank you! {cents / 100:.2f}")


class Printer:
    def tell(self, guest, text):
        print(f"[paper for {guest}] {text}")


class Chat:
    def tell(self, guest, text):
        print(f"[chat to {guest}] {text}")


thank("ana", 2520, Printer())
thank("ana", 2520, Chat())
```

```text
[paper for ana] Thank you! 25.20
[chat to ana] Thank you! 25.20
```

`thank` does not know who carries the message. That is the plug. The `Protocol` describes the shape of the socket, and `Printer` and `Chat` fit into it. A third one for mails can come at any time, without changing a single character of `thank`.

```scene
title Core and shell
w phone 0,0.5 "web page" "entrance"
c terminal 0,1.7 "command" "entrance"
k crown 50,1.1 "the core" "prices, rules"
d db 100,0.5 "database" "can be exchanged"
b parcel 100,1.7 "bank, mail" "can be exchanged"
step Requests come in through different entrances. All of them call the same core. | w>k "order" blue; c>k "order" blue | hi k
step The core decides. It knows neither the web nor SQL, only the rules of the café. | | hi k
step What it needs from outside, it asks for through a socket: "store this". | k>d "save(order)" green | hi d
step The bank changes? One new part is put in. The core does not notice. | k>b "pay(cents)" orange | hi b
```

:::tip[First visit?]
Remember two things: separate deciding from doing, and hand over what a function needs instead of fetching it inside. This alone makes most programs of up to 1,000 lines good. Come back for the layers when yours grows beyond that.
:::

## Why this matters

Code is written once, and changed for years. In most teams, much more time goes into **reading and changing** than into writing. How a program is cut decides whether a change takes an hour or a month. And nobody notices it on the first day, since on the first day everything is quick.

A pattern that you will meet: a team is to replace the database. "We only use it in one place," they say. Then they search for `SELECT`, and find it in the web pages, in the templates for mails, and in a function called `format_name`. The migration takes a year. The sentence was wrong because nothing had ever **enforced** it.

## Objectives

After this page you can:

- separate decisions from effects, and test the decisions without anything else
- describe with a `Protocol` what a part needs
- divide a program into core, services and adapters, with dependencies in one direction
- let a test guard this direction
- judge when all this is too much
- write down a decision so that it can still be understood in two years

## Prerequisites

- [Modules and packages](/programming/python/11-modules-and-packages/), [Classes](/programming/python/13-classes/), [Type hints](/programming/python/16-type-hints/)
- [Testing](/programming/python/18-testing/), [Databases](/programming/python/27-databases/)

## Mental model

```mermaid
flowchart LR
  E["entrances<br/>web.py, cli.py"] --> S["services<br/>place an order"]
  S --> C["core<br/>prices, rules"]
  A["adapters<br/>sqlite, bank, mail"] --> C
  M["main.py<br/>plugs everything together"] --> E & A
```

An arrow means "imports" or "knows". **All arrows point to the core.** The core knows nobody. So you can change everything outside without touching it, and that is right, since the rules of a café live longer than any database.

## In depth

### Two words: cohesion and coupling

- **Cohesion:** what changes together lies together. The rule for the discount and its limit belong in the same file.
- **Coupling:** how much one part has to know about another one. The less, the better.

You can measure coupling without a tool. Ask: *if I change this, what else do I have to open?* If the answer is "I do not know", it is high.

A practical test is Git: which files are always changed in the same commit? They belong together, no matter in which directories they are.

### The layers, with code

A complete, small example. First the **core**, `cafe/core.py`. It imports only from the standard library:

```python title="cafe/core.py"
"""The rules of the Blue Cup. This file knows no database and no network."""

from dataclasses import dataclass


class OrderError(Exception):
    """The order cannot be accepted. The text is meant for the guest."""


@dataclass(frozen=True)
class Order:
    id: str
    guest: str
    item: str
    amount: int
    cents: int


def make_order(id, guest, item, amount, prices):
    """Check a wish, and return the order. All rules are here."""
    if item not in prices:
        raise OrderError(f"we have no {item}")
    if not 1 <= amount <= 50:
        raise OrderError("between 1 and 50 pieces, please")
    full = prices[item] * amount
    return Order(id, guest, item, amount, full * 90 // 100 if amount >= 10 else full)
```

Then the **service**, a use case from beginning to end. It says **in which order** things happen, and which sockets it needs:

```python title="cafe/service.py"
"""What one can do with the shop."""

from typing import Protocol

from cafe.core import Order, make_order


class Store(Protocol):
    def prices(self) -> dict[str, int]: ...
    def save(self, order: Order) -> None: ...


class Bank(Protocol):
    def pay(self, order_id: str, cents: int) -> None: ...


class Shop:
    def __init__(self, store: Store, bank: Bank, new_id):
        self.store = store
        self.bank = bank
        self.new_id = new_id

    def order(self, guest: str, item: str, amount: int) -> Order:
        order = make_order(self.new_id(), guest, item, amount, self.store.prices())
        self.bank.pay(order.id, order.cents)
        self.store.save(order)
        return order
```

The **adapters** translate between the sockets and the real world:

```python title="cafe/sqlite_store.py"
"""Orders in SQLite."""

import sqlite3

from cafe.core import Order


class SqliteStore:
    def __init__(self, path):
        self.connection = sqlite3.connect(path)
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS prices (item TEXT PRIMARY KEY, cents INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, guest TEXT, item TEXT,
                                               amount INTEGER, cents INTEGER);
        """)

    def set_price(self, item, cents):
        with self.connection:
            self.connection.execute("INSERT OR REPLACE INTO prices VALUES (?, ?)", (item, cents))

    def prices(self):
        return dict(self.connection.execute("SELECT item, cents FROM prices"))

    def save(self, order):
        with self.connection:
            self.connection.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                                    (order.id, order.guest, order.item, order.amount, order.cents))

    def get(self, id):
        row = self.connection.execute("SELECT * FROM orders WHERE id = ?", (id,)).fetchone()
        return Order(*row) if row else None
```

And at the very end, **one** place that knows everybody, and puts the plugs in:

```python title="cafe/__main__.py"
"""Put the parts together, and start."""

import sys
import uuid

from cafe.core import OrderError
from cafe.service import Shop
from cafe.sqlite_store import SqliteStore


class TalkingBank:
    def pay(self, order_id, cents):
        print(f"bank: {cents} cents")


def main():
    store = SqliteStore("cafe.db")
    store.set_price("coffee", 280)
    shop = Shop(store, TalkingBank(), new_id=lambda: uuid.uuid4().hex)
    try:
        order = shop.order(sys.argv[1], sys.argv[2], int(sys.argv[3]))
    except OrderError as error:
        sys.exit(f"sorry, {error}")
    print("stored:", store.get(order.id).cents)


if __name__ == "__main__":
    main()
```

```bash
python3 -m cafe ana coffee 10
python3 -m cafe ana pizza 1
```

```text
bank: 2520 cents
stored: 2520
sorry, we have no pizza
```

This place is called the *composition root*. There is only one of it per program. Everywhere else, nobody builds their own helpers.

**This small program still has a gap.** `order` first pays, and then stores. If the power fails between the two lines, the guest has paid, and there is no order. The cure is to write down the order **before** the payment, as "pending". The next page, [When things fail](/programming/python/41-failure/), closes this gap. For now, look only at the structure.

The pattern has several names in books: *ports and adapters*, or *hexagonal architecture*. A port is what we call a socket here.

**Where does the new bank go?** One new file, `cafe/other_bank.py`, and one line in `__main__.py`. That is the plug that Mira meant.

### Tests that take milliseconds

Because the shop gets its parts, the test can give it other ones. Not a mock that repeats each call, but a **fake**: a small, real implementation in memory.

```python title="test_shop.py"
import itertools

import pytest

from cafe.core import OrderError
from cafe.service import Shop
from cafe.sqlite_store import SqliteStore


class MemoryStore:
    def __init__(self):
        self.known, self.orders = {}, {}

    def set_price(self, item, cents):
        self.known[item] = cents

    def prices(self):
        return dict(self.known)

    def save(self, order):
        self.orders[order.id] = order

    def get(self, id):
        return self.orders.get(id)


class MemoryBank:
    def __init__(self, broken=False):
        self.payments, self.broken = [], broken

    def pay(self, order_id, cents):
        if self.broken:
            raise ConnectionError("the bank does not answer")
        self.payments.append((order_id, cents))


@pytest.fixture(params=["memory", "sqlite"])
def store(request):
    store = MemoryStore() if request.param == "memory" else SqliteStore(":memory:")
    store.set_price("cake", 420)
    return store


def make_shop(store, bank):
    numbers = itertools.count(1)
    return Shop(store, bank, new_id=lambda: str(next(numbers)))


def test_an_order_is_paid_and_stored(store):
    bank = MemoryBank()
    order = make_shop(store, bank).order("ana", "cake", 10)
    assert bank.payments == [("1", 3780)]
    assert store.get("1") == order


def test_without_payment_nothing_is_stored(store):
    with pytest.raises(ConnectionError):
        make_shop(store, MemoryBank(broken=True)).order("ana", "cake", 1)
    assert store.get("1") is None


def test_a_refused_order_costs_nothing(store):
    bank = MemoryBank()
    with pytest.raises(OrderError):
        make_shop(store, bank).order("ana", "cake", 0)
    assert bank.payments == []
```

```bash
pytest -v test_shop.py 2>&1 | grep -oE 'test_[a-z_]+\[.*|[0-9]+ passed'
```

```text
test_an_order_is_paid_and_stored[memory] PASSED            [ 16%]
test_an_order_is_paid_and_stored[sqlite] PASSED            [ 33%]
test_without_payment_nothing_is_stored[memory] PASSED      [ 50%]
test_without_payment_nothing_is_stored[sqlite] PASSED      [ 66%]
test_a_refused_order_costs_nothing[memory] PASSED          [ 83%]
test_a_refused_order_costs_nothing[sqlite] PASSED          [100%]
6 passed
```

Look at the `params` of the fixture. pytest runs each test that uses it **once for every entry** of this list. It hands in the object `request` by itself, and `request.param` is the entry whose turn it is. You see it in the output, in square brackets. So **the same tests run against the fake and against the real SQLite.** This is a *contract test*. Without it, the fake drifts away from reality one day, and your tests are green while the program is broken.

Time and random numbers are also things from outside. That is why `new_id` is handed in. In the test, it counts 1, 2, 3. Do the same with the clock.

### Let a test guard the direction

An agreement that nobody checks holds for about three months. But an import is easy to find. The module `ast` reads Python code without running it:

```python title="test_layers.py"
import ast
import pathlib

ALLOWED = {
    "core": set(),
    "service": {"core"},
    "sqlite_store": {"core"},
    "__main__": {"core", "service", "sqlite_store"},
}


def imports(path, package):
    """Return the modules of the package that a file imports."""
    for node in ast.walk(ast.parse(path.read_text())):
        names = []
        if isinstance(node, ast.Import):                      # import cafe.core
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            start = [package] if node.level else []           # the dot in "from . import core"
            base = ".".join(start + ([node.module] if node.module else []))
            if base == package:                               # from cafe import core
                names = [f"{base}.{alias.name}" for alias in node.names]
            else:                                             # from cafe.core import Order
                names = [base]
        yield from (name.split(".")[1] for name in names if name.startswith(package + "."))


def test_nobody_imports_in_the_wrong_direction():
    wrong = [
        f"{path.stem} must not import {name}"
        for path in pathlib.Path("cafe").glob("*.py")
        for name in imports(path, "cafe")
        if name not in ALLOWED[path.stem]
    ]
    assert wrong == []
```

Does the guard really bark? We break the rule on purpose. The `sed` puts one line into `cafe/core.py`, an import in the wrong direction, and at the end, the second `sed` takes it out again:

```bash
pytest -q test_layers.py 2>&1 | tail -1 | cut -d' ' -f1-2
sed -i '1a from cafe import sqlite_store' cafe/core.py
pytest -q test_layers.py 2>&1 | grep '^E  ' | head -1
sed -i 2d cafe/core.py
pytest -q test_layers.py 2>&1 | tail -1 | cut -d' ' -f1-2
```

```text
1 passed
E       AssertionError: assert ['core must n...sqlite_store'] == []
1 passed
```

(pytest has shortened the long message. It says "core must not import sqlite_store".) A guard of your own must know all the ways of writing something: `import cafe.core`, `from cafe import core`, `from cafe.core import Order`, and the short form with a dot. If you forget one, it sleeps exactly there.

For larger projects, there is the package `import-linter`, which does the same with a configuration file.

### Errors change their language at the border

`sqlite3.IntegrityError` says nothing to the service, and must not. Otherwise the service knows that there is SQLite behind it. So the adapter translates:

```python
def save(self, order):
    try:
        ...
    except sqlite3.IntegrityError as error:
        raise AlreadyExists(order.id) from error
```

`AlreadyExists` belongs to the core. And the entrance translates once more: the web page makes a 409 out of it, the command an exit code. So each error is expressed in the language of whoever reads it. `from error` keeps the original [for the log](/programming/python/10-errors/).

### Directories: by topic, not by kind

```text
by kind                    by topic
models/                    orders/
  order.py                   core.py
  invoice.py                 service.py
services/                    store.py
  order.py                 invoices/
  invoice.py                 core.py
stores/                      service.py
  order.py                   store.py
  invoice.py               main.py
```

On the left, each change to orders touches three directories. On the right, one. And on the right, you see at first glance what the program is **about**.

Between the topics, the same rule applies: `invoices` may use `orders.service`, but never read the table of `orders` directly. This is a **modular monolith**: one program, one deployment, but clean rooms with doors.

### One program or many services?

| | One program, clean rooms | Many small services |
| --- | --- | --- |
| Call | function, nanoseconds, never lost | network, milliseconds, can fail |
| Change across two parts | one commit | two deployments, in the right order |
| Both or nothing | a transaction | complicated, see [Living with failure](/programming/python/41-failure/) |
| Scaling | everything together | each part by itself |
| Pays off when | nearly always at the beginning | several teams want to deliver independently |

If you have not managed to separate the rooms **in** one program, you will not manage it with a network in between either. Then you get a "distributed monolith": all the disadvantages of both.

### When all this is too much

A script with 80 lines needs no `Protocol`. Layers cost: more files, more jumping back and forth. Some rules of thumb:

- **An interface needs a reason:** a second implementation. The fake in the test counts as one.
- **Better twice the same than one wrong abstraction.** Only when something has appeared for the third time do you see what they really have in common.
- **Do not build for guesses.** "Perhaps we will need another database one day" is not a reason. "I want to test it without a database" is one.
- **Put the seams where things change:** payment, sending, foreign APIs, storage.

### Decisions, written down

In two years, somebody will ask: "Why on earth SQLite?" Whoever knew has left. So write an **ADR** (*architecture decision record*), one page, next to the code in Git:

```text title="docs/decisions/0007-sqlite-per-branch.md"
# 7. Each branch has its own SQLite file

Status: accepted. Replaces 3.

## Situation
The line to the airport fails about twice a month.
Orders must go on during this time.
Per branch: at most 5 orders per second.

## Decision
Each branch stores orders in a local SQLite file, and sends them
to the centre every minute.

## What we also considered
- One PostgreSQL for all: simple, but the airport stands still without a line.
- PostgreSQL per branch: works, but nobody on site can look after it.

## Consequences
+ The branches work without a line.
- Reports for all branches are up to one minute old.
- We need a rule for orders that arrive twice.
```

The most valuable part is "What we also considered". It prevents the same discussion from being held every six months. An ADR is never changed afterwards. If you decide differently, you write a new one, which replaces it.

```fact
Programs look like the companies that write them.
In 1968, Melvin Conway wrote that organisations build systems that are copies of their own lines of communication. Four teams that build a compiler will build a compiler in four stages. Today this is called Conway's law, and some companies use it the other way round: first they draw the system that they want, and then they form the teams to match.
```

## Worked example

**Problem:** Sam's 2,300 lines, and the new bank. A complete rewrite? No: while it goes on, nobody can change anything, and at the end the small rules are missing that nobody remembers. In small steps:

**1. A net first.** Tests from the outside, which record how the program behaves **today**, mistakes included. These are called *characterisation tests*. Ten typical orders in, total and stored row out.

**2. Find the seam.** `grep -n 'oldbank' shop.py` gives 71 places. But only three different things are done there: pay, refund, ask for the state.

**3. Build the socket, still with the old bank.**

```python norun
class Bank(Protocol):
    def pay(self, order_id: str, cents: int) -> None: ...
    def refund(self, order_id: str) -> None: ...
    def state(self, order_id: str) -> str: ...
```

`OldBank` implements it, by moving the existing lines there. The 71 places are changed one after the other, in small commits. After each one, the tests run. The program can be delivered at any time.

**4. Now the new bank:** one class, one afternoon. The contract tests run against both, in their test environments.

**5. Change over carefully.** A setting decides which bank is used for **new** payments. Each order remembers its bank. Otherwise, a refund next week would ask the new bank for a payment that it does not know. First the market branch, for one week. If something is wrong: change the setting back, no new version needed.

**6. Remove the old one,** including the setting. This step is forgotten most often.

It took nine days instead of three weeks. And the next change of the bank will take one.

## Demo lab

Files are in
[`labs/programming/python/40-larger-programs`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/40-larger-programs).

`start/shop.py` is a working program, everything in one function: a voucher shop. Read it, and cut it into the package `~/python/vouchers/`:

1. `core.py`: a frozen data class `Voucher(code, guest, cents, valid_until)`, the exception `VoucherError`, and two pure functions. `make_voucher(code, guest, cents, today)` checks (500 to 20,000 cents, a guest that is not empty), and makes it valid for 365 days. `redeem(voucher, cents, today)` returns a **new** voucher with the rest. It raises a `VoucherError` if the voucher has expired (it is still valid on the last day), if `cents` is not positive, or if the rest is not enough.
2. `service.py`: the class `VoucherShop(store, messenger, new_code, today)`, with `sell(guest, cents)` and `redeem(code, cents)`. Both return the voucher. `new_code` and `today` are functions. An unknown code is a `VoucherError`. The guest is told about a sale with `messenger.tell(guest, text)`, and the text contains the code. If telling fails, the voucher must be stored all the same, and `sell` returns it.
3. `sqlite_store.py`: `SqliteStore(path)` with `save(voucher)` (new or changed) and `load(code)`, which returns the voucher or `None`.
4. `core.py` imports nothing from the package, and none of `sqlite3`, `smtplib`, `random`, `secrets`. Nor does it ask for today's date itself. `service.py` imports only `core`.
5. `__main__.py`, not checked: the *composition root*. It puts the parts together, so that `python3 -m vouchers sell ana 5000` and `python3 -m vouchers redeem CODE 1200` work.
6. `python3 check.py ~/python/vouchers`. Expected: `9 of 9 correct`.

`valid_until` and `today` are `datetime.date`.

<details>
<summary>Solution</summary>

```python title="vouchers/core.py" norun
"""The rules for vouchers. This file knows no database and no clock."""

from dataclasses import dataclass, replace
from datetime import date, timedelta

VALID_FOR = timedelta(days=365)


class VoucherError(Exception):
    """This is not possible. The text is meant for the guest."""


@dataclass(frozen=True)
class Voucher:
    code: str
    guest: str
    cents: int
    valid_until: date


def make_voucher(code, guest, cents, today):
    if not guest:
        raise VoucherError("the name of the guest is missing")
    if not 500 <= cents <= 20_000:
        raise VoucherError("a voucher has between 5 and 200 euros")
    return Voucher(code, guest, cents, today + VALID_FOR)


def redeem(voucher, cents, today):
    if today > voucher.valid_until:
        raise VoucherError(f"the voucher expired on {voucher.valid_until}")
    if cents <= 0:
        raise VoucherError("the amount must be positive")
    if cents > voucher.cents:
        raise VoucherError(f"only {voucher.cents / 100:.2f} is left")
    return replace(voucher, cents=voucher.cents - cents)
```

```python title="vouchers/service.py" norun
"""What one can do with vouchers."""

import logging
from collections.abc import Callable
from datetime import date
from typing import Protocol

from vouchers import core

log = logging.getLogger(__name__)


class Store(Protocol):
    def save(self, voucher: core.Voucher) -> None: ...
    def load(self, code: str) -> core.Voucher | None: ...


class Messenger(Protocol):
    def tell(self, guest: str, text: str) -> None: ...


class VoucherShop:
    def __init__(self, store: Store, messenger: Messenger, new_code: Callable[[], str], today: Callable[[], date]):
        self.store = store
        self.messenger = messenger
        self.new_code = new_code
        self.today = today

    def sell(self, guest, cents):
        voucher = core.make_voucher(self.new_code(), guest, cents, self.today())
        self.store.save(voucher)
        try:
            self.messenger.tell(guest, f"Your voucher: {voucher.code}")
        except Exception:
            log.exception("could not tell %s about voucher", guest)
        return voucher

    def redeem(self, code, cents):
        voucher = self.store.load(code)
        if voucher is None:
            raise core.VoucherError("there is no such voucher")
        rest = core.redeem(voucher, cents, self.today())
        self.store.save(rest)
        return rest
```

```python title="vouchers/sqlite_store.py" norun
"""Vouchers in SQLite."""

import sqlite3
from datetime import date

from vouchers.core import Voucher


class SqliteStore:
    def __init__(self, path):
        self.connection = sqlite3.connect(path)
        with self.connection:
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS vouchers "
                "(code TEXT PRIMARY KEY, guest TEXT NOT NULL, cents INTEGER NOT NULL, valid_until TEXT NOT NULL)"
            )

    def save(self, voucher):
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO vouchers VALUES (?, ?, ?, ?)",
                (voucher.code, voucher.guest, voucher.cents, voucher.valid_until.isoformat()),
            )

    def load(self, code):
        row = self.connection.execute(
            "SELECT code, guest, cents, valid_until FROM vouchers WHERE code = ?", (code,)
        ).fetchone()
        return Voucher(*row[:3], date.fromisoformat(row[3])) if row else None
```

```python title="vouchers/__main__.py" norun
"""Put the parts together, and start."""

import secrets
import sys
from datetime import date

from vouchers.core import VoucherError
from vouchers.service import VoucherShop
from vouchers.sqlite_store import SqliteStore


class Printer:
    def tell(self, guest, text):
        print(f"to {guest}: {text}")


def main():
    shop = VoucherShop(SqliteStore("vouchers.db"), Printer(), lambda: secrets.token_hex(4), date.today)
    try:
        match sys.argv[1:]:
            case ["sell", guest, cents]:
                shop.sell(guest, int(cents))
            case ["redeem", code, cents]:
                print("left:", shop.redeem(code, int(cents)).cents)
            case _:
                sys.exit("usage: vouchers sell GUEST CENTS | redeem CODE CENTS")
    except VoucherError as error:
        sys.exit(f"sorry, {error}")


main()
```

An empty `vouchers/__init__.py` makes a package of it.

One weakness remains, and you should see it: two tills that redeem the **same** voucher at the same time both read 50 euros. `load` and `save` would have to lie in one transaction. For this, the store gets a method that does both, for example `change(code, function)`. The rule still stays in the core.

</details>

## Exercises

**Recall**

1. Which way do the dependencies point, and why this way round?
2. What is the difference between a fake and a mock?
3. What belongs in the *composition root*?

**Apply**

4. In `mixed.py`, find all effects (things from outside), and all decisions.
5. Write a `FileStore` for the café, which stores prices and orders in one JSON file. Let the contract tests run against it as well. What do you have to change in `service.py`?
6. Write an ADR about a real decision in one of your projects. At most one page.

**Troubleshoot**

7. The tests need 14 minutes. 90 percent of them start a database. What do you do first?
8. A test with a fake is green, but in production, the same order fails with `UNIQUE constraint failed`. What was missing?
9. `ImportError: cannot import name ... (most likely due to a circular import)` between `orders` and `invoices`. What does this tell you about the design?

**Design**

10. A colleague wants to give each of the 40 classes an interface, "to keep it clean". What do you say?
11. Where does the rule "each guest may only have one open order" belong: core, service, or database?
12. Your start-up has two developers. The new one suggests twelve microservices. Argue.

<details>
<summary>Solutions</summary>

1. Towards the core. The rules live longest, and must not be touched because of technology.
2. A fake really works, only more simply (in memory). A mock only records calls, and answers what one has told it to. With fakes, you test results, with mocks the way.
3. Creating all adapters, reading the settings, putting everything together, starting. No rules.
4. Effects: connect, read the price, store the order, send the mail. Decisions: total, discount, text of the mail.
5. Nothing. This is the test of whether the seam is in the right place.
6. Your own result. Check: is there at least one alternative with its reason in it?
7. Look at which of them only test rules. Move these rules into pure functions, and test them there. A few with the database remain.
8. A contract test that also runs against the real store. The fake allowed the same number twice.
9. Both know each other, so in truth they are one part, or something in common is hidden in both. Move the common thing into a third one, or let only one direction exist.
10. An interface needs a second implementation or a border to the outside. Forty interfaces with one implementation each are forty files that one has to open additionally.
11. The rule is decided in the core. But only the database can guarantee it when two requests come at the same time, with a `UNIQUE` index. So in both, and the adapter translates the error.
12. Two people do not need independent deliveries. They would pay for network errors, twelve pipelines and distributed transactions, and get nothing for it. One program with clean rooms, and cut out a service when there is a measured reason.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken/`, the package `loyalty` for the stamp cards: ten coffees, and the eleventh is free.

```bash norun
cd broken
python3 -m unittest -v
```

The tests are written with `unittest`, the older tool of the standard library, which you will meet in many programs. Each test is a method whose name begins with `test_`, in a class that inherits from `unittest.TestCase`. Instead of `assert x`, there are methods such as `self.assertTrue(x)`, `self.assertFalse(x)` and `self.assertEqual(a, b)`. pytest can run these files, too.

**What Lena reports:** "The tests write into the real file of the harbour branch! After each run of the tests, Ana has one more stamp. And at the second run, they are red."

Look at `loyalty/core.py`:

```python title="loyalty/core.py" norun
from loyalty.store import STORE


def stamp(guest):
    """Add a stamp, and return whether this coffee is free."""
    count = STORE.load().get(guest, 0) + 1
    free = count > 10
    STORE.save(guest, 0 if free else count)
    return free
```

Change it so that the rule can be tested without a file, and that `python3 -m loyalty ana` still works. Both tests in `test_loyalty.py` should be green as often as you like, and `stamps.json` must remain unchanged by them. You may adapt the tests.

<details>
<summary>Solution</summary>

The core imports the store, so the arrow points in the wrong direction. And `STORE` is created when it is **imported**, with a fixed path. There is no place where a test could put something else in.

```python title="loyalty/core.py" norun
def stamp(count):
    """Return the new number of stamps, and whether this coffee is free."""
    return (0, True) if count >= 10 else (count + 1, False)
```

```python title="loyalty/service.py" norun
from loyalty.core import stamp


def drink(guest, store):
    count, free = stamp(store.load().get(guest, 0))
    store.save(guest, count)
    return free
```

`__main__.py` creates the store, and hands it over: `drink(sys.argv[1], Store("stamps.json"))`. In `store.py`, the line `STORE = ...` disappears. The tests check `stamp(9)` and `stamp(10)` with bare numbers, and `drink` with a store in a temporary directory.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What belongs in the core?
+ Rules and decisions that work without a database and network
- The connection to the database
- The routes of the web service
! The core can be tested with plain values.

? In which direction may imports go?
- From the core to the adapters
+ From the adapters to the core
- In both, as long as there is no error
! The rules live longer than the technology.

? What is a `Protocol` good for here?
- It makes calls faster
- It stores data
+ It describes what a part needs, without saying who does it
! This is the shape of the socket.

? Why do the contract tests run against the fake and against SQLite?
+ So that the fake does not drift away from reality
- So that more tests are counted
- Because SQLite is too slow
! Otherwise tests are green, and the program is broken.

? Where are the parts put together?
- In each class for itself
+ In one place, at the start of the program
- In the core
! It is called the composition root.

? Two functions contain five similar lines. What do you do?
- Always make one out of them at once
+ Wait whether they really mean the same, and change for the same reasons
- Leave them forever
! A wrong abstraction costs more than a repetition.

? What does the adapter do with a `sqlite3.IntegrityError`?
- Pass it on unchanged to the web page
- Swallow it
+ Translate it into an error of the core, with `from error`
! So the service does not know which database is behind it.

? What is the most valuable part of an ADR?
- The date
+ The alternatives, and why they were not chosen
- The names of those present
! It saves the same discussion from being held again.

? When do several services instead of one program pay off?
- As soon as there are more than 1,000 lines
- Always, since they are more modern
+ When several teams want to deliver independently of each other
! Before that, one pays for the network, and gets little.

? A test needs a fixed date. How do you design the function?
+ It gets the date as an argument
- It calls `date.today()`, and the test runs only on this day
- It reads it from a global variable
! Time comes from outside, like a database.
```

## Common mistakes

- **Layers that only pass on.** Five functions in a row that call each other with the same arguments. Remove four.
- **A file `utils.py`.** It grows into a drawer for everything. Give the things a name that says what they are about.
- **Objects of the framework in the core,** for example `Request` or a model of the ORM. Then the core cannot be tested without the framework.
- **Connecting on import.** A line `db = connect()` at the top of a module runs in each test, and in each tool that only wants to read the file.
- **A rewrite "from scratch".** Rather replace piece by piece. This is called the *strangler* pattern, after a plant that slowly grows around an old tree.

## In production

- **Draw the picture** with boxes and arrows, and put it into the README. If it does not fit on one page, the cut is not right yet.
- **Settings are read in one place** at the start, checked, and handed on as an object. If something is missing, the program does not start at all. This is better than an error at three in the morning.
- **Switches** (*feature flags*) allow you to turn new things on for a few guests. Each one needs a date on which it is removed.
- **Owners:** in GitHub, the file `CODEOWNERS` says who must agree when a directory changes.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/10-interfaces/) | Interfaces are fulfilled without naming them, as with `Protocol`. They are defined where they are **used**. `internal/` and a ban on circular imports are enforced by the compiler |
| [Rust](/programming/rust/26-interface-design/) | Traits as sockets. With several crates in a workspace, a wrong direction does not compile |
| [Java](/programming/deploying/05-java-applications/) | Spring puts the parts together itself (*dependency injection container*). Comfortable, but one sees less of who gets what |
| [TypeScript](/programming/deploying/09-nodejs-basics/) | Interfaces by shape, too. Tools such as `dependency-cruiser` guard the directions |

## Oral questions

1. *How would you build a service so that the database can be exchanged?* Strong answer: core, socket, adapter, contract tests, and whether one needs it at all. ([The layers](#the-layers-with-code))
2. *What is dependency injection, without a framework?* Strong answer: hand over instead of fetching, one place that puts together, fakes. ([A plug](#a-plug-what-i-need-not-who-does-it))
3. *You inherit 20,000 lines without tests. Your first month?* Strong answer: characterisation tests, seams, small steps, always deliverable. ([Worked example](#worked-example))
4. *Monolith or microservices?* Strong answer: cost of the network, teams, clean rooms first, measured reasons. ([One program or many services?](#one-program-or-many-services))
5. *How do you prevent an architecture from rotting?* Strong answer: tests for imports, ADRs, owners, reviews, deleting. ([Let a test guard the direction](#let-a-test-guard-the-direction))

## Cheat sheet

| Situation | What to do |
| --- | --- |
| Hard to test | Take the decision out into a pure function |
| Needs something from outside | Hand it over as an argument |
| Two implementations | A `Protocol` in the place that uses it |
| Time, chance, numbers | Hand over functions: `today`, `new_id` |
| Fake in tests | Same tests also against the real one |
| Direction of imports | A test with `ast`, or `import-linter` |
| Error at the border | `raise OwnError(...) from error` |
| "Why was it done like this?" | An ADR in `docs/decisions/` |
| Large rebuild | Net of tests, seam, small steps, switch, clean up |

## Primary sources

- [Architecture Patterns with Python](https://www.cosmicpython.com/book/preface.html), a whole book, free to read online
- [Boundaries, a talk by Gary Bernhardt](https://www.destroyallsoftware.com/talks/boundaries) about core and shell
- [Documenting architecture decisions, Michael Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
- [Python: `Protocol`](https://typing.python.org/en/latest/spec/protocol.html)

```next
The program now has rooms, doors and plugs. A new bank is one file and one line.
But a plug does not help if there is no electricity. On Saturday, the bank does not answer at all. Not "no", just nothing. All tills wait, the queue grows out to the street, and the kitchen has nothing to do. How does one build something that keeps running when parts of it fail?
/programming/python/41-failure/ | Living with failure
```
