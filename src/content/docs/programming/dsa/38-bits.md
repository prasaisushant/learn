---
title: Bits
description: Numbers as rows of switches. XOR that cancels out, masks, sets in one number, and the tricks behind rights, flags and network masks.
sidebar:
  label: Bits
  order: 38
---

*Tested with Python 3.14.6. Time: about 120 minutes with the lab.*

```story
Click: the light is on. Click: it is off.
"Pressed twice is the same as not pressed," says Lena. "So if I let each number press its own switches, the pairs cancel out by themselves."
She goes through the list once. One single variable. At the end, a 4 stands there: the only number without a partner.
Mira looks at the light switch as if she had never seen it before.
```

```guess
? What is `5 ^ 3` in Python?
- 125
- 8
+ 6
! `^` is not "to the power of" (that is `**`). It is XOR: it compares bit by bit, and gives 1 where the two are different. 101 and 011 become 110, and that is 6.
```

## The basics first

### Switches with values

A computer stores a number as a row of switches. Each switch is worth twice as much as its right neighbour: 1, 2, 4, 8, 16, ... The number is the sum of all that are on:

| Switch worth | 16 | 8 | 4 | 2 | 1 | Number |
| --- | --- | --- | --- | --- | --- | --- |
| 13 | 0 | 1 | 1 | 0 | 1 | 8 + 4 + 1 |
| 21 | 1 | 0 | 1 | 0 | 1 | 16 + 4 + 1 |

One switch is a **bit**. They are numbered from the right, and beginning with 0: bit 0 is worth 1, bit 3 is worth 8 (2³).

```python
print(bin(13), format(13, "08b"), int("1101", 2))
print(1 << 3, 13 >> 1, 13 << 1)
```

```text
0b1101 00001101 13
8 6 26
```

- `bin(13)` shows the bits, with `0b` in front. `format(13, "08b")` fills up to 8 places with zeros. `int("1101", 2)` reads them.
- `1 << 3` pushes the 1 three places to the left: 8. So `1 << k` is the number in which **only bit k** is on.
- `13 >> 1` pushes everything one place to the right, and the last bit falls out: half, rounded down. `<< 1` doubles.

### Four operations

They work on each bit position on its own:

| | Name | The result is 1 if ... | `12` (1100) and `10` (1010) |
| --- | --- | --- | --- |
| `a & b` | AND | **both** are 1 | 1000 = 8 |
| `a \| b` | OR | **at least one** is 1 | 1110 = 14 |
| `a ^ b` | XOR | they are **different** | 0110 = 6 |
| `~a` | NOT | it was 0 | see below |

### Four things to do with one bit

A set of switches, and `k` is the number of the switch:

| Goal | Code |
| --- | --- |
| Is bit k on? | `x >> k & 1` |
| Switch it on | `x \| (1 << k)` |
| Switch it off | `x & ~(1 << k)` |
| Press it (turn it round) | `x ^ (1 << k)` |

### The number without a partner

> Each number occurs twice, only one occurs once. Find it, with O(1) memory. (On LeetCode: 136, Single Number. Easy.)

XOR has three properties: `x ^ x = 0`, `x ^ 0 = x`, and the order does not matter. So in a long chain, all pairs disappear:

```algo
title 4, 1, 2, 1, 2
grid 0 0 0
cols 4 2 1
names x
step All switches are off. | mark blue 0:0-0:2
step The 4 presses the switch "4". | set 0:0=1 | mark orange 0:0
step The 1 presses "1". | set 0:2=1 | mark orange 0:2
step The 2 presses "2". | set 0:1=1 | mark orange 0:1
step The second 1 presses "1" again: off. | set 0:2=0 | mark orange 0:2
step The second 2 presses "2" again: off. The 4 is left. | set 0:1=0 | mark orange 0:1; green 0:0 | note 4
```

```python title="lonely_number.py"
def lonely_number(nums):
    x = 0
    for number in nums:
        x ^= number
    return x

print(lonely_number([4, 1, 2, 1, 2]))
```

```text
4
```

Also for: "which number from 0 to n is missing?" (268). Take XOR over all numbers **and** all places: everything has a partner, only the missing one does not.

:::tip[First visit?]
Learn to read the table of the four operations, the four things with one bit, and this XOR trick. This is enough for most tasks. The largest XOR is a nice, hard extra.
:::

## Why this matters

You already know bits from three places:

- **Rights in Linux:** `chmod 754` is `111 101 100`: rwx r-x r--. The kernel checks "may the group read?" with one `&`.
- **Networks:** `192.168.7.42/24`. The network is `address & mask`. A router does this for each packet.
- **Flags:** `open(path, O_WRONLY | O_CREAT | O_APPEND)` packs three settings into one number.

And in interviews, bit tasks are popular because they are short. Whoever knows XOR and `x & (x - 1)`, has already solved most of them.

## Objectives

After this page you can:

- read and write numbers in binary form
- test, set, delete and turn single bits
- use XOR to cancel out pairs
- count bits, and explain `x & (x - 1)`
- use a number as a small set
- avoid Python's traps with negative numbers and precedence

## Prerequisites

- [Big O](/programming/dsa/02-big-o/)
- [Tries](/programming/dsa/25-tries/), for the worked example

## Mental model

```mermaid
flowchart TB
  A["number"] --> B["row of switches"]
  B --> C["small set: which things are in it?"]
  B --> D["XOR: pairs cancel out"]
  B --> E["mask: look only at some of them"]
```

