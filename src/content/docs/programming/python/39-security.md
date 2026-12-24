---
title: Security
description: Think like the uninvited guest. Input that becomes code, passwords and tokens done right, requests to the wrong place, and packages that you should not trust.
sidebar:
  label: Security
  order: 39
---

*Tested with Python 3.14.6, Ruff and pip-audit 2.10 on Linux. Time: about 100 minutes with the lab.*

:::caution[Only at home]
All attacks on this page run against your own small programs. Trying them on systems of other people is a crime in most countries, even "only to have a look". Practise on your own computer, or in places that are made for it.
:::

```story
Lena has bought an expensive lock for the back door of the café. Steel, three bolts, a certificate.
On Sunday, someone stands in the café at eight in the morning, drinking coffee. Nothing is broken. Mira is speechless.
"The door was open," says the stranger. "Not the back one. The window of the toilet." They work for the insurance company, and were invited to look for exactly this. "People always tell me how strong their door is. I always ask how many openings the house has."
Sam goes pale, and thinks of the order service.
```

```guess
? What do most successful attacks on web services make use of?
- Broken encryption
- Unknown holes in the kernel
+ Simple mistakes: input that is trusted, checks that are missing, old packages
! Nobody breaks a mathematical lock if a window is open. That is good news: you can close these windows yourself, with knowledge that fits on this page.
```

## The basics first

### Where does this value come from?

This is the only question that you have to ask again and again. Draw a line around your program. Everything that comes from outside is a **claim**, until you have checked it:

```cards
phone | From the user | Forms, addresses, headers, file names, cookies. Also hidden fields: anyone can change them
cloud | From other services | Answers of an API, messages from a queue
file | From files | Uploads, archives, CSV from the tax office
box | From strangers | Packages from PyPI. Their code runs with your rights
```

### Data becomes code

