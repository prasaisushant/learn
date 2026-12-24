---
title: Union-find and spanning trees
description: Who belongs together, while new connections keep coming. Union-find in fifteen lines, the cheapest network, and accounts that belong to one person.
sidebar:
  label: Union-find
  order: 30
---

*Tested with Python 3.14.6. Time: about 105 minutes with the lab.*

```story
Cable after cable, the cheapest first. "House 3 to house 7," says Lena. "Are they connected already?" She follows the lines on the plan with her finger. With each new cable, this takes longer.
"Give each group a boss," says the guest from table 7. "Ask each of the two houses: who is your boss? If both say the same name, they are connected."
"And if two groups join?"
"Then one boss gets a boss."
```

```guess
? Two groups with 1,000 houses each are joined. How many houses must be told about it?
- All 2,000
- 1,000
+ One: the boss of one of the groups
! All others still answer "my boss is Ana". And Ana now says "my boss is Ben". One change is enough. Whoever wants to know the boss asks a little further.
```

## The basics first

### Bosses

**Union-find** (also called disjoint set union, DSU) knows two actions:

- **find(a):** who is the boss of all in a's group?
- **join(a, b):** put the two groups together.

For each node, it stores only one thing: its direct boss. The top boss is their own boss.

```algo
title Everybody has a boss
array 0 1 2 3 4 5
names node
row boss: 0 1 2 3 4 5
step In the beginning, each one is their own boss: six groups. | mark blue 0-5
step join(0, 1): the boss of 1 is now 0. | mark green 0,1 | row boss: 0 0 2 3 4 5
step join(2, 3), join(4, 3): the boss of 3 is 2, so 4 also gets the boss 2. | mark green 0,1; orange 2,3,4 | row boss: 0 0 2 2 2 5
step join(1, 4): find(1) = 0, find(4) = 2. Only the 0 gets a new boss: 2. | mark orange 0-4 | row boss: 2 0 2 2 2 5
step find(1): 1 says 0, 0 says 2, 2 says 2. So the boss is 2. On the way, 1 notes the 2 directly: next time, it is one step. | mark orange 0-4; blue 5 | row boss: 2 2 2 2 2 5 | note find(1) = 2, two groups are left
```

```python title="UnionFind.py"
class UnionFind:
    def __init__(self, n):
        self.boss = list(range(n))
        self.size = [1] * n
        self.count = n

    def find(self, a):
        while self.boss[a] != a:
            self.boss[a] = self.boss[self.boss[a]]      # shorten the way
            a = self.boss[a]
        return a

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.boss[b] = a                                # the smaller one goes below the larger one
        self.size[a] += self.size[b]
        self.count -= 1
        return True

    def same(self, a, b):
        return self.find(a) == self.find(b)

    def groups(self):
        return self.count

if __name__ == "__main__":
    u = UnionFind(6)
    print(u.join(0, 1), u.join(2, 3), u.join(1, 3), u.join(0, 2))
    print(u.same(0, 3), u.same(0, 5), u.groups())
```

```text
True True True False
True False 3
```

Two small tricks make it so quick:

1. **The smaller group goes below the larger one.** So the chains of bosses stay short: at most log n. Why? A node gets one step further away from the top only when its group is the smaller one. Then its new group is at least twice as large. From 1 to n, you can double only log n times.
2. **Shorten the way** (path compression). While searching, each one gets the boss of their boss. The next question is then faster:

   ```algo
   title find(4) in a chain
   array 0 1 2 3 4
   row boss: 0 0 1 2 3
   step A bad chain: 4 says 3, 3 says 2, 2 says 1, 1 says 0. | mark orange 4
   step At 4: the boss is 3, and the boss of 3 is 2. So 4 now says 2, and we jump to 2. | mark green 4; orange 2 | row boss: 0 0 1 2 2
   step At 2: the boss is 1, and the boss of 1 is 0. So 2 now says 0, and we jump to 0. | mark green 2,4; orange 0 | row boss: 0 0 0 2 2
   step 0 is its own boss: the answer. The way from 4 was 4 steps long. Now it is 2 steps: 4, 2, 0. | mark green 4,2,0 | row boss: 0 0 0 2 2 | note find(4) = 0
   ```

Together, an action costs practically O(1). (Exactly: the inverse Ackermann function, which is at most 4 for every number that can occur in this universe.)

:::tip[First visit?]
Learn the class by heart. It is short, and you will use it as a ready tool. Then the cheapest network, and "the link too many". Accounts in the worked example are a nice application. "More" under the cheapest network, and all that stands under "For the second visit", can wait: differences, the next free place, "since when", and tables per group.
:::

