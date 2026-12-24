---
title: Shortest paths
description: Dijkstra step by step, limits on the number of stops, negative costs with Bellman-Ford, all pairs with Floyd-Warshall, and when to use which.
sidebar:
  label: Shortest paths
  order: 29
---

*Tested with Python 3.14.6. Time: about 115 minutes with the lab.*

```story
Lena writes the minutes on the streets. Café to bakery: 4. Café to school: 1. School to bakery: 2.
"So to the bakery it takes 4 minutes," says Mira.
"Three," says Lena. "By way of the school." She crosses out the 4. And in this moment she sees the problem: when may she be **certain** that a number will not be crossed out again?
"Look at the smallest number that is still open," says the guest from table 7. "Who could make it smaller?"
```

```guess
? Among all places that are not finished yet, the school has the smallest number, 1. Can a detour over another open place make it smaller?
- Yes, always possible
+ No, because every other open place is already at least 1 minute away
- Only if there are many streets
! Each detour leads over a place that costs at least as much, and then something is added. So the smallest open number is final. This single thought is Dijkstra's algorithm. (It needs one condition: no street with negative minutes.)
```

## The basics first

### Dijkstra

BFS takes the node which was **found first**. Dijkstra takes the one that is **nearest**. Everything else stays the same. "Always the nearest one" is a heap (lesson 23).

```algo
title From the café: always the smallest open number
node c 8,1 "café"
node s 38,2 "school"
node b 58,0 "bakery"
node h 92,1 "hall"
link c b "4"
link c s "1"
link s b "2"
link b h "5"
link s h "9"
row open: café_0
step The café is 0 minutes from itself. | mark blue c | label c=0
step Take the café: it is final. Bakery 4, school 1. | mark green c; blue b,s | label b=4 | label s=1 | row open: school_1 bakery_4
step Take the smallest: the school with 1. It is final. By way of it, the bakery costs 1 + 2 = 3, better than 4. The hall: 1 + 9 = 10. | mark green c,s; blue b,h | label b=3 | label h=10 | row open: bakery_3 bakery_4 hall_10
step Take the bakery with 3. The hall: 3 + 5 = 8, better than 10. | mark green c,s,b; blue h | label h=8 | row open: bakery_4 hall_8 hall_10
step "bakery 4" is old: the bakery is final with 3. Throw it away. | mark green c,s,b; blue h | row open: hall_8 hall_10
step Take the hall with 8. Finished. | mark green c,s,b,h | row open: hall_10 | note 8 minutes
```

> Return the shortest times from a start to all nodes. (On LeetCode: 743, Network Delay Time. Medium.)

```python title="times_from.py"
import heapq

def times_from(n, roads, start):
    near = [[] for _ in range(n)]
    for a, b, minutes in roads:
        near[a].append((b, minutes))

    best = [-1] * n
    heap = [(0, start)]
    while heap:
        time, node = heapq.heappop(heap)
        if best[node] != -1:
            continue                            # an old entry: already final
        best[node] = time
        for other, minutes in near[node]:
            if best[other] == -1:
                heapq.heappush(heap, (time + minutes, other))
    return best

print(times_from(4, [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 5]], 0))
```

```text
[0, 3, 1, 8]
```

- The **time comes first** in the pair, because the heap compares the first value.
- A node can be in the heap several times. The first time it comes out, it has its best time. Later entries are old. This is the lazy deletion of lesson 23.
- **The tick is set when taking out**, not when putting in, unlike in BFS! When putting in, you don't know yet whether a better way will come.

**Cost:** O(links · log links).

:::tip[First visit?]
Dijkstra is the most important one. Learn it by heart, it is only `BFS` with a heap. Then read the table "Which one when". Bellman-Ford and Floyd-Warshall are short, and you can look at them on your second visit. "More from the same algorithm" and the end of the page are a collection for later.
:::

## Why this matters

Each router that speaks OSPF runs exactly this program. It knows all links with their costs, and calculates the shortest way to every other router. In the [networking course](/networking/), you configure it. Here, you see its core: 15 lines.

Navigation, flight searches, delivery routes, the movement of figures in games, the cheapest exchange between currencies: shortest paths, each with a small extra condition. This page shows which condition needs which algorithm.

## Objectives

After this page you can:

- write Dijkstra with a heap, and say why it is correct
- say when it gives wrong answers
- find the cheapest way with a limited number of stops
- change the meaning of "length" (largest single step instead of sum)
- find negative circles with Bellman-Ford
- calculate the distances between all pairs
- choose the right algorithm

## Prerequisites

- [Graphs](/programming/dsa/26-graphs/): BFS
- [Heaps](/programming/dsa/23-heaps/)

## Mental model

