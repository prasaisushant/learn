---
title: Monotonic stacks
description: A pile that is always in order finds the next larger or smaller value for everybody, in one walk. Warm days, prices, and the largest rectangle.
sidebar:
  label: Monotonic stacks
  order: 14
---

*Tested with Python 3.14.6. Time: about 105 minutes with the lab.*

```story
On the counter lies the forecast for six days: 18, 21, 20, 17, 19, 24 degrees.
"For each day: how many days until it gets warmer?" asks the guest.
Lena points at the first day and looks to the right, then at the second one, and looks to the right again. "You looked as far as the 24 three times," the guest says. "What if the days do not search? What if they **wait**, and the warm day comes and tells them?"
```

```guess
? 20, then 17 are waiting for a warmer day. Now 19 comes. Who gets an answer?
- Both
+ Only the 17
- Only the 20
! 19 is warmer than 17, but not warmer than 20. The 20 goes on waiting. Notice who had to be asked first: the last one that arrived.
```

## The basics first

### The slow way

For each day, look to the right until a warmer one comes:

```python title="days_until_warmer_slow.py"
def days_until_warmer(temps):
    answer = [0] * len(temps)
    for i in range(len(temps)):
        for j in range(i + 1, len(temps)):
            if temps[j] > temps[i]:
                answer[i] = j - i
                break
    return answer

print(days_until_warmer([18, 21, 20, 17, 19, 24]))
```

```text
[1, 4, 3, 1, 1, 0]
```

If it gets colder every day, each day searches up to the end, in vain: O(n²).

### Let the days wait

Turn the question around. The days that have no answer yet **wait** on a pile. When a new day comes, it asks the pile from the top: "Am I warmer than you?" As long as the answer is yes, that day has found its warmer day and leaves the pile. Then the new day sits down on top and waits, too.

```algo
title Who is still waiting?
array 18 21 20 17 19 24
row answer: _ _ _ _ _ _
row waiting:
step Day 0 sits down. | at i=0 | mark blue 0 | row waiting: 18
step Day 1, 21 degrees: warmer than 18. Day 0 gets 1 - 0 = 1. Then 21 sits down. | at i=1 | mark blue 1; green 0 | row answer: 1 _ _ _ _ _ | row waiting: 21
step Day 2: 20 is not warmer than 21. It sits down on top. | at i=2 | mark blue 2 | row waiting: 21 20
step Day 3: 17 is not warmer than 20. It sits down on top. | at i=3 | mark blue 3 | row waiting: 21 20 17
step Day 4: 19 is warmer than 17. Day 3 gets 1. 20 is not colder, so stop. | at i=4 | mark blue 4; green 3 | row answer: 1 _ _ 1 _ _ | row waiting: 21 20 19
step Day 5: 24 is warmer than all of them. Three answers at once. | at i=5 | mark blue 5; green 4,2,1 | row answer: 1 4 3 1 1 _ | row waiting: 24
step Nobody comes after day 5. It gets 0. | row answer: 1 4 3 1 1 0 | note 1 4 3 1 1 0
```

Look at the row "waiting" in each step: it always goes **down**, 21, 20, 19. That is no accident. A smaller value below a larger one is impossible, because the larger one would have thrown it out when it arrived. A stack that is always in order is called a **monotonic stack** ("monotonic" means: it goes in one direction only).

This is why it is enough to ask the top. If the top is not smaller than the new value, then nobody below it is either.

```python title="days_until_warmer.py"
def days_until_warmer(temps):
    answer = [0] * len(temps)
    waiting = []                      # positions of days without an answer
    for i, t in enumerate(temps):
        while waiting and temps[waiting[-1]] < t:
            day = waiting.pop()
            answer[day] = i - day
        waiting.append(i)
    return answer

print(days_until_warmer([18, 21, 20, 17, 19, 24]))
```

```text
[1, 4, 3, 1, 1, 0]
```

(On LeetCode: 739, Daily Temperatures. Medium.)

### Why is it O(n), with a loop in a loop?

Don't count the loops, count what happens to one day. Each day is put on the pile **once**, and taken off **at most once**. So there are at most n `append` and n `pop` in the whole run, together 2n steps. A single day may throw out a thousand others. But those are then gone, and cost nothing any more. It is the same reasoning as with the sliding window (lesson 09).

:::tip[First visit?]
Learn this one problem until you can write it with closed eyes, and the table with the four variants. The largest rectangle is one of the hardest classic problems. Read it, and come back to it a week later. "Search inside the pile" under "For the second visit" needs binary search from lesson 16.
:::

## Why this matters

