---
title: BGP and the internet
description: How the internet is built, autonomous systems, how BGP chooses a path, steering traffic, faults, hijacks and RPKI.
sidebar:
  label: BGP and the internet
  order: 17
---

*Tested on Ubuntu 26.04.1 LTS with FRRouting 10.5.1. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
4 October 2021. For about six hours, Facebook, Instagram and WhatsApp disappear from the internet. The servers run. The buildings stand. But no router in the world knows the way there any more.
Employees could not even open some doors in the office, because the door system needed the network. One wrong command had withdrawn the signs to Facebook from the whole world.
```

```guess
? Who tells all the routers of the world that Facebook lives "over there"?
- A central office in the USA
+ Facebook itself. And all others believe it and pass it on
- Google
! There is no central office. Each network calls out its own addresses, and the neighbours spread the news. This works surprisingly well, and sometimes terribly badly.
```

## The basics first

### Countries and borders

You know how routers **inside** a company find their way: OSPF, a common map, the lowest cost. That works because all routers belong to the same owner.

The internet has about 80 000 owners. Each one runs its own network, its own "country". Such a country is called an **autonomous system**, or AS, and it has a number:

```scene
title Each cloud is a country with its own government
a cafe 0,0.8 "Blue Cup" "AS 65001"
b cloud 38,0 "Provider 1" "AS 65010"
c cloud 38,1.6 "Provider 2" "AS 65020" green
d cloud 70,0.8 "Large network" "AS 65030" purple
e server 100,0.8 "Website"
a -- b
a -- c
b -- d
c -- d
d -- e
```

No country shows its whole map to the others. It only says at the border: "**You can reach these addresses through me.**" The language that they speak at the border is **BGP**, border gateway protocol.

### Good news travels, stamp by stamp

```scene
title How the world learns where a network lives
s server 0,0.6 "AS 65030" "203.0.113.0/24"
p cloud 50,0.6 "AS 65010"
b cafe 100,0.6 "AS 65001"
s -- p
p -- b
step AS 65030 calls to its neighbour: "203.0.113.0/24 lives with me." It puts its own stamp on the message. | s>p "way: 65030" | hi s
step The neighbour passes it on and adds **its** stamp. | p>b "way: 65010, 65030" green | hi p
step Now AS 65001 knows two things: the network exists, and the way there goes through 65010, and then 65030. | | hi b
step The packets travel in the other direction. | b>p>s "packets" orange | hi s
```

This list of stamps is called the **AS path**. It does two jobs:

1. **It shows the length.** Two stamps are normally better than five.
2. **It protects against circles.** If I find my own stamp in a message, it has already been with me. I throw it away.

### Not the shortest way, but the wanted one

Inside your company, you want the fastest way. Between companies, the question is: **who pays?** If you have a cheap and an expensive provider, you want to send as much as possible through the cheap one, even if the way is longer.

So BGP is a language of **wishes and rules**. You can say: "I prefer provider 1." And: "To provider 2, I tell only my own addresses."

```guess
? You have two providers. You tell provider 2 by mistake: "I know the way to everything that provider 1 knows." What can happen?
- Nothing
+ Strangers suddenly send their traffic through your small line
- Your internet gets faster
! You have offered yourself as a transit country. This is a **route leak**. It really happens, and it has already slowed down large parts of the internet.
```

### The weakness

Did you notice the word "believe"? A network calls "these addresses live with me", and the neighbours normally believe it. What if somebody **lies**, or makes a typing mistake? Then the world sends its packets to the wrong place. This is a **hijack**. Today, there is a kind of ID card for addresses that helps against it: **RPKI**. It is explained below.

When do you need BGP yourself? With two providers, in large data centres, and for some cloud connections. A single café with one line does not need it. But everything you do on the internet depends on it.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [TCP and UDP](/networking/18-tcp-and-udp/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

On 4 October 2021, Facebook, WhatsApp and Instagram disappeared from the internet for about six hours. The servers were running. But a wrong command had cut the backbone of the company, and its routers took back the message "Facebook is here". For the rest of the world, the addresses did not exist any more. Even the door locks of the offices failed.

This message is spoken in **BGP** (Border Gateway Protocol). It holds the internet together. You meet it also in smaller places: with two providers, on dedicated lines to a cloud, in data centres and in Kubernetes.

## Objectives

After this page you can:

- explain what the internet consists of: autonomous systems, transit, peering, exchanges
- say what BGP exchanges, and why it is so different from OSPF
- read `show bgp` output field by field
- predict which path wins, and steer traffic in both directions
- filter correctly, so that you do not break the internet
- explain hijack, leak and RPKI

## Prerequisites

- [Routing](/networking/14-routing/)
- [OSPF](/networking/15-ospf/)

## Mental model

The internet is not one network. It is about 80 000 independent **countries**, each with its own government. Such a country is an **AS** (autonomous system): a provider, a university, Google, a big company. It has a number (**ASN**).

Inside a country, you use OSPF and look for the **shortest** road. Between countries, other things count: contracts, money, politics. "I send my trucks through Switzerland, because there I have a contract, although the way through Austria is shorter."

A BGP message is like a **stamped travel document**: "203.0.113.0/24 is reachable through me. The way: country 65010, then 65030." Every country that passes it on adds its stamp. This list is the **AS path**. If a country sees its own stamp, it throws the document away: a circle.

```mermaid
flowchart LR
  pc["pc<br/>198.51.100.10"] --- r1["r1<br/>AS 65001<br/>your company"]
  r1 --- isp1["isp1<br/>AS 65010"]
  r1 --- isp2["isp2<br/>AS 65020"]
  isp1 --- web["web<br/>AS 65030"]
  isp2 --- web
  web --- server["server<br/>203.0.113.10"]
