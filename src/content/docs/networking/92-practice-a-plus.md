---
title: "Practice exam: A+ networking"
description: "Forty questions on the networking parts of CompTIA A+, core 1 and core 2, with explanations."
sidebar:
  label: "Practice exam: A+ networking"
  order: 92
---

These are **our own questions**, not questions from the real exam.

:::caution[Only a part of A+]
A+ consists of two exams (220-1201 and 220-1202). Networks are about a quarter of the first one, and a small part of the second. The rest is **not on this site's networking pages**: PC hardware, printers, telephones and laptops, Windows, macOS, malware removal, customer service. For the complete A+ you need more material than this module.
:::

**How to use this page:** 40 minutes, no notes. Below 8 of 10 in a part, read the pages again.

## Part 1: Ports and services

Page: [Mail, files and other services](/networking/25-mail-and-files/).

```quiz
? Which port does SSH use? Type the number.
= 22
! SFTP and SCP use it too.

? Which port does SMTP between mail servers use? Type the number.
= 25
! Programs of users send with 587 or 465.

? Which protocol leaves the mails on the server and keeps all devices the same?
- POP3
+ IMAP
- SMTP
! POP3 (110) usually downloads and deletes.

? Which port does IMAP use without TLS? Type the number.
= 143
! With TLS: 993.

? Which ports belong to NetBIOS, the old Windows file sharing?
- 80 and 443
+ 137 to 139
- 67 and 68
! Today, SMB runs directly over 445.

? Which protocol belongs to ports 67 and 68?
~ dhcp
! 67 server, 68 client, UDP.

? Which one is without a connection and without repeats?
- TCP
+ UDP
- HTTP
! Good for voice, video, games, DNS.

? Which record in DNS lists the servers that may send mail for a domain?
- MX
+ A TXT record with SPF
- AAAA
! MX says who receives.

? Which one signs mails with a key, so that changes are noticed?
+ DKIM
- DHCP
- POP3
! DMARC says what happens if SPF and DKIM fail.

? A device checks mails for unwanted advertising before they reach the mail server. What is it?
- Load balancer
+ Spam gateway
- Patch panel
! A UTM device joins several such functions with a firewall.
```

## Part 2: Devices, cables, Wi-Fi

Pages: [Cables](/networking/05-cables-and-ports/), [Wi-Fi](/networking/08-wifi/), [Home and office](/networking/09-home-and-office/).

```quiz
? Which device turns the light of a fibre connection at home into Ethernet?
- Cable modem
+ ONT
- DSL filter
! Optical network terminal.

? How long may a copper cable with twisted pairs be at most, in metres? Type the number.
= 100
! 90 in the wall plus 10 for the patch cables.

? Which plug has a network cable, and which a telephone cable?
+ RJ45 and RJ11
- RJ11 and RJ45
- LC and SC
! LC, SC and ST are for fibre.

? Which tool presses the wires into a patch panel or wall socket?
- Crimper
+ Punch-down tool
- Loopback plug
! The crimper is for plugs.

? Which Wi-Fi standard is Wi-Fi 6?
- 802.11ac
+ 802.11ax
- 802.11n
! n is 4, ac is 5, ax is 6, be is 7.

? Which band goes further through walls?
+ 2.4 GHz
- 5 GHz
- 6 GHz
! But it is slower and more crowded.

? Paying by holding a telephone to the terminal uses:
- Bluetooth
+ NFC
- RFID with long range
! Some centimetres of range, on purpose.

? What does a managed switch have that an unmanaged one does not?
- More electricity
+ Settings, for example VLANs
- A Wi-Fi antenna
! The unmanaged one is only plugged in.

? Which cable may be laid in the space above a ceiling through which air flows?
+ Plenum
- PVC
- Any
! It gives less poisonous smoke.

? A device feeds an access point with power over the network cable, though the switch cannot do it. What is it?
- UPS
+ PoE injector
- Repeater
! It sits between switch and access point.
```

## Part 3: Addresses and SOHO networks

Pages: [IPv4](/networking/03-ipv4-addresses/), [Home and office](/networking/09-home-and-office/), [VPN](/networking/33-wireguard/).

```quiz
? Which address is private?
- 172.32.0.5
+ 172.20.0.5
- 192.169.1.1
! 172.16.0.0 to 172.31.255.255, 10.0.0.0/8, 192.168.0.0/16.

? What do you change first on a new home router?
+ The default password of the administrator
- The colour of the cable
- The MAC address
! And then the firmware.

? A game server at home shall be reachable from the internet. What do you set up?
- A guest network
+ Port forwarding
- A static route on the PC
! Best with a DHCP reservation for the server.

? Why turn off UPnP?
+ Programs can open ports without asking
- It uses too much power
- It makes the Wi-Fi slower
! Malware can use it too.

? Where do visitors and cheap smart lamps belong?
- In the network of the office
+ In a separate guest or IoT network
- Behind port forwarding
! So they cannot reach your computers.

? Which network connects devices close to one person, for example by Bluetooth?
- MAN
+ PAN
- WAN
! Personal area network.

? An address given by a DHCP server is called:
- static
+ dynamic
- link-local
! It has a lease time.

? What does a VPN do for a worker in a hotel?
+ An encrypted tunnel to the company
- Faster Wi-Fi
- A public address for each device
! Others in the hotel network cannot read along.

? Which security do you choose for a new home Wi-Fi, if all devices can do it?
- WEP
- WPA2 with TKIP
+ WPA3
! WEP and TKIP are broken or old.

? Which internet access has the highest delay?
- Fibre
- Cable
+ Geostationary satellite
! About 36,000 km up and again down.
```

## Part 4: Windows commands and faults

Page: [Troubleshooting](/networking/43-troubleshooting/).

```quiz
? Which command shows only address, mask and gateway? Type it.
~ ipconfig
! With `/all` also MAC, DHCP and DNS servers.

? Which command empties the DNS cache of Windows? Type it.
~ ipconfig /flushdns
! Useful after a change of a record.

? Which command shows the way to a target, hop by hop, in Windows? Type it.
~ tracert
! On Linux and macOS it is traceroute.

? `pathping` is a mixture of ping and:
- netstat
+ tracert
- nslookup
! It measures loss at each hop.

? Which command shows open connections with the process number?
- `ipconfig /renew`
+ `netstat -ano`
- `net use`
! -a all, -n numbers, -o process number.

? Which command connects a network drive?
+ `net use Z: \\server\share`
- `netstat Z:`
- `ping \\server\share`
! It can also be done in the Explorer.

? The user has a link light, but the address 169.254.8.8. What do you try first?
- Reinstall Windows
+ `ipconfig /release` and `ipconfig /renew`
- Change the DNS server
! It asks the DHCP server again. If it still fails, check the server and VLAN.

? Voice over IP chops, downloads are fast. Which value is probably bad?
- Bandwidth
+ Jitter
- Number of IP addresses
! Packets arrive irregularly.

? Wi-Fi is good beside the access point, bad in the last room. First idea?
- DNS
+ Weak signal: move the access point or add one
- Wrong gateway
! Measure the signal in the room.

? File sharing does not work in the office, though everything is set. The network is set to "public" in Windows. What do you do?
+ Set it to "private"
- Turn off the firewall
- Change the cable
! In a public network, Windows hides the computer.
```
