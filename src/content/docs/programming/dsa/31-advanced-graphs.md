---
title: Advanced graphs
description: Two teams, dangerous cables, groups in one-way streets, using every ticket once, and how much can flow through a network.
sidebar:
  label: Advanced graphs
  order: 31
---

*Tested with Python 3.14.6. Time: about 130 minutes with the lab.*

```story
Two tables, twelve guests, and a list: Uncle Max not beside Aunt Rosa, Rosa not beside Tom, Tom not beside Max...
Lena puts Max at table 1. "So Rosa must sit at table 2. So Tom at table 1." She looks at the last line and puts the pen down. "Tom and Max. Both at table 1. It does not work."
"Are you sure?" asks Mira. "Try it the other way round."
"That would only exchange the tables," says Lena. "It is three people in a ring. A ring of three can never be split in two."
```

```guess
? Which rings of dislikes can be split into two teams?
- All of them
+ Those with an even number of people
- Those with an odd number of people
! Around the ring, the teams must alternate: 1, 2, 1, 2. With an odd number, the last one and the first one are in the same team. This is the complete answer to the question of the two tables: no odd ring, no problem.
```

## The basics first

This lesson contains five tools for rarer questions. Each of them is one idea on top of DFS or BFS.

| Question | Tool |
| --- | --- |
| Can everything be split into two teams? | Two colours |
| Which link must not fail? | Bridges |
| Who can reach whom, in both directions? | Strong groups |
| Use every link exactly once? | Euler path |
| How much can flow through at most? | Maximum flow |

### Two colours

> Each pair does not want to be in the same team. Are two teams enough? (On LeetCode: 785, Is Graph Bipartite?, and 886, Possible Bipartition. Medium.)

Give the first one the colour 0. All neighbours **must** get 1, their neighbours 0, and so on. You have no choice. If two neighbours get the same colour, it is impossible:

```algo
title Four people in a ring
node a 25,0 "Max"
node b 75,0 "Rosa"
node c 75,2 "Tom"
node d 25,2 "Eva"
link a b
link b c
link c d
link d a
step Max gets the colour blue. | mark blue a
step His neighbours Rosa and Eva must be orange. | mark blue a; orange b,d
step Tom is a neighbour of both: blue. No contradiction, so two tables are enough. | mark blue a,c; orange b,d
step With one more dislike between Max and Tom, both would be blue. Impossible. | link a c | mark red a,c; orange b,d | edge red a-c
```

```python title="two_teams.py"
def two_teams(n, dislikes):
    near = [[] for _ in range(n)]
    for a, b in dislikes:
        near[a].append(b)
        near[b].append(a)

    team = [None] * n
    for start in range(n):
        if team[start] is not None:
            continue
        team[start] = 0
        stack = [start]
        while stack:
            node = stack.pop()
            for other in near[node]:
                if team[other] is None:
                    team[other] = 1 - team[node]
                    stack.append(other)
                elif team[other] == team[node]:
                    return False
    return True

print(two_teams(4, [[0, 1], [1, 2], [2, 3], [3, 0]]), two_teams(3, [[0, 1], [1, 2], [2, 0]]))
```

```text
True False
```

`1 - team[node]` turns 0 into 1 and 1 into 0. Such a graph is called **bipartite**: it falls into two sides, and links only lead from one side to the other. Applicants and jobs, students and courses, machines and tasks: all of these are bipartite by nature. The outer loop is necessary, because there may be several groups that have nothing to do with each other.

With **three** colours, the question suddenly becomes hard. For it, nobody knows a method that is quick for all graphs.

:::tip[First visit?]
Two colours are asked often. Learn them. Of the rest, read the pictures and know what each tool is good for. Bridges, strong groups and flow are asked rarely, mostly for special positions. They pay off on a second visit. But do read the worked example about the two teams now. It uses only the two colours.
:::

## Why this matters

On a Friday, an excavator cut one cable, and two data centres could no longer see each other. The plan of the network had 200 links, and everything looked "meshed". Nobody had asked the simple question: is there a **single** link on which everything depends? A program with 25 lines would have found it.

The same question exists for services ("single point of failure"), for roads in the mountains, and for people in a team.

## Objectives

After this page you can:

- decide whether two teams are enough, and explain why not
- find all links whose failure splits a network
- find groups in directed graphs in which everybody can reach everybody
- use every link exactly once
- explain maximum flow and minimum cut, and recognise it in other clothes

## Prerequisites

- [Graphs](/programming/dsa/26-graphs/), [Order and circles](/programming/dsa/28-topological-sort/)
- [Shortest paths](/programming/dsa/29-shortest-paths/) for the flow

## Mental model

```mermaid
flowchart TB
  D["DFS"] -->|"+ a second colour"| T["two teams"]
  D -->|"+ how far up can I get back?"| B["bridges"]
  D -->|"+ order of finishing, then backwards"| S["strong groups"]
  D -->|"+ write down when stuck"| E["every link once"]
  B2["BFS"] -->|"+ pipes that can flow back"| F["maximum flow"]
```

## In depth

### Bridges: links that must not fail

> Find all links whose failure splits the network. (On LeetCode: 1192, Critical Connections in a Network. Hard.)

The slow way: remove each link once, and count the groups. O(L · (N + L)).

