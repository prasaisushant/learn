---
title: Sorting algorithms
description: Insertion sort, merge sort, quicksort, counting sort, radix sort, and what Python really does. How they work, what they cost, and what else they are good for.
sidebar:
  label: Sorting algorithms
  order: 18
---

*Tested with Python 3.14.6. Time: about 115 minutes with the lab.*

```story
Two hundred receipts, not in order. Lena takes one after the other and puts each in the right place of a growing row. After the thirtieth, each new one takes longer, because so many must be pushed aside.
"Give me half of them," says Mira. "And give half of that half to your brother."
Ten minutes later, four small sorted piles lie on the table. Putting them together takes two minutes. "That was not magic," says the guest. "That was only fewer comparisons."
```

```guess
? Two **sorted** piles of 100 receipts each. How many comparisons do you need at most to make one sorted pile?
- About 10,000: each with each
+ 199
- About 700
! You only ever compare the two on top, and one of them leaves. After at most 199 comparisons, all lie in place. Remember this number. The whole of merge sort is built on it.
```

## The basics first

### Insertion sort: the way of your hands

Most people sort playing cards like this. The left part is sorted. Take the next card, push the larger ones to the right, and put it in the gap:

```algo
title Insertion sort
array 5 2 4 1
step One card is always sorted. | mark green 0
step Take the 2. The 5 is larger, so it moves to the right. Put the 2 in the gap. | set 0=2 1=5 | mark green 0,1; blue 0
step Take the 4. The 5 moves. The 2 is smaller, so stop. | set 1=4 2=5 | mark green 0-2; blue 1
step Take the 1. All three move. | set 0=1 1=2 2=4 3=5 | mark green 0-3; blue 0
```

```python title="insertion_sort.py"
def insertion_sort(a):
    for i in range(1, len(a)):
        card = a[i]
        j = i
        while j > 0 and a[j - 1] > card:
            a[j] = a[j - 1]
            j -= 1
        a[j] = card

a = [5, 2, 4, 1, 3]
insertion_sort(a)
print(a)
```

```text
[1, 2, 3, 4, 5]
```

**Cost:** if the order is reversed, each card passes all before it: O(n²). But if the list is **almost sorted**, each card moves only a little: nearly O(n). And there is no overhead. For fewer than about 50 values, nothing is faster. So the great algorithms use it inside, for their small pieces.

(Two relatives with O(n²) are often mentioned. **Selection sort** looks for the smallest one, puts it in front, and repeats. **Bubble sort** swaps neighbours until nothing changes. Know the names. Nobody uses them.)

### Merge sort: halve, sort, put together

Lena's evening in three lines: cut the pile in half, sort both halves (the same way), and merge them. It is recursion (lesson 04) with the merging from lesson 08:

```algo
title Merge sort, from bottom to top
grid 5 2 4 1 / _ _ _ _ / _ _ _ _
names input pairs all
step Halve until each part has one card. One card is sorted. | mark blue 0:0-0:3
step Merge 5 and 2: the smaller one first. | set 1:0=2 1:1=5 | mark green 1:0,1:1
step Merge 4 and 1. | set 1:2=1 1:3=4 | mark green 1:2,1:3
step Merge 2 5 and 1 4. Compare 2 and 1: the 1 leaves. | set 2:0=1 | mark blue 1:0,1:2; green 2:0
step Compare 2 and 4: the 2 leaves. | set 2:1=2 | mark blue 1:0,1:3; green 2:0,2:1
step Compare 5 and 4: the 4 leaves. The right part is empty, so the rest of the left one follows. | set 2:2=4 2:3=5 | mark blue 1:1,1:3; green 2:0-2:3
```

```python title="merge_sort.py"
def merge_sort(nums):
    if len(nums) <= 1:
        return nums[:]
    middle = len(nums) // 2
    left, right = merge_sort(nums[:middle]), merge_sort(nums[middle:])
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    return result + left[i:] + right[j:]

print(merge_sort([5, 2, 4, 1, 3]))
```

```text
[1, 2, 3, 4, 5]
```

**Cost:** draw the halves as floors of a house. On each floor, all n cards are touched once. How many floors? As often as you can halve n: log n. Together **O(n log n)**, always, for every input. For a million values, this is 20 million steps instead of 500 billion. The price: it needs a second list, O(n) space.

### How large is the difference?

This program takes both functions from the directory `solutions` of the lab. So save it in `labs/programming/dsa`, next to `judge.py`:

```python title="race.py" norun
from random import random
from time import perf_counter
from solutions.insertion_sort import insertion_sort
from solutions.merge_sort import merge_sort

for n in (100, 1_000, 10_000):
    data = [random() for _ in range(n)]
    for name, sort in (("insertion", insertion_sort), ("merge", merge_sort), ("sorted()", sorted)):
        copy = data[:]
        start = perf_counter()
        sort(copy)
        print(f"{n:>6} {name:<10} {(perf_counter() - start) * 1000:9.2f} ms")
```

