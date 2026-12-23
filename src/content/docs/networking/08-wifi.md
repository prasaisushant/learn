---
title: Wi-Fi and other wireless networks
description: Radio bands and channels, how a device joins, WPA2 and WPA3, access points and controllers, and how to find out why Wi-Fi is slow.
sidebar:
  label: Wi-Fi
  order: 8
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, hostapd and wpa_supplicant 2.11, iw, with simulated radios. Signal and range cannot be simulated. These parts come from the standards and the documentation of the makers.*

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

### Radio in plain words

Radio waves have a **frequency**: how often they swing per second, in hertz. 2.4 GHz is 2.4 billion times. Two rules of nature decide everything:

1. **Higher frequency: more room for data, less range.** Walls stop 5 GHz more than 2.4 GHz, and 6 GHz even more.
2. **Twice the distance: only a quarter of the power arrives.**

| Band | Good | Bad |
| --- | --- | --- |
| **2.4 GHz** | Goes far, through walls. Every device can use it | Crowded: neighbours, Bluetooth, microwave ovens, baby phones. Only 3 channels that do not overlap |
| **5 GHz** | Many channels, fast | Shorter range. Some channels must give way to radar |
| **6 GHz** | Very much room, no old devices | Shortest range. Needs new devices (Wi-Fi 6E or 7). Requires WPA3 |

Metal and water stop radio. A lift, a filled bookshelf, a fish tank or a crowd of people (who are mostly water) all make shadows.

### Channels

A band is divided into **channels**, like lanes. In 2.4 GHz there is a trap: the channels are 5 MHz apart, but a signal is 20 MHz wide. So neighbours overlap:

```text
channel  1    2    3    4    5    6    7    8    9    10   11
        [====== 1 ======]
                                 [====== 6 ======]
                                                          [====== 11 ======]
```

**Only 1, 6 and 11 do not touch each other.** Use only these three. A "clever" channel 3 disturbs both 1 and 6, and is disturbed by both. (In Europe there are 13 channels, but 1, 6, 11 is still the safe choice. The country decides which channels and which power are allowed: the **regulatory domain**.)

Two kinds of disturbance:

- **Same channel** (co-channel): both hear each other and take turns. Everybody gets less, but nothing breaks.
- **Overlapping channel** (adjacent): both do not understand each other and talk at the same time. Frames are lost. This is worse.

**Channel width.** You can join channels: 20, 40, 80, 160 and, with Wi-Fi 7, 320 MHz. Twice the width is about twice the speed, but half as many separate channels are left. In 2.4 GHz always use **20**. In an office with many access points, use 20 or 40 in 5 GHz. At home, 80 is fine.

**DFS:** some 5 GHz channels (52 to 144) are also used by weather and aircraft radar. The access point must listen before it uses them, and must leave at once when it hears radar. This rule comes from 802.11h. For users, it looks like a sudden short loss of Wi-Fi.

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

**MIMO:** several antennas send several streams at the same time. **MU-MIMO:** to several devices at once. **OFDMA** divides one transmission into parts for many small messages, like one truck with parcels for twenty houses instead of twenty trips.

### Names: SSID, BSSID, ESSID

| Word | Meaning |
| --- | --- |
| **SSID** | The name of the network that you see: `office` |
| **BSSID** | The MAC address of one radio of one access point. It distinguishes ten access points with the same name |
| **BSS** | One access point with its devices |
| **ESS** (its name: ESSID) | All access points with the same name and the same security. For the user, it is one network |

**Hidden SSID:** the access point does not announce its name. This is no protection. Every device that connects says the name aloud, and laptops ask for it everywhere.

### Kinds of networks

| Kind | Description |
| --- | --- |
| **Infrastructure** | All talk to an access point. The normal case |
| **Ad hoc** | Devices talk directly, without an access point |
| **Mesh** | Access points pass the data on by radio, where no cable can be laid. Each step costs speed |
| **Point-to-point** | Two antennas look at each other, for example between two buildings |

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

**The 4-way handshake in plain words.** Both know the password, but nobody may say it aloud, because everybody can hear the radio. So the access point sends a random number, and the laptop another one. Both mix the numbers with the password and get the same secret key. Then each one sends a proof that only somebody with this key can make. The password itself never goes through the air.

### Security