The quick way needs a single walk. Imagine you walk with a thread that unrolls behind you, and number each node when you come to it. A link to a child is **not** dangerous if there is another way from below back to me or further up. So each node reports: **"the smallest number that I, or somebody below me, can reach by a link that is not the thread."** This is called `low`.

- If the child's `low` is **larger** than my number, there is no way back except by this link. It is a **bridge**.

```algo
title Numbers and the way back
node a 10,1 "0"
node b 40,0 "1"
node c 40,2 "2"
node d 68,1 "3"
node e 95,1 "4"
link a b
link b c
link c a
link b d
link d e
step The walk: 0, 1, 2. From 2, a link leads back to 0. So 2 reports: "I can get up to 0". | mark blue a,b,c | label c=low_0
step 1 goes on to 3, and 3 to 4. From 4, nothing leads back. 4 reports its own number. | mark blue a,b,c,d,e | label e=low_4
step 3 looks at 4: low 4 is larger than 3. So 3–4 is a bridge. | mark blue a,b,c,d,e | edge red d-e | label d=low_3
step 1 looks at 3: low 3 is larger than 1. So 1–3 is a bridge, too. | edge red d-e b-d | mark blue a,b,c,d,e
step 0 looks at 1: low 0 is not larger than 0. No bridge, the ring protects this link. | edge red d-e b-d; green a-b b-c c-a | mark blue a,b,c,d,e | label b=low_0 | note 1-3 and 3-4
```

The short version with recursion shows the idea best. Number me, look at each neighbour, ask the child, then compare:

```python title="weak_links_short.py"
def weak_links_short(n, links):
    near = [[] for _ in range(n)]
    for i, (a, b) in enumerate(links):
        near[a].append((b, i))                              # i is the number of the link
        near[b].append((a, i))
    number, low = [None] * n, [None] * n
    result, count = [], 0

    def walk(node, came):
        nonlocal count
        number[node] = low[node] = count
        count += 1
        for other, i in near[node]:
            if i == came:
                continue                                    # only the thread
            if number[other] is None:
                walk(other, i)                              # a child: ask it
                low[node] = min(low[node], low[other])
                if low[other] > number[node]:               # no way back up
                    result.append(sorted([node, other]))
            else:
                low[node] = min(low[node], number[other])   # a way back up

    for node in range(n):
        if number[node] is None:
            walk(node, None)
    return sorted(result)

print(weak_links_short(5, [[0, 1], [1, 2], [2, 0], [1, 3], [3, 4]]))
print(weak_links_short(3, [[0, 1], [0, 1], [1, 2]]))
```

```text
[[1, 3], [3, 4]]
[[1, 2]]
```

Learn this one. It fails only for long chains, because of the recursion limit. The second version does the same with a pile of its own:

```python title="weak_links.py"
def weak_links(n, links):
    near = [[] for _ in range(n)]
    for i, (a, b) in enumerate(links):
        near[a].append((b, i))                              # i is the number of the link
        near[b].append((a, i))

    number = [None] * n
    low = [0] * n
    count = 0
    result = []
    for root in range(n):
        if number[root] is not None:
            continue
        number[root] = low[root] = count
        count += 1
        stack = [(root, None, None, iter(near[root]))]     # node, parent, link on which we came
        while stack:
            node, parent, came, ways = stack[-1]
            other, i = next(ways, (None, None))
            if other is None:                             # finished: report to the parent
                stack.pop()
                if parent is not None:
                    low[parent] = min(low[parent], low[node])
                    if low[node] > number[parent]:
                        result.append(sorted([parent, node]))
            elif number[other] is None:                   # go down
                number[other] = low[other] = count
                count += 1
                stack.append((other, node, i, iter(near[other])))
            elif i != came:                               # a way back up
                low[node] = min(low[node], number[other])
    return sorted(result)

print(weak_links(5, [[0, 1], [1, 2], [2, 0], [1, 3], [3, 4]]))
print(weak_links(3, [[0, 1], [0, 1], [1, 2]]))
```

```text
[[1, 3], [3, 4]]
[[1, 2]]
```

`iter(near[node])` remembers how far this node has got with its neighbours. So the pile can do exactly what recursion does: go on where it was interrupted. 

One walk, O(N + L).

Why does it compare the **number of the link**, and not simply the parent? Because of the second example. Between 0 and 1, there are **two** cables. If one fails, the other one is still there. With `if other == parent`, the second cable would be ignored as if it were the thread, and 0-1 would be reported as a bridge. (If you know that there are no double links, the parent is enough. You will often see it written that way.)

**Which places must not fail?** The same walk also finds nodes whose failure cuts the network. (They are called cut vertices or articulation points.) A child asks for a way back **above** me. If it can only get back to me myself, that does not help when I am the one who fails. So the comparison is `low[child] >= number[me]`, with the equals sign. And the start of the walk has a rule of its own, since nothing lies above it: it is critical if it has at least **two** children in the walk:

```python title="critical_nodes.py"
def critical_nodes(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    number, low = [None] * n, [None] * n
    found, count = set(), 0

    def walk(node, parent):
        nonlocal count
        number[node] = low[node] = count
        count += 1
        children = 0
        for other in near[node]:
            if number[other] is None:
                children += 1
                walk(other, node)
                low[node] = min(low[node], low[other])
                if parent is not None and low[other] >= number[node]:
                    found.add(node)
            elif other != parent:
                low[node] = min(low[node], number[other])
        if parent is None and children >= 2:
            found.add(node)

    for node in range(n):
        if number[node] is None:
            walk(node, None)
    return sorted(found)

print(critical_nodes(5, [[0, 1], [1, 2], [2, 0], [1, 3], [3, 4]]))
print(critical_nodes(5, [[0, 1], [1, 2], [2, 0], [2, 3], [3, 4], [4, 2]]))
```

