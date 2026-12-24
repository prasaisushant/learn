---
title: HTTP
description: Requests, answers, methods, status codes, headers, cookies, caching, HTTP/2 and HTTP/3, proxies, APIs with REST and JSON, and reading errors.
sidebar:
  label: HTTP
  order: 26
---

*Tested on Ubuntu 26.04.1 LTS with curl 8.18, nginx 1.28.3 and nghttp2 1.68.*

```story
The web shop goes online. The first customer writes: "I get a 502." The second one: "I get a 404." The third one: "I was logged out."
Mira looks at you: "So the shop is broken in three ways?" You shake your head: "Three small sentences. And each one tells us exactly where to look."
```

```guess
? What does a browser really send when you open a web page?
- A secret code that only machines understand
+ A few lines of readable text
- A picture of the page
! For example: `GET /menu HTTP/1.1`. "Get me the page /menu, please." You can type it yourself.
```

## The basics first

### A question and an answer

The language between browser and web server is **HTTP**. It has only two kinds of messages: the **request** and the **response**.

```scene
title Like in the café: one order, one plate
b laptop 5,0.5 "Browser"
s server 95,0.5 "Web server"
b -- s
step The browser orders: "The page /menu, please. I speak English." | b>s "GET /menu" | hi b
step The server brings a number, and the page. **200** means: here you are. | s>b "200 + the page" green | hi s
step The page needs a picture. The browser orders again. | b>s "GET /cake.jpg" | hi b
step There is no such picture. **404** means: we do not have this. | s>b "404" red | hi s
```

One page can need a hundred such orders: texts, pictures, fonts, programs.

### Read a web address

```boxes
title https://shop.bluecup.example/menu?size=large
row
seg https | which language | green | 1
seg shop.bluecup.example | which server | orange | 2.4
seg /menu | which page | blue | 1
seg ?size=large | extra wishes | purple | 1.4
```

You know all the parts. `https` also decides the port: 443. The name is first looked up in DNS. Then the browser sends the name and the rest to the web server.

### The first digit tells you who is guilty

Each answer has a number with three digits. You need only the **first** one:

```cards
yes | 2xx: good | 200: here you are
router | 3xx: go over there | 301: we have moved
person | 4xx: **you** made a mistake | 404: this page does not exist. 401: first tell me who you are. 403: I know you, but you may not
no | 5xx: the **server** has a problem | 500: my program crashed. 502: the helper behind me does not answer correctly
```

```guess
? A customer gets a 503. Should the customer check the computer, the Wi-Fi or the browser?
+ No. It begins with 5, so the problem is on our side
- Yes, first the Wi-Fi
! And there is more in it: because an answer came at all, the customer's network must be fine. One digit saves the customer half an hour.
```

### The web has no memory

A web server **forgets you after each answer**. For the next page, you are a stranger again. How can it know that you are logged in, and what is in your basket?

It gives you a small note, and your browser shows the note at every visit. This note is the **cookie**:

```scene
title The cookie is a cloakroom ticket
b laptop 5,0.5 "Browser"
s server 95,0.5 "Shop"
b -- s
step You log in with name and password. | b>s "I am Asha, password ..." | hi b
step The shop gives you a ticket with a number. | s>b "keep this: ticket 8317" green | hi s
step From now on, the browser shows the ticket each time. | b>s "my basket, ticket 8317" | hi b
step The shop looks: "8317 is Asha." | s>b "your basket" green | hi s
```

Do you see the danger? **Whoever has your ticket is you.** That is why it must never travel over an unencrypted line.

### See it yourself

`curl` is a browser for the terminal. `-v` shows the whole conversation. The lines with `>` go out, and the lines with `<` come in:

```bash
curl -v http://example.com
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [TLS](/networking/27-tls/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

"The page shows 502." "The page shows 504." "The page shows 403." For the user, it is always "broken". For you, each number is a signpost: 502 means that the program behind the web server is not running. 504: it runs, but is too slow. 403: it runs, but you may not. Whoever knows these numbers repairs in minutes. Whoever does not restarts servers and hopes.

HTTP is the language of the web, of apps, of clouds and of almost all programs among themselves.

## Objectives

After this page you can:

- read a complete request and answer
- choose the right method, and explain "idempotent"
- know the status codes and who causes them
- explain cookies, sessions, caching and compression
- compare HTTP/1.1, HTTP/2 and HTTP/3
- explain forward proxy and reverse proxy
- use a REST API with JSON from the command line
- find out if the fault is in the client, the web server or the application

## Prerequisites

- [TCP and UDP](/networking/18-tcp-and-udp/)
- [DNS](/networking/21-dns/)

## Mental model

A **restaurant**:

- You (**client**) order from the waiter: "**One** pizza, **please**, without onions." That is the **request**: what I want (method and path) and additional wishes (headers).
- The waiter (**web server**, reverse proxy) goes to the kitchen (**application**) and comes back with a plate and a sentence: "Here you are" (200), "We do not have this" (404), "First show me who you are" (401), "The kitchen is on fire" (500), "The kitchen does not answer" (502).
- The waiter **forgets you immediately**. At the next order, he asks again who you are. HTTP has no memory (**stateless**). That is why you get a **number** at the door and show it every time: the **cookie**.

```mermaid
flowchart LR
  client["client<br/>10.1.0.10"] -->|"GET /api/orders"| web["web: nginx<br/>10.2.0.80, port 80<br/>the waiter"]
  web -->|"passes it on"| app["app: Python<br/>10.3.0.20, port 8000<br/>the kitchen"]
  web --- files[("files<br/>index.html")]
