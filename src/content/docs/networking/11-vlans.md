---
title: VLANs
description: Several separate networks on one switch, access and trunk ports, tags, native VLAN, routing between VLANs, voice VLANs.
sidebar:
  label: VLANs
  order: 11
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, iproute2. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
A guest sits in the Blue Cup, opens his laptop and says: "Funny. I can see your cash desk in my network."
Mira turns pale. Guests and cash desks hang on the same switch. "Do I need a second switch?" You shake your head and type six short lines.
```

```guess
? Can one switch behave as if it were several switches that do not know each other?
+ Yes. Nearly every managed switch can do it
- No, for each network you need a separate box
! It is only a matter of settings. Not one cable has to be moved.
```

## The basics first

### The problem: one switch, one street

All devices on a normal switch live in one street. They hear each other's shouts, and everybody can knock at every door. For guests and cash desks, this is not what you want.

You could buy a second switch. Then there are two separate streets. But for ten groups you would need ten switches, in every room.

### The idea: paint the sockets

Take **one** switch and paint its sockets in colours. The rule: **blue talks only with blue, and green only with green.**

```scene
title One switch, two colours. It behaves like two switches
g1 laptop 0,0 "Guest" "" blue
g2 phone 0,1.2 "Guest" "" blue
s switch 50,0.6 "One switch"
k1 box 100,0 "Cash desk" "" green
k2 box 100,1.2 "Cash desk" "" green
g1 -- s
g2 -- s
s -- k1
s -- k2
step A guest shouts: "Is anybody here?" The switch sends it only out of the **blue** sockets. | g1>s "hello?" blue ; s>g2 blue | hi g2
step A cash desk shouts. Only the **green** sockets hear it. | k1>s "hello?" green ; s>k2 green | hi k2
step What if a guest types in the address of a cash desk? The switch has no way from blue to green. Nothing arrives. | g1>s "cash desk?" red | hi s
```

Such a colour is a **VLAN**: virtual LAN. "Virtual" means: it behaves like an own network, without own boxes. Because a switch does not know colours, each VLAN has a **number**: 10 for guests, 20 for cash desks.

### Two switches, one cable

Now the Blue Cup has two floors, and a switch on each. Guests sit on both floors. Do you need one cable for blue and one for green between them?

No. One cable is enough, if everything on it wears a **sticker** with its colour:

```scene
title The sticker is needed only on the cable between the switches
a laptop 0,0.5 "Guest" "ground floor" blue
s1 switch 33,0.5 "Switch 1"
s2 switch 67,0.5 "Switch 2"
b phone 100,0.5 "Guest" "first floor" blue
a -- s1
s1 == s2
s2 -- b
step The laptop sends a normal message. It knows nothing about colours. | a>s1 "hello" | hi a
step Switch 1 knows: this socket is blue. Before the message goes onto the common cable, it gets a **sticker**: 10. | s1>s2 "[10] hello" purple | hi s1
step Switch 2 reads the sticker, takes it off, and gives the message only to blue sockets. | s2>b "hello" | hi s2
step The phone gets a normal message. It never sees the sticker. | | hi b
```

There are three words for this, and that is nearly the whole vocabulary of this page:

```cards
laptop | Access port | A socket with **one** colour, for a normal device. No stickers.
cable | Trunk | The cable between two switches. It carries **all** colours, with stickers.
list | Tag | The sticker: a number from 1 to 4094 on the message.
```

### And if two colours must talk?

The office wants to look at the cameras. Office and cameras are different VLANs, so they are **different streets**. And who connects different streets? **The router.** It gets a foot in each street, and it can decide: office to cameras yes, guests to cameras no.

```guess
? Guests are in VLAN 10, and cash desks in VLAN 20. A guest and a cash desk want to exchange data. What does the message need to pass?
- Only the switch
+ A router (or a switch that can route)
- A longer cable
! VLANs are separate networks, as if they were in two houses. This is exactly why they protect.
```

And one rule that makes everything tidy: **one VLAN is one street.** Each VLAN gets its own block of addresses, for example one of the four pieces that you cut on the page about [subnetting](/networking/04-subnetting/).

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Loops and bundles](/networking/12-loops-and-bundles/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A hotel has one switch in the cellar. On it are the PCs of the reception, the cash desk, the cameras and the Wi-Fi of the guests. A guest starts a scanning program and finds the cash desk. Nobody attacked anything: in one switch, everybody sees everybody.

You could buy four switches. Or you divide the one switch into four with **VLANs** (virtual local area networks). Almost every company network does this.

## Objectives

After this page you can:

- explain what a VLAN is and what it does not do
- read a tagged frame
- configure access ports and trunks on Linux and Cisco
- explain native VLAN, voice VLAN and the dangers of the native VLAN
- let VLANs talk to each other: router on a stick and layer 3 switch
- set up a port for a PC, an access point, a phone and a server correctly
- find VLAN faults in a few minutes

## Prerequisites

- [Ethernet and ARP](/networking/06-ethernet-and-arp/)
- [Switches and routers](/networking/10-network-devices/)

## Mental model

An office building has one staircase, but **every company has its own coloured door**. Red people only come through red doors, and blue ones only through blue doors. They share the building and never meet.

- A VLAN is a colour. It has a number from 1 to 4094.
- An **access port** is a door with one colour. The PC behind it does not know anything about colours.
- A **trunk** is the staircase between two floors. All colours go through it. So everybody gets a **coloured sticker** (the **tag**) on the way, and at the other end it is taken off.

```mermaid
flowchart LR
  subgraph sw1["Switch 1"]
    a1["port 1<br/>access VLAN 10"]
    a2["port 2<br/>access VLAN 20"]
    t1["trunk"]
  end
  subgraph sw2["Switch 2"]
    t2["trunk"]
    b1["port 1<br/>access VLAN 10"]
    b2["port 2<br/>access VLAN 20"]
  end
  s1["staff1"] --- a1
  g1["guest1"] --- a2
  t1 ===|"frames with tag 10 or 20"| t2
  b1 --- s2["staff2"]
  b2 --- g2["guest2"]