A system for stock prices showed for each trade: "highest price since ...". The first version looked back from every trade until it found a higher price. On normal days, that took a few steps. Then came a day on which the price rose for hours. Now each trade was the highest of the day, and each one looked back through all the others: 200,000 trades, 20 billion comparisons. The display was 40 minutes behind, on exactly the day when everybody looked at it.

With a pile of waiting values, each trade costs two steps on average, on every kind of day.

## Objectives

After this page you can:

- find the next larger or smaller value for every place, in O(n)
- say why the pile is always in order, and why asking the top is enough
- choose between the four variants: next or previous, larger or smaller
- handle a circle, and values that come one by one
- find the largest rectangle under a row of bars
- remove digits so that the smallest number remains

## Prerequisites

- [Stacks](/programming/dsa/13-stacks/)
- [Sliding window](/programming/dsa/09-sliding-window/): counting the steps per element

## Mental model

```mermaid
flowchart LR
  N["new value"] --> Q{"larger than the top?"}
  Q -->|yes| P["pop: the top has found its next larger value"]
  P --> Q
  Q -->|no| S["push: now the new value waits"]
```

People stand in a line and look at the one in front of them. Small people behind a tall one can no longer be seen from the other side. When a tall one comes, all smaller ones before them become unimportant for everyone who follows. **What can never be an answer again is thrown away.** That is the whole idea.

**How you recognise it:** "next larger", "next smaller", "how long until", "how far can one see", or "the nearest one to the left that is ...". Also: the brute force is "from each place walk to the side until something larger comes".

## In depth

### Four variants

Two questions decide everything: what throws the top out, and when do you write down the answer?

| You want, for each value | Pop while the top is ... than the new value | Answer |
| --- | --- | --- |
| the next larger | smaller | when it is popped: the new value |
| the next smaller | larger | when it is popped: the new value |
| the previous larger | smaller or equal | when it is pushed: what is under it |
| the previous smaller | larger or equal | when it is pushed: what is under it |

You do not need to learn this table. Think: "who has found their answer when the new one comes?" or "who is useless now that the new one is here?" Here are both "previous" and "next" in one walk:

```python title="both_sides.py"
def previous_and_next_larger(nums):
    previous, following = [-1] * len(nums), [-1] * len(nums)
    stack = []
    for i, x in enumerate(nums):
        while stack and nums[stack[-1]] < x:
            following[stack.pop()] = x
        if stack:
            top = stack[-1]
            previous[i] = previous[top] if nums[top] == x else nums[top]
        stack.append(i)
    return previous, following

print(previous_and_next_larger([4, 1, 3, 6, 2]))
print(previous_and_next_larger([5, 5, 6]))
```

```text
([-1, 4, 4, -1, 6], [6, 3, 6, -1, -1])
([-1, -1, -1], [6, 6, -1])
```

Why does the one under it give the "previous larger"? Everything that was smaller has just been thrown out. What remains on top is larger or equal. If it is larger, it is the nearest larger one. If it is **equal**, its own previous larger value is the answer for the new one, too. (If you want only the "previous larger", take the line from the table: pop while smaller **or equal**. Then nothing equal is left.)

**Equal values** are the classic trap. With `<`, equal ones stay on the pile, and only a really larger value answers them. With `<=`, an equal one throws them out, too. Take the word of the problem literally: "warmer" means `<`, "at least as warm" means `<=`.

**Positions or values?** Put positions on the pile. From the position you always get the value, but not the other way round.

**When the pile is not enough.** It works because the waiting ones lie in order: whoever answers a larger one, answers all smaller ones above it, too. If each one waits for something **of its own**, this order is lost. "The first later day that is at least `d[i]` degrees warmer", with a different `d[i]` for each day: then a day at the bottom may be satisfied, while the one above it is not. So put the waiting ones into a [heap](/programming/dsa/23-heaps/), ordered by the value that they need. A new value serves everybody on top who needs at most this.

**The pattern 1-3-2.** Are there three values in this order, i < j < k, so that the first is the smallest and the second the largest, such as 1, 4, 2? (On LeetCode: 456, 132 Pattern. Medium.)

Go from the **right**, with a pile that throws out smaller values. If x throws out a value, then x is larger and stands to its left. So we have found a "3" (x) and a "2" (the one thrown out). Only a "1" is still missing: any value further to the left that is **smaller than the 2**. So remember in `two` the largest value that was ever thrown out. The larger it is, the easier it is to be smaller:

```algo
title 3 1 4 2, from the right to the left
array 3 1 4 2
row pile:
row two: _
step 2: the pile is empty. It waits. | mark blue 3 | row pile: 2 | row two: _
step 4 throws out the 2. So 4 is a "3", and 2 is a "2". | mark orange 2; green 3 | row pile: 4 | row two: 2
step 1 is smaller than two. It is the "1". Found: 1 4 2. | mark green 1,2,3 | row pile: 4 | row two: 2 | note True
```

