---
title: Two pointers
description: Two positions that move towards each other or in the same direction, and why they turn a loop in a loop into a single walk.
sidebar:
  label: Two pointers
  order: 8
---

*Tested with Python 3.14.6. Time: about 100 minutes with the lab.*

```story
A sorted price list with 200,000 lines. Which two cost exactly 10 together, without a dictionary?
Lena puts one finger on the cheapest price and one on the most expensive. Together, they make 14. Too much.
"Which finger do you move?" asks the guest. Lena thinks. If she moves the left one, the sum gets even larger. So the right one. "And how many pairs have you just ruled out with this one movement?"
```

```guess
? n sorted prices. The cheapest and the most expensive together are too much. You move the right finger one place to the left. How many pairs do you never have to look at again?
- One
- Two
+ All pairs with the most expensive price, about n
! If it is too much even with the **cheapest** partner, it is too much with every partner. One movement rules out a whole row of pairs. After n movements, all n²/2 pairs are decided.
```

## The basics first

### Towards each other

A "pointer" here is nothing but a variable that holds a position. Two of them, one at each end, walk towards each other:

```algo
title Which two values of the sorted list make 10?
array 2 3 5 8 11
step 2 + 11 = 13. Too much. The 11 is too large even for the smallest partner, so it is out. | at left=0 right=4 | mark blue 0,4
step 2 + 8 = 10. Found. | at left=0 right=3 | mark green 0,3; gray 4 | note answer [0, 3]
```

And a second search, for the sum 13 in another list:

```algo
title Sum 13: sometimes the left one must move
array 1 4 6 7 9
step 1 + 9 = 10. Too little. The 1 is too small even for the largest partner. Move left. | at left=0 right=4 | mark blue 0,4
step 4 + 9 = 13. Found. | at left=1 right=4 | mark green 1,4; gray 0 | note answer [1, 4]
```

```python title="pair_in_sorted.py"
def pair_in_sorted(prices, target):
    left, right = 0, len(prices) - 1
    while left < right:
        total = prices[left] + prices[right]
        if total == target:
            return [left, right]
        if total < target:
            left += 1
        else:
            right -= 1
    return []

print(pair_in_sorted([2, 3, 5, 8, 11], 10))
print(pair_in_sorted([1, 4, 6, 7, 9], 13))
```

```text
[0, 3]
[1, 4]
```

(On LeetCode: 167, Two Sum II, Input Array Is Sorted. Medium.)

In each round, one of the two moves by one. Together they can move at most n - 1 times: **O(n) time, O(1) memory.** The dictionary from lesson 06 needs O(n) memory, but does not need sorted data.

### Why nothing is missed

This is the heart of it, and the question that an interviewer will ask. Say it like this:

> If the sum is too small, then `prices[left]` is too small **with the largest partner that is still possible**. So it cannot be part of any answer. I may throw it away.

Each movement throws away one value for which it is **certain** that it is not needed. The answer, if there is one, is always among the values between the two fingers. (This is a loop invariant from lesson 03.)

This works only because the list is **sorted**. In an unsorted list, moving the left finger could make the sum larger or smaller, and nothing would be certain.

### In the same direction: one reads, one writes

The second form. Both begin on the left. The **reader** looks at each value. The **writer** marks the place where the next good value belongs.

> Move all zeros to the end. The others keep their order. In place. (On LeetCode: 283, Move Zeroes. Easy.)

```algo
title The reader runs ahead, the writer waits for good values
array 0 3 0 1 12
step Reader on 0: not good. Only the reader moves. | at write=0 read=0 | mark orange 0
step Reader on 3: good. Swap it to the writer's place. Both move. | at write=0 read=1 | mark blue 0,1
step Reader on 0: only the reader moves. | array 3 0 0 1 12 | at write=1 read=2 | mark green 0; orange 2
step Reader on 1: swap. | at write=1 read=3 | mark green 0; blue 1,3
step Reader on 12: swap. | array 3 1 0 0 12 | at write=2 read=4 | mark green 0,1; blue 2,4
step Finished. Left of the writer: all good values, in their old order. | array 3 1 12 0 0 | mark green 0-2; gray 3,4
```

```python title="zeros_to_end.py"
def zeros_to_end(numbers):
    write = 0
    for read in range(len(numbers)):
        if numbers[read] != 0:
            numbers[write], numbers[read] = numbers[read], numbers[write]
            write += 1

numbers = [0, 3, 0, 1, 12]
zeros_to_end(numbers)
print(numbers)
```

```text
[3, 1, 12, 0, 0]
```

The writer can never overtake the reader, so nothing unread is overwritten. The invariant: **everything left of `write` is finished.** At the end, `write` is also the number of good values.

