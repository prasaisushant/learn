---
title: Loops and bundles
description: Why a second cable can kill a network, how spanning tree prevents it, and how several cables become one with LACP.
sidebar:
  label: Loops and bundles
  order: 12
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0 (bridge with classic spanning tree, bonding driver). The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
16:02. Mira plugs in a second cable between the two switches, "for safety".
16:02 and twenty seconds. No phone, no cash desk, no Wi-Fi. All lamps of both switches blink at the same time, very fast.
She pulls the cable out. Everything works again. What was that?
```

```guess
? How many "Who has this address?" shouts are needed to bring down a network with a circle in it?
- About a million
- A thousand
+ One
! One single shout runs in the circle for ever and is copied at every switch. After some seconds, millions of copies fill all cables.
```

## The basics first

### Why a circle is deadly

You remember two things about switches:

1. A shout (broadcast) goes out of **all** sockets except the one where it came in.
2. A switch does **not** remember which shouts it has already seen.

Now build a circle:

```scene
title Follow one single shout
p laptop 0,1.2 "Laptop"
a switch 35,1.2 "Switch A"
b switch 85,0.2 "Switch B"
c switch 85,2.1 "Switch C"
p -- a
a -- b
b -- c
c -- a
step The laptop shouts once: "Who has .20?" | p>a "who has .20?" | hi a
step Switch A sends it out of all other sockets: to B **and** to C. | a>b orange ; a>c orange | hi b,c
step B sends it to C. C sends it to B. Nobody notices that this is the same shout. | b>c red ; c>b red | hi b,c
step Both arrive at A again. For A, these are two new shouts. It sends them out again, and also back to the laptop. | b>a red ; c>a red ; a>p red | hi a
step This never ends. It is called a **broadcast storm**. The cables are full, the switches are busy, and no normal message gets through. | a>b red ; a>c red ; b>c red ; c>b red | hi a,b,c
```

Mira had only two switches. Is that a circle, too? Yes: **two cables between the same two switches**. Out over cable 1, back over cable 2.

With a packet that travels over routers, this cannot happen for ever. It carries a counter (TTL) that ends at 0. **A frame on layer 2 has no such counter.** It is immortal.

### The solution: close one door

You want the second cable, because it helps when the first one breaks. But as long as nothing is broken, it must **sleep**.

```scene
title Spanning tree: the circle is cut at one place, automatically
a switch 5,0.9 "Switch A" "the boss (root)" orange
b switch 85,0 "Switch B"
c switch 85,1.8 "Switch C"
a -- b
a -- c
b -x c "sleeps"
step The switches talk to each other every two seconds. They choose a boss: the **root**. | a>b "hello" orange ; a>c "hello" orange | hi a
step Each one looks for its best way to the root. The cable that nobody needs for this is put to sleep. The circle is open now. | | hi b,c
step The cable from A to C breaks. The switches notice it and **wake up** the sleeping one. | a>b green ; b>c green | hi c
```

This is done by the **spanning tree protocol**, STP. "Tree", because a tree has branches and never a circle. On most managed switches, it is already switched on. (On Mira's switches, somebody had switched it off "because the ports then start faster". A classic.) On cheap ones without settings, it does not exist. There, one wrong cable is enough.

```guess
? With spanning tree, you have two cables of 1 Gbit/s between two switches. How much can you use?
- 2 Gbit/s
+ 1 Gbit/s, the other one sleeps
- 0.5 Gbit/s
! It sleeps until it is needed. Safe, but a pity about the money. There is a way to use both.
```

### Use both cables: a bundle

If two cables run between the **same two** switches, you can tie them together. For the switches, they are then **one** thick cable. One cable cannot form a circle with itself.

```scene
title Two cables become one: a bundle
a switch 10,0.5 "Switch A"
b switch 90,0.5 "Switch B"
a == b "bundle: 2 x 1 Gbit/s"
a>b "half of the talks" blue
b>a "other half" green
```

- If one cable breaks, the other one carries on. Nobody notices.
- Different conversations use different cables. But **one** conversation always stays on one cable. So a single download does not get faster. Ten people together do.

There are many names for a bundle: **LAG**, port channel, EtherChannel, bond, team. The language in which both sides agree on it is **LACP**.

**The important rule:** set up the bundle on **both** sides first, and then plug in the second cable. Not the other way round. Now you know what happened to Mira at 16:02.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [IPv6](/networking/13-ipv6/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

On a Friday, an intern finds a loose network cable under a desk. The intern is helpful and plugs it into the wall. Now both ends of the cable are in the wall. Ten seconds later, the whole company is offline: all phones, all PCs, all printers. All lamps on the switches blink at the same time.

This is a **loop**, and what follows is a **broadcast storm**. But you also **want** second cables, so that one broken cable does not stop the work. This page is about having both: spare cables without storms.

## Objectives

After this page you can:

- explain why Ethernet cannot live with loops, and recognize a storm
- say how spanning tree finds the cable that must rest
- choose the root bridge yourself, and calculate roles and costs
- compare STP, RSTP, PVST+ and MSTP
- protect ports with PortFast, BPDU guard, root guard and loop guard
- bundle cables with LACP, and explain why one connection does not get faster
- find faults in trees and bundles

## Prerequisites

- [Ethernet and ARP](/networking/06-ethernet-and-arp/): flooding and MAC learning
- [VLANs](/networking/11-vlans/)

## Mental model

A rumour in a village: everybody who hears it tells **all** neighbours. If the houses stand in a row, the rumour ends at the last house. If they stand in a **circle**, it comes back, and everybody tells it again, for ever.

Switches do this with broadcasts. An IP packet has a TTL and dies after some routers. An **Ethernet frame has no TTL**. It never dies.

The solution is called **spanning tree**: the switches talk to each other, notice the circle, and one of them **closes one door**. The cable stays plugged in, but rests. If another cable breaks, the door opens.

```mermaid
flowchart TB
  sw1["sw1<br/>ROOT"] ---|forwarding| sw2["sw2"]
  sw1 ---|forwarding| sw3["sw3"]
  sw2 -.-|"blocked on the side of sw3"| sw3
