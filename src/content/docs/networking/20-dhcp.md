---
title: DHCP
description: How computers get their address, the four messages, options, relays, reservations, several servers, faults, and DHCP on Cisco devices.
sidebar:
  label: DHCP
  order: 19
---

*Tested on Ubuntu 26.04.1 LTS with dnsmasq 2.92 and udhcpc 1.37.0. The parts "On Cisco devices" and "On Windows" come from the documentation of the makers. We did not run them.*

```story
Monday, 8:30. The first twenty people in the office work happily. Everybody who comes later has no network. "It is unfair," says the last one, "I only came five minutes late."
You look at his laptop. The address begins with 169.254. You smile: "The hotel is full."
```

```guess
? Your phone enters a new network. It has no address, and it does not know anybody. How does it ask for an address?
- It cannot. You have to type one in
+ It shouts to everybody: "I am new, can anybody give me an address?"
- It takes the address from home
! A shout to everybody needs no address of a receiver. As the sender, it simply writes 0.0.0.0: "I do not have one yet."
```

## The basics first

### Like at the reception of a hotel

You come into a hotel. You do not choose any free room yourself. You go to the reception and ask. You get a room for a certain time, and somebody writes it down, so that nobody else gets the same room.

The reception in a network is the **DHCP server**. At home, it lives in your router.

```scene
title Four short sentences, and the phone has everything it needs
p phone 5,0.5 "Phone" "no address"
s book 95,0.5 "DHCP server" "the reception"
p -- s
step **D**iscover: "Is there a reception here?" The phone shouts it to everybody. | p>s "I need an address!" orange | hi p
step **O**ffer: "You can have 192.168.1.57." | s>p "how about .57?" green | hi s
step **R**equest: "Yes, I would like .57." It shouts this, too, so that a second reception would know that it was not chosen. | p>s "I take .57" orange | hi p
step **A**cknowledge: "It is yours for 24 hours. The gateway is .1, and the phone book is .1, too." | s>p ".57 for 24 h, gateway, DNS" green | hi s
step Now the phone can do everything. You only saw "Connected". | | hi p
```

The first letters make a word: **DORA**. Everybody remembers it like this.

### What is on the note

The phone gets much more than an address. It gets the **four settings** that every device needs:

```cards
house | Address | 192.168.1.57
cable | Mask | 255.255.255.0
router | Gateway | 192.168.1.1
book | DNS server | 192.168.1.1
```

This is why a single wrong entry on the DHCP server can break **all** devices at once. If it gives out a wrong gateway, everybody has a wrong gateway.

### The room is only rented

The address is not a gift. It is rented for some time, the **lease**. After half of the time, your phone asks politely: "May I stay longer?" Normally, the answer is yes, and you never notice it.

If a guest leaves, the room becomes free when the time is over. So a café with many guests should use a **short** time, for example one or two hours. Otherwise, the rooms are "taken" by people who went home long ago.

### Why the last ones had nothing

```scene
title The hotel has 20 rooms, and guest number 21 arrives
p laptop 5,0.5 "Laptop 21"
s book 95,0.5 "DHCP server" "0 rooms free"
p -- s
step "I need an address!" The reception is there, but all rooms are taken. | p>s "I need an address!" orange | hi s
step No answer. The laptop asks again and again. | p>s "please?" orange | hi p
step In the end, it gives itself an emergency address: **169.254.x.x**. With it, it cannot get out. | | hi p
```

> **If an address begins with 169.254, the device asked for an address and got no answer.** Remember this number. It saves you hours.

```guess
? The printer should always have the same address, so that everybody finds it. But you do not want to type settings into the printer. What do you do?
- Give it an endless lease and hope
+ Tell the DHCP server: "This MAC address always gets .20"
- Buy a second printer
! This is a **reservation**. The regular guest always gets the same room. Everything is managed in one place.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [DNS](/networking/21-dns/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

Monday, 8:15. "The internet is broken" on the third floor. Ten people work normally, twenty do not. Their computers have addresses such as 169.254.13.7. Somebody restarted the switch, nothing changed. The reason: on Friday there was a big meeting, 200 guests used the Wi-Fi, and each phone borrowed an address **for eight days**. The pool is empty.

DHCP gives every computer its address, its gateway and its DNS server. It is invisible until it fails, and then nothing works.

## Objectives

After this page you can:

- describe the four messages with their addresses, ports and options
- explain lease, renewal and rebinding
- plan a scope with range, exclusions, reservations and options
- say why a relay is needed and what it changes in the packet
- find the usual faults: empty pool, no relay, second server, wrong options
- configure DHCP on Linux and read the configuration on Cisco devices

## Prerequisites

- [IPv4 addresses](/networking/03-ipv4-addresses/)
- [Ethernet and ARP](/networking/06-ethernet-and-arp/)
- [Routing](/networking/14-routing/)
- [TCP and UDP](/networking/18-tcp-and-udp/)

## Mental model

Think of a **hotel**. You come in and call: "I need a room!" (**Discover**). The reception says: "You can have room 145." (**Offer**). You: "Yes, I take 145." (**Request**). Reception: "It is yours until tomorrow at 11. The exit is over there, and breakfast is on the first floor." (**ACK**, with gateway and DNS). After half of the time, you ask if you may stay longer.

The four letters are **DORA**: Discover, Offer, Request, Acknowledge.

```mermaid
sequenceDiagram
  participant P as pc (no address)
  participant R as r1 (relay) 10.1.0.1
  participant D as DHCP server 10.9.0.10
  P->>R: Discover (broadcast): I need an address
  R->>D: Discover, "from the network 10.1.0.1"
  D->>R: Offer: 10.1.0.145
  R->>P: Offer: 10.1.0.145
  P->>R: Request (broadcast): I take 10.1.0.145 from 10.9.0.10
  R->>D: Request
  D->>R: ACK, 1 hour, gateway, DNS
  R->>P: ACK
