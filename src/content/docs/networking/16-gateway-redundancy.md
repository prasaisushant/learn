---
title: Gateway redundancy
description: Two routers with one common address, VRRP, HSRP and GLBP, priorities, preemption, tracking, and split brain.
sidebar:
  label: Gateway redundancy
  order: 16
---

*Tested on Ubuntu 26.04.1 LTS with keepalived 2.3.4. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
You bought a second router for the head office, for 2000 euros. "Now nothing can happen to us," says Mira. She smiles and pulls the plug of the first router.
Everything is offline. The second router is running, healthy, and completely useless.
```

```guess
? Why does the PC not simply use the second router?
- It is too slow for that
+ In its settings stands only one gateway address, and this address is dead
- The second router needs a licence
! A PC is simple. It sends everything to the one address that it knows. So we need a trick on the side of the **routers**.
```

## The basics first

### The trick: an address that belongs to nobody

If you call your doctor at night, you dial one number. Sometimes Doctor A answers, sometimes Doctor B. You do not care. The **number** is always the same, and somebody behind it has duty.

We do the same with the gateway. We invent an address that belongs to **neither** router, and the PCs get this one:

```scene
title Two routers share one address
p laptop 0,0.9 "PC" "gateway: 10.1.0.1"
s switch 33,0.9 "Switch"
a router 72,0 "Router A" "10.1.0.2"
b router 72,1.8 "Router B" "10.1.0.3"
i internet 100,0.9 "Internet"
p -- s
s -- a
s -- b
a -- i
b -- i
step Router A has duty. It answers for the common address **10.1.0.1**. | p>s>a>i "to the internet" | hi a
step Every second, A tells B: "I am here." B only listens. | a>b "I am here" green | hi b
step The power of router A fails. B hears nothing any more. Three seconds. | | hi b
step B decides: "Now I have duty." It takes over the address 10.1.0.1 **and** tells the switch about it. | b>s "10.1.0.1 is here now" orange | hi b
step The PC sends to 10.1.0.1, as always. It has noticed nothing. | p>s>b>i "to the internet" green | hi p
```

- The common address is the **virtual IP address**, or VIP.
- The router with duty is called **master** or **active**. The other one is **backup** or **standby**.
- The best-known protocols for it are **VRRP** (open standard) and **HSRP** (Cisco). The idea is the same.

### Who has duty first?

Each router gets a number, the **priority**. The higher one wins. So you decide which of them does the work on normal days.

```guess
? Router A is alive, but its line to the internet is cut. B is healthy. What happens without further settings?
- B takes over at once
+ Nothing. A still says "I am here", keeps the duty, and all PCs are offline
! A doctor who picks up the phone but has no car does not help you. So a good setup also watches the line **behind** the router. This is called **tracking**, and you will find it below.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [BGP and the internet](/networking/17-bgp/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

You buy a second router, so that the office survives when the first one dies. One night it dies. And in the morning, nobody can work, although the second router runs perfectly.

The reason: every PC has **one** default gateway, 10.1.0.1. That was the address of the dead router. A PC does not search for another one. So the address itself must be able to **move**.

## Objectives

After this page you can:

- explain a virtual address, and how it moves from one router to another
- compare VRRP, HSRP and GLBP
- read who is active and why
- plan priority, preemption and tracking
- explain why ARP is important for the change
- recognize and prevent "split brain"

## Prerequisites

- [Routing](/networking/14-routing/)
- [Ethernet and ARP](/networking/06-ethernet-and-arp/)

## Mental model

A doctor's office with two doctors and **one emergency number**. Doctor A has the emergency phone tonight. Every hour, A sends a short message to B: "I am here." If the message is missing three times, B takes over the number. The patients call the same number as always and notice nothing.

```mermaid
flowchart LR
  pc["pc<br/>gateway 10.1.0.1"] --- sw1
  sw1 --- r1["r1: 10.1.0.2<br/>+ 10.1.0.1 (active)"]
  sw1 --- r2["r2: 10.1.0.3<br/>(waits)"]
  r1 --- sw2
  r2 --- sw2
  sw2 --- server
  r1 -.->|"every second: I am here, priority 110"| r2
```

The emergency number is the **virtual IP address** (**VIP**). The general name for such protocols is **FHRP**: first hop redundancy protocol.

## In depth

### VRRP step by step

**VRRP** (Virtual Router Redundancy Protocol) is the open standard. Both routers have their own address. In addition, they form a group with a number (**VRID**) and share the virtual address.

1. Each router has a **priority** (1 to 254, normal 100). The highest becomes **master**, the others are **backup**.
2. The master carries the virtual address and sends an **advertisement** every second, to the group 224.0.0.18.
3. If the backup hears nothing for a bit more than 3 seconds, it becomes master itself. (Exactly: 3 × the interval + a small extra time, the **skew time**: (256 − priority) ÷ 256 seconds. With priority 100, this is 3.6 seconds. So the backup with the **highest** priority is the first.)
4. The new master takes the virtual address and calls loudly: "10.1.0.1 is here now!" This is a **gratuitous ARP**. All PCs and switches correct their tables.

(255 is reserved for a router that owns the address as its real one.)

Here is a normal advertisement in our lab, recorded with `tcpdump -v`:

```console
10.1.0.2 > 224.0.0.18: VRRPv2, Advertisement, vrid 10, prio 110, authtype none, intvl 1s, length 20, addrs: 10.1.0.1
```

`vrid 10`: the group. `prio 110`: the priority. `authtype none`: no password. `intvl 1s`: every second. `addrs`: the virtual address. VRRP is an own IP protocol with the number **112**.

And this is a handover. We stopped the program on r1:

```console
08:06.256 10.1.0.2 > 224.0.0.18: VRRPv2, Advertisement, vrid 10, prio 0, ... addrs: 10.1.0.1
08:06.894 10.1.0.3 > 224.0.0.18: VRRPv2, Advertisement, vrid 10, prio 100, ... addrs: 10.1.0.1
08:06.895 02:00:00:00:00:07 > ff:ff:ff:ff:ff:ff, ARP, Request who-has 10.1.0.1 (ff:ff:ff:ff:ff:ff) tell 10.1.0.1
```

(Shortened.) **`prio 0`** is a polite goodbye: "I stop now." r2 did not wait 3 seconds, but took over after 0.6 seconds. The third line is the gratuitous ARP: "Who has 10.1.0.1? Tell 10.1.0.1." It sounds silly, but everybody who hears it writes down the MAC address of the sender. A ping that ran during this lost nothing.

Then we pulled the cables of r1, without a goodbye. This time, the ping had a hole of **2.7 seconds**. Less than the 3.6 seconds, because they count from the **last message**, and a part of the second had already passed. And the 0.6 seconds after the goodbye are the skew time.

### What the PC sees

```console
$ on pc ip neigh
10.1.0.2 dev eth0 lladdr 02:00:00:00:00:05 STALE 
10.1.0.1 dev eth0 lladdr 02:00:00:00:00:07 REACHABLE 
10.1.0.3 dev eth0 lladdr 02:00:00:00:00:07 STALE 
```

After the change, 10.1.0.1 has the MAC address of r2 (`…:07`). `keepalived` uses the real MAC addresses of the routers. So all PCs must learn the new one.

Real routers do it more cleverly: they use a **virtual MAC address** that moves with the IP address. Then no PC has to learn anything. Only the switch must see that the MAC address is now behind another port. The virtual MAC contains the number of the group:

| Protocol | Virtual MAC | Group 10 = hex 0a |
| --- | --- | --- |
| VRRP | `00:00:5e:00:01:XX` | `00:00:5e:00:01:0a` |
| HSRP version 1 | `00:00:0c:07:ac:XX` | `00:00:0c:07:ac:0a` |
| HSRP version 2 | `00:00:0c:9f:fX:XX` | `00:00:0c:9f:f0:0a` |
| GLBP | `00:07:b4:00:XX:YY` | YY: the number of the router in the group |

**Traceroute shows another address than the gateway?** Your PC has 10.1.0.1 as gateway, but the first line shows 10.1.0.2. This is normal. A router sends "time exceeded" from its **own real** address. So you even see which of the two is active.

If you see such an address in an ARP table, you know: here is a virtual gateway.

### Preemption: should the old one come back?

r1 has 110, r2 has 100. r1 dies, r2 takes over. An hour later r1 is back. With **preemption**, r1 takes the address again. VRRP does this by default, HSRP does not.

- For it: you always know which one is active. The traffic follows your plan.
- Against it: a second change. And if r1 restarts every five minutes because of a fault, the address moves each time.

A good compromise is a **delay**: come back only after 5 minutes, when routing protocols are ready too.

### Tracking: alive, but useless

r1 is alive and sends its messages to the PCs. But its line to the **internet** is dead. The group sees nothing, and all packets go into nothing.

With **tracking**, the router watches something else: a port, a route, or a ping. If it fails, the router lowers its own priority: 110 - 20 = 90. Now r2 has more (100) and takes over. **The reduction must be bigger than the difference,** and preemption must be on.

In our lab, the two sides (`lan` and `wan`) are in a **sync group**: if one side loses, the other side gives up too. Otherwise requests could go over r1 and answers over r2.

### Split brain: both think they are the master

```scene
title Both are healthy, but they cannot hear each other
a router 5,0.5 "Router A" "I have duty!" red
b router 95,0.5 "Router B" "I have duty!" red
a -x b "messages are blocked"
```

If the routers **do not hear** each other, both become master. Now two devices have the same address. Reasons:

- a firewall on the router blocks protocol 112 or the group 224.0.0.18
- different group numbers, passwords or versions
- the switch between them is divided or filters multicast

**An attack looks the same:** somebody in the office starts a program that says "priority 255, I am the gateway", and all traffic goes through his laptop. Protection: a password in the messages (`standby 10 authentication md5 key-string SECRET`), and an access list at the ports of users that blocks HSRP (UDP 1985) and VRRP (protocol 112).

You recognize it because **two** MAC addresses answer:

```console
$ on pc arping -c 2 -I eth0 10.1.0.1
42 bytes from 02:00:00:00:00:07 (10.1.0.1): index=0 time=1.282 msec
42 bytes from 02:00:00:00:00:05 (10.1.0.1): index=1 time=3.467 msec
42 bytes from 02:00:00:00:00:07 (10.1.0.1): index=2 time=108.231 usec
42 bytes from 02:00:00:00:00:05 (10.1.0.1): index=3 time=2.045 msec
```

Often everything still works "somehow", because both routers know the way. It becomes ugly with firewalls: each one knows only half of the connections.

**For two firewalls, one heartbeat cable is not enough.** If this one cable breaks, both believe that the other is dead. Take two independent ones, or a second heartbeat over another interface. Some products also use a **witness**: a third place that both can ask.

### The three protocols

| | VRRP | HSRP | GLBP |
| --- | --- | --- | --- |
| From | Standard (RFC 5798, now 9568) | Cisco | Cisco |
| Names of the roles | Master, backup (the newest standard, RFC 9568, says active, backup) | **Active, standby** | AVG (active virtual gateway), AVF (forwarder) |
| Group address | 224.0.0.18 | v1 224.0.0.2, v2 224.0.0.102 | 224.0.0.102 |
| Transport | IP protocol 112 | UDP 1985 | UDP 3222 |
| Hello / dead | 1 s / about 3 s | 3 s / 10 s | 3 s / 10 s |
| Normal priority | 100 | 100 | 100 |
| Preemption | On | **Off** | Off for the AVG |
| Address may be the real one of a router | Yes | No | No |
| Both work at the same time | No (several groups) | No (several groups) | **Yes**: different PCs get different MAC addresses for the same gateway |

**Why not take 200 ms everywhere?** The change gets fast, but also nervous. If the processor is busy or a few Hellos are lost, the replacement believes "he is dead" and takes over, and a moment later gives back. 1 s and 3 s are a good middle. For more speed, take [BFD](/networking/15-ospf/).

**Use both routers:** in VLAN 10, r1 is active, in VLAN 20, r2. Each is the replacement for the other. Remember [spanning tree](/networking/12-loops-and-bundles/): the root of a VLAN should be the active gateway of this VLAN, or traffic takes a detour. (Two switches that act as one with MLAG or vPC are an exception: both forward packets for the virtual MAC, active or not. So nothing has to cross the line between them.)

**A trap with two gateways: the flooded VLAN.** The PCs send to r1, but the answers from outside come back over r2. The switch at r2 never sees a frame from the PC, so its MAC table forgets the port after 300 seconds. The ARP table of r2 remembers the MAC address for 4 hours. So each answer goes out to **all** ports of the VLAN. You notice it as high load at ports that should be quiet. Cures: `arp timeout 300` on the VLAN interface of both routers, or keep MAC addresses longer (`mac address-table aging-time 14400`), or let both directions go over the same router.

**IPv6:** VRRP version 3 and HSRP version 2 can do it. Without them, IPv6 can also use several router advertisements with different preference, but the change is slower. With HSRP, the virtual address is link-local (`standby version 2`, `standby 1 ipv6 autoconfig`), and the active router announces it in its router advertisements.

How slow is it without them? The PC notices a dead router only when its own questions stay without an answer (NUD, [IPv6](/networking/13-ipv6/)), after some seconds up to half a minute. In the worst case, when the *router lifetime* ends: at Cisco 1800 seconds, so 30 minutes.

In data centres with VXLAN, one uses an **anycast gateway**: all switches have the same gateway address at the same time. And the same **MAC address**. A virtual machine that moves to another rack keeps its gateway and its ARP entry, and the nearest switch routes at once. With HSRP on two central routers, traffic between two subnets in the same rack would go up and down again.

### The same idea for servers

A virtual address is not only for gateways. Two load balancers, two databases or two firewalls work in the same way. `keepalived` is the usual program for it on Linux. Words that you will meet: **active-passive** (one works, one waits) and **active-active** (both work).

The most important part of the configuration of r1 in the lab, the group for the side `lan`. (The file has a second group with the number 20 for the side `wan`, address 10.2.0.1, and a `vrrp_sync_group`: if one side falls, both sides change together. Whoever changes numbers must look at both groups.)

```text
vrrp_instance LAN {
  interface lan
  state BACKUP
  virtual_router_id 10
  priority 110
  advert_int 1
  virtual_ipaddress { 10.1.0.1/24 }
}
```

| Line | Meaning |
| --- | --- |
| `interface` | On which port the messages run |
| `state BACKUP` | How to begin. Both begin as backup, and the priority decides |
| `virtual_router_id` | The group. Equal on both, and unique in this network |
| `priority` | Higher wins |
| `advert_int 1` | A message every second. Must be equal |
| `virtual_ipaddress` | The address that moves |

Tracking in keepalived is a `vrrp_script` that runs, for example, a ping every 2 seconds, with `weight -20`.

**In the cloud,** VRRP does not work: the network of the provider knows no multicast and no gratuitous ARP. There, you use a load balancer or move an address with the API.

**Two firewalls** need more than a common address. A firewall remembers all open connections in a **state table**. If the second one does not know them, all calls and downloads break at the change. So both compare their tables all the time (**session sync**), usually over an own cable, the **HA link** (high availability).

**A VPN to such a pair:** the branches type the **virtual** address as the other end. After a change, they notice by *dead peer detection* that the tunnel is dead, and build a new one. This takes some seconds, unless both devices also share the state of the VPN.

### On Cisco devices

HSRP on both routers (or layer 3 switches):

```text
R1(config)# track 1 interface g0/1 line-protocol
R1(config-track)# exit
R1(config)# interface vlan 10
R1(config-if)# ip address 10.1.0.2 255.255.255.0
R1(config-if)# standby version 2
R1(config-if)# standby 10 ip 10.1.0.1
R1(config-if)# standby 10 priority 110
R1(config-if)# standby 10 preempt delay minimum 300
R1(config-if)# standby 10 track 1 decrement 20

R2(config)# interface vlan 10
R2(config-if)# ip address 10.1.0.3 255.255.255.0
R2(config-if)# standby version 2
R2(config-if)# standby 10 ip 10.1.0.1
R2(config-if)# standby 10 preempt
```

`track 1` watches port g0/1. If it falls, the priority falls by 20. `preempt delay minimum 300`: come back after 300 seconds. VRRP is written in the same way with `vrrp 10 ip 10.1.0.1`, `vrrp 10 priority 110`.

```text
R1# show standby brief
                     P indicates configured to preempt.
                     |
Interface   Grp  Pri P State   Active          Standby         Virtual IP
Vl10        10   110 P Active  local           10.1.0.3        10.1.0.1
```

`Grp`: group. `Pri`: present priority (after tracking). `P`: preemption is on. `State`: this router is active. `Active local`: the active one is myself. `Standby`: the other one is 10.1.0.3. If it says `unknown`, no second router is heard: **you have no redundancy**, and nobody noticed. `Virtual IP`: the common address.

**The states of HSRP:**

| State | Meaning | If it stays there |
| --- | --- | --- |
| Initial | Not started | The port is down |
| Learn | Does not know the virtual address yet | `standby 10 ip` without an address, and nobody tells it |
| Listen | Knows the address, hears the others | Normal for the **third** router. Only active and standby send messages |
| Speak | Sends, takes part in the election | Normal for only about 10 seconds. A router that hears nobody goes on to Standby and Active. If it always comes back to Speak: messages are lost, or the port goes up and down |
| **Standby** | The replacement | Good |
| **Active** | Does the work | **Active on both?** They do not hear each other: split brain |

**What is the third router good for?** If the active or the standby one dies, there is a free place. Then the third one goes to *Speak*, takes part in the election, and becomes the new standby.

**VRRP** shows it like this (typical form):

```text
R2# show vrrp brief
Interface          Grp Pri Time  Own Pre State   Master addr     Group addr
Vl10               10  100 3609       Y  Backup  10.1.0.2        10.1.0.1
```

`Pri`: priority. `Time`: after so many milliseconds without news, this router takes over (3 seconds + skew time). `Own`: `Y` if the virtual address is the real address of this router. Then its priority is always 255. `Pre`: preemption is on, as normal for VRRP. `State`: `Init` (port down), `Backup` or `Master`. `Master addr`: the real address of the master. `Group addr`: the virtual address.

**A case:** R1 shows `Master`, `Master addr 10.1.0.2`. R2 also shows `Master`, with `Master addr 10.1.0.3`: itself. Both are master. Both use the **same** virtual MAC address, so the PCs notice little. But the switches see this one address jump between two ports (`MACFLAP`). (In our lab, two MAC addresses answered, because `keepalived` normally uses the real addresses of the cards.) The routers do not hear each other: check with a ping from R1 to 10.1.0.3. If it fails: VLAN or trunk between them. If it works: group number, password or an access list that blocks protocol 112.

## Worked example

**Problem:** two routers with HSRP. After a fault of the internet line of R1, the office was offline for 2 hours, although R2 had a working line.

1. `show standby brief` on R1 during the fault: `Active`, priority 110. R1 was healthy from the view of the group: its port to the office was up.
2. No tracking was configured. So the first idea: `track 1 interface g0/1 line-protocol`, decrement 20.
3. **Would this have helped?** The log of that day: port g0/1 was **up** the whole time. The fault was at the provider, 40 km behind the modem. Tracking the port would not have seen it.
4. Better: a test ping. This replaces the `track 1` from above:

   ```text
   ip sla 1
    icmp-echo 9.9.9.9 source-interface g0/1
    frequency 5
   ip sla schedule 1 life forever start-time now
   track 1 ip sla 1 reachability
   ```

   | Part | Meaning |
   | --- | --- |
   | `ip sla 1` | Test number 1 |
   | `icmp-echo 9.9.9.9` | Ping this address |
   | `source-interface g0/1` | with the address of this port as sender |
   | `frequency 5` | every 5 seconds |
   | `schedule 1 life forever start-time now` | start test 1 now, never end |
   | `track 1 ...` | The first 1 is the number of the **track object** (used by `standby 10 track 1`), the second 1 the number of the test |
   | `reachability` | "up" as long as an answer comes |

   Now the priority falls when the internet is not reachable.
5. R2 had no `preempt`. So it would **not** have taken over, even with the better priority, because R1 was still alive. Add it.
6. **Test in the evening:** block the ping target and watch the change. Without a test, redundancy is only hope.

## Demo lab

Extra package: `sudo apt install keepalived`, then `sudo systemctl disable --now keepalived`. In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

1. `sudo ./16-gateway-redundancy/setup.sh`, then wait 5 seconds.
2. `on r1 ip -br addr` and `on r2 ip -br addr`:

   ```console
   lan@if5          UP             10.1.0.2/24 10.1.0.1/24 
   ```

   Only one router has the .1 in addition. Which one, and why?
3. **Listen:** `on pc tcpdump -nn -v -i eth0 vrrp`. One message per second. (Ctrl+C ends it.)
4. **A polite end:** in a second terminal `on pc ping -i 0.2 10.2.0.10`. In the first: `sudo systemctl stop netlab-vrrp-r1`. Look at the addresses of r2 and at `on pc ip neigh`. How many pings are missing?
5. Start the lab again: `teardown.sh`, `setup.sh`, wait 5 seconds.
6. **A hard end:** pull both cables of r1: `sudo ip -n sw1 link set port3 down; sudo ip -n sw2 link set port1 down`. How long is the hole now? Plug them in again (`up`). r1 takes the address back: preemption.
7. **The journal of the change:** `sudo journalctl -u netlab-vrrp-r2 -o cat | grep -i state`.
8. `sudo ./16-gateway-redundancy/teardown.sh`

## Exercises

**Recall**

1. What is a gratuitous ARP, and why is it necessary here?
2. What are the names of the two roles in HSRP and in VRRP?
3. What does the priority 0 in a VRRP message mean?

**Apply**

4. Which virtual MAC address belongs to VRRP group 20?
5. R1 has priority 120, R2 100. R1 tracks its uplink. How big must the decrement be at least?
6. Write the HSRP configuration for R2 so that it is active in VLAN 20 (address 10.2.0.3, virtual 10.2.0.1).

**Troubleshoot**

7. `show standby brief` shows `Active` on both routers. What do you check?
8. R1 is back with the higher priority, but R2 stays active. Why?
9. After a change, some PCs need 5 minutes to work again. Which mechanism failed?

**Design**

10. Two layer 3 switches, 6 VLANs, Rapid PVST+. Plan root bridges and gateways.
11. Two firewalls as a pair. What must they share besides the address?
12. Why is a second router in the same rack, on the same power socket, only half a solution?

<details>
<summary>Solutions</summary>

1. An ARP message about the own address that nobody asked for. All devices correct their tables, so that the address points to the new router.
2. HSRP: active and standby. VRRP: master and backup.
3. "I stop working." The backup takes over at once.
4. 20 is hex 14: `00:00:5e:00:01:14`.
5. 21 (120 - 21 = 99, less than 100). With 20 it is equal, and then the higher IP address would decide, or nothing changes.
6. `interface vlan 20`, `ip address 10.2.0.3 255.255.255.0`, `standby version 2`, `standby 20 ip 10.2.0.1`, `standby 20 priority 110`, `standby 20 preempt`.
7. Do they hear each other? Ping between the real addresses, group number, version, password, VLAN on the trunk between them, a filter for multicast or UDP 1985.
8. Preemption is not configured (HSRP: off by default).
9. The gratuitous ARP did not arrive or was ignored. The PCs waited until their old entry expired. Real routers with a virtual MAC avoid this.
10. Switch 1: root and active gateway for VLAN 1 to 3, secondary and standby for 4 to 6. Switch 2 the other way round. A bundle as trunk between them.
11. The state table of the connections (**session sync**), the rules, the NAT table, VPN keys. Over an own cable (HA link). After you switch it on, test it: compare the number of sessions on both, and force a change while an SSH session is open. It must survive.
12. A power failure, a fire or water hits both. Separate power, separate rack or room, separate ways of the cables.

</details>

## Break-fix scenario

Time limit: 10 minutes. Run `setup.sh`, wait 5 seconds, then `sudo ./16-gateway-redundancy/break.sh`, and wait 5 seconds.

**What the monitoring reports:** "Duplicate IP address 10.1.0.1." The users notice nothing yet. A colleague says: "I only tidied up the configuration of r2 this morning."

The configurations are `/run/netlab/r1.conf` and `/run/netlab/r2.conf`. A service reads its file again with `sudo systemctl kill -s HUP netlab-vrrp-r2`.

<details>
<summary>Solution</summary>

1. `on pc arping -c 2 -I eth0 10.1.0.1`: two different MAC addresses answer. Split brain.
2. `on r1 ip -br addr` and `on r2 ip -br addr`: both have 10.1.0.1 and 10.2.0.1.
3. Do they hear each other? `on pc tcpdump -nn -v -i eth0 vrrp` shows messages from both: r1 with `vrid 10`, r2 with `vrid 11`. These are two different groups with the same address.
4. `sudo diff /run/netlab/r1.conf /run/netlab/r2.conf` shows it, too. (The name and the priority must differ, the `virtual_router_id` must not.)
5. Repair: `sudo sed -i -e 's/virtual_router_id 11/virtual_router_id 10/' -e 's/virtual_router_id 21/virtual_router_id 20/' /run/netlab/r2.conf`, then `sudo systemctl kill -s HUP netlab-vrrp-r2`. r2 becomes backup and gives the addresses away.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does the PC notice when the gateway changes from r1 to r2?
- It gets a new gateway by DHCP
+ Nothing, or a short pause: the address stays the same
- It must be restarted
! The virtual address moves.

? Which protocol is the open standard?
- HSRP
+ VRRP
- GLBP
! HSRP and GLBP come from Cisco.

? Which router becomes master?
- The one with the smallest priority
+ The one with the highest priority
- The one that was bought first
! If equal, the higher IP address.

? What is the default priority in HSRP and VRRP?
= 100
! 1 to 254 (HSRP up to 255) are possible.

? What is the name for taking the role back after a repair? Type one word.
~ preemption
! On by default in VRRP, off in HSRP.

? The internet line of the active router is dead, but it stays active. What is missing?
+ Tracking
- A second VLAN
- A longer hello time
! It lowers the priority if something else fails.

? Two different MAC addresses answer for the gateway. What is it?
- GLBP is always the reason
+ Probably split brain: both routers are master
- A normal state in VRRP
! They do not hear each other.

? To which protocol does the MAC address 00:00:5e:00:01:0a belong?
- HSRP version 1
+ VRRP, group 10
- GLBP
! 0a is 10 in hexadecimal.

? Which FHRP uses several routers at the same time for one gateway address? Type the abbreviation.
~ glbp
! It answers ARP with different virtual MAC addresses.

? What tells all devices in the network about the new owner of an address?
- A DHCP offer
+ A gratuitous ARP
- A DNS update
! Everybody who hears it corrects the ARP table.
```

## Common mistakes

- **Redundancy that was never tested.** The second router has no route, an old configuration, or no cable.
- **No alarm when the standby dies.** Then you run on one leg for months.
- **Tracking with too small a decrement,** or without preemption.
- **The same group number twice** in one network, for example by two teams.
- **The firewall of the Linux server blocks protocol 112.** The result is split brain.

## In production

- **Kubernetes** control planes on own hardware often use keepalived or **kube-vip** for the address of the API server.
- **Load balancers:** two HAProxy machines with keepalived are a classic: [Load balancing](/networking/29-load-balancing/).
- **Cloud:** load balancers and NAT gateways are redundant inside one zone or region. Read which one.
- **Maintenance:** lower the priority first, watch the change, then work on the router.

- **Exchange a whole core switch** (it is the active gateway and also the root of the spanning tree): prepare the new one on the table, without a cable, with VTP off or transparent. Check on the partner that all VLANs, trunks and routes are there. Then move **both** roles to the partner by priority, HSRP **and** the root, and test. Exchange the device, test, and move both roles back.

## Oral questions

1. *Why does a second router alone not help?* Strong answer: one gateway per PC, the address must move. ([Why this matters](#why-this-matters))
2. *What happens in the network in the seconds after the active router dies?* Strong answer: missing messages, timer, new master, gratuitous ARP or virtual MAC, tables of the switches. ([VRRP step by step](#vrrp-step-by-step))
3. *When is preemption bad?* Strong answer: unstable router, second interruption, delay. ([Preemption](#preemption-should-the-old-one-come-back))
4. *What is split brain, how do you see it?* Strong answer: both master, two MACs, causes, prevention. ([Split brain](#split-brain-both-think-they-are-the-master))
5. *The router is alive but its uplink is dead. What helps?* Strong answer: tracking of port, route or ping, decrement, preemption. ([Tracking](#tracking-alive-but-useless))

## Cheat sheet

| | VRRP | HSRP |
| --- | --- | --- |
| Transport | IP protocol 112 | UDP 1985 |
| Group address | 224.0.0.18 | 224.0.0.2 / 224.0.0.102 |
| MAC | 00:00:5e:00:01:XX | 00:00:0c:07:ac:XX |
| Timers | 1 / 3 s | 3 / 10 s |
| Preemption | On | Off |

| Task | Command |
| --- | --- |
| Who has the address? | `ip -br addr`, `show standby brief`, `show vrrp brief` |
| Listen | `tcpdump -nn -v vrrp` |
| Two owners? | `arping -I eth0 ADDRESS` |
| Journal | `journalctl -u keepalived` |

## Primary sources

- [RFC 9568: VRRP version 3](https://www.rfc-editor.org/rfc/rfc9568), [RFC 2281: HSRP](https://www.rfc-editor.org/rfc/rfc2281)
- [keepalived documentation](https://www.keepalived.org/documentation/), [`keepalived.conf(5)`](https://www.keepalived.org/manpage.html)
- [Cisco: HSRP features](https://www.cisco.com/c/en/us/support/docs/ip/hot-standby-router-protocol-hsrp/9234-hsrpguidetoc.html)

```next
You can make a gateway that survives the death of a router.
Your own network is solid now, from the PC to the last branch. But behind the last router begins a place where nobody obeys you: 80 000 foreign networks that trust each other only a little. How do they agree on a way? With money, contracts, and a protocol that has a famous weakness.
/networking/17-bgp/ | BGP and the internet
```
