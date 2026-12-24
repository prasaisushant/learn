---
title: Interview tasks
description: "Twelve practical networking tasks as in a technical interview: repair, build, filter, capture, calculate, script, configure and design, each with a test and a full solution."
sidebar:
  label: Interview tasks
  order: 96
---

*Tasks 1 to 9: we ran the setup, the test and the solution on Ubuntu 26.04 LTS. Task 11 shows the typical form for Cisco devices and was not run by us.*

In many interviews, you do not only talk. You get a broken network, a whiteboard or an empty file, and 15 to 45 minutes. Here are twelve such tasks. They become harder from top to bottom.

| | Task | Level | Time |
| --- | --- | --- | --- |
| 1 | The page does not open | Basic | 15 min |
| 2 | Give a network its addresses | Basic | 20 min |
| 3 | Separate the guest | Intermediate | 20 min |
| 4 | One of two servers is missing | Intermediate | 15 min |
| 5 | Write a firewall | Intermediate | 30 min |
| 6 | One public address for all | Intermediate | 25 min |
| 7 | Small works, big hangs | Advanced | 30 min |
| 8 | Four ports, four answers | Intermediate | 15 min |
| 9 | Write a port checker | Intermediate | 30 min |
| 10 | Divide an address range | Intermediate | 15 min |
| 11 | Configure a small Cisco office | Advanced | 40 min |
| 12 | Design an office | Advanced | 45 min |

## How it works

You need one Linux machine and the lab files ([how to get them](/networking/01-what-is-a-network/)). Go into the directory `learn/labs/networking`, and define the small command `on` once in each terminal:

```bash
on() { sudo ip netns exec "$@"; }
```

Tasks 5 to 8 also need the package `nftables`. For tasks 1 to 8, a script builds the network, and for 1 to 7, a second one tests your solution. The number is the number of the task:

```bash
sudo ./96-interview-tasks/setup.sh 1
sudo ./96-interview-tasks/check.sh 1
sudo ./96-interview-tasks/teardown.sh
```

Run `teardown.sh` before you begin the next one. It also helps if you want to start a task again.

**What counts in an interview?** Speak while you work: "I test the gateway first, because this divides the way into two halves." Test **before** you change anything. Change **one** thing at a time. And at the end, prove that it works.

## Task 1: the page does not open

**Goal.** Find a fault from the client to the server, step by step. There is more than one.

**Setup.** `sudo ./96-interview-tasks/setup.sh 1`

```mermaid
flowchart LR
  pc["pc<br/>10.1.0.10"] ---|"10.1.0.0/24"| r1["r1<br/>10.1.0.1 and 10.2.0.1"]
  r1 ---|"10.2.0.0/24"| server["server<br/>10.2.0.10"]
```

**Your task.** `on pc curl -m 3 http://10.2.0.10/` gives no answer. Repair it. The picture shows how the network **should** be. Router and program are fine.

**How to check.** `sudo ./96-interview-tasks/check.sh 1`

<details>
<summary>Show the solution</summary>

Begin at the client. Where does it send the packet?

```console
$ on pc ip route
default via 10.1.0.254 dev eth0 
10.1.0.0/24 dev eth0 proto kernel scope link src 10.1.0.10 
$ on pc ping -c 1 -W 1 10.1.0.254
--- 10.1.0.254 ping statistics ---
1 packets transmitted, 0 received, 100% packet loss, time 0ms
```

(Shortened.) The first fault: the gateway is `.254`, but the router has `.1`.

```bash
on pc ip route replace default via 10.1.0.1
```

The page still does not open. So look at the **way back**. How does the server reach the pc?

```console
$ on server ip route get 10.1.0.10
10.1.0.10 dev eth0 src 10.2.0.10 uid 0 
```

There is no `via`. The server believes that the pc is in its **own** network, and asks by ARP on its own cable. The reason stands in `on server ip addr show eth0`: the mask is `/8` and not `/24`. So everything that begins with 10 looks near.

```bash
on server ip addr del 10.2.0.10/8 dev eth0
on server ip addr add 10.2.0.10/24 dev eth0
on server ip route replace default via 10.2.0.1
```

The last line is necessary, because the default route disappears together with the address.

**What the interviewer wants to see:** you did not stop after the first fault, and you thought of the way back.

</details>

## Task 2: give a network its addresses

**Goal.** Make a small address plan and put it into a running network.

