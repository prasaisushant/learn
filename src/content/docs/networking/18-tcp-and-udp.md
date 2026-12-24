---
title: TCP and UDP
description: Ports, sockets, the TCP handshake, sequence numbers, repeats, the end of a connection, UDP, and how to read all of it on a real line.
sidebar:
  label: TCP and UDP
  order: 18
---

*Tested on Ubuntu 26.04.1 LTS with tcpdump 4.99.6, iproute2 6.19, curl 8.18 and nmap 7.98.*

```story
A guest watches a football match in the café and calls his brother at the same time. For a moment, the network stumbles. The picture on the phone breaks into squares, and the call says "...llo? ...ear me?" But the photo that he sends arrives **perfectly**, every single point of it.
The same network, the same second. Why does one thing break and the other one not?
```

```guess
? In a phone call, a piece of the voice is lost. Should the network send it again?
- Yes, everything must arrive
+ No. When it arrives late, it only disturbs
! A word from three seconds ago helps nobody. For a photo, it is different: there, one missing piece would spoil the whole file. So there are **two** ways of sending.
```

## The basics first

### Two ways to send

```cards
letter | UDP: the postcard | Write, throw in, forget. Fast. Nobody checks if it arrives. For calls, games, live video, DNS questions.
phone | TCP: the phone call | First greet, then speak, ask again if something was not clear, say goodbye. For web pages, mail, files.
```

Neither of them is "better". You choose the one that fits.

**Why not TCP for a call?** TCP delivers everything in order. If one packet is lost, all later ones must **wait** until the repeat comes, and the voice stands still. With UDP, a gap of 20 milliseconds simply stays a gap, and the phone hides it: it repeats the last sound for a moment.

### TCP begins with a greeting

You do not start to talk before the other one has picked up the phone. TCP does the same, with three short messages:

```scene
title The greeting in three steps (three-way handshake)
c laptop 5,0.5 "Client"
s server 95,0.5 "Server"
c -- s
step "Hello, can you hear me?" This is called **SYN**. | c>s "SYN: hello?" | hi c
step "Yes, I can hear you. Can you hear me?" This is called **SYN, ACK**. | s>c "SYN, ACK: yes, and you?" green | hi s
step "Yes." This is called **ACK**. Now both know that both directions work. | c>s "ACK: yes" | hi c,s
step Only now the real data flows. | c>s "the page, please" purple | hi s
```

You will see these three words everywhere. **SYN** means "let us begin", **ACK** means "I got it" (acknowledge).

### Nothing gets lost: numbers and "I got it"

How can TCP deliver everything over a network that loses packets? With a trick that a child could invent: **number everything, and wait for "I got it"**.

```scene
title One packet gets lost, and nobody notices it
c server 0,0.5 "Sender"
m internet 50,0.5 "The way"
s laptop 100,0.5 "Receiver"
c -- m
m -- s
step The sender sends piece 1. The receiver confirms. | c>m>s "piece 1" ; s>m>c "got 1" green | hi s
step Piece 2 gets lost **on the way**. It never arrives, so no confirmation comes back. | c>m "piece 2" red | hi m
step The sender waits a moment. Then it sends piece 2 **again**. | c>m>s "piece 2 again" orange ; s>m>c "got 2" green | hi c
step In the end, everything is there and in the right order. The program knows nothing about the trouble. It only was a little slower. | | hi s
```

This is an important insight for later: **with TCP, lost packets do not look like errors. They look like slowness.**

(In reality, many pieces are on the way at once, and one "got it" can confirm several of them.)

### Three answers when you knock

You knock at a port. There are only three things that can happen. Learn to tell them apart, and you are already better than many professionals:

```cards
yes | It opens | "SYN, ACK". The computer is there, and a program is waiting.
no | Refused, at once | The computer is there, but **nobody waits** at this port. The program is not running, or it runs on another port.
question | Silence, then timeout | Nobody answers at all. A firewall swallows it, the computer is off, or a way is missing.
```

```guess
? You start a program and get "Connection refused" after 2 milliseconds. Is it worth looking for a broken cable?
+ No. Somebody has answered, so the way works in both directions
- Yes, first the cable
! "Refused" is an **answer**. It proves that the cable and the way there and back work. So look first at the program on the server. (Two rarer reasons: you typed the address of another computer, or a firewall refuses on purpose.)
```

### Your side needs a port, too

