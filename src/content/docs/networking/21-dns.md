---
title: DNS
description: How names become addresses, the tree of name servers, resolvers and caches, record types, dig line by line, and finding faults.
sidebar:
  label: DNS
  order: 20
---

*Tested on Ubuntu 26.04.1 LTS with BIND 9.20.24 (dig, named) and unbound 1.24.2. The parts "On Cisco devices" and "On Windows" come from the documentation of the makers. We did not run them.*

```story
"The internet is broken," says Mira for the third time this month. You do not even stand up. "Type 1.1.1.1 into the browser," you say. A page appears.
"So it is **not** broken?" No. Only the phone book is. In companies, there is a saying about this: "It cannot be DNS. There is no way that it is DNS. It was DNS."
```

```guess
? There are hundreds of millions of names on the internet. Where is the list with all of them?
- On a very large computer in the USA
- In your router
+ Nowhere. Nobody has the whole list
! Everybody has only a small part, and knows whom to ask for the rest. You will see how three questions are enough to find any name in the world.
```

## The basics first

### Read a name from right to left

We read `www.shop.com` from left to right. The computer reads it **from right to left**, like a postal address: first the country, then the city, then the person.

```boxes
title A name has parts, separated by dots. The most important one is on the right
row
seg www | the server | blue
seg shop | the owner | green
seg com | the big family | orange
seg . | the root (invisible) | gray | 0.6
```

At the very end stands an invisible dot. It is the beginning of everything, the **root**.

### Three questions find every name

Your laptop does not search itself. It asks one helper, the **resolver**. At home, your provider usually has one. The resolver does the running:

```scene
title How the resolver finds www.shop.com
l laptop 0,0.9 "Laptop"
r person 38,0.9 "Resolver" "the helper"
a book 95,0 "Root" "knows .com"
b book 95,1 ".com" "knows shop.com"
c book 95,2 "shop.com" "knows www"
l -- r
r -- a
r -- b
r -- c
step The laptop asks the helper: "Number of www.shop.com?" | l>r "www.shop.com?" | hi r
step The helper asks the **root**. "I do not know it. But I know who is responsible for **.com**." | r>a orange ; a>r "ask .com" green | hi a
step It asks **.com**. "I do not know it. But I know who is responsible for **shop.com**." | r>b orange ; b>r "ask shop.com" green | hi b
step It asks **shop.com**. "Yes! www is 203.0.113.10." | r>c orange ; c>r "203.0.113.10" green | hi c
step The helper gives the answer to the laptop **and writes it down** for the next one who asks. | r>l "203.0.113.10" green | hi r
```

So nobody needs to know everything. Each one knows only the **next** one. Do you recognise it? The routers with their signs work in the same way.

### The note and its date: TTL

The helper keeps the answer on a note, so that it does not have to run again. This is the **cache**. On each note is written how long it is valid, for example 300 seconds. This time is called **TTL**, time to live. (Careful: the counter in a packet has the same three letters. That one counts routers. This one counts seconds.)

This explains a riddle that everybody meets once: you change the address of your website, and **some** people still see the old page for hours. They have an old note. Nothing is broken. You must wait until the note is too old.

```guess
? You will move your website to a new server on Friday. What do you do on Wednesday?
- Nothing, DNS is fast
+ Make the TTL very short, for example 60 seconds
- Switch off the old server
! Then on Friday, all notes in the world are at most one minute old. A small preparation that makes a move silent.
```

### Different kinds of entries

The book has different kinds of lines. These are enough for the beginning:

| Kind | Says | Example |
| --- | --- | --- |
| **A** | name to IPv4 address | `www` is `203.0.113.10` |
| **AAAA** | name to IPv6 address | `www` is `2001:db8::10` |
| **CNAME** | "see over there": another name | `shop` is the same as `www` |
| **MX** | who takes the **mail** | mail for shop.com goes to `mail` |
| **TXT** | any text, often as a proof | "this domain belongs to me" |

### Ask yourself

`dig` is the tool for questions to the phone book. With `+short`, it gives only the answer:

```bash
dig +short www.example.com
```