A light panel in a hall. `|` is a hand that only switches on. `&` with a mask is a cover with holes: only what is under the holes can still be seen. `^` is a hand that presses.

**How you recognise it:** "each twice, except one", "without extra memory", "without + and -", powers of two, n ≤ 20 with "which ones are used", rights and options.

## In depth

### `x & (x - 1)`: the last one goes out

What happens if you subtract 1? The last 1 becomes 0, and all zeros behind it become 1. `12 = 1100`, `11 = 1011`. With `&`, this part disappears: `1000`. So: **`x & (x - 1)` switches off the lowest bit that is on.**

- **Power of two?** Exactly one bit is on: `x > 0 and x & (x - 1) == 0` (231).
- **How many are on?** Repeat until 0 is left. The number of rounds is the number of ones (191).

And its counterpart: **`x & -x`** leaves **only** the lowest bit that is on: `12 & -12 = 4`. You need this for the Fenwick tree (lesson 41). For this, you must know how a **negative number** looks: `-x` is `~x + 1`. Turn all bits round, then add 1:

```algo
title Why 12 and -12 share only one bit
grid 0 1 1 0 0 / _ _ _ _ _ / _ _ _ _ _ / _ _ _ _ _
cols 16 8 4 2 1
names 12 ~12 -12 12&-12
step 12 in five bits. | mark blue 0:1,0:2
step Turn all bits round. The two zeros at the end become ones. | set 1:0=1 1:1=0 1:2=0 1:3=1 1:4=1 | mark orange 1:0,1:3,1:4
step Add 1. The ones at the end fall over like dominoes, until the first 0 becomes a 1. | set 2:0=1 2:1=0 2:2=1 2:3=0 2:4=0 | mark green 2:2; gray 2:3,2:4
step Compare. Left of this place, everything is turned round. To its right, there are only zeros. So only this one bit is on in both. | set 3:0=0 3:1=0 3:2=1 3:3=0 3:4=0 | mark green 0:2,2:2,3:2 | note 4
```

(In front of the 1 on the left, a negative number has more and more ones. In Python there is no end to them. In other languages, they go up to bit 31 or 63.)

> For each number from 0 to n: how many ones? (On LeetCode: 338, Counting Bits. Easy.)

With DP: `x & (x - 1)` is smaller, already calculated, and has exactly one less:

```python title="count_bits.py"
def count_bits(n):
    ones = [0] * (n + 1)
    for x in range(1, n + 1):
        ones[x] = ones[x & (x - 1)] + 1
    return ones

print(count_bits(8))
```

```text
[0, 1, 1, 2, 1, 2, 2, 3, 1]
```

In normal code, simply write `x.bit_count()`.

> All numbers from `low` to `high`, joined with `&`. What is left? (On LeetCode: 201, Bitwise AND of Numbers Range. Medium.)

Walking through them can take two billion steps. But a bit only stays if it is on in **all** of them. Look at 26 to 30: `11010`, `11011`, `11100`, `11101`, `11110`. At the first place where low and high differ, the numbers in between jump from `0111..` to `1000..`. So this bit and everything to its right is 0 at least once. Only the **common beginning** stays, here `11000`.

How do we get there? By switching off the last 1 of `high`, as long as `high` is still larger than `low`:

```text
low  = 11010
high = 11110    larger than low, so the last 1 goes out
high = 11100    still larger, once more
high = 11000    not larger than low any more: finished
```

Why may this 1 go? As long as `high > low`, the number `high - 1` is in the range as well, and it has a 0 at exactly this place. So the bit cannot survive. And why may we stop? Then `high` is the common beginning followed by zeros, and `low` has the same beginning.

```python title="common_beginning.py"
def common_beginning(low, high):
    while high > low:
        high &= high - 1            # the last 1 goes out
    return high

print(common_beginning(26, 30), common_beginning(5, 7), common_beginning(1, 2_147_483_647))
```

```text
24 4 0
```

(And `(low ^ high).bit_length()` tells how many places at the end differ.)

### Two without a partner

> Now **two** numbers occur only once. (On LeetCode: 260, Single Number III. Medium.)

XOR over everything gives `a ^ b`. This is not the answer yet. But every 1 in it says: here, a and b are **different**. Take any such bit, for example the lowest one. It divides **all** numbers into two groups: a is in one, b in the other. The pairs are always together in the same group. So in each group, there is one lonely number:

```python title="two_lonely.py"
def two_lonely(nums):
    both = 0
    for x in nums:
        both ^= x
    bit = both & -both              # one place at which the two differ
    a = 0
    for x in nums:
        if x & bit:
            a ^= x
    return [a, a ^ both]

print(sorted(two_lonely([1, 2, 1, 3, 2, 5])))
```

```text
[3, 5]
```

`a ^ both` is `a ^ a ^ b`, so b.

### Bits from right to left

> Return the number whose 32 bits stand in the opposite order. (On LeetCode: 190, Reverse Bits. Easy.)

Take the last bit away 32 times, and push it into the result from the right:

```python title="turn_bits.py"
def turn_bits(n):
    result = 0
    for _ in range(32):
        result = (result << 1) | (n & 1)          # make room, then put in the last bit of n
        n >>= 1
    return result

print(turn_bits(1) == 2 ** 31, turn_bits(43261596))
```

```text
True 964176192
```

