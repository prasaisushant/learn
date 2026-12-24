---
title: Texts
description: Texts as lists of characters, palindromes, blocks of equal characters, reading numbers, comparing words, and how to avoid slow copies.
sidebar:
  label: Texts
  order: 7
---

*Tested with Python 3.14.6. Time: about 85 minutes with the lab.*

```story
RACECAR. Lena reads it from the left, then from the right. "The same!" she says.
"How did you check it?" asks the guest from table 7. Lena shows how: one finger on the first letter, one on the last, and both move towards the middle.
"Then you already have the program," says the guest. "But I wrote *without a copy*, and yesterday, somebody wrote `text == text[::-1]`. How many letters did that person look at before they knew that COFFEEEEE is not the same from both sides?"
```

```guess
? `text == text[::-1]` for a text with a million letters whose first and last letter differ. How many letters does it copy?
- None
- One
+ A million
! `text[::-1]` builds the complete turned text first, and only then the comparison begins. Two fingers would have been finished after one look. The result is the same. The work is not.
```

## The basics first

### A text is an array of characters

Everything about [arrays](/programming/dsa/05-arrays/) holds here, too: reading a position is O(1), and a piece `text[i:j]` is copied. But there is one great difference: **a text in Python cannot be changed.**

```python title="fixed.py"
word = "tea"
try:
    word[0] = "s"
except TypeError as error:
    print("TypeError:", error)

letters = list(word)
letters[0] = "s"
print("".join(letters))
```

```text
TypeError: 'str' object does not support item assignment
sea
```

So for problems that change characters, there are three steps: **make a list, change the list, join it at the end.**

From this follows the most important rule about speed. Each `result = result + letter` builds a new text. For n letters, this can copy 1 + 2 + 3 + ... + n characters, O(n²). Collect in a list, and join once:

```python title="collect.py"
parts = []
for number in range(5):
    parts.append(str(number * number))
print("".join(parts))
print(", ".join(parts))
```

```text
014916
0, 1, 4, 9, 16
```

(CPython can sometimes extend a text without a copy. Do not build on it. It depends on details that you do not see.)

### Characters are numbers

`ord` gives the number of a character, and `chr` the character of a number. The letters a to z lie one after the other, so you can calculate with them:

```python title="letters.py"
print(ord("a"), ord("c"), ord("c") - ord("a"))
print(chr(ord("a") + 25))
print("7".isdigit(), ord("7") - ord("0"))
```

```text
97 99 2
z
True 7
```

`ord(letter) - ord("a")` turns a to z into 0 to 25. This is the position in a list of 26 counters.

### Two fingers: reads the same from both sides?

A text that reads the same from both sides is called a **palindrome**.

```algo
title Is RACECAR a palindrome?
array R A C E C A R
step One finger at each end. R and R: equal. Both go one step to the middle. | at left=0 right=6 | mark green 0,6
step A and A: equal. | at left=1 right=5 | mark green 0,1,5,6
step C and C: equal. | at left=2 right=4 | mark green 0-2,4-6
step Both stand on the same letter. It has no partner and needs none. Finished. | at left=3 right=3 | mark green 0-6 | note True
```

Real texts have spaces, commas and capital letters. "Never odd or even" is a palindrome, if you ignore these. (On LeetCode: 125, Valid Palindrome. Easy.)

```python title="is_mirror.py"
def is_mirror(text):
    left, right = 0, len(text) - 1
    while left < right:
        if not text[left].isalnum():
            left += 1
        elif not text[right].isalnum():
            right -= 1
        elif text[left].lower() != text[right].lower():
            return False
        else:
            left += 1
            right -= 1
    return True

print(is_mirror("Never odd or even"), is_mirror("coffee"))
```

```text
True False
```

`isalnum()` is true for letters and digits. In each round, exactly one thing happens: skip on the left, skip on the right, stop, or move both. This form, "one decision per round", is safer than inner loops that skip several characters, because `left < right` is checked before every step.

Time O(n), extra memory O(1), and it stops at the first difference.

