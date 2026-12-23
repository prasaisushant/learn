---
title: Cables, connectors and ports
description: Copper and fibre, plugs and transceivers, Power over Ethernet, speed and duplex, and how to find a bad cable from the counters.
sidebar:
  label: Cables and ports
  order: 5
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, ethtool. Cables, plugs and measuring tools cannot be tested in a virtual machine. These parts come from the standards and from the documentation of the makers.*

## Why this matters

Since the weekend, a database server is slow. Three engineers look at the database for a day. Then somebody reads one line on the switch: `100 Mb/s` instead of `10 Gb/s`, and 48 000 broken frames. A cleaner had pushed a cabinet against the cable.

Physical faults are the most boring ones, and so nobody looks. About every second real network problem in an office begins on layer 1.

## Objectives

After this page you can:

- choose the right copper cable for a speed and a distance
- tell single-mode and multimode fibre apart, and recognize the usual connectors
- match transceivers (SFP, QSFP) with fibre and speed
- calculate whether a switch has enough power for its phones and access points (PoE)
- explain speed, duplex and auto-negotiation, and what a duplex mismatch looks like
- read the counters of a port and say which layer 1 fault they show

## Prerequisites

- [Layers](/networking/02-layers/)

## Mental model

A cable is a pipe for bits. Three things can go wrong: the pipe is **cut** (no light on the port), it is **leaking** (some bits arrive broken), or the two ends have **different ideas** of how fast to pump (speed and duplex).

```mermaid
flowchart TD
  A{"Is there a link?<br/>(light, LOWER_UP)"} -->|no| B["Cable, plug, transceiver,<br/>port switched off"]
  A -->|yes| C{"Is the speed right?"}
  C -->|no| D["Damaged pair, old cable,<br/>fixed settings on one side"]
  C -->|yes| E{"Do error counters grow?"}
  E -->|yes| F["Bad cable, dirty fibre,<br/>duplex mismatch, interference"]
  E -->|no| G["Layer 1 is fine: go up"]
```

## In depth

### Copper: twisted pair

The normal network cable has eight thin wires, twisted in four pairs. Why twisted? A motor or a lamp next to the cable disturbs the signal. Each bit is sent as a **difference** between the two wires of a pair. The disturbance hits both wires equally, so the difference stays the same. The better the twist, the higher the possible speed.

| Category | Highest speed | Distance | Remark |
| --- | --- | --- | --- |
| **Cat 5** | 100 Mbit/s | 100 m | Old. Replace it |
| **Cat 5e** | 1 Gbit/s (also 2.5) | 100 m | Found in many buildings |
| **Cat 6** | 1 Gbit/s at 100 m, **10 Gbit/s only up to about 55 m** | | The usual choice for offices |
| **Cat 6a** | 10 Gbit/s | 100 m | Good for new buildings and access points |
| **Cat 7** | 10 Gbit/s | 100 m | Shielded. Not a standard of the American TIA, rare |
| **Cat 8** | 25 or 40 Gbit/s | 30 m | Between racks in data centres |

**100 metres** is the limit for copper in total: 90 m in the wall and 10 m for the short cables at both ends. Behind that, the signal is too weak. This loss over distance is called **attenuation**.

| Word | Meaning |
| --- | --- |
| **UTP** | Unshielded twisted pair. Cheap, light, normal in offices |
| **STP**, FTP | Shielded, with metal foil or mesh. For places with strong disturbance: factories, lifts, next to power cables. The shield must be earthed |
| **Plenum** | The jacket gives little and less poisonous smoke in a fire. Required in the space above ceilings and under floors where air for the building flows. Normal cable (PVC, "non-plenum") is forbidden there in many countries |
| **Direct burial** | With a jacket against water, for the ground outside |
| **Solid / stranded** | One thick wire per core, for the wall. Many thin ones, flexible, for patch cables |
| **Crosstalk** | One pair disturbs its neighbour. Typical cause: too much of the twist was opened at the plug |

