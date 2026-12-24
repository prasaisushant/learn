---
title: Containers
description: Put a Python service into a small image that starts quickly, writes its logs at once, stops in time, does not run as root, and stays within its memory.
sidebar:
  label: Containers
  order: 38
---

*Tested with Python 3.14.6, Docker 29.10 and uv 0.11.32 on Linux. Time: about 90 minutes with the lab.*

```story
At the airport, there is an old server. Its Python is from another age, and Sam is not allowed to install anything on it. "Then we will send a container," says Sam. One hour later, it runs.
It has 1.7 gigabytes. The airport's line is thin: the first download takes 40 minutes. When it stops, it hangs for ten seconds. When it crashes, the log is empty. And on Monday, somebody from the airport calls: "Why does your file `.env` with the bank password lie in there?"
Mira has read along. "You wanted to send them a cake," she says. "You have sent the whole bakery. With the safe."
```

```guess
? A Python program prints "hello" in a container, and works for an hour after that. You look at the log at once. What do you see?
- "hello"
+ Nothing
- An error
! Python collects the text, and only writes it out when there is enough of it. On a screen, it does this for each line. In a container, there is no screen. If the program is killed, the collected text is lost. You will see this below, and switch it off with one line.
```

## The basics first

All commands on this page begin in `~/python`. Where a block begins with `cd shop`, it needs this directory for itself only, so go back afterwards with `cd ..`.

This page is about what is special with **Python**. The basics of images, layers and the build cache, line by line, are in [Container images](/programming/deploying/02-container-images/), for all languages.

### The image that everybody writes first

We take a small service, like the one in [Web services](/programming/python/36-web-services/):

```bash
mkdir -p shop && cd shop
cat > shop.py <<'EOF'
from fastapi import FastAPI

app = FastAPI()


@app.get("/health/live")
async def live():
    return {"status": "ok"}
EOF
cat > pyproject.toml <<'EOF'
[project]
name = "shop"
version = "1.0.0"
requires-python = ">=3.14"
dependencies = ["fastapi>=0.120", "uvicorn>=0.40"]
EOF
uv lock --quiet
uv export --quiet --no-emit-project -o requirements.txt
echo "BANK_PASSWORD=beans" > .env
ls -A
```

```text
.env
pyproject.toml
requirements.txt
shop.py
uv.lock
```

`uv export` writes the exact versions from `uv.lock` into the older format that `pip` understands. And here is the first attempt:

```dockerfile title="first.Dockerfile"
FROM python:3.14
COPY . .
RUN pip install -r requirements.txt
CMD uvicorn shop:app --host 0.0.0.0
```

```bash hidden
cat > shop/first.Dockerfile <<'EOF'
FROM python:3.14
COPY . .
RUN pip install -r requirements.txt
CMD uvicorn shop:app --host 0.0.0.0
EOF
```

- `FROM` takes a finished image with Python in it.
- `COPY . .` copies everything from here into it.
- `RUN` runs a command while building.
- `CMD` is what will start later. `--host 0.0.0.0` means: listen on all addresses. In a container, `127.0.0.1` would only be reachable from inside.

```bash
cd shop
docker build --quiet --tag shop:first --file first.Dockerfile . > /dev/null
docker run --detach --name first --publish 9001:8000 shop:first > /dev/null
sleep 3
curl -s http://127.0.0.1:9001/health/live; echo
docker images --format '{{.Repository}}:{{.Tag}}  {{.Size}}' shop
docker exec first cat .env
docker exec first id -un
```

```text
{"status":"ok"}
shop:first  1.67GB
BANK_PASSWORD=beans
root
```

It works. And each of the last three lines is a problem: 1.67 gigabytes, the password inside, and `root` as the user. One is still hidden:

```bash
time docker stop first
docker inspect --format 'exit code {{.State.ExitCode}}' first
```

```text title="Example run"
first

real	0m10.201s
user	0m0.026s
sys	0m0.011s
exit code 137
```

```bash hidden
docker rm -f first > /dev/null
```

Ten seconds, and then 137: killed. All requests in progress were lost, although Uvicorn can stop cleanly.

### The image as it should be

```dockerfile title="Dockerfile"
FROM python:3.14-slim AS build
COPY --from=astral/uv:0.11.32 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY shop.py ./

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /app /app
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8000
CMD ["uvicorn", "shop:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "8"]
```

```text title=".dockerignore"
*
!pyproject.toml
!uv.lock
!shop.py
```

```bash hidden
cd shop
cat > Dockerfile <<'EOF'
FROM python:3.14-slim AS build
COPY --from=astral/uv:0.11.32 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY shop.py ./

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /app /app
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8000
CMD ["uvicorn", "shop:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "8"]
EOF
cat > .dockerignore <<'EOF'
*
!pyproject.toml
!uv.lock
!shop.py
EOF
```