```text
[1, 3]
[2]
```

In the second network, two rings share the place 2. No link is a bridge, but place 2 is critical. (And if the walk also reports how many nodes lie below, you know how bad a bridge is: it separates `below * (all - below)` pairs.)

(And if you take out **all** bridges, the pieces that are left are exactly the groups in which any two places stay connected, whichever single link fails.)

### Strong groups in one-way streets

> Directed links. Who belongs to the same group, if each can reach the other? (Strongly connected components.)

In an undirected graph, one walk is enough: whoever I reach can reach me. With one-way streets, that is not true. The idea (Kosaraju): **whoever I can reach, and who can reach me, is in my group.** So walk once forward, and once with all arrows turned around.

1. Walk through the graph, and write down each node when it is **finished**.
2. Turn all arrows around.
3. Take the nodes in the order "last finished first". From each one that is still free, walk through the turned graph: everything you reach is one strong group.

Why does the order matter? Look at the node that is finished **last**. I claim: no other group leads into its group. Suppose there were such a group B, with an arrow into our group A. There are two cases. If the walk reaches B first, it goes on from there into A, and A is finished before the walk comes back to B. If it reaches A first, it cannot get to B from there, so B is begun and finished later. In both cases, a node of B is finished after all of A. But the last one lies in A, a contradiction. So **no other group leads in**.

Now turn the arrows: from the group of the last one, nothing leads **out** any more. So what you reach from this node is exactly its group. Take it away, and the same is true for the next one.

```algo
title Links 0>1, 1>2, 2>0, 2>3, 3>4
node a 8,0 "0"
node b 36,0 "1"
node c 22,1 "2"
node d 58,1 "3"
node e 92,1 "4"
link a>b
link b>c
link c>a
link c>d
link d>e
row finished:
step First walk: 0, 1, 2, 3, 4. The 4 has no way on, so it is finished first. Then 3, 2, 1, 0. | mark blue a,b,c,d,e | row finished: 4 3 2 1 0
step Turn all arrows around. | cut a>b ; b>c ; c>a ; c>d ; d>e | link b>a ; c>b ; a>c ; d>c ; e>d | mark gray a,b,c,d,e
step Last finished first: begin at 0. We reach 2 and 1. The arrow between 2 and 3 now points INTO this group, so we cannot get out. | mark green a,b,c; gray d,e
step The next free one is 3. It leads only to 2, which is taken. So 3 is alone. | mark green a,b,c; orange d; gray e
step And 4 is alone, too. | mark green a,b,c; orange d; blue e | note 0 1 2, then 3, then 4
```

```python title="strong_groups.py"
def strong_groups(n, links):
    after = [[] for _ in range(n)]
    before = [[] for _ in range(n)]
    for a, b in links:
        after[a].append(b)
        before[b].append(a)

    finished, seen = [], [False] * n
    for root in range(n):
        if seen[root]:
            continue
        seen[root] = True
        stack = [(root, iter(after[root]))]
        while stack:
            node, ways = stack[-1]
            other = next(ways, None)
            if other is None:
                stack.pop()
                finished.append(node)
            elif not seen[other]:
                seen[other] = True
                stack.append((other, iter(after[other])))

    groups, taken = [], [False] * n
    for root in reversed(finished):
        if taken[root]:
            continue
        taken[root] = True
        group, stack = [], [root]
        while stack:
            node = stack.pop()
            group.append(node)
            for other in before[node]:
                if not taken[other]:
                    taken[other] = True
                    stack.append(other)
        groups.append(sorted(group))
    return sorted(groups)

print(strong_groups(5, [[0, 1], [1, 2], [2, 0], [2, 3], [3, 4]]))
```

```text
[[0, 1, 2], [3], [4]]
```

**Why is this useful?** If you press each strong group into one node, a graph **without circles** remains, a DAG. Then everything from lesson 28 works again. Modules that import each other in a circle form a strong group: this is the piece that must be untangled.

**How many new links make one strong group out of everything?** Press the groups together. Then count the groups into which nothing leads, and those from which nothing leads out. The answer is the **larger** of the two numbers, because one new link can repair one of each kind. (If there is only one group, 0.)

**Yes-or-no decisions with rules.** Ten guests, and rules of the form "Anna comes **or** Ben does not come". Is there a choice that fulfils all rules? If each rule has at most two parts, this is a graph problem called **2-SAT**. Each rule "p or q" says two things: if p is false, then q must be true, and if q is false, then p must be true. These are two arrows. So take two nodes for each guest, "comes" and "does not come". If in the end "Anna comes" and "Anna does not come" lie in the **same strong group**, each follows from the other: impossible. In all other cases, there is a solution. (That this is really always enough is a theorem. The proof is left out here. How to find the choice itself: press the groups together, and look at their topological order. For each guest, choose whichever of the two nodes comes **later** in this order.)