```

## In depth

### What a loop does

We did it in the lab: three switches in a ring, spanning tree off. One single ARP question was sent. **Two seconds** later, the card of an uninvolved PC had this counter:

```console
    RX:  bytes packets errors dropped  missed   mcast           
       1907678   32891      0       0       0       0 
```

From one frame came 32 891, on a slow virtual machine. Real switches make millions per second. Three things break:

1. **Broadcast storm:** all cables and all processors are full.
2. **MAC table goes crazy:** the same sender appears on port 1, then on port 2, then on port 1. The log says "MAC flapping".
3. **Double frames:** a receiver gets the same frame many times.

**How you recognize it:** all lamps blink in the same rhythm, everything is slow at once, you can hardly log in to the switches. **What you do:** unplug the connections between the switches one after the other, until it becomes calm. Then look for the double cable.

**Step by step in a larger network:** (1) Go to the switch with a **console cable**, because SSH no longer works. (2) `show interfaces`: which ports have a very high input rate, nearly all broadcasts? `show logging`: messages with `MACFLAP` name two ports between which an address jumps. (3) Follow these ports from switch to switch, and switch off one at a time. (4) When it is calm: connect one after the other again, and look at `show spanning-tree` after each one.

### How spanning tree decides

```guess
? Nobody has set up anything. Which switch becomes the boss?
- The fastest one
+ The one with the smallest number, and that is often the **oldest** device
- The newest one
! If the priority is equal on all, the smallest MAC address wins. Old devices often have small ones. So the slowest box in the cellar can become the centre of the whole network, if nobody decides it.
```

The classic is **STP**, IEEE 802.1D. The switches send small messages every 2 seconds: **BPDU** (bridge protocol data unit). Each has a **bridge ID**: priority (2 bytes) plus MAC address. **Smaller is better**, everywhere.

Three questions, always in this order:

**1. Who is the root?** The switch with the smallest bridge ID. First the priority counts (normal value 32768, changes in steps of 4096), then the MAC address. All ports of the root forward.

**2. Which is my way to the root?** Every other switch chooses exactly one **root port**: the one with the smallest cost to the root. If equal: the neighbour with the smaller bridge ID, then the smaller port ID of the neighbour.

**3. Who serves this cable?** On every cable, one side is the **designated port**: the side nearer to the root. If equal: the smaller bridge ID.

**Every port that is neither root port nor designated port is blocked.**

| Speed | Cost (old, short) | Cost (new, long) |
| --- | --- | --- |
| 10 Mbit/s | 100 | 2 000 000 |
| 100 Mbit/s | 19 | 200 000 |
| 1 Gbit/s | 4 | 20 000 |
| 10 Gbit/s | 2 | 2000 |
| 40 Gbit/s | 1 | 500 |
| 100 Gbit/s | 1 | 200 |

A bundle gets an own cost from the sum: 2 × 1 Gbit/s costs 3 in the short table. The short table cannot tell the fast speeds apart: everything clearly above 10 Gbit/s costs 1, so 40 and 100 Gbit/s look equal. So use the **same** method on all switches, best the long one: `spanning-tree pathcost method long`.

Costs are added on the way, once for each port on which the message **comes in**.

**An example** with three switches, all cables 1 Gbit/s (cost 4), sw1 has priority 4096, sw2 8192, sw3 32768:

- Root: sw1.
- sw2: directly 4, over sw3 8. Root port: to sw1. sw3: the same, to sw1.
- Cable sw2 to sw3: both sides have cost 4. The smaller bridge ID wins: sw2 is designated. sw3 blocks its port to sw2.

This is exactly what the lab shows:

```console
$ sudo bridge -n sw3 link show
3: to-sw1@to-sw2: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state forwarding priority 32 cost 2 
4: to-sw2: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state blocking priority 32 cost 2 
5: bond0: <BROADCAST,MULTICAST,MASTER,UP,LOWER_UP> mtu 1500 master br0 state forwarding priority 32 cost 2 
```

`state` is what we look for: `to-sw2` is `blocking`. `master br0` is the bridge, `priority 32` the priority of the port, `cost 2` the cost of a 10 Gbit/s port. (The name after `@` is only the other end of the virtual cable, shown strangely. Ignore it.)

Who is the root? Compare the root ID with the own one:

```console
$ on sw3 cat /sys/class/net/br0/bridge/root_id /sys/class/net/br0/bridge/bridge_id
1000.020000000001
8000.020000000004
```

First the root, then the switch itself. `1000` is the priority in hexadecimal: 0x1000 = 4096. `8000` is 32768. After the point follows the MAC address.

A BPDU on the wire:

```console
02:00:00:00:00:03 > 01:80:c2:00:00:00, 802.3, length 38: LLC, dsap STP (0x42) Individual, ssap STP (0x42) Command, ctrl 0x03: STP 802.1d, Config, Flags [Topology change], bridge-id 1000.02:00:00:00:00:01.8002, length 35
	message-age 0.00s, max-age 6.00s, hello-time 1.00s, forwarding-delay 4.00s
	root-id 1000.02:00:00:00:00:01, root-pathcost 0
