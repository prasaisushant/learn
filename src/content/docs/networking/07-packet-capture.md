---
title: "Packet capture: tcpdump and Wireshark"
description: Record what is really on the wire, filter it, read it line by line, and use it as proof.
sidebar:
  label: Packet capture
  order: 6
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, tcpdump 4.99, tshark (Wireshark) 4.6.*

```story
"The card reader sends everything," says the bank. "Nothing arrives," says the payment company. Both are sure. Mira stands between them, and the queue at the counter grows.
There is a way to end every such discussion in one minute: **look into the cable.**
```

```guess
? Can you see what other programs on your own computer send through the network?
- No, that is secret
+ Yes, every single packet
- Only with expensive equipment
! One free program is enough. You see every packet that passes your network card, with sender, receiver and time. If it is encrypted, you see the envelope but not the letter.
```

## The basics first

### A camera at the door

A program that shows the packets is called a **packet sniffer** or **packet capture** tool. There are two famous ones:

```cards
list | tcpdump | Works in the terminal. On nearly every server. One line for each packet.
chart | Wireshark | Has windows, colours and a mouse. Good for reading slowly.
```

Both only **watch**. They change nothing, and the packets travel on as before.

### Read one line

Here is one line from tcpdump. It looks terrible. But it says only six things:

```boxes
title 10:14:03 IP 192.168.1.11.47336 > 203.0.113.10.443: Flags [S]
row
seg 10:14:03 | when | gray | 1
seg 192.168.1.11 | who sends | blue | 1.4
seg .47336 | from which port | purple | 1
seg 203.0.113.10 | to whom | orange | 1.4
seg .443 | to which port | purple | 0.7
row
seg Flags [S] | what: "Hello, can we talk?" | green
```

**The trap for beginners:** the port is glued to the address with a dot. `203.0.113.10.443` is not an address with five parts. It is the address `203.0.113.10` and the port `443`.

The `>` is an arrow: from left to right.

### The three pictures you will see most

Before two programs exchange data with TCP, they greet each other. In the picture: `[S]` means "Hello?" (S for SYN), `[S.]` means "Hello, I hear you", and `[R.]` means "Go away" (R for reset). With only this, you can already read most faults:

```scene
title What the camera shows, and what it means
a laptop 5,0.5 "Client"
b server 95,0.5 "Server"
a -- b
step **Healthy.** "Hello?" and "Hello, I hear you." The way is good, and the program is there. | a>b "[S] Hello?" ; b>a "[S.] I hear you" green | hi a,b
step **Silence.** "Hello?" "Hello?" "Hello?" No answer. Something on the way swallows the packets, often a firewall. | a>b "[S] Hello?" orange | hi a
step **Refused.** "Hello?" "Go away!" The computer is there, but no program waits at this port. | a>b "[S] Hello?" ; b>a "[R.] Go away" red | hi b
```

```guess
? You see "Hello?" three times and never an answer. What do you know for sure?
- The server is switched off
+ The question left your side, and no answer came back to you
- Your cable is broken
! Do not say more than the camera shows. Perhaps the question never arrived. Perhaps the answer got lost on the way back. Only a **second camera** on the other side can decide it.
```

### Two cameras end every discussion

This is the answer for Mira, the bank and the payment company:

```boxes
title Put one camera at each end
row Camera 1 sees it leave, camera 2 does not see it arrive
seg Lost on the way | ask the network people | red
row Camera 2 sees it arrive, but no answer leaves
seg The server is silent | ask the server people | orange
row The answer arrives, but the user sees an error
seg The program does not understand it | ask the programmer | purple
```

