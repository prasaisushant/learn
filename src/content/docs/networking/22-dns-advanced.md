---
title: "DNS: own zones, DNSSEC, encryption"
description: Run a zone with two name servers, sign it with DNSSEC, encrypt questions with DoT and DoH, and send only some names to another server.
sidebar:
  label: DNS, own zones and DNSSEC
  order: 23
---

*Tested on Ubuntu 26.04.1 LTS with BIND 9.20.24, unbound 1.24.2 and systemd 259.*

```story
The Blue Cup gets its own name: bluecup.example. Mira is proud. Then she asks: "Who writes down that this name belongs to **our** server? And what if somebody else writes something wrong into the book?"
In 2008, a researcher named Dan Kaminsky showed how easy that was. Half of the internet had to be repaired in a hurry, and in secret.
```

```guess
? You ask DNS for the address of your bank. How do you know that the answer is real?
- The answer is encrypted
+ Normally, you do not know it. You believe it
- The router checks it
! Classic DNS is a postcard without a signature. Anybody on the way could change it. This page shows the seal that was added later.
```

## The basics first

### Your page in the phone book

If you own a name, you also own the page behind it. This page is called a **zone**. It is only a list, one line for each entry:

| Name | Kind | Value | In words |
| --- | --- | --- | --- |
| `www` | A | `203.0.113.10` | The website is there |
| `mail` | A | `203.0.113.20` | The mail server is there |
| `@` | MX | `mail` | Mail for us goes to `mail` |

(`@` means "the name itself", here bluecup.example.)

This list lies on **your** authoritative server (the one that has the original), or on one of a company that does this for you. And the big book `.example` contains one line: "For bluecup, ask over there." This line is the **delegation**. Without it, nobody finds your page, even if it is perfect.

### Two copies are better than one

If the only server with your page fails, your name is gone, and with it website **and** mail. So there are always at least two:

```scene
title You change one, and the other one copies
y person 0,0.5 "You"
p book 45,0.5 "Primary" "the original"
s book 100,0.5 "Secondary" "the copy"
y -- p
p -- s
step You change a line, and you make the **serial number** larger: from 5 to 6. | y>p "www is new, number 6" orange | hi p
step The primary tells the copy: "There is something new." | p>s "I have number 6" | hi s
step The copy compares: "I have 5, and there is 6." It fetches the new page. | s>p "give me number 6" green | hi s
```

```guess
? You changed a line, but forgot to increase the serial number. What happens?
- An error message appears
+ The copy thinks that nothing has changed. Half of the world sees the old address
! A classic. Two servers with different answers, and the fault seems to come and go by chance.
```

### The seal

A normal DNS answer can be forged. **DNSSEC** adds a seal: a signature that only the owner can make, and everybody can check.

```cards
passport | DNSSEC: a seal | Everybody can read the letter, but nobody can change it without breaking the seal.
letter | DoT and DoH: an envelope | Nobody on the way can read what you ask. It says nothing about whether the answer is true.
person | Split DNS: two receptions | Staff get internal addresses, and guests get public ones. For the same name.
```

These three have nothing to do with each other. People mix them up all the time. You will not.

