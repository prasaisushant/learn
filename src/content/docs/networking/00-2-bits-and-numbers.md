---
title: Everything is a number
description: Bits, bytes, kilobytes and megabits, explained slowly with switches and small examples. No mathematics beyond plus and times.
sidebar:
  label: "2. Everything is a number"
  order: 0.2
---

*Reading time: about 15 minutes. You need: plus, times, and a bit of patience.*

A cable is a stupid thing. It cannot carry a letter, a colour or a song. It can only do this: **electricity on, electricity off**. And yet your whole life runs through it.

So here is the puzzle of this page: how do you write the word "cake" with nothing but on and off?

```guess
? With one lamp, you can send two messages: on = "yes", off = "no". How many different messages can you send with **three** lamps?
- 3
- 6
+ 8
! Each lamp doubles the number. One lamp: 2. Two lamps: 4. Three lamps: 8. Try it on paper: off off off, off off on, off on off, and so on.
```

That is the whole trick. **Each new lamp doubles the number of messages.** With eight lamps, there are already 256. That is enough for every letter, large and small, every digit, and many signs.

## A bit

One lamp is a **bit**. It is either on or off. Because it is quicker to write, we use **1** for on and **0** for off.

```boxes
title Eight lamps in a row. A computer sees the letter C like this
row
seg 0 | off | gray
seg 1 | on | orange
seg 0 | off | gray
seg 0 | off | gray
seg 0 | off | gray
seg 0 | off | gray
seg 1 | on | orange
seg 1 | on | orange
```

A bit is the smallest thing that exists in a computer. There is no half bit.

## A byte

Eight bits together are a **byte**. Why eight? Somebody chose it long ago, because it is a practical size: one byte is enough for one letter.

So the word `cake` has 4 letters, needs 4 bytes, and these are 4 × 8 = 32 bits:

```boxes
title The word "cake" on its way through the cable
row
seg c | 01100011 | blue
seg a | 01100001 | green
seg k | 01101011 | orange
seg e | 01100101 | purple
```

How does the computer know that `01100011` is a "c"? There is a list that everybody in the world agreed on. Position 97 is `a`, position 98 is `b`, position 99 is `c`. The computer sends the **number** 99, and the other side looks into the same list.

And here is the big idea of this page:

> **For a computer, everything is a number.** A letter is a number in a list. A colour is three numbers: how much red, green and blue. A photo is a long row of colours. A song is a long row of numbers that say where the loudspeaker should be.

So a network has only one job: **carry numbers from one place to another.**

## From switches to numbers

You will meet numbers like 192 and 255 on every page of these notes. Where do they come from? From eight switches. Each switch is worth a number, and each one is worth **double** the one to its right:

```boxes
title The eight places of a byte and what each one is worth
row
seg 128 | | purple
seg 64 | | purple
seg 32 | | blue
seg 16 | | blue
seg 8 | | green
seg 4 | | green
seg 2 | | orange
seg 1 | | orange
```

To read a byte, **add up the switches that are on**. That is all.

An example: the switches for 4 and 1 are on, and all others are off. 4 + 1 = **5**. We write it `00000101`.

Now you. Press the switches:

```try
binary
```

Do four or five tasks. Take your time. **A little trick:** always start on the left. Ask: "Does this number fit?" If it does, press it and subtract. If it does not, go one to the right.

Let us do 192 together:

1. Does 128 fit into 192? Yes. Switch on. 192 − 128 = 64 are left.
2. Does 64 fit into 64? Yes. Switch on. 0 is left.
3. Nothing is left, so all others stay off.

The result is `11000000`. This is **192**, the number that you will see most often in the addresses of small networks.

```guess
? All eight switches are on: 128 + 64 + 32 + 16 + 8 + 4 + 2 + 1. Which number is it?
- 256
+ 255
- 1000
! 255 is the largest number in one byte. Together with 0, these are 256 different values. So when you see "255" in a network, you know: all eight switches are on.
```

This is why no part of an address on the internet is larger than 255. It is not a rule that somebody liked. **There are simply no more switches.**

## Large amounts: kilo, mega, giga

One letter is one byte. A photo has millions of bytes. So we use short words for large amounts, as with metres and kilometres:

| Word | Short | How many bytes | For example |
| --- | --- | --- | --- |
| byte | B | 1 | One letter |
| kilobyte | kB | 1 000 | A short message, half a page of text |
| megabyte | MB | 1 000 000 | One minute of music |
| gigabyte | GB | 1 000 000 000 | About one hour of a film |
| terabyte | TB | 1 000 000 000 000 | A whole hard disk full of films |

Each word is a thousand times the one before it.

## The trap: bits and bytes

Now something that confuses nearly everybody, and after this paragraph, not you.

- The size of a **file** is given in **bytes**. Short: a large **B**.
- The speed of a **line** is given in **bits** per second. Short: a small **b**, or the word "bit".

One byte has eight bits. So the two numbers differ by eight:

```bars
title The same line of 100 Mbit/s, once in bits and once in bytes
In megabits per second | 100 | 100 Mbit/s | blue
In megabytes per second | 12.5 | 12.5 MB/s | orange
```

```story
Mira bought a line with 100 megabits. Her laptop shows 12 megabytes per second.
"They cheat me!" she says. "I pay for 100 and get only 12!"
You smile and take a napkin: 12 × 8 = 96. She gets nearly everything that she pays for. The laptop counts in bytes, and the bill counts in bits.
```

Play with it. How long does a file of 5000 MB need on your line at home?

```try
download
```

Did you see the two steps? First **times 8**, to make bits from bytes. Then **divided by the speed**.

## Two words that you will see: binary and hexadecimal

You do not have to calculate with them now. You only have to recognise them.

**Binary** is writing numbers with 0 and 1, as you just did.

**Hexadecimal** (short: "hex") is a shorter way to write the same bits. It has 16 digits instead of 10. After 9 come the letters a to f:

```boxes
title The 16 digits of hexadecimal, and their values
row Digit
seg 0 | 0
seg … | 
seg 9 | 9
seg a | 10 | green
seg b | 11 | green
seg c | 12 | green
seg d | 13 | green
seg e | 14 | green
seg f | 15 | green
```

Two hex digits are always one byte. `ff` is 255, all eight switches on. You will meet hex in the next page, in numbers such as `52:54:00:12:34:56`. If you see letters from a to f between numbers, think: "Ah, hex. Just a short way to write bits."

## Check yourself

```quiz
? How many bits are in one byte?
= 8
! Eight switches make one byte.
? Only the switches for 8 and 2 are on. Which number is it?
= 10
! 8 + 2 = 10. In binary: 00001010.
? What is the largest number in one byte?
= 255
! All eight switches on: 128 + 64 + 32 + 16 + 8 + 4 + 2 + 1.
? A line has 80 Mbit/s. How many megabytes per second are that at best? Type only the number.
= 10
! 80 ÷ 8 = 10.
? Which digits does hexadecimal have after the 9?
- 10, 11, 12
+ a to f
- g to z
! a is 10 and f is 15.
```

```next
You can read a byte, and you know why a "100 megabit" line shows "12 megabytes".
Now you can write any message as numbers. But ten devices hang on the same switch. How does the message know which of them it is for? You will find two answers, and the strange thing is that a computer needs both.
/networking/00-3-addresses/ | Two addresses for one device
```