```mermaid
flowchart TB
  Q{"what do the links cost?"} -->|all the same| B["BFS"]
  Q -->|different, never negative| D["Dijkstra"]
  Q -->|negative possible, or a limit on the number of links| F["Bellman-Ford"]
  Q -->|between all pairs, few nodes| W["Floyd-Warshall"]
  Q -->|no circles| T["topological order, then one walk"]
```

**Water again:** in BFS, it needs the same time for each pipe. In Dijkstra, the pipes have different lengths. The heap is the clock: it says which place is reached next.

All of these methods use a single step, called **relaxing** a link: "Is the way to b by way of a shorter than the one I know? Then write it down." They only differ in the **order** of the links.

## In depth

### At most so many stops

> The cheapest flight from start to goal with at most `stops` stops. (On LeetCode: 787, Cheapest Flights Within K Stops. Medium.)

Plain Dijkstra is wrong here. It finds the cheapest way to an airport, and forgets a more expensive one that has **fewer stops**, which might be the only one allowed.

A simple method: work in **rounds**. After round 1 you know the cheapest prices with one flight, after round 2 with at most two flights, and so on. `stops` stops are `stops + 1` flights:

```python title="cheapest_flight.py"
def cheapest_flight(n, flights, start, goal, stops):
    far = float("inf")
    best = [far] * n
    best[start] = 0
    for _ in range(stops + 1):
        new = best[:]                             # a copy!
        for a, b, price in flights:
            if best[a] + price < new[b]:
                new[b] = best[a] + price
        best = new
    return best[goal] if best[goal] < far else -1

flights = [[0, 1, 100], [1, 2, 100], [2, 3, 100], [0, 3, 500]]
print(cheapest_flight(4, flights, 0, 3, 1), cheapest_flight(4, flights, 0, 3, 2))
```

```text
500 300
```

**Why the copy?** Without it, a price from this round could be used in the same round. Then two flights would be made in one round, and the limit would no longer hold. `best` is always the state **before** the round.

`float("inf")` is infinity: larger than every number, and infinity plus 100 is still infinity.

### Negative costs: Bellman-Ford

Sometimes a link gives something back: a discount, energy when driving downhill. Then the thought from the beginning fails: "the smallest open number is final" is no longer true, because a later link can make something cheaper.

If you let the rounds run without a limit, that is the **Bellman-Ford** algorithm. It needs no copy, because nobody counts the flights any more:

```python title="bellman_ford.py"
def with_discounts(n, roads, start):
    best = [float("inf")] * n
    best[start] = 0
    for number in range(1, n):                     # n - 1 rounds
        for a, b, cost in roads:
            best[b] = min(best[b], best[a] + cost)
        print("round", number, best)
    return best

with_discounts(4, [[1, 3, 2], [2, 1, -3], [0, 1, 4], [0, 2, 5]], 0)
```

```text
round 1 [0, 4, 5, inf]
round 2 [0, 2, 5, 6]
round 3 [0, 2, 5, 4]
```

Round 1 finds the direct way to 1, with cost 4. Round 2 finds the better one: by way of 2, with 5 - 3 = 2. Round 3 brings the good news on to 3. Dijkstra would have declared the 4 final.

Why are n - 1 rounds enough? The shortest way has at most n - 1 links (otherwise it would visit a place twice), and each round makes at least one more link right. So after n - 1 rounds, nothing may change any more. **If something does change in round n, there is a circle in which one gets cheaper with every lap.** Then there is no shortest way to all places that can be reached from this circle: one more lap always makes it cheaper. For places that the circle does not lead to, the values are still right.

If you only want to know **whether** there is such a circle, begin with 0 everywhere: then you also find circles that cannot be reached from one certain start.

```python title="endless_gain.py"
def endless_gain(n, roads):
    best = [0] * n                        # as if we started everywhere at once
    for _ in range(n):
        changed = False
        for a, b, cost in roads:
            if best[a] + cost < best[b]:
                best[b] = best[a] + cost
                changed = True
        if not changed:
            return False                  # quiet: no such circle
    return True                           # still changes in round n

print(endless_gain(3, [[0, 1, 2], [1, 2, -4], [2, 0, 1]]), endless_gain(3, [[0, 1, 2], [1, 2, -1], [2, 0, 1]]))
```

```text
True False
```

Cost: O(nodes · links). Much slower than Dijkstra, but it can do more.

**Where such circles are money:** if you exchange euros into dollars, into pounds, and back into euros, and have more than before, this is called arbitrage. Rates are multiplied, not added. With `-log(rate)` as the cost, a product becomes a sum, and a gain becomes a negative circle.

The old routing protocol RIP is a distributed Bellman-Ford: each router tells its neighbours its distances, and they relax.

