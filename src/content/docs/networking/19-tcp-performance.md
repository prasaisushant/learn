---
title: How fast is TCP?
description: Bandwidth, delay, windows, congestion control, bufferbloat, MTU and MSS problems, and how to measure instead of guessing.
sidebar:
  label: TCP speed
  order: 22
---

*Tested on Ubuntu 26.04.1 LTS with iperf3 3.20, iproute2 6.19 and kernel 7.0.*

```story
Mira's backup runs to a data centre on another continent. She paid for a line ten times as fast. The backup needs exactly as long as before.
The provider measures: "The line is perfect." And he is right.
```

```guess
? You have a very fast line to a server far away. The sender may send one bucket of data and must then wait for "got it". What limits the speed?
- The width of the line
+ The size of the bucket and the length of the way
- The processor
! While the bucket and the answer travel, the line is empty. A wider line only makes the empty time wider.
```

## The basics first

### Waiting is the enemy

You remember: TCP waits for "I got it". Now think of a kitchen and a restaurant, with one waiter between them.

```scene
title A waiter with one plate, and a waiter with a tray
k cafe 5,0.5 "Kitchen"
g person 95,0.5 "Guests"
k -- g
step The waiter carries **one** plate. | k>g "1 plate" orange | hi k
step Then he walks back with empty hands. Most of the time, no plate is moving. | g>k "back" gray | hi g
step Give him a tray with ten plates. The way is as long as before, but ten times as much food arrives. | k>g "10 plates" green | hi g
```

- The length of the way is the **latency**. You cannot change it: even light needs time.
- The size of the tray is the **window**: how much TCP may send before it must wait for "got it".

So for a **near** server, the window hardly matters. For one that is **far** away, it decides everything.

### How large must the tray be?

It must be so large that the line is never empty. That is: as much as fits **into the line** during one trip there and back.

> **window = speed of the line × time there and back**

An example with easy numbers. A line carries 100 megabits per second, so 12.5 megabytes per second. There and back takes 0.1 seconds. So 12.5 × 0.1 = **1.25 megabytes** must be on the way at any time.

If the window is only 0.125 megabytes, a tenth of this, you get only a tenth of the speed. No matter what you pay for the line.

```bars
title A line of 100 Mbit/s, a small window of 125 kB. The distance eats the speed
Next room (1 ms) | 100 | 100 Mbit/s | green
Same country (20 ms) | 50 | 50 Mbit/s | blue
Other continent (100 ms) | 10 | 10 Mbit/s | orange
```

### TCP feels its way

How does a computer know how fast it may send? Nobody tells it. It **tries**:

```boxes
title Like driving in fog: faster and faster, until something happens
row
seg 1 | start slowly | green | 1
seg 2 | goes well | green | 2
seg 4 | goes well | green | 3
seg 8 | goes well | green | 4
seg lost! | brake | red | 1.5
seg 4 | carefully again | orange | 2.5
```

A lost packet is a sign for TCP: "There is a traffic jam. Slow down." This is polite and saves the internet from collapsing. But it also means: **on a line that loses packets for another reason, TCP is slow without need.** A bad cable with 1% loss can make a fast line crawl.

```guess
? A colleague says: "Only 1 of 100 packets gets lost. That is nearly nothing!" What do you say?
- He is right
+ For TCP over a long way, this is a disaster
! TCP brakes at each loss. With 1% loss and a long way, only a small part of the line can be used. You will measure it in the lab.
```

### When everything is slow: ask in this order

1. Is it far away? (Look at the time with `ping`.)
2. Does something get lost?
3. Is the window large enough?
4. Or is the **server** slow, and not the network at all?

