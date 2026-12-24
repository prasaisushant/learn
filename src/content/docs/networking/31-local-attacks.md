---
title: Attacks on the local network
description: ARP spoofing, MAC flooding, rogue DHCP and access points, VLAN hopping, and the defences port security, DHCP snooping, DAI, RA guard and 802.1X with RADIUS and TACACS+.
sidebar:
  label: Local attacks and 802.1X
  order: 31
---

*Tested on Ubuntu 26.04.1 LTS with dsniff 2.5 and nftables. The Cisco parts come from the documentation of Cisco. We did not run them.*

```story
The guest at table five closes the laptop. He is a friend of yours, and you asked him to test the café. "In five minutes, I had everything that ran through here," he says. "I did not break into anything. I only **lied** a little."
"To whom?" asks Mira. "To the laptops. And they are so trusting."
```

```guess
? A device calls into the network: "The address of the router belongs to me!" Who checks whether this is true?
- The switch
- The router
+ Nobody
! ARP comes from 1982. In those days, everybody in a network knew everybody else. There is no proof in it, only trust.
```

## The basics first

### The lie

You remember ARP: "Who has this address?", and the owner answers. But nobody checks whether the answer is **true**. And a device even believes answers to questions that it never asked.

```scene
title ARP spoofing: the man in the middle
v laptop 0,0.4 "Victim"
s switch 45,0.4 "Switch"
r router 100,0.4 "Router"
x bad 45,1.6 "Liar"
v -- s
s -- r
s -- x
step The liar tells the victim: "The router? That is me!" | x>s>v "I am the router" red | hi v
step He tells the router: "The laptop of the victim? That is me!" | x>s>r "I am the laptop" red | hi r
step The victim sends its data to the "router". It goes to the liar. | v>s>x "for the internet" | hi x
step He reads it and passes it on. Everything works, only a little slower. **Nobody notices anything.** | x>s>r "for the internet" orange | hi r
```

Such a position is called **man in the middle**, or more modern, **on-path attack**. If the traffic is encrypted with TLS, he sees only envelopes. This is one more reason for the lock in the browser.

### The second lie

A new laptop shouts: "Can somebody give me an address?" The liar answers faster than the real reception: "Of course! And your gateway is... me." This is a **rogue DHCP server**.

Both lies have the same root: **in the own street, everybody believes everybody.**

### The switch becomes a caretaker

Who sees every message in the street? The switch. A good switch can do more than pass on. It can **think along**:

```cards
book | DHCP snooping | Only the socket of the real reception may give out addresses. And the switch writes down: who got which address, at which socket?
passport | DAI | Someone says "I am 192.168.1.1"? The switch looks into this book. If it is a lie, the message is thrown away.
lock | Port security | At this socket, only one device (or two). If suddenly 5000 appear, the socket is closed.
person | 802.1X | Before the socket opens at all: who are you? Name and password, or a certificate.
```

```scene
title The same lie, with an attentive switch
v laptop 0,0.4 "Victim"
s switch 45,0.4 "Switch" "with a book"
r router 100,0.4 "Router"
x bad 45,1.6 "Liar"
v -- s
s -- r
s -- x
step "I am the router!" | x>s "I am the router" red | hi s
step The switch looks into its book: "At socket 7 lives .57. And you say that you are .1? A lie." It throws the message away and writes it into the diary. | | hi s
step The victim never hears the lie. | v>s>r "for the internet" green | hi r
```

```guess
? Which of these protections needs the book of DHCP snooping?
+ DAI, the check of the ARP answers
- Port security
! DAI compares each claim with the book. So without snooping, DAI has nothing to compare with. And devices with a fixed address do not stand in the book. For them, you must write a line by hand.
```

### Before you open the door: 802.1X

In many companies, the network socket in the meeting room is **dead** until you say who you are:

```scene
title Three players at the door
l laptop 0,0.5 "Laptop" "wants to come in"
s switch 50,0.5 "Switch" "the door"
r book 100,0.5 "RADIUS server" "has the list"
l -- s
s -- r
step You plug in. The door is closed. The switch asks only: "Who are you?" | s>l "who are you?" orange | hi s
step You answer. The switch does not know the names itself. It passes the answer on. | l>s>r "Asha + proof" | hi r
step The server knows Asha: "Yes, let her in. And put her into VLAN 20." | r>s "yes, VLAN 20" green | hi r
step The door opens. | s>l "welcome" green | hi l
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Network defence](/networking/32-network-defence/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

The firewall to the internet is expensive and good. Then a visitor plugs a small computer into the socket of the meeting room. He is **inside**. No firewall sees him. The basics of the local network (ARP, DHCP, Ethernet) are from a time when everybody trusted everybody: each answer is believed, no matter who sends it.

This page shows the attacks in a closed lab, so that you recognize them and can switch on the protection of the switch. **Use them only in your own lab.** In a foreign network without permission in writing, this is a crime in most countries.

## Objectives

After this page you can:

- explain and recognize ARP spoofing, MAC flooding, rogue DHCP, evil twin and VLAN hopping
- say which protection helps against which attack
- configure port security, DHCP snooping and DAI, and bring a blocked port back
- explain 802.1X with its three roles
- compare RADIUS and TACACS+ and explain AAA

## Prerequisites

- [Ethernet and ARP](/networking/06-ethernet-and-arp/)
- [VLANs](/networking/11-vlans/)
- [DHCP](/networking/20-dhcp/)
- [IPv6](/networking/13-ipv6/) for router advertisements

## Mental model

A **house with flats**. The street door is well locked. But inside:

- The name plates at the letter boxes are pieces of paper. Anybody can stick his name over yours (**ARP spoofing**).
- Someone sits down at the entrance and says "I am the caretaker, please follow me" (**rogue DHCP**).
- The protection: the caretaker, the switch, knows who has moved in where (**DHCP snooping**), compares every plate with his book (**DAI**), and looks at the ID card before he opens a flat (**802.1X**).

```mermaid
flowchart LR
  pc["pc<br/>10.1.0.10<br/>MAC ...:01"] ---|"port1"| sw1["sw1"]
  server["server<br/>10.1.0.80<br/>MAC ...:03"] ---|"port2"| sw1
  r1["r1<br/>10.1.0.1"] ---|"port3"| sw1
  attacker["attacker<br/>10.1.0.66<br/>MAC ...:07"] ---|"port4"| sw1