```

## In depth

### The URL

```text
https://www.shop.example:443/products/shoes?color=red&size=42#reviews
  |            |          |        |              |              |
scheme       host       port     path         parameters      fragment
```

- **Scheme:** `http` means port 80, `https` port 443. You write the port only if it is another one.
- **Path:** what I want on this server. It does not have to be a real file.
- **Parameters:** behind `?`, separated by `&`.
- **Fragment:** behind `#`. A place on the page. **It is never sent to the server.**

**Large and small letters:** in the host name, they do not matter. In the **path**, they can: on a Linux web server, `/Menu.html` and `/menu.html` are two different files.

### Request and answer

```console
$ curl -v http://www.shop.example/
* Host www.shop.example:80 was resolved.
* IPv4: 10.2.0.80
*   Trying 10.2.0.80:80...
* Established connection to www.shop.example (10.2.0.80 port 80) from 10.1.0.10 port 34382
> GET / HTTP/1.1
> Host: www.shop.example
> User-Agent: curl/8.18.0
> Accept: */*
>
< HTTP/1.1 200 OK
< Server: nginx/1.28.3
< Date: Wed, 23 Dec 2026 09:04:17 GMT
< Content-Type: text/html
< Content-Length: 29
< Last-Modified: Wed, 23 Dec 2026 09:04:14 GMT
< Connection: keep-alive
< ETag: "6b2b8e8e-1d"
< Cache-Control: max-age=60
< Accept-Ranges: bytes
<
<h1>Welcome to the shop</h1>
```

`*` remarks of curl, `>` what we send, `<` what comes back. (Shortened.)

**The request:** the first line has three parts: **method**, **path**, **version**. Then **header lines** (`Name: value`). An **empty line** ends the head. After it, the **body** could follow, for example a form.

- `Host`: the name that we want. **One server can have a hundred names on one address.** Only this line tells which one is meant (**virtual host**).
- `User-Agent`: which program. `Accept`: which formats I take. `*/*`: all.

**The answer:** first line: version, **status code**, a short text. Then headers, an empty line, and the body.

- `Content-Type`: what kind of data. `Content-Length`: how many bytes.
- `Last-Modified`, `ETag`, `Cache-Control`: for the cache, see below.
- `Connection: keep-alive`: the TCP connection stays open for the next request. If the server does not know the length in advance, it sends `Transfer-Encoding: chunked` in place of Content-Length: pieces, each with its own size before it (hexadecimal), and a piece of size 0 at the end.
- `Accept-Ranges: bytes`: you may ask for only a part of the file. So interrupted downloads can go on.

**How does a download go on after a break?** The browser already has 3 GB. It asks: `Range: bytes=3000000000-` ("from this byte to the end"). The server answers `206 Partial Content`, and `Content-Range` says which part this is. With `If-Range` and the old `ETag`, the browser adds: "but if the file has changed, send me all of it" (then `200`).

### Methods

| Method | Meaning | Changes something? | **Idempotent?** |
| --- | --- | --- | --- |
| **GET** | Give me | No | Yes |
| **HEAD** | Only the headers | No | Yes |
| **POST** | Here is something new, do something | Yes | **No** |
| **PUT** | Put exactly this here (replace) | Yes | Yes |
| **PATCH** | Change a part | Yes | Not guaranteed |
| **DELETE** | Remove | Yes | Yes |
| OPTIONS | What may I do here? | No | Yes |
| CONNECT | Open a tunnel (proxy) | | |

**Idempotent**: doing it ten times has the same effect as once. "Set the lamp to ON" is idempotent. "Press the switch" is not. This matters when a connection breaks: may the program simply send again? With GET yes. With POST, you may order two pizzas.

### Status codes

The first digit says who is responsible:

| Class | Meaning |
| --- | --- |
| **1xx** | Go on |
| **2xx** | Success |
| **3xx** | Look somewhere else |
| **4xx** | **The client** made a mistake |
| **5xx** | **The server** made a mistake |