```

## In depth

### What a VLAN is

Each VLAN is an **own broadcast domain**. A switch with VLANs keeps the MAC table separately for each VLAN. A broadcast in VLAN 10 leaves only through ports with VLAN 10.

**One wrong patch cable joins two VLANs.** Somebody connects a port of VLAN 10 with a port of VLAN 20. Both send frames **without a tag**. So the two become one broadcast domain, and a PC suddenly gets an address from the wrong network. **BPDU guard** at the ports for users closes such a port ([Loops](/networking/12-loops-and-bundles/)).

| One VLAN more means | |
| --- | --- |
| One IP network more | Rule: **one VLAN = one subnet**. For example VLAN 10 = 10.0.10.0/24 |
| Less broadcast per device | |
| A border | From one VLAN into another, packets need a **router**. There, you can put a firewall |
| No encryption | Whoever can read the trunk sees everything |

### The tag

```boxes
title Where the sticker sits: four more bytes in the frame
row
seg For (MAC) | 6 bytes | orange | 1.4
seg From (MAC) | 6 bytes | green | 1.4
seg Tag | 4 bytes, VLAN number | purple | 1.2
seg Type | 2 | gray | 0.6
seg Content | | gray | 2
```

The standard is **IEEE 802.1Q** ("dot one Q"). The sticker is four bytes in the Ethernet header, between the source address and the type:

```mermaid
packet
0-15: "TPID 0x8100"
16-18: "PCP"
19: "DEI"
20-31: "VLAN ID"
```

| Field | Size | Meaning |
| --- | --- | --- |
| **TPID** | 16 bits | Always `0x8100`: "here comes a tag" |
| **PCP** | 3 bits | Priority from 0 to 7. Phones use 5. See [QoS](/networking/39-qos-and-multicast/) |
| **DEI** | 1 bit | May be thrown away first in a traffic jam |
| **VLAN ID** | 12 bits | 0 to 4095. 0 and 4095 are reserved, so 1 to 4094 are usable |

A frame on the trunk of our lab, recorded with `tcpdump -e`:

```console
02:00:00:00:00:01 > 02:00:00:00:00:09, ethertype 802.1Q (0x8100), length 102: vlan 10, p 0, ethertype IPv4 (0x0800), 10.0.10.11 > 10.0.10.12: ICMP echo request, id 9042, seq 1, length 64
```

`ethertype 802.1Q (0x8100)` is the TPID, `vlan 10` the number, `p 0` the priority. Then follows the real type, IPv4. The length is 102 instead of 98: four bytes more. The biggest frame therefore grows from 1518 to **1522 bytes**. All modern switches allow this, very old ones throw such frames away.

**What do simple devices do with a tag?** An **unmanaged switch** normally passes the frame on by its MAC address and leaves the tag alone. A **PC** without VLAN settings ignores the frame, or its driver takes the tag off.

### Access, trunk, native

| Kind of port | Belongs to | Frames on the cable | For |
| --- | --- | --- | --- |
| **Access** | One VLAN | Without tag. A frame that arrives *with* a tag is normally dropped | PCs, printers, cameras |
| **Trunk** | Many VLANs | With tag | Switch to switch, switch to router, access point, server with virtual machines |

What does a trunk do with a frame that arrives **without** a tag? It belongs to the **native VLAN** of this port. On Cisco, this is VLAN 1 if you change nothing. In the other direction, frames of the native VLAN leave without a tag. A new Cisco switch has **all** ports in VLAN 1, the **default VLAN**. It cannot be deleted or renamed.

Two dangers come from it:

- **Mismatch:** side A has native VLAN 10, side B has 20. Then staff traffic silently arrives in the guest network. In our lab, we did exactly this. A PC in VLAN 10 could suddenly ping a guest.
- **VLAN hopping:** an attacker in the native VLAN packs a frame in two tags. The first switch removes the outer one, the second switch reads the inner one, and the frame lands in a foreign VLAN. See [Local attacks](/networking/31-local-attacks/).

So: use an **unused number** (such as 999) as the native VLAN on all trunks, on both sides, and leave VLAN 1 empty.

**Do the switches still understand each other then?** Yes. Control messages such as CDP, LLDP, LACP and spanning tree still pass on a trunk, even if the native VLAN is not in the allowed list. Only the frames of users in this VLAN are dropped.

More reasons against VLAN 1: every forgotten port lies in it, it is on all trunks and so reaches through the whole network, and control protocols such as CDP and VTP use it. (There is also the global command `vlan dot1q tag native`: then even the native VLAN gets a tag, and frames without a tag are dropped. It stops double tagging, but cuts off devices that need the untagged VLAN, for example access points.)

Other makers say **untagged** and **tagged** instead of access and native. "Port 5: untagged 10, tagged 20, 30" means: trunk with native VLAN 10, and 20 and 30 with a tag. The number for incoming frames without a tag is called **PVID**, port VLAN ID.

### VLANs on a Linux bridge

Linux can do the same as a switch. In the lab, `sw1` is a bridge with VLAN filtering:

```console
$ sudo bridge -n sw1 vlan show
port              vlan-id  
port1             10 PVID Egress Untagged
port2             20 PVID Egress Untagged
port3             10
                  20