```

## In depth

### ARP spoofing

ARP asks: "Who has 10.1.0.80?" Everybody may answer, and even without a question. So the attacker simply says to the pc again and again: "10.1.0.80 is **me**."

**The word spoofing** means: to fake who you are. You can fake a MAC address, an IP address, an ARP answer, a DNS answer, the sender of a mail, the number of a phone call, or the name of a Wi-Fi.

**Windows helps the liar.** If the DNS does not know a name, a PC may shout the question into the local network, by **LLMNR** or **NetBIOS**: "Who is `filesrv1`?" An attacker answers "that is me", and the PC sends its login data (as an NTLM hash). The attacker guesses the password from it at home, or passes the login on at once. Switch both off by group policy, and require SMB signing.

Before and after, in the lab:

```console
$ ip neigh
10.1.0.80 dev eth0 lladdr 02:00:00:00:00:03 REACHABLE
$ curl http://10.1.0.80/
hello from server
```

```console
$ ip neigh
10.1.0.80 dev eth0 lladdr 02:00:00:00:00:07 REACHABLE
10.1.0.66 dev eth0 lladdr 02:00:00:00:00:07 DELAY
$ curl http://10.1.0.80/
hello from server, please enter your password again
```

`lladdr` is the MAC address. It has changed from `:03` to `:07`. And two addresses have the **same** MAC: this is the most important sign.

On the cable:

```console
09:23:15.207621 02:00:00:00:00:07 > 02:00:00:00:00:01, ethertype ARP (0x0806), length 42: Reply 10.1.0.80 is-at 02:00:00:00:00:07, length 28
```

From MAC `:07` to the pc: "10.1.0.80 is at `:07`". There was no question before.

The attacker is now **on path** (also called man in the middle): everything goes through him. He can read, change, or throw away. If he does the same for the default gateway, he has the whole internet traffic of the pc.

**What helps?**

1. **Encryption:** with TLS or SSH, he sees only noise, and the pc warns about the false certificate. This works in every network.
2. **DAI** on the switch, see below.
3. Fixed entries (`ip neigh replace 10.1.0.80 lladdr 02:00:00:00:00:03 dev eth0 nud permanent`): only for a few very important devices.

An honest cause for the same sign is **two devices with the same address**. `arping -D -I eth0 10.1.0.80` asks if anybody uses this address.

### MAC flooding

The switch learns: "MAC X is at port 4", in a table with limited space. The attacker sends thousands of frames with invented senders. When the table is full, the switch does not find the real addresses any more and sends their frames out of **all** ports. The switch becomes a hub, and the attacker hears everything.

In the lab, three seconds of the tool `macof` filled the table from 22 to 1035 entries (`bridge fdb show br br0 | wc -l`). The Linux bridge has no small limit, so it is not full yet. A real switch has room for perhaps 8,000 to 32,000. To see the effect, we made the table small (50 places) and flooded again. Then pc opened a page of the server. **This is what the attacker saw on his own cable:**

```console
$ sudo ip netns exec attacker tcpdump -ni eth0 -c 3 host 10.1.0.80 and tcp
11:31:52.839913 IP 10.1.0.10.53356 > 10.1.0.80.80: Flags [S], seq 3537145746, win 64240, ...
11:31:52.840827 IP 10.1.0.80.80 > 10.1.0.10.53356: Flags [S.], seq 712360284, ack 3537145747, win 65160, ...
11:31:52.841706 IP 10.1.0.10.53356 > 10.1.0.80.80: Flags [.], ack 1, win 63, ...
```

(Shortened.) A conversation between two others. The switch had no place left for their addresses.

**What helps: port security.** One port gets one or two MAC addresses, not a thousand.

### Rogue DHCP and starvation

- **Rogue DHCP server:** a second server answers faster and gives out a wrong gateway or a wrong DNS server. Often it is not even an attack but a home router that somebody brought along.
- **DHCP starvation:** ask with thousands of invented MAC addresses until the pool is empty. Then come with an own server.

**Office PCs suddenly have addresses like 192.168.137.x?** Then a **Windows PC** gives them out. Somebody switched on the mobile hotspot or *Internet Connection Sharing* there. This PC is now a DHCP server with the address 192.168.137.1.

**What helps: DHCP snooping.**

The same with IPv6: **false router advertisements**. One packet is enough, and all computers take the attacker as the gateway, even in networks where nobody uses IPv6 on purpose. **What helps: RA guard.**

### VLAN hopping

Get from VLAN 10 to VLAN 20, although no router allows it:

1. **Switch spoofing:** the attacker pretends to be a switch, and the port becomes a trunk by itself (DTP). Then he has **all** VLANs. Protection: `switchport mode access`, `switchport nonegotiate`.
2. **Double tagging:** he packs **two** VLAN tags around the frame. The first switch takes the outer one away, because it is the native VLAN, and sends the rest over the trunk. The next switch sees the inner tag: VLAN 20. The condition: the attacker sits in the VLAN that is the **native VLAN** of the trunk. And only **one direction** works: the victim answers with a normal frame in VLAN 20, nobody puts two tags on it, so the answer never comes back to him. He can send, but not receive. Protection: a native VLAN that nobody uses.

### Attacks on wireless

```guess
? In the list on your phone appear two networks with the name "BlueCup". What could the second one be?
- A mistake of the phone
+ The access point of a thief who waits until you connect to it
! Anybody may choose any name. This is called an **evil twin**. So in foreign Wi-Fi: never click away a certificate warning.
```

- **Rogue access point:** a foreign or forbidden AP hangs in your network. An employee wanted better reception.
- **Evil twin:** a false AP with the **same name** as yours. The phones connect to the stronger signal. Protection: WPA3 or 802.1X with a check of the certificate, and wireless systems that search for foreign senders (WIDS).
- **Deauthentication:** throw people out with false "goodbye" frames. Protection: protected management frames (802.11w).

**Wardriving:** somebody drives through the streets with a laptop or phone and maps all wireless networks. It is only looking, but it finds the weak ones.

**The controller can throw clients off a foreign access point** (**containment**). Be very careful: it can hit the legal network of a neighbour, and in many countries it is forbidden. First find the box, then remove it or report it.

**A hotspot on the company laptop** is a rogue access point, too. Private phones come in behind a port that 802.1X has opened, and the switch sees only the MAC address of the laptop. Forbid connection sharing by a policy, and offer a guest Wi-Fi, so that nobody needs it.

### Attacks on people

The cheapest attack needs no technology. Exams ask for the names:

| Name | What happens |
| --- | --- |
| **Phishing** | False mail with a link. **Spear phishing**: made for one person. **Vishing**: by phone. **Smishing**: by SMS. **Whaling**: aimed at the bosses ("big fish") |
| **Watering hole** | The attacker does not come to you. He infects a web site that you visit anyway, for example that of your trade association, and waits there |
| **QR code phishing** (*quishing*) | A QR code on a poster, in a mail or glued over the real one leads to a false login page. The code **hides the address**. So look at the address that the phone shows, do not log in there, open the known page by hand, and report it |
| **Shoulder surfing** | Look over the shoulder at the password |
| **Dumpster diving** | Search the rubbish for papers. Against this and against curious visitors: a shredder, and a **clean desk**: no papers, passwords or badges lying around |
| **Tailgating** | Go through the door behind somebody. (Piggybacking: with his consent) |
| **Baiting** | An infected USB stick lies in the car park, "Salaries 2026" is written on it. Somebody plugs it in out of curiosity. Give it to IT, never plug it in |
| **Impersonation** | "I am from IT" |

**"Your PC has 5 viruses! Call this number!"** A web page with a loud warning is called **scareware**, and behind the number sits a false **tech support**. The page knows nothing about your PC. Do not call. Close the browser, if necessary with the Task Manager, and do not restore the old tabs. Then run a normal scan.

**How they get you:** hurry ("in ten minutes your account is closed"), fear, authority ("I am the director"), or your wish to help. When you feel one of these, **stop**. The answer is always the same: hang up, call back with a number that you **already know**, never read out a code, and report it.

**Rules for remote help**, so that a false "I am from IT" fails: only the approved program, there is a ticket, the user agrees and watches, and at the end the connection is closed and the program removed.

Technology helps only a little: training, second factor, shredder, doors for one person.

## The protection on the switch

### Port security

```text
interface GigabitEthernet0/5
 switchport mode access
 switchport port-security
 switchport port-security maximum 2
 switchport port-security mac-address sticky
 switchport port-security violation shutdown
