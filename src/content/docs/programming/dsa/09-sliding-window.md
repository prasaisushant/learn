---
title: Sliding window
description: Find the best piece of a list or a text without looking at each piece again, with a window that grows on the right and shrinks on the left.
sidebar:
  label: Sliding window
  order: 9
---

*Tested with Python 3.14.6. Time: about 110 minutes with the lab.*

```story
Which seven days in a row were the best of the year?
Lena adds up days 1 to 7. Then days 2 to 8. Then days 3 to 9. After ten minutes, she stops and looks at her sheet.
"I am adding the same numbers all the time," she says. "Days 2 to 7 are in both sums." The guest from table 7 pushes the paper frame one day to the right. "So what has **really** changed?"
```

```guess
? You know the sum of days 1 to 100. How many calculations do you need for the sum of days 2 to 101?
+ 2
- 99
- 100
! Subtract day 1, add day 101. Everything in between stays in the window. The length of the window makes no difference: with 10,000 days, it is still 2.
```

## The basics first

### A window with a fixed size

> Return the largest sum of k neighbouring values. `[2, 1, 5, 1, 3, 2]`, k = 3 gives 9. (On LeetCode: 643, Maximum Average Subarray I, in a similar form. Easy.)

```algo
title A frame of 3 days moves to the right
array 2 1 5 1 3 2
row sum:
row best:
step The first window: 2 + 1 + 5 = 8. | mark blue 0-2 | row sum: 8 | row best: 8
step One step to the right: the 2 goes out, the 1 comes in. 8 - 2 + 1 = 7. | mark gray 0; blue 1-3 | row sum: 7
step The 1 goes out, the 3 comes in. 7 - 1 + 3 = 9. A new best. | mark gray 0,1; green 2-4 | row sum: 9 | row best: 9
step The 5 goes out, the 2 comes in. 9 - 5 + 2 = 6. | mark gray 0-2; blue 3-5 | row sum: 6 | note best = 9
```

```python title="best_week.py"
def best_week(sales, k):
    window = sum(sales[:k])
    best = window
    for new in range(k, len(sales)):
        window += sales[new] - sales[new - k]
        best = max(best, window)
    return best

print(best_week([2, 1, 5, 1, 3, 2], 3))
```

```text
9
```

`new` is the position that comes in. `new - k` is the one that goes out: the window has k places, so the oldest one lies k places back. Calculating each sum from the beginning would be O(n · k). This is O(n).

### A window that breathes

More often, the size is not given. "The **longest** piece in which ...", "the **shortest** piece with at least ...". Then the window has two borders that move independently: `right` lets new values in, and `left` throws old ones out.

> Return the length of the longest piece of a text in which no character occurs twice. `"abcabcbb"` gives 3. (On LeetCode: 3, Longest Substring Without Repeating Characters. Medium. It is one of the most frequently asked problems of all.)

```algo
title The window may not hold any letter twice
array a b c b d
step a comes in. Everything is fine. Length 1. | at left=0 right=0 | mark blue 0
step b comes in. Length 2. | at left=0 right=1 | mark blue 0,1
step c comes in. Length 3. | at left=0 right=2 | mark blue 0-2
step b comes in, and there are two of them. The window is broken. | at left=0 right=3 | mark blue 0,2; red 1,3
step left throws out letters until it is right again: first the a, that was not enough, then the b. | at left=2 right=3 | mark gray 0,1; blue 2,3
step d comes in. Length 3 again. | at left=2 right=4 | mark gray 0,1; blue 2-4 | note longest = 3
```

```python title="longest_different.py"
def longest_different(text):
    inside = set()
    left = best = 0
    for right, letter in enumerate(text):
        while letter in inside:
            inside.remove(text[left])
            left += 1
        inside.add(letter)
        best = max(best, right - left + 1)
    return best

print(longest_different("abcabcbb"), longest_different("bbbb"))
```

```text
3 1
```

Three movements in every round:

1. **Repair:** as long as the new value does not fit, throw out on the left.
2. **Let in** the new value.
3. **Measure.** Now the window is right, and its length is `right - left + 1`.

There is a `while` in a `for`. Is it O(n²)? Count in total: each character comes in once, and goes out **at most once**. So there are at most 2n movements: O(n).

