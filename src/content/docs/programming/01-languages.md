---
title: Programming languages compared
description: What a DevOps engineer should know about C, Rust, Go, Java, C#, Python, Node.js, React, Next.js, PHP and Ruby.
sidebar:
  order: 1
---

A developer asks how to write a program. You ask different questions. What do I
need to build it? What must be on the server? How much memory does it take? How
does it stop, and what does it print when it crashes?

This page answers those questions for each common language. You do not need to be
able to program in any of them. To learn one completely, go to the courses for
[Python](/programming/python/), [Go](/programming/go/) and [Rust](/programming/rust/).

```guess
? You start a Java service and a Node.js service, each in a container with a memory limit of 1 GiB. How much can each use for its objects if you change nothing?
- Both can use the whole 1 GiB
- Java about 768 MiB, Node.js 1 GiB
+ Java 256 MiB, Node.js about 560 MiB
! Every runtime has its own rule. The Java service can run out of memory while the container is three quarters empty. The measurements are further down this page.
```

## How code becomes a running program

A CPU understands only **machine code**: numbers that mean "add", "copy" or
"jump". Nobody wants to write that, so people write **source code**, which is
text. Something must translate. Languages differ mostly in **when** this happens.

Think of a book in a foreign language:

- **Compiled to machine code:** somebody translates the whole book before you get it. You read at full speed and never need the translator. The translation fits one kind of reader only. Examples: C, C++, Rust, Go.
- **Interpreted:** an interpreter sits beside you and translates line by line while you read. It is easy to change the book, but the interpreter must always be there. Examples: Python, Ruby, PHP.
- **Bytecode and a virtual machine:** the book is first translated into a simple in-between language. Beside you sits a fast translator who learns the pages that you read often. Examples: Java, C#.

```mermaid
flowchart LR
  subgraph C[Python, Ruby, PHP, JavaScript]
    c1[Source code] -->|runtime, while running| c3[CPU]
  end
  subgraph B[Java, C#]
    b1[Source code] -->|compiler, at build time| b2[Bytecode] -->|virtual machine, while running| b3[CPU]
  end
  subgraph A[C, C++, Rust, Go]
    a1[Source code] -->|compiler, at build time| a2[Machine code] --> a3[CPU]
  end
```

Three words you will meet everywhere:

- **Runtime:** the program that must be present to run your code, such as `python3`, `node` or `java`. A compiled Go or Rust program needs no separate one.
- **JIT compiler** (just in time): translates the busy parts of a program into machine code while it runs. Java, C# and Node.js do this. It explains why such a service is slow in its first minutes and faster later. This phase is called **warm-up**.
- **Garbage collector** (GC): finds memory that the program no longer needs and frees it. The program does not have to do this itself, but the collector uses some CPU and extra memory, and sometimes pauses the program.

In practice, the borders are soft. Python also compiles to an internal bytecode
first, and Java can be compiled to machine code in advance with GraalVM Native
Image. The three groups are still the right first picture.

## The comparison

| Language | Turned into | Needed on the server | Memory is freed by | Several CPUs at once |
| --- | --- | --- | --- | --- |
| C, C++ | Machine code | Usually the C library | The programmer | Threads |
| Rust | Machine code | Usually the C library | Rules checked by the compiler | Threads, async tasks |
| Go | Machine code | Usually nothing | Garbage collector | Goroutines |
| Java, Kotlin | Bytecode | A Java runtime (JVM) | Garbage collector | Threads, virtual threads |
| C# (.NET) | Bytecode | The .NET runtime, or bundled | Garbage collector | Threads, async tasks |
| JavaScript, TypeScript | Nothing in advance | Node.js | Garbage collector | One main thread; run several processes |
| Python | Internal bytecode | Python | Reference counting and a collector | Several processes |
| Ruby | Internal bytecode | Ruby | Garbage collector | Several processes |
| PHP | Internal bytecode | PHP, often PHP-FPM behind a web server | Reference counting, and the end of each request | Several processes |

### The same program, measured

This program only prints "hello". Each version ran 21 times on one Linux machine.
The time is the middle value, and the memory is the highest value.

