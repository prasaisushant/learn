---
title: Firewalls and access lists
description: Stateless and stateful filters, zones, the screened subnet, nftables on a router, Cisco access lists, wildcard masks, and finding the rule that blocks.
sidebar:
  label: Firewalls and ACLs
  order: 30
---

*Tested on Ubuntu 26.04.1 LTS with nftables. The Cisco parts come from the documentation of Cisco. We did not run them.*

```story
You write a rule on the firewall in the other city: "Block everything." Then you want to write the second rule: "...but let me in."
The terminal does not answer any more. You have just locked yourself out, 300 kilometres away. Every administrator in the world has done this. Once.
```

```guess
? A list has two lines. Line 1: "Everybody may come in." Line 2: "The thief may not come in." Does the thief come in?
+ Yes
- No
! The doorman reads from top to bottom, and stops at the **first** line that fits. The thief is somebody, so line 1 fits. The order is everything.
```

## The basics first

### A doorman with a list

A **firewall** stands between two networks and looks at each packet. Then it reads its list from top to bottom:

```scene
title The first line that fits decides
p letter 0,0.7 "Packet" "to port 443"
f firewall 45,0.7 "Firewall"
s server 100,0.7 "Web server"
p -- f
f -- s
step Line 1: "Port 22, only from the office: yes." Port 443 is not 22. It does not fit. Next line. | p>f "port 443" | hi f
step Line 2: "Port 443, from everybody: **yes**." It fits! He stops reading. | | hi f
step The packet may pass. | f>s "come in" green | hi s
step Now a packet to port 3306 comes, the database. No line fits. At the end of the list stands: "**Everybody else: no.**" | p>f "port 3306" red | hi f
```

This last line is the most important idea of the whole page. It has the name **default deny**:

> Do not write down what is **forbidden**. You will always forget something. Write down what is **allowed**, and forbid all the rest.

### What can stand in a line?

```boxes
title One rule is one sentence
row
seg allow | what to do | green
seg from the office | who | blue
seg to the server | to whom | blue
seg port 22 | which door | purple
```

### The doorman with a good memory

You go out to smoke. Do you need to be on the list to come in again? It depends on the doorman:

```cards
no | Without memory (stateless) | He knows nobody. For every packet, he reads the list again. So you must write a second line for the **answers**.
yes | With memory (stateful) | "He just went out, he may come in again." Answers to your own questions pass by themselves.
```

Nearly every modern firewall has a memory. Simple lists on routers (**ACL**, access control list) often have none. With them, the most frequent mistake is: "I allowed the question and forgot the answer."

```guess
? Your firewall has a memory. You allow your laptop to go to web servers on port 443. Do you need a second rule for the pages that come back?
- Yes, a rule for port 443 to my laptop
+ No, the firewall remembers the question
! And this is why your home network is safe and still useful: you can ask everybody, and nobody can begin with you.
```

### Three areas

Where do you put the web server? If you put it into the office network and it is hacked, the thief sits among your PCs. If you put it completely outside, it has no protection. So there is a third area in between:

```scene
title The web server gets its own small island
i internet 0,0.4 "Internet"
f firewall 45,0.4 "Firewall"
o laptop 100,0.4 "Office" "inside"
w server 45,1.7 "Web server" "the island (DMZ)"
i -- f
f -- o
f -- w
step Everybody may visit the web server, but only port 443. | i>f>w "443" green | hi w
step The office may go out. | o>f>i "out" | hi o
step Nobody comes from the internet into the office. | i>f "to the office" red | hi f
step And now the point: the web server may **not** go into the office either. If it is hacked, the thief sits on an island. | w>f "to the office" red | hi f
```

The old name of the island is **DMZ**, demilitarised zone. The new one is **screened subnet**.

### How not to lock yourself out