```

## In depth

### How the internet is built

| Word | Meaning |
| --- | --- |
| **IANA**, then **RIR** | Who gives out addresses and AS numbers. IANA divides among five regions: RIPE NCC (Europe, Middle East), ARIN (North America), APNIC (Asia, Pacific), LACNIC (Latin America), AFRINIC (Africa) |
| **ASN** | 1 to 4 294 967 295 (32 bits). Private: 64512 to 65534, and 4200000000 and up. For examples: 64496 to 64511 |
| **Transit** | You **pay** a provider. It carries you to the whole internet |
| **Peering** | Two networks exchange their **own** traffic directly, often for free |
| **IXP** (internet exchange point) | A big switch in a data centre where hundreds of networks meet for peering: DE-CIX in Frankfurt, AMS-IX, LINX |
| **Tier 1** | A network that reaches everything only by peering and pays nobody. About a dozen |
| **Multihoming** | One company with two or more providers |
| **PI, PA addresses** | Provider independent: they belong to you. Provider aggregatable: borrowed from the provider, gone when you change |

**The route server at an exchange point:** in place of 300 sessions with 300 members, you build **one** session with the route server, and it tells you the routes of many. The data do not go through it. It leaves the next hop unchanged, so your packets go directly to the other member, over the big switch. The price: you have less control for each partner. And the session can be up although the way to one member is broken.

**A customer with a private AS number:** this number must not appear in the internet. Why? Private numbers (64512 to 65534) are like private IP addresses: many companies use the same one at the same time. So a path with such a number says nothing about who it is, and many networks refuse it. `neighbor 192.0.2.1 remove-private-as` toward the provider takes it out of the path.

The full table of the internet has about a million IPv4 routes and more than 200 000 for IPv6. The smallest pieces that are accepted worldwide are **/24** (IPv4) and **/48** (IPv6).

**Do you need all of it?** With two providers, you can ask each one for:

| You get | Needs | You can choose the exit |
| --- | --- | --- |
| Only a **default route** | A small router | Only "all over A" or "all over B" |
| Default and the routes of the provider **and its customers** | A middle one | For these near targets the shortest way, the rest by default |
| The **full table** | Memory and FIB for more than a million routes, from each provider | For each target |

For a company with one web shop, the first or the second is usually enough.

### What makes BGP different

- **Neighbours are typed by hand.** BGP does not search. "My neighbour is 10.0.10.2, AS 65010."
- **It runs on TCP, port 179.** So lost messages are repeated. **Both** neighbours try to open this connection, and either may be first. So a firewall between them must allow target port 179 in both directions.
- **Path vector:** not distances, but whole paths.
- **Rules before shortness.** Every AS decides itself what it accepts, prefers and passes on.
- **Slow on purpose.** It must be stable with a million routes.

| | eBGP | iBGP |
| --- | --- | --- |
| Between | **Different** AS | Routers of the **same** AS |
| Distance (AD) | 20 | 200 |
| Neighbour | Directly connected (TTL 1) | Anywhere inside, usually loopback addresses |
| Adds its number to the path | Yes | No |
| Next hop | Becomes the sender | **Stays unchanged** (`next-hop-self` changes it) |
| Passes routes on to other iBGP neighbours | | **No** |

**Sessions between loopback addresses** need two extra lines: `neighbor X update-source Loopback0` (the sender must be the address that the other side expects; needed for iBGP too), and with eBGP `neighbor X ebgp-multihop 2`, because normally the TTL is 1.

The last line is the protection against circles inside an AS, where the path does not grow. The consequence: every iBGP router needs a session to every other one (**full mesh**). With many routers, you use a **route reflector**, which may pass them on.

**One company, one AS number, many places.** The offices are joined by a provider and all use AS 65010. Now each office throws away the routes of the others, because it sees its own number in the path: the protection against circles hits the wrong one. Three cures: the customer allows it (`neighbor X allowas-in`), the provider replaces the number (`as-override`), or each office gets its own private AS.

How many sessions is a full mesh? n × (n − 1) ÷ 2: with 10 routers 45, with 100 routers 4950. The **rules of a route reflector:** what comes from a *client* goes to all, what comes from a *non-client* goes to clients (and to eBGP neighbours), but not to other non-clients. What comes from eBGP goes to all. Against circles it adds two marks (`Originator ID`, `Cluster List`). Another way is a **confederation**: divide the AS into small inner ones.

Why iBGP at all, if there is OSPF? OSPF brings you to the exit of your own network. iBGP tells all your routers **which** exit is the right one for each of a million routes. OSPF could not carry so many.

### The messages and states

Four messages: **Open** (introduction: AS, router ID, hold time), **Update** (new and removed routes), **Keepalive** (I am alive, every 60 s, hold time 180 s), **Notification** (an error, and the session ends). (The lab uses 3 and 9 seconds, so that you do not have to wait so long.)

**Different timers are no problem.** In OSPF, they prevent the neighbourship. In BGP, both take the **smaller** hold time: 180 and 30 gives 30 seconds, and a keepalive every 10.

**Established, and every three minutes it breaks?** Think of the MTU. Open and Keepalive are small and pass. Then comes the first full Update of 1500 bytes and is lost. TCP repeats it, in vain. All later Keepalives stand **behind** it in the same TCP stream, so they never arrive. After 180 seconds, the hold time ends, and everything starts again. Test it with `ping PEER size 1500 df-bit`. The cure: the right MTU, or smaller segments with `ip tcp adjust-mss 1360`.

| State | Meaning | If it hangs here |
| --- | --- | --- |
| Idle | Not trying at the moment | No route to the neighbour, switched off, or waiting after an error |
| Connect, **Active** | Tries to open TCP | **Active sounds good but is bad.** The neighbour does not answer: address, firewall, port 179 |
| OpenSent, OpenConfirm | Introduction | Wrong AS number, password, capabilities (the list of abilities that both announce, for example IPv6) |
| **Established** | Works | |

```console
$ sudo ./cli r1 -c "show bgp summary"

