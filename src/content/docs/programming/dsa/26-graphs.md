---
title: Graphs, BFS and DFS
description: Things and the connections between them. Store a graph, walk through it wide or deep, find groups, circles and the fewest steps.
sidebar:
  label: Graphs, BFS and DFS
  order: 26
---

*Tested with Python 3.14.6. Time: about 100 minutes with the lab.*

```story
"From here to the station," says Lena, "you go past the bakery, then the bridge. Or past the school, then the bridge." She follows the streets with her finger. Bakery, bridge, school, café, bakery, bridge...
"You have been here before," says the guest from table 7.
In the tree, that could never happen. Here, one can walk in circles for ever. Lena takes a pencil and puts a small tick at every crossing that she has seen. It is the most important tick of the whole course.
```

```guess
? What does the tick at the crossing prevent?
- That you forget a crossing
+ That you walk in circles for ever, and do the same work again and again
- That the way becomes too long
! In a graph, there may be many ways to the same place. The tick says: "I have been here." Every program about graphs has it, and every beginner forgets it once.
```

## The basics first

### Nodes and links

A **graph** is a set of **nodes** (things) and **links** (connections; also called edges). That is all. A tree is a special graph: no circles, and everything is connected.

```algo
title The quarter
node c 8,1 "café"
node b 36,0 "bakery"
node s 36,2 "school"
node r 64,1 "bridge"
node t 92,1 "station"
link c b
link c s
link b r
link s r
link r t
step Crossings are nodes, streets are links. | mark blue c,b,s,r,t
step The neighbours of the bridge are the bakery, the school and the station. | mark orange r; green b,s,t
step café, bakery, bridge, school, café: a circle. A tree has none. | mark red c,b,r,s | edge red c-b b-r r-s s-c
```

Some words that you need:

- **Directed or not:** a one-way street leads from a to b, but not back. "a follows b" is directed, "a is married to b" is not.
- **Weighted or not:** a link can have a number: kilometres, minutes, costs. (Lesson 29)
- **Connected:** everybody can reach everybody.

### How do you store it?

A list of neighbours for each node. This is called an **adjacency list**:

```python title="store.py"
def neighbours(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)          # leave this out for one-way streets
    return near

# 0 café, 1 bakery, 2 school, 3 bridge, 4 station
print(neighbours(5, [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]]))
```

```text
[[1, 2], [0, 3], [0, 3], [1, 2, 4], [3]]
```

If the nodes have names instead of numbers, take `defaultdict(list)` (lesson 06). The other way is a table n × n with 1 for "connected" (**matrix**). It answers "are a and b neighbours?" at once, but needs n² cells: for 100,000 nodes, that is 10 billion. So nearly always take the list.

| | List of neighbours | Matrix |
| --- | --- | --- |
| Space | O(nodes + links) | O(nodes²) |
| All neighbours of a node | as many as there are | O(nodes) |
| Is a–b connected? | look through the list | O(1) |

### Two ways to walk

The same two as with trees, plus the tick:

- **DFS** (deep): go on until it goes no further, then back. With recursion or a stack.
- **BFS** (wide): first all neighbours, then their neighbours. With a queue.

> How many groups are there? (On LeetCode: 547, Number of Provinces, and 323. Medium.)

Go through all nodes. If one has no tick yet, it belongs to a new group. Walk from there to everybody in reach, and tick them:

```python title="groups.py"
def groups(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)

    seen = [False] * n
    count = 0
    for start in range(n):
        if seen[start]:
            continue
        count += 1
        seen[start] = True
        stack = [start]
        while stack:
            node = stack.pop()
            for other in near[node]:
                if not seen[other]:
                    seen[other] = True
                    stack.append(other)
    return count

print(groups(5, [[0, 1], [1, 2], [3, 4]]))
```

```text
2
```

**Cost:** each node goes on the pile once, each link is looked at twice. **O(nodes + links).** This is the best possible, because you must look at everything at least once.

"Each link is looked at twice" is a useful rule of its own: if you add up the number of neighbours of all nodes, you get **exactly two times the number of links**, because each link is counted at both of its ends. This has a surprising consequence: at a party, the number of people who have shaken an **odd** number of hands is always even. Why? The sum of all handshakes is even. The people with an even number add up to something even. So the odd numbers must also add up to something even, and that only works if there is an even number of them.

