---
title: Home and small office networks
description: Ways to the internet, what the router box really does, a safe setup step by step, port forwarding, and the servers of a small office.
sidebar:
  label: Home and small office
  order: 8
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, dnsmasq, nftables. Access lines, provider devices and web pages of routers cannot be tested in a lab. These parts come from standards and documentation.*

```story
Mira wants to look at the camera of the café from her sofa at home. In the café, it works perfectly. From home: nothing.
"The internet can go out of the café," she says, "but it seems that nobody can come in." Exactly. And that is good news. But why?
```

```guess
? Your home router gets thousands of knocks from strangers every day. What does it normally do with them?
- It asks you by e-mail
+ It throws them away silently
- It lets them in and checks them
! Programs search the whole internet for open doors, day and night. Your router drops everything that nobody inside has asked for.
```

## The basics first

### The workers in one box

```cards
switch | The switch | Connects the devices with cables
ap | The access point | Connects the devices by radio
person | The address office (DHCP) | Gives every new device an address
router | The router (with NAT) | Takes messages out and brings the answers in
firewall | The guard (firewall) | Stops strangers from outside
book | The phone book (DNS helper) | Finds numbers for names
```

When "the router is broken", usually only **one** of the workers has a problem. Each one leaves a different trace:

| What you see | Which worker? |
| --- | --- |
| No device gets an address | The address office |
| Cable works, Wi-Fi does not | The access point |
| Inside, everything works. Outside, nothing does | The router, or the line behind it |
| Numbers work, names do not | The phone book |

### From the wall to the box

How does the internet come into the house? There are different ways, and you see it at the socket in the wall:

```scene
title The line in the street needs a translator
w cable 0,0.5 "Street" "phone, TV or fibre"
m modem 34,0.5 "Modem or ONT" "translates"
r router 67,0.5 "Router box" "all the workers"
d laptop 100,0.5 "Devices"
w -- m
m -- r
r -- d
```

The **modem** translates between the line in the street and your network cable. For glass fibre, this translator is called **ONT**. Often it is already inside the router box.

### Why nobody can walk in

A company has one address at the street, but fifty people inside. It is the same with your router: **one** public address outside, and many private ones inside.

```scene
title Out is easy. In is not
c camera 0,1.2 "Camera" "192.168.1.20"
l laptop 0,0 "Laptop" "192.168.1.11"
r router 50,0.6 "Router" "203.0.113.7"
i internet 100,0.6 "Internet"
l -- r
c -- r
r -- i
step The laptop asks for a web page. The router writes into its book: "Laptop has asked." | l>r>i "page, please" | hi r
step The answer arrives. The router looks into the book: "This is for the laptop." In it goes. | i>r>l "the page" green | hi l
step Now Mira calls from home: "Show me the camera!" The router looks into its book. Nobody inside has asked for this. | i>r "camera?" red | hi r
step For whom is it? There is no note. So the router throws it away. | | hi r
step With **port forwarding**, you write a fixed note: "Knocks at port 8443 go to the camera." Now it works, for Mira and for **every stranger**. | i>r>c "port 8443" orange | hi c
```

That last sentence is important. A door that you open is open for the whole world. For a camera, there is a better way: a **VPN**, a private tunnel into the café. You will build one [later](/networking/33-wireguard/).

### Five minutes that make a new router safe

How do you get in? Type the address of the router into the browser, for example `http://192.168.1.1`. You find it with `ip route`, or on the label under the box. Then:

1. Change the **password of the router** itself. (Not the Wi-Fi password. The other one, on the settings page.)
2. Set a long **Wi-Fi password**, and choose WPA3 or WPA2.
3. Install the **updates**, or switch on automatic updates.
4. Switch off access to the settings page **from the internet**.
5. Give guests their own **guest Wi-Fi**.

