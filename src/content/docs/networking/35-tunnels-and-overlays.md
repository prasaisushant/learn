---
title: Tunnels and overlay networks
description: GRE and IPIP, MTU in tunnels, VXLAN with VNI and VTEP, BGP EVPN, MPLS, VRF, and what software-defined networking means.
sidebar:
  label: Tunnels and overlays
  order: 35
---

*Tested on Ubuntu 26.04.1 LTS with kernel 7.0 and FRR. The Cisco parts come from the documentation of Cisco. We did not run them.*

```story
Two servers must stand in the same network, says the maker of the software. "Same switch, please." One of them stands in the café. The other one stands in a data centre, 200 kilometres away.
"Then we need a very long cable," says Mira. You: "We need no cable. We only have to make them **believe** it."
```

```guess
? Cloud providers have millions of customers. Many of them use the same private addresses, such as 10.0.0.5. How do the packets not get mixed up?
- They forbid it
+ Each customer's packets travel in boxes with a customer number
- They use longer cables
! The real network sees only boxes. Inside, each customer has his own world.
```

## The basics first

### A road over the sea

A car wants to an island. There is no road. So it drives onto a **ferry**. The ferry knows nothing about cars or roads, only harbours. On the other side, the car drives on. For the driver, it was simply a somewhat strange piece of road.

```scene
title The car is the packet, and the ferry is another packet
a server 0,0.5 "Server A" "10.0.0.5"
r1 router 33,0.5 "Harbour 1"
r2 router 67,0.5 "Harbour 2"
b server 100,0.5 "Server B" "10.0.0.6"
a -- r1
r1 == r2
r2 -- b
step Server A sends a normal message to server B. | a>r1 "for B" | hi a
step Harbour 1 puts the complete message into a new packet: "from harbour 1 to harbour 2". | | hi r1
step The network in between carries this packet. It has never heard of A and B. | r1>r2 "[ for B ]" purple | hi r1,r2
step Harbour 2 unpacks it. B gets the original, as if A were next door. | r2>b "for B" green | hi b
```

Two words for this:

```cards
cable | Underlay | The real network: cables, routers. The sea.
cloud | Overlay | The network that exists only in the boxes. The road that seems to lead across.
```

### Is a tunnel secret?

**Not by itself!** This is the most frequent misunderstanding. A VPN is a tunnel **with a lock**. Many other tunnels have no lock. They only transport. Everybody on the way can look in.

### Two famous ones

| Name | What goes into the box | What for |
| --- | --- | --- |
| **GRE** | A packet (layer 3) | Connect two routers |
| **VXLAN** | A complete frame (layer 2), with a customer number | Make distant servers believe that they hang on the same switch |

The customer number in VXLAN is called **VNI**. There can be 16 million of them. Do you remember the VLAN number? There were only about 4000 of them. For a cloud, that is much too few.

### The price: the box needs space

An envelope has a maximum size: 1500 bytes. If you put a full envelope into another one, it does not fit any more!

```boxes
title The outer label takes space away from the content
row Without a tunnel
seg label | 40 | gray | 1
seg content: 1460 | | green | 9
row With a tunnel
seg outer label | 50 | red | 1.6
seg label | 40 | gray | 1
seg content: only 1410 | | green | 7.4
```

```guess
? Through a new tunnel, ping works and small pages open. Large downloads hang for ever. What do you suspect?
- The password
+ Full-size packets do not fit through the tunnel
- DNS
! Small things fit, large ones do not. Whenever you hear "ping works, but large things hang", think of the size: the **MTU**. This knowledge alone will make you famous once in your life.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Container networks](/networking/36-container-networking/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

You start two virtual machines in the cloud. They are in "the same network", with neighbouring addresses. In reality, they run in two buildings, 40 km apart, with a dozen routers between them. Other customers use the very same addresses at the same time, on the same cables. How can this work?

With **overlays**: networks that exist only as packets inside other packets. Clouds, Kubernetes and modern data centres are built like this. If you do not know it, you search for faults in a network that does not exist, and overlook the one underneath.

## Objectives

After this page you can:

- explain underlay and overlay
- set up a GRE tunnel and calculate its MTU
- explain VXLAN with VNI and VTEP and follow a packet through it
- say what BGP EVPN improves
- explain MPLS, VRF and SDN in simple words

## Prerequisites

- [VLANs](/networking/11-vlans/)
- [Routing](/networking/14-routing/) and [BGP](/networking/17-bgp/)
- [VPN and WireGuard](/networking/33-wireguard/): packets in packets

## Mental model

A **ferry for cars**. The road (your network) ends at the sea. The car drives onto the ferry, the ferry drives to the other side, the car drives off. The driver notices nothing. The ferry does not care who sits in the car, it only knows harbours.

- **Underlay:** the sea and the harbours. The real network with real routers.
- **Overlay:** the road that seems to go through.

```mermaid
flowchart LR
  subgraph dc1["Data centre 1"]
    red1["red1<br/>172.16.0.1"] --- r1["r1<br/>192.0.2.1"]
    blue1["blue1<br/>172.16.0.1"] --- r1
    a1["a1<br/>10.1.0.10"] --- r1
  end
  subgraph dc2["Data centre 2"]
    r2["r2<br/>198.51.100.1"] --- red2["red2<br/>172.16.0.2"]
    r2 --- blue2["blue2<br/>172.16.0.2"]
    r2 --- b1["b1<br/>10.2.0.10"]
  end
  r1 --- core(("core")) --- r2
  r1 -.->|"VXLAN 100: red<br/>VXLAN 200: blue<br/>GRE: a1, b1"| r2
