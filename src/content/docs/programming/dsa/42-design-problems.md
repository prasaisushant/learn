---
title: Design a data structure
description: Put two simple structures together to make one that can do more. LRU and LFU caches, a random set, values with history, and a news feed.
sidebar:
  label: Design a data structure
  order: 42
---

*Tested with Python 3.14.6. Time: about 125 minutes with the lab.*

```story
"The dictionary finds," says Lena, "but it does not know who was there first. The chain knows the order, but it cannot find anything."
She writes each recipe on a card, and hangs the cards on a string. In the dictionary, she does not write the recipe, but **where on the string** the card hangs.
"Whoever is used goes to the front. Whoever hangs at the very back, goes out." She plays it through. Nobody searches for anything.
Mira claps. The guest writes something in her notebook. It is the first time that she does so.
```

```guess
? What is the trick in most of the design problems?
- A structure that nobody knows yet
+ Two simple structures that refer to each other
- A sorted list
! Each of them can do what the other cannot. The art is only to keep both in step, at every change.
```

## The basics first

### A cache with five places

> A cache holds at most `capacity` entries. `get(key)` returns the value or -1, `put(key, value)` stores. If it is full, the one goes that was **used longest ago**. Both in O(1). (On LeetCode: 146, LRU Cache. Medium. One of the most frequently asked questions of all.)

What is needed?

| Need | Who can do it in O(1)? |
| --- | --- |
| Find a key | dictionary |
| Remember the order of use | chain (linked list) |
| Take one out of the middle and put it in front | **doubly** linked list, if you already have the node |
| Remove the oldest | the end of the chain |

So: the dictionary leads from the key to the **node**, and the nodes hang in a chain with links in both directions:

```algo
title Three places in the chain. Newest on the left
array A B C
step The cache is full. C was used longest ago. | row dictionary: A B C
step get(B): the dictionary leads directly to the node B. | mark blue 1 | row dictionary: A B C
step It is taken out, and hung in at the front. Only the links of its neighbours change. | set 0=B 1=A | mark blue 0 | row dictionary: A B C
step put(D): there is no space. Whoever is at the end goes: C. | mark red 2 | row dictionary: A B C
step Out of the chain, and out of the dictionary as well! | set 2=_ | mark gray 2 | row dictionary: A B
step D goes to the front. | set 0=D 1=B 2=A | mark green 0 | row dictionary: A B D | note nobody was searched for
```

With a dummy at the beginning and one at the end (lesson 12), there are no special cases:

```algo
title What get(B) does with the links
node f 6,0 "first"
node a 35,0 "A"
node b 65,1 "B"
node l 94,0 "last"
link f>a
link a>b
link b>l
step The arrows show `after`. In the other direction, each node also has `before`. "first" and "last" are the dummies. | mark gray f,l; blue a,b
step Take out, first change: the one before B now points to the one behind B. (`node.before.after = node.after`) | cut a>b | link a>l | mark orange b; blue a; gray f,l | edge green a>l
step Second change: the way back, from last to A. (`node.after.before = node.before`) B still points to others, but nobody points to B any more. | mark orange b; blue a; gray f,l | edge green a>l
step Put in front: first B learns its two new neighbours, "first" and A. (`node.before, node.after = ...`) | cut b>l | link b>a | mark orange b; blue a; gray f,l | edge green b>a
step Then A learns its new predecessor. (`node.after.before = node`) | mark orange a; blue b; gray f,l | edge green b>a
step And only at the end, "first" points to B. (`self.first.after = node`) | cut f>a | link f>b | mark green b; blue a; gray f,l | edge green f>b | note two changes to take out, four to put in
```

Why must `self.first.after = node` come **last**? Because the lines before it still ask `self.first.after` who has been at the front until now. If you overwrite this first, the answer is "B itself", and B points to itself: a circle, and A is lost.

