---
title: Cables, connectors and ports
description: Copper and fibre, plugs and transceivers, Power over Ethernet, speed and duplex, and how to find a bad cable from the counters.
sidebar:
  label: Cables and ports
  order: 3
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, ethtool. Cables, plugs and measuring tools cannot be tested in a virtual machine. These parts come from the standards and from the documentation of the makers.*

```story
The new computer in Mira's office is "so slow". She has already paid somebody to install Windows again. No change.
You look at the back of the computer. The little lamp at the cable socket is orange instead of green. You exchange one cable for two euros, and the computer is ten times faster.
How could a cable be **half** broken?
```

```guess
? A network cable has eight thin wires. One of them breaks. What happens?
- Nothing works any more
+ Often it still works, but only with a tenth of the speed
- The computer catches fire
! For 100 Mbit/s, four wires are enough. For 1000 Mbit/s, all eight are needed. If one of the other four breaks, the two sides silently agree on the lower speed. Nobody gets an error message. (If one of the first four breaks, there is usually no connection at all.)
```

## The basics first

### What is inside a cable?

Take an old network cable and cut it open. (Really, do it once.) You will find eight thin wires in four colours: orange, green, blue, brown. Each colour comes as a **pair**, and the two wires of a pair are **twisted** around each other.

```scene
title One cable, four pairs, eight wires
c cable 0,0.7 "Cable"
o cable 60,0 "Orange pair" "" orange
g cable 60,0.55 "Green pair" "" green
b cable 60,1.1 "Blue pair" "" blue
w cable 60,1.65 "Brown pair" "" gray
c -- o
c -- g
c -- b
c -- w
```

The plug at the end has eight small gold contacts, one for each wire. It is called **RJ45**. It looks like a telephone plug, only wider.

### Three kinds of ways

```cards
cable | Copper | Electricity in wires. Cheap and simple. Up to **100 metres**. This is the cable at your desk.
fibre | Fibre | Light in glass. **Kilometres**, and very fast. For connections between buildings and cities.
ap | Radio | Wi-Fi. No cable at all. It has [its own page](/networking/08-wifi/).
```

**The 100 metres are important.** Behind that, the signal in copper is too weak. If the storage room is 140 metres away, a longer copper cable is not the solution. Fibre is.

### How fast is it?

On each cable is printed a name such as **Cat 5e** or **Cat 6**. "Cat" means category, and a higher number means "good for higher speed":

```bars
title The highest speed over 100 metres
Cat 5 (old) | 3 | 0.1 Gbit/s | red
Cat 5e | 12 | 1 Gbit/s | orange
Cat 6 | 12 | 1 Gbit/s (10 over 55 m) | blue
Cat 6a | 100 | 10 Gbit/s | green
```

For the Blue Cup, Cat 6 is a good choice.

**And very old telephone cable (Cat 3)?** It is made for signals up to 16 MHz. For Ethernet, it is good for only **10 Mbit/s** (10BASE-T). If more is needed, lay Cat 6, or use another way: Wi-Fi, or MoCA over the TV cable.

### The two lamps

At nearly every socket for a network cable are one or two small lamps. They are the first thing that you look at:

| Lamp | Meaning |
| --- | --- |
| Off | No connection. Cable, plug or the other device |
| On | The two sides hear each other. This is called **link** |
| Blinks | Data is moving |
| Another colour (often orange instead of green) | A lower speed. It depends on the maker |

```guess
? The lamp is off. You exchange the cable, and it is still off. What do you try next?
- Restart the website
+ Plug the cable into another socket of the switch
- Change the IP address
! One change at a time: first the cable, then the socket, then the device. An IP address cannot switch on a lamp, because it lives two floors higher.
```

### Both sides must agree

