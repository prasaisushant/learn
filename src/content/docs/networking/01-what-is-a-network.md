---
title: What is a network?
description: Computers, cables, switches, routers, addresses, ports and the internet, explained from zero, with a first network of your own.
sidebar:
  label: What is a network?
  order: 1
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0. You need no networking knowledge before this page.*

```story
Opening day. At 10:14, the phone rings.
"The internet is down!" says Mira. Behind her, you hear guests and the espresso machine. One website does not open on her laptop. The card reader works. (Do you remember its "no connection"? Yesterday you found the reason: the cable was in, but not until the click.)
Is it the laptop, the Wi-Fi, the provider, or the website itself? Guess, and then find out how to **know** it.
```

```guess
? One website does not open, but the card reader still gets its payments through. What can you already rule out?
+ The router and the line to the provider
- The website
- The laptop
! The card reader uses the same router and the same line. If its payments arrive, both must work. You have just excluded half of the world without touching anything.
```

## The basics first

You met these ideas on the [first pages](/networking/00-1-first-look/). Here they are once more in one picture. If one of the words is new for you, go back there first. It takes only a few minutes.

```scene
title The five stations between a guest and a website
a laptop 0,0.4 "Laptop" "1: has an address?"
b router 33,0.4 "Router" "2: answers?"
c internet 66,0.4 "Far away" "3: answers?"
d book 66,1.8 "Phone book" "4: knows the name?"
e server 100,0.4 "Website" "5: answers?"
a -- b
b -- c
b -- d
c -- e
step **Station 1, the laptop.** Does it have an address? If not, look at the cable or the Wi-Fi. | | hi a
step **Station 2, the router.** Does it answer? If not, the problem is inside the café. | a>b "are you there?" | hi b
step **Station 3, the world outside.** Does any computer on the internet answer by its number? If not, call the provider. | a>b>c "are you there?" | hi c
step **Station 4, the phone book (DNS).** Does it find the number for the name? If not, everything looks dead, although the line is good. | a>b>d "number, please?" purple | hi d
step **Station 5, the website.** Does it answer? If only this one is silent, the fault is not yours. Drink a coffee. | a>b>c>e "the page, please" | hi e
```

**Go from near to far, and stop at the first "no".** That is the whole method. The rest of this page gives you more exact words for each station, and a small network of your own to try it on.

Four pairs are easily confused. Take a minute for each:

```cards
switch | Switch or router? | The switch connects devices **in one place**. The router connects **different places**.
key | MAC or IP address? | MAC says **who** the card is. IP says **where** the device is.
house | IP address or port? | The IP address finds the **computer**. The port finds the **program** on it.
clock | Bandwidth or latency? | Bandwidth: how **much** per second. Latency: how **long** one message needs.
```

```guess
? A colleague says: "I connected two offices in different cities with a switch." What does one normally put between two such places?
+ A router
- A printer
- A faster cable
! Different places are normally different networks, and between networks stands a router. (There are ways around this rule. You will meet them much later.)
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Layers](/networking/02-layers/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A colleague calls: "The internet is down." You look, and one website does not open. Everything else works. Is it the laptop, the Wi-Fi, the company network, the provider, or the website itself?

To answer, you must know which stations lie between the laptop and the website, and what each one does. This page shows you all of them. You will not need any of it by heart today. You need the **picture**. The later pages fill in each part.

## Objectives

After this page you can:

- say what a network is, and name the devices in it
- explain the difference between a switch and a router
- explain what an address, a port and a protocol are
- describe the way of a web page from the server to your screen
- tell bandwidth and latency apart, and calculate how long a download takes
- name the kinds of networks (LAN, WAN, WLAN, PAN, MAN, SAN) and their shapes
- use `ping`, `curl` and `traceroute` for a first check

## Prerequisites

None for reading. For the lab, you need an Ubuntu machine that you may break: see [Get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice). If you have never typed a command, read [What is Linux?](/linux/28-what-is-linux/) first.

## Mental model

A network is a **postal service for data**. Your computer writes letters. Devices on the way read the address and pass them on, until they arrive.

```mermaid
flowchart LR
  subgraph home["Your home or office"]
    L["Laptop"] --- S["Switch or Wi-Fi<br/>(your street)"]
    P["Printer"] --- S
    S --- R["Router<br/>(post office)"]
  end
  R --- I(("Internet:<br/>thousands of<br/>routers"))
  I --- R2["Router"]
  subgraph dc["A data centre"]
    R2 --- S2["Switch"]
    S2 --- W["Web server"]
  end
