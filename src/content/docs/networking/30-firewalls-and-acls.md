---
title: Firewalls and access lists
description: Stateless and stateful filters, zones, the screened subnet, nftables on a router, Cisco access lists, wildcard masks, and finding the rule that blocks.
sidebar:
  label: Firewalls and ACLs
  order: 30
---

*Tested on Ubuntu 26.04.1 LTS with nftables. The Cisco parts come from the documentation of Cisco. We did not run them.*

## Why this matters

A database was open to the internet for eleven days. Nobody had wanted that: someone had set a rule "for a quick test" and placed it at the top. The opposite is even more frequent: a new service does not work, and three teams say "it is not the firewall". One of them is wrong.

Whoever can read rules, in the right order and in both directions, finishes both cases in minutes.

## Objectives

After this page you can:

- explain the difference between stateless and stateful
- plan zones and a screened subnet
- write a rule set for a router with nftables and read every line
- read and write Cisco access lists, with wildcard masks, and put them in the right place
- find the rule that blocks a packet

## Prerequisites

- [TCP and UDP](/networking/18-tcp-and-udp/)
- [Headers and packets](/networking/07-packet-capture/)
- [NAT](/networking/23-nat/)
- Useful: the firewall page of the Linux module, for one single computer

## Mental model

A **doorman with a list**. He reads it from top to bottom. The **first line that fits** counts, and he stops reading. If no line fits, there is a last sentence: "Everybody else stays outside."

- The **stateless** doorman forgets every person at once. If you go out to smoke, you need a second line in the list to come in again.
- The **stateful** doorman remembers: "This one went out a minute ago, he may come back."

```mermaid
flowchart LR
  internet["internet<br/>203.0.113.1"] ---|"outside"| fw["fw"]
  fw ---|"dmz"| web["web<br/>10.2.0.80"]
  fw ---|"inside"| sw1["sw1"]
  sw1 --- pc["pc<br/>10.1.0.10"]
  sw1 --- db["db<br/>10.1.0.20"]
```

## In depth

### Zones and the screened subnet

A **zone** is a group of networks with the same trust: inside, outside, guests, servers. Rules are written **between zones**, not between hundreds of single devices.

The web server is a problem: strangers must reach it. If it stands inside and is broken into, the thief is already in the living room. So it gets a room of its own, between two doors: the **screened subnet**, also called **DMZ** (demilitarized zone).

| From, to | inside | dmz | outside |
| --- | --- | --- | --- |
| **inside** | | Web, SSH | Everything |
| **dmz** | **Only** web to db, port 5432 | | Nothing (or updates only) |
| **outside** | **Nothing** | Web, only port 80 | |

Always make this table first. The rules are then only a translation. The most important row is `dmz`: a hacked web server must not get further.

### Kinds of firewalls

| Kind | Looks at | Example |
| --- | --- | --- |
| **Packet filter, stateless** | Each packet alone: addresses, ports | Access list on a router or switch |
| **Stateful firewall** | Connections | nftables with `ct`, all usual firewalls |
| **Application firewall, NGFW** (next generation) | Also the program, the user, the content. IPS and URL filter built in | Palo Alto, Fortinet, Cisco Secure Firewall |
| **WAF** (web application firewall) | HTTP requests: SQL injection and so on | ModSecurity, Cloudflare |
| **UTM** (unified threat management) | One box with everything for small companies: firewall, virus filter, spam filter, VPN | |
| **Host firewall** | On the computer itself | ufw, Windows Defender Firewall |

### A rule set, line by line

This is `/run/netlab/rules.nft` in the lab. The pattern can be used for every router.

```text
table inet filter {
  chain forward {
    type filter hook forward priority filter; policy drop;

    ct state established,related accept
    ct state invalid drop

    iifname "inside" oifname "outside" accept
    iifname "inside" oifname "dmz" tcp dport { 22, 80 } accept
    iifname "outside" oifname "dmz" ip daddr 10.2.0.80 tcp dport 80 accept
    iifname "dmz" oifname "inside" ip saddr 10.2.0.80 ip daddr 10.1.0.20 tcp dport 5432 accept

    limit rate 5/second log prefix "fw drop: " flags all
    counter drop
  }
}
```

