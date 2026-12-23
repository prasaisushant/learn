---
title: One request, packet by packet
description: "The interview question of all interview questions: what happens when you open a website? ARP, DNS, routing, NAT, TCP, TLS and HTTP in one real capture."
sidebar:
  label: One request, packet by packet
  order: 44
---

*Tested on Ubuntu 26.04.1 LTS with curl 8.18.0 and nginx 1.28.3. All packets on this page come from one real run of the lab.*

```story
A year has passed. A new girl works in the café. She taps on her phone, and a page opens. "How does this really work?" she asks, more to herself.
Mira points at you. You take a napkin and a pen. "Have you got ten minutes?" you ask. "It begins with a shout."
```

```guess
? How many packets are needed to open one tiny web page with a few words?
- 1
- 5
+ More than 30
! In our lab, it is 35. For each one, you know the reason. Let us count them together.
```

## The basics first

### The whole story in one picture

Everything that you have learned is in it. Press slowly, and before each step, ask yourself: "What must happen now?"

```scene
title One second in the life of a phone
p laptop 0,0.6 "You"
s switch 25,0.6 "Switch"
r router 52,0.6 "Router"
d book 52,1.8 "DNS"
w server 100,0.6 "Website"
p -- s
s -- r
r -- d
r -- w
step You press Enter. There is a name, but no number. **DNS** must help. But where is the DNS server? | | hi p
step It is in another street. So: to the router. What is the MAC address of the router? The laptop **shouts** (ARP). | p>s>r "who has .1?" orange | hi p
step The router answers. Now the question to the phone book can go out. | p>s>r>d "number of the page?" purple | hi d
step The answer: 203.0.113.10. | d>r>s>p "203.0.113.10" purple | hi p
step Now the greeting: **SYN**. On the way, the router changes the sender (**NAT**) and notes it in its book. | p>s>r>w "SYN" | hi r
step **SYN, ACK** and **ACK**. The line stands. | w>r>s>p "SYN, ACK" green | hi w
step Mix paint, look at the passport: **TLS**. From now on, nobody can read along. | p>s>r>w "hello, TLS" orange | hi p,w
step And only now, after all this, the sentence that it is about: "**GET /**. The page, please." | p>s>r>w "GET /" | hi w
step The page comes, in pieces, counted and confirmed. You see it. | w>r>s>p "200 + the page" green | hi p
```

### Can you say it without the picture?

Close your eyes and tell the story in your own words. Try to use these nine words, in this order:

```boxes
title Nine words. Each one was a whole page
row
seg name | DNS | purple
seg street | mask | orange
seg shout | ARP | green
seg door | gateway | orange
seg lie | NAT | red
row
seg greeting | TCP | blue
seg secret | TLS | purple
seg wish | HTTP | blue
seg goodbye | FIN | gray
```

If you can do this, you can answer the most famous question of all job interviews: "What happens when you type an address into the browser?" Most people answer it with two sentences. You can talk for an hour.

```guess
? And if it does not work? Which of the nine words do you test first?
- The last one
- All at the same time
+ One in the middle, for example the greeting (TCP)
! Halve the world. If the greeting works, then name, street, shout, door and lie are fine, and you look only at the rest.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Practice exam: CCNA](/networking/90-practice-ccna/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

"What happens when you type an address into the browser and press Enter?" It is the most famous question in job interviews for infrastructure. Weak answers have three sentences. Strong ones show in ten minutes that somebody has understood the whole network.

This page contains nothing new. It puts **everything** from this module together, with one single request in the lab: 0.44 seconds, about 35 packets, and you can explain each one.

## Objectives

After this page you can:

- tell the way of a web request without gaps, at several depths
- assign every packet of a capture to its layer and its purpose
- say what changes at each device on the way, and what stays
- calculate where the time goes
- say for each step what a failure would look like

## Prerequisites

All pages before. If a step is unclear, follow the link at the step.

## Mental model

Ordering by post from a shop in another city: look up the address (**DNS**), find the way out of the house (**routing, ARP**), the post office puts its own sender on the parcel (**NAT**), you check by telephone that somebody is there (**TCP**), agree on a secret language and see an ID (**TLS**), and only then you say what you want (**HTTP**).

```mermaid
flowchart LR
  pc["pc<br/>192.168.10.20"] --- sw1["sw1<br/>VLAN 10"]
  sw1 --- r1["r1<br/>192.168.10.1<br/>NAT: 203.0.113.2"]
  r1 --- isp["isp<br/>203.0.113.1"]
  isp --- dns["dns<br/>198.51.100.53"]
  isp --- fw["fw<br/>192.0.2.1<br/>DNAT: 192.0.2.80"]
  fw --- web["web<br/>10.80.0.80"]