**Setup.** `sudo ./96-interview-tasks/setup.sh 2` builds pc, r1 and server, connected as in task 1, but **without** any address. The router has the ports `lan` (to the pc) and `dmz` (to the server).

**Your task.** You get `192.168.50.0/24`. The side of the pc needs space for 100 devices, the side of the server for 50. Take the smallest networks that fit, the larger one first. The router gets the first address of each network. Set all addresses and gateways.

**How to check.** `sudo ./96-interview-tasks/check.sh 2`

<details>
<summary>Show the solution</summary>

**The plan.** 100 devices need a /25 (126 hosts), because a /26 has only 62. 50 devices need a /26.

| Side | Network | Router | Hosts | Broadcast |
| --- | --- | --- | --- | --- |
| pc | 192.168.50.0/25 | .1 | .1 to .126 | .127 |
| server | 192.168.50.128/26 | .129 | .129 to .190 | .191 |

Free for later: 192.168.50.192/26.

```bash
on r1 ip addr add 192.168.50.1/25 dev lan
on r1 ip addr add 192.168.50.129/26 dev dmz
on pc ip addr add 192.168.50.10/25 dev eth0
on pc ip route add default via 192.168.50.1
on server ip addr add 192.168.50.140/26 dev eth0
on server ip route add default via 192.168.50.129
on pc ping -c 2 192.168.50.140
```

`ip addr add ADDRESS/LENGTH dev PORT` sets the address **with** its mask. `ip route add default via ROUTER` sets the gateway. Both sides need one: without the gateway on the server, the question arrives, but the answer does not come back. The router needs no route, because both networks are connected to it directly.

</details>

## Task 3: separate the guest

**Goal.** Divide one switch into two VLANs.

**Setup.** `sudo ./96-interview-tasks/setup.sh 3`. At the switch `sw1` hang `staff1` (port1, 10.0.10.11), `staff2` (port2, 10.0.10.12) and `guest` (port3, 10.0.10.13). At the moment, everybody reaches everybody.

**Your task.** Put the staff into VLAN 10 and the guest into VLAN 20. Change only the switch. The switch is a Linux bridge with the name `br0`.

**How to check.** `sudo ./96-interview-tasks/check.sh 3`

<details>
<summary>Show the solution</summary>

```bash
on sw1 ip link set br0 type bridge vlan_filtering 1
for p in port1 port2; do
  on sw1 bridge vlan del vid 1 dev $p
  on sw1 bridge vlan add vid 10 dev $p pvid untagged
done
on sw1 bridge vlan del vid 1 dev port3
on sw1 bridge vlan add vid 20 dev port3 pvid untagged
on sw1 bridge vlan show
```

- `vlan_filtering 1`: from now on, the bridge looks at VLANs. Without it, it is a simple switch.
- `vlan del vid 1`: take the port out of VLAN 1, in which every port begins.
- `vid 10`: the number of the VLAN. `pvid`: what comes in without a tag belongs to this VLAN. `untagged`: take the tag off when a frame goes out. Together, this is an **access port**.

```console
port              vlan-id  
br0               1 PVID Egress Untagged
port1             10 PVID Egress Untagged
port2             10 PVID Egress Untagged
port3             20 PVID Egress Untagged
```

**They may ask next:** "The guest still has an address from the network of the staff. Is that good?" No. Each VLAN needs its own network, here for example 10.0.20.0/24, with an own gateway and own DHCP. The separation works without it, but the guest gets nowhere.

</details>

## Task 4: one of two servers is missing

**Goal.** Read a routing table exactly.

**Setup.** `sudo ./96-interview-tasks/setup.sh 4`

```mermaid
flowchart LR
  pc["pc<br/>10.1.0.10"] --- r1 ---|"10.0.12.0/30"| r2
  r2 --- sw1["sw1"]
  sw1 --- server1["server1<br/>10.2.0.10"]
  sw1 --- server2["server2<br/>10.2.0.200"]
```

**Your task.** The pc opens the page of server1, but not that of server2. A colleague says: "Then server2 is broken." Is that right? Find the cause and repair it.

**How to check.** `sudo ./96-interview-tasks/check.sh 4`

<details>
<summary>Show the solution</summary>

First test the claim of the colleague: `on r2 curl -s -m 2 http://10.2.0.200/` answers. So the server is fine, and the fault lies on the way. Ask the first router where it sends each of the two:

```console
$ on r1 ip route get 10.2.0.10
10.2.0.10 via 10.0.12.2 dev to-r2 src 10.0.12.1 uid 0 
$ on r1 ip route get 10.2.0.200
10.2.0.200 via 10.1.0.99 dev lan src 10.1.0.1 uid 0 
$ on r1 ip route
10.0.12.0/30 dev to-r2 proto kernel scope link src 10.0.12.1 
10.1.0.0/24 dev lan proto kernel scope link src 10.1.0.1 
10.2.0.0/24 via 10.0.12.2 dev to-r2 
10.2.0.128/25 via 10.1.0.99 dev lan 
```

(The line `cache` is left out.) The last route is the cause. It covers 10.2.0.128 to 10.2.0.255, so also `.200`, but not `.10`. It is **more exact** than the /24, so it wins. And 10.1.0.99 does not exist.

```bash
on r1 ip route del 10.2.0.128/25
```

**What the interviewer wants to see:** you know *longest prefix match*, and you use `ip route get` and do not guess. In real life, ask first **why** the route is there. Perhaps half of the network was moved once.

</details>

## Task 5: write a firewall

**Goal.** Turn a list of wishes into rules.

**Setup.** `sudo ./96-interview-tasks/setup.sh 5`. In the office network are `pc` (10.1.0.10) and `admin` (10.1.0.5). Behind the router r1 (ports `lan` and `dmz`) stands `server` (10.2.0.10) with a shop on port 80 and an administration page on port 8080. No rule exists yet.

**Your task.** Write rules for nftables on r1:

1. Everybody in the office may open port 80 of the server.
2. Only `admin` may open port 8080 and ping the server.
3. The server may not open connections into the office.
4. All else that goes through the router is forbidden.

**How to check.** `sudo ./96-interview-tasks/check.sh 5`

<details>
<summary>Show the solution</summary>

Write this into a file `office.nft`:

```text
flush ruleset
table inet filter {
  chain forward {
    type filter hook forward priority 0; policy drop;
    ct state established,related accept
    ct state invalid drop
    iifname "lan" ip daddr 10.2.0.10 tcp dport 80 accept
    iifname "lan" ip saddr 10.1.0.5 ip daddr 10.2.0.10 tcp dport 8080 accept
    iifname "lan" ip saddr 10.1.0.5 ip daddr 10.2.0.10 icmp type echo-request accept
  }
}
```

```bash
on r1 nft -c -f office.nft
on r1 nft -f office.nft
on r1 nft list ruleset
```

`-c` only checks the file and changes nothing. `-f` loads it.

- `hook forward`: only packets that go **through** the router. (Packets **to** the router itself would need the hook `input`.)
- `policy drop`: what no rule allows is thrown away. This is wish 4.
- `ct state established,related accept`: the answers to allowed connections. Without this line, the question of the pc arrives, but the page does not come back.
- `iifname "lan"`: the packet comes in from the office. `saddr` is the sender, `daddr` the target, `dport` the target port.
- **Wish 3 needs no rule of its own.** A new connection from the server fits no line, so the policy drops it.

**They may ask next:** "Is the address 10.1.0.5 a good proof that it is the administrator?" No, anybody can set this address. Better: an own VLAN for administration, a jump box or a VPN, and a login with a second factor.

</details>

## Task 6: one public address for all

**Goal.** Address translation in both directions.

**Setup.** `sudo ./96-interview-tasks/setup.sh 6`. `pc` (192.168.1.10) stands behind the router r1 (ports `lan` and `wan`). `outside` (203.0.113.80) is a computer on the internet. It knows nothing of 192.168.1.0/24. The router has the public address 203.0.113.1.

**Your task.**

1. The pc can open `http://203.0.113.80/`.
2. From outside, `http://203.0.113.1:8080/` shows the page that runs on port 80 of the pc.

**How to check.** `sudo ./96-interview-tasks/check.sh 6`

<details>
<summary>Show the solution</summary>

The file `nat.nft`:

```text
flush ruleset
table ip nat {
  chain prerouting {
    type nat hook prerouting priority dstnat; policy accept;
    iifname "wan" ip daddr 203.0.113.1 tcp dport 8080 dnat to 192.168.1.10:80
  }
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    oifname "wan" ip saddr 192.168.1.0/24 masquerade
  }
}
```

```bash
on r1 nft -f nat.nft
```