trunk             10
                  20
```

- `-n sw1`: in the node `sw1`.
- **port1** has VLAN 10 with two marks. `PVID`: a frame that comes in without a tag belongs to 10. `Egress Untagged`: when it goes out, the tag is taken off. Both together are an **access port**.
- **trunk** has 10 and 20 without marks: the tags stay on. That is a **trunk**. `port3` goes to the router, and is a trunk too.

The commands that built it:

```bash
sudo ip -n sw1 link set br0 type bridge vlan_filtering 1 vlan_default_pvid 0
sudo bridge -n sw1 vlan add vid 10 dev port1 pvid untagged
sudo bridge -n sw1 vlan add vid 10 dev trunk
sudo bridge -n sw1 vlan add vid 20 dev trunk
```

`vlan_filtering 1` switches the function on. `vlan_default_pvid 0` means: new ports are in no VLAN at all (the normal value is 1). `vlan add` adds a VLAN to a port, `vlan del` removes it. `vid` is the number.

### Between VLANs: the router

```scene
title Router on a stick: one cable, one foot in each VLAN
g laptop 0,0 "Staff" "VLAN 10" blue
o laptop 0,1.2 "Guest" "VLAN 20" green
s switch 45,0.6 "Switch"
r router 95,0.6 "Router" "a foot in both"
g -- s
o -- s
s == r "trunk"
step A guest wants to talk with the staff. His message leaves with the sticker 20. | o>s>r "[20]" green | hi r
step The router asks its rules: may guests talk with the staff? If yes, the **same cable** carries it back with the sticker 10. | r>s>g "[10]" blue | hi g
```

(These are the numbers of the lab: 10 for the staff, 20 for the guests.)

staff1 (10.0.10.11) wants to reach guest1 (10.0.20.11). These are two networks, so the packet goes to the **gateway**. Who is the gateway?

**1. A cable for each VLAN.** The router has one port per VLAN. Easy, but 20 VLANs need 20 ports.

**2. Router on a stick.** One trunk to the router. It has one **subinterface** for each VLAN:

```console
$ on r1 ip -br addr
lo               UNKNOWN        127.0.0.1/8 
eth0@if5         UP             
eth0.10@eth0     UP             10.0.10.1/24 
eth0.20@eth0     UP             10.0.20.1/24 
```

`eth0.10@eth0` is "VLAN 10 on the port eth0". It behaves like an own card. It is made with:

```bash
sudo ip -n r1 link add link eth0 name eth0.10 type vlan id 10
```

`link eth0` is the real port, `name` the new name, `type vlan id 10` the tag that it adds and expects. A packet from staff1 to guest1 travels over the same cable twice: in with tag 10, out with tag 20. So the cable is the bottleneck.

```mermaid
sequenceDiagram
  participant S as staff1 (VLAN 10)
  participant W as Switch
  participant R as Router on a stick
  participant G as guest1 (VLAN 20)
  S->>W: Frame to the gateway, no tag
  W->>R: Tag 10
  Note over R: Arrives on eth0.10.<br/>Route: 10.0.20.0/24 is on eth0.20
  R->>W: Tag 20
  W->>G: No tag