```

Look at red and blue: **the same addresses twice**, and still no confusion.

## In depth

### GRE: the simple tunnel

**GRE** (Generic Routing Encapsulation) packs an IP packet into another IP packet. It is IP protocol **47**. On Linux:

```console
$ sudo ip link add gre1 type gre local 192.0.2.1 remote 198.51.100.1 ttl 64
$ sudo ip addr add 10.255.0.1/30 dev gre1
$ sudo ip link set gre1 up
$ sudo ip route add 10.2.0.0/24 via 10.255.0.2
```

A new interface `gre1`; my public address and that of the other side; time to live of the outer packet. Then an address for the tunnel itself, switch on, and a route: "the other network is behind the tunnel". The other side does the same as a mirror image.

On the cable in the middle:

```console
IP 192.0.2.1 > 198.51.100.1: GREv0, length 64: IP 10.1.0.10.37078 > 10.2.0.10.80: Flags [S], seq 1397851662, win 64240, options [mss 1460,sackOK,TS val 433083317 ecr 0,nop,wscale 10], length 0
```

First the outer packet, then behind `GREv0` the inner one, with everything **readable**. **GRE does not encrypt.** For that, IPsec goes around it.

And why GRE at all? It also carries **multicast**, and so OSPF, IPv6 and other protocols, which classic IPsec does not. So both are often combined, **GRE over IPsec**:

```text
[outer IP | ESP | GRE | inner IP | TCP | data]
                  \______ encrypted ______/
```

At Cisco, it is one more line on the tunnel interface: `tunnel protection ipsec profile TUNNEL` (the profile is made as on [the IPsec page](/networking/34-ipsec-and-openvpn/)).

**IPIP** (protocol 4) is even simpler: only IPv4 in IPv4.

**DMVPN** at Cisco: 100 branches, and each wants to talk directly to each other. That would be thousands of tunnels typed by hand. DMVPN has three parts:

1. **mGRE** (multipoint GRE): **one** tunnel interface for many partners.
2. **NHRP** (Next Hop Resolution Protocol): a telephone book. Each branch (**spoke**) reports to the center (**hub**): "my tunnel address is 10.255.0.7, my public address **today** is 198.51.100.77". If branch 7 wants to go to branch 9, it asks the hub for the public address of 9 and builds a direct tunnel.
3. **IPsec** around it.

The hub needs no new line for a new branch, and changing public addresses do no harm.

**QoS and tunnels:** routers on the way see only the outer header. IPsec, and GRE on Cisco, copy the priority mark (DSCP) from inside to outside, so classes by **DSCP** work. (GRE on Linux copies it only if you add `tos inherit` when you make the tunnel.) Rules by port or inner address do not. So mark the packets where they enter, in the LAN. Or on the router that builds the tunnel: `qos pre-classify`.

A traceroute sees the tunnel as **one** step, no matter how many routers are underneath:

```console
$ traceroute -n 10.2.0.10
 1  10.1.0.1  2.476 ms  0.484 ms  0.220 ms
 2  10.255.0.2  1.005 ms  0.467 ms  0.387 ms
 3  10.2.0.10  0.689 ms  0.514 ms  0.507 ms
```

### The price: MTU

Every envelope costs space:

| Tunnel | Costs | Inner MTU with 1500 outside |
| --- | --- | --- |
| IPIP | 20 | 1480 |
| **GRE** | 24 (20 IP + 4 GRE) | **1476** |
| **WireGuard** | 60, with IPv6 80 | 1420 |
| **VXLAN** | **50** (20 IP + 8 UDP + 8 VXLAN + 14 Ethernet) | **1450** |

`tracepath` shows it:

```console
$ tracepath -n 10.2.0.10
 1:  10.1.0.1                                              0.468ms
 2:  10.1.0.1                                              1.061ms pmtu 1476
 2:  10.255.0.2                                            0.806ms
 3:  10.2.0.10                                             3.523ms reached
     Resume: pmtu 1476 hops 3 back 3