```python title="LRUCache.py"
class Node:
    def __init__(self, key=None, value=None):
        self.key, self.value = key, value
        self.before = self.after = None

class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.nodes = {}
        self.first, self.last = Node(), Node()           # two dummies
        self.first.after, self.last.before = self.last, self.first

    def _take_out(self, node):
        node.before.after = node.after
        node.after.before = node.before

    def _put_in_front(self, node):
        node.before, node.after = self.first, self.first.after
        node.after.before = node
        self.first.after = node

    def get(self, key):
        if key not in self.nodes:
            return -1
        node = self.nodes[key]
        self._take_out(node)
        self._put_in_front(node)
        return node.value

    def put(self, key, value):
        if key in self.nodes:
            self._take_out(self.nodes[key])
        elif len(self.nodes) == self.capacity:
            oldest = self.last.before
            self._take_out(oldest)
            del self.nodes[oldest.key]                   # this is why the node knows its key
        self.nodes[key] = Node(key, value)
        self._put_in_front(self.nodes[key])

cache = LRUCache(2)
cache.put(1, 10)
cache.put(2, 20)
print(cache.get(1))
cache.put(3, 30)
print(cache.get(2), cache.get(3))
```

```text
10
-1 30
```

**The most frequently forgotten detail:** why is the key stored in the node as well? Because when throwing out, you come from the chain, and must delete the entry in the dictionary.

### The short version

Python's dictionary remembers the order of insertion. Delete and insert again is "move to the end":

```python
class ShortLRU:
    def __init__(self, capacity):
        self.capacity, self.data = capacity, {}

    def get(self, key):
        if key not in self.data:
            return -1
        self.data[key] = self.data.pop(key)              # to the end: just used
        return self.data[key]

    def put(self, key, value):
        self.data.pop(key, None)
        self.data[key] = value
        if len(self.data) > self.capacity:
            del self.data[next(iter(self.data))]         # the first one is the oldest

c = ShortLRU(2)
c.put(1, 10); c.put(2, 20); c.get(1); c.put(3, 30)
print(c.data)
```

```text
{1: 10, 3: 30}
```

For many changes, take `OrderedDict` with `move_to_end` and `popitem(last=False)`: with a normal dictionary, `next(iter(...))` can become slow if many entries have been deleted at the front. In the interview: "In Python, I would take `OrderedDict`. Shall I build it by hand?" Usually yes.

:::tip[First visit?]
Write the LRU cache until you can do it without looking. It really is asked that often. Then the random set: short and beautiful. LFU is hard, leave it for later.
:::

## Why this matters

Your browser, the processor, the database, the kernel with its page cache, Redis with `maxmemory-policy allkeys-lru`: all have less space than they would like. All of them must decide who goes. And all must decide within nanoseconds, without going through everything.

Design problems are popular in interviews because they show how you work: do you ask what must be quick? Do you choose the parts with a reason? Do you keep them in step? This is what building software is like every day, only smaller.

## Objectives

After this page you can:

- write an LRU cache by hand, and explain each part
- find a combination of simple structures for a list of required operations
- build a random set, a store with history, a news feed and an LFU cache
- say what must always be true (the invariant), and check it after each operation

## Prerequisites

- [Hash tables](/programming/dsa/06-hash-tables/) and [linked lists](/programming/dsa/12-linked-lists/)
- [Heaps](/programming/dsa/23-heaps/), [binary search](/programming/dsa/16-binary-search/)
- [Arrays](/programming/dsa/05-arrays/): exchange with the last one

## Mental model

```mermaid
flowchart TB
  A["Write down each operation, with the wanted cost"] --> B["Find for each one a structure that can do it"]
  B --> C["What must they know about each other?"]
  C --> D["Write the sentence that must always be true"]
  D --> E["Go through each operation: is it still true afterwards?"]
```

| I need ... | I take ... |
| --- | --- |
| Find by key | dictionary |
| Order of use, O(1) out of the middle | doubly linked list |
| Random choice, access by number | list |
| Always the smallest | heap |
| "The last one before time t" | sorted list + binary search |
| Beginnings of words | trie |
| Sums of ranges with changes | Fenwick tree |

**How you recognise it:** "Design a class that ...", with several methods, and usually "each in O(1)".

## In depth

### The random set

> `add(x)`, `remove(x)`, and `pick()`, which returns a random element, each with the same probability. All in O(1). (On LeetCode: 380, Insert Delete GetRandom O(1). Medium.)

- A set can do `add` and `remove`, but no random access: there is no "seventh element".
- A list can do `random.choice`, but `remove` from the middle costs O(n), because everything behind it moves up.