```

**3. Layer 3 switch.** The switch has a routing function in its chip. For each VLAN it gets a virtual port with an address: **SVI** (switched virtual interface). This is the normal way in companies, because it is as fast as switching. On our Linux switch:

```bash
sudo ip -n sw1 link add link br0 name vlan10 type vlan id 10
sudo bridge -n sw1 vlan add vid 10 dev br0 self
sudo ip -n sw1 link set vlan10 up
sudo ip -n sw1 addr add 10.0.10.2/24 dev vlan10
```

The second line is easily forgotten. The bridge itself must be a member of the VLAN. `self` means "the bridge, not one of its ports".

**Stick or layer 3 switch?**

| | Router on a stick | Layer 3 switch |
| --- | --- | --- |
| Price | Low: one router port and a simple switch | Higher |
| Speed | All traffic between VLANs shares one cable | In hardware, as fast as the ports |
| If it fails | One router, one cable: all VLANs are separated | Two switches can protect each other |
| Fits | A small office with little traffic between VLANs | Many VLANs, much traffic |

### Which port for which device

| Device | Port |
| --- | --- |
| PC, printer, camera | Access, one VLAN, plus protection: [edge port](/networking/12-loops-and-bundles/) and port security (only known MAC addresses may use the port, [Attacks on the local network](/networking/31-local-attacks/)) |
| **IP phone with a PC behind it** | Access for the PC, plus a **voice VLAN** for the phone. The phone learns the number by LLDP or CDP, and tags its own frames. Plus PoE |
| **Access point** | Trunk if it has several network names. Native VLAN = its management. Plus PoE. With a central controller that carries all traffic, an access port is enough |
| **Server with virtual machines** | Trunk, one VLAN per kind of machine, often two cables as a bundle |
| Switch, router, firewall | Trunk with only the necessary VLANs |
| Unused port | Switched off, access in an empty VLAN |

**The phone starts in steps.** It may first get an address in the data VLAN. Then it learns the number of the voice VLAN (by CDP or LLDP-MED), gives the address back, tags its frames and asks again, now in the right VLAN.

**Is this port a trunk?** No. It stays an **access port**, and `show interfaces trunk` does not list it. Check it with `show interfaces g0/5 switchport`: `Operational Mode: static access` and the line `Voice VLAN`. It accepts only two things: frames without a tag (PC) and frames with the tag of the voice VLAN (phone).

**Remember what is inside the phone:** a small switch with three ports. One goes to the wall, one to the PC, one to the phone itself. So the data of the PC go **through** the phone. If the phone restarts or loses its power, the PC loses the network, too.

**The PC behind the phone is slow?** Many simple phones have ports with only 100 Mbit/s. Then the PC gets no more, even if the switch can do 1 Gbit/s.

**Why an own VLAN for voice?** Phone and PC share one cable, but calls need **priority** (QoS), an own range of addresses, and own security rules: nobody at a PC should be able to listen to calls.

Two more words:

- **Private VLAN:** devices in the same subnet that may not see each other, only the gateway. Used by hotels and providers. (**Isolated** ports talk only to the **promiscuous** port. **Community** ports also talk to their group.)
- **Protected port** (`switchport protected`): the small version, on **one** switch. Protected ports cannot talk to each other, only to normal ports such as the uplink. Over several switches, you need private VLANs.
- **QinQ (802.1ad):** two tags. The provider puts its own tag around that of the customer. TPID `0x88a8` outside. So the customer can use all 4094 numbers.

**The hole in a private VLAN:** it separates only on layer 2. A can still send a packet for B to the MAC address of the **gateway**. The router reads the IP address and sends the packet back into the same network, to B. The cure is an access list at the gateway: first deny "from this subnet to this subnet", then permit the rest.

**The second tag needs space.** It is 4 bytes long, so a full frame with tag grows from 1522 to 1526 bytes. The switches of the provider need an MTU of at least 1504. If they do not have it, small pings work and full packets disappear. Then the customer must lower his MTU to 1496.

4094 VLANs are too few for a cloud. There, one uses **VXLAN** with 16 million numbers: [Tunnels and overlays](/networking/35-tunnels-and-overlays/).

### On Cisco devices

Make the VLANs and an access port:

```text
SW1(config)# vlan 10
SW1(config-vlan)# name STAFF
SW1(config-vlan)# vlan 20
SW1(config-vlan)# name GUESTS
SW1(config-vlan)# vlan 999
SW1(config-vlan)# name UNUSED
SW1(config-vlan)# exit
SW1(config)# interface GigabitEthernet0/1
SW1(config-if)# switchport mode access
SW1(config-if)# switchport access vlan 10
SW1(config-if)# switchport voice vlan 30
```

**Do you still need a router?** Yes, at the edge. A layer 3 switch is the fastest between the VLANs of a building. A router is better for lines to the provider, **NAT, VPN**, fine QoS, and very large routing tables.

A trunk:

```text
SW1(config)# interface GigabitEthernet0/24
SW1(config-if)# switchport trunk encapsulation dot1q
SW1(config-if)# switchport mode trunk
SW1(config-if)# switchport nonegotiate
SW1(config-if)# switchport trunk native vlan 999
SW1(config-if)# switchport trunk allowed vlan 10,20,30
```

| Command | Meaning |
| --- | --- |
| `switchport trunk encapsulation dot1q` | Only on models that also know the old Cisco format **ISL**. Others reject the line |
| `switchport nonegotiate` | Switches off **DTP**, the protocol with which Cisco ports agree on trunks by themselves. An attacker can use it |
| `switchport trunk allowed vlan 10,20,30` | Only these. **Adding one later needs the word `add`:** `switchport trunk allowed vlan add 40`. Without `add`, the list is replaced, and all others are offline. This is the most famous mistake with VLANs |

**All words after `switchport trunk allowed vlan`:** a list (`10,20`), `add 40`, `remove 40`, `except 100-199` (all but these), `all`, `none`.

If you do not fix the mode, DTP decides:

| | dynamic auto | dynamic desirable | trunk | access |
| --- | --- | --- | --- | --- |
| **dynamic auto** | access | trunk | trunk | access |
| **dynamic desirable** | trunk | trunk | trunk | access |
| **trunk** | trunk | trunk | trunk | trouble |

DTP messages also carry the VTP domain name (VTP follows below). If the names differ, DTP makes no trunk, and the log says `%DTP-5-DOMAINMISMATCH`. Cure: set both ends by hand, `switchport mode trunk` and `switchport nonegotiate`.

(auto = "only if you want", desirable = "I want".)

**Look:**

```text
SW1# show vlan brief
VLAN Name                             Status    Ports
---- -------------------------------- --------- -------------------------------
1    default                          active    Gi0/3, Gi0/4
10   STAFF                            active    Gi0/1
20   GUESTS                           active    Gi0/2
999  UNUSED                           active

