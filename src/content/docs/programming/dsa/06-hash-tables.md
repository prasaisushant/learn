---
title: Hash tables
description: How a dictionary finds any key in one step, how it works inside, and the patterns that solve a third of all interview problems with it.
sidebar:
  label: Hash tables
  order: 6
---

*Tested with Python 3.14.6. Time: about 100 minutes with the lab.*

```story
Lena tries the new coat rack. The rule: count the letters of the name, take the last digit, and hang the coat on that hook. "Lena" has 4 letters: hook 4. "Mira" has 4 as well. Hook 4 again.
"So it does not work," says Lena.
"Does it not?" asks the guest. "How many coats do you have to look at to find Mira's?"
```

```guess
? 1000 coats hang on 1000 hooks. The hook is calculated from the name, and the names spread evenly. How many coats do you look at to find one?
- About 500
- About 10
+ One or two
! You calculate the hook and go there. Sometimes two coats share it, then you look at both. It makes no difference whether there are a thousand coats or a million, as long as there are enough hooks.
```

## The basics first

### Calculate the place instead of searching it

An array is instant if you know the **position**. But usually, you know a **name**, not a position. A hash table closes this gap. It calculates a position **from the name**.

The calculation is done by a **hash function**. It turns any key into a number, always the same number for the same key:

```python title="hash_demo.py"
def simple_hash(name):
    number = 0
    for letter in name:
        number = number * 31 + ord(letter)
    return number

for name in ["Lena", "Mira", "Tom"]:
    print(name, simple_hash(name), "-> hook", simple_hash(name) % 8)
```

```text
Lena 2364684 -> hook 4
Mira 2398443 -> hook 3
Tom 84274 -> hook 2
```

`ord` gives the number of a character. `% 8` brings the large number into the range from 0 to 7, because we have 8 hooks. Each hook is called a **bucket**.

```algo
title Put in three names, then look for one
array _ _ _ _ _ _ _ _
step 8 empty buckets. Where does "Lena" go? Calculate it, do not search. | note hash("Lena") % 8 = 4
step Lena goes into bucket 4, together with her value. | set 4=Lena | mark green 4
step Mira: the calculation gives 3. | set 3=Mira | mark green 3
step Tom: the calculation gives 2. | set 2=Tom | mark green 2
step Now look for Mira: calculate again, 3, go there, compare the name. One look. | mark blue 3 | note found
step Look for "Ana": the calculation gives a bucket. If it is empty, she is not there. Also one look. | mark gray 2,3,4 | note not found
```

To **put in**, to **find** and to **remove** all do the same: calculate, go there. So all three are **O(1)** on average.

In Python, `dict` and `set` are hash tables. You have used them from the beginning. A set is the same thing without values: it only knows whether a key is there.

### Two questions that a hash table answers

```cards
question | "Have I seen this before?" | A set: `if x in seen`
list | "What belongs to this key?" | A dictionary: a count, a position, a group
```

Nearly every use in problems is one of these two. The rest of this page shows them in different clothes.

(A set can also be used as a **switch**: put a value in when you see it for the first time, take it out the next time, and so on. At the end, it contains exactly the values that occurred an **odd** number of times. If it is empty, everything came in pairs.)

### The most famous problem of all

> Two values of a list add up to `target`. Return their positions. (On LeetCode: 1, Two Sum. Easy.)
>
> `prices = [350, 420, 290, 510]`, `target = 710`. Answer: `[1, 2]`, because 420 + 290 = 710.

The simple way tries all pairs, O(n²). Now find the waste. When you stand on 290, you do not need **any** partner. You need exactly **one** value: 710 - 290 = 420. So the question is "have I seen 420, and where?". This is what a dictionary is made for:

```algo
title For each value, ask for its missing partner
array 350 420 290 510
row seen:
step 350 needs 360. Not seen. Note: 350 is at position 0. | at i=0 | mark blue 0 | row seen: 350→0
step 420 needs 290. Not seen yet. Note 420. | at i=1 | mark blue 1 | row seen: 350→0 420→1
step 290 needs 420. Seen, at position 1! | at i=2 | mark green 1,2 | note answer [1, 2]
```

```python title="pair_with_sum.py"
def pair_with_sum(prices, target):
    seen = {}
    for i, price in enumerate(prices):
        partner = target - price
        if partner in seen:
            return [seen[partner], i]
        seen[price] = i
    return []

print(pair_with_sum([350, 420, 290, 510], 710))
print(pair_with_sum([5, 5], 10))
```

