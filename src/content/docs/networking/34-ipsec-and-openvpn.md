---
title: IPsec and OpenVPN
description: AH and ESP, transport and tunnel mode, IKEv2 phases, proposals, traffic selectors, NAT traversal, strongSwan, Cisco IOS site-to-site, and OpenVPN with certificates.
sidebar:
  label: IPsec and OpenVPN
  order: 34
---

*Tested on Ubuntu 26.04.1 LTS with strongSwan 6.0.4 and OpenVPN 2.7.0. The Cisco parts come from the documentation of Cisco. We did not run them.*

```story
Two administrators, two firewalls from different makers, one phone call. "I have entered everything exactly as you did," says the one. "Me too," says the other.
The tunnel does not come up. After two hours, they find it: one chose group **14**, and the other one group **19**. One number. Two hours.
```

```guess
? Two people want to talk in secret. What must they agree on **before** the first secret word?
- Nothing
+ On the method, and on how they recognise each other
- On the subject
! And exactly this is all that IPsec configuration is about. The rest is only many names for it.
```

## The basics first

### The same idea, only older and with more settings

You know the tunnel from [WireGuard](/networking/33-wireguard/): the normal packet goes into a locked box. **IPsec** does the same. WireGuard has one fixed set of locks. With IPsec, you **choose** the locks, and both sides must choose the same.

Why does anybody still use it? Because **every** firewall in the world knows it. If you connect with another company or with a cloud, it is nearly always IPsec.

### Two steps

```scene
title First they meet, then they work
a firewall 5,0.5 "Firewall A" "your side"
b firewall 95,0.5 "Firewall B" "supplier"
a -- b
step **Step 1: the meeting.** "Which methods do you know?" "These." They agree. (**AES** is the lock. The **group** says how large the numbers are with which they mix paint in a moment.) | a>b "AES, group 14?" ; b>a "yes" green | hi a,b
step They mix paint, as in TLS, and so they have a common secret. | a>b purple ; b>a "paint" purple | hi a,b
step Then they show their ID: the same secret word (**pre-shared key**) or a certificate. | a>b "it is me" orange ; b>a "me too" orange | hi a,b
step **Step 2: the work.** "Which networks may talk with each other?" "Mine 10.1.0.0/16, yours 10.2.0.0/16." | a>b "10.1 to 10.2?" ; b>a "agreed" green | hi a,b
step Now the locked boxes travel. | a>b "locked box" purple | hi b
```

The names for this:

| In our story | The real word |
| --- | --- |
| The meeting | **IKE**, or phase 1 |
| The work | **ESP**, or phase 2 |
| What was agreed | **SA**, security association |
| Which networks may talk | **Traffic selector**, also proxy ID or interesting traffic |

### The one sentence that saves you two hours

> Both sides must have **the same** methods and **mirrored** networks.

Mirrored means: what is "mine" on one side is "yours" on the other:

```boxes
title The two forms side by side
row Your side
seg mine: 10.1.0.0/16 | | blue
seg yours: 10.2.0.0/16 | | green
seg AES-256, group 14 | same | gray
row The supplier
seg mine: 10.2.0.0/16 | | green
seg yours: 10.1.0.0/16 | | blue
seg AES-256, group 14 | same | gray
```

```guess
? Step 1 works, step 2 fails. Where do you look **first**?
- At the internet line
- At the secret word
+ At the networks, and at the methods of step 2
! If step 1 works, the line, the secret word and the first methods must be right. You have just excluded half of the 14 fields.
```

### And OpenVPN?

A third VPN. It looks like a normal web connection from outside (it uses TLS and can use port 443). So it gets through nearly everywhere, even in hotels that block everything else. It is slower than the others, but for that, very patient.

```cards
star | WireGuard | Small, fast, modern. Good if both ends are yours.
office | IPsec | Every firewall knows it. Good between companies.
laptop | OpenVPN | Gets through nearly everywhere. Good for people who travel.
```

:::tip[First visit?]
You know the basics of this subject now. You may go on to [Tunnels and overlays](/networking/35-tunnels-and-overlays/) and come back later for the rest of this page. Or read on, if you are curious. From here on, it goes deeper.
:::

## Why this matters

WireGuard is nice, but the partner company has a firewall of vendor A, you have one of vendor B, and the cloud has a "VPN gateway". They all speak one common language: **IPsec**. Almost every connection between two companies uses it.

IPsec has a bad reputation: hundreds of options, and both sides must choose the same ones. A typical evening: two administrators on the phone, "phase 1 is up, phase 2 is not". After this page you know what that means and which line is wrong.

## Objectives

After this page you can:

- explain the parts of IPsec: IKE, ESP, AH, SA
- distinguish transport and tunnel mode
- follow the two phases and read their messages
- find the typical faults: proposal, secret, traffic selectors, ports
- explain a site-to-site configuration on strongSwan and Cisco IOS
- set up OpenVPN and say when it is the better choice

## Prerequisites

- [VPN basics and WireGuard](/networking/33-wireguard/)
- [TLS](/networking/27-tls/) and [certificates](/networking/28-certificates/)
- [NAT](/networking/23-nat/)

## Mental model