```

| Line | Meaning |
| --- | --- |
| `port-security` | Switch it on. Without this line, all the others have no effect |
| `maximum 2` | At most two MAC addresses (phone and pc). Default: 1 |
| `mac-address sticky` | Learn the first ones and write them into the configuration |
| `violation ...` | What happens to the third one |

**A PC moves to another desk, and the new port closes.** With `sticky`, its MAC address is still bound to the **old** port. If a secured address appears at another secured port of the same VLAN, that is a violation, even if there is room. Delete it at the old port: `clear port-security sticky interface Gi1/0/3`. Then `shutdown` and `no shutdown` at the new one.

Without the line `switchport port-security` alone, IOS accepts the others without complaint, and **nothing is protected**. So always check `Port Security : Enabled`. (And without `switchport mode access`, a dynamic port refuses port security.)

| Violation | Drops the frames | Counts and reports | Closes the port |
| --- | --- | --- | --- |
| **protect** | Yes | No | No |
| **restrict** | Yes | **Yes** | No |
| **shutdown** (default) | Yes | Yes | **Yes: err-disabled** |

```text
SW1# show port-security interface GigabitEthernet0/5
Port Security              : Enabled
Port Status                : Secure-shutdown
Violation Mode             : Shutdown
Aging Time                 : 0 mins
Aging Type                 : Absolute
SecureStatic Address Aging : Disabled
Maximum MAC Addresses      : 2
Total MAC Addresses        : 2
Configured MAC Addresses   : 0
Sticky MAC Addresses       : 2
Last Source Address:Vlan   : 0200.0000.0007:10
Security Violation Count   : 1
```

On or off; state (`Secure-up` = good, `Secure-shutdown` = closed); reaction; whether learned addresses expire (three lines, 0 = never); allowed, present, typed in, learned by sticky; **the last sender and its VLAN**: here you find the culprit; number of violations. *Aging Type*: `Absolute` = an address is deleted after this time in any case. `Inactivity` = only if the device was silent for so long.

**Bring it back:** first remove the cause, then `shutdown` and `no shutdown` on the interface. Or automatically: `errdisable recovery cause psecure-violation` and `errdisable recovery interval 300`.

### DHCP snooping

The switch divides its ports:

- **Trusted:** here is the DHCP server or the way to it (uplink).
- **Untrusted:** all others. Offers from a server are thrown away here.

It also writes a book: which MAC got which address, at which port, in which VLAN. This **binding table** is the base for the next two protections.

**`trust` at the port of a user is wrong twice.** The switch writes only clients at **untrusted** ports into the book. So this PC is missing there, and DAI later throws its ARP away. And a false DHCP server at this port would be allowed.

```text
ip dhcp snooping
ip dhcp snooping vlan 10
interface GigabitEthernet0/24
 ip dhcp snooping trust
interface range GigabitEthernet0/1 - 20
 ip dhcp snooping limit rate 10
