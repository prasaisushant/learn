---
title: Networking on a Linux host
description: How a Linux machine gets addresses, chooses routes, resolves names and accepts connections.
sidebar:
  order: 11
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, iproute2, tcpdump. Subnetting, routing protocols and TLS belong to the [Networking](/networking/) section.*

## Why this matters

Two services cannot talk to each other. One team says that the network is down.
The network team says that ping works. After three hours someone runs `ss -tln`
on the server: the service listens on 127.0.0.1 only. One command at the right
layer would have ended the discussion.

## Objectives

After this page you can:

- read a host's addresses, routes and neighbours
- explain which route and which source address a packet will use
- tell from the error message whether a connection was refused, dropped or unroutable
- find which process listens on a port, and on which address
- follow a name lookup through `systemd-resolved`
- capture and read a TCP handshake

## Prerequisites

- [Processes](/linux/05-processes/)
- [systemd services](/linux/07-systemd/)

## Mental model

```mermaid
flowchart TD
  A["App: connect to web.example.com:443"] --> B[Resolve the name to an address]
  B --> C[Route lookup: next hop,<br/>interface, source address]
  C --> D[Firewall: output]
  D --> E["ARP or NDP: next hop's MAC address"]
  E --> F[Network]
  F --> G[Firewall on the server: input]
  G --> H{Is a socket listening on<br/>this address and port?}
  H -->|yes| I[Handshake completes]
  H -->|no| J[RST: connection refused]
```

The reply needs its own route back. A path that works in one direction is not
enough.

## In depth

### Addresses, routes, neighbours

`ip` replaces `ifconfig`, `route` and `arp`. `-br` gives one line per interface.

```console
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128
c0@if2           UP             10.10.1.2/24 fe80::44d2:6ff:fe69:a9a4/64
$ ip route
default via 10.10.1.1 dev c0
10.10.1.0/24 dev c0 proto kernel scope link src 10.10.1.2
$ ip neigh
10.10.1.1 dev c0 lladdr ae:1d:5f:e8:62:39 REACHABLE
```

- The kernel adds the `10.10.1.0/24` route itself when you set the address. Everything in that range is reached directly.
- Everything else goes to the default gateway.
- The neighbour table maps an IP address on the same link to a MAC address. `FAILED` means that nobody answered.

The most specific route wins: `/32` before `/24` before `default`. Ask the kernel
and do not guess:

```console
$ ip route get 10.10.2.2
10.10.2.2 via 10.10.1.1 dev c0 src 10.10.1.2 uid 0
```

Changes made with `ip` are gone after a reboot.

### Permanent configuration on Ubuntu

Netplan files in `/etc/netplan/*.yaml` describe the configuration. Netplan
generates settings for `systemd-networkd` on servers, or NetworkManager on
desktops.

```yaml
network:
  version: 2
  ethernets:
    ens3:
      addresses: [192.0.2.10/24]
      routes:
        - to: default
          via: 192.0.2.1
      nameservers:
        addresses: [192.0.2.53]
```

Use `sudo netplan try` on a remote machine. It goes back to the old settings
unless you confirm within 120 seconds. `sudo netplan apply` has no safety net.

### What the error tells you

| You see | It means | Look at |
| --- | --- | --- |
| `Connection refused` | The host answered with a reset. Nothing listens there, or a firewall rejects | The service, its address and port |
| Timeout | No answer at all | A firewall that drops, a missing return route, a host that is down |
| `No route to host` | A router or your own host reported that it cannot deliver | ARP failure, or a firewall that rejects with ICMP |
| `Network is unreachable` | Your host has no route | `ip route` |
| `Could not resolve host` | DNS, before any connection | The resolver |

A fast failure means that something answered. A slow failure means that packets
disappear.

### Listening sockets

```console
$ sudo ss -tlnp
State  Recv-Q Send-Q Local Address:Port Peer Address:Port Process
LISTEN 0      5            0.0.0.0:80        0.0.0.0:*    users:(("python3",pid=6711,fd=3))
```

`-t` TCP, `-l` listening, `-n` numbers and not names, `-p` process. Use `-u` for
UDP.