```

## In depth

### The problem: talk without an address

A new computer knows nothing: not its own address, not the server. It knows only its MAC address. So it uses two special addresses:

- Source **0.0.0.0**: "I have no address yet."
- Target **255.255.255.255**: "To all in my network." On Ethernet: `ff:ff:ff:ff:ff:ff`.

The ports are **UDP 67 at the server** and **UDP 68 at the client**.

### The four messages

We captured on the pc with `tcpdump -v -n -i eth0 port 67 or port 68`. First the **Discover**:

```console
0.0.0.0.68 > 255.255.255.255.67: BOOTP/DHCP, Request from 02:00:00:00:00:01, length 300, xid 0x753e697f, Flags [none]
  Client-Ethernet-Address 02:00:00:00:00:01
  Vendor-rfc1048 Extensions
    Magic Cookie 0x63825363
    DHCP-Message (53), length 1: Discover
    MSZ (57), length 2: 576
    Parameter-Request (55), length 7:
      Subnet-Mask (1), Default-Gateway (3), Domain-Name-Server (6), Hostname (12)
      Domain-Name (15), BR (28), NTP (42)
    Vendor-Class (60), length 12: "udhcp 1.37.0"
    Client-ID (61), length 7: ether 02:00:00:00:00:01
```

- `BOOTP/DHCP, Request`: DHCP uses the format of an older protocol, BOOTP. There, "Request" only means "from client to server". The real type is in option 53.
- **`xid`**: a random number. All four messages carry the same, so that everybody finds the own answer.
- `Flags [none]`: the answer may be sent directly to me. `Broadcast` would mean: please answer to all.
- `Vendor-rfc1048 Extensions`, `Magic Cookie`: a fixed number that says "now come options".
- Then the **options**, each with a number and a length. 57: largest answer that I can take. 55: **what I would like to know**. 60: what kind of client I am. 61: who I am.

The **Offer**:

```console
10.1.0.1.67 > 10.1.0.145.68: BOOTP/DHCP, Reply, length 306, hops 1, xid 0x753e697f, Flags [none]
  Your-IP 10.1.0.145
  Server-IP 10.9.0.10
  Gateway-IP 10.1.0.1
  Client-Ethernet-Address 02:00:00:00:00:01
  Vendor-rfc1048 Extensions
    Magic Cookie 0x63825363
    DHCP-Message (53), length 1: Offer
    Server-ID (54), length 4: 10.9.0.10
    Lease-Time (51), length 4: 3600
    RN (58), length 4: 1800
    RB (59), length 4: 3150
    Subnet-Mask (1), length 4: 255.255.255.0
    BR (28), length 4: 10.1.0.255
    Domain-Name (15), length 12: "corp.example"
    Domain-Name-Server (6), length 4: 10.9.0.53
    Default-Gateway (3), length 4: 10.1.0.1
```

How can the offer arrive at 10.1.0.145, if the client does not have this address yet and cannot answer ARP? The relay takes the MAC address from the DHCP message itself (`Client-Ethernet-Address`) and sends the frame there without asking. A client that cannot receive this sets the flag *Broadcast* in its question.

- **Your-IP** (`yiaddr`): the offered address.
- **Server-IP** (`siaddr`): the server for the next step, for example for starting from the network.
- **Gateway-IP** (`giaddr`): the **relay**. Not your default gateway! That is option 3. `hops 1`: one relay was between.
- Option 54: which server speaks.
- Option 51: the lease time in seconds. RN: renew after 1800 s. RB: rebind after 3150 s.

The **Request** goes to **all** again, although the client now knows the server. It has two new options:

```console
    DHCP-Message (53), length 1: Request
    Requested-IP (50), length 4: 10.1.0.145
    Server-ID (54), length 4: 10.9.0.10
