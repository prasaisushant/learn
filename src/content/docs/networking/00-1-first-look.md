---
title: What happens when you tap?
description: A first look at networks for people who know nothing about them. What a network is, which boxes you have at home, and what each one is good for.
sidebar:
  label: "1. What happens when you tap?"
  order: 0.1
---

*Reading time: about 12 minutes. You need no knowledge at all. There is nothing to install.*

You tap on a video. Less than a second later, it plays. In that second, your tap ran out of your home, perhaps through a cable on the floor of the sea, woke up a computer in another country, and came back with a moving picture.

Nobody finds this strange any more. But **how** does it work? How did your tap find that one computer among billions? And how did the video find its way back to **your** phone, and not to the phone of your neighbour?

These notes answer that. One small step after the other.

```guess
? You watch a video from another country at home. How does it cross the ocean?
- Through satellites in space
+ Through cables on the floor of the sea
- Through large radio towers at the coast
! Almost all data between the continents runs through glass fibres on the sea floor. Each cable is about as thick as a garden hose. Satellites carry only a small part.
```

## Meet Mira and the Blue Cup

```story
Your friend Mira opens a small café. It is called the Blue Cup.
She calls you: "The espresso machine works, the cake is ready. But the card reader says *no connection*, and the guests ask for Wi-Fi. You know about computers. Can you help?"
You do not know much yet. That is fine. You will learn it together with her café, and the café will grow: a second floor, more branches, a web shop, a server room, the cloud.
```

Every page of these notes solves one problem for the Blue Cup. When you reach the end, you will be the person who can run the network of a whole company.

## What is a network?

Take two computers and connect them, so that one can send something to the other. **That is a network.** There is no more to it.

```scene
title The smallest network in the world: two computers and one cable
a laptop 15,0 "Mira's laptop"
b printer 85,0 "Printer"
a -- b "cable"
a>b "Please print the menu"
```

Mira's laptop sends the menu. The printer receives it and prints. Two devices, one connection, one message.

Everything that comes later is only an answer to the question: "And what if there are **more** of them?" More devices, more distance, more people who should not read the message.

## Three things that every network needs

Think of two people who talk. They need three things. A network needs exactly the same three.

```cards
cable | A way | People: the air that carries the voice. Network: a cable, a glass fibre or radio waves.
house | An address | People: a name, so that you know who is meant. Network: a number for each device.
book | A common language | People: English or Nepali. Network: fixed rules, called **protocols**.
```

If one of the three is missing, nothing works:

- No **way**: the cable is pulled out.
- No **address**: the message does not know where to go.
- No **common language**: the message arrives, and the other side does not understand it.

Remember these three. When something is broken later, you will look for it in exactly this order.

## Cable or no cable?

The message needs a way. There are three kinds.

```cards
cable | Copper cable | Electricity in a wire. This is the normal network cable with the small plastic plug.
fibre | Glass fibre | Light in a glass thread. Very fast and very far. It connects cities and continents.
ap | Radio | Waves in the air. This is **Wi-Fi**, and also the mobile network of your phone.
```

**Wi-Fi is not the internet.** Many people use the two words for the same thing. But Wi-Fi is only the last few metres: a cable that you cannot see. If the Wi-Fi symbol is on your phone and no page opens, then the invisible cable is fine, and the problem is somewhere behind it.

```guess
? Your phone shows full Wi-Fi bars, but no website opens. What do the bars tell you?
- The internet connection is good
+ Only that the radio between the phone and the box in your home is good
- That the website is broken
! The bars show how well the phone hears the box in your home. They know nothing of the world behind the box. This one fact solves a surprising number of "internet problems".
```

## The box at home

Somewhere in your home is a small box with lights. You got it from the company that sells you the internet connection. Everybody calls it "the router" or "the Wi-Fi". In fact, **several devices** hide in this one box:

```scene
title What hides in the one box at home
phone phone 0,0 "Phone"
lap laptop 0,1.1 "Laptop"
ap ap 33,0 "Access point"
sw switch 33,1.1 "Switch"
r router 66,0.55 "Router"
net internet 100,0.55 "Internet"
group "The box in your home" ap,sw,r
phone .. ap
lap -- sw
ap -- r
sw -- r
r -- net
```

Let us look at them one by one.