```

## In depth

The command: `curl https://www.shop.example/`. The packets were recorded at the pc. The first number is the time since the packet before.

### Step 0: before anything is sent

1. **Take the address apart:** `https` = port 443 and TLS. `www.shop.example` = the name. `/` = the path.
2. A browser also looks: is the page in the **cache**? Does **HSTS** say "only https"? Is there still an open connection? curl does none of this.
3. **The name:** first the file `/etc/hosts`, then DNS. The order stands in `/etc/nsswitch.conf`. The DNS server stands in `/etc/resolv.conf`: 198.51.100.53, once received by [DHCP](/networking/20-dhcp/).

### Step 1: how do I get to the DNS server? Routing

198.51.100.53 is not in my network 192.168.10.0/24. So: **default route**, to the gateway 192.168.10.1. The computer asks its [routing table](/networking/14-routing/), not the network. No packet yet.

### Step 2: ARP, packets 1 and 2

```console
00:00:00.000000 02:00:00:00:00:01 > ff:ff:ff:ff:ff:ff, ethertype ARP (0x0806), length 42: Request who-has 192.168.10.1 tell 192.168.10.20, length 28
00:00:00.007876 02:00:00:00:00:05 > 02:00:00:00:00:01, ethertype ARP (0x0806), length 42: Reply 192.168.10.1 is-at 02:00:00:00:00:05, length 28
```

The IP address of the gateway is known, its MAC address is not. A question to **all** (`ff:ff:...`), an answer to one. ([ARP](/networking/06-ethernet-and-arp/))

**Notice:** the pc asks for the MAC of the **gateway**, never for the one of the DNS server. That one is not in its network.

The **switch** has learned two things in passing: `:01` is at port 1, `:05` at port 3. Both are in VLAN 10. ([VLANs](/networking/11-vlans/))

### Step 3: DNS, packets 3 to 6

```console
02:00:00:00:00:01 > 02:00:00:00:00:05, ... 192.168.10.20.43787 > 198.51.100.53.53: 26132+ A? www.shop.example. (34)
02:00:00:00:00:01 > 02:00:00:00:00:05, ... 192.168.10.20.43787 > 198.51.100.53.53: 7400+ AAAA? www.shop.example. (34)
02:00:00:00:00:05 > 02:00:00:00:00:01, ... 198.51.100.53.53 > 192.168.10.20.43787: 26132* 1/0/0 A 192.0.2.80 (50)
02:00:00:00:00:05 > 02:00:00:00:00:01, ... 198.51.100.53.53 > 192.168.10.20.43787: 7400 Refused 0/0/0 (34)
```

Two questions at once: IPv4 (`A`) and IPv6 (`AAAA`). The numbers 26132 and 7400 connect question and answer. `*` = the server is responsible for this name itself. For IPv6, our small DNS server says "Refused", because it has no entry and asks nobody else. A normal one would answer "no such record".

In real life, a **resolver** stands here that asks the root, `.example` and the server of the shop, if it does not have the answer in its cache. ([DNS](/networking/21-dns/))

**Look at the addresses:** the target **IP** is the DNS server. The target **MAC** is the gateway. That is the whole idea of layer 2 and 3 in one line.

### Step 4: through the router, and NAT

The same question, recorded behind r1:

```console
203.0.113.2.43787 > 198.51.100.53.53: 26132+ A? www.shop.example. (34)
```

What has r1 done?

1. The frame was for its MAC: unpack it.
2. Target 198.51.100.53: look into the routing table, longest prefix: default route to the provider.
3. **TTL minus one**, 64 becomes 63.
4. **NAT:** 192.168.10.20 becomes 203.0.113.2, and a line goes into the table:

   ```console
   udp      17 29 src=192.168.10.20 dst=198.51.100.53 sport=43787 dport=53 src=198.51.100.53 dst=203.0.113.2 sport=53 dport=43787 mark=0 use=1
   ```