SW1# show interfaces trunk
Port        Mode             Encapsulation  Status        Native vlan
Gi0/24      on               802.1q         trunking      999

Port        Vlans allowed on trunk
Gi0/24      10,20,30

Port        Vlans allowed and active in management domain
Gi0/24      10,20

Port        Vlans in spanning tree forwarding state and not pruned
Gi0/24      10,20
```

`on` in the column Mode: set by hand (`switchport mode trunk`). `auto` and `desirable`: negotiated by DTP. **Pruned:** VTP took a VLAN away from this trunk, because nobody behind it needs it.

Pruning and the allowed list are not the same. **Pruning** is automatic: the switches tell each other which VLANs they need, and a VLAN comes back by itself when a port needs it. The **allowed list** (`switchport trunk allowed vlan`) is fixed: a VLAN that is not on it stays blocked until you add it.

`show vlan brief` shows only **access** ports. A trunk does not appear there, and that is normal. `show interfaces trunk` has four parts. A VLAN must appear in all of them: configured as allowed, **existing** on this switch (30 is missing, because nobody typed `vlan 30`), and not blocked by [spanning tree](/networking/12-loops-and-bundles/).

**All ports of one VLAN, the trunks included:** `show vlan id 40`.

**What happens with a VLAN that does not exist?**

- `switchport access vlan 50`, and there is no VLAN 50: the switch creates it and says `% Access VLAN does not exist. Creating vlan 50`. Its name is `VLAN0050`. So a typing error gives a new, empty VLAN.
- `no vlan 40`, and ports are still in it: the ports do **not** go back to VLAN 1. They become inactive, nothing passes, and they disappear from `show vlan brief`. Cure: create VLAN 40 again, or give the ports another VLAN.
- **`show vlan brief` shows a strange status.** `active` is good. `act/lshut`: the VLAN is switched off on this switch. Cure: `vlan 20`, `no shutdown`. `suspended`: it is paused. Cure: `vlan 30`, `state active`. In both, no frame of this VLAN passes.
- **Start again with one port:** `default interface g1/0/9` in the global configuration sets this port back to the state from the factory.
- **1002 to 1005** are reserved for very old techniques (FDDI, Token Ring) and cannot be deleted. You see them in every `show vlan brief` with the status `act/unsup` (we left them out above).

`show interfaces g0/1 switchport` shows everything about one port. The VLANs are in the file `vlan.dat` in the flash, not in the running configuration (in the VTP modes "server" and "client"). **So `write erase` does not delete them.** To empty a switch completely: `write erase`, `delete flash:vlan.dat`, `reload`.

**Router on a stick:**

```text
R1(config)# interface g0/0
R1(config-if)# no shutdown
R1(config-if)# interface g0/0.10
R1(config-subif)# encapsulation dot1Q 10
R1(config-subif)# ip address 10.0.10.1 255.255.255.0
R1(config-subif)# interface g0/0.20
R1(config-subif)# encapsulation dot1Q 20
R1(config-subif)# ip address 10.0.20.1 255.255.255.0
```

The number after the point is only a name. `encapsulation dot1Q 10` counts. For the native VLAN: `encapsulation dot1Q 999 native`.

**All subinterfaces show `administratively down`?** The physical port is `shutdown`. One `no shutdown` on the **physical** port brings all back.

**Layer 3 switch:**

```text
SW1(config)# ip routing
SW1(config)# interface vlan 10
SW1(config-if)# ip address 10.0.10.1 255.255.255.0
SW1(config-if)# no shutdown
SW1(config-if)# interface g0/23
SW1(config-if)# no switchport
SW1(config-if)# ip address 10.0.255.1 255.255.255.252
```

`ip routing` switches on routing. `no switchport` turns a port into a real router port (**routed port**). An SVI is only `up/up` if (1) the VLAN exists, (2) at least one port in it is up and forwarding, and (3) it is not `shutdown`. This rule is called **autostate**. A port that shall not count, for example of a monitoring device, gets `switchport autostate exclude`.

**VTP** (VLAN Trunking Protocol) copies the VLAN list to other Cisco switches. Its danger: a switch with a higher revision number can delete all VLANs of a company. So most people set `vtp mode transparent` or `off`.

| VTP mode | May change VLANs? | What it does |
| --- | --- | --- |
| **server** | Yes | Changes, and tells all others. The normal setting |
| **client** | No | Only takes over |
| **transparent** | Only its own list | Does not take over, but passes messages on |
| **off** | Only its own list | Does not even pass them on |

The disaster needs three things: the same **VTP domain**, the same password (or none), and a **higher revision number**. An old switch from the cupboard often has all three. Protection: a password, VTP version 3 (only one *primary server* may change), or before connecting set the old switch to `transparent` and back: this puts its number to 0.

**One block for each kind of device** (not run by us):

```text
! PC with a phone
interface g0/5
 switchport mode access
 switchport access vlan 10
 switchport voice vlan 20
 spanning-tree portfast

! Access point that sends everything to a controller
interface g0/6
 switchport mode access
 switchport access vlan 60
 spanning-tree portfast

