---
title: Interview questions
description: "57 networking questions from job interviews, from basic to advanced, each with a short answer to say aloud, the details behind it, and what the interviewer may ask next."
sidebar:
  label: Interview questions
  order: 95
---

These 57 questions are typical for interviews for support, network, system and DevOps jobs. They repeat the whole subject, so they are also a good last test.

**How to use this page:**

1. Read only the question. **Say your answer aloud**, in about 30 seconds, as if somebody sat in front of you.
2. Open the block. Compare with the **short answer**. The words may be different. The facts must be there.
3. **Go deeper** shows what makes a good answer a strong one, and links to the page that explains it.
4. **They may ask next** is the usual second question, with a short answer in brackets.

**Basic** is for a first job or the help desk. **Intermediate** is for administrators. **Advanced** is for people who plan networks or search for difficult faults.

**Three rules for the interview itself:**

- **Short first, then deeper.** Give the core in two or three sentences, and offer more: "Shall I go into the details?"
- **Think aloud.** With a fault, the way counts more than the result. Say what you test, and what each answer would tell you.
- **"I do not know" is allowed.** Say what you do know and how you would find out. An invented answer is worse, because the next question uncovers it.


## Basics and models

<details>
<summary><strong>Basic</strong> · What happens when you type a web address and press Enter?</summary>

**Short answer.** The computer asks the DNS for the address of the name. It finds the next step, normally the default gateway, and asks by ARP for its MAC address. It opens a TCP connection to port 443 and makes a TLS handshake. Then it sends the HTTP request, and the server sends the page back.

**Go deeper.** This is the most frequent question of all. The interviewer wants to see whether you know the **order** and the **layers**. Name the caches (browser, system, resolver), NAT in the home router, and that every router on the way changes the frame but not the target address of the packet. The whole way, packet by packet: [One request, packet by packet](/networking/44-one-request/).

**They may ask next.** "Which of these steps are left out at the second click?" (DNS and ARP come from the cache, and the connection is often still open.) "Where can it fail, and how do you see it?"

</details>

<details>
<summary><strong>Basic</strong> · What are the seven layers of the OSI model, and why do we need them?</summary>

**Short answer.** Physical, data link, network, transport, session, presentation, application. They divide a big problem into parts. Each layer offers a service to the one above. So I can change the cable without changing the web browser, and I can search for a fault layer by layer.

**Go deeper.** Give one example for each: cable (1), Ethernet and MAC (2), IP (3), TCP and UDP (4), TLS is often placed at 5 or 6, HTTP (7). Say also that the internet really works with the simpler TCP/IP model. [Layers](/networking/02-layers/).

**They may ask next.** "On which layer does a switch work, and a router?" (2 and 3.) "And a layer 3 switch?" (Both.)

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between a hub, a switch and a router?</summary>

**Short answer.** A hub repeats every signal out of all ports. A switch learns MAC addresses and sends a frame only to the right port. A router connects different networks and decides by the IP address.

**Go deeper.** A switch sends a frame with an **unknown** target, and every broadcast, out of all other ports of the VLAN. A router stops broadcasts. So a router divides broadcast domains, and each switch port is an own collision domain. [Network devices](/networking/10-network-devices/).

**They may ask next.** "How does a switch learn?" (From the **sender** address of each frame.)

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between a MAC address and an IP address?</summary>

**Short answer.** The MAC address belongs to the network card and counts only in the own network. The IP address says in which network a device is, and counts on the whole way. On the way through routers, the MAC addresses change at every step, and the IP addresses stay, except with NAT.

**Go deeper.** ARP connects the two: "Who has 10.1.0.1?" IPv6 does it with neighbour discovery. [Ethernet and ARP](/networking/06-ethernet-and-arp/).

**They may ask next.** "Which MAC address stands in the frame if the server is in another country?" (The one of my gateway.)

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between TCP and UDP? Give examples.</summary>

**Short answer.** TCP opens a connection, numbers the bytes, repeats what is lost, and slows down when the line is full. UDP only sends. TCP is for web pages, mail and files. UDP is for calls, video, DNS questions and DHCP.

**Go deeper.** Why UDP for calls? A repeated packet would come too late, and TCP would hold back all the later ones. A strong answer also names QUIC (HTTP/3): it runs over UDP and does the repeating itself. [TCP and UDP](/networking/18-tcp-and-udp/).

**They may ask next.** "Does DNS use only UDP?" (No, also TCP, for large answers and zone transfers.)

</details>

<details>
<summary><strong>Intermediate</strong> · Which addresses change in a packet on its way from a laptop to a web server?</summary>

**Short answer.** The MAC addresses change at every router. The TTL goes down by one at each router. The home router changes the sender's IP address and often the port, because of NAT. The target IP address and target port stay the same up to the server or a load balancer in front of it.

**Go deeper.** Every router takes the old frame off and puts a new one on. It also calculates the header checksum of IPv4 anew. IPv6 has no such checksum. [Layers](/networking/02-layers/), [NAT](/networking/23-nat/).