:::tip[First visit?]
Learn to build the list of neighbours, and the BFS below, until you can write both without looking. They are the most frequent building blocks in interviews. "Words as nodes" shows what the pattern can do.
:::

## Why this matters

"If I restart this database, what is affected?" Services call services. Someone in the team knows the answer, but is on holiday. The list of who calls whom exists. It is a graph. "What is affected" is a walk from the database along the reversed links. Fifteen lines.

Computer networks, dependencies between packages, permissions through groups, links between web pages, roads, friendships, the steps of a pipeline: all of these are graphs. Whoever recognises it has three finished tools: walk, shortest path, order.

## Objectives

After this page you can:

- store a graph as a list of neighbours
- walk through it, deep and wide, without running in circles
- count groups, and check whether something can be reached
- find the way with the fewest steps, and print it
- recognise a circle, and check whether a graph is a tree
- see graphs in problems in which none are mentioned

## Prerequisites

- [Queues](/programming/dsa/15-queues/) and [Stacks](/programming/dsa/13-stacks/)
- [Binary trees](/programming/dsa/20-binary-trees/): DFS and BFS

## Mental model

```mermaid
flowchart LR
  T["to do: a line or a pile"] --> N["take one node"]
  N --> Q{"neighbour has a tick?"}
  Q -->|yes| S["skip it"]
  Q -->|no| A["tick it, put it in the line"]
  A --> T
```

DFS and BFS are **nearly the same program**. Only the place where you take the next one differs: from the end (stack, deep) or from the front (queue, wide). For "who can be reached?" that is enough. (Where the exact order of a deep walk matters, as with circles in lesson 28, use recursion, or a stack that remembers how far each node has got.) With a heap, which takes the nearest one, you get Dijkstra (lesson 29).

**Water:** BFS is like water that spreads from a point: after one second it is at all places with distance 1, after two seconds at all with distance 2. This is why it finds the fewest steps.

## In depth

### The fewest steps

> Return the number of links on the shortest way.

```algo
title BFS from the café
node c 8,1 "café"
node b 36,0 "bakery"
node s 36,2 "school"
node r 64,1 "bridge"
node t 92,1 "station"
link c b
link c s
link b r
link s r
link r t
row line: café
step The start has the distance 0. | mark blue c | label c=0
step Take the café. Its neighbours get 1 and go into the line. | mark green c; blue b,s | label b=1 | label s=1 | row line: bakery school
step Take the bakery. The café has a number already. The bridge gets 2. | mark green c,b; blue s,r | label r=2 | row line: school bridge
step Take the school. The bridge has a number already: skip it. | mark green c,b,s; blue r | row line: bridge
step Take the bridge. The station gets 3. | mark green c,b,s,r; blue t | label t=3 | row line: station | note 3 steps
```

```python title="fewest_steps.py"
from collections import deque

def fewest_steps(n, links, start, goal):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)

    distance = {start: 0}                 # it is the tick and the distance in one
    line = deque([start])
    while line:
        node = line.popleft()
        if node == goal:
            return distance[node]
        for other in near[node]:
            if other not in distance:
                distance[other] = distance[node] + 1
                line.append(other)
    return -1

print(fewest_steps(6, [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]], 0, 4))
```

```text
3
```

**Tick when putting in, not when taking out.** Otherwise the bridge would be in the line twice: once from the bakery, once from the school. In dense graphs, the line would explode. This is the most frequent mistake in BFS.

**DFS does not find the shortest way.** It finds *some* way. It could go once around the whole city first.

**Print the way:** remember for each node from where you came, and go back from the goal:

```python title="print_way.py"
from collections import deque

near = {"café": ["bakery", "school"], "bakery": ["café", "bridge"], "school": ["café", "bridge"],
        "bridge": ["bakery", "school", "station"], "station": ["bridge"]}

def way(start, goal):
    came_from = {start: None}
    line = deque([start])
    while line:
        node = line.popleft()
        for other in near[node]:
            if other not in came_from:
                came_from[other] = node
                line.append(other)
    if goal not in came_from:
        return []                        # it was never reached
    result = []
    node = goal
    while node is not None:
        result.append(node)
        node = came_from[node]
    return result[::-1]

print(way("café", "station"))
```

```text
['café', 'bakery', 'bridge', 'station']
```

`came_from` is also the tick: whoever is in it has been seen. If the goal is not in it, there is no way. Without this check, going back would end in a `KeyError`.