```

- Inside your street, letters are carried directly from door to door. This is the job of the **switch**.
- Letters to other streets go to the post office. This is the **router**. It passes them to the next post office, and so on.

## In depth

### What is a network?

Two or more devices that can exchange data are a **network**. A cable between two laptops is already one. Any device in it that has an address is called a **host**: a laptop, a phone, a printer, a camera, a server.

Why do we want this? To share: files, a printer, an internet connection, a database, a video call.

**What travels on the cable?** In the end, only two states: "on" and "off", written as 1 and 0. One such value is a **bit**. Eight bits are a **byte**, and one byte is enough for one letter such as `A`. A text of 1000 letters is 1000 bytes, or 8000 bits. On a copper cable, a bit is a change of voltage. In a glass fibre, it is light. In Wi-Fi, it is a radio wave. The devices agree on what means 1 and what means 0.

### Data travels in packets

You want to send a book by post, but the post takes only thin envelopes. So you put each page into its own envelope, write the address and the page number on it, and send them all. The receiver sorts the pages.

A network does the same. Data is cut into small pieces of about 1500 bytes. Each piece gets a label with the sender, the receiver and a number. Such a piece with its label is a **packet**.

Why not send everything in one piece?

1. **Sharing.** While a large film runs over the cable, small packets of other people fit in between. With one huge piece, all others would have to wait.
2. **Repair.** If one packet is lost, only this one is sent again, not the whole film.
3. **Choice of the way.** If one path breaks, the next packets take another one.

A photo of 3 megabytes is about 2000 packets.

### The devices

| Device | What it does | In the postal picture |
| --- | --- | --- |
| **Network card** (NIC, network interface card) | The part of a computer to which the cable or the antenna belongs. Every one has a fixed number from the factory, the **MAC address** | The front door |
| **Switch** | Connects devices **in one place** by cable. It learns which device is behind which socket, and sends each packet only there | The postman of one street, who knows every door |
| **Access point** (AP) | The same for Wi-Fi: it connects radio devices with the cable network | A postman with a radio |
| **Router** | Connects **different networks**. It reads the address and decides which way comes next | The post office |
| **Modem**, **ONT** | Translates between your cables and the line of the provider (telephone line, TV cable, glass fibre) | The truck that fits on the road outside |
| **Firewall** | Lets allowed packets through and stops the others | The guard at the gate |
| **Server** | A computer that waits for requests and answers them | A shop |
| **Hub** (old) | Sends everything to everybody. Replaced by the switch | A person who shouts every letter through the street |

**But my home has only one box!** Yes. The box from the provider is a router, a switch (the sockets at the back), an access point, often a modem and a firewall, all in one case. In a company, these are separate devices, because each one must serve hundreds of people.

**Switch or router?** This is the most important difference of the whole subject, so here it is again:

| | Switch | Router |
| --- | --- | --- |
| Connects | Devices inside **one** network | **Different** networks |
| Looks at | The MAC address (which card?) | The IP address (which network?) |
| Knows | Which card is behind which socket | Which way leads to which network |
| Unknown destination | Sends it to everybody in the network and learns from the answer | Uses the default way, or throws it away |

### Addresses: MAC and IP

Each device has **two** addresses. Beginners always ask why. Think of a person:

- The **MAC address** is like a fingerprint. It belongs to the network card and normally stays the same everywhere. (On Wi-Fi, phones and many laptops invent a different one for each network, for privacy.) Example: `52:54:00:12:34:56`. It says **who** you are, but not **where**.
- The **IP address** is like a postal address. You get it from the network in which you are now. At home it is a different one than at work. Example: `192.168.1.11`. It says **where** you are.

Could one be enough? With only fingerprints, every post office in the world would need a list of all people. With postal addresses, it only needs to know: "everything for Berlin goes this way". So the IP address makes the long way possible, and the MAC address does the last metres in the street.

An IP address has a second part that you often see, such as `/24` in `192.168.1.11/24`. It says **how large your street is**. With this number, your computer decides:

- Is the destination in my street? Then I give the packet to it directly.
- Is it outside? Then I give it to my router. This router has a name in every network setting: the **default gateway**.

The page [IPv4 addresses](/networking/03-ipv4-addresses/) explains the numbers.

**Names.** Nobody remembers `203.0.113.10`. So there is a phone book for the whole internet: **DNS**. You type `www.example.com`, and your computer first asks DNS for the number. More in [DNS](/networking/21-dns/).

### Ports: which program?

A server often runs many programs: a web server, a mail server, a database. All have the same IP address. How does a packet find the right one?

The IP address is the house, and the **port** is the number of the flat. A port is a number from 0 to 65535. Known services have fixed numbers, so that everybody finds them:

| Port | Service |
| --- | --- |
| 22 | SSH: log in to a server |
| 25 | SMTP: mail between servers |
| 53 | DNS: names |
| 80 | HTTP: web pages without encryption |
| 443 | HTTPS: web pages with encryption |

A program that waits on a port **listens** there. Your own computer also uses a port when it asks, a random high one such as 47336. The answer goes back to this port. So two browser windows do not mix up their pages.

We write address and port with a colon: `203.0.113.10:443`.

### Protocols: a common language

A **protocol** is a set of rules for a conversation. When you call somebody, you also follow one: the phone rings, the other says "hello", you say who you are, and at the end both say "goodbye". If one side does not follow the rules, both are confused.

**What must a protocol fix?** Four things. The **form** of a message (which part stands where). The **meaning** of each part. The **order** of the steps (who speaks first?). And what happens if something **goes wrong**: an error, or no answer in time.

| Protocol | Rules for |
| --- | --- |
| **Ethernet** | How devices on one cable talk |
| **IP** | How packets are addressed and passed on across networks |
| **TCP** | How two programs exchange data without loss: count everything, confirm, repeat |
| **UDP** | How to send a single message quickly, without confirmation |
| **HTTP** | How a browser asks for a page and how the server answers |
| **DNS** | How to ask for the address of a name |
| **ICMP** | Internet Control Message Protocol: the short test and error messages of IP. `ping` uses it: "echo request" and "echo reply" |

Several protocols work together, one inside the other. [Layers](/networking/02-layers/) is about this.

Who writes these rules? The **IETF** writes the internet protocols, in documents called **RFC** with a number. The **IEEE** writes the standards for cables and Wi-Fi, with names such as **802.3** (Ethernet) and **802.11** (Wi-Fi). They are public, and so a phone from Korea can talk to a server in Brazil.

### Client and server, or equal to equal

Most of what you do is **client and server**: the client asks, the server answers. Your browser is a client. Note that "server" is a **role**. A normal laptop becomes a server when a program on it listens and answers.

In **peer-to-peer** networks, all are equal, and each one asks and answers. Two computers that share files directly do this.

### The way of a web page

You type `http://www.example.com` and press Enter. This is what happens, in short. You will understand every step in detail when you have read all pages, and the page [One request, step by step](/networking/44-one-request/) then goes through it packet by packet.

