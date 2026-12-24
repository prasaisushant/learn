---
title: QoS and multicast
description: Bandwidth, delay, jitter and loss, marking with DSCP, queues, shaping and policing with tc, Cisco MQC, multicast addresses, IGMP, snooping and PIM.
sidebar:
  label: QoS and multicast
  order: 39
---

*Tested on Ubuntu 26.04.1 LTS with kernel 7.0, iperf3 and SMCRoute. The Cisco parts come from the documentation of Cisco. We did not run them.*

```story
"Hel... ca... y... ear me?" Mira is on the phone with a large customer. At the same time, the backup runs.
You type three lines. The next sentence is crystal clear. The backup still runs, only two minutes longer. The line did not get faster by one single bit.
```

```guess
? An ambulance stands in a traffic jam. What helps it most quickly?
- Build a wider road
+ Let it drive past the queue
- A louder horn
! The road is as narrow as before. Only the **order** changes. This is QoS.
```

## The basics first

### A queue at every router

If more packets come in than can go out, they must wait. Every router has a waiting room. Normally: first come, first served.

```scene
title The voice at the end of the queue
p phone 0,0 "Phone call" "small, urgent"
b db 0,1.4 "Backup" "huge, patient"
r router 50,0.7 "Router" "the queue"
i internet 100,0.7 "Line"
p -- r
b -- r
r -- i
step The backup throws in hundreds of large packets at once. | b>r "400 packets" orange | hi r
step A small piece of voice arrives. It must go to the **end** of the queue. | p>r "one word" | hi r
step 400 packets later, it is its turn. The word comes half a second too late. The phone throws it away: "Hel... ca..." | r>i "...too late" red | hi i
step Now with a rule: **voice may overtake.** The word goes out at once. The backup waits a blink longer. | p>r>i "one word" green | hi i
```

This is **QoS**, quality of service: the router treats packets differently.

### What different programs need

| | Much data? | In a hurry? | Bad if something is lost? |
| --- | --- | --- | --- |
| Phone call | little | **very** | a little |
| Video call | medium | **very** | a little |
| Web page | medium | a bit | no, TCP repeats |
| Backup | **enormous** | not at all | no, TCP repeats |

So give the call the right of way. It needs so little space that nobody else notices it.

### Three steps

```boxes
title How a router knows what is urgent
row
seg 1. Recognise | "this is voice" | blue
seg 2. Mark | a small sticker: urgent | orange
seg 3. Treat | the sticker may overtake | green
```

The sticker is a number in the label of the packet. It is called **DSCP**. For voice, it is usually 46.

```guess
? You set up QoS on a line that is never full. What changes?
- Everything gets faster
+ Nothing
! Without a queue, there is nobody to overtake. QoS is a rule for the traffic jam. It is no cure for a line that is always too small.
```

### Multicast: say it once

50 screens show the same live video. With normal sending, the server sends it 50 times. With **multicast**, it sends it **once**, and the switches make the copies where the ways part:

```scene
title The radio station: one sends, and whoever tuned in hears it
s server 0,0.8 "Video"
w switch 45,0.8 "Switch"
a tv 95,0 "TV 1" "tuned in" green
b laptop 95,0.9 "Laptop" "not tuned in" gray
c tv 95,1.8 "TV 2" "tuned in" green
s -- w
w -- a
w -- b
w -- c
step The TVs say: "I want to hear station 239.1.1.1." | a>w "tune in" ; c>w "tune in" | hi a,c
step The server sends the picture **once**. | s>w "picture" purple | hi s
step The switch copies it, but only for those who have tuned in. | w>a "picture" purple ; w>c "picture" purple | hi a,c
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Network design](/networking/41-network-design/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

Every evening at six, the backup starts. At the same time, the telephone calls in the call centre begin to crackle. The line is not broken, and it is not even too small: calls need very little. But the small voice packets stand **in the same queue** behind thousands of big backup packets.

A bigger line helps for a year. **QoS** (quality of service) helps today: important packets may go first. In our lab, one change reduces the delay from **245 milliseconds to 1.2**, without a single additional megabit.

## Objectives

After this page you can:

- explain bandwidth, delay, jitter and loss, and what an application needs
- classify and mark packets with DSCP
- distinguish queuing, shaping and policing
- set up a voice class with `tc`, and prove the effect
- explain multicast, IGMP, snooping and PIM

## Prerequisites

- [TCP speed](/networking/19-tcp-performance/), especially bufferbloat
- [TCP and UDP](/networking/18-tcp-and-udp/)
- [Routing](/networking/14-routing/)

## Mental model

**QoS** is the lane for ambulances. It does not make the road wider. It only decides who drives first **when there is a jam**. On an empty road, it has no effect at all.

**Multicast** is a radio station. The speaker talks once. Whoever has tuned in hears it. Whoever has not is not disturbed. With unicast, the speaker would have to call every listener.

```mermaid
flowchart LR
  phone["phone<br/>10.1.0.10"] --- sw1["sw1"]
  backup["backup<br/>10.1.0.20"] --- sw1
  sw1 --- r1["r1"]
  r1 ---|"slow line<br/>10 Mbit/s"| r2["r2"]
  r2 --- sw2["sw2"]
  sw2 --- server["server<br/>10.2.0.10"]
  sw2 --- tv1["tv1"]
  sw2 --- tv2["tv2"]
