---
title: IPv4 addresses
description: What the numbers mean, how the mask divides them, which addresses are special, and how to set an address on Linux, Windows and macOS.
sidebar:
  label: IPv4 addresses
  order: 4
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0. The Windows, macOS and Cisco commands come from the documentation of their makers and were not run by us.*

```story
Mira bought a second printer and typed the address in by hand. Now a strange thing happens: the laptop in the office can print on it, and the tablet at the counter cannot. Same Wi-Fi, same printer, same café.
She typed one number wrong. Not the address. The small number **behind** it.
```

```guess
? Which of these can never be an IP address?
- 10.0.0.1
- 192.168.200.200
+ 192.168.1.300
! Each part is one byte: eight switches, and all of them together are 255. There is no switch left for 300.
```

## The basics first

### Read an address like a postal address

You know this already from [Two addresses for one device](/networking/00-3-addresses/): an address has a **street** and a **house number**.

```boxes
title 192.168.1.11/24
row
seg 192 | street | orange
seg 168 | street | orange
seg 1 | street | orange
seg 11 | house | purple
```

The number `/24` says how long the street part is. It counts **bits**. Each of the four numbers has 8 bits. So:

```boxes
title The three easy sizes. Learn only these today
row /8: one number is the street
seg 10 | street | orange
seg 1 | house | purple
seg 2 | house | purple
seg 3 | house | purple
row /16: two numbers are the street
seg 172 | street | orange
seg 16 | street | orange
seg 5 | house | purple
seg 9 | house | purple
row /24: three numbers are the street
seg 192 | street | orange
seg 168 | street | orange
seg 1 | street | orange
seg 11 | house | purple
```

The shorter the street part, the **more houses** fit into the street. A `/24` has room for 254 devices, and a `/16` for more than 65 000.

### The same thing in another dress: the mask

Many settings do not ask for `/24`. They ask for a **subnet mask**. It is the same information, written as four numbers:

| Short | Mask | In words |
| --- | --- | --- |
| `/8` | `255.0.0.0` | The first number is the street |
| `/16` | `255.255.0.0` | The first two |
| `/24` | `255.255.255.0` | The first three |

Do you see the pattern? **255 stands above the street, and 0 stands above the house.** 255 means "all eight switches on", so "all eight bits belong to the street".

### What you type into a device

Every device in the world needs the same four values. Here is the laptop at the counter:

```cards
house | Address | `192.168.1.11` Each device has its own.
cable | Mask | `255.255.255.0` The same for everybody in the street.
router | Gateway | `192.168.1.1` The router. It must be **in the same street**.
book | DNS server | `192.168.1.1` The phone book. At home, often the router does this, too.
```

```guess
? Two devices got the same address by mistake. What happens?
- Both work, only slower
+ Messages reach once the one and once the other. Both work badly
- The router repairs it
! Two houses with the same number: the postman cannot know which one is meant. This is called an **address conflict**.
```

### Two addresses that you must not give away

In each street, two house numbers have a special meaning. In `192.168.1.0/24`:

- The **first** one, `192.168.1.0`, is the name of the street itself.
- The **last** one, `192.168.1.255`, means "to everybody in the street", the **broadcast** address.

So 256 numbers exist, and 254 are free for devices: 1 to 254.

### Now solve Mira's riddle

```scene
title The new printer has the address 192.168.1.200, but somebody typed the mask 255.255.255.128
l laptop 5,0 "Office laptop" "192.168.1.150"
r router 48,1.65 "Router" "192.168.1.1"
t tablet 5,1.3 "Tablet" "192.168.1.20"
p printer 95,0.65 "New printer" "192.168.1.200"
l -- p
t -x p
p -x r
step The laptop and the tablet have the right mask. For them, the printer lives in their street. Both can send to it. | l>p ; t>p | hi l,t
step But the printer must **answer**. With its wrong mask, it believes that its street has only the houses 129 to 254. | | hi p
step The office laptop is house 150. "This one is in my street." The answer arrives. | p>l "answer" green | hi l
step The tablet is house 20. "Not in my street! So it must go to the gateway." But the gateway is house **1**. That is not between 129 and 254 either! The printer cannot even reach its gateway. The answer never leaves. | p>r "?" red | hi p,r
```