```

| Field | Meaning |
| --- | --- |
| `01:80:c2:00:00:00` | The multicast address for spanning tree. Switches that know spanning tree do not pass it on |
| `LLC, dsap STP` | An old way to say "the content is STP" |
| `Config` | The normal message. The other type is **TCN**, "something has changed" |
| `Flags [Topology change]` | "Forget old MAC addresses quickly" |
| `bridge-id ... .8002` | Sender, and its port 2 (port priority 0x80, number 2) |
| `message-age`, `max-age` | How old the news is, and when it becomes invalid (normally 20 s, the lab uses 6) |
| `hello-time` | A message every ... (normally 2 s) |
| `forwarding-delay` | Waiting time in listening and in learning (normally 15 s, lab 4) |
| `root-id`, `root-pathcost` | Who the root is, and how far away. 0: the sender is the root itself |

**Whose times count?** Only those of the **root**. It writes hello, max age and forward delay into its messages, and all others use these values, no matter what is configured on them. So if you change times, do it on the root and on the replacement root.

**And a cheap switch without spanning tree?** It does not understand these messages and floods them like any other group frame. Sometimes this saves you: connect a managed switch with **two** cables to such a small switch, and it receives its own message at the second port. It understands "this is a circle through me" and blocks one of the two (a *backup port*).

`length`, `LLC`, `Individual`, `Command` and `ctrl 0x03` are parts of the old LLC header ([sublayers of layer 2](/networking/02-layers/)) and not important for spanning tree.

**Topology change, step by step** (old STP): a port that goes up or down could mean that addresses are now somewhere else. The switch tells its root port "something has changed" (**TCN**), and this goes hop by hop up to the root. The root sets the flag in its BPDUs. All switches then forget MAC addresses after 15 seconds instead of 300. Until they have learned again, they **flood**, so the network is slower for a moment. That is why ports of PCs should have PortFast: they never cause a topology change.

### States, time, and the fast version

With classic STP, a port goes through these states:

| State | Time | Learns MACs | Forwards |
| --- | --- | --- | --- |
| **Blocking** | Until needed | No | No |
| **Listening** | 15 s | No | No |
| **Learning** | 15 s | Yes | No |
| **Forwarding** | | Yes | Yes |
| **Disabled** | Switched off | No | No |

So a new cable needs **30 seconds**, and after a fault up to 50 (20 max age + 30). In the lab, with short times, the change took 8.5 seconds.

**Why at most 7 switches in a row?** The normal times (hello 2, max age 20, forward delay 15 seconds) are calculated for a network in which a message passes at most **7 switches**. In a longer chain, the news can be too old at the far end, and the tree becomes unstable.

**RSTP** (Rapid STP, 802.1w, today part of 802.1D and 802.1Q) does it in less than a second mostly. The neighbours agree directly with each other ("proposal", "agreement") instead of waiting.

How can this be safe? The switch above says "I would like to forward" (**proposal**). The switch below first blocks its other ports to switches, so no loop is possible, and says "go ahead" (**agreement**). The cable works at once. Then the same happens one step further down. This needs a **point-to-point** cable (full duplex). On a half duplex line (`Shr`, shared), RSTP must wait as in the old times.

| | STP | RSTP |
| --- | --- | --- |
| States | 5 | 3: **discarding**, learning, forwarding |
| Roles | Root, designated, blocked | Root, designated, **alternate** (the second way to the root, ready at once), **backup** (a second port on the same segment, rare) |
| BPDU | Only the root makes them. The others pass them on, with their own ID and the added cost | Every switch, every 2 s. Three missing ones = neighbour is dead |
| Ports to PCs | Wait 30 s | **Edge port:** forwards at once |
| What counts as a change | Any port up or down | Only a port to another switch that starts to **forward**. The addresses are then deleted at once, at all ports except edge ports and the port from which the news came |
| Mixed with old switches | - | Works, but the port to the old switch speaks old STP, with the slow times |

**Five states became three.** In RSTP, `discarding` replaces the three old states **disabled**, **blocking** and **listening**. All three had the same effect: no data pass, no addresses are learned.

**One tree or many?** With one tree, a blocked cable is unused. With VLANs one can do better:

- **PVST+ / Rapid PVST+** (Cisco): an own tree for **each VLAN**. sw1 is root for VLAN 10, sw2 for VLAN 20. So both cables work. If two switches have two parallel cables, you can also divide the VLANs between them: `spanning-tree vlan 20 port-priority 64` on the port of the switch **nearer to the root**, or, on the lower one, a cost for VLAN 20 that is **smaller** than that of the other cable (a cable with 1 Gbit/s has the cost 4 in the short table, so `spanning-tree vlan 20 cost 3`). With a switch of another maker, only the tree of VLAN 1 is common. And each tree costs processor time: VLANs × trunk ports. Too many can overload a switch, so allow only the necessary VLANs on trunks, or use MSTP.
  **With a switch of another maker?** That one has only one tree. Cisco sends the messages of VLAN 1 also in the standard form, and they take part in the one tree. The messages of all other VLANs go to a Cisco address (`01:00:0c:cc:cc:cd`), and the other switch only passes them on like normal data. So it works, but through this switch, you cannot share the load by VLAN.
- **MSTP** (802.1s, standard): groups of VLANs share a tree. For networks with hundreds of VLANs. All switches of a **region** must have exactly the same **name**, **revision number**, and table of VLANs to groups (*instances*). One difference makes another region, and between regions only instance 0 counts.
  **The trap:** the tree blocks a port for the **whole group** and does not look at the allowed lists. If VLAN 20 is allowed only on the cable that is blocked, VLAN 20 is dead. So allow all VLANs of one group on all trunks.

With one tree per VLAN, the number of the VLAN is part of the priority (**extended system ID**): priority 32768 in VLAN 10 is shown as 32778.

### Protect the tree

**The root must be a switch that you choose:** a strong one in the middle. If you do nothing, the smallest MAC address wins, and that is often the **oldest** switch.

| Protection | Where | What it does |
| --- | --- | --- |
| **PortFast** (edge port) | Ports to PCs, printers, servers | Forwards at once. Without it, a PC may wait 30 seconds, and DHCP gives up. If a BPDU arrives, the port loses this right and does normal spanning tree. But a short loop is possible until then, so always combine it with BPDU guard |
| **BPDU guard** | The same ports | If a BPDU arrives there, somebody has connected a switch. The port is switched off (**err-disabled**) |
| **Root guard** | Ports to foreign or lower switches | If a **better** BPDU arrives, the port is blocked. Nobody can take over the role of the root |
| **Loop guard** | Root and alternate ports | If BPDUs suddenly stop, the port does **not** open. Helps with a cable that works in only one direction |
| **UDLD** | Fibre | Detects a fibre that works in only one direction |
| **BPDU filter** | Almost never | Does not send or read BPDUs. This switches the protection off. Dangerous |
| **Storm control** | Everywhere | Limits broadcasts to a percentage. The last safety net |

**A cheap switch without management** sends no BPDUs of its own. Then BPDU guard acts only if the BPDU of **your** switch comes back through the loop. Some cheap switches throw it away. So storm control is the second net below.

**A PC can be a switch, too.** On Windows, "Bridge connections" joins cable and Wi-Fi into a small switch. If both lead to the same VLAN, that is a loop. The PC also sends or passes on BPDUs, so BPDU guard closes the port. The cure: delete the bridge on the PC.

**What do you see, and how does the port come back?**

| Guard | The port shows | Comes back |
| --- | --- | --- |
| BPDU guard | `err-disabled` | Only with `shutdown`, `no shutdown`, or errdisable recovery |
| Root guard | `BKN*`, `*ROOT_Inc` (root-inconsistent) | **By itself**, when the better BPDUs stop. So correct the priority of the foreign switch |
| Loop guard | `BKN*`, `*LOOP_Inc` (loop-inconsistent) | **By itself**, when BPDUs arrive again |
| UDLD in *aggressive* mode (switches off also when the neighbour suddenly becomes silent; the *normal* mode does not) | `err-disabled` | Like BPDU guard |

`show spanning-tree inconsistentports` lists the ports of root guard and loop guard. Both exclude each other on one port: root guard is for ports that must stay *designated*, loop guard for ports that *receive* BPDUs.

**How UDLD works:** each side sends small packets with its name, and expects to see its own name in the packets of the neighbour. If it does not: one direction is dead.

**Two forms of the BPDU filter** (exams like the difference):

- **Global:** `spanning-tree portfast bpdufilter default`. Counts only for PortFast ports. If a BPDU arrives, the port goes back to normal spanning tree. Relatively safe.
- **At the interface:** `spanning-tree bpdufilter enable`. Sends and reads **no** BPDUs at all. A loop is never noticed. Dangerous.

PortFast **and** BPDU guard together on every port to an end device: then the helpful intern causes one dead port, and not a dead company.

### Bundles: several cables as one

Spanning tree lets the second cable rest. That is a pity. A **bundle** makes several cables into **one logical port**. Spanning tree sees only one, and all cables work.

Names for the same thing: **EtherChannel**, **port channel** (Cisco), **LAG** (link aggregation group), **trunk** (HPE, careful!), **bond** (Linux), **NIC teaming** (Windows, VMware).

The protocol for it is **LACP** (802.3ad, now 802.1AX). Both sides tell each other "I am the same device, this cable belongs to the bundle". If a cable is wrongly connected, it does not join. (Cisco also has the old **PAgP**. **Static**, without a protocol, is risky: nobody notices a mistake, and you may get a loop.) A Cisco switch can notice one form of this mistake: `spanning-tree etherchannel guard misconfig` switches the ports off (`err-disabled`) if this side has a bundle and the other single ports.

**LACP works only with the direct neighbour.** Its frames go to the address `01:80:c2:00:00:02`, and switches do not pass on this address. So you cannot build a bundle through a normal switch in the middle.

**How does a Cisco switch notice a half bundle?** You typed `mode on` here, but the neighbour still has two single ports. Then spanning tree messages arrive in one bundle from two different port numbers of the neighbour. **EtherChannel guard** sees this and closes the ports. Without this guard, the neighbour sends each broadcast back over the second cable: a loop, and addresses that jump.

**One connection does not get faster.** Frames of one connection must arrive in order. So the switch calculates a number (**hash**) from the addresses and ports, and each connection always takes the same cable. Two cables of 1 Gbit/s are like a road with two lanes: more cars per hour, but no car is faster.

**Two, four or eight cables share best.** On many Cisco switches, the calculation has only **8 possible results**, and these are divided among the cables:

| Cables | Results per cable | Share |
| --- | --- | --- |
| 2 | 4, 4 | 50 % each |
| 3 | 3, 3, 2 | 37.5 %, 37.5 %, 25 % |
| 4 | 2, 2, 2, 2 | 25 % each |

With 3, 5, 6 or 7 cables, some always get more than others.

| Hash from | Good for |
| --- | --- |
| MAC addresses (layer 2) | Many devices. Bad towards a router: always the same MAC |
| IP addresses (layer 2+3) | Traffic through routers |
| IP addresses and ports (layer 3+4) | Few servers with many connections |

**How many cables?** With LACP, up to **8** are active. Up to 8 more can wait as a reserve (**hot standby**, `H`). The switch with the lower *system priority* decides which ones: those with the lowest *port priority*, then the lowest number.

**Fewer than 8, and still a reserve?** `lacp max-bundle 2` at the port channel allows only 2 active cables. The others wait (`H`).

**If one of two cables fails,** the bundle stays up with half of the speed. That is good, but watch it: the rest may be overloaded, and OSPF may change its cost and send traffic another way.

**Better no bundle than half a bundle?** Sometimes there is a second way with full speed. Then `port-channel min-links 2` on the port channel says: with fewer than 2 working cables, switch the **whole** bundle off. Spanning tree or routing then takes the other way.

**How to build it on Linux** (this is what the setup of the lab does. The bundle is called `bond0`, and the two cable ends at sw3 are called `lag1` and `lag2`):

```bash
sudo ip -n sw3 link add bond0 type bond mode 802.3ad miimon 100 lacp_rate fast xmit_hash_policy layer3+4
sudo ip -n sw3 link set lag1 down
sudo ip -n sw3 link set lag1 master bond0
sudo ip -n sw3 link set lag1 up
```

`mode 802.3ad` is LACP. `miimon 100`: look every 100 ms whether the cable is alive. `lacp_rate fast`: LACP messages every second. `xmit_hash_policy`: the hash from the table above. A card must be **down** when it joins. `sudo ip -n sw3 -br link` then shows the word `SLAVE` in the list of a card that belongs to a bundle.

**Why not simply two cards with two addresses in the same network?** This does not share the load. Linux chooses the outgoing card by the **destination**, not by the address that the client used. So use one bond with one address.

The server in the lab has two cards in a bundle:

```console
$ on server cat /proc/net/bonding/bond0
Ethernet Channel Bonding Driver: v7.0.0-48-generic