! Access point that serves several VLANs itself (FlexConnect, autonomous)
interface g0/7
 switchport mode trunk
 switchport trunk native vlan 60
 switchport trunk allowed vlan 10,30,60
 spanning-tree portfast trunk

! Server with virtual machines, two cables
interface range g0/11 - 12
 switchport mode trunk
 switchport trunk allowed vlan 10,30,40
 channel-group 5 mode active
interface port-channel 5
 switchport mode trunk
 switchport trunk allowed vlan 10,30,40
 spanning-tree portfast trunk

! Firewall or load balancer that has an address in each VLAN
interface g0/20
 switchport mode trunk
 switchport trunk native vlan 999
 switchport trunk allowed vlan 10,20,30
```

| Device | Why like this | Check with |
| --- | --- | --- |
| Phone | The PC is untagged, the phone tags | `show interfaces g0/5 switchport`, line `Voice VLAN` |
| Access point with controller | All names travel in the tunnel | `show interfaces g0/6 status` |
| Access point with own VLANs | Its administration is the **native** VLAN: at the first start it does not tag. Each name has a tag | `show interfaces trunk` |
| Virtual machines | Each virtual machine may be in another VLAN. `channel-group ... active` is a bundle with LACP ([Loops and bundles](/networking/12-loops-and-bundles/)). Leave it out if the server does not use LACP | `show etherchannel summary` |
| Firewall | One subinterface per VLAN on the other side | `show interfaces trunk` |

`portfast` means: forward at once, do not wait for spanning tree. On a trunk it needs the word `trunk`.

## Worked example

**Problem:** a new VLAN 40 for door locks is needed on switches A, B and C (in a row: A - B - C). The gateway is on A. The locks on C get no address.

1. **The port of the lock on C:** `show interfaces g0/5 switchport`: access, VLAN 40. Right.
2. **Does the VLAN exist on C?** `show vlan brief`: yes.
3. **The trunk C to B:** `show interfaces trunk` on C: 40 is allowed and active. Right.
4. **On B:** `Vlans allowed on trunk: 10,20,30,40`, but `allowed and active: 10,20,30`. On B, VLAN 40 does not **exist**. No device on B needs it, so nobody thought of it. But a switch only passes on VLANs that it knows.
5. `vlan 40` on B. Next the trunk B to A: 40 is missing in the allowed list. `switchport trunk allowed vlan add 40`, on both sides.
6. **Check:** on A, the MAC address of the lock now appears: `show mac address-table vlan 40`. The lock gets an address.

The method: follow the VLAN **from port to port**, and ask at each one: does it exist here, and is it allowed here?

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

```mermaid
flowchart LR
  staff1["staff1<br/>10.0.10.11"] ---|"access 10"| sw1
  guest1["guest1<br/>10.0.20.11"] ---|"access 20"| sw1
  r1["r1<br/>10.0.10.1, 10.0.20.1"] ---|trunk| sw1
  sw1 ===|trunk| sw2
  sw2 ---|"access 10"| staff2["staff2<br/>10.0.10.12"]
  sw2 ---|"access 20"| guest2["guest2<br/>10.0.20.12"]
