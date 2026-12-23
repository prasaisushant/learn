---
title: "Practice exam: CCNA style"
description: "Sixty questions in the style of the CCNA exam, sorted by its domains, with explanations and links back to the pages."
sidebar:
  label: "Practice exam: CCNA"
  order: 90
---

These are **our own questions**. They are not questions from the real exam. They cover the same subjects at a similar depth.

**How to use this page**

1. Do it only after you have read the pages. No notes, no terminal.
2. Set a timer: 60 minutes for 60 questions. In the real exam you have 120 minutes, and there are also tasks at a simulated command line.
3. Write down the score of each part. **Below 8 of 10:** read the pages that are named above that part again, and repeat the part after three days.
4. At 54 of 60 or more, two times, you know the material of this page well. The real exam also needs practice in **typing Cisco commands**. Use Cisco Packet Tracer (free with a NetAcad account) or CML for this.

## Part 1: Infrastructure and connectivity

Pages: [Cables](/networking/05-cables-and-ports/), [IPv4](/networking/03-ipv4-addresses/), [Subnetting](/networking/04-subnetting/), [Wi-Fi](/networking/08-wifi/), [IPv6](/networking/13-ipv6/), [DHCP](/networking/20-dhcp/), [Containers and VMs](/networking/36-container-networking/).

```quiz
? `show interfaces` shows a rising number of late collisions on one side, and CRC errors on the other. What is the most probable cause?
- Wrong VLAN
+ Duplex mismatch
- Wrong default gateway
! One side works with half duplex, the other with full duplex. Set both to auto.

? Which cable type do you need for 10 Gbit/s over 10 kilometres?
- Cat 6A
- Multimode fibre
+ Single-mode fibre
! Copper ends at 100 metres, multimode at some hundred metres.

? How many usable addresses does the network 172.16.8.0/22 have? Type the number.
= 1022
! 32 minus 22 is 10 host bits: 1024 minus 2.

? A computer has the address 10.4.77.130/26. What is its network address? Type it without the prefix.
= 10.4.77.128
! Blocks of 64: 0, 64, 128, 192.

? The MAC address of an interface is `0050.56ab.1234`. What is the interface part of the address with EUI-64?
- `0050:56ab:1234:fffe`
+ `0250:56ff:feab:1234`
- `0050:56ff:feab:1234`
! Put ff:fe in the middle and flip the seventh bit: 00 becomes 02.

? Which kind of IPv6 address begins with `fe80::`?
- Global unicast
+ Link-local
- Unique local
! It is valid only on the own link and every interface has one.

? Which channels in the 2.4 GHz band do not overlap (with 20 MHz)?
+ 1, 6, 11
- 1, 5, 9
- 2, 4, 6
! That is why there are only three access points side by side without disturbance.

? What does a hypervisor of type 1 run on?
- On a normal operating system, like a program
+ Directly on the hardware
- In a container
! Type 2 runs on a normal operating system.

? A router interface has the DHCP clients, the DHCP server is in another network. Which command do you type on this interface? Type it with the server 10.9.9.9.
~ ip helper-address 10.9.9.9
! The router passes the broadcast on to the server as unicast.

? A Windows client shows `169.254.33.7`. What does it mean?
- It got a private address from the DHCP server
+ It got no answer from a DHCP server
- Its DNS server is wrong
! APIPA: Windows chose the address itself.
```

## Part 2: Switching and access

Pages: [Ethernet and ARP](/networking/06-ethernet-and-arp/), [VLANs](/networking/11-vlans/), [Loops and bundles](/networking/12-loops-and-bundles/), [Devices](/networking/10-network-devices/).