## Why this matters

You could answer "are a and b connected?" with a BFS. If the question comes once, that is fine. But if links and questions come **alternately**, a million times, each BFS costs up to n steps. Union-find answers each of them at once.

A company found that a customer had four accounts: with the private address, the one from work, a telephone number, and the address of their partner. Each pair shared something. "Which of our 80 million accounts belong together?" is one walk with union-find: for each shared address, one `join`.

## Objectives

After this page you can:

- write union-find with both tricks
- count groups while links are being added
- find the link that closes a circle
- build the cheapest network (Kruskal), and name the second method (Prim)
- put together things that share a property
- decide between BFS and union-find

## Prerequisites

- [Graphs](/programming/dsa/26-graphs/): groups, trees
- [Sorting as a tool](/programming/dsa/19-sorting-to-solve/)

## Mental model

```mermaid
flowchart BT
  one["1"] --> zero["0"]
  zero --> two["2: top boss"]
  three["3"] --> two
  four["4"] --> two
  five["5: own boss"]
```

Each group is a tree in which the arrows point **upwards**. Its shape says nothing about the real links. The only thing that counts: the same top means the same group.

| | BFS / DFS | Union-find |
| --- | --- | --- |
| Graph is complete, one question | **good** | good |
| Links keep coming, questions in between | slow | **good** |
| Shortest way | BFS can | no |
| Links are **removed** | search again | **no**, it can only join |

If links are removed, there is a trick: read the story **backwards**. Then they are added.

## In depth

### The link too many

> A tree has got one link too many. Which one can go? (On LeetCode: 684, Redundant Connection. Medium.)

Add the links one after the other. The one that connects two nodes that are **already connected** closes the circle:

```python title="extra_link.py"
def extra_link(n, links):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    for a, b in links:
        x, y = find(a), find(b)
        if x == y:
            return [a, b]
        boss[x] = y

print(extra_link(5, [[0, 1], [1, 2], [2, 3], [0, 3], [0, 4]]))
```

```text
[0, 3]
```

In interviews, this short form is usually enough: only shortening, without sizes. It is O(log n) on average per action.

### The cheapest network

> Cables with costs. Connect all, as cheaply as possible. (On LeetCode in similar form: 1584, Min Cost to Connect All Points, and 1135. Medium.)

The result never has a circle: in a circle, you could leave out one cable, and everybody would still be connected. So it is a tree that contains all nodes: a **minimum spanning tree**.

**Kruskal's method** is what Lena does: sort the cables, take the cheapest, and leave out those that connect nothing new:

```algo
title Kruskal: the cheapest first
node a 10,0 "A"
node b 50,0 "B"
node c 90,0 "C"
node d 30,2 "D"
node e 70,2 "E"
link a b "4"
link b c "3"
link a d "1"
link b d "2"
link b e "5"
link d e "7"
link c e "6"
step A–D costs 1. Both are alone: take it. | mark green a,d | edge green a-d
step B–D costs 2. B is new: take it. | mark green a,d,b | edge green a-d b-d
step B–C costs 3. C is new: take it. | mark green a,d,b,c | edge green a-d b-d b-c
step A–B costs 4. Both have the same boss already: leave it out. | mark green a,d,b,c | edge green a-d b-d b-c; red a-b
step B–E costs 5. E is new: take it. Four cables for five nodes: finished. | mark green a,b,c,d,e | edge green a-d b-d b-c b-e | note 1 + 2 + 3 + 5 = 11
```

```python title="cheapest_network.py"
def cheapest_network(n, cables):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    total, missing = 0, n - 1
    for a, b, cost in sorted(cables, key=lambda cable: cable[2]):
        x, y = find(a), find(b)
        if x != y:
            boss[x] = y
            total += cost
            missing -= 1
    return total if missing == 0 else -1

print(cheapest_network(4, [[0, 1, 1], [1, 2, 2], [0, 2, 3], [2, 3, 4]]))
```

```text
7
```

**Why is the cheapest first correct?** Look at two groups that must be connected somehow. Every solution needs at least one cable between them. If it uses a more expensive one than the cheapest, exchange it: still connected, and cheaper. The exchange argument, as in lesson 19.

Cost: O(L log L) for sorting.

**Prim's method** begins at one node and always takes the cheapest cable that leads **out of the group so far**. This is Dijkstra with one change: in the heap lies only the cost of the cable, not the sum of the way. 

