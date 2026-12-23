---
title: Containers from the inside
description: Build a container by hand from namespaces, an overlay and a control group, and learn to debug any container from the host.
sidebar:
  label: Containers from the inside
  order: 15.5
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0. No Docker is needed.*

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

### Layers: which files it has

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

```bash
sudo mount -t overlay overlay -o lowerdir=image,upperdir=upper,workdir=work root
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

### Build a container by hand

The lab contains the script [`lab-box`](https://github.com/prasaisushant/learn/blob/main/labs/linux/24-containers/lab-box)
with about 60 lines. It does this:

1. **Files:** mount the overlay from the image and an empty upper directory.
2. **Limits:** create a control group with 50 MB of memory and at most 20 processes.
3. **View:** start a shell with `unshare --mount --uts --ipc --net --pid --fork` in this group.
4. **New root:** `pivot_root . old` makes the overlay the new `/`. Then `umount -l /old` removes the old one. Now the files of the host cannot be reached any more.
5. **Network:** create a virtual cable, called a **veth pair**. One end stays on the host, and the other one goes into the network namespace.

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

Why not the older `chroot`? It only changes where `/` begins. The old files are still mounted, and a process with
root rights can get out. After `pivot_root` and the `umount`, there is nothing to go back to.

### Look into a container from the host

`nsenter` starts a program of the host in the namespaces of another process. You choose which ones:

```console
$ sudo nsenter -t 6359 -n ip addr show eth0
2: eth0@if6: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue ...
    inet 10.77.0.2/24 scope global eth0
```

`-t` is the target process and `-n` its network. We used `ip` of the **host**, because the files are still those of the host.
This solves the story at the top. It works with `ss`, `tcpdump`, `curl` and every other tool:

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

### What a container does not hide

```console
$ sudo lab-box exec free -m
              total        used        free      shared  buff/cache   available
Mem:           2966         247        1277           5        1443        2547
```

The columns in `lsns` are: `NS` the number of the namespace, `TYPE` its kind, `NPROCS` how many processes are in it, `PID` the first one of them, and `COMMAND` what it is. A line with a small `NPROCS` is often a container.

The container may use 50 MB, but `free` shows the 2966 MB of the host. Reason: `/proc/meminfo` has no
namespace. A program that decides from it, for example "use half of the memory", uses too much and is killed.
The real limit is in the control group. From the host:

```console
$ cat /sys/fs/cgroup/lab-box/memory.max
52428800
$ cat /sys/fs/cgroup/lab-box/pids.current
2
```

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

`Seccomp: 2` means that a filter is active. `NSpid` shows the number of the process outside and inside.

If a program needs one more right, give it exactly this one: `docker run --cap-add NET_ADMIN`. For kernel settings of the
container's own network, `--sysctl NAME=VALUE` is enough.

A privileged container (`--privileged`) switches nearly all of this off. A container with the Docker socket
or with `/` of the host as a volume has the host.

On Ubuntu, a normal user cannot simply create a user namespace:

```console
$ unshare --user --map-root-user id
unshare: write failed /proc/self/uid_map: Operation not permitted
$ sudo sysctl kernel.apparmor_restrict_unprivileged_userns
kernel.apparmor_restrict_unprivileged_userns = 1
```

Ubuntu allows it only for programs with a suitable AppArmor profile, such as Podman from its packages. This reduces the
part of the kernel that attackers can reach. If a rootless tool that you installed by hand fails with this error, it
needs a profile. Do not turn the setting off for the whole machine.

### How containers reach the network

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

1. `sudo ./setup.sh`, then read `lab-box`. Find the five steps from above in it.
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
9. The earlier layer still contains it. The later one only hides it. Change the password, and use build secrets.
10. Not alone. They share the kernel, and one bug is enough. Use virtual machines or small ones per customer, such as Firecracker or Kata, or gVisor.
11. Only the needed capability, `--cap-add NET_ADMIN`. Better: do the change on the host, or with an allowed `--sysctl`.
12. Data in a volume or a database outside. Logs to standard output, where the runtime collects them. Configuration from the environment or mounted files, and secrets as secrets, not in the image.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "I cannot start any command in the container. A colleague got one to run for a moment,
and said that the network is dead too." There are two faults. Repair both without restarting the container.

<details>
<summary>Solution</summary>

1. `sudo lab-box exec sh -c 'ls /'` says `fork: retry: Resource temporarily unavailable`. No new process can be created. This is a limit, and not a lack of memory.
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

## Primary sources

- `man 7 namespaces`, `man 7 pid_namespaces`, `man 7 user_namespaces`, `man 7 capabilities`
- `man 1 unshare`, `man 1 nsenter`, `man 2 pivot_root`
- [Linux kernel: overlay filesystem](https://docs.kernel.org/filesystems/overlayfs.html)
- [OCI runtime specification](https://github.com/opencontainers/runtime-spec)
