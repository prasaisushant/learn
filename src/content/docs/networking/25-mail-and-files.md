---
title: Mail, files and other services
description: The way of a mail with SMTP, IMAP, SPF, DKIM and DMARC, then FTP, SFTP, TFTP, SMB, NFS, LDAP, RDP and SIP, and the big port table.
sidebar:
  label: Mail, files and other services
  order: 25
---

*Tested on Ubuntu 26.04.1 LTS with swaks 20240103, curl 8.18, dnsmasq 2.92 and pyftpdlib 2.1.0. The mail server of the lab is a small program of our own, only for learning. The parts "On Cisco devices" come from the documentation of Cisco. We did not run them.*

```story
"Please transfer 9000 euros today. I am in a meeting, do not call. Mira."
The sender is mira@bluecup.example. The bookkeeper has the money ready. By chance, Mira walks in. "Which transfer?"
Nobody hacked anything. The stranger simply **wrote her name** on the envelope.
```

```guess
? On a paper letter, you can write any sender you want. Who checks it?
- The post office
+ Nobody. And with e-mail it was the same for decades
! Mail was invented in a time when all users knew each other. The protection came later, in three pieces. You will put them together on this page.
```

## The basics first

### The journey of a mail

A mail does not go directly from you to your friend. It goes from **post office to post office**:

```scene
title Four stations
a laptop 0,0.5 "You"
b letter 33,0.5 "Your mail server" "post office 1"
c letter 67,0.5 "Mail server" "post office 2"
d phone 100,0.5 "Your friend"
a -- b
b -- c
c -- d
step You press "Send". The mail goes to **your** server. You must log in, so that not everybody can post there. | a>b "submit" | hi b
step Your server asks DNS: "Who takes the mail for this name?" (Do you remember the entry **MX**?) Then it brings the mail there. | b>c "SMTP" orange | hi c
step The mail lies in the mailbox. Your friend may be asleep. | | hi c
step Later, the phone of your friend fetches it. | c>d "IMAP" green | hi d
```

There are three words for this:

| Word | Job |
| --- | --- |
| **SMTP** | **Bringing** mail: from you to the server, and from server to server |
| **IMAP** | **Reading** mail. It stays on the server, so all your devices see the same |
| **POP3** | An old way of reading: fetch it and delete it on the server |

### Three seals against false senders

```cards
list | SPF | A public list in DNS: "Only **these servers** may send mail for bluecup.example."
passport | DKIM | A **signature** in each mail. It proves: from us, and not changed on the way.
person | DMARC | The instruction: "If a mail fails the check, throw it away. And tell me about it."
```

With all three, the letter to the bookkeeper would never have arrived.

### Other services in every company

You will meet these names again and again. One sentence for each is enough now:

```cards
box | File share (SMB) | A directory on a server that looks like a drive on your own computer
parcel | File transfer (FTP, SFTP) | Bring a file from A to B. Only SFTP and FTPS are encrypted
person | Directory (LDAP) | The list of all employees and their groups. Many programs ask here: "Is the password right?"
voip | Phone (SIP and RTP) | SIP lets it ring. RTP carries the voices
laptop | Remote screen (RDP) | See and use the desktop of a computer that stands somewhere else
key | Remote terminal (SSH) | The same with text only, always encrypted
```

```guess
? On a phone call over the network, it rings on both sides. You pick up, and you hear nothing. What works, and what does not?
+ SIP works, the ringing. RTP does not, the voices
- The phone is broken
! Two different ways for one call. The firewall lets the ringing through and blocks the voices. Now you know what to say to the firewall team.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [HTTP](/networking/26-http/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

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

ESMTP = SMTP with extensions. `EHLO` is its greeting, and the answer lists what this server can do.

`->` we send, `<-` the server answers, `===` remarks of the tool, `<**` an error answer.

- **220**: the server greets.
- **EHLO**: "Hello, I am lab." The server may list here what it can do, for example `STARTTLS`.
- **MAIL FROM, RCPT TO**: the **envelope**: from whom, to whom. Only this counts for the delivery.
- **DATA**: now comes the **letter** with its header lines (Date, To, **From**, Subject), an empty line, and the text. The user sees only this part.
- A line with only a dot: end.
- **250 Queued**: "I have it. Now I am responsible."

**Why is a file of 20 MB too large, although 25 are allowed?** Mail can carry only text. So an attachment is rewritten as text (**Base64**), and grows by about a third: 20 MB become about 27. The limit counts the rewritten mail. The server of the receiver can have an even smaller limit.

**What do you do with a file that is too large?** Do not send it by mail. Put it into a cloud storage (OneDrive, Google Drive) or on a file share, and send only the **link**.

The first digit of the answer:

| Code | Meaning | What the sending server does |
| --- | --- | --- |
| 2xx | OK | Goes on |
| 3xx | Go on, I am waiting for data | |
| **4xx** | **Not now** (full, overloaded, greylisting) | Keeps the mail and tries again, for up to five days |
| **5xx** | **Never** | Gives up, the sender gets an error mail (**bounce**, NDR, non-delivery report) |

**The second number** says exactly why: `550 5.1.1`. The first digit is again 2, 4 or 5. Then the subject: **x.1** = the address (`5.1.1` = this user does not exist), **x.2** = the mailbox (`4.2.2` = full), **x.7** = security or a rule (`5.7.1` = forbidden, `5.7.26` = sender not proven). `2.0.0` and `2.1.0` simply mean: fine. So with a returned mail, look for this number first.

**Nothing goes out, but web pages work?** Look at the mail program first. "Working offline" at the bottom, or a full *Outbox*, means that somebody switched the program to offline. In Outlook: *Send/Receive*, *Work Offline*, once more.

**Greylisting:** the server refuses an unknown sender the first time with 4xx, on purpose. A real mail server comes back after some minutes, and then it is accepted. Many spam programs never come back. The disadvantage: the first mail from a new partner is late.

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

**The weak point of STARTTLS:** it starts readable. An attacker on the way can delete the server's offer "I can encrypt". A program with the setting "encrypt **if possible**" then sends everything readable, password included. So set "encryption **required**", or use the ports that are encrypted from the start (465, 993). Between mail servers, **MTA-STS** and **DANE** say: "to me only with TLS".

**How does MTA-STS work?** A TXT record at `_mta-sts.shop.example` says "I have a rule". The rule itself lies on a web page: `https://mta-sts.shop.example/.well-known/mta-sts.txt`. With `mode: enforce`, the sender delivers only over TLS with a valid certificate, otherwise not at all.

