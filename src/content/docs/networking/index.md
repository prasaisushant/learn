---
title: Networking
description: How data moves between computers, from the first cable to routing, DNS, TLS, VPNs, containers and the cloud. From beginner to expert.
sidebar:
  label: Overview
  order: 0
---

Almost every fault in modern systems passes through a network: a page that does not open, a database that is "slow", a container that cannot find its neighbour. These notes explain how the pieces work, how to look at them, and how to repair them.

## How to use these notes

The pages go from beginner to expert. **If you have never learned anything about networks, begin with [What is a network?](/networking/01-what-is-a-network/) and read in order.** You need nothing before it. For the labs, you need a small Linux machine. The Linux notes show how to [get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice).

Each page has the same parts:

1. A comparison from everyday life and a picture.
2. The details, with real output and an explanation of every field.
3. A worked example and a lab. The labs build whole networks, with switches and routers, inside one Linux machine.
4. Exercises and a broken network to repair. The solutions are hidden until you open them.
5. A quiz that checks your answers, and questions as in a job interview.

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

## Topics

### Basics

| Page | What it covers |
| --- | --- |
| [What is a network?](/networking/01-what-is-a-network/) | Start here: devices, addresses, ports, client and server, bandwidth and latency, first commands |
| [Layers](/networking/02-layers/) | OSI and TCP/IP, how a message is packed and unpacked |
| [IPv4 addresses](/networking/03-ipv4-addresses/) | Binary numbers, masks, private and special addresses, settings on all systems |
| [Subnetting](/networking/04-subnetting/) | Dividing networks, a method for the head, planning, summaries, wildcard masks |
| [Cables and ports](/networking/05-cables-and-ports/) | Copper, fibre, plugs, modules, PoE, duplex, error counters, tools |
| [Ethernet and ARP](/networking/06-ethernet-and-arp/) | Frames, MAC addresses, how a switch learns, ARP |
| [Reading packets](/networking/07-packet-capture/) | tcpdump, Wireshark, tshark, filters |
| [Wi-Fi](/networking/08-wifi/) | Channels, standards, security, roaming, controllers, faults |
| [Home and small office](/networking/09-home-and-office/) | Ways to the internet, the router box, safe setup, port forwarding, server roles |

### Switching and routing

| Page | What it covers |
| --- | --- |
| [Switches and routers](/networking/10-network-devices/) | The command line of network devices, saving, users, AAA, updates, LLDP and CDP |
| [VLANs](/networking/11-vlans/) | Several networks on one switch, trunks, native VLAN, routing between VLANs |
| [Loops and bundles](/networking/12-loops-and-bundles/) | Broadcast storms, spanning tree and its protections, LACP |
| [IPv6](/networking/13-ipv6/) | Addresses, neighbour discovery, SLAAC, DHCPv6, living with IPv4 |
| [Routing](/networking/14-routing/) | Routing tables, static and floating routes, policy routing, VRF, traceroute |
| [OSPF](/networking/15-ospf/) | Link state, neighbours, costs, areas, and RIP and EIGRP in short |
| [Gateway redundancy](/networking/16-gateway-redundancy/) | VRRP, HSRP, tracking, split brain |
| [BGP and the internet](/networking/17-bgp/) | Autonomous systems, choice of the path, steering, filters, RPKI |

### Transport and services

| Page | What it covers |
| --- | --- |
| [TCP and UDP](/networking/18-tcp-and-udp/) | Ports, handshake, repeats, states, refused and timeout, `ss` |
| [TCP speed](/networking/19-tcp-performance/) | Windows, bandwidth and delay, congestion, bufferbloat, MTU black holes |
| [DHCP](/networking/20-dhcp/) | The four messages, leases, options, relay, reservations |
| [DNS](/networking/21-dns/) | Resolvers and authoritative servers, record types, `dig` line by line |
| [DNS, own zones and DNSSEC](/networking/22-dns-advanced/) | Zone files, transfers, signatures, DoT and DoH, split DNS |
| [NAT](/networking/23-nat/) | Source and destination NAT, PAT, connection table, hairpin, CGNAT, NAT64 |
| [Time, logs and monitoring](/networking/24-monitoring/) | NTP, SNMP, syslog, flow data, port mirroring, alarms |
| [Mail, files and other services](/networking/25-mail-and-files/) | SMTP, SPF, DKIM, DMARC, FTP, TFTP, SMB, LDAP, SIP, the port table |

### Web, security and VPN

| Page | What it covers |
| --- | --- |
| [HTTP](/networking/26-http/) | Requests, status codes, headers, caches, HTTP/2 and HTTP/3, reverse proxies, `curl` |
| [TLS](/networking/27-tls/) | Encryption, the handshake, SNI, versions, finding faults with `openssl` |
| [Certificates](/networking/28-certificates/) | CAs, chains, an own CA, Let's Encrypt, mTLS, revocation |
| [Load balancing](/networking/29-load-balancing/) | Layer 4 and 7, algorithms, health checks, sessions, draining, CDN |
| [Firewalls and ACLs](/networking/30-firewalls-and-acls/) | Zones, screened subnet, nftables on a router, Cisco access lists, wildcard masks |
| [Local attacks and 802.1X](/networking/31-local-attacks/) | ARP spoofing, port security, DHCP snooping, DAI, RADIUS, TACACS+ |
| [Network defence](/networking/32-network-defence/) | Risk, scans, DDoS, IDS and IPS, segmentation, zero trust, SASE, laws |
| [VPN and WireGuard](/networking/33-wireguard/) | Remote access, site-to-site, keys, AllowedIPs, silent faults |
| [IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/) | IKEv2, ESP, phases, traffic selectors, strongSwan, Cisco, OpenVPN |

### Virtual networks, cloud and operations

| Page | What it covers |
| --- | --- |
| [Tunnels and overlays](/networking/35-tunnels-and-overlays/) | GRE, VXLAN, EVPN, MPLS, SD-WAN, MTU in tunnels |
| [Container networks](/networking/36-container-networking/) | Namespaces, veth, bridges, Docker networks, ports and names |
| [Kubernetes networks](/networking/37-kubernetes-networking/) | Pods, Services, DNS, Ingress and Gateway, network policies |
| [Cloud networks](/networking/38-cloud-networking/) | VPC, subnets, gateways, security groups, service models, connections to the company |
| [QoS and multicast](/networking/39-qos-and-multicast/) | Queues, marking, shaping and policing, voice, IGMP, PIM |
| [Automation](/networking/40-automation/) | APIs, JSON, YAML, SDN, Ansible, Terraform, Git, AI helpers |
| [Network design](/networking/41-network-design/) | Topologies, tiers, spine and leaf, redundancy, planning an office |
| [Network operations](/networking/42-network-operations/) | Documentation, racks, power, changes, life cycle, recovery |
| [Troubleshooting](/networking/43-troubleshooting/) | The seven steps, tools on every system, symptom tables, a final lab with twelve faults |
| [One request, packet by packet](/networking/44-one-request/) | Everything together: what happens when you open a website |

### Exams and reference

| Page | What it covers |
| --- | --- |
| [Practice exam: CCNA](/networking/90-practice-ccna/) | 60 questions in six parts |
| [Practice exam: Network+](/networking/91-practice-network-plus/) | 50 questions in five parts |
| [Practice exam: A+ networking](/networking/92-practice-a-plus/) | 40 questions on the networking parts |
| [Practice: subnetting](/networking/93-practice-subnetting/) | 40 short tasks |
| [Exam map](/networking/98-exam-map/) | Which page teaches which subject of the exams |
| [Cheat sheet](/networking/99-cheat-sheet/) | The whole module on one page |
