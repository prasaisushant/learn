---
title: Routing
description: How a router chooses the way, reading routing tables, static and floating routes, equal ways, policy routing, VRF, and tracing a path.
sidebar:
  label: Routing
  order: 14
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, iproute2, traceroute 2.1, mtr. The router table comes from FRRouting 10.5.1. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
The second branch opens. The office must reach the cash desks over there. You connect the two routers with a line. You try a ping from the office. Nothing.
On the other side, a colleague watches the packets. "They all arrive here," he says. "Every one of them." So why do you see no answer?
```

```guess
? The question arrives, and the answer does not come back. What is the most frequent reason?
- The cable works only in one direction
+ The other router does not know the way **back**
- Ping is switched off
! Everybody plans the way there. Many forget the way back. The other router got the question, wants to answer, and thinks: "Where is this address? I have no sign for it."
```

## The basics first

### A router is a crossing with signs

You drive to another city without a map. At each crossing, you look for a sign with the name of the city. You take that road. At the next crossing, you look again. You never know the whole way, and you arrive anyway.

A packet travels like this. Each router has a list of signs, the **routing table**:

```scene
title The routing table of the router in the Blue Cup, as signs
r router 50,0.8 "Router"
a cafe 0,0.8 "Café" "192.168.1.0/24"
b office 100,0 "Branch 2" "192.168.2.0/24"
c internet 100,1.6 "Everything else" "default"
r -- a "directly here"
r -- b
r -- c
```

Read it as sentences:

- "To 192.168.1.x: this street is directly at my door."
- "To 192.168.2.x: give it to the router of branch 2."
- "**Everything else**: give it to the provider."

"Everything else" is the **default route**. You know it already from your own computer. There, it was the default gateway. It is the same idea.

### One sign has three parts

```boxes
title 192.168.2.0/24 via 10.0.0.2 dev wan
row
seg 192.168.2.0/24 | for which street? | orange | 2
seg via 10.0.0.2 | to which next router? | blue | 1.5
seg dev wan | through which socket? | green | 1
```

The router names only the **next** router, not the whole way. This next router is called the **next hop**.

### If two signs fit

A packet goes to `192.168.2.50`. Two signs fit: "192.168.2.0/24" and "everything else". Which one wins?

**The more exact one.** If one sign says "Garden Street" and the other one "all other places", you follow Garden Street. In numbers: the **larger number after the `/`** wins, because it describes a smaller area.

```guess
? The signs are 10.0.0.0/8 (left), 10.1.0.0/16 (right) and default (straight on). A packet goes to 10.1.2.3. Which way?
- Left
+ Right
- Straight on
! All three fit. /16 is the most exact one. This rule has the name **longest prefix match**, and every router in the world works like this.
```

### Now solve the riddle of the second branch

```scene
title The question arrives. The answer has no sign
o laptop 0,0.6 "Office" "192.168.1.11"
r1 router 34,0.6 "Router 1"
r2 router 67,0.6 "Router 2"
k box 100,0.6 "Cash desk" "192.168.2.20"
o -- r1
r1 -- r2
r2 -- k
step Router 1 has a sign for 192.168.2.0/24. The question finds its way. | o>r1>r2>k "are you there?" | hi k
step The cash desk answers. Its street ends at router 2, so the answer goes there. | k>r2 "yes, I am" green | hi r2
step Router 2 looks for a sign to 192.168.1.0/24. **There is none**, and it has no "everything else" either. It throws the answer away. | | hi r2
step You add the missing sign: "192.168.1.0/24: to router 1". | | hi r2
step Now it works in both directions. | o>r1>r2>k "are you there?" ; k>r2>r1>o "yes, I am" green | hi o,k
```

(And if router 2 had an "everything else: to the provider"? Then the answer would run to the internet and die there, because nobody outside knows your private streets. The same fault, only better hidden.)

> **Every conversation needs two ways: there and back.** Write this sentence on a piece of paper and hang it over your desk.

### Who puts up the signs?

```cards
house | Nobody | Streets directly at the router. It knows them as soon as the socket has an address.
person | You | You type them in: **static routes**. Good for a few signs.
router | The routers themselves | They tell each other what they know: **dynamic routing**. Necessary for many signs. The next page is about this.
```

### See the way

`traceroute` shows every crossing on the way, one line for each router. It uses a clever trick: it sends packets that may only live for one crossing, then two, then three. Each router at which a packet dies sends a message back, and so betrays itself.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [OSPF](/networking/15-ospf/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A company has two lines to its branch office, "for safety". One day a digger cuts the first line. The router of the headquarters changes to the second one within a second. And still nothing works, for three hours. The packets **reach** the branch, but the router there sends the answers into the cut line.

Every packet needs a way there **and** a way back. Each router on the way decides alone. Whoever understands this can explain most of the strange faults between networks.

## Objectives

After this page you can:

- say what a router does with a packet, step by step
- read a routing table on Linux and on a router, and predict the way of any packet
- explain longest prefix, administrative distance and metric
- set static, default, host, floating and blackhole routes
- use two equal ways, routes by rule, and separate tables (VRF)
- find the place of a fault with `traceroute` and `mtr`, and not be fooled by them
- explain loops and asymmetric ways

## Prerequisites

- [Subnetting](/networking/04-subnetting/)
- [Switches and routers](/networking/10-network-devices/)

## Mental model

A router is a **signpost at a crossing**. It does not know the whole way. It only knows: "For Berlin, take the second road." At the next crossing stands the next signpost.

- Nobody asks the signpost for the **way back**. The way back needs its own signposts.
- If a signpost is wrong, travellers go in circles.
- If several signs fit, take the **most exact** one: "Berlin, Main Street" before "Berlin" before "all other places".

```mermaid
flowchart TB
  p["Packet arrives"] --> me{"Is it for me?"}
  me -->|yes| up["Give it to my own programs"]
  me -->|no| ttl["TTL minus 1"]
  ttl --> z{"TTL = 0?"}
  z -->|yes| te["Throw away, tell the sender:<br/>time exceeded"]
  z -->|no| lk{"Which route fits<br/>most exactly?"}
  lk -->|none| un["Throw away, tell the sender:<br/>net unreachable"]
  lk -->|found| arp["MAC address of the next hop (ARP),<br/>new Ethernet header, send"]
