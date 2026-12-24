---
title: Dynamic programming
description: From a slow recursion to a small table, in four steps that always stay the same. Coins, loot, the best piece, codes and words.
sidebar:
  label: Dynamic programming
  order: 34
---

*Tested with Python 3.14.6. Time: about 135 minutes with the lab.*

```story
"Seven boxes," says Lena, "for the amounts 0 to 6. In each one, I write how few coins are enough."
0 needs none. 1 needs one coin. For 2, she looks one back. For 3 and 4, a single coin is enough. For 6, she looks back by 1, 3 and 4: the boxes say 2, 1 and 2. The smallest is 1. "Plus one is two. Three and three."
"And who told you that this is called dynamic programming, and is the most feared question of all?"
"Nobody," says Lena. "I only did not want to calculate anything twice."
```

```guess
? How do you usually get to a solution with dynamic programming?
- You must recognise the right table at once
+ You write a slow recursion that tries everything, and then remember its answers
- You learn 50 formulas by heart
! The table is only the last step. Whoever begins with it, gets stuck. Whoever begins with "what is my last decision?" arrives nearly always.
```

## The basics first

### Do not calculate anything twice

You know the stairs from [lesson 4](/programming/dsa/04-recursion/#one-call-becomes-two): with steps of 1 or 2, how many ways lead to step n? `ways(n) = ways(n - 1) + ways(n - 2)`. The simple recursion is slow, since it calculates the same thing again and again. With a memory it is quick:

```python
from functools import cache

calls = 0

def slow(n):
    global calls
    calls += 1
    return 1 if n <= 1 else slow(n - 1) + slow(n - 2)

@cache
def quick(n):
    return 1 if n <= 1 else quick(n - 1) + quick(n - 2)

print(slow(25), "with", calls, "calls")
print(quick(25), "with", quick.cache_info().misses, "calculations")
```

```text
121393 with 242785 calls
121393 with 26 calculations
```

`@cache` above a function remembers for each argument what came out. `misses` counts how often it really had to calculate.

That is already **dynamic programming** (DP): **a recursion in which the same questions come again and again, and each is answered only once.** The name has no deeper meaning. Its inventor, Richard Bellman, chose it in the 1950s because it sounded good to the people who paid.

In interviews, the two conditions have names. **Overlapping subproblems:** the same smaller questions come again. (In merge sort they do not: its two halves are always different, so a memory would never be used.) **Optimal substructure:** the best answer for the whole is made of the best answers for its smaller parts. If the cheapest way to pay 6 ends with the coin 3, then what was paid before it was the cheapest way to pay 3.

### From the recursion to the table

You can also go the other way round: begin with the smallest, and fill a table until you are at n.

```algo
title Ways up the stairs
array 1 1 _ _ _ _
step Step 0 and step 1: one way each. | mark green 0,1
step Step 2: from step 1 or from step 0. 1 + 1. | set 2=2 | mark blue 0,1; green 2
step Step 3: from 2 or from 1. 2 + 1. | set 3=3 | mark blue 1,2; green 3
step Step 4: 3 + 2. | set 4=5 | mark blue 2,3; green 4
step Step 5: 5 + 3. | set 5=8 | mark blue 3,4; green 5 | note only the last two boxes are ever needed
```

| | With a memory ("top down") | With a table ("bottom up") |
| --- | --- | --- |
| How it looks | Recursion plus `@cache` | Loop plus list |
| Advantage | Just write down the idea, calculates only what is needed | No depth limit, quicker, memory can be saved |
| Disadvantage | Python stops at a depth of about 1,000 | You must find the right order |

### The four steps

For each DP problem, answer these four questions, in this order:

1. **State:** which question do I ask? One sentence: "`f(i)` is the ... for ...". This is the most important step.
2. **Decision:** what could my **last** (or first) step have been? Try all possibilities: `f(i) = min / max / sum of ...`
3. **Beginning:** for which smallest questions do I know the answer without calculating?
4. **Answer and order:** which state is wanted, and in which order must I calculate?

:::tip[First visit?]
Work through the coins with paper and pencil. Always write the slow recursion first, and then `@cache`. The table comes when the recursion feels natural. The other problems on this page are only variations.
:::

## Why this matters

You compare two versions of a file, and `git diff` shows as few changed lines as possible. You write "pyhton", and the program asks "Did you mean python?". A planning tool distributes jobs so that a budget is used as well as possible. A network calculates the cheapest ways (Bellman-Ford from lesson 29 is DP: "the best way with at most k edges").

And in interviews, DP is the topic people are most afraid of. The reason is usually that they have only ever seen finished tables. Here you see where they come from.

## Objectives

After this page you can:

- recognise whether a problem has states that come again
- answer the four questions, and write the recursion from them
- turn a recursion into a table, and the table into a few variables
- solve coins, loot, the best piece, codes and words
- not only find the best value, but also the way to it
- say what it costs: number of states times work per state

## Prerequisites

- [Recursion](/programming/dsa/04-recursion/)
- [Backtracking](/programming/dsa/32-backtracking/): trying everything
- [Greedy algorithms](/programming/dsa/33-greedy/): when it is easier

## Mental model

```mermaid
flowchart LR
  A["last decision?"] --> B["slow recursion"]
  B --> C["remember: @cache"]
  C --> D["table, if needed"]
  D --> E["a few variables, if possible"]
```

A colleague calls you all the time with questions. The third time you get the same question, you write the answer on a slip of paper. In the end, you look at the paper, and not into the problem.

**How you recognise it:** "the most / the fewest / the longest", "in how many ways", "is it possible to", and at each point there is a choice that influences the later ones. n is often up to a few thousand.

| Trying all | Greedy | DP |
| --- | --- | --- |
| All ways are wanted | One step is provably the best | All decisions must be compared, but the same remainder comes again |
| 2ⁿ | n log n | States times decisions |

**The most important test:** does the rest of the problem depend only on a **few numbers** (which place am I at, how much money is left), and not on the whole way there? Then there are few states.

## In depth

### Coins

> Coins 1, 3, 4, as many of each as you like. How few are needed for 6? (On LeetCode: 322, Coin Change. Medium.)

1. **State:** `f(a)` is the smallest number of coins for the amount a.
2. **Decision:** which coin was the last one? If it was c, then before it, I had the amount `a - c`, paid as well as possible. So `f(a) = 1 + min(f(a - c))` over all coins c.
3. **Beginning:** `f(0) = 0`. Negative amounts are impossible: infinite.
4. **Answer:** `f(amount)`, from small to large.

As a recursion, the sentence is written down almost word for word:

```python
from functools import cache

def coins_recursive(coins, amount):
    @cache
    def f(a):
        if a == 0:
            return 0
        return 1 + min((f(a - c) for c in coins if c <= a), default=float("inf"))
    best = f(amount)
    return best if best < float("inf") else -1

print(coins_recursive([1, 3, 4], 6), coins_recursive([2], 3))
```

```text
2 -1
```

`min(..., default=...)` gives the default if there is nothing to choose from. Now as a table:

```algo
title Coins 1, 3, 4: how few for each amount?
array 0 _ _ _ _ _ _
step The amount 0 needs no coin. | mark green 0
step 1: only the coin 1 fits. Look one back: 0. Plus one. | set 1=1 | mark blue 0; green 1
step 2: only the coin 1 fits. Look one back: 1. Plus one. | set 2=2 | mark blue 1; green 2
step 3: coin 1 leads to box 2 (2), coin 3 to box 0 (0). Take the smaller one. | set 3=1 | mark blue 0,2; green 3
step 4: coins 1, 3, 4 lead to boxes 3, 1, 0. The smallest is 0. | set 4=1 | mark blue 0,1,3; green 4
step 5: boxes 4, 2, 1 say 1, 2, 1. | set 5=2 | mark blue 1,2,4; green 5
step 6: boxes 5, 3, 2 say 2, 1, 2. The smallest is 1: with the coin 3. | set 6=2 | mark blue 2,3,5; green 6 | note greedy needed 3 coins
```

```python title="fewest_coins.py"
def fewest_coins(coins, amount):
    impossible = amount + 1                  # more than there can ever be
    few = [0] + [impossible] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a:
                few[a] = min(few[a], few[a - c] + 1)
    return few[amount] if few[amount] < impossible else -1

print(fewest_coins([1, 3, 4], 6), fewest_coins([3, 5], 9), fewest_coins([2], 3))
```

```text
2 3 -1
```

**Cost:** number of states times decisions: O(amount · coins).

### Loot: take it or leave it

> In a street, each house has something valuable. If two neighbouring houses are robbed in the same night, the alarm goes off. What is the most you can get? `[2, 7, 9, 3, 1]` gives 12 (2 + 9 + 1). (On LeetCode: 198, House Robber. Medium.)

1. **State:** `f(i)` is the best result from the first i houses.
2. **Decision** at the last house: **leave it**, then `f(i - 1)`. Or **take it**, then the one before is forbidden: `f(i - 2) + value`. The larger one counts.
3. **Beginning:** no house: 0.
4. **Answer:** `f(n)`, from left to right.

Only the last two results are ever needed, so two variables are enough:

```algo
title The best result from the first houses
grid _ 2 7 9 3 1 / 0 _ _ _ _ _
cols 0 1 2 3 4 5
names value best
step No house: 0. One house: take it, 2. | set 1:1=2 | mark blue 1:0; green 1:1
step House 2: leave it (2), or take it: 0 + 7. | set 1:2=7 | mark blue 1:0,0:2; orange 1:1; green 1:2
step House 3: leave it (7), or take it: 2 + 9 = 11. | set 1:3=11 | mark blue 1:1,0:3; orange 1:2; green 1:3
step House 4: leave it (11), or take it: 7 + 3 = 10. Leave it. | set 1:4=11 | mark blue 1:2,0:4; orange 1:3; green 1:4
step House 5: leave it (11), or take it: 11 + 1 = 12. | set 1:5=12 | mark blue 1:3,0:5; orange 1:4; green 1:5 | note 12
```

```python title="best_loot.py"
def best_loot(values):
    before, now = 0, 0                 # f(i - 2), f(i - 1)
    for value in values:
        before, now = now, max(now, before + value)
    return now

print(best_loot([2, 7, 9, 3, 1]), best_loot([2, 1, 1, 2]))
```

```text
12 4
```

Follow it for `[2, 7, 9, 3, 1]`: `now` becomes 2, 7, 11, 11, 12. Never write these two variables down first. They are the result of steps 1 to 4, and not the way to them.

### The best piece

> Which piece without gaps has the largest sum? `[-2, 1, -3, 4, -1, 2, 1, -5, 4]` gives 6: `[4, -1, 2, 1]`. (On LeetCode: 53, Maximum Subarray. Medium.)

The state "best piece among the first i numbers" does not help: if I do not know where the piece ends, I do not know whether the next number can be added. The trick, which you will need again and again: **the piece must end exactly here.**

1. **State:** `f(i)` is the best sum of a piece that **ends at place i**.
2. **Decision:** add my number to the piece before me, or begin anew: `f(i) = max(f(i-1) + x, x)`.
3. **Beginning:** the first number.
4. **Answer:** the largest of **all** f(i), since the best piece may end anywhere.

```algo
title Add it, or begin anew?
grid -2 1 -3 4 -1 2 1 / _ _ _ _ _ _ _
names number ends_here
step The first number: the piece that ends here is only the -2. | set 1:0=-2 | mark blue 1:0
step The 1: -2 + 1 = -1, or begin anew with 1. The -2 only does harm. Throw it away. | set 1:1=1 | mark red 1:0; green 1:1
step The -3: 1 - 3 = -2, or -3 alone. Better go on. | set 1:2=-2 | mark blue 1:1,1:2
step The 4: -2 + 4 = 2, or 4 alone. Begin anew. | set 1:3=4 | mark red 1:2; green 1:3
step Now it goes on: 3, 5, 6. What came before is always positive, so it always helps. | set 1:4=3 1:5=5 1:6=6 | mark green 1:3-1:6 | note best = 6
```

```python title="best_piece.py"
def best_piece(nums):
    ends_here = best = nums[0]
    for x in nums[1:]:
        ends_here = max(ends_here + x, x)
        best = max(best, ends_here)
    return best

print(best_piece([-2, 1, -3, 4, -1, 2, 1, -5, 4]), best_piece([-3, -1, -2]))
```

```text
6 -1
```

This is Kadane's algorithm. In plain words: if what I carry with me is negative, I throw it away. (By the way: "best share profit" from lesson 3 is this problem, with the daily changes.)

(In a **table** with numbers, the best rectangle is the same problem after one trick: fix the top and the bottom row, and press everything between them into one row of sums. Then run this program on it. You saw the pressing in [lesson 10](/programming/dsa/10-prefix-sums/).)

### Read the code

> A = 1, B = 2, up to Z = 26. In how many ways can "226" be read? BZ, VF, BBF: 3. (On LeetCode: 91, Decode Ways. Medium.)

1. **State:** `f(i)`: number of ways to read the first i digits.
2. **Decision:** the last letter consisted of **one** digit (1 to 9), then `f(i - 1)`. Or of **two** (10 to 26), then `f(i - 2)`. Both ways are different, so **add** them.
3. **Beginning:** `f(0) = 1`: nothing can be read in exactly one way.
4. **Answer:** `f(n)`.

```python title="decode_ways.py"
def decode_ways(digits):
    before, now = 0, 1
    for i, d in enumerate(digits):
        ways = 0
        if d != "0":
            ways += now
        if i > 0 and 10 <= int(digits[i - 1] + d) <= 26:
            ways += before
        before, now = now, ways
    return now

print(decode_ways("226"), decode_ways("06"), decode_ways("2101"))
```

```text
3 0 1
```

It is the stairs, with a rule about which steps are allowed. Zeros are the trap: 0 alone is no letter, and 06 neither.

**Largest/smallest:** max or min of the decisions. **Number of ways:** sum. **Is it possible:** `any`. The rest stays the same.

### How many trees?

> How many different search trees are there with the keys 1 to n? For n = 3: 5. (On LeetCode: 96, Unique Binary Search Trees. Medium.)

What is the **last** decision? (Or here: the first.) Which key is the root. If it is key r, then r - 1 keys must go to the left, and n - r to the right. Which keys exactly does not matter, only **how many**. Each left tree can be combined with each right one, so multiply. The roots exclude each other, so add:

```python title="how_many_trees.py"
def how_many_trees(n):
    trees = [1] + [0] * n                  # the empty tree: one way
    for size in range(1, n + 1):
        for left in range(size):
            trees[size] += trees[left] * trees[size - 1 - left]
    return trees[n]

print([how_many_trees(n) for n in range(8)])
```

```text
[1, 1, 2, 5, 14, 42, 132, 429]
```

These are the **Catalan numbers**. They always appear when something is split into two independent parts at one place: the number of correct rows with n pairs of brackets, or the ways to cut a polygon into triangles. If you see 1, 2, 5, 14, 42 in your small examples, you know where you are.

### Cut into groups

> Sorted weights. Divide them into boxes with neighbouring weights, at least `m` in each. A box costs the difference between its heaviest and its lightest. What is the smallest total? `[1, 2, 3, 10, 11, 12, 13]`, m = 3: 2 + 3 = 5.

This is the third large family, beside "take it or leave it" and "the last step": **the last group.** It ends at place i. Where does it begin? At every j that is allowed:

`best[i] = min over j of best[j] + cost(j, i)`

`best[i]` stands for the first i weights, and the last group consists of the places j to i - 1. As a loop in a loop, this is O(n²). It is correct, and often enough.

**When n is large, look at the cost.** Here it is `a[i-1] - a[j]`. One part depends only on i, the other only on j:

`best[i] = a[i-1] + min over j of (best[j] - a[j])`

The minimum in the back no longer has anything to do with i. So nobody must search for it anew each time: carry it along, like the smallest price so far when buying a share. Only one thing is delayed: a group needs at least m weights, so a start j may only take part when i reaches j + m:

```algo
title a = 1 2 3 10 11 12 13, m = 3. best[i] = a[i-1] + smallest (best[j] - a[j])
grid 0 _ _ _ _ _ _ _ / -1 _ _ _ _ _ _ _
cols 0 1 2 3 4 5 6 7
names best best-a
step i = 3: only j = 0 may take part. 3 + (-1) = 2. | mark blue 1:0; green 0:3 | set 0:3=2 1:3=-8 | row smallest: -1
step i = 4 and 5: j = 1 and 2 have no best (too few weights). So 10 - 1 = 9 and 11 - 1 = 10. | mark blue 1:0; green 0:4,0:5 | set 0:4=9 0:5=10 | row smallest: -1
step i = 6: now j = 3 may take part. 2 - 10 = -8 is the new smallest. 12 - 8 = 4. | mark blue 1:3; green 0:6 | set 0:6=4 | row smallest: -8
step i = 7: 13 - 8 = 5. | mark blue 1:3; green 0:7 | set 0:7=5 | row smallest: -8 | note 5, in one walk
```

```python title="cheapest_boxes.py"
def cheapest_boxes(a, m):
    n, inf = len(a), float("inf")
    best = [0] + [inf] * n
    smallest = inf                                    # the smallest best[j] - a[j] so far
    for i in range(m, n + 1):
        j = i - m                                     # this start is allowed from now on
        smallest = min(smallest, best[j] - a[j])
        best[i] = a[i - 1] + smallest
    return best[n]

print(cheapest_boxes([1, 2, 3, 10, 11, 12, 13], 3), cheapest_boxes([1, 5, 9], 1))
```

```text
5 0
```

**The signal:** "divide the list into pieces" and a sum or a maximum over the pieces. First write the simple O(n²) version. Then ask: **can the cost be separated into a part with j and a part with i?** Then one variable is enough. (If j may also be too old, "at most k weights", it is the window minimum from lesson 15.)

### Find the way, too

"Two coins" is good. "Which ones?" is often the real question. There are two ways: remember in a second table **which** decision was the best. Or walk back at the end, and ask at each point where the value comes from:

```python title="which_coins.py"
def which_coins(coins, amount):
    few = [0] + [amount + 1] * amount
    last = [None] * (amount + 1)
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and few[a - c] + 1 < few[a]:
                few[a], last[a] = few[a - c] + 1, c
    if few[amount] > amount:
        return None
    way = []
    while amount:
        way.append(last[amount])
        amount -= last[amount]
    return way

print(which_coins([1, 3, 4], 6), which_coins([1, 3, 4], 11), which_coins([5, 9], 7))
```

```text
[3, 3] [3, 4, 4] None
```

This is the same trick as in the shortest paths: remember where you came from ("Print the way" in lesson 26).

**And if the smallest solution in dictionary order is wanted?** Then turn the table round. First calculate for each state, from the end: "can the rest be done from here?" After that, walk forwards, and at each step take the smallest choice from which the rest is still possible. You never have to go back, because the table has already looked ahead.

## Worked example

**Problem: Cut into words.** Can `"catsandog"` be cut completely into words from `["cats", "dog", "sand", "and", "cat"]`? (On LeetCode: 139, Word Break. Medium.)

1. **By hand:** cat + sand + og: no. cats + and + og: no. So False. Both times, the same remainder "og" was left. **States that come again!**
2. **State:** `f(i)`: can the first i letters be cut completely?
3. **Decision:** which word was the last one? It must fit at the end, and what is before it must be possible: `f(i) = any(f(i - len(w)) and text[i - len(w):i] == w)`.
4. **Beginning:** `f(0) = True`. **Answer:** `f(n)`.

```python title="can_split.py"
def can_split(text, words):
    possible = [True] + [False] * len(text)
    for i in range(1, len(text) + 1):
        for w in words:
            if len(w) <= i and possible[i - len(w)] and text.startswith(w, i - len(w)):
                possible[i] = True
                break
    return possible[-1]

print(can_split("milktea", ["milk", "tea"]), can_split("catsandog", ["cats", "dog", "sand", "and", "cat"]))
```

```text
True False
```

`text.startswith(w, k)` checks whether the word stands exactly from place k on.

5. **Cost:** n states, each with all words: O(n · words · length of a word). Trying everything: 2ⁿ for a text such as "aaaa...ab".

And if **all** ways to cut it are wanted (LeetCode 140)? Then backtracking, because the number of answers itself can be huge. DP still helps: it says early where it is not worth going on.

## For the second visit

### Groups that cost their largest value

> Parcels in a fixed order. A van takes neighbouring parcels with a total weight of at most `limit`. Its price is the weight of its **heaviest** parcel. How cheap can all vans together be? `[4, 1, 5, 2]`, limit 7: `[4, 1]` and `[5, 2]` cost 4 + 5 = 9. (`[4]`, `[1, 5]`, `[2]` would cost 11.)

The cost "the largest from j to i - 1" cannot be separated into a part with j and a part with i. But it can be carried along, if the last group grows **backwards**, parcel by parcel:

```python title="cheapest_vans.py"
def cheapest_vans(weights, limit):
    best = [0]
    for i in range(1, len(weights) + 1):
        total = heaviest = 0
        cheapest = float("inf")
        for j in range(i - 1, -1, -1):                       # the last van begins with parcel j
            total += weights[j]
            if total > limit:
                break
            heaviest = max(heaviest, weights[j])
            cheapest = min(cheapest, best[j] + heaviest)
        best.append(cheapest)
    return best[-1]

print(cheapest_vans([4, 1, 5, 2], 7), cheapest_vans([2, 2, 2, 8, 1, 8, 2, 1], 17))
```

```text
9 12
```

For a few thousand parcels, this is enough. For 100,000, one more observation helps: `best` never falls. So among all beginnings j with the **same** heaviest parcel, only the first one is interesting. These beginnings are exactly the entries of a falling stack ([lesson 14](/programming/dsa/14-monotonic-stack/)), and each entry can keep its value `best[j] + heaviest` in a heap.

### Two names you may hear

You only need to know what these are for.

- **The best j only ever moves to the right.** In some problems with k groups, the best beginning of the last group never moves to the left when i grows. Then solve the **middle** i first. Its best j is a border for both halves: everything on the left only looks at beginnings up to it, everything on the right only from it on. This is called *divide and conquer optimisation*: O(k · n log n) in place of O(k · n²).
- **The cost multiplies something from j with something from i:** `best[i] = min over j of best[j] + b[j] * x[i]`. For each j, this is a **straight line**, with the slope b[j] and the height best[j]. Wanted is the lowest line at the place x[i]. Structures for this are called *convex hull trick* and *Li Chao tree*: O(n log n).

### The best piece may be changed, or lie in a ring

**If one piece may be changed,** look only at the change. "You may triple the numbers of one piece. How large can the total get?" Tripling x adds 2x. So run `best_piece` on the list of the changes `2x`, and add the result to the old total (or leave everything as it is, if the result is negative). The **smallest** piece is the same program with `min` in place of `max`.

**If the list is a ring** (LeetCode 918), the best piece may go over the end and continue at the front. Then what it **leaves out** is one normal piece in the middle, and this one must be as small as possible:

```algo
title [5, -3, 5] as a ring
grid 5 -3 5
step Without the ring, all three together are best: 5 - 3 + 5 = 7. | mark blue 0:0-0:2
step Over the end: the last 5 and the first 5. Left out is the piece -3. | mark green 0:0,0:2; red 0:1
step Total 7, minus the smallest piece -3: 7 - (-3) = 10. | mark green 0:0,0:2 | note 10
```

```python title="best_ring.py"
from solutions.best_piece import best_piece

def best_ring(nums):
    normal = best_piece(nums)
    if normal < 0:
        return normal                                  # all are negative: at least one must stay
    smallest = -best_piece([-x for x in nums])         # the smallest piece: turn all the signs
    return max(normal, sum(nums) - smallest)

print(best_ring([5, -3, 5]), best_ring([1, -2, 3, -2]), best_ring([-3, -1, -2]))
```

```text
10 3 -1
```

The trap is the list with only negative numbers: "total minus the smallest piece" would be 0, and this is the empty piece.

### Exactly k groups

need one more number in the state. "Split the list into exactly k pieces so that the largest sum is as small as possible": `best[g][i] = min over j of max(best[g - 1][j], sum of the places j to i - 1)`. That is O(k · n²). [Searching for the answer](/programming/dsa/17-search-the-answer/) is quicker for this, but only because filling greedily is right there. With negative numbers, or if the pieces are judged in another way (for example, the **sum** of all their costs), it no longer is. Then the table remains.

## Demo lab

1. Solve all five problems with the judge.
2. For each, write the recursion with `@cache` first, without looking at the table on this page.
3. Take `@cache` away from the coins, and count the calls for the amount 25. Compare them with the number of states.

<details>
<summary>What you should see in step 3</summary>

```python title="count_states.py"
def calls(coins, a):
    return 1 + sum(calls(coins, a - c) for c in coins if c <= a)

for amount in (10, 20, 25):
    print("amount", amount, " calls:", calls([1, 3, 4], amount), " states:", amount + 1)
```

```text
amount 10  calls: 168  states: 11
amount 20  calls: 20736  states: 21
amount 25  calls: 229970  states: 26
```

</details>

## Exercises

**Recall**

1. What are the four questions?
2. What is the difference between top down and bottom up?
3. How do you estimate the cost of a DP solution?

**Apply**

4. **Medium: Loot in a circle.** The houses stand in a circle, so the first and the last are neighbours too. Use `best_loot` twice. (On LeetCode: 213)
5. **Easy: Expensive stairs.** Each step costs something: `cost[i]`. You go 1 or 2 steps up, and may begin at step 0 or 1. How cheaply do you get to the top, behind the last step? (On LeetCode: 746)
6. **Medium:** The largest **product** of a piece without gaps. Why is it not enough to remember the largest value? (On LeetCode: 152)

**Troubleshoot**

7. `best_piece([-3, -1, -2])` returns 0 in a colleague's version. What is wrong at the beginning?
8. A recursion with `@cache` stops for n = 5000 with `RecursionError`. Name two ways out.
9. `@cache` on `f(way)` with a list as argument gives `TypeError: unhashable type: 'list'`. The colleague makes a tuple of it, and now it runs, but is as slow as without a cache. Why?

**Design**

10. For the stairs, you want the number of ways for n = 10¹⁸. O(n) is too slow. Is there something faster?
11. You buy and sell a share as often as you like, but after a sale, you must wait for one day. Which states do you need? (LeetCode 309)
12. In a graph without cycles, you look for the longest way (critical path, lesson 28). Why is this DP, and what is the "table"?

<details>
<summary>Solutions</summary>

1. State, decision, beginning, answer and order.
2. From the large question down with a memory, or from the smallest one up with a table.
3. Number of states times the work per state.
4. The first and the last cannot both be taken. So: the best without the first, or without the last.

   ```python title="loot_circle.py"
   from solutions.best_loot import best_loot

   def loot_circle(values):
       if len(values) == 1:
           return values[0]
       return max(best_loot(values[1:]), best_loot(values[:-1]))

   print(loot_circle([2, 3, 2]), loot_circle([1, 2, 3, 1]))
   ```

   ```text
   3 4
   ```

5. `f(i)`: the cheapest way to stand on step i, with step i paid.

   ```python title="cheap_stairs.py"
   def cheap_stairs(cost):
       before, now = 0, 0
       for c in cost:
           before, now = now, min(before, now) + c
       return min(before, now)

   print(cheap_stairs([10, 15, 20]), cheap_stairs([1, 100, 1, 1, 1, 100, 1, 1, 100, 1]))
   ```

   ```text
   15 6
   ```

6. A negative number turns the smallest into the largest: `-6 * -2 = 12`. So remember both, the largest and the smallest product that ends here.
7. It begins with 0, which means "take nothing". But at least one number is required. Begin with the first number.
8. Write it as a table. Or call `f(300)`, `f(600)`, `f(900)` and so on first, so that the memory is already filled, and no single call goes deep. Raising the limit with `sys.setrecursionlimit` works only up to a point.
9. The state is the whole way, and this never comes twice. Ask yourself what the rest really depends on: probably only on the place and a sum.
10. Yes, if only a remainder is wanted, for example modulo 1,000,000,007. (The full number would have about 2 · 10¹⁷ digits.) One step makes `(now + before, now)` from the pair `(now, before)`. Write the step as a small table, a 2 × 2 **matrix**. The first row `1 1` says "one times now plus one times before". The second row `1 0` says "only now".

    **Two steps, one after the other, are again such a table.** Calculate it with "row times column": the cell in row r and column c is row r of the one table times column c of the other, number by number, added up.

    ```text
    1 1     1 1     1*1 + 1*1   1*1 + 1*0     2 1
    1 0  x  1 0  =  1*1 + 0*1   1*1 + 0*0  =  1 1
    ```

    Read it: after two steps, `now` is 2 times the old `now` plus 1 time the old `before`. Check it by hand with (now, before) = (3, 2): one step gives (5, 3), two steps give (8, 5). And 2 · 3 + 2 = 8, 3 + 2 = 5.

    From the table for two steps comes the one for 4, then for 8, 16 and so on. Put n together from these, as in `power` from lesson 4: about 60 rounds for 10¹⁸.

    ```python title="far_stairs.py"
    P = 1_000_000_007

    def after(a, b):
        """First the step b, then the step a: row of a times column of b."""
        return [[(a[r][0] * b[0][c] + a[r][1] * b[1][c]) % P for c in (0, 1)] for r in (0, 1)]

    def climb_ways_far(n):
        result = [[1, 0], [0, 1]]               # "change nothing"
        step = [[1, 1], [1, 0]]                 # one step
        while n:
            if n % 2:
                result = after(result, step)
            step = after(step, step)            # twice as many steps at once
            n //= 2
        return result[0][0]

    print([climb_ways_far(n) for n in range(8)])
    print(climb_ways_far(10**18))
    ```

    ```text
    [1, 1, 2, 3, 5, 8, 13, 21]
    680057396
    ```

    Why `result[0][0]`? We begin at step 0 with now = 1 (one way to stand there) and before = 0. The new `now` is `result[0][0] * 1 + result[0][1] * 0`, so only the first number is left.

    This works for every state with a few numbers in which each new number is a fixed sum of the old ones. If the next value depends on the last k values, the table is k × k, and the cost is O(k³ · log n). The simple loop costs O(k · n). So it only pays off for very large n and small k.

11. Three states per day: I **have** a share, I have **just sold**, I am **free**. For each one, write from which it can come. This is DP with a state machine (lesson 37).
12. `f(node)` = own time + the largest f of its predecessors. The order in which you calculate is the topological order. Every DP is a walk through such a graph of states.

</details>

## Break-fix scenario

Time limit: 10 minutes. For the coins 1, 3, 4 and the amount 6, this program returns the correct 2. For the coins `[1, 2, 5]` and 11, it returns 3, correct as well. For the coin `[2]` and the amount 3, it returns 1.

```python title="broken.py"
def fewest_coins(coins, amount):
    few = [0] * (amount + 1)
    for a in range(1, amount + 1):
        options = [few[a - c] + 1 for c in coins if c <= a]
        if options:
            few[a] = min(options)
    return few[amount]
```

Test it with `python3 judge.py fewest_coins broken/34.py`. What does a 0 in the table mean, and what is it supposed to mean?

<details>
<summary>Solution</summary>

The table begins full of zeros. So `few[1]` for the coin 2 stays 0: "1 can be paid with zero coins". But it is **impossible**. The amount 3 then builds upon it.

"Impossible" needs a value of its own that never wins with `min`: infinite, or `amount + 1`. And at the end, it must become -1.

With all coins that contain a 1, the mistake never shows. So always test with something impossible.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do you write down first for a DP problem?
- The table
+ In one sentence, what the state means
- The loop

? "In how many ways" means: how do you combine the decisions?
- With max
- With min
+ By adding them

? Coins 1, 4, 5 and the amount 8. How few coins? Type the number.
= 2

? `best_loot([5, 1, 1, 5])`? Type the number.
= 10

? `best_piece([3, -5, 4, 1])`? Type the number.
= 5

? The state of the best piece is "ends exactly at i". What is the answer then?
- The last value
+ The largest of all values
- The sum of all values

? `decode_ways("111")`? Type the number.
= 3

? 1,000 states with 50 decisions each. About how many steps?
- 1,050
+ 50,000
- 2 to the power of 1,000

? What is the cost of `@cache`?
+ Memory for each state
- Nothing
- It sorts the arguments

? Why does greedy fail with the coins, and DP does not?
- DP is quicker
+ DP compares all last coins instead of trusting one
- DP uses larger numbers
```

## Common mistakes

- **Beginning with the table** instead of a sentence.
- **0 instead of "impossible".**
- **A state that contains the whole way.** Then nothing ever comes again.
- **Returning the last value**, although the largest of all is wanted (best piece).
- **Off by one:** the table has n + 1 boxes, box i means "the first i".

## In production

- **`functools.cache` never forgets.** In a server that runs for months, use `lru_cache(maxsize=...)`.
- **It is only allowed for functions without side effects** whose result depends on nothing but the arguments.
- **Build systems** are the same idea: a result with the same inputs is not built again.
- **Databases:** the planner finds the best order for joining tables with DP (PostgreSQL does it up to about a dozen tables, and then changes to a greedy or random method).

## The same idea in other languages

- **[Go](/programming/go/06-maps/):** no `@cache`. A `map[int]int`, or directly the table as a slice.
- **[Rust](/programming/rust/16-collections/):** `vec![0; n + 1]`. A memory in a recursion must be handed on as `&mut`.
- **Python:** more about `@` above a function in [Decorators](/programming/python/15-decorators/).

## Oral questions

1. *What is dynamic programming?* Strong answer: recursion with overlapping questions, each answered once; top down or bottom up. ([Do not calculate anything twice](#do-not-calculate-anything-twice))
2. *How do you approach a new problem?* Strong answer: state, last decision, beginning, order; explain with coins. ([The four steps](#the-four-steps))
3. *Explain Kadane's algorithm.* Strong answer: ends here, continue or begin anew, the maximum of all; negative numbers. ([The best piece](#the-best-piece))
4. *What does it cost?* Strong answer: states times decisions; memory, and how to reduce it. ([Loot](#loot-take-it-or-leave-it))
5. *DP or greedy or backtracking?* Strong answer: proof, repeated remainder, all ways wanted. ([Mental model](#mental-model))

## Cheat sheet

| Problem | State | Decision |
| --- | --- | --- |
| Stairs | Ways to step i | `f(i-1) + f(i-2)` |
| Coins | Fewest for amount a | `min(f(a-c)) + 1` |
| Loot | Best from the first i | `max(f(i-1), f(i-2) + v)` |
| Best piece | Best sum that ends at i | `max(f(i-1) + x, x)` |
| Code | Ways for the first i digits | one digit + two digits |
| Words | First i possible? | `any(f(i-len(w)) and fits)` |
| Impossible | `inf` for min, `-inf` for max, `False` | never 0 |
| Tool | `@functools.cache` | arguments must be hashable |

## Primary sources

- [Python: `functools.cache`](https://docs.python.org/3/library/functools.html#functools.cache)
- [MIT 6.006: dynamic programming](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/), four lectures with videos
- [cp-algorithms: introduction to dynamic programming](https://cp-algorithms.com/dynamic_programming/intro-to-dp.html)

```next
You can turn a slow idea into a quick one, in four steps, every time.
The guest pushes a napkin with squared paper to Lena. At the top left the café, at the bottom right the station. "How many ways, if you go only right or down?" Lena has already begun to write numbers. "And now," says the guest, and writes two words below each other, "how similar are KITTEN and SITTING?" It turns out to be the same napkin.
/programming/dsa/35-dp-grids-and-texts/ | Dynamic programming in two dimensions
```
