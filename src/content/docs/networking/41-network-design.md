---
title: Network design
description: Topologies, three-tier and collapsed core, spine and leaf, WAN types, SD-WAN, availability numbers, redundancy, and a design from requirement to address plan.
sidebar:
  label: Network design
  order: 40
---

*The calculations were checked by hand. The Cisco parts come from the documentation of Cisco. We did not run them.*

```story
The new building has everything twice: two lines to the internet, two routers, two switches. "Nothing can happen to us," says the architect.
You follow the two lines with your finger on the plan. They come into the house through **the same hole** in the wall. One excavator is enough.
```

```guess
? Which question comes **first** when you plan a network?
- Which switch is the best one?
+ What must it be able to do, and what may a failure cost?
- How many cables?
! Beginners begin with devices. Professionals begin with questions. The devices come at the end, nearly by themselves.
```

## The basics first

### A network looks like a city

In a city, there are small streets in front of the houses, larger roads that collect the traffic, and a motorway. Nobody builds a garage directly at the motorway.

```scene
title Three levels
c router 50,0 "Core" "the motorway" orange
d1 switch 18,1.1 "Distribution" "main road"
d2 switch 82,1.1 "Distribution" "main road"
a1 switch 0,2.3 "Access"
a2 switch 33,2.3 "Access"
a3 switch 67,2.3 "Access"
a4 switch 100,2.3 "Access"
c -- d1
c -- d2
d1 -- a1
d1 -- a2
d2 -- a3
d2 -- a4
```

- **Access:** here the PCs, phones and access points are plugged in. One on each floor.
- **Distribution:** collects the floors. Here live the rules: who may talk with whom?
- **Core:** connects everything, as fast as possible, without thinking much.

In a small house, distribution and core are the same device. This is called a **collapsed core**.

### Look for the one thing

> What happens if exactly **this** thing fails?

Put your finger on every device and every cable of the plan, and ask this question. If the answer is "everything stops", you have found a **single point of failure**.

```scene
title Find the single point of failure
i1 internet 0,0 "Line 1"
i2 internet 0,1.4 "Line 2"
r1 router 38,0 "Router 1"
r2 router 38,1.4 "Router 2"
s switch 72,0.7 "One switch" "here!" red
p laptop 100,0.7 "All PCs"
i1 -- r1
i2 -- r2
r1 -- s
r2 -- s
s -- p
```

Two lines, two routers, and in the middle one single switch. The money for the rest was spent for nothing.

And do not forget what is not on the plan: the same power socket, the same hole in the wall, the same person who knows the password.

### What does "always" cost?

"It must always work" is not a plan. Always is infinitely expensive. So we count in **nines**:

```bars
title How long may it be down in a year?
99 % | 100 | 3.7 days | red
99.9 % | 24 | 8.8 hours | orange
99.99 % | 4 | 53 minutes | blue
99.999 % | 1 | 5 minutes | green
```

Each further nine costs about ten times as much. So ask Mira: "What does an hour without the shop cost?" With this number, everything else can be decided.

```guess
? The café with three tables: does it need two of everything?
- Yes, safety first
+ No. A spare router in the cupboard and a mobile phone as a second line are enough
! Good design is not the most expensive one. It fits the damage that a failure would cause.
```

### Leave room

