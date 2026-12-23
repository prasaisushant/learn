---
title: Tunnels and overlay networks
description: GRE and IPIP, MTU in tunnels, VXLAN with VNI and VTEP, BGP EVPN, MPLS, VRF, and what software-defined networking means.
sidebar:
  label: Tunnels and overlays
  order: 35
---

*Tested on Ubuntu 26.04.1 LTS with kernel 7.0 and FRR. The Cisco parts come from the documentation of Cisco. We did not run them.*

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

And why GRE at all? It also carries **multicast**, and so OSPF, IPv6 and other protocols, which classic IPsec does not. **IPIP** (protocol 4) is even simpler: only IPv4 in IPv4. **DMVPN** at Cisco builds GRE tunnels between many branches automatically.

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

### VXLAN: a cable for layer 2 through any network

GRE carries IP packets. **VXLAN** (Virtual Extensible LAN) carries whole **Ethernet frames**. So two computers can be in the **same** subnet, although routers stand between them.

| Word | Meaning |
| --- | --- |
| **VNI** (VXLAN network identifier) | The number of the network. 24 bits: **16 million**, instead of 4094 VLANs |
| **VTEP** (VXLAN tunnel end point) | The device that packs and unpacks: a switch, or the kernel of a server |
| **UDP 4789** | The port |

```console
IP 192.0.2.1.34518 > 198.51.100.1.4789: VXLAN, flags [I] (0x08), vni 100
ARP, Request who-has 172.16.0.2 tell 172.16.0.1, length 28
IP 198.51.100.1.34518 > 192.0.2.1.4789: VXLAN, flags [I] (0x08), vni 100
ARP, Reply 172.16.0.2 is-at 02:00:00:00:00:0b, length 28
```

Even **ARP** goes through: red1 asks who has 172.16.0.2, and the answer comes from the other data centre. Outer line: VTEP to VTEP, `flags [I]` = "the VNI is valid", number 100 = red. Blue has 200. That is why the same addresses do not disturb each other.

The source port (34518) is calculated from the inner packet, so that routers with several equal ways can spread the connections.

**On Linux:**

```console
$ sudo ip link add vxlan100 type vxlan id 100 local 192.0.2.1 dstport 4789
$ sudo ip link set vxlan100 master br-red up
$ sudo bridge fdb append 00:00:00:00:00:00 dev vxlan100 dst 198.51.100.1
```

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

(Shortened.) It is a BGP table as on [page 17](/networking/17-bgp/), but the "networks" are different:

| Type | Says |
| --- | --- |
| **2** | A MAC address (also with IP) lives at me. `[48]` = length of the MAC in bits, then the MAC |
| **3** | I am a VTEP and take part in this network |
| **5** | An IP network is behind me |

Next line: the VTEP. `RT:65000:100` (route target): belongs to VNI 100. `ET:8`: encapsulation 8 = VXLAN.

```console
r1# show evpn mac vni 100
MAC               Type   Flags Intf/Remote ES/VTEP            VLAN  Seq #'s
02:00:00:00:00:09 local        red                                  0/0
02:00:00:00:00:0b remote       198.51.100.1                         0/0
```

One MAC is at my own port `red`, one is remote. `Seq` counts how often a MAC has moved: when a virtual machine moves to another server, the higher number wins.

Connecting two data centres in this way is called **DCI** (data center interconnect).

### VRF: many routers in one

A **VRF** (virtual routing and forwarding) is an own routing table for a group of interfaces. So one router can serve customer A and customer B, both with 10.0.0.0/24. It is for layer 3 what a VLAN is for layer 2.

```console
$ sudo ip link add red type vrf table 10
$ sudo ip link set red up
$ sudo ip link set eth1 master red
$ ip route show vrf red
```

On Cisco: `vrf definition RED`, on the interface `vrf forwarding RED` (**this deletes its IP address, enter it again**), `show ip route vrf RED`, `ping vrf RED 10.0.0.1`. Often management has an own VRF. Used only on one device without MPLS, it is called VRF-lite.