### A different "length"

> A grid with heights. The effort of a way is its **largest** single difference in height. Which way has the smallest effort? (On LeetCode: 1631, Path With Minimum Effort. Medium.)

Dijkstra works for this, too. Only one line changes: instead of `time + minutes`, it is `max(effort, step)`. It is allowed because the value along a way **never gets smaller**, and because whoever arrives with a better value also goes on with one that is at least as good. These are the two true conditions for Dijkstra:

```python title="least_effort.py"
import heapq

def least_effort(heights):
    rows, cols = len(heights), len(heights[0])
    done = [[False] * cols for _ in range(rows)]
    heap = [(0, 0, 0)]
    while heap:
        effort, r, c = heapq.heappop(heap)
        if (r, c) == (rows - 1, cols - 1):
            return effort
        if done[r][c]:
            continue
        done[r][c] = True
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols and not done[r2][c2]:
                step = abs(heights[r2][c2] - heights[r][c])
                heapq.heappush(heap, (max(effort, step), r2, c2))

print(least_effort([[1, 2, 2], [3, 8, 2], [5, 3, 5]]))
```

```text
2
```

As soon as the goal comes **out of the heap**, its value is final. You may stop. (Not when it goes in!)

The same in other clothes: 778 (Swim in Rising Water), 1514 (largest probability: multiply, and take the largest first). You can also search the answer (lesson 17): "Is there a way with an effort of at most x?" That is a BFS per guess.

**A trap that looks harmless.** "The cost of a way is the **sum of its roads plus the largest single road** on it." This also never gets smaller. Still, Dijkstra with one value per place gives a wrong answer:

```algo
title Sum plus largest road. From 0 to 3
node a 5,1 "0"
node b 35,0 "1"
node c 65,1 "2"
node d 98,1 "3"
link a b "5"
link b c "5"
link a c "9"
link c d "100"
step To place 2 there are two ways. By way of 1: 5 + 5 + 5 = 15. Directly: 9 + 9 = 18. | mark blue a,b; green c | edge green a-b b-c; orange a-c
step So Dijkstra keeps 15 and forgets the direct road. | mark green c | edge green a-b b-c; gray a-c
step But now comes the road with 100. The largest road is now 100 on both ways. By way of 1: 110 + 100 = 210. Directly: 109 + 100 = 209. | mark orange d | edge green a-c c-d; red a-b b-c | note the worse way has overtaken the better one
```

The second condition is broken: the better way to a place must **stay** the better one, whatever comes after it. So always ask: "Can the worse one still overtake?" If yes, one value per place is not enough. There are two remedies. Put what is missing into the state (as with the voucher in the worked example). Or **fix the annoying part**: decide beforehand that the largest road may be at most L, and run a normal Dijkstra with only the roads up to L. The answer is the smallest value of distance + L over all L that occur as a road.

### More from the same algorithm

**How many cheapest ways are there?** (LeetCode 1976. Medium.) Keep a second number for each place. If you find a cheaper way, take over the number of the place from which you come. If you find an **equally** cheap one, add its number. This needs roads that cost more than 0, otherwise a place could pass on its number too early.

```python title="count_ways.py"
import heapq

def count_ways(n, roads, start, goal):
    near = [[] for _ in range(n)]
    for a, b, cost in roads:
        near[a].append((b, cost))
        near[b].append((a, cost))
    best, ways = [float("inf")] * n, [0] * n
    best[start], ways[start] = 0, 1
    heap = [(0, start)]
    while heap:
        cost, node = heapq.heappop(heap)
        if cost > best[node]:
            continue
        for other, more in near[node]:
            if cost + more < best[other]:
                best[other], ways[other] = cost + more, ways[node]
                heapq.heappush(heap, (cost + more, other))
            elif cost + more == best[other]:
                ways[other] += ways[node]
    return ways[goal]

print(count_ways(4, [[0, 1, 1], [0, 2, 1], [1, 3, 1], [2, 3, 1], [0, 3, 2]], 0, 3))
```

```text
3
```

**Does this road lie on a cheapest way?** Run Dijkstra twice, once from the start and once from the goal (with one-way roads: backwards). The road from u to v with cost w is on a cheapest way exactly if `from_start[u] + w + from_goal[v]` is equal to the total distance. In a two-way road, also try v to u.

**And which places lie on EVERY cheapest way?** Count the ways as above, from the start and from the goal. A place v on a cheapest way lies on every one of them exactly if `ways_from_start[v] * ways_from_goal[v]` is the number of all cheapest ways: each way through v is one way to v, joined with one way from v on. If the product is smaller, some ways pass by v. (The numbers become huge. In languages with 64 bits, compare them modulo a large prime.)