:::tip[First visit?]
Learn the two forms and the sentence why nothing is missed. The problem with three numbers is one of the most frequent interview problems of all. "Rain" is Hard. Read it, and try it again in a month.
:::

## Why this matters

Two systems each wrote a sorted file with 40 million account numbers. A night job had to find the accounts that were missing on one side. The first version loaded both files into sets and needed 9 GB of memory. The machine had 8. The second version opened both files, and read **one line of each**. If they are equal, read on in both. If one is smaller, it is missing on the other side, so read on only there. It needs a few kilobytes of memory, for files of any size.

This is the two pointers pattern, with files in place of lists. `comm`, `join` and the merge join of a database work like this.

## Objectives

After this page you can:

- recognise from the text when two pointers fit
- write the two forms: towards each other, and reader and writer
- give the argument why a movement never throws away an answer
- find all triples with a given sum, without duplicates
- merge two sorted lists, also in place
- solve "most water" and "rain"

## Prerequisites

- [Arrays](/programming/dsa/05-arrays/): changes in place
- [Texts](/programming/dsa/07-strings/): the palindrome was the first form

## Mental model

```mermaid
flowchart TB
  Q{"What do you have?"}
  Q -->|"sorted, looking for a pair"| A["Towards each other<br/>left and right"]
  Q -->|"same from both sides"| A
  Q -->|"clean up in place"| B["Same direction<br/>read and write"]
  Q -->|"two sorted lists"| C["One pointer in each<br/>move the smaller one"]
  Q -->|"a linked list"| D["Slow and fast<br/>lesson 12"]
```

**How you recognise it:** the data is sorted, or may be sorted, and you look for a pair or triple. Or the text says "in place" and "keep the order". Or there are two sorted lists.

## In depth

### Remove duplicates from a sorted list

> Keep each value once, at the front of the list. Return how many there are. (On LeetCode: 26, Remove Duplicates from Sorted Array. Easy.)

A value is good if it differs from **the last one that was written**:

```python title="dedupe.py"
def dedupe(numbers):
    write = 0
    for x in numbers:
        if write == 0 or x != numbers[write - 1]:
            numbers[write] = x
            write += 1
    return write

a = [1, 1, 2, 3, 3, 3]
print(dedupe(a), a)
```

```text
3 [1, 2, 3, 3, 3, 3]
```

Lesson 5 warned about changing a list while a loop walks through it. Here it is safe: nothing is inserted or removed, and `write` never stands ahead of the place that is being read.

What stands behind the first 3 values does not matter. The judge looks only at the front part. If each value may stay **twice**, compare with `numbers[write - 2]`, and begin comparing at `write >= 2`. That is LeetCode 80. One small change, and a Medium problem is solved.

### Three colours

> A list holds only 0, 1 and 2. Sort it in place, in one walk. (On LeetCode: 75, Sort Colors. Medium.)

Now with **three** pointers. Zeros are collected at the left, twos at the right, and what is in between is still unknown or a one:

- before `low`: only 0
- from `low` to `i - 1`: only 1
- from `i` to `high`: not looked at yet
- after `high`: only 2

```algo
title Green 0, orange 1, purple 2, white is unknown
array 2 0 2 1 1 0
step a[i] is 2: swap it with high. The 0 from the end comes to the front. | at low=0 i=0 high=4 | set 0=0 5=2 | mark purple 5
step i did not move, so we now look at this 0. Swap it with low (here: itself). Both go on. | at low=1 i=1 high=4 | mark green 0; purple 5
step 0 again. | at low=2 i=2 high=4 | mark green 0,1; purple 5
step a[i] is 2: swap it with high. A 1 comes to the front. | at low=2 i=2 high=3 | set 2=1 4=2 | mark green 0,1; purple 4,5
step 1: it may stay. Only i goes on. The same for the next one. | at low=2 i=4 high=3 | mark green 0,1; orange 2,3; purple 4,5
step i has passed high: nothing is unknown any more. | at low=2 i=4 high=3 | mark green 0,1; orange 2,3; purple 4,5 | note sorted
```

```python title="three_colours.py"
def three_colours(a):
    low, i, high = 0, 0, len(a) - 1
    while i <= high:
        if a[i] == 0:
            a[low], a[i] = a[i], a[low]
            low += 1
            i += 1
        elif a[i] == 2:
            a[high], a[i] = a[i], a[high]
            high -= 1
        else:
            i += 1

a = [2, 0, 2, 1, 1, 0]
three_colours(a)
print(a)
```

```text
[0, 0, 1, 1, 2, 2]
```