```guess
? Why should guests of the café not use the same Wi-Fi as the cash desk?
- Because guests are slow
+ Because devices in one network can reach each other directly
- Because the name would be too long
! In one street, everybody can knock at every door. A guest with a virus on the laptop would be a neighbour of the cash desk. The guest Wi-Fi is another street, with a guard between them.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Subnetting](/networking/04-subnetting/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A small company buys a network camera. To see it from home, somebody opens a port on the router. The camera still has the password `admin`. After two weeks, it is part of an attack on a bank, and the provider switches off the line of the company on a Monday morning.

The box in the corner is a router, firewall, switch, access point, DHCP server and DNS server in one. Most people never look into it. This page opens it. In exams, this kind of network is called **SOHO**: small office, home office.

## Objectives

After this page you can:

- compare fibre, cable, DSL, mobile, satellite and radio as ways to the internet
- explain modem, ONT, router, and what "bridge mode" and "double NAT" are
- name the five jobs of a home router, and test each one alone
- set up a small network safely, with separate networks for guests and smart devices
- explain port forwarding, UPnP and a screened host, and their dangers
- name the servers of an office and what each one does

## Prerequisites

- [IPv4 addresses](/networking/03-ipv4-addresses/)
- [Wi-Fi](/networking/08-wifi/)

## Mental model

The router is the **porter of a house**. Inside, everybody has a room number (private address). Outside, the house has only one address (public address). The porter gives room numbers to new guests (**DHCP**), knows the phone book (**DNS**), writes the address of the house on every letter that goes out (**NAT**), and lets nobody in who was not expected (**firewall**).

```mermaid
flowchart LR
  subgraph lan["Inside: 192.168.1.0/24"]
    A["Laptop .163"] --- R
    B["Camera .20"] --- R
  end
  subgraph R["Router"]
    direction TB
    d["DHCP"]
    n["DNS"]
    t["NAT"]
    f["Firewall"]
    w["Switch + Wi-Fi"]
  end
  R ---|"public address<br/>203.0.113.50"| M["Modem or ONT"] --- P(("Provider"))
