---
title: From code to a running service
description: What every language needs between the source code and the first answer, and how to read an unknown repository in five minutes.
sidebar:
  order: 1
---

*Tested with Docker 29.10 on Linux, Node.js 24, Java 25 and GCC 15.*

```story
Mira has taken over three small cafés. Each came with its own software, and the people who wrote it are gone.
Lena puts a USB stick on your desk. "Three programs. They ran on an old computer in the kitchen until yesterday. The computer is dead. Mira needs them on Monday."
"What language are they in?" you ask. Lena shrugs. "They are in folders. The folders are called box-1, box-2 and box-3."
```

```guess
? You get a folder with source code and no documentation. What do you look for first?
- The file with the most code
+ A file such as `package.json`, `pom.xml` or `Makefile`
- A file with the ending `.exe`
! Nearly every language has one file that says "this is what I need and this is how to build me". Find it, and you know the language, the version and the build command, without reading any code.
```

## The basics first

You do not need to be a programmer to run a program, just as you do not need to be a cook to run a kitchen. But you must know what goes in, what comes out, and what can burn.

Every program in every language goes the same way:

```scene
title From the text to the answer
f file 0,0.6 "Source code" "text by people"
b tool 33,0.6 "Build" "makes something runnable"
a parcel 66,0.6 "Artifact" "the result"
p run 100,0.6 "Process" "the running program"
s gear 100,1.9 "Settings" "port, passwords"
step A person writes **source code**. It is only text. Nothing runs yet. | | hi f
step A **build** turns it into something that can run. For some languages this is a lot of work, for others nearly nothing. | f>b "read" blue | hi b
step The result is called an **artifact**: one file or a folder. This is what you deliver. | b>a "write" green | hi a
step You start the artifact on a server. Now it is a **process**. | a>p "start" green | hi p
step At the start, it reads its **settings**: which port, which database, which password. | s>p "read" orange | hi s,p
```

Compare it with a cake. The recipe is the source code. Baking is the build. The cake in the box is the artifact. The cake on the table, being eaten, is the process. And "with candles, for eight people" are the settings: they do not change the recipe.

Nearly every fault in a deployment sits in one of these five places. If you know which one, you have done half of the work.

```cards
file | Source code | The wrong version was built
tool | Build | A tool or a library is missing
parcel | Artifact | A file was not copied
run | Process | The runtime is missing, or it crashes
gear | Settings | Wrong port, no password
```

