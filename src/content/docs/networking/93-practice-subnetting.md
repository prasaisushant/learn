---
title: "Practice: subnetting drills"
description: "Forty short tasks on network addresses, broadcast addresses, hosts, prefixes, wildcard masks and summaries, checked in the browser."
sidebar:
  label: "Practice: subnetting"
  order: 93
---

In an exam you have about **one minute** for a subnetting question, without a calculator. That only works with practice. These forty tasks are short. Work on paper, type the answer, check.

**The method in four lines** ([Subnetting](/networking/04-subnetting/) explains it slowly):

1. Block size = 256 minus the interesting number of the mask. For /26: 256 - 192 = 64.
2. Count in blocks: 0, 64, 128, 192.
3. Network = the start of the block in which the address lies. Broadcast = the next block minus 1.
4. Usable hosts = 2 to the power of the host bits, minus 2.

| Prefix | /25 | /26 | /27 | /28 | /29 | /30 |
| --- | --- | --- | --- | --- | --- | --- |
| Mask, last number | 128 | 192 | 224 | 240 | 248 | 252 |
| Block | 128 | 64 | 32 | 16 | 8 | 4 |
| Hosts | 126 | 62 | 30 | 14 | 6 | 2 |

For /17 to /24, the same numbers stand in the **third** place, for /9 to /16 in the second.

**Goal:** each part in 10 minutes with at least 9 correct answers. Repeat it after a day, a week and a month.

## Part 1: network address

```quiz
? What is the network address of 10.202.24.19/27? Type it without the prefix.
= 10.202.24.0
! Block size 32 in the fourth place. The network is 10.202.24.0/27.

? What is the network address of 10.187.29.233/29? Type it without the prefix.
= 10.187.29.232
! Block size 8 in the fourth place. The network is 10.187.29.232/29.

? What is the network address of 10.123.46.142/28? Type it without the prefix.
= 10.123.46.128
! Block size 16 in the fourth place. The network is 10.123.46.128/28.

? What is the network address of 10.63.114.162/28? Type it without the prefix.
= 10.63.114.160
! Block size 16 in the fourth place. The network is 10.63.114.160/28.

? What is the network address of 10.203.25.250/29? Type it without the prefix.
= 10.203.25.248
! Block size 8 in the fourth place. The network is 10.203.25.248/29.

? What is the network address of 10.68.148.108/26? Type it without the prefix.
= 10.68.148.64
! Block size 64 in the fourth place. The network is 10.68.148.64/26.

? What is the network address of 192.168.60.147/19? Type it without the prefix.
= 192.168.32.0
! Block size 32 in the third place. The network is 192.168.32.0/19.

? What is the network address of 192.168.92.27/20? Type it without the prefix.
= 192.168.80.0
! Block size 16 in the third place. The network is 192.168.80.0/20.

? What is the network address of 192.168.96.96/22? Type it without the prefix.
= 192.168.96.0
! Block size 4 in the third place. The network is 192.168.96.0/22.

? What is the network address of 192.168.32.145/18? Type it without the prefix.
= 192.168.0.0
! Block size 64 in the third place. The network is 192.168.0.0/18.
```

## Part 2: broadcast and last address

```quiz
? What is the broadcast address of the network in which 172.26.238.150/29 lies?
= 172.26.238.151
! Block size 8 in the fourth place. Network 172.26.238.144/29, and the broadcast address is the last one.

? What is the last usable address in the network of 172.25.127.204/28?
= 172.25.127.206
! Block size 16 in the fourth place. The broadcast address is 172.25.127.207, one less is the last usable one.

? What is the broadcast address of the network in which 192.168.124.21/26 lies?
= 192.168.124.63
! Block size 64 in the fourth place. Network 192.168.124.0/26, and the broadcast address is the last one.

? What is the last usable address in the network of 172.31.175.187/29?
= 172.31.175.190
! Block size 8 in the fourth place. The broadcast address is 172.31.175.191, one less is the last usable one.

? What is the broadcast address of the network in which 172.18.60.132/28 lies?
= 172.18.60.143
! Block size 16 in the fourth place. Network 172.18.60.128/28, and the broadcast address is the last one.

? What is the last usable address in the network of 10.175.77.239/22?
= 10.175.79.254
! Block size 4 in the third place. The broadcast address is 10.175.79.255, one less is the last usable one.

? What is the broadcast address of the network in which 172.17.39.196/22 lies?
= 172.17.39.255
! Block size 4 in the third place. Network 172.17.36.0/22, and the broadcast address is the last one.

? What is the last usable address in the network of 192.168.160.88/23?
= 192.168.161.254
! Block size 2 in the third place. The broadcast address is 192.168.161.255, one less is the last usable one.

? What is the broadcast address of the network in which 192.168.254.149/21 lies?
= 192.168.255.255
! Block size 8 in the third place. Network 192.168.248.0/21, and the broadcast address is the last one.

? What is the last usable address in the network of 10.47.138.122/22?
= 10.47.139.254
! Block size 4 in the third place. The broadcast address is 10.47.139.255, one less is the last usable one.
```