```

## In depth

### Ways to the internet

```bars
title Typical download speeds of different lines (they vary a lot between countries and offers)
DSL (phone line) | 10 | up to about 100 Mbit/s | orange
Mobile 5G | 30 | about 100 to 500 Mbit/s | blue
Cable TV line | 60 | up to about 1000 Mbit/s | blue
Glass fibre | 100 | 1000 Mbit/s and more | green
```

| Kind | Medium | Typical speed (down / up) | Device at home | Good to know |
| --- | --- | --- | --- | --- |
| **Fibre** (FTTH) | Glass | 100 Mbit/s to 10 Gbit/s, often the same in both directions | **ONT** (optical network terminal) | The best choice. Low latency |
| **Cable** | Coaxial cable of the TV network | 100 to 1000 / 10 to 50 | **Cable modem** (standard DOCSIS) | Shared with the neighbours: slower in the evening |
| **DSL** | Telephone wire | 10 to 250 / 1 to 40 | **DSL modem** | Falls with the distance to the building of the telephone company (the *exchange*). A **filter** separates telephone and data: one at **every telephone**, never in front of the modem. If one is missing: noise in calls, and the internet breaks when the phone rings |
| **Cellular** (4G, 5G) | Radio | 20 to 1000, changes | Router with a SIM | Good as a second line. Often a limited volume, and CGNAT |
| **Satellite** | Radio | 50 to 250 / 10 to 30 | Dish and modem | Works everywhere. High orbits have 600 ms latency, low ones 25 to 60 ms. Heavy rain disturbs |
| **WISP** | Radio from a local tower | 10 to 1000 | Antenna on the roof | A provider for villages. Needs a free line of sight |
| **Leased line** | Fibre or copper | Any, guaranteed | Router of the provider | For companies: expensive, with a contract about repair times (**SLA**) |

**How far does the glass go?** The provider's papers use these names:

| Name | The fibre ends | The rest of the way |
| --- | --- | --- |
| **FTTH** (home) | In your flat | Nothing. All glass |
| **FTTB** (building) | In the cellar | The cables of the house |
| **FTTC** (curb) | In the grey box in the street | The old telephone copper, with VDSL |

**One fibre for the whole street: PON** (passive optical network). The provider does not lay one fibre to each house. One device at the provider, the **OLT** (optical line terminal), sends light into one fibre, and a small glass part without power, the **splitter**, divides it to up to 32 or 64 houses. Two consequences:

- *Down*, all houses get the same light, and each ONT takes only what is addressed to it (it is encrypted).
- *Up*, all houses share one colour, so each may speak only in its own **time slot**. One broken ONT that speaks all the time disturbs all neighbours.

**No power, no telephone.** With fibre, the phone at home needs the ONT and the router, and both need a socket. In a power cut, even an emergency call does not work. A small battery (**UPS**) keeps both alive. The second way is a mobile phone.

Your battery is only half of the way. The box of the provider in the street needs power, too. If that one is dark, the internet is gone in spite of your UPS.

**Internet by TV cable that drops out:** each TV splitter in the flat divides the signal. A two-way splitter takes about 3.5 dB, so more than half. And a loose **F connector** (the screw plug) lets noise in. Connect the modem to the first socket or the first splitter, remove splitters that nobody needs, tighten the plugs, and look at the signal page of the modem.

**Asymmetric** means that the download is faster than the upload (the A in ADSL). For video calls, backups and own servers, the **upload** decides.

### Modem, ONT and router

- A **modem** or **ONT** only translates: from the line of the provider into Ethernet. It is layer 1 and 2.
- A **router** connects your network with that of the provider: layer 3.

**What does the router ask in "WAN connection type"?** Three answers are common, and the provider tells you which one:

| Type | What you must type in | Typical |
| --- | --- | --- |
| **DHCP** (dynamic) | Nothing | TV cable, fibre |
| **PPPoE** | User name and password, sometimes also a VLAN number | DSL, some fibre lines |
| **Static** | Address, mask, gateway and DNS servers, all from the provider | Company lines |

**New router, and no address from the provider?** Some modems and providers remember the MAC address of the **first** router and refuse others. Three ways: switch the modem off for a few minutes and on again, let the provider register the new router, or type the old MAC address into the new router (**MAC cloning**).

**The status page of the router shows `0.0.0.0` as WAN address?** Then it got **no** address from the provider. Look at the cable to the modem, the modem itself and the connection type.

Often both are in one box. If you put your **own** router behind the box of the provider, there are two routers, and both do address translation: **double NAT**. Web pages work, but port forwarding, some games and VPNs do not. Two ways out:

- Switch the provider's box to **bridge mode**. Then it is only a modem, and your router gets the public address.
- Or use your own box only as an **access point**, and switch off its DHCP server. Then there is one router.

**With two routers, use two different networks.** If your router gets 192.168.1.50 on the WAN side and also uses 192.168.1.0/24 for your own devices, it cannot decide which side is meant. Change your LAN, for example to 192.168.50.0/24.

How do you find a double NAT? Look at the outside address (**WAN**) of your own router. If it is private (`192.168.x.x`, `10.x.x.x`), there is another router in front. If it begins with `100.64` to `100.127`, the provider shares one public address between customers (**CGNAT**). Then nobody can reach you from outside, whatever you configure.

### The five jobs of the box, and a test for each

(In the basics, you met six workers. Switch and access point do the same job, "connect", so here they are one.)

| Job | What it does | Test | If only this fails |
| --- | --- | --- | --- |
| **Switch and Wi-Fi** | Connects the devices inside | `ping` another device | No device sees another |
| **DHCP** | Gives address, gateway and DNS server | `ip -br addr`: an address, and not 169.254 | "Connected, no internet" on **new** devices. Old ones still work |
| **DNS** | Passes questions about names on to the provider and remembers answers | `dig www.example.com` | `ping 9.9.9.9` works, but names do not |
| **Routing and NAT** | The way out, with address translation | `ping 9.9.9.9` | Inside everything is fine, outside nothing |
| **Firewall** | Lets answers in, but no new connections | A test from outside | You notice nothing. That is the dangerous case |

**Restart in the right order.** First the **modem** or ONT, and wait until it is online. Then the **router**, because it gets its address through the modem. Then the **PCs**, because they get theirs from the router. In the other order, each device asks somebody who is not ready yet.

**All devices land on wrong pages, although the names are right?** Perhaps somebody changed the DNS server **in the router**. Then: disconnect the line, reset the router to factory settings, update its firmware, set a new administrator password, switch administration from outside off, enter a DNS server that you trust, empty the DNS caches, and change all passwords that you typed in the meantime.

**The reset button.** It is a small button in a hole, so that nobody presses it by mistake. Hold it with a paper clip for about 10 seconds, and the router has its **factory settings**. Use it if you forgot the administrator password, or before you give the router away. Afterwards **everything** is gone: enter the data of the provider, the network name, the passphrase and a new administrator password again. A short press often only restarts the device.

This is the same in our lab router. When the laptop asks for an address, it gets these four things:

```console
$ sudo ./get-address laptop
udhcpc: started, v1.37.0
udhcpc: broadcasting discover
udhcpc: broadcasting select for 192.168.1.163, server 192.168.1.1
udhcpc: lease of 192.168.1.163 obtained from 192.168.1.1, lease time 43200
address:     192.168.1.163/24
gateway:     192.168.1.1
dns servers: 192.168.1.1
server:      192.168.1.1
lease time:  43200 seconds
```

The lines with `udhcpc` are the conversation: "Is there a server?" (discover), "I take this one" (select), "It is yours" (lease). Gateway, DNS server and DHCP server are all the same box. The address is only borrowed, here for 43200 seconds, so 12 hours.

### Set up a new router

Do these steps in this order, before anybody uses the network:

1. **Connect with a cable** and open the web page of the router. The address is on the label, for example `192.168.1.1`.
2. **Change the administrator password.** The default ones are on the internet in long lists.
3. **Update the firmware,** and switch on automatic updates. A router without updates for years belongs in the bin.
4. **Choose the inner network.** If you use a VPN to a company, do not take 192.168.0.0/24 or 192.168.1.0/24, because the company may use the same one.
5. **DHCP:** a range for guests and laptops, for example .100 to .199. Give printers, cameras and storage a **reservation**, so that they always have the same address.
6. **Wi-Fi:** an own name (the one from the factory often tells the maker, and so the known holes and default passwords; and put no family name or flat number into the new one), WPA3 or WPA2 with AES, a long password. Switch off WPS.
7. **A guest network** with an own name. It may go only to the internet.
8. **Smart devices** (lamps, cameras, TV) go into the guest network or an own one. They get updates rarely and are broken into first.
9. **Switch off what you do not need:** administration from the internet, UPnP, Telnet.
10. **Save the configuration** into a file, and write down what you did.

**A firmware update without tears:** (1) save the configuration into a file. (2) Take the file for **exactly** this model, only from the maker. (3) Never cut the power during the update. A half written firmware can make the device useless.

Place the router in the middle of the flat and high up, not in the cupboard with the electricity meter.

**No cable possible, and the Wi-Fi does not reach?** Two kinds of small boxes use wires that are already in the wall, always in pairs:

| | Uses | Good and bad |
| --- | --- | --- |
| **Powerline** | The power sockets | Quick to set up. Slow or unstable with old wiring, over different circuits, behind a multiple socket with surge protection, and beside noisy machines |
| **MoCA** | The coaxial cable of the TV | Usually faster and steadier. Needs a TV socket in both rooms, fitting splitters, and a filter so that the signal does not leave the flat |

**Filters in the router.** Many home routers offer three kinds. Know what they can do, and what not:

| Filter | Does | Limits |
| --- | --- | --- |
| **IP filtering** | Allows or blocks certain addresses or ports, for example "the camera 192.168.1.40 may not go to the internet" | Give the device a DHCP reservation first, otherwise its address changes. Large services use many changing addresses, so blocking a website this way hardly works |
| **Content filter**, parental control | Blocks kinds of pages (gambling, violence), often per device and time of day | Works by names. Mobile data and VPN go around it |
| **DNS filter** | The DNS server gives no address for dangerous names. You set, for example, the address of a filtering DNS service in the router | A device with its own DNS server or DNS over HTTPS (DNS questions hidden in encrypted web traffic, [DNS: own zones and DNSSEC](/networking/22-dns-advanced/)) goes around it |

Test each filter: once with something forbidden, once with something allowed, and from a second device.

**Metered connections in Windows.** With mobile data or a hotspot, every gigabyte may cost money. Settings, Network & internet, your connection, **Metered connection: On**. Then Windows downloads large updates later, and programs such as OneDrive stop synchronizing. If a PC "gets no updates", check whether somebody switched this on for the office network.

### In from outside: port forwarding

Your devices have private addresses. Nobody on the internet can reach them. If you want to offer something, you tell the router: "What arrives at my port 8080 goes to 192.168.1.20, port 80."

```mermaid
sequenceDiagram
  participant I as Somebody outside
  participant R as Router 203.0.113.50
  participant C as Camera 192.168.1.20
  I->>R: to 203.0.113.50 port 8080
  Note over R: Rule: 8080 goes to 192.168.1.20 port 80
  R->>C: to 192.168.1.20 port 80
  C->>R: Answer
  R->>I: Answer, from 203.0.113.50 port 8080