Often you get **points** and no cables (1584, Min Cost to Connect All Points): each point can be connected with each other one, at the cost `abs(x1 - x2) + abs(y1 - y2)`. 1,000 points have about 500,000 such cables. Here Prim is simpler, because you need not store them. For each point outside, keep one number: its cheapest cable into the group. Each round takes the point with the smallest number, and then updates the numbers of the others. n rounds with n steps are O(n²), and only O(n) memory. (The version with a heap in the lab would put nearly all 500,000 cables into its heap.)

```python title="connect_points.py"
def connect_points(points):
    cable = {i: float("inf") for i in range(len(points))}     # the points outside
    cable[0] = 0
    total = 0
    while cable:
        i = min(cable, key=cable.get)                         # the nearest one comes in
        total += cable.pop(i)
        x, y = points[i]
        for j in cable:
            x2, y2 = points[j]
            cable[j] = min(cable[j], abs(x - x2) + abs(y - y2))
    return total

print(connect_points([[0, 0], [2, 2], [3, 10], [5, 2], [7, 0]]))
```

```text
20
```

`min(cable, key=cable.get)` gives the key with the smallest value. O(n²) time, O(n) memory.

**Do not confuse them:** the cheapest network is not a collection of shortest ways. From A to C, it may take a long way round.

**What else a cheapest network knows:**