Two embassies want to exchange secret letters.

1. **First the ambassadors meet** in a room without windows. They check each other's ID and agree on how to talk safely. (**IKE, phase 1**)
2. In this room, they agree on the rules for the **letters**: which lock, which key, which departments may write. (**Phase 2**)
3. From now on, the messengers run with locked boxes. (**ESP**)
4. After an hour, new keys. (**Rekeying**)

```mermaid
sequenceDiagram
  participant A as gw1: 203.0.113.1
  participant B as gw2: 198.51.100.1
  A->>B: IKE_SA_INIT: proposals, key exchange (UDP 500)
  B->>A: IKE_SA_INIT: chosen, key exchange
  Note over A,B: From here on encrypted
  A->>B: IKE_AUTH: who I am, proof, networks (UDP 4500)
  B->>A: IKE_AUTH: who I am, proof, networks
  Note over A,B: Both SAs are up
  A->>B: ESP: the packets of the users
  B->>A: ESP
```

## In depth

### The parts

| Part | Task | On the cable |
| --- | --- | --- |
| **IKE** (Internet Key Exchange), today version 2 | Check each other, agree on keys | UDP **500**, with NAT UDP **4500** |
| **ESP** (Encapsulating Security Payload) | Carries the data: **encrypted**, and protected against changes | IP protocol **50** (no TCP, no UDP, **no ports**) |
| **AH** (Authentication Header) | Only protects against changes, **no encryption**. Does not get through NAT. Rare today | IP protocol **51** |
| **SA** (security association) | The agreement: these keys, this method, for this direction. Data need **two**, one per direction | Found by its number, the **SPI** |

| | **Tunnel mode** | **Transport mode** |
| --- | --- | --- |
| Packed is | The whole packet, with a new IP header | Only the content, the old IP header stays |
| Use | **Between networks** (gateways) | Between two computers, or around GRE |

```text
Tunnel:    [new IP][ESP][ old IP | TCP | data ][end of ESP]
Transport: [old IP][ESP][          TCP | data ][end of ESP]
```

### Phase 1: IKE SA

Both sides must agree on:

| | Remember: **HAGLE** | In the lab |
| --- | --- | --- |
| **H** | Hash: against changes | `prfsha384` |
| **A** | Authentication: how do we prove who we are? | `psk` = pre-shared key. Better: certificates |
| **G** | Group: Diffie-Hellman, how a common key is made | `ecp384` (= group 20) |
| **L** | Lifetime. (Only IKEv1 agrees on it. With **IKEv2**, each side decides for itself and renews by its own clock) | 4 hours, option `rekey_time` |
| **E** | Encryption | `aes256gcm16` |

In IKEv1, the lifetime is the exception: it need not be equal. The two sides take the **shorter** one. The other four and the key must fit.

**PRF** (pseudorandom function): makes the keys out of the common secret. And where is the hash for the data? AES-**GCM** already protects against changes. Only with older methods such as AES-CBC do you need a separate one: `aes256-sha256-ecp384`.

The **group** has a number, and strongSwan has its own names:

| Group | Name | |
| --- | --- | --- |
| 1, 2, 5 | modp768, modp1024, modp1536 | No longer |
| 14 | modp2048 | Minimum |
| 19, 20, 21 | ecp256, ecp384, ecp521 | Good, elliptic curves |
| 31 | x25519 | Good and fast |

Together, this is a **proposal**. If the lists of both sides have nothing in common, nothing works. Use today: AES-GCM or AES-256 with SHA-256 and more, group 14 (2048 bit) as the minimum, better 19, 20, 21 or 31. **No longer:** DES, 3DES, MD5, SHA-1, groups 1, 2, 5.

IKEv1 (old) has six messages in "main mode" or three in the unsafe "aggressive mode". IKEv2 needs four in all. Take v2. In IKEv1, phase 2 is called "quick mode".

**Why is aggressive mode unsafe?** The name of the group goes out in clear text. With it goes a hash that was made with the shared password, and all this before the other side has proved who it is. An attacker records it and then tries passwords at home, millions per second, without anybody noticing.

### Phase 2: the child SA

Here it is about the data: the method for ESP, and above all the **traffic selectors**: from which network to which network? In old words: "interesting traffic", "crypto ACL", "proxy IDs".

**How many SAs?** With a crypto ACL, **each line** (each pair of networks) gets its own pair, one SA for each direction. So 6 lines make 12 SAs. Fewer: put the networks together into bigger ones, or use a tunnel interface (route-based), which needs only one pair.

They must be **mirror images**:

| | gw1 | gw2 |
| --- | --- | --- |
| local | 10.1.0.0/24 | **10.2.0.0/24** |
| remote | 10.2.0.0/24 | **10.1.0.0/24** |

**PFS** (perfect forward secrecy): a new Diffie-Hellman for each renewal. One side with, the other without: a famous fault, which appears only at the first renewal, an hour later. Why this delay? In IKEv2, the first child SA uses the keys of phase 1, and only the renewal makes its own exchange. (In IKEv1, phase 2 fails at once.) PFS costs some computing time at each renewal.

### The configuration with strongSwan

