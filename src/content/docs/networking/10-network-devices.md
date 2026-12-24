---
title: Switches and routers from the inside
description: The command line of network devices, its modes, saving, safe remote access, users and passwords, updates, CDP and LLDP.
sidebar:
  label: Switches and routers
  order: 10
---

*Tested on Ubuntu 26.04.1 LTS with FRRouting 10.5.1 and lldpd. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
You bought a real switch for the first floor. You plug in the power. Forty lamps blink. There is no screen, no keyboard, no "Next, Next, Finish".
A sticker says: "Default password: admin". You feel a little nervous. How do you talk to this thing?
```

```guess
? You changed the settings of a switch, and everything works. In the night, the power fails for a moment. In the morning, all your settings are gone. Why?
- The switch is broken
+ You never saved them. They lived only in the working memory
- Somebody deleted them
! This happens to everybody exactly once. Network devices have **two** copies of their settings, and only one of them survives a restart.
```

## The basics first

### Two kinds of switches

```cards
box | Unmanaged switch | Cheap. Plug in, finished. You cannot set anything. Good for four computers under a desk.
gear | Managed switch | You can log in, divide it into networks, look at counters, and close sockets. Companies use these.
```

### Three doors into the device

```scene
title How you reach a device that has no screen
p laptop 0,0.7 "Your laptop"
c cable 45,0 "Console cable" "works always"
s key 45,1.3 "SSH" "over the network"
d switch 95,0.7 "Switch"
p -- c
c -- d
p -- s
s -- d
```

- **Console:** a special cable from your laptop directly into the device. It works even when the network is dead or the device is brand-new. This is the emergency key.
- **SSH:** you log in over the network. This is the normal way, from any desk.
- **Web page:** many devices have one, too. Nice for a quick look.

**An industrial switch** hangs in a hall or a street cabinet. It has no fans, a closed case against dust, a rail to clip it on, often a 24 V supply, and stands about -40 to +70 °C. An office switch has fans, needs mains power, and is made for about 0 to 45 °C.

After the login, you see a line that waits for text, as in the Linux terminal. This is called a **command line**, or CLI.

### Look, then touch

On most devices, there are different **levels**. You begin where you can only look. You must go up on purpose before you can change something:

```boxes
title Three levels, like three doors behind each other
row The sign at the beginning of the line tells you where you are
seg switch> | look a little | green
seg switch# | look at everything, save, restart | orange
seg switch(config)# | change things | red
```

This is a protection against yourself. At `switch>`, you can hardly break anything. At `switch#`, be careful already: `reload` restarts the device, and `write erase` deletes the saved settings.

### Two copies of the settings

```scene
title The most important habit with network devices
y person 0,0.5 "You"
r chip 50,0.5 "Running" "working now" orange
s db 100,0.5 "Startup" "after a restart" green
y -- r
r -- s
step You type a change. It works **at once**. But it exists only in the working memory. | y>r "change" orange | hi r
step The power fails. The working memory is empty. The device starts and reads the **saved** copy, the old one. | s>r "old settings" red | hi s
step So after every change that works: **save**. Now both copies are the same. | r>s "save" green | hi r,s
```

And there is a trick in it: if a change goes wrong and you have **not** saved it, a restart brings the old settings back.

```guess
? You work on a switch in another city over SSH. You type a command, and your connection breaks. You had not saved. What is the simplest rescue?
+ Somebody there switches the device off and on again
- You must drive there with a new switch
! The restart loads the old, saved settings. That is why experienced people save only **after** they have tested.
```

### Your first five questions to any device

Each maker has different commands, but the questions are always the same. You will learn the commands below.

1. Who are you, and which version runs on you?
2. Which sockets are connected, and which are not?
3. Which addresses do you have?
4. Which devices have you learned, and at which sockets?
5. Who are your neighbours?

