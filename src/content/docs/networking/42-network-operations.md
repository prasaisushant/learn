---
title: Network operations
description: Documentation and IPAM, server rooms, racks, power and cooling, change and configuration management, life cycle, backups, RPO and RTO, recovery sites and exercises.
sidebar:
  label: Network operations
  order: 41
---

*Tested on Ubuntu 26.04.1 LTS where commands are shown. The Cisco parts come from the documentation of Cisco. We did not run them.*

```story
Friday, 16:45. "It is only a very small change," says a colleague.
Friday, 16:46. Nobody is laughing any more. "What did you change?" "Only a little." "What was there before?" Silence.
```

```guess
? Why do experienced people change nothing on Friday afternoons?
- Because they want to go home
+ Because nobody is there on Saturday to repair it
- It is a superstition
! It is not laziness. It is a question of **who** can help **when** something goes wrong. This page is full of such boring and very valuable habits.
```

## The basics first

### The aeroplane

Flying is one of the safest ways to travel. Not because pilots are heroes, but because they use **lists**. Even with 20 000 hours of experience, they read the list aloud before each take-off.

A network that runs well is **boring**. That is the highest praise.

### Four habits

```cards
book | Write it down | Which cable goes where? Who has which address? Which password lies in which safe?
list | Change with a plan | What, why, when, and **how do I get back**?
db | Save and practise | Not only make backups. Restore one, from time to time.
clock | Replace before it breaks | Devices grow old. After some years, there are no more updates.
```

### How to make a change without fear

```scene
title The five steps of a calm change
p list 0,0.5 "Plan" "the way back"
o person 25,0.5 "Second look" "by others"
s db 50,0.5 "Save" "the old state"
c gear 75,0.5 "Change" "and test"
w book 100,0.5 "Write down" "what is new"
p -- o
o -- s
s -- c
c -- w
step Write down what you will do, **and how you get back**. If there is no way back, you are not ready. | | hi p
step Let somebody else read it. Four eyes see more, and explaining alone finds mistakes. | p>o green | hi o
step Save the present state. | o>s green | hi s
step Change **one** thing. Test it. If it does not work within the planned time: go back, without discussion. | s>c orange | hi c
step Write down what is different now. Otherwise, the drawing lies from today on. | c>w green | hi w
```

### The drawing on the wall

You need two different drawings, and people always mix them up:

```cards
cable | Physical | Which cable goes from which socket to which socket? For the person with the screwdriver.
router | Logical | Which networks exist, and which router connects them? For the person who thinks.
```

```guess
? In the cabinet hang 200 cables without labels. How long does it take to find the right one?
- One minute
+ Longer than it would have taken to label all of them on the day they were installed
! And always at night, and always when it is urgent. A label costs ten seconds.
```

### Two numbers for the emergency

If the building burns, Mira must have answered two questions **before**:

```boxes
title Two questions, two abbreviations
row
seg How much data may be lost? | RPO: one day? one hour? | orange
seg :: disaster :: | | red | 0.8
seg How long may we be closed? | RTO: one week? four hours? | blue
```