| Part | Meaning |
| --- | --- |
| `table inet filter` | A container. `inet` = IPv4 and IPv6 together |
| `hook forward` | For packets that go **through** the router. `input` would be for packets **to** the router itself |
| `priority filter` | The place in the order, if there are several chains |
| `policy drop` | **Default deny:** what no rule allows is thrown away |
| `ct state established,related accept` | Answers to existing connections, and what belongs to them (such as ICMP errors). **First**, because almost all packets fit here |
| `invalid` | Fits no connection: away with it |
| `iifname`, `oifname` | In through this interface, out through that one |
| `ip saddr`, `ip daddr` | Source address, destination address |
| `tcp dport { 22, 80 }` | Destination port is one of the set |
| `accept`, `drop` | Let through, throw away silently. `reject` would say no with a message |
| `limit rate 5/second log prefix "..." flags all` | Write into the kernel log, at most 5 times per second, with all details |
| `counter` | Count the packets and bytes |

Notice that all four `accept` rules in the middle describe only the **first** packet of a connection. The rest is done by the line with `established`.

**Drop or reject?** Drop lets the other side wait until the timeout. Reject answers at once. Inside: reject, it saves hours of searching. Outside: drop is common.

### See the state

```console
$ sudo conntrack -L
tcp      6 116 TIME_WAIT src=10.1.0.10 dst=203.0.113.1 sport=47236 dport=80 src=203.0.113.1 dst=203.0.113.50 sport=80 dport=47236 [ASSURED] mark=0 use=1
```

From the page [NAT](/networking/23-nat/): protocol and number, seconds left, TCP state, the way out, then the expected way back.

The memory has consequences:

- **The way there and the way back must go through the same firewall.** If the answer takes another way (asymmetric routing), the second firewall sees an answer without a question: `invalid`, drop.
- **A new rule does not end old connections.** They still have their entry. For this: `conntrack -D -s ADDRESS`.
- **Quiet connections** are forgotten after a while. Then the database connection "hangs" in the morning. Keepalives help.
- The table can be full: `nf_conntrack: table full, dropping packet`.

### Order

The first match wins, so:

1. Established first.
2. **Special before general:** "this one server no" before "all servers yes".
3. Then the usual permissions.
4. At the end, log and deny.

A rule that can never be reached because one above already takes everything is called **shadowed**.

### Find the rule that blocks

1. **Where does the packet end?** `tcpdump` on both sides of the firewall. In but not out: it is the firewall (or its routing).
2. **The log:**

   ```console
   fw drop: IN=dmz OUT=inside MACSRC=02:00:00:00:00:08 MACDST=02:00:00:00:00:07 MACPROTO=0800 SRC=10.2.0.80 DST=10.1.0.10 LEN=60 TOS=0x00 PREC=0x00 TTL=63 ID=3655 DF PROTO=TCP SPT=60954 DPT=80 SEQ=269887975 ACK=0 WINDOW=64240 RES=0x00 SYN URGP=0
   ```

   You need: `IN`, `OUT` (interfaces), `SRC`, `DST`, `PROTO`, `SPT`, `DPT` (source and destination port), `SYN` (the first packet of a connection). The rest: MAC addresses and type of the frame, length, two old priority fields, time to live, number of the packet, "do not split", TCP numbers and window.
3. **Counters:** `sudo nft list ruleset`. Which `counter` grows while you test?
4. **The trace:** the best tool. Mark the packets that interest you, and nftables tells you every step:

   ```console
   $ sudo nft insert rule inet filter forward ip saddr 10.1.0.10 meta nftrace set 1
   $ sudo nft monitor trace
   trace id 0bfe7ef3 inet filter forward packet: iif "inside" oif "dmz" ether saddr 02:00:00:00:00:01 ether daddr 02:00:00:00:00:05 ip saddr 10.1.0.10 ip daddr 10.2.0.80 ip dscp cs0 ip ecn not-ect ip ttl 63 ip id 22590 ip protocol tcp ip length 60 tcp sport 39788 tcp dport 80 tcp flags == syn tcp window 64240
   trace id 0bfe7ef3 inet filter forward rule ip saddr 10.1.0.0/24 ip daddr 10.2.0.0/24 drop (verdict drop)
   ```

   `insert` puts the rule at the top. `trace id` is the number of the packet. The first line describes the packet. The second one is the answer that you were looking for: **this rule**, and its verdict. Delete the trace rule afterwards: `nft -a list chain inet filter forward` shows the number (`handle`) of each rule, then `nft delete rule inet filter forward handle NUMBER`.

### Change rules without locking yourself out

- Check first: `sudo nft -c -f rules.nft` (`-c` = only check).
- A file with `flush ruleset` at the top is loaded **as one piece**: all or nothing.
- At a distance: start a way back before: `sudo systemd-run --on-active=5min nft -f old-rules.nft`. If you are still inside after five minutes, stop this timer.
- Rules belong in Git, with a reason and a name for each one.