Bonding Mode: IEEE 802.3ad Dynamic link aggregation
Transmit Hash Policy: layer3+4 (1)
MII Status: up
MII Polling Interval (ms): 100
Up Delay (ms): 0
Down Delay (ms): 0
Peer Notification Delay (ms): 0

802.3ad info
LACP active: on
LACP rate: fast
Min links: 0
Aggregator selection policy (ad_select): stable
System priority: 65535
System MAC address: d6:5b:da:5f:f3:0b
Active Aggregator Info:
	Aggregator ID: 1
	Number of ports: 2
	Actor Key: 15
	Partner Key: 15
	Partner Mac Address: 8a:74:73:d8:52:96

Slave Interface: eth1
MII Status: up
Speed: 10000 Mbps
Duplex: full
Link Failure Count: 0
Permanent HW addr: d6:5b:da:5f:f3:0b
Slave queue ID: 0
Aggregator ID: 1
Actor Churn State: monitoring
Partner Churn State: monitoring
Actor Churned Count: 0
Partner Churned Count: 0
details actor lacp pdu:
    system priority: 65535
    system mac address: d6:5b:da:5f:f3:0b
    port key: 15
    port priority: 255
    port number: 1
    port state: 63
details partner lacp pdu:
    system priority: 65535
    system mac address: 8a:74:73:d8:52:96
    oper key: 15
    port priority: 255
    port number: 1
    port state: 63
