---
title: Network defence
description: CIA, threats and risk, malware, DDoS and SYN cookies, port scans, IDS and IPS, segmentation, zero trust, SASE, physical security and compliance.
sidebar:
  label: Network defence
  order: 32
---

*Tested on Ubuntu 26.04.1 LTS with nmap 7.98, hping3 and nftables.*

```story
A company in the same street was closed for three weeks. All files locked, a note on every screen: "Pay, and you will get the key." It began with one mail and one click.
"Could that happen to us?" asks Mira. "The click, yes," you say. "The three weeks, no."
```

```guess
? Which of these ways in do criminals use most often?
- They break the encryption
- They climb over the fence
+ They log in, with a password that somebody gave them or that was stolen elsewhere
! Nobody attacks the strongest wall. They look for the open window. (The other very frequent window is a known hole that nobody has closed with an update.) This page is about closing windows, and about what happens if one stays open.
```

## The basics first

### Not one wall, but many

A castle has a ditch, a wall, a gate, a second wall and a tower. Who swims through the ditch is not in the tower yet. This is called **defence in depth**. In a network:

```boxes
title Each layer stops something that the others let through
row
seg Mail filter | stops most of the false mails | blue
row
seg A trained person | does not click | blue
row
seg Updates | the trick does not work any more | green
row
seg Second proof at login | the stolen password is not enough | green
row
seg Separate networks | the thief gets only one room | orange
row
seg Backup | in the worst case, everything comes back | purple
```

No layer is perfect. **Together**, they turn a disaster into a boring Tuesday.

### Four words that everybody mixes up

```cards
house | Vulnerability | The window is open
bad | Threat | There are thieves in the area
key | Exploit | The ladder with which one gets to the window
bell | Risk | How probable is it, and how bad would it be?
```

An open window on the tenth floor is a weak point and a small risk. The same window on the ground floor is a large one. So you do not repair **everything** at once. You repair the largest risk first.

### What is open at all?

You can only close a window that you know. So look at your own network with the eyes of a thief: which addresses answer, and which ports are open? This is called a **scan**.

> Scan only networks that belong to you, or for which you have a **written** permission. In many countries, everything else is a crime.

### Separate rooms

```scene
title One click. How far does the fire get?
a laptop 0,0 "Office PC" "clicked!" red
b laptop 0,1.4 "Office PC"
f firewall 40,0.7 "Firewall"
c box 72,0 "Cash desks"
d db 72,1.4 "Backup"
a -- b
a -- f
b -- f
f -- c
f -- d
step The malware spreads in its own network. The neighbours are in danger. | a>b "spreads" red | hi b
step It wants to get to the cash desks. The firewall has no line for that: **no**. | a>f "cash desks?" red | hi f
step It wants to get to the backup, to delete it. **No** again. | a>f "backup?" red | hi f
step You clean two PCs and restore the files. By the evening, everything runs. | d>f>b "files" green | hi d
```

This is the difference between "three weeks" and "until the evening". Separating networks like this is called **segmentation**.

### Trust nobody only because he is inside

The old idea: outside is bad, inside is good. The new one: **zero trust**. Each access is checked, no matter from where: Who are you? Is your device healthy? May you do exactly **this**?

```guess
? Somebody knows the password of Mira. What stops this person most easily?
- A longer password
+ A second proof, for example a code on Mira's phone
- A faster firewall
! A password can be known by two people at the same time. Mira's phone cannot be in two pockets. This is **MFA**, multi-factor authentication.
```

### The first hour