**Two people want to meet, and go on together to one goal** (LeetCode 2203. Hard.): the ways join at some place m. Run Dijkstra three times, from both starts and backwards from the goal, and take the m with the smallest sum. The same thought as before: **distances from several sides, then add them up for each place.**

**From both ends at once:** possible, but be careful about stopping. The first place that both sides have finished need not lie on the best way. Remember the best total over all roads that connect the two sides, and stop only when the smallest entries of both heaps together are at least as large.

**Negative costs, repaired wrongly.** "Simply add 10 to each road, then nothing is negative any more." But a way with five roads then pays 50, and one with two roads 20. The comparison is destroyed. A correct repair must charge each way from a to b by the same amount, however many roads it has. Johnson's algorithm does this: a value h for each place, and `cost + h[from] - h[to]` for each road. On a way, all h in the middle cancel out. For a way over a, b, c with the costs w1 and w2: `(w1 + h[a] - h[b]) + (w2 + h[b] - h[c])` = `w1 + w2 + h[a] - h[c]`. Whatever lies in between, only the two ends count. Where does h come from? From one run of Bellman-Ford in which **all** places begin with 0 (as when looking for a circle). When it is finished, no road can improve anything any more: `h[to] <= h[from] + cost`. Move h[to] to the other side, and you see that each new cost is at least 0. So Dijkstra is allowed. It finds the right **ways**, but with changed distances. To get the real ones back, take the change away again: real distance = found distance - h[start] + h[goal].

### All pairs: Floyd-Warshall

> The distances between all pairs of nodes.

Three loops, and one idea. Allow more and more nodes as a **place to change**. First none, then only node 0, then 0 and 1, and so on. Each time ask: "Is it shorter from i to j by way of the new one?"

```algo
title Links 0-1: 4, 1-2: 1, 0-2: 7
grid 0 4 7 / 4 0 1 / 7 1 0
cols 0 1 2
names 0 1 2
step Without changing anywhere: only the direct links. | mark gray 0:0,1:1,2:2
step Allow 0 as a place to change. From 1 to 2 by way of 0: 4 + 7 = 11. The direct 1 is better. Nothing changes. | mark orange 1:0,0:2; blue 1:2
step Allow 1 as well. From 0 to 2 by way of 1: 4 + 1 = 5. Better than 7! | set 0:2=5 2:0=5 | mark orange 0:1,1:2; green 0:2,2:0
step Allow 2 as well. From 0 to 1 by way of 2: 5 + 1 = 6. Not better than 4. Finished. | mark orange 0:2,2:1; blue 0:1 | note 0 to 2: 5
```

The sentence that is true after each round: **`d[i][j]` is the shortest way from i to j that changes only at places 0 to `via`.** For the next round, both halves, i to via and via to j, are already right in this sense. That is why `via` must be the outer loop.

```python title="all_distances.py"
def all_distances(n, roads):
    far = float("inf")
    d = [[far] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for a, b, length in roads:
        d[a][b] = min(d[a][b], length)
        d[b][a] = min(d[b][a], length)
    for via in range(n):                          # must be the outermost loop
        for i in range(n):
            for j in range(n):
                if d[i][via] + d[via][j] < d[i][j]:
                    d[i][j] = d[i][via] + d[via][j]
    return [[x if x < far else -1 for x in row] for row in d]

print(all_distances(3, [[0, 1, 4], [1, 2, 1], [0, 2, 7]]))
```

```text
[[0, 4, 5], [4, 0, 1], [5, 1, 0]]
```

O(n³): good for up to about 200 nodes in Python (400 take some seconds), and for more in C++ or Java. `via` must be on the **outside**. If you put it inside, some ways are calculated before their parts are finished. This is the only mistake that one can make here, and nearly everybody makes it once.

**The way itself, and negative circles.** Keep a second table: `first[i][j]` is the first stop on the way from i to j. At the beginning, that is j. If the way over `via` is better, it begins like the way to `via`:

```python title="all_ways.py"
def all_ways(n, roads):                                 # one-way roads (from, to, cost)
    far = float("inf")
    d = [[0 if i == j else far for j in range(n)] for i in range(n)]
    first = [[None] * n for _ in range(n)]
    for a, b, cost in roads:
        if cost < d[a][b]:
            d[a][b], first[a][b] = cost, b
    for via in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][via] + d[via][j] < d[i][j]:
                    d[i][j] = d[i][via] + d[via][j]
                    first[i][j] = first[i][via]
    return d, first

def way(first, a, b):
    row = [a]
    while a != b:
        a = first[a][b]
        if a is None:
            return None
        row.append(a)
    return row

d, first = all_ways(4, [(0, 1, 4), (1, 2, 1), (0, 2, 7), (2, 3, -2)])
print(d[0][3], way(first, 0, 3), way(first, 3, 0))
d, first = all_ways(3, [(0, 1, 1), (1, 2, -3), (2, 1, 1)])
print([i for i in range(3) if d[i][i] < 0])
```