```

(The same block follows for eth2.)

| Field | Meaning |
| --- | --- |
| `Bonding Mode` | How the bundle works, see the next table |
| `Transmit Hash Policy` | From what the hash is made |
| `MII Status`, `MII Polling Interval` | Is the cable alive? Checked every 100 ms |
| `Up Delay`, `Down Delay`, `Peer Notification Delay` | Extra waiting times. 0: none |
| `LACP active: on` | Sends LACP messages by itself |
| `LACP rate: fast` | One message per second. `slow`: every 30 seconds |
| `Min links` | How many cables must live so that the bundle counts as up |
| `Aggregator selection policy` | Which group wins if there are two. `stable`: keep the present one |
| `System priority`, `System MAC address` | This side, as it introduces itself |
| **`Number of ports: 2`** | **The most important line:** two cables really work together |
| `Actor Key`, `Partner Key` | Ports with the same key may join. Speed and duplex go into it |
| `Partner Mac Address` | The switch on the other side. `00:00:00:00:00:00` means: **nobody answers LACP there** |
| `Link Failure Count` | How often this cable has failed |
| `Permanent HW addr` | The original MAC address of the card. The bundle uses one common address |
| `Slave queue ID` | Send queue, unimportant here |
| `Aggregator ID` | Must be the same for all cards. Different numbers: they are **not** in the same bundle |
| `Churn State`, `Churned Count` | Whether, and how often, this side could not agree with the other |
| `details actor`, `details partner` | The last LACP message of this side and the other one: priority, address, key, port |
| `port state: 63` | Six yes-or-no answers as a number. 63 = all yes: active, fast, can join, in sync, receives, sends. The port works |

**When is a cable thrown out of the bundle?** After three missing messages. With `fast`, this is 3 seconds, with `slow` 90 seconds. A bundle without a protocol (`mode on`) notices nothing, as long as the link light is on.

Modes of the Linux bonding driver:

| Mode | Name | Needs help from the switch? | Use |
| --- | --- | --- | --- |
| 1 | `active-backup` | No. One card works, the other waits | Simple and safe, also over two different switches |
| 4 | `802.3ad` | Yes, LACP | Normal in data centres |
| 0 | `balance-rr` | Yes, static | Packets in turn, wrong order. Avoid |
| 2, 3 | `balance-xor`, `broadcast` | Yes, static | Rare |
| 5, 6 | `balance-tlb`, `balance-alb` | No | Balances with tricks. Rare |

**Over two switches:** a normal bundle ends at one switch. If this switch dies, the bundle is dead. With **MLAG** (Cisco: **vPC**, or a **stack** of switches) two switches pretend to be one. The server puts one cable into each. This is the normal case for important servers.

| | Stack | MLAG, vPC |
| --- | --- | --- |
| Works like | **One** switch with one configuration and one address | **Two** independent switches |
| Update | Often all at once | One after the other |
| Control plane (the thinking part) | **One.** The active switch does spanning tree, routing and management for all | **Two.** Each thinks for itself, and they compare their tables over the peer link |
| A software fault | Can hit all | Hits one |

**A spare switch for the stack** needs the same software version. `V-Mismatch` in `show switch` means: it has another one. Let the active switch update it, then restart it. Before you add it, compare model and licence, and set its number and priority. The configuration of the ports stays in the active switch, under this number.

MLAG needs two connections between the switches: the **peer link** (compares tables, carries some data) and the **keepalive** (a heartbeat). If the peer link breaks but the heartbeat lives, the second switch closes its ports, so that both do not work against each other (split brain). A device with a cable to only one of them is an **orphan**, and may lose its connection then.

### On Cisco devices

Spanning tree:

```text
SW1(config)# spanning-tree mode rapid-pvst
SW1(config)# spanning-tree vlan 10 root primary
SW1(config)# spanning-tree vlan 20 root secondary
SW1(config)# spanning-tree vlan 30 priority 8192
SW1(config)# interface range g0/1 - 20
SW1(config-if-range)# spanning-tree portfast
SW1(config-if-range)# spanning-tree bpduguard enable
SW1(config-if-range)# exit
SW1(config)# interface g0/22
SW1(config-if)# spanning-tree guard root
SW1(config-if)# interface g0/23
SW1(config-if)# spanning-tree guard loop
```

`interface range g0/1 - 20` configures ports 1 to 20 at once. The prompt becomes `config-if-range`.

**From PVST+ to Rapid PVST+ in a running network:** one switch after the other, in a maintenance window, the root first. The command restarts spanning tree on this switch, so the traffic stops for a short time. **Before:** check who is root, and set PortFast on the ports of the PCs. **After:** `show spanning-tree` must say `protocol rstp`, and no port may show `Peer(STP)` any more, because this neighbour still speaks the old form.

`root primary` sets the priority to 24576 (or lower, if necessary), `root secondary` to 28672. For all edge ports at once: `spanning-tree portfast default` and `spanning-tree portfast bpduguard default`. On a trunk to a server: `spanning-tree portfast trunk`. (Plain `spanning-tree portfast` has no effect on a trunk.) Root guard and loop guard: `spanning-tree guard root`, `spanning-tree guard loop` at the interface.

**`root primary` runs only once.** It is a small helper that looks at the network **now** and writes a fixed number into the configuration. If the present root has more than 24576, it writes 24576. If the present root is already at 24576 or lower, it writes 4096 less than that root (root has 16384: it writes 12288). If somebody later adds a switch with a lower number, nothing reacts, and the root moves. Against this, use **root guard**.

```text
SW3# show spanning-tree vlan 10
VLAN0010
  Spanning tree enabled protocol rstp
  Root ID    Priority    24586
             Address     0011.2233.4401
             Cost        4
             Port        1 (GigabitEthernet0/1)
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec

  Bridge ID  Priority    32778  (priority 32768 sys-id-ext 10)
             Address     0011.2233.4403
             Hello Time   2 sec  Max Age 20 sec  Forward Delay 15 sec
             Aging Time  300 sec