The program needs a number for each node. Guest 0 gets the nodes 0 ("comes") and 1 ("does not come"), guest 1 gets 2 and 3, guest 2 gets 4 and 5. In general `2 * guest`, plus 1 for "does not come". (`p < 0` is `True` or `False`, and counts as 1 or 0.) So the opposite of an even number is the next one, and the opposite of an odd one is the one before it:

```python title="fits_together.py"
from solutions.strong_groups import strong_groups

def fits_together(n, rules):                 # guest x comes: x + 1, does not come: -(x + 1)
    def node(p):
        return 2 * (abs(p) - 1) + (p < 0)
    def opposite(x):
        return x + 1 if x % 2 == 0 else x - 1

    arrows = []
    for p, q in rules:
        arrows += [[node(-p), node(q)], [node(-q), node(p)]]
    for group in strong_groups(2 * n, arrows):
        inside = set(group)
        if any(opposite(x) in inside for x in group):
            return False
    return True

print(fits_together(2, [[1, -2], [2, 1]]), fits_together(1, [[1, 1], [-1, -1]]))
```

```text
True False
```

In these rules, the guests are counted from 1, because 0 has no minus. The first rules: "1 or not 2" and "2 or 1". Guest 1 simply comes. The second ones: "1 or 1" and "not 1 or not 1", a contradiction. O(n + rules), whereas trying all choices would be 2ⁿ.

### Every link once

> You have tickets, each from one place to another. Use **all** of them, each once. (On LeetCode: 332, Reconstruct Itinerary. Hard.)

That is the riddle "draw the house without lifting the pen". Leonhard Euler studied it in 1736 for the bridges of Königsberg. When does such a way exist? All links must hang together, and:

| Links | Round trip, back to the start | Way that ends somewhere else |
| --- | --- | --- |
| One-way | At each place, as many arrive as leave | The start has one more leaving, the end one more arriving |
| Both directions | Each place has an even number of links | Exactly two places have an odd number: the start and the end |

The method (Hierholzer): go on as long as there is a ticket. **Whoever is stuck is the last one in the row.** Write the place down, go one back, and use tickets that are left there. At the end, turn the list around:

```python title="use_all_tickets.py"
from collections import defaultdict

def use_all_tickets(tickets, start):
    left = defaultdict(list)
    for a, b in sorted(tickets, reverse=True):
        left[a].append(b)                     # the first in the alphabet is at the end
    stack, row = [start], []
    while stack:
        here = stack[-1]
        if left[here]:
            stack.append(left[here].pop())
        else:
            row.append(stack.pop())           # stuck: written down from the back
    return row[::-1]

print(use_all_tickets([["A", "C"], ["A", "B"], ["C", "A"]], "A"))
```

```text
['A', 'C', 'A', 'B']
```

Try it by hand: from A, B is first in the alphabet. But from B, there is no way on. A simple "always the first in the alphabet" would fail here. The method writes down B as the last one, goes back to A, and uses the rest **before** it.

**Why an even number?** Whoever walks through a place uses up two links: one to come, one to go. So in the end, none is left over only if their number is even.

**Codes as links.** A lock opens as soon as the last 3 digits typed were right. Digits are 0 and 1. Which is the shortest row of digits that contains **all** 3-digit codes? (LeetCode 753, Cracking the Safe. Hard.) If codes were nodes, you would have to visit each node once, and nobody knows a quick method for that. So make each code a **link**: the nodes are the last two digits, and the code 101 leads from 10 to 01. Now it says: use every link once. At each node, two links arrive and two leave, so a round trip exists. 8 codes, plus 2 digits at the start: 10 digits.

### Maximum flow

> Pipes with a maximum number of litres per second. How much can flow from the source to the goal at most?

A flow must keep two rules. **No pipe carries more than its limit.** And at each place except the source and the goal, **as much flows out as flows in**: nothing disappears, and nothing is stored.

The method (Ford-Fulkerson, with BFS: Edmonds-Karp):

1. Find a way from the source to the goal on which each pipe still has room.
2. Send as much along it as the **narrowest** pipe allows.
3. Repeat until there is no such way.

The brilliant part: when you send 3 litres from a to b, you allow at the same time that 3 litres may flow **back** from b to a. That means: "take back an earlier decision". Without it, a clumsy first way would block the best solution.

```algo
title Each pipe can carry 1 litre
node s 5,1 "source"
node a 45,0 "a"
node b 45,2 "b"
node t 90,1 "goal"
link s>a
link s>b
link a>b
link a>t
link b>t
row flow: 0
step A clumsy first way: source, a, b, goal. 1 litre. Now these three pipes are full. | mark blue s,a,b,t | edge orange s-a a-b b-t | row flow: 1
step The source still has room to b. But the pipe from b to the goal is full. And a has a free pipe to the goal, but nobody can get to a. Stuck at 1? | edge gray s-a a-b b-t; blue s-b a-t | mark orange a,b
step No: from a to b, 1 litre flows. We may send it back. So there is a way from b to a now. | cut a>b | link b>a | edge green b-a; gray s-a b-t
step The second way: source, b, a, goal. The litres from a to b cancel out, and each pipe carries what is best. | mark blue s,a,b,t | edge green s-b b-a a-t; gray s-a b-t | row flow: 2 | note maximum flow 2
```