```

## In depth

### The four values

| Value | Means | Voice needs |
| --- | --- | --- |
| **Bandwidth** | How much per second | About 100 kbit/s per call |
| **Delay** (latency) | How long one packet needs, one way | Under **150 ms** |
| **Jitter** | How different the delays are | Under **30 ms** |
| **Loss** | How many are missing | Under **1 %** |

The phone has a remedy against jitter: the **jitter buffer**. It collects packets for a moment and plays them evenly. This hides small differences, but adds delay, and a packet that comes too late is lost.

| Traffic | Bandwidth | Delay, jitter | Loss |
| --- | --- | --- | --- |
| **Voice** | Little, constant | **Very sensitive** | Sensitive |
| **Video conference** | Much, jumping | Very sensitive | Sensitive |
| **Web, SSH** | Little | Noticeable | TCP repeats |
| **Backup, download** | Takes all it can get | Does not matter | TCP repeats |

**A film is not a video conference.** A recorded film goes only one way, and the player keeps some seconds in advance. So delay and jitter hardly matter. It belongs into a normal or low class. **E-mail** is similar: two seconds more hurt nobody.

**Why does a meeting with 20 people not need 20 full pictures?** Most services use a server that passes the streams on (**SFU**). It sends the speaker in high quality and all others small. Without a server, everybody would have to send to everybody (*mesh*). A third form mixes everything into one picture on the server (**MCU**).

### The three steps

1. **Classify:** what is it? (Port, address, application.)
2. **Mark:** write it on the packet, as early as possible, so that the others need not guess again.
3. **Treat:** where there is a jam: which queue, how much, what is dropped? What **one** device does with a packet because of its mark is called **PHB** (per-hop behaviour). Per hop, because each router decides **for itself**. The mark is only a wish. The next company may ignore or overwrite it.

**Port 443 is everything today:** the film, the meeting, the backup. So the router must recognize the **application**. At Cisco, this is **NBAR**: `match protocol ...` in the class. It looks at names in DNS and TLS, and at the behaviour.

**Two schools of QoS.** You may meet these names in an exam:

| | **IntServ** | **DiffServ** |
| --- | --- | --- |
| Idea | Reserve a table: each conversation asks all routers on the way for bandwidth (protocol **RSVP**) | A few classes, like first and second class on a train. Each packet carries its class (DSCP) |
| Promise | Firm, for each conversation | Better treatment, no promise for a single one |
| Work for the routers | Remember every conversation: too much for big networks | Only some classes: works everywhere |

Practically everybody uses **DiffServ**, and so does this page.

### Marking: DSCP

In the IP header, there are 6 bits for the class: **DSCP**, values 0 to 63.

| Name | Value | For |
| --- | --- | --- |
| **EF** (expedited forwarding) | **46** | **Voice** |
| **AF41** | 34 | Video conference |
| AF31, AF21, AF11 | 26, 18, 10 | Important programs, less important |
| CS3 | 24 | Signalling of calls |
| CS6 | 48 | Routing protocols |
| **CS0** / best effort | **0** | Everything else |
| LE, earlier CS1 | 1, 8 | Backup: only if there is space |

**Why is the signalling not in the queue for voice?** SIP messages are few. They may wait some milliseconds, but they must **arrive**. So a small guaranteed share is enough. If you forget them, something strange happens on a full line: running calls sound perfect, but new ones start late or not at all, and phones lose their registration.

**The last class** (CS1 or LE) is often called **scavenger**: it eats only what the others leave. For updates, large copies and file sharing.

**AFxy:** x = class (4 is best), y = how early it is dropped (3 first). Value = 8x + 2y. AF41 = 8·4 + 2·1 = 34.

At layer 2, there are 3 bits in the VLAN tag: **CoS** (802.1p), 0 to 7, voice 5. In wireless: **WMM** with four classes. From best to worst: **voice, video, best effort, background**. The access point chooses the class from the DSCP mark. If this translation is wrong, voice flies as normal data.

**How can radio give priority?** Nobody hands out turns in the air. Each device waits a short fixed time plus a random time, then sends. WMM simply lets the voice class wait **shorter**. So it wins more often. Background data waits longest.

In tcpdump you see the whole old byte `tos`. EF = 46 shifted by two bits = `0xb8`.

**Show only voice packets:** `tcpdump -n -v '(ip[1] & 0xfc) == 0xb8'`. `ip[1]` is the second byte of the IP header, because counting starts at 0. `& 0xfc` ignores the last two bits, which belong to another function (ECN).

**Trust boundary:** any pc can write "I am voice". So the first switch decides whom it believes: the IP phone yes, the pc behind it no. Everything else is set to 0. **The internet does not care about your marks.** QoS works only in your own network and with contracts. Why the phone? The company manages it, and the switch recognizes it by CDP or LLDP. On his own pc, a user can write any mark.

### The queue

```boxes
title Shaping and policing: two ways to say "too much"
row Shaping: wait, please
seg now | | green
seg now | | green
seg later | in the queue | orange
seg later | in the queue | orange
row Policing: too much is thrown away
seg now | | green
seg now | | green
seg gone | dropped | red
seg gone | dropped | red
```

When more comes in than goes out, the packets wait. What then?

| Way | How |
| --- | --- |
| **FIFO** | One queue. Who comes first goes first. The default |
| **Priority queue** | A fast lane that always goes first. **With a limit**, otherwise the others starve |
| **WFQ, CBWFQ** | Several queues, each gets its share |
| **LLQ** (low latency queuing) | CBWFQ **plus** one priority queue with a limit. The standard for voice. During a jam, everything above the limit is **dropped**. Without a jam, it may pass |
| **fq_codel, CAKE** | Every connection gets an own small queue, and long waiting is punished. No configuration. The default on Linux |

**Even the fast lane waits a little.** A packet that is already being sent is not interrupted. A big one of 1500 bytes takes 6 ms at 2 Mbit/s, and only 0.012 ms at 1 Gbit/s. So this matters only on slow lines.

What if the queue is full? **Tail drop:** everything new is thrown away. **WRED:** start to drop a few before it is full, so that TCP slows down in time. Why is that better? When a full queue drops from **everybody** at the same moment, all TCP connections slow down together and then speed up together (**global synchronization**): the line swings between full and half empty. WRED takes a few at random, those with the lower mark first.

**Say it instead of dropping: ECN.** The router sets a mark in the IP header ("jam here", CE). The receiver tells the sender (TCP flag ECE), the sender slows down and confirms (CWR). Nothing is lost. Both ends must agree on it when they connect, and the router must support it.

**Shaping or policing?**

| | **Shaping** | **Policing** |
| --- | --- | --- |
| Too much | **Waits** in a queue | Is **dropped** (or marked down) |
| Effect | Smooth, more delay | Hard edge, TCP jumps |
| Direction | Out | In and out |
| Typical | You, towards the provider | The provider, towards you |

**A policer with three colours:** up to the agreed speed (**CIR**): green, goes through. Up to the peak (**PIR**): yellow, goes through with a lower mark, for example AF32 in place of AF31, and is dropped first in the next jam. Above that: red, dropped.

**You pay for 100 Mbit/s and get 30.** The policer may be too strict with short bursts. Think of a **bucket with tokens**. Each byte costs one token. The bucket fills with the agreed speed (CIR), and holds at most the burst size (Bc). TCP sends in bursts at the full speed of the cable. A small bucket is empty at once, the rest of the burst is dropped, and TCP slows down. On a long line, it needs long to recover.

How long does the bucket last? Bc × 8 / (speed of the cable − CIR). Example: 100,000 bytes, cable 1000 Mbit/s, CIR 100: 800,000 / 900,000,000 = less than **1 millisecond**. The cures: ask for a larger burst (about speed × round trip time), or **shape** on your side, so that no bursts arrive there.

**How does a shaper make 10 Mbit/s on a port with 100?** It cannot send slower, only **in portions**: 0.4 ms at full speed, then 3.6 ms silence. One portion is called **Bc**, one round **Tc**: Tc = Bc / CIR, here 40,000 bits / 10,000,000 = 4 ms. Smaller portions are better for voice, because it waits shorter.

If you have a contract for 50 Mbit/s on a 1 Gbit/s port, **shape yourself to 48**. Otherwise the provider drops, and he does not know which packets are voice. This is the most important practical rule: **the jam must be where you have your queue.**

### Before and after, measured

A line with 10 Mbit/s and one simple queue. The phone pings, first alone, then with a backup beside it:

```console
$ ping -c 10 -i 0.2 10.2.0.10
10 packets transmitted, 10 received, 0% packet loss, time 1814ms
rtt min/avg/max/mdev = 196.573/245.025/282.674/28.332 ms, pipe 2
```

`-c 10` = ten times, `-i 0.2` = every 0.2 seconds. Smallest, average, biggest value and spread. 245 ms: a call is no longer possible. `pipe 2`: at times two pings were on the way together, because the answer takes longer than the pause. (In our lab, the phone marks **its ping as voice**, see below. So the ping shows what a voice packet experiences.)

The queue on r1 shows why:

```console
$ tc -s qdisc show dev wan
qdisc tbf 8006: root refcnt 4 rate 10Mbit burst 15Kb lat 295ms
 Sent 6932033 bytes 4604 pkt (dropped 3, overlimits 3980 requeues 0)
 backlog 351248b 70p requeues 0