**TLS protects only each part of the way.** On every mail server in between, the mail lies readable. If **only the receiver** may read it, the mail itself must be encrypted, from end to end:

| | How do you get the key of the other person? | Used in |
| --- | --- | --- |
| **S/MIME** | A certificate from a CA | Companies, Outlook |
| **PGP** (OpenPGP) | You exchange public keys directly | Private persons, open source |

In both, you encrypt with the **public** key of the receiver, and only their **private** key opens the mail. So you need their key before the first mail. The subject and the addresses stay readable. Both can also **sign**: then the receiver sees that the mail is really from you.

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

```scene
title What the other post office checks
x bad 0,0.6 "Liar" "from: Mira"
s letter 50,0.6 "Mail server" "of the receiver"
d book 50,1.8 "DNS" "of bluecup.example"
p person 100,0.6 "Bookkeeper"
x -- s
s -- d
s -- p
step A mail arrives. It says: "from mira@bluecup.example". | x>s "from: Mira" red | hi s
step The server asks DNS: "Who may send for bluecup.example? Which signature do they use?" | s>d orange ; d>s green | hi d
step The liar's server is **not on the list**, and the signature is missing. | | hi s
step DMARC says: "reject". The bookkeeper never sees it. | s>x "rejected" red | hi x
```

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

**The limit of ten.** For one check, the receiver asks DNS at most **10** times (`include`, `a`, `mx` and `redirect` count, `ip4` does not). A company with many cloud tools and an `include` for each soon reaches this. Then the result is `permerror`, and the check fails for everybody. So remove tools that you no longer use.

**DKIM:** the sending server signs text and header lines with a private key, and writes the signature into the header. The public key is in DNS under a name like `selector1._domainkey.shop.example`. It survives forwarding. But the signature may be from **another** domain than the one the user sees.

**The record itself:** `selector1._domainkey.shop.example` has the text `v=DKIM1; k=rsa; p=...`, and behind `p=` stands the public key. The receiver finds the name in the header of the mail: `s=selector1; d=shop.example`. If the check says `no key for signature`, this record is missing.

**DMARC** connects both with the visible sender (**alignment**):

```console
$ dig +short TXT _dmarc.shop.example
"v=DMARC1; p=reject; rua=mailto:dmarc@shop.example"
```

`p=` is the rule: `none` only watch, `quarantine` into the spam folder, `reject` refuse. `rua=` where to send the daily reports. A mail passes if SPF **or** DKIM is good **and** the domain fits the one in the visible `From`. What does "fits" mean? Normally, the same main domain is enough: `mail.shop.example` fits `shop.example` (**relaxed**). With `aspf=s` (for SPF) and `adkim=s` (for DKIM), it must be exactly the same name (**strict**).

`t=y` means **test mode**: the receiver should apply one step less than the rule says (`reject` becomes `quarantine`, `quarantine` becomes `none`). Good for a careful start. Without it, or with `t=n`, the rule counts fully. Older records have `pct=20` instead ("only for 20 % of the bad mails"). The new DMARC standard, RFC 9989, has removed it.

**What they do not protect against:** a mail from `anna@sh0p.example` (with a zero) passes all three, because the attacker really owns this domain. So does a mail from a **hacked real mailbox**. The typical fraud: "I am the boss, please pay this today", or "our bank account has changed" (**business email compromise**, BEC). The protection is a rule for people: check new bank accounts by telephone, with the number that you already know.

**After a break-in into a mailbox, a new password is not enough.** Attackers leave something behind: a **rule** that hides or deletes answers, or that **forwards** every mail to them. An own second factor. Another person with access to the mailbox. Look for all of these, delete them, and end all open sessions ([Attacks on the local network](/networking/31-local-attacks/)).

Such look-alike names have an own word: **typosquatting** (`sh0p`, `shopp`, `shop-support`). What helps: buy the nearest variants yourself, watch new names and new certificates that look like yours, and mark mail from outside with a clear line at the top.

**The safe order for a company:** make a list of all systems that send mail (shop, newsletter, printer, monitoring). SPF and DKIM for all of them. DMARC with `p=none`, read the reports for some weeks. Then `quarantine`, then `reject`. If you start with `reject`, your own bills land in the bin. Google, Yahoo and Microsoft demand all three from big senders.

And also needed: a **PTR record** for the address of the mail server, and a name in EHLO that fits it.

**A spam gateway** is a server before the real one. It checks these three, looks into lists of bad addresses (**DNSBL**), searches for malware, and puts suspicious mails into quarantine.

**The back door past the gateway.** The MX record names the gateway. But a sender can ignore it and go directly to port 25 of the real mail server. Attackers find it by port scans, old DNS records and the headers of your mails. So the firewall lets port 25 in **only from the addresses of the gateway**.