```text
3 [0, 1, 2, 3] None
[1, 2]
```

The last line finds the negative circles: whoever can come back to themselves for less than 0 lies on one. Then a pair (i, j) has no shortest way, if some such k can be reached from i, and j from k. (In this case, do not ask for the way: it would never end.)

### Which one when?

| Algorithm | Links | Cost | Can do |
| --- | --- | --- | --- |
| BFS | all equal | O(N + L) | Fewest steps |
| BFS with a deque (0-1) | only 0 and 1 | O(N + L) | 0 to the front, 1 to the end of the line |
| Dijkstra | not negative | O(L log L) | One start, all goals |
| Bellman-Ford | any | O(N · L) | Negative costs, circles, limit on links |
| Topological order | any, no circles | O(N + L) | Also **longest** ways |
| Floyd-Warshall | any | O(N³) | All pairs |
| A* | not negative | like Dijkstra, usually less | One goal, with an estimate |

(N = nodes, L = links.)

**A\*** ("A star") is Dijkstra with a compass. The heap is ordered by "way until here + estimated rest", for example as the crow flies. As long as the estimate is never too large, and never falls by more than the length of a link when you go along it, the answer is correct, and the search does not run in the wrong direction. Both are true for the distance as the crow flies. Navigation devices and games use it.

Where does a good estimate come from in a road network? From **landmarks**: calculate the distances from a few fixed places L once. Then `d(L, goal) - d(L, here)` is an estimate that is never too large, because the way from L to the goal cannot be longer than by way of me. (If it is negative, take 0. If all roads go in both directions, the same is true the other way round, and you may take the difference without its sign.) If a road becomes slower, it stays valid. If one becomes quicker, it must be calculated anew.

## Worked example

**Problem: The free ticket.** Roads with costs. You have **one** voucher with which one road is free. What is the cheapest way? (On LeetCode in similar form: 2093, Minimum Cost to Reach City With Discounts. Medium.)

1. **Without the voucher:** Dijkstra.
2. **What changes?** Being at a place with the voucher is something else than being there without it. As with the hammer in lesson 27: **put it into the state**. (place, vouchers left).
3. **Links:** drive normally: costs, the same number of vouchers. Or use the voucher: costs 0, one less.
4. **Write it:**

```python title="voucher.py"
import heapq

def cheapest_with_vouchers(n, roads, start, goal, vouchers):
    near = [[] for _ in range(n)]
    for a, b, cost in roads:
        near[a].append((b, cost))
        near[b].append((a, cost))
    done = set()
    heap = [(0, start, vouchers)]
    while heap:
        total, node, left = heapq.heappop(heap)
        if node == goal:
            return total
        if (node, left) in done:
            continue
        done.add((node, left))
        for other, cost in near[node]:
            heapq.heappush(heap, (total + cost, other, left))
            if left:
                heapq.heappush(heap, (total, other, left - 1))
    return -1

roads = [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 5]]
print(cheapest_with_vouchers(4, roads, 0, 3, 0), cheapest_with_vouchers(4, roads, 0, 3, 1))
```

```text
8 3
```

5. **Check by hand:** 0 → 2 → 1 costs 3, and the last road is free. Correct.
6. **Cost:** the graph is (vouchers + 1) times as large.

With "BFS or Dijkstra, and the right state", you solve nearly every way problem in interviews.

## For the second visit

