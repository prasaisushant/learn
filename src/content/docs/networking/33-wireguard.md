---
title: VPN basics and WireGuard
description: What a VPN does, remote access and site-to-site, split and full tunnel, WireGuard keys, AllowedIPs, endpoints, keepalive, MTU, and finding faults in a silent tunnel.
sidebar:
  label: VPN and WireGuard
  order: 33
---

*Tested on Ubuntu 26.04.1 LTS with kernel 7.0 and wireguard-tools 1.0.20250521.*

```story
Mira sits at the pool, on the Wi-Fi called "FREE", and opens the bookkeeping. It lies on a server in the café, behind a router that lets nobody in.
Somebody in the hotel watches the network. He sees that Mira sends **something** to **somewhere**. That is all he will ever learn.
```

```guess
? What does a VPN do with your data?
- It makes you invisible
+ It puts each packet into a locked box and sends it to a place that you trust
- It makes the internet faster
! There are many wrong advertisements about this. You will see exactly what a VPN can do, and what it cannot.
```

## The basics first

### A tunnel through a hostile world

**VPN** means virtual private network. You want to be in the café, but you are far away. So you build a tunnel. What goes in at one end comes out at the other end, and nobody in between can look in.

```scene
title A letter inside a locked box
m laptop 0,0.6 "Mira" "hotel"
h ap 28,0.6 "Hotel Wi-Fi" "hostile" red
i internet 52,0.6 "Internet"
r router 76,0.6 "Café router" "end of tunnel"
s server 100,0.6 "Books" "10.5.0.10"
m .. h
h -- i
i -- r
r -- s
step Mira's laptop writes a normal packet: "To 10.5.0.10". (With the branches, the company got a larger private network.) Such a private address would never arrive over the internet. | | hi m
step So it puts the packet into a **locked box**. On the box stands: "To the router of the café". | | hi m
step The hotel and the internet see only the box. They pass it on, like any other one. | m>h>i>r "locked box" purple | hi h,i
step The router opens the box with its key. Inside is the normal packet. It passes it on. | r>s "to 10.5.0.10" green | hi r
step The answer comes back the same way: into the box, through the tunnel, out of the box. | s>r "answer" green ; r>i>h>m "locked box" purple | hi m
```

### Two kinds

```cards
person | One person to a network | You at home or in a hotel, into the company. **Remote access.**
office | Network to network | Two branches. The computers notice nothing. The routers build the tunnel. **Site-to-site.**
```

### Keys instead of passwords

**WireGuard** is a modern VPN. It is so small that the whole configuration fits on a napkin. Each side has a pair of keys, as you know them from [TLS](/networking/27-tls/): one public and one private.

```scene
title Exchange the public halves. That is the whole registration
a laptop 5,0.5 "Mira" "keeps her private key"
b router 95,0.5 "Café" "keeps its private key"
a -- b
a>b "my public key" blue
b>a "my public key" green
```

After that, both know each other. There is no user name, no password and no login page.

### The most important line

In the configuration of each side stands: "**These addresses live at the other end of the tunnel.**" In WireGuard, it is called `AllowedIPs`.

On Mira's laptop stands: `10.5.0.0/24` lives in the café. So:

- She opens the books at `10.5.0.10`. This belongs to it: **into the tunnel**.
- She opens a news page. This does not belong to it: normally over the hotel Wi-Fi.

```guess
? Mira writes `0.0.0.0/0` in this line, so "all addresses". What happens to the news page?
- It does not open any more
+ It goes through the tunnel, too, and leaves from the café
! "Everything lives at the other end." For the news page, Mira now seems to be sitting in the café. This is a **full tunnel**. The other kind is a **split tunnel**.
```

### Strangely silent

WireGuard has one property that confuses beginners. If something is wrong, for example a wrong key, it says **nothing at all**. No error, no "wrong password". This is on purpose: a thief who knocks shall not even learn that somebody lives here.

For you, it means: do not wait for an error message. Look whether a **handshake** has taken place. If yes, the keys and the way are fine. You will find it below.

