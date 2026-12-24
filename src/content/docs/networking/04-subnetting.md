---
title: Subnetting
description: Divide a network into parts of the right size, calculate any prefix in your head, and plan addresses that you can summarize.
sidebar:
  label: Subnetting
  order: 9
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0. All results on this page were checked with Python's `ipaddress` module.*

```story
The Blue Cup rents the floor above. Mira wants four separate networks: guests, cash desks, cameras, office. The provider's box knows only one: 192.168.1.0/24.
"Then we need four times as many addresses?" No. You need a knife.
```

```guess
? You have one cake and you may only cut pieces **in half**, again and again. Which number of equal pieces is impossible?
- 4
+ 6
- 8
! 1, 2, 4, 8, 16. That is all of subnetting: you can only cut in the middle. If you need 6 pieces, you cut 8 and keep two.
```

## The basics first

Many people are afraid of this page. They learned it with long rows of 0 and 1. You will do it with a cake.

### Cut the street in the middle

A `/24` is a street with 256 numbers, 0 to 255. Cut it in the middle:

```boxes
title The same 256 numbers, cut once, then twice
row /24: one street
seg 0 to 255 | 256 numbers | gray
row /25: two streets
seg 0 to 127 | 128 numbers | blue
seg 128 to 255 | 128 numbers | green
row /26: four streets
seg 0 to 63 | 64 | blue
seg 64 to 127 | 64 | green
seg 128 to 191 | 64 | orange
seg 192 to 255 | 64 | purple
```

Look at the number after the `/`. **Each cut makes it one larger, and the street half as large.** That is the only rule. A larger number is a smaller street. Beginners always expect the opposite.

And do you remember the wrong mask of Mira's printer, `255.255.255.128`? That is exactly this `/25`. The printer believed that it lived in the green half, and that the blue half was another street.

Why does it grow by one? You remember: `/24` counts the bits of the street part. With one more bit, you can say "left half" (0) or "right half" (1).

### Play with it

Move the slider from 24 to 25, 26, 27. Watch the numbers "Network" and "Broadcast". They are the first and the last number of the piece:

```try
subnet
```

### Four streets for Mira

Now divide the 256 numbers for the Blue Cup. Four pieces of 64:

```scene
title One block, four streets, one router between them
r router 50,0 "Router"
g phone 2,1.2 "Guests" ".0 to .63" blue
k box 34,1.2 "Cash desks" ".64 to .127" green
c camera 66,1.2 "Cameras" ".128 to .191" orange
o laptop 98,1.2 "Office" ".192 to .255" purple
r -- g
r -- k
r -- c
r -- o
```

They are now called:

| For | Network | Router | First device | Last |
| --- | --- | --- | --- | --- |
| Guests | `192.168.1.0/26` | `192.168.1.1` | `192.168.1.2` | `192.168.1.62` |
| Cash desks | `192.168.1.64/26` | `192.168.1.65` | `192.168.1.66` | `192.168.1.126` |
| Cameras | `192.168.1.128/26` | `192.168.1.129` | `192.168.1.130` | `192.168.1.190` |
| Office | `192.168.1.192/26` | `192.168.1.193` | `192.168.1.194` | `192.168.1.254` |

Do you miss two numbers in each street? The **first** number is the name of the street, and the **last** one is the loudspeaker for everybody (broadcast). So in a piece with 64 numbers, 62 are free. And one of them is for the **router**: it stands with one foot in each street, and each street needs its own gateway. So there is room for 61 more devices.

```guess
? The office gets the 192.168.1.192/26. Can a laptop there have the address 192.168.1.200?
+ Yes, 200 lies between 193 and 254, and it is not the .193 of the router
- No, it is too large
! You do not calculate. You look between which two borders the number lies. This is the whole method.
```

### The question in every exam

"In which network is `192.168.1.100/26`?" Do it like this:

1. `/26` means pieces of 64.
2. Write down the borders: 0, 64, 128, 192.
3. 100 lies between 64 and 128. So the piece begins at **64**.
4. It ends one before the next border: **127**.

Finished. The network is `192.168.1.64`, and the broadcast address is `192.168.1.127`. No zeros and ones.

You only need the size of the pieces:

```bars
title Numbers in one piece. Each step cuts it in half
/24 | 100 | 256 | gray
/25 | 50 | 128 | blue
/26 | 25 | 64 | green
/27 | 12.5 | 32 | orange
/28 | 6.25 | 16 | purple
```