- **The way out** is *source NAT*. `masquerade` replaces the sender by the address of the port `wan`. It happens **after** the routing decision (`postrouting`), because only then the outgoing port is known.
- **The way in** is *destination NAT*. The target must be changed **before** the routing decision (`prerouting`), otherwise the router would take the packet for itself.
- The answers need no rule. The router remembers each connection and turns the change back.

Look at it with `on outside tcpdump -nn -i eth0`: the pc appears as 203.0.113.1.

**They may ask next:** "Is the pc protected now?" NAT is no firewall. Here, everything that is routed is still allowed. Rules as in task 5 belong to it.

</details>

## Task 7: small works, big hangs

**Goal.** Find a fault that depends on the size of the packets.

**Setup.** `sudo ./96-interview-tasks/setup.sh 7` builds pc (10.1.0.10), r1, r2 and server (10.2.0.10) in a row.

**Your task.** `on pc curl http://10.2.0.10/` works at once. But `on pc curl -m 5 -o /dev/null http://10.2.0.10/big.bin` hangs. Find the cause, explain it, and repair it. Do not change the MTU of the lines. They belong to the provider.

**How to check.** `sudo ./96-interview-tasks/check.sh 7`

<details>
<summary>Show the solution</summary>

Ping works, and small pages, too. So test with **large** packets that may not be cut (`-M do`). 1472 bytes of data plus 28 bytes of headers are 1500:

```console
$ on pc ping -c 1 -W 1 -M do -s 1472 10.2.0.10
PING 10.2.0.10 (10.2.0.10) 1472(1500) bytes of data.
From 10.1.0.1 icmp_seq=1 Frag needed and DF set (mtu = 1400)
```

r1 says it clearly: the next line can carry only 1400. But the large packets of the download come from the **server**. So test from there:

```console
$ on server ping -c 1 -W 1 -M do -s 1372 10.1.0.10
1380 bytes from 10.1.0.10: icmp_seq=1 ttl=62 time=1.90 ms
$ on server ping -c 1 -W 1 -M do -s 1373 10.1.0.10
1 packets transmitted, 0 received, 100% packet loss, time 0ms
```

(Shortened.) 1372 + 28 = 1400 goes through. One byte more disappears **without a message**. r2 should say "Fragmentation needed", but it does not. This is a **PMTU black hole**. Why is r2 silent?

```console
$ on r2 nft -a list ruleset
table inet guard { # handle 1
	chain output { # handle 1
		type filter hook output priority filter; policy accept;
		icmp type destination-unreachable drop # handle 2
	}
}
```

Somebody has forbidden these ICMP messages, probably "for security". The good repair is to take the rule away. `-a` shows the number (*handle*) that you need for this:

```bash
on r2 nft delete rule inet guard output handle 2
```

**If you may not touch r2,** let the TCP connections agree on smaller pieces from the start (*MSS clamping*). On r1:

```bash
on r1 nft -f - <<'END'
table inet mss {
  chain forward {
    type filter hook forward priority 0; policy accept;
    tcp flags syn tcp option maxseg size set 1360
  }
}
END
```

1400 − 20 (IP) − 20 (TCP) = 1360. This changes the number in the SYN packets of both directions. It helps only TCP. Large UDP packets still disappear.

**What the interviewer wants to see:** the words MTU, "do not fragment" and ICMP in one clear story, and that blocking all ICMP is a mistake.

</details>

## Task 8: four ports, four answers

**Goal.** Tell from the packets what happens to a connection.

**Setup.** `sudo ./96-interview-tasks/setup.sh 8`. The pc (10.1.0.10) tries the ports 7001 to 7004 of the server (10.2.0.10). Between them is r1 (10.1.0.1).

**Your task.** Record what happens and explain each of the four ports. Who answers, and where would you search? You may look only at the pc.

**How to check.** Compare with the solution. There is no test script here.

<details>
<summary>Show the solution</summary>

In one terminal, the recording. In a second one, the four attempts:

```bash
on pc tcpdump -nn -i eth0 'tcp or icmp'
```

```bash
for p in 7001 7002 7003 7004; do on pc nc -vz -w 2 10.2.0.10 $p; done
```

The recording, shortened (without the options and the end of the first connection):

