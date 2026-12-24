---
title: Structures of large systems
description: Bloom filters, HyperLogLog, consistent hashing, skip lists and LSM trees. What Redis, Cassandra and your browser do when the data does not fit.
sidebar:
  label: Structures of large systems
  order: 43
---

*Tested with Python 3.14.6. Time: about 135 minutes with the lab.*

```story
Four times heads in a row happens about once in 16 attempts. Ten times, about once in a thousand.
"If somebody tells me that their longest run was ten," says Lena slowly, "then they have probably tried about a thousand times. I only need to remember **one number**: the longest run."
"And if you give each visitor their own coin, always the same one?"
"Then a visitor who comes back changes nothing." Lena looks at her hand as if the coin had just said something.
```

```guess
? How much memory does Redis use to count a billion different visitors with an error of about 1%?
- About 30 GB
- About 100 MB
+ 12 KB
! It does not store who was there. It only remembers the longest runs of zeros in random-looking numbers. This is the coin trick, with 16,384 notes instead of one.
```

## The basics first

### Being allowed to be wrong

Up to now, every answer was right. In very large systems, one often asks another question: **may it be wrong, and if so, in which direction?** Whoever answers yes gets structures that need a thousandth of the memory.

| Structure | Question | How it may be wrong |
| --- | --- | --- |
| Bloom filter | Have I seen this before? | "Maybe" can be wrong. "No" is always right |
| HyperLogLog | How many different ones? | by about 1% |
| Count-min sketch | How often was this there? | only too much, never too little |

The other three are exact, and have other tasks: the **hash ring** says which server is responsible for a key, the **skip list** is a sorted list in which you can search quickly, and the **LSM tree** is made for very many writes to a disk.

### The Bloom filter

> "Is this address among a billion known ones?" Usually not. How do you avoid looking on the disk each time?

Take a long row of bits, all 0, and several hash functions. Each text gives several places. **Add:** set all of them to 1. **Ask:** are all of them 1? If even one is 0, the text was certainly never added:

```algo
title 12 bits, 3 places per name
array 0 0 0 0 0 0 0 0 0 0 0 0
step Add "Mira": her places are 1, 4 and 9. | set 1=1 4=1 9=1 | mark green 1,4,9
step Add "Lena": 4, 6 and 11. The 4 is already on, and stays on. | set 6=1 11=1 | mark green 4,6,11
step Is "Tom" there? Places 2, 6, 9. The 2 is 0: certainly not. | mark red 2; blue 6,9 | note certainly no
step Is "Anna" there? Places 1, 6, 11. All are on, but by others! | mark orange 1,6,11 | note maybe: a false alarm
```

**Where do the places come from?** From a hash. One call of a hash function gives a number that looks random, but is always the same for the same text. In Python, this takes three steps:

```python
import hashlib

data = "Mira".encode()                                   # 1. text -> bytes
digest = hashlib.blake2b(data, digest_size=16).digest()  # 2. bytes -> 16 random-looking bytes
print(data, len(digest), list(digest[:4]))
print(int.from_bytes(digest[:8]))                        # 3. the first 8 bytes -> one large number
```

```text
b'Mira' 16 [237, 7, 198, 157]
17079838493560628940
```

- `.encode()` turns a text into bytes, because hash functions calculate with bytes.
- `blake2b` is the hash function. `digest_size=16` says how many bytes you want, and `.digest()` hands them out.
- `int.from_bytes` reads bytes as one whole number. 8 bytes are 64 bits, so it lies between 0 and about 18 million million million.

And we do not need seven hash functions for seven places. Two numbers a and b are enough: the places are `a`, `a + b`, `a + 2b`, `a + 3b` and so on, each modulo the size. That is as good in practice, and costs only one hash.

**Where does bit 21 lie?** A `bytearray` is a list of bytes with 8 bits each. `21 // 8` is 2, so byte 2, and `21 % 8` is 5, so bit 5 in it.

```python title="BloomFilter.py"
import hashlib
import math

class BloomFilter:
    def __init__(self, count, error):
        self.size = math.ceil(-count * math.log(error) / math.log(2) ** 2)      # how many bits
        self.hashes = max(1, round(self.size / count * math.log(2)))            # how many places
        self.bits = bytearray(self.size // 8 + 1)

    def _places(self, text):
        digest = hashlib.blake2b(text.encode(), digest_size=16).digest()
        a, b = int.from_bytes(digest[:8]), int.from_bytes(digest[8:])
        return [(a + i * b) % self.size for i in range(self.hashes)]

    def add(self, text):
        for p in self._places(text):
            self.bits[p // 8] |= 1 << (p % 8)

    def maybe(self, text):
        return all((self.bits[p // 8] >> (p % 8)) & 1 for p in self._places(text))

f = BloomFilter(1_000_000, 0.01)
print(f.size // 8 // 1024, "KB,", f.hashes, "places per text")
```