```

The **IP addresses stay the same** on the whole way. Only the MAC addresses change at each router. (NAT is an exception.)

## In depth

### Read the table of a Linux router

```console
$ on r1 ip route
10.0.12.0/30 dev to-r2 proto kernel scope link src 10.0.12.1 
10.0.13.0/30 dev to-r3 proto kernel scope link src 10.0.13.1 
10.0.24.0/30 via 10.0.12.2 dev to-r2 
10.0.34.0/30 via 10.0.13.2 dev to-r3 
10.1.0.0/24 dev lan proto kernel scope link src 10.1.0.1 
10.2.0.0/24 via 10.0.12.2 dev to-r2 metric 10 
10.2.0.0/24 via 10.0.13.2 dev to-r3 metric 200 
```

| Field | Meaning |
| --- | --- |
| `10.2.0.0/24` | The destination: for all addresses in this network |
| `via 10.0.12.2` | The **next hop**: the next router. On Linux it must be a direct neighbour |
| `dev to-r2` | Out through this port |
| `proto kernel` | Who made the route. `kernel`: by itself, because the port has an address there. Others: `static`, `dhcp`, `ospf`, `bgp`. Nothing: by hand |
| `scope link` | Direct neighbours, no router necessary |
| `src 10.0.12.1` | If the router itself sends something there, it uses this address |
| `metric 10` | With the same destination, the **smaller** number wins |
| `linkdown` | (appears if so) The cable of this port is out |

There are three ways by which a route gets into the table: **connected** (from the own address), **static** (from you), **dynamic** (from a protocol such as [OSPF](/networking/15-ospf/) or [BGP](/networking/17-bgp/)).

Ask for a decision, do not guess:

```console
$ on r1 ip route get 10.2.0.10
10.2.0.10 via 10.0.12.2 dev to-r2 src 10.0.12.1 uid 0 
    cache 
```

"To 10.2.0.10 I would go over 10.0.12.2." `uid 0` is the user who asked, `cache` a leftover from old kernels. **This is the best command for all routing questions.**

### Which route wins?

```boxes
title A packet to 10.1.2.3. The longest one that fits wins
row
seg 10.1.2.0/24 | fits, most exact: this one | green
row
seg 10.1.0.0/16 | fits, too | gray
row
seg 10.0.0.0/8 | fits, too | gray
row
seg 0.0.0.0/0 (default) | always fits, last choice | gray
```

**Rule 1: the most exact one wins (longest prefix match).** Always, whatever the metric is.

| Table | Packet to 10.2.0.10 | Packet to 10.2.7.1 | Packet to 8.8.8.8 |
| --- | --- | --- | --- |
| `10.2.0.10/32 via A` | **A** | | |
| `10.2.0.0/24 via B` | | | |
| `10.2.0.0/16 via C` | | **C** | |
| `0.0.0.0/0 via D` | | | **D** |

A route with /32 is a **host route**. `0.0.0.0/0` (`default`) fits everything and is the least exact, so it is only taken if nothing else fits: the **default route**.

**Rule 2 (only on routers with several sources): trust.** OSPF says "10.2.0.0/24 over X", a static route says "over Y". Exactly the same prefix. Then the **administrative distance** (AD) decides, a number for the trust in the source. Smaller is better:

| Source | AD (Cisco) |
| --- | --- |
| Connected | 0 |
| Static | 1 |
| eBGP | 20 |
| EIGRP (internal) | 90 |
| OSPF | 110 |
| IS-IS | 115 |
| RIP | 120 |
| EIGRP (external) | 170 |
| iBGP | 200 |
| Unknown, never used | 255 |

Why does BGP have two values? A route from *another* company (eBGP) is the real way out, so it shall win against OSPF. A route from a colleague inside (iBGP) shall not: inside, OSPF knows the way better.

**Rule 3: metric.** Within **one** source, the way with the smallest cost wins. Every protocol counts differently: OSPF uses bandwidth, RIP counts routers. So you must never compare metrics of different protocols.

**Rule 4: still equal?** Then use both (**ECMP**, see below).

### Read the table of a router

FRR and Cisco show the same thing in another form:

```console
r1# show ip route
Codes: K - kernel route, C - connected, L - local, S - static,
       R - RIP, O - OSPF, I - IS-IS, B - BGP, E - EIGRP, N - NHRP,
       T - Table, v - VNC, V - VNC-Direct, A - Babel, F - PBR,
       f - OpenFabric, t - Table-Direct,
       > - selected route, * - FIB route, q - queued, r - rejected, b - backup
       t - trapped, o - offload failure

