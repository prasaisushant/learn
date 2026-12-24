---
title: Networking
description: How data moves between computers, from the first cable to routing, DNS, TLS, VPNs, containers and the cloud. From beginner to expert.
sidebar:
  label: Overview
  order: 0
---

You tap on a phone, and a page from the other side of the world appears. How?

These notes answer this question from the very beginning. You need no knowledge. At the end, you can build, protect and repair the network of a whole company.

```story
Your friend Mira opens a small café, the Blue Cup. The card reader has no connection, and she calls you.
You learn together with her. The café gets a second floor, then branches, a web shop, enemies, and a place in the cloud. Every page solves one of her problems.
```

## Your route

Open a stage and look at the questions. If one of them makes you curious, you are in the right place. When you finish a page, press **Mark this page as done** at its end. Your ticks then appear here. They stay in your own browser and are sent to nobody.

```route
stage phone | Start from zero | You need no knowledge at all. Six short pages, many pictures
page /networking/00-1-first-look/ | What happens when you tap? | How does a tap on your phone find one computer among billions?
page /networking/00-2-bits-and-numbers/ | Everything is a number | A cable knows only on and off. How does a photo fit through it?
page /networking/00-3-addresses/ | Two addresses for one device | Why is one address not enough?
page /networking/00-4-how-a-message-travels/ | The journey of one message | What happens in the second after you press Enter?
page /networking/00-5-first-commands/ | See it with your own eyes | Can you turn your computer into a web server in three seconds?
page /networking/00-6-words/ | The words, on one page | What do all these abbreviations mean?
stage cafe | Stage 1: The café opens | One room, one box, the first faults
page /networking/01-what-is-a-network/ | What is a network? | "The internet is down!" Is it really?
page /networking/02-layers/ | Layers | Why does your browser not care whether you use a cable or Wi-Fi?
page /networking/05-cables-and-ports/ | Cables and ports | How can a cable be half broken?
page /networking/03-ipv4-addresses/ | IPv4 addresses | Why can the laptop print, and the tablet cannot?
page /networking/06-ethernet-and-arp/ | Ethernet, switches and ARP | Who told the switch which device is where?
page /networking/07-packet-capture/ | Reading packets | Two companies blame each other. Who is right?
page /networking/08-wifi/ | Wi-Fi | All bars are full. Why is it so slow?
page /networking/09-home-and-office/ | Home and small office | Why can nobody look at the camera from outside?
stage switch | Stage 2: A second floor | Guests, cash desks and office must not meet
page /networking/04-subnetting/ | Subnetting | How do you cut one network into four, in your head?
page /networking/10-network-devices/ | Switches and routers | How do you talk to a box that has no screen?
page /networking/11-vlans/ | VLANs | Can one switch behave like ten?
page /networking/12-loops-and-bundles/ | Loops and bundles | How can one extra cable kill a whole network?
page /networking/13-ipv6/ | IPv6 | What do you do when the addresses of the world run out?
stage router | Stage 3: More branches | Ways through the city, and through the world
page /networking/14-routing/ | Routing | The question arrives. Why does no answer come back?
page /networking/15-ospf/ | OSPF | How do routers find a detour in one second?
page /networking/16-gateway-redundancy/ | Gateway redundancy | Why did the second router not help at all?
page /networking/17-bgp/ | BGP and the internet | How did Facebook disappear from the internet?
stage book | Stage 4: The services that everybody needs | Names, addresses, time, mail
page /networking/18-tcp-and-udp/ | TCP and UDP | Why does a call break up, but a photo never does?
page /networking/20-dhcp/ | DHCP | How do you ask for an address if you have no address?
page /networking/21-dns/ | DNS | Who has the list with all names of the internet?
page /networking/23-nat/ | NAT | How can millions of homes have the same address?
page /networking/19-tcp-performance/ | TCP speed | Ten times more line, and not one second faster. Why?
page /networking/22-dns-advanced/ | DNS, own zones and DNSSEC | What if the phone book lies?
page /networking/24-monitoring/ | Time, logs and monitoring | How does a network call you before the guests do?
page /networking/25-mail-and-files/ | Mail, files and other services | How could a stranger write a mail in Mira's name?
stage internet | Stage 5: The web shop | Customers from everywhere
page /networking/26-http/ | HTTP | What does your browser really say?
page /networking/27-tls/ | TLS | How do you agree on a secret while everybody listens?
page /networking/28-certificates/ | Certificates | Why does a shop die on a Sunday at midnight?
page /networking/29-load-balancing/ | Load balancing | How do you update a server in the middle of the rush?
stage lock | Stage 6: Locks and guards | The Blue Cup gets enemies
page /networking/30-firewalls-and-acls/ | Firewalls and ACLs | Why does the order of two lines decide everything?
page /networking/31-local-attacks/ | Local attacks and 802.1X | What can the guest at table five do?
page /networking/32-network-defence/ | Network defence | One wrong click: three weeks closed, or one afternoon?
page /networking/33-wireguard/ | VPN and WireGuard | How do you work safely in a hostile Wi-Fi?
page /networking/34-ipsec-and-openvpn/ | IPsec and OpenVPN | 14 fields, two companies. Where is the mistake?
stage cloud | Stage 7: Networks made of software | Containers, clusters, the cloud
page /networking/35-tunnels-and-overlays/ | Tunnels and overlays | Can you lay a cable that does not exist?
page /networking/36-container-networking/ | Container networks | "But it runs!" So why can nobody see it?
page /networking/37-kubernetes-networking/ | Kubernetes networks | How do you find something that moves every hour?
page /networking/38-cloud-networking/ | Cloud networks | Why does your new server reach nothing?
stage star | Stage 8: Work like a professional | Plan, run, repair
page /networking/39-qos-and-multicast/ | QoS and multicast | How do you rescue a call without a faster line?
page /networking/41-network-design/ | Network design | Where is the one thing that stops everything?
page /networking/42-network-operations/ | Network operations | Why does nobody change anything on Friday?
page /networking/40-automation/ | Automation | 80 switches, one coffee. How?
page /networking/43-troubleshooting/ | Troubleshooting | How do you find any fault with a few questions?
page /networking/44-one-request/ | One request, packet by packet | Can you tell the whole story now?
stage list | Exams and reference | Find out how good you are | extra
page /networking/90-practice-ccna/ | Practice exam: CCNA | 60 questions in six parts
page /networking/91-practice-network-plus/ | Practice exam: Network+ | 50 questions in five parts
page /networking/92-practice-a-plus/ | Practice exam: A+ networking | 40 questions on the networking parts
page /networking/93-practice-subnetting/ | Practice: subnetting | 40 short tasks
page /networking/98-exam-map/ | Exam map | Which page teaches which subject of the exams?
page /networking/99-cheat-sheet/ | Cheat sheet | The whole module on one page
stage list | Interview preparation | Show what you can do | extra
page /networking/95-interview-questions/ | Interview questions | 57 questions with answers, from basic to advanced
page /networking/96-interview-tasks/ | Interview tasks | Twelve practical tasks with solutions
```

