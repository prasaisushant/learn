---
title: Time, logs and monitoring
description: NTP, PTP, SNMP, syslog, flow data, port mirroring, baselines and SIEM. See what your network does before the users call.
sidebar:
  label: Time, logs and monitoring
  order: 24
---

*Tested on Ubuntu 26.04.1 LTS with chrony 4.8, Net-SNMP 5.9.4, rsyslog 8.2512, softflowd 1.1.1 and nfdump 1.7.6. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
Mira: "Since when has it been slow?" You: "I do not know." Mira: "Was it like this last week?" You: "I do not know." Mira: "Who uses so much?" You: "..."
On this day, you decide that the network must learn to speak.
```

```guess
? Two servers write a diary. In one, the login happened at 14:03. In the other one, the theft happened at 13:58. Did the thief log in **after** the theft?
- Yes, strange
+ Perhaps one of the clocks is wrong
! Without the same time everywhere, every diary is worthless. This is why this page about monitoring begins with something boring: clocks.
```

## The basics first

### Four ways to watch a network

```cards
clock | The same time | All clocks agree. Otherwise, you cannot compare anything. (NTP)
chart | Values | "How full is the line?" Asked every minute, drawn as a curve. (SNMP)
book | Diary | "14:52 port 7 lost its connection." One line for each event. (syslog)
list | Visitor list | Who talked with whom, how long, how much? (flows)
```

Each one answers another question. A curve shows **that** something happened. The diary shows **what**. The visitor list shows **who**.

```guess
? The line has been full since 9 o'clock. You want to know **which computer** is guilty. Where do you look?
- In the curve
- In the diary
+ In the visitor list
! The curve knows only the sum. The visitor list knows each conversation: from whom, to whom, how much.
```

### Asking, or being called

```scene
title Two ways to learn that something is wrong
m chart 5,0.5 "Monitoring"
s switch 95,0.5 "Switch"
m -- s
step **Asking.** Every minute: "How are you?" "Fine." Good for curves. | m>s "how are you?" ; s>m "fine, 40 % full" green | hi m
step Between two questions, you know nothing. If something happens after one second, you learn it after a minute. | | hi m
step **Being called.** The device calls by itself: "My fan has failed!" At once. This is a **trap**. | s>m "fan failed!" red | hi s
step But: a device without electricity cannot call. So you need **both**. | m>s "how are you?" orange | hi s
```

### What is normal?

A curve alone says little. Is 60% full bad? If it has been 60% for a year: no. If it was 5% yesterday: yes!

So you must know the normal state. This is called the **baseline**. Record it **while everything is fine**. On the day of the fault, it is too late.

```boxes
title The same value, two meanings
row Every day the same
seg 60 % | 60 % | green
seg 60 % | 60 % | green
seg 60 % | today: normal | green
row Suddenly different
seg 5 % | 5 % | green
seg 5 % | 5 % | green
seg 60 % | today: look at it! | red
```

### The art of the alarm

If your phone rings fifty times each night, you will switch it off. And then the one real alarm comes. So:

> **An alarm is allowed to wake you only if you must do something now.** Everything else can wait in a list until the morning.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Mail, files and other services](/networking/25-mail-and-files/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

"The network was slow yesterday at three." Without monitoring, you can only shrug. With monitoring, you open a graph: from 14:55 to 15:20, the line to the provider was full. The flow data say: one computer uploaded 40 GB to a file service. The log says: at 14:52, somebody logged in there. All three fit together, **because all clocks show the same time**.

You cannot repair what you do not see. This page shows the four sources that every network has: time, values, messages, and flows.

## Objectives

After this page you can:

- explain NTP and its strata, read `chronyc`, and tell NTP, PTP and NTS apart
- ask a device with SNMP, and compare the versions 1, 2c and 3
- list the eight syslog levels in the right order, and calculate the priority
- say what flow data show, and compare them with a full capture
- set up a monitoring that wakes you up only if it matters

## Prerequisites

- [Look at packets with tcpdump](/networking/07-packet-capture/)
- [TCP and UDP](/networking/18-tcp-and-udp/)

## Mental model

Think of a **hospital**:

| Hospital | Network |
| --- | --- |
| The clock on every wall. All must show the same | **NTP** |
| The nurse asks every few minutes: temperature? pulse? | **SNMP polling** |
| The patient presses the red button himself | **SNMP trap** |
| The diary: "14:52 patient fell out of bed" | **Syslog** |
| The visitor list: who visited whom, how long | **Flow data** (NetFlow) |
| A video camera that records everything | **Packet capture** |

```mermaid
flowchart LR
  r1["r1<br/>router, switch, server"] -->|"syslog, UDP 514<br/>messages"| mon["mon<br/>monitoring server"]
  r1 -->|"trap, UDP 162<br/>alarm"| mon
  r1 -->|"flows, UDP 2055<br/>who with whom"| mon
  mon -->|"SNMP get, UDP 161<br/>how are you?"| r1
  r1 -.->|"NTP, UDP 123<br/>what time is it?"| mon
```

## In depth

### Time: NTP

Why is the clock so important?

- **Logs** from ten devices can only be compared with the same time.
- **Certificates** and [DNSSEC](/networking/22-dns-advanced/) have begin and end dates.
- **Logins:** Kerberos (Windows domains) refuses more than 5 minutes difference. One-time codes on the phone also depend on the time. The reason: a login ticket carries its time. So somebody who recorded one cannot use it again an hour later (**replay**).

**NTP** (Network Time Protocol, UDP 123) asks other computers for the time. The distance to the exact source is the **stratum**:

| Stratum | What |
| --- | --- |
| 0 | The clock itself: atomic clock, GPS. Not a computer in the network |
| 1 | Server directly connected to it |
| 2 | Asks stratum 1 |
| 3 to 15 | And so on |
| 16 | **Not synchronised.** Do not believe |

A client sends its own time with the question. The server adds when the question arrived and when the answer left. So the client can calculate how long the way was, and corrects by half of it. That is why it is exact to milliseconds even over the internet. The condition is that both directions need about the same time.

On the router r1, a chrony client asks our server `mon`:

```console
$ chronyc -n sources
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^* 10.9.0.10                     3   6    17     2   +557ns[  -76us] +/-  141us
```

`-n` shows addresses in place of names. The question goes to a **running** `chronyd` on this computer. In our lab the client only asks once (step 9), so for `sources` and `tracking` try your own Ubuntu computer: there chrony always runs.

| Column | Meaning |
| --- | --- |
| `M` | `^` a server, `=` a partner, `#` a clock connected to this computer |
| `S` | **`*` the chosen one**, `+` also good, `-` good but not used, `?` no answer or not enough yet, `x` wrong time |
| Stratum | Its level |
| Poll | Pause between questions as a power of two: 6 = 2⁶ = 64 s |
| **Reach** | The last 8 questions as an **octal** number. `377` = all 8 were answered. `17` = 001 111 in binary = the last 4. `0` = none |
| LastRx | Seconds since the last answer |
| Last sample | Difference to our clock, `[ ]` as measured, `+/-` possible error |