**They may ask next.** "And with a VPN?" (The whole packet travels inside another one, with the addresses of the two VPN ends.)

</details>

## Addresses and subnets

<details>
<summary><strong>Basic</strong> · How many hosts fit into a /26, and what is its mask?</summary>

**Short answer.** The mask is 255.255.255.192. Six bits remain for hosts, so 2 to the power of 6 = 64 addresses. The first is the network, the last the broadcast, so 62 hosts.

**Go deeper.** Say your way of calculating aloud. Block size = 256 − 192 = 64, so the networks begin at .0, .64, .128 and .192. [Subnetting](/networking/04-subnetting/), and for speed the [subnetting drills](/networking/93-practice-subnetting/).

**They may ask next.** "In which /26 is 10.0.0.77?" (10.0.0.64, broadcast 10.0.0.127.)

</details>

<details>
<summary><strong>Basic</strong> · Which private address ranges are there, and what are they for?</summary>

**Short answer.** 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16. Everybody may use them inside, and nobody routes them on the internet. To get out, NAT is needed.

**Go deeper.** Two more that people mix up with them: 169.254.0.0/16 (link-local: DHCP gave no answer) and 100.64.0.0/10 (shared addresses of a provider, CGNAT). [IPv4 addresses](/networking/03-ipv4-addresses/).

**They may ask next.** "Is 172.32.1.1 private?" (No. The range ends at 172.31.255.255.)

</details>

<details>
<summary><strong>Intermediate</strong> · A PC has the address 169.254.17.3. What does that tell you?</summary>

**Short answer.** The PC is set to DHCP and got no answer, so it gave itself an address. I check the cable or Wi-Fi, the VLAN of the port, the DHCP server and its free addresses, and the relay if the server is in another network.

**Go deeper.** A quick way to divide the problem: do **other** devices at this switch get an address? Then it is this one PC or its port. Set a fixed address for a test: does the gateway answer? Then the network is fine, and DHCP is the problem. [DHCP](/networking/20-dhcp/).

**They may ask next.** "Can two PCs with 169.254 addresses talk to each other?" (Yes, in the same network.)

</details>

<details>
<summary><strong>Intermediate</strong> · Two PCs at the same switch: 10.1.1.10/24 and 10.1.1.200/25. Who reaches whom?</summary>

**Short answer.** The first one has the network 10.1.1.0/24, so it takes .200 for near and asks by ARP. The second one has 10.1.1.128/25, so .10 is far for it, and it sends its answer to the gateway. If it has a gateway that knows the way, ping can work by a detour. Without one, it fails.

**Go deeper.** The point is that **each side decides alone**, with its own mask. Wrong masks give faults that work with some devices and not with others. [IPv4 addresses](/networking/03-ipv4-addresses/).

**They may ask next.** "How do you find such a fault?" (Compare address, mask and gateway of both, `ip route get` on Linux.)

</details>

<details>
<summary><strong>Intermediate</strong> · Why do we need IPv6, and what is different?</summary>

**Short answer.** The IPv4 addresses are used up. IPv6 has 128 bits, so no NAT is necessary. There is no broadcast, only multicast. ARP is replaced by neighbour discovery, and devices can make their own address from the advertisement of the router.

**Go deeper.** Name the kinds: global (2000::/3), link-local (fe80::/10, on every interface), unique local (fc00::/7). And say that a firewall is still needed: NAT was never the protection. [IPv6](/networking/13-ipv6/).

**They may ask next.** "Why must you not block ICMPv6 completely?" (Neighbour discovery and the message "packet too big" need it.)

</details>

<details>
<summary><strong>Advanced</strong> · You get 10.20.0.0/22 for a site with 400 PCs, 100 phones, 50 servers and two router links. How do you divide it?</summary>

**Short answer.** I begin with the largest. PCs: 10.20.0.0/23 (510 hosts). Phones: 10.20.2.0/25 (126). Servers: 10.20.2.128/26 (62). The links: 10.20.2.192/30 and 10.20.2.196/30. 10.20.3.0/24 stays free for growth.

**Go deeper.** Two things make the answer strong: you **check the start** (a /23 must begin at an even number in the third part), and you leave a reserve on purpose. Mention that the site can be announced as one route, 10.20.0.0/22. [Subnetting](/networking/04-subnetting/).

**They may ask next.** "The PCs become 600. What now?" (510 is not enough. Better two or three smaller VLANs, for example by floor, than one huge broadcast domain.)

</details>

## Switching and Wi-Fi

<details>
<summary><strong>Basic</strong> · What is a VLAN, and why do you use it?</summary>

**Short answer.** A VLAN divides one switch into several separate networks. Each one is an own broadcast domain. I use it to separate groups such as staff, guests and phones, without buying a switch for each. To go from one VLAN to another, traffic must pass a router, and there I can filter.

**Go deeper.** Access port: one VLAN, frames without a tag. Trunk: several VLANs, frames with an 802.1Q tag. [VLANs](/networking/11-vlans/).

**They may ask next.** "What is the native VLAN?" (The one without a tag on a trunk. It must be the same on both sides.)

</details>