Why does `i` not move after the swap with `high`? Because the value that came from the right **has not been looked at yet**. The one that came from the left has. This is the question everybody gets wrong at first. The algorithm is called the **Dutch national flag** and was invented by Edsger Dijkstra. It is also a part of quicksort (lesson 18).

### Three numbers with the sum 0

> Return all **different** triples of values whose sum is 0. `[-1, 0, 1, 2, -1, -4]` gives `[[-1, -1, 2], [-1, 0, 1]]`. (On LeetCode: 15, 3Sum. Medium.)

All triples would be O(n³). Now use what you know. If the first number is **fixed**, say -4, then you look for a pair with the sum 4. And for a sorted list, a pair costs O(n). So: sort, then for each first number one walk with two fingers. O(n log n + n · n) = O(n²).

The harder part is to avoid duplicates. As the list is sorted, equal values stand side by side. Skip them:

```python title="triples_to_zero.py"
def triples_to_zero(numbers):
    a = sorted(numbers)
    result = []
    for i in range(len(a) - 2):
        if a[i] > 0:
            break                              # three positive numbers never make 0
        if i > 0 and a[i] == a[i - 1]:
            continue                           # this first number was done already
        left, right = i + 1, len(a) - 1
        while left < right:
            total = a[i] + a[left] + a[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                result.append([a[i], a[left], a[right]])
                left += 1
                while left < right and a[left] == a[left - 1]:
                    left += 1                  # the same second number again
    return result

print(triples_to_zero([-1, 0, 1, 2, -1, -4]))
print(triples_to_zero([0, 0, 0, 0]))
```

```text
[[-1, -1, 2], [-1, 0, 1]]
[[0, 0, 0]]
```

Look closely at `a[i] == a[i - 1]`. It compares with the one **before**, not after. With `a[i + 1]`, you would skip the first -1, and lose the triple `[-1, -1, 2]`, which needs both. This line is wrong in most first attempts.

The idea behind it is large: **fix one thing, and the problem becomes one that you know.** Four numbers (LeetCode 18) are two loops around the same walk.

### The most water

> Thin walls stand in a row. Which two of them hold the most water? Amount = distance × height of the **lower** wall. (On LeetCode: 11, Container With Most Water. Medium.)

Nothing is sorted here. Still, there is an argument for throwing something away:

```python title="most_water.py"
def most_water(walls):
    left, right = 0, len(walls) - 1
    best = 0
    while left < right:
        height = min(walls[left], walls[right])
        best = max(best, height * (right - left))
        if walls[left] < walls[right]:
            left += 1
        else:
            right -= 1
    return best

print(most_water([1, 8, 6, 2, 5, 4, 8, 3, 7]))
```

```text
49
```

```algo
title Most water: always move the lower wall
array 1 8 6 2 5 4 8 3 7
row best:
step Walls 1 and 7, distance 8: 1 * 8 = 8. The 1 is the lower one, so it leaves. | mark blue 0,8 | row best: 8
step Walls 8 and 7, distance 7: 7 * 7 = 49. Now the 7 is the lower one. | mark gray 0; green 1,8 | row best: 49
step Walls 8 and 3, distance 6: 18. The 3 leaves. | mark gray 0,8; blue 1,7 | row best: 49
step Walls 8 and 8, distance 5: 40. Equal. Either may go. | mark gray 0,7,8; blue 1,6 | row best: 49
step The others are nearer and lower. 49 remains. | mark green 1,8 | note 49
```

Why move the **lower** one? Suppose the left wall is lower. Every other partner of it stands **nearer**, so the distance gets smaller. And the height cannot be more than the left wall, as it is the limit. So with the left wall, no better pair is possible. Throw it away. If both are equal, either may go: both are the limit, and a better pair would need two higher walls.

Two pointers do not need sorted data. They need **an argument that one end can be ruled out**. If you find such an argument, you have the solution. If you do not, two pointers is the wrong tool, even if it "somehow works" for the example.

### Merge two sorted lists

One pointer in each list. The smaller value goes into the result, and its pointer moves:

```python title="merge.py"
def merge(a, b):
    result = []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            result.append(a[i])
            i += 1
        else:
            result.append(b[j])
            j += 1
    return result + a[i:] + b[j:]

print(merge([1, 4, 7], [2, 9]))
```

```text
[1, 2, 4, 7, 9]
```

After the loop, one of the lists is empty, and the rest of the other one is appended. O(a + b). This small function is half of merge sort (lesson 18).

> Now in place: `first` has room for `second` at its end. (On LeetCode: 88, Merge Sorted Array. Easy.)

From the front, you would overwrite values that are still needed. But at the **back** is free space. So fill from the back, with the **largest** first:

```python title="merge_into.py"
def merge_into(first, m, second):
    i, j = m - 1, len(second) - 1
    for write in range(len(first) - 1, -1, -1):
        if j < 0:
            break                      # the rest of first is in place already
        if i >= 0 and first[i] > second[j]:
            first[write] = first[i]
            i -= 1
        else:
            first[write] = second[j]
            j -= 1

first = [1, 4, 7, 0, 0]
merge_into(first, 3, [2, 9])
print(first)
```

```text
[1, 2, 4, 7, 9]
```

**If you would overwrite something on the way forward, try the way back.** This saves a second list in many problems.

### Problem: rain

> Columns of different heights stand side by side. After rain, water stays between them. How much? `[3, 0, 2, 0, 4]` gives 7. (On LeetCode: 42, Trapping Rain Water. Hard.)

```algo
title Water over each column = lower of the two highest walls, minus its own height
grid _ _ _ _ # / # ~ ~ ~ # / # ~ # ~ # / # ~ # ~ #
cols 3 0 2 0 4
step The # are columns, seen from the side. Water ~ stays between them. | mark gray 1:0-3:0,2:2-3:2,0:4-3:4 ; blue 1:1-1:3,2:1,3:1,2:3,3:3
step Look at one column only: the 0 at position 1. The highest wall to its left is 3, to its right 4. | mark orange 1:0-3:0,0:4-3:4; blue 1:1,2:1,3:1
step The lower one is the limit: water stands up to 3. Over this column, there are 3 - 0 = 3. | mark green 1:1,2:1,3:1
step Over the 2: 3 - 2 = 1. Over the last 0: 3. Together 3 + 1 + 3 = 7. | mark blue 1:1-1:3,2:1,3:1,2:3,3:3 | note rain = 7
```

**Step 1, the idea.** Do not think of whole lakes. Think of **one column**. The water over it = min(highest on the left, highest on the right) - own height, if this is positive.

**Step 2, simple.** For each column, search both maxima: O(n²).

**Step 3, remember.** Calculate the maxima from the left in one walk, and from the right in another. O(n) time, O(n) memory. This is already a good answer.

```python title="rain_lists.py"
def rain_lists(heights):
    n = len(heights)
    from_left, from_right = heights[:], heights[:]
    for i in range(1, n):
        from_left[i] = max(from_left[i - 1], heights[i])
    for i in range(n - 2, -1, -1):
        from_right[i] = max(from_right[i + 1], heights[i])
    print(from_left, from_right)
    return sum(min(from_left[i], from_right[i]) - heights[i] for i in range(n))

print(rain_lists([3, 0, 2, 0, 4]))
```

```text
[3, 3, 3, 3, 4] [4, 4, 4, 4, 4]
7
```

Here, both maxima include the column itself. Then the water is never negative.

**Step 4, two pointers.** You do not need both maxima exactly. You need the **smaller** one. Let `left` and `right` walk towards each other. `high_left` is the highest wall that the left pointer has passed, `high_right` the same for the right one. Suppose that `high_left` is 3 and `high_right` is 4. Now look at the column at `left`:

- Its highest wall on the left is **exactly** `high_left`: we have seen everything there.
- Its highest wall on the right is **at least** `high_right`. There may be a higher one in between, but it does not matter.
- So the smaller one is `high_left`, for certain. This column is finished.

If `high_right` is the lower one, the same holds for the column at `right`.

```algo
title Rain with two pointers
array 3 0 2 0 4
row high_left: 0
row high_right: 0
row water: 0
step Both are 0: take the left column, 3. high_left becomes 3. No water over it. | at left=0 right=4 | mark blue 0 | row high_left: 3
step high_right (0) is lower now, so take the right column, 4. high_right becomes 4. | at left=1 right=4 | mark blue 4 | row high_right: 4
step high_left (3) is lower: the column 0 on the left is certain. 3 - 0 = 3. | at left=1 right=3 | mark green 1 | row water: 3
step Again left: 3 - 2 = 1. | at left=2 right=3 | mark green 2 | row water: 4
step Again left: 3 - 0 = 3. The pointers meet and pass. | at left=3 right=3 | mark green 3 | row water: 7 | note 7
```

```python title="rain.py"
def rain(heights):
    left, right = 0, len(heights) - 1
    high_left = high_right = 0
    water = 0
    while left <= right:
        if high_left <= high_right:
            high_left = max(high_left, heights[left])
            water += high_left - heights[left]
            left += 1
        else:
            high_right = max(high_right, heights[right])
            water += high_right - heights[right]
            right -= 1
    return water

print(rain([3, 0, 2, 0, 4]))
print(rain([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]))
```

```text
7
6
```