| Local address | Reachable from |
| --- | --- |
| `127.0.0.1:80` | This host only |
| `192.0.2.10:80` | Networks that can reach that address |
| `0.0.0.0:80` | Every IPv4 address of the host |
| `[::]:80` | Every IPv6 address, and normally IPv4 too |

For a listening socket, `Send-Q` is the size of the accept queue and `Recv-Q` is
the number of connections waiting in it. When `Recv-Q` reaches `Send-Q`, the
program accepts too slowly and new clients time out.

### Name resolution

Programs ask the C library, which follows `/etc/nsswitch.conf`: first
`/etc/hosts`, then DNS. On Ubuntu, `/etc/resolv.conf` points to `127.0.0.53`,
where `systemd-resolved` answers and caches.

| Command | Tests |
| --- | --- |
| `getent hosts NAME` | What programs get, with `/etc/hosts` |
| `resolvectl query NAME` | systemd-resolved, and which server answered |
| `dig NAME` | DNS only, without `/etc/hosts` |
| `dig @192.0.2.53 NAME` | One specific server |
| `resolvectl status` | Servers and search domains for each interface |

`getent` and `dig` can disagree. Programs behave like `getent`.

### Reading a handshake

```console
$ sudo tcpdump -nn -i any tcp port 80
10.10.1.2.38266 > 10.10.2.2.80: Flags [S], seq 2852537222, win 64240, options [mss 1460,...]
10.10.2.2.80 > 10.10.1.2.38266: Flags [S.], seq 633300367, ack 2852537223, win 65160, ...
10.10.1.2.38266 > 10.10.2.2.80: Flags [.], ack 1, win 126, ...
10.10.1.2.38266 > 10.10.2.2.80: Flags [P.], seq 1:74, ack 1, ... HTTP: GET / HTTP/1.1
```

`-nn` turns off name and port lookups. `S` is SYN, `.` is ACK, `P` is push, `F` is
FIN and `R` is reset.

| Pattern | Meaning |
| --- | --- |
| `S`, then `S.`, then `.` | Connection open |
| `S`, then `R.` | Refused |
| `S`, `S`, `S` with growing gaps | No reply: dropped on the way there or back |

On input, tcpdump sees packets **before** the firewall. If the SYN arrives on the
server and no reply leaves, suspect the server's firewall or routing.

### Network namespaces

A namespace is a separate copy of the network stack: interfaces, routes, firewall
and sockets. Containers are built on it, and the lab uses it to create three
"machines" on one host.

```bash
sudo ip netns exec client ip route      # run a command inside the namespace
```

A Linux host forwards packets between interfaces only if
`net.ipv4.ip_forward` is 1.

### More tests you will need

**UDP and one port.** `ss -t` shows TCP, and `ss -u` shows UDP. A filter in quotes picks a port:

```bash
sudo ss -ulnp 'sport = :53'      # which process uses UDP port 53
```

**Save a capture and read it later.** `-w` writes the packets to a file, and `-r` reads it. The words
at the end are the filter:

```bash
sudo tcpdump -nn -i any -w /tmp/dns.pcap port 53
tcpdump -nn -r /tmp/dns.pcap
```

**Is a port open, without extra tools?** Bash can open a TCP connection itself through a special name.
`timeout 3` gives up after 3 seconds:

```bash
timeout 3 bash -c '</dev/tcp/HOST/PORT' && echo open
```

`curl -v telnet://HOST:PORT` does the same and prints a line with `connection to HOST` when it works.

#### Small requests work, large ones hang

A network card sends packets of at most 1500 bytes. This is the **MTU**. A VPN adds its own header, so
less fits inside. A packet that is too large should cause an error message to the sender. If a firewall
drops that message, the sender waits forever. Small requests fit, and large answers hang.

```bash
ping -M do -s 1472 HOST      # 1472 bytes of data + 28 bytes of headers = 1500
tracepath HOST               # finds the largest size on the path
```

`-M do` forbids cutting the packet into pieces. If 1472 fails and 1400 works, the MTU is the cause.

#### Two network cards