**Octal** means: only the digits 0 to 7, and each digit stands for **three bits**. 357 is 3 = 011, 5 = 101, 7 = 111, so 11 101 111. Each bit is one question, the newest is **on the right**. The one 0 says: one question, five questions ago, stayed without an answer. After that all was well.

```console
$ chronyc -n tracking
Reference ID    : 0A09000A (10.9.0.10)
Stratum         : 4
Ref time (UTC)  : Wed Dec 23 08:56:31 2026
System time     : 0.000002449 seconds fast of NTP time
Last offset     : -0.000076265 seconds
RMS offset      : 0.000076265 seconds
Frequency       : 32.217 ppm slow
Residual freq   : -0.000 ppm
Skew            : 109.169 ppm
Root delay      : 0.000276264 seconds
Root dispersion : 0.000422983 seconds
Update interval : 2.0 seconds
Leap status     : Normal
```

The most important lines: **Reference ID** (whom do I follow), **Stratum 4** (one more than the server), **System time** (how wrong am I now), **Leap status: Normal**. If there stands `Not synchronised`, the clock runs free. The others: the last and the average correction (Last, RMS offset), how fast the own clock goes wrong (Frequency: 32 millionths = 2.8 seconds per day) with its remaining error and uncertainty (Residual, Skew), the way to stratum 1 and its error (Root delay, Root dispersion), and the pause between corrections.

**How many servers?** One: you must believe it. Two: if they differ, you do not know who is right. So **at least four**, or one own that asks four. Why four? With three, two can outvote a wrong one. The fourth keeps this majority if one fails.

**The leap second:** now and then, one second is added to the world time. Some big services do not add it at once, but spread it over 24 hours (**leap smear**). During this day, they differ from the others by up to one second. So never mix both kinds in one list of servers.

**In a company**, not every device asks the internet. Two to four own servers ask outside, and all others ask these. Only a few computers need UDP 123 through the firewall, all devices agree with each other, and the time goes on when the internet is down.

**How does NTP correct a clock?** A small error: the clock runs a little faster or slower until it fits (**slew**). A large one: it jumps (**step**). A jump **back** is ugly: the same minute comes twice, logs and databases get a wrong order. **A very large difference:** a classic NTP program refuses to jump more than 1000 seconds (about 17 minutes): it believes that something is wrong, and stops. Then set the clock roughly by hand first (at Cisco `clock set 14:30:00 23 December 2026`). chrony also changes only slowly after the start, except when you tell it to jump: `sudo chronyc makestep`.

**A virtual machine wakes up in the past.** After a pause or an old snapshot, its clock shows the old time. Kerberos and certificates fail, and NTP may refuse the big jump. Set the time once by force (with chrony: `sudo chronyc makestep`). And use only **one** time source for it: the host or NTP, not both.

**In a Windows domain.** In many companies, all Windows PCs belong together: a central server, the **domain controller**, knows all users and computers ([Mail, files and other services](/networking/25-mail-and-files/)). This is another meaning of "domain" than in DNS. The PCs take the time from a domain controller, and all domain controllers follow one of them, the one with the role **PDC emulator**. So give good servers from outside to **this** one. `w32tm /query /source` shows from where a computer takes its time, `w32tm /resync` asks again. And why does it matter so much? With more than 5 minutes of difference, Kerberos, the login of the domain, refuses.

| | NTP | **PTP** (IEEE 1588) | **NTS** |
| --- | --- | --- | --- |
| Accuracy | Milliseconds, in the LAN less | Below a microsecond | Like NTP |
| How | Software | The network card and the switches measure too | NTP **with proof** that the server is real |
| For | Everybody | Mobile phone networks, stock exchanges, studios, factories | Everybody who asks over the internet |
| Port | UDP 123 | UDP 319, 320 | TCP 4460 for the keys, then UDP 123 |

**How NTS proves the server:** first the client opens a TLS connection to TCP 4460 and checks the certificate, as with a web page. There it gets keys. After that, each NTP packet carries a proof made with these keys. A hen and egg problem: to check a certificate you need the right date. A device without a battery clock starts in 1970. So it saves the last known time, or begins once with normal NTP.

**A circle that nobody sees until the power cut:** the only time server is behind a VPN, and the VPN uses certificates. After a power cut, the clock of the router is wrong. The certificate is "not yet valid", so there is no tunnel. Without the tunnel, there is no time. So give the router a time source **outside** the tunnel.

**PTP and the switches:** an ordinary switch lets a packet wait now longer, now shorter, and nobody measures it. A PTP switch helps in one of two ways. A **boundary clock** takes the time from above and is itself the clock for the devices below. A **transparent clock** writes into the packet how long it waited inside.

Set devices to **UTC** where possible. Otherwise, one hour appears twice in the logs every autumn.

**Does NTP know your time zone?** No. NTP always carries **UTC**. Each device adds its own time zone and summer time, only for showing. So if a device is wrong by *exactly* one or more hours, NTP works, and the **time zone** is set wrong. On Cisco: `clock timezone CET 1`, and `clock summer-time CEST recurring last Sun Mar 2:00 last Sun Oct 3:00`. (Without the dates, Cisco takes the rules of the USA, and in Europe the clock is wrong for some weeks in spring and autumn.)

**The clock is right, but the log lines are still in UTC?** On Cisco, `clock timezone` does not change the time stamps of the log. For local time, write: `service timestamps log datetime msec localtime show-timezone`. With many places in the world, better leave all of them in UTC.

### Values: SNMP

```scene
title SNMP: every value has a number, like a drawer in a huge cabinet
m chart 5,0.5 "Monitoring"
s router 95,0.5 "Router" "the agent"
m -- s
m>s "drawer 1.3.6.1.2.1.1.3?" blue
s>m "running for 42 days" green
```

**SNMP** (Simple Network Management Protocol) asks a device for numbers: traffic, errors, temperature, CPU. Almost everything with a network port can do it, even printers and power supplies.

