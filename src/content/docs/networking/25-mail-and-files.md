---
title: Mail, files and other services
description: The way of a mail with SMTP, IMAP, SPF, DKIM and DMARC, then FTP, SFTP, TFTP, SMB, NFS, LDAP, RDP and SIP, and the big port table.
sidebar:
  label: Mail, files and other services
  order: 25
---

*Tested on Ubuntu 26.04.1 LTS with swaks 20240103, curl 8.18, dnsmasq 2.92 and pyftpdlib 2.1.0. The mail server of the lab is a small program of our own, only for learning. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

## Why this matters

The accountant gets a mail from the boss: "Please pay this bill today." Sender: the right address. She pays 48 000 euros. The boss has never written this mail. How is that possible? Because anybody may write any sender on a letter, and mail was built in 1982, when all users knew each other.

This page explains the services that every company uses beside the web: mail, files, remote desktop, phone, directory. For each one, you learn what it is, which ports it needs, and what goes wrong.

## Objectives

After this page you can:

- follow a mail from the sender to the mailbox, with every server and protocol
- read an SMTP conversation and the header of a mail
- explain SPF, DKIM and DMARC, and why all three are needed
- compare FTP (active and passive), SFTP, FTPS, SCP, TFTP, SMB and NFS
- name what LDAP, RDP and SIP do
- match about 40 services with their ports

## Prerequisites

- [TCP and UDP](/networking/18-tcp-and-udp/)
- [DNS](/networking/21-dns/)

## Mental model

Mail works like **paper mail**:

1. You throw the letter into **your** post box (**submission**, port 587).
2. Your post office looks up which post office is responsible for the other town (**MX record** in DNS).
3. It drives there and hands over the letter (**SMTP**, port 25).
4. The other post office puts it into the mailbox of the receiver.
5. The receiver goes to the mailbox and reads (**IMAP**).

```mermaid
flowchart LR
  me["me<br/>mail program"] -->|"1: SMTP 587<br/>with login"| s1["mail server of<br/>elsewhere.example"]
  s1 -.->|"2: MX of shop.example?"| dns["DNS"]
  s1 -->|"3: SMTP 25<br/>no login"| s2["mail server of<br/>shop.example"]
  s2 --> box[("mailbox<br/>anna")]
  box -->|"4: IMAP 993"| anna["anna<br/>mail program"]
```

And as with paper: the sender on the **envelope** and the name in the **letter** can be different. Nobody checks. This is the root of all mail problems.

## In depth

### SMTP: a conversation in clear text

**SMTP** (Simple Mail Transfer Protocol) is a conversation of short lines. The tool `swaks` plays a mail server and shows both sides:

```console
$ swaks --to anna@shop.example --from me@elsewhere.example
=== Trying mail.shop.example:25...
=== Connected to mail.shop.example.
<-  220 mail.shop.example ESMTP lab
 -> EHLO lab
<-  250 mail.shop.example
 -> MAIL FROM:<me@elsewhere.example>
<-  250 2.1.0 OK
 -> RCPT TO:<anna@shop.example>
<-  250 2.1.5 OK
 -> DATA
<-  354 End data with <CR><LF>.<CR><LF>
 -> Date: Wed, 23 Dec 2026 08:29:20 +0000
 -> To: anna@shop.example
 -> From: me@elsewhere.example
 -> Subject: test Wed, 23 Dec 2026 08:29:20 +0000
 -> Message-Id: <20261223082920.016637@lab>
 -> X-Mailer: swaks v20240103.0 jetmore.org/john/code/swaks/
 ->
 -> This is a test mailing
 ->
 ->
 -> .
<-  250 2.0.0 Queued
 -> QUIT
<-  221 2.0.0 Bye
=== Connection closed with remote host.
```

`->` we send, `<-` the server answers, `===` remarks of the tool, `<**` an error answer.

- **220**: the server greets.
- **EHLO**: "Hello, I am lab." The server may list here what it can do, for example `STARTTLS`.
- **MAIL FROM, RCPT TO**: the **envelope**: from whom, to whom. Only this counts for the delivery.
- **DATA**: now comes the **letter** with its header lines (Date, To, **From**, Subject), an empty line, and the text. The user sees only this part.
- A line with only a dot: end.
- **250 Queued**: "I have it. Now I am responsible."

The first digit of the answer:

| Code | Meaning | What the sending server does |
| --- | --- | --- |
| 2xx | OK | Goes on |
| 3xx | Go on, I am waiting for data | |
| **4xx** | **Not now** (full, overloaded, greylisting) | Keeps the mail and tries again, for up to five days |
| **5xx** | **Never** | Gives up, the sender gets an error mail (**bounce**, NDR) |

Two rejections from the lab:

```console
 -> RCPT TO:<nobody@shop.example>
<** 550 5.1.1 No such user here

 -> RCPT TO:<x@other.example>
<** 554 5.7.1 Relay access denied
```

The second one is important. "I take mail for shop.example, but I do not carry letters to others." A server that passes on mail for everybody is an **open relay**. Spammers find it within hours, and then nobody accepts your mail any more.

**The three SMTP ports:**

| Port | For | |
| --- | --- | --- |
| **25** | Server to server | Many providers block it for home users and cloud machines, against spam |
| **587** | Your program to **your** server (submission) | With login. Starts readable, then `STARTTLS` switches to encryption |
| **465** | The same, encrypted from the first byte | "SMTPS" |

(Some exam lists of CompTIA write "SMTPS 587".)

### Reading mail: IMAP and POP3

| | **IMAP** | **POP3** |
| --- | --- | --- |
| Port, with TLS | 143, **993** | 110, **995** |
| Idea | Mails **stay on the server**. All devices see the same | **Fetch** and usually delete on the server |
| Folders, "read" marks | On the server | Only on this device |
| Today | Normal | Rare, for simple programs |

Microsoft Exchange and Outlook speak their own protocol over HTTPS (443). Webmail is only a web page.

### False senders: SPF, DKIM, DMARC

In the lab, we write as the boss:

```console
$ swaks --to anna@shop.example --from boss@shop.example --header 'Subject: pay now' --body 'please'
 -> MAIL FROM:<boss@shop.example>
<-  250 2.1.0 OK
<-  250 2.1.5 OK
<-  250 2.0.0 Queued
```

Accepted, although we are a stranger. Our little server checks nothing. Real servers use three tools. All three are **TXT records in DNS** of the sender's domain:

| | Question | Like |
| --- | --- | --- |
| **SPF** | Which **servers** may send for this domain? | A list at the gate: "Only these postmen are ours" |
| **DKIM** | Is the letter **signed** by the domain and unchanged? | A seal |
| **DMARC** | What shall you do if neither fits **the name that the user sees**? And tell me about it | The instruction for the gatekeeper |

**SPF:**

```console
$ dig +short TXT shop.example
"v=spf1 ip4:10.5.0.25 -all"
```

`v=spf1` the version, `ip4:...` this address may, `-all` nobody else. `~all` would mean "others are suspicious". `include:_spf.google.com`: also those of Google. A weakness: SPF checks only the **envelope**, and it breaks when a mail is forwarded.

**DKIM:** the sending server signs text and header lines with a private key, and writes the signature into the header. The public key is in DNS under a name like `selector1._domainkey.shop.example`. It survives forwarding. But the signature may be from **another** domain than the one the user sees.

**DMARC** connects both with the visible sender (**alignment**):

```console
$ dig +short TXT _dmarc.shop.example
"v=DMARC1; p=reject; rua=mailto:dmarc@shop.example"
```

`p=` is the rule: `none` only watch, `quarantine` into the spam folder, `reject` refuse. `rua=` where to send the daily reports. A mail passes if SPF **or** DKIM is good **and** the domain is the same as in the visible `From`.

**The safe order for a company:** make a list of all systems that send mail (shop, newsletter, printer, monitoring). SPF and DKIM for all of them. DMARC with `p=none`, read the reports for some weeks. Then `quarantine`, then `reject`. If you start with `reject`, your own bills land in the bin. Google, Yahoo and Microsoft demand all three from big senders.

And also needed: a **PTR record** for the address of the mail server, and a name in EHLO that fits it.

**A spam gateway** is a server before the real one. It checks these three, looks into lists of bad addresses (**DNSBL**), searches for malware, and puts suspicious mails into quarantine.

### Read the header of a mail

Every server on the way adds a `Received` line **at the top**. So read **from bottom to top**. This is our test mail in the mailbox:

```console
$ curl -s pop3://anna:secret@10.5.0.25/1
Return-Path: <me@elsewhere.example>
Received: from lab (10.5.0.10) by mail.shop.example; Wed, 23 Dec 2026 08:29:21 +0000
Date: Wed, 23 Dec 2026 08:29:20 +0000
To: anna@shop.example
From: me@elsewhere.example
Subject: test Wed, 23 Dec 2026 08:29:20 +0000
...
```

- **Return-Path**: the sender on the **envelope**. Compare it with **From**. If they are different, look closely.
- **Received**: who gave it to whom, when. `lab` is what the other one **said** about himself, 10.5.0.10 is what the server **saw**. Believe only the lines of your own servers.
- With real servers, there is also **Authentication-Results: spf=pass dkim=pass dmarc=pass**. Look here first.

### Files: FTP and its two connections

**FTP** (File Transfer Protocol) is from 1971. Name, password and data are readable. You should not use it any more. But every exam asks about it, and old machines still speak it.

Its speciality: **two TCP connections**. One for commands (**control**, port 21), and a new one for each file or list (**data**).

```mermaid
sequenceDiagram
  participant C as client
  participant S as server, port 21
  Note over C,S: Active: the SERVER calls back
  C->>S: PORT: call me on port 39917
  S->>C: new connection from port 20 to 39917
  Note over C,S: Passive: the CLIENT calls twice
  C->>S: PASV or EPSV
  S->>C: come to my port 40008
  C->>S: new connection to 40008
```

- **Active:** the server opens the data connection **to** the client. The firewall and the NAT at the client see a stranger who knocks, and block. So it hardly works today.
- **Passive:** the client opens both. The firewall at the **server** must also allow a range of high ports.

```console
$ curl -sv ftp://10.5.0.21/sw7.cfg
< 220 pyftpdlib 2.1.0 ready.
> USER anonymous
< 331 Username ok, send password.
> PASS ftp@example.com
< 230 Login successful.
> EPSV
< 229 Entering extended passive mode (|||40008|).
> RETR sw7.cfg
< 125 Data connection already open. Transfer starting.
< 226 Transfer complete.
configuration of switch 7
```

(Shortened.) `EPSV` is the newer form of `PASV`. The server answers "port 40008". `RETR` gets the file. **The typical fault: the login works, but the list of files hangs.** Then the data connection is blocked.

| | Port | Encrypted | Note |
| --- | --- | --- | --- |
| **FTP** | TCP 21, 20 or high ports | No | |
| **FTPS** | TCP 21 (or 990) + high ports | Yes, with TLS | FTP with TLS. Difficult for firewalls |
| **SFTP** | **TCP 22** | Yes | **No FTP at all.** A part of SSH. One single connection |
| **SCP** | TCP 22 | Yes | Copy over SSH, simpler than SFTP |
| **TFTP** | **UDP 69** | No | No login at all, no list, only get and put |

SFTP and FTPS are easily mixed up. **S in front: SSH. S at the end: SSL/TLS.**

**TFTP** (Trivial FTP) is so small that it fits into the start program of a switch, a phone or a network card. It is used to load operating systems and configurations:

```console
IP 10.5.0.10.57505 > 10.5.0.21.69: TFTP, length 46, RRQ "sw7.cfg" octet tsize 0 blksize 512 timeout 6
IP 10.5.0.21.34150 > 10.5.0.10.57505: UDP, length 33
IP 10.5.0.10.57505 > 10.5.0.21.34150: UDP, length 4
IP 10.5.0.21.34150 > 10.5.0.10.57505: UDP, length 30
IP 10.5.0.10.57505 > 10.5.0.21.34150: UDP, length 4
```

RRQ is a read request: file, `octet` (as it is, byte by byte), and wishes: size of the file, 512 bytes per block, repeat after 6 seconds. **The answer comes from another port** (34150), not from 69. Then one block, one confirmation, one block... So it is slow over long ways: one block per round trip.

### Files in the office: SMB and NFS

With FTP you copy files. With these two, you work with them **as if they were on your own disk**.

| | **SMB** (also called CIFS) | **NFS** |
| --- | --- | --- |
| World | Windows, network drives, printers. On Linux: Samba | Linux, Unix, VMware |
| Port | **TCP 445**. Very old: 137 to 139 with NetBIOS | **TCP 2049** (version 4). Version 3 also needs 111 and others |
| Looks like | `\\server\share` | `server:/export/data` |
| Login | User with password or Kerberos | Often by the **address** of the computer; version 4 with Kerberos |