IPv4 unicast VRF default:
C>* 10.10.1.0/24 is directly connected, lan, weight 1, 00:00:02
L>* 10.10.1.1/32 is directly connected, lan, weight 1, 00:00:02
S>* 10.10.2.0/24 [1/0] via 10.10.12.2, wan, weight 1, 00:00:02
```

(This is r1 from the lab of the page [Switches and routers](/networking/10-network-devices/).) From the long list of letters, you need `C`, `L`, `S`, `O`, `B`, and the marks `>` (chosen) and `*` (in the FIB). `r` means rejected, `q` waiting, `b` a reserve way. The others are rare protocols.

**`C` and `L`:** for each port with an address, the router makes two entries: `C`, the **network** of the port, and `L`, its **own address** (/32, with IPv6 /128). Both disappear as soon as the port goes down, and come back with it.

- **`S`**: the source. **`>`**: chosen. **`*`**: is in the fast table of the kernel or chip.
- **`[1/0]`**: administrative distance 1, metric 0.
- **`via 10.10.12.2, wan`**: next hop and port. **`weight 1`**: share, if there are several ways.
- **`00:00:02`**: age. A dynamic route that is always only seconds old is **flapping**.

Two words appear here. The **RIB** (routing information base) is the routing table in software: `show ip route`. It has the best route for each network, chosen from all protocols. (FRR also shows the losers there and marks the winner with `>`. Cisco shows only the winners. The losers stay in the lists of their protocols, for example `show ip ospf database` or `show ip bgp`, and a waiting static route only in the configuration.) The **FIB** (forwarding information base) is a copy of the winners, prepared for speed. Cisco calls its FIB **CEF**: `show ip cef`. Beside it stands the **adjacency table** with the ready Ethernet header (MAC addresses) for each next hop, made from ARP: `show adjacency detail`. So for each packet, the hardware needs only two looks.

In hardware, the FIB is in a special memory, **TCAM**. It compares with three values: 0, 1 and "does not matter", in all lines at the same time. This is perfect for prefixes and access lists. The simpler **CAM** compares only exactly, for the MAC table. TCAM is expensive and small: if it is full, there is no room for more routes or access list lines.

**What does a full TCAM look like?** `show ip route` still lists all routes, but some are missing in the hardware. Packets for these are lost, or the slow CPU must carry them. Cures: take only a default route or a part of the table from the provider, filter the very small networks, or divide the memory differently (on Cisco switches with an **SDM template**, which needs a restart).

### Static routes

```bash
sudo ip -n r1 route add 10.9.0.0/16 via 10.0.12.2
sudo ip -n r1 route add default via 10.0.12.2
sudo ip -n r1 route add 10.2.0.77/32 via 10.0.13.2
sudo ip -n r1 route del 10.9.0.0/16
```

A network, a default route, one single host over another way, and deleting. (`-n r1`: on this node of the lab.) These routes disappear at a restart. To keep them, use Netplan on servers, or FRR on routers.

**Good:** simple, no protocol, no surprises. **Bad:** nobody updates them. For 3 routers fine, for 30 not.

**Floating static route:** a second route to the same place with a worse number. It "floats" above the table and is only used if the first is gone. In our lab: `metric 10` over r2, `metric 200` over r3. On a Cisco router, the number at the end is the AD: `ip route 10.2.0.0 255.255.255.0 10.0.13.2 200`.

**Now the story from the beginning, in the lab.** We cut the cable between r1 and r2:

```console
$ sudo ip -n r1 link set to-r2 down
$ on r1 ip route get 10.2.0.10
10.2.0.10 via 10.0.13.2 dev to-r3 src 10.0.13.1 uid 0 
    cache 
$ on pc ping -c 2 -W 1 10.2.0.10
2 packets transmitted, 0 received, 100% packet loss, time 1036ms
```

r1 changed at once. But look at the other end:

```console
$ on r4 ip route get 10.1.0.10
10.1.0.10 via 10.0.24.1 dev to-r2 src 10.0.24.2 uid 0 
    cache 
```

r4 still sends the answers to r2, because **its own** cable is fine. r4 cannot know that another cable is broken. r2 has no way any more and throws them away.

A static route only notices a fault if its **own** port goes down. That is the limit of static routes, and the reason for routing protocols. There is help: **BFD**, a fast "are you there?" between two routers, or **IP SLA** on Cisco, a test ping that removes the route if it fails:

```text
R1(config)# ip route 192.0.2.10 255.255.255.255 203.0.113.1
R1(config)# ip sla 1
R1(config-ip-sla)# icmp-echo 192.0.2.10 source-interface g0/1
R1(config-ip-sla-echo)# frequency 5
R1(config-ip-sla-echo)# exit
R1(config)# ip sla schedule 1 life forever start-time now
R1(config)# track 1 ip sla 1 reachability
R1(config-track)# exit
R1(config)# ip route 0.0.0.0 0.0.0.0 203.0.113.1 track 1
R1(config)# ip route 0.0.0.0 0.0.0.0 198.51.100.1 200
```

Line by line: (1) the test target 192.0.2.10 is always reached **over provider A**. Without this line, the test would go over provider B after the change, succeed, and the route would jump back and forth. (2 to 4) Test number 1: a ping every 5 seconds. (5) Start now, and never end. (6) The **track object** 1 is "up" as long as the test succeeds. (7) The default route to A exists only while track 1 is up. (8) The floating route to B, with distance 200, takes over. Check: `show ip sla statistics`, `show track`, `show ip route`.

**An SLA test can also measure voice quality:** `udp-jitter 10.2.0.1 5000` in place of `icmp-echo` gives delay, jitter and loss. The other router must help: `ip sla responder` there. The results: `show ip sla statistics`.

### Routes to nowhere

| Route | The sender gets | Use |
| --- | --- | --- |
| `ip route add blackhole 10.3.0.0/16` | Nothing. Silence | Attack traffic, unused ranges. Cisco: `ip route 10.3.0.0 255.255.0.0 Null0` (silent only with `no ip unreachables` under `interface Null0`) |
| `unreachable 10.4.0.0/16` | "Destination Host Unreachable" | Be polite and fast |
| `prohibit 10.5.0.0/16` | "Packet filtered" | "Forbidden" |
| No route at all | "Destination Net Unreachable" | |

**A second use: no company data without encryption.** The route to a branch goes into a VPN tunnel. If the tunnel port goes down, its route disappears, and the packets follow the **default route**, unencrypted to the internet. A floating route to nowhere stops this: `ip route 10.66.0.0 255.255.0.0 Null0 250`. Its distance of 250 is so bad that it sleeps while the tunnel route is there.

A useful blackhole: a company owns 10.8.0.0/16 and uses only a part. Packets to unused parts would go to the provider over the default route, come back, go out again, until the TTL is 0. A blackhole for the whole /16 on the own router stops this. The used parts are more exact, so they still win.

### Two equal ways: ECMP

If two routes are equally good, use both (**equal-cost multipath**):

```console
$ sudo ip -n r1 route replace 10.2.0.0/24 metric 10 nexthop via 10.0.12.2 nexthop via 10.0.13.2
$ on r1 ip route show 10.2.0.0/24
10.2.0.0/24 metric 10 
	nexthop via 10.0.12.2 dev to-r2 weight 1 
	nexthop via 10.0.13.2 dev to-r3 weight 1 