```mermaid
sequenceDiagram
  participant L as Laptop
  participant R as Your router
  participant D as DNS server
  participant W as Web server
  L->>D: What is the address of www.example.com?
  D->>L: 203.0.113.10
  Note over L: Not in my street, so use the router
  L->>R: Packet for 203.0.113.10
  R->>W: passes it on, from router to router
  W->>R: The page, in many packets
  R->>L: passes them on
  Note over L: Put the packets in order, show the page
```

1. The laptop asks the DNS server for the number behind the name.
2. It sees that the number is outside its own street, so it hands the packet to the router.
3. The router looks into its list of ways (the **routing table**) and passes the packet on. About 10 to 20 routers do this until it arrives. Each of these steps is a **hop**.
4. The web server gets the request on port 80 and sends the page back, to the address and the port of the sender.

If one step fails, the page does not open. So "the internet is down" can have many causes, and **each step can be tested alone**. This is the whole secret of troubleshooting.

### What is the internet?

The internet is not one network and has no centre. It is about 80 000 networks that agreed to pass on each other's packets. Your provider is one, a university is one, and Google is one.

- An **internet service provider** (ISP) connects you to the others.
- Providers connect to each other directly, or meet at an **internet exchange point** (IXP), a building with large switches.
- Between continents, the packets run through glass fibres on the floor of the sea.

**Internet and web are not the same.** The internet is the road system. The web (pages with links) is one kind of traffic on it. Mail, games and video calls use the same roads.

An **intranet** is a private web inside a company. An **extranet** is a part of it that partners may use from outside.

### Kinds of networks by size

| Short | Full name | Size | Example |
| --- | --- | --- | --- |
| **PAN** | Personal area network | Around one person | Phone and headset over Bluetooth |
| **LAN** | Local area network | A flat, an office, a building | Cables and a switch in one office |
| **WLAN** | Wireless LAN | The same, by radio | Wi-Fi |
| **CAN** | Campus area network | Several buildings of one owner | A university |
| **MAN** | Metropolitan area network | A city | The buildings of a city administration |
| **WAN** | Wide area network | Countries, the world | A company with offices in five cities, or the internet |
| **SAN** | Storage area network | A data centre | Servers and disks, connected by a fast special network |