### The plug: RJ45, T568A and T568B

The plug with eight contacts is called **RJ45** (more exactly 8P8C). The narrow one of telephones is **RJ11** (6 places, 2 or 4 wires used).

There are two standards for the order of the colours. Hold the plug with the contacts up and the cable towards you, and count from the left:

| Pin | T568A | T568B |
| --- | --- | --- |
| 1 | white/green | white/orange |
| 2 | green | orange |
| 3 | white/orange | white/green |
| 4 | blue | blue |
| 5 | white/blue | white/blue |
| 6 | orange | green |
| 7 | white/brown | white/brown |
| 8 | brown | brown |

Only orange and green are exchanged. It does not matter which one you use, but **both ends must be the same**.

- Same order at both ends: a **straight-through** cable. The normal one.
- A at one end and B at the other: a **crossover** cable. It connects the sending pins of one side with the receiving pins of the other. In the past, you needed it between two equal devices (switch to switch, PC to PC). Today, the ports do this themselves: **Auto-MDI-X**. With 1 Gbit/s it is part of the standard.
- **Rollover** cable: pins in reverse order (1 to 8). It is no network cable, but the **console cable** for the first setup of a switch or router. Newer devices have a USB console.

10 and 100 Mbit/s use only the pairs on pins 1-2 and 3-6. **1 Gbit/s needs all four pairs.** So a cable with one broken wire on pins 4, 5, 7 or 8 still works, but only with 100 Mbit/s. This explains many "slow" computers.

### Names of Ethernet standards

They look difficult, but they are built like this: `1000BASE-T` = speed in Mbit/s, "base band", and the medium.

| Name | IEEE | Speed | Medium |
| --- | --- | --- | --- |
| 10BASE-T | 802.3i | 10 Mbit/s | Copper |
| 100BASE-TX | 802.3u | 100 Mbit/s, "Fast Ethernet" | Copper, 2 pairs |
| 1000BASE-T | 802.3ab | 1 Gbit/s | Copper, 4 pairs |
| 1000BASE-SX / LX | 802.3z | 1 Gbit/s | Fibre: short / long |
| 2.5G / 5GBASE-T | 802.3bz | 2.5 and 5 Gbit/s | Copper from Cat 5e / Cat 6. Made for Wi-Fi access points |
| 10GBASE-T | 802.3an | 10 Gbit/s | Copper Cat 6a |
| 10GBASE-SR / LR | 802.3ae | 10 Gbit/s | Fibre: short range / long range |
| 25, 40, 100, 400G | several | | Mostly fibre, several lanes in parallel |

`T` is twisted pair. `S` is short, and `L` is long.

### Fibre: light in glass

A fibre is a glass thread, thinner than a hair in its core. A laser or a lamp sends light into it. Compared with copper:

| Better | Worse |
| --- | --- |
| Kilometres instead of 100 metres | Breaks when it is bent too sharply |
| Much more speed | More expensive devices, special tools |
| No electric disturbance, no lightning, safe between buildings | Dust on the plug stops the light |
| Hard to listen to secretly | No power for a phone through it |

There are two kinds, and **they do not fit together**:

| | **Multimode** (MMF) | **Single-mode** (SMF) |
| --- | --- | --- |
| Core | 50 (old: 62.5) micrometres | 9 micrometres |
| Light | Many paths at once, zigzag | One straight path |
| Distance | Up to about 300 to 550 m, less at high speed | 10, 40, 80 km and more |
| Light source | Cheap lamps and lasers, 850 nm | Lasers, 1310 and 1550 nm |
| Class | OM1, OM2 (orange), **OM3, OM4** (aqua), OM5 (lime green) | OS1, **OS2** (yellow) |
| Where | Inside one building or data centre | Between buildings and cities |

**In plain words:** multimode is a wide corridor. Many people walk through it at the same time and bump into the walls, so they arrive a bit one after the other. After some hundred metres, the groups mix. Single-mode is a corridor so narrow that everybody must walk straight in one line.