```

As with bundles of cables, a **hash** decides, so that one connection stays on one way. Linux normally looks only at the two IP addresses. In our test, six connections between the same two computers all took r3. With `on r1 sysctl -w net.ipv4.fib_multipath_hash_policy=1` (inside the router of the lab, not on your own computer), the ports count too, and the connections spread. Test: `on r1 tcpdump -nn -i to-r2 'tcp[tcpflags] & tcp-syn != 0'` in a second terminal, and the same for `to-r3`, while the pc calls the server six times: `for i in 1 2 3 4 5 6; do on pc curl -s http://10.2.0.10/ >/dev/null; done`.

**And why not one packet here, one packet there?** Because then packets overtake each other. The receiver of a TCP connection thinks that one is missing and asks again and again. So the sender repeats and slows down, although nothing was lost.

**How many ways at most?** Cisco OSPF uses up to 4 equal ways if you say nothing. `maximum-paths 6` below `router ospf 1` allows more.

This explains a classic riddle: "One of eight connections hangs, the others are fine." One of the equal ways is broken, and only some hashes meet it. In large networks with several layers of routers there is one more: if all layers use the **same** hash, the second layer gets only connections with the same result, and some lines stay empty (**hash polarization**). Cure: another start value (seed) for each device.

### Routes by rule: policy routing

Normally only the **destination** counts. With **policy-based routing** (PBR), you can also use the sender, the port or a mark. "Web traffic over the cheap line, everything else over the good one":

```bash
sudo ip -n r1 route add default via 10.0.13.2 table 100
sudo ip -n r1 rule add to 10.2.0.0/24 dport 80 ipproto tcp lookup 100 priority 1000
```

The first line writes a route into a **second table** with the number 100. The second line is a rule: "For TCP to port 80 in this network, look in table 100." The rules are asked in the order of the first number:

```console
$ on r1 ip rule show
0:	from all lookup local
1000:	from all to 10.2.0.0/24 ipproto tcp dport 80 lookup 100
32766:	from all lookup main
32767:	from all lookup default
```

`local` contains the own addresses, `main` is what `ip route` shows, `default` is normally empty. Check:

```console
$ on r1 ip route get 10.2.0.10 ipproto tcp dport 80
10.2.0.10 via 10.0.13.2 dev to-r3 table 100 src 10.0.13.1 uid 0 
$ on r1 ip route get 10.2.0.10 ipproto tcp dport 22
10.2.0.10 via 10.0.12.2 dev to-r2 src 10.0.12.1 uid 0 
```

A frequent use: a server with two providers must answer over the line through which the question came. VPN programs work with rules, too. So with strange behaviour, look at `ip rule`, and not only at `ip route`.

**The rule looks at the sender?** Test it without real traffic, on the router: `ip route get 198.51.100.4 from 10.20.0.7 iif eth1`. `from` is the sender, and `iif` the port through which the packet would come in.

**Private addresses in the middle of a traceroute** (10.x, 172.16 to 172.31, 192.168.x) are normal. The routers forward your packet by its **public** destination. The private address is only the sender of the answer "time exceeded".

**On Cisco devices** it is called **PBR** (policy-based routing). A **route map** is a list "if this, then that":

```text
R1(config)# access-list 50 permit 10.1.20.0 0.0.0.255
R1(config)# route-map GUEST permit 10
R1(config-route-map)# match ip address 50
R1(config-route-map)# set ip next-hop 203.0.113.9
R1(config-route-map)# exit
R1(config)# interface g0/0
R1(config-if)# ip policy route-map GUEST
```

The access list chooses the senders (the guests), `set ip next-hop` gives them another way, and `ip policy` stands on the port where the packets come **in**. What does not match is routed normally. **Trap:** if the next hop dies but the port stays up, the traffic is lost. `set ip next-hop verify-availability 203.0.113.9 10 track 1` checks it with a test as above.

### Several routers in one: VRF

A **VRF** (virtual routing and forwarding) is to a router what a VLAN is to a switch: separate tables in one device. Customer A and customer B may both use 10.0.0.0/8 and never meet.

```bash
sudo ip -n r1 link add red type vrf table 10
sudo ip -n r1 link set red up
sudo ip -n r1 link set to-r3 master red
```

The port `to-r3` now belongs to the VRF `red`. Its route disappears from the normal table, and is in `ip route show vrf red`. Test inside with `ip vrf exec red ping ...`. The management network of a router is often in its own VRF. On Cisco: `vrf definition RED`, `address-family ipv4`, and on the port `vrf forwarding RED` (this **deletes the address of the port**, so type it again), then `show ip route vrf RED`, `ping vrf RED 10.0.0.1`. A static route inside: `ip route vrf RED 0.0.0.0 0.0.0.0 10.9.1.254`.

**Why does the management get its own VRF?** For two reasons. It has its own default route, so you still reach the device when the normal routing is broken. And users have no route to the management address at all.

**Internet for a VRF** (typical form, not run by us): `ip route vrf GUEST 0.0.0.0 0.0.0.0 203.0.113.1 global`. The word `global` says: look for the next hop in the normal table. So the guests get out, but they do not see the other routes. The way **back** to the guest network needs a route or NAT, too.

### Follow the way: traceroute and mtr

```scene
title How traceroute makes the routers betray themselves
a laptop 0,0.5 "You"
r1 router 34,0.5 "Router 1"
r2 router 67,0.5 "Router 2"
s server 100,0.5 "Server"
a -- r1
r1 -- r2
r2 -- s
step A packet with the life counter (TTL) **1**. Router 1 makes 0 of it, throws it away, and reports: "It died here." So you know router 1. | a>r1 "TTL 1" ; r1>a "died here" red | hi r1
step The next one gets TTL **2**. It dies at router 2. | a>r1>r2 "TTL 2" ; r2>r1>a "died here" red | hi r2
step With TTL **3**, it arrives at the server. Now you have the whole way. | a>r1>r2>s "TTL 3" ; s>r2>r1>a "arrived" green | hi s
```

`traceroute` uses the TTL as a trick. It sends a packet with TTL 1. The first router throws it away and complains: "time exceeded". So we know its address. Then TTL 2, and so on.