<details>
<summary><strong>Intermediate</strong> · Two PCs are in the same VLAN on two switches, but they do not reach each other. What do you check?</summary>

**Short answer.** First both ports: up, and in the right VLAN? Then the trunk between the switches: is it really a trunk, and is this VLAN allowed on it? Does the VLAN exist on both switches? Then addresses and masks of the PCs, and their own firewalls.

**Go deeper.** Commands on Cisco: `show vlan brief`, `show interfaces trunk`, `show mac address-table`. The MAC table is the best tool here: it shows up to which switch the address of the PC is known. [VLANs](/networking/11-vlans/).

**They may ask next.** "`show interfaces trunk` has four parts. Which one shows a blocked VLAN?" (The last one: forwarding and not pruned.)

</details>

<details>
<summary><strong>Intermediate</strong> · What does spanning tree do, and what happens without it?</summary>

**Short answer.** Two cables between switches protect against a failure, but they also form a loop. Broadcasts would then run in a circle, multiply, and stop the whole network within seconds. Spanning tree chooses a root and blocks the unnecessary ways. If a way fails, it opens another one.

**Go deeper.** Order of the decision: lowest bridge ID becomes root, then the lowest cost to the root, the lowest neighbour ID, the lowest port ID. Say that you **choose** the root yourself, otherwise it is often the oldest switch. [Loops and bundles](/networking/12-loops-and-bundles/).

**They may ask next.** "What do PortFast and BPDU guard do?" (The port of a PC forwards at once, and it is switched off if a switch appears there.)

</details>

<details>
<summary><strong>Intermediate</strong> · You bundle two cables of 1 Gbit/s. Why does a big copy still run at only 1 Gbit/s?</summary>

**Short answer.** A bundle divides **connections**, not packets. The switch calculates a number from the addresses and ports, and one connection always takes the same cable. Otherwise the packets would arrive in the wrong order. Many connections together can use both cables.

**Go deeper.** The cure depends on the traffic: another kind of hash (with ports), several parallel connections, or simply a faster cable. LACP is better than a static bundle, because it notices a wrong cable. [Loops and bundles](/networking/12-loops-and-bundles/).

**They may ask next.** "What must be equal on all ports of a bundle?" (Speed, duplex, access or trunk, allowed VLANs.)

</details>

<details>
<summary><strong>Basic</strong> · 2.4 GHz or 5 GHz: what is the difference?</summary>

**Short answer.** 2.4 GHz reaches farther and goes through walls better, but it is slow and crowded, with only three channels that do not overlap: 1, 6 and 11. 5 GHz is faster and has many more channels, but a shorter reach. 6 GHz has even more space and needs new devices.

**Go deeper.** Say that one access point serves both, and that a device decides itself which one it takes. [Wi-Fi](/networking/08-wifi/).

**They may ask next.** "Which channel width do you take in an office?" (20 or 40 MHz, so that neighbours have different channels.)

</details>

<details>
<summary><strong>Advanced</strong> · Users say: "The Wi-Fi is full, but slow." How do you go on?</summary>

**Short answer.** Full bars mean only a strong signal. I ask who, where and when. Then I look at the noise (SNR), at how busy the channel is, at the number of devices for each access point, and at old slow devices. And I test with a cable at the same place, to see whether it is the Wi-Fi at all.

**Go deeper.** Typical causes: too many access points on the same channel, too much power, 80 MHz channels in an office, phones that stay at a far access point. More power is mostly the wrong cure: the phone does not get louder by that. [Wi-Fi](/networking/08-wifi/).

**They may ask next.** "What is roaming, and who decides about it?" (The change of the access point. The device decides.)

</details>

## Routing

<details>
<summary><strong>Basic</strong> · What is a default gateway?</summary>

**Short answer.** The router to which a computer gives all packets for other networks. The computer compares the target with its own network. If it is not in there, it sends the packet to the MAC address of the gateway.

**Go deeper.** On Linux: `ip route`, the line `default via`. On Windows: `ipconfig`. The gateway must lie in the **own** network. [Routing](/networking/14-routing/).

**They may ask next.** "What still works without a gateway?" (Everything in the own network.)

</details>

<details>
<summary><strong>Basic</strong> · How does a router choose between several routes?</summary>

**Short answer.** First, the longest prefix wins: a /24 is more exact than a /16. If two protocols know the same prefix, the smaller administrative distance wins. If one protocol knows several ways, the smallest metric wins.

**Go deeper.** The order matters. A bad static /24 beats a good OSPF /16, because the length is compared first. Learn a few distances: connected 0, static 1, eBGP 20, EIGRP 90, OSPF 110, RIP 120, iBGP 200. [Routing](/networking/14-routing/).

**They may ask next.** "And if everything is equal?" (Then both ways are used, ECMP.)

</details>

<details>
<summary><strong>Intermediate</strong> · Static or dynamic routing: when do you use which?</summary>

**Short answer.** Static routes for small networks and for branches with one way out: simple and predictable. Dynamic routing when there are several ways or many networks, because the routers find another way by themselves after a failure.