Together: a list with the elements, and a dictionary "element → place in the list". And for deleting, the trick from lesson 5: **the last one moves into the gap.** The order does not matter, after all.

```python title="RandomSet.py"
import random

class RandomSet:
    def __init__(self):
        self.items = []
        self.place = {}

    def add(self, x):
        if x in self.place:
            return False
        self.place[x] = len(self.items)
        self.items.append(x)
        return True

    def remove(self, x):
        if x not in self.place:
            return False
        i, last = self.place[x], self.items[-1]
        self.items[i] = last                 # the last one moves into the gap
        self.place[last] = i
        self.items.pop()
        del self.place[x]                    # at the very end: x may be the last one itself
        return True

    def pick(self):
        return random.choice(self.items)

s = RandomSet()
print(s.add(1), s.add(1), s.add(2), s.remove(1), s.pick())
```

```text
True False True True 2
```

The invariant: `items[place[x]] == x` for each x. Check it in your mind after each line.

**And if elements may occur several times?** (LeetCode 381. Hard.) Then one place per element is not enough: keep a **set of places**. For removing, take any one of them:

```python title="RandomBag.py"
import random
from collections import defaultdict

class RandomBag:
    def __init__(self):
        self.items, self.places = [], defaultdict(set)

    def add(self, x):
        self.places[x].add(len(self.items))
        self.items.append(x)

    def remove(self, x):
        if not self.places[x]:
            return False
        i, end = self.places[x].pop(), len(self.items) - 1
        last = self.items.pop()
        if i != end:                                 # the last one moves into the gap
            self.items[i] = last
            self.places[last].remove(end)
            self.places[last].add(i)
        return True

    def pick(self):
        return random.choice(self.items)

b = RandomBag()
for x in "aab":
    b.add(x)
print(b.remove("a"), sorted(b.items), dict(b.places))
```

```text
True ['a', 'b'] {'a': {1}, 'b': {0}}
```

`pick` is fair on its own: whoever is in the list twice is drawn twice as often.

### Look ahead without taking

> An iterator only knows "give me the next one". Build one with `peek()`, which shows the next element without using it up. (On LeetCode: 284, Peeking Iterator. Medium.)

Always be **one element ahead**: it has already been fetched, but not handed out yet.

```python title="Peek.py"
class Peek:
    END = object()                                   # a sign that is equal to nothing else

    def __init__(self, items):
        self.items = iter(items)
        self.ahead = next(self.items, self.END)

    def has_next(self):
        return self.ahead is not self.END

    def peek(self):
        return self.ahead

    def next(self):
        x, self.ahead = self.ahead, next(self.items, self.END)
        return x

p = Peek([1, None, 3])
print(p.peek(), p.next(), p.peek(), p.next(), p.next(), p.has_next())
```

```text
1 1 None None 3 False
```

Why not `None` as the sign for the end? Because `None` may be a real element, as here. An own `object()` cannot be confused with anything. You will need this pattern whenever you merge streams or read text (lesson 13).

### Values with history

> `put(key, value, time)`, and `get(key, time)`: which value did the key have at that time? (On LeetCode: 981, Time Based Key-Value Store. Medium.)

The times grow by themselves, so a list per key is already sorted. "The last one at or before t" is binary search:

```python title="TimeStore.py"
from bisect import bisect_right

class TimeStore:
    def __init__(self):
        self.times, self.values = {}, {}

    def put(self, key, value, time):
        self.times.setdefault(key, []).append(time)
        self.values.setdefault(key, []).append(value)

    def get(self, key, time):
        i = bisect_right(self.times.get(key, []), time)
        return self.values[key][i - 1] if i else ""

t = TimeStore()
t.put("price", "3.20", 1)
t.put("price", "3.50", 4)
print(t.get("price", 3), t.get("price", 4), repr(t.get("price", 0)))
```

```text
3.20 3.50 ''
```

This is how databases with MVCC work: several versions of a row exist at the same time, and each transaction (or, depending on the isolation level, each single statement) sees the last one that was completed before its own beginning. And `git show main@{yesterday}` asks the same question.

### The news feed

> `post(user, message)`, `follow`, `unfollow`, and `feed(user)`: the 10 newest messages of the user and all whom they follow. (On LeetCode: 355, Design Twitter. Medium.)

