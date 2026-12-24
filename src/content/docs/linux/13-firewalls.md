---
title: "Firewalls: netfilter, iptables, nftables and ufw"
description: How Linux filters packets, how the three tools relate, and how to find the rule that blocks your traffic.
sidebar:
  label: "Firewalls: iptables, nftables, ufw"
  order: 13
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, with its iptables (nft backend), nftables and ufw packages.*

```story
The window is frozen. You press Enter. Nothing. Again. Nothing.
You had typed one single `iptables` line: "From now on, refuse everything that is not allowed." A good sentence. But you had not yet written down **what** is allowed. The first one whom the guard put out of the door was you.
Mira must drive to the café, on a Sunday, and switch beans off and on. "Next time," she says, very friendly, "you plan the way back **first**." There is a way back that opens by itself after five minutes. You will find it on this page. (Off and on helped only because the line was typed and not saved. With `ufw`, the rules come back at each start.)
```

```guess
? A list of rules says: 1. Port 22 is open for everybody. 2. The address 203.0.113.7 is blocked. Can 203.0.113.7 reach port 22?
+ Yes
- No
- Only the first time
! The guard reads from top to bottom and stops at the **first** line that fits. Line 1 fits, so for port 22 nobody reads line 2. For all other ports, line 2 still works. The order is not a detail. The order **is** the rule.
```

## The basics first

A firewall is a guard at the door with a list. For each visitor, the guard goes through the list from the top:

```scene
title The guard reads the list, and stops at the first line that fits
v letter 0,1 "Packet" "to port 80"
a list 50,0 "Line 1" "port 22: yes"
b list 50,1 "Line 2" "port 80: yes"
c list 50,2 "The end" "all others: no"
w server 100,1 "Web server"
step A packet arrives. It wants to go to port 80. | v>a "port 80" blue | hi v
step Line 1 is about port 22. It does not fit. Next line. | a>b "no match" gray | hi a
step Line 2 fits. The packet may go in, and the guard does not read any further. | b>w "accept" green | hi b,w
step The next packet wants to go to port 3306. Nothing fits, so the last word counts: **no**. | v>c "port 3306" red | hi c
```

A good firewall is short. It needs only three thoughts:

```cards
yes | Answers may come back | To the questions that **we** have asked
key | A few doors are open | For example 22 for SSH and 443 for the website
no | Everything else is closed | This sentence stands at the end
```

On Ubuntu, you say this with **ufw** in three lines. The order protects you: first SSH, then switch on.

```bash
sudo ufw allow OpenSSH
sudo ufw allow 443/tcp
sudo ufw enable
```

`ufw enable` does the other two things by itself: answers may come in, and everything else from outside is refused. Over SSH, it first asks `Proceed with operation (y|n)?`. Say `y` only if the first line is already done.