No more opinions. The packets are the proof.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Wi-Fi](/networking/08-wifi/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

The application team says: "The network loses our requests." The network team says: "The network is fine." Both believe it. This can go on for weeks.

A packet capture ends it in ten minutes. It shows that the request **did** arrive at 10:03:07.221, and that the server needed 9 seconds for its first answer. Nobody has to believe anything any more. The capture is the only witness who was there.

## Objectives

After this page you can:

- decide where to capture, and record only what you need
- read a DNS question, a TCP handshake and an HTTP request in `tcpdump`
- write capture filters for hosts, ports, protocols and flags
- open a file in Wireshark or `tshark`, use display filters, and follow a connection
- recognize the four typical patterns: works, refused, dropped, slow
- capture on a switch port with a mirror port or a tap

## Prerequisites

- [Layers](/networking/02-layers/)
- [Ethernet, switches and ARP](/networking/06-ethernet-and-arp/)

## Mental model

A capture is a security camera at **one door**. It shows who came through this door, and when. It does not show what happened before or behind it. If somebody left house A and never arrived at house B, you need a camera at both doors.

```mermaid
flowchart LR
  C["Client"] -->|"door 1:<br/>did it leave?"| N["Network"] -->|"door 2:<br/>did it arrive?"| S["Server"]
```

Two cameras divide the world into three parts: the client, the network, the server. One look tells you which part is guilty.

## In depth

### Capture filter and display filter

There are two moments to filter, with **two different languages**. Beginners always mix them up.

| | **Capture filter** | **Display filter** |
| --- | --- | --- |
| When | Before recording. What it excludes is gone for ever | After recording. Everything is still there |
| Used in | `tcpdump`, and the start screen of Wireshark | The green field in Wireshark, `tshark -Y` |
| Example | `host 10.7.2.2 and port 80` | `ip.addr == 10.7.2.2 && tcp.port == 80` |

The rule: capture a little too much, then filter while looking.

### tcpdump: options

```bash
sudo tcpdump -i eth0 -nn -c 100 -w /tmp/web.pcap 'port 80'
```

| Option | Meaning |
| --- | --- |
| `-i eth0` | The card. `-i any` takes all of them. `tcpdump -D` lists them |
| `-n`, `-nn` | No names for addresses, and no names for ports. Always use it: otherwise tcpdump itself asks DNS and changes the picture |
| `-c 100` | Stop after 100 packets |
| `-w FILE`, `-r FILE` | Write to a file, read from a file. The file format is **pcap** |
| `-e` | Show the Ethernet header (MAC addresses) |
| `-v`, `-vv`, `-vvv` | More and more details |
| `-A` | The content as text. `-X`: as hexadecimal and text |
| `-s 96` | Take only the first 96 bytes of each packet: the headers without the private content. `-s 0` means the whole packet, which is also the normal setting |
| `-t`, `-ttt` | No time / the time since the previous packet |
| `-C 100 -W 10` | Begin a new file after 100 megabytes, and keep 10 files. So a long recording cannot fill the disk |

### Filters for tcpdump

| Filter | Fits |
| --- | --- |
| `host 10.7.2.2` | From or to this address |
| `src host A`, `dst host B` | Only one direction |
| `net 10.7.0.0/16` | A whole network |
| `port 53`, `portrange 8000-8100` | Ports, TCP or UDP |
| `tcp`, `udp`, `icmp`, `arp`, `ip6` | A protocol |
| `and`, `or`, `not`, `( )` | Combine. Put the whole filter in single quotes because of the brackets |
| `vlan 10` | Frames with this VLAN tag |
| `'tcp[tcpflags] & tcp-syn != 0'` | Only packets with the SYN flag: beginnings of connections |
| `'tcp[tcpflags] & (tcp-syn\|tcp-ack) == tcp-syn'` | Only the **first** packet of each connection: SYN set, ACK not set. The line above also shows the answers (SYN and ACK) |
| `'tcp[tcpflags] & tcp-rst != 0'` | Hard ends |
| `greater 1000`, `less 100` | Length of the packet |

**Why does `host 10.1.0.5` sometimes find nothing on a trunk?** The filter looks for the address at a fixed place in the frame. If the VLAN tag is inside the recorded frame, for example in a saved file, it moves everything after it 4 bytes back, and the filter looks at the wrong place. `vlan 10 and host 10.1.0.5` tells tcpdump to look 4 bytes further. In a live capture on Linux, the kernel usually keeps the tag beside the packet, and `host` alone works, too.

**Trap:** in a capture filter, `and` and `or` have the same rank and are read from left to right. `host A or host B and port 80` means "(A or B) and port 80". Always write brackets when you mix them.

If you work over SSH, always add `and not port 22`. Otherwise every line on your screen creates new packets, which create new lines.

### Read a complete web request

A client asks for `http://web.lab.test/`. This is everything that happens on its cable. We have cut the `options` at some lines. The numbers at the left are ours:

```text
 1  06:59:22.435535 ARP, Request who-has 10.7.1.1 tell 10.7.1.2, length 28
 2  06:59:22.439835 ARP, Reply 10.7.1.1 is-at 02:00:00:00:00:02, length 28
 3  06:59:22.443550 IP 10.7.1.2.58964 > 10.7.2.2.53: 16153+ A? web.lab.test. (30)
 4  06:59:22.448561 IP 10.7.1.2.58964 > 10.7.2.2.53: 25493+ AAAA? web.lab.test. (30)
 5  06:59:22.456499 IP 10.7.2.2.53 > 10.7.1.2.58964: 16153* 1/0/0 A 10.7.2.2 (46)
 6  06:59:22.458753 IP 10.7.2.2.53 > 10.7.1.2.58964: 25493 Refused 0/0/0 (30)
 7  06:59:22.472092 IP 10.7.1.2.47836 > 10.7.2.2.80: Flags [S], seq 1543649173, win 64240, options [mss 1460,sackOK,TS val 2763866628 ecr 0,nop,wscale 10], length 0
 8  06:59:22.475750 IP 10.7.2.2.80 > 10.7.1.2.47836: Flags [S.], seq 3456348075, ack 1543649174, win 65160, options [...], length 0
 9  06:59:22.478002 IP 10.7.1.2.47836 > 10.7.2.2.80: Flags [.], ack 1, win 63, length 0
10  06:59:22.486864 IP 10.7.1.2.47836 > 10.7.2.2.80: Flags [P.], seq 1:77, ack 1, win 63, length 76: HTTP: GET / HTTP/1.1
11  06:59:22.488103 IP 10.7.2.2.80 > 10.7.1.2.47836: Flags [.], ack 77, win 64, length 0
12  06:59:22.655433 IP 10.7.2.2.80 > 10.7.1.2.47836: Flags [P.], seq 1:186, ack 77, win 64, length 185: HTTP: HTTP/1.0 200 OK
13  06:59:22.655781 IP 10.7.1.2.47836 > 10.7.2.2.80: Flags [.], ack 186, win 63, length 0
14  06:59:22.659904 IP 10.7.2.2.80 > 10.7.1.2.47836: Flags [P.], seq 186:204, ack 77, win 64, length 18: HTTP
15  06:59:22.660116 IP 10.7.1.2.47836 > 10.7.2.2.80: Flags [.], ack 204, win 63, length 0
16  06:59:22.664075 IP 10.7.1.2.47836 > 10.7.2.2.80: Flags [F.], seq 77, ack 204, win 63, length 0
17  06:59:22.664410 IP 10.7.2.2.80 > 10.7.1.2.47836: Flags [F.], seq 204, ack 77, win 64, length 0
18  06:59:22.664957 IP 10.7.1.2.47836 > 10.7.2.2.80: Flags [.], ack 205, win 63, length 0
19  06:59:22.665015 IP 10.7.2.2.80 > 10.7.1.2.47836: Flags [.], ack 78, win 64, length 0
```

As a story:

- **1-2, ARP:** "Who is my gateway?" The DNS server is in another network, so the client needs the MAC address of the router.
- **3-6, DNS:** "What is the IPv4 address (`A`) of web.lab.test? And the IPv6 address (`AAAA`)?" The answer to the first is 10.7.2.2. The second is refused by our small server, and this does no harm.
- **7-9, TCP handshake:** "Can we talk?" "Yes, can you hear me?" "Yes."
- **10:** the request, 76 bytes. **11:** "I have it."
- **12-15:** the answer in two parts, each one confirmed.
- **16-19:** both say goodbye.

Now the details, field by field.

**An ordinary line** is: time, `IP`, sender, `>`, receiver, then the description. The **last** number behind the point is the port: `10.7.1.2.58964` is the address 10.7.1.2, port 58964.

**DNS lines:**

| Part | Meaning |
| --- | --- |
| `16153` | The number of the question. The answer carries the same number |
| `+` | "Please find it for me" (recursion desired) |
| `A? web.lab.test.` | The question: type and name |
| `*` | The answering server is responsible for this name (authoritative) |
| `1/0/0` | Number of answers, of responsible servers, and of additional records |
| `(30)` | Length in bytes |

**TCP lines:**

| Part | Meaning |
| --- | --- |
| `Flags [S]` | `S` SYN: begin. `.` ACK: confirmation. `P` PSH: give it to the program now. `F` FIN: finished. `R` RST: hard end. `[S.]` is SYN and ACK together |
| `seq 1543649173` | Number of the first byte. It begins at a random value. From line 9 on, tcpdump counts from 1, which is easier |
| `seq 1:77` | The bytes 1 to 76 are in this packet |
| `ack 77` | "I have everything before byte 77" |
| `win 63` | Free space of the receiver. Multiply by 2 to the power of `wscale`: 63 × 1024 = 64512 bytes |
| `mss 1460` | The largest segment that I can take |
| `sackOK` | I can confirm single pieces after a loss |
| `TS val ... ecr ...` | Timestamps to measure the round-trip time |
| `nop` | A filler without meaning |
| `length 76` | Bytes of the application. `length 0` carries no content |

**Two exceptions** that look like faults:

- **SYN and FIN count as one byte** in the numbering, although their length is 0. So the answer to a FIN with `seq 204` is `ack 205`.
- The window in the SYN and SYN-ACK is **never** multiplied. The factor `wscale` is only agreed there, and it is valid afterwards.

**Now the most valuable column: the time.** Compare neighbouring lines:

| Between | Time | Means |
| --- | --- | --- |
| 3 and 5 | 13 ms | DNS answered |
| 7 and 8 | 3.7 ms | One trip to the server and back: **the network** |
| 11 and 12 | **167 ms** | The server had the request and was **thinking** |
| 12 and 15 | 5 ms | The transfer |

If a user says "slow", this table says who is guilty. Here, it is the server and not the network.

### The four patterns

| Pattern in the capture | Meaning | Look at |
| --- | --- | --- |
| `S`, `S.`, `.`, then data | It works | |
| `S`, then at once `R.` | **Refused.** The host is there, and nobody listens on the port (or a firewall rejects) | The service |
| `S`, `S`, `S` ... without an answer | **Dropped.** A firewall, or no way there or back | Capture at the other door |
| Everything normal, but large gaps before the answer | **Slow server** | The application |

A closed port, as it looks on the wire:

```console
06:59:23.172955 IP 10.7.1.2.34876 > 10.7.2.2.81: Flags [S], seq 2882260061, win 64240, options [...], length 0
06:59:23.174160 IP 10.7.2.2.81 > 10.7.1.2.34876: Flags [R.], seq 0, ack 2882260062, win 0, length 0
```

And a firewall that drops the SYN. This was recorded **on the server**:

```console
06:59:36.930974 IP 10.7.1.2.57882 > 10.7.2.2.80: Flags [S], seq 3883510669, win 64240, options [...], length 0
06:59:37.973981 IP 10.7.1.2.57882 > 10.7.2.2.80: Flags [S], seq 3883510669, win 64240, options [...], length 0
06:59:38.997690 IP 10.7.1.2.57882 > 10.7.2.2.80: Flags [S], seq 3883510669, win 64240, options [...], length 0
```

The same `seq` each time: it is the same packet, repeated every second. It **arrives**, and the server says nothing. So the network is innocent, and the firewall on the server is guilty. This works because tcpdump on Linux sees incoming packets **before** the firewall, and outgoing packets **after** it.

### Wireshark

Wireshark is the program with windows. It runs on Windows, macOS and Linux, and understands more than 3000 protocols. The usual way: record on the server with `tcpdump -w`, copy the file to your laptop with `scp`, and open it there.

**Look into a far server with your own Wireshark:** `ssh admin@server "sudo tcpdump -U -n -i eth0 -w - not port 22" | wireshark -k -i -`. On the server, tcpdump writes the packets to the output (`-w -`), each one at once (`-U`), without the SSH connection itself (`not port 22`). On your side, Wireshark reads them from there (`-i -`) and starts immediately (`-k`). `sudo` must not ask for a password for this.

It has three parts:

1. **The list of packets.** The colours help: black with red text is trouble (repeats, losses), light green is HTTP, light blue is DNS.
2. **The details** of the chosen packet, layer by layer. You can open each one. This is the OSI model, live.
3. **The raw bytes.** Click on a field, and its bytes are marked.

| Function | Where | For |
| --- | --- | --- |
| **Follow stream** | Right-click, Follow, TCP stream | The whole conversation as text |
| **Conversations** | Statistics | Who talked to whom, how much |
| **Protocol hierarchy** | Statistics | Which protocols are there at all? |
| **IO graph** | Statistics | Traffic over time |
| **Expert information** | Analyze | A list of everything that looks strange |
| **Time since previous** | View, Time display format | Find gaps |

**Display filters:**

| Filter | Shows |
| --- | --- |
| `ip.addr == 10.7.2.2` | This address, both directions |
| `tcp.port == 443` | This port |
| `dns`, `http`, `tls`, `arp` | A protocol |
| `http.response.code >= 500` | Server errors |
| `dns.flags.rcode != 0` | Failed DNS answers |
| `tcp.analysis.retransmission` | Repeated packets: losses |
| `tcp.flags.syn == 1 && tcp.flags.ack == 0` | All attempts to connect |
| `tcp.flags.reset == 1` | Hard ends: "refused" or cut |
| `tcp.stream eq 3` | Only connection number 3 |
| `frame.time_delta > 1` | Packets after a gap of more than a second |
| `!(arp or dns)` | Everything except these |

**Only one direction?** `ip.src == 10.7.2.2` shows what this address **sends**, and `ip.dst == 10.7.2.2` what is sent **to** it.

**You do not know the name of a field?** Click the field in the middle window. The status bar at the bottom shows its name, for example `tcp.flags.reset`. A right click and "Apply as filter" writes the filter for you.

`&&` is and, `||` is or, `!` is not.

### tshark: Wireshark without windows

`tshark` does the same in the terminal: `sudo apt install tshark`. Answer "No" when it asks whether normal users may capture.

**A trap on Ubuntu 26.04:** `tshark -r FILE` says `You don't have permission to read the file`, even as root. A protection profile of the system (AppArmor) forbids the program to open your files. Give it the content through standard input instead. `-r -` means "read from there", and `< FILE` sends the file:

```console
$ tshark -r - < web.pcap
    1   0.000000 02:00:00:00:00:01 → Broadcast    ARP 42 Who has 10.7.1.1? Tell 10.7.1.2
    2   0.003952 02:00:00:00:00:02 → 02:00:00:00:00:01 ARP 42 10.7.1.1 is at 02:00:00:00:00:02
    3   0.005481     10.7.1.2 → 10.7.2.2     DNS 72 Standard query 0x4a80 A web.lab.test
...
   10   0.052055     10.7.1.2 → 10.7.2.2     HTTP 142 GET / HTTP/1.1
```

The columns are: number, seconds since the start, sender, receiver, protocol, length of the frame, description.

Three more commands that are worth knowing:

```console
$ tshark -r - -Y http.request -T fields -e ip.src -e http.host -e http.request.uri < web.pcap
10.7.1.2	web.lab.test	/
$ tshark -r - -q -z conv,tcp < web.pcap
TCP Conversations
                                         |       <-      | |       ->      | |     Total     |    Relative    |   Duration   |
                                         | Frames  Bytes | | Frames  Bytes | | Frames  Bytes |      Start     |              |
10.7.1.2:33412  <-> 10.7.2.2:80               6 607 bytes       6 480 bytes      12 1087 bytes     0.032157000         0.1222
$ tshark -r - -q -z follow,tcp,ascii,0 < web.pcap
Node 0: 10.7.1.2:33412
Node 1: 10.7.2.2:80
76
GET / HTTP/1.1
Host: web.lab.test
User-Agent: curl/8.18.0
Accept: */*

	185
HTTP/1.0 200 OK
Server: SimpleHTTP/0.6 Python/3.14.4
...
```

| Part | Meaning |
| --- | --- |
| `-Y FILTER` | Display filter |
| `-T fields -e NAME` | Print only these fields, separated by a tab. Good for scripts |
| `-q` | Do not print the single packets |
| `-z conv,tcp` | Statistics: all TCP conversations. In both directions the number of frames and bytes, when it began, and how many seconds it lasted |
| `-z follow,tcp,ascii,0` | The content of connection number 0 as text. `76` and `185` are the lengths of the parts |

**With encryption, you see less.** In HTTPS, the capture shows addresses, ports, times, sizes and usually the name of the server, but not the pages. [TLS](/networking/27-tls/) shows how to decrypt your **own** test traffic.

### Where do you put the camera?

```guess
? You sit on a switch and want to see the packets between two **other** computers. What do you see?
- All of them
+ Nearly nothing, because the switch sends them directly to each other
! You remember the switch: it sends only to the right socket. To see more, you need a special setting on the switch, or a camera on one of the two computers.
```

On a switch, each port gets only its own traffic. If you cannot capture on the client or the server, there are two ways:

| Method | How | Good | Bad |
| --- | --- | --- | --- |
| **Mirror port** (SPAN) | The switch copies all frames of one port to another one, where your laptop listens | Free, no interruption | If there is too much traffic, copies are lost |
| **Network tap** | A box in the cable copies everything | Complete, also broken frames | You must unplug the cable once |

**Three limits of a mirror port:**

- **Too much for one cable.** A port with 1 Gbit/s can receive 1 Gbit/s and send 1 Gbit/s at the same time. Both together are 2 Gbit/s, and your laptop port takes only 1. Copy only one direction, use a filter or a faster port, or take a TAP.
- **No damaged frames.** The switch throws away frames with a bad checksum before it copies.
- **Not everything is original.** VLAN tags and control frames of the switches may be missing, and the times are not exact.

**How do you see that copies are missing?** On the switch, `Total output drops` grows at the destination port. In Wireshark stands `ACKed unseen segment`: somebody confirms a packet that was never recorded. The connection is healthy. Only your recording has holes.

**Everything appears twice?** If you copy a whole VLAN, or many ports in both directions, each packet is copied when it enters **and** when it leaves. Wireshark then shows false `Retransmission`. The sign: the same IP ID, only microseconds apart. Copy only one direction (`rx`), or clean the file with `editcap -d in.pcap out.pcap` (`-d` = remove duplicates).

On a Cisco switch, this copies port 1 to port 24 (in both directions):

```text
monitor session 1 source interface GigabitEthernet1/0/1 both
monitor session 1 destination interface GigabitEthernet1/0/24
```

`show monitor session 1` checks it. `RSPAN` sends the copy through a VLAN to another switch, and `ERSPAN` through a tunnel across routers.

**The VLAN tags are missing in the copy?** A Catalyst switch normally removes them. This keeps them: `monitor session 1 destination interface GigabitEthernet1/0/24 encapsulation replicate`.

A router or switch with IOS XE can also record by itself (**embedded packet capture**, not run by us):

```text
monitor capture CAP interface gi1/0/3 both
monitor capture CAP match ipv4 any any
monitor capture CAP start
monitor capture CAP stop
monitor capture CAP export flash:cap.pcap
```

`CAP` is a name that you choose, `both` means both directions, `match` is the filter. `flash:` is the storage inside the device. Then copy the file with SCP (copying files over SSH) and open it in Wireshark.

**Only one computer, and look at once:** `monitor capture CAP match ipv4 host 10.1.1.9 any` records only what this address **sends**. For the answers, too, write an access list with two lines, `permit ip host 10.1.1.9 any` and `permit ip any host 10.1.1.9`, and use `monitor capture CAP access-list NAME` as the filter. `show monitor capture CAP buffer brief` shows one line per packet on the device itself.

A card normally takes only frames for its own MAC address. For listening, it is switched to **promiscuous mode**: take everything. tcpdump does this itself.

**And Wi-Fi?** Promiscuous mode is not enough there. In normal mode (**managed**), the card gives you only your own traffic, already dressed up as Ethernet. To see what is really in the air (repeats, signal strength, frames of others, and beacons, the regular "here I am" of each access point), the card must go into **monitor mode**: it belongs to no network and only listens, on **one** channel (one part of the radio band, see the next page, [Wi-Fi](/networking/08-wifi/)). Not every card and driver can do it. A mirror port at the switch does not help here: a cable carries no radio frames.

**Two cameras, one packet.** Sometimes you capture at both ends at the same time, to see where a packet gets lost. How do you find the same packet in both files? By the **sequence number** of TCP, or by the number in the field *Identification* of the IP header. Both stay the same on the way. For times, both clocks must be right ([NTP](/networking/24-monitoring/#time-ntp)). If they were not: take the handshake in both files as the common zero point.

Then read the two files like two witnesses:

| At the receiver you see | So the guilty one is |
| --- | --- |
| The packet never arrives | The way there |
| The packet arrives, and no confirmation (ACK) leaves, or very late | **The computer itself**: card, firewall, program. The network is innocent |
| The confirmation leaves, but the sender never gets it | The way back |

Say the last row in a full sentence, because it is the proof that the network team needs: "The question arrived at the server at 10:00:01, and the server sent nothing back. So the fault is **in the server**, not in the network."

### Is it allowed?

Captures contain other people's words: passwords in old protocols, mails, names. Ask for permission, record as little as possible (`-s 96`, exact filters), protect the file, and delete it afterwards. In many countries, listening without permission is a crime, also at work.

**"You don't have permission to capture on that device":** recording shows the traffic of **all** users and programs, so the system asks for more rights. Use `sudo`, or let the administrator put you into the group that may capture (`wireshark` on Ubuntu).

### Traps

- **"I see nothing."** Wrong card, wrong filter, or VLAN tags. Try `-i any` and then only `host X`.
- **Packets of 20 000 bytes on an Ethernet cable?** The card cuts and joins packets for the CPU (**offload**). tcpdump sees sent packets **before** they are cut, and received ones **after** they are joined. See [TCP performance](/networking/19-tcp-performance/).
- **`incorrect checksum` on sent packets:** the card calculates the checksum later. This is normal.
- **`packets dropped by kernel`** at the end is not 0: the recording has holes. Use `-w` instead of printing, and a tighter filter.

## Worked example

**Problem:** "Since the change last night, the shop cannot reach the payment server 10.7.2.2 on port 80. The firewall team says that everything is open."

1. On the **client**: `sudo tcpdump -nn -i eth0 host 10.7.2.2 and port 80`, and one test with `curl`. We see `[S]` four times and no answer. So: dropped somewhere, or the way back is missing.
2. On the **server**, the same command at the same time. The `[S]` packets **arrive**. So the whole way there is fine, and the network firewall is innocent.
3. Does an answer leave the server? No `[S.]` at all. If there were answers that do not reach the client, the way back would be broken. But there is none.
4. So the server itself is silent. `ss -tln` shows the service on `*:80`. What remains is the host firewall: `sudo nft list ruleset` (`nft` shows and changes the firewall rules of Linux, see [Firewalls](/linux/13-firewalls/)) shows a rule from last night: `tcp dport 80 tcp flags syn drop`.

Three captures, four steps, no opinions.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. Extra package: `sudo apt install tshark`.

1. `sudo ./07-packet-capture/setup.sh`
2. Second terminal: `on client tcpdump -nn -i eth0`
3. First terminal: `on client curl -s http://web.lab.test/`. Expected: `hello from server`. Find in the capture: ARP, two DNS questions, handshake, request, answer, goodbye.
4. `on client nc -vz -w 1 10.7.2.2 81`. Find the `[S]` and the `[R.]`.
5. **Record into a file:** stop tcpdump with Ctrl+C, and start `on client tcpdump -i eth0 -w /tmp/web.pcap`. Run `curl` again, and stop. tcpdump prints how many packets it captured.
6. Read it: `tcpdump -nn -ttt -r /tmp/web.pcap`. With `-ttt`, the first column is the time **since the previous packet**. Which gap is the largest? Expected: the one before `HTTP/1.0 200 OK`.
7. Read it as Wireshark does: `tshark -r - < /tmp/web.pcap`, and then `tshark -r - -q -z follow,tcp,ascii,0 < /tmp/web.pcap`.
8. If you have Wireshark on your own computer, copy the file there and open it.
9. `sudo ./07-packet-capture/teardown.sh`

## Exercises

**Recall**

1. What is the difference between a capture filter and a display filter?
2. What do `[S]`, `[S.]`, `[R.]` and `[F.]` mean?
3. Why do you always use `-nn`?

**Apply**

4. Write a tcpdump command: only DNS of the host 10.7.1.2, 20 packets, into the file `/tmp/dns.pcap`.
5. Write the display filter for: all failed attempts to connect to port 443 that were answered with a reset.
6. You must record for a whole night, without filling the disk. Which options?

**Troubleshoot**

7. On the client you see `[S]` and `[S.]`, and then `[S.]` again and again. What is lost?
8. In the capture of the server, a request arrives at 10:00:01.000, and its answer leaves at 10:00:04.500. The user waits 3.6 seconds. Who is guilty?
9. `tcpdump -i eth0 port 80` shows nothing, but the website works. Name two reasons.

**Design**

10. A phone system has bad sound between 14:00 and 15:00. Where do you capture, and what do you compare?
11. Mirror port or tap for a permanent security system? Why?
12. Write three rules for your team about capture files.

<details>
<summary>Solutions</summary>

1. The capture filter decides what is recorded. The display filter decides what is shown from the recording. The languages are different.
2. Begin; begin and confirm; reset; finished.
3. Without it, tcpdump asks DNS for names. This is slow, creates packets of its own, and hides the real addresses.
4. `sudo tcpdump -nn -i eth0 -c 20 -w /tmp/dns.pcap 'host 10.7.1.2 and port 53'`
5. `tcp.port == 443 && tcp.flags.reset == 1`. More exact: add `&& tcp.seq == 1`, or look at the packet directly behind the SYN.
6. `-w FILE -C 100 -W 10` and a tight filter, perhaps `-s 96`.
7. The third step, the `[.]` from the client, does not reach the server. So the server repeats its answer. Look at the way from the client to the server, for example a firewall that throws away packets without content or sees only one direction.
8. The server: 3.5 of the 3.6 seconds passed inside it.
9. It runs with HTTPS on 443, or the traffic uses another card or IPv6 through another way. Also possible: a VLAN tag (use `vlan and port 80`).
10. At both ends at the same time. Compare which packets left and which arrived, and the time between them: loss and jitter. If all left and some did not arrive, the network is guilty.
11. A tap. It gives every packet, also under full load, and cannot be configured wrongly. A mirror port is good for a quick look.
12. For example: record only with a ticket and a filter; keep files encrypted and on one server; delete after 14 days.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./07-packet-capture/break.sh`.

**What the user reports:** "http://web.lab.test/ does not open on the client. And everything with names feels slow."

Do not look at the scripts. Prove with captures (a) on which machine the web request gets lost, and (b) on which part of the way the delay appears. The router `r1` has the cards `left` and `right`.

<details>
<summary>Solution</summary>

1. **The lost request.** `on server tcpdump -nn -i eth0 port 80`, and `curl -m 5` on the client. The `[S]` arrives several times, and no answer leaves. The server swallows it: `on server nft list ruleset` shows `tcp dport 80 tcp flags syn drop`. Remove the rules: `on server nft delete table inet lab`.
2. **The delay.** `on client dig web.lab.test` shows `Query time:` about 300 ms. Capture on both sides of the router with `-i left` and `-i right`, and compare for one question the times. On `left`, the question comes in at once, and 300 ms pass before the answer. On `right`, the question **leaves** only about 300 ms after it came in on the left. The answer of the server then follows within some milliseconds. So the router holds it back on its way out to the right: `on r1 tc qdisc show dev right` shows `netem ... delay 300ms`. `on r1 tc qdisc del dev right root` repairs it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which filter belongs to tcpdump, and not to Wireshark's display?
+ `host 10.0.0.1 and port 80`
- `ip.addr == 10.0.0.1`
- `tcp.port == 80`
! The language of capture filters has words and no `==`.

? You see `[S]` and then `[R.]`. What happened?
- The packet was lost
+ The host refused the connection
- The connection works
! Nobody listens there, or a firewall rejects.

? Which option of tcpdump writes into a file? Type it with the dash.
= -w
! `-r` reads.

? In `10.7.1.2.58964 > 10.7.2.2.53`, what is 53?
- A part of the address
+ The destination port
- The length
! The last number is the port. 53 is DNS.

? The same SYN with the same `seq` arrives at the server every second. What does this prove?
+ The way to the server works, and the server does not answer
- The network loses the packets
- The client is attacking
! It arrives. So look at the host firewall of the server.

? Which of these is the best measure for the pure network time?
+ The time between `[S]` and `[S.]`
- The time between the request and the first data
- The time of the whole connection
! The kernel answers a SYN at once, without the application.

? What does a display filter `tcp.analysis.retransmission` show?
- Refused connections
+ Repeated packets, so losses
- Encrypted packets
! Wireshark recognizes them by their numbers.

? What is a SPAN port?
- A port for spanning tree
+ A port to which the switch copies the traffic of other ports
- A port with more power
! Also called mirror port.

? What does `ack 77` say?
+ I have everything before byte 77
- I received 77 packets
- I have byte 77, but not 76
! It names the next byte that is expected.

? Why do you add `not port 22` over SSH?
- SSH cannot be captured
+ Your own output would create packets that are captured again
- It is forbidden
! A loop that never ends.
```

## Common mistakes

- **Capturing on one side and judging the other.**
- **Filtering too tightly,** so that ARP, DNS or ICMP errors are missing. The reason is often there.
- **Looking at the content before the times.**
- **Printing on the screen under heavy load.** Write to a file.
- **Leaving captures lying around.**

## In production

- **Containers:** run tcpdump on the host inside the network namespace of the container: `sudo nsenter -t PID -n tcpdump -nn -i eth0`. The container needs no tools for this. `nsenter` enters the rooms of a running process: `-t PID` is its process number, and `-n` means "only its network" (not "no names" as in tcpdump). The number comes from `docker inspect -f '{{.State.Pid}}' NAME`.
- **Kubernetes:** `kubectl debug` adds a container with tcpdump to a running pod.
- **Cloud:** you cannot connect a tap. Use **traffic mirroring** (AWS VPC Traffic Mirroring, Google Cloud Packet Mirroring), or capture on the machine. **Flow logs** show who talked to whom without the content.

## Oral questions

1. *The application says it is the network. How do you prove who is right?* Strong answer: capture at both ends, what left and what arrived, time between request and answer. ([Mental model](#mental-model), [Worked example](#worked-example))
2. *Read me this line: `Flags [S.], seq 1, ack 100`.* Strong answer: second step of the handshake, from the server, what each number means. ([Read a request](#read-a-complete-web-request))
3. *How does "refused" differ from "dropped" on the wire?* Strong answer: RST against silence and repeats with the same seq. ([The four patterns](#the-four-patterns))
4. *How do you capture the traffic of a printer?* Strong answer: mirror port or tap, promiscuous mode, permission. ([Where do you put the camera](#where-do-you-put-the-camera))
5. *What can you still see when the traffic is encrypted?* Strong answer: addresses, ports, times, sizes, often the server name. ([tshark](#tshark-wireshark-without-windows))

## Cheat sheet

| Task | Command |
| --- | --- |
| Live, one host | `sudo tcpdump -nn -i eth0 host IP` |
| Into a file | `sudo tcpdump -i any -w FILE FILTER` |
| Read with time gaps | `tcpdump -nn -ttt -r FILE` |
| Only beginnings of connections | `'tcp[tcpflags] & tcp-syn != 0'` |
| Headers only | `-s 96` |
| Ring of files | `-C 100 -W 10` |
| Conversations | `tshark -r - -q -z conv,tcp < FILE` |
| Follow connection 0 | `tshark -r - -q -z follow,tcp,ascii,0 < FILE` |

## Primary sources

- [`tcpdump(1)`](https://www.tcpdump.org/manpages/tcpdump.1.html), [`pcap-filter(7)`](https://www.tcpdump.org/manpages/pcap-filter.7.html)
- [Wireshark User's Guide](https://www.wireshark.org/docs/wsug_html_chunked/), [display filters](https://www.wireshark.org/docs/man-pages/wireshark-filter.html), [`tshark(1)`](https://www.wireshark.org/docs/man-pages/tshark.html)
- [Cisco: SPAN](https://www.cisco.com/c/en/us/support/docs/switches/catalyst-6500-series-switches/10570-41.html)

```next
You can read a line of tcpdump, and you can tell "silence" from "refused".
So far, everything ran through cables. In the café, thirty guests hang in the air. All of them use the same radio, and only **one** may speak at a time. How can that work at all?
/networking/08-wifi/ | Wi-Fi
```