The difference between LAN and WAN is not only the length. A LAN **belongs to you**: you buy the cables, and they are fast and cheap. For a WAN, you **rent** lines from a provider.

```scene
title From small to large: each one contains the one before
p phone 5,0 "PAN" "your headset"
l cafe 28,0 "LAN" "one building"
c office 51,0 "CAN" "some buildings"
m tower 74,0 "MAN" "a city"
w internet 97,0 "WAN" "the world"
p -- l
l -- c
c -- m
m -- w
```

### Shapes of networks: topologies

A **topology** is the shape of the connections.

```mermaid
flowchart TB
  subgraph star["Star"]
    s((switch)) --- a1[A] & a2[B] & a3[C]
  end
  subgraph ring["Ring"]
    r1[A] --- r2[B] --- r3[C] --- r1
  end
  subgraph mesh["Full mesh"]
    m1[A] --- m2[B] & m3[C] & m4[D]
    m2 --- m3 & m4
    m3 --- m4
  end
```

| Topology | Shape | If one cable breaks | Where |
| --- | --- | --- | --- |
| **Point-to-point** | Two devices, one line | Both are cut off | A line between two offices |
| **Bus** | All on one long cable | Everybody is cut off | Old Ethernet with coaxial cable. Gone |
| **Ring** | Each has two neighbours | The other direction still works | Fibre rings of providers in a city |
| **Star** (hub and spoke) | All to one centre | Only one device is cut off. If the **centre** breaks, everybody is | Every office with a switch |
| **Full mesh** | Each to each | Nothing happens | Between a few very important routers |
| **Partial mesh** | Some extra connections | Mostly nothing | The internet |
| **Hybrid** | A mix | It depends | Nearly every real company |

A full mesh of `n` devices needs `n × (n − 1) / 2` cables. 4 devices need 6 cables, and 50 devices need 1225. So nobody does this with many devices.

Be careful with two words: the **physical** topology is how the cables run. The **logical** topology is how the data runs. In an office, all cables go to one room (physical star), but the switches there can form several separate networks.

### One, some, all: kinds of traffic

| Kind | From one to | In daily life | Example |
| --- | --- | --- | --- |
| **Unicast** | **one** | A letter | A web page |
| **Broadcast** | **all** in the same network | A loudspeaker in the building | "Who has the address 192.168.1.1?" |
| **Multicast** | **all who asked for it** | A newspaper for subscribers | TV over the network, messages between routers |
| **Anycast** | **the nearest** of several with the same address | "Call an ambulance": the nearest one comes | DNS servers that exist in many cities |

A broadcast stops at the router. It never leaves your street. Otherwise, the whole internet would hear every shout.

```scene
title Press Next and see who hears the message
s laptop 5,1 "Sender"
sw switch 45,1 "Switch"
a phone 95,0 "A"
b phone 95,1 "B"
c phone 95,2 "C"
s -- sw
sw -- a
sw -- b
sw -- c
step **Unicast:** one letter for B. A and C hear nothing. | s>sw>b | hi b
step **Broadcast:** the loudspeaker. Everybody in this network hears it. | s>sw red ; sw>a red ; sw>b red ; sw>c red | hi a,b,c
step **Multicast:** only those who asked for it. A and C have subscribed. | s>sw purple ; sw>a purple ; sw>c purple | hi a,c
```

### Fast is not equal to fast: bandwidth and latency

```guess
? A van full of hard disks drives from one city to another. Compared with an internet line, how is it?
- Slow in every way
+ It carries much more per hour, but the first byte needs hours
- Faster in every way
! Large companies really send disks by truck when they move enormous amounts of data. High bandwidth and terrible latency are possible at the same time.
```

Imagine a road:

- **Bandwidth** is the number of lanes: how much fits through per second. It is measured in **bits** per second: Mbit/s, Gbit/s.
- **Latency** is the length of the trip: how long one car needs from A to B. It is measured in milliseconds (ms).

A truck full of hard disks has an enormous bandwidth and a terrible latency. For a video call, you need low latency. For a large download, you need bandwidth.

| Word | Meaning |
| --- | --- |
| **Throughput** | What really arrives per second. It is always less than the bandwidth, because labels and repeats need space too |
| **Round-trip time** (RTT) | There **and** back. This is what `ping` shows |
| **Jitter** | How much the latency changes from packet to packet. Voices sound broken if it is high |
| **Packet loss** | The share of packets that never arrive. 1% is already noticeable |

