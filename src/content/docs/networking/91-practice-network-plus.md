---
title: "Practice exam: Network+ style"
description: "Fifty questions in the style of CompTIA Network+, sorted by its five domains, with explanations."
sidebar:
  label: "Practice exam: Network+"
  order: 91
---

These are **our own questions**, not questions from the real exam. Network+ (N10-009) has at most 90 questions in 90 minutes, and you pass with 720 on a scale from 100 to 900. Some questions are small practical tasks: put devices into a plan, sort ports, find a fault.

**How to use this page:** 50 minutes, no notes. Below 8 of 10 in one part, read its pages again. CompTIA likes the words **best, first, next, most likely**. Read them twice: often two answers are correct, but only one is the *best* or *first*.

## Part 1: Networking concepts

Pages: [Layers](/networking/02-layers/), [Devices](/networking/10-network-devices/), [Ports](/networking/25-mail-and-files/), [Cloud](/networking/38-cloud-networking/), [Design](/networking/41-network-design/), [Kinds of traffic](/networking/01-what-is-a-network/), [Zero trust](/networking/32-network-defence/), [VXLAN](/networking/35-tunnels-and-overlays/), [NFV](/networking/36-container-networking/).

```quiz
? On which OSI layer does a router work? Type the number.
= 3
! Switch: layer 2. Load balancer: 4 or 7.

? Which port does RDP use? Type the number.
= 3389
! Remote desktop of Windows, TCP and UDP.

? Which two ports does SNMP use?
+ 161 and 162
- 67 and 68
- 20 and 21
! 161 for questions, 162 for traps.

? Secure LDAP uses port:
- 389
+ 636
- 443
! 389 is LDAP without TLS at the start.

? A company rents virtual servers and installs the operating system updates itself. Which service model is it?
+ IaaS
- PaaS
- SaaS
! With PaaS, the provider looks after the system, with SaaS after everything.

? Which kind of traffic goes to the nearest one of several servers with the same address?
- Multicast
+ Anycast
- Broadcast
! DNS root servers and CDNs use it.

? Which design has two layers, where each switch below is connected to each switch above?
- Three-tier
+ Spine and leaf
- Ring
! Good for traffic between servers (east-west).

? Which part of zero trust is most important?
- Everything inside the firewall is trusted
+ Every access is checked, wherever it comes from
- There are no passwords
! "Never trust, always verify."

? Which function is replaced by software on normal servers with NFV?
+ Firewalls, routers and load balancers
- Cables
- Only printers
! Network functions virtualization.

? What allows two data centres to have the same layer 2 network over an IP network? Type the abbreviation.
~ vxlan
! Layer 2 frames are packed into UDP, port 4789.
```

## Part 2: Network implementation

Pages: [Routing](/networking/14-routing/), [BGP](/networking/17-bgp/), [VLANs](/networking/11-vlans/), [Wi-Fi](/networking/08-wifi/), [Operations](/networking/42-network-operations/).

```quiz
? Which routing protocol connects autonomous systems on the internet? Type the abbreviation.
~ bgp
! It uses TCP port 179.

? A router has one physical port but must connect three VLANs. What do you use?
- Three static routes
+ Subinterfaces
- Port security
! Router on a stick, with 802.1Q tags.

? A telephone and a PC share one switch port. How do you separate them?
- With two IP addresses on the PC
+ With a voice VLAN
- With a longer cable
! The telephone tags its frames, the PC does not.

? What do you need for frames with 9000 bytes?
+ Jumbo frames, with the same MTU on all devices on the way
- A faster cable
- Half duplex
! One device with 1500 is enough to break it.

? In a large hall, clients shall change between access points without interruption. What must be equal?
- The channel
+ The SSID and the security settings
- The BSSID
! Neighbouring access points use different channels.

? Which antenna do you use for a link between two buildings?
- Omnidirectional
+ Directional
- None
! The power goes in one direction.

? Which room is the central point where the line of the provider usually ends?
- IDF
+ MDF
- NOC
! IDFs are the distribution rooms on the floors.

? Air flow: one switch blows from the ports to the power supply, the next the other way round. What is the risk?
+ It sucks in the warm air of the other
- It loses its configuration
- None
! Order devices with port-side intake or exhaust so that they fit.

? A device shall survive a power cut of ten minutes. What do you need?
- PDU
+ UPS
- PoE
! A PDU only distributes. A generator is for hours.

? Which WLAN security uses SAE instead of a simple pre-shared key exchange? Type it.
~ wpa3
! It protects against offline guessing.
```

## Part 3: Network operations

Pages: [Monitoring](/networking/24-monitoring/), [Operations](/networking/42-network-operations/), [DHCP](/networking/20-dhcp/), [DNS](/networking/22-dns-advanced/).

