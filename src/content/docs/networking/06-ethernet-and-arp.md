---
title: Ethernet, switches and ARP
description: What a frame looks like, how a switch learns, how a computer finds the MAC address of a neighbour, and what goes wrong there.
sidebar:
  label: Ethernet, switches and ARP
  order: 5
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, iproute2, tcpdump, arping. Cisco commands come from the documentation and were not run by us.*

```story
Mira unpacks a new switch. No screen, no buttons, no settings. She plugs in ten cables, and everything works at once.
"Who told this box which device is where?" she asks. Good question. Nobody did.
```

```guess
? A brand-new switch gets its first packet, for a device that it does not know. What does it do?
- It throws it away
+ It sends it out of all other sockets
- It asks the router
! And from the answer it learns where the device is. After a few seconds, it knows everybody. You will watch it learn in a minute.
```

## The basics first

### One job: from socket to socket

A **switch** has many sockets, called **ports**. (Careful: this is another meaning of the word. These ports are holes for cables. The ports of programs, such as 443, are only numbers.)

Its job: a message comes in at one socket, and it must leave at the right one. The message carries a label with two MAC addresses: **for whom** and **from whom**.

```boxes
title What a switch reads on each message
row
seg For: 52:54:00:00:00:20 | the receiver | orange
seg From: 52:54:00:00:00:11 | the sender | green
seg the content | the switch does not look inside | gray
```

Such a message with a MAC label is called a **frame**.

### How it learns

Here is the clever part. The switch looks at the **sender** and at the socket through which the message came in. That is all it needs:

```scene
title A new switch learns where everybody is
a laptop 0,0.9 "Laptop" "MAC ends in 11"
s switch 45,0.9 "Switch"
b printer 100,0 "Printer" "MAC ends in 20"
c phone 100,1.6 "Phone" "MAC ends in 30"
a -- s
s -- b
s -- c
step The switch is new. Its list is empty. | | hi s
step The laptop sends something to the printer. The switch reads the **sender**: "MAC 11 is at socket 1." It writes that down. | a>s "for 20, from 11" | hi s
step But where is 20? It does not know. So it sends the message to **everybody**. This is called **flooding**. | s>b "for 20" orange ; s>c "for 20" orange | hi b,c
step The phone sees: not for me. It throws the message away. The printer answers, and the switch learns again: "MAC 20 is at socket 2." | b>s "for 11, from 20" green | hi s
step From now on, it sends directly. The phone hears nothing any more. | a>s>b "for 20" green | hi b
```

A switch is like a new teacher who learns the names of the class by listening. Nobody has to give a list to the teacher.

### Who tells the laptop the MAC address?

The laptop wants to print. It knows the **IP** address of the printer: `192.168.1.20`. But the switch needs a **MAC** address on the label. So the laptop must find it out. How do you find a person in a full room if you know only the name? You **shout**:

```scene
title ARP: a loud question and a quiet answer
a laptop 0,0.8 "Laptop" "192.168.1.11"
s switch 45,0.8 "Switch"
b printer 100,0 "Printer" "192.168.1.20"
c phone 100,1.6 "Phone" "192.168.1.30"
a -- s
s -- b
s -- c
step The laptop shouts to **everybody**: "Who has 192.168.1.20? Tell me your MAC address!" | a>s "Who has .20?" orange ; s>b orange ; s>c orange | hi a
step The phone thinks: that is not me. It stays silent. | | hi c
step The printer answers, and only to the laptop: "That is me. My MAC address ends in 20." | b>s>a "I have .20" green | hi b
step The laptop notes it down for some minutes. Now it can put the right label on its message. | a>s>b "print this" | hi a
```

This question-and-answer game is called **ARP**, address resolution protocol. It happens all day in every network, and nobody notices it.

You have seen its result already: the list that `ip neigh` showed you on [the page with the first commands](/networking/00-5-first-commands/).

```guess
? The laptop wants to reach a website in another country. For whose MAC address does it shout?
- For the MAC address of the web server
+ For the MAC address of the router
! The shout is heard only in the own street. And for another street, the message goes to the router anyway. So the laptop needs the MAC address of the **router**, and only that.
```

### Two words for later

