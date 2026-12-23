---
title: OSPF
description: Routers that find the ways themselves, link state and shortest path, costs, neighbours, designated router, areas, faults, and RIP and EIGRP in short.
sidebar:
  label: OSPF
  order: 15
---

*Tested on Ubuntu 26.04.1 LTS with FRRouting 10.5.1. The parts "On Cisco devices" and the part about EIGRP come from documentation. We did not run them.*

## Why this matters

On the page before, a cable was cut, and the static routes on the other side did not notice it. With 40 routers and 60 cables, no human can keep static routes right.

So routers talk to each other. "I am here, I have these networks, my cable to you is alive." If something breaks, they calculate new ways within seconds, and nobody gets up at night. The most common language for this inside a company is **OSPF** (Open Shortest Path First).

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
| MTU | Neighbours appear, but **hang** in ExStart or Exchange |
| Network type | They may become Full, but the routes are missing |

And of course: the port is up, not passive, and no firewall blocks protocol 89.

The states on the way:

| State | Meaning | If it stays here |
| --- | --- | --- |
| Down | Nothing heard | Look at the table above |
| **Init** | I hear him, but he does not list me | He does not hear me. One direction is blocked |
| **2-Way** | We hear each other | **Normal** between two routers that are both not DR |
| ExStart, Exchange | We agree who begins, and compare the lists of cards | MTU different |
| Loading | I fetch missing cards | |
| **Full** | Same pile | Good |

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
1.1.1.1        1.1.1.1            6 0x80000006 0xe8b0 6
2.2.2.2        2.2.2.2            2 0x80000005 0x1938 5
3.3.3.3        3.3.3.3            7 0x80000005 0x15b0 5
4.4.4.4        4.4.4.4            8 0x80000005 0x8ee6 5
```

One card for each router. `Link ID`: whom the card describes. `ADV Router`: who wrote it. `Age`: seconds. Each card is written again every 30 minutes, and thrown away after 60. `Seq#`: the version; a higher number is newer. `CkSum`: checksum. `Link count`: how many connections are on it.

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

**Only outgoing ports count.** From pc to server in our lab: r1 to r2 (10) + r2 to r4 (10) + r4 to its lan (10) = **30**. Over r3: 100 + 100 + 10 = 210.

```console
$ sudo ./cli r1 -c "show ip route ospf"
O>* 10.0.24.0/30 [110/20] via 10.0.12.2, to-r2, weight 1, 00:01:00
O>* 10.2.0.0/24 [110/30] via 10.0.12.2, to-r2, weight 1, 00:00:55
O   10.1.0.0/24 [110/10] is directly connected, lan, weight 1, 00:01:15
```

`[110/30]`: distance 110, cost 30. The last line has no `>`: OSPF knows this network too, but the connected route (distance 0) wins.

**If the cable breaks:** in our test, a ping with 10 packets per second ran while we pulled the cable between r1 and r2. **One packet was lost.** Both sides saw at once that the port was down, sent new cards, and everybody calculated again. Compare this with the static routes on the page before.

If the cable breaks **behind a switch**, the port stays up. Then only the dead timer helps: 40 seconds. Faster: **BFD**, a tiny "are you alive?" several times per second, which tells OSPF.

### The designated router

Ten routers on **one** switch would be 45 pairs that all exchange everything. So they elect a speaker, the **DR** (designated router), and a deputy, the **BDR**. All others (**DROther**) become Full only with these two. Between each other, they stay in 2-Way. The number of pairs falls from 45 to 17.

- The highest **priority** wins (0 to 255, normal 1, **0 = never**). If equal, the highest router ID.
- **The election is not repeated.** If a better router comes later, the old DR stays until it dies. So the result often depends on who was switched on first.
- The DR writes a card for the network itself (**network LSA**).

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

With 500 routers, the pile is big, and each broken cable makes all of them calculate. So the network is divided into **areas**. Inside an area, everybody knows everything. From outside, one sees only summaries.

- **Area 0** is the **backbone**. All other areas must touch it.
- **ABR** (area border router): a router with ports in two areas.
- **ASBR** (autonomous system boundary router): brings routes from other sources, such as static ones or BGP (**redistribution**).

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
| 7 NSSA | ASBR in an NSSA | As 5, in special areas | NSSA area | `O N1`, `O N2` |

**E2** (normal): the cost is always only the external one. **E1**: external cost plus the way to the ASBR. A **stub area** gets no type 5, but a default route. A **totally stubby** area also gets no type 3. For branches with one way out, that is enough.