### A number as a set

If there are only a few things (up to about 60), a set of them fits into one number:

| Set | Number |
| --- | --- |
| Empty | `0` |
| All n things | `(1 << n) - 1` |
| Add k | `s \| 1 << k` |
| k in it? | `s >> k & 1` |
| Both sets | `a \| b` |
| Common ones | `a & b` |
| In a, but not in b | `a & ~b` |
| How many | `s.bit_count()` |

All selections of n things: count from 0 to 2ⁿ - 1. Each number is one selection:

```python
names = ["milk", "sugar", "cinnamon"]
for s in range(1 << len(names)):
    print(format(s, "03b"), [name for k, name in enumerate(names) if s >> k & 1])
```

```text
000 []
001 ['milk']
010 ['sugar']
011 ['milk', 'sugar']
100 ['cinnamon']
101 ['milk', 'cinnamon']
110 ['sugar', 'cinnamon']
111 ['milk', 'sugar', 'cinnamon']
```

This replaces the recursion from lesson 32, if you only need the simple case.

**All parts of a set** are needed when a set is to be divided (lesson 37b). The next smaller part of s is `(part - 1) & s`:

```python
s = 0b1011
part = s
while part:
    print(format(part, "04b"), end=" ")
    part = (part - 1) & s
```

```text
1011 1010 1001 1000 0011 0010 0001
```

Subtracting 1 turns the lowest 1 off and all places below it on. `& s` throws out what does not belong to s. Doing this for **all** sets of n things costs 3ⁿ steps in total, because each thing is either not in s, or in s only, or also in the part.