`/etc/swanctl/swanctl.conf` on gw1:

```text
connections {
  office {
    version = 2
    local_addrs = 203.0.113.1
    remote_addrs = 198.51.100.1
    proposals = aes256gcm16-prfsha384-ecp384
    dpd_delay = 10s
    local {
      auth = psk
      id = 203.0.113.1
    }
    remote {
      auth = psk
      id = 198.51.100.1
    }
    children {
      lan {
        local_ts = 10.1.0.0/24
        remote_ts = 10.2.0.0/24
        esp_proposals = aes256gcm16-ecp384
        start_action = trap
        dpd_action = trap
      }
    }
  }
}
secrets {
  ike-office {
    id-1 = 203.0.113.1
    id-2 = 198.51.100.1
    secret = "a-long-random-secret-only-for-the-lab"
  }
}
```

| Line | Meaning |
| --- | --- |
| `office`, `lan` | Names, free to choose |
| `version = 2` | Only IKEv2 |
| `local_addrs`, `remote_addrs` | The public addresses of the two gateways |
| `proposals` | Phase 1 |
| `dpd_delay` | **Dead peer detection:** if it is quiet for 10 seconds, ask "are you still there?" |
| `auth = psk`, `id` | How to prove, and the name that is shown. **The ID must fit the expectation of the other side** |
| `children` | Phase 2 |
| `local_ts`, `remote_ts` | Traffic selectors |
| `start_action = trap` | Build the tunnel when the first packet for it comes. `start` = at once |
| `esp_proposals = aes256gcm16-ecp384` | Methods for phase 2. **With a group at the end (`ecp384`), PFS is on, without it, off** |
| `dpd_action = trap` | If the other side is dead: remove the tunnel and wait for the next packet, then build again |
| `secrets`, `ike-office` | A secret for IKE. After `ike-`, any name. `id-1`, `id-2`: it counts for these two IDs |

Load with `swanctl --load-all`.

### Read the state

```console
$ sudo swanctl --list-sas
office: #1, ESTABLISHED, IKEv2, 783df136ebcda3ba_i* a06f7608aa7e080a_r
  local  '203.0.113.1' @ 203.0.113.1[4500]
  remote '198.51.100.1' @ 198.51.100.1[4500]
  AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384
  established 14s ago, rekeying in 13635s
  lan: #2, reqid 1, INSTALLED, TUNNEL, ESP:AES_GCM_16-256
    installed 14s ago, rekeying in 3525s, expires in 3946s
    in  cebfc0db,     84 bytes,     1 packets,    13s ago
    out c2c2f82d,     84 bytes,     1 packets,    13s ago
    local  10.1.0.0/24
    remote 10.2.0.0/24
```

| Line | Meaning |
| --- | --- |
| `office: #1, ESTABLISHED, IKEv2, ..._i* ..._r` | **Phase 1 is up.** The two long numbers identify the conversation: `i` = who started, `r` = who answered, `*` = I am this one |
| `local`, `remote` | ID in quotes, then address and port |
| `AES_GCM_16-256/...` | Method that was chosen |
| `established`, `rekeying in` | Since when, seconds until new keys |
| `lan: #2, ... INSTALLED, TUNNEL` | **Phase 2 is up**, tunnel mode. `reqid` connects it with the rules in the kernel |
| `expires in` | Hard end, if the renewal fails |
| **`in`, `out`** | SPI, bytes, packets, last one. **Look here first:** out grows and in stays 0? Then nothing comes back |
| `local`, `remote` | The networks |

In the kernel, where the work is done: `ip xfrm state` (the SAs, **with the keys**: never paste this in a ticket) and `ip xfrm policy` (which networks go into the tunnel).

> A surprise: here there is **no interface**, and `ip route` does not show the tunnel. The policy catches the packets. (This is called **policy-based**. There is also a **route-based** way with an interface, `ip link add ... type xfrm`, on Cisco: **VTI**, virtual tunnel interface. It is easier to understand and can carry OSPF.)

So where is it? The kernel has a list of policies:

```console
$ sudo ip netns exec gw1 ip xfrm policy
src 10.1.0.0/24 dst 10.2.0.0/24 
	dir out priority 375423 
	tmpl src 203.0.113.1 dst 198.51.100.1
		proto esp spi 0xc168a1e9 reqid 1 mode tunnel
src 10.2.0.0/24 dst 10.1.0.0/24 
	dir fwd priority 375423 
	tmpl src 198.51.100.1 dst 203.0.113.1
		proto esp reqid 1 mode tunnel
src 10.2.0.0/24 dst 10.1.0.0/24 
	dir in priority 375423 
	tmpl src 198.51.100.1 dst 203.0.113.1
		proto esp reqid 1 mode tunnel
```

(Shortened: lines with `socket` belong to the VPN program itself.)

| Part | Meaning |
| --- | --- |
| `src`, `dst` (first line) | The traffic selector: whom does this policy catch? |
| `dir out` | Packets that go out: **encrypt** |
| `dir in`, `dir fwd` | Packets that come in for the gateway itself, or that it passes on: they **must** have come encrypted, otherwise away with them |
| `priority` | With several fitting policies, the smaller number counts |
| `tmpl src ... dst ...` | How to pack: the new outer addresses |
| `proto esp`, `mode tunnel` | Method and mode |
| `spi` | The number of the agreement in use |
| `reqid` | Joins this policy with its SA |