**Go deeper.** Name the price of both: a static route does not notice that the far side is dead (unless you test it, for example with IP SLA). A protocol needs knowledge, neighbours and protection against false routes. [Routing](/networking/14-routing/).

**They may ask next.** "What is a floating static route?" (A static route with a worse distance, as a reserve.)

</details>

<details>
<summary><strong>Intermediate</strong> · An OSPF neighbour does not come up. What do you check?</summary>

**Short answer.** Can they ping each other? Then the values that must fit: same subnet and mask, same area, hello and dead timer, authentication, and the stub flag. The router IDs must be different. And no passive interface or access list may block it.

**Go deeper.** Read the state. Nothing at all: no hello arrives. `INIT`: I hear him, he does not hear me. `EXSTART` or `EXCHANGE`: mostly a different **MTU**. `2WAY` between two normal routers on a broadcast network is **no** fault. [OSPF](/networking/15-ospf/).

**They may ask next.** "What do DR and BDR do?" (They reduce the number of full neighbourships in a shared network.)

</details>

<details>
<summary><strong>Advanced</strong> · What is the difference between OSPF and BGP? Why not OSPF on the internet?</summary>

**Short answer.** OSPF is for the inside of one company: every router knows the map of its area and takes the cheapest way. BGP works between companies: it knows only the path through the other networks and decides by rules, not by speed. A map of the whole internet would be too big, and nobody wants to show his inner network.

**Go deeper.** Order of the BGP decision, the important part: highest weight (Cisco), highest local preference, own routes, shortest AS path, origin, lowest MED, eBGP before iBGP. Local preference controls the way **out**. AS path prepending influences the way **in**. [BGP](/networking/17-bgp/).

**They may ask next.** "What is a route leak?" (Somebody passes on routes that he should not, and foreign traffic runs through him.)

</details>

<details>
<summary><strong>Advanced</strong> · Ping from A to B works, but a TCP connection hangs at the start. The way there and back are different. Why does that matter?</summary>

**Short answer.** Routers do not care about it. But a stateful firewall sees only one direction. It has not seen the SYN, so it throws the SYN-ACK away. Ping is often allowed by a simple rule, so it works.

**Go deeper.** Prove it: capture at both sides of the firewall and compare. Cures: bring both directions over the same firewall (by routing), let two firewalls share their state table, or use source NAT at one of them. [Routing](/networking/14-routing/), [Firewalls](/networking/30-firewalls-and-acls/).

**They may ask next.** "How do you see the way back?" (Traceroute from the **other** side.)

</details>

<details>
<summary><strong>Intermediate</strong> · What do HSRP and VRRP do?</summary>

**Short answer.** Two routers share one virtual address, and the PCs use it as their gateway. One router works, the other listens. If the first one dies, the second takes over the address, and the PCs notice nothing.

**Go deeper.** Details that show experience: a virtual **MAC** address, so the ARP table of the PCs stays right. Preemption, so that the better router takes over again (HSRP: off by default). And tracking: if the line to the outside dies, the priority must go down. [Gateway redundancy](/networking/16-gateway-redundancy/).

**They may ask next.** "Both routers are active. Why?" (They do not hear each other, for example because of a missing VLAN on the trunk.)

</details>

## Services: DHCP, DNS, NAT

<details>
<summary><strong>Basic</strong> · How does a PC get its address by DHCP?</summary>

**Short answer.** In four steps: Discover (is there a server?), Offer (take this one), Request (I take it), Acknowledge (it is yours). The first message is a broadcast, because the PC knows nothing yet. It gets address, mask, gateway, DNS server and a lease time.

**Go deeper.** The four letters are **DORA**. A server in another network needs a **relay** on the router (`ip helper-address`), because broadcasts do not pass routers. After half of the lease, the PC asks to extend it. [DHCP](/networking/20-dhcp/).

**They may ask next.** "Somebody plugs in a home router with its own DHCP server. What helps?" (DHCP snooping.)

</details>

<details>
<summary><strong>Basic</strong> · What does DNS do, and which record types do you know?</summary>

**Short answer.** It turns names into addresses. A is IPv4, AAAA is IPv6, CNAME is another name for a name, MX is the mail server, NS the name servers, PTR address to name, and TXT holds texts, for example SPF.

**Go deeper.** Then the way of a question: the resolver asks a root server, the server of the top-level domain, and the one that is responsible for the domain. It keeps the answer for the time of the TTL. [DNS](/networking/21-dns/).

**They may ask next.** "May the top of a domain be a CNAME?" (No, because SOA and NS stand there.)

</details>

<details>
<summary><strong>Intermediate</strong> · "The web page does not open, but ping to 1.1.1.1 works." What is your first idea?</summary>

**Short answer.** The way to the internet is fine, so I suspect DNS. I test with `dig example.com` or `nslookup`, and then with another server, `dig @1.1.1.1 example.com`. If the second one works, my DNS server is the problem.

**Go deeper.** If the name gives an address, go on: `curl -v` shows whether the TCP connection or TLS fails. A proxy setting can also be the cause. [DNS](/networking/21-dns/), [Troubleshooting](/networking/43-troubleshooting/).

