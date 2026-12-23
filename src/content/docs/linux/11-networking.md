---
title: Networking on a Linux host
description: How a Linux machine gets addresses, chooses routes, resolves names and accepts connections.
sidebar:
  order: 11
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, iproute2, tcpdump. Subnetting, routing protocols and TLS belong to the [Networking](/networking/) section.*

## Why this matters

Two services cannot talk to each other. One team says that the network is down.
The network team says that ping works. After three hours someone runs `ss -tln`
on the server: the service listens on 127.0.0.1 only. One command at the right
layer would have ended the discussion.

## Objectives

After this page you can:

- read a host's addresses, routes and neighbours
- explain which route and which source address a packet will use
- tell from the error message whether a connection was refused, dropped or unroutable
- find which process listens on a port, and on which address
- follow a name lookup through `systemd-resolved`
- capture and read a TCP handshake

## Prerequisites

- [Processes](/linux/05-processes/)
- [systemd services](/linux/07-systemd/)

## Mental model

```mermaid
flowchart TD
  A["App: connect to web.example.com:443"] --> B[Resolve the name to an address]
  B --> C[Route lookup: next hop,<br/>interface, source address]
  C --> D[Firewall: output]
  D --> E["ARP or NDP: next hop's MAC address"]
  E --> F[Network]
  F --> G[Firewall on the server: input]
  G --> H{Is a socket listening on<br/>this address and port?}
  H -->|yes| I[Handshake completes]
  H -->|no| J[RST: connection refused]
```

The reply needs its own route back. A path that works in one direction is not
enough.

## In depth

### Networks in plain words

You send a letter to a colleague in another city. What do you need?

| With letters | In a network | Where you see it |
| --- | --- | --- |
| The name of the person | **Host name**, `web.example.com` | DNS |
| The address of the building | **IP address**, `192.0.2.10` | `ip addr` |
| The number of the room | **Port**, `443` | `ss` |
| Your street: letters inside it, you carry yourself | The **local network** (subnet) | `10.0.2.0/24` |
| The post office for everything else | **Gateway**, also called router | `ip route` |
| The mailman must know the door | **MAC address** of the network card | `ip neigh` |
| Registered mail: "please confirm" | **TCP** | `ss -t` |
| A postcard: send and forget | **UDP** | `ss -u` |

The letter carries the address of the receiver and **your address as sender**. Without a correct return address, no answer arrives. Many network problems are return problems.

Four layers work together, and each one trusts the one below:

| Layer | Question that it answers | Test |
| --- | --- | --- |
| Link (cable, card, MAC) | Is there a connection to the next device? | `ip link`, `ip neigh` |
| IP | To which machine, and which way? | `ip route get`, `ping` |
| TCP or UDP | To which program? | `ss`, `nc` |
| Application (HTTP, DNS) | What do they say? | `curl`, `dig` |

When something does not work, go from the bottom to the top. If the cable is out, no HTTP setting helps.

### Addresses and subnets: what does `/24` mean?

An IPv4 address is a number of 32 bits, written as four numbers from 0 to 255. The first part is the street (the network), and the rest is the house. **The number after the slash says how many bits
belong to the street.**

| Prefix | Netmask | Fixed part of 10.0.2.15 | Addresses | Usable for machines |
| --- | --- | --- | --- | --- |
| `/8` | 255.0.0.0 | `10.` | 16 777 216 | 16 777 214 |
| `/16` | 255.255.0.0 | `10.0.` | 65 536 | 65 534 |
| `/24` | 255.255.255.0 | `10.0.2.` | 256 | 254 |
| `/26` | 255.255.255.192 | a quarter of a `/24` | 64 | 62 |
| `/30` | 255.255.255.252 | | 4 | 2 |
| `/32` | 255.255.255.255 | everything | 1 | One exact machine |

The first address is the name of the network and the last one is the **broadcast** address ("to all"). So two are not usable.

**Calculate it:** a prefix `/N` has 2 to the power of (32 − N) addresses. `/26` has 2⁶ = 64. So the blocks start at 0, 64, 128 and 192. In which one is 192.168.1.130? 130 lies between 128 and 191. The network is `192.168.1.128/26`, and the broadcast address is `192.168.1.191`. Let the machine check it:

```console
$ python3 -c "import ipaddress as i; n=i.ip_network('192.168.1.130/26',strict=False); print(n, n.netmask, n.broadcast_address, n.num_addresses)"
192.168.1.128/26 255.255.255.192 192.168.1.191 64
```

Why does this matter? If the prefix of a machine is wrong, it takes neighbours for strangers or strangers for neighbours. Then some machines are reachable and others are not.

Some ranges are special:

| Range | Use |
| --- | --- |
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | Private networks. Not reachable from the internet |
| `127.0.0.0/8` | This machine itself (loopback) |
| `169.254.0.0/16` | Given by the machine to itself when DHCP fails. In clouds, `169.254.169.254` is the metadata service |
| `0.0.0.0` | "Any address" when listening |


### Your address: `ip addr`

`ip` replaces `ifconfig`, `route` and `arp`.

```console
$ ip addr show ens3
2: ens3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc pfifo_fast state UP group default qlen 1000
    link/ether 52:54:00:12:34:56 brd ff:ff:ff:ff:ff:ff
    altname enp0s3
    inet 10.0.2.15/24 metric 100 brd 10.0.2.255 scope global dynamic ens3
       valid_lft 86048sec preferred_lft 86048sec
    inet6 fe80::5054:ff:fe12:3456/64 scope link proto kernel_ll
       valid_lft forever preferred_lft forever
```

