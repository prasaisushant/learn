---
title: Advanced dynamic programming
description: Growing sequences, state machines for buying and selling, intervals, trees, and a whole set packed into one number.
sidebar:
  label: Advanced DP
  order: 37
---

*Tested with Python 3.14.6. Time: about 140 minutes with the lab.*

```story
"Thirteen places," says Lena. "If I stand at place 7 and have already been at 2, 5 and 9: does it still matter in which order?"
"No," says Mira. "The rest of the way is the same."
"So all these orders are **one** state." Lena counts on the paper. "Which places are done, and where am I. That is 8,192 times 13. About a hundred thousand." She looks up. "And not six billion."
```

```guess
? How do you remember "2, 5 and 9 are done" as one single number?
- 259
+ 548, because 2² + 2⁵ + 2⁹ = 548
- 16, the sum
! Each place gets one bit. So a whole set fits into one number, and a number can be a place in a table. 259 would not do: is that 2, 5, 9, or 25 and 9?
```

## The basics first

### There are only a few kinds of states

You can already do DP with one place, two places, and a remaining limit. In hard problems, the **method** stays the same. Only the state looks different. There are five kinds, and this page shows one problem for each:

| State | Question | Problem |
| --- | --- | --- |
| Ends exactly here | "The best that ends with this element" | Longest growing sequence |
| Place + situation | "The best up to today, **and I am now in situation X**" | Buying and selling |
| Beginning and end | "The best for the piece from i to j" | Balloons |
| Node in the tree | "The best in this subtree, with and without the root" | Loot in the tree |
| Set + place | "These are done, and I stand here" | The courier |

### Growing sequences, the simple way

> Strike out numbers until the rest grows strictly. How long can it be? `[10, 9, 2, 5, 3, 7, 101, 18]` gives 4: 2, 3, 7, 18. (On LeetCode: 300, Longest Increasing Subsequence. Medium.)

1. **State:** `f(i)`: longest growing sequence that ends exactly with number i.
2. **Decision:** which number stood before it? Any smaller one on the left: `f(i) = 1 + max(f(j))` for all j < i with a smaller number.
3. **Beginning:** alone: 1.
4. **Answer:** the largest of all.

```algo
title The longest growing sequence that ends here
grid 10 9 2 5 3 7 101 18 / _ _ _ _ _ _ _ _
names number f
step 10, 9 and 2: nothing smaller stands to the left. | set 1:0=1 1:1=1 1:2=1 | mark green 1:0-1:2
step 5: the 2 is smaller and has 1. So 2. The same for the 3. | set 1:3=2 1:4=2 | mark blue 0:2; green 1:3,1:4
step 7: smaller are 2 (1), 5 (2), 3 (2). The best is 2, plus one. | set 1:5=3 | mark blue 0:2-0:4; green 1:5
step 101: the best one before it is the 7. So 4. And 18: also 4. | set 1:6=4 1:7=4 | mark blue 0:5; green 1:6,1:7 | note the answer is 4
```

```python title="longest_growing_slow.py"
def longest_growing(nums):
    best = []
    for i, x in enumerate(nums):
        best.append(1 + max((best[j] for j in range(i) if nums[j] < x), default=0))
    return max(best, default=0)

print(longest_growing([10, 9, 2, 5, 3, 7, 101, 18]))
```

```text
4
```

O(n²). For 2,000 numbers, this is good. For 100,000, it is too slow. The quicker way comes in the next section.

:::tip[First visit?]
The slow version above and buying and selling are the useful part for most interviews. Trees come next. Balloons and the courier are truly hard: read them as a story the first time, without wanting to be able to write them.
:::

## Why this matters

A courier company plans the round of each van. A chip factory drills 40 holes, and the arm should move as little as possible. A database decides in which order five tables are joined: "tables A, C and D are already joined, what is the cheapest way to do this?" That is exactly the state "set", in every PostgreSQL server, with each query.

And state machines are everywhere: a connection is open, waiting or closed. Once you describe a problem as "situations and transitions", it often solves itself.

## Objectives

After this page you can:

- find the longest growing sequence in O(n log n)
- draw a state machine, and turn it into a few variables
- solve problems on pieces from i to j, by asking for the **last** step
- return two values from a subtree
- pack a set into a number, and use it as a state

## Prerequisites

- [Dynamic programming](/programming/dsa/34-dynamic-programming/) and [in two dimensions](/programming/dsa/35-dp-grids-and-texts/)
- [Solving tree problems](/programming/dsa/21-tree-problems/): what does a node report to its parent?
- [Binary search](/programming/dsa/16-binary-search/): `bisect_left`

## Mental model

