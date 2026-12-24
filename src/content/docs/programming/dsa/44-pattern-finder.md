---
title: Find the right pattern
description: From the words and the limits of a problem to the tool that solves it. Signals, a table of limits, a decision tree, and twelve problems without a title.
sidebar:
  label: Find the right pattern
  order: 44
---

*Tested with Python 3.14.6. Time: about 115 minutes with the lab.*

```story
Lena spreads out the sheet from the envelope. Twelve problems. She reads the first one, and does not know where to begin.
Then she takes a red pen. She does not solve anything. She only underlines: "without gaps". "Fewest steps". "n up to 20". "Sorted".
After ten minutes, the sheet is full of red lines, and beside eleven of the problems stands a single word.
"You have not calculated anything," says Mira.
"No," says Lena. "But now I know where to dig."
```

```guess
? What tells you most about the solution, before you have understood the story?
- The title
+ The limits, such as "n up to 100,000"
- The number of examples
! The limits say how expensive the solution may be, and this excludes most ideas at once. n ≤ 20 nearly shouts "try all selections". n ≤ 10⁵ forbids every loop inside a loop.
```

## The basics first

### Three questions in one minute

Before you search for an idea, ask these three. Each one halves the number of possible tools:

```cards
eye | 1. What is the input? | List, text, sorted, tree, grid, pairs of connections, numbers with huge limits
question | 2. What is wanted? | One best value, all possibilities, a number, yes or no, an order, the nearest one
shield | 3. How large? | The limits decide how much a step may cost
```

### The limits

A computer does roughly 10⁸ simple steps in a second, Python about 10⁷. Therefore:

| n up to | Allowed | Typical tool |
| --- | --- | --- |
| 10 | n! | all orders |
| 20 | 2ⁿ | all selections, sets as bits |
| 100 to 400 | n³ | DP over pieces, all pairs of nodes |
| 1,000 to 5,000 | n² | DP with two indices, all pairs |
| 10⁵ to 10⁶ | n log n, n | sorting, heap, windows, stack, hash table |
| 10⁹ and more | log n, √n | binary search, mathematics |

The author of a problem has chosen the limits so that the wanted way just fits. So they are a hint, even if they do not want to give you one.

### The words

| In the text stands ... | Think first of ... | Lesson |
| --- | --- | --- |
| "a piece without gaps", "substring", "subarray" | sliding window, prefix sums | 09, 10 |
| "sorted" | binary search, two fingers | 16, 08 |
| "pair with the sum" | hash table, two fingers | 06, 08 |
| "next larger", "how long until" | monotonic stack | 14 |
| "brackets", "nested" | stack | 13 |
| "the k largest", "always the smallest" | heap | 23 |
| "smallest x for which it works", "maximise the minimum" | binary search over the answer | 17 |
| "overlap", "from ... to ..." | sort by beginning or end | 19 |
| "fewest steps", "shortest way", all steps equal | BFS | 26 |
| "cheapest way", steps with costs | Dijkstra | 29 |
| "must come before" | topological sort | 28 |
| "connected", "belongs to the same group" | union-find, DFS | 30 |
| "all possibilities", "return every ..." | backtracking | 32 |
| "how many ways", "the most / the fewest" with choices | dynamic programming | 34 to 37 |
| "the most", and one next step is clearly the best | greedy, with a reason | 33 |
| "connect everything as cheaply as possible" | minimum spanning tree | 30 |
| "two teams", "neighbours must be different" | two colours with BFS | 31 |
| linked list: "the middle", "a circle", "the k-th from the end" | slow and fast, dummy node | 12 |
| tree: "height", "longest way", "is it balanced?" | report to the parent | 21 |
| "begins with", many words | trie | 25 |
| "once, all others twice", "without memory" | XOR | 38 |
| "after each change", ranges | Fenwick or segment tree | 41 |

**The second row of signals.** These ideas decide the hard problems, because no single word gives them away. Look for the situation:

| The situation | The idea | Where |
| --- | --- | --- |
| Things come in a fixed order, a stock or a deadline must hold, "as many as possible" | take everything, throw out the worst with a heap | [33](/programming/dsa/33-greedy/#greedy-with-regret) |
| "as few ranges as possible", everything covered | from the first gap, take the one that reaches farthest | [33](/programming/dsa/33-greedy/) |
| "is it a subsequence", letters in this order, gaps allowed | one finger in each text | [08](/programming/dsa/08-two-pointers/#one-finger-in-each-text) |
| the median, or "at least half of them", over all pieces | search the answer, turn each value into +1 or -1 | [10](/programming/dsa/10-prefix-sums/) |
| rectangles in a table | fix two rows, press them into one list | [10](/programming/dsa/10-prefix-sums/) |
| numbers with 18 digits, a condition on the digits | digit DP | [37b](/programming/dsa/37b-dp-harder-states/#digit-by-digit) |
| the answer for **every** node of a tree | walk twice: up, then down | [21](/programming/dsa/21-tree-problems/#an-answer-for-every-node) |
| up to 15 things, into as few groups as possible | DP over sets, a whole group per step | [37b](/programming/dsa/37b-dp-harder-states/#whole-groups-at-once) |
| divide a list into pieces, each with a cost | `best[j] + cost(j, i)`, then separate j from i | [34](/programming/dsa/34-dynamic-programming/#cut-into-groups) |
| "divisible by one of", few conditions, huge n | inclusion and exclusion, with the lcm | [39](/programming/dsa/39-mathematics/#not-twice-inclusion-and-exclusion) |
| huge board, few holes | all ways, minus the bad ones by their first hole | [39](/programming/dsa/39-mathematics/#a-huge-board-with-few-holes) |
| "a is d more than b", "a is k times b" | union-find with differences | [30](/programming/dsa/30-union-find/#union-find-with-differences) |
| pairs with a XOR below a limit | look at the first bit that differs, count beginnings | [38](/programming/dsa/38-bits/#counting-pairs-below-a-limit) |
| pairs with `&` = 0, values up to a million | sums over all parts of a mask | [38](/programming/dsa/38-bits/#a-number-as-a-set) |
| "never below ..." at every moment of a way | calculate from the goal backwards | [35](/programming/dsa/35-dp-grids-and-texts/#backwards-if-there-is-a-limit-on-the-way) |
| the same way twice, nothing counts double | two walkers at the same time | [35](/programming/dsa/35-dp-grids-and-texts/#two-ways-at-once) |
| the median of a window, a heap whose old values must leave | delete only when they come to the top | [23](/programming/dsa/23-heaps/#the-median-of-a-window) |
| "every value in the box changes" | one note for all, new values calculated backwards | [42](/programming/dsa/42-design-problems/#one-note-for-the-whole-box) |
| rules with "or" between two yes-or-no choices | 2-SAT with strong groups | [31](/programming/dsa/31-advanced-graphs/#strong-groups-in-one-way-streets) |
| triples i < j < k | stand at the middle one | [41](/programming/dsa/41-range-trees/#counting-smaller-ones) |
| all questions are known beforehand | sort them, answer in a better order | [19](/programming/dsa/19-sorting-to-solve/#how-many-rooms) |

:::tip[First visit?]
Do not learn the table by heart. Cover the right column, and guess. Whenever you are wrong, go back to that lesson for five minutes. This is the best repetition there is.
:::

## Why this matters

In a lesson about stacks, you know that the answer is a stack. This is comfortable, and it is the reason why many people solve 300 problems and still stand helpless in front of the 301st. Recognising is a skill of its own, and nobody trains it by accident.

At work, it is the same. No ticket says "this is a topological sort". It says: "The services start in the wrong order after a power failure." The people who seem quick are not the ones who type quickly. They have seen what it is.

## Objectives

After this page you can:

- read the allowed cost from the limits
- mark signal words, and name two or three candidates
- go through a decision tree when no word helps
- test a candidate with a small example, and drop it quickly
- strip a story down to its skeleton

## Prerequisites

- All lessons up to here, at least their "How you recognise it" paragraphs
- [How to solve a problem](/programming/dsa/03-solving-method/): the seven steps

## Mental model

```mermaid
flowchart TB
  A{"What is the input?"}
  A -->|"list or text"| B{"What is wanted?"}
  B -->|"a piece without gaps"| B1["window, prefix sums"]
  B -->|"a selection"| B2["sort + greedy, or DP"]
  B -->|"a pair, a partner"| B3["hash table, two fingers"]
  B -->|"for each: the nearest ..."| B4["monotonic stack"]
  B -->|"something in sorted data"| B5["binary search, two fingers"]
  B -->|"the k largest"| B6["heap"]
  B -->|"a number that I can easily check"| G["binary search over the answer"]
  A -->|"tree"| C["what does a child report?"]
  A -->|"grid, connections, states"| D{"What is wanted?"}
  D -->|"fewest steps"| D1["BFS, with costs Dijkstra"]
  D -->|"connected, groups"| D2["DFS, union-find"]
  D -->|"order"| D3["topological sort"]
  A -->|"small n, all possibilities"| E["backtracking"]
  A -->|"a number, huge limits"| F["binary search, mathematics"]
```

A doctor does not go through all diseases. They ask three questions, have two suspicions, and do the examination that separates the two. A pattern is only a **suspicion**, until a small example has confirmed it.

**Once through the tree:** "A ship can carry a certain weight per day. The packages must leave in the given order. How large must the ship be so that everything is gone in 5 days?" No word from the table helps. What is the input? A list. What is wanted? Not a piece, not a pair, not the nearest something. The days are pieces without gaps, but I do not know where to cut. So the last arrow at "What is wanted?" is left: can I **check** a given answer easily? If somebody says "ship with 20 tonnes", I load package after package and count the days. Yes. And if 20 is enough, 21 is enough too. So binary search over the answer (lesson 17).

## In depth

### Strip off the story

The first step is always translating. Take away the decoration, and ask: what are the things, and what is the relation between them?

> "A lock has four wheels with the digits 0 to 9. One turn moves one wheel by one. Some numbers block the lock. How few turns are needed to the goal?" (On LeetCode: 752, Open the Lock. Medium.)

- "How few turns": **fewest steps**, each one costs the same. Suspicion: BFS.
- BFS needs a graph. There is none in the text. So ask: what are the **nodes**? What the lock shows: 10,000 numbers. What are the **links**? One turn: 8 neighbours.
- 10,000 nodes with 8 links are small. Confirmed.

```python title="fewest_turns.py"
from collections import deque

def fewest_turns(goal, forbidden):
    seen = set(forbidden)
    if "0000" in seen:
        return -1
    queue = deque([("0000", 0)])
    seen.add("0000")
    while queue:
        now, turns = queue.popleft()
        if now == goal:
            return turns
        for i in range(4):
            for step in (1, 9):                      # +9 is the same as -1
                digit = str((int(now[i]) + step) % 10)
                nxt = now[:i] + digit + now[i + 1:]
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, turns + 1))
    return -1

print(fewest_turns("0202", ["0201", "0101", "0102", "1212", "2002"]))
```

```text
6
```

Forbidden numbers simply count as already seen. This idea, "**the state is the node**", solves all puzzles in which you do something step by step.

### Two suspicions, one test

> Does the text contain a piece without gaps that consists of exactly the letters of the word, in any order? "tea" is in "s**tea**m". (On LeetCode: 567, Permutation in String. Medium.)

- "In any order" sounds like **all orders**: backtracking. "Without gaps" sounds like a **window**.
- The test: the limits. The word may have 10,000 letters. 10,000! orders are out of the question. Backtracking is dead.
- For the window: does the length vary? No, it is always as long as the word. When are two pieces equal "in any order"? If they have the same number of each letter (lesson 06).

Two values go along: `missing` says for each letter how many are still missing (a negative number means: too many), and `wrong` says for how many letters this is not 0:

```algo
title Is a mix of "tea" in "steam"?
array s t e a m
step At the beginning, one t, one e and one a are missing. Three letters are not right. | row missing: t:1 e:1 a:1 s:0 | row wrong: 3
step s comes in. There is one too many of it now. It has left 0, so one more is wrong. | mark orange 0 | row missing: t:1 e:1 a:1 s:-1 | row wrong: 4
step t comes in, and is right now. | mark blue 0; orange 1 | row missing: t:0 e:1 a:1 s:-1 | row wrong: 3
step e comes in, and is right now. The window has three letters. | mark blue 0,1; orange 2 | row missing: t:0 e:0 a:1 s:-1 | row wrong: 2
step a comes in, and is right. | mark blue 0-2; orange 3 | row missing: t:0 e:0 a:0 s:-1 | row wrong: 1
step The window would be too long, so the s leaves. It goes back to 0, and is right too. | mark gray 0; green 1-3 | row missing: t:0 e:0 a:0 s:0 | row wrong: 0 | note nothing is wrong: found
```

```python title="hidden_mix.py"
from collections import Counter

def hidden_mix(word, text):
    missing = Counter(word)                  # how many of each letter are still missing
    wrong = len(missing)                     # for how many letters the number is not right
    for i, c in enumerate(text):
        missing[c] -= 1
        if missing[c] == 0:
            wrong -= 1
        elif missing[c] == -1:
            wrong += 1
        if i >= len(word):
            old = text[i - len(word)]        # leaves the window
            missing[old] += 1
            if missing[old] == 0:
                wrong -= 1
            elif missing[old] == 1:
                wrong += 1
        if wrong == 0:
            return True
    return False

print(hidden_mix("tea", "steam"), hidden_mix("ab", "acb"))
```

```text
True False
```

`wrong` avoids comparing all 26 counters in each step. When a counter becomes 0, one letter is right. When it leaves 0, one becomes wrong.

### Greedy or DP?

This is the most frequent doubt of all, because both belong to "the most" and "the fewest". Look at two problems that seem to be twins:

| | As many meetings as possible in one room | Jobs with a pay, as much money as possible |
| --- | --- | --- |
| Suspicion | always take the one that ends first | always take the one that ends first |
| Look for a counterexample | none found | `[1, 2]` pays 1, `[1, 9]` pays 100. Taking the first one costs 99 |
| Reason | whoever ends first leaves the most time, and all count the same | the pay decides too, and one cannot see at the beginning what it costs later |
| Result | greedy (lesson 33) | DP: take it or leave it (lessons 36 and 46) |

So the procedure is: write down the greedy rule in one sentence. Then try for two minutes to break it with three or four small elements, best with one that looks good now and is bad later. If it breaks, it is DP. If not, look for the reason: "exchanging the first step for mine never makes it worse". And if you find neither, take DP. It is slower, but it is right.

### When the question can be turned round

> Flower i blooms from day `blooms[i]` on. A bunch needs `size` flowers side by side. On which day can you make `bunches` bunches for the first time? (On LeetCode: 1482, Minimum Number of Days to Make m Bouquets. Medium.)

Finding the day directly is difficult. But if somebody **tells** me a day, I can check it in one walk. And if day 12 works, day 13 works as well. "First day from which on it works": binary search over the answer (lesson 17).

```python title="first_day.py"
def first_day(blooms, bunches, size):
    if bunches * size > len(blooms):
        return -1

    def works(day):
        made = row = 0
        for b in blooms:
            row = row + 1 if b <= day else 0
            if row == size:
                made, row = made + 1, 0
        return made >= bunches

    low, high = min(blooms), max(blooms)
    while low < high:
        middle = (low + high) // 2
        if works(middle):
            high = middle
        else:
            low = middle + 1
    return low

print(first_day([1, 10, 3, 10, 2], 3, 1), first_day([7, 7, 7, 7, 12, 7, 7], 2, 3))
```

```text
3 12
```

**The question that uncovers this pattern:** "Would it be easier if somebody told me the answer, and I only had to check it?"

### If no word helps

1. **Sort it** and look again. This costs only n log n, and is always allowed if n log n is allowed.
2. **Stand at one element**, and ask: what do I need to know about all before me? One number, a set, the largest, a sorted list? The answer is the data structure.
3. **What was the last decision?** This leads to DP.
4. **Solve it slowly**, and look at what is calculated twice.
5. **Turn it round:** from the end, from the right, "which ones may I throw away" instead of "which ones may I keep".

## Worked example

**Problem: Cars in one lane.** Cars drive to a goal, each with a place and a speed. Nobody can overtake. Whoever catches up drives on behind the slower one, in a group. In how many groups do they arrive? (On LeetCode: 853, Car Fleet. Medium.)

1. **Input:** pairs (place, speed). **Wanted:** a number. **Limits:** 100,000. So at most n log n.
2. **Words:** "catches up", "behind". None is in the table. So go through the list above.
3. **Sort:** by place. Who influences whom? Only the car **in front** can slow somebody down. So begin at the front, close to the goal.
4. **Simulate the driving?** Tempting, but unnecessary. What counts is only the **time** at which a car would arrive alone: `(goal - place) / speed`.
5. **Stand at one car.** What do I need to know about all before me? If I would arrive earlier than, or at the same time as, the group in front of me, I run into it. If I am slower, I form a new group. So only **one number**: the time of the last group.

```algo
title Goal 12. Sorted by place, from the front
grid 10 8 5 3 0 / 1 1 7 3 12
cols a b c d e
names place time
step a arrives after 1. The first group. | mark green 1:0 | row last_group: 1
step b would also need 1: catches up exactly at the goal. The same group. | mark blue 1:1 | row last_group: 1
step c needs 7: never catches up. A new group. | mark green 1:2 | row last_group: 7
step d would need only 3, but runs into c. | mark blue 1:3 | row last_group: 7
step e needs 12: a new group. | mark green 1:4 | row last_group: 12 | note 3 groups
```

```python title="car_groups.py"
def car_groups(goal, places, speeds):
    groups = 0
    last = 0                                     # when the group in front arrives
    for place, speed in sorted(zip(places, speeds), reverse=True):
        time = (goal - place) / speed
        if time > last:
            groups += 1
            last = time
    return groups

print(car_groups(12, [10, 8, 0, 5, 3], [2, 4, 1, 1, 3]))
```

```text
3
```

6. **What was it?** Sorting, and one number that is remembered. On the internet, this problem is listed under "stack". You can do it with one, but you never need more than the top. The label is not important. The question in point 5 is.

## For the second visit

### More situations, for the second visit

Each of these ideas makes a problem easy that otherwise looks hopeless. Read only the left column, and ask yourself which question you would ask first.

**Lists, texts, and counting**

| The situation | The idea | Where |
| --- | --- | --- |
| "k elements side by side with as few moves as possible", the smallest sum of distances | meet at the median; subtract the position from each place | [19](/programming/dsa/19-sorting-to-solve/#where-do-we-meet) |
| condition with two positions, such as `a[i] + a[j] == i + j` | bring all about i to one side, then look for the partner | [06](/programming/dsa/06-hash-tables/) |
| "each letter at least k times", the window does not know when to shrink | also fix how many different letters are allowed | [09](/programming/dsa/09-sliding-window/#when-it-does-not-work) |
| "how many places in this range have the property?", many questions | write 1 or 0 for each place, then prefix sums | [10](/programming/dsa/10-prefix-sums/#count-places-with-a-property) |
| rows and columns can be switched | the decision for the first row fixes everything else | [11](/programming/dsa/11-matrices/#the-first-row-decides-everything) |
| brackets with a joker | do not try all cases, carry the smallest and largest possible number | [13](/programming/dsa/13-stacks/#brackets-with-a-joker) |
| a structure that doubles in each step, one single place is wanted | follow only this one place back through the steps | [04](/programming/dsa/04-recursion/#where-does-one-element-end-up) |
| a circle has to be cut, or covered | allow every beginning, and double the jumps: 1, 2, 4, ... | [17](/programming/dsa/17-search-the-answer/#cutting-a-circle) |
| only the move at the edge can still repair the edge | nothing to choose: each step is forced | [33](/programming/dsa/33-greedy/#the-first-unfinished-place-decides) |
| "the next free one from here on", nothing becomes free again | union-find that points to the right | [30](/programming/dsa/30-union-find/#the-next-free-place) |

**Trees and graphs**

| The situation | The idea | Where |
| --- | --- | --- |
| "is a above b?", or changes to whole subtrees | number the nodes in the order of the walk, then a subtree is a range | [21](/programming/dsa/21-tree-problems/#a-subtree-becomes-a-range) |
| the sum over all pairs of the largest link on their way | sort the links; each join connects size · size new pairs | [30](/programming/dsa/30-union-find/#the-cheapest-network) |
| exactly t steps, t is huge | going there and back costs 2, so only even or odd matters | [27](/programming/dsa/27-grid-graphs/) |
| something spreads, and somebody flees | two waves, first the one that does not care | [27](/programming/dsa/27-grid-graphs/#fire-many-starts-at-once) |
| a game with circles, a draw is possible | from the end backwards, with counters | [28](/programming/dsa/28-topological-sort/#games-that-can-go-round-in-circles) |
| "which tasks have the same place in every order?" | sets of predecessors as large numbers | [28](/programming/dsa/28-topological-sort/#is-the-place-of-a-task-fixed) |
| many conditions `x - y <= c` | each condition is a road, a negative circle is a contradiction | [29](/programming/dsa/29-shortest-paths/#negative-costs-bellman-ford) |
| two sides with lists of favourites | ask, hold, and let go when a better one comes | [31](/programming/dsa/31-advanced-graphs/#nobody-wants-to-exchange) |

**Decisions**

| The situation | The idea | Where |
| --- | --- | --- |
| two players, both play perfectly | I win if one move leads to a place where the other one loses | [37](/programming/dsa/37-dp-advanced/#games) |
| the same with several piles | XOR of all piles | [38](/programming/dsa/38-bits/#the-game-with-several-piles) |
| choose exactly k connected nodes in a tree | each node reports a row: the best for 1, 2, 3, ... nodes | [37b](/programming/dsa/37b-dp-harder-states/#when-a-node-must-report-a-whole-row) |
| cover a narrow board without gaps | cell by cell, the state is the edge as bits | [37b](/programming/dsa/37b-dp-harder-states/#covering-a-board) |
| each cell may come from **every** cell of the row above | one walk from the left, one from the right | [35](/programming/dsa/35-dp-grids-and-texts/#when-every-cell-of-the-row-above-is-allowed) |
| the k-th arrangement of very many | count whole blocks, and skip them | [32](/programming/dsa/32-backtracking/) |
| only the best is wanted, and trying is too slow | an optimistic estimate of the rest; if it does not win, go back | [32](/programming/dsa/32-backtracking/#cut-early) |

**Numbers and ranges**

| The situation | The idea | Where |
| --- | --- | --- |
| "choose k numbers with the greatest common divisor" | go through the divisors, not the numbers | [39](/programming/dsa/39-mathematics/#all-multiples-of-all-numbers) |
| the largest XOR of any selection | keep at most one number per highest bit | [38](/programming/dsa/38-bits/#the-largest-xor-of-any-selection) |
| "the first place with at least x", and changes | walk down the tree, first ask the left child | [41b](/programming/dsa/41b-segment-trees-advanced/#down-the-tree-the-first-place-that-is-large-enough) |
| a chain of steps such as "+3", "at most 10", one of which changes | each block reports its rule instead of a number | [41b](/programming/dsa/41b-segment-trees-advanced/#a-block-may-also-report-a-rule) |
| the k smallest sums, far too many candidates | give each candidate exactly one parent, then use a heap | [23](/programming/dsa/23-heaps/#the-k-smallest-sums) |
| "who is near me?" on a map | a grid with cells as wide as the radius, 9 lookups | [43](/programming/dsa/43-structures-in-systems/#who-is-near-me) |

## Demo lab

The sheet from the envelope. Read each problem, underline the signals, and write down **only the suspicion**, not a solution. You have ten minutes.

1. Of a list with 200,000 numbers, find the longest piece without gaps with at most two different values.
2. 18 people, two teams. The sum of the strengths should be as equal as possible.
3. Which value is in the middle after each new measurement?
4. In a grid with walls, how few steps from A to B?
5. The same, but you may break through up to 3 walls.
6. Can one read all courses, if some require others?
7. For each day: how many days until a higher price?
8. Text of 1,000 letters: fewest insertions until it reads the same from both sides.
9. The smallest speed with which all packets are delivered in 8 hours.
10. A list with n + 1 numbers from 1 to n. Which one is there twice? Do not change the list, no additional memory.
11. All ways to place 9 queens.
12. 100,000 friendships come one after the other. After which one does everybody know everybody, directly or indirectly?

<details>
<summary>The suspicions</summary>

1. "Without gaps", "longest", "at most": sliding window (09).
2. n = 18: all selections, as bits, or a knapsack (36, 37).
3. "After each new one", "middle": two heaps (23).
4. "Fewest steps": BFS (27).
5. BFS with a larger state: (row, column, walls still allowed) (27).
6. "Require": topological sort, looking for a cycle (28).
7. "Until a higher one": monotonic stack (14).
8. Length minus the longest palindrome with gaps: DP over two texts (35).
9. "Smallest speed with which it works": binary search over the answer (17).
10. The numbers are pointers to places: a list with a cycle, slow and fast (12). Or binary search over the value.
11. "All ways", small: backtracking (32).
12. "Directly or indirectly", links come one by one: union-find (30).

Fewer than nine right? Then you know which lessons are waiting for you.

</details>

## Exercises

**Recall**

1. Which cost is allowed for n up to 200,000? And for n up to 18?
2. What are the three questions for the first minute?
3. What does "the state is the node" mean?

**Apply**

4. **Medium: The hidden word.** `python3 judge.py hidden_mix`.
5. **Medium: The lock.** `python3 judge.py fewest_turns`.
6. **Medium: Flowers.** `python3 judge.py first_day`.

**Troubleshoot**

7. A colleague reads "longest piece with a sum of at most k", and writes a sliding window. The list contains negative numbers. What happens?
8. Someone solves "fewest coins" with sorting and greedy, and all three examples are right. What do you advise?
9. For "shortest way with costs", BFS was used, and the result is sometimes too expensive. Why was the signal misread?

**Design**

10. "The services start in the wrong order after a power failure." Translate it: what are nodes, links, and what is wanted?
11. "Which customers have used the same credit card, the same address or the same telephone, directly or through others?" Which tool?
12. "At what time were most people in the shop?", given: arrival and departure of each one. Name two different solutions.

<details>
<summary>Solutions</summary>

1. n log n. And 2ⁿ, that is 262,144.
2. What is the input, what is wanted, how large is it?
3. Everything that describes the present situation is one node. Each possible action is a link. Then graph algorithms work, without a graph in the text.
4. See [Two suspicions, one test](#two-suspicions-one-test).
5. See [Strip off the story](#strip-off-the-story).
6. See [When the question can be turned round](#when-the-question-can-be-turned-round).
7. The window relies on this: longer means a larger sum. With negative numbers, this is wrong. So prefix sums, and one idea more. A piece is all right if `total now - total before it <= k`, so if the total before it was **at least** `total now - k`. The earlier such a total occurred, the longer the piece. So for each end we look for the **first** place at which the total reached this value. For this, also write down the largest total so far. This row never falls, so the place can be found with binary search: O(n log n). For `[3, -2, 4, 1]` and k = 3:

   | Numbers so far | 0 | 1 | 2 | 3 | 4 |
   | --- | --- | --- | --- | --- | --- |
   | Total | 0 | 3 | 1 | 5 | 6 |
   | Largest total so far | 0 | 3 | 3 | 5 | 6 |

   At the end (total 6), we look for the first earlier total of at least 6 - 3 = 3. That is after 1 number. So the piece consists of the numbers 2 to 4: -2 + 4 + 1 = 3, length 3.

   ```python title="longest_at_most.py"
   from bisect import bisect_left

   def longest_at_most(nums, k):
       tops, total, best = [0], 0, 0                  # tops: the largest total so far
       for i, x in enumerate(nums, 1):
           total += x
           j = bisect_left(tops, total - k)           # the first place that reached this value
           best = max(best, i - j)
           tops.append(max(tops[-1], total))
       return best

   print(longest_at_most([3, -2, 4, 1], 3), longest_at_most([5, 6], 3))
   ```

   ```text
   3 0
   ```

   (If no total was large enough, j is i, and the length is 0.) A relative on LeetCode: 862, Shortest Subarray with Sum at Least K. Hard.
8. Look for a counterexample: coins 1, 3, 4 and the amount 6. Greedy without a proof is only a suspicion. DP is safe.
9. BFS counts **steps**. "Fewest steps" and "cheapest" are different questions, as soon as the steps cost different amounts: Dijkstra.
10. Nodes: services. Links: "needs". Wanted: an order in which each one comes after everything it needs. Topological sort, and a cycle must be reported.
11. Union-find: join customers with the same card, address or number. "Directly or through others" is the signal.
12. Sort all arrivals (+1) and departures (-1) by time, and add up, remembering the maximum. Or differences in an array of minutes (lesson 10). Or a heap of departures.

</details>

## Break-fix scenario

Time limit: 10 minutes. The program counts groups of cars. For the example, 3 is correct. For `goal = 100, places = [0, 2, 4], speeds = [4, 2, 1]` it returns 1, correct. For places `[4, 0, 2]` with speeds `[1, 4, 2]`, which are the same cars in another order, it returns 2.

```python title="broken.py"
def car_groups(goal, places, speeds):
    groups = 0
    last = 0
    for place, speed in list(zip(places, speeds))[::-1]:
        time = (goal - place) / speed
        if time > last:
            groups += 1
            last = time
    return groups
```

Test it with `python3 judge.py car_groups broken/44.py`. On what does the program silently rely?

<details>
<summary>Solution</summary>

It goes from the back to the front, and relies on the cars being **sorted by place** in the input. Nothing about this stands in the problem. `sorted(zip(places, speeds), reverse=True)`.

"All tests with examples are green" says little if all examples have the same convenient property. So always ask: which property do my examples have that is not promised?

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? n is up to 18, and "each person belongs to exactly one group". First suspicion?
- Sorting
+ All selections, as bits
- Binary search

? "The smallest capacity with which everything can be transported in 5 days."
- Dynamic programming
+ Binary search over the answer
- Heap

? "For each house: the next taller one to the right."
+ Monotonic stack
- Sliding window
- Trie

? "Return the number of ways, modulo 1,000,000,007."
- Backtracking
+ Dynamic programming or counting
- Greedy

? A grid, all steps cost the same, "fewest steps".
+ BFS
- DFS
- Dijkstra is necessary

? n up to 5,000. Which cost is still all right?
- n³
+ n²
- 2ⁿ

? "The 10 most frequent words" out of millions.
- Trie and DFS
+ Hash table and heap
- Union-find

? A sorted list, "find two numbers with the sum x", without extra memory.
+ Two fingers
- Hash table
- Backtracking

? What is a pattern, until it has been tested with an example?
- The solution
+ A suspicion
- A proof

? "Return all combinations." What limits the running time from below?
- The length of the input
+ The number of answers
- The memory
```

## Common mistakes

- **Beginning to write as soon as a word fits.**
- **Not reading the limits.**
- **Holding on to the first idea.** Five minutes without progress: next candidate.
- **Learning solutions by heart** instead of the thought that leads to them.
- **Overlooking promises:** "sorted", "all different", "no negative numbers". Each of them is there for a reason.

## In production

- **Translate tickets into sentences without a story:** "Given: ..., wanted: ..., size: ...". This often solves half of it, and shows what is missing.
- **Is there a library for it?** Recognising the pattern gives you the search word: "topological sort", "interval tree", "rate limiter".
- **Is it large enough?** For 50 elements, the simplest solution is the best, whatever the pattern is.

## The same idea in other languages

Patterns do not depend on the language, only the tools have other names:

- **[Go](/programming/go/06-maps/):** `map`, `container/heap`, `slices.BinarySearch`.
- **[Rust](/programming/rust/16-collections/):** `HashMap`, `BinaryHeap`, `partition_point`.
- **Java:** `HashMap`, `PriorityQueue`, `ArrayDeque`, `TreeMap` (sorted, which Python lacks).

## Oral questions

1. *How do you approach an unknown problem?* Strong answer: input, wanted, limits; candidates; test with an example; simple solution first. ([Three questions](#three-questions-in-one-minute))
2. *What do limits tell you?* Strong answer: allowed steps, table with examples. ([The limits](#the-limits))
3. *When is a problem without a graph a graph problem?* Strong answer: states and actions, example lock. ([Strip off the story](#strip-off-the-story))
4. *How do you decide between window and prefix sums?* Strong answer: does growing only make it larger? Negative numbers, exact sum. ([Exercises](#exercises))
5. *What do you do when nothing fits?* Strong answer: sort, stand at one element, last decision, slow solution, turn it round. ([If no word helps](#if-no-word-helps))

## Cheat sheet

| Signal | Tool |
| --- | --- |
| n ≤ 20 | selections, bits, backtracking |
| n ≤ 5,000 | n², DP |
| n ≤ 10⁶ | n log n or n |
| huge number | log n, mathematics |
| without gaps | window, prefix sums |
| next larger | monotonic stack |
| k largest | heap |
| smallest x that works | binary search over the answer |
| fewest steps | BFS over states |
| must come before | topological sort |
| directly or indirectly | union-find |
| all possibilities | backtracking |
| number, best, with choices | DP |
| can I check a given answer easily? | binary search |

## Primary sources

- [Python: TimeComplexity](https://wiki.python.org/moin/TimeComplexity)
- [USACO Guide: time complexity and limits](https://usaco.guide/bronze/time-comp)
- [LeetCode: problem list by topic](https://leetcode.com/problemset/), for more practice

```next
You read a problem like a map: first the legend, then the way.
Next morning, the guest is back. She does not order an espresso. She puts a visiting card on the table, face down. "I have not been quite honest with you," she says. "All these weeks, I have been doing my work here." Lena turns the card over. Under the name, there are three words: Head of Hiring. "Do you have 45 minutes?"
/programming/dsa/45-the-interview/ | The coding interview
```