```python title="has_132.py"
def has_132(nums):
    pile, two = [], float("-inf")               # two: the best "2" that already has its "3"
    for x in reversed(nums):
        if x < two:
            return True
        while pile and pile[-1] < x:
            two = pile.pop()
        pile.append(x)
    return False

print(has_132([3, 1, 4, 2]), has_132([1, 2, 3, 4]))
```

```text
True False
```

The program writes `two = pile.pop()`, without `max`. Is it really always the largest one? Yes. One x throws out values from small to large, so the last one is the largest of them. And whatever is still on the pile was not smaller than the earlier ones that were thrown out, otherwise it would have gone with them. What about a value that is pushed later? It is not smaller than `two` either, otherwise the program would already have returned `True`. So `two` can only grow.

### In a circle

> After the last number, the first one follows. For `[1, 2, 1]`, the next larger ones are `[2, -1, 2]`. (On LeetCode: 503, Next Greater Element II. Medium.)

Walk around **twice**, and only push during the first round. In the second one, the numbers only answer those still waiting:

```python title="next_larger_in_circle.py"
def next_larger_in_circle(nums):
    n = len(nums)
    answer = [-1] * n
    waiting = []
    for step in range(2 * n):
        x = nums[step % n]
        while waiting and nums[waiting[-1]] < x:
            answer[waiting.pop()] = x
        if step < n:
            waiting.append(step)
    return answer

print(next_larger_in_circle([1, 2, 1]))
```

```text
[2, -1, 2]
```

`step % n` is the remainder after division by n: after the last place comes 0 again. "Walk around twice" is the standard trick for every circle.

### When the values come one by one

> Each day brings a price. For how many days in a row, up to today, was it at most as high as today? (On LeetCode: 901, Online Stock Span. Medium.)

This is "the previous larger one", asked immediately. Here, a pair helps: the price, and how many days it has already **swallowed**:

```python title="PriceSpan.py"
class PriceSpan:
    def __init__(self):
        self.stack = []

    def next(self, price):
        days = 1
        while self.stack and self.stack[-1][0] <= price:
            days += self.stack.pop()[1]
        self.stack.append((price, days))
        return days

span = PriceSpan()
for price in [100, 80, 60, 70, 60, 75]:
    print(price, "->", span.next(price), span.stack)
```

```text
100 -> 1 [(100, 1)]
80 -> 1 [(100, 1), (80, 1)]
60 -> 1 [(100, 1), (80, 1), (60, 1)]
70 -> 2 [(100, 1), (80, 1), (70, 2)]
60 -> 1 [(100, 1), (80, 1), (70, 2), (60, 1)]
75 -> 4 [(100, 1), (80, 1), (75, 4)]
```

Look at the last line. The 75 throws out the 60 (1 day) and the 70, which had already swallowed one day (2 days). With today, that makes 1 + 1 + 2 = 4.

A price that throws out another one takes over its days. The thrown-out one is never needed again: whoever is higher than today's price is higher than the old one, too.

### The largest rectangle

> Bars stand side by side, each one step wide. How large is the largest rectangle that fits into them? `[2, 4, 5, 3, 1]` gives 9. (On LeetCode: 84, Largest Rectangle in Histogram. Hard.)

First, find the right question. The best rectangle is as high as **one of the bars**, otherwise it could be made higher. So ask each bar: "If the rectangle has exactly your height, how wide can it get?" It can go to the left and to the right until a **smaller** bar comes. So each bar needs its next smaller one on both sides. That is one walk with a pile:

```algo
title [2, 4, 5, 3, 1]
grid _ _ # _ _ / _ # # _ _ / _ # # # _ / # # # # _ / # # # # #
cols 0 1 2 3 4
row waiting:
step 2, 4, 5 go up. Nobody knows yet how far they reach to the right. All of them wait. | mark blue 0:2-4:2 | row waiting: 2 4 5
step 3 comes: the 5 ends here. On the left the 4 ends it. Width 1, area 5. | mark green 0:2-4:2; red 2:3-4:3 | row waiting: 2 4
step 3 ends the 4, too. On the left the 2 ends it. Width 2, area 8. | mark green 1:1-4:2; red 2:3-4:3 | row waiting: 2
step 3 does not end the 2. It sits down on top. | mark blue 2:3-4:3 | row waiting: 2 3
step 1 comes and ends the 3. On the left it reaches to the 2. Width 3, area 9. | mark green 2:1-4:3; red 4:4 | row waiting: 2
step 1 ends the 2. Nobody lies under it, so it reaches to the left edge. Width 4, area 8. | mark green 3:0-4:3; red 4:4 | row waiting: 1
step The end is like a bar of height 0. It ends the 1. Width 5, area 5. The best was 9. | mark green 4:0-4:4 | row waiting: | note 9
```