## On Cisco devices: access lists

An **ACL** (access control list) is a **stateless** list. At the end there is always an invisible line: **`deny any`** (implicit deny).

| Kind | Numbers | Checks | Place |
| --- | --- | --- | --- |
| **Standard** | 1 to 99, 1300 to 1999 | **Only the source** | Near the **destination** |
| **Extended** | 100 to 199, 2000 to 2699 | Source, destination, protocol, ports | Near the **source** |
| **Named** | A name | Standard or extended | Single lines can be changed |

Why the place? A standard list knows only the source. Near the source, it would block everything from this sender, also to other destinations. An extended list is exact, so stop the packet as early as possible.

**Wildcard mask:** the opposite of the subnet mask. `0` = must be equal, `255` = does not matter. Calculate: 255.255.255.255 minus the mask.

| Network | Wildcard |
| --- | --- |
| `/24` | `0.0.0.255` |
| `/26` | 255.255.255.255 - 255.255.255.192 = `0.0.0.63` |
| `/30` | `0.0.0.3` |
| One device | `0.0.0.0`, or the word `host` |
| Everything | `255.255.255.255`, or the word `any` |

**Standard, numbered:**

```text
access-list 10 remark Only the admins
access-list 10 permit 10.1.0.0 0.0.0.255
line vty 0 4
 access-class 10 in
```

`access-class` protects the remote access to the device itself (`vty`). On an interface, the command is called `ip access-group`.

**Extended, named:**

```text
ip access-list extended FROM-DMZ
 10 permit tcp host 10.2.0.80 host 10.1.0.20 eq 5432
 20 permit tcp host 10.2.0.80 eq 80 any established
 30 deny ip any any log
interface GigabitEthernet0/1
 ip access-group FROM-DMZ in
```

| Part | Meaning |
| --- | --- |
| `10`, `20`, `30` | Sequence numbers. `15 permit ...` puts a line in between, `no 20` removes one |
| `permit tcp SOURCE [port] DESTINATION [port]` | **Source first.** The port stands behind the address it belongs to |
| `eq 5432` | Equal. Also `gt` (greater), `lt` (less), `neq` (not), `range 8000 8100` |
| `established` | Only packets with ACK or RST: an approximation of "answer". Not a real memory |
| `log` | Report matches |
| `in` / `out` | **Seen from the router:** in = the packet comes from the cable into the router |

One list per interface, per direction, per protocol (IPv4, IPv6). Packets that the router creates itself are not checked by an `out` list.

```text
R1# show ip access-lists
Extended IP access list FROM-DMZ
    10 permit tcp host 10.2.0.80 host 10.1.0.20 eq 5432 (12 matches)
    20 permit tcp host 10.2.0.80 eq www any established (431 matches)
    30 deny ip any any log (7 matches)
```

Number, rule, and **how often it matched**. `www` is the name for 80. `show ip interface GigabitEthernet0/1` shows which list is bound to an interface: `Inbound access list is FROM-DMZ`.

**IPv6:** `ipv6 access-list NAME`, always extended and named, with prefix instead of wildcard, bound with `ipv6 traffic-filter NAME in`. Never block ICMPv6 completely. Before the last deny, Cisco adds two invisible permits for neighbour discovery. If you write your own `deny ipv6 any any`, they no longer work.

**A real firewall in IOS** is called zone-based policy firewall: interfaces get zones, and between them, `inspect` means "remember the connection".

**Practise:** what does this list do, bound `in` on the interface of 10.1.0.0/24?

```text
access-list 110 deny   tcp 10.1.0.0 0.0.0.63 any eq 23
access-list 110 permit ip 10.1.0.0 0.0.0.255 any
```

The first 64 addresses (0 to 63) may not use Telnet. All of the network may do everything else. Any other source is dropped by the invisible line.

## In the cloud

| | **Security group** | **Network ACL** (security list) |
| --- | --- | --- |
| Is at | The single machine | The whole subnet |
| Memory | Stateful | **Stateless** at AWS: allow the answers too, ports 1024 to 65535 |
| Rules | Only "allow" | Allow and deny, in the order of the numbers |

## Worked example

**Problem:** "Since the change last night, the pages of the shop are there, but all prices are missing." The prices come from the database.