```text title="Example run"
   100 insertion       0.11 ms
   100 merge           0.11 ms
   100 sorted()        0.01 ms
  1000 insertion      12.29 ms
  1000 merge           1.12 ms
  1000 sorted()        0.13 ms
 10000 insertion    2032.93 ms
 10000 merge          25.03 ms
 10000 sorted()        1.64 ms
```

In real programs, you use `sorted()`. So why learn the others? Because their **ideas** solve other problems: merging, splitting around a value, and counting. And because interviewers ask.

:::tip[First visit?]
Merge sort is the most important one. Understand it fully. Then read the splitting in quicksort, and the table with the comparison. Counting wrong pairs, and all that stands under "For the second visit", can wait.
:::

## Why this matters

A web shop sorted its customers' orders with a quicksort written by the team. It was fast in all tests, with random data. Then somebody clicked on "sort by date", in a list that **was already sorted** by date. The quicksort took the first element as its middle each time. So each step split off exactly one element. 50,000 orders took 1.2 billion steps, and the recursion went 50,000 deep. The process crashed.

The worst case was not a rare accident. It was the most normal input of all. Whoever knows the algorithms asks at once: "What happens with a sorted list? What with only equal values?"

## Objectives

After this page you can:

- write insertion sort, merge sort and quicksort, and explain their cost
- say what "stable" and "in place" mean, and when they matter
- find the k-th largest without sorting everything
- count wrong pairs while merging
- sort without comparing, if the values are small numbers
- explain why comparing can't be faster than n log n
- say what Python's `sorted` does

## Prerequisites

- [Recursion](/programming/dsa/04-recursion/)
- [Two pointers](/programming/dsa/08-two-pointers/): merging, and the three colours

## Mental model

```mermaid
flowchart TB
  P["divide and conquer"] --> M["Merge sort: splitting is trivial, the work is in putting together"]
  P --> Q["Quicksort: the work is in splitting, putting together is trivial"]
```

**Divide and conquer** means: cut the problem into parts of the same kind, solve them, combine the results. Merge sort and quicksort are mirror images of each other. If you remember where the work is, you can write both of them again at any time.

## In depth

### Quicksort: split around one value

Choose any value, the **pivot**. Bring the smaller ones to the left, the larger ones to the right, and the equal ones into the middle. The pivot now has its final place. Then do the same with the left and the right part.

The idea first, with new lists:

```python title="quick_sort_lists.py"
def quick_sort_lists(nums):
    if len(nums) <= 1:
        return nums
    pivot = nums[len(nums) // 2]
    smaller = [x for x in nums if x < pivot]
    equal = [x for x in nums if x == pivot]
    larger = [x for x in nums if x > pivot]
    return quick_sort_lists(smaller) + equal + quick_sort_lists(larger)

print(quick_sort_lists([4, 7, 1, 4, 9, 2]))
```

```text
[1, 2, 4, 4, 7, 9]
```

These are the lines to remember. The real quicksort does the same **in place**, without new lists:

```algo
title Split around 4
array 4 7 1 4 9 2
step Pivot: 4. This is the "three colours" of lesson 08: smaller, equal, larger. The first 4 is equal, so only i goes on. | at low=0 i=1 high=5 | mark green 0
step 7 is larger: swap it with high. The 2 comes to its place. | set 1=2 5=7 | at low=0 i=1 high=4 | mark green 0; red 5
step 2 is smaller: swap it with low. | set 0=2 1=4 | at low=1 i=2 high=4 | mark blue 0; green 1; red 5
step 1 is smaller: swap it with low. | set 1=1 2=4 | at low=2 i=3 high=4 | mark blue 0,1; green 2; red 5
step 4 is equal: go on. 9 is larger: it stays at the end. Now i has passed high. | at low=2 i=4 high=3 | mark blue 0,1; green 2,3; red 4,5
step The green ones are finished for ever. Repeat with the blue and the red ones. Neither part is sorted yet. | mark blue 0,1; green 2,3; red 4,5
```

```python title="quick_sort.py"
from random import randint

def quick_sort(nums):
    def sort(lo, hi):
        while lo < hi:
            pivot = nums[randint(lo, hi)]
            low, i, high = lo, lo, hi
            while i <= high:
                if nums[i] < pivot:
                    nums[low], nums[i] = nums[i], nums[low]
                    low += 1
                    i += 1
                elif nums[i] > pivot:
                    nums[high], nums[i] = nums[i], nums[high]
                    high -= 1
                else:
                    i += 1
            if low - lo < hi - high:          # the smaller part by recursion
                sort(lo, low - 1)
                lo = high + 1
            else:
                sort(high + 1, hi)
                hi = low - 1

    sort(0, len(nums) - 1)

a = [4, 7, 1, 4, 9, 2]
quick_sort(a)
print(a)
```