**Bit or byte?** Providers sell bits, and programs show bytes. There are 8 bits in a byte:

- A line with 100 Mbit/s carries at most 100 ÷ 8 = 12.5 megabytes per second.
- A file of 1 gigabyte (1000 megabytes) needs 1000 ÷ 12.5 = 80 seconds. In reality it is a bit more.

So nobody is cheating when the download shows "12 MB/s" on a "100 Mbit" line. Look at the letter: small `b` is bit, and capital `B` is byte.

**Why is latency never zero?** Light in glass fibre travels about 200 000 km per second. From Europe to the US east coast are about 6000 km, so there and back needs at least 60 ms. No money in the world buys less.

**The direction** also has names. A line can be **half duplex** (one side talks at a time, like a walkie-talkie) or **full duplex** (both at the same time, like a telephone). Cables with a switch are full duplex. Wi-Fi is half duplex.

```bars
title How long a signal needs there and back. The distance decides, not the price
Inside the café | 1 | under 1 ms | green
Same city | 4 | about 5 ms | green
Same continent | 15 | about 30 ms | blue
Europe and US east coast | 42 | about 85 ms | orange
Europe and Australia | 100 | about 250 ms | red
```

### Your own computer: where are you now?

You can look at the network of any computer. On Linux:

```bash
ip -br addr
ip route
```

On Windows, open PowerShell and type `ipconfig`. On a Mac, open the Terminal and type `ifconfig` and `netstat -rn`. You look for three values:

| Value | Question | Typical at home |
| --- | --- | --- |
| **IP address** | Where am I? | `192.168.1.11` |
| **Mask or prefix** | How large is my street? | `/24` or `255.255.255.0`, which is the same |
| **Default gateway** | Who takes my letters to the outside? | `192.168.1.1` |

and a fourth: the **DNS server**, which translates names. These four settings are all that a computer needs. Usually it gets them automatically from the router, by a protocol named **DHCP**.

How to see the DNS server: `resolvectl status` on Linux (look for the line `DNS Servers`), `ipconfig /all` on Windows (the line `DNS Servers`), `scutil --dns` on a Mac (the lines `nameserver[0]`).

## Worked example

**Problem:** "The internet is down" on one laptop. Find the broken station.

Go from near to far. Each question cuts off a part of the way:

1. **Does the laptop have an address?** `ip -br addr` shows `192.168.1.11/24`. Yes. So the cable or Wi-Fi works, and somebody gave it an address.
2. **Does the router answer?** `ping -c 2 192.168.1.1`. Yes. So the street is fine.
3. **Does something far away answer?** `ping -c 2 9.9.9.9` (a public DNS server that is easy to remember). Yes. So the router and the provider are fine too.
4. **Does a name work?** `ping -c 2 www.example.com` says `Temporary failure in name resolution`. No!

Three stations are proven good, and the fourth is bad: the names. The internet is not down. Only the phone book is. The next step is the DNS server in the settings.

Without the order, you would have restarted the laptop, the router and the browser, and learned nothing.

## Demo lab

You will build a small network inside your one Ubuntu machine: two computers, a switch, a router and a web server.

```mermaid
flowchart LR
  pc1["pc1<br/>192.168.1.11"] --- sw1[sw1]
  pc2["pc2<br/>192.168.1.12"] --- sw1
  sw1 --- r1["r1<br/>192.168.1.1 | 203.0.113.1"]
  r1 --- server["server<br/>203.0.113.10"]
```

**How can one machine be five?** Linux can divide its network into separate rooms, called **network namespaces**. Each room has its own cards, addresses and ways, and knows nothing of the others. The lab scripts make one room for each device and connect them with virtual cables. For the programs inside, it is a real network.

**Prepare once, for all labs of this subject.** Install the tools, and fetch the lab files:

```bash
sudo apt update
sudo apt install git curl tcpdump traceroute netcat-openbsd dnsmasq-base udhcpc ethtool arping
git clone https://github.com/prasaisushant/learn.git
cd learn/labs/networking
```

If you already have the directory `learn` from the Linux pages, run `git pull` in it instead of `git clone`. Later pages say which extra package they need.

**A shortcut.** To type a command *on* `pc1`, you must say so: `sudo ip netns exec pc1 COMMAND`. That is long. Type this once in each new terminal:

```bash
on() { sudo ip netns exec "$@"; }
```

It defines a small command `on`. Now `on pc1 ping 192.168.1.12` means: on the computer `pc1`, run `ping 192.168.1.12`. All labs use it.

**Step 1. Build the network.**

```bash
sudo ./01-what-is-a-network/setup.sh
```