## Part 3: prefixes, masks and hosts

```quiz
? Which is the longest prefix (smallest network) with room for 25 hosts? Type it with the slash, like /24.
= /27
= 27
! /27 has 30 usable addresses, /28 only 14.

? Which is the longest prefix (smallest network) with room for 60 hosts? Type it with the slash, like /24.
= /26
= 26
! /26 has 62 usable addresses, /27 only 30.

? Which is the longest prefix (smallest network) with room for 100 hosts? Type it with the slash, like /24.
= /25
= 25
! /25 has 126 usable addresses, /26 only 62.

? Which is the longest prefix (smallest network) with room for 500 hosts? Type it with the slash, like /24.
= /23
= 23
! /23 has 510 usable addresses, /24 only 254.

? Which is the longest prefix (smallest network) with room for 12 hosts? Type it with the slash, like /24.
= /28
= 28
! /28 has 14 usable addresses, /29 only 6.

? Write the mask of /27 with four numbers.
= 255.255.255.224
! 27 ones from the left.

? Write the mask of /20 with four numbers.
= 255.255.240.0
! 20 ones from the left.

? Write the mask of /29 with four numbers.
= 255.255.255.248
! 29 ones from the left.

? You divide 10.20.30.0/24 into networks with /28. How many do you get?
= 16
! 28 minus 24 is 4 bits: 2 to the power of 4.

? Which prefix do you give a line between two routers, if every address counts?
- /24
- /29
+ /31
! RFC 3021: both addresses are usable. /30 is the classic answer if /31 is not offered.
```

## Part 4: wildcards, summaries, near or far

```quiz
? Which wildcard mask fits 10.8.0.0/21?
= 0.0.7.255
! 255.255.255.255 minus 255.255.248.0.

? Which wildcard mask fits 192.168.96.0/20?
= 0.0.15.255
! 255.255.255.255 minus 255.255.240.0.

? Which wildcard mask fits 172.16.5.64/27?
= 0.0.0.31
! 255.255.255.255 minus 255.255.255.224.

? Summarize 10.1.8.0/24 to 10.1.11.0/24 (4 networks). Type the network with its prefix.
= 10.1.8.0/22
! 4 networks are 2 bits: 24 minus 2 is 22, and 8 is a multiple of 4.

? Summarize 172.20.16.0/24 to 172.20.31.0/24 (16 networks). Type the network with its prefix.
= 172.20.16.0/20
! 16 networks are 4 bits: /20.

? The PC has 192.168.5.70/26. Does it send packets for 192.168.5.130 directly or to the gateway?
- Directly
+ To the gateway
! Its network is 192.168.5.64/26, up to 192.168.5.127.

? The PC has 10.10.14.9/21. Does it send packets for 10.10.9.200 directly or to the gateway?
+ Directly
- To the gateway
! Its network is 10.10.8.0/21, up to 10.10.15.255.

? The PC has 172.16.40.33/28. Does it send packets for 172.16.40.50 directly or to the gateway?
- Directly
+ To the gateway
! Its network is 172.16.40.32/28, up to 172.16.40.47.

? Which address can you give to a PC?
- 192.168.1.64/26
+ 192.168.1.126/26
- 192.168.1.127/26
! .64 is the network, .127 the broadcast address.

? Two PCs in one cable network: 10.0.0.20/24 and 10.0.0.200/25. What happens?
- Everything works
+ The first sends directly, the answer of the second goes to its gateway or fails
- Nothing can be sent at all
! For the second PC, its network is 10.0.0.128/25, and .20 is not in it. Different masks in one network are a fault.
```

## More tasks, without end

`ipcalc` or Python checks every task that you invent yourself:

```bash
python3 -c 'import ipaddress as i; n=i.ip_interface("10.4.77.130/26").network; print(n, n.netmask, n.broadcast_address, n.num_addresses-2)'
```

- `import ipaddress as i`: load the module for addresses, with the short name `i`.
- `ip_interface("10.4.77.130/26").network`: the network in which this address lies.
- The four values: network, mask, broadcast address, usable addresses.