```text
[1, 2]
[0, 1]
```

Time O(n), memory O(n). Look at the **order**: first ask, then note down. If you note first, then for the target 10 a single 5 would find itself.

And it does not matter that the 420 did not "know" its partner when we passed it. Each pair is found when we stand on its **second** member. This thought, "I look only back", will come again in many problems.

:::tip[First visit?]
Learn the idea of the calculated place, and the three patterns: seen before, counting, grouping. The part "How it works inside" is asked in interviews for good positions. Read it on your second visit.
:::

## Why this matters

A mail system blocked senders from a list of 80,000 addresses. For each mail, a script went through the list from top to bottom. At 50 mails a second, one processor was busy with nothing else. A new colleague changed `blocked = [...]` into `blocked = {...}`. Two characters. The load fell to nearly zero.

This is the most useful two-character change in programming. In interviews, about a third of all problems have a hash table somewhere in their best solution. When you do not know how to begin, ask first: **what would I like to know at once, when I stand here?** Then put it into a dictionary.

## Objectives

After this page you can:

- explain how a hash table finds a key without searching
- say what a collision is, and two ways to deal with it
- explain why a table must grow, and why keys must not change
- recognise and write the patterns: seen before, partner, counting, grouping, last position
- choose a good key for a group
- say when a hash table is the wrong choice

## Prerequisites

- [Arrays](/programming/dsa/05-arrays/)
- [Dictionaries and sets](/programming/python/07-dictionaries-and-sets/)

## Mental model

```mermaid
flowchart LR
  K["Key: Mira"] --> H["Hash function<br/>a large number"] --> M["% number of buckets<br/>3"] --> B["Bucket 3"] --> C{"Same key?"}
  C -->|yes| V["Value"]
  C -->|no| N["Next place"] --> C
```

The picture has a loop at the end, for the case that two keys want the same bucket. If there are enough buckets, this loop runs once or twice. If there are too few, it runs long, and the hash table becomes a slow list.

## In depth

### Pattern 1: count

> Return the position of the first character that occurs only once. `"tomato"` gives 2, the `m`. (On LeetCode: 387, First Unique Character in a String. Easy.)

Walk twice. First count everything, then ask:

```python title="first_single.py"
def first_single(text):
    count = {}
    for letter in text:
        count[letter] = count.get(letter, 0) + 1
    for i, letter in enumerate(text):
        if count[letter] == 1:
            return i
    return -1

print(first_single("tomato"))
```

```text
2
```

Two walks one after the other are 2n steps, so O(n). Do not be afraid of a second walk.

`collections.Counter` counts in one line, and knows the most frequent ones:

```python title="counter.py"
from collections import Counter

count = Counter("tomato")
print(count)
print(count["z"], count.most_common(1))
```

```text
Counter({'t': 2, 'o': 2, 'm': 1, 'a': 1})
0 [('t', 2)]
```

A `Counter` gives 0 for something that it has never seen, in place of a `KeyError`.

### Pattern 2: group by a key

> Put words together that consist of the same letters. `["tea", "eat", "latte", "ate"]` gives `[["tea", "eat", "ate"], ["latte"]]`. (On LeetCode: 49, Group Anagrams. Medium.)

The whole problem is one question: **what do all members of a group have in common, and nobody else?** Find something that you can calculate from one word, and that is the same for the whole group. Here: the sorted letters. `tea`, `eat` and `ate` all become `aet`.

```python title="group_mixed_names.py"
from collections import defaultdict

def group_mixed_names(words):
    groups = defaultdict(list)
    for word in words:
        key = "".join(sorted(word))
        groups[key].append(word)
    return list(groups.values())

print(group_mixed_names(["tea", "eat", "latte", "ate"]))
```

```text
[['tea', 'eat', 'ate'], ['latte']]
```

`defaultdict(list)` creates an empty list for a new key by itself. The cost: n words with k letters each, O(n · k log k). Another key is the number of each letter, `tuple(counts)` with 26 numbers. This is O(n · k), and is better for very long words.

Find the key, and you have the solution:

| Group ... | Key |
| --- | --- |
| words with the same letters | sorted letters |
| log lines by hour | the first 13 characters of the time |
| points on the same diagonal of a board | row - column |
| numbers with the same remainder | `x % k` |
| files with the same content | the hash of the content |