5. A **new frame** with new MAC addresses, after its own ARP for 203.0.113.1.

| | pc to r1 | r1 to isp | isp to fw | fw to web |
| --- | --- | --- | --- | --- |
| **MAC addresses** | `:01` to `:05` | new | new | new |
| **IP source** | 192.168.10.20 | **203.0.113.2** | 203.0.113.2 | 203.0.113.2 |
| **IP destination** (web) | 192.0.2.80 | 192.0.2.80 | 192.0.2.80 | **10.80.0.80** |
| **TTL** | 64 | 63 | 62 | 61 |
| **Ports and data** | equal | equal | equal | equal |

**MAC addresses change at each router. IP addresses stay, except with NAT.** This is the most important table of the whole module.

### Step 5: TCP, packets 7 to 9

```console
192.168.10.20.40194 > 192.0.2.80.443: Flags [S], seq 875165010, win 64240, options [mss 1460,...], length 0
192.0.2.80.443 > 192.168.10.20.40194: Flags [S.], seq 2425965006, ack 875165011, win 65160, options [mss 1460,...], length 0
192.168.10.20.40194 > 192.0.2.80.443: Flags [.], ack 1, win 63, ..., length 0
```

**Handshake:** SYN, SYN-ACK, ACK. 40194 is a random own port. Both say: my biggest segment has 1460 bytes (MTU 1500 minus 40). ([TCP](/networking/18-tcp-and-udp/))

On the way, the firewall `fw` had two tasks: **DNAT** (192.0.2.80 becomes 10.80.0.80) and the question "is a new connection to 443 allowed?" Yes. The rest of the connection goes through as `established`. ([Firewalls](/networking/30-firewalls-and-acls/))

### Step 6: TLS, packets 10 to 15

```console
... 192.168.10.20.40194 > 192.0.2.80.443: Flags [P.], seq 1:1577, ack 1, ... length 1576
... 192.0.2.80.443 > 192.168.10.20.40194: Flags [.], ack 1577, ... length 0
... 192.0.2.80.443 > 192.168.10.20.40194: Flags [P.], seq 1:2404, ack 1577, ... length 2403
... 192.168.10.20.40194 > 192.0.2.80.443: Flags [.], ack 2404, ... length 0
... 192.168.10.20.40194 > 192.0.2.80.443: Flags [P.], seq 1577:1657, ack 2404, ... length 80
... 192.0.2.80.443 > 192.168.10.20.40194: Flags [.], ack 1657, ... length 0
```

tcpdump sees only lengths. `curl -v` tells the content:

1. **Client Hello** (1576 bytes): versions, ciphers, my half of the key, the name `www.shop.example` (**SNI**, readable for everybody), and `ALPN: h2,http/1.1`: I would like HTTP/2.
2. The server in one go (2403 bytes): **Server Hello** with its half of the key, and already encrypted: **certificate**, signature, Finished.
3. The client checks: name fits, date valid, chain up to a root that I trust. Then its own **Finished** (80 bytes).

```console
* SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519MLKEM768 / id-ecPublicKey
* ALPN: server accepted h2
* SSL certificate verified via OpenSSL.
```

Why is the Client Hello so big? `X25519MLKEM768` is a key exchange that is also safe against quantum computers, and needs more than 1100 bytes. That is why it does not fit in one normal packet. (The capture shows 1576 bytes in one piece, because the kernel only splits it later: [offloading](/networking/07-packet-capture/).) ([TLS](/networking/27-tls/), [certificates](/networking/28-certificates/))

**And this can break things.** Some old firewalls and proxies expect the whole Client Hello in **one** packet, and drop the connection if it comes in two. Then a new browser fails where an old one works. The real cure is an update of the firewall. Switching off the new key exchange is only a help for today.

### Step 7: HTTP, packets 16 to 24

From here on, all is encrypted. curl shows the inside:

```console
> GET / HTTP/2
> Host: www.shop.example
> User-Agent: curl/8.18.0
> Accept: */*
>
< HTTP/2 200
< server: nginx/1.28.3
< content-type: text/html
< content-length: 20
```

Between them, two packets with 303 bytes: "session tickets" for a faster start next time. In HTTP/2, both sides first tell their limits (SETTINGS), for example how many requests at once. Request and settings together are only 127 bytes long: HTTP/2 compresses headers. ([HTTP](/networking/26-http/))