And strongSwan puts a small helper into its own routing table:

```console
$ sudo ip netns exec gw1 ip route show table 220
10.2.0.0/24 via 203.0.113.254 dev wan proto static src 10.1.0.1 
```

`src 10.1.0.1`: if the **gateway itself** sends something there, it takes its inner address as the sender. So it fits the selector.

### On the cable

```console
203.0.113.1.500 > 198.51.100.1.500: isakmp 2.0 msgid 00000000: parent_sa ikev2_init[I]:
203.0.113.1.4500 > 198.51.100.1.4500: NONESP-encap: isakmp 2.0 msgid 00000001: child_sa  ikev2_auth[I]:
203.0.113.1 > 198.51.100.1: ESP(spi=0xc2c2f82d,seq=0x1), length 120
```

First the start on port 500 (`isakmp` is the old name of IKE). `ikev2_init` = the first exchange, `ikev2_auth` = the proof; it also builds the first child SA. `[I]` = from the one who started, `[R]` = from the one who answers. `msgid` = number of the question. (`parent_sa` and `child_sa` do not help much: tcpdump writes `child_sa` for every exchange after the first one.) Then ESP: only SPI, a sequence number, and length. Networks, ports and content are invisible.

**Why 4500 without any NAT here?** strongSwan always moves there after the first exchange, just in case. `NONESP-encap` is a mark on this port: "this is IKE and not data". The data themselves stay plain ESP, as long as there is no NAT.

**The sequence number** protects against repeating (**anti-replay**): the receiver accepts only numbers in a window, at Cisco normally the last 64. A side effect: if QoS **after** the encryption lets voice go first, the big packets arrive so late that they fall out of the window and are thrown away. Then make the window larger: `crypto ipsec security-association replay window-size 1024`.

A second cure for this: put the packets in order (QoS) **before** they are encrypted, on the tunnel interface. Then they are numbered in the order in which they leave. Or give each class its own SA, so that each has its own numbers. Switching the protection off is only the last way.

**Encryption costs processor time.** Each router has a second, smaller number for VPN in its data sheet. If the CPU is at 99 % during a speed test through the tunnel, you have found the limit. Cures: a device with special hardware for it, AES-GCM if the hardware supports it, or less traffic in the tunnel.

### NAT traversal

ESP has no ports, so a NAT for many computers cannot tell them apart. (And AH protects even the addresses in the IP header. NAT changes them, so AH never gets through.) IKE notices a NAT on the way and packs ESP into **UDP 4500** (NAT-T). Therefore the firewall must let through: **UDP 500, UDP 4500, and protocol 50**.

### NAT exemption: the forgotten rule

```scene
title The packet must reach the tunnel with its real sender
p laptop 0,0.5 "PC" "10.1.0.5"
f firewall 50,0.5 "Firewall"
t lock 100,0.5 "Tunnel" "only for 10.1 to 10.2"
p -- f
f -- t
step The PC sends to the supplier. The firewall does what it always does: it changes the sender to the public address. | p>f "from 10.1.0.5" | hi f
step Now the sender is not 10.1 any more. The tunnel says: "Not for me." The packet goes unprotected into the internet and dies. | f>t "from 203.0.113.7" red | hi t
step You add an exception: "To 10.2: do **not** change the sender." Now it fits. | f>t "from 10.1.0.5" green | hi t
```

The gateway usually translates everything that goes to the internet to its public address. If it also translates the packets for the tunnel, their sender no longer fits the traffic selector, and they go unencrypted to the internet or nowhere. The rule for NAT needs an exception: "not for 10.2.0.0/24".

With nftables, the exception stands **before** the translation:

```text
chain postrouting {
  type nat hook postrouting priority srcnat;
  oifname "wan" ip daddr 10.2.0.0/24 accept
  oifname "wan" masquerade
}
```

`accept` here means: done, don't change anything. At Cisco, the access list of the NAT rule says who is translated. `deny` means "not this one":

```text
ip access-list extended NAT-LIST
 10 deny ip 10.1.0.0 0.0.0.255 10.2.0.0 0.0.0.255
 20 permit ip 10.1.0.0 0.0.0.255 any
ip nat inside source list NAT-LIST interface GigabitEthernet0/0 overload
```

(Our lab has no NAT, so you do not meet this fault there.)

### Error messages

Real messages from the lab, with `swanctl --initiate --child lan`:

| Message | Phase | Meaning |
| --- | --- | --- |
| No answer, retransmits | 1 | Not reachable: firewall, wrong address |
| **`NO_PROPOSAL_CHOSEN`** after `IKE_SA_INIT` | 1 | Methods do not fit |
| **`AUTHENTICATION_FAILED`** after `IKE_AUTH` | 1 | Secret, certificate or **ID** wrong |
| **`TS_UNACCEPTABLE`** | 2 | The networks are not mirror images. `keeping IKE_SA`: phase 1 stays |
| `NO_PROPOSAL_CHOSEN` later | 2 | ESP method or PFS |
| All up, `in` = 0 | Data | Firewall for ESP, NAT exemption, way back, firewall behind |