```

Why to all? There may be several servers with an offer. By this broadcast, the others hear: "I took 10.9.0.10." They put their offered address back into the pool.

The **ACK** looks like the Offer, with `DHCP-Message: ACK`. Only now may the client use the address. A good client checks first with ARP: "Does anybody have 10.1.0.145?" If somebody answers, it sends a **Decline** and starts again.

There are eight types in total:

| Type | From | Meaning |
| --- | --- | --- |
| Discover | Client | I need an address |
| Offer | Server | You can have this |
| Request | Client | I take it / I want to keep it |
| **ACK** | Server | It is yours |
| **NAK** | Server | No. This address does not fit here. Start again |
| Decline | Client | Somebody else already uses it. The server marks the address as a conflict and does not give it out any more |
| Release | Client | I give it back |
| Inform | Client | I have an address, only tell me the options |

### The lease

The address is only borrowed. The three times, here for one hour:

| Time | Name | What happens |
| --- | --- | --- |
| 50 % (30 min) | **T1, renew** | Request directly to **my** server (unicast). Normally, an ACK comes, and the hour starts again |
| 87.5 % (52.5 min) | **T2, rebind** | My server does not answer. Request to **all**: can anybody else extend it? |
| 100 % (60 min) | End | Give up the address, start with Discover |

**After a power cut, everybody asks at once.** A client repeats its Discover with longer and longer pauses (about 4, 8, 16, 32 seconds). If a protection in the switch (CoPP) limits DHCP, the crowd therefore gets smaller only slowly. Switch the areas on one after the other, and raise this limit in good time.

A consequence: if the DHCP server dies, **nobody notices at first**. Computers with a lease go on working for at least half of the lease time. Only new ones and restarted ones have a problem. This is the reason why "it works for ten, but not for twenty".

**The port gets another VLAN, but the PC keeps the old address.** The link never went down, so the PC noticed nothing. It keeps the lease of the old network, and nothing works. Switch the port off and on (`shutdown`, `no shutdown`), pull the cable for a moment, or type `ipconfig /release` and `/renew`.

**How long should a lease be?** Office with fixed computers: 8 days. Guests, cafés, meetings: 1 hour.

**Before you change the network,** set the lease to a few minutes, and do it **early enough**: a client hears of the new time only when it asks again, after half of the **old** lease. With 8 days, this is at least 4 days before, better 8. Then all computers get the new values quickly.

If the client gets no answer at all, Windows and macOS give themselves an address from **169.254.0.0/16** (**APIPA**, link-local). See this address, and you know: DHCP did not answer. Linux often stays without an address.

### The most important options

| Option | Content |
| --- | --- |
| 1 | Subnet mask |
| **3** | **Default gateway** (router) |
| **6** | **DNS servers** |
| 12 | Name of the client |
| 15 | Domain name |
| 42 | Time servers (NTP) |
| **43** | Things of the maker, for example the address of the controller for access points |
| 50 | The address I would like |
| 51 | Lease time |
| 53 | Type of message |
| 54 | Which server |
| 60 | Kind of client |
| **66, 67** | Server and file for starting from the network (PXE) |
| **150** | Address of the TFTP server for Cisco phones (a list is possible). 66 does the same with one name |
| 82 | Added by a switch or relay: **on which port** the client sits |
| 121 | More static routes |
| **150** | TFTP server for Cisco phones |

**Starting from the network over several subnets:** if the boot server is **another** machine than the DHCP server, the relay needs a second `ip helper-address` for it. And old PCs (BIOS) need another start file than new ones (UEFI).

**An address for the socket, not for the device:** a DHCP server can have a rule for the value of option 82. Then whatever is plugged in at port 7 always gets the same address. This is practical for machines that are often exchanged.

**What an IP phone does after you plug it in:** (1) power by PoE. (2) The number of the voice VLAN, by CDP or LLDP-MED. (3) Address and gateway by DHCP, in the voice VLAN. (4) Option 150 or 66: where is the TFTP server? (5) Load the configuration file there. (6) Register at the telephone server. If it stops, the last step on its display tells you where to look.

**Option 43 for Cisco access points** is written in hexadecimal: `f1` (kind), length in bytes, then the addresses of the controllers. For 192.168.10.5: `f1 04 c0a80a05`, so `option 43 hex f104.c0a8.0a05`. For two controllers the length is `08`.

**Option 121 can be misused.** A foreign DHCP server can give very exact routes such as 0.0.0.0/1 and 128.0.0.0/1. They win against the default route of a VPN, and the traffic goes **around** the tunnel. (And a client that gets option 121 ignores option 3, so the default route must be in 121 too.)

### Scope, pool, exclusion, reservation

A **scope** is the configuration for one network. It contains the **range** (pool), the options and the lease time.

| Part | Example for 10.1.0.0/24 |
| --- | --- |
| Static addresses: router, server, switches | .1 to .49 |
| **Exclusion**: in the range, but never given out | .100 to .110 are printers with a fixed address |
| Pool | .100 to .199 |
| **Reservation**: always the same address for one MAC | Printer 02:00:00:00:00:05 gets .20 |

**Reservation or typing the address into the device?** A reservation is better: all addresses are in one place, you see them all, and you can change them all. Type fixed addresses only into devices that must work without DHCP: routers, switches, the DHCP server itself, DNS servers.

**Phones with changing MAC addresses.** For the DHCP server, a new MAC is a new client. So the pool runs empty faster, and reservations, MAC filters and logs no longer fit. Cures: short leases or a larger pool for Wi-Fi, switch the changing off for the company network (device management), and recognize persons by 802.1X, not by MAC.

**A dock has its own MAC address.** A laptop at a USB-C dock appears with the address of the **dock**. So the reservation belongs to the desk and not to the laptop, and port security sees the dock. Some laptops can lend their own address to the dock (**MAC address pass-through**, a setting in the BIOS). Better for access rules: 802.1X in place of lists of MAC addresses.

**The name leads to the wrong PC.** DHCP gave 10.1.0.57 to another PC, but DNS still says "anna-pc is 10.1.0.57". Prove it: compare `nslookup anna-pc` (it asks DNS for the address of this name, more on the next page) with `ipconfig` on her PC. Cure: let the PC or the DHCP server write the names into DNS by itself (**dynamic updates**; on Windows, `ipconfig /registerdns` does it at once), and let the DNS server throw away old entries (**scavenging**). For a device that must always be found, make a reservation.

**Never type an address by hand that lies in the pool.** Sooner or later, the server gives it to somebody else, and you have a [double address](/networking/06-ethernet-and-arp/).

### A server on Linux

The lab uses dnsmasq. This is the whole configuration:

```text
port=0
log-dhcp
dhcp-authoritative
dhcp-range=set:office,10.1.0.100,10.1.0.150,255.255.255.0,1h
dhcp-option=tag:office,option:router,10.1.0.1
dhcp-option=tag:office,option:dns-server,10.9.0.53
dhcp-option=tag:office,option:domain-name,corp.example
dhcp-host=02:00:00:00:00:05,10.1.0.20,printer
```

- `port=0`: no DNS, only DHCP. `log-dhcp`: write every message to the log.
- `dhcp-authoritative`: "I am the boss of this network." Then it answers unknown requests with NAK at once, instead of staying silent.
- `dhcp-range`: a name (`set:office`), first and last address, mask, lease time.
- `dhcp-option=tag:office,...`: options for this name.
- `dhcp-host`: a reservation: MAC, address, name. This address may lie outside the range.

The leases are in a file:

```console
$ cat /run/netlab/leases
1798018426 02:00:00:00:00:05 10.1.0.20 printer 01:02:00:00:00:00:05
1798018424 02:00:00:00:00:01 10.1.0.145 * 01:02:00:00:00:00:01
```

Columns: end of the lease (seconds since 1970, `date -d @1798018426` translates it), MAC address, IP address, name of the client (`*`: it told none), client ID (`01` stands for Ethernet, then the MAC).

Why .145 and not .100? dnsmasq calculates the address from the MAC. So the same computer usually gets the same address again.

Bigger programs: **Kea** from ISC (follower of the old ISC DHCP, which is no longer maintained), with a database and two servers. On Windows Server: the role "DHCP Server". It must first be authorized in Active Directory, the central directory of a Windows company network ([Mail, files and other services](/networking/25-mail-and-files/)). So not every Windows server can simply begin to give out addresses.

### The relay: DHCP over routers

```scene
title The shout ends at the router. So the router carries it on
p laptop 0,0.5 "PC" "branch"
r router 48,0.5 "Router" "relay"
s book 100,0.5 "DHCP server" "head office"
p -- r
r -- s
step The PC shouts. A router does not pass on shouts. Normally, it would end here. | p>r "I need an address!" orange | hi r
step But as a **relay**, the router writes a normal letter to the server: "Somebody in the branch network needs an address." | r>s "one for 10.1.0.x" | hi s
step The answer comes back the same way. | s>r>p "10.1.0.145" green | hi p
```

A broadcast ends at the router. So without help, you would need a DHCP server in every VLAN. The help is the **relay** on the router:

1. It hears the Discover in its network.
2. It writes **its own address in this network** into the field **giaddr** (Gateway-IP) and sends it as a normal unicast packet to the server.
3. The server looks at giaddr: "10.1.0.1. So the client sits in 10.1.0.0/24." It picks an address from **this** scope.
4. The server answers to the relay, and the relay gives it to the client.

**What must the firewall allow between relay and server?** For the relay: UDP from its address, port 67, to the server, port 67, and back. For the renewals later, the PCs talk to the server directly: UDP from the client networks, port 68, to the server, port 67, and back. If the second rule is missing, the renewals at half of the lease time get no answer. Users often notice nothing, because at 87.5 % the PC asks by broadcast, and the relay helps again. But the firewall log fills with dropped packets, and the reserve time is gone.

On the side of the server, the same Discover looks like this:

```text
10.1.0.1.67 > 10.9.0.10.67: BOOTP/DHCP, Request from 02:00:00:00:00:01, hops 1, Gateway-IP 10.1.0.1
```

**giaddr is the key.** One server can serve 500 VLANs, because this field says which one asks. If the server has no scope for this network, it stays silent. The server also needs a **route back** to the network of the relay.

**Two subnets on one interface:** the relay always writes the **primary** address into giaddr. So the server never uses the scope for the second subnet. Cures: `ip dhcp smart-relay` on the Cisco device (after some tries without an answer, it takes the second address), or join both scopes on the server (**superscope** on Windows, **shared network** elsewhere). Best is one larger subnet or a new VLAN.

**Two gateways with HSRP or VRRP:** put `ip helper-address` on **both**. Both hear the broadcast, and both pass it on with their own real address. So the server sees each Discover twice. This is normal. It recognises the client and offers one address. As gateway, the scope gives the **virtual** address.

### Two servers

One DHCP server is a single point of failure. The possibilities:

| Kind | How it works |
| --- | --- |
| **Split scope** | Both give out different parts, often 80 % and 20 %. Simple. They do not know of each other |
| **Failover, hot standby** | One works, the other takes over. They share the leases |
| **Failover, load sharing** | Both work and share the leases |

**With failover, tell the server when the partner is really dead.** If it only cannot be reached, the other one is careful. It renews the leases of the partner's clients only for a short time, usually **1 hour** (**MCLT**, maximum client lead time). In hot standby, it also has only a small reserve for new devices (on Windows normally 5 %). If the partner does not come back, set the state **partner down**. After the MCLT has passed, the living server owns the whole pool.

In the relay, you enter both servers. The client takes the first offer.

### Rogue servers and DHCP starvation

```guess
? Somebody brings a small Wi-Fi router from home and plugs it into the company network, "for better reception". What can happen?
- Nothing, it is only a router
+ It gives out addresses, too, and half of the office gets a wrong gateway
! Two receptions in one hotel, and one belongs to a stranger. The faster one wins. This is one of the most frequent "mysterious" faults in offices.
```

DHCP has no password. The first answer wins. So **any** device can play DHCP server:

- **By mistake:** somebody connects a home router with a LAN port to the office network. It gives out 192.168.0.x. These computers are cut off.
- **On purpose:** an attacker gives out his own computer as gateway and DNS. All the traffic goes through him.

And the other attack, **DHCP starvation**: a program asks with thousands of invented MAC addresses until the pool is empty. After that, the attacker offers his own.

The protection is on the switch: **DHCP snooping**. Offers and ACKs are allowed only from trusted ports. It is on the page [Local attacks](/networking/31-local-attacks/).

### What about IPv6?

From [IPv6](/networking/13-ipv6/) you know: a computer can build its address itself with router advertisements (SLAAC). **DHCPv6** exists too: ports UDP **546** (client) and **547** (server), four messages Solicit, Advertise, Request, Reply. The default gateway **never** comes from DHCPv6. It always comes from the router advertisement.

### Look at the client

| System | Show | New address |
| --- | --- | --- |
| Windows | `ipconfig /all` (lines "DHCP Enabled", "DHCP Server", "Lease Obtained") | `ipconfig /release`, `ipconfig /renew` |
| Linux with networkd | `networkctl status eth0`, `ip addr` (`dynamic`, `valid_lft` = remaining seconds) | `sudo networkctl renew eth0` |
| Linux with NetworkManager | `nmcli device show eth0` | `sudo nmcli connection up NAME` |
| macOS | `ipconfig getpacket en0` | `sudo ipconfig set en0 DHCP` |

`NAME` is the name of the connection, from `nmcli connection show`. `up` starts it again completely, with a new DHCP request, and works over SSH, too. `nmcli device reapply` is **not** enough: it takes over changed settings, but does not ask the DHCP server again.

The classic program `dhclient`, where it is still installed: `sudo dhclient -r eth0` gives the address back, and `sudo dhclient eth0` asks for a new one.

### On Cisco devices

**A router as server:**

```text
R1(config)# ip dhcp excluded-address 10.1.0.1 10.1.0.49
R1(config)# ip dhcp pool OFFICE
R1(dhcp-config)# network 10.1.0.0 255.255.255.0
R1(dhcp-config)# default-router 10.1.0.1
R1(dhcp-config)# dns-server 10.9.0.53
R1(dhcp-config)# domain-name corp.example
R1(dhcp-config)# lease 8
```

- **Exclusions are configured globally**, not in the pool, and **before** the pool.
- `network` takes the whole network. There is no "from, to".
- `lease 8` = 8 days. `lease 0 12` = 12 hours. Default: 1 day.

**A reservation** is an own small pool:

```text
R1(config)# ip dhcp pool PRINTER
R1(dhcp-config)# host 10.1.0.50 255.255.255.0
R1(dhcp-config)# client-identifier 0100.5056.abcd.ef
R1(dhcp-config)# default-router 10.1.0.1
```

`client-identifier` is `01` (Ethernet) and then the MAC address 0050.56ab.cdef, shifted by the `01`. For devices that send no identifier: `hardware-address 0050.56ab.cdef`.

**As relay:** on the interface **where the clients are**, not on the one to the server.

**`no service dhcp` switches off more than you think:** the DHCP server of the device **and** the relay. Then `ip helper-address` stands in the configuration and does nothing. `service dhcp` (normally on) brings both back.

```text
R1(config)# interface vlan 10
R1(config-if)# ip helper-address 10.9.0.10
```

`ip helper-address` passes on **eight** kinds of UDP broadcasts: time (37), TACACS (49), DNS (53), DHCP (67, 68), TFTP (69) and NetBIOS (137, 138). Switch off what you do not need: `no ip forward-protocol udp 137`.

Why switch them off? Each such broadcast goes to your DHCP server, which can do nothing with it. Useless work, and old broadcasts leave their network where nobody expects them.

**As client** (router at the provider): `ip address dhcp` on the interface. The router then makes a default route by itself from the gateway in the lease, with the distance **254**: `S* 0.0.0.0/0 [254/0]`. So any other default route wins. With `import all` in its own pool, the router passes on the DNS servers that it got from the provider. If this lease is missing, the PCs have an address but no DNS server.

| Check | Shows |
| --- | --- |
| `show ip dhcp binding` | Who has which address, until when |
| `show ip dhcp pool` | How many are given out |
| `show ip dhcp conflict` | Addresses that answered to a ping before they were given out. They are blocked until `clear ip dhcp conflict *` |
| `show ip interface vlan 10` | The line "Helper address is 10.9.0.10" |
| `show dhcp lease` | What the router itself got as a client |
| `debug ip dhcp server events` | Live, only for a short time |

**Exam trap:** the relay is configured, and nothing works. Check: is the helper on the right interface? Does the server have a scope for exactly this network? Does the server have a route back?

**Read the outputs** (typical form, example values):

```text
R1# show ip dhcp binding
IP address      Client-ID/              Lease expiration        Type       State      Interface
                Hardware address