What the server writes:

```console
203.0.113.2 - - [23/Dec/2026:10:31:45 +0000] "GET / HTTP/2.0" 200 20 "-" "curl/8.18.0"
```

It sees **203.0.113.2**, the public address of our router. Not the pc.

In real life, this is where the rest begins: load balancer, application, cache, database. And the browser reads the HTML, finds 60 more addresses in it (pictures, scripts, styles), and does the same for each new name.

### Step 8: goodbye, packets 25 to 35

```console
192.0.2.80.443 > 192.168.10.20.40194: Flags [F.], seq 3269, ack 1887, ... length 0
192.168.10.20.40194 > 192.0.2.80.443: Flags [F.], seq 1887, ack 3270, ... length 0
192.0.2.80.443 > 192.168.10.20.40194: Flags [.], ack 1888, ... length 0
```

First TLS says goodbye (small packets of 24 bytes), then TCP with FIN from both sides. In the table of the router, the connection remains as `TIME_WAIT` for two minutes.

### Where does the time go?

```boxes
title Most of the time is not the page. It is the preparation
row
seg DNS | ask | purple
seg TCP | greet | blue
seg TLS | secret, passport | orange
seg HTTP | the page | green
```

```console
$ curl -s -o /dev/null -w 'dns %{time_namelookup} connect %{time_connect} tls %{time_appconnect} first %{time_starttransfer} total %{time_total}\n' https://www.shop.example/
dns 0.074339 connect 0.103715 tls 0.362745 first 0.411620 total 0.435816
```

The values count from the start. So subtract:

| Phase | Time | What |
| --- | --- | --- |
| DNS | 74 ms | Name |
| TCP | 104 - 74 = **30 ms** | One round trip |
| TLS | 363 - 104 = **259 ms** | One round trip, and calculating. (Our lab runs on a slow emulated computer. Normally: a few ms plus the way) |
| Server | 412 - 363 = **49 ms** | Request until the first byte |
| Content | 436 - 412 = **24 ms** | The rest |

**Round trips** decide on long ways: DNS 1, TCP 1, TLS 1.3 1, HTTP 1 = 4. The one for DNS goes only to the resolver, which is usually near. The other three go to the server. With 150 ms there and back, this is 450 ms, even with the thickest line. So: CDN (shorter way), keep connections open, HTTP/3 (TCP and TLS together in one).

### What breaks, and what does it look like?

| Step | Fault | What the user sees |
| --- | --- | --- |
| Cable, VLAN | No link, wrong VLAN | Nothing works. No answer to ARP |
| Address | No DHCP | `169.254...` |
| ARP, gateway | Gateway wrong or off | `Destination Host Unreachable` |
| DNS | Server unreachable, name wrong | `Could not resolve host` |
| Routing | No route | `Network is unreachable`, or timeout |
| NAT | Missing | Timeout: packets go out, answers do not find back |
| Firewall | Drop | **Timeout** at connecting |
| Server program | Not running | **Connection refused** |
| MTU | Black hole | Connection stands, then it hangs at big packets |
| TLS | Expired, wrong name | Certificate error |
| HTTP | | 4xx, 5xx |
| Server slow | | Everything fast up to "first byte" |

You practise this on the page [Troubleshooting](/networking/43-troubleshooting/).

## Worked example

**The answer in an interview, in two minutes:**

> "The browser takes the address apart and first looks into its caches. For the name, it asks DNS: the resolver, which asks root, top-level domain and the authoritative server if needed. Because the resolver is not in my network, my computer sends the packet to the default gateway. For this, it needs its MAC address, by ARP.
>
> With the address, it opens a TCP connection to port 443: SYN, SYN-ACK, ACK. On the way, each router makes a new frame and lowers the TTL. My router also replaces my private address by the public one.
>
> Then TLS: the client says which name it wants, the server shows its certificate, both make a common key. One round trip with version 1.3.
>
> Now the request: GET, with the Host header. Usually it reaches a load balancer first, which ends TLS and chooses a healthy server. The application answers, with status and content.
>
> The browser reads the HTML and gets everything else, over the same connection if possible. **Where would you like me to go deeper?**"

The last sentence is the best one. It shows that you can.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. It is the lab of the page [Troubleshooting](/networking/43-troubleshooting/).

