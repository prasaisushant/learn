---
title: Searching in texts
description: KMP and what a text knows about itself, the Z function, and rolling hashes. Never compare a letter twice.
sidebar:
  label: Searching in texts
  order: 40
---

*Tested with Python 3.14.6. Time: about 100 minutes with the lab.*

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

**All places, also overlapping:** after a find, do not begin again, but go on with `k = table[k - 1]`. There is an elegant trick for this: write the pattern, a separator that occurs nowhere, and the text one after the other, and calculate **one** table for it. Wherever `len(pattern)` stands, there was a find:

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

Let k be the last value of the table. Then the first k letters are equal to the last k. So the text is equal to itself, **pushed by n - k**. If n - k divides the length evenly, it is a repetition:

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

For "abcabcabc", k = 6, the shift is 3, and 9 % 3 = 0. A famous one-liner for the same thing: `text in (text + text)[1:-1]`.

> You may only add letters in front. What is the shortest mirror text? "abcd" → "dcbabcd". (On LeetCode: 214, Shortest Palindrome. Hard.)

The question is: how long is the longest **beginning** that is already a mirror text? The rest must be put in front, turned round. A beginning is a mirror text if it is also the end of the text turned round. Beginning = end: that is the prefix function of `text + separator + text turned round`:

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

A close relative, which some people find easier: `z[i]` says how many letters from place i on are equal to the beginning of the text. For "aabaab": 0, 1, 0, 3, 1, 0. It can also be calculated in O(n). With `pattern + "\0" + text`, each place with `z[i] == len(pattern)` is a find. One of the two is enough. If you know the prefix function, you can solve everything on this page.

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

For real letters, take a large base and the remainder modulo a large prime, so that the numbers stay small. This is the method of Rabin and Karp.

**Equal texts have equal numbers. But not the other way round:** different texts can have the same number by chance. So compare the letters themselves after a find, or use a number space so large that it practically never happens. If strangers may choose the texts, take a random base. Otherwise somebody can construct collisions.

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
6. **An alternative** is the suffix array: sort all ends of the text. The longest common beginning of two neighbours is the answer. This is precise, and takes more code.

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
           (twice if part in seen else seen).add(part)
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
10. A trie of all words, with links like in the prefix function: "if it does not go on here, which other beginning still fits?" This is the method of Aho and Corasick. It goes through the message only once, no matter how many words there are.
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

- **`grep`** searches for the **rarest** letter of the pattern with special processor commands, and jumps ahead (ideas by Boyer and Moore). It looks at only a fraction of the text.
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
5. *How does a real program search?* Strong answer: `find` jumps, grep looks for rare letters, search engines use an index. ([In production](#in-production))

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