IPv4 Unicast Summary:
BGP router identifier 1.1.1.1, local AS number 65001 VRF default vrf-id 0
BGP table version 2
RIB entries 3, using 384 bytes of memory
Peers 2, using 47 KiB of memory

Neighbor        V         AS   MsgRcvd   MsgSent   TblVer  InQ OutQ  Up/Down State/PfxRcd   PfxSnt Desc
10.0.10.2       4      65010        10         9        2    0    0 00:00:16            1        1 isp1
10.0.20.2       4      65020        10         9        2    0    0 00:00:16            1        1 isp2
```

| Column | Meaning |
| --- | --- |
| Neighbor, V, AS | Address, BGP version (always 4), its AS |
| MsgRcvd, MsgSent | Counted messages |
| TblVer | Which version of our table it has got |
| InQ, OutQ | Messages that wait. Should be 0 |
| Up/Down | Time since the last change |
| **State/PfxRcd** | A **word** (`Active`, `Idle`) = not connected. A **number** = connected, and so many routes received. **0 routes** = connected, but it sends nothing |
| PfxSnt | Routes that we sent |
| Desc | Our description |

The head lines: our router ID and AS, the version of the table, and the memory in use.

### The table

```console
$ sudo ./cli r1 -c "show bgp ipv4 unicast"
BGP table version is 2, local router ID is 1.1.1.1, vrf id 0
Default local pref 100, local AS 65001
Status codes:  s suppressed, d damped, h history, u unsorted, * valid, > best, = multipath,
               i internal, r RIB-failure, S Stale, R Removed
Nexthop codes: @NNN nexthop's vrf id, < announce-nh-self
Origin codes:  i - IGP, e - EGP, ? - incomplete
RPKI validation codes: V valid, I invalid, N Not found

     Network          Next Hop            Metric LocPrf Weight Path
 *>  198.51.100.0/24  0.0.0.0                  0         32768 i
 *>  203.0.113.0/24   10.0.10.2                              0 65010 65030 i
 *                    10.0.20.2                              0 65020 65030 i