10.1.0.52       0100.5056.ab12.34       Dec 31 2026 09:12 AM    Automatic  Active     Vlan10
10.1.0.50       0100.5056.abcd.ef       Infinite                Manual     Active     Vlan10

R1# show ip dhcp pool OFFICE
Pool OFFICE :
 Total addresses                : 254
 Leased addresses               : 205
 Excluded addresses             : 49
 Current index        IP address range                    Leased/Excluded/Total
 0.0.0.0              10.1.0.1         - 10.1.0.254       205   / 49     / 254

R1# show ip dhcp conflict
IP address        Detection method   Detection time          VRF
10.1.0.77         Ping               Dec 23 2026 08:01 AM
```

- **Binding:** address, MAC with `01` in front, end of the lease. `Automatic` = from the pool, `Manual` = a reservation.
- **Pool:** 205 given out + 49 excluded = 254. **It is full.** New PCs get 169.254.x.x. Cure: a larger network, shorter leases, fewer exclusions. `Current index 0.0.0.0` also says that no next address is free.
- **Conflict:** `Ping` = the router pinged the address before giving it out, and somebody answered. `Gratuitous ARP` = a client complained. So somebody uses .77 with a typed-in address. Find it: `show ip arp 10.1.0.77`, then `show mac address-table address ...`.

**A PC behind a relay gets no address. Step by step:**

1. Does another PC in this VLAN get one? No. In another VLAN? Yes. So the server lives, and the fault is between.
2. `show ip interface vlan 10`: `Helper address is not set`, or a wrong one. Is the interface up/up?
3. Ping from the relay **with the address of this VLAN**: `ping 10.9.0.10 source vlan 10`. Fails: the server has no way back.
4. `debug ip dhcp server packet` on the server. Nothing arrives: routing or access list (UDP 67). `no address pool`: no pool for this network.
5. Everything arrives, still nothing: is the pool full?

**The router itself gets no address** at the provider: `show ip interface brief` says `unassigned`, method `DHCP`. `show dhcp lease` is empty. Check the port (up/up?), `ip address dhcp` on the **right** port, and an access list that blocks UDP 67/68. `renew dhcp g0/1` tries again.

## Worked example

**Problem:** the new VLAN 30 (10.3.0.0/24) for the warehouse. No computer gets an address. VLAN 10 works.

1. **On a client:** 169.254.x.x. So no answer at all.
2. **How far does the Discover come?** `tcpdump -n -i eth0 port 67 or port 68` on the server while the client asks: `10.3.0.1.67 > 10.9.0.10.67 ... Request`. So the client, the VLAN and the relay are good.
3. **Does the server answer?** Nothing leaves. The log: `no address range available for DHCP request via 10.3.0.1`. The server has no scope for giaddr 10.3.0.1.
4. The colleague shows the scope: 10.30.0.0/24. A typing mistake.
5. **Repair**, renew, works: 10.3.0.101.
6. **But the internet does not work.** `ip route` on the client: `default via 10.1.0.1`. The scope was copied from VLAN 10, with its option 3. Correct it to 10.3.0.1, and renew again.

The rule: compare **every** option after copying a scope: range, mask, router, DNS.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

```mermaid
flowchart LR
  pc["pc"] --- sw1["sw1"]
  phone["phone"] --- sw1
  printer["printer"] --- sw1
  sw1 ---|"10.1.0.1"| r1["r1<br/>relay"]
  r1 ---|"10.9.0.0/24"| dhcp["dhcp<br/>10.9.0.10"]
