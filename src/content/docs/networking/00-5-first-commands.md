---
title: See it with your own eyes
description: Your first network commands, with every part of the output explained. At the end, your own computer is a web server.
sidebar:
  label: "5. See it with your own eyes"
  order: 0.5
---

*Tested on Ubuntu 26.04.1 LTS. Reading and trying: about 30 minutes. You need: the pages before this one.*

Until now, you had to believe me. Now you become a detective. With five short commands, you can see addresses, neighbours, the door to the world and open ports. And at the end of this page, **your own computer is a web server.** It takes one line.

## Where do I type this?

Commands are typed into a window called **terminal**. You type a line, press Enter, and the computer answers with text. There is nothing to click.

You need a Linux machine. If you have none, the Linux notes show how to [get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice). It costs nothing, and you cannot break anything important in it. Most of the commands exist on Windows and on a Mac too, with other names. They are in the table at the end.

**How to read the examples.** A box with only a command is for you to type:

```bash
hostname
```

A box that begins with `$` shows a command **and** its answer. Do not type the `$`. It only means "here you type":

```console
$ hostname
lab
```

`hostname` asks: "What is this computer called?" The answer here is `lab`. Yours will be different, and this is fine.

## Question 1: What is my address?

```bash
ip -br addr
```

`ip` is the tool for everything about the network. `addr` means "show me the addresses". `-br` means "brief", so one short line for each network card.

```console
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128 
enp0s2           UP             10.0.2.15/24 metric 100 fec0::5054:ff:fe12:3456/64 fe80::5054:ff:fe12:3456/64 
```

Do not be afraid of the long line. Look at it from left to right:

```boxes
title The second line, piece by piece
row
seg enp0s2 | name of the network card | blue | 2
seg UP | it is switched on | green | 1
seg 10.0.2.15 | the IP address | orange | 2
seg /24 | size of the street | purple | 1
seg fe80:: … | newer, long addresses | gray | 2
```

- **`enp0s2`** is the name that Linux gave to the network card. On your machine, it may be `eth0`, `ens33` or `wlan0`.
- **`UP`** means: the card is on and has a connection. If you see `DOWN` here, look at the cable.
- **`10.0.2.15/24`** is what you were looking for. The street is `10.0.2`, and the house number is `15`.
- `metric 100` is only important if there are several ways out. Ignore it for now.
- The long parts with letters and `::` are addresses of the newer kind, **IPv6**. They have their own page later. Ignore them for now, too.

And the first line, **`lo`**? This is a card that does not exist as a thing. Its address `127.0.0.1` always means "**myself**". A program that wants to talk to another program on the same computer uses it. It also has a name: `localhost`.

```guess
? You see `DOWN` instead of `UP` behind the network card. Where do you look first?
+ At the cable or the Wi-Fi switch
- At the DNS server
- At the website
! Without a connection at the bottom, nothing above it can work. Always begin at the bottom.
```

## Question 2: Where is my door?

You remember the default gateway, the router that takes letters to other streets. Ask for it:

```bash
ip route
```

```console
$ ip route
default via 10.0.2.2 dev enp0s2 proto dhcp src 10.0.2.15 metric 100 
10.0.2.0/24 dev enp0s2 proto kernel scope link src 10.0.2.15 metric 100 
10.0.2.2 dev enp0s2 proto dhcp scope link src 10.0.2.15 metric 100 
10.0.2.3 dev enp0s2 proto dhcp scope link src 10.0.2.15 metric 100 
```

(`scope link` = on this cable. And the 0 at the end of `10.0.2.0/24` stands for the whole street.)

Two lines are important. Read them like sentences:

| Line | In plain words |
| --- | --- |
| `10.0.2.0/24 dev enp0s2` | "Everything in the street 10.0.2: directly through the card `enp0s2`." |
| `default via 10.0.2.2` | "Everything else: give it to 10.0.2.2." **This is the gateway.** |

`via` means "by way of", and `dev` means "through this card" (device). `proto dhcp` tells you that this setting came by itself, from the DHCP service. `proto kernel` means that Linux wrote the line itself. `src` is the own address that is used as the sender. The last two lines are single addresses in the same street. Some networks have them, and many do not.

Do you see it? This is **exactly** the question from the page about addresses: "Is it in my street? If not, take the door." It is written here, on your own computer.

## Question 3: Are you there?

The most famous network command in the world is `ping`. It sends a tiny packet that says: "Are you there?" The other side answers: "Yes."

Take the address of your gateway from question 2, and put it here in place of `10.0.2.2`:

```bash
ping -c 4 10.0.2.2
```

`-c 4` means: count to 4, then stop. (Without it, `ping` goes on for ever. Then press **Ctrl** and **C** together to stop it.)