Displayed 2 routes and 3 total paths
```

From the many codes at the top, one more is worth knowing: **`r`, RIB-failure**. The route is good for BGP, but in the routing table stands another one for the same network with a better distance, for example a static one. The rest you can ignore for now.

- **`*`** valid, **`>`** the best. For 203.0.113.0/24, there are two paths. The first is used, the second waits.
- **Next Hop:** the neighbour router. `0.0.0.0`: that is me.
- **Metric:** the MED (see below). **LocPrf:** local preference, empty = 100. **Weight:** only on this router; own routes have 32768.
- **Path:** read from left to right: next AS first, origin last. `65010 65030`: over 65010 to 65030.
- The **`i`** at the end is the origin: somebody typed `network`. `?` means: came from another protocol by redistribution.

**Is a route with `r` still told to others?** Yes, normally. It is still the best way for BGP. If you wanted the other source (for example a static route), the `r` is harmless.

**Only the best path is passed on.** A BGP router may know five ways to a network, but it tells its neighbours only **one**: the one with `>`. So a neighbour never sees everything that you see.

### Which path wins?

BGP compares step by step, and the first difference decides:

| Step | Attribute | Better | Range |
| --- | --- | --- | --- |
| 1 | **Weight** (Cisco, FRR) | Higher | This router only |
| 2 | **Local preference** | Higher | The own AS |
| 3 | Own route | Before a foreign one | |
| 4 | **AS path** | Shorter | |
| 5 | Origin | i before e before ? | |
| 6 | **MED** | Lower | Same neighbour AS |
| 7 | eBGP before iBGP | | |
| 8 | Cost to the next hop (OSPF) | Lower | "Hot potato": out at the nearest exit |
| 9 | Oldest route, then smallest router ID, then smallest address | | Tie-break |

A memory help: **"We Love Oranges AS Oranges Mean Pure Refreshment"** (weight, local preference, originated, AS path, origin, MED, paths eBGP, router ID). It leaves out step 8, the cost to the next hop, which comes just before the router ID.

Ask why one is the best:

```console
$ sudo ./cli r1 -c "show bgp ipv4 unicast 203.0.113.0/24"
Paths: (2 available, best #1, table default)
  Not advertised to any peer
  65010 65030
    10.0.10.2 from 10.0.10.2 (10.10.10.10)
      Origin IGP, valid, external, best (Router ID)
      Last update: Wed Dec 23 07:50:06 2026
  65020 65030
    10.0.20.2 from 10.0.20.2 (20.20.20.20)
      Origin IGP, valid, external
      Last update: Wed Dec 23 07:50:06 2026
```

`best (Router ID)`: everything was equal, only the smaller router ID (10.10.10.10) decided. That means: **chance**. A good administrator does not leave it to chance.

### Steer the traffic

**Out: easy, because you decide yourself.** You want to leave over isp2:

```text
route-map PREFER permit 10
 set local-preference 200
exit
router bgp 65001
 address-family ipv4 unicast
  neighbor 10.0.20.2 route-map PREFER in
```

A **route map** is a list of "if, then" rules with numbers. Here without a condition: all routes that come **in** from this neighbour get 200. Now the output says `localpref 200, valid, external, best (Local Pref)`, and `traceroute` goes over 10.0.20.2.

**With a condition**, only for certain networks:

```text
ip prefix-list SHOP permit 203.0.113.0/24
route-map A-IN permit 10
 match ip address prefix-list SHOP
 set local-preference 200
route-map A-IN permit 20
```

Rule 10: only for the network in the list SHOP. Rule 20 is **empty**: no condition, no change, but allowed. Without it, all other routes would be lost, because at the end of each route map stands an invisible "deny all".

**In: difficult, because others decide.** You can only make one way look worse. **AS path prepending** puts your own number into the path several times:

```text
route-map LONGER permit 10
 set as-path prepend 65001 65001
exit
router bgp 65001
 address-family ipv4 unicast
  neighbor 10.0.10.2 route-map LONGER out
```

What the other side then sees:

```console
     Network          Next Hop            Metric LocPrf Weight Path
 *>  198.51.100.0/24  10.0.23.1                              0 65020 65001 i
 *                    10.0.13.1                              0 65010 65001 65001 65001 i
```

But if somebody has set a local preference there, your long path has no effect: step 2 comes before step 4. Other tools:

- **More exact routes:** announce the /23 over both and one /24 of it only over isp2. The longest prefix always wins. Strong, but it makes the table of the internet bigger.
- **Communities:** marks on a route, written like `65010:80`. Many providers offer a list: "With this mark, we set the local preference to 80." `no-export` = "Do not pass it on outside your AS." `no-advertise` = "Do not pass it on to anybody." **Blackhole** (`65535:666`): in an attack, you announce the one attacked address (/32) with this mark, and the provider throws all traffic to it away **before** your line. The price: this address is offline. But the rest of your network lives.
- **MED:** "Please use this of my two doors." Only for two connections to the **same** neighbour.

On Cisco, two lines are needed: `set community 64500:80` in the route map, and `neighbor X send-community`. **Without the second one, the router keeps the marks for itself** and tells you nothing. (Not run by us.)

**If one provider dies:** in our test, we cut the line between isp2 and web. After one second, r1 used isp1. Between big networks, it can take minutes until everybody has noticed.

**Why does a router with the full table need so long?** After the fault, it must write hundreds of thousands of entries anew, one by one. Two ways to be faster: take fewer routes (only a default route, or a part), or **BGP PIC** (prefix independent convergence): the second way is already prepared, and the router only switches over.

### Filters: do not break the internet

A company with two providers must never pass on the routes of provider 1 to provider 2. Otherwise it offers itself as a bridge between two giants, and their traffic goes through its small line. This is called a **route leak**, and it happens again and again.

So the most important lines in the lab configuration are these:

```text
ip prefix-list OURS permit 198.51.100.0/24
router bgp 65001
 address-family ipv4 unicast
  neighbor 10.0.10.2 prefix-list OURS out
```

"To this neighbour, send **only** our own network." A **prefix list** compares network and length exactly. `permit 198.51.0.0/16` does **not** fit 198.51.100.0/24. With `le 24` (less or equal), it would: `permit 198.51.0.0/16 le 24`. At the end stands an invisible "deny all". The opposite is `ge` (greater or equal): `permit 10.0.0.0/8 ge 24 le 28` fits all parts of 10.0.0.0/8 with a length from 24 to 28. And `permit 0.0.0.0/0` is exactly the default route, but `permit 0.0.0.0/0 le 32` is everything.

**Filters for the path** compare the list of AS numbers as text (`ip as-path access-list 1 permit ...`):

| Pattern | Fits |
| --- | --- |
| `^$` | An empty path: only my own routes. The classic filter outwards, so that you are not a way through |
| `^64500$` | Routes that the neighbour AS 64500 itself has started |
| `_64999_` | AS 64999 is anywhere in the path |
| `_64999$` | AS 64999 is the origin |

**The list alone does nothing.** A `route-map` must use it: `match as-path 1` in the route map, and `neighbor X route-map NAME in` or `out` at the neighbour. Or directly: `neighbor X filter-list 1 out`.

`^` is the beginning, `$` the end, and `_` the border of a number: a gap, or the beginning or end of the path.

New versions of FRR and Cisco IOS XR refuse all routes of eBGP neighbours until you configure a rule (RFC 8212). Our lab switches this off with `no bgp ebgp-requires-policy`, to keep it short. **In real life, leave it on.**

Good habits for the internet: filter in both directions; accept no private addresses (**bogons**) and no own ones from outside; set a **maximum number of routes** per neighbour (`maximum-prefix`); a password on the session (TCP MD5 or TCP-AO); **TTL security** (GTSM), so that only direct neighbours can talk to you.

**How does TTL security work?** `neighbor X ttl-security hops 1` on both sides. Each side sends with the highest TTL, 255. Every router on the way takes 1 away. So the receiver accepts only packets that arrive with **254 or more**. An attacker far away cannot do this, because he cannot start with more than 255.

**The bogon list,** to refuse from outside: `0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16`, `172.16.0.0/12`, `192.168.0.0/16`, the three networks for examples (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), `224.0.0.0/4`, `240.0.0.0/4`, and **your own** network.

**A password for the session:** `neighbor 192.0.2.1 password Kx7`, the same on both sides. The log tells you what is wrong. `No MD5 digest`: the other side has no password. `Invalid MD5 digest`: the passwords differ.

**A BGP password does not go through NAT.** The signature also covers the IP addresses. If a NAT router changes them, the signature is wrong.

**The maximum on Cisco:** `neighbor X maximum-prefix 100`. If more come, the session is closed, and `show ip bgp summary` says `Idle (PfxCt)`. When the neighbour has repaired his filter: `clear ip bgp X`. Or add `restart 30`: try again by yourself after 30 minutes.

### Hijack and RPKI

```scene
title Somebody claims addresses that do not belong to them
v server 0,0 "Real owner" "AS 65030"
x bad 0,1.4 "Liar" "AS 65666"
m cloud 50,0.7 "Provider"
u person 100,0.7 "Users"
v -- m
x -- m
m -- u
step Both call: "203.0.113.0/24 lives with me!" Without a check, the provider may believe the liar. | v>m "mine!" green ; x>m "mine!" red | hi m
step The users' packets go to the liar. | u>m>x "password" red | hi x
step With RPKI, the provider looks into a signed list: these addresses belong to AS 65030. The liar is ignored. | u>m>v "password" green | hi v
```

BGP believes everything. In the lab, isp2 announces half of our network, 198.51.100.0/25:

```console
B>* 198.51.100.0/24 [20/0] via 10.0.23.1, to-isp2, weight 1, 00:00:10
B>* 198.51.100.0/25 [20/0] via 10.0.23.1, to-isp2, weight 1, 00:00:03
```

The /25 is more exact, so all traffic for our pc goes to isp2 and disappears there. `curl` hangs. This is a **BGP hijack**. In 2008, Pakistan Telecom wanted to block YouTube in its own country, announced a /24, and took YouTube offline worldwide for about two hours. (On the real internet, a /25 would be filtered. A /24 is not.)

The protection is **RPKI**: the owner of the addresses signs a small document, a **ROA**: "198.51.100.0/24, at most /24, may only be announced by AS 65001." Other networks check:

| Result | Meaning | What to do |
| --- | --- | --- |
| **Valid** | Fits a ROA | Accept |
| **Invalid** | Wrong AS or too long | **Throw away** |
| **Not found** | No ROA exists | Accept |

Before RPKI there was, and still is, the **IRR** (internet routing registry): public lists where networks write down "this range, from this AS" as a `route` object. Many providers build their filters from it. It is older and less strict: not every entry is checked. So make **both**, the ROA and the `route` object.

RPKI checks only the **origin**, not the whole path. Newer ideas (ASPA) check the path too. If you own addresses: make a ROA. It takes ten minutes on the page of your RIR.

### Anycast

```scene
title The same address in many cities. Everybody lands at the nearest one
a server 0,0 "Server Tokyo" "192.0.2.53"
b server 50,0 "Server Paris" "192.0.2.53"
c server 100,0 "Server Lima" "192.0.2.53"
u person 0,1.4 "User in Osaka"
v person 50,1.4 "User in Rome"
w person 100,1.4 "User in Quito"
u>a green
v>b green
w>c green
```

The same address is announced from **many** places in the world. The BGP of each user leads to the nearest one. The DNS server 9.9.9.9 and big CDNs work like this. If one place dies, it stops announcing, and the users land at the next. It also spreads attacks over all places. The weak point: if the ways change in the middle of a TCP connection, its packets arrive at another place, which does not know the connection and ends it (RST). For DNS and short requests, this does not matter. For long downloads it can.

**The machine lives, but the service is dead.** Then the site still announces the address, and all users near it fall into a hole. So a small program must test the **service** every few seconds, and take the BGP route back if it does not answer.

**Long downloads and anycast do not fit well.** If the way changes in the middle, the packets arrive at another site that does not know the connection. So use anycast for DNS or only for the first request, and then send the user to a normal address of one site. Before you stop a site, let it become empty slowly.

**Maintenance without lost packets:** before you close a session, mark your routes with the community **GSHUT** (`65535:0`, RFC 8326). Neighbours that know it give these routes a low local preference. The traffic moves to another way first, and then you close the session.

### On Cisco devices

```text
R1(config)# router bgp 65001
R1(config-router)# bgp router-id 1.1.1.1
R1(config-router)# neighbor 10.0.10.2 remote-as 65010
R1(config-router)# neighbor 10.0.10.2 description isp1
R1(config-router)# address-family ipv4
R1(config-router-af)# network 198.51.100.0 mask 255.255.255.0
R1(config-router-af)# neighbor 10.0.10.2 activate
R1(config-router-af)# neighbor 10.0.10.2 prefix-list OURS out
```

| Line | Meaning |
| --- | --- |
| `router bgp 65001` | My own AS number |
| `neighbor ... remote-as 65010` | The address and AS of the neighbour. **Another** AS than mine: eBGP. The same: iBGP |
| `address-family ipv4` | From here on: rules for IPv4 routes. IPv6 has an own part |
| `network ... mask ...` | Announce this network |
| `neighbor ... activate` | Exchange routes of this family with this neighbour. For IPv4, Cisco does this by itself (unless `no bgp default ipv4-unicast` is configured). **For IPv6, you must type it: without it, the session stands, but carries no IPv6 routes** |
| `prefix-list OURS out` | Filter for what goes out |

**`network` works only if exactly this route, with this mask, is in the routing table.** Often one adds `ip route 198.51.100.0 255.255.255.0 Null0` so that it is always there.

**Routes from OSPF into BGP:** `redistribute ospf 1` takes only the inner routes (`O` and `O IA`). For the external ones, too: `redistribute ospf 1 match internal external 1 external 2`.

**`network` or `redistribute`?** `network` announces only what you typed. `redistribute` takes **everything** that the other protocol knows. So inner networks or those of a partner can get out by mistake, and each cable that comes and goes is told to the whole world. If you must redistribute, then only with a route map or prefix list.

**Several networks as one:** `aggregate-address 203.0.112.0 255.255.252.0 summary-only` announces one summary, and `summary-only` hides the parts. It lives only as long as at least one part is in the BGP table. The `network` line with a route to Null0 lives always.

| Task | Command |
| --- | --- |
| Overview | `show ip bgp summary` |
| Table, one network | `show ip bgp`, `show ip bgp 203.0.113.0` |
| What do we send? | `show ip bgp neighbors 10.0.10.2 advertised-routes` |
| What do we get? | `show ip bgp neighbors 10.0.10.2 routes` |
| Use new rules without ending the session | `clear ip bgp 10.0.10.2 soft` |
| End the session (careful!) | `clear ip bgp 10.0.10.2` |

## Worked example

**Problem:** "Since the new second provider, uploads are fast, but downloads still come over the slow old line."

1. **Which direction?** Downloads are traffic **in**. That is decided by the others.
2. `show bgp ipv4 unicast neighbors NEW advertised-routes`: our network is sent to the new provider. Good.
3. **What does the world see?** Public **looking glasses** and pages such as bgp.tools or RIPEstat show the table from outside. For our network, most see the path `OLD US`. The path `NEW BIG US` is one step longer. So everybody takes the old one.
4. **Make the old one worse:** prepend two times on the old line. The next day, 70 % of the traffic comes over the new one.
5. **The remaining 30 %** are customers of the old provider. For it, a customer route is always preferred (local preference), whatever the path is. Its list of communities helps: `OLD:80` means "prefer it less than peering".
6. Now 95 % come over the new line. Nobody gets 100 %, and nobody needs it.
7. **Test the fault:** switch off the new line in the evening. Everything comes over the old one within a minute.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. The picture is in the [mental model](#mental-model).

1. `sudo ./17-bgp/setup.sh`, then wait 15 seconds.
2. `sudo ./cli r1 -c "show bgp summary"`: two neighbours, one prefix each.
3. `sudo ./cli r1 -c "show bgp ipv4 unicast"` and `... 203.0.113.0/24`. Which path is the best, and why?
4. `on pc curl -s http://203.0.113.10/` and `on pc traceroute -n -q 1 -w 1 203.0.113.10`:

   ```console
    1  198.51.100.1  3.681 ms
    2  10.0.10.2  0.769 ms
    3  *
    4  203.0.113.10  1.128 ms
   ```

   Step 3 is a `*`: the router `web` answers from 10.0.13.2, and nobody announced this network. r1 does not know it and throws the answer away. On the internet, you see this often.
5. **Out over isp2:** `sudo ./cli r1`, `configure terminal`, then the route map `PREFER` from above. Look at the table and at `traceroute` again.
6. **In over isp2:** the route map `LONGER`. Check on the other side: `sudo ./cli web -c "show bgp ipv4 unicast"`.
7. **A provider dies:** `sudo ip -n isp2 link set to-web down`. Look at the table of r1. Then `up` again.
8. **Hijack:** on isp2:

   ```text
   sudo ./cli isp2
   configure terminal
   ip route 198.51.100.0/25 blackhole
   router bgp 65020
   address-family ipv4 unicast
   network 198.51.100.0/25
   end
   ```

   `on pc curl -m 3 http://203.0.113.10/` hangs. Find the reason on `web` with `show ip route bgp`. Repair it on isp2 with **two** commands: `no network 198.51.100.0/25` (in the address family), and in the configuration mode `no ip route 198.51.100.0/25 blackhole`. Without the second one, isp2 itself still throws the packets away. Test: `curl` works again.
9. `sudo ./17-bgp/teardown.sh`

## Exercises

**Recall**

1. What is an AS?
2. How does BGP prevent circles between AS, and how inside one?
3. What does the state "Active" mean?

**Apply**

4. Three paths to the same network: A: local preference 100, path of 1 AS. B: 150, path of 4. C: 150, path of 3. Which one wins?
5. Write a prefix list that permits 203.0.113.0/24 and everything between /24 and /28 inside it.
6. In the lab: let r1 use both providers at the same time (`maximum-paths 2` under the address family). The AS paths are different, so you also need `bgp bestpath as-path multipath-relax` under `router bgp 65001`. What do you see in the table?

**Troubleshoot**

7. The session is Established, `PfxRcd` is 0. Name three reasons.
8. A Cisco router has `network 198.51.0.0 mask 255.255.0.0`, but nothing is announced. The routing table contains 198.51.100.0/24. Why?
9. An iBGP router has the route in the table without `>`, and the next hop is an address of the foreign provider. What is missing?

**Design**

10. A web shop needs two providers. What do you need: addresses, AS, hardware, filters?
11. When is BGP too much? Name a cheaper way to have two lines.
12. Data centre with 200 racks: why do many companies use BGP there and not OSPF?

<details>
<summary>Solutions</summary>

1. A network under one administration with its own routing rules and a number.
2. Between AS: whoever sees its own number in the path rejects the route. Inside: routes from iBGP are not passed on to iBGP neighbours.
3. The router tries to open the TCP connection and gets no answer. It is not a good state.
4. Local preference first: B and C. Then the shorter path: C.
5. `ip prefix-list X permit 203.0.113.0/24 le 28`.
6. `configure terminal`, `router bgp 65001`, `bgp bestpath as-path multipath-relax`, `address-family ipv4 unicast`, `maximum-paths 2`. Both paths are marked, the second with `=` (multipath), and `on r1 ip route` shows two `nexthop` lines.
7. The neighbour announces nothing; its filter or yours removes everything; a rule for eBGP is missing (RFC 8212); the address family is not activated.
8. The route with exactly this mask is not in the routing table. Add `ip route 198.51.0.0 255.255.0.0 Null0`, or announce the /24.
9. The next hop is not reachable, because iBGP does not change it. On the border router: `neighbor ... next-hop-self`, or announce the network of the line in OSPF.
10. Own provider-independent addresses (at least a /24 and a /48), an own ASN from the RIR, two routers, two lines on different ways, filters in both directions, a ROA, FHRP inside.
11. If nobody from outside must reach you: two normal lines with NAT, and a router or SD-WAN box that switches between them. Or put the public services into a cloud or behind a CDN.
12. It scales to thousands of devices, has simple rules per neighbour, faults spread less, one protocol for all (also for overlays, [Tunnels and overlay networks](/networking/35-tunnels-and-overlays/)), and every maker supports it.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `setup.sh`, wait 15 seconds, then `sudo ./17-bgp/break.sh`, and wait 15 seconds.

**What the user reports:** pc: "http://203.0.113.10/ hangs." Two teams worked last night: your own colleagues on r1, and the provider isp2.

<details>
<summary>Solution</summary>

1. `sudo ./cli r1 -c "show bgp summary"`:

   ```console
   10.0.10.2       4      65010        15        15        2    0    0 00:00:29            1        0 isp1
   10.0.20.2       4      65020        20        14        0    0    0 00:00:12         Idle        0 isp2
   ```

   isp2 is not connected. isp1 is connected and sends 1 route, but **we send 0** (`PfxSnt`).
2. So the way there exists. The way back does not: `sudo ./cli web -c "show bgp ipv4 unicast"` does not know 198.51.100.0/24.
3. `sudo ./cli r1 -c "show running-config"`: `ip prefix-list OURS ... permit 198.51.0.0/16`. A prefix list compares exactly. Our /24 does not fit. Repair: `configure terminal`, `no ip prefix-list OURS permit 198.51.0.0/16`, `ip prefix-list OURS permit 198.51.100.0/24`, `end`. After some seconds, `curl` works over isp1.
4. isp2: `sudo ./cli isp2 -c "show running-config"` contains `neighbor 10.0.20.1 remote-as 65002`. We are 65001. Repair: `configure terminal`, `router bgp 65020`, `neighbor 10.0.20.1 remote-as 65001`, `end`. The session comes back after up to two minutes.

The first fault alone was enough to be offline. Without the second one, isp2 would not have helped either, because the filter is the same for both.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which TCP port does BGP use?
= 179
! It is the only big routing protocol on TCP.

? What does BGP use to notice circles between networks?
- The TTL
+ The own number in the AS path
- The hop count 16
! Such a route is rejected.

? Which attribute do you set to choose your way OUT of the network?
- AS path prepending
+ Local preference
- MED
! Higher is better. It is valid in the whole own AS.

? `show bgp summary` shows the word `Active` for a neighbour. What does it mean?
- The session works
+ It is not connected yet and keeps trying
- The neighbour is the active router of a pair
! A working session shows a number.

? What is the administrative distance of eBGP?
= 20
! iBGP has 200.

? What is a route leak?
- A cable that is not tight
+ A network passes on routes that it should not, for example from one provider to the other
- A route without a next hop
! Filter what you send.

? Which system checks whether an AS may announce a network? Type the abbreviation.
~ rpki
! With signed ROA documents.

? What is the smallest IPv4 network that is accepted on the internet everywhere?
- /16
+ /24
- /30
! /48 in IPv6.

? Why must iBGP routers all be connected to each other (or use a route reflector)?
+ Because a route from iBGP is not passed on to other iBGP neighbours
- Because TCP needs it
- Because of the MED
! This rule prevents circles inside an AS.

? What do two networks do at an internet exchange?
- Transit
+ Peering
- NAT
! They exchange their own traffic directly.
```

## Common mistakes

- **No filter to the providers.**
- **Reading "Active" as "good".**
- **`clear bgp *` in the middle of the day.** All sessions end, all routes disappear for minutes. Use `soft`.
- **Forgetting that both directions are separate.**
- **Prefix lists without `le`,** when longer networks should fit too.
- **Management only over the network that BGP builds.** If BGP is gone, you are locked out. That is what happened to Facebook.

## In production

- **AWS Direct Connect, Azure ExpressRoute, Google Interconnect** and most VPNs to clouds use BGP. You configure one side.
- **Kubernetes:** Calico and Cilium can announce Pod networks, MetalLB the addresses of services.
- **Data centres:** eBGP between all switches, with an own private AS for each rack (RFC 7938).
- **Monitoring from outside:** services tell you if somebody else announces your network.

## Oral questions

1. *What is the internet, technically?* Strong answer: AS, transit, peering, exchanges, BGP, addresses from RIRs. ([How the internet is built](#how-the-internet-is-built))
2. *OSPF or BGP, and why are there both?* Strong answer: inside and between, map against paths, speed against rules, number of routes. ([What makes BGP different](#what-makes-bgp-different))
3. *How do you steer traffic out, and how in?* Strong answer: local preference; prepending, communities, more exact routes, limits. ([Steer the traffic](#steer-the-traffic))
4. *Somebody announces your addresses. What happens, what do you do?* Strong answer: longest prefix, more exact own routes for a short time, call the provider, ROA. ([Hijack and RPKI](#hijack-and-rpki))
5. *Which filters do you set on a connection to a provider?* Strong answer: own networks out only, bogons and own ones in, maximum, RPKI. ([Filters](#filters-do-not-break-the-internet))

## Cheat sheet

| Fact | Value |
| --- | --- |
| Port | TCP 179 |
| AD | eBGP 20, iBGP 200 |
| Timers | Keepalive 60 s, hold 180 s |
| Private AS | 64512 to 65534, from 4200000000 |
| Smallest routes | /24, /48 |
| Decision | Weight, local preference, own, AS path, origin, MED, eBGP, IGP cost, router ID |

| Task | FRR |
| --- | --- |
| Overview | `show bgp summary` |
| Table | `show bgp ipv4 unicast` |
| Why this one? | `show bgp ipv4 unicast NET` |
| Sent | `show bgp ipv4 unicast neighbors X advertised-routes` |
| Use new rules | `clear bgp X soft` |

## Primary sources

- [RFC 4271: BGP-4](https://www.rfc-editor.org/rfc/rfc4271), [RFC 8212: no routes without rules](https://www.rfc-editor.org/rfc/rfc8212), [RFC 7938: BGP in data centres](https://www.rfc-editor.org/rfc/rfc7938)
- [FRRouting: BGP](https://docs.frrouting.org/en/latest/bgp.html)
- [RPKI documentation](https://rpki.readthedocs.io/), [MANRS: good habits for networks](https://www.manrs.org/)
- [Meta: the outage of 4 October 2021](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)

```next
You know how 80 000 networks find each other, and why one wrong command can make a giant disappear.
Now the way is there, from the café to the other side of the world. But the way is unreliable. Packets get lost, overtake each other, arrive twice. And still, not one letter is missing in the web page that you read now. Who takes care of that?
/networking/18-tcp-and-udp/ | TCP and UDP
```
