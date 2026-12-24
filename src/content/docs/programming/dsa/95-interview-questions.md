---
title: Interview questions
description: "59 interview questions about algorithms and data structures, each with a short answer, the details that make it strong, and the next question."
sidebar:
  label: Interview questions
  order: 95
---

```story
Lena now sits on the other side of the table. A young woman is waiting for the first question, and holds on to her cup.
"Before we begin," says Lena, "you may think aloud. You may ask. And you may say that you do not know something."
```

These 59 questions are typical for the part of an interview in which nobody writes code. They repeat the whole course, so they are also a good last test. The tasks with code are on the [next page](/programming/dsa/96-interview-tasks/).

**How to use this page:**

1. Read only the question. **Say your answer aloud**, in about 30 seconds.
2. Open the block, and compare with the **short answer**. Other words are fine. The facts must be there.
3. **Go deeper** shows what makes a good answer a strong one, and links to the lesson that explains it.
4. **They may ask next** is the usual second question, with a short answer in brackets.

**Basic** is for a first job. **Intermediate** is for people who write programs every day. **Advanced** is for difficult positions and large systems.

Not all at once: there are nine sections, so take one per day, and mark the questions at which you got stuck.

```mermaid
flowchart LR
  A["read the question"] --> B["answer aloud, 30 seconds"]
  B --> C{"compare: are the facts there?"}
  C -->|yes| D["say the cost and one example too"]
  C -->|no| E["read the lesson behind the link"]
  E --> F["ask yourself again tomorrow"]
  F --> B
```

**Three rules:**

- **Name the cost without being asked.** Time and memory belong to every answer.
- **One example is worth more than three definitions.**
- **"I do not know, but I would find out like this"** is a good answer.

## Costs and basics

<details>
<summary>1. <strong>Basic</strong> · What does O(n log n) mean, in plain words?</summary>

**Short answer.** It says how the work grows with the size of the input. With twice as much data, an O(n log n) program needs a little more than twice as long. It is the typical cost of good sorting.