If you get numbers, the phone book works. If there is nothing or an error, you have found the problem.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [NAT](/networking/23-nat/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

There is a poem that every administrator knows:

> It's not DNS. There's no way it's DNS. It was DNS.

Every web page, every mail, every app starts with a question to DNS. If DNS is slow, everything is slow. If DNS is wrong, you land at the wrong computer. If DNS is dead, "the internet is broken", although every line and every server works.

## Objectives

After this page you can:

- explain the way of a question from the program to the authoritative server
- tell a recursive resolver from an authoritative server
- name and read the record types: A, AAAA, CNAME, MX, TXT, NS, SOA, PTR, SRV, CAA
- read every line of `dig`, and follow a name with `dig +trace`
- explain TTL and caching, and plan a move without interruption
- tell NXDOMAIN, SERVFAIL, REFUSED and a timeout apart

## Prerequisites

- [TCP and UDP](/networking/18-tcp-and-udp/)
- [DHCP](/networking/20-dhcp/)

## Mental model

You want to visit "the shoe shop in Example Street, Springfield". You do not know the address. You ask your **secretary** (the **resolver**). The secretary does not know it either, but she knows whom to ask:

1. The **world office** (root): "Who is responsible for the country?" "Ask the country office over there."
2. The **country office** (TLD, for example `.com`): "Who is responsible for shop.com?" "Ask their own reception."
3. The **reception** of the company (authoritative server): "Where is www?" "10.0.0.80."

The secretary tells you the answer **and writes it on a note**, with a date until when it is valid (**TTL**). If somebody asks again, she reads from the note.

```mermaid
flowchart LR
  client["client<br/>program"] -->|"1: www.shop.example?"| res["resolver<br/>10.0.0.53<br/>+ cache"]
  res -->|"2"| root["root<br/>10.0.0.1"]
  res -->|"3"| tld["example.<br/>10.0.0.2"]
  res -->|"4"| ns1["shop.example.<br/>ns1 10.0.0.3<br/>ns2 10.0.0.4"]
  res -->|"5: 10.0.0.80"| client
```

This is exactly our lab: a small internet with its own root.

## In depth

### The tree of names

A name is read **from right to left**. Every dot is one level deeper:

```text
www  .  shop  .  example  .
 |       |         |      |
host   domain     TLD    root (the empty name at the end)
```

- The **root**: the last dot, usually not written. 13 names (`a.root-servers.net` to `m`), but more than 1500 places in the world, because of [anycast](/networking/17-bgp/#anycast).
- **TLD** (top-level domain): `.com`, `.org` (generic), `.de`, `.np` (countries).
- **Domain:** what you buy at a **registrar**, for example `shop.example`.
- **Subdomain, host:** what you create yourself, as many as you want.
- **FQDN** (fully qualified domain name): the complete name, `www.shop.example.` with the dot at the end. **With** the dot, it is final. **Without** it, some programs add your own domain and try `www.shop.example.corp.example`.

**Three companies stand behind one name,** and people mix them up all the time:

| Who | Does what | Like |
| --- | --- | --- |
| **Registry** | Runs one top-level domain, for example `.com`, with its database and its name servers | The land registry of the city |
| **Registrar** | Sells you the name, renews it, and tells the registry which name servers you have (NS and DS entries) | The agent who sells the house |
| **DNS provider** | Runs the name servers with your records | The receptionist who tells everybody the room |

One company can be both registrar and DNS provider. But when something breaks, you must know which **role** is broken.

The responsibility for a part of the tree is a **zone**. The owner of `example.` does not know your hosts. He only knows: "For shop.example, ask ns1 and ns2." This passing on is called **delegation**.

Names may contain letters, digits and `-`. Upper and lower case make no difference. At most 63 characters between two dots, 253 in total.

### Two completely different kinds of DNS servers

```cards
person | The resolver runs | It knows nothing itself. It asks others for you and keeps notes. Examples: `1.1.1.1`, `8.8.8.8`, or the one of your provider.
book | The authoritative server knows | It has the **original** for a few names, for example for shop.com. It never runs. It only answers for its own names.
```

| | **Recursive resolver** | **Authoritative server** |
| --- | --- | --- |
| Is like | The secretary | The reception of the company |
| Knows | Nothing itself, but it can ask and remember | Only its own zones, from a file or database |
| Is asked by | Your computers | Resolvers of the whole world |
| Examples | Your router, 1.1.1.1, 8.8.8.8, 9.9.9.9, unbound | ns1.shop.example, Route 53, Cloudflare DNS, BIND |
| Flag in the answer | `ra` (recursion available) | `aa` (authoritative answer) |
| Whom may it answer? | Only your own network! | Everybody |

**In a company,** the PCs ask **only** the internal DNS servers. These know the internal names. For everything else, they ask a resolver outside: this one is called their **forwarder**. Never write 8.8.8.8 as a second server on a company PC "for safety". The PC would sometimes ask it for internal names, and get the answer "does not exist".

Your question to the resolver is **recursive**: "Find it completely. I want only the end result." The questions of the resolver to the others are **iterative**: "Tell me what you know, or who knows more."

An **open resolver** that answers the whole internet is dangerous: attackers send small questions with a false source address, and big answers hit the victim (**DNS amplification**).

### The way on your own computer

Before the network is asked at all, the program goes through these places:

1. The **cache of the program** (browsers have their own).
2. The file **`/etc/hosts`** (Windows: `C:\Windows\System32\drivers\etc\hosts`): fixed names. An old line here causes strange faults. **Malware uses this file, too:** a line for your bank with a false address leads you to a false page, on this one computer. If only **one** name goes to the wrong place, look here first. (macOS also uses `/etc/hosts`.)
3. The **stub resolver** of the system. On Ubuntu, systemd-resolved on 127.0.0.53, with its own cache.
4. The **DNS server from DHCP**.

The order stands in `/etc/nsswitch.conf`, the server in `/etc/resolv.conf`:

```text
nameserver 10.9.0.53
nameserver 10.9.0.54
search corp.example
```

On Ubuntu, `/etc/resolv.conf` is a link to a file that the service systemd-resolved writes. **What you type there is lost.** Set the server in Netplan ([example](/networking/03-ipv4-addresses/#look-and-set-linux)), in NetworkManager, or in `/etc/systemd/resolved.conf`. The real servers are shown by `resolvectl status`.

**Do not name your network `.local`.** These names belong to **mDNS**, the search without a server in the own network. In `/etc/nsswitch.conf` often stands `mdns4_minimal [NOTFOUND=return]` before `dns`. It means: ask `.local` names by mDNS, and if nothing comes, stop. So `dig` finds the server, but `ping` does not.

The second server is asked only if the first gives **no answer** (after 5 seconds), not if it answers "does not exist". `search`: this is added to short names. `ping mon` tries `mon.corp.example`.

**Important for searching faults:** `dig` asks the server **directly** and ignores `/etc/hosts`. The program does not. Test the way of the program with `getent hosts www.shop.example`. Another difference: `dig web1` asks exactly for `web1`, and does not add the search domain from `resolv.conf`. Use the full name, or `dig +search web1`. `ping web1` adds it.

**The same trap on Windows:** `nslookup` asks the DNS server directly. It ignores the **cache** of Windows and the **hosts file**. `ping` and the browser use both. So `nslookup` may already show the new address while `ping` still goes to the old one. The cure: `ipconfig /flushdns`, and a look into the hosts file. The Windows command that works like the programs is `Resolve-DnsName`.

### dig, line by line

```console
$ sudo ip netns exec client dig www.shop.example

; <<>> DiG 9.20.24-1ubuntu0.5-Ubuntu <<>> www.shop.example
;; global options: +cmd
;; Got answer:
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 25709
;; flags: qr rd ra; QUERY: 1, ANSWER: 2, AUTHORITY: 0, ADDITIONAL: 1

;; OPT PSEUDOSECTION:
; EDNS: version: 0, flags:; udp: 1232
;; QUESTION SECTION:
;www.shop.example.		IN	A

;; ANSWER SECTION:
www.shop.example.	300	IN	CNAME	shop.example.
shop.example.		300	IN	A	10.0.0.80

;; Query time: 204 msec
;; SERVER: 10.0.0.53#53(10.0.0.53) (UDP)
;; WHEN: Wed Dec 23 08:35:44 UTC 2026
;; MSG SIZE  rcvd: 75
```

Two lines that you can skip: `opcode: QUERY` means a normal question (others are NOTIFY and UPDATE), and `global options: +cmd` are the settings of dig itself.

- **status**: the most important word. See the table below.
- **id**: a random number, so that question and answer fit together.
- **flags**: `qr` this is an answer (query response), `rd` I wanted recursion (recursion desired), `ra` the server can do it. Others: `aa` directly from the responsible server, `tc` cut off, ask again with TCP, `ad` checked with DNSSEC, `cd` please do not check.
- **QUERY, ANSWER, AUTHORITY, ADDITIONAL**: number of entries in the four sections. AUTHORITY: who is responsible. ADDITIONAL: more help.
- **OPT PSEUDOSECTION, EDNS**: an extension. "I can take answers of up to 1232 bytes over UDP."
- **QUESTION SECTION**: name, class (`IN` = internet, always), type.
- **ANSWER SECTION**: five columns: **name, TTL in seconds, class, type, value.** Here first a CNAME ("www is another name for shop.example"), then its address.
- **Query time**: 204 ms. The resolver had to ask three others. The second time, it takes a few milliseconds, because of the cache.
- **SERVER**: **who answered.** Look here first. Often it is not the server you believe.
- **MSG SIZE**: length of the answer in bytes.

**Does the answer come from a cache?** Ask twice and look at the TTL. If the number **falls** (300, then 288), you talk to a resolver that has it in its cache. The responsible server itself always gives the **full** value.

| Status | Meaning | Typical reasons |
| --- | --- | --- |
| **NOERROR** with an answer | Everything is fine | |
| **NOERROR, ANSWER: 0** | The name exists, but **not with this type** | You asked for AAAA, there is only A |
| **NXDOMAIN** | The name does not exist | Typing mistake, record not created, wrong DNS server |
| **SERVFAIL** | The resolver wanted, but could not | Authoritative servers do not answer, broken delegation, **DNSSEC fault** |
| **REFUSED** | I do not talk to you | You may not ask this server, or it is not responsible for the zone |
| No status, `timed out` | No answer | Wrong server address, firewall, server off |

Useful forms:

| Command | Meaning |
| --- | --- |
| `dig NAME AAAA` | Another type |
| `dig +short NAME` | Only the values |
| `dig @10.0.0.3 NAME` | **Ask this server**, not the one from resolv.conf |
| `dig -x 10.0.0.80` | Backwards: address to name |
| `dig +tcp NAME` | Over TCP |
| `dig +trace NAME` | Go the whole way yourself, from the root |

**What does the resolver already have in its cache?** `dig +norecurse @SERVER NAME` says: do not go and search. A complete answer means that it was in the cache. An empty one, or only the names of other servers, means that it was not.

### Follow the whole way: +trace

```console
$ sudo ip netns exec client dig +trace +nodnssec www.shop.example
.			86399	IN	NS	a.root.
;; Received 47 bytes from 10.0.0.53#53(10.0.0.53) in 7 ms

example.		86400	IN	NS	ns.nic.example.
;; Received 110 bytes from 10.0.0.1#53(a.root) in 19 ms

shop.example.		3600	IN	NS	ns2.shop.example.
shop.example.		3600	IN	NS	ns1.shop.example.
;; Received 141 bytes from 10.0.0.2#53(ns.nic.example) in 4 ms

www.shop.example.	300	IN	CNAME	shop.example.
shop.example.		300	IN	A	10.0.0.80
shop.example.		300	IN	NS	ns1.shop.example.
shop.example.		300	IN	NS	ns2.shop.example.
;; Received 171 bytes from 10.0.0.3#53(ns1.shop.example) in 8 ms
```

`+nodnssec` leaves out the signatures. Four steps, always the answer first, then who gave it:

1. Your resolver tells who the root is.
2. The root: "For `example.`, ask ns.nic.example."
3. The TLD: "For `shop.example.`, ask ns1 or ns2."
4. ns1: the answer.

`+trace` does not use the cache of your resolver. So you can compare: if `+trace` shows the new value and a normal `dig` the old one, it is **only the cache**.

One riddle: to reach ns1.shop.example, you need its address. But for this address you would have to ask ns1.shop.example. The solution is **glue**: the TLD gives the **addresses** of the name servers with its answer (that is why it has 141 bytes for two lines).

### The record types

| Type | Contains | Example |
| --- | --- | --- |
| **A** | IPv4 address | `web1 IN A 10.0.0.80` |
| **AAAA** | IPv6 address | `web1 IN AAAA 2001:db8::80` |
| **CNAME** | Another **name** for this one | `www IN CNAME shop.example.` |
| **MX** | Mail server of the domain, with priority | `@ IN MX 10 mail` |
| **NS** | Name server of the zone | `@ IN NS ns1` |
| **TXT** | Any text: SPF, DKIM, proof of ownership | `@ IN TXT "v=spf1 ..."` |
| **SOA** | Head of the zone: serial number, times | See below |
| **PTR** | Address back to name | `80.0.0.10.in-addr.arpa. IN PTR web1.shop.example.` |
| **SRV** | Service with priority, weight, port, host | `_ldap._tcp IN SRV 10 60 389 web1` |
| **CAA** | Which authority may give out certificates | `@ IN CAA 0 issue "letsencrypt.org"` |
| **DS, DNSKEY, RRSIG** | Signatures (DNSSEC) | [Own zones and DNSSEC](/networking/22-dns-advanced/) |
| **HTTPS, SVCB** | Hints for the browser: HTTP/3, other ports | |

Some rules around them:

- **MX: the smaller number wins.** 10 before 20. The one with 20 is the **backup**: it is used only if the first one cannot be reached. Two with the same number share the mails. The MX must point to a **name** with an A record, not to an address and not to a CNAME.
  How exactly? The sender takes one of the two at random. If it does not answer, he tries the other one.
- **A CNAME stands alone.** Beside a CNAME, no other record with the same name may exist. The top of the zone (`shop.example` itself, written `@`) always has NS and SOA. So **no CNAME at the top**. Many providers have their own trick for it (ALIAS, ANAME, "CNAME flattening").
- **Several A records** for one name: all are given out, in changing order (**round robin**). A simple spreading of the load. But DNS does not notice when one of them is dead.
- **SRV** `10 60 389 web1`: priority (smaller first), weight (share among equal ones), port, host. Active Directory and phones find their servers with it.
- **A star** `*.shop.example` answers for every name that does not exist (wildcard).

**A domain without an MX still gets mail.** Then the sender tries the A or AAAA address of the domain itself. If a domain should get **no** mail at all, it says so with an empty MX: `@ IN MX 0 .` (**null MX**).

**A forgotten CNAME is an open door.** `shop-old.shop.example` still points to a cloud service that you deleted last year. The name there is free again. An attacker registers exactly this name in the cloud, and now **your** name shows **his** page, even with a valid certificate. This is called **subdomain takeover**. So delete the DNS record **before** the service, and look through your CNAMEs regularly.

**Reverse lookup:** the address is written backwards, because in DNS the biggest part stands at the right: 10.0.0.80 becomes `80.0.0.10.in-addr.arpa`. For IPv6, `ip6.arpa` with every single hex digit. This zone belongs to the owner of the **addresses**, usually the provider, not to the owner of the domain. Mail servers need a correct PTR, or their mails are refused. If a company owns less than a /24, the provider points each address of its reverse zone with a CNAME into a small own zone of the customer (RFC 2317).

**When a provider gives you only 32 addresses,** the reverse zone (which ends at a dot) does not fit. RFC 2317 helps with a trick. The provider writes one CNAME for each address, `65 CNAME 65.64/27.113.0.203.in-addr.arpa.`, and gives the small zone to your servers: `64/27 NS ns1.customer.example.` Then you write the PTR records yourself.

**Two servers, one zone.** You change a zone only on the **primary** server. The **secondary** compares the serial number: is the one of the primary larger? Then it copies the whole zone (**zone transfer**). The primary can also call at once: "there is something new" (**NOTIFY**). And a list on the primary, `allow-transfer`, says who may copy. So if you forget to raise the serial number, the secondary goes on giving old answers. ([More](/networking/22-dns-advanced/))

The **SOA**:

```console
$ sudo ip netns exec client dig +short SOA shop.example
ns1.shop.example. admin.shop.example. 2026122301 3600 600 1209600 60
```

| Value | Meaning |
| --- | --- |
| ns1.shop.example. | The primary server |
| admin.shop.example. | Mail address of the admin, the first dot stands for @: admin@shop.example |
| **2026122301** | **Serial number.** Must grow at every change. Habit: date + number of the day |
| 3600 | Refresh: the second server checks every hour |
| 600 | Retry: if that failed, again after 10 minutes |
| 1209600 | Expire: after 14 days without contact, the second server stops answering |
| 60 | How long "does not exist" may be remembered (negative cache) |

### TTL and moving house

```boxes
title How to move without anybody noticing
row
seg Wednesday | TTL down to 60 s | blue
seg wait | old notes run out | gray
seg Friday | change the address | orange
seg 1 minute later | all have the new one | green
seg Saturday | TTL up again | blue
```

Every record says how long it may stay in caches. **There is no way to delete the caches of the world.** You can only wait. "DNS propagation needs 48 hours" is not a law of nature. It is the TTL that you set yourself (and that of the NS records at the TLD).

**Several resolvers in a row do not add up the time.** Each one passes on only the **rest** of the TTL. So the old value is gone after about one full TTL, not after two or three. It can be longer only with special settings, or if a program remembers the address by itself.

Moving a web server without interruption:

1. Some days before: lower the TTL from 86400 to 300.
2. **Wait the old TTL** (one day). Now nobody has a note that is valid for more than 5 minutes.
3. Change the address. After 5 minutes, all go to the new one.
4. Leave the old server running for some more days. Some programs ignore the TTL (Java programs keep an answer for their whole life in some settings).
5. Raise the TTL again.

Long TTL: fast, less load, survives an outage of your name servers. Short TTL: flexible.

**The negative cache:** you ask for `new.shop.example`, it does not exist yet, and one minute later you create it. Your resolver remembers "does not exist" for the time in the SOA. So **create first, then ask**.

### UDP, TCP and encryption

DNS uses port **53, UDP and TCP**. Normally UDP: one packet there, one back. TCP is used when the answer is too big (flag `tc`) and for copying whole zones. A firewall that allows only UDP 53 causes faults that appear only with some names.

Classic DNS is readable for everybody on the way. **DNS over TLS** (port 853) and **DNS over HTTPS** (port 443) hide it. More about it on the page [DNS: own zones, DNSSEC, encryption](/networking/22-dns-advanced/).

### On Windows and macOS

| Task | Windows | macOS |
| --- | --- | --- |
| Ask | `nslookup www.shop.example`, `Resolve-DnsName www.shop.example` | `dig`, `nslookup` |
| Ask another server | `nslookup www.shop.example 10.0.0.3` | `dig @10.0.0.3 ...` |
| Which servers do I use? | `ipconfig /all` | `scutil --dns` |
| Show the cache | `ipconfig /displaydns` | |
| Empty the cache | `ipconfig /flushdns` | `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder` |

**Backwards on Windows:** type an address instead of a name. `nslookup 192.0.2.80` asks for the PTR record.

On Ubuntu: `resolvectl status`, `resolvectl query NAME`, `sudo resolvectl flush-caches`.

`nslookup` works everywhere:

```console
$ sudo ip netns exec client nslookup www.shop.example
Server:		10.0.0.53
Address:	10.0.0.53#53

Non-authoritative answer:
www.shop.example	canonical name = shop.example.
Name:	shop.example
Address: 10.0.0.80
```

The first two lines: who answered. **Non-authoritative**: from a resolver, not from the responsible server. That is normal. `canonical name`: the target of the CNAME. If the first line says `Server: UnKnown`, only the *DNS server itself* has no reverse name. The answers are fine.

### On Cisco devices

```text
R1(config)# ip name-server 10.9.0.53
R1(config)# ip domain name corp.example
R1(config)# ip domain lookup
```

The router itself can now use names. Many admins switch it off with `no ip domain lookup`, because otherwise every typing mistake on the command line is asked as a name and blocks for half a minute. `ip host SW1 10.1.0.2` makes a fixed name. `show hosts` shows what it knows.

## Worked example

**Problem:** "Since this morning, some customers see the old web page, some the new one."

1. **What is right?** Ask the responsible servers directly, each one:

   ```text
   dig +short @ns1.shop.example www.shop.example      new address
   dig +short @ns2.shop.example www.shop.example      OLD address
   ```

2. **They differ.** So it is not only a cache. Compare the serial numbers: `dig SOA shop.example +nssearch`. It asks all name servers of the zone and shows the SOA of each. ns1: 2026122302. ns2: 2026122205.
3. So ns2 did not get the new zone. Its log: `Transfer status: REFUSED`. The colleague renumbered ns2, and ns1 does not allow the new address to copy.
4. **Repair** `allow-transfer` at ns1. After a moment, both have the same serial.
5. **What remains:** customers with the old value in the cache. TTL 3600: at most one hour. Tell them the time.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. The picture is in the [mental model](#mental-model). The lab has its own root server. So it does not need the internet, and you can look at every server.

1. `sudo ./21-dns/setup.sh`
2. `on client dig www.shop.example`. Say the meaning of each line aloud. Then the same command again: compare the query time and the TTL.
3. `on client dig +trace +nodnssec www.shop.example`
4. **Ask an authoritative server:** `on client dig @10.0.0.3 www.shop.example`: find `aa` in the flags, and the line `recursion requested but not available`.
5. **Types:** `on client dig +short MX shop.example`, also `TXT`, `NS`, `SOA`, `CAA`, `dig +short AAAA web1.shop.example`, `dig +short api.shop.example` (several times), `dig +short SRV _ldap._tcp.shop.example`.
6. **Does not exist:** `on client dig nothing.shop.example` (NXDOMAIN) and `on client dig AAAA mail.shop.example` (NOERROR, ANSWER: 0). What is the difference?
7. **Watch the resolver work:** second terminal: `on resolver tcpdump -n -i eth0 port 53`. First: `on client dig web1.shop.example`, then again. The second time, only two packets.
8. **The zone file:** `cat /etc/netns/ns1/bind/db.shop.example`. Compare it with the answers. To read it: `$TTL` is the normal lifetime, `;` begins a comment, the brackets let one record go over several lines, `@` is the zone itself, and a name **without a dot at the end** gets the zone added. ([Details](/networking/22-dns-advanced/#an-own-zone))
9. **The page:** `on client curl http://www.shop.example/`
10. `sudo ./21-dns/teardown.sh`

## Exercises

**Recall**

1. What is the difference between a recursive resolver and an authoritative server?
2. What do NXDOMAIN and SERVFAIL mean?
3. Which record leads mail to a domain, and which number wins?

**Apply**

4. A record has a TTL of 43200. You want to change it on Friday at 10:00 without old answers. What do you do, and when?
5. Write the reverse name of 192.0.2.45.
6. In the lab: which server gives the answer `aa` for `example.`, and which address has it? Find it only with `dig`.

**Troubleshoot**

7. `dig intranet.corp.example` works, the browser says "server not found". Name three places where you look.
8. `ping web1` works, `ping web1.` with a dot does not. Why?
9. New name created. Your colleague sees it, you get NXDOMAIN for some minutes. Why?

**Design**

10. How many name servers does a public zone need, and where do you put them?
11. Which TTL do you give to: the MX record, a web server in front of a change, the NS records?
12. Your company has 500 computers. Should they ask 8.8.8.8 directly?

<details>
<summary>Solutions</summary>

1. The resolver looks for answers for its clients and remembers them. The authoritative server has the data of its own zones and does not ask others.
2. NXDOMAIN: this name does not exist. SERVFAIL: the resolver could not get a valid answer.
3. MX. The smallest number.
4. At the latest on Thursday at 22:00 (12 hours before), lower the TTL to 300. Change on Friday at 10:00. At 10:05, the caches are empty.
5. `45.2.0.192.in-addr.arpa`.
6. `on client dig +short NS example` gives ns.nic.example. `on client dig +short ns.nic.example` gives 10.0.0.2. `on client dig @10.0.0.2 SOA example` shows `aa`.
7. The cache or the DNS over HTTPS setting of the browser, `/etc/hosts`, a proxy; `getent hosts` shows the way of the system.
8. Without a dot, the search domain is added: web1.corp.example. With the dot, it asks for exactly `web1.` as a top-level name.
9. You asked before it existed. Your resolver keeps the "no" for the negative time from the SOA.
10. At least two, in different networks and places, better at different providers.
11. MX: some hours to one day. Web server before a change: 300 or less. NS: one or two days.
12. Better an own resolver: common cache, internal names, a log, filters, no outside view of all internal questions. It may forward to a public one.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./21-dns/break.sh`.

**Two messages:** (1) client: "http://www.shop.example/ does not open." (2) "The new address new.shop.example works for some people and not for others."

<details>
<summary>Solution</summary>

1. `on client curl -m 5 http://www.shop.example/`: `curl: (28) Resolving timed out after 5001 milliseconds`. "Resolving": so it is the DNS step. `on client cat /etc/resolv.conf`: `nameserver 10.0.0.35`. It should be 10.0.0.**53**. Proof: `on client dig @10.0.0.53 +short www.shop.example` works. Repair: `echo "nameserver 10.0.0.53" | sudo tee /etc/netns/client/resolv.conf`. (In real life: repair option 6 in DHCP, otherwise the next one calls tomorrow.)
2. Ask both responsible servers:

   ```text
   on client dig +short new.shop.example @10.0.0.3     10.0.0.80
   on client dig new.shop.example @10.0.0.4            status: NXDOMAIN
   ```

3. `on client dig SOA shop.example +nssearch`:

   ```console
   SOA ns1.shop.example. admin.shop.example. 2026122301 3600 600 1209600 60 from server 10.0.0.4 in 4 ms.
   SOA ns1.shop.example. admin.shop.example. 2026122301 3600 600 1209600 60 from server 10.0.0.3 in 8 ms.
   ```

   The same serial number. So ns2 believes that nothing is new. Somebody added a line and forgot the serial.
4. Repair: raise the serial in `/etc/netns/ns1/bind/db.shop.example` to 2026122302, then `sudo systemctl kill -s HUP netlab-named-ns1` (read the files again). ns1 tells ns2, and two seconds later both show 2026122302 and give 10.0.0.80.
5. Who asked before still gets NXDOMAIN for up to 60 seconds: the negative cache.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which record type contains an IPv6 address?
~ aaaa
! Four A, because the address is four times as long.

? Which server asks others until it has the answer?
+ The recursive resolver
- The authoritative server
- The root server
! The others only give what they know.

? `dig` says `status: NOERROR` and `ANSWER: 0`. What is true?
- The name does not exist
+ The name exists, but not with this type
- The server is broken
! NXDOMAIN would mean that the name does not exist.

? MX 10 mail1, MX 20 mail2. Which one is used first?
+ mail1
- mail2
- Both the same
! The smaller number wins.

? Which port does DNS use?
= 53
! UDP and TCP.

? Where may no CNAME stand?
- At www
+ At the top of the zone, for example shop.example itself
- At mail2
! There are always NS and SOA, and a CNAME must be alone.

? Which option of dig goes the whole way from the root? Type it with the plus sign.
~ +trace
! It does not use the cache of your resolver.

? You changed a record, and some users still get the old address. Both name servers are right. What is it?
- A fault in the firewall
+ The caches, until the TTL runs out
- The wrong serial number
! You can only wait. Lower the TTL before the next change.

? Which flag shows that the answer comes directly from the responsible server?
~ aa
! Authoritative answer.

? Which file is asked before DNS on Linux and Windows?
+ The hosts file
- The zone file
- The leases file
! An old line there causes strange faults.
```

## Common mistakes

- **Testing only with `dig`** although the program goes another way (hosts file, own cache).
- **Not looking at the SERVER line.**
- **Forgetting the dot in the zone file:** `www IN CNAME shop.example` without the last dot becomes `shop.example.shop.example.`
- **Forgetting the serial.**
- **Asking for a name before it exists.**
- **Blocking TCP 53.**
- **Two DNS servers in `/etc/resolv.conf` with different knowledge** (one internal, one public). The second one is only for the case that the first is silent.

## In production

- **Windows networks** write their DNS themselves: the PC or the DHCP server enters A and PTR records (*dynamic updates*). Old entries stay behind when an address goes to another PC, and then a name leads to the wrong machine. Two cures: **scavenging** (the server deletes entries that nobody has renewed), and the DHCP server deletes its entries at the end of the lease.

- **Kubernetes** has its own DNS (CoreDNS). Every service gets a name `service.namespace.svc.cluster.local`. A long search list there makes many useless questions.
- **Clouds** offer DNS as a service with health checks: Route 53 (AWS), Azure DNS, Cloud DNS. The private resolver in an AWS network has the second address of the network (10.0.0.2 in 10.0.0.0/16).
- **DNS as a switch:** answers depending on the country, the load or the health of the server.
- **An expired domain** is a total outage. Set automatic renewal and an alarm. `whois example.com` shows the registrar, the end date and the status. After the end, the registrar usually lets the name point to a parking page. For some weeks (*grace period*) you can still renew it, then anybody can buy it.

## Oral questions

1. *What happens when you type www.shop.example into the browser, only the DNS part?* Strong answer: caches, hosts, stub, resolver, root, TLD, authoritative, TTL. ([Mental model](#mental-model), [The way on your own computer](#the-way-on-your-own-computer))
2. *Resolver and authoritative server: the difference?* Strong answer: table, flags, open resolver. ([Two kinds](#two-completely-different-kinds-of-dns-servers))
3. *How do you move a server without interruption?* Strong answer: lower the TTL, wait the old one, change, keep the old server. ([TTL and moving house](#ttl-and-moving-house))
4. *NXDOMAIN, SERVFAIL, REFUSED, timeout: what do you check for each?* Strong answer: table with reasons. ([dig, line by line](#dig-line-by-line))
5. *Why does DNS use UDP, and when TCP?* Strong answer: one question and answer; big answers with `tc`, zone copies. ([UDP, TCP and encryption](#udp-tcp-and-encryption))

## Cheat sheet

| Task | Command |
| --- | --- |
| Ask | `dig NAME [TYPE]`, `dig +short NAME` |
| Ask one server | `dig @SERVER NAME` |
| The whole way | `dig +trace NAME` |
| Backwards | `dig -x ADDRESS` |
| All servers of the zone | `dig SOA ZONE +nssearch` |
| Way of the programs | `getent hosts NAME` |
| Which server? | `resolvectl status`, `cat /etc/resolv.conf` |
| Empty the cache | `resolvectl flush-caches`, `ipconfig /flushdns` |

| Word | Short |
| --- | --- |
| A, AAAA, CNAME, MX, NS | Address 4, address 6, other name, mail, name server |
| TXT, PTR, SRV, SOA, CAA | Text, backwards, service, head, certificates |

## Primary sources

- [RFC 1034](https://www.rfc-editor.org/rfc/rfc1034) and [RFC 1035](https://www.rfc-editor.org/rfc/rfc1035): DNS, [RFC 9499: the words of DNS](https://www.rfc-editor.org/rfc/rfc9499)
- [BIND 9 manual](https://bind9.readthedocs.io/), [dig(1)](https://bind9.readthedocs.io/en/latest/manpages.html#dig-dns-lookup-utility)
- [IANA: record types](https://www.iana.org/assignments/dns-parameters/dns-parameters.xhtml), [Root servers](https://root-servers.org/)

```next
You can find out in ten seconds whether "the internet" or only the phone book is broken.
Do you remember the strange fact from the beginning? Millions of homes have the **same** address, 192.168.1.1. How can the answers from the internet find the right home, and in it the right phone? The router tells a small lie, billions of times a day.
/networking/23-nat/ | NAT
```