| Name | Encryption | Use it? |
| --- | --- | --- |
| **Open** | None | Only for guests, together with other protection |
| **OWE** ("Enhanced Open") | Yes, but without a password | Better for guests |
| **WEP** (1999) | RC4, broken | Never. It can be cracked in minutes |
| **WPA** (2003) | TKIP | Never. It was an emergency repair of WEP |
| **WPA2** (2004) | **AES (CCMP)** | Yes, with a long password |
| **WPA3** (2018) | AES, with **SAE** | Yes, whenever the devices can do it |

Two ways to prove who you are:

- **Personal** (PSK, pre-shared key): one password for all. Good for homes. When somebody leaves the company, you would have to change it everywhere.
- **Enterprise** (802.1X): each person has an own account or certificate, and a central server (**RADIUS**) checks it. You can lock out one person. See [802.1X](/networking/31-local-attacks/).

**Why is WPA3 better?** With WPA2, an attacker can record the 4-way handshake and then try millions of passwords at home. A short password falls in hours. **SAE** (WPA3-Personal) allows only one guess per live conversation with the access point. And even if the password is known later, old recordings stay secret (**forward secrecy**). WPA3 also requires protected management frames (**PMF**, 802.11w), so nobody can throw your devices out with forged "please disconnect" messages.

**Transition mode** (WPA2 and WPA3 together) helps old devices, but an attacker can lure devices to the weaker one.

Other words:

- **WPS:** connect by pressing a button or with an 8-digit PIN. The PIN can be guessed. Switch it off.
- **MAC filter:** a list of allowed devices. A MAC address can be copied with one command. This is no protection.
- **Captive portal:** the web page that hotels show before you may go online.
- **Evil twin:** a false access point with the same name. Your phone cannot see the difference if the network has no password or a known one. Certificates (Enterprise) and VPN help.

### Access points in a company

| Kind | How it works | For |
| --- | --- | --- |
| **Autonomous** (fat) | Each one is configured alone | One to five |
| **Lightweight** (thin) with a **controller** (WLC) | The access point has only the radio part. The controller gives channels, power, names and security to all | Offices, hospitals |
| **Cloud-managed** | The same, but the controller is a website of the maker | Many small branches |

Cisco calls the protocol between a lightweight access point and its controller **CAPWAP**. It uses UDP port 5246 for control and 5247 for data. Two ways for the data:

- **Central switching** (split MAC): all user data goes through the tunnel to the controller, and leaves there. All rules are in one place.
- **Local switching** (FlexConnect): the access point puts the data directly into the local switch. Good for branches, and it goes on working when the line to the controller breaks.

Modes of a Cisco access point that exams like to ask: **local** (normal service), **FlexConnect**, **monitor** (only listens for foreign access points), **sniffer** (records packets), **rogue detector**, **bridge/mesh**, and **SE-Connect** (measures disturbance).

The port of the switch: a lightweight access point with central switching needs a simple **access** port. An autonomous one or FlexConnect with several names (SSIDs) needs a **trunk**, because each name is its own VLAN. See [VLANs](/networking/11-vlans/).

**Roaming.** You walk through the building with a phone call. **The device decides** when it changes to the next access point, not the network. Some devices hold on to a far one for too long (**sticky client**). Helpful: overlap of the cells of about 15 to 20%, not too much power, and the standards 802.11k (list of neighbours), 802.11v (suggestion to change) and 802.11r (fast change of the keys). **Band steering** pushes devices that can do 5 GHz away from 2.4 GHz.

### Signal: how much is enough?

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

**Antennas:** **omnidirectional** ones send in all directions, like a lamp: for the middle of a room. **Directional** ones (Yagi, patch, dish) send like a torch: for a long corridor or a link between buildings. The gain is given in **dBi**. An antenna adds no power. It only takes from one direction and gives to another. The sum of transmitter and antenna is limited by law (**EIRP**).

**Before you build:** a **site survey**. You measure with an app or a special device, and draw a **heat map**: a floor plan with colours for the signal.

### Why is the Wi-Fi slow? Causes and cures

| Symptom | Cause | Cure |
| --- | --- | --- |
| Slow for all, at noon | Too many devices on one channel (**contention**) | More access points with less power, 5 and 6 GHz |
| Slow in one room | Weak signal, so the device speaks slowly | Another access point, not more power |
| Short losses every now and then | Radar (DFS), microwave oven, roaming | Other channel; look at the time |
| Connected, but no internet | DHCP, VLAN, or a captive portal | Look at the address first |
| Cannot connect at all | Wrong password, WPA3 only, MAC filter | The log of the client |
| Good signal, bad speed | Overlapping channels, noise | Analyser app: which channels are used? |