| Language | Start to finish | Memory |
| --- | --- | --- |
| C (gcc 13.3) | 1.2 ms | 1.5 MB |
| Rust 1.97 | 1.3 ms | 2.2 MB |
| Go 1.27 | 1.5 ms | 2.1 MB |
| Python 3.13 | 17 ms | 11 MB |
| Node.js 22 | 26 ms | 36 MB |
| Java 21 | 45 ms | 39 MB |

```bars
title Memory for a program that only prints "hello"
C | 4 | 1.5 MB | green
Go | 5 | 2.1 MB | green
Rust | 6 | 2.2 MB | green
Python | 28 | 11 MB | blue
Node.js | 92 | 36 MB | orange
Java | 100 | 39 MB | orange
```

This shows the cost of starting the runtime, not the speed of the language. A
busy Java service can be very fast. But the numbers matter when something starts
often, for example a serverless function, a command-line tool or a scheduled job.

## Four things that go wrong in containers

These problems appear in nearly every language. Learn them once here.

### 1. The program is there, but "no such file or directory"

A C program built on Ubuntu was started in an Alpine container:

```text
exec /x/a: no such file or directory
```

The file `/x/a` exists. What is missing is its **loader**, the small helper that
loads the C library. Ubuntu and Debian use a C library called **glibc**. Alpine
uses another one, called **musl**. A program linked against one does not normally
run on the other.

The solutions are:

- Build and run on the same family of base image.
- Or build a **static** program, which carries everything inside itself. Go makes this easy with `CGO_ENABLED=0`, a setting that tells Go not to use any C code.

Python and Node.js packages can contain compiled C code too. That is why an
installation that works on Debian may start compiling, or fail, on Alpine.

### 2. The runtime does not see the memory limit as you expect

These are the real limits in a container with 1 GiB of memory:

| Runtime | Room for objects by default | How to change it |
| --- | --- | --- |
| Java 25 | 256 MiB (25%) | `-XX:MaxRAMPercentage=75` gave 768 MiB |
| Node.js 24 | 560 MiB (a little over half) | `--max-old-space-size-percentage=75` gave 816 MiB |
| .NET | 75% of the limit, by its documentation | `DOTNET_GCHeapHardLimitPercent` (the value is read as hexadecimal) |
| Go | No limit of its own | Set `GOMEMLIMIT`, for example `GOMEMLIMIT=900MiB` |
| Python, Ruby, PHP workers | No limit from the container | Choose the number of workers so that they fit; PHP has `memory_limit` per request |

This room is called the **heap**. A process needs more than its heap: thread
stacks, compiled code and network buffers also take memory. So never give the
heap 100% of the container. About 75% is a common starting point, then measure.

There are two different ways to run out:

- **The runtime notices first.** It prints a message such as `java.lang.OutOfMemoryError` or `JavaScript heap out of memory`. The heap was too small, or the program keeps too much.
- **The kernel notices first.** The process is killed without a last word, and the exit code is 137. The container limit was too small for heap plus everything else.

### 3. The runtime counts the wrong CPUs

A container was limited to one CPU with `--cpus 1` on a machine with four. Python
3.14 and Node.js 24 were both asked for the number of CPUs they can use. Both
answered 4.

If a server starts one worker per CPU, it starts too many. They share one CPU,
and the kernel pauses the container again and again. This is called
**throttling**, and users see it as random slow answers.

- **Java** reads the CPU limit by itself.
- **Go** reads it since version 1.25, if the `go` line in `go.mod` is 1.25.0 or higher.
- **Python and Node.js:** set the number of workers yourself.

### 4. The program ignores the request to stop

When Kubernetes or Docker stops a container, it sends the signal `SIGTERM`, waits,
and then kills the process with `SIGKILL`. The first process in a container has
process ID 1, and for this process Linux ignores `SIGTERM` unless the program has
said that it wants to handle it.

Four programs that only wait were stopped with `docker stop -t 5`. The option
`-t 5` means: wait at most 5 seconds before you kill it.

| Program | Time to stop | Exit code | Meaning |
| --- | --- | --- | --- |
| Go | under 1 second | 143 | Ended by `SIGTERM` |
| Java | under 1 second | 143 | Ended by `SIGTERM` |
| Python | 5 seconds | 137 | Ignored it, then killed |
| Node.js | 5 seconds | 137 | Ignored it, then killed |

