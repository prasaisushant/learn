---
title: Field guide to more languages
description: Kotlin, Scala, Elixir, Deno, Bun, Perl, R, Swift, Dart, Zig, WebAssembly and others, and a method for every language that you have never seen.
sidebar:
  order: 16
---

*Tested with Elixir 1.20.5 on Erlang/OTP 29, Deno 2.9 and Perl 5.44 in Docker 29.10. The other languages on this page are described from their documentation and were not tested here.*

```story
Three new cafés, three boxes. In the first one is a file `mix.exs`. In the second one, a `deno.json`. In the third one, there is only `receipts.pl`, and it is older than Lena.
"I have never seen any of these," she says. "Shall we call somebody?"
You put three sheets of paper on the table. On each one, you write the same five questions. "We have never seen them," you say, "but I know what they will answer."
```

```guess
? You must deploy a program in a language that you have never heard of. What do you read first?
- A course about the language
- The source code, from the beginning
+ The names of the files in the top folder
! The names tell you nearly everything: the package manager, the versions, how to build, how to start. There are hundreds of languages, but only three families, and you know all three.
```

## The basics first

In the first lesson, you got to know three families. Nothing new has come since then, only new names:

```cards
terminal | Machine code | One program for one system. Like C, Go, Rust
box | Bytecode | Needs a virtual machine. Like Java, .NET
file | Source code | Needs an interpreter. Like Python, PHP, Ruby
```

And five questions:

1. **Which files** describe the versions? (Manifest and lock file)
2. **How is it built,** and what is the result?
3. **What does it need** at run time?
4. **How does it start,** and on which port?
5. **How does it get its settings?**

This page answers them for the languages that you will meet some day. You do not read it from the first to the last line. Take it like a guide to birds: look when you see one.

