---
title: Memory, CPU and a clean stop
description: How every runtime sees container limits, what exit code 137 means, how to stop without losing requests, and what health checks and logs should do.
sidebar:
  order: 3
---

*Tested with Docker 29.10 on Linux with 4 CPUs, Node.js 24 and Java 25.*

```story
Saturday, noon. All cafés are full. Then the cash desk service disappears for ten seconds, comes back, and disappears again.
The log ends in the middle of a payment. No error. No goodbye. Only a number in the list of containers: **137**.
"Somebody is switching it off," says Lena. She is right. But the somebody is not a person.
```

```guess
? A container has a limit of 256 MB. The program in it asks the system: "How much memory does this machine have?" What does it usually see?
- 256 MB
+ The memory of the whole server, for example 16 GB
- Nothing, the question is forbidden
! A container is not a small computer. It is a normal process with a fence around it. The program sees the big field and learns about the fence only when it runs into it. Some runtimes look for the fence themselves. This page shows which ones, and what they do then.
```

## The basics first

A container limit is like the seats in a small café. The rule is written outside, at the door. The cook inside does not know it. If the cook lets in too many guests, the owner comes and closes the place. At once, without a warning.

```scene
title Two ways to run out of memory
p run 0,0.6 "Program" "in a container"
h box 50,0 "Heap" "limit of the runtime"
c lock 50,1.6 "Container" "limit of the kernel"
e1 letter 100,0 "Error message" "exit code 1, 134, 139"
e2 bad 100,1.6 "SIGKILL" "exit code 137"
step The program needs more and more memory. | | hi p
step The runtime (Java, Node.js, .NET) has a limit of its own for the objects of the program. This area is called the **heap**. | p>h "more!" blue | hi h
step If this limit is reached first, the runtime can still speak. It writes an error with a reason. Node.js then ends. Java and .NET often go on, half broken. Java ends only with `-XX:+ExitOnOutOfMemoryError`. | h>e1 "out of memory" orange | hi e1
step If the limit of the container is reached first, the **kernel** ends the process. The program cannot write a single letter. | p>c>e2 "killed" red | hi e2
```

So the question "why is it out of memory?" always begins with: **who noticed it, the runtime or the kernel?**

- There is a message: the heap was full.
- There is no message, only 137: the fence of the container.

Stopping is similar. Each update, each restart and each move to another server stops the program. There is a polite way and a hard way:

```cards
bell | SIGTERM | "Please close." The program may finish its work. Exit code 0 or 143
clock | The pause | 10 seconds in Docker, 30 in Kubernetes
bolt | SIGKILL | "Out!" The kernel ends it. Exit code 137
```