Order of trust inside OSPF: own area (O) before other area (O IA) before external (E1 before E2), whatever the cost is.

### OSPF for IPv6

OSPFv2 is for IPv4. **OSPFv3** is for IPv6 (and can also carry IPv4). The ideas are the same. Differences: neighbours use **link-local** addresses, groups are `ff02::5` and `ff02::6`, and the **router ID is still written like an IPv4 address**. In a network without IPv4, you must configure it, because there is nothing to choose from. FRR and Cisco: `ipv6 ospf6 area 0` or `ipv6 ospf 1 area 0` on the port.

```console
$ sudo ./cli a -c "show ipv6 ospf6 neighbor"
Neighbor ID     Pri    DeadTime    State/IfState         Duration I/F[State]
2.2.2.2           1    00:00:38     Full/PointToPoint    00:00:11 eth0[PointToPoint]
```

The columns are the same as above, only in another order. (`Duration` is the time since it became a neighbour. `I/F` is my port.)

### Security

A computer that speaks OSPF can draw false maps. So: passive ports for users, and **authentication** between routers: `ip ospf authentication message-digest` with `ip ospf message-digest-key 1 md5 PASSWORD` (or better a key chain with SHA). Both sides must have the same key number and password.

### The other protocols in short

| | RIP | EIGRP | OSPF | IS-IS | BGP |
| --- | --- | --- | --- | --- | --- |
| Kind | Distance vector | Advanced distance vector | Link state | Link state | Path vector |
| Metric | Number of routers, max. **15** (16 = unreachable) | Bandwidth and delay | Cost | Cost | Attributes, policy |
| AD | 120 | 90 (external 170) | 110 | 115 | 20 / 200 |
| Runs on | UDP 520 | IP protocol 88 | IP protocol 89 | Directly on Ethernet | TCP 179 |
| Use today | Almost none, exams | Cisco networks | Companies | Providers, big data centres | Between companies, data centres |

- **RIP** sends its whole table every 30 seconds. Against circles it uses **split horizon** (do not tell a neighbour what you learned from him) and **poisoned** routes with metric 16. RIPv2 knows masks, RIPv1 does not.
- **EIGRP** remembers a second-best way in advance (**feasible successor**) and changes immediately. The best way is the **successor**. The condition: the neighbour's own distance must be smaller than my best distance, because then the way cannot lead back over me. The algorithm is called **DUAL**.
- **IGP** (interior gateway protocol) is the general word for protocols inside a company. BGP is an **EGP**, for between.

In FRR, RIP looks like this. `R(n)` is a normal RIP route, `Metric 2` means two steps, and `Time` is how long it stays valid without news:

```console
     Network            Next Hop         Metric From            Tag Time
C(i) 10.0.0.0/30        0.0.0.0               1 self              0
C(i) 10.1.0.0/24        0.0.0.0               1 self              0
R(n) 10.2.0.0/24        10.0.0.2              2 10.0.0.2          0 02:48
```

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
| `network 10.1.0.0 0.0.0.255 area 0` | Switch on OSPF on **all ports whose address fits**. The second part is a [wildcard mask](/networking/04-subnetting/). It does not say which networks are announced: the mask of the port does |
| `ip ospf 1 area 0` on the port | The modern way |
| `passive-interface default` | All ports silent, then open single ones |
| `default-information originate` | Give your default route to all others. With `always`, even if you have none |

```text
R1# show ip ospf neighbor
Neighbor ID     Pri   State           Dead Time   Address         Interface
2.2.2.2           1   FULL/DR         00:00:35    10.0.12.2       GigabitEthernet0/1

R1# show ip ospf interface brief
Interface    PID   Area            IP Address/Mask    Cost  State Nbrs F/C
Gi0/1        1     0               10.0.12.1/30       10    BDR   1/1
Gi0/0        1     0               10.1.0.1/24        1     DR    0/0
```

`Nbrs F/C`: Full neighbours / all neighbours. Also: `show ip protocols` (router ID, networks, passive ports), `show ip ospf`, `show ip ospf database`, `show ip route ospf`, `clear ip ospf process`. OSPFv3: `ipv6 router ospf 1`, `router-id 1.1.1.1`, and `ipv6 ospf 1 area 0` on the port, then `show ipv6 ospf neighbor`.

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
- **Redistribution in both directions** between two protocols, without filters. Loops.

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