A request comes in through card B, but the reply follows the **default route** and leaves through card
A. A firewall that never saw the request drops the reply. Policy routing solves it: `ip rule` chooses a
routing table by the source address.

```bash
sudo ip route add default via 10.2.0.1 dev eth1 table 100
sudo ip rule add from 10.2.0.10 table 100
```

Now everything sent from the address 10.2.0.10 uses table 100, and leaves through `eth1`.

**Run a service by hand for a test.** `sudo systemd-run --unit=NAME --collect COMMAND` starts a command
as a temporary service. `sudo systemctl stop NAME` ends it, and `--collect` removes it afterwards.

### The states of a TCP connection

`ss -tan` shows a state for each connection. The interesting ones appear when a connection **ends**. We opened a connection
on one machine, and closed only the client side:

```text
State      Local Address:Port  Peer Address:Port
LISTEN         127.0.0.1:7777       0.0.0.0:*
CLOSE-WAIT     127.0.0.1:7777     127.0.0.1:55440
FIN-WAIT-2     127.0.0.1:55440    127.0.0.1:7777
```

Then the server closed too:

```text
LISTEN         127.0.0.1:7777       0.0.0.0:*
TIME-WAIT      127.0.0.1:55440    127.0.0.1:7777
```

1. The client said "I am finished" (FIN). It waits in `FIN-WAIT-2`.
2. The kernel of the server knows it, but the **program** has not closed its side yet: `CLOSE-WAIT`.
3. After the program closed it, the side that started closing stays in `TIME-WAIT` for 60 seconds, in case an old packet is still on the way.

| Many connections in | Mean |
| --- | --- |
| `SYN-SENT` | Your requests get no answer: a firewall or a dead host |
| `SYN-RECV` | Clients do not finish the handshake: a bad return route, or an attack |
| `ESTAB` | Normal |
| `CLOSE-WAIT` | **A bug in the local program.** It does not close its connections. A restart helps only for a while |
| `TIME-WAIT` | Normally harmless. Thousands show that connections are not reused |

Count them with `ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c`.

Why can `TIME-WAIT` become a problem? Each outgoing connection needs its own local port, from `32768` to `60999`
(`sysctl net.ipv4.ip_local_port_range`). With more than about 470 new connections per second to **the same** address and port,
all ports are in use, and you get "Cannot assign requested address". The solution is to keep connections open (keep-alive, a pool).

### Where is the time lost?

"The website is slow" has several possible places. `curl` measures them:

```console
$ curl -so /dev/null -w 'dns %{time_namelookup} connect %{time_connect} first byte %{time_starttransfer} total %{time_total}\n' http://archive.ubuntu.com/
dns 0.062414 connect 0.071022 first byte 0.353778 total 0.359098
```

All values count from the start. So subtract:

1. DNS needed 62 ms.
2. The connection needed 9 ms more. This is about the time to the server and back.
3. Then the server **thought** for 283 ms.
4. The transfer needed only 5 ms.

The network is fine here. The server is slow to answer.

`mtr -rwc 20 HOST` shows each router on the way, with loss and time. Loss in the middle that does not continue to the last line is
harmless: this router only answers slowly. To test how a program behaves on a slow network, add a delay on a test machine:

```console
$ sudo tc qdisc add dev lo root netem delay 100ms
$ ping -c 2 127.0.0.1 | tail -1
rtt min/avg/max/mdev = 201.421/202.278/203.135/0.857 ms
$ sudo tc qdisc del dev lo root
```

Why 200 and not 100? The question and the answer are both delayed.

### Is the cable or the card at fault?

```console
$ ip -s link show ens3
    RX:  bytes packets errors dropped  missed   mcast
      70898048   48287      0       0       0       0
    TX:  bytes packets errors dropped carrier collsns
        277686    3067      0       0       0       0
```

`errors` that grow point to a cable, a port or a card. `dropped` means that packets arrived, but the machine did not take them.
`sudo ethtool ens3` shows speed, duplex and `Link detected: yes`. If a gigabit card says `100Mb/s`, try another cable first.

### Bridges: a switch in software