| Part | Meaning |
| --- | --- |
| `2: ens3` | Number and name of the interface. `en` is Ethernet, `s3` is slot 3. `wl...` is wireless, `lo` is loopback |
| `UP` in the brackets | You switched it on |
| **`LOWER_UP`** in the brackets | There is a signal: the cable is in. `NO-CARRIER` means that there is none |
| `BROADCAST`, `MULTICAST` | It can send to all, and to groups |
| `mtu 1500` | The largest packet, in bytes |
| `qdisc pfifo_fast`, `qlen 1000` | How packets wait for sending, and how many can wait |
| `state UP` | `UP`, `DOWN`, or `UNKNOWN`. For `lo`, `UNKNOWN` is normal |
| `group default` | Interfaces can be put into groups. Rarely used |
| `link/ether 52:54:...` | The MAC address. `brd ff:ff:...` is the address for "all" |
| `altname` | Another name for the same card |
| `inet 10.0.2.15/24` | The IPv4 address with its prefix |
| `brd 10.0.2.255` | The broadcast address |
| `scope global` | Valid everywhere. `link`: only on this cable. `host`: only in this machine |
| `dynamic` | It came from DHCP. Without this word, somebody set it by hand |
| `metric 100` | Priority, if several routes are possible. Lower wins |
| `valid_lft 86048sec` | The remaining time of the address. DHCP renews it before the end. `forever` for fixed addresses |
| `preferred_lft` | Until then, new connections use it |
| `inet6 fe80::...` | An IPv6 address for this cable |

The short form gives one line per interface. Learn this one:

```console
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128
ens3             UP             10.0.2.15/24 metric 100 fe80::5054:ff:fe12:3456/64
```

```bash
sudo ip addr add 192.0.2.50/24 dev ens3     # add an address
sudo ip addr del 192.0.2.50/24 dev ens3     # remove it
sudo ip link set ens3 down                  # switch off. Not on the card that carries your SSH!
```

Changes made with `ip` are gone after a reboot. This makes them good for tests.

### Your routes: `ip route`

```console
$ ip route
default via 10.0.2.2 dev ens3 proto dhcp src 10.0.2.15 metric 100
10.0.2.0/24 dev ens3 proto kernel scope link src 10.0.2.15 metric 100
```

| Part | Meaning |
| --- | --- |
| `default` | For all destinations without a better line. The same as `0.0.0.0/0` |
| `via 10.0.2.2` | Give it to this router (the next hop). **Without `via`, the destination is on the same cable** |
| `dev ens3` | Through this interface |
| `proto dhcp` | Who created the line: `dhcp`, `kernel` (automatically with the address), `static` (configuration), `ra` (IPv6 router) |
| `scope link` | Reachable directly |
| `src 10.0.2.15` | The sender address to use |
| `metric 100` | If two lines are the same, the lower number wins |

**The most specific line wins.** Compare it with sorting letters: "Main Street 5" is more exact than "this city", and that is more exact than "all the rest". So `/32` wins before `/24`, and `/24` before `default`.

An example with three routes:

| Route | 10.1.2.3 | 10.1.9.9 | 8.8.8.8 |
| --- | --- | --- | --- |
| `default via A` | fits | fits | **fits, used** |
| `10.1.0.0/16 via B` | fits | **fits, used** | no |
| `10.1.2.0/24 via C` | **fits, used** | no | no |

Do not calculate it in your head. Ask the kernel:

```console
$ ip route get 1.1.1.1
1.1.1.1 via 10.0.2.2 dev ens3 src 10.0.2.15 uid 1000
    cache
```

This is the decision for one packet: the next hop, the interface, the sender address, and for which user it was calculated. `cache` has no meaning for you.

```bash
sudo ip route add 10.8.0.0/16 via 10.0.2.9      # a route by hand
sudo ip route del 10.8.0.0/16
```

### Your neighbours: `ip neigh`

The IP address says which machine. But on the cable, a packet needs a MAC address. So the kernel shouts to all: "Who has 10.0.2.2?" The owner answers with its MAC address. This is **ARP**. The answers are kept in a table:

```console
$ ip neigh
10.0.2.3 dev ens3 lladdr 52:55:0a:00:02:03 STALE
10.0.2.2 dev ens3 lladdr 52:55:0a:00:02:02 REACHABLE
fe80::2 dev ens3 lladdr 52:56:00:00:00:02 router STALE
```

`lladdr` is the MAC address (link layer address). `router` means that this IPv6 neighbour is a router.

| State | Meaning |
| --- | --- |
| `REACHABLE` | Confirmed a few seconds ago |
| `STALE` | Known, but not checked for a while. **This is normal**, and it will be checked at the next use |
| `DELAY`, `PROBE` | It is being checked now |
| `INCOMPLETE` | Asked, and no answer yet |
| **`FAILED`** | Nobody answered. The machine is off, has another address, or is in another VLAN |
| `PERMANENT` | Set by hand |

ARP works only on your own cable. For a far machine, you see only the MAC address of the **gateway** here. Two machines with the same IP address show up as a MAC address that changes again and again.

### Permanent configuration on Ubuntu

Ubuntu uses **Netplan**. You write what you want into a YAML file in `/etc/netplan/`, and Netplan writes the configuration for the program that does the work: `systemd-networkd` on servers, or NetworkManager on
desktops.

```yaml
network:
  version: 2
  ethernets:
    ens3:
      addresses: [192.0.2.10/24]
      routes:
        - to: default
          via: 192.0.2.1
      nameservers:
        addresses: [192.0.2.53]
        search: [example.com]
```

| Key | Meaning |
| --- | --- |
| `version: 2` | Always 2 |
| `ethernets:` | Normal cards. Others: `bridges:`, `bonds:`, `vlans:`, `wifis:` |
| `ens3:` | The name of the interface |
| `dhcp4: true` | Get everything from DHCP. Then you need no `addresses` |
| `addresses:` | **With the prefix.** Without `/24` it is an error |
| `routes:` | The gateway. The old key `gateway4` still works in some versions, but gives a warning |
| `nameservers:` | DNS servers. `search` is added to short names: `web` becomes `web.example.com` |

YAML uses spaces to show what belongs together. Never use tabs.

```bash
sudo netplan get                 # all files together, as Netplan understands them
sudo netplan generate            # only check the syntax
sudo netplan try                 # apply, and go back after 120 seconds unless you press Enter
sudo netplan apply               # apply without a safety net
```

Use `try` on a remote machine. If you lock yourself out, wait two minutes.