When a bar leaves the pile, you know both borders: the new bar on the right (`i`), and the bar **under it** on the pile on the left. What lies between them is all at least as high:

```python title="largest_area.py"
def largest_area(heights):
    best = 0
    stack = []
    for i, h in enumerate(heights + [0]):       # a bar of height 0 clears the pile
        while stack and heights[stack[-1]] >= h:
            height = heights[stack.pop()]
            left = stack[-1] if stack else -1
            best = max(best, height * (i - left - 1))
        stack.append(i)
    return best

print(largest_area([2, 4, 5, 3, 1]))
```

```text
9
```

Two details make it correct:

- **The 0 at the end** makes sure that every bar leaves the pile. Without it, the rising bars at the end would be forgotten.
- **`left = -1`** if nothing lies under it: the bar was the smallest up to here, so it reaches to the edge.

Why `>=`? Of two equal bars, the first one gets too small an area when it is thrown out by the second. But the second one takes over its place, and gets the full one. So the best is still correct.

The big brother is LeetCode 85, Maximal Rectangle: the largest rectangle full of ones in a table. For each row, count how many ones stand on top of each other above each column. Then each row is a row of bars, and you call this function.

**A chessboard pattern.** "What is the largest rectangle in which black and white **alternate**?" sounds completely different. But turn every second cell over, namely all with an odd `row + column`. Then an alternating rectangle becomes one with only **equal** cells. Now search the largest rectangle of ones, and then the largest one of zeros. The signal: "neighbours must be different". Turn every second one over, and look for equal ones. It also works for a list: the longest piece with alternating zeros and ones.

**The widest pair.** How far apart can i < j be with `nums[i] <= nums[j]`? (LeetCode 962, Maximum Width Ramp. Medium.) `[6, 0, 8, 2, 1, 5]`: the 0 and the 5, so 4.

- **Which starts are of interest?** Only values that are smaller than everything before them. If an equal or smaller one stands further to the left, that one is the better start. This gives a falling pile, and nothing is popped while building it.
- **Then the ends, from the right.** The first j that fits the top of the pile is the farthest one for it. So note the width, and pop it: all further j lie more to the left.

```algo
title 6 0 8 2 1 5
array 6 0 8 2 1 5
row starts: 6 0
step First walk: 6 is a start. 0 is smaller than all before it: a start as well. No other one is. | mark blue 0,1 | row starts: 6 0
step Second walk, from the right. 5: the top is 0, and 0 <= 5. Width 5 - 1 = 4. Pop the 0. | mark green 1,5 | row starts: 6
step Now the 6 is on top. 5, 1 and 2 do not fit. | mark blue 0; red 3,4,5 | row starts: 6
step 8 fits: width 2 - 0 = 2. Not better. | mark blue 0,2 | row starts: _ | note 4
```

```python title="widest_pair.py"
def widest_pair(nums):
    starts = []
    for i, x in enumerate(nums):
        if not starts or x < nums[starts[-1]]:
            starts.append(i)
    best = 0
    for j in range(len(nums) - 1, -1, -1):
        while starts and nums[starts[-1]] <= nums[j]:
            best = max(best, j - starts.pop())
    return best

print(widest_pair([6, 0, 8, 2, 1, 5]), widest_pair([3, 2, 1]))
```

```text
4 0
```

Two walks, and each start is popped at most once: O(n). (In the second walk, j can also reach the start itself: a width of 0, which does no harm.)

## Worked example

**Problem: Remove digits.** Remove k digits from a number, so that the rest is as small as possible. `"52819"` with k = 2 gives `"219"`. (On LeetCode: 402, Remove K Digits. Medium.)

1. **By hand:** the first digit counts most. 5 before 2: without the 5, the number begins with 2. So remove the 5. Then 2, 8, 1: the 8 before the 1 disturbs.
2. **The rule:** if a digit is larger than the one after it, removing it makes the number smaller. Do it as far to the left as possible.
3. **Which pattern?** A new digit throws out larger ones before it, as long as you may still remove. This is a pile that goes up.

   | Digit | Pile | k left |
   | --- | --- | --- |
   | 5 | 5 | 2 |
   | 2 | 2 (5 is out) | 1 |
   | 8 | 2 8 | 1 |
   | 1 | 2 1 (8 is out) | 0 |
   | 9 | 2 1 9 | 0 |

4. **Edges:** `"1234"` with k = 2: nothing was thrown out, because it goes up all the time. Then cut off the **end**, it has the largest digits. `"10200"` with k = 1: the result is `0200`, without leading zeros `200`. If nothing is left: `"0"`.