```quiz
? A switch receives a frame for a MAC address that is not in its table. What does it do?
- It drops the frame
+ It sends it out of all other ports of the VLAN
- It asks with ARP
! This is flooding.

? Two switches are connected by a trunk. VLAN 30 works on both, but not between them. What do you check first?
+ The list of allowed VLANs on the trunk
- The default gateway
- The OSPF cost
! `show interfaces trunk` shows allowed and active VLANs.

? What happens to frames of the native VLAN on an 802.1Q trunk?
- They get two tags
+ They travel without a tag
- They are dropped
! Both sides must have the same native VLAN.

? Bridge priorities: switch A 32768, B 24576, C 28672. Which one becomes the root?
- A
+ B
- C
! The lowest priority wins. If equal, the lowest MAC address.

? Which command makes a switch the primary root for VLAN 10? Type it.
~ spanning-tree vlan 10 root primary
! `root secondary` is for the second one.

? A port for PCs shall go to forwarding at once, and shall be shut down if somebody connects a switch. Which two functions?
- Root guard and UDLD
+ PortFast and BPDU guard
- Loop guard and LACP
! PortFast skips the waiting, BPDU guard reacts to a BPDU.

? One side of an EtherChannel is LACP `passive`. What must the other side be?
- `passive`
+ `active`
- `on`
! Two passive sides wait for ever. `on` uses no protocol.

? What do you need so that hosts in VLAN 10 and VLAN 20 can talk with each other?
- A trunk with both VLANs
+ A router or a layer 3 switch
- The same native VLAN
! Different VLANs are different networks.

? Which protocol shows neighbours of all makers, not only Cisco? Type the abbreviation.
~ lldp
! CDP is the one of Cisco.

? In rapid spanning tree, which port role is the ready replacement for the root port?
- Designated
+ Alternate
- Disabled
! It takes over at once when the root port fails.
```

## Part 3: IP routing

Pages: [Routing](/networking/14-routing/), [OSPF](/networking/15-ospf/), [Gateway redundancy](/networking/16-gateway-redundancy/).

```quiz
? The table has 10.0.0.0/8 (OSPF), 10.1.0.0/16 (static) and 10.1.1.0/24 (OSPF). Which one is used for 10.1.1.9?
- The static one, because of the administrative distance
+ 10.1.1.0/24
- 10.0.0.0/8
! The longest prefix is always first. Distance only decides between equal prefixes.

? Which administrative distance does OSPF have at Cisco? Type the number.
= 110
! Connected 0, static 1, eBGP 20, EIGRP 90, OSPF 110, RIP 120.

? What does `[110/20]` mean in a routing table?
+ Administrative distance 110, metric 20
- Metric 110, distance 20
- 110 routes in 20 areas
! First the trust, then the cost.

? A static default route shall be used only if OSPF gives none. What do you type at the end of the command?
- `metric 1`
+ A distance higher than 110, for example `120`
- `backup`
! This is a floating static route.

? In which state should OSPF neighbours on a point-to-point link be? Type it.
~ full
! Between two DROTHER routers in a broadcast network, 2-Way is normal.

? Two OSPF routers do not become neighbours. Which difference is NOT a reason?
- Different hello timers
- Different areas
+ Different process numbers
! The process number is only local. Hello, dead timer, area, mask and authentication must fit.

? How does OSPF choose the router ID if you do not set it?
+ Highest address of a loopback, else highest address of an active interface
- Lowest MAC address
- The address of the first neighbour
! Set it by hand with `router-id`, that is clearer.

? What do PCs use as default gateway with HSRP?
- The real address of the active router
+ The virtual address
- The address of the standby router
! The virtual address moves with the active role.

? Which protocol for gateway redundancy is the open standard? Type the abbreviation.
~ vrrp
! HSRP and GLBP come from Cisco.

? What does a router do with a packet if it finds no route and has no default route?
- It floods it out of all ports
+ It drops it and sends ICMP "destination unreachable"
- It keeps it until a route appears
! A router never floods.
```

## Part 4: Services

Pages: [NAT](/networking/23-nat/), [DNS](/networking/21-dns/), [Monitoring](/networking/24-monitoring/), [IPsec](/networking/34-ipsec-and-openvpn/), [QoS](/networking/39-qos-and-multicast/).

```quiz
? Which word at the end of `ip nat inside source list 1 interface G0/0 ...` turns on PAT? Type it.
~ overload
! Many inside addresses share one address, separated by ports.

? In the words of Cisco, what is the "inside global" address?
- The private address of the inside host
+ The public address under which the inside host is seen from outside
- The address of the web server on the internet
! Inside local is the private one.

? Which DNS record gives the IPv6 address of a name? Type it.
~ aaaa
! A is for IPv4.

? Which record belongs to reverse lookups, from address to name?
- CNAME
+ PTR
- TXT
! The zones are in-addr.arpa and ip6.arpa.

? Which syslog level is the most serious one?
+ 0, emergency
- 7, debug
- 1, alert
! 0 to 7: emergency, alert, critical, error, warning, notice, informational, debug.

? You type `logging trap 4`. Which messages go to the server?
- Only level 4
+ Level 0 to 4
- Level 4 to 7
! The number is the least serious level that is still sent.

? Which SNMP version encrypts?
- v1
- v2c
+ v3
! v2c sends the community string in plain text.

? In a site-to-site VPN, what does ESP do that AH does not?
- Check that nothing was changed
+ Encrypt
- Use a key exchange
! AH only authenticates, and it does not survive NAT.

? NTP server A has stratum 2, server B stratum 4. Which one is closer to an exact clock?
+ A
- B
- Both the same
! Stratum 1 is directly at the clock.

? Voice packets get the DSCP value EF. Which number is it? Type it.
= 46
! EF: Expedited Forwarding.
```