```console
$ on pc traceroute -n -q 1 -w 1 10.2.0.10
traceroute to 10.2.0.10 (10.2.0.10), 30 hops max, 60 byte packets
 1  10.1.0.1  10.110 ms
 2  10.0.12.2  1.031 ms
 3  10.0.24.2  0.629 ms
 4  10.2.0.10  1.571 ms
```

`-n`: no names, faster. `-q 1`: one packet per step instead of three. `-w 1`: wait only 1 second. `30 hops max`: gives up after 30 routers. Each line: number, address of the router, time there **and back**. Which address? A router has several, and answers with **one** of them: on Linux normally the one of the port through which the *answer* leaves. So if the way back is different, you may see an address that does not lie on the way there. Do not conclude too fast that the packet went over this port.

By default, Linux and Cisco send UDP to high ports, Windows (`tracert`) sends ping. A firewall may block one and not the other. `-I` uses ping, `-T -p 443` uses TCP to port 443, which nearly always comes through.

**How does traceroute know that it has arrived?** With UDP, it uses a high port on which no program listens. So the target answers "port unreachable". With ping, the target sends an echo reply. Then the program stops.

**Four things that fool people:**

1. **`*` in the middle, but later lines are fine:** harmless. This router does not answer, or its answer finds no way back. Many routers send only few such messages per second.
2. **`*` until the end:** from there on, something is broken, **or** the answers from there have no way back. The fault may be on the way back.
3. **One step is slow, the next ones are fast:** harmless. The router was busy with other things (control plane). Only if **all following** steps are slow too, this place matters.
4. **You see only the way there.** The way back may be different. Do the same test from the other side.

`mtr` repeats this all the time and counts losses:

```console
$ on pc mtr -n -r -c 5 10.2.0.10
Start: 2026-12-23T08:02:27+0000
HOST: lab                         Loss%   Snt   Last   Avg  Best  Wrst StDev
  1.|-- 10.1.0.1                   0.0%     5    1.6   1.8   1.1   3.3   0.9
  2.|-- 10.0.13.2                  0.0%     5    3.4   1.9   1.0   3.4   0.9
  3.|-- 10.0.34.2                  0.0%     5    1.5   1.5   1.1   2.6   0.6
  4.|-- 10.2.0.10                  0.0%     5    0.6   1.9   0.6   3.7   1.2
```

`-r`: report, print once at the end. `-c 5`: five rounds. **Loss%** is lost packets, **Snt** sent ones. **Last, Avg, Best, Wrst** are times in milliseconds: last, average, best, worst. **StDev** is how much they vary (jitter). **Loss counts only if it continues to the last line.**

The answers come from **ICMP**, the messenger service of IP:

| ICMP type | Name | Typical cause |
| --- | --- | --- |
| 0 / 8 | Echo reply / echo request | `ping` |
| 3, code 0 | Net unreachable | No route |
| 3, code 1 | Host unreachable | No ARP answer from the last router's neighbour |
| 3, code 3 | Port unreachable | No program on this UDP port |
| 3, code 4 | Fragmentation needed | Packet too big: [MTU](/networking/19-tcp-performance/) |
| 3, code 13 | Administratively prohibited | A firewall that says so |
| 5 | Redirect | "There is a better router in your own network" |
| 11 | Time exceeded | TTL is 0: traceroute, or a loop |

**Cisco writes these answers as letters** into its traceroute: `!H` = host unreachable, `!N` = network unreachable, `!A` = forbidden, mostly by an access list, and `*` = no answer in time.

**How does the sender know which packet is meant?** Every ICMP error carries a piece of the packet that caused it: its IP header and at least the next 8 bytes. In these 8 bytes are the port numbers. So the computer, a NAT router and a firewall can find the right connection.

**Redirect** comes when a packet leaves the router through the same port through which it came in: the sender could have asked the other router directly. An attacker can send false ones and lead traffic to himself. So it is often switched off, on two sides. The **router** no longer sends them: Cisco `no ip redirects` at the port, Linux `send_redirects=0`. The **computer** no longer believes them: Linux `net.ipv4.conf.all.accept_redirects=0` **and** the same for each card, for example `net.ipv4.conf.eth0.accept_redirects=0`. On a computer that is not a router, `all` alone is not enough.

### Loops and different ways back

**Routing loop:** r1 says "over r2", r2 says "over r1". The packet runs between them until the TTL is 0:

```console
 1  10.1.0.1  8.459 ms
 2  10.0.12.2  0.997 ms
 3  10.1.0.1  0.732 ms
 4  10.0.12.2  0.326 ms
 5  10.1.0.1  0.205 ms
```

The same two addresses in turn: this is always a loop. `ping` says "Time to live exceeded".

**The same address several times in a row** (not in turn) is something else. Behind a NAT, all inner routers may answer under **one** public address. This is no loop.

**Asymmetric routing:** there over A, back over B. For routers, this is normal and fine. On the internet, it is the usual case. But a **stateful firewall** that sees only one direction blocks the connection, because for it, the answer belongs to nothing.

**Ping works, but TCP does not?** This can still be asymmetric routing. Many firewalls let ping pass with a simple rule, but throw away a SYN-ACK if they have never seen the SYN.

**It can also fill a whole VLAN.** Two routers, R1 and R2, serve one VLAN. The PCs send only to R1, but the answers come back over R2. The switch at R2 never sees a frame **from** the PC, so after 300 seconds it forgets the port. R2 itself remembers the MAC address for four hours. So R2 sends, the switch does not know the port, and every answer goes to **all** ports (**unicast flooding**). The cure: on R2, `arp timeout 300` on the interface, so that both forget at the same time. Or lead both directions over the same router.

**Reverse path filter:** a router may check: "Would I send answers to this sender through the same port?" If not, the packet is thrown away as forged (`net.ipv4.conf.all.rp_filter`: 1 = strict, 2 = loose, the sender must be reachable somehow, 0 = off). Ubuntu uses 2. In our first version of this lab, step 3 in `traceroute` was a `*`, because r1 had no route to 10.0.24.0/30, the network from which r4 answered. With the filter, r1 threw these answers away.