**The first messages come through, but `IKE_AUTH` never does?** With certificates, this message is large and is cut into IP fragments. Some networks throw fragments away. The cure: **IKEv2 fragmentation** (RFC 7383) on both sides. Then IKE itself cuts the message into small ones. Smaller certificates (elliptic curves) help, too.

**The side that refuses knows more.** For safety, it sends only a short word. In its own log stands the reason. So always ask for the log of the **other** side.

## On Cisco devices

A site-to-site VPN with IKEv2 and a tunnel interface, on R1:

```text
crypto ikev2 proposal PROP
 encryption aes-gcm-256
 prf sha384
 group 20
crypto ikev2 policy POL
 proposal PROP
crypto ikev2 keyring KEYS
 peer R2
  address 198.51.100.1
  pre-shared-key LAB-SECRET
crypto ikev2 profile IKE
 match identity remote address 198.51.100.1 255.255.255.255
 authentication remote pre-share
 authentication local pre-share
 keyring local KEYS
crypto ipsec transform-set ESP-SET esp-gcm 256
 mode tunnel
crypto ipsec profile TUNNEL
 set transform-set ESP-SET
 set ikev2-profile IKE
 set pfs group20
interface Tunnel0
 ip address 10.255.0.1 255.255.255.252
 tunnel source GigabitEthernet0/0
 tunnel destination 198.51.100.1
 tunnel mode ipsec ipv4
 tunnel protection ipsec profile TUNNEL
ip route 10.2.0.0 255.255.255.0 Tunnel0
```

Read it in blocks: methods for phase 1; when to use them; the secret; who the other side is and how to prove; **transform set** = methods for phase 2; both together in a profile; the tunnel interface uses it; and a normal route into the tunnel.

**Where are the networks?** This is the route-based way. With a tunnel interface, the traffic selector is "everything to everything" (0.0.0.0/0), and the **route** decides what goes in. The other side must also be route-based. With a partner such as our strongSwan example, with fixed networks, you would need fitting selectors or a **crypto map** (the older, policy-based way of Cisco: an access list says which networks go into the tunnel), otherwise: `TS_UNACCEPTABLE`.

| Command | Shows |
| --- | --- |
| `show crypto ikev2 sa` | Phase 1. Good: `READY` |
| `show crypto isakmp sa` | Phase 1 for IKEv1. Good: `QM_IDLE` (quick mode idle: phase 1 is ready and waits). `MM_NO_STATE`: nothing agreed: neighbour not reachable, UDP 500 blocked, or methods do not fit. `MM_KEY_EXCH`: keys exchanged, but the login fails, usually a **wrong pre-shared key** |
| `show crypto ipsec sa` | Phase 2. Look at `#pkts encaps` (packed) and `#pkts decaps` (unpacked) |

**Phase 1 for the old IKEv1,** because you still meet it (typical form, not run by us):

```text
crypto isakmp policy 10
 encryption aes 256
 hash sha256
 authentication pre-share
 group 14
 lifetime 86400
crypto isakmp key Kx7pQ2 address 198.51.100.1
```

Method, hash, kind of login, Diffie-Hellman group, and the life time in seconds. The last line is the shared secret for this one neighbour.

**One word for everything:** `show crypto session`. `UP-ACTIVE` = both phases stand. `UP-IDLE` = phase 1 stands, but there is no phase 2. `DOWN-NEGOTIATING` = phase 1 is being tried. `DOWN` = nothing.

`encaps` grows and `decaps` does not: your packets go out, nothing comes back.

Older configurations use a **crypto map** on the interface with an access list for the networks. Remote access from Cisco is called Secure Client (earlier AnyConnect), mostly over TLS. **GRE over IPsec** and **DMVPN** (many branches build direct tunnels among each other) carry routing protocols; see [tunnels and overlays](/networking/35-tunnels-and-overlays/).

**The crypto map is written, and nothing happens?** It must also be put on the **outer** interface:

```text
R1(config)# interface GigabitEthernet0/0/0
R1(config-if)# crypto map VPNMAP
```

At its end, `show crypto map` lists the interfaces that use it. An empty list means: it hangs nowhere.

## OpenVPN

OpenVPN uses **TLS**, as in the browser, and runs as a normal program.

| | WireGuard | IPsec | OpenVPN |
| --- | --- | --- | --- |
| Way | UDP, one port | UDP 500, 4500, ESP | UDP **1194**, or **TCP 443** |
| Proof | Keys | Secret, certificates, EAP | Certificates, user and password, MFA |
| Speed | Very high | Very high (hardware) | Lower; since 2.6, much better with **DCO** (data channel offload: the kernel encrypts, not the program) |
| Strength | Simple | Everybody speaks it, built into systems | Gets through almost every firewall, sends routes and DNS to the client |
| Weakness | No users, only UDP | Complicated | Many options |

The server in the lab:

```text
port 1194
proto udp
dev tun0
topology subnet
server 10.98.0.0 255.255.255.0
push "route 10.1.0.0 255.255.255.0"
ca root.pem
cert vpn.chain.pem
key vpn.key
dh none
remote-cert-tls client
data-ciphers AES-256-GCM:CHACHA20-POLY1305
keepalive 10 60
```

| Line | Meaning |
| --- | --- |
| `dev tun0` | **tun** = layer 3, IP packets. **tap** = layer 2, whole Ethernet frames |
| `topology subnet`, `server ...` | One common network, addresses for the clients come from here |
| `push "route ..."` | Tell the client: this network goes through the tunnel. `push "redirect-gateway def1"` = full tunnel |
| `ca`, `cert`, `key` | As on the page [Certificates](/networking/28-certificates/) |
| `dh none` | Only modern key exchange with elliptic curves |
| `remote-cert-tls client` | Accept only certificates for clients |
| `data-ciphers` | Allowed methods |
| `keepalive 10 60` | Ask every 10 s, after 60 s without an answer, start again |

**What does `def1` mean?** The server does not delete your default route. It adds two halves: `0.0.0.0/1` and `128.0.0.0/1`. Together they cover all addresses. And because `/1` is more exact than `/0`, they win. When the tunnel ends, they disappear, and the old route works again.

**A lock before the lock: `tls-crypt`** (older: `tls-auth`). All clients share one more key. The server throws away every packet without the right mark, silently and **before** the TLS handshake. So scanners get no answer, and holes in TLS are harder to reach. `tls-crypt` also encrypts the handshake. It does not replace the certificates, because the key is the same for everybody.

The client has `client`, `remote 203.0.113.1 1194`, `nobind` (no fixed own port), and very important: `remote-cert-tls server` and `verify-x509-name vpn.shop.example name`. Without these, any other client with a valid certificate could play the server.

**Two people are thrown out in turns, every minute?** They use the **same** certificate. OpenVPN knows a client by the name inside it (CN), and the second one pushes out the first. The option `duplicate-cn` allows it, but then you can neither tell them apart nor lock only one. Give each device its own certificate.

**A laptop is stolen.** Its certificate is still valid. Revoke it (with easy-rsa: `./easyrsa revoke anna`, then `./easyrsa gen-crl`). But the server looks at this list only if its configuration says so: `crl-verify crl.pem`. Without this line, the thief still gets in.

**A whole network behind an OpenVPN client** needs two lines at the server, because two parts must know the way:

- `route 192.168.70.0 255.255.255.0` in the server configuration: the **kernel** sends packets for this network to OpenVPN.
- `iroute 192.168.70.0 255.255.255.0` in the file of this client (in the folder of `client-config-dir`): **OpenVPN** knows which client has this network.

If `iroute` is missing, the log says `bad source address from client`, and the packets are dropped.

The last line of the log at success:

```text
Initialization Sequence Completed
```

And the routes that came from the server:

```console
$ ip route
default via 192.0.2.254 dev eth0
10.1.0.0/24 via 10.98.0.1 dev tun0 metric 200
10.98.0.0/24 dev tun0 proto kernel scope link src 10.98.0.2
192.0.2.0/24 dev eth0 proto kernel scope link src 192.0.2.10
```

**TCP only in an emergency.** TCP in TCP: two layers want to repair the same loss. The outer TCP holds back everything until the lost packet is there. In the meantime, the clock of the inner TCP runs out, and it sends everything again, into a line that is already in trouble. The connection crawls.

**`TLS key negotiation failed to occur within 60 seconds`** sounds like a certificate, but mostly it means: **no answer at all**. Look at UDP 1194 in the firewall, the address, and whether the server runs. It has nothing to do with the password, because that is checked only later.

**Other names** for exams: **PPTP** (old, broken, never use), **L2TP/IPsec** (L2TP does not encrypt, IPsec does it), **SSTP** (Microsoft, over TLS), **always-on VPN** (the computer connects by itself, even before the login, and can do nothing without the tunnel).

**Per-app VPN:** on a managed phone, only the apps of the company go through the tunnel. The private ones go directly to the internet. The device management (MDM) sets this up.

**Kill switch:** a function in many VPN programs. If the tunnel breaks, it blocks **all** traffic. So nothing leaves the computer unprotected in the minute before the tunnel is back.

## Worked example

**Problem:** "The tunnel to the partner company is up, says the firewall. But their server 10.2.0.10 does not answer."

1. `swanctl --list-sas`: phase 1 ESTABLISHED, `lan` INSTALLED. `out 8400 bytes, 100 packets`, `in 0 bytes`. We send, nothing comes back.
2. Do our packets arrive? The partner looks at his side: `in 100 packets`, `out 0`. So the way **from us to him** is good. `out 0`: his gateway has got nothing to send back. The fault lies behind his gateway. (Or his policy or NAT exception does not catch the answers.) The way back is not tested yet.
3. Is the server alive? Yes, from his own network.
4. The way back: his server has another router as its default gateway, and that one does not know 10.1.0.0/24.
5. A route there: `10.1.0.0/24` via the VPN gateway. It works.
6. **Remember:** the four counters (in and out, on both sides) show the place of the fault in one minute.

## Demo lab