One wrong number, and the fault looks like magic: it works for some and not for others. Now you know that it is not magic. How a mask such as `255.255.255.128` cuts a street in the middle comes later, on the page about [subnetting](/networking/04-subnetting/).

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Ethernet, switches and ARP](/networking/06-ethernet-and-arp/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A new printer gets the address 192.168.51.200 with the mask 255.255.255.0. All computers are in 192.168.50.0/24. The cable is in, the light is green, and nobody can print. The network team looks for a broken switch for two hours.

One digit was wrong. Whoever can read an address sees it in five seconds.

## Objectives

After this page you can:

- convert between decimal and binary numbers from 0 to 255
- say which part of an address is the network and which part is the host
- calculate the network, the broadcast address and the usable addresses of a prefix
- recognize private, public, loopback, link-local and multicast addresses
- predict whether a host sends a packet directly or to its gateway
- set and check an address on Linux, Windows and macOS

## Prerequisites

- [What is a network?](/networking/01-what-is-a-network/)
- [Layers](/networking/02-layers/)

## Mental model

An IPv4 address is like a phone number with an area code: `030 123456`. The first part says **which city**, and the second part **which phone** in this city. If you call somebody in your own city, you do not need the long-distance network.

With phone numbers, you see the gap. With IP addresses, the gap is invisible. A second value, the **mask**, says where it is:

```text
192.168.50 . 10        mask 255.255.255.0  =  /24
└── city ──┘ └ phone
   network     host
```

Every device in the same network must have the **same first part** and a **different second part**.

## In depth

### The four numbers

An IPv4 address has 32 bits. Nobody can read 32 ones and zeros, so we cut them into four groups of 8 bits. Each group is an **octet** and is written as a normal number from 0 to 255:

```text
11000000 . 10101000 . 00110010 . 00001010
   192   .    168   .     50   .    10
```

Why does it end at 255? Because 8 bits have 2 × 2 × 2 × 2 × 2 × 2 × 2 × 2 = 256 combinations, and we begin with 0. So `192.168.1.300` cannot exist.

### Binary numbers, slowly

Press the switches until it feels easy. This little tool gives you a new task each time:

```try
binary
```

You need this only for numbers from 0 to 255, and there is a simple table for it. In our normal system, the places are worth 100, 10, 1. In the binary system, each place is worth **double** the one to its right:

| Place value | 128 | 64 | 32 | 16 | 8 | 4 | 2 | 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 192 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 168 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| 50 | 0 | 0 | 1 | 1 | 0 | 0 | 1 | 0 |
| 10 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |

**From binary to decimal:** add the values where a 1 stands. `00110010` is 32 + 16 + 2 = 50.

**From decimal to binary:** go from left to right and ask "does it fit?" For 168:

1. Does 128 fit into 168? Yes: write 1. The rest is 168 − 128 = 40.
2. Does 64 fit into 40? No: 0.
3. Does 32 fit into 40? Yes: 1. The rest is 8.
4. 16 into 8? No: 0.
5. 8 into 8? Yes: 1. The rest is 0.
6. 4, 2, 1: no, no, no.

Result: `10101000`. Try it now with 200 and with 77. (They are `11001000` and `01001101`.)

Learn the row **128 64 32 16 8 4 2 1** by heart. Everything about addresses comes from it.

### The mask: where is the gap?

The **subnet mask** has 32 bits too. First come only ones, and then only zeros. Where the mask has a 1, the bit of the address belongs to the **network**. Where it has a 0, the bit belongs to the **host**.

```text
address  192.168.50.10     11000000.10101000.00110010 . 00001010
mask     255.255.255.0     11111111.11111111.11111111 . 00000000
                           └──────── network ───────┘   └ host ┘
```

There are two ways to write the same mask: `255.255.255.0`, or the number of ones: `/24`. The short form is the **prefix length**, and the whole notation `192.168.50.10/24` is called **CIDR** (say "cider", classless inter-domain routing).

Because the ones always stand on the left, an octet of a mask can have only nine values. Learn this table:

| Ones in the octet | Bits | Value |
| --- | --- | --- |
| 0 | `00000000` | 0 |
| 1 | `10000000` | 128 |
| 2 | `11000000` | 192 |
| 3 | `11100000` | 224 |
| 4 | `11110000` | 240 |
| 5 | `11111000` | 248 |
| 6 | `11111100` | 252 |
| 7 | `11111110` | 254 |
| 8 | `11111111` | 255 |

So `/26` is 8 + 8 + 8 + 2 ones: `255.255.255.192`. And `255.255.240.0` is 8 + 8 + 4 = `/20`.

A mask such as `255.255.0.255` is impossible, because the ones would not be together.

### Network address, broadcast address, hosts

Two addresses in every network are reserved:

- **All host bits 0:** the **network address**. It is the name of the whole network, for example in a routing table.
- **All host bits 1:** the **broadcast address**. A packet to it goes to everybody in the network.

For `192.168.50.10/24`:

| | Value |
| --- | --- |
| Network address | `192.168.50.0` |
| First host | `192.168.50.1` |
| Last host | `192.168.50.254` |
| Broadcast address | `192.168.50.255` |
| Number of hosts | 2⁸ − 2 = 254 |

The rule: with `h` host bits, there are **2ʰ − 2** usable addresses. The page [Subnetting](/networking/04-subnetting/) shows how to do this for every prefix, in your head.

**How does a computer find the network?** It lays the mask over the address and keeps only the bits under a 1. This operation is called **AND**: 1 AND 1 is 1, everything else is 0. For whole octets it is easy: under 255 the number stays, and under 0 it becomes 0.

### The most important decision: direct, or to the gateway?

Try it first with your own numbers. Change the size from 24 to 16, and watch the second address suddenly become a neighbour:

```try
street
```

Before a host sends a packet, it asks: "Is the destination in my network?"

```mermaid
flowchart TD
  A["Packet for destination D"] --> B["My network = my address AND my mask"]
  B --> C["Network of D = D AND <b>my</b> mask"]
  C --> E{Equal?}
  E -->|yes| F["Direct: ask with ARP<br/>'who has D?'"]
  E -->|no| G["Send it to the<br/>default gateway"]
```

An example with `192.168.50.10/24`:

- Destination `192.168.50.200`: the network is `192.168.50.0`. The same as mine. **Direct.**
- Destination `192.168.60.10`: the network is `192.168.60.0`. Different. **To the gateway.**

Look at the third box: the host uses **its own** mask for the foreign address. It does not know the mask of the other one. That is why a wrong mask gives strange faults:

| Mistake | What the host believes | Result |
| --- | --- | --- |
| Mask **too short** (`/16` for `/24`) | Far networks are "in my street" | It calls into the street for somebody who lives elsewhere. Nobody answers. **Other networks that begin with the same numbers are unreachable. The rest of the internet works.** Some routers answer for others (**proxy ARP**, [Ethernet and ARP](/networking/06-ethernet-and-arp/)). Then it works anyway, and the mistake stays hidden |
| Mask **too long** (`/25` for `/24`) | Some neighbours are "far away" | It sends their packets to the router. Often the router sends them back into the same network, so it works, but slowly. With a strict router, half of the neighbours are unreachable. **Worst case:** the gateway itself is among the "far" ones, as with the printer of Mira (address .200, mask /25, gateway .1). Then nothing comes back at all |

**The gateway must be in your own network.** Otherwise the host would need a gateway to reach its gateway. Linux refuses such a setting with `Nexthop has invalid gateway`.

### Private and public addresses

```scene
title The same private addresses in a million homes
a house 0,0 "Your home" "192.168.1.x"
b cafe 0,1.2 "Blue Cup" "192.168.1.x"
r1 router 40,0 "Router" "203.0.113.7"
r2 router 40,1.2 "Router" "203.0.113.99"
i internet 95,0.6 "Internet"
a -- r1
b -- r2
r1 -- i
r2 -- i
```

Inside, everybody may use the same private addresses. Outside, each router has an address that exists only once in the world.

There are only about 4.3 billion IPv4 addresses, and there are more devices than that. So some ranges may be used by everybody **inside** their own network. They were defined in RFC 1918:

| Range | Prefix | Addresses | Typical use |
| --- | --- | --- | --- |
| 10.0.0.0 to 10.255.255.255 | `10.0.0.0/8` | 16.7 million | Companies, clouds |
| 172.16.0.0 to 172.31.255.255 | `172.16.0.0/12` | 1 million | Companies, Docker |
| 192.168.0.0 to 192.168.255.255 | `192.168.0.0/16` | 65 536 | Homes, small offices |

Notice the middle one: `172.16` to `172.31`. So `172.32.0.1` is **not** private.

**Private** addresses are like room numbers in a hotel: there is a room 101 in thousands of hotels. This is no problem, as long as nobody writes "room 101" on a letter from outside. On the internet, no router has a route **to** a private address, so such a packet is thrown away.

**And a private address as the sender?** A router on the way looks only at the destination. So a packet **from** 10.0.0.1 can travel some way, if nobody filters it. You see this in [traceroute](/networking/14-routing/): some routers inside a provider answer with a private address. Good networks filter such senders at their border.

**Public** addresses exist only once in the world. They are given out by five regional registries (for example RIPE in Europe and APNIC in Asia), and you get yours from your provider.

A home router has both: a private one inside, a public one outside. It replaces the private sender address with its public one. This is **NAT**, see [NAT](/networking/23-nat/).

### Special addresses

| Address | Name | Meaning |
| --- | --- | --- |
| `127.0.0.0/8`, mostly `127.0.0.1` | **Loopback**, `localhost` | This computer itself. The packets never leave it. If `ping 127.0.0.1` fails, the network software itself is broken |
| `169.254.0.0/16` | **Link-local**, called **APIPA** on Windows | The computer asked for an address with DHCP, nobody answered, and it chose one itself. **If you see it, look for the DHCP problem** |
| `0.0.0.0` | "This host", "any" | As a sender: "I have no address yet". When a program listens: "on all my addresses". `0.0.0.0/0` is every address: the default route |
| `255.255.255.255` | **Limited broadcast** | All in this network. Never passes a router |
| `100.64.0.0/10` | **Shared address space** for CGNAT (carrier-grade NAT: the provider translates addresses for many customers at once, [NAT](/networking/23-nat/)) | Between a provider and its customers. If the outside of your router has it, you share a public address with others |
| `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` | Documentation | For books and examples such as these pages. They never appear in real networks |
| `224.0.0.0/4` | **Multicast** | Groups, 224 to 239 |
| `240.0.0.0/4` | Reserved | Not usable |

**A Windows PC talks all the time to 239.255.255.250, port UDP 1900?** This is **SSDP**, a part of UPnP: the PC looks for devices such as printers and TVs. It is normal noise.

**Four lines in the log of a firewall that look strange and are not:** to `239.255.255.250` port 1900 (SSDP), to `224.0.0.251` port 5353 (mDNS, names without a server), to `10.1.1.255` port 137 (NetBIOS, old Windows names) and to `255.255.255.255` port 67 (DHCP). All are UDP, and all come from normal PCs.

**Two details for later:**

- A **directed broadcast** goes to the last address of **any** network that you name, for example 192.168.7.255. In your own network, this is harmless: a Windows PC with 10.1.1.20 asks 10.1.1.255 for names. But it can also be a *foreign* network. Routers could carry it there, and all hosts would answer at once. Attackers used this for the **Smurf attack**: a ping to such an address, with the address of the **victim** as the sender. Hundreds of hosts answer, all to the victim, who never asked. One small packet becomes a flood. So routers today drop it at the last step (Cisco: `no ip directed-broadcast`, the normal setting).
- In clouds, every server finds data about itself at `169.254.169.254`. This range is good for it because it is **never routed**: the same address works in every network and cannot collide with addresses of customers.

### The old classes

Before 1993, the first number of the address said how large the network was. (Masks came in 1985, but only to divide such a class network inside a company.) This is history, but you will meet the words, and exams ask for them:

| Class | First octet | Old mask | Networks for |
| --- | --- | --- | --- |
| **A** | 1 to 126 | `/8` | Very large organizations |
| **B** | 128 to 191 | `/16` | Large ones |
| **C** | 192 to 223 | `/24` | Small ones |
| **D** | 224 to 239 | none | Multicast |
| **E** | 240 to 255 | none | Reserved |

127 is missing because it is the loopback. A company with 300 computers was too large for a C (254) and got a B (65 534), so nearly everything was wasted. That is why CIDR replaced the classes: today a mask can end at **every** bit. "Classful" means the old way, and "classless" the new one. There was a second reason: with masks of any length, many small networks can be **joined** into one entry ([summaries](/networking/04-subnetting/#the-other-direction-summaries)), so the tables of the internet routers grow more slowly.

### How does a host get its address?

| | **Static** | **Dynamic** (DHCP) |
| --- | --- | --- |
| Who sets it | A person, by hand | A server, automatically |
| Good for | Routers, servers, printers: everything that others must find | Laptops, phones, guests |
| Danger | Typing errors, and the same address given twice | The DHCP server fails |

A good middle way is a **reservation**: DHCP always gives the same address to the same device. See [DHCP](/networking/20-dhcp/).

**An address that exists twice** (duplicate IP address) is a nasty fault: sometimes one device answers, sometimes the other. Windows shows a warning. [Ethernet and ARP](/networking/06-ethernet-and-arp/) shows how to find it.

### Look and set: Linux

```console
$ on pc1 ip addr show eth0
2: eth0@if3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP group default qlen 1000
    link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff link-netns sw1
    inet 192.168.50.10/24 scope global eth0
       valid_lft forever preferred_lft forever
```

| Part | Meaning |
| --- | --- |
| `2: eth0@if3` | Card number 2 with the name `eth0`. `@if3`: a virtual cable, whose other end has number 3 |
| `BROADCAST,MULTICAST` | The card can send to all, and to groups |
| `UP`, `LOWER_UP` | It is switched on, and there is a signal |
| `mtu 1500` | The largest packet |
| `qdisc noqueue`, `qlen 1000` | How packets wait before sending. `noqueue`: they do not, because the cable is virtual |
| `state UP` | It works |
| `group default` | Cards can be put into groups. Not used here |
| `link/ether`, `brd` | The MAC address, and the MAC address for "all" |
| `link-netns sw1` | The other end is in the room `sw1` |
| `inet 192.168.50.10/24` | **The IPv4 address with its prefix** |
| `scope global` | Valid also outside this cable |
| `valid_lft forever` | It does not run out. With DHCP, you see seconds here. `preferred_lft` is the time in which new connections use it |

Change it for a test (it is gone after a restart):

```bash
sudo ip addr add 192.168.50.10/24 dev eth0        # add an address
sudo ip addr del 192.168.50.10/24 dev eth0        # remove it
sudo ip route replace default via 192.168.50.1    # set the gateway
```

**Never forget the `/24`.** `sudo ip addr add 192.168.50.10 dev eth0` without it is no error, but Linux then takes **/32**: a network with one single address. The computer sees no neighbours, and the next command, the default route, fails with `Error: Nexthop has invalid gateway.` In words: "I do not know how to reach this router". Cure: delete the address, add it again with the right length.

`dev` means device, `via` the next router. `replace` sets the route, whether there was one or not. For permanent settings, Ubuntu uses Netplan: see [Permanent configuration](/linux/11-networking/#permanent-configuration-on-ubuntu).

**Two addresses on one card: which one is the sender?** `ip route get 1.1.1.1` shows it behind `src`. Test the other one with `ping -I 10.1.0.6 1.1.1.1` or `curl --interface 10.1.0.6 http://...`. To fix it for a route: `sudo ip route replace default via 10.1.0.1 src 10.1.0.6`. In Netplan, for good: the line `from: 10.1.0.6` at the route, below `to:` and `via:`.

A complete small Netplan file, `/etc/netplan/50-static.yaml`, for a fixed address:

```yaml
network:
  version: 2
  ethernets:
    eth0:
      dhcp4: false
      addresses: [192.168.5.20/24]
      routes:
        - to: default
          via: 192.168.5.1
      nameservers:
        addresses: [192.168.5.10]
```

`dhcp4: false`: do not ask for an address. `addresses`: own address with prefix. `to: default, via`: the gateway. `nameservers`: the DNS server. `sudo netplan try` tests it and goes back by itself after 120 seconds if you do not confirm, which saves you when you lock yourself out. `sudo netplan apply` makes it active at once.

**Why does the card have such a strange name?** `enp3s0` tells its place in the computer: `en` = Ethernet, `p3` = bus 3, `s0` = slot 0. So if you put the card into another slot, it gets another name. Then the Netplan file fits no card any more, and the computer has no network. Change the name in the file. Or let Netplan look for the MAC address: `match:` with `macaddress:`, and `set-name:` for a fixed name.

Ask Linux for its decision:

```console
$ on pc1 ip route get 192.168.50.200
192.168.50.200 dev eth0 src 192.168.50.10 uid 0
    cache
$ on pc1 ip route get 192.168.60.10
192.168.60.10 via 192.168.50.1 dev eth0 src 192.168.50.10 uid 0
    cache
```

The first line has **no `via`**: direct. The second says `via 192.168.50.1`: to the gateway. `src` is the sender address, `uid 0` the user who asked (root), and `cache` has no meaning for you.

### Look and set: Windows

| Task | PowerShell or command prompt |
| --- | --- |
| Short overview | `ipconfig` |
| Everything, with MAC address, DHCP and DNS server | `ipconfig /all` |
| Only the MAC addresses, as a short list | `getmac` |
| Give the DHCP address back, get a new one | `ipconfig /release`, then `ipconfig /renew` |
| Routing table | `route print` |
| Set a fixed address | `New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 192.168.50.10 -PrefixLength 24 -DefaultGateway 192.168.50.1` |
| Set the DNS server | `Set-DnsClientServerAddress -InterfaceAlias "Ethernet" -ServerAddresses 192.168.50.1` |

**Three things about `/release` and `/renew`:**

- `/renew` works only on a card that uses DHCP (`DHCP Enabled: Yes` in `ipconfig /all`). It never changes an address that somebody typed in.
- Do you work on this PC **from a distance**? Then never type `ipconfig /release` alone. The address is gone, and so are you.
- In one line, it works. In the command prompt: `ipconfig /release & ipconfig /renew`. In PowerShell, write `;` in place of `&`. The PC does the second part without you.

With the mouse: Settings, then Network & internet, then your connection, then "IP assignment: Edit". Windows often asks for the **subnet mask** or the **prefix length**. `255.255.255.0` and `24` mean the same.

`ipconfig` output has lines such as `IPv4 Address`, `Subnet Mask` and `Default Gateway`. `Autoconfiguration IPv4 Address . . : 169.254.x.x` means: DHCP did not answer.

**Read `ipconfig /all`.** This is the typical form (shortened, values are an example):

```text
Ethernet adapter Ethernet:
   Physical Address. . . . . . . . . : 00-1A-2B-3C-4D-5E
   DHCP Enabled. . . . . . . . . . . : Yes
   Link-local IPv6 Address . . . . . : fe80::1c2d:3e4f:5a6b:7c8d%12(Preferred)
   IPv4 Address. . . . . . . . . . . : 192.168.50.23(Preferred)
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Lease Obtained. . . . . . . . . . : Monday, 9:02:11
   Lease Expires . . . . . . . . . . : Tuesday, 9:02:11
   Default Gateway . . . . . . . . . : 192.168.50.1
   DHCP Server . . . . . . . . . . . : 192.168.50.1
   DNS Servers . . . . . . . . . . . : 192.168.50.1
```

| Line | Meaning, and what to check |
| --- | --- |
| Physical Address | The MAC address |
| DHCP Enabled | `Yes`: address from a server. `No`: set by hand |
| Link-local IPv6 Address | The automatic IPv6 address. `%12` is the number of the card |
| IPv4 Address, `(Preferred)` | The address is valid. `(Duplicate)` means that somebody else has it too |
| Subnet Mask | Must be the same for all in this network |
| Lease Obtained, Expires | From when to when the address is lent |
| Default Gateway | **Empty?** Then only the own network works |
| DHCP Server | Who gave the address. **An unknown one** is a warning sign |
| DNS Servers | Who translates names |

`Media State . . : Media disconnected` instead of all this means: no cable, or Wi-Fi off.

**A strange extra card:** `Ethernet adapter vEthernet (Default Switch)`. This is a virtual card. Windows makes it for its own virtual machines (Hyper-V, WSL). It has no gateway, and other computers cannot reach this address. If somebody asks "what is your IP address?", take the adapter that has a **default gateway**.

**A small case.** The user can print on the printer beside them, but no web page opens. `ipconfig /all` shows `DHCP Enabled: No` and an empty line at `Default Gateway`. Somebody has set the address by hand and forgotten the gateway. Cure: "IP assignment: Automatic (DHCP)".

**Going back from a fixed address to DHCP?** Windows keeps two separate switches: one for the IP address, one for the DNS server. Set **both** to automatic. Otherwise the PC gets a new address, but still asks the old DNS server.

**The fast way to the old window:** `Win`+`R`, then `ncpa.cpl`. It opens *Network Connections*, with all adapters: switch them on and off, or open their properties.

**Or by command,** as administrator: `netsh interface ip set address "Ethernet" dhcp` for the address, and `netsh interface ip set dns "Ethernet" dhcp` for the DNS server. `"Ethernet"` is the name of the adapter.

**Read the message of the adapter, it already names the layer:**

| Windows shows | Meaning | Next step |
| --- | --- | --- |
| **Network cable unplugged** | The adapter is switched on, but there is no link (layer 1) | Plug, other cable, other socket, switch port. Then test the card with a loopback plug |
| **Disabled** | Somebody switched the adapter off | Right click, *Enable* |
| **Unidentified network**, address 169.254... | Link is there, but no DHCP answer | DHCP server, VLAN |

**A laptop without a network socket?** An adapter from USB (or USB-C) to Ethernet helps, or a dock with a network port. Such an adapter is a network card of its own. So it has its own MAC address and gets its own IP address.

**Four kinds of connections in Windows,** and what you need for each (Settings, Network & internet):

| Connection | Where | What you need |
| --- | --- | --- |
| **Wired** | Ethernet | Only the cable. In companies often 802.1X: "Authentication settings", with a certificate or a user name ([Attacks on the local network](/networking/31-local-attacks/)) |
| **Wireless** (WLAN) | Wi-Fi, Show available networks | Name (SSID), kind of security, password. For a hidden network: "Add network" |
| **VPN** | VPN, Add VPN | Name or address of the server, type (IKEv2, L2TP/IPsec or SSTP: different VPN protocols. The administrator tells you which one, [IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/)), user name. A VPN is a protected tunnel through the internet ([VPN basics and WireGuard](/networking/33-wireguard/)) |
| **WWAN** (mobile network) | Cellular | SIM or eSIM, sometimes a PIN and the **APN** (the name of the access point of the provider). Mark it as a **metered connection** if the data volume is limited |

**A laptop that travels between DHCP and a fixed network:** in the properties of IPv4 there is a second tab, **Alternate Configuration**. The adapter stays on DHCP. Only if **no** DHCP server answers, Windows takes the fixed values from this tab instead of an address from 169.254.0.0/16 (APIPA).

**No IPv4 address at all, not even 169.254?** Look into the properties of the adapter. There is a list with boxes, and `Internet Protocol Version 4 (TCP/IPv4)` may be **unticked**. Then the PC speaks only IPv6.

**For which network does a fixed address count?** A phone keeps the address settings for **each Wi-Fi name** separately. Windows 10 and 11 do the same if you type the address in *Settings* at one Wi-Fi network. But an address that you type in the old window of the **adapter** (`ncpa.cpl`) or by command counts in **every** network.

### Look and set: macOS

| Task | Terminal |
| --- | --- |
| Overview | `ifconfig en0` (the mask is written as `0xffffff00`, which is 255.255.255.0: two characters are one octet, `ff` is 255, `fe` is 254, `00` is 0) |
| Only the address | `ipconfig getifaddr en0` |
| Routing table | `netstat -rn` |
| Names of the network services | `networksetup -listallnetworkservices` |
| Fixed address | `networksetup -setmanual "Wi-Fi" 192.168.50.10 255.255.255.0 192.168.50.1` |
| Back to DHCP | `networksetup -setdhcp "Wi-Fi"` |

**Which card is `en0`?** `networksetup -listallhardwareports` lists all ports of the Mac, each with its device name and MAC address.

**Cable and Wi-Fi at the same time on a Mac:** macOS uses the first *working* connection in its **service order**. If the Mac takes the slow Wi-Fi although the cable is in, put Ethernet at the top: *System Settings*, *Network*, the button with the three dots, *Set Service Order*. In the terminal, `networksetup -listnetworkserviceorder` shows the list and `networksetup -ordernetworkservices` followed by all names in the new order changes it. (Not run by us.)

With the mouse: System Settings, Network, your connection, Details, TCP/IP.

**Read it.** `networksetup -getinfo "Wi-Fi"` gives lines such as these (typical form, example values):

```text
DHCP Configuration
IP address: 192.168.50.31
Subnet mask: 255.255.255.0
Router: 192.168.50.1
Wi-Fi ID: 3c:22:fb:00:11:22
```

`DHCP Configuration` or `Manual Configuration` says where the values come from. `Router` is the default gateway. The DNS servers are shown by `scutil --dns`. In `ifconfig en0`, look at three things: `status: active` (there is a signal), the line `inet` (address, mask, broadcast), and `ether` (MAC address).

**A small case.** The Mac shows the Wi-Fi symbol, but `networksetup -getinfo` gives an address that begins with 169.254. It is connected to the access point, but DHCP did not answer. Turn on another device: if that has the same problem, look at the DHCP server. If not: "Renew DHCP Lease" under TCP/IP.

### Set: a Cisco router or switch

```text
interface GigabitEthernet0/0
 description Office network
 ip address 192.168.50.1 255.255.255.0
 no shutdown
```

`GigabitEthernet` is the kind of port, and `0/0` its place in the device (module 0, port 0). You type these lines in the **configuration mode**, but `show` commands in the normal mode. Both are explained on the page [Switches and routers](/networking/10-network-devices/).

`description` is a note for people. `ip address` takes the address and the **mask in the long form**. `no shutdown` switches the port on, because router ports are off at the start. `show ip interface brief` lists all ports with address and state. How to get to this command line is on the page [Switches and routers: the command line](/networking/10-network-devices/).

## Worked example

**Problem:** a computer has `172.20.14.200/20`. Can it talk directly to `172.20.3.7`? What is its broadcast address?

1. `/20` is 8 + 8 + 4 ones. So the gap lies in the **third** octet, and the mask is `255.255.240.0`.
2. Write the third octets in binary, with the gap after 4 bits:

   ```text
   14 = 0000 | 1110
    3 = 0000 | 0011
   ```

3. Left of the gap, both have `0000`. The first two octets are equal too. So they are in the **same network**, and they talk directly.
4. The network: set all bits right of the gap to 0. The third octet becomes `0000 0000` = 0, and the fourth 0: `172.20.0.0/20`.
5. The broadcast address: set all bits right of the gap to 1. The third octet becomes `0000 1111` = 15, and the fourth 255: `172.20.15.255`.
6. So the hosts go from `172.20.0.1` to `172.20.15.254`. These are 2¹² − 2 = 4094.

Many people say "172.20.14 and 172.20.3 are different, so there is a router in between". That is only true with `/24`. **Without the mask, an address says nothing.**

## Demo lab

```mermaid
flowchart LR
  pc1["pc1 .10"] --- sw1
  pc2["pc2 .20"] --- sw1
  printer["printer .200"] --- sw1
  sw1["sw1<br/>192.168.50.0/24"] --- r1["r1<br/>.50.1 | .60.1"] --- server["server<br/>192.168.60.10"]
```

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

1. `sudo ./03-ipv4-addresses/setup.sh`
2. **Direct and through the gateway.** `on pc1 ip route get 192.168.50.200` and `on pc1 ip route get 192.168.60.10`. Expected: only the second has `via 192.168.50.1`.
3. `on pc1 curl -s http://192.168.50.200/` shows `hello from printer`, and `on pc1 curl -s http://192.168.60.10/` shows `hello from server`.
4. **Give `pc1` a mask that is too short:**

   ```bash
   on pc1 ip addr del 192.168.50.10/24 dev eth0
   on pc1 ip addr add 192.168.50.10/16 dev eth0
   on pc1 ip route replace default via 192.168.50.1
   on pc1 ip route get 192.168.60.10
   ```

   Now there is no `via`: `192.168.60.10 dev eth0 src 192.168.50.10`. With `/16`, the server seems to be in the same street. Why the third line? When the address was deleted, Linux also deleted the gateway that depended on it.
5. `on pc1 curl -sS -m 5 http://192.168.60.10/` fails after about 3 seconds with `Could not connect to server` (`-m 5` waits at most 5 seconds). `on pc1 ip neigh` shows `192.168.60.10 dev eth0 FAILED`: it asked the street, and nobody answered. The printer still works.
6. Repair it: the same commands with `/24` and `/16` exchanged.
7. `sudo ./03-ipv4-addresses/teardown.sh`

## Exercises

**Recall**

1. Which three ranges are private?
2. What does an address from 169.254.0.0/16 tell you?
3. Which two addresses in a network cannot be given to a host?

**Apply**

4. Convert to binary: 172, 224, 99. Convert to decimal: `11010001`, `00101100`.
5. Write as a prefix: `255.255.255.128`, `255.252.0.0`. Write as a mask: `/22`, `/29`.
6. `10.1.200.5/17`: what are the network and the broadcast address?

**Troubleshoot**

7. A PC has 192.168.1.50/24 and the gateway 192.168.2.1. What is wrong?
8. A server reaches the internet and its neighbours, but no other network of the company. The company uses 10.0.0.0/8, and the server has 10.4.7.9 with the mask 255.0.0.0. Explain.
9. `ipconfig` shows `169.254.33.7`. The user says: "But I have an address!" What do you answer, and what do you check?

**Design**

10. You plan the network of a company that will often connect to partners by VPN (a protected tunnel through the internet that joins two private networks). Why is 192.168.1.0/24 a bad choice?
11. Which devices of an office get static addresses or reservations, and why?
12. A colleague wants to use 11.0.0.0/8 inside, "because nobody will notice". What will happen?

<details>
<summary>Solutions</summary>

1. 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16.
2. The host chose it itself, because no DHCP server answered.
3. The network address (all host bits 0) and the broadcast address (all host bits 1).
4. `10101100`, `11100000`, `01100011`. 128 + 64 + 16 + 1 = 209, and 32 + 8 + 4 = 44.
5. `/25`, `/14`. `255.255.252.0`, `255.255.255.248`.
6. `/17`: the gap is after the first bit of the third octet. 200 is `1|1001000`. Network: `1|0000000` = 128, so 10.1.128.0. Broadcast: `1|1111111` = 255, so 10.1.255.255.
7. The gateway is not in the network of the PC. It must be an address in 192.168.1.0/24.
8. With 255.0.0.0, it believes that every address that starts with 10 is in its own street, so it never uses the router for them. Correct the mask.
9. This address does not come from the network. The computer made it up, because DHCP did not answer. Check cable or Wi-Fi, the VLAN, and the DHCP server.
10. Many homes and small companies use it. If both sides of a VPN have the same range, no router can tell them apart. Choose something unusual inside 10.0.0.0/8.
11. Router, switches, access points, servers, printers, cameras: everything that others must find, or that you must reach when DHCP is down.
12. 11.0.0.0/8 is public and belongs to somebody else. Every real service there becomes unreachable for the company, and nobody will understand why.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./03-ipv4-addresses/break.sh`.

**What the users report:** "pc1 and pc2 can't open the server 192.168.60.10. And nobody can print. The printer should be 192.168.50.200."

There are three faults, one on each of `pc1`, `pc2` and `printer`. For each device, look at address, prefix and gateway: `on NODE ip -br addr` and `on NODE ip route`.

<details>
<summary>Solution</summary>

1. **pc1** has `192.168.50.10/16`. So it searches the server in its own street (`ip route get 192.168.60.10` has no `via`). `on pc1 ip addr del 192.168.50.10/16 dev eth0`, then `on pc1 ip addr add 192.168.50.10/24 dev eth0`, then `on pc1 ip route replace default via 192.168.50.1`.
2. **pc2** has the gateway `192.168.50.2`, which does not exist: `on pc2 ip neigh` shows it as `FAILED`. `on pc2 ip route replace default via 192.168.50.1`.
3. **printer** has `192.168.51.200/24`: one wrong digit. `on printer ip addr del 192.168.51.200/24 dev eth0`, then `on printer ip addr add 192.168.50.200/24 dev eth0`, then `on printer ip route replace default via 192.168.50.1`.

Check: `on pc1 curl -s http://192.168.50.200/`, and the same on `pc2`, and both to the server.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many bits has an IPv4 address? Type the number.
= 32
! Four octets of 8 bits.

? Convert `11000000` to decimal.
= 192
! 128 + 64.

? Which prefix is the mask 255.255.255.224? Type it with the slash.
= /27
= 27
! 24 ones and 3 more: 128 + 64 + 32 = 224.

? Which of these addresses is public?
- 172.31.4.4
+ 172.32.4.4
- 10.200.1.1
! The private range ends at 172.31.255.255.

? A host has 192.168.10.5/24. Where does it send a packet for 192.168.11.5?
- Directly to it
+ To its default gateway
- To the broadcast address
! The third octet belongs to the network, and it is different.

? What is the broadcast address of 10.20.30.0/24?
= 10.20.30.255
! All host bits are 1.

? A PC shows the address 169.254.80.3. What is the most likely cause?
- The DNS server is down
+ No DHCP server answered
- The address is used twice
! The PC gave it to itself. Windows calls this APIPA.

? To which class did 150.10.0.0 belong?
- A
+ B
- C
! 128 to 191 was class B, with the mask 255.255.0.0.

? What does `127.0.0.1` stand for?
+ The computer itself
- The default gateway
- All computers
! The loopback address.

? The mask of a host is too short (`/16` for `/24`). What happens?
- Nothing
- It cannot reach its neighbours
+ It searches some far networks in its own street and does not reach them
! It calls with ARP, and nobody answers.
```

## Common mistakes

- **Judging an address without its mask.**
- **172.16 to 172.31, not "everything with 172".**
- **Setting the address and forgetting the gateway,** or the other way round.
- **Giving a fixed address from the range that DHCP gives out.** Sooner or later, two devices have the same one.
- **Using somebody else's public addresses inside.**

## In production

- **Clouds** give each virtual network a private range that you choose at the start and can hardly change later. Plan it: see [Subnetting](/networking/04-subnetting/).
- **Docker** uses 172.17.0.0/16 by default. If your company uses the same range, containers cannot reach these servers.
- **169.254.169.254** is the metadata service in AWS, Azure and Google Cloud: a virtual machine asks there for information about itself.

## Oral questions

1. *What does the mask do?* Strong answer: divides network and host, the AND operation, decides direct or gateway. ([The mask](#the-mask-where-is-the-gap), [the decision](#the-most-important-decision-direct-or-to-the-gateway))
2. *Can two hosts with different masks talk to each other?* Strong answer: each decides with its own mask, so one direction may go direct and the other through the router; often it works by luck. ([The decision](#the-most-important-decision-direct-or-to-the-gateway))
3. *Why are there private addresses?* Strong answer: shortage, RFC 1918, not routed on the internet, NAT at the border. ([Private and public](#private-and-public-addresses))
4. *You see 169.254.x.x. What now?* Strong answer: DHCP failed, check link, VLAN, server, pool. ([Special addresses](#special-addresses))
5. *Why did the classes disappear?* Strong answer: waste, three fixed sizes, CIDR allows every length. ([The old classes](#the-old-classes))

## Cheat sheet

| Fact | Value |
| --- | --- |
| Place values | 128 64 32 16 8 4 2 1 |
| Mask values | 128 192 224 240 248 252 254 255 |
| Usable hosts | 2^(32 − prefix) − 2 |
| Private | 10/8, 172.16/12, 192.168/16 |
| Loopback, link-local, CGNAT | 127/8, 169.254/16, 100.64/10 |
| Multicast, reserved | 224/4, 240/4 |
| Documentation | 192.0.2/24, 198.51.100/24, 203.0.113/24 |

| Task | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Show the address | `ip -br addr` | `ipconfig /all` | `ifconfig` |
| Show the routes | `ip route` | `route print` | `netstat -rn` |
| Renew DHCP | `sudo networkctl renew eth0` | `ipconfig /renew` | `sudo ipconfig set en0 DHCP` |

`networkctl` works where the service systemd-networkd controls the card, as on Ubuntu Server. On an Ubuntu desktop, NetworkManager does it: `nmcli connection up NAME`, and `nmcli connection show` lists the names.

**`unmanaged` in `nmcli device`?** NetworkManager does not touch this card, because something else controls it: systemd-networkd, the old file `/etc/network/interfaces`, or a line that excludes it. Decide for **one** of them and remove the other. Then `sudo nmcli device set enp3s0 managed yes`, and switch the connection on.

**A fixed address with NetworkManager,** stored so that it survives a restart:

```bash
sudo nmcli connection modify NAME ipv4.method manual ipv4.addresses 10.1.1.20/24 ipv4.gateway 10.1.1.1 ipv4.dns 10.1.1.5
sudo nmcli connection up NAME
```

`NAME` is the name of the connection (`nmcli connection show` lists them). `modify` only stores the values: `ipv4.method manual` means "no DHCP", then come address with prefix, gateway and DNS server. `up` applies them.

## Primary sources

- [RFC 791: Internet Protocol](https://www.rfc-editor.org/rfc/rfc791), [RFC 950: subnets](https://www.rfc-editor.org/rfc/rfc950), [RFC 4632: CIDR](https://www.rfc-editor.org/rfc/rfc4632)
- [RFC 1918: private addresses](https://www.rfc-editor.org/rfc/rfc1918), [RFC 3927: link-local](https://www.rfc-editor.org/rfc/rfc3927), [RFC 6598: 100.64.0.0/10](https://www.rfc-editor.org/rfc/rfc6598), [RFC 5737: documentation](https://www.rfc-editor.org/rfc/rfc5737)
- [IANA: special-purpose addresses](https://www.iana.org/assignments/iana-ipv4-special-registry/iana-ipv4-special-registry.xhtml)
- Microsoft: [`ipconfig`](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/ipconfig), [`New-NetIPAddress`](https://learn.microsoft.com/en-us/powershell/module/nettcpip/new-netipaddress)

```next
You can read an address, a mask and a gateway, and you solved a fault that looks like magic.
The laptop knows now: "The printer is in my street." But the switch has never heard of IP addresses. It only knows MAC addresses. So who tells the laptop the MAC address of the printer? It does something surprising: it shouts through the whole network.
/networking/06-ethernet-and-arp/ | Ethernet, switches and ARP
```