:::tip[First visit?]
Do the [lab](#demo-lab) early. You see both ways to die, and a payment that gets lost. Then the tables in the middle have a meaning.
:::

## Why this matters

A shop deploys ten times a day. Each time, for a few seconds, some customers get an
error, and two or three payments are taken but not written down. Support collects the
cases in a list. Nobody sees a pattern, because the program has no fault: it is killed
in the middle of its work, ten times a day, by its own deployment.

The repair was one word in a start script: `exec`.

## Objectives

After this page you can:

- tell from the exit code and the log why a container ended
- set memory limits that fit the runtime
- explain why a runtime starts too many workers, and correct it
- make a service finish its work before it stops
- choose sensible health checks, and explain which wrong one makes a problem worse
- say what a good log looks like

## Prerequisites

- [Container images](/programming/deploying/02-container-images/)
- [Signals](/linux/06-signals/): SIGTERM and SIGKILL
- Helpful: [control groups](/linux/15-cgroups/), the fence of the kernel

## Mental model

```mermaid
flowchart TB
  subgraph L["Limit of the container (kernel, cgroup)"]
    subgraph P["The process: RSS"]
      H["Heap<br/>objects of the program<br/>has its own limit"]
      N["Everything else<br/>threads, compiled code,<br/>network buffers, libraries"]
    end
    F["Reserve"]
  end
```

**Heap + everything else + reserve = limit of the container.** Nearly all memory
settings of all languages are about the first part. Nearly all surprises come from the
second one.

**RSS** (*resident set size*) is the memory that the process really occupies. This is
about what the kernel counts.

## In depth

### Exit codes: the last word of a program

When a process ends, it leaves a number. 0 means "all good". For a container, you see
it with `docker ps -a` or `docker inspect`.

| Code | Meaning | Typical reason |
| --- | --- | --- |
| 0 | Ended normally | A job is done. For a service: it stopped on request |
| 1 | The program reports an error | A setting is wrong, or an error that nobody handled |
| 2 | Often a wrong option; in Go, a panic | Read the log. A panic with `nil pointer dereference` is a normal fault in the program, at the start often a missing setting |
| 101 | A Rust program has *panicked*, its word for giving up | The log names the file and the line |
| 125 | Docker itself could not start the container | A wrong option of `docker run` |
| 126 | The file is there but cannot be executed | Missing execute permission |
| 127 | The program was not found | A typing mistake, or it is not in the image. Or the program is there, but a library is missing: then the message says `error while loading shared libraries` |
| 134 | 128 + 6, SIGABRT: the program ended itself | Node.js with a full heap (as process 1 often 139), a failed check in C |
| 137 | 128 + 9, SIGKILL | Out of memory, **or** not stopped in time |
| 139 | 128 + 11, SIGSEGV | Memory error in C code or a native library |
| 143 | 128 + 15, SIGTERM | Stopped on request, without its own handling |

The rule behind it: **a code above 128 is 128 plus the number of the signal.**

**137 has two different reasons.** Ask Docker which one it was:

```bash norun
docker inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}}' NAME
```

`OOMKilled` is `true` if the kernel killed it for its memory (*out of memory*). If it is `false`,
somebody sent SIGKILL: most often Docker or Kubernetes itself, because the program did
not stop in time.

### How each runtime sets the size of its heap

If you set nothing, each runtime has its own rule. These are measured values in a
container with 1 GiB, or, for .NET, the value of its documentation:

| Runtime | Heap limit by itself | How you set it |
| --- | --- | --- |
| Java 25 | 256 MiB, a quarter of the limit | `-XX:MaxRAMPercentage=75`, or a fixed size: `-Xmx700m` |
| .NET 10 | 75% of the limit | `DOTNET_GCHeapHardLimitPercent`, in hexadecimal: `4B` is 75% |
| Node.js 24 | 560 MiB | `--max-old-space-size=700` (MB), or `--max-old-space-size-percentage=70` |
| Go | No limit | `GOMEMLIMIT=900MiB`, a target and not a hard limit |
| PHP | 128 MB **per request** | `memory_limit` in `php.ini` |
| Python, Ruby | No limit | Number of worker processes |

You can pass Java options in the variable `JAVA_TOOL_OPTIONS` and Node.js options in
`NODE_OPTIONS`, without changing the image. To see what a container has got, ask for its
variables and its command: `docker inspect -f '{{.Config.Env}} {{.Config.Cmd}}' NAME`.

In Java, `-Xmx` is the largest size and `-Xms` the size at the start. If both are equal, the heap never has to grow while guests wait, and you see from the first minute how much memory the service needs. C and Rust are not in the table: they have no garbage collector and no heap limit, and their memory is usually low and flat.

If both `-Xmx` and `MaxRAMPercentage` are set, **`-Xmx` wins**. So if a larger container brings no larger heap, search for a forgotten `-Xmx`. It takes only whole numbers: `-Xmx768m`, not `0.75g`.

**What `GOMEMLIMIT` really does.** Go lets the heap grow to about twice the living data before it cleans. 400 MB of living data can therefore need 800 MB. Near `GOMEMLIMIT`, it cleans earlier and more often, and the CPU rises. But Go never refuses memory. If the living data itself reach the limit of the container, the kernel ends the process. So it helps against waste, not against a leak.

**An old Java in a new cluster.** Newer Linux systems count memory with **cgroup v2**. Java understands it only from 8u372, 11.0.16 or 17 on. An older one does not see the fence, looks at the memory of the whole server and takes a quarter of that. So the same image that ran for years dies with 137 after an update of the **servers**. The repair is a newer patch version of the same Java. As first aid, set `-Xmx` by hand.

Two mistakes are common, and they are opposites:

```boxes
title A container with 1 GiB, three settings
row Java, nothing set
seg heap | 256 MiB | green
seg unused | 700 MiB that you pay for | gray
row heap = 100%
seg heap | 1 GiB | orange
seg other | no room: killed with 137 | red
row heap = 75%
seg heap | 768 MiB | green
seg other | 256 MiB for threads, code, buffers | blue
```

**How to find the right limit.** Do not guess. Start with a generous limit, run a
realistic load, and look at the highest value. Then take this value plus about a
quarter as reserve. Check it again after large updates.

**A leak or just a cache?** Memory of a runtime with a garbage collector goes up and
down like a saw. That is healthy. Look at the **lowest points** of the saw: if they
climb for hours, something is never given back.

```bars
title The lowest point after each cleaning, hour by hour (an example of a leak)
09:00 | 25 | 200 MB | green
11:00 | 42 | 335 MB | green
13:00 | 60 | 480 MB | orange
15:00 | 78 | 625 MB | orange
17:00 | 95 | 760 MB | red
```

### CPU: requests are paused, not refused

Memory that is missing kills. CPU that is missing only makes slow. The kernel divides
time into periods of 100 milliseconds. With a limit of half a CPU, a container may
work 50 ms in each period. If it has used them up, **it stands still** until the next
period begins. This is called **throttling**.

```boxes
title Limit 0.5 CPU, one request that needs 120 ms of work
row period 1
seg works | 50 ms | green
seg paused | 50 ms | red
row period 2
seg works | 50 ms | green
seg paused | 50 ms | red
row period 3
seg works | 20 ms | green
seg finished | after 220 ms instead of 120 | blue
```

Users see it as slow answers that come and go. The average CPU usage looks harmless.
In the container, the file `/sys/fs/cgroup/cpu.stat` counts it: `nr_periods` is the
number of periods, `nr_throttled` in how many of them the container was paused, and
`throttled_usec` the time that was lost, in microseconds.

In Kubernetes there are two numbers for CPU. The **limit** is the fence from above. The **request** is a reservation: "keep at least this much for me". A service with a request and no limit may also use CPU time that nobody else needs.

**The wrong number of workers.** A **worker** is a copy of the program, or a thread in it, that handles requests one after the other. Five workers can serve five guests at the same moment. Many servers start one worker for each CPU. They ask
the machine and get the number of the **server**, not of the container. On a server
with 64 CPUs and a limit of 1, a program can start 64 workers. Each takes memory, and
all fight for the same small share.

| Runtime | Sees the CPU limit by itself? | Set it by hand |
| --- | --- | --- |
| Java | Yes | `-XX:ActiveProcessorCount=2` |
| .NET | Yes | `DOTNET_PROCESSOR_COUNT=2` |
| Go 1.25 and newer | Yes | `GOMAXPROCS=2` |
| Node.js | No, but one process uses about one CPU for its main thread | Number of processes |
| Python, Ruby, PHP | No | Number of workers in Gunicorn, Puma, PHP-FPM |

**Libraries for numbers** (OpenBLAS, MKL, also inside of Python's NumPy) start one thread for each CPU of the **server**. In a container with 2 CPUs on a server with 64, 64 threads fight for two places. Set `OMP_NUM_THREADS=2` and `OPENBLAS_NUM_THREADS=2`.

**Several worker processes and metrics:** each worker counts for itself, and Prometheus meets another one each time. The numbers jump up and down. The Prometheus library for Python has a mode for this (`PROMETHEUS_MULTIPROC_DIR`). Or run one worker in each pod.

Java has a detail that surprises people: with less than two CPUs or less than about
1.8 GB, it chooses the simple **Serial** garbage collector, which stops everything while
it cleans. More on this in [Java troubleshooting](/programming/deploying/06-java-troubleshooting/).

### A clean stop

This happens when you stop a container, or when Kubernetes replaces a pod:

```scene
title Stopping without losing a guest
o gear 0,0.6 "Docker" "or Kubernetes"
s server 50,0.6 "Service"
u person 100,0 "Guest 1" "is paying"
n person 100,1.6 "Guest 2" "arrives now"
step Docker sends SIGTERM: "Please close." | o>s "SIGTERM" orange | hi s
step The service accepts nobody new. | n>s "?" red | hi n
step It finishes the payment of guest 1. This may take some seconds. | s>u "paid" green | hi u
step Then it closes its connection to the database and ends with code 0. | s>o "done" green | hi s
step If it takes too long, SIGKILL comes. **What is open now is lost.** | o>s "SIGKILL" red | hi o
```

Four things must be right, and they are the same for each language:

1. **The signal must arrive.** The program should be process 1, or a small helper must pass the signal on.
2. **The program must listen to it.** Process 1 has a special right in Linux: the kernel does not end it with SIGTERM if it has no handler for it. So a program that does nothing about SIGTERM simply goes on, until SIGKILL.
3. **It must finish the open work**, then leave.
4. **The pause must be long enough.** `docker stop -t 30`, or `terminationGracePeriodSeconds` in Kubernetes, or `stop_grace_period: 60s` in a Compose file. A database often needs more than the 10 seconds of Docker.

We measured six ways to start the same small service. The test was `docker stop -t 5`:

| Start | Has a handler | Time | Exit code | What happened |
| --- | --- | --- | --- | --- |
| `node till.js` | no | 5.1 s | 137 | Ignored the signal, then killed |
| `node till.js` | yes | 0.1 s | 0 | Clean |
| `sh -c 'node till.js; echo bye'` | yes | 5.1 s | 137 | **The shell got the signal** and did not pass it on |
| `sh -c 'echo start; exec node till.js'` | yes | 0.2 s | 0 | `exec` replaced the shell |
| `npm start` | yes | 0.6 s | 1 | npm ended first, and the service with it |
| `node till.js` with `--init` | no | 0.2 s | 143 | Ended at once, open work lost |

Look at the third and the fifth line. The developer had done everything right, and a
start command destroyed it.

`docker run --init` puts a tiny helper program in place of process 1. It passes signals on,
and cleans up finished child processes (**zombies**). It is useful for programs that
start many others. It does not replace a handler.

**How the frameworks do it:**

| Framework | Clean stop |
| --- | --- |
| Spring Boot | On by itself since version 3.4. Before that: `server.shutdown=graceful` |
| ASP.NET Core | On by itself. It waits 30 seconds (`HostOptions.ShutdownTimeout`) |
| Node.js | You write it: `server.close()` |
| Next.js | On by itself in `next start` and the standalone server |
| PHP-FPM | Needs SIGQUIT instead of SIGTERM. The official image sets this (`STOPSIGNAL`) |
| Puma (Ruby) | On by itself |

### Health checks: three different questions

```cards
bolt | Startup | "Are you ready with starting?" Until yes, the other two are not asked
yes | Readiness | "Can you take guests now?" No: send nobody, but **leave it running**
bad | Liveness | "Are you stuck forever?" No answer: **kill and restart**
```

The dangerous mistake is a liveness check that asks the database. The database has a
short problem. All services answer "not healthy". All are killed at the same time. When
the database is back, all services start together, fill their caches, and press it down
again. A small fault has become a big one.

| Question | May ask the database? | If the answer is no |
| --- | --- | --- |
| Startup | Yes | Wait, later restart |
| Readiness | Careful: if all copies say no together, nobody is left | No new requests |
| Liveness | **Never** | Restart |

A good liveness address only proves that the program can still answer. A restart
repairs a stuck program. It never repairs a database.

Docker alone has only one check, `HEALTHCHECK` in the Dockerfile. It marks a container
as `unhealthy`, but Docker by itself does not restart it. The check runs **inside** the container, so its tools must be there. An image without a shell and `curl` can use its own program, if it has such a command: `HEALTHCHECK CMD ["/server", "healthcheck"]`. Kubernetes ignores this line and has its own
three **probes**.

### Logs

A container should write its log to **standard output**. Then the same tools work for
each language: `docker logs`, `kubectl logs`, and collectors such as Loki.

**Do not send logs from Docker directly to a server far away** (`--log-driver fluentd` or `syslog`). If the collector is down, no container starts any more, and a program whose output is full stands still. Better: Docker writes files with a limited size (`json-file` with `max-size`, or `local`), and a separate program sends them on.

- **One event, one line.** A Java error has 60 lines. A collector that reads line by line makes 60 events of it. With **JSON** as the format, all stay in one. The second way is a rule in the collector, "a new event begins with a date". It breaks as soon as somebody changes the format. Lines over 16 KB are cut into pieces by the container runtime. So do not write whole requests into the log, and let the collector join the pieces.
- **With a level:** `ERROR` is for things that somebody must look at. If everything is an error, nothing is. Logs cost money: switch `DEBUG` off in production, leave out health checks, and keep perhaps each tenth line of good requests. Errors, slow requests and records for the auditor stay complete.
- **With an ID per request**, so that you can follow one guest through five services. The first service makes the ID. Each one writes it into its log and passes it on in a header, usually `traceparent`. If one service in the middle forgets to pass it on, or a queue lies between them, the chain is broken there.
- **Without secrets:** no passwords, no tokens, no card numbers. If it has happened: first make the token invalid, because somebody may have it already. Then stop the source, delete or lock the stored logs, and check if the token was used. For the future, let the logging library mask such fields, and never put a token into an address.
- **Without a buffer:** Python holds output back when it goes to a pipe. `PYTHONUNBUFFERED=1` helps. Java libraries can write in the background (*async appender*). Then the last lines are lost with SIGKILL, and if too much comes, Logback throws `INFO` and below away. Records that must not be lost belong into the database.
- **With a library that writes at all:** Java prints `No SLF4J providers were found` at the start. SLF4J is only the socket for logging, and nothing is plugged in. **All** lines of the program are thrown away. The developers must add Logback or log4j2.

**An old program writes into a file.** Try these ways in this order:

1. Change the settings of its logging library (Logback and log4j in Java, NLog in .NET) to "console". This is one file, which you can mount from outside. The code stays as it is.
2. Make a link from the file to the output of process 1. The official nginx image does it: `ln -sf /dev/stdout /var/log/nginx/access.log`.
3. Start a second container beside it, a **sidecar**, that reads the file from a common volume and prints it. This always works, but it costs memory and care.
   In Kubernetes, write it as an init container with `restartPolicy: Always`. Then it starts **before** the program and ends **after** it. Normal containers of a pod start and stop at the same moment, in no order. See [helpers in the pod](/programming/deploying/18-kubernetes/#helpers-in-the-pod).

### Time zone, language and files

Three small things that cost large amounts of time:

- **Time zone:** containers run in UTC. Keep it, also in the logs. If a program must know the local time, set `TZ=Asia/Kathmandu`. Slim images often have no list of time zones. Then install `tzdata`.
- **Time zones change by law,** and the rules lie in several places. Java brings its **own** copy, Node.js too. The command `date` may already be right and Java still wrong, until you update the JRE in the image and restart. Appointments in the future are best stored as local time together with the name of the zone.
- **Character set:** without a `LANG` such as `C.UTF-8`, older programs write `?` instead of `é`.
- **Numbers and dates:** is `1.234` a thousand or a little more than one? That depends on the country, and Java and .NET ask the system for it. On the old server it was Germany, in the container it is neutral or English. `java -XshowSettings:locale -version` shows what Java believes. First aid: `-Duser.language=de -Duser.country=DE` in `JAVA_TOOL_OPTIONS`. The lasting repair is in the code, which should name the country itself.
- **Temporary files:** a program that writes to its own disk fills the container layer. Use a volume, or `/tmp` with a limit.

## Worked example

**Problem:** a service was killed during the night. What happened?

```bash norun
docker inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}} {{.HostConfig.Memory}}' shop
```

```text title="Example run"
137 true 536870912
```

1. 137 is 128 + 9: SIGKILL. `true`: the kernel did it because of memory. The limit is 536870912 bytes, which is 512 MiB.
2. Is there a message of the runtime in the log? No. So the heap was not full. **The fence came first.**
3. Which runtime, which heap limit? `docker inspect -f '{{.Config.Env}} {{.Config.Cmd}}' shop` shows Java with `-Xmx512m`, a heap of up to 512 MB. The heap alone may be as large as the whole container.
4. So there was no room for everything else: threads, compiled code, buffers.
5. Repair: `-XX:MaxRAMPercentage=70` instead of `-Xmx512m`. Now a heap that is too full makes a readable error, and the heap grows with the limit if somebody raises it.
6. Then look at the highest use for a few days, and decide if 512 MiB is enough.

Raising the limit first would have "worked" too, until the next busy Saturday.

## Demo lab

Files are in
[`labs/programming/deploying/03-running-well`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/03-running-well).

```bash norun
cd ~/learn/labs/programming/deploying/03-running-well
./setup.sh
```

The lab has a small cash desk service, `till`. Some of its addresses do bad things on purpose:

| Address | What it does |
| --- | --- |
| `/heap?mb=50` | Keeps 50 MB of objects forever, in the heap |
| `/buffer?mb=50` | Keeps 50 MB of raw memory, **outside** the heap |
| `/pay` | A payment that takes 3 seconds |
| `/healthz`, `/readyz` | Liveness and readiness |

**1. The fence of the kernel.** `-m 256m` sets the memory limit. We ask six times for 50 MB outside the heap:

```bash
docker run -d --name till -m 256m -p 8086:8080 till
sleep 1
for i in 1 2 3 4 5 6; do curl -s "http://localhost:8086/buffer?mb=50"; done
docker inspect -f 'code {{.State.ExitCode}}, killed for memory: {{.State.OOMKilled}}' till
docker logs till
```

```text
eb896fe25b955cbd3d7321b15140920ce016ab98f6caecb718883830aeee41ec
rss 107 MB, heap 7 MB, buffers 50 MB
rss 157 MB, heap 7 MB, buffers 100 MB
rss 207 MB, heap 7 MB, buffers 150 MB
rss 253 MB, heap 7 MB, buffers 200 MB
code 137, killed for memory: true
{"time":"2026-12-24T08:58:15.935Z","msg":"till listening on 8080"}
```

The heap was nearly empty, 7 MB. The process died anyway. And the log has no word about it.

**2. The fence of the runtime.** The same service, but the heap may have only 64 MB, and we fill the heap:

```bash
docker rm -f till
docker run -d --name till -m 256m -e NODE_OPTIONS=--max-old-space-size=64 -p 8086:8080 till
sleep 1
for i in 1 2 3; do curl -s "http://localhost:8086/heap?mb=50"; done
docker inspect -f 'code {{.State.ExitCode}}, killed for memory: {{.State.OOMKilled}}' till
docker logs till 2>&1 | grep FATAL
```

```text
till
47154758fd24e1e468ff67126bb56bfc1f96702bf9573de53e263c77349c27ff
rss 116 MB, heap 60 MB, buffers 0 MB
code 139, killed for memory: false
FATAL ERROR: Ineffective mark-compacts near heap limit Allocation failed - JavaScript heap out of memory
```

Now there is a reason in the log, and another exit code. (Node.js ends itself with SIGABRT, normally code 134. As process 1 this signal has no effect, so it ends itself the hard way, with 139. With `docker run --init` we got 134.) **A heap limit below the container limit turns a silent death into a readable one.**

**3. What does the runtime see?** We give 1 GiB and one CPU, and ask Node.js for the number of CPUs and its heap limit in MB:

```bash
docker run --rm -m 1g --cpus 1 till node -p '[os.availableParallelism(), v8.getHeapStatistics().heap_size_limit / 1048576]'
```

```text
[ 4, 560 ]
```

It sees all 4 CPUs of the machine, although it may use one. `node -p` runs a piece of JavaScript and prints the result. The same questions to Java:

```bash
docker run --rm -m 1g --cpus 1 eclipse-temurin:25-jre java -XX:+PrintFlagsFinal -version 2>/dev/null | grep -E ' MaxHeapSize|UseSerialGC'
```

```text
   size_t MaxHeapSize                              = 268435456                                 {product} {ergonomic}
     bool UseSerialGC                              = true                                      {product} {ergonomic}
```

The columns are: the kind of value (`size_t` is a size in bytes, `bool` is yes or no), the name, the value, the group of the option, and **where the value comes from**. The last one is the interesting one: `ergonomic` means that Java chose the value by itself after a look at the machine, `default` is the built-in value, and `command line` or `environment` means that somebody set it.

268435456 bytes are 256 MiB. `UseSerialGC = true`: with one CPU, Java chose the simple collector. `-XX:+PrintFlagsFinal` lists all settings of the JVM with their final values.

**4. Throttling.** This container calculates without a pause and may use half a CPU:

```bash
docker run -d --name busy --cpus 0.5 till node -e 'while (true) {}'
sleep 3
docker stats --no-stream --format '{{.Name}} {{.CPUPerc}}' busy
```

```text
0215c5ed59193f5c99de45ac19edd8feb7e9739cefb4f7421db28723501aa667
busy 49.97%
```

It wants 100% and gets about 50. `--no-stream` prints one measurement and ends. Now the pauses themselves:

```bash norun
docker exec busy grep -E 'nr_periods|nr_throttled|throttled_usec' /sys/fs/cgroup/cpu.stat
docker rm -f busy
```

```text title="Example"
nr_periods 53
nr_throttled 52
throttled_usec 2658826
```

53 periods of 100 ms have passed, so about 5 seconds. In 52 of them, the container was paused. Together, it stood still for 2.7 seconds, about half of the time. (Our test machine still has the old cgroup v1, where the file is `cpu/cpu.stat` and counts in nanoseconds. We converted the last number.)

**5. A payment gets lost.** We start the service with `npm start`, pay, and stop the container after one second. `-w` lets `curl` print the HTTP status code at the end, and `&` sends it to the background:

```bash
docker rm -f till
docker run -d --name till -e GRACEFUL=yes -p 8086:8080 till npm start
sleep 2
curl -s -w 'status %{http_code}\n' http://localhost:8086/pay &
sleep 1
docker stop till
wait
docker logs till 2>&1 | grep msg
```

```text
till
c008248d265b4a82b783331b5822bd54fff17f7eb67ed53a344f0b716ac27ea4
status 000
till
{"time":"2026-12-24T08:58:24.161Z","msg":"till listening on 8080"}
{"time":"2026-12-24T08:58:25.832Z","msg":"payment started"}
```

Status 000 means: there was no answer at all. The payment started and never finished. The service **has** a handler for SIGTERM, but there is no line "SIGTERM" in the log.

**6. The same, started directly.**

```bash
docker rm -f till
docker run -d --name till -e GRACEFUL=yes -p 8086:8080 till
sleep 2
curl -s -w 'status %{http_code}\n' http://localhost:8086/pay &
sleep 1
docker stop till
wait
docker logs till 2>&1 | grep msg
```

```text
till
82da407dae35c727454143e07380d8a0684c11d7ec585bc82824d5c6e113b714
paid
status 200
till
{"time":"2026-12-24T08:58:27.777Z","msg":"till listening on 8080"}
{"time":"2026-12-24T08:58:29.749Z","msg":"payment started"}
{"time":"2026-12-24T08:58:30.764Z","msg":"SIGTERM: no new guests, finishing open payments"}
{"time":"2026-12-24T08:58:32.751Z","msg":"payment finished"}
{"time":"2026-12-24T08:58:32.754Z","msg":"all done"}
```

The guest got an answer, and the container ended after its work.

**7. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between the heap and the RSS of a process?
2. An exit code is 143. Which signal was it, and is it a problem?
3. Which health check may lead to a restart, and what must it never ask?

**Apply**

4. Start `till` with a limit of 512 MB and a heap limit of 70% of it.
5. A Java service has a container limit of 2 GiB. How big is its heap if nobody sets anything? How do you get 1.5 GiB?
6. A payment can take up to 40 seconds. Which setting do you change in Docker, and which in Kubernetes?

**Troubleshoot**

7. `ExitCode` is 137 and `OOMKilled` is `false`. It happens at each deployment. What is the reason?
8. A server has 32 CPUs. A Ruby service with a limit of 1 CPU and 1 GB dies at the start with 137. On the laptop it runs. What do you suspect?
9. The start script ends with the line `node server.js`. Each stop takes 10 seconds. What do you change?

**Design**

10. A colleague wants the liveness check to test the database, "because the service is useless without it". What do you answer?
11. You set limits for 20 services in several languages. How do you proceed?
12. When would you set no CPU limit at all?

<details>
<summary>Solutions</summary>

1. The heap holds the objects of the program and has a limit of the runtime. RSS is all memory of the process, with threads, code and buffers.
2. 128 + 15 is SIGTERM, a stop on request. It is normal, but the program had no handler, so open work may be lost.
3. Liveness. It must never ask other systems, such as a database.
4. `docker run -d --name till2 -m 512m -e NODE_OPTIONS=--max-old-space-size=358 -p 8087:8080 till`. Or `--max-old-space-size-percentage=70`.
5. 512 MiB, a quarter. `-XX:MaxRAMPercentage=75`, for example in `JAVA_TOOL_OPTIONS`.
6. `docker stop -t 45`, and `terminationGracePeriodSeconds: 45`. A bit more than the longest work.
7. The program does not react to SIGTERM and is killed after the pause. Either it has no handler, or a shell or npm stands in front of it.
8. The server starts one worker for each CPU that it sees, so 32. They need more than 1 GB together. Set the number of workers.
9. `exec node server.js`. Then Node.js replaces the shell and gets the signal.
10. A restart does not repair the database. All copies would be restarted together, and that makes the problem bigger. Readiness is the right place, and even there with care.
11. Measure under real load, take the highest value plus about a quarter, set the heap to about 75% of the limit, watch it, adjust. Not one number for all.
12. If short delays are bad and the server has free CPU time. With a request for CPU but no limit, a service can use what is free. The price: a wild program can disturb its neighbours.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "The cash desk on port 8088 dies when it is busy, and there
is nothing in the log. And at each restart, we lose payments, although the developer
says that he has solved this."

Make it visible with these two commands:

```bash norun
for i in 1 2 3 4; do curl -s "http://localhost:8088/heap?mb=50"; done
docker start broken; sleep 2; docker stop broken & sleep 8; curl -s -w 'status %{http_code}\n' http://localhost:8088/pay; wait
```

The first line makes it busy. The second line stops it, and eight seconds later, somebody pays.
The answer is `status 000`, and the last line of the log is `payment started`.

A puzzle for on the way: after the first line, `docker ps -a` shows `Exited (0)`. Zero, not 137. Why?

There are two faults. The image and the start command are yours to change.

<details>
<summary>Solution</summary>

1. `docker inspect -f '{{.State.OOMKilled}} {{.HostConfig.Memory}} {{.Config.Env}}' broken` shows `true`, a limit of 134217728 bytes (128 MiB), and `NODE_OPTIONS=--max-old-space-size=2048`. The heap may be 16 times as large as the container, so the runtime never complains, and the kernel kills. Set the heap to about 70% of the limit. A busy desk needs about 210 MB of heap here, so the limit must grow too: `-m 512m` and `--max-old-space-size=350`.
2. `docker inspect -f '{{.Config.Cmd}}' broken` shows `/app/start.sh`. Start the container again with `docker start broken`. Then `docker exec broken cat /app/start.sh` shows the line `node till.js` without `exec`. The shell is process 1 and does not pass SIGTERM on. So the service knows nothing of the stop, goes on accepting guests, and after ten seconds SIGKILL ends it in the middle of a payment. Write `exec node till.js`, or start Node.js directly. The developer was right: the handler was there, but it never got the signal.
3. **The puzzle:** the kernel killed only `node`, the child of the shell. The shell wrote `Killed` and went on with its next line, `echo "ended"`. That worked, so the script ended with 0. The shell has hidden the 137 of its child. Only `OOMKilled` told the truth. One more reason for `exec`: with it, your monitoring sees the real exit code.

One way to repair both without a new image:

```bash norun
docker rm -f broken
docker run -d --name broken -p 8088:8080 -m 512m -e GRACEFUL=yes -e NODE_OPTIONS=--max-old-space-size=350 till:broken node till.js
```

Test it again with the same two commands:

- The first line now prints four answers, and the container goes on running.
- The second line still prints `status 000`. This is right, because the guest came after closing time. But look at the log: it ends with `all done`, and there is no new `payment started`. Nobody paid for nothing.
- `docker inspect -f '{{.State.ExitCode}}' broken` prints 0, and this time it is a real zero.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A container ended with 137, and the log has no error. `OOMKilled` is `true`. What happened?
- The heap was full
+ The kernel killed it, because the container limit was reached
- Somebody pressed Ctrl+C
! If the heap had been full, the runtime would have written an error.

? Type the exit code of a process that was ended by SIGTERM without a handler.
= 143
! 128 plus 15.

? How big is the Java heap by default in a container with 4 GiB?
+ 1 GiB
- 3 GiB
- 4 GiB
! A quarter of the limit. `-XX:MaxRAMPercentage` changes it.

? Why should the heap not get 100% of the container limit?
- The runtime forbids it
+ Threads, code and buffers need memory too
- The garbage collector would be faster
! About 75% is a good start. Then measure.

? Type the shell word that replaces the shell with your program, so that it gets the signals.
= exec
! `exec node server.js` as the last line of a start script.

? A service with a limit of 0.5 CPU has slow answers now and then. The average usage is 30%. What do you check?
- The heap
+ Throttling in `cpu.stat`
- The exit code
! Short peaks use up the share of a period, although the average looks good.

? The database is down for a minute. What should the liveness check of a service say?
+ "I am alive"
- "Restart me"
- Nothing
! A restart does not repair the database, and it creates a second problem.

? What does `docker stop` do first?
+ It sends SIGTERM
- It sends SIGKILL
- It deletes the container
! SIGKILL follows after 10 seconds, if the process is still there.

? Where should a service in a container write its log?
- Into `/var/log`
+ To standard output
- Into the database
! Then `docker logs`, `kubectl logs` and all collectors work without extra setup.

? A server program starts one worker per CPU. The container has a limit of 1 CPU on a machine with 64. How many workers may start, if the runtime does not know about limits? Type the number.
= 64
! Set the number of workers yourself for Python, Ruby, PHP and Node.js.
```

## Common mistakes

- **Raising the memory limit without looking for the reason.** With a leak, it only dies later.
- **Setting the heap in megabytes** and forgetting it when the limit changes. A percentage moves along.
- **Starting through `npm start`, `sh -c` or a script without `exec`.**
- **One address for all health checks**, with the database in it.
- **Testing the start but never the stop.** `docker stop` with a running request takes a minute and shows everything.

## In production

- **Kubernetes** removes a pod from the Service and sends SIGTERM at the same time. For a moment, new requests may still arrive. A short `preStop` sleep of about 5 seconds closes this gap. [Kubernetes for applications](/programming/deploying/18-kubernetes/) shows it.
- **Rolling updates** stop every copy once. So a service without a clean stop loses requests at each release, not only during faults.
- **Monitoring:** watch restarts, `OOMKilled`, throttled time and the used share of the memory limit. These four show most of the problems on this page before users do.

## The same idea in other languages

[Python](/programming/python/) needs a handler for SIGTERM too, and its web servers have one for their workers. A [Go](/programming/go/30-http-servers/) program ends at once on SIGTERM, even as process 1, because its runtime installs its own handler, but open requests are lost without `Shutdown`. Rust, like C, has no runtime that would do it, so as process 1 it ignores the signal unless the program handles it.

## Oral questions

1. *A pod has exit code 137. What do you do?* Strong answer: `OOMKilled` or not, message in the log or not, heap against limit, or a missing reaction to SIGTERM. ([Exit codes](#exit-codes-the-last-word-of-a-program))
2. *How do you choose a memory limit?* Strong answer: measure under load, reserve, heap as a percentage, watch the low points. ([Heap of each runtime](#how-each-runtime-sets-the-size-of-its-heap))
3. *What is a graceful shutdown?* Strong answer: signal arrives, no new requests, finish the open ones, close connections, exit, all before SIGKILL. ([A clean stop](#a-clean-stop))
4. *Explain liveness and readiness.* Strong answer: restart against no traffic, and why liveness never asks the database. ([Health checks](#health-checks-three-different-questions))
5. *CPU usage is low, but the service is slow. Why?* Strong answer: throttling, too many workers for the limit, or waiting for something else. ([CPU](#cpu-requests-are-paused-not-refused))

## Cheat sheet

| Question | Command or setting |
| --- | --- |
| Why did it end? | `docker inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}}' NAME` |
| Memory and CPU now | `docker stats --no-stream` |
| Set limits | `docker run -m 512m --cpus 1` |
| Java heap | `JAVA_TOOL_OPTIONS=-XX:MaxRAMPercentage=75` |
| Node.js heap | `NODE_OPTIONS=--max-old-space-size=384` |
| .NET heap | `DOTNET_GCHeapHardLimitPercent=4B` |
| Longer pause | `docker stop -t 30` |
| Test a clean stop | Start a slow request, then `docker stop` |

## Primary sources

- [Docker: resource constraints](https://docs.docker.com/engine/containers/resource_constraints/)
- [Kernel: control group v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
- [Kubernetes: probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/) and [pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination)
- [The `java` command](https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html), [Node.js command-line options](https://nodejs.org/docs/latest-v24.x/api/cli.html), [.NET garbage collector settings](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector)
- [Spring Boot: graceful shutdown](https://docs.spring.io/spring-boot/reference/web/graceful-shutdown.html)

```next
The cash desk survives a busy Saturday, and nobody loses a payment. You now know the rules that count for **every** language.
On Monday, the first big one arrives: the stock system of the airport café. 200 files, a folder `src/main/java`, and a colleague who says: "Careful, that is enterprise."
/programming/deploying/04-java-basics/ | Java: JVM, Maven and Gradle
```