```

1. `sudo ./20-dhcp/setup.sh`
2. `on pc ip addr show eth0`: no address.
3. Second terminal: `on pc tcpdump -v -n -i eth0 port 67 or port 68`. Then ask for an address. `get-address` is a small script that starts the DHCP client `udhcpc` in a node and prints what it got:

   ```console
   $ sudo ./get-address pc
   udhcpc: started, v1.37.0
   udhcpc: broadcasting discover
   udhcpc: broadcasting discover
   udhcpc: broadcasting select for 10.1.0.145, server 10.9.0.10
   udhcpc: lease of 10.1.0.145 obtained from 10.9.0.10, lease time 3600
   address:     10.1.0.145/24
   gateway:     10.1.0.1
   dns servers: 10.9.0.53
   server:      10.9.0.10
   lease time:  3600 seconds
   ```

   "select" is the Request. The second discover comes because the server first tests with a ping if the address is free. That takes up to 3 seconds.
4. Find in the capture: the xid, options 53, 50, 54, 3, 6, and Gateway-IP.
5. `sudo ./get-address printer`: always 10.1.0.20.
6. **The side of the server:** `on dhcp tcpdump -n -v -i eth0 port 67`, ask again. Look at source, target and Gateway-IP.
7. **The log:** `journalctl -u netlab-dhcp -o cat | tail -40`: every message with all options.
8. **The leases:** `cat /run/netlab/leases`.
9. **Without the relay:** `sudo systemctl stop netlab-relay`, `on pc ip addr flush dev eth0`, `sudo ./get-address pc`: `no lease, failing`. **Start the relay again** before you go on: `sudo ./20-dhcp/teardown.sh`, then `sudo ./20-dhcp/setup.sh` builds the lab new.
10. **After a change in the configuration** (`/run/netlab/dhcp.conf`), stop the server and start it again:

    ```text
    sudo systemctl stop netlab-dhcp
    sudo systemd-run --quiet --collect --unit=netlab-dhcp ip netns exec dhcp dnsmasq --keep-in-foreground --log-facility=- --conf-file=/run/netlab/dhcp.conf --dhcp-leasefile=/run/netlab/leases
    ```

11. `sudo ./20-dhcp/teardown.sh`

## Exercises

**Recall**

1. Name the four messages and who sends each.
2. Which ports are used?
3. What does an address 169.254.20.3 tell you?

**Apply**

4. The lease time is 24 hours. When does the client ask its server, and when all servers?
5. Write the Cisco configuration for 10.20.0.0/24: gateway .1, DNS 10.9.0.53, the first 20 addresses not in the pool, 12 hours.
6. In the lab, give the phone a fixed address 10.1.0.30. Its MAC address is shown by `on phone ip link show eth0`. Edit `/run/netlab/dhcp.conf`, then restart the server as in step 10 of the lab.

**Troubleshoot**

7. Two computers have 192.168.0.x, although your network is 10.1.0.0/24. What happened, and how do you find the device?
8. After the DHCP server was rebuilt, users report double addresses. Why?
9. Every client gets an address, but the server has a very long log with `DHCPDECLINE`. What does it mean?

**Design**

10. Hotel: 150 rooms, one /24, guests stay one or two nights with three devices each. What do you change?
11. 40 branch offices: a server in each one, or one in the middle? Name two arguments for each.
12. When do you use a reservation, when an exclusion?

<details>
<summary>Solutions</summary>

1. Discover (client), Offer (server), Request (client), ACK (server).
2. UDP 67 server, UDP 68 client.
3. The computer got no answer from DHCP and gave itself a link-local address.
4. After 12 hours its own server, after 21 hours all.
5. `ip dhcp excluded-address 10.20.0.1 10.20.0.20`, `ip dhcp pool X`, `network 10.20.0.0 255.255.255.0`, `default-router 10.20.0.1`, `dns-server 10.9.0.53`, `lease 0 12`.
6. Add a line `dhcp-host=MAC,10.1.0.30,phone`. After the restart, `sudo ./get-address phone` shows 10.1.0.30.
7. A foreign DHCP server, for example a home router. On a client: read the server address (`ipconfig /all` or option 54), `ping` it, `ip neigh` shows its MAC. Then on the switch `show mac address-table address MAC` shows the port.
8. The list of leases was lost. The new server gives out addresses that are still used. Copy the lease file, or let the server ping before it gives out.
9. Clients found with ARP that the offered address is already used: somebody typed addresses from the pool by hand.
10. 450 devices do not fit into 254 addresses. A bigger network (/22), or several VLANs, a lease of some hours, isolation between guests.
11. In the middle: one place to configure, one log. In the branch: works without the line to the headquarters, and fast. Often: middle with the router as reserve.
12. Reservation: a known device shall always get the same address by DHCP. Exclusion: these addresses are typed in by hand somewhere, so do not give them out.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./20-dhcp/break.sh`, then `sudo ./get-address pc`.