```

On globally; for VLAN 10; the uplink is trusted; the others may send 10 DHCP packets per second (against starvation).

**All ports are untrusted** until you say `trust`. And if a port sends more than 10 per second? Then the switch **closes it** (err-disabled). Bring it back with `shutdown` and `no shutdown`, or automatically with `errdisable recovery cause dhcp-rate-limit`. So set the limit at an uplink with many clients behind it higher, or not at all.

**One more check:** starvation can be done with **one** real sender address and invented addresses only **inside** the DHCP message. Port security does not see that. The switch compares both (`ip dhcp snooping verify mac-address`, normally on) and throws away what does not fit.

```text
SW1# show ip dhcp snooping binding
MacAddress          IpAddress        Lease(sec)  Type           VLAN  Interface
------------------  ---------------  ----------  -------------  ----  --------------------
02:00:00:00:00:01   10.1.0.10        85012       dhcp-snooping  10    GigabitEthernet0/1
Total number of bindings: 1
```

MAC, address, rest of the lease in seconds, how learned, VLAN, port.

**After a restart, this table is empty.** The PCs keep their lease and do not ask again, so the switch knows nobody. DAI and IP source guard (they use this table, see below) then throw away honest PCs. So save the table: `ip dhcp snooping database flash:/snoop.db`. The switch reads it again when it starts.

**The classic error:** the `trust` at the uplink is missing. Then nobody gets an address. Another one: the switch adds "option 82" (at which port the client is), and a DHCP server on a Cisco router refuses it: `no ip dhcp snooping information option`. Why does the router refuse it? A packet with option 82 should come from a relay, and then the field "address of the relay" (giaddr) is filled. Here it is still 0.0.0.0, and that looks forged. Two repairs: the line above **on the switch**, or on the router `ip dhcp relay information trust-all`.

**Look at the settings and not only at the book:** `show ip dhcp snooping` (without `binding`) lists the VLANs and which ports are trusted.

**The uplink became a bundle, and DHCP is dead?** `trust` must now stand at `interface Port-channel1`, and not at the single ports. The same goes for `ip arp inspection trust`.

### DAI: dynamic ARP inspection

Every ARP packet from an untrusted port is compared with the book. "10.1.0.80 is at `:07`"? The book says something else: away with it.

```text
ip arp inspection vlan 10
interface GigabitEthernet0/24
 ip arp inspection trust
```

**DAI needs DHCP snooping.** Devices with a **static** address are not in the book. For them, write an ARP access list:

```text
arp access-list STATIC
 permit ip host 10.1.0.80 mac host 0200.0000.0003
ip arp inspection filter STATIC vlan 10
```

`show ip arp inspection` counts forwarded and dropped packets. DAI has a speed limit, too: 15 ARP packets per second on untrusted ports. Above that: err-disabled (`errdisable recovery cause arp-inspection`).

`show ip arp inspection interfaces` shows for each port whether DAI trusts it, and its limit.

**The limit and the cable between two switches:** many PCs send ARP through it, so 15 per second is soon too little. If both switches run DAI, trust this cable. If the other one cannot do DAI, leave it untrusted and raise the limit: `ip arp inspection limit rate 100`.

**IP source guard** (`ip verify source` on the port) does the same for all IP packets: only the address from the book may send.

**`deny-all` in `show ip verify source`** means: no entry in the book for this port, so everything except DHCP is dropped. For a device with a fixed address, write the entry by hand: `ip source binding 0200.0000.0007 vlan 10 10.1.10.7 interface Gi1/0/9`.

### RA guard, storm control and the rest

```text
ipv6 nd raguard policy HOSTS
 device-role host
interface GigabitEthernet0/5
 ipv6 nd raguard attach-policy HOSTS
 storm-control broadcast level 5.00
 storm-control action shutdown
```

`device-role host`: there is a computer here, so no router advertisements. **Storm control:** if broadcasts take more than 5 % of the bandwidth, the switch blocks **all** broadcasts at this port, until there are fewer again. With `action shutdown` it closes the port instead. With two numbers, `storm-control broadcast level 5.00 3.00`: block above 5 %, let them in again below 3 %. Other traffic goes on.

**Each kind has its own line.** `storm-control broadcast level 5` does not limit multicast or unknown unicast. For multicast, add `storm-control multicast level 5`. Be careful with `storm-control unicast level ...`: on many Catalyst switches it counts **all** unicast, also the normal traffic. Then 5 % would block a big file copy. Newer models have `storm-control unknown-unicast level 5` for the unknown part only. And remember: this only makes the storm smaller. The cause is still there.

**Not every storm is a loop.** A broken network card can send without a pause. Malware can flood the network, or somebody does it on purpose. So find the port with the most incoming broadcasts, and look at what hangs there.

**RA guard has a brother.** A false **DHCPv6** server can give your PCs a false DNS server, and RA guard does not stop this. **DHCPv6 guard** does: server messages come in only at the port of the real server. It is the same idea as the trusted port of DHCP snooping.

| Attack | Protection |
| --- | --- |
| ARP spoofing | DAI, encryption |
| MAC flooding | Port security |
| Rogue DHCP, starvation | DHCP snooping, rate limit |
| False IPv6 router | RA guard |
| VLAN hopping | Access mode, nonegotiate, unused native VLAN |
| False switch as root | BPDU guard, root guard ([Loops and bundles](/networking/12-loops-and-bundles/)) |
| Foreign device | 802.1X, closed unused ports |
| Broadcast storm | Storm control, spanning tree |

**Hardening of every switch:** unused ports `shutdown` and in an empty VLAN, no default passwords, SSH instead of Telnet, own management network, current software, `no cdp enable` towards strangers.

### The same on Linux

A Linux bridge can do it too, with nftables on the table `bridge`:

```text
table bridge guard {
  chain prerouting {
    type filter hook prerouting priority 0;
    iifname "port4" arp saddr ip != 10.1.0.66 log prefix "arp guard: " drop
    iifname "port4" arp saddr ether != 02:00:00:00:00:07 drop
    iifname "port4" udp sport 67 drop
  }
}
```

At port4: ARP packets that claim another IP or another MAC address are dropped, and DHCP answers (source port 67) too. After this, in our lab the pc got the real server back within seconds. Virtualization platforms and clouds do exactly this: that is why ARP spoofing does not work between machines in a cloud.

## 802.1X: the ID card at the socket

Port security knows only MAC addresses, and these can be copied in one second (`ip link set eth0 address ...`). **MAC filtering** in wireless networks has the same weakness. 802.1X asks for a real proof: a certificate or a password.

```mermaid
sequenceDiagram
  participant P as Supplicant: the pc
  participant S as Authenticator: the switch or AP
  participant R as Authentication server: RADIUS
  S->>P: Who are you? (EAPOL)
  P->>S: anna
  S->>R: Access-Request: anna
  R->>P: Challenge and proof (EAP, through the switch)
  P->>R: Answer
  R->>S: Access-Accept, VLAN 10
  S->>P: The port is open