```

Checklist when it does not work: Does the inner device have a fixed address or a reservation? Does the service run, tested from inside? Is the WAN address of the router public? Does the provider block the port? Did you test from **outside**, for example with the phone without Wi-Fi? (From inside, many routers cannot do it: see [hairpin NAT](/networking/23-nat/).)

| Word | Meaning | Danger |
| --- | --- | --- |
| **UPnP** | Programs may open ports in the router themselves, without asking you | Malware can do it too. Switch it off |
| **DMZ host** in home routers | **All** ports go to one inner device | Everything on it is open to the world. Do not use it. (A real DMZ is something else: [Firewalls](/networking/30-firewalls-and-acls/)) |
| **Port triggering** | The router opens the port only for some time, **after** an inner device has sent something on a certain other port, and only to this device. You need no fixed inner address. For some games and old telephone programs |
| **Dynamic DNS** (DDNS) | A name that always points to your changing address | Fine, but it makes you easy to find |

**The better way: a VPN** (virtual private network). It is an encrypted tunnel through the internet. A far device behaves as if it were plugged in at home. And without the right key, the port does not even answer, so strangers see nothing. Open one single port for WireGuard, and reach the camera, the printer and the storage through it, as if you were at home. See [WireGuard](/networking/33-wireguard/).

### Servers and other helpers in an office

| Role | What it does | Protocols |
| --- | --- | --- |
| **File server**, NAS | Shared directories | SMB, NFS |
| **Print server** | Collects print jobs and gives them to the printers | IPP (TCP 631), RAW (TCP 9100) |
| **Mail server** | Receives and sends mail. Today mostly in the cloud | SMTP, IMAP |
| **Web server** | Pages and applications | HTTP, HTTPS |
| **Database server** | Structured data for applications | MySQL 3306, PostgreSQL 5432, SQL Server 1433 |
| **DHCP, DNS server** | Addresses and names | DHCP, DNS |
| **Directory, AAA server** | Who are you, what may you do, what did you do? (Authentication, authorization, accounting) | LDAP, RADIUS, TACACS+ |
| **Time server** | The same time for all | NTP |
| **Syslog server** | Collects the logs of all devices | Syslog |
| **Proxy** | Fetches web pages for others, filters and logs | HTTP |
| **Spam gateway** | Checks mail before the mail server sees it | SMTP |
| **Load balancer** | Divides requests between several servers | |
| **UTM** (unified threat management) | Firewall, virus scan, web filter and VPN in one box, for small companies | |

**Print jobs hang in the queue of a Windows print server?** Restart the service **Print Spooler** and empty the queue. A PC that prints **directly** to the IP address of the printer does not need the server, but then drivers, rights and queues are no longer managed in one place.

**The printer prints pages full of strange characters?** First print the **test page of the printer itself**, from its own menu. If this page is good, the printer is fine, and the PC speaks the wrong language to it. The two common languages are **PCL** and **PostScript**. Install the right driver for exactly this model.

**A branch without a print server:** normally each job would travel to headquarters and back. With **branch office direct printing**, the central server gives only the driver and the settings, and the PC sends the job directly to the printer beside it. Other ways with the same effect: a small print server in the branch, managed from headquarters, or a cloud print service that sends the job locally.

**IoT** means things with a network connection that are no computers: thermostats, locks, cameras. In factories, one speaks of **ICS** or **SCADA**: systems that control machines, pumps and power stations. They are often 20 years old and cannot be updated. So they get their own network, separated by a firewall.

### When the internet is slow or goes away

| Symptom | Look at |
| --- | --- |
| Slow in the evening, only | Cable or mobile: shared line. Measure at 4 in the morning for comparison |
| Slow, only with Wi-Fi | [Wi-Fi](/networking/08-wifi/). Test with a cable at the router |
| Download fine, calls bad | Full upload, for example by a backup. Limit the backup, or use priorities (QoS) |
| Goes away every few minutes | The log of the router: does the line fall (DSL, light level), or does the router restart (heat, power supply)? |
| Only one device | This device: address, DNS, its Wi-Fi |
| Only one website | The website, or the DNS server. Try another network, such as the phone |

**A speed test** measures only the way from your device to the test server. Do it with a cable, with everything else switched off, and note download, upload and latency.

## Worked example

**Problem:** a workshop with 6 people gets a new fibre line. Now "the printer is away", and the owner cannot reach the camera from home any more.

1. **What was changed?** The provider brought a new box (ONT with a router), and the technician connected the old router behind it.
2. **Look at two addresses.** The old router has the WAN address `192.168.178.20`. That is private. So there are two routers: double NAT. The port forwarding for the camera is in the old one, but the packets from outside already end at the new one.
3. **And the printer?** A laptop near the new box uses its new Wi-Fi and has `192.168.178.31`. The printer is behind the old router and has `192.168.1.50`. These are two different networks, and the old router lets nobody in from outside. That is its job.
4. **Decision:** one router is enough. The new box can do bridge mode? No, this provider does not allow it. So: the old router becomes an access point. Its DHCP is switched off, and the cable goes from a LAN port to a LAN port.
5. The new box gives out all addresses. It gets a reservation for the printer and the camera.
6. The camera gets no open port again. The new box can do a WireGuard VPN, and the owner uses it on the phone.
7. **Check:** all devices have an address from the same network, printing works, and a test from the mobile network reaches the camera only with the VPN switched on.

## Demo lab

A real small home network, with a router that does DHCP, DNS, NAT and firewall. In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

```mermaid
flowchart LR
  laptop --- sw1
  camera --- sw1
  sw1 --- home["home (router)<br/>192.168.1.1 | 203.0.113.50"] --- internet["internet<br/>203.0.113.1<br/>shop.example"]
