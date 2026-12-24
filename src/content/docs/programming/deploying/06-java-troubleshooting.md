---
title: Look inside a running JVM
description: Heap and garbage collection, thread dumps, deadlocks, heap dumps, memory outside the heap and Flight Recorder, from the operations side.
sidebar:
  order: 6
---

*Tested with Java 25 (Eclipse Temurin) in Docker 29.10 on Linux.*

```story
11 p.m. The stock system is up. The port is open. The liveness check is green. And no page loads.
The log is quiet, the CPU is bored, there is free memory. "Restart it," says Lena. It helps, as it did two days ago. And as it will in two days.
Next time, before the restart, you want to ask one question: **what are you doing in there?** Java is one of the few languages that can answer it, line by line, while it runs.
```

```guess
? A Java service does not answer any more. CPU is at 0%, and there is no error in the log. What is it most probably doing?
- It has crashed
- It is cleaning its memory
+ All its threads are waiting for something
! A crash would end the process, and cleaning needs CPU. "No CPU, no answer, no error" nearly always means: everybody is waiting. A single command shows for what.
```

## The basics first

A Java service is like a restaurant with a fixed number of waiters. Each waiter is a **thread**: a
worker that does one thing after the other. Each request gets one waiter. If all waiters are standing
somewhere and waiting, new guests get nobody, although the door is open and the lights are on.

```scene
title Eight waiters, and a phone that nobody answers
g person 0,0.8 "Guest 9" "new request"
s server 40,0.8 "Service" "8 threads"
p voip 100,0 "Supplier" "does not answer"
d db 100,1.6 "Database"
step Guest 1 asks for something that needs a call to the supplier. Thread 1 calls and waits. | s>p "hello?" orange | hi p
step Guests 2 to 8 ask the same. Now all eight threads are on the phone. | s>p "hello? hello?" orange | hi s
step Guest 9 only wants to see the menu. No thread is free. He waits. | g>s "menu, please" red | hi g
step The database is fine. The CPU is fine. The service is standing still. | | hi s,d
```

There are three questions, and Java has one tool for each:

```cards
person | What are you doing? | A **thread dump**: a photo of all threads, with the line of code where each one stands
box | What are you keeping? | A **heap dump**: a copy of all objects in memory
chart | Where does the time go? | **Flight Recorder**: a film of the last minutes
```

All three work **while the service runs**. A thread dump takes a moment and disturbs nobody.
So the most important rule of this page is: **first the photo, then the restart.** After the restart,
the evidence is gone.