A **bridge** connects interfaces like a switch. Virtual machines and containers use one. This builds two "machines" and connects them:

```bash
sudo ip link add br0 type bridge
sudo ip link set br0 up
for n in a b; do
  sudo ip netns add "$n"
  sudo ip link add "v$n" type veth peer name eth0 netns "$n"
  sudo ip link set "v$n" master br0 up
  sudo ip -n "$n" link set eth0 up
done
sudo ip -n a addr add 10.9.0.1/24 dev eth0
sudo ip -n b addr add 10.9.0.2/24 dev eth0
sudo ip netns exec a ping -c 1 10.9.0.2
```

1. `veth` is a cable with two ends. `eth0` goes into the namespace, and `va` stays outside.
2. `master br0` plugs the outer end into the switch.
3. The ping goes from `a` through the bridge to `b`.

```console
$ bridge link
4: va@ens3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state forwarding priority 32 cost 2
5: vb@ens3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state forwarding priority 32 cost 2
$ bridge fdb show br br0 | grep 'master br0'
ce:05:99:eb:70:ed dev va master br0
da:f1:36:42:12:8f dev vb master br0
```

The second list is what the switch has learned: which MAC address is behind which port. Clean up with `sudo ip netns del a`, `sudo ip
netns del b` and `sudo ip link del br0`.

### VLANs and bonds

A **VLAN** divides one cable into several separate networks. Each packet carries a number, the tag:

```bash
sudo ip link add link eth0 name eth0.10 type vlan id 10
ip -d link show eth0.10            # shows: vlan protocol 802.1Q id 10
```

The port of the switch must also carry VLAN 10. If it does not, the interface is up, but nothing answers.

A **bond** joins several cards into one interface, so that one cable can fail. `/proc/net/bonding/bond0` shows the mode and
which card is active:

| Mode | Behaviour | Needs the switch? |
| --- | --- | --- |
| `active-backup` | One card works, and the others wait | No |
| `802.3ad` (LACP) | All cards work together. One connection still uses only one card | Yes |

Both are normally written into the Netplan file, under `vlans:` and `bonds:`.

### DHCP and IPv6

- **DHCP** gives a machine its address, gateway and DNS servers. `networkctl status ens3` shows `Address: 10.0.2.15 (DHCPv4 via 10.0.2.2)`. An address from `169.254.0.0/16` on a normal card usually means that no DHCP server answered.
- **IPv6** works beside IPv4. Every interface has an address that starts with `fe80::`. It is valid only on this cable, so you must name the interface: `ping fe80::1%ens3`.
- IPv6 has no broadcast and no ARP. **Neighbour discovery** uses ICMPv6 instead. A firewall that drops all ICMPv6 therefore breaks IPv6 completely.
- Routers announce themselves. `ip -6 route` shows such a route with `proto ra`.
- When a name has both kinds of address, programs normally try IPv6 first. If IPv6 is broken, the start is slow. Compare `curl -4` and `curl -6`.

## Worked example

**Problem:** `curl http://10.10.2.2/` from the client times out.

A timeout means that no answer came back. Walk along the path:

1. Client: `ip route get 10.10.2.2` gives a next hop, 10.10.1.1. `ping 10.10.1.1` works. The first hop is fine.
2. Router: does the packet leave on the other side? Run `tcpdump -nn -i r2 icmp` there while the client pings. If nothing is seen, the router does not forward: check `sysctl net.ipv4.ip_forward`.
3. If the request leaves on `r2` but no reply comes, move to the server. `ip route get 10.10.1.2` there shows where replies go.
4. When ping works end to end, test the port. "Connection refused" now points to the service: `ss -tlnp`.

Each step splits the path in two. The message changing from "timeout" to
"refused" is progress.

## Demo lab