Interface           Role Sts Cost      Prio.Nbr Type
------------------- ---- --- --------- -------- --------------------------------
Gi0/1               Root FWD 4         128.1    P2p
Gi0/2               Altn BLK 4         128.2    P2p
Gi0/5               Desg FWD 19        128.5    P2p Edge
```

- **Root ID:** the root has priority 24586 (24576 + VLAN 10). `Cost 4` over `Port 1`. If this switch is the root itself, it says `This bridge is the root`.
- **Bridge ID:** this switch. `sys-id-ext 10` is the VLAN number.
- **Role:** `Root`, `Desg` (designated), `Altn` (alternate), `Back` (backup). **Sts:** `FWD`, `BLK`, `LRN`.
- **Prio.Nbr:** port priority and number. **Type:** `P2p` full duplex between two devices, `Shr` half duplex, `Edge` PortFast is active.

- `BKN*` with a remark such as `*PVID_Inc`: **broken**, blocked because of a contradiction. `PVID_Inc`: the native VLANs of both sides differ. It heals by itself when they are equal.
- `Aging Time`: after so many seconds, the switch forgets a MAC address that it did not see. Shorter after a topology change.

A port is `err-disabled`: `show interfaces status err-disabled` tells the reason. Remove the cause, then `shutdown` and `no shutdown`. Automatically: `errdisable recovery cause bpduguard`. `errdisable recovery interval 300` sets the time, and `show errdisable recovery` shows for which causes it is on. But while the cause exists, the port goes on and off for ever.

A bundle, on both sides:

```text
SW1(config)# interface range g0/23 - 24
SW1(config-if-range)# channel-group 1 mode active
SW1(config-if-range)# exit
SW1(config)# interface port-channel 1
SW1(config-if)# switchport mode trunk
SW1(config-if)# switchport trunk allowed vlan 10,20
```

| Mode | Protocol | Works together with |
| --- | --- | --- |
| `active` | LACP, asks by itself | `active`, `passive` |
| `passive` | LACP, only answers | `active`. (Two `passive` sides wait for ever) |
| `desirable`, `auto` | PAgP | `desirable` with `desirable` or `auto` |
| `on` | Static | Only `on`. Needed for older Cisco Wi-Fi controllers (AireOS): they speak neither LACP nor PAgP |

All cables of a bundle must be equal: speed, duplex, mode, native VLAN, allowed VLANs. Always configure the **port channel**, not the single ports.

Two more rules: the **number** of the bundle is only a local name. `channel-group 1` here and `channel-group 5` at the neighbour is fine. And one bundle speaks **one** protocol: `active` or `passive` (LACP) together with `desirable` or `auto` (PAgP, the old one of Cisco) is refused.

**A layer 3 bundle** between two switches, complete. `no switchport` comes **before** `channel-group`, otherwise the port channel becomes layer 2, and both do not fit together:

```text
SW1(config)# interface range g0/21 - 22
SW1(config-if-range)# no switchport
SW1(config-if-range)# channel-group 2 mode active
SW1(config-if-range)# exit
SW1(config)# interface port-channel 2
SW1(config-if)# no switchport
SW1(config-if)# ip address 10.0.12.1 255.255.255.252
```

On SW2 the same with 10.0.12.2. Check: `show etherchannel summary` must show `Po2(RU)`: R = layer 3, U = in use, and both ports with `(P)`. `show ip interface brief` shows the address at `Port-channel2`, not at the single ports. Then `ping 10.0.12.2`.

```text
SW1# show etherchannel summary
Group  Port-channel  Protocol    Ports
------+-------------+-----------+-----------------------------------------------
1      Po1(SU)         LACP      Gi0/23(P)   Gi0/24(I)
```

`Po1(SU)`: S = layer 2 (R = layer 3), U = in use (D = down). For the ports: **P** = in the bundle, good. **I** = stands alone, no LACP from the other side. **s** = suspended, the settings do not fit. **D** = down. Here, port 24 has a problem.

**A server that starts over the network** does not speak LACP yet, and many switches then suspend the port (`s`). `no port-channel standalone-disable` at the port channel lets the port work alone until LACP begins. Other makers call this *LACP fallback*.

`port-channel load-balance src-dst-ip` sets the hash, `show etherchannel load-balance` shows it.

**With ports in the calculation:** `port-channel load-balance src-dst-port`, on other models `src-dst-mixed-ip-port`. `?` shows what your model knows.

**Which cable does this connection take?** On older IOS switches, `test etherchannel load-balance interface port-channel 1 ip 10.1.1.5 10.1.2.9` calculates it for one pair of addresses. Newer models with IOS XE (Catalyst 9000) do not have this command. There, look with `?` behind `show platform software fed switch active etherchannel 1`. So if only one user has trouble, you know which cable to look at: read its error counters, and switch it off for a test.

## Worked example

**Problem:** a server has two 10 Gbit/s cards in a bundle. The administrators complain: "A backup gets only 10 Gbit/s. And on graphs, one cable is full and the other empty."

1. **Is the bundle healthy?** `cat /proc/net/bonding/bond0`: `Number of ports: 2`, same aggregator ID, partner address is there. Yes.
2. **One backup is one TCP connection.** One connection takes one cable. 10 Gbit/s is the maximum. This is correct.
3. **But other traffic?** The hash policy is `layer2`. The server talks to everything through **one** gateway, so always the same MAC address, so always the same hash, so always the same cable.
4. Change to `layer3+4`. Now connections spread, because the ports are different. The switch decides for the other direction: there, the hash must be changed too.
5. **For the backup:** let the program open four connections at the same time. They spread over the cables with some luck. (With hashes, two may still meet on one cable.) If one single stream must be faster, only a faster card helps.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

```mermaid
flowchart TB
  sw1 --- sw2
  sw1 --- sw3
  sw2 --- sw3
  pc["pc 10.12.0.10"] --- sw2
  sw3 === server["server 10.12.0.20<br/>two cables, bond0"]