If this is clear, you know the most important part. Everything below only does the same with larger blocks and pieces of different sizes.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Switches and routers](/networking/10-network-devices/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A company gives every office a /24 because "it is simple". Three years later the cloud team needs 2000 addresses in one piece. There are hundreds of unused ones, but they are scattered in small holes over the whole plan. The team has to renumber eleven offices, at night, for two months.

Subnetting is cutting a cake. Anybody can cut it once. This page shows how to cut it so that the next guest still gets a proper piece. And it is the topic with the most points in every network exam, so we practise it until you are fast.

## Objectives

After this page you can:

- find network, broadcast address and host range of any address in less than 30 seconds
- choose the right prefix for a number of hosts or a number of subnets
- divide a network into parts of different sizes (VLSM) without overlaps
- summarize several networks into one route
- write a wildcard mask
- plan the addresses of a small company

## Prerequisites

- [IPv4 addresses](/networking/03-ipv4-addresses/), with the binary table and the masks

## Mental model

You own a long street with 256 house numbers, 0 to 255. You want separate areas: one for offices, one for guests, one for servers. You draw a line in the middle: 0 to 127 and 128 to 255. If you need smaller areas, you draw a line in the middle of one half again. **You can only cut in the middle.** So the parts always have the size 256, 128, 64, 32, 16, 8, 4, 2 or 1.

```text
/24   |0                              256 addresses                          255|
/25   |0              128               127|128             128              255|
/26   |0     64      63|64     64      127|128     64     191|192     64     255|
/27   |0  32 |32  32 |64  32 |96  32  |128  32 |160 32 |192 32 |224   32    255|
```

Every cut takes one bit from the hosts and gives it to the network. The prefix grows by 1, the number of subnets doubles, and the size halves.

## In depth

### Why divide at all?

One large network for everybody would be easier. There are three reasons against it:

1. **Noise.** Every broadcast reaches every device in the network. With thousands of devices, all of them are busy with other people's questions.
2. **Safety.** Between two networks stands a router or a firewall, and it can say no. Inside one network, everybody reaches everybody, and nobody can control it.
3. **Order.** "Everything in 10.1.20.0/24 is a printer" makes rules, logs and troubleshooting simple.

### The block size: the only trick you need

Take the octet in which the mask is neither 255 nor 0. This is the **interesting octet**. Then:

> **Block size = 256 − mask value**

Networks begin at multiples of the block size: 0, then one block further, and so on.

**Example 1:** `192.168.1.130/26`

1. `/26` is `255.255.255.192`. The interesting octet is the fourth.
2. Block size: 256 − 192 = **64**. Networks begin at 0, 64, 128, 192.
3. 130 lies between 128 and 192. So the network is **192.168.1.128**.
4. The next network begins at 192. The address just before it is the broadcast address: **192.168.1.191**.
5. Hosts: everything in between, **.129 to .190**. That is 64 − 2 = 62.

**Example 2:** the interesting octet is the third: `10.50.77.3/21`

1. `/21` is 8 + 8 + 5 ones: `255.255.248.0`.
2. Block size: 256 − 248 = **8**. In the third octet, networks begin at 0, 8, 16 ... 72, 80.
3. 77 lies between 72 and 80. Network: **10.50.72.0**. (All octets behind the interesting one are 0.)
4. The next network is 10.50.80.0, so the broadcast address is one less: **10.50.79.255**.
5. Hosts: **10.50.72.1 to 10.50.79.254**. That is 2¹¹ − 2 = 2046.

**Example 3:** `172.16.99.9/12`: mask `255.240.0.0`, block size 16 in the second octet. 16 is itself a multiple of 16. Network **172.16.0.0**, broadcast address **172.31.255.255**.

You never have to write down a binary number. For large block sizes, jump: for 200 with the block size 8, first go to 160 (20 × 8), then to 200 (25 × 8).

### The table that you should be able to write from memory

| Prefix | Mask | Block size | Addresses | Hosts |
| --- | --- | --- | --- | --- |
| /24 | 255.255.255.0 | 256 | 256 | 254 |
| /25 | 255.255.255.128 | 128 | 128 | 126 |
| /26 | 255.255.255.192 | 64 | 64 | 62 |
| /27 | 255.255.255.224 | 32 | 32 | 30 |
| /28 | 255.255.255.240 | 16 | 16 | 14 |
| /29 | 255.255.255.248 | 8 | 8 | 6 |
| /30 | 255.255.255.252 | 4 | 4 | 2 |
| /31 | 255.255.255.254 | 2 | 2 | 2 (special) |
| /32 | 255.255.255.255 | 1 | 1 | 1 (one host) |

Write it at the beginning of an exam. It needs one minute: start with `/32 = 1` and double upwards.

The same row repeats in the other octets: `/17` to `/24` have the values 128 to 255 in the third octet, `/9` to `/16` in the second.

| Prefix | Mask | Addresses | A handy comparison |
| --- | --- | --- | --- |
| /23 | 255.255.254.0 | 512 | 2 × /24 |
| /22 | 255.255.252.0 | 1024 | 4 × /24 |
| /21 | 255.255.248.0 | 2048 | 8 × /24 |
| /20 | 255.255.240.0 | 4096 | 16 × /24 |
| /16 | 255.255.0.0 | 65 536 | 256 × /24 |

**/31 and /32.** A cable between two routers needs two addresses, and no broadcast. RFC 3021 therefore allows `/31` for such lines: both addresses are usable. Without it, one takes `/30` and wastes two. `/32` is one single address, used for loopback addresses of routers and in firewall rules. (A router can have an extra card made of software, also called **loopback**, with a normal address. It never goes down with a cable, so other devices use this address to reach the router. It is not the same as 127.0.0.1.)

### From a number of hosts to a prefix

**Question:** "This department has 50 devices, and the gateway is already counted. Which prefix?"

1. Count **devices and gateway**, then add 2 for the network and the broadcast address: 50 + 2 = 52.
2. Take the next power of two that is large enough: 32 is too small, **64** fits.
3. 64 addresses are a `/26`.

Then think: will it grow? Did somebody count the **gateway**? It needs an address too. If a task speaks only of "devices" or "computers", add one. With 61 devices and a gateway, a `/26` is full. With 62 devices, it is too small. In real life, plan with twice of what you need today.

Be careful at the limits: 30 devices and a gateway are 31 hosts. A `/27` has only 30. You need a `/26`.

### From a number of subnets to a prefix

**Question:** "Divide 192.168.10.0/24 into 6 equal subnets."

1. Every borrowed bit doubles the number: 1 bit gives 2, 2 bits give 4, 3 bits give **8**. 6 is not possible, so we take 8.
2. New prefix: 24 + 3 = **/27**. Block size 32.
3. The subnets: .0, .32, .64, .96, .128, .160, .192, .224. Each has 30 hosts. Six are used and two are free.

The formula: `n` borrowed bits give 2ⁿ subnets, and `h` remaining host bits give 2ʰ − 2 hosts each. (Very old books subtract 2 from the subnets too. This was called "subnet zero" and is no longer done.)

### Parts of different sizes: VLSM

```boxes
title Pieces may have different sizes. Cut the large ones first (not to scale)
row
seg Office | /25, 128 numbers | blue | 128
seg Wi-Fi | /26, 64 | green | 64
seg Servers | /28 | orange | 24
seg free | | gray | 40
```

Equal parts waste addresses: a cable between two routers needs 2 addresses, not 30. **VLSM** (variable length subnet masking) means: every part gets its own prefix.

**VLSM needs routers that tell the mask.** If the parts have different sizes, a router must say to its neighbour: "network 10.1.4.0 **with /26**". Protocols that send the mask with every route are called **classless**: RIPv2, EIGRP, OSPF, IS-IS and BGP. The very old **RIPv1** is **classful**. It sends no mask, and the neighbour must guess it: from the mask of its own port, or from the class (the first number). So VLSM does not work with RIPv1.

**The rule: begin with the largest.** Then every next one automatically begins at a multiple of its own size.

**Task:** you have `10.20.0.0/24`. You need: office 100 hosts, Wi-Fi 50, servers 12, a line between two routers. The numbers already contain the gateways.

| Order | Need | +2 | Prefix | Size | Network | Hosts | Broadcast |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Office 100 | 102 | /25 | 128 | 10.20.0.0 | .1 to .126 | .127 |
| 2 | Wi-Fi 50 | 52 | /26 | 64 | 10.20.0.128 | .129 to .190 | .191 |
| 3 | Servers 12 | 14 | /28 | 16 | 10.20.0.192 | .193 to .206 | .207 |
| 4 | Line 2 | 4 | /30 | 4 | 10.20.0.208 | .209 to .210 | .211 |
| | **Free** | | | | 10.20.0.212 to .255 | | |

```mermaid
pie showData
  title 10.20.0.0/24 divided
  "Office /25" : 128
  "Wi-Fi /26" : 64
  "Servers /28" : 16
  "Line /30" : 4
  "Free" : 44
```

How do you get the next network? Take the broadcast address of the last one and add 1.

What if you begin with the smallest? The line gets .0 to .3. Then the office with 128 addresses cannot begin at 4, but only at 0 or 128. It takes 128 to 255, and the rest is cut into pieces. The Wi-Fi must begin at 64. It still fits here, but with more parts it soon does not.

**Overlap** is the worst mistake: `10.20.0.128/26` and `10.20.0.160/27` contain the same addresses. A router refuses this on two of its ports (`overlaps with ...` on Cisco), but on two different routers nobody notices, and some packets go to the wrong place. The check: the range of one part must end before the next one begins.

### The other direction: summaries

```guess
? Four neighbouring streets are 10.1.0.0/24, 10.1.1.0/24, 10.1.2.0/24 and 10.1.3.0/24. Which single line describes exactly these four, and nothing more?
- 10.1.0.0/20
+ 10.1.0.0/22
- 10.1.0.0/26
! Cutting backwards: two /24 are one /23, and two /23 are one /22. The number gets smaller when the area gets larger. (A /20 also contains these four, but twelve foreign streets as well.)
```

You can also join. Four neighbours `10.1.0.0/24`, `10.1.1.0/24`, `10.1.2.0/24` and `10.1.3.0/24` are together exactly `10.1.0.0/22`. A router in another city needs one line instead of four. This is **route summarization** (also aggregation, or supernetting).

When does it work exactly?

1. The number of networks is a power of two: 2, 4, 8.
2. They are neighbours without a gap.
3. The first one begins at a multiple of the whole size.

`10.1.1.0/24` and `10.1.2.0/24` are neighbours, but 1 is not a multiple of 2. They **cannot** become a `/23`. The `/23` networks are 0-1, 2-3, 4-5.

**How to find the summary for any list:** write the interesting octets in binary, and count the bits from the left that are equal everywhere.

```text
10.1.16.0   16 = 000100|00
10.1.17.0   17 = 000100|01
10.1.18.0   18 = 000100|10
10.1.19.0   19 = 000100|11
                 6 equal bits, so 16 + 6 = /22:   10.1.16.0/22
```

If the summary contains more than you have, for example only 16, 17 and 18, then packets for 19 come to you too. You must then throw them away, or they run in a circle between two routers. How does this circle come? Router A sends everything of the summary to B. B does not know 19, so it uses its default route, back to A. A sends it to B again, until the TTL is 0. The cure is a route on B that throws the summary away (`blackhole`, at Cisco `Null0`, see [Routes to nowhere](/networking/14-routing/#routes-to-nowhere)). Real networks are more exact and still win.

**The same idea, used in real life: a full network must grow.** The network `10.1.4.0/24` has no free addresses left. You want to make a `/23` of it, with 510 hosts, without giving every device a new address. The steps, in this order:

1. **Is the neighbour free, and does the start fit?** A /23 must start at an even number in the third part. `10.1.4.0` fits, and `10.1.5.0/24` must be unused. (From `10.1.5.0/24`, you would have to take `10.1.4.0`, the block *below*.)
2. **Some days before:** make the lease time of [DHCP](/networking/20-dhcp/) short, for example one hour. Then all PCs ask soon for the new values.
3. **The gateway** gets the mask `/23`. If there are two gateways, both of them.
4. **Everything that names the old network:** routes, access lists, NAT, objects in the firewall.
5. **The DHCP server:** the scope with the new mask, and the new addresses.
6. **Devices with a fixed address by hand:** printers, servers, cameras. Change the mask on each one.

What happens if you forget a printer? It still believes in `/24`, so for it, a PC at 10.1.5.20 is far away. It sends the answer to the gateway, and the gateway passes it on. It works, by a detour. But the other direction may confuse you in every later search for a fault.

**A quick help when a network is full:** a Cisco router can have two subnets on one port: `ip address 10.1.2.1 255.255.255.0 secondary`, below the normal address. This also helps while you change the addresses step by step. But it stays a help for a short time. Both subnets share one broadcast domain, and traffic between them goes into the router and out again through the same port.

**Do not forget the word `secondary`.** Without it, the second `ip address` command **replaces** the first address at once, without a question. All PCs that still use the old gateway lose the way to other networks.

**Make a subnet smaller, in the right order:** (1) Some days before, cut the DHCP pool to the part that stays, and move devices with a fixed address out of the other part. (2) Wait until the leases above it have run out. (3) Change the mask at the gateway, in the DHCP scope and on every device with a fixed address. (4) Only now create the second network. Before this, the two would overlap, and the router refuses it.

### Wildcard masks

Cisco access lists (rules in a router: which packets may pass, [Firewalls and access lists](/networking/30-firewalls-and-acls/)) and OSPF (routers tell each other their networks, [OSPF](/networking/15-ospf/)) want the mask turned around: 0 means "must be equal", and 1 means "does not matter". This is the **wildcard mask**. Subtract every octet from 255:

```text
  255.255.255.255
- 255.255.255.224      /27
= 0  .0  .0  .31       wildcard
```

`access-list 10 permit 192.168.1.32 0.0.0.31` fits for all addresses from .32 to .63. (`10` is the number of the list, `permit` means "allow", then come address and wildcard mask.) Two short forms: `host 192.168.1.5` is the wildcard 0.0.0.0, and `any` is 255.255.255.255.

### Plan addresses for a company

A good plan can be read. In `10.0.0.0/8`, use the octets as information:

```text
10 . SITE . PURPOSE . HOST
10 .  3   .   20    . 15        site 3 (Pokhara), purpose 20 (printers), device 15
```

| Step | Do this | Why |
| --- | --- | --- |
| 1 | One large block for each site, for example `10.3.0.0/16` | Other sites need only one route to it (a summary) |
| 2 | In every site the same purposes with the same numbers: 10 office, 20 printers, 30 phones, 40 guests, 50 servers, 99 management | You recognize the purpose everywhere, and rules can be copied |
| 3 | Leave gaps: 10, 20, 30, not 1, 2, 3 | A network can grow into the gap |
| 4 | The gateway always in the same place: the first or the last address | Nobody has to look it up |
| 5 | A fixed area inside each network: .1 to .20 devices of the network, .21 to .99 fixed addresses, .100 to .250 DHCP | No address is given twice |
| 6 | Write it down in **one** place | Two lists are always different |

Such a list is called **IPAM** (IP address management). It can be a table at the beginning, and later a program such as NetBox.

Also keep away from ranges that you will meet elsewhere: 192.168.0.0/24 and 192.168.1.0/24 (homes with VPN) and 172.17.0.0/16 (Docker).

### Let the machine check

For real work, use a tool. It makes no arithmetic mistakes:

```bash
sudo apt install ipcalc
ipcalc -n -b 10.50.77.3/21
```

```console
Address:   10.50.77.3
Netmask:   255.255.248.0 = 21
Wildcard:  0.0.7.255
=>
Network:   10.50.72.0/21
HostMin:   10.50.72.1
HostMax:   10.50.79.254
Broadcast: 10.50.79.255
Hosts/Net: 2046                  Class A, Private Internet
```

`-n` switches the colours off, and `-b` hides the binary numbers. `HostMin` and `HostMax` are the first and last host, and `Hosts/Net` is their number. Python can do it everywhere without an installation, also for overlaps and summaries:

```console
$ python3 -c '
import ipaddress as ip
a = ip.ip_network("10.20.0.128/26")
b = ip.ip_network("10.20.0.160/27")
print(a.overlaps(b))
print(list(ip.collapse_addresses(ip.ip_network(f"10.1.{n}.0/24") for n in (16, 17, 18, 19))))
'
True
[IPv4Network('10.1.16.0/22')]
```

`overlaps` answers whether two networks share addresses, and `collapse_addresses` joins neighbours. In an exam, only your head is allowed. So practise below.

## Worked example

**Problem:** a branch office gets `172.16.40.0/22`. Needed: 400 hosts for staff, 180 for guests, 60 for phones, 25 for servers, 10 for management, and two lines between routers.

1. **What do we have?** `/22` is 1024 addresses: 172.16.40.0 to 172.16.43.255.
2. **Sort by size, and find the prefixes:**
   - Staff 400 + 2: next power 512, `/23`
   - Guests 180 + 2: 256, `/24`
   - Phones 60 + 2 = 62: 64, `/26`. Exactly full with 62 hosts, so with a gateway: 61 used of 62. It fits, but it cannot grow. We take `/25`.
   - Servers 25 + 2 = 27: 32, `/27`
   - Management 10 + 2 = 12: 16, `/28`
   - Lines: 2 × `/30`
3. **Does it fit?** 512 + 256 + 128 + 32 + 16 + 4 + 4 = 952 of 1024. Yes.
4. **Place them, the largest first:**

   | Purpose | Network | Range | Broadcast |
   | --- | --- | --- | --- |
   | Staff | 172.16.40.0/23 | 40.1 to 41.254 | 172.16.41.255 |
   | Guests | 172.16.42.0/24 | 42.1 to 42.254 | 172.16.42.255 |
   | Phones | 172.16.43.0/25 | 43.1 to 43.126 | 172.16.43.127 |
   | Servers | 172.16.43.128/27 | 43.129 to 43.158 | 172.16.43.159 |
   | Management | 172.16.43.160/28 | 43.161 to 43.174 | 172.16.43.175 |
   | Line 1 | 172.16.43.176/30 | 43.177 to 43.178 | 172.16.43.179 |
   | Line 2 | 172.16.43.180/30 | 43.181 to 43.182 | 172.16.43.183 |
   | Free | | 43.184 to 43.255 | |

5. **Check:** every network begins at a multiple of its size (128 for servers is 4 × 32, 160 is 10 × 16, 176 is 44 × 4), and nothing overlaps.
6. The headquarters needs only **one** route for the whole office: `172.16.40.0/22`.

## Demo lab

The network from the VLSM example, with real routers:

```mermaid
flowchart LR
  office["office .10<br/>10.20.0.0/25"] --- r1
  wifi["wifi .140<br/>10.20.0.128/26"] --- r1
  r1 ---|"10.20.0.208/30<br/>.209 to .210"| r2
  r2 --- server["server .200<br/>10.20.0.192/28"]
```

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

1. `sudo ./04-subnetting/setup.sh`
2. `on wifi curl -s http://10.20.0.200/` shows `hello from server`.
3. The routes of `r1` are your table from above:

   ```console
   $ on r1 ip route
   10.20.0.0/25 dev office proto kernel scope link src 10.20.0.1
   10.20.0.128/26 dev wifi proto kernel scope link src 10.20.0.129
   10.20.0.192/28 via 10.20.0.210 dev tor2
   10.20.0.208/30 dev tor2 proto kernel scope link src 10.20.0.209
   ```

   Three networks are directly at `r1` (`scope link`). The servers are behind the other router (`via 10.20.0.210`). The word after `dev` is the name of the port.
4. **Decide first, then ask.** Is 10.20.0.140 in the same network as `office` (10.20.0.10/25)? Then check with `on office ip route get 10.20.0.140`. Expected: `via 10.20.0.1`, so no.
5. **A summary.** `on r2 ip route` shows only one route to the left side: `10.20.0.0/24 via 10.20.0.209`. It covers the office and the Wi-Fi. But it also covers `10.20.0.192/28`, which is directly at `r2`. Why is this no problem? The more exact line wins: `/28` before `/24`.
6. `sudo ./04-subnetting/teardown.sh`

## Exercises

**Recall**

1. What is the block size of `/27`, `/20`, `/13`?
2. How many hosts has a `/28`, a `/23`, a `/30`?
3. Why do you begin VLSM with the largest network?

**Apply: ten minutes against the clock.** Find network, first host, last host and broadcast address:

4. `192.168.5.77/27`, `10.0.0.200/29`, `172.18.133.9/18`, `10.99.201.44/22`, `192.0.2.255/31`
5. Which prefix for 5, 29, 31, 500 and 1000 hosts (the gateway is already counted)?
6. Summarize: `192.168.32.0/24` to `192.168.39.0/24`. And: `10.8.4.0/23` with `10.8.6.0/23`.
7. Wildcard masks of `/30`, `/22` and `/16`?

**Troubleshoot**

8. Two hosts, `10.1.1.60/26` and `10.1.1.70/26`, are on the same switch and cannot talk to each other. Why?
9. A router refuses `10.5.8.1/22` because `10.5.10.1/24` already exists on another port. Is it right?
10. A colleague configured `192.168.1.64/26` on a server as its address. What happens?

**Design**

11. Divide `10.60.0.0/23` for: 200 hosts, 100 hosts, 60 hosts, 20 hosts, and 3 router lines.
12. A company has 12 sites with up to 900 devices each and wants to grow to 40 sites. Make a plan inside 10.0.0.0/8 with one summary per site.
13. The cloud team wants a network for 250 containers "exactly". What do you give them, and why not a /24?

<details>
<summary>Solutions</summary>

1. 32; 16 (third octet); 8 (second octet).
2. 14, 510, 2.
3. Large networks may begin only at multiples of their size. If small ones are in the way, there is no such place left.
4. | Address | Network | Hosts | Broadcast |
   | --- | --- | --- | --- |
   | 192.168.5.77/27 | 192.168.5.64 | .65 to .94 | .95 |
   | 10.0.0.200/29 | 10.0.0.200 (a network address!) | .201 to .206 | .207 |
   | 172.18.133.9/18 | 172.18.128.0 | 128.1 to 191.254 | 172.18.191.255 |
   | 10.99.201.44/22 | 10.99.200.0 | 200.1 to 203.254 | 10.99.203.255 |
   | 192.0.2.255/31 | 192.0.2.254 | both, .254 and .255 | none |
5. /29 (6), /27 (30), /26 (62), /23 (510), /22 (1022).
6. `192.168.32.0/21` (8 networks, and 32 is a multiple of 8). `10.8.4.0/22`.
7. `0.0.0.3`, `0.0.3.255`, `0.0.255.255`.
8. Block size 64: .60 is in the network .0, and .70 is in the network .64. They need a router, or the same mask of /25 or shorter.
9. Yes. `10.5.8.0/22` goes from 10.5.8.0 to 10.5.11.255 and contains 10.5.10.0/24.
10. .64 is the network address of `192.168.1.64/26`. It must not be given to a host. Many systems refuse it, others behave strangely.
11. For example: `10.60.0.0/24` (200), `10.60.1.0/25` (100), `10.60.1.128/26` (60), `10.60.1.192/27` (20), `10.60.1.224/30`, `.228/30`, `.232/30`. Rest free: .236 to .255.
12. One `/16` per site: 10.1.0.0/16, 10.2.0.0/16 and so on. There is room for 256 sites, and inside each one for 256 networks of /24. A `/20` for each site (4096 addresses) would also be enough. Every other site needs only one route.
13. A /24 has 254 hosts, and with a gateway only 253. (Clouds reserve more: AWS and Azure take 5 addresses from every subnet, so 251.) It cannot grow, and a new version is often started before the old one ends, so both need addresses. Give a /23 or more.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./04-subnetting/break.sh`.

**What the users report:** "The server 10.20.0.200 is gone. Neither the office nor the Wi-Fi can open its page. The server team says that the server is fine."

There are two faults. Compare every prefix with the table in the section about VLSM.

<details>
<summary>Solution</summary>

1. **The office** gets an error at once. `on r1 ip route` shows `10.20.0.192/29 via 10.20.0.210`. A `/29` has only 8 addresses: .192 to .199. The server .200 is outside, so `r1` has no way to it. Somebody typed 29 for 28. `on r1 ip route add 10.20.0.192/28 via 10.20.0.210`, then `on r1 ip route del 10.20.0.192/29 via 10.20.0.210`.
2. **The Wi-Fi** still waits and then fails. `on wifi ip -br addr` shows `10.20.0.140/25`. With `/25`, its street goes from .128 to .255, so it looks for .200 directly: `on wifi ip route get 10.20.0.200` has no `via`. Set `/26`: `on wifi ip addr del 10.20.0.140/25 dev eth0`, `on wifi ip addr add 10.20.0.140/26 dev eth0`, `on wifi ip route replace default via 10.20.0.129`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the network address of 10.1.1.100/28? Type it without the prefix.
= 10.1.1.96
! Block size 16. 96 is 6 × 16, and the next one begins at 112.

? What is the broadcast address of 172.16.20.0/23?
= 172.16.21.255
! Block size 2 in the third octet. The next network is 172.16.22.0.

? How many usable hosts has a /27? Type the number.
= 30
! 32 − 2.

? You need 65 host addresses including the gateway. Which prefix is the smallest that fits?
- /26
+ /25
- /24
! A /26 has only 62.

? Into how many /28 networks can a /24 be divided? Type the number.
= 16
! 4 borrowed bits, 2 to the power of 4.

? Which summary covers exactly 192.168.4.0/24 to 192.168.7.0/24?
- 192.168.4.0/21
+ 192.168.4.0/22
- 192.168.0.0/22
! Four networks are 2 bits, and 4 is a multiple of 4.

? What is the wildcard mask of 255.255.255.240?
= 0.0.0.15
! 255 − 240 = 15.

? Are 10.0.0.62/26 and 10.0.0.65/26 in the same network?
- Yes
+ No
! The border is at 64.

? Which prefix do modern routers use for a line between two of them without wasting addresses?
- /32
+ /31
- /29
! RFC 3021. Both addresses can be used.

? In which order do you place networks with VLSM?
+ The largest first
- The smallest first
- The order does not matter
! Then each one begins at a multiple of its own size.
```

## Common mistakes

- **Forgetting the gateway** when counting the hosts.
- **Networks that begin at a wrong place,** such as `10.0.0.32/26`. This is a host inside `10.0.0.0/26`.
- **Joining neighbours that do not belong together:** .1 and .2 are not a /23.
- **Planning too small.** Private addresses cost nothing. Renumbering costs weeks.
- **Two lists of addresses.** Keep one.

## In production

- **Cloud:** a virtual network gets one block (for example `10.40.0.0/16`), and every availability zone a part of it. The block must not overlap with the company or with other clouds, or you can never connect them.
- **Kubernetes** needs three separate ranges: nodes, pods and services. A `/24` of pods for each node is typical, so a cluster with 200 nodes needs at least a `/16` for its pods.
- **Firewalls:** rules for summaries stay short. This works only if the plan was made in blocks.

## Oral questions

1. *Find the network of 10.33.147.8/19, and think aloud.* Strong answer: mask 224 in the third octet, block size 32, 147 is between 128 and 160, so 10.33.128.0, broadcast 10.33.159.255. ([The block size](#the-block-size-the-only-trick-you-need))
2. *Why not simply one /16 for all?* Strong answer: broadcasts, safety, order. ([Why divide](#why-divide-at-all))
3. *What is VLSM and why does the order matter?* Strong answer: different prefixes in one block, largest first, multiples of the size. ([VLSM](#parts-of-different-sizes-vlsm))
4. *When may you summarize, and what is the danger?* Strong answer: power of two, neighbours, right start; a too large summary attracts foreign traffic. ([Summaries](#the-other-direction-summaries))
5. *Draw an address plan for ten branches.* Strong answer: one block per site, same purposes, gaps, gateway rule, documentation, no overlap with homes and Docker. ([Plan](#plan-addresses-for-a-company))

## Cheat sheet

| Step | Rule |
| --- | --- |
| Block size | 256 − mask value in the interesting octet |
| Network | The largest multiple of the block size that is not above the address |
| Broadcast | The next network minus 1 |
| Hosts | 2^h − 2 |
| Subnets | 2^(borrowed bits) |
| Wildcard | 255 − every octet of the mask |
| VLSM | Largest first; next network = last broadcast + 1 |
| Summary | Count equal bits from the left |

```text
/25 128   /26 64   /27 32   /28 16   /29 8   /30 4   /31 2   /32 1
```

## Primary sources

- [RFC 4632: CIDR](https://www.rfc-editor.org/rfc/rfc4632), [RFC 1878: table of all masks](https://www.rfc-editor.org/rfc/rfc1878), [RFC 3021: /31 on lines between routers](https://www.rfc-editor.org/rfc/rfc3021)
- [Python `ipaddress`](https://docs.python.org/3/library/ipaddress.html)
- [`ipcalc`](https://manpages.ubuntu.com/manpages/resolute/en/man1/ipcalc.1.html)
- [AWS: reserved addresses in a subnet](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html), [Azure: the same question](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-faq)

```next
You can cut a network into pieces and find the right piece for any address, in your head.
Until now, all boxes worked without you. But four networks on one device need somebody who **tells** the device what to do. It has no screen, no mouse, and it speaks its own language. Time to log in.
/networking/10-network-devices/ | Switches and routers
```