```text
[1, 2, 4, 4, 7, 9]
```

**Cost:** if the pivot lies roughly in the middle, there are about log n floors, as in merge sort: O(n log n). If it is always the smallest or the largest one, there are n floors: O(n²). Three details protect you:

1. **A random pivot.** Then no particular input is bad, not even a sorted one.
2. **Equal values in the middle.** If all equal values go to the **same** side, a list of only equal values is O(n²). (There is also a split with two fingers from both ends, by Hoare, that stops at equal values and swaps them. It distributes them to both sides and stays at O(n log n).)
3. **Recursion only for the smaller part**, a loop for the larger one. So the depth is at most log n.

**Why is it n log n on average?** Look at two values, for example the 10th and the 15th smallest. They are compared only if one of them becomes the pivot before any value between them does. (If one between them comes first, it separates the two for ever.) These are 6 candidates, and 2 of them lead to a comparison: a chance of 2/6. Neighbours are always compared, distant ones rarely. Added up over all pairs, this gives about 2 · n · ln n (ln is the natural logarithm).

It needs no second list: it sorts **in place**. And it walks through memory in a straight line, which processors like. So in many languages, the built-in sort for numbers is a relative of quicksort.

### The k-th largest

> Find the k-th largest number. Do not sort everything. (On LeetCode: 215, Kth Largest Element in an Array. Medium.)

After one split, you know how many are larger than the pivot. So you know in which part the wanted one lies. The other part can be thrown away! This is called **quickselect**:

```python title="kth_largest.py"
from random import choice

def kth_largest(nums, k):
    while True:
        pivot = choice(nums)
        larger = [x for x in nums if x > pivot]
        equal = nums.count(pivot)
        if k <= len(larger):
            nums = larger
        elif k <= len(larger) + equal:
            return pivot
        else:
            k -= len(larger) + equal
            nums = [x for x in nums if x < pivot]

print(kth_largest([3, 2, 1, 5, 6, 4], 2))
```

```text
5
```

**Cost:** n, then about a half, then a quarter: n + n/2 + n/4 + ... is less than 2n. So **O(n) on average**. In the worst case O(n²), but with a random pivot this practically never happens.

If k is small, or the values come one by one, a heap is better: O(n log k), lesson 23. In an interview, name both.

**Without luck:** can quickselect be O(n) in the worst case, too? Yes, with a carefully chosen pivot. Make groups of five, and take the median of each group. Of these medians, take the median again, with the same method. This "median of medians" is the pivot:

```algo
title 25 values in groups of five, each group sorted from top to bottom, the groups sorted by their median
grid 1 2 4 6 3 / 5 7 8 9 11 / 10 12 13 14 17 / 20 15 16 18 19 / 25 21 22 24 23
names _ _ medians _ _
step The medians are in the middle row. The median of these is 13: the pivot. | mark blue 2:0-2:4; orange 2:2
step The groups on the left have a smaller median. So everything from there upwards is smaller than 13 for sure. | mark orange 2:2; green 0:0-0:2,1:0-1:2,2:0-2:1
step In the same way, everything at the bottom right is larger for sure. | mark orange 2:2; green 2:3-2:4,3:2-3:4,4:2-4:4 | note about 3/10 on each side
```

Half of the groups have a median that is not larger than the pivot. In each of them, 3 of 5 values are not larger. 1/2 · 3/5 = 3/10. So at least about 3/10 are certainly thrown out in each round, and at most 7/10 are left.

What does it cost? The work for n values consists of n steps for making groups and splitting, plus the work for n/5 medians, plus the work for at most 7n/10 remaining values. The two smaller tasks together have only 2/10 + 7/10 = 9/10 of the size. So the work per level falls: n, then 9/10 of it, then 81/100, and so on. The sum of all this is at most 10n, so O(n). In practice, a random pivot is quicker. But it is a good answer to "and in the worst case?"

### Counting wrong pairs

> How many pairs stand in the wrong order? `[2, 4, 1, 3]` has 3: (2,1), (4,1), (4,3). (On LeetCode in similar form: 315, Count of Smaller Numbers After Self, and 493. Hard.)

Each with each is O(n²). But while **merging**, you get the numbers as a gift. If the right one leaves first, it is smaller than **all that are still waiting on the left**. These are all wrong pairs with it, counted in one step:

```python title="wrong_pairs.py"
def wrong_pairs(nums):
    def sort(a):
        if len(a) <= 1:
            return a, 0
        middle = len(a) // 2
        left, wrong_left = sort(a[:middle])
        right, wrong_right = sort(a[middle:])
        count = wrong_left + wrong_right
        result = []
        i = j = 0
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                result.append(left[i])
                i += 1
            else:
                count += len(left) - i
                result.append(right[j])
                j += 1
        return result + left[i:] + right[j:], count

    return sort(nums)[1]

print(wrong_pairs([2, 4, 1, 3]))
```