**Go deeper.** Say that O leaves out constant factors and small terms, and describes growth, not seconds. For a million elements, n log n is about 20 million steps, and n² is a million million. [The seven speeds](/programming/dsa/02-big-o/#the-seven-speeds-in-numbers).

**They may ask next.** "Can an O(n²) program be quicker than an O(n log n) one?" (Yes, for small inputs, because of the constant factors. Python's own sort uses insertion sort for short runs.)

</details>

<details>
<summary>2. <strong>Basic</strong> · What is the difference between worst case, average and amortised cost?</summary>

**Short answer.** Worst case is the most expensive possible input. Average is the expected cost over typical inputs. Amortised is the average over many operations in a row, guaranteed, even if single ones are expensive.

**Go deeper.** Examples: a hash table finds in O(1) on average, O(n) in the worst case. `append` on a list is O(1) amortised, because the list is made larger only rarely, and then in proportion to its size (in CPython by about one eighth). [Best, worst and average](/programming/dsa/02-big-o/#best-worst-and-average).

**They may ask next.** "Where does the difference matter?" (In systems with a time limit for each single request. One expensive resize can be too late there, although the average is excellent.)

</details>

<details>
<summary>3. <strong>Basic</strong> · What does <code>x in list</code> cost, and why is this a frequent mistake?</summary>

**Short answer.** O(n), because Python must look at each element. Inside a loop, this gives O(n²), although one sees only one loop.

**Go deeper.** A set answers the same question in O(1) on average. Other hidden loops: `list.insert(0, x)`, `list.pop(0)`, slices, and adding to a text with `+=`. [Hidden loops](/programming/dsa/02-big-o/#hidden-loops-in-python).

**They may ask next.** "When would you still take the list?" (With a handful of elements, or when the values cannot be hashed.)

</details>

<details>
<summary>4. <strong>Basic</strong> · How do you tell from the limits which solution is wanted?</summary>

**Short answer.** I count on about 10⁷ simple steps per second in Python. n up to 20 allows 2ⁿ, up to a few thousand n², up to a million n log n, and beyond that only log n or a formula.

**Go deeper.** The limits also exclude ideas at once, before I spend time on them. [The limits](/programming/dsa/44-pattern-finder/#the-limits).

**They may ask next.** "And if no limits are given?" (I ask. If there is no answer, I say what my solution can handle.)

</details>

<details>
<summary>5. <strong>Intermediate</strong> · What does recursion cost in memory?</summary>

**Short answer.** Each open call lies on the call stack. So the memory is O(depth). For a balanced tree, this is log n, for a chain n.

**Go deeper.** Python stops at a depth of about 1,000. Ways out: a loop, a stack of my own, or a higher limit with care. [The call stack](/programming/dsa/04-recursion/#the-call-stack).

**They may ask next.** "What is tail recursion, and does Python use it?" (A call as the very last step. Some languages turn it into a loop. Python does not.)

</details>

<details>
<summary>6. <strong>Intermediate</strong> · How do you prove that a loop is right?</summary>

**Short answer.** With a sentence that is true before and after each round, an invariant. At the end, this sentence together with the condition for stopping gives the result.

**Go deeper.** Example for binary search: "the answer, if it exists, lies between low and high". Each line must keep this sentence true, and the range must get smaller each time. [Be the computer](/programming/dsa/03-solving-method/#step-7-be-the-computer).

**They may ask next.** "What else must you show?" (That the loop ends.)

</details>

<details>
<summary>7. <strong>Advanced</strong> · A program is O(n), but much slower than an O(n log n) one. How can this be?</summary>

**Short answer.** Constant factors and the memory. Going through an array in order uses the processor's cache well. Jumping through a linked list or a large hash table misses it at nearly every step.

**Go deeper.** A miss costs about 100 times as much as a hit. That is why arrays usually win against linked lists, and why B-trees have wide nodes. [When Big O is not the whole truth](/programming/dsa/02-big-o/#when-big-o-is-not-the-whole-truth).

**They may ask next.** "How would you find out?" (Measure with realistic sizes, then use a profiler, and count cache misses with `perf stat`.)

</details>

## Arrays, texts and hash tables

<details>
<summary>8. <strong>Basic</strong> · Array or linked list: when which?</summary>

**Short answer.** An array gives access by position in O(1) and is friendly to the cache. A linked list allows inserting and removing in O(1), if I already have the node. In practice, nearly always the array.

**Go deeper.** Good reasons for a list: an LRU cache, or queues in the kernel, where objects change their place constantly. [What it can do, and what it cannot](/programming/dsa/12-linked-lists/#what-it-can-do-and-what-it-cannot).

**They may ask next.** "Inserting in the middle of a linked list is O(1). Correct?" (Only the inserting. Finding the place is O(n).)

</details>

<details>
<summary>9. <strong>Basic</strong> · How does a hash table work?</summary>

**Short answer.** A function turns the key into a number, and this number gives the place in an array. If two keys get the same place, both are kept there, or the next free place is used. On average, everything is O(1).

**Go deeper.** When it becomes too full, it is made larger, and everything is distributed anew. Mention the worst case O(n), and that keys must not change. [How it works inside](/programming/dsa/06-hash-tables/#how-it-works-inside).

**They may ask next.** "What can go wrong if strangers choose the keys?" (They can produce collisions on purpose. That is why Python mixes a random value into the hashes of texts.)

</details>

<details>
<summary>10. <strong>Basic</strong> · How do you find two numbers with a given sum?</summary>

**Short answer.** Unsorted: go through the list once, and for each number look in a dictionary for the partner `target - x`. O(n) time and memory. Sorted: one finger at each end, O(1) memory.

**Go deeper.** Say the slow way first: all pairs, O(n²). Then name the waste: searching for the partner. [The most famous problem](/programming/dsa/06-hash-tables/#the-most-famous-problem-of-all).

**They may ask next.** "And three numbers with the sum 0?" (Sort, fix one, two fingers for the rest: O(n²). Skip equal values.)

</details>

<details>
<summary>11. <strong>Basic</strong> · When does a sliding window work, and when not?</summary>

**Short answer.** For pieces without gaps, if a longer window makes the value only larger or only smaller. Then both ends only move forward, and it is O(n).

**Go deeper.** With negative numbers and sums, this does not hold. Then prefix sums with a dictionary help. [When it does not work](/programming/dsa/09-sliding-window/#when-it-does-not-work).

**They may ask next.** "Why O(n), although there is a loop in a loop?" (Each element enters once and leaves once.)

</details>

<details>
<summary>12. <strong>Intermediate</strong> · How many pieces of a list have the sum k?</summary>

**Short answer.** I keep the running total, and count in a dictionary how often each total has occurred. For each position, I add the number of earlier totals `total - k`. O(n).

**Go deeper.** The dictionary begins with `{0: 1}` for the empty beginning. It also works with negative numbers. [How many pieces have the sum k](/programming/dsa/10-prefix-sums/#how-many-pieces-have-the-sum-k).

**They may ask next.** "And the longest piece with the sum k?" (Remember the first position of each total instead of the number.)

</details>

<details>
<summary>13. <strong>Intermediate</strong> · Find the most frequent elements in a very large file.</summary>

**Short answer.** Count with a hash table, and keep the k best in a heap of size k: O(n log k). If the different values do not fit into memory, I split by hash into several files, and count each one on its own.

**Go deeper.** Equal values always land in the same file, so the counts are right. If the file is spread over many machines, one very frequent word would send everything to one of them. So each machine counts its own part first, and sends only (word, count). But it must send all its counts: putting together only the ten best of each machine is wrong, because a word can be in eleventh place everywhere and still win in total. If approximate values are enough: count-min sketch. [Top k](/programming/dsa/23-heaps/#top-k-the-small-heap), [structures of large systems](/programming/dsa/43-structures-in-systems/#mental-model).

**They may ask next.** "Why a heap of the smallest ones?" (Its top is the weakest of the k best. So I know at once whether a new one gets in.)

</details>

<details>
<summary>14. <strong>Intermediate</strong> · How do you check whether two texts have the same letters?</summary>

**Short answer.** Count the letters of one, subtract those of the other, and all must be 0. O(n). Sorting both is shorter to write, and O(n log n).

**Go deeper.** Ask about upper and lower case, spaces and Unicode. [Two texts, one counter](/programming/dsa/07-strings/#two-texts-one-counter).

**They may ask next.** "How do you group a million words by this?" (A dictionary with the sorted word, or the 26 counts, as the key.)

</details>

<details>
<summary>15. <strong>Advanced</strong> · Find the smallest missing positive number, with O(1) extra memory.</summary>

**Short answer.** I use the list itself as a table. Each value v from 1 to n is exchanged to place v - 1. Then the first place with a wrong value gives the answer.

**Go deeper.** It is O(n), because each exchange brings one value to its final place. The answer lies between 1 and n + 1, so all others can be ignored. [The position as a memory](/programming/dsa/05-arrays/#the-position-as-a-memory).

**They may ask next.** "And if you may not change the list?" (A set with O(n) memory. If all values are different, also binary search over the answer with counting: fewer than m values in 1 to m means that one of them is missing. With duplicates this is wrong, for example with 1, 1, 3.)

</details>

## Lists, stacks and queues

<details>
<summary>16. <strong>Basic</strong> · What is a stack, and where have you used one?</summary>

**Short answer.** The last one in is the first one out. Calls of functions, undo, checking brackets, walking through a tree in depth without recursion.

**Go deeper.** In Python, a list with `append` and `pop`, both O(1). [Why is a pile useful](/programming/dsa/13-stacks/#why-is-a-pile-useful).

**They may ask next.** "How do you check brackets?" (Put opening ones on the stack. A closing one must fit the top. At the end, the stack must be empty.)

</details>

<details>
<summary>17. <strong>Basic</strong> · Why should one not use a Python list as a queue?</summary>

**Short answer.** `pop(0)` moves all other elements by one place, so it is O(n). `collections.deque` does it in O(1) at both ends.

**Go deeper.** With 100,000 elements, this is the difference between milliseconds and seconds. [How large is the difference](/programming/dsa/15-queues/#how-large-is-the-difference).

**They may ask next.** "What is a ring buffer?" (An array with a fixed size, in which the beginning and end go round. Full means: refuse, or overwrite the oldest.)

</details>

<details>
<summary>18. <strong>Basic</strong> · Turn a linked list around.</summary>

**Short answer.** Go through it with two pointers, `before` and `node`. In each step: remember the next one, turn the link round, move both on. O(n) time, O(1) memory.

**Go deeper.** Return `before` at the end, not `node`. [Turn it around](/programming/dsa/12-linked-lists/#turn-it-around).

**They may ask next.** "And recursively?" (It works, but needs O(n) memory on the call stack.)

</details>

<details>
<summary>19. <strong>Intermediate</strong> · How do you find out whether a linked list has a circle?</summary>

**Short answer.** Slow and fast: one pointer goes one step at a time, the other two. If they meet, there is a circle. If the fast one reaches the end, there is none. O(1) memory.

**Go deeper.** To find the beginning of the circle, put one back to the start, and go on with single steps. They meet there. [Is there a circle](/programming/dsa/12-linked-lists/#is-there-a-circle).

**They may ask next.** "Why can the fast one not jump over the slow one?" (The distance shrinks by exactly one in each round.)

</details>

<details>
<summary>20. <strong>Intermediate</strong> · What is a monotonic stack?</summary>

**Short answer.** A stack whose values are always sorted, for example falling. Before a new one is put on top, all smaller ones are removed, and for them, the new one is the "next larger". O(n) altogether.

**Go deeper.** It solves "days until warmer", the largest rectangle, and prices. Usually, places are stored, not values. [Let the days wait](/programming/dsa/14-monotonic-stack/#let-the-days-wait).

**They may ask next.** "How do you find the largest value of each window of size k?" (A queue that is kept sorted in the same way, and from which old places are removed at the front.)

</details>

<details>
<summary>21. <strong>Advanced</strong> · Design an LRU cache with O(1) for all operations.</summary>

**Short answer.** A dictionary leads from the key to the node, and a doubly linked list keeps the order of use. Reading or writing moves the node to the front. If it is full, the last one goes, and its key is deleted from the dictionary.

**Go deeper.** Two dummies remove the special cases. The node must know its key. In Python, `OrderedDict` is enough. [A cache with five places](/programming/dsa/42-design-problems/#a-cache-with-five-places).

**They may ask next.** "How would Redis do it?" (Approximately: it takes a few random entries, and removes the oldest of them. This saves the links.)

</details>

## Searching and sorting

<details>
<summary>22. <strong>Basic</strong> · Explain binary search, and its most frequent mistakes.</summary>

**Short answer.** In sorted data, I look at the middle, and throw away the half in which the answer cannot be. O(log n). Frequent mistakes: endless loops, being off by one at the borders, and unsorted data.

**Go deeper.** I always write the same form: find the first place at which a condition becomes true. [One form for all](/programming/dsa/16-binary-search/#one-form-for-all-find-the-first-true).

**They may ask next.** "How do you find the first and the last place of a value?" (First place with `>= x`, and first place with `> x`, minus one.)

</details>

<details>
<summary>23. <strong>Basic</strong> · Which sorting algorithms do you know, and what do they cost?</summary>

**Short answer.** Merge sort: always O(n log n), stable, needs O(n) memory. Quicksort: O(n log n) on average, O(n²) in the worst case, in place. Insertion sort: O(n²), but excellent for short or nearly sorted lists. Heapsort: O(n log n) in place, not stable.

**Go deeper.** Real libraries mix them. Python's method uses runs that are already sorted. [What Python does](/programming/dsa/18-sorting-algorithms/#what-python-does).

**They may ask next.** "What does stable mean?" (Equal elements keep their order. So one can sort by a second criterion first, and then by the first.)

</details>

<details>
<summary>24. <strong>Intermediate</strong> · Can one sort more quickly than n log n?</summary>

**Short answer.** Not if one only compares: there are n! orders, and each comparison halves them at best. With whole numbers from a small range, counting sort does it in O(n + k).

**Go deeper.** Radix sort applies this digit by digit. [Can it be faster](/programming/dsa/18-sorting-algorithms/#can-it-be-faster-than-n-log-n).

**They may ask next.** "When is counting sort a bad idea?" (If the range is much larger than the number of values.)

</details>

<details>
<summary>25. <strong>Intermediate</strong> · Find the k-th largest number of an unsorted list.</summary>

**Short answer.** A heap of size k: O(n log k). Or quickselect: divide as in quicksort, but go on only in one half: O(n) on average.

**Go deeper.** Sorting is O(n log n), and often good enough. With a stream, only the heap works. [The k-th largest](/programming/dsa/18-sorting-algorithms/#the-k-th-largest).

**They may ask next.** "What is the worst case of quickselect?" (O(n²). A random pivot makes it practically impossible.)

</details>

<details>
<summary>26. <strong>Intermediate</strong> · What is "binary search over the answer"?</summary>

**Short answer.** If I can check a guessed answer easily, and if from some value on all are possible, then I search for this border. Example: the smallest truck with which everything is delivered in 5 days.

**Go deeper.** Cost: log(range) times the check. [Checking is easier than finding](/programming/dsa/17-search-the-answer/#checking-is-easier-than-finding).

**They may ask next.** "What must be true for it to work?" (The answers must be no, no, no, yes, yes, yes, without going back.)

</details>

<details>
<summary>27. <strong>Intermediate</strong> · How do you merge overlapping times?</summary>

**Short answer.** Sort by beginning. Then go through: if the next one begins before or exactly at the end of the last one, extend it to the larger of the two ends. Otherwise begin a new one. O(n log n).

**Go deeper.** The frequent mistake is to take the end of the new one instead of the maximum. Ask whether ranges that only touch belong together. [Merge ranges](/programming/dsa/19-sorting-to-solve/#merge-ranges).

**They may ask next.** "How many rooms are needed at the same time?" (Sort beginnings and ends as events, and count +1 and -1. The maximum is the answer.)

</details>

<details>
<summary>28. <strong>Advanced</strong> · How do you sort 1 TB with 16 GB of memory?</summary>

**Short answer.** External sorting: read pieces that fit into memory, sort each, and write them to disk. Then merge all pieces at the same time, with a heap that holds the first element of each.

**Go deeper.** Large buffers per file, so that reading stays sequential. With several machines: distribute by ranges, then sort on each. [Merge many sorted lists](/programming/dsa/23-heaps/#merge-many-sorted-lists).

**They may ask next.** "What limits the speed?" (The disk. Everything is read and written twice.)

</details>

## Trees and heaps

<details>
<summary>29. <strong>Basic</strong> · What is the difference between a binary tree and a binary search tree?</summary>

**Short answer.** A binary tree only has at most two children per node. In a search tree, everything on the left is smaller, and everything on the right is larger. So finding costs O(height).

**Go deeper.** The height is log n only if it is balanced. Sorted input makes a chain. [The catch: the height](/programming/dsa/22-binary-search-trees/#the-catch-the-height).

**They may ask next.** "How do you check whether a tree is a search tree?" (Hand down an allowed range to each node. Comparing only with the children is wrong.)

</details>

<details>
<summary>30. <strong>Basic</strong> · Name the ways to go through a tree.</summary>

**Short answer.** In depth: preorder (node first), inorder (left, node, right), postorder (children first). In breadth: level by level with a queue.

**Go deeper.** Inorder gives a search tree in sorted order. Postorder fits when the parent needs results of its children. [Three orders in depth](/programming/dsa/20-binary-trees/#three-orders-in-depth).

**They may ask next.** "Which one would you use to delete a folder?" (Postorder: contents first.)

</details>

<details>
<summary>31. <strong>Basic</strong> · What is a heap, and what is it good for?</summary>

**Short answer.** A tree in which each parent is smaller than its children, stored in a plain array. The smallest is at the top. Look: O(1), push and pop: O(log n).

**Go deeper.** Good for "always the next smallest": scheduling, Dijkstra, top k, merging. Not for searching. [The rule](/programming/dsa/23-heaps/#the-rule).

**They may ask next.** "What does it cost to build a heap from n elements?" (O(n), since most nodes lie far down and hardly move.)

</details>

<details>
<summary>32. <strong>Intermediate</strong> · Find the lowest common ancestor of two nodes.</summary>

**Short answer.** Recursively: if the node is one of the two, return it. Ask left and right. If both return something, I am the answer. Otherwise, I hand on what came. O(n).

**Go deeper.** In a search tree, it is easier: go down as long as both are on the same side. [The lowest common ancestor](/programming/dsa/21-tree-problems/#the-lowest-common-ancestor).

**They may ask next.** "And with a million questions about the same tree?" (Write down for each node its ancestor 1, 2, 4, 8 steps above. Bring the deeper node up to the same depth, then let both jump, largest jumps first, whenever they stay different afterwards. At the end, their parent is the answer. (If they were already the same after the first step, it is this node.) Each question costs O(log n).)

</details>

<details>
<summary>33. <strong>Intermediate</strong> · Why do databases use B-trees and not binary trees?</summary>

**Short answer.** A disk reads in pages of several kilobytes. A B-tree node fills one page and has hundreds of children. So three or four reads are enough for a billion rows.

**Go deeper.** Leaves are linked, so ranges are read in order. An index on (a, b) helps for a, but not for b alone. [B-trees](/programming/dsa/24-balanced-trees/#b-trees-wide-instead-of-high).

**They may ask next.** "When is an LSM tree better?" (With very many writes, since it always writes in one go.)

</details>

<details>
<summary>34. <strong>Intermediate</strong> · How do you calculate the median of a stream of numbers?</summary>

**Short answer.** Two heaps: the smaller half in a max heap, the larger half in a min heap, sizes differing by at most one. The median is at the tops. O(log n) per number.

**Go deeper.** In Python, store negative numbers for the max heap, or use `heappush_max` and `heappop_max` (since 3.14). [A median that moves](/programming/dsa/23-heaps/#a-median-that-moves).

**They may ask next.** "And over a sliding window?" (Lazy removal from the heaps, or a sorted list with binary search.)

</details>

<details>
<summary>35. <strong>Intermediate</strong> · What is a trie, and when is it better than a hash table?</summary>

**Short answer.** A tree in which each way from the root spells the beginning of words. It answers "which words begin with ...", which a hash table cannot.

**Go deeper.** Search costs O(length of the word), independently of the number of words. The price is memory. [Words as ways](/programming/dsa/25-tries/#words-as-ways).

**They may ask next.** "Where is it used in networks?" (Routing tables: the longest matching prefix of an address.)

</details>

<details>
<summary>36. <strong>Advanced</strong> · How does a self-balancing tree stay flat?</summary>

**Short answer.** After inserting or deleting, it checks a rule on the way up, and repairs it with rotations. AVL: the heights of the children differ by at most one. Red-black: colours guarantee that no way is more than twice as long as another.

**Go deeper.** AVL is flatter and finds a little faster. Red-black changes less when writing, and is in most libraries. [Rotation](/programming/dsa/24-balanced-trees/#rotation-turning-without-breaking-the-rule).

**They may ask next.** "What does Python have?" (Nothing in the standard library. One uses `bisect` on a list, or the package `sortedcontainers`.)

</details>

## Graphs

<details>
<summary>37. <strong>Basic</strong> · BFS or DFS: when which?</summary>

**Short answer.** BFS goes in rings and finds the fewest steps. DFS goes deep, and is simple for connected parts, circles and orders. Both O(nodes + links).

**Go deeper.** BFS needs memory for the widest ring, DFS for the longest way. [Two ways to walk](/programming/dsa/26-graphs/#two-ways-to-walk).

**They may ask next.** "When do you mark a node as seen in BFS?" (When putting it into the queue. Otherwise it goes in many times.)

</details>

<details>
<summary>38. <strong>Basic</strong> · How do you store a graph?</summary>

**Short answer.** Usually as a list of neighbours per node: memory for nodes plus links. A matrix needs n², but answers "is there a link?" at once. It is good for small or dense graphs.

**Go deeper.** Often the graph is not stored at all: in a grid or a puzzle, the neighbours are calculated. [How do you store it](/programming/dsa/26-graphs/#how-do-you-store-it).

**They may ask next.** "How large is the matrix for 100,000 nodes?" (10 billion cells. So it is out of the question.)

</details>

<details>
<summary>39. <strong>Intermediate</strong> · How do you find an order for tasks that depend on each other?</summary>

**Short answer.** Topological sort: count for each task how many others must come first. Begin with all zeros, take one, and reduce the count of its followers. O(nodes + links).

**Go deeper.** If fewer tasks come out than went in, there is a circle. [Rules are arrows](/programming/dsa/28-topological-sort/#rules-are-arrows).

**They may ask next.** "How long does it take if everything possible runs in parallel?" (The longest way through the graph, the critical path.)

</details>

<details>
<summary>40. <strong>Intermediate</strong> · Explain Dijkstra, and its limits.</summary>

**Short answer.** Always take the unfinished node with the smallest distance from a heap. Its distance is final. Improve its neighbours. O((V + E) log V).

**Go deeper.** It fails with negative costs, because a later way could still become cheaper. Then Bellman-Ford. [Dijkstra](/programming/dsa/29-shortest-paths/#dijkstra).

**They may ask next.** "What is A*?" (Dijkstra with an estimate of the remaining distance. For the best result, the estimate must never be too large, and must never fall by more than the length of a link when one goes over it. If only the first is true, finished nodes must be allowed to open again.)

</details>

<details>
<summary>41. <strong>Intermediate</strong> · What can union-find do, and what not?</summary>

**Short answer.** It joins groups, and says whether two belong together, in practically O(1). It cannot separate groups, and does not know the way between two nodes.

**Go deeper.** Path compression, and small under large. Used for networks, equal accounts, and Kruskal. [Bosses](/programming/dsa/30-union-find/#bosses).

**They may ask next.** "How do you handle links that are removed?" (If all are known beforehand: read them backwards, then removing becomes adding.)

</details>

<details>
<summary>42. <strong>Intermediate</strong> · How do you find the cheapest network that connects everything?</summary>

**Short answer.** Sort all cables by price, and take each one that connects two separate groups (Kruskal, with union-find). Or grow from one node, always with the cheapest cable outwards (Prim, with a heap).

**Go deeper.** Both are greedy, and provably right: the cheapest cable between two parts can always be part of a best solution. [The cheapest network](/programming/dsa/30-union-find/#the-cheapest-network).

**They may ask next.** "Is this also the shortest way between two nodes?" (No. The total is minimal, not the single ways.)

</details>

<details>
<summary>43. <strong>Advanced</strong> · How do you find links whose failure divides a network?</summary>

**Short answer.** One DFS. For each node, I remember when it was found, and the earliest node that can be reached from its subtree by another way. If a child does not get back to me or before me, the link is a bridge. O(V + E).

**Go deeper.** The simple way, removing each link and testing, costs O(E · (V + E)). [Bridges](/programming/dsa/31-advanced-graphs/#bridges-links-that-must-not-fail).

**They may ask next.** "And nodes instead of links?" (Nearly the same condition, with a special case for the root.)

</details>

## Decisions

<details>
<summary>44. <strong>Basic</strong> · What is dynamic programming?</summary>

**Short answer.** Solving a problem from smaller ones that come up again and again, and calculating each one only once. Either recursion with a memory, or a table from small to large.

**Go deeper.** I go in four steps: state in one sentence, last decision, beginning, order. [The four steps](/programming/dsa/34-dynamic-programming/#the-four-steps).

**They may ask next.** "How do you estimate the cost?" (Number of states times work per state.)

</details>

<details>
<summary>45. <strong>Basic</strong> · When may one be greedy?</summary>

**Short answer.** When it can be shown that some best solution begins with the greedy step. The proof is usually an exchange: put my step into any best solution, and it gets no worse.

**Go deeper.** Counterexample: coins 1, 3, 4 and the amount 6. [Coins: a warning](/programming/dsa/33-greedy/#coins-a-warning).

**They may ask next.** "Name a problem for which it is right." (As many meetings as possible: always the one that ends first.)

</details>

<details>
<summary>46. <strong>Intermediate</strong> · What is backtracking, and how do you make it quick?</summary>

**Short answer.** Trying all decisions in depth: choose, go deeper, take it back. It becomes quick by cutting off hopeless branches early, sorting, and beginning with the most difficult decision.

**Go deeper.** The number of results is a lower limit for the cost: 2ⁿ for selections, n! for orders. [Cut early](/programming/dsa/32-backtracking/#cut-early).

**They may ask next.** "When is DP better?" (If only the number or the best value is wanted, and states repeat.)

</details>

<details>
<summary>47. <strong>Intermediate</strong> · How do you calculate the edit distance?</summary>

**Short answer.** A table: cell (i, j) is the cost of turning the first i letters into the first j. Equal letters: take the diagonal. Otherwise, one plus the smallest of the three neighbours: replace, delete, insert. O(n · m).

**Go deeper.** One row is enough if only the number is wanted. [Worked example](/programming/dsa/35-dp-grids-and-texts/#worked-example).

**They may ask next.** "How does a search with typing mistakes work for millions of words?" (First choose candidates with an index of letter groups, and calculate only for these.)

</details>

<details>
<summary>48. <strong>Intermediate</strong> · Explain the knapsack problem. Why does the loop run backwards?</summary>

**Short answer.** For each thing and each amount of space: leave it, or take it. With only one row, I go from right to left, so that the value on the left still comes from the time before this thing. Otherwise, I would take it several times.

**Go deeper.** If each thing may be taken as often as I like, it runs from left to right. [From right to left](/programming/dsa/36-knapsack/#from-right-to-left).

**They may ask next.** "Is it polynomial?" (No. The cost depends on the value of the limit, not on its number of digits.)

</details>

<details>
<summary>49. <strong>Intermediate</strong> · Find the piece with the largest sum.</summary>

**Short answer.** Go through once. The best sum that ends here is either my number alone, or added to the best that ended just before me. Remember the maximum of all. O(n).

**Go deeper.** This is Kadane's algorithm. Test it with only negative numbers. [The best piece](/programming/dsa/34-dynamic-programming/#the-best-piece).

**They may ask next.** "How do you also return where it begins?" (Remember the beginning whenever a new piece begins, and copy it whenever the maximum improves.)

</details>

<details>
<summary>50. <strong>Advanced</strong> · How do you find the longest growing sequence in O(n log n)?</summary>

**Short answer.** For each length, I remember the smallest number with which such a sequence can end. This list is sorted. With binary search, each new number replaces one entry, or makes the list longer.

**Go deeper.** The list is not the sequence itself, only its length is right. For the sequence, remember predecessors. [Growing sequences, quick](/programming/dsa/37-dp-advanced/#growing-sequences-quick).

**They may ask next.** "What if equal numbers are allowed?" (`bisect_right` instead of `bisect_left`.)

</details>

## Tools for hard problems and large systems

<details>
<summary>51. <strong>Basic</strong> · How do you test, set and delete a single bit?</summary>

**Short answer.** Test: `x >> k & 1`. Set: `x | 1 << k`. Delete: `x & ~(1 << k)`.

**Go deeper.** `x & (x - 1)` deletes the lowest bit that is on, and tests for powers of two. [Four things to do with one bit](/programming/dsa/38-bits/#four-things-to-do-with-one-bit).

**They may ask next.** "Every number occurs twice, one only once. Find it without memory." (XOR over all: pairs cancel out.)

</details>

<details>
<summary>52. <strong>Intermediate</strong> · You need sums over ranges, and the values change constantly. What do you use?</summary>

**Short answer.** A Fenwick tree or a segment tree: changing and asking both cost O(log n). Prefix sums would be O(n) per change.

**Go deeper.** Fenwick is shorter, but only for things that can be subtracted. A segment tree also does minimum and maximum. [Between the extremes](/programming/dsa/41-range-trees/#between-the-extremes).

**They may ask next.** "And if whole ranges are changed?" (Segment tree with notes that are passed on only when needed.)

</details>

<details>
<summary>53. <strong>Intermediate</strong> · What is a Bloom filter?</summary>

**Short answer.** A row of bits and several hash functions. It says "certainly not" or "maybe". About 10 bits per element are enough for 1% false alarms, independently of the size of the elements.

**Go deeper.** Databases ask it before going to the disk. One cannot delete from it. [The Bloom filter](/programming/dsa/43-structures-in-systems/#the-bloom-filter).

**They may ask next.** "What happens if it becomes too full?" (It nearly always says maybe. The answers stay right, but it is useless.)

</details>

<details>
<summary>54. <strong>Intermediate</strong> · Why does one use consistent hashing?</summary>

**Short answer.** With `hash % n`, nearly all keys move when a server is added. On a ring, each key belongs to the next server clockwise, and only about one n-th moves.

**Go deeper.** Many virtual places per server make the distribution even. [Which server](/programming/dsa/43-structures-in-systems/#which-server).

**They may ask next.** "What happens if a server fails?" (With virtual places, its load is spread over all others.)

</details>

<details>
<summary>55. <strong>Advanced</strong> · Count the different visitors of a billion requests, with little memory.</summary>

**Short answer.** HyperLogLog: hash each visitor, and remember the longest run of zeros in many groups. 12 KB give an error of about 1%.

**Go deeper.** Several can be put together, for example days into a week. [How many different ones](/programming/dsa/43-structures-in-systems/#how-many-different-ones).

**They may ask next.** "And exactly?" (Split by hash over many machines, and count with a set on each. It needs gigabytes.)

</details>

<details>
<summary>56. <strong>Advanced</strong> · Search for a text in a large text. What does KMP do better?</summary>

**Short answer.** It never goes back in the text. A table for the pattern says how much of the beginning still fits after a mismatch. O(n + m) even in the worst case.

**Go deeper.** In real life, I use the library, which jumps ahead even more cleverly. [Remember what is already known](/programming/dsa/40-string-search/#remember-what-is-already-known).

**They may ask next.** "And for a thousand patterns at once?" (Aho and Corasick: a trie with links to the next shorter beginning.)

</details>

## The conversation itself

<details>
<summary>57. <strong>Basic</strong> · How do you approach a problem that you have never seen?</summary>

**Short answer.** I say it in my own words, ask about limits and edge cases, and do a small example by hand. Then I say a simple solution with its cost, look for the waste, and only write after we agree.

**Go deeper.** The seven steps have become a habit. [45 minutes](/programming/dsa/45-the-interview/#45-minutes).

**They may ask next.** "And if you find nothing better than the simple solution?" (Then I write it well, test it, and say where I suspect the improvement.)

</details>

<details>
<summary>58. <strong>Intermediate</strong> · How do you test your solution if you cannot run it?</summary>

**Short answer.** I read it line by line, follow a small example with a table of the variables, and then go through the edges: empty, one element, all equal, no solution.

**Go deeper.** If I may run it: compare with a slow, certainly right solution on random small inputs. [Testing without a computer](/programming/dsa/45-the-interview/#testing-without-a-computer).

**They may ask next.** "Which mistakes do you make most often?" (An honest, concrete answer, and what you do against it.)

</details>

<details>
<summary>59. <strong>Intermediate</strong> · When would you deliberately not use the quickest algorithm?</summary>

**Short answer.** When the data is small, when the simple version is easier to read and maintain, or when a library already solves it. I would measure first.

**Go deeper.** Say an example: 50 configuration entries in a list, not in a trie. [In production](/programming/dsa/44-pattern-finder/#in-production).

**They may ask next.** "How do you notice that it is no longer enough?" (Measuring, a limit written down in the code, and an alarm.)

</details>

## How well are you prepared?

Take ten questions by chance, with dice or with `python3 -c "import random; print(random.sample(range(1, 60), 10))"`, and answer them aloud, without a break.

- **9 or 10 good answers:** go on to the [tasks](/programming/dsa/96-interview-tasks/).
- **6 to 8:** repeat the lessons behind the wrong ones, and try ten others tomorrow.
- **Fewer:** no reason to worry. Go through the oral questions at the end of each lesson first. They are the same subjects in smaller portions.