```

| Part | Meaning |
| --- | --- |
| `qdisc tbf 8006: root` | Queuing discipline: **token bucket filter**, a simple shaper; its number; it is the first at the interface. `refcnt` is internal |
| `rate 10Mbit burst 15Kb lat 295ms` | Speed, how much at once, longest waiting time |
| `Sent ... dropped 3, overlimits 3980` | Sent, dropped, how often it had to wait |
| **`backlog 351248b`** | **Now waiting: 351 KB** in 70 packets (`70p`; big blocks, because the card cuts them only later, [offload](/networking/19-tcp-performance/)). `requeues`: how often one had to be put back. At 10 Mbit/s, this is 280 ms |

Now with two classes (the script `qos.sh`):

```console
$ ping -c 10 -i 0.2 10.2.0.10
rtt min/avg/max/mdev = 0.760/1.174/1.753/0.259 ms
```

**1.2 ms, while the backup still runs with 9 Mbit/s.**

### How it is done with tc

`tc` = traffic control. A tree: a root, classes below it, a queue in each class.

```text
tc qdisc add dev wan root handle 1: htb default 20
tc class add dev wan parent 1: classid 1:1 htb rate 9500kbit
tc class add dev wan parent 1:1 classid 1:10 htb rate 1mbit ceil 2mbit prio 0
tc class add dev wan parent 1:1 classid 1:20 htb rate 8500kbit ceil 9500kbit prio 1
tc qdisc add dev wan parent 1:10 handle 10: pfifo limit 50
tc qdisc add dev wan parent 1:20 handle 20: fq_codel
tc filter add dev wan parent 1: protocol ip prio 1 u32 match ip dsfield 0xb8 0xfc flowid 1:10
```

| Line | Meaning |
| --- | --- |
| 1 | **HTB** (hierarchical token bucket) at the interface `wan`, number `1:`. Everything without a class goes to 20 |
| 2 | The whole line: 9.5 Mbit/s, a bit **less** than the real 10. So the jam is with us |
| 3 | Class voice: 1 Mbit/s guaranteed (`rate`), at most 2 (`ceil`), first in line (`prio 0`) |
| 4 | Class rest: 8.5 guaranteed, may borrow up to 9.5 |
| 5, 6 | Queues: short and simple for voice, fair for the rest |
| 7 | Filter: DSCP field equals `0xb8` (EF)? To class 10. `0xfc` = look only at the first 6 bits |

The words: `parent` = where it hangs in the tree, `handle` or `classid` = its own number, `protocol ip` = only IPv4, `u32` = the kind of filter that compares bits in the header, `flowid 1:10` = to this class.

And the packets are marked by the phone (or the router) with nftables. The two rules in our lab:

```text
udp dport 5004 ip dscp set ef
icmp type echo-request ip dscp set ef
```

The first one marks the voice. The second one marks the ping of the phone, only so that we can **measure**.

```console
$ tc -s class show dev wan
class htb 1:10 parent 1:1 leaf 10: prio 0 rate 1Mbit ceil 2Mbit burst 1600b cburst 1600b
 Sent 980 bytes 10 pkt (dropped 0, overlimits 0 requeues 0)
 backlog 0b 0p requeues 0
 lended: 10 borrowed: 0 giants: 0
