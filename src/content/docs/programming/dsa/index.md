---
title: Algorithms and coding problems
description: The complete course on data structures and algorithms, and how to recognise and solve LeetCode-style problems.
sidebar:
  label: Overview
  order: 0
---

Two programs give the same answer. One needs a second, the other a week. The
difference is rarely the computer or the language. It is the **algorithm**, the way
the work is done, and the **data structure**, the way the data is kept.

Interviews test this with short problems, as on LeetCode: a text, an example, an empty
function, and 45 minutes. These problems look endless. In truth, about twenty patterns
solve nearly all of them. This course teaches every pattern from zero: what it is, why it
works, **how you recognise it**, and how you write it without a mistake.

You need the first stage of the [Python course](/programming/python/), up to
[functions](/programming/python/08-functions/). For some parts from lesson 4 on, and for
all lessons from 12 on, also
[classes](/programming/python/13-classes/). You need no mathematics beyond school.

```mermaid
flowchart LR
  a[First steps] --> b[Arrays and texts] --> c[Lists, stacks, queues] --> d[Search and sort] --> e[Trees and heaps] --> f[Graphs] --> g[Making choices] --> h[Expert tools] --> i[Interview]
```

## How to use this course

1. Read a lesson in order. Click through the pictures and guess before you look.
2. Solve its problems on your own machine. The course has a
   [judge](https://github.com/prasaisushant/learn/tree/main/labs/programming/dsa), a program that
   tests your solution as LeetCode does, with hundreds of tests and a time limit.
3. Try each problem for 20 to 30 minutes. Then open the hint, not the solution.
4. Solve it again after a day, a week and a month, from an empty file. A solution that you have
   only read is gone after three days.

All problems here have their own texts. Where LeetCode has a similar one, its number
and name stand beside it, so that you can go on practising there.

## Course contents

### Stage 1: First steps

How problems look, how to measure a solution, and a method that works for all of them.

| Lesson | What you learn |
| --- | --- |
| [Algorithms and coding problems](/programming/dsa/01-what-is-an-algorithm/) | What an algorithm and a data structure are, how a LeetCode problem is built, how to test a solution |
| [Big O: time and memory](/programming/dsa/02-big-o/) | Count steps, compare solutions, read the time limit out of the size of the input |
| [A method for every problem](/programming/dsa/03-solving-method/) | Seven steps from the text to tested code, and what to do when you are stuck |
| [Recursion](/programming/dsa/04-recursion/) | Functions that call themselves, the call stack, base cases, recursion trees |

### Stage 2: Arrays and texts

Most interview problems begin with a list or a text.

| Lesson | What you learn |
| --- | --- |
| [Arrays](/programming/dsa/05-arrays/) | How values lie in memory, what is fast and slow, how a list grows, changing it in place |
| [Hash tables](/programming/dsa/06-hash-tables/) | Find anything in one step: counting, grouping, pairs, and how it works inside |
| [Texts](/programming/dsa/07-strings/) | Palindromes, anagrams, building texts, numbers in texts |
| [Two pointers](/programming/dsa/08-two-pointers/) | Two positions that walk through sorted data, or one that reads and one that writes |
| [Sliding window](/programming/dsa/09-sliding-window/) | The best part of a list, without looking at each part again |
| [Prefix sums](/programming/dsa/10-prefix-sums/) | The sum of any range in one step, and many changes at once |
| [Matrices](/programming/dsa/11-matrices/) | Rows and columns: walk, turn, search, change in place |

### Stage 3: Lists, stacks and queues

Structures that decide what comes next.

| Lesson | What you learn |
| --- | --- |
| [Linked lists](/programming/dsa/12-linked-lists/) | Nodes and links, turning a list around, finding a circle |
| [Stacks](/programming/dsa/13-stacks/) | Last in, first out: brackets, undo, calculating |
| [Monotonic stacks](/programming/dsa/14-monotonic-stack/) | The next larger value for everybody, in one walk |
| [Queues and deques](/programming/dsa/15-queues/) | First in, first out, circular buffers, the largest value in a window |

### Stage 4: Search and sort

Order makes everything faster.

| Lesson | What you learn |
| --- | --- |
| [Binary search](/programming/dsa/16-binary-search/) | Halve the work each time, and never again be wrong by one |
| [Binary search on the answer](/programming/dsa/17-search-the-answer/) | Search among possible answers instead of values |
| [Sorting algorithms](/programming/dsa/18-sorting-algorithms/) | Insertion sort, merge sort, quicksort, heapsort, counting sort, Timsort |
| [Sorting as a tool, intervals](/programming/dsa/19-sorting-to-solve/) | Sort first, then the problem is easy: overlaps, meetings, own orders |

### Stage 5: Trees and heaps

Data with branches.

| Lesson | What you learn |
| --- | --- |
| [Binary trees](/programming/dsa/20-binary-trees/) | The parts of a tree, and four ways to walk through it |
| [Solving tree problems](/programming/dsa/21-tree-problems/) | What a node asks its children, and what it hands up |
| [Binary search trees](/programming/dsa/22-binary-search-trees/) | Sorted trees: search, insert, delete, check |
| [Heaps and priority queues](/programming/dsa/23-heaps/) | The smallest value at once: top k, merging, a median that moves |
| [Balanced trees and B-trees](/programming/dsa/24-balanced-trees/) | Rotations, red-black trees, and why databases use B-trees |
| [Tries](/programming/dsa/25-tries/) | Words that share their beginnings: completing, routing, word search |

### Stage 6: Graphs

Things and their connections.

| Lesson | What you learn |
| --- | --- |
| [Graphs, BFS and DFS](/programming/dsa/26-graphs/) | Store a graph and walk through it, wide or deep |
| [Grids as graphs](/programming/dsa/27-grid-graphs/) | Islands, mazes, spreading fire, distance to the nearest |
| [Order and circles](/programming/dsa/28-topological-sort/) | Which step comes first, and when it is impossible |
| [Shortest paths](/programming/dsa/29-shortest-paths/) | Dijkstra, Bellman-Ford, Floyd-Warshall, and when to use which |
| [Union-find and spanning trees](/programming/dsa/30-union-find/) | Who belongs together, and the cheapest network |
| [Advanced graphs](/programming/dsa/31-advanced-graphs/) | Two colours, bridges, strong components, Euler paths, maximum flow |

### Stage 7: Making choices

Try all, take the best now, or remember.

| Lesson | What you learn |
| --- | --- |
| [Backtracking](/programming/dsa/32-backtracking/) | Subsets, orders, puzzles: try, go deeper, take it back |
| [Greedy algorithms](/programming/dsa/33-greedy/) | When the best next step is enough, and how to prove it |
| [Dynamic programming](/programming/dsa/34-dynamic-programming/) | Remember results: from slow recursion to a small table |
| [Dynamic programming in two dimensions](/programming/dsa/35-dp-grids-and-texts/) | Paths in a grid, comparing two texts |
| [Knapsack problems](/programming/dsa/36-knapsack/) | Take it or leave it: budgets, coins, equal halves |
| [Advanced dynamic programming](/programming/dsa/37-dp-advanced/) | Growing sequences, intervals, situations, games, trees, sets as bits |
| [Harder states](/programming/dsa/37b-dp-harder-states/) | Runs, partners, rows per node, digits, whole groups, boards |

### Stage 8: Expert tools

For hard problems and real systems.

| Lesson | What you learn |
| --- | --- |
| [Bits](/programming/dsa/38-bits/) | XOR, masks, counting, sets in one number |
| [Mathematics for problems](/programming/dsa/39-mathematics/) | Divisors, primes, powers, remainders, counting possibilities, averages |
| [Points in the plane](/programming/dsa/39b-geometry/) | Left or right, the rubber band, inside or outside, the two closest points |
| [Searching in texts](/programming/dsa/40-string-search/) | KMP, the Z function, rolling hashes |
| [Fenwick and segment trees](/programming/dsa/41-range-trees/) | Questions about ranges while the data changes |
| [Advanced segment trees](/programming/dsa/41b-segment-trees-advanced/) | What a block must report, walking down the tree, set and add |
| [Design a data structure](/programming/dsa/42-design-problems/) | LRU and LFU caches, random sets, structures made of two others |
| [Structures of large systems](/programming/dsa/43-structures-in-systems/) | Bloom filters, HyperLogLog, consistent hashing, skip lists, LSM trees |

### Stage 9: Interview preparation

Put it all together, against the clock.

| Lesson | What you learn |
| --- | --- |
| [Find the right pattern](/programming/dsa/44-pattern-finder/) | From the words of a problem to the tool that solves it |
| [The coding interview](/programming/dsa/45-the-interview/) | 45 minutes, minute by minute: talk, code, test, recover |
| [Mixed practice](/programming/dsa/46-mixed-practice/) | Problems without a hint which lesson they belong to, with full solutions |
| [Interview questions](/programming/dsa/95-interview-questions/) | Questions with short and deep answers |
| [Interview tasks](/programming/dsa/96-interview-tasks/) | Timed tasks with solutions |
| [Cheat sheet](/programming/dsa/99-cheat-sheet/) | All templates and costs on one page |

## When you have finished

You read a problem you have never seen, say what its input size allows, name the
pattern and why it fits, write the code without help, test it with the nasty cases, and
explain its cost. You also know which structure hides in a database index, a
router, a cache and a load balancer.

## Primary sources

- [Time complexity of the Python types](https://wiki.python.org/moin/TimeComplexity)
- [The Python standard library](https://docs.python.org/3/library/)
- [Introduction to Algorithms (Cormen, Leiserson, Rivest, Stein)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Algorithms (Jeff Erickson), a free book](https://jeffe.cs.illinois.edu/teaching/algorithms/)
- [Dictionary of Algorithms and Data Structures (NIST)](https://xlinux.nist.gov/dads/)