```text
1170 KB, 7 places per text
```

The two formulas in `__init__` are known results: for an error of 1%, you need about 9.6 bits per element, **however long the texts are**. For 0.1%, 14.4 bits. The place comes from `hashlib`, because Python's own `hash()` for texts gives different numbers in each program run.

**Why 7 places, and not 1 or 30?** With too few, a single accidental hit is already enough for a false alarm. With too many, each text turns on so many bits that soon nearly all are on. The best number lies in between, exactly where **half of all bits** are on at the end. This gives the formula in the second line: bits per element · ln 2. For 9.6 bits: 9.6 · 0.69 = 6.6, so 7.

You cannot delete: the 4 belongs to Mira **and** Lena. If you must, take a **counting** Bloom filter: a small counter (4 bits) at each place, instead of one bit. Adding is +1, deleting is -1, and "on" means larger than 0. This costs four times the memory. And you may only delete what was really added.

:::tip[First visit?]
Take the Bloom filter and consistent hashing. Both come up in almost every conversation about large systems, and both can be explained in two minutes with a drawing. Read the others so that you know the names.
:::

## Why this matters

You already use all of them. In its early years, Chrome checked dangerous websites with a Bloom filter. Cassandra asks one before each look at the disk. Redis has `PFCOUNT` (HyperLogLog), and its sorted sets are skip lists. Consistent hashing decides on which server your data lies in Cassandra. RocksDB, inside dozens of databases, is an LSM tree.

And if an interviewer asks "design a web crawler", "design a cache for many servers" or "count unique visitors", this page is the vocabulary.

## Objectives

After this page you can:

- explain a Bloom filter, and calculate its size roughly
- count different elements with a few kilobytes
- distribute keys among servers so that few move when one is added
- explain a skip list, and why it needs no turning
- describe the path of a write and a read through an LSM tree
- decide where an approximate answer is allowed

## Prerequisites

- [Hash tables](/programming/dsa/06-hash-tables/), [bits](/programming/dsa/38-bits/)
- [Binary search](/programming/dsa/16-binary-search/)
- [Linked lists](/programming/dsa/12-linked-lists/), [balanced trees](/programming/dsa/24-balanced-trees/)

## Mental model

```mermaid
flowchart TB
  A["the data does not fit any more"] --> B{"What do I need?"}
  B --> C["seen before? Bloom filter"]
  B --> D["how many different? HyperLogLog"]
  B --> E["how often? count-min sketch"]
  B --> F["which server? consistent hashing"]
  B --> G["very many writes? LSM tree"]
```

A Bloom filter is a doorman with a bad memory for faces: "You, I have never seen, for sure." or "Hm, you seem familiar to me, please show your papers." The papers (the disk) are slow, but he spares you the trip in 99% of all cases.

## In depth

### How many different ones?

A hash turns each visitor into a random-looking number, always the same for the same visitor. Half of all numbers end with a 0 bit, a quarter with two, one in a thousand with ten. So whoever has seen a run of ten zeros has probably seen about a thousand different numbers. A longest run of r says: there were **about 2ʳ different ones**.

It is like tossing a coin. If someone tells you "I once had ten heads in a row", you know that they have been at it for a long time.

A single lucky one ruins this estimate. So divide all visitors into 4,096 groups (by the last 12 bits of the hash), and look at the run in the rest of the number. Remember the longest one in each group. Here with four groups, so the last 2 bits choose the group:

```algo
title Four groups, and only one small number in each
grid 0 0 0 0 / 2 1 3 0 / _ _ _ _
cols 0 1 2 3
names Monday Tuesday both
step Mira's number ends with ...1000 01. The last two bits, 01, say: group 1. In front of them are three zeros, so the lowest 1 stands at place 4. | set 0:1=4 | mark orange 0:1
step Lena: ...0111 10. Group 2, no zero, so place 1. | set 0:2=1 | mark orange 0:2
step Tom: ...0100 01. Group 1, place 3. The 4 is larger, so nothing changes. | mark blue 0:1
step Mira comes again. The same number, the same group, the same place: nothing changes. This is why nobody is counted twice. | mark blue 0:1
step Tuesday had its own four numbers. Both days together: take the larger one in each column. | set 2:0=2 2:1=4 2:2=3 2:3=0 | mark green 2:0-2:3 | note as if all had come on the same day
```

The program stores this place, so the number of zeros plus 1. (0 is free for "nobody has come yet".) Then it calculates a suitable average, one that is not impressed by outliers:

```python title="about_how_many.py"
import hashlib
import math

def about_how_many(items, bits=12):
    groups = 1 << bits
    longest = [0] * groups
    for item in items:
        h = int.from_bytes(hashlib.blake2b(item.encode(), digest_size=8).digest())
        group, rest = h & (groups - 1), h >> bits      # the last 12 bits, and the others
        run = (rest & -rest).bit_length() if rest else 64 - bits + 1    # place of the lowest 1
        longest[group] = max(longest[group], run)

    guess = 0.7213 / (1 + 1.079 / groups) * groups ** 2 / sum(2.0 ** -r for r in longest)
    empty = longest.count(0)
    if guess <= 2.5 * groups and empty:                # few elements: count the empty groups
        guess = groups * math.log(groups / empty)
    return round(guess)

visits = [f"visitor {i % 50_000}" for i in range(200_000)]
print(about_how_many(visits), "of really 50000")
```

```text
48935 of really 50000
```

4,096 numbers below 64 fit into 3 KB. The error is about `1.04 / √groups`, so 1.6% here. Redis takes 16,384 groups: 12 KB and 0.8%. 

What do the two formulas do?

- **`sum(2.0 ** -r ...)`:** a group with the place r stands for about 2ʳ visitors. Adding up `1 / 2ʳ` instead of `2ʳ` makes the lucky groups with a very large r nearly disappear from the sum. (This is the harmonic mean.) `groups ** 2 / sum` is then the estimate for all groups together. The factor with 0.7213 comes from the authors' publication. It balances the remaining error, also that we store the zeros plus 1.
- **`groups * math.log(groups / empty)`:** with few visitors, many groups are still empty, and their number says more than the runs. It is like throwing balls into boxes: if half of all boxes are still empty, about 0.69 balls per box have been thrown, and `math.log(2)` is 0.69.

Nobody has to know them by heart. In exercise 4, copy these lines, and write the rest yourself.

**The best thing about it:** two of these can be **put together**. Take the larger number in each group, and you have the visitors of Monday **or** Tuesday, without counting anyone twice. With normal counters, this is impossible.

### Which server?

> 8 cache servers. Which one is responsible for the key `user:42`?

`hash(key) % 8` is simple, until a ninth one is added. Then nearly every key has a different server (lesson 39: 89%), and the cache is empty at one blow.

**Consistent hashing:** imagine all hash values as a circle. Each server gets places on it. A key belongs to the **next server clockwise**:

```algo
title The ring (0 to 100)
node a 50,0 "A 0"
node k1 85,0.7 "x 20"
node b 95,1.7 "B 30"
node k2 80,2.7 "y 45"
node c 50,3.2 "C 60"
node k3 10,1.7 "z 80"
link a>k1
link k1>b
link b>k2
link k2>c
link c>k3
link k3>a
step Three servers A, B, C and three keys x, y, z on a circle. | mark blue a,b,c
step Each key goes clockwise to the next server: x to B, y to C, z to A. | mark blue a,b,c; green k1,k2,k3 | edge green k1-b k2-c k3-a
step B fails. x simply goes on to the next one: C. For y and z, nothing changes. | mark red b; orange k1; blue a,c; green k2,k3 | edge orange k1-b b-k2 | note only the keys of B move
```

With one place per server, the pieces would be of very different sizes. So each server gets 100 or more places ("virtual nodes"). A server that is twice as strong simply gets twice as many. And "the next one clockwise" is binary search in a sorted list:

```python title="HashRing.py"
import hashlib
from bisect import bisect_right, insort

def place(text):
    return int.from_bytes(hashlib.blake2b(text.encode(), digest_size=8).digest())

class HashRing:
    def __init__(self, servers, copies=150):
        self.copies = copies
        self.ring = []                                   # (place, server), sorted
        for server in servers:
            self.join(server)

    def join(self, server):
        for i in range(self.copies):
            insort(self.ring, (place(f"{server}#{i}"), server))

    def leave(self, server):
        self.ring = [(p, s) for p, s in self.ring if s != server]

    def where(self, key):
        i = bisect_right(self.ring, (place(key), "\uffff"))
        return self.ring[i % len(self.ring)][1]          # after the last one comes the first

keys = [f"user:{i}" for i in range(10_000)]
ring = HashRing([f"cache{i}" for i in range(8)])
before = {k: ring.where(k) for k in keys}
ring.join("cache8")
print("moved:", sum(before[k] != ring.where(k) for k in keys) / len(keys))
```

```text
moved: 0.1177
```

About one ninth, instead of 89%. And only to the new one: between the old servers, nothing moves.

A detail in `where`: the ring contains pairs `(place, server)`, so we must search with a pair too. Pairs are compared from the left, and only if the places are equal does the text decide. `"\uffff"` is a character that comes after all letters and digits. So with an equal place, we land behind the server, whatever its name is.

For copies of the data, simply go on clockwise, and take the next two **different** servers as well. That is what Cassandra does, and what Amazon's Dynamo did, the system in whose publication this method became famous. (DynamoDB, the service that can be rented today, only has the name in common: it divides a table into parts, and keeps a list of where each part lies.)

### Where do two copies differ?

> Two servers hold copies of the same million blocks. Somewhere, a few of them differ. How do you find them without sending everything over the network?

