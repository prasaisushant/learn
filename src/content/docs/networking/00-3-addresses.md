---
title: Two addresses for one device
description: MAC address, IP address, the size of the street and the default gateway, explained slowly and without calculation.
sidebar:
  label: "3. Two addresses for one device"
  order: 0.3
---

*Reading time: about 15 minutes. You need: the two pages before this one.*

Every phone, every laptop and every printer has **two** addresses at the same time. Not one. Two. Nearly every beginner asks: "Why? Was one not enough?"

By the end of this page, you will be able to explain it to somebody else. Let us begin with a person.

## Who are you, and where are you?

```scene
title The same person, two different questions
p person 50,0 "Asha"
f key 12,0 "Fingerprint" "who?"
h house 88,0 "Street and number" "where?"
f -- p
p -- h
```

- Asha's **fingerprint** says **who** she is. She has had it since she was born. If she moves to another city, it stays the same.
- Her **postal address** says **where** she lives now. If she moves, she gets a new one.

If you want to send Asha a letter, the fingerprint does not help. The postman cannot see from a fingerprint in which city he should look. You need the postal address.

But when the postman stands in front of a house with ten people, then he must know **which** of them is Asha.

A device has the same two:

```cards
key | MAC address: who? | Given by the factory. Normally it stays the same. (Many phones show an invented one in each Wi-Fi, so that nobody can follow them.) Example: `00:50:56:12:34:56`
house | IP address: where? | Given by the network in which the device is now. Example: `192.168.1.11`
```

## The MAC address

The network card is the part of a device that has the cable socket or the Wi-Fi antenna. In the factory, each card gets its own number: the **MAC address**.

It is written in hexadecimal, the short way for bits that you saw on the last page. Six pairs, so six bytes:

```boxes
title A MAC address has six bytes. The first half names the maker of the card
row
seg 00 | | blue
seg 50 | | blue
seg 56 | | blue
seg 12 | | green
seg 34 | | green
seg 56 | | green
row
seg which factory | | blue | 3
seg which card of this factory | | green | 3
```

The **switch** works with MAC addresses. It keeps a small list: "the card with this number is behind socket 3".

A MAC address is only used **inside one place**, in your home or in the Blue Cup. No router passes it on to the world.

## The IP address

When a device joins a network, it gets an **IP address**. It has four numbers with dots between them:

```boxes
title An IP address: four numbers, each from 0 to 255
row
seg 192 | first byte | orange
seg 168 | second byte | orange
seg 1 | third byte | orange
seg 11 | fourth byte | purple
```

You already know why each number ends at 255: each one is one byte, eight switches.

If your phone is at home, it may have `192.168.1.11`. At school, the same phone gets another one, for example `10.0.5.23`. It is still the same phone, but it is in another place. So it needs another address, as Asha does when she moves.

## The first part is the street

Here is the most useful idea of the page. An IP address has **two parts**, like "Garden Street 11":

```boxes
title The same address, read like a postal address
row
seg 192.168.1 | the street | orange | 3
seg 11 | the house | purple | 1
```

All devices in the same network live in the **same street**, and each has a **different house number**:

```scene
title Four devices in the street 192.168.1
sw switch 50,0 "Switch"
a laptop 5,1 "Laptop" "192.168.1.11"
b phone 35,1 "Phone" "192.168.1.12"
c printer 65,1 "Printer" "192.168.1.20"
d router 95,1 "Router" "192.168.1.1"
a -- sw
b -- sw
c -- sw
d -- sw
```

**How long is the part with the street?** You cannot see it from the address alone. Therefore, a small number is written behind it: `192.168.1.11/24`.

`/24` means: "The first **24 bits** are the street." One number has 8 bits, so 24 bits are 8 + 8 + 8: **the first three numbers**. This is the most common size in homes and small offices.

For now, it is enough to know:

> With `/24`, the first three numbers are the street, and the last one is the house.

There are other sizes, and there is a clever way to calculate them. It comes later, on its own pages, when you need it.

## The question that every device asks

Before a device sends anything, it asks itself **one** question. It is the most important question in all networks:

> **Is the receiver in my street?**