**The name of this check is uRPF** (unicast reverse path forwarding). At Cisco, on the interface: `ip verify unicast source reachable-via rx` is **strict** (the way back must lead through this port), `... reachable-via any` is **loose** (any way back is enough). Strict breaks networks with two providers, because there the way back is often the other line.

### A Linux machine as a router

Linux forwards packets only if you allow it: `sudo sysctl -w net.ipv4.ip_forward=1` (for ever: a file in `/etc/sysctl.d/`). A virtual machine, a container host or a VPN server needs this. If "everything is configured and nothing passes", check this first.

### On Cisco devices

```text
R1(config)# ip route 10.2.0.0 255.255.255.0 10.0.12.2
R1(config)# ip route 10.2.0.0 255.255.255.0 10.0.13.2 200
R1(config)# ip route 0.0.0.0 0.0.0.0 203.0.113.1
R1(config)# ip route 10.2.0.77 255.255.255.255 GigabitEthernet0/1 10.0.13.2
R1(config)# ip route 10.8.0.0 255.255.0.0 Null0
```

Normal, floating (AD 200), default, host route with port and next hop, blackhole.

**Three ways to write a static route:**

| Form | What the router does | Use |
| --- | --- | --- |
| Only the **next hop** | Looks up the next hop itself in the table, until it finds a connected port. This is a **recursive lookup**. So at Cisco the next hop need not be a direct neighbour. If it can no longer be found, the route disappears from the table | The normal case |
| Only the **port** | Thinks that everything is directly there. On Ethernet, it asks by ARP for **each** target address. This works only if the neighbour answers for others (proxy ARP) | Only on point-to-point lines |
| **Both** (fully specified) | No lookup, no doubt | With IPv6 link-local neighbours, and with two similar lines |

**The same with IPv6** (first `ipv6 unicast-routing`):

```text
R1(config)# ipv6 route 2001:db8:2::/64 2001:db8:f::2
R1(config)# ipv6 route 2001:db8:2::/64 2001:db8:e::2 200
R1(config)# ipv6 route ::/0 g0/1 fe80::2
R1(config)# ipv6 route 2001:db8:2::77/128 2001:db8:e::2
R1# show ipv6 route static
S   ::/0 [1/0]
     via FE80::2, GigabitEthernet0/1
S   2001:DB8:2::/64 [1/0]
     via 2001:DB8:F::2
S   2001:DB8:2::77/128 [1/0]
     via 2001:DB8:E::2
```

Normal, floating, default, host route (/128). The floating one is not in the table, because the better one is alive. It appears when `2001:db8:f::2` is no longer reachable.

Three typical faults: (1) a link-local next hop **without** a port: the router refuses the command. (2) A wrong prefix, `2001:db8:2::/48` in place of `/64`: `show ipv6 route 2001:db8:2::10` shows which route really wins. (3) The route is in the configuration but not in the table: its next hop is not reachable, or a route with a smaller distance exists.

```text
R1# show ip route
Gateway of last resort is 203.0.113.1 to network 0.0.0.0

S*    0.0.0.0/0 [1/0] via 203.0.113.1
      10.0.0.0/8 is variably subnetted, 4 subnets, 3 masks
C        10.1.0.0/24 is directly connected, GigabitEthernet0/0
L        10.1.0.1/32 is directly connected, GigabitEthernet0/0
S        10.2.0.0/24 [1/0] via 10.0.12.2
O        10.7.0.0/16 [110/20] via 10.0.13.2, 00:01:12, GigabitEthernet0/2
```

- `Gateway of last resort`: the default route. `is not set` means there is none.
- `S*`: here, the star means "candidate for the default route" (different from FRR).
- `variably subnetted`: only a headline: in 10.0.0.0/8 there are 4 routes with 3 different masks.
- `[110/20]`: AD 110, metric 20. Then age and port.

**The letters of Cisco:**

| Code | Source | Code | Source |
| --- | --- | --- | --- |
| `C`, `L` | Connected, own address | `O` | OSPF, same area |
| `S`, `S*` | Static, default route | `O IA` | OSPF, other area |
| `R` | RIP | `O E1`, `O E2` | OSPF, from outside |
| `D` | EIGRP | `B` | BGP |
| `EX` (`D EX`) | EIGRP, from outside | `i` | IS-IS |

**`D` for EIGRP** comes from its algorithm DUAL, because E was already taken. In FRR it is `E`.

| Task | Command |
| --- | --- |
| Which route for this address? | `show ip route 10.2.0.10`, `show ip cef 10.2.0.10` |
| Only static ones | `show ip route static` |
| Ping from another own address, with size, without fragments | `ping 10.2.0.10 source g0/0 size 1500 df-bit` |
| **Extended ping** | Type only `ping`. The router asks: protocol, target address, repeat count, size, timeout, then `Extended commands [n]: y` for source address and DF bit. Example on the page [Troubleshooting](/networking/43-troubleshooting/) |
| Trace | `traceroute 10.2.0.10` (stop with Ctrl+Shift+6) |
| Settings of the protocols | `show ip protocols` |

**Look for all routes inside a range:** `show ip route 10.0.0.0 255.0.0.0 longer-prefixes` lists 10.0.0.0/8 and every smaller network in it. `show ip route summary` only counts the routes, per source.

The signs in a Cisco ping: `!` answer, `.` no answer in time, `U` unreachable, `M` could not fragment, `&` TTL exceeded, `Q` "send more slowly" (an old message, source quench). `!A` or `A` (administratively prohibited, an access list) appears in `traceroute`. The first sign is often a `.`, because ARP needed time.

## Worked example

**Problem:** "From the headquarters (10.1.0.0/24), I can ping the router in Rome (10.7.0.1), but not the server behind it (10.7.0.50). The colleague in Rome can ping the server."

1. **There:** `ip route get 10.7.0.50` on our PC and on our router: correct. The router in Rome answers, so the way there and back works for the router itself.
2. **The last step:** the router in Rome has the server in its ARP table. So they see each other.
3. **Back:** what does the **server** do with an answer to 10.1.0.10? On the server: `ip route get 10.1.0.10` says `via 10.7.0.254`. The gateway is .254. But our line ends at .1!
4. .254 is an old internet router. It has no route to 10.1.0.0/24 and sends the answer to the internet, where it dies.
5. **Why does the colleague have no problem?** The colleague is in the same network. No gateway is needed.
6. **Repair:** either the gateway of the server becomes .1, or .254 gets a static route: 10.1.0.0/24 via 10.7.0.1. The second one helps all servers at once.