Sending a hash of each block would already be a million hashes. A **Merkle tree** is better. The leaves are the hashes of the blocks. Each node above is the hash of **its two children together**. So the root is a fingerprint of everything:

```algo
title Two copies, 8 blocks. Block 5 differs
tree R A B C D E F 0 1 2 3 4 5 6 7
step Compare the roots. Different! So something below is different. (If they were the same: finished, after a single comparison.) | mark red R
step Compare the two children. The left one is the same, so blocks 0 to 3 need not be looked at. | mark red R,B; green A
step Below B: E differs, F is the same. | mark red R,B,E; green A,F
step Below E: 4 is the same, 5 differs. Only block 5 is sent. | mark red R,B,E,5; green A,F,4 | note a million blocks: about 40 comparisons
```

```python title="merkle.py"
import hashlib

def h(data):
    return hashlib.sha256(data).digest()

def merkle(blocks):
    """The number of blocks is a power of two. Place 1 is the root, as in the segment tree."""
    n = len(blocks)
    tree = [b""] * n + [h(b"leaf" + b) for b in blocks]
    for i in range(n - 1, 0, -1):
        tree[i] = h(b"node" + tree[2 * i] + tree[2 * i + 1])
    return tree

def differences(a, b):
    n, result, stack = len(a) // 2, [], [1]
    while stack:
        i = stack.pop()
        if a[i] == b[i]:
            continue                                   # everything below is the same
        if i >= n:
            result.append(i - n)
        else:
            stack += [2 * i + 1, 2 * i]
    return result

one = [f"block {i}".encode() for i in range(8)]
two = one[:5] + [b"broken"] + one[6:]
print(differences(merkle(one), merkle(two)))
```

```text
[5]
```

It is a segment tree (lesson 41) with a hash instead of a sum. A changed block changes only the hashes on its way to the root. Cassandra compares its copies like this, and Git compares folders in this way: if the hash of a folder is the same, it does not look inside.

**Proving that a block belongs to it.** You know only the root (32 bytes) from a trustworthy source. A stranger sends you a block, and says that it is number 5. To prove it, they also send the **neighbouring** hash on each level: here the ones of 4, F and A, each with the side on which it stands. You calculate upwards: 5 → E → B → R, and compare. For a million blocks, that is 20 hashes. Cheating would need two different inputs with the same hash, and nobody can find these for SHA-256. (This is why the words `leaf` and `node` stand in front: otherwise, somebody could pass off an inner node as a block.) Blockchains, and the public logs of TLS certificates, work with such proofs.

### Skip lists

A sorted linked list has one disadvantage: to find something, you must go through it from the beginning. A **skip list** builds express lanes above it: on level 1, about every second node is present, on level 2 every fourth, and so on. You drive on the highest lane as far as possible, and change down when the next stop would be too far:

```algo
title Search the 19, then the 12
grid 3 _ _ _ 19 _ _ / 3 _ 9 _ 19 _ 26 / 3 7 9 12 19 21 26
names fast middle slow
step Begin at the top left. The next stop is 19: not too far. | mark green 0:0; blue 0:4
step One jump, and we are there. | mark green 0:0,0:4
step Search the 12: the 19 is too far, so change down. The 9 is all right. | mark green 0:0,1:0,1:2; red 0:4
step From the 9, the 19 is too far again. Change down: the 12. | mark green 1:2,2:2,2:3; red 1:4 | note about 2 steps per level
```

Which nodes get onto the express lanes? **A coin decides.** No turning, no colours as in the balanced trees (lesson 24). On average, everything is O(log n):

```python title="SkipList.py"
import random

class Node:
    def __init__(self, x, height):
        self.x = x
        self.next = [None] * height

class SkipList:
    LEVELS = 18

    def __init__(self):
        self.head = Node(None, self.LEVELS)

    def _before(self, x):
        """The last node smaller than x, for each level."""
        way, node = [None] * self.LEVELS, self.head
        for level in range(self.LEVELS - 1, -1, -1):
            while node.next[level] and node.next[level].x < x:
                node = node.next[level]
            way[level] = node
        return way

    def contains(self, x):
        node = self._before(x)[0].next[0]
        return node is not None and node.x == x

    def add(self, x):
        way = self._before(x)
        node = way[0].next[0]
        if node and node.x == x:
            return False
        height = 1
        while height < self.LEVELS and random.random() < 0.5:       # the coin
            height += 1
        new = Node(x, height)
        for level in range(height):
            new.next[level] = way[level].next[level]
            way[level].next[level] = new
        return True

    def remove(self, x):
        way = self._before(x)
        node = way[0].next[0]
        if node is None or node.x != x:
            return False
        for level in range(len(node.next)):
            way[level].next[level] = node.next[level]
        return True

s = SkipList()
print([s.add(x) for x in (5, 2, 5)], s.contains(2), s.remove(2), s.contains(2))
```

```text
[True, True, False] True True False
```