10 Gbit/s reaches about 300 m with OM3 and 400 m with OM4.

Most fibre links use **two** fibres: one to send (TX) and one to receive (RX). They must be crossed: TX of one side to RX of the other. If there is no light, exchange the two plugs first. This is the most frequent mistake.

| Connector | Looks like | Where |
| --- | --- | --- |
| **LC** | Small, with a clip like RJ45 | Standard today, fits SFP |
| **SC** | Square, push and pull | Older devices, home fibre |
| **ST** | Round, turn like a lamp | Old installations |
| **MPO / MTP** | Wide, with 8, 12 or more fibres | 40, 100 and 400 Gbit/s |

The end of a plug is polished: **UPC** (blue, straight) or **APC** (green, at an angle). Never connect green with blue.

**Signal level.** The power of the light is measured in **dBm**. 0 dBm is one milliwatt, and every 3 less is half of it. A typical receiver for 10 km works between about −1 and −14 dBm. −40 means "dark". Every plug costs about 0.3 to 0.5 dB, and every kilometre of single-mode about 0.2 to 0.4 dB. **Clean before you connect**, also a new cable.

### Coaxial cable and short copper

- **Coaxial cable** has one thick wire in the centre and a shield around it. It brings TV and internet over the TV network into the house. Connectors: **F-type** (screwed, TV and cable modem), **BNC** (turned, cameras and old Ethernet).
- **DAC** (direct attach copper): a short **twinaxial** cable with fixed SFP plugs at both ends, up to about 5 m (7 m at 10 Gbit/s). Cheap and fast, for the connection from server to switch in the same rack.
- **AOC** (active optical cable): the same idea with fibre inside, up to about 100 m.

### Transceivers: SFP and friends

A switch for fibre has empty slots. You put a small module into it, the **transceiver** (transmitter and receiver). So the same switch can use copper, short or long fibre.

| Form | Speed |
| --- | --- |
| **SFP** | 1 Gbit/s |
| **SFP+** | 10 Gbit/s |
| **SFP28** | 25 Gbit/s |
| **QSFP+** | 40 Gbit/s (Q is "quad", four lanes) |
| **QSFP28** | 100 Gbit/s |
| **QSFP-DD**, **OSFP** | 400 Gbit/s and more |

Both ends need the same speed and the same wavelength, and both must fit the fibre: `SR` for multimode, `LR` for single-mode. SFP and SFP+ look the same, so read the label. Some makers accept only their own modules. Then the port stays off with a message such as `unsupported transceiver`, and Cisco puts it into the state `err-disabled`.

**Fibre Channel** is not Ethernet. It is another network, for storage (SAN), with its own switches and its own modules that look like SFP.

### Power over Ethernet

Phones, cameras and access points hang on walls and ceilings where no socket is. **PoE** sends the power through the network cable. The switch first asks electrically whether the device wants power, so a normal laptop is not damaged.

| Standard | Name | Power at the switch | Arrives at the device | For |
| --- | --- | --- | --- | --- |
| **802.3af** | PoE, type 1 | 15.4 W | 12.95 W | Phones, simple cameras |
| **802.3at** | PoE+, type 2 | 30 W | 25.5 W | Access points, cameras with motors |
| **802.3bt** | PoE++, type 3 | 60 W | 51 W | Fast access points, screens |
| **802.3bt** | type 4 | 90 W (up to 100) | 71.3 W | Laptops, large displays |

The rest becomes heat in the cable.

**The power budget.** A switch with 24 PoE+ ports often cannot give 30 W to all of them. Its power supply may have only 370 W. Calculate: 370 ÷ 30 = 12 access points. The 13th stays dark, although its port is fine. On Cisco, `show power inline` shows the budget, what is used, and each port.

If the switch has no PoE, a **PoE injector** between switch and device adds the power.

### Speed, duplex and auto-negotiation

