---
title: QoS and multicast
description: Bandwidth, delay, jitter and loss, marking with DSCP, queues, shaping and policing with tc, Cisco MQC, multicast addresses, IGMP, snooping and PIM.
sidebar:
  label: QoS and multicast
  order: 39
---

*Tested on Ubuntu 26.04.1 LTS with kernel 7.0, iperf3 and SMCRoute. The Cisco parts come from the documentation of Cisco. We did not run them.*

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

| Traffic | Bandwidth | Delay, jitter | Loss |
| --- | --- | --- | --- |
| **Voice** | Little, constant | **Very sensitive** | Sensitive |
| **Video conference** | Much, jumping | Very sensitive | Sensitive |
| **Web, SSH** | Little | Noticeable | TCP repeats |
| **Backup, download** | Takes all it can get | Does not matter | TCP repeats |

### The three steps

1. **Classify:** what is it? (Port, address, application.)
2. **Mark:** write it on the packet, as early as possible, so that the others need not guess again.
3. **Treat:** where there is a jam: which queue, how much, what is dropped?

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

**AFxy:** x = class (4 is best), y = how early it is dropped (3 first). Value = 8x + 2y. AF41 = 8·4 + 2·1 = 34.

At layer 2, there are 3 bits in the VLAN tag: **CoS** (802.1p), 0 to 7, voice 5. In wireless: **WMM** with four classes.

In tcpdump you see the whole old byte `tos`. EF = 46 shifted by two bits = `0xb8`.

**Trust boundary:** any pc can write "I am voice". So the first switch decides whom it believes: the IP phone yes, the pc behind it no. Everything else is set to 0. **The internet does not care about your marks.** QoS works only in your own network and with contracts.

### The queue

When more comes in than goes out, the packets wait. What then?

| Way | How |
| --- | --- |
| **FIFO** | One queue. Who comes first goes first. The default |
| **Priority queue** | A fast lane that always goes first. **With a limit**, otherwise the others starve |
| **WFQ, CBWFQ** | Several queues, each gets its share |
| **LLQ** (low latency queuing) | CBWFQ **plus** one priority queue with a limit. The standard for voice |
| **fq_codel, CAKE** | Every connection gets an own small queue, and long waiting is punished. No configuration. The default on Linux |

What if the queue is full? **Tail drop:** everything new is thrown away. **WRED:** start to drop a few before it is full, so that TCP slows down in time.

**Shaping or policing?**

| | **Shaping** | **Policing** |
| --- | --- | --- |
| Too much | **Waits** in a queue | Is **dropped** (or marked down) |
| Effect | Smooth, more delay | Hard edge, TCP jumps |
| Direction | Out | In and out |
| Typical | You, towards the provider | The provider, towards you |

If you have a contract for 50 Mbit/s on a 1 Gbit/s port, **shape yourself to 48**. Otherwise the provider drops, and he does not know which packets are voice. This is the most important practical rule: **the jam must be where you have your queue.**

### Before and after, measured

A line with 10 Mbit/s and one simple queue. The phone pings, first alone, then with a backup beside it:

```console
$ ping -c 10 -i 0.2 10.2.0.10
10 packets transmitted, 10 received, 0% packet loss, time 1814ms
rtt min/avg/max/mdev = 196.573/245.025/282.674/28.332 ms, pipe 2
```

`-c 10` = ten times, `-i 0.2` = every 0.2 seconds. Smallest, average, biggest value and spread. 245 ms: a call is no longer possible.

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
| **`backlog 351248b`** | **Now waiting: 351 KB.** At 10 Mbit/s, this is 280 ms |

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

And the packets are marked by the phone (or the router) with nftables: `udp dport 5004 ip dscp set ef`.

```console
$ tc -s class show dev wan
class htb 1:10 parent 1:1 leaf 10: prio 0 rate 1Mbit ceil 2Mbit burst 1600b cburst 1600b
 Sent 980 bytes 10 pkt (dropped 0, overlimits 0 requeues 0)
 backlog 0b 0p requeues 0
 lended: 10 borrowed: 0 giants: 0
```

Ten packets (our ping) in the voice class, nothing waits. `lended`: sent from its own share, `borrowed`: with borrowed one, `giants`: too big.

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

1. **class-map:** what belongs to it? 2. **policy-map:** what happens? `priority` = LLQ with a limit of 10 %. 3. **service-policy:** where? Here, a shaper contains the other policy.

`show policy-map interface GigabitEthernet0/0`: per class packets, bytes, drops, queue. Other words: `bandwidth percent 30` (guaranteed), `police 10000000` (hard limit), `random-detect` (WRED), `set dscp ef` (mark). On switches with IP phones: `mls qos trust device cisco-phone` or `auto qos`.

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
| `224.0.0.0/24` | Only this network, never routed: .1 all devices, .2 all routers, .5 and .6 OSPF, .18 VRRP, .251 mDNS |
| `232.0.0.0/8` | SSM: with a fixed sender |
| `239.0.0.0/8` | Private, for your own use |
| `ff00::/8` | IPv6 |

**The MAC address** is calculated: `01:00:5e` plus the last 23 bits of the group. In the lab, 239.1.1.1 becomes:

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

**IGMP snooping:** a switch would send multicast out of all ports, like a broadcast. With snooping, it listens to the IGMP messages and sends only where somebody has joined:

```console
$ bridge mdb show
dev br0 port port3 grp 239.1.1.1 temp
```

At bridge `br0`, only `port3` (tv1) gets this group. `temp` = learned, expires. Snooping needs somebody who asks regularly "does anybody still want it?": the **querier**, usually the router. **Without a querier, the entries expire after some minutes, and the picture stops.** A famous fault: "it always works for exactly four minutes."

**PIM** is the routing for multicast: routers ask each other for groups. **Sparse mode** uses a meeting point (**RP**, rendezvous point), where sender and receiver find each other. Routers check with **RPF** (reverse path forwarding): does the packet come from the interface through which I would reach the **sender**? If not: drop, to avoid loops.

```console
$ ip mroute
(10.1.0.10,239.1.1.1)            Iif: lan        Oifs: wan  State: resolved
```

(Sender, group), in through `lan`, out through `wan`. One in, many out is possible.

On Cisco: `ip multicast-routing`, on the interfaces `ip pim sparse-mode`, `ip pim rp-address 10.0.0.1`. Look: `show ip igmp groups`, `show ip mroute`, on switches `show ip igmp snooping groups`.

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

And the lasting repair: a trust boundary. r1 (or the switch) must not believe the computer `backup`, for example with a rule on r1 that sets everything that does not come from the phone to 0. If everybody is important, nobody is.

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
- **Multicast in wireless:** it is sent slowly, for the weakest device. Convert it to unicast in the access point.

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