1. `sudo ./43-troubleshooting/setup.sh`
2. Make the caches empty: `on pc ip neigh flush dev eth0`.
3. Second terminal: `on pc tcpdump -ni eth0 -e -ttt`.
4. Third terminal: `on web tcpdump -ni eth0`.
5. `on pc curl -v https://www.shop.example/`
6. **Print or copy the capture, and write beside each packet:** step, layer, why. Only then compare with this page.
7. `on r1 conntrack -L` and `on fw conntrack -L`: follow the connection through both NATs.
8. Call it a second time. Which packets are missing now? (Which cache is responsible?)
9. The times: the command under [Where does the time go?](#where-does-the-time-go).
10. `sudo ./43-troubleshooting/teardown.sh`

## Exercises

**Recall**

1. Which addresses change at a router without NAT, which stay?
2. How many round trips are needed until the first byte, with TLS 1.3?
3. What can a listener in the wireless of a café still see with HTTPS?

**Apply**

4. DNS 5 ms, connect 125 ms, tls 246 ms, first 1450 ms, total 1460 ms. Where is the problem?
5. The packet leaves the pc with TTL 64. What does the web server receive, with three routers between them?
6. What is different if the server is in the same subnet as the pc?

**Troubleshoot**

7. `connect` takes 1.05 seconds instead of 0.05, sometimes. What happens there?
8. `curl` works, but the browser on the same computer does not. Name three differences.
9. In the capture at the pc you see SYN, SYN, SYN, with pauses of one second and more between them. In the capture at the web server nothing arrives. What next?

**Design**

10. The page needs 2 seconds in Australia and 0.2 in Germany. Three suggestions?
11. Draw the way for a request that goes through a CDN.
12. Explain the way to a child of ten, in five sentences, without technical words.

<details>
<summary>Solutions</summary>

1. MAC addresses and TTL change. IP addresses and ports stay.
2. DNS, TCP, TLS, HTTP: four. With an open connection: one.
3. The addresses, times, amounts, the name in the SNI (and DNS, if not encrypted). Not: path, content, password.
4. At the server: 1450 - 246 = 1.2 seconds until the first byte.
5. 61.
6. No gateway: ARP directly for the server, no NAT, TTL stays 64.
7. The first SYN was lost, and after one second it was repeated.
8. Proxy settings, own DNS over HTTPS, cache and HSTS, extensions, HTTP/3 over UDP 443.
9. Look in between: r1 (inside, outside), isp, fw outside, fw inside. Between the last place where you see it and the first where you do not, there is the fault.
10. CDN, TLS 1.3 and HTTP/3, fewer requests; a place in the region.
11. DNS gives the address of the nearest CDN place. TCP and TLS end there. If the page is in the cache: answer. If not: the CDN asks the original server over an own connection.
12. For example: "You want a book from a library in another town. You look up the address in the telephone book. You send a letter, and the postmen pass it on. The library shows you a badge, so that you know it is really the library. Then it sends you the book in a locked box that only you can open."

</details>

## Break-fix scenario

Time limit: 10 minutes, on paper. Four captures, all recorded at the pc. For each one: which step fails, and what are the two most probable causes?

```text
A:  ARP, Request who-has 192.168.10.1 tell 192.168.10.20     (again every second, no reply)

B:  192.168.10.20.51012 > 198.51.100.53.53: A? www.shop.example.
    (again after 5 seconds, no answer)

C:  192.168.10.20.40200 > 192.0.2.80.443: Flags [S]
    192.0.2.80.443 > 192.168.10.20.40200: Flags [R.]

D:  SYN, SYN-ACK, ACK, then
    192.168.10.20.40210 > 192.0.2.80.443: Flags [.], seq 1:1449, length 1448
    (the same again and again)
```

<details>
<summary>Solution</summary>

- **A:** Step 2. The gateway does not answer: router off, wrong gateway address, or the pc is in the wrong VLAN.
- **B:** Step 3. The gateway answers (otherwise there would be ARP), but nothing comes back from DNS: wrong server address, UDP 53 blocked, no route or no NAT behind the gateway.
- **C:** Step 5. RST: reachable, but nobody listens on 443: the program is not running, or runs on another port. (Or a firewall with "reject".)
- **D:** Step 6. Small packets pass, the first **big** one does not: MTU black hole. Test with `ping -M do -s 1472`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the target MAC address of the first DNS packet, if the DNS server is on the internet?
- The one of the DNS server
+ The one of the default gateway
- ff:ff:ff:ff:ff:ff
! MAC addresses are valid only in the own network.

? In which order?
- TCP, DNS, HTTP, TLS
+ DNS, TCP, TLS, HTTP
- TLS, TCP, DNS, HTTP
! First the address, then the connection, then the protection, then the request.

? What changes at every router?
+ MAC addresses and TTL
- IP addresses and ports
- Only the port
! With NAT, also IP addresses.

? The web server writes an address into its log. Whose is it?
- The private one of the pc
+ The public one of the router with NAT
- The one of the DNS server
! The private one never leaves the house.

? What is readable for a listener in the Client Hello? Type the abbreviation for the server name.
~ sni
! Unless Encrypted Client Hello is used.

? "Connection refused" belongs to which step?
- DNS
+ TCP
- HTTP
! An RST came back.

? How many round trips does TLS 1.3 need for a new connection? Type the number.
= 1
~ one
! TLS 1.2 needs two.

? Everything is fast until TLS, then 1.2 seconds until the first byte. Who is slow?
- The line
+ The application on the server
- The DNS server
! The time to first byte minus the TLS time.

? You call the page a second time immediately. Which packets are surely missing?
+ ARP
- TCP handshake
- TLS handshake
! The neighbour table still knows the gateway. curl opens a new connection each time.

? What does the pc do first with the IP address of the server?
- It sends an ARP request for it
+ It compares it with its own network and asks its routing table
- It sends a ping
! Only then does it know which MAC address it needs.
```

## Common mistakes

- **Telling only the application side** ("then the browser sends GET") and forgetting ARP, routing and NAT.
- **Saying that the pc asks for the MAC address of the server.**
- **Mixing up the order of TLS and HTTP.**
- **Reciting without understanding.** Better fewer steps, but each with a reason.

## In production

- **Tracing** in applications (OpenTelemetry) goes on where this page ends: which service needed how many milliseconds?
- **The developer tools of the browser** (F12, Network, Timing) show the same phases for every file.
- **Synthetic monitoring:** `curl -w` every minute from several places gives an excellent alarm.

## Oral questions

1. *What happens when you open a website?* Strong answer: as in the worked example, with an offer to go deeper. ([Worked example](#worked-example))
2. *Which addresses does the packet carry on each section?* Strong answer: the table, MAC per section, NAT twice, TTL. ([Through the router, and NAT](#step-4-through-the-router-and-nat))
3. *The page is slow. How do you find out where the time goes?* Strong answer: phases with curl, subtract, round trips. ([Where does the time go?](#where-does-the-time-go))
4. *Which steps are missing at the second call?* Strong answer: ARP and DNS caches, open connection, session ticket, browser cache. ([Step 0](#step-0-before-anything-is-sent))
5. *How would the same look with IPv6?* Strong answer: neighbour discovery instead of ARP, no NAT, AAAA, router advertisements. ([IPv6](/networking/13-ipv6/))

## Cheat sheet

| Step | Protocol | Layer | Test |
| --- | --- | --- | --- |
| 1 | Routing decision | 3 | `ip route get ADDRESS` |
| 2 | ARP | 2 | `ip neigh` |
| 3 | DNS, UDP 53 | 7 | `dig NAME` |
| 4 | Forwarding, NAT | 3 | `traceroute`, `conntrack -L` |
| 5 | TCP handshake | 4 | `nc -vz HOST 443` |
| 6 | TLS | 6 | `openssl s_client` |
| 7 | HTTP | 7 | `curl -v` |

## Primary sources

- [RFC 1812: requirements for routers](https://www.rfc-editor.org/rfc/rfc1812), [RFC 9293: TCP](https://www.rfc-editor.org/rfc/rfc9293), [RFC 8446: TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446), [RFC 9113: HTTP/2](https://www.rfc-editor.org/rfc/rfc9113)
- [What happens when: a collective long answer](https://github.com/alex/what-happens-when)
- `man curl`, section `--write-out`

```next
You can tell the whole story, from the finger to the server and back. Look at the first page again: it is not magic any more.
Now find out how good you really are. The first practice exam has 60 questions.
/networking/90-practice-ccna/ | Practice exam: CCNA
```