```text
3
```

This number says how unsorted a list is, and how many steps insertion sort needs. It also compares two rankings: "how differently do two people order the same ten films?"

**Exchanges of neighbours, or of any two?** The number of wrong pairs is also the smallest number of exchanges, if only **neighbours** may be exchanged: each such exchange repairs exactly one wrong pair. If **any** two places may be exchanged, often fewer are enough: n minus the number of circles, if all values are different ([lesson 5](/programming/dsa/05-arrays/#how-few-exchanges-sort-a-list)). For `[4, 3, 1, 2, 5]`: 5 with neighbours, 3 with any two.

**A trap with a relative.** On LeetCode 493 (Reverse Pairs. Hard.), a pair counts only if the left value is more than **twice** the right one. Then you cannot count while merging, because merging compares by another rule. So walk through both sorted halves twice: first a walk with two fingers only for counting, then the normal merging.

### Can it be faster than n log n?

With comparisons: **no.** Think of a guessing game. Three cards can lie in 6 orders. Each comparison has two answers, and they divide the orders that are still possible into two groups. With bad luck, the larger group is left. So in the **worst case**, a question excludes at most half. 6, 3, 2, 1: you need 3 questions. (With luck it can be quicker. But nobody can promise it.) Ten cards have 3,628,800 orders, that is at least 22 questions. In general, it is about n log n: n cards have n! = 1 · 2 · ... · n orders, and halving a product until 1 is left takes log 1 + log 2 + ... + log n halvings. The larger half of these numbers are each at least log(n/2), so the sum grows like n log n. Nobody can ever find a better algorithm **that compares**.

### Without comparing: counting sort

If the values are small whole numbers, count how often each one occurs, and write them down again:

```python title="counting_sort.py"
def counting_sort(nums, top):
    count = [0] * (top + 1)
    for x in nums:
        count[x] += 1
    result = []
    for value, times in enumerate(count):
        result += [value] * times
    return result

print(counting_sort([3, 1, 0, 3, 2], 3))
```

```text
[0, 1, 2, 3, 3]
```

O(n + top). Great for ages, marks or letters, and useless for numbers up to a billion. For those, there is **radix sort**: sort by the last digit, then by the one before it, and so on. Beginning with the **last** digit sounds wrong. Watch why it is right:

```algo
title Radix sort: ones, tens, hundreds
array 170 45 75 90 2 24
step Sort only by the last digit: 0, 5, 5, 0, 2, 4. Equal digits keep their order: 170 stays before 90, and 45 before 75. | array 170 90 2 24 45 75 | mark blue 0-5
step Now only by the tens: 7, 9, 0, 2, 4, 7. | array 2 24 45 170 75 90 | mark orange 0-5
step 170 and 75 both have a 7. They keep the order of the round before: 0 before 5. So the last TWO digits are sorted now. | mark green 3,4
step Now by the hundreds: only 170 has one. All others keep their order, and that was already right. | array 2 24 45 75 90 170 | mark green 0-5 | note sorted, without one comparison
```

```python title="radix_sort.py"
def radix_sort(nums):
    place = 1
    while nums and max(nums) // place > 0:
        buckets = [[] for _ in range(10)]
        for x in nums:
            buckets[x // place % 10].append(x)       # the digit at this place
        nums = [x for bucket in buckets for x in bucket]
        place *= 10
    return nums

print(radix_sort([170, 45, 75, 90, 2, 24]))
```

```text
[2, 24, 45, 75, 90, 170]
```

Cost: O(digits × (n + 10)). For numbers up to a billion, that is 10 rounds. The 10 is the **base**, and you may choose it: with base 1,000, there are only 4 rounds, but 1,000 buckets. With a base of about n, numbers below n² need two rounds, below n³ three. That is O(n) as long as the numbers do not become enormous. If they do (say, with n digits), the number of rounds grows as well, and nothing is won. This version is for numbers from 0 up. (With negative numbers, first subtract the smallest number from all, and add it again at the end. The same for counting sort. Without this, `count[-1]` silently counts in the last box.) It works only because each round **keeps the order of the round before** among equal digits. That property is so important that it has a name.

(A relative is **bucket sort**: values that are spread evenly go into n buckets by size, and each bucket is sorted by itself. O(n) on average, but O(n²) if everything lands in one bucket. And if you sort **texts** by comparing, remember that one comparison can cost as many steps as the texts are long.)

### Stable: equal ones keep their order

```python title="stable.py"
orders = [("Ana", "tea"), ("Ben", "coffee"), ("Cem", "tea"), ("Dia", "coffee")]
print(sorted(orders, key=lambda order: order[1]))
```

```text
[('Ben', 'coffee'), ('Dia', 'coffee'), ('Ana', 'tea'), ('Cem', 'tea')]
```

`key=` gets a small function that says by what to sort, here by the second part. Ben stood before Dia, and he still does. A sort is **stable** if equal values keep the order in which they came. So you can sort twice: first by name, then by drink, and within each drink the names are in order.

Merge sort is stable because of `<=`: if both are equal, the left one goes first. With `<`, it would be lost. Quicksort and heapsort are not stable.

### What Python does

`sorted` and `list.sort` use **Timsort**, invented for Python by Tim Peters in 2002. Real data is seldom random. It often has pieces that are already in order. So Timsort

1. looks for sorted pieces ("runs"), and turns falling ones around,
2. makes short runs longer with insertion sort,
3. merges them as in merge sort, in a clever order.

What is clever about the order? It merges only **neighbouring** runs, otherwise equal values could jump over each other and it would no longer be stable. And it takes care that the two runs are about equally long, because merging a giant with a dwarf again and again would be O(n²). For the same reason of stability, only runs that fall **strictly** are turned around.

A sorted list takes O(n), everything else at most O(n log n), and it is stable. Java uses it for objects, too.

| | Average | Worst | Extra space | Stable |
| --- | --- | --- | --- | --- |
| Insertion sort | O(n²) | O(n²), sorted: O(n) | O(1) | yes |
| Merge sort | O(n log n) | O(n log n) | O(n) | yes |
| Quicksort | O(n log n) | O(n²) | O(log n) | no |
| Heapsort (lesson 23) | O(n log n) | O(n log n) | O(1) | no |
| Counting sort | O(n + top) | O(n + top) | O(n + top) | possible |
| Timsort | O(n log n) | O(n log n), sorted: O(n) | O(n) | yes |

## Worked example

**Problem: Sort a linked list.** In O(n log n). (On LeetCode: 148, Sort List. Medium.)

1. **Which algorithm?** Quicksort and heapsort jump to any place. In a chain (lesson 12), this is slow. **Merging** only walks forward. So merge sort, and here it does not even need a second list: it only changes links.
2. **Parts that I know already:** find the middle with a slow and a fast pointer, merge two chains with a dummy node. Both are in lesson 12.
3. **Write it:**

```python title="sort_chain.py"
from structures import make_list, list_values, ListNode

def sort_chain(head):
    if not head or not head.next:
        return head
    slow, fast = head, head.next
    while fast and fast.next:
        slow, fast = slow.next, fast.next.next
    right = slow.next
    slow.next = None                      # cut
    a, b = sort_chain(head), sort_chain(right)
    dummy = tail = ListNode()
    while a and b:
        if a.val <= b.val:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next

print(list_values(sort_chain(make_list([4, 2, 1, 3]))))
```

```text
[1, 2, 3, 4]
```

4. **Trap:** with `fast = head` instead of `head.next`, two nodes would be cut into two and none. The recursion would never end.
5. **Cost:** O(n log n), and O(log n) for the recursion.
6. **And with really O(1) extra memory?** This is the usual follow-up. Then without recursion, from the bottom up: first merge neighbouring runs of length 1, then of length 2, 4, 8, and so on. Three things need care in each step: cut off both runs with None, remember the rest **before** that, and tie the merged run to the end of the finished part.

```algo
title 4 2 5 1 3, the first round with width 1
array 4 2 5 1 3
row finished:
step Cut off a, one node, and b, one node. Remember the rest: 5 1 3. | mark blue 0; orange 1; gray 2-4
step Merge a and b: 2 4. Tie them to the finished part. Then walk with tail to its end. | set 0=2 1=4 | mark green 0,1; gray 2-4 | row finished: 2 4
step The next two: a = 5, b = 1. The rest is 3. | mark green 0,1; blue 2; orange 3; gray 4 | row finished: 2 4
step Merge: 1 5. | set 2=1 3=5 | mark green 0-3; gray 4 | row finished: 2 4 1 5
step a = 3, and b is empty. The 3 is tied on as it is. The round is over. | mark green 0-4 | row finished: 2 4 1 5 3
step The next round has width 2: 2 4 with 1 5, then 3 alone. Then width 4. | set 0=1 1=2 2=4 | mark blue 0-3; gray 4 | row finished: 1 2 4 5 3
```

```python title="sort_chain_loop.py"
from structures import ListNode, make_list, list_values

def cut(node, width):
    """Cut the list after `width` nodes, and return the rest."""
    while node and width > 1:
        node, width = node.next, width - 1
    if not node:
        return None
    rest, node.next = node.next, None
    return rest

def sort_chain_loop(head):
    length, node = 0, head
    while node:
        length, node = length + 1, node.next
    dummy, width = ListNode(0, head), 1
    while width < length:
        tail, rest = dummy, dummy.next
        while rest:
            a = rest
            b = cut(a, width)
            rest = cut(b, width)
            while a and b:
                if a.val <= b.val:
                    tail.next, a = a, a.next
                else:
                    tail.next, b = b, b.next
                tail = tail.next
            tail.next = a or b
            while tail.next:                       # to the end of the finished part
                tail = tail.next
        width *= 2
    return dummy.next

print(list_values(sort_chain_loop(make_list([4, 2, 5, 1, 3]))))
```

```text
[1, 2, 3, 4, 5]
```

## For the second visit

- **Are 199 comparisons really necessary** for merging two piles of 100? In the worst case, yes. If the two piles alternate perfectly, there are 199 pairs of neighbours in the result, and each pair consists of one from each pile. If one such pair was never compared, the two could be exchanged, and all other answers would stay the same. So nobody could know.
- **Merging without a second list** is possible, but slower: take the middle of the longer block, find its place in the other one with binary search, exchange the two pieces in between by turning them round three times (as in [rotate a list](/programming/dsa/05-arrays/#problem-rotate-a-list)), and do the same with the left and the right part. O(n log n) per merge.
- **Radix sort for texts** begins better with the **first** letter: put the texts into groups, and go on only inside the groups with more than one text. Texts that have ended form a group of their own at the front. For small groups, change to insertion sort. Beginning from the last letter would read all places of the longest text.
- **Sorting on 100 computers:** take a random sample, sort it, and take 99 values at equal distances as borders. Each number is sent once to the computer that is responsible for its range. Then each one sorts for itself, and nothing needs to be merged.

### The largest gap, without sorting

> How large is the largest gap between two neighbours, if the list were sorted? In O(n). `[3, 6, 9, 1]`: 3. (On LeetCode: 164, Maximum Gap. Medium.)

Here buckets show what they are really good for. There are n numbers, so n - 1 gaps, from the smallest to the largest number. They cannot all be small: **the largest gap is at least the average**, `(max - min) / (n - 1)`. So make the buckets exactly this wide. Two numbers in the same bucket are less than this apart. So the largest gap never lies **inside** a bucket, but always between the largest of one bucket and the smallest of the next one that is not empty. Two numbers per bucket are enough, and nothing needs to be sorted inside:

```algo
title [3, 6, 9, 1]: from 1 to 9, three gaps, so buckets with the width 8 / 3 = 2.67
grid _ _ _ _ / _ _ _ _
cols 1_to_3.6 3.7_to_6.3 6.4_to_8.9 9
names smallest largest
step The 3 lies in the first bucket, the 6 in the second one, the 9 in the last one. | set 0:0=3 1:0=3 0:1=6 1:1=6 0:3=9 1:3=9 | mark blue 0:0,1:0,0:1,1:1,0:3,1:3
step The 1 also belongs to the first one. It is its new smallest number. | set 0:0=1 | mark orange 0:0
step Now walk over the buckets. From the largest of the first one, 3, to the smallest of the next one, 6: a gap of 3. | mark green 1:0,0:1
step The third bucket is empty: skip it. From 6 to 9: also 3. | mark green 1:1,0:3; gray 0:2,1:2 | note 3
```

Which bucket gets x? It lies `(x - low) / width` widths behind the smallest number. The width is `(high - low) / (n - 1)`, and dividing by a fraction means multiplying with its reverse. So `(x - low) * (n - 1) // (high - low)`, without any rounding error:

```python title="largest_gap.py"
def largest_gap(nums):
    low, high, n = min(nums), max(nums), len(nums)
    if low == high:
        return 0
    lowest, highest = [None] * n, [None] * n
    for x in nums:
        b = (x - low) * (n - 1) // (high - low)          # bucket 0 to n - 1
        lowest[b] = x if lowest[b] is None else min(lowest[b], x)
        highest[b] = x if highest[b] is None else max(highest[b], x)
    best, before = 0, low
    for a, b in zip(lowest, highest):
        if a is not None:
            best = max(best, a - before)
            before = b
    return best

print(largest_gap([3, 6, 9, 1]), largest_gap([10, 1000, 990, 12]))
```

```text
3 978
```

## Demo lab

1. Solve `merge_sort`, `quick_sort` and `kth_largest` with the judge. The tests contain a sorted list and one with only equal values.
2. In your quicksort, take `pivot = nums[hi]`, always the last value, instead of the random one. What does the judge say?
3. Run `race.py`. How does the time change when n becomes ten times larger? Compare with the theory: n² against n log n.

<details>
<summary>What you should see</summary>

Step 2: with the sorted list of 20,000 values, the time limit is exceeded: the last value is always the largest, so each round finishes only one value. (Always taking the first value, `nums[lo]`, is just as dangerous: there, a list in **reversed** order is the bad one.) With our version the depth stays small, so there is no crash, but the 200 million steps remain.

Step 3: insertion sort takes 100 to 200 times longer, merge sort only 15 to 25 times. `sorted()` is many times faster than your merge sort, because it is written in C.

</details>

## Exercises

**Recall**

1. Where is the work in merge sort, where in quicksort?
2. What does "stable" mean? Which one character makes merge sort stable?
3. Why is quicksort without a random pivot dangerous?

**Apply**

4. **Easy: Counting sort.** `python3 judge.py counting_sort`.
5. **Hard: Wrong pairs.** `python3 judge.py wrong_pairs`.
6. A researcher has papers with these numbers of citations: `[3, 0, 6, 1, 5]`. The h-index is the largest h so that h papers have at least h citations each. Here 3. Find it by sorting. (On LeetCode: 274, H-Index. Medium.)

**Troubleshoot**

7. A merge sort returns `[1, 2, 2]` for `[2, 1, 2, 3]`. A value is lost. In which line do you look?
8. `kth_largest` with only two parts, "larger" and "not larger", never ends for `[5, 5]`. Why?
9. A colleague sorts first by drink and then by name, and wants "by drink, and within that by name". What do they get?

**Design**

10. A file has 500 GB, your memory 16 GB. How do you sort it?
11. You have to sort 10 million ages. Which algorithm? And 20 receipts by hand?
12. Your program needs the 100 largest out of a billion values. Sort, quickselect, or something else?

<details>
<summary>Solutions</summary>

1. Merge sort: in putting together. Quicksort: in splitting.
2. Equal values keep their order. The `=` in `<=`.
3. For sorted input, with the first or last value as the pivot, each step splits off only one: O(n²) and great depth.
4. See [Counting sort](#without-comparing-counting-sort).
5. See [Counting wrong pairs](#counting-wrong-pairs).
6. Sort downwards: 6, 5, 3, 1, 0. As long as the value at place i (counted from 1) is at least i, h grows:

   ```python title="h_index.py"
   def h_index(citations):
       h = 0
       for i, c in enumerate(sorted(citations, reverse=True), start=1):
           if c >= i:
               h = i
       return h

   print(h_index([3, 0, 6, 1, 5]))
   ```

   ```text
   3
   ```

   **Without sorting, in O(n):** the answer can never be larger than n. So a paper with 1,000 citations counts just like one with n. Count in n + 1 boxes how many papers have 0, 1, ..., "n or more" citations. Then add up from the top, until the number of papers reaches the number of the box:

   ```python title="h_index_fast.py"
   def h_index_fast(citations):
       n = len(citations)
       box = [0] * (n + 1)
       for c in citations:
           box[min(c, n)] += 1
       papers = 0
       for h in range(n, -1, -1):
           papers += box[h]
           if papers >= h:
               return h

   print(h_index_fast([3, 0, 6, 1, 5]))
   ```

   ```text
   3
   ```

7. In the last one: `left[i:]` or `right[j:]` was forgotten. When one part is empty, the rest of the other must follow.
8. If the pivot is the smallest value, "not larger" contains everything again. Nothing gets smaller. The part with the equal ones ends it.
9. Sorted by name, and within the same name by drink. With several sorts, the **most important one comes last**. Simpler: one sort with `key=lambda o: (o.drink, o.name)`.
10. Read 10 GB at a time, sort them in memory, write each as a sorted file: 50 files. Then merge all 50 at once, always reading only a small block of each. This is called **external sorting**. The command `sort` does it by itself, and databases do, too. The merging of many is in lesson 23.
11. Counting sort: the ages lie between 0 and about 120. Receipts by hand: insertion sort.
12. A heap with 100 places (lesson 23): one walk, 100 values in memory. Quickselect needs all of them in memory.

</details>

## Break-fix scenario

Time limit: 10 minutes. This merge sort sorts lists with different numbers correctly. With `[2, 1, 2]`, it returns `[1, 2]`.

```python title="broken.py"
def merge_sort(nums):
    if len(nums) <= 1:
        return nums[:]
    middle = len(nums) // 2
    left, right = merge_sort(nums[:middle]), merge_sort(nums[middle:])
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] < right[j]:
            result.append(left[i])
            i += 1
        elif right[j] < left[i]:
            result.append(right[j])
            j += 1
        else:
            result.append(left[i])
            i += 1
            j += 1
    return result + left[i:] + right[j:]
```

Test it with `python3 judge.py merge_sort broken/18.py`. What is this function good for, although it is not a sort?

<details>
<summary>Solution</summary>

When both are equal, both pointers move, but only one value is written. So duplicates between left and right are lost. Only one of them may leave: `if left[i] <= right[j]: ... else: ...`, without a third case.

What it calculates is the sorted **union** of two sorted lists without duplicates between them. Databases do this for `UNION`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Merging two sorted lists of n values each costs how much?
+ O(n)
- O(n log n)
- O(n²)

? How many floors does merge sort have for 1,024 values, about? Type the number.
= 10
! 1,024 can be halved ten times.

? Which algorithm is fastest for an almost sorted list, among these?
- Quicksort
+ Insertion sort
- Selection sort
! Each value moves only a little.

? What is the worst case of quicksort?
- O(n log n)
+ O(n²)
- O(n)

? What does the pivot have after the split?
+ Its final place
- The first place
- A random place
! All smaller ones are on the left, all larger ones on the right.

? How many wrong pairs does `[3, 1, 2]` have? Type the number.
= 2
! (3,1) and (3,2).

? What does "stable" mean?
- The time is always the same
- It needs no extra memory
+ Equal values keep their order

? What does Python's `sorted` use?
- Quicksort
+ Timsort
- Bubble sort

? Why can no algorithm that compares be faster than about n log n?
- Because memory is too slow
+ Because each comparison excludes at most half of the possible orders
- Nobody has found one yet, but it could exist

? You sort whole numbers from 0 to 9. What is quickest for a million of them?
+ Counting sort
- Merge sort
- Heapsort
```

## Common mistakes

- **Writing your own sort in a real program.** Use the built-in one.
- **Forgetting the rest** after merging.
- **`<` instead of `<=`** when merging: no longer stable.
- **Quicksort without equal ones in the middle** and without a random pivot.
- **`a = a.sort()`**: `sort` changes the list and returns `None`. Then `a` is `None`.

## In production

- **External sorting** in databases: if `EXPLAIN ANALYZE` in PostgreSQL says `external merge Disk`, the sort did not fit into `work_mem`.
- **Attackers know worst cases.** With a fixed pivot, somebody can send data that makes a quicksort O(n²). Libraries therefore switch to heapsort if it goes too deep ("introsort").
- **An index is a finished sort.** `ORDER BY` with a fitting index sorts nothing at all.
- **Top k of many:** ask for `LIMIT 100`, so the database can use a heap instead of sorting everything.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** `slices.Sort` uses pdqsort, a careful quicksort. It is not stable. `slices.SortStableFunc` is.
- **[Rust](/programming/rust/16-collections/):** `sort` is stable, `sort_unstable` is usually faster and needs no extra memory.
- **Java:** quicksort for numbers, Timsort for objects. For numbers, nobody can see whether it was stable.
- **C++:** `sort` (introsort), `stable_sort`, and `nth_element`, which is quickselect.
- **JavaScript:** `sort()` without a function compares as **text**: 10 comes before 9.

## Oral questions

1. *Explain merge sort and its cost.* Strong answer: halve, merge, log n floors with n work each; O(n) space; stable. ([Merge sort](#merge-sort-halve-sort-put-together))
2. *When does quicksort become slow, and how do you prevent it?* Strong answer: bad pivot, equal values; random pivot, three parts, recursion into the smaller one. ([Quicksort](#quicksort-split-around-one-value))
3. *Find the k-th largest.* Strong answer: quickselect O(n) on average, heap O(n log k); when which. ([The k-th largest](#the-k-th-largest))
4. *What does stable mean, and when do you need it?* Strong answer: order of equal ones, sorting by several properties, radix sort. ([Stable](#stable-equal-ones-keep-their-order))
5. *Can one sort in O(n)?* Strong answer: not by comparing; counting sort for small numbers; Timsort for sorted input. ([Can it be faster](#can-it-be-faster-than-n-log-n))

## Cheat sheet

| Situation | Take |
| --- | --- |
| Real program | `sorted(a)`, `a.sort()` |
| Few or almost sorted | Insertion sort |
| Guaranteed time, stable, chains, files | Merge sort |
| In place, numbers | Quicksort with random pivot and three parts |
| Guaranteed time, no extra memory | Heapsort |
| Small whole numbers | Counting sort, O(n + top) |
| k-th largest | Quickselect O(n), heap O(n log k) |
| Wrong pairs | Merge sort, `count += len(left) - i` |
| Lower limit with comparisons | n log n |

## Primary sources

- [Python: Sorting techniques](https://docs.python.org/3/howto/sorting.html)
- [Tim Peters: `listsort.txt`](https://github.com/python/cpython/blob/main/Objects/listsort.txt), the description of Timsort
- [PostgreSQL: `work_mem`](https://www.postgresql.org/docs/current/runtime-config-resource.html)

```next
You know how order is made, what it costs, and which ideas are hidden in it.
In the evening, seven people want the back room. The times are on slips: 9 to 11, 10 to 12, 11 to 14... Mira holds her head. "Sort them," says the guest. "By what?" asks Lena. "By the beginning, or by the end?" The guest smiles. "**That** is the question."
/programming/dsa/19-sorting-to-solve/ | Sorting as a tool, intervals
```