:::tip[First visit?]
Learn the fixed window and the breathing window with its three movements. The table [Longest or shortest](#longest-or-shortest) is the most useful part for later. The smallest cover is Hard, and a good project for your second visit.
:::

## Why this matters

An interface allowed 100 requests per minute and customer. The first program counted per clock minute: from 12:00:00 to 12:00:59, and then again from 0. One customer sent 100 requests at 12:00:59, and 100 more at 12:01:00. Both minutes were fine for the counter. The database got 200 requests in two seconds, and fell over.

The right question was not "how many in this minute?", but "how many in the **last 60 seconds**, at any moment?". This is a window that slides. Such limits, averages over the last five minutes in Prometheus, alarms such as "more than 3 errors in 10 minutes", and TCP itself, all use it.

## Objectives

After this page you can:

- recognise problems about the best piece without gaps
- write the fixed window and the breathing window
- decide when to measure: after the repair, or during it
- keep the right data about the window: a sum, a set, or a table of counts
- explain why the cost is O(n), although there is a loop in a loop
- say when a sliding window does not work, and why

## Prerequisites

- [Two pointers](/programming/dsa/08-two-pointers/), the form in the same direction
- [Hash tables](/programming/dsa/06-hash-tables/): counting

## Mental model

```mermaid
flowchart LR
  R["right lets one in"] --> Q{"Window still right?"}
  Q -->|no| L["left throws one out"] --> Q
  Q -->|yes| M["measure"] --> R
```

A caterpillar on a branch: the head goes forward, then the tail follows as far as it must. Head and tail only go forward, never back.

**How you recognise it:** the text says "contiguous", "subarray", "substring" or "in a row", together with "longest", "shortest", "at most", "at least" or "how many". "Subsequence" is something else: it may have gaps, and is mostly a case for dynamic programming.

## In depth

### Longest or shortest

This is the point where most mistakes happen. **Longest** and **shortest** need different times to measure.

**Longest piece that is allowed:** the window is broken after a new value. Repair it, then measure.

```python norun
for right in range(n):
    let_in(right)
    while broken():
        throw_out(left); left += 1
    best = max(best, right - left + 1)        # after the repair
```

**Shortest piece that is enough:** the window becomes good after a new value. Now it is good, but perhaps too long. Measure, then try whether it can be shorter.

```python norun
for right in range(n):
    let_in(right)
    while good_enough():
        best = min(best, right - left + 1)    # during the shrinking
        throw_out(left); left += 1
```

> Example: all values are positive. Return the length of the shortest piece with a sum of at least `goal`. (On LeetCode: 209, Minimum Size Subarray Sum. Medium.)

```python title="shortest_enough.py"
def shortest_enough(sales, goal):
    best = None
    left = window = 0
    for right, amount in enumerate(sales):
        window += amount
        while window >= goal:
            length = right - left + 1
            best = length if best is None else min(best, length)
            window -= sales[left]
            left += 1
    return best or 0

print(shortest_enough([2, 3, 1, 2, 4, 3], 7))
```

```text
2
```

(`best or 0` gives 0 if `best` is still `None`.)

### Keep a table of counts

> You walk past trees with fruits, and have two baskets. Each basket holds only one kind. Which is the longest row of trees that you can harvest completely? In other words: the longest piece with **at most two different** values. (On LeetCode: 904, Fruit Into Baskets. Medium.)

A set is not enough here. When a 1 goes out on the left, there may be another 1 in the window. You need to know **how many** are left:

```python title="longest_two_kinds.py"
def longest_two_kinds(fruits):
    count = {}
    left = best = 0
    for right, fruit in enumerate(fruits):
        count[fruit] = count.get(fruit, 0) + 1
        while len(count) > 2:
            out = fruits[left]
            count[out] -= 1
            if count[out] == 0:
                del count[out]
            left += 1
        best = max(best, right - left + 1)
    return best

print(longest_two_kinds([0, 1, 2, 2]))
```

```text
3
```

The line `del count[out]` is easy to forget. Without it, kinds with the number 0 stay in the table, and `len(count)` is wrong. For "at most k different", replace the 2 by k. That is LeetCode 340.

### How many pieces?

> All values are positive. How many pieces have a product smaller than `limit`? `[10, 5, 2, 6]`, limit 100: 8. (On LeetCode: 713, Subarray Product Less Than K. Medium.)

Count, for each `right`, the pieces that **end there**. If the window from `left` to `right` is allowed, then so are all shorter ones that end at `right`. These are `right - left + 1` pieces:

| `right` | Window | Pieces that end here | How many |
| --- | --- | --- | --- |
| 0 | `[10]` | `[10]` | 1 |
| 1 | `[10, 5]`, product 50 | `[10, 5]`, `[5]` | 2 |
| 2 | 100 is too much, the 10 goes out: `[5, 2]` | `[5, 2]`, `[2]` | 2 |
| 3 | `[5, 2, 6]`, product 60 | `[5, 2, 6]`, `[2, 6]`, `[6]` | 3 |

1 + 2 + 2 + 3 = 8. A window with three values has three pieces that end at its right border, one for each place where they can begin.

```python title="count_products_below.py"
def count_products_below(numbers, limit):
    if limit <= 1:
        return 0
    product = 1
    left = total = 0
    for right, x in enumerate(numbers):
        product *= x
        while product >= limit:
            product //= numbers[left]
            left += 1
        total += right - left + 1
    return total

print(count_products_below([10, 5, 2, 6], 100))
```

```text
8
```

Each piece has exactly one end, so nothing is counted twice. **"Count what ends here"** is an idea that you will need again in dynamic programming. The special case `limit <= 1` is needed, because no product of positive whole numbers is below 1, and the `while` would throw out everything and run on.

A trick for "**exactly** k": windows can only do "at most". But exactly k = (at most k) - (at most k-1). Write one function for "at most", and call it twice.

### Four relatives that are asked often

**Replace at most k letters so that all are equal.** (LeetCode 424, Longest Repeating Character Replacement. Medium.) Which letter shall remain? The most frequent one in the window, of course. All others must be replaced. So the window is allowed if `length - (count of the most frequent letter) <= k`:

```python title="one_letter.py"
def one_letter(text, k):
    count, left, best = {}, 0, 0
    for right, c in enumerate(text):
        count[c] = count.get(c, 0) + 1
        while right - left + 1 - max(count.values()) > k:
            count[text[left]] -= 1
            left += 1
        best = max(best, right - left + 1)
    return best

print(one_letter("aababba", 1), one_letter("abab", 2))
```

```text
4 4
```

With 26 letters, `max(count.values())` costs at most 26 steps, so this is O(26 · n), and that is O(n).

**The window that never gets smaller.** In solutions of others, you will see `if` instead of `while` here. Usually that is a mistake. For the **longest** piece, it is a trick: we already have a window of length 5, so shorter ones are of no interest. Then the window only slides on or grows, and at the end its length is the answer. It is only right if each round tests the **whole** window, with counts that stay exact, as in this program. If you only test the new letter, or work with a set, it gives wrong answers. (The break-fix scenario of this lesson is exactly this mistake. There is one famous exception, which comes next.) So use it only if you can explain it. The `while` is always right.

**The version that most people write.** For the last problem (424), you will often see a program that never calculates `max(count.values())` again. It only keeps `top`, the largest count that has **ever** been reached:

```python title="mix_with_top.py"
def longest_with_changes(text, k):
    count, left, top = {}, 0, 0
    for right, c in enumerate(text):
        count[c] = count.get(c, 0) + 1
        top = max(top, count[c])
        if right - left + 1 - top > k:            # too long: slide on by one
            count[text[left]] -= 1
            left += 1
    return len(text) - left

print(longest_with_changes("AABABBA", 1), longest_with_changes("ABAB", 2))
```

```text
4 4
```

When letters leave on the left, `top` can be too large for the present window. Why is that no mistake? Follow `AABABBA` with k = 1. The window may be at most `top + k` long:

| Letter | Window | `top` | Allowed: top + 1 | |
| --- | --- | --- | --- | --- |
| A | A | 1 | 2 | |
| A | AA | 2 | 3 | |
| B | AAB | 2 | 3 | full: the free change is used |
| A | AABA | **3** | 4 | grows, because `top` grew |
| B | ABAB | 3 | 4 | slides. Really, no letter comes 3 times here |
| B | BABB | 3 | 4 | slides. Now the B has come 3 times |
| A | ABBA | 3 | 4 | slides |

Once the window is full, it can only get longer when `top` grows. And `top` only grows when a letter really has this count in the present window. So each new best length was really reached at that moment. A `top` that is too old, as in row 5, only makes the window slide on with the same length. It never makes it longer.

**Each letter in the piece at least k times.** (LeetCode 395. Medium.) `"ababbc"`, k = 2: `"ababb"`, so 5. Up to now, there was a silent promise: whatever is broken stays broken when it grows. Here it does not hold: `"aba"` is bad because of the single b, but `"abab"` is good. When should the left border move, then?

The trick: **fix something else.** Suppose somebody told me: "the piece has exactly 2 different letters". Then "at most 2 different letters" is a normal window, for which the promise holds. While it moves, I count two things: how many different letters are in it, and how many of these have **reached k**. If both numbers are equal, every letter in the window occurs often enough:

```algo
title "ababbc", k = 2, with at most 2 different letters
array a b a b b c
row different: 0
row reached_k: 0
step a, b, a: two different letters. Only the a has come twice. | mark blue 0-2 | row different: 2 | row reached_k: 1
step The second b: both have reached k. A good window, length 4. | mark green 0-3 | row different: 2 | row reached_k: 2
step The next b: still good, length 5. | mark green 0-4 | row different: 2 | row reached_k: 2
step The c is a third letter. Let go on the left until only two are left: b b c. The c has come only once. | mark gray 0-2; blue 3-5 | row different: 2 | row reached_k: 1 | note best: 5
```

I do not know the right number of different letters. But it can only be 1 to 26, so try all of them:

```python title="each_often.py"
def each_often(text, k):
    best = 0
    for allowed in range(1, len(set(text)) + 1):
        count, left, reached = {}, 0, 0
        for right, c in enumerate(text):
            count[c] = count.get(c, 0) + 1
            if count[c] == k:
                reached += 1                    # c has just become frequent enough
            while len(count) > allowed:
                out = text[left]
                if count[out] == k:
                    reached -= 1                # and here it stops being so
                count[out] -= 1
                if count[out] == 0:
                    del count[out]
                left += 1
            if len(count) == reached:
                best = max(best, right - left + 1)
    return best

print(each_often("ababbc", 2), each_often("aaabb", 3))
```

```text
5 3
```

At most 26 walks, so O(26 · n). Remember the thought: **if growing can repair a broken window, look for a quantity that you can fix,** so that growing can no longer repair anything.

**Words in place of letters.** (LeetCode 30, Substring with Concatenation of All Words. Hard.) A text shall contain all given words, each of length w, one directly after the other, in any order. An example: `"axteacupx"` and the words `cup` and `tea`: found at place 2. Cut the text into blocks of w letters. Then each block is one "letter", and the window moves by whole blocks, with a table of counts as before:

```algo
title "axteacupx", words of 3 letters: cup, tea. Three ways to cut
grid a x t e a c u p x / 1 1 1 2 2 2 3 3 3 / _ 1 1 1 2 2 2 _ _ / _ _ 1 1 1 2 2 2 _
names text cut_at_0 cut_at_1 cut_at_2
step Cut from place 0: axt, eac, upx. None of the words. | mark gray 1:0-1:8
step Cut from place 1: xte, acu. Nothing either. | mark gray 2:1-2:6
step Cut from place 2: tea, cup. Both words, each once. | mark green 0:2-0:7,3:2-3:7 | note found at place 2
```

For each new block, there are three cases:

1. **It is none of the given words.** No window may contain it. Empty the table, and begin anew behind it.
2. **It is one, but now it comes too often.** Let go of blocks on the left until it fits again.
3. **Otherwise** it simply comes in. If the window now has as many blocks as there are words, it is a place that we look for. (No word comes too often, and the number is right, so every word is there.)

```python title="all_words_together.py"
from collections import Counter

def all_words_together(text, words):
    w, wanted, found = len(words[0]), Counter(words), []
    for cut in range(w):
        left, count = cut, Counter()
        for i in range(cut, len(text) - w + 1, w):
            block = text[i:i + w]
            if block not in wanted:
                left, count = i + w, Counter()
                continue
            count[block] += 1
            while count[block] > wanted[block]:
                count[text[left:left + w]] -= 1
                left += w
            if i + w - left == w * len(words):
                found.append(left)
    return sorted(found)

print(all_words_together("axteacupx", ["cup", "tea"]), all_words_together("teateacup", ["cup", "tea"]))
```

```text
[2] [3]
```

A piece may begin anywhere, so there are w ways to cut the text, and each one gets its own window. Each has about n / w blocks. Together these are about n steps, and each cuts out a word with w letters: O(n · w).

### When it does not work

The window rests on a silent promise: **if a window is broken, then it stays broken when it grows. If it is too long, throwing out helps.** For a sum, this is true only if all values are positive.

`[2, -1, 2]`, goal 3: the window grows to 2, 1, 3, and all three are needed. Now take `[5, -10, 8]` with goal 8. After 5 and -10, the sum is -5. Then the 8 comes in: 3. The window says "not enough", but the 8 alone would do. The left border should have moved **although** the sum was too small. The rule is broken.

If the word **subsequence** occurs, gaps are allowed, and a window is out of the question. For "is it contained?", take [one finger in each text](/programming/dsa/08-two-pointers/#one-finger-in-each-text), which is O(n).

With negative values, you need prefix sums (the next lesson), for some questions together with a deque (lesson 15). So always look at the limits: `1 <= nums[i]` says "window is allowed", and `-10000 <= nums[i]` is a warning.

### Problem: the smallest cover

> Return the shortest piece of `text` that contains all characters of `wanted`, each as often as there. `"ADOBECODEBANC"` and `"ABC"`: `"BANC"`. (On LeetCode: 76, Minimum Window Substring. Hard.)

**Form:** shortest piece that is good enough. So: measure while shrinking.

**Question:** when is the window good? If for each wanted character there are enough. Comparing two tables in each step would work, but there is a finer way: keep **one** number, `missing`, that says how many characters are still needed:

```algo
title need A, B, C. missing falls to 0 when the window is good
array A D O B E C O D E B A N C
row need: A:1 B:1 C:1
row missing: 3
row best:
step A, B and C have come in. need is 0 for all three, and missing is 0: the window is good. Length 6. | at left=0 right=5 | mark blue 0-5 | row need: A:0 B:0 C:0 | row missing: 0 | row best: ADOBEC
step Shrink: the A goes out. We need one A again, so missing is 1. | at left=1 right=5 | mark gray 0; blue 1-5 | row need: A:1 B:0 C:0 | row missing: 1
step right runs on. A second B comes in: need for B becomes -1. That means: one B more than we want. missing does not change. | at left=1 right=9 | mark gray 0; blue 1-8; orange 9 | row need: A:1 B:-1 C:0
step The next A comes in. Good again. | at left=1 right=10 | mark gray 0; blue 1-10 | row need: A:0 B:-1 C:0 | row missing: 0
step Shrink: D, O, then the first B. need for B goes from -1 to 0. It is not above 0, so nothing is missing! E goes, too. | at left=5 right=10 | mark gray 0-4; blue 5-10 | row need: A:0 B:0 C:0
step The C goes out: need for C is 1, something is missing. | at left=6 right=10 | mark gray 0-5; blue 6-10 | row need: A:0 B:0 C:1 | row missing: 1
step The last C comes in. Shrink down to BANC. Length 4. | at left=9 right=12 | mark gray 0-8; green 9-12 | row need: A:0 B:0 C:0 | row missing: 0 | row best: BANC
```

```python title="smallest_cover.py"
from collections import Counter

def smallest_cover(text, wanted):
    need = Counter(wanted)          # how many of each are still needed
    missing = len(wanted)           # how many characters are missing in all
    best = (0, len(text) + 1)
    left = 0
    for right, c in enumerate(text):
        if need[c] > 0:
            missing -= 1
        need[c] -= 1                # can become negative: more than enough
        while missing == 0:
            if right - left < best[1] - best[0]:
                best = (left, right)
            out = text[left]
            need[out] += 1
            if need[out] > 0:
                missing += 1
            left += 1
    if best[1] > len(text):
        return ""
    return text[best[0]:best[1] + 1]

print(smallest_cover("ADOBECODEBANC", "ABC"))
```

```text
BANC
```

A negative number in `need` means "there are more in the window than wanted". Such a character can go out without harm. Characters that nobody wants are always negative or 0, so they never touch `missing`. Now cover the picture and follow the table once by hand, for `"ABBC"` and `"BC"`. This is the best test of whether you have understood it.

Time O(n), memory O(different characters).

## Worked example

**Problem: Repairing a streak.** A list shows for each day whether the café reached its goal: 1 or 0. You may turn up to k zeros into ones (with free cake). Return the length of the longest streak of ones that is possible. `[1, 1, 0, 0, 1, 1, 1, 0, 1]`, k = 1. (On LeetCode: 1004, Max Consecutive Ones III. Medium.)

1. **By hand.** The three ones in the middle, plus the zero after them, plus the 1: length 5.
2. **Say it differently.** "Turn k zeros into ones" sounds as if we must change something, and try many combinations. But in the end, we look for the **longest piece with at most k zeros**. Now it is a window. This step, from "do" to "find a piece with ...", is the real work.
3. **What do I keep?** One number: the zeros in the window.
4. **Longest,** so: let in, repair, measure.

```python title="streak.py"
def longest_streak(days, k):
    left = zeros = best = 0
    for right, day in enumerate(days):
        zeros += day == 0
        while zeros > k:
            zeros -= days[left] == 0
            left += 1
        best = max(best, right - left + 1)
    return best

print(longest_streak([1, 1, 0, 0, 1, 1, 1, 0, 1], 1))
```

```text
5
```

(`day == 0` is `True` or `False`, and Python calculates with these as 1 and 0.)

5. **Edges:** k = 0 gives the longest streak without repair. More zeros allowed than there are: the whole list. An empty list: 0.
6. **Cost:** O(n), O(1) memory.

## Demo lab

1. Solve `best_week`, `longest_different` and `shortest_enough` with the judge.
2. In `shortest_enough`, move the measuring behind the `while`, as in the form for "longest". Which answers come out? Why?
3. Build the limit for requests from "Why this matters". It is a class, because the limit and the times belong together: `__init__` runs at `Limiter(...)`, and `self` is the object that keeps them ([short explanation](/programming/dsa/01-what-is-an-algorithm/#python-that-you-will-meet)). It allows `limit` requests in any span of `seconds`:

   ```python title="limiter.py"
   from collections import deque

   class Limiter:
       def __init__(self, limit, seconds):
           self.limit, self.seconds = limit, seconds
           self.times = deque()

       def allow(self, now):
           while self.times and self.times[0] <= now - self.seconds:
               self.times.popleft()
           if len(self.times) >= self.limit:
               return False
           self.times.append(now)
           return True

   limiter = Limiter(limit=2, seconds=10)
   print([limiter.allow(t) for t in (0, 9, 10, 11, 12, 19)])
   ```

   ```text
   [True, True, True, False, False, True]
   ```

   A `deque` is a list that is quick at both ends (lesson 15). Which line is "let in", which one is "throw out"?
4. How much memory does this limiter need per customer? What would you do for a million customers with a limit of 10,000 each?

<details>
<summary>Solutions</summary>

2. After the loop, the window is just **not** enough any more. Its length is by one too short, and pieces that never reached the goal are measured, too.
3. `append` lets in, `popleft` throws out. At t = 10, the request of t = 0 is exactly 10 seconds old, and is thrown out.
4. Up to `limit` times. For many customers, count in small steps: one counter per second or per minute, and add up the last ones. It is a little less exact and needs only a few numbers per customer.

</details>

## Exercises

**Recall**

1. Why does a window over n values with a `while` in a `for` cost only O(n)?
2. Longest and shortest: when do you measure?
3. For which values does the window for "sum of at least goal" work?

**Apply**

4. **Medium: Two kinds.** `python3 judge.py longest_two_kinds`.
5. **Medium: Products.** `python3 judge.py count_products_below`.
6. Does `text` contain a piece that consists of the letters of `word` in any order? `"eidbaooo"` and `"ab"`: yes, `ba`. (On LeetCode: 567, Permutation in String. Medium.) Which kind of window is it?

**Troubleshoot**

7. A colleague sets `left = last[letter] + 1` in place of the `while` loop in `longest_different`, with a dictionary `last` of positions. For `"abba"`, the result is 3. What is missing?
8. `best_week` gives wrong sums from the second window on. The line is `window += sales[new] - sales[new - k + 1]`. Explain it with k = 3.
9. A window for "shortest piece with sum of at least goal" fails for `[84, -37, 32, 40, 95]` and goal 167. Why?

**Design**

10. An alarm should ring if there are more than 3 failed logins of the same address within 10 minutes. The log is sorted by time. Which structure do you need?
11. "How many pieces have **exactly** two different values?" Describe the solution without new code.
12. **Hard: The smallest cover.** Close this page and write `smallest_cover`. If you get stuck: which form is it, and what must you know about the window?

<details>
<summary>Solutions</summary>

1. Each value comes in once and goes out at most once: together at most 2n steps.
2. Longest: after the repair. Shortest: while shrinking, as long as the window is still good.
3. For positive ones (zeros do no harm). With negative values, a longer window can have a smaller sum.
4. See [Keep a table of counts](#keep-a-table-of-counts).
5. See [How many pieces](#how-many-pieces).
6. A **fixed** window with the length of `word`. Keep the counts, and compare them in each step:

   ```python title="contains_mixed.py"
   from collections import Counter

   def contains_mixed(text, word):
       k = len(word)
       need = Counter(word)
       window = Counter(text[:k])
       if window == need:
           return True
       for new in range(k, len(text)):
           window[text[new]] += 1
           window[text[new - k]] -= 1
           if window == need:
               return True
       return False

   print(contains_mixed("eidbaooo", "ab"), contains_mixed("eidboaoo", "ab"))
   ```

   ```text
   True False
   ```

   Two `Counter` are equal if all counts are equal, and entries with 0 do not disturb. With at most 26 letters, the comparison has a fixed cost.

7. `left` may never go back. At the second a, `last["a"] + 1` is 1, but `left` is already at 2. Write `left = max(left, last[letter] + 1)`.
8. With k = 3 and `new = 3`, position 0 must go out: 3 - 3 = 0. The line takes out position 1.
9. The -37 makes the sum smaller when the window grows. The window 84 - 37 + 32 + 40 = 119 is not enough. With 95, it is 214. Shrinking gives 214 - 84 = 130, which is below the goal, so it stops. But -37 should go out, too: 32 + 40 + 95 = 167. This is LeetCode 862, Hard.
10. A dictionary from address to a `deque` of times. For each failed login: append, throw out what is older than 10 minutes, check the length.
11. (Pieces with at most two different values) - (pieces with at most one). Count both with `total += right - left + 1`.
12. Shortest piece that is good enough. You must know whether all wanted characters are inside: the table `need` and the number `missing`.

</details>

## Break-fix scenario

Time limit: 15 minutes. This function should find the longest piece without a repeated character:

```python title="broken.py"
def longest_different(text):
    inside = set()
    left = best = 0
    for right, letter in enumerate(text):
        if letter in inside:
            inside.remove(text[left])
            left += 1
        inside.add(letter)
        best = max(best, right - left)
    return best
```

Test it with `python3 judge.py longest_different broken/09.py`. Two mistakes. For one of them, the text needs at least four characters. Find the text first.

<details>
<summary>Solution</summary>

1. The length of a window from `left` to `right`, both included, is `right - left + 1`. For `"a"`, the function says 0.
2. `if` must be `while`. For `"abbc"`: when the second b comes, only the a goes out. The first b is still in the window, but the set knows only one b. Then the c comes, and the piece `"bbc"` counts as good: 3 in place of 2. **Repair until it is right**, not once.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The sum of a window of 4 values is 20. The value 3 goes out, 8 comes in. Type the new sum.
= 25
! 20 - 3 + 8.

? A window goes from position 4 to position 9, both included. Type its length.
= 6
! right - left + 1.

? "The longest piece with at most k zeros." When do you measure?
- Before the new value comes in
+ After the window has been repaired
- While you throw out
! For "longest", the repaired window is the best one that ends here.

? "The shortest piece with a sum of at least 100." When do you measure?
+ While you shrink, as long as it is still enough
- After the shrinking loop
- Only at the end
! After the loop, the window is just too small.

? Why is the cost O(n), although `while` stands in `for`?
- `while` runs at most once
+ Each value goes out at most once in the whole run
- Python optimises it
! At most n values in and n values out.

? For which list is the window for "sum at least goal" NOT safe?
- `[1, 5, 2, 8]`
+ `[4, -3, 6]`
- `[7, 7, 7]`
! With negative values, a longer window can have a smaller sum.

? The window allows at most two kinds, and a value goes out on the left. Why is a set not enough?
- It is too slow
+ You must know whether another one of its kind is still inside
- Sets cannot hold numbers
! Counts tell you when a kind is really gone.

? The window from left to right is allowed, and so are all smaller ones in it. How many allowed pieces end at `right`?
+ right - left + 1
- 1
- right + 1
! One for each possible start.

? Which word tells you that a sliding window does NOT fit?
- Substring
- Contiguous
+ Subsequence
! A subsequence may have gaps.

? How do you count pieces with exactly k different values?
- With one window
+ At most k, minus at most k - 1
- Sort the list first
! Windows can only guarantee "at most".
```

## Common mistakes

- **`if` in place of `while`** when repairing. (Only for the longest piece it can be a [deliberate trick](#four-relatives-that-are-asked-often).)
- **Forgetting `+ 1`** in the length.
- **Throwing out with the wrong position:** the value at `left`, and only then `left += 1`.
- **Leaving counts of 0 in the table** when `len(count)` matters.
- **Using a window with negative numbers**, because the example had only positive ones.

## In production

- **Prometheus:** `rate(http_requests_total[5m])` looks at the last five minutes, at each moment anew.
- **Limits for requests:** the sliding window, and its cheaper relatives such as the token bucket. Fixed minutes have the hole at the border.
- **TCP** uses a sliding window in the literal sense: how many bytes may be on the way without an answer. ([TCP and UDP](/networking/18-tcp-and-udp/))
- **Moving averages** smooth noisy measurements, so that an alarm does not ring for one single peak.

## The same idea in other languages

The pattern is only positions and a small table, so it looks the same everywhere.

- **[Go](/programming/go/06-maps/):** `delete(count, k)` when a number reaches 0. For bytes, `var count [256]int` is quicker than a map.
- **[Rust](/programming/rust/16-collections/):** slices have `windows(k)`, which gives all fixed windows one after the other.
- **SQL:** `AVG(sales) OVER (ORDER BY day ROWS 6 PRECEDING)` is a fixed window of seven days, calculated by the database.

## Oral questions

1. *How do you recognise a sliding window problem?* Strong answer: a piece without gaps, longest or shortest or how many, a condition that gets worse in one direction only. ([Mental model](#mental-model))
2. *Why is it linear?* Strong answer: both borders only go forward, at most 2n movements. ([A window that breathes](#a-window-that-breathes))
3. *What changes between "longest" and "shortest"?* Strong answer: the condition of the loop and the time of measuring, with an example. ([Longest or shortest](#longest-or-shortest))
4. *When does it fail?* Strong answer: negative values with sums; the promise that growing makes it only better or only worse; prefix sums as the way out. ([When it does not work](#when-it-does-not-work))
5. *Design a limit for requests without the hole at the full minute.* Strong answer: times in a queue per customer, or small counters, with memory and exactness compared. ([Demo lab](#demo-lab))

## Cheat sheet

| Form | Skeleton |
| --- | --- |
| Fixed size k | `window += a[new] - a[new - k]` |
| Longest allowed | Let in; `while broken:` out; `best = max(best, right - left + 1)` |
| Shortest enough | Let in; `while good:` measure, out |
| Count allowed pieces | After the repair: `total += right - left + 1` |
| Exactly k | At most k, minus at most k - 1 |
| What to keep | Sum, set, table of counts, one number `missing` |
| Signal words | In a row, substring, subarray; longest, shortest, at most |
| Warning | Negative values, "subsequence" |

## Primary sources

- [Prometheus: `rate()`](https://prometheus.io/docs/prometheus/latest/querying/functions/#rate)
- [RFC 9293: TCP, managing the window](https://www.rfc-editor.org/rfc/rfc9293#name-managing-the-window)
- [Python: `collections.deque`](https://docs.python.org/3/library/collections.html#collections.deque)

```next
You find the best piece of a list in one walk, and you know when the window lies.
Lena is proud. The guest writes a -200 into the list of sales: "On this day, the coffee machine had to be repaired. Your window does not like that. And Mira does not want one week. She wants to ask for **any** two days, all day long, and does not want to wait."
/programming/dsa/10-prefix-sums/ | Prefix sums
```
