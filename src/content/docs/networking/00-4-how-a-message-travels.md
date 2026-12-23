---
title: The journey of one message
description: Packets, names, ports, client and server. One message is followed from your finger to a web server and back, step by step.
sidebar:
  label: "4. The journey of one message"
  order: 0.4
---

*Reading time: about 15 minutes. You need: the three pages before this one.*

You type `www.example.com` and press Enter. A page appears. You now know the boxes, the bits and the addresses. Three small pieces are still missing. Then you will see the whole journey in one picture.

The three pieces are **packets**, **names** and **ports**.

## Piece 1: Packets

```guess
? A friend wants to send you a book by post, but the post takes only thin envelopes. What would you do?
- Write a shorter book
+ Put every page into its own envelope, with a page number
! And this is exactly what a computer does with your photo.
```

A photo is large. A computer cuts it into small pieces. Each piece gets a label with **who sends it**, **who should get it** and **which number it has**. A piece with its label is a **packet**.

```scene
title A photo of Mira's cake is cut into packets
a phone 0,0 "Mira's phone"
b laptop 100,0 "Your laptop"
p1 letter 70,0 "Piece 1"
p2 letter 50,0 "Piece 2"
p3 letter 30,0 "Piece 3"
a -- p3
p3 -- p2
p2 -- p1
p1 -- b
```

Why all this work? Because it solves three problems at once:

```cards
person | Others are not blocked | While your large film runs through the cable, the short message of somebody else fits in between.
gear | A small repair is enough | If one piece gets lost, only this one is sent again. Not the whole film.
router | There can be a detour | If a road is suddenly closed, the next pieces take another one.
```

The other computer collects the pieces, sorts them by number, and puts the photo together. If number 2 is missing, it says: "Number 2 again, please."

```fact
The pieces of one photo can travel on different roads.
Piece 3 can arrive before piece 2. Nobody minds, because each piece has a number.
```

## Piece 2: Names

A computer can only send to a number such as `203.0.113.10`. A human can only remember a name such as `www.example.com`. So somebody must translate.

You know this from your phone. You press "Mum", and the phone looks up the number. For the internet, this phone book is called **DNS**, the domain name system.

```scene
title Before anything else, your laptop asks the phone book
l laptop 5,0 "Your laptop"
d book 95,0 "DNS server" "the phone book"
l -- d
step You typed a name. The laptop cannot send to a name. So it asks. | l>d "Number of www.example.com?" | hi l
step The DNS server knows it, or asks others until it knows it. | d>l "203.0.113.10" green | hi d
step Now the laptop has a number, and the real journey can begin. | | hi l
```

This is the **fourth setting** that every device needs, after address, street size and gateway: **the address of a DNS server**. Usually, it also comes by itself.

```guess
? The phone book is broken, but everything else works. What does a user see?
- One website is slow
+ No website opens by its name, although the line is fine
- Printing stops
! Users then say "The internet is down". But it is not. Only the names are missing. Professionals have a joke about this: "It is always DNS."
```

## Piece 3: Ports

A packet arrives at a computer. But on this computer, many programs run: a web server, a mail server, a game. Which one should get it?

Think of a large house. The street and the number bring the postman to the **house**. But he also needs the number of the **flat**.

```scene
title One house, several flats: one address, several ports
p letter 0,0.6 "Packet" "to 203.0.113.10, port 443"
s server 45,0.6 "Server" "203.0.113.10"
w lock 95,0 "443: web pages"
m letter 95,0.95 "25: mail"
h key 95,1.9 "22: login"
p -- s
s -- w
s -- m
s -- h
p>s
s>w "443" green
```

- The **IP address** finds the **computer**.
- The **port** finds the **program** on it.

**And the way back?** On your phone, ten programs run. How does the answer find the right one? Your browser gets a port, too: a random high number, for example 47336. The packet carries it along as the sender, "from 192.168.1.11, port 47336". The server answers to exactly this port, and so the page lands in the browser and not in the game.

