---
title: Container images for every language
description: How image layers, multi-stage builds, base images and the C library work, and one pattern that fits Java, .NET, Node.js, PHP and Ruby.
sidebar:
  order: 2
---

*Tested with Docker 29.10 on Linux, Node.js 24 and GCC 15.*

```story
The three programs run. You show Lena how to start them on the new server.
"That one takes nine minutes to copy," she says. "For a **menu**?"
You look at the image. 1.68 GB. In it: a C compiler, Python, Git, the documentation of all of them, and somewhere at the bottom, a menu with coffee, tea and cake.
```

```guess
? A tiny Node.js program, with its libraries, is about 5 MB. How big is the image, if you write the shortest Dockerfile that works?
- About 50 MB
- About 300 MB
+ More than 1.5 GB
! The usual base image `node:24` contains compilers and tools for every case. Two changes on this page bring the same program down to 337 MB, and the part that you must copy after a change down to a few kilobytes.
```

## The basics first

An **image** is a packed folder with everything that a program needs: the files of a small Linux system, the runtime, the libraries and your program. A **Dockerfile** is the packing list. Each line does one thing, and Docker follows it from top to bottom.

Compare it with a lunch box for one guest. The simple way is to put the whole kitchen into the box, with oven and pans. The guest gets the soup, and nobody can carry the box. The good way is: cook in the kitchen, and pack only the soup and a spoon.

```scene
title Two stages: cook in the kitchen, deliver only the meal
s file 0,0.5 "Source code"
k tool 45,0.5 "Stage 1" "big: build tools"
x bad 45,2 "Thrown away" "compiler, caches"
i parcel 100,0.5 "Final image" "small: runtime"
r cloud 100,2 "Registry"
step The first stage starts from a big image with all tools. | s>k "COPY" blue | hi k
step It builds the program or downloads the libraries. | | hi k
step The second stage starts again from a **small** image. Only the result is copied over. | k>i "COPY --from" green | hi i
step Everything else stays behind. It never reaches your server. | k>x "stays" red | hi x
step Only the small image goes to the registry and from there to the servers. | i>r "push" green | hi r
```

This is called a **multi-stage build**. It works for every language, and the pattern is always the same:

1. Take an image with the build tools. Build.
2. Take a small image with only the runtime. Copy the result.
3. Say who runs it, and with which command.

