---
title: Networking cheat sheet
description: "The whole module on one page: layers, subnets, ports, commands, routing distances, spanning tree, Wi-Fi, security, faults."
sidebar:
  label: Cheat sheet
  order: 99
---

One page to print. Every line has a page behind it that explains it.

## Layers

| Nr. | Name | Unit | Address | Devices | Examples |
| --- | --- | --- | --- | --- | --- |
| 7 | Application | Data | Name, URL | Proxy, WAF | HTTP, DNS, SMTP |
| 6 | Presentation | Data | | | TLS, JPEG |
| 5 | Session | Data | | | Sessions, NetBIOS |
| 4 | Transport | Segment, datagram | Port | Load balancer L4 | TCP, UDP |
| 3 | Network | Packet | IP address | Router | IP, ICMP, OSPF |
| 2 | Data link | Frame | MAC address | Switch, access point | Ethernet, ARP, VLAN |
| 1 | Physical | Bits | | Hub, cable, repeater | 1000BASE-T |

At each router: new MAC addresses, TTL minus 1. IP addresses stay, except with NAT. ([Layers](/networking/02-layers/))

## Subnets

| Prefix | Mask | Block | Hosts |
| --- | --- | --- | --- |
| /20 | 255.255.240.0 | 16 (third place) | 4094 |
| /21 | 255.255.248.0 | 8 (third place) | 2046 |
| /22 | 255.255.252.0 | 4 (third place) | 1022 |
| /23 | 255.255.254.0 | 2 (third place) | 510 |
| /24 | 255.255.255.0 | 256 | 254 |
| /25 | 255.255.255.128 | 128 | 126 |
| /26 | 255.255.255.192 | 64 | 62 |
| /27 | 255.255.255.224 | 32 | 30 |
| /28 | 255.255.255.240 | 16 | 14 |
| /29 | 255.255.255.248 | 8 | 6 |
| /30 | 255.255.255.252 | 4 | 2 |

Hosts = 2 to the power of the host bits, minus 2. Wildcard = 255.255.255.255 minus mask. ([Subnetting](/networking/04-subnetting/))

| Special IPv4 | | Special IPv6 | |
| --- | --- | --- | --- |
| 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 | Private | `fc00::/7` | Unique local |
| 169.254.0.0/16 | APIPA: no DHCP | `fe80::/10` | Link-local |
| 127.0.0.0/8 | Myself | `::1` | Myself |
| 100.64.0.0/10 | CGNAT | `2000::/3` | Global unicast |
| 224.0.0.0/4 | Multicast | `ff00::/8` | Multicast |

## Ports

| Port | Service | Port | Service |
| --- | --- | --- | --- |
| 20, 21 | FTP | 389 | LDAP |
| 22 | SSH, SFTP, SCP | 443 | HTTPS |
| 23 | Telnet | 445 | SMB |
| 25 | SMTP | 465, 587 | SMTP of users, encrypted |
| 49 | TACACS+ | 514 (UDP) | Syslog |
| 53 | DNS | 636 | LDAPS |
| 67, 68 (UDP) | DHCP server, client | 993, 995 | IMAPS, POP3S |
| 69 (UDP) | TFTP | 1433 | SQL Server |
| 80 | HTTP | 1812, 1813 (UDP) | RADIUS |
| 88 | Kerberos | 3306, 5432 | MySQL, PostgreSQL |
| 110 | POP3 | 3389 | RDP |
| 123 (UDP) | NTP | 4789 (UDP) | VXLAN |
| 137 to 139 | NetBIOS | 5060, 5061 | SIP |
| 143 | IMAP | 500, 4500 (UDP) | IPsec: IKE, NAT-T |
| 161, 162 (UDP) | SNMP, traps | 51820 (UDP) | WireGuard |
| 179 | BGP | 853 | DNS over TLS |

IP protocols without ports: ICMP 1, TCP 6, UDP 17, GRE 47, ESP 50, AH 51, OSPF 89, VRRP 112. ([Port table](/networking/25-mail-and-files/))

## The first two minutes of a fault

| Question | Linux | Windows | Cisco |
| --- | --- | --- | --- |
| Link? | `ip -br link` | Adapter status | `show ip int brief` |
| Address? | `ip -br addr` | `ipconfig /all` | `show ip int brief` |
| Route? | `ip route get TARGET` | `route print` | `show ip route` |
| Gateway? | `ping GATEWAY`, `ip neigh` | `ping`, `arp -a` | `show ip arp` |
| Outside? | `ping 1.1.1.1`, `mtr -n` | `tracert -d` | `traceroute` |
| Name? | `dig NAME` | `nslookup NAME` | |
| Port? | `nc -vz HOST PORT` | `Test-NetConnection HOST -Port N` | `telnet HOST PORT` |
| Web? | `curl -v URL` | `curl -v URL` | |
| Who listens? | `ss -tulpn` | `netstat -ano` | |
| Packets? | `tcpdump -ni IF host X` | Wireshark | mirror port |