**Step 2. Who am I?**

```console
$ on pc1 ip -br addr
lo               UNKNOWN        127.0.0.1/8
eth0@if3         UP             192.168.1.11/24
```

`ip -br addr` shows the addresses in short form (`-br` is "brief"). The first column is the network card, the second its state, and the third its address. `eth0` is the card. `@if3` says that it is a virtual cable whose other end is number 3 in another room. `lo` is the **loopback**: a card that exists only in software, for programs that talk to their own computer. Its address is always `127.0.0.1`. The state `UNKNOWN` is normal for `lo`: a card made of software has no cable, so there is no signal to report.

**Step 3. Talk to a neighbour.** `ping` sends a small packet that means "are you there?", and the other side answers "yes":

```console
$ on pc1 ping -c 2 192.168.1.12
PING 192.168.1.12 (192.168.1.12) 56(84) bytes of data.
64 bytes from 192.168.1.12: icmp_seq=1 ttl=64 time=7.76 ms
64 bytes from 192.168.1.12: icmp_seq=2 ttl=64 time=0.723 ms

--- 192.168.1.12 ping statistics ---
2 packets transmitted, 2 received, 0% packet loss, time 1003ms
rtt min/avg/max/mdev = 0.723/4.243/7.764/3.520 ms
```

| Part | Meaning |
| --- | --- |
| `-c 2` | Send two packets, then stop. Without it, press Ctrl+C to stop |
| `56(84) bytes` | 56 bytes of content, 84 with the labels |
| `icmp_seq=1` | ICMP sequence number: the number of the packet. A missing number is a lost packet |
| `ttl=64` | A counter. Every router on the way subtracts 1. Here nobody did, because no router is in between |
| `time=7.76 ms` | There and back. The first one is slower, because `pc1` first had to find the MAC address of the neighbour |
| `0% packet loss` | Everything came back |
| `time 1003ms` | How long the whole test took. About one second, because ping waits one second between two packets. It is **not** a delay of the network |
| `rtt min/avg/max/mdev` | Smallest, average and largest time, and how much they vary |

**Step 4. Leave the street.** Look at the ways that `pc1` knows, then go to the server:

```console
$ on pc1 ip route
default via 192.168.1.1 dev eth0
192.168.1.0/24 dev eth0 proto kernel scope link src 192.168.1.11
$ on pc1 ping -c 2 203.0.113.10
PING 203.0.113.10 (203.0.113.10) 56(84) bytes of data.
64 bytes from 203.0.113.10: icmp_seq=1 ttl=63 time=4.06 ms
64 bytes from 203.0.113.10: icmp_seq=2 ttl=63 time=2.13 ms
```

Read the two ways from the bottom: "All addresses that begin with 192.168.1 are directly on my card `eth0`." And: "Everything else (`default`) goes `via` the router 192.168.1.1." (`proto kernel` means that Linux made this line itself, `scope link` that the addresses are on the same cable, and `src` which own address to use as the sender.)

Now `ttl=63`. The number is one smaller, because **one router** was on the way.

**Step 5. See the stations.** `traceroute` lists every router on the way. `-n` shows numbers without looking for names:

```console
$ on pc1 traceroute -n 203.0.113.10
traceroute to 203.0.113.10 (203.0.113.10), 30 hops max, 60 byte packets
 1  192.168.1.1  7.663 ms  0.689 ms  0.229 ms
 2  203.0.113.10  0.902 ms  0.379 ms  0.223 ms
```

Each line is one station: its number, its address, and three measured times, because each station is asked three times. `30 hops max` means that it gives up after 30 stations. `60 byte packets` is the size of each test packet.