Ending quickly is still not ending **well**. In every language, a service should
handle `SIGTERM` itself: accept no new requests, finish the open ones, close its
connections, then exit. Also start the program directly. If you start it through a
shell or `npm start`, the signal may never reach it.

## The languages one by one

### C and C++

*Full lessons with a lab: [C and C++](/programming/deploying/15-c-and-cpp/).*

**What it is.** C is the language of the Linux kernel, of most basic Linux tools,
and of nginx, PostgreSQL and Redis. C++ adds many features and is used in
browsers, databases and games. You rarely write them, but you run them everywhere.

**How it works.** The compiler (`gcc` or `clang`) turns each source file into
machine code, and the **linker** joins the parts. Libraries are either copied in
(**static**) or loaded at the start (**dynamic**, the files ending in `.so`).

**What makes it different.** The program manages memory by hand. That is fast, but
a mistake can overwrite other data or open a security hole.

- **Build:** `make` or CMake. It needs a compiler and the `-dev` packages of its libraries.
- **When it crashes:** `Segmentation fault`, exit code 139. The program touched memory that is not its own. A **core dump**, a copy of its memory, shows where; you open it with `gdb`.
- **Best practice:** update the system libraries in your images, because every dynamic program uses them. Ask for builds with hardening options and tests with AddressSanitizer, which finds memory errors.

### Rust

**What it is.** A language for the same jobs as C, but safer. Parts of the Linux
kernel, Firecracker (the virtual machines under AWS Lambda) and many new
command-line tools use it.

**How it works.** It compiles to machine code and has no garbage collector. Each
value has exactly one **owner**. When the owner is finished, the memory is freed.
The compiler checks this and refuses to build a program that breaks the rules.

In everyday terms: a library book has one borrower at a time who may write in it,
or many readers who may only look. Rust checks the lending list before the
library opens, not after the book is ruined.

**What makes it different.** Whole groups of memory errors cannot happen in
normal Rust code. The price is a harder start for the programmer and slow builds.

- **Build:** `cargo build --release --locked`. `--release` turns on optimisation. `--locked` stops the build if `Cargo.lock`, the file with the exact versions, would have to change.
- **When it crashes:** a message with `panicked at` and the line, usually with exit code 101. Set `RUST_BACKTRACE=1` to see the calls that led there.
- **Best practice:** never ship a debug build, which is much slower. Cache the dependencies in the pipeline. Check them for known holes with `cargo audit`.

### Go

**What it is.** The language of the cloud tools: Docker, Kubernetes, Terraform,
Prometheus and Helm are written in it.

**How it works.** It compiles quickly to one file that usually contains everything
it needs, including a small garbage collector. A **goroutine** is a very light
thread. A program can run many thousands of them, and the Go runtime spreads them
over the CPUs.

**What makes it different.** The language is small on purpose, so most Go code
looks alike. Errors are normal values that the program must check.

- **Build:** `go build`. `go.mod` lists the dependencies, and `go.sum` holds their checksums. Commit both.
- **When it crashes:** `panic:` followed by a list of goroutines, exit code 2.
- **Memory grows slowly:** often goroutines that never end. The built-in profiler **pprof** shows them. Never open pprof to the internet.
- **Best practice:** build with `CGO_ENABLED=0`, use a very small base image, set `GOMEMLIMIT` a little below the container limit, and run `govulncheck`, which reports known holes in the code you really use.

### Java and the JVM languages

*Full lessons with a lab: [Java basics](/programming/deploying/04-java-basics/), [Java applications](/programming/deploying/05-java-applications/) and [Java troubleshooting](/programming/deploying/06-java-troubleshooting/).*

**What it is.** The most common language of large companies. Kafka, Elasticsearch,
Jenkins and Keycloak run on it. Kotlin and Scala use the same runtime.

**How it works.** The compiler makes **bytecode**, packed into a `.jar` file. The
**JVM** (Java virtual machine) runs it and translates the busy parts into machine
code. The same `.jar` runs on every system with a suitable JVM.

**What makes it different.** It starts slowly, takes more memory, and is then very
fast for a long time. It also has the best tools for looking into a running
program.