```

**Part 1: a storm.** This is safe, because it stays inside the small machine.

1. `sudo STP=0 ./12-loops-and-bundles/setup.sh` starts the switches **without** spanning tree.
2. `on pc ip -s link show eth0`: the counters `RX packets` are near 0.
3. Send one single broadcast, and pull a cable after two seconds:

   ```bash
   on pc arping -c 1 -w 1 -I eth0 10.12.0.99; sleep 2; sudo ip -n sw1 link set to-sw2 down
   ```

4. Look at the counters again. How many frames came from one?
5. `sudo ./12-loops-and-bundles/teardown.sh`

**Part 2: spanning tree.**

6. `sudo ./12-loops-and-bundles/setup.sh`, then wait 10 seconds.
7. For all three switches: `sudo bridge -n sw1 link show`, then sw2 and sw3. Which port is `blocking`? Did you expect it?
8. **Pull a cable while a ping runs.** In a second terminal: `on pc ping -i 0.2 10.12.0.20`. In the first: `sudo ip -n sw3 link set to-sw1 down`. The ping stops, and continues after 8 to 9 seconds. Look at the states during this time: `listening`, `learning`, `forwarding`. Repair: `sudo ip -n sw3 link set to-sw1 up`.

**Part 3: the bundle.**

9. `on server cat /proc/net/bonding/bond0`: find `Number of ports: 2`.
10. Let the ping run, and pull one cable of the bundle: `sudo ip -n server link set eth1 down`. Nothing is lost. Compare with step 8. Plug it in again: `sudo ip -n server link set eth1 up`.
11. `sudo ./12-loops-and-bundles/teardown.sh`

## Exercises

**Recall**

1. Why does a loop with IP routers end by itself, but a loop with switches not?
2. In which order does spanning tree decide?
3. What is the difference between PortFast and BPDU guard?

**Apply**

4. Four switches in a square A-B-C-D-A, all 1 Gbit/s. Priorities: A 32768, B 4096, C 32768, D 32768. MAC addresses rise from A to D. Which port is blocked?
5. In the lab: make sw2 the root (`sudo ip -n sw2 link set br0 type bridge priority 0`). Predict first which port will be blocked, then check.
6. Write the Cisco configuration for an LACP bundle of g0/1 and g0/2 as a trunk for VLAN 5 and 6.

**Troubleshoot**

7. Every PC needs 30 seconds after switching on until it gets an address. What is missing?
8. `show etherchannel summary` shows both ports with `(I)`. The other side is configured with `mode on`. Explain.
9. A port is `err-disabled` because of BPDU guard. The user says: "I only connected a small box to have more sockets."

**Design**

10. Two central switches, 20 floor switches, each with one cable to both central ones, 10 VLANs. Plan the roots so that both cables are used.
11. How could you build the same network without any blocked cable?
12. A server must survive the death of a switch. What do you need?

<details>
<summary>Solutions</summary>

1. IP has a TTL that falls at each router. An Ethernet frame has nothing like that.
2. Smallest bridge ID is the root. Then smallest cost to the root. Then the smaller bridge ID of the neighbour, then the smaller port ID.
3. PortFast lets the port forward at once. BPDU guard switches it off when a switch appears there.
4. Root is B. A and C are directly at B (4). D has two ways, over A and over C, both 8. The neighbour with the smaller bridge ID is A. So D's port to A is the root port, and D's port to C is blocked. (On the cable C-D, C is designated with cost 4.)
5. Costs are equal everywhere. sw1 and sw3 both have cost 2 to sw2. On the cable between them, sw1 has the smaller ID (4096). So sw3 blocks `to-sw1`.
6. `interface range g0/1 - 2`, `channel-group 1 mode active`, `exit`, `interface port-channel 1`, `switchport mode trunk`, `switchport trunk allowed vlan 5,6`. The same on the other side.
7. PortFast (edge port) on the ports to the PCs.
8. `on` does not speak LACP. This side waits for LACP messages and leaves the ports alone. Both sides need `active`, or one `passive`.
9. The box is a switch that speaks spanning tree. The protection worked. Give the user another socket or an approved switch, then `shutdown`, `no shutdown`.
10. Rapid PVST+: central 1 is `root primary` for VLAN 1 to 5 and `secondary` for 6 to 10, central 2 the other way round. The gateway of each VLAN should be on its root: see [Gateway redundancy](/networking/16-gateway-redundancy/).
11. MLAG (vPC, stack): both central switches look like one, and the two cables become a bundle. Or routing down to the floor switches, with two equal routes.
12. Two switches with MLAG and an LACP bundle over both. Or without MLAG: `active-backup` in the server, one card in each switch.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, wait 10 seconds, then `sudo ./12-loops-and-bundles/break.sh`, and wait 10 seconds again.

**What the monitoring reports:** "1. The traffic between sw1 and sw2 now goes over sw3, a small old switch. 2. The bundle of the server has only half its speed." Users do not notice anything yet.

Plan: sw1 should be the root, sw2 its replacement, and the server should use both cables.

<details>
<summary>Solution</summary>

1. `sudo bridge -n sw1 link show`, and the same for sw2 and sw3: now `sw2: to-sw1` is `blocking`. So the tree has another root. `on sw2 cat /sys/class/net/br0/bridge/root_id` shows `0000.020000000004`: priority 0. `on sw3 cat /sys/class/net/br0/bridge/bridge_id` shows the same: sw3 is the root.
2. Somebody gave sw3 the priority 0. Back to the normal value: `sudo ip -n sw3 link set br0 type bridge priority 32768`. After about 15 seconds, sw1 is the root again.
3. `on server cat /proc/net/bonding/bond0`: `Number of ports: 1`. eth2 has another `Aggregator ID` than eth1, and in `details partner`, its `port state` is 0. So nobody answers LACP on this cable. On sw3, `sudo ip -n sw3 -br link` shows that `lag2` has no `SLAVE` mark: it was taken out of the bundle.
4. Repair: `sudo ip -n sw3 link set lag2 down`, `sudo ip -n sw3 link set lag2 master bond0`, `sudo ip -n sw3 link set lag2 up`. (A card must be down to join a bundle.) After some seconds, `Number of ports: 2`.

With real switches, root guard on the ports towards sw3 would have prevented the first fault.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Why does a frame run in a loop for ever?
- Because switches are too fast
+ Because the Ethernet header has no TTL
- Because broadcasts are encrypted
! Only IP has a TTL.

? How is the root bridge chosen?
- The newest switch
- The highest bridge ID
+ The smallest bridge ID
! First the priority, then the MAC address.

? What is the default priority of a bridge? Type the number.
= 32768
! Changes only in steps of 4096.

? Which feature lets a port to a PC forward at once?
- Root guard
+ PortFast
- Loop guard
! Also called edge port.

? What happens with BPDU guard when a switch is connected?
+ The port is switched off (err-disabled)
- The switch becomes the root
- Nothing
! Then an administrator must look at it.

? Two cables of 1 Gbit/s are one LACP bundle. How fast can one single TCP connection be? Type the number in Gbit/s.
= 1
! One connection always uses one cable.

? Side A is `mode passive`, side B is `mode passive`. What happens?
- The bundle works
+ No bundle: both wait
- A loop
! At least one side must be `active`.

? How many seconds does a port need with classic STP from listening to forwarding, with normal timers?
- 2
+ 30
- 300
! 15 listening plus 15 learning.

? What is the name of the RSTP role for the replacement way to the root? Type one word.
~ alternate
! It takes over at once.

? All lamps of all switches blink together and everything is slow. What is likely?
- A DNS fault
+ A broadcast storm from a loop
- A full DHCP range
! Unplug the connections between the switches one by one.
```