- **Half duplex:** only one side sends at a time. If both start together, the signals mix. This is a **collision**. Both wait a random time and try again. The method is called CSMA/CD.
- **Full duplex:** both send at the same time, on different pairs. **There are no collisions.** This is normal with switches, and 1 Gbit/s practically always uses it.

When you plug in a cable, both sides tell each other what they can do, and choose the best common way: **auto-negotiation**. Leave it on, on both sides.

**What if one side is set by hand?** Port A is fixed to "100 Mbit/s, full". It no longer negotiates. Port B wants to negotiate, hears nothing, and recognizes only the speed from the signal. The rule for this case is: then use **half** duplex. The result is a **duplex mismatch**:

- The full side sends whenever it wants. The half side sees this as a collision and stops in the middle of its frame.
- The half side counts **collisions** and **late collisions**. The full side counts **CRC errors** and **runts** (frames that are too short).
- Ping looks nearly normal, but large transfers are terribly slow.

The rule: **both automatic, or both fixed to the same values.** Never mix.

### Read the port on Linux

`ethtool` talks to the driver of the card. This is an Intel card (simulated) with a cable:

```console
$ sudo ethtool enp0s3
Settings for enp0s3:
	Supported ports: [ TP ]
	Supported link modes:   10baseT/Half 10baseT/Full
	                        100baseT/Half 100baseT/Full
	                        1000baseT/Full
	Supported pause frame use: Symmetric Receive-only
	Supports auto-negotiation: Yes
	Supported FEC modes: Not reported
	Advertised link modes:  10baseT/Half 10baseT/Full
	                        100baseT/Half 100baseT/Full
	                        1000baseT/Full
	Advertised pause frame use: Symmetric Receive-only
	Advertised auto-negotiation: Yes
	Advertised FEC modes: Not reported
	Link partner advertised link modes:  10baseT/Half 10baseT/Full
	                                     100baseT/Half 100baseT/Full
	                                     1000baseT/Half 1000baseT/Full
	Link partner advertised pause frame use: Symmetric
	Link partner advertised auto-negotiation: Yes
	Link partner advertised FEC modes: Not reported
	Speed: 1000Mb/s
	Duplex: Full
	Auto-negotiation: on
	Port: Twisted Pair
	PHYAD: 1
	Transceiver: internal
	MDI-X: off (auto)
	Supports Wake-on: d
	Wake-on: d
        Current message level: 0x00000007 (7)
	Link detected: yes
```

| Line | Meaning |
| --- | --- |
| `Supported ports: [ TP ]` | Twisted pair. Fibre would be `FIBRE` |
| `Supported link modes` | What the card can do |
| `Supported pause frame use` | Can it ask the other side to wait for a moment (flow control)? |
| `Supports auto-negotiation` | Can it negotiate? |
| `Supported FEC modes` | Error correction for very fast ports, from 25 Gbit/s |
| `Advertised ...` | What the card offers to the other side. If a speed is missing here, it is never used |
| `Link partner advertised ...` | **What the other end offers.** If 1000 is missing here, the reason is on the other side or in the cable |
| **`Speed`** | What was agreed |
| **`Duplex`** | `Full` or `Half` |
| **`Auto-negotiation`** | `on` or `off` |
| `Port`, `PHYAD`, `Transceiver` | Kind of the port, internal number of the chip for the signal, and where it sits |
| `MDI-X` | Are the pairs crossed? `off (auto)`: not now, and the card decides itself |
| `Supports Wake-on`, `Wake-on` | Can the card switch the computer on? `g` means by a "magic packet", `d` means disabled |
| `Current message level` | How much the driver writes into the log |
| **`Link detected`** | Is there a signal? |

```bash
sudo ethtool -s eth0 autoneg on                          # negotiate again
sudo ethtool -s eth0 speed 100 duplex full autoneg off   # fixed: only for a test
sudo ethtool -m eth0                                     # data of the fibre module, also the light level
sudo ethtool -p eth0 10                                  # let the light blink for 10 seconds: which card is it?
```

`-s` sets values, `-m` reads the module, and `-p` helps to find the port in the rack. (A virtual card has no module and no light, so we could not run the last two.)