:::tip[First visit?]
Learn the list-and-join rule, the letters as numbers, and the two fingers. The longest palindrome in the worked example is a favourite in interviews. Take your time for it.
:::

**One letter too many.** A favourite follow-up: may the text become a mirror text if you delete **at most one** letter? (On LeetCode: 680, Valid Palindrome II. Easy.) Go inwards as before. At the first pair that does not fit, one of these two letters must go, but you do not know which one. So try both:

```python title="nearly_mirror.py"
def nearly_mirror(text):
    left, right = 0, len(text) - 1
    while left < right and text[left] == text[right]:
        left += 1
        right -= 1
    without_left = text[left + 1:right + 1]
    without_right = text[left:right]
    return without_left == without_left[::-1] or without_right == without_right[::-1]

print(nearly_mirror("abca"), nearly_mirror("cuucu"), nearly_mirror("abcd"))
```

```text
True True False
```

Two tests, each O(n), and never more, since only one letter may go. A tempting shortcut is wrong: "look which neighbour fits, and delete accordingly". Take `cuucu`. The c and the last u do not fit. On the left, the next letter is a u, so it would fit the last u, and one deletes the c. But `uucu` is no mirror text. Deleting the last u gives `cuuc`, and that is one. So test **both** rests to the end.

And if the whole text is already a mirror text? Then the loop only ends when the fingers meet. Both rests then have at most one letter, and such a text is always equal to itself backwards. So the answer is `True`, without a line of its own.

## Why this matters

A service wrote a daily report as one long text: `report += line + "\n"`, for every line. In the first year, the report had 3,000 lines. After the company had grown, it had 900,000. In CPython, it stayed quick by luck. Then the program was started with PyPy, another Python that is usually quicker. The report took eleven hours. Nobody had changed the code.

Texts are the data that you meet most: logs, configuration, names, URLs. They look simple, and hide three things: copies, characters outside of a to z, and the question what "equal" means.

## Objectives

After this page you can:

- build and change texts without copying again and again
- check a palindrome with two positions, and find the longest one in a text
- go through a text block by block
- read a number from a text by hand
- compare words by their letters and by their beginnings
- say what changes when a text contains Þ, é or 👍

## Prerequisites

- [Arrays](/programming/dsa/05-arrays/) and [hash tables](/programming/dsa/06-hash-tables/)
- [Text](/programming/python/04-text/): slices, methods, Unicode

## Mental model

```mermaid
flowchart TB
  T["A problem with a text"] --> Q{"What is asked?"}
  Q -->|"which letters, how many?"| C["Count: 26 counters or Counter"]
  Q -->|"same from both sides?"| P["Two fingers"]
  Q -->|"blocks, words, numbers?"| B["Walk with a start and an end"]
  Q -->|"a new text?"| L["Collect in a list, join"]
  Q -->|"a piece with a property?"| W["Sliding window, lesson 09"]
  Q -->|"find a word in it?"| K["Search, lesson 40"]
```

## In depth

### Blocks of equal characters

> Replace each block of equal characters by the character and its number. `aaaabbb` becomes `a4b3`. If the new text is not shorter, return the old one. (On LeetCode: 443, String Compression, in a similar form. Medium.)

Whenever a text falls into blocks, use the same pattern: **`start` stands at the first character of the block, and `end` runs until something else comes.**

```algo
title Walk from block to block
array a a a a b b b
row parts:
step The block begins at 0. | at start=0 end=0 | mark blue 0
step end runs while the character is the same. It stops at 4. | at start=0 end=4 | mark blue 0-3
step Block length = end - start = 4. Note a4. The next block begins at end. | at start=4 end=4 | mark green 0-3; blue 4 | row parts: a4
step end runs to 7, the end of the text. Length 7 - 4 = 3. | at start=4 | mark green 0-3; blue 4-6 | row parts: a4 b3 | note a4b3
```

```python title="shorten.py"
def shorten(text):
    parts = []
    start = 0
    while start < len(text):
        end = start
        while end < len(text) and text[end] == text[start]:
            end += 1
        parts.append(text[start] + str(end - start))
        start = end
    new = "".join(parts)
    return new if len(new) < len(text) else text

print(shorten("aaaabbb"), shorten("aaabcc"))
```