```

`pmtu 1476`: router 10.1.0.1 said "too big, at most 1476". Last line: the result, steps there and back.

The better way in your own data centre: make the **underlay bigger** (MTU 9000, "jumbo frames"). Then the inside can keep 1500.

**Recursive routing** is another classic of tunnels: if the route to the other end of the tunnel is learned **through** the tunnel, it swallows itself. The interface goes up and down all the time. The way to the end point must always be in the underlay.

**How do you see it, and how do you cure it?** The log of Cisco says: `%TUN-5-RECURDOWN: Tunnel0 temporarily disabled due to recursive routing`. Three cures:

- A static route to the end point, over the normal line.
- Do not announce the outside network in the routing protocol that runs **through** the tunnel.
- Put the outside port into its own VRF (*front-door VRF*), and write `tunnel vrf NAME` at the tunnel.

### VXLAN: a cable for layer 2 through any network

GRE carries IP packets. **VXLAN** (Virtual Extensible LAN) carries whole **Ethernet frames**. So two computers can be in the **same** subnet, although routers stand between them.

| Word | Meaning |
| --- | --- |
| **VNI** (VXLAN network identifier) | The number of the network. 24 bits: **16 million**, instead of 4094 VLANs |
| **VTEP** (VXLAN tunnel end point) | The device that packs and unpacks: a switch, or the kernel of a server |
| **UDP 4789** | The port |

**From VLAN to VNI.** Each switch has a small table: "my VLAN 10 is VNI 10050". The VLAN number counts only on this one switch. In the network between, only the VNI counts. So VLAN 10 on leaf 1 and VLAN 77 on leaf 2 can be **the same** network, if both belong to VNI 10050.

```console
IP 192.0.2.1.34518 > 198.51.100.1.4789: VXLAN, flags [I] (0x08), vni 100
ARP, Request who-has 172.16.0.2 tell 172.16.0.1, length 28
IP 198.51.100.1.34518 > 192.0.2.1.4789: VXLAN, flags [I] (0x08), vni 100
ARP, Reply 172.16.0.2 is-at 02:00:00:00:00:0b, length 28
```

Even **ARP** goes through: red1 asks who has 172.16.0.2, and the answer comes from the other data centre. Outer line: VTEP to VTEP, `flags [I]` = "the VNI is valid", number 100 = red. Blue has 200. That is why the same addresses do not disturb each other.

The source port (34518) is calculated from the inner packet, so that routers with several equal ways can spread the connections.

**On Linux:**

First we need a virtual switch, with the port of the customer in it:

```bash
sudo ip link add br-red type bridge
sudo ip link set br-red up
sudo ip link set red master br-red
```

A new bridge `br-red`; switch it on; plug in the interface `red`, where the customer's computer hangs. Now the VXLAN part:

```console
$ sudo ip link add vxlan100 type vxlan id 100 local 192.0.2.1 dstport 4789
$ sudo ip link set vxlan100 master br-red up
$ sudo bridge fdb append 00:00:00:00:00:00 dev vxlan100 dst 198.51.100.1
```

(If you leave out `dstport 4789`, Linux takes the old port 8472.)

VNI, my address, port; then as one more port of the bridge `br-red`. The third line answers the most important question of VXLAN: **where do I send a frame whose receiver I do not know?** The MAC with only zeros means "all others": to this VTEP.

After some traffic:

```console
$ bridge fdb show dev vxlan100
02:00:00:00:00:0b dst 198.51.100.1 self
00:00:00:00:00:00 dst 198.51.100.1 self permanent
```

The VTEP has learned: MAC `:0b` (red2) lives behind 198.51.100.1. It is the same table as in a switch, but instead of a port stands the address of a VTEP.

### EVPN: tell instead of guess

With 200 VTEPs, every ARP question would be copied 200 times. **EVPN** (Ethernet VPN) uses **BGP** to spread the knowledge: "MAC `:0b` is at me." So nobody has to flood in order to learn.

**And broadcasts?** Two ways to bring them to all VTEPs. **Ingress replication:** the first VTEP sends one copy to **each** other one. Simple, good for small and middle networks. **Multicast below:** it sends one packet, and the network copies it ([QoS and multicast](/networking/39-qos-and-multicast/)). With EVPN, ARP needs neither: the VTEP knows the answer and gives it itself (**ARP suppression**).

**VXLAN is not a lock.** It encrypts nothing and does not ask who sends. Whoever stands in the network below can read frames, or push his own frames into the network of a customer. So let UDP 4789 through only between the VTEPs, and between two places encrypt the line, with IPsec or **MACsec** (encryption directly at layer 2).

```console
r1# show bgp l2vpn evpn
 *>  [2]:[0]:[48]:[02:00:00:00:00:09]
                    192.0.2.1                          32768 i
 *>i [2]:[0]:[48]:[02:00:00:00:00:0b]
                    198.51.100.1                  100      0 i
                    RT:65000:100 ET:8
 *>i [3]:[0]:[32]:[198.51.100.1]
                    198.51.100.1                  100      0 i
                    RT:65000:100 ET:8