**How do you find a good key?** Ask: "What is the same for all members of a group, and different for all others?" Three typical answers:

- **Throw away what does not count.** For mixed names, this was the order, so sort.
- **Store differences.** "abc" and "xyz" are the same word if you may push the alphabet: b comes one after a, y one after x. So take each letter minus the first one, modulo 26: both give (0, 1, 2). (On LeetCode: 249, Group Shifted Strings.) The modulo is needed for "za": from z to a is one step.
- **Choose one representative.** A necklace of beads can be turned, and a word may count as the same when read backwards. Then there are several equal forms of one thing. Calculate **all** of them, and take the smallest as the key: `min(word, word[::-1])`. All members of the group calculate the same smallest form.

```python title="keys_for_groups.py"
def pushed(word):
    return tuple((ord(c) - ord(word[0])) % 26 for c in word)

def ring(word):                                    # all turned forms, the smallest one
    return min(word[i:] + word[:i] for i in range(len(word)))

print(pushed("abc"), pushed("xyz"), pushed("az"), pushed("ba"))
print(ring("cab"), ring("bca"), ring("acb"))
```

```text
(0, 1, 2) (0, 1, 2) (0, 25) (0, 25)
abc abc acb
```

**Bring everything about i to one side.** Many pair problems hide the partner in an equation. An example: how many pairs i < j have `nums[i] + nums[j] == i + j`? The partner of i seems to depend on everything at once. Move the terms: `nums[i] - i = -(nums[j] - j)`. Now on the left stands only i, and on the right only j. So each place gets **one** number, `value - position`, and two places fit together if their numbers are opposite:

```algo
title nums = 1 0 2 2. The key is value - position
grid 1 0 2 2 / 0 1 2 3 / 1 -1 0 -1
names value position key
step Subtract the position from each value. | mark blue 2:0-2:3
step Place 1 has the key -1. It needs a +1 from before: place 0. One pair. Check: 1 + 0 = 0 + 1. | mark green 2:0,2:1
step Place 2 has the key 0. It needs another 0. There is none. | mark gray 2:2
step Place 3 has the key -1. It needs a +1: place 0 again. Check: 1 + 2 = 0 + 3. | mark green 2:0,2:3 | note 2 pairs
```

```python title="opposite_keys.py"
def opposite_keys(nums):
    seen, pairs = {}, 0
    for i, value in enumerate(nums):
        key = value - i
        pairs += seen.get(-key, 0)              # how often did the opposite one come?
        seen[key] = seen.get(key, 0) + 1
    return pairs

print(opposite_keys([1, 0, 2, 2]))
```

```text
2
```

Two relatives:

- `nums[i] - i == nums[j] - j`: here the keys must be **equal**. So ask for `key` in place of `-key`.
- **With an absolute value,** `|x - y| = k`: from 5 and k = 2, both 3 and 7 fit. So look up two partners, `x + k` and `x - k`. (For k = 0, both are the same one: look it up only once.)

### How it works inside

Now build one. This version puts all entries of a bucket into a small list. This is called **chaining**:

```algo
title Eight hooks. The hash of tea is 3, of milk 11, of juice 5
grid _ _ _ _ _ _ _ _ / _ _ _ _ _ _ _ _
cols 0 1 2 3 4 5 6 7
step tea: 3 % 8 = 3. Into bucket 3. juice: 5 % 8 = 5. | set 0:3=tea 0:5=juice | mark blue 0:3,0:5
step milk: 11 % 8 = 3. Taken! A collision. Both now hang in bucket 3, one behind the other. | set 1:3=milk | mark orange 0:3,1:3
step Search for milk: 11 % 8 = 3, so look only there. First entry: tea. Is it the key that I want? No. | mark red 0:3
step Second entry: milk. Yes. Two comparisons, and seven buckets were never touched. | mark green 1:3
```