**Suddenly nobody accepts your mails: your address is on a blocklist.** Often, one infected PC sends spam directly to port 25 of the world, with the same public address as your mail server. Look in the firewall log or in the flows: which PC uses port 25? The rule for the future: only the mail server may go out to TCP port 25. For all others: deny and log.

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

- **Message-Id**: a number that the sender's program or server gives, `<...@lab>`. Behind the `@` is normally the name of the sending system. For a mail from your boss, `@lab` is strange.
- **X-Mailer**: with which program it was written. `swaks` is a test tool, not Outlook.

### Files: FTP and its two connections

```scene
title FTP is strange: one connection for talking, another one for the file
c laptop 5,0.5 "Client"
s server 95,0.5 "FTP server"
c -- s
c>s "port 21: please send menu.pdf" blue
s>c "second connection: the file" orange
```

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

**Read the answer of passive FTP:** `227 Entering Passive Mode (203,0,113,10,195,80)`. The first four numbers are the address, the last two the port: 195 × 256 + 80 = **50000**.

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

**Copy with SSH, in practice:** `scp report.pdf anna@srv1:/home/anna/` copies one file. If the server uses another port, scp wants a **capital** `-P 2222`, but ssh a small `-p 2222`.

**Only what has changed:** `rsync -avz --delete /data/ anna@srv2:/data/`. `-a` keeps rights and times, `-v` shows the names, `-z` compresses on the way. **`--delete` removes** files at the target that no longer exist at the source. So try it with `--dry-run` first: it only shows what would happen.

SFTP and FTPS are easily mixed up. **S in front: SSH. S at the end: SSL/TLS.**

**TFTP** (Trivial FTP) is so small that it fits into the start program of a switch, a phone or a network card. It is used to load operating systems and configurations:

```console
IP 10.5.0.10.57505 > 10.5.0.21.69: TFTP, length 46, RRQ "sw7.cfg" octet tsize 0 blksize 512 timeout 6
IP 10.5.0.21.34150 > 10.5.0.10.57505: UDP, length 33
IP 10.5.0.10.57505 > 10.5.0.21.34150: UDP, length 4
IP 10.5.0.21.34150 > 10.5.0.10.57505: UDP, length 30
IP 10.5.0.10.57505 > 10.5.0.21.34150: UDP, length 4
```

RRQ is a read request: file, `octet` (as it is, byte by byte), and wishes: size of the file, 512 bytes per block, repeat after 6 seconds. **The answer comes from another port** (34150), not from 69. Then one block, one confirmation, one block... So it is slow over long ways: one block per round trip. The sizes: 33 bytes are not data, but the answer to the wishes (`tsize`, `blksize`, `timeout` accepted). `tsize 0` in the question means: tell me the size. 4 bytes are a confirmation. 30 bytes are the first and last block: 4 bytes head and our file with 26 bytes.

**And the firewall?** The answer comes from a **new** port, so it does not belong to the question on port 69. A normal stateful rule blocks it. The firewall needs a helper for TFTP that reads the request and opens the way for the answer.

**Why is TFTP so slow over a long line?** It sends one block and waits for the answer. With 512 bytes per round trip and 50 ms, that is only 10 KB per second. Larger blocks help. On a Cisco device: `ip tftp blocksize 1468`.

### Files in the office: SMB and NFS

With FTP you copy files. With these two, you work with them **as if they were on your own disk**.

| | **SMB** (also called CIFS) | **NFS** |
| --- | --- | --- |
| World | Windows, network drives, printers. On Linux: Samba | Linux, Unix, VMware |
| Port | **TCP 445**. Very old: 137 to 139 with NetBIOS | **TCP 2049** (version 4). Version 3 also needs 111 and others |
| Looks like | `\\server\share` | `server:/export/data` |
| Login | User with password or Kerberos | Often by the **address** of the computer; version 4 with Kerberos |

**Never open 445 to the internet.** The worm WannaCry spread this way in 2017. Many providers block it.

**Signed SMB:** with *SMB signing*, each message carries a proof. So nobody can change it on the way, or take your login and use it at another server (**NTLM relay**; NTLM is the older Windows login method, used where Kerberos does not work). Switch off the very old version **SMBv1**. It has holes through which a program from outside can take over the computer: the worm **WannaCry** spread around the world in this way, over port 445. And it cannot encrypt. But first look for old scanners, printers and disk boxes that know nothing newer.

**The old disk box answers ping, but Windows 11 does not open it?** There are three usual reasons. It knows only SMB 1, which today's Windows no longer has switched on. Or it cannot **sign** SMB messages. Or it lets people in as a **guest** without a password. Windows 11 since version 24H2 refuses the last two by default. So switch on SMB 2 or 3 and signing in the box, and use a real user with a password. If it cannot do this, update or replace it. Do not switch SMB 1 on again.

**Who is allowed, with NFS?** Version 3 believes the client. The client says "I am user number 1001", and the server checks only the address of the computer. So number 1001 on two computers is the same owner, even if they are different people. `root_squash` (the normal setting) turns the root user of the client into a user without rights. Real proof needs Kerberos (`sec=krb5`).

**The NFS server is away, and programs hang, for ever.** This is the normal setting (**hard** mount): the client repeats until the server is back. So nothing is lost, but Ctrl+C does not stop the program. Only `kill -9` does, and sometimes even that needs patience. With **soft**, there is an error after some time, but half written data may be damaged. Better: mount only when needed (automount), or a server with a replacement. `sudo umount -l` takes a dead mount away (`-l` = lazy: remove the name now, clean up later).