```python title="largest_flow.py"
from collections import deque

def largest_flow(n, pipes, source, goal):
    room = [dict() for _ in range(n)]
    for a, b, litres in pipes:
        room[a][b] = room[a].get(b, 0) + litres
        room[b].setdefault(a, 0)

    total = 0
    while True:
        came_from = {source: None}
        line = deque([source])
        while line and goal not in came_from:
            node = line.popleft()
            for other, free in room[node].items():
                if free > 0 and other not in came_from:
                    came_from[other] = node
                    line.append(other)
        if goal not in came_from:
            return total

        way, node = [], goal
        while came_from[node] is not None:
            way.append((came_from[node], node))
            node = came_from[node]
        litres = min(room[a][b] for a, b in way)
        for a, b in way:
            room[a][b] -= litres
            room[b][a] += litres              # may be taken back later
        total += litres

if __name__ == "__main__":
    pipes = [[0, 1, 3], [0, 2, 2], [1, 2, 1], [1, 3, 2], [2, 3, 3]]
    print(largest_flow(4, pipes, 0, 3))
```

```text
5
```

**Minimum cut:** at the end, look at all nodes that can still be reached from the source. The full pipes between them and the rest are a **bottleneck**. Their sum is exactly the maximum flow. If you want to send more, you must widen at least one of these pipes: widening only others brings nothing. It may not be enough, because a second bottleneck can lie behind it. In the example above, the cut is 0→1 and 0→2 (3 + 2 = 5), but the two pipes into the goal also carry only 5. So calculate again after each change. This is a famous theorem (max-flow min-cut), and very practical.

**In other clothes:** people and shifts, each person can take one shift. Source → each person (1), person → possible shift (1), shift → goal (1). The maximum flow is the largest number of shifts that can be filled. This is called **matching**.

**Ways that have nothing in common.** How many ways from s to t do not share any **link**? Give each link the capacity 1, and calculate the maximum flow. And if they shall not even share a **place**? A place has no capacity. So make two nodes out of each place, an entrance and an exit, with a pipe of capacity 1 between them. All ways through this place must go through this pipe. The minimum cut then says how many places must fail until s and t are separated.

## Worked example

**Problem: Two teams, and who is to blame?** Same question as at the beginning. But if it does not work, print a ring with an odd number of people, as a proof.

1. **Why a proof?** "Impossible" is hard to believe. "Max, Tom, Rosa: these three all dislike each other" convinces everybody.
2. **Where is the ring?** When two neighbours have the same colour, both are connected with the start by the ways on which they were found. Both ways and the link between them form a ring.
3. **What do I need?** `came_from`, as in BFS. Go back from both, until the ways meet.

```python title="blame.py"
from collections import deque

def blame(dislikes):
    near = {}
    for a, b in dislikes:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    team, came_from = {}, {}
    for start in near:
        if start in team:
            continue
        team[start], came_from[start] = 0, None
        line = deque([start])
        while line:
            node = line.popleft()
            for other in near[node]:
                if other not in team:
                    team[other], came_from[other] = 1 - team[node], node
                    line.append(other)
                elif team[other] == team[node]:
                    left, right = [node], [other]
                    while left[-1] != right[-1]:
                        left.append(came_from[left[-1]])
                        right.append(came_from[right[-1]])
                    return left + right[-2::-1]
    return None

print(blame([("Max", "Rosa"), ("Rosa", "Tom"), ("Tom", "Max"), ("Tom", "Eva")]))
print(blame([("Max", "Rosa"), ("Rosa", "Tom")]))
```

```text
['Rosa', 'Max', 'Tom']
None
```

4. **Why do both ways have the same length?** BFS goes by levels, and neighbours are at most one level apart. The same colour means both levels are even, or both odd. So they are on the same level, and both ways can go up in step.
5. `right[-2::-1]` means: from the last but one backwards. So the common meeting point is not named twice.

A program that explains its "no" is worth much more than one that only says it.

## For the second visit

### Nobody wants to exchange

> n students and n places for training. Each student has a list of favourites, and each place has a list, too. Assign them so that **nobody wants to run away**: there must be no student and no place that would both prefer each other to what they got.

This is not the largest matching. Everybody gets something here anyway. It is about peace. The method of Gale and Shapley (1962) is surprisingly simple: every free student asks the next place on their list. A place says "maybe" to the best one so far. If a better one comes, it lets the old one go, and this one goes on asking further down on their list.

```algo
title Three students ask, three places decide
node a 5,0 "student 0"
node b 5,1 "student 1"
node c 5,2 "student 2"
node x 90,0 "place 0"
node y 90,1 "place 1"
node z 90,2 "place 2"
step Student 2 asks their favourite, place 0. It is free: "maybe". | link c>x | mark green c,x
step Student 1 also asks place 0. It likes 2 better than 1: no. | mark red b; green c,x
step Student 1 asks the next one on their list, place 2. It is free: "maybe". | link b>z | mark green b,z,c,x
step Student 0 asks place 0. It likes 2 better: no. So on to place 1, which is free. | link a>y | mark green a,b,c,x,y,z | note nobody is free any more
```