- **Build:** Maven (`pom.xml`) or Gradle (`build.gradle`). Use the wrapper scripts `mvnw` and `gradlew` from the repository, so everybody builds with the same version.
- **Runtime:** a **JDK** contains the compiler and tools. A **JRE** only runs programs and is smaller. Versions 8, 11, 17, 21 and 25 have long-term support.
- **When it crashes:** a long stack trace. Read the last `Caused by:` line first, because it is usually the real reason.
- **When it hangs:** `jcmd PID Thread.print` shows what each thread is waiting for. Replace `PID` with the process ID. The tool is in the JDK, not in the JRE.
- **Best practice:** set `-XX:MaxRAMPercentage`. Add `-XX:+ExitOnOutOfMemoryError`, so that a broken process ends and is restarted. In Kubernetes, use a startup probe, because a slow start is not a fault.

### C# and .NET

*Full lessons with a lab: [.NET basics](/programming/deploying/07-dotnet-basics/) and [ASP.NET Core in production](/programming/deploying/08-dotnet-production/).*

**What it is.** Microsoft's answer to Java. Since .NET Core it is open source and
runs well on Linux. Old **.NET Framework** programs still need Windows.

**How it works.** Much like Java: bytecode, a runtime, a JIT compiler and a
garbage collector.

- **Build:** `dotnet publish -c Release`. `-c` chooses the configuration, and `Release` is the optimised one. Libraries come from NuGet.
- **Runtime:** use the `aspnet` or `runtime` image to run and the large `sdk` image only to build. Even version numbers, such as .NET 10, have long-term support of three years, odd ones of two.
- **Best practice:** for a program without a separate runtime, publish it as **self-contained**. Set configuration through environment variables, where two underscores stand for one level: `Logging__LogLevel__Default`.

### Python

**What it is.** The first choice for automation, data and machine learning.
Ansible and most cloud scripts use it.

**How it works.** The interpreter reads the source, makes internal bytecode and
runs it. In the normal build, a lock called the **GIL** lets only one thread run
Python code at a time. A free-threaded build without this lock exists, but it is
not the default, and not every library supports it.

So more threads help when a program waits for the network, but not when it
calculates. For that, you run several processes. Each has its own memory.

- **Dependencies:** always use a **virtual environment** (`python3 -m venv .venv`), a separate folder of packages for each project. Never install with `sudo pip`.
- **Pin versions:** use a lock file, for example with uv or Poetry, or a `requirements.txt` with exact versions and hashes.
- **Web service:** the built-in development server is not for production. Use Gunicorn or Uvicorn, and set the number of workers yourself.
- **When it crashes:** a traceback, exit code 1. Read the **last** line first; it holds the error.
- **Best practice:** set `PYTHONUNBUFFERED=1` in containers. Otherwise output may wait in a buffer, and the last lines before a crash are lost.

### JavaScript, TypeScript and Node.js

*Full lessons with a lab: [Node.js basics](/programming/deploying/09-nodejs-basics/) and [Node.js in production](/programming/deploying/10-nodejs-production/).*

**What it is.** JavaScript is the language of web browsers. **Node.js** runs it
on servers. **TypeScript** is JavaScript with types. The types find mistakes
during development and are removed before the program runs.

**How it works.** One main thread runs an **event loop**. Picture one waiter for
the whole café: they take an order, pass it to the kitchen, and go to the next
table without waiting. This serves many tables well. But if the waiter sits down
to do the accounts, nobody is served.

That is the typical fault of Node.js: one long calculation blocks all users.

- **Dependencies:** `package.json` lists them, and `package-lock.json` holds the exact versions. In a pipeline, use `npm ci`, which installs exactly the lock file. `npm install` may change it.
- **Runtime:** choose a version with long-term support, currently 22, 24 or 26.
- **When it crashes:** an error with a stack trace, exit code 1.
- **Best practice:** start `node server.js` directly, not through `npm start`. Handle `SIGTERM`. Set `NODE_ENV=production`. Watch the **event loop delay**, not only CPU.
- **Supply chain:** a small project can pull in hundreds of packages, and an install script of any of them can run code on your build machine. Use `npm ci --ignore-scripts` where the project allows it, and keep secrets out of the install step.

### React

*Full lessons with a lab: [React and other frontends](/programming/deploying/11-react/).*