Each user has a list of messages, already sorted by time. "The 10 newest of k sorted lists": that is merging with a heap (lesson 23). You look at only the last message of each list, and go on in the list from which you have just taken one.

```python title="NewsFeed.py"
import heapq

class NewsFeed:
    def __init__(self):
        self.clock = 0
        self.posts = {}                       # user -> [(time, message), ...]
        self.follows = {}

    def post(self, user, message):
        self.clock += 1
        self.posts.setdefault(user, []).append((self.clock, message))

    def follow(self, user, other):
        self.follows.setdefault(user, set()).add(other)

    def unfollow(self, user, other):
        self.follows.get(user, set()).discard(other)

    def feed(self, user):
        heap = []
        for u in self.follows.get(user, set()) | {user}:
            posts = self.posts.get(u, [])
            if posts:
                time, message = posts[-1]
                heap.append((-time, message, u, len(posts) - 1))
        heapq.heapify(heap)
        result = []
        while heap and len(result) < 10:
            _, message, u, i = heapq.heappop(heap)
            result.append(message)
            if i:
                time, message = self.posts[u][i - 1]
                heapq.heappush(heap, (-time, message, u, i - 1))
        return result

f = NewsFeed()
f.post(1, "coffee is ready")
f.follow(1, 2)
f.post(2, "cakes too")
print(f.feed(1), f.feed(2))
```

```text
['cakes too', 'coffee is ready'] ['cakes too']
```

A good question for the interview: put it together **when reading** (as here), or write each message into all feeds **when posting**? The second is quicker to read, but someone with 100 million followers causes 100 million entries with each message. Large services mix both.

### One note for the whole box

> A box of numbers. `add(x)`, `add_to_all(d)`, `turn_all()` (every value becomes its negative), `smallest()`. A million commands. (Relative on LeetCode: 1622, Fancy Sequence. Hard.)

"Every value in the box changes" sounds like O(n) per command. But if **all** change in the same way, nobody has to touch them: write it on the lid. The real value is `sign * stored + offset`:

- `add_to_all(d)`: only `offset += d`.
- `turn_all()`: -(sign · stored + offset). So `sign = -sign` and `offset = -offset`.
- `add(x)`: here is the trap. The new value was **not there** during the earlier commands. So it must be stored in such a way that the note gives exactly x: calculate **backwards**, `stored = (x - offset) * sign`. (Backwards one would have to **divide** by the sign. But dividing by 1 or by -1 is the same as multiplying by it.)

```python title="NoteOnTheLid.py"
from bisect import insort

class NoteOnTheLid:
    def __init__(self):
        self.stored, self.sign, self.offset = [], 1, 0

    def add(self, x):
        insort(self.stored, (x - self.offset) * self.sign)      # calculated backwards

    def add_to_all(self, d):
        self.offset += d

    def turn_all(self):
        self.sign, self.offset = -self.sign, -self.offset

    def smallest(self):
        x = self.stored[0] if self.sign == 1 else self.stored[-1]
        return self.sign * x + self.offset

box = NoteOnTheLid()
box.add(5)
box.add(2)
box.add_to_all(10)                   # 15 and 12
box.add(1)                           # 15, 12, 1
print(box.smallest())
box.turn_all()                       # -15, -12, -1
print(box.smallest())
```

```text
1
-15
```

After turning, the smallest stored one is the **largest** real one, so the order is mirrored. (`insort` is only for short code. With a heap for each end, or a sorted structure from lesson 24, adding is O(log n) as well.)

**The signal:** "all", "every value in the box". For multiplying, the note becomes `factor * stored + offset`, and "calculated backwards" becomes a division. Modulo a prime, this is the inverse from lesson 39. It is the lazy note of a segment tree (lesson 41), with a single node.

### The most and the least frequent