```

| Role | Who | Task |
| --- | --- | --- |
| **Supplicant** | Computer, phone | Proves who it is |
| **Authenticator** | Switch, access point | The doorman. Does not decide anything himself, only passes it on. Until then, only **EAPOL** (EAP over LAN) goes through the port: directly in Ethernet frames, because the pc has no IP address yet |
| **Authentication server** | RADIUS server | Decides, and can give a VLAN or an access list |

**Wi-Fi login works, but the wall socket does not?** On Windows, 802.1X for the cable needs the service **Wired AutoConfig** (`dot3svc`). It does not start by itself. Switch it on by group policy. The Wi-Fi uses another service, so it works without it.

**The four messages of RADIUS:** **Access-Request** (may this person come in?), **Access-Accept** (yes), **Access-Reject** (no), and **Access-Challenge** (I need one more answer, for example a code).

**A limit of 802.1X:** the doorman looks only at the login. Afterwards, the port accepts every frame with this MAC address. A small box between PC and wall can use this. **MACsec** closes the gap: it takes keys from the login and then signs and encrypts every single frame. Signs of such a box: the link was down for a moment, or this "PC" suddenly scans the network.

**EAP** (Extensible Authentication Protocol) is an envelope for different proofs: **EAP-TLS** (certificates on both sides, the best), **PEAP** and **EAP-TTLS** (password in a TLS tunnel). With PEAP, the client **must** check the certificate of the server, otherwise the evil twin collects the passwords.

**The certificate of the laptop has expired.** Now it cannot get into the network. But the new certificate is inside the network. So renew some weeks before the end, and have a small VLAN for such devices that reaches only the CA.

**Has somebody copied a certificate?** The log of the RADIUS server shows it: the same name comes with a second MAC address, or at two places at once.

**Guests from another university (eduroam).** The name is `anna@uni-a.example`. The part behind the `@` is the **realm**. The RADIUS server of the visited place does not know Anna. It passes the question on to the server of her home (**RADIUS proxy**). The TLS tunnel of EAP ends only there. So the visited place never sees the password.

**A new user cannot log in at a laptop with 802.1X.** Before the login, the port is closed. So Windows cannot ask the domain controller whether the password is right. Somebody who was there before gets in, because the laptop remembers him. The cure: the **computer** logs in first with its own certificate (machine authentication), and the user afterwards.

**EAP-TLS stops, but PEAP works?** EAP-TLS sends whole certificates. So the RADIUS packets become larger than the MTU and are cut into pieces, and on the way, often in a VPN, pieces are lost. Cures: smaller pieces (`Framed-MTU` 1300 or less at the RADIUS server), let fragments pass, or **RadSec** (RADIUS over TLS on TCP).

Devices that cannot do it (printers) come in by **MAB**: MAC authentication bypass, only by MAC address, in a poor VLAN. How: the switch sends the MAC address to the RADIUS server **as user name and password**. The server has a list of the known printers and answers with the VLAN. Because everybody can copy a MAC address, this VLAN may reach only the print server.

**Why does the printer need a minute and a half?** The switch first tries 802.1X. It asks "who are you?", waits 30 seconds, and repeats it twice: 3 × 30 = **90 seconds**. Only then does it try MAB. Until then, DHCP is blocked, too, and the printer gives up. Cures: wait less (`dot1x timeout tx-period 10`), or try MAB first (`authentication order mab dot1x`, together with `authentication priority dot1x mab`, so that a real login still wins).

**And the access point itself?** If all sockets need a login, it needs one, too: with its own name or certificate, or by MAB into the VLAN for access points.

**How many devices may stand behind one port?** The switch must know this:

| Mode | Who gets in |
| --- | --- |
| **single-host** | One device only |
| **multi-domain** | One telephone and one PC, each must log in. Right for a desk with an IP phone |
| **multi-auth** | Several devices, each must log in |
| **multi-host** | The first one logs in, and **everybody behind it** gets in for free. The weak one |

A detail with IP phones: the PC is pulled out of the phone, but the cable between phone and switch stays up. So how does the switch notice? A good phone tells it, by a CDP message or by a logoff that it sends in the name of the PC. Otherwise, let the session end after some silent minutes, or let it log in again regularly.

```text
aaa new-model
radius server RAD1
 address ipv4 10.9.0.5 auth-port 1812 acct-port 1813
 key LAB-SECRET
aaa authentication dot1x default group radius
dot1x system-auth-control
interface GigabitEthernet0/5
 switchport mode access
 authentication port-control auto
 dot1x pae authenticator