"I can reach the router but not the device behind it" nearly always means: the device has a wrong gateway, or its own firewall.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

```mermaid
flowchart LR
  pc["pc<br/>10.1.0.10"] --- r1
  r1 ---|"10.0.12.0/30"| r2
  r1 ---|"10.0.13.0/30"| r3
  r2 ---|"10.0.24.0/30"| r4
  r3 ---|"10.0.34.0/30"| r4
  r4 --- server["server<br/>10.2.0.10"]
```

In each /30 network, the router with the smaller number has the address .1.

1. `sudo ./14-routing/setup.sh`
2. `on r1 ip route`. Which way will a packet to the server take? Check with `on r1 ip route get 10.2.0.10` and with `on pc traceroute -n 10.2.0.10`.
3. **Cut a line:** `sudo ip -n r1 link set to-r2 down`. Ping fails. Find the reason yourself with `ip route get` on r1 and r4.
4. **Repair the way back:** `sudo ip -n r4 route del 10.1.0.0/24 metric 10`. Now the second route on r4 is used, and ping works. `traceroute` shows 10.0.13.2 and 10.0.34.2.
5. `sudo ./14-routing/teardown.sh`, and `setup.sh` again.
6. **Longest prefix:** `sudo ip -n r1 route add 10.2.0.10/32 via 10.0.13.2 metric 5000`. Which way now, in spite of the bad metric? Delete it again with `route del`.
7. **ECMP and policy routing:** try the commands from the sections above, and check each with `ip route get`.
8. **Routes to nowhere:** `sudo ip -n r1 route add blackhole 10.3.0.0/16`, then `unreachable 10.4.0.0/16` and `prohibit 10.5.0.0/16`. Compare `on pc ping -c 1 -W 1 10.3.0.1`, 10.4.0.1, 10.5.0.1 and 10.9.9.9.
9. `sudo ./14-routing/teardown.sh`

## Exercises

**Recall**

1. In which order do prefix length, metric and administrative distance decide?
2. Which addresses in a packet change at each router, and which do not?
3. What does `[110/30]` mean?

**Apply**

4. A table contains `10.0.0.0/8 via A`, `10.4.0.0/14 via B`, `10.5.0.0/16 via C`, `0.0.0.0/0 via D`. Where do 10.5.1.1, 10.6.1.1, 10.9.1.1 and 11.0.0.1 go?
5. Write the Linux and the Cisco command for: network 172.16.8.0/22 behind 10.0.12.2.
6. In the lab: make traffic from server to pc go over r3 and from pc to server over r2. Prove it.

**Troubleshoot**

7. `traceroute` shows 10.0.0.1, 10.0.0.2, 10.0.0.1, 10.0.0.2 ... What is it, and on which two devices do you look?
8. `mtr` shows 40 % loss at step 3 and 0 % at steps 4 to 9. A provider is blamed for step 3. Right?
9. A new Linux router has perfect routes, but nothing passes. What do you check?

**Design**

10. A branch has a fibre line and a 5G line. What do you need so that the change works automatically in **both** directions?
11. When are static routes enough, when do you need a protocol?
12. A provider wants to serve 50 customers with one router. All use 192.168.1.0/24. How?

<details>
<summary>Solutions</summary>

1. Prefix length first, always. Then administrative distance (between sources), then metric (within a source).
2. MAC addresses change, the TTL falls by 1 (and so the header checksum). IP addresses and ports stay, without NAT.
3. Administrative distance 110 (OSPF), metric 30.
4. 10.5.1.1: C. 10.6.1.1: B (10.4.0.0/14 goes from 10.4 to 10.7). 10.9.1.1: A. 11.0.0.1: D.
5. `ip route add 172.16.8.0/22 via 10.0.12.2`. `ip route 172.16.8.0 255.255.252.0 10.0.12.2`.
6. On r4, delete the route over r2: `sudo ip -n r4 route del 10.1.0.0/24 metric 10`. Then `on pc traceroute -n 10.2.0.10` shows r2, `on server traceroute -n 10.1.0.10` shows r3. Ping works.
7. A loop between the devices with 10.0.0.1 and 10.0.0.2. Look with `ip route get DESTINATION` on both: each points to the other.
8. No. The loss does not continue. The router at step 3 only answers rarely.
9. `sysctl net.ipv4.ip_forward`, then the forward rules of the firewall, then the way back.
10. Both sides must notice the fault: a routing protocol (OSPF or BGP) over both lines or tunnels, or static routes with a check (BFD, IP SLA) on **both** sides.
11. Static: few routers, one way, end of the network (stub). Protocol: several ways, many networks, changes.
12. One VRF for each customer. The addresses may then be equal.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `setup.sh`, then `sudo ./14-routing/break.sh`.

**What the user reports:** pc: "I can't reach the server 10.2.0.10." There are two faults on two different routers.

<details>
<summary>Solution</summary>

1. `on pc traceroute -n -m 8 10.2.0.10` (`-m 8`: at most 8 steps) shows 10.1.0.1 and 10.0.12.2 in turn: a loop between r1 and r2.
2. `on r1 ip route get 10.2.0.10`: via 10.0.12.2 (r2), as planned. `on r2 ip route get 10.2.0.10`: via 10.0.12.1, back to r1. Wrong. Repair: `sudo ip -n r2 route replace 10.2.0.0/24 via 10.0.24.2`.
3. The loop is gone, but `traceroute` shows `*` after r2, and ping fails. So look from the other side. `on r4 tcpdump -nn -i lan icmp` shows the request to the server **and** the reply. The reply arrives at r4, and then r4 sends it back into the same network: "ICMP redirect 10.1.0.10 to host 10.2.0.10".
4. `on r4 ip route get 10.1.0.10`: `via 10.2.0.10 dev lan`. Why? `on r4 ip route` has a route `10.1.0.0/28 via 10.2.0.10`. It is more exact than the right /24, and the pc (.10) is in this /28.
5. Repair: `sudo ip -n r4 route del 10.1.0.0/28`. Ping works.