| Word | Meaning |
| --- | --- |
| **Agent** | The program on the device. Listens on **UDP 161** |
| **Manager** (NMS) | The monitoring server that asks |
| **OID** | The number of one value, like a path: 1.3.6.1.2.1.1.5.0 |
| **MIB** | The book that says what each number means |
| **Get, GetNext, GetBulk, Walk** | One value, the next one, many at once, a whole branch |
| **Set** | Change a value. Dangerous, mostly switched off |
| **Trap** | The device sends a message by itself, to **UDP 162**. Without confirmation |
| **Inform** | A trap **with** confirmation: the device repeats it until the answer comes. This costs memory. From version 2c on |

**Why does an OID end with `.0`?** If there is only **one** such value on the device (its name, its uptime), you ask for it with `.0` at the end. In a table, for example of the interfaces, the last number says **which row**. Forget it, and the answer is `No Such Instance`.

**Only long numbers in your monitoring?** The MIB files of the maker are missing. Load them into the program, and the numbers become names. Everything below `1.3.6.1.4.1` belongs to companies (*private enterprises*), and `.9` behind it is Cisco.

```console
$ snmpget -v 2c -c lab-read 10.9.0.1 1.3.6.1.2.1.1.5.0
iso.3.6.1.2.1.1.5.0 = STRING: "r1"
```

`-v 2c` the version, `-c lab-read` the password (called **community**), the device, the OID. The answer: OID, kind of value, value. (`iso` is only the name for the first 1.)

`snmpwalk` with the shorter number 1.3.6.1.2.1.1 shows the whole branch "system":

```console
iso.3.6.1.2.1.1.1.0 = STRING: "Linux lab 7.0.0-48-generic #48-Ubuntu SMP ..."
iso.3.6.1.2.1.1.2.0 = OID: iso.3.6.1.4.1.8072.3.2.10
iso.3.6.1.2.1.1.3.0 = Timeticks: (524) 0:00:05.24
iso.3.6.1.2.1.1.4.0 = STRING: "admin@corp.example"
iso.3.6.1.2.1.1.5.0 = STRING: "r1"
iso.3.6.1.2.1.1.6.0 = STRING: "cellar, rack 2"
```

.1 description, .2 kind of device as a number of the maker, .3 how long the agent has been running (in hundredths of a second), .4 contact, .5 name, .6 place.

The most useful numbers:

| OID | Value |
| --- | --- |
| 1.3.6.1.2.1.2.2.1.2 | Names of the interfaces |
| 1.3.6.1.2.1.2.2.1.8 | State of the interfaces: 1 = up, 2 = down |
| 1.3.6.1.2.1.2.2.1.7 | What the administrator **wants** (`ifAdminStatus`): 1 = up, 2 = down |
| 1.3.6.1.2.1.2.2.1.14 | Errors when receiving |
| 1.3.6.1.2.1.31.1.1.1.6 | Received bytes, 64 bits |
| 1.3.6.1.2.1.31.1.1.1.10 | Sent bytes, 64 bits |

**Compare the two states.** The one that ends with `.8` is `ifOperStatus`, the real state. Wanted up and really down: perhaps a **fault**, so an alarm. Wanted down: somebody switched it off on purpose, so no alarm.

The last part of the number is the interface. In our lab, `.3` is the line to the server:

```console
$ snmpget -v 2c -c lab-read 10.9.0.1 1.3.6.1.2.1.31.1.1.1.6.3
iso.3.6.1.2.1.31.1.1.1.6.3 = Counter64: 4088
```

**Careful:** this number (*ifIndex*) can change after a restart or a new card. Then your graph suddenly shows another port. At Cisco `snmp-server ifindex persist` keeps it. Good tools find the port by its name each time.

After a download of 3 MB, the same command says 3011471. **A counter only grows.** One value alone tells nothing. The speed comes from **two** values:

```text
(3011471 − 4088) bytes × 8 / 10 seconds = 2.4 Mbit/s
```

Every monitoring program calculates exactly this. The old counters with 32 bits (`Counter32`) are full after 4 GB and start at 0 again. At 1 Gbit/s, this happens every 34 seconds. So use the 64-bit ones.

**The speed of the port has the same problem.** `ifSpeed` counts in bit/s with 32 bits and ends at about 4.29 Gbit/s. For a port with 10 Gbit/s, ask for `ifHighSpeed` (1.3.6.1.2.1.31.1.1.1.15). It counts in Mbit/s. With the wrong one, your "load in percent" is wrong.

**The versions:**

| | v1 | **v2c** | **v3** |
| --- | --- | --- | --- |
| Password | Community, **readable on the line** | Community, **readable on the line** | User with password |
| Encrypted | No | No | Yes |
| New | | GetBulk, 64-bit counters | Security |

A capture shows the problem. Version 2c:

```text
IP 10.9.0.10.54189 > 10.9.0.1.161:  C="lab-read" GetRequest(28)  .1.3.6.1.2.1.1.5.0
```

The password stands there in clear text. With version 3, tcpdump shows only `[!scoped PDU]` and unreadable bytes. Only the user name stays readable. Version 3 has three levels:

| Level | Checks the user | Encrypts |
| --- | --- | --- |
| noAuthNoPriv | Only the name | No |
| authNoPriv | Yes (SHA) | No |
| **authPriv** | Yes | Yes (AES) |

**Somebody asks with a wrong password.** The device can report this with the trap `authenticationFailure`. Many of them from one PC mean: somebody is searching your network.

```console
$ snmpget -v 3 -l authPriv -u monitor -a SHA-256 -A auth-password -x AES -X priv-password 10.9.0.1 1.3.6.1.2.1.1.5.0
iso.3.6.1.2.1.1.5.0 = STRING: "r1"
```

`-l` level, `-u` user, `-a` and `-A` method and password for the check, `-x` and `-X` method and password for the encryption.

**With a wrong community, there is no error message, only silence:** `Timeout: No Response from 10.9.0.1.` The same as with a firewall or a dead device. Remember this when you search.

A trap, as it arrives at the server ("linkDown, interface 2"):

```console
IP 10.9.0.1.41921 > 10.9.0.10.162:  C="lab-read" V2Trap(73)  .1.3.6.1.2.1.1.3.0=650710 .1.3.6.1.6.3.1.1.4.1.0=.1.3.6.1.6.3.1.1.5.3 .1.3.6.1.2.1.2.2.1.1.2=2
```

Three pairs of number and value: running time, kind of the trap (…5.3 = linkDown, …5.4 = linkUp), interface 2.

**Polling or traps?** Both. A trap is fast, but it can get lost, and a dead device sends none. Polling notices the silence.

