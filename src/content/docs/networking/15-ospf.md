---
title: OSPF
description: Routers that find the ways themselves, link state and shortest path, costs, neighbours, designated router, areas, faults, and RIP and EIGRP in short.
sidebar:
  label: OSPF
  order: 15
---

*Tested on Ubuntu 26.04.1 LTS with FRRouting 10.5.1. The parts "On Cisco devices" and the part about EIGRP come from documentation. We did not run them.*

```story
The Blue Cup has eight branches now. At night, an excavator cuts the line between two of them.
In the past, your phone would ring at three o'clock. This time, you read about it at breakfast in the log: "03:12:07 neighbour lost. 03:12:08 new way found." The routers repaired it themselves, in one second.
```

```guess
? How can a router know a detour that nobody typed in?
- It tries all cables by chance
+ All routers have the same map of the network and calculate the best way themselves
- It asks the provider
! They draw the map together. Each one tells the others only what it knows for sure: its own roads.
```

## The basics first

### From signs to a map

On the page before, **you** put up the signs. That is fine for three branches. With twenty, it is hopeless. So let the routers talk to each other. This is called **dynamic routing**, and the language they use is a **routing protocol**. The one that you will meet most inside companies is **OSPF**.

The idea is simple, and children could play it:

```scene
title Four routers draw a map together
a router 5,0.9 "A"
b router 50,0 "B"
c router 50,1.8 "C"
d router 95,0.9 "D"
a -- b "10"
b -- d "10"
a -- c "5"
c -- d "50"
step **1. Say hello.** Every ten seconds, each router says hello on its lines. So it knows its neighbours. | a>b "hello" green ; b>d "hello" green ; a>c "hello" green ; c>d "hello" green | hi a,b,c,d
step **2. Write a card.** A writes only what it knows for sure: "I am A. My roads: B costs 10, C costs 5." | | hi a
step **3. Give the card to everybody.** Each neighbour passes it on, until all have it. All others do the same with their cards. | a>b "card of A" ; a>c "card of A" ; b>d "card of A" ; c>d | hi b,c,d
step **4. Put the cards together.** Now everybody has the same cards, and so the **same map**. | | hi a,b,c,d
step **5. Find the best way.** A to D: over B it costs 10 + 10 = 20. Over C it costs 5 + 50 = 55. So A takes the way over B. | a>b>d "20" green | hi a,d
```

### What does a road cost?

The numbers on the lines are called **cost**. A small cost is good. Normally, a fast line gets a small cost and a slow line a large one. The routers add up the costs and take the way with the **smallest sum**. Not the shortest way on the map, and not the one with the fewest routers.

```guess
? One way goes over 1 router and costs 100. Another one goes over 3 routers and costs 30. Which one does OSPF take?
- The way over 1 router
+ The way over 3 routers
! Three motorways can be faster than one field path. Only the sum of the costs counts.
```

### When a line breaks

```scene
title The line between B and D breaks
a router 5,0.9 "A"
b router 50,0 "B"
c router 50,1.8 "C"
d router 95,0.9 "D"
a -- b
b -x d
a -- c
c -- d
step B notices it first. It writes a **new card**: "I am B. My roads: only A." | | hi b
step The new card runs to everybody. | b>a "new card of B" orange ; a>c orange ; c>d orange | hi a,c,d
step All routers change the map and calculate again. The way over B is gone. So now over C, although it costs more. | a>c>d "55" green | hi a,d
```

Nobody was woken up. **This is the whole purpose of OSPF.**

### Three words for the start

```cards
person | Neighbour | A router that I hear on the same line. If the light of the cable goes out, I know at once that it is gone. If the light stays on, but it is silent for 40 seconds, it is dead for me, too.
list | LSA | One of the cards. The letters mean link state advertisement: "a message about the state of my lines".
book | LSDB | The pile with all cards: the link state database. In all routers of an **area** (a group that shares one map; small networks have only one, number 0), it is the same.
```