```

1. `sudo ./11-vlans/setup.sh`
2. `sudo bridge -n sw1 vlan show`. Which port is a trunk?
3. **Same VLAN, other switch:** `on staff1 ping -c 1 10.0.10.12` works. **See the tag:** in a second terminal `on sw1 tcpdump -nn -e -i trunk icmp`, then ping again.

   (The page about packet capture said that you need `vlan and icmp` for tagged frames. Why does `icmp` alone work here? In the lab, Linux keeps the tag **beside** the packet, so the filter does not see it as a part of the frame. If the tag is inside the recorded frame, for example from a mirror port, use `vlan and icmp`.)
4. **Other VLAN:** `on staff1 traceroute -n 10.0.20.12`

   ```console
    1  10.0.10.1  7.083 ms  0.831 ms  0.636 ms
    2  10.0.20.12  2.276 ms  0.998 ms  0.518 ms
   ```

   The packet goes over the router, although both computers hang on the same switches.
5. **MAC tables per VLAN:** `sudo bridge -n sw1 fdb show br br0 | grep vlan | grep -v permanent`. The address of the router `02:00:00:00:00:05` appears twice, once for each VLAN.
6. **A firewall between the VLANs.** Guests may not go to the staff:

   ```bash
   on r1 nft add table ip filter
   on r1 nft add chain ip filter forward '{ type filter hook forward priority 0; policy accept; }'
   on r1 nft add rule ip filter forward iifname eth0.20 oifname eth0.10 ct state new drop
   ```

   The words of `nft`: a **table** is a container. A **chain** is a list of rules at a certain point, and `hook forward` is the point for traffic that passes **through** the router. `priority 0` is the order if there are several chains. `policy accept`: what no rule catches is allowed. `iifname` and `oifname` are the card where the packet comes in and goes out. More: [Firewalls](/linux/13-firewalls/).

   Now `on guest1 ping -c 1 -W 1 10.0.10.11` fails, and `on staff1 ping -c 1 10.0.20.11` works. (`ct state new`: only new connections, so answers still pass.)
7. **A native VLAN mismatch.** Set 10 as native on one side and 20 on the other:

   ```bash
   sudo bridge -n sw1 vlan add vid 10 dev trunk pvid untagged
   sudo bridge -n sw2 vlan add vid 20 dev trunk pvid untagged
   ```

   `on staff1 ping -c 1 -W 1 10.0.10.12` fails now. Then give staff1 a guest address: `sudo ip -n staff1 addr add 10.0.20.77/24 dev eth0`. `on staff1 ping -c 1 10.0.20.12` works, **without the router and its firewall**. This is why the native VLAN must be equal and unused.
8. `sudo ./11-vlans/teardown.sh`

## Exercises

**Recall**

1. How many VLANs are possible, and why?
2. What is the difference between an access port and a trunk?
3. What does the switch do with a frame without a tag on a trunk?

**Apply**

4. In the lab, add VLAN 30 with a new address 10.0.30.1/24 on r1, and move `guest2` into it. Which commands are necessary on sw1, sw2, r1 and guest2?
5. Write the Cisco configuration for a port with a phone (VLAN 30) and a PC (VLAN 10) behind it.
6. A trunk allows VLAN 10 and 20. Which command adds 50?

**Troubleshoot**

7. Two PCs in VLAN 10 on the same switch reach each other. The gateway on another switch does not answer. Where do you look?
8. An SVI is not `up/up`, although you typed `no shutdown`. Give two reasons.
9. The log says `Native VLAN mismatch discovered on Gi0/24 (1), with SW2 Gi0/24 (999)`. What happens, and what do you do?

**Design**

10. A school: teachers, pupils, administration, cameras, guests, management. Plan VLAN numbers and subnets, and say who may talk to whom.
11. Router on a stick or layer 3 switch? 300 devices, 8 VLANs, a big file server.
12. When is it better to route between two switches instead of building a trunk?

<details>
<summary>Solutions</summary>

1. 12 bits give 4096 numbers. 0 and 4095 are reserved: 4094.
2. Access: one VLAN, without a tag, for end devices. Trunk: many VLANs, with tags, between network devices.
3. It puts it into the native VLAN (PVID) of the port.
4. sw1: `sudo bridge -n sw1 vlan add vid 30 dev trunk`, the same for `dev port3`. sw2: `vlan add vid 30 dev trunk`, `vlan del vid 20 dev port2`, `vlan add vid 30 dev port2 pvid untagged`. r1: `sudo ip -n r1 link add link eth0 name eth0.30 type vlan id 30`, `link set eth0.30 up`, `addr add 10.0.30.1/24 dev eth0.30`. guest2: `sudo ip -n guest2 addr flush dev eth0`, `addr add 10.0.30.12/24 dev eth0`, `route add default via 10.0.30.1`.
5. `interface g0/5`, `switchport mode access`, `switchport access vlan 10`, `switchport voice vlan 30`.
6. `switchport trunk allowed vlan add 50`.
7. The trunk between the switches: is VLAN 10 allowed on both sides, does it exist on all switches between?
8. The VLAN does not exist on this switch (`down/down`). Or it exists, but no port in it is up (usually shown as `up/down`).
9. Side A puts frames without a tag into VLAN 1, side B into 999. Traffic lands in the wrong network. Set the same native VLAN on both sides.
10. For example: 10 teachers, 20 pupils, 30 administration, 40 cameras, 50 guests, 99 management, each 10.8.VLAN.0/24 (pupils bigger, /22). Guests and pupils: only internet. Cameras: only the recorder. Management: only from the PCs of the IT. Administration: nobody comes in.
11. A layer 3 switch. With a stick, all traffic to the file server goes through one cable twice.
12. When no VLAN must exist on both sides. A routed connection has no loops and no broadcast that spreads. Faults stay on one side. Big networks are built like this.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./11-vlans/break.sh`.

**What the user reports:** staff2: "Since this morning I can't reach the gateway 10.0.10.1." guest2: "I can't reach mine either, 10.0.20.1."

There are two faults, both on `sw2`.

<details>
<summary>Solution</summary>

1. `on staff2 ip neigh` shows 10.0.10.1 as `INCOMPLETE` or `FAILED`: no ARP answer. So it is layer 2.
2. `sudo bridge -n sw2 vlan show`:

   ```console
   port              vlan-id  
   trunk             10
   port1             20 PVID Egress Untagged
   port2             20 PVID Egress Untagged
   ```

3. `port1` (staff2) is in VLAN 20 instead of 10. Repair: `sudo bridge -n sw2 vlan del vid 20 dev port1`, then `sudo bridge -n sw2 vlan add vid 10 dev port1 pvid untagged`. staff2 works.
4. `trunk` does not allow VLAN 20. So guest2 is alone on its switch. Repair: `sudo bridge -n sw2 vlan add vid 20 dev trunk`. guest2 works.

A hint in the symptoms: with both faults, staff2 and guest2 were in the **same** VLAN, but with addresses of different networks.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which standard describes the VLAN tag?
- 802.11
+ 802.1Q
- 802.3af
! "dot one Q". 802.11 is Wi-Fi, 802.3af is PoE.

? How many bytes does the tag add to a frame?
= 4
! Two bytes TPID, two bytes with priority and VLAN number.

? What do two devices in different VLANs need to talk to each other?
- A trunk
+ A router or a layer 3 switch
- The same native VLAN
! Different VLANs are different networks.