**They may ask next.** "What is the difference between NXDOMAIN and SERVFAIL?" (The name does not exist. Or: the server could not find out.)

</details>

<details>
<summary><strong>Intermediate</strong> · You move a web server to a new address. How do you avoid an interruption?</summary>

**Short answer.** Some days before, I lower the TTL of the record. Then I build the new server and test it. I change the record and leave the old server running, until nobody comes there any more. Afterwards, I raise the TTL again.

**Go deeper.** The TTL must be lowered at least one **old** TTL before the change, because the old value may lie in caches that long. Do not forget the certificate and the firewall of the new server. [DNS](/networking/21-dns/).

**They may ask next.** "How do you test the new server before the change?" (`curl --resolve NAME:443:NEW-ADDRESS https://NAME/`, or a line in the hosts file.)

</details>

<details>
<summary><strong>Basic</strong> · What is NAT, and what is PAT?</summary>

**Short answer.** NAT changes addresses in packets. PAT also uses the port numbers, so that many computers share one public address. The router remembers each connection in a table and sends the answers back to the right computer.

**Go deeper.** Three forms: static 1:1 (for a server), dynamic with a pool, and PAT (at home). For access from outside, a port forward is needed. NAT is no firewall, although it hides the inner addresses. [NAT](/networking/23-nat/).

**They may ask next.** "Which protocols have trouble with NAT?" (Those that write addresses into the content: SIP, FTP in active mode.)

</details>

<details>
<summary><strong>Advanced</strong> · Hundreds of users behind one public address sometimes cannot connect. What could it be?</summary>

**Short answer.** The ports or the table entries of the NAT run out. Each connection to the same target needs an own port, and closed connections still occupy theirs for a while. I look at the counters of the router and at who opens so many connections.

**Go deeper.** On Linux: `conntrack -C` against `nf_conntrack_max`, and the message `table full, dropping packet`. On Cisco: `show ip nat statistics` with the number of active translations and, if there is a pool, the `misses` in the line of the **pool**. (The `Misses` at the top are normal: every new connection counts there.) Cures: more public addresses, IPv6, connections that are used again, and searching for a PC with malware. [NAT](/networking/23-nat/).

**They may ask next.** "Why do old connections go on working?" (They already have their entry.)

</details>

<details>
<summary><strong>Intermediate</strong> · What do you watch in a network, and how?</summary>

**Short answer.** Is it reachable, how full are the lines, are there errors and drops, how are processor and temperature, and does the service itself work? I use SNMP or telemetry for values, syslog for messages, and flow data for "who talks to whom". And all clocks run with NTP.

**Go deeper.** A strong answer speaks about good alarms: only what needs an action. And about a **baseline**, because without the normal value, a number says nothing. [Monitoring](/networking/24-monitoring/).

**They may ask next.** "Which SNMP version do you use?" (Version 3, with login and encryption.)

</details>

## TCP, web and TLS

<details>
<summary><strong>Basic</strong> · Explain the three-way handshake.</summary>

**Short answer.** The client sends SYN with its start number. The server answers SYN-ACK: "I got it, here is my number." The client sends ACK. Now both sides know that the other one hears them.

**Go deeper.** No answer to the SYN: a firewall or the way. An RST as the answer: the computer is there, but no program listens on this port. This difference is worth a lot in every search for a fault. [TCP and UDP](/networking/18-tcp-and-udp/).

**They may ask next.** "How is a connection closed?" (FIN and ACK in each direction. Or RST, at once.)

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between "connection refused" and "connection timed out"?</summary>

**Short answer.** Refused: I got an answer, an RST. The computer is reachable, but nothing listens on the port, or a firewall rejects actively. Timed out: silence. A firewall throws the packets away, or the way there or back is broken.

**Go deeper.** For the first one, go to the server: `ss -tlnp`, does the program run, and on which address? For the second one, go along the way: firewall, route, way back. [Troubleshooting](/networking/43-troubleshooting/).

**They may ask next.** "And 'no route to host'?" (ARP got no answer, or a firewall sent an ICMP message.)

</details>

<details>
<summary><strong>Advanced</strong> · Small pages load, large files hang. What do you suspect?</summary>

**Short answer.** The MTU. Somewhere on the way, packets must be smaller, for example in a tunnel. The router reports this with an ICMP message, but a firewall blocks it. So the sender never learns it and repeats the big packets for ever.

**Go deeper.** Prove it with `ping -M do -s 1472 TARGET`, and make the number smaller until it works (the largest value + 28 = MTU). Good cure: allow ICMP "fragmentation needed". Quick cure: lower the MSS at the tunnel. [How fast is TCP?](/networking/19-tcp-performance/). You can do it yourself in [task 7](/networking/96-interview-tasks/).

**They may ask next.** "Why does the TCP handshake work in spite of it?" (Its packets are small.)

</details>

<details>
<summary><strong>Advanced</strong> · A line has 1 Gbit/s and 100 ms round trip. One copy reaches only 5 Mbit/s. Why?</summary>