**What the user reports:** "I restarted my pc. I have an address, but nothing works." There are **two** faults. The second one appears only after you have repaired the first.

<details>
<summary>Solution</summary>

1. `get-address` shows `address: 192.168.0.163/24`, `server: 192.168.0.1`. That is not our network and not our server. A **rogue DHCP server**.
2. Find it: `on pc ip neigh`, or `on pc ping -c1 192.168.0.1` and then `on pc ip neigh show 192.168.0.1`: the MAC address 02:00:00:00:00:03 (compare with `on phone ip link show eth0`). Or ask the switch: `on sw1 bridge fdb show | grep MAC` shows the port. It is the phone. On a real network, you now switch off this port. Here: `sudo systemctl stop netlab-rogue`.
3. `sudo ./get-address pc` again: `udhcpc: no lease, failing`. Our own server does not help.
4. `journalctl -u netlab-dhcp -o cat | tail`: `DHCPDISCOVER(eth0) 02:00:00:00:00:01 no address available`. The pool is empty.
5. `cat /run/netlab/dhcp.conf`: `dhcp-range=...10.1.0.100,10.1.0.100`: one single address. `cat /run/netlab/leases`: old-laptop has it, until the year 2100.
6. Repair: set the range to `10.1.0.100,10.1.0.150`, and restart the server (step 10 of the lab). Now `get-address` gives 10.1.0.145.