```

1. `sudo ./09-home-and-office/setup.sh`
2. `on laptop ip -br addr`: the card `eth0` has no address yet.
3. **DHCP:** `sudo ./get-address laptop` and `sudo ./get-address camera`. (`get-address` is a small program of the labs. It asks for an address on the given node.) The laptop gets one between .100 and .199, and the camera always `192.168.1.20`: a reservation for its MAC address.
4. **DNS and NAT:** `on laptop curl -s http://shop.example/` shows `hello from internet`.
5. **Who does the shop see?** `sudo journalctl -u netlab-web-internet-80 -o cat | tail -1`:

   ```console
   ::ffff:203.0.113.50 - - [23/Dec/2026 07:24:55] "GET / HTTP/1.1" 200 -
   ```

   One line of the web server's log: the address of the visitor, two unused fields (`- -`), the time, the request, `200` = everything fine, and `-` = size unknown.

   Not 192.168.1.163, but the **public address of the router**. (`::ffff:` in front is only the way in which this program writes IPv4 addresses.) This is NAT.
6. **From outside:** `on internet curl -s http://203.0.113.50:8080/` shows `hello from camera`: the port forwarding. Port 81 fails, because there is no rule for it: `on internet curl -sS -m 3 http://203.0.113.50:81/`.
7. **The leases:** `cat /run/netlab/leases`. Each line has: end of the lease (in seconds since 1970), MAC address, IP address, name (`*` if unknown), and the identification of the client.
8. **The rules of the router:** `on home nft list ruleset`. Find `masquerade` (NAT for the way out), `dnat to 192.168.1.20:80` (port forwarding) and `policy drop` (everything else is thrown away **silently**). It stands in the chain `forward`, so it is only for traffic that passes **through** the router. In step 6, port 81 was addressed to the router **itself**. This rule does not see it. You got "refused" because no program listens there. The page [Firewalls](/linux/13-firewalls/) explains the language.
9. `sudo ./09-home-and-office/teardown.sh`