**What it is.** Not a language, but a JavaScript **library** for user interfaces.
Similar ones are Vue, Svelte and Angular.

**How it works.** The developer describes how the page should look for given data.
When the data changes, React updates the changed parts of the page. All this
happens **in the browser of the user**.

**What it means for you.** After the build (`npm run build`, often with Vite), a
plain React app is a folder of HTML, CSS and JavaScript files. You do not need
Node.js in production. nginx, or object storage with a CDN, is enough.

- **Unknown paths:** `/orders/17` is not a file. The web server must return `index.html` for it, or a reload of the page gives 404.
- **Caching:** files with a hash in their name, such as `app.3f9c1.js`, can be cached for a year. `index.html` must be checked each time, or users keep the old version.
- **Settings are fixed at build time.** Variables such as `VITE_API_URL` are written into the files. If you change them on the server, nothing happens.
- **Nothing in it is secret.** Every user can read the files. Never build an API key with write access into a frontend.

### Next.js

*Full lessons with a lab: [Next.js and other full-stack frameworks](/programming/deploying/12-nextjs/).*

**What it is.** A **framework** built on React that can also run on the server.
Similar ones are Nuxt (Vue) and SvelteKit (Svelte).

**How it works.** For each page, the developer chooses where the HTML is made:

```cards
file | Static | Made once, during the build. The fastest way
server | On the server | Made for each request, with fresh data
clock | Static with renewal | Made in advance and renewed from time to time
laptop | In the browser | Made on the device of the user, like plain React
```

**What it means for you.** Unlike plain React, most Next.js apps need a running
Node.js server, with everything that belongs to one: memory limits, health checks,
logs and security updates. Only an app with `output: 'export'` is a plain folder.

- **Small image:** `output: 'standalone'` in the configuration collects only the files that the server needs. You must copy `public` and `.next/static` beside them.
- **Two kinds of settings:** variables that begin with `NEXT_PUBLIC_` are written into the browser files during the build. All others stay on the server. Server settings are read at run time only by pages that are made per request.
- **Several copies:** each keeps its own cache by default, so two users can see different versions of a page. A shared cache, for example in Redis, solves this.
- **One build for all copies:** build the image once and use it everywhere. If each copy is built separately, you may see `Failed to find Server Action`.
- **Best practice:** put a reverse proxy such as nginx in front, and update quickly. The flaw CVE-2025-55182 in React Server Components let anybody run code on the server without a login.

### PHP and Ruby

*Full lessons with a lab: [PHP](/programming/deploying/13-php/) and [Ruby](/programming/deploying/14-ruby/).*

**PHP** runs WordPress and a large part of the web. **PHP-FPM** keeps a group of
worker processes ready behind nginx. Each request starts almost from zero, which
makes PHP robust.

- Install libraries with `composer install --no-dev`. `--no-dev` leaves out the packages that only developers need.
- Turn on **OPcache**, which keeps the compiled bytecode in memory.
- `502 Bad Gateway` from nginx often means that PHP-FPM is down. `504` means that it took too long, sometimes because all workers were busy (`pm.max_children`).

**Ruby** is best known for the web framework Rails. GitLab uses it. It behaves
much like Python: several processes, usually with the server Puma.

- `Gemfile.lock` holds the exact versions. `bundle install` reads it.
- Background jobs, often with Sidekiq, are a separate process. Deploy, watch and scale them separately.

## One good image pattern for all of them

The tools that build a program should not be in the image that runs it. A
**multi-stage build** uses a large image to build and copies only the result into a
small one. This example is for Go:

```dockerfile
FROM golang:1.27 AS build
WORKDIR /src
COPY go.mod ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -o /app .

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /app /app
ENTRYPOINT ["/app"]
```

Line by line:

1. `FROM golang:1.27 AS build` starts from an image with the Go compiler and calls this stage `build`.
2. `WORKDIR /src` works in the folder `/src`.
3. `COPY go.mod ./` copies only the list of dependencies. If the project has a `go.sum`, copy it here too.
4. `RUN go mod download` downloads them. As long as the list does not change, Docker reuses this step and skips the download.
5. `COPY . .` copies the rest of the source code.
6. `RUN CGO_ENABLED=0 go build` builds a static program. `-trimpath` removes the folder names of the build machine, and `-o /app` sets the name of the result.
7. The second `FROM` begins a new, nearly empty image. It has no shell and no package manager, and `nonroot` means that the program does not run as root.
8. `COPY --from=build` takes only the finished program from the first stage.
9. `ENTRYPOINT ["/app"]` starts it directly, without a shell, so it receives `SIGTERM`.