:::tip[First visit?]
Read up to [The five questions](#the-five-questions), then do the [lab](#demo-lab) with the three boxes. The rest is easier after that.
:::

## Why this matters

A developer sends a message: "It is ready, please deploy it." The program works on
their laptop. On the server it says `UnsupportedClassVersionError` and stops.

The program is not broken. The laptop had a newer Java than the server. Nobody had
written down which version it needs, and nobody asked. Such a fault costs an
evening if you search in the code, and a minute if you know the five questions
on this page.

## Objectives

After this page you can:

- explain the way from source code to a running process
- recognise the language and the build tool of an unknown repository
- say for each language what must be on the server
- tell build-time settings from run-time settings
- find out why a program does not start, from its first error line

## Prerequisites

- [The shell](/linux/01-shell/) and [processes](/linux/05-processes/)
- [Ports](/networking/18-tcp-and-udp/), at least what a port number is
- Docker on your computer. On Ubuntu: `sudo apt install docker.io docker-buildx docker-compose-v2`, then `sudo usermod -aG docker $USER`, then log out and in again. The second command lets you use `docker` without `sudo`. Members of this group can become root, so do it only on your own machine. `docker-buildx` is the modern builder, and `docker-compose-v2` starts several containers from one file. Both are used in later lessons, and Ubuntu does not install them by itself.

You need no Java, no Node.js and no compiler. All of that runs in containers here.

**Two words about Docker**, if it is new to you. An **image** is a packed folder with a program and everything that it needs. A **container** is a program that was started from an image, with its own files and its own network. You will build images yourself in the [next lesson](/programming/deploying/02-container-images/).

## Mental model

```mermaid
flowchart LR
  S[Source code] --> B{Build}
  L[Lock file:<br/>exact versions] --> B
  T[Build tools:<br/>compiler, npm, Maven] --> B
  B --> A[Artifact]
  A --> P((Process))
  R[Runtime:<br/>JVM, Node.js, PHP] --> P
  C[Settings:<br/>variables, files, secrets] --> P
  P --> O[Port, logs, exit code]
```

The left half happens once, on a build machine. The right half happens at each
start, on the server. **Things from the left half do not belong on the server**:
no compiler, no test tools, no source code if it is not needed.

## In depth

### Words that you will hear each day

| Word | In plain words | Example |
| --- | --- | --- |
| **Source code** | The text that people write | `Stock.java` |
| **Compiler** | A program that translates source code into something else | `javac`, `gcc`, `tsc` |
| **Runtime** | The program that must be there to run yours | `java`, `node`, `php` |
| **Library** or **package** | Code by others that your program uses | A library for PostgreSQL |
| **Dependency** | A library that your program cannot do without | |
| **Transitive dependency** | A library that your library needs. You did not ask for it, but you get it | |
| **Package manager** | Downloads libraries | `npm`, Maven, Composer |
| **Registry** | The shop where the libraries come from | npmjs.com, Maven Central |
| **Manifest** | The list of what the program wants | `package.json` |
| **Lock file** | The list of what it really got, with exact versions | `package-lock.json` |
| **Artifact** | The finished result of the build | A `.jar` file, a folder `dist` |
| **Framework** | A half-finished program that developers fill in | Spring Boot, Next.js, Rails |

**Library or framework?** You call a library. A framework calls you. With a
library you build a house and buy a door. With a framework you move into a house
and choose the wallpaper. For your work the difference matters: a framework
decides how the program starts, where its settings are and which port it opens.
So "it is a Spring Boot application" tells you much more than "it is Java".

**How do you see that it is only a library?** `package.json` has `main` and `files`, but no start command, there is no port, and the pipeline ends with `npm publish`. Nothing is deployed then. The services that use it raise the version and are deployed themselves.

### Manifest and lock file

These two are confused very often, and it costs money.

- The **manifest** is the shopping list: "milk, any kind from version 2".
- The **lock file** is the receipt: "milk, version 2.4.1, this brand, this barcode".

```scene
title Why the same code can give two different programs
m list 0,0.5 "Manifest" "express ^5.0"
l file 0,1.9 "Lock file" "express 5.3.0"
r cloud 50,0.5 "Registry"
a parcel 100,0.5 "Build in May"
b parcel 100,1.9 "Build in June"
step The manifest says: "express, version 5.0 or any newer 5". | | hi m
step In May, the newest is 5.2. The build gets 5.2. | m>r "newest 5?" blue ; r>a "5.2" green | hi a
step In June, the newest is 5.3. The same code, the same command, **another program**. | m>r "newest 5?" blue ; r>b "5.3" red | hi b
step With a lock file, both builds ask for exactly the same version. | l>r "5.3.0, please" green ; r>b "5.3.0" green | hi l,b
```

Two rules follow:

1. The lock file belongs in Git.
2. In a pipeline, use the command that **obeys** the lock file, not the one that may change it.

| Language | Manifest | Lock file | Install and obey the lock file |
| --- | --- | --- | --- |
| Node.js (npm) | `package.json` | `package-lock.json` | `npm ci` |
| Node.js (pnpm) | `package.json` | `pnpm-lock.yaml` | `pnpm install --frozen-lockfile` |
| Node.js (Yarn) | `package.json` | `yarn.lock` | `yarn install --immutable` (Yarn 1: `--frozen-lockfile`) |
| Java (Maven) | `pom.xml` | None. Exact versions stand in `pom.xml` | `mvn package` |
| Java (Gradle) | `build.gradle(.kts)` | `gradle.lockfile`, only if the project switched it on | `gradle build` |
| .NET | `*.csproj` | `packages.lock.json`, only if switched on | `dotnet restore --locked-mode` |
| PHP | `composer.json` | `composer.lock` | `composer install` |
| Ruby | `Gemfile` | `Gemfile.lock` | `bundle install` with `BUNDLE_DEPLOYMENT=1` |
| [Python](/programming/python/) | `pyproject.toml`, `requirements.txt` | `uv.lock`, `poetry.lock` | `uv sync --locked` |
| [Go](/programming/go/) | `go.mod` | `go.sum` holds the checksums | `go build` |
| [Rust](/programming/rust/) | `Cargo.toml` | `Cargo.lock` | `cargo build --locked` |

**How to read version numbers.** Most libraries use three numbers,
`MAJOR.MINOR.PATCH`. This is called **semantic versioning**.

```boxes
title What each number of a version promises
row 5.3.1
seg 5 | major: something old may break | red
seg 3 | minor: something new, old things still work | orange
seg 1 | patch: only repairs | green
```

It is a promise by people, not a law of nature. In `package.json`, `^5.0.0` means
"5.0.0 or newer, but below 6", and `~5.0.0` means "5.0.0 or newer, but below 5.1".

### Three families of languages, and the browser

What must be on the server depends on **when** the translation happens.
[Languages compared](/programming/01-languages/) explains this in detail. Here is
the short form for daily work:

| Family | Languages | You deliver | The server needs |
| --- | --- | --- | --- |
| Machine code | C, C++, Go, Rust | One program file | Usually nothing or the C library |
| Bytecode | Java, Kotlin, C# | `.jar` or `.dll` files | The runtime in the right version |
| Source text | JavaScript, PHP, Ruby, Python | The source code and its libraries | The runtime in the right version |
| For the browser | React, Vue, Angular | A folder with HTML, CSS and JavaScript | Only a web server |

**What does this mean for faults?** The compiler of Go, Rust, Java or C# refuses a misspelled variable at once. Python, Ruby, PHP and plain JavaScript only notice it when this line **runs**, perhaps weeks later, in the only place where nobody looks: the handling of an error. So their pipeline needs a *linter* (it reads the code and searches for typical mistakes) and tests that really run the code.

**And for secrets?** Whoever gets the result can read it: Python and JavaScript directly, Java and .NET with a tool that turns it back into source text, Go and Rust with much more work. So a password never belongs into the program, in any family.

We can look at the difference. In the lab you build the same small web service in
Java and in C. The tool `file` says what a file is:

```text
/lab/box-2/target/stock.jar: Zip archive data, made by v2.0 UNIX, extract using at least v1.0, last modified Dec 24 2026 08:47:46, uncompressed size 0, method=store
/lab/box-3/scale:            ELF 64-bit LSB executable, x86-64, version 1 (SYSV), dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2, for GNU/Linux 3.2.0, not stripped
```

- `Zip archive data`: a `.jar` is a packed folder, in the same format as a `.zip` file. Inside is bytecode. No CPU understands it. It needs `java`.
- `ELF 64-bit LSB executable, x86-64`: machine code for Linux on an Intel or AMD processor. The kernel can start it directly.
- `dynamically linked, interpreter ...`: it still needs the C library at the start, and this helper loads it.

The rest matters less, but nothing in it is a fault:

- In the first line, `made by`, `extract using`, `uncompressed size 0` and `method=store` describe only the **first entry** of the packed folder. That is a folder, and a folder has no size. The jar is not empty.
- `LSB` and `version 1 (SYSV)` name the byte order and the version of the file format. You can ignore them.
- `for GNU/Linux 3.2.0` is the oldest kernel on which the C library of this program works.
- `not stripped`: the names of the functions are still inside. This helps when you search for a fault, and [C and C++](/programming/deploying/15-c-and-cpp/) uses it.

That is why the C program is only a few kilobytes, and needs a computer of the same
type, while the `.jar` runs on every computer that has Java.

### The five questions

For any program in any language, ask these. The answers are your deployment.

1. **What builds it?** Which tool, which version, which command?
2. **What comes out?** Which file or folder is the artifact?
3. **What runs it?** Which runtime, which version, which start command?
4. **What does it need from outside?** Settings, secrets, a database, a writable folder?
5. **How do I know that it works?** Which port, which address, which line in the log?

You can answer 1 to 3 mostly from file names. This table is worth a bookmark:

| You see | It is | Build | Start |
| --- | --- | --- | --- |
| `package.json` | Node.js or a browser frontend | See `scripts` in the file | See `scripts.start` |
| `package.json` with `vite`, `react-scripts` or `@angular/core` | A frontend for the browser | `npm run build` | A web server |
| `next.config.*` | Next.js | `npm run build` | `node server.js` or `next start` |
| `pom.xml`, `mvnw` | Java with Maven | `./mvnw package` | `java -jar target/NAME.jar` |
| `build.gradle`, `gradlew` | Java or Kotlin with Gradle | `./gradlew build` | `java -jar build/libs/NAME.jar` |
| `*.csproj`, `*.sln`, `*.slnx` | .NET | `dotnet publish -c Release` | `dotnet NAME.dll` |
| `web.config`, `packages.config`, `Global.asax` | Often the **old** .NET Framework | Visual Studio, MSBuild | IIS on Windows |
| `composer.json`, `index.php` | PHP | `composer install --no-dev` | PHP-FPM behind nginx |
| `artisan` | PHP with Laravel | the same | the same |
| `Gemfile`, `config.ru` | Ruby | `bundle install` | `bundle exec puma` |
| `bin/rails` | Ruby on Rails | the same, plus assets | `bin/rails server` |
| `Makefile`, `CMakeLists.txt`, `configure` | C or C++ | `make`, `cmake` | The program itself |
| `mix.exs` | Elixir | `mix release` | `bin/NAME start` |
| `go.mod` / `Cargo.toml` / `pyproject.toml` | Go / Rust / Python | See their courses | |
| `Dockerfile` | Any language. **Read it first**, it answers most questions | `docker build` | `ENTRYPOINT` and `CMD` in it |

**Where versions hide.** The right language with the wrong version fails too. Look here:

| Language | The version is in |
| --- | --- |
| Node.js | `engines` in `package.json`, `.nvmrc`, `.node-version` |
| Java | `maven.compiler.release` or `java.version` in `pom.xml`; `toolchain` in `build.gradle` |
| .NET | `<TargetFramework>` in the `.csproj` (`net10.0` is .NET 10), `global.json` for the SDK |
| PHP | `require.php` in `composer.json` |
| Ruby | `.ruby-version`, `ruby` in `Gemfile` |
| Several | `.tool-versions`, `mise.toml`, the first line of the `Dockerfile`, the files in `.github/workflows` |

If two places disagree, trust the pipeline: it is the one that really runs.

### Build-time and run-time settings

A setting can be read at two different moments, and mixing them up is a classic.

```scene
title The same variable, two moments
v gear 0,0.6 "API_URL" "the setting"
b tool 45,1.9 "Build" "once"
s server 60,0.6 "Server" "at each start"
u laptop 100,1.9 "Browser"
step **Run time:** a Java, PHP or Node.js service reads the variable when it starts. Change it, restart, done. | v>s "read at start" green | hi s
step **Build time:** a React app has no process on the server. The value is written **into the files** during the build. | v>b "written in" orange | hi b
step The browser gets these finished files. If you change the variable on the server now, nothing happens. | s>u "old value" red | hi u
```

Ask for each setting: **who reads it, and when?**

- Read at run time: change it and restart the program.
- Written in at build time: you need a new build. More on this in [React and other frontends](/programming/deploying/11-react/).

The goal is always: **build once, and take the same artifact to test and to
production.** Only the settings differ. If you build again for production, you
deliver something that nobody has tested.

**Typical ways to pass settings:**

| Way | Good for | Take care |
| --- | --- | --- |
| Environment variable | Ports, addresses, switches | Child processes get them too, and they show up in error reports |
| File, mounted into the container | Longer configuration, certificates, passwords | The program must be allowed to read it |
| Command-line argument | Rare | Everybody on the machine sees it with `ps` |
| Inside the artifact | Defaults | Never secrets |
| Fetched from a **secret manager** at the start | Passwords and keys in larger companies | One more service that must be up when you start |

**What is a secret manager?** Vault, or the ones of the cloud companies, are like the key cabinet of a hotel. The program shows who it is and gets the key. The cabinet writes down who took which key and when, and it can change the lock each night, or give out keys that work for only one hour. The price: each program needs an identity of its own, and if the cabinet is closed, nobody can start.

**Everything in a variable is text.** This is a trap for switches. `FEATURE=false` is the text "false", and in JavaScript every text that is not empty counts as true. So `if (process.env.FEATURE)` switches the feature **on**. The quick help is to remove the variable. The real repair is a comparison in the code: `process.env.FEATURE === 'true'`.

**Five traps with variables.** They cost hours, because the value looks right:

| Trap | Example | Remedy |
| --- | --- | --- |
| Special signs in a password that stands **in an address** | `postgres://user:p@ss@db/shop`: the program takes `ss@db` as the server | Write the signs in code: `@` is `%40`, `/` is `%2F`, `#` is `%23`, `:` is `%3A`. Or give name and password as separate settings |
| Quotation marks in an `--env-file` | `A="yes"`: Docker passes the marks on, the value has five characters. Compose removes them | No quotation marks in such files |
| A dollar in a Compose file | `PASSWORD: pa$word` loses its end, because Compose looks for a variable `word` | Write `$$`, or better, put the password into a file |
| Set, but empty | `PROXY=` is not the same as no `PROXY`. Many programs take the empty text as the value | Remove the variable completely |
| No unit | `TIMEOUT=5`: five seconds or five milliseconds? An update of the library can change it | Put the unit into the name (`STOCK_TIMEOUT_MS`) or the value (`5s`) |

**Switches that work while the program runs** are called **feature flags**. The program asks a table or a service each time: is the new checkout on? So you can switch off a faulty function in seconds, without a deployment, or open it to a few guests first. The price: old flags that nobody removes, and combinations that nobody has tested.

### What a good service does

Languages differ, but a service that is easy to run always does the same things.
A well-known list of such rules is called **The Twelve-Factor App**. Here are the ones that
you will meet each day, with two that containers added (`0.0.0.0` and the health address):

- It takes its settings from the environment, not from the code.
- It writes its log to **standard output**, not into a file inside the container.
- It checks at the start if all settings are there, and ends at once with a clear message if one is missing. (The message names the setting, never the value of a password.) Then a bad release stops itself: the new copy never becomes ready, and the old ones go on serving.
- It listens on `0.0.0.0`, all addresses, and on a port that you can choose.
- It keeps nothing important on its own disk or in its memory. Then you can start two of them, or throw one away.
- It starts quickly and stops cleanly. [Running well](/programming/deploying/03-running-well/) is about this.
- It has an address that says "I am fine", often `/healthz` or `/health`.

**Why `0.0.0.0`?** `127.0.0.1`, also called `localhost`, means "only from this same
machine". A container is like a machine of its own. A program that listens on
`127.0.0.1` in a container can be reached by nobody outside, although everything
looks healthy in its log. Many development servers do exactly that.

### Reading the first error

Long errors look different in each language, and the important line is not always at the same place:

| Language | Where to look |
| --- | --- |
| Java, C# | The last `Caused by` or the innermost error, then the first line of your own project |
| Python | The **last** line is the error. The calls stand above it, the newest at the bottom. `KeyError: 'DB_URL'` with `os.environ` above it means: this variable is not set |
| Go | The first line. Below `goroutine 1` stands the place |
| JavaScript (Node.js) | The line that begins with `Error:` or `TypeError:`. It is **not** the first one: above it stand a file name, a line of the code and a `^`. Below it, the first file of your own project |
| PHP, Ruby | The first line, and below it the first file of your own project |
| Rust | `panicked at src/main.rs:12:41`: file, line and column. The exit code is 101 |

When a program does not start, the **kind** of the error tells you which of the
five places is broken:

| You see | Place | Meaning |
| --- | --- | --- |
| `command not found`, `executable file not found in $PATH` | Process | The runtime is not there |
| `UnsupportedClassVersionError` | Process | The Java on the server is older than the Java of the build |
| `You must install or update .NET to run this application` | Process | The .NET runtime is missing or has another version |
| `Cannot find module 'express'` | Artifact | The libraries were not installed or not copied |
| `no such file or directory`, but the file is there | Artifact | Wrong C library, see the [next lesson](/programming/deploying/02-container-images/) |
| `exec format error` | Artifact | Built for another type of processor, for example ARM instead of x86-64. If the file is a **script**: its first line is not `#!/bin/sh` or similar, perhaps because there is an empty line above it |
| `EADDRINUSE`, `Address already in use` | Settings | Another program has this port |
| `EACCES`, `Permission denied` on a port | Settings | Ports below 1024 are for root on a normal system |
| `ECONNREFUSED`, `Connection refused` | Settings | The program runs, but its database or other service does not answer at this address |
| `NumberFormatException`, `invalid port` | Settings | A value has the wrong form |

**Folders that are empty after the clone?** If the repository has a file `.gitmodules`, some folders are only pointers to other repositories (*submodules*). The build then says, for example, `does not contain a CMakeLists.txt file`. `git submodule update --init --recursive` fetches them. In GitHub Actions, it is `submodules: recursive` below `with:` of `actions/checkout`, in GitLab the variable `GIT_SUBMODULE_STRATEGY: recursive`. If such a repository is private, the automatic login of the job is usually not enough. It needs a key of its own that may only read.

## Worked example

**Problem:** what is in `box-2`, and how do we start it? We use only the questions.

```bash
ls -A box-2
grep -E 'artifactId|packaging|release|mainClass|finalName' box-2/pom.xml
```

```text
pom.xml
src
  <artifactId>stock</artifactId>
  <packaging>jar</packaging>
    <maven.compiler.release>25</maven.compiler.release>
    <finalName>stock</finalName>
        <artifactId>maven-jar-plugin</artifactId>
              <mainClass>Stock</mainClass>
```

`ls -A` lists the files, also hidden ones. `grep -E` shows only the lines with one of
these words. Now we answer:

1. **What builds it?** There is a `pom.xml`, so Maven. The line `release` says Java 25. There is no `mvnw`, so we must bring Maven ourselves.
2. **What comes out?** `packaging` is `jar`, and `finalName` is `stock`. So: `target/stock.jar`.
3. **What runs it?** Java 25 or newer. The jar knows its `mainClass`, so `java -jar stock.jar` is enough.
4. **What does it need?** We look for places where the code reads the environment:

```bash
grep -rn 'getenv' box-2/src
```

```text
box-2/src/main/java/Stock.java:6:        int port = Integer.parseInt(System.getenv().getOrDefault("PORT", "8080"));
```

`-r` searches in all files below the folder, and `-n` prints the line number. One
setting: `PORT`, with the default 8080.

5. **How do I know that it works?** `curl` on that port should answer.

We did not read the program. We read four lines.

**Where to look for settings in other languages:**

| Language | Search for |
| --- | --- |
| JavaScript | `process.env` |
| Java | `getenv`, `getProperty`, `@Value`, `application.properties`, `application.yml` |
| C# | `Configuration[`, `GetEnvironmentVariable`, `appsettings.json` |
| PHP | `getenv`, `$_ENV`, `env(`, `.env.example` |
| Ruby | `ENV[`, `ENV.fetch` |
| C, C++ | `getenv` |

A file `.env.example` is a gift: it lists the settings with example values. But somebody wrote it by hand, so something may be missing or old. Compare it with the places in the code that read the environment (`grep -rn 'process.env' .` for Node.js), and with the variables of the running service.

## Demo lab

Files are in
[`labs/programming/deploying/01-from-code-to-service`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/01-from-code-to-service).
Get them once for the whole course:

```bash norun
git clone https://github.com/prasaisushant/learn
cd learn/labs/programming/deploying/01-from-code-to-service
./setup.sh
```

`setup.sh` downloads the images. This takes a few minutes the first time.

**1. Look at the boxes.**

```bash
ls box-1 box-2 box-3
```

```text
box-1:
package.json
server.js

box-2:
pom.xml
src

box-3:
Makefile
scale.c
```

Three manifests, three languages: `package.json` is Node.js, `pom.xml` is Java with Maven, and `Makefile` with a `.c` file is C.

**2. Box 1 needs no build.** Its version is in `engines`, and its start command in `scripts`:

```bash
grep -E 'node' box-1/package.json
docker run -d --name stamps -p 8081:8080 -v "$PWD/box-1:/app:ro" -w /app node:24-slim node server.js
sleep 1
curl -s http://localhost:8081/
```

```text
  "engines": { "node": ">=24" },
  "scripts": { "start": "node server.js" }
548153d3b808626a4944f538ffb4a0d47c312a99724880fbd76a699ed9f5f649
stamps: 10 coffees = 1 free
```

The long hexadecimal number is the ID of the new container. Yours is different. The parts of the command:

| Part | Meaning |
| --- | --- |
| `docker run` | Start a container from an image |
| `-d` | In the background (*detached*) |
| `--name stamps` | A name, so that you need not remember the ID |
| `-p 8081:8080` | Port 8081 of your computer leads to port 8080 in the container |
| `-v "$PWD/box-1:/app:ro"` | Show the folder `box-1` in the container as `/app`, read-only (`ro`) |
| `-w /app` | Start in this folder (*working directory*) |
| `node:24-slim` | The image: Node.js 24 on a small Debian |
| `node server.js` | The command to run in it |

`curl -s` asks the service and prints the answer. `-s` hides the progress display.

**3. Box 3 needs a compiler, but only once.** The image `gcc:15` has one:

```bash
docker run --rm -v "$PWD/box-3:/src" -w /src gcc:15 make
ls -l box-3/scale | awk '{print $5, $9}'
```

```text
cc -O2 -Wall -o scale scale.c
16512 box-3/scale
```

`--rm` deletes the container when it has finished. `make` reads the `Makefile` and runs the compiler for us. In its line, `-O2` means "make it fast", `-Wall` means "warn me about mistakes" and `-o scale` is the name of the result. `awk` prints only the size in bytes and the name.

Now start it in an image **without** a compiler:

```bash
docker run -d --name scale -p 8083:8080 -v "$PWD/box-3:/app:ro" debian:13-slim /app/scale
sleep 1
curl -s http://localhost:8083/
```

```text
7d5e02af89b6ed0ea391d3b81abd6bc4433b577ee2b1e62c0a6e6771504a8519
scale: 250.0 g
```

**4. Box 2 needs Maven for the build, and Java to run.**

```bash
docker run --rm -v "$PWD/box-2:/src" -w /src maven:3.9-eclipse-temurin-25 mvn -q package
ls box-2/target
```

```text
classes
generated-sources
maven-archiver
maven-status
stock.jar
```

Only `stock.jar` is delivered. `classes` holds the bytecode before it was packed, and the other three folders are notes that Maven keeps for itself.

`mvn package` compiles the code and packs it. `-q` (*quiet*) prints only errors. The first run takes longer, because Maven downloads its own parts. Now start it with a smaller image, which has Java but no Maven and no compiler:

```bash
docker run -d --name stock -p 8082:8080 -v "$PWD/box-2/target:/app:ro" eclipse-temurin:25-jre java -jar /app/stock.jar
sleep 2
curl -s http://localhost:8082/
```

```text
01f89174f90e04c4033a6b0ca95e8f4ba5586c2109191650fdd08ca6ba0f8456
stock: 42 kg of beans
```

**5. See what kind of files you made.** The tool `file` is in the `gcc` image:

```bash
docker run --rm -v "$PWD:/lab" gcc:15 file /lab/box-2/target/stock.jar /lab/box-3/scale
```

```text
/lab/box-2/target/stock.jar: Zip archive data, made by v2.0 UNIX, extract using at least v1.0, last modified Dec 24 2026 08:47:46, uncompressed size 0, method=store
/lab/box-3/scale:            ELF 64-bit LSB executable, x86-64, version 1 (SYSV), dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2, for GNU/Linux 3.2.0, not stripped
```

**6. Take the runtime away.** What happens if the server has no Java?

```bash
docker run --rm -v "$PWD/box-2/target:/app:ro" debian:13-slim java -jar /app/stock.jar
```

```text
docker: Error response from daemon: failed to create task for container: failed to create shim task: OCI runtime create failed: runc create failed: unable to start container process: error during container init: exec: "java": executable file not found in $PATH

Run 'docker run --help' for more information
```

The artifact is fine. The runtime is missing.

**How to read such a long line: from the end.** One program calls the next one, and each one puts its own words in front of the error that it got:

```boxes
title One error, passed on four times
row who says it
seg Docker | failed to create task | gray
seg shim | failed to create shim task | gray
seg runc | unable to start | gray
seg the reason | "java": not found | red
```

`shim` and `runc` are small helpers of Docker that start the container. They only pass the message on. The last part, behind the last colons, is the reason.

**7. Move the port.** Box 1 reads `PORT`. The left number of `-p` stays free to choose, and the right one must be the port of the program:

```bash
docker rm -f stamps
docker run -d --name stamps -p 8081:3000 -e PORT=3000 -v "$PWD/box-1:/app:ro" -w /app node:24-slim node server.js
sleep 1
docker logs stamps
curl -s http://localhost:8081/
```

```text
stamps
d9d94de76c77967811ab4e06824510befda24ffa82a510952592aa5c05531637
stamps listening on 3000
stamps: 10 coffees = 1 free
```

`docker rm -f` stops and deletes a container. `-e` sets an environment variable in the container. `docker logs` shows what the program printed.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

All three programs run again. Nobody had to understand their code.

## Exercises

**Recall**

1. What is the difference between a manifest and a lock file?
2. Name the five places where a deployment can fail.
3. Why should a service in a container listen on `0.0.0.0`?

**Apply**

4. Start box 3 so that it answers on port 9000 of your computer, and listens on port 5000 inside.
5. A repository has the files `composer.json`, `composer.lock`, `artisan` and `.env.example`. Which language and framework is it? How do you install the libraries for production? Where do you find the list of settings?
6. For each file, say which runtime version is needed: `<TargetFramework>net10.0</TargetFramework>`, `"engines": {"node": ">=24"}`, `<maven.compiler.release>21</maven.compiler.release>`.

**Troubleshoot**

7. `curl: (56) Recv failure: Connection reset by peer` on port 8081. `docker logs` says `stamps listening on 3000`. The container was started with `-p 8081:8080`. What is wrong?
8. A build worked in March. Today, the same commit fails in a library that nobody touched. The pipeline runs `npm install`. What happened, and how do you prevent it?
9. A container ends at once, and the log says `exec format error`. The image was built on a new Mac. What is the reason?

**Design**

10. A team builds one artifact for test and another one for production, with different settings inside. What can go wrong? What do you suggest?
11. You take over 30 services without documentation. Which columns would your list have?
12. Should a compiler be on a production server? Give two reasons.

<details>
<summary>Solutions</summary>

1. The manifest says what the program wants, often with a range of versions. The lock file says exactly which versions were chosen, including the libraries of the libraries.
2. Source code, build, artifact, process, settings.
3. `127.0.0.1` accepts connections only from inside the container. `0.0.0.0` means all addresses, so the forwarded port reaches the program.
4. `docker run -d --name scale2 -p 9000:5000 -e PORT=5000 -v "$PWD/box-3:/app:ro" debian:13-slim /app/scale`. Remove it with `docker rm -f scale2`.
5. PHP with Laravel (`artisan`). `composer install --no-dev`. The settings are in `.env.example`.
6. .NET 10, Node.js 24 or newer, Java 21 or newer.
7. Port 8081 leads to 8080 in the container, but the program listens on 3000. Use `-p 8081:3000`, or remove the setting `PORT=3000`.
8. `npm install` took a newer version of a library that fits the range in `package.json`. Commit the lock file and use `npm ci`.
9. New Macs have ARM processors, and the server has x86-64. Build for the right platform: `docker build --platform linux/amd64 .`
10. The artifact in production was never tested. A setting of the test system can end up in production. Build once, and pass the settings at the start.
11. For example: language and version, build command, start command, port, settings and secrets, database, health address, owner, end of support of the version.
12. It makes the image bigger, and it helps an attacker who wants to build tools there. Also, if you can compile on the server, somebody will, and then nobody knows what runs there.

</details>

## Break-fix scenario

Time limit: 10 minutes. Do step 4 of the lab first, then run `./break.sh`.

**What the user reports:** "The stock list is gone. I restarted it, but
`http://localhost:8082/` does not answer."

There are two faults. The second one appears only after you have repaired the first.

One rule for this task: do not type the command from step 4 again. First write down all settings of the container, then change **only** what is wrong. In real life, the other settings are there for a reason. This shows the image, the variables, the command, the mounted folders and the ports:

```bash norun
docker inspect -f '{{.Config.Image}} {{.Config.Env}} {{.Config.Cmd}} {{.HostConfig.Binds}} {{.HostConfig.PortBindings}}' stock
```

<details>
<summary>Solution</summary>

1. `docker ps -a --filter name=stock` shows `Exited (1)`. `-a` shows stopped containers too. So the process ended by itself. Read its last words with `docker logs stock`.
2. It says `UnsupportedClassVersionError ... compiled by a more recent version of the Java Runtime (class file version 69.0), this version of the Java Runtime only recognizes class file versions up to 65.0`. The jar was built for Java 25 (69), but the container has Java 21 (65). `docker inspect -f '{{.Config.Image}}' stock` confirms it: `eclipse-temurin:21-jre`.
3. Start it with `eclipse-temurin:25-jre`, and keep the setting `PORT` as it was: `docker inspect -f '{{.Config.Env}}' stock` shows `PORT=8O80`. If you copy this value, the next error is `NumberFormatException: For input string: "8O80"`. There is a letter O in the number.
4. The repaired command:

```bash
docker rm -f stock
docker run -d --name stock -p 8082:8080 -e PORT=8080 -v "$PWD/box-2/target:/app:ro" eclipse-temurin:25-jre java -jar /app/stock.jar
```

The numbers of the class files are simple: Java version plus 44. So 69 is Java 25, 65 is Java 21, 61 is Java 17 and 52 is Java 8.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which file tells you that a project is built with Maven?
- `build.gradle`
+ `pom.xml`
- `package.json`
! `build.gradle` is Gradle, and `package.json` is Node.js.

? Type the npm command that installs exactly the versions of the lock file.
= npm ci
! `npm install` may change the lock file.

? What must be on a server to run a `.jar` file?
- Maven
- A Java compiler
+ A Java runtime of the same or a newer version
! Maven and the compiler are only needed for the build.

? A version changes from 4.7.2 to 5.0.0. What does this tell you?
+ Something that worked before may break
- Only faults were repaired
- Nothing, the numbers are random
! The first number is the major version. Read the release notes before the update.

? In `docker run -p 8081:3000`, on which port must the program in the container listen?
= 3000
! The left number is on your computer, the right one in the container.

? A React app shows the old API address, although you changed the variable on the server and restarted nginx. Why?
- nginx needs a reload, not a restart
+ The address was written into the files during the build
- The variable has the wrong name
! A frontend for the browser has no process on the server that could read a variable.

? The error is `Cannot find module 'express'`. Which place is broken?
- The settings
+ The artifact: the libraries are not there
- The source code
! The program and its runtime started, but a library was not installed or not copied.

? A jar was built for Java 25, and the server has Java 21. What happens?
- It runs a little slower
+ It stops with `UnsupportedClassVersionError`
- It updates Java
! The other direction works: newer Java can run older jars.

? Type the address on which a service in a container should listen, so that others can reach it.
= 0.0.0.0
= ::
! `127.0.0.1` would accept connections only from inside the container.

? Why should test and production use the same artifact?
- It saves disk space
+ Otherwise you deliver something that was never tested
- Two builds are forbidden
! Build once, deploy many times. Only the settings differ.
```

## Common mistakes

- **Reading the code before the manifest.** The file names answer most questions.
- **Running the install command that may change versions** in a pipeline.
- **Building on the server.** The result depends on what is installed there that day.
- **Trusting "it listens" in the log.** Ask the service with `curl`, from outside the container.
- **Installing "the newest" runtime.** Take the version that the project names, as long as it is still supported.

## In production

- **Containers:** the runtime and the artifact travel together in one image, so "wrong Java on the server" can no longer happen. The [next lesson](/programming/deploying/02-container-images/) builds such images.
- **Without containers:** the same five questions lead to a [systemd service](/linux/07-systemd/) with `ExecStart=`, `User=` and `EnvironmentFile=`.
- **Cloud platforms:** services such as Heroku, Cloud Run or Azure App Service can recognise the language from the same files as you. If they guess wrong, the table on this page shows why.

## Oral questions

1. *What happens between a commit and a running service?* Strong answer: build with fixed versions, artifact, test, the same artifact to production with other settings, a check of its health. ([The basics first](#the-basics-first))
2. *You get an unknown repository. How do you start?* Strong answer: Dockerfile and pipeline first, then manifest, version files, start script, settings, and a check with `curl`. ([The five questions](#the-five-questions))
3. *Why a lock file?* Strong answer: the same code gives the same program, also for transitive dependencies, and the install command must obey it. ([Manifest and lock file](#manifest-and-lock-file))
4. *What is the difference between build-time and run-time settings?* Strong answer: who reads it and when, with a frontend as the example. ([Build-time and run-time settings](#build-time-and-run-time-settings))
5. *It works on my machine. What do you ask?* Strong answer: version of the runtime, files that are only there, settings, processor type, address and port. ([Reading the first error](#reading-the-first-error))

## Cheat sheet

| Question | Look at |
| --- | --- |
| Which language? | The manifest: `package.json`, `pom.xml`, `*.csproj`, `composer.json`, `Gemfile`, `Makefile` |
| Which version? | `engines`, `release`, `TargetFramework`, `.ruby-version`, `Dockerfile` |
| How is it built? | `scripts`, `.github/workflows`, `Dockerfile`, README |
| Which settings? | `.env.example`, a search for `getenv`, `process.env`, `ENV[` |
| Does it run? | `docker ps -a`, `docker logs NAME`, `curl` |
| With which image and variables was it started? | `docker inspect NAME` |

## Primary sources

- [The Twelve-Factor App](https://12factor.net/)
- [Semantic Versioning](https://semver.org/)
- [`npm ci`](https://docs.npmjs.com/cli/commands/npm-ci/)
- [Maven: introduction to the build lifecycle](https://maven.apache.org/guides/introduction/introduction-to-the-lifecycle.html)
- [`docker run`](https://docs.docker.com/reference/cli/docker/container/run/)

```next
Three boxes, three languages, and all of them answer. You can take any folder and say what it needs.
But look at the three images that you used. One of them has more than two gigabytes, for a program of 16 kilobytes. What is in there, and does your café really need it?
/programming/deploying/02-container-images/ | Container images for every language
```