If it happens in spite of everything, you do not want to think about it for the first time. Write a page **today**: Who is called? Who may pull the plug? Where is the backup? And: **do not switch off** the infected computer at once, but take it off the network. In its memory are the traces.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [VPN and WireGuard](/networking/33-wireguard/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

No single wall is enough. Attackers need **one** hole, defenders have to look after all of them. In most big break-ins, the thieves were in the network for weeks. The first computer was unimportant: a printer, a forgotten test server, the laptop of a trainee. From there they walked on, door by door, because nobody had put doors **inside**.

Good defence therefore plans with the thought: "One of our devices is already broken into. What now?"

## Objectives

After this page you can:

- use the words threat, vulnerability, exploit and risk correctly
- read a port scan and make the attack surface smaller
- explain DDoS and stop a SYN flood in the lab
- explain IDS, IPS, honeypot, SIEM, zero trust and SASE
- plan segmentation for offices, IoT and industry
- name the most important laws and standards

## Prerequisites

- [Firewalls and access lists](/networking/30-firewalls-and-acls/)
- [Attacks on the local network](/networking/31-local-attacks/)
- [Monitoring](/networking/24-monitoring/)

## Mental model

A **castle**. A ditch, a wall, a gate, inside another wall, the tower with the treasure, guards who walk around, and bells. An enemy who has crossed the ditch is not at the treasure yet. This is **defence in depth**: several different layers, so that one mistake is not the end.

```mermaid
flowchart LR
  internet["Internet"] --> scrub["DDoS protection<br/>CDN"]
  scrub --> fw["Firewall<br/>IPS"]
  fw --> waf["WAF"]
  waf --> app["Web server<br/>(own zone)"]
  app --> seg["Second firewall:<br/>only port 5432"]
  seg --> db["Database<br/>encrypted, backup"]
  app -.-> siem["Logs, SIEM"]
  fw -.-> siem
  db -.-> siem
```

## In depth

### The words

**CIA**, the three goals:

| | Means | Is broken by |
| --- | --- | --- |
| **Confidentiality** | Only the right people read it | Spying, stolen laptop |
| **Integrity** | Nobody has changed it | Changed bank account in an invoice |
| **Availability** | It is there when needed | DDoS, encrypted by ransomware, power failure |

| Word | Meaning | In the house |
| --- | --- | --- |
| **Vulnerability** | A weak point | The window does not close |
| **Threat** | Something that could use it | Burglars in the area |
| **Exploit** | The tool or the way to use it | The crowbar |
| **Risk** | Probability × damage | How bad, how likely? |
| **Mitigation** | What makes the risk smaller | A new window |
| **Zero-day** | A weak point without a repair yet | |
| **CVE** | The public number of a weak point, with **CVSS** points from 0 to 10 | |

**Is a protection worth its price?** One damage costs 20,000 (**SLE**, single loss expectancy). It happens every fourth year, so 0.25 times per year (**ARO**, annual rate of occurrence). So on average: 20,000 × 0.25 = 5,000 per year (**ALE**, annual loss expectancy). A protection for 2,000 per year is worth it, one for 9,000 is not.

**What people forget in the first number:** the lost trust of customers, penalties from contracts, overtime. And in the second one: no protection is complete, so a part of the damage remains.

**CVSS says how bad the hole is, not how bad it is for you.** Ask three more questions. Can people reach the system from the internet? Is the hole already used in attacks (the list **KEV** of the US authority CISA tells you)? And how valuable is the system? A 7 at your web shop can be more urgent than a 9 at a printer without network.

What to do with a risk: **avoid** it (switch the thing off), **reduce** it, **transfer** it (insurance), or **accept** it, in writing.

**Residual risk** is what remains after all protections. Something always remains. If it is still too high, go through the four ways once more.

**Who may accept a risk?** Not the technician. The person who is responsible for this part of the company must know it and sign it. It stands in a list (**risk register**) and is checked again regularly.

**The danger from inside** has a name: **insider threat**. Somebody who may be there does damage. On purpose: an angry employee copies the customer list. Or by mistake: the salary list goes to the wrong address. A firewall at the edge sees neither. What helps: only the necessary rights, two people for dangerous steps (*separation of duties*), logs, locking accounts on the last day, and training.

Three words that are often mixed up. A **patch** removes the hole. A **workaround** avoids it for now: the maker has no patch yet, so you switch the function off. A **compensating control** is another protection where a repair is impossible: the old machine with Windows 7 stands alone in a VLAN behind a firewall.

### Malware

| Name | What it does |
| --- | --- |
| **Virus** | Hangs on to files, needs somebody to start it |
| **Worm** | Spreads by itself through the network |
| **Trojan** | Looks useful, contains something evil |
| **Ransomware** | Encrypts your data and wants money. Backup that is **not** reachable over the network! |
| **Spyware**, **keylogger** | Watches, records the keys |
| **Rootkit** | Hides deep in the system |
| **Logic bomb** | Sleeps until a date or an event comes, for example "my name is no longer in the list of employees" |
| **Adware** | Shows advertising and collects what you do |
| **Fileless** malware | Brings no file of its own. It uses tools that are already there, such as PowerShell (*living off the land*), and lives only in memory. A scan of files finds nothing. An **EDR** (a guard on the PC that watches the behaviour) can |
| **Botnet** | Many infected devices, controlled from a distance (**C2**, command and control) |

Signs in the network: many DNS questions for strange names, connections at regular intervals to the same foreign address, one pc that contacts all others on port 445, uploads at night.

**What is a botnet used for?** DDoS attacks, spam, trying passwords, calculating cryptocurrency, and spreading more malware. The C2 server gives the orders.

**Why is a rootkit so hard to remove?** It sits deep, in the kernel or even before the start of the system, and has the highest rights. It decides what the system shows. The virus scanner asks "which files are there?", and the rootkit answers "nothing special". So do not trust the tools of the infected computer. Start from a clean USB stick and scan from there, or better, install everything new.

**The harm can come from a friend: supply chain attack.** Nobody breaks into your network. The attacker goes to your **supplier**: a manipulated update, a hidden door in a program library, a counterfeit switch. You install it yourself, because you trust it. Protection: buy from official sellers. Check the signature or hash of each file. Keep a list of what you use. Give the tools of suppliers few rights and an own segment, and watch where they connect to.

**A supplier with remote access** gets a contract with clear points: persons with names and no shared account, a second factor, a report of every security incident, updates, and accounts that are deleted when somebody leaves.

**DNS tunnel:** why many strange names? The firewall blocks everything from inside except DNS. So malware packs stolen data **into the names**: `4d7a90bf2c...e1.bad.example`. Your own resolver obediently passes the question on, to the name server of `bad.example`, and that one belongs to the attacker. Commands come back in TXT answers. You see it by very many, very long, always different names under **one** domain. What to do: take the computer off the network, block the domain. Prevention: only your own resolver may ask outside on port 53, and it filters and keeps a log.

**Many short names with `NXDOMAIN` are something else.** Malware must find its C2 server. If there were only one name, you would block it. So it **calculates** hundreds of names every day, such as `xkqzvw.example`, and tries them all (**DGA**, domain generation algorithm). The attacker registers only one of them. In the log you see: many random names under **many** domains, nearly all without an answer. The few with an answer are the C2 server.

**A tunnel in ping.** Data can also hide in the content of ICMP packets. A normal ping has a small, always equal content (Linux 56 bytes, Windows 32), and the answer brings back exactly the same. Large and changing contents are suspicious. So allow ping to the outside only from the computers of the administrators, or limit its size and number.

**Two attacks on web pages that exams like to compare:**

| | **XSS** (cross-site scripting) | **SQL injection** |
| --- | --- | --- |
| What does the attacker enter? | A script, for example in a comment | A piece of a database command, for example in a login field |
| Where does it run? | In the **browser** of every other visitor | In the **database** of the server |
| What can he do? | Steal the session of the visitor, act in his name | Read, change or delete the data |
| The main cure | Show input only as text (**escaping**), and check it | **Prepared statements**: the command is fixed, the input is only a value |

### Attack surface: what is open?

Everything that can be reached can be attacked. So look at yourself **with the eyes of the attacker**:

```console
$ sudo nmap -Pn -n -sV --version-light -p- --min-rate 3000 10.2.0.80
Starting Nmap 7.98 ( https://nmap.org ) at 2026-12-23 09:26 +0000
Nmap scan report for 10.2.0.80
Host is up (0.00028s latency).
Not shown: 65532 closed tcp ports (reset)
PORT     STATE SERVICE VERSION
80/tcp   open  http    SimpleHTTPServer 0.6 (Python 3.14.4)
5432/tcp open  http    SimpleHTTPServer 0.6 (Python 3.14.4)
8080/tcp open  http    SimpleHTTPServer 0.6 (Python 3.14.4)
```

| Part | Meaning |
| --- | --- |
| `-Pn` | Do not ping first |
| `-n` | No names |
| `-sV --version-light` | Find out which program it is, with few tests |
| `-p-` | All ports, 1 to 65535. Without it: the 1000 most common |
| `--min-rate 3000` | At least 3000 packets per second |
| `Not shown: 65532 closed ... (reset)` | These answered with RST: nobody is there, and no firewall |
| `PORT STATE SERVICE VERSION` | Port, state, usual name, what really answers |

The server was meant for port 80. What are 5432 and 8080 doing there? This question is the purpose of the scan. By the way: a fourth web server runs on `127.0.0.1:3306`. The scan does **not** see it, because it listens only for the computer itself. That is the simplest protection of all.

| State | Answer | Meaning |
| --- | --- | --- |
| **open** | SYN-ACK | A program is listening |
| **closed** | RST | Reachable, but nobody is listening |
| **filtered** | Nothing | A firewall throws it away |

Other kinds: `-sS` (half-open SYN scan, the default as root), `-sT` (complete connection), `-sU` (UDP, slow), `-sn` (only who is there), `-O` (guess the system). **Only scan what belongs to you or what you have written permission for.**

A **vulnerability scanner** (Nessus, OpenVAS) goes further and compares versions with the CVE lists. A **penetration test** is done by people who really try to break in, with a contract.

**With or without login?** *Uncredentialed*: the scanner looks only from outside, like an attacker. *Credentialed*: it gets a login, looks inside and reads the list of installed updates. This finds more and gives fewer false alarms.

**A typical false alarm:** the scanner says "OpenSSH 9.6 has hole X". But Ubuntu and Red Hat repair the hole and **keep the old version number** (*backporting*). Proof: the security page of the distribution, or `apt changelog openssh-server | grep CVE`. Then write it down as an exception with a reason.

**Hardening** is the answer: switch off services, change default passwords, install updates, listen only where needed, old protocols off (Telnet, FTP, SNMPv2, SMBv1).

**The web page of a router** needs two commands: `no ip http server` switches off the unencrypted one, `no ip http secure-server` the one with HTTPS.

**Do not forget the printer.** A big office printer is a computer with a disk. On it lie copies of what was printed and scanned, the address book, and often the password with which it puts scans into a folder. So: change its password, update it, give it an own VLAN, switch on the encryption of the disk. And **before it is sold or goes back to the leasing company, delete the disk.**

### DoS and DDoS

```scene
title Ten thousand people block the entrance, and none of them wants a coffee
a bad 0,0 "Hacked camera"
b bad 0,1 "Hacked router"
c bad 0,2 "Hacked PC"
n cloud 48,1 "Provider" "filters here"
s cafe 100,1 "Your shop"
a -- n
b -- n
c -- n
n -- s
a>n red
b>n red
c>n red
n>s "real guests only" green
```

**DoS** (denial of service): make something unusable by overload. **DDoS**: from many places at once, usually a botnet.

| Kind | Idea | Example | Protection |
| --- | --- | --- | --- |
| **Volume** | Fill the line | UDP flood; **amplification** | Only before your line: provider, CDN, scrubbing centre |
| **Protocol** | Fill the tables | **SYN flood** | SYN cookies, limits |
| **Application** | Expensive requests | Search for "a" 5000 times per second | Rate limit, cache, WAF |

**Attack, or many real customers?** Real people come after an event that you know (advertising, a sale). They load whole pages with pictures, use different browsers, log in and buy. An attack asks again and again for the same expensive address, often from networks that have never been here.

**An attack on your name servers:** millions of questions for names that do not exist, `a7x.shop.example`, `k2q.shop.example`. Each name is new, so no cache helps. (**Random subdomain attack**, NXDOMAIN flood.) What helps: a DNS provider with anycast and protection against DDoS, and a limit for equal answers (**response rate limiting**).

**An attack that is slow on purpose: Slowloris.** The attacker opens hundreds of connections and sends the header of his request one letter at a time. He never finishes. All places of the web server are taken, and there is nearly no traffic to see. Protection: a time limit for the **whole** header, a limit of connections per sender, and a reverse proxy or CDN in front, which passes on only complete requests.

A **scrubbing centre** is a big network of a provider. During the attack, all your traffic goes there, the bad packets are thrown away, and only the good ones come to you.

The last remedy is the **black hole** (RTBH, remotely triggered black hole): you announce the attacked address to your provider by [BGP](/networking/17-bgp/) with a special mark, and he throws away **everything** for it. Your line is free again for all others. But this one address is gone, for good visitors too.

**Finer than a black hole: BGP FlowSpec.** You send your provider a **filter rule** by BGP, for example "throw away UDP to 198.51.100.10". The flood stops, and the web page on TCP 443 goes on working. The provider must offer this.

With a CDN or WAF in the cloud: your server may accept only **its** addresses. Otherwise attackers go directly to the server and past the protection.

**Amplification and reflection:** the attacker sends a small question with **your** address as the sender to open DNS or NTP servers. The big answers all go to you. That is why open resolvers are bad, and why providers should throw away packets with false senders (BCP 38). If your own NTP server takes part: let it answer only your own clients, switch off the list function `monlist`, and block UDP 123 from the internet.

### SYN flood in the lab

Every SYN needs a place in the memory of the server until the handshake is complete. The attacker sends SYNs with invented senders and never completes them. All places are taken, and real visitors get none.

```console
$ curl -sS -m 2 http://10.2.0.80/
curl: (28) Connection timed out after 2002 milliseconds
```

On the server:

```console
$ ss -Htn state syn-recv
0      0      [::ffff:10.2.0.80]:80 [::ffff:213.238.244.210]:3654
0      0      [::ffff:10.2.0.80]:80   [::ffff:185.22.83.185]:3653
$ nstat -az TcpExtSyncookiesSent TcpExtTCPReqQFullDrop TcpExtListenDrops
#kernel
TcpExtSyncookiesSent            0                  0.0
TcpExtListenDrops               3798               0.0
TcpExtTCPReqQFullDrop           3798               0.0
```

`ss`: `-H` no heading, `-t` TCP, `-n` numbers, `state syn-recv`: half-open connections. Columns: receive queue, send queue, own address, other side. (`::ffff:` is the way to write IPv4 in an IPv6 socket.) The foreign addresses are invented. `nstat -az` shows counters of the kernel (`-a` absolute, `-z` zeros too): name, number, rate. **`TCPReqQFullDrop`: 3798 requests were thrown away because the table was full.**

**SYN cookies** are the solution. The server stores **nothing** and hides the information in its own sequence number of the answer. If the client is real, it sends this number back with its ACK, and only then does the server take memory.

**A firewall can do this for the server** (**SYN proxy**). It finishes the handshake itself, and only then connects to the server. The side effect: from outside, the port looks open even if the server is dead. So test with a real page and not only with an open port.

> **In plain words:** instead of writing your name in the reservation book, the waiter gives you a ticket. He only sets the table for people who come back with a ticket.

```console
$ sudo sysctl -w net.ipv4.tcp_syncookies=1
$ curl -sS -m 2 http://10.2.0.80/
hello from web
$ nstat -az TcpExtSyncookiesSent
#kernel
TcpExtSyncookiesSent            1047               0.0
```

The flood goes on, but the visitor gets the page. On normal systems, the value 1 is the default: cookies are used only when the table is full.

### Rate limits and automatic blocking

`/run/netlab/guard.nft` in the lab (all inside `table inet guard { ... }`):

```text
set blocked {
  type ipv4_addr
  flags dynamic, timeout
  timeout 1m
}
chain forward {
  type filter hook forward priority filter; policy drop;
  ip saddr @blocked counter drop
  ct state established,related accept
  tcp dport 80 ct state new meter persource { ip saddr limit rate over 20/second burst 40 packets } counter drop
  tcp dport 80 ct state new accept
  iifname "outside" add @blocked { ip saddr } log prefix "guard: " counter drop
}
```

- `set blocked`: a list of addresses. `dynamic`: rules may fill it. Every entry disappears after one minute.
- First line of the chain: who is on the list is thrown away.
- `meter persource`: an own counter for **each** source address. More than 20 new connections per second (short: 40 at once) are dropped.
- Last line: who touches another port than 80 gets on the list. Real visitors never do that, a port scan always does.

**Fill the list by hand:** `sudo nft 'add element inet guard blocked { 203.0.113.77 timeout 1h }'` puts an address in for one hour. Without `timeout 1h`, it disappears after one minute, like all entries of this set. `sudo nft 'delete element inet guard blocked { 203.0.113.77 }'` takes it out. The rules stay untouched. And a set is fast: one look finds the address, whether it has 1 or 3000 entries. 3000 single rules would be read one after the other.

After a scan:

```console
$ sudo nft list set inet guard blocked
        elements = { 203.0.113.66 expires 46s949ms }
```

The attacker cannot open the web page any more, the friend can.

**Be careful with automatic blocking:** sender addresses of single packets can be forged. An attacker could make you block your own customers or your DNS server. Therefore short times and a list of exceptions. Well-known tools for this are fail2ban and CrowdSec, which read log files.

### IDS and IPS

| | **IDS** (detection) | **IPS** (prevention) |
| --- | --- | --- |
| Stands | Beside the line, gets a copy (mirror port, TAP) | **In** the line |
| Does | Reports | Drops the packets |
| If it is wrong | An unnecessary alarm | A blocked customer |
| If it fails | Nobody notices | Decide: line closed (fail closed) or open (fail open) |

**Where do you put the sensor?** **Outside** the firewall, it sees every attempt: much noise, and behind NAT it cannot say which computer is meant. **Inside**, it sees what really came through, and which of your computers behave strangely. If you have only one, put it inside.

**Open or closed when it fails?** Ask what is worse. An emergency exit must open, because life comes first (**fail open**). A firewall normally closes, because nothing unchecked may pass (**fail closed**).

Ways to recognize: **signature** (known pattern; does not know new attacks) and **anomaly** (different from usual; more false alarms). **False positive:** alarm without an attack. **False negative:** attack without an alarm, the worse one. Programs: Suricata, Snort, Zeek. With encrypted traffic, they see only names, sizes and times. A rule of Suricata or Snort, for example:

```text
alert tcp any any -> 10.2.0.0/24 22 (msg:"many SSH logins"; flags:S; detection_filter: track by_src, count 10, seconds 60; sid:1000001;)
```

Action (`alert` or `drop`), protocol, from where (address, port), to where (address, port). In brackets: the text of the message, only packets with SYN, only after more than 10 in 60 seconds from the same source, and the number of the rule.

- **EDR:** the watcher on the computer itself. It sees programs, not only packets.
- **SIEM:** collects all logs in one place and connects them: "Login at 3 o'clock **and** then 5 GB upload".
- **Honeypot:** a trap. A computer without any real task. Whoever contacts it is suspicious. **Honeynet**: a whole network of them.
  A honeypot can become a danger itself: whoever has taken it over stands in your network. So: an own segment, no way from there to the inside, nearly none to the outside, no real data, and its logs on another machine.

**The four cases:**

| | There **is** an attack | There is **none** |
| --- | --- | --- |
| **Alarm** | **True positive**: right | **False positive**: false alarm |
| **No alarm** | **False negative**: missed, the worst case | **True negative**: right, silence |

**On the network or on the computer?** A **NIDS** watches the traffic of a network. A **HIDS** watches **one** computer: its files, logs and programs. If the traffic is encrypted, the NIDS sees little. The HIDS still notices that a system file has changed.

### Filters for the way out

- **URL filter:** decides by the **address** or its category (malware, gambling). **Content filter:** looks **inside** the page or the file: words, kind of file, malware. Both usually in a proxy or an NGFW.
- **DNS filter:** dangerous names are not resolved.
- **Egress rules:** which server needs the internet at all? A database does not. So the thief cannot load tools or send data out.
- **DLP** (data loss prevention): looks for credit card numbers in outgoing data.

### Segmentation

Divide the network so that a problem stays small. The way from one computer to the next is called **lateral movement**, and segmentation makes it hard.

| Group | Why alone? |
| --- | --- |
| Guests, **BYOD** (own devices) | You do not control them. For phones that shall read company mail, there is **MDM** (mobile device management): the company demands a PIN, encryption and updates, keeps company data in a separate area, and can **delete** it from a distance. The worry of the people: does the boss see or delete my photos? So answer that before, in writing |
| **IoT**: cameras, lamps, door locks | Rarely get updates |
| **OT**, **ICS/SCADA**, **IIoT**: machines, power plants | 20 years old, may never be restarted. A scan can stop them. Separate, with a one-way or strictly watched gate |
| Servers, database | Only from the application |
| **Management** | Switches, hypervisors: only for administrators through a **jump box** (one well-guarded computer through which everybody must go) |
| Payment | Rules of the card companies |

**What is most important there?** **OT** means operational technology: the technology that moves real things, such as pumps and robots. IT only moves data. In the office, often secrecy. In a power plant or a factory: that people are **safe** and that it **keeps running**. **ICS** (industrial control system) is the general word for the control of machines. **SCADA** (supervisory control and data acquisition) watches plants that are spread over a large area, such as pipelines, from one centre.

**The office wants numbers from the factory?** Put a server between the two (**industrial DMZ**). The factory pushes its data there. The office reads only there. Nobody from the office reaches a machine.

**Microsegmentation:** rules between single machines, even in the same VLAN: security groups, NetworkPolicy.

How can this work for 2000 virtual machines? Nobody types it in. A central controller (**SDN**, [Network automation](/networking/40-automation/)) holds the rules by group, "web may talk to database", and gives them to every virtual switch. If a machine moves to another host, its rules move with it.

**The strongest separation: the air gap.** A network without any connection to others: machines in a factory, the last backup. But it is not perfect: malware comes in by USB stick, by the laptop of a technician, or in an infected update.

### Zero trust

The old idea: outside bad, inside good. The new one: **the place means nothing. Every access is checked.**

1. **Verify explicitly:** person, device, state of the device, place, time.
2. **Least privilege:** only this one application, only for this time.
3. **Assume breach:** act as if somebody is already in.

In practice: no VPN into the whole network, but a gate in front of each application (**ZTNA**, zero trust network access) with login, second factor and device check.

What is better than with a VPN? A VPN gateway is visible on the internet itself, and it usually checks your device once, at login. ZTNA checks person and device again and again.

**A limit of ZTNA:** only the device of the user can start a connection. Nobody can reach the laptop from the company. So the management of software needs an agent that fetches its jobs itself, and the telephone program must register outwards.

The two parts have names. The **policy decision point** thinks: who, which device, from where, is that normal? The **policy enforcement point** is the gate that opens or stays closed, for each access. And from the internet, the application is **invisible**: only the gate can be reached.

**And if the thinking part is slow or dead?** Slow: every new access waits. Dead: nobody new comes in, and running sessions go on until the next check. So decide before, for each application: stay closed, or use the last decision for a short time. Build it several times, at different places, measure how long a decision takes, and have one well-guarded emergency access.

**How can an application be reached if no door is open?** A trick with the direction. A small program inside, the **connector**, opens a connection from inside **out** to the provider of the gate, over TCP 443. The user also goes to the provider and logs in there. The provider joins the two. Whoever scans your address finds no open port.

**In which order does a company change?** First make lists: people, devices, applications, who needs what. Then one login for all (SSO) with MFA, and management of the devices. Then a small test group. Then application by application, first only logging. Old programs that know no modern login go behind such a connector or into their own closed network. The old VPN is switched off last.

> **In plain words:** the old office checks you at the street door, then all rooms are open. The new office has a card reader at every room.

**SASE** (secure access service edge) = network (SD-WAN) and security together, as a service from the cloud. The security half alone is called **SSE** (security service edge). It contains: **SWG** (secure web gateway: filter for the web), **CASB** (watches cloud services), **ZTNA**, and a firewall as a service. **For whom?** For companies with many branches, people at home, and applications in the cloud. Without it, all traffic goes to the firewall in the head office first and from there to the cloud: a long detour. With it, everybody goes to the nearest place of the provider, and the same rules count everywhere.

**Shadow IT:** people use services that the IT department does not know, for example a private cloud storage for company files. A **CASB** (cloud access security broker) finds out which cloud services are used, and enforces rules. A ban alone does not help, because the need is real. So offer a good, allowed service.

**A side effect of SSE:** web sites now see the address of the provider, and not yours. So pages appear in the wrong language, and a partner who allows only your address refuses you. Ask the provider for an own fixed address, or let this traffic go out directly.

### Passwords and proofs

**How are passwords attacked?**

| Attack | How | What helps |
| --- | --- | --- |
| **Brute force** | **All** combinations: aaaa, aaab, aaac | Length: each character multiplies the time |
| **Dictionary** | A **list** of likely words: Summer2026!, football | No words from life, block lists |
| **Password spraying** | **One** common password at **many** accounts. So no account reaches the limit for locking | Look at all accounts together, MFA |
| **Credential stuffing** | Name and password from a **stolen list** of another website | Never use one twice, MFA |

**The side door past MFA:** very old mail and login methods (*legacy authentication*, for example IMAP with name and password) cannot ask for a second factor at all. Attackers look exactly for these. So block them. Otherwise, MFA protects only the front door.

**App password:** an old program cannot ask for a second factor. Some services then give you a long extra password, only for this program. It goes **around** the second factor, so it is only a help for a short time. Delete it when you no longer need it. The **real** cure is a program that knows *modern authentication* (OAuth 2.0): it opens the login page of the provider, this page asks for the second factor, and the program gets only a token. Web mail in the browser does the same.

At the login page, a lock or a growing pause after some errors stops the first two. With a stolen database, the attacker tries at home without any limit: then only length and slow [hashes](/networking/27-tls/) help.

**A password policy** has these parts:

| Part | Usual | Why |
| --- | --- | --- |
| **Length** | At least 12 to 15 characters | Counts more than strange characters |
| **Complexity** | Large, small, number, character | Older rule. People write `Summer1!`. Long sentences are better |
| **History** | Not the last 10 again | |
| **Expiry** | Today only after a leak or a suspicion | Whoever must change every 30 days takes Summer1, Summer2, Summer3 |
| **Lockout** | After 5 to 10 errors, for some minutes | Against guessing. Too strict: anybody can lock out your people |
| **Block list** | Known stolen and common ones forbidden | |
| **Management** | A **password manager** makes and stores a different one for each page | You remember only one |
| **Alternatives** | MFA, certificates, biometrics, passkeys | See below |

**Your password manager offers nothing? Be suspicious.** It fills in the password only on **exactly** the saved domain. If the page looks like your bank and the manager stays silent, the address is probably false.

**Locked again and again after a new password?** A device still tries the old one: mail on the phone, a network drive, a scheduled task, an old session. In the security log of the domain controller, the message about the lock names the **computer** that asked. Repair the password there first, and only then unlock.

On Cisco devices: `security passwords min-length 12` and `login block-for 120 attempts 3 within 60` ([Switches and routers](/networking/10-network-devices/)).

**MFA:** two **different** kinds of: something you **know** (password), you **have** (phone, key), you **are** (biometrics). Password plus PIN is not MFA: both are "know". From weak to strong:

| Second proof | Weak point |
| --- | --- |
| **SMS code** | The attacker gets a second SIM card for your number (*SIM swap*) |
| **Push**: "Was that you? Yes / No" | He sends 50 questions at night, until you tap yes (**MFA fatigue**). Better: type a number that you see on the screen |
| **Code of an app (TOTP)** | You can still type it into a false page |
| **Passkey, FIDO2 key** | The best. See below |

**Two more kinds** that some exams name: **where** you are (location), and **how** you do something (for example, how you type).

**If a push comes that you did not start:** somebody already **has your password**. Tap no, report it, change the password.

**How does TOTP work?** (time-based one-time password.) The QR code at the beginning contains a **secret**. From then on, phone and server have the same one. Both calculate from *secret + current time* a new code every **30 seconds**. No network is needed. But if the clock of the phone is wrong, the codes don't fit. (The sister **HOTP** counts presses of a button, not time.) Another meaning of *time-based*: access only at **certain times**, for example the cleaning company Monday to Friday 18 to 20.

**A passkey** is a pair of keys, as with SSH. The private one stays in the phone or the USB key and is opened with a finger. It is tied to the **real name** of the website. At `sh0p.example`, it simply does not answer. So phishing has nothing to steal.

**Biometrics:** nothing to forget or lose, and hard to pass on. But: sometimes it accepts a wrong person or refuses the right one, and a stolen fingerprint **cannot be changed**. So the finger should only open the key in your own phone.

- **Certificates** for machines.
- **Geofencing:** login only from certain countries. A small help, because a VPN goes around it.
- **Impossible travel:** login in Oslo at 9:00, in Sydney at 9:20. Nobody flies so fast. An innocent reason can be a VPN. So this is a reason to ask, not to lock at once.
- **Conditional access:** rules that put all this together. "From a company laptop in the office: come in. From a private device: only with MFA. From an unusual country: no."
- **Offboarding:** on the last day of an employee: lock the account, end open sessions, withdraw VPN keys and certificates, change shared passwords, take back badge and devices. **Lock, don't delete:** the files and logs still belong to somebody, and an error can be undone.
- **Administrators** (*privileged access management*): two accounts each, one for mails and one for admin work. Admin rights only for some hours. One emergency password in a safe, with an alarm when it is used. Sessions are recorded.
- **Programs** need an own account, too: a **service account**, with only the rights for this job, a long secret, and no login at a screen. Never use the account of a person: when Anna changes her password or leaves, the backup stops, and the log says "Anna" for everything.

**The same local password on all PCs is a master key.** Windows logins with the old method NTLM do not need the password: its **hash** is enough. An attacker who has one PC takes the hash of the local administrator and opens all the others (**pass-the-hash**). The cures: a different random password on each PC (**Windows LAPS** does it by itself), no SMB and RDP between PCs, and domain administrators never log in at a normal PC.

**Impossible travel, and still harmless:** the table that turns addresses into places is wrong. Or the mobile provider has its exit in another country. Or a cloud service fetches the mails for the user. If it is real: end all sessions, new password, check the devices for the second proof, and look at what was opened.

### Physical security

Whoever stands in front of the switch has won: password reset by the console takes minutes. So: locked rooms and racks, badge readers, biometrics, cameras (they do not prevent, they prove), an **access control vestibule** (mantrap: two doors, only one opens), visitors with company, sensors for opening. And **awareness training** for everybody: people are the most used way in.

**Lock the sockets, too.** There are small plastic locks for empty RJ45 and USB sockets that open only with a tool. Together with a switched-off port or 802.1X, this is good for halls and meeting rooms.

**What does an electric door do without power?** **Fail-safe**: it opens. You need this on escape routes. **Fail-secure**: it stays locked. Ask this question before a door lock hangs on PoE, because then a dead switch decides.

**Old badges can be copied** by somebody who stands beside you. Use modern encrypted cards, or a second proof at the door, such as a PIN.

**Charging sockets in public** can also carry data (**juice jacking**). Use your own charger in a normal power socket, or a cable that can only charge.

Every protection belongs to one of four **kinds**:

| Kind | Does | Example |
| --- | --- | --- |
| **Preventive** | Stops it | Lock, badge reader, firewall |
| **Detective** | Notices it | Camera, motion sensor, log |
| **Corrective** | Repairs the damage | Backup |
| **Deterrent** | Frightens off | Sign "video recording" |

**A security program** in a company has three parts, and exams ask for the difference:

| | Who | How | Example |
| --- | --- | --- | --- |
| **Awareness** | **Everybody** | Short, again and again | Posters, a test phishing mail each month |
| **Training** | One **role** | A course with a goal and a record | Administrators learn to harden switches, accounting learns to check invoices |
| **Physical access control** | Everybody who comes in | Doors and rules | Badge, visitor list, locked racks |

### Encryption everywhere

**In transit** (on the way): TLS, IPsec, SSH, MACsec on the cable. **At rest** (stored): encrypted disks, so that a stolen one is worthless. **Key management:** who has the keys, where are they, when are they changed? A key beside the lock protects nothing.

**What encrypted storage does not help against:** a stolen **account**, or a folder that is open to everybody. The service unlocks the data for whoever is allowed. In a cloud, you can bring your **own key** (customer-managed key). Then you control who uses it and can take it back. But if you lose the key, the data is lost.

**Where does the key of an encrypted disk stay?** In the **TPM** (trusted platform module), a small chip on the board of the computer that keeps keys. **BitLocker** of Windows uses it. The chip gives the key out only if the computer starts unchanged. Take the disk out and put it into another PC, and it stays locked. For repairs, there is a long **recovery key**. Store it somewhere else than on this PC.

**Delete a disk in one second: crypto erase.** If **everything** on the disk was encrypted from the first day, you only destroy the **key**. The data is still there, but nobody can read it. The condition: no copy of the key exists anywhere, and that includes the recovery key.

**Protect the start of the PC, too.** Otherwise a thief starts a foreign system from a USB stick and reads your disk. In the firmware (**UEFI**, the successor of the BIOS): switch off **booting from USB**, set an **administrator password** for the firmware, and leave **Secure Boot** on (only signed systems may start). Together with an encrypted disk, this is a good protection.

### Laws and standards

| Name | About |
| --- | --- |
| **GDPR** | Personal data of people in the EU. Report a leak to the authority for data protection within 72 hours, counted from the moment when you **know** of it. If the danger for the people is high, tell them, too, without delay |
| **PCI DSS** | Everybody who handles card data. Scans, logs, encryption. A separate network is not demanded but recommended: checked are the systems that touch card data, **and** all that are connected to them or can influence their security. In one flat network, that is every office PC. With a real separation, the check becomes smaller and cheaper. You must prove by tests that it is really separate |
| **Data locality** | Some data may not leave a country. Look at the cloud region and the backup |
| **ISO 27001**, **NIST CSF** | How to organize security |
| **AUP** (acceptable use policy) | The house rules: what may employees do with devices and network of the company? Private use, no illegal downloads, no shared passwords, "we record this and that". Everybody signs, so that nobody can say "I did not know" |
| **NDA** (non-disclosure agreement) | A signed promise: "I tell nobody what I learn here." For employees, suppliers and visitors who see confidential things |
| **CIS Benchmarks** | Lists for hardening single systems |

**What is personal data?** Everything that can lead to one person. Not only name and birthday, but also a user name, and even an **IP or MAC address with a time** in your log.

**Four kinds of papers:**

| Paper | Says | Example |
| --- | --- | --- |
| **Policy** | What must be | "Every remote access needs two proofs" |
| **Standard** | Exact values | "TLS 1.2 or newer, 12 characters" |
| **Procedure** (SOP) | How, step by step | "1. Open the console. 2. ..." |
| **Guideline** | What we recommend | "Better take a passphrase" |

**A shop without card data:** the customer types the card number on the page of the payment company. So the numbers never touch your network, and very few PCI rules remain for you. But protect the page that leads there, because an attacker could change the link.

**Not all data need the same lock.** So companies sort them into classes (**data classification**):

| Class | Example | What follows |
| --- | --- | --- |
| **Public** | Press release, menu of the café | Everybody may see it |
| **Internal** | List of phone numbers, plan for the shifts | Only employees |
| **Confidential** | Salaries, customer data | Only named people, encrypted, not in private mail |
| **Restricted** | Keys, passwords, configuration of the firewall | Very few people, each access is logged |

The class decides who gets in, where the data may be stored and sent, how long they are kept, and how they are destroyed.

**The simple rules behind data protection:** collect only what you need. Say what for. Keep it only for a fixed time, then delete it. Let only the right people see it. Example guest Wi-Fi: nobody needs the birthday of the guest, and the log of connections is deleted after the fixed time.

**"Delete my data", and what about the backups?** Usually, you cannot take one person out of a backup. So the backup is deleted as a whole after its fixed time. Until then, keep a list of deletions and repeat them if you ever restore it. Security logs may be kept, but for a named purpose, for a limited time, and only for few people. "For ever" has no good reason.

An **audit** compares: is it done as written?

### When it happens: incident response

1. **Prepare:** list of contacts, backups, exercises.
2. **Detect and analyse:** real or false alarm? What is affected?
3. **Contain:** take the computer off the network, but do **not** switch it off (the memory is evidence).
4. **Eradicate:** remove the cause. In doubt, install new.
5. **Recover:** bring back, watch.
6. **Lessons learned:** without blame.

**During an attack, the attacker may read along.** So do not talk about your plan in the mail or chat of the company. Prepare another way before: a list of telephone numbers on paper, a separate chat.

**Write from the first minute.** When and how was it found? Which systems and data are affected? Each action with time and name. And save the logs before they are overwritten. If card data are stolen, inform your bank or the card companies **at once**, while the repair goes on: the contracts demand it.

**Which backup is clean?** Perhaps the attacker was already inside for three weeks. Then the backups of these weeks contain his back door, too. So, in this order:

1. Stop the automatic deletion of old backups.
2. Find the **day of the break-in**.
3. Take the systems from a backup **before** this day, or install them new. Bring back newer **data** only after a check.
4. Before you connect them again: close the hole, install the updates, change **all** passwords and keys, and scan in a separated network.

**What do you search for?** For **indicators of compromise** (**IOC**): traces of a known attack. The hash of a file, an IP address, a domain name. Others publish them, and you search for them in your logs and on your computers.

**If it may go to court,** the evidence must be beyond doubt. Then a **chain of custody** is needed: a list without gaps of who had the disk, when, and why. Seal the original. Make a copy bit by bit, with a **write blocker** between them (a device that lets you read but never write). Compare the hash of both, and work only with the copy.

**What disappears first is saved first** (**order of volatility**): the memory, then the open connections and running programs, then the disk, and last the backups.

## Worked example

**Problem:** the monitoring says: "`cam-07` (a camera, 10.40.0.17) opened 1900 connections in ten minutes."

1. **What is normal?** A camera talks to one recorder. Flow data show: port 445 to 10.10.0.1, .2, .3 and so on. This is a scan of the network: it is infected, and searches for others.
2. **Contain:** put the port in the quarantine VLAN. Not off.
3. **How far did it get?** Log of the firewall: `IN=iot OUT=office ... DPT=445` dropped, 1900 times. The segmentation held.
4. **How did it get in?** Port 23 (Telnet) was reachable from the internet, default password. Automatic port forwarding by the router (UPnP).
5. **Repair:** reset, new firmware, password, no forwarding, UPnP off. Check all other cameras of the same type.
6. **Lesson:** without the VLAN for cameras, this would be a ransomware story.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. Needed: `sudo apt install nmap hping3`. Everything stays inside your machine.

1. `sudo ./32-network-defence/setup.sh`
2. **Scan:** `on attacker nmap -Pn -n -p- 10.2.0.80`. Compare with `on web ss -tln`. Which port does nmap not find, and why?
3. **The guard:** `on fw nft -f /run/netlab/guard.nft`, then `on friend curl http://10.2.0.80/`.
4. `on attacker nmap -Pn -n -F --max-retries 0 10.2.0.80` (`-F`: the 100 most common ports; do not try again). Then `on attacker curl -m 2 http://10.2.0.80/` and the friend again.
5. `on fw nft list set inet guard blocked` and `sudo dmesg | grep guard: | tail -1`. Wait one minute: the attacker may come back.
6. **Flood:** `on fw nft flush ruleset`, then `sudo ./32-network-defence/break.sh`. Try as friend, look with `ss` and `nstat` on `web`, switch on the cookies.
7. `sudo ./32-network-defence/teardown.sh`

## Exercises

**Recall**

1. What is the difference between a vulnerability and a threat?
2. `open`, `closed`, `filtered`: what came back each time?
3. Name the three principles of zero trust.

**Apply**

4. Which part of CIA is hurt: (a) ransomware, (b) a listened phone call, (c) a changed price list?
5. Change `guard.nft`: 5 new connections per second, block for 10 minutes. Which two lines?
6. Which kind of DDoS: (a) 300 Gbit/s UDP from port 53, (b) 400,000 half-open connections, (c) 9000 logins per second?

**Troubleshoot**

7. The monitoring server of your company was suddenly blocked by the guard rule. Why, and what do you do?
8. The IPS is new, and the order page does not work for some customers. How do you proceed?
9. The line is full with UDP, your firewall drops everything correctly, but the shop is still unreachable. Why?

**Design**

10. Plan the segments for a factory with office, 60 machines, 40 cameras, guests.
11. A supplier must maintain one machine from outside. How, without VPN into the whole network?
12. You have money for only one: IPS, MFA for all, or a new firewall. What do you take, and why?

<details>
<summary>Solutions</summary>

1. The weak point itself; and somebody or something that could use it.
2. SYN-ACK; RST; nothing.
3. Verify explicitly, least privilege, assume breach.
4. Availability; confidentiality; integrity.
5. `limit rate over 5/second` and `timeout 10m`.
6. Volume (DNS amplification); protocol (SYN flood); application.
7. It tests other ports, too, and got on the list. Add an exception before the last line: `ip saddr ADDRESS accept`.
8. Look for the signature in the log, first set it to "only report" for this rule, check, report the false positive. New IPS always start in watching mode.
9. The packets have already filled the line when they arrive at the firewall. Only the provider or a protection service in front of it can help.
10. Office, machines (OT) with a gate in between, cameras only to the recorder, guests only internet, management separate with a jump box.
11. ZTNA or a jump box with MFA, only this machine, only during the appointment, recorded.
12. MFA: stolen passwords are one of the most frequent ways in, and it is cheap.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./32-network-defence/break.sh`.

**What the users report:** "The page does not open, or only sometimes." The server is not busy, and the program is running. Find proof of the kind of attack, make the page work **while the attack goes on**, and say why blocking the source addresses does not help here.

<details>
<summary>Solution</summary>

1. `on web ss -Htn state syn-recv`: half-open connections from strange addresses all over the world. `on web nstat -az TcpExtTCPReqQFullDrop`: grows with every call. It is a SYN flood.
2. `on web sysctl net.ipv4.tcp_syncookies`: 0. Somebody switched them off.
3. `on web sysctl -w net.ipv4.tcp_syncookies=1`. The friend gets the page at once. `TcpExtSyncookiesSent` grows.
4. The senders are invented, each one comes only once. A list of blocked addresses would become endless and hit innocent people. A limit per source does not help for the same reason.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Ransomware encrypts all files. Which goal is hurt first of all?
- Confidentiality
- Integrity
+ Availability
! Often confidentiality too, if data were copied before.

? nmap reports "filtered". What happened?
- An RST came back
+ No answer came back
- The port is open
! Usually a firewall that drops.

? Which kernel feature helps against a SYN flood? Type the two words.
~ syn cookies
~ syncookies
~ syn cookie
! The server stores nothing until the client has proved that it exists.

? What is the main difference between IDS and IPS?
+ IDS reports, IPS stands in the line and blocks
- IDS is for IPv6
- IPS only reads logs
! That is why a false alarm of an IPS hurts more.

? A computer without a real task is there to attract attackers. What is it called? Type the word.
~ honeypot
! Several of them are a honeynet.

? Which idea belongs to zero trust?
- Whoever is inside is trusted
+ Every access is checked, no matter where it comes from
- Firewalls are not needed any more
! The place means nothing.

? Small questions with a forged sender, big answers to the victim. What is this?
- SYN flood
+ Amplification
- Phishing
! With open DNS or NTP servers.

? What is an exploit?
- The weak point
- The possible damage
+ The way or tool to use a weak point
! Vulnerability, threat, exploit, risk: learn the four.

? Which rules must a shop follow that handles card data? Type the abbreviation.
~ pci dss
~ pci
~ pci-dss
! Payment Card Industry Data Security Standard.

? An infected pc is found. What do you do first?
- Switch it off and install new
+ Separate it from the network, but leave it on
- Wait until the evening
! Contain it, keep the evidence.
```

## Common mistakes

- **Buying tools instead of closing holes.** Updates, MFA, backups and segmentation prevent most of it.
- **An IDS whose messages nobody reads.**
- **Backups that are reachable from the same network.** Ransomware encrypts them first.
- **Forgetting the way out.** Most networks filter only inwards.
- **Security by hiding** (SSH on port 2222): makes logs quieter, stops nobody.
- **Trying a scan at work without asking.**

## In production

- **Cloud:** protection against volume attacks is built in (AWS Shield, Cloudflare). Flow logs and GuardDuty-like services search for signs.
- **Kubernetes:** by default, every pod can talk to every other. The first NetworkPolicy should be "deny all".
- **Regular scan from outside,** automatically, and compare with yesterday: a new open port is an alarm.
- **Purple team:** attackers and defenders practise together.

## Oral questions

1. *Threat, vulnerability, exploit, risk: explain with an example.* Strong answer: one story with all four, and mitigation. ([The words](#the-words))
2. *How does a SYN flood work, and why do cookies help?* Strong answer: memory for half-open connections, information in the sequence number, false senders. ([SYN flood](#syn-flood-in-the-lab))
3. *What does zero trust mean in practice?* Strong answer: three principles, ZTNA, device state, not a product. ([Zero trust](#zero-trust))
4. *An attacker controls the web server. What stops him?* Strong answer: zones, egress rules, least rights, IDS, SIEM. ([Segmentation](#segmentation))
5. *What do you do in the first hour of a break-in?* Strong answer: analyse, contain without switching off, inform, evidence. ([Incident response](#when-it-happens-incident-response))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `nmap -sn NET` | Who is there? |
| `nmap -Pn -n -p- HOST` | All TCP ports |
| `nmap -sU -p 53,161 HOST` | UDP ports |
| `ss -tulpn` | What am I listening on? |
| `ss -Htn state syn-recv` | Half-open connections |
| `nstat -az TcpExtListenDrops` | Dropped requests |
| `sysctl net.ipv4.tcp_syncookies` | Cookies on? |
| `nft list set inet guard blocked` | Blocked addresses |

| Short | Long |
| --- | --- |
| IDS, IPS | Detection, prevention |
| SIEM, EDR | Logs together, watcher on the computer |
| ZTNA, SASE, SSE | Access per application, network + security as a service, security only |
| SWG, CASB, DLP | Web filter, cloud watcher, against data leaks |

## Primary sources

- [NIST SP 800-207: zero trust architecture](https://csrc.nist.gov/pubs/sp/800/207/final), [NIST SP 800-61: incident response](https://csrc.nist.gov/pubs/sp/800/61/r3/final)
- [RFC 4987: SYN flooding](https://www.rfc-editor.org/rfc/rfc4987), [BCP 38: ingress filtering](https://www.rfc-editor.org/info/bcp38)
- [Nmap reference guide](https://nmap.org/book/man.html), [nftables: sets and meters](https://wiki.nftables.org/wiki-nftables/index.php/Meters)
- [MITRE ATT&CK](https://attack.mitre.org/), [CIS Controls](https://www.cisecurity.org/controls)

```next
You know how to turn a catastrophe into a bad afternoon.
Mira is on holiday, in a hotel with a Wi-Fi called "FREE". She has to look at the books, and they are on the server in the café. Two hostile worlds lie in between. You send her a tiny file with twelve lines. After that, it is as if she sat in her office.
/networking/33-wireguard/ | VPN and WireGuard
```