- **Broadcast:** a message for everybody in the network. The shout was one.
- **Broadcast domain:** all devices that hear such a shout. It ends at the router. A router does not pass shouts on. If it did, you would hear the shouts of the whole world.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Reading packets](/networking/07-packet-capture/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A server gets a new address. Everything is correct, and it can be pinged from its own network. But for the next four hours, some users reach it and others land on a printer login page. The old owner of this address was never switched off. Two devices answer to the same question: "Who has 10.6.0.2?"

Every packet on its way crosses its last metres with Ethernet and ARP. If you understand these two, such "ghosts" have an explanation.

## Objectives

After this page you can:

- read a MAC address, and name the parts of an Ethernet frame
- explain how a switch learns, forwards and floods
- explain collision domains and broadcast domains
- describe ARP step by step, and read the ARP table of a host
- predict which MAC address a frame has when the destination is near or far
- find a duplicate IP address, and find the port where a device is connected

## Prerequisites

- [Layers](/networking/02-layers/)
- [IPv4 addresses](/networking/03-ipv4-addresses/)

## Mental model

A new teacher comes into a class and does not know anybody. A letter for "Maya" arrives. The teacher calls: "Maya?" (**flooding**), and somebody in the third row answers. The teacher notes: "Maya, third row." The next letter goes directly there (**forwarding**). After some time, the teacher knows the whole class, only by listening. If somebody is quiet for a long time, the note is thrown away (**aging**).

This is a switch. It needs no configuration. It learns from the **sender** of each frame.

## In depth

### The MAC address

```boxes
title Who made this network card? The first half tells you
row
seg 00:50:56 | the maker (OUI), here VMware | blue
seg 12:34:56 | the number of the card | green
```

A MAC address has 48 bits, written as six pairs of hexadecimal digits: `52:54:00:12:34:56`. Windows writes `52-54-00-12-34-56`, and Cisco `5254.0012.3456`. All three are the same.

**Hexadecimal** digits go from 0 to 9 and on with a to f, for 10 to 15. One digit stands for four bits, and two digits for one byte.

- The first three pairs belong to the maker of the card: the **OUI** (organizationally unique identifier). `00:50:56` belongs to VMware, for example. (`52:54:00`, which you see often on Linux, is not a maker's number. The program QEMU for virtual machines uses it by habit.) So a list of makers tells you whether an unknown device is a printer or a phone.
- The last three pairs are the number of the card.

| Address | Meaning |
| --- | --- |
| `ff:ff:ff:ff:ff:ff` | **Broadcast**: everybody |
| Begins with `01:00:5e` | IPv4 **multicast** |
| Begins with `33:33` | IPv6 multicast |
| Second digit is `2`, `6`, `a` or `e` (such as `02:...`) | **Locally administered**: chosen by software and not by a factory. Virtual machines, containers, and phones that hide their real address |

**The general rule** is in the lowest bit of the first byte. First byte **even** (`00`, `52`): **unicast**, one device. First byte **odd** (`01`, `33`): **multicast**, a group. All ones (`ff:ff:ff:ff:ff:ff`): **broadcast**, everybody.

Phones today use a **random** MAC address for each Wi-Fi network, so that shops cannot follow people. So a MAC address is a poor proof of who somebody is. It can also be changed with one command.

**What breaks with random addresses:** everything that knows a device by its MAC address. DHCP reservations, MAC filters, the login pages of hotels, parental control. They also use up addresses at the DHCP server. The cure for your own network: in the Wi-Fi settings of the device, switch the private address off **for this one network name**.

### The Ethernet frame

```text
| preamble | dest MAC | source MAC | type | payload          | FCS |
|    8     |    6     |     6      |  2   |  46 to 1500      |  4  |   bytes
```

| Part | Meaning |
| --- | --- |
| **Preamble** (and start of frame) | 10101010..., so that the receiver finds the rhythm. Not counted as part of the frame |
| **Destination MAC** | First, so that a switch can decide early |
| **Source MAC** | From this, switches learn |
| **Type** | What is inside: `0x0800` IPv4, `0x0806` ARP, `0x86dd` IPv6, `0x8100` a VLAN tag |
| **Payload** | The IP packet. At least 46 bytes; shorter content is filled up (**padding**) |
| **FCS** | Frame check sequence: a checksum (**CRC**) over the whole frame. If it is wrong, the frame is thrown away silently. Ethernet never repeats. TCP does |

**Type or length?** The same two bytes can have two meanings. A value of 1536 (`0x0600`) or more is a **type**, as in the table. A value of 1500 or less is the **length** of the content. This is the older form of 802.3, and spanning tree and CDP still use it.

So a frame has between **64 and 1518 bytes**. Smaller ones are **runts**, larger ones **giants**. (With a VLAN tag, 1522 are allowed.) tcpdump does not see the preamble and the FCS, because the card removes them.

**Why at least 64 bytes?** It comes from the time of half duplex. A sender only notices a collision while it is still sending. 64 bytes take long enough that a collision at the far end of the longest allowed cable comes back in time.

**What the cable really carries.** Between two frames there is a pause of 12 byte times. So 1460 bytes of data cost 1500 + 14 + 4 + 8 + 12 = 1538 bytes on the cable. That is 94.9%: a gigabit line gives at most about 949 Mbit/s to a download.

### How a switch works

A switch has a table: MAC address, port, age. Cisco calls it **MAC address table** or CAM table, and Linux **FDB** (forwarding database). For every frame that arrives, it does two things:

```mermaid
flowchart TD
  F["Frame arrives on port 1"] --> L["Learn: source MAC is on port 1"]
  L --> Q{"Destination MAC<br/>in the table?"}
  Q -->|"yes, port 2"| O["Send only to port 2<br/>(forward)"]
  Q -->|"yes, port 1"| D["Throw away: the receiver<br/>already has it (filter)"]
  Q -->|no| X["Send to all ports<br/>except port 1 (flood)"]
  Q -->|"broadcast ff:ff:..."| X
```

Look at an example. A, B and C are connected to ports 1, 2 and 3. The table is empty.

| Step | Frame | The switch learns | What it does |
| --- | --- | --- | --- |
| 1 | A sends to B | A is on port 1 | It does not know B: **flood** to 2 and 3. C ignores the frame |
| 2 | B answers A | B is on port 2 | It knows A: **forward** only to port 1 |
| 3 | A sends to B | (A again: the age starts anew) | It knows B: forward only to port 2 |

C sees only the first frame. That is why listening to others on a switch does not work so easily, and why a switch is much faster than a hub.

An entry disappears after **300 seconds** without a frame from this device. When a device moves to another port, its first frame corrects the table.

And when a port goes **down**, the switch deletes all addresses of this port at once. Frames for this device are then sent to all ports, until it speaks again from its new place.

**What happens when the table is full?** Cheap switches have room for 8000 addresses. Then everything unknown is flooded, and the switch behaves like a hub. Attackers use this: see [Attacks on the local network](/networking/31-local-attacks/).

Two old words for how a switch passes a frame on:

- **Store-and-forward:** receive the whole frame, check the FCS, then send. Broken frames stop here. This is normal today.
- **Cut-through:** begin to send as soon as the destination is known. Faster by some microseconds, but it also passes on broken frames. Used in very fast data centre switches.

A **managed** switch can be configured (VLANs, monitoring, protection). An **unmanaged** one has only sockets.

### Collision domain and broadcast domain

| | **Collision domain** | **Broadcast domain** |
| --- | --- | --- |
| Question | Who can disturb whom when both send at once? | Who hears a broadcast? |
| Ends at | Every **port of a switch** | Every **router** (and every VLAN border) |
| Hub with 8 PCs | 1 | 1 |
| Switch with 8 PCs | 8 | 1 |
| Router with 3 ports | 3 | 3 |

This is a favourite exam question. Count the ports of switches and routers for collision domains, and only the ports of routers for broadcast domains. (With full duplex there are no collisions at all, but the word has stayed.)

### ARP: from the IP address to the MAC address

A host wants to send to 10.6.0.2. It knows the IP address. But the frame needs a MAC address. **ARP** (address resolution protocol) asks:

```mermaid
sequenceDiagram
  participant A as pc1 10.6.0.1
  participant S as Everybody else
  participant B as pc2 10.6.0.2
  Note over A: ARP table: no entry for 10.6.0.2
  A->>S: Broadcast: who has 10.6.0.2? Tell 10.6.0.1
  A->>B: (the same broadcast)
  Note over S: Not me. Ignore
  B->>A: Unicast: 10.6.0.2 is at 02:00:00:00:00:03
  Note over A: Write it into the table
  A->>B: Now the real packet
```

1. The question goes to all (`ff:ff:ff:ff:ff:ff`).
2. Only the owner answers, and only to the one who asked.
3. The answer is kept in the **ARP table** (Linux: neighbour table) for some time. Otherwise there would be a question before every packet.
4. The owner also learns something: the question contained the address of `pc1`. So it need not ask back.

This is what `pc2` saw:

```console
02:00:00:00:00:01 > ff:ff:ff:ff:ff:ff, ethertype ARP (0x0806), length 42: Request who-has 10.6.0.2 tell 10.6.0.1, length 28
02:00:00:00:00:03 > 02:00:00:00:00:01, ethertype ARP (0x0806), length 42: Reply 10.6.0.2 is-at 02:00:00:00:00:03, length 28
02:00:00:00:00:01 > 02:00:00:00:00:03, ethertype IPv4 (0x0800), length 98: 10.6.0.1 > 10.6.0.2: ICMP echo request, id 9103, seq 1, length 64
02:00:00:00:00:03 > 02:00:00:00:00:01, ethertype IPv4 (0x0800), length 98: 10.6.0.2 > 10.6.0.1: ICMP echo reply, id 9103, seq 1, length 64
```

`length 28` is the ARP message, and `length 42` is the message plus 14 bytes of Ethernet header. Is that not smaller than 64? tcpdump looks **before** the frame is filled up, and does not count the checksum. On a real cable, it is filled up to 64.

The 28 bytes of ARP contain: kind of network (1 = Ethernet), kind of address (0x0800 = IPv4), their lengths (6 and 4), the **operation** (1 = request, 2 = reply), and then four addresses: sender MAC, sender IP, target MAC (in a request all zeros, because that is the question), target IP.

And this is everything that `pc3`, on the same switch, saw at the same time:

```console
02:00:00:00:00:01 > ff:ff:ff:ff:ff:ff, ethertype ARP (0x0806), length 42: Request who-has 10.6.0.2 tell 10.6.0.1, length 28
```

Only the broadcast. The rest went directly from port to port. This is the switch at work.

### Near and far: whose MAC address?

ARP works only inside your own network, because a broadcast does not pass a router. So:

| Destination | The host asks ARP for | Destination MAC in the frame | Destination IP in the packet |
| --- | --- | --- | --- |
| In my network | The destination | The destination | The destination |
| In another network | **The default gateway** | **The gateway** | The destination |

**No ARP is needed on an old serial line** (PPP or HDLC). There is only one possible receiver at the other end, so there are no MAC addresses. But every Ethernet cable needs ARP for IPv4, even if only two routers hang on it.

The second line is the heart of routing. The packet is addressed to the far server, but the frame is addressed to the router. You saw it in the lab about [layers](/networking/02-layers/).

### Read the ARP table

```console
$ on pc1 ip neigh
10.6.0.77 dev eth0 INCOMPLETE
10.6.0.2 dev eth0 lladdr 02:00:00:00:00:03 REACHABLE
```

`lladdr` is the link layer address, so the MAC address. The last word is the state:

| State | Meaning |
| --- | --- |
| `REACHABLE` | Confirmed less than about 30 seconds ago |
| `STALE` | Known, but old. It is still used, and checked at the next packet. **Normal** |
| `DELAY`, `PROBE` | Being checked at this moment |
| `INCOMPLETE` | Asked, and no answer yet |
| `FAILED` | **Nobody answered.** The host is off, in another VLAN, or the address is wrong. If both hosts work otherwise: something keeps them apart on purpose, for example a private VLAN ([VLANs](/networking/11-vlans/)), client isolation in the Wi-Fi, or a filter of the cloud |
| `PERMANENT` | Written by hand. It is never checked |

| Task | Linux | Windows, macOS | Cisco |
| --- | --- | --- | --- |
| Show the table | `ip neigh` | `arp -a` | `show ip arp` |
| Delete it | `sudo ip neigh flush all` | Windows: `arp -d *` (as administrator). macOS: `sudo arp -a -d` | `clear arp-cache` |
| Fixed entry | `sudo ip neigh replace IP lladdr MAC dev eth0 nud permanent` | `arp -s IP MAC` | `arp IP MAC arpa` |

**Only one entry on a Cisco device:** `clear ip arp 10.1.1.50` renews this one. `clear arp-cache` renews all.

**How to read `show ip arp`** (typical form of Cisco, example values, not run by us):

```console
Protocol  Address          Age (min)  Hardware Addr   Type   Interface
Internet  10.1.10.1               -   0011.2233.4401  ARPA   Vlan10
Internet  10.1.10.20              7   0011.2233.4455  ARPA   Vlan10
Internet  10.1.10.99              0   Incomplete      ARPA
```

`Age` with a **minus**: an address of the router **itself**, it never gets old. A **number**: minutes since it was learned. **`Incomplete`**: the router asked, and nobody answered. `ARPA` = normal Ethernet.

**Thousands of `Incomplete` entries** mean that somebody scans a large network behind this router. For each address, it must ask by ARP, and nobody answers. This costs memory and processor time (process `ARP Input`).

**Why is the first ping often lost?** On a Cisco device, the first ping to a new neighbour typically looks like this (typical form, not run by us):

```text
R1# ping 10.0.10.7
.!!!!
Success rate is 80 percent (4/5)
```

`.` = no answer, `!` = answer. The router had no ARP entry yet. It threw the first packet away while it asked for the MAC address. This is **normal**. Ping again, and you see `!!!!!`. The same happens if a layer 3 switch must first ask for a device in another VLAN.

**The receiver of the question learns, too.** In the question stand the IP and MAC address of the asker. The asked device usually writes them down. So it can answer without asking back.

**Strange fixed entries on Windows:** `arp -a` also shows `ff-ff-ff-ff-ff-ff` (broadcast) and addresses that begin with `01-00-5e` (multicast) as `static`. Windows writes them itself. They are no attack.

`nud` is the state that the entry gets ("neighbour unreachability detection").

The times are different everywhere. Linux checks after about 30 seconds. A Cisco router keeps an entry for **four hours**. So when you exchange a device but keep its IP address, a router may send packets to the old MAC address for hours. For this case there is the next section.

**Two memories, two times:** the ARP table of the router keeps an entry for four hours, but the MAC table of the switch only 300 seconds. So a router can still know the MAC address when the switch has already forgotten the port. The switch then sends the frame to all ports, and the traffic goes on.

### Gratuitous ARP

A host can also announce itself without being asked: "10.6.0.2 is at 02:00:00:00:00:03, everybody take note!" This is a **gratuitous ARP** (GARP). All others correct their table at once. It is used:

- when a second firewall or server takes over the address of a failed one ([Gateway redundancy](/networking/16-gateway-redundancy/))
- when a virtual machine moves to another physical server, so that the **switches** learn the new port
- to find a duplicate address: "Does anybody already have my address?"

`arping -U -c 3 -I eth0 10.6.0.2` sends three of them by hand.

**Proxy ARP:** a router can answer for others: "10.6.0.50? Give it to me." This helps hosts with a wrong mask, and also hides the mistake. Many administrators switch it off.

**On Cisco, proxy ARP is on** if you do nothing. Switch it off on the interface with `no ip proxy-arp`. `show ip interface` shows the state in the line `Proxy ARP is enabled`.

**A question that gets no answer:** a router ignores an ARP question if the sender's address does not belong to the subnet of this port. So a PC with a wrong address, or in the wrong VLAN, asks for the gateway again and again and hears nothing.

### Two devices with one address

```scene
title Two devices claim the same address. One of them wins
a laptop 0,0.7 "Laptop"
s switch 45,0.7 "Switch"
b printer 100,0 "Printer" "192.168.1.20"
c camera 100,1.4 "New camera" "192.168.1.20" red
a -- s
s -- b
s -- c
step "Who has .20?" | a>s "Who has .20?" orange ; s>b orange ; s>c orange | hi a
step Both answer. The laptop believes one of them. | b>s green ; c>s red ; s>a "me!" | hi b,c
step Sometimes it prints. Sometimes the job goes to a camera, which cannot print. | a>s>c "print this" red | hi c
```

ARP believes everybody. There is no password. If two devices have the same IP address, both answer, and one of them wins. Which one? That can change with every question. `arping` asks with ARP and shows every answer. We gave a second device the address 10.6.0.2:

```console
$ on pc1 arping -c 2 -I eth0 10.6.0.2
ARPING 10.6.0.2
42 bytes from 02:00:00:00:00:05 (10.6.0.2): index=0 time=1.257 msec
42 bytes from 02:00:00:00:00:03 (10.6.0.2): index=1 time=3.600 msec
42 bytes from 02:00:00:00:00:05 (10.6.0.2): index=2 time=91.728 usec
42 bytes from 02:00:00:00:00:03 (10.6.0.2): index=3 time=1.865 msec
```

`-c 2` sends two questions, and `-I eth0` chooses the card. Two questions, **four** answers, two different MAC addresses. Each line has the size, the MAC address of the sender, the number of the answer and the time. (`usec` are microseconds.)

**A Cisco device reports it by itself** if somebody else uses its address: `%IP-4-DUPADDR: Duplicate address 10.0.10.1 on Vlan10, sourced by 0200.0000.0005`. The MAC address at the end belongs to the other device. Look for it in the MAC table, and you have the port.

There are two explanations:

- **Innocent:** somebody typed the same address twice, or a copied virtual machine kept its settings.
- **Evil:** somebody answers for others on purpose, to read their traffic. This is **ARP spoofing**, see [Attacks on the local network](/networking/31-local-attacks/).

**Where is this device?** You have the MAC address, and the switch knows the port. On Cisco: `show mac address-table address 0200.0000.0005`. If the port leads to another switch, continue there. In the end you stand in front of one socket.

```text
Switch# show mac address-table
          Mac Address Table
-------------------------------------------
Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
   1    0200.0000.0001    DYNAMIC     Gi1/0/1
   1    0200.0000.0003    DYNAMIC     Gi1/0/2
```

`Vlan` is the network, `Type` says whether it was learned (`DYNAMIC`) or written by hand (`STATIC`), and `Ports` is the socket. Many MAC addresses behind one port mean: there is another switch or an access point.

**`STATIC` with the port `CPU`** was not written by hand. Frames to this address go to the switch **itself**. Most are group addresses of its protocols, for example `0100.0ccc.cccc` (CDP) and `0180.c200.0000` (spanning tree). It can also be its own address, for example of a VLAN interface.

`Gi1/0/1` is a port: `Gi` is short for GigabitEthernet, then **switch in the stack / module / port** (a stack is several switches that are joined and work as one; a single switch is number 1). On routers there are often only two numbers: module / port.

**The name of a Cisco port tells its highest speed:**

| Name | Short | Speed |
| --- | --- | --- |
| `FastEthernet` | `Fa` | 100 Mbit/s |
| `GigabitEthernet` | `Gi` | 1 Gbit/s |
| `TenGigabitEthernet` | `Te` | 10 Gbit/s |

The real speed can be lower, if the other side cannot do more.

More commands (Cisco, not run by us):

| Command | Effect |
| --- | --- |
| `mac address-table static 0200.0000.0009 vlan 20 interface gi1/0/7` | Write an entry by hand. Good for silent devices that never send first |
| `clear mac address-table dynamic interface gi1/0/7` | Forget what was learned at this port |
| `show mac address-table count` | How many entries, how much room is left |

### The table of a Linux switch

A Linux bridge is a switch in software. Its table:

```console
$ on sw1 bridge fdb show br br0 dynamic
02:00:00:00:00:01 dev port1 master br0
02:00:00:00:00:03 dev port2 master br0
```

`br br0` chooses the bridge, and `dynamic` hides fixed entries. Each line has the MAC address, the port, and the switch to which the port belongs. `ip -d link show br0` shows `ageing_time 30000`: this is in hundredths of a second, so 300 seconds.

## Worked example

**Problem:** "The new camera 10.6.0.50 is not reachable from my PC (10.6.0.1/24)."

1. `ping -c 1 10.6.0.50`: no answer. Same network, so the router is not involved.
2. `ip neigh show 10.6.0.50` says `FAILED`. So it is not a firewall on the camera: even a host that blocks ping answers ARP. Nobody at all has this address here.
3. Is the camera alive? Its sticker shows the MAC address `00:11:22:aa:bb:cc`. On the switch, `show mac address-table address 0011.22aa.bbcc` finds it on port Gi1/0/14 in **VLAN 30**. The PC is in VLAN 10. (A **VLAN** divides one switch into several separate networks. Devices in different VLANs do not hear each other's broadcasts. [VLANs](/networking/11-vlans/).)
4. So the camera is on, has a cable, and is in another network. The port has the wrong VLAN, or the camera has the wrong address.

ARP gave the most valuable information with one word: `FAILED` means "look at layer 2". If it had been `REACHABLE`, the camera would be there, and the search would go on above.

## Demo lab

Three computers on one switch. Install `arping` if you have not yet: `sudo apt install arping`. In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

1. `sudo ./06-ethernet-and-arp/setup.sh`
2. **Empty tables.** `on pc1 ip neigh` and `on sw1 bridge fdb show br br0 dynamic` show nothing. (If you see entries, somebody has already talked.)
3. **Listen on `pc3`.** In a second terminal: `on pc3 tcpdump -enn -i eth0`
4. `on pc1 ping -c 1 10.6.0.2`. In the second terminal you see only the ARP broadcast, and not the ping.
5. Look at both tables again. `pc1` knows `10.6.0.2 ... REACHABLE`, and the switch knows two ports. Wait a minute and look at `on pc1 ip neigh` again: `STALE`.
6. **Nobody at home:** `on pc1 ping -c 1 -W 1 10.6.0.77` (`-W 1` waits one second), then `on pc1 ip neigh`: first `INCOMPLETE`, some seconds later `FAILED`.
7. **Ask with ARP:** `on pc1 arping -c 2 -I eth0 10.6.0.2`. Two questions, two answers.
8. **Make a ghost:** `on pc3 ip addr add 10.6.0.2/24 dev eth0`, and repeat step 7. Now two different MAC addresses answer. `on pc1 ip neigh flush all`, then `on pc1 curl -sS -m 3 http://10.6.0.2/` some times. Depending on who answers first, you see `hello from pc2` or `Could not connect to server`.
9. `sudo ./06-ethernet-and-arp/teardown.sh`

## Exercises

**Recall**

1. From which field does a switch learn?
2. What does a switch do with a frame for an unknown destination?
3. How long are the smallest and the largest normal frame?

**Apply**

4. A switch with 24 ports, 20 PCs and one router (with two ports in use): how many collision domains and how many broadcast domains are there?
5. Write `0a:1b:2c:3d:4e:5f` in the form of Cisco and of Windows. Was it given by a factory?
6. A PC (192.168.1.10/24) opens a page on 203.0.113.5. For which address does it ask ARP? Which MAC and IP destination does the first web packet have?

**Troubleshoot**

7. `ip neigh` shows the gateway as `FAILED`. The internet does not work. Is the provider guilty?
8. You replaced a firewall. The new one has the same IP address. Hosts work, but one Cisco router still loses packets for hours. Why, and what helps at once?
9. `arping` for one address shows two MAC addresses. Name an innocent and an evil cause, and your next step.

**Design**

10. Why do you not put 5000 devices into one network, although a /19 would have room?
11. You want to know which device is behind which socket in the whole company. Which data do you collect?
12. Is a list of allowed MAC addresses a good protection for a Wi-Fi?

<details>
<summary>Solutions</summary>

1. From the source MAC address.
2. It floods it: to all ports except the one where it came in.
3. 64 and 1518 bytes (1522 with a VLAN tag).
4. The used ports of the switch: 20 PCs and 1 router are 21, plus the second port of the router is 22 collision domains. Broadcast domains: 2, one for each port of the router.
5. `0a1b.2c3d.4e5f`, `0A-1B-2C-3D-4E-5F`. The second digit is `a`, so it is locally administered: chosen by software.
6. For its gateway, for example 192.168.1.1. Destination MAC: the gateway. Destination IP: 203.0.113.5.
7. No. The gateway is in your own network, and it does not even answer ARP. Look at the router, the switch, the VLAN and the cable.
8. It keeps the old MAC address for up to four hours. `clear arp-cache` on the router, or a gratuitous ARP from the new firewall.
9. A typing mistake or a copied machine; or ARP spoofing. Look for the port of both MAC addresses on the switch.
10. Every broadcast (ARP, DHCP and others) reaches all 5000. One faulty device disturbs everybody, and nothing can be separated by a firewall. 200 to 500 devices per network are usual.
11. The MAC tables of the switches (MAC and port) and the ARP tables of the routers (IP and MAC). Joined together: IP, MAC, port. Tools for network management do this.
12. No. MAC addresses can be heard in the air and copied with one command, and phones change theirs. It stops nobody who wants to come in.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./06-ethernet-and-arp/break.sh`.

**What the user of pc1 reports:** "The web page on 10.6.0.2 opens only sometimes or not at all. And I can't reach pc3, which has 10.6.0.3."

There are two faults. All commands that you need are on this page.

<details>
<summary>Solution</summary>

1. `on pc1 arping -c 2 -I eth0 10.6.0.2` shows two MAC addresses, `02:00:00:00:00:03` and `02:00:00:00:00:05`. `on sw1 bridge fdb show br br0 dynamic` says that `...:05` is on `port3`, and this is `pc3`. `on pc3 ip -br addr` shows two addresses. Remove the wrong one: `on pc3 ip addr del 10.6.0.2/24 dev eth0`. Then clean the table: `on pc1 ip neigh flush all`.
2. `on pc1 ping -c 1 10.6.0.3` still fails. `on pc1 ip neigh` shows `10.6.0.3 lladdr 02:00:00:00:00:99 PERMANENT`. Somebody wrote a wrong fixed entry, and `flush all` does not delete permanent ones. The frames go to a MAC address that nobody has. `on pc1 ip neigh del 10.6.0.3 dev eth0`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A switch receives a frame for a MAC address that is not in its table. What does it do?
- It throws the frame away
+ It sends it to all ports except the incoming one
- It asks with ARP
! This is flooding. A switch never uses ARP to forward.

? Type the MAC address for broadcast, with colons.
~ ff:ff:ff:ff:ff:ff
! All 48 bits are 1.

? A PC sends to a server in another country. Whose MAC address is the destination of the frame?
- The server's
+ The default gateway's
- The DNS server's
! The IP destination is the server.

? Which device separates broadcast domains?
- Hub
- Switch without VLANs
+ Router
! Every port of a router is its own broadcast domain.

? How long does a switch normally keep an address without traffic, in seconds? Type the number.
= 300
! Five minutes.

? The ARP request is a broadcast. What is the ARP reply?
- Also a broadcast
+ A unicast to the one who asked
- A multicast
! Only the questioner needs it.

? `ip neigh` shows `STALE`. What does it mean?
- The host is dead
+ Known, but not confirmed for a while
- The address exists twice
! It is normal, and will be checked when it is used.

? What are the first three bytes of a MAC address?
+ The maker of the card
- The number of the network
- The port of the switch
! The OUI.

? A server takes over the address of a failed one and announces it without being asked. What is this called?
- Proxy ARP
+ Gratuitous ARP
- Reverse ARP
! All neighbours correct their tables at once.

? A frame arrives with a wrong checksum. What does the switch do (store-and-forward)?
- It asks the sender to repeat
- It repairs it
+ It throws it away silently
! Ethernet does not repeat. TCP will notice the loss.
```

## Common mistakes

- **"The switch looks at the IP address."** A normal switch looks only at MAC addresses.
- **Looking for a far host in the ARP table.** You find only the gateway.
- **Thinking that `STALE` is an error.**
- **Forgetting old ARP tables** after the exchange of a device.
- **Fixed ARP entries as a "quick repair".** Two years later, nobody remembers them.

## In production

- **Virtual machines and containers** have MAC addresses from software. If two machines are copied with the same one, the entry in the switch jumps between two ports (**MAC flapping**), and both lose packets.
- **Cloud networks** look like Ethernet but are not. There are no broadcasts, and ARP questions are answered by the platform. So tools that depend on broadcasts and gratuitous ARP do not work there.
- **Large clusters:** the Linux ARP table is limited: `net.ipv4.neigh.default.gc_thresh3` is 1024 by default. If it is full, you see `neighbour: arp_cache: neighbor table overflow!` in the kernel log, and new connections fail.

## Oral questions

1. *How does a switch learn?* Strong answer: source MAC, port, age; flood unknown, forward known, filter same port. ([How a switch works](#how-a-switch-works))
2. *Tell me every step of the first ping between two hosts on one switch.* Strong answer: mask decision, ARP broadcast, reply, table, ping, what the switch learned. ([ARP](#arp-from-the-ip-address-to-the-mac-address))
3. *What is different when the host is far away?* Strong answer: ARP for the gateway, frame to the gateway, packet to the server. ([Near and far](#near-and-far-whose-mac-address))
4. *How do you find a duplicate IP address and the guilty socket?* Strong answer: `arping` with two answers, MAC table of the switch, port by port. ([Two devices](#two-devices-with-one-address))
5. *Collision domain or broadcast domain?* Strong answer: port of a switch, port of a router, why a hub is bad. ([Domains](#collision-domain-and-broadcast-domain))

## Cheat sheet

| Task | Command |
| --- | --- |
| ARP table | `ip neigh`, `arp -a`, `show ip arp` |
| Empty it | `sudo ip neigh flush all` |
| Ask with ARP | `sudo arping -c 3 -I eth0 IP` |
| Announce an address | `sudo arping -U -c 3 -I eth0 IP` |
| MAC table | `bridge fdb show`, `show mac address-table` |
| See MAC addresses in packets | `sudo tcpdump -enn -i eth0 arp` |

Facts: frame 64 to 1518 bytes, payload 46 to 1500, header 14, FCS 4. Switch: learn from the source, decide by the destination, forget after 300 s.

## Primary sources

- [RFC 826: ARP](https://www.rfc-editor.org/rfc/rfc826), [RFC 5227: address conflict detection](https://www.rfc-editor.org/rfc/rfc5227)
- IEEE 802.3 (frames) and IEEE 802.1D / 802.1Q (bridges and switches)
- [IEEE: list of makers (OUI)](https://standards-oui.ieee.org/)
- [`ip-neighbour(8)`](https://man7.org/linux/man-pages/man8/ip-neighbour.8.html), [`bridge(8)`](https://man7.org/linux/man-pages/man8/bridge.8.html), [`arp(7)`](https://man7.org/linux/man-pages/man7/arp.7.html)

```next
You know how a switch learns, and how a device finds the MAC address that belongs to an IP address.
You believed all of this because I drew it. But the shout really runs through your cable, at this moment. There is a tool that makes it visible, word by word. After it, no network can hide anything from you.
/networking/07-packet-capture/ | Reading packets
```