| Code | Name | What to think |
| --- | --- | --- |
| **200** | OK | |
| **201** | Created | After POST, often with `Location` |
| **204** | No Content | Good, but nothing to show |
| 206 | Partial Content | A part of a file |
| **301** | Moved Permanently | Forever. **Browsers remember it!** |
| **302** | Found | For now |
| 307 | Temporary Redirect | For now, and the method stays |
| 308 | Permanent Redirect | Forever, and the method stays |
| **304** | Not Modified | Take it from your cache |
| **400** | Bad Request | Not understandable |
| **401** | Unauthorized | **Who are you?** Login missing |
| **403** | Forbidden | I know you (or not), but **you may not**. Often: rights of the file |
| **404** | Not Found | Path wrong |
| 407 | Proxy Authentication Required | The **proxy** wants a login, not the web server |
| 405 | Method Not Allowed | For example POST where only GET works |
| 409 | Conflict | Does not fit the state now, for example "exists already" |
| **413** | Content Too Large | Limit of the web server |
| **429** | Too Many Requests | Rate limit. See `Retry-After` |
| **500** | Internal Server Error | The program crashed. **Read its log** |
| **502** | Bad Gateway | The web server reaches the program, but gets **no or a nonsense answer**. Usually: the program is off, or the port is wrong |
| **415** | Unsupported Media Type | The server does not accept the format of what you sent. Often `Content-Type` is wrong or missing |
| **503** | Service Unavailable | Overloaded, maintenance, no healthy server |
| **504** | Gateway Timeout | The program does not answer **in time** |

**Why four kinds of "go there"?** After a **301** or **302**, the client usually makes a **GET** out of a POST, and the content of your form is lost. **307** (for now) and **308** (forever) keep method and content. So for an API, use 307 and 308.

**Two people change the same thing.** Anna and Ben both read the article, both change it, both send it back with PUT. The second one overwrites the first (**lost update**). The cure: the client sends `If-Match` with the **ETag** that it got when reading. The server writes only if this version is still the current one. Otherwise it answers **412 Precondition Failed**. Then read again and repeat your change.

**502, 503 and 504 come from the thing in front** (web server, load balancer), not from the program. How do you see who answered? Look at the format. In our lab, errors of nginx are HTML with `<center>nginx/1.28.3</center>`. Errors of the application are JSON:

```console
$ curl -s -i http://www.shop.example/api/slow
HTTP/1.1 504 Gateway Time-out
Content-Type: text/html
...
<hr><center>nginx/1.28.3</center>

$ curl -s -i http://www.shop.example/api/error
HTTP/1.1 500 Internal Server Error
Content-Type: application/json

{"error": "something broke in the program"}
```

(Shortened.) And the log of the web server gives the reason:

```console
upstream timed out (110: Connection timed out) while reading response header from upstream, client: 10.1.0.10, server: www.shop.example, request: "GET /api/slow HTTP/1.1", upstream: "http://10.3.0.20:8000/api/slow", host: "www.shop.example"
```

**Upstream** is the server behind. Here stands everything: what happened, who asked, for what, and which address behind was tried.

**A report that needs five minutes** should not keep a request open. After the 504, the program usually goes on calculating for nobody, and if the user presses "reload", it starts a second time. Better: the server starts the work, answers at once with **`202 Accepted`** and a job number, and the browser asks later for the result.

### Redirects

```console
$ curl -s -i http://old.shop.example/list.txt
HTTP/1.1 301 Moved Permanently
Location: http://www.shop.example/list.txt
```

The browser goes to `Location` by itself. `curl` only with `-L`. Typical uses: http to https, old name to new name. If A points to B and B to A: `Maximum (50) redirects followed`, in the browser "too many redirects". This happens often behind a proxy that ends TLS: the application sees http, redirects to https, the proxy asks with http again... The remedy is the header `X-Forwarded-Proto`.

### Cookies and sessions

HTTP forgets. So the server gives a note:

```console
$ curl -s -i -c /tmp/jar -X POST http://www.shop.example/api/login
HTTP/1.1 200 OK
Set-Cookie: session=1001; HttpOnly; SameSite=Lax; Path=/

{"hello": "anna"}
$ curl -s -b /tmp/jar http://www.shop.example/api/me
{"user": "anna"}
```

`-c FILE` saves the cookies, `-b FILE` sends them (`Cookie: session=1001`). Without it, the answer is `401 please log in`. The cookie contains only a number. The server knows who belongs to it.

**Whoever has the cookie is you.** So there are flags:

| Flag | Protects against |
| --- | --- |
| **Secure** | Sending over http without encryption |
| **HttpOnly** | JavaScript that reads it (XSS) |
| **SameSite** | Other pages that make requests in your name (CSRF) |
| `Max-Age`, `Expires` | How long it lives. Without: until the browser closes |
| `Domain`, `Path` | Where it is sent |

**With or without `Domain`?** Without it, the cookie goes only to exactly the host that set it. With `Domain=example.com`, it goes to **all** subdomains, also to an old, badly protected one. So leave it out if you do not need it.

Our lab uses a simple number, so that you can see it. A real session number must be long and random.

The other way, without a memory at the server: a **token** (JWT) in the header `Authorization: Bearer ...`. It contains who you are, signed by the server.