(With such parts, one can even count for **all** numbers of a list at once who has no common 1 with whom: [How many have no common 1?](#how-many-have-no-common-1))

### All sums at once

> Which sums can be made from the numbers 2, 3 and 7, each used at most once?

In [lesson 36](/programming/dsa/36-knapsack/), this is a table of True and False. Such a table fits into **one large number**: bit s is on if the sum s is possible. And "add 3 to every sum" is then a single operation: move all bits by 3 places, `<< 3`.

```algo
title bits |= bits << x
grid 1 0 0 0 0 0 0 0 0 0 0 0 0
cols 0 1 2 3 4 5 6 7 8 9 10 11 12
names bits
step At the beginning, only the sum 0 is possible. | mark green 0:0
step x = 2: the same bits, moved by 2. Together with the old ones. | set 0:2=1 | mark blue 0:0; green 0:2
step x = 3: 0 and 2 become 3 and 5. | set 0:3=1 0:5=1 | mark blue 0:0,0:2; green 0:3,0:5
step x = 7: 0, 2, 3, 5 become 7, 9, 10, 12. | set 0:7=1 0:9=1 0:10=1 0:12=1 | mark blue 0:0,0:2,0:3,0:5; green 0:7,0:9,0:10,0:12
```

```python title="all_sums.py"
def all_sums(nums):
    bits = 1                                   # only the sum 0
    for x in nums:
        bits |= bits << x
    return [s for s in range(bits.bit_length()) if bits >> s & 1]

print(all_sums([2, 3, 7]))
```

```text
[0, 2, 3, 5, 7, 9, 10, 12]
```

Each x counts at most once, because the whole right side is calculated with the **old** bits. Python stores 30 bits of a large number in each of its pieces, so one step of the processor handles 30 sums. This is one of the best tricks for "equal halves" (416) in Python: the test is `bits >> half & 1`.

### Adding without a plus sign

> Add two numbers without `+` and `-`. (On LeetCode: 371, Sum of Two Integers. Medium.)

Think of adding on paper. In each column you write down one digit, and sometimes carry a one to the next column. With bits, both parts are operations that you know:

- **Without the carry:** 0 + 1 = 1, 1 + 0 = 1, 0 + 0 = 0, and 1 + 1 = 0 (carry one). That is exactly `a ^ b`.
- **The carry:** it arises where **both** are 1, and belongs one column further to the left: `(a & b) << 1`.

Then the carry still has to be added. That is the same problem again, so repeat it until there is no carry left:

```algo
title 5 + 3
grid 0 1 0 1 / 0 0 1 1
cols 8 4 2 1
names a b
step 5 and 3. In the last column, both are 1. | mark orange 0:3,1:3
step a ^ b = 0110 is the sum without the carry. (a & b) << 1 = 0010 is the carry. | set 0:2=1 0:3=0 1:2=1 1:3=0 | mark blue 0:0-0:3; orange 1:2 | row sum: 6 | row carry: 2
step Again: 0110 ^ 0010 = 0100. Both have a 1 in column 2, so the carry goes to column 4. | set 0:2=0 1:2=0 1:1=1 | mark blue 0:0-0:3; orange 1:1 | row sum: 4 | row carry: 4
step Again: 0100 ^ 0100 = 0000, and the carry goes to column 8. | set 0:1=0 1:1=0 1:0=1 | mark blue 0:0-0:3; orange 1:0 | row sum: 0 | row carry: 8
step Again: 0000 ^ 1000 = 1000. No carry is left. | set 0:0=1 1:0=0 | mark green 0:0-0:3 | row sum: 8 | row carry: 0 | note 5 + 3 = 8
```

```python title="add_bits.py"
def add_bits(a, b):
    mask = 0xFFFFFFFF                       # 32 ones
    while b & mask:                         # as long as there is a carry within 32 bits
        a, b = a ^ b, (a & b) << 1
    a &= mask
    return a if a < 2 ** 31 else ~(a ^ mask)    # the topmost of the 32 bits is on: negative

print(add_bits(5, 3), add_bits(-5, 3), add_bits(-1, 1))
```

```text
8 -2 0
```

The mask is only needed for negative numbers. In languages with 32 bits, the carry falls out at the left end at some point. In Python, numbers have no left end, so it would move on for ever. The last line turns the 32 bits back into a number with a sign: whatever has the topmost bit set is negative. `a ^ mask` turns the 32 bits round, and `~` turns all of them round again, also the endlessly many zeros in front, which become ones. The result is a - 2³², without writing a minus. A processor adds in the same way, only that its circuits pass on the carry in one go.

### Python's peculiarities

```python
print(~5, -13 >> 1, 5 & 3 == 1, (5 & 3) == 1)
print(-1 & 0xFFFFFFFF, (200 + 100) & 0xFF)
```

```text
-6 -7 True True
4294967295 44
```

- **`~x` is `-x - 1`.** Python's numbers have no fixed length, so there are infinitely many ones on the left of a negative number.
- **`&` binds more weakly than `==`** in C, Java and JavaScript, and that is a famous trap. In Python, `5 & 3 == 1` means `(5 & 3) == 1`, since comparisons come last. Put brackets anyway, for the reader.
- **What comes first?** `+` and `-`, then `<<` and `>>`, then `&`, then `^`, then `|`, then comparisons such as `==`, then `not`, `and`, `or`. So `x >> k & 1` means `(x >> k) & 1`, and `1 << k - 1` means `1 << (k - 1)`. If you have to think about it, put brackets.
- **32 bits:** languages such as C, Java and Go have fixed lengths, and numbers "overflow". In Python, you cut off with a mask: `& 0xFFFFFFFF` keeps the lowest 32 bits.

## Worked example

**Problem: The largest XOR.** Find two numbers in the list whose `a ^ b` is as large as possible. `[3, 10, 5, 25, 2, 8]`: 5 ^ 25 = 28. (On LeetCode: 421, Maximum XOR of Two Numbers in an Array. Medium.)

1. **Simple:** all pairs, O(n²). With 20,000 numbers, 200 million: too slow.
2. **What makes a XOR large?** A 1 as far left as possible. One high bit is worth more than all lower ones together (8 > 4 + 2 + 1). So decide from left to right: greedy, and it is provably right.
3. **For one number x:** at each bit, I want a partner with the **opposite** bit. Does one exist whose beginning also fits my earlier decisions?
4. **"Beginning"** is the keyword: a trie (lesson 25), with only two branches, 0 and 1.
5. **Even simpler:** for each length of the beginning, a set. Ask: "Can the answer have a 1 at this place?" If p is a beginning and `p ^ wish` is also one, yes. (From `p ^ q = wish` follows `q = p ^ wish`. The trick from lesson 6: calculate the partner, and look for it.)

`x >> k` cuts off the last k bits. What is left is the **beginning** of the number. `best` is also only the beginning of the answer, just as long as the beginnings in the set:

```algo
title 5 = 00101 and 25 = 11001, bit by bit from the left
grid 0 0 1 0 1 / 1 1 0 0 1 / _ _ _ _ _
names 5 25 best
step Beginnings of length 1: 0 and 1. Wish: 1. Is there a pair with 0 ^ 1 = 1? Yes. | set 2:0=1 | mark blue 0:0,1:0; green 2:0
step Length 2: 00 and 11. Wish: 11. 00 ^ 11 = 11. Yes. | set 2:1=1 | mark blue 0:0-0:1,1:0-1:1; green 2:0-2:1
step Length 3: 001 and 110. Wish: 111. Yes. | set 2:2=1 | mark blue 0:0-0:2,1:0-1:2; green 2:0-2:2
step Length 4: 0010 and 1100. Wish: 1111. The partner of 0010 would be 1101. It is not there. So this bit is 0. | set 2:3=0 | mark blue 0:0-0:3,1:0-1:3; red 2:3
step Length 5: the wish 11101 does not come true either. | set 2:4=0 | mark blue 0:0-0:4,1:0-1:4; red 2:4 | note 11100 = 28
```

```python title="largest_xor.py"
def largest_xor(nums):
    best = 0
    for k in range(30, -1, -1):
        beginnings = {x >> k for x in nums}
        wish = (best << 1) | 1                     # the next bit should be 1
        if any(p ^ wish in beginnings for p in beginnings):
            best = wish
        else:
            best = best << 1
    return best

print(largest_xor([3, 10, 5, 25, 2, 8]))
```

```text
28
```

6. **Cost:** 31 rounds with n steps each: O(n). `^` binds more tightly than `in`, so `p ^ wish in beginnings` means `(p ^ wish) in beginnings`.

## For the second visit

### The largest XOR of any selection

> You may choose as many numbers of the list as you like. What is the largest XOR of all chosen ones? `[9, 5, 12, 3]` gives 15.

With 40 numbers, there are a thousand billion selections. But many of them are superfluous: 9 ^ 5 = 12, so the 12 brings nothing new. Whatever you can build with it, you can also build with 9 and 5.

So keep only a small **toolbox**, with at most one number for each **highest bit**. A new number x wants to come in:

- Is there already a tool with the same highest bit? Then `x ^= tool`. The highest bit disappears, x becomes smaller. Ask again.
- Is there none? Put x in.
- Has x become 0? Then it was made of the others. Throw it away.

```algo
title [9, 5, 12, 3]: one tool for each highest bit
grid _ _ _ _ / _ _ _ _ / _ _ _ _ / _ _ _ _
names bit_8 bit_4 bit_2 bit_1
step 9 = 1001: the box for bit 8 is empty. Put it in. | grid 1 0 0 1 / _ _ _ _ / _ _ _ _ / _ _ _ _ | mark green 0:0-0:3
step 5 = 0101: the box for bit 4 is empty. | grid 1 0 0 1 / 0 1 0 1 / _ _ _ _ / _ _ _ _ | mark green 1:0-1:3
step 12 = 1100: bit 8 is taken. 1100 ^ 1001 = 0101. Now bit 4: 0101 ^ 0101 = 0. Nothing new. | mark red 0:0-0:3,1:0-1:3
step 3 = 0011: the box for bit 2 is empty. | grid 1 0 0 1 / 0 1 0 1 / 0 0 1 1 / _ _ _ _ | mark green 2:0-2:3
step The largest: from the top down, take a tool if it makes the number larger. 1001, then 1100, then 1111. | mark orange 0:0-0:3,1:0-1:3,2:0-2:3 | note 15
```

```python title="xor_tools.py"
def xor_tools(nums):
    tools = {}                                  # highest bit -> number
    for x in nums:
        while x:
            top = x.bit_length()
            if top not in tools:
                tools[top] = x
                break
            x ^= tools[top]
    return tools

def largest_selection_xor(nums):
    tools, best = xor_tools(nums), 0
    for top in sorted(tools, reverse=True):
        best = max(best, best ^ tools[top])
    return best

def selections_with_xor(nums, goal):
    """How many selections of the list have exactly the XOR goal?"""
    tools = xor_tools(nums)
    while goal and goal.bit_length() in tools:
        goal ^= tools[goal.bit_length()]
    return 0 if goal else 2 ** (len(nums) - len(tools))

print(largest_selection_xor([9, 5, 12, 3]), selections_with_xor([9, 5, 12, 3], 15), selections_with_xor([9, 5], 1))
```

```text
15 2 0
```

**Why is "take it if it becomes larger" right?** Only the tools from here on down can still change this bit, and only this one tool has it as its highest. A 1 here is worth more than everything below.

**Why 2^(n - r)?** With r tools, there are 2ʳ different results. Each of the n - r numbers that were thrown away can be chosen freely: the tools can always repair what it changes. So each result that is possible at all comes up equally often. For 15: 9, 5, 3 and 12, 3.

The cost is n · bits. **The signal:** "XOR" and "any selection", with far more than 40 numbers. (In mathematics, the toolbox is called an *XOR basis* or *linear basis*.)

### The game with several piles

> Several piles of coins. The two players take turns. Each takes as many coins as they like from **one** pile, at least one. Whoever takes the last coin wins. Who wins with 3, 4 and 5? (This is *Nim*.)

In [lesson 37](/programming/dsa/37-dp-advanced/#games), a table told whether a pile wins. With three piles of a million, no table is possible. But there is a wonderful rule: **XOR all piles. If the result is 0, whoever is next loses. Otherwise, they win.**

```algo
title 3, 4 and 5 coins in binary
grid 0 1 1 / 1 0 0 / 1 0 1 / 0 1 0
cols 4 2 1
names 3 4 5 xor
step The XOR is 010, so not 0. Whoever is next can win. | mark blue 3:0-3:2
step The highest 1 of the XOR stands under "2". Take a pile that has a 1 there: the 3. | mark orange 3:1,0:1
step 3 ^ 2 = 1. So take 2 coins, and 1 is left. | set 0:1=0 3:1=0 | mark green 0:0-0:2,3:0-3:2 | note 1, 4, 5: XOR 0
step Now the other one is next. Each move changes exactly one row, so at least one column, and the XOR is no longer 0. You make it 0 again. At the end, no coins are left for the other one. | mark green 3:0-3:2
```

```python title="nim_move.py"
def nim_move(piles):
    """A winning move as (pile, coins to take), or None if every move loses."""
    x = 0
    for pile in piles:
        x ^= pile
    for i, pile in enumerate(piles):
        if pile ^ x < pile:
            return i, pile - (pile ^ x)
    return None

print(nim_move([3, 4, 5]), nim_move([1, 4, 5]), nim_move([7, 7]))
```

```text
(0, 2) None None
```

With two equal piles, you can feel why: whatever the other one does to one pile, you do to the other one.

### A row in which only one bit changes

All numbers with n bits, ordered so that neighbours differ in exactly one bit: the **Gray code** (LeetCode 89). For 2 bits: 00, 01, 11, 10. In [lesson 4](/programming/dsa/04-recursion/), it is built with recursion. There is also a formula: place i holds `i ^ (i >> 1)`. Turning knobs use this code, so that a sensor that reads exactly between two positions is wrong by one step at most.

### How many have no common 1?

**A sum over all parts, for all sets.** (For the second visit.) "For each x from the list: how many **others** have no common 1 with it?" With 100,000 numbers below 2²⁰, all pairs are too many. Having no common 1 with x means: being a part of the places in which x has **zeros**. So calculate for each mask how many numbers are a part of it.

At the beginning, `parts[mask]` only counts the numbers that are exactly `mask`. Then allow **one bit after the other** to be missing. A mask with bit k on also takes in what the mask **without** bit k has collected:

```algo
title [1, 2, 3, 4, 4, 0] with 3 bits: how many numbers are a part of the mask?
grid 1 1 1 1 2 0 0 0 / _ _ _ _ _ _ _ _ / _ _ _ _ _ _ _ _ / _ _ _ _ _ _ _ _
cols 000 001 010 011 100 101 110 111
names exact bit_0 bit_1 bit_2
step How often does exactly this number occur? The 4 (100) twice. | mark blue 0:0-0:7
step Bit 0 may be missing. 001 takes in 000, 011 takes in 010, 101 takes in 100. | set 1:0=1 1:1=2 1:2=1 1:3=2 1:4=2 1:5=2 1:6=0 1:7=0 | mark blue 0:0,0:2,0:4,0:6; green 1:1,1:3,1:5,1:7
step Bit 1 may be missing too. 010 takes in 000, 011 takes in 001, and so on. | set 2:0=1 2:1=2 2:2=2 2:3=4 2:4=2 2:5=2 2:6=2 2:7=2 | mark blue 1:0,1:1,1:4,1:5; green 2:2,2:3,2:6,2:7
step And bit 2. The right half takes in the left half. | set 3:0=1 3:1=2 3:2=2 3:3=4 3:4=3 3:5=4 3:6=4 3:7=6 | mark blue 2:0-2:3; green 3:4-3:7
step How many numbers have no common 1 with 1 (001)? Look at the opposite mask, 110: the 0, the 2 and both 4s. | mark orange 3:6 | note 4
```

**What is true after round k:** `parts[mask]` counts the numbers in which only the bits 0 to k may be missing, and all higher bits are the same as in the mask. Nobody is counted twice, since each number arrives at a mask in exactly one way: its missing bits are switched off in the order of the rounds.

```python title="no_common_bit.py"
def no_common_bit(nums, bits):
    parts = [0] * (1 << bits)                 # first: how often does exactly this number occur?
    for x in nums:
        parts[x] += 1
    for k in range(bits):
        for mask in range(1 << bits):
            if mask >> k & 1:
                parts[mask] += parts[mask ^ (1 << k)]      # those in which bit k is off
    full = (1 << bits) - 1
    return [parts[full ^ x] - (x == 0) for x in nums]      # a 0 also finds itself, but is no OTHER

print(no_common_bit([1, 2, 3, 4, 4, 0], 3))
```

```text
[4, 4, 3, 4, 4, 5]
```

(`x == 0` is True or False, and Python counts True as 1.) That takes `bits` · 2^bits steps: 20 million for 20 bits. **The signal:** all pairs, a condition with `&` or `|`, and values that are not larger than about a million.

### Counting pairs below a limit

> How many pairs have `a ^ b` **smaller than** `limit`? And how many between low and high? (On LeetCode: 1803, Count Pairs With XOR in a Range. Hard.)

"Smaller than" is decided at **one** place: at the first bit where two numbers differ. Above it, they are the same. At this bit, the limit has a 1, and `a ^ b` has a 0. Below it, everything is allowed. So go through all places where the limit has a **1**, and count the pairs that fall below the limit exactly there:

```algo
title limit = 6 = 110. When is a ^ b smaller?
grid 1 1 0 / 0 _ _ / 1 0 _
cols 4 2 1
names limit first second
step First 1 of the limit: a ^ b has a 0 here. Whatever comes behind it, it is smaller. These are the values 0 to 3. | mark orange 0:0; green 1:0; gray 1:1,1:2
step Second 1: before it, a ^ b is the same as the limit. Here it has a 0. These are 4 and 5. | mark blue 0:0,2:0; orange 0:1; green 2:1; gray 2:2
step The last bit of the limit is 0. Nothing can be smaller than 0 here. | mark gray 0:2 | note 0 to 3 and 4 to 5: all below 6, none counted twice
```

So for each x, the partner's **beginning** is known completely: `(x >> k) ^ (limit >> k) ^ 1`. The `^ 1` turns the 1 of the limit into a 0. And counting how often a beginning has already occurred is the dictionary from lesson 6:

```python title="pairs_below.py"
from collections import Counter

def pairs_below(nums, limit):
    pairs = 0
    for k in range(limit.bit_length()):
        if limit >> k & 1:
            seen = Counter()
            for x in nums:
                pairs += seen[(x >> k) ^ (limit >> k) ^ 1]
                seen[x >> k] += 1
    return pairs

def pairs_between(nums, low, high):
    return pairs_below(nums, high + 1) - pairs_below(nums, low)

print(pairs_below([1, 4, 2, 7], 6), pairs_between([1, 4, 2, 7], 2, 6))
```

```text
4 6
```

O(n · bits). A trie with a counter in each node does the same. If the numbers arrive one by one, or if some leave again, keep one `Counter` for each k (or the trie), and add or subtract 1.

**For pieces of a list,** nothing new is needed: the XOR of a piece is the XOR of **two prefix values** (`before[j] ^ before[i]`, since the common part cancels out). So "how many pieces have a XOR below the limit?" is `pairs_below` with the list of prefix values, and "the piece with the largest XOR" is `largest_xor` with it.

## Demo lab

1. Solve `lonely_number`, `count_bits` and `turn_bits` with the judge.
2. Take an address and a mask, and calculate the network, as the router does.
3. Pack the rights rwxr-x--- into one number, and check with `oct()` whether it is 750.

<details>
<summary>Solutions</summary>

```python title="network.py"
def to_number(address):
    n = 0
    for part in address.split("."):
        n = n << 8 | int(part)
    return n

def to_text(n):
    return ".".join(str(n >> shift & 255) for shift in (24, 16, 8, 0))

length = 26
mask = (0xFFFFFFFF << (32 - length)) & 0xFFFFFFFF
address = to_number("192.168.7.142")
print("mask     ", to_text(mask))
print("network  ", to_text(address & mask))
print("broadcast", to_text(address | ~mask & 0xFFFFFFFF))

rights = 0
for letter in "rwxr-x---":
    rights = rights << 1 | (letter != "-")
print(oct(rights), "group may write:", bool(rights & 0o020))
```

```text
mask      255.255.255.192
network   192.168.7.128
broadcast 192.168.7.191
0o750 group may write: False
```

Line by line:

- `n << 8 | int(part)`: an address consists of four numbers with 8 bits each. Push what you have 8 places to the left, and lay the next number into the free places.
- `n >> shift & 255`: 255 is `11111111`, eight ones. So this pushes the wanted part to the right end, and keeps only its 8 bits.
- `(0xFFFFFFFF << (32 - length)) & 0xFFFFFFFF`: 32 ones, pushed to the left by 6 places. What sticks out beyond 32 bits is cut off. This leaves 26 ones and 6 zeros.
- `~mask & 0xFFFFFFFF`: the mask turned round, so ones exactly at the 6 places that are left for the devices. Switched on in the address, this gives the last address of the network, the **broadcast address**: whatever is sent to it goes to all devices of the network.
- `rights << 1 | (letter != "-")`: the comparison gives True or False, and these count as 1 and 0 in calculations. So each letter hangs one bit on at the right.
- `0o020` is 000 010 000: only the write bit of the group.

More about addresses and masks is in the [networking notes](/networking/).

</details>

## Exercises

**Recall**

1. What are the three properties of XOR?
2. What does `x & (x - 1)` do, and what `x & -x`?
3. How do you check whether bit 5 is on?

**Apply**

4. **Medium: Two without a partner.** `python3 judge.py two_lonely`.
5. **Easy:** Which number from 0 to n is missing in the list `[3, 0, 1]`? Without a sum, with XOR. (On LeetCode: 268)
6. **Medium:** Each number occurs **three** times, only one occurs once. (On LeetCode: 137. Hint: for each bit, count how many numbers have it.)

**Troubleshoot**

7. `if x & 1 << k == 1:` is supposed to check bit k. For k = 0 it works, for k = 3 never. Why?
8. A colleague exchanges two numbers with `a ^= b; b ^= a; a ^= b` in a list: `swap(list, i, j)`. If i and j are equal, a 0 is there afterwards. Explain.
9. A program ported from Java gives 4294967295 instead of -1. Why, and what helps?

**Design**

10. A service has 12 permissions, and each user has a set of them. Compare: a list of texts, a set, a number with bits. What about the database and readable logs?
11. How do you store for 100 million users whether each has read the news? Calculate the memory.
12. In RAID 5, the data are cut into stripes over several disks. In each stripe, one disk holds the parity: the XOR of the blocks on all others. (From stripe to stripe, it is a different disk.) Why can any **one** disk be restored, and not two?

<details>
<summary>Solutions</summary>

1. `x ^ x = 0`, `x ^ 0 = x`, the order does not matter.
2. It switches off the lowest bit that is on. The other one leaves only this one.
3. `x >> 5 & 1`, or `x & (1 << 5) != 0` with brackets.
4. See [Two without a partner](#two-without-a-partner).
5. All numbers and all places are partners of each other:

   ```python title="missing.py"
   def missing(nums):
       x = len(nums)
       for i, number in enumerate(nums):
           x ^= i ^ number
       return x

   print(missing([3, 0, 1]), missing([0, 1]))
   ```

   ```text
   2 2
   ```

6. In each bit position, the number of ones is a multiple of 3, plus the bit of the lonely number. So the remainder when divided by 3:

   ```python title="three_times.py"
   def lonely_among_triples(nums):
       result = 0
       for k in range(32):
           if sum(x >> k & 1 for x in nums) % 3:
               result |= 1 << k
       return result if result < 2 ** 31 else result - 2 ** 32

   print(lonely_among_triples([2, 2, 3, 2]), lonely_among_triples([-1, 5, 5, 5]))
   ```

   ```text
   3 -1
   ```

   The last line turns a number with 32 bits back into a negative one.
7. `x & (1 << k)` is 0 or **2ᵏ**, and not 1. So compare with `!= 0`, or push first: `x >> k & 1`.
8. If both are the same place, the first line calculates `x ^ x = 0`, and the value is lost. In Python: `a, b = b, a`.
9. Java has 32 bits with a sign, Python has no fixed length. All 32 ones are -1 in Java, and 4294967295 without a sign. If the number is ≥ 2³¹, subtract 2³².
10. The number is smallest, and a check is one `&`. But nobody can read `2561` in a log, and the meaning of each bit must never change. Usually: names in the interface, in logs and in configuration. Bits only inside, if there are very many checks.
11. One bit each: 100,000,000 / 8 = 12.5 MB. A Python set would need several gigabytes. Redis offers this as `SETBIT` and `BITCOUNT`.
12. `p = a ^ b ^ c`. If b fails: `a ^ c ^ p = b`, everything else cancels out. If two fail, one equation has two unknown values. RAID 6 therefore calculates a second, different checksum.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program is supposed to find the two lonely numbers. For `[0, 1]` it returns 0 and 1, correct. For `[3, 2]`, correct as well. For `[2, 4]`, it returns 0 and 6.

```python title="broken.py"
def two_lonely(nums):
    both = 0
    for x in nums:
        both ^= x
    a = 0
    for x in nums:
        if x & both == both:
            a ^= x
    return [a, a ^ both]
```

Test it with `python3 judge.py two_lonely broken/38.py`. What is `both` for `[2, 4]`?

<details>
<summary>Solution</summary>

`both` is 6 (110): the two differ at **two** places. The condition `x & both == both` demands that a number has **all** these bits. Neither 2 nor 4 has. So nobody is in the group.

In `[0, 1]` and `[3, 2]`, the two differ at only one place, so the mistake does not show.

For the division, you need **exactly one** bit at which they differ: `bit = both & -both`, and then `if x & bit`.


</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which number is `10110` in binary form? Type it.
= 22

? What is `6 ^ 3`? Type the number.
= 5

? What is `6 & 3`? Type the number.
= 2

? What is `1 << 6`? Type the number.
= 64

? What does `x & (x - 1)` do?
+ It switches off the lowest bit that is on
- It halves the number
- It switches off all bits

? What is left of `7 ^ 9 ^ 7`? Type the number.
= 9

? How do you switch bit 2 on in `s`?
- `s & 1 << 2`
+ `s | 1 << 2`
- `s ^ 2`

? How many selections do the numbers from 0 to `(1 << 5) - 1` describe? Type the number.
= 32

? What is `~0` in Python?
- 0
- 1
+ -1

? How much memory do 80 million yes or no values need as single bits?
- 80 MB
+ 10 MB
- 1 MB
```

## Common mistakes

- **`^` taken for "to the power of".**
- **Comparing with 1** instead of with "not 0".
- **Missing brackets.** `1 << k - 1` means `1 << (k - 1)`.
- **`~x` without a mask** in Python.
- **Clever instead of readable.** `x % 2 == 0` is just as quick as `x & 1 == 0` in practice, and everyone understands it.

## In production

- **`enum.Flag`** in Python gives the bits names: `Rights.READ | Rights.WRITE`, and prints them readably.
- **Bitmap indexes** in databases answer "red AND large AND in stock" with `&` over millions of rows.
- **Checksums** (CRC), encryption and random numbers consist mostly of XOR and shifting.
- **Feature flags** as a number in a database column soon become a riddle. Use a table, or a list of names.

## The same idea in other languages

- **[Go](/programming/go/06-maps/):** `^x` is NOT, and `&^` means "switch off". `bits.OnesCount(x)`.
- **[Rust](/programming/rust/16-collections/):** `!x` is NOT. `count_ones()`, `leading_zeros()`, `reverse_bits()` exist for all whole numbers. Overflow stops the program in debug mode.
- **C and Java:** `if (x & 1 == 0)` is wrong, because `==` binds more tightly. Brackets!

## Oral questions

1. *How do you find the number without a partner with O(1) memory?* Strong answer: XOR, its three properties, example. ([The number without a partner](#the-number-without-a-partner))
2. *How do you recognise a power of two?* Strong answer: exactly one bit, `x & (x - 1) == 0`, mind 0. ([The last one goes out](#x--x---1-the-last-one-goes-out))
3. *And if two have no partner?* Strong answer: `a ^ b`, one bit that differs, two groups. ([Two without a partner](#two-without-a-partner))
4. *How does a router find the network of an address?* Strong answer: `address & mask`, with an example such as /26. ([Demo lab](#demo-lab))
5. *When do you use a number as a set?* Strong answer: few things, very many checks or as the state for DP; otherwise a real set. ([A number as a set](#a-number-as-a-set))

## Cheat sheet

| Goal | Code |
| --- | --- |
| Test bit k | `x >> k & 1` |
| On, off, press | `x \| 1 << k`, `x & ~(1 << k)`, `x ^ 1 << k` |
| Lowest one off | `x & (x - 1)` |
| Only the lowest one | `x & -x` |
| Power of two | `x > 0 and x & (x - 1) == 0` |
| Number of ones | `x.bit_count()` |
| Length | `x.bit_length()` |
| Pairs cancel out | `^` over everything |
| All of n | `(1 << n) - 1` |
| 32 bits | `x & 0xFFFFFFFF` |
| Show, read | `format(x, "08b")`, `int(s, 2)` |

## Primary sources

- [Python: bitwise operations on integers](https://docs.python.org/3/library/stdtypes.html#bitwise-operations-on-integer-types)
- [Python: `enum.Flag`](https://docs.python.org/3/library/enum.html#enum.Flag)
- [Redis: bitmaps](https://redis.io/docs/latest/develop/data-types/bitmaps/)

```next
You look into numbers as if they were rows of switches.
Three machines in the café beep: one every 4 minutes, one every 6, one every 9. Just now, all three beeped together, and Mira spilled the milk. "When does this happen again?" she asks. Lena begins to count minutes, and stops. There must be a way to calculate this.
/programming/dsa/39-mathematics/ | Mathematics for problems
```