1. The way: `web` in the dmz to `db` inside, port 5432. From web: `curl -m 3 http://10.1.0.20:5432/`: **timeout**. No "refused": somebody drops.
2. `tcpdump` on `fw`, interface `dmz`: the SYN arrives. On `inside`: nothing. So it is the firewall.
3. Log: `fw drop: IN=dmz OUT=inside SRC=10.2.0.80 DST=10.1.0.20 PROTO=TCP SPT=45112 DPT=5432 SYN`. It fell down to the last line, no permission fitted.
4. Look at the rule: `... tcp sport 5432 accept`. **sport**! The client has a random source port, 5432 is the **destination** port.
5. Correct to `dport`, check with `nft -c -f`, load. The prices are back.
6. **Prevent it:** after every change, a small script tests the most important connections, and also those that must **not** work.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

1. `sudo ./30-firewalls-and-acls/setup.sh`
2. **What is allowed?** Try each and compare with the table of the zones:

   ```text
   on pc curl -m 2 http://10.2.0.80/
   on web curl -m 2 http://10.1.0.20:5432/
   on internet curl -m 2 http://203.0.113.50/
   on web curl -m 2 http://10.1.0.10/
   on pc curl -m 2 http://203.0.113.1/
   ```

   Only the fourth fails.
3. **The log:** `sudo dmesg | grep 'fw drop' | tail -2`
4. **From outside:** `on internet nmap -Pn -n -p 22,80,443 203.0.113.50`. `open`: somebody answered. `filtered`: no answer, a firewall throws it away.
5. **The memory:** `on fw conntrack -L`
6. **Without memory:** find the line with `established`: `on fw nft -a list chain inet filter forward`. Delete it with its handle. Now pc to the internet: the question goes out, the answer does not come back. Load again: `on fw nft -f /run/netlab/rules.nft`.
7. **The trace,** as above.
8. `sudo ./30-firewalls-and-acls/teardown.sh`

## Exercises

**Recall**

1. Why does `ct state established,related accept` stand at the top?
2. What does an ACL of Cisco do with a packet that fits no line?
3. Why does the web server not stand inside?

**Apply**

4. Wildcard for `/27`, `/22` and one device?
5. Write the nftables rule: inside may reach `203.0.113.200`, UDP port 53.
6. Write a Cisco list: 10.1.5.0/24 may use HTTPS everywhere and nothing else.

**Troubleshoot**

7. You add a rule at the end, after `counter drop`. It has no effect. Why?
8. You block a user, but the running download goes on. Why?
9. A Cisco list with only one line, `access-list 10 deny host 10.1.0.5`, is bound. Now nobody can work. Why?

**Design**

10. Make the zone table for a small hotel: guests, office, cameras, internet.
11. Where do you put an extended list that forbids guests the office? Interface and direction.
12. How do you change rules on a firewall 500 km away without fear?

<details>
<summary>Solutions</summary>

1. It fits most packets, and without it, no answer would come back.
2. Drop it: invisible `deny any`.
3. It can be reached by strangers. If it is broken into, a second door protects the inside.
4. `0.0.0.31`, `0.0.3.255`, `0.0.0.0`.
5. `iifname "inside" oifname "outside" ip daddr 203.0.113.200 udp dport 53 accept`
6. `access-list 120 permit tcp 10.1.5.0 0.0.0.255 any eq 443`. The rest is done by the invisible deny. In real life: also DNS.
7. The line above takes every packet. Order.
8. The connection has an entry and fits `established`. `conntrack -D -s ADDRESS`.
9. The invisible deny blocks everybody. A `permit any` is missing.
10. Guests: only internet. Office: internet, cameras. Cameras: nowhere, or only to the recorder. From the internet: nothing.
11. At the interface of the guests, `in`: early, near the source.
12. Check with `-c`, automatic way back with a timer, second way in (console), test list.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./30-firewalls-and-acls/break.sh`.

**What the users report:** (1) "From the office, the web server no longer opens. Customers on the internet can see it." (2) "The web server cannot reach the database." Do not simply load the old file: find the lines.

<details>
<summary>Solution</summary>

1. pc to web: timeout. Trace as above, or read from top to bottom: `ip saddr 10.1.0.0/24 ip daddr 10.2.0.0/24 drop` stands **before** the permission from inside to dmz. The permission is shadowed. Remove the line.
2. web to db: the log shows `IN=dmz OUT=inside ... DPT=5432`. The permission says `tcp sport 5432` instead of `dport`. Correct it.

Edit `/run/netlab/rules.nft`, then:

```text
on fw nft -c -f /run/netlab/rules.nft
on fw nft -f /run/netlab/rules.nft
```

Test both, **and** that `on web curl -m 2 http://10.1.0.10/` still does not work.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? In which order are rules read?
- The strictest first
+ From top to bottom, the first match counts
- All are read, the last match counts
! That is why the order matters.