What if the column itself is higher than `high_left`? Then `max` first raises `high_left` to its height, and the water is 0: right, nothing stands on top of the highest wall. O(n) time, O(1) memory. As the maximum is updated **before** the subtraction, the water is never negative. In an interview, go through steps 1 to 3 aloud. Most candidates who jump directly to step 4 learned it by heart, and the interviewer notices.

### One finger in each text

> Is `short` contained in `long`, if you may leave out letters? "ace" is in "abcde", "aec" is not. (On LeetCode: 392, Is Subsequence. Easy.)

A **subsequence** keeps the order, but may have gaps. One finger stands in each text. The finger in the long text always moves, the one in the short text only when the letter fits:

```algo
title "ace" in "abcde"
grid a b c d e / a c e _ _
names long short
step a fits a: both fingers move. | mark green 0:0,1:0
step b does not fit c: only the upper finger moves. | mark green 1:0; gray 0:1; orange 1:1
step c fits. Then d does not fit. | mark green 1:0,1:1,0:2; gray 0:3; orange 1:2
step e fits. The short text is finished: yes. | mark green 0:0,0:2,0:4,1:0-1:2 | note O(length of the long text)
```

```python title="is_inside.py"
def is_inside(short, long):
    k = 0                                    # so many letters of short are found
    for c in long:
        if k < len(short) and short[k] == c:
            k += 1
    return k == len(short)

print(is_inside("ace", "abcde"), is_inside("aec", "abcde"), is_inside("", "abc"))
```

```text
True False True
```

**Why may I take the first letter that fits?** Because taking it earlier never does harm: all places that come after a later one also come after the earlier one. So the earliest place leaves the most room. This needs no trying, and no table.

:::note[The word "subsequence" alone does not mean dynamic programming]
"Is it one?" is this simple walk. Only questions such as "the longest common one" or "how many ways?" need a table (lesson 35).
:::

**And from both sides.** The same walk can answer more. Write down for each beginning of the short text **where in the long text it is finished at the earliest**. And from the right, for each end of the short text, **where it can begin at the latest**. With both lists, you can join any beginning with any end:

> You may cut **one block** (a piece without gaps) out of `short`. How short can this block be, so that the rest is a subsequence of `long`? `short = "abcde"` and `long = "xabzde"`: cut out the "c", and "abde" fits. So 1. (Similar on LeetCode: 2565, Subsequence With the Minimum Score. Hard.)

What remains is always a beginning `short[:i]` and an end `short[j:]`. They fit if the beginning is finished **before** the end begins: `first[i] <= last[j]`. If i grows, `first[i]` grows too, so j can only move to the right as well. That is two pointers again:

```python title="shortest_cut.py"
def shortest_cut(short, long):
    n, m = len(short), len(long)
    first = [0] + [m + 1] * n                # first[i]: after so many letters of long, short[:i] is found
    k = 0
    for p, c in enumerate(long):
        if k < n and short[k] == c:
            k += 1
            first[k] = p + 1
    last = [-1] * n + [m]                    # last[j]: short[j:] fits into long[last[j]:]
    k = n
    for p in range(m - 1, -1, -1):
        if k > 0 and short[k - 1] == long[p]:
            k -= 1
            last[k] = p

    best, j = n, 0
    for i in range(n + 1):
        if first[i] > m:                     # this beginning does not fit any more
            break
        j = max(j, i)
        while first[i] > last[j]:
            j += 1
        best = min(best, j - i)
    return best

print(shortest_cut("abcde", "xabzde"), shortest_cut("cde", "xyz"), shortest_cut("abc", "aabbcc"))
```

```text
1 3 0
```

Follow the two lists for "abcde": `first` is 0, 2, 3, then "does not fit" (there is no c). `last` says for "de" 4, for "e" 5, and for the empty end 6. "ab" is finished after 3 letters, "de" begins at place 4: they fit together, and only the c is lost.

O(n + m). The signal: a condition must hold for "a beginning and an end", or for each place where one could cut. Then calculate everything **from the left** and everything **from the right** beforehand, and only join the two in the last walk. You will meet the same idea in the next lessons as "product of all others".

## Worked example

**Problem: Two bills.** You have a sorted list of prices and a voucher with the value `limit`. How many **pairs** can you buy together with it, so with a sum of at most `limit`? `[1, 2, 3, 4]`, limit 5.

1. **By hand:** (1,2), (1,3), (1,4), (2,3). 4 pairs.
2. **Signals:** sorted, pairs, a condition on the sum. Two pointers, towards each other.
3. **What does one look tell me?** 1 + 4 = 5 fits. If the 1 fits with the **largest**, it fits with everything in between as well. So I can count `right - left` pairs **at once**, and the 1 is finished.
4. If the sum is too large, the largest does not even fit with the smallest. It is out.