**The price:** O(log n) holds only **on average**. If the coin is very unlucky, all nodes stay on the slow lane, and the search is O(n). With many elements, this is so unlikely that nobody has to expect it. And it does not depend on the input: no order of insertion can provoke it, unlike in a simple search tree. Also, each step jumps to another place in the memory, while a B-tree reads many keys side by side. So for data on disk, B-trees win.

(On LeetCode: 1206, Design Skiplist. Hard.) Redis uses it for sorted sets, because it is short, and because ranges are easy: find the beginning, and go on along the lowest lane. In programs with many threads, it is easier to protect than a tree, since a change touches only a few neighbours.

## Worked example

**Problem: A store for very many writes.** A million measured values per second are to be stored on disk, and be found by key.

1. **A B-tree** (lesson 24) finds quickly. But each write changes a page somewhere on the disk. With many random places, the disk is the limit.
2. **What are disks good at?** Writing long pieces one after the other. So collect in memory, and write everything at once.
3. **The path of a write:** first append it to a log file (in case of a power failure). Then put it into a sorted structure in memory, the **memtable** (often a skip list). When it is full, write it to disk, sorted, as a file that is **never changed again** (SSTable).
4. **The path of a read:** first the memtable. Then the files, from the newest to the oldest. The first find is the valid one.
5. **Many files make reading slow.** Two remedies: a **Bloom filter** per file ("certainly not here") saves most of the ways to the disk. And in the background, files are **merged** (as in merge sort). Old versions disappear on this occasion.
6. **Deleting:** the old files cannot be changed. So write a marker "deleted" (a tombstone), and it hides everything older. Only when merging does it really disappear. And only if **no older file** outside of this merge can still contain the key. If the marker is thrown away too early, the old value comes back from the dead. (The small program below always merges **all** files, so there it is safe.)

This is the **LSM tree** (log-structured merge tree). In small:

```python title="TinyStore.py"
from bisect import bisect_left

GONE = object()                                      # the tombstone

class TinyStore:
    def __init__(self, room=3):
        self.room = room
        self.memory = {}
        self.files = []                              # each one: (sorted keys, values), newest last

    def put(self, key, value):
        self.memory[key] = value
        if len(self.memory) >= self.room:
            keys = sorted(self.memory)
            self.files.append((keys, [self.memory[k] for k in keys]))
            self.memory = {}

    def delete(self, key):
        self.put(key, GONE)

    def get(self, key):
        if key in self.memory:
            value = self.memory[key]
            return None if value is GONE else value
        for keys, values in reversed(self.files):
            i = bisect_left(keys, key)
            if i < len(keys) and keys[i] == key:
                return None if values[i] is GONE else values[i]
        return None

    def merge(self):
        newest = {}
        for keys, values in self.files:              # from old to new: the newer one wins
            newest.update(zip(keys, values))
        keys = sorted(k for k in newest if newest[k] is not GONE)
        self.files = [(keys, [newest[k] for k in keys])]

s = TinyStore()
for key, value in (("tea", 2), ("milk", 1), ("cake", 4), ("tea", 3), ("cup", 9)):
    s.put(key, value)
s.delete("cake")
print(s.get("tea"), s.get("cake"), s.get("milk"), len(s.files), "files")
s.merge()
print(s.get("tea"), s.get("cake"), s.files[0][0])
```

```text
3 None 1 2 files
3 None ['cup', 'milk', 'tea']
```

7. **The price:** each value is written several times during merging, and reading may have to look into several files. B-tree or LSM is the choice between quick reading and quick writing.
8. **How to merge** is a choice again. *By size:* whenever there are a few files of similar size, make one of them. This writes little, but there are many files with overlapping keys, so reading must look into more of them, and old versions take up space for longer. *By level:* on each level, the files do not overlap, and each level is about ten times as large as the one above. Reading then needs at most one file per level, but the same value is written again and again while it moves down. More writing work, less reading work and less space.

9. **The two words for it.** *Write amplification*: how many bytes really go to the disk, for each byte that the user writes. In an LSM store, the same value is written again at each merging. In a B-tree, a whole page of 8 KB is written for a small change, plus the log. *Read amplification*: how many pages or files must be read for one question. You cannot make both small at the same time.
10. **How does one find a key in a file of 1 GB?** Beside each file there is a small index: the first key of each block of a few kilobytes. It stays in memory. Binary search in it says which **one** block must be read.

## For the second visit

### Who is near me?

> A million people with their positions on a map. Again and again: "who is at most 1 km away from me?" And everybody moves.

A sorted list helps with x or with y, but not with both. So put a **grid** over the map, with cells as wide as the search radius. A dictionary says who is in which cell. Whoever is at most one radius away can only be in my cell or in one of the 8 around it. So look at 9 cells, and measure the distance only for the people in them:

```algo
title Radius 1 cell: only the 3 x 3 cells around me can matter
grid a _ _ _ b / _ c _ _ _ / _ _ me d _ / _ e _ _ _ / _ _ _ _ f
step Which cell am I in? One division. | mark green 2:2
step Everybody who is near enough lies in one of these 9 cells. | mark blue 1:1-3:3; green 2:2
step Measure only c, d and e exactly. a, b and f are never looked at. | mark orange 1:1,2:3,3:1; green 2:2 | note 9 lookups, however many people there are
```

```python title="NearMe.py"
class NearMe:
    def __init__(self, radius):
        self.radius, self.cells, self.at = radius, {}, {}

    def _cell(self, x, y):
        return int(x // self.radius), int(y // self.radius)

    def move(self, name, x, y):
        if name in self.at:
            self.cells[self._cell(*self.at[name])].discard(name)
        self.at[name] = (x, y)
        self.cells.setdefault(self._cell(x, y), set()).add(name)

    def near(self, x, y):
        cx, cy = self._cell(x, y)
        found = []
        for i in (cx - 1, cx, cx + 1):
            for j in (cy - 1, cy, cy + 1):
                for name in self.cells.get((i, j), ()):
                    a, b = self.at[name]
                    if (a - x) ** 2 + (b - y) ** 2 <= self.radius ** 2:
                        found.append(name)
        return sorted(found)

town = NearMe(1.0)
town.move("Ana", 0.2, 0.3)
town.move("Ben", 1.1, 0.4)
town.move("Cem", 5.0, 5.0)
print(town.near(0.3, 0.3))
town.move("Cem", 0.4, 1.0)
print(town.near(0.3, 0.3))
```

```text
['Ana', 'Ben']
['Ana', 'Ben', 'Cem']
```

In a city, a cell can hold thousands of people, and in the desert, thousands of cells are empty. A **quadtree** solves this: a cell with too many people is divided into four smaller ones, and these again. Databases often use a text code for the cell (*geohash*): near places usually have the same beginning. But two neighbours at the border of a cell can have quite different codes, so the 8 cells around must be asked here, too.

### Similar articles

Which of a million articles are nearly the same? Comparing all pairs is impossible. Think of each article as a set of words. Take a random hash function, and remember for each article only the word with the **smallest** hash. When do two articles have the same smallest word? Of all words in both together, each one is equally likely to be the smallest. So it happens with the probability **common words / all words**: exactly the similarity.

With 100 different hash functions, each article becomes a list of 100 numbers, and the share of equal places is a good estimate. This is called **MinHash**. For the search, cut the list into 20 pieces of 5 numbers, and use each piece as a key in a dictionary. Only articles that share at least one key are compared.

### Very many timers

A server gives each connection a time limit of 30 seconds, and sets it again at every sign of life. With a heap, each change costs O(log n), and nearly no timer ever really runs out. A **timing wheel** is simpler: a ring of 60 buckets, one for each second. Setting a timer: put it into the bucket `(now + 30) % 60`. Moving it: out of one bucket, into another, O(1). Every second, the hand moves on by one, and whatever lies in this bucket has run out. It is only exact to a second, but nobody needs more here.

## Demo lab

1. Solve `BloomFilter`, `HashRing` and `SkipList` with the judge. (It can only check the answers, not the memory. Do not cheat with a `set`.)
2. Fill a Bloom filter for 10,000 texts with 10,000, 20,000 and 50,000 texts. How does the error develop?
3. Distribute 10,000 keys among 8 servers with 1, 10 and 150 copies per server. How much does the fullest one have in comparison with the average?

<details>
<summary>What you should see</summary>

```python title="try_it.py"
from collections import Counter
from solutions.BloomFilter import BloomFilter
from solutions.HashRing import HashRing

for n in (10_000, 20_000, 50_000):
    f = BloomFilter(10_000, 0.01)
    for i in range(n):
        f.add(f"known {i}")
    print(n, "texts, false alarms:", sum(f.maybe(f"new {i}") for i in range(10_000)) / 10_000)

for copies in (1, 10, 150):
    ring = HashRing([f"cache{i}" for i in range(8)], copies)
    load = Counter(ring.where(f"key{i}") for i in range(10_000))
    print(copies, "copies, fullest server:", round(max(load.values()) / 1250, 2), "times the average")
```

```text
10000 texts, false alarms: 0.0095
20000 texts, false alarms: 0.1572
50000 texts, false alarms: 0.8365
1 copies, fullest server: 2.12 times the average
10 copies, fullest server: 1.58 times the average
150 copies, fullest server: 1.1 times the average
```

A Bloom filter that is too full says "maybe" to nearly everything. So you must know beforehand roughly how much is coming.

</details>

## Exercises

**Recall**

1. Which of the two answers of a Bloom filter is certain?
2. Why does consistent hashing need several places per server?
3. What is a tombstone?

**Apply**