### Read the counters

```console
$ on pc1 ip -s link show eth0
2: eth0@if2: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP mode DEFAULT group default qlen 1000
    link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff link-netns pc2
    RX:  bytes packets errors dropped  missed   mcast
           336       4      0       0       0       0
    TX:  bytes packets errors dropped carrier collsns
           336       4      0       0       0       0
```

`-s` means statistics. `RX` is received, and `TX` is sent (`mode DEFAULT` is about sleeping ports, and not important here).

| Counter | If it **grows** |
| --- | --- |
| `errors` | Frames arrive broken: cable, plug, module, duplex |
| `dropped` | They arrived, but the system did not want them or had no place |
| `missed` | The card was faster than the computer |
| `mcast` | Packets for groups. No error |
| `carrier` | The signal was lost while sending |
| `collsns` | Collisions: half duplex |

One value says nothing. A cable that was pulled out three years ago can leave old errors. **Look twice, one minute apart, and compare.** `ethtool -S eth0` shows many more counters, with names that depend on the card.

### Read the counters on a Cisco switch

This is the typical form of `show interfaces` (shortened, values as an example):

```text
GigabitEthernet1/0/5 is up, line protocol is up (connected)
  Full-duplex, 1000Mb/s, media type is 10/100/1000BaseTX
  5 minute input rate 2000 bits/sec, 3 packets/sec
     0 runts, 0 giants, 0 throttles
     1532 input errors, 1532 CRC, 0 frame, 0 overrun, 0 ignored
     0 output errors, 0 collisions, 1 interface resets
     0 late collision, 0 deferred
```

| Counter | Meaning | Typical cause |
| --- | --- | --- |
| **CRC** | The checksum of the frame is wrong: a bit was changed on the way | Bad cable, plug, disturbance, duplex |
| **Runts** | Frames under 64 bytes | Collisions, broken card |
| **Giants** | Frames that are too long | The other side sends jumbo frames, see [MTU](/networking/19-tcp-performance/) |
| **Input errors** | The sum of all receiving errors | |
| **Collisions** | Normal only with half duplex | |
| **Late collision** | A collision after the first 64 bytes. **Never normal** | Duplex mismatch, cable too long |
| **Output drops** | No more room to wait: too much traffic for this port | A bottleneck, not a cable |
| **Interface resets** | How often the port started again | A loose cable |

The first line has two parts: `is up` is layer 1, and `line protocol is up` is layer 2.

| Status | Meaning |
| --- | --- |
| `up, line protocol is up` | Works |
| `down, line protocol is down` | No signal: cable, other side is off |
| `administratively down` | Somebody switched it off with `shutdown`. `no shutdown` helps |
| `up, line protocol is down` | A signal, but both sides do not understand each other |
| `down (err-disabled)` | The switch turned the port off as a protection. Find out why, then `shutdown` and `no shutdown` |

`show interfaces status` is the short form for all ports: name, status, VLAN, duplex, speed. `a-full` and `a-1000` mean "negotiated automatically".

**Port flapping** means that a port goes up and down again and again. It is nearly always a loose plug, a bad cable or module, or too little PoE.

### Tools

| Tool | For |
| --- | --- |
| **Cable stripper** | Removes the jacket |
| **Crimper** | Presses an RJ45 plug onto the cable |
| **Punch-down tool** | Presses the wires into a patch panel or a wall socket |
| **Cable tester** | Checks all eight wires: connected, in the right order, no short. Better ones (certifiers) measure whether Cat 6a is reached |
| **Toner and probe** | Puts a tone on a cable. The probe beeps next to the same cable at the other end of the building |
| **Loopback plug** | Connects sending with receiving of the same port, to test the port alone |
| **TDR / OTDR** | Sends a pulse into copper / fibre, and calculates from the echo **after how many metres** the cable is broken |
| **Visual fault locator** | A red laser. It shines out where the fibre is broken |
| **Power meter** | Measures the light level in dBm |
| **Network tap** | A box in the cable that copies all traffic for a capture |