#### Windows: share a folder and use it

**Share it** (on the computer with the folder): right click on the folder, *Properties*, *Sharing*, *Advanced Sharing*, "Share this folder", give a name, then *Permissions*. Or in PowerShell as administrator:

```powershell
New-SmbShare -Name Sales -Path D:\Sales -ChangeAccess "Authenticated Users"
```

**Two locks, one after the other:** the **share permission** counts only over the network. The **NTFS permission** (tab *Security*) counts always, also at the computer itself. Over the network, both are checked, and **the stricter one wins**.

**How many may use it at the same time?** A normal Windows (Home or Pro) allows at most **20** connections to its shares. A bigger office needs a NAS, a Windows Server or storage in the cloud.

**And if a user is in several groups?** The rights of all groups are **added**. But a **Deny** wins over an Allow of the same level. (Only an Allow that is set directly on the file wins over a Deny that the file inherited from its folder.) Example: Anna is in *Sales* (Allow Modify) and in *Trainees* (Deny Write). She can read, but not write. And a surprise: she can still **delete**, because Delete belongs to Modify and not to Write. Because this is hard to foresee, use Deny almost never. Give Allow only to the right groups.

| Share says | NTFS says | Over the network | At the computer itself |
| --- | --- | --- | --- |
| Full | Read | **Read** | Read |
| Read | Change | **Read** | Change |
| Change | Change | Change | Change |

The usual way: make the share wide (*Change* for all who log in), and do the fine work with NTFS.

**Use it** (on the other computer): type `\\srv1\Sales` into the address line of the Explorer. This is the **network path** (UNC). Or give it a letter, a **mapped drive**: Explorer, *This PC*, *Map network drive*. On the command line:

```text
net use Z: \\srv1\Sales /persistent:yes
net use
net use Z: /delete
```

`/persistent:yes`: also after the next login. `net use` alone lists all. `/delete` takes it away.

**Two commands that look alike:** `net use` shows the folders of **others** that you use. `net share` shows the folders that **this PC** gives to others.

**Share a printer:** *Settings*, *Printers*, choose it, *Printer properties*, *Sharing*, "Share this printer". Others open `\\pc5` and double click on it. The computer with the printer must be on.

**"The printer is offline", but it prints.** Windows asks network printers by SNMP how they feel, with the community `public`. If the printer no longer answers that, Windows shows it as offline. *Printer properties*, *Ports*, *Configure Port*: clear **SNMP Status Enabled**, or enter the right community.

| Error | Meaning |
| --- | --- |
| "Network path not found" (53) | Name, network or TCP 445. Try `\\` with the address |
| "Access is denied" (5) | Path is right, one of the two permissions is missing |
| Error 1326 | Wrong user name or password. Often an old one is stored: look in the Credential Manager |
| "Locked for editing by Dana" | Dana has the file open. Open it read-only, or ask Dana. If Dana's PC has crashed, the administrator closes the file on the server (*Computer Management*, *Shared Folders*, *Open Files*) |
| Many small files are very slow over a far line | Each file needs several questions and answers, so the latency counts. Pack them into one zip file, or work with remote desktop near the data |
| "Multiple connections ... with different user names" (1219) | You are already connected to this server as somebody else: `net use * /delete` |
| Drive has a red cross in the morning | The network was not ready at login, for example Wi-Fi or VPN. Click on it |

**The red cross every morning, for good:** the group policy *Always wait for the network at computer startup and logon* makes Windows wait. Or a small script connects the drive after the network is there.

#### Workgroup or domain?

| | **Workgroup** | **Domain** |
| --- | --- | --- |
| Accounts | Each computer has its **own**. Anna on five computers = five accounts, five passwords | One account in the center, on the **domain controller** |
| Who checks the login? | The computer itself | The domain controller (Active Directory) |
| Rules for all | By hand on each one | Central, with **group policies**: settings that the domain controller gives to all computers and users, for example the password length or a drive letter |
| Size | At home, small offices, up to about 10 to 20 computers | Companies |
| Needs | Nothing | A server, DNS that points to the domain controller, right time |

**No domain controller, but the login works?** Windows remembers the last logins (**cached credentials**). So a laptop works in a hotel. But a user who has **never** logged in at this laptop cannot do it there. The first time, it needs the office, or a VPN that starts before the login. And if you changed the password somewhere else, this laptop knows only the **old** one until it reaches a domain controller.

**The account is locked again and again after a new password?** Some place still tries the old one: the Credential Manager, a network drive, a scheduled task or service, a forgotten RDP session, or the mail and Wi-Fi of the phone.

**Which ports must be open between a PC and the domain controller?** If a firewall stands between them, a missing one gives strange half faults ("login works, but no drive letters"):

| Port | For |
| --- | --- |
| 53 TCP, UDP | DNS: find the domain controller |
| 88 | Kerberos: log in. **464**: change the password |
| 123 UDP | Time |
| 135 TCP, then a high port (49152 to 65535) | RPC, calls between Windows programs. 135 is the reception, which tells the high port |
| 389 TCP, UDP; **636** encrypted | LDAP, the directory |
| 445 TCP | SMB: group policies, drives |
| 3268, 3269 (encrypted) | Global catalog: search in all domains of the company |

**RPC through a firewall, without opening 16,000 ports to everybody.** Three ways:

1. Tell the service to use **one fixed port** (a value in the registry, for example for the copying of the directory). Then allow only 135 and this port.
2. Open the big range, but only **between the two servers**.
3. Take a firewall that understands RPC. It reads the answer of 135 and opens only the port that is named there.

