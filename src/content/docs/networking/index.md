---
title: Networking
description: How traffic moves between systems, from subnets and routing to DNS, TLS and load balancing.
sidebar:
  label: Overview
  order: 0
---

Networking problems are easier to solve one layer at a time. Find the lowest
layer that is broken, fix it, then move up.

## Troubleshooting by layer

| Layer | Question to answer | Linux command |
| --- | --- | --- |
| Link | Is the interface up? | `ip -br link` |
| Neighbour | Can I resolve the next hop's MAC address? | `ip neigh` |
| Address | Do I have the right address and prefix? | `ip -br addr` |
| Route | Which path will this packet take? | `ip route get 192.0.2.10` |
| Transport | Is the port open and answering? | `ss -tlnp`, `nc -vz host 443` |
| Name | Does the name resolve to the right address? | `dig`, `resolvectl query` |
| Encryption | Is the certificate valid for this name? | `openssl s_client` |
| Application | What does the service reply? | `curl -v` |

## Topics

| Topic | What it covers |
| --- | --- |
| Addressing | IPv4 and IPv6, prefixes, subnetting, address planning |
| Switching | MAC learning, VLANs, trunks, spanning tree, link aggregation |
| Routing | Route selection, static routes, OSPF, BGP |
| Transport | TCP handshake, retransmission, congestion, UDP, MTU |
| Core services | DHCP, DNS, NTP, NAT |
| Web protocols | HTTP versions, TLS handshake, certificates |
| Traffic control | Firewalls, `nftables`, VPNs, load balancing, proxies |
| Container networking | Network namespaces, bridges, overlays, Kubernetes services |
| Packet analysis | Capturing and reading traffic with `tcpdump` and Wireshark |
