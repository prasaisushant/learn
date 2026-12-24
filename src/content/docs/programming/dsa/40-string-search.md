---
title: Searching in texts
description: KMP and what a text knows about itself, the Z function, and rolling hashes. Never go back in the text.
sidebar:
  label: Searching in texts
  order: 40
---

*Tested with Python 3.14.6. Time: about 135 minutes with the lab.*

```story
Lena covers the novel with one hand, and looks only at the pattern on the napkin: ABABC.
"I have found ABAB, and now an A comes instead of the C. Then I do not have to begin anew. The last two letters were AB. And my pattern begins with AB. So I am already at the third letter."
"You have not even looked at the novel for this," says Mira.
"No. The pattern alone told me."
```

```guess
? A text has 100,000 letters, the pattern 50,000. How many comparisons does a clever search need at most?
- 5 billion
- 50 million
+ About 200,000
! It never goes back in the text. It learns from the pattern beforehand how far it may jump. For this, it needs only O(n + m) steps, whatever the text looks like.
```

## The basics first

### The simple way

> Where does the pattern begin for the first time in the text? (On LeetCode: 28, Find the Index of the First Occurrence in a String. Easy.)

Place the pattern at each position, and compare letter by letter:

```python title="find_text_slow.py"
def find_text(text, pattern):
    for start in range(len(text) - len(pattern) + 1):
        k = 0
        while k < len(pattern) and text[start + k] == pattern[k]:
            k += 1
        if k == len(pattern):
            return start
    return -1

print(find_text("teatime", "time"))
```

```text
3
```

In normal texts, this is quick, since usually the first letter is already wrong. It gets bad with repetitions: the text `aaaa...ab` and the pattern `aaa...b`. There it compares nearly the whole pattern at each position: O(n · m).

### Remember what is already known

The text is ABABABC, and the pattern ABABC. After four fitting letters, an A comes instead of the C:

```algo
title Text ABABABC, pattern ABABC
grid A B A B A B C / A B A B C _ _
cols 0 1 2 3 4 5 6
names text pattern
step Four letters fit. The fifth does not: A instead of C. | mark green 0:0-0:3,1:0-1:3; red 0:4,1:4
step What do I know? The last four letters of the text were ABAB. Their end "AB" is also the beginning of the pattern. | mark blue 0:2,0:3,1:0,1:1
step So push the pattern so far that this beginning lies upon this end. Two letters fit already, without comparing them. | set 1:0=_ 1:1=_ 1:2=A 1:3=B 1:4=A 1:5=B 1:6=C | mark blue 0:2,0:3,1:2,1:3
step Go on at the same place in the text: A fits, B fits, C fits. Found at 2. | mark blue 0:2,0:3,1:2,1:3; green 0:4-0:6,1:4-1:6 | note never went back in the text
```

The question is always: **how long is the longest beginning of the pattern that is also the end of what I have just read?** This depends only on the pattern. So it can be calculated beforehand, once for each length. This table is the heart of the method, and it is called the **prefix function**, or "failure table":

| Read so far | A | AB | ABA | ABAB | ABABC |
| --- | --- | --- | --- | --- | --- |
| Longest beginning that is also the end (but not everything) | 0 | 0 | 1 (A) | 2 (AB) | 0 |

:::tip[First visit?]
Understand the picture and this small table. In the interview, the simple way is enough for problem 28, together with the sentence: "KMP does this in O(n + m), by remembering which beginning of the pattern is already known." Everything else on this page is for the second visit.
:::

## Why this matters

`grep` goes through gigabytes of logs. A virus scanner compares each file with millions of patterns. `rsync` finds the parts of a file that are the same on both sides, and transmits only the rest. A backup program recognises that a block already exists, even if it has moved by three bytes.

All of these use one of the three ideas on this page: **do not compare again what is already known**, **a number instead of a text**, **slide this number along**.

## Objectives

After this page you can:

- explain why the simple search can be slow, and when it is good enough
- calculate the prefix function by hand and with a program
- search with KMP in O(n + m)
- use the same table for repetitions and mirror texts
- explain rolling hashes, and find repeated parts with them
- say what real programs such as `grep` do

## Prerequisites

- [Strings](/programming/dsa/07-strings/)
- [Sliding window](/programming/dsa/09-sliding-window/)
- [Hash tables](/programming/dsa/06-hash-tables/)
- [Binary search](/programming/dsa/16-binary-search/), for the worked example

## Mental model

```mermaid
flowchart TB
  A["search in texts"] --> B{"What for?"}
  B --> C["one pattern: KMP, or simply find()"]
  B --> D["many patterns, or words with a common beginning: trie"]
  B --> E["repeated parts, equal blocks: rolling hash"]
  B --> F["does the text consist of repetitions, mirror: prefix function"]
```

You are reading a phone number aloud to someone, and they say "stop, wrong". You do not begin at the first digit again. Both of you know up to where everything was right, and which part of it can still be used.

**How you recognise it:** "occurs in", "repeated", "is the beginning also the end", "longest part that occurs twice". And limits above 10,000, otherwise the simple way is enough.

## In depth

### The prefix function