```

Switch on AAA; describe the server with address, two ports and shared secret; ask this server for 802.1X; switch it on globally; and per port: open only after a success (`auto`), and play the role of the authenticator.

`auto` is the important word. The normal value of a port is **`force-authorized`**: open for everybody, without a login! And `force-unauthorized` = always closed.

**Who is logged in at which port?** (typical form, not run by us)

```text
SW1# show authentication sessions
Interface   MAC Address     Method   Domain   Status
Gi1/0/5     0200.0000.0005  dot1x    DATA     Auth
Gi1/0/6     0200.0000.0006  mab      DATA     Auth
Gi1/0/7     0200.0000.0007  dot1x    DATA     Unauth
```

`Method`: `dot1x` = real login, `mab` = only by MAC address. `Domain`: `DATA` for a PC, `VOICE` for a phone. `Status`: `Auth` = may come in, `Unauth` = refused or not finished.

**"RADIUS server is not responding", but ping works.** The server is there, but it throws the question away **without an answer**. Causes: the shared secret is not the same on both sides; the server does not know this switch (or it comes with another source address, then `ip radius source-interface`); other ports (old: 1645, 1646); a firewall; the service is stopped. The log of the server tells you which.

**A login with a tap on the phone** needs time. The RADIUS server answers only after the user has tapped "yes". But many gateways wait only 5 seconds and then ask again. So the user gets three questions, and the login fails. Set the timeout at the gateway to 30 to 60 seconds, with few repeats. The VPN program itself must wait even longer.

**All servers dead?** Those who are already inside stay in until the next check. New ones do not get in. Decide **before**: *fail closed* = nobody gets in, safe, but nobody works. *Fail open* = into a poor emergency VLAN (Cisco: *critical authentication*).

**Three rescue VLANs,** easy to mix up:

| VLAN | When | Typical |
| --- | --- | --- |
| **Guest VLAN** | The device does not answer at all: it does not speak 802.1X | Visitor, only internet |
| **Auth-fail VLAN** (restricted) | It tried, but the login was **refused** | Password run out: only the page for help |
| **Critical VLAN** | **No server** answers | The most necessary things |

**NAC** (network access control) goes further. It looks at the **condition** of the device (**posture assessment**): are the updates installed, is the virus scanner current, is the firewall on, is the disk encrypted, is there forbidden software? If not, it comes into a **quarantine network**, where it reaches only the update server. After the repair (*remediation*), it is checked again and let in.

**Three ways to look at the condition:**

| Way | How | For |
| --- | --- | --- |
| **Permanent agent** | A program that is installed and always checks | The laptops of the company |
| **Dissolvable agent** | A small program that runs once at the login and deletes itself | The own laptop of a visitor or consultant |
| **Agentless** | Judge from outside: MAC address, DHCP, a scan | Printers, cameras |

**How does the NAC throw somebody out who is already in?** Normally, the switch asks and the server answers. For this, the direction must turn: the server sends the switch a **CoA** (change of authorization): "put this port into another VLAN", or "let him log in again". The switch must expect it (`aaa server radius dynamic-author`, with address and shared secret of the server), and a firewall in between must let it through to the **switch**: UDP 3799 in the standard, 1700 at Cisco.

## AAA, RADIUS and TACACS+

**AAA** are three questions:

- **Authentication:** who are you?
- **Authorization:** what may you do?
- **Accounting:** what did you do?

In the log, you can see all of it: `user=j.lee` is the name that was typed in (*identification*). Then comes the proof (authentication), then level 15 (authorization), then start, stop and each command (accounting).

| | **RADIUS** | **TACACS+** |
| --- | --- | --- |
| Transport | **UDP 1812** (accounting 1813) | **TCP 49** |
| Encrypts | Only the password | The **whole** content |
| The three A | Authentication and authorization together | **Separated**: each command can be checked |
| Origin | Open standard | Cisco, today described in an RFC |
| Typical for | **Users**: wireless, VPN, 802.1X | **Administrators** on devices |

Login of the administrators on a Cisco device:

```text
aaa new-model
username rescue privilege 15 algorithm-type scrypt secret VeryLong
tacacs server TAC1
 address ipv4 10.9.0.6
 key LAB-SECRET
aaa authentication login default group tacacs+ local
aaa authorization exec default group tacacs+ local
```

`group tacacs+ local`: first the server, and **if it does not answer**, the local users. If the server says no, it is no. Without `local`, you lock yourself out when the server is dead.

**The right order, so that you don't lock yourself out:** the line `aaa new-model` works **at once**: from this second, the remote login asks for a user. If there is none, you are outside. So: first the local user, then `aaa new-model` and the lists. **Keep the current session open** and test in a second window. Only when that works, save.

## Who are you? Identity in a company

**IAM** (identity and access management) is the whole subject: who has an account, how does he prove who he is, what may he do, and when does it end?

**MFA:** more than one kind of proof: something you **know** (password), you **have** (phone, card), you **are** (finger). More on the page [Network defence](/networking/32-network-defence/).

**Least privilege:** everybody gets only as much as he needs for the work.

**RBAC** (role-based access control): rights are not given to people but to **roles**, and people get roles.

| Role | May |
| --- | --- |
| Sales | Read and write customers |
| Accounting | Read customers, write bills |
| Network admin | Change switches |

Anna moves from sales to accounting: change **one** role, and no old right is left over. And in a check, you read ten roles, not 5000 single rights.

**Other ways to give rights:**

- **ABAC** (attribute based): not only the role decides, but several facts together. "Accounting, **and** a healthy company laptop, **and** in working hours."
- **DAC** (discretionary): the owner of a file decides who may read it.
- **MAC** (here: mandatory access control): fixed classes such as "secret", and nobody can give them away.

**Rights that pile up** have a name: **privilege creep**. Somebody changes the department three times and keeps all keys. Two things help: when a person moves, take the old role away on the **same day**, and let every manager check the lists of rights regularly.

**Do not mix it up with privilege escalation.** Here, an attacker has a normal account and uses a hole or a wrong setting to become **administrator**. The cures are updates and few rights for each program.

**LDAP as a login:** the application takes your name and password and tries to log in at the directory with them (this is called a *bind*). It works: you are in. The disadvantage: the application **sees your password**.

**Kerberos** (Windows domains) is like a fair. At the entrance you show your ID **once** and get a wristband. With the wristband you get a ticket for each ride. The ride never sees your ID.

```mermaid
sequenceDiagram
  participant P as pc of anna
  participant K as KDC (domain controller)
  participant F as File server
  P->>K: 1. I am anna (proof with the password)
  K-->>P: TGT: the wristband, about 10 hours
  P->>K: 2. Here is my TGT. I want to go to the file server
  K-->>P: Service ticket, locked with the key of the file server
  P->>F: 3. Here is my ticket
  F-->>P: Welcome, anna
```

**KDC** = key distribution center. **TGT** = ticket-granting ticket. The file server can open the ticket with its own key, so it knows that the KDC made it. **The password never goes to the file server.** Port 88, and the clocks must agree to 5 minutes.

**By name, not by address.** A ticket is made for the **name** of a service, such as `cifs/fs1.corp.example` (**SPN**, service principal name). If you type `\\10.1.5.20`, there is normally no ticket, and Windows takes the older NTLM. If the company has switched NTLM off, the access fails. So always use the name.

**SAML** does something similar for web pages of **other** companies:

```mermaid
sequenceDiagram
  participant B as Browser of anna
  participant S as Application in the cloud (SP)
  participant I as Login page of your company (IdP)
  B->>S: I want to come in
  S-->>B: Go to the login page of your company
  B->>I: Password and second factor
  I-->>B: Signed letter: "this is anna, sales"
  B->>S: Here is the letter
  S-->>B: Signature is right. Welcome