```mermaid
flowchart TB
  A["What does the rest of the problem depend on?"] --> B["only on the place"]
  A --> C["on the place and a situation: state machine"]
  A --> D["on a piece i to j: intervals"]
  A --> E["on a subtree: tree"]
  A --> F["on which ones are done: set as bits"]
```

Imagine that you hand over your work to a colleague in the middle. What is the **shortest** note with which they can go on? This note is the state. Everything that you would only tell for fun does not belong to it.

## In depth

### Growing sequences, quick

Imagine that you put the numbers on piles, from left to right. For each **length**, you only remember: what is the **smallest number** with which a sequence of this length can end? A smaller end is always better, because more fits behind it.

```algo
title The smallest end for each length
array 10 _ _ _
step 10: a sequence of length 1 ends with 10. | mark green 0 | row next: 9 2 5 3 7 101 18
step 9 is smaller: a better end for length 1. Then 2 is better still. | set 0=2 | mark orange 0 | row next: 5 3 7 101 18
step 5 is larger than all: a new length. | set 1=5 | mark green 1 | row next: 3 7 101 18
step 3: the first end that is not smaller than 3 is the 5. Replace it. | set 1=3 | mark orange 1 | row next: 7 101 18
step 7: larger than all. 101: larger than all. | set 2=7 3=101 | mark green 2,3 | row next: 18
step 18 replaces 101. The length stays 4. | set 3=18 | mark orange 3 | row next: | note length 4
```

This list is always sorted. Why? A growing sequence of length 3 contains one of length 2, without its last number, and this one ends smaller. So the smallest end for length 2 is always smaller than the one for length 3. So binary search finds the place:

```python title="longest_growing.py"
from bisect import bisect_left

def longest_growing(nums):
    ends = []                          # ends[k]: smallest end of a sequence of length k + 1
    for x in nums:
        i = bisect_left(ends, x)
        if i == len(ends):
            ends.append(x)
        else:
            ends[i] = x
    return len(ends)

print(longest_growing([10, 9, 2, 5, 3, 7, 101, 18]), longest_growing([7, 7, 7]))
```

```text
4 1
```

O(n log n). **Beware:** at the end, `ends` is usually **not** the sequence itself, only its length is right. (If you want the sequence, store **positions** in `ends`, and note for each number the position that stood one place before it, `ends[place - 1]`, at the moment when you put it in. Then go back from the last one, as in `which_coins` of lesson 34.) If equal numbers are allowed ("does not fall"), take `bisect_right`.

In disguise: envelopes that fit into one another (354: sort by width, and equal widths by height **downwards**, then this function on the heights). Fewest numbers to delete until everything grows: `n - length`.

### Situations: buy, sell, wait

> You own at most one share. After a sale, you must wait for one day. What is the greatest profit? `[1, 2, 3, 0, 2]` gives 3. (On LeetCode: 309, Best Time to Buy and Sell Stock with Cooldown. Medium.)

Every evening, I am in one of three situations. Draw them, and the arrows between them:

```mermaid
stateDiagram-v2
  direction LR
  free --> free: wait
  free --> have: buy (- price)
  have --> have: keep
  have --> sold: sell (+ price)
  sold --> free: wait a day
```

For each situation, there is one number: how much money do I have at most, if I am in it tonight? And for each one, ask: **from where can I have come?** Just follow the arrows backwards:

```python title="best_trades.py"
def best_trades(prices):
    free, have, sold = 0, float("-inf"), float("-inf")
    for price in prices:
        free, have, sold = max(free, sold), max(have, free - price), have + price
    return max(free, sold)

print(best_trades([1, 2, 3, 0, 2]), best_trades([5, 4, 3]))
```

```text
3 0
```

Follow the three numbers through `[1, 2, 3, 0, 2]`. Each one looks at the column before:

```algo
title Money tonight, for each situation
grid 0 0 0 1 2 2 / -inf -1 -1 -1 1 1 / -inf -inf 1 2 -1 3
cols start 1 2 3 0 2
names free have sold
step Before the first day: no share, no money. The other two are impossible. | mark blue 0:0; gray 1:0,2:0
step Price 1. Buy: 0 - 1 = -1. | mark blue 0:0; green 1:1
step Price 2. Sell: -1 + 2 = 1. Or keep the share: -1. | mark blue 1:1; green 1:2,2:2
step Price 3. Sell: -1 + 3 = 2. And free is now 1: sold yesterday, waited today. | mark blue 1:2,2:2; green 2:3,0:3
step Price 0. Buy with the 1 from free: 1 - 0 = 1. (The 2 from sold is not allowed, it must wait a day.) | mark blue 0:3; green 1:4
step Price 2. Sell: 1 + 2 = 3. The best of free and sold is the answer. | mark blue 1:4; green 2:5 | note 3
```