### MPLS: labels instead of addresses

Internet providers offer companies an "MPLS network" between branches. **MPLS** (multiprotocol label switching) puts a small **label** (a number) in front of the packet. The routers in the middle look only at the label: "number 24 in, number 31 out, through this port". They do not need to know the networks of the customers.

> **In plain words:** in the sorting centre, a parcel gets a sticker with "lane 24". Nobody reads the address again until the last station.

| Word | Meaning |
| --- | --- |
| **PE**, **P**, **CE** | Router at the edge of the provider, in its middle, at the customer |
| **LSP** | The way of the labels |
| **L3VPN** | MPLS + VRF + BGP: each customer separate |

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
- **Cisco SD-Access:** a **fabric** from an underlay (IS-IS) and an overlay with VXLAN, plus LISP as the control plane.

If the controller fails, the devices usually go on with the last state. But changes are not possible.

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

## Worked example

**Problem:** "Between the data centres, `ping` works in the red network. SSH hangs after the login, web pages never finish."

1. Small works, big does not: **MTU**.
2. On red1: `ip link show eth0`: MTU 1500. The overlay costs 50: 1550 bytes would have to go through the underlay with 1500.
3. Proof: `ping -M do -s 1472 172.16.0.2`: no answer. `-s 1422` (1450 minus 28): answer.
4. Why does nobody report it? Between red1 and red2 there is **no router** for the inner packet, only a "switch". A switch cannot send an ICMP message. So path MTU discovery does not work here.
5. **Two solutions:** 1450 on all machines (clouds give it by DHCP), or the underlay to at least 1550, better 9000, **on every router of the way**.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

1. `sudo ./35-tunnels-and-overlays/setup.sh`
2. In a second terminal, listen in the middle: `on core tcpdump -ni c1`.
3. **GRE:** `on a1 curl http://10.2.0.10/`, `on a1 traceroute -n 10.2.0.10`, `on a1 tracepath -n 10.2.0.10`.
4. **VXLAN:** `on red1 curl http://172.16.0.2/` and `on blue1 curl http://172.16.0.2/`. The same address, different answers. Find both VNIs in tcpdump.
5. `on r1 bridge fdb show dev vxlan100`
6. **MTU:** `on red1 ping -c 1 -M do -s 1422 172.16.0.2`, then `-s 1423`.
7. **EVPN:** `sudo ./35-tunnels-and-overlays/evpn.sh`. After ten seconds: `on red1 ping -c 2 172.16.0.2`, then `sudo ./cli r1 -c 'show bgp l2vpn evpn'` and `sudo ./cli r1 -c 'show evpn mac vni 100'`.
8. `sudo ./35-tunnels-and-overlays/teardown.sh`

## Exercises

**Recall**

1. What are underlay and overlay?
2. Which UDP port does VXLAN use, which protocol number does GRE have?
3. What does a VTEP do?

**Apply**

4. Which inner MTU has GRE over a line with 1492 (PPPoE)?
5. Add a third customer "green" with VNI 300 on r1. Write the four commands.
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
5. `ip link add br-green type bridge`, `ip link set br-green up`, `ip link add vxlan300 type vxlan id 300 local 192.0.2.1 dstport 4789`, `ip link set vxlan300 master br-green up` (and the entry with `bridge fdb append` for the other side).
6. Type, Ethernet tag, length and MAC; below: the VTEP where it lives.
7. Without keepalive, it is up as soon as a route exists. On the way, protocol 47 can be blocked, or the other side is missing.
8. The route to the tunnel destination is learned through the tunnel. A static route for it in the underlay.
9. Different VNI, UDP 4789 blocked, missing entry for the other VTEP (or BGP down). Also MTU, if small packets work.
10. GRE over IPsec, or a route-based tunnel (VTI). WireGuard also works, with the multicast address in AllowedIPs.
11. For old clusters and for moving machines without a new address. Avoid: loops, broadcasts and faults spread over both.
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
- **Port 8472 or 4789:** old Linux systems and some Kubernetes networks use 8472.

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
