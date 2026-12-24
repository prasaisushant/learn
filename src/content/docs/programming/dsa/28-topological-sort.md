---
title: Order and circles
description: Which step comes first, what can run at the same time, how long everything takes, and how to notice that the rules contradict each other.
sidebar:
  label: Order and circles
  order: 28
---

*Tested with Python 3.14.6. Time: about 105 minutes with the lab.*

```story
23 lines for the wedding cake. Lena writes each step on a slip, and draws an arrow for each rule. "Buy eggs → mix → bake → ice → decorate."
"And where do you begin?" asks the guest.
"With the slips to which no arrow points," says Lena. "They wait for nobody." There are two: buy eggs, and find the cake tin. She does them, takes them off the table, and with them their arrows. Now others have no arrow any more.
```

```guess
? What does it mean if at some moment **every** slip that is left has an arrow pointing to it?
- That you are almost finished
+ That there is a circle: everybody waits for somebody else
- That you must begin with the shortest step
! If each one waits for another one, and you follow the arrows backwards, you will come to the same slip again at some time. Nobody can begin. This is called a deadlock, or a circular dependency.
```

## The basics first

### Rules are arrows

Each rule "a before b" is a directed link a → b. We look for an order in which all arrows point **forward**. This is called a **topological order**.

```algo
title Take what waits for nobody
node e 8,0 "eggs"
node t 8,2 "tin"
node m 36,0 "mix"
node b 60,1 "bake"
node i 90,1 "ice"
link e>m
link m>b
link t>b
link b>i
row done:
step Count for each step how many arrows point to it. eggs 0, tin 0, mix 1, bake 2, ice 1. | mark green e,t | label e=0 | label t=0 | label m=1 | label b=2 | label i=1
step Do "eggs". Its arrow to "mix" is gone: 0 left. Mixing is free now. | mark gray e; green t,m | label m=0 | row done: eggs
step Do "tin". For "bake", 1 is left. | mark gray e,t; green m | label b=1 | row done: eggs tin
step Do "mix". For "bake", 0 is left. | mark gray e,t,m; green b | label b=0 | row done: eggs tin mix
step Do "bake", then "ice". All five are done, so there was no circle. | mark gray e,t,m,b,i | label i=0 | row done: eggs tin mix bake ice | note finished
```

> Return an order that obeys all rules, or nothing if there is none. (On LeetCode: 210, Course Schedule II. Medium. 207 asks only whether it is possible.)

```python title="build_order.py"
from collections import deque

def build_order(n, rules):
    after = [[] for _ in range(n)]
    waits_for = [0] * n                     # how many must come before
    for a, b in rules:
        after[a].append(b)
        waits_for[b] += 1

    free = deque(i for i in range(n) if waits_for[i] == 0)
    order = []
    while free:
        step = free.popleft()
        order.append(step)
        for other in after[step]:
            waits_for[other] -= 1
            if waits_for[other] == 0:
                free.append(other)
    return order if len(order) == n else []

print(build_order(4, [[0, 1], [0, 2], [1, 3], [2, 3]]), build_order(2, [[0, 1], [1, 0]]))
```

```text
[0, 1, 2, 3] []
```

The last line is the check for circles, for free: whoever is in a circle never becomes free, so they never get into `order`. This method is called **Kahn's algorithm**. Cost: O(steps + rules).

There is often more than one correct order. "eggs" and "tin" can be exchanged.

:::tip[First visit?]
`build_order` is the core. If you can write it, you have solved the most important problem of this lesson. Then read "How many rounds?", "How long does it take?" and "Circles by DFS". The unknown alphabet in the worked example is a classic: try it when `build_order` is easy. All that stands under "For the second visit" can wait for weeks. Take one part per day then, in any order.
:::

## Why this matters

`apt install`, `npm install`, `make`, Terraform, systemd, a pipeline in GitLab, database migrations, the cells of a spreadsheet: each time, things depend on each other, and each time, a topological order decides what happens first.

And you know its error messages: "dependency cycle", "circular import", "Found ordering cycle on ...". Now you see what the program did: it has taken away everything that was free, and something was left over.

## Objectives

After this page you can:

- find an order for steps that depend on each other
- recognise a circle, and print it
- calculate how many rounds and how much time are needed if things run in parallel
- find all places from which no way leads into a circle
- guess the order of an unknown alphabet

## Prerequisites

- [Graphs, BFS and DFS](/programming/dsa/26-graphs/)

## Mental model

```mermaid
flowchart LR
  A["count the arrows to each node"] --> B["nodes with 0 into the line"]
  B --> C["take one, remove its arrows"]
  C --> D{"others at 0?"}
  D -->|yes| B
  D -->|line empty| E{"all taken?"}
  E -->|yes| F["order found"]
  E -->|no| G["circle"]
```

A directed graph without circles has a name: **DAG**, directed acyclic graph. You will read this word in Airflow, Spark, Terraform and Git. It only means "arrows, and nobody comes back to themselves". Every DAG has at least one node without an incoming arrow, otherwise you could go backwards for ever.