A port is only a number. There is no hole and no socket behind it. The services that everybody uses have fixed numbers, so that nobody has to ask:

| Port | What waits there |
| --- | --- |
| 443 | Web pages, encrypted (`https`) |
| 80 | Web pages, not encrypted (`http`) |
| 53 | DNS, the phone book |
| 25 | Mail between mail servers |
| 22 | SSH, for working on another computer |

You do not have to learn them today. You will see them so often that they stay by themselves.

## Who asks, and who answers

Two more words, and they are easy.

- The one who **asks** is the **client**. Your browser is a client.
- The one who **waits and answers** is the **server**.

```scene
title In the café: the guest asks, and the counter answers
g person 10,0 "Guest" "client"
c cafe 90,0 "Counter" "server"
g -- c
g>c "One coffee, please"
c>g "Here you are" green
```

A server is not a special kind of machine. It is a **role**. On the next page, you will turn your own computer into a server with one line, and it takes three seconds.

## The whole journey

Now we put everything together. This is the picture that all other pages come back to. Go through it slowly, twice if you like.

```scene
title From Enter to the finished page
l laptop 0,0.7 "Your laptop" "192.168.1.11"
r router 36,0.7 "Router" "192.168.1.1"
i internet 68,0.7 "Internet"
w server 100,0.7 "Web server" "203.0.113.10"
d book 68,1.95 "DNS server"
l -- r
r -- i
i -- w
i -- d
step You type **www.example.com** and press Enter. The laptop has only a name, and it needs a number. | | hi l
step So it asks the phone book. The DNS server lives in another street, so the question goes through the router. | l>r>i>d "which number?" purple | hi d
step The answer comes back: **203.0.113.10**. | d>i>r>l "203.0.113.10" purple | hi l
step Is this address in my street? No. So the packet goes to the **default gateway**, the router. On the label stands also the port: 443. | l>r "to 203.0.113.10, port 443" | hi l,r
step The router passes it on to the next router, and that one to the next. There are often 10 to 20 of them. | r>i>w "page, please" | hi i
step The web server looks at the port: 443, so the packet is for the web program. It takes the page and cuts it into packets. | | hi w
step The packets travel back to your address. Your laptop puts them in order. **The page appears.** | w>i>r>l "page, in pieces" green | hi l
```

All of this happens in a fraction of a second. And it happens again for every picture on the page.

## Why this picture is worth gold

```story
On a Monday morning, Mira calls. "The website of our cake supplier does not open!"
A person without this picture says: "Switch everything off and on again."
You ask four short questions. Does the laptop have an address? Does the router answer? Does the phone book answer? Does the supplier's server answer? Each question tests one station of the journey. The first "no" is the place where you look.
```

This is the whole art of troubleshooting. Not magic, and not years of secret knowledge: **know the stations, and test one after the other.**

## Check yourself

```quiz
? Why is a large file cut into packets?
- Because cables are thin
+ So that others can send in between, and only lost pieces are repeated
- To make it secret
! Sharing the line and small repairs are the two main reasons.
? What does DNS do?
+ It finds the number that belongs to a name
- It gives your phone an address
- It encrypts web pages
! It is the phone book of the internet.
? What finds the right *program* on a computer?
- The MAC address
- The IP address
+ The port
! The IP address is the house, and the port is the flat.
? Your browser opens a web page. What is your browser?
+ A client
- A server
! It asks. The web server waits and answers.
? Put in the missing word: a packet for another street goes first to the default ...
~ gateway
! The default gateway is the router of your own street.
```

```next
You can tell the whole story of a web page, from your finger to the server and back.
Until now, you had to believe me. That ends here. Every one of these steps can be **seen** on your own computer, and you need only a handful of short commands.
/networking/00-5-first-commands/ | See it with your own eyes
```