New devices can do more: **streaming telemetry** (gNMI). The device sends values itself, every second. You also hear of **APIs** (REST): more in [Automation](/networking/40-automation/). Why is this better than asking often? With SNMP the server must ask for **each value**, and each question costs the device work. With telemetry, the device sends only what was ordered. And with an **API**, the monitoring can work with other systems: at an alarm, it calls the ticket system (**webhook**) and opens a ticket by itself.

**Who calls whom in telemetry?** **Dial-in**: the collector connects to the device and orders the values (gNMI). **Dial-out**: the device connects to the collector. That is good for devices behind a NAT, because only the collector needs an open port. The connection (gRPC) can be protected with TLS and certificates.

### Messages: syslog

```bars
title The eight levels of the diary. A small number is a large problem
0 emergency | 100 | unusable | red
1 alert, 2 critical | 85 | act now | red
3 error | 65 | broken | orange
4 warning | 50 | soon | orange
5 notice, 6 info | 30 | good to know | blue
7 debug | 10 | for programmers | gray
```

Every device writes messages: "interface down", "login failed". On the device, they disappear with the next restart. So send them to a central server: **syslog**, classic UDP **514**, better TCP with TLS on **6514**.

**The log server is a witness, so protect it.** An intruder first deletes his traces. So other people manage the log server than the servers that send to it. Devices may only add lines, and nobody can delete (**write-once** storage).

Every message has a **severity**. You must know this list by heart, for every exam:

| No. | Name | Example | Memory help |
| --- | --- | --- | --- |
| 0 | **Emergency** | System unusable | **E**very |
| 1 | **Alert** | Act now | **A**wesome |
| 2 | **Critical** | Hardware fault | **C**isco |
| 3 | **Error** | An interface went down (`LINK-3-UPDOWN`) | **E**ngineer |
| 4 | **Warning** | Configuration unusual | **W**ill |
| 5 | **Notification** (notice) | Line up or down, normal but important | **N**eed |
| 6 | **Informational** | Access list hit | **I**ce cream |
| 7 | **Debugging** | Everything | **D**aily |

At Cisco one cable fault gives **two** messages: `LINK-3-UPDOWN` for the interface itself (layer 1), and `LINEPROTO-5-UPDOWN` for the protocol on it (layer 2).

**Small number = bad.** If you set "level 4", you get 0 to 4: this level and everything worse.

The second part is the **facility**: where from? 0 kernel, 2 mail, 3 system services, 4 login, 16 to 23 `local0` to `local7` for own use. Cisco devices use `local7`.

**Two things with the name facility.** `logging facility local5` on a Cisco device sets the number **inside the packet**, and the server uses it to sort messages into files. In the text `%OSPF-5-ADJCHG`, the word `OSPF` is also called facility. But it only names the part of the Cisco software.

Both together become the **priority** (PRI) at the beginning of the packet: **facility × 8 + severity**. local4 (20), warning (4): 20 × 8 + 4 = 164. In the packet stands `<164>`.

r1 sends a message, and we look at it with `tcpdump -v`:

```console
$ sudo ip netns exec r1 logger -n 10.9.0.10 -P 514 -d -p local4.warning -t myapp "disk 91 percent full"

10.9.0.1.42119 > 10.9.0.10.514: SYSLOG, length: 113
	Facility local4 (20), Severity warning (4)
	Msg: 1 2026-12-23T08:55:20.642823+00:00 lab myapp - - [timeQuality tzKnown="1" isSynced="0"] disk 91 percent full
```

`tzKnown="1"`: the time zone is known. `isSynced="0"`: **the clock of the sender is not synchronised**. So don't trust its time fully.

`logger` writes messages: `-n` server, `-P` port, `-d` UDP, `-p` facility.severity, `-t` name of the program. In the message: version 1 of the format, time, name of the computer, program, two empty fields (process number, message type), additional data in square brackets, and the text. On the server:

```console
$ cat /run/netlab/log/network.log
Dec 23 08:55:19 10.9.0.1 local4.warning myapp disk 91 percent full
```

(The two outputs are from two runs. So the time here is a second earlier.)

UDP means: **in a jam, messages get lost, just when you need them**. And anybody can send false ones. Therefore TCP with TLS for important things. If the server is off, a good sender keeps the messages in a **queue on its disk** and sends them later, or uses a second server. TLS alone does not do this. And note: classic syslog is **readable** on the line.

**On Linux (rsyslog),** one line sends everything on: `*.* @10.1.50.10:514` with **one** `@` uses UDP, and `*.* @@10.1.50.10:514` with **two** uses TCP. The first star means all facilities, the second all severities.

**One mad device can fill the disk of the log server.** So: an own partition for logs, a limit per sender, delete old files automatically (`logrotate`), and an alarm at 80 % full.

**The disk is already full, and nothing is stored any more. What first?** (1) Make space: delete, pack or move old files. (2) Check that new messages arrive again. (3) Stop the source: which device sends so much? Repair the port that goes up and down, or shut it. Only then come the lasting measures from above.

A message of a Cisco device:

```text
*Dec 23 08:55:20.642: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/1, changed state to down
```

- `*`: the clock is **not** synchronised. (A dot: it was, but lost the server.)
- `%LINEPROTO`: the part of the system.
- **`5`: the severity.** Notification.
- `UPDOWN`: short name of the message. Then the text.

### Flows: who with whom

SNMP says "the line is full". But who fills it? For this, there are **flow data**. The router notes every conversation: source, target, ports, protocol, bytes, packets, begin and end. **Not the content.** It sends the list to a collector.

**What makes one flow?** Classic NetFlow takes seven things: source address, target address, source port, target port, protocol, the type of service (ToS), and the interface where it came in. If one is different, it is another flow.

**When does the device send it?** After the end. Or when it was silent for some seconds (**inactive timeout**). Or when it has run very long (**active timeout**, often 30 minutes). So a two hour backup appears as a few high spikes at the wrong time. Set the active timeout to 60 seconds.

```console
$ nfdump -r nfcapd.202612230855 -o line
Date first seen         Duration         Proto      Src IP Addr:Port          Dst IP Addr:Port   Packets    Bytes Flows
2026-12-23 08:55:18.628     00:00:00.176 TCP          10.1.0.10:58982 ->        10.9.0.10:80          67     3568     1
2026-12-23 08:55:18.628     00:00:00.176 TCP          10.9.0.10:80    ->        10.1.0.10:58982      100    2.8 M     1
```

`-r` reads **one** file. Its name holds the time when the collecting began: 2026-12-23, 08:55. `-o line` means one line for each flow. `-R` reads a whole directory, and `-n 3` shows only the first three.

Two lines for one connection: one for each direction. 10.9.0.10 sent 2.8 MB to 10.1.0.10. The question "who uses the most?" (`-s ip/bytes`: statistics by address, sorted by bytes):

