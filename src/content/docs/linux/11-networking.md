---
title: Networking on a Linux host
description: How a Linux machine gets addresses, chooses routes, resolves names and accepts connections.
sidebar:
  order: 11
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, iproute2, tcpdump. Subnetting, routing protocols and TLS belong to the [Networking](/networking/) section.*

```story
On the server, the shop opens. On the phone, it does not.
"It works on my machine," says the man who has written the shop, on the phone. He is even right. You ask him to read out one line from `ss -tln`. "127.0.0.1:8080," he reads.
You smile. The shop is open, and the shopkeeper is standing behind the counter. But **the door leads only into his own kitchen**.
```

```guess
? "Connection refused" or "Connection timed out": which one is the better news?
+ Refused
- Timed out
- Both mean the same
! "Refused" is an answer. Somebody is there and says no, so the way is fine, and you only look for the program. "Timed out" is silence, and the reason can be anywhere on the way.
```

## The basics first

This page is about the network **from the side of one Linux machine**. How networks work in general has its own module, [Networking](/networking/).

Every machine must be able to answer four questions. For each question, there is one command:

```cards
house | Who am I? | My own address. `ip addr`
router | How do I get out? | The way to other networks. `ip route`
book | What is the number of this name? | The phone book, DNS. `getent hosts NAME`
key | Who is listening on my doors? | Programs and their ports. `ss -tlnp`
```

An address leads to the house, and the **port** leads to the right door in it:

```scene
title One house, many doors
g internet 0,1 "A guest" "from outside"
s server 45,1 "beans" "192.168.1.20"
a key 100,0 "Port 22" "SSH"
b cloud 100,1 "Port 443" "website"
c lock 100,2 "Port 5432" "database, inside only"
s -- a
s -- b
s -- c
step A guest wants to see the website: address 192.168.1.20, **door 443**. | g>s>b "to :443" blue | hi b
step You want to work on the server: the same address, **door 22**. | g>s>a "to :22" green | hi a
step Somebody tries the door of the database. It listens only on 127.0.0.1, on the inside. From outside, there is no door. | g>s "to :5432" red ; s>g "refused" red | hi c
```

### Always from the inside to the outside

If something does not work, do not guess. Go along the way, one step after the other:

```scene
title Where does it stop? Five small questions
a laptop 0,0.6 "Address?" "ip addr"
b router 25,0.6 "Router?" "ping gateway"
c internet 50,0.6 "Outside?" "ping 1.1.1.1"
d book 75,0.6 "Name?" "getent hosts"
e key 100,0.6 "Door?" "nc -zv"
a>b
b>c
c>d
d>e
```