This is the first larger class of the course. If `__init__` and `self` are new to you, read the [short explanation in lesson 1](/programming/dsa/01-what-is-an-algorithm/#python-that-you-will-meet) first. `_bucket` and `_grow` begin with an underscore: they are only for use inside the class.

```python title="my_dict.py"
class MyDict:
    def __init__(self):
        self.buckets = [[] for _ in range(8)]
        self.count = 0

    def _bucket(self, key):
        return self.buckets[hash(key) % len(self.buckets)]

    def set(self, key, value):
        bucket = self._bucket(key)
        for entry in bucket:
            if entry[0] == key:
                entry[1] = value
                return
        bucket.append([key, value])
        self.count += 1
        if self.count > 0.75 * len(self.buckets):
            self._grow()

    def get(self, key, default=None):
        for k, value in self._bucket(key):
            if k == key:
                return value
        return default

    def _grow(self):
        entries = [entry for bucket in self.buckets for entry in bucket]
        self.buckets = [[] for _ in range(2 * len(self.buckets))]
        for entry in entries:
            self._bucket(entry[0]).append(entry)

d = MyDict()
for i in range(1000):
    d.set(f"guest {i}", i)
d.set("guest 7", "seven")
print(d.get("guest 7"), d.get("guest 999"), d.get("nobody"))
print(d.count, "entries,", len(d.buckets), "buckets, longest:", max(map(len, d.buckets)) < 10)
```

```text
seven 999 None
1000 entries, 2048 buckets, longest: True
```

The line with two `for` is read from left to right: for each bucket, for each entry in it, take the entry. `map(len, d.buckets)` gives the length of each bucket.

Look at the four ideas in it:

1. **`hash(key) % number of buckets`** gives the place.
2. **The key is stored together with the value**, and is compared. Two different keys can land in the same bucket. This is a **collision**. Without the comparison, you would get the value of somebody else.
3. **The table grows** when it is too full. Entries divided by buckets is the **load factor**. Here, the limit is 0.75. With twice as many buckets, `%` gives other places, so **every** entry must move. Tea and milk from the picture shared bucket 3. With 16 buckets, 3 % 16 = 3 and 11 % 16 = 11: now each has its own. This is expensive but rare: amortised O(1), as with the list.
4. **There is no order.** The place depends on the hash, not on the size of the key.

The second way to deal with collisions is **open addressing**: each bucket holds only one entry, and if it is taken, you try another place by a fixed rule. The simplest rule is "the next one":

```algo
title One entry per bucket
array _ _ _ tea _ juice _ _
step milk wants bucket 3 as well. It is taken. Go to the next one: 4 is free. | set 4=milk | mark red 3; green 4
step Search for milk: begin at 3. That is tea, so go on. 4: found. | mark orange 3; green 4
step Search for cocoa, whose place is also 3: tea, milk, juice, and then 6 is empty. Stop: it is not here, otherwise it would lie there. | mark orange 3,4,5; blue 6
step Delete tea. If 3 became simply empty, the search for milk would stop there and miss it. So a mark stays: "somebody was here, go on". | set 3=x | mark gray 3; green 4
```

The mark in the last step is called a **tombstone**. A new entry may use its place. Many tombstones make searches long, so the table is rebuilt from time to time.

**Which rules are allowed?** A rule must not miss a free place for ever. "First 1 further, then 4, then 9, then 16" jumps over some buckets again and again. With a prime number of buckets, and at most half of them taken, it always finds a free one. A prime also helps against **keys with a pattern**: if all keys are multiples of 10, and there are 10 buckets, everything lands in bucket 0. With 11 buckets, they are spread. The other way is to mix the hash thoroughly first.

Python's `dict` uses open addressing, with a cleverer rule than "the next one". So do the tables of Go and Rust, with tricks to check several places at once.

(A Python `dict` does keep the order in which you put things in. It stores the entries in a list beside the table, and the table only holds their positions.)

### The worst case, and attacks

If all keys land in the same bucket, the table is a list, and each search is O(n). Somebody who knows the hash function can choose such keys **on purpose**. In 2011, it was shown that many web languages could be stopped with one single request, full of field names with the same hash.

So Python mixes a secret random number into the hash of every text. It changes with each start of the program:

```bash
python3 -c 'print(hash("Mira") == hash("Mira"))'
PYTHONHASHSEED=1 python3 -c 'print(hash("Mira") % 1000)'
PYTHONHASHSEED=2 python3 -c 'print(hash("Mira") % 1000)'
```

```text
True
43
729
```

Two rules follow. Never store `hash(x)` in a file or send it to another program: it is another number tomorrow. Take a function from `hashlib` for this. And for **numbers**, there is no secret: `hash(5)` is 5. On LeetCode, there are sometimes hidden tests that attack a hash table with chosen numbers.

### What can be a key?

The place is calculated from the key. If the key changes afterwards, it lies in the wrong place, and nobody finds it any more. So Python allows only keys that **cannot change**: numbers, texts, tuples of such things, `frozenset`.

```python title="keys.py"
visits = {}
visits[(3, 4)] = "row 3, column 4"
try:
    visits[[3, 4]] = "?"
except TypeError as error:
    print("TypeError:", error)
print(visits[(3, 4)])
```

```text
TypeError: cannot use 'list' as a dict key (unhashable type: 'list')
row 3, column 4
```

Turn a list into a key with `tuple(a)`, and a set with `frozenset(s)`. For your own classes, the rule is: **if two things are equal, their hashes must be equal.** The [Python page on the data model](/programming/python/14-data-model/) shows how. The other direction does not hold: equal hashes do not mean equal things.

### When a hash table is the wrong choice

- You need the **next larger** key, or all keys between two values. It has no order. Use sorted data or a tree (lessons 16 and 22).
- You need the **smallest** again and again: a heap (lesson 23).
- You search for words by their **beginning**: a trie (lesson 25).
- The keys are small numbers from 0 to n: a plain list is simpler, smaller and quicker. `count = [0] * 26` for letters is a hash table without a hash.

## Worked example

**Problem: Late shifts.** You have a list of log lines, each with a user and a server: `["ana db1", "ben web", "ana web", "ana db1"]`. Return the users who were on at least k **different** servers, sorted by name.

1. **Understand.** Per user, a number of different servers. "Different" is the important word.
2. **Example:** k = 2. ana was on db1 and web, that is 2. The second db1 does not count. ben was on 1. Answer: `["ana"]`.
3. **Edges:** no lines, k = 0 or 1, the same line many times.
4. **What would I like to know at once?** For the current line: which servers has this user seen already? So: a dictionary from user to a **set** of servers.
5. **Code:**

   ```python title="busy_users.py"
   from collections import defaultdict

   def busy_users(lines, k):
       servers = defaultdict(set)
       for line in lines:
           user, server = line.split()
           servers[user].add(server)
       return sorted(user for user, names in servers.items() if len(names) >= k)

   print(busy_users(["ana db1", "ben web", "ana web", "ana db1"], 2))
   ```

   ```text
   ['ana']
   ```

6. **The cost:** O(n) for the walk, and O(u log u) to sort the u names. Memory: at worst, each line is new, O(n).

The step to remember is number 4. **Choose the structure from the question, not from habit:** a count needs a number per key, "different" needs a set per key, "in which order" needs a list per key.

## For the second visit

### And nearly equal values?

> Are there two values that differ by at most `t`, at places that are at most `k` apart? `[1, 5, 9, 2]`, k = 3, t = 1: yes, 1 and 2. (On LeetCode: 220, Contains Duplicate III. Hard.)

A dictionary only finds equal keys. So make a key that is **nearly always equal for near values**: drawers with the width t + 1. For t = 3, the drawer 0 holds 0 to 3, drawer 1 holds 4 to 7, and so on.

```algo
title [1, 5, 9, 2] with t = 1: drawers with the width 2
array _ _ _ _ _
row drawer_holds: 0-1 2-3 4-5 6-7 8-9
step 1 goes into drawer 0. | set 0=1 | mark blue 0
step 5: drawer 2. The drawers beside it, 1 and 3, are empty. | set 2=5 | mark blue 2; gray 1,3
step 9: drawer 4. Its neighbour 3 is empty. | set 4=9 | mark blue 4; gray 3
step 2: drawer 1. On its left, in drawer 0, lies the 1. The difference is 1: a hit. | set 1=2 | mark green 0,1 | note yes
```

- **The same drawer:** the difference is at most t. A hit at once. That is why the width is t + 1, and one value per drawer is enough.
- **The drawer next to it:** perhaps. 3 and 4 are close, 0 and 7 are not. So compare.
- **Further away:** never.

```python title="near_and_close.py"
def near_and_close(nums, k, t):
    drawers = {}
    for i, x in enumerate(nums):
        d = x // (t + 1)
        if d in drawers:
            return True
        if d - 1 in drawers and x - drawers[d - 1] <= t:
            return True
        if d + 1 in drawers and drawers[d + 1] - x <= t:
            return True
        drawers[d] = x
        if i >= k:
            del drawers[nums[i - k] // (t + 1)]        # too far away from the next one
    return False

print(near_and_close([1, 5, 9, 2], 3, 1), near_and_close([1, 5, 9, 2], 2, 1), near_and_close([4, 4], 1, 0))
```

```text
True False True
```

O(n). `//` always rounds down in Python, so negative values work too. (In languages that round towards zero, -1 and 1 would both land in drawer 0.)

### What does removing each one save?

> Delete **all** occurrences of one single value, so that the sum of the rest is as large as possible. `[4, -3, 2, -3]`: delete the -3, and 6 is left.

Trying each value with a walk of its own costs O(n · number of values). Walk once instead, and add up in a dictionary, **for each value**, what its removal changes. Here: how much it contributes to the sum.

```python title="best_removal.py"
from collections import defaultdict

def best_removal(nums):
    share = defaultdict(int)
    for x in nums:
        share[x] += x                              # what this value contributes altogether
    return sum(nums) - min(share.values())

print(best_removal([4, -3, 2, -3]))
```

```text
6
```

### The same after renaming the letters

`abab` and `xyxy` are the same word, if letters may be renamed. Pattern 4 compares two such words. But to **group** thousands of them, you need a key. Forget which letter it is, and write down only **how far back the same letter stood last** (0 if never):

| Word | Distances |
| --- | --- |
| `abab` | 0 0 2 2 |
| `xyxy` | 0 0 2 2 |
| `xyyx` | 0 0 1 3 |

Equal rows of distances, same word after renaming. This key has a second advantage: it also works for a piece in the middle of a long text. Only one rule is added: a distance that reaches out of the piece counts as 0. So the methods for searching in texts ([lesson 40](/programming/dsa/40-string-search/)) can look for renamed words, too.

**And "equal except for one place"?** Put a joker in each place once: `hot` gives `*ot`, `h*t`, `ho*`. Two words with a common key differ at this place at most. (Equal words meet at every place, so take duplicates out first.)

## Demo lab

## Demo lab

1. Solve `pair_with_sum`, `first_single`, `group_mixed_names` and `same_pattern` with the judge, each from an empty file (`python3 judge.py new ...`).
2. In `pair_with_sum`, move the line `seen[price] = i` before the question. Which test fails? Explain it.
3. Take `MyDict` from this page. Remove the call of `_grow`, put in 20,000 entries, and measure the time. Then with `_grow`.
4. Replace `hash(key)` by `len(key)`, as with Lena's first coat rack. How long is the longest bucket for `guest 0` to `guest 999`?

<details>
<summary>Solutions</summary>

2. The example `[5, 5]` with target 10 fails: the first 5 finds itself, and the answer is `[0, 0]`, but two different positions were wanted. (`[5, 1]`, which has no pair, would also give `[0, 0]`.)
3. Without growing, there are 2,500 entries in each of the 8 buckets. Each `set` walks through one of them, so all together it is O(n²). It takes about a second in place of a few hundredths, and four times as long for twice as many entries.
4. All names have 7, 8 or 9 letters. So at most three buckets are used, and the longest holds 900 entries (`guest 100` to `guest 999`). A bad hash function turns the table into a list.

</details>

## Exercises

**Recall**

1. What are a hash function, a bucket, a collision and the load factor?
2. Why must the key itself be stored, and not only its hash?
3. Why can a list not be a key?

**Apply**

4. **Easy:** `same_letters(a, b)`: do two words consist of the same letters? Write it with a `Counter`, and with sorting. Compare the costs. (On LeetCode: 242, Valid Anagram.)
5. Return the most frequent value of a list. If several are equally frequent, return the one that **came first**.
6. How many pairs (i, j) with i < j have the same value? `[1, 1, 1, 2]` has 3. One walk, no loop in a loop. (On LeetCode: 1512, Number of Good Pairs.)

**Troubleshoot**

7. `count[x] += 1` raises a `KeyError`. Name three repairs.
8. A program changes a dictionary while it walks through it, and stops with `RuntimeError: dictionary changed size during iteration`. Why does Python forbid this? What do you do?
9. A cache stores results under `hash(url)` in a database. After each restart, nothing is found. Why?

**Design**

10. Files with the same content waste space. Design a program that finds them in a directory with a million files, without comparing each with each, and without reading each file completely.
11. You count visitors by IP address. After a week, the dictionary uses 30 GB. What are your options?
12. Explain to a colleague why "O(1) on average" can be a problem for a system in which every single request must be quick.

<details>
<summary>Solutions</summary>

1. A function from a key to a number; one place in the table; two keys with the same place; entries divided by places.
2. Different keys can have the same place, or even the same hash. Only the comparison of the keys tells them apart.
3. It can change. Then its hash would change, and it would lie in the wrong place.
4. `Counter(a) == Counter(b)`: O(n) time. `sorted(a) == sorted(b)`: O(n log n). For short words, both are fine.
5. ```python title="most_frequent.py"
   from collections import Counter

   def most_frequent(items):
       count = Counter(items)
       return max(items, key=lambda x: count[x])

   print(most_frequent([3, 1, 1, 3, 2]))
   ```

   ```text
   3
   ```

   `max` keeps the first of equal ones, and it walks through `items` in the order of the list.

6. Each value makes a pair with all equal ones before it:

   ```python title="equal_pairs.py"
   def equal_pairs(items):
       count, pairs = {}, 0
       for x in items:
           pairs += count.get(x, 0)
           count[x] = count.get(x, 0) + 1
       return pairs

   print(equal_pairs([1, 1, 1, 2]))
   ```

   ```text
   3
   ```

7. `count[x] = count.get(x, 0) + 1`, `defaultdict(int)`, or `Counter`.
8. A new key can make the table grow, and all entries move. The walk would skip some, or see them twice. Walk through a copy, `for k in list(d):`, or collect the changes and make them afterwards.
9. The hash of a text is different in each run of Python. Use the URL itself as the key, or `hashlib.sha256(url.encode()).hexdigest()`.
10. Group in steps, from cheap to expensive. First by size: files of different sizes cannot be equal. Then, within each group, by a hash of the first 4 KB. Only for what is still together, a hash of the whole content. At each step, most files drop out.
11. Count per hour and write the finished hours to disk; keep only the most frequent; store the addresses as numbers in place of texts; or count approximately (HyperLogLog and count-min sketch, lesson 43).
12. The one insertion that makes the table grow moves all entries. With 50 million entries, this one request takes seconds. Ways out: choose the size beforehand, or a table that moves a few entries with each step (Redis does this).

</details>

## Break-fix scenario

Time limit: 15 minutes. This function should group words with the same letters. It is quick, and wrong:

```python title="broken.py"
def group_mixed_names(words):
    groups = {}
    for word in words:
        key = "".join(set(word))
        if key not in groups:
            groups[key] = []
        else:
            groups[key].append(word)
    return list(groups.values())
```

Test it with `python3 judge.py group_mixed_names broken/06.py`. There are **three** mistakes. The third one does not fail every time. Why is that worse?

<details>
<summary>Solution</summary>

1. For a new key, an empty list is created, but the word is not put in. The first word of each group is lost. Remove the `else`, so that `append` always runs.
2. A set forgets how often a letter occurs. `ab` and `aab` get the same key. Use `sorted(word)`.
3. A set has no fixed order, so `"".join(set(word))` can give `aet` for one word and `tea` for another. For texts, it depends on the random hash of this run. So the program works on some days, and on others it does not. Mistakes that come and go are the most expensive ones. `sorted` repairs this, too.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a hash function do?
- It sorts the keys
+ It turns a key into a number, always the same for the same key
- It encrypts the value
! The number says where to look.

? Two different keys get the same bucket. What is this called? Type one word.
~ collision
~ a collision
! Both are stored, and the comparison of the keys tells them apart.

? What is the cost of a search in a hash table in the worst case?
- O(1)
- O(log n)
+ O(n)
! If all keys share one bucket. On average, it is O(1).

? `pair_with_sum`: you stand on 290, and the target is 710. For which value do you ask? Type the number.
= 420
! 710 - 290.

? Why does `pair_with_sum` ask first, and store the value afterwards?
+ Otherwise a value could be paired with itself
- It is quicker
- The dictionary would be too large
! 5 + 5 = 10 is allowed only with two different fives.

? You want to group words that rhyme on the last three letters. What is the key?
- The word
- The length of the word
+ `word[-3:]`
! The key is what all members of the group have in common.

? Which one can be a key in a Python dictionary?
- `[1, 2]`
+ `(1, 2)`
- `{1, 2}`
! A tuple cannot change.

? Why must a hash table grow?
+ Otherwise the buckets get full, and each search walks through many entries
- Python wants it
- To sort the keys
! The load factor is kept below a limit.

? You need the smallest key that is larger than x. What about a hash table?
- It is ideal
+ It cannot help, it has no order
- It needs O(log n)
! Take sorted data or a tree.

? You count the letters a to z only. What is the simplest table?
+ A list with 26 zeros
- A dictionary of sets
- A sorted list of letters
! Position = `ord(letter) - ord("a")`.
```

## Common mistakes

- **`if x in d.values()`.** This searches through all values, O(n). Only keys are quick.
- **`list(set(items))` when the order matters.** `list(dict.fromkeys(items))` removes duplicates and keeps the order.
- **A key that joins texts:** `"ab" + "c"` and `"a" + "bc"` are the same. Use a tuple.
- **Decimal numbers as keys.** `0.1 + 0.2` is not `0.3`. Use whole cents.
- **Forgetting the memory.** A dictionary needs many times the memory of a list with the same values.

## In production

- **Databases:** a hash join puts the smaller table into a hash table, and walks once through the larger one. It is `shared_customers` from lesson 02.
- **Load balancers** choose a server with `hash(client) % servers`. When one server fails, nearly everybody moves to another one. Lesson 43 shows how consistent hashing prevents this.
- **Networks:** switches find the port of a MAC address in such a table, as in the [lesson on Ethernet](/networking/06-ethernet-and-arp/).
- **Redis and Memcached** are large hash tables that you talk to over the network.
- **Passwords** are stored with a very **slow** hash function, and downloads are checked with SHA-256. They are relatives of the hash functions here, with other goals.

## The same idea in other languages

- **[Python](/programming/python/07-dictionaries-and-sets/):** `dict` and `set`, in the order of insertion.
- **[Go](/programming/go/06-maps/):** `map`, in a random order on purpose. A missing key gives the zero value.
- **[Rust](/programming/rust/16-collections/):** `HashMap`. `entry(key).or_insert(0)` is what `setdefault` is here.
- **Java:** `HashMap`. If a bucket gets very full, Java turns it into a tree, so that the worst case is O(log n).

## Oral questions

1. *How does a hash table work?* Strong answer: hash, bucket, comparison of the key, collisions, load factor and growing. ([How it works inside](#how-it-works-inside))
2. *Solve Two Sum and explain why one walk is enough.* Strong answer: ask for the partner among those before me; each pair is found at its second member. ([The most famous problem](#the-most-famous-problem-of-all))
3. *What makes a good key for a group?* Strong answer: equal for all members, different for all others, cannot change, cheap to calculate. ([Pattern 2](#pattern-2-group-by-a-key))
4. *How can somebody attack a service through its hash tables?* Strong answer: many keys for one bucket, O(n) each, secret random start value as protection. ([The worst case](#the-worst-case-and-attacks))
5. *When do you prefer a sorted list or a tree?* Strong answer: order, ranges, neighbours, guaranteed times. ([When it is the wrong choice](#when-a-hash-table-is-the-wrong-choice))

## Cheat sheet

| Pattern | Code |
| --- | --- |
| Seen before | `if x in seen: ...`, then `seen.add(x)` |
| Partner | `if target - x in seen:`, then `seen[x] = i` |
| Count | `Counter(items)`, or `d[x] = d.get(x, 0) + 1` |
| Group | `defaultdict(list)`, `groups[key(x)].append(x)` |
| Last position | `last[x] = i` |
| Note if new, then compare | `d.setdefault(k, v) == v` |
| Remove duplicates, keep the order | `list(dict.fromkeys(items))` |
| List or set as a key | `tuple(a)`, `frozenset(s)` |
| Cost | O(1) on average, O(n) at worst, O(n) memory |

## Primary sources

- [Python FAQ: how are dictionaries implemented?](https://docs.python.org/3/faq/design.html#how-are-dictionaries-implemented-in-cpython)
- [Python: `object.__hash__` and hash randomization](https://docs.python.org/3/reference/datamodel.html#object.__hash__)
- [Python: `collections`](https://docs.python.org/3/library/collections.html)

```next
You find partners, count, group and remember, each in one step, and you know what happens inside.
Mira's coat hangs beside Lena's on hook 4, and each of them finds her own at the first look. On the new napkin stands one word: **RACECAR**. Under it: "Read it from both sides. Now do it for a word with a million letters, without a copy."
/programming/dsa/07-strings/ | Texts
```