```console
$ nfdump -R /run/netlab/flows -s ip/bytes -n 3
Top 3     IP Addr ordered by bytes:
Date first seen             Duration     Proto           IP Addr    Flows(%)     Packets(%)       Bytes(%)         pps      bps   bpp
2026-12-23 08:55:18.628     00:00:00.000 any           10.9.0.10        2(100.0)      167(100.0)    2.8 M(100.0)      948  125.7 M 16563
```

pps packets per second, bps bits per second, bpp bytes per packet. Flows, Packets and Bytes stand with their share in %. (We show only the first line. The other partner, 10.1.0.10, has the same numbers, because it took part in the same flows.) 16563 bytes in one packet, although Ethernet carries only 1500? The card takes over the cutting, and the program sees the big piece ([offload](/networking/19-tcp-performance/)). `Duration` 0.000: both flows began in the same moment, so don't use this column here.

| Name | |
| --- | --- |
| **NetFlow** v5, v9 | From Cisco. v5 only IPv4 |
| **IPFIX** | The open standard, based on v9 |
| **sFlow** | Takes only every n-th packet as a sample. For very fast switches |

With samples you multiply: 1 of 1000 packets counted, so times 1000. This is good for "who uses the most". But small flows can be missed. So it is no proof that something did **not** happen, and not good for bills.

Flow data show attacks too: one computer talks to 5000 others (scan), or sends 40 GB out at night (data theft). Or small connections to the same strange address **every 60 seconds exactly**: malware asks its boss for orders (**beaconing**).

### Copy everything: port mirroring

If you need the content, you need the packets. A switch sends a frame only to one port. So you tell it: "Copy everything from port 1 to port 24." This is **port mirroring**, at Cisco **SPAN**. **RSPAN** copies over a VLAN to another switch, **ERSPAN** through a tunnel over routers. At port 24 sits your computer with Wireshark, or an intrusion detection system.

**The differences:** RSPAN needs an own VLAN on all switches and trunks between. ERSPAN packs the copies into GRE, so they go through routers, to anywhere. For both: the copies need space on the lines. A full copy of a busy port can fill the trunk. And ERSPAN copies travel **unencrypted**.

In the VLAN of RSPAN, the switches learn **no** MAC addresses. The copies go to all ports of this VLAN. So never put a normal device into it.

A **TAP** is a small box in the cable that copies. It also copies damaged frames, and does not lose any under load.

### From data to alarms

There are different kinds of monitoring:

| Kind | Question | Source | Example |
| --- | --- | --- | --- |
| **Availability** | Is it there? | Ping, a test connection to the port | The web page answers with 200 |
| **Performance** | How well does it work? | SNMP, telemetry, flows | Load, latency, errors |
| **Configuration** | Did somebody change something? | Nightly copy, compared with yesterday | "SW7: VLAN 30 removed by anna" |
| **Traffic** | Who talks with whom? | Flows, port mirroring | Top 10 |
| **Logs** | What happened? | Syslog | Failed logins |

**Baseline:** first you must know what is normal. "80 % load" at 3 at night is strange. At 10 in the morning, it may be normal. Collect for some weeks, then set limits.

**When must you order the bigger line?** The line is at 60 % today, and the traffic grows by 5 % each month. After n months, it is at 60 × 1.05ⁿ. After 6 months, this is about 80 %, the point where you want the new line. If the provider needs 4 months to build it, you must order within the next **2 months**. This kind of planning is called **capacity planning**.

**The average lies.** The graph shows 20 % as an average of five minutes. But for half a second, the line was full, and just then the voice packets were thrown away. This is a **microburst**. You see it in the counter for **output drops**, not in the graph. Measure this port in short steps.

**95th percentile:** many providers bill like this. They take a value every 5 minutes, sort all of the month, throw away the highest 5 %, and the highest one left is the bill. So 36 hours of peaks per month cost nothing.

**Percentiles for answer times.** "p99 = 2.8 s" means: 99 of 100 requests are faster than 2.8 seconds, and **one** takes that long or longer. The average may be 0.2 s and look perfect. But with 100 requests per person per day, everybody waits once a day.

Why does the provider agree to this? He must keep enough capacity for your **lasting** high use, and exactly this is what you pay. A short peak costs him little.

**What do you watch?** For each device: reachable, CPU, memory, temperature. For each interface: state, load in both directions, **errors and drops**. For the way: latency, jitter, loss. For services: do DNS, DHCP and the web page answer correctly?

**The best question is that of the user.** A program plays a whole task every few minutes: open the shop, log in, put something into the basket, pay with a test card. It measures each step. This is a **synthetic transaction**. It notices that nobody can pay, even if every server says "I am fine".

**Good alarms:**

- They need **action**. An alarm to which nobody reacts teaches everybody to ignore alarms (**alert fatigue**).
- They wait a moment: "for 5 minutes above 90 %".
- They have two limits, one for on and one for off (**hysteresis**): alarm at 80 %, all clear only below 70 %. Otherwise, a value that swings around 80 gives a hundred mails, "alarm, good, alarm, good".
- They know dependencies: if the router is dead, not 200 alarms for everything behind it.
- They say what to do: a link to the instructions.

**Who watches the watcher?** If the internet line is dead, the mail with the alarm does not go out. So alarms need a way that does not depend on your network: an SMS over a mobile modem, or a service outside. And if the monitoring server itself dies, there is silence, and silence looks like "all good". So something **outside** must watch your site and this server. The simplest form is a **dead man's switch**: the monitoring sends a sign of life every minute, and the system outside gives the alarm when it **stops**.

**SIEM** (Security Information and Event Management): collects logs from everywhere and connects them. "20 failed logins, then one success, then a new admin account": each line alone is harmless. It brings all logs into **one form**, connects them (**correlation**), and gives an alarm **by itself**.

**Discovery** programs find devices on their own (ping, SNMP, LLDP) and draw maps. Then you also see what should not be there.

| | **Ad hoc** | **Scheduled** |
| --- | --- | --- |
| When | Once, now, by hand | Regularly by itself, for example every night |
| For what | "What is in this network?" After taking over a site, or during a fault | Compare with yesterday: what is **new**, what is **missing**? Finds foreign devices |
| Example | `nmap -sn 10.1.10.0/24` | A job in the monitoring, with an alarm for unknown MAC addresses |

How it finds something: ping (who answers?), ARP and MAC tables of the switches (who is there but does not answer ping?), SNMP (which model?), LLDP or CDP (who is connected with whom? This gives the map).