:::tip[First visit?]
You know the basics of this subject now. You may go on to [DNS, own zones and DNSSEC](/networking/22-dns-advanced/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

Your company buys a line with 1 Gbit/s to the data centre in Singapore. The provider measures it: perfect. Your copy runs with 3 Mbit/s. Who is wrong? Nobody. The line is a very wide road, but your program sends one truck, waits until the driver calls "I have arrived", and then sends the next one.

"The network is slow" is the most common complaint, and most people answer it with guesses. After this page, you measure for two minutes and know the reason: line, distance, losses, window, or the program.

## Objectives

After this page you can:

- keep bandwidth, throughput, latency, jitter and loss apart
- calculate the bandwidth-delay product and the maximum speed of a window
- explain slow start and congestion control, and compare cubic with BBR
- measure with `iperf3`, `ping`, `ss` and `curl`, and read the results
- find MTU black holes and repair them with MSS clamping
- explain bufferbloat

## Prerequisites

- [TCP and UDP](/networking/18-tcp-and-udp/)
- [Routing](/networking/14-routing/)

## Mental model

Think of a **water pipe** between two cities.

- **Bandwidth** is how thick the pipe is: how much water comes out per second.
- **Latency** is how long the pipe is: how long the first drop needs.
- To keep a long and thick pipe full, you need **a lot of water in it at the same time**. This amount is the **bandwidth-delay product** (BDP).

TCP only pours in as much as is allowed without a confirmation: the **window**. If the window is a small bucket, and the pipe is long, then the pipe is almost empty most of the time. A thicker pipe does not help at all.

```mermaid
flowchart LR
  subgraph small["Small window: send, then wait"]
    s1["256 KB"] -.->|"82 ms of silence"| s2["256 KB"]
  end
  subgraph big["Window = BDP: the line is always full"]
    b1["1 MB on the way"] ==> b2["first ACK arrives exactly now"]
  end
```

## In depth

### Words that people mix up

| Word | Meaning | Unit |
| --- | --- | --- |
| **Bandwidth** | What the line can do at most | Mbit/s |
| **Throughput** | What really goes through | Mbit/s |
| **Goodput** | Only the useful data, without headers and repeats | Mbit/s |
| **Latency** | Time for one way. **RTT** (round trip time): there and back | ms |
| **Jitter** | How much the latency varies | ms |
| **Loss** | Share of packets that never arrive | % |

**The slowest line decides.** The way from you to the server has five lines: 1000, 10000, 100, 10000 and 1000 Mbit/s. You never get more than **100**. A faster line at another place does not help. The narrow place is called the **bottleneck**.

**Bits and bytes:** lines are sold in **bits** per second (Mbit/s, small b). Files and `curl` count **bytes** (MB/s, big B). Divide by 8: 100 Mbit/s = 12.5 MB/s. Many "slow" lines are only this mistake.

From 100 Mbit/s, about 94 to 95 Mbit/s arrive for your data. The rest is the Ethernet frame, IP and TCP headers.

Where does latency come from?

- **Distance.** Light in glass: about 200 000 km per second. 1000 km = 5 ms one way, 10 ms RTT. **You cannot buy this away.** Frankfurt to Singapore is at least 100 ms RTT, in practice 160 ms and more.
- **Queues** in routers, if a line is full.
- **Technology:** Wi-Fi 1 to 10 ms, 4G 30 to 60 ms, satellite far out in space about 600 ms.
- **The server** that calculates the answer. This is not the network, but users feel it the same way.

Exams divide the delay into **four parts**:

| Part | What | Less with |
| --- | --- | --- |
| **Processing** | The device reads the header and decides | Better device |
| **Queuing** | Waiting in line | Less load, QoS |
| **Serialization** | Putting the bits on the line: size ÷ speed. 1500 bytes at 10 Mbit/s: 1.2 ms, at 1 Gbit/s: 0.012 ms | A **faster** line |
| **Propagation** | The way itself: 1000 km of fibre = 5 ms | Only a **shorter** way |

### The most important calculation

How much must be on the way so that the line is full?

```text
BDP = bandwidth × RTT
    = 100 Mbit/s × 0.082 s = 8.2 Mbit = about 1 MB
```

And turned around: how fast can a connection be with a given window?

```text
maximum speed = window / RTT
    = 256 KB / 0.082 s = 3.2 MB/s = 25 Mbit/s
```

The bandwidth does not appear in the second line. With this window and this distance, you get at most 25 Mbit/s, on a line with 100 Mbit/s or with 100 Gbit/s.

In the lab, a line with 100 Mbit/s and 82 ms:

```console
$ sudo ip netns exec client iperf3 -c 10.2.0.10 -t 8
[ ID] Interval           Transfer     Bitrate         Retr  Cwnd
[  5]   0.00-1.00   sec  8.00 MBytes  67.0 Mbits/sec    0   1.51 MBytes
[  5]   1.00-2.00   sec  11.8 MBytes  98.4 Mbits/sec    0   2.08 MBytes
[  5]   2.00-3.00   sec  11.4 MBytes  95.4 Mbits/sec    0   2.65 MBytes
...
[  5]   0.00-8.03   sec  88.8 MBytes  92.7 Mbits/sec    0            sender
[  5]   0.00-8.32   sec  88.8 MBytes  89.5 Mbits/sec                  receiver
```

`iperf3 -s` runs on the server, `-c ADDRESS` is the client, `-t 8` for 8 seconds. The client sends.

| Column | Meaning |
| --- | --- |
| ID | Number of the stream |
| Interval | From second, to second |
| Transfer | Data in this time |
| **Bitrate** | Speed |
| **Retr** | Repeated packets. More than a few: losses on the way |
| **Cwnd** | How much may be on the way (congestion window) |
| sender, receiver | The last two lines: what was sent, and what arrived. Believe the **receiver** |

Useful options: `-R` the other direction (the server sends), `-P 4` four streams at once, `-u -b 20M` UDP with 20 Mbit/s (shows jitter and loss), `-t` time.

**What does iperf3 leave out?** It sends from memory to memory. No disk, no file server, no program takes part. So it cuts the problem in two: iperf3 is fast, but the copy is slow: look at disk, server and program. iperf3 is slow, too: it is the network.

Now we make the receive window of the server small, at most 256 KB:

```console
$ sudo ip netns exec server sysctl -w net.ipv4.tcp_rmem="4096 131072 262144"
$ sudo ip netns exec client iperf3 -c 10.2.0.10 -t 6
[  5]   0.00-1.00   sec  3.38 MBytes  28.2 Mbits/sec    0    385 KBytes
[  5]   1.00-2.00   sec  1.75 MBytes  14.7 Mbits/sec    0    385 KBytes
...
[  5]   0.00-6.10   sec  12.6 MBytes  17.4 Mbits/sec                  receiver
```

**From 90 to 17 Mbit/s**, without any fault on the line, without a single repeat. Four streams at the same time (`-P 4`) reached 77 Mbit/s together: four buckets instead of one. That is why download programs open several connections.

### The buffers of Linux

```text
net.ipv4.tcp_rmem = 4096 131072 33554432      receive: smallest, start, largest (bytes)
net.ipv4.tcp_wmem = 4096 16384 4194304        send: the same
net.core.rmem_max = 4194304                   the most that a program may ask for itself
net.core.wmem_max = 4194304
```

Linux makes the buffers bigger by itself, up to the third value (**autotuning**). A part of the buffer is used for management, so the window is smaller than the buffer.

When should you touch it? Only for long, fast lines. Calculate the BDP. For 1 Gbit/s and 160 ms, it is 20 MB. Our receive maximum (32 MB) is enough, the send maximum (4 MB) is not. On the **sender**:

```bash
sudo sysctl -w net.ipv4.tcp_wmem="4096 16384 41943040"
```

This lasts until the next restart. To keep it, write the line into a file in `/etc/sysctl.d/`.

**Do not copy lists of "50 kernel settings for speed" from the internet.** Many are from 2008 and make it worse. If a program sets its own buffer size, autotuning is off for this connection, so an old program can be slow on a perfect system. Buffers far above the BDP also cost memory for each connection, and more data waits in queues on the way.

The window field has only 16 bits: 64 KB at most. The option **window scaling** multiplies it. It is negotiated only in the handshake. If an old firewall removes this option, the connection never gets faster than 64 KB per round trip. At 82 ms, that is 6 Mbit/s.

### Slow start and congestion control

Two windows limit the sender, and the smaller one wins:

- **rwnd** (receive window): what the **receiver** has space for.
- **cwnd** (congestion window): what the sender believes that the **network** can carry.

Nobody tells the sender how fast the network is. It must find out:

1. **Slow start:** begin with 10 packets. For each ACK, one more. So it **doubles** every round trip: 10, 20, 40, 80... "Slow" is the start, not the growth.
2. When packets get lost, or the queue grows, it goes down and continues more carefully (**congestion avoidance**).

**Two kinds of loss.** If later packets arrive, the receiver complains, the sender repeats at once (*fast retransmit*), and the window falls only a little: cubic to about 70%. If **nothing** arrives any more, the sender must wait for its timer (**RTO**, retransmission timeout). Then the window falls to about **one** packet, and slow start begins again. That is why a timeout is so expensive.

```mermaid
flowchart LR
  a["Slow start<br/>doubles every round trip"] --> b{"Loss?"}
  b -- no --> a
  b -- yes --> c["Smaller window"]
  c --> d["Grow slowly<br/>congestion avoidance"]
  d --> b2{"Loss?"}
  b2 -- no --> d
  b2 -- yes --> c
```

A consequence for web pages: a page of 100 KB is finished **before** TCP is up to speed. It needs three round trips for the data: 10 packets (14 KB), then 20, then 40. With the handshake it is four. For small things, **latency decides, not bandwidth**. This is why companies put servers near the users (CDN).

How to react to a loss is the job of the **congestion control algorithm**:

| Name | Idea | Good for |
| --- | --- | --- |
| Reno | The old one: half the window at a loss, then one packet more per round trip | Exams |
| **cubic** | Default on Linux, Windows, macOS. Loss = jam. Smaller, then quickly back to near the old value | Normal networks |
| **BBR** (Google) | Measures bandwidth and smallest RTT, and sends exactly so fast. A single loss is not a jam. Risk: it can take room away from cubic connections on the same line | Lines with random losses, Wi-Fi, long ways |

We let the line lose 0.5 % of the packets at random:

| | cubic | BBR |
| --- | --- | --- |
| Receiver, first run | 17.7 Mbit/s | 84.8 Mbit/s |
| Receiver, second run | 16.1 Mbit/s | 80.7 Mbit/s |

**Half a percent of loss costs cubic 80 % of the speed** on this long line. On a short line with 1 ms, you would notice almost nothing. Remember: loss × distance = disaster.

There is a rule of thumb for it (the **Mathis formula**): speed ≈ 1.22 × MSS ÷ (RTT × √loss). Example: 1460 bytes, 100 ms, 0.01% loss: 1.22 × 1460 × 8 ÷ (0.1 × 0.01) = about 14 Mbit/s, **no matter how fast the line is**.

Choose it for one test with `iperf3 -C bbr`, for the whole computer with `sysctl -w net.ipv4.tcp_congestion_control=bbr`. Only the **sender** decides. Before you change it: a line with 0.5 % loss has a fault. Repair the line first.

### Bufferbloat: the queue as an enemy

```guess
? Somebody uploads a large video, and at the same moment all video calls in the house get terrible, although nothing is lost. Why?
+ The upload fills a long queue in the router, and each small voice packet must stand at its end
- The video needs all processors
! A queue that is too patient is worse than one that says no. The calls do not lose packets. The packets arrive seconds too late.
```

While the big transfer ran, we sent two pings:

```console
$ sudo ip netns exec client ping -c 2 10.2.0.10
64 bytes from 10.2.0.10: icmp_seq=1 ttl=62 time=261 ms
64 bytes from 10.2.0.10: icmp_seq=2 ttl=62 time=259 ms
```

Without load, it is 82 ms. In another run, it was above 400 ms. The missing time is a **queue** in the router. cubic makes the window bigger until something gets lost. If the router has a huge buffer, nothing is lost. The queue only becomes longer and longer, and everybody waits in it: the phone call, the SSH window, the game.

This is **bufferbloat**. You know it from home: "When somebody uploads photos, the video call stops."

The remedy is a clever queue, for example **fq_codel** or **CAKE**. It gives each connection its own small queue (**fq**, fair queue), so that the ping does not wait behind the big transfer. And it throws away packets early if they wait too long (**codel**), so that TCP becomes slower in time. Linux uses fq_codel by default (`net.core.default_qdisc`). But it helps only **at the narrowest point**, normally the router to the provider. Setting it up comes in [QoS and multicast](/networking/39-qos-and-multicast/).

A test that everybody can do: run `ping` and a speed test at the same time. More than about 50 ms extra is bad.

### Look into a running connection

```console
$ sudo ip netns exec client ss -tni dport = 5201
ESTAB 0      2948128     10.1.0.10:53538    10.2.0.10:5201
	 cubic wscale:10,10 rto:462 rtt:261.775/2.072 mss:1448 pmtu:1500 cwnd:2164 ssthresh:1608 bytes_sent:82674469 bytes_retrans:1448 bytes_acked:79724894 send 95760772bps delivery_rate 96975544bps busy:7263ms unacked:2036 retrans:0/1 minrtt:81.942 snd_wnd:7205888
```

`bytes_sent` counts all bytes including repeats, `bytes_retrans` only the repeated ones. Here, of 82 megabytes, one single packet (1448 bytes) was repeated.

(We shortened the line.) `dport = 5201` is a filter: only this target port.

| Value | What it tells |
| --- | --- |
| `Send-Q 2948128` | 2.9 MB are sent but not confirmed, or wait |
| `rtt:261` against `minrtt:81.942` | The smallest was 82, now 261: a queue of 180 ms |
| `cwnd:2164` | 2164 packets × 1448 = 3.1 MB may be on the way |
| `ssthresh:1608` | Up to here slow start, above it carefully |
| `unacked:2036` | Packets on the way |
| `retrans:0/1` | Now 0, in total 1 repeated |
| `snd_wnd:7205888` | The receiver has space for 7.2 MB. So it is not the brake |
| `delivery_rate` | Measured speed: 97 Mbit/s |
| `busy` | How long the connection had something to send |

In this line, words may appear that tell you **who the brake is**:

| Word | The brake is |
| --- | --- |
| `app_limited` | The program. It does not deliver faster |
| `rwnd_limited:...ms (x%)` | The receiver: its window is too small or its program too slow |
| `sndbuf_limited:...ms (x%)` | The send buffer on your side |
| None of them, but many `retrans` | Losses in the network |
| None of them, rtt much bigger than minrtt | The line is really full |

### MTU, MSS and black holes

The **MTU** is the largest IP packet on a line, usually 1500. The **MSS** is the data part: 1460. Every tunnel needs space for its own header, so its MTU is smaller: PPPoE (DSL) 1492, WireGuard 1420, VXLAN 1450. (PPPoE needs 8 bytes for its header. On a Cisco router: `ip mtu 1492` and `ip tcp adjust-mss 1452` at the *dialer* interface (the virtual interface that makes the PPPoE connection), 1492 − 40.)

What happens with a big packet in front of a small line?

1. TCP sets the flag **DF** ("do not fragment").
2. The router throws the packet away and sends ICMP **"Fragmentation needed, the MTU here is 1400"**.
3. The sender remembers it for this target and sends smaller packets. This is **Path MTU Discovery** (PMTUD).

**There and back can be different.** The two directions may take different ways with a different MTU. So a download can hang while an upload works. The ICMP message must reach the one who **sends** the large packets.

```console
$ sudo ip netns exec client ping -c1 -W1 -M do -s 1472 10.2.0.10
From 10.1.0.1 icmp_seq=1 Frag needed and DF set (mtu = 1400)
$ sudo ip netns exec server ip route get 10.1.0.10
10.1.0.10 via 10.2.0.1 dev eth0 src 10.2.0.10 uid 0
    cache expires 598sec mtu 1400
```

`-M do` forbids cutting, `-s 1472` is the data size: 1472 + 8 (ICMP) + 20 (IP) = 1500. The second command shows what the server has learned: for 10 minutes, MTU 1400 for this target. In IPv6, routers never cut packets, so there the message ("Packet Too Big") is even more important. (The *server* learned it from its own large packets, when it sent the file `/big`. Your ping taught the same to the *client*: `on client ip route get 10.2.0.10`.)

**The black hole:** some administrators block all ICMP "for security". Then the message never arrives. The sender does not know why the ACK is missing, and repeats the same big packet forever. The symptoms are famous, because they are so strange:

- `ping` works. The connection works (`Connected to...`).
- Small pages work.
- **Big things hang.** SSH logs in, but hangs at the first long output. A web page stays white. TLS stops after the first message.

Find the size by trying:

```console
$ sudo ip netns exec client ping -c1 -W1 -M do -s 1472 10.2.0.10
1 packets transmitted, 0 received, 100% packet loss, time 0ms
$ sudo ip netns exec client ping -c1 -W1 -M do -s 1372 10.2.0.10
1380 bytes from 10.2.0.10: icmp_seq=1 ttl=62 time=83.2 ms
```

1372 + 28 = 1400 goes through, 1500 disappears **without a message**. `tracepath -n TARGET` does this automatically, if the ICMP messages come.

Three remedies, the best first:

1. **Allow ICMP type 3 code 4** (IPv4) and ICMPv6 type 2. Everywhere.
2. **MSS clamping:** the router before the tunnel changes the number in the SYN packets, "send me at most 1360". Both sides then never send bigger packets. Only for TCP:

   ```bash
   sudo nft add table ip m
   sudo nft add chain ip m f '{ type filter hook forward priority mangle; }'
   sudo nft add rule ip m f tcp flags syn tcp option maxseg size set rt mtu
   ```

   In words: `table ip m` is a container with the name m. `chain ... hook forward` is a list of rules for traffic that passes **through** this router, and `priority mangle` means: early, before the normal filters. (More on the page [Firewalls and access lists](/networking/30-firewalls-and-acls/).) The rule: in packets with SYN, set the option "maximum segment size" to what fits the MTU of the route.
3. Set a smaller MTU on the computers themselves.

**Quick help at a Linux server:** `sudo sysctl -w net.ipv4.tcp_mtu_probing=1`. If large segments are lost again and again, TCP itself tries smaller ones and watches whether they are confirmed. So it needs no ICMP message.

**Why not simply cut the packets?** (Fragmentation) Each piece gets an own header of 20 bytes. A packet of 4000 bytes over MTU 1500 becomes 1500, 1500 and 1040 bytes ([the fields](/networking/02-layers/)). Disadvantages:

- One lost piece makes the **whole** packet useless.
- Only the **first** piece contains the port numbers. Firewalls, NAT and load balancers do not know what to do with the others, and many drop them.
- Cutting and joining costs time and memory.

Say it in one sentence, because exams ask it: **only the first fragment has the TCP or UDP header**, so a filter for ports can judge only the first one.

On Cisco: `ip tcp adjust-mss 1360` on the interface.

This command changes only IPv4. For IPv6, there is an own one: `ipv6 tcp adjust-mss 1432`. (For PPPoE: 1492 − 40 for the IPv6 header − 20 for TCP.)

**Jumbo frames** (MTU 9000) are for storage networks. Less headers, less work for the CPU. But **every** device in this layer 2 network must have it. One switch with 1500, and you have built a black hole yourself.

**A switch says nothing.** If a frame is too long, a layer 2 switch throws it away **silently** and only counts it (`giants` or similar). The message "fragmentation needed" can come only from a device of layer 3, a router.

**On Cisco switches** (not run by us): `system mtu 9198` for all ports (many older models need a `reload` after it), on newer ones also `mtu 9198` at one interface. Look: `show system mtu`, and `show interfaces g1/0/1` with `MTU 9198 bytes`. Test from end to end, without cutting: `ping 10.50.0.20 size 9000 df-bit`. For Cisco, `size` is the **whole** IP packet. On Linux it is `ping -M do -s 8972` (plus 28 bytes of headers). The switch may have a larger maximum than the devices, but never a smaller one.

### Offload: why tcpdump shows impossible packets

In a capture you may see `length 14480` although the MTU is 1500. The kernel gives one big block to the network card, and the card cuts it into packets (**TSO**, segmentation offload). In the other direction, small packets are glued together (**GRO**). tcpdump looks before the cutting. This saves a lot of CPU time and is not a fault. Show the state with `ethtool -k eth0`. For the same reason, tcpdump often says `cksum incorrect` for outgoing packets: the card calculates it later. A related function is **RSS** (receive side scaling): the card spreads the connections over several processors. On a Linux machine that routes, gluing **in the card** (LRO) must be off: `sudo ethtool -K eth0 lro off`.

### Is it the network at all?

`curl` can show how the time is divided:

```console
$ sudo ip netns exec client curl -s -o /dev/null -w 'connect %{time_connect}\nfirst byte %{time_starttransfer}\ntotal %{time_total}\nspeed %{speed_download}\n' http://10.2.0.10/big
connect 0.093395
first byte 0.307617
total 0.990010
speed 3030272
```

`-w` prints values after the transfer. All times count from the start, in seconds.

- **connect** 0.093: the handshake = about one RTT. If this is high: distance or a full line.
- **first byte minus connect** 0.21: one RTT for the question and answer (0.08), the rest is **the time that the server needed**.
- **total minus first byte** 0.68: the data itself.
- **speed** in bytes per second: 3 MB/s = 24 Mbit/s. On a line with 100? Yes: the file has only 3 MB, and slow start was the main part. A small file cannot measure a line.

## Worked example

**Problem:** "The backup to the other data centre needs 30 hours. The line has 1 Gbit/s, and we pay for it."

1. **Facts:** `ping`: 40 ms, no losses. The speed of the backup: 1.6 MB/s = 13 Mbit/s.
2. **Calculate:** speed × RTT = 1.6 MB/s × 0.04 s = 64 KB. This number is a **sign**: 64 KB is the largest window without scaling.
3. **Is it the line?** `iperf3` over the same way: 910 Mbit/s. So the line and the kernels are good.
4. **Look at the connection of the backup:** `ss -tni`: `rwnd_limited:98.2%`, `snd_wnd:65535`. The receiver offers only 64 KB. The backup program sets its buffer itself to 64 KB. That switches autotuning off.
5. **BDP:** 1 Gbit/s × 0.04 s = 5 MB. The program has a fixed buffer of 64 KB. Best repair: remove this setting, then Linux adjusts the buffer itself. If the program must set it: 8 MB, and before that raise the limits, because a program gets at most `net.core.rmem_max` (4 MB): `sudo sysctl -w net.core.rmem_max=8388608` at the receiver, `net.core.wmem_max` at the sender.
6. **After:** 100 MB/s. The backup needs half an hour. Nobody had to buy a line.

(The numbers in this example are calculated, not measured by us.)

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

```mermaid
flowchart LR
  client["client<br/>10.1.0.10"] --- r1 == "100 Mbit/s, 40 ms each way" ==> r2 --- server["server<br/>10.2.0.10"]
```

1. `sudo ./19-tcp-performance/setup.sh`
2. `on client ping -c 3 10.2.0.10`. Calculate the BDP yourself before you go on.
3. `on client iperf3 -c 10.2.0.10 -t 8`: about 90 Mbit/s. Watch how Cwnd grows.
4. **Small window:** `on server sysctl -w net.ipv4.tcp_rmem="4096 131072 262144"`, then `iperf3` again, then with `-P 4`. Set it back: `"4096 131072 33554432"`.
5. **Bufferbloat:** start `on client iperf3 -c 10.2.0.10 -t 15`, and in a second terminal `on client ping 10.2.0.10`. Then look at `on client ss -tni dport = 5201`.
6. **Losses:** the tool `tc` with `netem` plays a bad line.

   ```text
   on r1 tc qdisc replace dev wan root netem delay 40ms rate 100mbit limit 5000 loss 0.5%
   on client iperf3 -c 10.2.0.10 -t 6
   on client iperf3 -c 10.2.0.10 -t 6 -C bbr
   on r1 tc qdisc replace dev wan root netem delay 40ms rate 100mbit limit 5000
   ```

   `delay` is the waiting time, `rate` the speed, `limit` the longest queue in packets, `loss` the share of losses. If BBR is missing: `sudo modprobe tcp_bbr`.
7. **Where does the time go?** The `curl -w` command from above.
8. **Small MTU, with messages:** `sudo ip -n r1 link set wan mtu 1400` and `sudo ip -n r2 link set wan mtu 1400`. Then `on client tracepath -n 10.2.0.10` and `on client curl -s -o /dev/null -w '%{time_total}\n' http://10.2.0.10/big`. It works, because the messages arrive.
9. `sudo ./19-tcp-performance/teardown.sh`

## Exercises

**Recall**

1. What is the difference between bandwidth and throughput?
2. Which two windows limit the sender?
3. What does slow start do?

**Apply**

4. 1 Gbit/s, 20 ms RTT. How big must the window be?
5. A window of 64 KB, 100 ms RTT. What is the maximum speed in Mbit/s?
6. In the lab, measure UDP: `on client iperf3 -c 10.2.0.10 -u -b 20M -t 5`. What do the columns Jitter and Lost/Total show? Now make 2 % loss with `tc` and measure again.

**Troubleshoot**

7. SSH through a VPN: the login works, `ls` in a big directory hangs. What is it, and how do you prove it?
8. `iperf3` with one stream: 200 Mbit/s. With `-P 10`: 940. What do you conclude?
9. `ss -tni` of a slow download on the server shows `app_limited` and almost no `retrans`. Where do you look?

**Design**

10. Users in Australia complain about your web shop in Germany. Pages are small. Would a thicker line help? What do you suggest?
11. The family says "the internet stops when the backup runs". Plan a solution without a faster line.
12. You want jumbo frames for the storage network. What is your plan?

<details>
<summary>Solutions</summary>

1. Bandwidth: what the line can do. Throughput: what you really get.
2. The receive window (receiver) and the congestion window (network). The smaller one counts.
3. It starts with about 10 packets and doubles every round trip, until there is a loss or a limit.
4. 1000 Mbit/s × 0.02 s = 20 Mbit = 2.5 MB.
5. 64 KB × 8 = 524 kbit. ÷ 0.1 s = 5.2 Mbit/s.
6. Jitter: variation of the travel time in ms. Lost/Total: lost and all datagrams, with percent. With `loss 2%` in the `tc` command, about 2 % are lost. UDP does not become slower because of it.
7. An MTU black hole. `ping -M do -s 1472` gets no answer and no message, a smaller size works. Allow ICMP or clamp the MSS.
8. One stream is limited by window, losses or one CPU core. The line itself is fine.
9. In the program: disk, database, CPU. The network waits for data.
10. No. Latency decides: about 250 ms, several round trips per page. A CDN or servers near them, fewer requests, HTTP/3.
11. Limit the upload of the backup a little under the speed of the line, or a router with fq_codel or CAKE and a limit a bit below the line speed. Or run it in the night.
12. An own VLAN, make a list of all devices, switches first (their maximum may be bigger without harm), then servers and storage. Test each pair with `ping -M do -s 8972`. No default gateway to normal networks.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./19-tcp-performance/break.sh`.

**What the user reports:** "The page http://10.2.0.10/ opens. The file http://10.2.0.10/big does not load. Ping works. Last night, the provider moved our line into a tunnel."

Find the reason with commands on the **client** only. Then repair it twice: first as if you could change only one router and not the messages, then properly.

<details>
<summary>Solution</summary>

1. `on client curl -m 8 -o /dev/null http://10.2.0.10/big`: `Operation timed out after 8003 milliseconds with 0 out of 3000000 bytes received`. The connection exists, but no data comes. The small page works. Small yes, big no: think of the MTU.
2. `on client ping -c1 -W1 -M do -s 1472 10.2.0.10`: no answer, **and no message**. With `-s 1372`, it works. So the path has 1400 bytes, and the ICMP messages are missing.
3. For proof on the server: `on server ss -tni sport = 80` shows `backoff:6`, `cwnd:1`, `retrans:1/6`, `lost:12`. It repeats and waits longer each time. `backoff:6`: the waiting time was doubled six times. `lost:12`: TCP believes that 12 packets are lost.
4. **Quick repair, one router:** MSS clamping.

   ```text
   on r1 nft add table ip m
   on r1 nft add chain ip m f '{ type filter hook forward priority mangle; }'
   on r1 nft add rule ip m f tcp flags syn tcp option maxseg size set rt mtu
   ```

   `curl` now loads 3000000 bytes in about 0.9 seconds.
5. **Proper repair:** `on r1 nft list ruleset` shows `icmp type destination-unreachable drop`. Remove it on both: `on r1 nft flush ruleset`, `on r2 nft flush ruleset`. This also removes the clamping, and `curl` still works. Now `ping -M do -s 1472` says `Frag needed and DF set (mtu = 1400)`. This helps UDP too, which the clamping does not.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A line has 80 Mbit/s. How many megabytes per second is that?
= 10
! Divide by 8.

? What limits the speed of one TCP connection on a long, clean line?
- Only the bandwidth
+ The window divided by the round trip time
- The number of routers
! Speed = window / RTT, until the line itself is full.

? Which value tells how much data is on the way when the line is full? Type the abbreviation.
~ bdp
! Bandwidth-delay product.

? Small pages load, big files hang, ping works. What do you suspect first?
- DNS
+ A problem with the MTU and blocked ICMP messages
- A wrong password
! The classic black hole.

? What does slow start do every round trip?
+ It doubles the congestion window
- It adds one packet
- It halves the window
! The start is small, the growth is fast.

? What is bufferbloat?
- Too little memory in the server
+ Long queues in a device, so that the latency grows under load
- Packets that are too big
! A clever queue such as fq_codel helps.

? Which side chooses cubic or BBR for a download?
- The client that receives
+ The server that sends
- The router
! Congestion control works at the sender.

? Which option of iperf3 measures the opposite direction? Type it with the minus sign.
= -R
! R for reverse. Then the server sends.

? What does MSS clamping change?
- The MTU of the cable
+ The offered segment size in SYN packets
- The TTL
! So both sides never send packets that are too big.

? A web page of 50 KB is slow for users on another continent. What helps most?
- A line with ten times the bandwidth
+ A server closer to the users
- Bigger buffers
! Latency decides for small transfers.
```

## Common mistakes

- **Confusing Mbit and MB.**
- **Speed test to the nearest server of the provider,** and then conclusions about the line to Asia.
- **Testing only one direction.**
- **Copying kernel settings without calculating the BDP.**
- **Blocking all ICMP.**
- **Measuring with one small file.** You measure slow start.
- **Testing over Wi-Fi** and blaming the server.

## In production

- **Clouds:** often there is a limit per connection (for example 5 Gbit/s on AWS outside a placement group). Many streams reach more. Inside a VPC, AWS uses an MTU of 9001, over a VPN much less: a typical source of black holes.
- **Containers:** overlay networks have a smaller MTU (1450). If Docker or the CNI does not know that the network below is already a tunnel, big transfers hang.
- **Copying big data:** tools with many streams (`rclone`, `aws s3 cp`) are faster than one `scp`. SSH has its own window too.
- **Monitoring:** repeats, latency under load, and the use of the line belong on the dashboard, not only "up or down".

## Oral questions

1. *Why is a 1 Gbit/s line to Singapore slow for one connection?* Strong answer: BDP, window, autotuning, losses, slow start, with a calculation. ([The most important calculation](#the-most-important-calculation))
2. *Explain congestion control to a colleague.* Strong answer: slow start, loss as a signal, cubic, BBR, sender decides. ([Slow start and congestion control](#slow-start-and-congestion-control))
3. *How do you find out if the network or the application is slow?* Strong answer: curl times, `ss -tni` with its limits, iperf3 as comparison. ([Is it the network at all?](#is-it-the-network-at-all))
4. *What is an MTU black hole?* Strong answer: DF, ICMP type 3 code 4 blocked, symptoms, ping test, three remedies. ([MTU, MSS and black holes](#mtu-mss-and-black-holes))
5. *Why does a bigger buffer in the router make the network worse?* Strong answer: no loss, longer queue, latency for all, fq_codel at the narrowest point. ([Bufferbloat](#bufferbloat-the-queue-as-an-enemy))

## Cheat sheet

| Formula | |
| --- | --- |
| BDP | bandwidth × RTT |
| Maximum speed | window / RTT |
| 1000 km of glass | 10 ms RTT |
| Biggest ping without cutting | MTU − 28 |

| Task | Command |
| --- | --- |
| Measure speed | `iperf3 -s`, `iperf3 -c HOST [-R] [-P 4]` |
| Jitter and loss | `iperf3 -c HOST -u -b 20M` |
| Who is the brake? | `ss -tni dst HOST` |
| Find the MTU | `tracepath -n HOST`, `ping -M do -s SIZE HOST` |
| Learned MTU | `ip route get HOST` |
| Divide the time | `curl -o /dev/null -w '%{time_connect} %{time_starttransfer} %{time_total}\n' URL` |
| Play a bad line | `tc qdisc add dev IF root netem delay 40ms loss 0.5%` |

## Primary sources

- [RFC 5681: TCP congestion control](https://www.rfc-editor.org/rfc/rfc5681), [RFC 9438: CUBIC](https://www.rfc-editor.org/rfc/rfc9438), [RFC 1191: Path MTU Discovery](https://www.rfc-editor.org/rfc/rfc1191), [RFC 2923: problems with it](https://www.rfc-editor.org/rfc/rfc2923)
- [iperf3 documentation](https://software.es.net/iperf/), [tc-netem(8)](https://man7.org/linux/man-pages/man8/tc-netem.8.html)
- [Kernel: IP sysctls](https://docs.kernel.org/networking/ip-sysctl.html), [Bufferbloat project](https://www.bufferbloat.net/)

```next
You know why a faster line often changes nothing, and which three numbers you must measure.
Do you remember the phone book, DNS? You can ask it. But the Blue Cup wants to be **in** it, with its own page. And there is a nasty question: how do you know that the answer from the phone book is not a lie?
/networking/22-dns-advanced/ | DNS, own zones and DNSSEC
```