**How does the PC find a domain controller?** It asks the DNS for a special record. You can ask the same: `nslookup -type=srv _ldap._tcp.dc._msdcs.example.com` (with the name of your domain). No answer means: the PC uses the wrong DNS server, for example the home router or a public one. Only the DNS of the company knows this name.

Look: *Settings*, *System*, *About*, or `systeminfo` (line "Domain"; `WORKGROUP` is the normal name of a workgroup). Change: *Settings*, *Accounts*, *Access work or school*, or `sysdm.cpl`, button *Change*. Joining a domain needs an account with this right, and a restart. Windows **Home** cannot join.

**Why does a PC in Oslo use a server in Sydney?** The Active Directory knows **sites**, and each subnet belongs to one. The PC takes the nearest server by its subnet. If you make a new subnet, enter it in *Active Directory Sites and Services*, too. Otherwise the PC does not know where it is. **DFS** uses the same knowledge: one path such as `\\corp.example\data` stands for copies on several servers, and each PC gets the copy in its own site.

**A new file server with the old name.** An alias in the DNS is not enough, because the new server refuses a name that it does not know. Tell it: `netdom computername FS2 /add:FS1.corp.example`. This also registers the name for Kerberos.

For whole disks over the network (block storage), there are **iSCSI** (TCP 3260) and **Fibre Channel**. This kind of network is called a **SAN**. A **NAS** is a box with SMB and NFS.

**Who may see which disk?** In a SAN, a disk for a server is called a **LUN**. Two locks belong to it. **Zoning**, in the Fibre Channel switch, says which **devices** see each other. **LUN masking**, in the storage box, says which **server** sees which disk. Both matter, because two servers that write to the same LUN without a cluster file system **destroy the data**.

**Rules for iSCSI.** Your server believes that this is its own disk. If a disk does not answer for some seconds, programs freeze, virtual machines stand still, and disks switch to "read only". So:

- An own VLAN, better own switches. At least 10 Gbit/s. Never over the internet.
- **Two separate ways:** two cards, two switches, two subnets. The driver of the server uses both at the same time (**multipath**, MPIO). A bundle of cables (LACP) does not do this job: one session stays on one cable.
- Jumbo frames only if **every** device on the way has them.

### Directory: LDAP

Where does the printer know the mail address of Anna from? From the **directory**: a central list of all people, groups and computers. **LDAP** (Lightweight Directory Access Protocol) is the language for asking it. Port **389**, with TLS **636** (LDAPS). The best-known directory is **Active Directory** from Microsoft. It also uses Kerberos (port 88) for login and DNS for finding everything.

**"Nobody can log in at the VPN", but all accounts are fine.** The VPN gateway itself needs an account to ask the directory: the **bind account** (a service account). If its password has run out or it is locked, all logins fail at once. Test this account first, with `ldapsearch` or the test button of the gateway.

```text
cn=Anna Berg,ou=Sales,dc=corp,dc=example
```

Read it like an address, from right to left: domain corp.example, department Sales, person Anna Berg.

### Remote control: SSH, Telnet, RDP, VNC

| | Port | What | Danger and protection |
| --- | --- | --- | --- |
| **SSH** | TCP 22 | Command line, encrypted | People try passwords all day. Log in with **keys**, switch passwords off, no root |
| **Telnet** | TCP 23 | Command line | **All readable, with password**. Only for exams and museums |
| **RDP** | TCP and UDP 3389 | Windows desktop, encrypted | Favourite door of blackmailers. **Never directly on the internet**: VPN or RD gateway (a Windows server at the edge that checks the login and carries RDP inside HTTPS, 443), NLA (login **before** the desktop appears), second factor |
| **VNC** | TCP 5900 | Screen of any system | Often a short password and no encryption. Only through a VPN or an SSH tunnel |
| **WinRM** | TCP 5985 (HTTP), 5986 (HTTPS) | PowerShell on another Windows computer: `Enter-PSSession srv1` | Whoever gets in is administrator. Only from the admin network, only 5986 between networks |
| **SPICE** | Often TCP 5900 and up | Screen of a **virtual machine**, given by the host, also before the system starts | The host decides. With TLS, only in the admin network |
| **VPN** | See [VPN](/networking/34-ipsec-and-openvpn/) | Not a remote control, but the safe way **to** one | A stolen laptop is inside. Second factor, only the needed targets |

**Windows 10 and 11 have an SSH client built in.** Open PowerShell and type `ssh anna@srv1`. You do not need PuTTY for this.

**RDP on another port than 3389?** It hides you only from the simplest scans. It is no protection.

**The password has expired, and RDP does not let you in to change it.** With NLA, the login is checked **before** a window exists, so there is no place to type a new one. Ways out: a web page of the company for passwords, a VPN client that can change it, or the helpdesk, after it has checked who you are.

**On a very slow line,** take SSH. Text needs only a few bytes. RDP, VNC and web pages send pictures.

**How do keys work?** `ssh-keygen` makes a pair. The **public** key goes to the server, into the file `~/.ssh/authorized_keys` (`ssh-copy-id USER@SERVER` puts it there). The **private** key stays with you. The risk: a stolen private key opens the door and never runs out by itself. So protect it with a passphrase, and delete the keys of people who left. After a change in `/etc/ssh/sshd_config`, `sudo sshd -t` checks the file for typing errors **before** you reload.

**`Permission denied (publickey)`:** the server is there, but does not accept your key. Check in this order: the right user name? The right private key (`ssh -i FILE`)? Does the public key stand in `authorized_keys`? And its rights: the server ignores the file if others may write to it. So `chmod 700 ~/.ssh` (only the owner may enter) and `chmod 600 ~/.ssh/authorized_keys` (only the owner may read and write).

