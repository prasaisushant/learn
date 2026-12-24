---
title: Containers from the inside
description: Build a container by hand from namespaces, an overlay and a control group, and learn to debug any container from the host.
sidebar:
  label: Containers from the inside
  order: 15.5
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0. No Docker is needed.*

```story
A container does not exist.
Not in the kernel, at least: Linux has no part with this name. The supplier sends you "a container". Lena looks for the small computer inside it. She will not find one.
On this page, you build one yourself, with nothing but a few normal commands. When it is finished, you will ask: "**That is all?**" Yes. That is all. And nobody can tell you fairy tales about containers any more.
```

```guess
? A container runs on beans. You type `ps aux` on beans itself. Do you see the program that is in the container?
- No, it is in another machine
+ Yes, like every other process
- Only as a file
! It **is** a normal process of beans. Only its view is limited, not yours. It sits in a room without windows, and you are standing outside with the master key.
```

## The basics first

A container is a normal process that Linux deceives a little, in three ways:

```cards
eye | What it sees | **Namespaces**: it believes that it is alone on the machine
lock | How much it gets | **Control groups**: you know them from the last page
folder | Which files it has | **An image**: its own `/`, brought with it like luggage
```

```scene
title One kernel, two views
p gear 0,0 "Program" "in the container"
q person 0,1.5 "You" "on the host"
k shield 52,0.75 "Kernel" "only one"
a list 100,0 "The answer" "1 process"
b list 100,1.5 "The answer" "214 processes"
step The program asks: "Which processes are there?" | p>k "ps" blue | hi p
step The kernel looks at which room the question comes from, and says: "Only you. You are number 1." | k>a "just you" orange | hi a
step You ask the same from outside. | q>k "ps" blue | hi q
step You see everything, also the one in the room. It has a completely normal number there, for example 6359. | k>b "all" green | hi b
```

And what is the difference from a virtual machine?

```boxes
title Hotel room or own house
row Containers: rooms in one hotel
seg App | room 1 | blue
seg App | room 2 | blue
seg App | room 3 | blue
row  
seg One kernel for all | starts in less than a second | green
row Virtual machines: own houses
seg App + own kernel | house 1 | orange
seg App + own kernel | house 2 | orange
```