Python first calculates all three on the right with the **old** values, and then stores them. In other languages, you need helper variables.

`-inf` for "I have one" at the beginning: impossible, since nothing has been bought.

**All six share problems** (121, 122, 123, 188, 309, 714) are this picture with small changes: a fee is subtracted on the arrow "sell". 
**"At most k trades"** (123, 188): the situations exist once for **each number of trades**. A trade is counted when buying, so the way leads from `free[t - 1]` to `have[t]`:

```python title="few_trades.py"
def few_trades(prices, k):
    free = [0] * (k + 1)                         # free[t]: no share, at most t trades begun
    have = [float("-inf")] * (k + 1)
    for price in prices:
        for t in range(k, 0, -1):
            free[t] = max(free[t], have[t] + price)            # sell
            have[t] = max(have[t], free[t - 1] - price)        # buy: one more trade
    return free[k]

print(few_trades([3, 2, 6, 5, 0, 3], 2), few_trades([3, 2, 6, 5, 0, 3], 1))
```

```text
7 4
```

t runs backwards, so that `free[t - 1]` is still the value from yesterday. You know this from the knapsack.

**If k is very large,** say a million, but there are only 1,000 days: a trade needs two days, a buy and a sell. So if `k >= len(prices) // 2`, the limit is never reached. Then simply add up all rises from one day to the next, in O(n).