```

(Shortened.) It is a BGP table as on the page [BGP and the internet](/networking/17-bgp/), but the "networks" are different:

| Type | Says |
| --- | --- |
| **2** | A MAC address (also with IP) lives at me. In the brackets: type 2; `[0]` = Ethernet tag, not used here; `[48]` = length of the MAC in bits; the MAC |
| **3** | I am a VTEP and take part in this network. `[0]` tag, `[32]` = length of the address in bits, the address of the VTEP |
| **5** | An IP network is behind me |

**What is missing if one type is missing?** Without 2, the remote MAC addresses are unknown: flooding, or no connection. Without 3, nobody knows whom to send broadcasts: ARP does not work, and so nothing does. Without 5, the way to other IP networks and to the outside is missing.

Next line: the VTEP. `RT:65000:100` (route target): belongs to VNI 100. `ET:8`: encapsulation 8 = VXLAN.

```console
r1# show evpn mac vni 100
MAC               Type   Flags Intf/Remote ES/VTEP            VLAN  Seq #'s
02:00:00:00:00:09 local        red                                  0/0
02:00:00:00:00:0b remote       198.51.100.1                         0/0
```

One MAC is at my own port `red`, one is remote. `Seq` counts how often a MAC has moved: when a virtual machine moves to another server, the higher number wins. `ES` (Ethernet segment) is only used if a device hangs on two VTEPs. `0/0`: own and foreign sequence number.

**One server, two leaves (EVPN multihoming).** Both leaves use the same number for this server, the **ESI**, and look like one device to its bundle: both send the same LACP system ID to the server. Two rules prevent trouble. Only one of them, the **designated forwarder**, gives broadcasts to the server, so it does not get them twice. And a broadcast that comes from the server does not go back to it over the other leaf (**split horizon**).

**A packet goes from VNI 100 to VNI 200: who routes it?** In the usual form (**symmetric IRB**), the first leaf routes, and the last one routes again. Between them, the packet carries a third number, the **L3 VNI**, which stands for the whole VRF. So a leaf needs only the VLANs of its own computers, and not all of the data centre.

**The same MAC address jumps back and forth?** After too many moves in a short time, the switch believes that two devices have the same address, and freezes the entry (**duplicate address detection**). Then look for the twin or for a loop.

**The configuration** is short. This is r1 in the lab (`evpn.sh`):

```text
router bgp 65000
 bgp router-id 192.0.2.1
 no bgp default ipv4-unicast
 neighbor 198.51.100.1 remote-as 65000
 neighbor 198.51.100.1 update-source 192.0.2.1
 address-family l2vpn evpn
  neighbor 198.51.100.1 activate
  advertise-all-vni
 exit-address-family