:::tip[First visit?]
Read [Firewalls in plain words](#firewalls-in-plain-words) and [ufw](#ufw). And read [Do not lock yourself out](#save-rules-and-do-not-lock-yourself-out) **before** you touch a machine that is far away.
:::

## Why this matters

A server runs Docker, and ufw says that port 5432 is closed. A scan from the
internet finds the database open. Docker published the port with its own rules,
which act before ufw's. Both tools were correct. Nobody looked at the whole rule
set that the kernel was using.

## Objectives

After this page you can:

- explain the path of a packet through the netfilter hooks
- explain how iptables, nftables and ufw relate to each other
- write a stateful host firewall in iptables and in nftables from memory
- explain why rule order matters, and read rule counters
- use ufw safely on a remote server
- find the exact rule that drops a packet

## Prerequisites

- [Networking on a Linux host](/linux/11-networking/)

## Mental model

**netfilter** is the filter in the kernel. The others are tools that write rules
for it.

```mermaid
flowchart TB
  U[ufw] --> I[iptables command]
  D[Docker, Kubernetes, firewalld] --> I
  D --> N
  I -->|iptables-nft| N[nftables in the kernel]
  A[nft command] --> N
  N --> H[netfilter hooks]
```

A packet passes hooks in a fixed order, depending on where it is going:

```mermaid
flowchart LR
  IN[Packet arrives] --> PRE[prerouting<br/>DNAT]
  PRE --> R{For this host?}
  R -->|yes| INP[input] --> APP[Local process]
  R -->|no| FWD[forward] --> POST
  APP --> OUT[output] --> POST[postrouting<br/>SNAT]
  POST --> LEAVE[Packet leaves]
```

A firewall that protects services on the host uses **input**. Traffic for
containers and virtual machines passes **forward** and never sees input rules.

## In depth

### Firewalls in plain words

A guard stands at the door of a building with a list. For each visitor, the guard reads the list **from the top**, and does what the first fitting line says. If no line fits, the last sentence on the paper counts: "all others stay outside".

| At the door | In the firewall |
| --- | --- |
| The door | A **hook**, for example `input` |
| The list | A **chain** |
| One line of the list | A **rule**: conditions, and what to do |
| "all others stay outside" | The **policy** of the chain |
| "This visitor was here a minute ago and only fetched the coat" | **Connection tracking**: known connections may pass |
| "Come in" / no reaction at all / "No, go away" | `ACCEPT` / `DROP` / `REJECT` |

**What does a firewall see?** Addresses, ports, the interface, and whether the connection is new. It does not see whether the visitor has a good heart. A firewall that opens port 443 lets attacks on your website through too.

**Do I need one if nothing listens?** A port without a program is closed anyway. The firewall protects against the program that somebody starts by mistake tomorrow, and it limits **who** may reach the ports that must be open.

The order of the rules is the most common mistake. Look at this list:

1. Accept port 22 from everybody
2. Drop everything from 203.0.113.7

Can 203.0.113.7 reach port 22? Yes. Rule 1 fits first, and for this packet nobody reads rule 2. So put exact rules and refusals **before** general permissions.


### Stateful filtering

```scene
title The guard remembers who went out
y laptop 0,0.6 "beans" "asks"
g firewall 50,0.6 "Guard" "with a notebook"
w internet 100,0.6 "Website"
step beans asks a website for a page. The guard writes into the notebook: "beans talks to this website." | y>g>w "question" blue | hi g
step The answer comes. It is in the notebook, so it may come in. **No open door is needed.** | w>g>y "answer" green | hi g
step A stranger comes and says: "I have an answer for you." The notebook knows nothing about it. | w>g "hello?" red | hi g
```

You ask a web server for a page. Your packet goes out from port 40756 to port 80. The answer comes **in** to your port 40756. Must you now open all ports for answers? No. The kernel writes each connection into a table
(conntrack), and a packet that belongs to a known connection is recognized:

```console
$ sudo conntrack -L
tcp      6 431999 ESTABLISHED src=10.0.2.15 dst=10.0.2.2 sport=22 dport=56670 src=10.0.2.2 dst=10.0.2.15 sport=56670 dport=22 [ASSURED] mark=0 use=1
tcp      6 118 TIME_WAIT src=10.0.2.15 dst=91.189.91.81 sport=40756 dport=80 src=91.189.91.81 dst=10.0.2.15 sport=80 dport=40756 [ASSURED] mark=0 use=1
udp      17 28 src=10.0.2.15 dst=10.0.2.3 sport=56162 dport=53 src=10.0.2.3 dst=10.0.2.15 sport=53 dport=56162 mark=0 use=1
```

| Part | Meaning |
| --- | --- |
| `tcp 6`, `udp 17`, `icmp 1` | The protocol, and its official number |
| `431999` | Seconds until the entry is forgotten, if no packet comes. For an open TCP connection it starts at 5 days, for UDP at 30 seconds |
| `ESTABLISHED`, `TIME_WAIT` | The state of the TCP connection. UDP has none |
| The first `src dst sport dport` | The direction of the first packet **that conntrack saw**. In line 1, this is turned round: the SSH connection was already open when conntrack began to look, and the first packet that it saw was one from the server |
| The second `src dst sport dport` | What the answer must look like. **With address translation, this side is different.** So here you can see where a packet really went |
| `[ASSURED]` | Packets went in both directions. Such an entry is not deleted when the table is full |
| `[UNREPLIED]` | No answer yet. Many of these: the other side is away, or somebody scans you |
| No word in brackets | One question and one answer, as in the DNS line. More traffic is needed for `[ASSURED]` |
| `mark`, `use` | For special rules, and for the kernel itself |

`conntrack` comes from the package `conntrack`. In rules, a packet belongs to one of these states:

| State | Meaning |
| --- | --- |
| `new` | First packet of a connection |
| `established` | Part of a connection that was seen in both directions |
| `related` | A new flow that belongs to a known one, such as an ICMP error |
| `invalid` | Does not fit any known connection |

With one rule that accepts `established` and `related`, you only write rules for
new connections. Without it, replies to your own requests are dropped.

A trap: when you add a rule that blocks a client, its **open** connection continues, because it is already in the table. Delete
it with `sudo conntrack -D -s ADDRESS`.

### iptables

```scene
title Three roads through a Linux machine. Each has its own guard
i internet 0,1 "Network"
p server 55,0 "INPUT" "for this machine"
f router 55,1 "FORWARD" "passes through"
o server 55,2 "OUTPUT" "from this machine"
c box 100,1 "Container" "or a VM"
i>p "to me" green
i>f>c "to a container" orange
o>i "from me" blue
```

iptables sorts its rules into **tables** by purpose, and in each table there are **chains** by place:

| Table | Purpose | Chains |
| --- | --- | --- |
| `filter` (default) | Allow or refuse | `INPUT` to this machine, `OUTPUT` from it, `FORWARD` through it |
| `nat` | Change addresses and ports | `PREROUTING`, `INPUT`, `OUTPUT`, `POSTROUTING` |
| `mangle` | Change other fields of the packet | All five |
| `raw` | Before connection tracking | `PREROUTING`, `OUTPUT` |

If you do not write `-t`, you work with `filter`. A complete small firewall:

```bash
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p tcp --dport 22 -m conntrack --ctstate NEW -j ACCEPT
iptables -A INPUT -p tcp --dport 80 -m conntrack --ctstate NEW -j ACCEPT
iptables -P INPUT DROP
```

In words, line by line:

1. Everything on the loopback interface is allowed. Programs on this machine talk to each other there.
2. Everything that belongs to a known connection is allowed.
3. Packets that fit nowhere are dropped.
4. Ping is allowed.
5. New connections to port 22 are allowed: this is SSH. **Without this line, you can never log in again.** Your open session would go on because of rule 2, so you would notice it only at the next login. Better still, allow only your own network: add `-s 192.0.2.0/24`.
6. New connections to port 80 are allowed.
7. All others are dropped.

| Option | Meaning |
| --- | --- |
| `-A`, `-I`, `-D` | Append at the end, insert at the top (`-I INPUT 3`: at place 3), delete |
| `-i`, `-o` | Input or output interface |
| `-s`, `-d` | Source or destination address, also a network `192.0.2.0/24` |
| `-p tcp --dport 80` | Protocol and destination port. `--sport` is the source port |
| `-m multiport --dports 80,443` | Several ports in one rule |
| `-m conntrack --ctstate` | Match the connection state. `-m` loads an extra matcher |
| `!` | Not: `! -s 192.0.2.0/24` |
| `-j` | Target: `ACCEPT`, `DROP`, `REJECT`, `LOG`, or another chain |
| `--reject-with` | Only with `REJECT`: how to say no. Without it, an ICMP error is sent. `tcp-reset` answers a TCP connection as if the port were closed |
| `-P` | Chain policy |
| `-F` | Delete all rules of a chain. **The policy stays.** With policy `DROP`, `-F` locks you out |
| `-N NAME` | Create your own chain. `-j NAME` jumps into it, and comes back at its end |

`LOG` writes a line to the kernel log and goes on to the next rule. `ACCEPT`, `DROP` and `REJECT` end the check.

Set the policy to `DROP` **last**. Doing it first cuts off your own SSH session.

`DROP` is silent, and the client waits for a timeout. `REJECT` answers at once.
Inside a network, reject makes faults easier to find. To the internet, drop is usual.

Read the rules with counters:

```console
$ iptables -L INPUT -n -v --line-numbers
Chain INPUT (policy DROP 2 packets, 120 bytes)
num   pkts bytes target     prot opt in     out     source               destination
1       16  1184 ACCEPT     all  --  lo     *       0.0.0.0/0            0.0.0.0/0
2       10   673 ACCEPT     all  --  *      *       0.0.0.0/0            0.0.0.0/0            ctstate RELATED,ESTABLISHED
3        0     0 DROP       all  --  *      *       0.0.0.0/0            0.0.0.0/0            ctstate INVALID
4        1    84 ACCEPT     icmp --  *      *       0.0.0.0/0            0.0.0.0/0            icmptype 8
5        1    60 ACCEPT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:22 ctstate NEW
6        1    60 ACCEPT     tcp  --  *      *       0.0.0.0/0            0.0.0.0/0            tcp dpt:80 ctstate NEW
```

| Column | Meaning |
| --- | --- |
| `policy DROP 2 packets, 120 bytes` | What met **no** rule |
| `num` | The number for `-D INPUT 5` |
| `pkts`, `bytes` | How many packets this rule has caught since it was created. `-Z` sets it to 0 |
| `target` | What happens |
| `prot` | `tcp`, `udp`, `icmp`, `all` |
| `opt` | Special IP options. Nearly always `--` |
| `in`, `out` | Interfaces. `*` is any |
| `source`, `destination` | Addresses. `0.0.0.0/0` is any |
| The rest | More conditions: `dpt:80` is the destination port, `icmptype 8` is a ping request |

`-L` lists, `-n` skips name lookups and `-v` shows packet counts and **interfaces**. Without `-v`, rule 1 looks as if it allowed everything, because you do not see `lo`.

A counter that rises while
you test shows the rule that matched. Here one new connection to port 80 was
accepted by rule 6, and its other packets by rule 2. Two packets for a closed port
met no rule, so the policy dropped them. `iptables -S` prints rules as commands, so that you can copy them.

iptables handles IPv4 only. `ip6tables` handles IPv6. A server with strict IPv4
rules and open IPv6 is a common gap.

**Two iptables in one name.** `iptables -V` prints `iptables v1.8.11 (nf_tables)`. This one writes into nftables of the kernel. The word `legacy` in the brackets means the old system. If both are used on one machine, each tool shows only its own half.

**Only for one user.** In `OUTPUT`, the kernel knows which user sends a packet. A web server has no reason to send mail. If it does, somebody has broken in:

```bash
sudo iptables -I OUTPUT -p tcp -m multiport --dports 25,465,587 -m owner --uid-owner www-data -j REJECT
```

In nftables, this is `meta skuid "www-data" tcp dport { 25, 465, 587 } reject`.

**Clean up in the right order.** `sudo iptables -F` deletes the rules in all chains of the table `filter`. But three things stay: your own chains, the policies, and the other tables, such as `nat`. `sudo iptables -X` then deletes your own chains, if they are empty.

**Look at the policy first.** If `INPUT` has the policy `DROP` and you delete the rules, then nothing is allowed any more, and your SSH connection hangs. Set `sudo iptables -P INPUT ACCEPT` before you use `-F`.

**A list with a name: `ipset`.** A thousand addresses would be a thousand rules, and each packet would walk through all of them. With `ipset` (package `ipset`), it is one rule and one list:

```bash
sudo ipset create bad hash:net
sudo ipset add bad 203.0.113.0/24
sudo iptables -I INPUT -m set --match-set bad src -j DROP
sudo ipset save > bad.save             # a copy. Load it with: sudo ipset restore < bad.save
```

`hash:net` is the kind of the list: networks. `src` compares the sender. `sudo ipset list bad` shows what is in it, with the number of entries. `nftables` has such lists built in, and there they are called *sets*.

**Careful at the next start.** The list lives in memory, so it is gone after a restart. If you save the iptables rules, but not the list, something bad happens: a rule names a list that does not exist, `iptables-restore` refuses the **whole** file (`Set bad doesn't exist`), and the machine starts without a firewall. On Ubuntu, install the package `ipset-persistent` next to `iptables-persistent`. Then `sudo netfilter-persistent save` saves both, and at the start the lists come first. Restart once, and check with `sudo iptables -S`.

**`/etc/hosts.allow` and `/etc/hosts.deny`** are the older idea (TCP wrappers): lists in which some programs look before they accept a guest. Red Hat has removed them since version 8, and most programs no longer read them. But on Ubuntu and Debian, **`sshd` still does**. A line `sshd: ALL` in `hosts.deny` locks you out. So if SSH closes the connection at once, look there, too. For new rules, use the firewall.

**The target `RETURN`** leaves your own chain early. The packet goes back to the place from which it was sent there, and the next rule is asked. In one of the built-in chains, `RETURN` means that the policy decides.

### Address translation (NAT)

```scene
title One phone number outside, many telephones inside
a pc 0,0.6 "10.0.0.5" "inside"
r router 50,0.6 "beans" "203.0.113.1"
w internet 100,0.6 "Internet"
step A computer inside sends a letter. Its own address is not valid outside. | a>r "from 10.0.0.5" blue | hi a
step beans writes its **own** address on it, and remembers whose letter it was. (SNAT) | r>w "from 203.0.113.1" orange | hi r
step The answer comes to beans, and beans gives it to the right computer. | w>r>a "for 10.0.0.5" green | hi r
```

**In plain words:** a company has one phone number for the outside, and many phones inside. When an employee calls out, the customer sees the number of the company. That is **source NAT**, or masquerading. When a customer calls the company, the
reception connects the call to an inner phone. That is **destination NAT**, or port forwarding. In both cases, the reception must remember who talks to whom. This is the conntrack table again.

| Kind | Changes | Where | Used for |
| --- | --- | --- | --- |
| `SNAT` | The sender, to a fixed address | `POSTROUTING` | A private network goes to the internet |
| `MASQUERADE` | The same, with the address that the interface has now | `POSTROUTING` | The same, if the address comes from DHCP |
| `DNAT` | The receiver | `PREROUTING` | A port of this machine leads to another machine |
| `REDIRECT` | Only the port, to this machine | `PREROUTING` | Port 80 to a program on 8080 |

```bash
# Port forward: traffic for port 8000 goes to a local port 80
iptables -t nat -A PREROUTING -p tcp --dport 8000 -j REDIRECT --to-ports 80
# Forward to another host
iptables -t nat -A PREROUTING -p tcp --dport 443 -j DNAT --to-destination 10.0.0.5:443
# Let a private network out through this host's address
iptables -t nat -A POSTROUTING -s 10.0.0.0/24 -o ens3 -j MASQUERADE
```

DNAT happens in prerouting, before the filter rules, so input and forward rules
must match the **new** address and port. For the last two, two more things are needed.

**1. Forwarding must be on.** `sysctl net.ipv4.ip_forward` must print 1. Switch it on now, and for every boot:

```bash
sudo sysctl -w net.ipv4.ip_forward=1
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/60-router.conf
```

**2. The `FORWARD` chain must allow the traffic,** if its policy is `DROP`:

```bash
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -p tcp -d 10.0.0.5 --dport 443 -m conntrack --ctstate NEW -j ACCEPT
iptables -A FORWARD -s 10.0.0.0/24 -o ens3 -m conntrack --ctstate NEW -j ACCEPT
```

The first rule allows the answers. The second allows the port forward: note the **inner** address 10.0.0.5. The third allows the private network to go out. We tried it: with the DNAT rule alone, the client got a timeout. With the first two rules here, it got the page.

Three traps:

- Only the **first** packet of a connection goes through the `nat` table. The rest follows the conntrack entry. So the counters there count connections, not packets, and a changed rule has no effect on open connections.
- Packets that a program on **this** machine sends do not pass `PREROUTING`. So `curl localhost:8000` on the firewall itself does not test your port forward. Test from another machine.
- The answer must come back through the same firewall. If 10.0.0.5 uses another gateway, the client gets an answer from an address that it never asked, and throws it away.

**A router for IPv6.** The setting has another name: `net.ipv6.conf.all.forwarding = 1`. Careful: with this setting, the kernel itself no longer listens to the announcements of other routers. If this machine gets its own IPv6 address and default route in that way, it loses them after a while, and you lose your connection. So set a fixed address and route first. Or write `net.ipv6.conf.ens3.accept_ra = 2` for the card to the outside: "listen, although I am a router".

IPv6 also needs its own rules, because `iptables` sees only IPv4:

```bash
sudo ip6tables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo ip6tables -A FORWARD -p ipv6-icmp -j ACCEPT
sudo ip6tables -A FORWARD -s 2001:db8:1::/64 -m conntrack --ctstate NEW -j ACCEPT
```

The second line is important. IPv6 cannot work without its ICMP messages.

These rules only **allow**. They protect nothing until everything else is forbidden: `sudo ip6tables -P FORWARD DROP`. This matters more than with IPv4. Without NAT, each machine inside has a public address, and strangers could reach it directly. In `nftables`, a table of the family `inet` counts for both, so you write each rule only once. NAT is normally not needed with IPv6, because there are enough addresses.

**It works from outside, but not from inside.** Your router forwards port 443 of its public address to `10.0.0.20`. A computer in the **same** network opens the public address. The router sends it to `10.0.0.20`. But the server sees a neighbour and answers it **directly**. The computer waits for an answer from the public address, gets one from `10.0.0.20`, and throws it away. This is the problem of the *hairpin* (the way goes in and turns back like a hairpin). Two ways out:

- The router also changes the **sender** for connections from the own network to the server (masquerade). Then the answer comes back through the router. The forwarding rule must also be valid for the inner side.
- The DNS server gives the inner address to inner computers (*split DNS*). Then the router is not needed at all.

### nftables

nftables is the current system. One tool handles IPv4 and IPv6, rules load as one
atomic change, and sets make long lists fast. There are no built-in chains. You
create a chain and attach it to a hook.

```text
#!/usr/sbin/nft -f
flush ruleset
table inet filter {
  set admin_nets {
    type ipv4_addr
    flags interval
    elements = { 10.20.0.0/24, 192.0.2.0/24 }
  }
  chain input {
    type filter hook input priority filter; policy drop;
    iif "lo" accept
    ct state vmap { established : accept, related : accept, invalid : drop }
    ip protocol icmp icmp type echo-request limit rate 5/second accept
    icmpv6 type { echo-request, nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert } accept
    tcp dport 80 accept
    ip saddr @admin_nets tcp dport 22 accept
    limit rate 5/minute log prefix "fw-drop: "
    counter drop
  }
  chain forward { type filter hook forward priority filter; policy drop; }
}
```

| Part | Meaning |
| --- | --- |
| `flush ruleset` | Delete everything first. It removes **everything**, including rules from Docker. Leave it out on such hosts and replace only your own table |
| `table inet filter` | A box for chains. The name `filter` is free. `inet` covers IPv4 and IPv6 together, `ip` only IPv4, `ip6` only IPv6 |
| `set admin_nets` | A list with a name. `type ipv4_addr` says what is in it, and `flags interval` allows networks |
| `type filter hook input` | This chain sits at the `input` hook. Without such a line, a chain is only used when another rule jumps to it |
| `priority filter` | The order, if several chains sit at this hook. `filter` is 0, and lower numbers come first |
| `policy drop` | For all packets without a fitting rule |
| `iif "lo"` | The input interface is `lo`. `oif` is the output interface |
| `ct state vmap { ... }` | Look up the state and do what stands behind it. One line replaces three rules |
| `limit rate 5/second` | Fits only so often. What is above goes to the next rule |
| `icmpv6 type { nd-... }` | Neighbour discovery must be allowed, or IPv6 stops working |
| `tcp dport 80` | The destination port. Several: `tcp dport { 80, 443 }` |
| `ip saddr @admin_nets` | The sender is in the list. `@` means a set |
| `log prefix "fw-drop: "` | Write a line to the kernel log, and go on |
| `counter` | Count packets here. nftables counts only where you ask for it |

**NAT with nftables.** The ideas are the same as with iptables. We tested this file on a small router. `g0` is the card to the outside:

```text
table ip lab_nat {
  chain prerouting {
    type nat hook prerouting priority dstnat; policy accept;
    iifname "g0" tcp dport 443 dnat to 10.0.0.5:443
  }
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    ip saddr 10.0.0.0/24 oifname "g0" masquerade
  }
}
table inet lab_filter {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    ip daddr 10.0.0.5 tcp dport 443 ct state new accept
    ip saddr 10.0.0.0/24 oifname "g0" ct state new accept
  }
}
```

`type` says what a chain is for:

| Type | For |
| --- | --- |
| `filter` | Allow and refuse. Works at every hook |
| `nat` | Change addresses. Only the first packet of a connection comes here |
| `route` | Choose a new route after a change of the packet. Rarely needed |

The names after `priority` stand for numbers. A lower number comes first:

| Name | Number | Typical use |
| --- | --- | --- |
| `raw` | -300 | Before connection tracking, which has -200 |
| `mangle` | -150 | Change packets |
| `dstnat` | -100 | DNAT, before the filter |
| `filter` | 0 | Allow and refuse |
| `srcnat` | 100 | Masquerade, at the very end |

`iif` compares the number of the interface and is fast. `iifname` compares the name and also works when the interface is created later, such as a VPN.

`nft -c -f FILE` checks a file without loading it. On Ubuntu,
`/etc/nftables.conf` is loaded at boot when `nftables.service` is enabled.

**Work with running rules.** Each rule has a number, its **handle**. `-a` shows it, here with a shorter version of our chain:

```console
$ sudo nft -a list chain inet filter input
table inet filter {
	chain input { # handle 1
		type filter hook input priority filter; policy drop;
		iif "lo" accept # handle 3
		ct state vmap { invalid : drop, established : accept, related : accept } # handle 5
		tcp dport { 80, 443 } counter packets 0 bytes 0 accept # handle 7
		ip saddr @admin_nets tcp dport 22 accept # handle 8
		counter packets 0 bytes 0 drop # handle 9
	}
}
```

Now we want to open port 8080. `add rule` puts it at the end, and `insert rule` at the top. We tried both:

```console
$ sudo nft add rule inet filter input tcp dport 8080 accept
$ sudo nft insert rule inet filter input tcp dport 8080 accept
$ sudo nft -a list chain inet filter input
...
		tcp dport 8080 accept # handle 11
		iif "lo" accept # handle 3
...
		counter packets 0 bytes 0 drop # handle 9
		tcp dport 8080 accept # handle 10
```

The rule with handle 10 never does anything, because `drop` stands before it. So use `insert`, or name the place: `nft add rule inet filter input handle 8 tcp dport 8080 accept` puts it after handle 8.
`nft delete rule inet filter input handle 10` deletes one.

Changes like this are gone after a reboot. The better way: edit the file, check it with `-c`, and load it again. A set can be changed without touching the rules:

```bash
sudo nft add element inet filter admin_nets { 10.30.0.0/24 }
sudo nft list set inet filter admin_nets
```

**Translate old rules.** `iptables-translate` shows one rule in the new language, and `iptables-restore-translate -f rules.v4` a complete file. Read the result before you use it.

**A list that fills itself.** This rule counts new SSH connections for each address. Whoever makes more than five a minute is dropped:

```text
set blocked {
    type ipv4_addr
    flags dynamic,timeout
    timeout 10m
}
...
tcp dport 22 ct state new add @blocked { ip saddr limit rate over 5/minute } drop
```

`dynamic` allows a rule to put addresses in, and `timeout 10m` removes each one after ten minutes.

**And what goes out?** Most rules look at what comes in. Blocking outgoing traffic, too, makes life hard for a burglar: no loading of tools, no sending of your data. The difficulty: programs need mirrors and services whose addresses change all the time. Usual answers are a proxy that decides by the **name**, or a mirror of your own.

**`ip saddr` sees only IPv4**, also in a table of the family `inet`. IPv6 needs a rule of its own:

```text
ip  saddr 10.0.0.0/24        tcp dport 22 accept
ip6 saddr 2001:db8:10::/48   tcp dport 22 accept
```

**`conflicting intervals specified`.** Two ranges in one set overlap. With the line `auto-merge` in the set, nft joins them.

**Do not remember every packet.** A busy DNS server can fill the table of connections. For such traffic, you can switch the memory off. The rules must run very early, with the priority `raw`:

```text
table inet dns_fast {
    chain pre {
        type filter hook prerouting priority raw;
        udp dport 53 notrack
    }
    chain out {
        type filter hook output priority raw;
        udp sport 53 notrack
    }
}
```

From then on, `ct state established` no longer fits these packets. So allow port 53 openly.

**The trap with the service `nftables` on Ubuntu.** The file `/etc/nftables.conf` begins with `flush ruleset`, which deletes everything. After that come three empty chains that allow everything. If you use ufw and type `sudo systemctl enable --now nftables`, all rules of ufw are gone, and all ports are open. Repair it like this:

```bash
sudo systemctl disable nftables
sudo ufw disable && sudo ufw enable
sudo nft list ruleset | head      # are the rules of ufw back?
```

One computer, one firewall tool.

### Several chains on one hook

```guess
? ufw says: "allow port 8080". In another table, a rule says: "drop". Who wins?
- ufw, because it was there first
- The rule that was written last
+ The "drop"
! Imagine two guards behind each other. The first one lets you through. Then you stand in front of the second one. A "yes" is only valid for one guard. A "no" is final. This is why you must look at **all** the rules: `nft list ruleset`.
```

This rule explains many mysteries. It is why a port can be closed although your firewall says "allowed": there is a second guard behind the first one, with an own list.

Different tables can each attach a chain to the
same hook, and the packet passes them in order of priority.

- **drop** is final, at once.
- **accept** ends only that chain. A later chain on the same hook can still drop the packet.

So a packet needs an accept from every base chain. An example: ufw allows port 8080, but `/etc/nftables.conf` has its own table with `policy drop` and no rule for 8080. The port is closed, and `ufw status` looks correct.

`iptables -L` shows only the
iptables part. `nft list ruleset` shows all of it. Search in it for all lines with `hook input`: each one is a guard.

**Two virtual machines on one bridge cannot talk, since Docker is there.** Packets on a bridge normally do not pass the firewall for forwarding. The module `br_netfilter` changes this. With `net.bridge.bridge-nf-call-iptables = 1`, they go through the chain `FORWARD` as well, and Docker sets the policy of this chain to `DROP`. Allow your bridge in the chain that Docker keeps free for you:

```bash
sudo iptables -I DOCKER-USER -i br0 -o br0 -j ACCEPT
```

Or set the value to 0, if nothing on this machine needs it. (Kubernetes often needs it.) *We did not run this.*

### ufw

```story
`ufw status` says: port 5432 is closed. A scan from the internet says: open.
You check it three times. Both are right. Docker has opened a second door, **beside** the one where ufw is standing.
The guard at the front door did a perfect job. The visitors came through the garden.
```

ufw (uncomplicated firewall) is a simple front end that writes iptables rules. It handles both IPv4 and
IPv6.

```bash
sudo ufw allow OpenSSH                # first, on a remote server
sudo ufw allow 443/tcp
sudo ufw allow from 192.0.2.0/24 to any port 5432 proto tcp
sudo ufw deny from 203.0.113.7
sudo ufw show added                   # rules waiting while ufw is inactive
sudo ufw enable
```

The third rule in words: **allow** packets **from** this network **to** any address of this machine, on **port** 5432, with the **protocol** TCP.
`OpenSSH` is an application profile, a name for a port. `sudo ufw app list` shows them, and `sudo ufw app info OpenSSH` shows the port behind it.

```console
$ sudo ufw status verbose
Status: active
Logging: on (low)
Default: deny (incoming), allow (outgoing), disabled (routed)
New profiles: skip

To                         Action      From
--                         ------      ----
22/tcp (OpenSSH)           ALLOW IN    Anywhere
443/tcp                    ALLOW IN    Anywhere
5432/tcp                   ALLOW IN    192.0.2.0/24
Anywhere                   DENY IN     203.0.113.7
22/tcp (OpenSSH (v6))      ALLOW IN    Anywhere (v6)
443/tcp (v6)               ALLOW IN    Anywhere (v6)
```

| Part | Meaning |
| --- | --- |
| `Logging: on (low)` | Refused packets are logged, but not all of them |
| `Default:` | What happens without a rule: incoming no, outgoing yes. `routed` is traffic **through** this machine |
| `New profiles: skip` | When a package brings a new application profile, do nothing |
| `To` | The port on this machine |
| `Action` | `ALLOW`, `DENY` (silent), `REJECT` (with an answer), `LIMIT`. `IN` or `OUT` is the direction |
| `From` | The sender. `(v6)` is the same rule for IPv6 |

**There is a mistake in this example.** We wanted to block 203.0.113.7. But the first fitting rule wins, and `22/tcp ALLOW Anywhere` stands above. So this address can still use SSH and HTTPS. A refusal must go to the top:

```bash
sudo ufw delete deny from 203.0.113.7
sudo ufw insert 1 deny from 203.0.113.7
```

`sudo ufw status numbered` shows the numbers, and `sudo ufw delete 2` deletes by number. After a delete, all following numbers change, so list them again before the next one.

`sudo ufw limit OpenSSH` refuses an address after 6 new connections in 30 seconds. Rules
that ufw cannot express go into `/etc/ufw/before.rules`. This file has the format of `iptables-save`. A line of your own goes **above** the line `COMMIT` at the end, for example `-A ufw-before-input -p tcp --dport 8443 -m connlimit --connlimit-above 20 -j DROP` (at most 20 connections from one address). Make a copy of the file first, then run `sudo ufw reload`. If the file has a mistake, the reload fails and says so. By default ufw accepts replies, ping, and everything on `lo`.

**Read a refused packet:**

```console
$ sudo journalctl -k -g "UFW BLOCK" -n 1 -o cat
[UFW BLOCK] IN=v1 OUT= MAC=b6:e9:b2:8f:9b:d4:62:77:c7:cd:6f:99:08:00 SRC=10.77.0.2 DST=10.77.0.1 LEN=60 TOS=0x00 PREC=0x00 TTL=64 ID=41733 DF PROTO=TCP SPT=43402 DPT=9999 WINDOW=64240 RES=0x00 SYN URGP=0
```

| Field | Meaning |
| --- | --- |
| `IN=v1`, `OUT=` | It came in on `v1`. An empty `OUT` means that it was for this machine. If both are filled, it was on its way **through** |
| `MAC=` | Receiver, sender (6 bytes each), and the type `08:00` for IPv4 |
| **`SRC`, `DST`** | Sender and receiver |
| **`PROTO`, `SPT`, `DPT`** | Protocol, source port, destination port |
| `SYN` | A new connection |
| `LEN`, `TTL`, `ID`, `WINDOW` ... | Other fields of the packet. Rarely needed here |

So: "10.77.0.2 wanted to open port 9999, and we refused." This format is the same for `LOG` of iptables and `log` of nftables.

**Docker and ufw:** Docker's published ports are translated and then forwarded, so
they never reach ufw's input rules. Publish on `127.0.0.1:5432:5432` when only the
host needs the port, or put restrictions in Docker's `DOCKER-USER` chain. Docker looks into this chain first and never changes it. This rule lets only one network reach the published port 5432:

```bash
sudo iptables -I DOCKER-USER -i ens3 -p tcp -m conntrack --ctorigdstport 5432 ! -s 192.0.2.0/24 -j DROP
```

Read it from the left: what comes in on `ens3`, was sent **originally** to port 5432, and does **not** come from 192.0.2.0/24, is dropped. Why not simply `--dport 5432`? Docker's DNAT has already changed the packet at this point. With `-p 5432:80`, the port is now 80. `--ctorigdstport` asks the connection table for the port that the client used. (We checked that this rule loads, but we did not test it with Docker.) Like all iptables rules, it is gone after a reboot, so load it from a script or a systemd service.

**Traffic that only passes through** (this machine is a router) is refused by ufw by default. Allow one way:

```bash
sudo ufw route allow in on eth1 out on eth0
```

The default is `DEFAULT_FORWARD_POLICY` in `/etc/default/ufw`.

**TCP, UDP, or both?** `sudo ufw allow 53` opens the port for TCP **and** UDP. `sudo ufw allow 53/udp` opens it only for UDP.

**Many ports at once.** A range is written with a colon, and here the protocol is a must:

```console
$ sudo ufw allow 6000:6010
ERROR: Must specify 'tcp' or 'udp' with multiple ports
$ sudo ufw allow 6000:6010/tcp
```

**`disable` or `reset`?** `sudo ufw disable` switches the firewall off and keeps all rules. After `sudo ufw enable`, they are back. `sudo ufw reset` also **deletes** the rules. It saves a copy in `/etc/ufw` first.

### firewalld on Red Hat systems

Red Hat, Fedora and their relatives use **firewalld**. Its idea is the **zone**: each interface belongs to a zone such as `public`, `internal` or `trusted`, and each zone has its own list of allowed services.

```bash
sudo firewall-cmd --state
sudo firewall-cmd --get-active-zones
sudo firewall-cmd --list-all                              # the rules of the default zone
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --permanent --add-port=8080/tcp
sudo firewall-cmd --reload
```

**The trap is `--permanent`.** Without it, a change works now and is gone after a reload. With it, the change is saved but does **not** work until `--reload`. *(These commands come from the manual. They were not tested here.)*

There is also the opposite way: try rules without `--permanent`, and when all is well, save everything that works now with `sudo firewall-cmd --runtime-to-permanent`. This is safer over SSH, because a mistake is gone after `--reload` or a restart.

All these commands change the **default** zone. If your network card is in another one, nothing seems to happen. Look at `--get-active-zones`, and name the zone: `sudo firewall-cmd --permanent --zone=internal --add-service=https`.

**Service or port?** `--add-port=8080/tcp` only opens a number. `--add-service=http` opens everything that belongs to a service, because its description lists the ports. See them with `firewall-cmd --get-services` and `firewall-cmd --info-service=http`. Use a port only if there is no description.

**Only from one network.** SSH should be open for `10.20.0.0/16` and for nobody else. First take the general permission away, then add a precise one:

```bash
sudo firewall-cmd --permanent --zone=public --add-rich-rule='rule family="ipv4" source address="10.20.0.0/16" service name="ssh" accept'
sudo firewall-cmd --permanent --zone=public --remove-service=ssh
sudo firewall-cmd --reload
```

A **rich rule** is a rule as a sentence: for this family, from this source, this service, accept. Are you yourself in this network? If not, you have just locked yourself out.

**Put something into another zone:**

| Task | Command |
| --- | --- |
| A card | `sudo firewall-cmd --permanent --zone=internal --change-interface=eth1` |
| The same with NetworkManager | `sudo nmcli connection modify NAME connection.zone internal` |
| A whole network | `sudo firewall-cmd --permanent --zone=internal --add-source=10.30.0.0/16` |

If both fit, the **source** wins over the card. After `--permanent`, always `--reload`. *We did not run firewalld.*

**Zones that are already there:**

| Zone | What happens to something that is not allowed? |
| --- | --- |
| `drop` | It disappears without an answer |
| `block` | It is refused with an answer |
| `public` | Refused. Only the services in the list are open. This is the default zone |
| `trusted` | Nothing is refused. **Everything** is open |

**Open for half an hour.** `sudo firewall-cmd --add-port=8443/tcp --timeout=30m` closes the port by itself. This does not work together with `--permanent`, and that makes sense: something cannot be for ever and for 30 minutes.

**A service of your own.** Your program needs two ports. Give them one name:

```bash
sudo firewall-cmd --permanent --new-service=myapp
sudo firewall-cmd --permanent --service=myapp --add-port=8443/tcp --add-port=8444/udp
sudo firewall-cmd --permanent --add-service=myapp
sudo firewall-cmd --reload
```

The first two lines describe the service. Only the third one opens it.

**Send one port to another.** Visitors come to 80, and your program listens on 8080:

```bash
sudo firewall-cmd --permanent --zone=public \
  --add-forward-port=port=80:proto=tcp:toport=8080
sudo firewall-cmd --reload
```

You need not open 8080 itself. `:toaddr=10.0.0.20` at the end sends it to another machine. Its answers must come back **through this machine**. If this machine is not its gateway, also run `sudo firewall-cmd --permanent --zone=public --add-masquerade`. Then the other machine sees only the address of the firewall as the sender.

| Command | What it does |
| --- | --- |
| `--panic-on`, `--panic-off` | **Everything** is blocked at once, in both directions, also your SSH. Only for an emergency, and at the console |
| `--reload` | Read the rules again. Open connections stay |
| `--complete-reload` | Also load the kernel modules again. Open connections break. Never as a routine |

**Write some packets into the log** with a rich rule. `limit` prevents a flood:

```bash
sudo firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.0.0.0/8" service name="ssh" log prefix="ssh-int " level="info" limit value="3/m" accept'
sudo firewall-cmd --reload
```

`accept` also **opens** SSH for this network. `limit` counts only for the log, not for the connections.

*We did not run the commands of this part.*

### Which tool should I use?

| Situation | Choice |
| --- | --- |
| One server, simple rules | ufw |
| Router, many rules, sets, IPv6 | nftables |
| Existing scripts, Docker and older Kubernetes nodes | You must be able to read iptables |

Use one tool to write rules on a host, and `nft list ruleset` to check the result.

### Save rules, and do not lock yourself out

```scene
title The way back that opens by itself
y person 0,0.7 "You" "far away"
s server 55,0.7 "beans"
t clock 100,0 "Alarm in 5 min" "old rules back"
step First, you set an alarm on beans: "In five minutes, bring the old rules back." | y>s>t "set the alarm" orange | hi t
step Then you load the new rules. | y>s "new rules" blue | hi s
step Your window freezes? Drink a coffee. After five minutes, the old rules are back. | t>s "old rules" green | hi t,s
step Everything works? Then switch the alarm off. **Only now** is the change finished. | y>s>t "cancel" green | hi y
```

iptables rules live in memory and are gone after a reboot. The package `iptables-persistent` loads them at boot, from exactly two files:

```bash
sudo apt install iptables-persistent
sudo iptables-save  | sudo tee /etc/iptables/rules.v4 >/dev/null     # IPv4
sudo ip6tables-save | sudo tee /etc/iptables/rules.v6 >/dev/null     # IPv6
```

`sudo netfilter-persistent save` writes both files too. Restart the machine once and look at `sudo iptables -S`. Only this proves it. To load a file by hand, use `sudo iptables-restore FILE`.

Why `tee` and not `>`? Your shell opens the file behind `>`, and it is not root. See [the shell page](/linux/01-shell/).

**For nftables,** the file is `/etc/nftables.conf`, and `sudo systemctl enable nftables` loads it at boot. Write this file by hand, as in the example above, and keep it in Git. That is better than a copy of the running rules. If you want the copy:

```bash
(echo 'flush ruleset'; sudo nft list ruleset) | sudo tee /etc/nftables.conf >/dev/null
```

The line `flush ruleset` must be at the top. Without it, each loading **adds** all rules again.

:::caution[With Docker or ufw]
Then the list also contains **their** rules, and they do not belong into your file. Save only your own table, and replace only this one. Start the file with these two lines, and then your table:

```text
table inet filter
delete table inet filter
```

The first line creates the table if it does not exist, so that `delete` never fails.
:::

**Before you change a remote firewall, prepare the way back.** Save the rules that work now, and let the machine load them again by itself in 5 minutes:

```bash
# if you use iptables (also with ufw or Docker)
sudo iptables-save | sudo tee /root/fw-old.v4 >/dev/null
sudo systemd-run --on-active=5min --unit=fw-rollback iptables-restore /root/fw-old.v4

# if you use only nftables
(echo 'flush ruleset'; sudo nft list ruleset) | sudo tee /root/fw-old.nft >/dev/null
sudo systemd-run --on-active=5min --unit=fw-rollback nft -f /root/fw-old.nft
```

1. The old rules come back in 5 minutes, whatever happens.
2. Load the new rules, and test with a **new** login. An old session proves nothing, because it is already established.
3. If it works, cancel the rollback: `sudo systemctl stop fw-rollback.timer`.

If you locked yourself out, wait 5 minutes and log in again. In old guides, the rollback is `nft flush ruleset`. Do not use it: it leaves the server without any firewall, and it also deletes the rules of Docker, so that all containers lose their network.

**Entries that expire.** An nftables set with `flags timeout` forgets an address after a time. You need the set, and a rule that uses it, near the top of the chain:

```text
table inet filter {
  set blocked {
    type ipv4_addr
    flags timeout
  }
  chain input {
    type filter hook input priority filter; policy accept;
    ip saddr @blocked drop
  }
}
```

```console
$ sudo nft add element inet filter blocked '{ 203.0.113.2 timeout 1h }'
$ sudo nft list set inet filter blocked
table inet filter {
	set blocked {
		type ipv4_addr
		flags timeout
		elements = { 203.0.113.2 timeout 1h expires 59m59s405ms }
	}
}
```

After an hour, the address is gone without any work. `expires` shows the time that is left. The quotes keep the shell away from the braces. They are never wrong here.

**The connection table can be full.** The kernel remembers every connection, up to
`net.netfilter.nf_conntrack_max`. When it is full, new connections are dropped, and `dmesg` says
`nf_conntrack: table full, dropping packet`. Compare it with `net.netfilter.nf_conntrack_count`. Both exist only after a rule has
used connection tracking.

What to do when it is full:

1. **Find out who fills it.** `sudo apt install conntrack`, then count the entries for each sender. The first `src=` in each line is the one who opened the connection:

   ```bash
   sudo conntrack -L 2>/dev/null | awk '{ for (i=1;i<=NF;i++) if ($i ~ /^src=/) { print $i; break } }' | sort | uniq -c | sort -rn | head
   ```

   One address with thousands of entries is an attack, or a program that opens a new connection for every request.
2. **Raise the limit,** if the traffic is real: `sudo sysctl -w net.netfilter.nf_conntrack_max=262144`. To keep it, write the line into a file in `/etc/sysctl.d/`. Each entry needs about 300 bytes of memory.

**Remove one rule or table.** `iptables -D INPUT 2` deletes rule 2, as numbered by
`--line-numbers`. `nft delete table inet NAME` removes a whole nftables table.

**Never write names into the rules.** `-s office.example.com` is looked up only **once**, when the rule is loaded. Later changes are not seen. And at the start of the machine there may be no name server yet. Then this one line fails, and `iptables-restore` loads the whole table **or nothing**. The machine stands there without rules. Write addresses.

**First the firewall, then the network.** The units of the firewall have `Before=network-pre.target`. So the rules are ready before the first card is switched on, and there is no open second in between. Keep this if you write your own unit.

**Read the output of `iptables-save`:**

```text
*filter
:INPUT DROP [12:840]
:FORWARD ACCEPT [0:0]
-A INPUT -i lo -j ACCEPT
COMMIT
```

| Line | Meaning |
| --- | --- |
| `*filter` | A table begins |
| `:INPUT DROP [12:840]` | A chain, its policy, and two counters: 12 packets with 840 bytes met the policy |
| `-A ...` | A rule, as you would type it after `iptables` |
| `COMMIT` | The end of the table. Only now is it switched on, all at once |

An own chain has a `-` in the place of the policy.

## Worked example

**Problem:** port 8080 on a server times out from a client. Is it the firewall?

1. Does the packet arrive? On the server: `tcpdump -nn -i any tcp port 8080`. A repeated SYN without a reply means yes, and that the server drops it or has no route back.
2. Does something listen? `ss -tlnp 'sport = :8080'`. A missing service gives a refusal and not a timeout, so a drop is likely.
3. Which rule? Compare the counters before and after one attempt: `nft list ruleset | grep counter`, or `iptables -L INPUT -nv`.
4. When counters are not enough, trace the packet. Insert a rule that marks it, then watch:

   ```bash
   sudo nft insert rule inet filter input ip saddr 10.20.0.2 meta nftrace set 1
   sudo nft monitor trace
   ```

   ```console
   trace id 45ba9a5f inet filter input rule meta nftrace set 1 ip saddr 10.20.0.2 (verdict continue)
   trace id 45ba9a5f inet filter input rule limit rate 5/minute burst 5 packets log prefix "fw-drop: " (verdict continue)
   trace id 45ba9a5f inet filter input rule counter packets 3 bytes 180 drop (verdict drop)
   ```

   Each line names the table, chain and rule that the packet meets, and the final verdict. The names `inet filter input` must fit your own table.

   **Is the trace empty?** Then the packet died **before** it came to this rule: in another chain, or at an earlier hook. So mark it at the very first place. This small table has a very low priority, so it comes before all others:

   ```text
   table inet lab_trace {
     chain first {
       type filter hook prerouting priority -350; policy accept;
       ip saddr 10.20.0.2 meta nftrace set 1
     }
   }
   ```

   Load it with `sudo nft -f FILE` and watch with `sudo nft monitor trace`. In our test, the second-last step of the packet was `inet lab_trace first policy accept`, and the last one `inet filter input rule ip saddr @blocked drop (verdict drop)`. If you still see nothing, the packet does not arrive at this machine at all.
5. Remove the trace again: `sudo nft delete table inet lab_trace`. For a single rule, `nft -a list chain inet filter input` prints handles, then `nft delete rule inet filter input handle N`.

## Demo lab

Files are in
[`labs/linux/13-firewalls`](https://github.com/prasaisushant/learn/tree/main/labs/linux/13-firewalls).
It uses two namespaces, so your own firewall stays untouched.

1. `sudo ./setup.sh`, then define `C="sudo ip netns exec client"` and `S="sudo ip netns exec server"`.
2. `$C curl -s http://10.20.0.1/`. Expected: `hello through the firewall`.
3. Enter the seven iptables commands above, each with `$S` in front.
4. Port 80 still works. `$C curl -m 3 http://10.20.0.1:8080/`. Expected: a timeout.
5. Append a reject rule and try again: `$S iptables -A INPUT -p tcp -j REJECT --reject-with tcp-reset`. Expected: an immediate failure.
6. `$S nft list ruleset`. Expected: your iptables rules in nft syntax, which proves that both use one engine.
7. Clear them: `$S nft flush ruleset`. Load the nftables example with `$S nft -f FILE`, and repeat the tests.
8. `sudo ./teardown.sh`.

## Exercises

**Recall**

1. Which hook sees traffic for a container on a bridge network?
2. What is the difference between DROP and REJECT?
3. Which packets have the state `related`?

**Apply**

4. Allow SSH only from `192.0.2.0/24`, in iptables, nftables and ufw.
5. Save iptables rules and restore them.
6. Add an address to a running nftables set for one hour.

**Troubleshoot**

7. The server can be reached, but it cannot download updates. What is missing?
8. `iptables -L` is empty, but traffic is blocked. Where do you look?
9. You added an ACCEPT rule with `-A`, and it has no effect. Why?

**Design**

10. How do you change the firewall of a remote server without locking yourself out?
11. Write the policy for a server that has a public web service, private SSH and monitoring from one host.
12. Host firewall, cloud security group, or both?

<details>
<summary>Solutions</summary>

1. forward
2. DROP is silent. REJECT sends an ICMP error, or a TCP reset with `--reject-with tcp-reset`.
3. New flows tied to an existing one, for example ICMP "destination unreachable" for a connection you made.
4. `iptables -A INPUT -s 192.0.2.0/24 -p tcp --dport 22 -j ACCEPT`; `ip saddr 192.0.2.0/24 tcp dport 22 accept`; `ufw allow from 192.0.2.0/24 to any port 22 proto tcp`. Each needs a default that drops the rest.
5. `sudo iptables-save | sudo tee /etc/iptables/rules.v4`, and `sudo iptables-restore /etc/iptables/rules.v4`. The `iptables-persistent` package loads this file at boot, and `rules.v6` for IPv6.
6. The set needs `flags timeout`, and a rule `ip saddr @blocked drop` must use it. Then `nft add element inet filter blocked '{ 203.0.113.7 timeout 1h }'`.
7. The rule that accepts established and related traffic. Replies are dropped.
8. `nft list ruleset`, for other tables, and `ip6tables -S`. A cloud firewall is another place.
9. An earlier rule already decided. Insert it higher with `-I INPUT N`.
10. Keep a session open, save the rules that work, and schedule a rollback that loads them again (`systemd-run --on-active=5min ... iptables-restore /root/fw-old.v4`), load the rules atomically, test with a new login, then cancel the rollback.
11. Input drop, with accept for loopback, established and related, 80 and 443 from anywhere, 22 from the admin network, the port of the monitoring agent from the monitoring host, and ICMP with a limit. Log drops at a limited rate.
12. Both. The cloud rule stops traffic before it reaches the host. The host rule still protects against neighbours and mistakes in the cloud configuration.

</details>

### More practice: read the output

1. In `iptables -L -n -v`, the policy line says `policy DROP 5120 packets`, and the number grows while a user tests. What do you know?
2. The log shows `IN=eth0 OUT=docker0 ... DPT=80`. In which chain was the packet?

<details>
<summary>Solutions</summary>

1. The packets arrive, but no rule fits. Add a rule, or find out why the existing one does not fit: interface, source or port.
2. In `forward`, because both interfaces are filled. A rule in `INPUT` cannot help.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "The client can ping 10.20.0.1, but
`http://10.20.0.1/` doesn't open. I checked: there is an ACCEPT rule for port 80."

Fix it with the smallest change. There are two causes.

<details>
<summary>Solution</summary>

1. `iptables -L INPUT -n -v --line-numbers` in the server namespace shows the ACCEPT for port 80 as rule 3. Rule 2 rejects all TCP from 10.20.0.0/24 first, and its counter rises. Delete it: `iptables -D INPUT 2`.
2. The error changes from an immediate failure to a timeout, so another rule drops now. `nft list ruleset` shows a table `inet guard` with a chain on the same hook and `tcp dport 80 counter drop`. `iptables -L` never showed it. Remove it: `nft delete table inet guard`.

The changed error message was the hint: first a reset, then silence.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is netfilter?
- A program like ufw
+ The part of the kernel that filters packets
- A list of blocked addresses
! iptables, nftables and ufw are tools that give it rules.

? Several rules in an iptables chain match a packet. Which one decides?
+ The first with a final target
- The last
- The strictest
! `ACCEPT`, `DROP` and `REJECT` end the search in this chain.

? Why is the rule for `ESTABLISHED,RELATED` near the top?
- It blocks attackers first
+ Replies pass, and most packets match early
- It must be first or it is ignored
! Most packets belong to connections that already exist.

? On which hook does DNAT change incoming packets?
+ prerouting
- input
- postrouting
! The new destination must be known before the routing decision.

? One nftables chain (priority 0) accepts a packet, and a later chain on the same hook (priority 10) drops it. What happens?
- It is accepted
+ It is dropped
! An accept ends only its own chain. A drop is final.

? Type the command that shows all nftables rules in the kernel.
= nft list ruleset
! It includes rules from Docker, ufw and iptables-nft.

? Does `iptables` filter IPv6?
- Yes
+ No
! Use `ip6tables`, or nftables with the family `inet`.

? What do you do before `ufw enable` on a remote server?
- Reboot
+ Allow SSH
- Delete all iptables rules
! Otherwise you may lock yourself out.

? ufw blocks port 8080, but a Docker container is reachable on it. Why?
- ufw does not know TCP
- Docker stops ufw
+ The packets are forwarded and do not pass the input chain
! ufw's normal rules protect the input chain. Publish the port on `127.0.0.1` instead.

? What does `nft -c -f rules.nft` do?
- Clears all rules and loads the file
+ Checks the file and changes nothing
- Compresses the file
! `-c` means check.
```

## Common mistakes

- **Setting the DROP policy before the SSH rule.**
- **Blocking all ICMP.** It breaks IPv6 completely. It also breaks **path MTU discovery**: when a packet is too large for a router on the way, the router says so with an ICMP message, and the sender makes smaller packets. Without the message, large transfers hang.
- **Forgetting IPv6.**
- **Rules that exist only in memory.** Test a reboot.
- **Mixing tools on one host** without looking at the full rule set.

## In production

- **Containers:** Docker manages its own NAT and filter rules. Restart Docker after you flush them.
- **Kubernetes:** kube-proxy writes iptables or nftables rules for Services, depending on its mode, and some network plugins replace it with eBPF. NetworkPolicies are enforced by the plugin. Do not edit these rules by hand.
- **Cloud:** security groups are stateful. AWS network ACLs are not, so they need rules for return traffic too.

## Oral questions

1. *Follow a packet to a published container port.* Strong answer: prerouting, DNAT, routing decision, forward, bridge, and the translated reply. ([Address translation](#address-translation-nat))
2. *iptables or nftables: what is the difference?* Strong answer: one kernel engine today, `iptables-nft`, atomic loads, sets, `inet` family. ([nftables](#nftables))
3. *A port times out. Prove whether the firewall does it.* Strong answer: capture, listener, counters, trace, return path. ([Worked example](#worked-example))
4. *What does stateful mean?* Strong answer: conntrack, states, return traffic, and the limit of the table (`nf_conntrack_max`). ([Stateful filtering](#stateful-filtering))
5. *How do you roll out firewall changes to many servers?* Strong answer: version control, syntax check, small batches, automatic rollback, monitoring. ([Do not lock yourself out](#save-rules-and-do-not-lock-yourself-out))

## Cheat sheet

| Task | Command |
| --- | --- |
| Everything in the kernel | `sudo nft list ruleset` |
| iptables with counters | `sudo iptables -L -n -v --line-numbers` |
| iptables as commands | `sudo iptables -S` |
| NAT rules | `sudo iptables -t nat -S` |
| Check an nft file | `sudo nft -c -f FILE` |
| Trace packets | `sudo nft monitor trace` |
| ufw rules | `sudo ufw status numbered` |
| Switch ufw off, keep the rules | `sudo ufw disable` |
| Reset ufw, delete all rules | `sudo ufw reset` |

Order for an input chain: loopback, established and related, invalid, ICMP, services, log, drop.

## Primary sources

- [nftables wiki](https://wiki.nftables.org/wiki-nftables/index.php/Main_Page): hooks, priorities, verdicts, tracing
- [netfilter.org documentation](https://www.netfilter.org/documentation/)
- `man 8 nft`, `man 8 iptables`, `man 8 iptables-extensions`, `man 8 ufw`
- [Docker: packet filtering and firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
- [Kubernetes: virtual IPs and service proxies](https://kubernetes.io/docs/reference/networking/virtual-ips/)

```next
You never change a firewall again without a way back, and you know that one "no" is worth more than ten "yes".
The rights are right. The firewall is open. The owner is right. You are even root. And Linux says: `Permission denied`. Is there somebody on this machine who is **more powerful than root**?
/linux/14-mandatory-access/ | SELinux and AppArmor
```
