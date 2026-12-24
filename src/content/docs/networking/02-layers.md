---
title: "Layers: OSI and TCP/IP"
description: Why networks are built in layers, what each layer adds to a packet, and how layers help you to find faults.
sidebar:
  label: "Layers: OSI and TCP/IP"
  order: 2
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, tcpdump.*

```story
Mira called two people about a broken line. The electrician says: "The cable is fine." The programmer says: "The website is fine." And still, nothing works.
Both are right. Each one looked only at **his** part. To find the gap between them, you need a map of all the parts. This map has seven floors.
```

```guess
? You change from Wi-Fi to a cable. Why does your browser not need an update for that?
- The browser knows all kinds of cables
+ The browser never knows how the data travels. Somebody else does that job
- It gets a secret update
! Every part does one job and trusts the part below it. This idea is called **layers**, and it is the reason why the internet could grow for fifty years without being rebuilt.
```

## The basics first

### A letter to grandmother

Forget computers for a moment. You write a letter to your grandmother in another city.

```scene
title Who does what, when a letter travels
you person 0,0 "You" "write the text"
env letter 25,0 "Envelope" "name and city"
bag parcel 50,0 "Post bag" "next town"
tr cable 75,0 "Truck" "drives the road"
g person 100,0 "Grandmother" "reads the text"
you>env
env>bag
bag>tr
tr>g
```

- **You** care about the text. You do not care which truck drives.
- **The post office** cares about the city on the envelope. It does not read your text.
- **The driver** cares about the road. He does not know your grandmother.

Everybody does **one** job. If the post buys new trucks, you do not have to learn a new way of writing. This is a system of layers.

### The same in a computer

You send "Hello" to a friend. Four helpers in your computer work on it, one after the other. Each one puts it into **one more envelope** and writes on it only what **his** colleague on the other side needs:

```boxes
title Your "Hello" gets one envelope after the other
row The program writes the text
seg Hello | the message | orange
row The port helper adds: which program?
seg port 443 | which program | purple | 1
seg Hello | | orange | 3
row The address helper adds: which computer in the world?
seg 203.0.113.10 | which computer | blue | 1
seg 443 | | purple | 0.6
seg Hello | | orange | 2.4
row The cable helper adds: which card on this cable?
seg MAC of the router | which card | green | 1
seg 203.0.113.10 | | blue | 1
seg 443 | | purple | 0.5
seg Hello | | orange | 1.5
```

On the other side, everything is unpacked in the reverse order: first the outer envelope, then the next, until only "Hello" is left.

**These helpers are the layers.** "Layer" means: one floor in the building, with one job.

### The floors have numbers

People gave the floors numbers, from the cable at the bottom to the program at the top. You need these four now:

```cards
cable | Layer 1 and 2: the cable | Bits, plugs, Wi-Fi, MAC addresses. The **switch** works here.
router | Layer 3: the way | IP addresses. The **router** works here.
gear | Layer 4: the program | Ports, and "did everything arrive?"
laptop | Layer 7: the content | Web pages, mail, names.
```

And where are 5 and 6? They exist in the books, and you will meet them below. In daily work, hardly anybody uses them.

```guess
? A guest says: "The page says error 404, page not found." On which layer is the fault?
- Layer 1, the cable
- Layer 3, the way
+ Layer 7, the content
! The answer "not found" came from the web server. So the cable, the way and the ports must all work. Otherwise, you would not see any answer at all.
```

### Why this helps you

When a network is broken, you **climb the stairs**. Layer 1: is the cable in? Layer 3: does the router answer? Layer 4: is the port open? Layer 7: what does the server say?