- **The second best way.** (LeetCode 2045.) One value per place is not enough. Keep the two smallest **different** ones, and allow each place to come out of the heap twice.
- **The second nearest shop for every town.** Put all shops into the heap at the beginning, with 0, and let each entry carry the name of its shop. A town may come out twice, but only with two **different** shops. Why are two enough? If a third shop arrives somewhere, two others are already at least as near, and they are so for every town that lies further on, too.
- **The k best ways** (places may be used again): let each place come out of the heap up to k times, and leave out the test "is this better than known?" When the goal comes out for the k-th time, that is the answer.
- **You must keep moving, waiting is forbidden.** (LeetCode 2577.) You can still waste time by going back and forth, but only in pairs of seconds. And only if you can take a first step at all: if every neighbour of the start is still closed at second 1, the answer is -1. Otherwise: if a cell opens at second t, you enter it at t, or at t + 1 if the parity does not fit.
- **Exactly k roads.** Let `a[i][j]` be the cheapest way from i to j with exactly 4 roads, and `b[i][j]` the same with 3 roads. Then 7 roads are first a way to some place m, and then one from m on: `new[i][j] = min over all m of a[i][m] + b[m][j]`. So two tables become one, and from 1 road come 2, 4, 8, and so on, by joining a table with itself. For k = 1,000,000, about 25 such steps are enough. (The same trick with adding and multiplying is in [lesson 34](/programming/dsa/34-dynamic-programming/#exercises), in the solution of exercise 10.)
- **Is my list of distances right?** If all steps cost 1, and all roads go in both directions, three tests are enough: the start has 0, neighbours differ by at most 1, and each other place has a neighbour that is exactly 1 nearer.

### Conditions as roads

> Find times x₀, x₁, x₂ so that x₁ - x₀ ≤ 5, x₂ - x₁ ≤ -2 and x₀ - x₂ ≤ 0. Or say that it is impossible.

Compare this with what is true after a search for shortest ways: for each road from i to j with cost c, `best[j] <= best[i] + c`. That is the same as `best[j] - best[i] <= c`. So **draw a road i → j with cost c for each condition**. The distances then fulfil all conditions at once.

And what does a circle mean that gets cheaper with every lap? Add up its conditions. For x₁ - x₀ ≤ 2 and x₀ - x₁ ≤ -3, everything on the left cancels out: 0 ≤ -1. That is never true. On every circle, the left side cancels out in the same way. So a circle with a negative sum is a **contradiction**.

```python title="fulfil.py"
def fulfil(n, conditions):                       # (i, j, c) means x[j] - x[i] <= c
    x = [0] * n                                  # all begin with 0
    for _ in range(n):
        changed = False
        for i, j, c in conditions:
            if x[i] + c < x[j]:
                x[j] = x[i] + c
                changed = True
        if not changed:
            return x
    return None                                  # still changing in round n: a contradiction

print(fulfil(3, [(0, 1, 5), (1, 2, -2), (2, 0, 0)]), fulfil(2, [(0, 1, 2), (1, 0, -3)]))
```

```text
[-2, 0, -2] None
```

"At least" turns the condition round: `x[j] - x[i] >= 3` is `x[i] - x[j] <= -3`. "Exactly" is both together. **The signal:** many conditions, each about the **difference** of two unknown numbers.

## Demo lab

1. Solve `times_from`, `cheapest_flight` and `least_effort` with the judge.
2. Let Dijkstra run on a graph with a negative link: `0 → 1` costs 2, `0 → 2` costs 5, `2 → 1` costs -4. What does it say for node 1? What is right?
3. Print the way, not only the time: remember in `came_from` from which node each entry was put into the heap.

<details>
<summary>Solutions for steps 2 and 3</summary>

Step 2: Dijkstra says 2, right would be 1. Node 1 comes out of the heap with 2 and is considered final, before the way by way of 2 is known.

Step 3: put the predecessor into the heap as well, and write it down at the moment when the node becomes final:

```python title="dijkstra_way.py"
import heapq

def way(near, start, goal):
    came_from = {}
    heap = [(0, start, None)]
    while heap:
        time, node, before = heapq.heappop(heap)
        if node in came_from:
            continue
        came_from[node] = before
        if node == goal:
            result = []
            while node is not None:
                result.append(node)
                node = came_from[node]
            return time, result[::-1]
        for other, minutes in near[node]:
            if other not in came_from:
                heapq.heappush(heap, (time + minutes, other, node))

near = {"café": [("bakery", 4), ("school", 1)], "school": [("bakery", 2), ("hall", 9)], "bakery": [("hall", 5)], "hall": []}
print(way(near, "café", "hall"))
```

```text
(8, ['café', 'school', 'bakery', 'hall'])
```

</details>

## Exercises

**Recall**

1. Why is the smallest number in the heap final?
2. When is the tick set in BFS, when in Dijkstra?
3. Why does Bellman-Ford need at most n - 1 rounds?

**Apply**

4. **Hard: Endless gain.** `python3 judge.py endless_gain`.
5. **Medium: All pairs.** `python3 judge.py all_distances`.
6. In a grid, each cell has an arrow in one direction. Going with the arrow costs 0, turning it before costs 1. What is the cheapest way to the lower right corner? Which method from the table fits? (On LeetCode: 1368. Hard.)

**Troubleshoot**

7. A Dijkstra sets the tick when putting in, as in BFS. For the example of this page, it says 4 for the bakery. Explain.
8. `cheapest_flight` without the copy `best[:]` returns 300 for one stop, instead of 500. Why?
9. A service calculates routes. Since somebody added a "bonus of -5 minutes" for a certain road, some routes are wrong, and some calculations never end. Why both?

**Design**

10. You are to show, for 10,000 couriers and 50 depots, the nearest depot for each courier. How many Dijkstra runs do you need?
11. A road map of Europe has 50 million nodes. Dijkstra takes seconds. How do navigation services answer in milliseconds?
12. The cost of a link depends on the time of day (traffic jam at 8). Does Dijkstra still work?

<details>
<summary>Solutions</summary>

1. All others that are open are at least as far away, and each further link adds something that is not negative.
2. BFS: when putting in. Dijkstra: when taking out, because a better way may come in the meantime.
3. A shortest way visits each node at most once, so it has at most n - 1 links. Each round makes at least one more link of it correct.
4. See [Negative costs](#negative-costs-bellman-ford).
5. See [All pairs](#all-pairs-floyd-warshall).
6. Costs 0 and 1: BFS with a deque. What costs 0 goes to the **front**, what costs 1 to the end. So the line stays in order without a heap:

   ```python title="arrows_grid.py"
   from collections import deque

   def fewest_turns(grid):
       moves = {">": (0, 1), "<": (0, -1), "v": (1, 0), "^": (-1, 0)}
       rows, cols = len(grid), len(grid[0])
       done = set()
       line = deque([(0, 0, 0)])
       while line:
           cost, r, c = line.popleft()
           if (r, c) == (rows - 1, cols - 1):
               return cost
           if (r, c) in done:
               continue
           done.add((r, c))
           for arrow, (dr, dc) in moves.items():
               r2, c2 = r + dr, c + dc
               if 0 <= r2 < rows and 0 <= c2 < cols:
                   if arrow == grid[r][c]:
                       line.appendleft((cost, r2, c2))
                   else:
                       line.append((cost + 1, r2, c2))

   print(fewest_turns([">>v", "v<<", ">>^"]), fewest_turns([">>", "^<"]))
   ```

   ```text
   0 1
   ```

   Why does it stay in order? If the place at the front has distance d, there are only places with d or d + 1 in the line, first all with d, then all with d + 1. A step for 0 gives d again, and that belongs to the front. A step for 1 gives d + 1, and that belongs to the end. So nothing has to be sorted.

   With costs 1 and 2, this no longer works: a step for 2 would have to go behind the end. But a simple trick helps: put an **extra node** into the middle of each link with cost 2. Then it is two links with cost 1, and a plain BFS is enough. For all small whole numbers up to C, take C + 1 lists in place of the heap, one per distance, and use them in turn (*Dial's algorithm*).

7. The bakery is put in from the café with 4, and gets the tick. The better way by way of the school comes later, and is refused.
8. In the same round, 0 → 1 is calculated, and then 1 → 2 and 2 → 3 already use the new values. So one round can contain three flights.
9. A negative link makes Dijkstra's assumption wrong: wrong routes. If it lies in a circle whose sum is negative, each lap makes it cheaper: a program that puts better values in again and again never ends. Bonuses must not make a cost negative.
10. One. All 50 depots go into the heap at the beginning with 0 (as with the fires in lesson 27). Each courier gets the number, and with it the name, of the nearest depot. If the streets are one-way, use the reversed links.
11. They calculate in advance. Most long ways lead over few important roads. "Contraction hierarchies" store shortcuts between important nodes. Then, for each question, only some hundred nodes are visited, from both ends.
12. Yes, if you calculate the cost with the arrival time, and if somebody who leaves later never arrives earlier. ("Waiting never helps.") Otherwise not.

</details>

## Break-fix scenario

Time limit: 10 minutes. A program for the shortest times is quick, and correct for many small maps. But for the roads `[[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 5]]`, it says 9 for node 3, not 8.

```python title="broken.py"
import heapq

def times_from(n, roads, start):
    near = [[] for _ in range(n)]
    for a, b, minutes in roads:
        near[a].append((b, minutes))
    best = [-1] * n
    best[start] = 0
    heap = [(0, start)]
    while heap:
        time, node = heapq.heappop(heap)
        for other, minutes in near[node]:
            if best[other] == -1:
                best[other] = time + minutes
                heapq.heappush(heap, (best[other], other))
    return best
```

Test it with `python3 judge.py times_from broken/29.py`. Which number does node 1 get first, and who could still improve it?

<details>
<summary>Solution</summary>

`best[other]` is set as soon as the node is put in, and never again. So the first way that is found counts, and not the shortest. This is a BFS in Dijkstra's clothes.

Either set the value only when the node comes **out** of the heap (as on this page), or allow improvements when putting in: `if best[other] == -1 or time + minutes < best[other]`. In that case, skip old entries when taking out: `if time > best[node]: continue`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? All links cost the same. Which algorithm is simplest?
+ BFS
- Dijkstra
- Floyd-Warshall

? Which structure makes Dijkstra quick?
- A stack
+ A heap
- A set

? When does Dijkstra fail?
- If there are circles
+ If there are negative costs
- If the graph is directed

? 0 → 1 costs 7, 0 → 2 costs 2, 2 → 1 costs 3. What is the shortest from 0 to 1? Type the number.
= 5

? When is a node final in Dijkstra?
- When it is put into the heap
+ When it is taken out for the first time
- When the heap is empty

? A graph has 6 nodes. After how many rounds must Bellman-Ford be quiet, if there is no negative circle? Type the number.
= 5
! n - 1.

? Which loop must be outermost in Floyd-Warshall?
+ The node by way of which one goes
- The start
- The goal

? "At most 3 stops": what do you do?
- Dijkstra, and count the stops at the end
+ Rounds: one flight more per round, with a copy of the prices
- BFS without prices

? What does A* use in addition to Dijkstra?
+ An estimate of the remaining way
- Several starting points
- Negative costs

? You want the distances between all pairs of 100 nodes. What is shortest to write?
- 100 times BFS
+ Floyd-Warshall
- A*
```

## Common mistakes

- **The tick too early.** In Dijkstra, only when taking out.
- **`(node, time)` instead of `(time, node)`** in the heap.
- **Dijkstra with negative costs or with a limit on stops.**
- **Without the copy** in rounds.
- **`via` on the inside** in Floyd-Warshall.

## In production

- **OSPF and IS-IS** run Dijkstra in each router. **BGP** does not look for the shortest way, but for the best according to rules.
- **Costs are a decision.** Fewest kilometres, fastest, cheapest, or fewest changes: the algorithm is the same, only the numbers on the links differ.
- **Databases for geography** (PostGIS with pgRouting) have `pgr_dijkstra` ready.
- **Limit the search** by a maximum cost, so that a question without an answer does not visit the whole continent.

## The same idea in other languages

- **[Go](/programming/go/10-interfaces/):** `container/heap` with your own type. Long, but fast.
- **[Rust](/programming/rust/16-collections/):** `BinaryHeap<Reverse<(u64, usize)>>`, because the largest is on top there.
- **Java:** `PriorityQueue<int[]>` with `Comparator.comparingInt(a -> a[0])`.
- **C++:** `priority_queue` with `greater<>`.

## Oral questions

1. *Explain Dijkstra, and prove that it is correct.* Strong answer: nearest open node is final, because all others are at least as far; not negative. ([Dijkstra](#dijkstra))
2. *What goes wrong with negative links?* Strong answer: small example with three nodes, Bellman-Ford, negative circles. ([Negative costs](#negative-costs-bellman-ford))
3. *Cheapest way with at most k stops?* Strong answer: rounds with a copy, or state (place, stops); why plain Dijkstra fails. ([At most so many stops](#at-most-so-many-stops))
4. *Which algorithm when?* Strong answer: equal, not negative, negative, all pairs, no circles. ([Which one when](#which-one-when))
5. *Can Dijkstra do something else than sums?* Strong answer: yes, if the value never gets better along the way: maximum, product of probabilities. ([A different "length"](#a-different-length))

## Cheat sheet

| Task | Code |
| --- | --- |
| Dijkstra | `heap = [(0, start)]`, take, skip if done, tick, push `(t + w, other)` |
| Largest single step | `max(t, w)` instead of `t + w` |
| Costs 0 and 1 | Deque: 0 `appendleft`, 1 `append` |
| At most k links | k rounds, `new = best[:]` |
| Negative circle | Still changes in round n |
| All pairs | `for via: for i: for j: d[i][j] = min(d[i][j], d[i][via] + d[via][j])` |
| Extra rules | State `(node, extra)` |
| Many starts | All into the heap with 0 |
| Way | Remember the predecessor when final |

## Primary sources

- [Edsger Dijkstra, "A note on two problems in connexion with graphs" (1959)](https://doi.org/10.1007/BF01386390)
- [cp-algorithms: shortest paths](https://cp-algorithms.com/graph/dijkstra.html)
- [RFC 2328: OSPF version 2](https://www.rfc-editor.org/rfc/rfc2328), section 16.1

```next
You find the fastest way, also with vouchers, stops and negative numbers, and you know which method fits.
A letter from the city: the quarter is to get fast internet. Every house must be connected, by as little cable as possible. Nobody asks for the shortest way from A to B. "Only that everybody is connected **somehow**," reads Mira. Lena begins with the shortest cable of all. "And how do you notice that two houses are connected already?"
/programming/dsa/30-union-find/ | Union-find and spanning trees
```