**Why not simply more power?** The access point can shout louder, but the phone cannot. Then the phone hears the access point, but is not heard. And the louder signal disturbs the neighbours. So: more access points with **less** power.

Also: more than 4 or 5 names (SSIDs) on one access point cost a lot of time, because each one sends its beacons at the slowest speed.

### Commands

| Task | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Which network, which signal? | `iw dev wlan0 link` | `netsh wlan show interfaces` | Hold Option, click the Wi-Fi symbol |
| Which networks are here? | `sudo iw dev wlan0 scan` | `netsh wlan show networks mode=bssid` | Wireless Diagnostics, Window, Scan |
| Report | `journalctl -u wpa_supplicant` | `netsh wlan show wlanreport` | Wireless Diagnostics |
| Connect | `nmcli device wifi connect NAME --ask` | Settings | Settings |

### Neighbours of Wi-Fi

| Technology | Range | Used for |
| --- | --- | --- |
| **Bluetooth** | About 10 m (up to 100 m) | Headsets, keyboards. 2.4 GHz. Two devices are **paired** once, often with a PIN. It jumps between 79 frequencies |
| **NFC** | 4 cm | Paying, tickets. 13.56 MHz |
| **RFID** | Centimetres to metres | Labels on goods, door cards. The label often has no battery and gets its energy from the reader |
| **Zigbee**, Thread, Z-Wave | 10 to 100 m | Lamps, sensors. Little power, mesh |
| **LoRaWAN** | Kilometres | Sensors in fields and cities, very slow |
| **4G (LTE), 5G** | Kilometres | Mobile phones, backup line of an office. The provider owns the frequency. **SIM** or eSIM identifies you |
| **Satellite** | Everywhere | Ships, villages. High orbit: 600 ms latency. Low orbit (Starlink): 25 to 60 ms |

**Tethering** or **hotspot:** your phone becomes an access point and router for the laptop.

### Cisco: which settings belong together?

A controller has a web page. The path is always the same, and exams ask for it:

1. Create the **interface** or VLAN for the users.
2. Create the **WLAN**: profile name, SSID, VLAN.
3. Security: layer 2 `WPA2+WPA3`, key management `PSK` or `802.1X`. For 802.1X, add the RADIUS server.
4. QoS: `Platinum` for voice, `Gold` for video, `Silver` for normal data, `Bronze` for guests.
5. Switch the WLAN on.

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
4. `on laptop ping -c 2 10.8.0.1`
5. **Who is connected?** `on ap iw dev wlan0 station dump` lists each client: `signal`, `tx retries` (repeats: much of it means disturbance), `connected time`, `authorized: yes`.
6. **The log of the join:** `sudo journalctl -u netlab-wpa -o cat | tail -8` (`-u` chooses the service, `-o cat` shows only the text). Find the five lines from the section "Joining".
7. The configuration of the access point is a short file. `cat 08-wifi/hostapd.conf`: `ssid`, `channel`, `hw_mode=g` (2.4 GHz), `wpa=2` (WPA2), `wpa_key_mgmt=WPA-PSK` (one password), `rsn_pairwise=CCMP` (AES).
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
8. Many cheap sensors can only do 2.4 GHz. Offer a separate 2.4 GHz network for them.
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

   So the radio works, and the password is wrong. The access point says the same from its side: `AP-STA-POSSIBLE-PSK-MISMATCH`. Somebody changed the password there: `sudo grep wpa_passphrase /run/netlab/hostapd.conf`. Either all users get the new one, or you set the old one back.
2. `on ap iw dev` shows `channel 3`. It overlaps channel 1 and channel 6, and this disturbs the neighbours. Set `channel=6` in the file again.

After editing the file with `sudo nano /run/netlab/hostapd.conf`, restart the access point by hand: `sudo systemctl stop netlab-hostapd`, then `on ap hostapd /run/netlab/hostapd.conf`. The laptop tries again by itself after some seconds.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which three channels in 2.4 GHz do not overlap?
- 1, 5, 9
+ 1, 6, 11
- 2, 7, 12
! Each needs 20 MHz, and channels are only 5 MHz apart.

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

? What replaced the 4-way handshake with a guessable password in WPA3-Personal? Type the abbreviation.
~ sae
! Simultaneous authentication of equals. No offline guessing.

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