```

- `no bgp default ipv4-unicast`: we don't want to exchange normal networks here.
- `address-family l2vpn evpn`: from here on, it is about MAC addresses. `activate`: exchange them with this neighbour.
- `advertise-all-vni`: tell about all VXLAN networks that this computer has.

In addition, the script switches off the learning at the VXLAN port (`nolearning`) and deletes the line with zeros: from now on, **only BGP** says who is where.

Connecting two data centres in this way is called **DCI** (data center interconnect). Think twice before you stretch **one VLAN** over two places. If the line between them breaks, both halves think that they are alone, and both sides become active (**split brain**). A broadcast storm hits both places. And the traffic of place B goes to the gateway in place A and back. Better: own networks in each place, routing between them, and the application, DNS or a load balancer changes the place in a fault.

**If you must, then how?** A simple trunk makes one single spanning tree out of both places: a loop here is a loop there, and the second line is blocked. VXLAN with EVPN runs over normal routed lines. It uses all of them at once, each place keeps its own spanning tree, and less is flooded.

### VRF: many routers in one

A **VRF** (virtual routing and forwarding) is an own routing table for a group of interfaces. So one router can serve customer A and customer B, both with 10.0.0.0/24. It is for layer 3 what a VLAN is for layer 2.

```console
$ sudo ip link add red type vrf table 10
$ sudo ip link set red up
$ sudo ip link set eth1 master red
$ ip route show vrf red
```

On Cisco: `vrf definition RED`, and below it **`address-family ipv4`** (without this line, the interface refuses an IPv4 address), on the interface `vrf forwarding RED` (**this deletes its IP address, enter it again**), `show ip route vrf RED`, `ping vrf RED 10.0.0.1`. Often management has an own VRF. VRFs **without** MPLS are called **VRF-lite**. This also works over several routers. But then each line between them needs one subinterface (one VLAN) for **each** VRF, and each VRF its own routing. With 3 customers fine, with 300 no longer. For that, there is MPLS.

**The management port is often in a VRF of its own.** On many Catalyst switches, `Gi0/0` is in `Mgmt-vrf` from the factory. Then everything needs this name, because the normal routing table does not know the way:

```text
ip route vrf Mgmt-vrf 0.0.0.0 0.0.0.0 10.1.50.1
logging host 10.1.50.10 vrf Mgmt-vrf
ntp server vrf Mgmt-vrf 10.1.50.10
```

For TACACS+, the line `ip vrf forwarding Mgmt-vrf` stands in the server group. The typical symptom of a forgotten name: ping with the VRF works, but no log and no time arrive.

**Traps need the name, too:** `snmp-server host 10.1.50.10 vrf Mgmt-vrf version 2c COMMUNITY`. Answers are easier: if you come in by SSH or ask by SNMP, the answer goes back in the same VRF by itself. The name is needed for everything that the device **starts itself**.

**A common server for all?** RED and BLUE stay separate, but both need the printer in SHARED. Then you let single routes over (**route leaking**): RED knows the network of SHARED, SHARED knows the one of RED, the same with BLUE, but **nothing** between RED and BLUE. If RED and BLUE use the same addresses, SHARED does not know where to answer. Then NAT is needed.

### MPLS: labels instead of addresses

```scene
title The luggage at the airport: nobody reads your name, only the label
p parcel 0,0.5 "Packet"
a router 30,0.5 "Entrance" "sticks label 17"
b router 65,0.5 "Middle" "17 becomes 24"
c router 100,0.5 "Exit" "takes it off"
p -- a
a -- b
b -- c
p>a
a>b "17" purple
b>c "24" orange
```

Internet providers offer companies an "MPLS network" between branches. **MPLS** (multiprotocol label switching) puts a small **label** (a number) in front of the packet. The routers in the middle look only at the label: "number 24 in, number 31 out, through this port". They do not need to know the networks of the customers.

> **In plain words:** in the sorting centre, a parcel gets a sticker with "lane 24". Nobody reads the address again until the last station.

| Word | Meaning |
| --- | --- |
| **PE**, **P**, **CE** | Provider edge: router at the edge of the provider. Provider: in its middle. Customer edge: at the customer |
| **LSP** (label switched path) | The way that the labels make |
| **push**, **swap**, **pop** | Put a label on, exchange it, take it off. Often the **last but one** router takes it off (*penultimate hop popping*), so that the last one has less work |
| **L3VPN** | MPLS + VRF + BGP: each customer separate |
| **L2VPN** | The provider carries only Ethernet frames, like a very long cable or a switch. **You** do the routing between your routers |

**Traceroute through such a network shows one big jump.** The provider can decide not to copy the TTL of your packet into the label. Then the routers in the middle never say "time exceeded", and the whole core looks like **one** hop. The delay of all hidden lines appears at the exit. If something is lost inside, only the provider can find the place.

**Your voice class inside MPLS:** the label has only 3 bits for the class (**Traffic Class**, earlier EXP), so 8 values. The first router of the provider translates your DSCP into it. So agree in the contract: which of your classes becomes which of theirs, and how much of each may you send?

The labels are given out by a small protocol, **LDP**: one label for each route in the table. The way must lead without a gap to exactly the `/32` loopback of the last PE. If somebody summarises these loopbacks in the middle, the way ends too early, at a router that does not know the inner label. So **never summarise the loopbacks of the PE routers**.

**A trap after a repair:** OSPF has the cable back at once, but LDP needs some seconds longer for the labels. In this gap, VPN traffic would fall into a hole. **LDP-IGP synchronisation** helps: OSPF gives the cable the highest cost until the labels are there.

**The new way without LDP: segment routing.** OSPF or IS-IS tells the labels itself. Each router has a fixed number (*node segment*), which means "the shortest way to me". The first router can also write a **list** of such numbers on the packet: first to R4, then to R9. The routers in the middle need not know anything about this way.

**L3VPN or L2VPN?** With L3, your router tells its networks to the PE of the provider, and he does the rest. Good for many places and little own work. With L2, you keep everything in your hand, and you also have all the work.

**How does L3VPN keep customers apart**, when all use 10.0.0.0/8?

- **RD** (route distinguisher): a number in front of the network. `65000:1:10.0.0.0/24` and `65000:2:10.0.0.0/24` are now different entries in BGP.
- **RT** (route target): a mark that says **into which VRF** a route may go. RED exports with 65000:1 and imports 65000:1.
- **Two labels** on each packet: the outer one leads to the right exit router, the inner one tells it the customer.
  Each label needs 4 bytes. So for a customer packet of 1500 bytes with two labels, the lines in the core need an MPLS MTU of at least **1508**.

MPLS separates, but does **not encrypt**. It sits between layer 2 and 3 ("layer 2.5").

### SDN: the brain comes out of the box

Each network device has two parts, and there is a third one:

| Plane | Task | Example |
| --- | --- | --- |
| **Data plane** | Pass on packets, very fast | Chip, table |
| **Control plane** | Decide where to | OSPF, ARP, spanning tree |
| **Management plane** | Be operated | SSH, SNMP, API |

Normally each device decides for itself. **SDN** (software-defined networking) puts the control into a **controller** that sees everything:

```mermaid
flowchart TB
  apps["Programs: monitoring, automation"] -->|"northbound: REST, JSON"| ctrl["Controller"]
  ctrl -->|"southbound: NETCONF, RESTCONF,<br/>OpenFlow, CLI"| s1["Switch"]
  ctrl --> s2["Switch"]
  ctrl --> s3["Router"]
