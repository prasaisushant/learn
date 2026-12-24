---
title: Node.js in production
description: Heap limits, memory leaks, a blocked event loop, CPU profiles, worker threads, several processes, clean stops, and load balancers.
sidebar:
  order: 10
---

*Tested with Node.js 24.24 in Docker 29.10 on Linux with 4 CPUs.*

```story
Saturday, 11:40. The order service of the market ends with 40 lines of text. One of them says: `JavaScript heap out of memory`.
"Buy more memory," says Mira. You look at the server. It has 16 GB, and 12 of them are free.
At 14:20 it happens again. "So it is not the server," says Lena slowly. "It is something inside. It eats, and never brings back the plates."
```

```guess
? A Node.js service runs on a machine with 16 GB. Its heap grows without end. When does it stop?
- When the 16 GB are full
+ At about 4 GB, because Node.js has a limit of its own
- Never, the garbage collector takes care of it
! Without a container limit, Node.js 24 allowed itself about 4 GB on our machine. In a container it takes much less. More memory in the server changes nothing.
```

## The basics first

From the page before, you know the waiter: one thread, which never waits. In production, he has two illnesses:

```cards
clock | He is stuck | One long calculation. Everybody waits, at 100 percent of **one** CPU
parcel | He keeps everything | A list that only grows. Memory rises for hours, then the end
```

Both look the same from outside: "the service is slow". But the numbers tell them apart:

| | Stuck | Keeps everything |
| --- | --- | --- |
| CPU | One CPU full | Low, and high shortly before the end |
| Memory | Flat | A staircase that goes only up |
| When | With certain requests | After hours, faster with more guests |
| A restart | Does not help | Helps for some hours |

Node.js can write two kinds of files about itself: a **heap snapshot** (what do you keep?) and a **CPU profile** (what do you calculate?). In the lab, you read both.