```

Ten packets (our ping) in the voice class, nothing waits. `lended`: sent from its own share, `borrowed`: with borrowed one, `giants`: too big. `leaf 10:` = the queue that hangs in this class. `burst` and `cburst` = how many bytes may go out at once, at the speed of `rate` and of `ceil`.

For a normal line at home, one line is often enough: `tc qdisc replace dev eth0 root cake bandwidth 48mbit`.

### On Cisco devices: MQC

Three building blocks, always in this order:

```text
class-map match-any VOICE
 match dscp ef
policy-map WAN-OUT
 class VOICE
  priority percent 10
 class class-default
  fair-queue
policy-map SHAPE-48M
 class class-default
  shape average 48000000
  service-policy WAN-OUT
interface GigabitEthernet0/0
 service-policy output SHAPE-48M
```

| Line | Meaning |
| --- | --- |
| `class-map match-any VOICE` | A class with this name. `match-any`: **one** of the lines must fit. `match-all`: all of them |
| `match dscp ef` | What belongs to it |
| `policy-map WAN-OUT` | What happens with the classes? |
| `priority percent 10` | LLQ: goes first, at most 10 % during a jam. `priority 5000` = the same as a fixed number in kbit/s |
| `class class-default` | A fixed name: **everything else** |
| `fair-queue` | Each conversation gets its own small queue |
| `shape average 48000000` | Send at 48 Mbit/s (the number is in **bit/s**), the rest waits |
| `service-policy WAN-OUT` | A policy inside another one: first shape everything, and inside this speed, voice goes first |
| `service-policy output SHAPE-48M` | Bind it to the interface, outgoing |

**The order counts.** The classes in a policy map are checked from top to bottom, and **the first one that fits wins**. So the special class (`VOICE`) stands above the general one. What fits nowhere lands in `class-default`.

**What if there are too many calls?** Ten calls fit into the priority class, the eleventh is accepted, too. Then packets of **all eleven** are dropped, and all sound bad. So the phone system must **refuse** the eleventh: *call admission control* (CAC).

`show policy-map interface GigabitEthernet0/0`: per class packets, bytes, drops, queue. Other words: `bandwidth percent 30` (guaranteed), `police 10000000` (hard limit), `random-detect` (WRED), `set dscp ef` (mark). On switches with IP phones: `auto qos voip cisco-phone` on the port, it makes everything at once. Or only `trust device cisco-phone` (Catalyst 9000; on very old switches `mls qos trust device cisco-phone`).

**Percent of what?** `bandwidth percent 30` means 30 % of the whole line. (If the policy sits **inside** a policy with `shape`, it means 30 % of the shaped speed. So with `shape average 50000000` on a port with 1 Gbit/s, it is 15 Mbit/s. We found no sentence of Cisco that says this for `bandwidth percent`, so check the numbers in `show policy-map interface`.) `bandwidth remaining percent 50` means half of what is **left** after the priority class. Example: 100 Mbit/s, 20 % priority. 80 are left, and half of it is **40 Mbit/s**.

**Marking looks like this.** It is done early, where the packets come in:

```text
class-map match-all VOICE-IN
 match access-group name PHONES