```

- **Northbound:** upwards, to programs and people. Mostly a REST interface.
- **Southbound:** downwards, to the devices.
- **Examples:** Cisco Catalyst Center (campus), ACI (data centre), Meraki (from the cloud), VMware NSX, wireless controllers.
- **Cisco SD-Access:** a **fabric** from an underlay (IS-IS) and an overlay with VXLAN, plus LISP as the control plane (a directory that answers: "behind which switch is this address now?").

If the controller fails: in most products, the devices have their own tables and go on with the last state. Only changes are not possible. In the pure OpenFlow model, a switch **asks** the controller about each new conversation: old ones go on, new ones do not.

**How many controllers?** Several work together and decide by **majority** (**quorum**). Of 3, two must live. Of 4, three. Of 5, three. So a fourth one brings nothing: both 3 and 4 survive only **one** loss. Take an odd number. Without a majority, no change is accepted.

## On Cisco devices

GRE:

```text
interface Tunnel0
 ip address 10.255.0.1 255.255.255.252
 tunnel source GigabitEthernet0/0
 tunnel destination 198.51.100.1
 ip mtu 1400
 ip tcp adjust-mss 1360
ip route 10.2.0.0 255.255.255.0 10.255.0.2
```

GRE is the default mode. `ip mtu` and `adjust-mss` leave space, also for IPsec. `show interfaces Tunnel0`: `Tunnel source`, `destination`, `Tunnel protocol/transport GRE/IP`. The tunnel is `up` as soon as there is a **route** to the destination, even if nobody answers. `keepalive 10 3` in the tunnel checks for real.

**The tunnel is `up`, but `line protocol is down`?** Two causes: the source port is down or has no address. Or there is no route to the destination: `show ip route 198.51.100.1`.

**IPv6 through an IPv4 network** (typical form, not run by us):

```text
interface Tunnel6
 ipv6 address 2001:db8:ff::1/64
 tunnel source GigabitEthernet0/0
 tunnel destination 198.51.100.1
 tunnel mode ipv6ip
```

Inside the tunnel is IPv6, and the two ends are normal IPv4 addresses. The last line says: pack IPv6 directly into IPv4, without GRE.

## Worked example

**Problem:** "Between the data centres, `ping` works in the red network. SSH hangs after the login, web pages never finish."

1. Small works, big does not: **MTU**.
2. On red1: `ip link show eth0`: MTU 1500. The overlay costs 50: 1550 bytes would have to go through the underlay with 1500.
3. Proof: `ping -M do -s 1472 172.16.0.2`: no answer. `-s 1422` (1450 minus 28): answer.
4. Why does nobody report it? Between red1 and red2 there is **no router** for the inner packet, only a "switch". A normal switch cannot send an ICMP message, it throws the frame away in silence. (Linux helps out: its VXLAN interface sends a message in the name of the other side, see step 6 of the lab. Don't count on that with other devices.)
5. **Two solutions:** 1450 on all machines (clouds give it by DHCP), or the underlay to at least 1550, better 9000, **on every router of the way**.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

1. `sudo ./35-tunnels-and-overlays/setup.sh`
2. In a second terminal, listen in the middle: `on core tcpdump -ni c1`.
3. **GRE:** `on a1 curl http://10.2.0.10/`, `on a1 traceroute -n 10.2.0.10`, `on a1 tracepath -n 10.2.0.10`.
4. **VXLAN:** `on red1 curl http://172.16.0.2/` and `on blue1 curl http://172.16.0.2/`. The same address, different answers. Find both VNIs in tcpdump.
5. `on r1 bridge fdb show dev vxlan100`
6. **MTU:** `on red1 ping -c 1 -M do -s 1422 172.16.0.2`: works (1422 + 28 = 1450). Then `-s 1423`: `Message too long`. red1 itself refuses, because our setup has already set its MTU to 1450.

   Now make the fault: `on red1 ip link set eth0 mtu 1500`, the same with red2, and again `-s 1423`:

   ```console
   PING 172.16.0.2 (172.16.0.2) 1423(1451) bytes of data.
   From 172.16.0.2 icmp_seq=1 Frag needed and DF set (mtu = 1450)
   ```

   red1 now thinks that 1500 is allowed. The message comes from the VXLAN interface of r1, although it pretends to be 172.16.0.2. A hardware switch would stay silent here.