:::tip[First visit?]
Do the [lab](#demo-lab), three small boxes in three languages. Read [Elixir](#elixir-and-erlang) after it, because it really thinks differently. Everything else is for looking up.
:::

## Why this matters

The large languages have good guides and tired experts. The rare ones have nobody. In every company, there is one program in such a language, it does something important, such as invoices, and the person who wrote it has left. When it stands still, you are asked, not because you know Perl, but because you are calm.

## Objectives

After this page you can:

- recognise more than fifteen languages by their files
- put each one into a family, and know from this what it needs
- pack an Elixir release, a Deno service and a Perl script into images
- explain "let it crash" and permissions in the runtime
- use one method for languages that are not on this page

## Prerequisites

- [From code to a running service](/programming/deploying/01-from-code-to-service/)
- [Java basics](/programming/deploying/04-java-basics/), [Node.js basics](/programming/deploying/09-nodejs-basics/) and [C and C++](/programming/deploying/15-c-and-cpp/): most of the rare languages are relatives of these three

## Mental model

```mermaid
flowchart TB
  F["Files in the top folder"] --> M{"Do you know<br/>the manifest?"}
  M -->|yes| T["Look into the table"]
  M -->|no| S["Search for the name<br/>of the file"]
  T --> Q["Five questions"]
  S --> Q
  Q --> A["Machine code:<br/>last stage nearly empty"]
  Q --> B["Virtual machine:<br/>last stage with a runtime"]
  Q --> C["Interpreter:<br/>last stage with interpreter and packages"]
```

## In depth

### The table

| File | Language | Family | Build | Start |
| --- | --- | --- | --- | --- |
| `build.gradle.kts` | Kotlin | JVM | `./gradlew build` | `java -jar` |
| `build.sbt` | Scala | JVM | `sbt stage` or `sbt assembly` | A start script, or `java -jar` |
| `project.clj`, `deps.edn` | Clojure | JVM | `lein uberjar` | `java -jar` |
| `mix.exs` | Elixir | BEAM | `mix release` | `bin/NAME start` |
| `rebar.config` | Erlang | BEAM | `rebar3 as prod release` | `bin/NAME foreground` |
| `gleam.toml` | Gleam | BEAM | `gleam export erlang-shipment` | `./entrypoint.sh run` |
| `deno.json` | TypeScript with Deno | Interpreter with JIT | None, or `deno compile` | `deno run ...` |
| `bun.lock` | TypeScript with Bun | Interpreter with JIT | None, or `bun build --compile` | `bun run ...` |
| `cpanfile`, `Makefile.PL`, `*.pl` | Perl | Interpreter | `cpanm --installdeps .` | `perl NAME.pl` |
| `renv.lock`, `*.R` | R | Interpreter | `renv::restore()` | `Rscript NAME.R` |
| `Project.toml`, `*.jl` | Julia | JIT | `Pkg.instantiate()` | `julia --project NAME.jl` |
| `*.rockspec`, `*.lua` | Lua | Interpreter | `luarocks install` | It has no program of its own. It lives inside of another one: nginx (OpenResty), Kong, Redis. Its errors are in the log of **that** program, and one slow call stops all guests of an nginx worker |
| `Package.swift` | Swift | Machine code | `swift build -c release` | The program |
| `pubspec.yaml` | Dart, Flutter | Machine code, or files for the web | `dart compile exe`, `flutter build web` | The program, or a web server |
| `build.zig` | Zig | Machine code | `zig build -Doptimize=ReleaseSafe` | The program |
| `*.cabal`, `stack.yaml` | Haskell | Machine code | `cabal build`, `stack build` | The program |
| `dune-project` | OCaml | Machine code | `dune build` | The program |
| `shard.yml` | Crystal | Machine code | `shards build --release` | The program |
| `*.nimble` | Nim | Machine code, through C | `nimble build -d:release` | The program |
| `*.cbl` | COBOL | Machine code | `cobc -x` (GnuCOBOL) | The program, or a mainframe |

### Relatives of Java: Kotlin, Scala, Groovy, Clojure

They all make bytecode for the JVM. For you, **they are Java**: the same images, the same memory settings, the same `jcmd`. The error traces look the same, with strange names in it.

- **Kotlin** is the usual language for Android and common with Spring Boot. In a trace, you see `MainKt`.
- **Scala** has a slow build that needs much memory. `sbt` needs 2 GB or more. The version of `sbt` itself stands in `project/build.properties`. **Spark** programs are often in Scala. There, the version of Scala is part of the name of the library (`spark-core_2.13`), and a mixture ends with `NoSuchMethodError`.
- **Clojure** programs may open an *nREPL*, often on port 7888. Whoever reaches it, can run any code in the living program, without a login. Never put it into a Service.
- **Groovy** is the language of the `Jenkinsfile`, and of older Gradle files. Jenkins runs it in a closed room, the *sandbox*. `RejectedAccessException: Scripts not permitted to use method ...` is this protection and no fault. Use a ready step or a library that somebody has checked. An administrator can allow a single method. Never switch the sandbox off.

### Elixir and Erlang

**Erlang** was made in the eighties for telephone exchanges, which must never stop. **Elixir** is a younger language on the same virtual machine, called **BEAM**. The web framework is **Phoenix**. WhatsApp and RabbitMQ are built with Erlang.

The special thing: a program consists of thousands of tiny **processes**. They are not processes of Linux, they live inside of the BEAM, and each one has its own memory. **Supervisors** watch them:

```scene
title Let it crash
s person 50,0 "Supervisor" "watches"
a gear 0,2 "Process 1" "guest 1"
b gear 50,2 "Process 2" "the card"
c gear 100,2 "Process 3" "guest 2"
step A supervisor starts the processes and watches them. | s>a "starts" blue ; s>b "starts" blue ; s>c "starts" blue | hi s
step One of them has an error. It dies. The others do not notice it, because they share no memory. | b>s "dead" red | hi b
step The supervisor starts a new one, with a clean beginning, in less than a millisecond. | s>b "start again" green | hi b
step If this happens too often in a short time, the supervisor gives up and dies itself. Then its own supervisor decides. | | hi s
```

It is Kubernetes in small, inside of one program, thirty years earlier.

What you need for the operation:

| Topic | Answer |
| --- | --- |
| Result | `mix release` makes a folder with the program **and** the virtual machine (called ERTS). No Elixir on the server |
| Same system | The BEAM in it is machine code. Build and run on the same Debian version, or `GLIBC_... not found` |
| Settings | `config/runtime.exs` is read at the **start**, `config/config.exs` during the **build** |
| Phoenix | `SECRET_KEY_BASE`, `PHX_SERVER=true` (without it, no port is open), `PHX_HOST` |
| Styles and scripts | `mix assets.deploy` in the build, **before** `mix release`. Without it: `Could not find static manifest`, and pages without styles |
| Database changes | The finished image has no `mix`. A function of the release does it: `bin/NAME eval "MyApp.Release.migrate"`, once, as a Job before the update. `mix phx.gen.release` writes this function |
| Look inside | `bin/NAME remote` opens a shell in the running program. `bin/NAME rpc '...'` runs one line |
| CPU | One process of Linux uses all CPUs, see below |
| Cluster | Several copies can connect to one large system, see below |

**CPU: the schedulers.** A **scheduler** is a thread of Linux that runs the tiny processes, one after the other. The BEAM starts one for each CPU. It sees the limit of a container by itself. We asked it on a machine with 4 CPUs, in a container with `--cpus 2`: 4 schedulers exist, 2 of them work. So normally you set nothing. If you must, the variable is `ERL_FLAGS="+S 2:2"`. The first number says how many exist, the second one how many work at the start.

A scheduler without work does not sleep at once. It looks around for a moment, whether something new comes (*busy waiting*). So a quiet program can show some CPU use that is no real work. With a small CPU limit, this costs time that you need later, and an automatic scaling by CPU adds copies for nothing. `ERL_FLAGS="+sbwt none"` switches it off.

**Cluster.** The copies need four things:

1. The same secret, the **cookie** (`RELEASE_COOKIE`). **Who has the cookie, can run everything.**
2. Open ports between them: 4369 for the "telephone book" `epmd`, and one more for each copy. This one is chosen at random at each start, so nobody can open it. The developers fix it in `rel/vm.args.eex`: `-kernel inet_dist_listen_min 9100 inet_dist_listen_max 9100`. Open both only between the copies, never to the internet.
3. A name that the others can reach: `RELEASE_DISTRIBUTION=name` and `RELEASE_NODE=stamps@10.0.3.7`, with the address of the pod.
4. Somebody who tells them about each other. In Kubernetes, this is usually the library **libcluster**. It asks the DNS for all addresses of a service without an own address (*headless Service*).

:::caution
A crash inside of the program is normal here, and does not end the container. So `restarts: 0` says little. Watch the log for "terminating" and numbers of the program itself.
:::

### Deno and Bun

Both run JavaScript and TypeScript without a build, like [Node.js](/programming/deploying/09-nodejs-basics/), but as one single program that contains everything: package manager, tests, formatter.

**Deno** has one idea that you should know: **a program may do nothing, until you allow it.**

| Option | Allows |
| --- | --- |
| `--allow-net=api.example.com` | Network, only to this address |
| `--allow-read=/data` | Reading, only there |
| `--allow-write=/data` | Writing |
| `--allow-env=PORT` | Reading this variable |
| `--allow-run` | Starting other programs. They run without the protection of Deno, so this is nearly everything |
| `--allow-ffi` | Loading libraries in machine code (`.so` files). Deno cannot watch them either |
| `-A` | All of it. Convenient, and the idea is lost |

```scene
title The guard in the runtime
p file 0,1 "server.ts" "the program"
d shield 50,1 "Deno" "has the list"
a db 100,0 "prices.json" "on the list"
b key 100,2 "/etc/passwd" "not on the list"
step The program cannot open anything itself. It must ask Deno. | p>d "may I?" blue | hi d
step `prices.json` is on the list of the start command. | d>a "yes" green | hi a
step `/etc/passwd` is not. The program gets an error instead of the file, also if a burglar has asked. | d>b "NotCapable" red | hi b
```

If a right is missing, the error names it: `NotCapable: Requires read access to ...`. In a container, nobody can answer a question, so it is an error at once.

**Bun** aims at speed, and at being a replacement for Node.js. It uses another engine (JavaScriptCore, from Safari). `bun install --frozen-lockfile` reads `bun.lock`. Not every package for Node.js works. If a strange error only happens with Bun, test the same program with Node.js.

The other direction does not always work. If the code uses functions that begin with `Deno.` or `Bun.`, it does not run in an image of Node.js. Take the official ones, `denoland/deno` or `oven/bun`.

**Deno fetches missing packages at the start.** Then each start depends on the internet. So load them in the build: copy `deno.json` and `deno.lock`, then `deno install --frozen` (the lock file must fit). This loads only what stands in `deno.json`. If the source names packages directly (`npm:...`, `jsr:...`, `https://...`), copy the source too, and write `deno install --frozen --entrypoint server.ts`. Start with `--cached-only`, which forbids any download.

### Perl

For twenty years, Perl was the glue of system administration, and it is still installed on most Linux systems. Old scripts for reports, mail and backups live for a very long time.

- `Can't locate JSON/MaybeXS.pm in @INC` means: the module `JSON::MaybeXS` is missing. `@INC` is the list of folders that Perl searches. Turn `/` into `::` and leave out `.pm`, and you have the name.
- The archive of all modules is **CPAN**. `cpanm NAME` installs one. In Debian, many are also packages: `libjson-maybexs-perl`.
- **Do not replace the Perl of the system,** and do not install modules into it. Tools of the system use it. Take a container.
- `perl -c script.pl` only checks the syntax, like `bash -n`.
- **CGI** is the oldest way to make a web page with a program: the web server starts a **new process for each request**. Perl then loads all modules each time, and this is slow. The repair needs little new code: let processes stay alive, for example with **Starman**, as PHP does with FPM.

### R and Julia

They come from data science, and arrive as "we have a model, please put it on a server".

- **R** needs many packages of the system (`libcurl4-openssl-dev` and others), and compiles for a long time, because the usual archive CRAN has only source code for Linux. The *Posit Package Manager* has finished packages, and Debian has some under names such as `r-cran-ggplot2`. Restore `renv.lock` before you copy the code, and the layer stays in the cache. The images `rocker/r-ver` and `rocker/shiny` help. Web applications with **Shiny** keep a connection for each user, and one R process calculates one thing at a time.
- **Julia** compiles functions at the first use. The first request is therefore very slow. A warm-up before the health check helps.

### Swift, Dart, Zig, Haskell and others

They make machine code. So the rules from [C and C++](/programming/deploying/15-c-and-cpp/) are valid: which processor, which C library, which shared libraries. The pattern is always: a build stage with the large image of the language, and a last stage with nearly nothing.

- **Zig** is still before version 1.0. Each 0.x changes the language, so take exactly the version of the project.
- **Swift** also exists for servers (framework **Vapor**). The last stage is `swift:6-slim`, or a static build with the *Static Linux SDK*.
- **Haskell** has a garbage collector in its programs, like Go. Give it a limit below the one of the container: `./NAME +RTS -M400m -RTS`. It works if the program was linked with `-rtsopts`.
- **COBOL** programs usually read and write files at night. Ask about three things: the form of the files (fixed length, and often the character set EBCDIC of the mainframe instead of ASCII), the licence, and the point from where one can start again after a crash. Otherwise, half of the payments run twice.
- **Flutter** makes apps for phones, and also web pages: `build/web` is a folder with files. Deploy it like [React](/programming/deploying/11-react/).

### Generators for static pages

Hugo, Jekyll, Astro, Docusaurus, MkDocs, Sphinx: they read text and write HTML. **The language in which they are written is not important after the build.** One command, one folder (`public`, `_site`, `dist`, `build`, `site`), a web server or a bucket. The rules for caches are the same as for React.

### WebAssembly

**WebAssembly** (*Wasm*) is a small, common machine code that no real processor has. Compilers for Rust, C, Go and others can write it. It runs in the browser, and with a small runtime such as **Wasmtime** also on a server. There, it starts in milliseconds, runs on every processor, and may do nothing without permission.

```scene
title One file, three processors
r file 0,1 "Rust, C, Go" "source code"
w parcel 40,1 "filter.wasm" "one file"
a server 100,0 "Intel server" "Wasmtime"
b chip 100,1 "ARM server" "Wasmtime"
c laptop 100,2 "Browser" "has it inside"
step The compiler makes one file for a processor that does not exist. | r>w "compile" blue | hi w
step A small runtime on each computer turns it into real machine code. | w>a "" green ; w>b "" green ; w>c "" green | hi w
```

You meet it today as a plugin: filters in Envoy and Istio, functions at a CDN. Kubernetes can start it too. There, a program called **containerd** starts the containers on each server, with a small helper for each kind of container, the *shim*. With another shim, it starts Wasm files. For normal services with database and network, containers are still the usual way.

### A method for all others

1. **`ls -a` in the top folder.** Search the web for the name of the file that you do not know, together with the word "manifest".
2. **Look for a Dockerfile, a pipeline file or a `Makefile`.** The old build is the best documentation. `README` often lies, the pipeline does not.
3. **Find out the family.** `file PROGRAM` says "ELF 64-bit" for machine code.
4. **Is there an official image?** Then its page usually has an example of a Dockerfile.
5. **Build it in a container, with the old versions.** First make it run as it was, and only then update. If this is not possible any more, because the packages have left the internet (`404` at `apt-get update`), build a small change **on top of** the old image: `FROM old-image@sha256:...` and one `COPY`. This is for an emergency, and the move to a new system comes after it. (Old Debian packages move to `archive.debian.org`.)
6. **Write the five answers into the repository.** You will need them again in two years.

## Worked example

**Problem:** a folder with `Package.swift`, `Package.resolved`, `Sources/` and nothing else. You have never seen Swift.

1. **Search:** `Package.swift` is the manifest of the Swift Package Manager. `Package.resolved` sounds like the exact versions, so it is the lock file.
2. **Family:** the documentation says "compiles to machine code".
3. **Official image:** `swift:6` with the compiler, `swift:6-slim` with only the libraries for running. The names follow the pattern that you know from Node.js, .NET and Ruby.
4. **Build:** `swift build -c release`. For the lock file, there is `--force-resolved-versions`, the same thing as `npm ci`.
5. **Result:** in `.build/release/NAME`. `ldd` shows some `libswift...so`. They are in the slim image.
6. **Dockerfile:** two stages, same version, normal user. It is the Dockerfile from lesson 2, with other words.

Twenty minutes, without a single line of Swift.

## Demo lab

Files are in
[`labs/programming/deploying/16-more-languages`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/16-more-languages).

```bash norun
cd ~/learn/labs/programming/deploying/16-more-languages
./setup.sh
```

**1. Three boxes. Look only at the names.**

```bash
ls box-1 box-2 box-3
```

```text
box-1:
Dockerfile
lib
mix.exs

box-2:
deno.json
prices.json
server.ts

box-3:
Dockerfile
cpanfile
receipts.pl
receipts.txt
```

**2. Box 1, Elixir.** The Dockerfile makes a release and copies it into a plain Debian:

```bash
cat box-1/Dockerfile
docker build -q -t stamps box-1
docker run -d --name stamps -p 8160:4000 stamps
sleep 4
curl -s http://localhost:8160/
docker top stamps -o pid,args | cut -c1-60
```

```text
FROM elixir:1.20-slim AS build
WORKDIR /app
ENV MIX_ENV=prod
COPY . .
RUN mix release

FROM debian:13-slim
WORKDIR /app
ENV LANG=C.UTF-8
COPY --from=build --chown=nobody /app/_build/prod/rel/stamps ./
USER nobody
CMD ["bin/stamps", "start"]
sha256:afb6420c7bb7aa429bf02114536866d64512421f94460f3ece66a089acdd4e62
2626e943ae4e602974f9623db877f08a6167942d7ecc8d5c3b17eced5f4b11a5
Blue Cup stamps, 68 processes inside
PID                 COMMAND
23595               /app/erts-17.1.4/bin/beam.smp -- -root /
23657               /app/erts-17.1.4/bin/epmd -daemon
23661               erl_child_setup 20000
```

More than sixty processes inside, and for Linux it is only one, named `beam.smp`. The others are helpers: `epmd` is the telephone book for a cluster and listens on port 4369. `erl_child_setup` starts programs from outside, if the BEAM needs one.

**3. Let it crash.** Collect three stamps, then kill the inner process that has the card:

```bash
for path in stamp stamp stamp crash stamp; do curl -s http://localhost:8160/$path; done
docker inspect -f '{{.State.Status}}, restarts: {{.RestartCount}}' stamps
```

```text
stamp 1
stamp 2
stamp 3
the process with the card is dead
stamp 1
running, restarts: 0
```

The supervisor has started a new process at once. The card begins at 1 again, because its memory died with it. Docker has not noticed anything.

**4. Ask the running program.**

```bash
docker exec stamps bin/stamps rpc 'IO.inspect(length(Process.list()))' 2> /dev/null | tail -1
docker exec stamps ls
docker rm -f stamps
```

```text
69
bin
erts-17.1.4
lib
releases
stamps
```

`erts-...` is the virtual machine that travels with the program.

**5. Box 2, Deno.** First without any rights. (`NO_COLOR=1` switches off the colours.)

```bash
docker run --rm -e NO_COLOR=1 -v "$PWD/box-2:/app:ro" -w /app denoland/deno run server.ts < /dev/null 2>&1 | head -1
cat box-2/deno.json
```

```text
error: Uncaught (in promise) NotCapable: Requires env access to "PORT", run again with the --allow-env flag
{
  "tasks": {
    "start": "deno run --allow-net --allow-env=PORT --allow-read=prices.json server.ts"
  }
}
```

The file `deno.json` has a task with exactly the needed rights:

```bash
docker run -d --name prices -p 8161:8000 -e NO_COLOR=1 -v "$PWD/box-2:/app:ro" -w /app denoland/deno task start
sleep 2
curl -s http://localhost:8161/tea
curl -s -w ' %{http_code}\n' http://localhost:8161/passwd
docker logs prices 2>&1 | grep NotCapable
docker rm -f prices
```

```text
e7f00cc602388924156909b7ab853ea95549b6961a15210016ea6602500a140e
tea costs 2.5
Internal Server Error 500
NotCapable: Requires read access to "/etc/passwd", run again with the --allow-read flag
prices
```

The program has a hole: under `/passwd`, it tries to read a file of the system. The runtime stops it. In most other languages, the file would now be on the internet.

**6. Box 3, Perl.**

```bash
docker run --rm -i -v "$PWD/box-3:/app:ro" -w /app perl:5.44-slim perl receipts.pl < box-3/receipts.txt 2>&1 | head -1 | cut -c1-100
cat box-3/cpanfile
docker build -q -t receipts box-3
docker run --rm -i receipts < box-3/receipts.txt
```

```text
Can't locate JSON/MaybeXS.pm in @INC (you may need to install the JSON::MaybeXS module) (@INC entrie
requires 'JSON::MaybeXS', '>= 1.004';
sha256:49601e3ff0c1583e682c22ecabdfa5bbc0d497789ba4cf9ea89419df1dfba1d2
coffee     7.00
tea        2.50
```

The error names the missing module, and the Dockerfile installs what is in `cpanfile`. (`-i` connects the input of your shell with the container.)

**7. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. To which family does Kotlin belong, and what follows from this for memory settings?
2. What is a supervisor in Elixir?
3. What may a Deno program do without any option?

**Apply**

4. Give the build command for each file: `build.sbt`, `mix.exs`, `pubspec.yaml` (web page), `Package.swift`.
5. Write the start command for a Deno service that only listens on the network and reads `/data`.
6. Which module do you install for `Can't locate DateTime/Format/ISO8601.pm in @INC`?

**Troubleshoot**

7. A Phoenix application starts without an error in the container, but no port is open. Which variable do you check?
8. An Elixir release says `GLIBC_2.38 not found`. Why, although no C was written?
9. The Spark program of a team ends with `NoSuchMethodError: scala.Predef$...`. What do you compare?

**Design**

10. A team wants to write a new service in a language that nobody else in the company uses. Which three conditions do you name?
11. An important Perl script from 2006 runs on a server that will be switched off. Make a plan without rewriting the script.
12. An Elixir service crashes inside a hundred times per hour, and nobody has noticed. Which signals do you set up?

<details>
<summary>Solutions</summary>

1. To the JVM family. All settings are those of Java, for example `MaxRAMPercentage`.
2. A process that watches others and starts them again if they die.
3. Calculate and write to the output. No files, no network, no variables.
4. `sbt stage` (or `assembly`), `mix release`, `flutter build web`, `swift build -c release`.
5. `deno run --allow-net --allow-read=/data server.ts`
6. `DateTime::Format::ISO8601`
7. `PHX_SERVER=true`
8. The release contains the virtual machine BEAM, and this is a C program. It was built on a newer Debian than the last stage.
9. The version of Scala with which the program was built, and the one of the Spark cluster.
10. For example: two or more people who can repair it at night. Good libraries for logs, numbers and the database. A build in the pipeline with a lock file, and somebody who does the updates.
11. Collect: which Perl, which modules (`perl -MModule -e1` tests one), which files, which times in cron. Build a container with the same version of Perl and the modules. Let both run side by side for some days and compare the results. Then switch over. Write down the five answers.
12. Count the crashes from the log ("terminating") or from the telemetry of the program, and alarm if the number rises. Also look at errors as the users see them.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `./break.sh`.

**What the user reports:** "I have packed all three boxes. None of them works."

There is one fault in each box, in the folder `broken/`.

```bash norun
docker build -q -t stamps:broken broken/box-1 && docker run --rm --name broken stamps:broken
docker run --rm --name broken -v "$PWD/broken/box-2:/app:ro" -w /app denoland/deno task start
docker build -q -t receipts:broken broken/box-3 && docker run --rm -i receipts:broken < box-3/receipts.txt
```

The first two should start and stay (end them with Ctrl+C), the third one should print two sums.

<details>
<summary>Solution</summary>

1. `version 'GLIBC_2.38' not found (required by .../erts-.../bin/...)`. The last stage is `debian:12-slim`, but the release was built on Debian 13. Write `debian:13-slim`.
2. `NotCapable: Requires read access to "prices.json"`. In `deno.json`, add `--allow-read=prices.json`. Not `-A`.
3. `Can't locate JSON/MaybeXS.pm`. The Dockerfile installs the module `JSON`, which is another one. Copy `cpanfile` and use `cpanm --notest --installdeps .`, or install `JSON::MaybeXS`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A repository has the file `build.sbt`. Which runtime will you need?
- Node.js
+ A JVM
- None
! `sbt` builds Scala, and Scala makes Java bytecode.

? Type the command that builds an Elixir program for a server.
= mix release
! It contains the virtual machine too.

? One of the inner processes of an Elixir program dies. What happens usually?
- The container ends
+ A supervisor starts it again
- The server restarts
! And Docker does not notice it.

? Which Deno option allows everything? Type it.
= -A
~ --allow-all
! Then the protection is gone.

? `Can't locate JSON/MaybeXS.pm in @INC`. How is the module called? Type it.
= JSON::MaybeXS
! Folders become `::`, and `.pm` is left out.

? `flutter build web` makes ...
- a server program
+ a folder with files for a web server
- an app for Android
! Deploy it like React.

? Which of these is in the family "machine code"?
- Clojure
- Perl
+ Zig
! Clojure is JVM, Perl is interpreted.

? A Phoenix application runs, but no port is open. What is missing?
+ `PHX_SERVER=true`
- A JVM
- Node.js
! Without it, a release does not start the web server.

? You do not know a language at all. What is your best documentation in the repository?
- The oldest source file
+ The pipeline or the Dockerfile
- The licence
! It is the way that really worked.

? Who knows the cookie of an Erlang cluster can ...
- only read numbers
+ run any command in all its nodes
- change nothing
! Treat it like a root password.
```

## Common mistakes

- **Learning the language first.** The five questions are enough for the operation.
- **Updating and moving at the same time.** First the same version in the new place.
- **`-A` in Deno**, "because it did not work otherwise".
- **Installing Perl or Python modules into the system.**
- **Release and last stage with different systems.**

## In production

- **Keep the old build image.** For rare languages, old versions disappear from the internet. Store the image and the packages in your own registry.
- **Vulnerability scanners** know the large languages well and the rare ones hardly. "0 found" can mean "nothing understood".
- **Tools such as `mise` and `asdf`** install the right versions of many languages from one file (`mise.toml`, `.tool-versions`). This file is also a good answer to question 1.

## The same idea in other languages

- **Starting again instead of repairing:** supervisors in Elixir, `systemd` with `Restart=`, Kubernetes. In [Go](/programming/go/) and [Rust](/programming/rust/), you must write it yourself.
- **Permissions in the runtime:** Deno and WebAssembly have them. Everywhere else, the container must do it: normal user, read-only file system, network rules.
- **One file with everything:** `deno compile`, `bun build --compile`, single files in [.NET](/programming/deploying/07-dotnet-basics/). It is the wish to be as simple as Go.

## Oral questions

1. *You get a program in an unknown language. How do you proceed?* Strong answer: names of files, family, old pipeline, official image, same version first, write it down. ([A method for all others](#a-method-for-all-others))
2. *What is special about Elixir and Erlang for operations?* Strong answer: inner processes, supervisors, release, same system, cookie. ([Elixir and Erlang](#elixir-and-erlang))
3. *How does Deno differ from Node.js?* Strong answer: permissions, TypeScript directly, one tool. ([Deno and Bun](#deno-and-bun))
4. *Why is a Kotlin service no new topic for you?* Strong answer: JVM, same images, settings and tools. ([Relatives of Java](#relatives-of-java-kotlin-scala-groovy-clojure))
5. *Where would you use WebAssembly, and where not?* Strong answer: plugins, browser, functions at the edge, not yet for usual services. ([WebAssembly](#webassembly))

## Cheat sheet

The large table is [above](#the-table). The errors:

| Error | Language | First thought |
| --- | --- | --- |
| `Can't locate X/Y.pm in @INC` | Perl | Module `X::Y` missing |
| `NotCapable: Requires ... access` | Deno | Permission missing |
| `there is no package called 'x'` | R | `renv::restore()` |
| `NoSuchMethodError: scala...` | Scala | Versions of Scala mixed |
| `(UndefinedFunctionError) function X.y/2 is undefined` | Elixir | Module missing in the release. Read it so: module `X`, function `y`, called with 2 arguments |
| `invalid ELF header`, `GLIBC_...` | All with machine code | Built for another system |

## Primary sources

- [Elixir: `mix release`](https://hexdocs.pm/mix/Mix.Tasks.Release.html)
- [Phoenix: deploying with releases](https://hexdocs.pm/phoenix/releases.html)
- [Deno: security and permissions](https://docs.deno.com/runtime/fundamentals/security/)
- [Bun: documentation](https://bun.com/docs)
- [Perl: `cpanfile`](https://metacpan.org/dist/Module-CPANfile/view/lib/cpanfile.pod)
- [WebAssembly on containerd: runwasi](https://github.com/containerd/runwasi)

```next
Three sheets of paper with five answers each hang on the wall. Under them, Lena has written: "Ask the files, not the experts."
Twelve cafés, nine languages, and each new version is still built by hand, on your laptop. Last Tuesday, the laptop was at home, and the harbour café waited for its repair until the evening. "What if you are ill?" asks Mira. It is a very good question.
/programming/deploying/17-pipelines/ | Pipelines
```