A city plans free plots. You should, too: 20 to 50% free sockets, one empty pipe in the wall, and address blocks with space between them. In concrete, "later" is very expensive.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Network operations](/networking/42-network-operations/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

Anybody can connect two switches. But a network for 400 people that is easy to extend, does not fail when one cable breaks, and can be understood by somebody else in three years: this needs a plan.

Bad networks are rarely built on purpose. They **grow**: here one more switch, there one more cable, because it was urgent. Good design means that growing is part of the plan.

## Objectives

After this page you can:

- name and compare the topologies
- explain three-tier, collapsed core and spine-leaf
- choose WAN connections, and explain SD-WAN
- calculate availability and find single points of failure
- plan a small company network from the questions to the address plan

## Prerequisites

- [Subnetting](/networking/04-subnetting/), [VLANs](/networking/11-vlans/), [loops and bundles](/networking/12-loops-and-bundles/)
- [Routing](/networking/14-routing/), [gateway redundancy](/networking/16-gateway-redundancy/)
- [Network defence](/networking/32-network-defence/)

## Mental model

A **city plan**. Small streets in front of the houses (access), main roads that collect them (distribution), the motorway (core). Nobody builds his garage directly at the motorway. If a main road is closed, there is a second one. And there are free plots, because the city will grow.

```mermaid
flowchart TB
  wan["Internet, WAN"] --- c1["Core 1"]
  wan --- c2["Core 2"]
  c1 --- c2
  c1 --- d1["Distribution 1"]
  c1 --- d2["Distribution 2"]
  c2 --- d1
  c2 --- d2
  d1 --- d2
  d1 --- a1["Access: floor 1"]
  d2 --- a1
  d1 --- a2["Access: floor 2"]
  d2 --- a2
```

## In depth

### Topologies

| Form | Picture | Good | Bad |
| --- | --- | --- | --- |
| **Point-to-point** | A to B | Simple | Only two |
| **Star**, hub and spoke | Everybody to one centre | One broken cable = one device | The centre must not fail |
| **Full mesh** | Everybody with everybody | Very safe | Many cables: n(n-1)/2 |
| **Partial mesh** | The important ones several times | Compromise | Needs a plan |
| **Ring** | In a circle | One break: the other way round | Two breaks: divided |
| **Bus** | All at one cable | (Old coaxial Ethernet) | One break stops all |
| **Hybrid** | Mixed | The real life | |

**Physical and logical** can be different: cables form a star, but all devices are in one broadcast domain as on a bus. Draw both.

**Kinds by size:** **PAN** (around you: Bluetooth), **LAN** (building), **WLAN** (wireless), **CAN** (campus), **MAN** (city), **WAN** (country, world), **SAN** (storage network).

### Three-tier and collapsed core

| Layer | Task | Has |
| --- | --- | --- |
| **Access** | Here the devices plug in | Many ports, PoE, VLANs, port security, 802.1X, PortFast |
| **Distribution** | Collects the access switches | **Routing between VLANs**, HSRP, ACLs, summaries |
| **Core** | Only fast from one to the other | Fast ports, no filters, nothing complicated |

**A video recorder belongs beside its cameras,** at the same site. Otherwise all pictures run day and night over the line between the places, and through the firewall.

**Collapsed core** (two-tier): core and distribution are the same two devices. The right choice for one building.

**Layer 2 or layer 3 to the access?** Traditionally, VLANs go up to the distribution, and spanning tree blocks half of the cables. The modern way: **routing already at the access switch**. No spanning tree between the switches, all cables are used, faults stay on one floor. The price: a VLAN cannot be stretched over several floors.

**What does routing at the access cost?** Every access switch must be able to route, sometimes with a more expensive licence. And you need more subnets. You win: all cables are used (ECMP), a fast change after a fault, and no HSRP for the PCs.

**The boundary of the VLANs** should be small: one or two VLANs per floor, not one VLAN over the whole house.

### Spine and leaf: the data centre

In an office, traffic goes up and down (**north-south**). In a data centre, servers talk mostly to each other (**east-west**). Why has this grown so much? One web page today is made by twenty small services on twenty virtual machines, and they all ask each other. For this, there is **spine-leaf**:

```mermaid
flowchart TB
  s1["Spine 1"] --- l1["Leaf 1"]
  s1 --- l2["Leaf 2"]
  s1 --- l3["Leaf 3"]
  s2["Spine 2"] --- l1
  s2 --- l2
  s2 --- l3
  l1 --- r1["Servers"]
  l2 --- r2["Servers"]
  l3 --- r3["Servers,<br/>way out"]
```

- **Every leaf is connected with every spine.** Leaves not with each other, spines not with each other.
- Servers hang only at the leaves (often called top of rack).
- From server to server, it is **always the same length**: leaf, spine, leaf.
- **All** ways are used at the same time (ECMP), mostly with BGP. No spanning tree.
- **More space?** Add a leaf. **More speed?** Add a spine.
- For common VLANs over all racks: [VXLAN with EVPN](/networking/35-tunnels-and-overlays/) on top.

**Oversubscription:** a leaf with 48 × 25 Gbit/s down (1200) and 6 × 100 up (600) has 2:1. In offices 20:1 is normal, for storage 1:1.

**Read the data sheet of a switch:** the **switching capacity** should be the sum of all ports × 2, because each port sends and receives. The **forwarding rate** should be 1.488 million packets per second for each Gbit/s. Example with 48 × 1 and 4 × 10 Gbit/s: 88 Gbit/s of ports, so 176 Gbit/s and 131 million packets. If both numbers are reached, the switch is **non-blocking**: all ports can work at full speed at the same time.

### Small office, home office (SOHO)

One box is everything: router, switch, access point, firewall, DHCP. Good enough for 10 people. From about 20 on: separate devices, guests in an own VLAN, a second internet line (LTE as a reserve).

**Cloud-managed** (Meraki and others): the devices get their configuration from the internet, new ones are only plugged in (**zero-touch provisioning**). In **on-premises** designs, everything is in your own house, and works without the internet, but you must look after it.

**The internet is gone. Are the cloud switches dead?** No. They go on working with their last configuration. Only changing and watching from the cloud is impossible until the line is back.

### WAN: between the places

| Kind | Good | Bad |
| --- | --- | --- |
| **Leased line**, Ethernet line | Guaranteed, private | Expensive |
| **Dark fibre** | You rent the bare glass. Your own optics, so you choose the speed and change it when you want | You must watch and repair your side yourself. Not available everywhere |
| **MPLS** L3VPN | Any place with any place, QoS, contract | Expensive, slow to order, not encrypted |
| **Internet + VPN** | Cheap, everywhere, fast | No guarantee |
| **LTE/5G** | In a day, good reserve | Changing quality, volume |
| **Satellite** | Everywhere. Low orbit about 40 ms, geostationary **over 500 ms** | Weather |
| **Direct Connect** | Into the [cloud](/networking/38-cloud-networking/) | Only there |

**Dark or lit?** With **dark** fibre, no light comes from the provider: you bring it. With a **lit** service, his devices stand at both ends, he watches them, and he sells you a fixed bandwidth with a contract. More speed is then a new order.

Connection to the provider:

| | Lines | Providers |
| --- | --- | --- |
| **Single-homed** | 1 | 1 |
| **Dual-homed** | 2 | 1 |
| **Multihomed** | 1 each | 2 or more |
| **Dual multihomed** | 2 each | 2 or more |

**Check that the two lines really are independent.** Two providers often share the same duct in the street. One excavator, and both are gone.

**"The bank always throws me out."** With two internet lines, a router often divides the connections among both. So one user appears with **two** public addresses, and some pages see this as a theft of the login. The cure: each computer always uses the same line (persistence by sender), or a rule sends this traffic over one line.

**What do you demand in writing?** Maps of both ways. Different ducts, different entries into your house, different exchanges. Ask also: does provider B only rent the line of provider A? Put it into the contract, not only into a mail.

**"The page thinks that we are in another country."** After you get new public addresses, the lists of places on the internet may still show the old owner. Your routing is fine. Ask the provider and the makers of these lists to correct it.

### SD-WAN

Each branch gets a box with several cheap lines. A **controller** gives the rules. The boxes build encrypted tunnels between each other and measure all the time.

- **Application-aware:** voice over the line with the smallest delay, backup over the cheapest.
- **The same packet twice:** for voice, the box can send each packet over **two** lines. If one is lost, the other one arrives. If both lines lose 1 %, only about 0.01 % are missing (as long as the faults have nothing to do with each other). The price is double the bandwidth.
- **Zero-touch provisioning:** the box is sent by post, somebody plugs it in, it gets everything itself.
- **Transport-agnostic:** fibre, DSL, LTE, MPLS: does not matter.
- **Central policy:** one rule, 200 branches.
- **Local breakout:** traffic for the cloud goes directly out, not first to headquarters. The box must decide this at the **first** packet, because a running connection cannot change its public address. So it uses lists of the addresses of known services, or remembers the DNS answer that came just before.

Cisco Catalyst SD-WAN has the parts: **Manager** (operation), **Controller** (control plane), **Validator** (lets devices in), **edge** routers.

### Availability

| Availability | Down per year |
| --- | --- |
| 99 % | 3.7 days |
| 99.9 % | 8.8 hours |
| **99.99 %** | **53 minutes** |
| 99.999 % ("five nines") | 5 minutes |

**One after the other: multiply.** Router 99.9 % and switch 99.9 % and line 99.5 %: 0.999 × 0.999 × 0.995 = **99.3 %**. Every part makes it worse.

**Side by side: multiply the failures.** Two lines with 99.5 %: 0.005 × 0.005 = 0.000025, so **99.9975 %**, **if they fail independently**.

**Single point of failure (SPOF):** walk along the way with your finger and ask at each part: "and if this one dies?" Device, cable, power supply, fuse, provider, duct, **person** who alone knows the password.

- **Active-passive:** the second one waits. Simple, half of the money sleeps.
- **Active-active:** both work. More power, but: **if one fails, the other must carry everything.** So never load both over 50 %.
- **Redundancy that was never tested is not redundancy.** Pull the plug, once a year, on purpose.

**Failure domain** means: who is hit if this **one** thing fails? If an access switch dies, its 40 users. If one VLAN stretches over 30 switches and gets a loop, **all 30**. So make these areas small. A router between them is a border that a loop cannot cross.

**The circle that shows itself only after a power cut.** DNS, DHCP and the login server are virtual machines on **one** host. But the host needs DNS and the login server before you can manage it. So nothing starts. Prepare: a second server on other hardware, a local emergency user, the most important IP addresses on paper, a way in without the network, and a written order for the start.

### Design from the questions

1. **Ask:** how many people and devices? Which applications? What may fail, for how long, what does it cost? Growth in five years? Money? Rules?
2. **Logical:** groups, VLANs, addresses, routing, firewall zones.
3. **Physical:** rooms, cables, number of ports, PoE budget, wireless plan.
4. **Safety, monitoring, documentation:** from the start.
5. **Test** with a few people, then all.

**The example: a company with 180 people on three floors, one server room.**

*Devices:* per floor 60 people, 60 phones, 15 others, 5 access points. The pc is plugged in behind the phone. Ports: 60 + 15 + 5 = 80, plus 20 % reserve = 96: **two switches with 48 ports per floor**, as a stack.

*Uplinks:* two fibres per floor, 10 Gbit/s, to two core switches (collapsed core), as a bundle.

*PoE:* 60 phones × 7 W + 5 APs × 25 W = 545 W per floor. Check the budget of the two switches (for example 740 W each).

*Addresses:* 10.40.0.0/16 for this place. The third number says floor and group:

| VLAN | Name | Floor 1 | Floor 2 | Floor 3 |
| --- | --- | --- | --- | --- |
| 1x | Computers | 10.40.11.0/24 | 10.40.12.0/24 | 10.40.13.0/24 |
| 2x | Phones | 10.40.21.0/24 | 10.40.22.0/24 | 10.40.23.0/24 |
| 3x | Printers, cameras | 10.40.31.0/24 | 10.40.32.0/24 | 10.40.33.0/24 |
| 40 | Wireless | 10.40.40.0/23 | same | same |
| 50 | Guests | 10.40.50.0/23 | same | same |
| 60 | Servers | 10.40.60.0/24 | | |
| 99 | Management | 10.40.99.0/24 | | |

*Why is the wireless the same on all floors*, when we said "one VLAN per floor"? People **walk** with their devices. In one VLAN, the address stays, and the call does not break. The price is a bigger network for broadcasts. Usual remedy: the access points send everything in a tunnel to the controller. Then the VLAN exists only there, and not on every switch.

*Rules:* printers only from computers; guests only to the internet; management only from the jump box.

*Internet:* fibre 1 Gbit/s, LTE as a reserve, two firewalls active-passive.

*Always the same:* gateway `.1`, DHCP from `.50`, the lower ones for fixed devices. The next place gets 10.41.0.0/16 **with the same pattern**. To the outside, one summary: 10.40.0.0/16.

## Worked example

**Problem:** "We have two of everything, and still the whole company was offline for an hour."

1. Two core switches, two firewalls, two internet lines. On paper: perfect.
2. The timeline: 14:02 power failure in the server room. Both core switches off.
3. Both had two power supplies. All four plugs were in **the same** power strip, at one fuse.
4. The second finding: the DHCP server had also been there. The computers upstairs lost nothing, but whoever came new got no address.
5. **Repair:** two separate power circuits (**A and B feed**), each with an own battery (**UPS**, bridges a power cut, see [the next page](/networking/42-network-operations/)); second DHCP server in another place.
6. **Lesson:** draw a plan not only for the data but also for the power. And test: switch off one fuse on a Saturday.

## Demo lab

Take the lab of [gateway redundancy](/networking/16-gateway-redundancy/): it is a small collapsed core.

1. `sudo ./16-gateway-redundancy/setup.sh`
2. Draw it: devices, interfaces, addresses. First the physical picture, then the logical one.
3. Let a ping run from the client to the outside.
4. Take away one part after the other with `sudo ip -n NODE link set IF down`, and bring it back: a cable to the switch, a router, the switch itself. The names: r1 and r2 have `lan` and `wan`, sw1 has `port1` to `port4`, sw2 `port1` to `port3`. For a whole router, take down both of its interfaces. For a whole switch: `sudo ip -n sw1 link set br0 down`. Write a table: part, downtime in seconds, or "SPOF".
5. Which one has no replacement? What would it cost to double it?
6. `sudo ./16-gateway-redundancy/teardown.sh`

## Exercises

**Recall**

1. What are the tasks of access, distribution and core?
2. How long is the way between two servers in spine-leaf?
3. What is the difference between dual-homed and multihomed?

**Apply**

4. How many cables does a full mesh of 7 routers need?
5. Router 99.95 %, line 99.9 %, one after the other. Availability? And with two such ways side by side?
6. A leaf with 48 × 10 Gbit/s down and 4 × 40 up: which oversubscription?

**Troubleshoot**

7. Two firewalls active-active, both at 70 %. One fails, and everything becomes slow. Why?
8. New VLANs over all floors, and since then small loops on floor 3 stop the whole house. What was the design mistake?
9. A company has SD-WAN with DSL and cable at each branch. On Tuesday, both fail everywhere at the same time. What could it be?

**Design**

10. Which topology for (a) 5 bank branches and one headquarters, (b) 3 data centres, (c) 200 servers?
11. An office with 25 people. Draw the network with devices, VLANs and addresses.
12. The boss wants "100 % availability". What do you answer?

<details>
<summary>Solutions</summary>

1. Plug in devices; collect, route, filter; transport quickly.
2. Always leaf, spine, leaf.
3. Two lines to one provider; to two different ones.
4. 7 × 6 / 2 = 21.
5. 0.9995 × 0.999 = 99.85 %. Side by side: 0.0015² = 0.00000225, so 99.9998 % if independent.
6. 480 : 160 = 3 : 1.
7. The rest must carry 140 %. Never plan over 50 %.
8. VLANs stretched over the whole house: one big broadcast domain. VLANs per floor, routing in between.
9. Something common: the controller, a wrong central rule, an expired certificate, or the headquarters through which all traffic goes.
10. (a) Hub and spoke, or SD-WAN, (b) full mesh, (c) spine-leaf.
11. For example: firewall with two lines, one switch with 48 ports PoE, 2 APs. VLANs 10 staff /24, 20 phones /24, 30 printers /24, 50 guests /24, 99 management /24, all from 10.60.0.0/16.
12. It does not exist. What does an hour of failure cost? Then we calculate which "nine" is worth it.

</details>

## Break-fix scenario

Time limit: 15 minutes, on paper. Find **six** weak points in this design.

> 120 people, two floors. One VLAN for everything, 192.168.1.0/24, fixed addresses in an Excel file. On each floor three small switches, one behind the other (each at the previous one). One router with one internet line, in the kitchen beside the coffee machine. The wireless password hangs on the wall, guests use it too. The backup goes to a disk beside the server.

<details>
<summary>Solution</summary>

1. 254 addresses for 120 people with phones and laptops: too small.
2. One VLAN: no separation of guests, phones, cameras; one loop stops all.
3. Fixed addresses by hand: duplicates. DHCP with reservations.
4. Switches in a chain (daisy chain): if the first dies, the others are off; everything goes through one cable. Better: a star to two core switches.
5. One router, one line: SPOF. And the kitchen: water, heat, everybody can touch it.
6. Guests in the internal network, one common password that never changes: guest VLAN, WPA3 or 802.1X.
7. (And) backup in the same place: fire, theft, ransomware.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? In which layer are the devices of the users plugged in?
+ Access
- Distribution
- Core
! There are also PoE, port security and PortFast.

? What is a collapsed core?
- A broken core switch
+ Core and distribution in the same devices
- A network without a core
! The normal case for one building.

? In spine-leaf: where are the servers connected?
- To the spines
+ To the leaves
- To both
! And each leaf to each spine.

? How many connections does a full mesh of 6 devices have? Type the number.
= 15
! 6 × 5 / 2.

? 99.99 % availability means about how much downtime per year?
- 5 minutes
+ 53 minutes
- 9 hours
! Four nines.

? How do you call a part whose failure stops everything? Type the abbreviation or the three words.
~ spof
~ single point of failure
! Look also at power and people.

? What does "application-aware" mean in SD-WAN?
+ It chooses the line according to the program
- It only allows certain programs
- It writes programs
! Voice over the best line, backup over the cheapest.

? Two lines to two different providers. What is this called?
- Single-homed
- Dual-homed
+ Multihomed
! Dual-homed = two lines to one provider.

? Which traffic is typical in a data centre?
- North-south only
+ East-west: server to server
- Only broadcast
! That is why spine-leaf was invented.

? Two active-active firewalls. What is the highest sensible load for each?
- 90 %
+ 50 %
- 100 %
! One must be able to carry both.
```

## Common mistakes

- **Planning only for today.** 20 to 30 % free ports, addresses and power.
- **Redundancy in the same rack, on the same fuse, in the same duct.**
- **Too clever.** If only one person understands it, that person is a SPOF.
- **Stretching VLANs** because somebody wants to keep an address.
- **Forgetting the wireless plan.** Access points are placed after measuring, not by feeling.

## In production

- **Templates:** each floor and each branch looks the same. Then one configuration for all is enough.
- **Naming:** `fra-2-acc-01` = Frankfurt, floor 2, access, first.
- **Reviews:** show the plan to a colleague and ask: "break it."
- **Costs:** devices are only a part: contracts, power, space, licences, people.

## Oral questions

1. *Design the network for 200 people in one building.* Strong answer: questions first, collapsed core, stacks, VLAN per floor and group, address pattern, reserve, safety. ([Design from the questions](#design-from-the-questions))
2. *Why spine-leaf and not three-tier in the data centre?* Strong answer: east-west, equal length, ECMP, growth. ([Spine and leaf](#spine-and-leaf-the-data-centre))
3. *How do you raise availability from 99.5 to 99.99 %?* Strong answer: calculation, independent ways, tests, cost. ([Availability](#availability))
4. *MPLS or SD-WAN over the internet?* Strong answer: guarantee, price, time, encryption, mixture. ([SD-WAN](#sd-wan))
5. *Where are hidden single points of failure?* Strong answer: power, duct, DNS, DHCP, controller, people. ([Worked example](#worked-example))

## Cheat sheet

| Number | |
| --- | --- |
| Full mesh | n(n-1)/2 |
| In a row | A × B |
| In parallel | 1 - (1-A) × (1-B) |
| Active-active | At most 50 % each |
| Reserve | 20 to 30 % |

| Size | Design |
| --- | --- |
| Up to 10 people | One box |
| One building | Collapsed core |
| Campus | Three-tier |
| Data centre | Spine-leaf |
| Many branches | Hub and spoke, SD-WAN |

## Primary sources

- [Cisco: campus LAN and wireless design guide](https://www.cisco.com/c/en/us/td/docs/solutions/CVD/Campus/cisco-campus-lan-wlan-design-guide.html)
- [RFC 7938: BGP in large data centres](https://www.rfc-editor.org/rfc/rfc7938)
- [Google SRE book: availability table](https://sre.google/sre-book/availability-table/)

```next
You can look at a plan and find the one thing that would stop everything.
The building stands, everything runs, everybody claps. And now the longest part begins: the next ten years. In them, somebody will ask: "Which cable is this?" And the only person who knew it left the company last spring.
/networking/42-network-operations/ | Network operations
```
