---
title: ASP.NET Core in production
description: Settings, proxies and HTTPS, two copies and the login, memory limits, stuck threads, health checks, dumps, database changes, and IIS.
sidebar:
  order: 8
---

*Tested with .NET 10.0.16 (ASP.NET Core) and nginx 1.30 in Docker 29.10 with Compose 5.8.*

```story
The harbour café has a second program: the reservation desk. Since Monday, it runs in two copies behind nginx. "Now it can never fail," said Lena.
At noon she calls. "I log in. I click. It says: log in again. I log in. I click. It works. I click. Log in again!"
"Does it happen every second time?" you ask. Silence. You hear her count. "How did you know that?"
```

```guess
? Two copies of the same image, with the same settings. A login in copy 1 is unknown to copy 2. Why?
- The copies need a common database for passwords
+ Each copy made its own secret key at the start
- nginx deletes the cookie
! The browser shows a cookie that copy 1 has locked with its key. Copy 2 has another key and cannot open it. Nobody configured these keys, so nobody misses them, until there are two copies.
```

## The basics first

After the login, the program gives the browser a **cookie**: a small text that the browser shows again with each click. "This is Lena." So that nobody can
write such a text by hand, the program encrypts it with a key that only it has.

```scene
title Two copies, two keys
b laptop 0,1 "Lena"
p balancer 33,1 "nginx" "takes turns"
c1 server 70,0 "desk1"
k1 key 100,0 "key A"
c2 server 70,2 "desk2"
k2 key 100,2 "key B"
step Lena logs in. By chance, nginx sends her to desk1. It locks the cookie with **key A**. | b>p>c1 "login" blue ; c1>k1 "lock" blue | hi k1
step The next click goes to desk2. It tries **key B**. The cookie does not open. | b>p>c2 "cookie" orange ; c2>k2 "try" red | hi k2
step For desk2, she is a stranger: "please log in again". | c2>p>b "who are you?" red | hi c2
step The repair: both copies read the **same key** from a common place. | c1>k1 "key A" green ; c2>k1 "key A" green | hi k1
```

The part of ASP.NET Core that makes and keeps these keys is called **data protection**. By default, it writes them into a folder inside the container. This has two
results: two copies have different keys, and each new version of the container **throws all users out**.

The keys also protect **forms**. Whoever has opened a form before the restart and sends it afterwards gets an error, and the log says `The antiforgery token could not be decrypted`.