```bash
cd shop
docker build --quiet --tag shop:good . > /dev/null
docker run --detach --name good --publish 9002:8000 shop:good > /dev/null
sleep 3
curl -s http://127.0.0.1:9002/health/live; echo
docker images --format '{{.Repository}}:{{.Tag}}  {{.Size}}' shop:good
docker exec good ls -A /app
docker exec good id -un
time docker stop good
docker inspect --format 'exit code {{.State.ExitCode}}' good
docker rm good > /dev/null
```

```text title="Example run"
{"status":"ok"}
shop:good  206MB
.venv
pyproject.toml
shop.py
uv.lock
app
good

real	0m0.498s
user	0m0.033s
sys	0m0.004s
exit code 0
```

An eighth of the size, no password, no root, and the stop takes half a second. What each line is for:

| Line | Why |
| --- | --- |
| `FROM ... AS build` | The first stage gets a name, so that the second one can fetch something from it |
| `WORKDIR /app` | The directory in which all the following commands run. It is created if it is missing |
| `COPY pyproject.toml uv.lock ./`, then `RUN uv sync ...` | First only the list of packages, then install. This slow layer stays in the cache as long as the list is the same |
| `COPY shop.py ./` | Your code comes last, since it changes most often |
| Second `FROM` | A new, empty image. Everything from the first stage is gone, unless it is fetched |
| `RUN useradd --uid 10001 --no-create-home app` | A user without rights and without a home directory |
| `COPY --from=build /app /app` | Fetch the finished directory from the first stage |
| `ENV PATH=/app/.venv/bin:$PATH` | The programs of the environment are found first. This is what `activate` does, too |
| `PYTHONUNBUFFERED=1` | [Every line of the log at once](#empty-logs) |
| `PYTHONDONTWRITEBYTECODE=1` (not used here) | Python writes no `.pyc` files. Useful if the file system is read-only. But then each start compiles the code again, unless the `.pyc` files were already made while building |
| `OMP_NUM_THREADS=1` (not used here) | NumPy and similar libraries start no threads of their own. They count the cores of the machine, not the share of the container. See [processes](/programming/python/29-processes/) |
| `USER 10001` | From here on, and later when running, not as root |
| `EXPOSE 8000` | Only a note for humans and tools. It does not open anything, `--publish` does |
| `CMD ["uvicorn", ...]` | With brackets, so that [Uvicorn itself is process 1](#process-1-is-different) |
| `--timeout-graceful-shutdown 8` | After 8 seconds, disconnect the last guests. Docker kills after 10, and this must come before |

The rest of this page explains the reasons.

```scene
title Two kitchens
b tool 0,0.7 "stage build" "uv, cache"
v box 50,0.7 "/app/.venv" "finished packages"
r parcel 100,0.7 "the image" "slim + .venv"
step In the first stage, there may be anything: uv, compilers, download caches. | | hi b
step The result is one directory with everything that the program needs. | b>v "uv sync" blue | hi v
step The second stage begins empty again, and takes over only this directory. | v>r "COPY --from" green | hi r
step The first kitchen is thrown away. Its tools do not exist in the image. | | hi r
```

:::tip[First visit?]
Take this Dockerfile, adapt the names, and use it. Come back when something is strange: the sections below are arranged by symptoms.
:::

## Why this matters

Most Python services in the world run in containers today. And nearly all problems with them are the same five, in every company: too large, no logs, does not stop, runs as root, dies with 137. None of them shows in the test. All of them show at night.

## Objectives

After this page you can:

- write a Dockerfile in two stages, with uv or with pip
- choose a base image, with reasons
- explain why Python as process 1 does not react to `docker stop`, and change it
- make sure that no log line is lost
- limit memory and processor, and choose the number of workers accordingly
- run a container without root, and with a read-only file system

## Prerequisites

- [Web services](/programming/python/36-web-services/), [Environments](/programming/python/17-environments/), [Packaging](/programming/python/37-packaging/)
- [Container images](/programming/deploying/02-container-images/) and [Running well](/programming/deploying/03-running-well/)
- Docker, or Podman (the commands are the same)

## Mental model

```mermaid
flowchart TB
  subgraph I["image: never changes"]
    P["python:3.14-slim"] --> V[".venv with packages"] --> C["your code"]
  end
  I --> K["container: may disappear at any time"]
  E["settings: environment variables"] --> K
  K --> L["logs: stdout"]
  K --> D[("data: volume or database")]
```

The image is the same everywhere. What differs comes in from outside. What must remain goes out.

## In depth

### Which base?

```bash
docker images --format '{{.Size}}  {{.Repository}}:{{.Tag}}' | grep -E ' python:3.14|distroless/python' | sort -h
```

```text
74.2MB  python:3.14-alpine
90.6MB  gcr.io/distroless/python3-debian13:latest
180MB  python:3.14-slim
1.62GB  python:3.14
```

| Base | For what |
| --- | --- |
| `python:3.14` | Debian with compilers. For the first stage, if a package must be built |
| **`python:3.14-slim`** | Debian with only Python. **The normal choice** |
| `python:3.14-alpine` | Another C library (musl). Only if all your packages have `musllinux` wheels. Otherwise it is built, slowly. More in [Beyond Python](/programming/python/35-extensions/#wheels-how-it-gets-to-others) |
| `distroless/python3` | No shell, no package manager. Little to attack, but its Python is the one of Debian, 3.13 here, not the one that you choose |

These are sizes on disk. When downloading, the images are compressed, to about a quarter.

**Both stages must have the same base.** `.venv` contains compiled files for one version of Python, and one C library. A `.venv` from `python:3.14` does not run in `python:3.13-slim`, nor in Alpine.

And **pin** it: `python:3.14-slim` moves with each security update, `python:latest` even jumps to 3.15. For builds that can be repeated exactly, add the checksum: `python:3.14-slim@sha256:...`, and let a robot such as Renovate update it.

### The lines for uv

- **`COPY --from=astral/uv:0.11.32 /uv /bin/uv`** takes the single program out of another image. The official documentation uses the address `ghcr.io/astral-sh/uv`, the content is the same.
- **`uv sync --locked`** installs exactly what is in `uv.lock`, and stops if it does not fit to `pyproject.toml`.
- **`--no-dev`** leaves out pytest and friends. **`--no-install-project`** installs only the dependencies. Your own code changes more often, and comes later, so the slow layer stays in the cache.
- **`UV_COMPILE_BYTECODE=1`** makes the `.pyc` files [now](/programming/python/33-bytecode/). Otherwise, each container translates all packages again at the start, since it cannot store them.
- **`UV_LINK_MODE=copy`** avoids a warning: uv normally saves space with links, which does not work across layers.
- **`UV_PYTHON_DOWNLOADS=never`** forces uv to use the Python of the image.

With pip, the first stage looks like this:

```dockerfile
FROM python:3.14-slim AS build
WORKDIR /app
RUN python -m venv .venv
COPY requirements.txt ./
RUN .venv/bin/pip install --no-cache-dir --require-hashes -r requirements.txt
COPY shop.py ./
```

(Then `.dockerignore` also needs the line `!requirements.txt`. Otherwise the build says that the file was not found.)

**If a package must be built,** because there is no wheel for it, the first stage needs a compiler. In `slim`, there is none: `RUN apt-get update && apt-get install --yes --no-install-recommends gcc libc6-dev`. Do not forget `libc6-dev`: without it, `gcc` is there, but not the files that every C program needs, and the build stops with `stdio.h: No such file or directory`. The second stage stays as small as before.

**Does one need an environment in a container at all?** There is only one program in it, so it would work without. But it makes *one* directory out of everything, which can be copied to the second stage. And it separates your packages from those of the system.

**`.venv` cannot be moved.** The programs in `.venv/bin` have the full path to Python in their first line. So the directory must have the same path in both stages, here `/app/.venv`.

### `.dockerignore`: first forbid everything

The version above first forbids everything (`*`), and then allows single files (`!`). This way, a new secret file cannot slip in. The other way round, with a list of forbidden things, somebody forgets the one that counts.

It also keeps out `.venv` from your laptop, which would overwrite the one in the image, and `.git`, which contains the whole history, deleted passwords included.

### Empty logs

```bash
docker run --detach --name quiet python:3.14-slim python3 -c '
import time
print("hello")
time.sleep(100)' > /dev/null
sleep 2
echo "log: [$(docker logs quiet)]"
docker rm -f quiet > /dev/null

docker run --detach --name loud --env PYTHONUNBUFFERED=1 python:3.14-slim python3 -c '
import time
print("hello")
time.sleep(100)' > /dev/null
sleep 2
echo "log: [$(docker logs loud)]"
docker rm -f loud > /dev/null
```

```text
log: []
log: [hello]
```

Without a terminal, Python collects standard output, and writes it in large blocks, of 128 kilobytes in Python 3.14, and 8 in older versions. A program that prints little shows nothing for hours, and a killed one takes its last words with it. These are exactly the ones that you need.

`PYTHONUNBUFFERED=1` belongs in every Python image. The module `logging` writes to standard error by default, and this is not held back. That is why some lines are there, and others are missing.

### Process 1 is different

```scene
title Who hears docker stop?
d tool 0,0.8 "docker stop" "SIGTERM"
s terminal 50,0 "sh -c" "process 1"
u gear 100,0 "Uvicorn" "process 7"
v gear 50,1.6 "Uvicorn" "process 1"
step CMD without brackets: the shell is process 1. Docker sends the signal to process 1, and only there. | d>s "SIGTERM" orange | hi d,s
step The shell does not pass it on. Uvicorn works on, and knows nothing. | s>u "nothing" gray | hi u
step After 10 seconds, Docker loses patience. SIGKILL ends everything at once, with all open requests. | d>s "SIGKILL" red ; s>u "gone" red | hi s,u
step CMD with brackets: Uvicorn itself is process 1. It hears the signal, and finishes its work. | d>v "SIGTERM" green | hi v
```

In a container, your program has the process number 1. And the kernel treats this one like a king: **a signal for which process 1 has no handler is ignored.** Normally, `SIGTERM` would end a program without a handler. Not here:

```bash
measure() { S=$(date +%s%N); docker stop $1 > /dev/null; echo "$1: $(( ($(date +%s%N) - S) / 1000000000 )) seconds, exit code $(docker inspect -f '{{.State.ExitCode}}' $1)"; docker rm $1 > /dev/null; }
docker run --detach --name deaf python:3.14-slim python3 -c 'import time; time.sleep(100)' > /dev/null
docker run --detach --name with-init --init python:3.14-slim python3 -c 'import time; time.sleep(100)' > /dev/null
docker run --detach --name listens python:3.14-slim python3 -c '
import signal, sys, time
signal.signal(signal.SIGTERM, lambda number, frame: sys.exit(0))
time.sleep(100)' > /dev/null
sleep 2
measure deaf; measure with-init; measure listens
```

```text
deaf: 10 seconds, exit code 137
with-init: 0 seconds, exit code 143
listens: 0 seconds, exit code 0
```

- **`deaf`** does not hear the signal. Docker waits for 10 seconds, then `SIGKILL`: 137 = 128 + 9.
- **`with-init`** has a tiny program as process 1 (`tini`), which passes the signal on. Python is process 7 or so, and ends normally: 143 = 128 + 15. There was no cleaning up, however.
- **`listens`** decides itself: finish the work, save, exit code 0.

For a program with a loop, this is the pattern:

```python title="worker.py"
import signal
import threading

stop = threading.Event()
signal.signal(signal.SIGTERM, lambda number, frame: stop.set())
signal.signal(signal.SIGINT, lambda number, frame: stop.set())

number = 0
while not stop.is_set():
    number += 1
    print("order", number, "done", flush=True)
    stop.wait(0.3)
print("saved, bye")
```

```bash
python3 worker.py & sleep 1
kill -TERM $!
wait $!; echo "exit code $?"
```

```text title="Example run"
order 1 done
order 2 done
order 3 done
order 4 done
saved, bye
exit code 0
```

The handler only sets a flag. The loop looks at it **between** two orders, so no order is interrupted. `stop.wait(0.3)` sleeps, but wakes up at once when the flag is set. `time.sleep` would sleep on.

Four rules about signal handlers in Python:

1. **They only run in the main thread**, and always between two steps of bytecode. During a long call into C, the handler waits until this call is over.
2. **Your worker threads notice nothing** of a signal. That is why the handler sets an `Event`, at which all threads can look.
3. **`signal.signal` may only be called in the main thread.** Elsewhere: `ValueError: signal only works in main thread of the main interpreter`. There is one handler per signal, so the second one replaces the first. A library should therefore never install one. It offers a method `stop()`, and the program decides who calls it.
4. **Do as little as possible in it.** It interrupts the main thread at any place, perhaps while that is holding a lock. If the handler wants the same lock, both wait forever. `Event.set()` is fine.

**The form of `CMD` decides who is process 1:**

| Form | Process 1 | Signal |
| --- | --- | --- |
| `CMD ["uvicorn", "shop:app"]` | Uvicorn | arrives |
| `CMD uvicorn shop:app` | `/bin/sh -c ...` | The shell gets it, and does not pass it on |
| Start script with `uvicorn ...` in the last line | The shell | does not arrive |
| Start script with **`exec`** `uvicorn ...` | Uvicorn takes the place of the shell | arrives |

This is why the first Dockerfile hung: its `CMD` had no brackets, so the shell was process 1.

### Memory: Python does not know the limit

```bash
docker run --name greedy --memory 100m --memory-swap 100m python:3.14-slim python3 -u -c '
print("start")
orders = []
while True:
    orders.append(b"x" * 1_000_000)
'
echo "exit code $?"
docker inspect --format 'OOMKilled: {{.State.OOMKilled}}' greedy
docker rm greedy > /dev/null
```

```text
start
exit code 137
OOMKilled: true
```

No `MemoryError`, no traceback, only silence and 137. The limit is not in Python, but in the kernel, and the kernel does not talk to you. It kills. Java and Node.js set the size of their memory themselves according to the limit. **Python does not.** It takes what it needs, until it is dead.

What you can do:

1. **Measure** what the service needs under load, and add a quarter to a half.
2. **Count the workers.** Each one is a process with its own memory:

```bash
docker run --detach --name one shop:good > /dev/null
docker run --detach --name four shop:good uvicorn shop:app --workers 4 > /dev/null
sleep 5
docker stats --no-stream --format '{{.Name}}: {{.MemUsage}}, {{.PIDs}} threads' one four
docker rm -f one four > /dev/null
```

```text title="Example run"
one: 38.65MiB / 15.71GiB, 1 threads
four: 187.1MiB / 15.71GiB, 10 threads
```

3. **If it rises slowly:** look for the leak with [`tracemalloc`](/programming/python/32-memory/). Until you have found it, `--limit-max-requests 10000` ends the process after so many requests. With `--workers`, Uvicorn starts a new one at once. With a single process, the container ends, and somebody must start it again: `docker run --restart unless-stopped`, or Kubernetes. This is a plaster, not a cure.
4. **With many threads,** the C library keeps memory for each one. `MALLOC_ARENA_MAX=2` often reduces it noticeably.

### Processor: Python counts the wrong cores

```bash
docker run --rm --cpus 1 python:3.14-slim python3 -c '
import os
print("cpu_count:        ", os.cpu_count())
print("process_cpu_count:", os.process_cpu_count())'
```

```text title="Example run"
cpu_count:         4
process_cpu_count: 4
```

The container may use **one** core, but Python sees all of those of the machine. `process_cpu_count` does not help either: it only knows to which cores the process is [bound](/programming/python/29-processes/#how-many-processes), and `--cpus` binds nothing. It limits the time. On a server with 64 cores, `ProcessPoolExecutor()` starts 64 processes, which fight over one core, and need 64 times the memory. So **always write the number of workers yourself**, or as a setting.

- `PYTHON_CPU_COUNT=1` sets what `os.cpu_count()` answers (since 3.13). It also works for programs that you cannot change.
- The true limit is in the file `/sys/fs/cgroup/cpu.max` on systems with cgroup v2. `100000 100000` means: 100,000 microseconds of work per 100,000 microseconds, so one core. `max 100000` means: no limit.

### Without root, and without writing

`USER 10001` after everything has been installed. The files in `/app` belong to root then, and your program can read them, but not change them. This is what you want: whoever breaks into the service cannot rewrite the code.

Use a **number** instead of a name. Kubernetes with `runAsNonRoot: true` can only check a number.

One step further, the whole file system may be read-only:

```bash
docker run --rm --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges shop:good \
  python -c '
import pathlib
for place in ("/tmp/a", "/app/a"):
    try:
        pathlib.Path(place).write_text("x")
        print(place, "written")
    except OSError as error:
        print(place, error.strerror)'
```

```text
/tmp/a written
/app/a Read-only file system
```

- `--read-only`: nothing can be written, except to `--tmpfs /tmp`, a directory in memory. It counts towards the memory limit!
- `--cap-drop ALL`: takes away all special rights from the process.
- `--security-opt no-new-privileges`: no program inside can gain more rights, for example with `sudo`.

A web service does not notice any of this. An intruder very much so.

**And if it must write?** Data goes into a volume. The directory must belong to the user:

```dockerfile
RUN install --directory --owner 10001 /data
VOLUME /data
```

`VOLUME` marks `/data` as a place for data that must last. If somebody starts the container without `--volume`, Docker makes a nameless volume for it. The program also works without this line, but then the data would lie in the container, and disappear with it.

When a new, named volume is mounted there (`--volume orders:/data`), Docker takes over the owner from the image. With a directory of the host (`--volume /srv/orders:/data`), it does **not**. Then you get `PermissionError`, and need `chown 10001 /srv/orders` on the host.

### Settings and secrets

- **Settings** come as environment variables: `--env PRICE_LIST=...`. The same image runs in the test and in production.
- **Secrets** at run time come as a file, `/run/secrets/...`, from Docker, Kubernetes or a vault. Environment variables are visible in `docker inspect`, and are passed on to every child process.
- **Secrets while building**, for example for your internal index, never go in with `ARG` or `COPY`. They would stay in a layer. There is a mount for this:

```dockerfile
RUN --mount=type=secret,id=netrc,target=/root/.netrc uv sync --locked --no-dev
```

```bash norun
docker build --secret id=netrc,src=$HOME/.netrc .
```

The file is only there during this one command.

### Quick builds

- **What seldom changes goes to the top.** First `uv.lock`, then `uv sync`, then your code.
- **A cache that lasts** between builds: `RUN --mount=type=cache,target=/root/.cache/uv uv sync ...`. Even if `uv.lock` has changed, only the new packages are downloaded.
- **`docker history shop:good`** shows which line has made which layer, and how large it is.

### One name for two kinds of processors

Your laptop perhaps has an ARM processor, and the server one from Intel or AMD. An image contains machine code, so it only fits one of them. On the wrong one, you read `exec format error`. The solution is one name with several images behind it:

```bash norun
docker buildx build --platform linux/amd64,linux/arm64 --tag registry.example.com/shop:1.0.0 --push .
```

`buildx` builds the image once for each platform, and pushes a **list** in addition. Whoever fetches `shop:1.0.0`, gets the one that fits. For the foreign processor, Docker plays it with a program (QEMU). This is simple, but slow, above all if something must be compiled. Larger projects build on a real machine of each kind, and join the results with `docker buildx imagetools create`.

```fact
A container does not exist.
In the Linux kernel, there is nothing with this name. There are namespaces, which show a process its own little world, and cgroups, which limit it. Docker, Podman and Kubernetes put the two together, and call the result a container. In truth, it is a normal process: on the host, `ps` shows your Python right among all the others.
```

## Worked example

**Problem:** the report worker dies each night at about three, with 137. The log ends in the middle of the day before. The limit is 512 MiB.

**1. What does 137 say?** 128 + 9: `SIGKILL`. There are two possible senders: the kernel (memory), or Docker or Kubernetes (did not stop in time).

```bash norun
docker inspect --format '{{.State.OOMKilled}}' reports
kubectl describe pod reports | grep -A3 'Last State'
```

`OOMKilled: true`. So the memory.

**2. Why is the log so old?** `PYTHONUNBUFFERED` is missing. The last lines were still waiting in the memory of the process, and died with it. This is repaired first, since without a log you are searching in the dark.

**3. The next night,** the last line says `building report for airport, 1,204,331 rows`. The other branches have 20,000.

**4. The reason:** `rows = cursor.fetchall()`. All rows are brought into memory at once. With [a server-side cursor](/programming/python/27-databases/) and a [generator](/programming/python/12-generators/), only a few are ever there at the same time. The peak falls from over 512 to 70 MiB.

**5. And the limit?** It stays. A limit of 4 GiB would only have postponed the problem, until the airport has 10 million rows.

## Demo lab

Files are in
[`labs/programming/python/38-containers`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/38-containers).

In `start` is `worker.py`, which "cooks" one order per second, and stores in `/data/state.json` how far it is. Beside it is `requirements.txt`. Copy the directory to `~/python/kitchen`, and create a file `.env` with an invented secret in it. You write `Dockerfile` and `.dockerignore`, and improve `worker.py`:

1. The image is smaller than 260 MB, and is built in two stages. The packages come from `requirements.txt`.
2. `.env` is nowhere in it.
3. It runs as user 10001, not as root.
4. Each line of the log is visible at once.
5. After `docker stop`, the worker finishes its current order, saves, and ends itself with exit code 0, in less than 5 seconds.
6. With a named volume at `/data`, it continues after a restart where it stopped.
7. It also runs with `--read-only --tmpfs /tmp --cap-drop ALL`.
8. `python3 check.py ~/python/kitchen`. Expected: `7 of 7 correct`. The check needs Docker. It builds the image `cup-kitchen-check`, and deletes its containers and its volume at the end.

<details>
<summary>Solution</summary>

```dockerfile title="Dockerfile"
FROM python:3.14-slim AS build
WORKDIR /app
RUN python -m venv .venv
COPY requirements.txt ./
RUN .venv/bin/pip install --no-cache-dir -r requirements.txt
COPY worker.py ./

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app \
    && install --directory --owner 10001 /data
WORKDIR /app
COPY --from=build /app /app
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER 10001
VOLUME /data
CMD ["python", "worker.py"]
```

```text title=".dockerignore"
*
!requirements.txt
!worker.py
```

```python title="worker.py" norun
import json
import pathlib
import signal
import threading
import time

from tabulate import tabulate

STATE = pathlib.Path("/data/state.json")
stop = threading.Event()
signal.signal(signal.SIGTERM, lambda number, frame: stop.set())
signal.signal(signal.SIGINT, lambda number, frame: stop.set())


def load():
    return json.loads(STATE.read_text())["done"] if STATE.exists() else 0


def save(done):
    new = STATE.with_suffix(".new")
    new.write_text(json.dumps({"done": done}))
    new.replace(STATE)


def cook(number):
    time.sleep(1)
    print(tabulate([("order", number, "done")], tablefmt="plain"))


done = load()
print("starting after order", done)
while not stop.is_set():
    cook(done + 1)
    done += 1
    save(done)
print("stopped after order", done)
```

The signal comes in the middle of `cook`. The handler only sets the flag, `cook` finishes, `save` runs, and only then does the loop look at the flag. `save` writes a new file first and then renames it, as in [Files and paths](/programming/python/09-files-and-paths/). So `state.json` is never half written, even if the program is killed in the middle. Against a power failure, it also needs `flush` and `os.fsync` before the renaming, as on that page.

</details>

## Exercises

**Recall**

1. Why does `docker stop` take ten seconds with some Python programs?
2. Name three things that `.dockerignore` must keep out, and say why.
3. What does Python do when it reaches the memory limit of the container?

**Apply**

4. Look at `docker history shop:good`. Which layer is the largest, and which line made it?
5. Change only `shop.py`, and build again. Which lines say `CACHED`? Then change `pyproject.toml`.
6. Write a start script `start.sh` that first prints `date`, and then starts Uvicorn so that signals arrive.

**Troubleshoot**

7. `exec /app/.venv/bin/uvicorn: no such file or directory`. But the file is there. What do you check?
8. The container runs, `docker exec ... curl 127.0.0.1:8000` works, but from outside comes "connection reset". Why?
9. On the laptop, the service needs 200 MB, on the server with 64 cores 9 GB. Same image. What are you looking at?

**Design**

10. The security team demands: "no shell in the image". What do you gain, what do you lose, and how do you search for errors then?
11. Should the database migration run when the container starts?
12. A colleague puts web service, worker and Redis into one container with `supervisord`. Argue for three.

<details>
<summary>Solutions</summary>

1. As process 1, Python has no default handler for `SIGTERM`, and the kernel ignores the signal. Or a shell is process 1.
2. `.env` (secrets), `.venv` (built for another system), `.git` (large, and contains the history).
3. Nothing, since it does not know it. The kernel kills it with `SIGKILL`, exit code 137.
4. The lowest one, which contains Debian. Of your own, the one with `COPY --from=build /app /app`.
5. With `shop.py`: everything up to `uv sync` is `CACHED`. With `pyproject.toml`: `uv sync` runs again, and everything after it.
6. ```bash norun
   #!/bin/sh
   date
   exec uvicorn shop:app --host 0.0.0.0
   ```

   `exec` replaces the shell by Uvicorn.
7. The first line of the file: `head -1 /app/.venv/bin/uvicorn`. The path to Python in it does not exist here. `.venv` was built in another directory, or moved.
8. Uvicorn listens only on `127.0.0.1` inside of the container. `--host 0.0.0.0`.
9. At the number of workers. Something calculates it from `os.cpu_count()`.
10. An intruder finds no tools, and the scanner finds fewer holes. You lose `docker exec ... sh`. Instead: `docker debug`, or `kubectl debug` with a second container that brings the tools with it, and good logs and metrics.
11. Better not: with three copies, three run at the same time, and a failure prevents the start. Better as a job of its own before the deployment. More about this in stage 8.
12. Each has its own logs, limits, restarts and numbers. If the worker leaks memory, it does not take the web service with it. And you can start five workers, without five Redis.

</details>

## Break-fix scenario

Time limit: 25 minutes. In the lab directory is `broken/`, with this `Dockerfile`:

```dockerfile title="broken/Dockerfile"
FROM python:3.14-slim AS build
WORKDIR /build
RUN python -m venv .venv
COPY requirements.txt ./
RUN .venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /build/.venv /app/.venv
COPY menu.py ./
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER 10001
CMD ["uvicorn", "menu:app", "--port", "8000"]
```

**What the airport reports:** "The container does not start at all." After Sam's first repair: "Now it runs, but nobody can reach it."

```bash norun
docker build --tag menu broken
docker run --rm --publish 9003:8000 menu
curl http://127.0.0.1:9003/
```

The right output of `curl`:

```text title="Example run"
{"coffee":280,"cake":450}
```

<details>
<summary>Solution</summary>

1. `exec /app/.venv/bin/uvicorn: no such file or directory`. The file exists, but its first line says `#!/build/.venv/bin/python`, and there is no `/build` in the second stage. Use the same path in both stages: `WORKDIR /app` at the top, and `COPY --from=build /app/.venv /app/.venv`.
2. Uvicorn listens on `127.0.0.1`. In the container, this is the container itself. Add `"--host", "0.0.0.0"` to `CMD`.

To look inside when a container does not start: `docker run --rm -it --entrypoint sh menu`, then `head -1 /app/.venv/bin/uvicorn`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which variable makes sure that `print` appears in the log at once?
- `PYTHONVERBOSE=1`
+ `PYTHONUNBUFFERED=1`
- `PYTHONLOG=now`
! Without a terminal, Python otherwise collects its output in large blocks.

? A container ends with 137, and `OOMKilled` is `false`. What has probably happened?
+ It did not stop in time, and was killed
- A segmentation fault
- The memory was full
! `docker stop` sends `SIGTERM`, and after 10 seconds `SIGKILL`.

? Which `CMD` lets the signal arrive at Uvicorn?
- `CMD uvicorn shop:app`
+ `CMD ["uvicorn", "shop:app"]`
- Both
! Without the brackets, `/bin/sh` is process 1.

? Why two stages?
+ The tools for building do not end up in the image
- The program then runs twice as fast
- So that two versions of Python are available
! Only what `COPY --from` takes over is in the final image.

? In which two stages may the base be `python:3.14-slim` and `python:3.14-alpine`?
- That is always possible
- If the user is the same
+ Never. The compiled packages do not fit the other C library
! Debian has glibc, Alpine has musl.

? A container has the limit `--cpus 1`, on a machine with 64 cores. What does `os.cpu_count()` return?
- 1
+ 64
- 0
! Python does not see the limit. `PYTHON_CPU_COUNT` or an explicit number of workers helps.

? What does Python do when it needs more memory than the container is allowed?
- It raises a `MemoryError`
- It becomes slower
+ It is killed by the kernel without any message
! The limit lies in the kernel, and Python does not know it.

? What does `!shop.py` in `.dockerignore` mean, after a line with `*`?
+ This file is allowed after all
- This file is important
- This file is forbidden
! First forbid everything, then allow single ones.

? In a start script, which command must stand before `uvicorn` so that signals arrive? Type it.
= exec
! It replaces the shell by the program, which then becomes process 1.

? Your program must write to `/data`, runs as user 10001, and gets `PermissionError`. What is right?
- Run it as root
- `chmod 777 /`
+ Give the directory to user 10001
! In the image with `install --directory --owner 10001 /data`, or on the host with `chown`.
```

## Common mistakes

- **`COPY . .` as the first line.** Each small change installs all packages again.
- **Deleting a secret in a later line.** It still lies in the layer before. A password that was ever in an image must be changed.
- **`apt-get upgrade` in the Dockerfile** instead of a new base image. It makes the image larger, and each build different.
- **Installing `curl` for the health check.** Python can do it: `python -c "import urllib.request as r; r.urlopen('http://127.0.0.1:8000/health/live', timeout=2)"`. In Kubernetes, you do not need it at all, since it asks from outside.
- **Writing log files into the container.** They fill the disk, and disappear with it. Standard output is enough.

## In production

- **Rebuild regularly,** at least once a week, even if your code has not changed. The holes are found in the system below it.
- **Scan** the finished image: `trivy image shop:good`. More about this in [Security](/programming/python/39-security/).
- **Give each image the commit as its tag,** not only `latest`. When something goes wrong at night, you want to know what is running.
- **Test the image, not only the code.** Start, `/health/ready`, stop: these three steps in the pipeline find nearly everything on this page.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go](/programming/go/) | A single static file. The image can be `scratch`, that is empty, plus 10 to 20 MB. Since 1.25, it sees the CPU limit by itself |
| [Rust](/programming/rust/) | Also a single file, with musl completely static |
| [Java](/programming/deploying/05-java-applications/) | Knows the memory limit, and takes a quarter of it by default. Usually too little |
| [Node.js](/programming/deploying/10-nodejs-production/) | The same trap with process 1. `node_modules` in the place of `.venv` |

## Oral questions

1. *Go through your Dockerfile with me, line by line.* Strong answer: reasons, not names: cache, stages, bytecode, user, form of `CMD`. ([The image as it should be](#the-image-as-it-should-be))
2. *What happens after `docker stop`?* Strong answer: `SIGTERM` to process 1, special rule of the kernel, handler, waiting, `SIGKILL`. ([Process 1 is different](#process-1-is-different))
3. *Exit code 137: how do you proceed?* Strong answer: two senders, `OOMKilled`, logs without a buffer, measure, reason instead of limit. ([Worked example](#worked-example))
4. *Alpine or slim?* Strong answer: C library, wheels, building time, compressed size, when Alpine is fine after all. ([Which base?](#which-base))
5. *How do you make a container hard to attack?* Strong answer: no root, read-only, no special rights, small, up to date, secrets as files. ([Without root](#without-root-and-without-writing))

## Cheat sheet

| Task | How |
| --- | --- |
| Logs at once | `ENV PYTHONUNBUFFERED=1` |
| Reproducible installing | `uv sync --locked --no-dev` |
| Right form | `CMD ["program", "argument"]` |
| Pass on signals | `docker run --init`, or a handler of your own |
| Not root | `USER 10001` |
| Write-protected | `--read-only --tmpfs /tmp` |
| Memory limit | `--memory 256m` |
| Was it the memory? | `docker inspect -f '{{.State.OOMKilled}}' name` |
| How much does it use? | `docker stats --no-stream` |
| Look inside | `docker run --rm -it --entrypoint sh image` |
| What makes it large? | `docker history image` |

## Primary sources

- [Using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/)
- [The official Python images](https://hub.docker.com/_/python)
- [Best practices for Dockerfiles](https://docs.docker.com/build/building/best-practices/)
- [`PYTHONUNBUFFERED` and other variables](https://docs.python.org/3/using/cmdline.html#environment-variables)
- [Signals and process 1](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html)

```next
The airport now gets a small parcel instead of a bakery. It starts in seconds, talks at once, and goes when it is asked to.
On Thursday, somebody orders a coffee with the name `'; DROP TABLE orders; --`. Somebody else uploads a "picture" that is not one. They do not want coffee. They are looking for a door that you forgot. Which ones are open?
/programming/python/39-security/ | Security
```