4. **Medium: How many different ones.** `python3 judge.py about_how_many`. You may copy the two formulas.
5. **Hard: A skip list.** `python3 judge.py SkipList`.
6. **Count-min sketch:** a table with 4 rows and 1,000 columns. Each text increases one counter per row (a different hash each time). The answer is the **smallest** of the four counters. Write it. Why the smallest?

**Troubleshoot**

7. A Bloom filter with Python's `hash()` is saved to a file. After a restart, it says "no" to everything. Why?
8. After adding a server, 90% of all requests go past the cache to the database. What was probably used?
9. An LSM store: after deleting millions of rows, reading ranges becomes slower, not faster. Explain.

**Design**

10. A crawler visits billions of pages, and should not visit any twice. What does a false alarm mean here, and is it bad?
11. "Visitors per day, per week, per month", for 10,000 websites. What do you store?
12. A service should show the 10 most frequent search terms of the last hour, with 100,000 requests per second. Which structures?

<details>
<summary>Solutions</summary>

1. "No". At "maybe", you must really look.
2. So that the pieces of the ring become roughly equal in size, and so that the load of a failed server is spread over **all** others, and not onto a single neighbour.
3. A marker that a key was deleted. It hides older values in files that cannot be changed.
4. See [How many different ones](#how-many-different-ones).
5. See [Skip lists](#skip-lists).
6. Others can only make a counter larger. So each one is at least right, and the smallest one is the least disturbed:

   ```python title="count_min.py"
   import hashlib

   class CountMin:
       def __init__(self, width=1000, rows=4):
           self.width = width
           self.table = [[0] * width for _ in range(rows)]

       def _places(self, text):
           for row in range(len(self.table)):
               digest = hashlib.blake2b(f"{row}:{text}".encode(), digest_size=8).digest()
               yield row, int.from_bytes(digest) % self.width

       def add(self, text):
           for row, col in self._places(text):
               self.table[row][col] += 1

       def count(self, text):
           return min(self.table[row][col] for row, col in self._places(text))

   c = CountMin()
   for i in range(5000):
       c.add("coffee" if i % 5 == 0 else f"word{i}")
   print(c.count("coffee") >= 1000, c.count("coffee") < 1050)
   ```

   ```text
   True True
   ```

7. Python mixes a random value into the hash of texts at each start (protection against attacks). So the places are different. Take `hashlib`, or another fixed hash.
8. `hash(key) % number_of_servers`. Consistent hashing would move only a small part.
9. Deleted rows are still there, plus a tombstone each. A range must read all of them, and skip them. It only gets better after merging.
10. It means: a page is wrongly regarded as visited, and is missing. With 1%, this is usually acceptable. The other way round (visiting some twice) would only cost time.
11. One HyperLogLog per website and day, 12 KB each. Week and month arise by putting the days together. Exact sums of daily numbers would count returning visitors several times.
12. A count-min sketch for each minute, plus a small heap with the current best candidates. Add up the last 60 minutes, and throw away the oldest. Or approximately with samples: 1% of the requests are enough for a top 10.

    There is also a method with a **fixed number of counters** and a guarantee (Misra and Gries). It is the majority vote from lesson 3 with several candidates. With k - 1 counters, everything that occurs more than n/k times is certainly among them at the end:

    ```python title="frequent.py"
    from collections import Counter

    def frequent(stream, k):
        counters = {}
        for x in stream:
            if x in counters:
                counters[x] += 1
            elif len(counters) < k - 1:
                counters[x] = 1
            else:                                        # no room: everybody loses one
                counters = {y: c - 1 for y, c in counters.items() if c > 1}
        return counters

    print(frequent("abacabadaeab", 3), Counter("abacabadaeab").most_common(2))
    ```

    ```text
    {'a': 3} [('a', 6), ('b', 3)]
    ```

    Why? Whenever "everybody loses one" happens, k **different** elements disappear together: one from each counter, and the new one. That is possible at most n/k times. So whoever occurs more often cannot disappear completely. The counters themselves are too small, and there may be wrong candidates. A second walk counts the candidates exactly.

</details>

## Break-fix scenario

Time limit: 10 minutes. The ring works, until a server leaves. Then keys whose server is still there move as well.

```python title="broken.py"
import hashlib
from bisect import bisect_right

def place(text):
    return int.from_bytes(hashlib.blake2b(text.encode(), digest_size=8).digest())

class HashRing:
    def __init__(self, servers):
        self.servers = list(servers)
        self._build()

    def _build(self):
        self.ring = sorted((place(f"{number}#{i}"), server)
                           for number, server in enumerate(self.servers) for i in range(150))

    def join(self, server):
        self.servers.append(server)
        self._build()

    def leave(self, server):
        self.servers.remove(server)
        self._build()

    def where(self, key):
        i = bisect_right(self.ring, (place(key), "\uffff"))
        return self.ring[i % len(self.ring)][1]
```

Test it with `python3 judge.py HashRing broken/43.py`. What does the place of a server depend on?

<details>
<summary>Solution</summary>

On its **number** in the list, not on its name. If server 2 leaves, all behind it move up by one, and get the places of their predecessor. So nearly all of their keys move.

`place(f"{server}#{i}")`: the place must depend only on the server itself. Then nobody else notices if one comes or goes.

The same mistake happens with databases that distribute data by "position in the configuration file". Somebody sorts the file, and the cluster begins to move terabytes.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A Bloom filter says "no". What do you know?
+ The element was certainly never added
- It is probably not there
- Nothing

? How do you delete from a normal Bloom filter?
- Set the bits to 0
+ You cannot
- Add it again

? A run of 10 zeros: about how many different elements were there?
- 10
- 100
+ 1,000

? 9 servers with consistent hashing, a tenth joins. About how many percent of the keys move? Type the number.
= 10

? Why can HyperLogLog values of two days be put together?
+ Each group takes the larger of the two numbers, and repeated visitors change nothing
- The two results are added
- They cannot

? What decides how high a node in a skip list is?
- Its value
+ Chance
- The order of insertion

? The count-min sketch shows 120. The true number is ...
- exactly 120
- at least 120
+ at most 120

? Where does a write go first in an LSM tree?
- Into the right place of the largest file
+ Into the log and the table in memory
- Into the Bloom filter

? In which order does an LSM tree read its files?
+ From the newest to the oldest
- From the oldest to the newest
- By size

? 1% error costs a Bloom filter about 10 bits per element. How many megabytes for 8 million elements? Type the number.
= 10
```

## Common mistakes

- **Taking "maybe" for "yes".**
- **Overfilling a Bloom filter.**
- **`hash()` of texts in files or between processes.**
- **Adding approximate daily numbers** instead of putting the structures together.
- **An approximation for money, rights or security.** Never.

## In production

- **Redis:** `PFADD`, `PFCOUNT`, `PFMERGE` (HyperLogLog), `ZADD` (skip list), `BF.ADD` (Bloom).
- **PostgreSQL** has a `bloom` index as an extension, **BigQuery** and **ClickHouse** have approximate counting (`APPROX_COUNT_DISTINCT`, `uniq`).
- **Kafka** distributes with `hash(key) % partitions`. That is why adding partitions later changes the order for existing keys. Now you know why the documentation warns about it.
- **RocksDB, Cassandra, ScyllaDB:** watch the merging ("compaction"). If it does not keep up, reading becomes slower and slower.

## The same idea in other languages

- **[Go](/programming/go/06-maps/):** `maphash` is random per process, just like Python's `hash()`. Use `hash/fnv` or `xxhash` for places.
- **[Rust](/programming/rust/16-collections/):** the crates `bloomfilter`, `crossbeam-skiplist`, and the database `fjall` (LSM) are good to read.
- **Java:** `ConcurrentSkipListMap` is in the standard library. Guava has `BloomFilter`.

## Oral questions

1. *Explain a Bloom filter.* Strong answer: bits, several places, "no" is certain, size about 10 bits for 1%, no deleting; example. ([The Bloom filter](#the-bloom-filter))
2. *How do you count unique visitors for a billion events?* Strong answer: hash, longest run, groups, 12 KB, can be put together. ([How many different ones](#how-many-different-ones))
3. *Why consistent hashing?* Strong answer: modulo moves nearly all; ring, clockwise, several places; only 1/n moves. ([Which server](#which-server))
4. *B-tree or LSM tree?* Strong answer: read versus write, path of each, merging, tombstones, Bloom filter per file. ([Worked example](#worked-example))
5. *Why does Redis use a skip list and not a red-black tree?* Strong answer: short, ranges easy, chance instead of turning, same cost on average. ([Skip lists](#skip-lists))

## Cheat sheet

| Structure | Memory | Remember |
| --- | --- | --- |
| Bloom filter | 9.6 bits per element (1%) | "No" is certain |
| HyperLogLog | 12 KB for 0.8% | longest run of zeros per group |
| Count-min | rows × columns | smallest counter, never too little |
| Consistent hashing | servers × copies | next one clockwise, `bisect` |
| Skip list | about 2n pointers | express lanes by coin |
| LSM tree | disk, written in one go | memtable, sorted files, merge, tombstone |
| B-tree | disk, pages changed in place | quick reading |

## Primary sources

- [Redis: HyperLogLog](https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/)
- [Dynamo: Amazon's highly available key-value store](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf)
- [RocksDB: overview](https://github.com/facebook/rocksdb/wiki/RocksDB-Overview)

```next
You know what runs behind the great names, and could draw it on a napkin.
Table 7 is empty this morning. Only an envelope lies there. Inside is a sheet with twelve problems, without a title, without a hint, without the word "tree" or "stack" anywhere. On the back it says: "The most difficult thing is not solving. It is knowing **what** it is."
/programming/dsa/44-pattern-finder/ | Find the right pattern
```