```quiz
? What does RPO describe?
+ How much data, measured in time, may be lost at most
- How long the recovery may take at most
- The mean time between two failures
! RTO is the time until it works again.

? A second site has rooms and power, but no devices. What is it?
- Hot site
- Warm site
+ Cold site
! Cheap, but it takes days or weeks.

? The team talks through a disaster at a table. What is it called?
+ Tabletop exercise
- Failover test
- Penetration test
! Nothing is really switched off.

? Which document describes the agreed availability with a provider? Type the abbreviation.
~ sla
! Service level agreement.

? Which tool shows which device talked with whom, and how much, without storing the content?
- Packet capture
+ Flow data
- Syslog
! NetFlow, IPFIX, sFlow.

? What gives a DHCP client always the same address, without setting it by hand?
- Exclusion
+ Reservation
- Relay
! Linked to the MAC address.

? What does DNSSEC protect?
- That nobody can read the questions
+ That answers are genuine and unchanged
- That the server is always reachable
! DoT and DoH protect against reading along.

? A maker gives no more security updates for a switch. Which date has passed?
- End of sale only
+ End of support
- End of the lease
! After the end of sale there are still updates for some years. After the end of support: replace it.

? Which access still works if the network itself is down?
- In-band, by SSH over the normal network
+ Out-of-band, for example over a console server with a mobile line
- By VPN over the same router
! A separate way for administration.

? What must exist before a change is made?
- Only a new cable
+ An approved request with a plan for going back
- An outage
! Change management: request, risk, approval, window, rollback, documentation.
```

## Part 4: Network security

Pages: [Local attacks](/networking/31-local-attacks/), [Network defence](/networking/32-network-defence/), [Firewalls](/networking/30-firewalls-and-acls/).

```quiz
? What does the A in the CIA triad stand for? Type it.
~ availability
! Confidentiality, integrity, availability.

? An access point has the same SSID as the company, but belongs to an attacker. What is it?
- Rogue DHCP
+ Evil twin
- VLAN hopping
! A rogue access point is any that is not allowed; an evil twin imitates.

? Somebody follows an employee through the secured door. What is it called?
- Phishing
+ Tailgating
- Shoulder surfing
! Against it: access control vestibule.

? Which one is multifactor?
- Password and PIN
+ Password and code from a hardware key
- Fingerprint and face
! Two different kinds: know, have, are.

? Which protocol lets you sign in to web applications with the company account, using XML messages?
+ SAML
- SNMP
- TACACS+
! Often called single sign-on.

? Public servers stand between two firewalls, separated from the internal network. What is this area called?
+ Screened subnet
- Honeypot
- Guest network
! The old name is DMZ.

? A system that shall attract attackers so that you can watch them is a:
- Jump box
+ Honeypot
- Proxy
! Several together are a honeynet.

? Which standard asks for a login at the switch port before the device may enter the network?
~ 802.1x
! Supplicant, authenticator, authentication server.

? What is a vulnerability, in contrast to a threat?
+ A weakness
- An attacker
- The damage
! Risk is the probability and damage if a threat meets a vulnerability.

? Devices of a factory (OT) must be protected, but get no updates. What is the best measure?
- Antivirus on each device
+ Own segment with strict rules
- Longer passwords only
! Segmentation limits who can reach them.
```

## Part 5: Network troubleshooting

Page: [Troubleshooting](/networking/43-troubleshooting/).

```quiz
? What is the first step?
- Establish a theory
+ Identify the problem
- Test the theory
! Collect information, ask users, ask for changes.

? The theory is wrong. What next?
+ Establish a new theory, or escalate
- Implement it anyway
- Document and close
! Do not change anything without a confirmed cause.

? A new camera on the last free PoE port does not start. All other cameras work. What is most likely?
- Wrong DNS server
+ The power budget of the switch is used up
- Duplicate address
! Add up the watts and compare with the budget.

? A fibre link stays dark, the light of both transceivers is good. What do you do first?
- Replace the switch
+ Swap the two fibres at one end
- Change the VLAN
! TX must meet RX.

? New clients get no address, old ones work. What is most likely?
- The cable to the server is broken
+ The address pool is exhausted
- The gateway is wrong
! Shorter lease or bigger pool.

? Which tool finds the right cable in a big bundle?
- Cable tester
+ Toner probe
- Spectrum analyser
! The tester then checks whether all eight wires are right.

? Two computers have trouble in turns, and one reports an address conflict. Which command shows the MAC address behind the address?
- `tracert`
+ `arp -a`
- `nslookup`
! Compare it with the real device.

? A user can ping 8.8.8.8, but not `www.example.com`. What do you check?
+ The DNS settings
- The cable
- The default gateway
! Layers 1 to 3 work.

? All switches are at 100% and the lamps flicker in time. Somebody has plugged in a cable in the meeting room. What happened?
- Duplex mismatch
+ A loop: broadcast storm
- Attenuation
! Remove the cable, then turn on spanning tree and BPDU guard.

? What is the last step of the method?
- Verify full functionality
- Implement the solution
+ Document findings, actions and outcomes
! The next colleague will be grateful.
```
