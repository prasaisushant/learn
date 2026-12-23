---
title: "Exam map: CCNA, Network+, A+"
description: "Every subject of CCNA 200-301, Network+ N10-009 and the networking parts of A+, and the page that explains it."
sidebar:
  label: "Exam map"
  order: 98
---

Which page teaches which subject of the exam? Use this page in the last weeks: go through it line by line and ask yourself **"could I explain this to a colleague for two minutes?"** If not, open the page.

The subjects are written in our own short words. The official lists are the binding ones: [CCNA](https://learningnetwork.cisco.com/s/ccna-exam-topics), [Network+](https://www.comptia.org/en-us/certifications/network/), [A+](https://www.comptia.org/en-us/certifications/a/). Read the current one before you book.

:::note[What reading cannot replace]
- **CCNA:** you must type the commands of Cisco fast and without a template. Build every Cisco example of these pages in Packet Tracer. Our Cisco parts come from the documentation of Cisco, and were not run by us.
- **Network+ and A+:** tasks with pictures and drag and drop. Do some official sample questions, to know the form.
- **A+** also covers hardware, printers, telephones, Windows and more. This module contains **only its networking part**.
:::

## CCNA 200-301, version 2.0

Version 2.0 is examined from 3 February 2027, version 1.1 until 2 February 2027.

### Infrastructure and connectivity, 25%

| Subject of the exam | Page |
| --- | --- |
| Faults of cables and interfaces: errors, duplex, speed, transceivers | [Cables and ports](/networking/05-cables-and-ports/), [Troubleshooting](/networking/43-troubleshooting/) |
| Hypervisors, virtual machines, containers | [Containers and VMs](/networking/36-container-networking/) |
| IPv4 addresses and subnets | [IPv4 addresses](/networking/03-ipv4-addresses/), [Subnetting](/networking/04-subnetting/), [Practice: subnetting](/networking/93-practice-subnetting/) |
| IPv6 addresses, types, EUI-64 | [IPv6](/networking/13-ipv6/) |
| Wireless: channels, bands, SSID, security, access points | [Wi-Fi](/networking/08-wifi/) |
| Connectivity of clients on Windows, macOS, Linux | [IPv4 addresses](/networking/03-ipv4-addresses/), [Troubleshooting](/networking/43-troubleshooting/) |
| DHCP for IPv4: client, server and relay on IOS | [DHCP](/networking/20-dhcp/) |

### Switching and access, 25%

| Subject of the exam | Page |
| --- | --- |
| How a switch learns and forwards | [Ethernet, switches and ARP](/networking/06-ethernet-and-arp/) |
| VLANs, trunks, native VLAN, SVI | [VLANs](/networking/11-vlans/) |
| EtherChannel with LACP, layer 2 and 3 | [Loops and bundles](/networking/12-loops-and-bundles/) |
| Edge ports: VLAN, voice, PoE, LACP | [VLANs](/networking/11-vlans/), [Cables and ports](/networking/05-cables-and-ports/), [Loops and bundles](/networking/12-loops-and-bundles/) |
| Neighbours: CDP and LLDP | [Switches and routers](/networking/10-network-devices/) |
| Rapid PVST+, root bridge, PortFast, guards | [Loops and bundles](/networking/12-loops-and-bundles/) |
| Finding faults: logs, ping, extended ping, traceroute, captures | [Troubleshooting](/networking/43-troubleshooting/), [Packet capture](/networking/07-packet-capture/), [Routing](/networking/14-routing/) |

### IP routing, 20%

| Subject of the exam | Page |
| --- | --- |
| Reading a routing table, longest prefix, distance, metric | [Routing](/networking/14-routing/) |
| Static, default, host and floating routes, IPv4 and IPv6 | [Routing](/networking/14-routing/), [IPv6](/networking/13-ipv6/) |
| OSPFv2 and OSPFv3 in one area, network types, router ID | [OSPF](/networking/15-ospf/) |
| HSRP and VRRP | [Gateway redundancy](/networking/16-gateway-redundancy/) |

### Services and security, 20%

| Subject of the exam | Page |
| --- | --- |
| Local users, AAA, TACACS+ and RADIUS | [Switches and routers](/networking/10-network-devices/), [Local attacks and 802.1X](/networking/31-local-attacks/) |
| Copying files with SFTP and SCP, update of the system | [Switches and routers](/networking/10-network-devices/), [Mail, files and other services](/networking/25-mail-and-files/) |
| NAT and PAT | [NAT](/networking/23-nat/) |
| DNS records and lookups | [DNS](/networking/21-dns/) |
| IPsec: remote access and site-to-site | [IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/), [VPN and WireGuard](/networking/33-wireguard/) |
| Access lists: standard, extended, numbered, named | [Firewalls and ACLs](/networking/30-firewalls-and-acls/) |
| DHCP snooping, DAI, port security, storm control, RA guard | [Local attacks and 802.1X](/networking/31-local-attacks/) |

### AI and operations, 10%

| Subject of the exam | Page |
| --- | --- |
| AI and agents in network work, good prompts, protection of data | [Automation](/networking/40-automation/) |
| Ways of managing: device by device, controller, cloud | [Automation](/networking/40-automation/) |
| SNMP | [Time, logs and monitoring](/networking/24-monitoring/) |
| Syslog: severity and facility | [Time, logs and monitoring](/networking/24-monitoring/) |
| Ansible | [Automation](/networking/40-automation/) |

## CCNA 200-301, version 1.1: what it has in addition

| Subject of the exam | Page |
| --- | --- |
| Roles of routers, switches, firewalls, access points, controllers, endpoints, servers | [Switches and routers](/networking/10-network-devices/), [Home and small office](/networking/09-home-and-office/) |
| Topologies: two-tier, three-tier, spine-leaf, WAN, SOHO, cloud | [Network design](/networking/41-network-design/), [Cloud networking](/networking/38-cloud-networking/) |
| Kinds of cables, PoE | [Cables and ports](/networking/05-cables-and-ports/) |
| TCP and UDP | [TCP and UDP](/networking/18-tcp-and-udp/) |
| VRF, virtualization | [Routing](/networking/14-routing/), [Containers and VMs](/networking/36-container-networking/) |
| Access points: modes, wireless controllers, management access | [Wi-Fi](/networking/08-wifi/) |
| NTP client and server | [Time, logs and monitoring](/networking/24-monitoring/) |
| QoS: classification, marking, queuing, shaping, policing | [QoS and multicast](/networking/39-qos-and-multicast/) |
| SSH for administration, TFTP and FTP | [Switches and routers](/networking/10-network-devices/), [Mail, files and other services](/networking/25-mail-and-files/) |
| Threats, vulnerabilities, physical protection, passwords, MFA | [Network defence](/networking/32-network-defence/), [Local attacks and 802.1X](/networking/31-local-attacks/) |
| WPA, WPA2, WPA3 | [Wi-Fi](/networking/08-wifi/) |
| Controller networks, underlay, overlay, fabric, APIs | [Automation](/networking/40-automation/), [Tunnels and overlays](/networking/35-tunnels-and-overlays/) |
| REST, CRUD, HTTP methods, JSON | [Automation](/networking/40-automation/), [HTTP](/networking/26-http/) |
| Terraform | [Automation](/networking/40-automation/) |

## Network+ N10-009

### 1. Networking concepts, 23%

| Subject of the exam | Page |
| --- | --- |
| OSI model | [Layers: OSI and TCP/IP](/networking/02-layers/) |
| Devices, applications and functions: router, IDS/IPS, load balancer, proxy, NAS, SAN, CDN, VPN, QoS, TTL | [Switches and routers](/networking/10-network-devices/), [Network defence](/networking/32-network-defence/), [Load balancing](/networking/29-load-balancing/), [Mail, files and other services](/networking/25-mail-and-files/), [VPN and WireGuard](/networking/33-wireguard/), [QoS and multicast](/networking/39-qos-and-multicast/), [Layers: OSI and TCP/IP](/networking/02-layers/) |
| Cloud: NFV, VPC, gateways, models, elasticity | [Cloud networking](/networking/38-cloud-networking/), [Containers and VMs](/networking/36-container-networking/) |
| Ports and protocols, ICMP, GRE, IPsec, kinds of traffic | [Mail, files and other services](/networking/25-mail-and-files/), [TCP and UDP](/networking/18-tcp-and-udp/), [Tunnels and overlays](/networking/35-tunnels-and-overlays/), [IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/), [What is a network?](/networking/01-what-is-a-network/) |
| Cables, connectors, transceivers | [Cables and ports](/networking/05-cables-and-ports/) |
| Topologies and architectures | [Network design](/networking/41-network-design/), [What is a network?](/networking/01-what-is-a-network/) |
| IPv4 addresses, private and public, classes, VLSM | [IPv4 addresses](/networking/03-ipv4-addresses/), [Subnetting](/networking/04-subnetting/) |
| SDN, SD-WAN, VXLAN, zero trust, SASE, IaC, IPv6 | [Tunnels and overlays](/networking/35-tunnels-and-overlays/), [Network design](/networking/41-network-design/), [Network defence](/networking/32-network-defence/), [Automation](/networking/40-automation/), [IPv6](/networking/13-ipv6/) |

### 2. Network implementation, 20%

| Subject of the exam | Page |
| --- | --- |
| Static routes, BGP, EIGRP, OSPF, route selection | [Routing](/networking/14-routing/), [BGP and the internet](/networking/17-bgp/), [OSPF](/networking/15-ospf/) |
| Address translation, FHRP, virtual address, subinterfaces | [NAT](/networking/23-nat/), [Gateway redundancy](/networking/16-gateway-redundancy/), [VLANs](/networking/11-vlans/) |
| VLANs, spanning tree, link aggregation, speed, duplex, MTU, jumbo frames | [VLANs](/networking/11-vlans/), [Loops and bundles](/networking/12-loops-and-bundles/), [Cables and ports](/networking/05-cables-and-ports/), [TCP speed](/networking/19-tcp-performance/) |
| Wireless: channels, bands, SSID, antennas, authentication | [Wi-Fi](/networking/08-wifi/) |
| Physical installation: MDF, IDF, racks, power, climate, fire | [Network operations](/networking/42-network-operations/), [Cables and ports](/networking/05-cables-and-ports/) |

### 3. Network operations, 19%

| Subject of the exam | Page |
| --- | --- |
| Documentation, IPAM, SLA, survey, life cycle, change, configuration | [Network operations](/networking/42-network-operations/) |
| SNMP, flow data, captures, baselines, log collection, SIEM, port mirroring | [Time, logs and monitoring](/networking/24-monitoring/), [Packet capture](/networking/07-packet-capture/) |
| Disaster recovery: RPO, RTO, MTTR, MTBF, sites, tests | [Network operations](/networking/42-network-operations/) |
| DHCP, SLAAC, DNS, DNSSEC, DoH, DoT, NTP, PTP, NTS | [DHCP](/networking/20-dhcp/), [IPv6](/networking/13-ipv6/), [DNS](/networking/21-dns/), [DNS, own zones and DNSSEC](/networking/22-dns-advanced/), [Time, logs and monitoring](/networking/24-monitoring/) |
| Access and administration: VPN, SSH, console, API, jump box, in-band and out-of-band | [VPN and WireGuard](/networking/33-wireguard/), [IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/), [Switches and routers](/networking/10-network-devices/), [Network operations](/networking/42-network-operations/) |

### 4. Network security, 14%

| Subject of the exam | Page |
| --- | --- |
| Encryption, certificates, identity, MFA, SSO, LDAP, SAML, physical security, honeypot, terms, laws | [TLS](/networking/27-tls/), [Certificates](/networking/28-certificates/), [Local attacks and 802.1X](/networking/31-local-attacks/), [Network defence](/networking/32-network-defence/) |
| IoT, OT, guests, own devices: segmentation | [Network defence](/networking/32-network-defence/), [VLANs](/networking/11-vlans/) |
| Attacks: DDoS, VLAN hopping, MAC flooding, ARP and DNS poisoning, rogue devices, evil twin, on-path, social engineering, malware | [Local attacks and 802.1X](/networking/31-local-attacks/), [Network defence](/networking/32-network-defence/), [DNS, own zones and DNSSEC](/networking/22-dns-advanced/) |
| Hardening, NAC, 802.1X, port security, ACL, URL and content filters, zones | [Local attacks and 802.1X](/networking/31-local-attacks/), [Firewalls and ACLs](/networking/30-firewalls-and-acls/), [Network defence](/networking/32-network-defence/) |

### 5. Network troubleshooting, 24%

| Subject of the exam | Page |
| --- | --- |
| The method in seven steps | [Troubleshooting](/networking/43-troubleshooting/) |
| Cables, interfaces, PoE, transceivers | [Cables and ports](/networking/05-cables-and-ports/), [Troubleshooting](/networking/43-troubleshooting/) |
| Spanning tree, wrong VLAN, ACL, routes, address pool, gateway, duplicate address, mask | [Loops and bundles](/networking/12-loops-and-bundles/), [Troubleshooting](/networking/43-troubleshooting/), [DHCP](/networking/20-dhcp/) |
| Performance: congestion, latency, loss, jitter, wireless problems | [TCP speed](/networking/19-tcp-performance/), [QoS and multicast](/networking/39-qos-and-multicast/), [Wi-Fi](/networking/08-wifi/), [Troubleshooting](/networking/43-troubleshooting/) |
| Tools: ping, traceroute, nslookup, dig, tcpdump, Nmap, toner, tester, taps, show commands | [Troubleshooting](/networking/43-troubleshooting/), [Packet capture](/networking/07-packet-capture/), [Network defence](/networking/32-network-defence/), [Switches and routers](/networking/10-network-devices/) |

## A+, networking parts

| Subject of the exam | Page |
| --- | --- |
| 220-1201: ports and protocols | [Mail, files and other services](/networking/25-mail-and-files/), [TCP and UDP](/networking/18-tcp-and-udp/) |
| 220-1201: network hardware, PoE, cable modem, DSL, ONT, network card | [Switches and routers](/networking/10-network-devices/), [Home and small office](/networking/09-home-and-office/), [Cables and ports](/networking/05-cables-and-ports/), [What is a network?](/networking/01-what-is-a-network/) |
| 220-1201: wireless, Bluetooth, NFC, RFID | [Wi-Fi](/networking/08-wifi/) |
| 220-1201: server roles, internet appliances, SCADA, IoT | [Home and small office](/networking/09-home-and-office/), [Mail, files and other services](/networking/25-mail-and-files/) |
| 220-1201: DNS records, DHCP, VLAN, VPN | [DNS](/networking/21-dns/), [DHCP](/networking/20-dhcp/), [VLANs](/networking/11-vlans/), [VPN and WireGuard](/networking/33-wireguard/) |
| 220-1201: mail protection with SPF, DKIM, DMARC | [Mail, files and other services](/networking/25-mail-and-files/) |
| 220-1201: SOHO network, addresses, APIPA | [Home and small office](/networking/09-home-and-office/), [IPv4 addresses](/networking/03-ipv4-addresses/) |
| 220-1201: kinds of internet access and networks | [Home and small office](/networking/09-home-and-office/), [What is a network?](/networking/01-what-is-a-network/) |
| 220-1201: network tools | [Cables and ports](/networking/05-cables-and-ports/), [Troubleshooting](/networking/43-troubleshooting/) |
| 220-1201: network faults | [Troubleshooting](/networking/43-troubleshooting/), [Wi-Fi](/networking/08-wifi/) |
| 220-1202: network commands and settings of Windows | [Troubleshooting](/networking/43-troubleshooting/), [IPv4 addresses](/networking/03-ipv4-addresses/), [Home and small office](/networking/09-home-and-office/), [Firewalls and ACLs](/networking/30-firewalls-and-acls/), [HTTP](/networking/26-http/) |
| 220-1202: protection of wireless and of home routers | [Wi-Fi](/networking/08-wifi/), [Home and small office](/networking/09-home-and-office/) |
| 220-1201: virtual machines, purposes and needs, VDI, containers | [Containers and VMs](/networking/36-container-networking/) |
| 220-1201: cloud models, shared and dedicated, metered, elasticity, file synchronization | [Cloud networking](/networking/38-cloud-networking/) |
| 220-1202: social engineering, attacks | [Local attacks and 802.1X](/networking/31-local-attacks/), [Network defence](/networking/32-network-defence/) |
| 220-1202: Windows firewall, profiles, shares, permissions, printers, workgroup and domain | [Firewalls and ACLs](/networking/30-firewalls-and-acls/), [Mail, files and other services](/networking/25-mail-and-files/) |
| 220-1202: remote access: RDP, VNC, SSH, RMM, WinRM, screen sharing | [Mail, files and other services](/networking/25-mail-and-files/) |
| 220-1202: passwords, brute force, MFA, one-time codes, Kerberos, RADIUS, TACACS+ | [Network defence](/networking/32-network-defence/), [Local attacks and 802.1X](/networking/31-local-attacks/) |

## A plan for the last two weeks

| Day | What |
| --- | --- |
| 1 | The [practice exam](/networking/90-practice-ccna/) of your certificate, without notes. Write down the weak parts |
| 2 to 7 | Each day one weak part: page, lab, quiz. And ten [subnetting drills](/networking/93-practice-subnetting/) every day |
| 8 | The [final lab](/networking/43-troubleshooting/#demo-lab): six of the twelve faults |
| 9 | The practice exam again |
| 10 to 12 | This map, line by line, explained aloud |
| 13 | [Cheat sheet](/networking/99-cheat-sheet/), port table, one official sample exam |
| 14 | Free. Sleep helps more than one more page |

The other two exams: [Network+](/networking/91-practice-network-plus/), [A+](/networking/92-practice-a-plus/).
