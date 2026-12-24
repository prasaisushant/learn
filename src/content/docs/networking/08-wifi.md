---
title: Wi-Fi and other wireless networks
description: Radio bands and channels, how a device joins, WPA2 and WPA3, access points and controllers, and how to find out why Wi-Fi is slow.
sidebar:
  label: Wi-Fi
  order: 7
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, hostapd and wpa_supplicant 2.11, iw, with simulated radios. Signal and range cannot be simulated. These parts come from the standards and the documentation of the makers.*

```story
Saturday afternoon, the café is full. All bars on the phones are full, too. And still, every page needs ten seconds.
Mira wants to buy a more expensive internet line. You say: "Wait. I bet that it does not help at all."
```

```guess
? One guest sits far away in the garden, with a bad signal, and watches videos. Why does this make the Wi-Fi slow for **everybody**?
- He uses up the data volume
+ He speaks so slowly that the others have to wait much longer for their turn
- Bad signals disturb the electricity
! In Wi-Fi, only one device speaks at a time on a channel. A weak device needs much more time for the same data. This time is missing for all others.
```

## The basics first

### An invisible cable, shared by all

With cables, every device has its own cable to the switch. With Wi-Fi, all devices share **one** thing: the air.

```scene
title Left: everybody has an own cable. Right: everybody shares the same air
a laptop 0,1.1 "A"
b laptop 22,1.1 "B"
s switch 11,0 "Switch"
a -- s
b -- s
ap ap 78,0 "Access point"
c phone 56,1.1 "C"
d phone 78,1.1 "D"
e phone 100,1.1 "E"
c .. ap
d .. ap
e .. ap
```

It is like a class with one teacher. Everybody hears everybody, so only one person can speak. Each device therefore **listens first**. If it is quiet, it speaks. If not, it waits a short random time.

So the speed on the box, "up to 3000 Mbit/s", is for **all** together, under perfect conditions.

### The words on your phone

```cards
ap | Access point | The box that sends and receives the radio waves
list | SSID | The **name** of the Wi-Fi that you see in the list: "BlueCup"
key | Password | Not only for getting in. It also makes the encryption possible, so that the neighbours cannot read along
```

### Three groups of radio waves

Wi-Fi uses different radio bands. Think of a low and a high voice. A low voice goes through walls, and you still hear the bass of your neighbour's party. A high voice does not.

```boxes
title The three bands
row
seg 2.4 GHz | far and through walls, but slow and crowded | orange
seg 5 GHz | fast, but walls weaken it | green
seg 6 GHz | very fast and empty, for one room. Needs new devices | blue
```

**GHz** (gigahertz) says how fast the wave swings: 5 GHz is five billion times per second.

The microwave oven in the kitchen works at 2.4 GHz, too. So if the Wi-Fi breaks down every day at lunchtime, you may smile.

### Channels: several rooms

Each band is divided into **channels**. A channel is like a room: people in different rooms do not disturb each other. In the 2.4 GHz band, there are only **three** rooms that do not overlap: channels 1, 6 and 11.

```boxes
title The 2.4 GHz band has room for only three neighbours
row
seg Channel 1 | the Blue Cup | blue
seg Channel 6 | the hairdresser next door | green
seg Channel 11 | the flat above | orange
```

If the flat above takes channel 1 as well, both must share the time. The signal is still **strong**, the bars are still full, and everything is slow. That is what full bars do not tell you.

### Joining a Wi-Fi

```scene
title From "BlueCup" in the list to the first web page
p phone 5,0.5 "Phone"
a ap 50,0.5 "Access point"
r router 95,0.5 "Router"
p .. a
a -- r
step The access point calls about ten times per second: "Here is BlueCup!" So the name appears in your list. | a>p "Here is BlueCup" green | hi a
step You tap on it. The phone asks to join. | p>a "May I join?" | hi p
step Both prove that they know the password, **without saying it aloud**. From this, they make a secret key. | p>a "proof" purple ; a>p "proof" purple | hi p,a
step Now the invisible cable is ready. Only now does the phone ask for an IP address, like every other device. | p>a>r "I need an address" orange | hi r
```

This order helps you with faults. "Wrong password" is step 3. "Connected, but no internet" is step 4 or later, and then it is not a Wi-Fi problem any more.

### Mira's Saturday

What helps in the full café? Not a faster internet line. The **air** is full. More helpful:

1. A second access point, so that the guests are divided over two rooms (channels).
2. Use 5 GHz instead of 2.4 GHz.
3. Put the TV and the cash desk on a **cable**. Every device that leaves the air makes room for the others.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Home and small office](/networking/09-home-and-office/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

An office buys a line with 1 Gbit/s, and the video calls still stutter. The provider changes the router twice. The real reason: ten access points stand in one corridor, all on channel 6, all at full power. They shout over each other, and each one waits most of the time.

With a cable, everybody has an own road. With Wi-Fi, all share the **same air**. Nearly every Wi-Fi problem follows from this one sentence.

## Objectives

After this page you can:

- compare 2.4, 5 and 6 GHz, and choose channels that do not disturb each other
- name the Wi-Fi generations and their standards
- explain SSID, BSSID, roaming, and the steps from "seen" to "connected"
- choose the right security: open, WPA2, WPA3, personal, enterprise
- explain autonomous access points, controllers and mesh
- find the cause of slow or unstable Wi-Fi
- place Bluetooth, NFC, RFID and mobile networks

## Prerequisites

- [Ethernet, switches and ARP](/networking/06-ethernet-and-arp/)
- [Packet capture](/networking/07-packet-capture/), only for one exercise

## Mental model

Imagine a room with many people. Only **one** may speak at a time, because otherwise nobody understands anything. Before you speak, you listen whether it is quiet. If you speak slowly, all others wait longer. If the next room has thin walls and talks on the same pitch, you must wait for these people too.

- The room is a **channel**.
- The person with the list, to whom everybody talks, is the **access point**.
- Speaking slowly is a **weak signal**.

```mermaid
flowchart LR
  L["Laptop"] -. radio .-> AP["Access point<br/>SSID: office"]
  P["Phone"] -. radio .-> AP
  T["Tablet"] -. radio .-> AP
  AP ===|cable| SW["Switch"] === R["Router"]
```

The access point connects the air with the cable. Behind it, everything is normal Ethernet.

## In depth

### Who may speak? CSMA/CA

The rule of the room has a name: **CSMA/CA**, carrier sense multiple access with collision **avoidance**.

1. **Listen.** Is the channel free?
2. **Wait** a short random time (**backoff**), so that not all start at once.
3. **Send.**
4. The receiver **confirms every frame that was sent to it alone** (ACK). (A broadcast or multicast frame goes to many. Nobody confirms it, and nobody repeats it.) No ACK: it was lost, so send again.

**Three classes of frames.** Exams ask for these words:

| Class | Job | Examples |
| --- | --- | --- |
| **Management** | Find, join, leave | Beacon, probe, authentication, association, deauthentication |
| **Control** | Order on the air | ACK, RTS, CTS |
| **Data** | Carry the packets of the user | Your web page |

Old Ethernet with half duplex used CSMA/**CD** (collision **detection**): send, notice the collision, stop. Radio cannot do this: while a device sends, its own signal is so loud that it hears nothing else. So Wi-Fi must *avoid* collisions.

**The hidden node.** Two laptops sit at opposite ends. Both hear the access point in the middle, but not each other. Both think "it is quiet", send, and collide at the access point. The cure is **RTS/CTS**: the laptop asks "may I?" (request to send), and the access point answers "yes, you, for this long" (clear to send). **Everybody** hears this answer and stays quiet.

These rules cost time. Together with waiting, confirmations and headers, only about half of the radio speed remains for your data.

### Radio in plain words

Radio waves have a **frequency**: how often they swing per second, in hertz. 2.4 GHz is 2.4 billion times. Two rules of nature decide everything:

1. **Higher frequency: more room for data, less range.** Walls stop 5 GHz more than 2.4 GHz, and 6 GHz even more.
2. **Twice the distance: only a quarter of the power arrives.**

| Band | Good | Bad |
| --- | --- | --- |
| **2.4 GHz** | Goes far, through walls. Every device can use it | Crowded: neighbours, Bluetooth, microwave ovens, baby phones. Only 3 channels that do not overlap |
| **5 GHz** | Many channels, fast | Shorter range. Some channels must give way to radar |
| **6 GHz** | Very much room, no old devices | Shortest range. Needs new devices (Wi-Fi 6E or 7). Requires WPA3. Open networks must use **OWE** (see Security below), WPA2 is not allowed at all |

Metal and water stop radio. A lift, a filled bookshelf, a fish tank or a crowd of people (who are mostly water) all make shadows.

**Where does the access point hang?** Below the ceiling, not above it. A metal ceiling or a metal cabinet keeps the radio inside, like a cage. If the box must be hidden, use **external antennas** below the panels, or a panel of plastic under it, which lets radio through.

**Five things that happen to waves** (exams ask for the names):

| Name | What happens | Example |
| --- | --- | --- |
| **Absorption** | The material swallows the energy | Concrete, water, people |
| **Reflection** | The wave bounces off | Metal, mirrors, coated glass |
| **Refraction** | It bends when it enters another material | Glass, water |
| **Diffraction** | It bends around an edge | Corner of a house, a pillar |
| **Scattering** | It breaks into many directions | Leaves, dust, rough walls |

**Which wall is the worst?** At 5 GHz, from light to heavy: **plasterboard** (a few dB), **brick**, then **reinforced concrete**, which takes by far the most, also because of the steel in it. Behind such a wall, plan an own access point in the room.

**Multipath:** through reflections, several copies of the signal arrive, each a little later. Old Wi-Fi (a, b, g) suffered from this. Since 802.11n, several antennas (**MIMO**) even use the different ways to send more data.

### Channels

A band is divided into **channels**, like lanes. In 2.4 GHz there is a trap: the channels are 5 MHz apart, but a signal is 20 MHz wide. So neighbours overlap:

```text
channel  1    2    3    4    5    6    7    8    9    10   11
        [====== 1 ======]
                                 [====== 6 ======]
                                                          [====== 11 ======]
```

**Among channels 1 to 11, only 1, 6 and 11 do not touch each other.** Use only these three. A "clever" channel 3 disturbs both 1 and 6, and is disturbed by both. (Europe has 13 channels, the USA normally 11, and channel 14 is only for old devices in Japan. Some European plans use 1, 5, 9, 13. But 1, 6, 11 is still the safe choice, because the neighbours use it too. The country decides which channels and which power are allowed: the **regulatory domain**. A wrong country code breaks the law, and visitors may not see your network.)

**The access point must fit the country, too.** The hardware is built for one region (**regulatory domain**). If the controller is set to another country, the radios stay off, and the log says `regulatory domain mismatch` or similar. Exchange the access point. Never set a wrong country, because it is against the law there.

**These bands are unlicensed.** Nobody needs a personal permission to send there. The price: you share the air with all neighbours, and nobody protects you from them. The rules for power and channels are still valid.

Two kinds of disturbance:

- **Same channel** (co-channel): both hear each other and take turns. Everybody gets less, but nothing breaks.
- **Overlapping channel** (adjacent): both do not understand each other and talk at the same time. Frames are lost. This is worse.

**Think in three dimensions.** Radio also goes through floors and ceilings. So the access point on the floor above should not have the same channel as the one directly below it. Shift the channel plan by one from floor to floor.

**Channel width.** You can join channels: 20, 40, 80, 160 and, with Wi-Fi 7, 320 MHz. Twice the width is about twice the speed, but half as many separate channels are left. In 2.4 GHz always use **20**. In an office with many access points, use 20 or 40 in 5 GHz. At home, 80 is fine. Each doubling also collects twice the noise (3 dB), so the range gets shorter.

**The channels in numbers** (USA. Other countries allow fewer):

| Band | Channel numbers | Radar (DFS)? | Channels at 20 / 40 / 80 / 160 MHz |
| --- | --- | --- | --- |
| 2.4 GHz | 1 to 11 | No | 3 / 1 / - / - |
| 5 GHz, lower | 36 to 48 | No | 4 / 2 / 1 / - |
| 5 GHz, middle | 52 to 144 | **Yes** | 16 / 8 / 4 / with the lower part 2 |
| 5 GHz, upper | 149 to 165 | No | 5 / 2 / 1 / - |
| 6 GHz | 1 to 233 | No | 59 / 29 / 14 / 7 |

The numbers go up in steps of 4 for 20 MHz: 36, 40, 44, 48.

**DFS** (dynamic frequency selection): channels 52 to 144 are also used by weather and aircraft radar. The access point must listen before it uses them, and must leave at once when it hears radar. For users, it looks like a sudden short loss of Wi-Fi. **TPC** (transmit power control): the devices use only as much power as they need. Both rules come from the standard **802.11h**.

**6 GHz has rules for the place.** The common devices are **low power indoor** (LPI): they may be used only **inside** buildings, because radio links of others already use this band. Outside, only device classes that are allowed there may send. For a garden or yard, take weatherproof access points, and channels that your country allows outside.

### Generations

| Name | Standard | Bands | Highest speed on paper | Remark |
| --- | --- | --- | --- | --- |
| | 802.11b | 2.4 | 11 Mbit/s | 1999 |
| | 802.11a | 5 | 54 Mbit/s | 1999 |
| | 802.11g | 2.4 | 54 Mbit/s | 2003 |
| **Wi-Fi 4** | 802.11n | 2.4 and 5 | 600 Mbit/s | Several antennas (MIMO) |
| **Wi-Fi 5** | 802.11ac | 5 | 6.9 Gbit/s | |
| **Wi-Fi 6 / 6E** | 802.11ax | 2.4 and 5 / also 6 | 9.6 Gbit/s | Made for many devices at once (OFDMA) |
| **Wi-Fi 7** | 802.11be | 2.4, 5 and 6 | 46 Gbit/s | Uses several bands at once (MLO), 320 MHz |

The speed on paper is for one perfect device with many antennas. In reality, expect **about half of the connected rate**, shared by all. A laptop near a Wi-Fi 6 access point often gets 600 to 900 Mbit/s.

**Where does the higher speed come from?** One part is **QAM**: how many bits fit into one signal.

| Wi-Fi | QAM | Bits per symbol |
| --- | --- | --- |
| 5 (ac) | 256 | 8 |
| 6 (ax) | 1024 | 10, that is 25 % more |
| 7 (be) | 4096 | 12 |

The more steps, the closer they lie together, and the less noise is allowed. 1024-QAM needs an SNR of about 35 dB. So you get it only near the access point.

**MIMO:** several antennas send several streams at the same time. **MU-MIMO:** to several devices at once. **OFDMA** divides one transmission into parts for many small messages, like one truck with parcels for twenty houses instead of twenty trips.

**Both ends decide.** An access point may have four antennas (written 4x4), but most phones and laptops have **two**. So their link uses two streams, about half of the big number on the box. The other antennas are not useless: with MU-MIMO they serve other devices in the same moment.

**What is new in Wi-Fi 6 and 7?**

- **OFDM and OFDMA.** Both divide a channel into many small subcarriers. With **OFDM** (older), one device gets the whole channel for its turn. With **OFDMA**, several devices share it at the same moment.
- **BSS colouring:** each access point marks its frames with a number, the "colour". A device recognizes a weak frame of the neighbour on the same channel, and may speak anyway.
- **Target wake time (TWT):** device and access point agree when to talk next. In between, the device sleeps. Sensors live longer with one battery.
- **MLO** (multi-link operation, Wi-Fi 7): one connection uses two or more bands **at once**. A normal device uses only one band at a time.

Two bands at once bring three things: more **speed** (both are added), less **waiting** (send on the band that is free first), and more **safety** (one band is disturbed, the other carries on).

### Names: SSID, BSSID, ESSID

| Word | Meaning |
| --- | --- |
| **SSID** | The name of the network that you see: `office` |
| **BSSID** | The MAC address of one radio of one access point. It distinguishes ten access points with the same name |
| **BSS** | One access point with its devices |
| **ESS** (its name: ESSID) | All access points with the same name and the same security. For the user, it is one network |

**Why does a Wi-Fi frame carry three addresses?** On the cable, two are enough. In the air, a frame from your laptop to a server needs: the **receiver** in the air (the access point, its BSSID), the **sender** (the laptop) and the **final target** (the server). The access point receives the frame, but it is not the target. On the cable, it then sends a normal frame from laptop to server.

The access point changes only the **frame**, from Wi-Fi to Ethernet. The IP packet inside stays the same, with its addresses and its TTL.

**Hidden SSID:** the access point does not announce its name. This is no protection. Every device that connects says the name aloud, and laptops ask for it everywhere.

### Kinds of networks

| Kind | Description |
| --- | --- |
| **Infrastructure** | All talk to an access point. The normal case |
| **Ad hoc** | Devices talk directly, without an access point |
| **Wi-Fi Direct** | Two devices connect directly, without access point and router. One of them plays the access point. For example phone to printer, or screen to TV |
| **Mesh** | Access points pass the data on by radio, where no cable can be laid. Only some have a cable. If the way to the next access point (**backhaul**) uses the same radio as the devices, everything is sent twice, and about half of the speed is lost at each step. A separate radio for the backhaul avoids this |
| **Point-to-point** | Two antennas look at each other, for example between two buildings |

In a mesh, the access point **with** the cable is called the **root access point** (root AP).

**What about the small "Wi-Fi extender" for the socket?** A **range extender** (repeater) listens to your Wi-Fi and says everything again, louder. That is easy: no cable. But every word is said twice in the same air, so only about **half the speed** is left. And it can only repeat what it hears well: place it halfway, not in the dead corner. Better where possible: a second access point **with a cable**. It gives the full speed.

**A machine has only a network socket, and there is no cable?** A **wireless client bridge** (Wi-Fi to Ethernet adapter) joins the Wi-Fi like a laptop, and offers the machine an Ethernet port. It is the opposite of an access point.

### Joining, step by step

```mermaid
sequenceDiagram
  participant C as Laptop
  participant A as Access point
  A-->>C: Beacon, 10 times per second: "I am lab-wifi, WPA2"
  C->>A: Probe request: "Is lab-wifi here?" (active search)
  A->>C: Probe response
  C->>A: Authentication (only a formality with WPA2)
  A->>C: OK
  C->>A: Association: "I want to join, I can do these speeds"
  A->>C: OK
  Note over C,A: 4-way handshake: both prove that they know the password, and make fresh keys
  Note over C,A: From now on, everything is encrypted
  C->>A: DHCP: "I need an address"
```

This is the log of our simulated laptop. The parts are the same as in the picture:

```console
wlan0: SME: Trying to authenticate with 02:00:00:00:00:00 (SSID='lab-wifi' freq=2437 MHz)
wlan0: Trying to associate with 02:00:00:00:00:00 (SSID='lab-wifi' freq=2437 MHz)
wlan0: Associated with 02:00:00:00:00:00
wlan0: WPA: Key negotiation completed with 02:00:00:00:00:00 [PTK=CCMP GTK=CCMP]
wlan0: CTRL-EVENT-CONNECTED - Connection to 02:00:00:00:00:00 completed [id=0 id_str=]
```

`02:00:00:00:00:00` is the BSSID. `freq=2437` MHz is channel 6. `PTK` is the key for this laptop alone, and `GTK` the group key for broadcasts. `CCMP` is the encryption (AES). **Each line proves one step.** If the log stops at "Trying to associate", the password was not even tested yet.

**What stays readable in spite of WPA2 or WPA3?** Only the **content** of the data frames is encrypted. Everybody with a radio can still see the MAC addresses of client and access point, and the size and time of each frame.

**The 4-way handshake in plain words.** Both know the password, but nobody may say it aloud, because everybody can hear the radio. So the access point sends a random number, and the laptop another one. Both mix the numbers with the password and get the same secret key. Then each one sends a proof that only somebody with this key can make. The password itself never goes through the air.

**The four messages, one by one:**

1. The access point sends its random number (**ANonce**).
2. The device sends its own random number (**SNonce**), and a **proof** (MIC) that it knows the secret.
3. The access point sends **its** proof, and the key for broadcasts (**GTK**).
4. The device confirms.

If you see messages 1 and 2 again and again, but never 3, the access point could not verify the proof. Nearly always, the passwords are different.

With the names: the shared secret is the **PMK** (pairwise master key). With WPA2-Personal, it is calculated from password and SSID. With Enterprise, it comes from the login. From the PMK, the two random numbers (**ANonce**, **SNonce**) and both MAC addresses, both calculate the **PTK**, the key for this connection.

**With WPA3,** a step comes before: **SAE**, a conversation in which both prove that they know the password, and get a **fresh** PMK. Then the 4-way handshake follows as before. But a recording of it is now useless for guessing.

### Security

The table is full of short names. They are easy if you know who belongs to whom. **RC4** and **AES** are recipes for encryption: the old, broken one and the good one of today. **TKIP** and **CCMP** are the ways in which Wi-Fi uses a recipe: TKIP uses RC4, CCMP uses AES.

| Name | Encryption | Use it? |
| --- | --- | --- |
| **Open** | None | Only for guests, together with other protection |
| **OWE** ("Enhanced Open") | Yes, but without a password | Better for guests |
| **WEP** (1999) | RC4, broken | Never. It can be cracked in minutes, see below |
| **WPA** (2003) | TKIP | Never. It was an emergency repair of WEP |
| **WPA2** (2004) | **AES (CCMP)** | Yes, with a long password |
| **WPA3** (2018) | AES. Personal: with **SAE**. Enterprise: 802.1X, on request with 192-bit security (GCMP-256, a stronger way to use AES than CCMP) | Yes, whenever the devices can do it |

**OWE has a limit:** it encrypts, but nobody proves who he is. You do not know whether the access point is the real one. So a false access point with the same name (**evil twin**) is still possible.

**Why is WEP broken?** WEP mixes the fixed key with a small number that changes with each packet, the **initialisation vector** (IV). This number has only 24 bits, and it is sent readable. So in a busy network, the same number soon comes again. An attacker collects packets with weak and repeated numbers, and calculates the key from them. A longer password does not help, because the fault is in the method.

A password for WPA2 or WPA3 has **8 to 63 characters**. (WPA2 also accepts the finished key itself, as 64 hexadecimal digits.) With WEP or TKIP, a network is also limited to the speed of 802.11g, 54 Mbit/s: the faster standards demand AES.

**WMM must stay on.** This is the QoS of Wi-Fi. The fast rates of Wi-Fi 4 and later need it. If somebody switches it off, the devices fall back to the old rates of at most **54 Mbit/s**.

Two ways to prove who you are:

- **Personal** (PSK, pre-shared key): one password for all. Good for homes. When somebody leaves the company, you would have to change it everywhere.
- **Enterprise** (802.1X): each person has an own account or certificate, and a central server (**RADIUS**) checks it. You can lock out one person. See [802.1X](/networking/31-local-attacks/).

**Something in between: one Wi-Fi name, but an own key for each device.** Makers call it iPSK, MPSK or PPSK. It is good for printers and sensors that cannot do 802.1X. You can block one key alone, and each key can lead into an own VLAN.

**Why is WPA3 better?** With WPA2, an attacker can record the 4-way handshake and then try millions of passwords at home. A short password falls in hours. **SAE** (WPA3-Personal) allows only one guess per live conversation with the access point. And even if the password is known later, old recordings stay secret (**forward secrecy**). WPA3 also requires protected management frames (**PMF**, 802.11w), so nobody can throw your devices out with forged "please disconnect" messages.

**KRACK (2017)** was a hole in the 4-way handshake of WPA2: an attacker makes a device install a used key **again**. The attack is mostly against the **devices**, so phones and laptops need the update, not only the access points. Replace devices that get no updates, or put them into an own network.

**The setting for PMF** (protected management frames) has three values. **Off.** **Optional**: both kinds of devices may join. **Required**: devices that cannot do 802.11w stay outside. Pure WPA3 needs *Required*. The transition mode with WPA2 uses *Optional*.

**Against noise, no encryption helps.** In **jamming**, a strong transmitter fills the channel with noise. That is an attack on layer 1, so WPA3 and PMF change nothing. Find the source with a spectrum analyser, change the channel or the band, and give important devices a cable.

**Transition mode** (WPA2 and WPA3 together) helps old devices, but an attacker can lure devices to the weaker one.

Other words:

- **WPS:** connect by pressing a button or with an 8-digit PIN. The PIN is checked in two halves, so about 11,000 tries are enough, and then the device tells the attacker the password, however long it is. Switch it off.
- **Client isolation:** the access point does not pass frames from one device to another. Good for guests: they reach the internet, but not each other.
- **MAC filter:** a list of allowed devices. A MAC address can be copied with one command. This is no protection.
- **Captive portal:** the web page that hotels show before you may go online.
- **Evil twin:** a false access point with the same name. Your phone cannot see the difference if the network has no password or a known one. Certificates (Enterprise) and VPN help.

**The QR code for the guest Wi-Fi** contains the name, the kind of security and the password as **readable text**. Whoever has a photo of it has the password. So use it only for the guest network, and change that password from time to time.

**Your phone helps the attacker.** It joins a saved **open** network by itself, only because the **name** fits. So the evil twin needs nothing but the same name. Delete open networks after the journey, and switch off "connect automatically".

**How does the login page open by itself?** The device asks the DNS for a test name and fetches a small test page by `http`. The network catches this and sends it to the login page. So even **before** the login, some things must be allowed: DHCP, DNS and the address of the login page. If DNS is forbidden there, the page never appears.

**The login page and an always-on VPN block each other.** The page lets the VPN out only after the login. And the VPN program lets nothing else out, so the page never opens. Two ways out: many VPN programs can detect such a page and allow it for a short time. Or use the hotspot of your phone.

**A certificate warning in place of the login page?** You opened a page with `https` first. The hotel cannot show the certificate of your bank, so the browser warns. Do not accept it. Open a page with `http://`, for example `http://neverssl.com`, log in, and try again. If the warning stays, stop.

**The login page does not encrypt the radio.** In an open network, everybody nearby can still read what is not encrypted by itself.

### Access points in a company

| Kind | How it works | For |
| --- | --- | --- |
| **Autonomous** (fat) | Each one is configured alone | One to five |
| **Lightweight** (thin) with a **controller** (WLC) | The access point has only the radio part. The controller gives channels, power, names and security to all | Offices, hospitals |
| **Cloud-managed** | The same, but the controller is a website of the maker | Many small branches |

**Split MAC: who does what?** The work of layer 2 is divided between the lightweight access point and the controller:

| Access point: what must happen at once | Controller: what needs an overview |
| --- | --- |
| Beacons, answers to searching devices | Login and security rules |
| Confirmations (ACK), repeats | Joining and **roaming** |
| Sending, receiving, encrypting | Channels and power of all access points (**RRM**) |
| | QoS (quality of service: which data goes first, [QoS and multicast](/networking/39-qos-and-multicast/)), configuration, firmware |

**Both need the same software.** After you update the controller, each access point loads the fitting image and restarts, before it serves anybody. For some hundred access points, this can take long. So load the image onto the access points **before** (*pre-download*), then restart the controller, or update them in groups (*rolling upgrade*).

**RRM** (radio resource management) chooses channels and power by itself. If one access point fails, its neighbours speak louder and close the gap.

Both talk by **CAPWAP**, in two tunnels: UDP port **5246** for control, **always encrypted** (with DTLS, the form of TLS for UDP, [TLS](/networking/27-tls/)), and UDP **5247** for the data of the users, normally **not** encrypted.

**The tunnel makes the frames bigger.** CAPWAP puts own headers around each frame. A full packet of 1500 bytes no longer fits into a way with a small MTU. The cure is a smaller TCP MSS for the devices, set at the controller or access point.

**Can the data tunnel be encrypted, too?** Yes, also with DTLS. It is normally off, because it costs power in the access point and the controller, and in the office the cable is trusted. Switch it on for access points that reach the controller over the internet.

**How does an access point find its controller?** It asks by broadcast in its own subnet, tries the address of its last controller or one that you typed in, looks at **DHCP option 43** (an extra field in the DHCP answer, in which the administrator writes the address of the controller, [DHCP](/networking/20-dhcp/)), and asks DNS for `CISCO-CAPWAP-CONTROLLER.` plus the own domain, which it learned by DHCP, for example `CISCO-CAPWAP-CONTROLLER.example.com`. If it finds none, it searches again and again, restarts, sends no network name and serves nobody.

**No access point joins any more? Look at the clock.** Access point and controller check each other's certificates. If the clock of the controller is wrong, a certificate is "not yet valid" or "expired", and all are refused. So check time and NTP on the controller first.

**Where can the controller live?** As an own device or virtual machine in the data centre (centralized), inside a switch (embedded), inside one of the access points (small offices), or in the cloud. With **cloud** management, only the settings go to the cloud. The data of the users stays local. If the internet fails, the Wi-Fi goes on, but you cannot change anything.

**And if the controller dies?** Two ways to prepare:

| | How | What users notice |
| --- | --- | --- |
| **N+1** | One spare controller for several. Each access point knows a *primary* and a *secondary* name and must log in at the second one | Off for a minute or more |
| **SSO pair** (stateful switchover) | Two controllers as twins. The second one always has a copy of the configuration, the access points and the users | Almost nothing |

You can enter a **primary, secondary and tertiary** controller at each access point. If the fields are empty, it joins any controller that it finds, often the one with the least load. So the access points spread without a plan.

Two ways for the **data of the users**:

- **Central switching:** all user data goes through the tunnel to the controller, and leaves there. All rules are in one place.
- **Local switching** (FlexConnect): the access point puts the data directly into the local switch. Good for branches, and it goes on working when the line to the controller breaks. One trap: with 802.1X, new devices cannot log in if the RADIUS server is behind the broken line. Put a small RADIUS server into the branch. With a shared password, new devices still can.

**With local switching, the VLAN must exist at the branch.** The access point needs the table "this WLAN = VLAN 20" (*VLAN mapping*), also for a VLAN that RADIUS gives. The switch there must know the VLAN and allow it on the port of the access point. And the VLAN needs a gateway and DHCP. If one is missing, the user has Wi-Fi, but no address.

Modes of a Cisco access point that exams like to ask: **local** (normal service), **FlexConnect**, **monitor** (only listens for foreign access points), **sniffer** (records packets), **rogue detector**, **bridge/mesh**, and **SE-Connect** (measures disturbance).

**Sniffer** in one sentence more: the access point listens to one channel and sends all captured frames to a computer with Wireshark.

A **rogue detector** has its radio off. It listens on the **cable** for MAC addresses that others heard in the air. So it finds out whether a foreign access point hangs in *your* network.

**You have found a foreign access point. Where does it hang?** Its address on the cable is usually nearly the same as its BSSID in the air: the same beginning, only the last digits differ a little. Search it on the switch with `show mac address-table`, follow it from switch to switch to the port of the user, and **shut that port**. Then go there.

**The system can also fight back, but be careful.** This is called **containment** (part of a **WIPS**, a wireless intrusion prevention system). It sends forged "you are logged out" frames to the clients of the foreign access point. If this is only the network of a neighbour, you disturb him, and in many countries this is forbidden. So first find out whose it is. Act only against access points that hang on **your** cable or fake **your** name.

**Which port on the switch?** First three words that the page about [VLANs](/networking/11-vlans/) explains: a **VLAN** is a separate network on the same switch, an **access port** belongs to one of them, and a **trunk** carries several over one cable. See [VLANs](/networking/11-vlans/).

```mermaid
flowchart LR
  ap["Lightweight<br/>access point"] ---|"access port"| sw["Switch"]
  sw ===|"trunk, several cables<br/>as one bundle (LAG)"| wlc["Controller<br/>(WLC)"]
  ap -. "CAPWAP tunnel" .- wlc
```

- Lightweight access point with central switching: **access port**. All names travel inside the tunnel.
- Autonomous access point, or FlexConnect with several names: **trunk**, because each name has its own VLAN.
- **Controller: trunk**, because the data of all VLANs comes out there. Usually several cables form a bundle, a **LAG** (link aggregation group, [Loops and bundles](/networking/12-loops-and-bundles/)). Older Cisco controllers (AireOS) need the bundle **without** a protocol (`channel-group 1 mode on`). The newer Catalyst 9800 can also use LACP (the protocol with which both ends agree on the bundle, [Loops and bundles](/networking/12-loops-and-bundles/)).

**The interfaces of a Cisco controller:**

| Interface | For |
| --- | --- |
| **Management** | Administration, and talking to access points and RADIUS servers |
| **Virtual** | A dummy address, equal on all controllers. For the login page and roaming |
| **Service port** | A separate socket for administration when the network is broken (out-of-band) |
| **Dynamic** | One for each user VLAN: VLAN number, IP address, gateway, DHCP server. Each WLAN is connected to one |

**One subnet is too small for all guests?** An **interface group** (VLAN pooling) connects one WLAN with **several** VLANs. The controller spreads the devices over them.

**Roaming.** You walk through the building with a phone call. **The device decides** when it changes to the next access point, not the network. Some devices hold on to a far one for too long (**sticky client**). Helpful: overlap of the cells of about 15 to 20%, not too much power, and the standards 802.11k (list of neighbours), 802.11v (suggestion to change) and 802.11r (fast change of the keys). **Band steering** pushes devices that can do 5 GHz away from 2.4 GHz. (The device may ignore this, for example if its 5 GHz signal is too weak.)

**What makes a device change?** Its own limit. The signal of the present access point becomes too weak, frames must be repeated, or the speed falls. Only then does it look for a better one.

**Why does the call break in a company network?** With WPA2/WPA3 Enterprise, each new access point means a full login at the RADIUS server. This can take some hundred milliseconds. Then comes the 4-way handshake. **802.11r** prepares the keys before the change. **PMK caching** and **OKC** remember the key of the first login, so the full login is not repeated.

**Old devices do not see the network any more after you switched on 802.11r?** They do not understand the new word (**FT**) in the beacon. Use the *adaptive* or *mixed* mode, or an own WLAN for the devices that can do it.

If the user walks to an access point of **another controller** with another subnet (**layer 3 roaming**), the old controller becomes the **anchor**, the new one the **foreign** controller. The data goes through a tunnel between both. So the laptop keeps its address, and the call does not break.

**The same trick for guests: the guest anchor.** Guests should not touch the inside of the company at all. So the inner controller packs their data into a tunnel and carries it to a second controller, the **anchor**, in the DMZ (the separate zone at the firewall). There the guests get their address and their gateway, and from there they only go to the internet. For the guest, it looks normal. For the inner network, there is nothing but a tunnel.

### Signal: how much is enough?

```bars
title Signal strength in dBm. The numbers are negative: closer to 0 is better
-50 dBm | 100 | excellent | green
-65 dBm | 70 | good for calls | green
-75 dBm | 45 | slow, breaks up | orange
-85 dBm | 20 | hardly usable | red
```

The strength is measured in **dBm**, and the values are negative. Nearer to zero is better. 3 dB more is double the power.

| Signal (RSSI) | Meaning |
| --- | --- |
| −30 dBm | Directly at the access point |
| −50 | Excellent |
| **−67** | **The limit for calls and video** |
| −70 | Web and mail work |
| −80 | Unreliable |
| −90 | Nothing works |

**SNR** (signal to noise ratio) is as important: how much louder is the signal than the noise? Signal −65 and noise −90 give 25 dB. You want at least 25 for calls, and 20 for data. A loud signal in a loud room does not help.

**Another access point counts like noise.** Then the word is **SINR** (signal to interference and noise ratio). Signal −60, and another access point on the same channel with −72: that is only 12 dB, although the room is "quiet".

**Antennas:** **omnidirectional** ones send in all directions, like a lamp: for the middle of a room. **Directional** ones (Yagi, patch, dish) send like a torch: for a long corridor or a link between buildings. The gain is given in **dBi**. An antenna adds no power. It only takes from one direction and gives to another. The sum of transmitter and antenna is limited by law (**EIRP**).

- **EIRP** = transmitter − loss in the cable + gain of the antenna. Example: 20 dBm − 2 dB + 5 dBi = **23 dBm**, about 200 mW.
- An omnidirectional antenna with **more** gain sends flatter, like a pressed doughnut: further to the sides, but weaker directly below. Under a high ceiling, use low gain, or a directional antenna that points down.
- **Patch:** medium gain, for halls and corridors. **Dish:** the highest gain and the narrowest beam, for kilometres. Such a link needs a **free line of sight**, and even some free room around the line (the **Fresnel zone**), and exact aiming.
- **Polarization:** the wave swings upright or flat, depending on how the antenna is mounted. Both ends must be the same. Crossed antennas lose about 20 dB.

**Where are the antennas of a laptop?** In the **frame around the screen**. Two thin wires go from there through the hinge to the Wi-Fi card. If the Wi-Fi is weak **after a repair** of the screen or the card, a wire is not plugged in, or it is pinched.

**Two buildings, or one centre and many?** **Point-to-point:** a radio bridge between exactly two places, with antennas that point at each other. **Point-to-multipoint:** one centre serves several places, for example a farm with five barns. They share the speed of the centre.

**The link budget** puts all this into one line: received signal = transmitter − cable + antenna − way through the air + antenna − cable. Compare the result with the weakest signal that the receiver still understands. The difference is your reserve for rain and movement of the mast. Good is 10 to 20 dB. With 11 dB, you are at the lower end.

**Before you build:** a **site survey**. You measure with an app or a special device, and draw a **heat map**: a floor plan with colours for the signal. Three kinds: **predictive** (a program calculates from the floor plan), **passive** (walk around and only listen), and **active** (be connected, and measure speed, loss and roaming).

### Why is the Wi-Fi slow? Causes and cures

| Symptom | Cause | Cure |
| --- | --- | --- |
| Slow for all, at noon | Too many devices on one channel (**contention**) | More access points with less power, 5 and 6 GHz |
| Strong signal, but new devices are **refused**. When somebody leaves, one gets in | The radio or the network name has reached its maximum number of clients | More access points or radios. Raise the limit only with care |
| Slow in one room | Weak signal, so the device speaks slowly | Another access point, not more power |
| Short losses every now and then | Radar (DFS), microwave oven, roaming | Other channel; look at the time |
| Connected, but no internet | DHCP, VLAN, or a captive portal | Look at the address first |
| The list of networks is **empty**, but other devices beside you see networks | **Airplane mode** is on (aeroplane symbol), or the Wi-Fi key or switch is off. Airplane mode switches **all** radios off | Switch it off. Only then look at adapter and driver |
| Cannot connect at all | Wrong password, WPA3 only, MAC filter | The log of the client |
| Good signal, bad speed | Overlapping channels, noise | Analyser app: which channels are used? |

**Why not simply more power?** The access point can shout louder, but the phone cannot. Then the phone hears the access point, but is not heard. And the louder signal disturbs the neighbours. So: more access points with **less** power.

Also: more than 4 or 5 names (SSIDs) on one access point cost a lot of time, because each one sends its beacons at the slowest speed. And switch off the oldest **data rates** (1, 2, 5.5 and 11 Mbit/s): slow talkers then no longer eat the time of all others.

### Commands

| Task | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Which network, which signal? | `iw dev wlan0 link` | `netsh wlan show interfaces` | Hold Option, click the Wi-Fi symbol |
| Which networks are here? | `sudo iw dev wlan0 scan` | `netsh wlan show networks mode=bssid` | Wireless Diagnostics, Window, Scan |
| Which Wi-Fi passwords are saved? | `nmcli -s connection show NAME` | `netsh wlan show profiles` lists the names, `netsh wlan show profile name="SSID" key=clear` shows the password (line *Key Content*) | Settings, Wi-Fi, Advanced |
| Report | `journalctl -u wpa_supplicant` | `netsh wlan show wlanreport` | Wireless Diagnostics |
| Connect | `nmcli device wifi connect NAME --ask` | Settings | Settings |

**The Wi-Fi password was changed, and one laptop does not come in?** It still tries the **old** saved password. Let it **forget** the network, and join again with the new one. In Windows: Settings, *Network & internet*, *Wi-Fi*, *Manage known networks*, *Forget*. As a command: `netsh wlan delete profile name="SSID"`. On a phone: tap on the network, then *Forget*.

### Neighbours of Wi-Fi

```guess
? You pay with your phone at the counter. How far does this radio (NFC) reach?
- 10 metres
- 1 metre
+ About 4 centimetres
! This is on purpose. Nobody should be able to charge your card from the next table.
```

| Technology | Range | Used for |
| --- | --- | --- |
| **Bluetooth** | About 10 m (up to 100 m) | Headsets, keyboards. 2.4 GHz. Two devices are **paired** once, often with a PIN. It jumps between 79 frequencies |
| **NFC** | 4 cm | Paying, tickets. 13.56 MHz. The short range is a protection: nobody reads your card from across the room |
| **RFID** | Centimetres to metres | Labels on goods, door cards. The label often has no battery and gets its energy from the reader |
| **Zigbee**, Thread, Z-Wave | 10 to 100 m | Lamps, sensors. Little power, mesh |
| **LoRaWAN** | Kilometres | Sensors in fields and cities, very slow |
| **4G (LTE), 5G** | Kilometres | Mobile phones, backup line of an office. The provider owns the frequency. **SIM** or eSIM identifies you |
| **Satellite** | Everywhere | Ships, villages. High orbit: 600 ms latency. Low orbit (Starlink): 25 to 60 ms |

**Infrared** (IR) is light that we cannot see. It needs a **free line of sight**, reaches some metres, and goes through no wall and no person. You know it from the remote control of the TV.

**Zigbee cannot join the Wi-Fi.** It speaks an own protocol, so it needs a **hub** (gateway) that connects it with the IP network. The same is true for Z-Wave. Zigbee mostly works at 2.4 GHz, between and under the Wi-Fi channels. If lamps react slowly, set the Wi-Fi to 20 MHz, choose a channel far from the one of Zigbee, and put hub and router 1 to 2 m apart.

**How does LoRaWAN reach the internet?** The sensors send by radio to a **gateway**. This passes the messages over IP to a **network server**. A sensor needs so little power that its battery lasts for years.

**How does Bluetooth avoid Wi-Fi?** It notices on which frequencies Wi-Fi is sending, and leaves them out when it jumps (**adaptive frequency hopping**).

**USB 3 can disturb 2.4 GHz, too.** A fast USB disk or a badly shielded cable makes radio noise next to the socket. Then the wireless mouse jumps, and Bluetooth stutters. Move the small receiver away with a USB extension cable, or into a socket on the other side.

**Bluetooth in detail.** Connect a headset in this order: switch Bluetooth on at both, put the headset into **pairing mode** (it becomes *discoverable*), search on the laptop, select it, confirm or type the **PIN**, test the sound. **Bluetooth Classic** is a constant stream, for music. **Bluetooth Low Energy** sends short messages and sleeps in between, so a sensor runs for years on a coin cell.

**The headset is connected, but the sound comes from the loudspeakers?** Choose it as the **output device**. In Windows: click on the loudspeaker symbol, or Settings, *System*, *Sound*.

Risks: unwanted messages (**bluejacking**), stolen data (**bluesnarfing**), false requests for pairing, tracking. So: switch it off or make it invisible when you do not use it, refuse unknown requests, delete old pairings, install updates.

**RFID in detail.** A **passive** label has no battery and lives from the field of the reader: centimetres to some metres. An **active** one has a battery and sends by itself, up to about 100 m. Simple door cards always say the same number, so a cheap device can copy them. Better: cards that calculate an answer with a secret key, or card plus PIN.

**Mobile networks.**

| | 4G (LTE) | 5G |
| --- | --- | --- |
| Speed in practice | 20 to 100 Mbit/s | Several hundred Mbit/s, sometimes more than 1 Gbit/s |
| Latency | 30 to 60 ms | About 10 to 30 ms |

- **SIM or eSIM** identifies the **customer**, the **IMEI** the **device** (a stolen phone can be blocked by it). The **APN** is the name of the provider's door to the internet: if it is wrong, you can make calls, but have no data.
- **WWAN** (wireless wide area network): mobile data directly in the laptop. It needs a mobile modem (built in, or as USB stick) and a SIM with a data plan.
- Signal of a mobile router: **RSRP** is the strength (good above −90 dBm, bad below −110), **SINR** the distance from the noise (good above 13 dB, bad near 0), **RSRQ** the quality of the signal (good above about −10 dB, bad below −15). Cure: near the window, external antenna, other provider.

**A private 4G or 5G network** is possible for a harbour or a large factory. For it: large cells, own or licensed frequencies, and the **network** decides about the change of cell, not the device. Against it: high cost, more technology to run, and each device needs a SIM and a modem.

**5G uses very different frequencies.** The **low** ones go far and through walls, but are slower. **Millimetre waves** are very fast, but reach only a few hundred metres, and walls, leaves and rain stop them.

**Your phone as a router.** **Hotspot:** the phone is an access point for several devices. It needs a good password and much battery. **USB tethering:** one laptop at a cable, and the phone is charged at the same time.

**Wi-Fi calling:** the phone makes calls over Wi-Fi when the mobile signal is weak. For this, it builds an IPsec tunnel to its provider. So the firewall must let out **UDP 500 and 4500** and the DNS questions. For a clear voice, you also need good signal, WMM and fast roaming.

### Cisco: which settings belong together?

A controller has a web page. The path is always the same, and exams ask for it:

1. Create the **interface** or VLAN for the users.
2. Create the **WLAN**: profile name, SSID, VLAN.
3. Security: layer 2 `WPA2+WPA3`, key management `PSK` or `802.1X`. For 802.1X, add the RADIUS server.
4. QoS: `Platinum` for voice, `Gold` for video, `Silver` for normal data, `Bronze` for guests.
5. Switch the WLAN on.

**The same with the fields of the web page** (older AireOS controllers, WLANs, Create New; from the documentation, not run by us):

| Tab | Field | What to choose for an office with a password |
| --- | --- | --- |
| **General** | Profile Name, SSID | A name for you, and the name that users see |
| | Status | **Enabled**, at the very end |
| | Interface | The dynamic interface of the users. **Trap:** at first `management` stands there, so users would land in the administration network |
| | Radio Policy | *All*, or only one band: `802.11a only` is 5 GHz, `802.11b/g only` is 2.4 GHz. **Trap:** with the wrong one, devices of the other band do not see the name |
| | Broadcast SSID | On |
| **Security, Layer 2** | Layer 2 Security | `WPA+WPA2` (or WPA2+WPA3) |
| | WPA2 Policy, Encryption | On, **AES**. Leave TKIP off |
| | Authentication Key Management | **PSK**, format ASCII, 8 to 63 characters. In companies: `802.1X` |
| **Security, AAA Servers** (AAA: who are you, what may you do, what did you do; [Attacks on the local network](/networking/31-local-attacks/)) | Authentication Servers | The RADIUS server, only for 802.1X |
| **QoS** | Quality of Service | **Silver** (best effort) is the normal setting |
| **Advanced** | Session Timeout | After how many seconds the device must log in again |
| | Client Exclusion | Block a device for some time after several failed logins |
| | P2P Blocking Action | `Drop`: devices cannot talk to each other (client isolation) |
| | DHCP Addr. Assignment Required | No devices with an address typed in by hand |
| | Allow AAA Override | RADIUS may choose another VLAN for a person |
| | FlexConnect Local Switching | Data goes directly into the local switch |

**Session timeout and idle timeout are two things.** The first ends **every** session after its time, also an active one. The second, *Client user idle timeout*, removes a device that sent **nothing** for some minutes, for example because it slept. Guests complain about new logins all the time? Raise both, or let the login page remember the device.

**Check:** Monitor, Clients. The client must be in the state `RUN`, with an address from the right network.

**Not in the state RUN?** The state tells you where the client is stuck:

| State (the words differ by version) | The client waits for | Look at |
| --- | --- | --- |
| `Authenticating` | The login (802.1X) or the keys | Password, RADIUS |
| `IP Learn`, older: `DHCP_REQD` | An address | DHCP, VLAN |
| `Webauth Pending`, older: `WEBAUTH_REQD` | The login page | Portal, DNS before login |
| `RUN` | Nothing. All good | |

**May wireless clients manage the controller?** The option **Management Via Wireless** decides. Off means: the management pages open only from the wired side. This is the safer choice, because a guest in the Wi-Fi then cannot even see the login.

**The newer Catalyst 9800** divides this into parts: a **WLAN profile** (SSID, security) and a **policy profile** (VLAN, QoS, central or local). A **policy tag** joins both, and you give the tag to the access points. **The name is sent only by access points whose policy tag contains it.** An access point without an own tag has the `default-policy-tag`. This one contains all WLANs with the numbers 1 to 16, joined to the default policy profile. So users can land in the wrong VLAN.

In the older controllers, **AP groups** do a part of this: the same WLAN leads to another VLAN, depending on the group of the access point. In the 9800, the policy tags do it.

## Worked example

**Problem:** "In the meeting room, every video call breaks up. At my desk it's fine."

1. **Is it the Wi-Fi?** A laptop with a cable in the same room has no problems. So yes.
2. **Signal** in the room, during a call: −62 dBm. That is good. So it is not the distance.
3. **Channels.** The scan shows: own access point on channel 6, signal −62. Three foreign networks on channels 4, 5 and 8, at −60 to −70. They overlap ours, and they are equally loud. Noise!
4. **Band.** Why is the laptop in 2.4 GHz at all? The settings show that 5 GHz is switched off on this access point. Somebody did it two years ago because of one old scanner.
5. Switch on 5 GHz with 40 MHz width on a free channel. The laptop moves over by itself.
6. **Check:** during the next call, `iw dev wlan0 link` shows a frequency above 5000, and the call is clean.

A stronger access point would not have helped. The problem was other people's noise, not a weak voice.

## Demo lab

Linux can simulate Wi-Fi cards, with a real access point and a real client. Install once: `sudo apt install hostapd wpasupplicant iw`, and then `sudo systemctl disable --now hostapd` (we start our own). In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`:

1. `sudo ./08-wifi/setup.sh`, and wait 10 seconds.
2. **The access point:**

   ```console
   $ on ap iw dev
   phy#0
   	Interface wlan0
   		ifindex 3
   		wdev 0x1
   		addr 02:00:00:00:00:00
   		ssid lab-wifi
   		type AP
   		channel 6 (2437 MHz), width: 20 MHz, center1: 2437 MHz
   		txpower 20.00 dBm
   ```

   `phy#0` is the radio, `ifindex` and `wdev` are internal numbers, `addr` is the BSSID, `type AP` the role, then the channel with its width and centre, and the power: 20 dBm are 100 milliwatts. (Some lines about waiting packets follow.)
3. **The laptop.** (`Not connected.` means: wait some seconds and try again.)

   ```console
   $ on laptop iw dev wlan0 link
   Connected to 02:00:00:00:00:00 (on wlan0)
   	SSID: lab-wifi
   	freq: 2437.0
   	RX: 6941 bytes (77 packets)
   	TX: 950 bytes (10 packets)
   	signal: -30 dBm
   	rx bitrate: 52.0 MBit/s MCS 5
   	tx bitrate: 52.0 MBit/s MCS 5
   	bss flags: short-slot-time
   	dtim period: 2
   	beacon int: 100
   ```

   | Line | Meaning |
   | --- | --- |
   | `Connected to` | The BSSID of the access point |
   | `freq` | 2437 MHz is channel 6. Channel 1 is 2412, and each channel adds 5 |
   | `RX`, `TX` | Received and sent since the connection began |
   | **`signal`** | Here always −30, because the radio is simulated |
   | **`rx bitrate`, `tx bitrate`** | The speed on the radio at this moment. It falls when the signal gets weaker. `MCS` is the number of the coding: higher is faster and needs a better signal |
   | `beacon int: 100` | A beacon about every 100 milliseconds |
   | `dtim period: 2` | Sleeping devices wake up at every second beacon to fetch broadcasts |
   | `bss flags` | Short waiting times between frames |

   **How does a sleeping phone get its messages?** It tells the access point "I sleep", and the access point keeps the packets for it. Every beacon carries a list, the **TIM** (traffic indication map): "for these devices, something is waiting". The phone wakes for a moment, reads the list, and fetches its packets or sleeps on. Broadcasts for everybody are sent after each DTIM beacon. Many access points also answer ARP questions **for** their devices (**ARP proxy**). So this broadcast does not go through the air, and the phones sleep longer.
4. `on laptop ping -c 2 10.8.0.1`
5. **Who is connected?** `on ap iw dev wlan0 station dump` lists each client: `signal`, `tx retries` (repeats: much of it means disturbance), `connected time`, `authorized: yes`.
6. **The log of the join:** `sudo journalctl -u netlab-wpa -o cat | tail -8` (`-u` chooses the service, `-o cat` shows only the text). Find the five lines from the section "Joining".
7. The configuration of the access point is a short file. `cat 08-wifi/hostapd.conf`: `ssid`, `channel`, `hw_mode=g` (2.4 GHz), `wpa=2` (WPA2), `wpa_key_mgmt=WPA-PSK` (one password), `rsn_pairwise=CCMP` (AES). Also: `interface` is the radio card, `driver=nl80211` the normal way in which Linux talks to Wi-Fi cards, `ieee80211n=1` switches Wi-Fi 4 on, and `wpa_passphrase` is the password.
8. `sudo ./08-wifi/teardown.sh`

## Exercises

**Recall**

1. Which channels do you use in 2.4 GHz, and why?
2. What is the difference between an SSID and a BSSID?
3. Which signal do you need for calls?

**Apply**

4. Three access points stand in a row in one corridor. Give each a 2.4 GHz channel. A fourth one is added at the end. Which channel does it get?
5. The signal is −68 dBm, and the noise −85 dBm. What is the SNR, and is it enough for calls?
6. Look at the log of the lab again. Which line proves that the password was right?

**Troubleshoot**

7. A laptop shows full bars, but the address 169.254.9.9. Is it a Wi-Fi problem?
8. New sensors do not find the network. Phones do. The network was changed to 5 GHz last week. Explain.
9. Since the move to WPA3, two old printers are offline. Which options do you have?

**Design**

10. A school with 30 rooms, each with 30 tablets. How many access points do you plan, on which bands, and with which power?
11. Guests need internet, but nothing else. Describe the setup.
12. Personal or Enterprise for a company with 200 people? Give reasons.

<details>
<summary>Solutions</summary>

1. 1, 6 and 11. They are the only three that do not overlap.
2. The SSID is the name of the network. The BSSID is the MAC address of one radio.
3. −67 dBm or better, with an SNR of about 25 dB.
4. 1, 6, 11, and then 1 again, because it is far away from the first one.
5. 17 dB. Not enough.
6. `WPA: Key negotiation completed`.
7. No. The radio part works. DHCP did not answer: check the VLAN behind the access point and the DHCP server.
8. Many cheap sensors can only do 2.4 GHz. Offer a separate 2.4 GHz network for them. If the app on the phone does not find the new sensor, the phone is probably on 5 GHz: join it to the 2.4 GHz name during the setup.
9. A separate network with WPA2 in its own VLAN for old devices (best), transition mode for all (weaker), or new printers.
10. About one per room, because 30 active devices fill one access point. 5 GHz (and 6 GHz) with 20 or 40 MHz, low power so that the rooms do not hear each other, 2.4 GHz only in some of them.
11. An own SSID, connected to an own VLAN. The firewall lets this VLAN go only to the internet. Client isolation, so that guests do not see each other, a speed limit, and WPA3 or OWE.
12. Enterprise. Each person has an own login, and somebody who leaves is locked out without a new password for 199 others. It needs a RADIUS server and care for the certificates.

</details>

## Break-fix scenario

Time limit: 10 minutes. Run `setup.sh`, wait until the laptop is connected, then run `sudo ./08-wifi/break.sh`, and wait 15 seconds.

**What the user reports:** "My laptop doesn't connect to lab-wifi any more. I didn't change anything! And a colleague says that the Wi-Fi in the next office is worse since today."

Find out why the laptop cannot join, and what disturbs the neighbours. The settings of the running access point are in `/run/netlab/hostapd.conf`, and those of the laptop in `/run/netlab/laptop.conf`.

<details>
<summary>Solution</summary>

1. `on laptop iw dev wlan0 link` says `Not connected.` The log, `sudo journalctl -u netlab-wpa -o cat | tail`, shows: associated, and then

   ```text
   wlan0: WPA: 4-Way Handshake failed - pre-shared key may be incorrect
   wlan0: CTRL-EVENT-SSID-TEMP-DISABLED id=0 ssid="lab-wifi" auth_failures=1 duration=10 reason=WRONG_KEY
   ```

   So the radio works, and the password is wrong. The access point says the same from its side (`sudo journalctl -u netlab-hostapd -o cat`): `AP-STA-POSSIBLE-PSK-MISMATCH`. Somebody changed the password there: `sudo grep wpa_passphrase /run/netlab/hostapd.conf`. Either all users get the new one, or you set the old one back.
2. `on ap iw dev` shows `channel 3`. It overlaps channel 1 and channel 6, and this disturbs the neighbours. Set `channel=6` in the file again.

After editing the file with `sudo nano /run/netlab/hostapd.conf`, restart the access point by hand: `sudo systemctl stop netlab-hostapd`, then `on ap hostapd /run/netlab/hostapd.conf`. This program stays in the foreground and writes messages. That is normal: leave it running, and test in a second terminal. The laptop tries again by itself after some seconds.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which three channels in 2.4 GHz do not overlap?
- 1, 3, 5
+ 1, 6, 11
- 1, 4, 8
! Channels are only 5 MHz apart, and a signal needs 20 to 22 MHz. The usual safe distance is 5 channels.

? Which band has the longest range?
+ 2.4 GHz
- 5 GHz
- 6 GHz
! Lower frequencies go through walls more easily.

? Which signal is stronger?
+ −50 dBm
- −70 dBm
! Nearer to zero is stronger.

? What is the MAC address of an access point radio called? Type the abbreviation.
~ bssid
! The SSID is the name.

? Which method in WPA3-Personal replaced the simple pre-shared key of WPA2, so that recordings cannot be used for guessing? Type the abbreviation.
~ sae
! Simultaneous authentication of equals. The 4-way handshake still follows, but with a fresh secret from SAE.

? Which server checks the users in WPA2-Enterprise?
- DHCP
- DNS
+ RADIUS
! With 802.1X.

? Who decides that a phone changes to another access point?
- The controller
+ The phone
- The old access point
! The network can only make suggestions.

? Which standard is Wi-Fi 6?
- 802.11ac
+ 802.11ax
- 802.11be
! ac is Wi-Fi 5, and be is Wi-Fi 7.

? Two access points of the same company hear each other on channel 6. What happens?
+ They take turns, and each gets less time
- They break each other's frames all the time
- Nothing
! The same channel is shared. Overlapping channels are worse.

? Through what do a lightweight access point and its controller talk at Cisco?
- LACP
+ CAPWAP
- SNMP
! UDP 5246 and 5247.
```

## Common mistakes

- **More power as a cure for everything.**
- **80 MHz width in an office** with many access points.
- **Channels 3, 4 or 8** "because they are free".
- **Judging by the bars.** They show the signal and not the noise, the traffic or the internet.
- **One password for guests and employees.**
- **Hidden names and MAC filters as protection.**

## In production

- **Warehouses and hospitals** run on Wi-Fi: scanners, pumps, calls. Plan for the weakest device, not for the newest laptop.
- **Monitoring:** watch channel use, repeats and the number of devices for each access point, not only "is it on?".
- **Cloud and containers** have no Wi-Fi, but the home offices of your users do. "The VPN is slow" is often a Wi-Fi problem in somebody's kitchen. Ask for a test with a cable first.

## Oral questions

1. *The Wi-Fi is slow. Go.* Strong answer: cable test, signal, noise, channel, band, number of devices, then what lies behind. ([Causes and cures](#why-is-the-wi-fi-slow-causes-and-cures))
2. *Why 1, 6, 11?* Strong answer: 20 MHz wide, 5 MHz apart, difference between same and overlapping channels. ([Channels](#channels))
3. *WPA2 or WPA3?* Strong answer: offline guessing, SAE, forward secrecy, protected management frames, old devices. ([Security](#security))
4. *What happens between "I see the network" and "I have an address"?* Strong answer: beacon, authentication, association, 4-way handshake, DHCP. ([Joining](#joining-step-by-step))
5. *When does a company need a controller?* Strong answer: many access points, common settings, channels and power, roaming, central or local switching. ([Access points in a company](#access-points-in-a-company))

## Cheat sheet

| Fact | Value |
| --- | --- |
| Channels in 2.4 GHz | 1, 6, 11, with 20 MHz |
| Signal / SNR for voice | −67 dBm / 25 dB |
| +3 dB / +10 dB | Twice / ten times the power |
| Generations | n = 4, ac = 5, ax = 6, be = 7 |
| Security | WPA3 (SAE) before WPA2 (AES). Never WEP, WPA, TKIP, WPS |
| CAPWAP | UDP 5246 control, 5247 data |

| Task | Command |
| --- | --- |
| Status of my card | `iw dev wlan0 link` |
| Networks around | `sudo iw dev wlan0 scan` |
| Clients of an access point | `iw dev wlan0 station dump` |
| Log of a join | `journalctl -u wpa_supplicant` |

## Primary sources

- IEEE 802.11 (Wi-Fi), 802.11i (security), 802.1X
- [Wi-Fi Alliance: security (WPA3, Enhanced Open)](https://www.wi-fi.org/discover-wi-fi/security)
- [RFC 5415: CAPWAP](https://www.rfc-editor.org/rfc/rfc5415), [RFC 8110: OWE](https://www.rfc-editor.org/rfc/rfc8110)
- [hostapd and wpa_supplicant](https://w1.fi/), [`iw`](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html), [mac80211_hwsim](https://docs.kernel.org/networking/mac80211_hwsim/mac80211_hwsim.html)
- [Microsoft: `netsh wlan`](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/netsh-wlan)

```next
You know why a full signal can be slow, and why the solution is often a cable.
The box in the café is access point, switch, router and more at once. Five jobs in one small case. When something fails, which of the five was it? And why can the whole internet not simply walk in?
/networking/09-home-and-office/ | Home and small office
```