The web server waits at port 443. And your browser? It takes any free high number, for example 47336. The answer comes back to this number. If you open five windows, there are five different numbers. So the pages never get mixed up.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [DHCP](/networking/20-dhcp/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

"The application is not reachable." One user sees `Connection refused` at once. Another waits two minutes and sees `Connection timed out`. For most people, this is the same problem. For you, these are two completely different ones: in the first case, a computer **answered**. In the second, **nobody** did. After this page you know in five seconds whether you must look at the program or at a firewall.

Until now, we brought packets from computer to computer. This page is about the last step: from **program to program**, and without losses.

## Objectives

After this page you can:

- explain ports, sockets and the five values that make a connection unique
- draw the TCP handshake and the end of a connection, with sequence numbers
- follow a lost packet in a capture and say how TCP repairs it
- tell refused, timeout and reset apart, and name the cause
- read every column of `ss`
- decide between TCP and UDP, and name typical uses

## Prerequisites

- [Layers: how data travels](/networking/02-layers/)
- [Look at packets with tcpdump](/networking/07-packet-capture/)
- [Routing](/networking/14-routing/)

## Mental model

An IP address is the address of a **house**. In the house live many people: the web server, the mail server, the SSH server. A **port** is the number of the **flat**. "10.2.0.10, port 80" is the web server in the house 10.2.0.10.

There are two ways to send something there:

- **UDP is a postcard.** You write it, throw it in the box, finished. Nobody tells you if it arrives. Ten postcards may arrive in another order. But it is fast, and no preparation is needed.
- **TCP is a phone call.** You dial, the other one says "hello?", you say "hello, I can hear you". Then you talk. If something was not clear, the other one asks again. At the end, both say goodbye.

```mermaid
sequenceDiagram
  participant C as client 10.1.0.10
  participant S as server 10.2.0.10, port 80
  Note over C,S: Hello (three-way handshake)
  C->>S: SYN
  S->>C: SYN, ACK
  C->>S: ACK
  Note over C,S: Talk
  C->>S: data: GET / HTTP/1.1
  S->>C: ACK, then data: hello from server
  C->>S: ACK
  Note over C,S: Goodbye
  S->>C: FIN
  C->>S: ACK and FIN
  S->>C: ACK
```

## In depth

### Ports and sockets

```scene
title Two windows, one server. The port on your side makes the difference
a laptop 0,0 "Window 1" "port 47336"
b laptop 0,1.2 "Window 2" "port 47338"
s server 95,0.6 "Web server" "port 443"
a -- s
b -- s
s>a "news page" green
s>b "cat video" purple
```

A port is a number from 0 to 65535 (16 bits). There are three areas:

| Area | Name | Used for |
| --- | --- | --- |
| 0 to 1023 | **Well-known** ports | Standard services: 80 HTTP, 443 HTTPS, 22 SSH. On Linux, only root may open them |
| 1024 to 49151 | **Registered** ports | Programs of companies: 3306 MySQL, 3389 RDP |
| 49152 to 65535 | **Dynamic** (ephemeral, private) ports | For the client side, only for a short time |

The client also needs a port, so that the answer finds the right program. The kernel takes any free one. Linux uses its own area for this, 32768 to 60999 (`sysctl net.ipv4.ip_local_port_range`).

**Your own service uses a port from this area?** Then some day the kernel gives this port to a client, and your service cannot start. Reserve it: `sudo sysctl -w net.ipv4.ip_local_reserved_ports=45000`. The kernel then never gives it away by itself, but a program that asks for exactly this port still gets it.

TCP ports and UDP ports are **separate**. TCP 53 and UDP 53 are two different doors.

A **socket** is one end of a connection in a program: address + port + protocol. A connection is unique by **five values** together, the **5-tuple**:

```text
TCP, 10.1.0.10, 39648, 10.2.0.10, 80
 |       |        |        |       |
protocol source  source  target  target
         address port    address port
```

This answers a question that confuses many: "How can 5000 users use port 80 at the same time?" The target is the same for all. But each has another source address or source port. So each 5-tuple is different.

### The headers

The UDP header has only 8 bytes: source port, destination port, length, checksum. That is all.

The TCP header has at least 20 bytes:

| Field | Size | Meaning |
| --- | --- | --- |
| Source port, destination port | 16 bits each | The two flats |
| **Sequence number** | 32 bits | The number of the first byte in this packet |
| **Acknowledgement number** | 32 bits | "I have everything **before** this byte. Please send this one next" |
| Header length (data offset) | 4 bits | How long the header is, because options can follow |
| **Flags** | 8 bits | See the next table. (Old books count 9, with a bit that was given up) |
| **Window** | 16 bits | "I have space for so many more bytes" |
| Checksum | 16 bits | Finds damaged packets. It also covers the two IP addresses |
| Urgent pointer | 16 bits | Almost never used |
| Options | 0 to 40 bytes | MSS, window scale, SACK, timestamps |

**Why do the IP addresses count for a TCP checksum?** So that a packet that went to the wrong host is noticed. For the calculation, TCP and UDP put a small **pseudo-header** with both addresses in front, which is never sent. A normal router changes neither address nor port, so the number stays right. But [NAT](/networking/23-nat/) changes them. So a NAT router must calculate **two** checksums new: that of IP and that of TCP or UDP.

| Flag | In tcpdump | Meaning |
| --- | --- | --- |
| **SYN** | `S` | "I want to start" (synchronize) |
| **ACK** | `.` | The acknowledgement number is valid. In all packets except the first |
| **PSH** | `P` | "Give this to the program now" |
| **FIN** | `F` | "I have finished sending" |
| **RST** | `R` | "Stop. There is no such connection" (reset) |
| URG | `U` | Urgent, not used in practice |
| ECE, CWR | `E`, `W` | For ECN: the receiver reports a jam (ECE), the sender confirms that it goes slower (CWR) |

**ECN in plain words** (explicit congestion notification). Normally a router with a jam throws packets away, and TCP understands: "slower". With ECN it only writes a mark into the IP header (CE, "jam seen"). The receiver tells the sender with ECE, the sender makes its window smaller and answers with CWR. The advantage: slower **without** loss and repeats. Both ends agree on it in the handshake.

### The handshake, packet by packet

The client captures while `curl` gets the page:

```console
$ sudo ip netns exec client tcpdump -n -i eth0 tcp port 80
IP 10.1.0.10.45886 > 10.2.0.10.80: Flags [S], seq 3276093199, win 64240, options [mss 1460,sackOK,TS val 3865409147 ecr 0,nop,wscale 10], length 0
IP 10.2.0.10.80 > 10.1.0.10.45886: Flags [S.], seq 2437887177, ack 3276093200, win 65160, options [mss 1460,sackOK,TS val 2634697952 ecr 3865409147,nop,wscale 10], length 0
IP 10.1.0.10.45886 > 10.2.0.10.80: Flags [.], ack 1, win 63, options [nop,nop,TS val 3865409148 ecr 2634697952], length 0
```

1. **SYN.** The client: "I want to talk. I start counting my bytes at 3276093199."
2. **SYN, ACK.** The server: "OK. I start at 2437887177. I expect your byte 3276093200 next." That is your number + 1: the SYN counts like one byte.
3. **ACK.** The client: "I got yours too." Now the connection is **established** on both sides.

Why three, and not two? Both sides must say their number, and both must hear that the other one got it. Number, number + confirmation, confirmation: three packets are the minimum.

Why do they not start at 0? The first number (**ISN**, initial sequence number) is hard to guess on purpose. Otherwise a stranger could send packets into your connection.

There is a second reason. A late packet of an **older** connection between the same two addresses and ports may still be on its way. With the same start number, it would look like a part of the new one.

From the third packet on, tcpdump shows **relative** numbers, starting at 1, because they are easier to read. With `-S` you see the real ones.

The **options** in the first two packets:

| Option | Meaning |
| --- | --- |
| `mss 1460` | "Send me at most 1460 bytes of data per packet." 1500 (MTU) − 20 (IP) − 20 (TCP) |
| `sackOK` | "You may tell me about gaps exactly" (selective acknowledgement) |
| `TS val`, `ecr` | Timestamps: my clock, and the echo of yours. They measure the round trip |
| `nop` | Filling, one byte, so that everything lies in groups of 4 |
| `wscale 10` | "Multiply my window by 2¹⁰ = 1024." So `win 63` means 63 × 1024 = 64512 bytes. In the SYN itself, the window is not multiplied |

**Three packets before the first byte of data** means: every new TCP connection costs one full round trip. With 100 ms to the other side of the ocean, you wait 100 ms before anything happens.

### Data, and how a loss is repaired

Now the rest of the same connection. We did something mean: the router threw away the first packet with data. The first column is the time since the line before (`-ttt`):

```console
 00:00:00.007597 IP 10.1.0.10.45886 > 10.2.0.10.80: Flags [P.], seq 1:74, ack 1, win 63, length 73: HTTP: GET / HTTP/1.1
 00:00:00.206377 IP 10.1.0.10.45886 > 10.2.0.10.80: Flags [P.], seq 1:74, ack 1, win 63, length 73: HTTP: GET / HTTP/1.1
 00:00:00.001251 IP 10.2.0.10.80 > 10.1.0.10.45886: Flags [.], ack 74, win 64, length 0
 00:00:00.081865 IP 10.2.0.10.80 > 10.1.0.10.45886: Flags [P.], seq 1:186, ack 74, win 64, length 185: HTTP: HTTP/1.0 200 OK
 00:00:00.000391 IP 10.1.0.10.45886 > 10.2.0.10.80: Flags [.], ack 186, win 63, length 0
 00:00:00.004290 IP 10.2.0.10.80 > 10.1.0.10.45886: Flags [P.], seq 186:204, ack 74, win 64, length 18: HTTP
 00:00:00.000150 IP 10.1.0.10.45886 > 10.2.0.10.80: Flags [.], ack 204, win 63, length 0
```

(We left out the timestamps in the options.)

- `seq 1:74`: the bytes 1 to 73. The second number is the first byte that is **not** in this packet any more.
- **The same packet comes twice**, after 206 ms. The client got no ACK, waited, and sent it again. That is a **retransmission**. The user noticed nothing except 0.2 seconds.
- `ack 74`: "I have everything before byte 74."
- `seq 186:204`: 18 bytes, `hello from server` and the line end.

You can count such repeats for the whole computer:

```console
$ sudo ip netns exec client nstat -az TcpRetransSegs TcpExtTCPTimeouts TcpExtTCPLossProbes
#kernel
TcpRetransSegs                  1                  0.0
TcpExtTCPTimeouts               0                  0.0
TcpExtTCPLossProbes             1                  0.0
```

`-a` shows the absolute values, `-z` also the zeros. The columns: name, value, average per second. One segment was repeated, and it was a **loss probe**: a careful early test that Linux makes before the real timer runs out.

How does TCP notice a loss? There are two ways:

1. **By time.** No ACK within the **RTO** (retransmission timeout). It is calculated from the measured round trip, at least 200 ms on Linux. If the repeat is also lost, it waits double: 0.4 s, 0.8 s, 1.6 s... This is **exponential backoff**. It is slow. (Sometimes the repeat was not needed, because the ACK was only late. The receiver says so with a **duplicate SACK**, and the sender can become fast again.)
2. **By gaps.** Packets 1, 2, 4, 5, 6 arrive. For each of 4, 5, 6 the receiver says again "I am waiting for 3" (**duplicate ACK**). With **SACK**, it adds "but I have 4 to 6 already". After three duplicates, the sender repeats only number 3, at once. This is **fast retransmit**.

TCP does more with this machine:

- **Order:** the numbers put packets into the right order again.
- **Duplicates:** the same number twice is thrown away.
- **Flow control:** the **window** says how much space the receiver has. If it is 0 (**zero window**), the sender must stop. The receiving program is too slow. That is not a network problem.
- **Small packets that wait for each other.** Two good ideas do not fit together. *Nagle*: the sender holds a small piece back while an older one is not confirmed. *Delayed ACK*: the receiver waits a moment (on Linux about 40 ms) before it confirms. Together, a program that writes many tiny pieces stands still again and again. Cure: the program sets `TCP_NODELAY`, or writes everything at once.
- **Congestion control:** the sender also protects the **network**. It starts slowly and becomes faster until packets get lost. The page [How fast is TCP?](/networking/19-tcp-performance/) is only about this. It comes a little later.

One important property: TCP is a **stream of bytes**, not of messages. If a program sends "hello" and "world", the other one may get "hellowor" and then "ld". The program itself must know where a message ends, for example by a line end or a length.

**What does an ACK really promise?** Only that the data has arrived in the **operating system** of the other side. It does not say that the program has read it, and not that it is stored on a disk. So an important program sends its **own** confirmation after saving. And each order needs a number, so that a repeat is not carried out twice.

### The end

```scene
title Both sides say goodbye. Each one for its own direction
c laptop 5,0.5 "Client"
s server 95,0.5 "Server"
c -- s
step "I have nothing more to say." This is called **FIN**. | c>s "FIN" orange | hi c
step "I got it. But I am not finished yet." The server may still send. | s>c "ACK" green | hi s
step "Now I am finished, too." | s>c "FIN" orange | hi s
step "I got it. Goodbye." | c>s "ACK" green | hi c
```

```console
IP 10.2.0.10.80 > 10.1.0.10.45886: Flags [F.], seq 204, ack 74, win 64, length 0
IP 10.1.0.10.45886 > 10.2.0.10.80: Flags [F.], seq 74, ack 205, win 63, length 0
IP 10.2.0.10.80 > 10.1.0.10.45886: Flags [.], ack 75, win 64, length 0
```

Each direction is closed separately: FIN, ACK, FIN, ACK. These are four steps. Here the client put its ACK and its FIN into one packet, so we see three. The FIN counts as one byte, like the SYN (204 becomes 205).

If one side has closed and the other still sends, the connection is **half closed**. That is allowed.

**RST** is the hard end: hang up without goodbye. You see it:

- when nobody listens on the port (that is `Connection refused`)
- when a packet arrives for a connection that the computer does not know, for example after a restart
- when a program breaks off, or a firewall rejects (`Connection reset by peer`)
  - Who really sent it? Compare the TTL with the other packets of the server. If the TTL of the RST is different, a device **in between** sent it, for example a firewall.

**The handshake works, and then the server sends a FIN at once?** Then the network and the port are fine. The **program** closed the connection: a list of allowed addresses, a limit of sessions, or a crash. Read its log.

### The states

| State | Meaning | Many of them mean |
| --- | --- | --- |
| **LISTEN** | A server waits for calls | |
| **SYN-SENT** | Client: SYN sent, no answer yet | Firewall throws away, or the target is dead |
| **SYN-RECV** | Server: SYN, ACK sent, the third packet is missing | An attack with SYN packets, or the way back is broken |
| **ESTABLISHED** | Works | |
| FIN-WAIT-1, FIN-WAIT-2 | I have closed, the other side not yet | The other program does not close |
| **CLOSE-WAIT** | The **other** side has closed. My program has not | **A fault in your program:** it forgets to close |
| LAST-ACK | Waits for the last ACK | |
| **TIME-WAIT** | Closed. Waits 60 seconds. Old packets must not land in a new connection, and the last ACK must be repeated if it was lost | Normal on the side that closed **first** |

Two of them are worth remembering. **CLOSE-WAIT does not go away by itself.** If the number grows every day, the program is the reason, not the network. **TIME-WAIT is not a fault.** Only if a computer opens some hundred connections per second to the same target, it runs out of source ports: 28 000 ports ÷ 60 seconds ≈ 470 per second. The remedy is to use connections again (keep-alive). When you **restart a server** and get `bind: Address already in use`, there are two reasons: another process still listens (`ss -tlnp` shows it), or old connections of this port are in TIME-WAIT (`ss -tan` shows them, without a process). Against the second one, server programs set the option `SO_REUSEADDR`.

### Read ss

`ss` shows sockets. `-t` TCP, `-u` UDP, `-l` only listening ones, `-n` numbers and not names, `-p` the program (needs root), `-a` all states, `-i` inner values.

```console
$ sudo ip netns exec server ss -tulnp
Netid State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
udp   UNCONN 0      0            0.0.0.0:9000      0.0.0.0:*    users:(("socat",pid=17649,fd=5))
tcp   LISTEN 0      5                  *:8080            *:*    users:(("python3",pid=17647,fd=3))
tcp   LISTEN 0      5                  *:80              *:*    users:(("python3",pid=17644,fd=3))
```

| Column | Meaning |
| --- | --- |
| Netid | Protocol |
| State | `UNCONN` for UDP: there is no connection |
| **Recv-Q** | With LISTEN: finished connections that the program has not taken yet. Otherwise: bytes that the program has not read yet |
| **Send-Q** | With LISTEN: how many may wait at most (**backlog**). Otherwise: bytes without an ACK |
| Local Address:Port | **On which address it listens.** `0.0.0.0` or `*`: on all. `127.0.0.1`: **only for this computer itself** |
| Peer Address:Port | The other side. `*`: anybody |
| Process | Program, process number, number of the open file |

**`*:22` or `[::]:22`?** On Linux, a program that listens on all IPv6 addresses normally also takes IPv4 connections (unless the program or the setting `net.ipv6.bindv6only` forbids it). `ss` shows such a socket as `*:22`. But `[::]:22` in `ss` means **only IPv6**: for IPv4, there must be a second line with `0.0.0.0:22`. (The old `netstat` writes `:::22` in both cases.)

If Recv-Q stays high, your program does not read: it is too slow or hangs. If Send-Q stays high, the other side or the line is too slow.

One connection in detail:

```console
$ sudo ip netns exec client ss -tni
State Recv-Q Send-Q Local Address:Port  Peer Address:Port
ESTAB 0      0          10.1.0.10:59384    10.2.0.10:80
	 cubic wscale:10,10 rto:202 rtt:1.479/0.739 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:10 bytes_acked:1 segs_out:2 segs_in:1 send 78323191bps lastsnd:1071 lastrcv:1072 lastack:1072 pacing_rate 156646376bps delivered:1 app_limited rcv_space:14480 rcv_ssthresh:64088 minrtt:1.479 snd_wnd:65160 rcv_wnd:64512
```

| Value | Meaning |
| --- | --- |
| `cubic` | The method against jams |
| `wscale:10,10` | Window multipliers of both sides |
| `rto:202` | Repeats after 202 ms without an ACK |
| `rtt:1.479/0.739` | Measured round trip and how much it varies, in ms. `minrtt`: the smallest |
| `mss`, `pmtu` | Data per packet; the MTU of the path. 1448 and not 1460, because each packet carries 12 bytes for a time stamp. `rcvmss`, `advmss`: what we receive, what we offered |
| `cwnd:10` | How many packets may be on the way without an ACK |
| `bytes_acked`, `segs_out`, `segs_in`, `delivered` | Counters: confirmed bytes, packets out and in, delivered packets |
| `send`, `pacing_rate` | Calculated possible speed, and how fast packets are spread |
| `lastsnd`, `lastrcv`, `lastack` | Milliseconds since the last packet |
| `app_limited` | The program has nothing more to send. So the network is not the brake |
| `rcv_space`, `rcv_ssthresh` | Values for growing the own receive window |
| `snd_wnd`, `rcv_wnd` | The windows of the other side and ours, in bytes |

On a line with losses, `retrans:0/6` appears: now / in total.

### Refused, timeout, reset

This table is worth more than any tool. Learn it by heart.

| What you see | What happened on the line | What it means |
| --- | --- | --- |
| **Connection refused**, at once | SYN out, **RST** back | The computer lives, the way works. **No program listens** on this port (or on this address), or a firewall answers with "reject" |
| **Connection timed out**, after seconds or minutes | SYN out, SYN out, SYN out... **nothing** | A firewall throws away silently, the computer is off, or the way back is missing |
| **No route to host**, after about 3 s | ARP without an answer, or ICMP "host unreachable" | The last router or you do not find the MAC address |
| **Network is unreachable**, at once | Nothing leaves | No route on your own computer |
| **Connection reset by peer** | RST in the middle | The program crashed or broke off, or a device in between cut it |

How long is a timeout? A current Linux (kernel 6.5 or newer) first repeats the SYN about once per second (`net.ipv4.tcp_syn_linear_timeouts = 4`), and then doubles the pause: 1, 1, 1, 1, 1, 2, 4, 8, 16, 32 seconds. Older and other systems double from the start: 1, 2, 4, 8, 16, 32. Both give up after about 2 minutes (`net.ipv4.tcp_syn_retries = 6`). So use your own limit: `curl -m 5`, `nc -w 3`.

### Test a port

```console
$ sudo ip netns exec client nc -vz -w 3 10.2.0.10 80
Connection to 10.2.0.10 80 port [tcp/http] succeeded!
$ sudo ip netns exec client nc -vz -w 3 10.2.0.10 81
nc: connect to 10.2.0.10 port 81 (tcp) failed: Connection refused
```

`-v` tell me what happens, `-z` only try, send nothing, `-w 3` wait at most 3 seconds. **`ping` does not test a port.** A server can answer ping while the web server is dead, and the other way round.

Many ports at once with `nmap`. **Only scan computers that belong to you or for which you have permission.**

```console
$ sudo ip netns exec client nmap -Pn -n -p 22,80,443,8080 10.2.0.10
PORT     STATE    SERVICE
22/tcp   closed   ssh
80/tcp   open     http
443/tcp  closed   https
8080/tcp filtered http-proxy
```

`-Pn` do not ping first, `-n` no names, `-p` the ports. **open**: SYN, ACK came. **closed**: RST came. **filtered**: nothing came, probably a firewall (here we had blocked 8080). SERVICE is only the usual name of this number, not a test.

### UDP

UDP adds only ports and a checksum to IP. There is no handshake, no order, no repeat, no brake. A UDP capture is short:

```console
$ sudo ip netns exec client bash -c 'echo hello | socat -t 2 - UDP:10.2.0.10:9000'
hello
```

`socat` connects two things: `-` is your input and output, `UDP:...` the target. `-t 2` waits 2 seconds for the answer.

If **no program** listens on a UDP port, the computer answers with an ICMP message:

```text
IP 10.2.0.10 > 10.1.0.10: ICMP 10.2.0.10 udp port 9999 unreachable, length 42
```

If you get **nothing at all**, you cannot know more: the packet was lost, a firewall took it, or the program got it and simply does not answer. So `nmap -sU` says `open|filtered`.

**When do we take UDP?**

| Reason | Example |
| --- | --- |
| One question, one answer | DNS, NTP, SNMP, DHCP |
| **Too late is worthless** | Phone calls, video calls, games. A repeated piece of a sentence after 300 ms helps nobody |
| To many at once | Broadcast, multicast. TCP can only do one to one |
| The program does it better itself | QUIC (HTTP/3), WireGuard |

Why only one to one? Handshake, confirmations and window belong to exactly two ends. Imagine one TCP stream to 500 screens: all 500 would have to confirm, and the slowest would hold up all others.

| | TCP | UDP |
| --- | --- | --- |
| Connection | Yes, with handshake | No |
| Lost packets | Are repeated | Are gone |
| Order | Is kept | Not guaranteed |
| Brakes | Flow and congestion control | None |
| Header | 20 to 60 bytes | 8 bytes |
| Unit | Stream of bytes | Single messages (**datagrams**) |
| Used by | HTTP/1 and 2, SSH, SMTP, databases, BGP | DNS, DHCP, voice, HTTP/3, syslog, SNMP, TFTP |

There are more protocols at this level: **SCTP** (phone networks) and **ICMP** (messages, no ports). IP writes a number for each: 1 ICMP, 6 TCP, 17 UDP, 47 GRE, 50 ESP, 51 AH, 89 OSPF. GRE is a simple tunnel ([Tunnels and overlay networks](/networking/35-tunnels-and-overlays/)), ESP and AH are the parts of the VPN IPsec ([IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/)).

### The most important ports

You need these for every exam and every firewall. The meaning of each service comes in later pages.

| Port | Service | Port | Service |
| --- | --- | --- | --- |
| 20, 21 TCP | FTP data, FTP control | 162 UDP | SNMP traps |
| 22 TCP | SSH, SFTP, SCP | 389 | LDAP |
| 23 TCP | Telnet | 443 TCP, UDP | HTTPS, HTTP/3 |
| 25 TCP | SMTP between mail servers | 445 TCP | SMB (Windows files) |
| 53 UDP, TCP | DNS | 514 UDP | Syslog |
| 67, 68 UDP | DHCP server, client | 587 TCP | SMTP for sending programs |
| 69 UDP | TFTP | 636 TCP | LDAPS |
| 80 TCP | HTTP | 993, 995 TCP | IMAPS, POP3S |
| 110 TCP | POP3 | 1433 TCP | Microsoft SQL Server |
| 123 UDP | NTP | 3306, 5432 TCP | MySQL, PostgreSQL |
| 137 to 139 | NetBIOS | 3389 TCP, UDP | RDP |
| 143 TCP | IMAP | 5060, 5061 | SIP, SIP with TLS |
| 161 UDP | SNMP questions | 179 TCP | BGP |

### SYN flood and other limits

A server must remember every half-open connection (SYN-RECV). An attacker sends thousands of SYN packets with false source addresses and never the third packet. The list becomes full, and real users cannot connect. This is a **SYN flood**.

The answer is **SYN cookies** (`net.ipv4.tcp_syncookies = 1`, default on Linux): when the list is full, the server remembers nothing. It hides the needed values inside its own sequence number. If the third packet comes, it can calculate everything back.

The two queues of a server: half-open ones (`tcp_max_syn_backlog`) and finished ones that wait for the program (the backlog, at most `net.core.somaxconn` = 4096). If the second one overflows, new users see timeouts although the server has time. `nstat -az TcpExtListenOverflows` counts them.

**Keepalive:** a silent TCP connection stays open forever. That is a problem with firewalls and NAT routers, which forget silent connections after some time. TCP can send test packets, but only after 7200 seconds, and only if the program wants it. Most programs have an own setting, for example `ServerAliveInterval 60` in SSH.

## Worked example

**Problem:** "The new application on 10.2.0.10 port 5000 does not work. Ping works. Please open the firewall."

1. **What exactly do you see?** `nc -vz -w 3 10.2.0.10 5000`: `Connection refused`, at once.
2. **Think:** refused means that an RST came. A firewall that drops would give a timeout. So the firewall is probably **not** the reason, although everybody says so.
3. **On the server:** `ss -tlnp | grep 5000` shows:

   ```text
   LISTEN 0 128 127.0.0.1:5000 0.0.0.0:* users:(("python3",pid=812,fd=3))
   ```

4. The program runs, but it listens on **127.0.0.1**: only the server itself can use it. For the network address, nobody listens, and the kernel answers with RST.
5. **Repair:** in the configuration of the program, set the listen address to `0.0.0.0` or to 10.2.0.10. Or better: put a web server with TLS in front of it.
6. **Check again** from the client: `succeeded!`.

The firewall team never had to do anything.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

```mermaid
flowchart LR
  client["client<br/>10.1.0.10"] --- r1["r1"] --- server["server 10.2.0.10<br/>TCP 80, 8080, UDP 9000"]
```

1. `sudo ./18-tcp-and-udp/setup.sh`
2. **What listens?** `on server ss -tulnp`
3. **Handshake:** in a second terminal `on client tcpdump -n -i eth0 tcp port 80`. In the first: `on client curl -s http://10.2.0.10/`. Find SYN, SYN ACK, ACK, the request, the answer, and FIN.
4. **Hold a connection open:** `on client nc 10.2.0.10 80` and type nothing. In the second terminal: `on client ss -tni` and `on server ss -tn`. Compare the two source and target columns. End with Ctrl+C.
5. **Who closed first?** `on client bash -c 'curl -s -o /dev/null http://10.2.0.10/; ss -tan'` and `on server ss -tan`. One of them shows `TIME-WAIT`.
6. **Refused:** `on client curl http://10.2.0.10:81/` and look at the capture (`tcp port 81`): `[S]`, then `[R.]`.

   ```console
   curl: (7) Failed to connect to 10.2.0.10 port 81 after 12 ms: Could not connect to server
   ```

7. **Timeout:** block a port on the router, then test.

   ```text
   on r1 nft add table ip lab
   on r1 nft add chain ip lab f '{ type filter hook forward priority 0; }'
   on r1 nft add rule ip lab f tcp dport 8080 drop
   on client nc -vz -w 3 10.2.0.10 8080
   ```

   You will learn the firewall commands later. Here it is enough to know: r1 now throws away everything for port 8080. Look at the capture (`tcp port 8080`): the same SYN again and again.
8. **UDP:** `on client bash -c 'echo hello | socat -t 2 - UDP:10.2.0.10:9000'`, and the same with port 9999 while `on client tcpdump -n -i eth0 udp or icmp` runs.
9. `sudo ./18-tcp-and-udp/teardown.sh`

## Exercises

**Recall**

1. Which five values identify a connection?
2. Name the three packets of the handshake and what each one does.
3. Which state shows a fault in your own program, and which one is normal after the end?

**Apply**

4. A packet shows `seq 1001:2461, ack 500`. How many bytes of data does it carry? Which `ack` will the other side send?
5. `win 501` and `wscale 7`. How many bytes are free?
6. In the lab: open two connections at once with `nc` and show with `ss -tn` that only the source port is different.

**Troubleshoot**

7. `ss -tlnp` shows Recv-Q 129 and Send-Q 128 for your web server. What does it mean?
8. A connection to a database works for hours, but it hangs every morning at the first query. Between the two is a firewall. What is your idea?
9. `ss -tan state syn-sent` shows 40 lines to the same address. What do you check?

**Design**

10. TCP or UDP: a temperature sensor that sends a value every second; a bank transfer; a multiplayer game?
11. A client opens 1000 short connections per second to one API. What goes wrong and what do you change?
12. You write a small protocol over TCP: messages with different lengths. How does the receiver know where one ends?

<details>
<summary>Solutions</summary>

1. Protocol, source address, source port, destination address, destination port.
2. SYN: I want to start, my number is x. SYN, ACK: OK, my number is y, I have yours. ACK: I have yours too.
3. CLOSE-WAIT: the program does not close. TIME-WAIT: normal on the side that closed first.
4. 1460 bytes (2461 − 1001). The answer is `ack 2461`.
5. 501 × 2⁷ = 501 × 128 = 64128 bytes.
6. Two terminals with `on client nc 10.2.0.10 80`, then `on client ss -tn`: twice 10.1.0.10 to 10.2.0.10:80, but different source ports.
7. More finished connections wait than allowed. The program does not take them: it hangs, is overloaded, or has too few workers.
8. The firewall forgets the silent connection in the night. Both ends still believe in it. The query goes into nothing. Solution: keepalive in the database client (shorter than the time limit of the firewall), or test connections before use.
9. No answer to the SYN: is the target on (`ping`, ARP), firewall on the way, does the target have a route back? A capture at the target shows if the SYN arrives at all.
10. Sensor: UDP is enough, a new value comes soon. Bank: TCP, nothing may be missing. Game: UDP for positions, TCP for chat and purchases.
11. The source ports run out because of TIME-WAIT, and each connection costs a round trip. Keep connections open and use them again (HTTP keep-alive, a connection pool).
12. With a length in front of each message, or an end sign such as a line end. TCP does not keep the borders.

</details>

## Break-fix scenario

Time limit: 10 minutes. Run `setup.sh`, then `sudo ./18-tcp-and-udp/break.sh`.

**What the users report:** three messages about the server 10.2.0.10: "The web page (80) does not work", "the admin page (8080) does not work", "the echo service (UDP 9000) does not work". The admin says: "It is surely the same fault."

For each one, say first from the client what the reason is. Only then look at the server or the router.

<details>
<summary>Solution</summary>

1. `on client nc -vz -w 3 10.2.0.10 80`: `Connection refused`. An RST came, so nobody listens on this address. `on server ss -tuln`:

   ```console
   Netid State  Recv-Q Send-Q Local Address:Port Peer Address:Port
   tcp   LISTEN 0      5          127.0.0.1:80        0.0.0.0:*
   tcp   LISTEN 0      5                  *:8080            *:*
   ```

   Port 80 listens only on 127.0.0.1. The program must be started with the right address. In the lab: first look at numbers 2 and 3, because this repairs all three. Then `sudo ./18-tcp-and-udp/teardown.sh`, and after it `sudo ./18-tcp-and-udp/setup.sh` builds everything new, also the echo service of number 3.
2. `on client nc -vz -w 3 10.2.0.10 8080`: timed out. The server listens on `*:8080` (above). So something in between throws away. `on r1 nft list ruleset` shows `tcp dport 8080 drop`. Repair: `on r1 nft flush ruleset`.
3. UDP 9000: capture with `on client tcpdump -n -i eth0 udp or icmp` and send again. There comes `ICMP 10.2.0.10 udp port 9000 unreachable`. So the server got it, but nobody listens. In the `ss` list, the UDP line is missing: the service is stopped.

Three messages, three reasons: wrong listen address, firewall, service off. All three were visible from the client in a few seconds.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You see `Connection refused` at once. What does it mean?
- A firewall throws the packets away silently
+ The computer answered, but nobody listens on this port
- The computer is switched off
! An RST came back. Dropping would give a timeout.

? Which flags does the second packet of the handshake have?
- SYN
+ SYN and ACK
- ACK and FIN
! The server confirms and sends its own number.

? What is the biggest port number?
= 65535
! 16 bits: 0 to 65535.

? A packet has `seq 1:101`. Which acknowledgement number confirms it?
= 101
! It names the next byte that is expected.

? Many sockets stay in CLOSE-WAIT. Who is the reason?
- The firewall
- The other computer
+ The own program, which does not close the connection
! The other side has already closed.

? Which protocol fits a phone call best?
+ UDP
- TCP
- ICMP
! A repeated packet would come too late.

? `ss -tln` shows `127.0.0.1:5432`. Who can connect?
- Everybody in the network
+ Only programs on the same computer
- Nobody
! 127.0.0.1 is the computer itself.

? Which header is 8 bytes long?
~ udp
! Ports, length, checksum.

? What does a window of 0 say?
- The network is full
+ The receiver has no space, its program reads too slowly
- The connection is closed
! The sender must wait.

? Which command shows listening TCP ports with their programs? Type the command with its options in one group, for example `ss -xyz`.
~ ss -tlnp
~ ss -ltnp
~ ss -tnlp
~ ss -lntp
~ ss -plnt
~ ss -nltp
~ ss -tlpn
~ ss -ntlp
! t for TCP, l for listening, n for numbers, p for programs.
```

## Common mistakes

- **"Ping works, so the server works."** Ping tests layer 3. Test the port.
- **Asking for a firewall change after `Connection refused`.** First look if the program listens, and on which address.
- **Opening only TCP or only UDP.** DNS and HTTPS need both.
- **"TIME-WAIT is a fault."** It is a protection. Do not switch it off with strange kernel options from the internet.
- **Waiting two minutes for each test.** Set a time limit.
- **Believing in messages over TCP.** It is a stream of bytes.

## In production

- **Containers and Kubernetes:** programs that listen on 127.0.0.1 inside a container are not reachable, even with a published port. It is the most common first mistake.
- **Health checks** of load balancers often only test the handshake. A program can accept connections and still give errors. Test a real page.
- **Cloud firewalls** (security groups) drop silently. So in clouds, a timeout is almost always a rule.
- **Idle limits:** cloud load balancers and NAT gateways forget silent connections after about 60 to 350 seconds. Set keepalive shorter than that.

## Oral questions

1. *What happens between typing a command and the first byte of data over TCP?* Strong answer: source port, SYN, SYN ACK, ACK, numbers, options, one round trip. ([The handshake](#the-handshake-packet-by-packet))
2. *Refused and timed out: what is the difference on the line?* Strong answer: RST against silence, list of reasons for each. ([Refused, timeout, reset](#refused-timeout-reset))
3. *How does TCP guarantee that everything arrives?* Strong answer: numbers, ACK, repeat by time or by duplicate ACK and SACK, order, checksum. ([Data](#data-and-how-a-loss-is-repaired))
4. *What do you conclude from many TIME-WAIT, and from many CLOSE-WAIT?* Strong answer: who closed first, normal and port limit; a fault in the program. ([The states](#the-states))
5. *Why do DNS and video use UDP?* Strong answer: no handshake, one question; too late is worthless; the price is that the program must handle losses. ([UDP](#udp))

## Cheat sheet

| Task | Command |
| --- | --- |
| What listens? | `sudo ss -tulnp` |
| All TCP connections | `ss -tan` |
| Only one state | `ss -tan state established` |
| Inner values | `ss -tni` |
| Test a TCP port | `nc -vz -w 3 HOST PORT` |
| Count repeats | `nstat -az TcpRetransSegs` |
| Only SYN packets | `tcpdump -n 'tcp[tcpflags] & tcp-syn != 0'` |
| Only RST packets | `tcpdump -n 'tcp[tcpflags] & tcp-rst != 0'` |

| Fact | Value |
| --- | --- |
| TCP header, UDP header | 20 to 60 bytes, 8 bytes |
| MSS with MTU 1500 | 1460 (IPv4), 1440 (IPv6) |
| Source ports on Linux | 32768 to 60999 |
| TIME-WAIT | 60 s |
| IP protocol numbers | ICMP 1, TCP 6, UDP 17 |

## Primary sources

- [RFC 9293: TCP](https://www.rfc-editor.org/rfc/rfc9293), [RFC 768: UDP](https://www.rfc-editor.org/rfc/rfc768), [RFC 6298: the timer for repeats](https://www.rfc-editor.org/rfc/rfc6298)
- [IANA: list of ports](https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.xhtml)
- [ss(8)](https://man7.org/linux/man-pages/man8/ss.8.html), [tcp(7)](https://man7.org/linux/man-pages/man7/tcp.7.html), [Kernel: IP sysctls](https://docs.kernel.org/networking/ip-sysctl.html)

```next
You can explain why a call breaks up and a photo does not, and you can read "refused" and "timeout" like an expert.
Everything needs an address, but you never type one into your phone. There is a riddle in it: to ask for an address, the phone must send a message. But how can it send a message if it has no address yet?
/networking/20-dhcp/ | DHCP
```