```python title="remove_digits.py"
def remove_digits(number, k):
    stack = []
    for digit in number:
        while k and stack and stack[-1] > digit:
            stack.pop()
            k -= 1
        stack.append(digit)
    if k:
        stack = stack[:-k]
    return "".join(stack).lstrip("0") or "0"

print(remove_digits("52819", 2), remove_digits("10200", 1), remove_digits("1234", 2))
```

```text
219 200 12
```

`lstrip("0")` takes the zeros away on the left. An empty text counts as false, so `or "0"` steps in.

5. **Cost:** O(n), each digit is pushed once and popped at most once.

This is also a **greedy** solution: take the best step now, and never regret it. When this is allowed, you learn in lesson 33.

**A near twin with a different solution.** "Delete **one block** of exactly k digits, so that the rest is as small as possible." Here the rule above is wrong, because you may not choose the digits one by one. Compare instead **two neighbouring candidates**: delete from place i on, or from place i + 1 on. The two results differ only at one place: the first has `s[i + k]` there, the second `s[i]`.

```algo
title s = 2 1 9 3, k = 2: delete the block at 0 or at 1?
grid 2 1 9 3 / _ _ 9 3 / 2 _ _ 3
names s from_0 from_1
step Without the places 0 and 1: 9 3. | mark red 0:0,0:1; blue 1:2,1:3
step Without the places 1 and 2: 2 3. | mark red 0:1,0:2; blue 2:0,2:3
step The end is the same. In front, s[2] = 9 stands against s[0] = 2. The second is better. | mark orange 1:2,2:0 | note compare s[i] with s[i + k]
```

So go on as long as `s[i] <= s[i + k]`, and stop at the first place at which `s[i] > s[i + k]`: from there on, moving further makes the front larger. That is O(n) without building a single result. **The method is general:** if there are n candidates that you could choose, write candidate i and candidate i + 1 below each other, and look at what really differs. It is usually very little.

```python title="without_block.py"
def without_block(s, k):
    i = 0
    while i + k < len(s) and s[i] <= s[i + k]:
        i += 1
    return s[:i] + s[i + k:]

print(without_block("2193", 2), without_block("12345", 2), without_block("5123", 1))
```

```text
21 123 123
```

## For the second visit

### Search inside the pile

The pile is good for more than its top. At every moment, it is a **sorted list**, both by position and by value. So you may search in it with `bisect` (from [lesson 16](/programming/dsa/16-binary-search/), so read this part after it).

What does a pile contain, if smaller values throw out larger ones? Exactly the positions behind which **nothing smaller** has come. In other words: all beginnings s for which `nums[s]` is the smallest value of the piece from s to here.

> How many pieces are there in which the **first** value is the smallest and the **last** one the largest? `[1, 3, 2, 4]`: 7.

Stand at the end i. Two conditions for the beginning s:

- `nums[s]` is the smallest up to here: s lies in the pile `low`.
- `nums[i]` is the largest: s lies behind the previous larger value. This one is given by a second pile.

So count how many entries of `low` lie behind this border. The positions are sorted: one `bisect`.

```algo
title [1, 3, 2, 4]: how many good pieces end here?
grid 1 3 2 4 / _ _ _ _
cols 0 1 2 3
names value pieces
row low:
step The 1. No larger value stands before it, so there is no border. One entry in low: 1 piece. | set 1:0=1 | mark blue 0:0; green 1:0 | row low: 0
step The 3: also no larger one before it. Both entries count: 2 pieces. | set 1:1=2 | mark blue 0:0,0:1; green 1:1 | row low: 0 1
step The 2 throws the 3 out of low: with 3 in front, the first one would no longer be the smallest. | mark blue 0:0,0:2; red 0:1 | row low: 0 2
step But the previous larger value, the 3, is a border at place 1. Only entries behind it count, so place 2 alone: 1 piece. ([1, 3, 2] is wrong, because the 2 is not the largest.) | set 1:2=1 | mark blue 0:2; red 0:1; gray 0:0; green 1:2 | row low: 0 2
step The 4 throws out nobody, and no larger value lies in front of it. All entries count: the pieces from 0, from 2 and from 3. | set 1:3=3 | mark blue 0:0,0:2,0:3; green 1:3 | row low: 0 2 3 | note 1 + 2 + 1 + 3 = 7
```

```python title="small_to_large.py"
from bisect import bisect_right

def small_to_large(nums):
    low, high, total = [], [], 0
    for i, x in enumerate(nums):
        while low and nums[low[-1]] > x:           # keeps beginnings with nothing smaller behind
            low.pop()
        while high and nums[high[-1]] <= x:        # keeps larger values
            high.pop()
        border = high[-1] if high else -1
        low.append(i)
        high.append(i)
        total += len(low) - bisect_right(low, border)
    return total

print(small_to_large([1, 3, 2, 4]), small_to_large([2, 2]))
```