**The same for your private key.** If others on your computer may read the file, ssh ignores it: `Permissions 0644 for 'id_ed25519' are too open`. The cure: `chmod 600 ~/.ssh/id_ed25519`.

**SSH needs 20 seconds until the password, and then it is fast?** Often a DNS server does not answer. Repair the DNS setting of the server first. On old servers, or if `UseDNS yes` stands in `sshd_config`, the server looks up the name of your address: write `UseDNS no` (normal since OpenSSH 6.8). Also test with `ssh -o GSSAPIAuthentication=no USER@SERVER`: if it is fast then, the login by Kerberos was waiting.

**The line breaks, and your long job is dead?** When an SSH session ends, the programs in it are ended, too. So start long work inside **`tmux`** (or `screen`). After a new login, `tmux attach` brings you back into the running session.

**Only keys, no passwords: the safe order.** Many people have locked themselves out here. So:

1. Make a normal user who may use `sudo`, and put your key there.
2. **Test it** in a second window: login with the key, then `sudo`.
3. Only now write `PermitRootLogin no` and `PasswordAuthentication no` into the configuration.
4. `sudo sshd -t`, then `sudo systemctl reload ssh`.
5. Leave the old window open and test in a new one. If something is wrong, you are still inside.

**RDP or VNC?** VNC shows the **living screen**: the person in front of it sees everything and can move the mouse, too. With RDP you get a session, and on Windows 10 and 11 the screen there is **locked**. Only **Pro** and **Enterprise** can be reached by RDP, **Home** cannot. And on Pro you must switch it on (*Settings*, *System*, *Remote Desktop*) and the firewall must allow it. For helping somebody, or for Home, there is **Quick Assist**.

**"The connection was denied because the user account is not authorized for remote login":** only administrators and members of the local group **Remote Desktop Users** may come in. Add the user to this group.

**Start it by keyboard:** `Win`+`R`, then **`mstsc`** opens the Remote Desktop client of Windows. `mstsc /v:pc7` connects directly to pc7.

**RDP opens a door for files, too.** It can bring the drives, the clipboard and the printers of your PC into the session. That is comfortable. But data can leave the company this way, and malware can come in. So companies switch it off by a policy.

**"The identity of the remote computer cannot be verified":** Windows signs its own certificate for RDP, so nobody can check it. The warning is usual, but a man in the middle would cause **the same** one. Better: give the PCs certificates of the company CA, and connect with the **name**, not with the IP address.

**"Too many users are logged in":** a Windows server allows **two** RDP sessions for administrators. A session that you only closed with the X still counts. So sign out. For many users, the server needs the role *Remote Desktop Services*, with licences.

**Programs of other makers** work without an open port: both sides call a server on the internet, and it connects them.

| Kind | Example | Watch out |
| --- | --- | --- |
| **Screen sharing**, help | Quick Assist, TeamViewer, AnyDesk | The user reads a number to you and **agrees**. The most common fraud: "Here is Microsoft, please install this" |
| **Unattended access** | The same, installed for good | Works without anybody there. Needs a second factor and a list who may do it |
| **Meetings** | Teams, Zoom | Share **one window**, not the whole screen |
| **File transfer** | SFTP, a cloud folder, function of the tools above | Can also carry data out |
| **RMM** (remote monitoring and management) | A small program (**agent**) on **every** computer reports to one center | See below |

With **RMM**, a service company looks after thousands of computers of many customers: alarms, updates, scripts, remote control. That is also the danger: whoever takes over the center is administrator **everywhere at once**. So: second factor, few rights for each technician, updates at once, the console only by VPN, and alarms for unusual actions.

**One tool, not five.** Make a list of all remote control programs in the company. Choose **one**, remove and block the others. Give each helper an own account with a second factor, and keep a log of the sessions. Otherwise nobody notices the tool that the attacker brought along. (And an agent works only while the PC is switched on and has a network.)

**The first SSH connection** asks: "The authenticity of host ... can't be established. Fingerprint SHA256:...". Compare this **fingerprint** with the one that the administrator of the server gives you. Then it is saved. Later, one day: `REMOTE HOST IDENTIFICATION HAS CHANGED`. Either the server was installed new, **or somebody stands in the middle**. Ask first, in another way. Only then delete the old key with `ssh-keygen -R SERVER`.

**A tunnel with SSH** reaches a service that is not open to the network:

```bash
ssh -L 5432:10.0.5.20:5432 anna@jump.example.com
```

`-L` own port : target : port of the target. The target is seen **from the server** `jump`. Now your database program connects to `localhost:5432`, and it comes out at 10.0.5.20. For a service that listens only on the server itself, write `-L 3306:127.0.0.1:3306`.

**The other direction: `-R`, a tunnel backwards.** A small box stands behind NAT at a customer, and nobody can reach it. So the box itself opens the connection: `ssh -N -R 2222:localhost:22 user@server`. `-N` = only the tunnel, no command. Now port 2222 **on the server** leads back to port 22 of the box. You log in at the server and type `ssh -p 2222 boxuser@localhost`. NAT does not mind, because the connection started inside.

**Two more switches that you should know:**

- **`ssh -J admin@jump admin@router`**: over a **jump server** to the target, in one command. Your private key stays on your own computer. Never copy it to the jump server.
- **`ssh -D 1080 USER@HOST`**: a small proxy on your own computer (**SOCKS**, a proxy for any kind of connection). A browser that uses `localhost:1080` sends everything encrypted to HOST, and it goes out from there. Useful for tests in a foreign network. For a company also a risk: it goes around filters and logs.