:::tip[First visit?]
You know the basics of this subject now. You may go on to [IPsec and OpenVPN](/networking/34-ipsec-and-openvpn/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

You sit in a café and need a file from the office. The office uses private addresses, which nobody can reach from the internet. And the wireless of the café belongs to a stranger. A **VPN** solves both: it lays a private, encrypted cable through the public network.

WireGuard is the youngest and simplest of the well-known VPNs. Its configuration has ten lines. But it has one habit that drives beginners to despair: **if something is wrong, it says nothing. At all.** This page teaches you to find the fault anyway.

## Objectives

After this page you can:

- explain what a VPN does and what it does not do
- choose between remote access and site-to-site, split and full tunnel
- set up WireGuard with keys, and explain every line
- explain the double role of `AllowedIPs`
- find faults in a tunnel that does not say anything

## Prerequisites

- [Routing](/networking/14-routing/)
- [NAT](/networking/23-nat/)
- [TCP performance](/networking/19-tcp-performance/) for MTU and MSS
- [TLS](/networking/27-tls/) for the idea of public and private keys

## Mental model

An **armoured letter in a normal envelope**. The real packet (from 10.99.0.2 to 10.5.0.10) goes into a safe. The safe goes into a normal envelope with public addresses. The post sees only the envelope. At the other end, the gateway opens the safe and sends the real packet on.

```mermaid
flowchart LR
  laptop["laptop<br/>192.168.7.20<br/>wg0: 10.99.0.2"] --- home["home router<br/>(NAT)<br/>198.51.100.7"]
  home --- isp(("internet"))
  isp --- gw["gw<br/>203.0.113.50<br/>wg0: 10.99.0.1"]
  gw --- files["files<br/>10.5.0.10"]
  isp --- branch["branch<br/>203.0.113.90<br/>wg0: 10.99.0.3"]
  branch --- printer["printer<br/>10.6.0.10"]
  laptop -.->|"tunnel, UDP 51820"| gw
  branch -.->|"tunnel, UDP 51820"| gw
```

## In depth

### What a VPN does, and what it does not

**VPN** = virtual private network. It gives: **a way** into a private network, **encryption** on the way, and **proof** who is at the other end.

It does **not** give: protection against viruses, anonymity (the operator of the VPN sees everything now, instead of the café), or encryption behind the end of the tunnel.

| Kind | Who | Example |
| --- | --- | --- |
| **Remote access** (client-to-site) | One person to the network | Laptop, phone |
| **Site-to-site** | Network to network, always on. The computers inside know nothing about it | Branch to headquarters |
| **Clientless** | Only a browser with TLS, a portal shows some applications | For external people |

| | **Full tunnel** | **Split tunnel** |
| --- | --- | --- |
| Through the tunnel goes | Everything, the internet too | Only the company networks |
| Good | The company filter also protects at home; safe in the café | Fast, saves the line of the company |
| Bad | Slow; video conferences go twice through the office | The laptop is in two networks at the same time |

**Everything in the tunnel, and the printer at home is gone.** With a full tunnel, the PC may no longer reach the devices in your own network until you switch the VPN off. If the rules of the company allow it, tick "allow local LAN access", or use a split tunnel.

**A middle way for video meetings:** send only the published media addresses of the meeting service directly, because this traffic is encrypted itself. All the rest stays in the tunnel.

**Everything into the tunnel, except one thing.** The encrypted packets themselves must still go to the VPN server over the normal line. So one route stays outside: only for the public address of the server (`/32`), over the old gateway. Without it, the tunnel would try to go through itself.

### Keys

Each side has a pair: the **private key** stays on the device, the **public key** goes to the others. There are no users, no passwords and no certificates.

```console
$ umask 077
$ wg genkey > laptop.key
$ wg pubkey < laptop.key > laptop.pub
```

`umask 077`: new files are readable only for you. `genkey` invents a private key, `pubkey` calculates the public one from it. Both are 44 characters long and end with `=`.

**Peer** means the other side. WireGuard has no server and no client, only peers.

### The configuration, line by line

`/etc/wireguard/wg0.conf` on the gateway:

```ini
[Interface]
Address = 10.99.0.1/24
ListenPort = 51820
PrivateKey = (private key of the gateway)

# laptop
[Peer]
PublicKey = (public key of the laptop)
AllowedIPs = 10.99.0.2/32

# branch
[Peer]
PublicKey = (public key of the branch)
AllowedIPs = 10.99.0.3/32, 10.6.0.0/24
Endpoint = 203.0.113.90:51820
```

And on the laptop:

```ini
[Interface]
Address = 10.99.0.2/24
PrivateKey = (private key of the laptop)

[Peer]
PublicKey = (public key of the gateway)
AllowedIPs = 10.99.0.0/24, 10.5.0.0/24, 10.6.0.0/24
Endpoint = 203.0.113.50:51820
PersistentKeepalive = 25
```

| Line | Meaning |
| --- | --- |
| `[Interface]` | **I myself** |
| `Address` | My address inside the tunnel |
| `ListenPort` | UDP port on which I wait. Without it: a random one. Enough for a laptop that always starts |
| `[Peer]` | One other side. One block each |
| `PublicKey` | **His** public key. This is his name and his ID card |
| `Endpoint` | Where I find him: public address and port. The gateway does not know it for the laptop, because it changes. At least **one** side needs it |
| `AllowedIPs` | See next section |
| `PersistentKeepalive` | Send a small packet every 25 seconds. See below |

Start and stop: `sudo wg-quick up wg0`, `sudo wg-quick down wg0`. At every boot: `sudo systemctl enable --now wg-quick@wg0`. Further useful lines: `DNS = 10.5.0.53` (use this DNS server while the tunnel is up), `MTU = 1380`, `PostUp = COMMAND`.

### AllowedIPs: one line, two jobs

```scene
title One line, two jobs
o parcel 0,0.5 "Packet out" "to 10.5.0.10"
w lock 50,0.5 "AllowedIPs" "10.5.0.0/24"
t parcel 100,0.5 "Packet in" "from 10.5.0.10"
o -- w
w -- t
o>w "into which tunnel?" blue
t>w "may this sender?" orange
```

This is the most important line of WireGuard, and the name says only half of it.

1. **On the way out, it is a routing table:** "Packets to 10.6.0.0/24? They go to the peer `branch`, encrypted with his key."
2. **On the way in, it is a filter:** "From the peer `branch`, I believe only packets with a sender from 10.99.0.3 or 10.6.0.0/24. Everything else is thrown away."

> **In plain words:** the list says **who lives behind this door**. Letters to these people go to this door. And whoever comes out of this door and gives another name is a liar.

Consequences:

- On the gateway, each laptop gets **only its own address**, `/32`.
- On the laptop, `AllowedIPs` decides about split and full: the company networks, or `0.0.0.0/0, ::/0` for everything.

**OSPF through WireGuard:** WireGuard does not only encrypt, it also **sorts** by `AllowedIPs`. So make **one interface for each neighbour**, with `AllowedIPs = 0.0.0.0/0`. And write `Table = off`, so that `wg-quick` sets no routes. Then OSPF decides about the way. (`224.0.0.5`, the group of OSPF, is contained in 0.0.0.0/0.)

**The leak that many forget: IPv6.** A tunnel with only `0.0.0.0/0` takes only IPv4. If you have IPv6 at home, all those pages still go out **beside** the tunnel, with your home address. Two cures: give the tunnel an IPv6 address and `::/0`, too. Or let the VPN program block IPv6 while it is connected.

**Everything into the tunnel, but how do the encrypted packets get out?** They would go into the tunnel, too, and turn in a circle. `wg-quick` solves it with a second routing table: it puts the new default route into table **51820**, and gives its own encrypted packets a mark, so that they use the normal table. So `ip route` still shows the **old** default route, and you think the tunnel does not work. Look with `ip rule` and `ip route get 1.1.1.1`: there you see `dev wg0`.

Other VPN programs solve the same problem more simply: they add one route for exactly the public address of the VPN server (`/32`) over the normal router. The longest prefix wins, so only these packets stay outside.

More consequences:

- The same network may stand at only **one** peer. If you enter it at a second one, the first one loses it, without a message.
- `wg-quick` also makes the **routes** of the system from this list:

```console
$ ip route
default via 192.168.7.1 dev eth0
10.5.0.0/24 dev wg0 scope link
10.6.0.0/24 dev wg0 scope link
10.99.0.0/24 dev wg0 proto kernel scope link src 10.99.0.2
192.168.7.0/24 dev eth0 proto kernel scope link src 192.168.7.20
```

  The command `wg set` alone does **not** do that.

### Read `wg show`

```console
$ sudo wg show
interface: wg0
  public key: n0tTmzErQLVM+QVA4DoqyQJwAd0JIDS+KNl+tvuMC2Y=
  private key: (hidden)
  listening port: 51820

peer: KJA5weMr9+FtExrfXxeFt0X51nR5A6Qgm1vCnPzc1UE=
  endpoint: 203.0.113.90:51820
  allowed ips: 10.99.0.3/32, 10.6.0.0/24
  latest handshake: 1 second ago
  transfer: 1.50 KiB received, 1.30 KiB sent

peer: NsOhG7dxuuehFO04lU0nItJshMs+5xTeImMoyf22r38=
  endpoint: 198.51.100.7:59912
  allowed ips: 10.99.0.2/32
  latest handshake: 7 seconds ago
  transfer: 1.33 KiB received, 1.50 KiB sent
```

| Line | Meaning |
| --- | --- |
| `public key` (interface) | **My** public key. The other side must have exactly this one |
| `listening port` | My UDP port |
| `endpoint` | Where his last valid packet came from. For the laptop: the public address of its home router, with the port that the NAT chose |
| **`latest handshake`** | Last successful agreement of keys. A new one comes about every 2 minutes, as long as data flow. So **under about 3 minutes and with traffic: healthy.** No line at all: there was none yet. WireGuard only makes one when there is something to send. So send a ping first, then look. **Still nothing: they don't understand each other** |
| `transfer` | Received and sent. "0 B received" with a growing "sent": nobody answers |

### The handshake

Before the first data packet, the two agree on fresh keys: one packet there (148 bytes), one back (92 bytes). While data flows, this repeats about every two minutes, so stolen keys do not open old recordings (**forward secrecy**). The methods are fixed: Curve25519, ChaCha20-Poly1305, BLAKE2s. There is nothing to choose, so nothing to choose wrongly.

### Silent by design

WireGuard does not answer a packet that is not signed with a known key. No "wrong password", no "refused". For a port scan, the port looks as if nobody were there. This is good for security and bad for the search for faults: **wrong key, wrong port, firewall and switched-off computer all look the same.**

### Roaming and keepalive

- **Roaming:** if a **valid** packet comes from a new address, the endpoint is simply changed. In our lab, the home router got a new public address in the middle: the next `curl` went through, and `endpoint` on the gateway showed the new one. So you can change from wireless to mobile, and the SSH session stays.
- **NAT forgets:** the home router deletes a quiet UDP connection, often after 30 to 120 seconds. Then the laptop can still reach the office, but the office cannot reach the laptop. `PersistentKeepalive = 25` on the side **behind the NAT** keeps the way open. Only there: phones save battery without it.

**A name as endpoint is looked up only once,** when the tunnel starts. If the server at home has a changing address and a dynamic DNS name, the tunnel is dead after the change, and WireGuard does not ask again. Let a timer do it: the WireGuard tools bring the script `reresolve-dns.sh` for this. By hand: `sudo wg set wg0 peer KEY endpoint home.example.com:51820`, or restart the tunnel.

### MTU

The envelope costs 60 bytes with IPv4 and 80 with IPv6. That is why `wg0` has the MTU **1420** (1500 minus 80). If the outer way is smaller (a tunnel in a tunnel, mobile networks, or DSL with PPPoE and an IPv6 endpoint: 1420 + 80 = 1500, but only 1492 fit), small things work and big ones hang: `ping` yes, web pages no. Set `MTU = 1380` or lower on both sides, or adjust the MSS on the gateway, as on the page [TCP performance](/networking/19-tcp-performance/).

### The gateway must pass on

Three things are not done by WireGuard:

1. `net.ipv4.ip_forward = 1` on the gateway.
2. The firewall allows UDP 51820 inwards, and forwarding between `wg0` and `lan`:

   ```text
   chain input {
     udp dport 51820 accept
   }
   chain forward {
     ct state established,related accept
     iifname "wg0" oifname "lan" accept
     iifname "lan" oifname "wg0" ip daddr 10.6.0.0/24 accept
   }
   ```

   (Only the lines for WireGuard.) From the tunnel into the office, and from the office into the branch. If the laptop should also reach the branch through the gateway, `forward` needs one more line, because this traffic comes in **and** goes out through the tunnel: `iifname "wg0" oifname "wg0" accept`.
3. **The way back:** the servers in the office must know that `10.99.0.0/24` is behind the gateway. Easy if it is their default gateway. Otherwise: a static route, or NAT on the gateway (then the servers see only its address).

### The other side: network to network

This is the file of the branch router in the lab. Compare it with the one of the gateway:

```ini
[Interface]
Address = 10.99.0.3/24
ListenPort = 51820
PrivateKey = (private key of the branch)

[Peer]
PublicKey = (public key of the gateway)
AllowedIPs = 10.99.0.0/24, 10.5.0.0/24
Endpoint = 203.0.113.50:51820
```

At the branch stand the networks of the **office**, at the office those of the **branch**. Both sides have a fixed public address, so both have `ListenPort` and `Endpoint`, and either can begin. The computers in the branch need nothing: the router is their gateway.

### Find the fault, in this order

| Question | Command | If not |
| --- | --- | --- |
| Is the interface there? | `ip addr show wg0` | `wg-quick up wg0` and read its message |
| **Handshake?** | `wg show` | Next three rows |
| Do my packets go out? | `tcpdump -ni eth0 udp port 51820` | Endpoint missing, wrong name |
| Do they arrive at the other side? | The same there | Firewall, port, port forwarding, provider |
| They arrive, but no answer? | Compare **both public keys** | Key wrong or peer unknown |
| Handshake, but no ping to the tunnel address? | `AllowedIPs` on both sides | |
| Ping to the gateway, but not behind it? | Forwarding, firewall, way back | |
| Ping yes, big data no? | MTU | |

If the kernel allows it, you can make it talk:

```console
$ echo "module wireguard +p" | sudo tee /sys/kernel/debug/dynamic_debug/control
$ sudo dmesg | grep wireguard | tail -2
[ 8908.431884] wireguard: wg0: Sending handshake initiation to peer 12 (203.0.113.50:51820)
[ 8908.435448] wireguard: wg0: Invalid handshake initiation from 198.51.100.7:49808
```

The first line is from the laptop, the second one from the gateway: "somebody came whom I do not know". That is a key problem, not a firewall. With `-p` instead of `+p` you switch it off again. (With Secure Boot, the kernel may refuse this.)

### Extras

- **PresharedKey** in both `[Peer]` blocks: an additional secret, as a reserve against future quantum computers.
- **Users and login:** WireGuard knows only keys. Products such as Tailscale, NetBird or Headscale add login, distribution of keys and direct ways through NAT.
- **WireGuard uses only UDP.** In networks that allow only TCP 443, it does not work. Then OpenVPN over TCP or a TLS VPN is needed.
- **Load a changed file without interruption:** `sudo bash -c 'wg syncconf wg0 <(wg-quick strip wg0)'`. `strip` prints the file without the lines that only `wg-quick` understands (Address, DNS, PostUp). `<(...)` gives the output of a command to another one as if it were a file. All of it needs root, so the whole line runs inside one `bash` with `sudo`. The tunnels stay up. But new **routes** are not made.

## Worked example

**Problem:** "VPN is connected, but I only reach the VPN server, not the file server."

1. On the laptop, `wg show`: handshake 20 seconds ago. Keys, port and firewall outside are fine. **Do not touch them.**
2. `ping 10.99.0.1` works. `ping 10.5.0.10` does not.
3. `ip route get 10.5.0.10`: `via 192.168.7.1 dev eth0`. The packet does not even go into the tunnel.
4. `wg show`: `allowed ips: 10.99.0.0/24`. The office network is missing in the list on the laptop.
5. Add `10.5.0.0/24` in `wg0.conf`, `wg-quick down wg0`, `wg-quick up wg0`. The route appears, the ping works.
6. **If the route had been right:** `tcpdump -ni wg0` on the gateway, then `tcpdump -ni lan`, then the way back from the file server.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. Needed: `sudo apt install wireguard-tools`.

1. `sudo ./33-wireguard/setup.sh`
2. `on laptop curl http://10.5.0.10/` and `on laptop curl http://10.6.0.10/`. The second one goes through **two** tunnels: laptop to gw, gw to branch.
3. `on gw wg show`. Which endpoint does the laptop have, and why not 192.168.7.20?
4. **What does the internet see?** In a second terminal: `on isp tcpdump -ni office udp`. Then curl again. Only UDP between two public addresses.
5. Look at the configuration: `sudo cat /etc/netns/gw/wireguard/wg0.conf` (in the lab, `/etc/netns/gw/` is the `/etc` of gw).
6. **Test the filter:** `on laptop ip addr add 10.99.0.55/32 dev wg0`, then `on laptop ping -c 2 -W 1 -I 10.99.0.55 10.5.0.10`. The gateway throws it away. Remove the address: `ip addr del`.
7. **MTU:** `on laptop ping -c 1 -M do -s 1392 10.5.0.10` works, `-s 1393` does not. (1420 minus 28.)
8. `sudo ./33-wireguard/teardown.sh`

## Exercises

**Recall**

1. What are the two jobs of `AllowedIPs`?
2. Which key do you give to the other side?
3. Why does WireGuard not answer to a wrong key?

**Apply**

4. Write the `[Peer]` block on the gateway for a new phone with 10.99.0.4.
5. Which `AllowedIPs` does the phone need for a full tunnel?
6. Biggest `ping -s` through a tunnel with MTU 1380?

**Troubleshoot**

7. `transfer: 0 B received, 14.8 KiB sent`, no handshake. Name four possible causes.
8. The laptop reaches the office, but after three minutes of rest, the office cannot reach the laptop. Why?
9. After you added a second branch with `AllowedIPs = 10.6.0.0/24`, the first one is dead. Why?

**Design**

10. 80 employees at home, much video. Full or split?
11. Two offices both use 192.168.1.0/24. Can you connect them?
12. A colleague loses the laptop. What do you do, and what must you **not** need to change?

<details>
<summary>Solutions</summary>

1. Out: which peer gets the packet. In: which senders are allowed.
2. The public one.
3. So that nobody can find or test it.
4. `[Peer]`, `PublicKey = (public key of the phone)`, `AllowedIPs = 10.99.0.4/32`.
5. `0.0.0.0/0, ::/0`.
6. 1380 - 28 = 1352.
7. Wrong key on one of the sides, wrong endpoint or port, firewall, port forwarding missing, the other side is off.
8. The NAT has forgotten the entry. `PersistentKeepalive = 25` on the laptop.
9. A network belongs to only one peer. The last entry wins.
10. Split, and only the company networks through the tunnel; protect the laptops themselves.
11. Not directly. Renumber one, or translate the networks with NAT on both sides.
12. Delete its `[Peer]` block on the gateway. Nobody else needs a new key.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `setup.sh`, then `sudo ./33-wireguard/break.sh`.

**What the users report:** (1) "My laptop was reinstalled, and since then the VPN is dead." (2) "From the office, we cannot reach the printer in the branch any more."

<details>
<summary>Solution</summary>

1. `on laptop wg show`: `0 B received`, no handshake. On the gateway, `tcpdump -ni wan udp port 51820` shows that packets arrive. So it is not a firewall: the keys. `on laptop wg show wg0 public-key` prints a new key. On the gateway, the peer with `10.99.0.2/32` still has the old one. Enter the new one:

   ```text
   on gw wg set wg0 peer NEW_KEY allowed-ips 10.99.0.2/32
   ```

   After a few seconds, `curl http://10.5.0.10/` works. Remove the old peer: `on gw wg set wg0 peer OLD_KEY remove`. **And now at once** write the new key into `/etc/netns/gw/wireguard/wg0.conf`, at the peer with 10.99.0.2/32. Otherwise it is lost at the next start, and step 2 is such a start.
2. `on gw ip route get 10.6.0.10`: `via 203.0.113.49 dev wan`. Not into the tunnel! `on gw wg show wg0 allowed-ips`: at the branch, `10.6.0.0/24` is missing. Add it in `/etc/netns/gw/wireguard/wg0.conf` at the branch: `AllowedIPs = 10.99.0.3/32, 10.6.0.0/24`. Then `on gw wg-quick down wg0` and `on gw wg-quick up wg0`: this brings back the route, too.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `AllowedIPs = 10.6.0.0/24` do at a peer?
- It opens the firewall for this network
+ It sends packets for this network to this peer, and accepts only such senders from him
- It gives the peer an address
! Routing and filter in one line.

? Which protocol and usual port does WireGuard use?
- TCP 443
+ UDP 51820
- UDP 500
! The port can be chosen freely.

? You ping through the tunnel. After that, `wg show` still has no line "latest handshake" at this peer. What does this mean?
+ The two sides have never understood each other
- The tunnel is healthy, there was only nothing to send
- The MTU is wrong
! Without traffic, a missing line would be normal. After a ping, it is a fault: check way, port and keys.

? Which side needs PersistentKeepalive?
- The gateway with a public address
+ The side behind the NAT
- Always both
! So that the NAT does not forget the way.

? What is the MTU of wg0 usually? Type the number.
= 1420
! 1500 minus 80 for the envelope with IPv6 outside.

? All traffic of the laptop goes through the VPN, also to the internet. What is this called?
+ Full tunnel
- Split tunnel
- Site-to-site
! AllowedIPs = 0.0.0.0/0, ::/0.

? Someone knocks with an unknown key. What does WireGuard answer?
- "Authentication failed"
- An RST
+ Nothing
! Silent by design.

? You reach the gateway through the tunnel, but not the servers behind it. What do you check?
- The keys
+ Forwarding, firewall and the way back
- The ListenPort
! The handshake works, so the keys are right.

? Which command shows the endpoint and the last handshake? Type it.
~ wg show
~ sudo wg show
~ wg
! Also: `wg show wg0 endpoints`.

? The laptop changes from wireless to mobile. What happens?
- The tunnel breaks and needs a new login
+ The gateway learns the new address from the next valid packet
- The keys must be changed
! Roaming.
```

## Common mistakes

- **Swapping public and private key,** or entering the own public key at the peer.
- **The same key pair on two devices.** The endpoint jumps to and fro, both are unreliable.
- **`AllowedIPs = 0.0.0.0/0` at a laptop on the gateway.** Then the gateway sends everything to this laptop.
- **Only `wg set` and no file:** gone after the restart. `wg showconf wg0` shows the current state.
- **Overlapping networks:** the home network has the same addresses as the office. Choose rare private networks for companies (such as 10.83.0.0/16).
- **Forgetting DNS:** the names of the office are known only to the DNS server there.

## In production

- **Kubernetes:** Cilium and Calico can encrypt the traffic between nodes with WireGuard.
- **Mesh:** with ten sites, everybody has nine peers. Let a tool create the files, or use a hub in the middle.
- **Cloud:** a small machine with WireGuard is a cheap entrance into a VPC. Switch off the "source/destination check" of the machine.
- **Monitoring:** alarm if `latest handshake` of a site is older than 5 minutes (with keepalive).

## Oral questions

1. *What does a VPN protect, and what not?* Strong answer: way, encryption, proof; not anonymity, not behind the end. ([What a VPN does](#what-a-vpn-does-and-what-it-does-not))
2. *Explain AllowedIPs.* Strong answer: both directions, /32 for clients, one network at one peer, routes by wg-quick. ([AllowedIPs](#allowedips-one-line-two-jobs))
3. *The tunnel does not work and there is no error message. How do you proceed?* Strong answer: handshake, tcpdump on both sides, keys, then lists, then routing, then MTU. ([Find the fault](#find-the-fault-in-this-order))
4. *Full or split tunnel?* Strong answer: safety, load, video, mixed networks. ([What a VPN does](#what-a-vpn-does-and-what-it-does-not))
5. *Why does the laptop need a keepalive?* Strong answer: NAT table, time, only behind the NAT. ([Roaming and keepalive](#roaming-and-keepalive))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `wg genkey`, `wg pubkey` | Make keys |
| `wg-quick up wg0`, `down wg0` | Start, stop, with addresses and routes |
| `wg show`, `wg show wg0 endpoints` | State |
| `wg set wg0 peer KEY allowed-ips NET` | Change while running, without routes |
| `wg set wg0 peer KEY remove` | Remove a peer |
| `wg syncconf wg0 <(wg-quick strip wg0)` | Load the file without interruption, without routes |
| `systemctl enable --now wg-quick@wg0` | At boot |
| `tcpdump -ni eth0 udp port 51820` | Does anything arrive? |

## Primary sources

- [WireGuard: quick start](https://www.wireguard.com/quickstart/), [protocol](https://www.wireguard.com/protocol/), [whitepaper](https://www.wireguard.com/papers/wireguard.pdf)
- `man wg`, `man wg-quick`

```next
You can build a tunnel through any hostile network and say what really goes through it.
Mira's largest supplier wants a connection, too. "Of course with IPsec," writes his administrator, and sends a table with 14 fields: DH group 14, PFS, ESP, lifetime... You swallow. After the next page, you will fill it in within five minutes.
/networking/34-ipsec-and-openvpn/ | IPsec and OpenVPN
```