**What stands inside a JWT?** `iss` = who made it, `sub` = about whom (the user), `aud` = for which API, `scope` = what is allowed, `exp` = until when (in seconds since 1970). Three rules for the API: check the **signature**. Check `exp`. Refuse a token whose `aud` is another API. And remember: everybody can **read** a JWT. It is only encoded, not encrypted.

**A private window (incognito)** only means: when you close it, history and cookies are gone **on this computer**. It does not hide you. The proxy and firewall of the company, the DNS log, the provider and the web site see the same as always.

### Caching

```scene
title The fastest answer is the one that nobody has to ask for
b laptop 0,0.5 "Browser"
c box 50,0.5 "Cache" "copies"
s server 100,0.5 "Server"
b -- c
c -- s
step The first visitor asks for the logo. The cache does not have it yet and fetches it. | b>c>s "logo?" | hi c
step It keeps a copy for the next ones. | s>c>b "logo" green | hi c
step The next thousand visitors get the copy. The server hears nothing of it. | c>b "logo (copy)" green | hi c
```

The fastest request is the one that is not made.

1. The server says: `Cache-Control: max-age=60`: "You may use this for 60 seconds without asking."
2. After that, the browser asks: "I have the version `"6b2b8e8e-1d"`. Is it still good?"

   ```console
   $ curl -s -i -H 'If-None-Match: "6b2b8e8e-1d"' http://www.shop.example/
   HTTP/1.1 304 Not Modified
   ```

   Only the headers come, no body.

| Value | Meaning |
| --- | --- |
| `max-age=60` | Good for 60 seconds |
| `no-cache` | You may store it, but **ask every time** |
| **`no-store`** | Never store it. For private data |
| `public`, `private` | Everybody may store it (also a CDN) / only the browser |
| `immutable` | Never changes. For files with a version in the name |

**The age of a copy:** an answer from a cache has the header `Age: 3000`: it has lain there for 3000 seconds. `s-maxage` is the same as `max-age`, but only for shared caches (CDN, proxy), and there it wins. With `max-age=300, s-maxage=3600`, the shared cache (CDN) uses the **second** number: 3600 - 3000 = still good for 600 seconds. The browser uses the first: for it, this copy is already too old.

**"I have changed the page, but nobody sees it"** is almost always a cache. The usual solution: files get their version in the name (`app.3f2a.js`), and may be stored forever. The HTML page itself gets `no-cache`.

**Compression:** the client says `Accept-Encoding: gzip`, the server answers compressed. In our lab, a text file of 18893 bytes became 4589. Pictures and videos are already compressed.

### Three versions of HTTP

```mermaid
flowchart TD
  subgraph h1["HTTP/1.1 over TCP"]
    a1["request 1, answer 1"] --> a2["request 2, answer 2"] --> a3["request 3, answer 3"]
  end
  subgraph h2["HTTP/2 over TCP"]
    b1["requests 1, 2, 3 at the same time,<br/>mixed in one connection"]
  end
  subgraph h3["HTTP/3 over QUIC (UDP)"]
    c1["the same, but a lost packet<br/>stops only its own stream"]
  end
```

| | HTTP/1.1 (1997) | HTTP/2 (2015) | HTTP/3 (2022) |
| --- | --- | --- | --- |
| Below | TCP | TCP | **QUIC over UDP 443** |
| Format | Text | Binary frames | Binary frames |
| At the same time | One after the other. Browsers open 6 connections | Many **streams** in one connection | Many streams |
| Headers | Repeated every time | Compressed (HPACK) | Compressed (QPACK) |
| Encryption | Optional | In practice always | **Always** (TLS 1.3 is built in) |
| One lost packet | Stops one connection | **Stops all streams** (TCP waits) | Stops only one stream |
| Start | TCP + TLS: 2 to 3 round trips | The same | **1 round trip**, or 0 at the second visit |
| Wi-Fi to mobile network | Broken | Broken | **Goes on** (the connection has a number and not an address) |

**Why UDP?** A completely new protocol beside TCP and UDP would be blocked by the routers and firewalls of the world, because they do not know it. UDP passes. And QUIC lives **inside the browser**, not in the operating system. So it can be improved with every browser update.

**Meaning, methods and codes are the same in all.** Only the packing is different. HTTP/2 looks like this:

```console
$ nghttp -nv http://www.shop.example/
[  0.105] send HEADERS frame <length=47, flags=0x05, stream_id=1>
          ; END_STREAM | END_HEADERS
          :method: GET
          :path: /
          :scheme: http
          :authority: www.shop.example
[  0.118] recv (stream_id=1) :status: 200
[  0.124] recv DATA frame <length=48, flags=0x01, stream_id=1>
```

The number in brackets is the time in seconds since the start. `flags` are switches: 0x01 END_STREAM ("that was all from me"), 0x04 END_HEADERS ("no more headers"), together 0x05. The data have 48 bytes and not 29 as with curl: `nghttp` says that it accepts compressed answers, and for such a tiny text the packing costs more than it saves.