## Exercises

**Recall**

1. What does an ONT do, and what does a router do?
2. Name the five jobs of a home router.
3. Why is UPnP dangerous?

**Apply**

4. In the lab: forward port 2222 of the router to port 80 of the **laptop**. The rule goes like this: `on home nft add rule ip nat prerouting iifname "wan" tcp dport 2222 dnat to ADDRESS:PORT`. How do you test it? (Start a server first: `on laptop python3 -m http.server 80`.)
5. A backup sends 90 gigabytes over an upload of 20 Mbit/s. How many hours does it take?
6. Which addresses do you give in a home network to: router, printer, DHCP range, guests?

**Troubleshoot**

7. The WAN address of a router is 100.72.3.9. The port forwarding is correct and does not work. Why?
8. Since yesterday, new phones get no internet, but the old PCs work. Which job of the router is broken?
9. In the lab, the shop sees `203.0.113.50` for the laptop and for the camera. How can the router know to whom an answer belongs?

**Design**

10. A doctor's office: 5 PCs with patient data, a printer, Wi-Fi for patients, a heating control with internet access. Draw the networks.
11. A shop loses 2000 per hour without internet. What do you propose?
12. The owner wants to work on the PC in the office from home. Compare: port forwarding of RDP (Remote Desktop, the screen of a Windows PC over the network, port 3389), VPN, a remote support service.