**Short answer.** TCP sends at most one window per round trip. With an old window of 64 KB, that is about 5 Mbit/s, whatever the line can do. For the full speed, about 12.5 MB must be on the way. Loss would also slow it down.

**Go deeper.** Calculate aloud: 65,535 bytes × 8 ÷ 0.1 s = 5.2 Mbit/s. And 1 Gbit/s × 0.1 s = 100 Mbit = 12.5 MB, the *bandwidth-delay product*. Then check window scaling, the buffers, and loss. Several connections at the same time are a quick help. [How fast is TCP?](/networking/19-tcp-performance/).

**They may ask next.** "How do you separate the network from the disk?" (`iperf3` measures only the network.)

</details>

<details>
<summary><strong>Basic</strong> · What do the groups of HTTP status codes mean?</summary>

**Short answer.** 2xx: good. 3xx: go somewhere else. 4xx: the client did something wrong, such as 404 not found or 403 forbidden. 5xx: the server has a problem.

**Go deeper.** The three that show experience: **502** the proxy got a bad answer from the program behind it, **503** nobody is ready at the moment, **504** the program did not answer in time. [HTTP](/networking/26-http/).

**They may ask next.** "Difference between 401 and 403?" (Who are you? Or: I know you, but you may not.)

</details>

<details>
<summary><strong>Intermediate</strong> · How does HTTPS protect a connection?</summary>

**Short answer.** The server shows a certificate. The client checks the name, the dates and the chain up to a CA that it trusts. Both agree on a secret key with a Diffie-Hellman exchange. Then everything is encrypted and protected against changes.

**Go deeper.** A listener still sees the addresses, the amount of data and mostly the **name** (SNI). The certificate proves who the server is. It does not prove that the company is honest. [TLS](/networking/27-tls/), [Certificates](/networking/28-certificates/).

**They may ask next.** "What is forward secrecy?" (Each session has its own key. A stolen server key does not open old recordings.)

</details>

<details>
<summary><strong>Intermediate</strong> · A page works in the browser, but curl says "unable to get local issuer certificate". Why?</summary>

**Short answer.** The server does not send the intermediate certificate. Browsers often have it from somewhere else, but curl does not. I configure the full chain on the server.

**Go deeper.** Check with `openssl s_client -connect NAME:443 -servername NAME -showcerts </dev/null`. There must be two or more certificates. If it is an inner CA, the root may be missing on the client. [Certificates](/networking/28-certificates/).

**They may ask next.** "Is `curl -k` a solution?" (No. It switches the check off, so anybody can stand in the middle.)

</details>

<details>
<summary><strong>Intermediate</strong> · What does a load balancer do? Layer 4 or layer 7?</summary>

**Short answer.** It divides requests among several servers and leaves out the dead ones. Layer 4 looks only at addresses and ports: fast, for every protocol. Layer 7 understands HTTP: it can choose by path or name, end TLS and add headers.

**Go deeper.** Name the health check, the session problem (better a shared store than "sticky" sessions), and that the balancer itself needs a partner. The server sees the address of the balancer: `X-Forwarded-For` brings the real one. [Load balancing](/networking/29-load-balancing/).

**They may ask next.** "How do you update the servers without an interruption?" (Take one out, let it become empty, update, test, put it back.)

</details>

## Security and VPN

<details>
<summary><strong>Basic</strong> · What does a stateful firewall do better than an access list?</summary>

**Short answer.** It remembers connections. I allow only the direction in which a connection may begin, and the answers pass by themselves. A simple access list judges every packet alone, so I must open the way back, too.

**Go deeper.** Then the rule for good rules: forbid everything, allow only what is needed, from exact senders to exact targets, with a reason and an owner. [Firewalls](/networking/30-firewalls-and-acls/).

**They may ask next.** "In which order are the rules read?" (From top to bottom, and the first match counts. At the end stands an invisible "deny".)

</details>

<details>
<summary><strong>Basic</strong> · What is a DMZ?</summary>

**Short answer.** An own network for servers that are reachable from the internet. If one of them is hacked, the attacker is not yet in the inner network, because the firewall allows from the DMZ to the inside nothing, or only a few exact connections.

**Go deeper.** The usual name today is *screened subnet*. Draw it: outside to DMZ port 443, DMZ to the database exactly one port, inside to DMZ for administration. [Firewalls](/networking/30-firewalls-and-acls/).

**They may ask next.** "Where does the database stand?" (Inside, never in the DMZ.)

</details>

<details>
<summary><strong>Intermediate</strong> · How does ARP spoofing work, and what protects against it?</summary>

**Short answer.** ARP believes everybody. The attacker tells the PC "I am the gateway", and tells the gateway "I am the PC". Then all traffic runs through the attacker. On the switch, DHCP snooping and dynamic ARP inspection help. For the content, encryption such as TLS helps.

**Go deeper.** The connection between the two: DAI needs the table that DHCP snooping writes. Devices with a fixed address need an own entry. [Attacks on the local network](/networking/31-local-attacks/).