```text
7 3
```

**The records of a block.** A second example of the same kind: "Go from place l to the right. How many times does a new highest value come, up to place r?" For 100,000 questions. From l, the way leads to the next larger value, from there to the next larger one, and so on. This chain is **exactly the pile**, if you walk from the right to the left and have just put l on it. So sort the questions by l (all are known beforehand), and count by `bisect` how many entries lie up to r:

```algo
title Walk from the right. The pile when place 0 has just been put on
array 3 1 4 1 5 9 2 6
row pile: 5 4 2 0
step From the right, the pile keeps only values that no larger or equal one has thrown out: 9, 5, 4, 3 at the places 5, 4, 2, 0. That is the chain of records from place 0. | mark green 0,2,4,5
step Question (0, 7): all four places are at most 7. Four records. | mark green 0,2,4,5
step A question (0, 3) would count only the places up to 3: 2 and 0. Two records: 3 and 4. | mark green 0,2; gray 4,5 | note the places fall from the bottom to the top
```

The places on the pile **fall**: 5, 4, 2, 0. But `bisect` needs a list that rises. So store them with a minus: -5, -4, -2, 0. "Place at most r" then becomes "entry at least -r", and `bisect_left(pile, -r)` says how many entries lie before the first such one.

```python title="records.py"
from bisect import bisect_left

def records(nums, questions):
    at = {}
    for q, (l, r) in enumerate(questions):
        at.setdefault(l, []).append((r, q))
    answers, pile = [0] * len(questions), []               # negative positions, so that they rise
    for l in range(len(nums) - 1, -1, -1):
        while pile and nums[-pile[-1]] <= nums[l]:
            pile.pop()
        pile.append(-l)
        for r, q in at.get(l, []):
            answers[q] = len(pile) - bisect_left(pile, -r)
    return answers

print(records([3, 1, 4, 1, 5, 9, 2, 6], [(0, 7), (1, 4), (6, 7)]))
```

```text
[4, 3, 2]
```

`at` collects the questions by their beginning l: for each l, the pairs (r, number of the question). `at.get(l, [])` returns an empty list if nobody asks about l. From the 3: 3, 4, 5, 9, so four records. **The signal:** "beginnings with nothing smaller behind them", "the chain of next larger ones", and a number of them is wanted.

### Two more uses

- **The pile gives the steps of a walk.** "You may jump from i to j if everything in between is lower than both." When j arrives, exactly those places come into question that it throws out, and the first one that stays. In total these are only O(n) steps, however long the list is. So "the fewest jumps to the end" needs no loop over all pairs.
- **The largest value occurs exactly k times.** Keep equal values together in one entry of the pile, with all their places. For k neighbouring equal ones, the piece may begin anywhere behind the equal one before them (or behind the border), and end anywhere in front of the equal one after them (or in front of the border). Multiply the two numbers.

## Demo lab

## Demo lab

1. Solve `days_until_warmer` with the judge. Then save the slow one from this page as `~/dsa/days_until_warmer_slow.py`, call its function `days_until_warmer`, and test it: `python3 judge.py days_until_warmer ~/dsa/days_until_warmer_slow.py`.
2. Count: how often does the `while` loop run in total for 1,000 random days? And for 1,000 days that get colder, and 1,000 that get warmer?
3. Solve `largest_area`. If you get stuck, draw bars on paper, and write down the pile for each one.

<details>
<summary>Solution for step 2</summary>

```python title="count_pops.py"
from random import Random

def pops(temps):
    waiting, count = [], 0
    for t in temps:
        while waiting and waiting[-1] < t:
            waiting.pop()
            count += 1
        waiting.append(t)
    return count

r = Random(1)
print(pops([r.randint(0, 1_000_000) for _ in range(1000)]))
print(pops(range(1000, 0, -1)), pops(range(1000)))
```

```text
989
0 999
```

It is never more than 1,000, whatever the days look like. When it gets colder each day, nobody ever leaves the pile. When it gets warmer, each one leaves the next day.

</details>

## Exercises

**Recall**

1. Why is the pile always in order?
2. Why is the run time O(n), although there is a `while` in the `for`?
3. Which bar ends a rectangle: a larger or a smaller one?

**Apply**

4. **Medium: In a circle.** `python3 judge.py next_larger_in_circle`.
5. **Medium: Remove digits.** `python3 judge.py remove_digits`.
6. People stand in a line, all looking to the right. How many people does each one see? A person can be seen if nobody between is at least as tall as either of the two. Heights `[5, 1, 3, 2, 6]`. (On LeetCode: 1944. Hard.)

**Troubleshoot**