In the building, cables from the rooms end on a **patch panel** in a cabinet. A short **patch cable** leads from there to the switch. So you can change a connection without touching the cable in the wall. Label both ends.

## Worked example

**Problem:** a user copies files with only 11 MB/s. The cable, the card and the switch can do 1 Gbit/s.

1. 11 MB/s × 8 = 88 Mbit/s. This is suspiciously near to **100 Mbit/s**. The number itself is the hint.
2. `sudo ethtool eth0` shows `Speed: 100Mb/s`, `Duplex: Full`, and auto-negotiation `on`.
3. The card offers 1000 (`Advertised link modes`). So why not 1000? Either the other side does not offer it, or the cable cannot carry it.
4. The port of the switch is a gigabit port. So it is the cable. 100 Mbit/s needs two pairs, and 1000 needs four. One of the wires 4, 5, 7 or 8 is broken.
5. A new patch cable at the desk: no change. A new one in the cabinet: `Speed: 1000Mb/s`.
6. Throw the bad cable away **at once**. Otherwise a kind colleague puts it back into the box with the good ones.

## Demo lab

Two computers and one virtual cable. We cannot break glass here, but we can pull the cable, and we can damage bits on purpose.

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

1. `sudo ./05-cables-and-ports/setup.sh`
2. `on pc1 ethtool eth0`. A virtual cable reports `Speed: 10000Mb/s`, `Duplex: Full` and `Link detected: yes`. The speed is invented, because there is no real card.
3. **Pull the cable** at the other end, and look at `pc1`:

   ```console
   $ on pc2 ip link set eth0 down
   $ on pc1 ip link show eth0
   2: eth0@if2: <NO-CARRIER,BROADCAST,MULTICAST,UP> mtu 1500 qdisc noqueue state DOWN mode DEFAULT group default qlen 1000
       link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff link-netns pc2
   ```

   `UP` in the brackets is your wish: the port is switched on. `NO-CARRIER` is the reality: no signal. `LOWER_UP` is gone. Remember this pattern. It means "look at the cable, not at the settings". Put it back in: `on pc2 ip link set eth0 up`
4. **A bad cable.** This command damages 10% of all packets that `pc1` sends. `tc` controls how packets leave a card, and `netem` imitates bad lines:

   ```bash
   on pc1 tc qdisc add dev eth0 root netem corrupt 10%
   on pc1 ping -q -i 0.2 -c 50 10.5.0.2
   ```

   (`-q` shows only the summary, and `-i 0.2` sends five per second.) Expected: a loss of about 10%, and all other times normal. The receiver throws a packet away when its checksum is wrong. It does not tell anybody.
5. See what the receiver counted: `on pc2 nstat -az IcmpInCsumErrors` (`-a` shows the value since the start, `-z` also when it is 0). "Csum" is checksum.
6. `on pc1 tc qdisc del dev eth0 root` repairs the cable.
7. `sudo ./05-cables-and-ports/teardown.sh`

## Exercises

**Recall**

1. How far may a copper cable be, and what is the limit of Cat 6 with 10 Gbit/s?
2. Which fibre is yellow, and which one is aqua?
3. What does a duplex mismatch show on the half side and on the full side?

**Apply**

4. You need 10 Gbit/s between two buildings, 600 m apart. Which fibre, which kind of module, which connector?
5. A switch has a PoE budget of 740 W. 20 access points need 25.5 W at the device (30 W at the switch) and 30 phones need class 802.3af at full power (15.4 W). Is it enough?
6. A cable has T568A at one end and T568B at the other. What is it called, and does it work between a PC and a modern switch?

**Troubleshoot**

7. A new fibre link stays dark. Name three things to check, in the order of the least work.
8. `show interfaces` shows many **output drops**, and no CRC errors. Do you change the cable?
9. An access point restarts whenever many people are in the room. The cable is fine. What do you suspect?