### What is one step?

BFS counts steps. So the most important question is: **what shall count as one step?**

> Bus lines are given as lists of stops. How many buses must you take at least to get from stop a to stop b? (On LeetCode: 815, Bus Routes. Hard.)

If the nodes are stops, and neighbouring stops are linked, BFS finds the way with the fewest **stops**. But we want the fewest **buses**. So one step must be "take one line, and ride as far as you like":

```algo
title Line X: 1 2 7. Line Y: 3 6 7. From 1 to 6
node a 0,1 "1"
node x 25,1 "X"
node b 45,0 "2"
node c 50,2 "7"
node y 75,1 "Y"
node d 100,0 "3"
node e 100,2 "6"
link a x
link x b
link x c
link c y
link y d
link y e
step Lines and stops are both nodes. A line is linked to each of its stops. | mark orange x,y; blue a
step Take X: all its stops are reached with one bus, no matter how far away they are. | mark orange x; green a,b,c | row buses: 1
step At 7, one can change to Y. All its stops are reached with two buses. | mark orange x,y; green c,d,e | row buses: 2 | note found: 2
```

```python title="fewest_buses.py"
from collections import defaultdict, deque

def fewest_buses(lines, start, goal):
    stops_at = defaultdict(list)                    # stop -> lines that stop there
    for number, stops in enumerate(lines):
        for stop in stops:
            stops_at[stop].append(number)
    buses, used = {start: 0}, set()
    line = deque([start])
    while line:
        here = line.popleft()
        if here == goal:
            return buses[here]
        for number in stops_at[here]:
            if number in used:                      # each line only once
                continue
            used.add(number)
            for stop in lines[number]:
                if stop not in buses:
                    buses[stop] = buses[here] + 1
                    line.append(stop)
    return -1

print(fewest_buses([[1, 2, 7], [3, 6, 7]], 1, 6), fewest_buses([[1, 2], [3, 4]], 1, 4))
```

```text
2 -1
```

Without `used`, a line with 10,000 stops would be walked through anew at each of its stops. With it, each entry is looked at once.

**BFS from both ends.** If the **goal** is known exactly, and the steps can also be walked backwards, begin at both ends, always with the smaller of the two borders, and stop when they meet. What does it save? With 10 neighbours each and a distance of 6, one side looks at about 10⁶ nodes. Two sides with 3 steps each look at about 2 · 10³. It does not work if there are thousands of possible goals, or if you only know what the goal must be like.

**When the missing links are given.** "Everybody knows everybody, except these pairs. Into how many groups does everything fall?" With 100,000 people, you cannot write down all links. So turn the walk around. Do not go through the neighbours of a person, but through **all who have not been reached yet**. Whoever is not on this person's list of exceptions is reached now:

```python title="almost_all_know.py"
def almost_all_know(n, strangers):
    exceptions = [set() for _ in range(n)]
    for a, b in strangers:
        exceptions[a].add(b)
        exceptions[b].add(a)
    free, groups = set(range(n)), 0             # free: not reached yet
    while free:
        groups += 1
        todo = [free.pop()]
        while todo:
            person = todo.pop()
            reached = free - exceptions[person]     # a new set: free itself is not changed while reading
            free -= reached
            todo.extend(reached)
    return groups

print(almost_all_know(4, [[0, 1], [0, 2], [0, 3]]), almost_all_know(4, [[0, 1], [2, 3]]))
```

```text
2 1
```

In the first example, nobody knows person 0. Is it quick? `free - exceptions[person]` looks at everybody who is still free. Each look has one of two results: either the other one is reached, and leaves `free` for ever, or the pair stands in the list of strangers. So all looks together cost O(people + pairs).

### Can I get everywhere?

> Room 0 is open. In each room lie keys for others. Do you get into all of them? (On LeetCode: 841, Keys and Rooms. Medium.)

A room is a node, a key is a **directed** link. The list of neighbours is already given: `rooms[i]`. So walk, and count:

```python title="opens_all.py"
def opens_all(rooms):
    seen = {0}
    stack = [0]
    while stack:
        for key in rooms[stack.pop()]:
            if key not in seen:
                seen.add(key)
                stack.append(key)
    return len(seen) == len(rooms)

print(opens_all([[1], [2], [3], []]), opens_all([[1, 3], [3, 0, 1], [2], [0]]))
```

```text
True False
```

### Is it a tree?