The finished "hello" image was 2.2 MB to download.

For other languages, only the two images and the copied files change:

| Language | Build with | Run with | Copy across |
| --- | --- | --- | --- |
| Rust | `rust` | A slim Debian image of the same release | The program from `target/release` |
| Java | A JDK image | A JRE image | The `.jar` file |
| C# | `dotnet/sdk` | `dotnet/aspnet` | The published folder |
| Python | `python` | `python:...-slim`, same version | The virtual environment and the code |
| Node.js | `node` | `node:...-slim`, same version | The code and production `node_modules` |
| React | `node` | nginx | The build folder, `dist` with Vite |
| Next.js | `node` | `node:...-slim`, same version | `standalone`, `static` and `public` |

## Best practices for every language

**Build**

- Commit the lock file, and use the install command that refuses to change it.
- Build once, then move the same image from test to production.
- Pin the version of the language and of the base image.
- Run tests, a linter and a dependency scan in the pipeline.

**Run**

- Use a supported version, and know the date when its support ends.
- Set memory and CPU limits, then tell the runtime about them where it does not notice.
- Run as a normal user, never as root.
- Handle `SIGTERM`, and test it.
- Write logs to standard output, one event per line, best as JSON.
- Read settings from environment variables or files, and secrets from a secret store.

**Observe**

- For languages with a garbage collector, watch heap size and pause times.
- For Node.js, watch the event loop delay. For worker-based servers, watch how many workers are busy.
- Learn one command per language that shows what a running process is doing.

## Which language wrote this error?

| You see | Language | First thought |
| --- | --- | --- |
| `Segmentation fault`, exit code 139 | C, C++ | Memory error in the program or a library |
| `panicked at src/main.rs` | Rust | The line is in the message; set `RUST_BACKTRACE=1` |
| `panic:` and `goroutine 1 [running]` | Go | Read the first lines, then the first file of your own project |
| `Exception in thread "main"` | Java | Find the last `Caused by:` |
| `Unhandled exception. System...` | C# | Read the first line, then the first `at` line |
| `Traceback (most recent call last)` | Python | Read the last line |
| `Cannot read properties of undefined` | JavaScript | A value was missing, often from an API answer |
| Exit code 137, no message | Any | Killed: out of memory, or it did not stop in time |
| Exit code 143 | Any | Ended by `SIGTERM`, normally a planned stop |

## Questions to ask about any new service

The course [Deploying other languages](/programming/deploying/) answers them for each language, and ends with a [method for services that nobody knows](/programming/deploying/19-unknown-service/).

1. Which language and version is it, and until when is that version supported?
2. How is it built, and is the lock file in Git?
3. What must be in the image to run it?
4. How much memory does it need at the start and under load?
5. How many workers or threads does it use, and who sets the number?
6. What does it do when it receives `SIGTERM`?
7. Which settings are fixed at build time, and which are read at the start?
8. How do you look inside when it hangs?

## Sources

- [Go: container-aware GOMAXPROCS](https://go.dev/blog/container-aware-gomaxprocs)
- [Oracle: Java SE support roadmap](https://www.oracle.com/java/technologies/java-se-support-roadmap.html)
- [Node.js: releases](https://nodejs.org/en/about/previous-releases)
- [Python: free threading](https://docs.python.org/3/howto/free-threading-python.html) and [multiprocessing](https://docs.python.org/3/library/multiprocessing.html)
- [.NET: garbage collector settings](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector)
- [Next.js: self-hosting](https://nextjs.org/docs/app/guides/self-hosting)
- [React: the flaw in Server Components](https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components)
- [The Rust book: ownership](https://doc.rust-lang.org/book/ch04-00-understanding-ownership.html)
- [Docker: multi-stage builds](https://docs.docker.com/build/building/multi-stage/)

The measurements on this page come from one Linux machine with 4 CPUs and Docker
29.10. Your numbers will differ, but the order should be similar.