```scene
title Mira's laptop wants to send two letters
me laptop 0,0.6 "Laptop" "192.168.1.11"
sw switch 33,0.6 "Switch"
pr printer 33,1.75 "Printer" "192.168.1.20"
r router 66,0.6 "Router" "192.168.1.1"
w server 100,0.6 "Web server" "203.0.113.10"
me -- sw
sw -- pr
sw -- r
r -- w
step The first letter is for 192.168.1.20. The laptop compares: my street is 192.168.1, and the street of the letter is 192.168.1. | | hi me,pr
step **The same street.** So it sends the letter directly to the printer. The router has nothing to do. | me>sw>pr "directly" green | hi pr
step The second letter is for 203.0.113.10. My street is 192.168.1, and the other one is 203.0.113. | | hi me,w
step **Another street.** The laptop does not know the way there. But it knows one who does: the router. | me>sw>r "please pass it on" orange | hi r
step The router takes care of the rest. | r>w "from router to router" orange | hi w
```

Try it with your own examples. Change the last address and watch what happens:

```try
street
```

## The door has a name: default gateway

The router that takes all letters for other streets has a special name in the settings of every device: the **default gateway**. "Default" means "if nothing else fits". "Gateway" is a gate, a way out.

So in its settings, a device needs:

```cards
house | Its own IP address | Where am I? For example `192.168.1.11`
cable | The size of the street | Which part is the street? For example `/24`
router | The default gateway | Who takes my letters to other streets? For example `192.168.1.1`
```

There is a fourth one, for names such as `www.example.com`. You will meet it on the next page.

```guess
? Mira typed the wrong default gateway into a laptop. What still works?
- Nothing at all
+ Printing in the café, because the printer is in the same street
- Websites, but no printing
! In your own street, you need no gateway. Only the way out is missing. So "printing works, websites do not" is a hint: look at the gateway.
```

You have just solved a real fault only by thinking. This is how professionals do it, too.

## So why two addresses?

Now you can answer it yourself. Try it before you open this:

<details>
<summary>Why does a device need a MAC address and an IP address?</summary>

The **IP address** finds the right **street**, anywhere in the world. A router in Japan does not need to know every single device. It only needs to know in which direction the street lies.

The **MAC address** finds the right **device** at the end, in this street.

With only the IP address, the last metre would be missing: which of the cards on this switch is it? With only the MAC address, every router in the world would need a list of billions of cards, because a factory number does not say where the card is now.

</details>

## Who gives out the addresses?

Did you ever type an IP address into your phone? Probably not. When your phone joins the Wi-Fi, it calls: "I am new here. Can somebody give me an address?" The box at home answers: "Take 192.168.1.12."

This small service has the name **DHCP**. There is a whole page about it later. For now, remember only: **normally, addresses come by themselves.**

```fact
Millions of homes have exactly the same addresses inside.
The address 192.168.1.1 exists in your home, at your neighbour's and in cafés all over the world. How can this work without chaos? There is a trick, and it saved the internet. You will find it out in the part about NAT.
```

## Check yourself

```quiz
? Which address says *where* a device is now?
- The MAC address
+ The IP address
! The MAC address belongs to the card and says who it is.
? Which part of `192.168.1.11/24` is the street? Type the three numbers with dots.
= 192.168.1
! /24 means the first 24 bits, and these are the first three numbers.
? A laptop has `192.168.1.11/24`. It sends something to `192.168.1.50`. Where does it go?
+ Directly to the device
- To the default gateway
! The first three numbers are the same: the same street.
? A laptop has `192.168.1.11/24`. It sends something to `192.168.7.50`. Where does it go first?
- Directly to the device
+ To the default gateway
! 192.168.1 and 192.168.7 are different streets.
? What is the default gateway?
- The largest device in the network
+ The router that takes messages for other networks
- The program that gives out addresses
! It is the door to all other streets.
```

```next
You can say why a device has two addresses, and how it decides between "directly" and "to the router".
But be honest: when did you last type 203.0.113.10 into a browser? You type names. And there is another riddle: ten programs run on your phone. How does an answer find the right one?
/networking/00-4-how-a-message-travels/ | The journey of one message
```