**The switch** connects devices in the same place **with cables**. It is like a multiple socket, but for data: several devices plug in, and they can all talk to each other.

**The access point** does the same **by radio**. It speaks Wi-Fi with your phone.

**The router** connects your home **with the world outside**. If a message is for another device in your home, the router is not needed. If it is for somewhere else, it must go through the router. It is the door of your home.

```boxes
title The one sentence to remember from this page
row
seg A **switch** connects devices in one place | inside | green | 1
seg A **router** connects one place with other places | outside | orange | 1
```

In the Blue Cup, one box can do all of this, too. In a large company, these are separate devices, because hundreds of people use them at once. The ideas stay the same.

## Follow the menu

Now you know enough to follow a real message. Press **Next step**, and watch.

```scene
title Mira prints the menu. Does this message need the internet?
lap laptop 0,0.5 "Mira's laptop"
sw switch 40,0.5 "Switch"
pr printer 40,1.6 "Printer"
r router 72,0.5 "Router"
net internet 100,0.5 "Internet"
lap -- sw
sw -- pr
sw -- r
r -- net
step Mira presses "Print". The laptop sends the menu into its cable. | lap>sw "menu" | hi lap
step The switch looks at the address on the message. It knows: the printer is on this socket. | | hi sw
step So it sends the menu only there. The router and the internet hear nothing of it. | sw>pr "menu" green | hi pr
step Now Mira opens a website. This message is for somebody far away. So the switch hands it to the router. | lap>sw>r "website, please" orange | hi r
step The router is the door. It sends the message out into the world, and later it brings the answer in. | r>net "website, please" orange | hi net
```

Did you notice? Printing works **even when the internet is down**. The menu never leaves the café. So if a colleague says "The internet is down, I cannot print", you already know that these are two different problems.

## What is the internet, then?

Your home is one network. Your neighbour has one. The school has one, the bank has one, and the company with the videos has a very large one.

**The internet is all these networks, connected with each other.** The word says it: *inter* means "between". It is the net **between** the nets.

```scene
title Many small networks, connected by routers: that is the internet
h house 8,0 "Your home"
c cafe 8,1.2 "Blue Cup"
r1 router 36,0.6 "Router"
r2 router 64,0.6 "Router"
s office 92,0 "School"
v server 92,1.2 "Videos"
h -- r1
c -- r1
r1 -- r2
r2 -- s
r2 -- v
```

There is no machine called "the internet", and no boss who owns it. It is like the road system of the world. Your street is a road, and it is connected to a larger one, and that one to a motorway. There is no "main road of the world". They are all just connected.

```fact
Nobody can switch the internet off.
There is no main switch, because there is no centre. It was planned like this: if one road is closed, the messages take another one.
```

## Your first small task

Do this now. It takes two minutes, and it makes everything that follows much easier.

1. Find the box in your home. Look at the back. Count the sockets that look the same (usually four, often yellow). **That is the switch.**
2. Look for one socket that is alone or has another colour, often with the letters **WAN**, **Internet** or **DSL**. **That is the way out, on the router side.**
3. Look for antennas, or a light with the Wi-Fi symbol. **That is the access point.** (Many boxes hide the antennas inside.)
4. Take a piece of paper. Draw the box in the middle, and around it every device that uses it: phones, laptops, the TV, the printer.

You have just drawn your first **network diagram**. People with many years of experience do the same at the beginning of every job.

## Check yourself

```quiz
? What is a network?
- Always the internet
+ Two or more devices that can send something to each other
- A box with antennas
! Two devices and one connection are already enough.
? Which part connects devices in the same place with cables?
- Router
+ Switch
- Access point
! The access point does the same by radio. The router connects different places.
? Mira's internet connection is down. Can her laptop still print on the printer in the café?
+ Yes, the message stays inside the café
- No, every message goes through the internet
! Laptop and printer are in the same network. The router is not needed.
? What is Wi-Fi?
- Another word for the internet
+ A radio connection for the last few metres
- The name of the box
! Wi-Fi replaces the cable between your device and the box.
```

```next
You can explain what a network is, and what the switch, the access point and the router in a home box do.
The switch "looked at the address on the message". But a cable carries only electricity: on or off. How can on and off become an address, a letter, or a photo of your cat?
/networking/00-2-bits-and-numbers/ | Everything is a number
```