**Design**

10. An office with 60 desks is renovated. Which cable goes into the wall, and how many sockets per desk?
11. In a factory with large motors, connections drop. Compare two solutions.
12. How do you connect 20 servers with 25 Gbit/s to the switch in the same rack? And to a switch 60 m away?

<details>
<summary>Solutions</summary>

1. 100 m. Cat 6 carries 10 Gbit/s only up to about 55 m.
2. Yellow is single-mode, aqua is multimode OM3 or OM4.
3. Half: collisions and late collisions. Full: CRC errors and runts.
4. Single-mode (OS2), modules of the type LR (10 km) at both ends, LC connectors.
5. 20 × 30 + 30 × 15.4 = 600 + 462 = 1062 W. No. Two switches, a larger power supply, or devices that need less.
6. A crossover cable. Yes, Auto-MDI-X corrects it.
7. Exchange the two fibres (TX and RX) at one end. Clean the plugs. Check that both modules have the same type and fit the fibre. Then measure the light.
8. No. Output drops mean that more traffic wants to leave than the port can send. Look for the traffic, or use a faster port.
9. Power. With many users it needs more, and the switch gives it only 802.3af or has no budget left. Look at `show power inline`.
10. Cat 6a, because the cable stays for 20 years and 10 Gbit/s is possible over the full distance. Two sockets per desk, plus sockets in the ceiling for access points.
11. Shielded cable (STP) with proper earth is cheaper. Fibre cannot be disturbed by electricity at all, and is the safe solution, but it needs modules or converters.
12. In the rack: DAC cables, cheap and enough up to some metres. 60 m: fibre OM4 with SFP28 SR modules, or an AOC.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./05-cables-and-ports/break.sh`.

**What the user reports:** "The connection from pc1 to pc2 (10.5.0.2) is slow and unreliable. Small things sometimes work, large ones hardly ever."

There are two faults. Useful: a ping with a summary, a ping with a large packet (`on pc1 ping -c 2 -s 1450 10.5.0.2`, where `-s` is the size of the content), `on NODE ip link show eth0`, and `on NODE tc qdisc show dev eth0`.

<details>
<summary>Solution</summary>

1. `on pc1 ping -q -i 0.2 -c 50 10.5.0.2` shows about 15% loss. `on pc2 nstat -az IcmpInCsumErrors` grows: packets arrive damaged. `on pc1 tc qdisc show dev eth0` shows `netem ... corrupt 15%`, our "bad cable". "Change" it: `on pc1 tc qdisc del dev eth0 root`.
2. Small pings are perfect now, but `ping -s 1450` gets no answer at all. `on pc1 ip link show eth0` says `mtu 1500`, and `on pc2 ip link show eth0` says `mtu 1400`. The packet of 1478 bytes is too large for `pc2`, which throws it away and counts it as `dropped`. Both ends of a cable need the same MTU: `on pc2 ip link set eth0 mtu 1500`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How long may a copper connection with twisted pair be, in metres? Type the number.
= 100
! 90 m in the wall and 10 m of patch cable.

? A PC reaches only 100 Mbit/s on a gigabit switch. What is the most likely cause?
+ One of the four pairs of the cable is broken
- The IP address is wrong
- The switch needs PoE
! 100 Mbit/s needs two pairs, 1 Gbit/s needs four.

? Which fibre do you use for 10 km?
- Multimode OM4
+ Single-mode OS2
- Both work
! Multimode ends after some hundred metres.

? Which connector is usual on SFP modules?
- BNC
- ST
+ LC
! Small, with a clip.

? Late collisions grow on one side and CRC errors on the other. Type the two words for this fault.
~ duplex mismatch
! One side is full, and the other is half.

? What is the maximum power at the switch port with 802.3at (PoE+), in watts? Type the number.
= 30
! 25.5 W arrive at the device.

? A port shows `administratively down`. What do you do?
- Change the cable
+ `no shutdown`
- Restart the switch
! Somebody switched it off by command.

? Which cable is made for 25 Gbit/s between a server and a switch in the same rack, without separate modules?
+ DAC
- Cat 6
- Coaxial cable with BNC
! A short twinaxial cable with fixed plugs.

? What must a cable in the air space above a ceiling often be?
- Shielded
+ Plenum-rated
- Yellow
! Because of smoke in a fire.

? `ip link` shows `NO-CARRIER` and `UP`. What does it mean?
- The card is switched off
+ The card is switched on, but there is no signal
- The address is missing
! Look at the cable and at the other end.
```