## How to use these notes

**If networks are new for you, begin with [What happens when you tap?](/networking/00-1-first-look/) and go on in order.** You need nothing before it. For the labs, you need a small Linux machine. The Linux notes show how to [get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice).

Every lesson goes from easy to deep:

```boxes
title Every lesson is built like a staircase
row
seg Story and puzzle | why do I need this? | orange
seg The basics first | slowly, with pictures | green
seg In depth | every detail | blue
seg Lab | build it, break it | purple
seg Quiz | did it stay? | gray
```

- **First visit:** read the story and "The basics first", then go on to the next page if you like. You will be able to follow the whole route.
- **Second visit:** read "In depth", and build the lab. This part makes you an expert, and it covers the exams.
- **Guess before you open an answer.** A wrong guess is good: you remember the right answer much better afterwards.
- **Stop when it is exciting.** Then you will want to come back tomorrow.

Never run a script with the name `break.sh` on a machine that matters. It breaks something on purpose.

## For certifications

The pages cover the network topics of **Cisco CCNA (200-301)**, **CompTIA Network+ (N10-009)** and the networking part of **CompTIA A+ (220-1201 and 220-1202)**. Pages with topics of the CCNA have a part "On Cisco devices" with the commands and their output. A+ also asks about computer hardware, printers, phones and Windows. These subjects are not part of these notes.

## Look at faults one layer at a time

Find the lowest layer that is broken, repair it, and then go up.

| Layer | Question to answer | Linux command |
| --- | --- | --- |
| Link | Is the interface up? | `ip -br link` |
| Neighbour | Do I know the MAC address of the next device? | `ip neigh` |
| Address | Do I have the right address and mask? | `ip -br addr` |
| Route | Which way will this packet take? | `ip route get 192.0.2.10` |
| Transport | Is the port open, and does it answer? | `ss -tln`, `nc -vz host 443` |
| Name | Does the name give the right address? | `dig`, `resolvectl query` |
| Encryption | Is the certificate valid for this name? | `openssl s_client` |
| Application | What does the service answer? | `curl -v` |