> Everybody is connected, and there is no circle. (On LeetCode: 261, Graph Valid Tree. Medium.)

You could search for a circle. But there is a beautiful shortcut. A tree with n nodes has **exactly n - 1 links**: each node except the root hangs on one. With fewer, something is unconnected. If it is n - 1 and everything is connected, there can't be a circle, because a circle would be one link too many.

```python title="is_tree.py"
def is_tree(n, links):
    if len(links) != n - 1:
        return False
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    seen = {0}
    stack = [0]
    while stack:
        for other in near[stack.pop()]:
            if other not in seen:
                seen.add(other)
                stack.append(other)
    return len(seen) == n

print(is_tree(5, [[0, 1], [0, 2], [0, 3], [1, 4]]), is_tree(4, [[0, 1], [1, 2], [2, 0]]))
```

```text
True False
```

**To find a circle in an undirected graph:** if you meet a neighbour with a tick that is **not** the one you just came from, there is a circle. Why this exception? Take only two places, a and b, and one street. From a you come to b, and b sees a, which has a tick. That is the way back, and no circle. So put a pair on the pile: the node, and from where you came:

```python title="circle_undirected.py"
def has_circle(near):
    seen = set()
    for start in near:
        if start in seen:
            continue
        seen.add(start)
        stack = [(start, None)]
        while stack:
            node, before = stack.pop()
            for other in near[node]:
                if other == before:
                    continue                  # only the way back
                if other in seen:
                    return True
                seen.add(other)
                stack.append((other, node))
    return False

print(has_circle({"a": ["b"], "b": ["a", "c"], "c": ["b"]}))
print(has_circle({"a": ["b", "c"], "b": ["a", "c"], "c": ["a", "b"]}))
```

```text
False
True
```

In directed graphs, it is different, see lesson 28.

This version assumes at most one street between two places. If there are **two** streets between a and b, they form a circle, but `other == before` ignores the second one. Then give the streets numbers, and ignore only the **number** on which you came.