### Phone: SIP and RTP

**VoIP** (voice over IP) has two parts:

- **SIP** (Session Initiation Protocol, 5060, with TLS 5061): rings, answers, hangs up. The **signalling**.
- **RTP**: the voice itself, over **UDP**, on changing high ports. A small packet every 20 ms.

**RTCP** is the small companion of RTP. Both ends regularly tell each other how many packets were lost, how much they jump (jitter), and how long the way takes. If a firewall blocks only RTCP, the call goes on, and only these numbers are missing.

**One call, step by step:**

```mermaid
sequenceDiagram
  participant A as Phone A
  participant B as Phone B
  A->>B: INVITE (my address and port for voice)
  B-->>A: 100 Trying (I have it)
  B-->>A: 180 Ringing
  B-->>A: 200 OK (picked up, my address and port)
  A->>B: ACK
  Note over A,B: RTP: voice in both directions
  A->>B: BYE
  B-->>A: 200 OK
```

The numbers are like those of HTTP. When a phone logs in (`REGISTER`), a first `401` is **normal**: "prove who you are". `403` means wrong or blocked account. And whenever such an answer comes, the network is fine.

The answers that you meet most often:

| Answer | In words |
| --- | --- |
| `404` | This number does not exist |
| `408` | No answer in time: network or firewall |
| `486` | Busy |
| `488` | No common codec |
| `503` | The server is overloaded or down |

**After a fault, all phones come at once.** 5000 phones want to register in the same second, the server answers 503, and all try again together (**registration storm**). For now, two things: let the sites back one after the other, and limit the number of REGISTER messages per second at the firewall or SBC. For later: phones that wait a random time, a server with reserve, and a small replacement in each branch.

**488 has two cures:** switch on a codec that both sides know, or let a gateway in the middle translate (**transcoding**).

Inside INVITE and 200 OK there is a small text (**SDP**): `c=IN IP4 10.1.20.5` is the address, `m=audio 16384 RTP/AVP 0 8 101` is the port and the possible codecs (0 = G.711 µ-law, 8 = G.711 A-law, 101 = keys pressed). Behind NAT there is the **private** address: then nobody hears you.

**An INVITE can be too big for one packet,** if it lists many codecs. Over UDP, it is cut into fragments, and NAT or a firewall often loses them. Then small messages work and calls do not start. Use SIP over TCP or TLS, or offer fewer codecs.

**"Press 1 for sales", and nothing happens.** The key tones (**DTMF**) were sent as normal sound, and a codec that compresses strongly, such as G.729, damaged them. Let the phone send them as separate events in the RTP stream (`telephone-event`, the `101` above), and set the same on both sides.

**How much does a call need?** The **codec** turns voice into bytes:

| Codec | Voice | Bytes in 20 ms | + head (IP 20, UDP 8, RTP 12) | Per direction |
| --- | --- | --- | --- | --- |
| **G.711** | 64 kbit/s | 160 | 200 | **80 kbit/s** |
| **G.729** | 8 kbit/s | 20 | 60 | **24 kbit/s** |

(50 packets per second: 200 × 8 × 50 = 80 000.) Ethernet comes on top.

**Encrypted:** **SRTP** encrypts the voice. But its key often stands in the SIP message. So SRTP without SIP over TLS is a lock with the key beside it. Use both.

Even with both, a recording still shows **who** talks with whom, when and how long. Only the content is hidden. And you can no longer read SIP on the wire: for faults, you need the logs of the phone system.

**And if the company must record calls?** At a mirror port, you get only encrypted voice. So record at a place that **takes part** in the call: the phone system or the SBC (the standard for this is **SIPREC**). And tell the people. In many countries, they must agree.