```console
10.1.0.10.38206 > 10.2.0.10.7001: Flags [S], seq 4081403069
10.2.0.10.7001 > 10.1.0.10.38206: Flags [S.], seq 251629754, ack 4081403070
10.1.0.10.38206 > 10.2.0.10.7001: Flags [.], ack 1
10.1.0.10.35264 > 10.2.0.10.7002: Flags [S], seq 3185295869
10.2.0.10.7002 > 10.1.0.10.35264: Flags [R.], seq 0, ack 3185295870
10.1.0.10.45632 > 10.2.0.10.7003: Flags [S], seq 3639339008
10.1.0.10.45632 > 10.2.0.10.7003: Flags [S], seq 3639339008
10.1.0.10.46362 > 10.2.0.10.7004: Flags [S], seq 1240795130
10.1.0.1 > 10.1.0.10: ICMP host 10.2.0.10 unreachable - admin prohibited filter
```

| Port | You see | It means | nc says | Search at |
| --- | --- | --- | --- | --- |
| 7001 | SYN, SYN-ACK, ACK | **Open** | `succeeded!` | - |
| 7002 | SYN, then RST from the **server** | The server is reachable, **no program** listens | `Connection refused` | The server: `ss -tlnp` |
| 7003 | The same SYN again and again (the same `seq`), no answer | Something **drops** silently, or the way is broken | `timed out` | The firewalls on the way |
| 7004 | SYN, then ICMP from **10.1.0.1** | The router **rejects** it, and says so | `No route to host` | The rules on r1 |

**The trap is in the last line.** `nc` says "No route to host", but there is a route. The recording shows the true reason and also **who** sent it.

</details>

## Task 9: write a port checker

**Goal.** A small tool, as it is often asked for in DevOps interviews.

**Setup.** Build the network of task 8 again: `sudo ./96-interview-tasks/setup.sh 8`. And a file `ports.txt`:

```text
# host port
10.2.0.10 7001
10.2.0.10 7002
10.2.0.10 7003
10.2.0.10 7004
```

**Your task.** Write a script in Python, without additional packages. It reads the file, tries each port for at most 2 seconds, and prints one line for each: open, refused or no answer. Empty lines and comments are allowed in the file. If at least one port is not open, the script ends with the code 1, so that a monitoring system can use it.

**How to check.** `on pc python3 ports.py ports.txt; echo $?`. The four results must fit the table of task 8, and the last line must be 1.

<details>
<summary>Show the solution</summary>

```python
#!/usr/bin/env python3
import socket
import sys

bad = 0
for line in open(sys.argv[1]):
    line = line.split("#")[0].strip()
    if not line:
        continue
    host, port = line.split()
    try:
        with socket.create_connection((host, int(port)), timeout=2):
            state = "open"
    except socket.timeout:
        state = "no answer"
    except ConnectionRefusedError:
        state = "refused"
    except OSError as error:
        state = f"error: {error.strerror}"
    if state != "open":
        bad += 1
    print(f"{host}:{port}  {state}")

sys.exit(1 if bad else 0)
```

```console
10.2.0.10:7001  open
10.2.0.10:7002  refused
10.2.0.10:7003  no answer
10.2.0.10:7004  error: No route to host
```

- `sys.argv[1]` is the first word behind the name of the script, here `ports.txt`.
- `line.split("#")[0]` keeps only the part before a `#`. `strip()` removes spaces and the end of the line.
- `create_connection` makes the whole handshake. `with` closes the connection afterwards.
- **The order of the `except` lines matters.** The first two are special kinds of `OSError`. If `OSError` stood first, it would catch all of them.
- `sys.exit(1)` is the result for other programs. 0 means "all good".

**They may ask next:** "And with 5000 ports?" One after the other, that takes hours if many do not answer. Then try many at the same time, for example with `concurrent.futures.ThreadPoolExecutor`. And: "What does an open port prove?" Only that something listens there. For a web server, better fetch a page.

</details>

## Task 10: divide an address range

**Goal.** Subnetting on paper, without a calculator.

**Setup.** Only paper and a pen.

**Your task.** A company gets `172.20.8.0/21`. It needs networks for 900 Wi-Fi devices, 200 PCs, 100 phones, 25 servers, and two links between routers with 2 addresses each. Begin with the largest. For each network, write: address and length, first and last host, broadcast. What remains free?

**How to check.** Each network must begin at a multiple of its size, and no two may overlap. Then compare.

<details>
<summary>Show the solution</summary>

A /21 has 2048 addresses: 172.20.8.0 to 172.20.15.255.