**They may ask next.** "How do you notice it on a PC?" (`ip neigh`: two IP addresses have the same MAC address.)

</details>

<details>
<summary><strong>Intermediate</strong> · What does 802.1X do?</summary>

**Short answer.** The port of the switch or the Wi-Fi is closed until the device has proved who it is. The switch passes the login on to a RADIUS server. This one says yes or no, and can also give the VLAN.

**Go deeper.** Three roles: supplicant (PC), authenticator (switch), authentication server (RADIUS). The best proof is a certificate (EAP-TLS). Old printers need an exception (MAC address, in an own VLAN). [Attacks on the local network](/networking/31-local-attacks/).

**They may ask next.** "RADIUS or TACACS+?" (RADIUS for users in the network. TACACS+ for administrators on devices, because it checks each command.)

</details>

<details>
<summary><strong>Intermediate</strong> · Site-to-site or remote access VPN: what is the difference? And what do the two phases of IPsec do?</summary>

**Short answer.** Site-to-site connects two networks, always, by the two gateways. Remote access connects one person's computer. In phase 1, the two ends prove who they are and build a protected channel. In phase 2, they agree on how the data are encrypted and which networks go through.

**Go deeper.** The classic faults: different methods or a wrong key (phase 1), networks that are not mirror images (phase 2), and a missing NAT exception (all is up, but no data). UDP 500, UDP 4500 and the IP protocol 50 (ESP) must be open. If only ESP is blocked, and there is no NAT on the way, the tunnel comes up, but no data pass. [IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/).

**They may ask next.** "Full or split tunnel?" (Everything through the company, or only its networks: safety against speed.)

</details>

<details>
<summary><strong>Advanced</strong> · Your web shop is under a DDoS attack. What do you do?</summary>

**Short answer.** First I check whether it is really an attack, and what is full: the line, the state tables, or the application. A full line I cannot save on my own side. There the provider, a CDN or a scrubbing centre must help. Against SYN floods, SYN cookies help, and against expensive requests, limits and a cache.

**Go deeper.** A strong answer has a plan from before: telephone number of the provider, the real server address hidden behind the CDN, a simple static page as a reserve. During the attack: write down times and talk to the customers. Look for a second attack that hides behind the noise. [Network defence](/networking/32-network-defence/).

**They may ask next.** "What is a black hole route, and what does it cost?" (The attacked address is given up, so that all others live.)

</details>

<details>
<summary><strong>Advanced</strong> · What does "zero trust" mean in practice?</summary>

**Short answer.** The place in the network gives no rights any more. Each access is checked: who is it, with which device, to which application, and is that normal? And each person gets only what is needed.

**Go deeper.** Turn the word into steps: a second factor everywhere, a list of devices and their state, small segments, access for each application in place of a VPN into the whole network, and logs. It is a way, not a box that you can buy. [Network defence](/networking/32-network-defence/).

**They may ask next.** "Where do you begin?" (With MFA and with the accounts of the administrators.)

</details>

## Cloud, containers and automation

<details>
<summary><strong>Basic</strong> · What is a VPC, and what makes a subnet public?</summary>

**Short answer.** A VPC is my own private network in the cloud. A subnet is public if its route table has a default route to the internet gateway. A private one goes out only through a NAT gateway, and nobody can start a connection to it from outside.

**Go deeper.** The machine also needs a public address and a rule that lets the traffic in. [Cloud networking](/networking/38-cloud-networking/).

**They may ask next.** "Security group or network ACL?" (The first one is at the machine and remembers connections. The second one is at the subnet and does not.)

</details>

<details>
<summary><strong>Intermediate</strong> · How does a container get into the network, and what does <code>-p 8080:80</code> do?</summary>

**Short answer.** Docker connects each container with a virtual cable to a bridge on the host and gives it a private address. `-p 8080:80` forwards port 8080 of the host to port 80 of the container, by destination NAT.

**Go deeper.** The trap: Docker writes its own firewall rules, so a published port is often open in spite of ufw. Safer is `-p 127.0.0.1:8080:80` with a proxy in front. [Container networking](/networking/36-container-networking/).

**They may ask next.** "How do two containers find each other?" (By name, in a network that you made yourself.)

</details>

<details>
<summary><strong>Intermediate</strong> · What does a Service in Kubernetes do?</summary>

**Short answer.** Pods come and go, and each new one has another address. A Service gives a fixed address and a fixed name in front of them, and divides the connections among the pods that are ready.

**Go deeper.** Kinds: ClusterIP (only inside), NodePort (a port on each node), LoadBalancer (an address from outside). For HTTP with names and paths: Ingress or Gateway API. First command for a fault: `kubectl get endpointslices`. Empty means wrong labels, or no pod is ready. [Kubernetes networking](/networking/37-kubernetes-networking/).

**They may ask next.** "Who may talk to whom by default?" (Everybody to everybody, until a NetworkPolicy says something else.)

</details>

<details>
<summary><strong>Intermediate</strong> · Why should you automate network changes?</summary>

**Short answer.** A hundred switches by hand means a hundred chances for a mistake. With automation, all get the same, I can test before, and Git shows who changed what and when. And the way back is prepared.