```python title="stable_pairs.py"
def stable_pairs(students, places):
    """Both are lists of favourites, the best first. Returns the place of each student."""
    n = len(students)
    rank = [{s: i for i, s in enumerate(row)} for row in places]
    asked, holds, free = [0] * n, [None] * n, list(range(n))
    while free:
        s = free.pop()
        p = students[s][asked[s]]                      # the best one not asked yet
        asked[s] += 1
        old = holds[p]
        if old is None or rank[p][s] < rank[p][old]:
            holds[p] = s
            if old is not None:
                free.append(old)                       # must go on looking
        else:
            free.append(s)
    result = [None] * n
    for p, s in enumerate(holds):
        result[s] = p
    return result

print(stable_pairs([[0, 1, 2], [0, 2, 1], [0, 1, 2]], [[2, 1, 0], [0, 1, 2], [0, 1, 2]]))
```

```text
[1, 2, 0]
```

- `rank[p][s]`: on which place does student s stand in the list of place p? 0 is the favourite. So "smaller" means "better", and comparing two students costs O(1).
- `asked[s]`: how many places on their list student s has already asked. So `students[s][asked[s]]` is the next one.
- `holds[p]`: whom place p holds at the moment, or `None`.

It ends after at most n² questions, since nobody asks the same place twice. Why is nobody unhappy? Suppose a student would prefer place p. Then they have asked p earlier, and p has let them go for somebody better. And places only ever become happier. So p does not want to exchange. In the USA, young doctors are assigned to hospitals with an extended version of this method.

### A board becomes a matching

> A board with walls. Place as many towers as possible, so that no two see each other in a row or column. Walls block the view.

Without walls, each row and each column can be used once. With walls, a row falls into **pieces**, and each piece can hold one tower. The same for columns. So: each row piece is a node on the left, each column piece a node on the right. Each free cell lies in exactly one row piece and one column piece: it is a **link** between the two. A tower takes both of its pieces, so nobody else may use them. The most towers are the largest matching.

```algo
title Row pieces and column pieces
grid 1 1 x 2 / 3 3 3 3 / 4 x 5 5 / a b x d / a b c d / a x c d
names rows0 rows1 rows2 cols0 cols1 cols2
step Above: which row piece does each cell belong to? The wall x cuts row 0 into the pieces 1 and 2, and row 2 into 4 and 5. | mark blue 0:0,0:1,0:3; gray 0:2,2:1
step Below: which column piece? | mark orange 3:0,3:1,3:3; gray 3:2,5:1
step The cell at the top left is the link 1-a. A tower there takes the row piece 1 and the column piece a. | mark green 0:0,3:0 | note 5 row pieces, 4 column pieces: at most 4 towers
```

### Good to know