If there are several files, they are read in the order of their names, and later ones win. On cloud machines, `50-cloud-init.yaml` is written by cloud-init. Put your changes into a file with a higher number.

`networkctl status ens3` shows the result:

```console
$ networkctl status ens3
● 2: ens3
                Network File: /run/systemd/network/10-netplan-ens3.network
                       State: routable (configured)
                Online state: online
                      Driver: virtio_net
            Hardware Address: 52:54:00:12:34:56
                         MTU: 1500 (min: 68, max: 65535)
                     Address: 10.0.2.15 (DHCPv4 via 10.0.2.2)
                     Gateway: 10.0.2.2
                         DNS: 10.0.2.3
         Required For Online: yes
```

(Some lines are left out.) `routable (configured)` is the good state. `no-carrier`: no cable. `degraded`: only an `fe80::` address, so DHCP did not answer. `configuring`: still waiting. `Address` says where the address came from. `Required For Online: yes` means that the boot waits for this card.

Red Hat uses NetworkManager everywhere: `nmcli device status`, `nmcli connection show`, and `nmcli connection modify NAME ipv4.addresses 192.0.2.10/24`. *(These come from the manual. They were not tested here.)*

### What the error tells you

You ring at a door. There are three possible results: somebody says "go away", nobody answers, or the street does not exist. The error messages are the same:

```console
$ nc -zv 127.0.0.1 22
Connection to 127.0.0.1 22 port [tcp/ssh] succeeded!
$ nc -zv -w 3 127.0.0.1 81
nc: connect to 127.0.0.1 port 81 (tcp) failed: Connection refused
$ nc -zv -w 2 10.0.2.99 22
nc: connect to 10.0.2.99 port 22 (tcp) timed out: Operation now in progress
```

`nc -z` only tests the port and sends nothing, `-v` prints the result, and `-w 3` gives up after 3 seconds.

| You see | It means | Look at |
| --- | --- | --- |
| `Connection refused` | The host answered with a reset. Nothing listens there, or a firewall rejects | The service, its address and port |
| Timeout | No answer at all | A firewall that drops, a missing return route, a host that is down |
| `No route to host` | A router or your own host reported that it cannot deliver | ARP failure, or a firewall that rejects with ICMP |
| `Network is unreachable` | Your host has no route | `ip route` |
| `Could not resolve host` | DNS, before any connection | The resolver |
| `Connection reset by peer` | The connection was open, and the other side closed it hard | The log of the service, or a proxy between you |

A fast failure means that something answered. A slow failure means that packets
disappear.

`curl` also has an exit code for each: 6 is DNS, 7 is refused, 28 is timeout, and 60 is a wrong certificate. Useful in scripts.

### Every line of `ping`

```console
$ ping -c 2 10.0.2.2
PING 10.0.2.2 (10.0.2.2) 56(84) bytes of data.
64 bytes from 10.0.2.2: icmp_seq=1 ttl=255 time=3.99 ms
64 bytes from 10.0.2.2: icmp_seq=2 ttl=255 time=1.13 ms

--- 10.0.2.2 ping statistics ---
2 packets transmitted, 2 received, 0% packet loss, time 1007ms
rtt min/avg/max/mdev = 1.125/2.557/3.989/1.432 ms
```

| Part | Meaning |
| --- | --- |
| `56(84) bytes` | 56 bytes of data, 84 with the headers |
| `icmp_seq` | The number of the packet. A gap means that one was lost |
| `ttl=255` | How many routers the answer may still pass. Each router subtracts 1. Linux starts with 64, Windows with 128, many routers with 255. So `ttl=61` is a Linux machine behind 3 routers |
| `time` | There and back. Same building: under 1 ms. Same continent: 10 to 40 ms. Across an ocean: 80 to 200 ms |
| `rtt min/avg/max/mdev` | Smallest, average, largest time, and how much it varies. A large `mdev` is bad for calls and video |

`-c 2` sends two packets. Without it, ping runs until you press Ctrl+C.

**What ping proves:** the machine is reachable on the IP layer, in both directions. **What it does not prove:** that a service works. And no answer does not prove that the machine is down, because many firewalls block ping. Then test a port with `nc`.

### Listening sockets: `ss`

A **socket** is one end of a connection: an address and a port. A server program **listens** on a port, like a person at a counter.

```console
$ sudo ss -tlnp
State  Recv-Q Send-Q Local Address:Port Peer Address:Port Process
LISTEN 0      5            0.0.0.0:80        0.0.0.0:*    users:(("python3",pid=6711,fd=3))
```

| Option | Meaning |
| --- | --- |
| `-t`, `-u` | TCP, UDP |
| `-l` | Only listening ones. `-a` shows all |
| `-n` | Numbers, not names. Faster and clearer |
| `-p` | The process. Needs `sudo` for processes of others |
| `-i` | Details of the connection, such as the time to the other side |
| `-s` | Only a summary with the counts |