**A warning:** a broken seal is worse than none. If the signature is too old, careful resolvers say: "I do not believe this", and your website is gone for all their users, although everything runs. So signatures must be renewed automatically.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Time, logs and monitoring](/networking/24-monitoring/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

At night, a monitoring call: "The shop is not reachable." You test: works. Your colleague: does not work. With 9.9.9.9 as DNS server, nothing. With the provider's DNS, everything. Nobody has changed anything, and that is exactly the fault: the **signatures** of the zone had an end date, and it was yesterday.

DNSSEC, encrypted DNS and split DNS are the three things that make "simple" DNS faults difficult. After this page, they are not difficult any more.

## Objectives

After this page you can:

- read and write a zone file, and check it before you load it
- explain primary and secondary servers, serial number, NOTIFY and zone transfer
- explain the chain of trust of DNSSEC with KSK, ZSK, DS, DNSKEY and RRSIG
- find a DNSSEC fault with `dig +cd`
- compare DNS over TLS and DNS over HTTPS
- send the names of one domain to a server in the VPN with `resolvectl`

## Prerequisites

- [DNS](/networking/21-dns/)

## Mental model

Three different problems, three different tools. Do not mix them up:

| Problem | Like | Tool |
| --- | --- | --- |
| "Is this answer **real**, or did somebody change it?" | A **seal** on a letter. Everybody can read it, but nobody can change it without breaking the seal | **DNSSEC** |
| "Can somebody **read** what I ask?" | An **envelope** around the letter | **DoT, DoH** |
| "Which server knows **internal** names?" | Two receptions: one for guests, one for staff | **Split DNS** |

The seal needs a proof: how do you know the real seal of shop.example? The country office has a photo of it. And the seal of the country office? The world office has a photo of that. And the seal of the world office is printed in every resolver when it is delivered. This is the **chain of trust**:

```mermaid
flowchart TD
  anchor["Trust anchor in the resolver<br/>(photo of the root key)"] --> root["Root zone<br/>signs: DS of example."]
  root --> tld["example.<br/>signs: DS of shop.example."]
  tld --> zone["shop.example.<br/>signs: www = 10.0.0.80"]
  zone --> ok["Resolver: status NOERROR, flag ad"]
```

## In depth

### An own zone

These are the most important lines of the zone from the lab, in the file `db.shop.example`:

```text
$TTL 300
@       IN SOA   ns1.shop.example. admin.shop.example. (
                 2026122301 ; serial
                 3600       ; refresh
                 600        ; retry
                 1209600    ; expire
                 60 )       ; negative cache
@       IN NS    ns1
@       IN NS    ns2
@       IN A     10.0.0.80
@       IN MX    10 mail
ns1     IN A     10.0.0.3
ns2     IN A     10.0.0.4
www     IN CNAME shop.example.
mail    IN A     10.0.0.25
```

- `$TTL 300`: valid for all lines without an own TTL.
- `@`: the zone itself, shop.example.
- `;` starts a comment. Brackets allow several lines.
- **A name without a dot at the end** gets the zone added: `mail` becomes `mail.shop.example.`. **With** a dot, it stays as it is.

The server program BIND (`named`) needs an entry for the zone:

```text
zone "shop.example" {
  type primary;
  file "/etc/bind/db.shop.example";
  allow-transfer { 10.0.0.4; };
  also-notify { 10.0.0.4; };
};
```

`allow-transfer`: who may copy the whole zone. `also-notify`: tell this one when something is new. And very important for an authoritative server: `recursion no;`.

**Check before loading:**

```console
$ named-checkzone shop.example db.shop.example
zone shop.example/IN: loaded serial 2026122301
OK
```

And with two mistakes built in, one after the other:

```console
zone shop.example/IN: shop.example/MX 'mail.shop.example' is a CNAME (illegal)
dns_master_load: /tmp/z:23: www.shop.example: CNAME and other data
zone shop.example/IN: loading from master file /tmp/z failed: CNAME and other data
```

The first one is only a warning: an MX must not point to a CNAME. The second one is an error in line 23: beside a CNAME stands another record. `named-checkconf` checks the configuration in the same way.

### Primary and secondary

You need at least two name servers. You change only the **primary**. The **secondary** copies.

**How does the secondary look in BIND?** (Typical form.) The address is that of the primary. If the primary moves, you must change it here:

```text
zone "shop.example" {
    type secondary;
    primaries { 10.0.0.3; };
    file "/var/cache/bind/shop.example";
};
```

**The real primary can be hidden.** You edit the zone on a server that does **not** stand in the NS records. The world knows only the secondaries, for example those of a DNS provider. After a change, the hidden primary says "something is new" (NOTIFY), and they fetch it (AXFR, IXFR). Its port 53 is open only for them. So nobody attacks it, and it has no load.

```mermaid
sequenceDiagram
  participant P as ns1 (primary)
  participant S as ns2 (secondary)
  Note over P: Admin changes the file,<br/>serial 2026122301 becomes 02
  P->>S: NOTIFY: something is new
  S->>P: SOA?
  P->>S: serial 2026122302
  Note over S: 02 is bigger than 01
  S->>P: AXFR or IXFR (TCP 53)
  P->>S: the zone
```

- **AXFR**: the whole zone. **IXFR**: only the changes.
- Without a NOTIFY, the secondary asks by itself after the refresh time.
- For the world, both are equal. Both answer with `aa`.

Try it as ns2:

```console
$ sudo ip netns exec ns2 dig AXFR shop.example @10.0.0.3
shop.example.		300	IN	SOA	ns1.shop.example. admin.shop.example. 2026122302 3600 600 1209600 60
shop.example.		300	IN	NS	ns1.shop.example.
shop.example.		300	IN	NS	ns2.shop.example.
...
;; XFR size: 18 records (messages 1, bytes 506)
```

(This output is from the zone **without** signatures, from the lab of the page [DNS](/networking/21-dns/), after a change. In the lab of this page the zone is signed, so you see many more lines: RRSIG, DNSKEY and NSEC.)

It starts and ends with the SOA. From the client, the same command says `; Transfer failed.` That is right. A copy of the zone is a map of your company. **Limit transfers** to your secondaries, better with a shared key (**TSIG**) than only by address.

**Delegation:** the parent zone (at your registrar) must contain the NS records and, if the name servers lie inside the zone, their addresses (**glue**). If the servers there differ from the ones in your zone, or if one of them does not know the zone (**lame delegation**), there are faults that come and go.

### DNSSEC: signatures

Classic DNS has no protection. An attacker who sends a wrong answer faster than the right server poisons the cache (**DNS cache poisoning**). The random id and the random source port make this difficult, but not impossible, and on the way, anybody can change an answer. How does an attacker do it from outside? He makes the resolver ask for a name, and at the same time floods it with false answers. The id has only 16 bits, 65,536 values: soon guessed. The random **source port** multiplies this by tens of thousands. So never fix the source port of a resolver in a firewall rule or NAT.

**NAT can destroy this protection.** Some routers replace the random source ports by a simple row: 1024, 1025, 1026. Then guessing is easy again. Give the resolver an own public address, or a 1:1 NAT without changed ports.

DNSSEC gives every group of records a **signature**. The owner signs with a **private** key. Everybody checks with the **public** key. (How such key pairs work comes in [TLS](/networking/27-tls/). Here the picture of the seal is enough: only one can make it, everybody can check it.)

| Record | Contains |
| --- | --- |
| **RRSIG** | The signature of a group of records, with begin and end date |
| **DNSKEY** | The public keys of the zone |
| **DS** | A fingerprint (hash) of the key. It stands in the **parent** zone |
| **NSEC, NSEC3** | A signed "between these two names, there is nothing" |

There are usually two keys. The **ZSK** (zone signing key) signs the records. The **KSK** (key signing key) signs only the keys. The DS in the parent zone points to the KSK. So you can change the ZSK often, without asking the parent.

**Exchange the ZSK without a break:** (1) publish the new key beside the old one. (2) Wait as long as the TTL of the keys. (3) Sign with the new key. (4) Wait as long as the longest TTL in the zone. (5) Remove the old key. At each moment, everybody has a key that fits the signatures.

```console
$ sudo ip netns exec client dig +dnssec www.shop.example
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 63858
;; flags: qr rd ra ad; QUERY: 1, ANSWER: 4, AUTHORITY: 0, ADDITIONAL: 1

;; OPT PSEUDOSECTION:
; EDNS: version: 0, flags: do; udp: 1232

;; ANSWER SECTION:
www.shop.example.	300	IN	CNAME	shop.example.
www.shop.example.	300	IN	RRSIG	CNAME 13 3 300 20270122083601 20261223063601 10329 shop.example. hmmINBVvgn2YeisPdCPt...
shop.example.		300	IN	A	10.0.0.80
shop.example.		300	IN	RRSIG	A 13 2 300 20270122083601 20261223063601 10329 shop.example. r21PLwgUVO7H1qR3r131...
```

(We shortened the signatures.) Two new flags: **`do`** in the question ("DNSSEC OK, send me the signatures"), and **`ad`** in the answer: **authenticated data**. The resolver has checked the whole chain.

The fields of an RRSIG, for `A 13 2 300 20270122083601 20261223063601 10329 shop.example.`:

| Field | Meaning |
| --- | --- |
| `A` | Signature for the A records |
| `13` | Algorithm: ECDSA P-256 with SHA-256. 8 is RSA, 15 is Ed25519 |
| `2` | Number of parts in the name (shop, example) |
| `300` | The original TTL |
| **`20270122083601`** | **End** of the signature: 22 January 2027, 08:36:01 UTC |
| `20261223063601` | Begin |
| `10329` | Number of the key (key tag) |
| `shop.example.` | Who signed |
| `r21PL...` | The signature itself |

The two other parts of the chain:

```console
$ sudo ip netns exec client dig +short DNSKEY shop.example
256 3 13 XTrCu2pYdwgBVMYWfeVAhcQNzLDj0q8r/bFtH5z5vTkKrcI/4CP5PzQe q85tVG+YNFFEEUQ3siqmaHfNjJQ3pA==
257 3 13 XURFlYxfJ5P2zo5X/6/Ar3GKMfulS15mq/qwWGEz8uPlr9zGY1CMoTsv A3gcseYbKG4ESBOmg6KnHd3J0Q0rxQ==
$ sudo ip netns exec client dig +short DS shop.example
12697 13 2 F467E19F865601A19C558A95D6B1E4775B3D547DCDD6D05B267F7831 787ED99B
```

- DNSKEY: `256` = ZSK, `257` = KSK. `3` is always 3. `13` the algorithm. Then the public key.
- DS: `12697` number of the KSK, `13` its algorithm, `2` the kind of hash (SHA-256), then the hash.

For a name that does not exist, the resolver also wants a proof:

```text
mail.shop.example.	60	IN	NSEC	ns1.shop.example. A RRSIG NSEC
```

"After `mail` comes `ns1`. There is nothing in between." So `nothing.shop.example` does not exist, signed. (The list after it says which types `mail` has.) With NSEC, a stranger can walk from name to name and get the whole zone. **NSEC3** uses hashes of the names to make this harder. But an attacker can collect the hashes and try a list of words at home. And it costs more calculating.

**What DNSSEC does not do:** it does not encrypt. It does not protect the last part from the resolver to your computer. And it says nothing about whether the web server is honest.

### When DNSSEC breaks

```guess
? Some users reach your website, and others get an error. Your server runs perfectly. What is a good first suspicion?
+ The DNSSEC signature is broken, and only some resolvers check it
- The website is too slow
! Resolvers that check refuse the answer. Resolvers that do not check never notice anything.
```

If a signature is wrong, a checking resolver gives **no** answer: SERVFAIL. A resolver that does not check notices nothing. That is why it works for some people and for others not.

**Three possible results, not two:**

| Result | When | What you see |
| --- | --- | --- |
| **Secure** | The chain is complete, all signatures fit | Answer with the flag `ad` |
| **Insecure** | The parent has no DS record for this zone. So nobody promised signatures. Also when the zone has some! | Normal answer, without `ad` |
| **Bogus** | A DS record promises signatures, but they are missing or wrong | **SERVFAIL** |

So a half finished zone (signed, but no DS yet) is not dangerous. The DS record is the switch that makes it serious.

| Reason | |
| --- | --- |
| **Signature has ended** | The automatic signing stopped, or the clock is wrong |
| **Old DS at the parent** | You changed the provider or the key, and forgot the DS. The most frequent and the worst: the TTL of the DS is often a day |
| Not all servers have the new keys | One secondary is old |

**The test needs two commands:**

```console
$ sudo ip netns exec client dig www.shop.example
;; ->>HEADER<<- opcode: QUERY, status: SERVFAIL, id: 37783
$ sudo ip netns exec client dig +cd +short www.shop.example
shop.example.
10.0.0.80
```

**`+cd`** = checking disabled: "Give me the answer, even if the check fails." **Without `+cd` SERVFAIL, with `+cd` an answer: it is DNSSEC.** If both are SERVFAIL, it is something else, such as name servers that do not answer.

The log of the resolver says it exactly:

```text
info: validation failure <www.shop.example. A IN>: signature expired from 10.0.0.3 for key shop.example. while building chain of trust
```

For public zones, the pages dnsviz.net and dnssec-analyzer.verisignlabs.com draw the chain and mark the break.

**Changing a provider with DNSSEC, the safe way:** remove the DS at the registrar. Wait until its TTL has ended (often one day). Then move the zone. Then turn DNSSEC on at the new provider, and enter the new DS.

**And the move itself has an order, too.** Before you change the NS records, copy **all** records to the new provider and ask its servers directly: `dig @NEW_SERVER www.example.com`. Only when all answers are right, change the NS. Let the old servers run until the TTL of the NS records has ended (up to 48 hours), because many resolvers still ask there.

Today, nobody signs by hand. In BIND, one line does everything, with new signatures in time:

```text
dnssec-policy default;
```

Our lab signs by hand with `dnssec-signzone`, so that you can see the parts.

### Encryption on the way: DoT and DoH

| | Classic | **DNS over TLS (DoT)** | **DNS over HTTPS (DoH)** | DNS over QUIC (DoQ) |
| --- | --- | --- | --- | --- |
| Port | 53 | **TCP 853** | **TCP 443** | UDP 853 |
| Who can read it? | Everybody on the way | Only client and resolver | Only client and resolver | Only client and resolver |
| Can the network see that it is DNS? | Yes | Yes, by the port | **Hardly.** It looks like a web page | Yes, by the port |
| Used by | | Android ("Private DNS"), systemd-resolved, resolvers | Browsers, Windows 11 | New |

**Two settings on Android with a big difference.** *Automatic*: try it encrypted, and if that does not work, use normal DNS on port 53. That always works, but it can be read. A **fixed server name**: only TCP 853, and **no** way back. In a guest network that blocks this port, the phone then has no DNS at all, so "no internet".

What a listener sees with classic DNS, and with DoT:

```console
IP 10.0.0.10.53540 > 10.0.0.53.53: 39300+ [1au] A? www.shop.example. (57)

IP 10.0.0.10.48422 > 10.0.0.53.853: Flags [P.], seq 1:1544, ack 1, win 64, length 1543
```

`[1au]` means one *additional* record in the question: the EDNS entry, "I can take large answers".

In the first line, the name is readable. In the second one, there are only encrypted bytes. The question over DoT: `dig +tls www.shop.example`. Over DoH: `dig +https @1.1.1.1 example.com`.

Two things to think about:

- Encryption does not remove the trust. **The resolver sees everything.** You only choose who it is.
- **DoH in browsers goes around the company DNS.** Then internal names do not work, and filters have no effect. Companies switch it off by policy. Firefox asks for the name `use-application-dns.net`: if the company DNS answers NXDOMAIN, Firefox does not use DoH by itself.

### Split DNS

```scene
title One name, two answers
s person 0,0 "Staff" "inside"
g person 0,1.3 "Customer" "outside"
d book 50,0.65 "DNS"
i server 100,0 "10.0.0.80" "direct"
o router 100,1.3 "203.0.113.7" "over the internet"
s -- d
g -- d
s>d "shop?"
d>i "for staff" green
d>o "for customers" orange
```

Many companies have two worlds: `www.corp.example` for everybody, `wiki.corp.example` only inside. There are two ways:

1. **Split horizon** (views): the same server gives different answers, depending on who asks. Inside, `www` is 10.1.0.80, outside, 203.0.113.80. Practical, but confusing when you search faults. Always say from where you asked.
2. **Conditional forwarding**: the resolver sends the questions for one domain to a special server, everything else to the normal one.

**Do not let two servers forward everything to each other.** Server A sends unknown names to B, and B sends them to A. The question runs in a circle, until it ends in `SERVFAIL` or a timeout, and both have a high load. To each other, forward only the **own** zones. All the rest goes out to the internet.

**The classic fault of the split:** the internal domain has the same name as the public one, `example.com`. The internal server says "I am responsible for this zone", so it asks nobody outside. If `www` is missing in its list, the people in the office get "this name does not exist" for their own web page. Add `www` with the public address to the internal zone, too. Or give the inside a name of its own from the start, such as `ad.example.com`.

**A certificate by DNS, and the tool does not find its own TXT record?** It asks the **internal** server, but the record stands in the public zone. Tell the tool to check at a public resolver, or let the internal server forward `_acme-challenge` to the public ones.

You need the second one with a **VPN**. You work at home, with your DNS server at home. Only `corp.example` should be asked through the tunnel. With systemd-resolved, these are two commands. Here, `wg0` is the interface of the VPN:

```console
$ sudo resolvectl dns wg0 10.8.0.1
$ sudo resolvectl domain wg0 '~corp.example'
$ resolvectl status wg0
Link 8 (wg0)
    Current Scopes: DNS
         Protocols: -DefaultRoute -LLMNR -mDNS -DNSOverTLS DNSSEC=no/unsupported
       DNS Servers: 10.8.0.1
        DNS Domain: ~corp.example
     Default Route: no
```

`Link 8` is the number of the card, as in `ip link`. `Current Scopes: DNS`: this line is used for names. `none` would mean that it has no DNS server.

- The first: "On this line, 10.8.0.1 is the DNS server."
- The second: "**Questions for corp.example go there.**" The sign **`~`** makes it a **route-only domain**: only a signpost. Without `~`, it would also be a **search domain**: `ping wiki` would try `wiki.corp.example`.
- **`Default Route: no`**: all other questions do **not** go there. If you want everything to go through the VPN, use `'~.'`: the root, so everything.
- `Protocols`: a minus means off. **LLMNR** and **mDNS** are ways to find names in the local network without a server (mDNS for names like `printer.local`). `DNSSEC=no`: systemd-resolved does not check itself.

The settings disappear with the interface. In a file for WireGuard or networkd, you write them permanently.

A typical fault: the VPN works, `ping 10.1.0.80` works, but `wiki.corp.example` does not. Then `resolvectl status` shows no `~corp.example` for the VPN line. Compare with `resolvectl query wiki.corp.example`: at the end stands which link was used.

**"The PC sees no printer, and the phone finds no screen."** mDNS (Apple calls it *Bonjour*; AirPrint and casting use it) asks the group 224.0.0.251 at UDP port 5353. This group **never** passes a router. So a phone in the VLAN of the staff does not see a printer in the VLAN of the devices. Three cures: an **mDNS gateway** (also called reflector) on the router, the switch or the Wi-Fi controller, which carries only chosen services across; a print server; or simply enter the printer by its address or DNS name.

### An own resolver with unbound

A checking and caching resolver for your network needs only this:

```text
server:
  interface: 0.0.0.0
  access-control: 10.0.0.0/8 allow
forward-zone:
  name: "corp.example."
  forward-addr: 10.1.0.53
```

`access-control`: only my own network may ask, so it is no open resolver. `forward-zone`: conditional forwarding for one domain. For everything else, unbound goes the way from the root itself and checks DNSSEC. For internal zones without signatures, you also need `domain-insecure: "corp.example"`.

**DNS rebinding** is an attack through the browser. A foreign page has a name with a very short TTL. A moment later, the name points to a **private** address, such as your router. For the browser it is still the same page, so its script may talk to the router. The cures: the resolver throws away private addresses in answers from outside (unbound: `private-address: 10.0.0.0/8` and so on). And each device in the own network needs a password.

**An internal zone below a signed public one:** `corp.example.com` exists only inside and is not signed. But `example.com` proves with signatures that `corp` does not exist. So the resolver says **bogus**. Tell unbound to make an exception: `domain-insecure: "corp.example.com"` (a **negative trust anchor**). Or enter the zone really in the public one.

Resolvers can filter too: `local-zone: "bad.example." always_nxdomain`. Pi-hole and similar tools do this with long lists against advertising and malware.

## Worked example

**Problem:** "Since we moved to the new DNS provider yesterday, about a third of our customers cannot reach us. For us, everything works."

1. **A third, not all:** something that depends on the resolver.
2. Test with several resolvers: `dig @9.9.9.9`, `@1.1.1.1`, `@8.8.8.8`: SERVFAIL. With the DNS of our office: NOERROR. The three check DNSSEC, ours does not.
3. `dig @9.9.9.9 +cd www.shop.example`: an answer. So it is DNSSEC.
4. **Compare the DS at the parent with the keys:** `dig +short DS shop.example` gives key 12697. `dig +short DNSKEY shop.example @NEW_SERVER` is **empty**. The new provider does not sign. But the parent still says "this zone is signed".
5. **Repair:** remove the DS at the registrar. Its TTL is one day, so some customers have to wait. Big public resolvers offer a page to empty their cache for a name.
6. **Lesson for the checklist:** before moving, remove the DS and wait.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. The network is the same as in [DNS](/networking/21-dns/): client .10, resolver .53, root .1, tld .2, ns1 .3, ns2 .4, web .80. But here, all zones are signed, and the resolver checks.

1. `sudo ./22-dns-advanced/setup.sh` (about 20 seconds)
2. `on client dig +dnssec www.shop.example`: find `ad` and the end date of the signature.
3. **The chain, from top to bottom:**

   ```text
   on client dig +short DS example
   on client dig +short DNSKEY example
   on client dig +short DS shop.example
   on client dig +short DNSKEY shop.example
   ```

4. **Not existing, with proof:** `on client dig +dnssec nothing.shop.example`. Read the NSEC lines.
5. **Encryption:** second terminal: `on client tcpdump -n -i eth0 port 53 or port 853`. First: `on client dig www.shop.example`, then `on client dig +tls www.shop.example`.
6. **Transfer:** `on client dig AXFR shop.example @10.0.0.3` fails, `on ns2 dig AXFR shop.example @10.0.0.3` works. How many records does a signed zone have?
7. **The keys:** `ls /etc/netns/ns1/bind/`: `K...key` (public), `K...private` (secret!), `dsset-...` (the DS for the parent), `.signed` (the signed zone).
8. **Split DNS on your own computer** (needs systemd-resolved, the default on Ubuntu). We use an empty interface instead of a VPN:

   ```text
   sudo ip link add wg0 type dummy
   sudo ip addr add 10.8.0.2/24 dev wg0
   sudo ip link set wg0 up
   sudo resolvectl dns wg0 10.8.0.1
   sudo resolvectl domain wg0 '~corp.example'
   resolvectl status wg0
   sudo ip link del wg0
   ```

9. `sudo ./22-dns-advanced/teardown.sh`

## Exercises

**Recall**

1. What does DNSSEC protect, and what not?
2. Which record of the chain stands in the parent zone?
3. Which ports do DoT and DoH use?

**Apply**

4. Which date does `20270301120000` in an RRSIG mean?
5. In the zone file stands `www IN CNAME shop.example` without a dot. What does the server answer?
6. In the lab, add `blog IN CNAME www` to the zone of ns1 and bring it to both servers. (Raise the serial, sign again with the command from the break-fix solution, HUP.)

**Troubleshoot**

7. `dig x.example` gives SERVFAIL, `dig +cd x.example` too. What do you check next?
8. The browser finds `wiki.corp.example` not, `dig` does. The computer is in the office. What could it be?
9. After connecting the VPN, internal names work, but public pages do not open any more. What is wrong with the DNS settings?

**Design**

10. Small company, public zone, no DNS specialist. Own servers or a provider? DNSSEC yes or no?
11. How do you monitor a signed zone?
12. Your company wants to allow DoH only to the own resolver. How?

<details>
<summary>Solutions</summary>

1. It protects against changed or false answers. It does not encrypt, does not hide, and does not protect the web server.
2. The DS record.
3. DoT TCP 853, DoH TCP 443.
4. 1 March 2027, 12:00:00 UTC.
5. The target becomes `shop.example.shop.example.`, which does not exist. The answer contains the CNAME, and the status is NXDOMAIN.
6. Edit `/etc/netns/ns1/bind/db.shop.example`, raise the serial, sign, `sudo systemctl kill -s HUP netlab-named-ns1`. `on client dig +short blog.shop.example` shows the chain www, shop.example, address.
7. Not DNSSEC. `dig +trace`, and ask each authoritative server directly: silent, REFUSED, wrong delegation?
8. The browser uses DoH to a public resolver. Look in its settings, and switch it off by policy.
9. The VPN took over all questions (`~.` or default route), but its DNS server does not answer public names. Use only the route-only domain.
10. A provider with several places. DNSSEC with one click at the same provider is fine. By hand, only with monitoring.
11. End date of the signatures (alarm at less than 7 days), a question through a checking resolver, comparison DS with DNSKEY, the serial of all servers.
12. Browser policy with the own DoH address, block known DoH servers at the firewall, `use-application-dns.net` as NXDOMAIN.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `setup.sh`, then `sudo ./22-dns-advanced/break.sh`.

**What the user reports:** "http://www.shop.example/ does not open: could not resolve host." The web server is running, and the network is fine.

<details>
<summary>Solution</summary>

1. `on client dig www.shop.example`: `status: SERVFAIL`.
2. `on client dig +cd +short www.shop.example`: `shop.example.` (the target of the CNAME) and `10.0.0.80`. So DNSSEC.
3. `on client dig +cd +dnssec +short A shop.example`:

   ```console
   10.0.0.80
   A 13 2 300 20261223073853 20261223063853 56687 shop.example. fowGpg/PDdyipL4m...
   ```

   The first date is the end: 07:38:53. `date -u` shows a later time. The signature has ended. The log says the same: `journalctl -u netlab-unbound -o cat | grep failure`.
4. Repair on ns1: raise the serial in `/etc/netns/ns1/bind/db.shop.example` (otherwise ns2 does not copy), then sign again:

   ```text
   on ns1 dnssec-signzone -P -S -K /etc/bind -d /etc/bind -o shop.example -e now+30d -f /etc/bind/db.shop.example.signed /etc/bind/db.shop.example
   sudo systemctl kill -s HUP netlab-named-ns1
   sudo systemctl kill -s HUP netlab-unbound
   ```

   `-S` finds the keys itself, `-K` where they lie, `-d` where the DS file goes, `-o` name of the zone, `-e` end of the signatures, `-f` output file, `-P` skips a last check. The first HUP loads the zone, the second one empties the cache of the resolver.
5. `on client curl http://www.shop.example/` works.

In real life, the repair is a different one: `dnssec-policy`, so that no human has to remember it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `dig` gives SERVFAIL, `dig +cd` gives an answer. What is the reason?
- The name does not exist
+ The DNSSEC check fails
- The firewall blocks UDP 53
! +cd switches the check off.

? Which flag in the answer shows that DNSSEC was checked successfully?
~ ad
! Authenticated data.

? Where does the DS record of shop.example stand?
- In the zone shop.example
+ In the parent zone example
- In the root zone
! The parent confirms the key of the child.

? What must grow at every change of a zone, so that the secondary copies it? Type the English word for this number.
~ serial
~ serial number
! The first number in the SOA.

? Which TCP port does DNS over TLS use?
= 853
! DoH uses 443.

? What does DNSSEC NOT do?
- Prove that an answer is unchanged
+ Hide your questions from others
- Prove that a name does not exist
! For hiding, you need DoT or DoH.

? What does the sign `~` in `resolvectl domain wg0 '~corp.example'` mean?
- The domain is blocked
+ Questions for this domain go to this line, but it is not added to short names
- All subdomains are ignored
! A route-only domain.

? Who may copy your zone with AXFR?
- Everybody
+ Only your secondary servers
- Only the root server
! The zone is a map of your network.

? Which key signs the other keys of the zone?
+ KSK
- ZSK
- TSIG
! The DS at the parent points to it.

? You move a signed zone to a new provider. What do you remove first and then wait?
- The MX record
+ The DS record at the registrar
- The SOA record
! Otherwise checking resolvers answer SERVFAIL.
```

## Common mistakes

- **Moving a zone with an old DS.**
- **Signatures without monitoring.**
- **Forgetting the serial,** or giving a much too big one by a typing mistake. The secondary then never copies again until you go past it.
- **An open resolver** on a server in the internet.
- **"DNSSEC encrypts."** No.
- **Different answers inside and outside** without documentation.

## In production

- **Route 53, Azure DNS, Cloud DNS, Cloudflare** sign with a click. You still have to enter the DS at the registrar.
- **Private zones** in clouds are split DNS: they answer only inside the connected networks. From your own data centre, you need forwarding (Route 53 Resolver endpoints).
- **Kubernetes:** CoreDNS forwards company domains with an own block in its configuration. Cluster names must not be asked outside.
- **external-dns** and Terraform write the records. So the source is Git, not a web page.

**The two directions have names,** at AWS for example: an **inbound endpoint** takes questions from your data centre to the cloud. An **outbound endpoint**, with a rule, sends questions of the cloud to your company DNS.

## Oral questions

1. *Explain DNSSEC without the word cryptography.* Strong answer: seal, photo at the parent, chain up to the root, proof for "does not exist", does not hide. ([Mental model](#mental-model))
2. *How do you see that a fault is DNSSEC?* Strong answer: SERVFAIL, `+cd`, end date, DS against DNSKEY, some resolvers only. ([When DNSSEC breaks](#when-dnssec-breaks))
3. *How does a change come to the second name server?* Strong answer: serial, NOTIFY, SOA question, IXFR or AXFR over TCP, allow-transfer. ([Primary and secondary](#primary-and-secondary))
4. *DoT or DoH in a company?* Strong answer: same protection, different visibility, policy, internal names. ([Encryption on the way](#encryption-on-the-way-dot-and-doh))
5. *VPN users cannot reach internal names. What do you check?* Strong answer: resolvectl status, server and domain per link, `~`, ping by address. ([Split DNS](#split-dns))

## Cheat sheet

| Task | Command |
| --- | --- |
| Check a zone file | `named-checkzone ZONE FILE` |
| Compare the serials | `dig SOA ZONE +nssearch` |
| Copy the zone | `dig AXFR ZONE @SERVER` |
| Is it DNSSEC? | `dig NAME`, then `dig +cd NAME` |
| Show signatures | `dig +dnssec NAME` |
| Chain | `dig DS ZONE`, `dig DNSKEY ZONE` |
| Encrypted | `dig +tls NAME @SERVER`, `dig +https NAME @SERVER` |
| DNS for one line | `resolvectl dns IF ADDRESS`, `resolvectl domain IF '~DOMAIN'` |

## Primary sources

- [RFC 4033](https://www.rfc-editor.org/rfc/rfc4033), [RFC 4034](https://www.rfc-editor.org/rfc/rfc4034), [RFC 4035](https://www.rfc-editor.org/rfc/rfc4035): DNSSEC
- [RFC 7858: DNS over TLS](https://www.rfc-editor.org/rfc/rfc7858), [RFC 8484: DNS over HTTPS](https://www.rfc-editor.org/rfc/rfc8484)
- [BIND: DNSSEC guide](https://bind9.readthedocs.io/en/latest/dnssec-guide.html), [Unbound documentation](https://unbound.docs.nlnetlabs.nl/)
- [resolvectl(1)](https://man7.org/linux/man-pages/man1/resolvectl.1.html)

```next
You can write your own page in the phone book, copy it, and seal it.
Everything runs now. But at 3 in the morning, a disk is filling up, a line is getting slower, and nobody knows it. How can a network call **you** before the first guest complains?
/networking/24-monitoring/ | Time, logs and monitoring
```