And if a high floor works, all floors below it work, too. That saves you half of the questions.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Cables and ports](/networking/05-cables-and-ports/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

In an incident call, somebody says: "It's a layer 1 problem." Another one says: "No, layer 3 is fine, we should look at layer 7." Half of the people nod and have no idea what was said.

The numbers are a map. They divide "the network" into seven small questions, and each one can be answered alone. Whoever knows the map can say in one minute what is proven to work, and where to look next.

## Objectives

After this page you can:

- name the seven OSI layers in order, with one example for each
- say how the OSI model and the TCP/IP model fit together
- explain encapsulation, and name the units: segment, packet, frame, bit
- say what changes and what stays when a packet crosses a router
- read the headers of a real packet
- find a fault from the bottom up, from the top down, or from the middle

## Prerequisites

- [What is a network?](/networking/01-what-is-a-network/)

## Mental model

You want to send a birthday present to a friend abroad. You put it into a box and write a card. The post office puts the box into a bag for the right city. The airport puts the bag into a container. At the other end, everything is unpacked in the reverse order.

Nobody at the airport opens your box, and you do not know anything about containers. **Each one does one job, and trusts the next one below.** Networks work the same way.

```mermaid
flowchart LR
  subgraph s["Sender: wrap"]
    direction TB
    a1["Application data"] --> a2["+ TCP header"] --> a3["+ IP header"] --> a4["+ Ethernet header"]
  end
  subgraph r["Receiver: unwrap"]
    direction BT
    b4["Ethernet frame"] --> b3["IP packet"] --> b2["TCP segment"] --> b1["Application data"]
  end
  s -->|"bits on the cable"| r
```

## In depth

### Why layers?

Imagine one single program that does everything: it draws the web page, repeats lost packets, chooses the way, and controls the voltage on the cable. If you change from cable to Wi-Fi, you need a new browser. If you invent a new application, you need a new network card.

Layers avoid this. A layer offers a **service** to the one above, and uses the one below. So you can exchange one layer, and the others do not notice:

- Your browser works the same with cable, Wi-Fi and mobile phone.
- HTTPS was added between HTTP and TCP, and no router in the world had to be changed.

**Two terms that exams ask for.** **Same-layer interaction:** a layer on my computer talks to the **same** layer on the other one, by its header. TCP here says "I am missing byte 5000" to TCP there. **Adjacent-layer interaction:** on **one** computer, a layer works for the layer above it. IP carries what TCP gives it.

### The seven layers of the OSI model

```boxes
title The seven floors. Read them from the bottom, like a house
row
seg 7 Application | what do we say? HTTP, DNS, mail | orange
row
seg 6 Presentation | in which form? encryption, formats | orange
row
seg 5 Session | who talks with whom, how long? | orange
row
seg 4 Transport | which program? did all arrive? TCP, UDP | purple
row
seg 3 Network | which way through the world? IP, router | blue
row
seg 2 Data link | which card on this cable? MAC, switch | green
row
seg 1 Physical | bits as electricity, light or radio | green
```

**OSI** means Open Systems Interconnection. It is a model from 1984. Nobody built exactly these seven layers, but everybody uses the **numbers** to talk.

| No | Layer | Question that it answers | Examples | Device |
| --- | --- | --- | --- | --- |
| 7 | **Application** | What do the programs say to each other? | HTTP, DNS, SMTP, SSH | Proxy, web firewall |
| 6 | **Presentation** | In which form is the data? Encoding, compression, encryption | UTF-8, JPEG, (TLS) | |
| 5 | **Session** | Who talks to whom, and when does the conversation begin and end? | Login sessions, RPC (a program calls a function on another computer), NetBIOS (old Windows names and sessions) | |
| 4 | **Transport** | Which program? Did everything arrive? | TCP, UDP | Firewall, load balancer |
| 3 | **Network** | Which network, and which way? | IP, ICMP, OSPF | Router |
| 2 | **Data link** | Which device on this cable? | Ethernet, Wi-Fi, VLAN, ARP | Switch, access point |
| 1 | **Physical** | How does a bit become a signal? | Copper, fibre, radio, connectors | Hub, repeater, cable |

**ARP does not fit neatly into one layer.** It travels directly in a frame (type `0x0806`), not inside an IP packet, and no router passes it on. That is layer 2. But its job is about IP addresses, and that is layer 3. So some people call it "layer 2.5". In an exam, take layer 2 if you must choose one.

Four devices of this table in short: a **proxy** fetches pages for others. A **web firewall** reads what is asked of a web server. A **load balancer** divides the work between several servers. A **repeater** says the signal again, louder.

A sentence to remember the order from 1 to 7: "**P**lease **D**o **N**ot **T**hrow **S**ausage **P**izza **A**way" (Physical, Data link, Network, Transport, Session, Presentation, Application).

Now slowly, one after the other, with the page `http://10.2.0.2/` as an example:

1. **Physical:** pulses of voltage or light. Problems here: a broken cable, the wrong plug, too much distance.
2. **Data link:** the pulses form a **frame** with the MAC addresses of two devices **on the same cable**. Problems here: the wrong VLAN, a loop between switches.

   (A **VLAN** divides one switch into several separate networks, [VLANs](/networking/11-vlans/). In a **loop**, frames run in a circle for ever, [Loops and bundles](/networking/12-loops-and-bundles/). **ARP** asks everybody on the cable "who has this IP address?", and the owner answers with its MAC address, [Ethernet and ARP](/networking/06-ethernet-and-arp/).)
3. **Network:** the IP addresses of the first sender and the last receiver, even if they are on different continents. Problems here: a wrong mask, a missing route.
4. **Transport:** the port numbers, the counting of the bytes and the repeats. Problems here: a closed port, a firewall.
5. **Session** and 6. **Presentation:** in the internet world, these are not separate parts. The application does them itself, or a library such as **TLS** (the encryption that makes `https` out of `http`).
7. **Application:** `GET / HTTP/1.1`, "please give me the page". Problems here: a wrong URL, an error 500 from the server.

**Where does TLS belong?** In books, encryption is layer 6. In practice, TLS lies between TCP (4) and HTTP (7). If somebody asks, say exactly this. In an exam, encryption and data formats are layer 6.

**Why do books disagree about it?** TLS does the work of several OSI layers at once. It encrypts (presentation, 6). It opens and resumes sessions with a handshake (session, 5). And it gives programs a secure transport, as its name "Transport Layer Security" says. So it does not map to exactly one layer.

### The TCP/IP model

The internet was built with a simpler model of four layers. This is what really runs. Some books split the lowest one and speak of five.

| TCP/IP layer | OSI layers | Protocols |
| --- | --- | --- |
| **Application** | 5, 6, 7 | HTTP, DNS, SMTP, SSH, TLS |
| **Transport** | 4 | TCP, UDP |
| **Internet** | 3 | IPv4, IPv6, ICMP |
| **Link** (network access) | 1, 2 | Ethernet, Wi-Fi |

In daily work, people say the OSI **numbers** and mean the TCP/IP **protocols**: "a layer 4 load balancer" is one that looks at TCP ports and not at the content. "Layer 7" means everything above TCP. "Layer 8" is a joke: the human in front of the screen.

### Encapsulation: envelopes in envelopes

```scene
title Watch the envelopes: packing on the left, unpacking on the right
a laptop 0,0.5 "Laptop"
s switch 34,0.5 "Switch"
r router 67,0.5 "Router"
w server 100,0.5 "Server"
a -- s
s -- r
r -- w
step The laptop packs: text, port, IP address, MAC address. The outer envelope is for the **router**, because the server is in another network. | | hi a
step The switch reads only the outer envelope, the MAC address. It opens nothing. | a>s>r "frame" green | hi s
step The router takes the outer envelope **off**, reads the IP address, and puts a **new** outer envelope on for the next cable. | | hi r
step On the new cable, the MAC addresses are different. The IP addresses inside are still the same. | r>w "new frame" green | hi w
step The server unpacks everything: MAC, IP, port. Inside is the text. | | hi w
```

Each layer puts its own label in front of the data. The label is called a **header**. The whole thing, header and content, is only "content" for the next layer below. This is **encapsulation**. The receiver removes the headers one by one: **decapsulation**.

```text
                                        [ HTTP: GET / ]            data
                         [ TCP: 47336 -> 80 | GET / ]              segment
          [ IP: 10.1.0.2 -> 10.2.0.2 | TCP | GET / ]               packet
[ Ethernet: MAC -> MAC | IP | TCP | GET / | checksum ]             frame
1010010110100101010101010001010101010101010101010101               bits
```

The unit has a different name on each layer. The general word is **PDU**, protocol data unit:

| Layer | Name of the unit |
| --- | --- |
| 7, 6, 5 | Data, message |
| 4 | **Segment** (TCP) or **datagram** (UDP) |
| 3 | **Packet** |
| 2 | **Frame** |
| 1 | **Bits** |

In daily speech, people say "packet" for everything. That is fine, as long as nobody asks you in an exam.

**What does it cost?** The headers need space: Ethernet 14 bytes and 4 bytes of checksum, IP 20 bytes, TCP at least 20 bytes. One Ethernet frame carries at most 1500 bytes of content. So 1500 − 20 − 20 = 1460 bytes are left for the application. Two names that you will meet again: the 1500 are the **MTU** (maximum transmission unit), and the 1460 the **MSS** (maximum segment size).

**Two halves of layer 2.** The standards of the IEEE divide the data link layer into two **sublayers**, and exams ask for them:

- **LLC** (logical link control, IEEE 802.2), the upper half: says which layer 3 protocol is inside, and is the common door to layer 3. (Wi-Fi really sends an LLC header. Normal Ethernet frames use the EtherType field instead.)
- **MAC** (media access control), the lower half: hardware addresses, building the frame, the checksum, and the question "who may send now?"

:::note[Numbers with 0x: hexadecimal]
Network tools often write bytes in **hexadecimal**, with 16 digits instead of 10: 0 to 9, then `a` = 10, `b` = 11, `c` = 12, `d` = 13, `e` = 14, `f` = 15. Each place is worth 16 times the next one. The sign `0x` marks such a number.

- `0x40` = 4 × 16 + 0 = **64**
- `0x7c` = 7 × 16 + 12 = **124**
- `0xff` = 15 × 16 + 15 = **255**

Two characters are exactly one byte. Check it: `printf '%d\n' 0x7c` prints 124.
:::

### What is in the headers?

You do not have to learn every field today. Look for the **addresses** on each layer.

**Ethernet**, layer 2, 14 bytes:

| Field | Size | Meaning |
| --- | --- | --- |
| Destination MAC | 6 bytes | The next device on this cable |
| Source MAC | 6 bytes | The device that put it on this cable |
| Type (EtherType) | 2 bytes | What is inside? `0x0800` is IPv4, `0x0806` ARP, `0x86dd` IPv6 |

**More types that you meet in captures:** `0x88cc` LLDP (neighbours introduce themselves), `0x888e` EAPOL (the login of 802.1X), `0x8809` LACP (several cables as one).

**IPv4**, layer 3, 20 bytes. Each row of the picture is 32 bits:

```mermaid
packet
0-3: "Version"
4-7: "Header len"
8-15: "DSCP / ECN"
16-31: "Total length"
32-47: "Identification"
48-50: "Flags"
51-63: "Fragment offset"
64-71: "TTL"
72-79: "Protocol"
80-95: "Header checksum"
96-127: "Source address"
128-159: "Destination address"
```

| Field | Meaning |
| --- | --- |
| Version | 4 |
| Header length | Normally 20 bytes |
| DSCP / ECN | How important is this packet, and was there a traffic jam on the way? See [QoS](/networking/39-qos-and-multicast/) |
| Total length | Bytes of header and content |
| Identification, flags, fragment offset | To cut a packet that is too large, and join it again. The flag **DF** ("don't fragment") forbids it |
| **TTL** | Time to live. Each router subtracts 1. At 0 the packet is thrown away, so that no packet runs in a circle for ever |
| **Protocol** | What is inside? 1 is ICMP, 6 is TCP, 17 is UDP |
| Header checksum | Protects this header against errors on the way |
| **Source, destination** | The first sender and the last receiver |

**Cutting, with numbers (fragmentation).** A packet with 3980 bytes of content must pass a cable with a limit of 1500 bytes. 20 bytes are the header, so 1480 remain for each piece: 1480, 1480 and 1020 bytes. The field *fragment offset* says where a piece belongs, in steps of **8 bytes**: 0, 185 (1480 ÷ 8), 370. The flag **MF** ("more fragments") is set on all pieces except the last. Because of the steps, every piece except the last must be a multiple of 8.

**TCP**, layer 4, 20 bytes: source port, destination port, the number of the first byte, a confirmation number, flags such as SYN and FIN, the free space of the receiver, and a checksum. The page [TCP and UDP](/networking/18-tcp-and-udp/) explains each one.

**How does the receiver know what to unwrap next?** Every header names the next one: the EtherType says "IPv4 is inside", the protocol number says "TCP is inside", and the port says "this is for the web server".

### What changes on the way, and what stays?

```guess
? A packet passes five routers. How often is the outer envelope with the MAC addresses replaced?
- Never
- Once
+ At every router
! MAC addresses count only on one cable. The IP address inside stays the same from the beginning to the end (as long as nobody uses NAT, a trick that you will meet later).
```

This question is asked in nearly every interview. A client sends a ping through two routers to a server. We looked at three places. `tcpdump` shows packets, and `-e` also shows the MAC addresses. This is the request each time:

```text
client - r1:   02:..:01 > 02:..:02, 10.1.0.2 > 10.2.0.2: ICMP echo request
r1 - r2:       02:..:03 > 02:..:04, 10.1.0.2 > 10.2.0.2: ICMP echo request
r2 - server:   02:..:05 > 02:..:06, 10.1.0.2 > 10.2.0.2: ICMP echo request
```

(The MAC addresses are shortened here. The real ones are in the lab.)

- The **IP addresses stay the same** on the whole way: from 10.1.0.2 to 10.2.0.2.
- The **MAC addresses are new on every cable**: from this device to the next one.

Think of a long train trip with two changes. Your ticket says "Lisbon to Warsaw" the whole time. But you sit in three different trains, and each one has its own start and end.

A router removes the old frame, looks at the IP address, subtracts 1 from the TTL, chooses the next cable and packs the packet into a **new frame**. A switch does not change anything. (One exception to the first rule: a router with address translation, as at home, changes the IP address too. See [NAT](/networking/23-nat/).)

```mermaid
flowchart LR
  subgraph C["Client"]
    direction TB
    c7["7 Application"] --- c4["4 Transport"] --- c3["3 Network"] --- c2["2 Data link"] --- c1["1 Physical"]
  end
  subgraph SW["Switch"]
    direction TB
    s2["2 Data link"] --- s1["1 Physical"]
  end
  subgraph R["Router"]
    direction TB
    r3["3 Network"] --- r2["2 Data link"] --- r1["1 Physical"]
  end
  subgraph S["Server"]
    direction TB
    v7["7 Application"] --- v4["4 Transport"] --- v3["3 Network"] --- v2["2 Data link"] --- v1["1 Physical"]
  end
  C ==> SW ==> R ==> S
```

A switch unpacks only up to layer 2, a router up to layer 3, and the two ends everything. So layers 4 and 7 are a matter between client and server. The devices on the way normally do not look at them. (Firewalls are the exception. They look higher because it is their job.)

### Finding faults with layers

If a layer works, **all layers below it work too**. A web page can only appear if the cable is in. This saves a lot of work. There are three ways to use it:

| Method | How | Good when |
| --- | --- | --- |
| **Bottom-up** | Start with the cable, then address, port, application | Nothing works, or you are in front of the device |
| **Top-down** | Start with the application, then go down | One program fails, and others work |
| **Divide and conquer** | Start in the middle: `ping`. If it works, go up. If not, go down | You do not know anything yet. This is the fastest on average |

| Layer | Test on Linux | Good sign |
| --- | --- | --- |
| 1 | `ip -br link` | `UP`, `LOWER_UP` |
| 2 | `ip neigh` | The gateway has a MAC address, and does not say `FAILED` |
| 3 | `ping GATEWAY`, `ping FAR_ADDRESS` | Answers, no loss |
| 4 | `nc -vz HOST PORT` | `succeeded` |
| 7 | `curl -v URL`, `dig NAME` | The answer that you expect |

In the first line, `UP` means "the card is switched on", and `LOWER_UP` means "there really is a signal from the cable": `eth0  UP  02:00:00:00:00:01 <BROADCAST,MULTICAST,UP,LOWER_UP>`. If only `UP` is there, look at the cable. The encryption of TLS lies between the lines 4 and 7. Its own test is `openssl s_client`.

You will learn these commands on their own pages. What a good answer looks like, in short: `ip neigh` shows `192.168.1.1 dev eth0 lladdr 02:... REACHABLE` ([Ethernet and ARP](/networking/06-ethernet-and-arp/)), `dig NAME` shows `status: NOERROR` and an address ([DNS](/networking/21-dns/)), `curl -v URL` shows a line such as `HTTP/1.1 200 OK` ([HTTP](/networking/26-http/)), and `openssl s_client` shows `Verify return code: 0 (ok)` ([TLS](/networking/27-tls/)).

## Worked example

**Problem:** A user cannot open `http://10.2.0.2/`. We are on the client.

1. **Middle first:** `ping -c 2 10.2.0.2` gets answers. So layers 1, 2 and 3 work, in both directions. No cable, no address and no route is guilty. One command has excluded most of the network.
2. **Layer 4:** `nc -vz 10.2.0.2 80` says `Connection refused`. The packet arrived, and the server itself answered "nobody is here".
3. So the fault is on the server, between layers 4 and 7: the program does not run, or it listens on another port or address. `ss -tln` on the server decides it.

What do we tell the others? "Layer 3 is fine from the client to the server. Port 80 is refused by the server itself. Please check the web service." Everybody knows now what to do, and nobody looks at cables.

## Demo lab

```mermaid
flowchart LR
  client["client<br/>10.1.0.2"] --- r1["r1<br/>10.1.0.1 | 10.9.0.1"] --- r2["r2<br/>10.9.0.2 | 10.2.0.1"] --- server["server<br/>10.2.0.2"]
```

Go to `learn/labs/networking`, and define `on` again if this is a new terminal: `on() { sudo ip netns exec "$@"; }`

**1. Build it.** `sudo ./02-layers/setup.sh`

**2. Look at the frames on the first cable.** Open a second terminal (with `on` defined there too), and start the capture:

```bash
on client tcpdump -enn -i eth0 icmp
```

`-e` shows the Ethernet header, `-nn` shows numbers and no names, `-i eth0` chooses the card, and `icmp` shows only pings. In the first terminal:

```bash
on client ping -c 1 10.2.0.2
```

In the second one, two lines appear:

```console
06:59:54.368775 02:00:00:00:00:01 > 02:00:00:00:00:02, ethertype IPv4 (0x0800), length 98: 10.1.0.2 > 10.2.0.2: ICMP echo request, id 10969, seq 1, length 64
06:59:54.369784 02:00:00:00:00:02 > 02:00:00:00:00:01, ethertype IPv4 (0x0800), length 98: 10.2.0.2 > 10.1.0.2: ICMP echo reply, id 10969, seq 1, length 64
```

| Part | Layer | Meaning |
| --- | --- | --- |
| `06:59:54.368775` | | The time |
| `02:...:01 > 02:...:02` | 2 | From the card of the client to the card of `r1`. **Not** to the server |
| `ethertype IPv4 (0x0800)` | 2 | What is inside the frame |
| `length 98` | 2 | The whole frame without its checksum: 14 (Ethernet) + 20 (IP) + 8 (ICMP) + 56 (data) |
| `10.1.0.2 > 10.2.0.2` | 3 | From the client to the server |
| `ICMP echo request` | 3 | "Are you there?" `reply` is the answer |
| `id`, `seq` | 3 | Which ping program, and the number of the question |
| `length 64` | 3 | The ICMP part alone: 8 + 56 |

Stop with Ctrl+C.

**3. The same packet on the last cable.** Now run the capture on the server: `on server tcpdump -enn -i eth0 icmp`, and ping again:

```console
06:59:54.369149 02:00:00:00:00:05 > 02:00:00:00:00:06, ethertype IPv4 (0x0800), length 98: 10.1.0.2 > 10.2.0.2: ICMP echo request, id 10969, seq 1, length 64
```

New MAC addresses, the same IP addresses.

**4. See the TTL fall.** With `-v` (verbose), tcpdump shows more of the IP header. On the client, the request and the reply look like this:

```console
... (tos 0x0, ttl 64, id 45639, offset 0, flags [DF], proto ICMP (1), length 84)
    10.1.0.2 > 10.2.0.2: ICMP echo request, id 10969, seq 1, length 64
... (tos 0x0, ttl 62, id 40096, offset 0, flags [none], proto ICMP (1), length 84)
    10.2.0.2 > 10.1.0.2: ICMP echo reply, id 10969, seq 1, length 64
```

The request leaves with `ttl 64`. The reply started with 64 on the server too, and arrives with 62, because it came through two routers. `tos` is the old name of DSCP, `id` the identification, `offset 0` and `flags [DF]` belong to cutting, `proto ICMP (1)` says what is inside, and `length 84` is the total length.

**5. Look into the envelope.** This shows the first web packet byte by byte. `-c 1` stops after one packet, `-XX` prints every byte, and the filter in quotes means "only TCP packets that carry data at once". Start it on the client, and run `on client curl -s http://10.2.0.2/` in the other terminal:

```bash
on client tcpdump -nn -i eth0 -c 1 -XX 'tcp[13] & 8 != 0'
```

The filter in detail: `tcp[13]` is byte 13 of the TCP header, counted from 0. In this byte are the **flags**, one bit each. The bit with the value 8 is **PSH** ("give this to the program now"), which is set on packets with data. `& 8` keeps only this bit, and `!= 0` means "it is set". A more readable form is `'tcp[tcpflags] & tcp-push != 0'`.

```console
	0x0000:  0200 0000 0002 0200 0000 0001 0800 4500  ..............E.
	0x0010:  007c d17c 4000 4006 54f9 0a01 0002 0a02  .|.|@.@.T.......
	0x0020:  0002 b8e8 0050 8758 397d 2f5f f4c6 8018  .....P.X9}/_....
	0x0030:  003f 1475 0000 0101 080a b244 7d25 b5f1  .?.u.......D}%..
	0x0040:  328c 4745 5420 2f20 4854 5450 2f31 2e31  2.GET./.HTTP/1.1
	0x0050:  0d0a 486f 7374 3a20 3130 2e32 2e30 2e32  ..Host:.10.2.0.2
```

On the left is the position, in the middle the bytes in hexadecimal (two characters are one byte), and on the right the same bytes as text, with a point for everything that is not a letter. Read it from the beginning:

| Bytes | Layer | Meaning |
| --- | --- | --- |
| `0200 0000 0002` | 2 | Destination MAC: `r1` |
| `0200 0000 0001` | 2 | Source MAC: the client |
| `0800` | 2 | IPv4 is inside |
| `45` | 3 | Version 4, header of 5 × 4 = 20 bytes (the length is counted in groups of 4 bytes) |
| `007c` | 3 | Total length: 124 bytes |
| `d17c` | 3 | Identification: the number of this packet |
| `4000` | 3 | Flags and fragment offset. The 4 means DF, "do not cut". A 2 would mean MF, "more pieces follow" |
| `40` before `06` | 3 | TTL: hexadecimal 40 is 64 |
| `06` | 3 | TCP is inside |
| `0a01 0002` | 3 | 10.1.0.2, because hexadecimal `0a` is 10 |
| `0a02 0002` | 3 | 10.2.0.2 |
| `b8e8` | 4 | Source port 47336 |
| `0050` | 4 | Destination port: hexadecimal 50 is 80 |
| `4745 5420 2f20` | 7 | `GET / ` as letters |
| `0d0a` | 7 | End of a line |

We left out some bytes: `54f9` is the checksum of the IP header, and between the ports and the text are the numbers, flags and window of TCP ([TCP and UDP](/networking/18-tcp-and-udp/)). Here the TCP header has 32 bytes instead of 20, because it carries 12 bytes of **options** (a time stamp). That is why one says "at least 20". The output is also shortened: the packet has 124 bytes, and more lines follow on your screen.

You have just read an Ethernet frame by hand. All the envelopes are there, one behind the other.

**6. Clean up.** `sudo ./02-layers/teardown.sh`

## Exercises

**Recall**

1. Name the seven layers from top to bottom.
2. Which unit belongs to layer 2, which one to layer 3, and which one to layer 4?
3. On which layer do a switch, a router and a hub work?

**Apply**

4. On which layer is each of these: a MAC address, a port, a glass fibre, HTTP, an IP address, JPEG?
5. In the lab, which MAC addresses has the **reply** on the cable between `r1` and `r2`? Prove it with a capture on `r1` (the card is called `right`).
6. A frame carries 1500 bytes. How many bytes of a file fit into it with IP and TCP? How many frames does a file of 14600 bytes need?

**Troubleshoot**

7. `ping SERVER` works, and `nc -vz SERVER 443` times out. Which layers are proven, and what do you suspect?
8. `ip -br link` shows `eth0 DOWN`. On which layer do you begin, and why is `curl` a waste of time?
9. A colleague captures packets on the server and says: "The MAC address of the sender is not the one of the client. Somebody attacks us!" What do you answer?

**Design**

10. A team wants to use a new kind of glass fibre. Which layers must change?
11. A firewall works on layers 3 and 4. Can it block one page of a website, but allow the others? Why?
12. You write a checklist for the help desk with five questions, from layer 1 to 7. What is on it?

<details>
<summary>Solutions</summary>

1. Application, presentation, session, transport, network, data link, physical.
2. Frame, packet, segment (or datagram for UDP).
3. Switch 2, router 3, hub 1.
4. 2, 4, 1, 7, 3, 6.
5. From `02:00:00:00:00:04` (r2) to `02:00:00:00:00:03` (r1). `on r1 tcpdump -enn -i right icmp`, then ping from the client.
6. 1500 − 20 − 20 = 1460. 14600 ÷ 1460 = 10 frames.
7. Layers 1 to 3 work. On layer 4, something swallows the packets: a firewall. If the port were only closed, the answer would be "refused".
8. Layer 1: no signal. Everything above needs it, so nothing else can work.
9. This is normal. The MAC address belongs to the last router, because every router makes a new frame. The IP address shows the client.
10. Only layer 1, and the part of layer 2 in the network card. IP, TCP and the applications do not notice.
11. No. The name of the page is inside HTTP, layer 7. Layers 3 and 4 see only addresses and ports, and these are the same for all pages.
12. For example: Is the cable in, and does the light shine? Do you have an address? Does the gateway answer? Do other websites work? Which exact message do you see?

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./02-layers/break.sh`.

**What the user reports:** "I can't open http://10.2.0.2/ from the client. It worked this morning."

There are two faults, on two different layers. Work from the bottom up. Useful here: `ip route` on every node, a ping from the client to each address on the way, and `ss -tln` on the server.

To repair a missing way: `on NODE ip route add NETWORK via NEXT_ROUTER`. For example, `on r1 ip route` shows how the way in the other direction looks.

<details>
<summary>Solution</summary>

1. **Layer 3.** `on client ping -c 1 10.1.0.1` works, and `10.9.0.1` too (both belong to `r1`). `ping 10.9.0.2` gets no answer. This is `r2`, the next router. Does the packet not arrive, or does the answer not come back? `on r2 tcpdump -nn -i left icmp` shows that the request **arrives**, and no reply leaves. `on r2 ip route` has only `10.2.0.0/24` and `10.9.0.0/24`. The router does not know where 10.1.0.0/24 is, so it cannot answer. `on r2 ip route add 10.1.0.0/24 via 10.9.0.1` repairs it. Now the ping to the server works.
2. **Layer 4.** `curl` says that it could not connect, and `nc -vz 10.2.0.2 80` says `Connection refused`. `on server ss -tln` shows `127.0.0.1:80`. The program listens only on the loopback, so only the server itself can reach it. Start it for everybody: first stop the old one with `sudo systemctl stop netlab-web-server-80`, then run `on server python3 -m http.server 80`, and test from another terminal. (You get a list of files and not "hello from server", because this new server shows the current directory.)

Notice that the first fault hid the second one. After each repair, test again from the start.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? On which OSI layer does IP work? Type the number.
= 3
! The network layer. Routers work here.

? What is the unit on layer 2 called?
- Packet
+ Frame
- Segment
! Segments are on layer 4, and packets on layer 3.

? A packet crosses a router. What stays the same (without address translation)?
- The MAC addresses
+ The IP addresses
- The TTL
! The router writes new MAC addresses and lowers the TTL by 1.

? What does adding a header on each layer mean? Type the word.
~ encapsulation
! The receiver does the reverse, decapsulation.

? Ping to a server works. What is proven?
+ Layers 1 to 3 work in both directions
- The web server is running
- All seven layers work
! Ping does not use ports or applications.

? Which OSI layer is responsible for encryption and data formats in books?
- Session
+ Presentation
- Transport
! Layer 6. In real networks, TLS sits between TCP and the application.

? How many layers has the TCP/IP model (without splitting the lowest one)? Type the number.
= 4
! Application, transport, internet, link.

? Which field stops a packet from running in a circle for ever?
- The checksum
+ The TTL
- The EtherType
! Each router subtracts 1, and at 0 the packet is thrown away.

? The protocol field in the IP header is 17. What is inside?
- TCP
- ICMP
+ UDP
! ICMP is 1 and TCP is 6.

? Only one of twenty programs on a laptop cannot connect. Which method is best?
- Bottom-up, beginning with the cable
+ Top-down, beginning with this program
! The other nineteen prove that the lower layers work.
```

## Common mistakes

- **"MAC addresses of the server are visible from afar."** You see only the MAC address of the last router.
- **Learning the seven names and not using them.** The value is in the sentence "layers 1 to 3 are proven".
- **Stopping after the first fault.** A repaired lower layer can uncover a second fault above.
- **Discussing where TLS "really" belongs.** The model is a map, not a law.

## In production

- **Load balancers** are sold as "layer 4" (fast, looks at ports) and "layer 7" (understands HTTP). See [Load balancing](/networking/29-load-balancing/).
- **Containers and clouds** wrap a whole Ethernet frame into a UDP packet again. Then you see the layers twice: 2, 3, 4, and inside again 2, 3, 4, 7. See [Tunnels and overlays](/networking/35-tunnels-and-overlays/).
- **Incident calls:** write down for each layer "proven", "broken" or "not tested". It ends many discussions.

## Oral questions

1. *Explain the OSI model to a new colleague.* Strong answer: why layers, the seven in order with one example each, how it differs from TCP/IP. ([The seven layers](#the-seven-layers-of-the-osi-model), [TCP/IP](#the-tcpip-model))
2. *What happens to a packet in a router?* Strong answer: remove the frame, check the destination, lower the TTL, choose the way, new frame with new MAC addresses. ([What changes](#what-changes-on-the-way-and-what-stays))
3. *Why does the MSS differ from the MTU?* Strong answer: 1500 minus the IP and TCP headers gives 1460. ([Encapsulation](#encapsulation-envelopes-in-envelopes))
4. *How does the receiver know which program gets the data?* Strong answer: EtherType, protocol number, port. ([Headers](#what-is-in-the-headers))
5. *You know nothing about a fault. Where do you begin?* Strong answer: in the middle with ping, what each result excludes, then up or down. ([Finding faults](#finding-faults-with-layers))

## Cheat sheet

| Layer | Name | Unit | Address | Device | Test |
| --- | --- | --- | --- | --- | --- |
| 7 | Application | Data | Name, URL | Proxy | `curl`, `dig` |
| 6 | Presentation | Data | | | `openssl s_client` |
| 5 | Session | Data | | | |
| 4 | Transport | Segment | Port | Firewall | `nc -vz`, `ss` |
| 3 | Network | Packet | IP | Router | `ping`, `ip route` |
| 2 | Data link | Frame | MAC | Switch | `ip neigh` |
| 1 | Physical | Bit | | Hub, cable | `ip -br link` |

Numbers: EtherType IPv4 `0x0800`, ARP `0x0806`, IPv6 `0x86dd`. Protocol ICMP 1, TCP 6, UDP 17. Ethernet header 14, IPv4 20, TCP 20, UDP 8 bytes. MTU 1500, MSS 1460.

## Primary sources

- [RFC 1122: the four layers of the internet](https://www.rfc-editor.org/rfc/rfc1122)
- [RFC 791: IPv4 header](https://www.rfc-editor.org/rfc/rfc791), [RFC 9293: TCP](https://www.rfc-editor.org/rfc/rfc9293)
- ITU-T X.200: the OSI reference model
- [IANA: protocol numbers](https://www.iana.org/assignments/protocol-numbers/protocol-numbers.xhtml), [IEEE 802 numbers (EtherTypes)](https://www.iana.org/assignments/ieee-802-numbers/ieee-802-numbers.xhtml)
- [`tcpdump(8)`](https://www.tcpdump.org/manpages/tcpdump.1.html)

```next
You can say on which layer a fault lies, and you know why a router replaces the outer envelope.
Everything begins on layer 1. And there waits a nasty surprise: a cable can look perfect, light up green, and still be the reason why a whole office is slow.
/networking/05-cables-and-ports/ | Cables and ports
```