| Tools | For what |
| --- | --- |
| Zabbix, LibreNMS, Nagios, PRTG | Devices with SNMP |
| Prometheus with Grafana | Values and pictures, servers and containers. `snmp_exporter` for network devices |
| Graylog, Loki, Elastic | Logs |
| ntopng, nfsen, Akvorado | Flows |
| Wazuh, Splunk | SIEM |

### On Cisco devices

```text
R1(config)# clock timezone UTC 0
R1(config)# ntp server 10.9.0.10
R1(config)# service timestamps log datetime msec
R1(config)# logging host 10.9.0.10
R1(config)# logging trap warnings
R1(config)# logging buffered 100000 informational
R1(config)# snmp-server community lab-read RO
R1(config)# snmp-server host 10.9.0.10 version 2c lab-read
R1(config)# snmp-server enable traps
```

**Do not send a trap for each PC that goes to sleep.** `no snmp trap link-status` on the ports of the users stops "port up, port down" for these ports. Keep it on for uplinks and servers. The second place for this is the monitoring server: filter these traps there, or give the ports of the users a low importance without an alarm.

- `ntp server 10.9.0.10 prefer`: with several servers, this one is the first choice.
- `logging source-interface Loopback0`: all messages leave with the **same** address, whichever way they take. Otherwise r1 appears in the log under several addresses. The same for traps: `snmp-server trap-source Loopback0`, and for time: `ntp source Loopback0`.
- `snmp-server community lab-read RO 20`: the number at the end is an **access list**: only these managers may ask.
- `snmp-server view SMALL iso included`, then `snmp-server view SMALL 1.3.6.1.2.1.4.21 excluded` and the same with `1.3.6.1.2.1.4.24`: a **view** says which parts of the tree may be read. Here everything without the routing table (the old and the new one), which can be huge and load the processor. Then bind it: `snmp-server community lab-read view SMALL RO 20`. On the side of the monitoring, do your part, too: switch off what walks through big tables, ask only for the values that you need, less often, and with GetBulk.

- `logging trap LEVEL`: what goes to the **server**. It has nothing to do with SNMP traps. Default: informational (6).
- `logging buffered`: how much stays in the memory of the device. `logging console` and `logging monitor`: what appears on the console, and on SSH (there you need `terminal monitor`).
- `RO` read only, `RW` also write. **Never RW.**
- SNMP version 3:

  ```text
  R1(config)# snmp-server group MON v3 priv
  R1(config)# snmp-server user monitor MON v3 auth sha AUTHPASS priv aes 128 PRIVPASS
  ```

  Word by word: `group MON v3 priv`: a group with the name MON that demands the highest level, authPriv (login **and** encryption). `user monitor MON v3`: the user "monitor" belongs to this group. `auth sha AUTHPASS`: password for the login, with the hash SHA. `priv aes 128 PRIVPASS`: password for the encryption, with AES. For traps: `snmp-server host 10.9.0.10 version 3 priv monitor`.

  Two traps of another kind: IOS does **not** show SNMPv3 users in `show running-config` (use `show snmp user`), so they are missing in your backup. And the keys belong to the *engine ID* of this one device. After an exchange of the hardware, create the users again.

- A router as a time server: `ntp master 8` (stratum 8).

- Who may ask? `ntp access-group serve-only 20`: the addresses of list 20 may ask for the time, nothing more. `ntp access-group peer 10`: with these, we also set our own clock. As soon as one such line exists, all others get nothing.

- NTP with a key, so that nobody gives you a false time:

  ```text
  R1(config)# ntp authenticate
  R1(config)# ntp authentication-key 5 md5 SECRET
  R1(config)# ntp trusted-key 5
  R1(config)# ntp server 10.9.0.10 key 5
  ```

  Switch it on, give key number 5, **trust** this number, and use it for this server. Without `trusted-key`, the device does not accept it.

**Only some kinds of traps:** `snmp-server enable traps` without a word behind it switches **all** kinds on. Better choose: `snmp-server enable traps config`, `... envmon` (temperature, fans, power), `... bgp`.

**All devices of a branch have one address?** Behind NAT, the log server sees only the address of the router. Let each device write its name into the message: `logging origin-id hostname`.

**Times like `3w2d` in the log** are not a date. They say how long the device had been running: 3 weeks and 2 days. You cannot compare them between two devices. The line `service timestamps log datetime msec` from above, together with NTP, gives real times.

**Did a message get lost?** `service sequence-numbers` numbers the lines. If 118 comes after 115, two are missing. Read them on the device itself with `show logging`.

**May this group change something?** Without a write view, no. A group in SNMPv3 can only read, if you do not name a view after the word `write`.

**What `ntp master` is good for, and what not:** the router gives out its **own** clock. In a network without a way outside, all devices then agree with each other. But they drift away from the true time together. Take a large number such as `ntp master 8`, so that a real source, if there is one, wins.

| Check | Shows |
| --- | --- |
| `show ntp status` | "Clock is synchronized, stratum 4" |
| `show ntp associations` | The servers, `*` the chosen one |
| `show clock detail` | Time and source |
| `show logging` | All log settings and the last messages |
| `show snmp` | Counters of the agent |

**`.INIT.` as reference, stratum 16 and reach 0:** this server has **never** answered. Check the route, UDP port 123 in the firewall, and whether the service runs there.

**SPAN:**

```text
SW1(config)# monitor session 1 source interface g0/1 both
SW1(config)# monitor session 1 destination interface g0/24
```

`show monitor` shows it. The destination port works only for listening from then on.

In place of `both`, you can write `rx` (only what the port receives) or `tx` (only what it sends).

**RSPAN**, over two switches:

```text
SW1(config)# vlan 999
SW1(config-vlan)# remote-span
SW1(config)# monitor session 1 source interface g0/1
SW1(config)# monitor session 1 destination remote vlan 999

SW2(config)# vlan 999
SW2(config-vlan)# remote-span
SW2(config)# monitor session 1 source remote vlan 999
SW2(config)# monitor session 1 destination interface g0/24
```

VLAN 999 must be allowed on the trunk, and nobody else may use it.

**Flexible NetFlow** has three parts, and one line that switches it on:

```text
R1(config)# flow record REC
R1(config-flow-record)# match ipv4 source address
R1(config-flow-record)# match ipv4 destination address
R1(config-flow-record)# match ipv4 protocol
R1(config-flow-record)# match transport source-port
R1(config-flow-record)# match transport destination-port
R1(config-flow-record)# collect counter bytes
R1(config-flow-record)# collect counter packets
R1(config)# flow exporter EXP
R1(config-flow-exporter)# destination 10.9.0.10
R1(config-flow-exporter)# transport udp 2055
R1(config)# flow monitor MON1
R1(config-flow-monitor)# record REC
R1(config-flow-monitor)# exporter EXP
R1(config-flow-monitor)# cache timeout active 60
R1(config)# interface g0/0
R1(config-if)# ip flow monitor MON1 input
```

