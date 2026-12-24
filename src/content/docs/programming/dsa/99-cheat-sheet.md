---
title: Cheat sheet
description: The costs, the signals and the code templates of the whole course on one page, for looking things up quickly and for the evening before an interview.
sidebar:
  label: Cheat sheet
  order: 99
---

*Tested with Python 3.14.6.*

This page explains nothing new. Each block has a link to its lesson. Before an interview, cover the code and write it down yourself.

## Costs

| Structure | Find by position | Find by value | Insert | Delete | Remember |
| --- | --- | --- | --- | --- | --- |
| Array (`list`) | O(1) | O(n) | O(n), at the end O(1)* | O(n), at the end O(1) | friendly to the cache |
| Hash table (`dict`, `set`) | - | O(1)* | O(1)* | O(1)* | no order by size |
| Linked list | O(n) | O(n) | O(1) at a known node | O(1) at a known node | dummy node |
| Stack, queue (`deque`) | - | O(n) | O(1) | O(1) at the ends | never `list.pop(0)` |
| Heap (`heapq`) | smallest O(1) | O(n) | O(log n) | smallest O(log n) | building O(n) |
| Balanced search tree | O(log n), if each node stores the size of its subtree | O(log n) | O(log n) | O(log n) | sorted, ranges |
| Trie | - | O(length) | O(length) | O(length) | beginnings |
| Union-find | - | O(1)* | O(1)* | impossible | groups |
| Fenwick, segment tree | - | - | change O(log n) | - | ranges O(log n) |

`*` on average, or averaged over many operations.

| Sorting | Average | Worst | Memory | Stable |
| --- | --- | --- | --- | --- |
| Python's `sort` | n log n | n log n | n | yes |
| Merge sort | n log n | n log n | n | yes |
| Quicksort | n log n | n² | log n | no |
| Heapsort | n log n | n log n | 1 | no |
| Insertion sort | n² | n² | 1 | yes |
| Counting sort | n + k | n + k | n + k | yes |

## From the limits to the cost

| n up to | Allowed |
| --- | --- |
| 10 | n! |
| 20 | 2ⁿ |
| 400 | n³ |
| 5,000 | n² |
| 1,000,000 | n log n, n |
| larger | log n, √n, formula |

## From the words to the tool