:::tip[First visit?]
Read until [Listening sockets](#listening-sockets-ss). With `ip addr`, `ip route` and `ss -tlnp`, you solve most cases on a server. Then try the lab.
:::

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

- check a certificate, find out why a client refuses it, and add your own certificate authority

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

```boxes
title 192.168.1.20/24: three numbers for the street, one for the house
row
seg 192 . 168 . 1 | the street: the same for all neighbours | blue | 3
seg 20 | the house | orange
```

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

**Calculate it:** a prefix `/N` has 2 to the power of (32 − N) addresses. `/26` has 2⁶ = 64. So the blocks start at 0, 64, 128 and 192. In which one is 192.168.1.130? 130 lies between 128 and 191. The network is `192.168.1.128/26`, and the broadcast address is `192.168.1.191`. Let the machine check it (`sudo apt install ipcalc`):

```console
$ ipcalc -n -b 192.168.1.130/26
Address:   192.168.1.130
Netmask:   255.255.255.192 = 26
Wildcard:  0.0.0.63
=>
Network:   192.168.1.128/26
HostMin:   192.168.1.129
HostMax:   192.168.1.190
Broadcast: 192.168.1.191
Hosts/Net: 62                    Class C, Private Internet
```

`-n` switches the colours off, and `-b` leaves out the binary numbers. `HostMin` and `HostMax` are the first and the last address for a machine. `Wildcard` is the netmask turned around; some routers want it. `Class C` is an old way to sort networks, and you can ignore it.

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

The lines with `inet6` are IPv6 addresses. How to read them is explained in [DHCP and IPv6](#dhcp-and-ipv6). `proto kernel_ll` means that the kernel made this address by itself.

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

**`netstat` in old guides.** `ss` has replaced it: `netstat -tlnp` is `ss -tlnp` today. The old tools `ifconfig`, `route`, `arp` and `netstat` are often not installed any more (package `net-tools`).

**Quick questions.** `hostname -I` prints only the addresses of the machine, and `hostname -f` its full name:

```console
$ hostname -I
10.0.2.15 192.168.122.1 fec0::5054:ff:fe12:3456
```

**The letters in a card's name.** `eno1` is the card with the number 1 on the mainboard (`o` for *on-board*). `enp4s0` is in bus 4 (`p`), slot 0 (`s`).

### Your routes: `ip route`

```scene
title The routing table is a set of signs. The most exact one wins
m server 0,1 "beans" "where to?"
a switch 100,0 "192.168.1.0/24" "my own street"
b lock 100,1 "10.8.0.0/24" "through the tunnel"
c router 100,2 "default" "everything else"
m>a "to 192.168.1.50" green
m>b "to 10.8.0.7" orange
m>c "to 1.1.1.1" blue
```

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

**Down and up is not the same as before.** `ip link set ens3 down` also removes all routes over this card. After `up`, only the route to the own network comes back. The way to the internet, the **default route**, stays away. Bring it back with `sudo netplan apply`, or by hand with `sudo ip route add default via 10.0.5.1`. On a server far away, never type `down` without a plan.

**Test with another sender.** A machine with two addresses can choose: `ping -I 10.0.5.20 HOST`, `curl --interface 10.0.5.20 URL`, `nc -s 10.0.5.20 HOST PORT`. In a route of Netplan, `from: 10.0.5.20` sets the sender.

**`RTNETLINK answers: File exists`.** You want to add a route, and one with the same target and the same metric is already there. `replace` works in both cases: it changes the old one, or makes a new one.

```bash
sudo ip route replace default via 10.0.2.2
```

**A route into nothing.** `sudo ip route add blackhole 203.0.113.0/24` makes the kernel throw away everything for this network, before it reaches the card. Packets that it passes on for others disappear silently. A program on this machine itself gets the error `Invalid argument` at once. So `tcpdump` on the card shows nothing. (`unreachable` and `prohibit` in the same place answer with an error.) `sudo ip route del blackhole 203.0.113.0/24` takes it away.

**Cable and Wi-Fi at the same time.** There are two default routes, for example with metric 100 (cable) and 600 (Wi-Fi). The smaller number wins. If you pull the cable, its route disappears, and new connections take the Wi-Fi. Open ones break, because your address is now another one.

**Watch changes live:** `ip monitor` prints each change of cards, addresses and routes until you press Ctrl+C.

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
| **`FAILED`** | Nobody answered. The machine is off, has another address, or is in another separated network ([VLAN](#vlans-and-bonds)) |
| `PERMANENT` | Set by hand |

ARP works only on your own cable. For a far machine, you see only the MAC address of the **gateway** here. Two machines with the same IP address show up as a MAC address that changes again and again.

**An address moves to another machine.** For example, server B takes over the address of the dead server A. All neighbours still have the old card in their list. So B calls out loud, without being asked: "This address is here now!" This is a **gratuitous ARP**. Programs such as keepalived do it by themselves. By hand: `sudo arping -U -I eth0 10.0.5.20`.

**Do two machines have the same address?** Then the connection works, and a moment later it does not. Ask the network who has the address:

```bash
sudo arping -D -I ens3 -c 3 10.0.8.15       # package iputils-arping
```

`-D` means "look for a double". If somebody answers, you see the MAC address, and with it you can find the port on the switch. A MAC address can also be changed: `sudo ip link set dev ens4 address 02:00:00:00:00:01` (when the card is down). Attackers use this to look like another machine. So a MAC address proves nothing. Switches can limit which addresses may appear at a port (*port security*).

**`tentative dadfailed` beside an IPv6 address.** Before the kernel uses an address, it asks the network: "does anybody already have it?" (*duplicate address detection*). Here, somebody has answered. The address is not used. Find the other machine, or take another address. Then delete the entry and add it again.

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
sudo netplan generate            # check the syntax and write the files for networkd under /run; nothing is activated yet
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

**Red Hat** uses NetworkManager everywhere, with the command `nmcli`. A *connection* is a saved set of settings for a card. *(These commands come from the manual. They were not tested here.)*

```bash
nmcli device status                          # each card, its state, and its connection
nmcli connection show                        # the saved connections
sudo nmcli connection modify ens3 ipv4.method manual \
  ipv4.addresses 192.0.2.10/24 ipv4.gateway 192.0.2.1 ipv4.dns 192.0.2.53
sudo nmcli connection up ens3                # use the new settings now
```

`modify` only changes the saved settings. Nothing happens until `up`. `ens3` is here the name of the connection, and it can differ from the name of the card. `ipv4.method manual` means a fixed address, and `auto` means DHCP. The files are in `/etc/NetworkManager/system-connections/`. As with Netplan, you can lock yourself out over SSH.

**Recognize the card by its MAC address.** The name `enp4s0` says where the card is plugged in: bus 4, slot 0. A new card can change this, and then the configuration fits nothing. The MAC address stays:

```yaml
network:
  version: 2
  ethernets:
    lan0:
      match:
        macaddress: "52:54:00:12:34:56"
      set-name: lan0
      dhcp4: true
      dhcp4-overrides:
        use-dns: false
      nameservers:
        addresses: [10.0.5.53]
      routes:
        - to: 10.80.0.0/16
          via: 10.0.5.254
```

- `match` finds the card, and `set-name` gives it a name. A pattern such as `name: "en*"` is also possible.
- `use-dns: false` takes the address from DHCP, but **not** its name servers. Then your own `nameservers` count.
- `routes` adds a way to another network, here over the router `10.0.5.254`.
- For IPv6, `accept-ra: false` ignores the announcements of the router. Then you must set the default route yourself.

**`Permissions for ... are too open`.** These files can contain passwords, for example of a Wi-Fi. `sudo chmod 600 /etc/netplan/*.yaml`.

**On a cloud image**, `cloud-init` may write its own network file again. You can switch this off in `/etc/cloud/cloud.cfg.d/99-disable-network-config.cfg` with the line `network: {config: disabled}`.

**`unmanaged`** in `networkctl` means: systemd-networkd does not care for this card. For `lo` and `docker0` this is normal.

**NetworkManager, the tool of Red Hat and of desktops.** `nmtui` is its menu for the terminal, for people who do not like long commands. With `nmcli`, the sign in front counts:

| Command | Effect |
| --- | --- |
| `nmcli connection modify ens3 ipv4.dns 10.0.5.53` | **Replace** the whole list |
| `... +ipv4.dns 10.0.5.54` | Add to the list |
| `... -ipv4.dns 10.0.5.54` | Take away from the list |
| `... +ipv4.routes "10.80.0.0/16 10.0.5.254"` | Add a route |

After that, `sudo nmcli connection up ens3`. The files are in `/etc/NetworkManager/system-connections`. They must belong to root with mode 600, or they are ignored. After you have edited one by hand, run `sudo nmcli connection reload`.

**What is really in use?** The YAML file says what you want. `netplan status --all` shows what is there now, for each card. It does not matter which program has set it:

```console
$ netplan status --all
...
●  2: ens3 ethernet UP (networkd: ens3)
      MAC Address: 52:54:00:12:34:56 (Red Hat, Inc.)
        Addresses: 10.0.2.15/24 (dynamic, dhcp)
    DNS Addresses: 10.0.2.3
           Routes: default via 10.0.2.2 from 10.0.2.15 metric 100 (dhcp)
```

(We left out some lines.) In the brackets you see who takes care of the card, here `networkd`, and where a value comes from, here `dhcp`.

**A new connection with `nmcli`.** `modify` changes one that exists. `add` makes a new one:

```bash
sudo nmcli connection add type ethernet con-name lan ifname ens4 \
  ipv4.method manual ipv4.addresses 10.0.8.15/24 ipv4.gateway 10.0.8.1 ipv4.dns 10.0.5.53
sudo nmcli connection up lan
```

| Word | Meaning |
| --- | --- |
| `type ethernet` | The kind: a card with a cable |
| `con-name lan` | The name of the connection. You choose it |
| `ifname ens4` | The card that it belongs to |
| `ipv4.method manual` | A fixed address, as before |
| `ipv4.gateway`, `ipv4.dns` | The way out, and the name server. With `manual`, nobody else tells them to the machine |

`nmcli con add` is the short form.

**After the restart, the network is gone.** Perhaps the connection is not allowed to start by itself. Look, and switch it on:

```bash
nmcli -g connection.autoconnect connection show lan          # yes or no
sudo nmcli connection modify lan connection.autoconnect yes
```

**Two cards, and the wrong one shows the way to the internet.** Then both have set a default route. The second one should serve only its own network:

```bash
sudo nmcli connection modify lan ipv4.never-default yes
sudo nmcli connection up lan
```

**Old guides name `ifcfg` files** in `/etc/sysconfig/network-scripts`. RHEL 10 does not read them any more. Today the files are `/etc/NetworkManager/system-connections/NAME.nmconnection`.

*We did not run the `nmcli` commands.*

**A fixed IPv6 address.** The same card can have an IPv4 and an IPv6 address. Both work side by side. (IPv6 itself is explained [below](#dhcp-and-ipv6).) With `nmcli`, all words begin with `ipv6.`:

```bash
sudo nmcli connection modify lan ipv6.method manual \
  ipv6.addresses 2001:db8:1::10/64 ipv6.gateway 2001:db8:1::1 ipv6.dns 2001:db8:1::53
sudo nmcli connection up lan
```

| `ipv6.method` | Meaning |
| --- | --- |
| `manual` | A fixed address, as you write it |
| `auto` | From the router (and DHCPv6, if the router says so). The default |
| `link-local` | Only the `fe80::` address |
| `disabled` | No IPv6 on this card |

*We did not run `nmcli`.* The same with Netplan:

```yaml
network:
  version: 2
  ethernets:
    ens3:
      dhcp4: true
      accept-ra: false
      addresses:
        - 2001:db8:1::10/64
      routes:
        - to: default
          via: 2001:db8:1::1
      nameservers:
        addresses: [2001:db8:1::53]
```

For a quick test, which is gone after a restart, use `ip`. We did it on a card that exists only for practice:

```console
$ sudo ip link add d0 type dummy
$ sudo ip link set d0 up
$ sudo ip -6 addr add 2001:db8:1::10/64 dev d0
$ ip -6 route show dev d0
2001:db8:1::/64 proto kernel metric 256 pref medium
fe80::/64 proto kernel metric 256 pref medium
```

The route to the own network comes by itself. A default route is `sudo ip -6 route add default via 2001:db8:1::1`. Check with `ip -6 addr`, `ip -6 route` and `ping -6 ADDRESS`. (`ping6` and `traceroute6` are the old names of `ping -6` and `traceroute -6`.)

**Debian without Netplan** uses the file `/etc/network/interfaces` and the package `ifupdown`:

```text
auto eth0
iface eth0 inet static
    address 10.0.8.15/24
    gateway 10.0.8.1
```

`auto` means "at the boot", and `inet static` "a fixed IPv4 address". `sudo ifdown eth0` and `sudo ifup eth0` switch it off and on. Over SSH, never type `ifdown` alone: the connection is gone, and you cannot type `ifup` any more. Use the console of the machine.

**Wi-Fi.** On a laptop with NetworkManager:

```bash
nmcli device wifi list                       # networks, channel, signal
nmcli --ask device wifi connect "Blue Cup"   # asks for the password
rfkill list                                  # is the radio blocked by a switch?
```

`iw dev wlan0 link` shows the connection without NetworkManager, and `sudo iw dev wlan0 scan` searches. The signal is a negative number in **dBm**: -45 is very good, -80 is bad. The program `wpa_supplicant` does the encryption in the background. (`iwconfig` and `iwlist` are the old commands.) *Our machine has no Wi-Fi, so this was not run.*

**A bond with `nmcli`:**

```bash
sudo nmcli connection add type bond con-name bond0 ifname bond0 \
  bond.options mode=active-backup,miimon=100
sudo nmcli connection add type ethernet con-name p1 ifname ens4 controller bond0
sudo nmcli connection add type ethernet con-name p2 ifname ens5 controller bond0
sudo nmcli connection modify bond0 connection.autoconnect-ports 1
sudo nmcli connection up bond0
```

`autoconnect-ports 1` also starts the two cards (in older versions, it is `autoconnect-slaves`). Without it, only the empty bond may come up. The cards lose their old addresses, and the bond asks DHCP for a new one. So do this at the console, not over SSH through one of these cards.

`miimon=100` checks the cables every 100 milliseconds. Older versions say `master` in place of `controller`. *We did not run this.*

**Old commands and new ones.** `ifconfig`, `route` and `arp` come from the package `net-tools`. New systems do not have it:

| Old | New |
| --- | --- |
| `ifconfig` | `ip addr` |
| `ifconfig eth0 10.0.8.15 netmask 255.255.255.0 up` | `ip addr add 10.0.8.15/24 dev eth0`, then `ip link set eth0 up` |
| `route -n` | `ip route` |
| `route add default gw 10.0.8.1` | `ip route add default via 10.0.8.1` |
| `arp -a` | `ip neigh` |
| `netstat -tulpn` | `ss -tulpn` |

**`renderer`: who does the work?** Netplan only writes the plan. One of two programs carries it out:

```yaml
network:
  version: 2
  renderer: NetworkManager   # or: networkd
```

`networkd` is the usual one on servers, and `NetworkManager` on desktops.

**Careful on a server.** NetworkManager is normally not installed there. If you write its name anyway, nobody looks after the card, and the machine has **no network**. So first install the package `network-manager`, and check it with `systemctl is-active NetworkManager`. Then change the file, and do this at the console, not over SSH.

After `sudo netplan apply`, `nmcli device` no longer says `unmanaged`. **Never let both look after the same card.** Then addresses change or appear twice. Choose one. Switch the other service off only when the network works with the new one, also after a restart. Or tell it to leave this card alone.

**Seven smaller traps:**

| You see | Reason and way out |
| --- | --- |
| The gateway is in no network of yours (address with `/32`) | The kernel refuses it. `on-link: true` at the route says "it can be reached directly on this card" |
| A bridge that you deleted from the file is still there | `netplan apply` does not reliably remove such cards. `sudo ip link delete br0`, or restart |
| Your file for `networkd` has no effect | For each card, only the **first** `.network` file that fits counts. Write into this file, or into a directory beside it: `10-base.network.d/dns.conf`. Then `sudo networkctl reload` |
| The bridge gets another address than the card before | A bridge can have a MAC address of its own, so the reservation in the DHCP server no longer fits. Set `macaddress:` for `br0` |
| `Wired connection 1` appears in NetworkManager | It makes this profile by itself for a card without one, and it uses DHCP. Delete it, or set `autoconnect no`. With several profiles, `connection.autoconnect-priority` decides |
| The hostname is the old one after each restart | On cloud machines, cloud-init sets it again. `preserve_hostname: true` in a file in `/etc/cloud/cloud.cfg.d/` stops this |
| The cards are called `eth0` and `eth1` | `net.ifnames=0` is on the line of the kernel. These names follow the order in which the cards are found, so they can be exchanged after a change |

### What the error tells you

```scene
title Ring at the door, and listen to what happens
y person 0,1 "You" "ring"
a yes 100,0 "Open" "somebody answers"
b no 100,1 "Refused" "nobody at this door"
c question 100,2 "Timeout" "silence"
y>a "connected" green
y>b "at once: no" orange
y>c "...waiting..." red
```

Somebody opens (**open**). A voice says at once "there is nobody with this name here" (**refused**). Or you hear nothing at all, however long you wait (**timeout**). There is a fourth case: the street does not exist (**no route**). The messages of the programs say exactly this:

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

```boxes
title The most important column: at which door does the program stand?
row
seg 127.0.0.1:8080 | only for programs on this machine | red
seg 192.168.1.20:8080 | only through this one network card | orange
seg 0.0.0.0:8080 | for everybody, on all cards | green
```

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

**Sockets without a network: Unix sockets.** Two programs on the **same** machine do not need an address and a port. They can use a **Unix socket**: a special file that works like a telephone line inside the house. PostgreSQL has `/var/run/postgresql/.s.PGSQL.5432`, and Docker `/var/run/docker.sock`. `ss -x` shows them:

```console
$ sudo ss -xlp
Netid State  Recv-Q Send-Q                 Local Address:Port   Peer Address:Port Process
u_str LISTEN 0      1      /var/run/fail2ban/fail2ban.sock 16742           * 0     users:(("fail2ban-server",pid=1155,fd=5))
u_dgr UNCONN 0      0        /run/user/1000/systemd/notify 16945           * 0     users:(("systemd",pid=1470,fd=18))
```

`-x` means Unix sockets, `-l` only the listening ones, and `-p` the process. `u_str` is a connection like TCP, and `u_dgr` single messages like UDP. In place of an address you see the path, and in place of a port only the number of the inode.

What is better than `127.0.0.1`?

- **Rights:** the file has an owner and a mode. Only who may **write** to it can connect. Everybody on the machine can reach a port on `127.0.0.1`.
- **Identity:** the kernel tells the server which user is calling. PostgreSQL uses this to let you in without a password (`peer`).
- **Speed:** no packets, no checksums.
- And nobody from outside can reach it.

When `Recv-Q` of a listening socket reaches `Send-Q`, the
program accepts too slowly and new clients time out. This counter shows whether it happened since the boot:

```console
$ nstat -az TcpExtListenOverflows TcpRetransSegs
#kernel
TcpRetransSegs                  1                  0.0
TcpExtListenOverflows           0                  0.0
```

The first number is the count. `TcpRetransSegs` counts packets that had to be sent again, because no confirmation came. A few are normal. The second number can be ignored.

`-a` shows the count since the boot. Without it, `nstat` shows only what is new since you called it last. `-z` also shows counters that are 0.

Why can the port be in use although you stopped the service? Normally, only one program can listen on an address and port, and the second one gets `Address already in use`. Find the other one with `sudo ss -tlnp 'sport = :80'`.

**A name instead of a port number.** Without `-n`, `ss` prints `http-alt` instead of 8080. It only looks into the list `/etc/services`. This list says what a port is **usually** used for. It does not prove which program is really there. Only `-p` shows the program.

**`@` in front of a name.** In `ss -xl` you find entries such as `@/org/kernel/linux/storage/multipathd`. This is an *abstract* socket. It is only a name in the kernel and not a file. So there are no file rights: every process in the same network namespace may try to connect.

**When two programs may share a port.** If both set the option `SO_REUSEPORT` and belong to the same user, the kernel allows it, and spreads new connections over them. We tried it with a small program, and `ss -tln` showed two equal lines:

```text
LISTEN 0      128        127.0.0.1:7777       0.0.0.0:*
LISTEN 0      128        127.0.0.1:7777       0.0.0.0:*
```

Web servers use this on purpose. But it can also hide a fault: an **old** process still runs beside the new one, and half of your visitors get the old version.

**`Address family not supported by protocol`** at the start of a server: it wants to listen on IPv6 (`[::]:80`), but IPv6 was switched off completely with `ipv6.disable=1` on the line of the kernel. Take out one of the two.

**`localhost` and MySQL.** Its client takes the word `localhost` as "use the Unix socket", and only `127.0.0.1` as a network connection. So one can work and the other not. Then look at `ss -tlnp`, and at `bind-address` and `skip-networking` in its configuration.

### Name resolution: from a name to an address

```scene
title Who is asked first?
p gear 0,0.6 "Program" "shop.com?"
h file 35,0.6 "/etc/hosts" "a small list"
r book 70,0.6 "resolved" "with a memory"
d internet 100,0.6 "DNS server" "asks the world"
step The program wants the number of a name. | p>h "shop.com?" blue | hi p
step First, a small file on your own machine. If somebody wrote a line there years ago, **it wins**, even if it is wrong. | | hi h
step Then the helper `systemd-resolved`. Has somebody asked this a short time ago? | h>r "shop.com?" blue | hi r
step Only now does the question leave the house. | r>d "shop.com?" orange ; d>r "203.0.113.10" green | hi d
```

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

**My change in `/etc/resolv.conf` is gone.** On Ubuntu this file is only a link:

```console
$ readlink -f /etc/resolv.conf
/run/systemd/resolve/stub-resolv.conf
```

systemd-resolved writes it new again and again. Set your name servers in Netplan or in `/etc/systemd/resolved.conf`.

**Every name takes five seconds.** On a system without systemd-resolved, `resolv.conf` can have several `nameserver` lines. They are asked in order. If the first one is dead, the program waits 5 seconds, **every time**. This line helps:

```text
options timeout:1 attempts:2 rotate
```

Wait only one second, try twice, and take turns.

**How to write a line in `/etc/hosts`.** First the address, then one or more names:

```text
10.0.0.5    app.test    www.app.test
```

After that, `app.test` leads to `10.0.0.5`, but only on **this** machine. It works at once, without a restart. A port (`10.0.0.5:8080`) or an address with `http://` is not allowed here. The file only translates names.

A pattern such as `*.app.test` does not work either. Write each name, or use a small DNS server such as `dnsmasq` with `address=/app.test/10.0.0.5`.

**Two name servers in the list.** The second one is asked only if the first gives **no usable** answer. "This name does not exist" (`NXDOMAIN`) is a complete answer, and the search ends there. So you cannot write "company server first, internet second" and hope that they add up. Every server in the list must know all names.

**Different servers for different names (split DNS).** This is how you solve it with `systemd-resolved`. In a VPN, for example, only the names of the company go to the server of the company:

```bash
sudo resolvectl dns tun0 10.8.0.1
sudo resolvectl domain tun0 '~corp.example'
```

| Domain | Meaning |
| --- | --- |
| `~corp.example` | Only chooses the server: names that end in this go over this card |
| `corp.example` | The same, and it is also added to short names: `wiki` becomes `wiki.corp.example` |
| `~.` | Everything that nobody else has claimed goes here |

These two commands last until the card goes down. *We did not run them.*

**Do not call your network `.local`.** This ending is reserved for another way, *multicast DNS*, in which machines in the same room ask each other. So `systemd-resolved` does not send such names to your DNS server, unless the domain is configured for it. Use another name, for example `home.arpa`, or a part of your own domain.

**Two shorter questions than `dig`.** `host NAME` prints the addresses and, if there are any, the mail servers. `host -t MX example.com` asks only for the mail servers:

```console
$ host localhost
localhost has address 127.0.0.1
localhost has IPv6 address ::1
```

`nslookup NAME` does the same. It is also on Windows, so it helps when you support somebody by telephone. `Non-authoritative answer` in its output is normal: the answer comes from a cache. `nslookup -type=MX example.com 192.0.2.53` asks one certain server.

**The order in `/etc/hosts` matters.** The first name after the address is the main name, and all others are nicknames. `hostname -f` prints the first one. So the full name comes first:

```text
10.0.0.25  mx1.corp.example  mx1
```

**Short names and the dot.** `search` can list several domains. For a short name, they are tried one after the other, until one exists. A dot at the end (`intranet.`) says "this name is complete", and then nothing is added.

### Reading packets with tcpdump

```story
"Your server does not answer," says the partner company. "Yes, it does," you say. For three days, mails go to and fro.
Then you type one line with `tcpdump`. Now you **see** every packet that comes in, and every packet that goes out. The question arrives. The answer leaves. It gets lost on their side.
You send them eleven lines of text. The answer comes after ten minutes: "Sorry. Our firewall."
```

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

**`cksum ... (incorrect -> ...)` on packets that you send.** This is normal. The network card calculates the checksum, and tcpdump looks before that. Only on packets that **arrive** it is a real sign.

**A capture that runs for days.** A fault appears once in a night. Then the file must not fill the disk:

```bash
sudo tcpdump -nn -i ens3 -s 128 -C 100 -W 50 -w /var/tmp/ring.pcap port 443
```

| Option | Meaning |
| --- | --- |
| `-C 100` | Begin a new file after 100 million bytes |
| `-W 50` | At most 50 files. Then the oldest is overwritten: a ring |
| `-s 128` | Keep only the first 128 bytes of each packet. The header is there, the data is not |
| `-G 3600` | Another way: a new file each hour (then put the time into the name, `-w /var/tmp/%H.pcap`) |

(On Ubuntu, tcpdump gives up its root rights for writing, and AppArmor also limits the names. In `/tmp`, `/var/tmp` and home directories, every name is allowed. In all other places, the name must end in `.pcap` or `.cap`.)

**`and` and `or` in one filter.** Both have the same rank and are read from left to right. So use brackets, and put quotes around everything, because the shell knows brackets, too:

```bash
sudo tcpdump -nn -i ens3 'host 10.0.0.5 and (port 80 or port 443)'
```

**You talk to your own address, and `tcpdump` sees nothing.** You test `curl http://10.0.2.15` on the machine that **has** this address. The kernel does not send such packets to the card. They go over `lo`. Capture with `-i lo` or `-i any`.

**Only the beginning of connections:** `sudo tcpdump -nn 'tcp[tcpflags] & tcp-syn != 0'` shows only packets with the flag SYN. This filter sees only IPv4. For IPv6: `sudo tcpdump -nn 'ip6[6] = 6 and ip6[53] & 2 != 0'`.

**`dropped by kernel` at the end.** Only the **copies** for tcpdump were lost, because it was too slow. The real packets arrived. For a complete picture: a narrower filter, `-n`, `-w FILE` in place of the screen, `-s 128` (only the beginning of each packet), and more buffer with `-B 4096`.

**Packets of 30,000 bytes, although the MTU is 1500?** This is no fault. The kernel hands large pieces to the card, and the card cuts them (*segmentation offload*: TSO, GSO). In the other direction, small ones are joined (GRO). tcpdump looks before the cut. If you want to see the real packets, watch from another machine.

**It cannot write the file, although you are root.** We tried `-w /srv/x.dat` on 26.04 and got `Couldn't change ownership of savefile`, and there was no file. `-w /srv/x.pcap` worked. This is AppArmor again: outside of `/tmp`, `/var/tmp` and the home directories, the name must end in `.pcap` or `.cap`. Other versions say `Permission denied`. Use the right ending, or let the shell open the file: `sudo tcpdump -w - > out.dat`.

### Network namespaces

```scene
title A second machine inside the machine, only for the network
h server 0,0.6 "beans" "its own network"
v cable 50,0.6 "veth" "a cable in software"
n box 100,0.6 "Namespace" "its own network"
h -- v
v -- n
```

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
`net.ipv4.ip_forward` is 1. This is a setting of the kernel (a **sysctl**). Read it, and change it:

```console
$ sysctl net.ipv4.ip_forward
net.ipv4.ip_forward = 0
$ sudo sysctl -w net.ipv4.ip_forward=1
net.ipv4.ip_forward = 1
```

`-w` means "write". The change is gone after a restart. To keep it, write the line into a file and load all files:

```bash
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/60-router.conf
sudo sysctl --system
```

Each network namespace has its own value: `sudo ip netns exec NAME sysctl -w net.ipv4.ip_forward=1`.

**Names in a namespace.** `127.0.0.53`, the usual name server of Ubuntu, does not exist in there: each namespace has its own empty `lo`. If the file `/etc/netns/NAME/resolv.conf` exists, `ip netns exec NAME` uses it instead of the normal one. Write a real name server into it.

**Moving a card clears it.** If you move a card into a namespace, it loses its addresses and routes, and it is switched off. Configure it again inside. The way back:

```bash
sudo ip netns exec lab ip link set eth1 netns 1       # 1: the namespace of process 1, so the host
```

Then it needs its addresses again.

**The two ends of a `veth` cable belong together.** If you delete one, the other one also disappears.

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

```guess
? Small web pages open. Large ones hang for ever. `ping` works well. What is wrong?
- The server is too slow
+ Large packets get lost on the way
- DNS
! A tunnel makes the pipe a little narrower. Small letters fit through, and large parcels get stuck. If nobody reports this, both sides wait. It is one of the most beautiful faults of all, because everything "works".
```

**`martian source` in the kernel log.** A "Martian" is a packet with an address that cannot be real here, for example one that comes from the network and says it is from `127.0.0.1`. Either a route is wrong, or somebody is lying. `net.ipv4.conf.all.log_martians = 1` writes such packets into the log.

**Look from outside: `nmap`.** `ss` shows what listens. But what can a stranger reach through the firewall? `nmap` (package `nmap`) knocks on the doors of a machine. **Do this only with machines that you are allowed to test.** Scanning the machines of others can be a crime.

```console
$ nmap -sT -p 22,9998,9999 127.0.0.1
Starting Nmap 7.98 ( https://nmap.org ) at 2026-12-23 17:09 +0000
Nmap scan report for localhost (127.0.0.1)
Host is up (0.0024s latency).

PORT     STATE    SERVICE
22/tcp   open     ssh
9998/tcp filtered distinct32
9999/tcp closed   abyss

Nmap done: 1 IP address (1 host up) scanned in 1.64 seconds
```

For the test, we asked our own machine, and a firewall rule threw the packets for port 9998 away. `latency` is how long an answer took. The column `SERVICE` is only the usual name for this number, from a list. It does **not** say which program is really there. The column `STATE` is the important one:

| State | Meaning |
| --- | --- |
| `open` | A program answers |
| `closed` | The machine answers "nobody here". So the port is reachable, but empty |
| `filtered` | No answer, or only an error message from a firewall. Something is in the way, so nmap cannot say whether a program listens |

| Option | Meaning |
| --- | --- |
| `-p 1-65535` | All ports. Without it, only the 1000 most common |
| `-sS` | Send only the first packet of a connection. Fast, needs root |
| `-sT` | Make a complete connection. Works without root |
| `-sU` | UDP. Slow |
| `-sV` | Ask each service for its name and version |
| `-sn 10.0.5.0/24` | No ports: only which machines are there |

Compare the result with `sudo ss -tlnp` on the server. Something is `open` outside, and you did not expect it? Then you have found something.

**Read a capture with a mouse.** Save it with `tcpdump -w file.pcap`, copy the file to your laptop, and open it in **Wireshark**. It explains every field of every packet. `tshark -r file.pcap` is the same for the terminal.

#### Small requests work, large ones hang

A network card sends packets of at most 1500 bytes. This is the **MTU**. A **VPN** is a tunnel: it packs each packet into another, encrypted one, and sends it through the internet to a second network. On your machine, the entrance is an extra interface, for example `wg0`. The packaging needs space, so
less fits inside. A packet that is too large should cause an error message to the sender. If a firewall
drops that message, the sender waits forever. Small requests fit, and large answers hang.

```bash
ping -M do -s 1472 HOST      # 1472 bytes of data + 28 bytes of headers = 1500
tracepath HOST               # finds the largest size on the path
```

`-M do` forbids cutting the packet into pieces. If 1472 fails and 1400 works, the MTU is the cause.

**How to repair it.** There are three ways:

1. Let the message through: allow the ICMP type "fragmentation needed" in the firewall that drops it. This is the clean way.
2. Make the MTU of the tunnel smaller, so that everything fits: `sudo ip link set dev wg0 mtu 1380`. In Netplan, the key is `mtu: 1380`.
3. On the router, tell both sides of each TCP connection to send smaller pieces. This is called **MSS clamping**. The MSS is the largest amount of data in one TCP packet, and both sides agree on it in the first two packets. The [firewall page](/linux/13-firewalls/) explains the words in this rule:

```text
table ip mss {
  chain forward {
    type filter hook forward priority filter; policy accept;
    tcp flags syn tcp option maxseg size set rt mtu
  }
}
```

#### Two network cards

A request comes in through card B, but the reply follows the **default route** and leaves through card
A. A firewall that never saw the request drops the reply. Policy routing solves it: `ip rule` chooses a
routing table by the source address.

```bash
sudo ip route add default via 10.2.0.1 dev eth1 table 100
sudo ip rule add from 10.2.0.10 table 100
```

Now everything sent from the address 10.2.0.10 uses table 100, and leaves through `eth1`.

**How do the tables work together?** The number 100 is only a name for a second routing table. You may use any free number up to 252. Look at the result:

```console
$ ip rule
0:	from all lookup local
32765:	from 10.2.0.10 lookup 100
32766:	from all lookup main
32767:	from all lookup default
$ ip route show table 100
default via 10.2.0.1 dev eth1
$ ip route get 8.8.8.8 from 10.2.0.10
8.8.8.8 from 10.2.0.10 via 10.2.0.1 dev eth1 table 100 uid 0
```

The kernel goes through the rules from the smallest number to the largest, until one table has a fitting route:

- `local`: the addresses of this machine itself.
- Our new rule: only for packets **from** 10.2.0.10.
- `main`: the normal table, which `ip route` shows.
- `default`: empty on most machines.

`ip route get ... from` is the check. The answer must name `table 100` and the right card. `sudo ip rule del from 10.2.0.10` removes the rule. Without a file, all of this is gone after a restart. In Netplan, it looks like this, below the card:

```yaml
    eth1:
      addresses: [10.2.0.10/24]
      routes:
        - to: default
          via: 10.2.0.1
          table: 100
      routing-policy:
        - from: 10.2.0.10
          table: 100
```

**The reverse path filter.** The kernel can also throw away a packet because of the way back. It asks: "If I wanted to answer this sender, would I use this card?" If not, the sender address may be forged. The setting is `net.ipv4.conf.CARD.rp_filter`:

| Value | Meaning |
| --- | --- |
| `0` | No check |
| `1` | Strict: the answer must leave through the same card. With two cards, this drops good packets |
| `2` | Loose: it is enough that **some** card knows a way to the sender. This is what our test machine had |

There is also a value for `all`. The larger of the two counts. `sysctl net.ipv4.conf.all.rp_filter` reads it. Dropped packets are counted: `nstat -az TcpExtIPReversePathFilter`.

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

**Too many half-open doors.** An attacker sends thousands of `SYN` packets and never answers. Each one takes a place in the queue, until there is no room for real guests. This is a **SYN flood**. The answer of the kernel are **SYN cookies**: if the queue is full, it remembers nothing. It hides its notes in the number that it sends back. A real client returns this number, and the kernel reads its own notes from it. The log says `Possible SYN flooding on port 443. Sending cookies.` But this message can also mean: many real guests, and a queue that is too short.

**Why not simply block the attacker in the firewall?** Because you do not know the address. The attacker does not need your answer, so a false sender stands on every packet, each time another one. You would block innocent people. And if so much arrives that the **line** itself is full, nothing on your server helps any more. Then only somebody in front of you can filter: your provider, or a service against such floods (DDoS protection).

**`Address already in use`, but nobody listens.** The old program has just ended, and its last connections are still in `TIME-WAIT`. They hold the port. The right repair is in the program: it should set the option `SO_REUSEADDR` before it listens. Do not play with the timers of the kernel.

### Where is the time lost?

"The website is slow" has several possible places. `curl` measures them:

```console
$ curl -so /dev/null -w 'dns %{time_namelookup} connect %{time_connect} first byte %{time_starttransfer} total %{time_total}\n' http://archive.ubuntu.com/
dns 0.062414 connect 0.071022 first byte 0.353778 total 0.359098
```

`-s` shows no progress, `-o /dev/null` throws the page away, and `-w` prints this text at the end. The names in `%{...}` are values that curl has measured.

All values count from the start. So subtract:

1. DNS needed 62 ms.
2. The connection needed 9 ms more. This is about the time to the server and back.
3. Then the server **thought** for 283 ms.
4. The transfer needed only 5 ms.

The network is fine here. The server is slow to answer.

**How fast is the line?** Start `iperf3 -s` on one machine (the server) and `iperf3 -c HOST` on the other (package `iperf3`). It measures only the network, without the influence of disks and programs:

```console
$ iperf3 -c 10.3.0.2 -t 3
[ ID] Interval           Transfer     Bitrate         Retr  Cwnd
[  5]   0.00-1.00   sec  45.8 MBytes   383 Mbits/sec    0    526 KBytes
[  5]   1.00-2.00   sec  57.4 MBytes   481 Mbits/sec    0   1.20 MBytes
[  5]   2.00-3.03   sec  34.5 MBytes   280 Mbits/sec    0   1.20 MBytes
- - - - - - - - - - - - - - - - - - - - - - - - -
[ ID] Interval           Transfer     Bitrate         Retr
[  5]   0.00-3.03   sec   138 MBytes   382 Mbits/sec    0            sender
[  5]   0.00-3.04   sec   138 MBytes   382 Mbits/sec                  receiver
$ iperf3 -c 10.3.0.2 -t 3 -R | tail -5
[ ID] Interval           Transfer     Bitrate         Retr
[  5]   0.00-3.01   sec   198 MBytes   553 Mbits/sec    0            sender
[  5]   0.00-3.00   sec   198 MBytes   552 Mbits/sec                  receiver
```

| Part | Meaning |
| --- | --- |
| `-t 3` | Measure for 3 seconds |
| `Transfer`, `Bitrate` | The amount of data, and the speed. The line with `receiver` is what really arrived |
| `Retr` | Packets that had to be sent again. A number that grows means loss |
| `Cwnd` | How much TCP dares to send before it needs a confirmation. It gets smaller after loss |

Without an option, data goes in **one direction only**: from the client to the server. `-R` ("reverse") tests the other one, and `--bidir` both at once. Always test both, because one direction can be bad alone. The port is 5201.

**Where on the path is the problem?** `traceroute`, `tracepath` and `mtr` use a trick with the TTL. Each router lowers the TTL of a packet by 1. The router that reaches 0 throws the packet away and reports it. So the tool sends a packet with TTL 1, then with 2, then with 3, and each time the next router reveals its address.

`mtr -rwn -c 20 HOST` does this 20 times and counts:

```console
$ mtr -rwn -c 20 10.3.0.2
HOST: lab      Loss%   Snt   Last   Avg  Best  Wrst StDev
  1.|-- 10.1.0.1 45.0%    20    1.9   1.5   0.7   3.4   0.7
  2.|-- 10.2.0.2  0.0%    20    1.8   3.4   1.0  33.0   7.0
  3.|-- 10.3.0.2  0.0%    20    1.7   1.8   0.9   6.9   1.3
```

| Part | Meaning |
| --- | --- |
| `-r` | Print a report at the end, instead of a screen that changes |
| `-w` | Wide: do not cut long names |
| `-n` | Numbers, no names. `-c 20` is the number of tests |
| `Loss%`, `Snt` | The share of missing answers, and how many tests were sent |
| `Last`, `Avg`, `Best`, `Wrst` | Times in milliseconds: the last, the average, the shortest and the longest |
| `StDev` | How much the times differ. A large number means an unsteady line |

Is this line broken? **No.** Router 1 lost 45%, but everything behind it lost nothing, and all those packets went through router 1. It only answers rarely, because answering is unimportant work for a router. Now the same path with a real fault:

```console
  1.|-- 10.1.0.1  0.0%    20    1.1   1.7   0.9   5.4   0.9
  2.|-- 10.2.0.2  0.0%    20    2.2   1.6   1.1   2.3   0.4
  3.|-- 10.3.0.2 45.0%    20    1.9   1.6   1.0   2.2   0.4
```

**Only loss that continues to the last line is real.** The fault begins at the first line from which it stays. Lines with `???` or `* * *` are routers that never answer. That alone is normal.

To test how a program behaves on a slow network, add a delay on a test machine:

```console
$ sudo tc qdisc add dev lo root netem delay 100ms
$ ping -c 2 127.0.0.1 | tail -1
rtt min/avg/max/mdev = 201.421/202.278/203.135/0.857 ms
$ sudo tc qdisc del dev lo root
```

Why 200 and not 100? The question and the answer are both delayed.

**Jitter** is how much the delay changes from packet to packet. In `mtr`, it is the column `StDev`. A download does not notice it, but a telephone call does.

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

**The card drops packets when it is busy.** It has a small waiting room, the **ring**. `ethtool -g eth0` shows its size, and `sudo ethtool -G eth0 rx 4096` makes it bigger. If one CPU does all the work of the network, spread it: with more queues of the card (`ethtool -L`) or with the service `irqbalance`.

**Which driver, which firmware?** Support teams ask for it:

```console
$ ethtool -i ens3
driver: virtio_net
version: 1.0.0
firmware-version:
expansion-rom-version:
bus-info: 0000:00:03.0
...
```

Our card is a virtual one, so it has no firmware. `bus-info` is the place on the PCI bus. You use it with `lspci -s 00:03.0`.

**A fast card in a slow slot.** `sudo lspci -vv -s 00:03.0` shows two lines on a real server. `LnkCap` is what the card **can** do, and `LnkSta` is what card and slot have agreed on. `(downgraded)` means that they use less than possible. `x16` or `x4` is the number of lanes, and `8GT/s` the speed of one lane, here about 1 GB per second. So `8GT/s, x4` gives about 4 GB per second, which is 32 Gbit/s. A network card for 100 Gbit/s can never reach its speed there. Then look at the slot, at the seat of the card, and at the settings in the firmware.

**Which of the eight sockets is it?** `sudo ethtool -p enp65s0f1 30` makes the light of this card blink for 30 seconds. *We did not run it, because a virtual card has no light.*

### Bridges: a switch in software

```scene
title A switch that exists only in software
b switch 50,1.3 "br0" "the bridge"
a box 0,0 "Container 1"
c box 50,0 "Container 2"
d server 100,0 "Virtual machine"
o router 50,2.6 "Network card" "to the real cable"
a -- b
c -- b
d -- b
b -- o
```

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

| Part | Meaning |
| --- | --- |
| `va@ens3` | The cable `va`. After the `@` stands the **other end**. Here it is misleading: the kernel knows only that the other end has number 2, and `ip` looks up number 2 on this machine, which is `ens3`. But the other end lies in another namespace and is number 2 there. Such a cable has nothing to do with `ens3` |
| `master br0` | It is plugged into this switch |
| `state forwarding` | The port works and passes packets on. `disabled` means that the cable is down |
| `priority 32`, `cost 2` | Only used by STP, a method that switches use to find loops. You can ignore them |

The second list is what the switch has learned: which MAC address is behind which port. Clean up with `sudo ip netns del a`, `sudo ip
netns del b` and `sudo ip link del br0`.

**Four traps with bridges:**

- **`NO-CARRIER` and `DOWN`** on a bridge without any member that is up. This is normal. It changes with the first one.
- **The address on the card stops working.** As soon as a card belongs to the bridge, the bridge takes everything that arrives. So move the address and the default route to `br0`. Over SSH, do it in one step: with a script, or with `sudo netplan try`.
- **Two cables from one bridge to the same switch** make a circle. Broadcasts run round and multiply, until the whole network stands still (*broadcast storm*). STP is the protocol that prevents this. On a bridge that you make with `ip link`, it is off. On a bridge from Netplan, it is **on** by default. Pull one cable. If you want two, make a bond first, and put the bond into the bridge.
- **With STP on, a new member is silent for 30 seconds.** It first listens for 15 seconds, then learns for 15 seconds. A virtual machine that asks for its address in this time gets none. If no circle is possible, switch STP off: `sudo ip link set br0 type bridge stp_state 0`. For ever, with Netplan: `parameters:` and below it `stp: false` at `br0`.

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

**With Netplan.** The commands above are gone after a restart. This file makes a bond of two cards, and a VLAN on top of it:

```yaml
network:
  version: 2
  ethernets:
    eth0: {}
    eth1: {}
  bonds:
    bond0:
      interfaces: [eth0, eth1]
      parameters:
        mode: active-backup
        mii-monitor-interval: 100
      addresses: [192.0.2.10/24]
  vlans:
    bond0.20:
      id: 20
      link: bond0
      addresses: [10.20.0.10/24]
```

| Key | Meaning |
| --- | --- |
| `eth0: {}` | The card exists, but it has no settings of its own. The address belongs to the bond |
| `interfaces:` | The cards in the bond |
| `mii-monitor-interval: 100` | Check the cable every 100 milliseconds. Without it, a dead cable is not noticed |
| `id: 20`, `link: bond0` | The number of the VLAN, and the interface on which it runs |

A bridge works the same way: `bridges:`, then `br0:` with `interfaces:`. Check the file with `sudo netplan generate`, and use `sudo netplan try` over SSH.

**Is the bond healthy?** We cut the cable of the first card, `n0`, and looked:

```console
$ grep -E 'Active|MII|Interface' /proc/net/bonding/bond0
Currently Active Slave: n1
MII Status: up
MII Polling Interval (ms): 100
Slave Interface: n0
MII Status: down
Slave Interface: n1
MII Status: up
```

The bond itself is `up`, because `n1` has taken over. One card is `down`. **Nobody notices this,** since everything still works, so your monitoring must look at this file. If the second cable also fails, you are offline.

**The port of the switch must fit.** A switch can send frames with a tag (*tagged*, a trunk) or without one (*untagged*, an access port). A normal card without a VLAN interface throws tagged frames away. Everything looks connected, and nothing arrives. There are two ways: ask for an untagged port, or put the address on a VLAN interface such as `ens3.20`.

### DHCP and IPv6

**DHCP in plain words.** You come to a hotel. At the reception, you get a room number, for some days, and a note: "The exit is there, the information desk is there." **DHCP** is this reception. The machine asks at its start: "Is there a DHCP server?" Usually the router answers. It lends the machine an address for a certain time (the **lease**), and names the gateway and the DNS servers. Before the time is over, the machine asks for more.
 `networkctl status ens3` shows `Address: 10.0.2.15 (DHCPv4 via 10.0.2.2)`. An address from `169.254.0.0/16` on a normal card usually means that no DHCP server answered.

**IPv6 in plain words.** IPv4 has about 4 billion addresses, and they are used up. IPv6 addresses are four times as long, so there are enough for everything.

An address has 128 bits. It is written as eight groups of four hexadecimal digits (0 to 9 and a to f), with colons between them. Two rules make it shorter:

1. Zeros at the start of a group can go: `0db8` becomes `db8`.
2. **One** row of groups that are only zeros becomes `::`. So `2001:0db8:0000:0000:0000:0000:0000:0010` is `2001:db8::10`. Only one, because otherwise nobody could know how many zeros are missing where.

In a URL, the address needs brackets, because the port also uses a colon: `http://[2001:db8::10]:80/`.

| Address | Kind |
| --- | --- |
| Starts with `2` or `3` | **Global**: valid on the whole internet |
| `fe80::...` | **Link-local**: only on this cable. Every interface has one. You must name the interface: `ping fe80::1%ens3` |
| `fd...` | Private, like 10.0.0.0/8 in IPv4 |
| `::1` | This machine, like 127.0.0.1 |
| `ff02::1` | All machines on this cable (multicast) |
| `::` | "Any address", like 0.0.0.0. `::/0` is the default route |

A normal network is a **`/64`**: the first four groups name the network, and the other four the machine. You do not need to count hosts, because there is always enough room.

**How does a machine get its address?** Often without DHCP. The router announces "this network is `2001:db8:1:2::/64`, and I am the way out". The machine takes this first half and makes the second half by itself. This is called SLAAC. On our test machine:

```console
$ ip -6 addr show ens3
2: ens3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc pfifo_fast state UP group default qlen 1000
    inet6 fec0::5054:ff:fe12:3456/64 scope site dynamic mngtmpaddr noprefixroute
       valid_lft 86186sec preferred_lft 14186sec
    inet6 fe80::5054:ff:fe12:3456/64 scope link proto kernel_ll
       valid_lft forever preferred_lft forever
$ ip -6 route
fe80::/64 dev ens3 proto kernel metric 256 pref medium
fec0::/64 dev ens3 proto ra metric 100 expires 86185sec pref medium
default nhid 2829603871 via fe80::2 dev ens3 proto ra metric 100 expires 1585sec pref medium
```

- `dynamic`: the first half came from a router. It is valid for 86186 seconds (`valid_lft`) and is renewed before that. (`fec0::` is an old private range that QEMU still uses. On a real network, you see an address that starts with `2`.)
- `5054:ff:fe12:3456` was made from the MAC address `52:54:00:12:34:56`. Desktops use random numbers instead, so that nobody can follow them.
- `proto ra` means that the route came from an announcement of the router (Router Advertisement). The gateway has an `fe80::` address, and this is normal.
- `pref medium` is the priority that the router gave itself.

Three things to remember:

- IPv6 has no broadcast and no ARP. **Neighbour discovery** uses ICMPv6 instead: `ip -6 neigh`. A firewall that drops all ICMPv6 therefore breaks IPv6 completely.
- A second set of firewall rules is needed. A server that is closed on IPv4 can be open on IPv6.
- When a name has both kinds of address, programs normally try IPv6 first. If IPv6 is broken, the start is slow. Compare `curl -4` and `curl -6`.

**No address from DHCP?** Ask again, and watch:

| Question | Command |
| --- | --- |
| Ask for an address again | `sudo networkctl renew ens3`, or with NetworkManager `sudo nmcli connection up NAME` |
| What does the machine say about it? | `journalctl -u systemd-networkd -n 20` |
| Do question and answer really travel? | `sudo tcpdump -nn -i ens3 port 67 or port 68` |

You see only questions and no answers? Then no server hears you: a wrong VLAN, or no server at all. If the server is there and has no free address left (its *pool* is full), it does not answer either. Look into its log.

### Certificates: who is on the other side?

```scene
title A certificate is a passport for a website
b laptop 0,0.6 "Browser" "is it really you?"
s server 55,0.6 "Website" "shows a passport"
c crown 100,0.6 "CA" "the office"
step Before anything else, the office has checked the website and given it a passport. | c>s "signs" orange | hi c
step Your browser comes and asks for it. | b>s "who are you?" blue ; s>b "my passport" green | hi s
step The browser knows the seal of the office. Is it real? Does the name fit? Is it still valid? | | hi b
step All three fit. Only now does it send your password. | b>s "encrypted" green | hi b,s
```

**In plain words:** encryption alone does not help if you talk to a thief. A certificate is an **identity card** for a server. It says "I am `www.example.com`", and an office that everybody trusts has signed it. Your program checks four things, as a guard does with an identity card:

1. **Is it real?** Does the signature come from an office that I trust? Such an office is a **CA** (certificate authority).
2. **Is it for this person?** Does the name in it fit the name that I called?
3. **Is it still valid?** Is today between the first and the last day?
4. **Does it belong to the one who shows it?** The server must prove that it has the **private key** that fits the certificate.

Usually, two offices are involved. The **root CA** is known to every computer and is locked away. It signs an **intermediate CA**, and this one signs the servers. This is a **chain**: server, intermediate, root. Your computer knows only the root. So the server must send its own certificate **and** the intermediate one. This is the most frequent mistake, as you will see.

| File | What it is | Secret? |
| --- | --- | --- |
| `www.key` | The private key | **Yes.** Mode 600, never in Git |
| `www.csr` | The request: name and public key, for the CA | No |
| `www.crt` | The certificate that the CA gives back | No |
| `fullchain.pem` | The certificate, and below it the intermediate one | No |

**Get a certificate.** First make a key and a request:

```bash
openssl req -new -newkey rsa:2048 -nodes -keyout www.key -out www.csr \
  -subj '/CN=www.lab.test' -addext 'subjectAltName=DNS:www.lab.test'
```

| Option | Meaning |
| --- | --- |
| `req -new` | Make a request |
| `-newkey rsa:2048` | Make a new key too: type RSA with 2048 bits |
| `-nodes` | Do not protect the key file with a password. Otherwise, the web server would ask for it at each start |
| `-keyout`, `-out` | The file for the key, and the file for the request |
| `-subj '/CN=...'` | The subject. `CN` is the "common name" |
| `-addext 'subjectAltName=...'` | **The names that count.** Programs today read only this list and ignore `CN`. Several: `DNS:a.example,DNS:b.example` |

You send `www.csr` to the CA of your company, and you get `www.crt` back. For public websites, **Let's Encrypt** gives certificates for free, for 90 days or less, and a program such as `certbot` gets and renews them by itself. (We did not run `certbot`, because it needs a public name.)

**Read a certificate:**

```console
$ openssl x509 -in www.crt -noout -subject -issuer -dates -ext subjectAltName
subject=CN=www.lab.test
issuer=CN=Lab Intermediate CA
notBefore=Dec 23 03:49:13 2026 GMT
notAfter=Mar 23 03:49:13 2027 GMT
X509v3 Subject Alternative Name:
    DNS:www.lab.test
```

`x509` works with certificates, and `-noout` does not print the encoded block. `subject` is who it is for, `issuer` who signed it, and `notAfter` is the last moment. `-text` shows everything.

**Do the key and the certificate belong together?** After a renewal, people often mix up files, and the web server refuses to start with `key values mismatch`. Both contain the same public key, so compare it:

```console
$ openssl x509 -in www.crt -noout -pubkey | sha256sum
dbc74023acda7d092f30e77cefc96b1e7203924f2cbbe8562444cecf65c64ba3  -
$ openssl pkey -in www.key -pubout | sha256sum
dbc74023acda7d092f30e77cefc96b1e7203924f2cbbe8562444cecf65c64ba3  -
```

The same number twice: they fit.

**What does a server really send?** Ask it. `s_client` is a test client for TLS:

```bash
echo | openssl s_client -connect www.lab.test:443 -servername www.lab.test -showcerts
```

`echo |` closes the connection at once. `-connect` is the address. `-servername` is the name that you want, because one server can have many certificates (this is called SNI). `-showcerts` prints all certificates that arrive. Look at two places in the long output. Our server first had a mistake:

```text
Certificate chain
 0 s:CN=www.lab.test
   i:CN=Lab Intermediate CA
...
Verify return code: 21 (unable to verify the first certificate)
```

`s:` is the subject and `i:` the issuer. There is only number 0, the server itself. The client knows the root, but nobody told it about the intermediate CA. After the repair:

```text
Certificate chain
 0 s:CN=www.lab.test
   i:CN=Lab Intermediate CA
 1 s:CN=Lab Intermediate CA
   i:CN=Lab Root CA
...
Verify return code: 0 (ok)
```

Now each issuer is the subject of the next line, up to the root. The repair: put both certificates into one file, **the server first**: `cat www.crt intermediate.crt > fullchain.pem`. In nginx, `ssl_certificate` names this file and `ssl_certificate_key` the private key. Then reload the service. A renewed file helps only after this reload.

Why did nobody notice? **Browsers hide this mistake.** They remember intermediate certificates from other websites, or fetch them. `curl`, Python and Java do not. So "it works in my browser, but the script fails" nearly always means a missing intermediate certificate.

**The messages, and what they mean:**

| Message of curl | Cause | Repair |
| --- | --- | --- |
| `unable to get local issuer certificate (20)` | The root is not known here, **or** the server did not send the intermediate one | Look at the chain with `s_client`. Then add the CA on the client, or repair the server |
| `no alternative certificate subject name matches target hostname 'other.lab.test'` | The name is not in the certificate | Use the right name, or get a certificate with this name |
| `certificate has expired` | After `notAfter` | Renew it. Also find out why the automatic renewal failed |
| `certificate is not yet valid` | Before `notBefore`. Nearly always the clock of the client is wrong | `timedatectl` |

`curl -k` switches the check off. It is allowed as a test that separates "the network works" from "the certificate is wrong". It is **not** a repair, because then you may be talking to anybody.

**Trust the CA of your company.** The list of trusted CAs belongs to each machine. On Ubuntu:

```console
$ sudo cp root.crt /usr/local/share/ca-certificates/lab-root.crt
$ sudo update-ca-certificates
...
1 added, 0 removed; done.
```

The file name must end in `.crt`. After this, `curl` worked without an error. On Red Hat, copy the file to `/etc/pki/ca-trust/source/anchors/` and run `sudo update-ca-trust`. Add the **root**, not the certificate of the single server.

Some programs have a list **of their own**, and still fail after this:

| Program | Its list | How to change it |
| --- | --- | --- |
| Python in a virtual environment, with `requests` | The package `certifi` | `export REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt` |
| Java | A file named `cacerts` | `keytool -importcert` |
| Node.js | Built in | `export NODE_EXTRA_CA_CERTS=/path/root.crt` |
| Containers | The files **inside** the image, not of the host | Add the CA when you build the image |

**Watch the end date.** Expired certificates stop large websites every year. This command is made for monitoring:

```console
$ openssl x509 -in www.crt -noout -checkend 2592000
Certificate will not expire
```

2592000 seconds are 30 days. If the certificate ends within this time, it prints `Certificate will expire`, and the exit code is 1. 

**What if the private key was stolen?** The certificate would still be valid until its end date. The CA can **revoke** it, which means: put it on a list of blocked certificates. Many clients check this only partly or not at all, and `curl` does not do it by default. This is one reason why certificates today live only for weeks or months. After a theft: make a new key, get a new certificate, and have the old one revoked.

How a CA works inside, and TLS itself, belong to the security subject.

**A certificate that you sign yourself.** For a test, you do not need a CA. `-x509` makes a finished certificate instead of a request, and it is signed with its own key:

```console
$ openssl req -x509 -newkey rsa:2048 -nodes -days 365 -keyout k.pem -out c.pem \
    -subj /CN=www.lab.test -addext subjectAltName=DNS:www.lab.test
$ openssl x509 -in c.pem -noout -subject -issuer -dates
subject=CN=www.lab.test
issuer=CN=www.lab.test
notBefore=Dec 23 16:52:27 2026 GMT
notAfter=Dec 23 16:52:27 2027 GMT
```

`subject` and `issuer` are the same. This is how you recognize it: somebody has written their own identity card. The encryption is as good as with any other certificate. But nobody has checked who it is, so every program complains:

```console
$ curl https://www.lab.test:4433/
curl: (60) SSL certificate OpenSSL verify result: self-signed certificate (18)
```

Do not switch the check off with `-k`. Give the program this one certificate as trusted: `curl --cacert c.pem https://...`. Then we got the page. This is fine for tests and for two machines that you both control. For everything that people open in a browser, take a certificate from a CA.

**Which version of TLS?** 1.0 and 1.1 are old and unsafe. 1.2 and 1.3 are good. Ask a server for a certain one:

```bash
openssl s_client -connect www.example.com:443 -tls1_2 </dev/null
```

Our own OpenSSL does not even want to try the old ones: `-tls1_1` ended with `no protocols available`. Other weak things that a scan may find: MD5, SHA-1, 3DES and RC4. On Red Hat, the *crypto policy* switches them off for all programs at once.

**LibreSSL** is a copy of OpenSSL that the OpenBSD people take care of. `openssl version` shows which one you have.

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
3. `$C curl -s http://10.10.2.2/`. Expected: `hello from server`. (`-s` shows no progress, and `-m 3` in the next steps gives up after 3 seconds.)
4. `$C curl -m 3 http://10.10.2.2:81/`. Expected: a fast "Could not connect to server". This is how curl says `Connection refused`. `$C nc -vz 10.10.2.2 81` shows the usual words, and `echo $?` after curl shows 7.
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

1. **Router does not forward.** `ip netns exec router sysctl net.ipv4.ip_forward` shows 0. Set it to 1: `sudo ip netns exec router sysctl -w net.ipv4.ip_forward=1`.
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

```next
You ask one question after the other, and you know which silence is good news.
Two weeks of holiday. From the hotel, you want to look at the server of the second café. You type `ssh cafe2`, and the screen fills with capital letters: `WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!` Is this a harmless message, or is somebody sitting between you and the café?
/linux/12-ssh/ | SSH
```