:::tip[First visit?]
Read [Containers in plain words](#containers-in-plain-words) and [Namespaces](#namespaces-what-a-process-can-see). Then do [Build a container by hand](#build-a-container-by-hand), even if you do not understand every line. It is the best moment of this page.
:::

## Why this matters

A container cannot reach its database. It has no shell, no `ping` and no `ss`. The usual tools do not
work, and somebody suggests to restart everything. A colleague types one command on the host, and sees the
network of the container with the normal tools of the host. This is possible because **a container is only a
normal Linux process with a limited view**. When you have built one by hand, no container is a secret any more.

## Objectives

After this page you can:

- explain what a container is made of, in three sentences
- name the namespaces and say what each one hides
- explain image layers with an overlay
- start a container without Docker
- look into any running container from the host, even without a shell in it
- say how a container differs from a virtual machine, and what follows for security

- explain what KVM, QEMU and libvirt do, and manage a virtual machine with `virsh`

## Prerequisites

- [Processes](/linux/05-processes/), [Networking tools](/linux/11-networking/) and [Control groups](/linux/15-cgroups/)
- Capabilities from [Users and permissions](/linux/03-permissions/)

## Mental model

```mermaid
flowchart TB
  subgraph H["Host: one kernel"]
    P["Normal process<br/>sleep, PID 6359"]
    subgraph L[What makes it a container]
      N["Namespaces<br/>what it can SEE"]
      C["Control group<br/>how much it can USE"]
      O["Overlay and pivot_root<br/>which FILES it has"]
      S["Capabilities, seccomp, AppArmor<br/>what it may DO"]
    end
  end
  P --- L
```

There is no object "container" in the kernel. Docker, containerd and Podman only combine these four parts and
start a process in them.

| | Container | Virtual machine |
| --- | --- | --- |
| Kernel | The one of the host | Its own |
| Start | Milliseconds | Seconds |
| The wall between two of them | The kernel | The processor and the hypervisor |
| A bug in the kernel | Can open the way to the host | Affects only this machine |

## In depth

### Containers in plain words

A house and a hotel room. In a house (a virtual machine), you have your own heating, your own electricity meter and your own foundation. In a hotel room (a container), you have your own door, your own bed and your own bathroom, and you do not see the other guests. But the heating and the foundation are shared by all.

The hotel needs four things to make this work:

| In the hotel | In Linux | If it is missing |
| --- | --- | --- |
| Walls: you do not see the others | **Namespaces** | You see all processes of the host |
| "At most 200 liters of hot water per room" | **Control group** | One guest uses everything |
| Furniture that is the same in each room, plus what you bring | **Overlay filesystem** | Each container needs a full copy |
| House rules: no fire, no drilling | **Capabilities, seccomp, AppArmor** | One guest can damage the building |

The shared foundation is the kernel. It is the reason why containers start so fast, and also why a hole in the kernel concerns all guests.


### Namespaces: what a process can see

A **namespace** is a private copy of one part of the system. Every process is in one of each kind:

```console
$ ls -l /proc/self/ns
cgroup -> cgroup:[4026531835]
ipc -> ipc:[4026531839]
mnt -> mnt:[4026531832]
net -> net:[4026531833]
pid -> pid:[4026531836]
time -> time:[4026531834]
user -> user:[4026531837]
uts -> uts:[4026531838]
```

The number is the name of the namespace. **Two processes with the same number share this view.** This is the
most useful fact of this page.

| Namespace | Private part |
| --- | --- |
| `mnt` | Mounted filesystems |
| `pid` | Process numbers. The first process has PID 1 |
| `net` | Interfaces, addresses, routes, firewall rules, ports |
| `uts` | Host name |
| `ipc` | Shared memory and message queues |
| `user` | User numbers. Root inside can be a normal user outside |
| `cgroup` | The view of the control groups |
| `time` | Time since the start of the system |

| Word | Meaning |
| --- | --- |
| `/proc/self/ns` | The namespaces of the process that asks. For another one, use `/proc/PID/ns` |
| `net:[4026531833]` | The kind and the number |

So "is my program in the same network as nginx?" is one comparison: `sudo readlink /proc/PID1/ns/net /proc/PID2/ns/net`.

`unshare` starts a program in new namespaces. Try the smallest one first, the host name:

```console
$ sudo unshare --uts bash
# hostname box
# hostname
box
# exit
$ hostname
lab
```

1. `unshare --uts` gave the new bash its own host name.
2. We changed it there.
3. The host still has its old name.

(`#` is the prompt of root.)

Now processes:

```console
$ sudo unshare --pid --fork --mount-proc bash
# ps
    PID TTY          TIME CMD
      1 pts/0    00:00:00 bash
      8 pts/0    00:00:00 ps
```

`--fork` is needed because only **children** enter the new PID namespace. `--mount-proc` mounts a new `/proc`,
because `ps` reads from there. Without it, `ps` would still show all processes of the host.

### Words around containers

If you have never used a container tool, you need these words:

| Word | Meaning |
| --- | --- |
| **Image** | A package with all files that a program needs, down to `/bin` and the libraries. It is only read |
| **Container** | A running process that sees the files of an image. From one image, you can start many |
| **Dockerfile** | The recipe for an image, a text file |
| **Build** | Follow the recipe and create the image |
| **Registry** | A server with images, such as Docker Hub. `push` uploads and `pull` downloads |
| **Tag** | The part after the colon: `nginx:1.28`. A label for a version. `latest` is only a normal word, not a promise |
| **Volume** | A directory of the host that is mounted into the container. The data in it survives |

A small Dockerfile:

```text
FROM python:3.14-slim
COPY app.py /app/
CMD ["python3", "/app/app.py"]
```

`FROM` is the image to start with. `COPY` puts a file into it. `RUN` (not used here) runs a command while the image is built, and keeps the changed files. Each such step makes a new layer. `CMD` is the program that will be PID 1. And the most important commands:

```bash
docker build -t myapp:1.0 .                          # build from the Dockerfile in this directory
docker run -d --name web -p 8080:80 -v /srv/data:/data myapp:1.0
docker ps                                            # what runs? -a: also what has ended
docker logs web                                      # what has it printed?
docker exec -it web sh                               # a shell inside
docker stop web && docker rm web                     # end it and delete it
```

`-d` means in the background. `-p 8080:80` leads port 8080 of the host to port 80 inside. `-v` mounts the directory `/srv/data` of the host as `/data`. With `:ro` at the end (`-v /srv/data:/data:ro`), the container can only read it. `-it` gives you a terminal. To delete an image, use `docker rmi myapp:1.0`. Podman has the same commands. (Docker is not used in the lab of this page. We build the container by hand, so that you see what these commands do inside.)

#### More words and options

**Tag or digest?** `nginx:1.28` is a **tag**. The maker can stick it on another image tomorrow. A **digest** such as `nginx@sha256:4c1c...` is calculated from the content. It always means exactly the same image. For a server, a digest is safer.

**Where does the data live?**

| Form | Meaning |
| --- | --- |
| `-v dbdata:/var/lib/mysql` | A **volume**. It has a name, and Docker cares for it, under `/var/lib/docker/volumes` |
| `-v /srv/db:/var/lib/mysql` | A **bind mount**. A directory of the host that you choose and care for |

A trap: do not mount a **single file**. Many editors save a new file and rename it. The container still holds the old inode and never sees the change. Mount the directory.

**Two lines for the start.** In a Dockerfile, `ENTRYPOINT` is the fixed program, and `CMD` holds its usual arguments:

```dockerfile
ENTRYPOINT ["ping"]
CMD ["-c", "3", "localhost"]
```

`docker run my-ping` pings `localhost` three times. `docker run my-ping -c 1 web1` replaces only the `CMD`: it runs `ping -c 1 web1`.

**Options for `docker run`:**

| Option | Effect |
| --- | --- |
| `--rm` | Delete the container when it ends |
| `-i` | Keep the input open |
| `-t` | Give it a terminal. Together, `-it`, you get a shell that you can use |
| `--restart no` | Never start again. The default |
| `--restart on-failure` | Only after an exit code that is not 0 |
| `--restart always` | Always, and also after a restart of Docker, even if you had stopped it by hand |
| `--restart unless-stopped` | The same, but what you stopped by hand stays stopped |

**Docker or Podman?** With Docker, you talk to a service that runs all the time as root, `dockerd`. Podman has no such service: it starts the container directly, as a child of **you**. The commands are almost the same.

**Practise Linux in a container?** For commands and packages, yes. But images are small: often there are no manual pages, no `ping`, and no systemd. The only first process is the command you started, so `systemctl` fails. For services, boot, kernel and disks, take a virtual machine.

**Read the name of an image.** `registry.example.com:5000/shop/web:2.1` has four parts:

| Part | If it is missing |
| --- | --- |
| `registry.example.com:5000`: the server | `docker.io`, the Docker Hub |
| `shop`: the owner or project | `library`, the official images |
| `web`: the name | Must be there |
| `2.1`: the tag | `latest`. This is only a word. It does not mean "the newest" |

So `nginx` is really `docker.io/library/nginx:latest`.

**To a server without internet.** Pack the image into a file, copy the file, and unpack it:

```bash
docker save -o app.tar app:2.1
docker load -i app.tar          # on the other server
```

`docker export` is something else. It writes the files of a **container** into one flat archive. The layers and the settings (`ENTRYPOINT`, `ENV`, `USER`) are lost.

**What must not get into the image.** `COPY . .` takes everything, also `.git` and your `.env` with passwords. Write such names into the file `.dockerignore`, one in each line:

```text
.git
node_modules
.env
*.key
```

They are not even sent to the build. This also makes it faster. **These lines count only for the top directory.** `app/.env` would still get in. For all directories, write `**/` in front: `**/.env`, `**/*.key`, `**/node_modules`.

**`run`, `start`, `exec`, `cp`:**

| Command | Works with | Does |
| --- | --- | --- |
| `docker run IMAGE` | An image | Makes a **new** container each time |
| `docker start NAME` | A container that has ended | Starts the same one again |
| `docker exec NAME CMD` | A container that is **running** | One more command inside |
| `docker cp NAME:/out/report.csv .` | Both | Copies files out, or in |
| `docker pause NAME` | A running one | Freezes all its processes. They keep their memory and get no CPU. `unpause` lets them go on |
| `docker diff NAME` | Both | What has changed compared with the image? `A` added, `C` changed, `D` deleted |

`The container name "/web" is already in use`: an old container with this name still exists. Use `docker start web`, or remove it first with `docker rm web`.

**The container ends at once.** Ask in this order:

1. `docker logs web`: what did it say?
2. `docker inspect web`: in the part `State` you find `ExitCode`, `OOMKilled` and `Error`.
3. `docker run -it --rm --entrypoint sh myapp:1.0`: a shell in the same image, instead of its program. Look around and start the program by hand.

**The exit code of `docker run`:**

| Code | Who failed? |
| --- | --- |
| 125 | Docker itself, for example a wrong option, or the name is in use |
| 126 | The command was found but cannot be executed |
| 127 | The command was not found in the image |
| Others | This is the code of your program |

**`HEALTHCHECK`.** "It runs" does not mean "it works". A line in the Dockerfile tests it regularly:

```dockerfile
HEALTHCHECK --interval=30s CMD curl -f http://localhost/health || exit 1
```

(The image must contain `curl` for this line.) `docker ps` then shows `(healthy)` or `(unhealthy)`. But Docker alone only **shows** it. The restart rule reacts only when the main process ends.

**A database dies with `Bus error`.** `/dev/shm` is memory that processes share, and Docker gives only 64 MB. `docker run --shm-size=2g` gives more.

*We did not run the Docker commands of this part.*

**Bring your image to a registry.** `push` needs a name with the address of the registry, so give the image a second name first:

```bash
docker login registry.example.com
docker tag myapp:1.0 registry.example.com/shop/myapp:1.0
docker push registry.example.com/shop/myapp:1.0
docker pull registry.example.com/shop/myapp:1.0        # on another machine
docker image ls                                        # which images are here?
```

**Values for the program.** `-e LEVEL=debug` sets an environment variable, and `--env-file app.env` reads many from a file. `docker inspect web` prints everything about a container, and `-f` picks one value: `docker inspect -f '{{.State.Status}}' web`. `docker stats` shows CPU and memory of all containers, like `top`.

**Clean up:**

| Command | Deletes |
| --- | --- |
| `docker container prune` | All containers that have ended |
| `docker image prune -a` | All images that no container uses |
| `docker volume prune` | Unused volumes **without a name**. With `-a`, also those with a name. **There may be data in them!** Podman takes all unused volumes, also without `-a` |
| `docker system prune` | Ended containers, unused networks, and leftovers of builds |

**The same with Podman.** Nearly every command is the same: write `podman` in place of `docker`. We tried this with a tiny image of our own, which contains only a small web server:

```console
$ sudo podman run -d --name web -p 8080:80 -e LEVEL=debug localhost/mini:1
394385db25ec616507c3eb9994d7bf5d3c7387adb2717c6f4746f162cd9a979e
$ sudo podman ps
CONTAINER ID  IMAGE             COMMAND               CREATED        STATUS        PORTS                 NAMES
394385db25ec  localhost/mini:1  httpd -f -p 80 -h...  3 seconds ago  Up 2 seconds  0.0.0.0:8080->80/tcp  web
$ curl localhost:8080
Hello from the container
$ sudo podman exec web env
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
container=podman
LEVEL=debug
HOME=
$ sudo podman inspect -f '{{.State.Status}}' web
running
```

`0.0.0.0:8080->80/tcp` means: port 8080 on all addresses of the host leads to port 80 of the container. The variable `LEVEL` has arrived inside.

`sudo podman stats --no-stream` prints one table and ends. Our small server used `262.1kB / 3.111GB` of memory: what it uses, and the limit. There was no limit, so this is the memory of the whole machine.

**Three more lines for the recipe:**

| Line | Meaning |
| --- | --- |
| `WORKDIR /app` | The current directory for **all** later lines. `RUN cd /app` is forgotten after its own step |
| `COPY --chown=app:app . /app` | Copy, and set the owner at the same time. `RUN chown -R` in a later step would store every file a second time |
| `ADD` | Like `COPY`, but it also unpacks archives and loads from the internet. So take `COPY` for your own files, and nothing surprising happens |

**Several containers together: Docker Compose.** Nobody wants to type five long `docker run` lines. The file `compose.yaml` describes all services, networks and volumes:

```yaml
services:
  web:
    image: nginx:1.28
    ports: ["8080:80"]
  db:
    image: postgres:18
    environment:
      POSTGRES_PASSWORD: example-only
    volumes: ["dbdata:/var/lib/postgresql"]
volumes:
  dbdata:
```

| Command | What it does |
| --- | --- |
| `docker compose up -d` | Make and start everything, in the background |
| `docker compose down` | Stop, and remove the containers and networks. **The volumes stay** |
| `docker compose down -v` | Also delete the volumes, **with all data** |

Inside of this network, `web` reaches the database simply under the name `db`.

**Useful options of `docker logs`:** `--since 10m` (only the last ten minutes), `--tail 50` (only the last 50 lines), `-t` (with the time), `-f` (go on reading).

**More memory without a new container:** `docker update --memory 1g --memory-swap 1g web`.

*We did not run the commands of this part.*

### Layers: which files it has

```scene
title The transparent sheet on the printed form
u file 0,0 "Your sheet" "writable"
i file 0,1.4 "Image" "never changes"
m eye 52,0.7 "What you see" "both together"
p gear 100,0.7 "Program"
step The program reads a file. Your sheet is empty, so it sees the image shining through. | i>m>p "read" blue | hi i
step It changes the file. The kernel first makes a copy on your sheet, and changes only the copy. | p>m>u "write" orange | hi u
step From now on, your copy covers the old one. **The image has not changed.** | u>m>p "read" green | hi u
step The container is deleted: the sheet goes into the bin. Everything that was only on it is gone. | u>m "gone" red | hi u
```

An image is a stack of read-only directories. The container gets one writable directory on top. The kernel
joins them with **overlayfs**:

```mermaid
flowchart TB
  M["merged: what the container sees"]
  U["upper: changes, writable"]
  L["lower: the image, read-only"]
  U --> M
  L --> M
```

Try it. First make a small "image" and the empty directories:

```bash
mkdir -p image/etc upper work root
echo 'from the image' > image/etc/motd
sudo mount -t overlay overlay -o lowerdir=image,upperdir=upper,workdir=work root
echo changed | sudo tee root/etc/motd       # change the file through the container's view
```

| Option | Meaning |
| --- | --- |
| `lowerdir=image` | The read-only layer. Several with `:` between them, the top one first |
| `upperdir=upper` | Here go all changes |
| `workdir=work` | An empty directory that the kernel needs for its work. It must be on the same filesystem as `upper` |
| `root` | Where the result appears |

Think of a printed form with a transparent sheet on top. You write on the sheet. From above, it looks as if the form had changed. Take the sheet away, and the form is clean again.

What happens when a program in the container changes `/etc/motd`?

1. It opens the file. The kernel finds it in the image, the lower layer.
2. Before the first write, the kernel copies the **whole file** to the upper layer. This is called "copy up".
3. The change goes to the copy. The image stays as it was.

We checked it after the change:

```console
$ cat image/etc/motd
from the image
$ cat upper/etc/motd
changed
```

Three facts about containers follow from this:

- A hundred containers can use one image, and need its space only once.
- When you delete a container, its upper layer is deleted. Data must be in a volume.
- When you delete a file in a later step of an image, it is only hidden. The image does not get smaller, and a **secret that you deleted is still there**.

```guess
? Step 3 of a Dockerfile copies a password file. Step 4 deletes it. Is the password in the finished image?
+ Yes
- No, it was deleted
- Only for root
! Each step is a sheet on top. "Deleted" only means: on the upper sheet it says "please do not look". Whoever lifts the sheet reads the password. This has already become expensive for many companies.
```

**How do images stay small?** Each step of a Dockerfile makes a layer, and a layer never forgets. This image contains the 500 MB, although the last step deletes them:

```text
RUN curl -fsSLo /tmp/big.tar.gz https://example.com/big.tar.gz
RUN tar -xf /tmp/big.tar.gz -C /opt
RUN rm /tmp/big.tar.gz
```

The third layer only puts a mark on the file: "do not show this". Two better ways:

1. **Fetch, use and delete in one step.** What is gone at the end of the step never gets into a layer:

   ```text
   RUN curl -fsSLo /tmp/big.tar.gz https://example.com/big.tar.gz \
    && tar -xf /tmp/big.tar.gz -C /opt \
    && rm /tmp/big.tar.gz
   ```

2. **Build in one image, deliver in another** (multi-stage build). The compiler stays behind:

   ```text
   FROM golang:1.26 AS build
   COPY . /src
   RUN cd /src && CGO_ENABLED=0 go build -o /app

   FROM scratch
   COPY --from=build /app /app
   CMD ["/app"]
   ```

   `AS build` gives the first image a name, and `COPY --from=build` takes only the finished file. `scratch` is an empty image. `CGO_ENABLED=0` builds a static program, because there are no libraries in it.

Layers also save time. If a step and everything before it has not changed, Docker takes the old layer from its **cache**. So put what changes rarely at the top (install packages), and what changes often at the bottom (your code). `docker history IMAGE` shows the size of each layer.

**Who does what: dockerd, containerd, runc.** You type `docker run`, and four programs pass the work on:

| Program | In a restaurant | Job |
| --- | --- | --- |
| `docker` | The guest who orders | Only sends your wish to `dockerd` |
| `dockerd` | The waiter | Networks, volumes, building images, the API |
| `containerd` | The head cook | Fetches images, keeps the layers, starts and watches containers. Kubernetes talks to it directly, without `dockerd` |
| `runc` | A cook for one dish | Makes the namespaces and control groups, starts your program, and **ends** |

Between `containerd` and your program stays a small process, `containerd-shim`, one for each container. It is the parent of your program. So the program does not hang on `dockerd`: with `"live-restore": true` in `/etc/docker/daemon.json`, you can update and restart `dockerd`, and the containers go on. In the end, only the **kernel** runs the container. The programs above only prepare it.

**OCI** is the standard behind this. It says how an image looks and how it is started. So an image that was built with Docker also runs with Podman or in Kubernetes.

**How does a layer delete a file?** The lower layer cannot be changed. So the upper one puts a mark there: "this is gone". The mark is called a **whiteout**. In the upper directory it looks like a character device with the numbers 0, 0.

**Clean up.** `docker system df` shows the space for images, containers, volumes and the build cache. `docker system prune` removes stopped containers, unused networks, and images without a name.

**A secret in `ARG` is no secret.** Whoever has the image can read it with `docker history --no-trunc`. Give it only for one step. It then never lands in a layer:

```dockerfile
RUN --mount=type=secret,id=token cat /run/secrets/token | ./download.sh
```

Build with `docker build --secret id=token,src=token.txt .`

**`exec format error`.** The image was built on a new Mac (`arm64`), and the server has `amd64`. Build it for the server: `docker build --platform linux/amd64 .`

**`du` counts too much here.** Older installations keep the layers below `/var/lib/docker/overlay2`. A new installation of Docker 29 or later keeps them below `/var/lib/containerd`. While containers run, their joined directories (`merged`, or `rootfs` below `/run/containerd`) show the files of the layers a second time. `df` says the truth. **Never delete anything there by hand.** Several containers share the layers, and Docker still has them in its lists. `docker system df` shows what uses the space, and `docker system prune` cleans up.

**Files that are mounted one by one.** `/etc/hosts`, `/etc/hostname` and `/etc/resolv.conf` come from outside. That is why `sed -i` on them fails with `Device or resource busy`.

### Build a container by hand

```boxes
title Your building plan: four steps, no magic
row
seg 1 Files | image + sheet | blue
seg 2 Limits | a cgroup | orange
seg 3 View | unshare | green
seg 4 Network | a cable | purple
```

The lab contains the script [`lab-box`](https://github.com/prasaisushant/learn/blob/main/labs/linux/24-containers/lab-box). This is its core, without the checks for errors. `$base/image` contains a tiny system with only **busybox**: one program that contains small versions of `sh`, `ls`, `ps` and a hundred more.

**1. Files:** the image below, a writable layer above.

```bash
mount -t overlay overlay -o "lowerdir=$base/image,upperdir=$base/upper,workdir=$base/work" "$root"
```

**2. Limits:** a new directory is a new control group.

```bash
mkdir -p /sys/fs/cgroup/lab-box
echo 50M > /sys/fs/cgroup/lab-box/memory.max
echo 20  > /sys/fs/cgroup/lab-box/pids.max
```

**3. View and new root:** a helper shell joins the group first. Everything that it starts afterwards is in the group too.

```bash
sh -c 'echo $$ > /sys/fs/cgroup/lab-box/cgroup.procs; exec "$@"' _ \
  unshare --mount --uts --ipc --net --pid --fork --propagation private \
  sh -c '
    hostname box
    mount --bind "$1" "$1"
    cd "$1"
    mkdir -p old
    pivot_root . old
    exec /bin/sh -c "mount -t proc proc /proc; umount -l /old; exec sleep 1000000"
  ' _ "$root" &
```

A detail that looks like magic: the `_`. The words after `sh -c '...'` become `$0`, `$1`, `$2` and so on inside the quotes. `_` only fills the place `$0`, which we do not need. So `$root` arrives as `$1`.

| Line | Why |
| --- | --- |
| `echo $$ > .../cgroup.procs` | `$$` is the PID of this shell. Writing it here moves the shell into the group |
| `exec "$@"` | Become the command that follows, without a new process |
| `unshare --mount ... --fork` | New namespaces, and a child in them |
| `--propagation private` | Our mounts must not appear on the host |
| `hostname box` | Changes only the name in the new UTS namespace |
| `mount --bind "$1" "$1"` | `pivot_root` demands that the new root is a mount of its own. This makes sure |
| `pivot_root . old` | This directory becomes `/`, and the old `/` is now at `/old` |
| `mount -t proc proc /proc` | A fresh `/proc` for the new PID namespace, so that `ps` works |
| `umount -l /old` | Take the files of the host away. Now they cannot be reached any more. `-l` does it even if something still uses them |
| `exec sleep 1000000` | The main program. It becomes PID 1 |

**4. Network:** a virtual cable, called a **veth pair**. One end stays on the host, and the other one goes into the network namespace.

```bash
ip link add labbox0 type veth peer name eth0 netns "$pid"
ip addr add 10.77.0.1/24 dev labbox0
ip link set labbox0 up
nsenter -t "$pid" -n ip addr add 10.77.0.2/24 dev eth0
nsenter -t "$pid" -n ip link set eth0 up
```

`$pid` is the number of `sleep` on the host. `nsenter -t PID -n` runs a command in the network namespace of this process.

That is a container. Let us use it:

```console
$ sudo lab-box start
Started. PID on the host: 6359
$ sudo lab-box exec sh -c 'hostname; ps; ls /; ping -c 1 10.77.0.1'
box
PID   USER     COMMAND
    1 0        sleep 1000000
    8 0        sh -c hostname; ps; ls /; ping -c 1 10.77.0.1
   10 0        {ps} sh -c hostname; ps; ls /; ping -c 1 10.77.0.1
bin
etc
old
proc
tmp
PING 10.77.0.1 (10.77.0.1): 56 data bytes
64 bytes from 10.77.0.1: seq=0 ttl=64 time=7.727 ms
```

It has its own name, its own processes, its own files and its own network. On the host, it is simply the
process 6359, `sleep 1000000`.

Two details of the output: `ps` of busybox prints other columns than the normal one, and `{ps}` means that the process is called `ps`, although its command line still shows the shell that started it. And `old` is still in the list of `ls /`, but it is only the empty directory where the old root was. `ls /old` shows nothing.

Why not the older `chroot`? It only changes where `/` begins. The old files are still mounted, and a process with
root rights can get out. After `pivot_root` and the `umount`, there is nothing to go back to.

### Look into a container from the host

```story
The container of the shop cannot reach the database. You want to look: no `ping`, no `ss`, no shell. Nothing is in there.
"Then we need a new image with tools," says the supplier. "In two days."
You need no image. You take **your own** tools and go through the wall: `nsenter`. Two minutes later, you write to the supplier which line in their configuration is wrong.
```

`nsenter` starts a program of the host in the namespaces of another process. You choose which ones:

```console
$ sudo nsenter -t 6359 -n ip addr show eth0
2: eth0@if6: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue ...
    inet 10.77.0.2/24 scope global eth0
```

`-t` is the target process and `-n` its network. We used `ip` of the **host**, because the files are still those of the host.
This solves the case of the supplier. It works with `ss`, `tcpdump`, `curl` and every other tool:

```bash
sudo nsenter -t PID -n ss -tlnp            # what listens in the container?
sudo nsenter -t PID -n tcpdump -ni eth0    # its traffic
sudo ls -l /proc/PID/root/etc/             # its files
sudo cat /proc/PID/environ | tr '\0' '\n'  # its environment
sudo nsenter -t PID -a                     # everything: a shell in the container, if it has one
```

How do you find the PID? *(The Docker and `crictl` commands come from their documentation. Our lab has no Docker.)*

| Runtime | Command |
| --- | --- |
| Docker | `docker inspect -f '{{.State.Pid}}' NAME` |
| containerd in Kubernetes | `sudo crictl inspect ID \| grep -m1 '"pid"'` |
| Any | `sudo lsns -t pid`, or `systemd-cgls` |

`sudo lsns` shows all namespaces of a machine:

```console
$ sudo lsns
        NS TYPE   NPROCS   PID USER COMMAND
4026531838 uts       149     1 root /usr/lib/systemd/systemd ...
4026532381 pid         1  6359 root sleep 1000000
4026532382 net         2  6353 root unshare --mount --uts --ipc ...
```

The columns are: `NS` the number of the namespace, `TYPE` its kind, `NPROCS` how many processes are in it, `PID` the first one of them, `USER` its owner, and `COMMAND` what it is. A line with a small `NPROCS` is often a container.

**Follow the output.** `docker logs web` shows everything so far. `docker logs -f web` stays and shows new lines, like `tail -f`.

**The log that fills the disk.** By default, Docker writes the output of each container into `/var/lib/docker/containers/ID/ID-json.log` and never rotates it. Set a limit in `/etc/docker/daemon.json`:

```json
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "3" } }
```

Then restart Docker: `sudo systemctl restart docker` (careful: this stops running containers, and only those with a restart policy such as `--restart always` start again by themselves. The setting `"live-restore": true` in the same file keeps them running). It counts only for containers that are created after that.

**Which mounts does it see?** `cat /proc/PID/mountinfo` shows the mounts as this process sees them. Does a new mount on the host appear in the container? This is called **propagation**: `shared` in both directions, `slave` only from the host into the container, `private` not at all.

**A second container with tools.** The image of your program has no `strace` and no `ps`. Start another one beside it, and let both see the same processes and the same network:

```bash
docker run -it --rm --pid container:api --network container:api --cap-add SYS_PTRACE IMAGE
```

In it, you find the files of the first one under `/proc/1/root/`. *We did not run it.*

### What a container does not hide

```console
$ sudo lab-box exec free -m
              total        used        free      shared  buff/cache   available
Mem:           2966         247        1277           5        1443        2547
```

The container may use 50 MB, but `free` shows the 2966 MB of the host. Reason: `/proc/meminfo` has no
namespace. A program that decides from it, for example "use half of the memory", uses too much and is killed.
The real limit is in the control group. From the host:

```console
$ cat /sys/fs/cgroup/lab-box/memory.max
52428800
$ cat /sys/fs/cgroup/lab-box/pids.current
2
```

Why 2, if the container has only one process? The second one is `unshare`, which waits outside for its child. It belongs to the group, but not to the PID namespace.

`memory.events` and `pids.events` in the same directory count how often a limit was reached. At the limit of `pids.max`,
no new process can start, and programs say `fork: Resource temporarily unavailable`.

The kernel version, the kernel settings and the clock are also those of the host.

### PID 1 has special duties

The first process in a PID namespace is PID 1 there. The kernel treats it differently:

- **Signals:** a signal without a handler is ignored for PID 1. A simple program as PID 1 does not react to `SIGTERM`. So `docker stop` waits 10 seconds and then kills it.
- **Zombies:** PID 1 gets all orphans and must collect them with `wait`. If it does not, zombies stay.
- **End:** when PID 1 ends, the kernel kills all others in the namespace.

Solutions: let the program handle `SIGTERM`. Start it with `exec`, so that no shell is between. Or use a small init
such as `tini` (`docker run --init`).

### Root inside, root outside?

```scene
title The number is what counts, not the name
a crown 0,0 "root inside" "uid 0"
b crown 100,0 "root outside" "uid 0"
c crown 0,1.5 "root inside" "uid 0"
d person 100,1.5 "normal user" "uid 1000"
step Normally, it is the **same** root. If it finds a hole in the wall, it is root on the whole machine. | a>b "breaks out" red | hi b
step With user namespaces, the kernel translates the number. Inside a king, outside only the normal user who started the container. | c>d "breaks out" orange | hi d
```

In our container, `id` shows `uid=0`. **It is the same root as on the host**, only with a smaller view. If it
finds a way out, it is root there. Several parts reduce the risk:

| Part | What it does |
| --- | --- |
| Capabilities | Docker removes most of them. Without `CAP_SYS_ADMIN`, no mounts |
| seccomp | A list of allowed system calls |
| AppArmor or SELinux | Rules for files and more, see [AppArmor and SELinux](/linux/14-mandatory-access/) |
| `no_new_privs` | Set-UID programs give no more rights |
| User namespace | Root inside is a normal user outside. This is called **rootless** |

```bash
grep -E 'CapEff|Seccomp:|NoNewPrivs|NSpid' /proc/PID/status
capsh --decode=00000000a80425fb
```

The second command translates the number after `CapEff` into names. This number is the default set of Docker:

```console
$ capsh --decode=00000000a80425fb
0x00000000a80425fb=cap_chown,cap_dac_override,cap_fowner,cap_fsetid,cap_kill,cap_setgid,cap_setuid,cap_setpcap,cap_net_bind_service,cap_net_raw,cap_sys_chroot,cap_mknod,cap_audit_write,cap_setfcap
```

If you see `000001ffffffffff` instead, it has all capabilities: a privileged container.

What do these names allow? This is the default set of Docker:

| Capability | Allows the process to |
| --- | --- |
| `cap_chown`, `cap_fowner` | Give files to another user, and change files as if it were their owner |
| `cap_dac_override` | Ignore the modes of files. DAC is the name for the normal permissions |
| `cap_fsetid` | Keep the set-UID mark when a file is changed |
| `cap_kill` | Send signals to processes of other users |
| `cap_setuid`, `cap_setgid` | Become another user or group. Servers use it to give up root |
| `cap_setpcap`, `cap_setfcap` | Pass capabilities on, and write them onto files |
| `cap_net_bind_service` | Use ports below 1024 |
| `cap_net_raw` | Build packets by hand, as `ping` does. Also useful for attacks inside the network |
| `cap_sys_chroot` | Call `chroot` |
| `cap_mknod` | Create device files |
| `cap_audit_write` | Write to the audit log |

All of them act only on what the container can see. A web application needs almost none. So the strict way is to take everything away and give back what is needed: `docker run --cap-drop ALL --cap-add NET_BIND_SERVICE ...`. The really dangerous ones are not in the list: `cap_sys_admin` (mount and much more), `cap_sys_ptrace` (look into other processes), `cap_sys_module` (load kernel modules) and `cap_net_admin`.

The other lines of the first command. First a normal process on the host, and then one in its own PID namespace:

```console
$ grep -E 'Seccomp:|NoNewPrivs|NSpid' /proc/self/status
NSpid:	41337
NoNewPrivs:	0
Seccomp:	0
$ sudo grep NSpid /proc/41342/status
NSpid:	41342	1
```

| Line | Values |
| --- | --- |
| `Seccomp` | `0`: no filter. `2`: a filter is active, normal for containers. `1`: an old strict mode, rare |
| `NoNewPrivs` | `1`: set-UID programs such as `sudo` give no more rights to this process |
| `NSpid` | Two numbers for a process in a container: first the PID on the host, then the PID inside |

If a program needs one more right, give it exactly this one: `docker run --cap-add NET_ADMIN`. For kernel settings of the
container's own network, `--sysctl NAME=VALUE` is enough.

A privileged container (`--privileged`) switches nearly all of this off.

**The options for a safer container.** Together, they make a strict start for a web application:

```bash
docker run -d --name web \
  --user 10001 --read-only --tmpfs /tmp \
  --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 200 --memory 512m \
  myapp:1.0
```

| Option | What it does |
| --- | --- |
| `--user 10001` | The program runs as this user number, not as root |
| `--read-only`, `--tmpfs /tmp` | The files of the image cannot be changed. Only `/tmp` can be written, and it is in memory |
| `--cap-drop ALL` | No capabilities at all |
| `--security-opt no-new-privileges` | Set-UID programs give no more rights. This is `NoNewPrivs` from above |
| `--pids-limit 200`, `--memory 512m` | A runaway program cannot fill the host with processes or use all its memory |

Two things that look harmless:

- **`--network host`** gives the container no network of its own. It uses the one of the host. It can then reach every service that listens only on `127.0.0.1` of the host, because it is the same `127.0.0.1`. Use it only for tools that must see the real network.
- **`-e DB_PASSWORD=secret`** is not secret. Everybody who may use Docker sees it with `docker inspect web`, and it is also in `/proc/PID/environ`. Better: put the password into a file, and mount it read-only.

**Is seccomp the reason?** A program in a container says `Operation not permitted`, although it runs as root and has the right capability. The filter of system calls may be guilty. The difference: a **capability** is a right ("may change the network"), and **seccomp** is a list of the questions that may be asked at all. If the question is not on the list, the kernel does not even look at the rights.

1. **Test it:** start the same container once with `--security-opt seccomp=unconfined`. If it works now, it was seccomp. Use this only for the test.
2. **Which call?** With `auditd`, `sudo ausearch -m SECCOMP -ts recent -i` shows it by name: `comm=mkdir ... syscall=mkdir`. Without `auditd`, there may be a line in the kernel log: `sudo journalctl -k -g type=1326`. 1326 is the number of this kind of message. There you see a number after `syscall=`, and `ausyscall NUMBER` prints its name. The standard filter of Docker often answers with an error and writes nothing. Then `strace` shows the call with `EPERM`.
3. **Repair:** take the standard profile of Docker (a JSON file), add this one call, and use it: `--security-opt seccomp=myprofile.json`. Do not use `--privileged`. It would open everything for one missing call.

*(The Docker commands in this section come from the documentation. They were not run here.)*

**The Docker socket is a key to the whole host.** `/var/run/docker.sock` is the file through which the command `docker` talks to the Docker service. The service runs as root and does what it is told. So whoever can write to this file can say: "start a container that sees `/` of the host and is root". For the same reason, a user in the group `docker` is as good as root. Never mount the socket or `/` of the host into a container that is not fully trusted.

**User namespaces: root inside, nobody outside.** A user namespace has a table that translates user numbers. `--user` creates one, and `--map-root-user` writes one line into the table: "0 inside is me outside". Look at it in `/proc/PID/uid_map`:

```console
$ unshare --user --map-root-user bash
# id
uid=0(root) gid=0(root) groups=0(root),65534(nogroup)
# cat /proc/self/uid_map
         0       1000          1
# touch /tmp/uu
# exit
$ ls -ln /tmp/uu
-rw-rw-r-- 1 1000 1000 0 Dec 23 04:47 /tmp/uu
```

The three columns are: the first number **inside**, the first number **outside**, and **how many** numbers in a row. So user 0 inside is user 1000 outside. The process thinks that it is root, but the file that it creates belongs to the normal user.

One number is not enough for a container with several users. For this, each user of the host has a range of numbers of their own, in `/etc/subuid` and `/etc/subgid`: `student:100000:65536` means 65536 numbers from 100000 on. Then user 0 inside is 1000 outside, user 1 is 100000, and so on. Rootless Podman uses this.

On Ubuntu, a normal user cannot simply create a user namespace. For the example above, we had to allow it on our test machine first:

```console
$ unshare --user --map-root-user id
unshare: write failed /proc/self/uid_map: Operation not permitted
$ sudo sysctl kernel.apparmor_restrict_unprivileged_userns
kernel.apparmor_restrict_unprivileged_userns = 1
```

Ubuntu allows it only for programs with a suitable AppArmor profile, such as Podman from its packages. This reduces the
part of the kernel that attackers can reach. If a rootless tool that you installed by hand fails with this error, it
needs a profile. Do not turn the setting off for the whole machine.

**Not root at all.** The best answer is in the Dockerfile: `USER 10001`. All following steps and the program itself then run with this number.

**Podman without root.** Its images are in your home directory, in `~/.local/share/containers/storage`. Two things are special:

- **The owner of a mounted directory.** The user 33 in the container is, for example, 100032 on the host. `podman unshare chown 33:33 DIR` runs `chown` inside your own world of numbers and does the calculation for you. The ending `:U` at the volume (`-v ./data:/data:U`) does it at the start.
- **A container as a service.** Write a file `~/.config/containers/systemd/web.container`, a so-called **Quadlet**. systemd makes a service from it. With `loginctl enable-linger`, it runs when nobody is logged in.

**Find out what a program needs.** A seccomp profile can allow a call but write it down: the action `SCMP_ACT_LOG`. Run the program for a while, read the log, and build a tight profile from it.

**`dmesg: Operation not permitted`.** Reading the log of the kernel needs the capability `CAP_SYSLOG`, if `kernel.dmesg_restrict` is 1.

**The Docker socket with `:ro` is not safe.** `-v /var/run/docker.sock:/var/run/docker.sock:ro` protects only the file entry. The container can still **send requests** through the socket, for example "start a container with the whole disk of the host". Whoever reaches the socket is root on the host. Safer: no socket at all, or a small proxy that lets only reading requests through, or rootless Docker.

**What can "root" in a user namespace do?** Its rights count only for things that belong to its own namespace. So it may create more namespaces, set up its own network, and mount things inside. It may not mount a disk of the host. This is how a container without real root is built.

**Quadlet for the whole system.** The file, for example `web.container`, is in `/etc/containers/systemd/`. After `sudo systemctl daemon-reload`, there is a `web.service`. `systemctl enable` fails, because the unit is generated. You do not need it: the part `[Install]` with `WantedBy=multi-user.target` in your file makes it start at the boot.

A complete file, `/etc/containers/systemd/web.container`:

```ini
[Unit]
Description=Web page in a container

[Container]
Image=localhost/mini:1
PublishPort=8080:80
Volume=/srv/www:/www:ro
Environment=LEVEL=debug

[Service]
Restart=always

[Install]
WantedBy=multi-user.target
```

You know most parts from normal [units](/linux/07-systemd/). New is only `[Container]`. Its lines are the options of `podman run` with other names: `PublishPort` is `-p`, `Volume` is `-v`, and `Environment` is `-e`. On a system with SELinux, write `:ro,Z` at the volume, so that the files get the right label. We tried it:

```console
$ sudo systemctl daemon-reload
$ sudo systemctl start web
$ systemctl status web
● web.service - Web page in a container
     Loaded: loaded (/etc/containers/systemd/web.container; generated)
     Active: active (running) since Wed 2026-12-23 17:13:27 UTC; 4s ago
...
$ curl localhost:8080
From the host
$ sudo systemctl enable web
Failed to enable unit: Unit /run/systemd/generator/web.service is transient or generated
```

`generated` says that systemd made this unit from your file. The page came from `/srv/www` on the host. In `podman ps`, the container has the name `systemd-web`. If there is no `web.service` after `daemon-reload`, your file has a mistake, and `/usr/libexec/podman/quadlet -dryrun` says which one. The logs are where all logs are: `journalctl -u web`.

**Files that belong to `nobody`.** You are root inside, but some files belong to `nobody` (65534), and you may not touch them. Their real owner is a number of the host that has no partner in `uid_map`. The kernel shows all such numbers as 65534.

**Read `CapEff` without a tool.** The number is a row of switches, written in hexadecimal. Switch number 10 is `cap_net_bind_service`, and `0x400` means: only this switch is on. `capsh --decode=0000000000000400` does the work for you.

### How containers reach the network

```scene
title The way of a visitor into the container
i internet 0,0.6 "Visitor" "port 8080"
h server 36,0.6 "beans" "a NAT rule"
b switch 70,0.6 "Bridge" "docker0"
c box 100,0.6 "Container" "port 80"
i>h "8080" blue
h>b "80" green
b>c
```

```mermaid
flowchart LR
  subgraph C1[Container 1]
    e1[eth0]
  end
  subgraph C2[Container 2]
    e2[eth0]
  end
  e1 --- v1[veth] --- B[Bridge docker0]
  e2 --- v2[veth] --- B
  B -->|NAT| E[eth0 of the host] --> I[Network]
```

1. Each container has a veth pair. The ends on the host are connected to a **bridge**, a switch in software.
2. For the way out, the host replaces the address with its own (masquerade, see [Firewalls](/linux/13-firewalls/)).
3. `-p 8080:80` adds a rule that sends port 8080 of the host to port 80 of the container (DNAT).

In Kubernetes, all containers of a **Pod** share one network namespace. That is why they reach each other with
`localhost`, and why two of them cannot use the same port.

**The office is suddenly unreachable.** Docker uses `172.17.0.0/16` and more networks of this kind. If your company uses the same numbers, the server sends the packets to its own containers. Choose others in `/etc/docker/daemon.json`, and restart Docker:

```json
{ "bip": "10.200.0.1/24", "default-address-pools": [ { "base": "10.201.0.0/16", "size": 24 } ] }
```

**Containers that know each other's names.** A web application needs its database. On the standard network, a container can reach another one only by its address, and this changes. Make a network of your own. In it, the **name** of a container works like a name in DNS:

```bash
docker network create shop
docker run -d --name db  --network shop -e POSTGRES_PASSWORD=CHANGE-ME postgres:18
docker run -d --name web --network shop -p 8080:80 myapp:1.0     # reaches the database as "db"
```

Without `POSTGRES_PASSWORD`, this image ends at once. The database has no `-p`, and this is right: only `web` must reach it, not the whole world.

| Command | What it does |
| --- | --- |
| `docker network ls` | All networks |
| `docker network inspect shop` | Who is in it, with which address |
| `docker network connect shop old` | Bring a running container into it. `disconnect` takes it out |
| `docker network rm shop` | Delete it, when it is empty |

**The kinds of networks:**

| Kind | In plain words |
| --- | --- |
| `bridge` | A switch in software on this host. The normal kind |
| `host` | No network of its own. The container uses the one of the host |
| `none` | No network at all |
| `overlay` | One network over several hosts |
| `macvlan` | The container gets its own MAC address and an address in your **real** network, like a machine on the same cable. The host itself cannot reach it. Many clouds and Wi-Fi networks do not allow it |
| `ipvlan` | The same, but all share the MAC address of the card. Good if the switch allows only one |

```bash
docker network create -d macvlan --subnet 10.0.5.0/24 --gateway 10.0.5.1 \
  --ip-range 10.0.5.192/27 -o parent=ens3 lan
```

`--ip-range` is the part of the network that Docker may give out, here 32 addresses. `parent` is the card of the host. Docker does not ask your DHCP server. So choose addresses that nobody else uses, and take them out of the range of the DHCP server. Otherwise two machines may get the same address.

*We did not run the commands with `docker` here, but we did the main part with Podman:* after `sudo podman network create shop`, and with two containers in this network, `sudo podman exec web wget -qO- http://db/` got the page of the other container by its name. `podman network inspect shop` showed the network `10.89.0.0/24` and `"dns_enabled": true`. This last value is the reason why the names work.

### Virtual machines on Linux: KVM, QEMU and libvirt

**In plain words:** containers are rooms in one house. They share the walls and the heating, which is the kernel. A **virtual machine** is a separate house on the same ground: it has its own kernel, and even its own (simulated) hardware. It needs more room and more time to start, but a fire in one house does not reach the other.

Most clouds and many company servers run on Linux as the **host** of virtual machines. A system inside is called a **guest**. Three parts work together:

| Part | Job |
| --- | --- |
| **KVM** | A module of the kernel. It uses special functions of the CPU, so that a guest runs at nearly full speed. Its door is the file `/dev/kvm` |
| **QEMU** | A normal program. It plays the hardware: disks, network cards, screen. **One virtual machine is one QEMU process** |
| **libvirt** | A service that manages all of this: it stores the settings of each machine, and starts and stops them. Its command is `virsh` |

**Can this machine be a host?**

```console
$ grep -cE 'vmx|svm' /proc/cpuinfo
2
$ sudo kvm-ok
INFO: /dev/kvm exists
KVM acceleration can be used
```

The first command counts the lines with these functions: `vmx` is Intel, and `svm` is AMD. 0 means no, or that it is switched off in the firmware. (On newer Intel CPUs each CPU has a second line, `vmx flags`, so you see twice the number of CPUs. Only "0 or not 0" counts.) `kvm-ok` is in the package `cpu-checker`. Without KVM, QEMU still works, but it must imitate every single instruction and is very slow.

**And is this machine itself a guest?**

```console
$ systemd-detect-virt
qemu
$ systemd-detect-virt -c
none
```

Without an option, it names the kind of virtual machine (`kvm`, `vmware`, `microsoft`, `amazon`), or `none` on real hardware. Our `qemu` means: a QEMU machine without the help of the CPU, so everything is imitated, slowly. `-c` asks only for containers. This is useful when numbers look strange: in a guest, `st` in `top` shows CPU time that the host gave to others.

**Create one.** We did this on our test machine, with an empty disk and no system on it, only to see the parts:

```bash
sudo apt install qemu-system-x86 qemu-utils libvirt-daemon-system virtinst
sudo qemu-img create -f qcow2 /var/lib/libvirt/images/lab1.qcow2 5G
sudo virt-install --name lab1 --memory 256 --vcpus 1 \
  --disk /var/lib/libvirt/images/lab1.qcow2 --import \
  --osinfo generic --network network=default --graphics none --noautoconsole
```

| Part | Meaning |
| --- | --- |
| `qemu-img create -f qcow2 FILE 5G` | A disk as a file. `qcow2` grows only when the guest writes. Ours had 5 GB for the guest and used 196 KB on the host |
| `--memory 256`, `--vcpus 1` | Memory in MB, and the number of CPUs |
| `--import` | Do not install anything. Start from this disk. For a new system, write `--cdrom ubuntu.iso` instead |
| `--osinfo generic` | Which system it will be, so that libvirt chooses fitting hardware. `virt-install --osinfo list` shows the names |
| `--network network=default` | The ready network of libvirt: a bridge `virbr0` with masquerade, as with Docker. The guest can go out, and nobody can come in |

**The file of the disk: qcow2 or raw?**

| | `raw` | `qcow2` |
| --- | --- | --- |
| What it is | A plain copy of a disk, byte for byte | A format with its own list of blocks |
| Space | Up to the full size | Grows only when data is written |
| Snapshots inside the file | No | Yes |
| Speed | A little faster | A little slower |
| Good for | Databases, LVM volumes, moving to other systems | Tests, and everything with snapshots |

`qemu-img info FILE` shows the format, and `qemu-img convert -O raw a.qcow2 a.raw` changes it.

**The commands for every day:**

```console
$ sudo virsh list --all
 Id   Name   State
----------------------
 1    lab1   running
$ sudo virsh domblklist lab1
 Target   Source
----------------------------------------------
 hda      /var/lib/libvirt/images/lab1.qcow2
$ sudo virsh snapshot-create-as lab1 before-update
Domain snapshot before-update created
```

| Command | What it does |
| --- | --- |
| `virsh list --all` | All machines. Without `--all`, only the running ones |
| `virsh start NAME`, `virsh shutdown NAME` | Start it, or **ask** the system inside to stop |
| `virsh destroy NAME` | Pull the plug. It sounds terrible, but it deletes nothing. The guest loses only what was not written yet |
| `virsh autostart NAME` | Start it together with the host |
| `virsh console NAME` | The serial console. Ctrl+] leaves it |
| `virsh dominfo NAME`, `virsh dumpxml NAME` | A summary, and all settings. `virsh edit NAME` changes them |
| `virsh snapshot-create-as NAME TEXT`, `snapshot-list`, `snapshot-revert` | Remember a state, list them, and go back. A snapshot lies on the same disk, so it is **not a backup** |
| `virsh undefine NAME --remove-all-storage` | **This** one deletes the machine and its disk |

**Look from the host.** Everything that you know about processes works here too:

```console
$ ps -C qemu-system-x86_64 -o pid,user:15,rss,args
    PID USER              RSS COMMAND
  45715 libvirt-qemu    39500 /usr/bin/qemu-system-x86_64 -name guest=lab1,debug-threads=on ...
$ systemd-cgls /machine.slice
CGroup /machine.slice:
└─machine-qemu\x2d2\x2dlab1.scope
  └─libvirt
    ├─45715 /usr/bin/qemu-system-x86_64 -name guest=lab1,debug-threads=on ...
    ├─vcpu0
    └─emulator
```

`vcpu0` and `emulator` are no processes. They are smaller groups that libvirt makes for the threads of the machine.

It runs as the user `libvirt-qemu`, in its own control group below `machine.slice`, and with its own AppArmor profile. So `top`, `MemoryMax=` and the OOM killer treat it like any other process. If a virtual machine "suddenly switched off", look for `oom` in the kernel log of the **host**. The messages of QEMU are in `/var/log/libvirt/qemu/NAME.log`, and the settings in `/etc/libvirt/qemu/NAME.xml`.

**Inside a guest,** the disks are often called `/dev/vda` and the modules begin with `virtio`. This is hardware that exists only in software and was made for guests, so it is much faster than an imitated real card. The **guest agent** (`qemu-guest-agent`) lets the host ask the guest, for example to write everything to disk before a snapshot.

| | Container | Virtual machine |
| --- | --- | --- |
| Kernel | Shared with the host | Its own |
| Starts in | Less than a second | Seconds to minutes |
| Separation | Good, but one bug in the kernel is enough | Strong |
| Other systems, own modules | No | Yes |
| Typical use | Many copies of one application | Different customers, other systems, a whole server |

#### More about virtual machines

**A CPU of the guest is a thread of the host.** The QEMU process has one thread for each virtual CPU. The scheduler of the host treats it like any other thread. So a guest with 8 CPUs on a host with 4 gets no 8 CPUs.

**`<domain type='kvm'>` or `'qemu'>`?** This is in the description of the machine (`virsh edit NAME`). `kvm` uses the help of the CPU. `qemu` imitates everything and is very slow. If a machine is surprisingly slow, look here.

**`virsh list` is empty, but the machine runs.** A normal user talks to a private collection, `qemu:///session`. The machines of the system are in the other one:

```bash
virsh -c qemu:///system list --all
```

`export LIBVIRT_DEFAULT_URI=qemu:///system` saves you the typing.

**A machine from a cloud image** needs a user and a key. `cloud-init` in the guest reads them at the first start:

```yaml
#cloud-config
users:
  - name: mia
    sudo: ALL=(ALL) NOPASSWD:ALL
    shell: /bin/bash
    ssh_authorized_keys: ["ssh-ed25519 AAAA... mia@laptop"]
```

Hand this file over with `virt-install ... --cloud-init user-data=user.yaml`. The other way is a small extra disk, which `cloud-localds seed.iso user.yaml` builds.

**Ten machines from one image.** `qcow2` can store only the difference to another image:

```bash
qemu-img create -f qcow2 -b base.qcow2 -F qcow2 vm1.qcow2
```

This takes a second and almost no space. But `base.qcow2` must **never** be changed or deleted from now on. All ten stand on it.

**Copy a machine.** Switch it off first. `virt-clone` gives the copy a new MAC address and a new UUID. `virt-sysprep -d COPY` removes what must not exist twice: the machine ID, the SSH host keys, old logs. **Never** use it on a running machine: it can destroy the disk. The other way, in the guest: `sudo cloud-init clean --logs --machine-id`. At the next start, cloud-init also makes new SSH host keys.

**A machine is `paused`, and nobody did it.** Usually the disk of the **host** is full. QEMU stops the guest before its data is damaged. `virsh domblkerror NAME` shows the reason. Make space, then `virsh resume NAME`.

**`virsh console` stays black.** The guest needs a login on its serial line: `sudo systemctl enable --now serial-getty@ttyS0`. For the messages of the kernel, add `console=ttyS0` to its line.

**An image from another system does not start.** The new machine must have the same firmware (BIOS or UEFI) and the same kind of disk connection (`virtio`, `sata`) as the old one: `virt-install --boot uefi --disk ...,bus=virtio`.

**Settings with a price:**

| Setting | Gain | Price |
| --- | --- | --- |
| CPU `host-passthrough` | All functions of the CPU, best speed | You can move the machine only to a host with the same CPU |
| CPU with a fixed name, such as `x86-64-v3` or `EPYC-Rome` | You can move it to every host that has at least these functions | It does not see newer functions, and loses a little speed. With different hosts, take the newest model that **all** of them know (`virsh hypervisor-cpu-baseline` finds it) |
| Disk cache `none` | Goes past the cache of the host | |
| Disk cache `writeback` | Uses the cache, but respects `fsync` of the guest | Some memory of the host |
| Disk cache `unsafe` | Very fast | Ignores `fsync`. After a power cut, the guest can be destroyed |

**Make an image smaller again.** Files that are deleted in the guest still take space on the host. Three things are necessary: `discard='unmap'` in the description of the disk, `sudo fstrim -av` in the guest, and a filesystem on the host that can free pieces inside a file (ext4 and XFS can).

**Move a running machine.** At a **live migration**, the memory is copied while the guest works. What changed in between is copied again, and again. At the end there is a very short pause for the rest. If the guest changes its memory faster than the network can copy, this never ends.

**A snapshot into a new file.** All new writes go into a second file, and the old one stays as it is. To keep the changes, melt both together: `virsh blockcommit NAME vda --active --pivot`. To throw them away, go back to the old file and delete the new one.

**`virsh shutdown`, and nothing happens.** The command only presses the power button of the guest (a signal called ACPI). The guest must hear it and react. It does not if it is still booting, if no program listens for the button, or if a service hangs while it stops. Look at its console: `virsh console web1`. `virsh destroy web1` pulls the plug.

**What happens to the guests when the host restarts?** The service `libvirt-guests` shuts them down first, or saves them. The settings are `ON_SHUTDOWN` and `ON_BOOT` in `/etc/default/libvirt-guests` (Red Hat: `/etc/sysconfig/libvirt-guests`). Without this service, it is like a power failure for them. Whether a guest starts together with the host is decided by `virsh autostart web1`.

**Freeze a guest for later.** `virsh managedsave web1` writes the memory of the guest to the disk and ends it. The next `virsh start web1` goes on at exactly the same place.

**You changed it with `virsh edit`, and the guest does not notice.** The command changes only the stored settings. They count when the guest is started new: `virsh shutdown`, wait, `virsh start`. A `reboot` **inside** the guest is not enough, because the same QEMU process goes on.

**One more disk for a running guest:**

```bash
sudo virsh attach-disk web1 /var/lib/libvirt/images/data.qcow2 vdb --subdriver qcow2 --persistent
```

`vdb` is the name in the guest. Without `--subdriver qcow2`, the file is treated as raw, and the guest sees a strange, small disk. Without `--persistent`, the disk is gone after the next power-off.

**A guest does not boot, and only one line in its `/etc/fstab` is wrong.** Switch the guest off, and repair the file from the host, with the package `libguestfs-tools`:

```bash
sudo virt-cat -d web1 /etc/fstab        # read
sudo virt-edit -d web1 /etc/fstab       # change
```

Never do this while the guest is running. Two systems that write to one disk destroy it.

**Virtual machines in a virtual machine.** This is *nested virtualization*. The outer host must allow it: the module option `nested=1` of `kvm_intel` or `kvm_amd`, and for the guest a CPU mode that shows the needed flag, such as `host-passthrough`. Then `/proc/cpuinfo` in the guest contains `vmx` or `svm`.

*We did not run the commands of this part.*

**Which network does a guest get?** libvirt knows several kinds:

| Kind | Who can reach the guest? |
| --- | --- |
| **NAT** (the network `default`) | The guest can go out. From outside, nobody comes in |
| **Isolated** (host-only) | Only the host and the other guests |
| **Routed** | Everybody, if the routers know the way to this network |
| **Bridged** | The guest is in the real network, like a machine of its own. The host needs a bridge such as `br0`, and then `--network bridge=br0` |

`virsh net-list --all` lists them, `virsh net-start default` starts one, `virsh net-autostart default` does it at each boot, and `virsh net-dumpxml default` shows the settings.

**More CPUs or memory for a guest:**

```bash
virsh setvcpus web1 4 --config --maximum  # first the maximum,
virsh setvcpus web1 4 --config          # then the number. Both from the next start
virsh setmem web1 4G --live             # now, up to the maximum
virsh setmaxmem web1 8G --config        # the maximum itself, from the next start
virsh domstats web1                     # what does it use?
```

`--live` counts now, `--config` for the next start. You can write both. The states in `virsh list --all` are `running`, `paused`, `shut off` and `crashed`.

**A larger disk.** Switch the guest off, and remove its snapshots. Then `qemu-img resize disk.qcow2 +10G`. In the guest, make the partition and the filesystem larger ([growpart](/linux/09-storage/#partitions), then `resize2fs` or `xfs_growfs`). While the guest runs, use `virsh blockresize web1 vda 50G` instead. Here you write the **new whole size**, not the extra, and always with the unit. **A smaller number than now cuts the disk and destroys data.** So look first with `virsh domblkinfo web1 vda`. (New versions of libvirt have the option `--extend`, which refuses to make a disk smaller.) Never use `--shrink` without a backup: what is behind the new end is lost.

**With windows.** `virt-manager` is the graphical program for all this. It can also manage a server far away: `virt-manager -c qemu+ssh://mia@host/system`. `virt-viewer web1` shows only the screen of one guest.

*We did not run this part.*

**Do a live migration.** Four conditions: both hosts reach the disk under the same path (or you add `--copy-storage-all`), a network with the same name exists on both, the CPU model fits both, and the target has enough memory. Then:

```bash
virsh migrate --live --persistent --undefinesource --verbose \
  web1 qemu+ssh://host2/system
```

| Part | Meaning |
| --- | --- |
| `--live` | The guest goes on working |
| `--persistent` | Store its description on the new host, so that it is still there after a restart |
| `--undefinesource` | Delete the description on the old host, so that nobody starts it twice |
| `qemu+ssh://host2/system` | The libvirt of `host2`, reached over SSH |

In a second window, `virsh domjobinfo web1` shows how much is left. *We did not run it, because it needs two hosts.*

**Which address has the guest?** `virsh domifaddr web1` looks into the list of the DHCP server of libvirt. With `--source agent`, it asks the guest itself.

**`Failed to get "write" lock`.** Somebody else has this disk image open: another guest, a second QEMU, or a tool such as `guestmount`. `sudo lsof IMAGE` finds them. Never switch the lock off. Two writers destroy the image.

**`CPU does not support x86-64-v3`.** Distributions build their programs for a certain age of CPUs. The levels are called `x86-64-v1` to `v4`. Red Hat 10 needs level 3. On an older CPU, or in a guest with an old CPU model, nothing starts. For a guest, choose the CPU model `host-passthrough`. On old hardware, stay on version 9, or take a distribution with a lower level.

**A real card only for one guest** (*PCI passthrough*). The firmware and the kernel need the IOMMU (VT-d or AMD-Vi). The driver `vfio-pci` takes the card away from the host. All cards of one IOMMU group must go together. A live migration is normally no longer possible.

## Worked example

**Problem:** the container `api` returns errors. Its log says "connection refused" for `db:5432`. The image
has no shell.

1. **Find the process:** `docker inspect -f '{{.State.Pid}}' api` prints 8120.
2. **Does the name work, and where does it point?** `sudo cat /proc/8120/root/etc/resolv.conf` shows `127.0.0.11`, the DNS server of Docker. This server knows the name `db`. `docker inspect db` says that its address is 172.18.0.5.
3. **Is there a route?** `sudo nsenter -t 8120 -n ip route` shows that 172.18.0.0/16 is on `eth0`. This is good.
4. **Test the port with a tool of the host:** `sudo nsenter -t 8120 -n nc -zv 172.18.0.5 5432` says "refused". So the packet arrives, and nobody listens there.
5. **Look at the other side:** with the PID of `db`, `sudo nsenter -t PID -n ss -tlnp` shows `127.0.0.1:5432`.
6. **Cause:** PostgreSQL listens only on its **own** localhost. In a container, this is a private one, and nobody else can reach it.
7. **Fix:** `listen_addresses = '*'` in its configuration, and access rules in `pg_hba.conf`.

"Refused" and "timeout" lead in different directions, as on the [networking page](/linux/11-networking/). Here, the only
new thing was `nsenter`.

*(This example is a description of the method. The commands were tested with the container from the lab, not with Docker.)*

## Demo lab

You need `sudo apt install busybox-static`. Files are in
[`labs/linux/24-containers`](https://github.com/prasaisushant/learn/tree/main/labs/linux/24-containers).

1. `sudo ./setup.sh`, then read `lab-box`. Find the four steps from above in it.
2. `sudo lab-box start`. Expected: `Started. PID on the host: ...`.
3. `sudo lab-box exec sh`. In it, run `ps`, `hostname`, `ls /` and `free -m`. Expected: PID 1 is `sleep 1000000`. Leave with `exit`.
4. On the host: `sudo ls -l /proc/$(cat /run/lab-box.pid)/ns` and `sudo ls -l /proc/self/ns`. Expected: `mnt`, `net`, `pid`, `uts` and `ipc` have other numbers, and `user` has the same.
5. `sudo nsenter -t $(cat /run/lab-box.pid) -n ip addr`. Expected: `10.77.0.2/24` on `eth0`.
6. Change `/etc/motd` in the container. Then compare `/var/lib/lab-box/image/etc/motd` and `/var/lib/lab-box/upper/etc/motd`. Expected: only the second one has your change.
7. `cat /sys/fs/cgroup/lab-box/pids.max`. Expected: 20.
8. `sudo lab-box stop`. At the end of all work, run `sudo ./teardown.sh`.

## Exercises

**Recall**

1. Which kernel parts make up a container?
2. Which namespace gives a container its own ports?
3. What happens to a file of the image when the container changes it?

**Apply**

4. Start a shell with its own network. Which interfaces does it have?
5. Show which ports are open in the container with host PID 4711, without using a program from the container.
6. Find out if two processes are in the same network namespace.

**Troubleshoot**

7. `docker stop` always needs 10 seconds. Why, and what helps?
8. A Java program in a container with a limit of 512 MB is killed at the start. The host has 64 GB. What is the probable cause?
9. You deleted a password file in the last line of a Dockerfile. A colleague still finds it in the image. Why?

**Design**

10. Customers may run their own code on your platform. Are containers enough?
11. A team asks for `--privileged` because a tool must change a network setting. What do you offer?
12. Where do the data, logs and configuration of a container belong?

<details>
<summary>Solutions</summary>

1. Namespaces, control groups, an overlay with a new root, and limits such as capabilities, seccomp and AppArmor.
2. The network namespace.
3. The kernel copies it to the upper layer, and the change goes there. The image stays the same.
4. `sudo unshare --net bash`, then `ip addr`. Only `lo`, and it is down.
5. `sudo nsenter -t 4711 -n ss -tln`
6. Compare `sudo readlink /proc/A/ns/net` and `sudo readlink /proc/B/ns/net`. The same number means the same namespace.
7. The program is PID 1 and does not handle `SIGTERM`, or a shell in front of it does not pass it on. Handle the signal, use `exec`, or start with `--init`.
8. It calculates its heap from the memory of the host. Set the heap, or use a version that reads the limit of the control group.
9. The earlier layer still contains it. The later one only hides it. Change the password, and use build secrets: `RUN --mount=type=secret,id=pw ...` shows the file to this one step only, and it gets into no layer. *(From the documentation, not run.)*
10. Not alone. They share the kernel, and one bug is enough. Give each customer a kernel of their own: a virtual machine, or a very small one that starts in a fraction of a second (Firecracker, Kata Containers). gVisor is another way: a program answers the system calls instead of the real kernel.
11. Only the needed capability, `--cap-add NET_ADMIN`. Better: do the change on the host, or with an allowed `--sysctl`.
12. Data in a volume or a database outside. Logs to standard output, where the runtime collects them. Configuration from the environment or mounted files, and secrets as secrets, not in the image.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "I cannot start any command in the container. A colleague got one to run for a moment,
and said that the network is dead too." There are two faults. Repair both without restarting the container.

<details>
<summary>Solution</summary>

1. `sudo lab-box exec sh -c 'ls /; ping -c 1 -W 2 10.77.0.1'` says `fork: retry: Resource temporarily unavailable`. No new process can be created. This is a limit, and not a lack of memory.
2. `cat /sys/fs/cgroup/lab-box/pids.max` shows 2, and `pids.events` counts the refused attempts in `max`.
3. `echo 20 | sudo tee /sys/fs/cgroup/lab-box/pids.max`. The first part of the command works now.
4. `ping` says `sendto: Network is unreachable`. Look from the host: `sudo nsenter -t $(cat /run/lab-box.pid) -n ip addr show eth0`. The address is there, but the word `UP` is missing.
5. `sudo nsenter -t $(cat /run/lab-box.pid) -n ip link set eth0 up`. `ping` works.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a container for the kernel?
- A small virtual machine
+ A normal process with its own namespaces and limits
- A special file
! There is no object "container" in the kernel.

? Which part decides how much memory a container may use?
- The network namespace
+ The control group
- The overlay
! Namespaces limit the view, and control groups limit the use.

? Type the command that starts a program in the namespaces of another process. Only its name.
= nsenter
! `unshare` creates new ones.

? Two processes have the same number in `/proc/PID/ns/net`. What does this mean?
+ They see the same interfaces and ports
- They have the same user
- They are in the same directory
! Containers of one Pod are an example.

? A container writes a file and is then deleted. Where is the file?
- In the image
+ It is gone, unless it was in a volume
- In `/tmp` of the host
! The upper layer is deleted with the container.

? `free` in a container with a limit of 1 GB shows 64 GB. Why?
- The limit does not work
+ `/proc/meminfo` shows the values of the host
- The container has swap
! Read `memory.max` of the control group.

? What happens when PID 1 of a container ends?
- Another process becomes PID 1
+ All other processes of the container are killed
- Nothing
! That is why the container "exits".

? Which file or link shows the root directory of process 4711 from the host? Type the path.
= /proc/4711/root
= /proc/4711/root/
! You can read its files there, also when the image has no shell.

? Root in a container without a user namespace is
- a normal user on the host
+ the same user 0 as on the host, with a smaller view
- the owner of the image
! Run programs as another user, or use rootless containers.

? Why do two containers of one Pod reach each other with `localhost`?
- They share the image
+ They share the network namespace
- They share the PID 1
! So they cannot both use the same port.
```

## Common mistakes

- **"A container is a light virtual machine."** It shares the kernel. This changes security, updates and debugging.
- **Restarting before looking.** With the container, its upper layer and its state are gone. Look with `nsenter` first.
- **Secrets in image layers.** Deleting later does not help.
- **`--privileged` as a quick fix.** Find the one capability that is missing.
- **Listening on `127.0.0.1`** in a container, and wondering why nobody can connect.
- **A shell as PID 1** that does not pass on signals.

## In production

- **Kubernetes** adds a `pause` process to each Pod. It holds the namespaces while your containers restart. `kubectl debug` starts a container with tools in the same namespaces, which is `nsenter` with permission checks.
- **The runtime** is a chain: kubelet, containerd, runc. `runc` does what our script did, and then ends.
- **Small images** without a shell have fewer bugs and give an attacker less. With `nsenter` you do not need the shell.
- **Kernel updates** are more important on container hosts, because the kernel is the wall.

## Oral questions

1. *What is a container?* Strong answer: a process, namespaces, control groups, overlay, security limits, one shared kernel. ([Mental model](#mental-model))
2. *What happens when you run `docker run`?* Strong answer: layers, overlay, namespaces, control group, `pivot_root`, network, then the program as PID 1. ([Build a container by hand](#build-a-container-by-hand))
3. *A container has no tools and cannot reach a service. How do you debug it?* Strong answer: PID, `nsenter -n`, tools of the host, both sides. ([Look into a container](#look-into-a-container-from-the-host))
4. *Why is PID 1 special?* Strong answer: signals, zombies, end of the namespace. ([PID 1](#pid-1-has-special-duties))
5. *Is root in a container dangerous?* Strong answer: same user, what limits it, `--privileged`, the socket, rootless. ([Root inside, root outside?](#root-inside-root-outside))

## Cheat sheet

| Task | Command |
| --- | --- |
| List namespaces | `sudo lsns` |
| Namespaces of a process | `sudo ls -l /proc/PID/ns` |
| New namespaces | `sudo unshare --pid --fork --mount-proc bash` |
| Tools of the host in the network of a container | `sudo nsenter -t PID -n COMMAND` |
| Files of a container | `sudo ls /proc/PID/root/` |
| PID with Docker | `docker inspect -f '{{.State.Pid}}' NAME` |
| Its control group | `cat /proc/PID/cgroup` |
| Its rights | `grep -E 'CapEff\|Seccomp\|NoNewPrivs' /proc/PID/status` |
| Can this machine run virtual machines? | `sudo kvm-ok` |
| Virtual machines | `sudo virsh list --all`, `sudo virsh start NAME` |

## Primary sources

- `man 7 namespaces`, `man 7 pid_namespaces`, `man 7 user_namespaces`, `man 7 capabilities`
- `man 1 unshare`, `man 1 nsenter`, `man 2 pivot_root`
- [Linux kernel: overlay filesystem](https://docs.kernel.org/filesystems/overlayfs.html)
- [OCI runtime specification](https://github.com/opencontainers/runtime-spec)

```next
You have built a container out of nothing. From now on, the word is not magic for you, but four commands.
Saturday, 3 pm. The queue goes to the door. Every payment takes **four seconds**. Lena checks the CPU: 3%. "The server is bored," she says. "So why is everything so slow?"
/linux/16-performance/ | Performance
```