(Shortened.) The first line of the request has become fields with a colon. `:authority` is the old `Host`. `stream_id=1`: the number of the conversation inside the connection.

How does the browser know that HTTP/3 exists? The server says in an answer: `Alt-Svc: h3=":443"`, or DNS says it (record type HTTPS). If the firewall blocks UDP 443, the browser quietly uses HTTP/2.

### Forward proxy and reverse proxy

```scene
title The same box, at two different ends
u person 0,0 "Staff"
f gear 33,0 "Forward proxy" "speaks for the user"
i internet 67,0 "Internet"
v person 33,1.4 "Customers"
r gear 67,1.4 "Reverse proxy" "speaks for the server"
s server 100,1.4 "Shop server"
u -- f
f -- i
v -- r
r -- s
```

| | **Forward proxy** | **Reverse proxy** |
| --- | --- | --- |
| Stands before | The **clients** | The **servers** |
| Who knows of it? | The client (configured) | Nobody outside. It **is** the server for them |
| For | Filters, logs, cache in companies | TLS, load balancing, cache, protection |
| Example | Squid, Zscaler | nginx, HAProxy, Cloudflare |

A **transparent proxy** is a forward proxy without configuration at the client. For encrypted pages, a company proxy must open the TLS and make its own certificates (**TLS inspection**). Many of them can do this only over TCP. HTTP/3 runs over UDP (QUIC) and would go past the check. So companies often block UDP 443. The browser then takes HTTP/2 over TCP, and the proxy can look inside again.

**How does HTTPS pass a proxy?** The browser says `CONNECT www.example.com:443`. The proxy opens a TCP connection to this place and from then on only passes bytes in both directions. The TLS runs between browser and server, **through** the proxy. So the proxy sees the name, the port, the time and the amount of data. It does not see the path and the content.

**Where do you set a proxy on the client?**

- **Windows 11:** *Settings*, *Network & internet*, *Proxy*. Three ways: *Automatically detect settings* (WPAD: the network says where), *Use setup script* (the address of a **PAC file**, a small script that decides for each address: proxy or direct), or *Manual* (address and port, and a list of exceptions).
- **macOS:** *System Settings*, *Network*, *Details*, *Proxies*. **Firefox** has its own setting under *Network Settings*. Chrome and Edge use the one of the system.
- **Linux:** the variables `http_proxy`, `https_proxy` and `no_proxy` in the shell. curl and many programs read them.
- Windows services use another setting: `netsh winhttp show proxy`, and `netsh winhttp reset proxy` removes it.

**`apt` does not read the setting of the browser.** Give it an own file, for example `/etc/apt/apt.conf.d/80proxy`, with the line `Acquire::http::Proxy "http://10.0.0.8:3128";`. The variables of your shell often do not help here, because `sudo` drops them.

**Set the proxy for Windows services:** `netsh winhttp set proxy proxy.corp.example:8080`.

**Is a proxy set?** `env | grep -i proxy` shows it. `unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY` removes it for this window (large and small letters are different variables). If it comes back at the next login, it stands in `~/.bashrc`, `/etc/environment` or, only for curl, `~/.curlrc`.

**What stands in such a setup script (PAC file)?** One small function that gets each address and answers with a way:

```text
function FindProxyForURL(url, host) {
  if (dnsDomainIs(host, ".shop.example")) return "DIRECT";
  return "PROXY proxy.shop.example:3128; DIRECT";
}
```

`DIRECT` = without a proxy. Several ways stand in order, with a semicolon: the second one only if the first does not answer. **If the file itself cannot be loaded,** browsers wait and then try to go direct, which the firewall may block. Test it: does the name of the server exist, does the PAC address open in the browser, does it work with the proxy typed in by hand?

**The typical fault:** ping and DNS work, other programs too, but **the browser has no internet** ("cannot connect to the proxy server"). Then a proxy is set that does not exist here: from the company network, or from **malware** that wants to read along. Look at the setting, switch it off. If it comes back by itself, search for malware. In a company, ask first: it may be right.

Our nginx is a reverse proxy:

```text
location /api/ {
  proxy_pass http://10.3.0.20:8000;
  proxy_read_timeout 3s;
  client_max_body_size 1m;
  proxy_set_header Host $host;
  proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  proxy_set_header X-Forwarded-Proto $scheme;
}
```

`proxy_set_header NAME VALUE` sets a header for the request to the application. The values are variables of nginx: `$host` the name that was asked for, `$proxy_add_x_forwarded_for` the old value of this header plus the address of the client, `$scheme` `http` or `https`.

- Everything that begins with `/api/` goes to the application. Everything else comes from files.
- `proxy_read_timeout`: after 3 seconds of silence, 504. `client_max_body_size`: bigger uploads get 413.
- **X-Forwarded-For**: without it, the application sees only the address of nginx. With it:

