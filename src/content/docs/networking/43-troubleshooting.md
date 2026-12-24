---
title: Troubleshooting
description: "Finding network faults with a method: seven steps, layer by layer, all tools on Linux, Windows and Cisco, symptom tables, and a final lab with twelve faults."
sidebar:
  label: Troubleshooting
  order: 43
---

*Tested on Ubuntu 26.04.1 LTS with iproute2 6.19, curl 8.18.0 and nginx 1.28.3. The parts for Windows, macOS and Cisco come from the documentation of the makers. We did not run them.*

```story
9:12. "Nothing works!" Three people stand around you. One says: "It is the firewall." The second one: "Restart everything!" The third one: "Yesterday, it was all right."
You do not touch anything. You ask a question. And then another one. After four questions, you walk to a cabinet and plug in a cable.
"How did you know that?" You did not know it. You **excluded** everything else.
```

```guess
? I think of a number between 1 and 1000. You may ask only yes-or-no questions. How many do you need, at the very most?
- About 500
- 100
+ 10
! "Is it larger than 500?" Each good question cuts the rest in half. Troubleshooting is the same game: do not guess the fault. **Halve the world.**
```

## The basics first

### Not guessing, but halving

A web page does not open. There are perhaps ten stations between the person and the server. A beginner tries one thing after the other. You ask in the **middle**:

```scene
title Halve the way
a laptop 0,0.5 "PC"
b switch 25,0.5 "Switch"
c router 50,0.5 "Router"
d internet 75,0.5 "Internet"
e server 100,0.5 "Website"
a -- b
b -- c
c -- d
d -- e
step First question, in the middle: does the **router** answer? | a>b>c "ping" | hi c
step **Yes.** So the PC, the cable and the switch are fine. You never have to think about them again. | c>b>a "yes" green | hi a,b,c
step Next question, in the middle of the **rest**: does something on the internet answer? | a>b>c>d "ping" | hi d
step **No.** So the fault lies between the router and the internet. Two questions, and only one place is left. | c>d "here!" red | hi c
```

### The seven steps

All professionals work in about the same order. The exams ask for it, too:

```boxes
title From the call to the diary
row
seg 1 Ask | what exactly? since when? who? | blue
row
seg 2 Suspect | what could it be? the simple things first | purple
row
seg 3 Test | am I right? if not: back to 2 | purple
row
seg 4 Plan | what do I change, and what could go wrong? | orange
row
seg 5 Do it | one change, not three | orange
row
seg 6 Check | does **everything** work again? | green
row
seg 7 Write down | for the next time | green
```

Beginners jump from 1 directly to 5. This is why they need three hours.

### Five questions that are worth more than any tool

1. **What exactly** do you see? ("Nothing works" is not an answer. Which program, which message?)
2. **Since when?** 
3. **What has changed** shortly before? (The answer is always "nothing". Ask again.)
4. **Who else** has it? Only you, the floor, everybody?
5. **What still works?**

```guess
? One person cannot print. Ten others in the same room can. What have you already excluded?
+ The printer, the switch and the network, at least for the most part
- Nothing
! If others can do it, everything that they share is fine. So look only at what this **one** person has alone: the PC, the cable, the settings.
```

### Let the answer point the way

```cards
question | Silence, timeout | Something swallows it: a firewall, a missing way, a dead device
no | Refused | The computer is there, but the program is not
book | Name not found | The phone book, DNS
person | 403, 401 | You are at the right place, but you may not
gear | 500, 502 | The server itself has a problem
clock | Slow | Loss, distance, or a busy server
```

### The two rules