| Words in the text | First idea | Lesson |
| --- | --- | --- |
| longest, shortest piece without gaps | sliding window; negative numbers: prefix sums | [9](/programming/dsa/09-sliding-window/), [10](/programming/dsa/10-prefix-sums/) |
| pair with a sum | hash table; sorted: two fingers | [6](/programming/dsa/06-hash-tables/), [8](/programming/dsa/08-two-pointers/) |
| next larger one, how long until | monotonic stack | [14](/programming/dsa/14-monotonic-stack/) |
| brackets, nested | stack | [13](/programming/dsa/13-stacks/) |
| the k largest, always the smallest | heap | [23](/programming/dsa/23-heaps/) |
| smallest value for which it works | binary search over the answer | [17](/programming/dsa/17-search-the-answer/) |
| overlap, from ... to ... | sort, then sweep | [19](/programming/dsa/19-sorting-to-solve/) |
| fewest steps | BFS | [26](/programming/dsa/26-graphs/) |
| cheapest way | Dijkstra | [29](/programming/dsa/29-shortest-paths/) |
| must come before | topological sort | [28](/programming/dsa/28-topological-sort/) |
| belong together, one after the other connected | union-find | [30](/programming/dsa/30-union-find/) |
| return all | backtracking | [32](/programming/dsa/32-backtracking/) |
| how many ways, the most, the fewest | DP; greedy only with a reason | [34](/programming/dsa/34-dynamic-programming/) |
| begins with, many words | trie | [25](/programming/dsa/25-tries/) |
| all twice, only one once | XOR | [38](/programming/dsa/38-bits/) |
| ranges, and changes in between | Fenwick or segment tree | [41](/programming/dsa/41-range-trees/) |
| the next free one from here on | union-find that points to the right | [30](/programming/dsa/30-union-find/#the-next-free-place) |
| exactly t steps, t is huge | BFS over (place, even or odd) | [27](/programming/dsa/27-grid-graphs/) |
| two players, both perfect | win or lose from the end; several piles: XOR | [37](/programming/dsa/37-dp-advanced/#a-piece-from-i-to-j), [38](/programming/dsa/38-bits/#the-game-with-several-piles) |
| many conditions `x - y <= c` | roads, Bellman-Ford | [29](/programming/dsa/29-shortest-paths/#negative-costs-bellman-ford) |

([Find the right pattern](/programming/dsa/44-pattern-finder/))

## The seven steps

1. Say it in your own words. 2. Two examples by hand. 3. Edges and limits. 4. Simple solution and its cost. 5. Find the waste. 6. Words, then code. 7. Follow it by hand, test, say the cost. ([How to solve a problem](/programming/dsa/03-solving-method/))

## Lists and texts

**Partner in a hash table** ([lesson 6](/programming/dsa/06-hash-tables/))

```python
def pair_with_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
    return []

print(pair_with_sum([3, 8, 5, 1], 6))
```

```text
[2, 3]
```

**Two fingers in sorted data** ([lesson 8](/programming/dsa/08-two-pointers/))

```python
def pair_in_sorted(nums, target):
    left, right = 0, len(nums) - 1
    while left < right:
        total = nums[left] + nums[right]
        if total == target:
            return [left, right]
        if total < target:
            left += 1
        else:
            right -= 1
    return []

print(pair_in_sorted([1, 3, 5, 8], 8))
```

```text
[1, 2]
```

**Sliding window, the longest one** ([lesson 9](/programming/dsa/09-sliding-window/))

```python
def longest_different(text):
    count, left, best = {}, 0, 0
    for right, c in enumerate(text):
        count[c] = count.get(c, 0) + 1
        while count[c] > 1:                    # as long as the window is not allowed
            count[text[left]] -= 1
            left += 1
        best = max(best, right - left + 1)
    return best

print(longest_different("abcabcbb"))
```

```text
3
```

**Pieces with the sum k** ([lesson 10](/programming/dsa/10-prefix-sums/))

```python
def count_sums(nums, k):
    seen, total, count = {0: 1}, 0, 0
    for x in nums:
        total += x
        count += seen.get(total - k, 0)
        seen[total] = seen.get(total, 0) + 1
    return count

print(count_sums([1, 2, 3, -3, 3], 3))
```

```text
5
```

**Add to whole ranges, look only at the end** ([lesson 10](/programming/dsa/10-prefix-sums/))

```python
def add_ranges(n, orders):                     # [a, b, value]: both ends included
    change = [0] * (n + 1)
    for a, b, value in orders:
        change[a] += value
        change[b + 1] -= value
    result, now = [], 0
    for x in change[:n]:
        now += x
        result.append(now)
    return result

print(add_ranges(5, [[0, 2, 10], [1, 4, 5]]))
```

```text
[10, 15, 15, 5, 5]
```

**Longest beginning that is also the end** ([lesson 40](/programming/dsa/40-string-search/))

```python
def prefix_table(p):
    table, k = [0] * len(p), 0
    for i in range(1, len(p)):
        while k and p[k] != p[i]:
            k = table[k - 1]                   # the next shorter one
        if p[k] == p[i]:
            k += 1
        table[i] = k
    return table

print(prefix_table("ababc"))
```

```text
[0, 0, 1, 2, 0]
```

**Best piece** ([lesson 34](/programming/dsa/34-dynamic-programming/))

```python
def best_piece(nums):
    here = best = nums[0]
    for x in nums[1:]:
        here = max(here + x, x)
        best = max(best, here)
    return best

print(best_piece([-2, 1, -3, 4, -1, 2, 1, -5, 4]))
```

```text
6
```

## Linked lists, stacks, queues

**Turn a list around, find the middle** ([lesson 12](/programming/dsa/12-linked-lists/))

```python
class ListNode:
    def __init__(self, val=0, next=None):
        self.val, self.next = val, next

def mirrored(head):
    before = None
    while head:
        after = head.next                      # remember the way
        head.next = before
        before = head
        head = after
    return before

def middle(head):
    slow = fast = head
    while fast and fast.next:
        slow, fast = slow.next, fast.next.next
    return slow

chain = ListNode(1, ListNode(2, ListNode(3)))
print(middle(chain).val, mirrored(chain).val)
```

```text
2 3
```

**Next larger one with a monotonic stack** ([lesson 14](/programming/dsa/14-monotonic-stack/))

```python
def next_larger(nums):
    result, waiting = [-1] * len(nums), []
    for i, x in enumerate(nums):
        while waiting and nums[waiting[-1]] < x:
            result[waiting.pop()] = x
        waiting.append(i)
    return result

print(next_larger([2, 1, 5, 3]))
```

```text
[5, 5, -1, -1]
```

## Searching and sorting

**First place at which something becomes true** ([lesson 16](/programming/dsa/16-binary-search/), [lesson 17](/programming/dsa/17-search-the-answer/))

```python
def first_true(low, high, works):              # the answer is in low..high
    while low < high:
        middle = (low + high) // 2
        if works(middle):
            high = middle
        else:
            low = middle + 1
    return low

print(first_true(0, 100, lambda x: x * x >= 50))
```

```text
8
```

In a sorted list: `bisect_left(a, x)` is the first place with `>= x`, `bisect_right(a, x)` the first with `> x`.

**Merge ranges** ([lesson 19](/programming/dsa/19-sorting-to-solve/))

```python
def merge_ranges(ranges):
    result = []
    for begin, end in sorted(ranges):
        if result and begin <= result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([begin, end])
    return result

print(merge_ranges([[8, 10], [1, 3], [2, 6]]))
```

```text
[[1, 6], [8, 10]]
```

Sort by several criteria: `sorted(items, key=lambda x: (-x.number, x.name))`.

## Trees and heaps

**Report to the parent** ([lesson 21](/programming/dsa/21-tree-problems/))

```python
def longest_way(root):
    best = 0
    def depth(node):
        nonlocal best
        if node is None:
            return 0
        left, right = depth(node.left), depth(node.right)
        best = max(best, left + right)          # the answer
        return 1 + max(left, right)             # the report
    depth(root)
    return best
```

**Level by level** ([lesson 20](/programming/dsa/20-binary-trees/))

```python
from collections import deque

def levels(root):
    result, queue = [], deque([root] if root else [])
    while queue:
        result.append([])
        for _ in range(len(queue)):
            node = queue.popleft()
            result[-1].append(node.val)
            queue.extend(child for child in (node.left, node.right) if child)
    return result
```

**Is it a search tree?** ([lesson 22](/programming/dsa/22-binary-search-trees/))

```python
def is_search_tree(node, low=float("-inf"), high=float("inf")):
    if node is None:
        return True
    return low < node.val < high and is_search_tree(node.left, low, node.val) and is_search_tree(node.right, node.val, high)
```

**Trie** ([lesson 25](/programming/dsa/25-tries/))

```python
def make_trie(words):
    root = {}
    for word in words:
        node = root
        for c in word:
            node = node.setdefault(c, {})
        node["end"] = True
    return root

print(make_trie(["he", "hi"]))
```

```text
{'h': {'e': {'end': True}, 'i': {'end': True}}}
```

**The k largest** ([lesson 23](/programming/dsa/23-heaps/))

```python
import heapq

def k_largest(nums, k):
    heap = []
    for x in nums:
        heapq.heappush(heap, x)
        if len(heap) > k:
            heapq.heappop(heap)                 # the smallest one goes
    return sorted(heap, reverse=True)

print(k_largest([5, 1, 9, 3, 7], 2))
```

```text
[9, 7]
```

**The median of a stream: two heaps** ([lesson 23](/programming/dsa/23-heaps/))

```python
import heapq

class RunningMedian:
    def __init__(self):
        self.small, self.large = [], []         # small holds negative values: the largest on top

    def add(self, x):
        heapq.heappush(self.small, -x)
        heapq.heappush(self.large, -heapq.heappop(self.small))
        if len(self.large) > len(self.small):
            heapq.heappush(self.small, -heapq.heappop(self.large))

    def median(self):
        if len(self.small) > len(self.large):
            return -self.small[0]
        return (self.large[0] - self.small[0]) / 2

m = RunningMedian()
for x in (5, 1, 9, 3):
    m.add(x)
    print(m.median(), end=" ")
print()
```

```text
5 3.0 5 4.0
```

## Graphs

**Fewest steps** ([lesson 26](/programming/dsa/26-graphs/))

```python
from collections import deque

def fewest_steps(near, start, goal):
    queue, steps = deque([start]), {start: 0}
    while queue:
        node = queue.popleft()
        if node == goal:
            return steps[node]
        for n in near[node]:
            if n not in steps:                  # mark when putting in
                steps[n] = steps[node] + 1
                queue.append(n)
    return -1

print(fewest_steps({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}, "a", "d"))
```

```text
2
```

In a grid: `for r2, c2 in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)): if 0 <= r2 < rows and 0 <= c2 < cols`.

**Order with dependencies** ([lesson 28](/programming/dsa/28-topological-sort/))

```python
def order(n, before):                           # [a, b]: b must come before a
    near, missing = [[] for _ in range(n)], [0] * n
    for a, b in before:
        near[b].append(a)
        missing[a] += 1
    ready = [i for i in range(n) if missing[i] == 0]
    for node in ready:                          # the list grows while we walk
        for a in near[node]:
            missing[a] -= 1
            if missing[a] == 0:
                ready.append(a)
    return ready if len(ready) == n else []     # empty: there is a circle

print(order(4, [[1, 0], [2, 0], [3, 1], [3, 2]]))
```

```text
[0, 1, 2, 3]
```

**Cheapest way (Dijkstra)** ([lesson 29](/programming/dsa/29-shortest-paths/))

```python
import heapq

def cheapest(near, start):                      # near[a] = [(b, cost), ...]
    best, heap = {}, [(0, start)]
    while heap:
        cost, node = heapq.heappop(heap)
        if node in best:
            continue
        best[node] = cost
        for n, c in near[node]:
            if n not in best:
                heapq.heappush(heap, (cost + c, n))
    return best

print(cheapest({"a": [("b", 5), ("c", 1)], "b": [], "c": [("b", 2)]}, "a"))
```

```text
{'a': 0, 'c': 1, 'b': 3}
```

**Union-find** ([lesson 30](/programming/dsa/30-union-find/))

```python
class UnionFind:
    def __init__(self, n):
        self.boss, self.size = list(range(n)), [1] * n

    def find(self, x):
        while self.boss[x] != x:
            self.boss[x] = self.boss[self.boss[x]]
            x = self.boss[x]
        return x

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.boss[b] = a
        self.size[a] += self.size[b]
        return True

u = UnionFind(3)
print(u.join(0, 1), u.join(1, 0), u.find(0) == u.find(2))
```

```text
True False False
```

**Union-find with differences** ([lesson 30](/programming/dsa/30-union-find/#union-find-with-differences)): `more[x]` = value of x minus value of its boss. When joining "a = b + d": `more[top_a] = d + more[b] - more[a]`.

| Question | Algorithm | Cost |
| --- | --- | --- |
| Fewest steps | BFS | V + E |
| Cheapest way | Dijkstra | (V + E) log V |
| Negative costs, at most k steps | Bellman-Ford | V · E |
| All pairs | Floyd-Warshall | V³ |
| Connect everything cheaply | Kruskal, Prim | E log V |
| Order | topological sort | V + E |
| Two teams | colour with BFS | V + E |

## Decisions

**Backtracking** ([lesson 32](/programming/dsa/32-backtracking/))

```python
def subsets(nums):
    nums, result, way = sorted(nums), [], []
    def go(start):
        result.append(way[:])                   # a copy
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue                        # no duplicates
            way.append(nums[i])
            go(i + 1)                           # i, if repetition is allowed
            way.pop()
    go(0)
    return result

print(subsets([1, 1, 2]))
```

```text
[[], [1], [1, 1], [1, 1, 2], [1, 2], [2]]
```

**Dynamic programming:** state in one sentence, last decision, beginning, order. ([Lesson 34](/programming/dsa/34-dynamic-programming/) to [37](/programming/dsa/37-dp-advanced/))

| Problem | Step |
| --- | --- |
| Coins, fewest | `f[a] = min(f[a - c]) + 1`, impossible = infinite |
| Take or leave, no neighbours | `f[i] = max(f[i-1], f[i-2] + v)` |
| Ways in a grid | `f[r][c] = f[r-1][c] + f[r][c-1]` |
| Common letters | equal: diagonal + 1, otherwise max(above, left) |
| Edit distance | equal: diagonal, otherwise 1 + min(all three) |
| Knapsack, each once | `for w in range(limit, weight - 1, -1)` |
| Knapsack, as often as you like | `for w in range(weight, limit + 1)` |
| Longest growing | `ends`, `bisect_left`, replace or append |
| Piece i to j | shorter ones first, which is the last step? |
| Cut into groups | `best[i] = min(best[j] + cost(j, i))`, carry the part with j along |
| Whole group per step, sets | `group = (group - 1) & s`, 3ⁿ |
| Game, two players | `f(i, j) = max(a[i] - f(i+1, j), a[j] - f(i, j-1))` |
| Limit on the way | from the goal: `need = max(1, min(...) - cell)` |
| Best k nodes of a tree | `row[a + b] = max(mine[a] + child[b])` |
| Two players, who wins | `win[n] = any(not win[n - m] for m in moves)` |
| Every cell of the row above | `left[c] = max(left[c], left[c-1] - 1)`, the same from the right |
| For every node of a tree | `sum[child] = sum[parent] - size + (n - size)` |
| Digits of numbers up to N | place, still at the limit?, begun?, property |

**Greedy:** only with a proof (exchange the first step), and after looking for a counterexample. ([Lesson 33](/programming/dsa/33-greedy/))

**Greedy with regret** ([lesson 33](/programming/dsa/33-greedy/#greedy-with-regret)): a fixed order, a limit, "as many as possible".

```python
import heapq

def most_courses(courses):                      # (length, last day)
    taken, clock = [], 0
    for length, last_day in sorted(courses, key=lambda c: c[1]):
        heapq.heappush(taken, -length)          # take it first
        clock += length
        if clock > last_day:
            clock += heapq.heappop(taken)       # too much: the longest one goes out
    return len(taken)

print(most_courses([(3, 4), (4, 7), (2, 8), (2, 9)]))
```

```text
3
```

**Only the move at the edge can repair the edge:** then nothing has to be chosen, walk from the left ([lesson 33](/programming/dsa/33-greedy/#the-first-unfinished-place-decides)).

**The fewest ranges that cover everything:** from the first gap, take the one that reaches farthest, among all that have begun.

**The most appointments that do not overlap:** sort by the end, take each one that begins at or after the end of the last one taken.

## Tools for hard problems

**Fenwick tree: sums with changes** ([lesson 41](/programming/dsa/41-range-trees/))

```python
class Fenwick:
    def __init__(self, n):
        self.tree = [0] * (n + 1)

    def add(self, i, value):                    # i counts from 1
        while i < len(self.tree):
            self.tree[i] += value
            i += i & -i

    def first(self, i):                         # the sum of 1 to i
        total = 0
        while i:
            total += self.tree[i]
            i -= i & -i
        return total

f = Fenwick(5)
f.add(2, 10)
f.add(4, 5)
print(f.first(3), f.first(5), f.first(5) - f.first(2))
```

```text
10 15 5
```

**LRU cache** ([lesson 42](/programming/dsa/42-design-problems/))

```python
from collections import OrderedDict

class LRU:
    def __init__(self, capacity):
        self.capacity, self.data = capacity, OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)              # just used
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)       # the oldest

c = LRU(2)
c.put("a", 1), c.put("b", 2), c.get("a"), c.put("c", 3)
print(list(c.data))
```

```text
['a', 'c']
```

| For very large systems | Answers | Lesson |
| --- | --- | --- |
| Bloom filter | seen before? "No" is certain, "yes" is not | [43](/programming/dsa/43-structures-in-systems/) |
| HyperLogLog | how many different ones, by about 1% | 43 |
| Count-min sketch | how often, never too little | 43 |
| Hash ring | which server, and few keys move | 43 |
| Skip list | a sorted list with quick search | 43 |
| LSM tree | very many writes | 43 |
| Merkle tree | where do two copies differ? | 43 |

## Bits and numbers

| Goal | Code |
| --- | --- |
| Test, on, off | `x >> k & 1`, `x \| 1 << k`, `x & ~(1 << k)` |
| Lowest one off, only this one | `x & (x - 1)`, `x & -x` |
| Pairs cancel out | `^` |
| Common divisor, multiple | `math.gcd`, `math.lcm` |
| Power with remainder, inverse | `pow(a, n, p)`, `pow(a, -1, p)` |
| k of n | `math.comb(n, k)` |
| All parts of a set s | `part = (part - 1) & s` |
| Divisible by a or b, up to n | `n//a + n//b - n//lcm(a, b)` |
| Common beginning of low to high | `while high > low: high &= high - 1` |
| Left or right turn | `(bx-ax)*(cy-ay) - (by-ay)*(cx-ax)`: > 0 is left |
| Every value + d, or times -1 | one note: `real = sign * stored + offset` |
| All multiples of all g | `for g in range(1, top + 1): for m in range(g, top + 1, g)`: top · log(top) steps |
| Several piles, who wins | XOR of all piles; 0 loses |
| Digits | `n, d = divmod(n, 10)` |
| Round up | `-(-a // b)` |

([Bits](/programming/dsa/38-bits/), [mathematics](/programming/dsa/39-mathematics/))

## Python tools

| Need | Tool |
| --- | --- |
| Count | `collections.Counter(x).most_common(k)` |
| Dictionary with lists | `collections.defaultdict(list)` |
| Queue | `collections.deque`, `.popleft()` |
| Heap | `heapq.heappush`, `heappop`, `heapify`, `merge`; negative values for the largest, or `heappush_max`, `heappop_max` (since 3.14) |
| Binary search | `bisect.bisect_left`, `bisect_right`, `insort` |
| Remember results | `@functools.cache` |
| Own order | `functools.cmp_to_key` |
| Combinations | `itertools.permutations`, `combinations`, `product`, `accumulate` |
| Infinite | `float("inf")` |
| Table | `[[0] * cols for _ in range(rows)]` |
| Turn a table | `list(zip(*table[::-1]))` |

## Before you say "finished"

- Empty input, one element, all equal?
- Largest values, negative ones, zero?
- No solution?
- First and last round of each loop?
- Is a list copied, or only shared?
- Cost in time **and** memory said?