## Common mistakes

- **Setting speed and duplex by hand on one side only.**
- **Looking at a counter once.** Only growth counts.
- **Touching or not cleaning the end of a fibre.**
- **Mixing multimode modules with single-mode fibre.** Sometimes it works for a few metres, and fails next month.
- **Buying a PoE switch by the number of ports,** without the power budget.
- **Looking into a fibre.** The laser is invisible and can hurt your eye.

## In production

- **Data centre:** servers have two cards with cables to two switches. Monitoring watches CRC errors and light levels, because a module usually gets weak before it dies.
- **Cloud:** layer 1 belongs to the provider. For a dedicated line (AWS Direct Connect, Azure ExpressRoute, Google Cloud Interconnect), you still order fibre with an exact type, for example single-mode with 10GBASE-LR.
- **Virtual machines** show invented speeds. Do not trust `ethtool` there.

## Oral questions

1. *A link has CRC errors. What do you do?* Strong answer: check that they grow, compare both sides, duplex, change patch cable, module, port, one at a time. ([Counters](#read-the-counters-on-a-cisco-switch))
2. *Explain a duplex mismatch.* Strong answer: one side fixed, the other falls back to half, the pattern of the counters, the rule. ([Speed and duplex](#speed-duplex-and-auto-negotiation))
3. *Single-mode or multimode?* Strong answer: core, distance, light source, colour, cost of modules. ([Fibre](#fibre-light-in-glass))
4. *Your 13th access point does not start. Why?* Strong answer: power budget, standard, `show power inline`, injector or larger supply. ([PoE](#power-over-ethernet))
5. *How do you find a broken cable between two floors?* Strong answer: lights, tester, toner, TDR with the distance, spare cable, label. ([Tools](#tools))

## Cheat sheet

| Fact | Value |
| --- | --- |
| Copper | 100 m; Cat 5e 1G, Cat 6 10G to 55 m, Cat 6a 10G, Cat 8 40G to 30 m |
| T568A to B | Orange and green exchanged |
| Fibre | Yellow OS2 single-mode, aqua OM3/OM4 multimode |
| Modules | SFP 1G, SFP+ 10G, SFP28 25G, QSFP+ 40G, QSFP28 100G |
| PoE | af 15.4 W, at 30 W, bt 60 / 90 W |

| Task | Command |
| --- | --- |
| Link and speed | `sudo ethtool eth0` |
| Counters | `ip -s link show eth0`, `sudo ethtool -S eth0` |
| Fibre module | `sudo ethtool -m eth0` |
| All ports on Cisco | `show interfaces status`, `show interfaces counters errors` |
| PoE on Cisco | `show power inline` |

## Primary sources

- IEEE 802.3: Ethernet, with af, at and bt for PoE. Overview: [Ethernet Alliance on 802.3bt](https://ethernetalliance.org/wp-content/uploads/2018/04/WP_EA_Overview8023bt_FINAL.pdf)
- ANSI/TIA-568: cabling and the two pin orders
- [`ethtool(8)`](https://man7.org/linux/man-pages/man8/ethtool.8.html), [`tc-netem(8)`](https://man7.org/linux/man-pages/man8/tc-netem.8.html)
- [Linux kernel: interface statistics](https://docs.kernel.org/networking/statistics.html)
- [Cisco: troubleshoot switch port and interface problems](https://www.cisco.com/c/en/us/support/docs/switches/catalyst-6500-series-switches/12027-53.html)