How does it do this? It uses the counter from step 4. The first packets start with TTL 1: the first router makes it 0, throws the packet away and reports back. Then TTL 2, then 3, and so on. ([Details](/networking/14-routing/#follow-the-way-traceroute-and-mtr))

**Step 6. Open a web page, and find a closed door.**

```console
$ on pc1 curl -s http://203.0.113.10/
hello from server
$ on pc1 nc -vz 203.0.113.10 80
Connection to 203.0.113.10 80 port [tcp/http] succeeded!
$ on pc1 nc -vz 203.0.113.10 81
nc: connect to 203.0.113.10 port 81 (tcp) failed: Connection refused
```

`curl` is a browser without pictures (`-s` hides the progress display). `nc` tests a port: `-z` only knocks and sends nothing, and `-v` tells the result in words. On port 80 a program is listening. On port 81 nobody is, so the server answers "refused". The house exists, but nobody lives in this flat.

**Step 7. Clean up.**

```bash
sudo ./01-what-is-a-network/teardown.sh
```

## Exercises

**Recall**

1. What does a switch look at, and what does a router look at?
2. Which four settings does a computer need for the internet?
3. What is the difference between broadcast and multicast?

**Apply**

4. A line has 50 Mbit/s. How long does a file of 500 megabytes need at least?
5. How many cables does a full mesh of 6 routers need?
6. In the lab: on which port does the `server` listen? Prove it from `pc2` with one command.

**Troubleshoot**

7. `ping 9.9.9.9` works, but `ping www.example.com` does not. Which station is broken?
8. A ping to a server shows `ttl=62`. The server starts with 64. How many routers are on the way?
9. A video call sounds broken, but a speed test shows 200 Mbit/s. What do you measure next?

**Design**

10. An office with 20 people needs cables, Wi-Fi and internet. Which devices do you buy, and what is each one for?
11. Which topology do you choose for this office, and what is its weak point?
12. A company has a main office and three small ones. Compare a star and a full mesh for the lines between them.

<details>
<summary>Solutions</summary>

1. The switch looks at the MAC address, the router at the IP address.
2. IP address, mask (or prefix), default gateway, DNS server.
3. Broadcast goes to all in the network. Multicast goes only to those who asked for it.
4. 50 ÷ 8 = 6.25 megabytes per second. 500 ÷ 6.25 = 80 seconds.
5. 6 × 5 ÷ 2 = 15.
6. Port 80: `on pc2 nc -vz 203.0.113.10 80` succeeds. (`on pc2 curl -s http://203.0.113.10/` also proves it.)
7. The DNS server, or the setting for it. The way to the internet works.
8. Two.
9. Latency, jitter and packet loss, for example with a longer `ping`. Bandwidth is not the problem.
10. A router with a firewall to the provider (perhaps a modem or ONT), a switch with at least 24 sockets for the cables, and one or two access points for Wi-Fi, connected to the switch.
11. A star with the switch in the centre. The weak point is the switch: if it fails, all are offline. A second one in the cupboard, or two in use, helps.
12. A star needs 3 lines and is cheap. All traffic between small offices goes through the main office, and if this fails, nobody can talk. A full mesh of 4 offices needs 6 lines, costs more, and survives the loss of any one office.

</details>

## Break-fix scenario

Time limit: 15 minutes. Build the lab again with `setup.sh`, then run `sudo ./01-what-is-a-network/break.sh`.

**What the users report:** "pc1 can't open the web page on 203.0.113.10. pc2 can't either. And pc1 and pc2 don't even see each other."

There are three faults. Everything that you need was on this page. Two hints: `on sw1 ip -br link` shows the sockets of the switch and their state, and `on server ss -tln` shows on which ports the server listens (`-t` for TCP, `-l` for listening, `-n` for numbers; look at the number after the last colon in `Local Address:Port`).

You repair with these commands, but you must find out which value belongs into each:

```text
on NODE ip link set PORT up                    switch a socket on
on NODE ip route add default via ADDRESS       tell a computer its router
```

<details>
<summary>Solution</summary>

1. `on pc1 ping -c 1 192.168.1.12` gets no answer. `on sw1 ip -br link` shows `port2 ... DOWN`. This is the socket of `pc2`. `on sw1 ip link set port2 up` repairs it. Now the two see each other.
2. `on pc1 ping -c 1 203.0.113.10` says `Network is unreachable`. This message comes from `pc1` itself: it knows no way. `on pc1 ip route` has no `default` line. `on pc1 ip route add default via 192.168.1.1` repairs it.
3. Now the ping works, but `on pc1 curl -s -S http://203.0.113.10/` fails (`-S` shows errors although `-s` is quiet). `nc` says `Connection refused`. So the house is there, but the flat is empty. `on server ss -tln` shows `*:8080`: the program listens on another port. `on pc1 curl -s http://203.0.113.10:8080/` works. In real life, you would now correct the setting of the web server, or tell the users the new address.

Then run `teardown.sh`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which device connects different networks with each other?
- Switch
+ Router
- Access point
! The switch and the access point connect devices inside one network.

? A laptop with a fixed MAC address from the factory moves from home to the office. Which address changes?
+ The IP address
- The MAC address
- Both
! The IP address says where you are. The MAC address belongs to the card.

? What is a port?
- The socket for the cable on the back of a server
+ A number that selects the program on a host
- The speed of a line
! The sockets of a switch are also called ports, but in an address such as `203.0.113.10:443` it is the number of the service.

? A line has 80 Mbit/s. How many megabytes per second is this at most? Type the number.
= 10
! 80 bits divided by 8.

? You ask for the address of a printer with a message to all devices of the office. Which kind of traffic is it?
- Unicast
- Multicast
+ Broadcast
! To all in the network. It stops at the router.

? What does the abbreviation LAN mean? Type it.
~ local area network
! A network in one place that belongs to you.

? A game reacts too late, although downloads are fast. What is too high?
- Bandwidth
+ Latency
- The port number
! Latency is the time for the trip. Bandwidth is the amount per second.

? `ping` to a server says `Network is unreachable` at once. Who says that?
+ Your own computer: it knows no way
- The server
- The last router
! No packet was sent at all. Look for the default gateway.

? How many cables does a full mesh of 5 devices need? Type the number.
= 10
! 5 × 4 ÷ 2.

? Which sentence is true?
- The web and the internet are the same
+ The web is one of many services that use the internet
- The internet is one of many services that use the web
! Mail, games and calls use the internet too.
```

## Common mistakes

- **"The internet is down."** Say what you tested: which address, which name, from which computer.
- **Mixing up Mbit/s and MB/s.** The factor is 8.
- **Buying bandwidth against latency.** A faster line does not shorten the way.
- **Calling the box at home "the modem" or "the Wi-Fi".** It is a router, a switch, an access point and a firewall in one. Say which part you mean.
- **Believing that a failed ping proves that a host is dead.** Many firewalls stop ping. Test the port too.

## In production

- **Data centre:** the same parts, but doubled. Every server has two cables to two switches, so that one may fail.
- **Cloud:** you never see a cable. Network, router and firewall are software that you create with a click or a file. The ideas are the same: networks, ways, gateways.
- **Kubernetes:** every group of containers (a pod) gets its own IP address. Virtual cables and a virtual switch inside each server connect them, exactly as in the lab above.

## Oral questions

1. *What is the difference between a switch and a router?* Strong answer: one network or several, MAC or IP address, what each one learns, what happens with an unknown destination. ([The devices](#the-devices))
2. *Why does a device need a MAC address and an IP address?* Strong answer: who and where, the last metres and the long way, what stays and what changes when you move. ([Addresses](#addresses-mac-and-ip))
3. *What happens when you open a web page?* Strong answer: name to number, decision "inside or outside", gateway, routers, port, the answer back. ([The way of a web page](#the-way-of-a-web-page))
4. *Bandwidth or latency: explain it to a customer.* Strong answer: lanes and length of the road, an example where each one matters, bits and bytes. ([Bandwidth and latency](#fast-is-not-equal-to-fast-bandwidth-and-latency))
5. *A user says that nothing works. How do you begin?* Strong answer: from near to far, own address, gateway, far address, name, and what each result proves. ([Worked example](#worked-example))

## Cheat sheet

| Task | Linux | Windows |
| --- | --- | --- |
| My address | `ip -br addr` | `ipconfig` |
| My gateway | `ip route` | `ipconfig` |
| Is a host there? | `ping -c 4 HOST` | `ping HOST` |
| The way to a host | `traceroute -n HOST` | `tracert -d HOST` (`-d`: numbers, without looking for names) |
| Is a port open? | `nc -vz HOST PORT` | `Test-NetConnection HOST -Port PORT` |
| Open a web page as text | `curl http://HOST/` | `curl.exe http://HOST/` |

Facts: 8 bits are 1 byte. Switch: MAC address, one network. Router: IP address, many networks. Broadcasts stop at the router. Full mesh: `n(n − 1)/2` lines.

## Primary sources

- [RFC 1122: Requirements for Internet Hosts](https://www.rfc-editor.org/rfc/rfc1122)
- [RFC 791: Internet Protocol](https://www.rfc-editor.org/rfc/rfc791)
- [IANA: Service Name and Port Number Registry](https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.xhtml)
- [`ip(8)`](https://man7.org/linux/man-pages/man8/ip.8.html), [`ping(8)`](https://man7.org/linux/man-pages/man8/ping.8.html), [`network_namespaces(7)`](https://man7.org/linux/man-pages/man7/network_namespaces.7.html)
- `Test-NetConnection` and `tracert`: [Microsoft Learn](https://learn.microsoft.com/en-us/powershell/module/nettcpip/test-netconnection). The Windows and macOS commands were not run by us.

```next
You can test a connection station by station and say where it breaks.
You say "the internet works, but the name does not". Your colleague asks: "Which layer?" That one word, layer, makes professionals understand each other in seconds. What do they mean?
/networking/02-layers/ | Layers
```
