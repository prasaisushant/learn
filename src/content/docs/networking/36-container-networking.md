---
title: Virtual machines and container networking
description: Hypervisors, virtual switches, bridge, NAT and macvlan modes, how Docker networks work inside, published ports, DNS, and finding faults with nsenter.
sidebar:
  label: Containers and VMs
  order: 36
---

*Tested on Ubuntu 26.04.1 LTS with Docker 29.1.3.*

```story
"Start the new shop," says the programmer. "It is a container. `docker run`, finished."
You do it. It runs. You look from inside the server: the page is there. You look from your laptop: nothing. "But it runs!" says the programmer. "Yes," you say, "in its own little world."
```

```guess
? Two programs on the same computer both want port 80. Is that possible?
- Never
+ Yes, if each of them gets its own network, with its own address
- Only on weekends
! One address has only one port 80. Two addresses have two. Containers use exactly this.
```

## The basics first

### A house and a flat

You want to run several programs on one server, without them disturbing each other. There are two ways:

```cards
house | Virtual machine | A whole computer that exists only as software. Own system, own everything. Heavy, like an own **house**.
box | Container | Only a program with everything it needs. It shares the core of the system with the others. Light, like a **flat**.
```

A container starts in about a second, and a server can carry dozens of them.

### Each flat has its own network

You know the lab from these notes: with **namespaces**, you made five computers out of one. A container is exactly this. It gets its own small network with its own card and its own address. Inside, `localhost` means **the container**, and not the server!

```scene
title What Docker builds for you. You know every single part
a box 0,0 "shop" "172.17.0.2"
b box 0,1.4 "database" "172.17.0.3"
s switch 40,0.7 "docker0" "a switch in software"
h server 72,0.7 "The server" "NAT"
i internet 100,0.7 "World"
group "Inside one server" a,b,s,h
a -- s
b -- s
s -- h
h -- i
step The two containers talk over a small switch that exists only in software, a **bridge**. | a>s>b "hello, database" green | hi b
step The shop wants to get something from the internet. The server changes the sender, exactly like your router at home: **NAT**. | a>s>h>i "a download" | hi h
step Somebody from outside wants to reach the shop. As at home: there is no line in the book. **No.** | i>h "the shop?" red | hi h
step So you write a line: `-p 8080:80`. "Port 8080 on the server goes to port 80 of the shop." | i>h>s>a "port 8080" green | hi a
```

You see: **nothing here is new.** A switch, a router, NAT, port forwarding. Only small, and made of software.

### Read `-p 8080:80`

```boxes
title Always the outside first, then the inside
row
seg 8080 | outside: the port on the server | orange
seg : 80 | inside: the port in the container | blue
```

```guess
? The programmer started the shop **without** `-p`. He sees the page on the server at the container's address, but nobody else sees it. Why?
- The shop is broken
+ Nobody opened a door from outside to the container
! Containers can always go out, but nobody comes in by himself. Now you can solve the case from the beginning.
```

### Names instead of addresses