7. **EVPN:** `sudo ./35-tunnels-and-overlays/evpn.sh`. After ten seconds: `on red1 ping -c 2 172.16.0.2`, then `sudo ./cli r1 -c 'show bgp l2vpn evpn'` and `sudo ./cli r1 -c 'show evpn mac vni 100'`.
8. `sudo ./35-tunnels-and-overlays/teardown.sh`

## Exercises

**Recall**

1. What are underlay and overlay?
2. Which UDP port does VXLAN use, which protocol number does GRE have?
3. What does a VTEP do?

**Apply**

4. Which inner MTU has GRE over a line with 1492 (PPPoE)?
5. Add a third customer "green" with VNI 300 on r1. Its port is called `green`. Write the commands.
6. In type 2 of EVPN: what stands in the brackets, and what in the line below?

**Troubleshoot**

7. The GRE interface on Cisco is `up/up`, but nothing goes through. How can this be?
8. Every minute: "tunnel up, tunnel down, recursive routing". What is wrong?
9. Two servers in the same VXLAN do not find each other. In the underlay, `ping` works between the VTEPs. Name three suspects.

**Design**

10. Two branches should run OSPF between each other through the internet, encrypted. What do you take?
11. When do you need a layer 2 connection between two data centres, and why should you avoid it?
12. A provider offers "MPLS, safe and private". What do you ask?

<details>
<summary>Solutions</summary>

1. The real network; the network that is packed into it.
2. 4789; 47.
3. Pack and unpack frames, and know which MAC is behind which other VTEP.
4. 1492 - 24 = 1468.
5. `ip link add br-green type bridge`, `ip link set br-green up`, `ip link set green master br-green` (the port of the customer), `ip link add vxlan300 type vxlan id 300 local 192.0.2.1 dstport 4789`, `ip link set vxlan300 master br-green up` (and the entry with `bridge fdb append` for the other side).
6. Type, Ethernet tag, length and MAC; below: the VTEP where it lives.
7. Without keepalive, it is up as soon as a route exists. On the way, protocol 47 can be blocked, or the other side is missing.
8. The route to the tunnel destination is learned through the tunnel. A static route for it in the underlay.
9. Different VNI, UDP 4789 blocked, missing entry for the other VTEP (or BGP down). Also MTU, if small packets work.
10. GRE over IPsec, or a route-based tunnel (VTI). WireGuard also works, with the multicast address in AllowedIPs.
11. For old clusters and for moving machines without a new address. Avoid: loops, broadcasts and faults spread over both. And split brain, if the line between the two breaks.
12. Is it encrypted? (No.) So encrypt yourself. Also: availability, bandwidth, who else is on it.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `setup.sh`, then `sudo ./35-tunnels-and-overlays/break.sh`.

**What the users report:** (1) red1 and red2 do not find each other. (2) blue1 and blue2 neither. (3) a1 does not reach b1, although r1 can ping the address 198.51.100.1. Three different causes.

<details>
<summary>Solution</summary>

1. **red:** `on core tcpdump -ni c1` shows **nothing** with VNI 100. r1 does not even send. `on r1 bridge fdb show dev vxlan100`: no line with `dst`. The VTEP does not know where to send. On both sides:

   ```text
   on r1 bridge fdb append 00:00:00:00:00:00 dev vxlan100 dst 198.51.100.1
   on r2 bridge fdb append 00:00:00:00:00:00 dev vxlan100 dst 192.0.2.1
   ```

2. **blue:** tcpdump shows questions with `vni 200` in one direction, and no answer. `on r2 ip -d link show vxlan200`: `vxlan id 201`. The other side throws away unknown numbers. Delete it and create it again with 200:

   ```text
   on r2 ip link del vxlan200
   on r2 ip link add vxlan200 type vxlan id 200 local 198.51.100.1 dstport 4789
   on r2 ip link set vxlan200 master br-blue up
   on r2 bridge fdb append 00:00:00:00:00:00 dev vxlan200 dst 192.0.2.1
   ```

3. **GRE:** `on core tcpdump -ni c1 proto 47`: packets come in. On `c2`: nothing. The router in the middle filters: `on core nft list ruleset` allows only TCP, UDP and ICMP. GRE is protocol 47, neither of them. In the lab: `on core nft flush ruleset`. In real life: ask the provider, or take a tunnel over UDP.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does VXLAN carry?
- Only IP packets
+ Whole Ethernet frames, inside UDP
- Only encrypted data
! So two places can share one subnet.