```

**SP** = service provider, the application. **IdP** = identity provider, who knows the people. The signed letter is called an **assertion**, in XML. The application never sees the password. So if it is broken into, no company passwords are stolen.

If one company trusts the logins of another one in this way, the word is **federation**.

**All cloud applications refuse the login on the same day?** The application checks the signature with the **signing certificate of your IdP** (not the HTTPS certificate of the login page), and it has a stored copy. If you renew this certificate, you must bring the new one into **every** application. Otherwise they say `invalid signature`.

| Word | For what |
| --- | --- |
| **SAML** | Login to company applications on the web (XML) |
| **OAuth 2.0** | **Permission**, not login: "this app may read my calendar", without giving it the password |
| **OIDC** | Login, built on OAuth: "Sign in with ..." |
| **SSO** (single sign-on) | Log in once, use everything. Kerberos, SAML and OIDC make it possible |

**The false app: consent phishing.** A mail leads to the **real** login page. After the login, it asks: "The app *Mail Helper* wants to read your mail. Allow?" Who clicks yes gives the attacker an own token, without losing password or second factor. So changing the password may not help: you must **remove the app** and withdraw its token. Prevention: users may not allow unknown apps, an administrator decides, and somebody looks through the allowed apps regularly.

**Locked in the directory, but still in the application?** After the login, each application runs its own session, and it ends only after its time. So when somebody leaves, end the sessions, too. Better: short sessions, and **SCIM**, a standard with which the directory creates and locks the account in every application by itself.

SSO has two sides. Good: one password, one place to lock somebody out. Bad: **one stolen account opens everything**, and if the IdP is down, nobody can log in. So never without MFA.

## Worked example

**Problem:** "Since 9 o'clock, some people in the office get a certificate warning on all pages. Others have no problem."

1. **Only some, all pages:** so it is something near them, not a website.
2. On an affected pc: `ip route`: gateway 10.1.0.1. `ip neigh`: `10.1.0.1 lladdr 02:00:00:00:00:07`. And `10.1.0.66` has the same MAC. ARP spoofing, or a wrong device.
3. On the switch, search the port: `show mac address-table address 0200.0000.0007`: Gi0/14, the meeting room.
4. **Close the port**, note time and MAC. Do not simply pull the cable and throw the device away: it is evidence. Inform the security team.
5. **Clean up:** the neighbour tables correct themselves within a minute, or `ip neigh flush dev eth0`.
6. **Consequences:** who typed a password in spite of the warning must change it.
7. **Prevent it:** DHCP snooping and DAI, unused sockets off, 802.1X.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. The tool `arpspoof` comes with `sudo apt install dsniff`. Everything stays inside your machine.

1. `sudo ./31-local-attacks/setup.sh`
2. `on pc curl http://10.1.0.80/`, `on pc ip neigh`. Write down the MAC of the server.
3. In a second terminal: `on pc tcpdump -ni eth0 -e arp` (`-e` shows MAC addresses).
4. **The attack:** `sudo ./31-local-attacks/break.sh`. It starts `arpspoof` in both directions and a false web page.
5. Again `curl` and `ip neigh`. What has changed? What do you see in tcpdump?
6. **The defence:** save the table `bridge guard` from above as `guard.nft`, then `on sw1 nft -f guard.nft`. Wait some seconds, then `on pc curl http://10.1.0.80/` again. Look at `sudo dmesg | grep 'arp guard'` (if nothing appears: `sudo sysctl net.netfilter.nf_log_all_netns=1`).
7. **MAC flooding:** `on sw1 bridge fdb show br br0 | wc -l`, then `on attacker timeout 3 macof -i eth0 -n 2000`, count again. (`timeout 3`: stop after 3 seconds. `-i` interface, `-n 2000` number of frames.)
8. **A small table:** `on sw1 ip link set br0 type bridge fdb_max_learned 50` (at most 50 learned addresses for the whole bridge) and `on sw1 bridge fdb flush dev br0 dynamic` (forget all learned ones). Flood again and count: about 70, that is 50 learned and about 20 fixed ones. In a second terminal: `on attacker tcpdump -ni eth0 host 10.1.0.80 and tcp`, and in the first `on pc curl http://10.1.0.80/`. The attacker sees it. **So this limit is no protection**, it only makes the effect visible: the invented addresses take the places of the honest ones. Port security limits **each port**, so only the attacker suffers.
9. `sudo ./31-local-attacks/teardown.sh`

## Exercises

**Recall**

1. Which sign in `ip neigh` shows ARP spoofing?
2. Name the three roles in 802.1X.
3. What do "protect", "restrict" and "shutdown" do?

**Apply**

4. Write the lines for port security: one address, port must stay open, but report.
5. Which ports are trusted for DHCP snooping, on a switch with 20 pcs, one printer, one uplink to the core with the DHCP server?
6. Read: `aaa authentication login default group radius local`. What happens if the server does not answer, and what if the password is wrong?

**Troubleshoot**

7. After switching on DHCP snooping, nobody gets an address. First suspicion?
8. After switching on DAI, only the printer with a fixed address is unreachable. Why?
9. A port is `err-disabled`. Write down the steps.

**Design**

10. Protect a meeting room with four sockets where guests come and go.
11. Why is MAC filtering no real protection? What do you take instead?
12. RADIUS or TACACS+ for (a) wireless of 500 employees, (b) administrators of 200 switches?

<details>
<summary>Solutions</summary>

1. Two IP addresses with the same MAC, or the MAC of the gateway changes.
2. Supplicant, authenticator, authentication server.
3. All drop. Restrict also counts and reports, shutdown also closes the port.
4. `switchport port-security`, `switchport port-security maximum 1`, `switchport port-security violation restrict`.
5. Only the uplink.
6. No answer: the local users count. Wrong password: refused, the local list is not asked.
7. The uplink is not trusted.
8. It is not in the binding table, because it never asked DHCP. ARP access list.
9. Find the cause (`show port-security interface`, `show interfaces status err-disabled`), remove it, `shutdown`, `no shutdown`, watch.
10. 802.1X, without success a guest VLAN with internet only; DHCP snooping, DAI; sockets off if the room is empty.
11. MAC addresses can be seen and copied. 802.1X with certificates.
12. (a) RADIUS, (b) TACACS+.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `break.sh`. Behave as if you did not know what the script does.

**What the users report:** "The server suddenly asks for my password again. The page looks strange." You may use every node, but first only `pc` and `sw1`. Find the guilty **port**, stop the effect on the switch, and bring back the pc.

<details>
<summary>Solution</summary>