Why did the foreign server win? It stood in the same network and answered faster. Ours had nothing to offer.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the right order?
- Discover, Request, Offer, ACK
+ Discover, Offer, Request, ACK
- Request, Offer, Discover, ACK
! DORA.

? On which UDP port does the DHCP server listen?
= 67
! The client uses 68.

? Which source address does a Discover have?
= 0.0.0.0
! The client has no address yet.

? What does the relay write into the packet so that the server finds the right scope?
- The MAC address of the switch
+ Its own address in the network of the client (giaddr)
- The DNS server
! The server compares it with its scopes.

? Which option number carries the default gateway?
= 3
! 1 is the mask, 6 is DNS.

? When does the client first try to renew its lease?
+ After 50 % of the time
- After 87.5 %
- At the end
! T1. At 87.5 % it asks all servers.

? A Windows computer has 169.254.7.7. What happened?
- It got a public address
+ It got no answer from a DHCP server
- The DNS server is off
! It gave itself a link-local address (APIPA).

? Which Cisco command makes an interface a DHCP relay? Type it with the address 10.9.0.10.
~ ip helper-address 10.9.0.10
! On the interface where the clients are.

? Why does the client send its Request to all, although it knows the server?
- Because the server has no address
+ So that other servers learn that their offers were not taken
- Because UDP cannot do anything else
! They put the addresses back into the pool.