policy-map MARK
 class VOICE-IN
  set dscp ef
 class class-default
  set dscp default
interface GigabitEthernet0/5
 service-policy input MARK
```

`match access-group name PHONES`: what the access list PHONES permits. `set dscp ef`: write mark 46. `set dscp default`: write 0 on everything else, so nobody can give himself priority. `input`: we **mark** at the entrance, and we **queue** at the exit. (Typical form, not run by us.)

### Multicast

| | From | To |
| --- | --- | --- |
| **Unicast** | One | One |
| **Broadcast** | One | All in the network |
| **Multicast** | One | All who want it |
| **Anycast** | One | The nearest of several |

A television picture with 8 Mbit/s for 500 rooms: unicast 4 Gbit/s, multicast 8 Mbit/s.

**Addresses:** `224.0.0.0/4` (224 to 239). Nobody "has" such an address, you **join** a group.

| Range | For |
| --- | --- |
| `224.0.0.0/24` | Only this network, never routed: .1 all devices, .2 all routers, .5 and .6 OSPF, .10 EIGRP, .18 VRRP, .102 HSRP version 2, .251 mDNS |
| `232.0.0.0/8` | SSM (source-specific multicast): the receiver also names the **sender**. Nobody else can send into it, and no meeting point is needed |
| `239.0.0.0/8` | Private, for your own use |
| `ff00::/8` | IPv6 |

**Keep a group inside the house:** `ip multicast boundary 10` at an interface, with an access list 10 of two lines: `access-list 10 deny 239.0.0.0 0.255.255.255` and `access-list 10 permit 224.0.0.0 15.255.255.255`. Then neither the wishes for the groups in `239.0.0.0/8` nor their packets cross this border. Without the second line, **all** multicast stops, because every access list ends with an invisible "deny all".

**"My phone does not find the printer in the other VLAN."** Now you see why: printers and screens announce themselves by mDNS to 224.0.0.251, and this range is never routed. Cure: an **mDNS gateway** (reflector) on the router, switch or Wi-Fi controller (on Linux, the program Avahi can do it), plus a firewall rule only for the needed ports. See [DNS: own zones and DNSSEC](/networking/22-dns-advanced/).

**The MAC address** is calculated: `01:00:5e` plus the last 23 bits of the group. The calculation:

1. The first number (239) falls away.
2. The second: **if it is 128 or more, take away 128.** (Only 23 bits fit, so the first bit is lost.)
3. Write the last three as hexadecimal.

239.129.1.1: 129 - 128 = 1, so `01:00:5e:01:01:01`. And 239.1.1.1 gives **the same**. 32 groups always share one MAC address. So don't choose two groups in one network that differ only there.

In the lab, 239.1.1.1 becomes:

```console
02:00:00:00:00:09 > 01:00:5e:01:01:01, ethertype IPv4 (0x0800), length 52: 10.1.0.10.34505 > 239.1.1.1.5000: UDP, length 10
```

**IGMP:** the computer tells its router: "I want 239.1.1.1." (IPv6: MLD.) Which groups has a computer joined?

```console
$ ip maddr show dev eth0
	link  01:00:5e:01:01:01
	inet  239.1.1.1
	inet  224.0.0.1