**Go deeper.** The important word is **idempotent**: if I run it twice, the second time changes nothing. Then the safe order: test network, one device, ten percent, all. [Automation](/networking/40-automation/).

**They may ask next.** "Ansible or Terraform?" (Ansible configures existing devices. Terraform creates things and remembers them in a state file.)

</details>

<details>
<summary><strong>Advanced</strong> · A script changes 200 switches, and after 40 of them something is wrong. How should the script have been built?</summary>

**Short answer.** It should work in small groups and test after each one: is the device reachable, are the neighbours there? The first error stops everything. The old configuration is saved before, and there is a tested way back. A good trick is a timer on the device that brings back the old state if nobody confirms.

**Go deeper.** In Ansible: `serial`, `max_fail_percentage: 0`, `--check --diff` before the run. On IOS XE, `configure terminal revert timer 5` and later `configure confirm` (the configuration archive must be set up). [Automation](/networking/40-automation/).

**They may ask next.** "Which devices do you take first?" (Unimportant ones, but of every model.)

</details>

## Scenarios: what do you do?

<details>
<summary><strong>Basic</strong> · A user says: "The internet does not work." What are your first steps?</summary>

**Short answer.** I ask: only you, or others, too? What exactly do you see? Since when, and what has changed? Then a short test from inside to outside: link and address, ping to the gateway, ping to an outside address, then a name. The first step that fails shows me where to look.

**Go deeper.** The interviewer looks for **order** and politeness, not for the one right guess. Say what each result would mean. At the end: check with the user, and write it down. [Troubleshooting](/networking/43-troubleshooting/).

**They may ask next.** "Everything works, but only one page does not open?" (Then the network is fine: DNS of this name, the server, or a filter.)

</details>

<details>
<summary><strong>Intermediate</strong> · Since this morning, everything is slow in one building. How do you go on?</summary>

**Short answer.** I ask what was changed last night. Then I look at the line of the building: load, errors, drops. Is it full, the flow data show who fills it. If the switches themselves are busy, I suspect a loop: many broadcasts, addresses that jump between ports, all lights blinking.

**Go deeper.** Say how you **calm** the situation before you search for the cause: limit the big copy, or unplug one half of a loop. Then find the cause, and only then prevent it (storm control, BPDU guard, QoS). [Troubleshooting](/networking/43-troubleshooting/).

**They may ask next.** "It is slow only for one application. And now?" (Then compare the time of the network with the time of the server, in a capture.)

</details>

<details>
<summary><strong>Advanced</strong> · The database team says: "It is the network." How do you prove or disprove it?</summary>

**Short answer.** With facts from both ends. I capture at the client and at the server at the same time. If the SYN-ACK is fast, but the answer comes only after two seconds, the network is fine and the server is slow. If I see repeated packets, I search for the loss.

**Go deeper.** Stay friendly: "Let us look together." Show the time of the round trip (from the handshake) beside the time until the first byte. If the network is guilty, say so openly. [Capturing packets](/networking/07-packet-capture/), [Troubleshooting](/networking/43-troubleshooting/).

**They may ask next.** "What does a zero window mean?" (The receiving program does not take its data. That is no network fault.)

</details>

<details>
<summary><strong>Advanced</strong> · You made a change, and now you cannot reach the switch any more. What now?</summary>

**Short answer.** I do not type more commands into the dark. I look at my way back: a timer that restores the old state, out-of-band access, or a colleague at the console. I tell the others at once. Then I go back to the old state and find out afterwards why.

**Go deeper.** Then say what you do **before** such a change: save, `reload in 10` (and cancel it if all is well) or a revert timer, open a second session, choose a window, and never change the port that carries your own connection without a safety net. [Operations](/networking/42-network-operations/).

**They may ask next.** "Tell me about a mistake of your own." (Prepare a true one: what happened, how you noticed it, what you changed afterwards.)

</details>

<details>
<summary><strong>Advanced</strong> · Design the network for a new office with 150 people on three floors.</summary>

**Short answer.** I ask first: which applications, how many devices per person, phones, guests, growth, how long may it be down? Then: two switches as a collapsed core, access switches with PoE on each floor with two fibre uplinks, VLANs for staff, phones, guests, printers and management, a pair of firewalls, two internet lines on different ways, and Wi-Fi after a survey.

**Go deeper.** Give reasons and a price for each decision, and say what you would leave out if the money is short. Add addresses with a reserve, monitoring, backups of the configurations and documents. A full solution is in [task 12](/networking/96-interview-tasks/). [Network design](/networking/41-network-design/).

**They may ask next.** "Where are single points of failure in your drawing?" (Find them yourself, before the interviewer does.)

</details>

## After the questions

Knowing is one half. In many interviews, you also sit in front of a keyboard or a whiteboard: [Interview tasks](/networking/96-interview-tasks/).

**Questions that you can ask them,** because an interview goes in both directions: How does a change get into your network, and who checks it? What was your last big failure, and what did you learn from it? How do you document? What would I do in the first month?