:::tip[First visit?]
Read [One Dockerfile, line by line](#one-dockerfile-line-by-line) and do steps 1 to 4 of the [lab](#demo-lab). Come back for the part about the C library when you see your first `no such file or directory`.
:::

## Why this matters

On a Friday, a team must repair a fault in production. The repair is one line. The
pipeline needs 14 minutes, because it downloads all libraries again, and the
servers need another six to pull 1.6 GB. The café stands still for 20 minutes, for
one line.

A Dockerfile in the right order would have done it in one. Nobody had looked at it,
because "it works".

## Objectives

After this page you can:

- write a multi-stage Dockerfile for a program in any language
- explain layers and put the lines in an order that makes builds fast
- choose a base image, and explain glibc and musl
- keep secrets, source code and tools out of an image
- run a container as a normal user
- find the reason when an image builds but does not start

## Prerequisites

- [From code to a running service](/programming/deploying/01-from-code-to-service/)
- [Users and permissions](/linux/03-permissions/)

## Mental model

An image is a stack of **layers**. Each line that changes files adds one. A layer is
stored once and never changed again.

```mermaid
flowchart BT
  A["FROM node:24-slim<br/>the system and Node.js<br/>changes once a month"] --> B["node_modules<br/>4.6 MB<br/>changes once a week"]
  B --> C["server.js<br/>16 kB<br/>changes ten times a day"]
  C --> D(["Container: a thin layer to write in,<br/>gone when the container is deleted"])
```

**What changes rarely belongs at the bottom. What changes often belongs at the top.**
If a layer changes, Docker must build all layers above it again.

## In depth

### One Dockerfile, line by line

This is the good version for a Node.js service. You will meet its shape in every
language.

```dockerfile
FROM node:24-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

FROM node:24-slim
ENV NODE_ENV=production
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY package.json server.js ./
USER node
EXPOSE 8080
CMD ["node", "server.js"]
```

| Line | What it does |
| --- | --- |
| `FROM node:24-slim AS deps` | Starts a stage from a finished image and calls it `deps` |
| `WORKDIR /app` | Creates the folder and goes into it. All later lines work there |
| `COPY package.json package-lock.json ./` | Copies **only** the lists of libraries. The reason comes below |
| `RUN npm ci --omit=dev` | Runs a command **during the build**. `--omit=dev` leaves out what only developers need |
| Second `FROM` | A new, clean image begins. Only this last stage becomes the result |
| `ENV NODE_ENV=production` | A variable that is always set in the container |
| `COPY --from=deps ...` | Takes files from the first stage instead of from your folder |
| `COPY package.json server.js ./` | The program itself. It changes most often, so it comes late |
| `USER node` | From here on, the program is not root. The Node.js images bring this user with them |
| `EXPOSE 8080` | Only a note for people and tools. It opens nothing. `-p` does that |
| `CMD ["node", "server.js"]` | What a new container starts |

### The build cache: why the order matters

Before each line, Docker asks: "Have I done exactly this before, with exactly these
files?" If yes, it takes the finished layer from its **cache**. If not, it does the
work, **and also for all lines after it**.

```scene
title You change one line in server.js
a parcel 0,0.5 "FROM" "base image"
b list 33,0.5 "COPY list" "package.json"
c tool 66,0.5 "npm ci" "slow"
d file 100,0.5 "COPY code" "server.js"
step The base image is the same. Cache. | | hi a
step The list of libraries is the same. Cache. | a>b "" green | hi b
step So the slow line does not run either. Cache. | b>c "" green | hi c
step Only the last line is new. Done in a moment. | c>d "new" orange | hi d
```

If you write `COPY . .` first and install after it, then every change of any file,
even of a comment, downloads all libraries again. In our lab, the difference was
2.8 seconds against 0.4 seconds. In a Java project with 200 libraries, it is
several minutes.

The same trick for other languages. Copy these files first, then install, then copy
the rest:

| Language | Copy first | Then run |
| --- | --- | --- |
| Node.js | `package.json package-lock.json` | `npm ci` |
| Java (Maven) | `pom.xml` | `mvn dependency:go-offline` |
| Java (Gradle) | `build.gradle* settings.gradle*` | `gradle dependencies` |
| .NET | `*.csproj` | `dotnet restore` |
| PHP | `composer.json composer.lock` | `composer install --no-scripts --no-autoloader` |
| Ruby | `Gemfile Gemfile.lock` | `bundle install` |
| Go | `go.mod go.sum` | `go mod download` |
| Python, Rust | `requirements.txt`, `Cargo.toml Cargo.lock` | See their courses |

**In a pipeline the cache is often empty**, because each run gets a new machine.
Then you must store it somewhere, for example with `--cache-to` and `--cache-from`
in a registry. [Pipelines](/programming/deploying/17-pipelines/) shows it.

**A cache for downloads.** Even when the list has changed, most libraries are the
same as before. A **cache mount** keeps the download folder of the package manager
between builds, but outside the image:

```dockerfile
RUN --mount=type=cache,target=/root/.npm npm ci --omit=dev
```

`target` is the folder of the tool: `/root/.npm` for npm, `/root/.m2` for Maven,
`/root/.nuget/packages` for .NET.

### What must stay out

`COPY . .` copies everything, also your `.git` folder, your local `node_modules` and
the file with your passwords. A file `.dockerignore` in the folder that you give to `docker build` (the `.` at the end) lists
what Docker must not even look at:

```text title=".dockerignore"
node_modules
.git
.env*
Dockerfile*
.dockerignore
*.md
```

Add the output folders of your language: `target`, `build`, `bin`, `obj`, `vendor`, `dist`.

**Deleting does not help.** Layers never change. If one line copies a password and
the next one deletes it, the password is still in the lower layer, and everybody who
has the image can read it. The lab shows this.

For a secret that the build really needs, such as a token for a private registry,
use a **secret mount**. The file is there during this one line and never becomes part
of a layer. In this example it is `.npmrc`, the settings file of npm. It holds the address of the private registry and the token for it:

```dockerfile
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc npm ci
```

```bash norun
docker build --secret id=npmrc,src=$HOME/.npmrc -t shop .
```

`id` is the name that connects both sides. `src` is the file on your computer, and
`target` is where the build finds it. Do **not** use `ARG TOKEN` for this: build
arguments can be read with `docker history`.

### Which base image?

The name after `FROM` has the form `name:tag`. The **tag** says version and variant.

| Variant | What is in it | Good for |
| --- | --- | --- |
| `node:24` | Debian with compilers and many tools | The build stage |
| `node:24-slim` | A small Debian | Running. The safe first choice |
| `node:24-alpine` | Alpine Linux, very small, with another C library | Running, if you know the next section |
| Distroless, for example `gcr.io/distroless/java25-debian13` | Only the runtime. No shell, no package manager | Running, with less for an attacker to use |
| `scratch` | Nothing at all | Static programs in C, Go or Rust |

**The word for the Debian release.** `python:3.13-slim` moves to the next Debian one day. Then package names with a number change, for example `libicu72` to `libicu76`, and the build ends with `Unable to locate package`. So write the release into the tag: `python:3.13-slim-trixie`. `bookworm` is Debian 12, `trixie` is Debian 13. `cat /etc/os-release` in the image tells you.

**Distroless comes in sizes.** `static` has no C library, `base` has glibc and OpenSSL, `cc` also has the library of C++. A C++ program that is not static needs `gcr.io/distroless/cc-debian13`.

**Slim images have no fonts.** A program that makes PDF files or pictures draws empty boxes then, and **reports no error**. Install `fonts-dejavu-core`, and look at a real PDF in the test, not only at the status 200.

**`scratch` is emptier than you think.** There are no CA certificates (so each HTTPS call fails), no list of time zones, no `/tmp` and no users. `gcr.io/distroless/static` is nearly as small and has all four. It is the better choice for most static programs.

We measured the Node.js images on our machine:

```bars
title The same Node.js 24, three base images
node:24 | 100 | 1630 MB | red
node:24-slim | 20 | 331 MB | green
node:24-alpine | 15 | 245 MB | green
```

These are the sizes on the disk. The download is compressed and about a quarter of it.

**Is small always better?** Small means faster to pull and fewer packages in which
somebody can find a hole. But several containers on one server share the same base
layer. If all your services use the same base image, it is there only once. So **one
common base image for all teams** often helps more than the last 80 MB.

**Pin the version.** `node:latest` is something else next month. `node:24-slim` still
moves, but only inside version 24. A **digest** never moves:

```dockerfile
FROM node:24-slim@sha256:...
```

With a digest, the build is exactly repeatable, but it gets no security updates by
itself. So people who use digests also use a tool such as Renovate or Dependabot,
which suggests the new one.

### glibc and musl: the missing file that is there

Nearly every program calls the **C library** for simple things: open a file, find a
name in DNS, start a thread. There are two common ones on Linux:

```cards
box | glibc | Debian, Ubuntu, Red Hat. The one that most ready-made programs expect
parcel | musl | Alpine. Small and simple, but not the same
```

A program that was built for one looks for a helper of that library, the **loader**.
On the other system this file does not exist. The kernel then says "no such file or
directory", and everybody searches for the wrong file.

You will meet it in these forms:

- `exec /app/scale: no such file or directory`, although `ls` shows the file.
- `Error loading shared library ld-linux-x86-64.so.2` on Alpine.
- `invalid ELF header` or `Cannot find module '...linux-x64-gnu'` in Node.js, when `node_modules` was built on another system.

There are three ways out:

1. Build and run on the same family. This is the simplest.
2. Build a **static** program, which carries its library inside. Good for C, Go and Rust.
3. On Alpine, take the version that was made for Alpine:
   - **Node.js:** run `npm ci` **in** the Alpine image. npm then loads the musl version of libraries with C code.
   - **Java and .NET:** the `.jar` or `.dll` stays the same. Only the runtime must fit, so take the Alpine variant of the image (`eclipse-temurin:25-jre-alpine`, `aspnet:10.0-alpine`). The exception is a library with C code inside, for example for pictures or compression. It must contain a musl version, or it fails at the first call.

**More surprises with the C library and the base image:**

- **Python** packages with C code come ready-made as **wheels**, mostly for glibc. If there is none for musl, `pip` compiles the package itself. This needs `gcc` and many minutes. For such projects, `python:slim` is faster to build and often even smaller.
- **pip knows only Python.** A package can need a library of the system, for example `libgomp.so.1`. `pip check` says nothing about it, and the program ends at the first `import`. Install the library in the last stage (`apt-get install libgomp1`).
- **Databases and the alphabet.** The C library decides in which order letters come. If the image of PostgreSQL changes from Debian to Alpine, or to another Debian, the finished indexes for text no longer fit. Some rows are not found any more, and doubles appear in unique columns. Between two Debians, the log says `collation version mismatch`. On Alpine, it says `has no actual collation version, but a version was recorded`. So keep the release in the tag. After a change between two Debians: make a backup, remove doubles, `REINDEX DATABASE shop`, then `ALTER DATABASE shop REFRESH COLLATION VERSION`. On Alpine, this last command fails. There, the clean way is to write the database into a file (`pg_dump`) and load it into a new one.
- **Memory with many threads:** musl gives out memory more slowly when many threads ask at the same moment. The same service can then answer fewer requests per second. If you suspect it, run the same load test on both bases.

**Rule: never copy `node_modules`, `vendor` or a compiled program from your laptop
into an image.** Build it in the image, or in a stage with the same base. This also counts for a virtual environment of Python: it holds the version of Python and absolute paths, so the build stage needs the same image and the same folder as the last stage.

Also a matter of family is the **processor**. New Macs and AWS Graviton are `arm64`,
most servers are `amd64`. The error is `exec format error`. Build for the right one,
or for both:

```bash norun
docker buildx build --platform linux/amd64,linux/arm64 -t registry.example.com/menu:1.0 --push .
```

`buildx` is the modern builder of Docker. `--platform` lists the targets, and `--push` sends the result to the registry at once,
because a normal local image can hold only one of them on some systems.

**How can an Intel machine run the `RUN` lines of an ARM image?** Normally, it cannot. The build stops with
`exec format error`. It needs an **emulator**, QEMU: a program that reads the foreign
instructions and carries them out one by one, like an interpreter at a meeting. This command installs it. The kernel forgets it when the machine restarts, so repeat it then, or install the package `qemu-user-static`:

```bash norun
docker run --privileged --rm tonistiigi/binfmt --install arm64
```

`--privileged` gives this container the rights to change the kernel of your machine, and `--install arm64` tells the kernel: "for programs of this type, call the emulator". Docker Desktop on Mac and Windows has it already.

Emulation is slow, often several times slower. For large builds, there are two better ways:

- Build each type on a machine of that type. Many pipelines offer ARM runners.
- Let the compiler do it (**cross compiling**). Go, .NET and Rust can write programs for a foreign processor. A jar or plain JavaScript does not care about the processor at all.

For cross compiling, the build stage runs on **your** processor, and only the last stage has the foreign one:

```dockerfile
FROM --platform=$BUILDPLATFORM golang:1.26 AS build
ARG TARGETOS TARGETARCH
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH go build -o /server .

FROM gcr.io/distroless/static
COPY --from=build /server /server
CMD ["/server"]
```

Docker fills in the three variables: `BUILDPLATFORM` is your machine, and `TARGETOS` and `TARGETARCH` are the target, for example `linux` and `arm64`. If you forget `GOARCH`, the build is green, and the ARM image holds an Intel program. In .NET, the same is `dotnet restore -a $TARGETARCH` and `dotnet publish -a $TARGETARCH`.

**One name, two images.** After such a build, the tag points to a small list, the **index** (also *manifest list*), with one image for each processor. Whoever pulls gets the fitting one. If there is none, the message is `no matching manifest for linux/arm64`.

`docker buildx imagetools inspect` may also show a line with `unknown/unknown`. It is no strange processor. It is a note about how the image was built.

In a cluster with both kinds of servers, an image for only one of them must be bound to the right nodes: `nodeSelector: {kubernetes.io/arch: amd64}`. This is first aid until there is an image for both.

### Who runs the program?

Without a `USER` line, the program is **root** in the container. That is root behind a
wall, but if somebody finds a hole in the wall, they are root outside too. Kubernetes
clusters often refuse such images.

| Image | Ready-made normal user |
| --- | --- |
| `node` | `node` (ID 1000) |
| `mcr.microsoft.com/dotnet/aspnet` | `app` (ID 1654), use `USER $APP_UID` |
| Distroless | Tag `nonroot` (ID 65532) |
| `php:fpm` | The workers run as `www-data` |
| `eclipse-temurin`, `ruby`, `debian` | None. Create one: `RUN useradd --uid 10001 --no-create-home app` |

Kubernetes compares **numbers**, so `USER 10001` is better than a name if your cluster
checks `runAsNonRoot`.

A normal user cannot write everywhere. If the program must write, give it one folder:
`COPY --chown=node:node` for files, or a **volume**, a folder from outside, for data.
Never repair this with `chmod 777`.

**`EACCES: permission denied, mkdir '/.npm'`.** Some clusters start each image with a random user number. This number has no entry in `/etc/passwd`, so its home is `/`, where it may not write. Set `ENV HOME=/tmp`, and start the program directly instead of with `npm start`.

### ENTRYPOINT, CMD and the two ways to write them

Both say what a container starts. `ENTRYPOINT` is the fixed part, and `CMD` is the
part that you can replace at the end of `docker run`. If there is only `CMD`, it is the
whole command.

In Kubernetes, the names are different, and this confuses many people: `command` replaces `ENTRYPOINT` (and then the `CMD` of the image is ignored too), and `args` replaces `CMD`.

More important is the **form**:

| Form | What really runs | Result |
| --- | --- | --- |
| `CMD ["node", "server.js"]` | `node server.js` as process 1 | Gets the stop signal. **Use this** |
| `CMD node server.js` | `/bin/sh -c "node server.js"` | The shell may be process 1, and the signal can get lost |
| `CMD ["node server.js"]` | One single word with a space in it | `executable file not found`. In the `node` images: `Cannot find module '/app/node server.js'` |

Why do the `node` images answer differently? They bring an `ENTRYPOINT`, a small start script. If the first word is no known command, it puts `node` in front of it. So `docker run node:24-slim app.js` works, and a wrong `CMD` becomes a wrong file name.

The first form is a list: each word in its own quotes. Variables such as `$PORT` do
not work in it, because no shell is there to fill them in. If you need a start script, let its
last line be `exec node server.js`. `exec` replaces the shell with your program.
[Running well](/programming/deploying/03-running-well/) shows why this matters.

### Behind a company proxy

In many companies, a proxy opens all HTTPS connections and signs them with its own
certificate. On the laptop this certificate is installed. In the build container it is
not, and each package manager complains in its own words:

| Message | Tool |
| --- | --- |
| `SELF_SIGNED_CERT_IN_CHAIN`, `unable to get local issuer certificate` | Node.js, npm |
| `PKIX path building failed` | Java, Maven, Gradle |
| `The SSL connection could not be established` | .NET, NuGet |
| `curl error 60` | Composer, PHP |

Don't switch the check off. Give each tool the certificate of the company:

| Tool | How |
| --- | --- |
| Debian, Ubuntu, for most tools | Copy it to `/usr/local/share/ca-certificates/company.crt`, run `update-ca-certificates` |
| Node.js | `NODE_EXTRA_CA_CERTS=/path/company.crt` |
| Java | `keytool -importcert -noprompt -alias company -file company.crt -cacerts -storepass changeit` |

Java is the one that surprises people: it has its own list of certificates and does
not look at the one of the system. `keytool` is the tool for it, `-cacerts` means the
list of this Java, and `changeit` really is its normal password.

**The cluster cannot pull: `x509: certificate signed by unknown authority`.** The certificate in your image does not help here, because the image is not there yet. The **server** pulls it, so each server of the cluster must know the company (in its own system list or in the settings of containerd).

**The company gets a new certificate of its own?** Change it in three steps, or connections break. First give everybody the new one **beside** the old one. Then let the services get new certificates from it. Remove the old one last, when nothing uses it any more.

Java has two words for two files that look alike:

```cards
shield | Trust store | "Whom do I believe?" The CA certificates. By default `$JAVA_HOME/lib/security/cacerts`
key | Key store | "Who am I?" The own key and certificate of this service, for HTTPS or a login with a certificate
```

- `-Djavax.net.ssl.trustStore=/path/company.jks` names another trust store. Take care: it **replaces** the normal list. If only your company is in it, all public addresses fail.
- `-Djavax.net.debug=ssl:handshake` prints each step of the HTTPS connection. You see which certificate came and why Java did not like it.
- **Two keys in one key store?** After a renewal, the service may still show the old one. Name the right one with `server.ssl.key-alias` (Spring Boot), or remove the old one: `keytool -delete -alias old -keystore company.p12`. Restart, and look from outside with `openssl s_client -connect host:443`.
- **`Received fatal alert: protocol_version` after an update of the image:** the new Java has switched off an old version of TLS, and your partner speaks only this one. The right repair is at the partner. Until then, make an exception for **this one service**, with an end date. Copy the whole entry `jdk.tls.disabledAlgorithms=...` from `$JAVA_HOME/conf/security/java.security` into a file of your own. **It runs over several lines,** and each one except the last ends with `\`. If you miss one, weak methods are allowed again. Then delete only the one name that you need, for example `TLSv1.1`. Give the file with `-Djava.security.properties=/config/old-tls.properties`. Never keep the old Java for all.
- **`No appropriate protocol`** is similar, but here your **own** side is set to the old version, by a setting or an old driver. Update the driver, or remove the setting.

**The address of the proxy only for the build:**

```bash norun
docker build --build-arg HTTP_PROXY=http://proxy.example.com:3128 --build-arg HTTPS_PROXY=http://proxy.example.com:3128 --build-arg NO_PROXY=.example.com -t shop .
```

Docker knows these three names, and they do not stay in the image. `ENV HTTP_PROXY=...` in the Dockerfile **does** stay. Then the finished service sends its internal calls to the proxy too, and nobody understands why.

Two traps: a password in this address needs its special signs in code, `Winter#26` becomes `http://user:Winter%2326@proxy:3128`. Otherwise the proxy answers 407. And there is **no common rule** for `NO_PROXY`. Some programs understand `10.0.0.0/8`, others only names. In a cluster, set `localhost,127.0.0.1,.svc,.cluster.local`, the domain of your company, and the address of Kubernetes itself (it is in the variable `KUBERNETES_SERVICE_HOST` in each pod). A short name such as `stock` does not end in `.svc`, so it goes to the proxy. Call `stock.shop.svc.cluster.local`, or add the short name to the list.

### Images without a Dockerfile

- **Jib** (Java) and **`dotnet publish /t:PublishContainer`** (.NET) build an image directly from the build tool, with good layers, and even without Docker.
- **Cloud Native Buildpacks** (`pack build`, and `spring-boot:build-image` in Spring) recognise the language and choose everything themselves.

They save work if you have many similar services. If something is special, a Dockerfile
is easier to understand and to repair.

### Look into an image

| Question | Command |
| --- | --- |
| Which layers, how big? | `docker history IMAGE` |
| Which user, command and variables? | `docker inspect IMAGE` |
| Which files? | `docker run --rm IMAGE ls -lA /app` |
| Look around inside | `docker run --rm -it --entrypoint sh IMAGE` |
| No shell in the image? | `docker export $(docker create IMAGE) \| tar -t` lists all files |
| Known security holes? | A scanner such as `trivy image IMAGE` |

`-it` connects your keyboard and screen. `--entrypoint` replaces the fixed start command.

## Worked example

**Problem:** this image is 1.68 GB, takes long to build, and runs as root. Improve it.

```dockerfile title="Dockerfile.simple"
FROM node:24
WORKDIR /app
COPY . .
RUN npm install
CMD npm start
```

We go line by line and ask "what is wrong with it?":

1. `FROM node:24`: the big variant, with compilers. The program needs none. Take `-slim`.
2. `COPY . .` before the install: every change breaks the cache. Copy the lists first. And without a `.dockerignore`, it copies `.env` files too.
3. `RUN npm install`: may change versions, and installs the tools of the developers. Take `npm ci --omit=dev`.
4. `CMD npm start`: starts a shell, which starts npm, which starts Node.js. Take the list form with `node` directly.
5. What is **missing**: a `USER` line.

The result is the Dockerfile from the beginning of [In depth](#one-dockerfile-line-by-line). The lab measures both.

## Demo lab

Files are in
[`labs/programming/deploying/02-container-images`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/02-container-images).
In your copy of the repository:

```bash norun
cd ~/learn/labs/programming/deploying/02-container-images
./setup.sh
```

**1. Build both versions and compare.** `-f` names the Dockerfile, `-t` gives the image a name, `-q` prints only the ID, and the last word is the folder with the files.

```bash
docker build -q -f menu/Dockerfile.simple -t menu:simple menu
docker build -q -t menu:good menu
docker images menu
```

```text
sha256:1f1962ce2126ec1a10be5a90caaff18ee609f19cea93ba73dfcb10cd28d2ea8a
sha256:9c2eec45defc1a409db69272143938e640d7fcd439ac20c9e656dab16e446030
IMAGE         ID             DISK USAGE   CONTENT SIZE   EXTRA
menu:good     9c2eec45defc        337MB         82.2MB        
menu:simple   1f1962ce2126       1.68GB          421MB
```

`DISK USAGE` is the unpacked size, and `CONTENT SIZE` is what travels through the network. In `EXTRA` stands a `U` (*in use*) as soon as a container uses the image. Here, there is none yet.

**2. Who is running, and what is inside?** `id -un` prints the name of the user, and `du -sh` the size of a folder.

```bash
docker run --rm menu:simple sh -c 'id -un; ls; du -sh node_modules'
echo ---
docker run --rm menu:good sh -c 'id -un; ls; du -sh node_modules'
```

```text
root
node_modules
package-lock.json
package.json
server.js
28M	node_modules
---
node
node_modules
package.json
server.js
4.4M	node_modules
```

The simple image runs as root and has 28 MB of libraries, among them a complete TypeScript compiler that the program never uses.

**3. Start the good one.**

```bash
docker run -d --name menu -p 8084:8080 menu:good
sleep 1
curl -s http://localhost:8084/
```

```text
203eb9a99eec299de324411d0de5cbb76962ccab77d04f90978996a513b5408a
{"coffee":3.5,"tea":3,"cake":4.2}
```

**4. Look at the layers.** Only the newest seven lines:

```bash
docker history menu:good --format '{{.Size}}  {{.CreatedBy}}' | head -7
```

```text
0B  CMD ["node" "server.js"]
0B  EXPOSE 8080/tcp
0B  USER node
16.4kB  COPY package.json server.js ./ # buildkit
4.58MB  COPY /app/node_modules ./node_modules # buil…
8.19kB  WORKDIR /app
0B  ENV NODE_ENV=production
```

Read it from the bottom to the top. The lines with `0B` change only a setting and no file. `# buildkit` is the name of the builder that made the layer. Our two files are only about 1 kB, but the layer has 16.4 kB: each file and each folder takes whole blocks of 4 kB on the disk. This is also why the empty folder of `WORKDIR` is not 0.

After a change in `server.js`, only one layer of 16 kB must be sent to the servers. Everything else is already there.

**5. Measure the cache.** We add a comment to the program and build both again. `time` shows how long a command takes, and `TIMEFORMAT` makes it print only the seconds.

```bash
TIMEFORMAT='%R seconds'
echo '// new' >> menu/server.js
time docker build -q -f menu/Dockerfile.simple -t menu:simple menu > /dev/null
time docker build -q -t menu:good menu > /dev/null
sed -i '$d' menu/server.js
```

```text
2.760 seconds
0.364 seconds
```

The last line removes the comment again (`$d` means "delete the last line"). The simple version downloaded everything a second time.

**6. The wrong C library.** `scale/Dockerfile.wrong` builds the C program on Debian and copies it to Alpine:

```bash
docker build -q -t scale:wrong -f scale/Dockerfile.wrong scale
docker run --rm scale:wrong
docker run --rm scale:wrong ls -l /scale
```

```text
sha256:63d220eb3965faa89224938a28d8e5ff2d929c56386c946b4c90a7cd20865749
exec /scale: no such file or directory
-rwxr-xr-x    1 root     root         16512 Dec 24 08:54 /scale
```

"No such file", but `ls` shows it. The kernel means the **loader**. The other Dockerfile builds a static program and needs no system at all:

```bash
docker build -q -t scale:static scale
docker run -d --name scale -p 8083:8080 scale:static
sleep 1
curl -s http://localhost:8083/
docker images scale:static --format '{{.Size}}'
```

```text
sha256:1cea137cab2456e7142b0371072b129c3b7d3766a040ac7f7083aea735ff56e6
7d6c1a80fcc56328f19bee33fae95290e413c5a581b2291db2d414be050d4625
scale: 250.0 g
1.42MB
```

**7. A deleted secret is not gone.** We build an image that copies a password file and deletes it one line later:

```bash
mkdir -p secret && echo 'token=lab-only-12345' > secret/token.txt
cat > secret/Dockerfile <<'EOT'
FROM alpine:3.23
COPY token.txt /token.txt
RUN rm /token.txt
EOT
docker build -q -t menu:secret secret
docker run --rm menu:secret ls /token.txt
```

```text
sha256:aa91116a42d6992bcf4a18bdc997d42acd6fbca31ecf9e65375f58fea13f469b
ls: /token.txt: No such file or directory
```

It looks deleted. Now we save the image as an archive and search in its layers. `tar -xO` unpacks to the screen instead of into files:

```bash
mkdir -p secret/out && docker save menu:secret | tar -x -C secret/out
for f in secret/out/blobs/sha256/*; do tar -xOf $f token.txt 2>/dev/null; done
```

```text
token=lab-only-12345
```

There it is. If this happens to you with a real password, building again is not enough. The password is known, so **change the password**.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. Why do you copy `package.json` before the rest of the code?
2. What is the difference between `RUN` and `CMD`?
3. What does `EXPOSE 8080` do?

**Apply**

4. Write a multi-stage Dockerfile for `box-2`, the Java program of the [last lesson](/programming/deploying/01-from-code-to-service/). Build with `maven:3.9-eclipse-temurin-25`, run with `eclipse-temurin:25-jre`, as a normal user.
5. A project folder has `.git`, `target`, `.env`, `src`, `pom.xml` and `README.md`. Write the `.dockerignore`.
6. Which layers must be sent to a server that already has version 1, if only `server.js` changed? Which ones, if `package-lock.json` changed?

**Troubleshoot**

7. A container says `exec: "ls -l": executable file not found in $PATH`. The program `ls` is in the image. What is wrong?
8. A build in the company fails with `PKIX path building failed`. At home, it works. What is the reason, and what is the right repair?
9. A colleague added a line `RUN rm -rf /usr/share/doc`, and the image became bigger, not smaller. Why?

**Design**

10. Twelve teams each choose their own base image. What do you suggest, and what does it cost?
11. Alpine or Debian slim for a Java service? Give one reason for each.
12. A build needs a token for a private registry. How do you pass it?

<details>
<summary>Solutions</summary>

1. The list changes rarely. As long as it is the same, Docker takes the installed libraries from its cache.
2. `RUN` works during the build and creates a layer. `CMD` says what a container does when it starts.
3. It is only a note. The port is opened with `-p`, or by a Service in Kubernetes.
4. ```dockerfile
   FROM maven:3.9-eclipse-temurin-25 AS build
   WORKDIR /src
   COPY pom.xml .
   RUN mvn -q dependency:go-offline
   COPY src ./src
   RUN mvn -q package

   FROM eclipse-temurin:25-jre
   RUN useradd --uid 10001 --no-create-home app
   COPY --from=build /src/target/stock.jar /app/stock.jar
   USER 10001
   CMD ["java", "-jar", "/app/stock.jar"]
   ```

5. `.git`, `target`, `.env*` and `*.md`, each on its own line.
6. In the first case only the layer with `server.js`. In the second case the layer with `node_modules` **and** the one above it.
7. The command is one text in the list, so Docker searches for a program with a space in its name. Each word needs its own quotes: `["ls", "-l"]`.
8. The proxy of the company signs HTTPS connections with its own certificate, and Java does not know it. Import it with `keytool` in the build stage. Don't switch off the check.
9. Layers never change. The files stay in the lower layer, and the new layer only notes that they are gone. Use a smaller base image, or delete in the same `RUN` line that creates the files.
10. One maintained base image per language, updated each week by one team. It costs the work of that team, and the others must rebuild regularly.
11. Alpine is smaller. Debian slim has glibc, with which most ready-made native libraries work without surprises.
12. With `RUN --mount=type=secret` and `docker build --secret`. Never with `ARG`, `ENV` or `COPY`.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`. It creates a folder `broken/` and the image `menu:broken`.

**What the user reports:** "I made the Dockerfile nicer. It builds without an error.
But the container does not start, and `http://localhost:8085/` is dead."

There are three faults in `broken/Dockerfile`. After each repair, build and start again:

```bash norun
docker rm -f broken
docker build -q -t menu:broken broken
docker run -d --name broken -p 8085:8080 menu:broken
docker logs broken
```

<details>
<summary>Solution</summary>

1. `Cannot find module '/app/node server.js'`. The start script of the `node` images got **one** word with a space in it and took it for the name of a file. The list form needs one entry per word: `CMD ["node", "server.js"]`.
2. Then: `EACCES: permission denied, open '/app/server.js'`. `RUN chmod 600 server.js` lets only the owner read the file. The owner is root, and the program runs as `node`. Remove this line. A program only needs to **read** its own code, so root may stay the owner.
3. Then: `Cannot find package 'express'`. The libraries were copied to `./modules`, but Node.js searches in `node_modules`. Correct the target of `COPY --from`.

Now `curl http://localhost:8085/` prints the menu. Notice that all three images were built without any error. **A successful build does not prove that the image runs.** A pipeline should start it once.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which part of a multi-stage Dockerfile becomes the final image?
- All stages together
+ Only the last stage
- The stage with the name `final`
! Everything that you do not copy from earlier stages is left behind.

? Type the word that starts a new stage in a Dockerfile.
~ FROM
! Each `FROM` begins with a clean image.

? You change one line of code, and all libraries are downloaded again. What is the most likely reason?
+ The code is copied before the libraries are installed
- The image has too many layers
- The registry is slow
! Copy the manifest and the lock file first, install, then copy the code.

? Type the name of the file that keeps files out of the build.
= .dockerignore
! It works like `.gitignore`.

? A program from Debian does not start on Alpine: `no such file or directory`. What is missing?
- The program
- The execute permission
+ The loader of glibc
! Alpine uses musl. Build on the same family, or build a static program.

? A `RUN rm /password.txt` follows a `COPY password.txt /`. Is the password safe?
- Yes, the file is deleted
+ No, it is still in the lower layer
- Yes, if the image is private
! Change the password, and use a secret mount next time.

? Which start command gets the stop signal directly?
- `CMD npm start`
- `CMD node server.js`
+ `CMD ["node", "server.js"]`
! The list form starts the program without a shell in front.

? Type the Dockerfile word that sets under which account the program runs.
~ USER
! Without it, the program runs as root in most images.

? `exec format error` when a container starts. What do you check first?
+ For which processor the image was built
- The format of the configuration file
- The size of the image
! An `arm64` image does not run on an `amd64` server without an emulator.

? Why is `FROM node:latest` a bad idea?
- It is slower
- It is not free
+ Next month it can be another version
! Name at least the main version, such as `node:24-slim`.
```

## Common mistakes

- **One stage with everything in it.** The compiler travels to production.
- **`COPY . .` as the first line.**
- **Copying `node_modules` or a compiled program from the laptop.**
- **A tag that says nothing**, such as `latest`. Use the version or the commit.
- **Believing that an image is good because it was built.** Start it in the pipeline.

## In production

- **Kubernetes** pulls the image on each node. Small layers and a common base make a rollout fast.
- **Registries** can scan images each day. A hole can be found in an image that you built months ago, so rebuild regularly, not only when the code changes.
- **Read-only containers:** `docker run --read-only --tmpfs /tmp`, or `readOnlyRootFilesystem: true` in Kubernetes, stops an attacker from leaving files there. It works only if the program writes nothing outside `/tmp` and its volumes, so try it early.

## The same idea in other languages

[Go](/programming/go/) and [Rust](/programming/rust/) programs can be static, so their images may start from `scratch` and have only a few megabytes. Java, .NET, Node.js, PHP and Ruby always need their runtime in the image, so the base image decides the size. [Python](/programming/python/35-extensions/) sits in between: its packages are source code, but many contain compiled C code, so the glibc rule counts there too.

## Oral questions

1. *What is a layer?* Strong answer: the file changes of one line, stored once, never changed, shared between images, and the reason for the cache. ([Mental model](#mental-model))
2. *How do you make a slow image build fast?* Strong answer: order of the lines, manifest first, cache mounts, a stored cache in the pipeline, `.dockerignore`. ([The build cache](#the-build-cache-why-the-order-matters))
3. *Alpine: yes or no?* Strong answer: size against musl, native libraries, and one common base for all. ([glibc and musl](#glibc-and-musl-the-missing-file-that-is-there))
4. *How do you keep secrets out of an image?* Strong answer: layers keep everything, secret mounts, no `ARG`, change it if it leaked. ([What must stay out](#what-must-stay-out))
5. *An image builds but does not run. What do you do?* Strong answer: `docker logs`, `docker inspect` for command and user, look at the files with a shell, compare the C library and the processor. ([Look into an image](#look-into-an-image))

## Cheat sheet

| Task | Command |
| --- | --- |
| Build | `docker build -t NAME:TAG FOLDER` |
| Build one stage only | `docker build --target deps .` |
| Build without cache | `docker build --no-cache .` |
| Show layers | `docker history IMAGE` |
| Shell in an image | `docker run --rm -it --entrypoint sh IMAGE` |
| Pass a secret to the build | `docker build --secret id=x,src=FILE .` |
| Other processor | `docker build --platform linux/amd64 .` |

The pattern: `FROM big AS build`, copy the lists, install, copy the code, build; `FROM small`, `COPY --from=build`, `USER`, `CMD ["..."]`.

## Primary sources

- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Docker: multi-stage builds](https://docs.docker.com/build/building/multi-stage/) and [build cache](https://docs.docker.com/build/cache/)
- [Docker: build secrets](https://docs.docker.com/build/building/secrets/)
- [Distroless images](https://github.com/GoogleContainerTools/distroless)
- [musl: differences from glibc](https://wiki.musl-libc.org/functional-differences-from-glibc.html)

```next
The menu is small now, and a repair reaches the servers in seconds.
On Saturday at noon, all cafés are full. The menu service disappears, comes back, and disappears again. No error in the log, only a number: **137**. Who is killing it?
/programming/deploying/03-running-well/ | Memory, CPU and a clean stop
```