When you plug in a cable, the two devices talk for a moment: "I can do 1000." "I can do 1000 too." "Good, then 1000." This is called **auto-negotiation**. You do not have to do anything. It becomes a problem only when somebody sets one side by hand. The details are below.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [IPv4 addresses](/networking/03-ipv4-addresses/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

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

```boxes
title Why two wires for one signal? A lamp disturbs both, and the difference stays
row you send
seg wire A: 5 | | blue
seg wire B: 0 | | green
seg difference 5 | the signal | purple
row a lamp disturbs
seg + 1 | | red
seg + 1 | | red
seg = no change | | gray
row it arrives
seg wire A: 6 | | blue
seg wire B: 1 | | green
seg difference 5 | still the same! | purple
```

The normal network cable has eight thin wires, twisted in four pairs. Why twisted? A motor or a lamp next to the cable disturbs the signal. Each bit is sent as a **difference** between the two wires of a pair. Because they are twisted, both wires pick up the **same** disturbance, so the difference stays the same. The four pairs are also twisted with **different** lengths of twist, so that two neighbouring pairs never lie in step. This reduces the crosstalk between them. The better the twist, the higher the possible speed.

| Category | Highest speed | Distance | Remark |
| --- | --- | --- | --- |
| **Cat 5** | 100 Mbit/s | 100 m | Old. Replace it |
| **Cat 5e** | 1 Gbit/s (also 2.5) | 100 m | Found in many buildings |
| **Cat 6** | 1 Gbit/s at 100 m, **10 Gbit/s only up to about 55 m** | | The usual choice for offices |
| **Cat 6a** | 10 Gbit/s | 100 m | Good for new buildings and access points |
| **Cat 7** | 10 Gbit/s | 100 m | Shielded. Not a standard of the American TIA, rare |
| **Cat 8** | 25 or 40 Gbit/s | 30 m | Between racks in data centres |

**100 metres** is the limit for copper in total: 90 m in the wall and 10 m for the short cables at both ends. Behind that, the signal is too weak. This loss over distance is called **attenuation**.

The signal gets weaker for three reasons: a longer cable, a thinner wire, and a **higher frequency**. More speed needs higher frequencies. So a cable that is good for 1 Gbit/s over 100 m may be too long for 10.

**The weakest part decides.** Cable, socket, **patch panel** (the strip in the cabinet where the cables from the rooms end) and **patch cord** (the short cable from there to the switch) make one chain. A fine Cat 6A cable on an old Cat 5e panel is a Cat 5e line. So buy and check **all** parts in the same category.

**Do not lengthen a cable in the wall with a coupler** (a small box with two RJ45 sockets). It adds contacts that become loose or corrode, the pairs are untwisted there, and after two years nobody remembers where it is. Lay one unbroken cable from the panel to the socket.

| Word | Meaning |
| --- | --- |
| **UTP** | Unshielded twisted pair. Cheap, light, normal in offices |
| **STP**, FTP | Shielded, with metal foil or mesh. For places with strong disturbance: factories, lifts, next to power cables. The shield must be earthed |
| **Plenum** | The jacket gives little and less poisonous smoke in a fire. Required in the space above ceilings and under floors where air for the building flows. Normal cable (PVC, "non-plenum") is forbidden there in many countries |
| **Riser** (CMR) | A jacket that stops a fire from climbing from floor to floor. The minimum for vertical shafts without moving air. The order from strict to normal: plenum (CMP), riser (CMR), general purpose (CM). The stricter one may always replace the other, never the opposite |
| **Direct burial** | With a jacket against water, for the ground outside |
| **LSZH** or **LSOH** (low smoke, zero halogen) | In a fire, the jacket gives little smoke and no poisonous halogen gas. For trains, tunnels, ships and public buildings |
| **Solid / stranded** | Solid: one thick wire per core. Less loss, so for long fixed cables in the wall. Stranded: many thin ones, flexible, but more loss, so only for short patch cables |
| **Crosstalk** | One pair disturbs its neighbour. Typical cause: too much of the twist was opened at the plug |
| **Alien crosstalk** | Two neighbouring *cables* disturb each other. It limits 10 Gbit/s over copper. Cat 6A keeps more distance or has a shield, and bundles should not be tied too tightly |

**Why does alien crosstalk hurt 10 Gbit/s and hardly 1 Gbit/s?** 10 Gbit/s uses much higher frequencies (a Cat 6A cable is tested up to 500 MHz, 1 Gbit/s stays under about 100 MHz), and the signal has little reserve. The chip in the card can calculate away the disturbance of its **own** four pairs, because it knows what it sends there. It knows nothing about the neighbour cable.

**Lay it gently.** Do not bend a copper cable tighter than about **4 times** its thickness, and fibre not tighter than about 10 times. A sharp bend moves the pairs apart: loss and reflections. Keep away from power cables, and if you must cross one, cross at a right angle.

**Leave some spare cable:** a wide, loose loop (**service loop**) behind the panel and at the socket. Then a broken plug can be made again, or a socket moved, without a new cable. Never roll it up tightly.

**Cables across the floor** make people fall. Use a cable cover, a ramp or tape, or lead them overhead.

### The plug: RJ45, T568A and T568B

The plug with eight contacts is called **RJ45** (more exactly 8P8C). The narrow one of telephones is **RJ11** (6 places, 2 or 4 wires used).

**The small clip matters.** It holds the plug in the socket. If it is broken, the plug slides out a little, and the link comes and goes. Take a new cord, or put on a new plug.

**An RJ11 plug fits into an RJ45 socket, but do not do it.** No network link comes up with it: it has only 2 or 4 wires in the middle, but Ethernet needs the pairs 1-2 and 3-6. And it can bend the outer contacts 1 and 8. An old telephone line also rings with a voltage that can damage a network port.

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

  Which devices are "equal"? It depends on the pins on which they send:

  | Sends on pins 1 and 2 | Sends on pins 3 and 6 |
  | --- | --- |
  | PC, server, router, access point | Switch, hub |

  Two devices from the **same** column needed a **crossover** cable (PC to PC, switch to switch, router to router, and also PC to router). From **different** columns: a **straight-through** cable (PC to switch, router to switch).
- **Rollover** cable: pins in reverse order (1 to 8). It is no network cable, but the **console cable** for the first setup of a switch or router. Newer devices have a USB console.

10 and 100 Mbit/s use only the pairs on pins 1-2 and 3-6. **1 Gbit/s needs all four pairs.** So a cable with one broken wire on pins 4, 5, 7 or 8 still works, but only with 100 Mbit/s. This explains many "slow" computers. With 1 Gbit/s, each pair even sends in both directions at the same time.

**A nasty fault: the split pair.** All pins are connected one to one, but the pins 3 and 6 use wires from two *different* twisted pairs. A simple tester says "good", because the current flows. But the twist does not help, so there is much crosstalk. You need a tester that also measures crosstalk: a certifier, or a better wiremap tester that can show "split pair". Follow the colours of T568A or B, and it does not happen.

**Two more faults that sound alike:** a **reversed pair** means that the two wires of **one** pair are exchanged. A **crossed** (transposed) pair means that **two whole pairs** are exchanged, for example when one end is T568A and the other T568B.

### Names of Ethernet standards

They look difficult, but they are built like this: `1000BASE-T` = speed in Mbit/s, "base band", and the medium. ("Base band" means that the signal uses the whole cable for itself. A `G` after the number means Gbit/s.)

| Name | IEEE | Speed | Medium |
| --- | --- | --- | --- |
| 10BASE-T | 802.3i | 10 Mbit/s | Copper |
| 100BASE-TX | 802.3u | 100 Mbit/s, "Fast Ethernet" | Copper, 2 pairs |
| 1000BASE-T | 802.3ab | 1 Gbit/s | Copper, 4 pairs |
| 1000BASE-SX / LX | 802.3z | 1 Gbit/s | Fibre: short / long |
| 2.5G / 5GBASE-T | 802.3bz | 2.5 and 5 Gbit/s | Copper from Cat 5e / Cat 6. Made for Wi-Fi access points. Such ports take the highest speed that the cable allows, and fall back to 2.5 or 1 Gbit/s on a bad one |
| 10GBASE-T | 802.3an | 10 Gbit/s | Copper Cat 6a |
| 10GBASE-SR / LR | 802.3ae | 10 Gbit/s | Fibre: **SR** = short wavelength (850 nm), multimode, 300 to 400 m. **LR** = long wavelength (1310 nm), single-mode, 10 km |
| 10GBASE-ER | 802.3ae | 10 Gbit/s | Extended range: single-mode, 1550 nm, 40 km |
| 25, 40, 100, 400G | several | | Mostly fibre, several lanes in parallel |

`T` is twisted pair. `S` is short, and `L` is long.

**Which cable for which speed, at 100 m?** 2.5 Gbit/s runs on **Cat 5e**, 5 Gbit/s on **Cat 6**, and 10 Gbit/s on **Cat 6a**.

**10 Gbit/s copper as a small module** (SFP+ with an RJ45 socket) reaches usually only about **30 m**, because the slot gives little power. A port that is built in reaches 100 m.

**The letters for fibre are about the light, not about metres.** The `S` in SX and SR stands for **short wavelength** (850 nm). The `L` in LX and LR stands for **long wavelength** (1310 nm). Long wavelength on single-mode fibre also reaches further, 5 to 10 km with 1000BASE-LX. So "short" and "long" fit both, but the name means the light. Many data sheets also read SR and LR as "short reach" and "long reach".

### Fibre: light in glass

```fact
A fibre has a core that is thinner than a hair, and it carries the calls of a whole city.
Never look into the end of a fibre. The light is invisible, and it can still damage your eye.
```

A fibre is a glass thread, thinner than a hair in its core. A laser or a lamp sends light into it. Compared with copper:

| Better | Worse |
| --- | --- |
| Kilometres instead of 100 metres | Breaks when it is bent too sharply. Even without a break, light leaks out in a tight bend, and the signal gets weaker |
| Much more speed | More expensive devices, special tools |
| No electric disturbance, no lightning, safe between buildings. (Two buildings can have a different electric ground. Then a current flows through a copper cable) | Dust on the plug stops the light |
| Hard to listen to secretly | No power for a phone through it |

**If copper must go outside,** lightning nearby can send a high voltage through the cable into the switch. Put a **surge protector** for Ethernet where the cable enters the building, and connect it to the ground of the building. Fibre does not have this problem.

**An access point outside** needs more than this. A housing against water and dust (class IP67 for example), and made for heat and frost. A cable whose jacket stands sun and water. Tight connectors. And a **drip loop**: let the cable hang down in an arc before it enters the wall, so that the rain drips off and does not run inside.

**Light can be tapped, too.** If somebody bends a fibre sharply, a little light comes out. If **all** links in one cable suddenly lose some dB, something has happened to it: damage, work on the cable, or a tap. Find the place with an OTDR, look at it, and encrypt important lines.

There are two kinds, and **they do not fit together**:

| | **Multimode** (MMF) | **Single-mode** (SMF) |
| --- | --- | --- |
| Core | 50 (old: 62.5) micrometres | 9 micrometres |
| Light | Many paths at once, zigzag | One straight path |
| Distance | Up to about 300 to 550 m, less at high speed | 10, 40, 80 km and more |
| Light source | Cheap lamps and lasers, 850 nm | Lasers, 1310 and 1550 nm |
| Class | OM1, OM2 (orange), **OM3, OM4** (aqua), OM5 (lime green) | OS1, **OS2** (yellow) |
| Where | Inside one building or data centre | Between buildings and cities |

**nm** is the **wavelength**, the "colour" of the light, in nanometres (millionths of a millimetre). These colours are invisible, and a receiver is made for one of them. The colour of the *jacket* is only a habit: read the printing on the cable (OM or OS class) to be sure.

**How does the light stay inside?** In the middle is the **core**. Around it lies the **cladding**, another kind of glass. At the border between the two, the light is thrown back into the core, like by a mirror (**total internal reflection**). Outside come a protecting coat, strong threads and the jacket.

**In plain words:** multimode is a wide corridor. Many people walk through it at the same time and bump into the walls, so they arrive a bit one after the other. After some hundred metres, the groups mix. Single-mode is a corridor so narrow that everybody must walk straight in one line. This is called **modal dispersion**. Faster bits are shorter, so their groups mix after a shorter way: the higher the speed, the shorter multimode can be.

10 Gbit/s reaches about 300 m with OM3 and 400 m with OM4.

**The same optic, other fibre, other distance:**

| | OM1 | OM2 | OM3 | OM4 |
| --- | --- | --- | --- | --- |
| 10 Gbit/s (10GBASE-SR) | 33 m | 82 m | 300 m | 400 m |
| 25 Gbit/s (25GBASE-SR) | - | - | 70 m | 100 m |

So old OM1 fibre in a building usually stays at 1 Gbit/s until new fibre is laid. And 25 Gbit/s needs shorter ways than 10.

Most fibre links use **two** fibres: one to send (TX) and one to receive (RX). They must be crossed: TX of one side to RX of the other. If there is no light, exchange the two plugs first. This is the most frequent mistake.

**How many fibres do you order?** Number of links = fibres ÷ 2, so 12 fibres give 6 links. Never plan all of them: keep some for broken ones and for growth. Between buildings, order far more than you need now, for example 24 for each building, because the digging is the expensive part.

Two words from the shop: a **simplex** cord has one fibre, a **duplex** cord has two, one for each direction. Most links need duplex.

There are also modules for **one** fibre (**BiDi**, bidirectional): they send and receive with two different colours, and save half of the fibres. You need a matching **pair**: one sends with 1310 and receives 1490 nm, the other the opposite.

| Connector | Looks like | Where |
| --- | --- | --- |
| **LC** | Small, with a clip like RJ45 | Standard today, fits SFP |
| **SC** | Square, push and pull | Older devices, home fibre |
| **ST** | Round, turn like a lamp | Old installations |
| **MPO / MTP** | Wide, with 8, 12 or more fibres | 40, 100 and 400 Gbit/s |

The end of a plug is polished: **UPC** (blue, straight) or **APC** (green, at an angle). Never connect green with blue. The angle is 8 degrees. If you mix them, an air gap remains: high loss, reflections, perhaps damage.

**Signal level.** The power of the light is measured in **dBm**. 0 dBm is one milliwatt, and every 3 less is half of it. A typical receiver for 10 km works between about −1 and −14 dBm. −40 means "dark". Every plug costs about 0.3 to 0.5 dB, and every kilometre of single-mode about 0.2 to 0.4 dB. **Clean before you connect**, also a new cable.

**dB or dBm?** dBm is a **level**: how strong the light is here. dB is a **loss** that you subtract. So you can calculate whether a line works:

| Step | Value |
| --- | --- |
| The module sends with at least | -3 dBm |
| 10 km fibre, 0.4 dB each | -4 dB |
| 2 plugs, 0.5 dB each | -1 dB |
| 2 splices (welded places), 0.1 dB each | -0.2 dB |
| **Arrives** | **-8.2 dBm** |
| The receiver needs at least | -14 dBm |
| **Reserve** | **5.8 dB**, good. Plan with at least 3 dB |

The **power budget** of a pair of modules is the weakest sending power minus the sensitivity of the receiver: here -3 - (-14) = 11 dB. Everything on the way must cost less.

**Too much light is a fault, too.** A module for 40 or 80 km over a short cable blinds the receiver and can destroy it. Use a module for short ways, or an **attenuator** that takes light away.

**Cleaning, in this order:** look with a fibre microscope, clean, look again, connect. A grain of dust can be larger than the core (9 micrometres) and scratches both ends for ever.

```boxes
title Which one do I take?
row Under 100 m, one building
seg Copper | cheap, can also carry power | green
row Up to about 300 m, one building or data centre
seg Multimode fibre | wide core, cheap lamps | blue
row Kilometres, between buildings
seg Single-mode fibre | thin core, laser | orange
```

### Coaxial cable and short copper

- **Coaxial cable**, from inside to outside: a **centre conductor** (one thick wire), an **insulator**, a **shield** of foil and braided wire, and the **jacket**. It brings TV and internet over the TV network into the house. The normal type for this is **RG-6**. The older, thinner **RG-59** is only for short video cables. Connectors: **F-type** (screwed, TV and cable modem), **BNC** (turned, cameras and old Ethernet).
- **DAC** (direct attach copper): a short **twinaxial** cable with fixed SFP plugs at both ends, up to about 5 m (7 m at 10 Gbit/s). Cheap and fast, for the connection from server to switch in the same rack.
- **AOC** (active optical cable): the same idea with fibre inside, up to about 100 m.

### Transceivers: SFP and friends

A switch for fibre has empty slots. You put a small module into it, the **transceiver** (transmitter and receiver). So the same switch can use copper, short or long fibre.

**You can change it while the switch runs** (**hot-swappable**). Put the module in or take it out, without switching anything off. Only the link of this one port is interrupted.

If the device has no slot, or the way is longer than 100 metres, a **media converter** helps: a small box that changes copper Ethernet into fibre and back, on layer 1. You normally need two, one at each end.

| Form | Speed |
| --- | --- |
| **SFP** | 1 Gbit/s |
| **SFP+** | 10 Gbit/s |
| **SFP28** | 25 Gbit/s |
| **QSFP+** | 40 Gbit/s (Q is "quad", four lanes) |
| **QSFP28** | 100 Gbit/s, 4 lanes with 25 Gbit/s |
| **QSFP-DD**, **OSFP** | 400 Gbit/s and more |

**Lanes and breakout.** SFP, SFP+ and SFP28 have one lane. QSFP+ (40 Gbit/s) is 4 × 10, and QSFP28 is 4 × 25. So one large port can be **split** with a **breakout cable** into four ports with 10 or 25 Gbit/s, for example for four servers. The switch must support it and be configured for it. A module such as LR4 cannot be split: it puts its four lanes as four colours into one pair of fibres.

**100 Gbit/s on multimode** (100GBASE-SR4) uses a wide plug with 12 fibres (**MPO**). Four send, four receive, each with 25 Gbit/s. The four in the middle stay dark.

**Many colours in one fibre: WDM** (wavelength division multiplexing). Between two buildings, you have only two fibres, but need eight links. Give each link its own colour of light, mix all of them into one fibre, and separate them at the other end, like a prism. The mixing box is called a **multiplexer** (mux), one at each end. It is often only glass, without power. Each transceiver must send in the colour of its input.

| | **CWDM** (coarse) | **DWDM** (dense) |
| --- | --- | --- |
| Colours | Few, with wide gaps (up to 18) | Many, very close together (40, 80 or more) |
| Price | Cheap | Expensive, exact lasers |
| Distance | Up to about 80 km | Very far, because the light can be amplified on the way |

Both ends need the same speed and the same wavelength, and both must fit the fibre: `SR` for multimode, `LR` for single-mode. SFP and SFP+ look the same, so read the label. Some makers accept only their own modules. Then the port stays off with a message such as `unsupported transceiver`, and Cisco puts it into the state `err-disabled`. (Cisco has the hidden command `service unsupported-transceiver` for foreign modules. The maker may then refuse support, so it is not for production.)

**Old and new together:** a 1 Gbit/s SFP usually works in an SFP+ port, then at 1 Gbit/s (check the list of the switch). The other way round, a 10 Gbit/s SFP+ in an SFP port does **not** work. And fibre optics of 10 Gbit/s do not agree on a lower speed as copper does. So both ends need the same speed and the same type.

**Fibre Channel** is not Ethernet. It is another network, for storage (SAN), with its own switches and its own modules that look like SFP.

**The module fits into the slot, but does not work.** A Fibre Channel module looks like SFP+, but it speaks another language with other speeds (8, 16, 32 Gbit/s) and other frames. Module **and** port must support the same protocol and the same speed. Only a few special modules can do both.

### Power over Ethernet

```scene
title One cable, two jobs: data and electricity
s switch 5,0.3 "Switch" "with PoE"
c camera 95,0.3 "Camera" "no power socket needed"
s == c "electricity in the same wires"
s>c "data" blue
```

Phones, cameras and access points hang on walls and ceilings where no socket is. **PoE** sends the power through the network cable. More advantages: no electrician for each device, one battery (UPS) at the switch keeps all phones alive, and you can restart a hanging camera from your desk by switching the power of its port off and on.

The giver, the switch or injector, is called **PSE** (power sourcing equipment). The taker is the **PD** (powered device).

**How it starts:**

1. **Detect.** The switch looks for a certain electric resistance (25 kilohm). A normal laptop does not have it, so it gets no power and is not damaged.
2. **Classify.** The device shows its class (0 to 8): how much power it needs.
3. **Power on**, about 48 volts.
4. Then both can agree on exact watts with **LLDP or CDP** (two protocols with which neighbouring devices introduce themselves, [Switches and routers](/networking/10-network-devices/)). Without this, an access point may run with some of its radios off.

**Passive PoE** of cheap devices skips all this: the power is always on, and can destroy a device that is not made for it.

| Standard | Name | Power at the switch | Arrives at the device | For |
| --- | --- | --- | --- | --- |
| **802.3af** | PoE, type 1 | 15.4 W | 12.95 W | Phones, simple cameras |
| **802.3at** | PoE+, type 2 | 30 W | 25.5 W | Access points, cameras with motors |
| **802.3bt** | PoE++, type 3 | 60 W | 51 W | Fast access points, screens |
| **802.3bt** | type 4 | 90 W (up to 100) | 71.3 W | Laptops, large displays |

The rest becomes heat in the cable, because copper has a resistance. The longer or thinner the wire, the more is lost. The standard calculates with 100 metres. So use thick copper (23 AWG, a *smaller* number is thicker) and no large tight bundles. Cables of **copper-clad aluminium** (CCA) are cheap, have more resistance and do not meet the standards.

**Calculate the loss.** Two formulas are enough: lost voltage = current × resistance, and lost power = current × current × resistance. Example: 0.6 A flow through a cable with 12.5 ohms. Lost voltage: 0.6 × 12.5 = **7.5 V**. Lost power: 0.6 × 0.6 × 12.5 = **4.5 W**. The switch sends 30 W, and 25.5 W arrive.

Data and power use the same wires without disturbing each other: the power is equal on both wires of a pair, and data is the *difference* between them. **Mode A** uses the pairs 1-2 and 3-6 (the data pairs of 10 and 100 Mbit/s), **Mode B** the pairs 4-5 and 7-8, and 802.3bt all four.

**The power budget.** A switch with 24 PoE+ ports often cannot give 30 W to all of them. Its power supply may have only 370 W. Calculate: 370 ÷ 30 = 12 access points. The 13th stays dark, although its port is fine. On Cisco, `show power inline` shows the budget, what is used, and each port.

**Remember what hangs on the switch.** Restart it, and all phones, cameras and access points restart, too: 5 to 15 minutes until everything is back. Some switches have **perpetual PoE** (the power stays on during a restart) and **fast PoE** (power comes back before the system of the switch is ready). And spread the access points of one floor over two switches.

**After a restart, PoE begins anew,** port by port, the ones with high priority first. If the budget is tight, **another** device than before may stay dark.

**Do not put all access points of one floor on one switch.** Divide neighbours: 1, 3, 5 on switch A, and 2, 4, 6 on switch B. If one switch dies, the Wi-Fi is weaker, but it is still there.

**An access point with two network ports** can hang on two switches with the same VLANs. One port works, and the other waits. Never let both work separately, because that is a loop.

**Save power at night?** A script or the clock of the switch can switch PoE off. Do this only for ports whose device you know. Never for emergency phones, doors and cameras. Begin with one floor, and keep a simple way to switch it on by hand.

**On Cisco devices** (from the documentation of Cisco, not run by us). Where do you type this? A switch has two moods. In the **normal mode**, you only look: all commands with `show`. In the **configuration mode**, you change things. There, a line such as `interface g1/0/5` first says **which** port you mean, and the next lines count for this port. The word `no` in front of a command takes it back: `shutdown` switches a port off, `no shutdown` on. More on the page [Switches and routers](/networking/10-network-devices/).

| Command at the interface | Effect |
| --- | --- |
| `power inline auto` | Normal setting: give power if the device asks |
| `power inline auto max 15400` | The same, but at most 15.4 W (the number is in milliwatts) |
| `power inline static` | Reserve the power **before** a device is connected, for important ports |
| `power inline port priority high` | Who keeps power if there is not enough for all? There are two levels, `high` and `low`. `low` is the default and is cut first |
| `power inline never` | No power here |

`shutdown` and `no shutdown` at the port also take the power away and give it back. So they restart a hanging camera, too. The data link goes down at the same time.

`show power inline`, typical form with example values:

```text
Available:370.0(w)  Used:360.0(w)  Remaining:10.0(w)

Interface Admin  Oper       Power   Device              Class Max
                            (Watts)
--------- ------ ---------- ------- ------------------- ----- ----
Gi1/0/1   auto   on         30.0    AIR-AP              4     30.0
Gi1/0/2   auto   off        0.0     n/a                 n/a   30.0
Gi1/0/3   off    off        0.0     n/a                 n/a   30.0
Gi1/0/13  auto   power-deny 0.0     Ieee PD             4     30.0
```

- First line: what the power supply has for PoE, what is used, what is left.
- **Admin**: what you configured (`auto`, `static`, `off`). **Oper**: what is really happening.
- `on`: the device has power. `off`: no device that asks for power.
- **`power-deny`**: the device asked, but the budget is empty. 10 W are left, it needs 30.
- `faulty`: something is wrong with the device or cable. `err-disabled`: the port was switched off because of an error.
- The log line `Tstart error`: the device took too much current while the power was switched on. Unplug it, wait until the switch reports the link as down, and plug it in again. If the error comes back, test another cable (also another length) and another device. It does not mean that the budget is empty.
- **Power**: what is reserved now. **Class**: 0 to 8. **Max**: the most that this port gives.

If the switch has no PoE, a **PoE injector** between switch and device adds the power.

**An old injector, and the link stays at 100 Mbit/s?** It carries data on only two pairs and uses the other two only for power. For 1 Gbit/s, all four pairs must carry data. Buy an injector for gigabit.

**Some small switches need no power supply.** They get their own power by PoE from the next switch, through the uplink port.

**An injector has two sockets.** `Data in` (or `LAN`) goes to the switch. `Data + power out` (or `PoE`) goes to the device. Swap them, and the device stays dark. A **splitter** does the opposite and sits at the end: it takes PoE from the cable and gives normal data plus a small power plug (5, 9 or 12 volts), for a device that knows no PoE.

**An injector behind a switch with PoE?** Harmless. The `Data in` socket does not show the resistor of 25 kilohms that a PoE switch looks for. So the switch sends no power to it.

| | Where | What it does |
| --- | --- | --- |
| **Injector** | Between switch and cable | Puts power in |
| **Splitter** | At the device | Takes power out |

### Speed, duplex and auto-negotiation

- **Half duplex:** only one side sends at a time. The method is called **CSMA/CD** (carrier sense multiple access with collision detection): listen whether the cable is free, send, notice if another signal mixes with yours (a **collision**), stop, wait a random time, try again. Wi-Fi uses a relative of it, **CSMA/CA** ([Wi-Fi](/networking/08-wifi/)).
- **Full duplex:** both send at the same time. With 10 and 100 Mbit/s they use different pairs, and from 1 Gbit/s on, all four pairs work in both directions at once. **There are no collisions.** This is normal with switches, and 1 Gbit/s practically always uses it.

When you plug in a cable, both sides tell each other what they can do, and choose the best common way: **auto-negotiation**. Leave it on, on both sides.

**What if one side is set by hand?** Port A is fixed to "100 Mbit/s, full". It no longer negotiates. Port B wants to negotiate, hears nothing, and recognizes only the speed from the signal. The rule for this case is: then use **half** duplex. The result is a **duplex mismatch**:

- The full side sends whenever it wants. The half side sees this as a collision and stops in the middle of its frame.
- The half side counts **collisions** and **late collisions**. The full side counts **CRC errors** and **runts** (frames that are too short).
- Ping looks nearly normal, but large transfers are terribly slow.

The rule: **both automatic, or both fixed to the same values.** Never mix. With 1 Gbit/s over copper, auto-negotiation is a **required** part of the standard: both sides use it also to agree on who gives the clock. So fix values only for old devices with 10 or 100 Mbit/s. Fibre with 1 Gbit/s negotiates too: if only one end has `speed nonegotiate`, one side comes up and the other stays down.

**On Cisco devices** (not run by us):

```text
interface GigabitEthernet1/0/5
 speed 100
 duplex full
```

Back to automatic: `speed auto` and `duplex auto`. `show interfaces status` then shows `a-full` and `a-1000`; the `a-` means "negotiated". A mismatch looks like this: one switch shows `full` and `100`, the other `a-half` and `a-100`. With CDP, Cisco also writes `%CDP-4-DUPLEX_MISMATCH` into the log.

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
| `Symmetric Receive-only` | Symmetric: both sides may ask for a pause. Receive-only: this card obeys such a request, but does not send one |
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

**Why is flow control not simply good?** A device sends PAUSE (802.3x) when its waiting room for received frames is nearly full. But PAUSE stops **everything** on this link, also the voice calls that did nothing wrong. Then the neighbour's waiting room fills, too, and the jam spreads backwards. **Priority flow control** (802.1Qbb) is finer: it stops only one class, for example storage.

**What is this error correction?** **FEC** (forward error correction) sends a little extra data. With it, the receiver can repair wrong bits itself. From 25 Gbit/s on, both ends must use the **same kind** (`RS`, `BaseR` or none). If not, the link stays down although light, speed and modules are good. Look with `sudo ethtool --show-fec eth0`, set with `sudo ethtool --set-fec eth0 encoding rs`. (Not run by us, our lab has no such card.)

**Wake-on-LAN: how do you wake a sleeping PC?** The card stays a little awake. It waits for a **magic packet**: a broadcast that contains its own MAC address 16 times. Three things follow:

- It must be allowed in the settings of the computer (BIOS/UEFI) and of the card.
- Broadcasts do not pass a router. So a computer in the **same** network must send it.
- From another subnet, it works if you allow it at the router: `ip directed-broadcast 110` on the interface of the target VLAN. The router then passes on a broadcast to this subnet. The access list `110` must allow only your management server, because attackers can misuse this. The other way: a small sender in the same VLAN.
- A sleeping PC keeps the link at 10 or 100 Mbit/s to save power. So a low speed at night, with one "down, up" each evening and each morning, is **no** cable fault.

```bash
sudo ethtool -s eth0 autoneg on                          # negotiate again
sudo ethtool -s eth0 speed 100 duplex full autoneg off   # fixed: only for a test
sudo ethtool -m eth0                                     # data of the fibre module, also the light level
sudo ethtool -p eth0 10                                  # let the light blink for 10 seconds: which card is it?
```

`-s` sets values, `-m` reads the module, and `-p` helps to find the port in the rack. (A virtual card has no module and no light, so we could not run the last two.)

### Read the counters

```guess
? A cable carried 10 million packets. The counter for damaged ones says 3. An hour later it says 3 again. Is this cable bad?
+ Probably not. The number does not grow
- Yes, 3 errors are 3 too many
! A single number says little. Look twice. Only a counter that **grows** tells you that something is wrong now.
```

```console
$ on pc1 ip -s link show eth0
2: eth0@if2: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP mode DEFAULT group default qlen 1000
    link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff link-netns pc2
    RX:  bytes packets errors dropped  missed   mcast
           336       4      0       0       0       0
    TX:  bytes packets errors dropped carrier collsns
           336       4      0       0       0       0
```

`-s` means statistics. `RX` is received, and `TX` is sent. The first two lines, piece by piece:

| Part | Meaning |
| --- | --- |
| `2: eth0@if2` | Card number 2, with the name `eth0`. `@if2`: a virtual cable, whose other end has number 2 |
| `UP`, `LOWER_UP` | Switched on, and there is a signal. **Both must be there** |
| `BROADCAST,MULTICAST` | The card can send to all, and to groups |
| `mtu 1500` | The largest packet |
| `qdisc noqueue`, `qlen 1000` | How packets wait before sending. Not important here |
| `state UP` | It works |
| `mode DEFAULT`, `group default` | For special cases. Skip them |
| `link/ether`, `brd` | The MAC address of the card, and the address for "all" |
| `link-netns pc2` | The other end of the cable is in the room `pc2` |

And the numbers:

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
  MTU 1500 bytes, BW 1000000 Kbit/sec, DLY 10 usec,
     reliability 255/255, txload 12/255, rxload 1/255
  Full-duplex, 1000Mb/s, media type is 10/100/1000BaseTX
  Input queue: 0/2000/0/0 (size/max/drops/flushes); Total output drops: 87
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
| **Late collision** | A collision after the first 64 bytes. **Never normal** | Duplex mismatch, cable too long. (In a correct network, after 64 bytes every station has heard the frame and waits) |
| **Output drops** | No more room to wait: too much traffic for this port | A bottleneck, not a cable |
| **Interface resets** | How often the port started again | A loose cable |
| `frame` | The frame has a wrong checksum **and** a length that is not a whole number of bytes. Same causes as CRC |
| `overrun` | The hardware of the port received faster than it could store |
| `ignored` | No free memory in the port |
| `throttles` | The device had to stop the port because the processor was overloaded |
| `output errors` | The sum of errors while sending |
| `deferred` | Had to wait before sending because the cable was busy. Only with half duplex |

**Which sizes get lost?** This tells you a lot, before you touch a cable:

| What you see | Likely cause |
| --- | --- |
| Loss grows with the size of the packet, no size fails completely | Single wrong bits: cable, dirty fibre, weak light. A long frame is hit more easily |
| Everything above one exact size fails, everything below works | MTU ([How fast is TCP?](/networking/19-tcp-performance/)) |
| Loss comes and goes with the load, at all sizes | A jam: too much traffic |

The first line has two parts: `is up` is layer 1, and `line protocol is up` is layer 2.

**Is this port still used?** Do not believe the line `Last input never, output 00:00:01` alone (`20w3d` would mean 20 weeks and 3 days). It counts only packets that the **processor** of the device handled itself, not the normal frames that the hardware passes on. So a busy port can show `never`. Better: write down the counter `packets input`, look again some days later, and see whether it grows. And `show mac address-table interface g1/0/5` shows whether somebody lives there. A restart sets the counters back, so compare with the running time of the switch (`show version`).

| Status | Meaning |
| --- | --- |
| `up, line protocol is up` | Works |
| `down, line protocol is down` | No signal: cable, other side is off |
| `administratively down` | Somebody switched it off with `shutdown`. `no shutdown` helps |
| `up, line protocol is down` | A signal, but both sides do not understand each other |
| `down (err-disabled)` | The switch turned the port off as a protection. Find out why, then `shutdown` and `no shutdown` |

`show interfaces status` is the short form for all ports: name, status, VLAN, duplex, speed. `a-full` and `a-1000` mean "negotiated automatically".

**Port flapping** means that a port goes up and down again and again. It is nearly always a loose plug, a bad cable or module, or too little PoE. It does not only disturb this one user: spanning tree (the protocol that prevents loops between switches, [Loops and bundles](/networking/12-loops-and-bundles/)) reacts, switches forget addresses and send frames to all ports, routers calculate their ways again, and the log fills.

**The values at the top:**

| Value | Meaning |
| --- | --- |
| `MTU` | The largest packet |
| `BW` | Bandwidth in kbit/s. **Only a number for calculations**, for example the cost of OSPF. It does not limit the port |
| `DLY` | Delay in microseconds, also only a number for calculations (EIGRP, a routing protocol of Cisco, [OSPF](/networking/15-ospf/)) |
| `reliability 255/255` | Parts of 255. 255 = no errors on the line |
| `txload`, `rxload` | Load for sending and receiving, in parts of 255. 12/255 is 5%. 242/255 is **95%**: full |
| `5 minute input rate` | The average of the last five minutes. So a short peak is hidden. `load-interval 30` at the interface makes it 30 seconds |
| `Input queue ... drops` | Packets for the **processor** of the device came faster than it could take them. A new cable does not help: look at `show processes cpu sorted`. In `97%/22%`, the first number is the whole load, the second the part caused directly by arriving packets (**interrupts**: the hardware calls the processor) |
| `Total output drops` | The waiting line for sending was full |

**Drops at a low average?** The average over five minutes hides **microbursts**: two ports send into a third one for some milliseconds at full speed, and its short waiting line overflows.

**When many answer one:** a computer asks 40 servers at once, and all answers arrive in the same instant at its one port. The waiting room of the port overflows. This is called **TCP incast**. If the last piece of an answer is lost, the sender waits at least 200 ms before it repeats, which is very long in a data centre. Cures: a faster port, a switch with more buffer, ECN (the switch marks packets in place of throwing them away), or fewer questions at once.

**`clear counters`** (or with the name of one interface) sets the numbers to zero. The traffic is not disturbed. So you see after ten minutes whether errors are **new**.

**`show interfaces status`**, typical form with example values:

```text
Port      Name       Status       Vlan  Duplex  Speed Type
Gi1/0/1   PC-Anna    connected    10    a-full a-1000 10/100/1000BaseTX
Gi1/0/2              notconnect   1       auto   auto 10/100/1000BaseTX
Gi1/0/3   Printer    err-disabled 10      auto   auto 10/100/1000BaseTX
Gi1/0/24  to-sw2     connected    trunk a-full a-1000 10/100/1000BaseTX
```

`Name` is the description that you gave. `connected`: a device is there. `notconnect`: no signal. `disabled`: switched off with `shutdown`. `Vlan` is the number of the separate network ([VLANs](/networking/11-vlans/)), or `trunk` for a line with several. `show interfaces counters errors` shows the error counters of all ports in one table.

**Light level of a fibre:** `show interfaces transceiver detail`, typical form:

```text
           Optical            High Alarm  High Warn  Low Warn   Low Alarm
           Receive Power      Threshold   Threshold  Threshold  Threshold
Port       (dBm)              (dBm)       (dBm)      (dBm)      (dBm)
---------  -----------------  ----------  ---------  ---------  ---------
Te1/1/1     -19.4 --            2.5         0.5       -14.4      -18.4
```

The receiver gets -19.4 dBm. This is below the warning (-14.4) and even below the alarm (-18.4), marked with `--`. Too little light arrives: dirty plug, bad bend, too long. Next, look at the **sending** power at the *other* end: if that is good, the fault is in the cable. `show inventory` lists which modules are plugged in.

**Watch the light over months.** Put the received power (Rx) into your monitoring. A slow fall from the usual value tells you about a dirty plug or an ageing laser **before** the limit is reached.

**Test a copper cable from the switch:** `test cable-diagnostics tdr interface gi1/0/8`, then after some seconds `show cable-diagnostics tdr interface gi1/0/8`. It shows for each pair the length and `Normal`, `Open` or `Short`. The link can be interrupted for a moment.

### Tools

| Tool | For |
| --- | --- |
| **Cable stripper** | Removes the jacket |
| **Crimper** | Presses an RJ45 plug onto the cable |
| **Punch-down tool** | Presses the wires into a patch panel or a wall socket. The strips into which the wires are pressed are **punch-down blocks**: type **110** for networks, type **66** in old telephone systems |
| **Cable tester** | Checks all eight wires: connected, in the right order, no short. Better ones (certifiers) measure whether Cat 6a is reached |
| **Toner and probe** | Puts a tone on a cable. The probe beeps next to the same cable at the other end of the building |
| **Loopback plug** | Connects sending with receiving of the same port, to test the port alone |
| **TDR / OTDR** | Sends a pulse into copper / fibre, and calculates from the echo **after how many metres** the cable is broken |
| **Visual fault locator** | A red laser. It shines out where the fibre is broken |
| **Power meter** | Measures the light level in dBm |
| **Network tap** | A box in the cable that copies all traffic for a capture |

**Two tests with different limits:** the **permanent link** is only the cable in the wall, from panel to socket, at most **90 m**. The **channel** is the whole way with the patch cords, at most **100 m**.

**New cables are finished only with the papers.** Demand: a measured report as a file for **every** cable (for fibre: the loss and the OTDR curve from both ends). A label at both ends. A floor plan with a list. Cables that failed are repaired and measured again. And a warranty.

**The toner is silent?** Pull the cable out of the switch first. A connected port swallows the tone. Or use a digital toner, which works with live ports, too.

**Read the curve of an OTDR:** the slope is the loss of the fibre per kilometre. A small step down without a peak is a splice or a tight bend. A peak with a step is a plug. A large peak, and then only noise: the end, or a break.

**The metres on the OTDR are metres of fibre, not metres on the map.** The fibre is twisted inside the cable, and spare loops lie in the manholes. So the fault is nearer on the map than the number says. Measure from both ends, or compare with the splices in the papers from the day when the cable was accepted.

In the building, cables from the rooms end on a **patch panel** in a cabinet. A short **patch cable** leads from there to the switch. So you can change a connection without touching the cable in the wall. Label both ends.

## Worked example

**Problem:** a user copies files with only 11 MB/s. The cable, the card and the switch can do 1 Gbit/s.

1. 11 MB/s × 8 = 88 Mbit/s. This is suspiciously near to **100 Mbit/s**. The number itself is the hint.
2. `sudo ethtool eth0` shows `Speed: 100Mb/s`, `Duplex: Full`, and auto-negotiation `on`.
3. The card offers 1000 (`Advertised link modes`). So why not 1000? Either the other side does not offer it, or the cable cannot carry it.
4. The port of the switch is a gigabit port. So it is the cable. 100 Mbit/s needs two pairs, and 1000 needs four. One of the wires 4, 5, 7 or 8 is broken.
5. A new patch cable at the desk: no change. A new one in the cabinet: `Speed: 1000Mb/s`.
6. Throw the bad cable away **at once**. Otherwise a kind colleague puts it back into the box with the good ones.

**Another cause of a sudden 100 Mbit/s:** somebody put a device between PC and wall, for example an old IP phone or a small switch with ports of only 100 Mbit/s. So look at what stands on the desk before you change cables.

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

   A **qdisc** (queueing discipline) is the rule for how packets wait and leave a card. `root` is the place for the main rule. `netem` is a rule that disturbs on purpose.

   (`-q` shows only the summary, and `-i 0.2` sends five per second.) Expected: a loss of about 10%, and all other times normal. The receiver throws a packet away when its checksum is wrong. It does not tell anybody.
5. See what the receiver counted: `on pc2 nstat -az IcmpInCsumErrors` (`-a` shows the value since the start, `-z` also when it is 0). "Csum" is checksum. The output has a header line and then, for example, `IcmpInCsumErrors  2  0.0`: name, value, and the rate per second. The value can be lower than the number of lost pings: it counts only damage in the ICMP part. Damage in the Ethernet or IP header is not counted here.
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

```next
You can judge a cable, choose between copper and fibre, and read the small lamps.
The cable carries bits. But when Mira's laptop calls into the network, how does the other side know whether it lives in the same street? Four numbers and a small `/24` decide it. And one wrong digit there makes the strangest faults of all.
/networking/03-ipv4-addresses/ | IPv4 addresses
```