```text
a4b3 aaabcc
```

`end` never goes back, so both loops together take n steps: O(n). And there is no special case for the last block, because the outer loop handles **whole blocks**. Remember the broken `longest_run` from lesson 03: it forgot the last run. This form cannot forget it.

Always check `end < len(text)` **before** `text[end]`. Python looks at the left side of `and` first, and stops there if it is false. The other way round, you get an `IndexError`.

(Python has this as `itertools.groupby`. In an interview, write it by hand.)

### Read a number by hand

> Read a whole number at the start of a text. Skip spaces, allow one sign, read digits until something else comes. `"  -42 cups"` gives -42. (On LeetCode: 8, String to Integer (atoi). Medium.)

This is a problem about edges, not about an idea. Walk with **one** position through the phases:

```python title="read_number.py"
def read_number(text):
    i, n = 0, len(text)
    while i < n and text[i] == " ":
        i += 1
    sign = 1
    if i < n and text[i] in "+-":
        sign = -1 if text[i] == "-" else 1
        i += 1
    value = 0
    while i < n and "0" <= text[i] <= "9":
        value = value * 10 + ord(text[i]) - ord("0")
        i += 1
    return sign * value

print(read_number("  -42 cups"), read_number("cups 7"), read_number("007"))
```

```text
-42 0 7
```

The line in the middle is worth learning: `value = value * 10 + digit`. For "419", value becomes 4, then 41, then 419. Each new digit moves the others one place to the left. In the other direction, `n % 10` gives the last digit and `n // 10` the rest.

In other languages, you must also stop before the number becomes too large for its type. The original on LeetCode asks for this: limit the result to -2³¹ and 2³¹ - 1.

### Compare the beginnings

> Return the longest text with which all words begin. (On LeetCode: 14, Longest Common Prefix. Easy.)

Compare position by position over all words. Stop at the first difference, or when a word ends:

```python title="shared_beginning.py"
def shared_beginning(words):
    first = words[0]
    for i, letter in enumerate(first):
        for word in words:
            if i == len(word) or word[i] != letter:
                return first[:i]
    return first

print(shared_beginning(["station-1", "station-22", "stadium"]))
```

```text
sta
```

This looks at each character at most once: O(all characters together). If you must ask such questions often for many words, there is a structure for it, the trie (lesson 25).

A trick for experts: sort the words. Then only the **first** and the **last** must be compared, because everything in between shares their beginning. Sorted: `stadium`, `station-1`, `station-22`. The first and the last begin with `sta`. A word that stands between them in alphabetical order cannot begin with anything else: `sun` would stand behind them, and `sea` before them.

### Words and their order

`split()` without arguments cuts at any amount of white space and gives no empty pieces. `split(" ")` cuts at each single space, and gives empty texts:

```python title="split.py"
line = "  two   words "
print(line.split(), line.split(" "))
print(" ".join(reversed(line.split())))
```

```text
['two', 'words'] ['', '', 'two', '', '', 'words', '']
words two
```

The last line is the solution for LeetCode 151, Reverse Words in a String. An interviewer then asks: "And in place, on a list of characters?" You know the answer from the rotation in lesson 05: **turn the whole list around, then turn each word around.** Why does this work? The first turn puts the words into the right order, but each of them is now written backwards. The second turn repairs each word:

```algo
title Turn everything, then each word
array d a y _ g o o d
step The words are in the wrong order. | mark blue 0-2; green 4-7
step Turn the whole list around. good stands in front now, but backwards. | set 0=d 1=o 2=o 3=g 4=_ 5=y 6=a 7=d | mark green 0-3; blue 5-7
step Turn the first word around. | set 0=g 1=o 2=o 3=d | mark green 0-3
step Turn the second word around. Finished, with O(1) extra memory. | set 5=d 6=a 7=y | mark blue 5-7 | note good day
```

### Two texts, one counter

Do two words have the same letters? In lesson 06, you compared two `Counter`. One table is enough: count up for the first word, down for the second. If all are zero at the end, they are equal:

```python title="same_letters.py"
def same_letters(a, b):
    if len(a) != len(b):
        return False
    count = [0] * 26
    for x, y in zip(a, b):
        count[ord(x) - ord("a")] += 1
        count[ord(y) - ord("a")] -= 1
    return not any(count)

print(same_letters("listen", "silent"), same_letters("tea", "tee"))
```

```text
True False
```

`any(count)` is true if at least one value is not 0. The memory is 26 numbers, no matter how long the words are: **O(1)**. This works only if the text of the problem says "small letters a to z". Read the limits.

### When a character is not one character

`len("👍")` is 1 in Python, 2 in Java and JavaScript, and 4 in Go. The three count different things: characters of Unicode, pieces of 16 bits, and bytes. And even in Python, an é can be one character, or an e plus an accent:

```python title="unicode.py"
import unicodedata

one, two = "é", "e\u0301"
print(one == two, len(one), len(two))
print(unicodedata.normalize("NFC", two) == one)
print("STRASSE".lower() == "straße", "straße".casefold())
```

```text
False 1 2
True
False strasse
```

For problems, a to z is nearly always enough. For real names, bring both texts into the same form first (`normalize`), and use `casefold()` in place of `lower()` for comparisons. The [Python page on text](/programming/python/04-text/) and the [Go page on strings](/programming/go/07-strings/) explain it in full.

## Worked example

**Problem: The longest palindrome.** Return the longest piece of a text that reads the same from both sides. `"banana"` gives `"anana"`. The text has up to 2,000 characters. (On LeetCode: 5, Longest Palindromic Substring. Medium.)

1. **Understand.** A "piece" has no gaps. If several are equally long, any is fine.
2. **Examples.** `"abbc"` gives `"bb"`. This one is important: a palindrome can have an **even** length. Then its middle lies **between** two letters.
3. **Limits.** 2,000 characters allow O(n²), 4 million steps, but not O(n³).
4. **Simple.** There are n²/2 pieces, and checking one takes up to n steps: O(n³). Too slow.
5. **Where is the waste?** `anana` is checked from the outside to the inside. `nan` in its middle was checked before, all on its own. Turn it around: begin **in the middle and grow outwards**. As long as the letters on both sides are equal, the palindrome grows.
6. **How many middles are there?** n letters, and n - 1 gaps between them. From each, we grow at most n/2 steps: O(n²).

```algo
title Grow from the middle
array b a n a n a
step The middle is the n at position 2. A single letter is a palindrome. | at left=2 right=2 | mark blue 2
step One step outwards: a and a. Equal, it grows to "ana". | at left=1 right=3 | mark blue 1-3
step Next: b and n. Different, stop. | at left=0 right=4 | mark blue 1-3; red 0,4
step The middle is the a at position 3: grow to "nan", then to "anana". | at left=1 right=5 | mark green 1-5
step The next step would leave the text. Stop. This is the longest one. | mark green 1-5 | note anana
```

```python title="longest_mirror.py"
def longest_mirror(text):
    def grow(left, right):
        while left >= 0 and right < len(text) and text[left] == text[right]:
            left -= 1
            right += 1
        return left + 1, right      # the last good borders, right is not included

    best = (0, 0)
    for middle in range(len(text)):
        for start, end in (grow(middle, middle), grow(middle, middle + 1)):
            if end - start > best[1] - best[0]:
                best = (start, end)
    return text[best[0]:best[1]]

print(longest_mirror("banana"), longest_mirror("abbc"))
```

```text
anana bb
```

7. **Check.** When the loop ends, `left` and `right` are one step too far on both sides. So the piece goes from `left + 1` up to `right`, with `right` not included. This is where most mistakes happen. Do a dry run with `"a"`: the loop makes one round, left becomes -1 and right 1, and the piece is `text[0:1]`. Right.

   Keep **positions** in `best`, and cut the text only once at the end. Each cut would be a copy.