:::tip[First visit?]
Read [the thread dump](#the-thread-dump) and do steps 1 to 4 of the [lab](#demo-lab). This solves more than half of all cases. Garbage collection can wait.
:::

## Why this matters

A web shop restarts its order service every night at 3 a.m., "because of the memory". For two years, nobody
has asked why. Then the shop gets more customers, and the restart is needed every six hours, then every
two. On Black Friday, it is needed every 20 minutes.

A heap dump in the first week would have shown it: two million objects of one class, all kept in one list.
The repair was one line.

## Objectives

After this page you can:

- take a thread dump, with and without tools, and find out why a service stands still
- recognise a deadlock, a full thread pool and an endless loop
- explain what a garbage collector does and read its log
- tell the heap from memory outside of the heap
- get a heap dump, and know why it must be protected
- decide what to save before you restart

## Prerequisites

- [Java basics](/programming/deploying/04-java-basics/) and [Java applications](/programming/deploying/05-java-applications/)
- [Memory, CPU and a clean stop](/programming/deploying/03-running-well/)

## Mental model

```mermaid
flowchart TB
  subgraph R["Memory of the process (RSS)"]
    subgraph H["Heap: -Xmx or MaxRAMPercentage"]
      Y["Young<br/>new objects"] -->|survived several cleanings| O["Old<br/>long-lived objects"]
    end
    M["Metaspace<br/>loaded classes"]
    C["Code cache<br/>machine code of the JIT compiler"]
    T["Thread stacks<br/>up to 1 MB each"]
    B["Direct buffers<br/>network, files"]
  end
```

Only the upper box has the limit that everybody sets. The four lower ones come on top.

## In depth

### How to reach the tools

The tool for everything is **`jcmd`**. It is part of the JDK, but your image has only a JRE. There are four ways:

| Way | How | Good for |
| --- | --- | --- |
| **Signal** | `docker kill -s QUIT NAME`. The JVM prints a thread dump **into its log** and goes on running | Works always, without any tool |
| **Second container** | Starts beside the first one and shares its processes | Docker, and `kubectl debug` in Kubernetes |
| **Actuator** | `/actuator/threaddump`, `/actuator/heapdump` | Spring Boot, if somebody opened it on an inner port |
| **JDK in the image** | `docker exec NAME jcmd 1 ...` | Simple, but the image is larger |

SIGQUIT sounds like "quit", but Java does not end. This is one of the most useful small facts about Java.

The second container is what we use in the lab:

```bash norun
docker run --rm --pid container:NAME --cap-add SYS_PTRACE eclipse-temurin:25-jdk jcmd 1 Thread.print
```

| Part | Meaning |
| --- | --- |
| `--pid container:NAME` | See the processes of this other container. There, Java is process 1 |
| `--cap-add SYS_PTRACE` | The right to look into other processes. Without it, you get `AttachNotSupportedException` |
| `eclipse-temurin:25-jdk` | An image with the tools. The version should be the same as in the service |
| `jcmd 1 Thread.print` | Ask process 1 to print its threads |

In Kubernetes, the same idea is:

```bash norun
kubectl debug -it POD --image=eclipse-temurin:25-jdk --target=CONTAINER --profile=sysadmin -- jcmd 1 Thread.print
```

| Part | Meaning |
| --- | --- |
| `debug -it POD` | Put one more container into this running pod, and connect it with your terminal |
| `--image` | The image with the tools |
| `--target=CONTAINER` | See the processes of this container of the pod |
| `--profile=sysadmin` | The rights that `SYS_PTRACE` gives in Docker, and more. Your cluster must allow this profile |
| `--` | Here ends `kubectl`, and the command for the new container begins |

[Kubernetes for applications](/programming/deploying/18-kubernetes/) shows this in a real cluster.

**If you get `AttachNotSupportedException`**, check four things: the right is missing (`SYS_PTRACE`), the process ID is wrong, the tool runs as another user than the service, or the JVM is so stuck that it does not react any more. In the last case, `kill -QUIT` is worth a try. The very last tool is `jhsdb jstack --pid 1`: it reads the memory from outside and needs no answer from the JVM.

| `jcmd 1 ...` | Shows |
| --- | --- |
| `help` | All commands of this JVM |
| `Thread.print` | A thread dump |
| `GC.heap_info` | Size and use of the heap |
| `GC.class_histogram` | How many objects of which class |
| `GC.heap_dump /dumps/a.hprof` | Writes a heap dump, in the file system of the **service** |
| `VM.flags`, `VM.command_line` | With which settings it really runs |
| `VM.uptime` | Seconds since the start |
| `JFR.start`, `JFR.dump` | Flight Recorder |

You may also meet the older single tools `jstack` (threads), `jmap` (heap) and `jstat` (garbage collection). `jcmd` can do nearly all of it.

An old friend is still quick: `jstat -gcutil 1 1000` prints a line each second. `O` is the share of the old part of the heap that is full, `FGC` counts the complete cleanings, `GCT` is the time for all cleanings in seconds. `O` near 100 while `FGC` climbs: the service only cleans.

### The thread dump

Each thread has a block like this:

```text title="Example"
"worker-3" #25 [130] prio=5 os_prio=0 cpu=1762.46ms elapsed=1.77s tid=0x00007f5f44007dd0 nid=130 runnable
   java.lang.Thread.State: RUNNABLE
	at Trouble.roast(Trouble.java:34)
	at Trouble.handle(Trouble.java:47)
	at Trouble.lambda$main$1(Trouble.java:61)
	...
```

| Part | Meaning |
| --- | --- |
| `"worker-3"` | The name. Good names help: `http-nio-8080-exec-7` is a request in Tomcat, `scheduling-1` a timer of Spring, `HikariPool-1 housekeeper` the care of the pool. `pool-812-thread-1` with an ever higher first number: the code makes new pools and never closes them |
| `#25` | Number inside of Java |
| `[130]` and `nid=130` | Number of the thread in Linux. **The same number stands in `top -H`** |
| `prio`, `os_prio` | Priorities, nearly never interesting |
| `cpu=1762.46ms elapsed=1.77s` | It used 1.76 seconds of CPU in 1.77 seconds of life. So it works without a pause |
| `tid=` | An address in memory, not needed |
| `RUNNABLE` | The state, see below |
| First `at` line | Where it is **now** |
| The lines below | Who called it. Read from bottom to top, this is the way to here |

| State | Meaning | Typical |
| --- | --- | --- |
| `RUNNABLE` | It works, **or it waits for the network** | A calculation, or `socketRead` in the first line |
| `BLOCKED` | It waits for a lock that another thread holds | Two threads want the same thing |
| `WAITING` | It waits without a time limit | Idle threads of a pool, this is normal |
| `TIMED_WAITING` | It waits with a time limit | `sleep`, or waiting for a connection of the pool |

**How to read a dump with 300 threads:** don't read it. Search for groups.

1. Is there the word `deadlock`? Java finds them itself and writes `Found one Java-level deadlock`.
2. Look only at the threads that do requests (`http-nio-...-exec-`, `worker-`).
3. Which line do **many of them have in common**? If 200 threads stand in `HikariPool.getConnection`, the pool is empty. If they stand in `SocketInputStream.read` below `PaymentClient.pay`, they wait for the payment service.
4. Take three dumps, 5 seconds apart. A thread that stands in the same line in all three is stuck. One photo cannot show this.

An idle service has many threads too. They stand in `LinkedBlockingQueue.take` or `ThreadPoolExecutor.getTask`. That means "waiting for work" and is healthy.

**A deadlock** is two people in a narrow corridor, each waiting for the other to step back:

```scene
title A deadlock
a person 0,0.8 "worker-1"
b person 100,0.8 "worker-2"
t lock 50,0 "till"
s lock 50,1.7 "stock"
step worker-1 takes the lock of the till. | a>t "takes" green | hi a,t
step At the same moment, worker-2 takes the lock of the stock. | b>s "takes" green | hi b,s
step Now worker-1 needs the stock too. It is taken. It waits. | a>s "waits" red | hi a
step And worker-2 needs the till. It waits too. **Nobody will ever move again.** | b>t "waits" red | hi b
```

The repair is in the code: everybody takes the locks in the same order. A restart helps only until the next time. Your part is
to deliver the dump, because it names both lines.

### High CPU: which thread is it?

1. `top -H -p 1` in the process space of the service shows **threads** instead of processes. `-H` means threads.
2. Note the number of the busy one, for example 130.
3. Search for `[130]` or `nid=130` in the thread dump. (Old versions show `nid` in hexadecimal: `printf '%x\n' 130` gives `82`.)
4. The first lines say what it is doing.

If the busy threads are called `GC Thread` or `G1 ...`, it is not your code. The garbage collector is working
without a pause, because the heap is nearly full.

### Garbage collection

A Java program makes objects all the time and never deletes one. The **garbage collector** (GC) does it: it
looks for objects that nobody can reach any more, and frees their memory.

In everyday terms: guests leave cups on the tables. Nobody asks the guests to carry them away. Now
and then, somebody goes round and takes every cup that has no guest any more. For the round, everybody must stand still for a moment.
This is a **pause** (*stop the world*).

Most objects live only for a moment, for example during one request. So the heap has two parts. New objects are in the **young** part, which
is cleaned often and quickly. What survives several cleanings moves to the **old** part.

```scene
title Two rounds through the café
n box 0,0.6 "New cups" "the program makes objects"
y folder 40,0.6 "Young" "small, quick to clean"
o folder 80,0 "Old" "large, slow to clean"
g bad 80,1.8 "Gone" "memory is free again"
step The program works and makes objects. All begin in the young part. | n>y "new" blue | hi y
step The young part is full. A short pause: who still has a guest? Most have none. | y>g "most" green | hi g
step What is still in use after several rounds moves to the old part: open sessions, caches. | y>o "a few" orange | hi o
step One day, the old part is full too. Now everything is cleaned in **one long pause**, a *full* cleaning. | o>g "what is unused" red | hi o
step If nobody lets go of a cup, nothing gets free. This is a leak, and the end is `OutOfMemoryError`. | | hi o
```

| Collector | Good for | Switch on |
| --- | --- | --- |
| **Serial** | Small containers. One thread, everything stands still | `-XX:+UseSerialGC`. Chosen by itself below 2 CPUs or about 1.8 GB |
| **G1** | The normal case, short pauses | `-XX:+UseG1GC`. Chosen by itself otherwise |
| **Parallel** | Batch jobs: highest total work, longer pauses | `-XX:+UseParallelGC` |
| **ZGC** | Very large heaps, pauses below a millisecond, uses more CPU | `-XX:+UseZGC` |

Two facts about large heaps: from about 32 GB on, Java needs 8 bytes instead of 4 for each reference. So a heap of 36 GB holds hardly more than one of 31 GB. And with ZGC, the word `Allocation Stall` in the log means that the program makes objects faster than the collector can clean. It needs more heap or more CPU.

On Java 21, ZGC cleans young and old objects separately only with `-XX:+ZGenerational`. Newer versions always do it. In G1, `-XX:MaxGCPauseMillis=200` is a wish. A very small number makes it worse: more cleanings, less work done.

**Look at it:** `-Xlog:gc` writes one line per cleaning. It costs nearly nothing and can stay on. To write into files that do not grow forever: `-Xlog:gc*:file=/logs/gc.log:time,uptime:filecount=5,filesize=20m`.

```text title="Example"
[312.408s][info][gc] GC(87) Pause Young (Normal) (G1 Evacuation Pause) 812M->301M(1024M) 6.120ms
```

| Part | Meaning |
| --- | --- |
| `[312.408s]` | Seconds since the start of the program |
| `[info][gc]` | Level and topic of the message |
| `GC(87)` | Cleaning number 87 |
| `Pause Young (Normal)` | A pause, and only the young part. `Pause Full` cleans everything |
| `(G1 Evacuation Pause)` | **The reason.** This one is the normal case in G1. `Allocation Failure` means: there was no room for a new object. `G1 Humongous Allocation`: a very large object came, at least half a region of the heap, for example a whole file in memory |
| `(System.gc())` behind `Pause Full` | Somebody has **ordered** it, a library or a tool. No lack of memory |
| `(Evacuation Failure)`, or `(Evacuation Failure: Allocation)` in newer versions, or `To-space exhausted` up to Java 17 | No free place for the objects that survive. A full cleaning often follows. The heap is too small |
| `User=0.10s Sys=0.01s Real=1.90s` (a line of its own, only with `-Xlog:gc*`) | Work and time on the clock. If `Real` is much larger, the cleaner itself had to **wait**: a CPU limit, swap, a busy server. Settings of the garbage collector do not help then |
| `812M->301M(1024M)` | Before, after, and the size of the heap |
| `6.120ms` | How long everybody stood still |

```boxes
title What the numbers tell you
row healthy
seg 812M->301M | much is freed | green
seg 6 ms | short | green
row trouble ahead
seg 990M->870M | little is freed | orange
seg Pause Full | everything stands still | orange
row the end
seg 119M->119M | nothing is freed | red
seg again and again | then OutOfMemoryError | red
```

**The number after the arrow is what the program really needs.** If it climbs for hours, you have a leak.

A rule of thumb for the size: two to three times the number that stays after a full cleaning under load. A cleaning costs time for the objects that **survive**, not for the rubbish. So a larger heap with the same living data means fewer cleanings and less CPU.

### `OutOfMemoryError`: read the words after it

| Message | Meaning | What to do |
| --- | --- | --- |
| `Java heap space` | The heap is full | Heap dump. Leak, or simply too small |
| `GC overhead limit exceeded` | It only cleans and no longer works: more than 98% of the time, for less than 2% of the memory | The same |
| `Metaspace` | Too many loaded classes | Right at the start: the limit `-XX:MaxMetaspaceSize` is too small. After days: old classes are never let go, often after several deployments in one Tomcat without a restart. `jcmd 1 VM.classloader_stats` shows who holds how many |
| `Cannot reserve ... direct buffer memory` | Memory for network and files, outside of the heap | `-XX:MaxDirectMemorySize`, often a library such as Netty |
| `unable to create native thread` | Linux gives no more threads | The limit of processes (`pids`) of the container, or thousands of threads because of a fault |
| `Requested array size exceeds VM limit` | One single list or text is too large for Java | More heap does not help. The code must work in pieces |

**Leak or one huge request?** Both end with `Java heap space`, but they look different. A leak climbs for hours or days. A huge request comes from one second to the next: somebody exports all orders of ten years, and the program loads them into memory at once. Then look at the access log of this second, and find the request in the heap dump. The repair is to work in pages or in a stream, and to limit the size.

No message and exit code 137? Then it was the kernel, not Java. See the [lesson about limits](/programming/deploying/03-running-well/).

**A file `hs_err_pid1.log` and exit code 134?** The JVM itself has crashed, usually in a library written in C. The line `Problematic frame: C [libname.so...]` names it. Send this file to a volume too: `-XX:ErrorFile=/dumps/hs_err_%p.log`.

### Three settings for every service

```bash norun
JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75 -XX:+ExitOnOutOfMemoryError -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps"
```

- `HeapDumpOnOutOfMemoryError` writes a heap dump at the moment of the fault. `HeapDumpPath` is the folder.
- The folder must be a **volume** with enough space, and the user must be allowed to write there. The dump is as large as the heap. In a container it is always called `java_pid1.hprof`, and Java never overwrites an old one. So give each pod its own folder, or the second dump is missing.
- `ExitOnOutOfMemoryError` ends the process afterwards, so that a new one can start. The exit code is 3.

### The heap dump

A heap dump (`.hprof`) is a copy of all objects. You open it with **Eclipse MAT** or VisualVM on your computer.
In MAT, the report **Leak Suspects** says in most cases directly: "one instance of `Trouble` keeps 95% of the memory".

Two words help you to read it:

- **Shallow size:** the object alone, like the weight of an empty bag.
- **Retained size:** everything that would be freed with it, like the bag with its content. This is the one that counts.

In Eclipse MAT, open the *dominator tree*. It is sorted by retained size. Take the largest object, often a map or a list, and choose *Path to GC Roots*. It shows which field or thread still holds it.

**Before the big tool, try the quick one:** `jcmd 1 GC.class_histogram` counts objects by class. Take one now and one an hour later. The class of your own project that has grown is the suspect.

In such lists, `[B` means "array of bytes" and `[Ljava.lang.Object;` "array of objects". `byte[]` and `String` are always at the top. So look for the first class with the name of your company.

:::caution[A heap dump is a secret]
It contains everything: passwords, tokens, customer data. Treat it like a copy of the database. Never attach it to a ticket, and delete it afterwards. While it is written, the service also stands still, for some seconds per gigabyte.
:::

**Take the pod out of the traffic first.** During the dump, everything stands still, and guests would wait. Change its label: `kubectl label pod NAME app=debug --overwrite`. The Service sends nobody to it any more, and the Deployment starts another one.

:::caution[The liveness check goes on]
A changed label does not stop it. If the dump needs longer than `periodSeconds` × `failureThreshold`, Kubernetes kills the container in the middle of it. So calculate before: some seconds for each gigabyte of heap. You cannot change this check in a running pod. A check with enough patience, for example one minute, must be in the Deployment **before** the trouble. And write the dump into a volume, or it is gone with the container.
:::

### Memory outside of the heap

"The heap is only at 40%, but the container dies with 137." Then look at the other boxes of the [mental model](#mental-model):

- **Threads:** each one has a stack of up to 1 MB. 800 threads can cost hundreds of megabytes.
- **Direct buffers** of network libraries. By default they may grow as large as the heap.
- **Native libraries**, for example for pictures.

Java can count by itself with **Native Memory Tracking**: start with `-XX:NativeMemoryTracking=summary`, then `jcmd 1 VM.native_memory summary scale=MB`. It costs some percent of speed. Here are some lines from our small service (we do it ourselves in step 8 of the lab):

```text title="Shortened"
Total: reserved=1493MB, committed=34MB
-                 Java Heap (reserved=128MB, committed=8MB)
-                     Class (reserved=1024MB, committed=0MB)
-                    Thread (reserved=15MB, committed=1MB)
-                      Code (reserved=242MB, committed=7MB)
```

- **`reserved`** is only a promise, like a table with a sign "reserved". It costs nothing, so do not be afraid of large numbers.
- **`committed`** is memory that Java has really taken. Compare **this** number with the limit of the container.
- `Thread` grows: too many threads. `Class` and `Metaspace` grow: classes are never let go. `Other` holds the direct buffers.
- All lines are small, but the RSS is large? Then it is a native library, which Java cannot count.

### JMX: the old window

**JMX** is the built-in way to look into a JVM and to change it while it runs. Each part of the program can show its numbers as **MBeans**. Tomcat, Kafka and many bought programs have no Actuator, but they have JMX. For Prometheus, there is the **JMX exporter**. It is an agent, so you add it with `-javaagent:` and need no change in the program. It then answers with metrics on a port of its own.

**An agent is not free.** The one of OpenTelemetry (`-javaagent:opentelemetry-javaagent.jar`) makes the start some seconds longer and needs memory and CPU. Measure before and after, and look whether it knows your Java version.

:::danger[Never open JMX without a login]
Whoever reaches an open JMX port can run any code in this JVM. Let it listen only on `localhost` and use a tunnel or `kubectl port-forward`, or switch on login and TLS. If you only want metrics, use the exporter.
:::

:::danger[Also never: the remote debugger]
An option `-agentlib:jdwp=...address=*:5005` lets a developer stop the program from far away and look at each variable. It has no login at all. In production, search for it and remove it.
:::

### Flight Recorder: the film

**Java Flight Recorder** (JFR) is built into each JVM. It writes down what happens: which methods use the CPU, pauses, waits, network calls. It costs about one percent, so you may use it in production.

```bash norun
jcmd 1 JFR.start duration=60s filename=/dumps/a.jfr
jfr view hot-methods /dumps/a.jfr
```

`duration` is the length of the film, and `filename` a file in the container of the service. `jfr view` shows a table, and `hot-methods` lists where the CPU time went. The tool `jfr` is in the JRE too. The program **JDK Mission Control** shows the same file with charts.

## Worked example

**Problem:** the CPU of a service is at 100% since 14:10. Nobody has deployed anything.

1. **Save first.** Three thread dumps into files, 5 seconds apart.
2. **Which thread?** `top -H` shows thread 130 with 99.9%.
3. **What is it doing?** `grep -A4 '\[130\]' dump1.txt` shows `RUNNABLE` and `at Trouble.roast(Trouble.java:34)`. The same line stands in dumps 2 and 3.
4. **Who sent it there?** Two lines below: `Trouble.handle(Trouble.java:47)`, a request. So a guest has started it.
5. **Which request?** The access log of the reverse proxy at 14:10 shows one call of `/roast`.
6. Now you can tell the developers: "`roast` in line 34 does not end when it is called with these values. It started at 14:10, here are the dumps." This is worth more than "Java needs too much CPU".

## Demo lab

Files are in
[`labs/programming/deploying/06-java-troubleshooting`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/06-java-troubleshooting).

```bash norun
cd ~/learn/labs/programming/deploying/06-java-troubleshooting
./setup.sh
```

The service `trouble` has 8 threads for requests, and does bad things if you ask it to:

| Address | What it does |
| --- | --- |
| `/visit` | Remembers 100 guests forever: a leak of about 10 MB |
| `/sell` and `/deliver` | At the same time: a deadlock |
| `/supplier` | Waits a minute for a supplier who does not answer |
| `/roast` | Calculates for 30 seconds |

`tools.sh NAME COMMAND` starts the second container for you, as explained above.

**1. A photo without any tool.** We send SIGQUIT and look into the log:

```bash
docker run -d --name trouble -m 512m -p 8095:8080 trouble
sleep 2
curl -s http://localhost:8095/
docker kill -s QUIT trouble
sleep 1
docker logs trouble 2>&1 | grep -A12 '"worker-1"' | cut -c1-110
curl -s http://localhost:8095/
```

```text
5bd27e0aa94fc9b36ec0fc388f81a9566f87534ee5e9294ce33b180060f64c43
ok
trouble
"worker-1" #22 [23] prio=5 os_prio=0 cpu=55.51ms elapsed=0.09s tid=0x00007f89ec0056e0 nid=23 waiting on condit
   java.lang.Thread.State: WAITING (parking)
	at jdk.internal.misc.Unsafe.park(java.base@25.0.5.1/Native Method)
	- parking to wait for  <0x00000000f82937c0> (a java.util.concurrent.locks.AbstractQueuedSynchronizer$Conditio
	at java.util.concurrent.locks.LockSupport.park(java.base@25.0.5.1/Unknown Source)
	at java.util.concurrent.locks.AbstractQueuedSynchronizer$ConditionNode.block(java.base@25.0.5.1/Unknown Sourc
	at java.util.concurrent.ForkJoinPool.unmanagedBlock(java.base@25.0.5.1/Unknown Source)
	at java.util.concurrent.ForkJoinPool.managedBlock(java.base@25.0.5.1/Unknown Source)
	at java.util.concurrent.locks.AbstractQueuedSynchronizer$ConditionObject.await(java.base@25.0.5.1/Unknown Sou
	at java.util.concurrent.LinkedBlockingQueue.take(java.base@25.0.5.1/Unknown Source)
	at java.util.concurrent.ThreadPoolExecutor.getTask(java.base@25.0.5.1/Unknown Source)
	at java.util.concurrent.ThreadPoolExecutor.runWorker(java.base@25.0.5.1/Unknown Source)
	at java.util.concurrent.ThreadPoolExecutor$Worker.run(java.base@25.0.5.1/Unknown Source)
ok
```

It still answers. The signal only asked for a dump. Now read the lines from the top:

- `WAITING (parking)`: the thread was put to sleep, like a parked car, until somebody wakes it. `waiting on condition` in the first line says the same.
- `java.base@25...` marks lines of Java itself. They are never your fault. `Native Method` means that this one is written in C.
- `parking to wait for <0x...>` names the object for which it waits. The number is only a name for this object.
- `LinkedBlockingQueue.take` is the line that tells the story: *take* something out of the queue. `worker-1` stands at an empty queue and **waits for work**. This is healthy.

**2. Make a deadlock.** We sell and deliver at the same moment. `-m 2` lets `curl` give up after 2 seconds:

```bash
curl -s -m 2 http://localhost:8095/sell & curl -s -m 2 http://localhost:8095/deliver & wait
./tools.sh trouble jcmd 1 Thread.print | grep -A8 'Found one'
./tools.sh trouble jcmd 1 Thread.print | sed -n '/^Java stack/,$p' | grep -E '^"|at Trouble\.[a-z]|lock' | head -12
```

```text
Found one Java-level deadlock:
=============================
"worker-5":
  waiting to lock monitor 0x00007ff98c0032d0 (object 0x00000000f8279fa0, a java.lang.Object),
  which is held by "worker-6"

"worker-6":
  waiting to lock monitor 0x00007ff9900032c0 (object 0x00000000f8279fb0, a java.lang.Object),
  which is held by "worker-5"
"worker-5":
	at Trouble.bothInOrder(Trouble.java:22)
	- waiting to lock <0x00000000f8279fa0> (a java.lang.Object)
	- locked <0x00000000f8279fb0> (a java.lang.Object)
	at Trouble.handle(Trouble.java:45)
	at Trouble.lambda$main$1(Trouble.java:61)
"worker-6":
	at Trouble.bothInOrder(Trouble.java:22)
	- waiting to lock <0x00000000f8279fb0> (a java.lang.Object)
	- locked <0x00000000f8279fa0> (a java.lang.Object)
	at Trouble.handle(Trouble.java:44)
	at Trouble.lambda$main$1(Trouble.java:61)
```

Java names both threads and the line in the source code. The `sed` command prints only the part after "Java stack information", and `grep` leaves out the lines of the library. Two of our eight threads are lost forever.

**3. Does the service still work?**

```bash
curl -s -m 2 -w 'status %{http_code}\n' http://localhost:8095/
```

```text
ok
status 200
```

Yes, with six threads. This is why such a fault can hide for days. Each time it happens, two more are gone, until nobody is left. That is the story with the restart every two days.

**4. Which thread uses the CPU?** We start the calculation and look at the threads with `top`. `-H` shows threads, `-b` prints plain text, `-n1` only once:

```bash
curl -s -m 1 http://localhost:8095/roast
./tools.sh trouble top -H -b -n1 -p 1 | sed -n 7,8p
./tools.sh trouble jcmd 1 Thread.print | grep -A6 '\[23\]'
```

```text
    PID USER      PR  NI    VIRT    RES    SHR S  %CPU  %MEM     TIME+ COMMAND
     23 10001     20   0 3171872  55872  24992 R  90.9   0.3   0:01.45 worker-1
"worker-1" #22 [23] prio=5 os_prio=0 cpu=1897.09ms elapsed=5.98s tid=0x00007ff9a80056e0 nid=23 runnable  [0x00007ff9f9594000]
   java.lang.Thread.State: RUNNABLE
	at Trouble.roast(Trouble.java:34)
	at Trouble.handle(Trouble.java:47)
	at Trouble.lambda$main$1(Trouble.java:61)
	at Trouble$$Lambda/0x0000000020040440.handle(Unknown Source)
	at com.sun.net.httpserver.Filter$Chain.doFilter(jdk.httpserver@25.0.5.1/Unknown Source)
```

We took the number from `top` (here 23, in the column `PID`) and searched for `[23]` in the dump. If your number is another one, put it into the command. Both lines are the same thread: `worker-1`, state `RUNNABLE` (it works), in the method `roast`, line 34.

`lambda$main$1` and `Trouble$$Lambda/0x...` with `Unknown Source` look like a fault, but they are not. These are functions without a name, for which Java makes up a name. Skip these lines.

**5. Film it.**

```bash
curl -s -m 1 http://localhost:8095/roast
./tools.sh trouble jcmd 1 JFR.start duration=5s filename=/dumps/a.jfr > /dev/null
sleep 7
docker exec trouble jfr view hot-methods /dumps/a.jfr | head -7
```

```text

                       Java Methods that Execute the Most

Method                                                          Samples Percent
--------------------------------------------------------------- ------- -------
Trouble.roast()                                                     490  99.80%
jdk.internal.event.ExceptionStatisticsEvent.commit(long, long)        1   0.20%
```

**6. A leak.** We watch the heap, let 600 guests visit, and look again:

```bash
docker rm -f trouble
docker run -d --name trouble -m 512m -p 8095:8080 trouble
sleep 2
./tools.sh trouble jcmd 1 GC.class_histogram | grep -E '#inst|Visit'
for i in 1 2 3 4 5 6; do curl -s http://localhost:8095/visit; done
./tools.sh trouble jcmd 1 GC.class_histogram | grep -E '#inst|\[B |Visit'
```

```text
trouble
85e3ccd124532743676e3a8d282ad043bda5bf51f5703dc96c9aa0cdf211b1cc
 num     #instances         #bytes  class name (module)
visits kept: 100
visits kept: 200
visits kept: 300
visits kept: 400
visits kept: 500
visits kept: 600
 num     #instances         #bytes  class name (module)
   1:         16502       60819088  [B (java.base@25.0.5.1)
  16:           600          14400  Trouble$GuestVisit
  65:             1           1416  [[B (java.base@25.0.5.1)
```

The columns are: the rank by size, how many objects, how many bytes they need together (the shallow size), and the class. `[[B` is an array of byte arrays. Our `grep` found it only by accident.

`grep` keeps the title line, the byte arrays and our own class. First there was no `GuestVisit` at all. Then: 600 objects of the class `Trouble$GuestVisit`, and about 60 MB of byte arrays. `GC.class_histogram` cleans the heap first, so everything in the list is really in use.

**7. Until the end.** Now with the settings for every service, and with the log of the garbage collector. Only `MaxRAMPercentage` is missing on purpose, so that the heap stays small and is full sooner:

```bash
docker rm -f trouble
docker run -d --name trouble -m 512m -p 8095:8080 -e JAVA_TOOL_OPTIONS="-Xlog:gc -XX:+ExitOnOutOfMemoryError -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps" trouble
sleep 2
for i in $(seq 14); do curl -s -m 5 http://localhost:8095/visit > /dev/null; done
sleep 2
docker logs trouble 2>&1 | tail -6
docker inspect -f 'code {{.State.ExitCode}}' trouble
docker cp trouble:/dumps/java_pid1.hprof . 2> /dev/null
ls -l java_pid1.hprof | awk '{print $5, $9}'
```

```text
trouble
049d1d23f1f01926023f7fc2091a9477b4a4295e341c4448c3f4757483826d5c
[2.301s][info][gc] GC(49) Pause Full (Allocation Failure) 119M->119M(123M) 2.970ms
[2.304s][info][gc] GC(50) Pause Full (Allocation Failure) 119M->119M(123M) 2.942ms
java.lang.OutOfMemoryError: Java heap space
Dumping heap to /dumps/java_pid1.hprof ...
Heap dump file created [128582170 bytes in 0.099 secs]
Terminating due to java.lang.OutOfMemoryError: Java heap space
code 3
128582170 java_pid1.hprof
```

The heap limit was 128 MB, a quarter of 512. Look at the lines with `Pause Full`: nothing is freed any more. If you have Eclipse MAT, open the file and look at "Leak Suspects".

**8. Count the memory outside of the heap.** For this, Java must be told at the start to count:

```bash
docker rm -f trouble
docker run -d --name trouble -m 512m -p 8095:8080 -e JAVA_TOOL_OPTIONS="-XX:NativeMemoryTracking=summary" trouble
sleep 2
./tools.sh trouble jcmd 1 VM.native_memory summary scale=MB | grep -E '^Total|^- '
```

```text
trouble
f588dd15a426ff00aab33f015f5a03d05b8e662b94f8fad7b5c3be0c91d51212
Total: reserved=1493MB, committed=34MB
-                 Java Heap (reserved=128MB, committed=8MB)
-                     Class (reserved=1024MB, committed=0MB)
-                    Thread (reserved=15MB, committed=1MB)
-                      Code (reserved=242MB, committed=7MB)
-                  Compiler (reserved=0MB, committed=0MB)
-                  Internal (reserved=1MB, committed=1MB)
-                    Symbol (reserved=1MB, committed=1MB)
-        Shared class space (reserved=16MB, committed=13MB, readonly=0MB)
-               Arena Chunk (reserved=1MB, committed=1MB)
-                 Metaspace (reserved=64MB, committed=1MB)
```

The first line is the sum. Java has reserved much, but really taken only what stands behind `committed`. Which part would grow if the service started 500 threads? The line `Thread`: today, 15 threads have 15 MB reserved.

**9. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What does a Java program do when it gets SIGQUIT?
2. Name three kinds of memory of a JVM that are not in the heap.
3. What is the difference between `BLOCKED` and `WAITING`?

**Apply**

4. Write down the commands to save three thread dumps, 5 seconds apart, into files `dump1.txt` to `dump3.txt`.
5. Explain each part: `GC(12) Pause Full (Allocation Failure) 498M->471M(512M) 812.440ms`. Is it healthy?
6. A container has a limit of 1 GiB. The heap is set to 75%. The service has 400 threads. Is there enough room?

**Troubleshoot**

7. 200 threads with the name `http-nio-8080-exec-...` are `TIMED_WAITING` in `HikariPool.getConnection`. What is the state of the service, and where do you look next?
8. `jcmd 1 Thread.print` says `AttachNotSupportedException`. Name two possible reasons.
9. The heap goes down to 300 MB after each cleaning, for weeks. The container still dies with 137 now and then. What do you check?

**Design**

10. What should happen automatically, before Kubernetes restarts a service that stands still?
11. The team wants to restart the service every night against a leak. What do you say?
12. Who may read heap dumps, and where should they be stored?

<details>
<summary>Solutions</summary>

1. It prints a thread dump to its output and goes on.
2. Metaspace, code cache, thread stacks, direct buffers.
3. `BLOCKED` waits for a lock that another thread holds. `WAITING` waits until somebody wakes it, for example an idle thread that waits for work.
4. `for i in 1 2 3; do ./tools.sh trouble jcmd 1 Thread.print > dump$i.txt; sleep 5; done`
5. The twelfth cleaning, a full one, because there was no room for a new object. From 498 to 471 MB, of 512 MB, in 812 milliseconds. Not healthy: little is freed, and everything stood still for nearly a second.
6. The heap may take 768 MB. 256 MB remain for everything else. 400 stacks can take up to 400 MB in the worst case, although mostly much less is really used. It is tight. Fewer threads or a smaller percentage.
7. All requests wait for a connection to the database. Look who holds the connections: the few threads that stand in a query or in another call, and slow queries in the database.
8. The right to look into the process is missing (`SYS_PTRACE`), the wrong process ID, another user, or the JVM is so stuck that it does not react. Then SIGQUIT or `jhsdb` remains.
9. Memory outside of the heap: threads, direct buffers, native libraries. Native Memory Tracking helps. And check whether `OOMKilled` is true at all.
10. A thread dump into the log or a file, for example by a `preStop` hook or by monitoring. Only the restart alone destroys the evidence.
11. It is allowed as a first aid with a date on which it ends. Take histograms on two days, and give the growing class to the developers.
12. Only the few people who may also see the production data. In a protected, encrypted place, deleted after some days.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "Port 8096 is open, but `curl -m 5 http://localhost:8096/` gets no answer.
The container is up. The log has only the line from the start. The CPU does nothing. I have not restarted it yet."

Find out what it is doing, name the line of code, and say what the developers must change.

<details>
<summary>Solution</summary>

1. Take a photo: `./tools.sh broken jcmd 1 Thread.print > dump.txt`.
2. No deadlock: `grep -c deadlock dump.txt` prints 0.
3. Look at the workers: `grep -A7 '^"worker' dump.txt`. All eight are `TIMED_WAITING (sleeping)`, and the first line of the project is `at Trouble.callSupplier(Trouble.java:28)`.
4. Count them: `grep -c 'Trouble.callSupplier' dump.txt` prints 8. The service has 8 threads. So nobody is left for other guests.
5. **The reason:** a call to another service without a timeout. In the code it is a `sleep` of one minute. In real life, this line would be a network call.
6. **For the developers:** set a timeout of a few seconds for each call to another system. Better still, limit how many threads may wait for this one supplier, so that the rest stays free.
7. **For now:** a restart frees the threads, but if the supplier is still silent, it happens again. If possible, switch off this function.

More threads would only move the moment at which it happens.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A service does not answer, CPU is at 0%. What do you take first?
- A heap dump
+ A thread dump
- A restart
! It is quick, harmless, and shows for what everybody waits.

? Type the signal name that makes a JVM print its threads (without `SIG`).
~ QUIT
~ SIGQUIT
! `docker kill -s QUIT NAME`. The process goes on.

? In the log of the garbage collector stands `700M->690M(720M)`. What does it mean?
- The heap has grown
+ Only little was freed, and the heap is nearly full
- 10 MB are free
! The number after the arrow is what is really in use.

? Type the JDK tool that sends commands to a running JVM.
= jcmd
! `jstack` and `jmap` are the older single tools.

? What is a deadlock?
- A thread that needs too much CPU
+ Two threads that wait for each other forever
- A full heap
! Java finds it itself and writes it into the thread dump.

? 200 request threads stand in the same line, waiting for an answer of the payment service. What is missing?
- More memory
+ A timeout for this call
- A faster garbage collector
! Without a timeout, one slow partner takes all threads.

? Which list should you compare after an hour to find a leak?
+ `GC.class_histogram`
- `VM.flags`
- `docker images`
! The class that grows and grows is the suspect.

? What must you remember about a heap dump?
- It can be sent to anybody
+ It contains passwords and customer data
- It is always small
! It is a copy of everything in memory.

? The heap is at 40%, and the container was killed for its memory. Where is the rest?
+ Outside of the heap: threads, buffers, classes
- On the disk
- In another container
! The limit of the container counts everything, the heap limit only a part.

? Type the exit code of a JVM that was ended by `-XX:+ExitOnOutOfMemoryError`.
= 3
! We saw it in step 7 of the lab.
```

## Common mistakes

- **Restarting first.** The evidence is gone, and it will happen again.
- **One thread dump only.** Three show what does not move.
- **Raising `-Xmx` against every `OutOfMemoryError`**, also if it says `Metaspace` or `native thread`.
- **A heap dump folder without a volume.** The file disappears with the container.
- **Tuning the garbage collector** with ten options from an old article. Heap size and the choice of the collector are enough in nearly all cases.

## In production

- **Metrics:** heap after cleaning, pause times, number of threads, busy threads of the web server, waiting requests of the pool. Spring Boot delivers all of them through Actuator. A guide for the cleaning: `rate(jvm_gc_pause_seconds_sum[5m])` of 0.02 means that 2 percent of the time everybody stands still. Below that is healthy, and above 0.1 you must act.
- **Alarm on waiting, not on CPU.** A service that stands still looks very healthy on a CPU chart.
- **Most requests are quick, some are very slow?** Split first, then compare. A trace, or the times by address and by copy, shows **where** the time goes. Then lay the slow moments beside the other charts, in this order: pauses of the garbage collector, throttling, waiting for the pool, busy threads, slow partners.
- **Let the film run all the time:** `-XX:StartFlightRecording=maxage=6h,maxsize=200m` keeps the last six hours, or less if 200 MB are full earlier. After a fault, `jcmd 1 JFR.dump filename=/dumps/night.jfr` saves them. So you have the film of a moment for which nobody was there.
- **Kubernetes:** `kubectl debug` with a JDK image is the second container of this page. Try it before you need it at night.

## The same idea in other languages

[Go](/programming/go/19-debugging/) prints all goroutines after SIGQUIT too, but then it **ends**. Node.js has only one main thread, so there you look at the event loop instead. For .NET, the tools are called `dotnet-stack`, `dotnet-gcdump` and `dotnet-trace`. For [Python](/programming/python/19-debugging/), `py-spy dump` shows the threads from outside.

## Oral questions

1. *A Java service hangs. What do you do?* Strong answer: save thread dumps before the restart, look for deadlocks and common lines, name what they wait for, then act. ([The thread dump](#the-thread-dump))
2. *How do you find a memory leak?* Strong answer: the low points climb, two histograms, a heap dump, retained size, protect the file. ([The heap dump](#the-heap-dump))
3. *Explain garbage collection to a colleague.* Strong answer: reachable or not, young and old, pauses, the log line. ([Garbage collection](#garbage-collection))
4. *How do you look into a container that has only a JRE?* Strong answer: SIGQUIT, a second container with a shared process space, `kubectl debug`. ([How to reach the tools](#how-to-reach-the-tools))
5. *Why does a container die although the heap is not full?* Strong answer: memory outside of the heap, and how to measure it. ([Memory outside of the heap](#memory-outside-of-the-heap))

## Cheat sheet

| Question | Command |
| --- | --- |
| What is it doing? | `docker kill -s QUIT NAME`, or `jcmd 1 Thread.print` |
| Which thread uses CPU? | `top -H -p 1`, then search `[NUMBER]` in the dump |
| How full is the heap? | `jcmd 1 GC.heap_info` |
| What is in it? | `jcmd 1 GC.class_histogram \| head -20` |
| Save everything | `jcmd 1 GC.heap_dump /dumps/a.hprof` |
| With which settings? | `jcmd 1 VM.command_line`, `VM.flags` |
| Film | `jcmd 1 JFR.start duration=60s filename=/dumps/a.jfr` |

Before a restart: three thread dumps, one histogram, the last log lines, `docker inspect`.

## Primary sources

- [The `jcmd` command](https://docs.oracle.com/en/java/javase/25/docs/specs/man/jcmd.html) and [the `jfr` command](https://docs.oracle.com/en/java/javase/25/docs/specs/man/jfr.html)
- [Oracle: troubleshooting guide](https://docs.oracle.com/en/java/javase/25/troubleshoot/)
- [Oracle: garbage collection tuning guide](https://docs.oracle.com/en/java/javase/25/gctuning/)
- [Eclipse Memory Analyzer](https://eclipse.dev/mat/)
- [Kubernetes: debug running pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/)

```next
You can look into a running Java program, name the line on which it stands, and say what the developers must change. Many people with years of Java cannot do that.
The next café used Windows for everything. Its cash desk is a folder with 40 files that end in `.dll`, and a note: "Needs IIS". Does it, really?
/programming/deploying/07-dotnet-basics/ | .NET basics for operations
```