:::tip[First visit?]
Do steps 1 to 5 of the [lab](#demo-lab). After that, the part about [several processes](#several-processes) is the most useful one for your next service.
:::

## Why this matters

"The site is slow" was in a chat for three weeks. The team doubled the servers, twice. Then
somebody made a CPU profile, which took two minutes. One function took 80 percent of the time: it sorted the whole price list again for each visitor. One line was changed, and
three quarters of the servers could go.

You do not need to know JavaScript for this. You need to know how to get the name of the function.

## Objectives

After this page you can:

- set and check the heap limit
- find what fills the memory, with a heap snapshot
- find what blocks the event loop, with a CPU profile
- decide between worker threads, a cluster, and more containers
- explain why a rejected promise ends the process
- stop without losing requests, and avoid error 502 behind a load balancer

## Prerequisites

- [Node.js basics for operations](/programming/deploying/09-nodejs-basics/)
- [Running it well](/programming/deploying/03-running-well/)

## Mental model

```mermaid
flowchart TB
  subgraph P["One Node.js process"]
    L["Event loop<br/>one thread, your code"]
    H["Heap<br/>objects of your program"]
    T["Helper threads<br/>4 by default: files, DNS names, crypto"]
    W["Worker threads<br/>only if the program starts them"]
    L --- H
    L --> T
    L -.-> W
  end
  N["Network"] <--> L
```

Your code runs in **one** thread. A few slow jobs go to the helpers. (They belong to **libuv**, the library inside of Node.js that does the waiting.) If all four helpers are busy, for example with checking passwords, reading files waits too. `UV_THREADPOOL_SIZE=16` gives more helpers.

## In depth

### The heap limit

What Node.js 24 allows itself, measured on our machine:

| Limit of the container | Heap limit |
| --- | --- |
| 256 MB | 259 MB |
| 512 MB | 259 MB |
| 1 GB | 560 MB |
| 4 GB | 2240 MB |
| None | about 4 GB |

So by default, it takes about half, but never less than about 256 MB. In a container with 256 MB, this is dangerous: the heap may grow over the fence, and the kernel kills without a word.

Set it yourself: `NODE_OPTIONS=--max-old-space-size-percentage=70`, or with a number in MB: `--max-old-space-size=360`.

You recognise the end by this line:

```text title="Example"
FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory
```

Above it are the last lines of the garbage collector: `Mark-Compact 126.9 -> 126.4 MB`. Before and after are nearly the same, so there was nothing to clean. The exit code is 134, or 139 as process 1.

**The heap is small, but the container is full?** Then look at `external`, a third number that Node.js knows (`process.memoryUsage()`). It is memory **outside** of the heap, mostly for whole files (**Buffers**). It counts for the limit of the container, but not for the heap limit, so the option above does not help. The typical reason: the program loads a video of 300 MB into memory and then sends it. The repair is **streaming**, which passes the file on in small pieces, like water through a pipe. Or let a bucket or CDN deliver large files. For uploads too: the program gives the browser a signed address, and the browser sends the video directly into the bucket. And remember that a file **grows** when it is read: 100 MB of CSV become several hundred MB of objects.

### Finding a memory leak

A **leak** in JavaScript means: the program still holds things that it does not need any more. The typical places: a list or `Map` at the top of a file, a cache without a limit, listeners that are added again and again.

A quiet relative: `setInterval` starts the next round also if the last one still waits for an answer. If the partner becomes slow, the rounds pile up. The next round should be planned only after the end of the last one, and each call needs a time limit.

```scene
title Two photos show what grows
s server 0,1 "Service"
a camera 45,0 "Photo 1" "after 10 minutes"
b camera 45,2 "Photo 2" "after 2 hours"
d person 100,1 "Developer"
step Take a snapshot when the service has warmed up. | s>a "snapshot" blue | hi a
step Wait until the memory has grown, and take another one. | s>b "snapshot" blue | hi b
step What has the same number in both is normal. **What has grown is the leak.** | a>d "20,000 lines" green ; b>d "800,000 lines" red | hi d
step The name of the class shows the developer the place. | | hi d
```

How to get a snapshot:

| Way | How |
| --- | --- |
| By a signal | Start with `--heapsnapshot-signal=SIGUSR2`, then `docker kill -s USR2 NAME` |
| Shortly before the end | `--heapsnapshot-near-heap-limit=1`. The number says how many snapshots it makes at most |

The file ends in `.heapsnapshot` and lies in the working directory, so this must be a folder where the user may write. Developers open it in Chrome: Developer tools, *Memory*, *Load*. If you load two files, choose *Comparison* instead of *Summary* at the top. The column *Delta* then shows what has grown.

:::caution
Making a snapshot **stops the program** for seconds and needs up to twice the memory of the heap. In a small container, it can be the reason for the end. Take the copy that gets no users, or raise the limit before. The file contains everything from the memory, also **passwords and customer data**.
:::

### Finding what blocks

First the proof: measure an address that does nothing. If `/` answers in 1 second instead of 1 millisecond, the loop was blocked.

Better is a number that you see all the time: the **event loop delay**. Node.js measures it by itself (`monitorEventLoopDelay`), and the usual library for Prometheus shows it as `nodejs_eventloop_lag_seconds`. Under 50 ms is good. **An alarm on this number is worth more than one on the CPU.**

Then the name of the function, with a CPU profile: start with `--cpu-prof`. When the process ends, it writes a file with the ending `.cpuprofile`. Chrome shows it under *Performance*.

Two conditions are easy to forget:

- **The option must be there at the start.** You cannot switch it on for a service that is stuck now. So start one copy with it, and wait for the fault.
- **The process must end cleanly.** After SIGKILL, there is no file. So a service without a handler for SIGTERM leaves nothing behind after `docker stop`. Try `docker kill -s INT NAME`. It works if the program ends by itself on SIGINT.

Usual suspects, also without a profile:

- functions whose name ends in `Sync`: `readFileSync`, `execSync`, `pbkdf2Sync`
- `JSON.parse` and `JSON.stringify` with many megabytes
  - Express refuses JSON over 100 KB by itself, with 413. So if nginx allows more and 413 still comes, it is `express.json({ limit: '1mb' })`. Raise it only for the one address that needs it.
- large lists that are sorted, or PDF files that are made
- certain regular expressions. Some try more and more ways with each letter, and 50 letters are enough to block the process for minutes. If a visitor can send such a text, this is an attack with a name: **ReDoS** (*regular expression denial of service*). Limit the length of the input, and let the developers use a safe expression.

### Worker threads, cluster, or more containers?

```boxes
title Three ways to use more CPU
row worker threads
seg one process, a second thread | for single long calculations | blue
row cluster / PM2
seg one container, several processes | for a server without containers | orange
row more containers
seg one process in each | the usual way in Kubernetes | green
```

**Worker threads** live in one process. Each one has its own event loop **and its own heap**. So ten workers need about ten times the memory. They also use the CPU limit of the container: if they are busy, the main thread is paused too. Take about as many as you have CPUs, and let the other jobs wait in a queue with a limit.

**Cluster** is a part of Node.js. It starts the same program several times, and all these processes share **one port**. (It has nothing to do with a cluster of servers.) You recognise it by `cluster.fork()` in the code. In a container it is rarely useful: Kubernetes can start more copies, and it sees when one of them dies.

### Several processes

One process uses about **one CPU** for your code. So a limit of 4 CPUs for one container is mostly wasted: 1 is enough, a bit more helps the garbage collector. Then start more copies.

**Node.js has no limit for requests at the same time.** All of them are taken, and the waiting ones fill the memory. Then the pod dies, its guests go to the other pods, and these die too, one after the other (*cascade*). So set a limit: the program answers 503 above a certain number, or the proxy in front limits.

**PM2** is a manager for Node.js processes on a server without containers. It restarts, starts several copies, and collects logs. `pm2 restart` has a short gap. `pm2 reload` in the cluster mode replaces one process after the other. In a container, Docker and Kubernetes do all this already. There, PM2 only hides crashes. If you find it in an old Dockerfile, replace `pm2-runtime app.js` with `node app.js`.

And, as with [.NET](/programming/deploying/08-dotnet-production/#several-copies): what is in the memory of one copy, the others do not know. Sessions belong into Redis.

Two more traps:

- **Metrics jump up and down.** Each worker process counts for itself, and `/metrics` is answered by any of them. Prometheus takes each fall for a restart, and the rate is far too high. Use the cluster mode of the library, or one process for each pod.
- **Redis is away, and everything hangs.** Many Redis libraries keep the commands in a queue until the connection is back. For a cache this is wrong: switch the queue off, give each command a short time limit, and treat an error as "not in the cache". Then **test it with Redis stopped**.

### Errors that end the process

```js
printer.send(receipt);          // returns a promise, nobody looks at it
```

A **promise** is an answer that comes later. If the answer is an error, and nobody handles it, Node.js **ends the whole process** with exit code 1. All other requests in this moment are lost too. This is intended: after an unknown error, nobody knows whether the state is right.

The log says `Error: ...` with the place, or `ERR_UNHANDLED_REJECTION`. The right answer is a repair in the code: `await` with `try` and `catch`. The switch `--unhandled-rejections=warn` only hides it.

`ERR_HTTP_HEADERS_SENT` is a fault in the program and not in the proxy: the code answers the same request twice, mostly because a `return` is missing after an error answer.

**In other languages,** the same fault is less hard. This matters when you compare numbers of restarts:

| Language | An error in one request that nobody catches |
| --- | --- |
| Java (Spring Boot), .NET (ASP.NET Core), Python, PHP, Ruby | Only this request gets 500 |
| Go | Only this request. But in a goroutine that the request has started, the whole process ends |
| Node.js | The whole process ends, if it was in a promise that nobody awaits, or in a function that runs later, such as a timer |
| C, C++ | The whole process, 139 |

### A clean stop

`server.close()` takes no new connections, closes the idle ones, and calls you back when the last request is done. Three things often go wrong:

- **Nobody calls it.** As process 1, Node.js ignores SIGTERM if there is no handler. Docker waits for 10 seconds and kills.
- **Something keeps the server open.** `server.close()` waits for running requests, and also for WebSockets, which never end by themselves. Good programs close the WebSockets on their own and set a timer, shorter than the pause before SIGKILL. When it rings, they call `server.closeAllConnections()` and end.
- **Something keeps the process alive.** Node.js ends by itself only when there is nothing left to do. A timer or an open database connection is something. So the log says "closed", and the process stays. Good programs stop the timers and call `process.exit(0)` at the end.

### Error 502 behind a load balancer

Now and then, one of 10,000 requests gets a 502. There is nothing in the log of the service. The reason:

```scene
title Two clocks
u person 0,1 "User"
l balancer 45,1 "Load balancer" "keeps for 60 s"
n server 100,1 "Node.js" "keeps for 5 s"
step The load balancer keeps the connection open after a request, to use it again. | l>n "request" green ; n>l "answer" green | hi l
step After 5 quiet seconds, Node.js closes it. | n>l "close" orange | hi n
step At the same moment, the load balancer sends a new request on it. It arrives at a closed door. | u>l "request" blue ; l>n "too late" red | hi n
step The user gets a 502. | l>u "502" red | hi u
```

**The rule: the server behind must keep the connection longer than the one in front.** The default of Node.js is 5 seconds (`server.keepAliveTimeout`). The load balancer of AWS keeps for 60 seconds. So the developers set about 65 seconds. The same rule is true for each server behind a proxy, in every language.

### WebSockets behind nginx

A normal request is a letter and an answer. A **WebSocket** is a telephone call: the line stays open, and both sides may speak. It begins as a normal request that asks for an **upgrade**. nginx does not pass this question on by itself. It needs three lines:

```nginx
location /live/ {
    proxy_pass http://kitchen:8080;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_read_timeout 1h;
}
```

The last line is the second trap: without it, nginx hangs up after 60 seconds of silence. The other way is a small message (*ping*) from the program every 30 seconds. The same lines are needed for Blazor and SignalR from the [.NET lesson](/programming/deploying/07-dotnet-basics/).

### Express, Fastify and NestJS

These names stand in many `package.json` files. **Express** and **Fastify** are small helpers for web addresses, and each team builds its own order around them. **NestJS** is a large framework in TypeScript with fixed parts, on top of one of the two. For you, all three are the same: one Node.js process with a port. NestJS always needs a build, and it starts with `node dist/main.js`.

### Certificates and proxies

| Problem | Solution |
| --- | --- |
| `SELF_SIGNED_CERT_IN_CHAIN`, `UNABLE_TO_VERIFY_LEAF_SIGNATURE` | Node.js has its **own list** of certificates and ignores the one of the system. `NODE_EXTRA_CA_CERTS=/path/ca.pem` adds yours, or `NODE_OPTIONS=--use-system-ca` uses the list of the system |
| `HTTPS_PROXY` has no effect | Node.js ignores it by default. `NODE_USE_ENV_PROXY=1` switches it on (24 and newer, and 22 from 22.21 on) |
| Behind a proxy, all users have the same address | In Express: `app.set('trust proxy', 1)`, in the code. The harmless header `X-Powered-By: Express` goes away with `app.disable('x-powered-by')` |

**Never** set `NODE_TLS_REJECT_UNAUTHORIZED=0`. It switches off every check of every certificate.

## Worked example

**Problem:** "The order service restarts every two hours. We raised the memory from 512 MB to 1 GB. Now it is every four hours."

1. **Double the memory, double the time.** This is the picture of a leak. A service that simply needs more memory would now run.
2. **Who ends it?** The log says `Reached heap limit`. So it is the heap, and not the memory outside of it.
3. **What grows?** You start one copy with `--heapsnapshot-signal=SIGUSR2`. A snapshot after ten minutes, another one after an hour.
4. **Compare:** `Receipt` 3,000 and then 19,000. All other numbers are about the same.
5. You send this to the developers: "`Receipt` objects are never released. 16,000 more in 50 minutes, about as many as orders." They find the list `receipts` in one minute.
6. **Until the repair:** the restart stays, but planned, at a quiet time and one copy after the other.

## Demo lab

Files are in
[`labs/programming/deploying/10-nodejs-production`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/10-nodejs-production).

```bash norun
cd ~/learn/labs/programming/deploying/10-nodejs-production
./setup.sh
```

**1. Start the service with a small heap and the signal for snapshots.** `-w /files` makes the shared folder `files` the working directory, so the files land there:

```bash
docker run -d --name kitchen -p 8115:8080 -m 512m -v "$PWD/kitchen.js:/app/kitchen.js:ro" -v "$PWD/files:/files" -w /files node:24-slim node --max-old-space-size=128 --heapsnapshot-signal=SIGUSR2 /app/kitchen.js
sleep 1
curl -s http://localhost:8115/metrics
```

```text
979230c39cc844c6d7475072f2ee16c5a2117fc9dc6e5250b865a0cac58796b5
heap_used_mb 5
rss_mb 46
loop_delay_max_ms 11
```

| Line | Meaning |
| --- | --- |
| `heap_used_mb` | Objects of the program |
| `rss_mb` | The whole memory of the process |
| `loop_delay_max_ms` | The longest time that the waiter was busy without a break, since the last question. About 10 is the clock of the measurement itself |

**2. Photo 1, then more orders.** After five orders, we take the first photo. Then 35 more guests order:

```bash
for i in $(seq 1 5); do curl -s http://localhost:8115/order; done | tail -1
docker kill -s USR2 kitchen
sleep 5
for i in $(seq 1 35); do curl -s http://localhost:8115/order; done | tail -1
curl -s http://localhost:8115/metrics
```

```text
5 receipts
kitchen
40 receipts
heap_used_mb 42
rss_mb 171
loop_delay_max_ms 399
```

`loop_delay_max_ms` is high because the photo itself has stopped the program for a moment. The memory (`rss_mb`) has also grown because of it.

One order needs about 1 MB, and it never comes back.

**3. Photo 2, and compare.** `look.sh` prints the six largest groups of a photo. With `2`, it takes the second newest file, so the older one comes first:

```bash
docker kill -s USR2 kitchen
sleep 5
./look.sh heapsnapshot 2
./look.sh heapsnapshot
```

```text
kitchen
      MB    number  class
     3.8    100000  Line
     2.6     14100  (string)
     2.1     31530  (code)
     1.6      1203  (array)
     0.6       159  (native)
     0.5      5437  (object shape)
      MB    number  class
    30.5    800000  Line
     7.7      1237  (array)
     2.6     14101  (string)
     2.4     32905  (code)
     0.6       159  (native)
     0.5      5495  (object shape)
```

(`docker kill -s` only sends a signal. It does not end the program here.) The names in brackets are inner things of the engine. Now compare the two photos line by line. Nearly everything has stayed the same. Two rows have grown: `Line`, from 100,000 to 800,000 (40 receipts with 20,000 lines each), and `(array)`, the lists that hold these lines. Tell the name `Line` to the developers.

**4. Go on until the end.**

```bash
for i in $(seq 1 200); do curl -s http://localhost:8115/order || break; done | tail -1
sleep 1
docker inspect -f 'exit code {{.State.ExitCode}}, killed by the kernel: {{.State.OOMKilled}}' kitchen
docker logs kitchen 2>&1 | grep -E 'FATAL|Mark-Compact' | tail -2 | cut -c1-110
docker rm kitchen
```

```text
131 receipts
exit code 139, killed by the kernel: false
[1:0x3d2c2000]    15514 ms: Mark-Compact (reduce) 127.4 (130.3) -> 127.0 (129.3) MB, pooled: 0 MB, 56.71 / 0.0
FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory
kitchen
```

The container had 512 MB. The program ended at 128, by its own limit, and could say why.

From the long line, you need only this: `15514 ms` after the start, a large cleaning (`Mark-Compact`) brought the used memory from `127.4` MB to `127.0` MB. The numbers in brackets are what the heap has reserved. `56.71` is how long it took, in milliseconds. You can ignore the rest.

**5. Block the loop, and find the function.** Now with `--cpu-prof`. While somebody makes a report, you ask for `/`:

```bash
docker run -d --name kitchen -p 8115:8080 -v "$PWD/kitchen.js:/app/kitchen.js:ro" -v "$PWD/files:/files" -w /files node:24-slim node --cpu-prof /app/kitchen.js
sleep 1
curl -s http://localhost:8115/report > /dev/null &
sleep 0.1
curl -s -w 'after %{time_total} seconds\n' http://localhost:8115/
wait
curl -s http://localhost:8115/metrics | tail -1
docker stop kitchen
./look.sh cpuprofile
```

```text
d418f80440804d53194cc911ab00c8bb522f52d9cc1929c358d15b0444d4d4b5
open
after 0.906947 seconds
loop_delay_max_ms 1009
kitchen
      ms   samples  function
    1005       872  (idle)
     969       841  makeReport /app/kitchen.js:7
      28        24  (garbage collector)
      15        13  (program)
       7         6  compileForInternalLoader node:internal/bootstrap/realm:383
       6         5  /report /app/kitchen.js:32
```

The profile names the function, the file and the line. `samples` is how often the profiler looked and found the program in this function. `(idle)` means: the waiter had nothing to do. `(program)` and names with `node:internal/` are parts of Node.js itself, not your code.

**6. The same calculation in a worker thread.**

```bash
docker start kitchen
sleep 1
curl -s http://localhost:8115/report-worker > /dev/null &
sleep 0.1
curl -s -w 'after %{time_total} seconds\n' http://localhost:8115/
wait
curl -s http://localhost:8115/metrics | tail -1
```

```text
kitchen
open
after 0.005376 seconds
loop_delay_max_ms 13
```

The report needs the same time, but nobody else notices it.

**7. An error that nobody handles.** One guest sends something to a printer that is switched off, while another one waits for a slow order:

```bash
curl -s -w 'curl exit code: %{exitcode}\n' http://localhost:8115/slow &
sleep 0.5
curl -s http://localhost:8115/lost
wait
docker logs kitchen 2>&1 | grep -A1 '^Error'
docker inspect -f 'exit code {{.State.ExitCode}}' kitchen
```

```text
sent to the printer
curl exit code: 52
Error: printer is offline
    at /lost (/app/kitchen.js:37:37)
exit code 1
```

Exit code 52 of `curl` means: no answer. The guest with the slow order did nothing wrong.

**8. A clean stop with an open order.**

```bash
docker start kitchen
sleep 1
curl -s http://localhost:8115/slow &
sleep 0.5
docker stop kitchen
wait
docker logs kitchen 2>&1 | tail -2
```

```text
kitchen
slow order done
kitchen
SIGTERM: no new guests
all served, bye
```

The order was finished, although the stop had already begun.

**9. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. How many CPUs can the JavaScript code of one process use?
2. Which two files can Node.js write about itself, and which question does each one answer?
3. What does Node.js do with an error in a promise that nobody handles?

**Apply**

4. A container has 1 GB. Write the setting for a heap of 70 percent.
5. The load balancer keeps connections for 120 seconds. What do you ask the developers to set?
6. Your company has its own certificate authority. Which variable do you set?

**Troubleshoot**

7. The memory was doubled, and now the service lives twice as long. What does this mean?
8. `docker stop` always takes 10 seconds. The log says `server closed` at once. What is wrong?
9. A service has a limit of 4 CPUs and never uses more than 1.1, but it is slow. Why, and what do you do?

**Design**

10. One address makes PDF files, two seconds for each. All the others are fast. Give two ways to protect the others.
11. Which three alarms do you set for a Node.js service?
12. A team uses PM2 with 4 processes in each container, and 3 containers. What do you suggest, and why?

<details>
<summary>Solutions</summary>

1. About one.
2. Heap snapshot: what fills the memory? CPU profile: what takes the time?
3. It ends the process, with exit code 1.
4. `NODE_OPTIONS=--max-old-space-size-percentage=70`
5. `keepAliveTimeout` of more than 120 seconds, for example 125.
6. `NODE_EXTRA_CA_CERTS` with the path of the file, or `NODE_OPTIONS=--use-system-ca` if it is in the list of the system.
7. A leak. Something grows with the time or the number of requests.
8. Something keeps the process alive, such as a timer or a database connection. The developers must close it, or call `process.exit(0)` after closing.
9. The code runs in one thread. Give each copy 1 CPU, and start four copies. Also look at a CPU profile.
10. A worker thread in the same process. Or an own service with a queue, which also survives a crash and can grow alone.
11. For example: event loop delay, heap after cleaning compared with its limit, and restarts.
12. One process for each container, and 12 containers, or fewer after a measurement. Then Kubernetes sees each crash, the limits fit one process, and the logs are not mixed.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `./break.sh`.

**What the user reports:** "The pastry service on port 8116 has three problems. Checking a voucher blocks everybody. Selling cake eats memory. And each stop takes ten seconds."

For the first two problems, find the **name** that the developers need, without opening `pastry.js`. For the third one, prove that SIGTERM arrives, and say what is missing. The service already runs with `--cpu-prof` and `--heapsnapshot-signal=SIGUSR2`. The addresses are `/voucher` and `/cake`. SIGINT (`docker kill -s INT broken`) ends it at once and writes the profile.

<details>
<summary>Solution</summary>

1. Memory:
   ```bash norun
   for i in $(seq 1 10); do curl -s http://localhost:8116/cake > /dev/null; done
   docker kill -s USR2 broken; sleep 4; ./look.sh heapsnapshot
   ```
   The first name without brackets is `PriceTag`, 200,000 times. For ten cakes. Each sale makes 20,000 price tags and keeps them.
2. The blocked loop:
   ```bash norun
   curl -s http://localhost:8116/voucher
   docker kill -s INT broken; sleep 1; ./look.sh cpuprofile
   ```
   The name is `pbkdf2Sync`, about 650 milliseconds for one voucher. This is a calculation for passwords, in its `Sync` form. The form without `Sync` uses the helper threads.
3. The stop: `./break.sh` again, then `docker stop broken` and `docker logs broken`. The log says `server closed`, the exit code is 137. So SIGTERM arrives, the server closes, and something else keeps the process alive. Now you may look into the file: `setInterval`, a timer that nobody stops.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `JavaScript heap out of memory`, and the server has 12 GB free. What do you do first?
- Buy memory
+ Look at the heap limit, and at what fills the heap
- Restart every night
! The limit is inside of Node.js.

? Which number shows best that the program is blocked?
+ Event loop delay
- Free disk
- Number of connections
! It measures how long the loop was not able to run.

? Type the option (with a value in percent, without the value) that limits the heap to a part of the container.
= --max-old-space-size-percentage
! For example `--max-old-space-size-percentage=70`.

? A leak is found by comparing two ...
- log files
+ heap snapshots
- images
! What has grown between them is the leak.

? The function `readFileSync` is called for each request. Why is this bad?
- It is not safe
+ The only thread waits for the disk
- It needs root
! The form without `Sync` lets the loop go on.

? One service, limit 4 CPUs, one process. How many CPUs does your JavaScript use at most? Type the number.
= 1
! Start more copies instead.

? Which program is not needed inside of a container?
- `node`
+ PM2
! Docker and Kubernetes restart and multiply already.

? Rare 502 errors, nothing in the log of the service. What do you check?
+ Whether the service closes idle connections sooner than the load balancer
- Whether the password is right
- Whether the heap is full
! The server behind must wait longer than the one in front.

? `NODE_TLS_REJECT_UNAUTHORIZED=0` is ...
- the right way for a company certificate
+ dangerous, because no certificate is checked any more
- needed in containers
! Use `NODE_EXTRA_CA_CERTS`.

? A promise fails and nobody handles it. Type the exit code of the process.
= 1
! The whole process ends, and other requests are lost with it.
```

## Common mistakes

- **More CPU for one process.** It cannot use it.
- **A cache that is a simple `Map`**, without a largest size.
- **A snapshot on the only copy**, in the busiest hour.
- **Hiding errors** with `--unhandled-rejections=warn`, or a handler that catches everything and goes on.
- **`NODE_TLS_REJECT_UNAUTHORIZED=0`** "only for the test".

## In production

- **OpenTelemetry** can be added without a change of the code: `NODE_OPTIONS="--require @opentelemetry/auto-instrumentations-node/register"`. The package must be in the image.
- **Logs:** `pino` is the usual library, one JSON line for each message. `console.log` with very much text can also block.
- **`--report-on-fatalerror`** writes a small text report at a crash: versions, memory, the stack. It is much smaller than a snapshot.
- **`DeprecationWarning`** means: works today, may be gone in a later version. Write a task, and do not silence it. `node --trace-deprecation` shows which file or package calls it.
- **`--inspect` opens a door:** who reaches port 9229 can run any command in the program. Only on `127.0.0.1`, and over a tunnel.

## The same idea in other languages

- **Stuck worker:** in [.NET](/programming/deploying/08-dotnet-production/#stuck-threads) and [Java](/programming/deploying/06-java-troubleshooting/), a pool of workers can be blocked. Here, one is enough.
- **Heap picture:** Java has `jcmd` with `GC.heap_dump`, .NET `dotnet-gcdump`, [Go](/programming/go/38-profiling/) `pprof`, [Python](/programming/python/32-memory/) `tracemalloc`. The method with two photos is the same everywhere.
- **One process, one CPU:** Python with its [global lock](/programming/python/28-threads/) has the same rule in its usual version, and also solves it with more processes.

## Oral questions

1. *A Node.js service is slow. How do you find out whether it is blocked or leaks?* Strong answer: CPU, memory curve, event loop delay, effect of a restart. ([The basics first](#the-basics-first))
2. *How does Node.js choose its heap limit, and what do you set?* Strong answer: about half of the container, own setting, room for the rest. ([The heap limit](#the-heap-limit))
3. *How do you prove a memory leak?* Strong answer: two snapshots, what grew, the risk of the snapshot. ([Finding a memory leak](#finding-a-memory-leak))
4. *How do you use 8 CPUs with Node.js?* Strong answer: one process for one CPU, copies, worker threads for single calculations, no state in memory. ([Several processes](#several-processes))
5. *Explain rare 502 errors behind a load balancer.* Strong answer: two clocks for idle connections, and which one must be longer. ([Error 502 behind a load balancer](#error-502-behind-a-load-balancer))

## Cheat sheet

| Task | How |
| --- | --- |
| Heap limit | `NODE_OPTIONS=--max-old-space-size-percentage=70` |
| Show the limit in MB | `node -p 'v8.getHeapStatistics().heap_size_limit / 1048576'` |
| Snapshot by a signal | `--heapsnapshot-signal=SIGUSR2`, then `docker kill -s USR2 NAME` |
| CPU profile | `--cpu-prof`, then a clean stop |
| Company certificate | `NODE_EXTRA_CA_CERTS=/path/ca.pem` |
| Use the proxy variables | `NODE_USE_ENV_PROXY=1` |
| More helper threads | `UV_THREADPOOL_SIZE=16` |

| Sign | First thought |
| --- | --- |
| Lives twice as long with twice the memory | Leak |
| One CPU full, `/` is slow | Blocked loop |
| Ends with code 1 and an `Error` | Promise or error without a handler |
| "closed", then 10 seconds, 137 | A timer or connection keeps it alive |
| Rare 502 | `keepAliveTimeout` |

## Primary sources

- [Don't block the event loop](https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop)
- [Using heap snapshots](https://nodejs.org/en/learn/diagnostics/memory/using-heap-snapshot)
- [Command-line options](https://nodejs.org/api/cli.html)
- [HTTP: `server.keepAliveTimeout`](https://nodejs.org/api/http.html#serverkeepalivetimeout)
- [Worker threads](https://nodejs.org/api/worker_threads.html)

```next
You send one word to the developers: `Line`. The list is gone the same day, and the memory curve is as flat as a table.
"Now the page that the guests see," says Lena. "Where does it run?" You look for the process. There is none. No port, no container, only a folder with files that have names like `index-Bk3x9QzT.js`. And in one of these files, in plain text for the whole world, stands the password of the database.
/programming/deploying/11-react/ | React and other frontends
```