**Never open 445 to the internet.** The worm WannaCry spread this way in 2017. Many providers block it.

For whole disks over the network (block storage), there are **iSCSI** (TCP 3260) and **Fibre Channel**. This kind of network is called a **SAN**. A **NAS** is a box with SMB and NFS.

### Directory: LDAP

Where does the printer know the mail address of Anna from? From the **directory**: a central list of all people, groups and computers. **LDAP** (Lightweight Directory Access Protocol) is the language for asking it. Port **389**, with TLS **636** (LDAPS). The best-known directory is **Active Directory** from Microsoft. It also uses Kerberos (port 88) for login and DNS for finding everything.

```text
cn=Anna Berg,ou=Sales,dc=corp,dc=example
```

Read it like an address, from right to left: domain corp.example, department Sales, person Anna Berg.

### Remote control: SSH, Telnet, RDP, VNC

| | Port | |
| --- | --- | --- |
| **SSH** | TCP 22 | Command line, encrypted |
| **Telnet** | TCP 23 | Command line, **readable, with password**. Only for exams and museums |
| **RDP** | TCP and UDP 3389 | Windows desktop. Never directly on the internet, only over a VPN or gateway |
| **VNC** | TCP 5900 | Screen of any system, often badly protected |

### Phone: SIP and RTP

**VoIP** (voice over IP) has two parts:

- **SIP** (Session Initiation Protocol, 5060, with TLS 5061): rings, answers, hangs up. The **signalling**.
- **RTP**: the voice itself, over **UDP**, on changing high ports. A small packet every 20 ms.

