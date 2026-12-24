---
title: Load balancing
description: Layer 4 and layer 7 balancing, algorithms, health checks, sticky sessions, draining, high availability, CDN, and reading HAProxy.
sidebar:
  label: Load balancing
  order: 29
---

*Tested on Ubuntu 26.04.1 LTS with HAProxy 3.2.*

```story
You update the shop server at 11 in the morning, during the largest rush of the week. You switch it off, install, switch it on again.
Not one customer notices anything. Mira watches you with her mouth open. "How?" You grin. "There are three of them. And one very attentive lady at the entrance."
```

```guess
? You have three servers. Each one fails 1% of the time. If one is enough to serve everybody, how often is the shop completely dead?
- 3% of the time
- 1% of the time
+ About one millionth of the time
! 1% of 1% of 1%. That is, if they fail independently of each other. Not one better server gives you this, but three normal ones do.
```

## The basics first

### The lady at the entrance

A supermarket with one queue and several cash desks. At the front stands somebody who says: "Desk 2, please." This is a **load balancer**.

```scene
title Everybody knows only one address
u person 0,0.9 "Customers"
l balancer 40,0.9 "Load balancer" "203.0.113.10"
a server 95,0 "Server 1"
b server 95,1 "Server 2"
c server 95,2 "Server 3"
u -- l
l -- a
l -- b
l -- c
step The first customer comes. "Server 1, please." | u>l>a "customer 1" | hi a
step The second one goes to server 2. | u>l>b "customer 2" green | hi b
step The third one goes to server 3. And then it begins again with 1. This is called **round robin**. | u>l>c "customer 3" purple | hi c
```

The customers do not know that there are three servers. They know only the address of the entrance.

### "Are you still there?"

What if server 2 has died? A stupid entrance would go on sending every third customer into nothing. So it asks every few seconds:

```scene
title The health check
l balancer 5,0.9 "Load balancer"
a server 95,0 "Server 1"
b server 95,1 "Server 2" "" red
c server 95,2 "Server 3"
l -- a
l -x b
l -- c
step "Are you well?" Server 1 and 3 answer: "200, fine." Server 2 is silent. | a>l "200" green ; c>l "200" green | hi a,c
step After three missing answers, server 2 is taken off the list. | | hi l
step All customers go to the other two. Nobody sees an error. | l>a "customers" ; l>c "customers" | hi a,c
step When server 2 answers again, it comes back by itself. | | hi b
```

**The question must be a good one.** "Is your power on?" is too easy. A better one: "Can you really open the shop page?" There are servers that answer politely and cannot do their work.

```guess
? The database is broken. All three servers say in the health check: "I am not well." What does a strict load balancer do?
- It repairs the database
+ It takes **all** servers off the list, and the shop is completely gone
! So think well about what the check asks. A page without the search function is better than no page.
```

### The basket problem

Asha puts coffee into her basket. This was on server 1. With the next click, she lands on server 2. The basket is empty!

Two solutions:

```cards
person | Always the same desk | The entrance remembers: "Asha goes to server 1." Quick, but if server 1 dies, the basket is gone. (**Sticky session**)
db | The basket in the middle | All servers put the baskets into one common database. More work, but really good.
```

### Update without an interruption