(The **shortest** circle needs more. It waits [at the end of the page](#the-shortest-circle).)

### Recursion or a stack?

DFS with recursion is shorter:

```python title="deep.py"
def walk(node, near, seen):
    seen.add(node)
    for other in near[node]:
        if other not in seen:
            walk(other, near, seen)

seen = set()
walk(0, [[1, 2], [0, 3], [0, 3], [1, 2, 4], [3]], seen)
print(sorted(seen))
```

```text
[0, 1, 2, 3, 4]
```

But a chain of 100,000 nodes is no problem for the stack, and a `RecursionError` for recursion. On LeetCode, up to a few thousand nodes are fine in Python. In real programs, use the stack.

**The best of both.** BFS finds the shortest way, but keeps a whole ring in memory. In a puzzle with 10 moves at each point, ring 9 has a billion positions. DFS only remembers the present way, but does not find the shortest one. So run DFS with a **limit on the depth**: first 1, then 2, then 3, each time from the beginning. The first limit at which the goal is found is the length of the shortest way. Is it not wasteful to begin again every time? Hardly: with 10 moves at each point, the last ring is ten times as large as the one before, so all earlier rounds together cost only about a tenth more. This is called **iterative deepening**. It is not suitable where many ways lead to the same position, because these are visited again and again.

## Worked example

**Problem: Words as nodes.** From `hit` to `cog`. In each step, change one letter, and each word in between must be in the list `hot, dot, dog, lot, log, cog`. How many words has the shortest row? 5: hit, hot, dot, dog, cog. (On LeetCode: 127, Word Ladder. Hard.)

1. **Is this a graph?** "In each step", "shortest": yes! A word is a node. Two words are neighbours if they differ in one letter. BFS.
2. **How do I find the neighbours?** Compare each with each: 5,000 words, 25 million comparisons. Better the other way: change each letter of the word into each of the 26, and look whether the result is in the **set**. For five letters, these are 130 attempts.
3. **Ticks:** remove a word from the set as soon as it is in the line.
4. **Count:** words, not steps. So begin with 1.

```algo
title Words are places, one changed letter is a street
node hit 5,1 "hit"
node hot 25,1 "hot"
node dot 45,0 "dot"
node lot 45,2 "lot"
node dog 70,0 "dog"
node log 70,2 "log"
node cog 93,1 "cog"
link hit hot
link hot dot
link hot lot
link dot lot
link dot dog
link lot log
link dog log
link dog cog
link log cog
step Word 1: hit. Its only neighbour in the list is hot. | mark blue hit
step Word 2: hot. | mark gray hit; blue hot
step Word 3: dot and lot, both one letter away from hot. | mark gray hit,hot; blue dot,lot
step Word 4: dog and log. | mark gray hit,hot,dot,lot; blue dog,log
step Word 5: cog. The water has reached the goal. | mark gray hit,hot,dot,lot,dog,log; green cog | note 5 words
```

```python title="word_ladder.py"
from collections import deque
from string import ascii_lowercase

def word_ladder(start, goal, words):
    left = set(words)
    left.discard(start)
    line = deque([(start, 1)])
    while line:
        word, count = line.popleft()
        if word == goal:
            return count
        for i in range(len(word)):
            for c in ascii_lowercase:
                other = word[:i] + c + word[i + 1:]
                if other in left:
                    left.remove(other)
                    line.append((other, count + 1))
    return 0

print(word_ladder("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]))
```

```text
5
```

5. **Cost:** words × length × 26 attempts, and each attempt builds a word of this length.
6. **Faster:** BFS from both ends at once, always from the smaller side. Water that spreads from two points meets in the middle, and has covered much less area. This is called **bidirectional BFS**.

No word in the problem said "graph". **If there are states and steps between them, and the smallest number is wanted, it is BFS.** Rubik's cube, sliding puzzles, the lock with four wheels (752), the smallest number of coins: the nodes are the states.

## For the second visit

### The shortest circle

> How many links does the shortest circle of a graph have? (On LeetCode: 2608, Shortest Cycle in a Graph. Hard.)

Run a BFS from **each** node. If a link that is not the way back connects two nodes that have both been reached, with d1 and d2 steps, there is a circle with **at most** d1 + d2 + 1 links. Why "at most"? The first part of both ways may be the same, and is then counted twice:

```algo
title BFS from S. The link c-d closes a circle
node s 5,1 "S"
node a 35,1 "a"
node c 70,0 "c"
node d 70,2 "d"
link s a
link a c
link a d
link c d
step c and d are both reached after 2 steps. Together with the link between them: 2 + 2 + 1 = 5. | mark blue s,a,c,d | edge orange c-d
step But the piece from S to a belongs to both ways. The circle has only 3 links. | mark green a,c,d; gray s | edge green a-c a-d c-d
step The BFS that begins at a counts right: 1 + 1 + 1 = 3. | mark orange a; green c,d | edge green a-c a-d c-d | note the smallest number of all starts
```

So the smallest number over all starts is the answer. If the start itself lies on the shortest circle, nothing is counted twice.

```python title="shortest_circle.py"
from collections import deque

def shortest_circle(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    best = float("inf")
    for start in range(n):
        steps, came_from = {start: 0}, {start: -1}
        line = deque([start])
        while line:
            node = line.popleft()
            for other in near[node]:
                if other not in steps:
                    steps[other], came_from[other] = steps[node] + 1, node
                    line.append(other)
                elif other != came_from[node]:
                    best = min(best, steps[node] + steps[other] + 1)
    return best if best < float("inf") else -1

print(shortest_circle(4, [[0, 1], [1, 2], [1, 3], [2, 3]]), shortest_circle(3, [[0, 1], [1, 2]]))
```

```text
3 -1
```

One BFS costs O(nodes + links), and there is one per node: O(nodes · (nodes + links)).

## Demo lab

## Demo lab

1. Solve `groups`, `fewest_steps` and `is_tree` with the judge.
2. In `fewest_steps`, set the tick only when taking out. Count how often `append` is called for a graph with 12 nodes in which everybody is connected with everybody.
3. Print the way in `word_ladder`, and not only its length.

<details>
<summary>Solutions for steps 2 and 3</summary>

```python title="late_tick.py"
from collections import deque

def puts(n, early):
    seen, line, count = {0}, deque([0]), 1
    done = set()
    while line:
        node = line.popleft()
        if not early:
            if node in done:
                continue
            done.add(node)
        for other in range(n):
            if other != node and (other not in seen if early else other not in done):
                seen.add(other)
                line.append(other)
                count += 1
    return count

print("early:", puts(12, True), " late:", puts(12, False))
```

```text
early: 12  late: 67
```

With the early tick, each node goes in once. With the late one, it is once per link. The result is the same here, but the memory is not. And without the check `if node in done`, the program would work through whole branches again and again.

Step 3: `came_from = {start: None}` at the beginning, and `came_from[other] = word` in the line below `left.remove(other)`. At the goal, go back as in `way`: `hit, hot, dot, dog, cog`. The removed words are the ticks, so each word gets exactly one entry.

</details>

## Exercises

**Recall**

1. What makes a graph a tree?
2. Why does BFS find the fewest steps, and DFS does not?
3. When is a matrix better than a list of neighbours?

**Apply**

4. **Medium: Rooms.** `python3 judge.py opens_all`.
5. **Hard: Word ladder.** `python3 judge.py word_ladder`.
6. A lock has four wheels with 0 to 9, it shows `0000`. One step turns one wheel by one (from 9 to 0 as well). Some positions are forbidden. How many steps to the goal? Describe nodes, links and method, then write it. (On LeetCode: 752. Medium.)

**Troubleshoot**

7. `near = [[]] * n` instead of `[[] for _ in range(n)]`. What happens with the first link?
8. A walk through web pages never ends, although each page gets a tick. The addresses are `...?page=1`, `...?page=2`, and so on. What helps?
9. For the links `[[0, 1]]`, "can 1 reach 0?" says no in your program. What did you forget? When would "no" be right?

**Design**

10. "Which services are affected if the database fails?" The list says "A calls B". In which direction do you walk?
11. People you may know: friends of friends who are not your friends yet, sorted by the number of common friends. How do you calculate this for one person?
12. A graph has 3 billion nodes and does not fit into memory. How could a BFS work?

<details>
<summary>Solutions</summary>

1. Everything is connected, and there is no circle. Then it has exactly n - 1 links.
2. BFS visits the nodes in the order of their distance. DFS goes deep first and may arrive by a long way round.
3. If there are nearly all links that are possible (dense), or if you ask very often "are a and b connected?", with few nodes.
4. See [Can I get everywhere](#can-i-get-everywhere).
5. See [Worked example](#worked-example).
6. Node: a position, such as `"0120"`, at most 10,000 of them. Links: 8 per node (four wheels, two directions). BFS from `0000`, and forbidden ones have a tick from the beginning:

   ```python title="lock.py"
   from collections import deque

   def turns(forbidden, goal):
       seen = set(forbidden)
       if "0000" in seen:
           return -1
       seen.add("0000")
       line = deque([("0000", 0)])
       while line:
           state, steps = line.popleft()
           if state == goal:
               return steps
           for i in range(4):
               for change in (1, -1):
                   digit = str((int(state[i]) + change) % 10)
                   other = state[:i] + digit + state[i + 1:]
                   if other not in seen:
                       seen.add(other)
                       line.append((other, steps + 1))
       return -1

   print(turns(["0201", "0101", "0102", "1212", "2002"], "0202"))
   ```

   ```text
   6
   ```

7. All nodes share **one** list (lesson 05). Everybody is suddenly a neighbour of everybody.
8. There are infinitely many nodes. Limit the depth, the number of pages per site, or simplify the addresses.
9. The second `append`, for the other direction. If the links are one-way streets, "no" is right.
10. Against the arrows: from the database to all who call it, then to those who call them. So store "who calls me", too.
11. For each friend, go through their friends, and count with a `Counter`. Leave out yourself and your friends. This is a BFS that stops after two steps.
12. Level by level with files: the current level is a sorted file. Read the neighbours of all its nodes, sort, remove duplicates and everything seen in earlier levels, and write the next file. Distributed systems do it in the same way, with one part of the nodes per machine.

</details>

## Break-fix scenario

Time limit: 10 minutes. A function should count the fewest steps. For the quarter, it returns 3, correct. For a ring of 5 crossings, it says 3 where 2 steps are enough.

```python title="broken.py"
def fewest_steps(n, links, start, goal):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    distance = {start: 0}
    line = [start]
    while line:
        node = line.pop()
        if node == goal:
            return distance[node]
        for other in near[node]:
            if other not in distance:
                distance[other] = distance[node] + 1
                line.append(other)
    return -1
```

Test it with `python3 judge.py fewest_steps broken/26.py`. Which one word makes a BFS out of this?

<details>
<summary>Solution</summary>

`line.pop()` takes the **last** one. So it is a stack, and the walk goes deep. It must be a `deque` and `popleft()`.

It is a treacherous mistake: the program finds the goal, and says something plausible. It is right for all trees and for many small graphs. Test shortest ways always with a graph that has a **long and a short** way.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a tree with 10 nodes have? Type the number of links.
= 9

? Which structure does BFS need?
+ A queue
- A stack
- A heap

? What does a walk through a whole graph cost?
- O(nodes)
+ O(nodes + links)
- O(nodes * links)

? When do you set the tick in BFS?
+ When the node is put into the line
- When it is taken out
- At the end

? Links: 0-1, 1-2, 3-4, and node 5 alone. How many groups are there? Type the number.
= 3

? The nodes are train lines, and two lines are linked if they share a station. You want the way with the fewest changes. What do you take?
- DFS
+ BFS
- Sorting

? "Ana follows Ben." What kind of link is it?
+ Directed
- Undirected
- Weighted

? Links: 0-1, 1-2, 2-3, 0-3. How many steps is it from 0 to 3? Type the number.
= 1
! There is a direct link.

? How do you print the way, and not only its length?
- Print each node that you take out
+ Remember for each node where you came from, and go back from the goal
- Run it twice

? In the word ladder, what is a node?
- A letter
+ A word
- A step
```

## Common mistakes

- **No tick.** Endless loop.
- **Tick too late.** Too much memory and time.
- **Forgetting one direction** in undirected graphs.
- **Starting only at node 0**, although the graph has several groups.
- **DFS for shortest ways.**

## In production

- **Impact analysis, permissions through groups, garbage collection:** "what can be reached from here?" A garbage collector ticks everything that can be reached, and frees the rest.
- **Crawlers** are BFS with a tick for each address, and with politeness (pauses).
- **Networks:** the rule that switches must not form a circle is so important that they have a protocol for it: Spanning Tree. See the [networking course](/networking/).
- **Circular dependencies** between packages or modules are found with the methods from lesson 28.

## The same idea in other languages

- **[Go](/programming/go/06-maps/):** `[][]int` for the neighbours, `[]bool` for the ticks, a slice as the queue. Recursion is safe to a much greater depth.
- **[Rust](/programming/rust/16-collections/):** `Vec<Vec<usize>>`. Numbers instead of pointers avoid all trouble with ownership.
- **Java:** `List<List<Integer>>` and `ArrayDeque`.

## Oral questions

1. *How do you store a graph?* Strong answer: list of neighbours versus matrix, space, when which. ([How do you store it](#how-do-you-store-it))
2. *What is the difference between DFS and BFS?* Strong answer: stack versus queue, same program; shortest ways, memory. ([Two ways to walk](#two-ways-to-walk))
3. *Why does BFS find the shortest way?* Strong answer: levels by distance; only without weights. ([The fewest steps](#the-fewest-steps))
4. *Is this graph a tree?* Strong answer: n - 1 links and connected, why this is enough. ([Is it a tree](#is-it-a-tree))
5. *How do you recognise a graph problem that does not look like one?* Strong answer: states and steps; word ladder, lock. ([Worked example](#worked-example))

## Cheat sheet

| Task | Code |
| --- | --- |
| Neighbours | `near = [[] for _ in range(n)]`, `near[a].append(b)`, and back |
| Walk | `seen = {start}`, `todo = [start]`, take, for each neighbour without a tick: tick, put in |
| Deep or wide | `pop()` or `popleft()` |
| Fewest steps | BFS, `distance[other] = distance[node] + 1` |
| Print the way | `came_from`, go back from the goal, turn around |
| Groups | For each node without a tick: count 1, walk |
| Tree | `len(links) == n - 1` and one group |
| States | Node = state, link = allowed step |
| Cost | O(nodes + links) |

## Primary sources

- [cp-algorithms: breadth-first search](https://cp-algorithms.com/graph/breadth-first-search.html) and [depth-first search](https://cp-algorithms.com/graph/depth-first-search.html)
- [NetworkX](https://networkx.org/documentation/stable/), the usual Python package for graphs

```next
You store graphs, walk through them wide and deep, and never in circles.
On the wall hangs an old sea map, drawn on squared paper. Blue squares, brown squares. "How many islands are these?" asks Mira. Lena looks for the nodes and links and finds none. "They are there," says the guest. "You are looking at four hundred nodes."
/programming/dsa/27-grid-graphs/ | Grids as graphs
```