```

(The first is the MAC address, the second our group, the third the group "all devices", where everybody is.)

| Version | Can do |
| --- | --- |
| IGMPv1 | Only "I want this group". Leaving = silence, until the time is over |
| **IGMPv2** | Plus **"I leave"**. The router then asks: "Does anybody else want it?" Only if nobody answers does it stop the stream |
| **IGMPv3** | Plus "only from **this sender**". Needed for SSM. (IPv6: MLDv2) |

**A faster goodbye: immediate leave.** The switch cuts the port at once at the first "I leave", without asking whether anybody else is watching. This is right only if exactly **one** receiver is at the port. Behind a small switch, the second television loses its picture.

**Where does the question go?** "Who wants something?" goes to 224.0.0.1, to all devices in the network.

**IGMP snooping:** a switch would send multicast out of all ports, like a broadcast. With snooping, it listens to the IGMP messages and sends only where somebody has joined:

```console
$ bridge mdb show
dev br0 port port3 grp 239.1.1.1 temp
```

At bridge `br0`, only `port3` (tv1) gets this group. `temp` = learned, expires. Snooping needs somebody who asks regularly "does anybody still want it?": the **querier**, usually the router. **Without a querier, the entries expire after some minutes, and the picture stops.** A famous fault: "it always works for exactly four minutes."

**Two routers in one network: who does the work?** There are two elections with different rules. The **querier** of IGMP is the one with the **lowest** IP address. The **designated router** of PIM is the one with the highest priority, and if equal, with the **highest** IP address. The DR sends the wishes of the network on, and reports local senders to the meeting point (RP).

**A port without a viewer is in the list, too.** The switch also sends each group to the port where the multicast router or querier is (**mrouter port**, usually the uplink). The router must hear everything. This is no fault.

No multicast router in this VLAN? Then the switch itself can ask. On Cisco: `ip igmp snooping querier`.

**PIM** is the routing for multicast: routers ask each other for groups. Two kinds:

- **Dense mode:** first send everywhere, then whoever does not want it says no (*prune*). Only for small networks.
- **Sparse mode:** nobody gets anything who has not asked. How do sender and receiver find each other? At a meeting point, the **RP** (rendezvous point). First the stream goes over the RP (**shared tree**, written `(*, G)`: any sender, group G). As soon as the last router sees the address of the sender, it asks for the **direct** way (**shortest path tree**, `(S, G)`), and the RP is no longer needed for this stream.

**If the RP dies,** running streams go on, because they already use the direct way. But nobody new finds a sender. Two cures: two RPs with the **same** address (**Anycast RP**), or let the routers choose one of several candidates (**BSR**, or Auto-RP from Cisco).

**PIM is no TCP and no UDP.** It has its own protocol number, **103**. The first router beside the sender packs the stream into **Register** messages and sends them directly to the RP. If a firewall stands between them, it must allow protocol 103 in **both** directions, because the RP answers (it asks for the stream, and later says "stop the Register messages"). Otherwise the RP never learns about the sender.

Routers check with **RPF** (reverse path forwarding): does the packet come from the interface through which I would reach the **sender**? If not: drop, to avoid loops. (At Cisco: `show ip rpf 10.1.0.10` shows the expected interface. `ip mroute 10.1.0.0 255.255.255.0 10.0.12.1` changes only this check, not the normal routing.)

In our lab there is **no PIM**. We write the entry by hand with the program SMCRoute, like a static route:

```console
$ ip mroute
(10.1.0.10,239.1.1.1)            Iif: lan        Oifs: wan  State: resolved
```

(Sender, group), in through `lan`, out through `wan`. One in, many out is possible.

On Cisco: `ip multicast-routing`, on the interfaces `ip pim sparse-mode`, `ip pim rp-address 10.0.0.1`. Look: `show ip igmp groups`, `show ip mroute`, on switches `show ip igmp snooping groups`.

**Read `show ip igmp groups`** (typical form, not run by us):

```text
R1# show ip igmp groups
Group Address    Interface    Uptime    Expires   Last Reporter
239.1.1.5        Gi0/1        00:12:41  00:02:17  10.1.20.7
```

`Uptime`: since when somebody wants it. `Expires`: forgotten after this time, if nobody asks again. `Last Reporter`: who asked **last**. So the table proves only that at least one viewer is there. It does not list all of them, and it does not say whether the picture arrives.

**Read `show ip mroute`:** a line with `(*, 239.1.1.5)` is the shared way over the RP, "from anybody". A line with `(10.3.0.9, 239.1.1.5)` is the direct way from this sender. Flags: `S` = sparse mode, `T` = the direct way is really used. `Incoming interface` is where the stream comes in, `RPF nbr` the neighbour toward the sender, and the `Outgoing interface list` says where it goes. An empty list means: nobody behind this router wants it.

**TTL:** most programs send multicast with TTL **1**: it does not leave the own network. The internet does not route multicast. Video on the internet is unicast with CDNs.

**PTP** (precise time) and stock exchange data are typical users of multicast.

## Worked example

**Problem:** "Calls crackle, but only between 18 and 20 o'clock, and only outgoing: the others hear us badly."

1. **Only outgoing:** the queue is at our router, in the direction out. (Incoming would be the queue of the provider.)
2. Graph of the interface: out 50 of 50 Mbit/s from 18 o'clock. The backup.
3. `show policy-map interface`: class VOICE has **0 packets**. So the voice packets are not recognized.
4. Capture on the voice VLAN: `tos 0x0`. The phones do not mark, or the switch deletes the mark. Port configuration: the trust for phones was forgotten when the switch was changed.
5. After the correction: `tos 0xb8`, the class counts, the calls are clean.
6. Additional: mark the backup as class LE, so that it takes only what remains.

**A fault with a rhythm** has a cause with the same rhythm. The voice breaks every 60 seconds? Look for something that happens every 60 seconds: a laptop that searches for other access points, a monitoring program, a script that loads the processor, a route that goes up and down. Look at the **longest** gap and not at the average loss.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. Needed: `sudo apt install iperf3 smcroute socat`.

1. `sudo ./39-qos-and-multicast/setup.sh`
2. `on phone ping -c 5 -i 0.2 10.2.0.10`: about a millisecond.
3. **Jam:** in a second terminal, `on backup iperf3 -c 10.2.0.10 -t 60`. Ping again. And `on r1 tc -s qdisc show dev wan`: the backlog.
4. **QoS:** `sudo ./39-qos-and-multicast/qos.sh`, while iperf3 runs. Ping again. `on r1 tc -s class show dev wan`.
5. See the mark: `on r1 tcpdump -ni wan -v -c 2 icmp`: `tos 0xb8`.
6. **Multicast:** `sudo ./39-qos-and-multicast/multicast.sh`, then `tail -3 /run/netlab/tv1.txt`.
7. `on r1 ip mroute`, `on sw2 bridge mdb show`, `on tv1 ip maddr show dev eth0`.
8. `on tv2 tcpdump -ni eth0 udp port 5000`: tv2 has not joined and gets nothing (at most a packet at the start). Then the same on tv1.
9. `sudo ./39-qos-and-multicast/teardown.sh`

## Exercises

**Recall**

1. Which three limits (delay, jitter, loss) should voice keep?
2. What is the difference between shaping and policing?
3. What does IGMP snooping do?

**Apply**

4. Calculate the DSCP value of AF31.
5. 20 calls at 100 kbit/s over a line of 20 Mbit/s: which share does the priority class need?
6. Which MAC address belongs to 239.10.20.30?

**Troubleshoot**

7. QoS is configured, but has no effect. The queue in the router is always empty, and the calls still crackle. Why?
8. Television stops in all rooms after about four minutes and comes back after switching the channel. Why?
9. Multicast works in the same VLAN, but not in the next one. Name two causes.

**Design**

10. Three classes for an office: which, and which share?
11. 300 hotel rooms with 40 channels. Unicast or multicast? What must the switches be able to do?
12. When does QoS not help, and only a bigger line does?

<details>
<summary>Solutions</summary>

1. 150 ms, 30 ms, 1 %.
2. Shaping lets the excess wait, policing drops it.
3. The switch sends a group only to ports with members.
4. 8·3 + 2·1 = 26.
5. 2 Mbit/s = 10 %, plus a little reserve, about 12 %.
6. `01:00:5e:0a:14:1e`.
7. The jam is not in your router but behind it (modem, provider). Shape to a bit less than the line.
8. There is no querier. The entries of the snooping expire.
9. TTL 1, or no multicast routing (PIM) on the router.
10. For example: voice EF 10 % priority; video and important programs 40 %; the rest 50 % with fq_codel, backup lowest.
11. Multicast. IGMP snooping, a querier, PIM on the routers.
12. If important traffic alone already needs more than the line. QoS only distributes.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./39-qos-and-multicast/break.sh`.

