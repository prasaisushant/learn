---
title: NAT
description: Source NAT, port address translation, port forwarding, the connection table, hairpin NAT, carrier-grade NAT, NAT64, and NAT on Linux and Cisco devices.
sidebar:
  label: NAT
  order: 21
---

*Tested on Ubuntu 26.04.1 LTS with nftables 1.1.6 and conntrack-tools 1.4.9. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
Two guests open the same website at the same second. Both phones have private addresses that do not exist on the internet. For the website, both guests look **exactly the same**: one sender, one address, the Blue Cup.
And still, each of them gets his own page. The router must know something that the website does not.
```

```guess
? What does your router do with a letter from your phone before it goes out?
- Nothing
+ It crosses out the sender and writes its own address
- It makes a copy
! Really. It changes the sender on every single packet. Without this trick, the old addresses would have run out in the 1990s.
```

## The basics first

### The problem

Your phone has the address `192.168.1.11`. This address is **private**: it exists in millions of homes. So nobody on the internet can send an answer to it. To which of the millions?

Your router has a second address, on the outside, for example `203.0.113.7`. This one exists only once in the world.

### The trick with the book

```scene
title Two phones, one address outside, and a book in between
a phone 0,0 "Phone A" "192.168.1.11"
b phone 0,1.5 "Phone B" "192.168.1.12"
r router 50,0.75 "Router" "203.0.113.7"
w server 100,0.75 "Website"
a -- r
b -- r
r -- w
step Phone A sends: "from 192.168.1.11, port 5000". | a>r "from .11, port 5000" | hi a
step The router crosses out the sender. It writes: "from **203.0.113.7**, port **40001**". And it notes in its book: "40001 is phone A, port 5000." | r>w "from .7, port 40001" orange | hi r
step Phone B sends, too. It gets another number: 40002. | b>r>w "from .7, port 40002" purple | hi r
step An answer comes for port 40001. The router looks into the book: "This is for phone A." | w>r "to .7, port 40001" green ; r>a green | hi a
step The answer for 40002 goes to phone B. The website has no idea that there are two phones. | w>r "to .7, port 40002" purple ; r>b purple | hi b
```

This trick is called **NAT**, network address translation. "Translation" is a friendly word for "crossing out and writing something else".

The secret is the **port**. The address outside is the same for everybody, but each conversation gets its own number. So one address is enough for thousands of conversations.

### The book

```boxes
title The book of the router
row
seg inside 192.168.1.11 : 5000 | phone A | blue | 2
seg outside port 40001 | | orange | 1.2
row
seg inside 192.168.1.12 : 5000 | phone B | purple | 2
seg outside port 40002 | | orange | 1.2
```

If nobody speaks for a while, the router deletes the line. This is why some programs lose their connection when you do nothing for ten minutes.

### From outside, nobody gets in

A stranger sends something to `203.0.113.7`, port 8443. The router looks into the book. There is no line for it. For whom could it be? It throws it away.

If you **want** that somebody gets in, you write a line into the book by hand, and it stays: "Port 8443 always goes to the camera." You know this from [Home and small office](/networking/09-home-and-office/): **port forwarding**.

```guess
? Is NAT the same as a firewall?
- Yes, it keeps strangers out
+ No. It only does not know where strangers' letters belong
! It is a side effect, not a guard. A guard decides on purpose. So you need a real firewall in addition. In practice, both are in the same box.
```

### Two directions, two names

```cards
person | From inside to outside | The **sender** is changed. Source NAT, SNAT. If many share one address: **PAT** or masquerade.
house | From outside to inside | The **receiver** is changed. Destination NAT, DNAT. This is port forwarding.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [TCP speed](/networking/19-tcp-performance/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

Your laptop has the address 192.168.1.11. Three houses further, another laptop has the same one. Both are watching a film from the same server. How does the server know where to send what?

It does not know. It sees only two routers. Behind each router, a small table decides. This table makes the internet of today possible, and it is the reason for many riddles: connections that die after five minutes, a web server that is reachable from outside but not from inside, a cloud where new connections fail at noon.

## Objectives

After this page you can:

- explain what a NAT router changes in a packet, in both directions
- tell static NAT, dynamic NAT, PAT and port forwarding apart
- use the four Cisco words inside/outside and local/global correctly
- read the connection table with `conntrack`
- write NAT rules with nftables and read a Cisco configuration
- explain hairpin NAT, port exhaustion, CGNAT and NAT64

## Prerequisites

- [IPv4 addresses](/networking/03-ipv4-addresses/)
- [Routing](/networking/14-routing/)
- [TCP and UDP](/networking/18-tcp-and-udp/)

## Mental model

A **company with one post address**. 50 people work there. When Anna (room 11) writes a letter, the reception crosses out "room 11", writes the address of the company as sender with a **reference number**, "ref. 57814", and notes in a book: *57814 = Anna, room 11*. The answer comes to the company with "ref. 57814". The reception looks into the book and brings it to room 11.

- Letters **from outside without a reference** cannot be delivered. The reception does not know for whom they are.
- Unless there is a fixed rule: "Everything for the sales department goes to room 80." That is **port forwarding**.

The reference number is the **port**. The book is the **connection table**.

```mermaid
flowchart LR
  subgraph lan["private network 192.168.1.0/24"]
    pc1["pc1 .11"]
    pc2["pc2 .12"]
    web["web .80"]
  end
  pc1 --- nat["nat<br/>inside 192.168.1.1<br/>outside 203.0.113.50 and .51<br/>+ connection table"]
  pc2 --- nat
  web --- nat
  nat --- internet["internet<br/>203.0.113.1"]
```

## In depth

### Why NAT exists

There are 4.3 billion IPv4 addresses and more devices than that. In 1994, a "short-term solution" was invented: inside, everybody uses [private addresses](/networking/03-ipv4-addresses/) (10.x, 172.16 to 172.31.x, 192.168.x). They are not routed on the internet. At the border, the router replaces them by a public one. We still live with it.

**NAT** (Network Address Translation) means: a router changes addresses in the IP header while the packet passes.

### What happens to one packet

pc1 opens a page on 203.0.113.1. We captured on the router, on all its interfaces (`-i any`):

```console
enp0s2 In  IP 192.168.1.11.57814 > 203.0.113.1.80: Flags [S], seq 1460948503, length 0
?      Out IP 203.0.113.50.57814 > 203.0.113.1.80: Flags [S], seq 1460948503, length 0
?      In  IP 203.0.113.1.80 > 203.0.113.50.57814: Flags [S.], seq 2405948668, ack 1460948504, length 0
enp0s2 Out IP 203.0.113.1.80 > 192.168.1.11.57814: Flags [S.], seq 2405948668, ack 1460948504, length 0
```

(We left out the time and the options. In this lab, tcpdump cannot show the right interface names with `-i any`: `enp0s2` is the interface `lan`, `?` is `wan`.)

1. The packet comes in with the source 192.168.1.11.
2. It leaves with the source **203.0.113.50**. Everything else is the same, even the sequence number. It is the same packet.
3. The answer goes to 203.0.113.50.
4. The router looks into its table and changes the **target** back to 192.168.1.11.

The way back is changed **automatically**. You write only the rule for the first direction.

The table:

```console
$ sudo ip netns exec nat conntrack -L
tcp      6 118 TIME_WAIT src=192.168.1.11 dst=203.0.113.1 sport=57808 dport=80 packets=6 bytes=395 src=203.0.113.1 dst=203.0.113.50 sport=80 dport=57808 packets=6 bytes=525 [ASSURED] mark=0 use=1
```

| Part | Meaning |
| --- | --- |
| `tcp 6` | Protocol, and its number |
| `118` | Seconds until the entry is deleted, if nothing comes any more |
| `TIME_WAIT` | State of the connection. `ESTABLISHED` for a running one |
| First `src dst sport dport` | The packet **as it came**, on the way out |
| `packets`, `bytes` | Counters (only if `nf_conntrack_acct` is 1) |
| Second `src dst sport dport` | The **expected answer**. Its `dst` is 203.0.113.50: so here was a NAT |
| `[ASSURED]` | Traffic in both directions. Not deleted first if the table is full. `[UNREPLIED]`: no answer yet |
| `mark`, `use` | A mark for own rules, an inner counter |

**If the two halves are mirror images, there was no NAT. If they differ, there was.**

### Two directions, four kinds

| Kind | Changes | For what | nftables |
| --- | --- | --- | --- |
| **Source NAT** (SNAT) | The **source**, on the way out | People inside use the internet | `snat to`, `masquerade` |
| **Destination NAT** (DNAT) | The **target**, on the way in | Reach a server inside from outside | `dnat to` |

And in the words of exams and Cisco:

| Name | How | Example |
| --- | --- | --- |
| **Static NAT** (1:1) | One private address = always the same public one | pc2 is always 203.0.113.51 |
| **Dynamic NAT** | A pool of public addresses. First come, first served. If the pool is empty, the next one gets nothing | 20 addresses for 100 people |
| **PAT** (Port Address Translation), **NAT overload**, masquerading | **All** share one address and are told apart by the port | Every home router |
| **Port forwarding**, static PAT | One port outside = one port of a server inside | 203.0.113.50:80 to 192.168.1.80:80 |

With PAT, what if pc1 and pc2 use the same source port? Then the router also changes the port of the second one, for example from 57814 to 57815. That is why it is called "port address translation". And a **ping**, which has no ports? There the router uses the number `id` of the ICMP message (the *query ID*) in the same way.

One public address has 65535 ports **per target** (address + port). So one address can serve thousands of people. But not without a limit, as we will see.

**A block of public addresses can come in two ways.** **On the link:** all addresses lie in the network between provider and you. The router of the provider asks for each one by ARP, and your firewall must answer. **Routed:** the provider sends the whole block to your one outside address, without ARP. Then you can use it behind the firewall, for example in a DMZ. The second way is more comfortable.

### NAT on Linux with nftables

These are the rules of the lab:

```text
table ip nat {
	chain prerouting {
		type nat hook prerouting priority dstnat; policy accept;
		ip daddr 203.0.113.51 dnat to 192.168.1.12
		ip daddr 203.0.113.50 tcp dport 80 dnat to 192.168.1.80:80
	}
	chain postrouting {
		type nat hook postrouting priority srcnat; policy accept;
		ip saddr 192.168.1.12 oifname "wan" snat to 203.0.113.51
		oifname "wan" masquerade
	}
}
```

The first line of a chain, word by word: `type nat`: this chain changes addresses. `hook prerouting` or `postrouting`: the place on the way, before or after the routing decision. `priority dstnat` and `srcnat`: ready-made names for the right order. `policy accept`: what no rule touches passes unchanged.

- A **table** is a folder for rules, a **chain** a list of rules at one place on the way of the packet. More about it in [Firewalls](/networking/30-firewalls-and-acls/).
- **`prerouting`**: before the routing decision. **DNAT must happen here**, because the new target decides where the packet goes.
- **`postrouting`**: after the decision, just before leaving. **SNAT happens here.**
- `ip daddr` target address, `ip saddr` source address, `tcp dport` target port, `oifname "wan"`: leaves through this interface.
- **`snat to ADDRESS`** for a fixed address. **`masquerade`**: take the address that the interface has at the moment. Good if it changes (DSL, DHCP).
- The rules are read from top to bottom. The first one that fits wins. So the exact rule for pc2 stands above the general one.
- NAT rules see only the **first** packet of a connection. The rest goes by the table. So **a changed rule does not change running connections**. After a change: `sudo conntrack -F` empties the table (and cuts the connections).

And two things that everybody forgets: the router must route (`net.ipv4.ip_forward = 1`), and the firewall must allow the traffic. **NAT is not permission.** With DNAT, the firewall sees the **new** target address (192.168.1.80), because DNAT comes first.

### Hairpin: reachable from outside, but not from inside

```guess
? The shop page works from everywhere in the world. Only in the café itself, it does not open. The server stands in the café. What is the reason?
- The café has bad Wi-Fi
+ Inside, people use the outside address, and the answer takes a shortcut that the browser does not expect
! You write to the company, and Anna answers you directly from the next room, under her own name. You think: "I did not write to any Anna." So you throw the answer away. The picture of the solution is below.
```

The web server is reachable at 203.0.113.50 from the internet. pc1, in the same network, tries the same address:

```console
$ sudo ip netns exec pc1 curl -s -m 3 http://203.0.113.50/
$ sudo ip netns exec nat conntrack -L
tcp      6 116 SYN_SENT src=192.168.1.11 dst=203.0.113.50 sport=57738 dport=80 packets=1 bytes=60 [UNREPLIED] src=192.168.1.80 dst=192.168.1.11 sport=80 dport=57738 packets=0 bytes=0 mark=0 use=1
```

No answer. Why?

```mermaid
sequenceDiagram
  participant P as pc1 .11
  participant N as nat .1
  participant W as web .80
  P->>N: SYN from .11 to 203.0.113.50
  N->>W: SYN from .11 to .80 (target changed)
  W->>P: SYN, ACK from .80 to .11, DIRECTLY
  Note over P: I asked 203.0.113.50.<br/>Who is .80? Throw away
```

The web server sees the source .11, which is in its own network. So it answers directly and not through the router. Nobody changes the address back.

**Remedy 1, hairpin NAT** (NAT loopback, NAT reflection): the router also changes the source, so that the answer must come back through it:

```bash
sudo ip netns exec nat nft add rule ip nat postrouting ip saddr 192.168.1.0/24 ip daddr 192.168.1.80 oifname lan masquerade
```

Now it works. The price: in the log of the web server, all inside users have the address 192.168.1.1.

**Remedy 2, better: split DNS.** Inside, the name points directly to 192.168.1.80. (See [Split DNS](/networking/22-dns-advanced/#split-dns).)

### When the ports run out

Each connection to **the same target address and port** needs an own port of the public address. The default range on Linux and on cloud devices is some ten thousands. Sounds like a lot. But a closed connection still occupies its entry for up to 120 seconds. A program that opens 1000 short connections per second to the same API has used up everything after one minute.

**A second limit is in small routers:** they allow only a certain number of connections for each device, or to each target, as a protection against floods. Thirty phones behind one address, all to the same telephone provider, can reach it. Raise the limit, or make an exception for this provider.

In the lab, we allow only four ports (2000 to 2003) and start eight downloads. Four get through at once. The others get **no** answer. They repeat their SYN, and some give up. The router counts:

```console
$ sudo ip netns exec nat conntrack -S
cpu=0   	found=0 invalid=0 insert=0 insert_failed=3 drop=3 early_drop=0 error=0 search_restart=0 clash_resolve=0 chaintoolong=0
```

`found`, `insert`, `search_restart`, `clash_resolve` and `chaintoolong` are inner counters of the table. You can ignore them.

One line for each CPU. **`insert_failed`** and **`drop`**: new connections for which no entry was possible. The other counters show other problems: `invalid` packets that fit to nothing, `early_drop` old entries deleted because the table was full, `error` faulty packets.

The second limit is the size of the table:

```console
net.netfilter.nf_conntrack_max = 262144
net.netfilter.nf_conntrack_count = 3
```

If count reaches max, the kernel writes `nf_conntrack: table full, dropping packet` to the log, and **new** connections fail, while old ones go on working. It feels like "the network is broken a little".

Remedies: keep connections open and use them again, more public addresses, shorter times, no NAT where it is not needed.

And for a full **table** of connections: first find out who fills it (`sudo conntrack -L | sed 's/^[^=]*src=\([^ ]*\).*/\1/' | sort | uniq -c | sort -n` counts the entries for each sender: often one single computer with malware or a scan). Then, if there is enough memory, a larger table: `sudo sysctl -w net.netfilter.nf_conntrack_max=524288`.

**Two details of the command:** `sort -n` sorts by number and puts the largest **last**. With `sort -rn`, the largest comes first. And for one column of a text with changing gaps, `awk '{print $4}'` is easier than `cut`: it takes the fourth word, however many spaces stand between.

### Time limits

An entry dies if nothing passes for some time:

| Protocol | Linux default | Often on other devices |
| --- | --- | --- |
| TCP, established | 5 days (432000 s) | 350 s at the NAT gateway of AWS, 5 to 60 minutes on firewalls |
| UDP, one direction | 30 s | 30 to 60 s |
| UDP, both directions | 120 s | |

After that, the "reference number" is unknown. Your open SSH session hangs. That is why VPNs and phones send small packets every 25 seconds (**keepalive**).

### What NAT breaks

- **Nobody can start from outside.** Good for protection by chance, bad for phone calls, games, own servers. Programs help themselves: **STUN** (ask a server outside: what do I look like?), **hole punching** (both sides send at the same time), **TURN** (a server in the middle passes everything on), **UPnP** (the program asks the router to open a port, comfortable and dangerous). STUN fails with **symmetric NAT**: there, the router takes another public port for **each target**, so the answer of the STUN server is not valid for the other side. Then only TURN helps.
- **Protocols with addresses inside the data:** FTP (files) and SIP (it sets up phone calls, [Mail, files and other services](/networking/25-mail-and-files/)) write their own address into the text. The router must read and change it (**ALG**, application layer gateway). Often it makes things worse, and one switches it off. A sign of it: a call that always ends after about 32 seconds. A confirmation never arrived, and SIP gives up.
- **IPsec:** its packets (ESP) have no ports, so PAT cannot tell two computers apart. So ESP is packed into UDP 4500 (**NAT traversal**). The variant AH also protects the addresses in the IP header, and does not work through NAT at all.
- **Finding out who it was:** a complaint about 203.0.113.50 can mean 500 people. You need the time and the **port**, and a log.

**Why is changing the text not enough?** FTP and SIP open a **second** connection, to the address and port that stand in the text: FTP for the file, SIP for the voice (RTP). So the helper must do two things: write the public address into the text, **and** open this port in the firewall for a moment. If SIP is encrypted, it can read nothing and helps nobody.

**Why does such a helper often do harm?** Many of them change the text wrongly, or only half of it. Or the server of the provider already repairs the address, and now it is repaired twice. Then the last confirmation goes to a wrong address, and after 32 seconds the call ends. So with trouble in internet phone calls, switch the SIP helper of the router off first, and test again.

 Other ways: passive FTP, STUN (the phone asks a server outside "how do you see me?"), or a session border controller, a special gate for calls.

**NAT is not a firewall.** It hides, but it does not check. What a program inside has opened is open. In IPv6, there is normally no NAT, and the protection comes from a real firewall that allows nothing from outside.

### Carrier-grade NAT

```scene
title Some providers do the trick a second time
h phone 0,0.5 "Phone" "192.168.1.11"
r router 34,0.5 "Your router" "100.64.3.9"
p router 70,0.5 "Provider" "203.0.113.7"
i internet 100,0.5 "Internet"
h -- r
r -- p
p -- i
```

With two books on the way, port forwarding on **your** router is not enough. The letter from outside already ends at the provider.

Many providers have no more public addresses for each customer. They do a second NAT in their own network. The customer gets an address from **100.64.0.0/10**, or a private one. This is **CGNAT**. Why an own range? At home, customers already use 10.x, 172.16.x and 192.168.x. An address from these between router and provider could collide.

**How does the provider know later who it was?** Many give each customer a fixed **block of ports** of a shared address, for example 1008 ports. So 64 customers fit on one address. The provider writes one log line per block, and not one per connection. A customer who needs more ports at once gets no new connections.

How to recognise it: the address on the WAN side of your router is different from the one that a web page shows you. The consequence: **port forwarding on your own router has no effect**, because the router of the provider in front knows nothing of it. Ways out: IPv6, a public address for extra money, or a tunnel to a server outside ([WireGuard](/networking/33-wireguard/)).

**"The web page thinks that I live in another city."** Pages guess the place by the public address, from a list. Behind CGNAT, this address belongs to the NAT device of the provider, perhaps 300 km away. You cannot correct this in your router.

### IPv6: NAT64 and DNS64

In a network with only IPv6, how do you reach a server that has only IPv4?

1. **DNS64:** the DNS server finds only an A record, 203.0.113.1. It invents an AAAA from it: `64:ff9b::cb00:7101` (the prefix 64:ff9b::/96 and the IPv4 address in hex).
2. **NAT64:** the router for this prefix translates the packet to IPv4 and back.

An invented answer has no signature. DNS answers can carry one (**DNSSEC**, on the page [DNS: own zones and DNSSEC](/networking/22-dns-advanced/)). A device that checks it itself refuses it for signed names. So let the DNS64 server do the check, or let the device make the AAAA itself after its check, or use 464XLAT.

Mobile phone networks work like this. Programs with a typed IPv4 address do not work there; for them, there is **464XLAT**. The other word, **NPTv6**, only exchanges the front part of IPv6 addresses 1:1.

### On Cisco devices

Cisco has four words. They sound worse than they are. The first word says **where the device is**, the second **from where you look at it**:

| Word | Meaning | Here |
| --- | --- | --- |
| **Inside local** | Our device, as seen inside | 192.168.1.11 |
| **Inside global** | Our device, as seen outside | 203.0.113.50 |
| **Outside global** | The foreign device, as seen outside | 203.0.113.1 |
| **Outside local** | The foreign device, as seen inside | Mostly the same, 203.0.113.1 |

First, mark the interfaces. Without this, nothing happens:

```text
R1(config)# interface g0/0
R1(config-if)# ip nat inside
R1(config-if)# interface g0/1
R1(config-if)# ip nat outside
```

**PAT for all** (the normal case). An access list says who may be translated:

```text
R1(config)# access-list 1 permit 192.168.1.0 0.0.0.255
R1(config)# ip nat inside source list 1 interface g0/1 overload
```

`overload` makes it PAT. **Without this word**, and with the one address of an interface, only one device at a time can go out.

**This access list is only a selection, not a filter.** A computer that it does not permit is **not blocked**. It is sent on with its private address, and then gets no answer from the internet.

**Not this command:** `ip nat outside source ...` sounds similar, but translates the address of the **other** side. For internet access, you need `inside source`.

**With a pool of addresses:**

```text
R1(config)# ip nat pool PUBLIC 203.0.113.52 203.0.113.60 netmask 255.255.255.0
R1(config)# ip nat inside source list 1 pool PUBLIC overload
```

**Dynamic NAT** is the same **without** `overload`: `ip nat inside source list 1 pool PUBLIC`. Each device gets an own public address from the pool, first come, first served. A pool from 203.0.113.52 to .60 has 9 addresses. The tenth device gets nothing until one becomes free (24 hours is the normal time). So PAT is used nearly everywhere. And leave addresses with a static entry (see below) out of the pool.

**Who answers for the addresses of the pool?** The router itself. If the pool lies in the outside network, it answers ARP questions for **every** address in it. So the pool may contain only free addresses. If the gateway of the provider is in it, two devices claim one address, and everything stops.

**Static 1:1, and one port:**

```text
R1(config)# ip nat inside source static 192.168.1.12 203.0.113.51
R1(config)# ip nat inside source static tcp 192.168.1.80 80 203.0.113.50 80
```

If the provider changes your public address, name the **interface** in place of the address: `ip nat inside source static tcp 192.168.1.80 443 interface g0/1 8443`. From outside it is port 8443, inside 443.

**The new public address does not work from outside, but surfing does.** 203.0.113.51 stands on no interface. Somebody must answer the question of the provider "who has 203.0.113.51?". The Cisco router does it by itself (**proxy ARP**). On some firewalls, you must switch it on or add the address. The other way: the provider routes the address to you. In the capture outside, the fault looks like this: `who-has`, again and again, without an answer.

**One port is not the whole server.** A static entry for only port 25 works for mails that **come in**. When the mail server itself sends, it uses another port, no entry fits, and it leaves with the shared address of all PCs. Other mail servers then refuse it. So give the mail server a full 1:1 entry, or write the shared address into the [SPF record](/networking/25-mail-and-files/).

**A whole network in one line:** `ip nat inside source static network 10.1.5.0 198.51.100.0 /24`. The front part is exchanged, the last part stays: 10.1.5.77 becomes 198.51.100.77.

**Two networks with the same private range,** for example after a company was bought: both have 10.1.0.0/16. For a short time, translate **both** sides into ranges that nobody uses, 1:1 as above. A sees B as 10.201.0.0/16, and B sees A as 10.202.0.0/16. The DNS must give the translated addresses. In the long run, one side gets new addresses.

**Why must both sides be translated?** A PC with 10.1.4.7 wants to reach 10.1.9.20 on the other side. But this address also exists in its **own** company. If the PC has the mask /16, it asks by ARP on its own cable and never gives the packet to the router. If it has /24, the router gets the packet, but sends it to its own 10.1.9.0/24. A tunnel or a one-sided NAT does not help, because the packet never leaves the own side. The PC needs a **different** address as the target, 10.201.9.20.

```text
R1# show ip nat translations
Pro  Inside global         Inside local          Outside local         Outside global
tcp  203.0.113.50:57814    192.168.1.11:57814    203.0.113.1:80        203.0.113.1:80
---  203.0.113.51          192.168.1.12          ---                   ---
```

The first line is a dynamic entry of PAT, with ports. The second one is static: no protocol, no port, always there.

| Check | Shows |
| --- | --- |
| `show ip nat translations` | The table |
| `show ip nat statistics` | Which interfaces are inside and outside, how many translations are active, how full the pool is. `Hits` and `Misses` at the top: packets that found an entry, and packets that needed a new one, so misses are normal there. The `misses` in the line of the **pool** are bad: no address was free |
| `clear ip nat translation *` | Empty it. Needed before you change a rule |
| `debug ip nat` | Live. Careful |

**`%Dynamic mapping in use, cannot remove`:** somebody is using the rule just now. Empty the table and remove the rule at once after it. This cuts the running connections of the users, so choose the time well.

**Typical exam faults:** inside and outside exchanged; `overload` missing; the access list does not contain the network; the provider has no route to the pool addresses; no default route.

**Access list and NAT, the order at Cisco:** for packets from **outside**, the access list at the outer interface is checked **before** NAT. So it must allow the **public** address: `permit tcp any host 203.0.113.50 eq 80`. (With Linux it is the other way round: the forward chain sees the new, private address.) For packets from inside, the list at the inner interface sees the private address.

**And from inside to outside?** The order is: (1) look up the **route**, (2) translate, (3) check the outgoing access list at the outer interface. Two things follow. If the router has no route (no default route), it never reaches step 2, and the NAT table stays **empty**. So an empty table can be a routing fault. And an access list with `out` at the outer interface already sees the **public** sender. If it permits only the private network, nothing gets out.

**Two providers:** one rule for each exit, with a route map that looks at the outgoing interface:

```text
route-map ISP1 permit 10
 match ip address 1
 match interface g0/1
route-map ISP2 permit 10
 match ip address 1
 match interface g0/2
ip nat inside source route-map ISP1 interface g0/1 overload
ip nat inside source route-map ISP2 interface g0/2 overload
```

After a change of the line, delete the old entries: `clear ip nat translation *`. Otherwise a constant stream such as a telephone (UDP) keeps its old entry alive and stays broken.

## Worked example

**Problem:** "Every day between 11 and 13, about 3 % of the payments in our cloud fail with a timeout. The payment provider says: we are fine."

1. **Pattern:** new connections fail, only at the time of high load. Existing ones work.
2. All 40 servers go through **one NAT gateway** with one public address to **one** target address and port 443.
3. **Calculate:** at noon 900 new connections per second. Each occupies a port for about 60 seconds: 54 000. The limit per target is about 55 000 (AWS). That fits.
4. **Proof:** the metric `ErrorPortAllocation` of the gateway is not zero, only at noon.
5. **Quick help:** two more public addresses at the gateway: three times as many ports.
6. **Real repair:** the program opened a new connection for every payment. With a connection pool of 50, there are 5 new connections per second. This also saves one round trip and the TLS handshake for each payment.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. The picture is in the [mental model](#mental-model).

1. `sudo ./23-nat/setup.sh`
2. `on pc1 curl http://203.0.113.1/` and `on pc2 curl http://203.0.113.1/`. Who does the server see? `journalctl -u netlab-web-internet-80 -o cat | tail -2`:

   ```console
   ::ffff:203.0.113.50 - - [23/Dec/2026 08:35:48] "GET / HTTP/1.1" 200 -
   ::ffff:203.0.113.51 - - [23/Dec/2026 08:35:48] "GET / HTTP/1.1" 200 -
   ```

3. **The table:** `on nat conntrack -L`. Find pc1 and pc2, and compare the two halves.
4. **Before and after:** two terminals: `on nat tcpdump -n -i lan tcp port 80` and `on nat tcpdump -n -i wan tcp port 80`. Then `on pc1 curl -s http://203.0.113.1/`.
5. **Port forwarding:** `on internet curl http://203.0.113.50/`: `hello from web`.
6. **Hairpin:** `on pc1 curl -m 3 http://203.0.113.50/` hangs. Add the rule from [above](#hairpin-reachable-from-outside-but-not-from-inside), and try again. Who does the web server see now? `journalctl -u netlab-web-web-80 -o cat | tail -1`
7. **Not from outside:** `on internet ping -c1 -W1 192.168.1.11`: `Network is unreachable` or no answer. The private address does not exist there.
8. `sudo ./23-nat/teardown.sh`

## Exercises

**Recall**

1. What does PAT use to tell the connections apart?
2. What is the difference between static NAT and port forwarding?
3. What do "inside local" and "inside global" mean?

**Apply**

4. Write the nftables rule: port 2222 on 203.0.113.50 shall lead to SSH (22) on 192.168.1.12.
5. Write the Cisco configuration: 10.0.0.0/8 inside on g0/0, all with the address of g0/1.
6. In the lab: start a slow download with `on pc1 curl --limit-rate 1k http://203.0.113.1/slow` and watch the entry in a second terminal with `on nat conntrack -L`. How does the state change?

**Troubleshoot**

7. Port forwarding is configured, but from outside there is a timeout. Name four places to check.
8. `show ip nat translations` is empty, although users are trying. What is probably wrong?
9. An SSH session through a firewall hangs after exactly 15 minutes without typing. What do you do?

**Design**

10. An office with 800 people. Is one public address enough? Calculate roughly.
11. Two companies merge. Both use 10.0.0.0/16. They need access to each other's servers tomorrow. What do you do now, and what later?
12. Your friend at home wants to run a small server, but the router has the WAN address 100.72.3.9. What do you advise?

<details>
<summary>Solutions</summary>

1. The ports (together with protocol and target).
2. Static NAT: the whole address, all ports, both directions. Port forwarding: only one port.
3. Inside local: the private address of our device. Inside global: the public address under which it appears outside.
4. `nft add rule ip nat prerouting ip daddr 203.0.113.50 tcp dport 2222 dnat to 192.168.1.12:22`.
5. `interface g0/0`, `ip nat inside`, `interface g0/1`, `ip nat outside`, `access-list 1 permit 10.0.0.0 0.255.255.255`, `ip nat inside source list 1 interface g0/1 overload`.
6. While it is running: `ESTABLISHED` or, if the server has already closed its side, `CLOSE_WAIT`. After the end: `TIME_WAIT`, and the seconds count down.
7. The firewall rule for the new target; the server itself (does it listen, is its firewall open?); the default gateway of the server; CGNAT in front; the port blocked by the provider; tested from inside without hairpin.
8. Inside and outside are missing or exchanged, or the access list does not fit.
9. The firewall deletes the silent entry. `ServerAliveInterval 60` in SSH, or a longer limit on the firewall.
10. 800 people × about 100 to 200 open connections = up to 160 000. But the limit counts per target. For popular targets, it can become tight. Use two to four addresses, and IPv6.
11. Now: NAT 1:1 of both networks, A appears as 10.101.0.0/16, B as 10.102.0.0/16, with DNS names for the servers. Later: give one company new addresses.
12. That is CGNAT, port forwarding is useless. IPv6, a public address from the provider, or a tunnel to a small rented server.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./23-nat/break.sh`. It prints two commands.

**What the users report:** (1) Customers: "Your web page does not open." (2) Colleagues: "The internet is strange. With few things open, it works. With many, some fail."

<details>
<summary>Solution</summary>

1. `on internet curl -m 3 http://203.0.113.50/`: timeout. While it waits, `on nat conntrack -L`:

   ```text
   SYN_SENT src=203.0.113.1 dst=203.0.113.50 ... [UNREPLIED] src=192.168.1.8 dst=203.0.113.1 ...
   ```

   The second half shows where the router sends it: 192.168.1.**8**. The web server is 192.168.1.80. A capture on `lan` shows `ARP, Request who-has 192.168.1.8`, and nobody answers.
2. The other problem: `on nat conntrack -L -p tcp --dport 80` during the downloads: only the ports 2000 to 2003 appear in `dport=` of the second half. `on nat conntrack -S`: `insert_failed` and `drop` are growing. The ports are used up.
3. The rules with their numbers: `on nat nft -a list table ip nat`:

   ```text
   ip daddr 203.0.113.50 tcp dport 80 dnat to 192.168.1.8:80 # handle 9
   ip protocol tcp oifname "wan" masquerade to :2000-2003 # handle 11
   ```

   `-a` shows the **handle**, the number by which you can change a rule.
4. Repair (with the numbers from your output):

   ```text
   on nat nft replace rule ip nat prerouting handle 9 ip daddr 203.0.113.50 tcp dport 80 dnat to 192.168.1.80:80
   on nat nft delete rule ip nat postrouting handle 11
   ```

   After that, the general `masquerade` line below it applies to TCP too. The page opens, and all eight downloads say `ok`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which part of the packet does a home router change on the way out?
- The target address
+ The source address, and if needed the source port
- Only the MAC address
! Source NAT with ports, PAT.

? Which word makes a Cisco NAT rule a PAT rule? Type it.
~ overload
! Many inside devices share one address.

? 192.168.1.11 appears outside as 203.0.113.50. What is 203.0.113.50 in the words of Cisco?
- Inside local
+ Inside global
- Outside local
! Our device, seen from outside.

? In which chain must destination NAT happen?
+ prerouting
- postrouting
- output
! Before the routing decision, because the target changes.

? From outside, the web server is reachable by the public address, from inside not. What is missing?
- A default route
+ Hairpin NAT or split DNS
- A DHCP server
! The server answers directly, and the client does not accept it.

? Which address range do providers use for carrier-grade NAT? Type it with its prefix length.
= 100.64.0.0/10
! Port forwarding at home then has no effect.

? You changed a NAT rule, but the running connection behaves as before. Why?
- The rule has a typing mistake
+ The entry in the connection table still applies
- NAT rules need a restart
! Only the first packet of a connection meets the rules.

? New connections fail at high load, old ones go on. What do you think of first?
+ Ports or connection table used up
- A broken cable
- A wrong netmask
! Look at the counters.

? What does DNS64 do?
- It encrypts DNS
+ It makes an IPv6 address out of an IPv4 address, for NAT64
- It shortens IPv6 addresses
! With the prefix 64:ff9b::/96.

? Is NAT a firewall?
- Yes, completely
+ No, it only changes addresses and does not check
- Only with IPv6
! You still need rules.
```

## Common mistakes

- **Testing port forwarding from inside.**
- **Forgetting the firewall rule** beside the NAT rule.
- **NAT inside the own company** without need. It makes logs and faults unreadable. Route instead.
- **The server has another default gateway.** Then the answers go another way, and nothing works.
- **UPnP on at home** and forgotten.
- **Not writing down ports in the log.** Then nobody can find out later who it was.

## In production

- **Clouds:** private machines go out through a **NAT gateway** (per zone, costs per GB). Machines with a public address have a 1:1 NAT: `ip addr` shows only the private one. That confuses many.
- **Docker** does both: `masquerade` for the way out, `dnat` for `-p 8080:80`. Look with `sudo nft list ruleset`.
- **Kubernetes:** the address of a service is a DNAT on every node. With SNAT, the program sees the address of the node and not of the user (`externalTrafficPolicy: Local` changes that).
- **Load balancers** are DNAT with a choice.

## Oral questions

1. *How can 50 people use one public address?* Strong answer: source address and port, table with both halves, automatic way back. ([What happens to one packet](#what-happens-to-one-packet))
2. *Static NAT, dynamic NAT, PAT: when what?* Strong answer: the table with one example each, and the pool that becomes empty. ([Two directions, four kinds](#two-directions-four-kinds))
3. *Why does the own web page not open from inside?* Strong answer: the way of the answer, hairpin, split DNS, the price of each. ([Hairpin](#hairpin-reachable-from-outside-but-not-from-inside))
4. *What happens when the ports run out, and how do you notice?* Strong answer: only new connections, per target, counters, reuse. ([When the ports run out](#when-the-ports-run-out))
5. *Does IPv6 need NAT for security?* Strong answer: no, a stateful firewall does the job; what NAT breaks. ([What NAT breaks](#what-nat-breaks))

## Cheat sheet

| Task | nftables | Cisco |
| --- | --- | --- |
| All share the outside address | `oifname "wan" masquerade` | `ip nat inside source list 1 interface g0/1 overload` |
| 1:1 | `snat to` and `dnat to` | `ip nat inside source static LOCAL GLOBAL` |
| One port | `tcp dport 80 dnat to 192.168.1.80:80` | `ip nat inside source static tcp LOCAL 80 GLOBAL 80` |
| Table | `conntrack -L` | `show ip nat translations` |
| Empty it | `conntrack -F` | `clear ip nat translation *` |
| Losses | `conntrack -S` | `show ip nat statistics` |

## Primary sources

- [RFC 3022: traditional NAT](https://www.rfc-editor.org/rfc/rfc3022), [RFC 6598: 100.64.0.0/10](https://www.rfc-editor.org/rfc/rfc6598), [RFC 6146: NAT64](https://www.rfc-editor.org/rfc/rfc6146), [RFC 6147: DNS64](https://www.rfc-editor.org/rfc/rfc6147)
- [nftables wiki: NAT](https://wiki.nftables.org/wiki-nftables/index.php/Performing_Network_Address_Translation_(NAT)), [Kernel: conntrack sysctls](https://docs.kernel.org/networking/nf_conntrack-sysctl.html)
- [Cisco: NAT configuration guide](https://www.cisco.com/c/en/us/support/docs/ip/network-address-translation-nat/13772-12.html)

```next
You know the biggest trick of the internet, and why a stranger cannot simply knock at your camera.
You can now build a network that works. But "it works" is not "it is fast". Mira pays for a line ten times as fast, and her backup needs exactly as long as before. The provider is not guilty. Who is?
/networking/19-tcp-performance/ | TCP speed
```