```console
$ ping -c 4 10.0.2.2
PING 10.0.2.2 (10.0.2.2) 56(84) bytes of data.
64 bytes from 10.0.2.2: icmp_seq=1 ttl=255 time=3.43 ms
64 bytes from 10.0.2.2: icmp_seq=2 ttl=255 time=1.15 ms
64 bytes from 10.0.2.2: icmp_seq=3 ttl=255 time=1.09 ms
64 bytes from 10.0.2.2: icmp_seq=4 ttl=255 time=1.06 ms

--- 10.0.2.2 ping statistics ---
4 packets transmitted, 4 received, 0% packet loss, time 3007ms
rtt min/avg/max/mdev = 1.055/1.680/3.425/1.007 ms
```

```scene
title What ping does
a laptop 10,0 "Your computer" "10.0.2.15"
b router 90,0 "Gateway" "10.0.2.2"
a -- b
step "Are you there?" The computer starts a stopwatch. | a>b "Are you there?" | hi a
step "Yes!" The stopwatch stops: 3.43 ms. This is one line of the output. | b>a "Yes!" green | hi b
```

Look only at these three things:

- **`time=3.43 ms`**: there and back took 3.43 milliseconds. A millisecond is one thousandth of a second.
- **`4 received`**: four answers came back.
- **`0% packet loss`**: nothing was lost.

The rest, so that nothing stays a secret: `icmp_seq` is the number of the packet. `ttl` is a counter that protects against endless circles ([page 1 of the next part](/networking/01-what-is-a-network/) shows it). `56(84) bytes` is the size of the packet without and with its labels. `time 3007ms` is how long the whole test took, because `ping` waits one second between two packets. The last line shows the smallest, the average and the largest time, and how much they vary.

**And when nobody is there?** I asked for an address that does not exist in my street:

```console
$ ping -c 2 -W 2 10.0.2.77
PING 10.0.2.77 (10.0.2.77) 56(84) bytes of data.

--- 10.0.2.77 ping statistics ---
2 packets transmitted, 0 received, 100% packet loss, time 1010ms
```

`-W 2` means: wait 2 seconds for an answer at most. `0 received, 100% packet loss`: silence.

**On Windows,** the line says `Reply from 10.0.0.1: bytes=32 time=1ms TTL=64`. `bytes=32` is only the size of the data in each question. Windows sends 32 bytes, Linux 56.

```fact
The name comes from submarines.
Mike Muuss wrote the program in 1983 in one evening. He named it after the sound of sonar: you send out a "ping" and listen for the echo.
```

## Question 4: Who lives in my street?

Your computer keeps a small list of the neighbours it has spoken to, with their MAC addresses. Look at it:

```console
$ ip neigh
10.0.2.2 dev enp0s2 lladdr 52:55:0a:00:02:02 REACHABLE 
10.0.2.3 dev enp0s2 lladdr 52:55:0a:00:02:03 REACHABLE 
10.0.2.77 dev enp0s2 FAILED 
```

There they are, both addresses in one line: the IP address on the left ("where"), and the MAC address behind `lladdr` ("who"). `REACHABLE` means: I spoke to this one a moment ago.

And look at the last line. `10.0.2.77` is the address that I tried before. `FAILED`: "I called for this one, and nobody answered." **The computer remembered my failed attempt.** Now you can see things that most people never see.

## The best part: be a server

You know that a server is only a role: a program that waits and answers. So let us take this role.

**Step 1.** Make a directory with one small web page:

```bash
mkdir mysite
cd mysite
echo '<h1>Hello from my own server</h1>' > index.html
```

`mkdir` makes a directory, and `cd` goes into it. `echo` writes a text, and `> index.html` puts this text into a file with the name `index.html`. `<h1>` means "large heading" in the language of web pages.

**Step 2.** Start the server:

```bash
python3 -m http.server 8000
```

Python is a programming language that is already installed. `-m http.server` starts a small web server that comes with it. `8000` is the **port**. The terminal now seems to hang. This is right: the server is **waiting**.

**Step 3.** Open a **second** terminal window, and ask your server for the page. `curl` is a browser without a window. It shows only the text. `-s` means "silent": no progress table.

```console
$ curl -s http://localhost:8000
<h1>Hello from my own server</h1>
```

**That is your page, from your server, over the network.** If your Linux machine has a desktop, open `http://localhost:8000` in the browser. You will see it as a large heading.

Now look into the first window. The server wrote a line:

```console
127.0.0.1 - - [23/Dec/2026 12:07:12] "GET / HTTP/1.1" 200 -
```

Who asked (`127.0.0.1`, you yourself), when, what (`GET /` means "give me the start page"), and the result: `200` means "all right". The dashes are empty fields, and `HTTP/1.1` is the version of the language.

**Step 4.** Which doors are open on your computer? In the second window:

```console
$ ss -tln
State  Recv-Q Send-Q Local Address:Port Peer Address:Port
LISTEN 0      4096         0.0.0.0:22        0.0.0.0:*   
LISTEN 0      4096   127.0.0.53%lo:53        0.0.0.0:*   
LISTEN 0      5            0.0.0.0:8000      0.0.0.0:*   
LISTEN 0      4096      127.0.0.54:53        0.0.0.0:*   
LISTEN 0      4096            [::]:22           [::]:*   
```

`ss` shows connections. `-t` means TCP, `-l` "only those that listen", and `-n` "show numbers". Every line is a program that **waits for visitors**. The number behind the last colon in the column `Local Address:Port` is the port. There is your 8000! And 22 is the login service SSH, and 53 a small DNS helper. (`Recv-Q` and `Send-Q` are queues. They come much later.)

And the strange addresses in front of the port?

| You see | In plain words |
| --- | --- |
| `LISTEN` | This program sits and waits |
| `0.0.0.0:8000` | Waits at **all** addresses of this computer. Others may knock, too |
| `127.0.0.53%lo:53` | Waits only for this computer itself. `lo` is the inner card, "myself". All addresses that begin with 127 mean the same |
| `[::]:22` | The same as `0.0.0.0`, for the new kind of addresses (IPv6) |
| `Peer Address:Port` `0.0.0.0:*` | The other side. Nobody is connected yet, anybody may come |

**Step 5.** Go back to the first window and press **Ctrl** and **C**. The server stops. Ask again:

```console
$ curl -s http://localhost:8000
$ curl http://localhost:8000
curl: (7) Failed to connect to localhost port 8000 after 18 ms: Could not connect to server
```

With `-s`, `curl` is silent even about errors. Without it, you see the reason (we left out the progress table here): nobody waits behind this door any more.

```scene
title What just happened, all on one computer
c person 5,0 "curl" "the client"
p lock 50,0 "Port 8000"
s server 95,0 "Python" "the server"
c -- p
p -- s
step The server program waits at port 8000. | | hi s
step `curl` knocks at port 8000 and asks for the page. | c>p>s "GET /" | hi p
step The server answers with the page and the number 200: all right. | s>p>c "200 + page" green | hi c
step You stop the server. Now nobody is behind the door, and `curl` says: could not connect. | c>p "GET /" red | hi p
```

## The same on Windows and on a Mac

These commands do the same job. We did not run them for this page.

| Question | Linux | Windows (PowerShell) | Mac |
| --- | --- | --- | --- |
| What is my address? | `ip -br addr` | `ipconfig` | `ifconfig` |
| Where is my door? | `ip route` | `ipconfig`, line "Default Gateway" | `netstat -rn`, line "default" |
| Are you there? | `ping -c 4 ADDRESS` | `ping ADDRESS` | `ping -c 4 ADDRESS` |
| Who lives in my street? | `ip neigh` | `arp -a` | `arp -a` |
| Which doors are open? | `ss -tln` | `netstat -an` | `netstat -an` |

## Your first case

```story
The laptop at the counter shows no websites. Mira looks at you.
You type `ip -br addr`: it has the address 192.168.1.11/24. Good. You type `ip route`: the gateway is 192.168.1.1. You type `ping -c 4 192.168.1.1`: four answers. Good.
You type `ping -c 4 1.1.1.1`, a computer far away on the internet: four answers. Good.
Then you try `ping -c 4 www.example.com`, and the answer is: `Temporary failure in name resolution`.
```

```guess
? Which station of the journey is broken?
- The cable
- The router
+ The phone book, DNS
! "Name resolution" means translating a name into a number. The address is there, the router answers, and even a computer on the internet answers by its number. Only the names fail. You found the fault in five commands, and you have not touched a single cable.
```

## Check yourself

```quiz
? Which command shows your own IP address on Linux in short form?
= ip -br addr
~ ip -brief addr
~ ip -br a
~ ip -br address
! `-br` means brief.
? In the output of `ip route`, which word marks the line with the gateway?
= default
! "default via 10.0.2.2" means: everything else goes there.
? What does `127.0.0.1` always mean?
- The router
+ This computer itself
- The DNS server
! Its name is localhost.
? `ping` shows "4 packets transmitted, 0 received". What does this tell you?
+ No answer came back
- The other computer is certainly broken
! You only know that no answer came. Some devices are fine and do not answer on purpose.
? Your web server runs on port 8000. What did the program need to become a server?
- A special expensive computer
+ Only to wait on a port and answer
! Server is a role.
```

```next
You can find your address, your gateway and your neighbours, and you have run your own web server.
You now know more about networks than most people who use them all day. One short page is left before the Blue Cup opens: a list of all the words, so that no page can surprise you.
/networking/00-6-words/ | The words, on one page
```