- **Strong groups in one walk** (*Tarjan*): `low` as for the bridges, plus a pile of all nodes that have not been given to a group yet. `low` may be updated only from nodes that are **still on the pile**: a finished group must not count as a way back. When `low` is equal to one's own number, everything above on the pile is one group.
- **Everybody has a job?** That is possible exactly if every group of k people knows at least k different jobs together (*Hall's theorem*).
- **As many nodes as possible without a link between them:** in a graph with two sides, this is the number of nodes minus the largest matching. In general graphs, nobody knows a quick method.
- **How few vehicles for all trips?** Draw an arrow if one vehicle can do the second trip after the first. Each trip stands on the left ("has a follower") and on the right ("has one before it"). Each pair of the matching saves one vehicle: n minus the matching.
- **Everybody played against everybody.** Then there is always a row in which each one has beaten the next. Insert the players one by one, each directly before the first one whom they have beaten. (The place can also be found with binary search: any place will do at which the left neighbour has beaten the new one, and the new one has beaten the right neighbour. So about n · log n games are enough.)
- **Walk through every street at least once, and return** (the postman): places with an odd number of streets are the problem. Pair them, and walk the shortest ways between the pairs twice, so that everything becomes even.

### Choosing projects

Project A brings 100, project B brings 30. Both need machine M, which costs 60. Which ones do you take?

```algo
title Projects on the left, the machine on the right
node s 3,1 "source"
node a 38,0 "A"
node b 38,2 "B"
node m 70,1 "M"
node t 98,1 "goal"
link s>a "100"
link s>b "30"
link a>m "∞"
link b>m "∞"
link m>t "60"
step Source to project: its profit. Machine to goal: its price. In between: "needs", which may never be cut. | mark blue s,t; green a,b; orange m
step Every cut is a decision. Cut the pipe to A: give up 100. Cut the pipe to B: give up 30. | edge red s-a s-b | mark blue s,t | note cut: 130, profit 0
step Or cut behind M: buy the machine for 60, and keep both projects. | edge red m-t; green s-a s-b | mark green a,b; orange m | note cut: 60, profit 130 - 60 = 70
```

You begin with all profits, 130, and lose what the cut costs. So the best profit is the sum of all profits minus the **minimum cut**: 130 - 60 = 70. The infinite pipes forbid cheating: whoever keeps a project but does not pay for its machine has not separated source and goal. If the machine cost 150, the minimum cut would be 130: give up both, profit 0. With many projects that share many machines, nobody sees the answer any more, but the program is the same. Here with the nodes 0 (source), 1 (A), 2 (B), 3 (M) and 4 (goal):

```python title="projects.py"
from largest_flow import largest_flow

never = 10**9                                          # larger than all profits together
pipes = [[0, 1, 100], [0, 2, 30], [1, 3, never], [2, 3, never], [3, 4, 60]]
print(100 + 30 - largest_flow(5, pipes, 0, 4))
```

```text
70
```

Which projects are taken? Those that can still be reached from the source after the last round, through pipes with room. (In `largest_flow`, that is `came_from` at the end.)

### More about matching

- **Its cost:** one search per person, so O(people · links). A quicker method (Hopcroft-Karp) finds many improvements in one round: O(links · √people).
- **Simply taking the first free partner** gives at least half of the maximum. Each pair of a best solution is blocked by a pair that you chose, and each of yours can block at most two, one at each end.
- **The fewest nodes that touch all links** are exactly as many as the largest matching (König's theorem, only for graphs with two sides). "How few rows and columns cover all ones of a table?" is therefore a matching between rows and columns: each row is a node on the left, each column one on the right, and each 1 is a link. An example: the table `1 1 1 / 1 0 0 / 1 0 0`. The largest matching has 2 pairs (row 0 with column 1, row 1 with column 0). And two lines are really enough: row 0 and column 0.
- **With costs per pair** ("who does what most cheaply?"), it is the assignment problem. It has methods of its own (Hungarian method, flow with costs).

## Demo lab

1. Solve `two_teams` and `weak_links` with the judge.
2. Check `weak_links` with a slow, simple version: remove each link once and count the groups. Compare both for 300 random small networks.
3. Draw your own network, at home or at work, as a list of links. Which bridges does it have?

<details>
<summary>Solution for step 2</summary>

```python title="compare.py"
from random import Random
from solutions.weak_links import weak_links
from solutions.groups import groups

def slow(n, links):
    before = groups(n, links)
    return sorted(link for i, link in enumerate(links) if groups(n, links[:i] + links[i + 1:]) > before)

# two different nodes, sorted, so that 1-2 and 2-1 are the same. The set removes duplicates
r = Random(7)
for _ in range(300):
    n = r.randint(2, 7)
    links = [list(x) for x in {tuple(sorted(r.sample(range(n), 2))) for _ in range(r.randint(1, 9))}]
    assert slow(n, links) == weak_links(n, links)
print("300 networks, same answer")
```

```text
300 networks, same answer
```

Save it next to `judge.py`. "Slow but certainly right" against "quick but complicated" is the best test that exists. For the most difficult algorithms, professionals work in this way, too.

</details>

## Exercises

**Recall**

1. When are two teams impossible?
2. When is a link to a child a bridge?
3. What do you get if you press each strong group into one node?

**Apply**

4. **Hard: Strong groups.** `python3 judge.py strong_groups`.
5. **Hard: All tickets.** `python3 judge.py use_all_tickets`.
6. **Hard: Largest flow.** `python3 judge.py largest_flow`. Then calculate with it: 3 people, 3 shifts, Ana can do 1 and 2, Ben only 1, Cem only 1. How many shifts can be filled?

**Troubleshoot**

7. `two_teams` checks only from node 0. For which input does it wrongly say True?
8. In `weak_links`, somebody leaves out `i != came`. What is then reported?
9. A flow program without the way back says 1 for a network in which 2 is possible. Draw such a network with four nodes.

**Design**

10. The network team can afford one more cable. Between which nodes should it go, so that as many bridges as possible disappear?
11. In a large program, 40 modules import each other in circles. How do you find where to begin untangling?
12. A road network: how many cars per hour can get from the stadium to the motorway, and which road should be widened?

<details>
<summary>Solutions</summary>

1. If there is a ring with an odd number of nodes.
2. If nobody below the child can get back to me or further up: `low[child] > number[me]`.
3. A graph without circles, a DAG.
4. See [Strong groups](#strong-groups-in-one-way-streets).
5. See [Every link once](#every-link-once).
6. Two: Ana takes 2, Ben or Cem takes 1.

   ```python title="shifts.py"
   from solutions.largest_flow import largest_flow

   # 0 source, 1 Ana, 2 Ben, 3 Cem, 4 to 6 shifts 1 to 3, 7 goal
   people = [[0, 1, 1], [0, 2, 1], [0, 3, 1]]
   can = [[1, 4, 1], [1, 5, 1], [2, 4, 1], [3, 4, 1]]
   shifts = [[4, 7, 1], [5, 7, 1], [6, 7, 1]]
   print(largest_flow(8, people + can + shifts, 0, 7))
   ```

   ```text
   2
   ```

7. If the ring with three people lies in another group, not connected with node 0.
8. No bridges at all. Each node believes that it has a second way back up, but it is only the link on which it came.
9. Source s, nodes a and b, goal t. All pipes 1: s→a, s→b, a→b, a→t, b→t. If the first way is s→a→b→t, then s→b and a→t remain, and there is no way from b to a. With the way back b→a, the second one is s→b→a→t: together 2.
10. Between the two ends of the longest chain of bridges: a new cable closes a ring over all bridges on the way between them. This is the longest way in a tree (lesson 21), if you press all protected parts into single nodes.
11. Find the strong groups. Each one with more than one module is a tangle. Begin with the smallest, or with the module on which most circles depend.
12. Maximum flow, with cars per hour as the litres. The minimum cut names the roads that limit it. Widening any other road brings nothing.

</details>

## Break-fix scenario

Time limit: 10 minutes. A program that splits people into two teams says True for the four in the ring, and False for three. For a list with two separate groups, it says True, although there is a ring of three in the second one.

```python title="broken.py"
def two_teams(n, dislikes):
    near = [[] for _ in range(n)]
    for a, b in dislikes:
        near[a].append(b)
        near[b].append(a)
    team = [None] * n
    team[0] = 0
    stack = [0]
    while stack:
        node = stack.pop()
        for other in near[node]:
            if team[other] is None:
                team[other] = 1 - team[node]
                stack.append(other)
            elif team[other] == team[node]:
                return False
    return True
```

Test it with `python3 judge.py two_teams broken/31.py`. Which nodes does the program never look at?

<details>
<summary>Solution</summary>

All that are not connected with node 0. There must be an outer loop over all nodes, as in `groups` of lesson 26: for each one without a colour, begin a new walk.

In graph problems, ask at once: "Is it promised that everything is connected?" If not, you need the outer loop. In this course, you have now seen this mistake in groups, in circles, and in colours.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A ring of 5 people, each one dislikes both neighbours. Are two teams enough?
- Yes
+ No

? What does "bipartite" mean?
+ The nodes can be split into two sides, and links only lead from one side to the other
- The graph has two groups
- Each node has two neighbours

? What is a bridge in a graph?
- The shortest link
+ A link whose failure splits the graph
- A link with the highest cost

? A ring with 6 nodes. How many bridges does it have? Type the number.
= 0
! Each link can fail, the other way round remains.

? A tree with 6 nodes. How many bridges does it have? Type the number.
= 5
! In a tree, every link is a bridge.

? One-way links: 0 → 1, 1 → 0, 1 → 2. How many strong groups are there? Type the number.
= 2
! 0 and 1 together, and 2 alone.

? What does the method for "every ticket once" do when it is stuck?
- It gives up
+ It writes the place down and goes one back
- It begins again

? The narrowest pipe on a way lets 4 litres through. How much can be sent along this way? Type the number.
= 4

? Why may flow run back along a pipe in the calculation?
- Because water flows back
+ To take back an earlier decision
- To make it faster

? What does the minimum cut tell you?
+ Which pipes limit the whole flow
- Which pipe is the shortest
- Where the source is
```

## Common mistakes

- **Only starting from node 0.**
- **Taking the way on which you came for a second way** (bridges).
- **Using `low` of a node instead of its `number`** in the comparison with the parent.
- **Greedy tickets** without going back.
- **Flow without a way back.**

## In production

- **Single points of failure:** bridges and articulation points, in networks and between services.
- **Circular imports** and services that call each other in a circle: strong groups.
- **Assigning:** pods to nodes, drivers to orders, people to shifts: matching and flow, often with costs. For real cases, take a finished solver such as OR-Tools.
- **Compilers** colour graphs to distribute variables among the registers of the processor. Because it is hard, they use good approximations.

## The same idea in other languages

- **[Go](/programming/go/04-functions/):** recursion is unproblematic up to millions of levels, because the stack grows. So bridges and strong groups become short.
- **[Rust](/programming/rust/16-collections/):** `petgraph` has `kosaraju_scc`, `is_bipartite_undirected` and more.
- **Python:** `networkx.bridges`, `strongly_connected_components`, `maximum_flow`. In a real program, use these.

## Oral questions

1. *Can these people be split into two teams?* Strong answer: two colours, forced decisions, odd ring as a proof, several groups. ([Two colours](#two-colours))
2. *How do you find links that must not fail?* Strong answer: slow way first; numbers, `low`, comparison. ([Bridges](#bridges-links-that-must-not-fail))
3. *What is a strong group, and what do you need it for?* Strong answer: reach each other; two walks; DAG after pressing together. ([Strong groups](#strong-groups-in-one-way-streets))
4. *Explain maximum flow and minimum cut.* Strong answer: ways with room, narrowest pipe, way back, bottleneck. ([Maximum flow](#maximum-flow))
5. *How do you test a complicated algorithm?* Strong answer: slow and simple version, many small random inputs, compare. ([Demo lab](#demo-lab))

## Cheat sheet

| Question | Way | Cost |
| --- | --- | --- |
| Two teams | Colour alternately, contradiction = no | O(N + L) |
| Bridge | DFS, `low[child] > number[me]` | O(N + L) |
| Strong groups | DFS with order of finishing, then the turned graph backwards | O(N + L) |
| Every link once | Go on, when stuck write down, turn around | O(L log L) |
| Maximum flow | BFS for a way with room, narrowest, way back | O(N · L²) |
| Matching | Flow with capacity 1 | |
| Bottleneck | What is still reachable from the source, and the full pipes at its border | |

## Primary sources

- [cp-algorithms: bridges](https://cp-algorithms.com/graph/bridge-searching.html), [strongly connected components](https://cp-algorithms.com/graph/strongly-connected-components.html), [maximum flow](https://cp-algorithms.com/graph/edmonds_karp.html)
- [NetworkX: algorithms](https://networkx.org/documentation/stable/reference/algorithms/index.html)
- [OR-Tools](https://developers.google.com/optimization)

```next
You know graphs from the first walk up to the maximum flow. The fourth toolbox is full.
The guest unpacks a small board and eight queens. "Place them so that none can attack another." Lena places four, and is stuck. She takes the last one off again, moves it by one, goes on. "So you simply try?" asks Mira. "Yes," says Lena. "But I never try the same thing twice."
/programming/dsa/32-backtracking/ | Backtracking
```