```console
$ curl -s http://www.shop.example/api/headers
{"Host": "www.shop.example", "X-Forwarded-For": "10.1.0.10", "X-Forwarded-Proto": "http", "Connection": "close", "User-Agent": "curl/8.18.0", "Accept": "*/*"}
```

A client can send this header itself and lie. So **believe it only from your own proxy**.

**The program behind nginx shows the wrong site?** By default, nginx sends the name from `proxy_pass` as `Host`, and not the one that the user typed. The program does not know this name and shows its default page. Add `proxy_set_header Host $host;`.

### APIs: REST and JSON

An **API** is a web page for programs. The usual style is **REST**: things have addresses, methods say what to do.

**Many APIs, one door.** An **API gateway** stands in front of all of them. It ends TLS, checks keys and tokens, limits the number of requests for each customer, sends each path to the right service, and writes the log. It protects only if the services cannot be reached **without** it.

| Do | Request |
| --- | --- |
| **C**reate | `POST /api/orders` |
| **R**ead | `GET /api/orders`, `GET /api/orders/2` |
| **U**pdate | `PUT` or `PATCH /api/orders/2` |
| **D**elete | `DELETE /api/orders/2` |

```console
$ curl -s -i -X POST -H 'Content-Type: application/json' -d '{"item":"switch","count":1}' http://www.shop.example/api/orders
HTTP/1.1 201 Created
Content-Type: application/json
Location: /api/orders/2

{"id": 2, "item": "switch", "count": 1}
```

`-X` method, `-H` a header, `-d` the body. (With `-d`, curl uses POST anyway.)

**JSON** is the usual format. CCNA asks you to read it:

```json
[
  {"id": 1, "item": "cable", "count": 3, "paid": true, "note": null}
]
```

- `{ }` an **object**: pairs of `"name": value`, separated by commas.
- `[ ]` an **array**: a list.
- Values: text in **double** quotes, number, `true`, `false`, `null`, object, array.
- No comma after the last entry. No comments.

`jq` (install it with `sudo apt install jq`) takes something out: `curl -s .../api/orders | jq '.[0].item'` gives `"cable"`. `.[0]` is the first entry (counting starts with 0).

Other styles: **gRPC** (binary, over HTTP/2, fast, between services), **GraphQL** (the client says exactly which fields it wants), **SOAP** (old, XML). **WebSocket**: starts as HTTP (`Upgrade: websocket`, answer `101`), then the connection stays open and both sides may send at any time. For chat and live prices.

**CORS:** JavaScript of `shop.example` may not read answers from `bank.example`, unless this one allows it with `Access-Control-Allow-Origin`. This is a rule of the **browser**. That is why "it works with curl, but not in the browser". 

**The question before (preflight):** for a simple GET, and also for a POST that looks like a normal web form, the browser sends the request at once and only holds back the answer. (So CORS does **not** stop such a POST from changing something. The server must protect itself.) For PUT, DELETE, JSON data or the header `Authorization`, it first sends an own request with the method **OPTIONS**: "May shop.example do a DELETE here?" The server must answer with `Access-Control-Allow-Origin`, `Access-Control-Allow-Methods` and `Access-Control-Allow-Headers`. If one does not fit, the real request is **never sent**. So in the log of the server, you see only OPTIONS.

### Security headers

| Header | Does |
| --- | --- |
| `Strict-Transport-Security` (HSTS) | "In the next year, talk to me only with https" |
| `Content-Security-Policy` | From where scripts may come |
| `X-Content-Type-Options: nosniff` | Do not guess the type |

### The access log

```console
10.1.0.10 - - [23/Dec/2026:09:04:28 +0000] "GET /list.txt HTTP/1.1" 206 10 "-" "curl/8.18.0"
```

Client address, two fields for a name (empty), time, request line, **status**, bytes of the body, from which page the user came (`Referer`, here none), program.

## Worked example

**Problem:** "The upload of photos in our shop fails for some customers: 'an error occurred'."

1. **What exactly?** In the browser: F12, tab **Network**, repeat the upload, click on the red line: `413 Request Entity Too Large`.

   (Our table calls it "Content Too Large". The text behind the number changed over the years. Only the **number** counts.)
2. **Who answers?** The body contains `nginx`. So the web server and not the application. The developers can find nothing in their log, because the request never arrives there.
3. **The log of nginx:**

   ```console
   client intended to send too large body: 2000000 bytes, client: 10.1.0.10, server: www.shop.example, request: "POST /api/orders HTTP/1.1"
   ```