<details>
<summary>Solutions</summary>

1. The ONT translates light into Ethernet. The router connects two networks and chooses the way.
2. Switch and Wi-Fi, DHCP, DNS, routing with NAT, firewall.
3. Every program inside, also malware, can open ports without your knowledge.
4. `on home nft add rule ip nat prerouting iifname "wan" tcp dport 2222 dnat to 192.168.1.163:80` (use the real address of the laptop). Test from outside: `on internet curl -s http://203.0.113.50:2222/`. The rule `ct status dnat accept` in the firewall already allows all forwarded connections.
5. 20 Mbit/s are 2.5 megabytes per second. 90 000 ÷ 2.5 = 36 000 seconds = 10 hours.
6. For example router .1, printer .10 as a reservation, DHCP .100 to .199. The guests get an own network, such as 192.168.20.0/24.
7. 100.64.0.0/10 is CGNAT. The provider shares the public address, and packets from outside never reach the router. Ask for a public address, use IPv6, or a VPN to a server outside.
8. DHCP. The old PCs still have a valid lease. Is the range full, or did the service stop?
9. It keeps a table of all connections with addresses and ports. Each connection has a different port. See [NAT](/networking/23-nat/).
10. Four networks: PCs and printer; patients (only internet, with isolation); heating (only to its maker's service); management of the devices. A firewall between all of them, no way from the patients or the heating to the PCs.
11. A second line of another kind, for example 5G besides fibre, and a router that changes automatically. Test the change every month.
12. An open RDP port is attacked within hours: never. A VPN with a second factor and then RDP: good. A remote support service is simple, but you trust its maker with everything.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./get-address laptop`, then `sudo ./09-home-and-office/break.sh`, and then **`sudo ./get-address laptop` again** (the laptop "was restarted").

**What the user reports:** "Since the router was restarted, my laptop has no internet. http://shop.example/ doesn't open. The Wi-Fi shows full signal."

There are two faults, both on the router. A hint for the first: compare the settings that the laptop got with the picture above. A hint for the second: compare `on home nft list ruleset` with the first part of the lab, or with `setup.sh`.

<details>
<summary>Solution</summary>

1. The laptop got `gateway: 192.168.1.254`. No such device exists: `on laptop ip neigh` shows it as `FAILED`. The router is .1. The DHCP server gives out a wrong gateway. In the program that runs on `home`, the option is `--dhcp-option=option:router,192.168.1.254` (`ps aux | grep dhcp-range` shows it). For a quick repair on the laptop: `on laptop ip route replace default via 192.168.1.1`. The real repair is on the server, because every other device gets the wrong value too.
2. Now `curl` still gets no answer, but `on laptop ping -c 1 192.168.1.1` works. `on home nft list table ip nat` shows an empty `postrouting` chain: the `masquerade` rule is gone. The packets leave with the private address 192.168.1.163, and the shop cannot answer it. `on home nft add rule ip nat postrouting oifname "wan" masquerade`. Now the page opens.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which device ends the glass fibre of the provider in a house? Type the abbreviation.
~ ont
! Optical network terminal.

? The WAN address of your router is 192.168.0.12. What does it mean?
- Everything is fine
+ There is another router in front: double NAT
- The DHCP range is full
! A private address on the outside.

? Which access is shared with the neighbours over the TV cable?
- DSL
+ Cable (DOCSIS)
- Fibre
! In the evening it can be slower.

? `ping 9.9.9.9` works, but no website opens by name. Which job of the router fails?
- NAT
+ DNS
- DHCP
! The way out works. Only names do not.

? What should you do first with a new router?
- Open the ports for the camera
+ Change the administrator password
- Switch on UPnP
! Then update the firmware.

? How does the printer always get the same address, although DHCP is used?
+ With a reservation for its MAC address
- With port forwarding
- With a guest network
! The server knows the MAC address.

? Which is the safest way to reach a camera at home from outside?
- Port forwarding to the camera
- DMZ host
+ VPN
! Only the VPN port is open, and it does not answer strangers.

? Which abbreviation stands for systems that control machines in factories?
- NAS
+ SCADA
- SOHO
! They need a network of their own.

? A router gets the address 100.80.1.5 from the provider. What is this?
+ CGNAT: several customers share one public address
- A normal public address
- A DHCP error
! 100.64.0.0/10. Port forwarding cannot work.

? What does a server see as the sender when a laptop at home opens its page?
- The private address of the laptop
+ The public address of the router
- The MAC address of the laptop
! The router replaces it. This is NAT.
```

## Common mistakes

- **Two DHCP servers** in one network, because an old router became an "access point" with its DHCP still on. Devices get random gateways.
- **Testing port forwarding from inside.**
- **Judging the line by a Wi-Fi speed test.**
- **One network for everything,** from the patient data to the coffee machine.
- **Restarting the router as the only method.** It hides the cause. Look into the log first.

## In production

- **Branch offices** use the same ideas with better devices: two lines, a firewall, a VPN to the headquarters, central management (**SD-WAN**, see [Network design](/networking/41-network-design/)).
- **Cloud:** a virtual network with a **NAT gateway** is the same picture: private addresses inside, one public address outside, nothing comes in by itself.
- **Home offices** are part of the company network today. A list of "how to test your home line" saves the help desk hours.

## Oral questions

1. *What happens inside the box when you switch on a new phone?* Strong answer: Wi-Fi join, DHCP, gateway and DNS, first name lookup, NAT entry, answer back. ([The five jobs](#the-five-jobs-of-the-box-and-a-test-for-each))
2. *A customer says "the internet is slow". How do you find the reason?* Strong answer: cable test at the router, one device or all, time of day, upload, latency, the log. ([Slow or gone](#when-the-internet-is-slow-or-goes-away))
3. *What is double NAT, how do you see it, how do you solve it?* Strong answer: private WAN address, two routers, bridge mode or access point mode. ([Modem, ONT and router](#modem-ont-and-router))
4. *Why not simply open a port?* Strong answer: scans, weak devices, updates, VPN as the better way. ([Port forwarding](#in-from-outside-port-forwarding))
5. *Plan the network for a small doctor's office.* Strong answer: separate networks, firewall, guests, updates, backup, documentation. ([Set up a new router](#set-up-a-new-router))

## Cheat sheet

| Fact | Value |
| --- | --- |
| Fibre / cable / DSL ends at | ONT / cable modem / DSL modem |
| Private WAN address | Double NAT |
| 100.64.0.0/10 on the WAN | CGNAT |
| Best latency to worst | Fibre, cable, DSL, mobile, low satellite, high satellite |

| Test | Proves |
| --- | --- |
| Address is not 169.254 | DHCP |
| `ping 192.168.1.1` | Cable, Wi-Fi, router alive |
| `ping 9.9.9.9` | Routing, NAT, provider |
| `dig www.example.com` | DNS |
| `curl` from the mobile network | Port forwarding |

## Primary sources

- [RFC 7084: requirements for IPv6 home routers](https://www.rfc-editor.org/rfc/rfc7084), [RFC 6598: CGNAT addresses](https://www.rfc-editor.org/rfc/rfc6598)
- [`dnsmasq(8)`](https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html), [nftables wiki: NAT](https://wiki.nftables.org/wiki-nftables/index.php/Performing_Network_Address_Translation_(NAT))
- [NIST: security for consumer routers](https://csrc.nist.gov/pubs/ir/8425/a/final)
- [CISA: securing home networks](https://www.cisa.gov/news-events/news/home-network-security)

```next
You know the workers in the box, and you know what "open a port" really means.
The Blue Cup is doing well. Guests, cash desks, cameras and office should each get their own street now. But you have only one block of 256 addresses. Can you cut a street into pieces? You can, and there is a trick that you can do in your head.
/networking/04-subnetting/ | Subnetting
```