**What the users report:** "You have installed QoS, but now the calls are **worse** than before." `on phone ping -c 10 -i 0.2 10.2.0.10` shows more than two **seconds**.

<details>
<summary>Solution</summary>

1. `on r1 tc -s class show dev wan`: class 1:10 (voice) has a big backlog of hundreds of KB, class 1:20 is empty. So the backup is in the **voice** lane.
2. `on r1 tcpdump -ni wan -v -c 4`: the packets of 10.1.0.20 also have `tos 0xb8`. Somebody marks the backup as EF.
3. `on backup nft list ruleset`: `ip dscp set ef` for everything. Remove it: `on backup nft flush ruleset`.
4. The delay falls, as soon as the queue is empty. The marks are gone: `on phone ping` shows about 1 ms.

And the lasting repair: a **trust boundary**. r1 (or the switch) must not believe the computer `backup`:

```bash
on r1 nft 'table ip trust { chain pre { type filter hook prerouting priority mangle; iifname "lan" ip saddr != 10.1.0.10 ip dscp set cs0; }; }'
```

A new table with one chain, for all packets on their way in. What comes from the LAN and is **not** from the phone (10.1.0.10) gets the mark 0 (`cs0`). Try it: put the fault back with `break.sh`, load this rule, and the calls stay good. If everybody is important, nobody is.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? When does QoS have an effect?
- Always
+ Only when there is a jam
- Only with UDP
! On a free line, nobody has to wait.