> `more(key)`, `less(key)`: count up and down by 1. `most()` and `least()` return a key with the largest and the smallest counter. All in O(1). (On LeetCode: 432, All O`one Data Structure. Hard.)

A heap would be O(log n). But look at the operations: a counter only ever changes **by one**. So a key only moves to the **neighbour**. Keep a chain of groups, one group per counter, sorted by it:

```algo
title The chain of groups. The first row is the counter, below it are its keys
grid 1 3 / tea cake / milk _
names counter keys
step Two groups. least: any key from the first group. most: any key from the last one. | mark blue 0:0,1:0,2:0; green 0:1,1:1
step more("milk"): from 1 to 2. Is the next group the one for 2? No, it is 3. So put a new group in between. The neighbours are known: O(1). | grid 1 2 3 / tea milk cake | mark blue 0:0,1:0; orange 0:1,1:1; green 0:2,1:2
step more("tea"): the next group is the one for 2. Move over. Group 1 is empty now, so it is taken out of the chain. | grid 2 3 / milk cake / tea _ | mark orange 0:0,1:0,2:0; green 0:1,1:1 | note least is always at the front, without searching
```

```python title="Counters.py"
class Group:
    def __init__(self, count):
        self.count, self.keys = count, set()
        self.before = self.after = None

class Counters:
    def __init__(self):
        self.start, self.end = Group(0), Group(float("inf"))      # two guards, never empty places
        self.start.after, self.end.before = self.end, self.start
        self.group_of = {}

    def _new_after(self, group, count):
        new, after = Group(count), group.after
        group.after = after.before = new
        new.before, new.after = group, after
        return new

    def _leave(self, group, key):
        group.keys.discard(key)
        if not group.keys and group is not self.start:
            group.before.after, group.after.before = group.after, group.before

    def more(self, key):
        old = self.group_of.get(key, self.start)
        new = old.after
        if new.count != old.count + 1:
            new = self._new_after(old, old.count + 1)
        new.keys.add(key)
        self.group_of[key] = new
        self._leave(old, key)

    def less(self, key):                                          # the key must exist
        old = self.group_of.pop(key)
        if old.count > 1:
            new = old.before
            if new.count != old.count - 1:
                new = self._new_after(old.before, old.count - 1)
            new.keys.add(key)
            self.group_of[key] = new
        self._leave(old, key)

    def most(self):
        return next(iter(self.end.before.keys), "")

    def least(self):
        return next(iter(self.start.after.keys), "")

c = Counters()
for key in ("tea", "milk", "cake", "cake", "cake", "milk"):
    c.more(key)
print(c.most(), c.least())
c.less("tea")
print(c.least())
```

```text
cake tea
milk
```

First create the new group, **then** leave the old one: otherwise, the neighbour would already be gone. The two guards at the ends save all questions of the kind "is there anybody in front of me?", as with the cache at the beginning of this lesson.

## Worked example

**Problem: LFU cache.** Like LRU, but the one goes that was used **least often**. If there are several, the one among them that was used longest ago. Both operations in O(1). (On LeetCode: 460, LFU Cache. Hard.)

1. **Operations:** find by key. Increase the number of uses. Remove the one with the smallest number, and among them the oldest.
2. **First idea: a heap** by (number, time). O(log n), and the entries go stale with each use. It works, but O(1) is wanted.
3. **Observation:** the number of uses only ever grows **by 1**. So a key moves from group 3 to group 4. No sorting is needed.
4. **So, one group per number of uses,** and in each group the order of use. A group is a small LRU: a dictionary that keeps the order.
5. **Which is the smallest non-empty group?** Remember it in `least`. When does it change? If its last member moves up, it becomes `least + 1` (the member is there now). With a new key, it is 1. There is nothing else, so no searching.

```algo
title Capacity 2: put 1, put 2, get 1, put 3, get 3
grid 1 2 / _ _ / _ _
names 1_use 2_uses 3_uses
step put 1, put 2: both are new, so they stand in the group "1 use". On the left is the oldest. | mark blue 0:0,0:1 | row least: 1
step get 1: the key 1 moves to the group "2 uses". The first group is not empty, so least stays. | set 0:0=2 0:1=_ 1:0=1 | mark orange 1:0; blue 0:0 | row least: 1
step put 3: full. Who goes? The oldest one in the group `least`: the 2. | mark red 0:0; blue 1:0 | row least: 1
step The 3 is new, so it goes into the group "1 use", and least is 1. | set 0:0=3 | mark green 0:0; blue 1:0 | row least: 1
step get 3: it moves up, behind the 1. Now the group "1 use" is empty, and it was the smallest one. So least becomes 2. | set 0:0=_ 1:1=3 | mark orange 1:1; blue 1:0 | row least: 2 | note no searching
```

```python title="LFUCache.py"
from collections import OrderedDict, defaultdict

class LFUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.value, self.uses = {}, {}
        self.groups = defaultdict(OrderedDict)       # number of uses -> keys, oldest first
        self.least = 0

    def _use(self, key):
        n = self.uses[key]
        del self.groups[n][key]
        if not self.groups[n]:
            del self.groups[n]                       # otherwise empty groups pile up
            if self.least == n:
                self.least = n + 1
        self.uses[key] = n + 1
        self.groups[n + 1][key] = None

    def get(self, key):
        if key not in self.value:
            return -1
        self._use(key)
        return self.value[key]

    def put(self, key, value):
        if key in self.value:
            self._use(key)
        else:
            if len(self.value) == self.capacity:
                old, _ = self.groups[self.least].popitem(last=False)
                if not self.groups[self.least]:
                    del self.groups[self.least]
                del self.value[old], self.uses[old]
            self.uses[key] = self.least = 1
            self.groups[1][key] = None
        self.value[key] = value

c = LFUCache(2)
c.put(1, 10)
c.put(2, 20)
c.get(1)
c.put(3, 30)
print(c.get(2), c.get(3), c.get(1))
```

```text
-1 30 10
```

**Why are empty groups deleted?** One key that is read 200,000 times walks through 200,000 groups. If the empty ones stayed, a cache with a single entry would need more than 80 MB in the end. A cache that promises a fixed size must keep this promise for its own bookkeeping as well.

`popitem(last=False)` takes the oldest entry. The 2 had to go: one use, whereas the 1 had two.

6. **Check the invariant:** each key is in exactly one group, namely `uses[key]`. `least` is the smallest non-empty group. Go through `put` with a full cache, line by line: after `popitem`, the group may be empty, but then `least` is set to 1 at once.

**LRU or LFU?** LRU forgets everything after one large scan through all data (each page once, and all the useful ones are gone). LFU keeps what was popular last year. Real caches mix both. The best possible cache would throw out the entry whose next use lies **furthest in the future**. Nobody knows the future, so it cannot be built. But afterwards, with the log of a day, one can calculate how good it would have been. That is the yardstick for all others.

## Demo lab

1. Write `LRUCache` with the judge, without looking.
2. Then the random set and the store with history.
3. Compare the hit rates of LRU and LFU: 10,000 accesses, where few keys are very popular, and in between a scan over 2,000 keys once.

<details>
<summary>Solution for step 3</summary>

```python title="hits.py"
import random
from solutions.LRUCache import LRUCache
from solutions.LFUCache import LFUCache

def accesses(scan):
    r = random.Random(1)
    normal = [int(r.paretovariate(0.5)) for _ in range(10_000)]
    return normal[:5000] + (list(range(10**6, 10**6 + 2000)) if scan else []) + normal[5000:]

for scan in (False, True):
    for kind in (LRUCache, LFUCache):
        cache, hits = kind(50), 0
        keys = accesses(scan)
        for key in keys:
            if cache.get(key) != -1:
                hits += 1
            else:
                cache.put(key, 1)
        print("with scan " if scan else "normal    ", kind.__name__, f"{hits / 10_000:.1%}")
```

```text
normal     LRUCache 79.1%
normal     LFUCache 83.8%
with scan  LRUCache 78.9%
with scan  LFUCache 83.8%
```

LFU is better here, because it knows which keys are popular all the time. The scan costs LRU its whole content once, all 50 entries. That is a small loss in this example, and a large one if the cache has millions of entries.

`paretovariate` gives many small numbers and few large ones, as with popular pages. (The scan itself never hits, so the rate refers to the 10,000 normal accesses.)

</details>

## Exercises

**Recall**

1. Why does an LRU cache need two structures?
2. Why does the node store its key?
3. What is an invariant?

**Apply**

4. **Hard: LFU cache.** `python3 judge.py LFUCache`.
5. **Medium: The news feed.** `python3 judge.py NewsFeed`.
6. **Medium:** Limit the rate: at most `limit` requests per user within the last `window` seconds. `allow(user, time)` returns True or False. (Similar on LeetCode: 359 and 362)

**Troubleshoot**

7. An LRU cache grows and grows, although the chain never has more than 100 nodes. What was forgotten?
8. In a random set, `add(x)` sometimes returns False, although x was removed long ago. In `remove`, there is `del self.place[x]` first, and then `self.place[last] = i`. In which case does this go wrong?
9. In an LRU cache, the values are right, but useful entries disappear too early. `get` returns the value, and does nothing else. Explain.

**Design**

10. Entries should also expire after 60 seconds. How do you extend the LRU cache?
11. Several threads use the cache at the same time. What can go wrong with the chain, and what helps?
12. Design an "undo" and "redo" for a text editor. Which structures, which operations?

<details>
<summary>Solutions</summary>

1. The dictionary finds, but does not know the order. The chain knows it, but cannot find.
2. When throwing out, you come from the chain, and must delete the entry in the dictionary.
3. A sentence that is true before and after each operation, for example `items[place[x]] == x`.
4. See [Worked example](#worked-example).
5. See [The news feed](#the-news-feed).
6. A queue of times for each user:

   ```python title="limiter.py"
   from collections import defaultdict, deque

   class Limiter:
       def __init__(self, limit, window):
           self.limit, self.window = limit, window
           self.times = defaultdict(deque)

       def allow(self, user, time):
           q = self.times[user]
           while q and q[0] <= time - self.window:
               q.popleft()
           if len(q) == self.limit:
               return False
           q.append(time)
           return True

   limiter = Limiter(2, 10)
   print([limiter.allow("mira", t) for t in (1, 2, 3, 11, 12, 13)])
   ```

   ```text
   [True, True, False, True, True, False]
   ```

   Look at the border: at time 11, the request from time 1 no longer counts, because the window has 10 seconds and covers the times 2 to 11. That is why everything `<= time - window` is thrown out, with the equals sign.
7. Deleting the entry in the dictionary. The nodes are no longer in the chain, but the dictionary still holds them.
8. If x is the last one itself. Then `last` is x, and the entry that has just been deleted is written again. From then on, `add(x)` returns False although x is not in the list, and a second `remove(x)` throws out a wrong element or stops with an `IndexError`.
9. `get` must also count as use, so move the node to the front. As it is, this is a queue (FIFO): the one goes that came first.
10. Store the time of expiry with the value. In `get`, treat an expired entry as missing, and delete it ("lazy"). Additionally, clear up now and then: a heap by expiry time, or a few random samples, as Redis does.
11. Two threads change links at the same time, and the chain breaks or becomes a circle. A lock around each operation. For many threads: several independent caches, chosen by `hash(key)`, each with its own lock.
12. Two stacks. Each action goes onto the undo stack, and empties the redo stack. Undo takes it from the one to the other. (Lesson 13.)

    If somebody wants to go back **k steps at once**, a million times back and forth, this is too slow. Then keep one list of all states, and a **pointer** to the present one. Undo and redo only move the pointer: `now = max(0, now - k)`, `now = min(len(states) - 1, now + k)`. A new action cuts off everything behind the pointer, and then appends. For a text that only grows and shrinks at its end, a "state" need not be a copy. A few numbers are enough, such as its length and where the last piece was added.

</details>

## Break-fix scenario

Time limit: 10 minutes. The cache passes simple tests. Now and then, however, useful entries disappear from it, although nothing new was added.

```python title="broken.py"
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        if len(self.data) == self.capacity:
            self.data.popitem(last=False)
        self.data[key] = value
```

Test it with `python3 judge.py LRUCache broken/42.py`. What happens if you `put` a key that is already there, and the cache is full? And if it is not full?

<details>
<summary>Solution</summary>

Two mistakes in `put`, both with a key that **already exists**:

1. The cache is full, and nothing new is to be added, only replaced. Nevertheless one is thrown out, a useful one.
2. Replacing is a use. But `self.data[key] = value` does not change the place in the order. So the entry remains old, and goes too early.

Right: `if key in self.data: self.data.move_to_end(key)`, `elif len(self.data) == self.capacity: self.data.popitem(last=False)`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which two structures make an LRU cache with O(1)?
- Heap and list
+ Dictionary and doubly linked list
- Two stacks

? LRU with 2 places: put 1, put 2, get 1, put 3. Which key was thrown out? Type it.
= 2

? The same with a cache that throws out the one that came first (FIFO). Which key goes? Type it.
= 1

? Why a doubly linked list, and not a singly linked one?
+ To take a node out, you need the one before it
- It is quicker to read
- It needs less memory

? How do you delete from the middle of a list in O(1), if the order does not matter?
- `list.remove(x)`
+ Put the last one into the gap, and shorten the list
- Mark it as empty

? What does the random set need the list for?
+ To pick with a random number
- To keep the order
- To find elements

? "Which value was valid at time t?" What do you use?
- Hash table by time
+ Sorted list and binary search
- Stack

? In the LFU cache, a new key comes in. What is `least` afterwards? Type the number.
= 1

? A large scan reads each key exactly once. Which cache suffers more?
+ LRU
- LFU

? What should you ask first in a design problem?
- Which language
+ Which operations are needed, how often, and how quick
- How many lines
```

## Common mistakes

- **Changing only one of the two structures.**
- **Not treating "key already exists"** as a case of its own.
- **`get` without moving to the front.**
- **Capacity 1** not tested, and not asked whether 0 is possible. (The solutions here rely on at least 1. With 0, `put` would have to do nothing.)
- **Coding at once,** without a table of the operations.

## In production

- **`functools.lru_cache`** for functions. For caches with expiry: `cachetools`, or Redis for several servers.
- **Redis** does not keep an exact chain, it looks at a few random entries and throws out the oldest among them. This saves memory, and is nearly as good.
- **PostgreSQL** uses the "clock": a pointer goes round, and each page has a small counter. The Linux kernel uses several lists for new and proven pages, against the large scan.
- **Cache stampede:** if a popular entry expires, a thousand requests calculate it at once. Let one calculate, and the others wait.

## The same idea in other languages

- **[Go](/programming/go/10-interfaces/):** `container/list` gives a doubly linked list. The dictionary holds `*list.Element`.
- **[Rust](/programming/rust/16-collections/):** links in both directions are difficult with ownership. One uses indices into a `Vec`, or the crate `lru`.
- **Java:** `LinkedHashMap` with `accessOrder = true` and `removeEldestEntry` is a complete LRU cache.

## Oral questions

1. *Design an LRU cache.* Strong answer: operations, why two structures, dummies, key in the node, both cases of put. ([A cache with five places](#a-cache-with-five-places))
2. *How do you delete from a list in O(1)?* Strong answer: exchange with the last one, update the place, the case "it is the last one itself". ([The random set](#the-random-set))
3. *LRU versus LFU?* Strong answer: scan, old popularity, examples, mixtures. ([Worked example](#worked-example))
4. *How would you design the feed for millions?* Strong answer: when reading or when posting, mixture for famous users, only the newest n. ([The news feed](#the-news-feed))
5. *How do you go about a design problem?* Strong answer: table of operations, structures, invariant, check. ([Mental model](#mental-model))

## Cheat sheet

| Problem | Parts |
| --- | --- |
| LRU (146) | dictionary → node, doubly linked list |
| LFU (460) | groups by uses, each in order, `least` |
| Random set (380) | list + dictionary of places, exchange with the last |
| History (981) | sorted list per key, `bisect_right` |
| Feed (355) | list per user, heap over the last ones |
| Smallest on the stack (155) | second stack with the minimum so far |
| Running median (295) | two heaps |
| Rate limit | queue of times |
| Undo, redo | two stacks |
| Python | `OrderedDict.move_to_end(k)`, `.popitem(last=False)` |

## Primary sources

- [Python: `OrderedDict`](https://docs.python.org/3/library/collections.html#collections.OrderedDict)
- [Redis: key eviction](https://redis.io/docs/latest/develop/reference/eviction/)
- [PostgreSQL: buffer manager, the README](https://github.com/postgres/postgres/blob/master/src/backend/storage/buffer/README)

```next
You build what is missing from what is there.
"One last look behind the curtain," says the guest. "A billion visitors a day. How many **different** ones? You get 12 kilobytes of memory." Lena laughs. The guest does not. "And it may be wrong by one percent." Now Lena stops laughing too, and takes a coin out of her pocket. She throws heads, heads, heads, heads. "How often must one throw, for this to happen?"
/programming/dsa/43-structures-in-systems/ | Structures of large systems
```