| For | Needs | Network | First host | Last host | Broadcast |
| --- | --- | --- | --- | --- | --- |
| Wi-Fi | 900 | 172.20.8.0/22 (1022) | 172.20.8.1 | 172.20.11.254 | 172.20.11.255 |
| PCs | 200 | 172.20.12.0/24 (254) | 172.20.12.1 | 172.20.12.254 | 172.20.12.255 |
| Phones | 100 | 172.20.13.0/25 (126) | 172.20.13.1 | 172.20.13.126 | 172.20.13.127 |
| Servers | 25 | 172.20.13.128/27 (30) | 172.20.13.129 | 172.20.13.158 | 172.20.13.159 |
| Link 1 | 2 | 172.20.13.160/30 (2) | 172.20.13.161 | 172.20.13.162 | 172.20.13.163 |
| Link 2 | 2 | 172.20.13.164/30 (2) | 172.20.13.165 | 172.20.13.166 | 172.20.13.167 |

Free: the rest of 172.20.13.0/24 from .168 on, and the whole 172.20.14.0/23.

**How do you find the length?** Ask for the next power of two that is large enough **with** the network and the broadcast address. 900 + 2 needs 1024 = 2 to the power of 10. So 10 bits for hosts, and 32 − 10 = 22.

**Say what is not perfect.** 25 servers in a network for 30 leave little space. In a real plan, take a /26. And 900 Wi-Fi devices in one broadcast domain work with a good controller, but several smaller networks are easier to control.

</details>

## Task 11: configure a small Cisco office

**Goal.** Write a whole configuration from memory.

**Setup.** Paper, or a simulator such as Cisco Packet Tracer. A switch SW1 and a router R1. R1 `g0/0` goes to SW1 `g0/1`, R1 `g0/1` goes to the provider.

**Your task.**

1. VLAN 10 `STAFF` with 10.10.10.0/24 at the ports `f0/1` to `f0/12`, VLAN 20 `GUEST` with 10.10.20.0/24 at `f0/13` to `f0/24`.
2. R1 is the gateway of both (address `.1`) and gives out addresses by DHCP. The first ten stay free. DNS server: 1.1.1.1.
3. The outside of R1 is 203.0.113.2/30, and the provider has 203.0.113.1. Both VLANs go to the internet with this one address.
4. Guests may not reach the staff.
5. The ports for PCs work at once, and a foreign switch at them is stopped.

**How to check.** `show vlan brief`, `show interfaces trunk`, `show ip interface brief`, `show ip dhcp binding`, `show ip nat translations`, `show access-lists`. A PC in VLAN 20 reaches 1.1.1.1, but not 10.10.10.1.

<details>
<summary>Show the solution</summary>

This is the typical form, not run by us. Some old switches also need `switchport trunk encapsulation dot1q` before `mode trunk`.

The switch:

```text
hostname SW1
vlan 10
 name STAFF
vlan 20
 name GUEST
interface range f0/1 - 12
 switchport mode access
 switchport access vlan 10
 spanning-tree portfast
 spanning-tree bpduguard enable
interface range f0/13 - 24
 switchport mode access
 switchport access vlan 20
 spanning-tree portfast
 spanning-tree bpduguard enable
interface g0/1
 switchport mode trunk
 switchport trunk allowed vlan 10,20
```

The router:

```text
hostname R1
ip dhcp excluded-address 10.10.10.1 10.10.10.10
ip dhcp excluded-address 10.10.20.1 10.10.20.10
ip dhcp pool STAFF
 network 10.10.10.0 255.255.255.0
 default-router 10.10.10.1
 dns-server 1.1.1.1
ip dhcp pool GUEST
 network 10.10.20.0 255.255.255.0
 default-router 10.10.20.1
 dns-server 1.1.1.1
ip access-list extended GUEST-IN
 10 permit udp any eq bootpc any eq bootps
 20 deny ip any 10.10.10.0 0.0.0.255
 30 permit ip 10.10.20.0 0.0.0.255 any
interface g0/0
 no shutdown
interface g0/0.10
 encapsulation dot1q 10
 ip address 10.10.10.1 255.255.255.0
 ip nat inside
interface g0/0.20
 encapsulation dot1q 20
 ip address 10.10.20.1 255.255.255.0
 ip nat inside
 ip access-group GUEST-IN in
interface g0/1
 ip address 203.0.113.2 255.255.255.252
 ip nat outside
 no shutdown
ip route 0.0.0.0 0.0.0.0 203.0.113.1
access-list 1 permit 10.10.10.0 0.0.0.255
access-list 1 permit 10.10.20.0 0.0.0.255
ip nat inside source list 1 interface g0/1 overload
```