`table[i]`: how long is the longest beginning that is also the end of `pattern[:i + 1]` (but not the whole piece)?

The trick for calculating it: you search for the pattern **in itself**. If I know that the last value was k, then I look at whether the next letter also fits: `pattern[k] == pattern[i]`. If yes, k + 1. If not, take the next shorter beginning that is also an end: this is `table[k - 1]`. And ask again.

```python title="prefix_table.py"
def prefix_table(pattern):
    table = [0] * len(pattern)
    k = 0                                       # so many letters fit at the moment
    for i in range(1, len(pattern)):
        while k and pattern[k] != pattern[i]:
            k = table[k - 1]                    # the next shorter possibility
        if pattern[k] == pattern[i]:
            k += 1
        table[i] = k
    return table

for word in ("ABABC", "aaaa", "aabaaac"):
    print(word, prefix_table(word))
```

```text
ABABC [0, 0, 1, 2, 0]
aaaa [0, 1, 2, 3]
aabaaac [0, 1, 0, 1, 2, 2, 0]
```

Follow `aabaaac` at place 5 (the last of the three a's): before it, k = 2 ("aa" fits). The next letter should be `b`, but it is `a`. So k = table[1] = 1: "a" fits. Now `pattern[1]` is `a`: it fits, k = 2. **It is not back to 0, but to the next best possibility.**

Why O(m), although there is a `while` in the `for`? k grows by at most 1 per round. So it cannot become smaller more often than it grew. This is the same argument as with the monotonic stack (lesson 14).

### Searching with KMP

Knuth, Morris and Pratt (1977): go through the text with exactly the same loop:

```python title="find_text.py"
def find_text(text, pattern):
    table = [0] * len(pattern)
    k = 0
    for i in range(1, len(pattern)):
        while k and pattern[k] != pattern[i]:
            k = table[k - 1]
        if pattern[k] == pattern[i]:
            k += 1
        table[i] = k

    k = 0
    for i, letter in enumerate(text):
        while k and pattern[k] != letter:
            k = table[k - 1]
        if pattern[k] == letter:
            k += 1
        if k == len(pattern):
            return i - k + 1
    return -1

print(find_text("ABABABC", "ABABC"), find_text("teatime", "time"), find_text("ab", "abc"))
```

```text
2 3 -1
```

`i` never goes back. So KMP also works for a stream that you can only read once, for example from the network.

**All places, also overlapping:** after a find, do not begin again, but go on with `k = table[k - 1]`. There is an elegant trick for this: write the pattern, a separator that occurs nowhere (`"\0"` is the character with the number 0, which normal texts do not contain), and the text one after the other, and calculate **one** table for it. Wherever `len(pattern)` stands, there was a find:

```python title="all_places.py"
def all_places(text, pattern):
    joined = pattern + "\0" + text
    table = [0] * len(joined)
    k = 0
    for i in range(1, len(joined)):
        while k and joined[k] != joined[i]:
            k = table[k - 1]
        if joined[k] == joined[i]:
            k += 1
        table[i] = k
    m = len(pattern)
    return [i - 2 * m for i in range(2 * m, len(joined)) if table[i] == m]

print(all_places("aaaa", "aa"), all_places("abcabc", "bc"))
```

```text
[0, 1, 2] [1, 4]
```

A find that ends at i in the joined text begins at `i - m + 1`. Subtract the pattern and the separator (m + 1), and you get `i - 2 * m`.

### What a text tells about itself

> Does the text consist of one shorter text, written several times? "abcabcabc": yes. (On LeetCode: 459, Repeated Substring Pattern. Easy.)

Let k be the last value of the table. Then the first k letters are equal to the last k. So the text is equal to itself, **pushed by n - k**:

```algo
title "abcabcabc" and the same text, pushed by 3
grid a b c a b c a b c _ _ _ / _ _ _ a b c a b c a b c
cols 0 1 2 3 4 5 6 7 8 _ _ _
names text pushed
step The last value of the table is 6. So the last 6 letters are equal to the first 6. | mark green 0:3-0:8,1:3-1:8
step Look at the first piece of the pushed text. It lies under the second piece of the text, so these two are equal. | mark blue 1:3-1:5; green 0:3-0:5
step But the pushed text is the same text. So its first piece is "abc" from the beginning. First piece = second piece. | mark blue 0:0-0:2,1:3-1:5; green 0:3-0:5
step In the same way, second piece = third piece. The chain reaches the end exactly, because 3 divides 9. | mark blue 0:0-0:2; green 0:3-0:5; orange 0:6-0:8 | note abc, three times
step Now "ababa": k is 3, so the shift is 2. Again each piece is equal to the next one, but the last piece is cut off: 5 is not divisible by 2. | grid a b a b a _ _ / _ _ a b a b a | mark blue 0:0,0:1; green 0:2,0:3; red 0:4 | note no repetition of whole pieces
```

So if n - k divides the length evenly, it is a repetition:

```python title="is_repeated.py"
from solutions.prefix_table import prefix_table

def is_repeated(text):
    k = prefix_table(text)[-1]
    return k > 0 and len(text) % (len(text) - k) == 0

print(is_repeated("abcabcabc"), is_repeated("aba"))
```

```text
True False
```

For "abcabcabc", k = 6, the shift is 3, and 9 % 3 = 0. A famous one-liner for the same thing: `text in (text + text)[1:-1]`. Write the text twice, and it occurs at the beginning and in the middle, always. Cutting off the first and the last letter destroys exactly these two. If it is **still** to be found, then the text is equal to itself when pushed by less than its whole length and wrapped round, and only repetitions can do that.

**Is b a rotation of a?** "erbecoffe" cut and joined differently (LeetCode 796). All rotations of a are contained in `a + a`. So: `len(a) == len(b) and b in a + a`. The first half is the trap: without it, "ab" would be a "rotation" of "abcabc".

> You may only add letters in front. What is the shortest mirror text? "abcd" → "dcbabcd". (On LeetCode: 214, Shortest Palindrome. Hard.)

The question is: how long is the longest **beginning** that is already a mirror text? The rest must be put in front, turned round. A beginning is a mirror text if it is also the end of the text turned round. Beginning = end: that is the prefix function of `text + separator + text turned round`. For "aacecaaa":

```algo
title Which beginning of the text is also the end of its mirror?
grid a a c e c a a a / a a a c e c a a
names text turned
step The text, and below it the text turned round. | mark blue 0:0-0:7
step The last 7 letters of the turned text are equal to the first 7 of the text. So the table ends with 7. | mark green 0:0-0:6,1:1-1:7
step Read these 7 forwards and backwards: "aacecaa". A mirror text. | mark green 0:0-0:6
step Only one letter is left over at the end. Turn the rest round, and put it in front. | mark green 0:0-0:6; orange 0:7 | note a + aacecaaa
```

In the program, `text[k:]` is this rest, and `[::-1]` turns it round:

```python title="mirror_in_front.py"
from solutions.prefix_table import prefix_table

def mirror_in_front(text):
    k = prefix_table(text + "\0" + text[::-1])[-1]
    return text[k:][::-1] + text

print(mirror_in_front("aacecaaa"), mirror_in_front("abcd"))
```

```text
aaacecaaa dcbabcd
```

### The Z function

A close relative, which some people find easier: `z[i]` says how many letters from place i on are equal to the beginning of the text. For "aabaab": 0, 1, 0, 3, 1, 0. (Place 0 would be the whole text, and is set to 0.)

Calculated the simple way, this is O(n²). The saving is again: do not compare what you already know. Remember the piece `[left, right)` that fits the beginning and reaches furthest to the right. Inside it, the letters are a copy of the beginning, so the answer was already calculated there:

```algo
title z for "aabaab"
array a a b a a b
names _
step At place 3, compare letter by letter: a, a, b fit. z[3] = 3. The known piece now reaches from 3 up to the end. | at i=3 | mark blue 0-2; green 3-5 | row z: _ 1 0 3 _ _
step Place 4 lies inside the known piece. It is the copy of place 4 - 3 = 1. | at i=4 | mark orange 1,4; green 3,5 | row z: _ 1 0 3 _ _
step So take over z[1] = 1. The first letter need not be compared again. Only the next one is tried: a against b, no. | at i=4 | mark orange 1,4 | row z: _ 1 0 3 1 _
step Place 5 is the copy of place 2, and z[2] = 0. | at i=5 | mark orange 2,5 | row z: _ 1 0 3 1 0 | note each letter is compared successfully only once
```

```python title="z_table.py"
def z_table(text):
    z = [0] * len(text)
    left = right = 0                                  # text[left:right] fits the beginning
    for i in range(1, len(text)):
        if i < right:
            z[i] = min(right - i, z[i - left])        # copy, but not beyond the known piece
        while i + z[i] < len(text) and text[z[i]] == text[i + z[i]]:
            z[i] += 1
        if i + z[i] > right:
            left, right = i, i + z[i]
    return z

print(z_table("aabaab"), z_table("aaaa"))
print([i - 3 for i, k in enumerate(z_table("bc" + "\0" + "abcabc")) if k == 2])
```

```text
[0, 1, 0, 3, 1, 0] [0, 3, 2, 1]
[1, 4]
```

It is O(n), because each successful comparison pushes `right` further, and there is at most one unsuccessful comparison per place. The last line searches: with `pattern + "\0" + text`, each place with `z[i] == len(pattern)` is a find. One of the two methods is enough. If you know the prefix function, you can solve everything on this page.

### A number instead of a text: rolling hash

Comparing two texts with 1,000 letters takes 1,000 steps. Comparing two numbers takes one. So calculate a number (a hash) from each piece. This only helps if the next piece gets its number **without** going through all its letters.

Take the letters as digits of a number. With decimal digits, and pieces of length 3 in `31415`:

```algo
title The window slides: 314, 141, 415
array 3 1 4 1 5
step 314. | mark blue 0-2 | row number: 314
step Take away the first digit: 314 - 300 = 14. Push to the left: 140. Add the new one: 141. | mark gray 0; blue 1-3; orange 3 | row number: 141
step 141 - 100 = 41. Then 410. Then 415. | mark gray 0,1; blue 2-4; orange 4 | row number: 415 | note three calculations per step, however long the window is
```

For real letters, take a large base (instead of the 10) and the remainder modulo a large prime, so that the numbers stay small. This is the method of Rabin and Karp. In the program below, the three calculations stand in one line:

| By hand | In the program |
| --- | --- |
| Take away the first digit: 314 - 3 · 100 | `number - letters[i - length] * first` |
| Push to the left: · 10 | `* base` |
| Add the new one: + 1 | `+ letters[i]` |
| Keep the number small | `% p` |

`first` is what the first digit is worth: 100 with three decimal digits, otherwise `base ** (length - 1)`. The bracket can become negative because of the remainders. That does no harm: in Python, `%` with a positive number on the right always gives a result from 0 to p - 1. (In C, Java and Go you would have to add p.)

**Equal texts have equal numbers. But not the other way round:** different texts can have the same number by chance. So compare the letters themselves after a find, or use a number space so large that it practically never happens. If strangers may choose the texts, take a random base. Otherwise somebody can construct collisions.

**Cost** of the search: O(n + m) on average, because a false alarm is rare. In the worst case O(n · m): if there are very many finds, for example "aaa" in "aaaaaaaa", and each one is compared letter by letter.

## Worked example

**Problem: The longest part that occurs twice.** For "banana", it is "ana", so 3. (On LeetCode: 1044, Longest Duplicate Substring. Hard.)

1. **Simple:** all parts into a set: n² parts with up to n letters each. For 5,000 letters, 12 million parts: too much memory and time.
2. **An observation:** if a part of length 3 occurs twice, then also one of length 2 (just leave out the last letter). So "is there one of length L?" is first yes, and from some point on no. This calls for **binary search over the answer** (lesson 17).
3. **For a fixed length L:** a window of length L slides over the text, and its number goes into a set. If it is already there: found (probably).
4. **Base and modulus:** a prime with 61 bits, `2**61 - 1`, and a random base. With a few thousand windows, a chance collision is then practically impossible.

```python title="longest_twice.py"
import random

def longest_twice(text):
    p = 2 ** 61 - 1
    base = random.randrange(256, p)
    letters = [ord(c) for c in text]

    def exists(length):
        first = pow(base, length - 1, p)          # what the first digit is worth
        number = 0
        for x in letters[:length]:
            number = (number * base + x) % p
        seen = {number}
        for i in range(length, len(letters)):
            number = ((number - letters[i - length] * first) * base + letters[i]) % p
            if number in seen:
                return True
            seen.add(number)
        return False

    low, high = 0, len(text)
    while high - low > 1:
        middle = (low + high) // 2
        if exists(middle):
            low = middle
        else:
            high = middle
    return low

print(longest_twice("banana"), longest_twice("abcd"), longest_twice("aaaa"))
```

```text
3 0 3
```

5. **Cost:** O(n log n). Say aloud that the answer is right only "with a probability that borders on certainty", and how you would make it certain: compare the letters after each find.
6. **An alternative** without chance is the suffix array from [All endings in order](#all-endings-in-order-the-suffix-array): the answer is the largest number of letters that two neighbours have in common.

## For the second visit

**The smallest rotation of a long text.** "cabab" can be cut and joined in five ways. Which one comes first in the dictionary? Trying all costs O(n²). Keep two candidates i and j, and compare them letter by letter. If k letters are equal, and then the letter of i is larger, then i has lost. And not only i: also i + 1, i + 2, up to i + k, because each of these loses in the same way against j + 1, j + 2, and so on. So i jumps by k + 1 at once. Every comparison is paid for by a jump: O(n).

```python title="smallest_turn.py"
def smallest_turn(text):
    n, i, j, k = len(text), 0, 1, 0
    while i < n and j < n and k < n:
        a, b = text[(i + k) % n], text[(j + k) % n]
        if a == b:
            k += 1
            continue
        if a > b:
            i += k + 1
        else:
            j += k + 1
        if i == j:                       # two different candidates are needed
            j += 1
        k = 0
    start = min(i, j)
    return text[start:] + text[:start]

print(smallest_turn("cabab"), smallest_turn("bbabb"), smallest_turn("aaaa"))
```

```text
ababc abbbb aaaa
```

(Relatives on LeetCode: 899 with k = 1, and 1163.)

**Does the beginning also occur in the middle?** Another way to read the prefix table: the beginning of length k stands at the end **and** somewhere inside exactly if an earlier entry of the table is at least k. This answers the question "how long is the longest piece that is the beginning, the end, and also in the middle?"

### Can a word cover the whole text?

Think of a stamp whose prints may overlap. What is the shortest stamp for "ababaaba"?

```algo
title The stamp "aba" prints ababaaba
grid a b a b a a b a / a b a _ _ _ _ _ / _ _ a b a _ _ _ / _ _ _ _ _ a b a
cols 0 1 2 3 4 5 6 7
names text print_1 print_2 print_3
step The first print begins at place 0 and reaches up to place 2. | mark green 1:0-1:2
step The next one may overlap, but it must not leave a hole. It begins at 2. | mark green 1:0-1:2; blue 2:2-2:4
step It reached up to place 4. The third one begins at 5, directly behind it. No hole. | mark green 1:0-1:2; blue 2:2-2:4; orange 3:5-3:7 | note from one beginning to the next: at most 3, the length of the stamp
```

**Which stamps come into question?** The first print stands at the beginning, the last one at the end. So the stamp must be a beginning that is also the end. The prefix table gives you all of these: the last entry is the longest one, and `table[k - 1]` always leads to the next shorter one. Here: 3 ("aba"), then `table[2]` = 1 ("a"), then 0. And the whole text itself is always possible.

**Does one stamp cover everything?** Go through its places in the text. Each print must begin at the latest where the one before it ended:

```python title="shortest_stamp.py"
from solutions.prefix_table import prefix_table

def covers(stamp, text):
    reached, place = 0, 0                          # everything in front of `reached` is printed
    while place != -1 and place <= reached:
        reached = place + len(stamp)
        place = text.find(stamp, place + 1)        # the next place, or -1
    return reached == len(text)

def shortest_stamp(text):
    table = prefix_table(text)
    lengths, k = [len(text)], table[-1]
    while k:
        lengths.append(k)
        k = table[k - 1]
    for length in reversed(lengths):               # the shortest one first
        if covers(text[:length], text):
            return text[:length]

print(shortest_stamp("ababaaba"), shortest_stamp("abcabc"), shortest_stamp("abcd"))
```

```text
aba abc abcd
```

If there are very many candidates, one more observation saves time: if a stamp fails, you can skip every candidate that is at most twice as long. The failed stamp is both the beginning and the end of such a longer one, so it covers it. If the longer one covered the text, the failed one would, too.

### All endings in order: the suffix array

Sort all endings of a text alphabetically, and write down where each one begins. For "banana":

| Rank | Begins at | Ending | Letters in common with the one above |
| --- | --- | --- | --- |
| 0 | 5 | a | 0 |
| 1 | 3 | ana | 1 |
| 2 | 1 | anana | 3 |
| 3 | 0 | banana | 0 |
| 4 | 4 | na | 0 |
| 5 | 2 | nana | 2 |

What is it good for?

- **Every piece of a text is the beginning of an ending.** Endings that begin with "an" stand side by side. So two binary searches find **all** places of a word, and how often it occurs: O(m · log n), without reading the text again.
- **The longest piece that occurs twice** is the largest number in the last column: "ana".
- **How many different pieces are there?** Each ending brings as many beginnings as it has letters. Those that the ending above already had are not new. So: n(n + 1)/2 minus the sum of the last column. 21 - 6 = 15.

Sorting the endings directly compares long texts again and again. The trick is **doubling**: first sort by 1 letter, then by 2, 4, 8. For the first 2k letters, you need no letters any more, only two **ranks** that you already know: that of the first k, and that of the k after them.

For "banana", the ranks look like this. In each round, the key of place i is the pair (its own rank, the rank k places further):

| Sorted by | b (0) | a (1) | n (2) | a (3) | n (4) | a (5) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 letter | 1 | 0 | 2 | 0 | 2 | 0 |
| 2 letters | 2 | 1 | 3 | 1 | 3 | 0 |
| 4 letters | 3 | 2 | 5 | 1 | 4 | 0 |

Look at the places 1 and 3. After two letters, both are "an", rank 1. For four letters, compare the ranks **two places further**: place 3 has a 1 there, place 5 a 0. So 3 comes before 1 ("ana" before "anan"). All ranks are different now: finished.

**The last column of the table above** ("in common with the one above") is calculated by the second function, from the longest ending to the shortest. "anana" has 3 letters in common with its neighbour "ana". Now take the first letter away from both: "nana" and "na". They still have 2 in common, and "na" also stands somewhere above "nana". The direct neighbour above "nana" lies between the two, or is "na" itself, so it has **at least** 2 letters in common. That is why the comparison may go on from `h - 1`, and does not begin at 0 again. (These two programs are for looking up. The idea is what you need to know.)

```python title="suffix_array.py"
def suffix_array(text):
    n = len(text)
    rank = [ord(c) for c in text]
    order, k = list(range(n)), 1
    while n > 1:
        key = lambda i: (rank[i], rank[i + k] if i + k < n else -1)
        order.sort(key=key)
        new = [0] * n
        for a, b in zip(order, order[1:]):
            new[b] = new[a] + (key(a) != key(b))        # the same key, the same rank
        rank = new
        if rank[order[-1]] == n - 1:                    # all different: finished
            break
        k *= 2
    return order

def common_with_above(text, order):
    n, place = len(text), {start: r for r, start in enumerate(order)}
    common, h = [0] * n, 0
    for i in range(n):                                  # endings from the longest to the shortest
        if place[i] == 0:
            h = 0
            continue
        j = order[place[i] - 1]
        while i + h < n and j + h < n and text[i + h] == text[j + h]:
            h += 1
        common[place[i]] = h
        h = max(0, h - 1)                               # one letter less in front: at least h - 1 in common
    return common

order = suffix_array("banana")
common = common_with_above("banana", order)
print(order, common, 6 * 7 // 2 - sum(common))
```

```text
[5, 3, 1, 0, 4, 2] [0, 1, 3, 0, 0, 2] 15
```

O(n log² n) for the order, O(n) for the common letters. In an interview, the table and the three uses are enough.

### Many words at once

> Which of these words occur in the text, and where? With 10,000 words, and the text read only once.

Put the words into a [trie](/programming/dsa/25-tries/) (lesson 25), and give each node a link like in the prefix table: **if it does not go on here, which shorter beginning have I also just read?** This is the method of Aho and Corasick (1975). With the words `he`, `she` and `hers`, and the text "shers":

```algo
title Text "shers": the words he, she, hers
node r 5,1 "."
node h 28,0 "h"
node e 50,0 "he"
node q 72,0 "her"
node u 95,0 "hers"
node s 28,2 "s"
node t 50,2 "sh"
node v 72,2 "she"
link r>h
link h>e
link e>q
link q>u
link r>s
link s>t
link t>v
step Read s, h, e: at the end of the word "she". | mark blue s,t; green v | row found: she
step Whoever has just read "she" has also just read "he". The fallback link knows this. "he" is a word too: found. | link v>e | mark green v,e | edge orange v>e | row found: she he
step The next letter is r. "she" has no way on with r. Go over the link to "he": there it goes on. | mark blue e; orange q | row found: she he
step The s completes "hers". The text was never read twice. | mark green u | row found: she he hers
```

**How do you find the links?** Level by level, with a BFS (lesson 26), so that the links of all shorter beginnings are already known. For the child of a node with the letter c: go to the link of the **parent**. Does it go on there with c? Then this is the link of the child. If not, take the link of that node, and ask again, up to the root. An example: "sh" is the child of "s" with the letter h. The link of "s" is the root. From the root it goes on with h: so the link of "sh" is "h". Then "she": the link of its parent "sh" is "h", and from there it goes on with e: "he".

One more kind of link is needed. After reading "she", also "he" must be reported, and perhaps an even shorter word. Walking along all links at each letter could be slow. So each node remembers `also`: the next node on its chain that **is a word**.

```python title="words_in_text.py"
from collections import deque

def words_in_text(text, words):
    ways, link, also, word_at = [{}], [0], [0], [None]        # node 0 is the root
    for word in words:                                         # 1. the trie
        node = 0
        for c in word:
            if c not in ways[node]:
                ways[node][c] = len(ways)
                ways.append({})
                link.append(0)
                also.append(0)
                word_at.append(None)
            node = ways[node][c]
        word_at[node] = word

    def go(node, c):                                           # one step, over the links if necessary
        while node and c not in ways[node]:
            node = link[node]
        return ways[node].get(c, 0)

    queue = deque(ways[0].values())                            # 2. the links, level by level
    while queue:
        node = queue.popleft()
        near = link[node]
        also[node] = near if word_at[near] else also[near]
        for c, child in ways[node].items():
            link[child] = go(near, c)
            queue.append(child)

    found, node = [], 0                                        # 3. read the text once
    for i, c in enumerate(text):
        node = go(node, c)
        hit = node if word_at[node] else also[node]
        while hit:
            found.append((i - len(word_at[hit]) + 1, word_at[hit]))
            hit = also[hit]
    return found

print(words_in_text("shers", ["he", "she", "hers"]))
```

```text
[(0, 'she'), (1, 'he'), (1, 'hers')]
```

Building costs the total length of all words. The search costs O(length of the text + number of finds), however many words there are. Virus scanners and filters for log files work like this.

### The table as a state

> How many texts of length n do **not** contain the word `aab`? (Relative: LeetCode 1397. Hard.)

Build the text letter by letter, as in digit DP (lesson 37). What must be remembered? Only **how many letters of the word have just been matched**: the number k from KMP. For each k and each next letter, one line of KMP says what the new k is:

| k: just matched | next letter a | next letter b | any other letter |
| --- | --- | --- | --- |
| 0: nothing | 1 | 0 | 0 |
| 1: a | 2 | 0 | 0 |
| 2: aa | 2 | 3: forbidden | 0 |

The field with "aa" and another a is the interesting one. "aaa" is not a beginning of the word, but its last two letters are. So k stays 2, and does not fall to 0. This is exactly what the prefix table is for.

So count, for each k, how many texts end in this situation. After each letter, all numbers move along the table:

```python title="texts_without.py"
from solutions.prefix_table import prefix_table

def texts_without(word, n, letters):
    table = prefix_table(word)

    def step(k, c):                                  # one letter further, as in KMP
        while k and word[k] != c:
            k = table[k - 1]
        return k + 1 if word[k] == c else 0

    count = [1] + [0] * (len(word) - 1)              # the empty text: nothing matched
    for _ in range(n):
        new = [0] * len(word)
        for k, ways in enumerate(count):
            for c in letters:
                further = step(k, c)
                if further < len(word):              # the whole word would be forbidden
                    new[further] += ways
        count = new
    return sum(count)

print(texts_without("aab", 3, "abc"), texts_without("aab", 4, "abc"))
```

```text
26 75
```

3 letters: 27 texts, minus "aab" itself. 4 letters: 81, minus 3 (aab at the front) and 3 (at the back).

## Demo lab

1. Calculate the prefix function of "abacabad" and "aabaab" by hand. Then check it with `prefix_table`.
2. Solve `prefix_table`, `find_text` and `is_repeated` with the judge.
3. Compare the time of the slow search, KMP, and Python's `find`, once for a normal text, and once for `"a" * 20_000 + "b"`, with the pattern `"a" * 2_000 + "b"`.

<details>
<summary>What you should see in step 3</summary>

```python title="compare.py" norun
import time
from find_text import find_text as kmp
from find_text_slow import find_text as slow

novel = "it was a dark night and the rain fell on the roof " * 400 + "nevertheless"
bad = "a" * 20_000 + "b"
for name, text, pattern in (("novel", novel, "nevertheless"), ("bad", bad, "a" * 2_000 + "b")):
    for title, f in (("slow", slow), ("kmp", kmp), ("find", lambda t, p: t.find(p))):
        start = time.perf_counter()
        f(text, pattern)
        print(f"{name:6} {title:5} {(time.perf_counter() - start) * 1000:8.2f} ms")
```

```text title="Example run"
novel  slow      1.20 ms
novel  kmp       0.93 ms
novel  find      0.01 ms
bad    slow   1546.75 ms
bad    kmp       1.91 ms
bad    find      0.56 ms
```

In the novel, the simple way is as good as KMP. With the bad text, it takes about 800 times as long as KMP. And `find`, which is written in C and jumps ahead, is the quickest in both cases. So use `find`, and know why it is quick.

</details>

## Exercises

**Recall**

1. What does the prefix function say about `pattern[:i + 1]`?
2. Why does `i` never go back in KMP?
3. Why must you compare the letters again after two equal hashes?

**Apply**

4. **Medium: All places.** `python3 judge.py all_places`.
5. **Hard: The longest part that occurs twice.** `python3 judge.py longest_twice`.
6. **Medium:** DNA consists of A, C, G, T. Return all parts with 10 letters that occur more than once. (On LeetCode: 187. Is a rolling hash necessary here?)

**Troubleshoot**

7. A colleague writes in `prefix_table`: `if pattern[k] != pattern[i]: k = 0`. For "aabaaac", something is wrong. At which place?
8. `is_repeated` without `k > 0` returns True for "abc". Why?
9. A rolling hash with the modulus 1,009 finds "duplicates" in every long text. Explain.

**Design**

10. A service must search each message for 10,000 forbidden words. Running KMP 10,000 times? What is better?
11. `rsync` compares two versions of a 10 GB file over a slow line, without sending it. How can a rolling hash help?
12. When would you deliberately take the simple search?

<details>
<summary>Solutions</summary>

1. The length of its longest beginning that is also its end (without the whole piece itself).
2. What has been read is completely described by k: the last k letters are the beginning of the pattern.
3. There are more texts than numbers, so different ones can share a number.
4. See [Searching with KMP](#searching-with-kmp).
5. See [Worked example](#worked-example).
6. Not necessary. 10 is a small constant, so a window with a set of texts is enough:

   ```python title="dna.py"
   def repeated_dna(text):
       seen, twice = set(), set()
       for i in range(len(text) - 9):
           part = text[i:i + 10]
           if part in seen:
               twice.add(part)
           else:
               seen.add(part)
       return sorted(twice)

   print(repeated_dna("AAAAACCCCCAAAAACCCCCCAAAAAGGGTTT"))
   ```

   ```text
   ['AAAAACCCCC', 'CCCCCAAAAA']
   ```

   With 4 letters, 2 bits each are enough: a part is a number with 20 bits. (Lesson 38.)
7. At place 5: "aabaaa" has the value 2, but with `k = 0` you get 1. The shorter possibility "a" is skipped.
8. k is 0, so `n - k` is n, and n % n is 0. "One repetition" is no repetition.
9. With only 1,009 different numbers, two of about 40 windows already share one by chance (birthday trick, lesson 39).
10. A trie of all words, with links like in the prefix function: "if it does not go on here, which other beginning still fits?" This is the method of Aho and Corasick ([Many words at once](#many-words-at-once)). It goes through the message only once, no matter how many words there are.
11. The receiver sends the numbers of all its blocks (a cheap rolling one and a safe one). The sender lets a window slide over its file, byte by byte, and finds equal blocks at **any** place. Only what is missing is sent.
12. Short patterns, normal texts, one single search, or if the library already offers it. That is nearly always.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program searches with KMP. "teatime" and "time" gives 3, correct. "aabaaabaaac" and "aabaaac" gives -1, but the right answer is 4.

```python title="broken.py"
def find_text(text, pattern):
    table = [0] * len(pattern)
    k = 0
    for i in range(1, len(pattern)):
        while k and pattern[k] != pattern[i]:
            k = table[k - 1]
        if pattern[k] == pattern[i]:
            k += 1
        table[i] = k

    k = 0
    for i, letter in enumerate(text):
        if k and pattern[k] != letter:
            k = 0
        if pattern[k] == letter:
            k += 1
        if k == len(pattern):
            return i - k + 1
    return -1
```

Test it with `python3 judge.py find_text broken/40.py`. What happens at the letter with index 6?

<details>
<summary>Solution</summary>

The table is right, but the search does not use it. After `aabaaa`, k is 6. The next letter is `b`, but the pattern wants `c`. The program begins at 0, and `b` is no beginning. But `aa` would have been a beginning, and the `b` fits exactly behind it.

`while k and pattern[k] != letter: k = table[k - 1]`. And really `while`, not `if`: the next shorter possibility may not fit either.

Such mistakes only show themselves with patterns that contain their own beginning. So test with a's and b's, not with real words.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the last value of the prefix function of "abcab"? Type the number.
= 2

? And of "aaaaa"? Type the number.
= 4

? What does KMP cost for a text with n and a pattern with m letters?
- O(n · m)
+ O(n + m)
- O(log n)

? "abab" occurs in "abababab" at how many places (they may overlap)? Type the number.
= 3

? What happens in KMP if a letter does not fit?
- The search begins at the next letter of the text with k = 0
+ k becomes the length of the next shorter beginning
- The text is read again

? Digits, window of length 3: the number was 527, and the next digit is 4. What is the new number? Type it.
= 274

? Two pieces have the same hash. What do you know?
- They are equal
+ They are probably equal
- They are different

? For "one length works, all shorter ones too", what do you use to find the greatest one?
+ Binary search
- Sorting
- A stack

? 10,000 patterns at the same time. What fits?
- 10,000 times KMP
+ A trie with fallback links
- Rolling hash with modulus 10

? What do you use in everyday work to find a word in a text?
+ `text.find(word)` or `word in text`
- Your own KMP
- A suffix array
```

## Common mistakes

- **Going back to 0** instead of to the next shorter beginning.
- **`if` instead of `while`.**
- **A separator that occurs in the text.**
- **Trusting a hash blindly**, or choosing a small modulus.
- **KMP by heart, without being able to explain it.** The simple solution with an explanation is worth more.

## In production

- **GNU `grep`** looks first at the place where the **last** letter of the pattern would have to be, and jumps ahead if another letter stands there (ideas by Boyer and Moore). If this letter does not occur in the pattern at all, it can jump by the whole length. So it looks at only a fraction of the text. **`ripgrep`** picks out the letter of the pattern that is usually the **rarest**, and searches for it with special processor commands, many bytes at once.
- **Python's `find`** combines such jumps with a method that cannot become quadratic for long patterns.
- **Search engines** do not search at all, they look up: an index says for each word in which documents it occurs.
- **`rsync`, `restic` and `borg`** use rolling hashes to find equal blocks or to decide where a block ends.
- **Security:** comparing secret texts with `==` reveals by its duration how many letters are right. Use `hmac.compare_digest`.

## The same idea in other languages

- **[Go](/programming/go/04-functions/):** `strings.Index` uses Rabin and Karp, among others. `index/suffixarray` is in the standard library.
- **[Rust](/programming/rust/16-collections/):** `str::find` uses the two-way method. The crates `memchr` and `aho-corasick` come from the author of ripgrep.
- **C:** `strstr`. Never build your own loops over text without a length limit.

## Oral questions

1. *Explain KMP.* Strong answer: longest beginning that is also the end, table from the pattern, never back in the text, O(n + m). ([Remember what is already known](#remember-what-is-already-known))
2. *Why is the calculation of the table linear?* Strong answer: k grows by at most 1 per step, and can only fall as often as it grew. ([The prefix function](#the-prefix-function))
3. *What is a rolling hash?* Strong answer: letters as digits, take away, push, add; collisions and what to do about them. ([A number instead of a text](#a-number-instead-of-a-text-rolling-hash))
4. *How do you find the longest part that occurs twice?* Strong answer: binary search over the length, set of hashes; alternative suffix array. ([Worked example](#worked-example))
5. *How does a real program search?* Strong answer: `find` jumps, grep looks at the last letter and jumps, ripgrep looks for the rarest letter, search engines use an index. ([In production](#in-production))

## Cheat sheet

| Goal | Tool |
| --- | --- |
| One pattern | `text.find(p)`; KMP, if asked |
| Prefix function | `while k and p[k] != p[i]: k = table[k-1]` |
| All places | table of `p + "\0" + text`, value `len(p)` |
| Repetition | `n % (n - table[-1]) == 0` and `table[-1] > 0` |
| Longest mirror beginning | table of `text + "\0" + text[::-1]` |
| Many patterns | trie with links (Aho and Corasick) |
| Repeated parts | rolling hash + binary search, or suffix array |
| Slide the hash | `(h - first * base^(L-1)) * base + new`, modulo p |

## Primary sources

- [cp-algorithms: prefix function](https://cp-algorithms.com/string/prefix-function.html)
- [cp-algorithms: string hashing](https://cp-algorithms.com/string/string-hashing.html)
- [The rsync algorithm](https://rsync.samba.org/tech_report/), by Tridgell and Mackerras

```next
You let a pattern explain to you how far you may jump.
Mira has all takings of the year in one long list. "How much was it from March to May?" That is easy, thinks Lena: prefix sums. "And now correct yesterday's value, please. And the one of the day before. And how much is it now?" Each correction changes all sums behind it. Lena puts down the pencil. She needs something in the middle.
/programming/dsa/41-range-trees/ | Fenwick and segment trees
```