Files are in
[`labs/linux/11-networking`](https://github.com/prasaisushant/learn/tree/main/labs/linux/11-networking).

```text
client 10.10.1.2 ---- 10.10.1.1 router 10.10.2.1 ---- 10.10.2.2 server
```

1. `sudo ./setup.sh`. Define a shortcut: `C="sudo ip netns exec client"`.
2. `$C ping -c 2 10.10.2.2`. Expected: replies with `ttl=63`, because one router reduced it from 64.
3. `$C curl -s http://10.10.2.2/`. Expected: `hello from server`.
4. `$C curl -m 3 http://10.10.2.2:81/`. Expected: a fast "Could not connect to server".
5. `$C curl -m 3 http://10.10.2.99/`. Expected: a failure after about 3 seconds, because no such host exists.
6. In a second terminal, run `sudo ip netns exec router tcpdump -nn -i r1 tcp port 80` and repeat step 3. Find the three handshake packets.
7. `sudo ./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between "refused" and a timeout?
2. Which route wins when several match?
3. What does `0.0.0.0:80` mean in `ss`?

**Apply**

4. Show which process uses UDP port 53.
5. Add a temporary route to `198.51.100.0/24` through `10.10.1.1`.
6. Capture only DNS traffic to a file, and read it back.

**Troubleshoot**

7. `dig` finds a name but the application says "Could not resolve host". Why?
8. Small requests work, but large downloads hang. What do you suspect?
9. A service answers on the server itself but not from outside. List three causes in the order you would check them.

**Design**

10. A server has two network cards in two subnets. What can go wrong with replies?
11. When would you use `/etc/hosts` in production?
12. How would you test the connection between two hosts without installing anything?

<details>
<summary>Solutions</summary>

1. Refused: the host answered with a reset. Timeout: nothing came back.
2. The longest prefix. Between equal prefixes, the lowest metric.
3. It listens on all IPv4 addresses.
4. `sudo ss -ulnp 'sport = :53'`
5. `sudo ip route add 198.51.100.0/24 via 10.10.1.1`
6. `sudo tcpdump -nn -i any -w /tmp/dns.pcap port 53`, then `tcpdump -nn -r /tmp/dns.pcap`.
7. The program uses the C library and may get another answer: `/etc/hosts`, search domains, a different resolver in a container, or its own cached failure. Compare with `getent hosts NAME`.
8. An MTU problem, common with VPNs and overlays. Test with `ping -M do -s 1472 HOST` and `tracepath HOST`.
9. It listens on 127.0.0.1 (`ss -tlnp`), a host firewall blocks it, or a network or cloud firewall blocks it.
10. Replies follow the default route and may leave through the other card. Reverse path filters or stateful firewalls then drop them. Use policy routing (`ip rule`).
11. Rarely: bootstrapping before DNS exists, or a short test. It is easy to forget and hard to manage.
12. `curl -v telnet://HOST:PORT`, or in Bash `timeout 3 bash -c '</dev/tcp/HOST/PORT' && echo open`.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "The client can't open `http://10.10.2.2/` any more. It
worked this morning."

There are three faults, one behind the other. Work from the client towards the
server.

<details>
<summary>Solution</summary>

1. **Router does not forward.** `ip netns exec router sysctl net.ipv4.ip_forward` shows 0. Set it to 1.
2. **Server has the wrong gateway.** With forwarding on, `tcpdump -i r2` on the router shows the echo request going out, then ARP questions for 10.10.2.254 from the server. `ip netns exec server ip route` shows `default via 10.10.2.254`. Fix: `ip netns exec server ip route replace default via 10.10.2.1`.
3. **Service listens on localhost.** Ping works now, but curl is refused. `ip netns exec server ss -tlnp` shows `127.0.0.1:80`. Start it again without `--bind 127.0.0.1`:

   ```bash
   sudo systemctl stop lab-net-web
   sudo systemd-run --unit=lab-net-web --collect ip netns exec server \
     python3 -m http.server 80 --directory /srv/lab-net
   ```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which command shows the route that the kernel uses for `10.0.0.5`? Type it.
= ip route get 10.0.0.5
= ip r get 10.0.0.5
= ip r g 10.0.0.5
! It asks the kernel for the real decision, with interface and source address.

? The answer to a SYN is an RST. What does curl report?
- A timeout after a long wait
+ A refused or failed connection, at once
- An unknown host
! The host answered, but nothing listens on that port.

? You ran `ip addr add`. Is the address still there after a reboot?
- Yes
+ No
! Write permanent settings with netplan.

? What does `ip neigh` show?
- The routers on the path
+ IP and MAC addresses of directly connected hosts
- Other users on the server
! It is the neighbour table, filled by ARP and NDP.

? Which file decides whether `/etc/hosts` is asked before DNS?
- `/etc/resolv.conf`
+ `/etc/nsswitch.conf`
- `/etc/hostname`
! The `hosts:` line gives the order.

? You change the network settings of a remote server. Which command is safest?
- `netplan apply`
+ `netplan try`
- `ip link set down`
! It goes back to the old settings unless you confirm.

? A reply from a Linux host arrives with TTL 63. How many routers are between you?
- 0
+ 1
- 63
! Linux starts at 64, and each router subtracts 1.

? The local firewall drops an incoming packet. Does tcpdump on this host show it?
+ Yes
- No
! tcpdump captures incoming packets before the firewall.

? Which sysctl must be 1 for Linux to forward IPv4 packets? Type its name.
= net.ipv4.ip_forward
= net/ipv4/ip_forward
! Without it, the host drops packets that are not for itself.

? A listening socket shows `Recv-Q 128` and `Send-Q 128`. What is wrong?
- The network is slow
+ The program accepts connections too slowly
- The port is blocked
! For a listening socket, these are the current and the maximum length of the accept queue.
```

## Common mistakes

- **"Ping works, so the network is fine."** Ping tests ICMP. It says nothing about the port.
- **"Ping fails, so the host is down."** ICMP may be filtered.
- **Checking only one direction.** Look at the return path.
- **Trusting `dig` for what a program sees.**

## In production

- **Containers:** each has its own namespace. `127.0.0.1` inside it is the container, not the host. To debug, use `sudo nsenter -t PID -n ss -tln`.
- **Kubernetes:** all containers in a pod share one network namespace. A Service address is implemented by rules on each node, so you cannot always ping it.
- **Cloud:** security groups drop silently, so a blocked port looks like a timeout.

## Oral questions

1. *A client cannot connect to a server. How do you find the fault?* Strong answer: error type, name, route, first hop, capture on both sides, listening socket, firewall, return path.
2. *Refused or timeout: what is the difference on the wire?* Strong answer: RST against silence, and which devices cause each.
3. *How does a host decide where to send a packet?* Strong answer: longest prefix, direct or gateway, ARP for the next hop, source address choice.
4. *What happens when a program looks up a name on Ubuntu?* Strong answer: nsswitch, hosts file, stub resolver, upstream server, cache.
5. *What is a network namespace?* Strong answer: separate stack, veth pairs, how containers use it.

## Cheat sheet

| Task | Command |
| --- | --- |
| Addresses, routes | `ip -br addr`, `ip route` |
| Route for one address | `ip route get ADDR` |
| Listening TCP and UDP | `sudo ss -tulnp` |
| Open connections | `ss -tnp state established` |
| Name as programs see it | `getent hosts NAME` |
| Test a port | `nc -vz HOST PORT` |
| Capture | `sudo tcpdump -nn -i any host ADDR and port PORT` |
| Path and MTU | `tracepath -n HOST` |

Flags: `S` SYN, `S.` SYN-ACK, `.` ACK, `P` push, `F` FIN, `R` reset.

## Primary sources

- [`ip-route(8)`](https://man7.org/linux/man-pages/man8/ip-route.8.html), [`ss(8)`](https://man7.org/linux/man-pages/man8/ss.8.html), [`network_namespaces(7)`](https://man7.org/linux/man-pages/man7/network_namespaces.7.html), [`listen(2)`](https://man7.org/linux/man-pages/man2/listen.2.html)
- [`tcpdump(1)`](https://www.tcpdump.org/manpages/tcpdump.1.html)
- [Netplan documentation](https://netplan.readthedocs.io/en/stable/)
- [`systemd-resolved.service(8)`](https://www.freedesktop.org/software/systemd/man/latest/systemd-resolved.service.html)
- [RFC 9293: Transmission Control Protocol](https://www.rfc-editor.org/rfc/rfc9293)