A container gets a new address when it is started again. So never write down the address. In an **own** Docker network, containers find each other **by name**: the shop simply calls `database`. Docker has a small phone book for this, a DNS of its own.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Kubernetes networks](/networking/37-kubernetes-networking/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

`docker run -p 8080:80 nginx`, and the web server is there. It looks like magic until it does not work: the container cannot reach the database, the name is not found, or worse: the database is suddenly open to the whole internet, although the firewall `ufw` says "deny".

There is no magic in it. A container network consists of four things that you know from this module: a **network namespace**, a **virtual cable**, a **bridge** and **NAT**. On this page you build it by hand, and after that, Docker has no secrets.

## Objectives

After this page you can:

- compare a virtual machine and a container
- explain the network modes of hypervisors: bridged, NAT, host-only
- build a container network by hand
- explain the networks of Docker, published ports and the built-in DNS
- find faults in container networks

## Prerequisites

- [Network devices](/networking/10-network-devices/): the bridge
- [NAT](/networking/23-nat/)
- [Firewalls](/networking/30-firewalls-and-acls/)

## Mental model

- A **virtual machine** is a **house on a rented plot**: own foundation, own pipes, own kernel. Complete, but heavy.
- A **container** is a **flat** in a house: own door, own bell, own letter box, but the foundation and the pipes (the kernel) are shared.

The network of a flat: a cable from the flat to a **switch in the cellar** (bridge), and at the street door one common address (NAT). If a flat wants to get visitors, the caretaker must have a note: "Who rings at 8080 wants to go to flat 2" (published port).

```mermaid
flowchart LR
  client["client<br/>203.0.113.10"] --- eth0
  subgraph host["host"]
    eth0["eth0<br/>203.0.113.50<br/>NAT: 8080 to .2:80"] --- br["bridge<br/>172.18.0.1"]
    br ---|"veth"| app["app<br/>172.18.0.2"]
    br ---|"veth"| db["db<br/>172.18.0.3"]
  end
```

## In depth

### Virtual machine or container

```boxes
title What is shared, and what is not
row Virtual machines
seg program + system | VM 1 | blue
seg program + system | VM 2 | green
row
seg the hypervisor | divides the hardware | gray
row Containers
seg program | 1 | blue
seg program | 2 | green
seg program | 3 | orange
seg program | 4 | purple
row
seg one common system (kernel) | shared by all | gray
```

| | Virtual machine | Container |
| --- | --- | --- |
| Has its own | **Kernel**, whole operating system | Only files, processes and **network** |
| Separated by | **Hypervisor** | Functions of the Linux kernel: namespaces (own view), cgroups (limit for CPU and memory) |
| Starts in | A minute | Under a second |
| Size | Gigabytes | Megabytes |
| Separation | Strong | Weaker |

**The hypervisor** divides one real computer between several virtual ones: processor cores (**vCPU**), memory, a file as a disk, a virtual network card (**vNIC**).

```mermaid
flowchart BT
  subgraph T1["Type 1: in the data centre"]
    direction BT
    h1["Hardware"] --> hy1["Hypervisor"]
    hy1 --> a1["VM 1"]
    hy1 --> a2["VM 2"]
  end
  subgraph T2["Type 2: on your laptop"]
    direction BT
    h2["Hardware"] --> os["Windows, macOS, Linux"]
    os --> hy2["Hypervisor program"]
    hy2 --> b1["VM"]
  end
```

**Hypervisor type 1** runs directly on the hardware: VMware ESXi, Hyper-V, Xen, KVM. For servers in real work: fast, nothing unnecessary in between. **Type 2** is a program on a normal system: VirtualBox, VMware Workstation. For tests and learning. The computer is the **host**, the virtual one the **guest**.

**What does a company win with virtual servers?** Ten servers that each do nothing for 95 % of the time can share **one** machine (**consolidation**). This saves power, space, cooling and hardware. Still, each one is separate: if one crashes, the others go on. A new server is ready in minutes. And you can move a running one to another host, repair the first, and nobody notices.

**Why virtual servers?** Before, one server did one thing and used 5 % of its power. Now 20 virtual ones share one machine. Each is separate: if one crashes, the others go on. A running one can move to another host. And before an update, you make a **snapshot** (the saved state) and can go back in one minute.

**What do people use virtual machines for?**

| Purpose | Example |
| --- | --- |
| **Sandbox** | Open a suspicious file. Snapshot before, network card on *host-only* or unplugged, no shared folders, go back to the snapshot afterwards |
| **Test and development** | Try an update first on a copy |
| **Old software** | A program that only runs on Windows 7. Without a network, or in an own VLAN |
| **Another system** | Linux on a Windows laptop |
| **Application virtualization** | Not a whole computer: only **one program** runs in its own cover or on a server, and appears on your desktop as if it were installed |
| **VDI** (virtual desktop infrastructure) | The **whole desktop** runs as a VM in the data centre. See below |

**What does the host need?**

| | Needed | Watch out |
| --- | --- | --- |
| **Processor** | Virtualization support: Intel **VT-x**, AMD **AMD-V** | Often switched **off in the BIOS/UEFI** (the settings of the computer itself; press a key such as F2 or Del right after switching on). Error: "VT-x is not available" |
| **Memory** | Sum of all guests plus the host. **Usually the first limit** | Too much given out: everything becomes slow |
| **Storage** | Space for each disk file, and a fast SSD (a disk made of memory chips, without moving parts) | Old snapshots grow and fill the disk |
| **Network** | Bridged, NAT or host-only, see the next part | |
| **Security** | Each guest needs its **own** updates and firewall, like a real computer. Update the hypervisor, too | **VM escape**: malware breaks out of the guest into the host. **VM sprawl**: forgotten machines that nobody updates |

**The machine is slow, but its own processor is not busy?** Look at **`st`** (steal) in `top`, inside the guest. It is the part of the time in which the machine wanted to calculate, but had to **wait** for the real processor, because the host has too many guests. Voice begins to stutter first. Cures: move guests to another host, reserve processor time, or give them fewer virtual processors.

**After going back to an old snapshot: "The trust relationship ... failed".** A Windows PC in a domain has its own password, and it changes about every 30 days. The old snapshot has the old one. Repair: `Test-ComputerSecureChannel -Repair` in PowerShell as administrator, or join the domain again. A snapshot is for the next hours, not for months, and it is no backup.

**The guest must fit the processor.** A hypervisor lets the guest work **directly** on the real processor. So a system for x86 does not run on a computer with an ARM processor. Three ways: take the ARM version of the system. Or **emulation** (QEMU): software translates each command, which works, but slowly. Or use a far x86 machine over the network.

**Small screen, slow mouse, no copy and paste between guest and host?** The **guest tools** are missing: VMware Tools, VirtualBox Guest Additions, or the *virtio* drivers with KVM. They bring drivers for the screen, mouse, clipboard and network card, and let the host shut the guest down cleanly.

**A disk that promises more than there is: thin provisioning.** Each of 20 machines gets a "100 GB" disk, but takes space only for what it really writes. So 20 fit on 1 TB, for a while. If the real disk is full, **all** machines stop at once. So set alarms at 75 and 85 %, delete old snapshots, and add space in time. **Thick** means: all the space is reserved at the beginning.

**Copied one machine, and now both behave strangely?** A copy is a twin with the same papers: same name, same fixed address, same MAC, same SSH host keys, and the same **machine-id** (a long number in `/etc/machine-id`, from which Linux also makes its name for DHCP). So two copies fight for one lease. The right way: a clean **template**. Empty `/etc/machine-id`, delete the host keys, let the hypervisor give a new MAC, and let **cloud-init** (a program that sets up a new machine at its first start) do the rest. On Windows, this cleaning is called **sysprep**.

**How do you notice two machines with one address?** If the MAC addresses differ, an ARP test shows two of them for one IP address, see [Ethernet and ARP](/networking/06-ethernet-and-arp/). If the copy also has the same MAC address, ARP shows only one. Then look at the switch, where this address jumps between two ports, or at the hypervisor.

**VDI:** on the desk stands only a small **thin client**. It shows the picture and sends keyboard and mouse. The desktop itself runs in your own data centre (*on-premises*) or in the cloud (**DaaS**, desktop as a service). Good: no data on a stolen laptop, a new desktop in minutes, access from everywhere. The price: **without a network, nobody works**, and high latency makes every click tough.

**Before you move 100 desktops:** each session needs a steady stream of pictures, about 0.2 to 2 Mbit/s, and more with video. Multiply by the number of people. Then test with a small group, measure, and plan a second line.

**A container** needs an **image**: a read-only template with the program and all that belongs to it. It lies in a **registry** (Docker Hub, or your own). A container is a running copy of it. From one image, you can start a hundred.

**`toomanyrequests`** when you load an image: public registries limit the downloads for each sender address. In an office behind NAT, everybody shares one. Log in with `docker login`, or run an own copy (*mirror*) in the company.

**Where do the data live?** Files that a program writes inside a container die with it: `docker rm`, and they are gone. What must stay belongs in a **volume**, a folder outside that is hung into the container: `docker run -v shopdata:/var/lib/postgresql/data postgres:17`. A new container with the same volume finds everything again.

**NFV** (network functions virtualization): routers, firewalls and load balancers as virtual machines or containers instead of boxes. Good: ready in minutes, copied and enlarged at once, no hardware to order. Bad: without special chips they are slower, and they share the host with others. If the host is overloaded, your firewall is slow.

### Networks of virtual machines

A **virtual switch** connects the guests and the real network card (called **uplink**).

| Mode | The guest | Reachable from outside |
| --- | --- | --- |
| **Bridged** | Gets an address in the real network, like a real computer | Yes |
| **NAT** | Private address, goes out through the host | Only with port forwarding |
| **Host-only** | Talks only with the host and other guests | No |

**Who gives the guest its address?** With **bridged**, the normal DHCP server of your network, because the guest is a member like all others. With **NAT** and **host-only**, a small DHCP server inside the hypervisor, from a private range of its own.

If guests are in different VLANs, the cable from the switch to the host is a **trunk**, and the virtual switch sets the tag (in VMware: port group with VLAN ID). The usual fault: "the VM has no network", and the VLAN is missing in the trunk of the real switch. And two machines on the **same** host in the same VLAN talk only inside the virtual switch. Your real switch, firewall and mirror port never see that.

The physical switch sees **many MAC addresses at one port**. Port security with `maximum 1` closes it.

### Build a container network by hand

The parts, and what the lab `36` does:

**1. A network namespace.** An own copy of everything in the network: interfaces, routes, firewall, ports. That is why two containers can both use port 80. (All "nodes" in the labs of this module are such namespaces.)

```console
$ sudo ip netns add app
```

**2. A virtual cable** (`veth`), always two ends. What goes in at one end comes out at the other. One end goes into the container:

```console
$ sudo ip link add eth0 netns app type veth peer name veth-app
```

**3. A bridge** as the switch for all containers of the host, with an address that is their gateway:

```console
$ sudo ip link add cni0 type bridge
$ sudo ip addr add 172.18.0.1/16 dev cni0
$ sudo ip link set cni0 up
$ sudo ip link set veth-app master cni0 up
```

The bridge, its address, switch it on, and plug in our end of the cable. **Now the inside of the container:**

```console
$ sudo ip netns exec app ip addr add 172.18.0.2/16 dev eth0
$ sudo ip netns exec app ip link set eth0 up
$ sudo ip netns exec app ip route add default via 172.18.0.1
```

`ip netns exec app COMMAND` runs the command in the namespace. An address, switch on, and the bridge as the gateway.

**4. NAT for the way out,** because nobody outside knows 172.18.0.0/16. **5. Destination NAT for the way in** (published port):

```text
iifname != "cni0" tcp dport 8080 dnat to 172.18.0.2:80
ip saddr 172.18.0.0/16 oifname != "cni0" masquerade
```

And `ip_forward` on the host. **That is all.** The bridge with its cables:

```console
$ bridge link
7: veth-app@eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master cni0 state forwarding priority 32 cost 2
8: veth-db@eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master cni0 state forwarding priority 32 cost 2
```

Number and name, other end after `@`, flags, MTU, member of bridge `cni0`, state and values of spanning tree. In the table of NAT you see a visitor from outside:

```console
tcp      6 117 TIME_WAIT src=203.0.113.10 dst=203.0.113.50 sport=41150 dport=8080 src=172.18.0.2 dst=203.0.113.10 sport=80 dport=41150 [ASSURED] mark=0 use=1
```

He asked 203.0.113.50:8080, and 172.18.0.2:80 answers.

### The networks of Docker

```console
$ docker network ls
NETWORK ID     NAME      DRIVER    SCOPE
e97f6e7f0a98   bridge    bridge    local
3c6103a4b0a7   host      host      local
9fc627571fe2   none      null      local
```

Number, name, kind, range (`local` = only this host). These three always exist.

| Driver | Meaning | Use |
| --- | --- | --- |
| **bridge** | As above | The normal case |
| **host** | **No** own network, uses that of the host. No `-p` needed or possible | Speed, monitoring |
| **none** | Only `lo` | Jobs without a network |
| **macvlan**, **ipvlan** | The container gets an address in the real network | Old programs that must be "real" |
| **overlay** | VXLAN over several hosts (Swarm) | Cluster |

**macvlan in detail.** An old program must have an own address in the company network, 10.1.0.0/24:

```bash
docker network create -d macvlan --subnet 10.1.0.0/24 --gateway 10.1.0.1 -o parent=eth0 lan
docker run -d --name old1 --network lan --ip 10.1.0.77 busybox:stable sleep 9999
```

`-d` kind; `--subnet`, `--gateway`: those of the **real** network; `-o parent=eth0`: over this card of the host; `lan`: a name. `--ip`: a free address that your DHCP server does not give out.

| | **macvlan** | **ipvlan** |
| --- | --- | --- |
| MAC address | Each container has its **own** | All share the one of the host |
| Fails with | Port security, Wi-Fi, most clouds: they allow only one MAC | DHCP by MAC address |

**The trap with both:** the **host itself** cannot reach these containers, and they cannot reach the host. All others in the network can. This is built in, not a fault.

### Always make your own network

If you have never used Docker: `docker run IMAGE` starts a container. The parts of the commands below:

| Part | Meaning |
| --- | --- |
| `-d` | In the background (detached) |
| `--name web` | A name, otherwise Docker invents one |
| `--network shop` | Plug it into this network |
| `-p 8080:80` | Publish a port, see below |
| `nginx:alpine` | Image `nginx` (a web server), version (**tag**) `alpine`, a small one. `busybox` is a tiny Linux with a few commands |
| `sleep 9999` | The command inside, in place of the normal one. A container lives as long as its command |
| `--rm`, `-it` | Delete it at the end; use your keyboard and screen. For short tests |

`docker ps` lists the running ones, `docker exec NAME COMMAND` runs a command inside, `docker logs NAME` shows the output, `docker rm -f NAME` stops and deletes it. More: [containers on Linux](/linux/24-containers/).

**A container is missing in the list?** `docker ps` shows only running ones. `docker ps -a` also shows the stopped ones, with their **exit code**: `Exited (0)` = finished normally, another number = an error. Then read `docker logs NAME`.

```console
$ docker network create shop
$ docker run -d --name web --network shop -p 8080:80 nginx:alpine
$ docker run -d --name db --network shop busybox:stable sleep 9999
$ docker run -d --name old busybox:stable sleep 9999
```

`old` has no `--network`, so it is in the default network called `bridge`. The difference:

```console
$ docker exec db nslookup web
Server:		127.0.0.11
Address:	127.0.0.11:53

Non-authoritative answer:
Name:	web
Address: 172.18.0.2
$ docker exec old nslookup web
Server:		10.0.2.3
Address:	10.0.2.3:53

** server can't find web: NXDOMAIN
```

(Shortened.) In an **own** network, Docker has a small DNS server at **127.0.0.11** that knows the containers **by name**. In the default network it does not exist. So: one own network for each application, and use **names**, never addresses, because these change at every start.

Containers in different networks cannot reach each other. That is a simple segmentation: `web` in `front` and `back`, `db` only in `back`.

```console
$ docker network connect back web
$ docker network inspect shop
```

`connect` plugs a second cable into a running container. `inspect` shows subnet, gateway and members. Docker Compose makes an own network for each project automatically.

**The database is started, but not ready.** With `depends_on`, Compose only waits until the other container has **started**. A database then still needs some seconds, and your program crashes. The right way: a test in the database container (`healthcheck`, for PostgreSQL the command `pg_isready`), and at your program `condition: service_healthy`. Also let the program try again, and set `restart: unless-stopped`.

### Published ports, and the trap

```console
$ docker ps --format 'table {{.Names}}\t{{.Ports}}'
NAMES     PORTS
priv      127.0.0.1:8081->80/tcp
old
db
web       0.0.0.0:8080->80/tcp, [::]:8080->80/tcp
```

| Option | Reachable from |
| --- | --- |
| Nothing | Only from the same Docker network (and the host) |
| **`-p 8080:80`** | **Everywhere**: `0.0.0.0` and `[::]` = all addresses of the host |
| **`-p 127.0.0.1:8080:80`** | Only from the host itself |
| `-p 8080:80/udp` | UDP |
| `-P` | All ports named with `EXPOSE` in the image, at random ports of the host |

**Left the host, right the container.** (`--format` chooses the columns: `{{.Names}}` is a field, `\t` a tabulator. Plain `docker ps` also shows number, image, command, age and state.) A **Dockerfile** is the recipe from which an image is made. The line `EXPOSE` in it opens nothing, it is only a note, which `-P` reads.

**The trap: published ports go past ufw.** Docker writes a DNAT rule. It works **before** the filter, and the packet is then not for the host any more (`input`), but is passed on (`forward`). ufw protects mainly `input`. The rules of Docker:

```console
$ sudo iptables -S DOCKER
-N DOCKER
-A DOCKER -d 172.17.0.3/32 ! -i docker0 -o docker0 -p tcp -m tcp --dport 80 -j ACCEPT
-A DOCKER -d 172.18.0.2/32 ! -i br-69844836ea2f -o br-69844836ea2f -p tcp -m tcp --dport 80 -j ACCEPT
-A DOCKER ! -i docker0 -o docker0 -j DROP
-A DOCKER ! -i br-69844836ea2f -o br-69844836ea2f -j DROP
```

`iptables` is the older command for the same firewall in the kernel that `nft` uses. `-S` prints the rules as commands. `-N DOCKER`: there is a chain with this name. `-A DOCKER`: a rule at its end.

| Part | Meaning |
| --- | --- |
| `-d` | Destination address |
| `! -i docker0` | **Not** in through this bridge (`!` = not) |
| `-o docker0` | Out through this bridge |
| `-p tcp -m tcp --dport 80` | Protocol TCP, test module for TCP, destination port 80 |
| `-j ACCEPT`, `-j DROP` | What happens |

The first two rules let packets to published ports pass. (172.17.0.3 is `priv`. That it is only reachable from 127.0.0.1 is not said here but in the DNAT rule before.) The last two: everything else from outside into the containers is dropped.

What to do:

1. **Do not publish** what nobody outside needs. A database never needs `-p`: `web` reaches it in the Docker network.
2. If only you need it: `127.0.0.1:`.
3. Own rules belong in the chain **`DOCKER-USER`**, which comes before those of Docker. "From outside, only 198.51.100.0/24" needs **two** rules:

   ```bash
   sudo iptables -I DOCKER-USER -i eth0 ! -s 198.51.100.0/24 -j DROP
   sudo iptables -I DOCKER-USER -i eth0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
   ```

   `-s` = address of the sender, `! -s` = every sender **except** this one. `-m conntrack --ctstate RELATED,ESTABLISHED` = the packet belongs to a connection that already exists, the same as `ct state established,related` in nftables.

   `-I` puts a rule **at the top**, so the second one stands above the first. It lets in the **answers**. If you forget it, your containers cannot load anything from the internet any more, because the answers also come from outside. `eth0` is the outer card of your host. If you name a port here, it is the one **of the container** (80, not 8080), because the DNAT has already happened. These rules are gone after a restart: put them into a service or a tool such as `iptables-persistent`.

**A network without a way out:** `docker network create --internal backstage`. Containers in it reach each other, but nothing outside. Good for a database.

**Three habits that keep a container a container:**

- **Know the image.** `latest` from an unknown maker is foreign code that can change every day. Take a known maker and a fixed version, and let a scanner check it.
- **No root inside.** If somebody breaks out of the container, he is root on the host at once. Start the program as a normal user (`--user 1000`).
- **Never give `/var/run/docker.sock` to a web container.** This file is the remote control of Docker. Whoever has it can start a container with the whole disk of the host: he **is** root.

### Inside the container

```console
$ docker exec db ip addr
2: eth0@if11: <BROADCAST,MULTICAST,UP,LOWER_UP,M-DOWN> mtu 1500 qdisc noqueue
    link/ether 2a:d9:b8:0b:3a:ce brd ff:ff:ff:ff:ff:ff
    inet 172.18.0.3/16 brd 172.18.255.255 scope global eth0
$ docker exec db ip route
default via 172.18.0.1 dev eth0
172.18.0.0/16 dev eth0 scope link  src 172.18.0.3
```

`eth0@if11`: the other end of the cable is interface number **11 on the host**. So you find the right `veth`: `ip link | grep ^11:`.

**`localhost` in a container is the container itself.** A program that looks for its database at `localhost:5432` finds nothing. Use the name of the other container. For a service on the host: `--add-host=host.docker.internal:host-gateway`, then `host.docker.internal`.

And the other way round: a program that listens on `127.0.0.1` **inside** the container cannot be reached by `-p`. It must listen on `0.0.0.0`. This is the most frequent fault of all.

### Look inside without tools

Many images have neither `ip` nor `curl`. Then go in **with the tools of the host**:

```console
$ pid=$(docker inspect -f '{{.State.Pid}}' web)
$ sudo nsenter -t $pid -n ss -tlnp
$ sudo nsenter -t $pid -n tcpdump -ni eth0
```

`docker inspect -f` prints one value, here the process number on the host. `nsenter -t PID -n`: go into the **n**etwork namespace of this process, and run the command there. Files and programs remain those of the host. Alternative: `docker run --rm -it --network container:web nicolaka/netshoot`, a container full of tools in the same network.

### Fault finding, from inside to outside

1. **Is the program listening, and where?** `nsenter ... ss -tln`: `0.0.0.0:80` good, `127.0.0.1:80` bad.
2. **From the host to the container address:** `curl http://172.18.0.2/`.
3. **The published port on the host:** `curl http://127.0.0.1:8080/`. `docker ps` shows the mapping.
4. **From outside:** if only this fails: firewall of the host or cloud (security group).
5. **From inside to outside:** `ping 1.1.1.1`, then a name. Address yes, name no: DNS. A frequent cause on the **default bridge** `docker0`: the host has only a DNS server on `127.0.0.1`. A container cannot reach it, so Docker gives it public ones, and these do not know the names of your company. (In a network that you made yourself, the DNS server of a current Docker asks the one of the host for you.) Write your own into `/etc/docker/daemon.json`: `"dns": ["10.1.50.53"]`, and restart Docker.
6. **Overlapping networks:** Docker takes 172.17.0.0/16, 172.18.0.0/16 and so on. If the company VPN uses the same, the host sends the packets into the bridge. Choose other ones in `/etc/docker/daemon.json`:

   ```json
   {
     "default-address-pools": [ { "base": "10.200.0.0/16", "size": 24 } ]
   }
   ```

   From the big range `base`, each new network gets a piece of size /24. Then `sudo systemctl restart docker`. The first bridge `docker0` cannot be deleted. It has its own line: `"bip": "10.200.0.1/24"`. (Then choose another range for `base`, so that they do not overlap.) **Existing networks keep their old addresses**: delete them and make them again (`docker network rm`, `create`). With Docker Compose (a tool that starts several containers from one YAML file): `docker compose down`, then `docker compose up -d`.
7. **MTU:** the host is in a VPN or an overlay with 1450, Docker uses 1500: small works, big hangs. `docker network create -o com.docker.network.driver.mtu=1450 shop`.

## Worked example

**Problem:** "Since the move to the new server, the shop container finds the database no longer. `Connection refused` at 127.0.0.1:5432."

1. The message says it all: the program asks **itself** (`127.0.0.1` in the container).
2. Why did it work before? `docker inspect shop -f '{{.HostConfig.NetworkMode}}'` on the old server: `host`. There, `localhost` was the host, and the database ran there.
3. On the new server: `shop_default`, an own network. The better way, but the address is wrong.
4. The setting is `DB_HOST=127.0.0.1`. Change to `DB_HOST=db`, the name of the database container.
5. Still an error: `could not translate host name "db"`. The database was started by hand, in the default network. `docker network connect shop_default db`.
6. It works. And because nobody outside needs it: remove `-p 5432:5432` from the database.

## Demo lab

**Part 1: by hand.** In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

1. `sudo ./36-container-networking/setup.sh`. Then read the script: it is short.
2. `on client curl http://203.0.113.50:8080/`: the published port.
3. `on app curl http://203.0.113.10/`: the way out.
4. `on app curl http://172.18.0.3:5432/`: from container to container. Not through NAT.
5. `on host bridge link`, `on host nft list ruleset`, `on host conntrack -L`.
6. `sudo ./36-container-networking/teardown.sh`

**Part 2: with Docker.** Install: `sudo apt install docker.io`. If you do not want to type `sudo` each time: `sudo usermod -aG docker $USER`, then log in again. (This makes the user as powerful as root.)

7. Run the four commands under [Always make your own network](#always-make-your-own-network).
8. `docker exec db wget -qO- http://web | head -4`, then the same from `old`.
9. `docker run -d --name priv -p 127.0.0.1:8081:80 nginx:alpine`, then `ss -tln | grep 808`. Compare the two addresses.
10. `ip -br addr`: find `docker0`, the bridge `br-...` of your network and the `veth` cables.
11. Clean up: `docker rm -f web db old priv` and `docker network rm shop`.

## Exercises

**Recall**

1. Which four building blocks make a container network?
2. What is the difference between type 1 and type 2 hypervisors?
3. What does `localhost` mean inside a container?

**Apply**

4. Write the command: nginx, reachable only from the host at port 9000, in the network `shop`.
5. Which mode do you take for a VM that should be a server for the whole office?
6. Find the `veth` on the host that belongs to the container `web`.

**Troubleshoot**

7. `docker ps` shows `0.0.0.0:5000->5000/tcp`, but curl says `Connection reset by peer`. The program prints `Listening on 127.0.0.1:5000`. What is wrong?
8. `ufw status` says 6379 is blocked, but a scan from outside finds Redis. Why?
9. Since Docker is installed, you cannot reach the server 172.17.5.20 of the company. Why?

**Design**

10. Three containers: proxy, application, database. Which networks, which ports?
11. A program must be reachable in the office network with an own address, without NAT. Which driver?
12. Container or virtual machine for (a) 20 small web services, (b) a program of a customer that you do not trust, (c) a Windows application?

<details>
<summary>Solutions</summary>

1. Network namespace, veth, bridge, NAT.
2. Directly on the hardware; as a program on an operating system.
3. The container itself.
4. `docker run -d --name web --network shop -p 127.0.0.1:9000:80 nginx:alpine`
5. Bridged.
6. `docker exec web ip link` shows `eth0@ifN`; on the host `ip link | grep ^N:`.
7. It listens only inside for itself. Let it listen on `0.0.0.0`.
8. Published port: DNAT and forward go past the input rules of ufw. Remove `-p`, or 127.0.0.1, or DOCKER-USER.
9. `docker0` uses 172.17.0.0/16, and the host has a direct route to it. Change the address pool.
10. `front`: proxy, application. `back`: application, database. Only the proxy publishes 443.
11. macvlan (or ipvlan).
12. (a) Container, (b) virtual machine, (c) virtual machine.

</details>

## Break-fix scenario

Time limit: 10 minutes. Needs Docker. Build the fault with these commands:

```text
docker network create a; docker network create b
docker run -d --name srv --network a -p 8090:8080 nginx:alpine
docker run -d --name cli --network b busybox:stable sleep 9999
```

**What the users report:** (1) `curl http://127.0.0.1:8090/` does not work. (2) `docker exec cli wget -T 3 -qO- http://srv/` does not work either.

<details>
<summary>Solution</summary>

1. nginx listens on port 80 (`sudo nsenter -t $(docker inspect -f '{{.State.Pid}}' srv) -n ss -tln`), but the mapping goes to 8080. A mapping cannot be changed while running: `docker rm -f srv`, then again with `-p 8090:80`.
2. The error is `bad address 'srv'`: the name is unknown, because both are in different networks. `docker network connect a cli`. Now the name works.

Clean up: `docker rm -f srv cli; docker network rm a b`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do containers on one host share?
- The IP address
+ The kernel
- The network namespace
! Each one has its own network namespace, but the kernel is the same.

? In `-p 8080:80`, which port belongs to the container?
- 8080
+ 80
- Both
! Left host, right container.

? Which mode gives a virtual machine an address in the real office network?
+ Bridged
- NAT
- Host-only
! It behaves like a real computer there.

? Which address does the built-in DNS server of Docker have? Type it.
= 127.0.0.11
! Only in networks that you made yourself.

? A port was published with `-p 5432:5432`. Does "ufw deny 5432" protect it?
- Yes
+ No, Docker's rules send the packet past the input rules
- Only with IPv6
! Do not publish it, or bind it to 127.0.0.1.

? A program in a container listens on 127.0.0.1. Can it be reached with `-p`?
+ No
- Yes
- Only from outside
! It must listen on 0.0.0.0.

? How do you call the virtual cable with two ends? Type the word.
~ veth
! One end in the container, one at the bridge.

? Which command uses the tools of the host in the network of a container?
- chroot
+ nsenter
- docker cp
! `nsenter -t PID -n COMMAND`.

? What is a type 1 hypervisor?
+ It runs directly on the hardware
- It runs as a program on Windows
- It is a container
! ESXi, Hyper-V, KVM.

? Two containers in different Docker networks should talk to each other. What do you do?
- Nothing, it works
+ Connect one of them to the network of the other
- Give both the same address
! `docker network connect NETWORK CONTAINER`.
```

## Common mistakes

- **Using addresses instead of names.**
- **Publishing the database** "for a moment".
- **Using the default network** and wondering about missing names.
- **`--network host` as the solution for everything.** It takes away the separation.
- **Emptying the firewall** (`nft flush ruleset`) also deletes the rules of Docker. The containers no longer reach the internet (no NAT), and the protection by `DOCKER-USER` is gone. The treacherous part: published ports often **still answer**, because a helper program, `docker-proxy`, passes them on. But every client then appears as 172.17.0.1. `sudo systemctl restart docker` (the service) writes the rules again. `docker restart NAME` restarts only one container and does not help.

## In production

- **Kubernetes** goes another way: every pod has an address that is valid in the whole cluster, without NAT between pods. See [the next page](/networking/37-kubernetes-networking/).
- **Podman without root** uses `pasta` or `slirp4netns`: a network in user space, because a normal user may not create bridges.
- **Virtual machines in the data centre:** virtual switches over many hosts (VMware vDS, Open vSwitch), with several uplinks. Two ways, and both sides must fit: either each machine is tied to **one** uplink (*virtual port ID*, the normal way at VMware), then the ports of the real switch are **independent** trunks. Or a real bundle, then the switch needs an EtherChannel **and** the host *IP hash* or LACP. A mix loses packets.
  Why does a mix lose packets? The switch believes in a bundle and sends the answers over **either** cable. But the virtual switch expects the packets of a machine only on the one cable that this machine uses, and may drop the others. So some connections work and others do not.
- **SR-IOV:** a network card divides itself into many virtual ones, and the VM uses one directly. Very fast. Why is that needed? Forwarding costs computing time **per packet**, not per byte. 10 Gbit/s of big packets is easy, but of the smallest ones it is 14.9 million per second, too much for one core. The price: the virtual switch is bypassed, with its rules and counters, and moving a running VM becomes difficult.

## Oral questions

1. *What happens in the network at `docker run -p 8080:80`?* Strong answer: namespace, veth, bridge, address, DNAT, masquerade. ([By hand](#build-a-container-network-by-hand))
2. *VM or container: what are the differences?* Strong answer: kernel, separation, start, use. ([Virtual machine or container](#virtual-machine-or-container))
3. *Why does Docker go past ufw, and what do you do?* Strong answer: DNAT, forward instead of input, 127.0.0.1, DOCKER-USER. ([Published ports](#published-ports-and-the-trap))
4. *A container cannot be reached. How do you proceed?* Strong answer: from inside to outside, ss, address, mapping, firewall. ([Fault finding](#fault-finding-from-inside-to-outside))
5. *Bridged, NAT, host-only: when do you use which?* Strong answer: with an example each. ([Networks of virtual machines](#networks-of-virtual-machines))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `docker network create NAME` | Own network |
| `docker network ls`, `inspect NAME` | List, details |
| `docker network connect NAME CONTAINER` | Second cable |
| `docker ps`, `docker port CONTAINER` | Published ports |
| `docker inspect -f '{{.State.Pid}}' C` | Process number |
| `nsenter -t PID -n COMMAND` | In its network |
| `iptables -I DOCKER-USER ...` | Own rules before Docker's |
| `ip link add A type veth peer name B` | Virtual cable |

## Primary sources

- [Docker: networking](https://docs.docker.com/engine/network/), [packet filtering and firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
- `man ip-netns`, `man veth`, `man nsenter`, `man network_namespaces`

```next
You know that a container is a flat with a small switch in the cellar, and you can open its door.
One server with forty containers is fun. But the Blue Cup has twenty servers now. Every minute, containers die, move and get new addresses. How does the shop find its database if it lives at a different place every hour?
/networking/37-kubernetes-networking/ | Kubernetes networks
```