? Which DSCP name belongs to voice? Type it.
~ ef
~ 46
! Expedited forwarding, value 46.

? The provider drops everything over 50 Mbit/s. What is this?
- Shaping
+ Policing
- Marking
! Shape to a bit less yourself, then you decide what waits.

? What does jitter mean?
- The number of lost packets
+ The difference between the delays
- The bandwidth
! Voice needs regular arrival.

? Which queue has a priority lane with a limit?
- FIFO
+ LLQ
- Tail drop
! Low latency queuing, the standard for voice.

? Which range contains multicast addresses?
- 169.254.0.0/16
+ 224.0.0.0/4
- 192.0.2.0/24
! 224 to 239 in the first number.

? With which protocol does a computer join a multicast group? Type the abbreviation.
~ igmp
! For IPv6: MLD.

? The picture always stops after some minutes. What is missing?
+ An IGMP querier
- A second DNS server
- A bigger line
! Otherwise the entries of snooping expire.

? Every pc in the office marks its packets as EF. What did you forget?
- Multicast
+ The trust boundary
- NAT
! The first switch must decide whom it believes.

? One sender, the nearest of several receivers answers. What is this?
- Multicast
- Broadcast
+ Anycast
! The same address in several places.
```

## Common mistakes

- **QoS on the wrong side.** You can only control what **you** send. Incoming, only the provider can.
- **Priority without a limit.** One faulty device stops everything else.
- **Ten classes.** Three or four are enough, and somebody can still understand them.
- **Not checking the counters.** A class with 0 packets is a wrong filter.
- **Multicast in wireless:** it is sent slowly, for the weakest device. Convert it to unicast in the access point. In wireless, multicast is not confirmed and never sent again, so a lost packet stays lost. Two more measures: switch off the lowest speeds, and IGMP snooping in the access point.

**In big Wi-Fi networks, IPv6 itself makes multicast:** the questions of Neighbor Discovery and the router advertisements. Cures: let the access point or controller answer for the clients (**ND proxy**), send the advertisements less often or as unicast, smaller VLANs, and client isolation.

## In production

- **Data centre:** storage networks (RoCE) want **no** loss: priority flow control and ECN.
- **Kubernetes:** `kubernetes.io/egress-bandwidth` at the pod is a shaper with `tc`.
- **SD-WAN** measures delay, jitter and loss of each line and chooses the best for voice.
- **Containers and clouds** usually have no multicast. Programs that need it (old clusters) must use unicast.

## Oral questions

1. *Why do calls crackle although the line is not broken?* Strong answer: queue, big packets, jitter, evidence with ping and backlog. ([Before and after](#before-and-after-measured))
2. *Shaping and policing: difference and use?* Strong answer: wait or drop, direction, who does it, a bit less than the contract. ([The queue](#the-queue))
3. *What is the way of a voice packet through QoS?* Strong answer: mark at the edge, trust, class, LLQ. ([The three steps](#the-three-steps))
4. *How does multicast get to exactly those who want it?* Strong answer: group, IGMP, snooping, querier, PIM, RPF. ([Multicast](#multicast))
5. *Is a bigger line better than QoS?* Strong answer: depends on time and kind of the jam, both, costs. ([Mental model](#mental-model))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `tc -s qdisc show dev IF` | Queue, dropped, backlog |
| `tc -s class show dev IF` | Per class |
| `tc qdisc replace dev IF root cake bandwidth 48mbit` | Simple good shaper |
| `ping -i 0.2` under load | Measure delay |
| `iperf3 -u -b 1M -c HOST` | UDP with jitter and loss |
| `ip maddr`, `ip mroute`, `bridge mdb show` | Multicast: joined, routed, switched |

| Number | |
| --- | --- |
| EF 46 = `0xb8` | Voice |
| AFxy = 8x + 2y | Classes |
| 150 ms, 30 ms, 1 % | Voice limits |
| `01:00:5e` | Multicast MAC |

## Primary sources

- [RFC 2474: DSCP](https://www.rfc-editor.org/rfc/rfc2474), [RFC 4594: classes in practice](https://www.rfc-editor.org/rfc/rfc4594), [RFC 8290: fq_codel](https://www.rfc-editor.org/rfc/rfc8290)
- `man tc`, `man tc-htb`, `man tc-cake`
- [RFC 3376: IGMPv3](https://www.rfc-editor.org/rfc/rfc3376), [RFC 7761: PIM sparse mode](https://www.rfc-editor.org/rfc/rfc7761)
- [Cisco: QoS configuration guide](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/qos_mqc/configuration/xe-16/qos-mqc-xe-16-book.html)

```next
You can rescue a phone call without buying a faster line.
The Blue Cup will move into its own building, with four floors. The architect asks: "Where do you need cables, how many, and where does the technical room go?" You have two weeks. A mistake now would be in the concrete.
/networking/41-network-design/ | Network design
```