**How you recognise it:** "before", "after", "depends on", "requires", "first", and pairs of things.

## In depth

### How many rounds?

> Everything that is free may be done at the same time. How many rounds? (On LeetCode: 1136, Parallel Courses. Medium.)

The line in level-by-level form, as with the fire in lesson 27:

```python title="rounds_needed.py"
def rounds_needed(n, rules):
    after = [[] for _ in range(n)]
    waits_for = [0] * n
    for a, b in rules:
        after[a].append(b)
        waits_for[b] += 1

    now = [i for i in range(n) if waits_for[i] == 0]
    rounds = done = 0
    while now:
        rounds += 1
        done += len(now)
        following = []
        for step in now:
            for other in after[step]:
                waits_for[other] -= 1
                if waits_for[other] == 0:
                    following.append(other)
        now = following
    return rounds if done == n else -1

print(rounds_needed(4, [[0, 1], [0, 2], [1, 3], [2, 3]]))
```

```text
3
```

These are the **stages** of a pipeline: everything in `now` can run in parallel.

### How long does it take?

> Each step takes a certain time. Everything that can run in parallel does so. When is all finished? (On LeetCode: 2050, Parallel Courses III. Hard.)

A step can begin when the **last** one before it is finished. So on the way through the order, calculate for each one the time at which it is done:

```python title="shortest_time.py"
from collections import deque

def shortest_time(minutes, rules):
    n = len(minutes)
    after = [[] for _ in range(n)]
    waits_for = [0] * n
    for a, b in rules:
        after[a].append(b)
        waits_for[b] += 1

    begin = [0] * n                          # earliest possible beginning
    free = deque(i for i in range(n) if waits_for[i] == 0)
    end = 0
    while free:
        step = free.popleft()
        done = begin[step] + minutes[step]
        end = max(end, done)
        for other in after[step]:
            begin[other] = max(begin[other], done)
            waits_for[other] -= 1
            if waits_for[other] == 0:
                free.append(other)
    return end

print(shortest_time([3, 2, 5], [[0, 2], [1, 2]]))
```

```text
8
```

```algo
title A pipeline on a clock. One column is one minute
grid # # # # _ _ _ _ _ / # _ _ _ _ _ _ _ _ / _ _ _ _ # # # _ _ / _ _ _ _ # # _ _ _ / _ _ _ _ _ _ _ # #
names build lint test image deploy
cols 0 1 2 3 4 5 6 7 8
step build (4 minutes) and lint (1) wait for nobody. Both begin at 0. | mark blue 0:0-0:3,1:0
step test (3) and image (2) wait for build. Both begin at 4. | mark gray 0:0-0:3,1:0; blue 2:4-2:6,3:4-3:5
step deploy (2) waits for lint, test and image. The last of them is test, finished after 7. | mark gray 0:0-0:3,1:0,2:4-2:6,3:4-3:5; blue 4:7-4:8
step Who decided the time? Go back from the end: deploy waited for test, and test waited for build. 4 + 3 + 2 = 9. | mark red 0:0-0:3,2:4-2:6,4:7-4:8; gray 1:0,3:4-3:5
step Make image twice as quick: still 9. Make test one minute quicker: 8. | mark red 0:0-0:3,2:4-2:6,4:7-4:8; gray 1:0,3:4-3:5 | note critical path: build, test, deploy
```

The longest chain that decides the time is called the **critical path**. The program finds it if you note, for each step, **which** one before it gave the largest `done`. Then go back from the step that is finished last, just as you print a way in lesson 26. If your pipeline takes 40 minutes, it is useless to speed up a job that does not lie on it. That is the most useful sentence of this lesson for your daily work.

It is already dynamic programming (lesson 34): the topological order guarantees that everything you need is calculated before you need it.

**Why does the longest way work here at all?** Only because there are no circles. Then there is an order, and "the longest way to me" depends only on nodes before me. In a graph **with** circles, one would have to remember which nodes have already been used. "The longest way that visits no place twice" is one of the problems for which nobody knows a quick method (it is NP-hard).

### Circles by DFS, and print them

Sometimes you want to **see** the circle. For this, a walk in depth is better. But one tick is not enough here. Look:

```algo
title Two ways to d are not a circle
node a 10,1 "a"
node b 45,0 "b"
node c 45,2 "c"
node d 85,1 "d"
link a>b
link a>c
link b>d
link c>d
step The walk goes a, b, d. d is finished, b is finished. | mark blue a; green b,d
step Then a, c, and from c to d. d has a tick already. Is this a circle? | mark blue a,c; green b,d | edge orange c-d
step No! d is not on the way on which we are standing now (a, c). It is only finished already. | mark blue a,c; green b,d
```

So three colours are needed:

- **white:** never seen
- **grey:** I am on the way through it right now
- **black:** finished, with everything behind it

Whoever meets a **grey** node has found a circle. It consists of the piece of the current way from there on:

```python title="find_circle.py"
def find_circle(after):
    colour = dict.fromkeys(after, "white")
    way = []

    def walk(node):
        colour[node] = "grey"
        way.append(node)
        for other in after[node]:
            if colour[other] == "grey":
                return way[way.index(other):] + [other]
            if colour[other] == "white":
                circle = walk(other)
                if circle:
                    return circle
        way.pop()
        colour[node] = "black"
        return None

    for node in after:
        if colour[node] == "white":
            circle = walk(node)
            if circle:
                return circle
    return None

print(find_circle({"app": ["db", "cache"], "db": ["config"], "cache": ["config"], "config": []}))
print(find_circle({"app": ["db"], "db": ["config"], "config": ["app"]}))
```

```text
None
['app', 'db', 'config', 'app']
```

`dict.fromkeys(after, "white")` makes a dictionary with the same keys, and `"white"` for each. A good error message shows the circle, and not only "there is one".

If you write down each node when it turns black, and turn the list around, you also get a topological order. Why? A node turns black only when **everything behind it** is black. So it is written down after all that depend on it. Turned around, it stands before them. For the picture with a, b, c and d: the nodes turn black in the order d, b, c, a. Turned around: a, c, b, d. That is the second common method.

(In an **undirected** graph, one tick is enough, as in lesson 26. There, each link is seen from both ends. So a ticked node, other than the one you just came from, always means a circle: when such a link is met for the first time, its other end still lies on the present way. In a directed graph, you can also meet a finished node by a side road, and that is no circle. That is why three colours are needed here.)

(Whoever searches in depth and writes down the time of entering can name all four kinds of arrows. *Tree*: to a white node. *Back*: to a grey one, and only this kind means a circle. *Forward*: to a black one that was entered after me. *Cross*: to a black one that was entered before me.)

### Safe places

> From which nodes does **every** way come to an end? (On LeetCode: 802, Find Eventual Safe States. Medium.)

A node is safe if all its successors are safe. A node without successors is safe. Do you see it? It is Kahn's method **backwards**: begin with those that have no **outgoing** arrow, and remove their incoming ones:

```python title="safe_nodes.py"
from collections import deque

def safe_nodes(near):
    before = [[] for _ in near]
    open_ways = [len(ways) for ways in near]
    for a, ways in enumerate(near):
        for b in ways:
            before[b].append(a)
    line = deque(i for i, count in enumerate(open_ways) if count == 0)
    safe = []
    while line:
        node = line.popleft()
        safe.append(node)
        for other in before[node]:
            open_ways[other] -= 1
            if open_ways[other] == 0:
                line.append(other)
    return sorted(safe)

print(safe_nodes([[1, 2], [2, 3], [5], [0], [5], [], []]))
```

```text
[2, 4, 5, 6]
```

**Is it the only possible order?** Exactly if in the finished order each two **neighbours** are joined by an arrow. If two neighbours are not, you may swap them. (With Kahn: there must never be more than one node ready.)

## Worked example

**Problem: An unknown alphabet.** The words are sorted, in an alphabet that you don't know: `wrt, wrf, er, ett, rftt`. In which order do the letters stand? `wertf`. (On LeetCode: 269, Alien Dictionary. Hard.)

1. **What does one pair of neighbouring words tell me?** Compare `wrt` and `wrf`: the first **different** letter decides. t before f. The letters after it say nothing.
2. **All pairs:** wrt/wrf: t → f. wrf/er: w → e. er/ett: r → t. ett/rftt: e → r.
3. **These are arrows.** w → e → r → t → f. A topological order!
4. **Traps:**
   - Letters without any rule must be in the answer as well. So collect all letters first.
   - `abc` before `ab` is impossible in every alphabet: the shorter one must come first. Return nothing.
   - A circle: a contradiction. Return nothing.
   - The same rule twice (t → f from two pairs) must not be counted twice. So take sets.

```python title="letter_order.py"
from collections import deque

def letter_order(words):
    after = {c: set() for word in words for c in word}
    waits_for = dict.fromkeys(after, 0)
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a != b:
                if b not in after[a]:
                    after[a].add(b)
                    waits_for[b] += 1
                break
        else:
            if len(first) > len(second):
                return ""

    free = deque(c for c in after if waits_for[c] == 0)
    order = []
    while free:
        c = free.popleft()
        order.append(c)
        for other in after[c]:
            waits_for[other] -= 1
            if waits_for[other] == 0:
                free.append(other)
    return "".join(order) if len(order) == len(after) else ""

print(letter_order(["wrt", "wrf", "er", "ett", "rftt"]), repr(letter_order(["abc", "ab"])))
```

```text
wertf ''
```

- `zip(words, words[1:])` gives all neighbouring pairs.
- `for ... else`: the part after `else` runs only if the loop was **not** left with `break`. So here: no different letter was found, and one word is the beginning of the other.

5. **Cost:** O(number of all letters).

In the interview, the difficult part is not the order. It is to see the arrows. Take the first two words, and say aloud what they tell you.

## For the second visit

### How much time do the others have?

Walk through the order once more, **backwards**. A job must be finished at the latest when the first of its followers has to begin: `latest end = the smallest latest start of all followers` (or the end of the project). The difference between the latest and the earliest start is the **slack**. Whoever has slack 0 lies on the critical path:

```python title="slack.py"
from solutions.build_order import build_order

def slack(minutes, rules):
    n = len(minutes)
    before, after = [[] for _ in range(n)], [[] for _ in range(n)]
    for a, b in rules:
        after[a].append(b)
        before[b].append(a)
    order = build_order(n, rules)
    start = [0] * n
    for x in order:                                      # forwards: the earliest start
        start[x] = max((start[p] + minutes[p] for p in before[x]), default=0)
    end = max(start[x] + minutes[x] for x in range(n))
    latest = [0] * n
    for x in reversed(order):                            # backwards: the latest start
        latest[x] = min((latest[f] for f in after[x]), default=end) - minutes[x]
    return [latest[x] - start[x] for x in range(n)]

#       build lint test image deploy
print(slack([4, 1, 3, 2, 2], [[0, 2], [0, 3], [1, 4], [2, 4], [3, 4]]))
```

```text
[0, 6, 0, 1, 0]
```

Lint may begin up to 6 minutes later, image 1 minute later, without anybody noticing.

### From the outside to the middle

Kahn's idea also works in a tree without directions. Take away all leaves, then all new leaves, and so on. What is left at the end, one or two nodes, is the **middle** of the tree: the best place for a root if the tree is to be as low as possible. (On LeetCode: 310, Minimum Height Trees. Medium.)

```algo
title Peel the tree from the outside
node a 5,0 "0"
node b 27,0 "1"
node c 50,0 "2"
node d 72,0 "3"
node e 95,0 "4"
node f 50,1 "5"
link a b
link b c
link c d
link d e
link c f
step The leaves are the nodes with only one neighbour: 0, 4 and 5. | mark orange a,e,f
step Take them away. Now 1 and 3 are leaves. | mark gray a,e,f; orange b,d
step Take these away, too. One node is left: the middle. | mark gray a,e,f,b,d; green c | note root 2: the tree is 2 high
```

**Why is that the best root?** Look at the longest way in the tree, here from 0 to 4. Each round takes away exactly one node at each of its two ends. So its middle remains: one node, or two if it has an even number of nodes. And no root can do better, because from every root, one must reach both ends of this longest way.

```python title="middle_places.py"
def middle_places(n, links):
    near = [set() for _ in range(n)]
    for a, b in links:
        near[a].add(b)
        near[b].add(a)
    leaves, left = [x for x in range(n) if len(near[x]) <= 1], n
    while left > 2:
        left -= len(leaves)
        new = []
        for leaf in leaves:
            other = near[leaf].pop()                 # its only neighbour
            near[other].remove(leaf)
            if len(near[other]) == 1:
                new.append(other)
        leaves = new
    return sorted(leaves)

print(middle_places(6, [[0, 1], [1, 2], [2, 3], [3, 4], [2, 5]]), middle_places(4, [[0, 1], [1, 2], [2, 3]]))
```

```text
[2] [1, 2]
```

### At most one arrow leaves each node

This is a special case that comes up often: "each person has one favourite", "each place sends you to one other place". Then every group looks simple: at most **one ring**, and chains that lead into it:

```algo
title Everybody points to one other
node a 20,0 "0"
node b 50,0 "1"
node c 35,1 "2"
node d 5,1 "3"
node e 80,0 "4"
node f 80,1 "5"
link a>b
link b>c
link c>a
link d>a
link e>f
step Begin at 0, and count the steps: 0 at step 1, 1 at step 2, 2 at step 3. | mark blue a,b,c | label a=1 b=2 c=3
step From 2, the arrow leads to 0. It was visited in THIS walk, at step 1. So a ring: 4 - 1 = 3 long. | mark green a,b,c | edge green a-b b-c c-a | label a=1 b=2 c=3
step Begin at 3, step 4. The arrow leads to 0. It has a number, but from an earlier walk. So no new ring. | mark blue d; gray a,b,c | label a=1 b=2 c=3 d=4
step 4 and 5: the way ends. No ring here. | mark blue e,f; gray a,b,c,d | label a=1 b=2 c=3 d=4 e=5 f=6 | note longest ring: 3
```

So keep one counter that runs on through all walks. If you meet a number that is at least as large as the one at which **this** walk began, you have found a new ring, and its length is a subtraction. (On LeetCode: 2360, Longest Cycle in a Graph. Hard. Relative: 2127.)

```python title="longest_ring.py"
def longest_ring(target):                      # target[i]: where the arrow of i leads, or -1
    seen_at = [0] * len(target)                # 0: not visited yet
    now, best = 1, -1
    for start in range(len(target)):
        node, began = start, now
        while node != -1 and seen_at[node] == 0:
            seen_at[node] = now
            now += 1
            node = target[node]
        if node != -1 and seen_at[node] >= began:
            best = max(best, now - seen_at[node])
    return best

print(longest_ring([1, 2, 0, 0, 5, -1]), longest_ring([1, 2, -1]))
```

```text
3 -1
```

Each node gets its number once: O(n). (Lesson 12 has the same for a single start.)