**Refused** = no program. **Timeout** = firewall, or way there or back. **Host unreachable from myself** = ARP. **Hangs at big packets** = MTU.

**The seven steps:** identify, theory, test, plan, implement or escalate, verify and prevent, document. ([Troubleshooting](/networking/43-troubleshooting/))

## Routing

1. Longest prefix. 2. Lowest administrative distance. 3. Lowest metric.

| Source | Distance (Cisco) | Metric |
| --- | --- | --- |
| Connected | 0 | |
| Static | 1 | |
| eBGP | 20 | Path attributes |
| EIGRP | 90 | Bandwidth and delay |
| OSPF | 110 | Cost |
| RIP | 120 | Hops, up to 15 |
| iBGP | 200 | Path attributes |

**OSPF neighbours need the same:** area, network and mask, hello and dead timer, authentication, MTU; and **different** router IDs. ([OSPF](/networking/15-ospf/))

**Gateway redundancy:** HSRP (Cisco, active and standby, priority 100), VRRP (open, master and backup, priority 100). The higher priority wins. ([Gateway redundancy](/networking/16-gateway-redundancy/))

## Switching

- Learn the source MAC, forward to the target MAC, flood if unknown.
- **Access port:** one VLAN, no tag. **Trunk:** many VLANs, 802.1Q tag. The native VLAN is untagged.
- **Spanning tree:** root = lowest bridge ID; root port = cheapest way to the root; one designated port per segment; the rest blocks.
- **PortFast + BPDU guard** at ports of end devices. **Root guard** towards foreign switches.
- **LACP:** active + active, or active + passive. ([Loops and bundles](/networking/12-loops-and-bundles/))

## Cables and Wi-Fi

| Cable | Speed and length |
| --- | --- |
| Cat 5e | 1 Gbit/s, 100 m |
| Cat 6 | 10 Gbit/s up to 55 m |
| Cat 6A | 10 Gbit/s, 100 m |
| Cat 8 | 40 Gbit/s, 30 m |
| Multimode (SR) | Some hundred metres, 850 nm |
| Single-mode (LR) | 10 km and more, 1310 or 1550 nm |

PoE at the switch port: 802.3af 15.4 W, at 30 W, bt 60 or 90 W.

| Wi-Fi | Standard | Bands |
| --- | --- | --- |
| 4 | 802.11n | 2.4, 5 |
| 5 | 802.11ac | 5 |
| 6 / 6E | 802.11ax | 2.4, 5 / also 6 |
| 7 | 802.11be | 2.4, 5, 6 |

2.4 GHz: only channels 1, 6, 11. Good signal: better than -67 dBm. ([Wi-Fi](/networking/08-wifi/))

## Services

- **DHCP:** Discover, Offer, Request, Acknowledge. Relay: `ip helper-address`.
- **DNS:** A, AAAA, CNAME, MX, NS, SOA, PTR, TXT, SRV, CAA.
- **NAT:** source NAT/PAT for the way out, destination NAT for port forwarding.
- **Syslog:** 0 emergency, 1 alert, 2 critical, 3 error, 4 warning, 5 notice, 6 informational, 7 debug.
- **HTTP:** 2xx good, 3xx elsewhere, 4xx your fault, 5xx the server's fault.
- **TCP:** SYN, SYN-ACK, ACK. End: FIN, ACK, FIN, ACK. RST: over at once.
- **QoS:** voice EF 46, below 150 ms one way, below 30 ms jitter, below 1% loss.

## Security

- **CIA:** confidentiality, integrity, availability.
- **ACL:** from top to bottom, first match wins, invisible "deny any" at the end. Standard close to the target, extended close to the source.
- **Switch:** port security, DHCP snooping, then DAI, storm control, RA guard, 802.1X.
- **RADIUS:** UDP, hides only the password. **TACACS+:** TCP 49, encrypts all, separates the three A.
- **VPN:** IPsec (IKE UDP 500/4500, ESP), WireGuard (UDP), OpenVPN (UDP 1194).
- **Certificate check:** name, date, chain up to a trusted root. ([Certificates](/networking/28-certificates/))

## Recovery

**RPO:** how much data may be lost. **RTO:** how long may it take. **MTTR:** mean time to repair. **MTBF:** mean time between failures. Sites: cold, warm, hot.