Most holes have the same shape: a text from outside is put into a **language**, and there, it means something. You have already met two of them: in the [shell](/programming/python/23-other-programs/#why-no-shell), and in [SQL](/programming/python/27-databases/#sql-injection). This one is the most direct:

```python title="calculator.py"
def discount(formula, price):
    return eval(formula, {"price": price})


print(discount("price * 0.9", 420))
print(discount("__import__('os').popen('id -un').read()", 420))
```

```text title="Example run"
378.0
mira

```

The first line is what Sam had in mind: branches may type in their own formula. The second line has started a program on the server, and here, it prints the name of the user under which it runs. The dictionary `{"price": price}` contains the names that the formula may use. It looks like a protection, but it is none: the built-in functions such as `__import__` are always there in addition. `eval` runs **every** Python expression. No filter helps against this in the long run, since people have been finding ways around such filters for thirty years.

The protection is the same each time: **do not build a sentence in which foreign text may play along.**

| Language | Dangerous | Right |
| --- | --- | --- |
| Shell | `f"ls {name}"` with `shell=True` | a list: `["ls", "--", name]` |
| SQL | `f"... name = '{name}'"` | a parameter: `%s`, `?` |
| Python | `eval`, `exec` | A small rule of your own: `{"percent": 10}` |
| HTML | `f"<p>{name}</p>"` | A template that escapes by itself |
| Python objects | `pickle.loads(data)` | `json.loads`, then check |
| YAML | `yaml.load` with an unsafe loader | `yaml.safe_load` |

```scene
title Three gates
o bad 0,0.7 "foreign text" "'; DROP TABLE"
c shield 35,0.7 "check" "type, length, form"
p gear 68,0.7 "your program" "decides"
d db 100,0.7 "SQL, shell, HTML" "other languages"
step Something comes from outside. It is only a claim. | | hi o
step First gate: does it have the right form? A table is a number from 1 to 40. Everything else is refused. | o>c "table=99" red | hi c
step Second gate: is this person allowed to do it? Being logged in is not enough. | c>p "table=4" blue | hi p
step Third gate: hand it over as data, never as part of a sentence. | p>d "parameter" green | hi d
```

:::tip[First visit?]
Take the table above with you, plus three habits: check input at the edge, never put it into a sentence of another language, and keep your packages up to date. This is already more than many have. Come back for passwords, tokens and foreign addresses when you need them.
:::

## Why this matters

In December 2021, a hole was found in Log4j, a library for logging in Java. If a certain text was *written into the log*, foreign code was loaded and run. A text in a chat, or in the name of a phone, was enough. For weeks, teams all over the world were looking for the answer to one question: *do we use this anywhere?* Whoever had a list of their packages knew it in minutes. Whoever had none was searching until January.

Both parts belong to this page: data that becomes code, and knowing what you are running.

## Objectives

After this page you can:

- find the places in a program at which foreign data comes in, and check them
- explain why `pickle` and `eval` cannot be made safe
- store passwords, and issue tokens that nobody can forge
- distinguish "who are you?" from "are you allowed to?"
- prevent your service from being sent to the wrong addresses
- check your own code and foreign packages automatically

## Prerequisites

- [Files and paths](/programming/python/09-files-and-paths/), [Other programs](/programming/python/23-other-programs/), [Databases](/programming/python/27-databases/)
- [Web services](/programming/python/36-web-services/), [Containers](/programming/python/38-containers/)
- The overview [Security](/security/) of this site, with the OWASP Top 10

## Mental model

```mermaid
flowchart LR
  A["outside<br/>claims"] -->|"form"| B["checked values"]
  B -->|"permission"| C["decision"]
  C -->|"as data"| D["SQL, shell, HTML"]
  C --> E["log: who, what, when"]
```

And because each gate fails at some point, there are several in a row. This is called **defence in depth**: the program checks, the database user may only do little, the container has no root, the network lets only a few through. An attacker must overcome all of them. You only need **one** that holds.

## In depth

### Why `pickle` cannot be made safe

```python title="pickle_trap.py"
import pickle


class Present:
    def __reduce__(self):
        import os
        return os.system, ("echo '!!! I am running on your server'",)


package = pickle.dumps(Present())
print(len(package), "bytes arrive over the network")
order = pickle.loads(package)
print("result:", order)
```

```text
76 bytes arrive over the network
!!! I am running on your server
result: 0
```

A pickle is not data, but a small **program** for building objects. `__reduce__` says: "to restore me, call this function with these arguments." The class `Present` need not even exist at the receiver.

So: `pickle` only for data that nobody else could write to. It also hides in other places: `shelve`, `joblib`, caches with pickled objects in Redis, and many files with models for machine learning (`.pkl`, `.pt`). A model from the internet is a program from the internet. For models, there is `safetensors`.

### Check at the edge

Patterns and `fullmatch` are explained in [Regular expressions](/programming/python/56-regular-expressions/).

**Allow, do not forbid.** A list of what is allowed can be complete. A list of what is forbidden never is.

```python title="edge.py"
import re

BRANCHES = {"station", "harbour", "market", "airport"}
NAME = re.compile(r"[a-z][a-z0-9-]{0,30}")


def clean(branch, name, amount):
    if branch not in BRANCHES:
        raise ValueError("unknown branch")
    if not NAME.fullmatch(name):
        raise ValueError("a name has 1 to 31 characters: a-z, 0-9 and -")
    amount = int(amount)
    if not 1 <= amount <= 20:
        raise ValueError("amount must be 1 to 20")
    return branch, name, amount


for attempt in [("harbour", "oat-milk", "3"), ("harbour", "oat; rm -r /", "3"), ("harbour", "tea\n", "3"), ("bank", "tea", "3"), ("market", "tea", "-5")]:
    try:
        print("ok     ", clean(*attempt))
    except ValueError as error:
        print("refused", attempt, error)
```

```text
ok      ('harbour', 'oat-milk', 3)
refused ('harbour', 'oat; rm -r /', '3') a name has 1 to 31 characters: a-z, 0-9 and -
refused ('harbour', 'tea\n', '3') a name has 1 to 31 characters: a-z, 0-9 and -
refused ('bank', 'tea', '3') unknown branch
refused ('market', 'tea', '-5') amount must be 1 to 20
```

- **`fullmatch`** instead of `match`. `match` only looks at the beginning. And `$` in a pattern allows a line break at the end, so the third attempt would have slipped through with `re.match(r"^[a-z]+$", ...)`.
The pattern `[a-z][a-z0-9-]{0,30}` reads: one small letter, then up to 30 more small letters, digits or minus signs. `re.compile` prepares it once.

- **Negative amounts** are a classic. Minus five cakes put money into the account.
- **`int` protects itself.** Reading a number with a million digits would take very long, since the time grows with the square of the length. So Python refuses more than 4,300 digits, with a `ValueError`. Do not switch this limit off for foreign data.
- **Signs that look alike.** There are characters that turn into others when a program tidies up a text, for example a wide `＜` into a normal `<` with `unicodedata.normalize("NFKC", text)`. So tidy up **first**, then check, and use exactly the checked text. A Cyrillic `а` and a Latin `a`, on the other hand, always stay different, and look the same to everybody. For names of accounts, allow only a fixed set of characters, as here.
- **Lengths** belong to it. A name with 50 megabytes is an attack on your memory.

In a web service, [Pydantic](/programming/python/36-web-services/#input-path-query-header-body) does this work.

### File names from strangers

```python title="upload.py"
import pathlib
import secrets

FOLDER = pathlib.Path("receipts").resolve()
FOLDER.mkdir(exist_ok=True)


def careless(name):
    return (FOLDER / name).resolve()


def careful(name):
    target = (FOLDER / name).resolve()
    if not target.is_relative_to(FOLDER) or target == FOLDER:
        raise ValueError("outside of the folder")
    return target


for name in ("may.pdf", "../orders.db", "/etc/passwd"):
    print("careless:", careless(name))
    try:
        print("careful: ", careful(name))
    except ValueError as error:
        print("careful: ", error)
print("best:     ", secrets.token_hex(8) + ".pdf")
```

```text
careless: /home/mira/python/receipts/may.pdf
careful:  /home/mira/python/receipts/may.pdf
careless: /home/mira/python/orders.db
careful:  outside of the folder
careless: /etc/passwd
careful:  outside of the folder
best:      1e78a0609db3dc87.pdf
```

The best way is the last line: **make up the name yourself**, and store the foreign one in the database, only for displaying it. Then the question does not even arise. And put uploads into a directory from which nothing is run.

The same goes for archives. In a ZIP or TAR file, there may be names such as `../../.ssh/authorized_keys`. Python's `zipfile` removes `..`, and `tarfile` has refused such things by default since version 3.14, with the filter `data`. Both do **not** protect you from the *bomb*:

```python title="bomb.py"
import io
import zipfile

memory = io.BytesIO()
with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as archive:
    archive.writestr("menu.txt", bytes(50_000_000))
print("size of the upload:", len(memory.getvalue()), "bytes")
with zipfile.ZipFile(memory) as archive:
    print("after unpacking:   ", sum(entry.file_size for entry in archive.infolist()), "bytes")
```

```text
size of the upload: 48718 bytes
after unpacking:    50000000 bytes
```

- `io.BytesIO()` is a file that lies only in memory. It has the same methods as a real one.
- `ZipFile(memory, "w", ZIP_DEFLATED)` writes an archive, and really compresses it. `writestr(name, content)` puts a file into it. 50 million zeros are easy to press together.
- `infolist()` is the table of contents: one entry per file, with `filename` and `file_size`, the size that the archive **claims**.
- `extractall(folder)` unpacks everything.

A thousand times larger. Add up `file_size` before unpacking, and refuse what is too large. Python's `zipfile` never delivers more than this number says, so for ZIP, this is enough. Other formats, such as a file that was packed with `gzip`, make no claim at all. There, read in pieces, and count along:

```python title="count_along.py"
import gzip
import io


def unpack(packed, limit):
    """Return the content of a gzip file, or raise ValueError if it is larger than limit."""
    parts, total = [], 0
    with gzip.open(io.BytesIO(packed)) as source:
        while piece := source.read(65_536):
            total += len(piece)
            if total > limit:
                raise ValueError(f"more than {limit} bytes")
            parts.append(piece)
    return b"".join(parts)


print(len(unpack(gzip.compress(b"menu " * 1000), limit=1_000_000)), "bytes")
try:
    unpack(gzip.compress(bytes(50_000_000)), limit=1_000_000)
except ValueError as error:
    print("refused:", error)
```

```text
5000 bytes
refused: more than 1000000 bytes
```

### Passwords

Never store passwords. Store something with which you can **check** them: a *hash*, a fingerprint from which one cannot calculate back. But not just any:

```python title="speed.py"
import hashlib
import time


def quick():
    return hashlib.sha256(b"summer2026").digest()


def slow():
    return hashlib.scrypt(b"summer2026", salt=b"0123456789abcdef", n=2**17, r=8, p=1, maxmem=2**28)


for function in (quick, slow):
    start = time.perf_counter()
    for _ in range(3):
        function()
    seconds = (time.perf_counter() - start) / 3
    print(f"{function.__name__:<6}{1 / seconds:>10,.0f} attempts per second")
```

```text title="Example run"
quick    314,762 attempts per second
slow           3 attempts per second
```

SHA-256 is an excellent function, and wrong here, **because** it is so fast. If someone steals your table, they try out whole dictionaries, with graphics cards billions of times per second. `scrypt` is deliberately slow, and needs 128 megabytes for each attempt. You set this yourself: `n` is the cost, and must be a power of 2. Twice the `n` means twice the time and twice the memory. `r` is the size of a block, and `p` the number of rounds, and both usually stay at 8 and 1. The memory is 128 × `n` × `r` bytes, here 134 million. `maxmem` is a safety limit that must be larger than that, or you get a `ValueError`. You do not notice the third of a second when logging in. For the thief, seconds turn into years.

```python title="passwords.py"
import hashlib
import hmac
import secrets

COST = {"n": 2**17, "r": 8, "p": 1, "maxmem": 2**28}


def hash_password(password):
    salt = secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.scrypt(password.encode(), salt=salt, **COST).hex()


def check_password(password, stored):
    salt, _, wanted = stored.partition(":")
    got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **COST)
    return hmac.compare_digest(got, bytes.fromhex(wanted))


first, second = hash_password("beans"), hash_password("beans")
print(first[:40], "...")
print(second[:40], "...")
print(check_password("beans", first), check_password("Beans", first))
```

```text title="Example run"
d85f81bafb269fea24710b12127f46cb:d0e8c96 ...
7f031b23f95be67cfe1082b14007ffc2:a350db4 ...
True False
```

- **The salt** is a random addition, different for each user. So two equal passwords look different, and nobody can calculate a table in advance. It is not secret.
- **`secrets`**, not `random`. The numbers of `random` look random, but can be calculated: whoever has seen enough of them knows all the following ones. For everything that nobody may guess: `secrets.token_urlsafe(32)`.
- **`compare_digest`** always takes the same time. A normal `==` stops at the first different character. From the tiny differences in time, one can guess a secret character by character.

In older tables, you will find texts such as `$2b$12$...`. This is **bcrypt**, a third method of this kind: `2b` is the version, `12` the cost (2¹² rounds), and after it come salt and hash in one piece.

In a real project, use the package `argon2-cffi`. It does the same with the newer method Argon2, and remembers the settings in the text. Better still: **do not keep any passwords**. Leave the login to a service that does nothing else, with OpenID Connect.

### Tokens that nobody can forge

After the login, the guest gets a piece of paper: "this is Ana, until 18:00". How do you prevent them from writing "this is Mira" on it? With a **signature**: a fingerprint of the text *and* a secret that only the server knows.

```scene
title A paper with a seal
g phone 0,0.8 "Guest" "Ana"
s server 60,0.8 "Server" "knows the secret"
k key 100,0 "secret" "never leaves"
t letter 30,2 "token" "ana + seal"
step After the login, the server writes the paper, and calculates the seal from the text and the secret. | k>s orange | hi s,k
step The guest gets both, and shows them at each request. The server stores nothing. | s>g "ana + seal" green | hi g,t
step The guest changes the name to mira. The seal stays the old one. They cannot make a new one, since they do not know the secret. | g>s "mira + old seal" red | hi g
step The server calculates the seal again, for mira. It does not fit. Refused. | k>s orange ; s>g "401" red | hi s
```

One tool in the next program is new. A signature or JSON contains characters that would have a meaning of their own in an address or a header. **Base64** writes any bytes with 64 harmless characters. `urlsafe` also leaves out `/` and `+`. It works on bytes, therefore the steps `encode()`, `b64encode`, `decode()`. **It is no encryption.** Everybody can turn it back.

```python title="tokens.py"
import base64
import hashlib
import hmac
import json
import time

SECRET = b"at least 32 random bytes, from a vault"


def sign(body):
    return hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()


def make_token(user, seconds=3600):
    data = json.dumps({"user": user, "until": int(time.time()) + seconds})
    body = base64.urlsafe_b64encode(data.encode()).decode()
    return f"{body}.{sign(body)}"


def read_token(token):
    body, _, signature = token.partition(".")
    if not hmac.compare_digest(signature.encode(), sign(body).encode()):
        return None
    data = json.loads(base64.urlsafe_b64decode(body))
    return data["user"] if data["until"] > time.time() else None


token = make_token("ana")
print("real:   ", read_token(token))
print("content:", base64.urlsafe_b64decode(token.split(".")[0]))
forged = base64.urlsafe_b64encode(b'{"user": "mira", "until": 9999999999}').decode()
print("forged: ", read_token(forged + "." + token.split(".")[1]))
print("expired:", read_token(make_token("ana", seconds=-1)))
```

```text title="Example run"
real:    ana
content: b'{"user": "ana", "until": 1798113040}'
forged:  None
expired: None
```

1. **Check the signature first, then read the content.** Never the other way round.
2. The content is **signed, not encrypted**. Everybody can read it. So no secrets in it.
3. Each token needs an **end**. A stolen token without an end is a duplicate key forever.

This is the principle of **JWT** (JSON Web Tokens). In practice, take `pyjwt`, and always write down the allowed methods: `jwt.decode(token, key, algorithms=["HS256"])`. Old libraries believed what was written in the token about the method. There, one could write "none", and was in. You will repair this hole in the break-fix.

**A token from a login server** is signed in another way: with a **pair** of keys. The login server signs with its private key, and everybody can check with the public one, without being able to sign. The method is called `RS256`. `pyjwt` checks the rest as well:

```python title="from_login_server.py"
import time

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

private = rsa.generate_private_key(public_exponent=65537, key_size=2048)  # only the login server has it
public = private.public_key()

claims = {"sub": "ana", "iss": "https://login.example.com", "exp": time.time() + 600}
for_us = jwt.encode(claims | {"aud": "orders"}, private, algorithm="RS256")
for_others = jwt.encode(claims | {"aud": "newsletter"}, private, algorithm="RS256")

for token in (for_us, for_others):
    try:
        found = jwt.decode(token, public, algorithms=["RS256"], audience="orders", issuer="https://login.example.com")
        print("hello", found["sub"])
    except jwt.InvalidTokenError as error:
        print("refused:", error)
```

```text
hello ana
refused: Audience doesn't match
```

- **`audience`**: for whom was this token made? The second one is genuine, but for the newsletter. Without this check, the newsletter service could log in to ours with the tokens of its guests.
- **`issuer`**: who has made it? **`exp`**, the end, is checked by itself.
- **Never allow `RS256` and `HS256` together.** The public key is public. If `HS256` were allowed as well, an attacker could take it as the "secret", and sign a token of their own.

### Session or token?

A signed token has a weakness: **you cannot take it back**. If a phone is stolen, the token on it is valid until its end. There is an older way, and for normal web pages, it is still the better one:

| | Session | Signed token |
| --- | --- | --- |
| What the guest has | A random number without a meaning, `secrets.token_urlsafe(32)` | The statement itself, with a seal |
| What the server has | A row in the database: number, user, end | Only the secret |
| Each request | Looks up the row | Only calculates |
| Log out, block | Delete the row, valid at once | Not possible before the end, except with a list of blocked tokens |
| Good for | People in a browser | Service to service, for a few minutes |

The browser keeps the number in a **cookie**, and sends it along by itself. This cookie needs three words:

```python title="cookie.py"
import secrets

from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

app = FastAPI()
sessions = {}


@app.post("/login")
def login(response: Response):
    number = secrets.token_urlsafe(32)
    sessions[number] = "ana"
    response.set_cookie("session", number, max_age=3600, secure=True, httponly=True, samesite="lax")
    return "welcome"


answer = TestClient(app).post("/login")
print(answer.headers["set-cookie"].partition(";")[2])
```

```text
 HttpOnly; Max-Age=3600; Path=/; SameSite=lax; Secure
```

- **`Secure`**: only over HTTPS. Nobody in the café's Wi-Fi can read it.
- **`HttpOnly`**: scripts on the page cannot read it. So a hole such as XSS, which comes below, does not steal the login at once.
- **`SameSite=lax`**: if a foreign page sends a form to your service, the browser does not send the cookie along. Without this, a foreign page could order in the name of the guest. This attack is called *CSRF*.

### Is this message really from the bank?

A **webhook** is a request in the other direction: the bank calls *your* service, "payment 77 has arrived". Anybody can send such a request to you. So the bank signs it with a secret that you both know. Here is the whole check:

```python title="webhook.py"
import hashlib
import hmac
import json

SECRET = b"shared with the bank"
seen = set()  # in real life: a table with a UNIQUE rule


def seal(stamp, body):
    return hmac.new(SECRET, stamp.encode() + b"." + body, hashlib.sha256).hexdigest()


def receive(body, stamp, signature, now):
    if not hmac.compare_digest(signature.encode(), seal(stamp, body).encode()):
        return "401 wrong seal"
    if abs(now - int(stamp)) > 300:
        return "401 too old"
    event = json.loads(body)
    if event["id"] in seen:
        return "200 already known"
    seen.add(event["id"])
    return f"200 payment {event['id']} stored"


body = b'{"id": 77,  "cents": 420}'
good = seal("1000", body)
print(receive(body, "1000", good, now=1010))
print(receive(body, "1000", good, now=1020))
print(receive(body, "1000", good, now=9000))
print(receive(json.dumps(json.loads(body)).encode(), "1000", good, now=1010))
```

```text
200 payment 77 stored
200 already known
401 too old
401 wrong seal
```

1. **Calculate over the raw bytes**, exactly as they have arrived (in FastAPI: `await request.body()`). The last line shows what happens otherwise: the same JSON, read and written again, has one space less, and the seal no longer fits.
2. **The time stamp is signed as well**, and may be at most five minutes old. Otherwise somebody could record a genuine message, and send it again next year.
3. **Only then read the content.**
4. **Remember the number of the event.** Banks send a message again if they are not sure. In a real service, you store the number in the same transaction as the payment.

### Who are you, and are you allowed to?

Two questions that are constantly mixed up:

- **Authentication:** who are you? Login, token. If it is missing: status **401**.
- **Authorisation:** are *you* allowed to do *this*, with *this thing*? If not: status **403**, or 404, in order not to reveal that it exists.

The most frequent serious hole in web services is a missing second question:

```python
def receipt(number, user):
    return database[number]                       # logged in, but is it theirs?


def receipt(number, user):
    found = database.get(number)
    if found is None or found["guest"] != user:
        raise LookupError("not found")
    return found
```

If I can see my receipt at `/receipts/1041`, I try `/receipts/1040`. No tool finds this, since the program does exactly what is written there. Only a **test** helps: *Ana must not see Ben's receipt*. Write one for each kind of thing.

### Your service as a messenger: SSRF

"Give me the address of your logo, and we will fetch it." This sounds harmless. But **your server** fetches it, from inside, behind the firewall:

- `http://127.0.0.1:8001/admin`: the administration that is "only reachable internally"
- `http://169.254.169.254/...`: in the cloud, this address answers with the **access keys of the machine**

This is called *server-side request forgery*. The check must look at the **IP address**, not at the name, since anyone can register a name that points to `127.0.0.1`:

```python title="messenger.py"
import ipaddress
import socket
from urllib.parse import urlsplit


def resolve(host):
    return {entry[4][0] for entry in socket.getaddrinfo(host, None)}


def is_allowed(url, resolve=resolve):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        return False
    try:
        addresses = resolve(parts.hostname)
    except OSError:
        return False
    return bool(addresses) and all(ipaddress.ip_address(address).is_global for address in addresses)


names = {"logo.example.com": {"8.8.8.8"}, "trick.example.com": {"127.0.0.1"}, "cloud.example.com": {"169.254.169.254"}}
for url in ("https://logo.example.com/a.png", "http://logo.example.com/a.png", "https://trick.example.com/",
            "https://cloud.example.com/latest/", "file:///etc/passwd"):
    print(is_allowed(url, names.get), url)
```

```text
True https://logo.example.com/a.png
False http://logo.example.com/a.png
False https://trick.example.com/
False https://cloud.example.com/latest/
False file:///etc/passwd
```

`getaddrinfo` asks DNS, and returns a list of tuples. At place 4 of each tuple stands the address together with the port, so `entry[4][0]` is the address alone. In the example, we hand over the method `names.get` of a dictionary instead. It plays DNS, so that you can try it without a network, and the lab does the same.

Two gaps remain, and you should know them. The address can **change** between the check and the request, and the answer can **redirect** you to an internal address. So: switch off redirects, or check each one. And connect to **exactly the address that you have checked**, instead of asking DNS a second time. The host name then only goes into the `Host` header and into the check of the certificate. And as the second wall, a rule in the network: this service may not reach internal addresses at all. If it is possible, allow only a fixed list of hosts. Then you do not need any of this.

### Text on a web page: XSS

If the name of a guest is `<script>...</script>`, and you put it into HTML, then the script runs in the browser of **all** who look at the page, with their login. The protection is *escaping*:

```python
import html

name = "<script>steal(document.cookie)</script>"
print("dangerous:", f"<p>{name}</p>")
print("harmless: ", f"<p>{html.escape(name)}</p>")
```

```text
dangerous: <p><script>steal(document.cookie)</script></p>
harmless:  <p>&lt;script&gt;steal(document.cookie)&lt;/script&gt;</p>
```

Do not do this by hand, since you will forget it once. Template engines do it, but look closely: Jinja2 in Flask escapes by itself in `.html` files, but **`jinja2.Environment()` alone does not**. It needs `autoescape=True`. And never build the *template* from foreign text: `Template(text)` is as dangerous as `eval`.

The same goes for a method that looks completely harmless. In `text.format(...)`, the braces may also follow attributes and keys:

```python title="format_trap.py"
import string

API_KEY = "4711-secret"


class Guest:
    def __init__(self, name):
        self.name = name


ana = Guest("Ana")
for typed in ("Hello {guest.name}!", "Hello {guest.__init__.__globals__[API_KEY]}!"):
    print(typed.format(guest=ana))

print(string.Template("Hello $name, $API_KEY").safe_substitute(name=ana.name))
```

```text
Hello Ana!
Hello 4711-secret!
Hello Ana, $API_KEY
```

Whoever may write the greeting of the newsletter, can read all global variables of the program. An f-string does not have this problem, since its text stands in your source code. If branches shall write their own texts, take `string.Template`: it only puts in the values that you hand over, and knows no attributes.

### Patterns that never finish

```python title="slow_pattern.py"
import re
import time

for length in (20, 22, 24, 26):
    text = "a" * length + "!"
    start = time.perf_counter()
    re.fullmatch(r"(a+)+", text)
    print(length, f"characters: {time.perf_counter() - start:.2f} s")
```

```text title="Example run"
20 characters: 0.07 s
22 characters: 0.19 s
24 characters: 0.74 s
26 characters: 4.07 s
```

Two characters more, four times as long. With 40 characters, it would take hours. A repetition **within** a repetition lets the machine try out all ways of dividing the text. An attacker needs 40 letters to occupy one of your cores. This is called *ReDoS*. Write simple patterns, limit the length of the text before, and take the package `google-re2` for patterns from strangers.

### Secrets

- **Not in the code, not in Git.** What was once in a commit stays in the history. Then only one thing helps: **change the secret**. Deleting is not enough.
- **Not in the log, not in error messages.** For your own classes, `field(repr=False)` in a [data class](/programming/python/14-data-model/), or `SecretStr` from Pydantic, prevents accidents.
- **From where, then?** From a file or a vault, at the start. In the best case, there is no permanent secret at all, but short-lived ones, as with [Trusted Publishing](/programming/python/37-packaging/#publish-without-a-password).
- **Search for them:** `gitleaks` in the pipeline, before each commit.

### The packages of others

One `pip install` brings 40 packages from 40 authors. Three different dangers, three different answers:

| Danger | Answer |
| --- | --- |
| A **known hole** in an old version | `pip-audit` in the pipeline, small updates regularly |
| A **wrong name**: `reqeusts` instead of `requests`, waiting for typing mistakes | Copy names from the documentation, lock file with checksums |
| A **taken-over** package: the real one, but a new version with a malicious addition | Do not take brand-new versions at once |

Known holes look like this:

```bash
printf 'jinja2==3.1.2\nurllib3==2.0.4\n' > old.txt
pip-audit -r old.txt --no-deps --disable-pip 2>/dev/null | tail -n +3 | awk '{print $1, $2, $4}' | sort -u
```

```text title="Example run"
jinja2 3.1.2 3.1.3
jinja2 3.1.2 3.1.4
jinja2 3.1.2 3.1.5
jinja2 3.1.2 3.1.6
urllib3 2.0.4 1.26.17,2.0.6
urllib3 2.0.4 1.26.18,2.0.7
urllib3 2.0.4 1.26.19,2.2.2
urllib3 2.0.4 2.5.0
urllib3 2.0.4 2.6.0
urllib3 2.0.4 2.6.3
urllib3 2.0.4 2.7.0
urllib3 2.0.4 2.8.0
```

`--no-deps` looks only at the two lines, and not at what they need in addition. `--disable-pip` means "do not ask pip, the list is complete". The columns are package, your version, and the versions in which the hole is closed. We have left out one column here with `awk`: the number of the hole, such as `GHSA-...` or `CVE-...`. You need it if you want to look it up, or to accept it for a time with `--ignore-vuln`. `pip-audit` ends with exit code 1 if it finds something. So the pipeline stops.

Taken-over packages are nearly always discovered **within hours or a few days**. So whoever waits a little is spared most of them. With uv, one line in `pyproject.toml` is enough:

```toml
[tool.uv]
exclude-newer = "7 days"
```

It pretends that everything from the last seven days does not exist yet. For an urgent security update, you make an exception for this one package, with `exclude-newer-package`.

And for the question from the beginning, "do we use this anywhere?", there is an **SBOM**, a list of ingredients: `pip-audit -r requirements.txt -f cyclonedx-json -o sbom.json` writes it. Keep one for each version that you deliver.

**And your own images?** Whoever gets into your registry could put a changed image there. So the pipeline **signs** each image after the build, with the tool `cosign`, and adds a signed statement about its origin: which commit, which workflow (the standard for it is called *SLSA*). The cluster gets a rule that it only starts images with a valid signature from your own registry. It is the same thought as with the token: a seal that nobody else can make.

### Let machines look

Ruff knows the rules of the tool Bandit, under the letter `S`:

```python title="doubtful.py"
import hashlib
import pickle
import random
import subprocess


def ping(host):
    return subprocess.run(f"ping -c1 {host}", shell=True)


def load(data):
    return pickle.loads(data)


def store(password):
    return hashlib.md5(password.encode()).hexdigest()


def find(connection, name):
    return connection.execute(f"SELECT * FROM guests WHERE name = '{name}'")


def new_token():
    return random.randint(1, 10**9)
```

```bash
ruff check --isolated --select S --output-format concise doubtful.py
```

```text
doubtful.py:8:12: S602 `subprocess` call with `shell=True` identified, security issue
doubtful.py:12:12: S301 `pickle` and modules that wrap it can be unsafe when used to deserialize untrusted data, possible security issue
doubtful.py:16:12: S324 Probable use of insecure hash functions in `hashlib`: `md5`
doubtful.py:20:31: S608 Possible SQL injection vector through string-based query construction
doubtful.py:24:12: S311 Standard pseudo-random generators are not suitable for cryptographic purposes
Found 5 errors.
```

Five of five. But they are **hints**, not proof. Such a tool sees dangerous forms. It does not see that Ana can read Ben's receipt. For this, you need tests, and a second pair of eyes.

```fact
The most famous password list comes from a company that nobody remembers.
In 2009, RockYou, a maker of small games, lost 32 million passwords. They were stored as plain text. The list has been part of every tool for trying out passwords ever since. In first place, 290,000 times: `123456`. If your password check only forbids one single thing, let it be the ones from this list.
```

## Worked example

**Problem:** the harbour branch wants to upload its price list as a file, and the service should import it. Look at the design **before** it is built. This is called *threat modelling*, and it needs nothing except a sheet of paper and four questions.

**1. What are we building?** Browser → service → file → database.

**2. What can go wrong?** Go through each arrow:

| Place | What could happen | Protection |
| --- | --- | --- |
| Browser → service | Someone else uploads prices | Login, and permission only for one's own branch |
| | 5 gigabytes | Limit in the proxy and when reading: 1 MB |
| File name | `../../service.py` | A name of our own |
| Content | Not CSV, but anything | Read with `csv`, each line through a Pydantic model |
| | Price 0, or minus 5 | Limits: 1 to 100,000 cents |
| | A cell `=HYPERLINK(...)`, which runs in Mira's spreadsheet program | Put a `'` in front of `=`, `+`, `-`, `@` when exporting |
| Service → database | SQL in the name | Parameters |
| Afterwards | "That was not me!" | Log: who, when, which file, which old and new prices |

**3. What do we do?** Everything above, in one afternoon. And one more thing, which came up only while talking: the new prices are first **shown**, and a person confirms them.

**4. Was it enough?** For each line of the table, there is a test that tries the attack. So the table becomes a list of tests, and the tests remain.

## Demo lab

Files are in
[`labs/programming/python/39-security`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/39-security).

In `start/guard.py` are nine small functions, by Sam. All of them work. All of them are open windows. Copy the file to `~/python/guard.py`, look for the holes first **without** reading on, and then repair them:

1. `load_order(text)`: returns the dictionary from a JSON text. Everything that is not a JSON object raises a `ValueError`.
2. `save_upload(folder, name, data)`: stores the bytes, and returns the path. Refuse with `ValueError`: names that lead out of the folder, empty names, more than 1,000,000 bytes, and names that already exist (never overwrite).
3. `hash_password(password)` and `check_password(password, stored)`: a random salt, `scrypt` with at least `n=2**14`. A `stored` that is damaged gives `False`.
4. `make_token(user, secret, now, seconds=3600)` and `read_token(token, secret, now)`: returns the user, or `None` if anything at all is wrong with the token. It never raises an exception. `now` is the time as a number, and `secret` is `bytes`.
5. `is_allowed(url, resolve)`: `True` only for `https`, and if **all** addresses from `resolve(host)` are public. If `resolve` raises an `OSError`: `False`.
6. `unpack(archive, folder, limit)`: unpacks a ZIP file. If the content is larger than `limit` bytes, or a name leads out of the folder, it raises a `ValueError`, and **nothing** has been written.
7. `receipt(number, user, receipts)`: `receipts` is a dictionary from number to `{"guest": ..., "cents": ...}`. Foreign and missing ones both raise the same `LookupError`.

`python3 check.py ~/python/guard.py` plays the attacker. Expected: `10 of 10 correct`.

<details>
<summary>Solution</summary>

```python title="guard.py" norun
"""The doorman of the Blue Cup."""

import base64
import hashlib
import hmac
import ipaddress
import json
import pathlib
import secrets
import zipfile
from urllib.parse import urlsplit

COST = {"n": 2**15, "r": 8, "p": 1, "maxmem": 2**26}
LARGEST_UPLOAD = 1_000_000


def load_order(text):
    order = json.loads(text)
    if not isinstance(order, dict):
        raise ValueError("an order must be a JSON object")
    return order


def _inside(folder, name):
    """Return the path of a name in a folder, or raise ValueError."""
    folder = pathlib.Path(folder).resolve()
    target = (folder / name).resolve()
    if target == folder or not target.is_relative_to(folder):
        raise ValueError(f"not a name in the folder: {name!r}")
    return target


def save_upload(folder, name, data):
    if len(data) > LARGEST_UPLOAD:
        raise ValueError("the file is too large")
    target = _inside(folder, name)
    try:
        with open(target, "xb") as file:
            file.write(data)
    except FileExistsError:
        raise ValueError("this name already exists") from None
    return target


def hash_password(password):
    salt = secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.scrypt(password.encode(), salt=salt, **COST).hex()


def check_password(password, stored):
    try:
        salt, wanted = (bytes.fromhex(part) for part in stored.split(":"))
    except ValueError:
        return False
    got = hashlib.scrypt(password.encode(), salt=salt, **COST)
    return hmac.compare_digest(got, wanted)


def _sign(body, secret):
    return hmac.new(secret, body.encode(), hashlib.sha256).hexdigest()


def make_token(user, secret, now, seconds=3600):
    data = json.dumps({"user": user, "until": now + seconds})
    body = base64.urlsafe_b64encode(data.encode()).decode()
    return f"{body}.{_sign(body, secret)}"


def read_token(token, secret, now):
    if not token.isascii():
        return None
    body, _, signature = token.partition(".")
    if not hmac.compare_digest(signature.encode(), _sign(body, secret).encode()):
        return None
    data = json.loads(base64.urlsafe_b64decode(body))
    return data["user"] if data["until"] > now else None


def is_allowed(url, resolve):
    try:
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            return False
        addresses = list(resolve(parts.hostname))
        return bool(addresses) and all(ipaddress.ip_address(one).is_global for one in addresses)
    except (OSError, ValueError):
        return False


def unpack(archive, folder, limit):
    with zipfile.ZipFile(archive) as box:
        entries = box.infolist()
        if sum(entry.file_size for entry in entries) > limit:
            raise ValueError("the content is too large")
        for entry in entries:
            _inside(folder, entry.filename)
        box.extractall(folder)


def receipt(number, user, receipts):
    found = receipts.get(number)
    if found is None or found["guest"] != user:
        raise LookupError("there is no such receipt")
    return found
```

After a valid signature, `read_token` may trust the content, since only the server itself can have written it. That is why there is no `try` around `json.loads`.

In mode `"xb"`, the file is only created if it does not exist, in **one** step. First asking `exists()` and then writing would be a race, as with [threads](/programming/python/28-threads/).

`load_order` needs no `try`: `json.JSONDecodeError` is a kind of `ValueError`. One exception remains: a text with a hundred thousand opening brackets raises a `RecursionError`. For foreign text, a limit for the length before `json.loads` closes this gap, too, for example `if len(text) > 100_000: raise ValueError("too long")`.

</details>

## Exercises

**Recall**

1. What do SQL injection, shell injection and XSS have in common?
2. Why is SHA-256 wrong for passwords, although it is not broken?
3. What is the difference between 401 and 403?

**Apply**

4. Write `discount(rule, price)`, which takes the place of `eval` from the beginning. Allowed rules are `{"percent": 10}` and `{"cents": 50}`.
5. Generate a password for a new colleague: 4 random words from a list of at least 7,000. Which module do you use? How many possibilities are there?
6. Run `ruff check --select S` and `uvx pip-audit` on one of your own projects. Explain each finding in one sentence: real, or not?

**Troubleshoot**

7. In the log of the web service, there are lines such as `GET /static/%2e%2e/%2e%2e/etc/passwd`. What is this, and what do you check?
8. A key for AWS was in a public repository for ten minutes. Sam has deleted the commit. What do you do, and in which order?
9. A guest reports: "If I change the number in the address, I see the order of someone else." What is missing, and how do you make sure that it is not missing anywhere else?

**Design**

10. `pip-audit` reports a hole in a package that you only use in tests. There is no new version yet. What do you do?
11. A service needs a password for the database. Compare: in the image, as an environment variable, as a file, short-lived from a vault.
12. "We are too small to be interesting for attackers." Answer.

<details>
<summary>Solutions</summary>

1. Foreign data becomes part of a sentence in another language, and is understood as a command there. The answer is always the same: hand over data separately from the command.
2. It is fast. An attacker with the stolen table can try billions per second. Functions for passwords are slow on purpose.
3. 401: "I do not know who you are." 403: "I know who you are, and you are not allowed to."
4. ```python title="rules.py"
   def discount(rule, price):
       match rule:
           case {"percent": int(percent)} if 0 <= percent <= 100:
               return price - price * percent // 100
           case {"cents": int(cents)} if 0 <= cents <= price:
               return price - cents
       raise ValueError("unknown rule")


   print(discount({"percent": 10}, 420), discount({"cents": 50}, 420))
   ```

   ```text
   378 370
   ```

   A dictionary as a pattern fits if the key is there, and its value fits. `int(percent)` asks "is it a whole number?", and gives it the name `percent`, as in the page about [bytecode](/programming/python/33-bytecode/#formulas-from-outside-safely). With `if` and `rule.get("percent")`, it also works, only longer.

5. `secrets.choice`, four times. 7,000⁴ = 2.4 × 10¹⁵ possibilities.
6. Your own result. Typical false alarms: `S101` (`assert`) in tests, `S603` with a fixed list.
7. Someone, probably a robot, tries *path traversal*: `%2e%2e` is `..`. Check whether the answer was 404, and not 200. Then whether your own code builds paths out of addresses.
8. First **block the key**, at once. Robots find such keys in seconds. Then look in the log of the cloud for what was done with it. Then issue a new one, look for the reason, and install `gitleaks`. Deleting the commit was useless.
9. The authorisation: "does this order belong to this user?" Repair it at **one** place, for example with a function `own_order(number, user)` that everything uses, and write a test for each path with two users.
10. Find out whether the dangerous function is used at all, and whether foreign data gets there. In tests, usually not. Then an exception with a reason and a **date** (`--ignore-vuln ID`), and not switching off the whole check.
11. In the image: everybody who can pull it has the password. Environment variable: visible in `inspect`, and inherited by child processes. File: only for the process, can be exchanged. Short-lived: a stolen one is worthless after one hour, but the vault must be operated. From left to right, it becomes better, and needs more effort.
12. Robots do not choose. They search all addresses for known holes, in order to calculate coins, send spam, or encrypt data. Nobody has to find you interesting.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken.py`, the login of the staff area:

```python title="broken.py" norun
import base64
import hashlib
import hmac
import json

SECRET = b"b1f0c2a9d8e7461598c3"
RECEIPTS = {1040: {"guest": "ben", "cents": 890}, 1041: {"guest": "ana", "cents": 420}}


def encode(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).decode()


def sign(head, body):
    return hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).hexdigest()


def make_token(user):
    head, body = encode({"alg": "HS256"}), encode({"user": user})
    return f"{head}.{body}.{sign(head, body)}"


def read_token(token):
    head, body, signature = token.split(".")
    algorithm = json.loads(base64.urlsafe_b64decode(head))["alg"]
    if algorithm == "HS256" and signature != sign(head, body):
        return None
    return json.loads(base64.urlsafe_b64decode(body))["user"]


def receipt(token, number):
    user = read_token(token)
    if user is None:
        return "401 who are you?"
    return RECEIPTS.get(number, "404 not found")


ana = make_token("ana")
stranger = encode({"alg": "none"}) + "." + encode({"user": "ben"}) + "."
print("ana, her receipt: ", receipt(ana, 1041))
print("ana, not her own: ", receipt(ana, 1040))
print("stranger as ben:  ", receipt(stranger, 1040))
```

**What the insurance company reports:** "We could read all receipts. As a guest by counting, and also without any login at all."

The right output:

```text title="Example run"
ana, her receipt:  {'guest': 'ana', 'cents': 420}
ana, not her own:  404 not found
stranger as ben:   401 who are you?
```

<details>
<summary>Solution</summary>

1. **The token decides how it is checked.** Whoever writes `"alg": "none"` into it is not checked at all. The server must decide on the method, and never the token. Always check, before anything is read, and with `compare_digest`:

   ```python
   def read_token(token):
       parts = token.split(".")
       if len(parts) != 3 or not token.isascii():
           return None
       head, body, signature = parts
       if not hmac.compare_digest(signature.encode(), sign(head, body).encode()):
           return None
       return json.loads(base64.urlsafe_b64decode(body))["user"]
   ```

   The first check is new: with the old version, anybody could cause a `ValueError` with the token `abc`.

2. **`receipt` only asks "who?", and not "allowed?".**

   ```python norun
       found = RECEIPTS.get(number)
       if found is None or found["guest"] != user:
           return "404 not found"
       return found
   ```

There are two more things that nobody has reported: the token never expires, and the secret is in the code, so in Git. Both belong on the list.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do all kinds of injection have in common?
+ Foreign data is understood as a command
- They only work with SQL
- They need a password
! Hand over data separately: parameters, lists, templates that escape.

? You receive a `.pkl` file from a customer. What do you do?
- Load it with `pickle.loads` in a `try`
+ Do not load it, and ask for JSON or CSV
- Look for the word `os` in it first
! Loading a pickle can run any code. No filter protects you reliably.

? Which module makes random values that nobody can guess? Type it.
= secrets
! `random` is for games and simulations.

? What is the salt of a password hash for?
- It keeps the hash secret
- It makes the calculation quicker
+ Equal passwords get different hashes, and tables calculated in advance are useless
! It may be stored openly beside the hash.

? A logged-in user calls `/orders/7`, which belongs to somebody else, and sees it. What is missing?
- The authentication
+ The authorisation
- The encryption
! "Who are you?" was answered, "are you allowed to?" was not asked.

? Why does one check the IP address, and not the name, before fetching a foreign address?
+ Anybody can register a name that points to an internal address
- Names are slower
- IP addresses never change
! And even then, redirects must be switched off or checked, too.

? A secret was in a public commit for a short time. What comes first?
- Delete the commit
+ Block and replace the secret
- Make the repository private
! Robots read along. What was public once stays known.

? What does `exclude-newer = "7 days"` protect you from?
- Known holes in old packages
+ Freshly taken-over packages, which are mostly discovered within days
- Typing mistakes in the names
! For known holes, you need `pip-audit` and updates.

? Why `hmac.compare_digest` instead of `==`?
- It ignores upper and lower case
+ Its duration does not reveal how many characters were right
- It also compares numbers
! With `==`, the comparison ends earlier when the beginning is already wrong.

? Which mistake will `ruff --select S` **not** find?
- `shell=True` with an f-string
- `pickle.loads`
+ That Ana can read Ben's receipt
! Missing permissions look like normal code. Only tests and people find them.
```

## Common mistakes

- **Checking only in the browser.** JavaScript checks are for the comfort of the guest. An attacker does not use your page, but `curl`.
- **Encryption of one's own.** It looks strong to the one who has invented it. Take what is there: `hashlib`, `hmac`, `secrets`, the package `cryptography`.
- **`assert` as protection.** With `python -O`, all `assert` lines are missing. Use `if` and `raise`.
- **Error messages with a traceback for the guest.** They tell of paths, versions and tables. The guest gets a number, the log gets the rest.
- **"It is only internal."** Most attacks continue from inside, from the first small machine that was taken over.

## In production

- **The pipeline** runs `ruff --select S`, `pip-audit`, `gitleaks`, and a scan of the image. At each push, and additionally **every night**: new holes are found in old code that nobody touches.
- **Few rights:** a database user of its own for each service, who can only do what it needs. The program for reports does not need `DELETE`.
- **Limits against trying out:** five wrong passwords per minute, then wait.
- **A log for security:** logins, refusals, changes of rights. Without secrets, and stored where the service itself cannot delete it.
- **A plan for the bad day:** who is called, how do you exchange all secrets, where are the backups? Practise it once, before you need it.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/18-code-tools/) | `govulncheck` also looks at whether you call the function with the hole at all. `os.OpenRoot` closes a directory against `..` |
| [Rust](/programming/rust/25-tools/) | `cargo audit`. The compiler prevents many mistakes with memory, but no missing permission |
| [Java](/programming/deploying/04-java-basics/) | `ObjectInputStream` is their `pickle`, with the same history |
| [Node.js](/programming/deploying/09-nodejs-basics/) | `npm audit`. Packages can run scripts when they are installed, so `--ignore-scripts` |

## Oral questions

1. *Explain injection with three examples.* Strong answer: SQL, shell, HTML or pickle, one principle, separation of data and command. ([Data becomes code](#data-becomes-code))
2. *How do you store passwords?* Strong answer: not at all if possible, otherwise slow function, salt, comparison in constant time, raising the cost later. ([Passwords](#passwords))
3. *What is SSRF, and why is it so bad in the cloud?* Strong answer: server as a messenger, 169.254.169.254, IP check, redirects, network rule. ([SSRF](#your-service-as-a-messenger-ssrf))
4. *How do you protect yourself from malicious packages?* Strong answer: three dangers, lock file with checksums, waiting time, audit, SBOM. ([The packages of others](#the-packages-of-others))
5. *You get an unknown service and one hour. Where do you look?* Strong answer: inputs, permissions per object, secrets, age of the packages, rights of the process. ([Worked example](#worked-example))

## Cheat sheet

| Task | How |
| --- | --- |
| Random secret | `secrets.token_urlsafe(32)` |
| Hash a password | `argon2-cffi`, or `hashlib.scrypt` |
| Compare secrets | `hmac.compare_digest(a, b)` |
| Sign | `hmac.new(key, data, "sha256")` |
| Path in a folder? | `path.resolve().is_relative_to(folder)` |
| Create, never overwrite | `open(path, "xb")` |
| Public address? | `ipaddress.ip_address(x).is_global` |
| HTML | `html.escape(text)`, `autoescape=True` |
| Check your code | `ruff check --select S` |
| Check packages | `uvx pip-audit -r requirements.txt` |
| Do not take brand-new versions | `exclude-newer = "7 days"` |

## Primary sources

- [OWASP Top 10](https://owasp.org/Top10/) and the [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/)
- Python: [`secrets`](https://docs.python.org/3/library/secrets.html), [`hmac`](https://docs.python.org/3/library/hmac.html), [warning about `pickle`](https://docs.python.org/3/library/pickle.html), [all security notes](https://docs.python.org/3/library/security_warnings.html)
- [pip-audit](https://github.com/pypa/pip-audit), [rules `S` in Ruff](https://docs.astral.sh/ruff/rules/#flake8-bandit-s)
- [Python Packaging Advisory Database](https://github.com/pypa/advisory-database)

```next
You have learned to look at your own house with the eyes of a stranger. The windows are closed, and you know where the next ones will be.
The Blue Cup has grown: orders, prices, receipts, reports, mails. Each part is good. But on Saturday the mail server fails, and nobody can order coffee any more. Why does everything stop when something unimportant breaks?
/programming/python/40-larger-programs/ | Designing a larger program
```