? What can a stateful firewall do that a stateless one cannot?
+ Recognize an answer that belongs to an allowed connection
- Look at ports
- Block an address
! It remembers connections.

? Which wildcard mask belongs to a /26? Type it.
= 0.0.0.63
! 255 - 192 = 63.

? Where do you put a standard ACL?
- Near the source
+ Near the destination
- It does not matter
! It checks only the source address, so it would block too much near the source.

? What stands invisibly at the end of each Cisco ACL? Type the two words.
~ deny any
~ implicit deny
! Without a permit, nothing goes through.

? Which nftables hook sees packets that go through a router?
- input
- output
+ forward
! input is for the router itself.

? A server that strangers must reach belongs into ...
- the inside
+ the screened subnet (DMZ)
- the management network
! So a break-in does not reach the inside at once.

? You see a timeout, not "connection refused". What is likely?
- The program is not running
+ A firewall drops the packet
- DNS is wrong
! Refused comes from the computer itself or from a reject rule.

? What does `access-class 10 in` under `line vty 0 4` do?
+ It limits who may log in to the device from a distance
- It filters all traffic through the router
- It sets the password
! On interfaces, the command is ip access-group.

? A rule can never match, because one above takes everything. What is it called?
+ Shadowed
- Stateful
- Established
! Many tools of vendors search for such rules.
```

## Common mistakes

- **Mixing up `sport` and `dport`.** The well-known port is the destination of the question.
- **Forgetting `input`.** The router itself has an address on the internet too.
- **"any any" for a test**, and it stays for years. Give test rules an end date.
- **Only thinking of IPv4.** With IPv6, everything may be open.
- **Blocking all ICMP.** Then path MTU discovery fails. (Page [TCP speed](/networking/19-tcp-performance/#mtu-mss-and-black-holes).)
- **Wrong direction** `in`/`out`. Put yourself inside the router.

## In production

- **Docker** writes its own rules and opens published ports past ufw. See the page about containers.
- **Kubernetes:** NetworkPolicy is a stateful filter per pod.
- **Review:** twice a year, delete rules with zero matches, after asking.
- **Central management:** big companies manage hundreds of firewalls from one place, with objects (names) instead of addresses.
- **High availability:** two firewalls share the connection table (`conntrackd`, state sync), so that a switch does not cut anything.

## Oral questions

1. *Stateful and stateless: explain it, with a case where it matters.* Strong answer: memory, answers, asymmetric routing, ACL needs both directions. ([See the state](#see-the-state))
2. *How would you protect a public web server with a database?* Strong answer: zones, screened subnet, only one port inwards, default deny. ([Zones and the screened subnet](#zones-and-the-screened-subnet))
3. *Standard or extended ACL, and where?* Strong answer: source only or everything, place, reason. ([Access lists](#on-cisco-devices-access-lists))
4. *"It is the firewall." How do you prove it or disprove it?* Strong answer: tcpdump on both sides, log, counters, trace. ([Find the rule that blocks](#find-the-rule-that-blocks))
5. *How do you change rules safely?* Strong answer: check, atomic loading, way back, Git, test of allowed and forbidden. ([Change rules](#change-rules-without-locking-yourself-out))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `nft list ruleset` | All rules with counters |
| `nft -a list chain inet filter forward` | With handles |
| `nft -c -f FILE`, `nft -f FILE` | Check, load |
| `nft insert rule ...`, `nft add rule ...` | At the top, at the end |
| `nft monitor trace` | Follow marked packets |
| `conntrack -L`, `conntrack -D -s IP` | Show, delete connections |

| Cisco | Meaning |
| --- | --- |
| `access-list 10 permit NET WILDCARD` | Standard |
| `ip access-list extended NAME` | Extended, named |
| `ip access-group NAME in` | Bind to an interface |
| `access-class 10 in` | Bind to vty |
| `show ip access-lists`, `show ip interface IF` | Matches, where bound |

## Primary sources

- [nftables wiki](https://wiki.nftables.org/), `man nft`
- [Netfilter: flow of packets](https://wiki.nftables.org/wiki-nftables/index.php/Netfilter_hooks)
- [Cisco: IP access lists](https://www.cisco.com/c/en/us/support/docs/security/ios-firewall/23602-confaccesslists.html)
- [NIST SP 800-41: guidelines on firewalls](https://csrc.nist.gov/pubs/sp/800/41/r1/final)