If only one day of data may be lost, one backup per week is not enough. It is as simple as that.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Automation](/networking/40-automation/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

It is three in the morning, and the network is down. You stand in front of a rack with 200 yellow cables. None has a label. The plan on the wall shows devices that were thrown away in 2021. The last backup of the configuration? "That was done by Tom, he left in spring."

The technology was good. What was missing is everything around it: **operations**. This page contains no protocol. But it decides whether a fault takes ten minutes or two days. And it is about a fifth of the Network+ exam.

## Objectives

After this page you can:

- say which documents a network needs, and keep them alive
- set up a server room with rack, power and cooling
- make a change safely, with a way back
- save configurations and find unwanted changes
- explain RPO, RTO, MTTR, MTBF and the recovery sites

## Prerequisites

- [Network design](/networking/41-network-design/)
- [Monitoring](/networking/24-monitoring/)
- [Subnetting](/networking/04-subnetting/)

## Mental model

The **maintenance of an aeroplane**. Everything is written down. Nobody turns a screw without an order. Parts are replaced **before** they break. Before each start, there is a checklist, also for the pilot with 20,000 hours. And the emergency is practised until it is boring.

```mermaid
flowchart LR
  doc["Document"] --> mon["Monitor"]
  mon --> change["Change<br/>with a plan"]
  change --> verify["Check"]
  verify --> doc
  verify -->|"does not work"| back["Way back"]
  back --> doc
```

## In depth

### Which documents?

| Document | Shows |
| --- | --- |
| **Physical diagram** | Rooms, racks, devices, cables with numbers and ports |
| **Logical diagram** | VLANs, subnets, routing, firewall zones. **Two pictures, not one** |
| **Layer 1, 2, 3 diagrams** | Cables, switching, addresses: separate for big networks |
| **Rack diagram** | What is in which height unit? |
| **Cable map** | Socket 2.14 = patch panel B, port 14 = switch 3, port 7 |
| **Asset inventory** | Device, serial number, place, software version, licence, **end of warranty** |
| **IPAM** | Which address belongs to whom |
| **Wireless survey, heat map** | How strong is the signal where? |
| **Runbooks** | Step by step: "Internet line down" |
| **Contacts and contracts** | Provider, contract number, who may order something |

**Compare the list with reality.** Let a discovery program run regularly, and look in both directions. A device is in the network, but not in the list? Find out what it is (MAC address, DHCP, LLDP, which port). Then write it down with an owner, or close the port. It is in the list, but not in the network? Go and search for it.

**SLA** (service level agreement): what the provider promises: availability, reaction time, money back. Know **before** the failure which number to call.

**A line drops again and again. What do you tell the provider?** The number of the line (*circuit ID*). Exact times of each failure, from clocks with NTP. Error counters or light levels. How long your own router has been running, so that nobody suspects it. And what you have already exchanged. Then ask for **their** log of this port for the same times.

**Three more papers with short names:**

| | What it is |
| --- | --- |
| **MOU** (memorandum of understanding) | "We want to work together, in this way." An intention, normally without penalties |
| **SOW** (statement of work) | Exactly which work, until when, and when it counts as finished |
| **PO** (purchase order) | "We order 10 switches at this price" |

**A document that is wrong is worse than none.** So: change the document in the same step as the network, or better, create it from the network (LLDP, API).

**IPAM** (IP address management): in the beginning a table is enough: network, VLAN, name, gateway, DHCP range, who, since when. Later a program such as NetBox, which other programs can ask through an API. It is then the **source of truth**: not the network says how it should be, but this list.

What can such a program do that a table cannot? It is connected with DHCP **and** DNS: you enter a device once, and it makes the reservation and the name. So it sees which addresses are really used, never gives one twice, warns before a range is full, and still knows who had 10.1.0.57 last Tuesday.

In one sentence for the exam: an IPAM program never gives one address twice, warns before a range is full, and still knows next year who had an address.

### The rooms

- **MDF** (main distribution frame): the main room. Here the lines of the provider arrive (**demarcation point**: up to here it is his responsibility).
- **IDF** (intermediate distribution frame): a small distribution room on each floor.
- Between them: fibre. From the IDF to the sockets: copper, at most **90 m** fixed plus 10 m of patch cables.
- **Copper ends at the patch panel, fibre at the fibre distribution panel.** The cable between the buildings has perhaps 24 fibres, each thinner than a hair. In a flat drawer of the rack, each one is melted (**spliced**) to a short piece with a plug. In front, there are couplings for **LC** or **SC** plugs. There you plug in the patch cable to the switch. So nobody ever touches the thin fibres. Caps on unused couplings: dust is the most frequent fault.
- **NOC** (network operations centre): the room, or the team, that watches the network day and night and takes the first alarms. The same for security is called **SOC**.

**Leave some fibres dark.** Do not use all of them at once. With 12 fibres, you have 6 links of two. Keep some free for broken ones and for later. And between buildings, lay **much more** than you need today, for example 24 for each building. The digging is expensive, not the glass. When the work is finished, demand labels, plans of the way, and a measured protocol for **every** fibre.

**Two ways to join two fibres:** the **fusion splice** melts them together with an electric arc. Best quality, but the device is expensive. The **mechanical splice** holds the two ends against each other in a small clamp. Quick, but more light is lost.

### The rack

- Width 19 inches. Height in **U** (units) of 4.45 cm. A usual rack has 42 U.
- **Heavy things below** (UPS, storage), patch panels and switches above.
- **Direction of air:** cold aisle in front, hot aisle behind. Switches exist with **port-side exhaust** (the air comes out where the cables are) and **port-side intake** (it goes in there). **All devices in a rack must blow in the same direction**, otherwise one breathes the hot air of the other. Order the right fans.
- Close empty units with **blanking panels**, so that hot air does not come back.
- **Cable management:** cable guides, Velcro instead of cable ties, colours by purpose, a **label at both ends**.
- **Lock** the rack.

**One screen for ten servers:** a **KVM switch** (keyboard, video, mouse) connects one keyboard, monitor and mouse with several servers. It has nothing to do with the data network, in spite of the word "switch". With *KVM over IP*, you do the same from a distance.

**The door of the room, and a power cut:** electric locks come in two kinds. **Fail-safe** opens without power: needed on escape routes, so that nobody is locked in during a fire. **Fail-secure** stays closed. If your locks get their power by PoE, think: what does the door do when the switch restarts? The fire rules decide first.

### Power, climate, fire

| Part | Task |
| --- | --- |
| **UPS** (uninterruptible power supply) | Battery for minutes: until the generator runs or everything is shut down properly |
| **Generator** | For hours and days. Test monthly, with load |
| **PDU** (power distribution unit) | The power strip in the rack, better ones measure and switch |
| **A and B feed** | Two separate circuits. Each device with two power supplies uses both |

**The UPS can speak.** With a network card, it sends a message (SNMP trap) "on battery" and later "battery low". Then the servers switch themselves off in the right order. But the **switch** between them must hang on the UPS, too, otherwise nobody hears the message.

**Volt, ampere, watt:** voltage (V) × current (A) = power (**W**). In Europe, a socket has **230 V**. In the USA **120 V**, in data centres there 208 or 240 V. Most power supplies take 100 to 240 V, but read the label, and look at the plug of the PDU.

*Example:* a rack takes 1840 W. At 230 V: 1840 / 230 = 8 A. At 120 V: 15.3 A. A circuit should carry at most **80 %** all the time: of 16 A, that is 12.8 A. And with A and B feeds: **each one alone** must be able to carry everything, so each normally carries at most 40 %.

**Why does a UPS have two numbers, VA and W?** VA is what it must deliver, W is what the devices really use. The relation is the **power factor**:

- W = VA × factor: 3000 VA × 0.9 = 2700 W.
- VA = W / factor: for 2400 W, you need 2400 / 0.9 = 2667 VA at least.

Devices with 2400 W on this UPS: 2400 / 2700 = 89 % load, almost full. How long it lasts depends on this and is in its table. **Never above 80 %.** Here: 2400 / 0.8 = 3000 W, so 3000 / 0.9 = 3333 VA. Buy the next bigger one.

**How long will it last?** Energy of the battery, times efficiency, divided by the load. A battery with 1000 Wh (watt-hours), 90 % efficiency, a load of 650 W: 1000 × 0.9 ÷ 650 = **1.38 hours**, about 83 minutes. Need more time? Lower the load, for example switch off PoE at less important ports during a power cut, or start a generator. Old batteries hold less, so test them.

**Heat:** all power becomes heat. The cooling must carry it away. In American plans: W × 3.41 = BTU per hour.

- **Temperature:** 18 to 27 °C at the intake. **Humidity:** about 40 to 60 %. Too dry: sparks (electrostatic discharge). Too wet: water in the devices.
- **Fire:** no water sprinklers over running devices, but gas (clean agent) or **pre-action** systems (the pipes are dry; water comes only if a smoke alarm **and** a sprinkler head in the heat both say so). For small fires with electricity: a CO2 extinguisher (class C in the USA). Smoke detectors.
- **Water sensor** on the floor. Never under a kitchen or a bathroom.

### Change management

```guess
? A change is planned from 22:00 to 23:00. At 22:50, it still does not work, "but I nearly have it". What do you do?
- Go on, it is nearly finished
+ Go back to the old state
! "Nearly" is the most expensive word in our job. If going back takes ten minutes, then 22:50 is the last moment. This was decided in the plan, while everybody was awake.
```

Most failures are made by ourselves: during changes. So a process, no matter how small:

1. **Request:** what, why, who asks for it?
2. **Effect and risk:** who will notice, what can go wrong?
3. **Plan:** the exact commands, in order.
4. **Test:** in a lab. (You have one now.) It shows you the commands and the logic. It does not show the limits of the real hardware: speed, full tables, cables, PoE, and faults of exactly this model.
5. **Way back (rollback):** the exact commands, **and at which time you use them**.
6. **Approval:** a second person, or the CAB (change advisory board).
7. **Maintenance window:** when it disturbs least. Announce it.
8. **Do it, check it** against a list that was written before.
9. **Document.**

**Emergency change:** a quick yes from the emergency group (**ECAB**) or the manager on duty, then the repair, then the full papers, at the latest the next day.

**Incident or problem?** An **incident** is "it does not work". The goal is that people can work again **quickly**, even with a workaround. A **problem** is the **cause** behind it. If the same incident comes for the third time, open a problem, link all tickets to it, and search until the cause is gone.

**22:00, but where?** Announce a window with date **and** time zone, best in UTC plus the local time of each site. UTC = local time minus the offset. Example: 22:00 at UTC-5 is 22 + 5 = 27, so **03:00 UTC the next day**. That is 04:00 at UTC+1, and 12:00 noon at UTC+9. Night in New York is lunch time in Tokyo. So look at all sites that are affected before you choose.

**The three kinds of changes:**

| Kind | Example | Who says yes? |
| --- | --- | --- |
| **Standard** | A new PC port, done a hundred times | Allowed once for always |
| **Normal** | New firewall rule set | Assessed and approved by the CAB (the group that decides about changes) |
| **Emergency** | The firewall is down | A small emergency group (**ECAB**) or the manager on duty, quickly. The full papers come afterwards |

**Change freeze:** in some weeks, for example before Christmas, a failure would cost most. Then no normal changes are allowed, only emergencies with a yes. Example: attackers already use a hole in your firewall. First a workaround at once. Then update the **standby** device, switch over, test, and update the other one.

**One calendar for all changes.** Tonight, one team updates the login server, and another one the firewall. Tomorrow, nobody can log in. Which of the two was it? With a common calendar, you see this before. Do one after the other, with a test between.

The most important trick on devices far away: **an automatic way back.** On Cisco:

```text
R1# reload in 10
R1# configure terminal
...
R1# reload cancel
```

"Restart in ten minutes." If you lock yourself out, the old **saved** configuration comes back. If all is well: `reload cancel`, and then `copy running-config startup-config`.

**Without a restart**, more elegant. First, once, tell the device where to keep old versions:

```text
R1(config)# archive
R1(config-archive)# path flash:backup
R1(config-archive)# write-memory
R1(config-archive)# time-period 1440
```

`path`: name of the files, a number is added. `write-memory`: a new copy at each saving. `time-period 1440`: and also every 1440 minutes, once a day. (With `path scp://backup@10.9.0.50/$h-$t` they go to a server: `$h` is the name of the device, `$t` the time.) `show archive` lists them. Then the change:

```text
R1# configure terminal revert timer 10
R1(config)# ... your changes ...
R1(config)# end
R1# configure confirm
```

If you do not type `configure confirm` within ten minutes, the device goes back by itself.

**Merge or replace?** `copy flash:old.cfg running-config` only **adds**: a wrong line that is not in the old file **stays**. `configure replace flash:old.cfg` makes the running configuration **exactly** like the file.

### Configurations

| Word | Meaning |
| --- | --- |
| **Running configuration** | What is active now, in RAM. Lost at power off |
| **Startup configuration** | Is loaded at the start |
| **Backup** | A copy **in another place**, automatically every night |
| **Baseline / golden configuration** | The model: how it **should** be |
| **Configuration drift** | The difference between should and is |

```text
R1# copy running-config startup-config
R1# copy running-config scp://backup@10.9.0.50/r1.cfg
R1# show archive config differences nvram:startup-config system:running-config
```

Save; copy to a server (SCP is encrypted, TFTP is not); show differences: `+` new, `-` missing. In the last line, `nvram:` is the memory that survives without power (startup), `system:` is what is active now (running). First comes the old file, then the new one.

**Who was it?** The log says `%SYS-5-CONFIG_I: Configured from console by maria on vty0 (10.1.50.23)`. So Maria left the configuration mode, at this time and from this address. **What** she typed does not stand there. For this, switch the command log on: `archive`, then `log config`, then `logging enable`. `show archive log config all` shows each command with its user.

The simplest system for all devices: every night a program gets all configurations and stores them in **Git**. (Git is a diary for text files. It keeps every version and says who changed what, and when. More on the page [Network automation](/networking/40-automation/).) The next morning you see: "SW7, line 214, changed yesterday at 16:40". Oxidized and RANCID do this. In the lab below, you do it yourself.

**Never store passwords in clear text** in this collection, and protect it: it is the map for a burglar.

### Life cycle

| | |
| --- | --- |
| **EOL** (end of life) | The manufacturer no longer sells it |
| **EOS** (end of support) | **No more repairs and security updates.** Replace before |
| **Firmware** | The software that is stored **in** the device and runs it |
| **Patch** | A small update that repairs a fault or a security hole. Test first, then a few, then all. Read the release notes |
| **Decommissioning** | Delete configuration and keys, remove it from monitoring, DNS and IPAM, take out the disk or destroy it |

**Old cables: do not simply pull them out.** First unplug the cable at the panel, and put a label on it. Wait some weeks. Somebody may miss it: the alarm, the lift, a door. If nobody calls, pull it out and correct the plan.

**Write the words out.** Makers use the short forms differently: at Cisco, *EoS* means end of **sale**, and the last day of help is called *LDoS* (last day of support). After it, there are no repairs, no spare parts and no answers.

Upgrade of an IOS device: check space (`show flash:`), copy the image with SCP, compare the **checksum** (`verify /md5 flash:FILE HASH`), save the configuration, `boot system flash:FILE`, restart in the window, `show version`.

**Licences** belong in the inventory, with an end date. A switch that stops routing on 1 January because a licence has ended is a popular New Year surprise.

**When the security licence of a firewall ends,** it usually goes on working. That is the dangerous part. The rules still count, but the updates stop: new attacks, new malware and new bad pages are no longer recognised. So let the monitoring watch the end date and the **age of the last update**.

### Access for administration

| | In-band | **Out-of-band** |
| --- | --- | --- |
| Way | Through the normal network | A separate one: management port, console server, LTE |
| If the network is down | You are locked out | You still get in |

- **Console:** cable directly at the device, 9600 baud, 8 data bits, no parity, 1 stop bit (8N1). Works without any address. A **console server** makes many consoles reachable over the network.
- **Jump box:** the only computer from which devices can be managed. With MFA and logs.
- **SSH, HTTPS, API** yes. Telnet and HTTP no.

**Test the emergency entrance every month,** up to the login prompt. It dies silently: the contract of the SIM card has ended, an account has expired, the console cable hangs in another device. Or it gets its power from the same socket as everything else.

**A small computer inside the server: BMC** (baseboard management controller; the makers call it iDRAC or iLO, and the old protocol is IPMI). It has its own network port and lives even if the server is switched off. You see the screen, press the power button and start from a file, as if you stood in front of it. So whoever gets in there owns the server. It belongs only into the management network behind the jump box. Change the default password, install its updates, and switch IPMI over the network off.

### When the building burns: recovery

| | Question | Example |
| --- | --- | --- |
| **RPO** (recovery point objective) | How much **data** may we lose? | Backup every 4 hours: RPO 4 h |
| **RTO** (recovery time objective) | How **long** may it take until it runs again? | 8 h |
| **MTTR** (mean time to repair) | How long does a repair take on average? | 3 h |
| **MTBF** (mean time between failures) | How long does it run on average between two failures? | 200,000 h |

**Where do these numbers come from?** From a **business impact analysis** (**BIA**). For each service, you ask: what happens to the company if it is gone for an hour, a day, a week? From the answers follow RPO, RTO and the order of the repair.

```mermaid
flowchart LR
  b["Last backup<br/>08:00"] -->|"RPO: lost data"| f["Failure<br/>11:30"]
  f -->|"RTO: time without service"| r["Works again<br/>17:00"]
```

Availability = MTBF / (MTBF + MTTR). With 1000 h and 1 h: 99.9 %.

> MTBF of 200,000 hours does not mean that a disk lives for 23 years. It means: of 200 disks, one fails about every 1000 hours.

**Recovery sites:**

| | There is | Ready after | Cost |
| --- | --- | --- | --- |
| **Cold site** | Room, power, cooling | Days to weeks | Low |
| **Warm site** | Plus devices, data not quite new | Hours to days | Medium |
| **Hot site** | Everything runs along, data current | Minutes | High |
| **Cloud** | Pay only when needed | Depends on preparation | Medium |

**3-2-1:** three copies, two different kinds of storage, one in another place (and one that nobody can delete over the network).

**Immutable** means: for a fixed time, **nobody** can change or delete this backup, not even an administrator. So an attacker who has stolen the administrator's password cannot destroy it.

**What does each backup contain?** Picture it: full backup on Sunday, crash on Thursday morning.

| Kind | Saves | On Thursday you need |
| --- | --- | --- |
| **Full** | Everything | The last full one. Big and slow to make |
| **Incremental** | Changes since the **last backup of any kind**. Small and quick | Sunday **and** Monday **and** Tuesday **and** Wednesday, in order. One is broken: everything after it is lost |
| **Differential** | Changes since the **last full** one. Grows every day | Sunday and Wednesday. Only two |

A **synthetic full** backup is put together on the backup server from the full one and the small ones, so the real servers are not disturbed.

The way over the night line becomes shorter with **compression** and **deduplication**: a block that is already there is not sent and stored again.

**Replication** is not a backup. It keeps a second system equal all the time, for a small RPO:

- **Synchronous:** a write counts only when **both** have it. Nothing is lost. But each write waits for the way there and back, so only over short distances (some milliseconds).
- **Asynchronous:** the copy follows a little later. Works over any distance, the last seconds can be lost.

The network needs enough bandwidth, and a way to send the users to the other place (DNS, BGP, load balancer). And it copies **every mistake**: a deleted table and encrypted files are gone in both places. So you still need backups.

**The way back is a change of its own (failback).** The main site is alive again, but its data are old. So: first copy the new data back while everything runs. Then stop the writing for a short time, copy the last rest, switch over, and test. Do this **by hand**. If it happens by itself, an unstable main site makes everything jump back and forth.

**Exercises:** in a **tabletop exercise**, everybody sits at a table and plays it through: "It is Monday, 9 o'clock, all is encrypted. What do you do? Who calls whom? Where is the phone list, if the server is dead?" In a **validation test**, you really switch over. **A backup that was never restored is only a hope.**

**Test copies in a cage.** If you start copies of real servers for a test, put them into an own VLAN or VRF **without** a route to the real network. Give them their own copy of DNS and directory, and reach them only by console. Otherwise there are suddenly two servers with the same address, and the copy sends real mails and bills. Check the cage **before** you start the first one.

**The saved configuration does not fit every device.** Another model has other port names, commands and licences. Keys, SNMPv3 users and the file `vlan.dat` are not in the text at all. So keep one equal device as a spare, or a contract that brings one in time. Or prepare a converted configuration, and test it.

**In which order do you switch everything on again?** Each thing needs the one above it:

1. Power, network, firewall.
2. The way to your backups.
3. Directory with DNS and time (without them, nobody can log in), DHCP.
4. Databases.
5. Applications.
6. At last, public DNS leads the customers back.

Keep this plan, the phone numbers, the passwords and the **keys of the backup** also offline. A password list on the dead server helps nobody.

## Worked example

**Change: "Move the default route of the office to the new provider."**

| Step | |
| --- | --- |
| Effect | All 180 people, up to 2 minutes without internet |
| Risk | Medium. VPN to the partner depends on our public address! |
| Preparation | Line tested with a laptop; new address told to the partner; DNS TTL lowered to 300 s two days before |
| Window | Thursday, 20:00 to 21:00, announced |
| Before | Backup; note `show ip route`, test list: web, mail, VPN, telephone |
| Commands | `ip route 0.0.0.0 0.0.0.0 198.51.100.1`, `no ip route 0.0.0.0 0.0.0.0 203.0.113.1` |
| Test | List from inside, and from outside with a mobile phone |
| **Way back** | The two lines in reverse. **Decision at 20:30**, no discussion |
| After | Save, plan and IPAM changed, monitoring adapted, old line cancelled only after two weeks |
| New public addresses? | A and AAAA records (lower the TTL days before), SPF, PTR at the **new** provider, port forwarding and access lists, the VPN partners at the other end, partners who allow only your old address, monitoring |

**The part that everybody forgets when the provider changes:** lists at **other** people. A partner allows only your old address in their firewall. The other end of a VPN has your old address as its neighbour. A cloud service accepts logins only from it. Collect these before, and tell them the new address and the day.

At 20:12 the telephone does not work: the new firewall blocks SIP. At 20:30 it is still not found. **Way back.** The next Thursday, with the right rule, it takes six minutes. This was **not** a failure: it was a good change.

## Demo lab

Your own small backup of configurations, with Git. In `learn/labs/networking`, with the routers of the OSPF lab.

1. `sudo ./15-ospf/setup.sh`
2. The place for the backups:

   ```text
   mkdir -p ~/config-backup && cd ~/config-backup && git init -q
   git config user.name "Lab"
   git config user.email lab@example.com
   cd - >/dev/null
   ```

   Git writes a name into every commit. Without these two lines, it refuses to save ("Please tell me who you are").

3. A script `~/save-configs.sh`:

   ```bash
   #!/usr/bin/env bash
   # Get the configuration of each router and store changes in Git
   set -euo pipefail
   labs=$HOME/learn/labs/networking
   cd "$HOME/config-backup"
   for r in r1 r2 r3 r4; do
     sudo "$labs/cli" "$r" -c 'show running-config' > "$r.cfg"
   done
   git add .
   if git diff --cached --quiet; then
     echo "No changes"
     exit 0
   fi
   git diff --cached --stat
   git commit -q -m "Backup $(date '+%F %H:%M')"
   ```

   | Part | Meaning |
   | --- | --- |
   | `git init` | Make this folder a repository |
   | `git add .` | **Prepare** all changes in this folder for the next commit |
   | `git diff --cached` | Compare what is **prepared** with the last commit. `--quiet`: print nothing, only answer yes or no to `if`. `--stat`: a short list |
   | `git commit -q -m TEXT` | Save it with this message, without much output |
   | `git log -p -1` | History: `-p` with the changes, `-1` only the last one |

   It gets the configurations of the four routers and prepares them. Is there no difference? Then it says so and stops. Otherwise it shows a list and saves. (Adapt the path and the names of the routers.)
4. Run it twice: `bash ~/save-configs.sh`. The second time: `No changes`.
5. **Now be the colleague** who "only quickly" changes something: `sudo ./cli r2 -c 'configure terminal' -c 'router ospf' -c 'passive-interface default'`.
6. Run the script again, then `git -C ~/config-backup log -p -1` (`-C`: work in that folder). Lines with `+` are new, with `-` gone. You see what, and when. (Who: from the log of the login server.)
7. **Way back:** which command do you need? Do it, then run the script again.

   <details>
   <summary>Answer</summary>

   ```bash
   sudo ./cli r2 -c 'configure terminal' -c 'router ospf' -c 'no passive-interface default'
   ```

   The next backup shows the line with `-`.

   </details>

8. `sudo ./15-ospf/teardown.sh`

**The file is there, but it has 0 bytes?** Then the script ran, but got nothing: the user has too few rights, `--More--` stops the output (`terminal length 0` helps), or the disk is full. So check the **size** and one known line of every backup, and raise an alarm for an empty one.

## Exercises

**Recall**

1. What is the difference between a physical and a logical diagram?
2. RPO and RTO: which one is about data?
3. What stands in an MDF, and what in an IDF?

**Apply**

4. MTBF 5000 h, MTTR 5 h. Availability?
5. The rack has 1900 W. Which UPS (VA, power factor 0.9), if it may be loaded at most 80 %?
6. Write the way back for: "VLAN 30 added on the trunk Gi0/1" (`switchport trunk allowed vlan add 30`).

**Troubleshoot**

7. After a power failure, a switch has its configuration of last year. Why?
8. A switch is always 15 degrees hotter than its neighbours. Air is free in front and behind. What do you check?
9. The document says port 7, the cable is in port 9. Which one do you correct?

**Design**

10. The boss says: "We may lose at most one hour of data and must work again after four hours." Which backup and which site?
11. Make a checklist for the last day of an old switch.
12. A branch 600 km away has nobody who knows about technology. How do you prepare for a faulty configuration?

<details>
<summary>Solutions</summary>

1. Devices, cables, places; networks, addresses, ways.
2. RPO.
3. MDF: lines of the provider, core. IDF: access switches of a floor.
4. 5000 / 5005 = 99.9 %.
5. 1900 / 0.8 = 2375 W; / 0.9 = 2639 VA, so the next size, 3000 VA.
6. `switchport trunk allowed vlan remove 30`. Never `switchport trunk allowed vlan 30`: this would delete all others.
7. The running configuration was never saved.
8. Direction of the fans: it draws the hot air of the others (port-side intake or exhaust).
9. First find out which one is wanted. Then make both equal, and ask how it happened.
10. Copy at least every hour in another place, warm site with prepared devices or cloud, and an exercise that proves the four hours.
11. No more traffic? Backup, delete configuration and keys, remove from monitoring, DNS, IPAM, RADIUS, contract; label; proof of disposal.
12. Out-of-band over LTE with a console server, `reload in` or commit with confirmation, a prepared second device.

</details>

## Break-fix scenario

Time limit: 15 minutes, on paper. This happened on Friday at 16:45. Find at least **six** mistakes.

> Ben wants to put a new VLAN on the core switch before the weekend. He has seen the command on the internet. He types `switchport trunk allowed vlan 77` on the trunk to floor 2. At once, floor 2 is dead. He was connected over floor 2 himself. He runs to the server room, but the key is with Tina, who has left. After an hour with a caretaker, he is at the console, but he does not know what the line looked like before. On Monday, he tells the others.

<details>
<summary>Solution</summary>

1. Friday afternoon, no maintenance window, nobody was told.
2. No plan, no test, no second person (`add` was missing).
3. No backup and no note of the state before.
4. No automatic way back (`reload in 10`).
5. Access only in-band, over the very line that he changed.
6. The key and nobody on call: no emergency plan.
7. No information during the failure, no document.

What the team learns from it: not "Ben is careless", but a process that would have stopped him.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The last backup was at 8, the failure at 11. What describes the three hours of lost data?
+ RPO
- RTO
- MTBF
! Recovery point: how far back do we fall?

? How long a service may be down at most is the ... Type the abbreviation.
~ rto
! Recovery time objective.

? A site with devices, but data must first be loaded. Which kind?
- Cold
+ Warm
- Hot
! Ready in hours to days.

? What is configuration drift?
- A wrong time
+ The real configuration differs from the wanted one
- A slow backup
! Compare automatically, every night.

? Which command on Cisco brings back the saved state, if you lock yourself out?
+ reload in 10, typed before the change
- copy running-config startup-config
- show archive
! And `reload cancel` when all is well.

? What is the biggest reason to replace a device at end of support?
- It becomes slower
+ There are no more security updates
- The colour changes
! EOS comes after the end of sale.

? The internal network is down, but you still reach the console server over LTE. What is this called?
- In-band
+ Out-of-band
- Split tunnel
! The second way for the emergency.

? Who comes together in a tabletop exercise?
+ All who play a role in an emergency, to play it through in words
- Only the technicians, to change disks
- The provider
! Cheap, and it always finds gaps.

? What is a demarcation point?
- The centre of the network
+ The border between the responsibility of the provider and yours
- The end of a VLAN
! Usually in the MDF.

? With what does each change plan end, if the test fails? Type the English word.
~ rollback
~ way back
~ roll back
! With exact commands, and a time for the decision.
```

## Common mistakes

- **"We will document it later."**
- **One big UPS and nobody has replaced the batteries for six years.** They live 3 to 5 years.
- **Backup of data, but not of configurations.**
- **Changes in a hurry,** because "it is only one line".
- **Blaming.** Then the next one hides his mistake.

## In production

- **Infrastructure as code** makes much of this automatic: Git is the document, the pull request (you ask a colleague to look at a change and to accept it) is the approval, `plan` is the test, the old version is the way back. See [automation](/networking/40-automation/).
- **Post-mortem:** after each big failure: timeline, causes, what went well, tasks with names and dates.
- **On-call:** rota, escalation, and alarms only for things that a person must do **now**.

## Oral questions

1. *How do you prepare a change on the core router?* Strong answer: effect, plan, test, way back with a time, approval, window, check, document. ([Change management](#change-management))
2. *Explain RPO and RTO with an example.* Strong answer: data and time, backup interval, price. ([Recovery](#when-the-building-burns-recovery))
3. *How do you notice that somebody has changed a configuration?* Strong answer: nightly copy, Git, difference, golden configuration, logs. ([Configurations](#configurations))
4. *You take over a network without documents. What do you do first?* Strong answer: save configurations, LLDP and CDP, IPAM, diagrams, contracts, risks. ([Which documents?](#which-documents))
5. *What do you look at when setting up a rack?* Strong answer: air direction, weight, two feeds, UPS load, labels. ([The rack](#the-rack))

## Cheat sheet

| Number | |
| --- | --- |
| 1 U | 4.45 cm |
| Copper fixed | 90 m + 10 m |
| UPS load | At most 80 % |
| Temperature, humidity | 18 to 27 °C, 40 to 60 % |
| Console | 9600 8N1 |
| Availability | MTBF / (MTBF + MTTR) |
| Backup | 3-2-1 |

| Short | Long |
| --- | --- |
| MDF, IDF | Main room, floor room |
| IPAM | Address management |
| EOL, EOS | No longer sold, no longer supported |
| SLA | What the provider promises |
| CAB | Group that approves changes |

## Primary sources

- [NIST SP 800-34: contingency planning](https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final), [NIST SP 800-128: configuration management](https://csrc.nist.gov/pubs/sp/800/128/upd1/final)
- [Cisco: configuration replace and rollback](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/config-mgmt/configuration/xe-16/config-mgmt-xe-16-book.html)
- [NetBox documentation](https://netboxlabs.com/docs/netbox/), [Oxidized](https://github.com/ytti/oxidized)
- [Google SRE book: post-mortem culture](https://sre.google/sre-book/postmortem-culture/)

```next
You know the boring habits that make a network wonderfully boring.
But they need time. 80 switches, on each one the same three lines, tonight. You begin with number 1. At number 34, you make a typing mistake, and you do not notice it. There must be a better way.
/networking/40-automation/ | Automation
```
