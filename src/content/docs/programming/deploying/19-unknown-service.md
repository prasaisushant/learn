---
title: Repair an unknown service
description: A method for faults in programs that you have never seen, without the source, without a log, in any language. Processes, sockets, open files and system calls.
sidebar:
  order: 19
---

*Tested with Docker 29.10, strace and ss from the image `nicolaka/netshoot:v0.15`. All output is from the lab.*

```story
The envelope contains a key, an address and no name. In the cellar of the theatre café stands a small server. On it runs a program called `kasse2`. It prints the tickets.
There is no source. There is no manual. There is no log. The man who wrote it was "the cousin of somebody".
"Since this morning, each ticket takes three seconds," says the lady at the counter. "Before, it was at once. The evening show begins at eight." It is ten past six.
```

```guess
? You have a program without source, without a log, and in an unknown language. It is slow. Can you find out what it waits for?
- No, you need the source
- Only the vendor can
+ Yes, because it must ask Linux for everything
! A program can calculate alone. But for each file, each connection and each pause, it must ask the kernel. And the kernel tells you, if you know how to ask.
```

## The basics first

Think of a program as a guest in a hotel room. You cannot look inside. But for food, telephone and taxi, he must call the reception. **If you sit at the reception, you know nearly everything about him.** The reception is the kernel, and a call is named **system call**.

```scene
title Listen at the reception
p box 0,1 "kasse2" "unknown"
k house 50,1 "Kernel" "the reception"
f file 100,0 "Files"
n internet 100,1 "Network"
c clock 100,2 "Time"
y eye 50,2 "You" "strace"
step The program wants to read a file. It cannot do it alone, it must ask. | p>k "open" blue ; k>f | hi p
step It wants to talk to another server. It must ask. | p>k "connect" blue ; k>n | hi p
step It wants to sleep. It must ask. | p>k "sleep" blue ; k>c | hi p
step You listen at the reception. You see each question, each answer, and **how long it took**. | y>k "listen" green | hi y
```

And there are only a few reasons for "slow" or "dead". Every program in the world does one of these things at each moment:

```cards
gear | It calculates | CPU is high. State R
clock | It waits | CPU is low, and somebody does not answer. State S or D
bad | It is gone | Exit code. Somebody or something ended it
yes | It works | And the fault is before or behind it
```

Your first question is always: **which of the four?**