Before you change rules far away: make the device **undo it by itself** after some minutes. If you are still in, you stop the undo. If not, you wait and drink a coffee. You will see the commands below.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Local attacks and 802.1X](/networking/31-local-attacks/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

A database was open to the internet for eleven days. Nobody had wanted that: someone had set a rule "for a quick test" and placed it at the top. The opposite is even more frequent: a new service does not work, and three teams say "it is not the firewall". One of them is wrong.

Whoever can read rules, in the right order and in both directions, finishes both cases in minutes.

## Objectives

After this page you can:

- explain the difference between stateless and stateful
- plan zones and a screened subnet
- write a rule set for a router with nftables and read every line
- read and write Cisco access lists, with wildcard masks, and put them in the right place
- find the rule that blocks a packet

## Prerequisites

- [TCP and UDP](/networking/18-tcp-and-udp/)
- [Headers and packets](/networking/07-packet-capture/)
- [NAT](/networking/23-nat/)
- Useful: the firewall page of the Linux module, for one single computer

## Mental model

A **doorman with a list**. He reads it from top to bottom. The **first line that fits** counts, and he stops reading. If no line fits, there is a last sentence: "Everybody else stays outside."

- The **stateless** doorman forgets every person at once. If you go out to smoke, you need a second line in the list to come in again.
- The **stateful** doorman remembers: "This one went out a minute ago, he may come back."

```mermaid
flowchart LR
  internet["internet<br/>203.0.113.1"] ---|"outside"| fw["fw"]
  fw ---|"dmz"| web["web<br/>10.2.0.80"]
  fw ---|"inside"| sw1["sw1"]
  sw1 --- pc["pc<br/>10.1.0.10"]
  sw1 --- db["db<br/>10.1.0.20"]
```

## In depth

### Zones and the screened subnet

A **zone** is a group of networks with the same trust: inside, outside, guests, servers. Rules are written **between zones**, not between hundreds of single devices.

The web server is a problem: strangers must reach it. If it stands inside and is broken into, the thief is already in the living room. So it gets a room of its own, between two doors: the **screened subnet**, also called **DMZ** (demilitarized zone).

**One firewall or two?** With one firewall and three legs, it is cheap and simple. But one mistake or one hole in it opens **everything**. With two firewalls in a row, the DMZ lies between them, and a mistake in the outer one does not open the house. Some take two different makers, so that one hole does not hit both. The price: twice the cost and twice the rules.

| From, to | inside | dmz | outside |
| --- | --- | --- | --- |
| **inside** | | Web, SSH | Everything |
| **dmz** | **Only** web to db, port 5432 | | Nothing (or updates only) |
| **outside** | **Nothing** | Web, only port 80 | |

Always make this table first. The rules are then only a translation. The most important row is `dmz`: a hacked web server must not get further.

**Mail fits into this picture, too.** In the dmz stands a **mail relay** (mail gateway). It takes the mail from the internet and filters spam and viruses. Only this one machine may then open SMTP to the real mail server inside.

### Kinds of firewalls

| Kind | Looks at | Example |
| --- | --- | --- |
| **Packet filter, stateless** | Each packet alone: addresses, ports | Access list on a router or switch |
| **Stateful firewall** | Connections | nftables with `ct`, all usual firewalls |
| **Application firewall, NGFW** (next generation) | Also the program, the user, the content. An intrusion prevention system (IPS, [Network defence](/networking/32-network-defence/)) and a filter for web addresses are built in | Palo Alto, Fortinet, Cisco Secure Firewall |
| **WAF** (web application firewall) | HTTP requests: for example **SQL injection** (somebody types database commands into a form field) | ModSecurity, Cloudflare |
| **UTM** (unified threat management) | One box with everything for small companies: firewall, virus filter, spam filter, VPN | |
| **Host firewall** | On the computer itself | ufw, Windows Defender Firewall |

**ufw on a server far away: the order saves you.** After `enable`, ufw blocks everything that comes in. So first `sudo ufw allow OpenSSH` (or `22/tcp`), then `sudo ufw enable`, then `sudo ufw status`, and test a **second** login before you close the first one. Locked out? Then only the console helps, with the same `allow` command.

**Two attacks that a WAF should know.** SQL injection you have just seen. **XSS** (cross-site scripting): somebody hides a script in a page, for example in a comment, and it runs in the browser of each visitor. But the real repair is **in the program**. Against SQL injection: never glue input into a database command (**parameterised queries**). Against XSS: show input only as text (**escaping**). The WAF is only a second net.

**What does a firewall do with fragments?** Only the first piece of a cut packet has the port numbers. A stateful firewall puts the pieces together, or remembers which ones belong together, and decides about the **whole** packet. A simple filter cannot judge the later pieces.

**Why look at the program?** Nearly everything today runs over port 443: the bank, video calls, file sharing, malware. So the port says nothing any more. An NGFW recognises the **application** itself and can say: Teams yes, foreign file sharing no.

**An NGFW needs a moment.** From the first SYN, it cannot see which program this is. So it must let the TCP handshake and the first data through, and decides then. In the log of Palo Alto, `incomplete` means: the handshake did not finish, or no data came after it. `unknown-tcp` means: there was data, but it fits no known program. So write both into the rule: the application **and** its usual ports. Then a SYN to a strange port is dropped at once.

**Rules for people, and one address for all:** the firewall learns "Anna is at 10.1.20.7" from the login. On a server where 30 people work by remote desktop, all have the **same** address, and the last login counts for everybody. An agent on this server helps: it gives each person an own range of source ports.

**Look into TLS:** for this, the firewall opens the encryption with an own certificate (**TLS inspection**). Make exceptions: banks and health pages (private life, law), and apps with [pinning](/networking/28-certificates/), which stop working.

**UTM, the other side:** one box for everything is one point of failure. And if you switch on all functions, it becomes much slower than on the data sheet.

**Read the right line of the data sheet.** "Firewall throughput 20 Gbit/s" is for simple filtering. For IPsec, there is another, much smaller number, because encryption is work. If the box is for VPN, choose it by the VPN number.

**Routed or transparent?** Normally a firewall is a router: it has an address in each network. A **transparent** firewall works like a switch (layer 2): the same network on both sides, no change of addresses, nobody sees it. It must be the **only** way between the two sides. A second cable past it bypasses the protection and makes a loop.

### The firewall on Windows

The **Windows Defender Firewall** has three **profiles**. Which one counts depends on the network where you are:

| Profile | When | Meaning |
| --- | --- | --- |
| **Domain** | The computer sees its domain controller. Set automatically | Rules of the company |
| **Private** | You chose "private" at home or in the office | Other devices may see this computer, sharing can work |
| **Public** | Café, hotel, and every new network | Strictest: nobody sees you, no sharing |

Change it: *Settings*, *Network & internet*, your network, *Private* or *Public*. The normal rule: **from inside to outside everything, from outside to inside only what a rule allows.**

**A program must be reachable**, for example a server on TCP 5500. Three ways, from simple to exact:

1. *Allow an app through firewall*: tick the program, and only for the private profile.
2. `wf.msc` (*Windows Defender Firewall with Advanced Security*): *Inbound Rules*, *New Rule*, *Program* or *Port*, TCP 5500, *Allow the connection*, profile *Domain* and *Private*, a name. Afterwards, in its properties under *Scope*: only these foreign addresses.
3. PowerShell as administrator:

   ```powershell
   Get-NetFirewallProfile | Select-Object Name, Enabled
   New-NetFirewallRule -DisplayName "Shop test" -Direction Inbound -Protocol TCP -LocalPort 5500 -Profile Private,Domain -RemoteAddress 10.1.10.0/24 -Action Allow
   Disable-NetFirewallRule -DisplayName "Shop test"
   ```

   First line: is it on, for each profile? Second: the new rule: incoming, TCP, own port 5500, only in these profiles, only from this network, allow. Third: switch the rule off again without deleting it.

**An allow rule and a block rule fit both?** On Windows, **block wins**. The order in which you made the rules does not matter. So a forgotten block rule beats every new allow rule.

**The file server answers ping, but its shares open only for people in the same VLAN?** The ready-made Windows rules for file sharing (*SMB-In*) are often limited to **Local subnet**, under *Scope*. Add the other networks there.

**Never switch the whole firewall off** "because the program does not work". Then every service of the computer is open. If you must know whether the firewall is the cause, switch it off for **one minute** with `Set-NetFirewallProfile -Profile Private -Enabled False`, test, and back with `True`. (Windows parts: not run by us.)

### A rule set, line by line

This is the **forward** part of `/run/netlab/rules.nft` in the lab. The pattern can be used for every router.

```text
table inet filter {
  chain forward {
    type filter hook forward priority filter; policy drop;

    ct state established,related accept
    ct state invalid drop

    iifname "inside" oifname "outside" accept
    iifname "inside" oifname "dmz" tcp dport { 22, 80 } accept
    iifname "outside" oifname "dmz" ip daddr 10.2.0.80 tcp dport 80 accept
    iifname "dmz" oifname "inside" ip saddr 10.2.0.80 ip daddr 10.1.0.20 tcp dport 5432 accept

    limit rate 5/second log prefix "fw drop: " flags all
    counter drop
  }
}
```

| Part | Meaning |
| --- | --- |
| `table inet filter` | A container. `inet` = IPv4 and IPv6 together |
| `type filter` | This chain **decides** about packets. (`type nat` would change addresses.) The `filter` in the line above is only a name that we chose |
| `hook forward` | For packets that go **through** the router. `input` would be for packets **to** the router itself |
| `priority filter` | The place in the order, if there are several chains |
| `policy drop` | **Default deny:** what no rule allows is thrown away |
| `ct state established,related accept` | Answers to existing connections, and what belongs to them (such as ICMP errors). **First**, because almost all packets fit here |
| `invalid` | Fits no connection: away with it |
| `iifname`, `oifname` | In through this interface, out through that one |
| `ip saddr`, `ip daddr` | Source address, destination address |
| `tcp dport { 22, 80 }` | Destination port is one of the set |
| `accept`, `drop` | Let through, throw away silently. `reject` would say no with a message |
| `limit rate 5/second log prefix "..." flags all` | Write into the kernel log, at most 5 times per second, with all details |
| `counter` | Count the packets and bytes |

Notice that all four `accept` rules in the middle describe only the **first** packet of a connection. The rest is done by the line with `established`.

**The rest of the file.** At its top stands `flush ruleset`: throw away all old rules first. Then there are two more parts. The chain for packets **to** the firewall itself:

```text
  chain input {
    type filter hook input priority filter; policy drop;

    ct state established,related accept
    iifname "lo" accept
    icmp type echo-request limit rate 10/second accept
    iifname "inside" ip saddr 10.1.0.10 tcp dport 22 accept
  }
```

Answers; everything from the firewall to itself (`lo`); ping, at most 10 per second; and SSH only from one computer inside. **Everything else is thrown away.** This chain protects the firewall. Many people forget it.

And the change of addresses ([NAT](/networking/23-nat/)):

```text
table ip nat {
  chain prerouting {
    type nat hook prerouting priority dstnat;
    iifname "outside" ip daddr 203.0.113.50 tcp dport 80 dnat to 10.2.0.80
  }
  chain postrouting {
    type nat hook postrouting priority srcnat;
    oifname "outside" masquerade
  }
}
```

A visitor calls 203.0.113.50. **Before** the forward chain, the address is changed to 10.2.0.80. That is why the forward rule must name the **new**, inner address. And port 22 of 203.0.113.50? No line changes it, so the packet is for the firewall itself, and `input` throws it away.

**Drop or reject?** Drop lets the other side wait until the timeout. Reject answers at once. Inside: reject, it saves hours of searching. Outside: drop is common.

### See the state

```console
$ sudo conntrack -L
tcp      6 116 TIME_WAIT src=10.1.0.10 dst=203.0.113.1 sport=47236 dport=80 src=203.0.113.1 dst=203.0.113.50 sport=80 dport=47236 [ASSURED] mark=0 use=1
```

From the page [NAT](/networking/23-nat/): protocol and number, seconds left, TCP state, the way out, then the expected way back.

The memory has consequences:

- **The way there and the way back must go through the same firewall.** If the answer takes another way (asymmetric routing), the second firewall sees an answer without a question: `invalid`, drop.
- **A new rule does not end old connections.** They still have their entry. For this: `conntrack -D -s ADDRESS`.
- **Quiet connections** are forgotten after a while. Then the database connection "hangs" in the morning. Keepalives help.
  Other cures: a longer time limit for exactly this rule. Or the program tests its stored connections before it uses them. Or the firewall sends an RST when it forgets, so that both sides notice it.
- The table can be full: `nf_conntrack: table full, dropping packet`.

### Order

```boxes
title The same two lines, in two orders
row Wrong: line 2 never has a chance
seg 1. allow everybody | fits always | red
seg 2. deny the thief | never read | gray
row Right: the exception comes first
seg 1. deny the thief | read first | green
seg 2. allow everybody | the rest | green
```

The first match wins, so:

1. Established first.
2. **Special before general:** "this one server no" before "all servers yes".
3. Then the usual permissions.
4. At the end, log and deny.

A rule that can never be reached because one above already takes everything is called **shadowed**.

### Find the rule that blocks

1. **Where does the packet end?** `tcpdump` on both sides of the firewall. In but not out: it is the firewall (or its routing).
2. **The log:**

   ```console
   fw drop: IN=dmz OUT=inside MACSRC=02:00:00:00:00:08 MACDST=02:00:00:00:00:07 MACPROTO=0800 SRC=10.2.0.80 DST=10.1.0.10 LEN=60 TOS=0x00 PREC=0x00 TTL=63 ID=3655 DF PROTO=TCP SPT=60954 DPT=80 SEQ=269887975 ACK=0 WINDOW=64240 RES=0x00 SYN URGP=0
   ```

   You need: `IN`, `OUT` (interfaces), `SRC`, `DST`, `PROTO`, `SPT`, `DPT` (source and destination port), `SYN` (the first packet of a connection). The rest: MAC addresses and type of the frame, length, two old priority fields, time to live, number of the packet, "do not split", TCP numbers and window.
3. **Counters:** `sudo nft list ruleset`. Which `counter` grows while you test?
4. **The trace:** the best tool. Mark the packets that interest you, and nftables tells you every step:

   ```console
   $ sudo nft insert rule inet filter forward ip saddr 10.1.0.10 meta nftrace set 1
   $ sudo nft monitor trace
   trace id 0bfe7ef3 inet filter forward packet: iif "inside" oif "dmz" ether saddr 02:00:00:00:00:01 ether daddr 02:00:00:00:00:05 ip saddr 10.1.0.10 ip daddr 10.2.0.80 ip dscp cs0 ip ecn not-ect ip ttl 63 ip id 22590 ip protocol tcp ip length 60 tcp sport 39788 tcp dport 80 tcp flags == syn tcp window 64240
   trace id 0bfe7ef3 inet filter forward rule ip saddr 10.1.0.0/24 ip daddr 10.2.0.0/24 drop (verdict drop)
   ```

   (This recording is from the broken lab of the [break-fix](#break-fix-scenario) below. In the lab, write `on fw` in place of `sudo`. `dscp` is the priority class ([QoS and multicast](/networking/39-qos-and-multicast/)), `ecn` a mark for jam, and `meta nftrace set 1` means: switch the trace on for this packet.)

   `insert` puts the rule at the top. `trace id` is the number of the packet. The first line describes the packet. The second one is the answer that you were looking for: **this rule**, and its verdict. Delete the trace rule afterwards: `nft -a list chain inet filter forward` shows the number (`handle`) of each rule, then `nft delete rule inet filter forward handle NUMBER`.

### Change rules without locking yourself out

- Check first: `sudo nft -c -f rules.nft` (`-c` = only check).
- A file with `flush ruleset` at the top is loaded **as one piece**: all or nothing.
- At a distance: build a way back **before**. Three commands, one after the other:

  ```bash
  (echo "flush ruleset"; sudo nft list ruleset) | sudo tee /root/old-rules.nft > /dev/null
  sudo systemd-run --on-active=5min --unit=fw-back nft -f /root/old-rules.nft
  sudo nft -f rules.nft
  ```

  First: save the rules of now, with `flush ruleset` in front. (Without this line, the old ones would only be **added** to the new ones.) Second: an alarm clock with the name `fw-back` that loads this file in five minutes. Write the **full path**, because such a service starts in `/`. Third: the new rules. Now test with a **new** login in a second window. If it works, stop the clock **before the five minutes are over**: `sudo systemctl stop fw-back.timer`. If you are locked out, do nothing: after five minutes, the old rules are back.
- **After a restart**, the rules are gone, unless they stand in `/etc/nftables.conf` and the service is on: `sudo systemctl enable --now nftables`.
- Rules belong in Git, with a reason and a name for each one.

## On Cisco devices: access lists

An **ACL** (access control list) is a **stateless** list. At the end there is always an invisible line: **`deny any`** (implicit deny).

| Kind | Numbers | Checks | Place |
| --- | --- | --- | --- |
| **Standard** | 1 to 99, 1300 to 1999 | **Only the source** | Near the **destination** |
| **Extended** | 100 to 199, 2000 to 2699 | Source, destination, protocol, ports | Near the **source** |
| **Named** | A name | Standard or extended | Single lines can be changed |

Why the place? A standard list knows only the source. Near the source, it would block everything from this sender, also to other destinations. An extended list is exact, so stop the packet as early as possible.

**Wildcard mask:** the opposite of the subnet mask. `0` = must be equal, `255` = does not matter. Calculate: 255.255.255.255 minus the mask.

**Really, the mask is read bit by bit.** A bit 0 = must be equal. A bit 1 = does not matter. So there may be gaps. Example: `10.0.1.0 0.0.254.255`. 254 is `11111110`, so in the third number only the **last** bit is checked. In 1, this bit is 1. So the line fits all **odd** networks: 10.0.1.x, 10.0.3.x, 10.0.5.x.

| Network | Wildcard |
| --- | --- |
| `/24` | `0.0.0.255` |
| `/26` | 255.255.255.255 - 255.255.255.192 = `0.0.0.63` |
| `/30` | `0.0.0.3` |
| One device | `0.0.0.0`, or the word `host` |
| Everything | `255.255.255.255`, or the word `any` |

**Standard, numbered:**

```text
access-list 10 remark Only the admins
access-list 10 permit 10.1.0.0 0.0.0.255
line vty 0 4
 access-class 10 in
```

`access-class` protects the remote access to the device itself (`vty`). On an interface, the command is called `ip access-group`. Why there and not on an interface? The router has many addresses. An administrator, or an attacker, can reach it at each of them. The list on the `vty` lines covers all of them in **one** place, and does not touch the traffic that only passes through. `remark` is a comment without effect.

**Standard, named,** and bound to an interface. The task: only the office 10.1.0.0/24 may reach the network of the servers behind g0/2. A standard list belongs near the **destination**, so at g0/2, outgoing:

```text
ip access-list standard OFFICE-ONLY
 10 permit 10.1.0.0 0.0.0.255
 20 deny any log
interface GigabitEthernet0/2
 ip access-group OFFICE-ONLY out
```

**Extended, named:**

```text
ip access-list extended FROM-DMZ
 10 permit tcp host 10.2.0.80 host 10.1.0.20 eq 5432
 20 permit tcp host 10.2.0.80 eq 80 any established
 30 deny ip any any log
interface GigabitEthernet0/1
 ip access-group FROM-DMZ in
```

| Part | Meaning |
| --- | --- |
| `10`, `20`, `30` | Sequence numbers. `15 permit ...` puts a line in between, `no 20` removes one |
| `permit tcp SOURCE [port] DESTINATION [port]` | **Source first.** The port stands behind the address it belongs to |
| `eq 5432` | Equal. Also `gt` (greater), `lt` (less), `neq` (not), `range 8000 8100` |
| `established` | Only packets with ACK or RST: an approximation of "answer". Not a real memory |
| `fragments` | Only the later pieces of cut packets. They have no ports. A `deny` line with `eq` skips them, and a `permit` line with `eq` lets them through if the addresses and the protocol fit. `deny ip any host 10.1.1.5 fragments`, **before** the `permit` lines, stops them |
| `log` | Report matches |
| `in` / `out` | **Seen from the router:** in = the packet comes from the cable into the router |

**The list is too long for the hardware.** Switches keep access lists in the small memory TCAM. If a list does not fit, the result depends on the device: the list is not used at all, or packets go to the slow CPU, or they are lost. So look at the log after every long list. On many Catalyst switches, `show platform hardware fed switch active fwd-asic resource tcam utilization` shows the use.

**Move a line up:** first `no 20`, then `5 permit ...`. The other order does not work: IOS refuses a line that already stands in the list, whatever number it has. Then you delete the old one and have none. (During the change, the line is missing for a moment. For important traffic, build a new list with another name and bind that one.)

**Do not forget DHCP.** An access list `in` at a network with PCs says `permit ip 10.1.30.0 0.0.0.255 any`. A new PC has no address yet and sends from **0.0.0.0**. The line does not fit, and the invisible `deny` at the end throws the Discover away. So write before it: `permit udp any eq bootpc any eq bootps` (from port 68 to port 67).

**Be careful with `log`.** The first packet of each connection gives a message at once, with sender, target and port. More packets of the same kind are counted and reported about every 5 minutes. The processor must do this work. On a busy `permit` line, it makes the device slow and buries the important messages. Use it at `deny` lines, or only for a short time.

**No free number between two lines?** `ip access-list resequence HR 10 10` gives new numbers to list HR: start at 10, in steps of 10.

One list per interface, per direction, per protocol (IPv4, IPv6). Packets that the router creates itself are not checked by an `out` list.

**With subinterfaces,** the list belongs to the subinterface of the VLAN, such as `g0/1.20`. A list on the physical port does not filter their tagged traffic.

**A list that does not exist blocks nothing.** Type `ip access-group OFICE in` with a typing error, and the router says nothing and lets **everything** through. The same with an empty list. As soon as the first line stands in it, the invisible "deny all" at the end is active, too. So after binding, always check with `show ip interface g0/1` **and** `show access-lists` that both names are the same.

**A line only at certain times:**

```text
R1(config)# time-range WORK
R1(config-time-range)# periodic weekdays 8:00 to 17:00
R1(config)# ip access-list extended HR
R1(config-ext-nacl)# permit tcp any host 10.2.0.10 eq 443 time-range WORK
```

The line counts only in this time, by the clock of the **router**. So it needs NTP and the right time zone. `show time-range` says whether it is active now. (Not run by us.)

**Change single lines of a numbered list:** this also works, through the command for named lists. The number is then the name:

```text
ip access-list standard 15
 no 20
 5 deny 10.1.20.0 0.0.0.255
```

(With the old way, `no access-list 15 ...`, the **whole** list disappears.)

**Other protocols by name:** besides `tcp`, `udp`, `icmp` and `ip`, there are `ospf`, `eigrp`, `gre` and `esp`. If you bind a list `in` at an interface with OSPF, you need `permit ospf any any`. Otherwise the invisible last line throws away the Hellos, and after 40 seconds the neighbour is gone.

**ICMP has no ports.** There you write the kind of message:

| Line | Meaning |
| --- | --- |
| `permit icmp any any echo-reply` | Answers to **our** pings may come in |
| `deny icmp any any echo` | Pings from outside may not |
| `permit icmp any any unreachable` | "Cannot be reached", and also "packet too big" of IPv4. Needed for the MTU |
| `permit icmp any any time-exceeded` | The answers for traceroute |

```text
R1# show ip access-lists
Extended IP access list FROM-DMZ
    10 permit tcp host 10.2.0.80 host 10.1.0.20 eq 5432 (12 matches)
    20 permit tcp host 10.2.0.80 eq www any established (431 matches)
    30 deny ip any any log (7 matches)
```

Number, rule, and **how often it matched**. `www` is the name for 80. `show ip interface GigabitEthernet0/1` shows which list is bound to an interface: `Inbound access list is FROM-DMZ`.

Other names for ports that you will see: `domain` = 53 (DNS), `bootps` = 67 and `bootpc` = 68 (DHCP), `smtp` = 25. You typed 53, and the router shows `domain`: nobody has changed your list.

**IPv6:** `ipv6 access-list NAME`, always extended and named, with prefix instead of wildcard, bound with `ipv6 traffic-filter NAME in`. Never block ICMPv6 completely. Before the last deny, Cisco adds two invisible permits for neighbour discovery. If you write your own `deny ipv6 any any`, they no longer work.

In an IPv6 list, OSPF is written as a number: `permit 89 fe80::/10 any`. The neighbours speak from their link-local addresses.

**The forgotten back door: SSH over IPv6.** `access-class` at the lines protects only IPv4. If the router also has an IPv6 address, everybody can try passwords there. So make a second list:

```text
R1(config)# ipv6 access-list VTY6
R1(config-ipv6-acl)# permit ipv6 2001:db8:1:1::/64 any
R1(config)# line vty 0 15
R1(config-line)# ipv6 access-class VTY6 in
```

Only the management network `2001:db8:1:1::/64` may log in. Note the word order: for IPv6, it is `ipv6 access-class`, and at an interface `ipv6 traffic-filter`. (Not run by us.)

```text
ipv6 access-list V6-IN
 permit tcp any host 2001:db8:2::80 eq 443
 permit icmp any any nd-ns
 permit icmp any any nd-na
 permit icmp any any packet-too-big
 deny ipv6 any any log
interface GigabitEthernet0/1
 ipv6 traffic-filter V6-IN in
```

`nd-ns` and `nd-na` are question and answer of neighbour discovery, the "ARP" of IPv6. `packet-too-big` is needed for the right packet size.

**A real firewall in IOS** is called zone-based policy firewall: interfaces get zones, and between them, `inspect` means "remember the connection". The rules without any policy: inside the **same** zone, everything passes. Between **two different** zones, **nothing** passes, until you make a **zone pair**. The parts:

```text
zone security INSIDE
zone security OUTSIDE
class-map type inspect match-any WEB
 match protocol http
 match protocol https
 match protocol dns
policy-map type inspect IN-OUT
 class type inspect WEB
  inspect
 class class-default
  drop log
zone-pair security ZP1 source INSIDE destination OUTSIDE
 service-policy type inspect IN-OUT
interface GigabitEthernet0/0
 zone-member security INSIDE
interface GigabitEthernet0/1
 zone-member security OUTSIDE
```

Zones; what traffic (class map; `match-any` = one of the lines must fit); what to do with it (policy map; `class-default` = everything else); from where to where (zone pair; `service-policy` binds the policy to it); which interface belongs where. Answers come back because of `inspect`. (Typical form, not run by us.)

**Two special cases.** An interface **without** a zone cannot talk to interfaces **with** a zone. So if you forget one, it is cut off. And the router itself has its own zone, **`self`**. Traffic to and from the router (SSH, OSPF) is allowed, until you make a zone pair with `self`.

**Practise:** what does this list do, bound `in` on the interface of 10.1.0.0/24?

```text
access-list 110 deny   tcp 10.1.0.0 0.0.0.63 any eq 23
access-list 110 permit ip 10.1.0.0 0.0.0.255 any
```

The first 64 addresses (0 to 63) may not use Telnet. All of the network may do everything else. Any other source is dropped by the invisible line.

## In the cloud

| At AWS | **Security group** | **Network ACL** |
| --- | --- | --- |
| Is at | The single machine | The whole subnet |
| Memory | Stateful | **Stateless** at AWS: allow the answers too, ports 1024 to 65535 |
| Rules | Only "allow" | Allow and deny, in the order of the numbers |

**Others use other words.** Azure: a *network security group* (NSG) is stateful, has allow **and** deny rules with priorities, and can be bound to a machine or a whole subnet. Oracle: a *security list* belongs to the subnet, only allows, and is normally stateful.

## Worked example

**Problem:** "Since the change last night, the pages of the shop are there, but all prices are missing." The prices come from the database.

1. The way: `web` in the dmz to `db` inside, port 5432. From web: `curl -m 3 http://10.1.0.20:5432/`: **timeout**. No "refused": somebody drops.
2. `tcpdump` on `fw`, interface `dmz`: the SYN arrives. On `inside`: nothing. So it is the firewall.
3. Log: `fw drop: IN=dmz OUT=inside SRC=10.2.0.80 DST=10.1.0.20 PROTO=TCP SPT=45112 DPT=5432 SYN`. It fell down to the last line, no permission fitted.
4. Look at the rule: `... tcp sport 5432 accept`. **sport**! The client has a random source port, 5432 is the **destination** port.
5. Correct to `dport`, check with `nft -c -f`, load. The prices are back.
6. **Prevent it:** after every change, a small script tests the most important connections, and also those that must **not** work.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`.

1. `sudo ./30-firewalls-and-acls/setup.sh`
2. **What is allowed?** Try each and compare with the table of the zones:

   ```text
   on pc curl -m 2 http://10.2.0.80/
   on web curl -m 2 http://10.1.0.20:5432/
   on internet curl -m 2 http://203.0.113.50/
   on web curl -m 2 http://10.1.0.10/
   on pc curl -m 2 http://203.0.113.1/
   ```

   Only the fourth fails.
3. **The log:** `sudo dmesg | grep 'fw drop' | tail -2`
4. **From outside:** `on internet nmap -Pn -n -p 22,80,443 203.0.113.50`. `open`: somebody answered. `filtered`: no answer, a firewall throws it away.
5. **The memory:** `on fw conntrack -L`
6. **Without memory:** find the line with `established`: `on fw nft -a list chain inet filter forward`. Delete it with its handle. Now pc to the internet: the question goes out, the answer does not come back. Load again: `on fw nft -f /run/netlab/rules.nft`.
7. **The trace.** In a second terminal: `on fw nft monitor trace`. In the first one:

   ```text
   on fw nft insert rule inet filter forward ip saddr 10.1.0.10 meta nftrace set 1
   on pc curl http://10.2.0.80/
   ```

   Here nothing is broken, so you see the rule that **allows** the packet in the last line (shortened by one line about the connection):

   ```console
   trace id 0056ea69 inet filter forward packet: iif "inside" oif "dmz" ether saddr 02:00:00:00:00:01 ether daddr 02:00:00:00:00:05 ip saddr 10.1.0.10 ip daddr 10.2.0.80 ip dscp cs0 ip ecn not-ect ip ttl 63 ip id 57430 ip protocol tcp ip length 60 tcp sport 60648 tcp dport 80 tcp flags == syn tcp window 64240
   trace id 0056ea69 inet filter forward rule ip saddr 10.1.0.10 meta nftrace set 1 (verdict continue)
   trace id 0056ea69 inet filter forward rule iifname "inside" oifname "dmz" tcp dport { 22, 80 } accept (verdict accept)
   ```

   Then delete the trace rule: `on fw nft -a list chain inet filter forward` shows its handle.
8. `sudo ./30-firewalls-and-acls/teardown.sh`

## Exercises

**Recall**

1. Why does `ct state established,related accept` stand at the top?
2. What does an ACL of Cisco do with a packet that fits no line?
3. Why does the web server not stand inside?

**Apply**

4. Wildcard for `/27`, `/22` and one device?
5. Write the nftables rule: inside may reach `203.0.113.200`, UDP port 53.
6. Write a Cisco list: 10.1.5.0/24 may use HTTPS everywhere and nothing else.

**Troubleshoot**

7. You add a rule at the end, after `counter drop`. It has no effect. Why?
8. You block a user, but the running download goes on. Why?
9. A Cisco list with only one line, `access-list 10 deny host 10.1.0.5`, is bound. Now nobody can work. Why?

**Design**

10. Make the zone table for a small hotel: guests, office, cameras, internet.
11. Where do you put an extended list that forbids guests the office? Interface and direction.
12. How do you change rules on a firewall 500 km away without fear?

<details>
<summary>Solutions</summary>

1. It fits most packets, and without it, no answer would come back.
2. Drop it: invisible `deny any`.
3. It can be reached by strangers. If it is broken into, a second door protects the inside.
4. `0.0.0.31`, `0.0.3.255`, `0.0.0.0`.
5. `iifname "inside" oifname "outside" ip daddr 203.0.113.200 udp dport 53 accept`
6. `access-list 120 permit tcp 10.1.5.0 0.0.0.255 any eq 443`. The rest is done by the invisible deny. In real life: also DNS.
7. The line above takes every packet. Order.
8. The connection has an entry and fits `established`. `conntrack -D -s ADDRESS`.
9. The invisible deny blocks everybody. A `permit any` is missing.
10. Guests: only internet. Office: internet, cameras. Cameras: nowhere, or only to the recorder. From the internet: nothing.
11. At the interface of the guests, `in`: early, near the source.
12. Check with `-c`, automatic way back with a timer, second way in (console), test list.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./30-firewalls-and-acls/break.sh`.

**What the users report:** (1) "From the office, the web server no longer opens. Customers on the internet can see it." (2) "The web server cannot reach the database." Do not simply load the old file: find the lines.

<details>
<summary>Solution</summary>

1. pc to web: timeout. Trace as above, or read from top to bottom: `ip saddr 10.1.0.0/24 ip daddr 10.2.0.0/24 drop` stands **before** the permission from inside to dmz. The permission is shadowed. Remove the line.
2. web to db: the log shows `IN=dmz OUT=inside ... DPT=5432`. The permission says `tcp sport 5432` instead of `dport`. Correct it.

Edit `/run/netlab/rules.nft`, then:

```text
on fw nft -c -f /run/netlab/rules.nft
on fw nft -f /run/netlab/rules.nft
```

Test both, **and** that `on web curl -m 2 http://10.1.0.10/` still does not work.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? In which order are rules read?
- The strictest first
+ From top to bottom, the first match counts
- All are read, the last match counts
! That is why the order matters.

? What can a stateful firewall do that a stateless one cannot?
+ Recognize an answer that belongs to an allowed connection
- Look at ports
- Block an address
! It remembers connections.

? Which wildcard mask belongs to a /26? Type it.
= 0.0.0.63
! 255 - 192 = 63.

? Where do you put a standard ACL?
- Near the source
+ Near the destination
- It does not matter
! It checks only the source address, so it would block too much near the source.

? What stands invisibly at the end of each Cisco ACL? Type the two words.
~ deny any
~ implicit deny
! Without a permit, nothing goes through.

? Which nftables hook sees packets that go through a router?
- input
- output
+ forward
! input is for the router itself.

? A server that strangers must reach belongs into ...
- the inside
+ the screened subnet (DMZ)
- the management network
! So a break-in does not reach the inside at once.

? You see a timeout, not "connection refused". What is likely?
- The program is not running
+ A firewall drops the packet
- DNS is wrong
! Refused comes from the computer itself or from a reject rule.

? What does `access-class 10 in` under `line vty 0 4` do?
+ It limits who may log in to the device from a distance
- It filters all traffic through the router
- It sets the password
! On interfaces, the command is ip access-group.

? A rule can never match, because one above takes everything. What is it called?
+ Shadowed
- Stateful
- Established
! Many tools of vendors search for such rules.
```

## Common mistakes

- **Mixing up `sport` and `dport`.** The well-known port is the destination of the question.
- **Forgetting `input`.** The router itself has an address on the internet too.
- **"any any" for a test**, and it stays for years. Give test rules an end date.
- **Only thinking of IPv4.** With IPv6, everything may be open.
- **Blocking all ICMP.** Then path MTU discovery fails. (Page [TCP speed](/networking/19-tcp-performance/#mtu-mss-and-black-holes).)
- **Wrong direction** `in`/`out`. Put yourself inside the router.

## In production

- **Docker** writes its own rules and opens published ports past ufw. See the page about containers.
- **Kubernetes:** NetworkPolicy is a stateful filter per pod.
- **Review:** twice a year, delete rules with zero matches, after asking.
- **Central management:** big companies manage hundreds of firewalls from one place, with objects (names) instead of addresses.
- **High availability:** two firewalls share the connection table (`conntrackd`, state sync), so that a switch does not cut anything.

**Objects and groups: one rule instead of 24.** 3 PCs, 4 servers and 2 ports are 3 × 4 × 2 = 24 single lines. With one group for the PCs, one for the servers and one for the ports, it is **one** (on Cisco IOS: `object-group network` and `object-group service`). The danger: the same group often stands in many rules. Add one address, and you open a door in **all** of them. So look first where the group is used.

**Rules with names (FQDN objects):** "allow `updates.example.com`". The firewall asks DNS from time to time and filters by the addresses that **it** gets. With a CDN, the server may get other addresses than the firewall, and some connections fail for no visible reason. Cures: both use the same resolver, or you filter by the name inside the connection (SNI), or through a proxy.

## Oral questions

1. *Stateful and stateless: explain it, with a case where it matters.* Strong answer: memory, answers, asymmetric routing, ACL needs both directions. ([See the state](#see-the-state))
2. *How would you protect a public web server with a database?* Strong answer: zones, screened subnet, only one port inwards, default deny. ([Zones and the screened subnet](#zones-and-the-screened-subnet))
3. *Standard or extended ACL, and where?* Strong answer: source only or everything, place, reason. ([Access lists](#on-cisco-devices-access-lists))
4. *"It is the firewall." How do you prove it or disprove it?* Strong answer: tcpdump on both sides, log, counters, trace. ([Find the rule that blocks](#find-the-rule-that-blocks))
5. *How do you change rules safely?* Strong answer: check, atomic loading, way back, Git, test of allowed and forbidden. ([Change rules](#change-rules-without-locking-yourself-out))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `nft list ruleset` | All rules with counters |
| `nft -a list chain inet filter forward` | With handles |
| `nft -c -f FILE`, `nft -f FILE` | Check, load |
| `nft insert rule ...`, `nft add rule ...` | At the top, at the end |
| `nft monitor trace` | Follow marked packets |
| `conntrack -L`, `conntrack -D -s IP` | Show, delete connections |

| Cisco | Meaning |
| --- | --- |
| `access-list 10 permit NET WILDCARD` | Standard |
| `ip access-list extended NAME` | Extended, named |
| `ip access-group NAME in` | Bind to an interface |
| `access-class 10 in` | Bind to vty |
| `show ip access-lists`, `show ip interface IF` | Matches, where bound |

## Primary sources

- [nftables wiki](https://wiki.nftables.org/), `man nft`
- [Netfilter: flow of packets](https://wiki.nftables.org/wiki-nftables/index.php/Netfilter_hooks)
- [Cisco: IP access lists](https://www.cisco.com/c/en/us/support/docs/security/ios-firewall/23602-confaccesslists.html)
- [NIST SP 800-41: guidelines on firewalls](https://csrc.nist.gov/pubs/sp/800/41/r1/final)

```next
You can write a list for the doorman, in the right order, and you will not lock yourself out.
The street door is strong now. But who says that the thief comes from the street? He sits at table five, drinks a cappuccino, and tells the network: "Hello everybody, **I** am the router." And everybody believes it.
/networking/31-local-attacks/ | Local attacks and 802.1X
```