:::tip[First visit?]
You know the basics of this subject now. You may go on to [VLANs](/networking/11-vlans/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A technician changes a route on a router at 17:00. Everything works. Three weeks later the power fails for a second, the router starts again, and the branch office is offline. The change was made, but never **saved**.

Servers have files and packages. Routers and switches have a **command line** with its own rules. This page teaches these rules. They are nearly the same for Cisco, Arista, Dell, HPE and the free program **FRRouting** (FRR), which we use in the labs. So you can practise the language of big routers in a small Linux machine.

## Objectives

After this page you can:

- say what is inside a router: data plane, control plane, management plane
- move between the modes of the command line and use its help
- set a name, an address, a description and a route, and check them
- explain running and startup configuration, and never lose a change
- protect access with SSH, users, AAA and separate management
- find the neighbours of a device with LLDP and CDP
- plan an update of the system, with a way back

## Prerequisites

- [Ethernet and ARP](/networking/06-ethernet-and-arp/)
- [Subnetting](/networking/04-subnetting/)
- [SSH](/linux/12-ssh/) from the Linux notes helps

## Mental model

A network device is like an **airport**.

- The **data plane** is the runway: thousands of passengers (packets) pass every second. Nobody discusses with them. Special chips (**ASIC**) do this work.
- The **control plane** is the tower: it plans the ways, talks to other airports (routing protocols), and tells the runway what to do. This is software on a normal processor.
- The **management plane** is the office: you, with your SSH connection, change the rules.

```mermaid
flowchart TB
  you["You: SSH, console, API"] --> mp["Management plane<br/>configuration, monitoring"]
  mp --> cp["Control plane<br/>routing protocols, spanning tree, ARP"]
  cp -->|"finished tables"| dp["Data plane<br/>forwards packets in hardware"]
  in["Packets in"] --> dp --> out["Packets out"]
```

This explains two strange observations: a router can answer your `ping` slowly and still forward traffic at full speed (answering is control plane work). And when the control plane crashes, traffic may continue to flow for a while with the last tables.

**Protect the processor (CoPP).** Everything that is addressed to the router itself goes to the control plane: ping, SSH, routing protocols. A flood of it can kill the router, and an access list only says yes or no. **Control plane policing** limits *how many packets per second* may reach the processor, by class: routing protocols protected, SSH and SNMP (the protocol for monitoring devices, [Time, logs and monitoring](/networking/24-monitoring/)) moderate, ping and the rest very little.

**How much can a router or firewall really do?** Its limit is not bits but **packets per second** (pps), because every packet costs the same work: read the header, look up the way, remember the connection. Compare one line of 1 Gbit/s:

| Packets | Per second |
| --- | --- |
| As small as possible (84 bytes on the cable) | 1,488,000 |
| Large (1500 bytes, 1538 on the cable) | 81,000 |

The data sheet is measured with large packets. Voice, DNS and attacks use small ones. So a "10 Gbit/s" firewall can be full at a small part of this, above all when it also inspects the content.

**When the control plane restarts:** normally the neighbours notice the silence and remove all routes through this router. With **graceful restart**, they are told: "I will be back soon." They keep the routes for a while, and the data plane goes on forwarding.

**A trap with BFD:** if BFD runs in the same processor that restarts, it reports "the way is dead" at once, and the neighbour removes the routes after all. Then let BFD run in hardware, or give it longer times.

## In depth

### Getting in

| Way | How | When |
| --- | --- | --- |
| **Console port** | A special cable (RJ45 or USB) from your laptop. Settings: 9600 baud, 8 data bits, no parity, 1 stop bit ("9600 8N1") | New device, or the network is broken |
| **SSH** | `ssh admin@10.0.0.1`, port 22, encrypted | Daily work |
| **Telnet** | Port 23, **not encrypted**: passwords are readable on the line | Never |
| **Web page** | HTTPS | Small devices, wireless controllers |
| **API** | NETCONF, RESTCONF: programs instead of people | [Automation](/networking/40-automation/) |
| **Controller, cloud** | One page for all devices. The devices fetch their configuration | Many devices |

**The web page of a Cisco device:** switch the unencrypted one off with `no ip http server`. If you need a web page at all: `ip http secure-server` (HTTPS), and `ip http authentication local` (users from the local list).

**"9600 8N1" in plain words:** 9600 signals per second (**baud**), 8 bits per character, no check bit (**parity**), and a pause of one bit after each character (**stop bit**). Both sides must agree, otherwise you see strange characters. A program for it: PuTTY on Windows (choose "Serial" and the COM port), `screen /dev/ttyUSB0 9600` on Linux, and on macOS the same with another device name.

**Which COM number do you type into the terminal program?** On Windows, open the **Device Manager**, *Ports (COM & LPT)*. There stands for example `USB Serial Port (COM4)`. If nothing is there, the driver of the cable is missing.

**In-band** means that you manage the device over the same network that it serves. If you break the network, you lock yourself out. **Out-of-band** means a separate way: a management port in an own network, or a **console server** with an own mobile line. Data centres always have out-of-band management. A **jump box** (bastion host) is a server that you must log in to first. Only it may reach the management addresses. A hardware controller for Wi-Fi has a **service port** for this purpose.

### Modes

The command line has levels. You can see in the prompt where you are:

| Prompt | Mode | What you can do | How to get there |
| --- | --- | --- | --- |
| `r1>` | User mode | Look at a few things | Log in |
| `r1#` | Privileged mode | See everything, save, restart | `enable` |
| `r1(config)#` | Global configuration | Change things for the whole device | `configure terminal` |
| `r1(config-if)#` | Interface configuration | Change one port | `interface NAME` |
| `r1(config-router)#` | Router configuration | Change a routing protocol | `router ospf` |

`exit` goes one level up. `end` (or Ctrl+Z) goes directly back to `#`. The FRR in our labs begins at `#`.

Three habits make you fast:

- **`?`** shows what may come next. `show ip ?` lists all words that fit. **The space counts:** `show i?` without a space lists all words that **begin** with i, and `show ip ?` with a space lists what may come **next**. Use it instead of learning everything by heart.
- **Tab** completes a word.
- **`--More--`** at the bottom: the text is longer than the screen. **Space** = next page, **Enter** = next line, **q** = stop. `terminal length 0` switches these stops off for this session. Useful when a script or your terminal program should record a whole configuration.
- **Abbreviations** are allowed if they are unique: `conf t`, `sh ip int br`, `int g0/1`.

**`no`** in front of a command removes it: `no shutdown`, `no ip route ...`. There is no other "delete".

**The three error messages of IOS:**

| Message | Meaning | Do |
| --- | --- | --- |
| `% Incomplete command.` | Something is missing at the end | Type the command again with ` ?` at the end |
| `% Ambiguous command: "co"` | The short form fits several commands | Type more letters |
| `% Invalid input detected at '^' marker.` | The word at the mark `^` is wrong, or you are in the **wrong mode** | Look at the prompt |

Commands work **immediately**, line by line. There is no "Apply" button. A wrong line on the port through which you are connected throws you out at once.

### Look first

`sudo ./cli r2` opens the command line of the lab router r2. (`cli` is a small script of the labs. It starts `vtysh`, the command line of FRR, on the given node.) With `-c` it runs one command and comes back:

```console
$ sudo ./cli r1 -c "show interface brief"
Interface       Status  VRF             Addresses
---------       ------  ---             ---------
lan             up      default         10.10.1.1/24
lo              up      default         
wan             up      default         10.10.12.1/30
```

- **Interface:** the port. `lo` is the loopback, an address that never goes down.
- **Status:** up or down.
- **VRF:** the routing table to which the port belongs. `default` means the normal one. See [Routing](/networking/14-routing/).
- **Addresses:** the IP addresses.

One interface in detail:

```console
r1# show interface lan
Interface lan is up, line protocol is up
  Link ups:       0    last: (never)
  Link downs:     0    last: (never)
  vrf: default
  Description: office
  index 2 metric 0 mtu 1500 speed 10000 txqlen 1000
  flags: <UP,LOWER_UP,BROADCAST,RUNNING,MULTICAST>
  MPLS  Not specified by CLI
  Multicast config is Not specified by CLI
  Shutdown config is Not specified by CLI
  Type: Ethernet
  HWaddr: 02:00:00:00:00:02
  inet 10.10.1.1/24
  Interface Type VETH
  Interface Slave Type None
  protodown: off 
  Parent interface: lan
```

| Line | Meaning |
| --- | --- |
| `is up, line protocol is up` | The first word: layer 1, the cable. The second: layer 2, the Ethernet works |
| `Link ups`, `Link downs` | How often the state changed, and when last. A high number means a **flapping** port |
| `Description` | Free text from you |
| `index` | The number that the kernel uses. `metric 0`: no special preference for this port |
| `mtu 1500` | The biggest packet |
| `speed`, `txqlen` | Mbit/s, and length of the send queue |
| `flags` | As in `ip link` |
| `MPLS`, `Multicast config`, `Shutdown config` | `Not specified by CLI`: nobody configured these here |
| `HWaddr`, `inet` | MAC and IPv4 address |
| `Interface Type VETH` | A virtual cable of Linux. A real port shows `Other` |
| `Interface Slave Type` | Whether the port belongs to a bundle, bridge or VRF |
| `protodown` | Whether a protocol switched the port off |
| `Parent interface` | For VLAN interfaces, the real port under it |

### Configure

This is a complete first configuration of r1:

```text
configure terminal
hostname r1
interface lan
 description office
 ip address 10.10.1.1/24
 no shutdown
exit
interface wan
 description line to r2
 ip address 10.10.12.1/30
 no shutdown
exit
ip route 10.10.2.0/24 10.10.12.2
end
write memory
```

Line by line: enter the configuration mode. Give the device a name. Choose the port `lan`, write what is connected, give the address, switch the port on. The same for `wan`. Then a **static route**: "The network 10.10.2.0/24 is behind 10.10.12.2." Leave the mode, and **save**.

**Always write descriptions.** At 3 in the morning, `description line to r2, provider contract 4711` is worth more than any drawing.

### Running and startup configuration

```mermaid
flowchart LR
  c["Your commands"] -->|"at once"| r["running-config<br/>in memory (RAM)"]
  r -->|"write memory"| s["startup-config<br/>in flash or NVRAM"]
  s -->|"at the next start"| r
```

- The **running configuration** is what the device does now. It is in memory and disappears without power.
- The **startup configuration** is what it reads when it starts.

`show running-config` shows the first one. It is the most important command of all, because it contains everything:

```console
r1# show running-config
Building configuration...

Current configuration:
!
frr version 10.5.1
frr defaults traditional
hostname r1
service integrated-vtysh-config
!
ip route 10.10.2.0/24 10.10.12.2
!
interface lan
 description office
 ip address 10.10.1.1/24
exit
!
interface wan
 description line to r2
 ip address 10.10.12.1/30
exit
!
end
```

A `!` is only a separator. (`frr defaults traditional` and `service integrated-vtysh-config` are settings of FRR itself: which preset values it uses, and that all its parts share one file.) `write memory` answers:

```console
r1# write memory
Note: this version of vtysh never writes vtysh.conf

Warning: attempting direct configuration write without watchfrr.
File permissions and ownership may be incorrect, or write may fail.

Building Configuration...
Integrated configuration saved to /etc/frr/frr.conf
[OK]
```

The warning belongs to our lab, where a helper program of FRR (`watchfrr`) does not run. `[OK]` is what counts.

**The trick of careful people:** because the running configuration is lost at a restart, you have a safety net. Before a dangerous change on a far device, order a restart in 10 minutes (Cisco: `reload in 10`). If you lock yourself out, the device restarts with the old configuration. If everything is fine, `reload cancel` and save.

### Neighbours: LLDP and CDP

```scene
title Devices introduce themselves, so you can draw the map
a switch 0,0.5 "sw1"
b switch 50,0.5 "sw2"
c router 100,0.5 "r1"
a -- b "port 24 to port 1"
b -- c "port 24 to lan"
a>b "I am sw1, port 24"
```

"What is on the other end of this cable?" Devices tell it to each other. Every 30 seconds they send a small frame with their name and port. It goes only to the next device, never further.

- **LLDP** (Link Layer Discovery Protocol, 802.1AB) is the standard for all makers.
- **CDP** (Cisco Discovery Protocol) is from Cisco, does the same, and is on by default. It sends every 60 seconds and remembers for 180.

**Several CDP neighbours on one port?** A cable has only one other end. So something stands in between that does not understand CDP and passes the messages on to all its ports: an unmanaged switch, or a line of a provider.

**LLDP-MED** is the extension for telephones: the switch tells the phone its voice VLAN and QoS values, and both agree on power. Many phones of other makers do not understand CDP. If only CDP runs, they land in the network of the PCs. On Cisco, `lldp run` switches LLDP on.

In the lab, a program `lldpd` runs on both routers:

```console
$ on r1 lldpcli -u /run/netlab/lldp-r1.sock show neighbors
-------------------------------------------------------------------------------
LLDP neighbors:
-------------------------------------------------------------------------------
Interface:    wan, via: LLDP, RID: 1, Time: 0 day, 00:00:06
  Chassis:     
    ChassisID:    mac 02:00:00:00:00:04
    SysName:      r2
    SysDescr:     Ubuntu 26.04.1 LTS Linux 7.0.0-48-generic #48-Ubuntu SMP PREEMPT_DYNAMIC Wed Dec  2 13:12:37 UTC 2026 x86_64
    Capability:   Bridge, off
    Capability:   Router, on
    Capability:   Wlan, off
    Capability:   Station, off
  Port:        
    PortID:       mac 02:00:00:00:00:04
    PortDescr:    wan
    TTL:          120
-------------------------------------------------------------------------------
```

Read it like this: "On **my** port `wan` (Interface), heard over LLDP, for 6 seconds (Time), is the device **r2** (SysName). It runs Ubuntu (SysDescr) and works as a router (Capability). The cable goes into **its** port `wan` (PortDescr)." `ChassisID` identifies the device, `PortID` its port. `RID` is a running number. `TTL: 120`: forget it after 120 seconds without news. (`-u` names the socket through which `lldpcli` talks to the program. You need it only because several copies run in our lab.)

With this, you can draw a whole network without seeing it. An attacker can too: so switch LLDP and CDP **off** on ports to guests and to the internet.

### Users, passwords and AAA

**Local users** are stored on the device. That is fine for five devices. For 500, use a central server. The keyword is **AAA**:

| A | Question | Example |
| --- | --- | --- |
| **Authentication** | Who are you? (Typing the name is only a *claim*, the **identification**. The password proves it) | Name and password, key, second factor |
| **Authorization** | What may you do? | Anna may only use `show` |
| **Accounting** | What did you do? | "Ben, 14:03, `no router ospf 1`" |

Two protocols connect a device with the server:

| | RADIUS | TACACS+ |
| --- | --- | --- |
| From | Open standard | Cisco, now RFC 8907 |
| Transport | UDP 1812 (login), 1813 (accounting) | TCP 49 |
| Encrypts | Only the password | The whole content |
| Separates the three A | No, login and rights together | Yes. It can allow every single command |
| Used for | Users in Wi-Fi, VPN, 802.1X | Administrators of devices |

Always keep **one local user as a reserve**. If the AAA server is not reachable, you need a way in, and you need it then most.

Good rules for access: only SSH version 2, own accounts instead of a shared "admin", long passwords stored as a strong hash, a time limit for idle sessions, access only from the management network, a **banner** with a legal warning ("Access only for authorized persons", not "Welcome").

### Files and updates

The system of a device is one big file, the **image**. It is in the flash memory. An update means:

1. Read the release notes. Is there enough space, and is this version right for the model?
2. **Save the configuration to another machine.**
3. Copy the new image to the device. Use **SFTP** or **SCP** (encrypted, over SSH). **TFTP** (UDP 69) has no password and no encryption, and is only for a closed network. FTP sends the password in clear text.
4. **Compare the checksum** with that on the page of the maker. It proves one thing: your file is the same as the one described there, so nothing was damaged on the way. It does **not** prove who made it. Whoever can change the file on a page can change the checksum beside it, too. The proof of the maker is a **digital signature**, checked with the public key of the maker ([TLS](/networking/27-tls/)). Newer devices do this themselves: signed images and *secure boot*.
5. Set the new image as the first, keep the old one as the second.
6. Restart in the maintenance window, with somebody near the device or with out-of-band access.
7. Check: version, ports, neighbours, routes. Write it down.

### On Cisco devices

Two systems are common: **IOS XE** on routers and campus switches, and **NX-OS** in data centres. Names of ports: `GigabitEthernet0/1` is module 0, port 1.

First configuration with SSH:

```text
Router> enable
Router# configure terminal
Router(config)# hostname R1
R1(config)# ip domain name corp.example
R1(config)# crypto key generate rsa modulus 2048
R1(config)# ip ssh version 2
R1(config)# username anna privilege 15 algorithm-type scrypt secret LongPassword
R1(config)# enable algorithm-type scrypt secret OtherPassword
R1(config)# service password-encryption
R1(config)# no ip domain lookup
R1(config)# banner motd #Authorized access only#
R1(config)# line vty 0 15
R1(config-line)# login local
R1(config-line)# transport input ssh
R1(config-line)# exec-timeout 10 0
R1(config-line)# exit
R1(config)# line console 0
R1(config-line)# login local
R1(config-line)# logging synchronous
R1(config-line)# exit
R1(config)# interface GigabitEthernet0/0
R1(config-if)# description office
R1(config-if)# ip address 10.10.1.1 255.255.255.0
R1(config-if)# no shutdown
R1(config-if)# end
R1# copy running-config startup-config
```

| Command | Meaning |
| --- | --- |
| `ip domain name`, `crypto key generate rsa` | SSH needs a key, and the key needs a full name. So hostname and domain come first |
| `username ... privilege 15 ... secret` | A local user. **Levels** go from 0 to 15: **1** is the normal user mode (`>`) with a few `show` commands, **15** may do everything (`#`). `secret` stores a hash. `password` would be readable |
| `algorithm-type scrypt` | Type 9, the strong hash. Type 5 is old (MD5), type 7 is only a disguise and can be reversed, type 0 is clear text |
| `enable secret` | The password for `enable`, stored as a hash. There is also the old `enable password`: readable, or with the weak type 7. If both exist, **only `enable secret` counts** |
| `banner motd #...#` | A text before the login ("message of the day"). The `#` only mark beginning and end. Any character that is not in the text is possible |
| `ip ssh version 2` | Only the safe version of SSH |
| `line console 0` | Settings for the console port |
| `service password-encryption` | Disguises remaining clear passwords as type 7. Better than nothing, not more |
| `no ip domain lookup` | A typing error is no longer looked up as a name for half a minute |
| `line vty 0 15` | The 16 virtual lines for remote access |
| `login local` | Ask for a user of the local list |
| `transport input ssh` | No Telnet |
| `exec-timeout 10 0` | Log out after 10 minutes and 0 seconds without a key. `0 0` means never: nice in a lab, dangerous in production |
| `logging synchronous` | Messages do not tear apart the line that you type |

**The keys are not in the text of the configuration.** After you replace a switch, make them again with `crypto key generate rsa`. The SSH programs of your colleagues will then warn of a changed key, and this one time, the warning is expected.

**What else does an old configuration not bring to a new device?** Certificates and licences. Port names that are different on the new model, and each line that uses them. Commands that have changed. And remember: the ports of a new router are switched off (`no shutdown`), and its MAC address is new.

**A dead switch, step by step:** (1) Photograph or label the cables. (2) The new one gets the same software version. (3) Load the saved configuration, and correct the port names. (4) VLANs, keys, licences. (5) Connect the uplink and test it. (6) Now the other cables. (7) Save, and write it down.

**What must never stand in the banner?** Everybody can read it **before** the login. So no name of the device, no model or version, no addresses, no names of people, no password. And no "Welcome": write that only authorised people may enter.

**On the console, `password` alone does nothing.** You need two commands: `password X` sets the password, and **`login`** makes the device ask for it. (On the vty lines, `login` is already set by default.)

```text
R1(config)# line console 0
R1(config-line)# password Kaffee-77
R1(config-line)# login
```

`login local` in place of `login` asks for a **user name and password** from the local list, which is better, because then you see who was there.

And level **0**? Almost nothing: `enable`, `disable`, `exit`, `help`, `logout`.

**More protection for the login:**

| Command | Effect |
| --- | --- |
| `security passwords min-length 12` | New passwords need at least 12 characters |
| `login block-for 120 attempts 3 within 60` | Three wrong logins within 60 seconds: nobody can log in over the network for 120 seconds (the console still works). Slows guessing down. So that an attacker cannot lock **you** out on purpose: `login quiet-mode access-class NAME` lets your management network in, also in this time |
| `show users`, `clear line vty 2` | Who is logged in? End session 2 |

**`show users` shows two numbers.** For example `3 vty 1`: the first is the number among **all** lines, the second the number among the vty lines. To end this session, type `clear line vty 1` **or** `clear line 3`. Mix them up, and you throw out somebody else.

**A stranger is in the list?** Look at the column `Location` (from which address?) and at the idle time. Ending the session is not enough, because somebody knows the password and simply comes back. So lock this account or change its password **at once**. Then read the log, and compare the configuration with your last copy. A session that has been idle for weeks means that the time limit is switched off (`exec-timeout 0 0`).

**All lines busy?** A device has only a limited number of `vty` lines. Use a shorter `exec-timeout`, configure more lines, and reserve the last one with a strict access list for emergencies.

**Rights between 1 and 15.** `privilege exec level 5 clear counters` gives one command to level 5, and `username anna privilege 5 secret ...` creates such a user. Higher levels contain all lower ones, so this is coarse. More exact are **views** (`parser view`) with a list of commands. With many devices, TACACS+ decides about each command.

**A script logs in with a key instead of a password** (typical form, not run by us):

```text
R1(config)# ip ssh pubkey-chain
R1(conf-ssh-pubkey)# username netbot
R1(conf-ssh-pubkey-user)# key-string
R1(conf-ssh-pubkey-data)# AAAAB3NzaC1yc2E...
R1(conf-ssh-pubkey-data)# ...the next part...
R1(conf-ssh-pubkey-data)# exit
```

A line may have at most 254 characters, and a key is longer. So cut it first, `fold -b -w 72 id_rsa.pub`, and paste all the lines.

The **public** key goes into the router. The private one never leaves the server. Give the user `netbot` only the rights that it needs, let it in only from the address of this server (access list at the `vty` lines), and use an own key for each system.

**SSH warnings that you must understand:**

- **`REMOTE HOST IDENTIFICATION HAS CHANGED`**: your computer remembers the key of each device in `known_hosts`. Now another key came. Reasons: the device was replaced, got new keys, another device has this address now, **or somebody sits in between**. First compare the fingerprint over a safe way (the console). Only then remove the old key: `ssh-keygen -R 10.0.99.1`.
- **`no matching key exchange method found`**: you reached the device, but both sides have no common method. Good cure: update the device, or allow a modern method there (`ip ssh server algorithm kex ...`). For one time only: `ssh -o KexAlgorithms=+diffie-hellman-group14-sha1 admin@10.0.99.1`.

**On routers, all ports are off at first** (`no shutdown` is necessary). On switches, they are on.

A **layer 2 switch** has no address on its ports. For management, it gets one on a virtual interface, and a gateway:

```text
SW1(config)# interface vlan 1
SW1(config-if)# ip address 10.10.1.2 255.255.255.0
SW1(config-if)# no shutdown
SW1(config-if)# exit
SW1(config)# ip default-gateway 10.10.1.1
```

**Only a pure layer 2 switch uses this line.** As soon as `ip routing` is switched on, the switch is a router and ignores `ip default-gateway`. Then it needs a default route: `ip route 0.0.0.0 0.0.0.0 10.10.1.1`.

The check that you will use most:

```text
R1# show ip interface brief
Interface              IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0     10.10.1.1       YES manual up                    up
GigabitEthernet0/1     10.10.12.1      YES manual up                    down
GigabitEthernet0/2     unassigned      YES unset  administratively down down
```

`OK?`: `YES` means that the address is valid. `Method`: how it got the address (`manual`, `DHCP`, `NVRAM` from the saved configuration, `unset`). `Status` is layer 1, `Protocol` layer 2:

| Status / Protocol | Meaning |
| --- | --- |
| up / up | Works |
| down / down | No cable, other side off |
| administratively down / down | `shutdown` is configured. Fix: `no shutdown` |
| up / down | Layer 1 works, layer 2 not: for example a different encapsulation |
| down / down (err-disabled) | A protection switched it off, on switches. See [Local attacks](/networking/31-local-attacks/) |

AAA with two servers, and local users as a reserve:

```text
R1(config)# aaa new-model
R1(config)# tacacs server MAIN
R1(config-server-tacacs)# address ipv4 10.0.99.10
R1(config-server-tacacs)# key SharedSecret
R1(config-server-tacacs)# exit
R1(config)# aaa authentication login default group tacacs+ local
R1(config)# aaa authorization exec default group tacacs+ local
R1(config)# aaa accounting commands 15 default start-stop group tacacs+
```

| Line | Meaning |
| --- | --- |
| `aaa new-model` | Switch AAA on. From now on, the old line passwords no longer count |
| `tacacs server`, `address`, `key` | The server, and the shared secret. The same `key` must stand on the server |
| `aaa authentication login ...` | **Who** may log in, and in which order the methods are asked |
| `aaa authorization exec ...` | Does the session start, and **with which level**? Without this line, the level from the server is ignored, and you land at `>`. (The console is excepted) |
| `aaa accounting commands 15 ...` | Write down each command of level 15 |
| `start-stop` | A record at the beginning and at the end |
| `default` | The list for all lines. A list with an own name, such as `MAIN`, counts only where a line says `login authentication MAIN` |

**Who was logged in, and how long?** `aaa accounting exec default start-stop group tacacs+` writes down the beginning and the end of each session.

The console does not check this level, unless you also type the global command `aaa authorization console`.

**`local` at the end** is asked only if the server does **not answer**. If it answers "no", it remains no.

**The same with RADIUS:**

```text
R1(config)# aaa new-model
R1(config)# radius server RAD1
R1(config-radius-server)# address ipv4 10.0.99.20 auth-port 1812 acct-port 1813
R1(config-radius-server)# key LongSharedSecret
R1(config-radius-server)# exit
R1(config)# aaa group server radius RAD-GROUP
R1(config-sg-radius)# server name RAD1
R1(config-sg-radius)# exit
R1(config)# aaa authentication login VTY-LOGIN group RAD-GROUP local
R1(config)# aaa authorization exec default group RAD-GROUP local
R1(config)# line vty 0 4
R1(config-line)# login authentication VTY-LOGIN
```

**How do you change this secret without an outage?** With two servers, one after the other: change it for server 2 on both sides, test, then server 1. In the meantime, the other server lets people in. Take a different long random secret for each device or site, and change it regularly, not only when somebody leaves.

`auth-port` is for login, `acct-port` for the records. The group joins several servers. `VTY-LOGIN` is a list with an own name, and the last line uses it for SSH.

**Test it before you close your session:**

- `test aaa group RAD-GROUP anna SECRET new-code`: good is `User successfully authenticated`. `User rejected` means that the server answered "no": wrong name, password or rule.
- `show aaa servers`: is the server `UP`? How many requests, answers and **timeouts**? Only timeouts: address, port, key or firewall.
- `debug aaa authentication` shows each step. Only for a short time.

**The first AAA server is dead, and everything becomes slow.** The device asks it each time, waits until the timeout ends, and only then asks the second one. With TACACS+, this can happen at **every command**. Cures: a shorter timeout, or change the order until it is repaired. For RADIUS there is also a **dead time**: `radius-server deadtime 10` leaves a dead server out for 10 minutes. IOS XE does not have this for TACACS+.

The words after `default` are tried in order: first TACACS+. `local` is used only if **no server answers**, not if the server says no. For RADIUS: `radius server NAME`, `address ipv4 10.0.99.10 auth-port 1812 acct-port 1813`, `group radius`.

| Task | Command |
| --- | --- |
| Neighbours | `show cdp neighbors`, with addresses and version: `show cdp neighbors detail` |
| LLDP on | `lldp run`, per port `lldp transmit` and `lldp receive`, then `show lldp neighbors`. With address and version: `show lldp neighbors detail` |
| CDP off | `no cdp run`, per port `no cdp enable` |
| Version, uptime, model | `show version` |
| Files | `dir flash:`, `show file systems` |
| Copy safely | `ip scp server enable`, or `copy sftp: flash:`, `copy scp: flash:` |
| Check an image | `verify /md5 flash:NAME.bin` |
| Choose an image | `boot system flash:NAME.bin`, then save, then `reload` |
| Part of the configuration | `show running-config interface g0/1`, `show running-config \| section ospf`, `\| include`, `\| begin` |
| Messages on an SSH line | `terminal monitor` |
| Configuration from another mode | `do show ip route` |
| Delete the saved configuration | `write erase`, on switches also `delete flash:vlan.dat` (the VLANs are stored there, and an old switch would bring them into your network). Then `reload`, and do not save when it asks |

**From a USB stick:** `show file systems` tells you its name, for example `usbflash0:` or `usb0:`. Then `dir usbflash0:`, `copy usbflash0:NAME.bin flash:`, and compare with `verify /md5 flash:NAME.bin`.

**Why did it restart?** `show version` has the line `Last reload reason`. `PowerOn`: the power was gone and came back. `Reload Command`: somebody did it. A text with an error or crash: the software. If the uptime is short, the device itself was away, and not only the line. Then look at the plug, the UPS and the uptime of the neighbours.

**The free memory falls evenly, day by day, without more traffic?** This is a **memory leak**: a program takes memory and does not give it back. Save `show processes memory sorted` several times, and `show tech-support` for the maker. Plan a restart now, before the device chooses the moment itself. The real cure is a corrected version.

**Several lines with `boot system`** are tried from top to bottom. If the first file is missing, the next one is taken. If none fits, the device takes the first image that it finds in the flash. Check with `show boot` **before** the restart.

**The filters behind `|`:** `section ospf` shows the whole block, `include WORD` only lines with the word, `exclude WORD` only lines **without** it (`show ip interface brief | exclude unassigned`), and `begin WORD` everything from the first hit on.

**Search for two words at once:** a second `|` means "or": `show interfaces | include line protocol|CRC`. Capital and small letters count here.

**Newer devices with IOS XE** have two ways to start. **Bundle mode:** one `.bin` file, as above. **Install mode** (recommended): the image is unpacked into packages, and the device starts from `packages.conf`. One command does everything: `install add file flash:NAME.bin activate commit` (unpack, restart with it, make it permanent). If you `activate` without `commit`, the device goes back to the old version by itself when a timer runs out: a safety net. How long? Cisco writes 120 minutes for its Catalyst 8000 routers, other platforms use other times. `show install summary` shows the timer. So always commit after your test. After the commit, `install rollback` helps, as long as the old files are there.

`show cdp neighbors`:

```text
Device ID    Local Intrfce   Holdtme    Capability  Platform     Port ID
SW1          Gig 0/0         152        S I         C9200L       Gig 1/0/24
```

"On my port Gig 0/0 is SW1, a switch (S; R is a router, I means IGMP, H a host, T a bridge), a Catalyst 9200L, and the cable is in its port Gig 1/0/24. Forget it in 152 seconds."

**How a Cisco device starts:** self-test (POST), a small loader (ROMMON), the image from flash, the startup configuration from NVRAM. If there is no configuration, it asks questions (setup mode). For **password recovery**, you interrupt the start at the console and set the register `0x2142` ("ignore the startup configuration"). Normal is `0x2102`. This shows: who has physical access owns the device.

If there is no valid image, the device stops at the prompt of the loader: `rommon 1 >` (switches: `switch:`). From there you can start or load another image.

**The whole password recovery:**

1. Console cable. Switch off and on, and send the *break* signal in the first seconds: `rommon 1 >`.
2. `confreg 0x2142`, then `reset`. The device starts empty, without the old password.
3. `enable`, then `copy startup-config running-config`. Now the old configuration is active, and you are already inside.
4. Set a new `enable secret`. Switch the ports on (`no shutdown`), because they are off after the copy.
5. `config-register 0x2102`. **If you forget it,** the device is empty again after each restart.
6. `copy running-config startup-config`, `reload`, and check with `show version`: the last line shows the register.

`no service password-recovery` forbids this. Then a recovery deletes the configuration.

### A dictionary between makers

| Task | Cisco IOS, FRR | Juniper Junos | Linux |
| --- | --- | --- | --- |
| Interfaces | `show ip interface brief` (FRR: `show interface brief`) | `show interfaces terse` | `ip -br addr` |
| Routes | `show ip route` | `show route` | `ip route` |
| ARP | `show arp` | `show arp` | `ip neigh` |
| MAC table | `show mac address-table` (only Cisco) | `show ethernet-switching table` | `bridge fdb` |
| Configuration | `show running-config` | `show configuration` | Files |
| Save | `write memory` | `commit` | Files |

Junos works differently in one point: you change a **candidate**, compare it (`show | compare`), and make it active with `commit`. `commit confirmed 10` goes back by itself after 10 minutes if you do not confirm. `rollback 1` loads the last version into the candidate, and `commit` makes it active.

## Worked example

**Problem:** you are new in a company. Nobody has a plan of the network. You get the login of one router. Draw the network.

1. `show version`: model, system, and how long it runs. "Uptime 4 years" means: 4 years without updates.
2. `show ip interface brief`: which networks are directly connected? Three ports are up. You draw three lines and write the networks.
3. `show ip route`: which networks are behind which neighbour? This gives you the far parts.
4. `show lldp neighbors detail` (and `show cdp neighbors detail`): names, models, ports and addresses of the neighbours. You write them at the lines.
5. Log in to the neighbours and repeat steps 2 to 4, until no new device appears.
6. `show running-config`: descriptions, and strange things. You find `transport input telnet` and a user `test`. Both go on your list.
7. Compare running and startup configuration. On one router there is a difference that nobody can explain. **Do not save and do not restart** before you know why.

**For the maker, you need the serial number.** `show inventory` lists it with the product number, for the chassis, the power supplies and the modules. Without it, you get no spare part from a support contract.

Result: a plan, a list of versions, and three risks, without touching a cable.

## Demo lab

You configure a router from nothing. Extra packages: `sudo apt install frr lldpd`, then `sudo systemctl disable --now frr lldpd` (the labs start their own copies). In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

```mermaid
flowchart LR
  pc["pc<br/>10.10.1.10"] --- r1["r1<br/>(empty)"] ---|"10.10.12.0/30"| r2["r2<br/>.2 | 10.10.2.1"] --- server["server<br/>10.10.2.10"]
```

1. `sudo ./10-network-devices/setup.sh`
2. `on pc ping -c 1 -W 1 10.10.1.1` fails. r1 has no address.
3. `sudo ./cli r1`. You see `r1#`. Type `show interface brief`. Then `show ip ?` and read the list. (`q` leaves a long list.)
4. Type the configuration from [Configure](#configure), line by line. Look at how the prompt changes. Try Tab after `conf`.
5. `show ip route`. You should see:

   ```console
   C>* 10.10.1.0/24 is directly connected, lan, weight 1, 00:00:02
   L>* 10.10.1.1/32 is directly connected, lan, weight 1, 00:00:02
   S>* 10.10.2.0/24 [1/0] via 10.10.12.2, wan, weight 1, 00:00:02
   C>* 10.10.12.0/30 is directly connected, wan, weight 1, 00:00:02
   L>* 10.10.12.1/32 is directly connected, wan, weight 1, 00:00:02
   ```

   The letter says where the route comes from: `C` connected, `L` my own address (local), `S` static. `>` means chosen, `*` means given to the kernel. The other fields are on the page [Routing](/networking/14-routing/#read-the-table-of-a-router).
6. Leave with `exit`. `on pc curl -s http://10.10.2.10/` shows `hello from server`.
7. **What does Linux know?** `on r1 ip route` shows the same routes. FRR is only the control plane. The kernel forwards.
8. **Neighbours:** `on r1 lldpcli -u /run/netlab/lldp-r1.sock show neighbors`.
9. **Lose a change:** in the command line of r1, change the description of `lan` to `test` and do **not** save. Leave. Compare what runs with what is saved: `sudo ./cli r1 -c "show running-config" | grep description` and `sudo grep description /etc/netns/r1/frr/frr.conf` (the "startup configuration" of r1 in our lab). Which one would survive a power failure?
10. Leave the lab for the break-fix scenario, or `sudo ./10-network-devices/teardown.sh`.

## Exercises

**Recall**

1. What are the three planes, and which one answers a ping to the router?
2. Where are the running and the startup configuration stored?
3. Name three differences between RADIUS and TACACS+.

**Apply**

4. In the lab: give r2 a second static route to 10.10.9.0/24 over r1. Check it. Then remove it.
5. Write the Cisco commands for: name SW5, management address 10.0.99.5/24 in VLAN 99 (a separate network on the switch, it must first be created with `vlan 99`), gateway 10.0.99.1.
6. Which commands show (a) all ports with their state, (b) what is connected to port 7, (c) the version?

**Troubleshoot**

7. `show ip interface brief` says `administratively down`. What is the reason, and what do you type?
8. After a power failure, a router has the configuration of last month. What happened?
9. You configured `login local` and `transport input ssh`, but SSH answers "connection refused". Name two missing things.
10. The TACACS+ server is off. Anna's password from TACACS+ does not work. Which user can log in, if the line is `aaa authentication login default group tacacs+ local`?

**Design**

11. You must change the address of the port through which you are connected, 200 km away. How do you do it safely?
12. Plan the management access for 80 switches: network, protocols, users, reserve.

<details>
<summary>Solutions</summary>

1. Data, control, management. The control plane answers.
2. Running: RAM. Startup: NVRAM or flash.
3. For example: UDP against TCP 49; only the password or everything is encrypted; rights together with the login, or separately for each command.
4. `configure terminal`, `ip route 10.10.9.0/24 10.10.12.1`, `end`, `show ip route`. Remove: `no ip route 10.10.9.0/24 10.10.12.1` in the configuration mode.
5. `hostname SW5`, `vlan 99`, `interface vlan 99`, `ip address 10.0.99.5 255.255.255.0`, `no shutdown`, `exit`, `ip default-gateway 10.0.99.1`.
6. (a) `show ip interface brief` or `show interface brief`. (b) `show lldp neighbors` or `show cdp neighbors`. (c) `show version`.
7. Somebody typed `shutdown`. `interface NAME`, `no shutdown`.
8. Changes were not saved. The device read the old startup configuration.
9. The RSA key (`crypto key generate rsa`), which needs hostname and domain name. Or no user exists, or a rule blocks port 22. "Refused" fits best to the missing key: then no SSH server runs.
10. A user in the local list. So such a reserve user must exist.
11. `reload in 10`, then change the address in one step, connect again to the new address, check, `reload cancel`, save. Better: use the out-of-band access.
12. An own VLAN and network for management, reachable only through a jump box. SSH only. TACACS+ with personal accounts and logging of the commands, one local reserve user with a password in the safe. A console server with a mobile line for the most important places. LLDP inside, not on ports to guests.

</details>

## Break-fix scenario

Time limit: 15 minutes. Finish the demo lab including step 6, and **save** (`write memory`). Then run `sudo ./10-network-devices/break.sh`.

**What the user reports:** "I cannot reach the server any more. Somebody worked on r1 this morning."

There are two faults on r1. Repair them with the command line of the router, not with `ip`.

<details>
<summary>Solution</summary>

1. `on pc ping -c 1 -W 1 10.10.1.1` fails: not even the gateway answers. `sudo ./cli r1`, `show interface brief`: `lan` is `down`, although the cable is in. `show running-config` contains `shutdown` under `interface lan`.
2. `configure terminal`, `interface lan`, `no shutdown`, `end`. The gateway answers now, the server still not.
3. `show ip route` shows `S>r 10.10.2.0/24 [1/0] via 10.10.12.3`. The `r` means rejected, and 10.10.12.3 is wrong: in the /30 network 10.10.12.0, only .1 and .2 are usable, and r2 is .2. (.3 is the broadcast address.)
4. `configure terminal`, `no ip route 10.10.2.0/24 10.10.12.3`, `ip route 10.10.2.0/24 10.10.12.2`, `end`. `on pc curl -s http://10.10.2.10/` works.

The faster way: compare with the saved configuration. The break did not save. So a restart would also have repaired it. And you would never have learned what was wrong.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which plane forwards the packets of the users?
- Control plane
+ Data plane
- Management plane
! In big devices, special chips do it.

? You see the prompt `R1(config-if)#`. Which one word brings you directly back to `R1#`?
~ end
! `exit` goes only one level up. Ctrl+Z works too.

? Where is the running configuration?
+ In RAM, and it is lost without power
- In NVRAM
- On the TFTP server
! Save it with `copy running-config startup-config` or `write memory`.

? Which protocol shows neighbours from all makers? Type the abbreviation.
~ lldp
! CDP belongs to Cisco.

? Which AAA protocol uses TCP port 49 and can allow single commands?
- RADIUS
+ TACACS+
- LDAP
! RADIUS uses UDP 1812 and 1813.

? A port is "administratively down". What is the cause?
- The cable is broken
+ Somebody configured `shutdown`
- The neighbour is switched off
! Fix it with `no shutdown`.

? Which method copies an image over an encrypted connection?
- TFTP
- FTP
+ SCP
! SFTP works too.

? What does "out-of-band" mean?
+ Management over a separate way, not over the network that the device serves
- Management with Telnet
- A speed that is too high
! For example a console server with a mobile line.

? Which word in front of a command removes it from the configuration?
~ no
! `no ip route ...`, `no shutdown`.

? Why does Cisco need a hostname and a domain name before `crypto key generate rsa`?
- For DNS
+ The name of the key is made from them
- For the banner
! Without a key, SSH does not start.
```

## Common mistakes

- **Not saving.** Or the opposite: saving a change before it is tested.
- **Changing the port that carries your own connection** without a safety net.
- **Pasting 200 lines at once.** One line fails, the rest goes to the wrong place. Paste in small blocks, and read the answers. Over the console, characters even get lost, because the device cannot read as fast as you paste. Set a delay per line in the terminal program, or copy the text as a file into the flash and load it from there.
- **`debug` on a busy device.** `debug` prints a live message for every event. It can overload the control plane. Switch it off with `undebug all`.
- **Telnet and SNMP with "public",** still switched on from the first day.
- **No description, no documentation.**

## In production

- **Configurations live in Git.** A program fetches them every night and shows differences. This is the best way to answer "What was changed?" See [Automation](/networking/40-automation/).
- **Cloud managed devices** (Meraki, Aruba Central, UniFi) have no real command line. You configure a web page, and the devices ask it.
- **Disaggregated switches:** hardware from one maker, system from another, for example **SONiC** or Cumulus Linux. They run Linux and FRR: exactly what you use in these labs.
- **Containers and clouds** use FRR too, for example MetalLB in Kubernetes. (Calico uses another program, BIRD.)

## Oral questions

1. *What happens to the traffic when the control plane of a router restarts?* Strong answer: planes, hardware tables, neighbours notice it, graceful restart. ([Mental model](#mental-model))
2. *How do you make a risky change on a device 500 km away?* Strong answer: backup, reload timer, small steps, out-of-band, check, save. ([Running and startup](#running-and-startup-configuration))
3. *RADIUS or TACACS+ for administrators?* Strong answer: TACACS+, single commands, full encryption, accounting, a local reserve. ([Users and AAA](#users-passwords-and-aaa))
4. *How do you document an unknown network?* Strong answer: interfaces, routes, LLDP and CDP, step by step, then risks. ([Worked example](#worked-example))
5. *Describe an update of a router.* Strong answer: release notes, backup, checksum, old image as the second, window, tests, way back. ([Files and updates](#files-and-updates))

## Cheat sheet

| Task | Command |
| --- | --- |
| Configure | `configure terminal` |
| Back to `#` | `end` |
| Save | `write memory`, `copy running-config startup-config` |
| Ports | `show ip interface brief`, FRR `show interface brief` |
| One port | `show interface NAME` |
| Routes | `show ip route` |
| Everything | `show running-config` |
| Neighbours | `show lldp neighbors`, `show cdp neighbors detail` |
| Remove | `no COMMAND` |
| Help | `?`, Tab |
| Safety net | `reload in 10`, `reload cancel` |

| Port | Use |
| --- | --- |
| TCP 22, 23 | SSH, Telnet |
| UDP 1812, 1813 | RADIUS |
| TCP 49 | TACACS+ |
| UDP 69 | TFTP |

## Primary sources

- [FRRouting user guide](https://docs.frrouting.org/en/latest/), [`vtysh`](https://docs.frrouting.org/en/latest/vtysh.html)
- [Cisco IOS XE configuration fundamentals](https://www.cisco.com/c/en/us/support/ios-nx-os-software/ios-xe-17/products-installation-and-configuration-guides-list.html)
- [RFC 2865: RADIUS](https://www.rfc-editor.org/rfc/rfc2865), [RFC 8907: TACACS+](https://www.rfc-editor.org/rfc/rfc8907)
- [`lldpcli(8)`](https://lldpd.github.io/usage.html)

```next
You can get into a device, you know where you are, and you will never forget to save again.
You have one switch now, and four groups of people who must not meet: guests, cash desks, cameras, office. Do you really have to buy four switches? No. You can cut one switch into four, and nobody can see the cuts from outside.
/networking/11-vlans/ | VLANs
```