4. **Why only some?** New phones make photos of 8 MB. The limit is 1 MB (`client_max_body_size 1m`).
5. **Repair:** `20m` in the location of the upload, not everywhere. Check: is there something in front with an own limit (CDN, load balancer)?
6. **Better error message** in the shop: "The photo is too big, at most 20 MB."

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. The picture is in the [mental model](#mental-model).

1. `sudo ./26-http/setup.sh`
2. `on client curl -v http://www.shop.example/`: name each line.
3. **By hand:** `on client nc www.shop.example 80`, type `GET / HTTP/1.1`, Enter, `Host: www.shop.example`, Enter, Enter. You can speak HTTP yourself.
4. **Another name, same address:** `on client curl -i -H 'Host: old.shop.example' http://10.2.0.80/`
5. **API:** read the orders, add one, read again.
6. **Cookie:** log in with `-c /tmp/jar`, then `/api/me` with and without `-b /tmp/jar`.
7. **Cache:** `curl -I` shows the ETag. Send it back with `If-None-Match`.
8. **Compression:** `on client curl -s -o /dev/null -w '%{size_download}\n' http://www.shop.example/list.txt`, and again with `-H 'Accept-Encoding: gzip'`.
9. **Errors:** `/api/slow`, `/api/error`, `/api/nothing`, and a big upload: `head -c 2000000 /dev/zero > /tmp/2m`, `on client curl -s -i --data-binary @/tmp/2m http://www.shop.example/api/orders`. After each one: `tail -1 /run/netlab/error.log`. Which of them are not in there, and why?

   <details>
   <summary>Answer</summary>

   `/api/error` and `/api/nothing` are not in there. The **application itself** answered with 500 and 404, and for nginx this is a normal answer that it passes on. `/api/slow` (504) and the big upload (413) are there: these answers were made by **nginx**. So the error log also tells you *who* answered.

   </details>

10. **HTTP/2:** `on client nghttp -nv http://www.shop.example/` (package `nghttp2-client`).
11. `sudo ./26-http/teardown.sh`

## Exercises

**Recall**

1. What is the difference between 401 and 403?
2. What does "idempotent" mean? Name one method that is not.
3. Why does a server need the Host header?

**Apply**

4. Which URL parts are sent to the server for `http://a.example/x?y=1#z`?
5. Take the value `count` of the second order out of the answer with `jq`.
6. In the lab: put `Cache-Control: no-store` on `/list.txt`. (A new `location = /list.txt { ... }` in `/run/netlab/nginx.conf`, then `sudo systemctl kill -s HUP netlab-nginx`.)

**Troubleshoot**

7. A page works with curl, but in the browser there is still the old version. What do you do?
8. 502 since the last update of the application. Name your first three commands.
9. All users have the same address in the log of the application. Why, and how do you repair it?

**Design**

10. An app sends an order and the connection breaks before the answer. How do you prevent double orders?
11. Which caching do you choose for: the start page, `logo.png`, `app.8c1f.js`, the account page?
12. The security team wants to block UDP 443 at the firewall. What are the consequences?

<details>
<summary>Solutions</summary>

1. 401: I do not know who you are, log in. 403: you may not, even if I know you.
2. Repeating has the same effect as doing it once. POST is not idempotent.
3. Many names share one address. Only the header tells which page is meant.
4. Host `a.example` (as a header), path and parameters `/x?y=1`. Not `#z`.
5. `curl -s http://www.shop.example/api/orders | jq '.[1].count'`.
6. ```text
   location = /list.txt {
     add_header Cache-Control "no-store";
   }
   ```
7. Reload without cache (Ctrl+Shift+R), look at the header `Cache-Control` and `Age`, check a CDN, a 301 that the browser remembers.
8. `systemctl status APP`, `ss -tlnp` on the application server (is it listening, on which port and address?), the error log of the web server.
9. They see the address of the proxy. The proxy must send `X-Forwarded-For`, and the application must read it, but only from this proxy.
10. The app makes an own number for the order and sends it along (`Idempotency-Key`). The server stores the number together with the result. If the same number comes again, it does nothing new and only sends the stored answer.
11. Start page: `no-cache` or some seconds. logo.png: one day. app.8c1f.js: one year, `immutable`. Account page: `no-store`.
12. Browsers use HTTP/2 over TCP. Everything works, a little slower on bad lines. The company proxy can inspect TCP easier.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./26-http/break.sh`. Three addresses, three faults. Say for each one first who is responsible, only from the answer.

<details>
<summary>Solution</summary>

1. `curl -i http://www.shop.example/api/orders`: **502** from nginx. Log: `connect() failed (111: Connection refused) while connecting to upstream ... upstream: "http://10.3.0.20:8080/api/orders"`. On the application: `on app ss -tln` shows port 8000. nginx asks 8080. Repair in `/run/netlab/nginx.conf`, then `sudo systemctl kill -s HUP netlab-nginx`.
2. `curl -L http://old.shop.example/`: `Maximum (50) redirects followed`. `curl -i` without `-L`: `Location: http://old.shop.example/`. It points to itself. Correct the `return 301` line to `http://www.shop.example$request_uri`.
3. `curl -i http://www.shop.example/list.txt`: **403**. Log: `open() "/run/netlab/html/list.txt" failed (13: Permission denied)`. `ls -l` shows `-rw-------`. nginx runs as an other user and may not read it. Repair: `sudo chmod 644 /run/netlab/html/list.txt`.

502: network and port behind. Redirect: configuration. 403: file rights. The error log named all but the second one, because for nginx, a redirect is not an error.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The web server answers 502. What do you check first?
- The browser of the user
+ Whether the application behind it runs and listens on the right port
- The DNS server
! Bad Gateway: no usable answer from behind.

? Which class of status codes shows a mistake of the client?
- 3xx
+ 4xx
- 5xx
! 5xx is the server.

? Which code means "take it from your cache, nothing has changed"?
= 304
! Not Modified.

? Which method is NOT idempotent?
- GET
- PUT
+ POST
! Sending twice can order twice.

? Which header tells the server which of its many pages is meant? Type the name.
~ host
! In HTTP/2 it is :authority.

? On which transport protocol does HTTP/3 run?
- TCP
+ UDP
- ICMP
! QUIC over UDP 443.

? Which cookie flag prevents that JavaScript reads the cookie?
~ httponly
! Secure is for encryption, SameSite against foreign pages.

? What does a reverse proxy stand in front of?
- The clients
+ The servers
- The DNS root
! The forward proxy stands before the clients.

? Which JSON is correct?
- {name: "r1"}
+ {"name": "r1", "ports": [1, 2]}
- {'name': 'r1'}
! Names in double quotes.

? `Cache-Control: no-cache` means:
- Never store
+ Store it, but ask before every use
- Store it forever
! Never store is no-store.
```

## Common mistakes

- **301 while testing.** The browser remembers it for a long time. Use 302 until everything is right.
- **Looking for a 502 in the log of the application.** The request never arrived.
- **Passwords in the URL.** They land in every log and in the history. Use the body or a header.
- **Testing without the Host header:** `curl http://10.2.0.80/` shows the first page of the server, maybe not yours. Better: `curl --resolve www.shop.example:80:10.2.0.80 http://www.shop.example/`.
- **`no-cache` for private data.** You mean `no-store`.

## In production

- **Kubernetes:** an Ingress or Gateway is a reverse proxy. 503 there usually means: no healthy Pod behind the service.
- **Clouds:** the AWS load balancer writes 502, 503, 504 itself, and has a metric for "error from me" and "error from behind".
- **CDN:** headers such as `Age` and `X-Cache: HIT` show whether the answer comes from the cache.
- **Timeouts in a chain** must become smaller from outside to inside: the browser waits longest, the database shortest. Otherwise, requests run on for which nobody is waiting any more.

## Oral questions

1. *What is in an HTTP request and in an answer?* Strong answer: line, headers, empty line, body, with examples. ([Request and answer](#request-and-answer))
2. *500, 502, 503, 504: who is responsible?* Strong answer: program; gateway with no answer; nobody healthy or overload; too slow; how to see who answered. ([Status codes](#status-codes))
3. *HTTP forgets everything. How does a login work?* Strong answer: cookie, session, flags, token. ([Cookies](#cookies-and-sessions))
4. *What is new in HTTP/2 and in HTTP/3?* Strong answer: streams, binary, compression; QUIC, no waiting for all, faster start, changing networks. ([Three versions](#three-versions-of-http))
5. *Users do not see your new page. Why?* Strong answer: browser cache, CDN, DNS, 301, version in the file name. ([Caching](#caching))

## Cheat sheet

| Task | curl |
| --- | --- |
| Everything | `curl -v URL` |
| Headers and body, only headers | `curl -i URL`, `curl -I URL` |
| Follow redirects | `curl -L URL` |
| Send JSON | `curl -X POST -H 'Content-Type: application/json' -d '{...}' URL` |
| Token | `curl -H 'Authorization: Bearer ...' URL` |
| Another server for the name | `curl --resolve NAME:PORT:ADDRESS URL` |
| Only the code | `curl -s -o /dev/null -w '%{http_code}\n' URL` |

200 good, 301 moved, 304 cache, 400 nonsense, 401 who, 403 may not, 404 not there, 429 too often, 500 program, 502 dead behind, 503 nobody free, 504 too slow.

## Primary sources

- [RFC 9110: HTTP](https://www.rfc-editor.org/rfc/rfc9110), [RFC 9111: caching](https://www.rfc-editor.org/rfc/rfc9111), [RFC 9113: HTTP/2](https://www.rfc-editor.org/rfc/rfc9113), [RFC 9114: HTTP/3](https://www.rfc-editor.org/rfc/rfc9114), [RFC 9000: QUIC](https://www.rfc-editor.org/rfc/rfc9000)
- [MDN: HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP), [nginx: proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html), [curl manual](https://curl.se/docs/manpage.html)

```next
You can read the language of the web, and one digit tells you who is guilty.
But did you notice something? **Everything** was readable: the page, the ticket, the password. For everybody on the way, also for the guest at table five. How can two strangers agree on a secret while everybody is listening?
/networking/27-tls/ | TLS
```