? A trunk carries VLAN 10 and 20. Somebody types `switchport trunk allowed vlan 30`. What happens?
- 30 is added
+ Only 30 is allowed now, 10 and 20 are cut off
- Nothing without a restart
! The word `add` is missing.

? What is the name of the VLAN for frames without a tag on a trunk? Type one word: ___ VLAN.
~ native
! Must be equal on both sides.

? In `bridge vlan show`, a port has `10 PVID Egress Untagged`. What is it?
+ An access port in VLAN 10
- A trunk
- A port that is switched off
! In without a tag means VLAN 10, out without a tag.

? How is the virtual port of a layer 3 switch called that serves as a gateway for a VLAN? Type the abbreviation.
~ svi
! Switched virtual interface, `interface vlan 10`.

? What is "router on a stick"?
- A router with an antenna
+ One trunk to a router with a subinterface for each VLAN
- Two routers with the same address
! The one cable carries the traffic in and out.

? Which port suits an access point with three network names in three VLANs?
- Access port
+ Trunk
- Routed port
! Each name goes with an own tag.

? A VLAN is allowed on the trunk but not "active". What is missing?
+ The VLAN was never created on this switch
- The native VLAN
- An IP address
! Type `vlan 40` on this switch.
```

## Common mistakes

- **Forgetting the switch in the middle.** The VLAN must exist and be allowed on every switch on the way.
- **`allowed vlan` without `add`.**
- **Using VLAN 1** for users or management.
- **Trunk on one side, access on the other.** One VLAN may even work, all others not. This is hard to see. With Rapid PVST+, the switch may notice it and block the port (`Type inconsistent` or `PVID inconsistent`).
- **Thinking that VLANs are security by themselves.** Without a firewall between them, the router connects everything again.
- **The same subnet in two VLANs,** or two subnets in one VLAN.

## In production

- **Virtual machines:** VMware port groups, Proxmox bridges and KVM use exactly these tags. "The VM has no network" is often a missing VLAN on the trunk to the host.
- **Containers:** with **macvlan**, a container can be a direct member of a VLAN: [Container networking](/networking/36-container-networking/).
- **Cloud:** there are no VLANs for customers. Subnets and security groups take their place.
- **Dynamic VLANs:** with 802.1X, the RADIUS server tells the switch the right VLAN for the person who logs in. The answer of the server contains three values: `Tunnel-Type = VLAN`, `Tunnel-Medium-Type = 802`, `Tunnel-Private-Group-ID = 30` (the number). At a Wi-Fi controller, **Allow AAA Override** must be on. The advantage: all ports have the same configuration, and nobody changes a port when people move.

## Oral questions

1. *Explain VLANs to a caretaker.* Strong answer: one building, coloured doors, stickers in the staircase. ([Mental model](#mental-model))
2. *Follow a packet from VLAN 10 to VLAN 20 on the same switch.* Strong answer: gateway, ARP, tag 10 to the router, route, tag 20 back. ([Between VLANs](#between-vlans-the-router))
3. *What is the native VLAN, and why is it dangerous?* Strong answer: untagged frames, mismatch, double tagging, unused number. ([Access, trunk, native](#access-trunk-native))
4. *A new VLAN does not work on the third switch. What do you check?* Strong answer: port, existence, allowed lists, every switch between, spanning tree. ([Worked example](#worked-example))
5. *When is an SVI down?* Strong answer: VLAN missing, no active port, shutdown. ([On Cisco devices](#on-cisco-devices))

## Cheat sheet

| Task | Linux | Cisco |
| --- | --- | --- |
| Show | `bridge vlan show` | `show vlan brief`, `show interfaces trunk` |
| Access port | `bridge vlan add vid 10 dev P pvid untagged` | `switchport mode access`, `switchport access vlan 10` |
| Trunk | `bridge vlan add vid 10 dev P` | `switchport mode trunk`, `switchport trunk allowed vlan add 10` |
| Native | `... pvid untagged` on a trunk | `switchport trunk native vlan 999` |
| Subinterface | `ip link add link eth0 name eth0.10 type vlan id 10` | `interface g0/0.10`, `encapsulation dot1Q 10` |
| SVI | VLAN interface on `br0`, and `bridge vlan add ... dev br0 self` | `interface vlan 10` |
| See tags | `tcpdump -e vlan` | |

| Fact | Value |
| --- | --- |
| Usable numbers | 1 to 4094 (Cisco normal range 1 to 1005, extended 1006 to 4094) |
| Tag | 4 bytes, TPID 0x8100 |
| QinQ outside | 0x88a8 |

## Primary sources

- [IEEE 802.1Q](https://standards.ieee.org/ieee/802.1Q/10323/)
- [`bridge(8)`](https://man7.org/linux/man-pages/man8/bridge.8.html), [`ip-link(8)`](https://man7.org/linux/man-pages/man8/ip-link.8.html)
- [Cisco: understanding and configuring VLANs](https://www.cisco.com/c/en/us/support/docs/lan-switching/vlan/10023-3.html)
- [RFC 5517: private VLANs](https://www.rfc-editor.org/rfc/rfc5517)

```next
You can cut one switch into many networks and carry all of them over one cable.
Mira is careful now. "One cable between the floors? If somebody pulls it out, the first floor is dead. I will plug in a second one." It sounds clever. Twenty seconds later, the whole company is offline.
/networking/12-loops-and-bundles/ | Loops and bundles
```