- **The way inside the tree has the smallest possible largest cable.** When Kruskal joins the groups of a and b, all cheaper cables together had not been enough. So for "is there a way from a to b on which every cable costs less than a limit?", the tree is enough. With many such questions, known in advance: sort them by their limit, let in all cables below it, and compare the bosses. (LeetCode 1697. Hard. Again [offline](/programming/dsa/19-sorting-to-solve/#how-many-rooms).)
- **The sum over all pairs.** "Add up, for each pair of places, the largest cable on their way in the tree." With 100,000 places, there are 5 billion pairs. But look at Kruskal at the moment when a cable joins two groups with 3 and 4 places. It connects 3 · 4 = 12 pairs **for the first time**, and all other cables on their ways are cheaper. So it is the largest one for exactly these 12 pairs. Add 12 times its price:

```python title="sum_of_largest.py"
def sum_of_largest(n, cables):
    boss, size, total = list(range(n)), [1] * n, 0

    def find(x):
        while boss[x] != x:
            boss[x] = boss[boss[x]]
            x = boss[x]
        return x

    for price, a, b in sorted(cables):
        x, y = find(a), find(b)
        if x != y:
            total += price * size[x] * size[y]          # so many pairs meet here
            boss[x] = y
            size[y] += size[x]
    return total

print(sum_of_largest(4, [(1, 0, 1), (5, 1, 2), (2, 2, 3)]))
```

```text
23
```

  0-1 costs 1, 2-3 costs 2, and the 5 joins two groups of two: 1 + 2 + 5 · 4 = 23. If the cables already form a tree, the same works for the **smallest** cable on each way: sort the other way round. (With more cables, this would build the dearest network, and answer for that one.) This counting is worth remembering: **each successful join connects size · size new pairs.**

- **A new cable is offered.** It closes a circle with the way in the tree. Throw out the dearest cable of this circle. Cables that were refused earlier stay refused.
- **Which cables are indispensable?** (1489. Hard.) Leave one out: if the total gets dearer, it is in **every** cheapest network. Otherwise put it in first: if the total stays the same, it is in **some**, and if not, in **none**.
- **From one spanning tree to any other,** you can go by exchanging one cable at a time. So if one network contains 2 red cables and another one 5, there are also networks with exactly 3 and 4.

### When do all know each other?

> At certain times, two people get to know each other. When are all connected? (On LeetCode: 1101, The Earliest Moment When Everyone Become Friends. Medium.)

Sort by time, join, and stop when only one group is left:

```python title="all_know.py"
def all_know(n, calls):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    groups = n
    if groups == 1:
        return 0
    for time, a, b in sorted(calls):
        x, y = find(a), find(b)
        if x != y:
            boss[x] = y
            groups -= 1
            if groups == 1:
                return time
    return -1

print(all_know(4, [[5, 2, 3], [1, 0, 1], [3, 1, 2], [9, 0, 3]]))
```

```text
5
```

Keep a counter `groups`. Each successful join makes it smaller by one. With this, you also solve "number of islands while land is being added" (305).

## Worked example

**Problem: Accounts.** Each account has a name and addresses. If two accounts share an address, they belong to the same person. Put them together. (On LeetCode: 721, Accounts Merge. Medium.)

1. **Example:** account 0: a, b. Account 1: c. Account 2: b, d. Account 0 and 2 share b: one person with a, b, d.
2. **Trap:** the same **name** is not enough. And it goes on in chains: 0 shares with 2, 2 with 5, so 0 and 5 as well, although they have nothing in common.
3. **Signal:** "belongs together" that spreads: groups. Nodes are the accounts.
4. **Links without comparing all pairs:** remember for each address the **first** account in which it occurred. If it comes again, join with that one.
5. **At the end:** collect the addresses by boss.

```python title="merge_accounts.py"
from collections import defaultdict

def merge_accounts(accounts):
    boss = list(range(len(accounts)))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a

    first_seen = {}
    for i, (_, *addresses) in enumerate(accounts):
        for address in addresses:
            if address in first_seen:
                boss[find(i)] = find(first_seen[address])
            else:
                first_seen[address] = i

    people = defaultdict(list)
    for address, i in first_seen.items():
        people[find(i)].append(address)
    return sorted(sorted(addresses) for addresses in people.values())

print(merge_accounts([["Ana", "a@x", "b@x"], ["Ana", "c@x"], ["Ana", "b@x", "d@x"], ["Ben", "e@x"]]))
```

```text
[['a@x', 'b@x', 'd@x'], ['c@x'], ['e@x']]
```

- `(_, *addresses)` takes the list apart: the first part goes into `_` (we don't need it), all the rest into the list `addresses`.
- Note `boss[find(i)] = ...`: the **top boss** gets a new boss, never the node itself. Otherwise i would leave its old group and leave the others behind.

- We return only the addresses. LeetCode also wants the name at the front of each list: that is `accounts[boss][0]`.
6. **Cost:** practically O(number of addresses), plus sorting.

The step "remember the first owner of a property, and join with it" turns every "they share something" into a few lines. The largest group of numbers with a common factor (952) and stones in the same row or column (947) work like this.

## For the second visit

- **Taking back a join.** Without shortening the ways, and with "small below large", a join changes only one arrow and one size. Put both on a stack, and you can undo the last join. So links that exist only for a certain **time** can be handled as well, if all are known: put each one into a segment tree over the time ([lesson 41](/programming/dsa/41-range-trees/)), walk through this tree, join on the way down, undo on the way back.
- **k groups that are as far apart as possible:** stop Kruskal when k groups are left. The next cable is then the smallest distance between two groups.
- **A third method for the cheapest network** (*Borůvka*): in each round, **every** group takes its cheapest cable to another group, all at the same time. The number of groups at least halves each time, so there are at most log n rounds. Good for many computers. With equal prices, a fixed rule must decide, otherwise a circle can arise.
- **Only for roads in both directions.** Kruskal and Prim are wrong for one-way roads. The cheapest tree of arrows from one root needs another method.
- **Several meetings at the same time** (LeetCode 2092): treat all links with the same time together. Join them, look who is now connected with somebody who knows the secret, and set all others back to being alone.

### Union-find with differences

> You hear statements one after the other: "A weighs 3 more than B", "B weighs 2 more than C". In between, questions: "How much more does A weigh than C?" And: is a new statement a contradiction to the earlier ones? (Relatives on LeetCode: 399, Evaluate Division; 990.)

A normal union-find knows **whether** two belong together. Now we also want to know **how** they are related. So each node stores one number more: **by how much am I larger than my boss?** If two have the same top boss, both can be compared with this boss, and so with each other:

```algo
title "A = B + 3", "C = D + 1", then "B = D + 2"
node a 10,1 "A"
node b 45,1 "B"
node d 80,1 "D"
node c 80,2 "C"
step Nobody knows anything. Everybody is their own boss, with a difference of 0. | mark blue a,b,c,d | label a=0 b=0 c=0 d=0
step A = B + 3: B becomes the boss of A. A stores +3. In the same way, C stores +1 below D. | link a>b ; c>d | mark blue a,c; green b,d | label a=+3 b=0 c=+1 d=0
step B = D + 2: both are top bosses. D becomes the boss of B. B stores +2. | link b>d | mark blue a,b,c; green d | label a=+3 b=+2 c=+1 d=0
step How much more than D does A weigh? Add up on the way to the top: 3 + 2 = 5. | mark orange a; green d | label a=+3 b=+2 c=+1 d=0
step When shortening the way, A gets D as its boss. So its number must become +5. | cut a>b | mark green a,d | link a>d | label a=+5 b=+2 c=+1 d=0
step And A against C? Both know their difference to the same boss: 5 - 1 = 4. | mark green a,c; orange d | label a=+5 b=+2 c=+1 d=0 | note A = C + 4
```

```python title="Differences.py"
class Differences:
    def __init__(self, n):
        self.boss = list(range(n))
        self.more = [0] * n                          # value of x minus value of its boss
        self.size = [1] * n

    def find(self, x):
        if self.boss[x] != x:
            old = self.boss[x]
            top = self.find(old)                     # now more[old] refers to the top
            self.more[x] += self.more[old]
            self.boss[x] = top
        return self.boss[x]

    def say(self, a, b, d):
        """a is larger than b by d. Returns False if this contradicts what is known."""
        x, y = self.find(a), self.find(b)
        if x == y:
            return self.more[a] - self.more[b] == d
        gap = d + self.more[b] - self.more[a]        # value of x minus value of y
        if self.size[x] > self.size[y]:              # the smaller group goes below the larger one
            x, y, gap = y, x, -gap
        self.boss[x], self.more[x] = y, gap
        self.size[y] += self.size[x]
        return True

    def ask(self, a, b):
        if self.find(a) != self.find(b):
            return None                              # nothing connects them
        return self.more[a] - self.more[b]

w = Differences(4)
print(w.say(0, 1, 3), w.say(1, 2, 2), w.ask(0, 2), w.ask(0, 3), w.say(2, 0, 5))
```

```text
True True 5 None False
```

(Hanging the smaller group below the larger one is important here. `find` is recursive, and without this rule a long chain of statements, 0 to 1, 1 to 2, 2 to 3 and so on, would run into the recursion limit. If the two bosses change roles, the difference changes its sign.)

Where does the line in `say` come from? Do not learn it by heart, calculate it. Wanted: a = b + d. Known: a = x + more[a], and b = y + more[b]. Put these in: x + more[a] = y + more[b] + d. So x - y = d + more[b] - more[a].

**The signal:** statements of the form "x is d more than y" or "x is k **times** y", something follows from earlier ones, and questions come in between. For "times", multiply and divide in place of adding and subtracting (399). If you need only "same kind or other kind", the number is 0 or 1, and you add modulo 2. And if all statements come **before** all questions, there is a simpler way: a graph with a link a to b (d) and b to a (-d), and add up along a BFS.

### The next free place

> Seats 0 to n - 1. One guest after the other names a seat. If it is taken, they get the **next free one to its right**. Which seat does each one get? 100,000 guests.

Going seat by seat is slow: if the first 50,000 are taken, everybody walks along the whole row again. Everything taken should be jumped over at once. For this, union-find is perfect. **The boss of a seat is the next free seat from here on.** A free seat is its own boss. When it is taken, it joins its right neighbour:

```algo
title The wishes: 1, 1, 2, 1
node a 5,0 "0"
node b 28,0 "1"
node c 52,0 "2"
node d 76,0 "3"
node e 98,0 "4"
step Everything is free: each seat is its own boss. | mark green a,b,c,d,e
step The first guest wants 1, and gets it. From now on, 1 points to 2: "go on asking there". | link b>c | mark red b; green a,c,d,e
step The second one wants 1 as well. find(1) = 2. Now 2 points to 3. | link c>d | mark red b,c; green a,d,e
step The third one wants 2: find(2) = 3. | link d>e | mark red b,c,d; green a,e
step The fourth one wants 1: find(1) goes over 2 and 3, and ends at 4. On the way, 1 gets the boss of its boss: from now on it points to 3. Next time, that is one step less. | cut b>c | link b>d | mark red b,c,d; orange e; green a
```

```python title="next_free.py"
def next_free(n, wishes):
    boss = list(range(n + 1))                     # n: "nothing is free any more"

    def find(x):
        while boss[x] != x:
            boss[x] = boss[boss[x]]
            x = boss[x]
        return x

    seats = []
    for wish in wishes:
        seat = find(wish)
        seats.append(seat if seat < n else -1)
        if seat < n:
            boss[seat] = seat + 1                 # taken: ask my right neighbour from now on
    return seats

print(next_free(5, [1, 1, 2, 1, 4, 0]))
```

```text
[1, 2, 3, 4, -1, 0]
```

Here nobody asks which group is larger. The direction is fixed, because the boss must be the free seat. So only the shortening is left, but that is still O(log n) on average.

In a circle, the neighbour is `(seat + 1) % n`. Then stop when all are taken, otherwise `find` would run in circles.

**The signal:** "the first free one from here on", and nothing ever becomes free again. A relative: "strips are painted over each other, what is visible at the end?" Go through them **backwards**: the last strip lies on top, and each earlier one only gets the places that are still free. So each place is painted once.

### Since when have a and b been connected?

Each day, one new link is made. Then come many questions: "since which day have a and b been connected?" A normal union-find only knows the present. But we can make it remember: **write the day on each new arrow.** For this, two things must be different from usual:

- **Do not shorten the ways.** That would destroy the history.
- Therefore, always hang the **smaller** group below the larger one. So no way is longer than log n.

```algo
title Day 1: 0-1. Day 2: 2-3. Day 3: 1-3. Day 4: 3-4
node a 40,0 "0"
node b 10,1 "1"
node c 55,1 "2"
node e 90,1 "4"
node d 55,2 "3"
link b>a "1"
link d>c "2"
link c>a "3"
link e>a "4"
step The arrows with their days. On each way upwards, the days only get later, because a top is hung below another top only afterwards. | mark green a; blue b,c,d,e
step Since when 1 and 3? The next arrow of 1 has day 1, the one of 3 has day 2. The earlier one goes first: 1 climbs to 0. | mark orange a,d | edge orange b-a
step Now 0 is at the top, and 3 has day 2: climb to 2. | mark orange a,c | edge orange b-a d-c
step 2 climbs with day 3, and both are at 0. The last day used is the answer. | mark green a | edge green b-a d-c c-a | note since day 3
```

```python title="Since.py"
class Since:
    def __init__(self, n):
        self.boss, self.size = list(range(n)), [1] * n
        self.day = [float("inf")] * n                # the day on the arrow to the boss

    def top(self, x):
        while self.boss[x] != x:                     # without shortening
            x = self.boss[x]
        return x

    def join(self, a, b, day):                       # the days must come in order
        a, b = self.top(a), self.top(b)
        if a == b:
            return
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.boss[b], self.day[b] = a, day
        self.size[a] += self.size[b]

    def since(self, a, b):
        last = 0
        while a != b:
            if self.day[a] > self.day[b]:
                a, b = b, a                          # a is the one with the earlier arrow
            if self.boss[a] == a:
                return None                          # both at a top, and not the same one
            last, a = self.day[a], self.boss[a]
        return last

s = Since(6)
for day, (a, b) in enumerate([(0, 1), (2, 3), (1, 3), (3, 4)], 1):
    s.join(a, b, day)
print(s.since(1, 3), s.since(2, 3), s.since(1, 4), s.since(0, 5))
```

```text
3 2 4 None
```

**Why does the earlier arrow go first?** Let time run. On day t, only the arrows with a day up to t exist, and since the days grow on the way up, these are the lower parts of both ways. So walk along the arrows in the order of their days, no matter on which of the two sides the next one lies. At the moment when both stand at the same place, they are connected, and the arrow used last says on which day this happened.

Each question costs O(log n).

### A table per group: small into large

> Each person has a favourite colour. Friendships are made one after the other. After each one: how often does the most frequent colour occur in the new group?

The size of a group was one number, and adding is easy. Here each group needs a whole **table**: colour → how often. When two groups join, one table must be poured into the other one. If you pour a large one into a small one again and again, that costs O(n²). The rule is the one that you already know from the bosses: **pour the smaller one into the larger one.**

Why is this quick? Follow a single entry. It only moves when its table is the smaller one. Then it lands in a group that is at least twice as large. From 1 to n, you can double only log n times. So each entry moves at most log n times, and all together O(n log n).

```python title="ColourGroups.py"
class ColourGroups:
    def __init__(self, colours):
        self.boss = list(range(len(colours)))
        self.table = [{c: 1} for c in colours]
        self.most = [1] * len(colours)

    def find(self, x):
        while self.boss[x] != x:
            self.boss[x] = self.boss[self.boss[x]]
            x = self.boss[x]
        return x

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            if len(self.table[a]) < len(self.table[b]):
                a, b = b, a
            for colour, count in self.table[b].items():        # the smaller one is poured
                self.table[a][colour] = self.table[a].get(colour, 0) + count
                self.most[a] = max(self.most[a], self.table[a][colour])
            self.boss[b], self.table[b] = a, None
        return self.most[a]

g = ColourGroups(["red", "blue", "red", "blue", "red"])
print(g.join(0, 1), g.join(2, 3), g.join(1, 3), g.join(4, 0))
```

```text
1 1 2 3
```

**"These two must never be together."** This is the same pattern, with a set in place of the table. Each boss keeps the set of the bosses with whom their group is forbidden. A wish to join a and b is refused if b's boss stands in the set of a's boss. If it is allowed, pour the smaller set into the larger one. And each forbidden partner must learn the new name: in its set, replace the old boss with the new one.

**The signal:** groups grow together, and each one carries a list, a set or a table. It also works on trees: each node takes over the table of its largest child, and pours in the others.

## Demo lab

1. Solve `UnionFind`, `extra_link` and `cheapest_network` with the judge.
2. Remove both tricks from the class. Send it to the judge. Then put in only one of them, then only the other.
3. Write Prim for the example network, and compare the sum.

<details>
<summary>Solutions for steps 2 and 3</summary>

Step 2: without tricks, the large test (a long chain) exceeds the time limit. With one of them, no matter which, it passes. In practice, one uses the shortening, because it takes only one line.

```python title="prim.py"
import heapq

def prim(n, cables):
    near = [[] for _ in range(n)]
    for a, b, cost in cables:
        near[a].append((cost, b))
        near[b].append((cost, a))
    inside = [False] * n
    heap = [(0, 0)]
    total = 0
    while heap:
        cost, node = heapq.heappop(heap)
        if inside[node]:
            continue
        inside[node] = True
        total += cost                      # only the cable, not the way
        for item in near[node]:
            heapq.heappush(heap, item)
    return total if all(inside) else -1

print(prim(4, [[0, 1, 1], [1, 2, 2], [0, 2, 3], [2, 3, 4]]))
```

```text
7
```

</details>

## Exercises

**Recall**

1. What does the class store for each node?
2. Which two tricks keep the chains short?
3. How many cables does the cheapest network for n houses have?

**Apply**

4. **Medium: All know each other.** `python3 judge.py all_know`.
5. **Medium: Accounts.** `python3 judge.py merge_accounts`.
6. Equations such as `"a==b"` and `"b!=c"`. Can all be true at the same time? (On LeetCode: 990. Medium.)

**Troubleshoot**

7. In `join`, somebody writes `self.boss[a] = b` without `find`. After `join(0, 1)`, `join(2, 3)`, `join(0, 2)`: which group is torn apart?
8. The counter of the groups becomes negative. What was forgotten?
9. `if self.boss[a] == self.boss[b]` instead of `find`. When is the answer wrong?

**Design**

10. In a network, cables **fail** one after the other. After each failure, you want to know how many parts there are. The list of all failures is known. How do you use union-find?
11. You are to build islands: cells of a sea become land one after the other. After each, how many islands? Describe the solution.
12. Kruskal's result is a tree. Is that good for a real network?

<details>
<summary>Solutions</summary>

1. Its direct boss (and, for the bosses, the size of the group).
2. The smaller group goes below the larger one. And while searching, each one is hung on the boss of their boss.
3. n - 1.
4. See [When do all know each other](#when-do-all-know-each-other).
5. See [Worked example](#worked-example).
6. First all `==`, then check all `!=`:

   ```python title="equations.py"
   def possible(equations):
       boss = {c: c for e in equations for c in (e[0], e[3])}

       def find(a):
           while boss[a] != a:
               a = boss[a]
           return a

       for e in equations:
           if e[1] == "=":
               boss[find(e[0])] = find(e[3])
       return all(find(e[0]) != find(e[3]) for e in equations if e[1] == "!")

   print(possible(["a==b", "b!=c", "c==a"]), possible(["a==b", "b!=c"]))
   ```

   ```text
   False True
   ```

   The order matters: if you check a `!=` too early, a later `==` could destroy it.

7. `boss[0] = 1`, `boss[2] = 3`, then `boss[0] = 2`. Now 0 has left the 1. It must be the top boss of 0 that gets a new boss.
8. The counter goes down although both were in the same group already. Only a successful join counts.
9. If both have different direct bosses, but the same top boss.
10. Backwards: begin with the network after all failures, count the groups, and then add the cables in reverse order. Write down the number each time, and turn the list around.
11. A node per cell. New land: +1 group. For each of the four neighbours that is land: `join`, and -1 for each success. (LeetCode 305.) A trap: if the cell is already land, nothing may change, so no +1.
12. No: each cable is a single point of failure. If one breaks, the network falls apart. Real networks have a few links more, so that there are circles, and then a protocol (Spanning Tree) that switches off the superfluous ones until they are needed.

</details>

## Break-fix scenario

Time limit: 10 minutes. The cheapest network for 4 houses is right in the test. For some lists, the sum is too small, and houses are missing: they are not connected at all, but the program reports a price.

```python title="broken.py"
def cheapest_network(n, cables):
    boss = list(range(n))

    def find(a):
        while boss[a] != a:
            a = boss[a]
        return a

    total, missing = 0, n - 1
    for a, b, cost in sorted(cables, key=lambda cable: cable[2]):
        if find(a) != find(b):
            boss[a] = b
            total += cost
            missing -= 1
    return total if missing == 0 else -1
```

Test it with `python3 judge.py cheapest_network broken/30.py`. Draw the bosses for the cables 0-1, 0-2.

<details>
<summary>Solution</summary>

`boss[a] = b` changes the node instead of the top boss. For 0-1, 0 gets the boss 1. For 0-2, 0 gets the boss 2, and the 1 is left alone. The program believes that 1 is not connected yet, and counts wrongly.

It must be `boss[find(a)] = find(b)`. **Only bosses change groups.** If you calculate both bosses first (`x, y = find(a), find(b)`) and then only use x and y, you can't make this mistake.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? In the beginning, there are 5 nodes. How many groups? Type the number.
= 5

? After three successful joins among 5 nodes: how many groups? Type the number.
= 2

? How do you recognise that two nodes are in the same group?
- They have the same direct boss
+ They have the same top boss
- They are neighbours

? What can union-find not do?
- Join groups
- Count groups
+ Remove a link

? What does one action cost with both tricks?
+ Practically O(1)
- O(n)
- O(log n) at least

? How many cables has the cheapest network for 8 houses? Type the number.
= 7

? Which cable does Kruskal look at first?
+ The cheapest one of all
- The cheapest one at house 0
- The longest one

? A cable connects two houses that have the same boss. What does Kruskal do?
- Takes it
+ Leaves it out, it would close a circle
- Exchanges it with another one

? In Prim, what lies in the heap?
- The length of the whole way
+ The cost of the single cable
- The number of houses

? Cables: 0-1 costs 1, 1-2 costs 5, 0-2 costs 2. What does the cheapest network cost? Type the number.
= 3
```

## Common mistakes

- **Giving the node a new boss instead of the top boss.**
- **Comparing direct bosses.**
- **Counting down without a successful join.**
- **Forgetting `size` when joining**, or updating it for the wrong one.
- **Taking the cheapest network for shortest ways.**

## In production

- **Duplicates and identities:** accounts, devices, pictures that show the same thing.
- **Pictures and maps in tiles:** areas that cross a border are joined with union-find.
- **Compilers** use it to work out which types must be equal ("type inference").
- **Network planning:** the cheapest tree is the lower limit. Then you add links for safety.

## The same idea in other languages

- **[Go](/programming/go/05-slices/):** a slice `boss []int`, and `find` as a function that changes it.
- **[Rust](/programming/rust/16-collections/):** `Vec<usize>`, `find(&mut self, a: usize)`: it must be `mut`, because the search changes the ways.
- **Java, C++:** an `int[]`. The recursive form in one line is popular: `return boss[a] == a ? a : (boss[a] = find(boss[a]));`.

## Oral questions

1. *Explain union-find with both tricks.* Strong answer: bosses, find, join; size and shortening; nearly constant. ([Bosses](#bosses))
2. *When do you take it instead of a BFS?* Strong answer: links keep coming, many questions; no ways, no removing. ([Mental model](#mental-model))
3. *Explain Kruskal and why it is correct.* Strong answer: sort, leave out circles, exchange argument. ([The cheapest network](#the-cheapest-network))
4. *Kruskal or Prim?* Strong answer: list of links versus dense graph; heap; same result in cost. ([The cheapest network](#the-cheapest-network))
5. *How do you merge accounts that share addresses?* Strong answer: first owner of each address, join, collect by boss; no comparison of pairs. ([Worked example](#worked-example))

## Cheat sheet

| Task | Code |
| --- | --- |
| Beginning | `boss = list(range(n))` |
| Find | `while boss[a] != a: boss[a] = boss[boss[a]]; a = boss[a]` |
| Join | `x, y = find(a), find(b)`, if different: `boss[x] = y` |
| Groups | `n` minus the successful joins |
| Circle | `find(a) == find(b)` before joining |
| Cheapest network | Sort by cost, join, add up, n - 1 cables |
| Prim | Dijkstra with the cost of the cable only |
| Shared property | Remember the first owner, join |
| Links are removed | Read backwards |

## Primary sources

- [cp-algorithms: disjoint set union](https://cp-algorithms.com/data_structures/disjoint_set_union.html) and [Kruskal](https://cp-algorithms.com/graph/mst_kruskal.html)
- [Tarjan, "Efficiency of a Good But Not Linear Set Union Algorithm" (1975)](https://dl.acm.org/doi/10.1145/321879.321884)

```next
You know who belongs together at any time, and you build the cheapest network.
The network is there, as cheap as possible. In the first storm, one branch falls on one cable, and half of the quarter is dark. "Which cables are that dangerous?" asks Mira. And the wedding brings the next riddle: two tables, and a list of who must not sit with whom.
/programming/dsa/31-advanced-graphs/ | Advanced graphs
```