"It rings, but nobody hears anything", or only one hears: SIP works, RTP is blocked, often because of [NAT](/networking/23-nat/#what-nat-breaks). Other words: a **PBX** is the phone system of the company, H.323 (1720) is an older standard.

What makes calls bad? Latency above 150 ms, jitter above 30 ms, loss above 1 %. The remedy comes in [QoS](/networking/39-qos-and-multicast/).

### Other servers that exams ask about

| Name | Does |
| --- | --- |
| **Print server** | Takes print jobs: IPP (TCP 631), RAW (TCP 9100), LPD (515) |
| **Database** | Microsoft SQL 1433, MySQL 3306, PostgreSQL 5432, Oracle 1521 |
| **Proxy** | Fetches web pages for others. Page [HTTP](/networking/26-http/) |
| **Load balancer** | Divides the work. Page [Load balancing](/networking/29-load-balancing/) |
| **AAA server** | Checks logins: RADIUS, TACACS+. Page [Defend the network](/networking/32-network-defence/) |
| **UTM** | A box with firewall, virus check, web filter, VPN in one |
| **SCADA, ICS** | Control of factories, water, power. Old, sensitive, must be separated. Modbus: TCP 502 |
| **IoT device** | Lamp, camera, thermostat. Own VLAN! MQTT: TCP 1883, 8883 |

### The big port table

Learn it with cards, ten a day. **Bold** ones are in almost every exam.

| Port | Protocol | Service |
| --- | --- | --- |
| **20, 21** | TCP | FTP data, control |
| **22** | TCP | SSH, SFTP, SCP |
| **23** | TCP | Telnet |
| **25** | TCP | SMTP |
| 49 | TCP | TACACS+ |
| **53** | UDP, TCP | DNS |
| **67, 68** | UDP | DHCP server, client |
| **69** | UDP | TFTP |
| **80** | TCP | HTTP |
| 88 | TCP, UDP | Kerberos |
| **110**, 995 | TCP | POP3, with TLS |
| **123** | UDP | NTP |
| **137 to 139** | UDP, TCP | NetBIOS |
| **143**, 993 | TCP | IMAP, with TLS |
| **161, 162** | UDP | SNMP, traps |
| 179 | TCP | BGP |
| **389, 636** | TCP | LDAP, LDAPS |
| **443** | TCP, UDP | HTTPS, HTTP/3 |
| **445** | TCP | SMB |
| 465, **587** | TCP | SMTP submission |
| 500, 4500 | UDP | IPsec (IKE, NAT traversal) |
| **514** | UDP | Syslog |
| 853 | TCP | DNS over TLS |
| 1194 | UDP | OpenVPN |
| **1433** | TCP | Microsoft SQL Server |
| 1812, 1813 | UDP | RADIUS login, accounting |
| 2049 | TCP | NFS |
| 3260 | TCP | iSCSI |
| 3306, 5432 | TCP | MySQL, PostgreSQL |
| **3389** | TCP, UDP | RDP |
| **5060, 5061** | UDP, TCP | SIP |
| 51820 | UDP | WireGuard (usual) |

**Secure and insecure pairs:** Telnet 23 and SSH 22. HTTP 80 and HTTPS 443. FTP 21 and SFTP 22. LDAP 389 and LDAPS 636. IMAP 143 and 993. POP3 110 and 995. SIP 5060 and 5061. SNMP v2c and v3 (same port).

### On Cisco devices

Save a configuration, and load a new operating system:

```text
R1# copy running-config tftp:
Address or name of remote host []? 10.5.0.21
Destination filename [r1-confg]? r1.cfg

R1# copy scp: flash:
R1# verify /md5 flash:NEWIMAGE.bin
R1# show flash:
```

| Way | Advantage | Disadvantage |
| --- | --- | --- |
| TFTP | Simple, everywhere | No password, no encryption, slow over distance |
| FTP | Password, faster (`ip ftp username`, `ip ftp password`) | Readable |
| **SCP, SFTP** | Encrypted. To copy **to** the router: `ip scp server enable` | Needs SSH |

**Always check the hash** after copying. A damaged image means that the device does not start.

## Worked example

**Problem:** "Our bills do not reach the customers at Gmail any more. Since last week. Others get them."

1. **The error mail** of Gmail in the mailbox of the sender: `550-5.7.26 This mail has been blocked because the sender is unauthenticated ... SPF did not pass, DKIM did not pass`.
2. **From where were they sent?** The `Received` line: 198.51.100.77, a server of the new bill program in the cloud. Introduced last week.
3. `dig +short TXT corp.example`: `"v=spf1 ip4:203.0.113.25 -all"`. The new server is not in it. DKIM: the program does not sign.
4. **Why do others get them?** They do not check as strictly.
5. **Repair:** put `include:spf.billprogram.example` from the instructions of the maker into SPF, create the DKIM key in the program and its record in DNS. Send a test, look at the header: `spf=pass dkim=pass dmarc=pass`.
6. **Prevention:** the DMARC reports showed the problem since the first day. Nobody read them.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

```mermaid
flowchart LR
  client["client<br/>10.5.0.10"] --- sw1["sw1"]
  sw1 --- dns["dns<br/>10.5.0.53"]
  sw1 --- mail["mail<br/>10.5.0.25<br/>SMTP, POP3"]
  sw1 --- files["files<br/>10.5.0.21<br/>FTP, TFTP"]
```

1. `sudo ./25-mail-and-files/setup.sh`. It needs swaks: `sudo apt install swaks libnet-dns-perl python3-pyftpdlib`.
2. **DNS first:** `on client dig +short MX shop.example`, `on client dig +short TXT shop.example`, `on client dig +short TXT _dmarc.shop.example`.
3. **Send:** `on client swaks --to anna@shop.example --from me@elsewhere.example`. Read every line.
4. **By hand:** `on client nc 10.5.0.25 25`, and type: `EHLO me`, `MAIL FROM:<x@y.example>`, `RCPT TO:<ben@shop.example>`, `DATA`, `Subject: hello`, an empty line, some text, `.`, `QUIT`.
5. **Rejections:** `--to nobody@shop.example`, and `--to x@other.example --server 10.5.0.25`.
6. **Read:** `on client curl -s pop3://anna:secret@10.5.0.25/` shows the list (number and size), `.../1` the first mail.
7. **Lie:** send as `boss@shop.example`. Which two lines in the header betray it?
8. **FTP:** second terminal `on client tcpdump -n -i eth0 host 10.5.0.21`. Then `on client curl -v ftp://10.5.0.21/sw7.cfg` (passive) and `on client curl -v -P - ftp://10.5.0.21/sw7.cfg` (active; `-P -` means "use my own address"). Who sends the second SYN?
9. **Read the password:** the same with `on client tcpdump -n -A -i eth0 port 21`. Find `PASS`.
10. **TFTP:** `on client curl -s tftp://10.5.0.21/sw7.cfg`
11. `sudo ./25-mail-and-files/teardown.sh`

## Exercises

**Recall**

1. Which ports: SMTP between servers, IMAP with TLS, SMB, RDP, LDAPS, SIP?
2. What do SPF, DKIM and DMARC do, in one sentence each?
3. What is the difference between SFTP and FTPS?

**Apply**

4. Write an SPF record: the servers 203.0.113.25 and 203.0.113.26 may send, and those of `_spf.news.example`. Nobody else.
5. A firewall in front of an FTP server (passive, ports 40000 to 40010). Which rules does it need?
6. In the lab, send a mail to both anna and ben with one command (`--to` accepts a list with commas). How many `RCPT TO` lines are there?

**Troubleshoot**

7. A user says "I get no mails from outside, but internal ones". Name three checks.
8. FTP: the login works, `ls` hangs. Which connection is blocked, and in which direction, for active and for passive?
9. A phone rings, but the caller hears nothing. What is your idea?

**Design**

10. A partner wants to send you files every night. He suggests FTP. What do you offer?
11. Your cloud server shall send mails to customers. Port 25 is blocked. What do you do?
12. Which of the ports in the table would you open to the whole internet, and which never?

<details>
<summary>Solutions</summary>

1. 25, 993, 445, 3389, 636, 5060 (5061 with TLS).
2. SPF: list of servers that may send. DKIM: signature of the domain on the mail. DMARC: rule for the case that both do not fit the visible sender, with reports.
3. SFTP is a part of SSH, one connection on port 22. FTPS is FTP with TLS, with control and data connections.
4. `v=spf1 ip4:203.0.113.25 ip4:203.0.113.26 include:_spf.news.example -all`.
5. TCP 21 and TCP 40000 to 40010 in the direction to the server, and answers.
6. Two `RCPT TO` lines in one conversation, and the mail is transferred only once.
7. MX record (`dig MX` from outside), port 25 reachable from outside, quarantine of the spam gateway, mailbox full (4xx answers), domain expired.
8. The data connection. Active: from the server to the client. Passive: from the client to a high port of the server.
9. SIP works, RTP (UDP, high ports) is blocked or goes to a private address because of NAT.
10. SFTP with a key, an own user who sees only his folder, limited to his address. Or a storage in the cloud with HTTPS.
11. Use a mail service of the provider or another one over 587 with login. Put it into SPF and DKIM.
12. Open: 443, 80 (only to redirect), 25 on the mail server, 53 on the authoritative name server, the VPN port. Never: 23, 445, 3389, 1433, 161, 389, 3306.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./25-mail-and-files/break.sh`.

**What the users report:** (1) A customer: "My mails to anna@shop.example do not arrive. After some days, I got an error." (2) A colleague: "FTP is broken. I can log in, but the download hangs."

<details>
<summary>Solution</summary>

1. Play the customer: `on client swaks --timeout 5 --to anna@shop.example --from me@elsewhere.example`:

   ```console
   === Trying files.shop.example:25...
   *** Error connecting to files.shop.example:25:
   *** 	Connection timed out
   ```

   It tries **files**.shop.example. `on client dig +short MX shop.example`: `10 files.shop.example.` The MX points to the wrong computer. Repair it in `/run/netlab/dns.conf` (`mail.shop.example`), and start the DNS server again:

   ```text
   sudo systemctl stop netlab-dns
   sudo systemd-run --quiet --collect --unit=netlab-dns ip netns exec dns dnsmasq --keep-in-foreground --conf-file=/run/netlab/dns.conf
   ```

   Now `250 2.0.0 Queued`. Because it was a timeout and not a 5xx, real servers try again for days. So the waiting mails still arrive.
2. `on client curl -v -m 10 ftp://10.5.0.21/sw7.cfg` stops after `229 Entering extended passive mode (|||40005|)` and `Trying 10.5.0.21:40005...`. The data connection does not come through. `on files nft list ruleset`: only 21 and 69 are allowed. Repair: `on files nft add rule inet filter input tcp dport 40000-40010 accept`.

A proof on the way: active mode (`curl -P -`) worked the whole time, because there the server opens the connection.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which DNS record tells where mails for a domain go?
~ mx
! The smallest number wins.

? A mail server answers with 451. What does the sender do?
- Gives up at once
+ Keeps the mail and tries again later
- Sends it to the postmaster
! 4xx = not now. 5xx = never.

? Which one checks a signature on the mail?
- SPF
+ DKIM
- MX
! The public key is in DNS.

? Which port does SFTP use?
= 22
! It is a part of SSH.

? FTP login works, but the file list hangs. What is blocked?
- The control connection
+ The data connection
- DNS
! FTP uses two connections.

? Which protocol loads configurations with UDP port 69?
~ tftp
! No login, no encryption.

? Which protocol shares Windows folders on TCP 445?
~ smb
! Never open it to the internet.

? What does `p=reject` in DMARC mean?
- Reject all mails
+ Refuse mails that pass neither SPF nor DKIM for this domain
- Reject only big mails
! Start with p=none and read the reports.

? A phone rings, but there is no voice. Which protocol does not come through?
- SIP
+ RTP
- LDAP
! SIP signals, RTP carries the voice.

? What is an open relay?
- A switch without a password
+ A mail server that passes on mail from anybody to anybody
- A DHCP relay
! Spammers find it within hours.
```

## Common mistakes

- **Mixing up envelope and header.** The user sees the header, the server uses the envelope.
- **DMARC with `reject` on the first day.**
- **A second SPF record.** There may be only one per name. Extend the existing one.
- **Opening only port 21 for FTP.**
- **RDP or SMB on the internet.**
- **Copying an IOS image without checking the hash.**

## In production

- **Hardly anybody runs an own mail server** today: Microsoft 365, Google Workspace. But the DNS records are still your job.
- **Clouds:** port 25 out is blocked or limited. Services such as Amazon SES send for you.
- **File services:** object storage (S3) over HTTPS replaces FTP. EFS and Azure Files are NFS and SMB as a service.
- **Backups of device configurations** run automatically every night, with Git behind them. See [Automation](/networking/40-automation/).

## Oral questions

1. *Follow a mail from Anna to Ben in another company.* Strong answer: 587 with login, MX, 25, checks, mailbox, IMAP. ([Mental model](#mental-model))
2. *Why can somebody write as your boss, and what do you do?* Strong answer: envelope and header, SPF, DKIM, DMARC, order of introduction. ([False senders](#false-senders-spf-dkim-dmarc))
3. *Explain active and passive FTP with a firewall.* Strong answer: who opens the data connection, which ports. ([Files: FTP](#files-ftp-and-its-two-connections))
4. *A customer says: my mail did not arrive. How do you proceed?* Strong answer: error mail, code, MX, log, quarantine, header. ([SMTP](#smtp-a-conversation-in-clear-text))
5. *Name insecure protocols and their successors.* Strong answer: Telnet, FTP, HTTP, LDAP, POP3, SNMP v2c, with ports. ([The big port table](#the-big-port-table))

## Cheat sheet

| Task | Command |
| --- | --- |
| Where does mail go? | `dig +short MX DOMAIN` |
| Rules of the sender | `dig +short TXT DOMAIN`, `dig +short TXT _dmarc.DOMAIN` |
| Test mail | `swaks --to A --from B --server HOST` |
| Test with TLS | `openssl s_client -starttls smtp -connect HOST:587` |
| FTP passive, active | `curl ftp://HOST/`, `curl -P - ftp://HOST/` |
| Cisco: save | `copy running-config tftp:` |
| Cisco: check | `verify /md5 flash:FILE` |

SMTP answers: 2xx good, 3xx go on, 4xx later, 5xx never.

## Primary sources

- [RFC 5321: SMTP](https://www.rfc-editor.org/rfc/rfc5321), [RFC 9051: IMAP](https://www.rfc-editor.org/rfc/rfc9051), [RFC 7208: SPF](https://www.rfc-editor.org/rfc/rfc7208), [RFC 6376: DKIM](https://www.rfc-editor.org/rfc/rfc6376), [RFC 7489: DMARC](https://www.rfc-editor.org/rfc/rfc7489)
- [RFC 959: FTP](https://www.rfc-editor.org/rfc/rfc959), [RFC 1350: TFTP](https://www.rfc-editor.org/rfc/rfc1350), [RFC 3261: SIP](https://www.rfc-editor.org/rfc/rfc3261)
- [swaks](https://jetmore.org/john/code/swaks/), [Microsoft: SMB overview](https://learn.microsoft.com/en-us/windows-server/storage/file-server/file-server-smb-overview)
