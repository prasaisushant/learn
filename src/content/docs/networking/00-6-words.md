---
title: The words, on one page
description: A small dictionary of networking for beginners. Every word in one or two plain sentences, with a picture of where it belongs.
sidebar:
  label: "6. The words, on one page"
  order: 0.6
---

*Do not learn this page by heart. Read it once. Come back when a word on another page is not clear.*

Doctors have their own language, and so do network people. Most of the words are not difficult. They only sound like it. Nobody told you yet that a "NIC" is simply the thing with the cable socket.

## One picture with most of the words

```scene
title The Blue Cup with its words
ph phone 0,0 "Phone" "client, host"
ap ap 27,0 "Access point" "SSID: BlueCup"
la laptop 0,1.35 "Laptop" "192.168.1.11/24"
sw switch 27,1.35 "Switch"
r router 54,0.7 "Router" "default gateway"
i internet 79,0.7 "Internet" "WAN"
s server 100,0.7 "Server" "port 443"
group "LAN: the network of the café" ph,ap,la,sw,r
ph .. ap
la -- sw
ap -- r
sw -- r
r -- i
i -- s
```

## Devices

| Word | In plain words |
| --- | --- |
| **Host** | Any device that has an address: laptop, phone, printer, camera, server |
| **Interface**, **NIC** | The part with the cable socket or the antenna. NIC means network interface card. A router has several |
| **Switch** | Connects devices in one place with cables |
| **Access point**, AP | The same by radio |
| **Router** | Connects different networks. The door to the outside |
| **Firewall** | A guard: lets some messages through and stops others |
| **Modem**, **ONT** | A translator between your network and the line of the provider in the street |
| **Client** | The one who asks |
| **Server** | The one who waits and answers |

## Places

| Word | In plain words |
| --- | --- |
| **LAN** | Local area network: your own network in one place |
| **WLAN**, Wi-Fi | The same by radio |
| **WAN** | Wide area network: connections over long distances, for example the internet |
| **Internet** | All networks of the world that are connected with each other |
| **ISP**, provider | The company that sells you the internet connection |
| **Subnet** | One street: a group of addresses that belong together |
| **Gateway** | The router that takes your letters to other streets |

## Addresses and names

| Word | In plain words |
| --- | --- |
| **MAC address** | The number of the network card. **Who** is it? Example: `52:54:00:12:34:56` |
| **IP address** | The number of the place. **Where** is it? Example: `192.168.1.11` |
| **IPv4**, **IPv6** | The old short addresses and the new long ones |
| **Prefix**, `/24` | How long the street part of the address is. Here: the first 24 bits |
| **Subnet mask** | The same, written differently: `255.255.255.0` is `/24` |
| **Port** | The number of the program on a computer, like the number of a flat |
| **DNS** | The phone book: finds the number for a name |
| **DHCP** | The service that gives new devices an address |
| **NAT** | A trick with which many devices share one address on the internet |

## Messages

| Word | In plain words |
| --- | --- |
| **Bit**, **byte** | One switch, on or off. Eight of them are a byte |
| **Packet** | A small piece of data with a label |
| **Header** | The label: from whom, to whom, which number |
| **Frame** | The packet in the form in which it runs over one cable |
| **Protocol** | A set of rules for a conversation |
| **Hop** | One step from one router to the next |
| **Unicast** | A message for one receiver |
| **Broadcast** | A message for everybody in the same street |

## Speed

| Word | In plain words |
| --- | --- |
| **Bandwidth** | How much fits through per second. The number of lanes of a road |
| **Latency** | How long one message needs. The length of the road |
| **Packet loss** | How many messages never arrive |
| **Congestion** | A traffic jam |

## Protocols that you will meet

You need only one sentence for each of them now.

```cards
gear | TCP | Sends carefully. Counts everything, asks for lost pieces again.
gear | UDP | Sends quickly. Does not check if it arrives.
letter | HTTP and HTTPS | The language between browser and web server. The S means encrypted.
key | SSH | Work on another computer, encrypted.
bell | ICMP | Test and error messages. `ping` uses it.
person | ARP | "Who has this IP address? Tell me your MAC address!"
```

## Two habits that help you on every page

**1. When an abbreviation scares you, open it.** WAN, LAN, NAT, DNS: each one stands for a few normal words, and with these words, half of the secret is gone.

**2. Always ask: which question does this thing answer?** The switch: "Which socket?" The router: "Which direction?" DNS: "Which number?" The port: "Which program?" Every device and every protocol in these notes answers **one** simple question.

```boxes
title Four things, four questions
row
seg Switch | which socket? | green
seg Router | which direction? | orange
seg DNS | which number? | purple
seg Port | which program? | blue
```

## How to use the pages that follow

From here on, each page has the same order. It goes from easy to deep:

```boxes
title Every page is built like a staircase
row
seg Story and puzzle | why do I need this? | orange
seg The basics first | slowly, with pictures | green
seg In depth | every detail | blue
seg Lab | build it yourself | purple
seg Quiz | did it stay? | gray
```

**On your first visit, you may stop after "The basics first" and go on to the next page.** You will still understand the story. Then come back a second time and read the deep part. This is not cheating. It is the better way: a person who has seen the whole map finds every street more easily.

```next
You know the words. Nothing on the next pages can scare you now.
It is opening day at the Blue Cup, and the phone rings: "The internet is down!" Is it the laptop, the Wi-Fi, the provider, or the website? You will need less than two minutes to find out.
/networking/01-what-is-a-network/ | What is a network?
```