"It rings, but nobody hears anything", or only one hears: SIP works, RTP is blocked, often because of [NAT](/networking/23-nat/#what-nat-breaks). Other words: a **PBX** is the phone system of the company, H.323 (1720) is an older standard. An **SBC** (session border controller) stands at the edge, like a firewall for calls, and repairs such addresses.

**What must the firewall allow for voice?** Port 5060 alone is not enough: the phone rings, and there is silence. The voice itself (RTP) uses a range of UDP ports. The provider or the telephone system tells you which one, for example 10000 to 20000. Allow this range **only** between the addresses of the provider and your telephone system or SBC. Or use a firewall that reads SIP and opens the right ports by itself.

**Only one direction is silent?** This can also be plain **routing**: a route or gateway is missing on one side, so the voice arrives but nothing comes back. Ping in both directions, and capture RTP at both ends.

**How do old phones and the outside world get in?**

- **SIP trunk:** the line of the phone system to the public telephone network, over IP, from a provider. It replaces the old ISDN and analog lines.
- **ATA** (analog telephone adapter): a small box for old phones, fax machines and door phones. The phone goes into an **FXS** port, which gives tone and ringing current. An **FXO** port goes the other way, to the old line of the telephone company.

**How many lines does the trunk need?** First the average: calls per hour × length in hours. 300 calls of 3 minutes are 300 × 0.05 = **15** calls at the same time, "15 **Erlang**". But calls come at random, so there are peaks. If only about 1 of 100 calls may be refused, you need about **24** lines (from the table *Erlang B*).

**The line to headquarters is dead. Can the branch still call?** If the phone system stands only there: no, not even an emergency call. So prepare: a small replacement in the router of the branch (Cisco calls it **SRST**) with an own line, or a second line, or mobile phones. And for each phone, store the right building and floor, so that the ambulance finds the place.

**Toll fraud:** if a phone system is open to the internet, attackers try passwords all night. Then they call their own expensive numbers, for thousands on one weekend. Protection: SIP only from your provider or through an SBC, long passwords with a lock after some errors, forbid foreign and expensive numbers, a cost limit with an alarm.

What makes calls bad? Latency above 150 ms, jitter above 30 ms, loss above 1 %. The remedy comes in [QoS](/networking/39-qos-and-multicast/). Against jitter, the phone has a **jitter buffer**: it collects packets for a moment and plays them evenly. Too small: late packets are thrown away, the voice is choppy. Too large: the delay grows, and both speak at the same time.

**A number for the quality: MOS** (Mean Opinion Score), from 1 (bad) to 5 (excellent). From about 4 on, people are satisfied.

**You hear yourself?** An echo comes from the **other** end: from the loudspeaker into the microphone there, or from the place where the old analogue line begins. A long delay makes it noticeable. Check the headset of the other person, and the echo canceller in the gateway.

### Other servers that exams ask about

| Name | Does |
| --- | --- |
| **Print server** | Takes print jobs: IPP (TCP 631), RAW (TCP 9100), LPD (515) |
| **Database** | Microsoft SQL 1433, MySQL 3306, PostgreSQL 5432, Oracle 1521 |
| **Proxy** | Fetches web pages for others. Page [HTTP](/networking/26-http/) |
| **Load balancer** | Divides the work. Page [Load balancing](/networking/29-load-balancing/) |
| **AAA server** | Checks logins: RADIUS, TACACS+. Page [Local attacks and 802.1X](/networking/31-local-attacks/) |
| **UTM** | A box with firewall, virus check, web filter, VPN in one |
| **SCADA, ICS** | Control of factories, water, power. Old, sensitive, must be separated. Modbus: TCP 502 |
| **IoT device** | Lamp, camera, thermostat. Own VLAN! MQTT: TCP 1883, 8883 |

Port 631 can use TLS (**IPPS**). 9100 and 515 send the page **readable** through the network. And with Microsoft SQL, a second database on the same server (a *named instance*, `SRV1\SALES`) gets a **changing** port. The client asks for it on **UDP 1434**. For a firewall, give the instance a fixed port.

For the named instance, a fixed port is better: give it, for example, TCP 14330, open only this one, and connect with `SRV1,14330`. Then nobody needs UDP 1434.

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
| **SCP, SFTP** | Encrypted. The router can fetch files with both. To push a file **to** the router, only SCP works: `ip scp server enable` | Needs SSH |

**Always check the hash** after copying. A damaged image means that the device does not start.

Compare the result with the value on the download page of the maker. Prefer SHA-512, where the maker gives it: `verify /sha512 flash:NEWIMAGE.bin` (newer IOS XE). MD5 finds damage, but it does not protect against forgery.

**The router as a client** gets a file from a server:

```text
R1# copy scp: flash:
Address or name of remote host []? 10.5.0.21
Source username [R1]? anna
Source filename []? NEWIMAGE.bin
Destination filename [NEWIMAGE.bin]?
Password:
```

With `sftp:` in place of `scp:` it is the same. (Typical form, not run by us.)

**The router as a server:** you push the file from your computer. For this, SSH must already work, **and** the user must come in directly with level 15:

```text
R1(config)# username admin privilege 15 secret LONGPASSWORD
R1(config)# aaa new-model
R1(config)# aaa authentication login default local
R1(config)# aaa authorization exec default local
R1(config)# ip scp server enable
```

```text
scp -O NEWIMAGE.bin admin@10.1.99.1:flash:NEWIMAGE.bin
```

`-O` (a capital O): speak the old SCP. From version 9 on, the command `scp` of OpenSSH really speaks SFTP inside, and the router does not understand this. Without `-O`, the login works, and then you only see `scp: Connection closed`. (From the documentation of Cisco, not run by us.)

`aaa authorization exec default local` gives the level 15 of the user **already at login**. Without it: "Privilege denied" or similar. Another typical error: "Not enough space on device": look with `dir flash:` first.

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

   <details>
   <summary>Answer</summary>

   Return-Path and From both say `boss@shop.example`, so they do not help here. But `Received` shows 10.5.0.10, a client and not a mail server. And `X-Mailer: swaks` and the Message-Id with `@lab` do not fit a mail from the boss.

   </details>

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

- [RFC 5321: SMTP](https://www.rfc-editor.org/rfc/rfc5321), [RFC 9051: IMAP](https://www.rfc-editor.org/rfc/rfc9051), [RFC 7208: SPF](https://www.rfc-editor.org/rfc/rfc7208), [RFC 6376: DKIM](https://www.rfc-editor.org/rfc/rfc6376), [RFC 9989: DMARC](https://www.rfc-editor.org/rfc/rfc9989) (since May 2026, in place of RFC 7489)
- [RFC 959: FTP](https://www.rfc-editor.org/rfc/rfc959), [RFC 1350: TFTP](https://www.rfc-editor.org/rfc/rfc1350), [RFC 3261: SIP](https://www.rfc-editor.org/rfc/rfc3261)
- [swaks](https://jetmore.org/john/code/swaks/), [Microsoft: SMB overview](https://learn.microsoft.com/en-us/windows-server/storage/file-server/file-server-smb-overview)

```next
You know how mail travels, and which three seals would have stopped the false Mira.
The Blue Cup is famous now. People from other cities want to order the coffee. Mira needs a web shop. You click on "Buy", and in this one second, your browser says about a hundred sentences. You can read them. It is nearly normal English.
/networking/26-http/ | HTTP
```