## Part 5: Security

Pages: [Firewalls and ACLs](/networking/30-firewalls-and-acls/), [Local attacks and 802.1X](/networking/31-local-attacks/), [Network defence](/networking/32-network-defence/).

```quiz
? What stands invisibly at the end of each access list?
- permit any
+ deny any
- log
! Without any "permit", a list blocks everything.

? Which wildcard mask fits 192.168.4.0/22? Type it.
= 0.0.3.255
! 255.255.255.255 minus 255.255.252.0.

? A standard ACL looks only at the source address. So where do you place it?
- Close to the source
+ Close to the destination
- Always on the first router
! Close to the source, it would block too much. Extended lists go close to the source.

? `access-list 110 permit tcp any host 10.0.0.5 eq 443`. What is allowed?
- UDP to port 443 of 10.0.0.5
+ HTTPS from everywhere to 10.0.0.5
- HTTPS from 10.0.0.5 to everywhere
! Protocol, source, destination, port of the destination.

? Which port is `trusted` with DHCP snooping?
- All ports of PCs
+ The port towards the real DHCP server
- None
! Answers of a DHCP server are accepted only there.

? Dynamic ARP inspection compares ARP messages with which table?
- The routing table
+ The DHCP snooping binding table
- The NAT table
! That is why DHCP snooping comes first.

? A port with port security in mode `shutdown` sees a foreign MAC address. What happens?
+ The port goes to err-disabled
- Only the foreign frames are dropped, without a message
- The switch restarts
! `protect` and `restrict` only drop; `restrict` also counts and reports.

? Which AAA protocol encrypts the whole content and uses TCP port 49? Type it.
~ tacacs+
~ tacacs
! RADIUS uses UDP and hides only the password.

? What does RA guard protect against?
- False DHCP servers with IPv4
+ False IPv6 router advertisements
- ARP spoofing
! A foreign device could make itself the default gateway for IPv6.

? Which way to copy files to a router is encrypted?
- TFTP
- FTP
+ SCP
! SFTP is encrypted too. Both use SSH.
```

## Part 6: Automation, AI and operations

Pages: [Automation](/networking/40-automation/), [Network design](/networking/41-network-design/), [Troubleshooting](/networking/43-troubleshooting/), [Tunnels and SDN](/networking/35-tunnels-and-overlays/), [Monitoring](/networking/24-monitoring/).

```quiz
? What does the data plane of a router do?
- It computes routes
+ It forwards packets
- It offers the web interface
! Control plane: decides. Management plane: administration.

? Between an SDN controller and applications there is which interface?
+ Northbound
- Southbound
- Eastbound
! Southbound goes to the devices.

? Which HTTP method creates something new in a REST API? Type it.
~ post
! GET reads, PUT replaces, PATCH changes a part, DELETE deletes.

? What does Ansible need on a network device?
- An installed agent
+ Only access, usually by SSH
- A database
! Ansible works without an agent.

? In JSON, what does `[ ]` mean?
- An object with keys and values
+ A list
- A comment
! `{ }` is an object. JSON has no comments.

? You want to give a router configuration to a public AI service. What do you do first?
- Nothing, a configuration is harmless
+ Remove passwords, keys, names and addresses, and check whether the company allows it
- Translate it into JSON
! Data classification comes before the question.

? Which part of a prompt is "You are an experienced network engineer"?
+ Persona
- Output format
- Data classification
! Other parts: instructions, context, output format.

? An AI agent, compared to a chat, can also:
- never make mistakes
+ use tools and carry out several steps itself
- work without data
! So it needs narrow rights and a human check before changes.

? A ping from a router works, but clients behind it get no answer. Which command tests with the client network as sender?
- `ping 10.2.0.10 repeat 100`
+ `ping 10.2.0.10 source 10.1.0.1`
- `ping 10.2.0.10 size 1500`
! The normal ping uses the address of the outgoing interface.

? `show ip interface brief` shows "administratively down". What is the reason?
- The cable is broken
+ Somebody typed `shutdown`
- The IP address is missing
! `no shutdown` turns it on.
```