A PC with the address 10.1.0.20 would have had no problem with the second fault. "Only some computers" often means a route or a mask that is too small.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A packet goes to 10.1.2.3. Which route wins?
- 10.0.0.0/8 with metric 1
+ 10.1.2.0/24 with metric 500
- 0.0.0.0/0 with metric 0
! The longest prefix wins. The metric counts only for the same prefix.

? What is the administrative distance of OSPF? Type the number.
= 110
! Static 1, eBGP 20, EIGRP 90, RIP 120.

? Which addresses change at every router?
- The IP addresses
+ The MAC addresses
- The port numbers
! A new Ethernet header is made for each cable.

? What is a floating static route?
- A route without a next hop
+ A second route with a higher distance, used only if the first is gone
- A route that changes its address
! For example `ip route ... 200`.

? Which Linux command tells the decision for one address: `ip route ___ 10.2.0.10`? Type the missing word.
~ get
! It shows next hop, port and source address.

? `traceroute` shows a `*` at step 4, and steps 5 to 8 are normal. What does it mean?
- The line is broken at step 4
+ Router 4 does not answer such packets. It is harmless
- There is a loop
! Otherwise nothing after it would work.

? What does a router do with a packet whose TTL becomes 0?
+ It throws it away and sends "time exceeded"
- It sends it to the default route
- It sets the TTL to 64 again
! This ends loops and makes traceroute possible.

? Ping there works for the router but not for the server behind it. What is the most likely reason?
- The router has no route
+ The server has a wrong gateway or its own firewall
- The cable of the PC is broken
! The way back starts at the server.

? What do you use to keep the routing tables of two customers in one router apart? Type the abbreviation.
~ vrf
! Virtual routing and forwarding.

? Which setting lets Linux pass packets on: `net.ipv4.___ = 1`? Type the missing word.
~ ip_forward
! Without it, Linux is only a host.
```

## Common mistakes

- **Thinking only of the way there.**
- **On Linux: a next hop that is not a direct neighbour.** The error is "Nexthop has invalid gateway".
- **Comparing metrics of different protocols.**
- **Blaming a router because of a `*` or one slow line** in `traceroute`.
- **Forgetting the more exact route.** A forgotten /28 beats every correct /24.
- **Two default routes** with the same metric after connecting to a second network, such as Wi-Fi and cable.

## In production

- **Cloud:** each subnet has a **route table**. "Public subnet" only means: its default route points to an internet gateway. See [Cloud networking](/networking/38-cloud-networking/).
- **Kubernetes:** every node has a network for its Pods. Routes on all nodes say where it is, set by the network plugin: [Kubernetes networking](/networking/37-kubernetes-networking/).
- **VPN clients** install routes and rules. "Split tunnel" and "full tunnel" are only a question of the routes.
- **Servers with two cards** need policy routing, or they answer through the wrong one.

## Oral questions

1. *What does a router do with a packet? Every step, please.* Strong answer: for me or not, TTL, longest match, ARP, new frame, ICMP errors. ([Mental model](#mental-model))
2. *Three routes fit. How is one chosen?* Strong answer: prefix, distance, metric, ECMP. ([Which route wins](#which-route-wins))
3. *One line of two is cut and the connection is dead. Why?* Strong answer: way back, static routes see only their own port, BFD or a protocol. ([Static routes](#static-routes))
4. *How does traceroute work, and how can it lie?* Strong answer: TTL, ICMP, silent routers, way back, UDP against TCP. ([Follow the way](#follow-the-way-traceroute-and-mtr))
5. *What is asymmetric routing, and whom does it hurt?* Strong answer: normal for routers, breaks stateful firewalls and strict rp_filter. ([Loops and ways back](#loops-and-different-ways-back))

## Cheat sheet

| Task | Linux | Cisco, FRR |
| --- | --- | --- |
| Table | `ip route` | `show ip route` |
| Decision | `ip route get ADDRESS` | `show ip route ADDRESS` |
| Add | `ip route add NET via HOP` | `ip route NET MASK HOP` (FRR: `NET/LEN HOP`) |
| Default | `ip route add default via HOP` | `ip route 0.0.0.0 0.0.0.0 HOP` |
| Backup | `... metric 200` | `... 200` |
| Blackhole | `ip route add blackhole NET` | `ip route NET MASK Null0` |
| Rules | `ip rule`, `ip route show table 100` | `route-map` with `ip policy` |
| VRF | `ip route show vrf red` | `show ip route vrf RED` |
| Way | `traceroute -n`, `mtr -n` | `traceroute` |
| Forward | `sysctl net.ipv4.ip_forward` | `ip routing` (on switches) |

| AD | Connected 0, static 1, eBGP 20, EIGRP 90, OSPF 110, IS-IS 115, RIP 120, iBGP 200 |
| --- | --- |

## Primary sources

- [`ip-route(8)`](https://man7.org/linux/man-pages/man8/ip-route.8.html), [`ip-rule(8)`](https://man7.org/linux/man-pages/man8/ip-rule.8.html), [Linux VRF](https://docs.kernel.org/networking/vrf.html)
- [RFC 1812: requirements for IPv4 routers](https://www.rfc-editor.org/rfc/rfc1812), [RFC 792: ICMP](https://www.rfc-editor.org/rfc/rfc792)
- [Cisco: administrative distance](https://www.cisco.com/c/en/us/support/docs/ip/border-gateway-protocol-bgp/15986-admin-distance.html)
- [`traceroute(8)`](https://man7.org/linux/man-pages/man8/traceroute.8.html), [`mtr(8)`](https://manpages.ubuntu.com/manpages/noble/man8/mtr.8.html)

```next
You can read a routing table, choose the right sign, and you never forget the way back.
Three branches are easy. But with twenty branches and fifty lines, you would type hundreds of signs. And when an excavator cuts a line at night, who changes them all? The routers can do it themselves, in about a second. They only have to talk to each other.
/networking/15-ospf/ | OSPF
```