Now you can do the trick from the beginning: tell the entrance, "nobody new to server 1". Those who are there may finish. After some minutes, it is empty. Update it. Put it back. Then the next one. This is called **draining**.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Firewalls and ACLs](/networking/30-firewalls-and-acls/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

Your shop runs on one server. On Black Friday, ten times as many people come, and it dies. A bigger server? Expensive, and if **it** dies, everything is dead too. Better: five small ones, and somebody in front who divides the visitors. If one server fails, the other four go on, and nobody notices.

This somebody is the **load balancer**. It stands in front of almost every bigger page in the world. If it is configured wrongly, it does the opposite: it sends every fifth visitor to the dead server, with great reliability.

## Objectives

After this page you can:

- explain the difference between layer 4 and layer 7
- choose an algorithm and say why
- set up health checks that really notice a sick server
- handle sessions and TLS behind a load balancer
- take a server out of service without broken connections
- read the log and the statistics of HAProxy
- explain CDN and global load balancing

## Prerequisites

- [HTTP](/networking/26-http/)
- [TLS](/networking/27-tls/)
- [Gateway redundancy](/networking/16-gateway-redundancy/)

## Mental model

A **supermarket with one queue and five cash desks**. At the front stands a person who says: "Desk 3, please."

- She looks who has time (**algorithm**).
- She looks if the cashier is still there and not asleep (**health check**).
- If desk 2 closes, she sends nobody there any more, but those who are already there are served to the end (**draining**).
- Somebody who has left his half-full basket at desk 4 must go back to desk 4 (**sticky session**). It would be better if the basket stood in the middle, for all desks.

```mermaid
flowchart LR
  client["client<br/>10.1.0.10"] --> lb["lb: HAProxy<br/>10.1.0.80<br/>(VIP)"]
  lb --> web1["web1"]
  lb --> web2["web2"]
  lb --> web3["web3"]
  lb -->|"/api/"| api1["api1"]
  lb -->|"/api/"| api2["api2"]
```

The users know only one address, the **VIP** (virtual IP).

## In depth

### Layer 4 or layer 7

```boxes
title How far does the lady look?
row Layer 4: she sees only the envelope
seg address | yes | green
seg port | yes | green
seg page | no | gray
seg cookie | no | gray
row Layer 7: she opens the letter
seg address | yes | green
seg port | yes | green
seg page | /images to the picture servers | blue
seg cookie | Asha to server 1 | blue
```

| | **Layer 4** (transport) | **Layer 7** (application) |
| --- | --- | --- |
| Looks at | Address and port | Host, path, headers, cookies |
| Is like | "This letter goes to house 3", without opening it | Opens the letter, reads it, then decides |
| Can do | Any TCP or UDP: databases, mail, games | Rules such as "`/api/` goes there", change headers, cache, WAF |
| TLS | Passes it through | Must decrypt it |
| Speed | Very fast | More work per request |
| Unit of distribution | A **connection** | A single **request** |
| Examples | AWS NLB, IPVS, `mode tcp` | AWS ALB, nginx, `mode http` |

The unit is important: with HTTP/2 and gRPC, one connection carries thousands of requests. A layer 4 balancer sends them **all** to the same server. Then one server sweats, and four sleep. For gRPC, you need layer 7.

### How the packet gets to the server

| Way | What happens | Consequence |
| --- | --- | --- |
| **Proxy** | Two separate TCP connections: client to balancer, balancer to server | The server sees the address of the balancer. Needs `X-Forwarded-For` or the **PROXY protocol** |
| **NAT** | The balancer changes the target address | The answers must go back through the balancer: it is the default gateway |
| **DSR** (direct server return) | The server answers directly to the client | Very fast for video, complicated to set up |

**The PROXY protocol in one picture:** the balancer writes one short line at the very start of the TCP connection, before the data: "the real sender is 203.0.113.9, port 51000". So it works also for things that are not HTTP. Two rules: both sides must have it switched on (otherwise the server takes this line for broken data), and the server believes it **only** from the balancer. Otherwise, anybody can invent a sender.

**How DSR works:** the balancer changes only the **MAC address** and gives the packet to a server. The packet still has the address of the balancer (VIP) as its target. So each server must have the VIP, too, on its loopback, otherwise it throws the packet away. But it must **never answer ARP** for it. Otherwise, the router sends everything directly to one server.

In the lab, both ways of seeing the client:

```console
$ curl http://10.1.0.80/
hello from web1, you are 10.1.0.10
$ curl http://10.1.0.80:8080/
hello from web1, you are 10.2.0.1
```

Port 80 is layer 7, and HAProxy writes the header `X-Forwarded-For` (`option forwardfor`). Port 8080 is layer 4. There is no header, and the server sees the balancer.

### Algorithms

| Name | Idea | Good for |
| --- | --- | --- |
| **Round robin** | One after the other: 1, 2, 3, 1, 2, 3 | Equal servers, short requests |
| **Weighted** round robin | The big server gets twice as many | Different servers; trying a new version with 5 % |
| **Least connections** | Who has the fewest open connections? | Long requests, WebSocket, databases |
| **Source hash** | Calculated from the client address: always the same server | Layer 4 with memory. Bad if many come from behind one NAT |
| URL hash | The same page always to the same server | Caches |
| Least response time | Who answers the fastest? | Careful: a broken server answers errors **very** fast |
| Random of two | Take two at random, choose the better | Very many balancers |

**A fresh server and "least connections" is a dangerous pair.** The server has just started and has 0 connections. So it gets **all** new ones at once and falls over. **Slow start** (warm-up) gives it its share only step by step, for example over 60 seconds.

If a hash is used and a server disappears, a simple calculation would move almost all clients. **Consistent hashing** moves only those of the missing server. In numbers: from 4 to 5 servers, `hash modulo` gives about 80 % of the clients another server, and all caches begin cold. With consistent hashing, it is about 20 %.

### Health checks: the heart of it

| Kind | Checks | Does not notice |
| --- | --- | --- |
| **Layer 4** | Does the TCP handshake work? | The program runs but answers only errors |
| **Layer 7** | `GET /health` gives 200? | What `/health` does not test |
| **Passive** | Watches the real requests: 5 errors in a row, out | Costs real users some errors |

HAProxy has two sides: the **frontend** is the door for the clients, the **backend** the group of servers. Before that, settings for all:

```text
defaults
  mode http
  timeout connect 2s
  timeout client 30s
  timeout server 10s

frontend shop
  bind 10.1.0.80:80
  option forwardfor
  use_backend api if { path_beg /api/ }
  default_backend web
```

- `mode http`: layer 7. `mode tcp` would be layer 4.
- `timeout connect`: how long the TCP connection to a server may take. `timeout server`: how long a server may be silent. `timeout client`: the same for the client.
- `bind`: on which address and port the door is.
- `option forwardfor`: writes the address of the client into `X-Forwarded-For`.
- `use_backend api if { path_beg /api/ }`: if the path begins with `/api/`, take the group `api`. The condition stands in curly brackets. `{ hdr(host) -i blog.shop.example }` would ask for the name (`-i`: large and small letters are the same).
- `default_backend web`: everything else.

**Rare errors without a reason, some per thousand?** Look at the idle times. A connection is kept open and used again. The balancer closes it after 60 silent seconds, and in the **same moment**, the client sends a new request into it. Answer: a reset. The rule: **who sends the requests must give up first.** So the client has the shortest idle time, the balancer a longer one, the server behind it the longest. For example 50, 60 and 75 seconds.

`listen` is a third word: door and group in one block, handy for simple TCP services.

```text
backend web
  balance roundrobin
  option httpchk GET /health
  default-server check inter 1s fall 2 rise 2
  server web1 10.2.0.11:8000
  server web2 10.2.0.12:8000
  server web3 10.2.0.13:8000
```

- `option httpchk GET /health`: ask this address. Without this line, `check` does **only** the TCP handshake.
- `inter 1s`: every second. `fall 2`: after 2 errors out. `rise 2`: after 2 good ones in again.
- **Time until it is out:** a check begins every `inter`. If a server refuses at once, it is out after about interval × fall = 2 seconds. If it **hangs**, the last check also waits for its time limit: **interval × fall + time limit**. In this time, users see errors.

When web2 gets sick:

```console
Server web/web2 is DOWN, reason: Layer7 wrong status, code: 500, info: "Internal Server Error", check duration: 11ms. 2 active and 0 backup servers left. 0 sessions active, 0 requeued, 0 remaining in queue.
```

Name of the backend and of the server, reason, code, duration, how many are left, and what happened to the running requests.

**nginx can do this, too** (typical form, not run by us):

```text
upstream web {
    server 10.3.0.11 weight=2;
    server 10.3.0.12 max_fails=3 fail_timeout=30s;
    server 10.3.0.13 backup;
}
```

`weight=2`: twice as many requests. `max_fails=3 fail_timeout=30s`: after three failed tries within 30 seconds, leave this server out for 30 seconds. `backup`: use it only when all the others are down. Below, in the `location`, stands `proxy_pass http://web;`.

**What should `/health` test?** This is a question for experts.

- Too little ("I am here"): a server without a database connection gets visitors.
- **Too much** (checks the database, the mail server, a foreign API): the database has a short problem, **all** servers say "I am sick", the balancer throws all of them out, and a small problem becomes a total outage.

The rule: test only what **this one** server can have on its own. Many systems have two: **liveness** (restart me if I hang) and **readiness** (send me visitors or not). And some balancers have a **panic mode**: if more than half are sick, they do not believe it and use all.

### Read HAProxy

The state of all servers:

```console
$ echo "show stat" | sudo socat - /run/netlab/haproxy.sock | cut -d, -f1,2,5,8,18,19,37
# pxname,svname,scur,stot,status,weight,check_status
shop,FRONTEND,0,5,OPEN,,
web,web1,0,2,UP,1,L7OK
web,web2,0,1,UP,1,L7OK
web,web3,0,1,UP,1,L7OK
web,BACKEND,0,4,UP,3,
api,api1,0,0,UP,1,L7OK
api,api2,0,1,UP,1,L7OK
api,BACKEND,0,1,UP,2,
```

HAProxy listens on a file (socket), and `socat` sends the command there. The output has about 100 columns, `cut` takes seven: name of the group (proxy), server, connections now, total, state, weight, result of the last check. `L7OK`: the page answered well. `L4OK`: only TCP was tested. **FRONTEND** is the outside with address and port, **BACKEND** the group of servers.

One line of the log:

```console
10.1.0.10:39884 [23/Dec/2026:09:07:23.839] shop web/web3 0/0/3/9/12 500 155 - - ---- 1/1/0/0/0 0/0 "GET / HTTP/1.1"
```

| Part | Meaning |
| --- | --- |
| `10.1.0.10:39884` | The client |
| `[...]` | Time of arrival |
| `shop web/web3` | Frontend, backend/**server** |
| **`0/0/3/9/12`** | Times in ms: reading the request / waiting in the queue / **connect to the server** / **waiting for its answer** / total. `-1`: did not get that far |
| `500 155` | Status and bytes |
| `- -` | Cookies, if configured |
| **`----`** | **How it ended.** Four dashes = normal |
| `1/1/0/0/0` | Connections: total, frontend, backend, server, repeats |
| `0/0` | Queues of server and backend |

The four letters are worth gold. The first says **who** ended it, the second **in which phase**:

- **First letter, who?** `S` server, `C` client, `P` the proxy itself. **Large letter:** it broke off. **Small letter** (`s`, `c`): its time was over.
- **Second letter, when?** `R` while reading the request, `Q` in the queue, `C` while connecting to the server, `H` waiting for the head of the answer, `D` in the data.
- Letters 3 and 4 are about cookies.

So `sH` = server, time over, waiting for the head. The most frequent:

| Letters | Meaning |
| --- | --- |
| `SC` | The server did not accept the connection, or there is none |
| `sH` | The server was too slow with the head of the answer (gives 504) |
| `SD` | The server broke off in the middle of the data |
| `cD` | The client was silent too long, in the middle of the data |
| `CD` | The client broke off, for example closed the browser |
| `PR` | The proxy itself refused |

And if all servers are out:

```console
shop api/<NOSRV> 0/-1/-1/-1/0 503 217 - - SC-- 1/1/0/0/0 0/0 "GET /api/ HTTP/1.1"
```

`<NOSRV>`: no server chosen. The user gets **503**.

### Sessions

The user logs in at web1. The next request lands at web2, which does not know him: "Please log in." Three solutions, from bad to good:

1. **Sticky by address** (source hash): bad for phones and companies.
2. **Sticky by cookie:** the balancer sets an own cookie with the name of the server (`cookie SRV insert indirect nocache`). Works, but if this server dies, the login is gone. And the load is divided unequally.
3. **Servers without a memory** (stateless): the session lies in a common store (Redis, database) or in a signed token. Then every server is equal. **This is the goal.**

### Take a server out without errors: draining

```console
$ echo "set server web/web1 state drain" | sudo socat - /run/netlab/haproxy.sock
```

**drain**: no new visitors, but the running ones go on to the end. Then update the server, and `state ready`. One after the other: a **rolling update**. The program itself must also help: at the signal to stop, first report "not ready", then finish the open requests, then end.

Other ways to bring a new version:

| | How |
| --- | --- |
| **Rolling** | One server after the other |
| **Blue/green** | A complete second set. Switch over at once, and back at once if needed |
| **Canary** | 5 % of the visitors get the new one. Watch the errors, then more |

**Do not forget the database.** During such a change, the old and the new version work with the **same** database. So a change of its tables must fit **both**. For example, first only add the new column, and remove the old one only weeks later. Otherwise the old version fails, and you cannot go back.

### TLS

- **Termination:** the balancer has the certificate. Behind it, http or new TLS.
- **Passthrough:** `mode tcp`, choice by the SNI only.

With termination, the application must know that outside is https: `X-Forwarded-Proto: https`. Otherwise there are redirect loops.

### Protection of the servers

- **Limit per server** (`maxconn`): the rest waits in the queue of the balancer. 200 fast requests one after the other are better than 2000 slow ones at once.
- **Retry** at another server: only for idempotent requests.
- **Rate limit** per client: 429.
- **Circuit breaker:** after many errors, do not ask for some seconds at all, so that the sick server can recover.

### And if the load balancer dies?

It is now the single point of failure. So two of them:

- **Active-passive:** both share the VIP with VRRP (`keepalived`), as on the page [Gateway redundancy](/networking/16-gateway-redundancy/). The health check there must test HAProxy and not only the machine.
- **Active-active:** both have an own address, DNS gives out both. Or the router spreads the traffic over many with ECMP and BGP.

**A third balancer joins, and connections break?** The router now divides the traffic by three and not by two. So some running connections land at a balancer that does not know them. Cures: a router with *resilient hashing*, which moves as few connections as possible. The same **consistent hash** on all balancers, so that each one picks the same server. Or balancers that share their tables.

### Around the world

| | How | Weakness |
| --- | --- | --- |
| **DNS** (GSLB) | The name server answers with the nearest healthy place | Caches: the change is slow |
| **Anycast** | One address in many places, [BGP](/networking/17-bgp/#anycast) leads to the nearest | Needs own addresses and AS |
| **CDN** (content delivery network) | A company with hundreds of places. Stores copies near the users, ends TLS there, catches attacks | You must control the cache; another company sees your data |

**DNS does not see the user.** It sees the resolver that asks for him. If an office in Nairobi uses a resolver in Frankfurt, it gets the servers in Frankfurt. Cures: a resolver near the users, or one that sends a part of the user's address along (**EDNS Client Subnet**: a better choice, but less privacy, and the cache helps less), or a CDN with anycast.

**Why is nearly nothing in the cache?** The CDN stores each copy under a name, the **cache key**: normally host, path and the whole text behind the `?`. So `/shoes?utm_source=mail` and `/shoes?utm_source=ad` are two different things, and each is fetched again, although the page is the same. Tell the CDN to ignore such words.

**How good is the cache?** The **hit ratio** is the share of requests that the CDN answers itself. Your own server gets the rest: requests × (1 − hit ratio). Now look closely: the ratio falls from 94 % to 88 %. This sounds like little. But the rest grows from 6 % to 12 %, so your server has **twice** the work.

**The page is changed, but people see the old one.** Delete the stored copy at all places at once (**purge** or invalidate). The next request fetches the new page.

**One address, two languages:** the header `Vary: Accept-Language` in the answer tells the cache: "keep one copy for **each** value of this request header". Without it, a visitor from Spain gets the German page that somebody else asked for before. Not every CDN obeys this by itself: at Cloudflare, you must switch it on with a cache rule. So test it.

**When a CDN does not help much:** a shopping basket, an account page, a live price. These are different for each user, so they cannot be stored.

**Hide the real server.** The CDN catches attacks only if they go **through** it. Attackers search for the address of your real server (**origin**): in old DNS records, in other names of the domain, in mail headers, in certificate logs. So: a **new address** after moving to the CDN, and a firewall that lets in only the addresses of the CDN. Better still, a proof with a certificate (mTLS), or a tunnel from inside to outside.

**A link that works only for a while: the signed URL.** The film is only for paying customers, but it lies at the CDN. The application makes a link with an **end time** and a **signature** over path and time. The CDN checks both. Whoever changes the time in the link destroys the signature. And they cannot make a new one, because the secret key for signing is only in the application.

**The stampede:** the front page runs out in the cache, and in this second 5000 requests go to your server together. Remedies: only **one** request fetches it and the others wait (*request collapsing*). Or the old copy is still given while the new one comes (`stale-while-revalidate`). Or the lifetimes differ a little at random.

**And if your server is dead?** `stale-if-error=86400` allows the cache to give out the old copy for one more day if the origin answers with errors. Without it, the visitors see an error as soon as `max-age` is over. (`stale-while-revalidate` hides only the short pause while a new copy is fetched.)

## Worked example

**Problem:** "Every day at about 10, the shop is dead for three minutes. Then it works again. The servers have hardly any load."

1. **The log of HAProxy** at that time: `web/<NOSRV> ... 503 ... SC--`. No server was available.
2. **Why?** A bit earlier: three lines `Server web/webN is DOWN, reason: Layer7 timeout`, within two seconds. All at once: so it is not the servers but something common.
3. **What does `/health` do?** It runs a query over the whole order table. At 10, the daily report runs in the database, and the query takes 6 seconds. The limit of the check is 2.
4. The shop itself was fine: the pages of the products come from the cache.
5. **Repair:** `/health` tests only the own process and one short `SELECT 1` with an own time limit. An own check for the database goes to the monitoring, not to the balancer.
6. **Remember:** the check was more fragile than the thing that it checked.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. The picture is in the [mental model](#mental-model).

1. `sudo ./29-load-balancing/setup.sh`
2. `for i in 1 2 3 4 5 6; do on client curl http://10.1.0.80/; done`: round robin.
3. `on client curl http://10.1.0.80/api/` and `on client curl http://10.1.0.80:8080/` (several times). What is different?
4. **State:** the `show stat` command from above.
5. **A server gets sick:** `sudo touch /run/netlab/sick-web2`. Its pages now give 500. Wait 3 seconds, ask six times. Then the log: `journalctl -u netlab-haproxy -o cat | grep DOWN`. Make it healthy: `sudo rm /run/netlab/sick-web2`.
6. **A server dies:** `sudo systemctl stop netlab-web3`. How long do you see errors, if you ask all the time?
7. **Drain:** set web1 to drain, then ask. Then `ready`.
8. **Least connections:** start four slow ones at the same time: `for i in 1 2 3 4; do on client curl -s http://10.1.0.80/api/slow & done; wait`. Who answered how often?
9. `sudo ./29-load-balancing/teardown.sh`

## Exercises

**Recall**

1. Name one thing that layer 7 can do and layer 4 cannot.
2. What is the difference between "drain" and "switch off"?
3. Why does the server not see the address of the client behind a proxy?

**Apply**

4. Check every 5 s, `fall 3`, limit of a check 2 s. How long does a dead server get visitors at most?
5. Write a rule for HAProxy: the host `blog.shop.example` goes to the backend `blog`. (Hint: `{ hdr(host) -i NAME }`, with the pattern of `use_backend` above.)
6. In the lab, give web1 the weight 3. (`set server web/web1 weight 3` over the socket.) Ask ten times and count.

**Troubleshoot**

7. Users are logged out again and again, but only since the second server exists. Why?
8. The log shows `0/0/1/10001/10001 504 ... sH--`. What happened?
9. One of three servers has 80 % of the load. gRPC is spoken. Why?

**Design**

10. Which health check do you give a server for: web page, PostgreSQL, SMTP?
11. A load balancer in one data centre, users in Asia and Europe. Two suggestions?
12. You have 4 servers, each one can carry 500 requests per second. How many may you promise, if one is allowed to fail?

<details>
<summary>Solutions</summary>

1. Decide by path, host, cookie, change headers, answer itself.
2. Drain: running requests finish, only new ones go elsewhere. Switched off: they break.
3. The proxy opens its own TCP connection. Its address is the source.
4. Checks begin at 5, 10 and 15 seconds after the last good one. The last one waits 2 seconds: 3 × 5 + 2 = 17 seconds in the worst case.
5. `use_backend blog if { hdr(host) -i blog.shop.example }`.
6. `echo "set server web/web1 weight 3" | sudo socat - /run/netlab/haproxy.sock`. Of ten requests, six go to web1.
7. The session is in the memory of one server. Common store, or sticky for the time being.
8. Connected after 1 ms, then the server did not answer for 10 seconds, the time limit. The program is slow: its log, the database.
9. Layer 4 with one long connection per client. Use layer 7 for gRPC, or balance in the client.
10. Web: `GET /health` with 200. PostgreSQL: a login check, and "am I the primary?". SMTP: wait for `220`.
11. CDN in front; or a second place in Asia with GSLB or anycast.
12. Three must carry everything: 1500, better 1200 with a reserve. (N+1.)

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./29-load-balancing/break.sh`.

**What the users report:** (1) "Every third click shows 'database error'." (2) "http://10.1.0.80/api/ always shows 503." Before, somebody "cleaned up" the configuration.

<details>
<summary>Solution</summary>

1. Six requests: always web3 gives `web3: database error`. The balancer sends visitors to a sick server. `show stat`: `web,web3,...,UP,1,L4OK`. **L4OK**: only TCP is tested. In `/run/netlab/haproxy.cfg`, the line `option httpchk GET /health` is missing in `backend web`. Add it, and load the configuration again:

   ```text
   sudo systemctl kill -s USR2 --kill-whom=main netlab-haproxy
   ```

   (HAProxy reads its file again at the signal USR2, not HUP. Only its main process understands it, therefore `--kill-whom=main`.)

   After 3 seconds, web3 is DOWN, and the users see no more errors. **Then** repair web3 itself (`sudo rm /run/netlab/sick-web3`).
2. The log: `api/<NOSRV> ... 503 ... SC--`. All API servers are out. `journalctl -u netlab-haproxy -o cat | grep api`: `Server api/api1 is DOWN, reason: Layer7 wrong status, code: 404`. The servers are alive, but the check asks for a page that does not exist: `GET /healthz`. Correct it to `/health`, load again.

One check too weak, one too strict. Both are faults of the check, not of the servers.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You want `/images/` to go to other servers than the rest. Which kind of balancer do you need?
- Layer 4
+ Layer 7
- A DNS server
! Only layer 7 sees the path.

? A server answers only errors, but still gets visitors. What is probably wrong?
+ The health check tests only the TCP port
- The algorithm is round robin
- TLS is missing
! Use a check on a real page.

? Which algorithm fits long connections of different length?
- Round robin
+ Least connections
- Source hash
! It looks at who is busy at the moment.

? How do you call the one address that the users know? Type the abbreviation.
~ vip
! Virtual IP.

? What does "draining" mean?
- Deleting the logs
+ No new visitors, running ones finish
- Cutting all connections
! For updates without errors.

? In which header does the proxy write the address of the client? Type the name.
~ x-forwarded-for
! Believe it only from your own proxy.

? All servers are out of service. Which code does the user get?
- 404
- 500
+ 503
! Service Unavailable.

? Why is a health check that tests the database dangerous?
- It is too fast
+ A short database problem throws all servers out at the same time
- It needs TLS
! The check must not be more fragile than the service.

? What is the best solution for logins with many servers?
- Sticky by source address
+ A common session store or tokens, so that all servers are equal
- Only one server
! Then any server can fail.

? 5 % of the visitors get the new version first. What is this called?
- Blue/green
+ Canary
- Failover
! Like the bird in the mine.
```

## Common mistakes

- **Believing in the balancer without testing a failure.** Switch off a server on purpose.
- **Health checks that are too deep or too flat.**
- **Forgetting the second balancer.**
- **Different versions or clocks on the servers.** Then faults appear "sometimes".
- **Counting on 100 % load.** If one fails, the others must have room.
- **Timeouts:** the balancer gives up after 60 s, the server works on for 5 minutes.

## In production

- **Clouds:** ALB (layer 7) and NLB (layer 4) at AWS, Application Gateway and Load Balancer at Azure, Cloud Load Balancing at Google. "Target group" = backend.
- **Kubernetes:** a Service is a layer 4 balancer on every node. Ingress and Gateway are layer 7. The readiness probe is the health check.
- **Service mesh:** a small proxy (Envoy) beside every program balances on the side of the client.
- **Databases:** never simply round robin: only the primary may write.

## Oral questions

1. *Layer 4 or layer 7: how do you decide?* Strong answer: what must it see, TLS, speed, unit connection or request, gRPC. ([Layer 4 or layer 7](#layer-4-or-layer-7))
2. *How would you design a health check?* Strong answer: real page, only own faults, time until out, readiness, danger of throwing all out. ([Health checks](#health-checks-the-heart-of-it))
3. *How do you update ten servers in the middle of the day?* Strong answer: drain, one by one, check, canary, way back. ([Draining](#take-a-server-out-without-errors-draining))
4. *Users lose their login. What could it be?* Strong answer: session memory, sticky, common store. ([Sessions](#sessions))
5. *Is the load balancer not itself a single point of failure?* Strong answer: yes, VRRP, DNS, anycast, more zones. ([And if the load balancer dies?](#and-if-the-load-balancer-dies))

## Cheat sheet

| HAProxy | Meaning |
| --- | --- |
| `frontend`, `backend`, `listen` | Outside, servers, both in one |
| `balance roundrobin`, `leastconn`, `source` | Algorithm |
| `option httpchk GET /health` | Layer 7 check |
| `check inter 1s fall 2 rise 2` | How often, when out, when in |
| `option forwardfor` | X-Forwarded-For |
| `haproxy -c -f FILE` | Check the configuration |
| `show stat`, `set server B/S state drain`, `ready` | Over the socket |

| State in the log | |
| --- | --- |
| `----` | Good |
| `SC--` | No server or connection refused |
| `sH--` | Server too slow, 504 |
| `<NOSRV>` | All out, 503 |

## Primary sources

- [HAProxy: configuration manual](https://docs.haproxy.org/3.2/configuration.html), [log format and end states](https://docs.haproxy.org/3.2/configuration.html#8.5)
- [nginx: load balancing](https://nginx.org/en/docs/http/load_balancing.html)
- [Google SRE book: load balancing](https://sre.google/sre-book/load-balancing-frontend/), [AWS: health checks](https://aws.amazon.com/builders-library/implementing-health-checks/)

```next
You can take a server away in the middle of the day, and nobody notices.
But a famous shop has famous enemies. In last night's log are 40 000 login attempts for the user "admin", from all over the world. The doors are open to everybody. You need somebody with strong arms and a list.
/networking/30-firewalls-and-acls/ | Firewalls and ACLs
```