7. For `[5, 5, 6]`, somebody gets `[1, 1, 0]` instead of `[2, 1, 0]` in "until warmer". Which sign is wrong?
8. The program for the largest area works for `[3, 2, 1]`, but returns 0 for `[1, 2, 3]`. What is missing?
9. Somebody puts values instead of positions on the pile for "days until warmer". Where does it get stuck?

**Design**

10. A monitoring system wants to show for each value: "highest value since 3 hours and 20 minutes". New values come every second, for years. What do you store? How large can it get?
11. Water between columns ("rain", lesson 08) can also be solved with such a pile. Which direction does it have, and when do you add water?
12. What is the sum of the smallest values of **all** pieces in a row? For `[3, 1, 2]` it is 3 + 1 + 2 + 1 + 1 + 1 = 9. Find a way without listing all pieces. (On LeetCode: 907. Medium.)

<details>
<summary>Solutions</summary>

1. When a larger value comes, all smaller ones leave before it sits down. So under each one lie only values that are at least as large.
2. Each element is pushed once and popped at most once. Together at most 2n steps.
3. A smaller one. A larger one leaves enough room for the height.
4. See [In a circle](#in-a-circle).
5. See [Worked example](#worked-example).
6. Go from right to left. Each person sees all those whom they throw out, and one more, if somebody is left. If that one is equally tall, it can go now: whoever stands further left cannot see past the new person anyway.

   ```python title="who_sees.py"
   def who_sees(heights):
       answer = [0] * len(heights)
       stack = []
       for i in range(len(heights) - 1, -1, -1):
           while stack and stack[-1] < heights[i]:
               stack.pop()
               answer[i] += 1
           if stack:
               answer[i] += 1
               if stack[-1] == heights[i]:
                   stack.pop()
           stack.append(heights[i])
       return answer

   print(who_sees([5, 1, 3, 2, 6]))
   ```

   ```text
   [3, 1, 2, 1, 0]
   ```

   The 5 sees the 1, the 3 and the 6. The 2 is hidden behind the 3.

7. `<=` instead of `<`. An equally warm day is not warmer.
8. The bar of height 0 at the end. With rising bars, nobody ever leaves the pile, so no area is calculated.
9. The answer is a distance, `i - day`. From the value alone you don't know the day.
10. The pile of "previous larger" values, with time. In the worst case (values fall all the time) it grows without limit. In practice, cut it off at the bottom at a maximum age: "highest value in more than 30 days". For that you take off at the bottom, too, which leads to the next lesson.
11. The pile goes down. When a higher column comes, the popped one is the floor. The one under it is the left wall, the new one the right wall. Add (lower wall - floor) times the width.
12. Ask each value: in how many pieces are you the smallest? A piece is a choice of a beginning and an end. The beginning can be at each place after the previous smaller value, up to you. The end can be at each place from you to just before the next smaller value. Each beginning goes with each end, so the number is (steps to the previous smaller one) **times** (steps to the next smaller one). For the 1 in `[3, 1, 2]`: 2 beginnings, 2 ends, 4 pieces: `[1]`, `[3, 1]`, `[1, 2]`, `[3, 1, 2]`. Then add value times number. For equal values, one of the two sides must use "smaller or equal", otherwise pieces are counted twice:

   ```python title="sum_of_minimums.py"
   def sum_of_minimums(nums):
       total = 0
       stack = []
       for i in range(len(nums) + 1):
           while stack and (i == len(nums) or nums[stack[-1]] >= nums[i]):
               middle = stack.pop()
               left = stack[-1] if stack else -1
               total += nums[middle] * (middle - left) * (i - middle)
           stack.append(i)
       return total

   print(sum_of_minimums([3, 1, 2]))
   ```

   ```text
   9
   ```

</details>

## Break-fix scenario

Time limit: 15 minutes. A colleague's function for the largest rectangle returns the right 9 for `[2, 4, 5, 3, 1]`. For `[2, 2]`, it returns 0.

```python title="broken.py"
def largest_area(heights):
    best = 0
    stack = []
    for i, h in enumerate(heights):
        while stack and heights[stack[-1]] >= h:
            height = heights[stack.pop()]
            left = stack[-1] if stack else 0
            best = max(best, height * (i - left - 1))
        stack.append(i)
    return best
```

Test it with `python3 judge.py largest_area broken/14.py`. There are two mistakes. Which question does each of them answer wrongly: "how far to the right?" or "how far to the left?"

<details>
<summary>Solution</summary>

1. **Right:** the loop ends while bars are still on the pile. Whoever is never ended gets no area. `heights + [0]` repairs it.
2. **Left:** `left = 0` if the pile is empty. The left border is the place **before** the first bar, so it must be `-1`. With 0, the width is one too small.

The example hid both of them: the best rectangle had borders on both sides. Test with bars that touch the edges: `[2, 2]`, `[3]`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What waits on the pile in "days until warmer"?
- The warmest days
+ Days that have not found a warmer day yet
- All days
! When the warmer day comes, they leave.

? The pile holds 9, 6, 4 (4 on top). Now 7 comes. How many leave the pile? Type the number.
= 2
! 4 and 6 leave, 9 stays.

? What does the pile look like after that?
- 7
+ 9, 7
- 9, 6, 7
! It goes down again.

? How often is one element pushed and popped at most?
+ Once each
- n times each
- log n times
! That is why the run time is O(n).

? You look for the next smaller value. When does the top leave?
+ When it is larger than the new one
- When it is smaller than the new one
- Never
! It has found a smaller one: the new one.

? What is the next larger value of 3 in `[3, 1, 2, 5, 4]`? Type the number.
= 5

? The numbers stand in a circle. How many rounds do you walk? Type the number.
= 2
! In the second round, nobody is pushed.

? What is the largest rectangle in `[2, 1, 2]`? Type the area.
= 3
! Height 1, width 3. The other ones have the area 2.

? Why is a bar of height 0 added at the end?
- To make the rectangle larger
+ So that every bar leaves the pile and is counted
- To avoid a division by zero
! It is smaller than every real bar.

? What remains as the smallest number if you remove 1 digit from 1432? Type it.
= 132
! 4 is larger than the 3 after it.
```

## Common mistakes

- **`if` instead of `while`.** One new value may give an answer to many.
- **`<` and `<=` exchanged.** Test with equal values.
- **Forgetting those who are left at the end.** They have no answer (0 or -1), or they still have to be calculated (rectangle).
- **Values instead of positions** on the pile, although distances are wanted.
- **`i - left` instead of `i - left - 1`** for the width: both borders are outside.

## In production

- **"Highest since"** in stock prices, weather, load, and records in sports.
- **Compilers and graphics:** which windows or hills hide others behind them.
- **Changed priorities:** in the display of a debugger or a log, "the last line with a smaller indentation" is the parent. That is "previous smaller".
- In SQL, such a question is hard to express, and slow. If you need it often, calculate it while the data comes in.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** a slice of `int` positions, cut with `s = s[:len(s)-1]`.
- **[Rust](/programming/rust/16-collections/):** `while let Some(&top) = stack.last()` with an `if` and `break` inside.
- **Java:** `ArrayDeque<Integer>`, or an `int[]` with a counter, which is several times faster.
- In every language: an array of length n and a number "how many" are enough, because never more than n elements lie on it.

## Oral questions

1. *What is a monotonic stack?* Strong answer: always in order; those who can never be an answer leave. ([Let the days wait](#let-the-days-wait))
2. *Why is it O(n)?* Strong answer: count per element, not per loop: one push, at most one pop. ([Why is it O(n)](#why-is-it-on-with-a-loop-in-a-loop))
3. *How do you handle equal values?* Strong answer: read the word in the problem; `<` or `<=`; for counting pieces, one side strict and the other not. ([Four variants](#four-variants))
4. *Explain the largest rectangle.* Strong answer: each bar as height, next smaller on both sides, width between them, zero at the end. ([The largest rectangle](#the-largest-rectangle))
5. *How do you recognise this pattern?* Strong answer: "next larger/smaller", "how long until", brute force walks to the side until something larger comes. ([Mental model](#mental-model))

## Cheat sheet

| Task | Code |
| --- | --- |
| Next larger | `while s and a[s[-1]] < x: ans[s.pop()] = x` then `s.append(i)` |
| Next smaller | The same with `>` |
| Previous larger | `while s and a[s[-1]] <= x: s.pop()`, then the answer is `s[-1]` if there is one, then push |
| Circle | `for step in range(2 * n)`, `step % n`, push only while `step < n` |
| Live | Pairs `(value, days swallowed)` |
| Rectangle | `h * (i - left - 1)`, `left = s[-1] if s else -1`, add `[0]` |
| Remove digits | Pop larger digits while `k`, rest from the end, `lstrip("0") or "0"` |
| Cost | O(n) time, O(n) space |

## Primary sources

- [LeetCode: problems with the topic "Monotonic Stack"](https://leetcode.com/tag/monotonic-stack/)
- [cp-algorithms: minimum stack and minimum queue](https://cp-algorithms.com/data_structures/stack_queue_modification.html)

```next
You let values wait, and answer many of them with a single new one.
Outside, a real line has formed. Mira has a rule: who comes first is served first. "And what if only the last ten minutes count?" asks the guest. "Then somebody must be able to leave at **both** ends."
/programming/dsa/15-queues/ | Queues and deques
```