In `learn/labs/networking`, with `on() { sudo ip netns exec "$@"; }`. Needed: `sudo apt install charon-systemd strongswan-swanctl openvpn`. In the lab, `sudo ./swan NODE ...` is the command `swanctl` of a node. The setup takes about 20 seconds.

1. `sudo ./34-ipsec-and-openvpn/setup.sh`
2. `sudo ./swan gw1 --list-sas`: empty. The tunnel starts only with the first packet.
3. In a second terminal: `on isp tcpdump -ni one`.
4. `on pc1 ping -c 3 10.2.0.10`. The first ping is lost: during this time, the tunnel is built. Follow the messages in tcpdump: init, auth, ESP.
5. Again `sudo ./swan gw1 --list-sas`. Read every line.
6. `on gw1 ip route` and `on gw1 ip xfrm policy`: where is the tunnel?
7. **OpenVPN:** `sudo ./34-ipsec-and-openvpn/openvpn.sh`, then `on laptop curl http://10.1.0.10/` and `on laptop ip route`. The log: `journalctl -u netlab-openvpn-client -o cat | tail`.
8. `sudo ./34-ipsec-and-openvpn/teardown.sh`

## Exercises

**Recall**

1. Which part encrypts: AH or ESP?
2. Which ports and protocols must a firewall let through for IPsec?
3. What is agreed in phase 1, what in phase 2?

**Apply**

4. Write the two `ts` lines for a gateway with 172.16.5.0/24 at home and 192.168.80.0/22 at the partner. And the lines of the partner.
5. Is this proposal good: `3des-sha1-modp1024`?
6. Which line in OpenVPN gives the client a DNS server? (Search in `man openvpn` for `dhcp-option`.)

**Troubleshoot**

7. `received AUTHENTICATION_FAILED`, but the secret is certainly the same. What else?
8. The tunnel works for exactly one hour, then it stops until somebody restarts it. Why?
9. `#pkts encaps: 500`, `#pkts decaps: 0`. What do you know?

**Design**

10. WireGuard, IPsec or OpenVPN for: (a) partner with a firewall from another vendor, (b) 30 own Linux servers, (c) sales people in hotels where only web is allowed?
11. A PSK of six letters for five partners, the same one. Two problems?
12. A tunnel for the most important branch must not fail. What do you plan?

<details>
<summary>Solutions</summary>

1. ESP.
2. UDP 500, UDP 4500, IP protocol 50 (ESP).
3. Phase 1: who are you, and a safe channel for talking. Phase 2: keys and networks for the data.
4. Here: `local_ts = 172.16.5.0/24`, `remote_ts = 192.168.80.0/22`. There: exactly swapped.
5. No, all three parts are out of date.
6. `push "dhcp-option DNS 10.1.0.53"`.
7. The ID: for example, behind a NAT, the private address is sent as the ID, but the public one is expected.
8. The renewal fails: PFS is set differently on the two sides (one with a group, one without, or two different groups).
9. You pack and send, nothing comes back: other side, firewall for ESP, way back there.
10. (a) IPsec, (b) WireGuard, (c) OpenVPN over TCP 443.
11. It can be guessed (long random ones are needed), and each partner can pretend to be another one.
12. Two lines from two providers, two gateways, two tunnels with BGP or OSPF over them.

</details>

## Break-fix scenario

Time limit: 20 minutes for all three. Run `setup.sh`. Then one after the other: `sudo ./34-ipsec-and-openvpn/break.sh 1`, `2` and `3`. After each one, find and repair the fault in `/etc/netns/gw2/swanctl/swanctl.conf`, then load it: `sudo ./swan gw2 --load-all`.

**What the users report:** always the same: "pc1 cannot reach 10.2.0.10." You may look at the configuration only at the end.

<details>
<summary>Solution</summary>

Always: `sudo ./swan gw1 --initiate --child lan` and read the last lines.

1. `received TS_UNACCEPTABLE notify, no CHILD_SA built`, `keeping IKE_SA`. Phase 1 is good, the networks do not fit. On gw2 stands `local_ts = 10.20.0.0/24` instead of `10.2.0.0/24`.
2. `received NO_PROPOSAL_CHOSEN notify error`, directly after `IKE_SA_INIT`. On gw2 the methods were changed to `aes128-sha256-modp2048`. Put back `proposals = aes256gcm16-prfsha384-ecp384`.
3. `received AUTHENTICATION_FAILED notify error`. The proposals fitted (`selected proposal: ...`), the proof did not: another secret on gw2.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which part of IPsec encrypts the data?
- AH
+ ESP
- IKE
! AH protects only against changes. IKE agrees on the keys.

? Which UDP port does IKE use at the start? Type the number.
= 500
! With NAT traversal, 4500.

? Which mode packs the whole packet, with a new IP header?
+ Tunnel mode
- Transport mode
- Aggressive mode
! Usual between two networks.

? The message is TS_UNACCEPTABLE. What is wrong?
- The secret
- The encryption method
+ The networks of the two sides do not fit together
! Traffic selectors must be mirror images.

? The message is NO_PROPOSAL_CHOSEN right at the start. What do you compare?
+ Encryption, hash and group on both sides
- The routes
- The certificates
! There must be at least one common set.