? How is the number called that separates the networks in VXLAN? Type the abbreviation.
~ vni
! 24 bits, about 16 million.

? Does GRE encrypt?
- Yes, with AES
+ No
- Only the header
! Put IPsec around it.

? Which MTU remains inside VXLAN, if the underlay has 1500? Type the number.
= 1450
! 50 bytes for the envelope.

? What does EVPN do?
+ It spreads MAC and IP addresses with BGP
- It encrypts VXLAN
- It replaces the underlay
! Less flooding, faster moves.

? A tunnel destination is learned through the tunnel itself. What happens?
- It becomes faster
+ Recursive routing, the tunnel goes up and down
- Nothing
! The way to the end must be in the underlay.

? Two customers use 10.0.0.0/24 on the same router. What separates them?
- A second default route
+ VRF
- NTP
! Each VRF has its own routing table.

? In SDN: which interface points from the controller to the programs above?
+ Northbound
- Southbound
- Eastbound
! Usually REST with JSON.

? Which plane decides which way a packet should take?
- Data plane
+ Control plane
- Management plane
! OSPF and BGP live there.

? What do routers in the middle of an MPLS network look at?
- The MAC address
- The destination IP address
+ The label
! They need not know the networks of the customers.
```

## Common mistakes

- **Searching in the overlay when the underlay is ill.** First: can the two VTEPs ping each other, with big packets?
- **Forgetting the MTU.** The most frequent fault of all tunnels.
- **Two overlays inside each other** (Kubernetes with VXLAN on cloud machines with VXLAN): 1500 - 50 - 50.
- **Believing that a tunnel is safe because it is a tunnel.**
- **Port 8472 or 4789:** Linux takes 8472 if you do not write `dstport 4789`, and some Kubernetes networks (Flannel) use it, too. Both sides must have the same.

## In production

- **Clouds:** the network of AWS, Azure and Google is an overlay. The tables are filled by a controller. That is why there are no broadcasts there.
- **Kubernetes:** Flannel and Calico pack pods into VXLAN or IPIP. The interface is called `flannel.1` or `vxlan.calico`.
- **Data centre standard today:** spine and leaf, BGP in the underlay, EVPN with VXLAN on top. See [network design](/networking/41-network-design/).
- **Geneve** (UDP 6081): a younger relative of VXLAN with space for additional fields. Used by OVN and AWS gateway load balancers.

## Oral questions

1. *What is an overlay, and why does everybody build one?* Strong answer: independent from the real network, many customers, same addresses, moving machines. ([Mental model](#mental-model))
2. *Follow an ARP request through VXLAN.* Strong answer: bridge, VTEP, unknown receiver, UDP 4789, VNI, learning. ([VXLAN](#vxlan-a-cable-for-layer-2-through-any-network))
3. *Why do big packets hang in a tunnel, and why does nobody report it?* Strong answer: overhead, no router inside, no ICMP. ([Worked example](#worked-example))
4. *What does EVPN add to VXLAN?* Strong answer: BGP, types 2, 3, 5, less flooding, moves. ([EVPN](#evpn-tell-instead-of-guess))
5. *Explain SDN with the three planes.* Strong answer: data, control, management, controller, north and south. ([SDN](#sdn-the-brain-comes-out-of-the-box))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `ip link add gre1 type gre local A remote B` | GRE tunnel |
| `ip link add vxlan100 type vxlan id 100 local A dstport 4789` | VXLAN |
| `bridge fdb show dev vxlan100` | Which MAC behind which VTEP |
| `bridge fdb append 00:00:00:00:00:00 dev vxlan100 dst B` | Unknown receivers to B |
| `ip -d link show IF` | Details: VNI, addresses |
| `tracepath -n HOST` | MTU of the way |
| `ip link add red type vrf table 10` | VRF |
| `show bgp l2vpn evpn`, `show evpn mac vni 100` | EVPN in FRR |

## Primary sources

- [RFC 7348: VXLAN](https://www.rfc-editor.org/rfc/rfc7348), [RFC 2784: GRE](https://www.rfc-editor.org/rfc/rfc2784), [RFC 7432: EVPN](https://www.rfc-editor.org/rfc/rfc7432), [RFC 3031: MPLS](https://www.rfc-editor.org/rfc/rfc3031)
- [Linux kernel: VXLAN](https://docs.kernel.org/networking/vxlan.html), [VRF](https://docs.kernel.org/networking/vrf.html)
- [FRR: EVPN](https://docs.frrouting.org/en/latest/evpn.html)

```next
You can lay a cable that does not exist, and you know why large packets get stuck in it.
Now it gets really strange. On **one** single server, forty small programs run, and each one believes that it is alone on its own computer, with its own network card. And all of them want port 80. How does that fit?
/networking/36-container-networking/ | Container networks
```