**The parts that people forget:**

- `no shutdown` at the **physical** port g0/0. The subinterfaces depend on it.
- `encapsulation dot1q` **before** the address.
- The first line of the access list. A new guest has no address yet and sends from 0.0.0.0. Without this line, the guests get no address.
- `overload`. Without it, only one computer at a time gets out.
- The default route.
- At the end: `copy running-config startup-config`.

**They may ask next:** "The guests can still open the login of the router, 10.10.20.1. How do you prevent it?" With an access list at the `vty` lines (`access-class`) that permits only the network of the administrators. It counts for **every** address of the router. One more `deny` line for 10.10.20.1 in GUEST-IN is not enough: the guests could still try the outside address 203.0.113.2.

</details>

## Task 12: design an office

**Goal.** Ask the right questions, decide, and give reasons.

**Setup.** A whiteboard or a large sheet of paper.

**Your task.** A company with 150 people moves into a new building with three floors. Everybody has a laptop and a telephone. Every day, about 20 guests come. The most important applications are in the cloud. "One hour without internet is bad, one day is a catastrophe." Draw the network and explain it in ten minutes.

**How to check.** Read your drawing aloud to somebody. Can you say **why** for each box? And what happens if exactly this box dies?

<details>
<summary>Show the solution</summary>

There is no single right answer. This is a good one.

**1. First ask.** How much does it grow in five years? Which cables are in the house already? Who will look after the network? Are there cameras, doors, printers, machines? What may it cost? Do laws demand something?

**2. The drawing.**

```mermaid
flowchart TD
  p1["Provider A, fibre"] --- fw1["Firewall 1,<br/>active"]
  p1 --- fw2["Firewall 2,<br/>standby"]
  p2["Provider B, another way<br/>into the house"] --- fw1
  p2 --- fw2
  fw1 ---|"shared state"| fw2
  fw1 --- c1["Core switch 1"]
  fw1 --- c2["Core switch 2"]
  fw2 --- c1
  fw2 --- c2
  c1 --- c2
  c1 --- a["Access switches,<br/>on each floor"]
  c2 --- a
  a --- d["Laptops, phones,<br/>access points, printers"]
```

**3. The decisions, with reasons.**

| Part | Decision | Why |
| --- | --- | --- |
| Internet | Two providers, different ducts and entries | "One day is a catastrophe" |
| Firewall | Two devices, active and standby, which share the list of open connections. **Both** providers reach **both** devices, through a small switch for each provider | One may die or be updated, and both internet lines still work |
| Core | Two layer 3 switches (*collapsed core*) | A third layer is not worth it for one building |
| Floors | Two access switches with 48 ports and PoE, each with one fibre to **each** core switch | Phones and access points need power. One fibre may break |
| Wi-Fi | About 4 to 6 access points on each floor, exact number after a measurement | Almost all laptops work by Wi-Fi. The number of devices counts, not only the area |
| Login | 802.1X with certificates for company laptops, a portal for guests | No shared password that everybody knows |

**4. VLANs and addresses.** The building gets 10.30.0.0/20, so there is space for growth, and the outside sees one route.

| VLAN | For | Network |
| --- | --- | --- |
| 10 | Laptops | 10.30.0.0/23 |
| 20 | Phones | 10.30.2.0/24 |
| 30 | Guests | 10.30.3.0/24 |
| 40 | Printers, cameras, doors | 10.30.4.0/24 |
| 99 | Management of the devices | 10.30.9.0/24 |

Guests go only to the internet. Printers do not open connections to laptops. Only administrators reach VLAN 99.

**5. What makes it run every day.** QoS for voice. Monitoring with alarms. Backup of all configurations every night. UPS in each rack. An access over mobile data for emergencies. And a plan with names, ports and addresses.

**6. Say what you leave out if the money is short.** First the second core switch with a spare in the cupboard in its place, and never the second internet line: it is cheaper than one lost day. This sentence often counts more than the whole drawing, because it shows that you understand the company.

</details>

## What next?

Do the tasks a second time some days later, without looking. Then try the final lab with twelve faults in [Troubleshooting](/networking/43-troubleshooting/), where nobody tells you what is broken. And the theory for the interview is in [Interview questions](/networking/95-interview-questions/).