? Which IP protocol number does ESP have? Type the number.
= 50
! AH is 51.

? Which VPN gets through a firewall that allows only TCP 443?
- WireGuard
- IPsec
+ OpenVPN
! `proto tcp`, `port 443`.

? What is dead peer detection for?
+ To notice that the other side is gone, and build the tunnel again
- To find attackers
- To count packets
! Otherwise packets would go into nothing until the end of the lifetime.

? On Cisco, "show crypto ipsec sa" shows encaps growing, decaps 0. What does it mean?
- The tunnel is perfect
+ We send, but nothing comes back
- Phase 1 has failed
! Look at the other side.

? L2TP is used together with IPsec. Why?
- L2TP is too fast
+ L2TP itself does not encrypt
- IPsec cannot make tunnels
! L2TP makes the tunnel, IPsec protects it.
```

## Common mistakes

- **Agreeing by phone.** Send each other a table: addresses, IDs, methods, groups, lifetimes, networks, PFS.
- **Forgetting the NAT exemption.**
- **Opening only UDP 500.** Then the handshake starts and stops at 4500.
- **Testing from the gateway itself.** On many devices (Cisco with a crypto map), its sender address is the public one and does not fit the selector. strongSwan usually helps with the inner address. Safest: test from a computer inside, or with `ping -I INNER_ADDRESS`.
- **Overlapping networks** on both sides.
- **MTU:** ESP costs 50 to 80 bytes. Limit the MSS, on Cisco `ip tcp adjust-mss 1360`. In detail, tunnel mode with AES-GCM: new IP header 20, ESP header 8, start value 8, filling and end at least 2, check value 16. Because of the filling, at most **1446** bytes of the inner packet fit into 1500, with NAT-T (8 more) 1438.

## In production

- **Clouds:** VPN gateways of AWS, Azure and Google are IPsec with IKEv2, and BGP if you want. AWS always gives you **two** tunnels, Google with HA VPN too, Azure only in *active-active* mode. Set up both: the provider repairs one of them now and then. And take BGP and not static routes: if a tunnel is dead, the messages of BGP stop, its routes disappear, and the traffic moves to the other tunnel by itself. An SA can look "up" although nothing passes any more.
- **Phones and Windows** have IKEv2 built in, no extra program needed. With **MOBIKE**, an addition to IKEv2, the tunnel even survives the change from Wi-Fi to mobile data: the device only tells the gateway its new address.
- **MACsec** (802.1AE) encrypts one cable at layer 2: between two switches or data centres.
- **Monitoring:** not only "phase 1 up" but a ping through the tunnel.

## Oral questions

1. *What happens from the first ping until the tunnel works?* Strong answer: policy, IKE init, auth, child SA, ESP, why the first ping is lost. ([Mental model](#mental-model))
2. *Phase 1 is up, phase 2 is not. What do you check?* Strong answer: selectors, ESP proposal, PFS, log of the other side. ([Error messages](#error-messages))
3. *Why does IPsec need NAT traversal?* Strong answer: ESP without ports, UDP 4500, recognition. ([NAT traversal](#nat-traversal))
4. *Compare WireGuard, IPsec and OpenVPN.* Strong answer: way, proof, compatibility, one use for each. ([OpenVPN](#openvpn))
5. *How do you find the place of a fault with the packet counters?* Strong answer: in and out on both sides. ([Worked example](#worked-example))

## Cheat sheet

| Command | Meaning |
| --- | --- |
| `swanctl --load-all` | Load configuration |
| `swanctl --list-conns`, `--list-sas` | Configured, active |
| `swanctl --initiate --child lan` | Build now, with messages |
| `swanctl --terminate --ike office` | Tear down |
| `ip xfrm state`, `ip xfrm policy` | In the kernel |
| `tcpdump -ni wan 'udp port 500 or udp port 4500 or esp'` | On the cable |

| Number | What |
| --- | --- |
| UDP 500, UDP 4500 | IKE, NAT-T |
| Protocol 50, 51 | ESP, AH |
| UDP 1194 | OpenVPN |
| UDP 1701, TCP 1723 | L2TP, PPTP |

## Primary sources

- [RFC 7296: IKEv2](https://www.rfc-editor.org/rfc/rfc7296), [RFC 4301: architecture](https://www.rfc-editor.org/rfc/rfc4301), [RFC 4303: ESP](https://www.rfc-editor.org/rfc/rfc4303)
- [strongSwan: swanctl.conf](https://docs.strongswan.org/docs/latest/swanctl/swanctlConf.html)
- [NIST SP 800-77: guide to IPsec VPNs](https://csrc.nist.gov/pubs/sp/800/77/r1/final)
- `man openvpn`, [OpenVPN: source code and documentation](https://github.com/OpenVPN/openvpn)

```next
You can read the table with 14 fields and say which ones belong to which step.
A box in a box, you know this idea now. It has a strange continuation: if you can put a packet into another packet, can you also put a **whole cable** into it? So that two servers in two cities believe that they hang on the same switch?
/networking/35-tunnels-and-overlays/ | Tunnels and overlays
```