**Only one direction, please.** With `input` on **all** interfaces, each packet that passes is counted once. With `input` and `output` on all interfaces, it is counted twice, and your diagram shows double traffic.

**Record:** which fields (`match` makes the flow, `collect` is counted). **Exporter:** where to. **Monitor:** joins both and holds the table. Without the last line on the interface, nothing is collected. Look: `show flow monitor MON1 cache`.

## Worked example

**Problem:** "Since Monday, the video calls in the branch are bad, always for some minutes."

1. **SNMP graph** of the branch line: normally 20 %, but every full hour, 100 % for five minutes. Drops grow.
2. **Who?** Flow data for 10:00 to 10:05, sorted by bytes: 10.7.0.23 to 10.1.0.60, port 445. 4 GB.
3. **Who is 10.7.0.23?** The DHCP log: the PC of the reception. Port 445 is file sharing.
4. **Syslog** of the file server: at 10:00:02 a login of `svc-backup` from this PC.
5. On Monday, somebody installed a backup program. It runs every hour, and copies everything.
6. **Repair:** once in the night, only changes. For the future: calls get priority ([QoS](/networking/39-qos-and-multicast/)), and there is an alarm "line above 90 % for 5 minutes".

Four sources, one answer. And only because all clocks were right.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

```mermaid
flowchart LR
  pc["pc<br/>10.1.0.10"] --- r1["r1<br/>SNMP agent, flow export"] --- mon["mon 10.9.0.10<br/>syslog, flows, NTP, web"]
```

1. `sudo ./24-monitoring/setup.sh`
2. **SNMP:** `on mon snmpget -v 2c -c lab-read 10.9.0.1 1.3.6.1.2.1.1.5.0`, then `snmpwalk` with `1.3.6.1.2.1.1` and with `1.3.6.1.2.1.2.2.1.2` (names of the interfaces).
3. **Calculate the traffic:** ask `1.3.6.1.2.1.31.1.1.1.6.3`, then `on pc curl -s -o /dev/null http://10.9.0.10/big`, then ask again.
4. **Read the password:** second terminal `on r1 tcpdump -n -i srv udp port 161`. Ask with version 2c and then with version 3 (command above).
5. **A wrong community:** `-c wrong`. How long does it take, and what is the message?
6. **Syslog:** the `logger` command from above, then `cat /run/netlab/log/network.log`. Send one with `-p local0.err`.
7. **Trap:** second terminal `on mon tcpdump -n -i eth0 udp port 162`. Then: `on r1 snmptrap -v 2c -c lab-read 10.9.0.10 '' 1.3.6.1.6.3.1.1.5.3 1.3.6.1.2.1.2.2.1.1.2 i 2`. (`''`: use the real running time. Then the kind, and one value: number, `i` for integer, 2.)
8. **Flows:** `on pc curl -s -o /dev/null http://10.9.0.10/big`, then force the export with `sudo softflowctl -c /run/netlab/softflowd.ctl expire-all`, wait 11 seconds, then `nfdump -R /run/netlab/flows -o line`.
9. **Time:** `on r1 chronyd -Q -t 5 'server 10.9.0.10 iburst'`. It asks the server and changes nothing (`-Q`): `-t 5`: stop after 5 seconds. `iburst`: ask several times quickly at the beginning.

   ```console
   2026-12-23T08:55:27Z System clock wrong by -0.000092 seconds (ignored)
   ```

10. `sudo ./24-monitoring/teardown.sh`

## Exercises

**Recall**

1. Which severity has the number 3, and which one 6?
2. What is the difference between a trap and polling?
3. What do flow data contain, and what not?

**Apply**

4. A syslog packet begins with `<189>`. Which facility and severity is that?
5. Two readings of a byte counter, 60 seconds apart: 1 000 000 000 and 1 450 000 000. How many Mbit/s?
6. In the lab, write a small loop (`while`, see [the shell](/linux/01-shell/)) that shows the received Mbit/s on interface 3 every 5 seconds. (`-Oqv` lets `snmpget` print only the value.)

**Troubleshoot**

7. `snmpget` says `Timeout`. Name four possible reasons.
8. `show ntp status`: "Clock is unsynchronized, stratum 16". The server is configured. What do you check?
9. The log server is running, but there are only messages of severity 0 to 3 from one switch. Why?

**Design**

10. You take over a network with 60 switches and no monitoring. What do you do first?
11. The management asks for SNMP on all devices in the internet-facing network. Which conditions do you set?
12. How long do you keep logs, flows and full captures? Why differently?

<details>
<summary>Solutions</summary>

1. 3 Error, 6 Informational.
2. With polling, the server asks regularly. A trap is sent by the device itself when something happens.
3. Source, target, ports, protocol, amounts, times. Not the content.
4. 189 ÷ 8 = 23, rest 5. Facility 23 = local7, severity 5 = notification. A typical Cisco message.
5. 450 000 000 × 8 / 60 = 60 Mbit/s.
6. ```bash
   old=0
   while true; do
     new=$(sudo ip netns exec mon snmpget -v 2c -c lab-read -Oqv 10.9.0.1 1.3.6.1.2.1.31.1.1.1.6.3)
     echo "$(( (new - old) * 8 / 5 / 1000000 )) Mbit/s"
     old=$new
     sleep 5
   done
   ```

   Line by line: `old` keeps the last value. `$( ... )` puts the output of the command into `new`. `$(( ... ))` calculates: the difference in bytes, times 8 for bits, divided by 5 seconds and by a million. The first number is nonsense, because there is no old value yet.