? A printer shall always get the same address by DHCP. What do you configure?
- An exclusion
+ A reservation
- A relay
! It connects the MAC address with the IP address.
```

## Common mistakes

- **The helper on the wrong interface.**
- **Copied scopes with the old gateway.**
- **Addresses typed by hand inside the pool.**
- **Long leases in guest networks.**
- **Confusing giaddr with the default gateway.**
- **Restarting the client again and again** instead of reading the log of the server.

## In production

- **Clouds:** in AWS, Azure and Google Cloud, virtual machines also get their address by DHCP. But the provider answers, always with the same address. Your own DHCP server does not work there.
- **Kubernetes and Docker** do not use DHCP. The plugin gives out addresses itself.
- **IPAM:** big companies plan addresses in a system (NetBox, Infoblox), and the DHCP servers get their configuration from there.
- **Monitoring:** an alarm at 85 % of the pool, and an alarm for foreign servers.

## Oral questions

1. *Explain how a computer gets its address.* Strong answer: DORA, addresses, ports, xid, options, ARP check. ([The four messages](#the-four-messages))
2. *The DHCP server is down. What do users notice, and when?* Strong answer: nothing at first, renew at 50 %, rebind, new devices at once. ([The lease](#the-lease))
3. *How does one server serve 100 VLANs?* Strong answer: relay, giaddr, scopes, route back. ([The relay](#the-relay-dhcp-over-routers))
4. *What can an attacker do with DHCP?* Strong answer: rogue server, starvation, snooping as protection. ([Rogue servers](#rogue-servers-and-dhcp-starvation))
5. *Only half of the floor has a network. How do you proceed?* Strong answer: which addresses do they have, capture, log, pool, relay. ([Worked example](#worked-example))

## Cheat sheet

| Fact | Value |
| --- | --- |
| Ports | UDP 67 server, 68 client. IPv6: 547, 546 |
| T1, T2 | 50 %, 87.5 % |
| Options | 1 mask, 3 gateway, 6 DNS, 15 domain, 42 NTP, 43 maker, 51 lease, 53 type, 54 server, 66 and 67 PXE, 82 port, 150 TFTP |

| Task | Command |
| --- | --- |
| Watch | `tcpdump -v -n -i IF port 67 or port 68` |
| Windows | `ipconfig /all`, `/release`, `/renew` |
| Cisco server | `ip dhcp excluded-address`, `ip dhcp pool`, `show ip dhcp binding` |
| Cisco relay | `ip helper-address SERVER` |

## Primary sources

- [RFC 2131: DHCP](https://www.rfc-editor.org/rfc/rfc2131), [RFC 2132: options](https://www.rfc-editor.org/rfc/rfc2132), [RFC 8415: DHCPv6](https://www.rfc-editor.org/rfc/rfc8415)
- [dnsmasq manual](https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html), [Kea documentation](https://kea.readthedocs.io/)
- [Cisco: DHCP configuration guide](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/ipaddr_dhcp/configuration/15-mt/dhcp-15-mt-book.html)

```next
You know the four sentences of DHCP, and you recognise 169.254 at first sight.
On the note of the reception stood also the address of the phone book. You use it hundreds of times a day. But who writes this book? It has hundreds of millions of names, and it is **not stored anywhere** as a whole. And still, every question is answered in a blink.
/networking/21-dns/ | DNS
```