:::tip[First visit?]
Do the [lab](#demo-lab) at once, before you read on. It is a detective story, and every tool is explained there. After it, the method below will feel like your own.
:::

## Why this matters

In this course, you have learned how ten languages behave. Your company will have an eleventh. Or it is Java, but the special tools are not in the image. The method on this page always works, because it asks Linux and not the language. It is also the most frequent task in job interviews: "A service is slow. What do you do?"

## Objectives

After this page you can:

- put any fault into one of four classes in one minute
- describe an unknown process: its program, settings, files, connections, limits
- find out what it waits for, with `ss`, `/proc` and `strace`
- look into a container that has no shell
- choose the smallest repair, prove that it works, and write it down

## Prerequisites

- [From code to a running service](/programming/deploying/01-from-code-to-service/): the five questions
- [Memory, CPU and a clean stop](/programming/deploying/03-running-well/): exit codes
- [C and C++](/programming/deploying/15-c-and-cpp/): static programs, and why there may be nothing in the image
- Linux: processes, files, ports

## Mental model

```mermaid
flowchart TB
  U["What do the users see?<br/>Since when? All of them?"] --> P{"Does the<br/>process exist?"}
  P -->|no| E["Exit code,<br/>last log lines,<br/>start it under strace"]
  P -->|yes| C{"CPU?"}
  C -->|high| H["It calculates:<br/>profiler of the language"]
  C -->|low| W["It waits:<br/>for whom?<br/>ss, /proc, strace"]
  C -->|nothing arrives| N["The way to it:<br/>port, address,<br/>proxy, DNS"]
  E --> R[Smallest repair]
  H --> R
  W --> R
  N --> R
  R --> B["Prove it,<br/>write it down"]
```

## In depth

### The eight steps

1. **What do the users see?** In their words. All users or some? Always or sometimes? **Since when?**
2. **What has changed at this time?** New version, settings, certificate, more guests, a neighbour. Most faults have a change as the reason. If there are forty commits in between, `git bisect` halves them again and again until one is left.
3. **Can I see it myself?** One command that shows the fault, for example `curl -w`. Without it, you never know if you are finished. For "it works on my computer", one test halves all possible reasons: start **the same image** with the same settings on your computer. If it fails there too, the image is the reason. If not, the surroundings are: variables, rights, network, limits.
4. **Which class?** Calculates, waits, gone, or works.
5. **One guess, one test.** Write down what you expect **before** you look. If it is not so, the guess was wrong, and this is progress.
6. **The smallest repair.** First help the guests, then search for the deeper reason. Restarting is allowed, but **save the traces first**: log, `ps`, `ss`, a dump. After the restart, they are gone.
7. **Prove it.** The same command from step 3.
8. **Write it down.** Four lines: what was seen, reason, repair, what we do so that it does not come again.

:::caution
Change **one** thing at a time. If you change three things and it works, you do not know why, and you now have two unknown changes in production.
:::

### Who is this process?

Linux has a folder for each process: `/proc/NUMBER`. In a container, the main program usually has the number 1.

| Path | What it tells |
| --- | --- |
| `/proc/1/exe` | The program file |
| `/proc/1/cmdline` | The start command |
| `/proc/1/environ` | The variables at the start, separated by zero bytes |
| `/proc/1/cwd` | The current folder |
| `/proc/1/fd/` | Everything that is open: files, connections, pipes |
| `/proc/1/limits` | Its limits, for example `Max open files` |
| `/proc/1/status` | State, memory (`VmRSS`), number of threads |
| `/proc/1/root/` | Its file system. So you can look into its container from outside |

These four lines give you the family of the language, even without any file of the source:

| You see | Family |
| --- | --- |
| `exe` is `java`, `dotnet`, `node`, `python3`, `php-fpm`, `ruby`, `perl`, `beam.smp` | The name says it. Take the special tools of the language |
| `file` says "statically linked", and many threads | Probably Go |
| "statically linked", one thread, very small | C, Rust or similar |
| "dynamically linked", `ldd` shows `libstdc++` | C++ |

### Which state?

`ps -o pid,stat,time,args` shows a letter for the state:

| Letter | Meaning | What you think |
| --- | --- | --- |
| `R` | Runs, or wants to | It calculates. Is `TIME` growing? |
| `S` | Sleeps, can be woken up | It waits for something. This is also the normal state of a server without guests |
| `D` | Sleeps deeply, in the kernel | Nearly always disk or network storage. Cannot even be killed |
| `T` | Stopped | Somebody pressed Ctrl+Z, or a debugger holds it |
| `Z` | Zombie, already finished | Its parent does not collect it. The parent has the fault |

### For whom does it wait?

`ss` shows the connections (*sockets*) of a machine or a container:

| Command | Shows |
| --- | --- |
| `ss -tlnp` | Who listens (`-l`), TCP only (`-t`), numbers instead of names (`-n`), with the process (`-p`) |
| `ss -tan` | All TCP connections (`-a`) with their state |

| State | Meaning |
| --- | --- |
| `LISTEN` | An open door. **Recv-Q** here is the number of guests who wait and whom nobody has taken yet. More than 0 for a longer time: the program does not keep up |
| `ESTAB` | An open connection |
| `SYN-SENT` | We are knocking, **and nobody answers.** A firewall, a wrong address, a dead server |
| `CLOSE-WAIT` | The other side has hung up, and our program has not noticed it. Many of them: a fault in the program |
| `TIME-WAIT` | Normal rest after the end |

Two different kinds of "no" when connecting:

- **`Connection refused`, at once:** the machine is there, but nobody listens on this port. Program not started, or wrong port.
- **Nothing for a long time, then `timeout` or `No route to host`:** the packets get lost. Wrong address, machine gone, or a firewall.

### Sit at the reception: strace

```bash norun
strace -T -p 1
strace -f -T -e trace=network,openat -p 1
strace -c -p 1
strace ./program
```

| Option | Meaning |
| --- | --- |
| `-p 1` | Listen to the running process 1 |
| `-T` | At the end of each line, how long the call took, in `<seconds>` |
| `-f` | Also child processes and threads. Nearly always needed, except for very simple programs |
| `-e trace=network,openat` | Only these calls |
| `-c` | Do not print each call, but a table with the sums. End with Ctrl+C. It counts only the CPU time in the kernel |
| `-c -w` | The same table, but with the real time, **including the waiting** |
| `-o FILE` | Write into a file |
| No `-p` | Start the program under observation. For programs that end at once |

How you read one line:

```text
openat(AT_FDCWD, "/data/tickets.log", O_WRONLY|O_CREAT|O_APPEND, 0666) = 6 <0.000033>
```

`openat` is the name of the call. In the brackets stand the questions: which file, for writing. After the `=` comes the answer: 6, the number under which the file is now known. A `-1` is an error, and its name follows.

| Call | Meaning |
| --- | --- |
| `openat` | Open a file |
| `read`, `write` | Read or write. The first number says from or to which open thing |
| `socket`, `connect` | Make a connection to somebody |
| `accept` | Wait for a guest |
| `poll`, `epoll_wait`, `select` | Wait for one of many things |
| `futex` | A thread waits for another thread. A lock |
| `clock_nanosleep` | Sleep |
| `access`, `stat` | Is this file there? |
| `execve` | Start a program |

| Error | Meaning |
| --- | --- |
| `ENOENT` | There is no such file. Often harmless: programs search in several places |
| `EACCES`, `EPERM` | Not allowed |
| `ECONNREFUSED`, `ETIMEDOUT`, `EHOSTUNREACH` | The three kinds of "no" of the network |
| `ENOTFOUND` (Node.js), `UnknownHostException` (Java) | The **name** was not found. Nobody has even tried to connect. Look at the spelling, the namespace, the Docker network |
| `EMFILE` | This process has too many files open |
| `ENOSPC` | The disk is full |
| `EAGAIN` | "Nothing there now, ask later." Normal, no fault |

:::caution[strace in production]
`strace` stops the program at each call for a moment. A busy program can become many times slower. Use it for a few seconds, with `-e`, on one copy of several. What passes by can also contain passwords and data of customers. Tools with **eBPF** (`bpftrace`, `execsnoop`, `tcpconnect`) disturb much less.
:::

### Containers without a shell

Images with only one program have no `ls`, no `sh`. `docker exec` does not help. But you can put a **box of tools beside it**, which shares its processes and its network:

```bash norun
docker run --rm -it --pid container:NAME --network container:NAME \
  --cap-add SYS_PTRACE nicolaka/netshoot:v0.15
```

| Part | Meaning |
| --- | --- |
| `--pid container:NAME` | See its processes. Its program is number 1 |
| `--network container:NAME` | Have its network. `localhost` is its `localhost` |
| `--cap-add SYS_PTRACE` | The right to observe other processes. Needed for `strace` and `/proc/1/root` |

In Kubernetes, it is one command:

```bash norun
kubectl debug -it POD --image=nicolaka/netshoot:v0.15 --target=CONTAINER --profile=general
```

`--target` names the container whose processes you want to see. `--profile` decides about the rights of the tool box: `general` is enough for `strace`, `sysadmin` is nearly everything, and many clusters forbid it.

And from the outside, without any tools: `docker cp NAME:/path .` copies files out of a container, also out of one that has stopped.

### When it calculates

If the CPU is high, `strace` shows little, because the program does not ask anybody. Then you need the inside:

| Language | One look inside |
| --- | --- |
| Java | `jcmd 1 Thread.print`, see [Java troubleshooting](/programming/deploying/06-java-troubleshooting/) |
| .NET | `dotnet-stack`, `dotnet-trace`, see [ASP.NET Core](/programming/deploying/08-dotnet-production/) |
| Node.js | `node --cpu-prof`, or the inspector, see [Node.js in production](/programming/deploying/10-nodejs-production/) |
| PHP | The slow log of PHP-FPM, see [PHP](/programming/deploying/13-php/) |
| Ruby | `rbspy` |
| Python | `py-spy` |
| Go | `pprof`, if the developers have built it in: `go tool pprof http://HOST:PORT/debug/pprof/profile`. Otherwise `perf` |
| C, C++, Rust | `perf top`, `gdb -p`, see [C and C++](/programming/deploying/15-c-and-cpp/) |

All of them answer the same question: **where is it, again and again, when I look?** Take three pictures with five seconds between them. What stands in all three is your suspect.

**And if the memory grows?** Then the question is: who has asked for it? Java, .NET and Node.js can write a picture of the heap. Python has `tracemalloc`. For machine code, there is **heaptrack**, or the profiler in **jemalloc**. Rust frees memory by itself, but it can grow too: a list or a queue that nobody shortens is no fault in the language.

### Faults that look like something else

| It looks like | It often is |
| --- | --- |
| "The program is slow" | DNS. The first name server is dead, and each question waits 5 seconds |
| "It hangs since midnight" | A lock file, or a full disk after the backup |
| "It works, but not from outside" | It listens on `127.0.0.1` instead of `0.0.0.0` |
| "It fails after some hours, a restart helps" | Something is not closed: files, connections, memory |
| "It fails for some users" | One of several copies is ill, or one server with several copies: older processor, busy neighbours. Move one pod away as a test |
| "Certificate not valid" | The clock is wrong, or the intermediate certificate is missing |
| "Exactly 30, 60 or 300 seconds" | A time limit. Search for the setting with this number |
| "Everything is good, but data is missing" | The program ignores an error when writing |

**Four reasons that programs share:**

- **An outgoing call without a time limit.** The partner is slow, and everybody waits with it. In Java all threads stand in `socket read`, in Gunicorn the master kills the workers after 30 seconds, in Node.js the memory grows. Each call to somebody else needs a limit. Test it with a slow partner.
- **A question to the database without an index.** With the ten rows of the test it is quick, with ten million it reads the whole table. `EXPLAIN (ANALYZE)` in front of the question shows it: `Seq Scan`, and a huge number at `Rows Removed by Filter`. **Careful:** `ANALYZE` really runs the command. Never put it in front of an `UPDATE` or `DELETE` in production. `EXPLAIN` alone only shows the plan.
- **Status 499 in the log of nginx.** The visitor, or the service that asked, did not want to wait any longer. Your program still finishes the work. If the other side tries again, the order is there twice. Against this, the caller sends the same key with each try, and the service answers a known key with the first order. Count 499 as a fault, because your program itself reports a success.
- **Redis stands still.** It does one command at a time. One long script, or `KEYS *`, stops all others.

## Worked example

**Problem:** a web shop answers each request after 5.02 seconds. Before, it was 20 milliseconds. No update, CPU at 1%.

1. **Class:** low CPU, so it waits. The number is nearly constant: 5 seconds. This smells of a time limit, not of too much work.
2. **Guess:** 5 seconds is the usual waiting time for a DNS server. **Test:** in the tool box, `time getent hosts db.internal` needs 5.01 seconds.
3. **Look:** `/etc/resolv.conf` has two lines `nameserver`. `dig @10.0.0.2 db.internal` gets no answer, `dig @10.0.0.3 db.internal` answers at once. The first one is dead, and each question tries it first.
4. **What has changed?** The colleague from the network team: "We have replaced .2 yesterday evening."
5. **Smallest repair:** take .2 out of the list. 20 milliseconds again.
6. **Written down:** alarm on each single name server, not only on "DNS works". And the program should keep its connections to the database instead of asking for the address each time.

Nobody had to look into the shop at all.

## Demo lab

It is ten past six. Files are in
[`labs/programming/deploying/19-unknown-service`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/19-unknown-service).

```bash norun
cd ~/learn/labs/programming/deploying/19-unknown-service
./setup.sh
```

There is a folder `secret/` with the source. **Do not open it.** The cousin of somebody has not given it to you.

**1. See the fault yourself.**

```bash
curl -s -w 'connected after %{time_connect} s, answer after %{time_starttransfer} s\n' http://localhost:8190/
docker logs cellar
docker exec cellar ls 2>&1 | grep -o 'exec: .*'
```

```text
ticket 1
connected after 0.000175 s, answer after 3.078163 s
exec: "ls": executable file not found in $PATH
```

Connected at once, but the answer needs three seconds. The log is empty, and there is no `ls` in the container.

**2. Which class?**

```bash
docker top cellar -o pid,stat,time,args
docker stats --no-stream --format 'CPU {{.CPUPerc}}, memory {{.MemUsage}}' cellar
```

```text
PID                 STAT                TIME                COMMAND
16514               Ss                  00:00:00            /opt/bin/kasse2
CPU 0.00%, memory 1.02MiB / 15.71GiB
```

State `S`, no CPU, about one megabyte of memory. It does not calculate. **It waits.** For whom?

**3. The box of tools.** `tools.sh` contains the long `docker run` line from above. Everything after it runs beside the unknown program:

```bash
./tools.sh ls -l /proc/1/exe /proc/1/fd
./tools.sh file -L /proc/1/exe
./tools.sh ls /proc/1/root/etc
./tools.sh cat /proc/1/root/etc/theatre.conf
```

```text
lrwxrwxrwx    1 1000     root             0 Dec 24 10:40 /proc/1/exe -> /opt/bin/kasse2

/proc/1/fd:
total 0
lrwx------    1 1000     root            64 Dec 24 10:40 0 -> /dev/null
l-wx------    1 1000     root            64 Dec 24 10:40 1 -> pipe:[818104]
l-wx------    1 1000     root            64 Dec 24 10:40 2 -> pipe:[818105]
lrwx------    1 1000     root            64 Dec 24 10:40 3 -> socket:[821286]
l-wx------    1 1000     root            64 Dec 24 10:40 5 -> /data/tickets.log
/proc/1/exe: ELF 64-bit LSB executable, x86-64, version 1 (SYSV), statically linked, for GNU/Linux 3.2.0, stripped
hostname
hosts
license.key
mtab
resolv.conf
theatre.conf
stamps=172.30.77.10
data=/data/tickets.log
```

In `fd` you see everything that is open. `0`, `1` and `2` are input, output and errors, and the two pipes lead to the log of Docker. The socket at `3` is the open door. `r` and `w` in front say whether it is open for reading or writing. A gap in the numbers only means that something was closed.

Now you know a lot: machine code, everything in one file, one thread, probably C. It has settings in `/etc/theatre.conf`, writes into `/data/tickets.log`, and there is an address in it: `172.30.77.10`, named `stamps`.

**4. Who listens, and who is knocking?** We send four guests at the same time, and look after one second:

```bash
./tools.sh ss -tlnp
for i in 1 2 3 4; do curl -s -o /dev/null http://localhost:8190/ & done
sleep 1
./tools.sh ss -tan state listening state syn-sent
wait
```

```text
State  Recv-Q Send-Q Local Address:Port  Peer Address:PortProcess                       
LISTEN 0      64           0.0.0.0:7000       0.0.0.0:*    users:(("kasse2",pid=1,fd=3))
LISTEN 0      4096      127.0.0.11:36147      0.0.0.0:*                                 
State    Recv-Q Send-Q Local Address:Port  Peer Address:Port
LISTEN   3      64           0.0.0.0:7000       0.0.0.0:*   
LISTEN   0      4096      127.0.0.11:36147      0.0.0.0:*   
SYN-SENT 0      1        172.30.77.2:45058 172.30.77.10:9000
```

Two clues in one picture. `SYN-SENT` to `172.30.77.10:9000`: our program knocks there, and nobody opens. And `Recv-Q 3` at port 7000: three guests are standing in the queue, because the program can only serve one at a time. (`127.0.0.11` is no clue. It is the small DNS server that Docker puts into each container of an own network.)

**5. The proof.** We listen at the reception, and send one guest after two seconds:

```bash
(sleep 2; curl -s -o /dev/null http://localhost:8190/) &
./tools.sh timeout 7 strace -T -p 1 2>&1 | grep -vE 'attached|detached|lseek|fstat'
wait
```

```text
accept(3, NULL, NULL)                   = 4 <1.870753>
read(4, "GET / HTTP/1.1\r\nHost: localhost:"..., 2048) = 77 <0.000053>
socket(AF_INET, SOCK_STREAM, IPPROTO_IP) = 10 <0.000044>
connect(10, {sa_family=AF_INET, sin_port=htons(9000), sin_addr=inet_addr("172.30.77.10")}, 16) = -1 EHOSTUNREACH (Host is unreachable) <3.075251>
close(10)                               = 0 <0.000169>
openat(AT_FDCWD, "/data/tickets.log", O_WRONLY|O_CREAT|O_APPEND, 0666) = 10 <0.000029>
write(10, "1798108831 ticket 6 stamp 0\n", 28) = 28 <0.000074>
write(4, "HTTP/1.1 200 OK\r\nConnection: clo"..., 47) = 47 <0.000152>
close(4)                                = 0 <0.000058>
```

Read it like a story. A guest comes (`accept`), asks (`read`). The program wants to call somebody (`connect`), and after `<3.0...>` seconds hears `EHOSTUNREACH`: there is no such machine. Then it writes the ticket and answers, as if nothing had happened. Three seconds, found.

**6. Where is the stamp server?** Look around in the network:

```bash
docker network inspect -f '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{println}}{{end}}' theatre
./tools.sh nc -zv -w 2 172.30.77.20 9000
```

```text
cellar 172.30.77.2/24
stamps 172.30.77.20/24

Connection to 172.30.77.20 9000 port [tcp/*] succeeded!
```

(`nc -zv` only knocks and tells if somebody opens, `-w 2` waits two seconds at most.) There it is, at `.20`. Somebody has moved it this morning, and has told nobody. The settings are in `my.conf`:

```bash
sed -i 's/77.10/77.20/' my.conf
./run.sh
sleep 1
curl -s -w 'answer after %{time_starttransfer} s\n' http://localhost:8190/
```

```text
ticket 1
answer after 0.001332 s
```

Half past six. The lady at the counter smiles. You could go home now.

**7. But you are careful, and try one hundred tickets.**

```bash
for i in $(seq 100); do curl -s http://localhost:8190/; done | sort | uniq -c | sort -rn | head -3
```

```text
     42 error 7
      1 ticket 9
      1 ticket 8
```

`error 7`, 42 times. (`uniq -c` counts equal lines.) Was this also there before? At three seconds per ticket, nobody ever sold so many in one evening. **The first fault has hidden the second one.**

**8. The same method again.** Not slow, no CPU, still running. What does it say at the reception?

```bash
(sleep 2; curl -s -o /dev/null http://localhost:8190/) &
./tools.sh timeout 4 strace -T -p 1 2>&1 | grep openat
wait
./tools.sh grep 'open files' /proc/1/limits
./tools.sh sh -c 'ls -l /proc/1/fd | grep -o "/data.*" | sort | uniq -c'
```

```text
openat(AT_FDCWD, "/data/tickets.log", O_WRONLY|O_CREAT|O_APPEND, 0666) = -1 EMFILE (No file descriptors available) <0.000024>
Max open files            64                   64                   files     
     59 /data/tickets.log
```

`EMFILE`: too many open files. The limit is 64, and 59 of the open things are **the same file**. The program opens it for each ticket and never closes it. This is a real fault in the program, a *leak*.

**9. A repair without the source.** You cannot correct it. But you can buy time. The limit comes from outside, so you can raise it. Our `run.sh` has the option for it, and takes the number from the variable `FILES`:

```bash
grep -o 'ulimit nofile=[^ ]*' run.sh
```

```text
ulimit nofile="${FILES:-64}:${FILES:-64}"
```

(`${FILES:-64}` means: the value of `FILES`, or 64 if there is none.) So `FILES=4096` becomes `docker run --ulimit nofile=4096:4096`. The first number is the soft limit, the second one the hard limit, the same two that you have just seen in `/proc/1/limits`. For a service of systemd, the line is `LimitNOFILE=4096`. What do you need? About 300 tickets in one evening:

```bash
FILES=4096 ./run.sh
sleep 1
for i in $(seq 300); do curl -s http://localhost:8190/; done | grep -c ticket
./tools.sh sh -c 'ls /proc/1/fd | wc -l'
```

```text
300
304
```

Good for 4,000 tickets. With a restart each night, that is enough for a long time. It is no beautiful repair, but an honest one, if you **write it down**: what it is, why, and when it would break.

**10. Clean up** when you have done the exercises: `./teardown.sh`. (The break-fix scenario needs the image of the setup.)

## Exercises

**Recall**

1. Name the four classes, and how you recognise each one.
2. What does `SYN-SENT` say, what does `CLOSE-WAIT` say?
3. What is the difference between `Connection refused` and a timeout?

**Apply**

4. In the lab, look at `/data/tickets.log` with `./tools.sh`. Which tickets have the stamp number 0, and why?
5. Write the strace command for a Java program with the number 1: only network calls, with times, for ten seconds.
6. Use `strace -c -w` for five seconds in the lab, while a loop is ordering tickets. Which call needs most of the time?

**Troubleshoot**

7. `ps` shows the state `D` for ten minutes, and `kill -9` does nothing. What do you suspect?
8. `ss -tlnp` in the container shows `127.0.0.1:3000`. From outside, there is no answer. Why?
9. `strace -p 1` on a Java program shows only one line: `futex(...`. Then nothing. What did you forget?

**Design**

10. Write the four lines of the report for the theatre café, for step 8 of the method.
11. Which three alarms would have told you about both faults before the lady at the counter?
12. There is no time to rewrite `kasse2`, but it is important. What do you put around it, so that you can sleep?

<details>
<summary>Solutions</summary>

1. Calculates: high CPU, state `R`. Waits: low CPU, state `S` or `D`. Gone: no process, exit code. Works: it answers well if you ask it directly, so the fault is before or behind it.
2. `SYN-SENT`: we want to connect, and nobody answers. `CLOSE-WAIT`: the other side has ended, and our program did not close its side.
3. Refused comes at once: the machine is there, the port is closed. Timeout: no answer at all, because of the address, the machine or a firewall.
4. Those from before the repair in step 6. The program could not reach the stamp server, wrote 0 and told nobody. The data are wrong, and somebody must know this. A slow program was not the only damage.
5. `timeout 10 strace -f -T -e trace=network -p 1`. The `-f` is needed, because Java has many threads.
6. For example (after step 9): `for i in $(seq 2000); do curl -s -o /dev/null http://localhost:8190/; done &` and then `./tools.sh timeout 5 strace -c -w -p 1`. (Without `-w`, the table shows only the time of work in the kernel, and not the waiting.) It is `accept`: most of the time, the program waits for the next guest. So it is healthy.
7. Disk or network storage (NFS) does not answer. Look at `dmesg` and the storage. The process will only end when the kernel gets an answer.
8. The program only listens to its own container. Set it to `0.0.0.0`.
9. `-f`. You see only the first thread, which waits for the others for its whole life.
10. For example: *Seen:* since the morning, 3 seconds per ticket. *Reason:* the stamp server got a new address (.20), `kasse2` waits 3 seconds for the old one. Tickets of that day have stamp 0. *Repair:* address in `theatre.conf`. *From now on:* names instead of addresses, and a message to all before a server moves. Also: `kasse2` never closes its file, limit raised to 4096, restart each night at 4:00.
11. Time of an answer (over one second), share of answers with the code 500, and the number of open files compared with the limit. From outside, one test order per minute would already have been enough.
12. Settings, image and this report in a repository. Limits for memory and files. A health check from outside, and a restart each night when nobody is there. An alarm for the answer time. A copy of the data. And a plan for a replacement, with the behaviour that you have now seen as its description.

</details>

## Break-fix scenario

The last one of this course. Time limit: 45 minutes. Run `./break.sh`.

**What the user reports:** "It is the same program, from the second theatre. It says nothing. It is just not there. And when it was there last week, the tickets were printed, but **they were missing in the list**."

```bash norun
curl http://localhost:8190/
docker logs cellar
./tools.sh cat /data/tickets.log
```

Four faults, one behind the other. Change `my.conf` and start with `./run.sh`. You are done when `curl` prints a ticket **and** the same ticket is in `/data/tickets.log`.

For the first one, you need a trick, because `tools.sh` cannot look into a container that has ended. Copy the program out, and start it in the tool box under observation, with the same files (`--volumes-from`):

```bash norun
docker cp cellar:/opt/bin/kasse2 .
docker run --rm --volumes-from cellar -v "$PWD/kasse2:/kasse2" \
  --cap-add SYS_PTRACE nicolaka/netshoot:v0.15 strace /kasse2
```

<details>
<summary>Hint</summary>

The four classes in their order: gone, waits, "works, but not from outside", "works, but data is missing".

</details>

<details>
<summary>Solution</summary>

1. **Gone.** `docker inspect -f '{{.State.ExitCode}}' cellar` says 3, which means nothing to anybody. The last lines of strace: `openat(AT_FDCWD, "/etc/licence.key", ...) = -1 ENOENT`, then `exit_group(3)`. The file in the container is called `/etc/license.key`, with an `s`. (`run.sh` shows it.) Write `licence=/etc/license.key` into `my.conf`.
2. **Waits.** It runs, but there is no open port: `ss -tlnp` shows no `kasse2`. `./tools.sh timeout 3 strace -p 1` shows the same two lines again and again: `access("/data/kasse2.lock", F_OK) = 0` and `clock_nanosleep`. It waits until the lock file disappears. `./tools.sh ls -l /data` says that it is from 2019, and there is no other process that could own it. Remove it: `./tools.sh rm /data/kasse2.lock`. The program goes on at once.
3. **Works, but not from outside.** `curl` says `Connection reset by peer`. `./tools.sh ss -tlnp` shows `127.0.0.1:7000`. In `my.conf` stands `listen=127.0.0.1`. Remove the line, or write `0.0.0.0`.
4. **Data is missing.** `curl` gives "ticket 1", but the list is empty. strace shows `write(..., "... ticket 2 stamp 2\n", 28) = -1 ENOSPC`, and then a friendly answer to the guest. The disk is full: `./tools.sh df -h /data`. The reason is `export-2019.tmp`. In real life, ask first if somebody needs it. Here: `./tools.sh rm /data/export-2019.tmp`. Now the ticket is in the list.

You did this without a log, without the source, and without knowing the language.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A process has the state S, the CPU is at 0%, and the users wait. What does the program do?
- It calculates
+ It waits for something
- It is dead
! Now search for whom it waits.

? Type the tool that shows the system calls of a process.
= strace
! It works with every language, because all of them must ask the kernel.

? `ss` shows `SYN-SENT` to an address. What does this mean?
- The connection is good
+ Our side knocks, and nobody answers
- The other side has hung up
! Wrong address, dead machine or a firewall.

? Where do you find the open files of process 1? Type the path.
= /proc/1/fd
~ /proc/1/fd/
! Its length also shows a leak.

? `Connection refused` comes at once. What do you know?
+ The machine is there, but nobody listens on this port
- A firewall swallows the packets
- The DNS is broken
! If packets are swallowed, nothing comes for a long time.

? `EMFILE` means ...
- the disk is full
+ the process has too many files open
- the file is missing
! Full disk is `ENOSPC`, missing file is `ENOENT`.

? The image contains only one program and no shell. How do you look inside?
- Not at all
- With `docker exec -it NAME bash`
+ With a second container that shares its processes and its network
! In Kubernetes, it is `kubectl debug`.

? Which option of strace also follows threads and child processes? Type it.
= -f
! Without it, you see nearly nothing of a Java program.

? What do you do BEFORE you restart a sick service?
- Update it
+ Save the traces: log, state, connections, perhaps a dump
- Delete the logs
! After the restart, they are gone, and the fault comes back some day.

? Each answer needs 5.02 seconds, always. What do you think of first?
- Too much work
+ A time limit, for example of DNS
- Too little memory
! Constant round numbers are seldom work.
```

## Common mistakes

- **Restarting first.** Sometimes right, but then you have learned nothing. Ten seconds for `ps`, `ss` and the log are always there.
- **Believing the report word for word.** "The database is down" means: "I saw an error with the word database".
- **Changing several things at once.**
- **Stopping after the first fault.** In both parts of the lab, one fault hid the next.
- **Reading each `ENOENT` in strace as a fault.** Most are harmless. Look at the last lines before the end or the pause.
- **"It is the network."** Perhaps. But prove it: `SYN-SENT`, `nc`, time.

## In production

- **Prepare the tool box** before you need it: is the image of the tools in your registry? May you use `kubectl debug` in production?
- **Two people for large faults:** one repairs, one writes and talks to the users.
- **A review without blame.** "Who was it?" makes people silent. "How could it be possible?" makes the system better.
- **How much failure is allowed?** With a goal of 99.9 percent in 30 days, it is 43 minutes (30 × 24 × 60 × 0.001). This is the *error budget*. If it is used up, safety comes before new functions for a while.
- **OpenTelemetry** puts a trace into each request: which service waited for which one, and how long. It is step 4 and 5 of this page, always on, for all services. It exists for all large languages, and with eBPF even for programs that you cannot change.

## The same idea in other languages

- **All of them** open files with `openat` and call others with `connect`. This is why this page has no special section for any language.
- **[Go](/programming/go/) and [Rust](/programming/rust/):** often only one static file in the image, like in the lab. `strace -f` is a must, since the runtime uses many threads.
- **[Python](/programming/python/):** `py-spy dump --pid 1` shows the current line of code from outside, without a restart.
- **Leaks** of open files exist in every language, also in those with garbage collection. Memory is cleaned up, a forgotten connection is not.

## Oral questions

1. *A service is slow. What do you do?* Strong answer: what do users see, since when, see it yourself, calculates or waits, for whom, one guess and one test, smallest repair, proof. ([The eight steps](#the-eight-steps))
2. *How do you find out what a process waits for?* Strong answer: state, `ss`, `/proc`, `strace -f -T`, thread dump of the language. ([For whom does it wait?](#for-whom-does-it-wait))
3. *How do you look into a container without a shell?* Strong answer: second container with common process and network space, `kubectl debug`, `docker cp`. ([Containers without a shell](#containers-without-a-shell))
4. *What are the dangers of strace?* Strong answer: slows down, shows secret data, so short, filtered, one copy. ([strace](#sit-at-the-reception-strace))
5. *Explain "too many open files".* Strong answer: limit per process, leak or too many guests, count in `/proc/PID/fd`, raise as first help, close as the repair. (Lab, steps 8 and 9)

## Cheat sheet

| Question | Command |
| --- | --- |
| How long, and where? | `curl -s -o /dev/null -w '%{time_connect} %{time_starttransfer} %{time_total}\n' URL` |
| Calculates or waits? | `ps -o pid,stat,time,args`, `docker stats --no-stream` |
| Who is it? | `ls -l /proc/PID/exe`, `tr '\0' ' ' < /proc/PID/cmdline` |
| Its variables | `tr '\0' '\n' < /proc/PID/environ` |
| Its open files | `ls -l /proc/PID/fd` |
| Its limits | `cat /proc/PID/limits` |
| Who listens? | `ss -tlnp` |
| Whom does it call? | `ss -tanp` |
| Does somebody open there? | `nc -zv -w 2 HOST PORT` |
| What does it ask the kernel? | `strace -f -T -p PID` |
| Where does the time go? | `strace -f -c -w -p PID` |
| Disk full? | `df -h`, `df -i` |
| What did the kernel say? | `dmesg -T \| tail` |

## Primary sources

- [`strace` manual](https://man7.org/linux/man-pages/man1/strace.1.html)
- [`ss` manual](https://man7.org/linux/man-pages/man8/ss.8.html)
- [`proc` file system](https://man7.org/linux/man-pages/man5/proc.5.html)
- [Kubernetes: debug running pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/)
- [Brendan Gregg: the USE method](https://www.brendangregg.com/usemethod.html)
- [OpenTelemetry](https://opentelemetry.io/docs/)

```next
At five to eight, the lights go down in the theatre. All tickets are sold, and all of them are in the list. In the second row sit Mira and Lena. The third seat is for you.
Thirteen cafés, nine languages and one unknown, and one method for all of them. On the last page of your notebook stands the sentence that Lena wrote on the wall: "Ask the files, not the experts." You add a second line: "And if there are no files, ask the kernel." Now somebody else may ask you.
/programming/deploying/95-interview-questions/ | Interview questions
```