> **1. Change only one thing at a time.** Otherwise, you do not know what helped.
>
> **2. If a change did not help, undo it.** Otherwise, you soon have two faults.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [One request, packet by packet](/networking/44-one-request/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

It is Monday, 9:05. "The internet is broken." One engineer restarts the router, changes the DNS server, unplugs a cable and reinstalls a driver. After an hour it works, and nobody knows why. On Tuesday it is broken again.

The other engineer asks two questions, runs four commands, and says after five minutes: "Your computer has the wrong gateway. I have corrected it, and the DHCP server gave out the wrong value, so I have corrected that too."

The difference is not talent. It is **a method**. You can learn it, and all network exams ask for it.

## Objectives

After this page you can:

- name and use the seven steps of troubleshooting
- choose a starting point: from below, from above, or in the middle
- find the broken layer with a handful of commands in two minutes
- use the right command on Linux, Windows, macOS and Cisco
- say from a symptom which causes are probable
- choose the right tool for a cable, a fibre or a radio problem
- find twelve different faults in one network

## Prerequisites

All pages before. This page connects them.

## Mental model

A doctor does not start with an operation. First questions, then a suspicion, then a test that can prove the suspicion **wrong**. Only then treatment, and at the end the check: are you really well again?

```mermaid
flowchart TB
  a["1. Identify the problem"] --> b["2. Establish a theory<br/>of the probable cause"]
  b --> c["3. Test the theory"]
  c -->|"wrong"| b
  c -->|"right"| d["4. Plan of action"]
  d --> e["5. Implement it,<br/>or escalate"]
  e --> f["6. Verify everything works,<br/>prevent it next time"]
  f --> g["7. Document"]
```

## In depth

### The seven steps

These are the steps of CompTIA, in the order that the exam wants. Learn them by heart, and then really use them.

**1. Identify the problem**

- **Gather information.** What exactly? What does the message say, word for word?
- **Question the users.** Kindly. "Since when? What did you do just before?"
- **Identify symptoms.**
- **Determine if anything has changed.** The most valuable question of all. Most faults come after a change.
- **Duplicate the problem, if possible.** A fault that you can produce is half solved.
- **Approach multiple problems individually.** Two faults at the same time: one after the other.

**2. Establish a theory of probable cause**

- **Question the obvious.** Is it plugged in? Is it switched on?
- **Consider multiple approaches:** from the top to the bottom of the layers, from the bottom to the top, or **divide and conquer**.

**3. Test the theory to determine the cause**

- Confirmed: decide the next steps.
- Not confirmed: a **new theory**, or **escalate** (pass it to somebody who knows more or may do more).

**4. Establish a plan of action** to resolve the problem, **and identify potential effects.** Who loses the connection if you restart the switch now?

**5. Implement the solution, or escalate as necessary.**

**6. Verify full system functionality** and, if applicable, implement **preventive measures**. Let the user test, not only yourself.

**7. Document findings, actions, outcomes and lessons learned** throughout the process.

:::tip
Trap in the exam: "What do you do **next**?" Look for which step has just been finished. After a confirmed theory comes the **plan**, not the repair. After the repair comes **verify**, not document.
:::

**Four rules from practice:**

1. **One change at a time.** Otherwise you do not know what helped.
2. **Undo what did not help**, before you try the next thing.
3. **A test must be able to prove you wrong.** "I restart it and look" proves nothing.
4. **Write down the time and what you see**, also during the hurry.

**It comes only now and then?** Then "it works now" is no proof. If the fault came about once a day, watch for several days before you close the ticket.

### Where do I start?

| Way | How | Good if |
| --- | --- | --- |
| **From below** (bottom-up) | Cable, link, address, route, port, application | Nothing works at all; new installation |
| **From above** (top-down) | Application first, then deeper | One application is broken, others work |
| **In the middle** (divide and conquer) | `ping` to the target: works? The fault is above. Does not? Below | Almost always: halves the problem |
| **Follow the path** | Device by device along the way of the packet | Large networks |
| **Compare** (spot the difference) | What is different at the computer where it works? | A colleague beside you has no problem |
| **Swap** | Other cable, other port, other computer | Suspicion of hardware |

**The classic order of pings.** Each step adds one more part. The first one that fails shows you where to look:

| Step | `ping` to | If it works, this is good |
| --- | --- | --- |
| 1 | `127.0.0.1` | The network software of this computer |
| 2 | The own address, for example 192.168.1.20 | The IP settings: this address is really active. Nothing leaves the computer, so card and cable are **not** tested yet |
| 3 | The gateway, for example 192.168.1.1 | Card, cable or Wi-Fi, switch, VLAN |
| 4 | An address outside, for example 1.1.1.1 | Router, provider, NAT |
| 5 | A name, for example `example.com` | DNS |

**Three questions narrow it down more than any tool:**

1. **Who?** Only one person, a room, a building, everybody? One person: the computer or its cable. One room: the switch or the VLAN. Everybody: router, server, provider.
2. **What?** One page, all pages, everything?
3. **Since when?** Suddenly or slowly? Always, or sometimes?

**Which ticket comes first?** Not the one of the loudest person, not the one of the boss, and not simply the oldest. Two questions make the **priority**:

- **Impact:** how many people, or how important a service?
- **Urgency:** how soon does it hurt?

"The till does not work at noon" beats "the director's second monitor is dark". High impact **and** high urgency: at once.

### The two-minute check

Seven commands, from near to far. Each one splits the problem.

```mermaid
flowchart TB
  a["1. ip -br link<br/>Is the link up?"] -->|"no"| A["Cable, port, driver"]
  a -->|"yes"| b["2. ip -br addr<br/>Is the address right?"]
  b -->|"no, or 169.254"| B["DHCP, VLAN"]
  b -->|"yes"| c["3. ip route, then ping GATEWAY"]
  c -->|"no"| C["Gateway, VLAN, ARP"]
  c -->|"yes"| d["4. ping 1.1.1.1<br/>an address outside"]
  d -->|"no"| D["Routing, NAT, firewall, provider"]
  d -->|"yes"| e["5. dig NAME"]
  e -->|"no"| E["DNS"]
  e -->|"yes"| f["6. nc -vz HOST PORT"]
  f -->|"no"| F["Firewall: timeout<br/>Service: refused"]
  f -->|"yes"| g["7. curl -v URL"]
  g -->|"no"| G["TLS, HTTP, application, MTU"]
```

```bash
ip -br link
ip -br addr
ip route
ping -c 3 192.168.10.1
ping -c 3 1.1.1.1
dig +short www.example.com
nc -vz -w 3 www.example.com 443
curl -v https://www.example.com
```

- `-br`: brief, one line per interface.
- `-c 3`: three packets, then stop.
- `+short`: only the answer.
- `-v`: tell more. `-z`: only test the connection, send nothing. `-w 3`: wait at most 3 seconds.

**A failed ping proves little.** Many firewalls drop ping. A successful one proves much: layers 1 to 3 work, in both directions.

### Read the messages exactly

| Message | It means | Look at |
| --- | --- | --- |
| `Network is unreachable` | My computer has **no route** | Default gateway |
| `Destination Host Unreachable`, from **my own** address | Nobody answered ARP | Gateway address, VLAN, target off |
| `Destination Net Unreachable`, from a **router** | This router has no route | Routing at exactly this router |
| `Time to live exceeded` | Loop, or a hop of traceroute | Routing |
| `Request timeout`, 100% loss | Sent, nothing came back | Firewall, return path, NAT |
| `Could not resolve host` | DNS gave no address | DNS |
| `Connection refused` | Target reached, **no program** on this port | Service |
| `Could not connect to server` (new versions of curl) | Refused, or host unreachable. curl does not say which: ask `nc -vz` | Service, then address |
| `Connection timed out` | No answer at all to TCP | Firewall, routing |
| `Connection reset by peer` | It stood, then somebody cut it | Program, firewall, proxy |
| `No route to host` with TCP | ARP failed, or a firewall answered "reject" | Neighbour, firewall |
| `certificate has expired`, `no alternative certificate subject name` | TLS | Certificate, clock |
| `502`, `503`, `504` | The proxy is alive, the server behind it is not | Backend |

**`PING: transmit failed. General failure.` on Windows:** the packet did **not even leave** the PC. So do not search in the network. Look at the adapter (switched off?), the address and route (`ipconfig`, `route print`), a VPN or security program that blocks, and the driver.

**`(DUP!)` in the answer of ping** means: more than one answer came to the same question. Causes: a loop or a faulty bundle, two devices with the same IP address, or you have pinged a broadcast or multicast address.

### The commands on every system

| Task | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Show addresses | `ip addr` | `ipconfig`, `ipconfig /all` | `ifconfig` |
| New DHCP lease | `networkctl renew IF` | `ipconfig /release`, then `ipconfig /renew` | `sudo ipconfig set en0 DHCP` |
| Routing table | `ip route` | `route print`, `netstat -r` | `netstat -rn` |
| Add a route | `sudo ip route add 10.20.0.0/16 via 192.168.1.254` | `route -p add 10.20.0.0 mask 255.255.0.0 192.168.1.254` | `sudo route add 10.20.0.0/16 192.168.1.254` |
| Neighbours (ARP) | `ip neigh` | `arp -a` | `arp -a` |
| Reach a target | `ping -c 4 HOST` | `ping HOST` (4 times), `ping -n 10 HOST` (10 times), `ping -t` (endless) | `ping -c 4 HOST` |
| Way to the target | `traceroute`, `mtr`, `tracepath` | `tracert`, `pathping` | `traceroute` |
| Ask DNS | `dig`, `nslookup`, `resolvectl` | `nslookup`, `Resolve-DnsName` | `dig`, `nslookup` |
| Empty the DNS cache | `resolvectl flush-caches` | `ipconfig /flushdns` | `sudo dscacheutil -flushcache` and `sudo killall -HUP mDNSResponder` |
| Connections and ports | `ss -tulpn` | `netstat -ano` | `netstat -an`, `lsof -i` |
| Test a port | `nc -vz HOST PORT` | `Test-NetConnection HOST -Port PORT` | `nc -vz HOST PORT` |
| Biggest packet | `ping -M do -s 1472 HOST` | `ping -f -l 1472 HOST` | `ping -D -s 1472 HOST` |
| Capture | `tcpdump`, Wireshark | Wireshark, `pktmon` | `tcpdump`, Wireshark |
| Name of the computer | `hostname` | `hostname` | `hostname` |
| Wi-Fi | `iw dev`, `nmcli dev wifi` | `netsh wlan show interfaces` | Option key and click on the Wi-Fi symbol |

Three traps in this table. On Windows, the number of pings is **`-n`**; on Linux and macOS it is `-c`, and `-n` means "no names" there. Without a number, Linux **and macOS** go on for ever, until you press **Ctrl+C** (this also stops `ping -t`). And `route -p`: without the `-p` (*persistent*), the Windows route is gone after a restart. The command needs a window as administrator. `route delete 10.20.0.0` removes it.

(`lsof -i` lists the programs that have network connections open, `-i` = internet.)

**More about Windows,** because A+ and Network+ ask for it:

- **`ipconfig`**: address, mask, gateway. **`/all`** adds the MAC address ("Physical Address"), the DHCP server, the lease times and the DNS servers.
- **`tracert -d`**: without looking up names, faster. **`pathping`**: first the way, then some minutes of measuring loss at each hop (like `mtr`).
- **`netstat`**: `-a` all, `-n` numbers instead of names, `-o` process number, `-b` program name (as administrator), `-e` statistics of the interface, `-r` routes.
- **From the port to the program** on Windows, in two steps: `netstat -ano | findstr :80` finds the line, and the last number in it is the process number (PID), for example 8816. Then `tasklist /FI "PID eq 8816"` names the program. With the mouse: Task Manager, *Details*, column *PID*.
- **`nslookup NAME SERVER`**: ask a certain DNS server. `nslookup -type=mx example.com`: another record type.
- **`netsh interface ip show config`**: settings. `netsh winsock reset` and `netsh int ip reset`: repair the network software of Windows, then restart.
- **`net use`**: network drives. `net use Z: \\server\share /persistent:yes` connects one, also after a restart. `net use Z: /delete` removes it. Names with `$` at the end are **administrative shares** (`\\fs1\C$`, `ADMIN$`): Windows makes them by itself, they are hidden, and only administrators get in. More in [files and shares](/networking/25-mail-and-files/).
- **Proxy:** ping and `nslookup` work, but **no page opens**? Look at *Settings*, *Network & internet*, *Proxy*, and at `netsh winhttp show proxy`. Firefox can have its own setting, so it may work where Edge fails. ([More](/networking/26-http/))
- **Two connections, the wrong one is used** (cable and Wi-Fi): Windows takes the one with the smaller metric. It calculates this itself from the speed, so a fast cable normally wins against Wi-Fi. `Get-NetIPInterface` shows it, `Set-NetIPInterface -InterfaceAlias "Wi-Fi" -InterfaceMetric 50` changes it (PowerShell as administrator).
- **`gpresult /r`**: which group policies apply (perhaps one that sets a proxy).
- **Network reset** in the settings: throws all network settings away. Last resort.
- **Network profile:** Windows sorts each network as **public**, **private** or **domain**. This chooses the rules of the [firewall](/networking/30-firewalls-and-acls/), and whether others can see your computer. **Wrongly public:** the internet works, but shares and printers do not, and nobody can ping this computer. Change it: *Settings*, *Network & internet*, click on the connection, *Private network*. In PowerShell: `Get-NetConnectionProfile`.
- **Metered connection** (same place): Windows holds back big downloads, such as updates and cloud copies. Right for a phone hotspot. Set by mistake at home, updates never come.

**More for Windows:**

- **"No internet", but web pages open?** Windows decides this with its own small test (**NCSI**): it asks for the name `www.msftconnecttest.com` and fetches a small file there by HTTP. If a firewall or proxy blocks this one page, the symbol is wrong. Allow the name in DNS and HTTP.
- **A short name works in the office, but not at home?** Windows adds an ending to short names: `printer` becomes `printer.example.com`. The ending comes from the domain membership or by DHCP (option 15). `ipconfig /all` shows it in the lines `Primary Dns Suffix` and `DNS Suffix Search List`.
- **Before a network reset, write things down.** It removes all network adapters, installs them again and restarts the PC. Wi-Fi passwords, fixed addresses, proxy and VPN settings are gone afterwards.

**On Linux, prefer one of two connections** for ever: `sudo nmcli connection modify NAME ipv4.route-metric 50`, then `sudo nmcli connection up NAME`. The smaller number wins. In a Netplan file, it is `dhcp4-overrides:` with `route-metric: 50` below it.

### The commands on Cisco

| Command | Question that it answers |
| --- | --- |
| `show ip interface brief` | Which interface has which address, and is it up/up? |
| `show interfaces G0/1` | Errors, speed, duplex, load |
| `show interfaces status` | On the switch: connected, VLAN, speed, `err-disabled` |
| `show interfaces trunk`, `show vlan brief` | Are the VLANs right? |
| `show mac address-table` | Behind which port is this MAC? |
| `show ip arp` | Which MAC belongs to this address? |
| `show ip route` | Where does the packet go? |
| `show ip ospf neighbor` | Are the neighbours FULL? |
| `show cdp neighbors detail`, `show lldp neighbors detail` | Who is at the other end of the cable? |
| `show spanning-tree vlan 10` | Which port blocks? |
| `show access-lists` | Which line counts hits? |
| `show ip nat translations` | Does NAT work? |
| `show power inline` | PoE: who gets how many watts? |
| `show running-config` | The configuration |
| `show logging` | What happened when? |

**Reading "up/up":** the first word is layer 1, the second is layer 2 ("line protocol").

| Status | Meaning |
| --- | --- |
| up / up | Fine |
| **down / down** | No signal: cable, other side off, speed wrong |
| **up / down** | Signal, but layer 2 does not agree: encapsulation, or the keepalive is missing (a small test frame that the interface sends every 10 seconds; if none comes back, layer 2 counts as down) |
| **administratively down** / down | Somebody typed `shutdown`. Cure: `no shutdown` |
| down / down **(err-disabled)** | The switch switched it off for protection: port security, BPDU guard. Remove the cause, then `shutdown` and `no shutdown` |

**Extended ping:** a normal ping from a router uses the address of the outgoing interface as sender. To test the way back for the LAN, you need the LAN address as source: `ping 10.2.0.10 source 10.1.0.1`. If you type only `ping` and Enter, the router asks for everything one by one: protocol, target, repeat count, size, timeout, source, "don't fragment". `traceroute` works in the same way.

```text
R1# ping
Protocol [ip]:
Target IP address: 10.2.0.10
Repeat count [5]: 100
Datagram size [100]: 1500
Timeout in seconds [2]:
Extended commands [n]: y
Source address or interface: 10.1.0.1
Type of service [0]:
Set DF bit in IP header? [no]: yes
Validate reply data? [no]:
Data pattern [0xABCD]:
Loose, Strict, Record, Timestamp, Verbose[none]:
Sweep range of sizes [n]:
Type escape sequence to abort.
Sending 100, 1500-byte ICMP Echos to 10.2.0.10, timeout is 2 seconds:
Packet sent with a source address of 10.1.0.1
Packet sent with the DF bit set
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
Success rate is 100 percent (100/100), round-trip min/avg/max = 1/2/4 ms
```

(Typical form, example values, not run by us.) In square brackets stands what counts if you press only Enter. **Three answers matter:** the number (100 finds small losses), the source (tests the way back), and size 1500 with **DF = yes** (tests the MTU: with a tunnel on the way, you get `M` or `.`). The rest you skip with Enter: *validate* and *data pattern* check the content, *Loose, Strict, Record ...* are old IP options, *Sweep range* tries many sizes one after the other. In one line, the same: `ping 10.2.0.10 source 10.1.0.1 repeat 100 size 1500 df-bit`.

`traceroute` and Enter asks in the same way: target, source, numeric display (no names, faster), timeout, probe count, first and last TTL, port.

The signs: `!` = answer, `.` = timeout, `U` = unreachable. One `.` at the start is normal: ARP was not ready yet.

Stop a running command: **Ctrl+Shift+6**.

:::caution
`debug` commands on a busy router can bring it to its knees. Only for a short time, as narrow as possible, and end with `undebug all`. Over SSH, you need `terminal monitor` to see the messages. Why so harmful? By default, each line also goes to the **console**, and that is a slow cable with 9600 bit/s. The processor waits for every letter. So first `no logging console` and `logging buffered 100000`, and look afterwards with `show logging`. Or limit it by an access list: `debug ip packet 101`.
:::

### Cables and ports: which tool, which symptom?

**Tools:**

| Tool | Does what |
| --- | --- |
| **Cable tester** | Are all eight wires connected, in the right order? (Open, short, crossed) |
| **Certifier** | Does the cable really reach Cat 6A? Measures crosstalk and attenuation, prints a report |
| **Toner probe** (tone generator) | Finds one cable among a hundred: a tone at one end, a listening pen at the other |
| **TDR** (time domain reflectometer) | Sends a pulse into **copper** and measures the echo: "break after 37 metres" |
| **OTDR** | The same for **fibre** |
| **Light meter** (optical power meter) | How much light arrives? |
| **Visual fault locator** (VFL) | Red laser light: shines out where the fibre is broken. Never look into it |
| **Loopback plug** | Leads the signal of a port back to itself: is the port all right? |
| **Tap** | Sits in the cable and copies everything for capturing |
| **Crimper, punch-down tool, cable stripper** | Making plugs and wall sockets |
| **Multimeter** | Voltage, continuity |
| **Wi-Fi analyser, spectrum analyser** | Channels and networks; all radio sources, also microwave ovens |
| **Speed tester, iperf3** | What throughput comes through really? |

**Symptoms:**

| What you see | Probable cause | Cure |
| --- | --- | --- |
| No link light | Cable, port off, wrong pair of fibres (**TX/RX swapped**), wrong transceiver | Swap the cable; swap the two fibres |
| Link, but only 100 Mbit/s | One pair is broken (gigabit needs four), Cat 5 | New plug or cable |
| **CRC errors** rise | Damaged cable, dirty fibre, interference, bent too much | Change, clean |
| **Runts** (under 64 bytes), **late collisions** | Duplex mismatch, cable too long | Both sides auto |
| **Giants** (over 1518 bytes) | Jumbo frames on one side only | Same MTU |
| **Input or output drops** | The line is full, buffer too small | More capacity, QoS |
| Port goes on and off (**flapping**) | Loose contact, power-saving, bad transceiver | Change, look at the log |
| Camera does not start | **PoE budget** exceeded, or the wrong standard (needs 802.3at, gets 802.3af) | `show power inline`, bigger switch |
| Fibre works badly | Single-mode cable with multimode transceiver, wavelengths differ (850 / 1310), too much attenuation | Both sides equal |
| Good for 90 metres, bad for 130 | Copper: 100 metres maximum | Switch in between, or fibre |
| Problems beside the lift or lamps | Electromagnetic interference (EMI) | Shielded cable, other way, fibre |
| Cable in the ceiling melts or smokes in a fire test | Not **plenum** rated | Plenum cable in air spaces |

**Large packets are lost more often than small ones, but none always?** That is a bad cable, fibre or optic. A long frame has more bits that can break. An MTU fault looks different: everything up to a certain size passes, and everything above it **never**.

**The laptop loses its network after each pause?** On Windows, open the *Device Manager*, your network card, tab *Power Management*, and clear "Allow the computer to turn off this device to save power". In the tab *Driver*, you can update the driver, or go back to the old one if the trouble began after an update.

**How is it on Linux?** `ip -s link show eth0` shows errors and drops, `sudo ethtool eth0` speed and duplex, `sudo ethtool -S eth0` all counters of the card, `sudo ethtool -m eth0` the light level of a transceiver. Counters count since the start. So look **twice**: does it rise **now**?

### Wi-Fi: which symptom, which cause?

| Symptom | Probable cause | Cure |
| --- | --- | --- |
| Slow in one room | Weak signal (worse than -70 dBm), walls | Another access point |
| **No** networks in the list at all | Airplane mode, the wireless key or switch, a disabled adapter, a missing driver | Check them in **this** order. Airplane mode (aeroplane symbol) switches all radios off, and it is the most frequent cause |
| Slow for everybody in the evening | Channel overcrowded, neighbours | 5 or 6 GHz; on 2.4 GHz only 1, 6, 11 |
| Connection breaks when walking | Roaming: too little or too much overlap, different SSID or password | 15 to 20% overlap, same settings |
| Stays with a far access point ("sticky client") | Transmit power too high | Lower the power |
| "Cannot connect", password correct | WPA3 only, old device; MAC filter; certificate for 802.1X expired | Transition mode; check the list |
| Connected, no address | DHCP pool empty, VLAN wrong at the access point | Shorter lease, trunk |
| Login page does not come | **Captive portal** blocked by HTTPS or own DNS | Open an `http://` page, private DNS off |
| Thrown out all the time | Deauthentication attack, interference | WPA3 or protected management frames |
| Works only close to the access point | Wrong antenna, polarisation (the direction in which the wave swings: both antennas must stand the same way), low power | Omnidirectional in rooms, directional for long ways |

### Services: which symptom, which cause?

| Symptom | Probable cause |
| --- | --- |
| Address `169.254.x.x` (**APIPA**) | DHCP not reachable, or **address pool exhausted** |
| Wrong network, "sometimes" | A foreign (**rogue**) DHCP server |
| "Address already in use", connection comes and goes | **Duplicate IP address** |
| Only the own subnet works | Wrong **gateway** |
| Some targets in the neighbouring net work, others do not | Wrong **subnet mask** |
| Addresses work, names do not | DNS |
| Names work on the phone, not in the VPN | Split DNS |
| VLAN 10 works, VLAN 20 does not | Not allowed on the trunk, access port in the wrong VLAN, no SVI |
| All is slow, all lamps flicker at the same time | **Loop**, broadcast storm, spanning tree off |
| Works in one direction | Asymmetric way, stateful firewall, ACL |
| Small things work, big ones hang | **MTU**, black hole |
| It breaks exactly after some minutes of silence | Timeout of the firewall or NAT table |
| Everybody at 8 o'clock slow | **Congestion**, bottleneck |
| Telephone chops | **Jitter**, loss, no QoS |
| Certificate errors everywhere on one computer | Clock wrong |

**Slow is a fault, too.** Four numbers:

| Value | Question | Limit for telephony |
| --- | --- | --- |
| **Bandwidth and throughput** | How much **could**, how much **does** pass? | 100 kbit/s per call |
| **Latency** | How long does a packet need? | below 150 ms one way |
| **Jitter** | How much does the latency vary? | below 30 ms |
| **Loss** | How many are missing? | below 1% |

Without a **baseline** (how is it on a normal day?), you cannot say whether 40 ms is much. ([Monitoring](/networking/24-monitoring/))

### Read mtr correctly

```guess
? In the list of all routers on the way, number 4 shows 60% loss. All after it show 0%. Is router 4 broken?
- Yes, clearly
+ No. The packets **pass** it without loss. It only does not like to answer itself
! If it really lost 60%, all stations behind it would have to show it, too. This is one of the most frequent wrong conclusions in the whole subject.
```

```console
$ mtr -n -r -c 3 192.0.2.80
                      Loss%   Snt   Last   Avg  Best  Wrst StDev
  192.168.10.1         0.0%     3    2.0   3.3   2.0   4.9   1.5
  192.0.2.80           0.0%     3    2.4   2.9   2.4   3.8   0.8
```

(Shortened: we left out the numbers of the hops and one line.) `-n`: no names. `-r`: report. `-c 3`: three rounds. **Loss%**: missing answers. **Snt**: sent. **Last, Avg, Best, Wrst**: last, average, best and worst time in ms. **StDev**: how much it varies.

**The rule:** loss at a hop in the middle that does **not** continue to the end is no fault. This router only answers seldom, because it has better things to do. Loss that **starts** at a hop and stays until the last line is real.

### Capture at two places

If all else fails: capture before **and** behind the suspected device at the same time.

- Goes in, does not come out: the device drops it (firewall, route, NAT).
- Goes in, comes out changed: NAT, or MTU.
- Goes out, no answer: the fault is further on, or on the way back.

This ends discussions like "it is the firewall", "no, it is the server". ([Capture](/networking/07-packet-capture/))

## Worked example

"The shop does not open." The lab, fault number 3.

**1. Identify.** Who? The colleague has it too. So not the computer. Since when? Five minutes ago.

**2. Theory, in the middle:** does the way work? Without names first, because then DNS is out of the game.

```console
$ on pc curl -sS -m 5 https://www.shop.example/
curl: (28) Resolving timed out after 5001 milliseconds
$ on pc ping -c1 -W1 192.168.10.1
...
1 packets transmitted, 1 received, 0% packet loss
$ on pc ping -c1 -W1 198.51.100.53
From 192.168.10.1 icmp_seq=1 Destination Net Unreachable
...
1 packets transmitted, 0 received, +1 errors, 100% packet loss
```

`-m 5`: at most 5 seconds. `-W1`: wait one second.

**Trap:** curl says "Resolving timed out". It **looks** like DNS. But the DNS server is not reachable at all. The symptom is above, the cause is below.

**3. Test.** Who says "Net Unreachable"? **192.168.10.1**, the router. So it has no route:

```bash
on r1 ip route
```

There is no line with `default`. Theory confirmed.

**4. Plan.** Add the default route to 203.0.113.1. Effect: only good, no connection is lost.

**5. Implement:** `on r1 ip route add default via 203.0.113.1`

**6. Verify:** `curl` at the pc **and** at the colleague. Prevent: why was it gone? Write it into the saved configuration, and monitor the route.

**7. Document.** Two lines in the ticket: symptom, cause, cure.

## Demo lab

**The final exam of this module.** One network with everything: VLAN, router with NAT, provider, DNS, firewall with DNAT, web server with TLS.

```mermaid
flowchart LR
  pc["pc<br/>192.168.10.20"] --- sw1["sw1<br/>VLAN 10"]
  col["colleague<br/>192.168.10.21"] --- sw1
  sw1 --- r1["r1<br/>192.168.10.1<br/>203.0.113.2, NAT"]
  r1 --- isp["isp<br/>203.0.113.1"]
  isp --- dns["dns<br/>198.51.100.53"]
  isp --- fw["fw<br/>192.0.2.1<br/>192.0.2.80 to web"]
  fw --- web["web<br/>10.80.0.80"]
```

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

1. `sudo ./43-troubleshooting/setup.sh`
2. **Make a baseline first.** With a healthy network, write down what is normal: `on pc ip -br addr`, `on pc ip route`, `on pc ip neigh`, `on pc cat /etc/resolv.conf`, `on pc curl -v https://www.shop.example/`, `on r1 ip route`, `on r1 nft list ruleset`, `on fw nft list ruleset`, `on isp nft list ruleset`, `sudo bridge -n sw1 vlan show`.
3. `sudo ./43-troubleshooting/break.sh random`. It builds in one of twelve faults and does not tell you which.
4. The complaint is always the same: **"The shop at https://www.shop.example does not work properly."** Find the cause. Write down the seven steps.
5. Repair it. Test it from the pc **and** from the colleague.
6. Compare: `cat /run/netlab/answer` shows the number. The solutions are [below](#break-fix-scenario).
7. A healthy network again: `sudo ./43-troubleshooting/teardown.sh`, **then** `sudo ./43-troubleshooting/setup.sh`. Next one. When `random` repeats itself, choose the missing numbers with `break.sh NUMBER`.
8. `sudo ./43-troubleshooting/teardown.sh`

**Goal:** each fault in under 10 minutes, then in under 5.

## Exercises

**Recall**

1. Write down the seven steps in order.
2. What do down/down, up/down and administratively down mean?
3. Which tool finds a break in copper after so many metres, which one in fibre?

**Apply**

4. A Windows user has the address 169.254.12.7. Which two commands, and what do you check at the DHCP server?
5. `mtr` shows 60% loss at hop 4 and 0% from hop 5 to the end. What do you do?
6. How do you test from a router whether the network 10.1.0.0/24 behind it reaches a server?

**Troubleshoot**

7. A computer reaches 10.1.1.20 but not 10.1.1.200. Its address is 10.1.1.10/25. Why?
8. A user can open web pages by address, not by name. `nslookup example.com 1.1.1.1` works. What is wrong?
9. After the office move, a PC has a link, but no address. The PC beside it works. What do you check first?

**Design**

10. Write a list of five questions for the telephone help desk.
11. What belongs into a baseline of an office network?
12. A fault appears once a day for one minute. How do you prepare?

<details>
<summary>Solutions</summary>

1. Identify the problem; establish a theory; test the theory; plan of action; implement or escalate; verify and prevent; document.
2. No signal; signal but layer 2 does not agree; switched off with `shutdown`.
3. TDR; OTDR.
4. `ipconfig /release` and `ipconfig /renew`. At the server: does it run, is the pool exhausted, does the relay work?
5. Nothing. The router at hop 4 only answers seldom. The end is without loss.
6. Extended ping: `ping SERVER source 10.1.0.1`.
7. /25: the own network ends at 10.1.1.127. It sends packets for .200 to the gateway. If the others have /24, its mask is wrong.
8. The DNS server that is set at the computer (or the way to it). The network itself is fine.
9. The VLAN of the switch port: `show interfaces status` or `show vlan brief`.
10. For example: What exactly does the message say? Only you or others too? Since when? What was changed? Does another page work?
11. Usual load per hour, latency to important targets, error counters, configuration, network plan, number of DHCP leases.
12. Monitoring in short intervals, a capture in a ring (`tcpdump -W -C`), logs of all devices with exact time (NTP); then compare: what happens at the same minute?

</details>

## Break-fix scenario

Time limit: 10 minutes for each fault. The [demo lab](#demo-lab) is the scenario. Look here only afterwards.

<details>
<summary>Hints without solution</summary>

- First compare pc and colleague. That splits the twelve faults into two groups.
- Do you get an address for the name? Is it the right one?
- Can you reach the gateway, the provider, the public address?
- Is it a timeout, "refused", or an error message from TLS?
- Does it always fail, or only sometimes?

</details>

<details>
<summary>All twelve solutions</summary>

| Nr. | Symptom | Cause | Found with | Repair |
| --- | --- | --- | --- | --- |
| 1 | Only the pc. The name does not resolve. `ping 192.168.10.1` works, everything outside: "Destination Host Unreachable" from the own address | Gateway of the pc is 192.168.10.254, nobody has this address | `on pc ip route`, `on pc ip neigh` (FAILED) | `on pc ip route replace default via 192.168.10.1` |
| 2 | Only the pc. Name does not resolve, all pings to addresses work | DNS server of the pc is 198.51.100.35 instead of .53 | `on pc cat /etc/resolv.conf` | `echo "nameserver 198.51.100.53" \| sudo tee /etc/netns/pc/resolv.conf` |
| 3 | Both. "Destination Net Unreachable" **from 192.168.10.1** | r1 has no default route | `on r1 ip route` | `on r1 ip route add default via 203.0.113.1` |
| 4 | Both. Everything outside: silence, 100% loss | NAT missing on r1: packets go out with the private sender, answers do not find back | `on isp tcpdump -ni any`: sender is 192.168.10.20 | `on r1 nft add rule ip nat postrouting oifname wan masquerade` |
| 5 | Both. `ping` works, `nc` to port 443 too, `http://` answers with 301, but `https://` hangs | MTU 1280 on the way, and the ICMP messages about it are dropped: black hole | `on pc ping -M do -s 1472 192.0.2.80` gets no answer, with `-s 1252` it does | `on fw ip link set outside mtu 1500`, `on isp ip link set to-fw mtu 1500`. The rules against ICMP stand in own tables (`nft list ruleset` shows them): `on fw nft delete table ip g`, `on isp nft delete table ip f` |
| 6 | Both. Ping works, port 80 works, port 443: timeout | Firewall lets only port 80 pass | `nc -vz` for both ports, `on fw nft list ruleset` | `on fw nft add rule inet filter forward tcp dport 443 accept` |
| 7 | Both. Ping works, curl: "Could not connect to server" at once. `nc -vz` says it more exactly: **Connection refused** | nginx does not run | `on web ss -ltn`: nothing listens | Start the program again: ``sudo systemd-run --unit=netlab-nginx ip netns exec web nginx -c /run/netlab/nginx.conf -g 'daemon off;'`` |
| 8 | Both. curl: "Could not connect to server", but only after 3 seconds. `ping 192.0.2.80` works | Wrong A record: 192.0.2.90 instead of .80 | `on pc dig +short www.shop.example`, compare with the baseline | Correct the record in `/run/netlab/zone`, then `sudo systemctl kill -s HUP netlab-dns`. Mind caches |
| 9 | Only the pc, sometimes good, sometimes bad | The colleague has 192.168.10.1 too: duplicate address, ARP gives the wrong MAC | `on pc arping -c 3 -I eth0 192.168.10.1`: answers from **two** MAC addresses | `on colleague ip addr del 192.168.10.1/24 dev eth0`, then `on pc ip neigh flush dev eth0` |
| 10 | Both. Works, but slow, with breaks | 20% loss at r1 towards the provider | `on pc ping -c 50 -i 0.2 192.0.2.80`, `mtr`; `on r1 tc qdisc show dev wan` | `on r1 tc qdisc del dev wan root` |
| 11 | Only the pc. Not even the gateway answers | Its switch port is in VLAN 20 | `on pc ip neigh` (FAILED), `sudo bridge -n sw1 vlan show` | `sudo bridge -n sw1 vlan del vid 20 dev port1`, then `sudo bridge -n sw1 vlan add vid 10 dev port1 pvid untagged` |
| 12 | Both. TCP is fine, curl says that the certificate has expired | Old certificate | `curl -v`, `openssl s_client` and `openssl x509 -noout -dates` | New certificate, load nginx again (here: `teardown.sh`, then `setup.sh`). Prevention: an alarm 21 days before |

**Look at the groups:** 1, 2, 9 and 11 hit only one computer. 3, 4, 8 and others hit everybody. This one question to the colleague saves half of the work.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You have tested your theory and it is confirmed. What is the next step in the method of CompTIA?
- Implement the solution
+ Establish a plan of action
- Document
! First the plan with its possible effects, then the change.

? What do you do right after implementing the solution?
+ Verify full system functionality
- Document the findings
- Question the user about changes
! Documentation is the last step.

? The ping message "Destination Host Unreachable" comes from your own address. What failed?
- DNS
+ ARP: nobody answered in the own network
- The firewall of the target
! The neighbour, often the gateway, is not there.

? "Connection refused" means:
- The firewall drops the packets
+ The computer is reached, but no program listens on the port
- The name is wrong
! A dropped packet gives a timeout.

? Which Windows command shows MAC address, DHCP server and DNS servers? Type it.
~ ipconfig /all
! ipconfig alone shows only address, mask and gateway.

? A Cisco port is "administratively down". What helps? Type the command.
~ no shutdown
~ no shut
! Somebody has switched it off with shutdown.

? You look for one cable among a hundred in the cabinet. Which tool?
+ Toner probe
- OTDR
- Loopback plug
! A tone at one end, a listening pen at the other.

? Ping works and small pages too, big ones hang. First suspicion?
- DNS
+ MTU
- Wrong gateway
! Test with ping, "don't fragment", and size 1472.

? mtr shows loss at one hop in the middle, but not at the target. What is it?
+ Usually no fault
- A broken line
- A routing loop
! This router limits its answers.

? CRC errors on a port rise. What do you check first?
- The routing table
+ The cable and its plugs
- The DNS server
! Frames arrive damaged: layer 1.
```

## Common mistakes

- **Changing before looking.** Then the traces are gone, too.
- **Several changes at once.**
- **Stopping at the first symptom.** "Resolving timed out" was not a DNS fault.
- **Trusting only ping.** It can be forbidden, and it can work although the port is closed.
- **Not asking the neighbour.** The comparison is free.
- **Looking at counters once.** Only the change counts.
- **"It works again", ticket closed.** Without a cause it comes back.
- **Not escalating.** After 30 minutes without a new idea, a second pair of eyes helps.

## In production

- **During an outage: first restore, then research.** Going back to the last state is allowed, if you save logs and captures before.
- **Roles:** one person leads, one repairs, one informs the others. Whoever repairs should not have to answer the telephone.
- **A diary with times** during the outage. It is worth gold for the report afterwards.
- **Review without blame:** not "who?", but "which safeguard was missing?"
- **Runbooks:** for each frequent alarm a page with the first five commands.
- **Containers and cloud** have the same layers. Only the places have other names: security group instead of firewall, VPC route table instead of `ip route`, Service instead of virtual address.

## Oral questions

1. *A user says: "The internet does not work." What do you do?* Strong answer: questions (who, what, since when), then from the middle; the two-minute check, reason for every step. ([The two-minute check](#the-two-minute-check))
2. *Name the seven steps with an example.* Strong answer: in order, with "what has changed?", plan before change, verify and prevent. ([The seven steps](#the-seven-steps))
3. *What is the difference between timeout and refused, and what follows from it?* Strong answer: silence against RST, firewall or way against service. ([Read the messages exactly](#read-the-messages-exactly))
4. *Which faults on layer 1 do you see in the counters?* Strong answer: CRC, runts, giants, late collisions, drops, with causes; rising or old? ([Cables and ports](#cables-and-ports-which-tool-which-symptom))
5. *Two teams blame each other: network or server?* Strong answer: capture at two places at the same time, facts instead of opinions. ([Capture at two places](#capture-at-two-places))

## Cheat sheet

| Layer | Question | Linux | Windows | Cisco |
| --- | --- | --- | --- | --- |
| 1 | Link, errors? | `ip -s link`, `ethtool` | Adapter status | `show interfaces` |
| 2 | VLAN, MAC, ARP? | `ip neigh`, `bridge vlan` | `arp -a` | `show vlan brief`, `show mac address-table` |
| 3 | Address, route? | `ip addr`, `ip route get` | `ipconfig /all`, `route print` | `show ip int brief`, `show ip route` |
| 3 | Way? | `mtr`, `traceroute` | `tracert`, `pathping` | `traceroute` |
| 4 | Port? | `nc -vz`, `ss -tulpn` | `Test-NetConnection`, `netstat -ano` | `telnet HOST PORT` |
| 7 | Name? | `dig` | `nslookup` | `show hosts` |
| 7 | Web, TLS? | `curl -v`, `openssl s_client` | `curl -v` | |

## Primary sources

- [CompTIA Network+ objectives](https://www.comptia.org/en-us/certifications/network/), [Cisco CCNA exam topics](https://learningnetwork.cisco.com/s/ccna-exam-topics)
- [Microsoft: Windows commands](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/windows-commands)
- [Cisco: troubleshoot switch port and interface problems](https://www.cisco.com/c/en/us/support/docs/switches/catalyst-6500-series-switches/12027-53.html)
- `man mtr`, `man ping`, `man ethtool`, `man nc`

```next
You halve the world instead of guessing, and you know the seven steps.
One last page. Do you remember the very first one? You tapped on a video, and it played. At that time, it was magic. Now go through this one second again, packet by packet. You will be surprised how much of it you **know**.
/networking/44-one-request/ | One request, packet by packet
```