1. `on pc ip neigh`: 10.1.0.80 has the MAC `02:00:00:00:00:07`. Before, it was `:03`.
2. `on sw1 bridge fdb show br br0 | grep 02:00:00:00:00:07`: `dev port4`.
3. Close it: `on sw1 ip link set port4 down`.
4. `on pc ip neigh flush dev eth0`, then `on pc curl http://10.1.0.80/`: `hello from server`.
5. The lasting way: the table `bridge guard`, for all ports with users.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does an attacker do in ARP spoofing?
+ He claims that the IP address of another device belongs to his MAC address
- He fills the table of the switch
- He guesses the password of the switch
! And everybody believes it.

? Which protection compares ARP packets with the binding table? Type the abbreviation.
~ dai
! Dynamic ARP inspection. It needs DHCP snooping.

? Which port must be trusted for DHCP snooping?
- All ports with computers
+ The port towards the DHCP server
- None
! Without it, nobody gets an address.

? What is the default reaction of port security to a foreign MAC address?
- protect
- restrict
+ shutdown
! The port becomes err-disabled.

? What helps against MAC flooding?
+ Port security
- RA guard
- A native VLAN
! It limits the number of addresses per port.

? How do you call the switch in 802.1X?
- Supplicant
+ Authenticator
- Authentication server
! It passes the messages on and opens the port.

? Which protocol encrypts the whole content and uses TCP 49?
- RADIUS
+ TACACS+
- LDAP
! Typical for the login of administrators.

? Which UDP port does RADIUS use for authentication? Type the number.
= 1812
! 1813 is accounting.

? A false access point has the same name as yours. What is this called?
+ Evil twin
- Tailgating
- VLAN hopping
! Rogue AP is the general word for a foreign access point.

? What protects against double tagging?
- A longer password
+ A native VLAN that nobody uses
- DHCP snooping
! The trick only works from the native VLAN.
```

## Common mistakes

- **Switching on DAI without DHCP snooping.** All ARP is dropped, everything stands still.
- **Forgetting devices with static addresses.**
- **`sticky` and then a new pc:** the port closes. Delete the old address: `clear port-security sticky interface ...`.
- **The PC moves to another desk, and the new port closes.** Its MAC address is still fixed at the **old** port. One address may not be secured at two ports of the same VLAN. Delete it at the old port.
- **Repairing err-disabled without looking for the cause.** In a minute it is closed again.
- **"We are inside, so no encryption needed."** This page shows why that is wrong.
- **RADIUS server dead and no plan for it.** Two servers, and a decision what happens then.

## In production

- **Order of introduction:** first snooping only watching for some weeks, build the table, then DAI. 802.1X in steps: (1) *monitor mode*: open, only logging; (2) make the list of devices for MAB; (3) a small test group; (4) *low-impact mode*: open, but a list allows only the necessary things before the login; (5) *closed mode*, floor by floor.
- **Clouds and virtualization:** the platform checks source addresses. A virtual switch throws away frames with a MAC address that does not belong to the network card of the machine. Machines with a **virtual** MAC (VRRP, a pair of firewalls) need an exception, only for their own port group. In VMware: "forged transmits" and "promiscuous mode" on "reject".
- **Containers** in the same bridge network of Docker can attack each other in this way. Take away the right `NET_RAW`.
- **Private VLANs / client isolation:** devices in the same network may only talk to the gateway. Standard in hotels.

## Oral questions

1. *Explain ARP spoofing, how you find it and how you prevent it.* Strong answer: unrequested answers, same MAC twice, port on the switch, DAI, TLS. ([ARP spoofing](#arp-spoofing))
2. *How do DHCP snooping and DAI belong together?* Strong answer: trusted ports, binding table, comparison, static devices. ([The protection on the switch](#the-protection-on-the-switch))
3. *What happens when I plug my laptop into a port with 802.1X?* Strong answer: three roles, EAPOL, EAP, RADIUS, VLAN, MAB. ([802.1X](#8021x-the-id-card-at-the-socket))
4. *RADIUS or TACACS+?* Strong answer: transport, encryption, separation, users or admins. ([AAA](#aaa-radius-and-tacacs))
5. *Harden a new access switch. What do you do?* Strong answer: unused ports, access mode, port security, snooping, DAI, BPDU guard, SSH, AAA. ([RA guard, storm control and the rest](#ra-guard-storm-control-and-the-rest))

## Cheat sheet

| Cisco | Meaning |
| --- | --- |
| `switchport port-security` + `maximum`, `violation` | Limit MAC addresses |
| `show port-security interface IF` | State, last sender |
| `ip dhcp snooping`, `... vlan 10`, `... trust` | DHCP snooping |
| `show ip dhcp snooping binding` | The book |
| `ip arp inspection vlan 10`, `... trust` | DAI |
| `ipv6 nd raguard` | False IPv6 routers |
| `storm-control broadcast level 5.00` | Limit broadcasts |
| `show interfaces status err-disabled` | Closed ports and reason |

| Linux | Meaning |
| --- | --- |
| `ip neigh` | Which MAC for which IP |
| `arping -D -I eth0 IP` | Is this address used twice? |
| `bridge fdb show br br0` | MAC table |
| `tcpdump -ni eth0 -e arp` | ARP with MAC addresses |

## Primary sources

- [Cisco: Catalyst security configuration guides](https://www.cisco.com/c/en/us/support/switches/catalyst-9300-series-switches/products-installation-and-configuration-guides-list.html)
- [RFC 826: ARP](https://www.rfc-editor.org/rfc/rfc826), [RFC 2865: RADIUS](https://www.rfc-editor.org/rfc/rfc2865), [RFC 8907: TACACS+](https://www.rfc-editor.org/rfc/rfc8907), [RFC 6105: RA guard](https://www.rfc-editor.org/rfc/rfc6105)
- [IEEE 802.1X](https://1.ieee802.org/security/802-1x/)
- `man arpspoof`, `man arping`, [nftables: bridge filtering](https://wiki.nftables.org/wiki-nftables/index.php/Bridge_filtering)

```next
You know the small lies in the own network, and how a switch unmasks them.
Your friend from table five has one last sentence for Mira: "Do not ask **whether** somebody gets in. Ask what he finds then, how quickly you notice it, and what you do in the first hour." Mira becomes very quiet.
/networking/32-network-defence/ | Network defence
```