:::tip[First visit?]
Do steps 1 to 4 of the [lab](#demo-lab): the problem with the login, and its repair. Then read [memory](#memory) and [stuck threads](#stuck-threads).
:::

## Why this matters

These four faults do not exist on the laptop of the developer:

| Only in production | Because there |
| --- | --- |
| Logins get lost | is more than one copy |
| Links begin with `http://` instead of `https://`, or the login goes round in circles | is a proxy in front |
| Memory runs out | is a limit |
| Everything hangs at 100 users | are 100 users |

The developer says "it works for me" and is right. This page is about the difference.

## Objectives

After this page you can:

- set each value of an ASP.NET Core application from outside, and say which source wins
- make a program aware of the proxy in front of it
- run several copies without losing logins
- explain what .NET does at the memory limit, and why the live check stays green
- recognise blocked threads and show the guilty line
- plan database changes and the stop of a program

## Prerequisites

- [.NET basics for operations](/programming/deploying/07-dotnet-basics/)
- [Running it well](/programming/deploying/03-running-well/)

## Mental model

```mermaid
flowchart LR
  U["Browser"] -->|HTTPS| P["Proxy or load balancer"]
  P -->|"HTTP + X-Forwarded headers"| K["Kestrel<br/>the web server inside"]
  K --> M["Chain of steps:<br/>login, addresses, errors"]
  M --> C["Your code"]
  C --> T["Thread pool"]
  C --> H["Heap, cleaned by the GC"]
  M -.-> D["Data protection keys"]
```

**Kestrel** is the web server inside the program, as Tomcat is in Spring Boot. It is fast and may stand directly on the internet. Still, usually there
is a proxy in front, for certificates and to share the load.

## In depth

### Settings: who wins?

ASP.NET Core reads the settings in this order. **The later one wins:**

```scene
title Each layer covers the one before
a file 0,1 "Defaults" "appsettings.json"
b file 33,1 "For this environment" "...Production.json"
c gear 66,1 "Variables" "Section__Key"
d terminal 100,1 "Command line" "--Section:Key=x"
step The defaults come from `appsettings.json`. | | hi a
step Then the file with the name of the **environment**. Without a setting, it is `Production`. | a>b "covered by" blue | hi b
step Then environment variables. This is your place. | b>c "covered by" blue | hi c
step Last, the arguments of the command. | c>d "covered by" blue | hi d
```

- The environment comes from `ASPNETCORE_ENVIRONMENT`. Usual values: `Development`, `Staging`, `Production`. **A program without a web part** (a worker) does not read this variable. For it, the name is `DOTNET_ENVIRONMENT`. If it is missing, the worker runs with the settings for production, without a word, also on the test stage.
- **Never set `Development` in production.** Then errors show source code and settings to every visitor. If the page `/swagger` answers 404 in production, this is intended. It is switched on only for developers.
- `:` in the program becomes `__` in a variable. `Logging:LogLevel:Default` becomes `Logging__LogLevel__Default`.
- Lists have numbers: `Servers__0`, `Servers__1`.
- The database is usually in `ConnectionStrings__NAME`. This contains a password, so it is a secret.
- The program **watches** these files and reads them again when they change. For this it needs an `inotify` instance of the kernel, and Linux gives each user only 128. All pods on a server with the same user number share them. The message is `The configured user limit (128) on the number of inotify instances has been reached`. In containers the files never change, so switch it off: `DOTNET_hostBuilder__reloadConfigOnChange=false`.
- **After an update of the SQL Server library**, the program may suddenly refuse the certificate of the database. Newer versions encrypt by default, and they check who is at the other end. The right repair is a certificate that the image trusts. `TrustServerCertificate=true` in the connection string switches the check off. This is a risk, so use it for hours, not for years.
- **`Integrated Security=true`** in the connection string means "log me in as the Windows user of this process". In a Linux container, there is none. Ask for a login with a password as a secret, or for a cloud identity. The hard way is Kerberos in the container.
- Secrets as files, for example from Kubernetes: the program must read the folder (`AddKeyPerFile`). Ask the developers.

Useful variables without a section:

| Variable | Meaning |
| --- | --- |
| `ASPNETCORE_HTTP_PORTS` | Port, in the images `8080` |
| `ASPNETCORE_URLS` | Whole addresses, for example `http://0.0.0.0:5000`. Wins over the one before |
| `ASPNETCORE_FORWARDEDHEADERS_ENABLED` | Trust the proxy, see the next part |
| `DOTNET_gcServer`, `DOTNET_GCHeapHardLimitPercent` | Memory, see below |

### Behind a proxy

The proxy ends HTTPS and speaks plain HTTP with the program. So the program believes two false things: that the user came with `http`, and that every user has the address of the proxy.

**`Unable to configure HTTPS endpoint. No server certificate was specified`:** on the laptop, the SDK has made a certificate for developers. The container has none. Usually HTTPS ends at the proxy, so remove `ASPNETCORE_HTTPS_PORTS`. If the container must do it itself, mount a real one and set `Kestrel__Certificates__Default__Path` and `Kestrel__Certificates__Default__Password`.

The effects: links and redirects to `http://`, logins with Microsoft or Google fail with "redirect URI does not match", the log has only one address. The worst one is **"too many redirects"**: the program sends every `http` visitor to `https`, the proxy brings them back as `http`, for ever. Two ways out: the headers below, or the developers take `UseHttpsRedirection` out, and only the proxy redirects.

Two sides must work together:

1. The proxy **sends** the truth in the headers `X-Forwarded-For` (who) and `X-Forwarded-Proto` (http or https).
2. The program **believes** them. By default, it does not, because every visitor could write such headers. `ASPNETCORE_FORWARDEDHEADERS_ENABLED=true` switches it on, for every sender. Do this only if nobody can reach the program without passing the proxy. The stricter way is a list of trusted proxies in the code. If the code has `UseForwardedHeaders` **without** such a list, it believes only a proxy on the same machine. In a cluster, this is never the case, and the log says `Unknown proxy: 10.42.0.7:41234` (level Debug). The developers must add the addresses of the ingress.

**The program lives under a path,** for example `/billing`, and all pictures and links are broken: it must know this. The developers write `UsePathBase("/billing")`, and the proxy passes the path on **unchanged**.

Two limits often surprise: nginx refuses uploads over **1 MB** (error 413, `client_max_body_size`), Kestrel refuses them over about **28.6 MB**. For a large upload, both must be raised. A third one hits **single users only**: 502, and nginx writes `upstream sent too big header`. Their login cookie carries all their groups and has become too large. Raise `proxy_buffer_size` and `proxy_buffers` for now. For good, the developers put less into the cookie. The same cookie can also be too large on the way **in**: `400 Request Header Or Cookie Too Large` comes from nginx itself, and your program has no line in its log. There, the setting is `large_client_header_buffers`.

**gRPC** is a way for services to call each other, and it needs **HTTP/2**. On a port without HTTPS, Kestrel speaks only the old HTTP/1.1, unless the settings say `Http2` for this port: `Kestrel__Endpoints__Grpc__Url=http://0.0.0.0:8081` and `Kestrel__Endpoints__Grpc__Protocols=Http2`. The proxy must also know it. In nginx, it is `grpc_pass` instead of `proxy_pass`. In an Ingress of Kubernetes, it is usually an annotation such as `backend-protocol: "GRPC"`.

:::caution[The first endpoint switches off port 8080]
As soon as one `Kestrel__Endpoints__...` is set, Kestrel forgets the normal port. The web pages and the health checks are dead, and the log says `Overriding address(es) 'http://*:8080'`. So always name both: also `Kestrel__Endpoints__Web__Url=http://0.0.0.0:8080`.
:::

### Several copies

| What is only in one copy? | Solution |
| --- | --- |
| Data protection keys | A common folder, Redis, a database, or the key service of a cloud. Also the same application name |
| Sessions in memory | A shared store, for example Redis |
| Cache in memory | Usually harmless, but copies can show different values for a short time |
| Open connections (SignalR, Blazor Server) | Redis as a common channel, and "sticky sessions": the proxy always sends a user to the same copy |
| Timers inside of the program | They run once **in each copy**. Two copies send two bills |

**How do you give the copies a common key folder?** There is **no** ready-made variable for it in ASP.NET Core. There are two ways:

1. **The developers** write two lines: `PersistKeysToFileSystem` (or the version for Redis or a database) and `SetApplicationName`. They choose the name of the setting. In our lab it is `Keys__Folder`. In another program, this variable does nothing at all.
2. **You alone, without a change in the program:** the log says where the keys are, by default `/home/app/.aspnet/DataProtection-Keys`. Put a **shared volume** on exactly this folder. The user of the program must own it:

```bash norun
docker volume create shop-keys
docker run --rm -v shop-keys:/keys --user 0 --entrypoint chown IMAGE 1654 /keys
docker run -d --name shop1 -v shop-keys:/home/app/.aspnet/DataProtection-Keys IMAGE
docker run -d --name shop2 -v shop-keys:/home/app/.aspnet/DataProtection-Keys IMAGE
```

The second line gives the empty volume to user 1654. We tested it: a login at the first copy also counts at the second one. In Kubernetes, the volume must be one that several pods can use at the same time.

The keys belong into a safe place: with them, somebody can make a cookie for any user. The warning `No XML encryptor configured` says that the key is a readable file. **Never lose them either.** If they lie in Redis, take one that saves to the disk and never throws anything away, not the Redis for the cache, and make a backup. Logins come back, but data in the database that were encrypted with these keys are lost for ever.

Old ASP.NET on Windows has the same thing under another name: `<machineKey>` in `web.config`. All servers of a group need the same one.

Three details of the keys: a new one is made about every 90 days, old ones stay for old cookies, and so **never delete the folder** as a cleanup.

### Memory

.NET cleans its memory with a **garbage collector** (GC), like Java. It sees the limit of the container:

```boxes
title A container with a limit of 200 MB
row memory
seg heap: at most 75 % | 150 MB | blue
seg threads, code, libraries | 50 MB | orange
```

If the heap is full and nothing can be thrown away, there is an `OutOfMemoryException`. And now the trap:

:::caution
**The program does not end**, other than Java with `ExitOnOutOfMemoryError` or Node.js. Only this one request fails with error 500, and the process goes on. The next small request may work. A live check answers "Healthy".
Nobody restarts it, and in the log there are hundreds of errors. So watch the number of 500 errors and the memory, not only the restarts.
:::

If, in contrast, the memory **outside** of the heap grows, the kernel kills the process: exit code 137.

**Two kinds of GC:**

| | Workstation GC | Server GC |
| --- | --- | --- |
| Used by default | With one CPU | In web applications with two or more CPUs |
| Aim | Little memory | High throughput |
| Memory | Less | More, since .NET 9 it adapts to the load |

The objects have ages here too: *Gen 0* is new and cleaned cheaply, *Gen 2* is old and expensive. Objects over 85 KB go into an own area, the *large object heap* (LOH). The adapting is called **DATAS**. It saves memory in quiet times and can cost a little speed. `DOTNET_GCDynamicAdaptationMode=0` switches it off.

This explains a strange effect: you raise the CPU limit from 1 to 2, and the program needs more memory. If memory is more important than speed, set `DOTNET_gcServer=0`.

Another trap: numbers in the `DOTNET_GC...` variables are **hexadecimal**. `DOTNET_GCHeapHardLimitPercent=50` means 80 percent, because 0x50 is 80. For 50 percent, write `32`.

### Stuck threads

A **thread** is a worker inside the program. ASP.NET Core has a **thread pool**: at the start about as many workers as CPUs. This is enough, because a good program does not wait: with `await`, the worker puts the order aside and takes the next one, until the answer from the database comes.

```scene
title Waiting in the right and in the wrong way
q list 0,1 "Queue" "requests"
w person 45,1 "Worker"
d db 100,1 "Database"
step A worker takes a request and asks the database. | q>w "request 1" blue ; w>d "question" blue | hi w
step **With `await`:** it does not wait. It takes the next request. | q>w "request 2" green | hi w
step **With `.Result` or `.Wait()`:** it stands still until the answer comes. | w>d "waits..." red | hi d
step All workers stand still, and the queue grows. .NET adds workers, but slowly. The CPU does nothing, and nobody gets an answer. | q>w "no free worker" red | hi q
```

This is called **thread pool starvation**. The signs: **slow under load, low CPU, no errors**, also `/health/live` hangs. It was fine with ten users. A restart helps for some minutes.

You prove it with `dotnet-stack`: many threads stand in the same place, with `Task.Wait`, `Task.InternalWait` or `ManualResetEventSlim.Wait`. The line below them that belongs to your program is the guilty one. The repair is in the code: `await` everywhere.

### Two faults of programs that run for long

**No free connections: `Cannot assign requested address`.** A program calls another service and makes a `new HttpClient()` each time. Each one opens a new connection, and Linux keeps a closed connection for a while (`TIME-WAIT`). After some thousand calls, no port is left. The image has no tool to see it, so look from beside: `docker run --rm --network container:NAME nicolaka/netshoot ss -s`. The repair in the code is **one** shared `HttpClient`, or `IHttpClientFactory`. One that lives for ever has the opposite fault: it never asks DNS again. `PooledConnectionLifetime` sets how long a connection may live.

**One bad message stops the worker.** By default, an error that nobody catches in a background service ends the whole program. It starts again, takes the same message, and ends again. Such a message is called a **poison message**. The repair: catch the error for each message, try it three times, then put it into a separate queue, the **dead-letter queue**, and raise an alarm. There is a setting that ignores such errors. Do not use it: then the process is alive, but its loop has ended and does nothing.

### Health checks

```csharp
app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = _ => false });
app.MapHealthChecks("/health/ready");
```

`Predicate` chooses which tests run. For `live`, none: it only says "I answer". For `ready`, all the registered ones. The answer is `Healthy` with status 200, or `Unhealthy` with 503. There is a third one, `Degraded` ("I work, but not well"). It also gives **200**, so a monitor that looks only at the number stays green. There is no standard path as in Spring Boot, so ask, or search the code for `MapHealthChecks`.

### Tools for a sick program

| Tool | Question |
| --- | --- |
| `dotnet-counters monitor -p 1` | How are memory, requests and threads just now? |
| `dotnet-stack report -p 1` | What is each thread doing just now? |
| `dotnet-gcdump collect -p 1` | Which objects fill the heap? `collect` writes a file for the developers, `report` prints a list at once |
| `dotnet-dump collect -p 1` | A picture of the whole memory, for the developers |
| `dotnet-trace collect -p 1` | Where does the time go? |

`-p 1` is the process number, inside a container nearly always 1. The tools are not in the images. They talk to the program through a socket file in `/tmp`. So a second container with the tools needs three things: the same process space, the same `/tmp`, and the same user. In Kubernetes, this is a debug container with a shared volume.

First, an image with the tools. The SDK image can install them:

```dockerfile title="tools.Dockerfile"
FROM mcr.microsoft.com/dotnet/sdk:10.0
RUN for tool in counters dump gcdump stack trace; do dotnet tool install --tool-path /tools dotnet-$tool || exit 1; done
ENV PATH="$PATH:/tools"
```

Then start it beside the sick program:

```bash norun
docker run --rm --pid container:desk -v desk-tmp:/tmp --user 1654 -e HOME=/tmp/home dotnet-tools dotnet-stack report -p 1
```

| Part | Meaning |
| --- | --- |
| `--pid container:desk` | See the processes of the container `desk` |
| `-v desk-tmp:/tmp` | The same `/tmp`, with the socket file |
| `--user 1654` | The same user as the program |
| `-e HOME=/tmp/home` | A folder in which the tool may write |

**The volume for `/tmp` must be there before the trouble.** You cannot add it to a running container. So start each service with it from the first day.

**While a dump is written, the program stands still**, for seconds, with much memory for longer. A strict live check can kill it in this moment. And the file of `dotnet-dump` is about as large as the memory of the process, so look at the free space first.

A dump contains everything in memory, **passwords and customer data too**. Treat it like a copy of the database.

To get a dump at a crash, set `DOTNET_DbgEnableMiniDump=1` and `DOTNET_DbgMiniDumpName=/dumps/%p.dmp`, with a volume for `/dumps`.

### Stopping, and changes of the database

**Stop:** .NET understands SIGTERM without extra work. It takes no new requests and gives the running ones up to 30 seconds. Docker waits only 10 seconds and Kubernetes 30, so give a little more than the program needs.

**Database changes** (*migrations* of Entity Framework Core): the tool compares the classes of the program with the last state, and writes each change as a numbered piece of code. The table `__EFMigrationsHistory` in the database notes which ones have been done. There are three ways to run them.

| Way | Good or bad |
| --- | --- |
| The program does it at the start (`Migrate()`) | Simple. But the program needs rights to change tables, and a failure stops the start of every copy |
| `dotnet ef migrations script --idempotent` | Writes an SQL file that somebody can read. `--idempotent` means: running it twice does no harm |
| `dotnet ef migrations bundle` | Makes one executable file. **Good for pipelines**, as an own step before the update |

**Three traps with Entity Framework:**

- **Good in the test, `Execution Timeout Expired` in production.** Each command may take 30 seconds, and the real table is larger. Give the migration step a longer time.
- **`There is already an object named ...` at the first migration:** the database was once made without migrations. Compare the tables, then write the first migration as "already done" into the table `__EFMigrationsHistory`. First on a copy, and with a backup.
- **Somebody has changed the program and forgotten the migration.** `dotnet ef migrations has-pending-model-changes` in the pipeline finds it.

### On Windows with IIS, and on Linux without containers

On **Windows**, IIS takes the requests and starts the program through a module, installed by the *ASP.NET Core Hosting Bundle*. The usual errors:

| Error page | Meaning |
| --- | --- |
| 500.19 | `web.config` is not understood, usually the Hosting Bundle is missing. It must be installed **after** IIS, and then IIS must restart: `iisreset` |
| 500.30 | The program ended at the start |
| 500.31 | The right version of the runtime is missing |
| 502.5 | The process could not be started |
| 500.32 | A 64-bit program in a 32-bit process. Switch off "Enable 32-Bit Applications" for this pool |

The reason is in the Windows Event Log, or in a file, if you set `stdoutLogEnabled="true"` in `web.config` for a short time.

**How IIS runs a program.** An **application pool** is a fenced area with its own process, `w3wp.exe`, its own user and its own settings. Give each application its own pool. Then a crash or a restart of one does not touch the other. Three settings of a pool are asked for again and again:

| Question | Answer |
| --- | --- |
| Which ".NET CLR version"? | "No Managed Code". The other values are for the old .NET Framework |
| Who is the user? | `IIS AppPool\NAME`. Give it rights only on the folder that it needs: `icacls D:\data /grant "IIS AppPool\desk:(OI)(CI)M"`. `M` is *modify* (read, write, delete), `(OI)(CI)` means: also for all files and folders inside |
| Where do I set `ASPNETCORE_ENVIRONMENT`? | At the pool. In `web.config`, the next deployment overwrites it. For the whole machine, it hits all sites |

There are two models:

- **In-process** (the normal one): the program runs **inside** of `w3wp.exe`. This is faster.
- **Out-of-process:** the program is a process `dotnet` of its own with Kestrel, and IIS passes the requests on to it, like nginx.

**The trap for night jobs:** IIS ends a pool after **20 minutes without a visitor**, and restarts it regularly. A timer inside of the program dies with it, and the first visitor in the morning waits long. Set the idle time-out to 0, the start mode to `AlwaysRunning`, and switch on preload. Better: move the job into a Windows Service or a planned task.

**How to update a program on IIS.** If you copy the new files over the old ones, Windows says `The process cannot access the file 'shop.dll' because it is being used by another process`. On Linux you may replace a file that is in use. Windows locks it. So the program must let go first:

```scene
title An update on IIS in three steps
y person 0,1 "You"
f folder 50,1 "Folder of the site" "shop.dll"
p gear 100,0 "The program" "in w3wp.exe"
v laptop 100,2 "Visitor"
step The program runs, and Windows has locked `shop.dll`. A copy fails. | y>f "copy" red | hi p
step You put a file with the name `app_offline.htm` into the folder. IIS sees it, ends the program, and lets go of the files. | y>f "app_offline.htm" orange | hi f
step Visitors now see the text of this file, for example "Back in a minute". | f>v "please wait" orange | hi v
step You copy the new files, and nothing is locked. | y>f "copy" green | hi f
step You delete `app_offline.htm`. The next visitor starts the new version. | f>p "start" green | hi p
```

Stopping the application pool, copying and starting it again does the same. Without any break: copy the new version into a **new folder** beside the old one, and then change the path of the site to it. This has a second gain: the way back is only another change of the path.

On **Linux without containers**, it is a normal systemd service with `ExecStart=/usr/bin/dotnet /srv/desk/desk.dll`, `WorkingDirectory=/srv/desk`, `User=desk` and `Environment=Desk__Name=harbour`. The working directory matters: `appsettings.json` is searched there.

**A Windows service** starts in `C:\Windows\System32`, and searches its `appsettings.json` there. The developers must call `AddWindowsService()`, or you give the folder: `--contentRoot D:\desk`.

(This part comes from the documentation, not from our lab.)

## Worked example

**Problem:** "The program is slow from 11 to 13 o'clock. CPU 5 percent. We already have more CPU, it did not help."

1. **Low CPU and slow** means: it is waiting. More CPU cannot help.
2. What does it wait for? If the database were slow, only pages with a database would be slow. You measure `/health/live`: **6 seconds**. This page does nothing at all. So no worker is free.
3. `dotnet-stack report -p 1`: 80 threads stand in `Task.InternalWait`, called by `InvoiceService.Create`.
4. The developers find `.Result` in `InvoiceService.Create` and write `await`.
5. Until then: two more copies share the load. And the limit of the live check gets more patience, so that Kubernetes does not kill the busy copies.

The measurement of the empty page in step 2 has saved a day of searching in the database.

## Demo lab

Files are in
[`labs/programming/deploying/08-dotnet-production`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/08-dotnet-production).

```bash norun
cd ~/learn/labs/programming/deploying/08-dotnet-production
./setup.sh
```

This takes a few minutes, because it also builds an image with the diagnostic tools.

**1. Start two copies and nginx.** `/where` shows what the program believes about the visitor:

```bash
docker compose up -d --quiet-pull 2> /dev/null
sleep 4
curl -s http://localhost:8104/where
curl -s http://localhost:8104/where
```

```text
desk1: scheme http, client 172.18.0.4
desk2: scheme http, client 172.18.0.4
```

nginx takes turns. Both copies believe `http`, although nginx says `https`. And the "client" is the address of nginx.

**2. Log in like Lena.** `-c` writes the cookies into a file, `-b` sends them:

```bash
curl -s -c cookies.txt 'http://localhost:8104/login?name=lena'
for i in 1 2 3 4; do curl -s -b cookies.txt http://localhost:8104/; done
```

```text
desk1: welcome, lena
desk2: please log in again
desk1: hello lena
desk2: please log in again
desk1: hello lena
```

Every second click. Look for the reason in the log:

```bash
docker compose logs --no-log-prefix desk1 | grep -A1 warn: | cut -c1-150
```

```text
warn: Microsoft.AspNetCore.DataProtection.Repositories.FileSystemXmlRepository[60]
      Storing keys in a directory '/home/app/.aspnet/DataProtection-Keys' that may not be persisted outside of the container. Protected data will be u
warn: Microsoft.AspNetCore.DataProtection.KeyManagement.XmlKeyManager[35]
      No XML encryptor configured. Key {527b5090-3465-41c2-8b60-86e5c48c3043} may be persisted to storage in unencrypted form.
```

It was there from the beginning: `Storing keys in a directory ... that may not be persisted outside of the container`. A warning that nobody reads, until there are two copies.

**3. Give both copies the same key folder, and tell them to believe nginx.** This is the part of `compose.yaml` for the first copy:

```yaml title="compose.yaml (a part)"
  desk1:
    image: desk
    hostname: desk1
    environment: &settings
      ASPNETCORE_FORWARDEDHEADERS_ENABLED: ${FORWARDED:-false}
      Keys__Folder: ${KEYS:-}
    volumes: &folders
      - keys:/keys
```

- `FORWARDED` and `KEYS` are only two short names of **our file**. They are no settings of .NET. What arrives in the container is written on the left: `ASPNETCORE_FORWARDEDHEADERS_ENABLED` and `Keys__Folder`.
- `${FORWARDED:-false}` means: take the variable `FORWARDED` from the shell, and if there is none, take `false`. `${KEYS:-}` takes an empty text.
- The volume `keys` is the common folder. `&settings` and `&folders` give these parts a name, so that `desk2` can use the same ones without writing them again.

Now we start with both variables:

```bash
KEYS=/keys FORWARDED=true docker compose up -d 2> /dev/null
docker compose restart proxy 2> /dev/null
sleep 4
curl -s -c cookies.txt 'http://localhost:8104/login?name=lena'
for i in 1 2 3 4; do curl -s -b cookies.txt http://localhost:8104/; done
curl -s http://localhost:8104/where
```

```text
desk1: welcome, lena
desk2: hello lena
desk1: hello lena
desk2: hello lena
desk1: hello lena
desk2: scheme https, client 172.18.0.1
```

Now the scheme is `https`. And `172.18.0.1`? Before, we saw `172.18.0.4`, the address of nginx. The `.1` is your own computer, as the Docker network sees it. So this is really the visitor.

`restart proxy` is needed, because the new copies may have new addresses, and nginx asks for the addresses only at its start.

**4. Does the login survive an update?** `--force-recreate` throws both containers away and makes new ones:

```bash
KEYS=/keys FORWARDED=true docker compose up -d --force-recreate 2> /dev/null
sleep 4
curl -s -b cookies.txt http://localhost:8104/
docker compose exec desk1 ls /keys
docker compose down 2> /dev/null
```

```text
desk1: hello lena
key-55dad936-fbd1-478f-9713-e1d93129b0f7.xml
```

The old cookie still works. Before, each update would have thrown everybody out.

**5. Fill the memory.** One copy alone, with a limit of 200 MB. `/order?mb=40` keeps 40 MB for ever:

```bash
docker run -d --name desk -p 8105:8080 -m 200m --cpus 1 -v desk-tmp:/tmp desk
sleep 3
curl -s http://localhost:8105/memory
for i in 1 2 3 4 5; do curl -s -w 'status %{http_code}\n' 'http://localhost:8105/order?mb=40'; done
docker logs desk 2>&1 | grep -m1 -A1 OutOfMemory
curl -s -w '\n' http://localhost:8105/health/live
docker inspect -f '{{.State.Status}}, restarts: {{.RestartCount}}' desk
```

```text
30cf9045c70669af927f6b95691cbb989c77d59fa087a2cdede29d40b7796f9f
limit for the heap 150 MB, server GC False, CPUs 1
40 orders in memory
status 200
80 orders in memory
status 200
120 orders in memory
status 200
status 500
status 500
      System.OutOfMemoryException: Exception of type 'System.OutOfMemoryException' was thrown.
         at Program.<>c__DisplayClass0_0.<<Main>$>b__4(Int32 mb) in /src/Program.cs:line 43
Healthy
running, restarts: 0
```

75 percent of 200 is 150. The orders fail, and `live` says `Healthy`. This is the trap from above.

**6. What fills it?** `tools.sh` starts the tool in a second container next to it:

```bash
./tools.sh dotnet-gcdump report -p 1 > heap.txt 2> /dev/null
grep -v Warning heap.txt | head -6 | cut -c1-110
```

```text
    153,255,597  GC Heap bytes
         16,702  GC Heap objects
         28,673  Total references

   Object Bytes     Count  Type
      1,048,600       145  System.Byte[] (Bytes > 1M)  [System.Private.CoreLib.dll]
```

Read the last line in this order: `Count`, 145 pieces, and `Object Bytes`, the size of **one** piece, 1 MB. Together, this is nearly the whole heap of 153 MB. The name in brackets at the end is only the file from which the class comes.

So: more than a hundred byte lists of 1 MB each. With real programs, the names of your own classes stand here, and this is what the developers need.

**7. Block all workers.** `/print` waits 5 seconds in the wrong way. First, the program with one user, then with 100 at once:

```bash
docker rm -f desk
docker run -d --name desk -p 8105:8080 --cpus 1 -v desk-tmp:/tmp desk
sleep 3
curl -s -w 'print alone: %{time_total} s\n' http://localhost:8105/print
./load.sh
sleep 1
curl -s -w '\nlive under load: %{time_total} s\n' http://localhost:8105/health/live
```

```text
desk
aa1bf12d12b178afe3a0ff61ee478519f079c49cc0c7ddceec4a3272fb66903d
printed
print alone: 5.094146 s
100 print orders sent.
Healthy
live under load: 13.381705 s
```

The live check does nothing at all, and still it had to wait. Send the orders again and look inside:

```bash
./load.sh
sleep 2
docker stats --no-stream --format 'CPU {{.CPUPerc}}' desk
./tools.sh dotnet-stack report -p 1 > stacks.txt
grep -c '^Thread' stacks.txt
grep -c 'Task.InternalWait(' stacks.txt
grep -c 'lambda_method' stacks.txt
```

```text
100 print orders sent.
CPU 1.47%
84
78
77
```

Many threads, nearly all of them waiting in `InternalWait`, and hardly any CPU. The third number counts the guilty place. In our small program, the address `/print` has no class of its own, and .NET calls it `lambda_method`. In a real one, you see here the names of a class and a method. Open the file with `less stacks.txt` and read one thread from top to bottom.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. Order by strength, the weakest first: environment variable, `appsettings.json`, command line, `appsettings.Production.json`.
2. What are the data protection keys used for?
3. What does .NET do when the heap is full: end, or go on?

**Apply**

4. Write the environment variables for `"Mail": { "Host": "m1" }` and for the second entry of the list `Servers`.
5. A container has a limit of 1 GB. How large may the heap be by default?
6. You want at most 60 percent for the heap. Which value gets `DOTNET_GCHeapHardLimitPercent`?

**Troubleshoot**

7. After each update, all users must log in again. There is only one copy. Why?
8. The login with a Microsoft account fails after moving behind a load balancer: "redirect URI does not match", and the address begins with `http://`. What do you check on both sides?
9. A program answers after 8 seconds, with 3 percent CPU. `/health/live` needs 7 seconds. What is it, and how do you prove it?

**Design**

10. The program sends a mail with the bills every night, with a timer inside of it. Now you want three copies. What must change?
11. Write a plan for an update that adds a column to the database. Who does the change, and when?
12. Which three values of this program would you put on a dashboard?

<details>
<summary>Solutions</summary>

1. `appsettings.json`, `appsettings.Production.json`, environment variable, command line.
2. They protect cookies and other texts that the program gives to the browser, so that nobody can read or fake them.
3. It goes on. The request that needs memory gets error 500.
4. `Mail__Host=m1`, and `Servers__1`, because counting starts with 0.
5. 75 percent, so 768 MB.
6. `3C`, because 60 is 0x3C in hexadecimal.
7. The keys are in the container. The new container makes new ones. Put the folder on a volume.
8. The load balancer must send `X-Forwarded-Proto: https`. The program must believe it: `ASPNETCORE_FORWARDEDHEADERS_ENABLED=true`.
9. No free workers in the thread pool. `dotnet-stack report -p 1` shows many threads in `Task.InternalWait`, and below it the guilty place.
10. The timer must run only once: move it into an own job, for example a Kubernetes CronJob, or use a lock in the database.
11. An own step in the pipeline with a bundle or a readable SQL file, before the update. The new column must not disturb the old version, because for some time both are running. Remove old columns only in a later update.
12. For example the number of 500 errors, the response time, and the length of the queue of the thread pool or the size of the heap.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `./break.sh`.

**What the user reports:** "I wrote the installation for the reservation desk by myself, from an old
guide. Port 8106 shows '502 Bad Gateway'. My colleague says, there is more wrong with it."

There are three faults in `broken/`. It is finished when this shows `hello lena` four times, from both copies:

```bash norun
docker compose -f broken/compose.yaml up -d
docker compose -f broken/compose.yaml restart proxy
sleep 3
curl -s -c cookies.txt 'http://localhost:8106/login?name=lena'
for i in 1 2 3 4; do curl -s -b cookies.txt http://localhost:8106/; done
```

Tip: `setup.sh` shows how a folder gets the right owner.

<details>
<summary>Solution</summary>

1. `docker logs broken-proxy-1`: `connect() failed (111: Connection refused)`, `upstream: "http://...:80/..."`. The images listen on 8080 since .NET 8. Correct both lines in `broken/nginx.conf`.
2. Now `/login` gives error 500. The log of `desk1`: `UnauthorizedAccessException: Access to the path '/keys/...' is denied`. The volume belongs to root, the program runs as user 1654. Change the owner:
   ```bash norun
   docker run --rm -v broken_keys1:/keys --user 0 --entrypoint chown desk 1654 /keys
   docker run --rm -v broken_keys2:/keys --user 0 --entrypoint chown desk 1654 /keys
   docker compose -f broken/compose.yaml restart
   ```
3. The login works, but every second click fails. Each copy has its own volume, `keys1` and `keys2`. In `compose.yaml`, give both `keys1:/keys`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Users are logged out at every second click. What do you look at first?
+ Whether the copies share the data protection keys
- Whether the password is right
- Whether the CPU is busy
! Every second click means two copies, and one of them cannot read the cookie.

? What is the name of the web server inside an ASP.NET Core program?
~ Kestrel
! IIS and nginx are in front of it.

? `appsettings.json` says `Port: 1`, the environment variable says 2, the command line says 3. Which one counts? Type the number.
= 3
! The later source wins, and the command line is the last one.

? The heap is full. What do you see from outside?
- Exit code 137
+ Error 500 for some requests, and the process keeps running
- A restart
! `OutOfMemoryException` ends only the request.

? `DOTNET_GCHeapHardLimitPercent=50` means how many percent? Type the number.
= 80
! The value is hexadecimal.

? Slow, low CPU, no errors, and the empty live page is slow as well. What is it?
- A memory leak
- A slow disk
+ No free threads
! All workers wait.

? Which tool shows what each thread is doing?
+ `dotnet-stack`
- `dotnet-gcdump`
- `dotnet-counters`
! `gcdump` shows objects, `counters` shows numbers.

? Which header tells the program that the user came with HTTPS? Type its name.
~ X-Forwarded-Proto
! The program must also be told to believe it.

? What happens with a timer in the program if you start three copies?
+ It runs three times
- It runs once
- It stops
! The copies know nothing about each other.

? Which way fits best for database changes in a pipeline?
- Every copy does it at its start
+ A migration bundle as an own step
- A person types the SQL
! One time, before the update, with its own rights.
```

## Common mistakes

- **Ignoring the warning about the keys**, because "it works".
- **`ASPNETCORE_ENVIRONMENT=Development`** on a public server.
- **A live check as the only alarm.** It stays green with a full heap.
- **Adding CPU** when the threads are waiting.
- **Trusting forwarded headers** in a program that is reachable without the proxy.

## In production

- **OpenTelemetry** is the common way to get numbers out of .NET. The names are for example `http.server.request.duration` and `dotnet.gc.last_collection.heap.size`.
- **.NET Aspire** is a tool for developers to start several services together. It can write files for a deployment, but it is not a server that you must run.
- **Logs as JSON:** `Logging__Console__FormatterName=json` switches the built-in log to one JSON line for each message.

## The same idea in other languages

- **Shared keys:** Django in [Python](/programming/python/) calls it `SECRET_KEY`, Rails `SECRET_KEY_BASE`, [Next.js](/programming/deploying/12-nextjs/) has an encryption key for its actions. The rule is the same: one secret for all copies.
- **Blocked workers:** in [Node.js](/programming/deploying/09-nodejs-basics/) there is only one worker, so one blocked place stops everything. In [Java](/programming/deploying/06-java-troubleshooting/) you found the same picture with `jcmd` and "threads". In [Go](/programming/go/20-goroutines/), waiting is cheap, so this fault is rare.
- **Full heap:** Java can be told to end (`ExitOnOutOfMemoryError`). Node.js ends by itself. .NET goes on.

## Oral questions

1. *You go from one copy to two. What do you check for an ASP.NET Core application?* Strong answer: keys, sessions, timers, open connections, database changes. ([Several copies](#several-copies))
2. *How does a program find out that the user came with HTTPS?* Strong answer: the header from the proxy, trust in the program, and the danger. ([Behind a proxy](#behind-a-proxy))
3. *How does .NET behave at a memory limit?* Strong answer: 75 percent for the heap, the exception does not end the process, 137 for memory outside. ([Memory](#memory))
4. *What is thread pool starvation?* Strong answer: `.Result` or `.Wait()`, the signs, the proof, the repair with `await`. ([Stuck threads](#stuck-threads))
5. *How do you bring database changes into production?* Strong answer: an own step, a bundle or SQL file, old and new version side by side. ([Stopping, and changes of the database](#stopping-and-changes-of-the-database))

## Cheat sheet

| Task | How |
| --- | --- |
| Set a value | `Section__Key=value` |
| Database | `ConnectionStrings__NAME=...` |
| Believe the proxy | `ASPNETCORE_FORWARDEDHEADERS_ENABLED=true` |
| Log as JSON | `Logging__Console__FormatterName=json` |
| Save memory | `DOTNET_gcServer=0` |
| Show threads | `dotnet-stack report -p 1` |
| Show the heap | `dotnet-gcdump report -p 1` |
| Database changes | `dotnet ef migrations bundle` |

| Sign | First thought |
| --- | --- |
| Logged out at every second click | Keys not shared |
| Logged out after each update | Keys only in the container |
| Links with `http://` | Forwarded headers |
| 413 with an upload | Limit of nginx or Kestrel |
| Slow and idle | Threads are waiting |
| `OutOfMemoryException`, but it runs | Heap full, no restart |

## Primary sources

- [Host ASP.NET Core in a web farm](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/web-farm)
- [Configure data protection](https://learn.microsoft.com/en-us/aspnet/core/security/data-protection/configuration/overview)
- [Work with proxy servers and load balancers](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/proxy-load-balancer)
- [Runtime settings for the garbage collector](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector)
- [Debug thread pool starvation](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/debug-threadpool-starvation)
- [.NET diagnostic tools](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/tools-overview)

```next
Lena clicks twenty times. "Hello Lena" twenty times. She sends you a picture of a cake.
The next café is the one at the market. Its order service has 45 lines of code, and beside them a folder of 57 MB with the name `node_modules`. "What are all these things?" asks Lena. "Did anybody read them?" Nobody did. And that is the beginning of the next story.
/programming/deploying/09-nodejs-basics/ | Node.js basics for operations
```