| Column | Meaning |
| --- | --- |
| `Netid` | `tcp` or `udp`, if you ask for both |
| `State` | `LISTEN`, `ESTAB` and [others](#the-states-of-a-tcp-connection). UDP has no connections, so it says `UNCONN` |
| `Recv-Q` | **For a listening socket:** finished connections that wait until the program accepts them. **For an open connection:** bytes that arrived, but the program has not read them |
| `Send-Q` | **Listening:** how many may wait at most. **Open connection:** bytes that were sent, but the other side has not confirmed them |
| `Local Address:Port` | Your side |
| `Peer Address:Port` | The other side. `0.0.0.0:*` means "anybody" |
| `Process` | Name, PID, and the number of the file descriptor |

The local address decides who can reach the service:

| Local address | Reachable from |
| --- | --- |
| `127.0.0.1:80` | This host only |
| `192.0.2.10:80` | Networks that can reach that address |
| `0.0.0.0:80` | Every IPv4 address of the host |
| `[::]:80` | Every IPv6 address, and normally IPv4 too |
| `127.0.0.53%lo:53` | Only on the interface after `%` |

**"It works on the server, but not from outside"** is nearly always a service on `127.0.0.1`.

When `Recv-Q` of a listening socket reaches `Send-Q`, the
program accepts too slowly and new clients time out. This counter shows whether it happened since the boot:

```console
$ nstat -az TcpExtListenOverflows TcpRetransSegs
#kernel
TcpRetransSegs                  1                  0.0
TcpExtListenOverflows           0                  0.0
```

The first number is the count. `TcpRetransSegs` counts packets that had to be sent again, because no confirmation came. A few are normal. The second number can be ignored.

Why can the port be in use although you stopped the service? Two programs cannot listen on the same address and port: `Address already in use`. Find the other one with `sudo ss -tlnp 'sport = :80'`.

### Name resolution: from a name to an address

People remember names, and machines need numbers. **DNS** is the phone book. It is not one book, but a chain of questions. For `www.example.com`:

1. Your program asks the C library.
2. The library looks into `/etc/nsswitch.conf`. There it says `hosts: files dns`: first the file `/etc/hosts`, then DNS.
3. For DNS, it asks the server from `/etc/resolv.conf`. On Ubuntu, this is `127.0.0.53`: the program `systemd-resolved` on your own machine. It has a memory (cache).
4. If it does not know the answer, it asks the DNS server of your network.
5. That server asks a **root server**: "who knows `.com`?", then the `.com` server: "who knows `example.com`?", and then that server: "what is the address of `www`?"
6. The answer comes back, and everybody on the way keeps it for some time. This time is the **TTL**.

So after a change, some people still get the old address until the TTL has ended. Before you move a server, reduce the TTL one day earlier.

| Record | Contains | Example |
| --- | --- | --- |
| `A` | An IPv4 address | `web` is `192.0.2.10` |
| `AAAA` | An IPv6 address | `web` is `2001:db8::10` |
| `CNAME` | Another name | `www` is really `web` |
| `MX` | The mail server | |
| `NS` | Who answers for this domain | |
| `TXT` | Text, for example for mail security | |
| `PTR` | From the address back to the name | `dig -x 192.0.2.10` |
| `SOA` | Data about the zone, also how long "does not exist" is remembered | |

**Reading `dig`:**

```console
$ dig ubuntu.com
; <<>> DiG 9.20.24-1ubuntu0.5-Ubuntu <<>> ubuntu.com
;; global options: +cmd
;; Got answer:
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 27758
;; flags: qr rd ra; QUERY: 1, ANSWER: 3, AUTHORITY: 0, ADDITIONAL: 1

;; QUESTION SECTION:
;ubuntu.com.			IN	A

;; ANSWER SECTION:
ubuntu.com.		30	IN	A	185.125.190.20
ubuntu.com.		30	IN	A	185.125.190.29
ubuntu.com.		30	IN	A	185.125.190.21

;; Query time: 76 msec
;; SERVER: 127.0.0.53#53(127.0.0.53) (UDP)
;; WHEN: Wed Dec 23 02:07:56 UTC 2026
;; MSG SIZE  rcvd: 87
```

| Part | Meaning |
| --- | --- |
| **`status`** | The most important word. See the next table |
| `flags: qr rd ra` | `qr`: this is an answer. `rd`: please ask others for me. `ra`: I can do that. `aa` would mean: I am the responsible server |
| `QUERY: 1, ANSWER: 3` | How many lines are in each section |
| `ANSWER SECTION` | Name, **TTL in seconds**, class (`IN`, internet, always), type, value. Ask again, and the TTL is smaller: the answer came from a cache |
| Three addresses | Clients choose one. A simple way to share the load |
| `Query time` | 0 or 1 ms means cache |
| `SERVER` | **Who answered.** Check that it is the server that you wanted |

| Status | Meaning |
| --- | --- |
| `NOERROR` with answers | All is well |
| `NOERROR` with `ANSWER: 0` | The name exists, but not this type of record |
| `NXDOMAIN` | The name does not exist. Typing error, or not created |
| `SERVFAIL` | The server could not find out. Often the responsible server is down, or DNSSEC is wrong |
| `REFUSED` | This server does not answer you |

`dig +short NAME` prints only the values, `dig NAME MX` asks for another type, and `dig +trace NAME` walks the whole chain from the root servers.

| Command | Tests |
| --- | --- |
| `getent hosts NAME` | What programs get, with `/etc/hosts` |
| `resolvectl query NAME` | systemd-resolved, and which server answered |
| `dig NAME` | DNS only, without `/etc/hosts` |
| `dig @192.0.2.53 NAME` | One specific server |
| `resolvectl status` | Servers and search domains for each interface |

`getent` and `dig` can disagree. Programs behave like `getent`. `sudo resolvectl flush-caches` empties the memory of `systemd-resolved`.

```console
$ resolvectl status
Global
         Protocols: -LLMNR -mDNS -DNSOverTLS DNSSEC=no/unsupported
  resolv.conf mode: stub

Link 2 (ens3)
    Current Scopes: DNS
         Protocols: +DefaultRoute -LLMNR -mDNS -DNSOverTLS DNSSEC=no/unsupported
Current DNS Server: 10.0.2.3
       DNS Servers: 10.0.2.3
     Default Route: yes
```

`+` is on and `-` is off. `stub` means that `/etc/resolv.conf` points to `127.0.0.53`. `DNS Servers` are the real servers behind it. With a VPN, there is a second `Link` with its own servers, and `DNS Domain` says which names go there.

### Reading packets with tcpdump

When two programs tell different stories, look at the wire. `tcpdump` shows each packet. This is one small web request on the same machine:

```console
$ sudo tcpdump -i lo -nn tcp port 8099
02:54:13.743850 IP 127.0.0.1.60906 > 127.0.0.1.8099: Flags [S], seq 3522732944, win 65495, options [mss 65495,sackOK,TS val 3671681711 ecr 0,nop,wscale 9], length 0
02:54:13.744179 IP 127.0.0.1.8099 > 127.0.0.1.60906: Flags [S.], seq 3681371402, ack 3522732945, win 65483, options [mss 65495,sackOK,TS val 2153586672 ecr 3671681711,nop,wscale 9], length 0
02:54:13.744638 IP 127.0.0.1.60906 > 127.0.0.1.8099: Flags [.], ack 1, win 128, options [...], length 0
02:54:13.750320 IP 127.0.0.1.60906 > 127.0.0.1.8099: Flags [P.], seq 1:81, ack 1, win 128, options [...], length 80
02:54:13.750685 IP 127.0.0.1.8099 > 127.0.0.1.60906: Flags [.], ack 81, win 128, options [...], length 0
02:54:13.823918 IP 127.0.0.1.8099 > 127.0.0.1.60906: Flags [P.], seq 1:186, ack 81, win 128, options [...], length 185
...
02:54:13.826317 IP 127.0.0.1.8099 > 127.0.0.1.60906: Flags [F.], seq 646, ack 81, win 128, options [...], length 0
```

It is like a phone call:

1. `[S]`: "Hello, can you hear me?" (SYN)
2. `[S.]`: "Yes, can you hear me?" (SYN and ACK)
3. `[.]`: "Yes." (ACK) Now the connection is open. These three are the **handshake**.
4. `[P.]` with `length 80`: the client sends 80 bytes, the request.
5. `[.]` `ack 81`: "I have everything before byte 81."
6. `[P.]` with `length 185`: the first part of the answer.
7. `[F.]`: "I have finished." (FIN)

| Part | Meaning |
| --- | --- |
| `02:54:13.743850` | The time. **The differences show who is slow.** Between line 5 and 6 are 73 ms: the server was thinking |
| `127.0.0.1.60906 > 127.0.0.1.8099` | Sender and receiver. The port is after the **last** point. 60906 is a random port of the client |
| `Flags` | `S` SYN, `.` ACK, `P` push (deliver now), `F` FIN, `R` reset |
| `seq 1:81` | The bytes 1 to 80 of this direction. The first two packets show the real, random start numbers, and after that tcpdump counts from 1 |
| `ack 81` | The next byte that I expect |
| `win 128` | How much more I can receive. Multiply it by the factor from `wscale` (2⁹ = 512): 65536 bytes. `win 0` means "stop, I am full": the program on this side reads too slowly |
| `mss 65495` | The largest piece of data in one packet. On Ethernet it is 1460 |
| `sackOK`, `TS`, `nop` | Extra functions: confirm single pieces, timestamps, and filling |
| `length` | Bytes of data in this packet |

| Option | Meaning |
| --- | --- |
| `-i lo` | The interface. `-i any` takes all |
| `-nn` | No names for addresses and ports. Always use it |
| `-c 10` | Stop after 10 packets |
| `-A` | Show the contents as text |
| `-e` | Show the MAC addresses too |
| `-w FILE`, `-r FILE` | Write to a file, read from a file. Wireshark can open it |

| Filter | Shows |
| --- | --- |
| `port 443` | This port, both directions |
| `host 192.0.2.10` | This machine |
| `src 192.0.2.10`, `dst port 53` | Only one direction |
| `icmp`, `udp`, `arp` | One protocol |
| `host 192.0.2.10 and not port 22` | Combinations. **Without `not port 22`, you also see your own SSH session**, and each line creates new packets |

| Pattern | Meaning |
| --- | --- |
| `S`, then `S.`, then `.` | Connection open |
| `S`, then `R.` | Refused |
| `S`, `S`, `S` with growing gaps | No reply: dropped on the way there or back |
| `S.` again and again | Our answer does not arrive |
| Suddenly `R` | One side closed hard |

At the end, tcpdump prints `10 packets captured`, `24 packets received by filter`, and `0 packets dropped by kernel`. If the last number is not 0, you do not see everything.

On input, tcpdump sees packets **before** the firewall. If the SYN arrives on the
server and no reply leaves, suspect the server's firewall or routing. So a capture on **both** sides at the same time finds the guilty half: did it leave here, and did it arrive there?

### Network namespaces

A namespace is a separate copy of the network stack: interfaces, routes, firewall
and sockets. It is like a second machine that has only a network and nothing else. Containers are built on it, and the lab uses it to create three
"machines" on one host.

```console
$ sudo ip netns add demo
$ ip netns list
demo
$ sudo ip netns exec demo ip -br addr
lo               DOWN
$ sudo ip netns exec demo ping -c 1 127.0.0.1
ping: connect: Network is unreachable
```

`ip netns exec demo COMMAND` runs a command inside the namespace. It is completely empty: it does not even have a working loopback. `sudo ip -n demo link set lo up` switches it on. For a connection to the outside, it needs a virtual cable, which the [section on bridges](#bridges-a-switch-in-software) builds. `sudo ip netns del demo` removes it.

A Linux host forwards packets between interfaces only if
`net.ipv4.ip_forward` is 1.

### More tests you will need

**UDP and one port.** `ss -t` shows TCP, and `ss -u` shows UDP. A filter in quotes picks a port:

```bash
sudo ss -ulnp 'sport = :53'      # which process uses UDP port 53
```

**Save a capture and read it later.** `-w` writes the packets to a file, and `-r` reads it. The words
at the end are the filter:

```bash
sudo tcpdump -nn -i any -w /tmp/dns.pcap port 53
tcpdump -nn -r /tmp/dns.pcap
```

**Is a port open, without extra tools?** Bash can open a TCP connection itself through a special name.
`timeout 3` gives up after 3 seconds:

```bash
timeout 3 bash -c '</dev/tcp/HOST/PORT' && echo open
```

`curl -v telnet://HOST:PORT` does the same and prints a line with `connection to HOST` when it works.

#### Small requests work, large ones hang

A network card sends packets of at most 1500 bytes. This is the **MTU**. A VPN adds its own header, so
less fits inside. A packet that is too large should cause an error message to the sender. If a firewall
drops that message, the sender waits forever. Small requests fit, and large answers hang.

```bash
ping -M do -s 1472 HOST      # 1472 bytes of data + 28 bytes of headers = 1500
tracepath HOST               # finds the largest size on the path
```

`-M do` forbids cutting the packet into pieces. If 1472 fails and 1400 works, the MTU is the cause.

#### Two network cards

A request comes in through card B, but the reply follows the **default route** and leaves through card
A. A firewall that never saw the request drops the reply. Policy routing solves it: `ip rule` chooses a
routing table by the source address.

```bash
sudo ip route add default via 10.2.0.1 dev eth1 table 100
sudo ip rule add from 10.2.0.10 table 100
```

Now everything sent from the address 10.2.0.10 uses table 100, and leaves through `eth1`.

**Run a service by hand for a test.** `sudo systemd-run --unit=NAME --collect COMMAND` starts a command
as a temporary service. `sudo systemctl stop NAME` ends it, and `--collect` removes it afterwards.

### The states of a TCP connection

`ss -tan` shows a state for each connection. The interesting ones appear when a connection **ends**. We opened a connection
on one machine, and closed only the client side:

```text
State      Local Address:Port  Peer Address:Port
LISTEN         127.0.0.1:7777       0.0.0.0:*
CLOSE-WAIT     127.0.0.1:7777     127.0.0.1:55440
FIN-WAIT-2     127.0.0.1:55440    127.0.0.1:7777
```

Then the server closed too:

```text
LISTEN         127.0.0.1:7777       0.0.0.0:*
TIME-WAIT      127.0.0.1:55440    127.0.0.1:7777
```

1. The client said "I am finished" (FIN). It waits in `FIN-WAIT-2`.
2. The kernel of the server knows it, but the **program** has not closed its side yet: `CLOSE-WAIT`.
3. After the program closed it, the side that started closing stays in `TIME-WAIT` for 60 seconds, in case an old packet is still on the way.

| Many connections in | Mean |
| --- | --- |
| `SYN-SENT` | Your requests get no answer: a firewall or a dead host |
| `SYN-RECV` | Clients do not finish the handshake: a bad return route, or an attack |
| `ESTAB` | Normal |
| `CLOSE-WAIT` | **A bug in the local program.** It does not close its connections. A restart helps only for a while |
| `TIME-WAIT` | Normally harmless. Thousands show that connections are not reused |

Count them with `ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c`.

Why can `TIME-WAIT` become a problem? Each outgoing connection needs its own local port, from `32768` to `60999`
(`sysctl net.ipv4.ip_local_port_range`). With more than about 470 new connections per second to **the same** address and port,
all ports are in use, and you get "Cannot assign requested address". The solution is to keep connections open (keep-alive, a pool).

### Where is the time lost?

"The website is slow" has several possible places. `curl` measures them:

```console
$ curl -so /dev/null -w 'dns %{time_namelookup} connect %{time_connect} first byte %{time_starttransfer} total %{time_total}\n' http://archive.ubuntu.com/
dns 0.062414 connect 0.071022 first byte 0.353778 total 0.359098
```

All values count from the start. So subtract:

1. DNS needed 62 ms.
2. The connection needed 9 ms more. This is about the time to the server and back.
3. Then the server **thought** for 283 ms.
4. The transfer needed only 5 ms.

The network is fine here. The server is slow to answer.

**How fast is the line?** Start `iperf3 -s` on one machine and `iperf3 -c HOST` on the other (package `iperf3`). It prints the real speed in both directions, without the influence of disks and programs. The path itself:

`traceroute HOST` or `tracepath HOST` prints each router once. `mtr -rwc 20 HOST` shows each router on the way, with loss and time. Loss in the middle that does not continue to the last line is
harmless: this router only answers slowly. To test how a program behaves on a slow network, add a delay on a test machine:

```console
$ sudo tc qdisc add dev lo root netem delay 100ms
$ ping -c 2 127.0.0.1 | tail -1
rtt min/avg/max/mdev = 201.421/202.278/203.135/0.857 ms
$ sudo tc qdisc del dev lo root
```

Why 200 and not 100? The question and the answer are both delayed.

### Is the cable or the card at fault?

```console
$ ip -s link show ens3
    RX:  bytes packets errors dropped  missed   mcast
      70898048   48287      0       0       0       0
    TX:  bytes packets errors dropped carrier collsns
        277686    3067      0       0       0       0
```

`RX` is received, and `TX` is sent. All numbers count since the boot, so look two times and compare.

| Column | Meaning when it **grows** |
| --- | --- |
| `errors` | Broken packets: a cable, a port or a card |
| `dropped` | They arrived, but the machine did not take them: too busy, or nobody wanted this kind of packet |
| `missed` | The card had no more space. The CPU was too slow to fetch them |
| `mcast` | Packets for groups. This is no error |
| `carrier` | The signal was lost while sending: cable, port |
| `collsns` | Two devices sent at once. Today it means a wrong duplex setting |

`sudo ethtool ens3` shows speed, duplex and `Link detected: yes`. If a gigabit card says `100Mb/s`, try another cable first. A virtual card says `Speed: Unknown!`, which is normal.

### Bridges: a switch in software

A **bridge** connects interfaces like a switch. Virtual machines and containers use one. This builds two "machines" and connects them:

```bash
sudo ip link add br0 type bridge
sudo ip link set br0 up
for n in a b; do
  sudo ip netns add "$n"
  sudo ip link add "v$n" type veth peer name eth0 netns "$n"
  sudo ip link set "v$n" master br0 up
  sudo ip -n "$n" link set eth0 up
done
sudo ip -n a addr add 10.9.0.1/24 dev eth0
sudo ip -n b addr add 10.9.0.2/24 dev eth0
sudo ip netns exec a ping -c 1 10.9.0.2
```

1. `veth` is a cable with two ends. `eth0` goes into the namespace, and `va` stays outside.
2. `master br0` plugs the outer end into the switch.
3. The ping goes from `a` through the bridge to `b`.

```console
$ bridge link
4: va@ens3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state forwarding priority 32 cost 2
5: vb@ens3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state forwarding priority 32 cost 2
$ bridge fdb show br br0 | grep 'master br0'
ce:05:99:eb:70:ed dev va master br0
da:f1:36:42:12:8f dev vb master br0
```

The second list is what the switch has learned: which MAC address is behind which port. Clean up with `sudo ip netns del a`, `sudo ip
netns del b` and `sudo ip link del br0`.

### VLANs and bonds

A **VLAN** divides one cable into several separate networks. Each packet carries a number, the tag:

```bash
sudo ip link add link eth0 name eth0.10 type vlan id 10
ip -d link show eth0.10            # shows: vlan protocol 802.1Q id 10
```

The port of the switch must also carry VLAN 10. If it does not, the interface is up, but nothing answers.

A **bond** joins several cards into one interface, so that one cable can fail. `/proc/net/bonding/bond0` shows the mode and
which card is active:

| Mode | Behaviour | Needs the switch? |
| --- | --- | --- |
| `active-backup` | One card works, and the others wait | No |
| `802.3ad` (LACP) | All cards work together. One connection still uses only one card | Yes |

Both are normally written into the Netplan file, under `vlans:` and `bonds:`.

### DHCP and IPv6

- **DHCP** gives a machine its address, gateway and DNS servers. `networkctl status ens3` shows `Address: 10.0.2.15 (DHCPv4 via 10.0.2.2)`. An address from `169.254.0.0/16` on a normal card usually means that no DHCP server answered.
- **IPv6** works beside IPv4. Every interface has an address that starts with `fe80::`. It is valid only on this cable, so you must name the interface: `ping fe80::1%ens3`.
- IPv6 has no broadcast and no ARP. **Neighbour discovery** uses ICMPv6 instead. A firewall that drops all ICMPv6 therefore breaks IPv6 completely.
- Routers announce themselves. `ip -6 route` shows such a route with `proto ra`.
- When a name has both kinds of address, programs normally try IPv6 first. If IPv6 is broken, the start is slow. Compare `curl -4` and `curl -6`.

## Worked example

**Problem:** `curl http://10.10.2.2/` from the client times out.

A timeout means that no answer came back. Walk along the path:

1. Client: `ip route get 10.10.2.2` gives a next hop, 10.10.1.1. `ping 10.10.1.1` works. The first hop is fine.
2. Router: does the packet leave on the other side? Run `tcpdump -nn -i r2 icmp` there while the client pings. If nothing is seen, the router does not forward: check `sysctl net.ipv4.ip_forward`.
3. If the request leaves on `r2` but no reply comes, move to the server. `ip route get 10.10.1.2` there shows where replies go.
4. When ping works end to end, test the port. "Connection refused" now points to the service: `ss -tlnp`.

Each step splits the path in two. The message changing from "timeout" to
"refused" is progress.

## Demo lab

Files are in
[`labs/linux/11-networking`](https://github.com/prasaisushant/learn/tree/main/labs/linux/11-networking).

```text
client 10.10.1.2 ---- 10.10.1.1 router 10.10.2.1 ---- 10.10.2.2 server
```

1. `sudo ./setup.sh`. Define a shortcut: `C="sudo ip netns exec client"`.
2. `$C ping -c 2 10.10.2.2`. Expected: replies with `ttl=63`, because one router reduced it from 64.
3. `$C curl -s http://10.10.2.2/`. Expected: `hello from server`.
4. `$C curl -m 3 http://10.10.2.2:81/`. Expected: a fast "Could not connect to server".
5. `$C curl -m 3 http://10.10.2.99/`. Expected: a failure after about 3 seconds, because no such host exists.
6. In a second terminal, run `sudo ip netns exec router tcpdump -nn -i r1 tcp port 80` and repeat step 3. Find the three handshake packets.
7. `sudo ./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between "refused" and a timeout?
2. Which route wins when several match?
3. What does `0.0.0.0:80` mean in `ss`?

**Apply**

4. Show which process uses UDP port 53.
5. Add a temporary route to `198.51.100.0/24` through `10.10.1.1`.
6. Capture only DNS traffic to a file, and read it back.

**Troubleshoot**

7. `dig` finds a name but the application says "Could not resolve host". Why?
8. Small requests work, but large downloads hang. What do you suspect?
9. A service answers on the server itself but not from outside. List three causes in the order you would check them.

**Design**

10. A server has two network cards in two subnets. What can go wrong with replies?
11. When would you use `/etc/hosts` in production?
12. How would you test the connection between two hosts without installing anything?

<details>
<summary>Solutions</summary>

1. Refused: the host answered with a reset. Timeout: nothing came back.
2. The longest prefix. Between equal prefixes, the lowest metric.
3. It listens on all IPv4 addresses.
4. `sudo ss -ulnp 'sport = :53'`
5. `sudo ip route add 198.51.100.0/24 via 10.10.1.1`
6. `sudo tcpdump -nn -i any -w /tmp/dns.pcap port 53`, then `tcpdump -nn -r /tmp/dns.pcap`.
7. The program uses the C library and may get another answer: `/etc/hosts`, search domains, a different resolver in a container, or its own cached failure. Compare with `getent hosts NAME`.
8. An MTU problem, common with VPNs and overlays. Test with `ping -M do -s 1472 HOST` and `tracepath HOST`.
9. It listens on 127.0.0.1 (`ss -tlnp`), a host firewall blocks it, or a network or cloud firewall blocks it.
10. Replies follow the default route and may leave through the other card. Reverse path filters or stateful firewalls then drop them. Use policy routing (`ip rule`).
11. Rarely: bootstrapping before DNS exists, or a short test. It is easy to forget and hard to manage.
12. `curl -v telnet://HOST:PORT`, or in Bash `timeout 3 bash -c '</dev/tcp/HOST/PORT' && echo open`.

</details>

### More practice: read the output

1. How many addresses does `10.0.0.0/27` have, and which is the broadcast address?
2. `ip neigh` shows `10.0.2.1 dev ens3 FAILED`, and this is your gateway. What follows?
3. `dig` says `status: NOERROR` and `ANSWER: 0`. Does the name exist?
4. `ss -tan` shows 900 connections in `CLOSE-WAIT`. Who is guilty?

<details>
<summary>Solutions</summary>

1. 2 to the power of (32 − 27) = 32 addresses. The broadcast address is 10.0.0.31.
2. Nobody answers to ARP for this address. No packet leaves your network. Check the cable, the VLAN, and whether the address of the gateway is correct.
3. Yes, but not with this type of record. For example, it has only an IPv6 address: try `dig NAME AAAA`.
4. The local program. The other side has closed, and the program does not close its side.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "The client can't open `http://10.10.2.2/` any more. It
worked this morning."

There are three faults, one behind the other. Work from the client towards the
server.

<details>
<summary>Solution</summary>

1. **Router does not forward.** `ip netns exec router sysctl net.ipv4.ip_forward` shows 0. Set it to 1.
2. **Server has the wrong gateway.** With forwarding on, `tcpdump -i r2` on the router shows the echo request going out, then ARP questions for 10.10.2.254 from the server. `ip netns exec server ip route` shows `default via 10.10.2.254`. Fix: `ip netns exec server ip route replace default via 10.10.2.1`.
3. **Service listens on localhost.** Ping works now, but curl is refused. `ip netns exec server ss -tlnp` shows `127.0.0.1:80`. Start it again without `--bind 127.0.0.1`:

   ```bash
   sudo systemctl stop lab-net-web
   sudo systemd-run --unit=lab-net-web --collect ip netns exec server \
     python3 -m http.server 80 --directory /srv/lab-net
   ```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which command shows the route that the kernel uses for `10.0.0.5`? Type it.
= ip route get 10.0.0.5
= ip r get 10.0.0.5
= ip r g 10.0.0.5
! It asks the kernel for the real decision, with interface and source address.

? The answer to a SYN is an RST. What does curl report?
- A timeout after a long wait
+ A refused or failed connection, at once
- An unknown host
! The host answered, but nothing listens on that port.

? You ran `ip addr add`. Is the address still there after a reboot?
- Yes
+ No
! Write permanent settings with netplan.

? What does `ip neigh` show?
- The routers on the path
+ IP and MAC addresses of directly connected hosts
- Other users on the server
! It is the neighbour table, filled by ARP and NDP.

? Which file decides whether `/etc/hosts` is asked before DNS?
- `/etc/resolv.conf`
+ `/etc/nsswitch.conf`
- `/etc/hostname`
! The `hosts:` line gives the order.

? You change the network settings of a remote server. Which command is safest?
- `netplan apply`
+ `netplan try`
- `ip link set down`
! It goes back to the old settings unless you confirm.

? A reply from a Linux host arrives with TTL 63. How many routers are between you?
- 0
+ 1
- 63
! Linux starts at 64, and each router subtracts 1.

? The local firewall drops an incoming packet. Does tcpdump on this host show it?
+ Yes
- No
! tcpdump captures incoming packets before the firewall.

? Which sysctl must be 1 for Linux to forward IPv4 packets? Type its name.
= net.ipv4.ip_forward
= net/ipv4/ip_forward
! Without it, the host drops packets that are not for itself.

? A listening socket shows `Recv-Q 128` and `Send-Q 128`. What is wrong?
- The network is slow
+ The program accepts connections too slowly
- The port is blocked
! For a listening socket, these are the current and the maximum length of the accept queue.
```

## Common mistakes

- **"Ping works, so the network is fine."** Ping tests ICMP. It says nothing about the port.
- **"Ping fails, so the host is down."** ICMP may be filtered.
- **Checking only one direction.** Look at the return path.
- **Trusting `dig` for what a program sees.**

## In production

- **Containers:** each has its own namespace. `127.0.0.1` inside it is the container, not the host. To debug, use `sudo nsenter -t PID -n ss -tln`.
- **Kubernetes:** all containers in a pod share one network namespace. A Service address is implemented by rules on each node, so you cannot always ping it.
- **Cloud:** security groups drop silently, so a blocked port looks like a timeout.

## Oral questions

1. *A client cannot connect to a server. How do you find the fault?* Strong answer: error type, name, route, first hop, capture on both sides, listening socket, firewall, return path. ([Worked example](#worked-example))
2. *Refused or timeout: what is the difference on the wire?* Strong answer: RST against silence, and which devices cause each. ([What the error tells you](#what-the-error-tells-you))
3. *How does a host decide where to send a packet?* Strong answer: longest prefix, direct or gateway, ARP for the next hop, source address choice. ([Your routes](#your-routes-ip-route))
4. *What happens when a program looks up a name on Ubuntu?* Strong answer: nsswitch, hosts file, stub resolver, upstream server, cache. ([Name resolution](#name-resolution-from-a-name-to-an-address))
5. *What is a network namespace?* Strong answer: separate stack, veth pairs, how containers use it. ([Network namespaces](#network-namespaces))

## Cheat sheet

| Task | Command |
| --- | --- |
| Addresses, routes | `ip -br addr`, `ip route` |
| Route for one address | `ip route get ADDR` |
| Listening TCP and UDP | `sudo ss -tulnp` |
| Open connections | `ss -tnp state established` |
| Name as programs see it | `getent hosts NAME` |
| Test a port | `nc -vz HOST PORT` |
| Capture | `sudo tcpdump -nn -i any host ADDR and port PORT` |
| Path and MTU | `tracepath -n HOST` |

Flags: `S` SYN, `S.` SYN-ACK, `.` ACK, `P` push, `F` FIN, `R` reset.

## Primary sources

- [`ip-route(8)`](https://man7.org/linux/man-pages/man8/ip-route.8.html), [`ss(8)`](https://man7.org/linux/man-pages/man8/ss.8.html), [`network_namespaces(7)`](https://man7.org/linux/man-pages/man7/network_namespaces.7.html), [`listen(2)`](https://man7.org/linux/man-pages/man2/listen.2.html)
- [`tcpdump(1)`](https://www.tcpdump.org/manpages/tcpdump.1.html)
- [Netplan documentation](https://netplan.readthedocs.io/en/stable/)
- [`systemd-resolved.service(8)`](https://www.freedesktop.org/software/systemd/man/latest/systemd-resolved.service.html)
- [RFC 9293: Transmission Control Protocol](https://www.rfc-editor.org/rfc/rfc9293)