**If a situation lasts several days.** "You may start up to k runs, each at least 3 days long, and day i brings `gain[i]` (perhaps negative)." The gain of a whole run from day s to day i is a difference of prefix sums: `before[i + 1] - before[s]`. So the best run that ends on day i needs the largest value of `ready[s] - before[s]`, and this can be carried along in one variable, as in [cut into groups](/programming/dsa/34-dynamic-programming/#cut-into-groups). The minimum length only means that a start s enters **late**, when i reaches s + 2. A forced pause of 4 days after a run means: look at `ready` from 4 days earlier.
### A piece from i to j

First an easy one of this kind.

> A stick of the length 7 must be cut at the places 1, 3, 4 and 5. Each cut costs the length of the piece that you are cutting. In which order is it cheapest? 16. (On LeetCode: 1547, Minimum Cost to Cut a Stick. Hard.)

1. **State:** `f(l, r)`: the smallest cost for the piece between the places l and r.
2. **Decision:** where do I cut this piece **first**? At k. It costs `r - l`, and then two smaller pieces are left, which do not influence each other: `r - l + f(l, k) + f(k, r)`.
3. **Beginning:** no cut place inside: 0.

```python title="cut_stick.py"
from functools import cache

def cut_stick(length, cuts):
    @cache
    def f(l, r):
        inside = [k for k in cuts if l < k < r]
        if not inside:
            return 0
        return r - l + min(f(l, k) + f(k, r) for k in inside)
    return f(0, length)

print(cut_stick(7, [1, 3, 4, 5]))
```

```text
16
```

**The state is a piece, the decision is a place in it.** With this in mind, the famous hard one:
> Balloons with numbers. If you burst one, you get its number times its two neighbours, and then the neighbours move together. What is the greatest sum? `[3, 1, 5, 8]` gives 167. (On LeetCode: 312, Burst Balloons. Hard.)

"Which one do I burst first?" leads to nothing: afterwards, the left and the right part are neighbours, so they influence each other. Now turn it round: **which one do I burst last?**

If k is the last one in the piece between l and r, then all others in the piece have already gone. So its neighbours are l and r. And everything to the left of k was burst with k as a fixed border, independently of the right side. The two halves do not influence each other any more:

`f(l, r) = max over k: f(l, k) + a[l] * a[k] * a[r] + f(k, r)`

```algo
title 3 1 5 8 between two borders of 1. Row l, column r
grid _ _ _ _ / _ _ _ _ / _ _ _ _ / _ _ _ _
cols r=2 r=3 r=4 r=5
names l=0 l=1 l=2 l=3
step With the borders, the list is 1 3 1 5 8 1, at the places 0 to 5. First all pieces with ONE balloon between the borders: 1*3*1, 3*1*5, 1*5*8, 5*8*1. | set 0:0=3 1:1=15 2:2=40 3:3=40 | mark green 0:0,1:1,2:2,3:3
step Two balloons, 3 and 1, between the places 0 and 3. If the 3 is last: 15 for the 1, then 1*3*5 = 15. Together 30. If the 1 is last: 3 + 1*1*5 = 8. | set 0:1=30 | mark blue 1:1,0:0; green 0:1
step The other two pieces of this width. | set 1:2=135 2:3=48 | mark green 0:1,1:2,2:3
step Three balloons. | set 0:2=159 1:3=159 | mark green 0:2,1:3
step All four. If the 8 is last, 3, 1 and 5 are gone, so its neighbours are the two borders: 1*8*1 = 8. Before it, the piece from 0 to 4 gave 159. | set 0:3=167 | mark blue 0:2; green 0:3 | note 159 + 8 = 167
```

```python title="burst.py"
def burst(balloons):
    a = [1] + balloons + [1]                       # the missing neighbours
    n = len(a)
    best = [[0] * n for _ in range(n)]             # best[l][r]: everything BETWEEN l and r
    for width in range(2, n):                      # short pieces first
        for l in range(n - width):
            r = l + width
            best[l][r] = max(best[l][k] + a[l] * a[k] * a[r] + best[k][r]
                             for k in range(l + 1, r))
    return best[0][n - 1]

print(burst([3, 1, 5, 8]))
```

```text
167
```

By hand: 1 first (3·1·5 = 15), then 5 (3·5·8 = 120), 3 (1·3·8 = 24), and 8 at last (8): 167.

O(n³) for up to a few hundred elements. **The order matters:** all shorter pieces must be finished before the longer ones. So the outer loop is the width.

Further problems of this kind: multiplying matrices in the best order, longest palindrome with gaps (516), games in which two take turns from the ends (486).

**A game from both ends.** Two players take turns. Each takes a number from the left or the right end. Who gets more? Do not store two totals, but only one number: **by how much is the one whose turn it is ahead at the end?** If I take a number, the other one is next, and what they win is my loss. That is the minus:

```python title="ahead.py"
from functools import cache

def ahead(nums):
    @cache
    def f(i, j):
        if i > j:
            return 0
        return max(nums[i] - f(i + 1, j), nums[j] - f(i, j - 1))
    return f(0, len(nums) - 1)

print(ahead([1, 5, 2]), ahead([1, 5, 233, 7]))
```

```text
-2 222
```

-2: the first player loses by 2. 222: the first one wins. This one line, "my gain minus the best result of the other one", fits nearly all games with two players and open cards.

(One more relative: a **search tree with the shortest average way**, if you know how often each key is asked for. The decision for the piece i to j is the root. Everything in the piece then lies one level deeper, so add the sum of all its frequencies once.)

### A tree

> The houses are nodes of a tree. Two directly connected ones must not both be robbed. (On LeetCode: 337, House Robber III. Medium.)

From lesson 21: what must a child report to its parent, so that the parent can decide? Here **two** numbers: the best **without** itself, and the best **with** itself.

```algo
title (best without me, best with me)
tree 3 2 4 - 5 - 1
step The leaves: without 0, with their own value. | mark blue 5,1 | label 5=(0,5) | label 1=(0,1)
step The 2: without me 5 (the child may do what it likes), with me 2 + 0 = 2. | mark green 2; blue 5 | label 2=(5,2)
step The 4: without me 1, with me 4 + 0 = 4. | mark green 4; blue 1 | label 4=(1,4)
step The root: without me max(5, 2) + max(1, 4) = 9. With me 3 + 5 + 1 = 9. | mark green 3; blue 2,4 | label 3=(9,9) | note 9
```

```python title="loot_tree.py"
from structures import make_tree

def loot_tree(root):
    def go(node):
        if node is None:
            return 0, 0
        left_without, left_with = go(node.left)
        right_without, right_with = go(node.right)
        without = max(left_without, left_with) + max(right_without, right_with)
        with_me = node.val + left_without + right_without
        return without, with_me

    return max(go(root))

print(loot_tree(make_tree([3, 2, 4, None, 5, None, 1])), loot_tree(make_tree([3, 2, 3, None, 3, None, 1])))
```

```text
9 7
```

If I am taken, both children must stay "without". If I am not, each child may do what is better for it. O(n), and no table: the call stack is the table.

Do you need the answer for **every** node as the root? Then do not start n times, but walk twice: [an answer for every node](/programming/dsa/21-tree-problems/#an-answer-for-every-node).

### Digit by digit

> How many numbers from 1 to N have only **different** digits? N can have 18 digits. (On LeetCode: 2376, Count Special Integers. Hard.)

Counting them one by one is impossible. But a number is only a **row of digits**, and we can fill the places from left to right, like the wheels of a lock. What must I know when I stand at place i?

1. **Am I still at the limit?** If N = 327 and I began with a 3, the next digit may only be 0 to 2. If I began with a 1 or 2, I am already smaller, and everything is allowed, for ever.
2. **What matters for the property?** Here: which digits have been used (a set as a number with 10 bits, lesson 38). For "the digit sum is divisible by 7", it would be the sum modulo 7.
3. **Has the number begun?** 27 is written as 027 here. This 0 in front is no digit of the number. It must not count as "used".

```algo
title All numbers up to 327, place by place
node r 50,0 "???"
node a 12,1 "0??"
node b 40,1 "1??"
node c 62,1 "2??"
node d 90,1 "3??"
node e 62,2 "30?"
node f 80,2 "31?"
node g 99,2 "32?"
link r a
link r b
link r c
link r d
link d e
link d f
link d g
step The first digit can be 0 to 3. | mark blue r | edge orange r-d
step With 0, 1 or 2, we are below the limit. The other places are free: 0 to 9. | mark green a,b,c; orange d
step With 3, we are still at the limit. The next digit can only be 0 to 2. | mark orange d; green e,f
step Only one single way always stays at the limit: 3, 2, 7. All others become free sooner or later. | mark orange r,d,g | edge orange r-d d-g | note that is why there are so few states
```

```python title="different_digits.py"
from functools import cache

def up_to(limit):
    """How many numbers from 1 to limit have only different digits, and what is their sum?"""
    digits = str(limit)

    @cache
    def fill(i, used, at_limit, begun):
        if i == len(digits):
            return (1, 0) if begun else (0, 0)
        count = total = 0
        worth = 10 ** (len(digits) - 1 - i)                   # what a digit at this place is worth
        top = int(digits[i]) if at_limit else 9
        for d in range(top + 1):
            now_begun = begun or d > 0
            if now_begun and used >> d & 1:
                continue                                      # already used
            now_used = used | 1 << d if now_begun else 0
            c, t = fill(i + 1, now_used, at_limit and d == top, now_begun)
            count += c
            total += t + d * worth * c                        # this digit stands in c numbers
        return count, total

    return fill(0, 0, True, False)

def different_digits(low, high):
    return up_to(high)[0] - up_to(low - 1)[0]

print(up_to(20), different_digits(10, 327), up_to(10**18)[0])
```

```text
(19, 199) 247 8877690
```

The recipe consists of parts that you can exchange:

- **From low to high:** `up_to(high) - up_to(low - 1)`, as with prefix sums.
- **Only the number of them:** return one value. **Their sum, too:** return a pair. A digit d at a place worth 100 gives 100 · d to **each** of the c numbers that follow.
- **If zeros in front do no harm** (the digit sum, for example), leave out `begun`.

**Cost:** places · states of the property · 2 · 2 · 10 digits. Here 18 · 1,024 · 40, and most of these states never come up.

**The signal:** "how many numbers from low to high ...", limits like 10¹⁸, and a condition on the **digits**. Its small brother without the third flag is in exercise 11.

### Whole groups at once

> Tasks take `hours[i]`. One day has `limit` hours. A task must not be split over two days. How few days are enough? Up to 14 tasks. (On LeetCode: 1986, Minimum Number of Work Sessions to Finish the Tasks. Medium.)

Few things, and you must know **which** have been done: a state per set, as with the courier in the worked example below. But here, one step is not a single task, but a **whole group** (one day). So go through all groups that can be taken from what is left:

```python title="fewest_days.py"
def fewest_days(hours, limit):
    n = len(hours)
    full = (1 << n) - 1
    total = [0] * (full + 1)                          # the hours of each set
    for s in range(1, full + 1):
        low = s & -s                                  # its lowest member
        total[s] = total[s ^ low] + hours[low.bit_length() - 1]

    best = [0] + [n] * full
    for s in range(1, full + 1):
        low = s & -s
        group = s
        while group:                                  # every part of s
            if group & low and total[group] <= limit:
                best[s] = min(best[s], best[s ^ group] + 1)
            group = (group - 1) & s
    return best[full]

print(fewest_days([1, 2, 3], 3), fewest_days([3, 1, 3, 1, 1], 8), fewest_days([5, 4, 3, 3], 8))
```

```text
2 2 2
```

Three things to understand here:

- **`(group - 1) & s` gives the next smaller part of s.** Subtracting 1 turns the lowest 1 off, and all bits below it on. `& s` keeps only those that belong to s. For s = 101: 101, 100, 001, 000.
- **`group & low`:** the first task that is left must be done on some day. So let it be this one. Otherwise, the same division into days would be counted in every order.
- **The cost is 3ⁿ,** and not 4ⁿ: for each task, there are three possibilities: not in s, in s but not in the group, in the group. 3¹⁴ is about 5 million, 3¹⁶ is 43 million. So up to about 15 things.

**The signal:** "divide a few things into as few groups as possible", or "into exactly k teams", and whether a group is allowed can be checked for each group on its own. If the group can also be built up one by one (as here, with "how many hours are left today?"), the state (set, rest of the day) with 2ⁿ · n steps is even quicker.
## Worked example

**Problem: The courier.** Begin at place 0, visit each of the n places once, and return. What is the shortest round? (The "travelling salesman problem". On LeetCode: 943 and 847 are relatives. Hard.)

1. **Trying everything:** (n - 1)! orders. For the café and 13 more places (n = 14), that is 13! = 6.2 billion, and for n = 20, about 10¹⁷.
2. **State:** which places are done, and where am I? `f(done, here)`: the shortest way that begins at 0, visits exactly the places in `done`, and ends at `here`.
3. **The set as a number:** place k is done if bit k is set. `1 << k` is the number with only bit k (that is 2 to the power of k). `done & (1 << k)` tests it, `done | (1 << k)` adds it. The next lesson explains bits in detail.
4. **Decision:** which place comes next? Any one that is not done yet.
5. **Beginning:** only place 0 is done, and I am there: 0. **Answer:** all are done, plus the way home.

A small one with three places: from 0 to 1: 5, from 1 to 2: 3, from 0 to 2: 4 (the same both ways):

```algo
title done as bits (place 2, 1, 0)
grid 0 _ _ / _ _ _ / _ _ _ / _ _ _
names 001 011 101 111
cols at_0 at_1 at_2
step Only 0 is done, I stand at 0. | mark green 0:0
step Go to 1 (5) or to 2 (4). One more bit is set. | set 1:1=5 2:2=4 | mark blue 0:0; green 1:1,2:2
step From {0, 1} at 1 to 2: 5 + 3. | set 3:2=8 | mark blue 1:1; green 3:2
step From {0, 2} at 2 to 1: 4 + 3. | set 3:1=7 | mark blue 2:2; green 3:1
step All are done. Plus the way home: 7 + 5, or 8 + 4. Both 12. | mark green 3:1,3:2 | note 12
```

```python title="shortest_round.py"
def shortest_round(dist):
    n = len(dist)
    inf = float("inf")
    best = [[inf] * n for _ in range(1 << n)]
    best[1][0] = 0
    for done in range(1, 1 << n, 2):                    # place 0 is always done: odd numbers only
        for here in range(n):
            so_far = best[done][here]
            if so_far == inf:
                continue
            for there in range(n):
                bit = 1 << there
                if done & bit == 0 and so_far + dist[here][there] < best[done | bit][there]:
                    best[done | bit][there] = so_far + dist[here][there]
    return min(best[-1][here] + dist[here][0] for here in range(n))

print(shortest_round([[0, 10, 15, 20], [10, 0, 35, 25], [15, 35, 0, 30], [20, 25, 30, 0]]))
```

```text
80
```

- `1 << n` is 2 to the power of n: the number of all sets. Counting from 0 to there goes through **every** set once.
- `done & bit == 0` asks: is the place not in the set yet? In Python, `&` is calculated before `==`.
- `done | bit` is the same set with one more place.
- `best[-1]` is the last row: the number with all bits on, so "all are done".

6. **Why is the order right?** Adding a bit always makes the number larger. So simply count upwards.
7. **Cost:** 2ⁿ · n². For n = 13, about 1.4 million. For 20, about 400 million: at the limit. For 50, impossible. Then you need approximations: they find rounds that are within a few percent of the best, even for thousands of places.

**How you recognise it:** n is at most about 20, and it is about "each exactly once" or "which are already used". A limit of n ≤ 20 in a problem is nearly a confession.

## Demo lab

1. Solve all five problems with the judge.
2. Change `best_trades` for a fee: each sale costs `fee`, but there is no waiting day. Draw the picture first.
3. Measure `shortest_round` with 8, 10, 12 and 14 places. By which factor does the time grow with two more places?

<details>
<summary>Solutions</summary>

Step 2, only two situations are left:

```python title="with_fee.py"
def with_fee(prices, fee):
    free, have = 0, float("-inf")
    for price in prices:
        free, have = max(free, have + price - fee), max(have, free - price)
    return free

print(with_fee([1, 3, 2, 8, 4, 9], 2))
```

```text
8
```

Step 3 (your times will differ):

```python title="measure.py" norun
import random, time
from shortest_round import shortest_round

for n in (8, 10, 12, 14):
    dist = [[random.randint(1, 99) for _ in range(n)] for _ in range(n)]
    start = time.perf_counter()
    shortest_round(dist)
    print(n, round(time.perf_counter() - start, 3), "seconds")
```

Two more places: four times as many sets, and a bit more work for each. So about 5 to 6 times as long.

</details>

## Exercises

**Recall**

1. Name the five kinds of states on this page.
2. In the balloons, why do you ask for the last one, and not for the first?
3. Which two numbers does a node report in the loot in the tree?

**Apply**

4. **Hard: Envelopes.** Each has a width and a height. One fits into another if **both** are smaller. How many can be put into one another at most? (On LeetCode: 354)
5. **Hard: Balloons.** `python3 judge.py burst`.
6. **Medium: Cutting palindromes.** How many palindromes does a text contain, counting each place? "aaa": 6. Use a state "from i to j". (On LeetCode: 647)

**Troubleshoot**

7. `longest_growing([7, 7, 7])` returns 3. Which function was used wrongly?
8. In Java, someone writes `free = max(free, sold); have = max(have, free - price); sold = have + price;`. What is wrong?
9. In `burst`, the outer loop runs over `l` from 0 up, instead of over the width. The result is wrong. Why?

**Design**

10. Five jobs for five people, `cost[p][j]` is known. Each one gets exactly one job. What is the state, if the people are handed their jobs one after the other?
11. How many numbers up to 10¹⁸ do not contain the digit 4? Counting is impossible. What could be the state?
12. A database must join 12 tables. In which order? Describe the state and the decision. What does it do with 30 tables?

<details>
<summary>Solutions</summary>

1. Ends here; place and situation; piece from i to j; subtree; set (and place).
2. After the first one, left and right become neighbours, and depend on each other. The last one separates them.
3. The best with and without itself.
4. Sort by width, equal widths by height from large to small. So two of the same width can never follow each other in a growing sequence of heights.

   ```python title="envelopes.py"
   from solutions.longest_growing import longest_growing

   def most_nested(envelopes):
       envelopes = sorted(envelopes, key=lambda e: (e[0], -e[1]))
       return longest_growing([height for width, height in envelopes])

   print(most_nested([[5, 4], [6, 4], [6, 7], [2, 3]]))
   ```

   ```text
   3
   ```

5. See [A piece from i to j](#a-piece-from-i-to-j).
6. From i to j is a palindrome if the two ends are equal and the inside is one.

   ```python title="count_mirrors.py"
   def count_mirrors(text):
       n, count = len(text), 0
       mirror = [[False] * n for _ in range(n)]
       for i in range(n - 1, -1, -1):
           for j in range(i, n):
               if text[i] == text[j] and (j - i < 2 or mirror[i + 1][j - 1]):
                   mirror[i][j] = True
                   count += 1
       return count

   print(count_mirrors("aaa"), count_mirrors("abc"))
   ```

   ```text
   6 3
   ```

   i runs backwards, because `[i + 1]` must already be finished.
7. `bisect_right`. It puts equal numbers behind each other. For strict growth, `bisect_left`.
8. The second line already uses the new `free`, and the third the new `have`. So it buys and sells on the same day, or skips the waiting day. Save the old values first.
9. `best[k][r]` with k > l is needed, but not calculated yet. The width guarantees that all shorter pieces are finished. (Going through l **backwards** would also work, as in exercise 6.)
10. Which jobs have been given away: a number with 5 bits. How many people have been served is the number of set bits, so it need not be stored. Decision: which free job does the next person get?
11. Digit by digit from the left. State: at which digit am I, and am I still exactly at the upper limit (then the next digit may not be larger than that of the limit) or already below it? About 18 · 2 states. This is **digit DP** ([digit by digit](#digit-by-digit)), and it fits all questions of the form "how many numbers up to N have this property?" An example: how many of them do not contain the digit 4?

    ```python title="without_four.py"
    from functools import cache

    def without_four(limit):
        digits = str(limit)

        @cache
        def count(i, at_limit):
            """In how many ways can the digits from place i on be filled?"""
            if i == len(digits):
                return 1
            top = int(digits[i]) if at_limit else 9
            return sum(count(i + 1, at_limit and d == top) for d in range(top + 1) if d != 4)

        return count(0, True)

    print(without_four(1000), sum("4" not in str(x) for x in range(1001)))
    print(without_four(10**18))
    ```

    ```text
    730 730
    150094635296999122
    ```

    0 is counted as well. `at_limit` stays True only if every digit up to here was the same as in the limit. If the property needs more, such as "the digit before" (no two equal ones side by side) or the sum of the digits, add it to the state.
12. State: which tables have already been joined (12 bits). Decision: how is this set split into two smaller ones? The cheapest plan of each set is remembered. For 30 tables, 2³⁰ sets are too many. PostgreSQL changes to a random method from 12 on (`geqo_threshold`).

</details>

## Break-fix scenario

Time limit: 15 minutes. The program calculates the greatest profit with a waiting day. `[1, 4]` gives 3, correct. `[5, 4, 3]` gives 0, correct. But `[1, 2, 3, 0, 2]` gives 4 instead of 3.

```python title="broken.py"
def best_trades(prices):
    free, have = 0, float("-inf")
    for price in prices:
        free, have = max(free, have + price), max(have, free - price)
    return free
```

Test it with `python3 judge.py best_trades broken/37.py`. Draw the picture that belongs to this program.

<details>
<summary>Solution</summary>

The picture has only two situations: free and have. The arrow "sell" leads directly to "free", and on the next day you may buy. So the waiting day does not exist. The program correctly solves a different problem (122).

A rule about the past ("yesterday I sold") must be in the state. So a third situation, "sold", from which only an arrow to "free" leads.

This is a general way to find mistakes: draw the picture for the **code**, and compare it with the picture for the **problem**.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The longest strictly growing sequence in `[3, 1, 2, 2, 4]` has which length? Type the number.
= 3

? What does the list `ends` contain at the end?
- The longest sequence itself
+ The smallest end for each length
- The sorted numbers

? What does the quick version cost?
- O(n)
+ O(n log n)
- O(n²)

? What must be in the state if there is a rule "not on the day after a sale"?
+ Whether something was sold just now
- All days so far
- The prices of the last week

? Problems with pieces from i to j: which pieces must be calculated first?
- The ones that begin on the left
+ The short ones
- The long ones

? In the balloons, k is the last one in the piece between l and r. Who are its neighbours at that moment?
- k - 1 and k + 1
+ l and r

? How many sets of 10 places are there? Type the number.
= 1024

? Which number describes the set with the places 0 and 3 (bits)? Type it.
= 9

? A problem says n ≤ 15 and "each exactly once". What do you think of?
- Greedy
+ A set as bits
- Binary search

? The tree has the values 1, 5, 1 in a line (root, child, grandchild). The best loot? Type the number.
= 5
```

## Common mistakes

- **Reading the sequence from `ends`.** Only the length is right.
- **Updating the situations one after the other** with values that are already new.
- **The wrong order** with pieces from i to j.
- **Asking for the first step** where only the last one separates the halves.
- **Sets as bits for n = 30.** A billion states, times n.

## In production

- **Rounds:** OR-Tools solves planning with many vans, time windows and loads. Nobody writes this themselves.
- **Databases:** in PostgreSQL, `join_collapse_limit` and `geqo_threshold` decide how long the planner may look for the best order.
- **State machines** in code: write the situations down as an `Enum`, and the transitions as a table. The picture from this page is at the same time the documentation.
- **`patience diff` in Git** uses the longest growing sequence to find lines that both files have in the same order.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `free, have, sold = max(free, sold), max(have, free-price), have+price` works as in Python.
- **[Rust](/programming/rust/16-collections/):** `partition_point` replaces `bisect_left`. Tuples for the situations.
- **C++:** `std::lower_bound`. For sets, `__builtin_popcount` counts the bits.

## Oral questions

1. *Explain the longest growing sequence in O(n log n).* Strong answer: smallest end per length, sorted, binary search, only the length is right. ([Growing sequences, quick](#growing-sequences-quick))
2. *How do you solve the share problems?* Strong answer: situations and arrows, one number each, all updated at once. ([Situations](#situations-buy-sell-wait))
3. *How do you approach the balloons?* Strong answer: last instead of first, independent halves, width outside, O(n³). ([A piece from i to j](#a-piece-from-i-to-j))
4. *What does the travelling salesman cost with DP?* Strong answer: 2ⁿ · n², why the order does not matter; limits, approximations. ([Worked example](#worked-example))
5. *How do you find the state for an unknown problem?* Strong answer: the shortest note for a colleague who goes on; what does the rest depend on? ([Mental model](#mental-model))

## Cheat sheet

| Kind | Pattern |
| --- | --- |
| Growing sequence | `ends`, `bisect_left`, replace or append |
| Does not fall | `bisect_right` |
| Situations | One variable each, all at the same time |
| Impossible at the beginning | `-inf` |
| Piece i to j | Width outside, `max over k`, ask for the last step |
| Tree | `return without, with_me` |
| Set as bits | `1 << k`, `done & bit`, `done \| bit` |
| Limits | n ≤ 20: sets. n ≤ 500: n³. n ≤ 5,000: n². more: n log n |

## Primary sources

- [Python: `bisect`](https://docs.python.org/3/library/bisect.html)
- [PostgreSQL: genetic query optimizer](https://www.postgresql.org/docs/current/geqo.html)
- [Google OR-Tools: routing](https://developers.google.com/optimization/routing)

```next
Trying, being greedy, remembering: you have all three ways of making decisions, and you know when to use which.
"You have written the 548 as if it were nothing," says the guest. "Do you really know what is inside it?" She writes a list of numbers on the napkin. Every one stands there twice, only one is alone. "Find it. Without a dictionary, without sorting, with a single variable." Lena looks at the light switch by the door, and presses it twice.
/programming/dsa/38-bits/ | Bits
```