**Even O(n) is possible.** The method is called Manacher. The idea in short: inside a large mirror text, the right half is a copy of the left one. So if you stand in its right half, the mirror place on the left already knows how far you can grow at least, but only up to the border of the large one. You compare only what lies beyond this border, and the border only moves to the right. (A separator such as `#` between all letters makes even lengths odd.) Nobody expects the code in an interview. The sentence is enough. (It waits [at the end of the page](#mirror-texts-in-on-and-at-every-border).)

## For the second visit

### Two words that make a mirror text

> Which two words, written one after the other, give a mirror text? Return their positions in the list as pairs. `["abcd", "dcba", "lls", "s", "sssll"]`: for example (3, 2), which is "s" + "lls". (On LeetCode: 336, Palindrome Pairs. Hard.)

Trying all pairs costs n². Look at one word instead, and ask what its **partner** must look like. Cut the word "lls" into "ll" and "s". The front part is a mirror text by itself. So if a word stands in front of it that mirrors the rest, everything fits: "s" + "lls". In the same way, if the **back** part is a mirror text, the partner comes behind, and mirrors the front part.

```algo
title lls = ll + s
grid s l l s
step The word is "lls". Cut it into "ll" and "s". | mark blue 0:1,0:2; orange 0:3
step "ll" is a mirror text by itself: it can lie in the middle. | mark green 0:1,0:2; orange 0:3
step The rest is "s". Its mirror image must stand in front. Is there a word "s"? Look it up. | mark green 0:1,0:2; orange 0:0,0:3 | note s + lls
```

So for each word, try every cut, and look for the mirrored rest in a dictionary:

```python title="mirror_pairs.py"
def mirror_pairs(words):
    place = {word: i for i, word in enumerate(words)}
    pairs = []
    for i, word in enumerate(words):
        for cut in range(len(word) + 1):
            left, right = word[:cut], word[cut:]
            if left == left[::-1]:                       # the partner stands in front
                j = place.get(right[::-1], i)
                if j != i:
                    pairs.append((j, i))
            if right and right == right[::-1]:           # the partner stands behind
                j = place.get(left[::-1], i)
                if j != i:
                    pairs.append((i, j))
    return pairs

print(mirror_pairs(["bat", "tab", "cat"]), mirror_pairs(["abcd", "dcba", "lls", "s", "sssll"]))
```

```text
[(1, 0), (0, 1)] [(1, 0), (0, 1), (3, 2), (2, 4)]
```

O(n · L²) for words of length L. `if right` avoids counting the cut "nothing" twice: for "bat" and "tab", it would come up on both sides. And if there is no partner, `get` returns `i`, the word's own place. So the one test `j != i` excludes both cases: "not found", and "a word as its own partner".

### Mirror texts in O(n), and at every border

The worked example grows a mirror text from each middle, O(n²) in the worst case. Here is the program for the idea of Manacher from there:

```python title="mirror_reach.py"
def mirror_reach(text):
    """For each middle of '#a#b#': the length of the longest mirror text in `text` around it."""
    s = "#" + "#".join(text) + "#"
    reach = [0] * len(s)
    middle = border = 0                          # the mirror text that ends furthest to the right
    for m in range(len(s)):
        if m < border:
            reach[m] = min(border - m, reach[2 * middle - m])     # its mirror place knows this much
        while (m - reach[m] > 0 and m + reach[m] < len(s) - 1
               and s[m - reach[m] - 1] == s[m + reach[m] + 1]):
            reach[m] += 1
        if m + reach[m] > border:
            middle, border = m, m + reach[m]
    return reach

if __name__ == "__main__":
    print(mirror_reach("abba"))
```

```text
[0, 1, 0, 1, 4, 1, 0, 1, 0]
```

The 4 in the middle is the whole word. (The test `if __name__ == "__main__"` keeps the `print` quiet when the next program imports this one.) O(n), because `border` only moves to the right, and each successful comparison moves it.

**Cut a text into two mirror texts** (or find two neighbouring ones that are as long as possible together): for this, you need for each place **the longest mirror text that ends there**. Do not grow anew. Note each mirror text only at its outer end. Then pass it on inwards: whoever has length 7 and ends at place 9 contains one with the same middle that has length 5 and ends at place 8.

```python title="two_mirrors.py"
from mirror_reach import mirror_reach

def two_mirrors(text):
    """The greatest total length of two mirror texts that stand directly side by side."""
    n = len(text)
    ends, begins = [1] * n, [1] * n
    for m, length in enumerate(mirror_reach(text)):
        if length:
            begin = (m - length) // 2
            begins[begin] = max(begins[begin], length)
            ends[begin + length - 1] = max(ends[begin + length - 1], length)
    for i in range(n - 1, 0, -1):
        ends[i - 1] = max(ends[i - 1], ends[i] - 2)
    for i in range(n - 1):
        begins[i + 1] = max(begins[i + 1], begins[i] - 2)
    return max(ends[i] + begins[i + 1] for i in range(n - 1))

print(two_mirrors("abacdcx"), two_mirrors("abbaxyx"), two_mirrors("ab"))
```

```text
6 7 2
```

## Demo lab

1. Write `is_mirror`, `shorten`, `read_number` and `longest_mirror` with the judge, each from an empty file.
2. Compare two ways of building a text:

   ```python title="build.py"
   import time

   def add(n):
       text = ""
       for i in range(n):
           text = "x" + text
       return text

   def collect(n):
       parts = []
       for i in range(n):
           parts.append("x")
       return "".join(parts)

   for n in [50_000, 100_000, 200_000]:
       row = f"{n:>7}"
       for f in (add, collect):
           started = time.perf_counter()
           f(n)
           row += f"  {f.__name__} {time.perf_counter() - started:.3f} s"   # the function's name as text
       print(row)
   ```

   ```text title="Example run"
     50000  add 0.038 s  collect 0.002 s
    100000  add 0.162 s  collect 0.003 s
    200000  add 0.649 s  collect 0.010 s
   ```

3. When n doubles, what happens in the first column, and what in the second? Change `"x" + text` into `text + "x"`. CPython can now use its trick. Do you see it?

<details>
<summary>Solutions</summary>

The first way takes about four times as long when n doubles: O(n²). The second one twice as long: O(n). With `text + "x"`, CPython often extends the text without a copy, because nobody else uses it. The time is then nearly linear. In front, this is never possible, because everything must move.

</details>

## Exercises

**Recall**

1. Why should you not build a long text with `+` in a loop?
2. What does `ord(c) - ord("a")` give for the letter `d`?
3. A palindrome can have two kinds of middle. Which?

**Apply**

4. **Easy: Shared beginning.** `python3 judge.py shared_beginning`.
5. Can you make a palindrome out of the letters of a word if you may change their order? `"ivicc"`: yes (`civic`). Think about how many letters may occur an odd number of times. (On LeetCode: 266, Palindrome Permutation. Easy.)
6. Move each letter of a text k places further in the alphabet, z is followed by a. Leave other characters as they are. (This is the Caesar cipher.)

**Troubleshoot**

7. `read_number` of a colleague crashes for an input of only spaces. Which part of which condition is missing?
8. In `longest_mirror`, somebody returns `text[left:right]` from the last round. What comes out for `"abbc"`?
9. A comparison of user names says that two equal-looking names are different. Name three possible reasons.

**Design**

10. You must check whether two files with 50 GB of text have the same lines in another order. How?
11. A log line is `time level message`, and the message contains spaces. How do you cut it so that the message stays in one piece?
12. Would you store "short" texts in the form `a4b3`? For which data is this good, and for which is it bad?

<details>
<summary>Solutions</summary>

1. Each `+` builds a new text and copies the old one. All together O(n²).
2. 3.
3. One letter (odd length), or the gap between two equal letters (even length).
4. See [Compare the beginnings](#compare-the-beginnings).
5. At most one letter may occur an odd number of times. It stands in the middle, and all others in pairs around it:

   ```python title="can_be_mirror.py"
   from collections import Counter

   def can_be_mirror(word):
       return sum(n % 2 for n in Counter(word).values()) <= 1

   print(can_be_mirror("ivicc"), can_be_mirror("coffee"))
   ```

   ```text
   True False
   ```

6. ```python title="caesar.py"
   def move(text, k):
       parts = []
       for c in text:
           if "a" <= c <= "z":
               c = chr((ord(c) - ord("a") + k) % 26 + ord("a"))
           parts.append(c)
       return "".join(parts)

   print(move("xyz abc", 3), move("abc def", -3))
   ```

   ```text
   abc def xyz abc
   ```

   Bring the letter to 0 to 25, add, take the remainder of 26, bring it back. In Python, `%` also works for negative k. In Go, Java and C, the result can be negative there.

7. `i < n` is missing in the loop over the spaces, or it stands after `text[i]`. After the last space, there is no `text[i]`.
8. `"abb"`. For the middle between the two b, the loop ends with left = 0 and right = 3. Only the left border is one step too far, because the end of a slice is not included anyway. The right piece is `text[left + 1:right]`.
9. A space at the end, capital letters, a different Unicode form of é, or a character that only looks the same (a Cyrillic а in place of a Latin a). `print(ascii(name))` shows all of them.
10. Sort both files with `sort`, which works on disk, and compare. Or without sorting: add up a good hash of each line (modulo a large number). The sum does not depend on the order. Equal sums mean "equal with overwhelming probability".
11. `line.split(" ", 2)` cuts at most twice and gives three pieces. (`split(None, 2)` does the same for any amount of white space.)
12. Good for long blocks: simple pictures, bitmaps, sensor values that hardly change. Bad for normal text, which becomes longer. It is called run-length encoding, and it is a building block in many formats.

</details>

## Break-fix scenario

Time limit: 15 minutes. This function finds the longest palindrome. It gives a palindrome each time, but not always the longest:

```python title="broken.py"
def longest_mirror(text):
    best = ""
    for middle in range(1, len(text)):
        left = right = middle
        while left > 0 and right < len(text) and text[left] == text[right]:
            left -= 1
            right += 1
        if right - left - 1 > len(best):
            best = text[left + 1:right]
    return best
```

Test it with `python3 judge.py longest_mirror broken/07.py`. Find three mistakes. For each of them, give the shortest text that shows it.

<details>
<summary>Solution</summary>

1. Middles between two letters are missing. `"aa"` gives `"a"`. Also grow from `(middle, middle + 1)`.
2. `left > 0` stops before the first letter is looked at. `"aba"` gives `"b"`. It must be `left >= 0`.
3. `range(1, ...)` skips the first letter as a middle. `"a"` gives an empty text. Begin at 0.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `word[0] = "s"` do for a text `word` in Python?
- It changes the first letter
+ It raises a `TypeError`
- It inserts a letter
! Texts cannot be changed. Make a list, change it, join it.

? You build a text from 100,000 pieces. What is the right way?
+ Collect them in a list, and `"".join(parts)` at the end
- `text = text + piece`
- `text = piece + text`
! One join copies each piece once.

? Type the value of `ord("e") - ord("a")`.
= 4
! a is 0, b is 1, c is 2, d is 3, e is 4.

? How many middles does a text with 5 letters have, if you search for palindromes?
- 5
+ 9
- 10
! 5 letters and 4 gaps between them.

? You read "307" digit by digit with `value = value * 10 + digit`. What is `value` after two digits?
= 30
! 3, then 30, then 307.

? Which condition is written in the safe order?
- `text[i] == " " and i < n`
+ `i < n and text[i] == " "`
- Both are safe
! Python stops at the first part that is false, so `text[n]` is never read.

? In the block pattern, `start = 3` and `end = 7`. How long is the block?
= 4
! `end` is the first position after the block.

? How much extra memory do 26 counters need for a text of a million letters?
+ O(1)
- O(n)
- O(26ⁿ)
! The number of counters does not depend on n.

? What does `"a  b".split(" ")` give?
- `['a', 'b']`
+ `['a', '', 'b']`
- `['a', ' ', 'b']`
! With an argument, each single space is a cut. Without one, any amount of white space counts as one.

? "Never odd or even" is a palindrome only if you ...
+ ignore spaces and capital letters
- sort the letters
- cut it in the middle
! Clarify such rules before you write code.
```

## Common mistakes

- **`text[::-1]` by reflex.** It is fine for a quick script. In an interview, the next sentence is "without extra memory, please".
- **`replace` and `strip` give a new text.** `text.strip()` alone, without `text =`, changes nothing.
- **`isdigit()` is true for "²" too**, and `int("²")` fails. For input from outside, compare with `"0"` and `"9"`, or use `isdecimal()`.
- **Cutting out pieces in a loop.** Each slice copies. Work with positions.
- **Mixing up substring and subsequence.** A substring has no gaps, a subsequence may have them. These are two different kinds of problem.

## In production

- **Logs:** cut a line once with a limit (`split(" ", 5)`) instead of using five regular expressions.
- **Comparing secrets:** `==` stops at the first different character, so its time says how much was right. For passwords and tokens, use `hmac.compare_digest`.
- **Names in different alphabets** can look the same and lead users to a wrong website. Browsers therefore show suspicious names as `xn--...`.
- **Compression:** gzip and zstd find repeated pieces and replace them by a hint to the earlier place. It is the idea of `shorten`, only much smarter.

## The same idea in other languages

- **[Go](/programming/go/07-strings/):** a string is a row of bytes. `s[0]` gives a byte, and `for _, r := range s` gives characters. `strings.Builder` is the list-and-join of Go.
- **[Rust](/programming/rust/10-strings-and-slices/):** `s[0]` does not even compile. You must say `chars()` or `bytes()`.
- **Java:** `StringBuilder` for building. Compare with `equals`, not with `==`.
- **C:** a text ends with a zero byte, so its length is O(n) to find out.

## Oral questions

1. *Why is building a text with `+` in a loop dangerous?* Strong answer: texts cannot be changed, each step copies, O(n²); list and join. ([A text is an array](#a-text-is-an-array-of-characters))
2. *Find the longest palindrome. How do you get from O(n³) to O(n²)?* Strong answer: grow from the middle, 2n - 1 middles, both kinds. ([Worked example](#worked-example))
3. *How do you go through blocks without forgetting the last one?* Strong answer: outer loop per block, `start` and `end`, each character once. ([Blocks](#blocks-of-equal-characters))
4. *How do you check whether two words have the same letters, with O(1) memory?* Strong answer: one table with 26 counters, up and down; only for a small alphabet. ([Two texts, one counter](#two-texts-one-counter))
5. *Why can two texts that look equal be different?* Strong answer: spaces, capital letters, Unicode forms, similar characters; normalise at the border of the program. ([When a character is not one character](#when-a-character-is-not-one-character))

## Cheat sheet

| Task | Code |
| --- | --- |
| Change characters | `a = list(text)`, change, `"".join(a)` |
| Letter to 0..25, and back | `ord(c) - ord("a")`, `chr(i + ord("a"))` |
| Palindrome | `left, right`, `while left < right` |
| Longest palindrome | Grow from `(m, m)` and `(m, m + 1)`; piece `text[left+1:right]` |
| Blocks | `end = start`, run while equal, length `end - start`, `start = end` |
| Read a number | `value = value * 10 + digit` |
| Words in the opposite order | `" ".join(reversed(text.split()))` |
| Same letters | 26 counters, up for one and down for the other |
| Compare names | `unicodedata.normalize("NFC", x).casefold()` |

## Primary sources

- [Python: text sequence type `str`](https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str)
- [Python FAQ: the most efficient way to join many strings](https://docs.python.org/3/faq/programming.html#what-is-the-most-efficient-way-to-concatenate-many-strings-together)
- [Python: Unicode HOWTO](https://docs.python.org/3/howto/unicode.html)

```next
You take texts apart and put them together without a needless copy, and you find palindromes from the inside.
"Two fingers," says the guest and moves hers over the table towards each other. "People do not believe how many problems these two solve." Then she puts a price list with 200,000 lines on the table, sorted. "Which two cost exactly 10 together? And you may **not** use your dictionary."
/programming/dsa/08-two-pointers/ | Two pointers
```