```python title="affordable_pairs.py"
def affordable_pairs(prices, limit):
    left, right = 0, len(prices) - 1
    count = 0
    while left < right:
        if prices[left] + prices[right] <= limit:
            count += right - left
            left += 1
        else:
            right -= 1
    return count

print(affordable_pairs([1, 2, 3, 4], 5))
```

```text
4
```

5. **Check:** left=0, right=3: 5 fits, count 3. left=1, right=3: 6 is too much. right=2: 2+3=5 fits, count 4. left=2: end.
6. **Compare with "find a pair".** The movement is the same. Only what you do when it fits is new: count a whole row, in place of one pair. **Counting whole groups at once** is the way to count n² things in n steps.

## For the second visit

### One long text, very many short ones

(This part uses a function that you will understand better after lesson 16.) The problem is the one from [One finger in each text](#one-finger-in-each-text): can a word be found in a long text by striking out letters? With 100,000 short words, walking through the long text each time is too slow. Prepare it once: for each letter, a list of the places where it stands. These lists are sorted. For the next letter of a word, you need the first place **behind** the last one, and `bisect_right` finds it (more about it in [lesson 16](/programming/dsa/16-binary-search/)):

```python title="many_inside.py"
from bisect import bisect_right

def many_inside(long, words):
    places = {}
    for i, c in enumerate(long):
        places.setdefault(c, []).append(i)

    def inside(word):
        last = -1
        for c in word:
            row = places.get(c, [])
            i = bisect_right(row, last)              # how many places are not behind `last`?
            if i == len(row):
                return False
            last = row[i]
        return True

    return sum(inside(word) for word in words)

print(many_inside("abcacb", ["acb", "bb", "cba", "aab"]))
```

```text
3
```

Follow the word "acb" in "abcacb":

```algo
title "abcacb": where does each letter stand?
array a b c a c b
row a: 0 3
row b: 1 5
row c: 2 4
step a: the first place behind -1 in the row 0 3. No entry is at most -1, so i = 0, and row[0] = 0. | mark green 0
step c: the first place behind 0 in the row 2 4. Again i = 0: place 2. | mark gray 0,1; green 2
step b: the first place behind 2 in the row 1 5. One entry, the 1, is not behind 2. So i = 1, and row[1] = 5. | mark gray 0-4; green 5 | note found
```

`bisect_right(row, last)` says how many entries are at most `last`. So exactly this number is the index of the first one behind it. And `sum` counts the words, because `True` counts as 1 and `False` as 0.

Now a word costs only (its length) · log n.

## Demo lab

1. Solve `pair_in_sorted`, `zeros_to_end` and `most_water` with the judge.
2. Solve `triples_to_zero`. When it works, change `a[i - 1]` into `a[i + 1]` (with a check of the border), and look at the test that fails.
3. Compare two sorted files with two pointers, as in the story above:

   ```python title="missing_lines.py"
   def missing(first, second):
       """Both sorted, without duplicates. Yield the values that only one side has."""
       a, b = iter(first), iter(second)
       x, y = next(a, None), next(b, None)
       while x is not None or y is not None:
           if y is None or (x is not None and x < y):
               yield "only in first", x
               x = next(a, None)
           elif x is None or y < x:
               yield "only in second", y
               y = next(b, None)
           else:
               x, y = next(a, None), next(b, None)

   for line in missing(["ana", "ben", "dora"], ["ben", "cem", "dora"]):
       print(*line)
   ```

   ```text
   only in first ana
   only in second cem
   ```

   `iter(first)` gives a reader that hands out the values one by one. `next(a, None)` takes the next value from it, or gives `None` at the end. `yield` hands one result to the `for` loop below and then goes on. A longer way: collect the results in a list and return it. The two conditions say: take from the first file if the second one is finished, or if its value is smaller, and the other way round. An open file can be used in the same way as the lists here.
4. Compare with the tool: `comm -3 first.txt second.txt`. Which memory does `comm` need for large files?

<details>
<summary>Solutions</summary>

2. The example `[-1, 0, 1, 2, -1, -4]` fails: `[-1, -1, 2]` is missing, because the first -1 is skipped.
4. Only the current line of each file. Therefore it demands that both files are sorted. The solutions of the problems are on this page.

</details>

## Exercises

**Recall**

1. Why may you move the left pointer if the sum is too small?
2. What is true for everything left of `write`?
3. When do you prefer the dictionary to two pointers?

**Apply**

4. **Easy: Merge in place.** `python3 judge.py merge_into`.
5. A sorted list can hold negative values: `[-4, -1, 0, 3, 10]`. Return the squares, sorted, in O(n). (On LeetCode: 977, Squares of a Sorted Array. Easy.) Where does the largest square stand?
6. **Hard: Rain.** Write step 3 first (two lists with maxima), then step 4. `python3 judge.py rain`.

**Troubleshoot**

7. `pair_in_sorted` with `while left <= right` returns `[1, 1]` for `[1, 5, 8]` and target 10. Explain.
8. In `three_colours`, somebody writes `i += 1` also after the swap with `high`. Find a list with three values that goes wrong.
9. A colleague uses two pointers for a pair with a given sum in an **unsorted** list. Sometimes it works. Show a list for which it does not.

**Design**

10. The positions in the original list are wanted, but two pointers need sorted data. What do you do?
11. Find the pair whose sum is **closest** to a target. Change the function.
12. Three sorted files with 100 GB each. You want the values that occur in all three. Describe the program.

<details>
<summary>Solutions</summary>

1. The left value is too small even with the largest partner that is left. So no pair with it can work.
2. It is finished: only good values, in their old order.
3. If the list is not sorted and O(n) memory is fine, or if the original positions are wanted.
4. See [Merge two sorted lists](#merge-two-sorted-lists).
5. The largest square stands at one of the two ends. So compare the ends, and fill the result from the back:

   ```python title="sorted_squares.py"
   def sorted_squares(a):
       result = [0] * len(a)
       left, right = 0, len(a) - 1
       for write in range(len(a) - 1, -1, -1):
           if abs(a[left]) > abs(a[right]):
               result[write] = a[left] ** 2
               left += 1
           else:
               result[write] = a[right] ** 2
               right -= 1
       return result

   print(sorted_squares([-4, -1, 0, 3, 10]))
   ```

   ```text
   [0, 1, 9, 16, 100]
   ```

6. Both steps are on this page: `rain_lists` and `rain`. The judge accepts both, if you call the function `rain` and leave out the `print`. Try to explain step 4 aloud, with the two words "exactly" and "at least".
7. With `<=`, both can stand on the same position, and 5 is added to itself. For a pair, use `<`.
8. `[1, 2, 0]` or `[2, 1, 2]`. In the first one, the 0 comes to position 1 by the swap, `i` jumps over it, and it stays behind the 1: `[1, 0, 2]`.
9. `[2, 9, 1]` with target 11: 2 + 1 = 3 is too small, so left moves, and the 2 is lost. But 2 + 9 is the answer.
10. Sort pairs of value and position: `sorted((x, i) for i, x in enumerate(a))`. Or take the dictionary.
11. In each round, compare `abs(total - target)` with the best until now, and move as before.
12. Open all three and read one value of each. If all are equal, note it and read on in all. Otherwise, read on in the file with the **smallest** value. O(1) memory. The files are read from beginning to end, which is the quickest way to read a disk.

</details>

## Break-fix scenario

Time limit: 15 minutes. A colleague solved "three numbers with the sum 0". For `[-2, 0, 2]`, it is right. The judge disagrees:

```python title="broken.py"
def triples_to_zero(numbers):
    a = sorted(numbers)
    result = []
    for i in range(len(a) - 2):
        left, right = i, len(a) - 1
        while left < right:
            total = a[i] + a[left] + a[right]
            if total < 0:
                left += 1
            elif total > 0:
                right -= 1
            else:
                result.append([a[i], a[left], a[right]])
                left += 1
                right -= 1
    return result
```

Test it with `python3 judge.py triples_to_zero broken/08.py`. Say what is wrong with the results, before you look for the lines.

<details>
<summary>Solution</summary>

1. `left` begins at `i`, so the same value is used twice, for example -1 and -1 where only one exists. It must be `i + 1`.
2. Equal first numbers give the same triples again. Skip `a[i]` if it equals `a[i - 1]`.
3. After a hit, equal second numbers give the same triple again. Move `left` on, as long as it stands on the same value as before.

`right -= 1` after a hit is allowed: with a larger second value, the third must be smaller.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What must be true for "pair with a sum" with two pointers from both ends?
+ The list is sorted
- The values are positive
- All values are different
! Only then, a movement changes the sum in a known direction.

? `[1, 3, 4, 7, 12]`, target 11. Type the two values that are found, the smaller one first, with a comma and without spaces.
= 4,7
! 1+12 too much, 1+7 too little, 3+7 too little, 4+7 fits.

? The sum is too large. Which pointer moves?
- left
+ right
- both
! The largest value is too large even for the smallest partner.

? What is the cost of two pointers that walk towards each other?
+ O(n) time, O(1) memory
- O(n log n) time, O(n) memory
- O(n²) time, O(1) memory
! In each round, one of them moves one step.

? What does `write` tell you at the end of `zeros_to_end`?
- The position of the last zero
+ How many values are not zero
- The length of the list
! Everything left of it is a good value.

? In "most water", which wall do you give up?
- The higher one
+ The lower one
- The left one, always
! With the lower wall as the limit, every nearer partner holds less.

? You merge into a list that has free space at its end. From where do you fill?
- From the front, the smallest first
+ From the back, the largest first
- In the middle
! Then nothing is overwritten that is still needed.

? To find three numbers with a sum of 0, you fix the first one. What remains?
+ A pair with a given sum in a sorted list
- A sort
- A search for zero
! A problem that you already know.

? What is the cost of `triples_to_zero`?
- O(n log n)
+ O(n²)
- O(n³)
! n first numbers, and a walk of O(n) for each of them.

? Over a column of height 1, the highest wall on the left is 4, and on the right 3. How much water stands over it? Type the number.
= 2
! min(4, 3) - 1.
```

## Common mistakes

- **Forgetting to sort**, or sorting when the original positions are asked for.
- **`<=` in place of `<`**: a value becomes its own partner.
- **Moving both pointers without a reason.** Each movement needs an argument.
- **Skipping duplicates in the wrong direction.** Compare with the value that was already handled.
- **An inner `while` without `left < right`.** It runs out of the list.

## In production

- **Merge join:** if both tables have a sorted index, a database joins them with two pointers. In `EXPLAIN`, it is called `Merge Join`.
- **`comm`, `join`, `sort -m`** on Linux need sorted input and nearly no memory. `diff` is different: it accepts any order, and holds both files in memory. ([Text tools](/linux/19-text-tools/))
- **LSM trees** in databases such as RocksDB and Cassandra merge sorted files in the background all day. Lesson 43 comes back to it.
- **Cleaning memory:** a compacting garbage collector moves living objects to the front, with a reader and a writer.

## The same idea in other languages

The code looks the same nearly everywhere, because it needs only positions:

- **[Go](/programming/go/05-slices/):** `slices.Compact` is `dedupe`, and `slices.DeleteFunc` the reader and writer.
- **[Rust](/programming/rust/16-collections/):** `Vec::dedup` and `Vec::retain`.
- **C++:** `std::unique` and `std::remove_if` move the good values to the front and return the writer. You must cut off the rest yourself, and many people forget it.

In C and C++, a pointer is a real memory address. Here, it is only a position. The word is older than Python.

## Oral questions

1. *Why does the search for a pair in a sorted list not miss anything?* Strong answer: each movement rules out a value that does not fit even with its best partner. ([Why nothing is missed](#why-nothing-is-missed))
2. *Compare the dictionary and two pointers for a pair with a sum.* Strong answer: memory O(n) against O(1), unsorted against sorted, positions, cost of sorting. ([Towards each other](#towards-each-other))
3. *Solve 3Sum and explain how you avoid duplicates.* Strong answer: sort, fix one, walk; skip equal first and second values, compared with the previous one. ([Three numbers](#three-numbers-with-the-sum-0))
4. *Why does "most water" work without sorted data?* Strong answer: the lower wall limits the height, every other partner is nearer. ([The most water](#the-most-water))
5. *How do you compare two sorted files that do not fit into memory?* Strong answer: one line of each, move the smaller one, O(1) memory. ([Why this matters](#why-this-matters))

## Cheat sheet

| Form | Skeleton |
| --- | --- |
| Towards each other | `left, right = 0, n - 1`, `while left < right:` decide, move one |
| Reader, writer | `for read ...: if good: a[write] = a[read]; write += 1` |
| Two sorted lists | `while i < len(a) and j < len(b):` take the smaller, append the rest |
| Three numbers | Sort, fix `i`, walk with `left = i + 1` |
| Skip duplicates | `if i > 0 and a[i] == a[i - 1]: continue` |
| Count pairs up to a limit | `count += right - left; left += 1` |
| In place without loss | Fill from the back |
| Signal words | Sorted, pair, triple, in place, two sorted lists |

## Primary sources

- [Dijkstra's Dutch national flag problem](https://en.wikipedia.org/wiki/Dutch_national_flag_problem)
- [GNU coreutils: comm](https://www.gnu.org/software/coreutils/manual/html_node/comm-invocation.html)
- [PostgreSQL: join methods](https://www.postgresql.org/docs/current/planner-optimizer.html)

```next
Two positions replace a loop in a loop, and you can say why nothing is missed.
Lena finds the pair in the price list in a blink. The guest draws a window frame on the napkin, and slides it over the last week's sales: "Which **seven days in a row** were the best of the year? And do not add up seven numbers each time."
/programming/dsa/09-sliding-window/ | Sliding window
```