7. Wrong community or version, the agent is not running, an access list on the device, a firewall (UDP 161), the device is off, wrong address.
8. Can you ping the server? UDP 123 blocked? Is the server itself synchronised? Is the difference bigger than 1000 seconds? Then set the clock by hand first. Wait: it takes some minutes.
9. `logging trap errors` (3) is configured there. Set it to `informational`.
10. Time for all devices first, then a central syslog, then SNMPv3 with a program that finds devices, reachability and interfaces. Two weeks of baseline, then few alarms.
11. Version 3 with authPriv, read only, only from the address of the monitoring server, over a management network.
12. Logs: months to a year (attacks are found late, laws). Flows: weeks to months. Captures: hours or days, because they are huge and contain private data.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./24-monitoring/break.sh`.

**What happens:** the monitoring shows r1 in red ("no SNMP answer"). And since the same minute, no log lines arrive from r1. But the users work normally.

<details>
<summary>Solution</summary>

1. Is r1 dead? `on mon ping -c1 10.9.0.1` answers. The traffic of the users flows. So it is only the monitoring.
2. **SNMP:** `on mon snmpget -v 2c -c lab-read -r 1 -t 1 10.9.0.1 1.3.6.1.2.1.1.5.0`: timeout. (`-r 1` one repeat, `-t 1` wait one second.) `on r1 tcpdump -n -i srv udp port 161` shows: the question arrives, no answer leaves. So the reason is on r1. `grep community /run/netlab/snmpd.conf`:

   ```text
   rocommunity lab-read 10.8.0.0/24
   ```

   Only 10.8.0.0/24 may ask. The monitoring has 10.9.0.10. Correct it to 10.9.0.0/24, then `sudo systemctl kill -s HUP netlab-snmpd` (read the file again). It answers.
3. **Syslog:** send a test message, and look at both ends: `on mon tcpdump -n -i eth0 udp port 514` shows the packet. It **arrives** but is not written. So the reason is on mon. `on mon nft list ruleset`: the chain has `policy drop`, and `udp dport { 123, 2055 } accept`. 514 is missing. Repair: `on mon nft add rule inet filter input udp dport 514 accept`.
4. A new test message appears in the file.

Two different places with the same symptom "silence". The capture at both ends showed for each one where to look. (tcpdump sees packets **before** the firewall.) And for the future: monitor the monitoring. An alarm "no log line for 15 minutes" would have told you.

</details>

**How much disk does this need?** Devices × messages per second × size of a message × 86,400 seconds × days. Example: 200 devices × 2 × 200 bytes × 86,400 × 180 days = about 1.24 TB. Compression makes it smaller. An index for searching, a second copy, and storms during a fault make it larger.

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which syslog severity has the number 4?
- Error
+ Warning
- Notification
! 3 is Error, 5 is Notification.

? `logging trap 5` is configured. Which messages go to the server?
- Only 5
- 5, 6 and 7
+ 0 to 5
! The level and everything worse.

? On which UDP port does an SNMP agent listen?
= 161
! Traps go to 162.

? Which SNMP version can encrypt? Type the number.
= 3
! With the level authPriv.

? Which stratum number means "not synchronised"?
= 16
! The highest good one is 15.

? The line is full. Which source shows who uses it?
- SNMP counters
+ Flow data
- NTP
! Who with whom, and how much.

? What does `Reach 377` in chronyc sources mean?
- 377 seconds without an answer
+ The last eight questions were all answered
- 377 servers
! 377 octal = eight ones in binary.

? What do you configure on a switch so that a computer sees all frames of another port?
+ Port mirroring (SPAN)
- PortFast
- A trunk
! A switch normally sends frames only to the target port.

? What is a baseline?
- The lowest cable in the rack
+ The normal behaviour, measured over some time
- The first alarm
! Without it, you do not know what is strange.

? Which protocol keeps clocks equal to less than a microsecond?
~ ptp
! Precision Time Protocol, IEEE 1588.
```

## Common mistakes

- **The community `public`** with write permission, reachable from everywhere.
- **Different time zones** on devices.
- **Too many alarms.**
- **Watching only "up" and "down",** not errors and drops.
- **Leaving `debug` on** on a router under load. `undebug all`.
- **Logs only on the device.** An attacker deletes them first.

## In production

- **Clouds:** VPC Flow Logs (AWS), NSG or VNet flow logs (Azure) and VPC Flow Logs (Google) are flow data. CloudWatch and similar services collect values. For the time, there is an own address: 169.254.169.123 at AWS.
- **Kubernetes:** Hubble (Cilium) shows flows between Pods with names instead of addresses.
- **Metrics, logs, traces:** in modern systems, these three together are called observability.
- **Laws:** addresses of people are personal data in many countries. Clear up with your company what you store, and how long.

## Oral questions

1. *Why does every network need NTP?* Strong answer: logs, certificates, logins, strata, several sources. ([Time](#time-ntp))
2. *SNMP v2c and v3: what is the difference on the line?* Strong answer: community readable, authPriv, silence with a wrong password. ([Values](#values-snmp))
3. *Name the syslog levels, and what "level 4" configures.* Strong answer: 0 to 7, small is bad, 0 to 4. ([Messages](#messages-syslog))
4. *A line is full. How do you find the reason?* Strong answer: counter, flows by bytes, address to device, logs. ([Worked example](#worked-example))
5. *What makes a good alarm?* Strong answer: action, baseline, delay, dependencies, instructions. ([From data to alarms](#from-data-to-alarms))

## Cheat sheet

| Service | Port |
| --- | --- |
| NTP | UDP 123 |
| SNMP, traps | UDP 161, UDP 162 |
| Syslog, with TLS | UDP 514, TCP 6514 |
| NetFlow (usual), sFlow | UDP 2055, UDP 6343 |

| Task | Command |
| --- | --- |
| Time sources | `chronyc sources`, `chronyc tracking` |
| One value | `snmpget -v 2c -c X HOST OID` |
| A branch | `snmpwalk -v 2c -c X HOST OID` |
| Test message | `logger -n SERVER -P 514 -d -p local4.warning "text"` |
| Who uses most? | `nfdump -R DIR -s ip/bytes` |

Syslog: 0 emergency, 1 alert, 2 critical, 3 error, 4 warning, 5 notification, 6 informational, 7 debugging. Priority = facility × 8 + severity.

## Primary sources

- [RFC 5905: NTP](https://www.rfc-editor.org/rfc/rfc5905), [RFC 8915: NTS](https://www.rfc-editor.org/rfc/rfc8915), [RFC 5424: syslog](https://www.rfc-editor.org/rfc/rfc5424), [RFC 3411: SNMP](https://www.rfc-editor.org/rfc/rfc3411), [RFC 7011: IPFIX](https://www.rfc-editor.org/rfc/rfc7011)
- [chrony documentation](https://chrony-project.org/documentation.html), [Net-SNMP](http://www.net-snmp.org/docs/man/), [nfdump](https://github.com/phaag/nfdump)
- [Cisco: system message logging](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/esm/configuration/15-mt/esm-15-mt-book.html)

```next
Your network speaks now: with curves, with a diary, and with alarms that you can trust.
On Monday, something else lies in the mailbox of the bookkeeper: a mail from Mira. She never wrote it. It asks for a transfer of 9000 euros. How can a stranger send mail **in her name**? It is frighteningly easy.
/networking/25-mail-and-files/ | Mail, files and other services
```