## Common mistakes

- **Leaving the choice of the root to chance.** Then the oldest switch in the cellar is the centre.
- **Switching spanning tree off** "because it makes trouble". It hides the trouble until the next loop.
- **BPDU filter instead of BPDU guard.** The names sound alike, the effect is opposite.
- **Static bundles.** One wrong cable, and there is a loop or a black hole.
- **Changing single ports of a bundle.** Change the port channel.
- **Expecting double speed for one download.**

## In production

- **Modern data centres** avoid spanning tree. They route between all switches (**spine-leaf**) and use all cables: [Network design](/networking/41-network-design/).
- **Virtual switches** of hypervisors (VMware, Hyper-V) do not take part in spanning tree. So their ports need PortFast on the physical switch, and BPDU guard shows when a virtual machine builds a bridge. Several cables to a VMware server normally need **no** bundle: its usual method ("route based on originating virtual port") gives each virtual machine one of the cables. The switch ports are then simply equal, independent trunks. A bundle is only for the method "IP hash" (static) or LACP.
- **Kubernetes nodes** normally use an LACP bundle over two switches with MLAG.
- **In the cloud** you never see any of this. The provider has solved it.

## Oral questions

1. *Somebody plugs both ends of a cable into the wall. What happens, second by second?* Strong answer: first broadcast, copies, full lines, flapping MAC table, with STP a blocked port, with BPDU guard err-disabled. ([What a loop does](#what-a-loop-does))
2. *Find the blocked port in a triangle.* Strong answer: root, root ports, designated ports, rest. ([How spanning tree decides](#how-spanning-tree-decides))
3. *What does RSTP do better?* Strong answer: agreement instead of timers, alternate port, edge ports, own BPDUs. ([States and time](#states-time-and-the-fast-version))
4. *Why is a bundle not a double-speed cable?* Strong answer: hash, order of the packets, choice of the hash. ([Bundles](#bundles-several-cables-as-one))
5. *How do you protect ports for users?* Strong answer: PortFast, BPDU guard, storm control, unused ports off. ([Protect the tree](#protect-the-tree))

## Cheat sheet

| Task | Linux | Cisco |
| --- | --- | --- |
| Port states | `bridge link show` | `show spanning-tree vlan 10` |
| Priority | `ip link set br0 type bridge priority 4096` | `spanning-tree vlan 10 root primary` |
| Switch on | `ip link set br0 type bridge stp_state 1` | On by default |
| Edge port and guard | | `spanning-tree portfast`, `spanning-tree bpduguard enable` |
| Bundle | `ip link add bond0 type bond mode 802.3ad` | `channel-group 1 mode active` |
| State of the bundle | `cat /proc/net/bonding/bond0` | `show etherchannel summary` |

| Fact | Value |
| --- | --- |
| STP, RSTP, MSTP | 802.1D, 802.1w, 802.1s |
| LACP | 802.3ad, 802.1AX |
| Hello, max age, forward delay | 2 s, 20 s, 15 s |
| Cost of 1 / 10 Gbit/s (short) | 4 / 2 |
| BPDU address | 01:80:c2:00:00:00 |

## Primary sources

- [IEEE 802.1Q (contains RSTP and MSTP)](https://standards.ieee.org/ieee/802.1Q/10323/), [IEEE 802.1AX](https://standards.ieee.org/ieee/802.1AX/6768/)
- [Linux bonding documentation](https://docs.kernel.org/networking/bonding.html), [`bridge(8)`](https://man7.org/linux/man-pages/man8/bridge.8.html)
- [Cisco: understanding Rapid Spanning Tree](https://www.cisco.com/c/en/us/support/docs/lan-switching/spanning-tree-protocol/24062-146.html)

```next
You know why a circle kills a network, and how to have two cables without danger.
Mira's network is solid now. But a letter from the provider lies on the table: "We give you a new address." It has letters in it and is as long as a phone number from space. Why? Because the world has run out of the old ones.
/networking/13-ipv6/ | IPv6
```