If two routers do not become neighbours, one of a few simple things is usually different: the mask, the area number, the timers or the password. You will find the complete list below.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Gateway redundancy](/networking/16-gateway-redundancy/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

On the page before, a cable was cut, and the static routes on the other side did not notice it. With 40 routers and 60 cables, no human can keep static routes right.

So routers talk to each other. "I am here, I have these networks, my cable to you is alive." If something breaks, they calculate new ways within seconds, and nobody gets up at night. The most common language for this inside a company is **OSPF** (Open Shortest Path First).

The time from the change until all routers know it and agree again is called **convergence**. In this time, packets can get lost or run in circles, and users see a short break. Good protocols and good settings make it short.

## Objectives

After this page you can:

- compare distance vector and link state protocols
- explain what routers exchange, and how they find the shortest way
- calculate costs, and steer traffic with them
- configure OSPF, and read neighbours, database and routes
- name all reasons why two routers do not become neighbours
- explain designated routers and areas
- say in a few sentences what RIP, EIGRP and IS-IS do

## Prerequisites

- [Routing](/networking/14-routing/)
- [Switches and routers](/networking/10-network-devices/)

## Mental model

Two ways to find the way in a country without maps:

**Asking neighbours (distance vector, RIP).** "Rome? My neighbour says 3 villages." You believe it, add 1, and tell others "4". Nobody knows the whole country. Rumours can go in circles.

**Everybody draws a map (link state, OSPF).** Each village writes on a card: "I am Bern. My roads: Basel 10, Zurich 20." The cards are copied to **everybody**. So everybody has the same pile of cards, puts them together into the **same map**, and calculates the shortest way alone.

```mermaid
flowchart LR
  h["1. Hello<br/>find neighbours"] --> l["2. Write a card<br/>(LSA) about own links"] --> f["3. Give the card to all<br/>(flooding)"] --> d["4. All have the same pile<br/>(LSDB)"] --> s["5. Calculate the shortest ways<br/>(SPF, Dijkstra)"] --> r["6. Routes"]
```

## In depth

### The words

| Word | Meaning |
| --- | --- |
| **Router ID** | The name of the router, written like an IP address: 1.1.1.1. Must be unique |
| **Neighbour** | A router on the same cable whose Hello fits |
| **Adjacency** | Neighbours who have exchanged their piles completely |
| **LSA** (link state advertisement) | One card |
| **LSDB** (link state database) | The pile. In one area, **identical** on all routers |
| **SPF** | The calculation (algorithm of Dijkstra) |
| **Cost** | The price of an outgoing port. The sum on the way decides |
| **Area** | A part of the network with its own pile |

OSPF runs directly on IP, protocol number **89**, without TCP or UDP. It uses the multicast addresses **224.0.0.5** (all OSPF routers) and **224.0.0.6** (designated routers).

How the **router ID** is chosen: the one that you configured; otherwise the highest address of a loopback; otherwise the highest address of a port that is up. **Always configure it.** Cisco changes it only after `clear ip ospf process`.

Do this in a maintenance window: the command drops **all** OSPF neighbours and routes for a short time. A restart of the router also takes the new ID.

### The configuration

This is r1 in the lab:

```text
interface to-r2
 ip address 10.0.12.1/30
 ip ospf area 0
 ip ospf cost 10
 ip ospf network point-to-point
exit
interface to-r3
 ip address 10.0.13.1/30
 ip ospf area 0
 ip ospf cost 100
 ip ospf network point-to-point
exit
interface lan
 ip address 10.1.0.1/24
 ip ospf area 0
 ip ospf passive
exit
router ospf
 ospf router-id 1.1.1.1
exit
```

- `ip ospf area 0`: take part on this port, in area 0.
- `ip ospf cost`: the price. to-r3 is ten times as expensive.
- `ip ospf network point-to-point`: only two routers on this cable, so no election is needed.
- **`ip ospf passive`**: tell others about this network, but **send no Hello here**. On ports with PCs, there are no routers. Somebody could otherwise connect a computer with OSPF and give wrong ways to the whole company. Always set it on user networks.

### Neighbours

Each router sends a **Hello** every 10 seconds. Without one for 40 seconds (**dead timer**), the neighbour is dead. Recorded with `tcpdump -v`:

```console
10.0.12.2 > 224.0.0.5: OSPFv2, Hello, length 48
	Router-ID 2.2.2.2, Backbone Area, Authentication Type: none (0)
	Options [External]
	  Hello Timer 10s, Dead Timer 40s, Mask 255.255.255.252, Priority 1
	  Designated Router 10.0.12.2, Backup Designated Router 10.0.12.1
	  Neighbor List:
	    1.1.1.1
```

(`Designated Router` and `Backup` are filled because this Hello was recorded with the network type *broadcast*. In the lab as it is set up now, with `point-to-point`, both are 0.0.0.0.)

"I am 2.2.2.2 in area 0 (backbone). No password. I accept external routes (`External`). My timers are 10 and 40, my mask is /30, my priority in the election is 1. DR and BDR are these two. I have heard of 1.1.1.1." When r1 finds its **own** name in this list, it knows: "He hears me, I hear him."

**These must be equal, or no neighbour appears:**

| Must fit | Typical fault |
| --- | --- |
| Same subnet and mask | /24 against /25 |
| Hello and dead timer | Changed on one side only |
| Area number | Area 0 against area 1 |
| Authentication | Password only on one side |
| Area type (stub flag) | One side stub, other side normal |
| **Router ID must be different** | Configuration copied |
| MTU | Neighbours appear, but **hang** in ExStart or Exchange. Each router writes the MTU of its port into its list, and refuses a list with a larger MTU than its own |
| Network type | They may become Full, but the routes are missing |

**One exception for the mask:** on a line of the type **point-to-point**, OSPF does not compare it. Then /24 and /25 become Full, and you do not notice the mistake. Correct it anyway.

**Why no routes, although they are Full?** With the types point-to-point and broadcast, the timers are the same (10 and 40 seconds), so both become neighbours. But one draws the cable on its map as "a direct line to you", and the other as "a network with a designated router". The two drawings do not fit together, so the calculation cannot use this cable.

**Two notes.** Without an own setting, the **dead timer is four times the Hello timer**. So if you change only the Hello, the dead timer changes too. And for the MTU there is `ip ospf mtu-ignore` at the port: the neighbours become Full, but the real fault stays, and large packets are lost. The good repair is the same MTU on both sides.

And of course: the port is up, not passive, and no firewall blocks protocol 89.

The states on the way:

| State | Meaning | If it stays here |
| --- | --- | --- |
| Down | Nothing heard | Look at the table above |
| **Init** | I hear him, but he does not list me | He does not hear me. One direction is blocked |
| **2-Way** | We hear each other | **Normal** between two routers that are neither DR nor BDR (**DROther**) |
| ExStart, Exchange | We agree who begins, and compare the lists of cards | MTU different |
| Loading | I fetch missing cards | |
| **Full** | Same pile | Good |

**The five kinds of OSPF packets.** Think of two people who compare their collections of cards:

| Type | Name | In plain words |
| --- | --- | --- |
| 1 | **Hello** | "I am here." Finds neighbours and keeps them |
| 2 | **DBD** (database description) | "This is the **list** of my cards" |
| 3 | **LSR** (link state request) | "Please send me these three, I do not have them" |
| 4 | **LSU** (link state update) | "Here they are." Carries the cards (LSAs) themselves |
| 5 | **LSAck** (acknowledgment) | "Received, thank you" |

Now the states read like a story: *ExStart* and *Exchange* use type 2, *Loading* uses types 3 and 4, and type 5 confirms.

```console
$ sudo ./cli r1 -c "show ip ospf neighbor"

Neighbor ID     Pri State           Up Time         Dead Time Address         Interface                        RXmtL RqstL DBsmL
2.2.2.2           1 Full/-          6.146s            33.854s 10.0.12.2       to-r2:10.0.12.1                      0     0     0
3.3.3.3           1 Full/-          6.817s            33.140s 10.0.13.2       to-r3:10.0.13.1                      1     0     0
```

| Column | Meaning |
| --- | --- |
| Neighbor ID | Its router ID |
| Pri | Its priority in the election |
| State | State / role. `-`: no election on this kind of network. Otherwise `DR`, `Backup`, `DROther` |
| Up Time | How long it has been a neighbour. Always small: it is flapping |
| Dead Time | Seconds until I give up. Should always be between 30 and 40 |
| Address, Interface | Its address, my port and address |
| RXmtL, RqstL, DBsmL | Cards that wait: to be sent again, asked for, still in the comparison. Should soon be 0 |

### The pile of cards

```console
$ sudo ./cli r1 -c "show ip ospf database"

       OSPF Router with ID (1.1.1.1)

                Router Link States (Area 0.0.0.0)

Link ID         ADV Router      Age  Seq#       CkSum  Link count
1.1.1.1        1.1.1.1            6 0x80000007 0xe6b1 6
2.2.2.2        2.2.2.2           32 0x80000005 0x1938 5
3.3.3.3        3.3.3.3           37 0x80000005 0x15b0 5
4.4.4.4        4.4.4.4            8 0x80000007 0xf539 6
```

One card for each router. `Link ID`: whom the card describes. `ADV Router`: who wrote it. `Age`: seconds. Each card is written again every 30 minutes, and thrown away after 60. `Seq#`: the version; a higher number is newer. `CkSum`: checksum. `Link count`: how many entries are on it. Each point-to-point cable gives **two** entries: the neighbour, and the network of the cable. So r1 has 2 × 2 + loopback + lan = **6**, and r2 has 2 × 2 + loopback = **5**.

The card of r2 in full (shortened to the first connections):

```console
$ sudo ./cli r1 -c "show ip ospf database router 2.2.2.2"
  LS Type: router-LSA
  Link State ID: 2.2.2.2 
  Advertising Router: 2.2.2.2
   Number of Links: 5

    Link connected to: Stub Network
     (Link ID) Net: 2.2.2.2
     (Link Data) Network Mask: 255.255.255.255
      Number of TOS metrics: 0
       TOS 0 Metric: 0

    Link connected to: another Router (point-to-point)
     (Link ID) Neighboring Router ID: 1.1.1.1
     (Link Data) Router Interface address: 10.0.12.2
      Number of TOS metrics: 0
       TOS 0 Metric: 10
```

A **stub network** is one without another router: here the loopback. `another Router`: a road to 1.1.1.1, from my address 10.0.12.2, with cost 10. (`TOS` is an old idea with several prices. Always 0.)

### Cost, and the way

Without a configuration, the cost comes from the speed: **reference ÷ bandwidth**. The old reference is 100 Mbit/s:

| Speed | Cost with reference 100 Mbit/s | With 100 Gbit/s |
| --- | --- | --- |
| 10 Mbit/s | 10 | 10 000 |
| 100 Mbit/s | 1 | 1000 |
| 1 Gbit/s | **1** (smaller than 1 is not possible) | 100 |
| 10 Gbit/s | **1** | 10 |
| 100 Gbit/s | **1** | 1 |

So with the old value, everything from 100 Mbit/s up is equal. Set `auto-cost reference-bandwidth 100000` (in Mbit/s) on **all** routers.

**A tunnel looks terribly slow to OSPF.** On Cisco, a GRE tunnel has the value `bandwidth 100` (kbit/s), if nobody changes it. So its cost is 1000 with the old reference, and with 100 Gbit/s even the maximum, 65535. If the tunnel should be used, set `ip ospf cost` at **both** ends.

**Only outgoing ports count.** From pc to server in our lab: r1 to r2 (10) + r2 to r4 (10) + r4 to its lan (10) = **30**. Over r3: 100 + 100 + 10 = 210. Why does the lan cost 10, although nobody set it? The cost is reference ÷ speed. FRR uses a reference of 100 Gbit/s, and virtual cables count as 10 Gbit/s. A Cisco router with its old reference (100 Mbit/s) would say 1.

```console
$ sudo ./cli r1 -c "show ip route ospf"
O>* 10.0.24.0/30 [110/20] via 10.0.12.2, to-r2, weight 1, 00:01:00
O>* 10.2.0.0/24 [110/30] via 10.0.12.2, to-r2, weight 1, 00:00:55
O   10.1.0.0/24 [110/10] is directly connected, lan, weight 1, 00:01:15
```

`[110/30]`: distance 110, cost 30. The last line has no `>`: OSPF knows this network too, but the connected route (distance 0) wins.

**If the cable breaks:** in our test, a ping with 10 packets per second ran while we pulled the cable between r1 and r2. **One packet was lost.** Both sides saw at once that the port was down, sent new cards, and everybody calculated again. Compare this with the static routes on the page before.

If the cable breaks **behind a switch**, the port stays up. Then only the dead timer helps: 40 seconds. Faster: **BFD**, a tiny "are you alive?" several times per second, which tells OSPF.

Why not simply very short Hellos? They cost work for the main processor, for each neighbour and each protocol. BFD is tiny, often runs in the hardware, and **one** BFD session serves OSPF, BGP and static routes together. On Cisco: at the port `bfd interval 300 min_rx 300 multiplier 3` (after 3 × 300 = 900 ms without a sign: dead), and under `router ospf 1` the line `bfd all-interfaces`. Too fast is bad, too: 3 × 50 ms is shorter than a short overload, and gives false alarms.

**BFD gives false alarms?** Often the small packets only wait too long in a jam. Besides a longer time, you can give them priority with [QoS](/networking/39-qos-and-multicast/), let the hardware send them, or tell the router to wait before it trusts a flapping neighbour again (*dampening*).

### The designated router

Ten routers on **one** switch would be 45 pairs that all exchange everything. So they elect a speaker, the **DR** (designated router), and a deputy, the **BDR**. All others (**DROther**) become Full only with these two. Between each other, they stay in 2-Way. The number of pairs falls from 45 to 17.

- The highest **priority** wins (0 to 255, normal 1, **0 = never**). If equal, the highest router ID.
- **The election is not repeated.** If a better router comes later, the old DR stays until it dies. So the result often depends on who was switched on first.
- The DR writes a card for the network itself (**network LSA**).

**After a change of the firewall:** if a firewall pair takes over, OSPF may have to find its neighbours again. On a broadcast network, the election of the DR alone takes up to 40 seconds. If only two devices share the cable, set both to **point-to-point**: then there is no election.

If we set the line between r1 and r2 to `broadcast`, the neighbour is shown as `Full/DR`, and `show ip ospf interface to-r2` says:

```console
  Router ID 1.1.1.1, Network Type BROADCAST, Cost: 10
  Transmit Delay is 1 sec, State Backup, Priority 1
  Designated Router (ID) 2.2.2.2 Interface Address 10.0.12.2/30
  Backup Designated Router (ID) 1.1.1.1, Interface Address 10.0.12.1
```

| Network type | DR? | Hello / dead | Normal on |
| --- | --- | --- | --- |
| **Broadcast** | Yes | 10 / 40 | Ethernet |
| **Point-to-point** | No | 10 / 40 | Serial lines, tunnels. On Ethernet with two routers, set it yourself |
| Non-broadcast (NBMA) | Yes, neighbours by hand | 30 / 120 | Old Frame Relay |
| Point-to-multipoint | No | 30 / 120 | Special radio and VPN networks |

### Areas

```scene
title Large networks are divided, so that nobody has to keep all cards
z office 50,0 "Area 0" "the centre" orange
a cafe 5,1.2 "Area 1" "city A"
b cafe 50,1.2 "Area 2" "city B"
c cafe 95,1.2 "Area 3" "city C"
a -- z
b -- z
c -- z
```

With 500 routers, the pile is big, and each broken cable makes all of them calculate. So the network is divided into **areas**. Inside an area, everybody knows everything. From outside, one sees only summaries.

- **Area 0** is the **backbone**. All other areas must touch it. If this is impossible for a while (two companies join), a **virtual link** connects a far area through another area: `area 10 virtual-link ROUTER-ID` on both border routers. Only as a temporary repair.
- **ABR** (area border router): a router with ports in two areas.
- **ASBR** (autonomous system boundary router): brings routes from other sources, such as static ones or BGP (**redistribution**).

**Can a broken area 0 be repaired by itself, through area 1?** No. A border router believes summaries of other areas only if it heard them **over area 0**. What it hears inside area 1, it ignores and does not pass on. This prevents loops. So give area 0 a second cable, or build a virtual link.

**How do you redistribute on Cisco?** Below `router ospf 1`:

```text
R3(config-router)# redistribute static subnets
```

`static` = the routes that I typed by hand. `subnets` = also networks that are smaller than the old classes; old versions leave them out without this word. The other routers then show `O E2 172.31.0.0/16 [110/20]`: **E2** = from outside, and **20** is the normal cost of such a route. (Not run by us.)

**The default route is left out.** `redistribute static` does not take `0.0.0.0/0` along. For this one, there is an own command: `default-information originate`.

```mermaid
flowchart TB
  subgraph a0["Area 0 (backbone)"]
    abr1["ABR 1"] --- core["Core"] --- abr2["ABR 2"]
    core --- asbr["ASBR"]
  end
  asbr --- inet(("Internet, BGP"))
  subgraph a1["Area 1"]
    b1["Branch"]
  end
  subgraph a2["Area 2"]
    b2["Branch"]
  end
  abr1 --- b1
  abr2 --- b2
```

| LSA type | Written by | Says | Goes to | Route code |
| --- | --- | --- | --- | --- |
| 1 Router | Every router | My links | The own area | `O` |
| 2 Network | DR | Who is on this network | The own area | `O` |
| 3 Summary | ABR | "Behind me is 10.1.0.0/16" | Other areas | `O IA` |
| 4 ASBR summary | ABR | "The way to the ASBR" | Other areas | |
| 5 External | ASBR | "Behind me is something foreign" | Everywhere | `O E1`, `O E2` |
| 7 NSSA | ASBR in an NSSA | As 5, but inside a *not-so-stubby area* | NSSA area | `O N1`, `O N2` |

**E2** (normal): the cost is always only the external one. **E1**: external cost plus the way to the ASBR. A **stub area** gets no type 5, but a default route. A **totally stubby** area also gets no type 3. For branches with one way out, that is enough. If two E2 routes have the same cost, the nearer ASBR wins.

**Type 4 stays outside, too,** in all three special areas (stub, totally stubby, NSSA). Type 4 says "the way to the ASBR". Without type 5, nobody needs it.

An **NSSA** (not-so-stubby area) is a stub area that has an own way to foreign routes, for example a branch with a small RIP network. The type 5 is forbidden there, so the ASBR writes type **7**, and the ABR translates it into type 5 for the others.

**The commands,** below `router ospf 1` (typical form, not run by us):

| Kind of area | Command | Where |
| --- | --- | --- |
| Stub | `area 9 stub` | On **every** router of the area |
| Totally stubby | `area 9 stub no-summary` | Only on the ABR. The others have `area 9 stub` |
| NSSA | `area 9 nssa` | On every router of the area |

A router inside a stub area cannot bring in foreign routes. It complains with `%OSPF-4-ASBR_WITHOUT_VALID_AREA`. Then make the area an NSSA.

**Summaries** are possible only at the borders, because all routers of an area need the same map:

| Where | Command | Effect |
| --- | --- | --- |
| ABR | `area 1 range 10.8.0.0 255.255.248.0` | One route instead of eight for the other areas |
| ASBR | `summary-address 172.16.0.0 255.255.0.0` | The same for foreign routes |

**A filter in OSPF does not stop the map.** `distribute-list ... in` only keeps routes out of the router's **own table**. The card is still in the database, and the neighbours still get it. Real filtering is possible only at the border of an area (`area 1 filter-list`) or where foreign routes come in.

**Hide one single network at the border:** `area 5 range 10.5.200.0 255.255.255.0 not-advertise` on the ABR. It then writes no type 3 card for it. For more networks: `area 5 filter-list prefix NAME out`.

The router adds a route for the summary to `Null0` in its own table. So packets for missing parts do not run in a circle.

**A summary can hide a fault.** The router announces 10.8.0.0/16 as long as at least **one** part is up. Now two routers announce the same summary, and one of them loses 10.8.5.0/24. Packets for this network still come to it and end in `Null0`. The cures: a cable between the two routers that carries the exact routes, or announce the exact route, too.

Order of trust inside OSPF: own area (O) before other area (O IA) before external (E1 before E2), whatever the cost is.

### OSPF for IPv6

OSPFv2 is for IPv4. **OSPFv3** is for IPv6 (and can also carry IPv4). The ideas are the same. Differences: neighbours use **link-local** addresses, groups are `ff02::5` and `ff02::6`, and the **router ID is still written like an IPv4 address**. In a network without IPv4, you must configure it, because there is nothing to choose from. FRR and Cisco: `ipv6 ospf6 area 0` or `ipv6 ospf 1 area 0` on the port. In the routing table, the next hops are link-local addresses too, together with the port.

**One process for both** (typical form, not run by us): with `router ospfv3 1` and `ospfv3 1 ipv4 area 0` at the port, OSPFv3 also carries the IPv4 routes. Every line needs IPv6 for this, at least the link-local address, because the neighbours talk over it. The IPv4 packets of the users still travel as normal IPv4.

**Same subnet? Only in OSPFv2.** OSPFv3 neighbours talk by link-local addresses, and the global prefix is not compared. So they become Full, even if one side has `2001:db8:1::/64` and the other `2001:db8:2::/64`. You find this mistake only when you look at the addresses. In OSPFv2 on Ethernet, the same mistake prevents the neighbourship.

```console
$ sudo ./cli a -c "show ipv6 ospf6 neighbor"
Neighbor ID     Pri    DeadTime    State/IfState         Duration I/F[State]
2.2.2.2           1    00:00:38     Full/PointToPoint    00:00:11 eth0[PointToPoint]
```

The columns are the same as above, only in another order. (`Duration` is the time since it became a neighbour. `I/F` is my port.)

### Security

A computer that speaks OSPF can draw false maps. So: passive ports for users, and **authentication** between routers: `ip ospf authentication message-digest` with `ip ospf message-digest-key 1 md5 PASSWORD` (or better a **key chain**: a list of numbered keys, each with an own time, so that you can change keys without an interruption). Both sides must have the same key number and password.

**OSPFv3 has no password field.** It uses **IPsec**: `ipv6 ospf authentication ipsec spi ...`, or `encryption` instead of `authentication` to hide the content, too. Newer versions can also use a key chain (*authentication trailer*).

**Authentication is not encryption.** Everybody on the cable can still read the routes. He only cannot send false ones.

**Change the key without a break:** add key 2 on both routers, while key 1 still works. Look at `show ip ospf interface`: which key is used? Then remove key 1 on both.

```text
R1(config)# key chain OSPF-KEYS
R1(config-keychain)# key 1
R1(config-keychain-key)# key-string LongSecret
R1(config-keychain-key)# cryptographic-algorithm hmac-sha-256
R1(config-keychain-key)# exit
R1(config-keychain)# exit
R1(config)# interface g0/1
R1(config-if)# ip ospf authentication key-chain OSPF-KEYS
```

### The other protocols in short

| | RIP | EIGRP | OSPF | IS-IS | BGP |
| --- | --- | --- | --- | --- | --- |
| Kind | Distance vector | Advanced distance vector | Link state | Link state | Path vector |
| Metric | Number of routers, max. **15** (16 = unreachable) | Bandwidth and delay | Cost | Cost | Attributes, policy |
| AD | 120 | 90 (external 170) | 110 | 115 | 20 / 200 |
| Runs on | UDP 520 | IP protocol 88 | IP protocol 89 | Directly on Ethernet | TCP 179 |
| Use today | Almost none, exams | Cisco networks | Companies | Providers, big data centres | Between companies, data centres |

- **RIP** sends its whole table every 30 seconds: version 1 by broadcast, version 2 to the group 224.0.0.9. RIPv2 knows masks, RIPv1 does not. Its old problem is **count to infinity**: two routers tell each other a dead route again and again, each time one step longer. Against it: **split horizon** (do not tell a neighbour what you learned from him), **poisoned** routes with metric 16 ("infinite"), and the **hold-down timer** (180 seconds: do not believe worse news about a lost route).
  Another trap is **auto-summary**: at the border of an old class network, RIP tells only the whole class, such as 172.16.0.0/16. If parts of it lie on two sides, packets go the wrong way. So on Cisco always: `router rip`, `version 2`, `no auto-summary`, `network 172.16.0.0`, `passive-interface g0/0`.
  - **`passive-interface` in RIP only stops the sending.** The router still **believes** what comes in there. So a false router can bring in false routes. Add authentication or a filter. In EIGRP and OSPF, no neighbour appears on such a port at all.
  - **RIPng** is RIP for IPv6: also at most 15 steps, UDP **521**, group `ff02::9`.
  And the **version**: without the command `version`, Cisco sends version 1 but understands 1 and 2. With `version 2`, it sends and understands only 2. So one side can learn routes while the other learns nothing.
  - **The four clocks of RIP:** *update* 30 s (send the table), *invalid* 180 s (no news: the route is marked `possibly down`, metric 16), *hold-down* 180 s (believe no worse news in this time), *flush* 240 s (delete the route; counted from the last news).
- **EIGRP** remembers a second-best way in advance (**feasible successor**) and changes immediately. The best way is the **successor**. The condition: the neighbour's own distance must be smaller than my best distance, because then the way cannot lead back over me. The algorithm is called **DUAL**.
  - **Neighbours need** the same AS number, the same K values (weights for the metric), the same subnet and authentication. The timers may differ.
  - **The router ID must be unique here, too.** Foreign routes carry the ID of the router that brought them in. A router with the same ID thinks "this is mine" and throws them away.
  - **Hold time:** each router tells the neighbour how long to wait for it (on fast lines: hello 5 s, hold 15 s). So the values of two routers may differ. But the hello of a router must be shorter than its **own** hold time, otherwise the neighbour goes up and down.
  - `show ip eigrp topology`: `P` (**passive**) is good: the route is calm. `A` (**active**) means that the router is searching. `FD` is my best distance. In `(3072/2816)`, the first number is my distance over this neighbour, the second the neighbour's own.
  - `show ip eigrp neighbors`: `Hold` = seconds left, `Uptime` = since when, `SRTT` = usual time for an answer in ms, `RTO` = wait before a repeat, **`Q Cnt`** = packets that wait for a confirmation. `Q Cnt` must be 0. If it stays above 0 and SRTT is high, the line loses packets or works in only one direction.
  - **No feasible successor?** The route becomes active, and the router asks all neighbours (**queries**) and waits for every answer. If one never comes: **stuck in active**, and the neighbour is reset. Cure: branches as `eigrp stub`, and summaries.
  - **Summary:** on the interface, `ip summary-address eigrp 100 10.20.0.0 255.255.252.0`. It is sent only as long as at least one smaller route of this range exists.
  - **The summary has a trap.** The router puts a route to `Null0` with the AD **5** into its own table. If you announce `0.0.0.0/0` as a summary, this route beats the real default route from OSPF (110), and the router throws the internet traffic away. Safer: bring the real default route into EIGRP by redistribution, or give the summary a worse distance than the real route.
  - **Stub:** `eigrp stub` below `router eigrp 100` is for small branches. The branch tells only its own networks and never passes on routes from one neighbour to the other, so no foreign traffic goes through it. The neighbours also do not ask it (no queries).
  - `variance 2` also uses ways that cost up to twice the best one, if they are feasible successors.
- **IS-IS** thinks like OSPF: every router has the whole map and calculates the cheapest way. Its areas are called level 1 (inside) and level 2 (backbone). It does not need IP to talk, but runs directly on Ethernet, so the same instance carries IPv4 and IPv6. Large providers and data centres like it, because it is stable and simple to extend. In offices you hardly meet it.
- **IGP** (interior gateway protocol) is the general word for protocols inside a company. BGP is an **EGP**, for between.
- **Two companies become one, and both have OSPF?** Do not join the two areas 0. Let the routers at the border speak BGP with each other, with filters. So each side keeps its own map and its own faults.

**A small EIGRP configuration** (typical form, not run by us):

```text
R1(config)# router eigrp 100
R1(config-router)# network 10.5.1.0 0.0.0.255
R1(config-router)# network 10.0.0.0 0.0.0.3
R1(config-router)# passive-interface g0/0
R1(config-router)# no auto-summary
R1# show ip eigrp neighbors
```

`100` = the AS number, equal on all neighbours. `network` with a wildcard mask, as with OSPF. `passive-interface`: no neighbours on the port of the PCs. **`no auto-summary`**: old versions announce only `10.0.0.0/8` at the border of a class. If parts of it lie on two sides, a router in the middle sends half of the packets to the wrong side.

**EIGRP for IPv6** (old form, not run by us): `ipv6 router eigrp 100`, and `ipv6 eigrp 100` at each port. There is no `network` command. If the router has no IPv4 address, type an `eigrp router-id`. And on many versions, the process needs `no shutdown`.

In FRR, RIP looks like this. `R(n)` is a normal RIP route, `Metric 2` means two steps, and `Time` is how long it stays valid without news:

```console
     Network            Next Hop         Metric From            Tag Time
C(i) 10.0.0.0/30        0.0.0.0               1 self              0
C(i) 10.1.0.0/24        0.0.0.0               1 self              0
R(n) 10.2.0.0/24        10.0.0.2              2 10.0.0.2          0 02:48
```

`C(i)`: my own network. `From`: who told me, `self` = nobody, it is mine. `Tag`: a mark that filters can use.

### On Cisco devices

There are two ways to switch on ports. Both appear in exams.

```text
R1(config)# router ospf 1
R1(config-router)# router-id 1.1.1.1
R1(config-router)# network 10.1.0.0 0.0.0.255 area 0
R1(config-router)# network 10.0.12.0 0.0.0.3 area 0
R1(config-router)# passive-interface default
R1(config-router)# no passive-interface g0/1
R1(config-router)# auto-cost reference-bandwidth 100000
R1(config-router)# default-information originate
R1(config-router)# exit
R1(config)# interface g0/1
R1(config-if)# ip ospf network point-to-point
R1(config-if)# ip ospf cost 10
R1(config-if)# ip ospf priority 100
R1(config-if)# ip ospf hello-interval 5
```

| Command | Meaning |
| --- | --- |
| `router ospf 1` | 1 is the **process number**. It counts only on this router and need not be equal |
| `network 10.1.0.0 0.0.0.255 area 0` | Switches on OSPF on **all ports whose address fits**. The second part is a [wildcard mask](/networking/04-subnetting/). It does not say which networks are announced: the mask of the port does |
| `ip ospf 1 area 0` on the port | The modern way |
| `passive-interface default` | All ports silent, then open single ones |
| `default-information originate` | Give your default route to all others. Without `always`, it disappears together with your own one. With `always`, you give it even if you have none. **Two exits:** `metric 10` at the main one, `metric 100` at the replacement: the smaller number wins. The others see `O*E2 0.0.0.0/0 [110/1]`: the star means "candidate for the default route" |

**Both ways on one port?** If `ip ospf 1 area X` stands on the interface **and** a `network` line fits too, the command on the interface wins.

**A loopback of 10.9.9.1/24 arrives at the neighbours as `/32`.** This is normal: OSPF announces a loopback as one single address. If you want the real mask, type `ip ospf network point-to-point` at the loopback.

```text
R1# show ip ospf neighbor
Neighbor ID     Pri   State           Dead Time   Address         Interface
2.2.2.2           0   FULL/  -        00:00:17    10.0.12.2       GigabitEthernet0/1

R1# show ip ospf interface brief
Interface    PID   Area            IP Address/Mask    Cost  State Nbrs F/C
Gi0/1        1     0               10.0.12.1/30       10    P2P   1/1
Gi0/0        1     0               10.1.0.1/24        100   DR    0/0
```

`Nbrs F/C`: Full neighbours / all neighbours. Also: `show ip protocols` (router ID, networks, passive ports), `show ip ospf`, `show ip ospf database`, `show ip route ospf`, `clear ip ospf process`. With `point-to-point` there is no election, so the state is `FULL/  -` and `P2P`. On a normal Ethernet, you would read `FULL/DR`, `FULL/BDR` or `2WAY/DROTHER`.

**OSPFv3 for IPv6, complete** (R1. On R2 the same with router ID 2.2.2.2):

```text
R1(config)# ipv6 unicast-routing
R1(config)# ipv6 router ospf 1
R1(config-rtr)# router-id 1.1.1.1
R1(config-rtr)# passive-interface g0/0
R1(config-rtr)# exit
R1(config)# interface g0/0
R1(config-if)# ipv6 address 2001:db8:1::1/64
R1(config-if)# ipv6 ospf 1 area 0
R1(config-if)# interface g0/1
R1(config-if)# ipv6 address 2001:db8:f::1/64
R1(config-if)# ipv6 ospf 1 area 0
R1(config-if)# ipv6 ospf network point-to-point
```

There is no `network` command: you switch it on at each port. On a normal Ethernet with several routers, leave out the last line, and choose the DR with `ipv6 ospf priority 100` (0 = never).

```text
R1# show ipv6 ospf neighbor
Neighbor ID     Pri   State           Dead Time   Interface ID    Interface
2.2.2.2           0   FULL/  -        00:00:36    4               GigabitEthernet0/1

R1# show ipv6 route ospf
O   2001:DB8:2::/64 [110/2]
     via FE80::2, GigabitEthernet0/1
```

In place of the neighbour's address there is its **Interface ID**, the number of its port. The next hop is link-local.

Two typical faults: (1) `%OSPFv3-4-NORTRID` in the log: no router ID, because the router has no IPv4 address. Cure: `router-id`. (2) No neighbour at all, although `ping fe80::2` works (the router asks `Output Interface:`; answer `GigabitEthernet0/1`, written out and without a space): `show ipv6 ospf interface brief` does not list the port, because `ipv6 ospf 1 area 0` is missing there, or stands in another area.

## Worked example

**Problem:** a new branch router does not appear as a neighbour. The cable works, and ping to the neighbour works.

1. `show ip ospf neighbor` on both sides: empty. So not even Init: the Hellos do not fit, or do not come.
2. `show ip ospf interface g0/1` on both sides, and compare line by line:

   | | Headquarters | Branch |
   | --- | --- | --- |
   | Address | 10.0.50.1/30 | 10.0.50.2/30 |
   | Area | 0 | 0 |
   | Timer | 10 / 40 | 10 / 40 |
   | Authentication | message-digest, key 1 | (nothing) |

3. The branch has no password. After the configuration, both reach **ExStart**, and stay there.
4. ExStart is the sign for the **MTU**. The line of the provider is configured with 1500 on one side and 1492 on the other. After setting both to 1492, the state is **Full**.
5. `show ip route ospf`: the routes are there. But the network of the branch PCs is missing at the headquarters. In the branch, `network` was typed only for the line. `ip ospf 1 area 0` on the PC port, with `passive-interface`. Done.

The order: neighbour? State? Routes? Own networks announced?

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. It is the same diamond as on the page before, but all routes come from OSPF:

```mermaid
flowchart LR
  pc["pc<br/>10.1.0.10"] --- r1["r1<br/>1.1.1.1"]
  r1 ---|"cost 10"| r2["r2<br/>2.2.2.2"]
  r1 ---|"cost 100"| r3["r3<br/>3.3.3.3"]
  r2 ---|"cost 10"| r4["r4<br/>4.4.4.4"]
  r3 ---|"cost 100"| r4
  r4 --- server["server<br/>10.2.0.10"]
```

1. `sudo ./15-ospf/setup.sh`, then wait 15 seconds.
2. `sudo ./cli r1 -c "show ip ospf neighbor"`. Both must be `Full`.
3. `sudo ./cli r1 -c "show ip route"`. Calculate the cost 30 to 10.2.0.0/24 yourself.
4. `sudo ./cli r1 -c "show ip ospf database"`. Compare with r3: the piles are equal.
5. `on pc traceroute -n 10.2.0.10` goes over r2.
6. **Pull the cable:** let `on pc ping -i 0.2 10.2.0.10` run in a second terminal. `sudo ip -n r1 link set to-r2 down`. How many packets are missing? Look at `show ip route 10.2.0.0/24` on r1: which cost now? Repair: `sudo ip -n r1 link set to-r2 up`. (Coming back takes longer, up to 10 seconds and more: they wait for the next Hello.)
7. **Steer with the cost.** Take r2 out of the way for maintenance, without cutting anything:

   ```text
   sudo ./cli r1
   configure terminal
   interface to-r2
   ip ospf cost 500
   end
   ```

   Now pc to server goes over r3. And the way back? r4 has its own cost. So do the same on r4 for `to-r2`.
8. **Watch the talk:** `on r1 tcpdump -nn -v -i to-r3 proto 89`. Every 10 seconds a Hello from each side.
9. `sudo ./15-ospf/teardown.sh`

## Exercises

**Recall**

1. What is the difference between distance vector and link state?
2. Name five things that must be equal between neighbours.
3. What does a passive port do, and what not?

**Apply**

4. Reference bandwidth 100 Gbit/s. Cost for 1 Gbit/s, 10 Gbit/s, 25 Gbit/s?
5. Write the `network` command for all ports in 172.16.0.0/20, area 0.
6. In the lab: set all costs so that both ways to the server are equal. What does `show ip route` show?

**Troubleshoot**

7. A neighbour is in the state `2-WAY/DROTHER`. Is this a fault?
8. A neighbour hangs in EXSTART. What is the first suspicion?
9. Two routers never become neighbours. The log says "duplicate router-id". How did this happen?
10. `show ip route` shows an OSPF route that is 3 seconds old, every time you look. What do you search for?

**Design**

11. A company with a headquarters, 30 branches and 2 lines per branch. One area or several? Which kind of area for branches?
12. OSPF or static routes for a branch with one single line?

<details>
<summary>Solutions</summary>

1. Distance vector: only distances from neighbours, nobody knows the map. Link state: all have the same map and calculate themselves.
2. Subnet and mask, area, timers, authentication, area type. (And the MTU for Full. The router ID must be different.)
3. It announces the network, but sends no Hello and finds no neighbours.
4. 100, 10, 4.
5. `network 172.16.0.0 0.0.15.255 area 0`.
6. For example cost 10 on `to-r3` on r1 and on `to-r4` on r3. Then two lines for 10.2.0.0/24, with both next hops, each with `*`: ECMP.
7. No. Between two routers that are neither DR nor BDR, this is the normal end state.
8. Different MTU.
9. A configuration was copied, or the router ID comes from an address that exists twice.
10. Something is flapping: a port, a neighbour, or a router that restarts. Look at the up time of all neighbours and at the log.
11. Area 0 for the headquarters and the lines, and for example areas for regions. 30 branches also work in one area. Branches: (totally) stubby, because they need only a default route. Summaries at the ABR keep faults inside the region.
12. One line: static is enough (a default route in the branch, one route at the headquarters). OSPF is worth it if there will be a second line, or many networks.

</details>

**Find the restless router in the map:** in `show ip ospf database`, look for a card with a very small age and a sequence number that grows each time you look. The column `ADV Router` names the source.

## Break-fix scenario

Time limit: 20 minutes. Run `setup.sh`, wait 15 seconds, then `sudo ./15-ospf/break.sh`, and wait 40 seconds.

**What the user reports:** pc: "The server 10.2.0.10 is away." There was maintenance on r2 and r3 last night. All cables are fine.

<details>
<summary>Solution</summary>

1. `sudo ./cli r1 -c "show ip route 10.2.0.0/24"`: `% Network not in table`. `sudo ./cli r1 -c "show ip ospf neighbor"`: r2 and r3 are there. So the fault is further back.
2. `sudo ./cli r4 -c "show ip ospf neighbor"`: empty. r4 has lost both neighbours.
3. The log of r4 tells the reasons: `sudo journalctl -u netlab-r4-ospfd -o cat -n 5`:

   ```console
   Packet 2.2.2.2 [Hello:RECV]: RouterDeadInterval mismatch on to-r2:10.0.24.2 (expected 40, but received 20).
   interface to-r3:10.0.34.2: ospf_read invalid Area ID 0.0.0.1
   ```

4. r2: `show ip ospf interface to-r4` shows `Hello 5s, Dead 20s`. Repair: `configure terminal`, `interface to-r4`, `no ip ospf hello-interval`.
5. r3: the port `to-r4` is in area 1. Repair: `configure terminal`, `interface to-r4`, `no ip ospf area`, `ip ospf area 0`. (Without the first `no`, FRR answers "Must remove previous area config before changing ospf area".)
6. After about 15 seconds, both neighbours are Full, and the server answers.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do routers in one OSPF area have in common?
- The same routing table
+ The same link state database
- The same router ID
! Each one calculates its own routes from it.

? Which IP protocol number does OSPF have? Type the number.
= 89
! It uses neither TCP nor UDP.

? How often is a Hello sent on Ethernet?
- Every 2 seconds
+ Every 10 seconds
- Every 30 seconds
! The dead timer is 40 seconds.

? Which router becomes DR?
- The first one in the alphabet
+ The one with the highest priority, then the highest router ID
- The one with the lowest cost
! And only if there is no DR yet.

? A neighbour hangs in ExStart. What is the usual reason? Type the abbreviation.
~ mtu
! It is different on the two sides.

? The way goes over ports with cost 10, 5 and 1. What is the metric?
= 16
! The outgoing ports are added.

? What does `passive-interface` do?
- It switches the port off
+ It sends no Hellos there, but still announces the network
- It hides the network
! For networks with users.

? Which area must all others touch? Type the number.
= 0
! The backbone.

? What is the highest usable number of hops in RIP?
= 15
! 16 means unreachable.

? Which wildcard mask belongs to a /30?
+ 0.0.0.3
- 255.255.255.252
- 0.0.0.252
! 255.255.255.255 minus 255.255.255.252.
```

## Common mistakes

- **No fixed router ID.** After a restart, the router has another name.
- **OSPF on user ports without `passive`.**
- **Old reference bandwidth:** 1 Gbit/s and 100 Gbit/s look equal.
- **Cost changed only on one side.** The ways there and back are different.
- **Mask instead of wildcard** in the `network` command.
- **Redistribution in both directions** between two protocols, without filters. Loops. Two cures: give every redistributed route a **tag** and refuse this tag on the way back (`route-map`), or make the foreign routes less trusted than the original: `distance ospf external 130` is above RIP with 120. (You can change the distance of each protocol.)

**From EIGRP to OSPF without an interruption:** let OSPF run **beside** EIGRP on all routers. EIGRP (AD 90) stays in the table, and OSPF (110) waits behind. **Careful:** external EIGRP routes (`D EX`) have the AD 170, so OSPF would replace them at once. During the change, give OSPF a worse distance: `distance 180` below `router ospf 1`. Now check that all neighbours and all networks are in the OSPF database. Then remove EIGRP. The OSPF routes step forward. At the end, remove the `distance` line.

**The two cures as commands** (typical form, not run by us). With a tag, on **both** routers that connect OSPF and EIGRP:

```text
route-map OSPF-TO-EIGRP permit 10
 set tag 110
route-map EIGRP-TO-OSPF deny 10
 match tag 110
route-map EIGRP-TO-OSPF permit 20
router eigrp 100
 redistribute ospf 1 metric 1000000 10 255 1 1500 route-map OSPF-TO-EIGRP
router ospf 1
 redistribute eigrp 100 subnets route-map EIGRP-TO-OSPF
```

On the way into EIGRP, every route gets the mark 110. On the way back, a route with this mark is refused (`deny 10`), and all others may pass (`permit 20`). This protects **one** direction. For the other one, do the same with a second mark: `set tag 90` in `EIGRP-TO-OSPF permit 20`, and a `deny` line with `match tag 90` at the beginning of `OSPF-TO-EIGRP`.

**In such a `route-map`, you can also change the cost:** `set metric 50`, and `set metric-type type-1` for an E1 route. With `match ip address prefix-list NAME`, this counts only for certain networks.

The distance is changed in the same way for BGP: `distance bgp 120 200 200` below `router bgp` (external, internal, local). Do it at both sites, otherwise the ways there and back differ.

**The same number on two routers that are far apart.** Somebody copied a configuration, and now two routers have the router ID 1.1.1.1. They are no neighbours, so the hello packets do not show it. But both write the card with the same name and overwrite each other, again and again. Routes of both places come and go, and SPF never rests. Compare `show ip ospf` on both, give one a new `router-id`, then `clear ip ospf process`.

**Read the log.** Cisco routers can still notice it, because foreign cards with their own number arrive: `%OSPF-4-DUP_RTRID_AREA: Detected router with duplicate router ID 1.1.1.1 in area 0`. In older versions, the name is `DUP_RTRID1`. A message with `FLOOD_WAR` also points to it: two routers overwrite the same card again and again.

**Into EIGRP or RIP, a start value is needed.** `redistribute ospf 1` alone gives routes that count as unreachable, because the other protocol does not know what an OSPF cost means. So say it. EIGRP wants five values: `redistribute ospf 1 metric 1000000 10 255 1 1500` (bandwidth in kbit/s, delay in tens of microseconds, reliability, load, MTU). RIP wants only a number of routers: `redistribute ospf 1 metric 3`. Or once for all with `default-metric`.

## In production

- **Data centres** often use BGP instead of OSPF today, or OSPF only for loopbacks.
- **Kubernetes:** some network plugins, and load balancers such as MetalLB, announce addresses with BGP. OSPF is rare there.
- **Cloud:** you cannot run OSPF with the routers of the provider. Over VPN and dedicated lines, BGP is used.
- **Maintenance:** raise the cost of a router first (`max-metric router-lsa`), wait until the traffic has moved, then work.

## Oral questions

1. *Explain to a beginner how routers find the shortest way with OSPF.* Strong answer: cards, copies to all, the same map, own calculation. ([Mental model](#mental-model))
2. *Two routers do not become neighbours. What do you check, in which order?* Strong answer: port, passive, subnet, area, timers, password, router ID, MTU. ([Neighbours](#neighbours))
3. *Why is there a DR?* Strong answer: number of pairs, network LSA, no new election. ([Designated router](#the-designated-router))
4. *Why areas?* Strong answer: size of the database, calculations, summaries, ABR, stub. ([Areas](#areas))
5. *How do you take a router out of service without loss?* Strong answer: cost up on both sides, watch the traffic, work, back. ([Demo lab](#demo-lab), step 7)

## Cheat sheet

| Fact | Value |
| --- | --- |
| Protocol, groups | IP 89, 224.0.0.5, 224.0.0.6 (IPv6 ff02::5, ff02::6) |
| Hello / dead | 10 / 40 s |
| AD | 110 |
| Cost | Reference ÷ bandwidth |
| States | Down, Init, 2-Way, ExStart, Exchange, Loading, Full |

| Task | FRR | Cisco |
| --- | --- | --- |
| Neighbours | `show ip ospf neighbor` | Same |
| Port | `show ip ospf interface NAME` | `show ip ospf interface brief` |
| Database | `show ip ospf database` | Same |
| Routes | `show ip route ospf` | Same |
| On a port | `ip ospf area 0` | `ip ospf 1 area 0` |
| Quiet port | `ip ospf passive` | `passive-interface NAME` |
| Cost | `ip ospf cost 10` | Same |

## Primary sources

- [RFC 2328: OSPFv2](https://www.rfc-editor.org/rfc/rfc2328), [RFC 5340: OSPFv3](https://www.rfc-editor.org/rfc/rfc5340)
- [FRRouting: OSPFv2](https://docs.frrouting.org/en/latest/ospfd.html), [OSPFv3](https://docs.frrouting.org/en/latest/ospf6d.html), [RIP](https://docs.frrouting.org/en/latest/ripd.html)
- [Cisco: OSPF design guide](https://www.cisco.com/c/en/us/support/docs/ip/open-shortest-path-first-ospf/7039-1.html)
- [RFC 7868: EIGRP](https://www.rfc-editor.org/rfc/rfc7868)

```next
You can explain how routers draw a map, and why they find a new way in a second.
All ways between the branches are double now. But look at the PCs in the office. Each one knows exactly **one** gateway. If this router dies, all the clever detours behind it are worthless. The PC keeps talking to a dead box. Or does it?
/networking/16-gateway-redundancy/ | Gateway redundancy
```