(Count also how many arrows **arrive** at each node. If it is exactly one everywhere, the graph consists only of pure rings. Question of this kind: "how few arrows must be changed so that everything becomes one single ring?" Each node can keep one arriving arrow. So change one for each node at which nobody arrives, and one more for each pure ring, because it must be opened. If it is already one single ring: 0.)

### What if one task disappears?

"How long would the pipeline take without `test`? And without `build`?", for **each** task. (With its arrows gone, whoever waited for it need not wait for it any more.) Calculating everything anew for each task costs O(n · (n + arrows)). Better: calculate two numbers for each task, once. (The tasks and minutes are the ones from [How long does it take?](#how-long-does-it-take))

- `upto[v]`: the longest chain that **ends** with v, v included. For the pipeline: build 4, lint 1, test 7, image 6, deploy 9.
- `onward[v]`: the longest chain that **begins** with v. build 9, lint 3, test 5, image 4, deploy 2.

Now write the tasks down in topological order: build, lint, test, image, deploy. Which chains are left without `test`? Only three kinds:

1. Chains that lie completely **in front of** test in this order: the largest `upto` there, 4.
2. Chains that lie completely **behind** it: the largest `onward` there, 4 (image, deploy).
3. Chains that **jump over** it with one arrow a → b: `upto[a] + onward[b]`. build → image gives 4 + 4 = 8, lint → deploy 1 + 2 = 3.

So without test, 8 minutes. While v moves from left to right, arrows begin and end, and I always need the largest running one: a heap with lazy deletion (lesson 23).

```python title="without_each.py"
import heapq
from solutions.build_order import build_order

def without_each(minutes, rules):                # rule [a, b]: a before b
    n = len(minutes)
    after = [[] for _ in range(n)]
    for a, b in rules:
        after[a].append(b)
    order = build_order(n, rules)
    place = {v: i for i, v in enumerate(order)}

    begin, onward = [0] * n, [0] * n             # begin: the earliest possible beginning
    for v in order:
        for w in after[v]:
            begin[w] = max(begin[w], begin[v] + minutes[v])
    upto = [begin[v] + minutes[v] for v in range(n)]
    for v in reversed(order):
        onward[v] = minutes[v] + max((onward[w] for w in after[v]), default=0)

    behind = [0] * (n + 1)                       # the largest onward from this place on
    for i in range(n - 1, -1, -1):
        behind[i] = max(behind[i + 1], onward[order[i]])

    result, front, jumps = [0] * n, 0, []
    for i, v in enumerate(order):
        while jumps and jumps[0][1] <= i:        # these arrows have already ended
            heapq.heappop(jumps)
        over = -jumps[0][0] if jumps else 0
        result[v] = max(front, behind[i + 1], over)
        front = max(front, upto[v])
        for w in after[v]:
            heapq.heappush(jumps, (-(upto[v] + onward[w]), place[w]))
    return result

#        build lint test image deploy
print(without_each([4, 1, 3, 2, 2], [[0, 2], [0, 3], [1, 4], [2, 4], [3, 4]]))
```

```text
[5, 9, 8, 9, 7]
```

Without build, only 5 minutes are left: this is the job that pays off most.

### Games that can go round in circles

> Two players move a stone along the arrows, in turns. Whoever cannot move loses. Both play perfectly. Who wins from which place? There may be circles, so a game can also go on for ever: a draw. (Relatives on LeetCode: 913, Cat and Mouse; 1728. Hard.)

In "Cat and Mouse", two figures move. How does this become one stone? A place of the stone is there the **whole situation**: (where is the mouse, where is the cat, whose turn is it). An arrow is one move. The certain ends are "mouse in its hole" and "cat has caught the mouse". Then everything goes on as follows.

Without circles, a table is enough ([lesson 37](/programming/dsa/37-dp-advanced/#games)): I win if one of my moves leads to a place at which the other one loses. With circles, there is no order in which to fill the table. So begin where everything is certain, at the **end**, and go backwards, like Kahn:

- A place without an arrow: **lost**.
- Whoever has an arrow to a lost place: **won**, at once.
- Whoever has an arrow to a won place has one hope less. Count down. When **all** arrows lead to won places: **lost**.
- Whatever is never decided is a **draw**: there, one can always avoid losing by going round in circles.

```algo
title Who is next at this place?
node a 5,0 "a"
node b 35,0 "b"
node c 65,0 "c"
node d 95,0 "d"
node e 35,1.4 "e"
node f 5,1.4 "f"
link a>b
link b>c
link c>d
link e>b
link e>f
link f>e
step d has no arrow: lost. | mark red d
step c can move to d: won. | mark green c; red d
step b can only move to c, a won place. No hope is left: lost. | mark red d,b; green c
step a and e can move to b, a lost place: both won. | mark red d,b; green c,a,e
step f can only move to e: lost. | mark red d,b,f; green c,a,e | note without the arrow from e to b, e and f would be a draw
```

```python title="stone_game.py"
from collections import deque

def stone_game(after):
    n = len(after)
    before, open_moves = [[] for _ in range(n)], [len(row) for row in after]
    for a, row in enumerate(after):
        for b in row:
            before[b].append(a)
    result = ["draw"] * n
    line = deque(x for x in range(n) if open_moves[x] == 0)
    for x in line:
        result[x] = "lost"
    while line:
        x = line.popleft()
        for p in before[x]:                          # who can move to x?
            if result[p] != "draw":
                continue
            if result[x] == "lost":
                result[p] = "won"
                line.append(p)
            else:
                open_moves[p] -= 1
                if open_moves[p] == 0:
                    result[p] = "lost"
                    line.append(p)
    return result

print(stone_game([[1], [2], [3], [], [1, 5], [4]]))      # a b c d e f
print(stone_game([[1], [2], [3], [], [5], [4]]))         # without the arrow from e to b
```

```text
['won', 'lost', 'won', 'lost', 'won', 'lost']
['won', 'lost', 'won', 'lost', 'draw', 'draw']
```

### Is the place of a task fixed?

"Is this the **only** possible order?" is quickly answered: at every moment, only one is free. A finer question: "**which tasks** stand at the same place in every possible order?" The task x has a fixed place exactly if everybody else must come before it or after it, directly or through others. So: number of all predecessors + number of all successors = n - 1.

For this, we need the set of **all** predecessors of each node. Walk through the topological order, and hand on everything that you have:

```python title="fixed_places.py"
from solutions.build_order import build_order

def fixed_places(n, rules):
    after = [[] for _ in range(n)]
    for a, b in rules:
        after[a].append(b)
    before = [set() for _ in range(n)]                  # before[x]: all who must come before x
    for a in build_order(n, rules):
        for b in after[a]:
            before[b] |= before[a] | {a}                # everybody before a, and a itself
    known = [len(group) for group in before]            # predecessors ...
    for group in before:
        for y in group:
            known[y] += 1                               # ... and successors
    return [x for x in range(n) if known[x] == n - 1]

print(fixed_places(4, [[0, 1], [0, 2], [1, 3], [2, 3]]))
```

```text
[0, 3]
```

Never add up the **numbers** of predecessors: with two ways to the same node, it would be counted twice. A union of sets counts it once. (`|` is the union of two sets.) If the sets become large, store each one in a single large number, with one bit per node: `|` then handles 64 nodes in one step. [Lesson 38](/programming/dsa/38-bits/#a-number-as-a-set) shows how.

### Two different meanings of "the small ones first"

If several orders are possible, a problem often asks for a certain one. Two wishes sound the same, and are not:

1. **The order that comes first in a dictionary:** the first place gets the smallest possible number, then the second place, and so on. Take a heap in place of the line, and always take the **smallest free** task.
2. **Task 0 as early as possible, then task 1 as early as possible, and so on.** Here the question is not "who stands at the first place?", but "where does task 0 stand?"

One rule is enough to see the difference: 3 before 0.

| Wish | Order | |
| --- | --- | --- |
| First in the dictionary | 1 2 3 0 | 1 is free and smaller than 3 |
| Task 0 as early as possible | 3 0 1 2 | the 0 only waits for the 3 |

For the second wish, "take the smallest free one" does not see that the 3 is urgent. But look from the **back**: who may stand at the very last place? Somebody whom nobody waits for. Of these, take the one with the **largest** number, because the large numbers are the ones that should wait. So turn all arrows round, always take the largest free one, and fill the places from the back:

```python title="early_as_possible.py"
import heapq

def early_as_possible(n, rules):                      # [a, b]: a before b
    before, waiting = [[] for _ in range(n)], [0] * n
    for a, b in rules:
        before[b].append(a)
        waiting[a] += 1                               # b must be placed (further back) first
    free = [-x for x in range(n) if waiting[x] == 0]  # nobody waits for these
    heapq.heapify(free)
    order = []
    while free:
        x = -heapq.heappop(free)
        order.append(x)
        for a in before[x]:
            waiting[a] -= 1
            if waiting[a] == 0:
                heapq.heappush(free, -a)
    return order[::-1]

print(early_as_possible(4, [[3, 0]]), early_as_possible(5, [[4, 1], [2, 0]]))
```

```text
[3, 0, 1, 2] [2, 0, 4, 1, 3]
```

**The signal:** "the smallest number as early as possible" or "number the nodes so that node 0 gets the smallest possible number". One of the [interview tasks](/programming/dsa/96-interview-tasks/) uses it.

### Two more

- **The free ones may be taken in any order.** So the line in Kahn's method can be a heap ("the smallest first"), or one pile per machine: work on the present machine until its pile is empty, and only then change. Taking a free task of the present machine at once never does harm.
- **An arrow is new. Is the order still right?** For u → v, nothing must be done if u already stands before v. Otherwise only the part between the two is wrong: search from v, only within this part. If you find u, there is a circle. If not, move everything found behind u.
## Demo lab

1. Solve `build_order`, `rounds_needed` and `shortest_time` with the judge.
2. The command `tsort` does the same. Try it:

   ```bash
   printf 'eggs mix\nmix bake\ntin bake\nbake ice\n' | tsort
   ```

   Each line is a pair "a before b". Then add `ice eggs`, and read the message.
3. Python has it in its library. Run this:

   ```python title="graphlib_demo.py"
   from graphlib import TopologicalSorter, CycleError

   waits_for = {"mix": {"eggs"}, "bake": {"mix", "tin"}, "ice": {"bake"}}
   print(list(TopologicalSorter(waits_for).static_order()))
   waits_for["eggs"] = {"ice"}
   try:
       list(TopologicalSorter(waits_for).static_order())
   except CycleError as error:
       print("circle of", len(error.args[1]) - 1)
   ```

   In a `CycleError`, `args[1]` is the list with the circle. Its first name stands in it again at the end, so we subtract 1. Here, each key names what it **waits for**. So the arrows are stored the other way round.

<details>
<summary>What you should see</summary>

`tsort` prints one step per line, in an allowed order. With a circle, it writes `tsort: -: input contains a loop:` and the names in it, and still prints all.

The Python program prints an order that ends with `bake`, `ice`, and then `circle of 4`: eggs, mix, bake, ice.

In your own programs use `graphlib`. In interviews, write it yourself.

</details>

## Exercises

**Recall**

1. Which steps can be done first?
2. How does Kahn's method notice a circle?
3. Why do you need three colours for DFS in directed graphs?

**Apply**

4. **Medium: Safe places.** `python3 judge.py safe_nodes`.
5. **Hard: Unknown alphabet.** `python3 judge.py letter_order`.
6. Is there exactly **one** correct order? Return True or False. (On LeetCode in similar form: 444. Medium.)

**Troubleshoot**

7. `build_order` returns the steps exactly the wrong way round. In the problem on LeetCode, `[a, b]` means "to take a, you must first take b". What do you change?
8. A program reports a circle in the graph a → b, a → c, b → d, c → d. Why? What is wrong?
9. In `letter_order`, the same rule t → f is counted twice. What happens then?

**Design**

10. Your pipeline has 30 jobs with dependencies. It takes 40 minutes. Which jobs do you make faster first?
11. Python complains: `ImportError: cannot import name ... (most likely due to a circular import)`. Which three ways out are there?
12. A spreadsheet: when a cell changes, all cells that depend on it must be calculated again, each one only once. How?

<details>
<summary>Solutions</summary>

1. Those to which no arrow points.
2. At the end, fewer steps are in the order than exist. Whoever is in a circle, or behind one, never gets to 0.
3. With one tick, "already finished" and "on the current way" look the same. Only the second is a circle.
4. See [Safe places](#safe-places).
5. See [Worked example](#worked-example).
6. There is exactly one if there is never more than one free step at the same time:

   ```python title="only_one.py"
   def only_one(n, rules):
       after = [[] for _ in range(n)]
       waits_for = [0] * n
       for a, b in rules:
           after[a].append(b)
           waits_for[b] += 1
       free = [i for i in range(n) if waits_for[i] == 0]
       done = 0
       while free:
           if len(free) > 1:
               return False
           step = free.pop()
           done += 1
           for other in after[step]:
               waits_for[other] -= 1
               if waits_for[other] == 0:
                   free.append(other)
       return done == n

   print(only_one(3, [[0, 1], [1, 2]]), only_one(3, [[0, 1], [0, 2]]))
   ```

   ```text
   True False
   ```

7. The direction: `for a, b in rules: after[b].append(a); waits_for[a] += 1`. Always draw one example first: who comes before whom?
8. It has only one tick instead of three colours. d is reached a second time, but it is finished. This is not a circle.
9. `waits_for["f"]` is 2, but `after["t"]` is a set and holds f only once. So f never gets to 0, and a circle is reported that does not exist.
10. Only those on the critical path: the chain of jobs with the largest sum. If you make it shorter, another chain may become the longest. Then look again.
11. Put the common part into a third module on which both depend. Or import inside the function that needs it, so later. Or turn the dependency around: hand over the needed thing as an argument. (And with locks: two threads wait for each other only if a circle of waiting arises. If **all** threads take their locks in the same fixed order, for example by number, then along each chain of waiting the numbers only grow. So the chain can never close to a circle.)
12. Walk from the changed cell along the arrows, collect all that depend on it, bring only these into topological order, and calculate them in this order. Cells that are calculated too early would work with old values.

</details>

## Break-fix scenario

Time limit: 10 minutes. A deployment tool calculates how many minutes a roll-out takes. For steps `[3, 2, 5]` and the rules `[[0, 2], [1, 2]]`, step 2 waits for both others, and the right answer is 8. The program says 7.

```python title="broken.py"
from collections import deque

def shortest_time(minutes, rules):
    n = len(minutes)
    after = [[] for _ in range(n)]
    waits_for = [0] * n
    for a, b in rules:
        after[a].append(b)
        waits_for[b] += 1
    begin = [0] * n
    free = deque(i for i in range(n) if waits_for[i] == 0)
    end = 0
    while free:
        step = free.popleft()
        done = begin[step] + minutes[step]
        end = max(end, done)
        for other in after[step]:
            begin[other] = done
            waits_for[other] -= 1
            if waits_for[other] == 0:
                free.append(other)
    return end
```

Test it with `python3 judge.py shortest_time broken/28.py`. For which of the two steps does step 2 wait here?

<details>
<summary>Solution</summary>

`begin[other] = done` overwrites. So the one that was handled **last** counts (2 minutes), and not the one that takes longest (3 minutes). It must be `max(begin[other], done)`: you can only begin when **all** are finished.

With the steps `[2, 3, 5]`, the example would have been right by accident: then the longer one is handled last. That is why the judge uses random tests.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Rules: 0 → 1, 1 → 2. Which step comes first? Type the number.
= 0

? What does "topological order" mean?
- Sorted by size
+ All arrows point forward
- The shortest way

? When is there no such order?
- If two steps are free at the same time
+ If there is a circle
- If a step has no rule

? What does DAG stand for?
+ A directed graph without circles
- A graph with weights
- A tree

? 5 steps, no rules, everything may run in parallel. How many rounds? Type the number.
= 1

? A takes 4 minutes, B takes 6. C takes 1 and waits for both. After how many minutes is all finished? Type the number.
= 7

? You meet a node with a tick in a directed graph. What does this mean?
- A circle, for certain
+ A circle only if the node lies on the current way
- Nothing, ever

? `wrt` stands directly before `wrf`. What do you know?
- w before r
+ t before f
- Nothing

? What does Kahn's method cost?
+ O(steps + rules)
- O(steps²)
- O(steps * log rules)

? What must you make faster so that a pipeline is finished earlier?
- The longest job
+ A job on the critical path
- All jobs
```

## Common mistakes

- **Arrows the wrong way round.** Draw one rule before you write.
- **Not checking at the end** whether all steps were done.
- **One tick instead of three colours** when searching circles by DFS.
- **Counting the same rule twice.**
- **`done` instead of `max`** for the earliest beginning.

## In production

- **`make -j8`, Terraform, Bazel, GitLab (`needs:`)** work through a DAG and run everything that is free in parallel.
- **systemd** orders services by `After=`. With `systemd-analyze critical-chain`, it shows the critical path of the boot. ([Linux course](/linux/))
- **Database migrations** and Airflow are DAGs. So is the history of Git: each commit points to its parents, never forward.
- **Deadlocks:** databases search for circles in the graph "who waits for whom", and stop one of them.

## The same idea in other languages

- **[Go](/programming/go/13-packages-and-modules/):** circular imports are forbidden. The compiler says `import cycle not allowed`. You feel the DAG every day.
- **[Rust](/programming/rust/16-collections/):** the package `petgraph` has `toposort`.
- **SQL:** `WITH RECURSIVE` can follow dependencies. Since PostgreSQL 14, `CYCLE` finds circles.

## Oral questions

1. *Bring steps with dependencies into an order.* Strong answer: count the arrows, take the free ones, check the number at the end. ([Rules are arrows](#rules-are-arrows))
2. *How do you find a circle in a directed graph?* Strong answer: something is left with Kahn; or three colours, grey means circle; why one tick is not enough. ([Circles by DFS](#circles-by-dfs-and-print-them))
3. *What is the critical path?* Strong answer: longest chain, earliest beginning is a maximum, what it means for a pipeline. ([How long does it take](#how-long-does-it-take))
4. *How do you find the order of an unknown alphabet?* Strong answer: first difference of neighbouring words, arrows, the three traps. ([Worked example](#worked-example))
5. *Where have you met a DAG?* Strong answer: builds, Terraform, Git, spreadsheets, with one concrete error message. ([Why this matters](#why-this-matters))

## Cheat sheet

| Task | Code |
| --- | --- |
| Build | `after[a].append(b)`, `waits_for[b] += 1` |
| Begin | All with `waits_for == 0` |
| Step | Take, for each `other`: `waits_for -= 1`, at 0 into the line |
| Circle? | `len(order) < n` |
| Rounds | Level by level |
| Time | `begin[other] = max(begin[other], done)` |
| Print the circle | DFS, white, grey, black, meet grey |
| Safe | The same backwards, from the dead ends |
| Library | `graphlib.TopologicalSorter`, command `tsort` |
| Cost | O(nodes + links) |

## Primary sources

- [Python: `graphlib`](https://docs.python.org/3/library/graphlib.html)
- [GNU coreutils: `tsort`](https://www.gnu.org/software/coreutils/manual/html_node/tsort-invocation.html)
- [`systemd-analyze(1)`](https://man7.org/linux/man-pages/man1/systemd-analyze.1.html)

```next
You bring steps into order, see circles, and know which chain decides the time.
The cake must go to the wedding, across the whole city. "Fewest crossings: past the bakery," says Lena. The driver shakes their head. "There is a traffic jam. Forty minutes for one single street. I would rather take seven small ones." Lena looks at her BFS. It has never heard of minutes.
/programming/dsa/29-shortest-paths/ | Shortest paths
```
